"""PID 分頁的常駐 header：機型 / 韌體 / 模擬資料 chip、**一個**範圍選擇器、忙碌條與階段文字、按鈕。

* 機型 chip:``多旋翼 hexa X · ArduCopter 4.6.1`` / ``QuadPlane quad X · ArduPlane 4.6.3``；tooltip = ``profile.evidence`` + 信心，信心不是『高』或機型不支援時轉琥珀色。
* 韌體 chip:只是標籤(『未查證』琥珀色 / 『已查證』中性)，從不當閘門——實測所有真實 log 都是未查證。
* 『模擬資料』chip:記憶體表格索引(``LogIndex.from_tables``)，只有『調參』頁可用。
* 範圍選擇器:整份 log | ARM 1 | ARM 2 … | advisor 視窗(QuadPlane 的 ``QSTABILIZE 0:01–0:42``、多旋翼的模式名 ``LOITER 5:41–10:16``；標籤取自分析器的預設視窗，
  時間是相對 log 起點的 m:ss) | 自訂。選前面幾項 → ``windowRequested(t0, t1)``(絕對秒，由 main_window 寫回左側欄的起訖欄位並驅動引擎 A);
  『自訂』= 跟著左側欄的起訖(使用者在別處改了區間，這裡就自動顯示成自訂或對應的 ARM / advisor 視窗)，選它本身不做任何事。
* 結論 chip(Stage 10):摘要卡的結論(``SummaryModel.verdict`` / ``verdict_text``,形狀符號 + 文字;沒有旗標是中性的 ●『未見旗標』,不是綠色的『正常』),
  tooltip = 摘要卡的大標;摘要還沒建好就沒有這個 chip。摘要卡還缺、但工作沒有在跑的證據分析(只有摘要 / 報告頁顯示時才啟動)→ 面板改放中性的
  —『未執行』(tooltip 列出哪幾個),不寫『分析中』。
* 按鈕:〔改判 ▾〕(手動改判機型;草案閘門另看引擎 A 自己的 QuadPlane 判斷,所以改判不會繞過勾選確認)〔重新分析〕
  〔載入 .param…〕(Stage 10:選檔後在『參數』頁與 log 內的參數比對,只讀)〔設為「修改前」〕(Stage 11:目前 log 的追蹤結果存成比較頁的基準)
  〔匯出 ▾〕(Stage 11:目前頁 PNG、摘要圖 PNG 1600×900、各分析 JSON／Markdown、合併報告 .md、變更提案草案 .md——**不輸出 .param**)。
  每個匯出項目都經面板的同一套流程(預設目錄在專案的 ``var/pid_advisor/derived/`` 底下、對話框之後重新檢查不寫在原始 log 旁邊、覆寫前確認);
  停用的按鈕與項目一律在 tooltip 說明缺什麼(``set_before_enabled`` / ``set_export_enabled``),不是死按鈕。
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QMenu, QProgressBar, QPushButton, QToolButton, QVBoxLayout, QWidget)

from core.pid_types import STATUS_BAD, STATUS_FAIL, STATUS_OK, STATUS_WARN
from core.vehicle import CONF_HIGH, KIND_COPTER, KIND_HELI, KIND_PLANE, KIND_QUADPLANE, VehicleProfile

from .. import theme
from .session import AdvisorWindow, PidSession, ProfileInfo
from .style import STATE_TEXT, STATUS_DONE, chip, state_text

CONF_TEXT = {"high": "高", "medium": "中", "low": "低"}
RANGE_WHOLE, RANGE_ARM, RANGE_ADVISOR, RANGE_CUSTOM = "whole", "arm", "advisor", "custom"
_TOL_S = 0.05                  # 範圍比對容許誤差(同 core.timeline.segment_matching)

TIP_PARAM = "載入 .param／.parm,在『參數』頁與 log 內的參數比對(只讀,不寫入飛控)"
TIP_PARAM_SIM = "模擬資料沒有 .bin 與 PARM:只有『調參』頁可用"
TIP_BEFORE = "把目前 log 的追蹤分析(rate)結果存成『修改前』基準(只在記憶體,換 log 後仍在);開修改後的 log,到『比較』頁按〔比較〕"
TIP_BEFORE_NEED = "先開『摘要』『追蹤』或『比較』頁讓追蹤分析跑完"
TIP_EXPORT = "匯出:目前頁 PNG、摘要圖、各分析 JSON／Markdown、合併報告、變更提案草案(不輸出 .param)"
#: 匯出選單的項目(種類 = ``ui.pid.exporting.EXPORT_KINDS``)→ (選單文字, 啟用時的說明:寫出什麼)
EXPORT_ITEMS = {
    "page_png": ("目前頁存成 PNG…", "目前這一頁存成 PNG(摘要頁 = 恰好 1600×900 的摘要卡);預設存在專案的 var/pid_advisor/derived/ 底下,不寫在原始 log 旁邊"),
    "card_png": ("摘要圖 PNG 1600×900…", "摘要卡存成恰好 1600×900 的 PNG(與命令列 pid card --png 同一套繪圖、同一個模型)"),
    "products": ("各分析 JSON／Markdown…", "各分析的 <分析>.json 與 <分析>.md 寫進一個目錄(與命令列 pid <分析> --out 的檔案逐位元相同;"
                                       "advice(判讀)、param_vs_log、compare_manual 是 GUI 才有的產物)"),
    "report_md": ("合併報告 .md…", "合併報告 .md(=『報告』頁的全文:開頭是『判讀』一節,其後各分析的 Markdown 依固定順序串接)"),
    "proposal_md": ("變更提案草案 .md…", "變更提案草案 .md(pid_advisor/templates/change_proposal.md;引擎 A 的建議值受閘門管制:"
                                       "QuadPlane 要先在『參數』頁勾選確認;不輸出 .param)"),
}
#: 〔改判 ▾〕的選項(None = 自動偵測)
OVERRIDE_ITEMS = ((None, "自動偵測"), (KIND_COPTER, "多旋翼"), (KIND_QUADPLANE, "QuadPlane"), (KIND_PLANE, "固定翼"), (KIND_HELI, "直升機"))
#: 結論 chip 的顏色(沒有列出的 = 中性灰;ok 是中性的 ●『未見旗標』,不是綠色)
VERDICT_COLOR = {STATUS_WARN: theme.S_WARN, STATUS_BAD: theme.S_CRIT, STATUS_FAIL: theme.S_CRIT}


def vehicle_chip_tip(p: VehicleProfile) -> str:
    lines = [f"機型判斷信心:{CONF_TEXT.get(p.confidence, p.confidence)}"]
    lines += [f"· {e}" for e in p.evidence]
    if not p.supported and p.reason:
        lines.append(f"不支援:{p.reason}")
    return "\n".join(lines)


class PidHeader(QWidget):
    windowRequested = pyqtSignal(float, float)     # 範圍選擇器選了整份 / ARM k → 分析區間(絕對秒)
    reanalyzeRequested = pyqtSignal()
    paramLoadRequested = pyqtSignal()              # 〔載入 .param…〕→ 面板開選檔對話框(``PidPanel.load_param_file``)
    setBeforeRequested = pyqtSignal()              # 〔設為「修改前」〕→ ``PidPanel.set_before``
    exportRequested = pyqtSignal(str)              # 匯出選單的一項(種類 = ``exporting.EXPORT_KINDS``)→ ``PidPanel.export``
    vehicleOverrideRequested = pyqtSignal(object)  # 〔改判 ▾〕→ ``PidPanel.set_vehicle_override``(None = 自動偵測)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._session: PidSession | None = None
        self._advisor: tuple[AdvisorWindow, ...] = ()           # advisor 的預設視窗(J1 事件切段階段到了才有)
        self._window: tuple[float, float] | None = None         # 左側欄目前的起訖(絕對秒)
        self._ranges: list[tuple[str, float, float]] = []      # 與下拉選單同序:(種類, t0, t1)
        self.chip_verdict: QLabel | None = None
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)

        r1 = QHBoxLayout()
        r1.setSpacing(8)
        title = QLabel("PID 調參")
        title.setObjectName("SectionTitle")
        r1.addWidget(title)
        self.chips = QHBoxLayout()
        self.chips.setSpacing(6)
        r1.addLayout(self.chips)
        self.verdict_host = QHBoxLayout()                       # 結論 chip(另一個版面:換機型 chip 的 _clear_chips 不會拿掉它)
        self.verdict_host.setSpacing(6)
        r1.addLayout(self.verdict_host)
        r1.addStretch(1)
        self.lbl_busy = QLabel("")
        self.lbl_busy.setObjectName("Hint")
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedSize(90, 6)
        self.bar.setStyleSheet(f"QProgressBar{{min-height:6px;max-height:6px;border:none;background:#2a2a28;border-radius:3px;}}"
                               f"QProgressBar::chunk{{background:{theme.C_REF};border-radius:3px;}}")
        self.lbl_busy.hide()
        self.bar.hide()
        r1.addWidget(self.lbl_busy)
        r1.addWidget(self.bar)
        v.addLayout(r1)

        r2 = QHBoxLayout()
        r2.setSpacing(8)
        lab = QLabel("範圍")
        lab.setObjectName("Hint")
        r2.addWidget(lab)
        self.cmb_range = QComboBox()
        self.cmb_range.setToolTip("分析範圍(整份 log / 某次 ARM / 左側欄自訂的起訖)；也驅動『調參』頁的分析區間")
        self.cmb_range.setMinimumWidth(190)
        self.cmb_range.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.cmb_range.activated.connect(self._on_range_activated)
        r2.addWidget(self.cmb_range)
        self.lbl_range = QLabel("")
        self.lbl_range.setObjectName("Hint")
        r2.addWidget(self.lbl_range)
        r2.addStretch(1)
        self.btn_override = QToolButton()
        self.btn_override.setText("改判 ▾")
        self.btn_override.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_override.setToolTip("手動改判機型(只影響機型 chip、盤點、事件與證據分析;草案閘門另看引擎 A 自己的 QuadPlane 判斷,改判不會繞過勾選確認)")
        omenu = QMenu(self.btn_override)
        self._override_group = QActionGroup(omenu)
        self._override_group.setExclusive(True)
        self.override_actions: dict[str | None, QAction] = {}
        for kind, text in OVERRIDE_ITEMS:
            oa = omenu.addAction(text)
            oa.setCheckable(True)
            oa.setChecked(kind is None)
            self._override_group.addAction(oa)
            oa.triggered.connect(lambda _checked=False, k=kind: self.vehicleOverrideRequested.emit(k))
            self.override_actions[kind] = oa
        self.btn_override.setMenu(omenu)
        self.btn_reanalyze = QPushButton("重新分析")
        self.btn_reanalyze.setObjectName("Primary")
        self.btn_reanalyze.setToolTip("依目前的分析區間重新分析(調參建議與機型 / 盤點 / 事件)")
        self.btn_reanalyze.clicked.connect(self.reanalyzeRequested)
        self.btn_param = QPushButton("載入 .param…")
        self.btn_param.setEnabled(False)
        self.btn_param.setToolTip(TIP_PARAM)
        self.btn_param.clicked.connect(self.paramLoadRequested)
        self.btn_before = QPushButton("設為「修改前」")
        self.btn_before.clicked.connect(self.setBeforeRequested)
        self.set_before_enabled(False, TIP_BEFORE_NEED)
        self.btn_export = QPushButton("匯出")
        menu = QMenu(self.btn_export)
        menu.setToolTipsVisible(True)
        #: 匯出項目(種類 → QAction);每一項都經面板同一套流程(預設目錄、對話框之後重新檢查、覆寫確認)
        self.export_actions: dict[str, QAction] = {}
        for kind, (text, tip) in EXPORT_ITEMS.items():
            a = menu.addAction(text)
            a.setToolTip(tip)
            a.triggered.connect(lambda _checked=False, k=kind: self.exportRequested.emit(k))
            self.export_actions[kind] = a
            if kind == "page_png":
                menu.addSeparator()
        self.act_png = self.export_actions["page_png"]
        self.act_card_png = self.export_actions["card_png"]
        self.act_products = self.export_actions["products"]
        self.act_report_md = self.export_actions["report_md"]
        self.act_proposal_md = self.export_actions["proposal_md"]
        self.btn_export.setMenu(menu)
        self.btn_export.setToolTip(TIP_EXPORT)
        #: 內層頁選單(改版計畫 2:內層分頁列藏起來,預設頁是「看板」,其他 11 頁從這裡切;面板填選單項目與文字)
        self.btn_pages = QToolButton()
        self.btn_pages.setText("看板 ▾")
        self.btn_pages.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_pages.setMenu(QMenu(self.btn_pages))
        self.btn_pages.setToolTip("切換 PID 分頁裡的頁面(看板、摘要、判讀、事件…)")
        for b in (self.btn_pages, self.btn_override, self.btn_reanalyze, self.btn_param, self.btn_before, self.btn_export):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            r2.addWidget(b)
        v.addLayout(r2)
        self.set_session(None)

    # ---------------- chip ----------------
    def _clear_chips(self) -> None:
        while self.chips.count():
            it = self.chips.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.chip_vehicle = self.chip_fw = self.chip_sim = self.chip_layout = None

    def set_profile(self, info: ProfileInfo | None) -> None:
        self._clear_chips()
        if info is None:
            return
        p = info.profile
        warn = p.confidence != CONF_HIGH or not p.supported
        self.chip_vehicle = chip(p.chip_text or p.label, theme.S_WARN if warn else None, vehicle_chip_tip(p), strong=False)
        self.chips.addWidget(self.chip_vehicle)
        if info.simulated:
            self.chip_sim = chip("模擬資料", theme.C_REF, "記憶體表格(沒有 .bin 位元組、FMT 與 sha256)：只有『調參』頁可用")
            self.chips.addWidget(self.chip_sim)
        else:
            if info.fw_verified:
                self.chip_fw = chip("韌體已查證", None, info.fw_label)
            else:
                tip = (info.fw_label or "log 沒有韌體版本字串") + "\n韌體版本未查證:模式編號、欄位單位與參數名都要另行確認(只是標籤，不影響分析)"
                self.chip_fw = chip("韌體未查證", theme.S_WARN, tip)
            self.chips.addWidget(self.chip_fw)
        if p.kind == "quadplane" and p.lift_layout in ("tilt", "tailsitter"):
            name = "傾轉" if p.lift_layout == "tilt" else "尾座"
            self.chip_layout = chip(f"{name} · 未驗證", theme.S_WARN, f"{name}式 QuadPlane:姿態控制器相同，但推力與 yaw 的物理不同，這個工具沒有驗證過，結果只供參考")
            self.chips.addWidget(self.chip_layout)

    # ---------------- 工作階段與範圍 ----------------
    def set_session(self, session: PidSession | None) -> None:
        self._session = session
        self._advisor = ()
        self._window = None
        self._clear_chips()
        self._rebuild_ranges()
        self.cmb_range.setEnabled(session is not None)
        self.btn_reanalyze.setEnabled(session is not None)
        self.btn_override.setEnabled(session is not None)
        self.set_before_enabled(False, TIP_BEFORE_NEED)
        for kind in EXPORT_ITEMS:
            self.set_export_enabled(kind, kind == "page_png" and session is not None, "先載入 log")
        self.btn_param.setEnabled(session is not None and not session.simulated)
        self.btn_param.setToolTip(TIP_PARAM_SIM if session is not None and session.simulated else TIP_PARAM)
        self.lbl_range.setText(session.span_text(session.t_base, session.t_last, 1) if session is not None else "")
        self.set_verdict(None)
        self.set_busy(False)

    # ---------------- 按鈕與匯出項目的啟用(面板依狀態呼叫;停用一定附原因) ----------------
    def set_before_enabled(self, on: bool, tip: str = "") -> None:
        self.btn_before.setEnabled(bool(on))
        self.btn_before.setToolTip(TIP_BEFORE if on else (tip or TIP_BEFORE_NEED))

    def set_export_enabled(self, kind: str, on: bool, tip: str = "") -> None:
        """匯出選單的一項:啟用時 tooltip 說明寫出什麼;停用時說明缺什麼(``tip``)。未知的種類丟 ``KeyError``。"""
        a = self.export_actions[kind]
        a.setEnabled(bool(on))
        text = EXPORT_ITEMS[kind][1]
        a.setToolTip(text if on or not tip else f"{tip}({text})")

    def set_override(self, kind: str | None) -> None:
        """〔改判 ▾〕的勾選跟著面板目前的改判(不發訊號)。"""
        a = self.override_actions.get(kind)
        if a is not None:
            a.blockSignals(True)
            a.setChecked(True)
            a.blockSignals(False)
        self.btn_override.setText("改判 ▾" if kind is None else f"改判:{dict(OVERRIDE_ITEMS).get(kind, kind)} ▾")

    # ---------------- 結論 chip ----------------
    def set_verdict(self, verdict: str | None, headline: str = "", text: str = "") -> None:
        """摘要卡的結論 → chip(形狀符號 + 文字;``ok`` 畫中性的 ●,不是綠色 ✓);``verdict`` 為 None = 拿掉(摘要還沒建好 / 換 log)。tooltip = 摘要卡大標。"""
        if self.chip_verdict is not None:
            self.verdict_host.removeWidget(self.chip_verdict)
            self.chip_verdict.setParent(None)
            self.chip_verdict.deleteLater()
            self.chip_verdict = None
        if verdict is None:
            return
        state = STATUS_DONE if verdict == STATUS_OK else verdict
        self.chip_verdict = chip(state_text(state, text or STATE_TEXT.get(state, "")), VERDICT_COLOR.get(verdict), headline)
        self.verdict_host.addWidget(self.chip_verdict)

    def _rebuild_ranges(self, keep: tuple[float, float] | None = None) -> None:
        """依 session / ARM / advisor 視窗重建下拉選單(``keep`` = 重建後要選回去的起訖)。順序:整份 | ARM… | advisor 視窗… | 自訂。"""
        session = self._session
        self.cmb_range.blockSignals(True)
        self.cmb_range.clear()
        self._ranges = []
        if session is not None:
            self._ranges.append((RANGE_WHOLE, session.t_base, session.t_last))
            self.cmb_range.addItem("整份 log")
            for s in session.arm:
                self._ranges.append((RANGE_ARM, float(s.t0), float(s.t1)))
                self.cmb_range.addItem(f"{s.label} · {session.span_text(s.t0, s.t1)}")
            for w in self._advisor:
                self._ranges.append((RANGE_ADVISOR, float(w.t0), float(w.t1)))
                self.cmb_range.addItem(f"{w.label} {session.span_text(w.t0, w.t1)}")
            self._ranges.append((RANGE_CUSTOM, session.t_base, session.t_last))
            self.cmb_range.addItem("自訂(跟著左側欄)")
            self.cmb_range.setCurrentIndex(0)
        self.cmb_range.blockSignals(False)
        if keep is not None:
            self.set_window(*keep)

    def set_advisor_windows(self, windows) -> None:
        """J1 的事件切段階段到了:把 advisor 的預設視窗加進範圍選擇器。目前選到的區間(左側欄的起訖)重建後仍然選回去。"""
        self._advisor = tuple(windows or ())
        if self._session is None:
            return
        i = self.cmb_range.currentIndex()
        keep = (self._ranges[i][1], self._ranges[i][2]) if 0 <= i < len(self._ranges) and self._ranges[i][0] != RANGE_CUSTOM else self._window
        self._rebuild_ranges(keep)

    def advisor_items(self) -> list[tuple[str, float, float]]:
        """範圍選擇器裡 advisor 視窗的 (顯示文字, t0, t1)(測試用)。"""
        return [(self.cmb_range.itemText(i), a, b) for i, (k, a, b) in enumerate(self._ranges) if k == RANGE_ADVISOR]

    def _on_range_activated(self, i: int) -> None:
        if not 0 <= i < len(self._ranges):
            return
        kind, t0, t1 = self._ranges[i]
        if kind != RANGE_CUSTOM:
            self.windowRequested.emit(t0, t1)

    def set_window(self, t0: float, t1: float) -> None:
        """左側欄的起訖改了:選單跟著選到對應的整份 / ARM / 自訂(不發訊號)。"""
        s = self._session
        self._window = (float(t0), float(t1))
        if s is None or not self._ranges:
            return
        idx = len(self._ranges) - 1                             # 預設:自訂
        for i, (kind, a, b) in enumerate(self._ranges):
            if kind != RANGE_CUSTOM and abs(a - t0) <= _TOL_S and abs(b - t1) <= _TOL_S:
                idx = i
                break
        self.cmb_range.blockSignals(True)
        self.cmb_range.setCurrentIndex(idx)
        self.cmb_range.blockSignals(False)
        self.lbl_range.setText(s.span_text(t0, t1, 1))

    def range_kind(self) -> str:
        i = self.cmb_range.currentIndex()
        return self._ranges[i][0] if 0 <= i < len(self._ranges) else ""

    # ---------------- 忙碌條 ----------------
    def set_busy(self, on: bool, text: str = "", done: int = 0, total: int = 0) -> None:
        self.lbl_busy.setVisible(on)
        self.bar.setVisible(on)
        if not on:
            self.lbl_busy.setText("")
            return
        self.lbl_busy.setText(text or "分析中…")
        if total > 0:
            self.bar.setRange(0, total)
            self.bar.setValue(min(done + 1, total))
        else:
            self.bar.setRange(0, 0)
