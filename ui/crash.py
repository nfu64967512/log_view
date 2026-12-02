"""「失事分析」頁(改版計畫 4):小工具板。結論、可能原因、事情經過、證據圖、下次怎麼做;摘要圖與完整報告是預設收起的卡。

分析在背景執行緒做(main_window 負責);這裡只負責顯示。
  seekRequested(t_abs)    事情經過點一列 → 播放頭跳到該時刻(log 絕對秒)
  analyzeRequested()      「重新分析」
摘要圖由 ui.crash_card 畫(純 matplotlib,CLI `crash --png` 也用同一個);「存 PNG」固定輸出 1600×900,和卡片收起與否無關。
"""
from __future__ import annotations

import os

import numpy as np
from PyQt6.QtCore import QSettings, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                             QPushButton, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget)

from . import crash_card, crash_model, theme
from .board import BoardCard, WidgetBoard
from .plots import PlotWidget, _in_range, _set_vline, _style_axes

CARD_RESIZE_MS = 150      # 改變大小後多久重畫摘要圖(字級跟著卡片縮放,拖拉視窗時不要每一步都重畫)

_TAG_ZH = {"precursor": "先兆", "development": "發展", "consequence": "後果", "post_crash": "事後",
           "ground_info": "地面", "standing": "持續狀態", "": ""}
_TAG_COLOR = {"precursor": theme.S_WARN, "development": theme.S_SERIOUS, "consequence": theme.S_CRIT,
              "post_crash": theme.MUTED, "ground_info": theme.MUTED}
_STATUS_ZH = {"ranked": "第一名", "contributing": "貢獻因素", "minor": "次要", "ruled_out": "已排除",
              "not_applicable": "不適用", "no_evidence": "無證據", "candidate": "候選(無法確定)"}
_LEVEL_COLOR = {"crit": theme.S_CRIT, "warn": theme.S_WARN, "out": theme.MUTED}
_ANCHOR_LINES = (("t_touch", "觸地", theme.C_REF), ("t_warn", "誤差>10°", theme.S_WARN),
                 ("t_loss", "誤差>30°", theme.S_SERIOUS), ("t_first_hit", "硬撞擊", theme.S_CRIT),
                 ("t_detect", "判定失事", theme.C_ERR))


def _clk(t) -> str:
    """相對秒(和偵測器說明文字一致)。"""
    return "—" if t is None else f"{float(t):.1f} s"


class EvidencePlot(PlotWidget):
    """共用時間軸的證據圖:姿態、高度 / 油門、馬達、撞擊加速度、EKF 測試比;陰影 = 先兆 / 發展 / 後果。"""

    def draw_result(self, rep, logdata):
        self.t_base = tb = float(logdata.t_base)
        ix = logdata.index
        a = rep.anchors

        def ser(key):
            s = ix.series(key) if ix is not None else None
            return None if s is None else (np.asarray(s[0], dtype=float) - tb, np.asarray(s[1], dtype=float))

        lo = (a.t_first_anomaly if a.t_first_anomaly is not None else (a.t_detect or 0.0)) - 30.0
        hi = (a.t_impact_peak if a.t_impact_peak is not None else (a.t_disarm or lo + 60.0)) + 5.0
        if rep.interval:
            lo = max(lo, rep.interval["t0"])
        self._rng = (lo, hi)
        axes = self.fig.subplots(5, 1, sharex=True)
        for ax in axes:
            ax.set_facecolor(theme.SURFACE)
            _style_axes(ax)

        def clip(s):
            if s is None:
                return None
            m = (s[0] >= lo - 1) & (s[0] <= hi + 1)
            return s[0][m], s[1][m]

        # P1 姿態
        ax = axes[0]
        R, P, DR, DP = (clip(ser(k)) for k in ("ANG.Roll", "ANG.Pitch", "ANG.DesRoll", "ANG.DesPitch"))
        if R is None:
            R, P, DR, DP = (clip(ser(k)) for k in ("ATT.Roll", "ATT.Pitch", "ATT.DesRoll", "ATT.DesPitch"))
        if R is not None:
            ax.plot(R[0], R[1], color=theme.C_REF, lw=1.2, label="Roll")
            if DR is not None:
                ax.plot(DR[0], DR[1], color=theme.C_REF, lw=1.0, ls="--", alpha=0.7, label="目標 Roll")
            if P is not None:
                ax.plot(P[0], P[1], color=theme.C_EST, lw=1.2, label="Pitch")
            if DP is not None:
                ax.plot(DP[0], DP[1], color=theme.C_EST, lw=1.0, ls="--", alpha=0.7, label="目標 Pitch")
            ax.legend(loc="upper left", ncols=4, fontsize=7)
        ax.set_ylabel("姿態(°)")

        # P2 高度 / 油門
        ax = axes[1]
        alt, crt, tho = clip(ser("CTUN.Alt")), clip(ser("CTUN.CRt")), clip(ser("CTUN.ThO"))
        if alt is not None:
            base = np.nanmedian(alt[1][alt[0] <= (rep.interval["t0"] + 3.0 if rep.interval else alt[0][0] + 3.0)]) \
                if rep.interval else 0.0
            ax.plot(alt[0], alt[1] - (base if np.isfinite(base) else 0.0), color=theme.C_REF, lw=1.3, label="高度(-解鎖時)")
        ax.set_ylabel("高度(m)")
        if tho is not None:
            ax2 = ax.twinx()
            ax2.plot(tho[0], tho[1], color=theme.C_ERR2, lw=1.1, label="油門 ThO")
            ax2.set_ylabel("ThO", color=theme.C_ERR2)
            ax2.set_ylim(0, 1)
            ax2.tick_params(colors=theme.MUTED)
        ax.legend(loc="upper left", fontsize=7)

        # P3 馬達
        ax = axes[2]
        tb_rc = ix.table("RCOU", None) if ix is not None else None
        n_drawn = 0
        if tb_rc is not None:
            t = np.asarray(tb_rc["t"], dtype=float) - tb
            m = (t >= lo - 1) & (t <= hi + 1)
            for k in range(1, 9):
                c = tb_rc.get(f"C{k}")
                if c is None:
                    continue
                v = np.asarray(c, dtype=float)
                if np.nanmax(v[m]) > 1150 if m.any() else False:
                    ax.plot(t[m], v[m], lw=1.0, label=f"M{k}")
                    n_drawn += 1
        if n_drawn:
            ax.legend(loc="upper left", ncols=6, fontsize=7)
        ax.set_ylabel("馬達輸出(µs)")

        # P4 撞擊加速度
        ax = axes[3]
        ax_, ay_, az_ = (clip(ser(f"IMU.Acc{c}")) for c in "XYZ")
        if ax_ is not None and ay_ is not None and az_ is not None and ax_[0].size == ay_[0].size == az_[0].size:
            mag = np.sqrt(ax_[1] ** 2 + ay_[1] ** 2 + az_[1] ** 2)
            ax.plot(ax_[0], mag, color=theme.C_ERR, lw=0.9, label="|加速度|")
            ax.axhline(20, color=theme.S_WARN, lw=0.8, ls=":")
            ax.axhline(40, color=theme.S_CRIT, lw=0.8, ls=":")
            ax.legend(loc="upper left", fontsize=7)
        ax.set_ylabel("|a| (m/s²)")

        # P5 EKF 測試比 + 來源組
        ax = axes[4]
        for key, col, lbl in (("XKF4.SV", theme.C_REF, "速度"), ("XKF4.SP", theme.C_EST, "位置"), ("XKF4.SH", theme.C_ERR2, "高度")):
            s = clip(ser(key))
            if s is not None:
                ax.plot(s[0], s[1], color=col, lw=1.0, label=lbl)
        ax.axhline(1.0, color=theme.S_CRIT, lw=0.8, ls=":")
        ss = clip(ser("XKFS.SS"))
        if ss is not None:
            ax3 = ax.twinx()
            ax3.step(ss[0], ss[1] + 1, where="post", color=theme.MUTED, lw=1.0)
            ax3.set_ylim(0.5, 3.5)
            ax3.set_yticks([1, 2, 3])
            ax3.set_ylabel("來源組", color=theme.MUTED)
            ax3.tick_params(colors=theme.MUTED)
        ax.set_ylabel("EKF 測試比")
        ax.legend(loc="upper left", ncols=3, fontsize=7)
        ax.set_xlabel("時間(秒,相對 log 起點)")

        # 因果陰影 + 錨點線
        for ax in axes:
            if a.t_warn is not None:
                ax.axvspan(lo, a.t_warn, color=theme.S_WARN, alpha=0.05, lw=0)
                if a.t_loss is not None:
                    ax.axvspan(a.t_warn, a.t_loss, color=theme.S_SERIOUS, alpha=0.08, lw=0)
                    ax.axvspan(a.t_loss, hi, color=theme.S_CRIT, alpha=0.07, lw=0)
            for name, lbl, col in _ANCHOR_LINES:
                v = getattr(a, name)
                if v is not None and lo <= v <= hi:
                    ax.axvline(v, color=col, lw=0.9, ls="--", alpha=0.9)
        for name, lbl, col in _ANCHOR_LINES:
            v = getattr(a, name)
            if v is not None and lo <= v <= hi:
                axes[0].annotate(lbl, xy=(v, 1.0), xycoords=("data", "axes fraction"), xytext=(2, -10),
                                 textcoords="offset points", fontsize=7, color=col, rotation=90, va="top")
        axes[0].set_xlim(lo, hi)
        axes[0].set_title("失事前後證據(陰影:先兆 → 發展 → 後果)")
        self._cur = [self._animated(ax.plot([], [], color=theme.INK, lw=1.1, zorder=9,
                                            transform=ax.get_xaxis_transform())[0]) for ax in axes]
        self.fig.tight_layout()

    def update_cursor(self, t):
        x = t - self.t_base if _in_range(t - self.t_base, *self._rng) else None
        for ln in self._cur:
            _set_vline(ln, x)
        return False


class CrashCardPlot(PlotWidget):
    """摘要圖:一張 16:9 圖卡(ui.crash_card)。沒有播放游標;改變大小時延後重畫(字級隨卡片縮放)。
    沿用 PlotWidget 的延後繪製:藏在別的分頁後時只記下,顯示時才畫。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self._args = None                  # (rep, logdata):目前顯示的報告
        self._drawn_size = None            # 上次畫卡片時的畫布大小
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(CARD_RESIZE_MS)
        self._resize_timer.timeout.connect(self._on_resized)
        self.canvas.mpl_connect("resize_event", lambda _e: self._resize_timer.start())

    def show_placeholder(self, text: str = ""):
        self._args = None
        super().show_placeholder(text)

    def render(self, rep, logdata):
        self._args = (rep, logdata)
        super().render(rep, logdata)

    def draw_result(self, rep, logdata):
        crash_card.render_card(rep, logdata, self.fig)
        self._drawn_size = self._canvas_size()

    def _on_resized(self):
        if self._args is not None and self._canvas_size() != self._drawn_size:
            self._redraw(self.draw_result, *self._args)


class CrashPanel(QWidget):
    """失事分析頁(改版計畫 4):小工具板。卡片 = 結論、可能原因、事情經過、證據圖、下次怎麼做;
    16:9 摘要圖與完整報告是預設收起的卡。文字與數字由 ``ui.crash_model`` 從報告組出,這裡只負責排版。"""
    seekRequested = pyqtSignal(float)
    analyzeRequested = pyqtSignal()

    def __init__(self, parent=None, *, settings: QSettings | None = None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 4)
        v.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(10)
        self.btn_edit = QPushButton("編排版面")
        self.btn_edit.setCheckable(True)
        self.btn_edit.setToolTip("移動、換寬、收起小工具,或從清單勾回")
        self.btn_analyze = QPushButton("重新分析")
        self.btn_analyze.setToolTip("用目前的 log 重新跑一次失事分析")
        self.btn_analyze.clicked.connect(self.analyzeRequested.emit)
        self.btn_png = QPushButton("存 PNG")
        self.btn_png.setToolTip("把摘要圖存成 1600×900 PNG")
        self.btn_png.clicked.connect(self._save_png)
        self.btn_report = QPushButton("完整報告")
        self.btn_report.setCheckable(True)
        self.btn_report.setToolTip("顯示 / 收起完整的文字報告")
        self.btn_report.toggled.connect(self._toggle_report)
        self.btn_copy = QPushButton("複製報告")
        self.btn_copy.setToolTip("把完整的文字報告複製到剪貼簿")
        self.btn_copy.clicked.connect(self._copy)
        self.btn_save = QPushButton("匯出…")
        self.btn_save.setToolTip("把報告存成文字檔或 JSON")
        self.btn_save.clicked.connect(self._save)
        for b in (self.btn_edit, self.btn_analyze, self.btn_png, self.btn_report, self.btn_copy, self.btn_save):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            head.addWidget(b)
        head.addStretch(1)
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("Hint")
        head.addWidget(self.lbl_status)
        v.addLayout(head)

        # --- 結論 ---
        verdict = QWidget()
        vv = QVBoxLayout(verdict)
        vv.setContentsMargins(0, 0, 0, 0)
        vv.setSpacing(10)
        self.lbl_head = self._wrap("", theme.INK)         # 沒有報告時是說明;有報告時是第一句白話結論(全文在 tooltip)
        vv.addWidget(self.lbl_head)
        self.lbl_kpis = QLabel("")
        self.lbl_kpis.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_kpis.setWordWrap(True)
        vv.addWidget(self.lbl_kpis)
        vv.addStretch(1)
        self.lbl_limits = self._wrap("", theme.MUTED)      # 限制(模組沒跑、門檻校準、缺遙測…)
        vv.addWidget(self.lbl_limits)

        # --- 可能原因:表 + 選一列看證據 ---
        causes = QWidget()
        cv = QVBoxLayout(causes)
        cv.setContentsMargins(0, 0, 0, 0)
        self.tbl_h = self._table(["原因", "占比", "狀態"])
        self.tbl_h.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tbl_h.itemSelectionChanged.connect(self._on_hyp_selected)
        self.tbl_h.setMinimumHeight(150)
        cv.addWidget(self.tbl_h, 2)
        self.lbl_share = self._wrap("", theme.MUTED)
        cv.addWidget(self.lbl_share)
        self.lbl_na = self._wrap("", theme.MUTED)
        cv.addWidget(self.lbl_na)
        self.txt_detail = QTextEdit()
        self.txt_detail.setReadOnly(True)
        self.txt_detail.setMinimumHeight(120)
        cv.addWidget(self.txt_detail, 2)

        # --- 事情經過 ---
        self.tbl_t = self._table(["時間", "分類", "事件"])
        self.tbl_t.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tbl_t.cellClicked.connect(self._on_timeline_click)
        self.tbl_t.setMinimumHeight(320)

        # --- 下次怎麼做 ---
        acts = QWidget()
        av = QVBoxLayout(acts)
        av.setContentsMargins(0, 0, 0, 0)
        av.setSpacing(8)
        self.lbl_actions = [self._wrap("", theme.INK) for _ in range(crash_card.ACTIONS_MAX)]
        for lab in self.lbl_actions:
            av.addWidget(lab)
        self.lbl_no_action = self._wrap("報告沒有建議項目", theme.MUTED)
        av.addWidget(self.lbl_no_action)
        av.addStretch(1)

        self.plot = EvidencePlot()
        self.plot.setMinimumHeight(560)
        self.card = CrashCardPlot()
        self.card.setMinimumHeight(560)
        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        self.txt_report.setMinimumHeight(420)
        mono = self.txt_report.font()
        mono.setFamily("Consolas")
        self.txt_report.setFont(mono)

        self.board = WidgetBoard("crash", settings=settings)
        for key, title, body, span, hidden in (
                ("verdict", "結論", verdict, 4, False), ("causes", "可能原因（排名）", causes, 4, False),
                ("events", "事情經過", self.tbl_t, 4, False), ("evidence", "失事前後證據", self.plot, 8, False),
                ("actions", "下次怎麼做", acts, 4, False), ("card", "摘要圖（16:9）", self.card, 12, True),
                ("report", "完整報告", self.txt_report, 12, True)):
            self.board.add_card(BoardCard(key, title, body, span=span, hidden=hidden))
        self.board.restore()
        v.addWidget(self.board, 1)
        self.btn_edit.toggled.connect(self.board.set_edit)
        self.board.layoutChanged.connect(self._sync_report_button)
        self.board.layoutChanged.connect(self._catch_up)
        self.board.scroll.verticalScrollBar().valueChanged.connect(self._catch_up)
        self._sync_report_button()

        self._rep = None
        self._ld = None
        self._t = None
        self._hyp_rows: list = []
        self._timeline_abs: list[float] = []
        self.set_report(None, message="載入 log 後,在這裡分析失事 / 失效原因")

    @staticmethod
    def _wrap(text: str, color: str) -> QLabel:
        lab = QLabel(text)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.TextFormat.PlainText)
        lab.setStyleSheet(f"color:{color};background:transparent;")
        return lab

    @staticmethod
    def _table(headers) -> QTableWidget:
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return t

    # ---------------- 對外介面 ----------------
    def set_logdata(self, ld):
        self._ld = ld

    def set_busy(self, on: bool):
        self.btn_analyze.setEnabled(not on)
        if on:
            self.lbl_status.setText("分析中…")

    def set_time(self, t_abs):
        """播放頭只轉給畫面上看得到的證據圖(捲出畫面的圖被 blit 會原生閃退);捲回 / 展開時由 _catch_up 補上。"""
        self._t = t_abs
        if self.plot.isVisible() and not self.plot.visibleRegion().isEmpty():
            self.plot.set_time(t_abs)

    def _catch_up(self, *_a) -> None:
        if self._t is not None:
            QTimer.singleShot(0, lambda: self.set_time(self._t))

    def set_report(self, rep, message: str = ""):
        self._rep = rep
        s = crash_model.crash_summary(rep)
        self.tbl_h.setRowCount(0)
        self.tbl_t.setRowCount(0)
        self.txt_detail.clear()
        self._hyp_rows = []
        self._timeline_abs = []
        for b in (self.btn_copy, self.btn_save, self.btn_png):
            b.setEnabled(s is not None)
        self.lbl_status.setText("")
        heads = {}
        if s is None:
            self.lbl_head.setText(message)
            self.lbl_head.setToolTip("")
            self.lbl_kpis.setText("")
            self.lbl_share.setText("")
            self.lbl_na.setText("")
            self.lbl_limits.setText("")
            self._fill_actions([], has_report=False)
            self.txt_report.setPlainText(message)
            self.card.show_placeholder(message or "沒有資料")
            self.plot.show_placeholder(message or "沒有資料")
        else:
            heads = {"verdict": s.headline, "evidence": s.chart_head, "causes": s.causes_head,
                     "events": "點一列 → 播放頭跳過去；後果不是原因" if s.events else ""}
            self.lbl_head.setText(s.detail)
            self.lbl_head.setToolTip(s.detail_full)          # 完整結論(含數字與門檻);全文在「完整報告」
            self.lbl_kpis.setText("　　".join(
                f"<span style='color:{theme.MUTED}'>{k}</span> <b style='font-size:15pt;color:{theme.INK}'>{v}</b>"
                for k, v in s.kpis))
            self.lbl_share.setText(s.share_note if any(c.level != "out" for c in s.causes) else "")
            self.lbl_na.setText(s.na_note)
            self.lbl_limits.setText(("限制：" + s.limits) if s.limits else "")
            self._fill_hyp(rep, s)
            self._fill_timeline(rep, s)
            self._fill_actions(s.actions, has_report=True)
            self.txt_report.setPlainText(rep.format_text())
            self.card.render(rep, self._ld)
            if rep.end_type == "not_armed" or self._ld is None:
                self.plot.show_placeholder("這份 log 沒有解鎖飛行,沒有證據圖" if rep.end_type == "not_armed" else "")
            else:
                self.plot.render(rep, self._ld)
        for key in ("verdict", "causes", "evidence", "events"):
            self.board.card(key).set_headline(heads.get(key, ""))

    # ---------------- 填表 ----------------
    def _fill_hyp(self, rep, s):
        self._hyp_rows = [c.hyp for c in s.causes]
        self.tbl_h.setRowCount(len(s.causes))
        for r, c in enumerate(s.causes):
            for col, text in enumerate((c.title, c.share, c.status + ("　▲ 缺證據" if c.note and c.level != "out" else ""))):
                it = QTableWidgetItem(text)
                if col == 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c.level in _LEVEL_COLOR:
                    it.setForeground(QColor(_LEVEL_COLOR[c.level]))
                if c.note:
                    it.setToolTip(c.note)
                self.tbl_h.setItem(r, col, it)
        if s.causes:
            self.tbl_h.selectRow(0)

    def _fill_timeline(self, rep, s):
        tb = rep.t_base
        self.tbl_t.setRowCount(len(s.events))
        self._timeline_abs = [e.t + tb for e in s.events]
        for r, e in enumerate(s.events):
            for c, text in enumerate((e.time, e.tag, e.label)):
                it = QTableWidgetItem(text)
                if e.level in _LEVEL_COLOR:
                    it.setForeground(QColor(_LEVEL_COLOR[e.level]))
                self.tbl_t.setItem(r, c, it)

    def _fill_actions(self, actions, has_report: bool):
        for i, lab in enumerate(self.lbl_actions):
            on = i < len(actions)
            lab.setText(f"▸ {actions[i][0]}" if on else "")
            lab.setToolTip(actions[i][1] if on else "")
            lab.setVisible(on)
        self.lbl_no_action.setVisible(has_report and not actions)

    def _on_hyp_selected(self):
        rows = self.tbl_h.selectionModel().selectedRows() if self.tbl_h.selectionModel() else []
        if not rows or not self._hyp_rows:
            return
        h = self._hyp_rows[rows[0].row()]
        L = [f"<b>{h.title_zh}</b>  分數 {h.score:.1f}  {_STATUS_ZH.get(h.status, h.status)}"]
        if h.confidence:
            L.append(f"信心 {h.confidence}" + (f"(封頂:{h.confidence_note})" if h.confidence_note else ""))
        if not h.gate_ok:
            L.append(f"<span style='color:{theme.S_WARN}'>▲ 缺必要證據:{h.gate_note}</span>")
        for e in sorted(h.evidence, key=lambda e: -e["contrib"]):
            if e["contrib"] > 0:
                L.append(f"· <b>{e['det']}</b>({e['status']},{_TAG_ZH.get(e['tag'], e['tag'])},{_clk(e['t_onset'])};"
                         f"+{e['contrib']:.1f}):{e.get('text_zh', '')}")
        for b in h.ruled_out_basis:
            L.append(f"· 排除依據:{b}")
        if h.advice_zh and h.status in ("ranked", "contributing"):
            L.append(f"<br><b>建議:</b>{h.advice_zh}")
        self.txt_detail.setHtml("<br>".join(L))

    def _on_timeline_click(self, row: int, _col: int):
        if 0 <= row < len(self._timeline_abs):
            self.seekRequested.emit(self._timeline_abs[row])

    # ---------------- 完整報告卡 ----------------
    def _toggle_report(self, on: bool):
        self.board.set_hidden("report", not on)
        if on:
            QTimer.singleShot(0, lambda: self.board.scroll.ensureWidgetVisible(self.board.card("report")))

    def _sync_report_button(self):
        on = "report" in self.board.visible_keys()
        if self.btn_report.isChecked() != on:
            self.btn_report.blockSignals(True)
            self.btn_report.setChecked(on)
            self.btn_report.blockSignals(False)

    # ---------------- 匯出 ----------------
    def _copy(self):
        if self._rep is not None:
            QApplication.clipboard().setText(self._rep.format_text())
            self.lbl_status.setText("已複製報告")

    def _save(self):
        if self._rep is None:
            return
        path, flt = QFileDialog.getSaveFileName(self, "匯出失事分析報告", "crash_report.txt",
                                                "文字報告 (*.txt);;JSON (*.json)")
        if not path:
            return
        import json
        with open(path, "w", encoding="utf-8") as f:
            if path.lower().endswith(".json"):
                json.dump(self._rep.to_dict(), f, ensure_ascii=False, indent=1, default=float)
            else:
                f.write(self._rep.format_text())
        self.lbl_status.setText(f"已寫出 {path}")

    def _save_png(self):
        if self._rep is None:
            return
        base = os.path.splitext(os.path.basename(getattr(self._rep, "path", "") or ""))[0]
        path, _flt = QFileDialog.getSaveFileName(self, "存摘要圖", f"crash_{base or 'card'}.png", "PNG 圖片 (*.png)")
        if path:
            self.save_card_png(path)

    def save_card_png(self, path: str) -> str | None:
        """摘要圖存成 1600×900 PNG(和畫面上的卡片同一套繪圖,不受視窗大小影響)。"""
        if self._rep is None:
            return None
        if not path.lower().endswith(".png"):
            path += ".png"
        try:
            crash_card.save_card_png(self._rep, self._ld, path)
        except Exception as e:  # noqa: BLE001 — 存檔失敗只回報,不讓 Qt 事件處理中止程式
            self.lbl_status.setText(f"存 PNG 失敗:{type(e).__name__}: {e}")
            return None
        self.lbl_status.setText(f"已寫出 {path}")
        return path
