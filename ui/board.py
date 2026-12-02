"""可調小工具板(docs/superpowers/specs/2026-12-02-app-redesign-design.md 目標 2、3)。

- ``BoardCard``:一張卡 = 小灰標題(``CardTitle``)→ 一句粗體結論(``CardHeadline``,可空)→ 內容。狀態 chip 一定是「形狀符號 + 文字」
  (▲ 注意、✓ 跟得上、✕ 嚴重、— 排除),不只靠顏色;編排模式才出現 ← → ⤢ ✕ 四個按鈕。
- ``WidgetBoard``:12 格網格,依可見順序逐張放、放不下換行;卡片可往前 / 往後移、換寬(4 / 6 / 8 / 12)、收起,從編排列的勾選框勾回、還原預設。
  窄版(板子寬 < 840 px)每張卡佔整列。版面存在 ``QSettings`` 的 ``board/<page_key>``(JSON),讀回時容錯:壞掉的 JSON / 版本不符 → 預設;
  不認得的卡忽略;設定裡沒有的卡(新版加的)依預設順序接在最後、依預設決定是否收起;不合法的寬度用該卡的預設寬度。
"""
from __future__ import annotations

import json

from PyQt6.QtCore import QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QToolButton,
                             QVBoxLayout, QWidget)

from .pid.style import FlowLayout

COLUMNS = 12
SPANS = (4, 6, 8, 12)
NARROW_PX = 840                  # 兩欄時每張 6 格卡約 410 px;1560 寬視窗 + 誤差分析抽屜的看板約 890 px
SETTINGS = ("aesil_log_viewer", "aesil_log_viewer")      # == ui.mavlog.SETTINGS / ui.map3d.SETTINGS(測試把關)
LEVEL_GLYPH = {"ok": "✓", "warn": "▲", "crit": "✕", "out": "—"}
EMPTY_TEXT = "全部小工具都收起了。按「編排版面」把要看的勾回來。"
_TOOLS = (("btn_left", "←", "往前移"), ("btn_right", "→", "往後移"), ("btn_width", "⤢", "換寬度"), ("btn_hide", "✕", "收起"))


def on_screen(w: QWidget) -> bool:
    """這個元件現在能不能在畫面上重畫(blit)。matplotlib 圖看它的畫布:工具列或下方提示列露出、
    畫布本身被捲出畫面時,元件的 visibleRegion 仍不是空的,但對畫布 blit 會讓 Qt 原生閃退。"""
    c = getattr(w, "canvas", None)
    c = c if isinstance(c, QWidget) else w
    return w.isVisible() and c.isVisible() and not c.visibleRegion().isEmpty()


def _repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


class BoardCard(QFrame):
    moveRequested = pyqtSignal(int)
    widthRequested = pyqtSignal()
    hideRequested = pyqtSignal()

    def __init__(self, key: str, title: str, body: QWidget, *, span: int = 4, hidden: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("BoardCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.key, self.body = key, body
        self.default_span = span if span in SPANS else SPANS[0]
        self.default_hidden = hidden
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 16)
        v.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(6)
        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("CardTitle")
        head.addWidget(self.lbl_title, 1)
        self.chip = QLabel()
        self.chip.setObjectName("StatusChip")
        self.chip.hide()
        head.addWidget(self.chip)
        for attr, glyph, name in _TOOLS:
            b = QToolButton()
            b.setObjectName("CardTool")
            b.setText(glyph)
            b.setToolTip(name)
            b.setAccessibleName(name)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.hide()
            setattr(self, attr, b)
            head.addWidget(b)
        self.btn_left.clicked.connect(lambda: self.moveRequested.emit(-1))
        self.btn_right.clicked.connect(lambda: self.moveRequested.emit(1))
        self.btn_width.clicked.connect(self.widthRequested)
        self.btn_hide.clicked.connect(self.hideRequested)
        v.addLayout(head)
        self.lbl_headline = QLabel()
        self.lbl_headline.setObjectName("CardHeadline")
        self.lbl_headline.setWordWrap(True)
        self.lbl_headline.hide()
        v.addWidget(self.lbl_headline)
        v.addWidget(body, 1)

    def set_headline(self, text: str) -> None:
        self.lbl_headline.setText(text)
        self.lbl_headline.setVisible(bool(text))

    def set_status(self, text: str, level: str = "none") -> None:
        glyph = LEVEL_GLYPH.get(level, "")
        self.chip.setText(f"{glyph} {text}" if glyph else text)
        self.chip.setProperty("level", level)
        _repolish(self.chip)
        self.chip.setVisible(bool(text))

    def set_edit(self, on: bool) -> None:
        for attr, _g, _n in _TOOLS:
            getattr(self, attr).setVisible(on)
        self.setProperty("edit", "true" if on else "false")
        _repolish(self)


class WidgetBoard(QWidget):
    layoutChanged = pyqtSignal()

    def __init__(self, page_key: str, *, settings: QSettings | None = None, parent=None):
        super().__init__(parent)
        self._page = page_key
        # 不用 QSettings(org, app):那個建構子固定 NativeFormat(登錄)、不理 setDefaultFormat,測試就隔離不了(正式執行的預設格式本來就是 Native)
        self._settings = settings if settings is not None else QSettings(QSettings.defaultFormat(), QSettings.Scope.UserScope, *SETTINGS)
        self._cards: dict[str, BoardCard] = {}
        self._default: list[str] = []
        self._order: list[str] = []
        self._span: dict[str, int] = {}
        self._hidden: set[str] = set()
        self._edit = False
        self._narrow: bool | None = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        self.tray = QWidget()
        self.tray.setObjectName("BoardTray")
        self.tray.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        th = QHBoxLayout(self.tray)
        th.setContentsMargins(14, 10, 14, 10)
        th.addWidget(QLabel("顯示哪些小工具"))
        checks = QWidget()
        self._checks_flow = FlowLayout(checks, spacing=10)
        th.addWidget(checks, 1)
        self.btn_reset = QPushButton("還原預設")
        self.btn_reset.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_reset.clicked.connect(self.reset)
        th.addWidget(self.btn_reset)
        self.tray.hide()
        self.tray_checks: dict[str, QCheckBox] = {}
        outer.addWidget(self.tray)

        self.empty_hint = QLabel(EMPTY_TEXT)
        self.empty_hint.setObjectName("BoardEmpty")
        self.empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_hint.hide()
        outer.addWidget(self.empty_hint)

        scroll = self.scroll = QScrollArea()             # 看板的捲動區(誤差分析頁捲動時要補播放頭)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        self._grid = QGridLayout(inner)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(16)
        for c in range(COLUMNS):
            self._grid.setColumnStretch(c, 1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

    # ---------------------------------------------------------------- 建立與讀回

    def add_card(self, card: BoardCard) -> BoardCard:
        k = card.key
        card.setParent(self._grid.parentWidget())       # 收起的卡也要有父元件,不然顯示時會變成獨立視窗
        self._cards[k] = card
        self._default.append(k)
        self._order.append(k)
        self._span[k] = card.default_span
        if card.default_hidden:
            self._hidden.add(k)
        card.moveRequested.connect(lambda d, k=k: self.move(k, d))
        card.widthRequested.connect(lambda k=k: self.cycle_width(k))
        card.hideRequested.connect(lambda k=k: self.set_hidden(k, True))
        chk = QCheckBox(card.lbl_title.text())
        chk.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        chk.toggled.connect(lambda on, k=k: self.set_hidden(k, not on))
        self.tray_checks[k] = chk
        self._checks_flow.addWidget(chk)
        self._relayout()
        return card

    def restore(self) -> None:
        raw = self._settings.value(f"board/{self._page}")
        try:
            st = json.loads(raw) if isinstance(raw, str) else None
        except ValueError:
            st = None
        if not isinstance(st, dict) or st.get("v") != 1:
            return
        # 登錄檔的值可能被手改或來自別的版本:每一項都驗型別,不合法的部分用預設(bool 是 int 的子類別,寬度要排除它)
        order = st.get("order") if isinstance(st.get("order"), list) else []
        saved = [k for k in dict.fromkeys(k for k in order if isinstance(k, str)) if k in self._cards]
        new = [k for k in self._default if k not in saved]
        self._order = saved + new
        spans = st.get("span") if isinstance(st.get("span"), dict) else {}
        self._span = {k: (v if type(v) is int and v in SPANS else self._cards[k].default_span)
                      for k in self._cards for v in (spans.get(k),)}
        hidden = st.get("hidden") if isinstance(st.get("hidden"), list) else []
        self._hidden = {k for k in hidden if isinstance(k, str) and k in self._cards} | {k for k in new if self._cards[k].default_hidden}
        self._relayout()
        self.layoutChanged.emit()

    # ---------------------------------------------------------------- 編排

    def set_edit(self, on: bool) -> None:
        self._edit = bool(on)
        self.tray.setVisible(self._edit)
        for c in self._cards.values():
            c.set_edit(self._edit)

    def is_edit(self) -> bool:
        return self._edit

    def move(self, key: str, delta: int) -> None:
        vis = self.visible_keys()
        if key not in vis:
            return
        i = vis.index(key)
        j = min(max(i + delta, 0), len(vis) - 1)
        if j == i:
            return
        target = vis[j]
        self._order.remove(key)
        at = self._order.index(target)
        self._order.insert(at if delta < 0 else at + 1, key)
        self._changed()

    def cycle_width(self, key: str) -> None:
        cur = self._span.get(key)
        self._span[key] = SPANS[(SPANS.index(cur) + 1) % len(SPANS)] if cur in SPANS else SPANS[0]
        self._changed()

    def set_hidden(self, key: str, hidden: bool) -> None:
        if key not in self._cards or (key in self._hidden) == bool(hidden):
            return
        (self._hidden.add if hidden else self._hidden.discard)(key)
        self._changed()

    def reset(self) -> None:
        self._order = list(self._default)
        self._span = {k: c.default_span for k, c in self._cards.items()}
        self._hidden = {k for k, c in self._cards.items() if c.default_hidden}
        self._changed()

    # ---------------------------------------------------------------- 查詢

    def visible_keys(self) -> list[str]:
        return [k for k in self._order if k not in self._hidden]

    def span(self, key: str) -> int:
        return COLUMNS if self.width() < NARROW_PX else self._span[key]

    def state(self) -> dict:
        return {"v": 1, "order": list(self._order), "span": dict(self._span), "hidden": [k for k in self._order if k in self._hidden]}

    def card(self, key: str) -> BoardCard:
        return self._cards[key]

    # ---------------------------------------------------------------- 內部

    def _changed(self) -> None:
        self._relayout()
        self._settings.setValue(f"board/{self._page}", json.dumps(self.state(), ensure_ascii=False))
        self.layoutChanged.emit()

    def _relayout(self) -> None:
        while self._grid.count():
            self._grid.takeAt(0)
        for r in range(self._grid.rowCount()):
            self._grid.setRowStretch(r, 0)
        row = col = 0
        vis = self.visible_keys()
        for k in vis:
            span = self.span(k)
            if col + span > COLUMNS:
                row, col = row + 1, 0
            self._grid.addWidget(self._cards[k], row, col, 1, span, Qt.AlignmentFlag.AlignTop)
            self._cards[k].setVisible(True)
            col += span
        for k in self._hidden:
            self._cards[k].setVisible(False)
        self._grid.setRowStretch(row + 1, 1)
        self.empty_hint.setVisible(not vis)
        for k, chk in self.tray_checks.items():
            chk.blockSignals(True)
            chk.setChecked(k not in self._hidden)
            chk.blockSignals(False)
        self._narrow = self.width() < NARROW_PX

    def resizeEvent(self, ev):  # noqa: N802 — Qt 命名
        super().resizeEvent(ev)
        if (self.width() < NARROW_PX) != self._narrow:
            self._relayout()
            self.layoutChanged.emit()                    # 卡片換位置:頁面要補播放頭(不存設定,版面本身沒變)
