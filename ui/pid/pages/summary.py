"""「摘要」頁(Stage 10,**內層預設頁**):一張 16:9 摘要卡(``ui.pid_card``,與命令列 ``pid card --png`` 同一套繪圖、同一個 ``SummaryModel``)。

* 卡片的模型由面板用 ``core.pid_summary.build_summary`` 從分析器產物建(這一頁不算任何東西);主圖畫 rate 的 ``SeriesSink`` 陣列。
  卡片上**沒有任何參數名稱或參數值**,每個數字都追得到分析器 JSON 的路徑(``SummaryModel.numbers``)。
* ``PidCardPlot`` 沿用 ``PlotWidget`` 的延後繪製(藏在別的分頁後時只記下,顯示時才畫);改變大小 150 ms 之後重畫(字級隨卡片縮放,同失事分頁的
  ``CrashCardPlot`` 做法——這裡**不匯入** ``ui/crash.py``)。**沒有播放游標**(摘要是靜態的)。
* 點檢查清單的一列 → ``evidenceRequested(EvidenceRef)``:面板切到那個分析的證據頁並跳到它的時間(``seekRequested``,不重跑引擎 A)。
* 佔位(沒有 log / 分析中 / 不適用 / 失敗)放掉模型與序列的參照;``state`` / ``state_tip`` 給內層分頁標籤:結論 ok 是中性的 ●『已分析』(沒有綠色的『正常』),
  其餘照結論(▲ 注意、■ 有問題、— 證據不足、✗ 分析失敗)。
"""
from __future__ import annotations

import traceback
from collections.abc import Mapping
from typing import Any

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_OK, EvidenceRef, SummaryModel

from ... import card_base, pid_card
from ...plots import PlotWidget
from ..style import STATUS_DONE, gui_text

CARD_RESIZE_MS = 150
SUMMARY_SIMULATED = "模擬資料(記憶體表格)沒有 .bin 位元組:摘要卡要用事件切段與證據分析,只有『調參』頁可用"
MSG_NO_LOG = "載入 log 後,切到這個分頁顯示摘要"


class PidCardPlot(PlotWidget):
    """摘要卡的畫布。``info`` = 上一次 ``pid_card.render_card`` 的回傳(畫了什麼;點擊對應用);``drawn`` = 完成的繪製次數(測試用)。
    延後繪製沿用 ``PlotWidget``;沒有游標(不覆寫 ``update_cursor``、不登記 animated artist)。"""

    evidenceClicked = pyqtSignal(object)          # EvidenceRef:點到的檢查列的出處

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self._args: tuple[SummaryModel, Mapping[str, Any]] | None = None      # (模型, sinks):目前顯示的卡片
        self._drawn_size: tuple[int, int] | None = None                         # 上次畫卡片時的畫布大小
        self.info: dict = {}
        self.drawn = 0
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(CARD_RESIZE_MS)
        self._resize_timer.timeout.connect(self._on_resized)
        self.canvas.mpl_connect("resize_event", self._on_resize_event)
        self.canvas.mpl_connect("button_press_event", self._on_press)

    def _on_resize_event(self, _ev) -> None:
        try:
            self._resize_timer.start()
        except RuntimeError:                       # 元件已被刪除(關閉視窗途中畫布才送出 resize)
            return

    def show_placeholder(self, text: str = "") -> None:
        self._args = None
        self.info = {}
        super().show_placeholder(text)

    def render(self, model, sinks) -> None:  # type: ignore[override]  # (PlotWidget.render 的慣例:不是 QWidget.render)
        self._args = (model, sinks)
        super().render(model, sinks)

    def draw_result(self, model, sinks) -> None:
        self.info = pid_card.render_card(model, self.fig, sinks=sinks)
        self._drawn_size = self._canvas_size()
        self.drawn += 1

    def _on_resized(self) -> None:
        try:
            if self._args is not None and self._canvas_size() != self._drawn_size:
                self._redraw(self.draw_result, *self._args)
        except RuntimeError:                       # 元件已被刪除(關閉視窗時計時器才到)
            return

    # ---------------- 點擊 → 證據 ----------------
    def row_at(self, x_px: float, y_px: float) -> dict | None:
        """畫布像素座標(matplotlib 的 ``event.x`` / ``event.y``,原點在左下)→ 點到的檢查列(``info['rows']`` 的一項);沒點到 / 還沒畫回 None。"""
        info = self.info
        if not info or not info.get("rows"):
            return None
        x0, y0, w, h = info["rect"]
        fw, fh = float(self.fig.bbox.width), float(self.fig.bbox.height)
        if fw <= 0 or fh <= 0 or w <= 0 or h <= 0:
            return None
        X = (x_px / fw - x0) / w * card_base.W
        Y = (y_px / fh - y0) / h * card_base.H
        for r in info["rows"]:
            a, b, c, d = r["bbox"]
            if a <= X <= c and b <= Y <= d:
                return r
        return None

    def _on_press(self, ev) -> None:
        try:
            if getattr(ev, "button", None) != 1 or ev.x is None or ev.y is None:
                return
            r = self.row_at(float(ev.x), float(ev.y))
            if r is not None and isinstance(r.get("evidence"), EvidenceRef):
                self.evidenceClicked.emit(r["evidence"])
        except Exception:  # noqa: BLE001 — Qt 事件處理內未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()


class SummaryPage(QWidget):
    """摘要頁:一張摘要卡 + 佔位。頁面契約同其他 PID 頁(``state`` / ``state_tip`` / ``placeholder_text``、``clear`` / ``show_pending`` / ``show_na`` /
    ``show_failure``、``set_time``(沒有游標:什麼都不做)、``export_png``、``texts()``、``shown`` 訊號)。"""

    shown = pyqtSignal()                       # 頁面真的顯示出來(面板據此啟動摘要需要的證據分析;藏著時絕不啟動)
    evidenceRequested = pyqtSignal(object)     # EvidenceRef(點檢查清單的一列)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.card = PidCardPlot()
        self.card.evidenceClicked.connect(self.evidenceRequested)
        lay.addWidget(self.card)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""               # 目前顯示的佔位文字(空字串 = 正在顯示卡片)
        self.model: SummaryModel | None = None
        self.sinks: Mapping[str, Any] = {}
        self.clear()

    # ---------------- 佔位 ----------------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.model = None
        self.sinks = {}
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.card.show_placeholder(text)

    def clear(self, text: str = "") -> None:
        self._placeholder(text or MSG_NO_LOG)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    # ---------------- 卡片 ----------------
    def set_model(self, model: SummaryModel, sinks: Mapping[str, Any]) -> None:
        """畫一張摘要卡。模型與序列都和上一張相同(面板的重建計時器多觸發了一次)就不重畫。"""
        sinks = dict(sinks or {})
        if (self.placeholder_text == "" and self.model is not None and self.model == model and set(self.sinks) == set(sinks)
                and all(self.sinks[k] is sinks[k] for k in sinks)):
            return
        self.model = model
        self.sinks = sinks
        self.state = STATUS_DONE if model.verdict == STATUS_OK else model.verdict          # 沒有旗標 = 中性的『已分析』,不是『正常』
        self.state_tip = model.headline
        self.placeholder_text = ""
        self.card.render(model, sinks)

    def save_card_png(self, path: str) -> str | None:
        """摘要卡存成 1600×900 PNG(``pid_card.save_card_png``,與畫面上的卡片同一套繪圖,不受視窗大小影響;補上 ``.png``)。沒有卡片 / 存檔失敗 → None。"""
        if self.model is None:
            return None
        if not str(path).lower().endswith(".png"):
            path = str(path) + ".png"
        try:
            pid_card.save_card_png(self.model, str(path), sinks=self.sinks)
        except Exception:  # noqa: BLE001 — 存檔失敗只回報(None),不讓 Qt 事件處理中止程式
            traceback.print_exc()
            return None
        return str(path)

    # ---------------- 頁面契約 ----------------
    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        self.shown.emit()

    def set_time(self, t) -> None:          # 摘要卡沒有播放游標
        return None

    def export_png(self, path: str) -> bool:
        """目前頁存成 PNG:有卡片 → 恰好 1600×900 的摘要卡;佔位 → 截圖。"""
        if self.model is not None:
            return self.save_card_png(path) is not None
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        """畫面上的文字(延後的繪製先做完)。"""
        self.card.flush_draw()
        return [t.get_text() for t in card_base.drawn_texts(self.card.fig)]


__all__ = ["CARD_RESIZE_MS", "MSG_NO_LOG", "PidCardPlot", "SUMMARY_SIMULATED", "SummaryPage"]
