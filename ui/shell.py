"""改版外殼的兩個元件:左側分組導覽 ``NavRail`` 與 log 卡 ``LogCard``(docs/superpowers/specs/2026-12-02-app-redesign-design.md)。

- ``NavRail``:群組標題(objectName ``NavGroup``)+ 互斥的導覽按鈕(objectName ``NavItem``,checkable)。按鈕不搶焦點——
  空白鍵 / 方向鍵是播放快捷鍵,點過導覽後仍要控制播放。點按鈕 → ``pageRequested(key)``;``set_current`` 只改選取、不發訊號
  (程式切分頁時讓導覽跟著變,不會繞回來再切一次)。
- ``LogCard``:目前的 log 名稱、機型 / 時長、分析區間,與「開啟 .bin…」「模擬資料」兩個按鈕。
- ``svg_icon``:16×16 stroke 圖示(path 字串與 Claude Design 草稿同一套);沒有 SVG 影像外掛時回傳空圖示,只顯示文字。
"""
from __future__ import annotations

from collections.abc import Sequence

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QImage, QPixmap
from PyQt6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

NavEntry = tuple[str, str, str]          # (key, 標籤, 16×16 viewBox 的 SVG path)


def svg_icon(path_d: str, color: str, size: int = 16) -> QIcon:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 16 16" fill="none" '
           f'stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="{path_d}"/></svg>')
    img = QImage.fromData(svg.encode("utf-8"), "SVG")
    return QIcon() if img.isNull() else QIcon(QPixmap.fromImage(img))


class NavRail(QWidget):
    pageRequested = pyqtSignal(str)

    def __init__(self, groups: Sequence[tuple[str, Sequence[NavEntry]]], parent=None):
        super().__init__(parent)
        self.setObjectName("NavColumn")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for title, entries in groups:
            lab = QLabel(title)
            lab.setObjectName("NavGroup")
            v.addWidget(lab)
            for key, label, icon_d in entries:
                b = QPushButton(label)
                b.setObjectName("NavItem")
                b.setCheckable(True)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.setIcon(svg_icon(icon_d, "#CBD5E1"))
                b.setIconSize(QSize(16, 16))
                b.clicked.connect(lambda _=False, k=key: self._on_click(k))
                self._group.addButton(b)
                self._buttons[key] = b
                v.addWidget(b)
        v.addStretch(1)

    def _on_click(self, key: str) -> None:
        self.set_current(key)
        self.pageRequested.emit(key)

    def set_current(self, key: str) -> None:
        if key in self._buttons:
            self._buttons[key].setChecked(True)

    def current(self) -> str:
        b = self._group.checkedButton()
        return next((k for k, v in self._buttons.items() if v is b), "")

    def button(self, key: str) -> QPushButton:
        return self._buttons[key]

    def keys(self) -> list[str]:
        return list(self._buttons)


class LogCard(QFrame):
    openRequested = pyqtSignal()
    simRequested = pyqtSignal()

    EMPTY_NAME = "尚未載入"
    EMPTY_DETAIL = "開啟 .bin 或用模擬資料"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LogCard")
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(4)
        self.lbl_name = QLabel(self.EMPTY_NAME)
        self.lbl_name.setObjectName("LogName")
        self.lbl_detail = QLabel(self.EMPTY_DETAIL)
        self.lbl_detail.setObjectName("LogDetail")
        self.lbl_window = QLabel("")
        self.lbl_window.setObjectName("LogWindow")
        for lab in (self.lbl_name, self.lbl_detail, self.lbl_window):
            lab.setWordWrap(True)
            lab.setTextFormat(Qt.TextFormat.PlainText)
            v.addWidget(lab)
            if lab is self.lbl_name:
                #: 解析 .bin 的進度(主視窗的 ``self.progress`` 指向它;平常藏著)
                self.progress = QProgressBar()
                self.progress.setRange(0, 100)
                self.progress.setTextVisible(False)
                self.progress.setFixedHeight(6)
                self.progress.hide()
                v.addWidget(self.progress)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.btn_open = QPushButton("開啟 .bin…")
        self.btn_sim = QPushButton("模擬資料")
        for b, sig in ((self.btn_open, self.openRequested), (self.btn_sim, self.simRequested)):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)        # 空白鍵是播放鍵,不該重新載入
            b.clicked.connect(sig)
            row.addWidget(b)
        v.addLayout(row)
        self.set_window("")

    def set_log(self, name: str, detail: str = "") -> None:
        self.lbl_name.setText(name or self.EMPTY_NAME)
        self.lbl_detail.setText(detail)
        self.lbl_detail.setVisible(bool(detail))

    def set_window(self, text: str) -> None:
        self.lbl_window.setText(text)
        self.lbl_window.setVisible(bool(text))
