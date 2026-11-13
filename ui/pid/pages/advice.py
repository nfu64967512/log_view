"""「判讀」頁(緊接在「摘要」之後):知識庫判讀(``core.pid_advice.evaluate`` 的 ``AdviceModel``)的**圖形化**呈現——遵守 D13(長文字只放『報告』頁)。

* 模型由面板在摘要卡建好之後**同步**呼叫 ``evaluate`` 建(同一份產物、同一張卡片;這一頁不算任何東西、不讀規則表)。判讀全文與出處只在
  『報告』頁的『判讀』一節(``core.pid_advice.to_markdown``);這一頁的文字預算比照證據頁。
* **頁頂**:機型 chip、韌體 chip、免責 chip 與一行看得到的短免責句(待決 6:全域免責放頁頂)、結論;有中止類旗標時結論是琥珀色橫幅,一定帶『不是飛行指令』。
* **中止條件格**:知識庫 §4 的六個條件 × 硬觸發／軟證據／需你判斷／判不了／未見旗標;格子只放形狀符號,規則標題與結果放 tooltip;
  『需你判斷』有規則的條件寫『（疑似）』(待決 4:例如『明顯振盪（疑似）』)。形狀符號 = ``core.pid_advice.OUTCOME_SYMBOL``(報告同一套),分層樹下面一行圖例。
* **tooltip 只放短字**:規則標題、結果、層級標記、固定加註與『全文見報告頁』;判讀全文(``judgment`` / ``do_not``)只在報告頁(D13,待決 1)。
* **分層樹**(知識庫 R14 的依賴順序,``TREE_STEPS``):A → 基本懸停 → {懸停工作點、B} → C → D → E → F;H、G 另成『Step 11 後』區塊;不含 I 層。
  有旗標的上游擋住的節點灰化『暫緩：先處理 X 層』;規則灰化的軸寫『Yaw 暫緩』;此工具尚無分析的層寫『尚無分析』。
* **判不了**:預設收合,只顯示條數(琥珀層級的條目帶層級標記);〔待驗證〕〔工程〕【推論】條目:琥珀色標記,預設收合,只收別處沒有顯示的
  (頁頂 chip、判不了清單、流程 / 資料品質 chip 已經有的不重複)。流程 / 資料品質的琥珀層級結果是判讀起點時另排成 chip(帶層級標記),不藏在收合裡。
* 機型不適用:多旋翼只寫『摘要卡的量測仍有效,知識庫判讀不適用』;傾轉、尾坐、非四旋翼框架只寫『4+1 判讀不沿用』;固定翼、直升機、未知 → 不適用佔位。
* 點有證據的格子列 / 節點 → ``evidenceRequested(EvidenceRef)``(面板沿用摘要卡的跳轉:切到證據頁、跟著視窗、移播放頭)。
* **沒有綠色、不寫結論字**(沒有旗標寫『未見旗標』,分頁標籤是中性的『已分析』);沒有可點的外部連結。佔位(沒有 log / 分析中 / 不適用 / 失敗)放掉模型的參照。
"""
from __future__ import annotations

from collections.abc import Sequence

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import (QAbstractButton, QFrame, QHBoxLayout, QLabel, QScrollArea, QStackedWidget, QToolButton, QVBoxLayout,
                             QWidget)

from core.pid_advice import (ABORT_CONDITIONS, FW_NOTE, NOT_FLIGHT_ORDER, OUTCOME_SYMBOL, OUTCOME_TEXT, OUTCOMES, REASON_TEXT, AdviceModel, LayerNode,
                             RuleResult)
from core.pid_summary import AXIS_NAME
from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_WARN, EvidenceRef

from ... import theme
from ..style import STATUS_DONE, FlowLayout, chip, gui_text, rgba

MSG_NO_LOG = "載入 log 後,切到這個分頁顯示判讀"
NOT_PROVIDED = "這個機型不提供知識庫判讀"
#: 結果 → 形狀符號(== 報告頁『判讀』一節;判讀起點不分中止類都是 ▲)
GLYPH = OUTCOME_SYMBOL
#: 形狀符號的圖例(分層樹下面一行;順序同 ``OUTCOMES``)。限定在中止格與分層樹:頁頂琥珀 chip 與『未驗證條目』的 ▲ 仍是分頁標籤的『注意』
LEGEND = "格與樹：" + "　".join(f"{GLYPH[o]} {OUTCOME_TEXT[o]}" for o in OUTCOMES)
#: 中止條件格的欄(``AbortCell`` 的欄位, 表頭)
ABORT_COLS = (("hard", "硬觸發"), ("soft", "軟證據"), ("needs_user", "需你判斷"), ("cannot", "判不了"), ("clear", OUTCOME_TEXT["no_flag"]))
ABORT_TITLE = f"中止條件（{NOT_FLIGHT_ORDER}）"
TREE_TITLE = "分層（知識庫 R14）"
AFTER_TITLE = "Step 11 後"
TEXT_NOT_ANALYZED = "尚無分析"
TEXT_HOLD = "暫緩"
AMBER_TEXT = "未驗證條目"
CANNOT_TEXT = OUTCOME_TEXT["cannot_judge"]
TIP_MORE = "判讀全文與出處見『報告』頁的『判讀』一節"
#: 頁頂看得到的短免責句(全文在報告頁;不含數字)
DISCLAIMER_SHORT = "知識庫未經模擬或實機飛行驗證，影片只移植方法"
#: 『需你判斷』有規則的中止條件後面加的字(旗標成立、前提要你確認)
SUSPECT = "（疑似）"
#: R14 分層樹主列由左到右的欄(同一欄的節點上下疊);== ``core.pid_advice.NODES`` 主群組依上游深度分欄(測試核對)
TREE_STEPS: tuple[tuple[str, ...], ...] = (("A",), ("hover",), ("E-op", "B"), ("C",), ("D",), ("E",), ("F",))
_CELL_W = 58
_COND_W = 150


def _level_tag(levels: Sequence[str]) -> str:
    return "".join(f"【{x}】" if x == "推論" else f"〔{x}〕" for x in levels)


def glyph_of(r: RuleResult) -> str:
    """一條結果的形狀符號。"""
    return GLYPH[r.outcome]


def outcome_text(r: RuleResult) -> str:
    """『判讀起點』『未見旗標』『參考值』『提示』『判不了（原因）』。"""
    if r.outcome == "cannot_judge":
        return f"{CANNOT_TEXT}（{REASON_TEXT.get(r.reason, r.reason)}）"
    return OUTCOME_TEXT[r.outcome]


def rule_tip(r: RuleResult) -> str:
    """一條結果的 tooltip(標題、結果、層級標記與短加註;全文在報告頁)。"""
    lines = [f"{glyph_of(r)} {r.title}：{outcome_text(r)} {_level_tag(r.levels)}".rstrip()]
    lines += list(r.notes)
    if r.missing:
        lines.append("缺：" + "、".join(r.missing))
    return "\n".join(lines)


def _label(text: str, color: str = theme.INK_2, size: float = 9.0, bold: bool = False, wrap: bool = False) -> QLabel:
    lab = QLabel(text)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    lab.setWordWrap(wrap)
    lab.setStyleSheet(f"color:{color};background:transparent;font-size:{size}pt;{'font-weight:600;' if bold else ''}")
    return lab


class _Clickable(QFrame):
    """點得到的一列 / 一個節點:帶著出處(``ref``;None = 沒有證據可跳,不改游標)。"""

    clicked = pyqtSignal(object)            # EvidenceRef

    def __init__(self, ref: EvidenceRef | None, parent=None):
        super().__init__(parent)
        self.ref = ref
        if ref is not None:
            self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, ev):  # noqa: N802
        if self.ref is not None and ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.ref)
            ev.accept()
            return
        super().mousePressEvent(ev)


def first_evidence(results: Sequence[RuleResult]) -> EvidenceRef | None:
    """一組結果裡最先該看的出處:旗標優先,其次參考值 / 提示,最後判不了(缺的訊息在盤點頁)。"""
    rank = {"flagged": 0, "reference": 1, "info": 1, "no_flag": 2, "cannot_judge": 3}
    for r in sorted(results, key=lambda r: rank[r.outcome]):
        if r.evidence:
            return r.evidence[0]
    return None


class AdvicePage(QWidget):
    """判讀頁。頁面契約同其他 PID 頁(``state`` / ``state_tip`` / ``placeholder_text``、``clear`` / ``show_pending`` / ``show_na`` / ``show_failure``、
    ``set_time``(沒有游標:什麼都不做)、``export_png``、``texts()``、``shown`` 訊號)。``model`` = 目前畫的 ``AdviceModel``(佔位時是 None)。
    ``rows`` = 中止條件格的列(條件 → 列元件)、``nodes`` = 分層樹的節點(id → 節點元件);測試與點擊用。"""

    shown = pyqtSignal()                       # 頁面真的顯示出來(面板據此啟動摘要需要的證據分析;同一組工作鍵)
    evidenceRequested = pyqtSignal(object)     # EvidenceRef(點中止格的一列 / 分層樹的節點)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self.model: AdviceModel | None = None
        self.rows: dict[str, _Clickable] = {}
        self.nodes: dict[str, _Clickable] = {}
        self.content: QWidget | None = None
        self.banner: QLabel | None = None
        self.lbl_disclaimer: QLabel | None = None
        self.lbl_legend: QLabel | None = None
        self.btn_cannot: QToolButton | None = None
        self.btn_amber: QToolButton | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        root.addWidget(self.stack)
        self.lbl_placeholder = QLabel("")
        self.lbl_placeholder.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_placeholder.setWordWrap(True)
        self.lbl_placeholder.setStyleSheet(f"color:{theme.MUTED};font-size:11pt;background:{theme.SURFACE};padding:24px;")
        self.stack.addWidget(self.lbl_placeholder)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.stack.addWidget(self.scroll)
        self.clear()

    # ---------------- 佔位 ----------------
    def _drop_content(self) -> None:
        self.rows, self.nodes = {}, {}
        self.banner = self.lbl_disclaimer = self.lbl_legend = self.btn_cannot = self.btn_amber = None
        if self.content is not None:
            old = self.scroll.takeWidget()
            if old is not None:
                old.deleteLater()
            self.content = None

    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.model = None
        self._drop_content()
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.lbl_placeholder.setText(text)
        self.stack.setCurrentIndex(0)

    def clear(self, text: str = "") -> None:
        self._placeholder(text or MSG_NO_LOG)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    # ---------------- 模型 ----------------
    def set_model(self, model: AdviceModel) -> None:
        """畫一份判讀。和上一份相同(面板的重建計時器多觸發了一次)就不重畫。固定翼、直升機、未知機型 → 不適用佔位(不提供判讀)。"""
        if self.placeholder_text == "" and self.model is not None and self.model == model:
            return
        g = model.gate
        if g.mode == "none":
            self.show_na(NOT_PROVIDED)
            return
        self._drop_content()
        self.model = model
        self.placeholder_text = ""
        res = {r.rule_id: r for r in model.results}
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)
        lay.addWidget(self._top(model, res))
        if model.applicable:
            lay.addWidget(self._abort_grid(model, res))
            lay.addWidget(self._tree(model, res))
            self.lbl_legend = _label(LEGEND, theme.MUTED, 8.5)
            self.lbl_legend.setToolTip("中止條件格與分層樹的形狀符號（報告頁『判讀』一節同一套）；頁頂琥珀 chip 的 ▲ 是『注意』")
            lay.addWidget(self.lbl_legend)
            extra = self._extras(model)
            if extra is not None:
                lay.addWidget(extra)
            lay.addWidget(self._collapsible(model, res))
        lay.addStretch(1)
        self.content = content
        self.scroll.setWidget(content)
        self.stack.setCurrentIndex(1)
        if not model.applicable:
            self.state, self.state_tip = STATUS_NA, g.sentence or g.chip
        elif any(r.outcome == "flagged" for r in model.results):
            self.state, self.state_tip = STATUS_WARN, model.headline
        else:
            self.state, self.state_tip = STATUS_DONE, model.headline           # 沒有旗標 = 中性的『已分析』(不是綠色的結論)

    def _relay(self, ref) -> None:
        self.evidenceRequested.emit(ref)

    # ---- 頁頂:chip、結論 / 橫幅 ----
    def _top(self, model: AdviceModel, res: dict[str, RuleResult]) -> QWidget:
        g = model.gate
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        host = QWidget()
        flow = FlowLayout(host, 6)
        amber_gate = g.mode != "full"
        flow.addWidget(chip(("▲ " if amber_gate else "") + g.chip, theme.S_WARN if amber_gate else None,
                            "\n".join(x for x in (g.sentence, rule_tip(res["ADV:vehicle-gate"]) if "ADV:vehicle-gate" in res else "") if x)))
        if model.applicable and model.firmware_verified is False:
            flow.addWidget(chip("▲ 韌體未查證", theme.S_WARN, f"{FW_NOTE}\n{TIP_MORE}"))
        disc = res.get("ADV:disclaimer")
        if disc is not None:
            flow.addWidget(chip(f"▲ {disc.title}", theme.S_WARN, f"{_level_tag(disc.levels)}\n{TIP_MORE}"))
        v.addWidget(host)
        if disc is not None:                                       # 全域免責放頁頂、看得到(全文在報告頁)
            self.lbl_disclaimer = _label(DISCLAIMER_SHORT, theme.MUTED, 9.0, wrap=True)
            self.lbl_disclaimer.setToolTip(TIP_MORE)
            v.addWidget(self.lbl_disclaimer)
        if not model.applicable:                                   # 多旋翼 / 4+1 判讀不沿用:只有一句話(摘要卡的量測仍有效)
            v.addWidget(_label(g.sentence, theme.INK_2, 10.0, wrap=True))
            return box
        stop = any(r.outcome == "flagged" and r.kind == "abort" for r in model.results)
        if stop:
            lab = _label(f"{GLYPH['flagged']} {model.headline}", theme.INK, 10.5, bold=True, wrap=True)
            lab.setStyleSheet(f"color:{theme.INK};background:{rgba(theme.S_WARN, 0.22)};border:1px solid {rgba(theme.S_WARN, 0.8)};"
                              f"border-radius:6px;padding:5px 10px;font-size:10.5pt;font-weight:600;")
        else:
            lab = _label(model.headline, theme.INK_2, 10.5, bold=True, wrap=True)
        head = res.get("ADV:headline")
        lab.setToolTip((f"{head.title} {_level_tag(head.levels)}\n" if head is not None else "") + TIP_MORE)
        self.banner = lab
        v.addWidget(lab)
        return box

    # ---- 中止條件格 ----
    def _abort_grid(self, model: AdviceModel, res: dict[str, RuleResult]) -> QWidget:
        box = QFrame()
        box.setObjectName("AdviceBox")
        box.setStyleSheet(f"QFrame#AdviceBox{{background:{theme.PANEL};border:1px solid {theme.BORDER};border-radius:8px;}}")
        v = QVBoxLayout(box)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(2)
        v.addWidget(_label(ABORT_TITLE, theme.MUTED, 8.5))
        head = QHBoxLayout()
        cond = _label("條件", theme.MUTED, 8.5)
        cond.setFixedWidth(_COND_W)
        head.addWidget(cond)
        for _f, name in ABORT_COLS:
            h = _label(name, theme.MUTED, 8.5)
            h.setFixedWidth(_CELL_W)
            h.setAlignment(Qt.AlignmentFlag.AlignCenter)
            head.addWidget(h)
        head.addStretch(1)
        v.addLayout(head)
        cells = {c.condition: c for c in model.aborts}
        for name in ABORT_CONDITIONS:
            c = cells.get(name)
            ids = [i for f, _n in ABORT_COLS for i in (getattr(c, f) if c is not None else ())]
            rs = [res[i] for i in ids if i in res]
            row = _Clickable(first_evidence(rs))
            row.clicked.connect(self._relay)
            row.setObjectName("AdviceRow")
            row.setStyleSheet(f"QFrame#AdviceRow{{background:transparent;border:none;border-top:1px solid {theme.GRID};}}")
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 1, 0, 1)
            lab = _label(name + (SUSPECT if c is not None and c.needs_user else ""), theme.INK_2, 9.0)
            lab.setFixedWidth(_COND_W)
            h.addWidget(lab)
            for f, _n in ABORT_COLS:
                cell_rs = [res[i] for i in (getattr(c, f) if c is not None else ()) if i in res]
                text = " ".join(dict.fromkeys(glyph_of(r) for r in cell_rs))
                color = theme.S_WARN if f in ("hard", "needs_user") and cell_rs else (theme.MUTED if f in ("cannot", "clear") else theme.INK_2)
                cl = _label(text, color, 10.0, bold=f in ("hard", "needs_user"))
                cl.setFixedWidth(_CELL_W)
                cl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                h.addWidget(cl)
            h.addStretch(1)
            row.setToolTip("\n".join(rule_tip(r) for r in rs) if rs else "這個條件沒有規則被評估")
            self.rows[name] = row
            v.addWidget(row)
        return box

    # ---- 分層樹 ----
    def _node(self, n: LayerNode, model: AdviceModel, res: dict[str, RuleResult]) -> _Clickable:
        rs = [res[i] for i in n.rules if i in res]
        labels = {x.node_id: x.label for x in model.layers}
        w = _Clickable(first_evidence(rs))
        w.clicked.connect(self._relay)
        w.setObjectName("AdviceNode")
        whole = [rid for g, rid in n.greyed if "." not in g]
        dim = bool(n.blocked_by) or bool(whole)
        flagged = any(r.outcome == "flagged" for r in rs)
        border = theme.S_WARN if flagged and not dim else theme.BORDER
        style = "dashed" if n.not_analyzed and not rs else "solid"
        bg = theme.SURFACE if dim else theme.PANEL
        w.setStyleSheet(f"QFrame#AdviceNode{{background:{bg};border:1px {style} {border};border-radius:6px;}}")
        v = QVBoxLayout(w)
        v.setContentsMargins(6, 4, 6, 4)
        v.setSpacing(1)
        v.addWidget(_label(n.label, theme.MUTED if dim else theme.INK, 9.0, bold=not dim, wrap=True))
        tips = [rule_tip(r) for r in rs]
        if n.blocked_by:
            ups = "、".join(labels.get(u, u).split(" ")[0] for u in n.blocked_by)
            v.addWidget(_label(f"{TEXT_HOLD}：先處理 {ups} 層", theme.MUTED, 8.5, wrap=True))
        elif whole:
            v.addWidget(_label(TEXT_HOLD, theme.MUTED, 8.5))
        if rs:
            v.addWidget(_label(" ".join(glyph_of(r) for r in rs), theme.S_WARN if flagged else theme.INK_2, 9.5))
        elif n.not_analyzed:
            v.addWidget(_label(TEXT_NOT_ANALYZED, theme.MUTED, 8.5))
        for g, rid in n.greyed:
            if "." in g:
                ax = AXIS_NAME.get(g.split(".")[1], g.split(".")[1])
                v.addWidget(_label(f"{ax} {TEXT_HOLD}", theme.MUTED, 8.5))
                r = res.get(rid)
                if r is not None:
                    tips.append(f"{ax} {TEXT_HOLD}：{r.title}")
        if n.not_analyzed:
            tips.append(f"{TEXT_NOT_ANALYZED}：這一層此工具還沒有分析")
        w.setToolTip("\n".join(tips) if tips else "這一層沒有判讀規則")
        w.setMinimumWidth(78)
        self.nodes[n.node_id] = w
        return w

    def _tree(self, model: AdviceModel, res: dict[str, RuleResult]) -> QWidget:
        box = QFrame()
        box.setObjectName("AdviceBox")
        box.setStyleSheet(f"QFrame#AdviceBox{{background:{theme.PANEL};border:1px solid {theme.BORDER};border-radius:8px;}}")
        v = QVBoxLayout(box)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(4)
        v.addWidget(_label(TREE_TITLE, theme.MUTED, 8.5))
        by = {n.node_id: n for n in model.layers}
        row = QHBoxLayout()
        row.setSpacing(4)

        def arrow() -> QLabel:
            a = _label("→", theme.MUTED, 10.0)
            a.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return a

        # R14:A → 基本懸停 → {懸停工作點、B} → C → D → E → F(I 層不在樹上)
        for step in TREE_STEPS:
            nodes = [by[i] for i in step if i in by]
            if not nodes:
                continue
            if row.count():
                row.addWidget(arrow())
            if len(nodes) == 1:
                row.addWidget(self._node(nodes[0], model, res), 1)
            else:
                col = QVBoxLayout()
                col.setSpacing(4)
                for n in nodes:
                    col.addWidget(self._node(n, model, res))
                row.addLayout(col, 1)
        v.addLayout(row)
        after = [n for n in model.layers if n.group == "after_eval"]
        if after:
            ab = QHBoxLayout()
            ab.setSpacing(6)
            ab.addWidget(_label(AFTER_TITLE, theme.MUTED, 8.5))
            for n in after:
                ab.addWidget(self._node(n, model, res))
            ab.addStretch(1)
            v.addLayout(ab)
        return box

    # ---- 流程 / 資料品質的 chip(判不了與其他未驗證條目另外收合) ----
    @staticmethod
    def _extra_results(model: AdviceModel) -> list[RuleResult]:
        """排成 chip 的流程 / 資料品質結果:不是判不了,且不是琥珀層級——琥珀層級的判讀起點例外(帶層級標記,不藏在收合的未驗證條目裡)。"""
        return [r for r in model.results if r.node in ("flow", "data") and r.outcome != "cannot_judge" and (not r.amber or r.outcome == "flagged")]

    def _extras(self, model: AdviceModel) -> QWidget | None:
        rs = self._extra_results(model)
        if not rs:
            return None
        host = QWidget()
        flow = FlowLayout(host, 6)
        for r in rs:
            tag = _level_tag(r.levels) if r.amber else ""
            flow.addWidget(chip(f"{glyph_of(r)} {tag}{r.title}", theme.S_WARN if r.outcome == "flagged" else None, rule_tip(r)))
        return host

    # ---- 判不了(收合,只顯示條數)與〔待驗證〕〔工程〕【推論】條目(琥珀色,收合) ----
    def _collapsible(self, model: AdviceModel, res: dict[str, RuleResult]) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        cj = [r for r in model.results if r.outcome == "cannot_judge"]
        self.btn_cannot = self._section(v, f"{CANNOT_TEXT} {model.cannot_judge_count} 條", theme.INK_2,
                                        [(f"{GLYPH['cannot_judge']} {_level_tag(r.levels) if r.amber else ''}{r.title}（{REASON_TEXT.get(r.reason, r.reason)}）",
                                          rule_tip(r), theme.S_WARN if r.amber else theme.MUTED) for r in cj])
        # 別處已經看得到的不重複:頁頂 chip(機型、韌體、免責、結論)、判不了清單、流程 / 資料品質 chip
        shown = {r.rule_id for r in self._extra_results(model)}
        amb = [r for r in model.results if r.amber and r.node != "top" and r.outcome != "cannot_judge" and r.rule_id not in shown]
        if amb:
            self.btn_amber = self._section(v, f"▲ {AMBER_TEXT} {len(amb)} 條", theme.S_WARN,
                                           [(f"{_level_tag(r.levels)}{r.title}", rule_tip(r), theme.S_WARN) for r in amb])
        return box

    @staticmethod
    def _section(v: QVBoxLayout, title: str, color: str, items: list[tuple[str, str, str]]) -> QToolButton:
        btn = QToolButton()
        btn.setCheckable(True)
        btn.setChecked(False)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setStyleSheet(f"QToolButton{{color:{color};background:transparent;border:none;font-size:9pt;}}")
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(16, 0, 0, 2)
        bl.setSpacing(1)
        for text, tip, c in items:
            lab = _label(text, c, 8.5)
            lab.setToolTip(tip)
            bl.addWidget(lab)
        body.setVisible(False)                                   # 預設收合

        def toggle(on: bool) -> None:
            body.setVisible(on)
            btn.setText(f"{'▼' if on else '▶'} {title}")

        btn.toggled.connect(toggle)
        toggle(False)
        btn.setEnabled(bool(items))
        v.addWidget(btn)
        v.addWidget(body)
        return btn

    # ---------------- 頁面契約 ----------------
    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        self.shown.emit()

    def set_time(self, t) -> None:          # 沒有時間軸
        return None

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        """畫面上看得到的文字(文字預算用;收合的內容與 tooltip 不算)。"""
        if self.stack.currentIndex() == 0 or self.content is None:
            return [self.lbl_placeholder.text()]
        root = self.content
        out: list[str] = []
        for w in root.findChildren(QWidget):
            if isinstance(w, (QLabel, QAbstractButton)) and w.isVisibleTo(root) and w.text():
                out.append(w.text())
        return out


__all__ = ["ABORT_COLS", "ABORT_TITLE", "AFTER_TITLE", "AdvicePage", "DISCLAIMER_SHORT", "GLYPH", "LEGEND", "MSG_NO_LOG", "NOT_PROVIDED", "SUSPECT",
           "TEXT_HOLD", "TEXT_NOT_ANALYZED", "TIP_MORE", "TREE_STEPS", "TREE_TITLE", "first_evidence", "glyph_of", "outcome_text", "rule_tip"]
