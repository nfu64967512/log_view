"""「報告」頁(Stage 11,D13):長文字**唯一**的家。內容 = 各產物的 Markdown 原文依固定順序串接(``ui.pid.exporting.merged_report``):
開頭是 GUI 才有的『判讀』一節(知識庫判讀全文與出處,``core.pid_advice.to_markdown``;沒有命令列對應),其後盤點、事件切段、追蹤、馬達、Yaw、
載入的參數檔、比較——每一節與 CLI 的 ``<分析>.md`` 逐字相同;最前面寫 log、範圍與還沒包含的分析。

* 唯讀、等寬字型的**純文字**(``QPlainTextEdit``);不用 ``QTextEdit.setMarkdown`` 渲染(管線表格能不能正確渲染沒有驗證過)。
* 〔複製〕把全文放進剪貼簿(與『匯出 → 合併報告 .md』寫出的是同一段文字)。
* 這一頁**顯示出來**也會啟動證據分析(與摘要頁同一條鏈、同一組工作鍵),報告隨結果到達更新。
* 編輯區與它的 viewport 不接受拖放(檔案一律交給面板處理:.param／.parm／.json)。
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from core.pid_types import STATUS_FAIL, STATUS_NA

from ..style import STATUS_DONE, gui_text

MSG_NO_LOG = "載入 log 後,切到這個分頁顯示合併報告"
HINT = ("開頭的『判讀』一節是 GUI 才有的知識庫判讀;其後各分析的 Markdown 原文與 CLI 的 <分析>.md 逐字相同。純文字顯示,"
        "與『匯出 → 合併報告 .md』寫出的是同一段文字")


class ReportPage(QWidget):
    """報告頁。頁面契約同其他 PID 頁(``state`` / ``state_tip`` / ``placeholder_text``、四個佔位方法、``set_time``、``export_png``、``texts()``、``shown``)。
    ``md`` = 目前顯示的報告全文(佔位時是空字串;〔複製〕複製的就是它)。"""

    shown = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self.md = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(6)
        row = QHBoxLayout()
        self.lbl_hint = QLabel(HINT)
        self.lbl_hint.setObjectName("Hint")
        self.lbl_hint.setWordWrap(True)
        row.addWidget(self.lbl_hint, 1)
        self.btn_copy = QPushButton("複製")
        self.btn_copy.setToolTip("把報告全文複製到剪貼簿(純文字的 Markdown)")
        self.btn_copy.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_copy.clicked.connect(self.copy)
        row.addWidget(self.btn_copy)
        lay.addLayout(row)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)           # Markdown 表格是長行:不折行,左右捲動
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.text.setAcceptDrops(False)
        self.text.viewport().setAcceptDrops(False)
        lay.addWidget(self.text, 1)
        self.clear()

    # ---------------- 內容 ----------------
    def set_text(self, md: str) -> None:
        """顯示報告全文(相同內容不重設,捲動位置不跳)。"""
        md = str(md or "")
        if md == self.md and self.placeholder_text == "":
            return
        bar = self.text.verticalScrollBar()
        pos = bar.value() if self.placeholder_text == "" else 0
        self.md = md
        self.placeholder_text = ""
        self.text.setPlainText(md)
        bar.setValue(min(pos, bar.maximum()))
        self.state = STATUS_DONE if md.strip() else None
        self.state_tip = "合併報告(各分析的 Markdown)" if md.strip() else ""
        self.btn_copy.setEnabled(bool(md.strip()))

    def copy(self) -> None:
        """〔複製〕:報告全文放進剪貼簿(沒有剪貼簿的環境什麼都不做)。"""
        cb = QApplication.clipboard()
        if self.md and cb is not None:
            cb.setText(self.md)

    # ---------------- 頁面契約 ----------------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.md = ""
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.text.setPlainText(text)
        self.btn_copy.setEnabled(False)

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
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        return [t for t in (self.lbl_hint.text(), self.text.toPlainText()) if t]


__all__ = ["HINT", "MSG_NO_LOG", "ReportPage"]
