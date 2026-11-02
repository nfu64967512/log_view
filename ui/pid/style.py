"""PID 分頁共用的外觀小工具:狀態 → 顏色 + 形狀符號、圓角 chip、佔位 QSS。

狀態色永遠配形狀符號與文字,不單靠顏色(色盲 / 列印):✓ 通過、▲ 注意、■ 明顯問題、— 不適用、✗ 失敗。
狀態詞彙與 ``core.pid_types`` 相同(ok / warn / bad / na / fail),另加一個只在 UI 用的 ``STATUS_DONE``(●『已分析』)。

**內層分頁標籤的狀態符號只有『已分析』(中性灰 ●,沒有任何缺陷旗標)與『注意』(▲,分析器旗標了發現、或這頁有限制)**——頁面級別不使用綠色 ✓『正常』:
一個頁面『沒有旗標』不等於『這架飛機正常』(追蹤頁沒有判定門檻、馬達頁只量不對稱不判定原因、Yaw 的『說得通』只是模型相符,不是健康)。
綠色 ✓ 只留給『訊息齊全』這種事實性的可用狀態(盤點磚),不用在頁面結論。
"""
from __future__ import annotations

import re

from PyQt6.QtCore import QMargins, QPoint, QRect, QSize, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QLabel, QLayout, QSizePolicy

from core.pid_types import STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_OK, STATUS_WARN

from .. import theme

#: 『已分析』:分析跑完、沒有缺陷旗標。**中性**(不是綠色、不寫『正常』):它只說『有結果可看』,不說『沒問題』
STATUS_DONE = "done"

STATE_GLYPH = {STATUS_OK: "✓", STATUS_DONE: "●", STATUS_WARN: "▲", STATUS_BAD: "■", STATUS_NA: "—", STATUS_FAIL: "✗"}
STATE_COLOR = {STATUS_OK: theme.S_GOOD, STATUS_DONE: theme.INK_2, STATUS_WARN: theme.S_WARN, STATUS_BAD: theme.S_CRIT, STATUS_NA: theme.MUTED, STATUS_FAIL: theme.S_CRIT}
STATE_TEXT = {STATUS_OK: "通過", STATUS_DONE: "已分析", STATUS_WARN: "注意", STATUS_BAD: "有問題", STATUS_NA: "不適用", STATUS_FAIL: "失敗"}

#: 分析器(``pid_advisor.windows``)的限制字句是為命令列寫的(『請用 --t0/--t1 指定』);GUI 沒有這些旗標,在頁面這一層換成 GUI 的操作(分析器的輸出不改)
GUI_RANGE_HINT = "請在左側欄設好起訖(範圍顯示為「自訂」),再按「重新分析」"
_CLI_RANGE = re.compile(r"請用\s*--t0\s*/?\s*(?:--t1)?\s*指定")


def gui_text(text: str) -> str:
    """分析器文字 → GUI 用字:命令列旗標的說明換成 GUI 的操作。沒有旗標字樣的文字原樣回傳。"""
    out = _CLI_RANGE.sub(GUI_RANGE_HINT, text)
    return out.replace("--t0/--t1", "自訂範圍").replace("--t0", "自訂起點").replace("--t1", "自訂終點")


def rgba(color: str, a: float) -> str:
    c = QColor(color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{a:.2f})"


def chip(text: str, color: str | None = None, tip: str = "", strong: bool = False) -> QLabel:
    """圓角小標籤；color = None 為中性灰。狀態色只會和文字(與形狀符號)一起出現。"""
    lab = QLabel(text)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    if color is None:
        css = f"color:{theme.INK_2};background:#2a2a28;border:1px solid {theme.BORDER};"
    else:
        css = (f"color:{theme.INK if strong else color};background:{rgba(color, 0.30 if strong else 0.13)};"
               f"border:1px solid {rgba(color, 0.75 if strong else 0.5)};")
    lab.setStyleSheet(f"QLabel{{{css}border-radius:9px;padding:1px 8px;font-size:9pt;{'font-weight:600;' if strong else ''}}}")
    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lab.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    if tip:
        lab.setToolTip(tip)
    return lab


def state_text(state: str, text: str) -> str:
    """『✓ 文字』:形狀符號 + 文字。"""
    return f"{STATE_GLYPH.get(state, '●')} {text}"


class FlowLayout(QLayout):
    """由左到右排、放不下就換行的版面(chip 列用)。"""

    def __init__(self, parent=None, spacing: int = 6) -> None:
        super().__init__(parent)
        self._items: list = []
        self._space = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:  # noqa: N802 — Qt 命名
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, i: int):  # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i: int):  # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, w: int) -> int:  # noqa: N802
        return self._layout(QRect(0, 0, w, 0), dry=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._layout(rect, dry=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return s + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _layout(self, rect: QRect, dry: bool) -> int:
        m = self.contentsMargins()
        r = rect.marginsRemoved(QMargins(m.left(), m.top(), m.right(), m.bottom()))
        x, y, line_h = r.x(), r.y(), 0
        for it in self._items:
            w, h = it.sizeHint().width(), it.sizeHint().height()
            if x + w > r.right() + 1 and line_h > 0:
                x, y, line_h = r.x(), y + line_h + self._space, 0
            if not dry:
                it.setGeometry(QRect(QPoint(x, y), it.sizeHint()))
            x += w + self._space
            line_h = max(line_h, h)
        return y + line_h - rect.y() + m.bottom()
