"""「看板」頁(PID 分頁的預設頁;改版計畫 2):把 ``ui.pid.board_model`` 的卡片模型畫在計畫 1 的 ``WidgetBoard`` 上。

* 卡片:Roll / Pitch / Yaw Rate PID、追蹤圖、油門 / 高度 PID、馬達出力、調參順序、濾波(key 依序 ``roll pitch yaw track thr motors steps filter``)。
  每張卡 = 小灰標題 → 一句粗體結論 → 內容;狀態是「符號 + 文字」。這一頁不算任何數字,只排版模型。
* 追蹤圖:目標實線(``theme.C_REF``)、實際虛線(``theme.C_EST``),線尾直接標名稱,滑鼠移上去讀數值(``TrackChart.readout``)。
* 草案:``gate.requires_ack`` 時頁頂出現「我了解這是未查證草案」勾選框(與參數頁的勾選同一個狀態,由面板同步);沒勾之前模型裡就沒有建議值(D6)。
* 頁面契約同其他 PID 頁(``state`` / ``state_tip`` / ``placeholder_text``、``clear`` / ``show_pending`` / ``show_na`` / ``show_failure``、
  ``set_time``、``export_png``、``texts()``、``shown``)。看板由引擎 A 驅動,不吃 J1 的佔位(面板不把它列進 ``_status_pages``)。
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
from PyQt6.QtCore import QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QStackedWidget, QVBoxLayout,
                             QWidget)

from core.pid_types import STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_WARN

from ... import theme
from ...board import BoardCard, WidgetBoard
from ...plots import PlotWidget, _style_axes
from .. import board_model as bm
from ..style import STATUS_DONE, gui_text
from .params import ACK_TEXT

MSG_NO_LOG = "載入 log 後，這裡顯示 PID 看板"
MSG_NO_FLIGHT = bm.MSG_NO_FLIGHT
MSG_WAIT_BALANCE = "等馬達分析…"
DRAFT_TIP = "草案（啟發式，未經證據驗證）"
_CARDS = (("roll", "Roll Rate PID", 4), ("pitch", "Pitch Rate PID", 4), ("yaw", "Yaw Rate PID", 4), ("track", "追蹤圖：目標 vs 實際", 8),
          ("thr", "油門 / 高度 PID", 4), ("motors", "馬達出力", 4), ("steps", "調參順序", 4), ("filter", "濾波", 4))
_LEVEL_RANK = {"none": 0, "warn": 1, "crit": 2}


def _label(text: str = "", color: str = theme.INK_2, size: float = 10.0, bold: bool = False, wrap: bool = True) -> QLabel:
    lab = QLabel(text)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    lab.setWordWrap(wrap)
    lab.setStyleSheet(f"color:{color};background:transparent;font-size:{size}pt;{'font-weight:600;' if bold else ''}")
    return lab


class TableBody(QWidget):
    """「項目 / 現在 / 建議」三欄表 + 一行說明(Rate、油門、濾波卡)。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.lbl_line = _label()
        v.addWidget(self.lbl_line)
        self._host = QWidget()
        self._grid = QGridLayout(self._host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(10)
        self._grid.setVerticalSpacing(6)
        self._grid.setColumnStretch(0, 1)
        v.addWidget(self._host)

    def set_card(self, card: bm.Card) -> None:
        self.lbl_line.setText(card.line)
        self.lbl_line.setVisible(bool(card.line))
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        for c, h in enumerate(("項目", "現在", "建議")):
            lab = _label(h, theme.MUTED, 9.0, wrap=False)
            if c:
                lab.setAlignment(Qt.AlignmentFlag.AlignRight)
            self._grid.addWidget(lab, 0, c)
        for r, row in enumerate(card.rows, start=1):
            name = _label(row.label, theme.INK_2, wrap=False)
            name.setToolTip(f"{row.param}：{row.tip}" if row.tip and row.tip != row.param else row.param)
            cur = _label(row.current, theme.INK, wrap=False)
            sug = _label(row.suggested, theme.S_WARN if row.changed else theme.MUTED, bold=row.changed, wrap=False)
            for lab in (cur, sug):
                lab.setAlignment(Qt.AlignmentFlag.AlignRight)
                lab.setStyleSheet(lab.styleSheet() + "font-family:Consolas,'Cascadia Mono',monospace;")
            self._grid.addWidget(name, r, 0)
            self._grid.addWidget(cur, r, 1)
            self._grid.addWidget(sug, r, 2)


class TrackChart(PlotWidget):
    """一軸的目標(實線)/ 實際(虛線)角速度;線尾直接標名稱,滑鼠移上去讀數值。"""

    def __init__(self, parent=None):
        self.axis = ""
        self.line_target = self.line_actual = None
        self._track: bm.Track | None = None
        self._tb = 0.0
        self._ax = self._vline = self._tip = None
        super().__init__(parent, toolbar=False)
        self.setMinimumHeight(220)
        self.canvas.mpl_connect("motion_notify_event", self._on_move)

    def show_track(self, track: bm.Track | None, t_base: float) -> None:
        self._track, self._tb = track, float(t_base)
        self.axis = track.axis if track is not None else ""
        if track is None:
            self.line_target = self.line_actual = None
            self.show_placeholder("這一軸沒有可分析的資料")
            return
        self._redraw(self._draw)

    def _draw(self) -> None:
        tr = self._track
        x = tr.t - self._tb
        ax = self.fig.add_subplot(111)
        _style_axes(ax)
        self.line_target, = ax.plot(x, tr.des, color=theme.C_REF, lw=1.6, linestyle="-")
        self.line_actual, = ax.plot(x, tr.act, color=theme.C_EST, lw=1.6, linestyle="--")
        ax.set_ylabel(tr.unit, color=theme.MUTED)
        for arr, name, col, dy in ((tr.des, "目標", theme.C_REF, 8), (tr.act, "實際", theme.C_EST, -12)):
            ok = np.flatnonzero(np.isfinite(arr))
            if ok.size:
                ax.annotate(name, (x[ok[-1]], arr[ok[-1]]), xytext=(-4, dy), textcoords="offset points", ha="right",
                            color=col, fontsize=9)
        self._vline = ax.axvline(np.nan, color=theme.INK, lw=0.8)
        self._tip = ax.text(0.01, 0.97, "", transform=ax.transAxes, va="top", ha="left", fontsize=9, color=theme.INK,
                            bbox={"boxstyle": "round,pad=0.4", "facecolor": theme.NAV, "edgecolor": theme.BORDER})
        self._ax = ax
        self.fig.tight_layout()

    def readout(self, x_rel: float) -> str:
        tr = self._track
        if tr is None or len(tr.t) == 0:
            return ""
        x = tr.t - self._tb
        i = int(np.nanargmin(np.abs(x - float(x_rel))))
        d, a = tr.des[i], tr.act[i]
        fmt = (lambda v: "—" if not np.isfinite(v) else f"{v:.0f}")
        return f"{x[i]:.2f} s  目標 {fmt(d)} {tr.unit}  實際 {fmt(a)} {tr.unit}"

    def _on_move(self, ev) -> None:
        if self._ax is None or ev.inaxes is not self._ax or ev.xdata is None:
            return
        self._vline.set_xdata([ev.xdata, ev.xdata])
        self._tip.set_text(self.readout(ev.xdata))
        self.canvas.draw_idle()


class BoardPage(QWidget):
    shown = pyqtSignal()
    ackChanged = pyqtSignal(bool)

    def __init__(self, parent=None, settings: QSettings | None = None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self._report = None
        self._t_base = 0.0
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 6, 4, 4)
        lay.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.btn_edit = QPushButton("編排版面")
        self.btn_edit.setCheckable(True)
        self.btn_edit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_edit.toggled.connect(lambda on: self.board.set_edit(on))
        top.addWidget(self.btn_edit)
        self.chk_ack = QCheckBox(ACK_TEXT)
        self.chk_ack.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.chk_ack.setToolTip("QuadPlane 的建議是未經證據驗證的啟發式草案:勾選後才顯示建議值(每換一份 log 就重設)")
        self.chk_ack.toggled.connect(lambda on: self.ackChanged.emit(bool(on)))
        self.chk_ack.hide()
        top.addWidget(self.chk_ack)
        self.lbl_scope = _label("", theme.MUTED, 9.0, wrap=False)
        top.addWidget(self.lbl_scope, 1)
        lay.addLayout(top)

        self.stack = QStackedWidget()
        self.lbl_placeholder = _label("", theme.MUTED, 11.0)
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.lbl_placeholder)
        self.board = WidgetBoard("pid", settings=settings)
        self.stack.addWidget(self.board)
        lay.addWidget(self.stack, 1)

        self.tables: dict[str, TableBody] = {}
        self.cards: dict[str, BoardCard] = {}
        for key, title, span in _CARDS:
            body = self._make_body(key)
            self.cards[key] = self.board.add_card(BoardCard(key, title, body, span=span))
        self.board.restore()
        self.clear()

    # ---------------- 卡片內容 ----------------
    def _make_body(self, key: str) -> QWidget:
        if key in ("roll", "pitch", "yaw", "thr", "filter"):
            self.tables[key] = TableBody()
            return self.tables[key]
        if key == "track":
            return self._make_track()
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        if key == "motors":
            self.lbl_motors = _label()
            v.addWidget(self.lbl_motors)
            self._motor_rows = QVBoxLayout()
            self._motor_rows.setSpacing(6)
            v.addLayout(self._motor_rows)
        else:
            self._step_rows = QVBoxLayout()
            self._step_rows.setSpacing(4)
            v.addLayout(self._step_rows)
        return w

    def _make_track(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(4)
        self.axis_buttons: dict[str, QPushButton] = {}
        for a in bm.AXES:
            b = QPushButton(a.capitalize())
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.clicked.connect(lambda _=False, ax=a: self._show_axis(ax))
            self.axis_buttons[a] = b
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        self.chart = TrackChart()
        v.addWidget(self.chart, 1)
        tiles = QHBoxLayout()
        tiles.setSpacing(8)
        self.metric_labels: dict[str, QLabel] = {}
        for k, name in (("lag", "慢了"), ("rms", "平均誤差"), ("os", "衝過頭")):
            box = QWidget()
            box.setStyleSheet(f"background:{theme.INSET};border-radius:8px;")
            bv = QVBoxLayout(box)
            bv.setContentsMargins(10, 6, 10, 6)
            bv.addWidget(_label(name, theme.MUTED, 9.0, wrap=False))
            self.metric_labels[k] = _label("—", theme.INK, 13.0, bold=True, wrap=False)
            bv.addWidget(self.metric_labels[k])
            tiles.addWidget(box)
        v.addLayout(tiles)
        return w

    def _show_axis(self, axis: str) -> None:
        self.axis_buttons[axis].setChecked(True)
        tr = bm.track_series(self._report, axis) if self._report is not None else None
        self.chart.show_track(tr, self._t_base)
        vals = {"lag": (None if tr is None else tr.lag_ms, "{:.0f} ms"), "rms": (None if tr is None else tr.rms_err, "{:.1f} " + tr.unit if tr is not None else ""),
                "os": (None if tr is None else tr.overshoot_pct, "{:.0f} %")}
        for k, (v, fmt) in vals.items():
            self.metric_labels[k].setText("—" if v is None else fmt.format(v))

    @staticmethod
    def _clear_layout(lay) -> None:
        while lay.count():
            w = lay.takeAt(0).widget()
            if w is not None:
                w.deleteLater()

    def _set_steps(self, steps: tuple[bm.Step, ...]) -> None:
        self._clear_layout(self._step_rows)
        for s in steps:
            now = s.state == "now"
            row = QWidget()
            row.setStyleSheet(f"background:{'#2A220C' if now else 'transparent'};border-radius:8px;")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 6, 10, 6)
            h.addWidget(_label(f"{s.n}  {s.title}", theme.S_WARN if now else theme.INK_2, bold=now, wrap=False), 1)
            if now:
                h.addWidget(_label("現在", theme.S_WARN, 9.0, wrap=False))
            self._step_rows.addWidget(row)
        self.cards["steps"].set_headline("")

    def _apply(self, key: str, card: bm.Card) -> None:
        c = self.cards[key]
        c.set_status(card.status, card.level)
        c.set_headline(card.headline)
        if key in self.tables:
            self.tables[key].set_card(card)

    # ---------------- 資料 ----------------
    def set_data(self, report, gate, params: Mapping[str, Any] | None, t_base: float) -> None:
        self.chk_ack.setVisible(bool(gate is not None and gate.requires_ack))
        self.chk_ack.blockSignals(True)
        self.chk_ack.setChecked(bool(gate is not None and gate.requires_ack and gate.show_values))
        self.chk_ack.blockSignals(False)
        self._report, self._t_base = report, float(t_base)
        if report is None:
            self.clear()
            return
        if report.flight_s <= 0 or not report.axes:
            self.show_na(bm.na_reason(report))             # 引擎 A 自己說明為什麼沒有分析(不支援的機型、沒有欄位…)
            return
        self.lbl_scope.setText(f"範圍 {report.t0 - t_base:.1f} – {report.t1 - t_base:.1f} s")
        cards = [bm.rate_card(report, a, gate, params) for a in bm.AXES] + [bm.throttle_card(report, gate, params),
                                                                             bm.filter_card(report, gate, params)]
        for card in cards:
            self._apply(card.key, card)
        self._set_steps(bm.steps(report, gate))
        axis = next((a for a, b in self.axis_buttons.items() if b.isChecked()), "roll")
        self._show_axis(axis if axis in report.axes else next(iter(report.axes)))
        worst = max(cards, key=lambda c: _LEVEL_RANK.get(c.level, 0))
        state = {"crit": STATUS_BAD, "warn": STATUS_WARN}.get(worst.level, STATUS_DONE)
        tip = worst.status
        if gate is not None and gate.draft:
            state, tip = (STATUS_WARN if state == STATUS_DONE else state), DRAFT_TIP
        self.state, self.state_tip, self.placeholder_text = state, tip, ""
        self.stack.setCurrentIndex(1)

    def set_balance(self, balance: dict | None, note: str = "", status: str = "") -> None:
        """馬達卡。沒有產物時 ``note`` 是原因(只取第一行;失敗訊息後面是 traceback),``status`` 是「失敗」或「不適用」(空字串 = 等分析)。"""
        card = bm.motors_card(balance)
        self._clear_layout(self._motor_rows)
        c = self.cards["motors"]
        if card is None:
            c.set_status(status, "crit" if status == "失敗" else "none")
            c.set_headline("")
            first = gui_text(note).splitlines()[0] if note else ""
            self.lbl_motors.setText(first or MSG_WAIT_BALANCE)
            return
        c.set_status(card.status, card.level)
        c.set_headline(card.headline)
        self.lbl_motors.setText(card.line)
        top = max(abs(b[1]) for b in card.bars) or 1.0
        big = max(card.bars, key=lambda b: abs(b[2]))[0]
        for name, val, _dev in card.bars:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(_label(name, theme.INK_2, wrap=False))
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setRange(0, 1000)
            bar.setValue(int(1000 * abs(val) / top))
            bar.setFixedHeight(10)
            bar.setStyleSheet(f"QProgressBar{{background:{theme.INSET};border:none;border-radius:5px;}}"
                              f"QProgressBar::chunk{{background:{theme.S_WARN if name == big else '#93C5FD'};border-radius:5px;}}")
            h.addWidget(bar, 1)
            h.addWidget(_label(f"{val:.1f} {card.unit}", theme.INK, wrap=False))
            self._motor_rows.addWidget(row)

    # ---------------- 頁面契約 ----------------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.lbl_placeholder.setText(text)
        self.lbl_scope.setText("")
        self.stack.setCurrentIndex(0)

    def clear(self, text: str = "") -> None:
        self._report = None
        self._placeholder(text or MSG_NO_LOG)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        self.shown.emit()

    def set_time(self, t) -> None:          # 看板沒有播放游標
        return None

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        return [lab.text() for lab in self.findChildren(QLabel) if lab.text() and lab.isVisibleTo(self)]


__all__ = ["BoardPage", "TrackChart", "TableBody", "MSG_NO_LOG", "MSG_NO_FLIGHT"]
