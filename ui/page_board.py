"""只有一張卡的頁面(改版計畫 6):資料總覽、軌跡播放、報告、欄位瀏覽、參數、訊息。

一張卡不用小工具板(編排只會把唯一的卡收掉、縮窄),改成撐滿整頁的卡片外框。資料總覽另有頁頂一句結論。
播放頭只在畫布看得到時轉給圖(``board.on_screen``);只有圖才提供 ``export_png``(報告頁照舊回「目前分頁不是圖表」)。
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from . import theme
from .board import BoardCard, on_screen
from .plots import PlotWidget


class CardPage(QWidget):
    def __init__(self, title: str, body: QWidget, *, verdict: bool = False, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 4)
        v.setSpacing(10)
        self._has_verdict = verdict
        self.lbl_verdict = QLabel("")
        self.lbl_verdict.setWordWrap(True)
        self.lbl_verdict.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_verdict.setStyleSheet(f"color:{theme.INK};font-size:13pt;font-weight:600;background:transparent;")
        self.lbl_verdict.hide()
        v.addWidget(self.lbl_verdict)
        self.card = BoardCard("page", title, body, span=12)
        v.addWidget(self.card, 1)
        self.body = body
        if isinstance(body, PlotWidget):
            self.export_png = self._export_png

    def set_verdict(self, text: str) -> None:
        self.lbl_verdict.setText(text)
        self.lbl_verdict.setVisible(self._has_verdict and bool(text))

    def set_time(self, t) -> None:
        if hasattr(self.body, "set_time") and on_screen(self.body):
            self.body.set_time(t)

    def _export_png(self, path: str) -> bool:
        self.body.save_png(path, dpi=160)
        return True


def framed(title: str, body: QWidget, *, verdict: bool = False) -> CardPage:
    return CardPage(title, body, verdict=verdict)


__all__ = ["CardPage", "framed"]
