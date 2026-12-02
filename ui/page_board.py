"""通用的看板頁(改版計畫 6):資料總覽、軌跡播放、報告。

``BoardPage`` = 頁頂「編排版面」+ 可選的一句結論 + ``WidgetBoard``;播放頭只轉給畫面上看得到的卡(``board.on_screen``),
捲動 / 展開後補上。``framed`` = 只有外框的單張卡,給欄位瀏覽 / 參數 / 訊息這類工具型頁面(不加結論句)。
"""
from __future__ import annotations

from collections.abc import Sequence

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from . import theme
from .board import BoardCard, WidgetBoard, on_screen
from .plots import PlotWidget


class BoardPage(QWidget):
    def __init__(self, key: str, cards: Sequence[tuple[str, str, QWidget, int, bool]], *, verdict: bool = False,
                 settings: QSettings | None = None, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 4)
        v.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.btn_edit = QPushButton("編排版面")
        self.btn_edit.setCheckable(True)
        self.btn_edit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_edit.setToolTip("移動、換寬、收起小工具,或從清單勾回")
        top.addWidget(self.btn_edit)
        self._has_verdict = verdict
        self.lbl_verdict = QLabel("")
        self.lbl_verdict.setWordWrap(True)
        self.lbl_verdict.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_verdict.setStyleSheet(f"color:{theme.INK};font-size:13pt;font-weight:600;background:transparent;")
        self.lbl_verdict.hide()
        top.addWidget(self.lbl_verdict, 1)
        if not verdict:
            top.addStretch(1)
        v.addLayout(top)
        self.board = WidgetBoard(key, settings=settings)
        for k, title, body, span, hidden in cards:
            self.board.add_card(BoardCard(k, title, body, span=span, hidden=hidden))
        self.board.restore()
        v.addWidget(self.board, 1)
        self.btn_edit.toggled.connect(self.board.set_edit)
        self.board.layoutChanged.connect(self._catch_up)
        self.board.scroll.verticalScrollBar().valueChanged.connect(self._catch_up)
        self._t = None

    def set_verdict(self, text: str) -> None:
        self.lbl_verdict.setText(text)
        self.lbl_verdict.setVisible(self._has_verdict and bool(text))

    def set_time(self, t) -> None:
        self._t = t
        for key in self.board.visible_keys():
            body = self.board.card(key).body
            if hasattr(body, "set_time") and on_screen(body):
                body.set_time(t)

    def _catch_up(self, *_a) -> None:
        if self._t is not None:
            QTimer.singleShot(0, lambda: self.set_time(self._t))

    def export_png(self, path: str) -> bool:
        """主視窗「匯出目前圖表 PNG」:存第一張看得到的圖;沒有圖(報告頁)就存整頁。"""
        for key in self.board.visible_keys():
            body = self.board.card(key).body
            if isinstance(body, PlotWidget):
                body.save_png(path, dpi=160)
                return True
        return bool(self.grab().save(path, "PNG"))


def framed(title: str, body: QWidget) -> QWidget:
    """工具型頁面:只換外框(一張卡,沒有編排按鈕、沒有結論句)。``w.card`` 是那張卡。"""
    w = QWidget()
    v = QVBoxLayout(w)
    v.setContentsMargins(4, 6, 4, 4)
    w.card = BoardCard("tool", title, body, span=12)
    v.addWidget(w.card)
    return w


__all__ = ["BoardPage", "framed"]
