"""「誤差分析」頁(改版計畫 3):原本的平面軌跡、誤差熱點、3D 軌跡、誤差時序、軸向誤差、誤差分佈、統計表 7 個分頁合成一張小工具板,
加上「重點數字」卡與一句白話結論(``ui.vio_model``);原本的 ATE 設定面板放在右側可收起的抽屜。

這一頁只負責排版:plot 物件由主視窗建立並照舊 ``render``,這裡把它們放進卡片、把播放頭轉給看得見的卡片。
"""
from __future__ import annotations

from collections.abc import Sequence

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from . import theme
from .board import BoardCard, WidgetBoard
from .vio_model import VioSummary

MSG_NO_RESULT = "選好參考與估測軌跡、按「計算 ATE」後，這裡顯示誤差分析"
DRAWER_W = 360                     # 抽屜不是捲動區時的寬度;ATE 面板(QScrollArea)依內容的最小寬度 + 捲軸算,太寬會讓 1560 寬的視窗掉進看板窄版


class VioPage(QWidget):
    def __init__(self, cards: Sequence[tuple[str, str, QWidget, int, bool]], drawer: QWidget, *, settings: QSettings | None = None, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 4)
        v.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.btn_edit = QPushButton("編排版面")
        self.btn_settings = QPushButton("ATE 設定")
        for b in (self.btn_edit, self.btn_settings):
            b.setCheckable(True)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            top.addWidget(b)
        self.btn_settings.setToolTip("顯示 / 收起右側的 ATE 設定(參考與估測軌跡、對齊、分析區間、匯出)")
        self.lbl_verdict = QLabel(MSG_NO_RESULT)
        self.lbl_verdict.setWordWrap(True)
        self.lbl_verdict.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_verdict.setStyleSheet(f"color:{theme.INK};font-size:13pt;font-weight:600;background:transparent;")
        top.addWidget(self.lbl_verdict, 1)
        v.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(12)
        self.board = WidgetBoard("vio", settings=settings)
        for key, title, widget, span, hidden in cards:
            self.board.add_card(BoardCard(key, title, widget, span=span, hidden=hidden))
        self.board.restore()
        body.addWidget(self.board, 1)
        self.drawer = drawer
        self.drawer.setFixedWidth(self._drawer_width(drawer))
        body.addWidget(self.drawer)
        v.addLayout(body, 1)

        self._t = None
        # 捲出畫面 / 收起時略過的卡,捲回來或重新打開後補上目前的播放頭(暫停時各圖不能停在不同時刻)
        self.board.scroll.verticalScrollBar().valueChanged.connect(self._catch_up)
        self.board.layoutChanged.connect(self._catch_up)
        self.btn_edit.toggled.connect(self.board.set_edit)
        self.btn_settings.toggled.connect(self.drawer.setVisible)
        self.btn_settings.setChecked(True)

    @staticmethod
    def _drawer_width(drawer: QWidget) -> int:
        if isinstance(drawer, QScrollArea) and drawer.widget() is not None:
            w = drawer.widget()
            return max(w.minimumWidth(), w.minimumSizeHint().width()) + drawer.verticalScrollBar().sizeHint().width() + 4
        return DRAWER_W

    def _catch_up(self, *_a) -> None:
        if self._t is not None:
            QTimer.singleShot(0, lambda: self.set_time(self._t))

    def set_summary(self, summary: VioSummary | None) -> None:
        self.lbl_verdict.setText(summary.verdict if summary is not None else MSG_NO_RESULT)
        heads = summary.headlines if summary is not None else {}
        for key in self.board.state()["order"]:
            self.board.card(key).set_headline(heads.get(key, ""))

    def show_settings(self, on: bool) -> None:
        self.btn_settings.setChecked(bool(on))

    def set_time(self, t) -> None:
        """播放頭只轉給畫面上看得到的卡。捲到可視範圍外的圖(例:排在最下面的 3D 軌跡)若被 blit,Qt 會原生崩潰;
        ``PlotWidget.set_time`` 的契約本來就是只對可見的圖呼叫;捲回來或重新打開時由 ``_catch_up`` 補上。"""
        self._t = t
        for key in self.board.visible_keys():
            body = self.board.card(key).body
            if hasattr(body, "set_time") and body.isVisible() and not body.visibleRegion().isEmpty():
                body.set_time(t)

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))


__all__ = ["VioPage", "MSG_NO_RESULT", "DRAWER_W"]
