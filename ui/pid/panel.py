"""「PID 調參」分頁本體(主視窗的第二個分頁，``main_window.p_tune`` 是它的別名)。骨架仿 ``ui.crash.CrashPanel``：

  常駐 header(機型 / 韌體 / 模擬資料 chip、範圍選擇器、忙碌條、按鈕)
  內層分頁(順序固定):事件(甘特圖)| 盤點(12 個能力磚 + 訊息速率)| 調參(內嵌既有的 ``TuningPanel``，引擎 A)| 追蹤 | 馬達 | Yaw(Stage 9 的證據頁)

**代理 TuningPanel 的公開 API**(``set_report`` / ``set_busy`` / ``set_time`` / ``report`` / ``selected_axis`` / ``select_axis`` / ``is_busy``、
``seekRequested(float)``、``analyzeRequested``)，所以 ``test_gui.py`` 與 ``test_tuning_ui.py`` 不必改；``_run_tuning`` / ``_tune_gen`` 仍留在 main_window
(引擎 A 的分析流程、400 ms debounce 與『分頁沒開時不分析』都不動)。

這裡新增的是 J1 ``advisor-core``(機型 → 盤點 → 事件切段，``ui.pid.worker``)：

* **惰性**:分頁第一次顯示(``showEvent`` / ``activate()``)才啟動，分頁藏著時絕不啟動；換 log(``set_logdata``)取消並作廢舊結果；關閉視窗(``shutdown``)停止執行緒。
* **逐階段**送出部分結果，每個階段到了就畫(Hero 約 1 s、log 124 約 2 s 看到第一張圖)；不使用 multiprocessing。
* 一份 log 只有一個 ``LogIndex``(``PidSession`` 重用 ``ld.index``)。

**證據頁**(追蹤 = rate、馬達 = balance、Yaw = yaw;``ui.pid.pages.{tracking,motors,yaw}``)各有自己的背景工作 J2 / J3 / J4(``advisor-rate`` / ``advisor-balance`` / ``advisor-yaw``)：
**該頁第一次顯示時才啟動**(頁面藏著、或 J1 的事件切段還沒回來都不啟動)，重用 J1 算好的 ``segments``(``segment()`` 全程只算一次)與同一個 ``LogIndex``；
忙碌條顯示『分析中 追蹤』。結果的圖直接畫分析器的 ``SeriesSink`` 陣列與產物數字,UI 不重算任何指標。header 的範圍選擇器在事件切段階段到了之後多出 advisor 視窗
(QuadPlane 的 ``QSTABILIZE 0:01–0:42``、多旋翼的模式名 ``LOITER 5:41–10:16``，時間相對 log 起點)；選到的視窗等於證據頁的某個分析視窗時,頁面的視窗下拉跟著切換。
『重新分析』時若範圍是『自訂』，證據頁以那個區間重算(手動按鈕，不從拖曳去 debounce——1 GB log 的 rate 要 6 s)。

QuadPlane → 『調參』頁出現草案橫幅『草案（啟發式，未經證據驗證）』並停用 .param 匯出(``proposal_gate``；Hero 永遠不匯出)；多旋翼與今天完全相同。
heli / 固定翼 / 未知機型只偵測並標示不適用與原因。

**內層分頁標籤的狀態符號**:●『已分析』(中性灰，沒有缺陷旗標)/ ▲『注意』(分析器旗標了發現、這頁有限制、指定區間未驗證在空中)/ —『不適用』/ ✗『失敗』。
**沒有綠色的『正常』**:一頁沒有旗標不等於飛機沒問題(符號不是從頁面上的數字推出『好』)。

時間:分頁內所有訊號與分析是**絕對 log 秒**，與 ``seekRequested`` / ``set_time`` / ``windowRequested`` 同單位；``PidSession`` 是唯一換算相對秒的地方(只給顯示文字)。
"""
from __future__ import annotations

import time
import traceback

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QLabel, QTabBar, QTabWidget, QVBoxLayout, QWidget

from core.pid_types import STATUS_BAD, STATUS_NA, STATUS_WARN, proposal_gate
from core.tuning_model import SEV_BAD, SEV_WARN
from core.vehicle import KINDS

from ..jobs import BackgroundJob
from ..plots import PlotWidget
from ..tuning import TuningPanel
from . import worker
from .header import RANGE_CUSTOM, PidHeader
from .pages.events import EventsPage
from .pages.inventory import EVIDENCE_TILES, InventoryPage
from .pages.motors import MotorsPage
from .pages.tracking import TrackingPage
from .pages.yaw import YawPage
from .session import (CORE_STAGE_TEXT, EVIDENCE_KINDS, EVIDENCE_TEXT, STAGE_INVENTORY, STAGE_PROFILE, STAGE_SEGMENTS, CoreStage, Evidence,
                      PidSession, ProfileInfo)
from .style import STATE_COLOR, STATE_GLYPH, STATE_TEXT, STATUS_DONE

DRAFT_REASON = "QuadPlane 的調參建議是啟發式草案，沒有經過證據驗證，所以不輸出 .param。請以事件、追蹤、馬達、Yaw 頁的量測為準。"
MSG_NO_LOG = "載入 log 後，切到這個分頁顯示"
MSG_LAZY = "切到這個分頁時開始分析"
MSG_WAIT_SEG = "等待事件切段…"              # 使用者已經在證據頁上，但 J1 的事件切段還沒回來(證據工作要用它)；不能再寫『切到這個分頁時開始分析』
NOTE_NO_INDEX = "這份資料沒有 log 欄位(只有位置來源)，沒有訊息可以盤點或切段"


class _TabGlyph(QLabel):
    """內層分頁標籤左邊的狀態符號(顏色 + 形狀；滑鼠停留看原因)。不吃滑鼠事件，點它等於點分頁。"""

    def __init__(self) -> None:
        super().__init__("")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.state: str | None = None

    def set_state(self, state: str | None, tip: str = "") -> None:
        self.state = state
        if state is None:
            self.setText("")
            self.setStyleSheet("background:transparent;")
            self.setToolTip("")
            return
        self.setText(STATE_GLYPH[state])
        self.setStyleSheet(f"color:{STATE_COLOR[state]};background:transparent;font-weight:700;")
        self.setToolTip(STATE_TEXT[state] + (chr(10) + tip if tip else ""))


class PidPanel(QWidget):
    seekRequested = pyqtSignal(float)            # 事件頁單擊 / 調參頁診斷 → 播放頭(絕對 log 秒)
    analyzeRequested = pyqtSignal()              # 「重新分析」→ main_window 重跑引擎 A
    windowRequested = pyqtSignal(float, float)   # 範圍選擇器 / 事件頁雙擊區塊 → 分析區間(絕對 log 秒)
    message = pyqtSignal(str)                    # 給狀態列的一行訊息(例:已存 PNG)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PidPanel")
        self._ld = None
        self._session: PidSession | None = None
        self._info: ProfileInfo | None = None
        self._window: tuple[float, float] | None = None
        self._t: float | None = None
        self._override: str | None = None          # 手動改判的機型(None = 自動偵測)
        self._seg: dict | None = None              # J1 的事件切段產物(證據頁的 J2 / J3 / J4 重用它;None = 還沒有 / 不適用)
        self._seg_stage: CoreStage | None = None
        self._core_serial = 0                      # 每次拿到新的事件切段 +1(證據工作的鍵)
        self._ev_window: tuple[float, float] | None = None     # 『重新分析』時的自訂區間(None = 預設視窗)
        self.core_timings: dict[str, float] = {}
        self.last_error = ""

        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(8)
        self.header = PidHeader()
        self.header.windowRequested.connect(self.windowRequested)
        self.header.reanalyzeRequested.connect(self._on_reanalyze)
        self.header.exportPngRequested.connect(self._export_png_dialog)
        v.addWidget(self.header)

        self.tabs = QTabWidget()
        self.tabs.tabBar().setStyleSheet("QTabBar::tab{padding:7px 8px 7px 15px;}")        # 右邊留給狀態符號
        v.addWidget(self.tabs, 1)
        self.page_events = EventsPage()
        self.page_events.seekRequested.connect(self.seekRequested)
        self.page_events.windowRequested.connect(self.windowRequested)
        self.tuning = TuningPanel()
        self.tuning.set_embedded(True)
        self.tuning.seekRequested.connect(self.seekRequested)
        self.tuning.analyzeRequested.connect(self.analyzeRequested)
        self.page_inventory = InventoryPage()
        self.page_tracking = TrackingPage()
        self.page_tracking.seekRequested.connect(self.seekRequested)
        self.page_motors = MotorsPage()
        self.page_yaw = YawPage()
        #: 證據頁:分析種類 → 頁面(J2 / J3 / J4 各對應一頁)
        self.evidence_pages = {"rate": self.page_tracking, "balance": self.page_motors, "yaw": self.page_yaw}
        self._glyphs: dict[QWidget, _TabGlyph] = {}
        for page, name in ((self.page_events, "事件"), (self.page_inventory, "盤點"), (self.tuning, "調參"),
                           (self.page_tracking, "追蹤"), (self.page_motors, "馬達"), (self.page_yaw, "Yaw")):
            i = self.tabs.addTab(page, name)
            g = _TabGlyph()
            self._glyphs[page] = g
            self.tabs.tabBar().setTabButton(i, QTabBar.ButtonPosition.RightSide, g)
        self.tabs.setCurrentWidget(self.tuning)           # 預設頁 = 調參(與今天一樣)
        self.tabs.currentChanged.connect(self._on_inner_tab)

        self.job_core = BackgroundJob("advisor-core", self)
        self.job_core.progress.connect(self._on_progress)
        self.job_core.partial.connect(self._on_partial)
        self.job_core.done.connect(self._on_done)
        self.job_core.failed.connect(self._on_failed)
        #: J2 / J3 / J4:該頁第一次顯示才啟動(鍵 = (工作階段, 事件切段序號, 自訂區間))
        self.job_ev = {k: BackgroundJob(f"advisor-{k}", self) for k in EVIDENCE_KINDS}
        for job in self.job_ev.values():
            job.done.connect(self._on_ev_done)
            job.failed.connect(self._on_ev_failed)
        for page in self.evidence_pages.values():
            page.shown.connect(self._ensure_evidence)
        self.set_logdata(None)

    # ================= 對外 API:TuningPanel 的代理 =================
    def set_report(self, report, t_base: float = 0.0, scope_text: str = "", message: str = "") -> None:
        self._apply_draft(report)                         # 先決定草案模式，匯出鍵的狀態才會跟著報告一起算對
        self.tuning.set_report(report, t_base, scope_text, message)
        self._sync_tuning_glyph()

    def set_busy(self, on: bool) -> None:
        self.tuning.set_busy(on)

    def report(self):
        return self.tuning.report()

    def selected_axis(self) -> str:
        return self.tuning.selected_axis()

    def select_axis(self, axis: str) -> None:
        self.tuning.select_axis(axis)

    def is_busy(self) -> bool:
        return self.tuning.is_busy()

    # ================= 對外 API:main_window 用 =================
    @property
    def session(self) -> PidSession | None:
        return self._session

    @property
    def profile_info(self) -> ProfileInfo | None:
        return self._info

    def set_logdata(self, ld) -> None:
        """換 log(或清空):取消進行中的 J1、作廢舊結果、各頁回到佔位。分頁正顯示著就開始(下一輪事件)，否則等第一次顯示。"""
        self.job_core.invalidate()
        for job in self.job_ev.values():
            job.invalidate()
        self._ld = ld
        self._info = None
        self._seg = self._seg_stage = None
        self._ev_window = None
        self.last_error = ""
        self.core_timings = {}
        self._session = PidSession.from_logdata(ld) if ld is not None else None
        self.header.set_session(self._session)
        self._apply_draft(None)
        text = MSG_NO_LOG if self._session is None else MSG_LAZY
        self.page_events.clear(text)
        self.page_inventory.clear(text)
        for page in self.evidence_pages.values():
            page.clear(text)
        self._refresh_busy()
        self._sync_glyphs()
        if self._window is not None and self._session is not None:
            self.header.set_window(*self._window)
        if self._session is not None:
            # 分頁正顯示著就開始;晚一輪事件再判斷:主視窗換 log 時緊接著會切到別的分頁(那時就是藏著,不該啟動)
            QTimer.singleShot(0, self._activate_if_shown)

    def _activate_if_shown(self) -> None:
        try:
            if self.isVisible():
                self.activate()
        except RuntimeError:                      # 元件已被刪除(測試 / 關閉視窗時計時器才到)
            return

    def activate(self) -> bool:
        """分頁正在顯示:啟動 J1(同一份 log 只啟動一次)。沒有 log、已啟動過、**或分頁藏著** → False(藏著時絕不啟動;第一次顯示由 ``showEvent`` 呼叫)。"""
        s = self._session
        if s is None or not self.isVisible():
            return False
        if s.index is None:                       # 只有位置來源、沒有 LogIndex 的資料:沒有任何訊息可分析
            self.page_events.show_na(NOTE_NO_INDEX)
            self.page_inventory.show_na(NOTE_NO_INDEX)
            for page in self.evidence_pages.values():
                page.show_na(NOTE_NO_INDEX)
            self._sync_glyphs()
            return False
        started = self.job_core.start(s, lambda ctx: worker.run_core(s.index, s.path, ctx, vehicle=self._override))
        if started:
            self.header.set_busy(True, "分析中 1/3 機型", 0, 3)
            self.page_events.show_pending("分析中…")
            self.page_inventory.show_pending("分析中…")
            for page in self.evidence_pages.values():
                page.show_pending("分析中…" if page.isVisible() else MSG_LAZY)
            self._sync_glyphs()
        return started

    def refresh(self) -> bool:
        """強制重跑 J1(『重新分析』、改判機型)。分頁藏著就只作廢,等下一次顯示才重新開始。"""
        if self._session is None:
            return False
        self.job_core.invalidate()
        for job in self.job_ev.values():
            job.invalidate()
        self._seg = self._seg_stage = None
        self.page_events.show_pending("切到這個分頁時開始分析" if not self.isVisible() else "分析中…")
        self.page_inventory.show_pending("切到這個分頁時開始分析" if not self.isVisible() else "分析中…")
        for page in self.evidence_pages.values():
            page.show_pending("切到這個分頁時開始分析" if not page.isVisible() else "分析中…")
        self._refresh_busy()
        self._sync_glyphs()
        return self.activate()

    @property
    def vehicle_override(self) -> str | None:
        return self._override

    def set_vehicle_override(self, kind: str | None) -> None:
        """手動改判機型(``core.vehicle.KINDS`` 之一;None = 自動偵測)並重跑 J1。引擎 A 有自己的偵測(之後的階段才改吃 profile)，這裡只影響 chip、盤點與事件。"""
        if kind is not None and kind not in KINDS:
            raise ValueError(f"未知的機型 {kind!r}(可用:{', '.join(KINDS)})")
        self._override = kind
        self.refresh()

    def set_window(self, t0: float, t1: float) -> None:
        """左側欄的分析區間(絕對秒)改了:header 的範圍選擇器與事件頁的區間標示跟著(只動 UI，不重算任何東西)。"""
        self._window = (float(t0), float(t1))
        self.header.set_window(t0, t1)
        self.page_events.set_window(t0, t1)
        for page in self.evidence_pages.values():
            page.follow_range(float(t0), float(t1))          # 剛好等於某個分析視窗就跟著切(其他區間維持原樣)

    def set_time(self, t: float | None) -> None:
        """播放頭(絕對 log 秒)。只轉給目前可見的內層頁；換頁與結果到達時會重送。"""
        self._t = None if t is None else float(t)
        w = self.tabs.currentWidget()
        if w is not None and hasattr(w, "set_time"):
            w.set_time(self._t)

    def shutdown(self) -> None:
        """關閉視窗:停止背景執行緒。先對所有工作發出取消旗標，再用**共用的**期限(1 s)等它們收尾——取消只在階段交界生效，逐一各等 1 s 會讓有幾個工作在跑的視窗關閉時卡好幾秒。
        沒收尾的是 daemon 執行緒，不擋關閉。"""
        jobs = [self.job_core, *self.job_ev.values()]
        for job in jobs:
            job.invalidate()
        deadline = time.monotonic() + 1.0
        for job in jobs:
            job.stop(timeout=max(0.0, deadline - time.monotonic()))

    def export_png(self, path: str) -> bool:
        """目前這一頁存成 PNG(``main_window.on_export_png`` 的後備；成功回 True)。"""
        w = self.tabs.currentWidget()
        if w is None:
            return False
        if hasattr(w, "export_png"):
            return bool(w.export_png(path))
        if w is self.tuning:
            pw = self.tuning.tabs.currentWidget()
            if isinstance(pw, PlotWidget):
                pw.save_png(path)
                return True
        return bool(w.grab().save(path, "PNG"))

    # ================= 內部 =================
    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        try:
            self.activate()
        except Exception:  # noqa: BLE001 — Qt 事件處理內未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()

    def _on_reanalyze(self) -> None:
        custom = self._window if (self.header.range_kind() == RANGE_CUSTOM and self._window is not None) else None
        self._ev_window = custom                # 範圍是『自訂』:證據頁以那個區間重算;其他情況用分析器的預設視窗
        self.refresh()
        self.analyzeRequested.emit()

    def _on_inner_tab(self, _i: int) -> None:
        w = self.tabs.currentWidget()
        if w is not None and hasattr(w, "set_time"):
            w.set_time(self._t)
        self._ensure_evidence()

    def _export_png_dialog(self) -> None:
        name = self.tabs.tabText(self.tabs.currentIndex())
        path, _ = QFileDialog.getSaveFileName(self, "儲存目前頁的圖", f"pid_{name}.png", "PNG 影像 (*.png)")
        if path:
            ok = self.export_png(path)
            self.message.emit(f"已儲存 {path}" if ok else "存圖失敗")

    # ---- 草案模式 ----
    def _draft_wanted(self, report) -> bool:
        info = self._info
        if info is not None and proposal_gate(info.profile, info.fw_verified, acknowledged=False).draft:
            return True
        return report is not None and getattr(report, "param_prefix", "") == "Q_A_"      # 引擎 A 自己看出是 QuadPlane(J1 還沒回來也一樣擋)

    def _apply_draft(self, report) -> None:
        draft = self._draft_wanted(report)
        self.tuning.set_draft_only(draft, DRAFT_REASON if draft else "")

    # ---- 分頁標籤的狀態符號 ----
    def _set_glyph(self, page: QWidget, state: str | None, tip: str = "") -> None:
        self._glyphs[page].set_state(state, tip)

    def _sync_tuning_glyph(self) -> None:
        rep = self.tuning.report()
        if rep is None:
            self._set_glyph(self.tuning, None)
            return
        if rep.flight_s <= 0 or not rep.axes:                  # 範圍內沒有飛行資料(例:地面 log):不是『正常』，是不適用
            self._set_glyph(self.tuning, STATUS_NA, "範圍內沒有可分析的飛行資料")
            return
        sev = rep.verdict
        state = STATUS_BAD if sev == SEV_BAD else STATUS_WARN if sev == SEV_WARN else STATUS_DONE          # 引擎 A 沒旗標 = 已分析，不是『正常』
        tip = ""
        if self.tuning.is_draft_only():
            state, tip = STATUS_WARN if state == STATUS_DONE else state, "草案（啟發式，未經證據驗證）"
        self._set_glyph(self.tuning, state, tip)

    def _sync_glyphs(self) -> None:
        self._set_glyph(self.page_events, self.page_events.state, self.page_events.state_tip)
        self._set_glyph(self.page_inventory, self.page_inventory.state, self.page_inventory.state_tip)
        for page in self.evidence_pages.values():
            self._set_glyph(page, page.state, page.state_tip)
        self._sync_tuning_glyph()

    # ---- J1 的訊號 ----
    def _on_progress(self, _gen: int, _name: str, stage: str, done: int, total: int) -> None:
        if stage in CORE_STAGE_TEXT:
            self.header.set_busy(True, f"分析中 {done + 1}/{total} {CORE_STAGE_TEXT[stage]}", done, total)

    def _on_partial(self, _gen: int, _name: str, stage: str, st: CoreStage) -> None:
        s = self._session
        if s is None:
            return
        if stage == STAGE_PROFILE:
            if st.ok:
                self._info = st.value
                self.header.set_profile(self._info)
                self._apply_draft(self.tuning.report())
                self._sync_tuning_glyph()
            return
        if self._info is None:
            return
        prof = self._info.profile
        if stage == STAGE_INVENTORY:
            self.page_inventory.set_stage(st, prof)
        elif stage == STAGE_SEGMENTS:
            self.page_events.set_stage(st, s, prof)
            if self._window is not None:
                self.page_events.set_window(*self._window)
            if self.tabs.currentWidget() is self.page_events:
                self.page_events.set_time(self._t)
            self._seg_stage = st
            self._seg = st.value if st.ok else None
            self._core_serial += 1
            self.header.set_advisor_windows(st.extra if st.ok else ())
            if st.ok:
                self._ensure_evidence()
            else:                                    # 事件切段不適用 / 失敗:證據頁沒有視窗可分析，寫出同一個原因
                for page in self.evidence_pages.values():
                    if st.note:
                        page.show_na(st.note)
                    else:
                        page.show_failure(st.error)
        self._sync_glyphs()

    def _on_done(self, _gen: int, _name: str, timings) -> None:
        self.core_timings = dict(timings or {})
        self._refresh_busy()
        self._ensure_evidence()                      # J1 結束後才可能有證據頁等著(它們顯示著、事件切段剛到)

    def _on_failed(self, _gen: int, _name: str, msg: str) -> None:
        self.last_error = msg
        self.page_events.show_failure(msg)
        self.page_inventory.show_failure(msg)
        for page in self.evidence_pages.values():
            page.show_failure(msg)
        self._refresh_busy()
        self._sync_glyphs()

    # ---- J2 / J3 / J4:證據頁的背景工作(該頁第一次顯示才啟動) ----
    def _refresh_busy(self) -> None:
        """忙碌條:J1 在跑就用 J1 自己的階段文字；否則看證據工作(『分析中 追蹤、Yaw』，不確定進度的來回條)；都沒有就收起。"""
        if self.job_core.active:
            return
        busy = [EVIDENCE_TEXT[k] for k in EVIDENCE_KINDS if self.job_ev[k].active]
        if busy:
            self.header.set_busy(True, "分析中 " + "、".join(busy), 0, 0)
        else:
            self.header.set_busy(False)

    def _ensure_evidence(self) -> None:
        """目前**看得到**的證據頁，若還沒開始分析就啟動它的背景工作(藏著的頁面絕不啟動；事件切段還沒回來就等它回來)。"""
        for kind, page in self.evidence_pages.items():
            if page.isVisible():
                self._start_evidence(kind)

    def _start_evidence(self, kind: str) -> bool:
        s, info, seg = self._session, self._info, self._seg
        page = self.evidence_pages[kind]
        if s is None or info is None or seg is None or info.log is None or not page.isVisible():
            if s is not None and page.isVisible() and self.job_core.active and page.data is None and page.placeholder_text == MSG_LAZY:
                page.show_pending(MSG_WAIT_SEG)          # 已經在這一頁上、只是在等 J1 的事件切段:不要還寫著『切到這個分頁時開始分析』
            return False
        win = self._ev_window
        t0, t1 = (None, None) if win is None else win
        started = self.job_ev[kind].start((s, self._core_serial, win), lambda ctx: worker.run_evidence(kind, info, seg, ctx, t0=t0, t1=t1))
        if started:
            page.show_pending("分析中…")
            self._refresh_busy()
            self._sync_glyphs()
        return started

    def _on_ev_done(self, _gen: int, _name: str, ev: Evidence) -> None:
        s, info = self._session, self._info
        if s is None or info is None or ev.kind not in self.evidence_pages:
            return
        page = self.evidence_pages[ev.kind]
        page.set_result(ev, s, info.profile, self._seg, self._window)
        if ev.kind in EVIDENCE_TILES:                    # 盤點磚跟著證據判定:訊息齊全、但沒有可分析的飛行(例:從未解鎖的 log)的磚不能寫成一切就緒
            self.page_inventory.set_evidence(ev.kind, page.state_tip if page.state == STATUS_NA else None)
        if self.tabs.currentWidget() is page:
            page.set_time(self._t)
        self._refresh_busy()
        self._sync_glyphs()

    def _on_ev_failed(self, _gen: int, name: str, msg: str) -> None:
        kind = name.split("-", 1)[-1]
        page = self.evidence_pages.get(kind)
        if page is not None:
            page.show_failure(msg)
        self.last_error = msg
        self._refresh_busy()
        self._sync_glyphs()
