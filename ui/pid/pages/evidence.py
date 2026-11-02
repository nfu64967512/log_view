"""追蹤 / 馬達 / Yaw 三個證據頁共用的骨架與小工具。

* ``EvidencePage``:佔位文字(沒有 log / 分析中 / 不適用 / 失敗)與內容的切換、視窗下拉選單、chip 列、``state`` / ``state_tip``(給內層分頁標籤的狀態符號)、
  ``shown`` 訊號(頁面真的顯示出來才發;面板據此惰性啟動這一頁的背景工作——分頁藏著時絕不啟動)。
  **每一張圖在沒有資料時都呼叫 ``show_placeholder``**(``figures()``)；頁面是 ``QTabWidget`` 的真實子元件,所以 ``PlotWidget`` 的延後繪製會在 ``showEvent`` 補畫。
* ``empty_reason``:分析器沒有產出視窗時,**真正的原因**(取自分析器自己的 ``error`` / ``segment_limitations``)，不是一句通用的『沒有資料』；
  使用者指定了區間(『重新分析』的自訂範圍)卻沒有視窗時,原因是『指定區間內沒有解鎖且在空中的區段』——分析器對整份 log 的限制(例如沒有 BAT)與這個區間無關,另列一行『這份 log 的限制』。
  分析器的字句是為命令列寫的(『請用 --t0/--t1 指定』)，在這一層換成 GUI 的操作(``style.gui_text``)。
* ``in_flight`` / ``EvidencePage.range_chips``:指定區間沒有被事件切段的『空中』區間完全涵蓋 → 琥珀色『指定區間(未驗證在空中)』chip 並讓分頁標籤是 ▲
  (停在地上的區間會畫出怠速的 1000 µs 輸出與 +0 µs 的箭頭，看起來像完美平衡);三個證據頁、兩種機型一致。
* ``ground_tail_span``:視窗尾端與『落地偵測缺失』的空中區間重疊的位置(與分析器 ``rate.tail_note`` 同一個判斷；數字取自事件切段產物的 ``flying`` 細節)，
  給圖上畫斜線帶與警告 chip 用。
* ``MetricTile``:一個指標磚(小標題 + 大數字 + 一行補充)。
"""
from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFrame, QLabel, QStackedWidget, QVBoxLayout, QWidget

from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_WARN

from ... import theme
from ...plots import PlotWidget
from ..session import PidSession
from ..style import STATUS_DONE, FlowLayout, chip, gui_text

#: 預設視窗的 t0 / t1 比對容許誤差(左側欄的起訖欄位只有 0.01 s 的精度)
RANGE_TOL_S = 0.05
GROUND_WARN = "▲ 視窗含落地／地面段"
PRELIM = "初步"
CUSTOM_CHIP = "指定區間"
UNVERIFIED_RANGE = "指定區間(未驗證在空中)"
UNVERIFIED_RANGE_TIP = ("這個區間是『重新分析』時指定的，不是分析器依解鎖與空中證據選的預設視窗；它沒有被事件切段的『空中』區間完全涵蓋——區間內可能含地面怠速或起降暫態，"
                        "數字(例:停在地上的馬達輸出 1000 µs、+0 µs 的不平衡)不代表飛行中的狀況。")
NO_WINDOW_IN_RANGE = "指定區間內沒有解鎖且在空中的區段"
LOG_LIMITS_PREFIX = "\n這份 log 的限制:"


def empty_reason(data: dict[str, Any], kind: str = "", custom: bool = False) -> str | None:
    """分析器沒有可畫的內容時的原因文字；有內容回 None。順序:``error``(缺訊息、不支援的機型…)→ 沒有視窗時的 ``segment_limitations``(沒有解鎖 / 起飛證據…)→ ``limitations`` → 通用句。

    ``custom`` = 使用者指定了區間(『重新分析』的自訂範圍)：沒有視窗的真正原因是『指定區間內沒有解鎖且在空中的區段』——``segment_limitations`` 是整份 log 的限制
    (例:沒有 BAT)，不是這個區間空的原因，所以另起一行『這份 log 的限制』；其中『請自己指定區間』的建議對已經指定區間的使用者沒有意義，略過。
    字句裡的命令列旗標換成 GUI 的操作(``style.gui_text``)。"""
    if data.get("error"):
        return gui_text(str(data["error"]))
    if data.get("windows"):
        return None
    lim = [gui_text(str(x)) for x in (data.get("segment_limitations") or ())] or [gui_text(str(x)) for x in (data.get("limitations") or ())]
    if custom:
        lim = [x for x in lim if "自訂" not in x]
        return NO_WINDOW_IN_RANGE + ((LOG_LIMITS_PREFIX + "；".join(lim[:2])) if lim else "")
    if lim:
        return "；".join(lim[:3])
    return "沒有可分析的區段(沒有解鎖且在空中的非特殊模式區段，或樣本太少)"


def in_flight(t0: float, t1: float, seg: dict[str, Any] | None) -> bool | None:
    """區間 ``[t0, t1]``(絕對秒)是否被事件切段產物的某個『空中』區間(``flying``)完全涵蓋(容許 ``RANGE_TOL_S``)；沒有事件切段 → None(不知道)。
    只看切段產物，不重新判斷空中。"""
    if not seg:
        return None
    for s in seg.get("segments", ()):
        if s.get("kind") == "flying" and float(s["start_s"]) - RANGE_TOL_S <= t0 and t1 <= float(s["end_s"]) + RANGE_TOL_S:
            return True
    return False


def ground_tail_span(t0: float, t1: float, seg: dict[str, Any] | None) -> tuple[float, float, float] | None:
    """視窗 ``[t0, t1]`` 的尾端落在『落地偵測缺失』的空中區間尾端 → ``(油門歸零的時刻, 空中區間終點, 地面段秒數)``(絕對秒)；否則 None。
    判斷條件與分析器 ``pid_advisor.rate.tail_note`` 相同(視窗與該 flying 區間重疊且終點相差 ≤ 1 s)。"""
    if not seg:
        return None
    for s in seg.get("segments", ()):
        d = s.get("detail") or {}
        if s.get("kind") == "flying" and "ground_tail_s" in d and t0 < s["end_s"] and t1 > s["start_s"] and abs(t1 - s["end_s"]) <= 1.0:
            return float(d["throttle_zero_from_s"]), float(s["end_s"]), float(d["ground_tail_s"])
    return None


def ground_chip(note: str | None, span: tuple[float, float, float] | None):
    """視窗含地面段的警告 chip(文字短，完整原文放 tooltip);沒有警告回 None。"""
    if not note and span is None:
        return None
    text = GROUND_WARN + (f" {span[2]:.0f} s" if span is not None else "")
    return chip(text, theme.S_WARN, note or "視窗尾端與落地偵測缺失的空中區間重疊：這個視窗的指標可能被落地／翻覆的暫態主導")


class MetricTile(QFrame):
    """指標磚:小標題 + 大數字 + 一行補充(可為空)。``set_value`` 之外不放任何邏輯:數字由頁面從分析產物取。"""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("MetricTile")
        self.setStyleSheet(f"QFrame#MetricTile{{background:{theme.PANEL};border:1px solid {theme.BORDER};border-radius:8px;}}"
                           f"QFrame#MetricTile QLabel{{background:transparent;}}")
        v = QVBoxLayout(self)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(0)
        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"color:{theme.MUTED};font-size:8.5pt;")
        self.lbl_value = QLabel("—")
        self.lbl_value.setStyleSheet(f"color:{theme.INK};font-size:16pt;font-weight:600;")
        self.lbl_sub = QLabel("")
        self.lbl_sub.setStyleSheet(f"color:{theme.MUTED};font-size:8.5pt;")
        for w in (self.lbl_title, self.lbl_value, self.lbl_sub):
            v.addWidget(w)
        self.setMinimumHeight(66)

    def set_value(self, value: str, sub: str = "", tip: str = "", dim: bool = False, badge: str = "") -> None:
        self.lbl_value.setText(value)
        self.lbl_value.setStyleSheet(f"color:{theme.MUTED if dim else theme.INK};font-size:16pt;font-weight:600;")
        self.lbl_sub.setText((badge + " " if badge else "") + sub)
        self.lbl_sub.setStyleSheet(f"color:{theme.S_WARN if badge else theme.MUTED};font-size:8.5pt;")
        self.setToolTip(tip)

    def texts(self) -> list[str]:
        return [self.lbl_title.text(), self.lbl_value.text(), self.lbl_sub.text()]


class EvidencePage(QWidget):
    """證據頁的共同骨架。子類實作 ``_build_body(layout)``(建立控制列以下的內容)、``figures()``、``_show(ev, session, profile, seg, follow)``。"""

    shown = pyqtSignal()           # 頁面真的顯示出來(內層分頁被選到、而且整個面板看得到)

    #: 子類覆寫:分析種類(``rate`` / ``balance`` / ``yaw``)與沒有 log 時的佔位文字
    kind = ""
    MSG_NO_LOG = "載入 log 後,切到這個分頁顯示"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""              # 目前顯示的佔位文字(空字串 = 正在顯示圖)
        self.windows: list[dict[str, Any]] = [] # 分析器的視窗 dict(下拉選單同序)
        self.data: dict[str, Any] | None = None
        self.session: PidSession | None = None
        self.profile = None
        self.seg: dict[str, Any] | None = None
        self.evidence = None
        self._fig_ph = True                     # 每張圖目前顯示的是『單一文字的佔位』(換佔位文字只改字串,不重建圖面:一頁最多 3 張圖,重建要 ~7 ms 一張)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        root.addWidget(self.stack)
        self.lbl_placeholder = QLabel("")
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_placeholder.setWordWrap(True)
        self.lbl_placeholder.setStyleSheet(f"color:{theme.MUTED};font-size:11pt;background:{theme.SURFACE};padding:24px;")
        self.stack.addWidget(self.lbl_placeholder)
        body = QWidget()
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(10, 8, 10, 8)
        self.body_layout.setSpacing(8)
        self.cmb_window = QComboBox()
        self.cmb_window.setMinimumWidth(210)
        self.cmb_window.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.cmb_window.setToolTip("分析視窗(取自分析器；範圍選擇器選到同一個視窗時會跟著切換)")
        self.chip_host = QWidget()
        self.chip_flow = FlowLayout(self.chip_host, 6)
        self._build_body(self.body_layout)
        self.stack.addWidget(body)
        self.clear()

    # ---------------- 子類實作 ----------------
    def _build_body(self, layout: QVBoxLayout) -> None:
        raise NotImplementedError

    def figures(self) -> list[PlotWidget]:
        raise NotImplementedError

    def _show(self, ev, session: PidSession, profile, seg, follow: tuple[float, float] | None) -> None:
        raise NotImplementedError

    # ---------------- 佔位 ----------------
    def _drop_refs(self) -> None:
        """回到佔位時放掉上一份 log 的所有參照。``session`` 帶著整份 ``LogIndex``(1 GB 的 log 約 3 GB)：留著它就不會因為換 log 而釋放(實測 log 121 → Hero 之後 RSS 3.7 GB、
        只有每頁都重新看過才降到 0.5 GB)。子類覆寫以放掉自己的檢視物件。"""
        self.session = self.profile = self.seg = self.evidence = None

    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.data = None
        self.windows = []
        self._drop_refs()
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.lbl_placeholder.setText(text)
        self.stack.setCurrentIndex(0)
        self.set_chips([])
        for f in self.figures():
            if self._fig_ph and len(f.fig.axes) == 1 and len(f.fig.axes[0].texts) == 1:
                f.fig.axes[0].texts[0].set_text(text)        # 已經是佔位:只換文字
                f._request_draw()
            else:
                f.show_placeholder(text)                       # 圖上有結果:清掉換成佔位
        self._fig_ph = True

    def clear(self, text: str = "") -> None:
        self._placeholder(text or self.MSG_NO_LOG)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    # ---------------- 結果 ----------------
    def set_result(self, ev, session: PidSession, profile, seg: dict[str, Any] | None, follow: tuple[float, float] | None = None) -> None:
        """J2 / J3 / J4 的結果到了:畫圖，或寫出為什麼沒有圖(不適用 / 沒有視窗 / 缺訊息)。``follow`` = 範圍選擇器目前的起訖(選到同一個視窗就跟著)。"""
        if ev.note:
            self.show_na(ev.note)
            self.evidence = ev                     # 不適用也留著這次的結果(只有分析數字與降採樣陣列，沒有 LogIndex 的參照；佔位已放掉 session / profile / seg)
            return
        data = ev.data or {}
        reason = empty_reason(data, self.kind, custom=ev.t0 is not None)
        if reason is not None:
            self.show_na(reason)
            self.evidence = ev
            return
        self.evidence = ev
        self.session, self.profile, self.seg = session, profile, seg
        self._fig_ph = False
        self.data = data
        self.windows = list(data["windows"])
        self.placeholder_text = ""
        self.stack.setCurrentIndex(1)
        self._show(ev, session, profile, seg, follow)

    # ---------------- 視窗與 chip ----------------
    def _fill_windows(self, labels: list[str], index: int) -> None:
        self.cmb_window.blockSignals(True)
        self.cmb_window.clear()
        self.cmb_window.addItems(labels)
        self.cmb_window.setCurrentIndex(max(0, min(index, len(labels) - 1)))
        self.cmb_window.blockSignals(False)

    def window_index(self) -> int:
        return max(0, self.cmb_window.currentIndex())

    def match_window(self, t0: float, t1: float) -> int | None:
        for i, w in enumerate(self.windows):
            if abs(float(w["t0"]) - t0) <= RANGE_TOL_S and abs(float(w["t1"]) - t1) <= RANGE_TOL_S:
                return i
        return None

    def follow_range(self, t0: float, t1: float) -> bool:
        """範圍選擇器 / 左側欄的起訖剛好等於某個分析視窗 → 切到它(其他情況維持原樣)。"""
        i = self.match_window(t0, t1)
        if i is None or not self.windows or self.stack.currentIndex() != 1:
            return False
        if i != self.cmb_window.currentIndex():
            self.cmb_window.setCurrentIndex(i)          # 會觸發 currentIndexChanged → 重畫
        return True

    def set_chips(self, items) -> None:
        """chip 列:items = QLabel(``style.chip``)的序列。"""
        flow = self.chip_flow
        while flow.count():
            it = flow.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.chip_labels = [c for c in items if c is not None]
        for c in self.chip_labels:
            flow.addWidget(c)
        self.chip_host.updateGeometry()

    def window_label(self, i: int) -> str:
        w = self.windows[i]
        s = self.session
        span = s.span_text(w["t0"], w["t1"]) if s is not None else f"{w['t0']:.0f}–{w['t1']:.0f} s"
        return f"{w['label']} {span}"

    def set_page_state(self, warn_tips: list[str]) -> None:
        """分頁標籤的狀態符號:有任何警告(分析器旗標了發現、這頁有限制、指定區間未驗證在空中) → ▲(原因放 tooltip)，否則是中性的『已分析』。
        **不是綠色的『正常』**：頁面沒有旗標不等於這架飛機沒問題(追蹤頁沒有判定門檻、馬達頁只量不對稱)。"""
        self.state = STATUS_WARN if warn_tips else STATUS_DONE
        self.state_tip = chr(10).join(warn_tips)

    # ---------------- 指定區間 ----------------
    def range_unverified(self, w: dict[str, Any]) -> bool:
        """這個視窗是使用者指定的區間、而且沒有被事件切段的空中區間涵蓋。預設視窗(分析器依空中證據選的)永遠是 False。"""
        ev = self.evidence
        return bool(ev is not None and ev.t0 is not None and in_flight(float(w["t0"]), float(w["t1"]), self.seg) is not True)

    def range_chips(self, w: dict[str, Any]) -> list:
        """視窗來源 chip(Copter 的 ``window_source``)與指定區間 chip，三個證據頁、兩種機型一致:
        未驗證 → 琥珀色『指定區間(未驗證在空中)』(分析器自己標了『未驗證』時用它的字、也轉琥珀色)；指定區間且被空中區間涵蓋 → 中性『指定區間』。"""
        out = []
        src = str(w.get("window_source") or "")
        src_unverified = "未驗證" in src
        if src:
            out.append(chip(("▲ " if src_unverified else "") + src, theme.S_WARN if src_unverified else None, UNVERIFIED_RANGE_TIP if src_unverified else "這個視窗的空中證據來源"))
        ev = self.evidence
        if ev is not None and ev.t0 is not None and not src_unverified:
            if self.range_unverified(w):
                out.append(chip("▲ " + UNVERIFIED_RANGE, theme.S_WARN, UNVERIFIED_RANGE_TIP))
            else:
                out.append(chip(CUSTOM_CHIP, None, "『重新分析』時使用的自訂區間(不是預設視窗)；整段都在事件切段的空中區間內"))
        return out

    def range_warns(self) -> list[str]:
        """分頁標籤 ▲ 的原因:每個未驗證在空中的指定區間視窗一行。"""
        return [f"{w['label']}:{UNVERIFIED_RANGE}" for w in self.windows if self.range_unverified(w)]

    # ---------------- 顯示事件 / 游標 ----------------
    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        self.shown.emit()

    def set_time(self, t) -> None:        # 預設沒有游標;有時間軸的頁面覆寫
        return None

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        """頁面上看得到的文字(測試的文字預算用):標籤、按鈕、下拉選單目前項、chip；子類再加上圖上的文字。"""
        out: list[str] = []
        if self.stack.currentIndex() == 0:
            return [self.lbl_placeholder.text()]
        out.append(self.cmb_window.currentText())
        out += [c.text() for c in getattr(self, "chip_labels", [])]
        return out


__all__ = ["CUSTOM_CHIP", "EvidencePage", "GROUND_WARN", "MetricTile", "NO_WINDOW_IN_RANGE", "PRELIM", "RANGE_TOL_S", "UNVERIFIED_RANGE", "empty_reason", "ground_chip",
           "ground_tail_span", "in_flight"]
