"""「比較」頁(Stage 11):修改前基準 vs 目前的 log(修改後)的 rate 結果。比較本身是**不變的**分析器 ``pid_advisor.compare.compare``
(背景工作 ``worker.compare_rates``);這一頁只畫檢視模型 ``ui.pid.compare_model.CompareView``(數字全部取自分析器的比較結果,不重算任何指標)。

由上而下:

1. **基準列**(常駐,不受佔位影響):修改前基準的名稱、來源與視窗標籤,〔設為「修改前」〕(目前 log 的 rate 結果)、〔載入 rate.json…〕、
   〔vs 另一份 .bin…〕(在背景工作分析另一份 log,不取代目前的 log)、〔比較〕、〔編輯配對〕、〔清除基準〕與狀態文字(讀檔錯誤、被拒絕的原因)。
2. **配對編輯器**(平常收起;兩邊視窗標籤配不上時自動打開):每個修改後視窗一列,選要配到哪個修改前視窗或『排除』;〔套用配對〕在 GUI 端把修改後視窗的
   **副本**改名再交給分析器(``compare_model.relabel``),這些列標成『手動配對』;〔還原自動配對〕回到分析器的同名配對。
3. **結果區**(頁面契約的佔位只作用在這裡):附註 chip(機架 / 韌體不同、延遲設定不同 ⇒ 整欄延遲變灰)與 ``CompareGridPlot`` 啞鈴格
   (列 = 配對的視窗、欄 = 三軸 × (RMSE、延遲、LIMIT))。

**中性**:前 → 後的箭頭 ↑ / ↓ / → 只說『變大 / 變小 / 相同』,**沒有顏色語意**(絕不從兩個裸數字畫綠色的『改善』):啞鈴的前點是灰、後點與連線是淺灰;
琥珀色只出現在形狀符號 ▲ 的條件旗標、『條件可能不可比』與『※運動學』徽章。條件 chip 只有『門檻內』『▲ 超過門檻』『— 未檢查』,沒有 ✓;
『提示欄位以外的重量、風、輸出裕度沒檢查』永遠顯示。延遲只有兩邊都『可採信』才並排(分析器只放可採信的延遲),兩份 rate 的延遲設定不同就整欄變灰。
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from matplotlib.artist import Artist
from matplotlib.offsetbox import AnnotationBbox, HPacker, TextArea
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout,
                             QWidget)

from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_WARN

from ... import theme
from ...plots import PlotWidget
from ..compare_model import AXES, AXIS_NAME, CELL_METRIC_TEXT, CELL_METRICS, EXCLUDE, ORIGIN_TEXT, Baseline, CompareView, default_mapping
from ..style import STATUS_DONE, FlowLayout, chip, gui_text

MSG_NO_LOG = "載入 log 後,切到這個分頁比較修改前後"
HINT_NO_BASELINE = "先設定修改前基準:〔設為「修改前」〕(目前的 log)、〔載入 rate.json…〕或〔vs 另一份 .bin…〕;再開修改後的 log,按〔比較〕"
HINT_READY = "按〔比較〕:目前的 log(修改後)對修改前基準"
NO_BASELINE_TEXT = "還沒有修改前基準"
EXCLUDE_TEXT = "排除"
MANUAL_TEXT = "手動配對"
#: 按鈕的說明(停用時說明缺什麼)
TIP_BEFORE = "把目前 log 的追蹤分析(rate)結果存成『修改前』基準(只在記憶體,換 log 後仍在;開修改後的 log 再按〔比較〕)"
TIP_NEED_RATE = "先開『摘要』『追蹤』或『比較』頁讓追蹤分析跑完"
TIP_NEED_BASELINE = "先設定修改前基準"
TIP_COMPARE = "目前的 log(修改後)對修改前基準:分析器 compare 依視窗標籤配對(同機型才比;跨機型一律拒絕)"
TIP_PAIRING = "修改前後的視窗標籤不同時,手動指定每個修改後視窗配到哪個修改前視窗(只改比較用的副本)"


class CompareGridPlot(PlotWidget):
    """啞鈴格:每列一個配對的視窗,每格 = 一軸的一個指標(RMSE、延遲、LIMIT):前點(灰)→ 後點(淺灰)+ 中性箭頭 + 分析器的數字文字。
    啞鈴的位置只是**畫圖用的比例**(各欄的值除以該欄最大值),不是指標;灰掉的格(延遲設定不同)不畫啞鈴。每列下方一行條件:
    ▲ 超過門檻的欄位(琥珀)、— 未檢查的欄位(灰)、其餘彙成『門檻內 n 項』(淺灰)。格下方:配不上的視窗(灰)與永遠顯示的提醒。

    測試掛勾:``colours``(畫了哪些顏色)、``cells``(每格畫出的文字 / 箭頭 / 徽章)、``cond_texts``(每列條件行的文字)、``footer``(格下方的文字)。"""

    ROW_H = 3.4                     # 一列的高度(行單位):啞鈴、數字、徽章、條件
    HEAD_H = 1.7
    LABEL_W = 0.16                  # 標籤欄的寬度(圖寬的比例)

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self._reset_hooks()

    def _reset_hooks(self) -> None:
        self.colours: set[str] = set()
        self.cells: list[dict] = []
        self.cond_texts: list[list[str]] = []
        self.footer: list[str] = []

    def _clear(self):
        super()._clear()
        self._reset_hooks()

    def show_view(self, view: CompareView | None) -> None:
        if view is None or view.refused:
            self.show_placeholder("" if view is None else view.error)
            return
        self.render(view, None)

    def _c(self, color: str) -> str:
        self.colours.add(color)
        return color

    def draw_result(self, view: CompareView, _) -> None:
        rows = view.rows
        foot = self._footer_lines(view)
        total = self.HEAD_H + max(len(rows), 1) * self.ROW_H + 0.9 * len(foot) + 0.6
        ax = self.fig.add_axes((0.0, 0.0, 1.0, 1.0))
        ax.set_facecolor(theme.SURFACE)
        ax.axis("off")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(total, 0.0)
        x0 = self.LABEL_W
        cw = (1.0 - x0 - 0.01) / (len(AXES) * len(CELL_METRICS))
        # ---- 欄名
        for i, axis in enumerate(AXES):
            cx = x0 + cw * (i * len(CELL_METRICS) + len(CELL_METRICS) / 2.0)
            ax.text(cx, 0.55, AXIS_NAME[axis], ha="center", va="center", fontsize=9.5, fontweight="bold", color=self._c(theme.INK_2))
            for j, m in enumerate(CELL_METRICS):
                ax.text(x0 + cw * (i * len(CELL_METRICS) + j) + 0.006, 1.3, CELL_METRIC_TEXT[m], ha="left", va="center", fontsize=8,
                        color=self._c(theme.MUTED))
        # ---- 各欄的比例尺(只是畫圖位置;灰掉的格不算)
        scale: dict[tuple[str, str], tuple[float, float]] = {}
        for axis in AXES:
            for m in CELL_METRICS:
                vals = [v for r in rows for c in r.cells if c.axis == axis and c.metric == m and not c.greyed for v in (c.before, c.after) if v is not None]
                lo, hi = (min(0.0, min(vals)), max(vals)) if vals else (0.0, 1.0)
                scale[(axis, m)] = (lo, hi if hi > lo else lo + 1.0)
        if not rows:
            ax.text(x0, self.HEAD_H + 1.2, "沒有配對到的視窗(見下方配不上的標籤;可以〔編輯配對〕)", ha="left", va="center", fontsize=9,
                    color=self._c(theme.MUTED))
        for ri, r in enumerate(rows):
            top = self.HEAD_H + ri * self.ROW_H
            ax.text(0.006, top + 0.9, r.label, ha="left", va="center", fontsize=9, fontweight="bold", color=self._c(theme.INK_2))
            if r.manual:
                ax.text(0.006, top + 1.75, MANUAL_TEXT, ha="left", va="center", fontsize=7.5, color=self._c(theme.MUTED))
            for i, axis in enumerate(AXES):
                for j, m in enumerate(CELL_METRICS):
                    c = r.cell(axis, m)
                    if c is None:
                        continue
                    self._draw_cell(ax, c, x0 + cw * (i * len(CELL_METRICS) + j), cw, top, scale[(axis, m)])
                    self.cells.append({"label": r.label, "axis": axis, "metric": m, "text": c.text, "arrow": c.arrow, "badge": c.badge,
                                       "greyed": c.greyed})
            self._draw_conditions(ax, r, top + 2.85)
        y = self.HEAD_H + max(len(rows), 1) * self.ROW_H + 0.5
        for text in foot:
            ax.text(0.006, y, text, ha="left", va="center", fontsize=8, color=self._c(theme.MUTED))
            self.footer.append(text)
            y += 0.9

    def _draw_cell(self, ax, c, x: float, w: float, top: float, sc: tuple[float, float]) -> None:
        pad, right = 0.008, 0.02
        ink = theme.MUTED if c.greyed else theme.INK_2
        ty = top + 0.55
        lo, hi = sc
        if not c.greyed and c.before is not None and c.after is not None:
            xb = x + pad + (c.before - lo) / (hi - lo) * (w - pad - right)
            xa = x + pad + (c.after - lo) / (hi - lo) * (w - pad - right)
            ax.plot([xb, xa], [ty, ty], color=self._c(theme.INK_2), lw=1.6, solid_capstyle="round", zorder=3)
            ax.plot([xb], [ty], "o", ms=4.5, color=self._c(theme.MUTED), zorder=4)
            ax.plot([xa], [ty], "o", ms=5.5, color=self._c(theme.INK_2), zorder=5)
        else:
            ax.plot([x + pad, x + w - right], [ty, ty], color=self._c(theme.MUTED), lw=0.8, alpha=0.5, zorder=2)
        if c.arrow:
            ax.text(x + w - 0.004, ty, c.arrow, ha="right", va="center", fontsize=9, color=self._c(theme.INK_2), zorder=6)
        ax.text(x + pad, top + 1.45, c.text, ha="left", va="center", fontsize=8, color=self._c(ink))
        if c.badge:
            ax.text(x + pad, top + 2.1, c.badge, ha="left", va="center", fontsize=7.5, color=self._c(theme.S_WARN))

    def _draw_conditions(self, ax, r, y: float) -> None:
        """條件行:『▲ 條件可能不可比』+ 超過門檻的欄位(琥珀)、未檢查的欄位(灰)、門檻內的欄位彙成一項(淺灰)。顏色永遠配形狀符號與文字。"""
        parts: list[tuple[str, str]] = []
        if r.flagged_text:
            parts.append((r.flagged_text, theme.S_WARN))
        parts += [(ch.text, theme.S_WARN) for ch in r.conditions if ch.state == "flagged"]
        parts += [(ch.text, theme.MUTED) for ch in r.conditions if ch.state == "unchecked"]
        n_within = sum(1 for ch in r.conditions if ch.state == "within")
        if n_within:
            parts.append((f"門檻內 {n_within} 項", theme.INK_2))
        if not parts:
            parts.append(("沒有條件欄位", theme.MUTED))
        self.cond_texts.append([t for t, _c in parts])
        boxes: list[Artist] = [TextArea(t, textprops={"color": self._c(c), "fontsize": 8}) for t, c in parts]
        ab = AnnotationBbox(HPacker(children=boxes, align="center", pad=0, sep=14), (self.LABEL_W, y), xycoords="data", box_alignment=(0.0, 0.5),
                            frameon=False, pad=0.0, annotation_clip=False)
        ax.add_artist(ab)

    @staticmethod
    def _footer_lines(view: CompareView) -> list[str]:
        out = []
        if view.unmatched_before:
            out.append("只在修改前:" + "、".join(view.unmatched_before))
        if view.unmatched_after:
            out.append("只在修改後:" + "、".join(view.unmatched_after))
        if view.excluded:
            out.append("排除:" + "、".join(view.excluded))
        if view.caveat:
            out.append(view.caveat)
        return out


class ComparePage(QWidget):
    """比較頁。頁面契約(``state`` / ``state_tip`` / ``placeholder_text`` 與四個佔位方法)只作用在結果區(``stack_result``):基準列不受影響;
    配對編輯器屬於上一次的比較,跟著結果一起收起、清空(放掉舊的視窗標籤)。"""

    shown = pyqtSignal()
    setBeforeRequested = pyqtSignal()
    loadJsonRequested = pyqtSignal()
    loadBinRequested = pyqtSignal()
    compareRequested = pyqtSignal(object)          # 配對表 dict(修改後標籤 → 修改前標籤或 EXCLUDE)或 None(自動配對)
    clearRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self.view: CompareView | None = None
        self._baseline: Baseline | None = None
        self._rate_ok = False
        self._rate_tip = TIP_NEED_RATE
        self._ph_state: str | None = None
        self._ph_tip = ""
        self._error = ""                               # 最近一次操作的錯誤(讀檔 / 驗證失敗);下一次成功的操作清掉
        self._pair_rows: list[tuple[str, QComboBox]] = []
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        # ---- 1. 基準列(常駐)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.lbl_base = QLabel(NO_BASELINE_TEXT)
        self.lbl_base.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_base.setWordWrap(True)
        row.addWidget(self.lbl_base, 1)
        self.btn_before = QPushButton("設為「修改前」")
        self.btn_before.clicked.connect(self.setBeforeRequested)
        self.btn_json = QPushButton("載入 rate.json…")
        self.btn_json.setToolTip("載入一份 rate.json(命令列 pid rate 的輸出,或之前匯出的)當修改前基準;舊格式 / 缺鍵 / 別的分析的 JSON 會說明原因")
        self.btn_json.clicked.connect(self.loadJsonRequested)
        self.btn_bin = QPushButton("vs 另一份 .bin…")
        self.btn_bin.setToolTip("在背景分析另一份 log 的追蹤(預設視窗)當修改前基準;不取代目前的 log,分析完就放掉它的索引")
        self.btn_bin.clicked.connect(self.loadBinRequested)
        self.btn_compare = QPushButton("比較")
        self.btn_compare.setObjectName("Primary")
        self.btn_compare.clicked.connect(lambda: self.compareRequested.emit(None))
        self.btn_pairing = QPushButton("編輯配對")
        self.btn_pairing.setToolTip(TIP_PAIRING)
        self.btn_pairing.clicked.connect(self._toggle_pairing)
        self.btn_clear = QPushButton("清除基準")
        self.btn_clear.setToolTip("移除修改前基準(只在記憶體;不刪任何檔案)")
        self.btn_clear.clicked.connect(self.clearRequested)
        for b in (self.btn_before, self.btn_json, self.btn_bin, self.btn_compare, self.btn_pairing, self.btn_clear):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            row.addWidget(b)
        root.addLayout(row)
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("Hint")
        self.lbl_status.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)

        # ---- 2. 配對編輯器(平常收起)
        self.pairing_box = QFrame()
        self.pairing_box.setObjectName("PairingBox")
        self.pairing_box.setStyleSheet(f"QFrame#PairingBox{{background:{theme.PANEL};border:1px solid {theme.BORDER};border-radius:8px;}}"
                                       f"QFrame#PairingBox QLabel{{background:transparent;}}")
        pv = QVBoxLayout(self.pairing_box)
        pv.setContentsMargins(10, 8, 10, 8)
        pv.setSpacing(6)
        t = QLabel("手動配對:每個修改後視窗配到哪個修改前視窗(只改比較用的副本,分析器不變;配到同一個修改前視窗會被拒絕)")
        t.setObjectName("Hint")
        t.setWordWrap(True)
        pv.addWidget(t)
        self.pair_grid = QGridLayout()
        self.pair_grid.setHorizontalSpacing(10)
        self.pair_grid.setVerticalSpacing(4)
        pv.addLayout(self.pair_grid)
        brow = QHBoxLayout()
        self.btn_apply_pairing = QPushButton("套用配對")
        self.btn_apply_pairing.setToolTip("用上面的配對重新比較(這些列標成『手動配對』)")
        self.btn_apply_pairing.clicked.connect(lambda: self.compareRequested.emit(self.mapping()))
        self.btn_auto_pairing = QPushButton("還原自動配對")
        self.btn_auto_pairing.setToolTip("回到分析器的同名配對")
        self.btn_auto_pairing.clicked.connect(lambda: self.compareRequested.emit(None))
        for b in (self.btn_apply_pairing, self.btn_auto_pairing):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            brow.addWidget(b)
        brow.addStretch(1)
        pv.addLayout(brow)
        self.pairing_box.hide()
        root.addWidget(self.pairing_box)

        # ---- 3. 結果區(佔位只作用在這裡)
        self.stack_result = QStackedWidget()
        self.lbl_placeholder = QLabel("")
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_placeholder.setWordWrap(True)
        self.lbl_placeholder.setStyleSheet(f"color:{theme.MUTED};font-size:11pt;background:{theme.SURFACE};padding:24px;")
        self.stack_result.addWidget(self.lbl_placeholder)
        content = QWidget()
        cv = QVBoxLayout(content)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(4)
        self.chip_host = QWidget()
        self.chip_flow = FlowLayout(self.chip_host, 6)
        self.chip_labels: list[QLabel] = []
        cv.addWidget(self.chip_host)
        self.grid = CompareGridPlot()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidget(self.grid)
        cv.addWidget(self.scroll, 1)
        self.stack_result.addWidget(content)
        root.addWidget(self.stack_result, 1)
        self._sync_buttons()
        self.clear()

    # ---------------- 基準列 ----------------
    def set_baseline(self, b: Baseline | None) -> None:
        """修改前基準(``None`` = 沒有)。只動基準列與按鈕(冪等;面板在每次佔位之後都會再呼叫一次)。"""
        self._baseline = b
        if b is None:
            self.lbl_base.setText(NO_BASELINE_TEXT)
            self.lbl_base.setToolTip("")
        else:
            labels = "、".join(b.labels) if b.labels else "(沒有視窗)"
            self.lbl_base.setText(f"修改前:{b.name}({ORIGIN_TEXT.get(b.origin, b.origin)})· 視窗 {labels}")
            self.lbl_base.setToolTip(b.path)
        if self.view is None and self.stack_result.currentIndex() == 0 and self._ph_state is None and self.placeholder_text in (
                "", HINT_NO_BASELINE, HINT_READY):
            self._show_hint()
        self._sync_buttons()
        self._sync_state()

    def set_ready(self, rate_ok: bool, tip: str = "") -> None:
        """目前的 log 有沒有可以當基準 / 拿來比較的 rate 結果(``tip`` = 沒有時的原因)。"""
        self._rate_ok = bool(rate_ok)
        self._rate_tip = tip or TIP_NEED_RATE
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        self.btn_before.setEnabled(self._rate_ok)
        self.btn_before.setToolTip(TIP_BEFORE if self._rate_ok else self._rate_tip)
        ok = self._rate_ok and self._baseline is not None
        self.btn_compare.setEnabled(ok)
        self.btn_compare.setToolTip(TIP_COMPARE if ok else (TIP_NEED_BASELINE if self._baseline is None else self._rate_tip))
        self.btn_clear.setEnabled(self._baseline is not None)
        self.btn_pairing.setEnabled(self.view is not None and not self.view.refused)
        if not self.btn_pairing.isEnabled():
            self.btn_pairing.setToolTip(TIP_PAIRING + "(先比較一次)")
        else:
            self.btn_pairing.setToolTip(TIP_PAIRING)

    def set_status(self, text: str, error: bool = False) -> None:
        """狀態文字;``error`` = 這次的操作失敗(分頁標籤 ✗,下一次成功的操作清掉)。"""
        self.lbl_status.setText(text or "")
        self._error = str(text or "") if error else ""
        self._sync_state()

    # ---------------- 配對編輯器 ----------------
    def set_pairing(self, after_labels: Sequence[str], before_labels: Sequence[str], mapping: Mapping[str, str] | None) -> None:
        """每個修改後視窗一列:下拉 = 修改前的每個視窗 +『排除』;預設 = ``mapping``(沒給就是同名配對,沒有同名就排除)。"""
        self._clear_pairing()
        mp = dict(mapping) if mapping else default_mapping(after_labels, before_labels)
        for i, lab in enumerate(after_labels):
            name = QLabel(f"修改後 {lab} →")
            name.setTextFormat(Qt.TextFormat.PlainText)
            cmb = QComboBox()
            for b in before_labels:
                cmb.addItem(f"修改前 {b}", b)
            cmb.addItem(EXCLUDE_TEXT, EXCLUDE)
            j = cmb.findData(mp.get(lab, EXCLUDE))
            cmb.setCurrentIndex(j if j >= 0 else cmb.count() - 1)
            self.pair_grid.addWidget(name, i, 0)
            self.pair_grid.addWidget(cmb, i, 1)
            self._pair_rows.append((lab, cmb))
        if self.view is not None and self.view.needs_pairing:
            self.pairing_box.show()

    def _clear_pairing(self) -> None:
        while self.pair_grid.count():
            it = self.pair_grid.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._pair_rows = []

    def mapping(self) -> dict[str, str]:
        """配對編輯器目前的配對表(修改後標籤 → 修改前標籤或 ``EXCLUDE``)。"""
        return {lab: str(cmb.currentData()) for lab, cmb in self._pair_rows}

    def pairing_combo(self, after_label: str) -> QComboBox | None:
        """某個修改後視窗的下拉(測試用)。"""
        return next((c for lab, c in self._pair_rows if lab == after_label), None)

    def _toggle_pairing(self) -> None:
        self.pairing_box.setVisible(not self.pairing_box.isVisible() and bool(self._pair_rows))

    # ---------------- 結果 ----------------
    def set_view(self, v: CompareView | None) -> None:
        """比較結果的檢視模型;``None`` = 還沒有比較(結果區寫怎麼開始)。被拒絕的比較:結果區寫分析器的原因(— 不適用)。"""
        self.view = v
        self._error = ""
        if v is None:
            self._clear_pairing()
            self.pairing_box.hide()
            self._show_hint()
        elif v.refused:
            self._clear_pairing()
            self.pairing_box.hide()
            self.grid.show_placeholder("")
            self._set_chips([])
            self.placeholder_text = f"—  比較被拒絕:{v.error}"
            self.lbl_placeholder.setText(self.placeholder_text)
            self.stack_result.setCurrentIndex(0)
            self._ph_state, self._ph_tip = None, ""
        else:
            self.placeholder_text = ""
            self._ph_state, self._ph_tip = None, ""
            chips = [chip("▲ " + v.lag_note, theme.S_WARN, "兩份 rate 結果的延遲設定不同:『延遲』與『可採信』的意義不同,這一欄不並排")] if v.lag_note else []
            chips += [chip("▲ " + gui_text(n), theme.S_WARN, n) for n in v.notes]
            if v.vehicle_text:
                chips.append(chip(v.vehicle_text, None, "修改前的機型(分析器的比較結果)"))
            self._set_chips(chips)
            self.stack_result.setCurrentIndex(1)
            n = max(len(v.rows), 1)
            self.grid.setMinimumHeight(int(70 + 64 * n + 22 * (bool(v.unmatched_before) + bool(v.unmatched_after) + bool(v.excluded) + 1)))
            self.grid.show_view(v)
            if v.needs_pairing and self._pair_rows:
                self.pairing_box.show()
        self._sync_buttons()
        self._sync_state()

    def _show_hint(self) -> None:
        text = HINT_NO_BASELINE if self._baseline is None else HINT_READY
        self._ph_state, self._ph_tip = None, ""
        self.placeholder_text = text
        self.lbl_placeholder.setText(text)
        self.stack_result.setCurrentIndex(0)
        self.grid.show_placeholder("")
        self._set_chips([])

    def _set_chips(self, items) -> None:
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

    def _sync_state(self) -> None:
        """分頁標籤:沒有基準 → 沒有符號;被拒絕 → —;讀檔 / 驗證失敗 → ✗;有 ▲ 條件、手動配對、配不上 / 排除的視窗、延遲整欄變灰 → ▲(原因放 tooltip);
        否則中性的『已分析』。『未檢查』單獨不算 ▲(Hero 永遠沒有 BAT,``bat_volt_mean`` 一定是未檢查)。"""
        v = self.view
        if self._error:
            self.state, self.state_tip = STATUS_FAIL, self._error
        elif v is None:
            self.state, self.state_tip = self._ph_state, self._ph_tip
        elif v.refused:
            self.state, self.state_tip = STATUS_NA, v.error
        else:
            tips = []
            if v.n_flagged:
                tips.append(f"{v.n_flagged} 個視窗的條件可能不可比")
            n_manual = sum(1 for r in v.rows if r.manual)
            if n_manual:
                tips.append(f"{n_manual} 個視窗是手動配對")
            if v.unmatched_before or v.unmatched_after:
                tips.append("有配不上的視窗:" + "、".join([*v.unmatched_before, *v.unmatched_after]))
            if v.excluded:
                tips.append("排除:" + "、".join(v.excluded))
            if v.lag_note:
                tips.append(v.lag_note)
            self.state = STATUS_WARN if tips else STATUS_DONE
            self.state_tip = chr(10).join(tips) if tips else f"{len(v.rows)} 個視窗配對比較(數字取自分析器 compare)"

    # ---------------- 頁面契約(只作用在結果區) ----------------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.view = None
        self._clear_pairing()
        self.pairing_box.hide()
        self._ph_state, self._ph_tip = state, tip
        self.placeholder_text = text
        self.lbl_placeholder.setText(text)
        self.stack_result.setCurrentIndex(0)
        self.grid.show_placeholder("")
        self._set_chips([])
        self._sync_buttons()
        self._sync_state()

    def clear(self, text: str = "") -> None:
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

    def set_time(self, t) -> None:          # 沒有時間軸
        return None

    def export_png(self, path: str) -> bool:
        """目前頁存成 PNG:有比較結果 → 啞鈴格;否則截圖。"""
        if self.view is not None and not self.view.refused and self.stack_result.currentIndex() == 1:
            self.grid.save_png(path)
            return True
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        out = [self.lbl_base.text(), self.lbl_status.text()]
        if self.stack_result.currentIndex() == 0:
            out.append(self.lbl_placeholder.text())
        else:
            out += [c.text() for c in self.chip_labels] + [c["text"] for c in self.grid.cells] + [t for r in self.grid.cond_texts for t in r]
            out += self.grid.footer
        return [t for t in out if t]


__all__ = ["CompareGridPlot", "ComparePage", "EXCLUDE_TEXT", "HINT_NO_BASELINE", "HINT_READY", "MANUAL_TEXT", "MSG_NO_LOG", "NO_BASELINE_TEXT",
           "TIP_BEFORE", "TIP_NEED_RATE"]
