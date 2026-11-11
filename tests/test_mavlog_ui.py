r"""「從飛控下載 log」視窗(ui/mavlog.py)與主視窗整合測試:對手是模擬飛控(sim://),離線、不需人工點擊。

  python tests\test_mavlog_ui.py [截圖輸出資料夾]

連接埠清單 / 解析;連線 → 清單(空 log 不列、預選最新)→ 下載 → 逐位元組一致;再下載 = 略過;
多選下載途中取消 → 連線仍在、可再下載;解鎖中 → 提示上鎖、上鎖後重新讀取清單;
COM 口開不了 → 錯誤訊息;中斷連線釋放連線;主視窗「檔案」選單開視窗、下載完自動載入、關主視窗一併關閉。
"""
from __future__ import annotations

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir(r"C:\Windows\Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QEventLoop, QSettings, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from core import mavlog, sim_mavlog  # noqa: E402
from ui import mavlog as ui_mavlog  # noqa: E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

_APP = None
_TMP = tempfile.mkdtemp(prefix="mavlog_ui_")
_INI = os.path.join(_TMP, "settings.ini")
ui_mavlog._default_settings = lambda: QSettings(_INI, QSettings.Format.IniFormat)


def _pump(ms: int = 50):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def _wait_until(pred, timeout_ms: int = 30000) -> bool:
    waited = 0
    while waited < timeout_ms:
        if pred():
            return True
        _pump(50)
        waited += 50
    return pred()


def _status_col(dlg, row: int) -> str:
    it = dlg.table.item(row, 3)
    return it.text() if it is not None else ""


def _connect(dlg, url: str = mavlog.SIM_URL):
    dlg._set_port(url)
    assert dlg.port_url() == url, dlg.port_url()
    dlg.btn_connect.click()
    assert dlg.busy
    assert not dlg.btn_connect.isEnabled() and dlg.btn_cancel.isEnabled()   # 連線中不能再按一次
    assert _wait_until(lambda: not dlg.busy), "連線逾時"


def test_dialog(shots: str | None = None):
    dlg = ui_mavlog.MavLogDialog()
    dlg.resize(820, 600)
    dlg.show()
    _pump()
    # 連接埠:系統 COM 口 + tcp + sim://;輸入「COM5 — 說明」只取 COM5
    urls = [dlg.cmb_port.itemData(i) for i in range(dlg.cmb_port.count())]
    assert mavlog.SIM_URL in urls and "tcp:127.0.0.1:5760" in urls
    dlg.cmb_port.setEditText("COM5 — ArduPilot 飛控")
    assert dlg.port_url() == "COM5"
    assert not dlg.btn_download.isEnabled() and not dlg.btn_list.isEnabled()

    # 開不了的 COM 口
    _connect(dlg, "COM99")
    assert not dlg.connected and "找不到" in dlg.lbl_status.text(), dlg.lbl_status.text()
    assert dlg.btn_connect.isEnabled() and dlg.cmb_port.isEnabled()

    # 連線 → 清單
    _connect(dlg)
    assert dlg.connected, dlg.lbl_status.text()
    assert "已上鎖" in dlg.lbl_status.text() and theme.S_GOOD in dlg.lbl_status.text()
    assert dlg.table.rowCount() == 3                     # 4 份中 1 份是空的
    assert "另有 1 份" in dlg._note
    assert "最新" in dlg.table.item(2, 0).text()
    sel = dlg.selected_entries()
    assert [e.id for e in sel] == [4]                    # 預選最新一份
    assert dlg.btn_download.isEnabled() and not dlg.cmb_port.isEnabled()
    assert dlg.btn_connect.text() == "中斷連線"

    out = os.path.join(_TMP, "logs")
    dlg.ed_dir.setText(out)
    dlg.chk_open.setChecked(False)
    opened = []
    dlg.openRequested.connect(opened.append)
    dlg.btn_download.click()
    assert dlg.busy and dlg.progress.isVisible() and dlg.btn_cancel.isEnabled()
    assert _wait_until(lambda: not dlg.busy), "下載逾時"
    assert _status_col(dlg, 2).startswith("✓"), _status_col(dlg, 2)
    assert "完成:下載 1 份" in dlg.lbl_prog.text(), dlg.lbl_prog.text()
    files = sorted(f for f in os.listdir(out) if f.endswith(".bin"))
    assert len(files) == 1 and files[0].startswith("log004_")
    with open(os.path.join(out, files[0]), "rb") as fh:
        assert fh.read() == sim_mavlog._demo_logs()[3].data
    assert opened == []                                   # 沒勾「下載完開啟」
    if shots:
        dlg.grab().save(os.path.join(shots, "mavlog_dialog.png"))

    # 再下載一次 = 略過
    dlg.btn_download.click()
    assert _wait_until(lambda: not dlg.busy)
    assert "略過" in _status_col(dlg, 2), _status_col(dlg, 2)

    # 多選下載途中取消 → 連線仍在,可再下載
    dlg.btn_all.click()
    assert len(dlg.selected_entries()) == 3 and "選了 3 份" in dlg.lbl_sel.text()
    dlg.chk_skip.setChecked(False)
    dlg.btn_download.click()
    assert _wait_until(lambda: "下載中" in _status_col(dlg, 0), 10000)
    dlg.btn_cancel.click()
    assert _wait_until(lambda: not dlg.busy, 10000)
    assert "已取消" in dlg.lbl_prog.text() and dlg.connected
    assert any("已取消" in _status_col(dlg, r) for r in range(3))
    dlg.table.clearSelection()
    dlg.table.selectRow(0)
    dlg.btn_download.click()
    assert _wait_until(lambda: not dlg.busy)
    assert _status_col(dlg, 0).startswith("✓"), _status_col(dlg, 0)

    # 設定記住了
    s = QSettings(_INI, QSettings.Format.IniFormat)
    assert s.value("mavlog/port") == mavlog.SIM_URL and s.value("mavlog/dir") == out

    # 中斷連線
    dlg.btn_connect.click()
    assert not dlg.connected and dlg.table.rowCount() == 0 and "已中斷" in dlg.lbl_status.text()
    assert dlg.cmb_port.isEnabled() and not dlg.btn_download.isEnabled()
    dlg.close()


def test_armed_then_disarm():
    fake = sim_mavlog.FakeArduPilot([sim_mavlog.SimLog(b"\xa3\x95\x80" + bytes(5000), mtime=1_731_300_000)],
                                    armed=True)
    orig = mavlog.open_link
    mavlog.open_link = lambda url, baud=mavlog.DEFAULT_BAUD: fake if url == "sim://armed" else orig(url, baud)
    try:
        dlg = ui_mavlog.MavLogDialog()
        dlg.show()
        _connect(dlg, "sim://armed")
        assert dlg.connected and "解鎖中" in dlg.lbl_status.text() and "重新讀取清單" in dlg.lbl_status.text()
        assert dlg.table.rowCount() == 0 and dlg.btn_list.isEnabled()
        dlg.btn_list.click()                               # 還沒上鎖:報錯但連線還在
        assert _wait_until(lambda: not dlg.busy)
        assert "上鎖" in dlg.lbl_status.text() and theme.S_CRIT in dlg.lbl_status.text() and dlg.connected
        fake.armed = False
        dlg.btn_list.click()
        assert _wait_until(lambda: not dlg.busy)
        assert dlg.table.rowCount() == 1, dlg.lbl_status.text()
        assert fake.stats["list_requests"] == 1            # 心跳顯示解鎖時不送請求,上鎖後才送
        dlg.close()
        assert fake.closed                                 # 關視窗 = 釋放連線
    finally:
        mavlog.open_link = orig


def test_main_window(shots: str | None = None):
    win = MainWindow()
    win.resize(1400, 900)
    win.show()
    _pump()
    act = next(a for a in win.menuBar().actions()[0].menu().actions() if a.text().startswith("從飛控下載 log"))
    assert act.shortcut().toString() == "Ctrl+L"
    act.trigger()
    dlg = win._mavlog_dlg
    assert dlg is not None and dlg.isVisible()
    win.on_mavlog()
    assert win._mavlog_dlg is dlg                          # 只開一個
    out = os.path.join(_TMP, "logs_main")
    dlg.ed_dir.setText(out)
    dlg.chk_open.setChecked(True)
    dlg.chk_skip.setChecked(True)
    _connect(dlg)
    assert dlg.connected
    dlg.btn_download.click()
    assert _wait_until(lambda: not dlg.busy)
    path = next(os.path.join(out, f) for f in os.listdir(out) if f.endswith(".bin"))
    # 下載完自動在主視窗載入
    assert _wait_until(lambda: win.logdata is not None and os.path.normcase(win.logdata.path or "")
                       == os.path.normcase(path), 60000), "主視窗沒有載入下載的 log"
    assert win.logdata.duration > 10
    if shots:
        win.grab().save(os.path.join(shots, "mavlog_main.png"))
    win.close()
    _pump()
    assert not dlg.connected and not dlg.isVisible()     # 關主視窗一併中斷連線


def main() -> int:
    global _APP
    _APP = QApplication.instance() or QApplication(sys.argv[:1])
    _APP.setStyleSheet(theme.QSS)
    shots = sys.argv[1] if len(sys.argv) > 1 else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    ok = 0
    tests = [("test_dialog", lambda: test_dialog(shots)), ("test_armed_then_disarm", test_armed_then_disarm),
             ("test_main_window", lambda: test_main_window(shots))]
    for name, fn in tests:
        try:
            fn()
            ok += 1
            print(f"  [OK]   {name}")
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"  [FAIL] {name}: {type(e).__name__}: {e}")
    print(f"{ok}/{len(tests)} 通過" if ok < len(tests) else f"全部通過({ok}/{len(tests)})")
    return 0 if ok == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
