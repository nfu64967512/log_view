"""「從飛控下載 log」視窗:MAVLink 經 COM 口(USB 直連 / 數傳),也可 tcp:(SITL)或 sim://(模擬飛控)。

連線 → 等飛控心跳 → 列出飛控上的 log(上鎖時才給)→ 選一份或多份下載到資料夾;
下載完可直接在主視窗開啟。所有 MAVLink 動作都在背景執行緒,介面不會卡住;
關閉視窗就中斷連線,把 COM 口還給 Mission Planner / QGC。
"""
from __future__ import annotations

import os
import threading
import traceback

from PyQt6.QtCore import QObject, QSettings, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout,
                             QHeaderView, QLabel, QLineEdit, QProgressBar, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)

from core import mavlog
from core.mavlog import DownloadResult, LogEntry, MavLogCancelled, MavLogClient, MavLogError, human_size

from . import theme

SETTINGS = ("aesil_log_viewer", "aesil_log_viewer")
EXTRA_URLS = (("tcp:127.0.0.1:5760", "tcp:127.0.0.1:5760 — SITL"),
              (mavlog.SIM_URL, "sim:// — 模擬飛控(試用介面)"))
_COLS = ("編號", "時間", "大小", "狀態")


def _default_settings() -> QSettings:
    """記住連接埠 / 鮑率 / 資料夾(測試會換成暫存的 .ini)。"""
    return QSettings(*SETTINGS)


class _Sig(QObject):
    connected = pyqtSignal(int, object, object, object)  # (世代, MavLogClient, Vehicle, list[LogEntry] | None)
    listed = pyqtSignal(int, object)                    # (世代, list[LogEntry])
    progress = pyqtSignal(int, int, int, int, float)    # (世代, 第幾份, 已收, 總, bytes/s)
    file_done = pyqtSignal(int, int, object)            # (世代, 第幾份, DownloadResult)
    finished = pyqtSignal(int, str)                     # (世代, 摘要)
    failed = pyqtSignal(int, str)                       # (世代, 錯誤)
    text = pyqtSignal(str)                              # 飛控 STATUSTEXT


def _fmt_eta(sec: float) -> str:
    sec = max(0, int(round(sec)))
    if sec >= 3600:
        return f"{sec // 3600} 小時 {sec % 3600 // 60} 分"
    if sec >= 60:
        return f"{sec // 60} 分 {sec % 60:02d} 秒"
    return f"{sec} 秒"


class MavLogDialog(QDialog):
    """非強制回應的視窗;``openRequested(path)`` 由主視窗接去載入。"""

    openRequested = pyqtSignal(str)

    def __init__(self, parent=None, *, settings: QSettings | None = None):
        super().__init__(parent)
        self.setWindowTitle("從飛控下載 log(MAVLink)")
        self.setObjectName("MavLogDialog")
        self.setMinimumSize(720, 560)
        self._settings = settings if settings is not None else _default_settings()
        self._client: MavLogClient | None = None
        self._entries: list[LogEntry] = []
        self._gen = 0
        self._busy = False
        self._cancel: threading.Event | None = None
        self._thread: threading.Thread | None = None
        self._job: dict = {}
        self._job_entries: list[LogEntry] = []
        self._results: list[DownloadResult] = []
        self._note = ""
        self._sig = _Sig(self)
        self._sig.connected.connect(self._on_connected)
        self._sig.listed.connect(self._on_listed)
        self._sig.progress.connect(self._on_progress)
        self._sig.file_done.connect(self._on_file_done)
        self._sig.finished.connect(self._on_finished)
        self._sig.failed.connect(self._on_failed)
        self._sig.text.connect(self._on_text)
        self._build()
        self.refresh_ports()
        self._restore()
        self._update_buttons()

    # ---------------- 介面 ----------------

    def _build(self) -> None:
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(8)

        row = QHBoxLayout()
        row.addWidget(QLabel("連接埠"))
        self.cmb_port = QComboBox()
        self.cmb_port.setEditable(True)
        self.cmb_port.setMinimumWidth(300)
        self.cmb_port.setToolTip(mavlog.URL_HELP)
        row.addWidget(self.cmb_port, 1)
        self.btn_ports = QPushButton("重新整理")
        self.btn_ports.setToolTip("重新列出 COM 口(剛插上 USB 時按一下)")
        self.btn_ports.clicked.connect(self.refresh_ports)
        row.addWidget(self.btn_ports)
        row.addWidget(QLabel("鮑率"))
        self.cmb_baud = QComboBox()
        self.cmb_baud.setEditable(True)
        for b in mavlog.BAUD_CHOICES:
            self.cmb_baud.addItem(str(b))
        self.cmb_baud.setToolTip("USB 直連時不影響;數傳(SiK 等)通常 57600;TELEM 口看 SERIALx_BAUD")
        row.addWidget(self.cmb_baud)
        self.btn_connect = QPushButton("連線")
        self.btn_connect.setObjectName("Primary")
        self.btn_connect.clicked.connect(self._on_connect_clicked)
        row.addWidget(self.btn_connect)
        v.addLayout(row)

        hint = QLabel("飛機要上鎖(disarm)才能下載;先關掉 Mission Planner / QGC 對同一個 COM 口的連線。"
                      "USB 直連最快(數百 KB/s),57600 數傳約 5 KB/s。")
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        v.addWidget(hint)

        self.lbl_status = QLabel("尚未連線")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setTextFormat(Qt.TextFormat.RichText)
        v.addWidget(self.lbl_status)
        self.lbl_fc = QLabel("")
        self.lbl_fc.setObjectName("Hint")
        self.lbl_fc.setWordWrap(True)
        self.lbl_fc.setVisible(False)
        v.addWidget(self.lbl_fc)

        self.table = QTableWidget(0, len(_COLS))
        self.table.setHorizontalHeaderLabels(_COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection)
        self.table.doubleClicked.connect(lambda _i: self._on_download())
        v.addWidget(self.table, 1)

        row = QHBoxLayout()
        self.btn_all = QPushButton("全選")
        self.btn_all.clicked.connect(self.table.selectAll)
        row.addWidget(self.btn_all)
        self.btn_latest = QPushButton("選最新一份")
        self.btn_latest.clicked.connect(self.select_latest)
        row.addWidget(self.btn_latest)
        self.btn_list = QPushButton("重新讀取清單")
        self.btn_list.setToolTip("剛上鎖、或剛飛完一趟時按一下")
        self.btn_list.clicked.connect(self._on_list_clicked)
        row.addWidget(self.btn_list)
        self.lbl_sel = QLabel("")
        self.lbl_sel.setObjectName("Hint")
        row.addWidget(self.lbl_sel, 1)
        v.addLayout(row)

        row = QHBoxLayout()
        row.addWidget(QLabel("存到"))
        self.ed_dir = QLineEdit()
        row.addWidget(self.ed_dir, 1)
        b = QPushButton("選擇…")
        b.clicked.connect(self._choose_dir)
        row.addWidget(b)
        b = QPushButton("開啟資料夾")
        b.clicked.connect(self._open_dir)
        row.addWidget(b)
        v.addLayout(row)

        row = QHBoxLayout()
        self.chk_open = QCheckBox("下載完在主視窗開啟(選多份時開最後一份)")
        self.chk_open.setChecked(True)
        row.addWidget(self.chk_open)
        self.chk_skip = QCheckBox("已有同名、同大小的檔案就略過")
        self.chk_skip.setChecked(True)
        row.addWidget(self.chk_skip)
        row.addStretch(1)
        v.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.setVisible(False)
        v.addWidget(self.progress)
        self.lbl_prog = QLabel("")
        self.lbl_prog.setObjectName("Hint")
        v.addWidget(self.lbl_prog)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_download = QPushButton("下載選取的 log")
        self.btn_download.setObjectName("Primary")
        self.btn_download.clicked.connect(self._on_download)
        row.addWidget(self.btn_download)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.cancel)
        row.addWidget(self.btn_cancel)
        b = QPushButton("關閉")
        b.clicked.connect(self.close)
        row.addWidget(b)
        v.addLayout(row)

    def _restore(self) -> None:
        s = self._settings
        port = s.value("mavlog/port", "", type=str)
        if port:
            self._set_port(port)
        self.cmb_baud.setCurrentText(s.value("mavlog/baud", str(mavlog.DEFAULT_BAUD), type=str))
        self.ed_dir.setText(s.value("mavlog/dir", mavlog.default_download_dir(), type=str))
        self.chk_open.setChecked(s.value("mavlog/open_after", True, type=bool))
        self.chk_skip.setChecked(s.value("mavlog/skip_existing", True, type=bool))

    def _save(self) -> None:
        s = self._settings
        s.setValue("mavlog/port", self.port_url())
        s.setValue("mavlog/baud", self.cmb_baud.currentText().strip())
        s.setValue("mavlog/dir", self.ed_dir.text().strip())
        s.setValue("mavlog/open_after", self.chk_open.isChecked())
        s.setValue("mavlog/skip_existing", self.chk_skip.isChecked())

    # ---------------- 連接埠 ----------------

    def refresh_ports(self) -> None:
        keep = self.port_url() if self.cmb_port.count() or self.cmb_port.currentText() else ""
        self.cmb_port.blockSignals(True)
        self.cmb_port.clear()
        for p in mavlog.list_ports():
            self.cmb_port.addItem(p.label(), p.device)
        for url, label in EXTRA_URLS:
            self.cmb_port.addItem(label, url)
        self.cmb_port.blockSignals(False)
        if keep:
            self._set_port(keep)
        else:
            self.cmb_port.setCurrentIndex(0)

    def _set_port(self, url: str) -> None:
        for i in range(self.cmb_port.count()):
            if self.cmb_port.itemData(i) == url:
                self.cmb_port.setCurrentIndex(i)
                return
        self.cmb_port.setEditText(url)

    def port_url(self) -> str:
        text = self.cmb_port.currentText().strip()
        i = self.cmb_port.currentIndex()
        if i >= 0 and self.cmb_port.itemText(i) == text:
            return str(self.cmb_port.itemData(i))
        return text.split(" — ", 1)[0].strip()

    def _baud(self) -> int:
        try:
            return int(self.cmb_baud.currentText().strip())
        except ValueError:
            return mavlog.DEFAULT_BAUD

    # ---------------- 狀態 ----------------

    @property
    def connected(self) -> bool:
        return self._client is not None

    @property
    def busy(self) -> bool:
        return self._busy

    def _status(self, text: str, color: str | None = None) -> None:
        if color:
            text = f"<span style='color:{color}'>{text}</span>"
        self.lbl_status.setText(text)

    def _update_buttons(self) -> None:
        busy, conn = self._busy, self.connected
        self.btn_connect.setText("中斷連線" if conn else ("連線中…" if busy else "連線"))
        self.btn_connect.setEnabled(conn or not busy)       # 連線中只能按「取消」,不能再開一次同一個口
        self.cmb_port.setEnabled(not conn and not busy)
        self.cmb_baud.setEnabled(not conn and not busy)
        self.btn_ports.setEnabled(not conn and not busy)
        has_rows = self.table.rowCount() > 0
        self.btn_list.setEnabled(conn and not busy)
        self.btn_all.setEnabled(has_rows and not busy)
        self.btn_latest.setEnabled(has_rows and not busy)
        self.btn_download.setEnabled(conn and not busy and bool(self.selected_entries()))
        self.btn_cancel.setEnabled(busy)

    def _start(self, kind: str, fn) -> None:
        self._gen += 1
        gen = self._gen
        self._cancel = threading.Event()
        self._busy = True
        self._job = {"kind": kind}
        cancel = self._cancel
        sig = self._sig

        def run():
            try:
                fn(gen, cancel)
            except MavLogCancelled:
                sig.failed.emit(gen, "已取消")
            except MavLogError as e:
                sig.failed.emit(gen, str(e))
            except Exception as e:  # noqa: BLE001
                sig.failed.emit(gen, f"{type(e).__name__}: {e}\n\n{traceback.format_exc()}")

        self._thread = threading.Thread(target=run, name=f"mavlog-{kind}", daemon=True)
        self._update_buttons()
        self._thread.start()

    def cancel(self) -> None:
        if self._cancel is not None:
            self._cancel.set()

    # ---------------- 連線 / 清單 ----------------

    def _on_connect_clicked(self) -> None:
        if self.connected:
            self.disconnect_link()
            return
        url, baud = self.port_url(), self._baud()
        if not url:
            self._status("請選擇連接埠", theme.S_WARN)
            return
        self._save()
        self._status(f"連線中:{url} …")
        self.lbl_fc.setVisible(False)
        sig = self._sig

        def job(gen, cancel):
            client = MavLogClient.open(url, baud, on_text=sig.text.emit)
            try:
                v = client.wait_vehicle(cancel=cancel)
                entries = None if v.armed else client.list_logs(cancel=cancel)
            except BaseException:
                client.close()
                raise
            sig.connected.emit(gen, client, v, entries)

        self._start("connect", job)

    def _on_connected(self, gen: int, client, vehicle, entries) -> None:
        if gen != self._gen:
            client.close()                  # 連線途中按了中斷 / 關掉視窗
            return
        self._client = client
        self._busy = False
        if entries is None:
            self._status(f"已連線 {client.name}:{vehicle.describe()}<br>上鎖後按「重新讀取清單」", theme.S_WARN)
            self._set_entries([])
        else:
            self._status(f"已連線 {client.name}:{vehicle.describe()}", theme.S_GOOD)
            self._set_entries(entries)
        self._update_buttons()

    def _on_list_clicked(self) -> None:
        client = self._client
        if client is None:
            return
        self._status("讀取 log 清單中…")
        sig = self._sig

        def job(gen, cancel):
            entries = client.list_logs(cancel=cancel)
            sig.listed.emit(gen, entries)

        self._start("list", job)

    def _on_listed(self, gen: int, entries) -> None:
        if gen != self._gen:
            return
        self._busy = False
        v = self._client.vehicle if self._client is not None else None
        self._status(f"已連線 {self._client.name}:{v.describe()}" if v else "已連線", theme.S_GOOD)
        self._set_entries(entries)
        self._update_buttons()

    def _set_entries(self, entries: list[LogEntry]) -> None:
        self._entries = list(entries)
        shown = [e for e in self._entries if e.size > 0]
        self.table.setRowCount(len(shown))
        for r, e in enumerate(shown):
            latest = e is shown[-1]
            cells = (str(e.id) + ("(最新)" if latest else ""), e.when_text(), e.size_text(), "")
            for c, text in enumerate(cells):
                it = QTableWidgetItem(text)
                if c == 0:
                    it.setData(Qt.ItemDataRole.UserRole, e)
                if c in (0, 2):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, it)
        empty = len(self._entries) - len(shown)
        if not self._entries:
            note = "飛控上沒有 log" if self.connected or self._busy else ""
        else:
            note = f"共 {len(shown)} 份" + (f"(另有 {empty} 份 0 bytes 的空 log 未列出)" if empty else "")
        self.lbl_sel.setText(note)
        self._note = note
        if shown:
            self.select_latest()
        self._update_buttons()

    def select_latest(self) -> None:
        n = self.table.rowCount()
        if n:
            self.table.clearSelection()
            self.table.selectRow(n - 1)
            self.table.scrollToBottom()

    def selected_entries(self) -> list[LogEntry]:
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        out = []
        for r in rows:
            it = self.table.item(r, 0)
            if it is not None:
                out.append(it.data(Qt.ItemDataRole.UserRole))
        return out

    def _row_of(self, entry: LogEntry) -> int:
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it is not None and it.data(Qt.ItemDataRole.UserRole).id == entry.id:
                return r
        return -1

    def _set_row_status(self, entry: LogEntry, text: str, color: str | None = None) -> None:
        r = self._row_of(entry)
        if r < 0:
            return
        it = self.table.item(r, 3)
        if it is None:
            it = QTableWidgetItem("")
            self.table.setItem(r, 3, it)
        it.setText(text)
        it.setToolTip(text)
        if color:
            it.setForeground(QColor(color))

    def _on_selection(self) -> None:
        sel = self.selected_entries()
        if sel:
            total = sum(e.size for e in sel)
            self.lbl_sel.setText(f"選了 {len(sel)} 份,共 {human_size(total)}")
        else:
            self.lbl_sel.setText(self._note)
        self._update_buttons()

    # ---------------- 下載 ----------------

    def _on_download(self) -> None:
        client = self._client
        sel = self.selected_entries()
        if client is None or not sel or self._busy:
            return
        out_dir = self.ed_dir.text().strip() or mavlog.default_download_dir()
        self.ed_dir.setText(out_dir)
        self._save()
        skip = self.chk_skip.isChecked()
        total = sum(e.size for e in sel)
        sig = self._sig

        def job(gen, cancel):
            done_before = 0
            for i, e in enumerate(sel):
                def prog(done, tot, rate, _i=i, _b=done_before):
                    sig.progress.emit(gen, _i, _b + done, total, rate)
                res = client.download_to_dir(e, out_dir, skip_existing=skip, progress=prog, cancel=cancel)
                done_before += e.size
                sig.file_done.emit(gen, i, res)
            client.end_transfer()
            sig.finished.emit(gen, out_dir)

        for e in sel:
            self._set_row_status(e, "等待中")
        self._job_entries = sel
        self._results = []
        self.progress.setValue(0)
        self.progress.setVisible(True)
        self.lbl_prog.setText(f"下載 {len(sel)} 份,共 {human_size(total)} …")
        self._status(f"下載中 → {out_dir}")
        self._start("download", job)

    def _on_progress(self, gen: int, i: int, done: int, total: int, rate: float) -> None:
        if gen != self._gen:
            return
        sel = self._job_entries
        if total > 0:
            self.progress.setValue(int(1000 * min(1.0, done / total)))
        if 0 <= i < len(sel):
            e = sel[i]
            before = sum(x.size for x in sel[:i])
            frac = (done - before) / e.size if e.size else 1.0
            self._set_row_status(e, f"下載中 {100 * min(1.0, frac):.0f} %")
        eta = (total - done) / rate if rate > 0 else None
        text = f"第 {i + 1}/{len(sel)} 份 · {human_size(done)} / {human_size(total)}"
        if rate > 0:
            text += f" · {human_size(rate)}/s"
        if eta is not None and done < total:
            text += f" · 剩約 {_fmt_eta(eta)}"
        self.lbl_prog.setText(text)

    def _on_file_done(self, gen: int, i: int, res: DownloadResult) -> None:
        if gen != self._gen:
            return
        self._results.append(res)
        if res.skipped:
            self._set_row_status(res.entry, "已存在,略過", theme.MUTED)
        elif res.truncated or not res.dataflash:
            self._set_row_status(res.entry, "⚠ " + res.summary(), theme.S_WARN)
        else:
            self._set_row_status(res.entry, "✓ " + res.summary(), theme.S_GOOD)

    def _on_finished(self, gen: int, out_dir: str) -> None:
        if gen != self._gen:
            return
        self._busy = False
        self.progress.setValue(1000)
        res = self._results
        got = [r for r in res if not r.skipped]
        secs = sum(r.seconds for r in got)
        size = sum(r.size for r in got)
        text = f"完成:下載 {len(got)} 份({human_size(size)}"
        text += f",{secs:.0f} s)" if got else ")"
        if len(res) > len(got):
            text += f",略過 {len(res) - len(got)} 份已存在的"
        self.lbl_prog.setText(text)
        v = self._client.vehicle if self._client is not None else None
        self._status((f"已連線 {self._client.name}:{v.describe()}" if v else "已連線")
                     + f"<br>已存到 {out_dir}", theme.S_GOOD)
        self._update_buttons()
        if self.chk_open.isChecked() and res:
            last = res[-1]
            if last.dataflash:
                self.openRequested.emit(last.path)

    def _on_failed(self, gen: int, msg: str) -> None:
        if gen != self._gen:
            return
        kind = self._job.get("kind")
        self._busy = False
        if kind == "download":
            done = {r.entry.id for r in self._results}
            for e in self._job_entries:
                if e.id not in done:
                    self._set_row_status(e, "已取消" if msg == "已取消" else "✗ 未完成", theme.S_CRIT)
            self.lbl_prog.setText(("已取消" if msg == "已取消" else "下載失敗")
                                  + (f"(已完成 {len(done)} 份)" if done else ""))
        if kind == "connect":
            self._client = None
        self._status(msg.split("\n\n")[0], theme.S_CRIT if msg != "已取消" else theme.S_WARN)
        self._update_buttons()

    def _on_text(self, text: str) -> None:
        self.lbl_fc.setText(f"飛控訊息:{text}")
        self.lbl_fc.setVisible(True)

    # ---------------- 資料夾 ----------------

    def _choose_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "下載到哪個資料夾", self.ed_dir.text().strip())
        if d:
            self.ed_dir.setText(d)
            self._save()

    def _open_dir(self) -> None:
        d = self.ed_dir.text().strip()
        if d:
            os.makedirs(d, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # ---------------- 關閉 ----------------

    def disconnect_link(self) -> None:
        """中斷連線(背景工作會先被取消);COM 口立即釋放。"""
        self.cancel()
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=2.0)
        self._gen += 1                      # 之後才到的訊號一律作廢
        self._busy = False
        client, self._client = self._client, None
        if client is not None:
            client.close()
        self._set_entries([])
        self.lbl_sel.setText("")
        self.progress.setVisible(False)
        self.lbl_prog.setText("")
        self.lbl_fc.setVisible(False)
        self._status("已中斷連線")
        self._update_buttons()

    def closeEvent(self, ev) -> None:  # noqa: N802
        self._save()
        if self.connected or self._busy:
            self.disconnect_link()
        super().closeEvent(ev)

