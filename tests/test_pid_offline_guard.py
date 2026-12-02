"""證明 PID 顧問工具是**離線唯讀**的（docs/pid_advisor.md §2.1）：

1. 原始碼（``pid_advisor/**/*.py``）裡不匯入也不使用連線／外部行程／網路的入口：用 ``ast`` 掃描 ``import``、``from … import``、名稱與屬性（``mavutil``、``serial``、``socket``、
   ``subprocess``、``os.system``、``urllib``、``ctypes``、``multiprocessing``…），不會被註解或字串裡的說明文字誤判，也不會漏掉 ``import os, socket`` 這種寫法。
2. 把 ``tests/pid_guard.py`` 的攔截（``mavutil`` 連線、``serial.Serial``、``subprocess``、``os.system``、``socket.connect`` 等）打開，跑完**全部 7 個子指令**，
   被攔截入口的呼叫次數必須是 0；另外**證明攔截本身有效**（直接呼叫會被記錄並擲例外）——不假設「沒呼叫到就是安全」。**執行期攔截才是真正的守門**，原始碼掃描是輔助。
3. 原始 Log 在分析前後 sha256 不變，且輸出不會寫到原始檔旁邊（含 ``params --against`` 的第二個輸入檔）。
4. 每個 ``tests/test_pid_*.py`` 都真的匯入了攔截 fixture（用 ``ast`` 檢查，註解或字串裡的那一行不算）。

（來源專案 vtol-hil-studio 的同名測試靠該專案的 tests/conftest.py 全域攔截；本專案沒有 conftest，攔截放在 ``tests/pid_guard.py``，
由每個 ``test_pid_*.py`` 匯入 autouse fixture。）

整合計畫 Stage 1(離線守衛先行)在原本 8 項之外加上:

5. **import 閉包掃描**(``tests/pid_scope.py``):從 PID 路徑的進入點展開專案內的 import 閉包(含函式內的延遲匯入),禁用入口只准出現在登記過的
   『函式限定處所』(``core/dflog.py`` 的 ``mode_mapping``、``LogIndex.mode_labels``、``LogIndex.open``),新增一處或登記過期都失敗;另有全倉掃描
   (``core/``、``ui/``、``cli.py``、``main.py``、``pid_advisor/``)與『掃描器會抓到新增違規』的自我測試。
6. **執行期補洞**:攔截清單補上 ``mavchildexec`` / ``mavwebsocket*``、``socket.bind/sendto/listen``、``os.spawn*/exec*``、``subprocess.getoutput``;
   module 範圍版本的攔截(補上 module 範圍的 fixture 比 function 層級 guard 早執行的洞)與『每個 test_pid_*.py 都匯入 module 範圍 guard 與 audit fixture』的強制檢查。

第二輪審查(安全)補上的洞:

7. **子行程逃逸**:``concurrent.futures.ProcessPoolExecutor``(multiprocessing 的 spawn)與直接呼叫 ``_winapi.CreateProcess`` 可以執行外部程式,
   而舊的三層(靜態禁用清單、名稱攔截、審計事件清單)都沒涵蓋——審計 hook 唯一會看到的事件 ``_winapi.CreateProcess`` 不在清單內;
   休眠(從未執行)的 ``os.execv / spawn* / fork``、``import _socket / nt / posix / pty / select / ssl`` 靜態掃描也看不到。
   現在三層都補上(靜態:模組與 ``os`` 屬性,含 ``import os as _o`` 的別名;名稱攔截:``_winapi.CreateProcess``、``BaseProcess.start``、``ProcessPoolExecutor``;
   審計:``_winapi.CreateProcess``、``multiprocessing.*``、``pty.spawn``),變異測試 ``tests/tools/mutate_guard.py`` 的 J~N 釘住它們。
8. **輸出目錄不可以放著原始 log**:``--out`` 目錄裡只要有任何檔頭是 DataFlash 的檔案(不看副檔名)就拒絕;``compare`` 以前完全沒有這道檢查。

第四批審查補上的洞:

9. **Qt 層級的入口**:PID 分頁的 GUI 檔案(``ui/pid/**``、``ui/jobs.py``、``ui/tuning.py``)不准匯入 ``PyQt6.QtNetwork`` / ``QtSerialPort`` / ``QtWebEngine*`` 等模組,
   也不准使用 ``QProcess`` / ``QDesktopServices`` / ``QNetworkAccessManager`` / ``QTcpSocket`` 等類別——它們不經過上面任何一個名稱(實測在 ``ui/pid/pages/yaw.py`` 匯入 ``QtNetwork`` 與 ``QProcess``,
   全倉與閉包掃描都不會報)。``tests/pid_scope.py`` 的 ``qt_violations`` / ``qt_sites`` 掃它們，另有『掃描器會抓到』的自我測試與變異測試 Z。

範圍:Python 層級。**不涵蓋** Qt WebEngine / Chromium(3D 地圖載入 CesiumJS 需要網路,原生流量看不到 Python 的 audit 事件)。
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ast  # noqa: E402
import socket  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from pymavlink import mavutil  # noqa: E402

from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import sha256_file  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

PKG = Path(__file__).resolve().parents[1] / "pid_advisor"
# 禁用規則與『掃描原始碼找違規』搬到 tests/pid_scope.py(閉包掃描、全倉掃描、mutate_guard 共用同一份);這裡保留原名稱給下面原本的 8 項用
BANNED_MODULES, BANNED_NAMES, BANNED_OS_ATTRS = ps.BANNED_MODULES, ps.BANNED_NAMES, ps.BANNED_OS_ATTRS
_violations = ps.violations


def _imports_guard(src: str) -> bool:
    """模組層級有 ``from tests.pid_guard import block_hardware``（註解、字串、函式裡的不算）。"""
    return any(isinstance(n, ast.ImportFrom) and n.module == "tests.pid_guard" and n.level == 0 and any(a.name == "block_hardware" for a in n.names)
               for n in ast.parse(src).body)


def test_source_has_no_connection_entry_points():
    hits = []
    for p in sorted(PKG.rglob("*.py")):
        hits += [f"{p.name}:{h}" for h in _violations(p.read_text(encoding="utf-8"))]
    assert hits == []


def test_guard_scanner_would_catch_a_connection():
    for bad in ("from pymavlink import mavutil\nm = mavutil.mavlink_connection('COM3')\n", "import os\nos.system('x')\n", "from urllib.request import urlopen\n",
                "from os import system\n", "from socket import create_connection\n", "import os, socket\n", "import sys, serial\n", "import asyncio\n",
                "import subprocess as sp\n", "x = obj.mavlink_connection\n"):
        assert _violations(bad), bad
    for ok in ('"""不用 mavlink_connection"""\nx = 1  # mavlink_connection\n', "n_requests = 3\n", "import os\nos.path.join('a', 'b')\n",
               "from pymavlink import DFReader\n", "s = 'subprocess os.system socket'\n"):
        assert not _violations(ok), ok


def test_guard_scanner_catches_the_second_round_subprocess_and_network_escapes():
    """審查證明舊的禁用清單漏掉的寫法(都能開子行程或連線,卻不含 subprocess / socket / os.system 這些名稱)。"""
    for bad in ("from concurrent.futures import ProcessPoolExecutor\n", "import concurrent.futures as cf\ncf.ProcessPoolExecutor(1)\n", "x = pool.ProcessPoolExecutor\n",
                "import _winapi\n", "import _posixsubprocess\n", "import _socket\n", "import nt\n", "import posix\n", "import pty\n",
                "import select\n", "import selectors\n", "import ssl\n",
                "import os\nos.execv('x', [])\n", "import os\nos.spawnl(0, 'x', 'x')\n", "import os\nos.fork()\n", "import os\nos.forkpty()\n",
                "import os\nos.posix_spawn('x', [], {})\n", "import os as _o\n_o.execv('x', [])\n", "import os as _o\n_o.system('x')\n",
                "from os import execv\n", "from os import fork\n", "from os import spawnl as run\n"):
        assert _violations(bad), bad
        assert ps.sites(bad), bad                     # 函式限定的掃描(閉包 / 全倉)同樣抓得到
    for ok in ("import threading\nimport os\nos.replace('a', 'b')\nos.getpid()\nos.path.join('a')\n", "import os as _o\n_o.path.join('a')\n",
               "from concurrent_helpers import x\n", "import selectable\n", "executor = 1\n"):
        assert not _violations(ok), ok
        assert not ps.sites(ok), ok


def test_import_check_ignores_comments_and_strings():
    assert _imports_guard("from tests.pid_guard import block_hardware  # noqa\n")
    assert not _imports_guard("# from tests.pid_guard import block_hardware\n")
    assert not _imports_guard('"""from tests.pid_guard import block_hardware"""\n')
    assert not _imports_guard("def f():\n    from tests.pid_guard import block_hardware\n")
    assert not _imports_guard("import tests.pid_guard\n")


def test_every_pid_test_module_imports_the_hardware_guard():
    """aesil_log_viewer 沒有全域 conftest，守門靠每個 PID 測試檔自己匯入；漏了（或只剩註解）就判失敗。"""
    files = sorted(Path(__file__).parent.glob("test_pid_*.py"))
    assert len(files) >= 6
    missing = [p.name for p in files if not _imports_guard(p.read_text(encoding="utf-8"))]
    assert missing == []


def test_interception_itself_works(hardware_blocked):
    """攔截 fixture 真的會記錄並擋下每一種入口（否則下面「呼叫次數 0」什麼都證明不了）。"""
    attempts = [
        ("mavutil.mavlink_connection", lambda: mavutil.mavlink_connection("udp:127.0.0.1:14550")),
        ("socket.connect", lambda: socket.socket.connect(None, ("127.0.0.1", 9))),
        ("socket.create_connection", lambda: socket.create_connection(("127.0.0.1", 9))),
        ("subprocess.Popen", lambda: subprocess.Popen(["echo", "x"])),
        ("subprocess.run", lambda: subprocess.run(["echo", "x"])),
        ("os.system", lambda: os.system("echo x")),
    ]
    try:
        import serial
        attempts.append(("serial.Serial", lambda: serial.Serial("COM9")))
    except ImportError:
        pass
    for name, fn in attempts:
        with pytest.raises(RuntimeError):
            fn()
        assert hardware_blocked[-1] == name
    assert len(hardware_blocked) == len(attempts)
    hardware_blocked.clear()  # 故意呼叫的，不算違規


def test_full_pipeline_never_opens_a_connection(tmp_path, hardware_blocked):
    """全部 7 個子指令（inventory、params、segments、rate、yaw、balance、compare）跑一遍。"""
    raw = tmp_path / "raw"
    raw.mkdir()
    log = dfsynth.make_flight(raw / "f.BIN")
    ylog = dfsynth.make_yaw_flight(raw / "y.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),))
    prm = raw / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    prm2 = tmp_path / "other" / "b.param"
    prm2.parent.mkdir()
    prm2.write_text("Q_A_RAT_RLL_P,0.15\n", encoding="utf-8")
    before = {p: sha256_file(p) for p in (log, ylog, prm, prm2)}
    out = tmp_path / "derived"
    for cmd in (["inventory", str(raw)], ["params", str(prm), "--against", str(prm2)], ["segments", str(log)], ["rate", str(log)],
                ["balance", str(log)], ["yaw", str(ylog)]):
        assert main([*cmd, "--out", str(out / cmd[0])]) == 0
    assert main(["compare", str(out / "rate" / "rate.json"), str(out / "rate" / "rate.json"), "--out", str(out / "compare")]) == 0
    assert hardware_blocked == []
    assert {p: sha256_file(p) for p in before} == before
    assert sorted(x.name for x in raw.iterdir()) == ["a.param", "f.BIN", "y.BIN"]  # 原始資料目錄沒有多出任何檔
    assert sorted(x.name for x in prm2.parent.iterdir()) == ["b.param"]


def test_output_dir_guard_covers_every_input_and_does_not_create_directories(tmp_path, hardware_blocked):
    raw = tmp_path / "raw"
    other = tmp_path / "other"
    raw.mkdir()
    other.mkdir()
    (raw / "a.param").write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    (other / "b.param").write_text("Q_A_RAT_RLL_P,0.15\n", encoding="utf-8")
    for out in (raw, other):  # 第一個輸入與 --against 的第二個輸入所在目錄都要擋
        with pytest.raises(SystemExit):
            main(["params", str(raw / "a.param"), "--against", str(other / "b.param"), "--out", str(out)])
    assert sorted(x.name for x in raw.iterdir()) == ["a.param"] and sorted(x.name for x in other.iterdir()) == ["b.param"]
    # --out 是個已存在的檔案：分析開始前就要拒絕（不是跑完整個分析才失敗）
    afile = tmp_path / "afile"
    afile.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["params", str(raw / "a.param"), "--out", str(afile)])
    assert afile.read_text(encoding="utf-8") == "x"
    # 輸入有問題（檔案不存在）時，不應該先把輸出目錄建出來
    newdir = tmp_path / "never_created"
    with pytest.raises(FileNotFoundError):
        main(["segments", str(tmp_path / "nope.bin"), "--out", str(newdir)])
    assert not newdir.exists()


def test_unusable_output_paths_are_refused_before_any_analysis(tmp_path, hardware_blocked):
    """上層是檔案、或（Windows）路徑含不允許的字元：分析前就拒絕，而不是跑完整個分析才在寫檔時擲例外。"""
    (tmp_path / "a.param").write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    afile = tmp_path / "afile"
    afile.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["params", str(tmp_path / "a.param"), "--out", str(afile / "sub")])
    if os.name == "nt":
        with pytest.raises(SystemExit):
            main(["params", str(tmp_path / "a.param"), "--out", str(tmp_path / "a<b>c")])
    assert sorted(x.name for x in tmp_path.iterdir()) == ["a.param", "afile"]


def test_output_dir_guard_refuses_a_directory_that_holds_a_raw_log_whatever_the_inputs(tmp_path, hardware_blocked):
    """``--out`` 不可以是放著原始 DataFlash log 的目錄,**不論輸入檔在哪、不論副檔名**:以前 ``compare``(輸入是 JSON)完全沒有這道檢查,
    ``params`` 的輸入若在別處也可以把結果寫進別人放 .BIN 的目錄,結果檔就躺在原始 log 旁邊。"""
    raw = tmp_path / "raw"
    raw.mkdir()
    dfsynth.make_flight(raw / "x.BIN")
    stash = tmp_path / "stash"                                     # 副檔名被改掉的原始 log(.dat):還是 DataFlash 檔頭
    stash.mkdir()
    (stash / "backup.dat").write_bytes(b"\xa3\x95\x80" + bytes(100))
    derived = tmp_path / "derived"
    assert main(["rate", str(raw / "x.BIN"), "--out", str(derived / "rate")]) == 0
    rate_json = derived / "rate" / "rate.json"
    prm = tmp_path / "elsewhere.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    before = {d: sorted(x.name for x in d.iterdir()) for d in (raw, stash)}
    for out in (raw, stash):
        with pytest.raises(SystemExit, match="原始 DataFlash log"):
            main(["compare", str(rate_json), str(rate_json), "--out", str(out)])
        with pytest.raises(SystemExit, match="原始 DataFlash log"):
            main(["params", str(prm), "--out", str(out)])                # 輸入在別處,輸出目錄卻放著原始 log
        with pytest.raises(SystemExit, match="輸出目錄"):                       # 輸入就在這個目錄(舊的相等檢查)或目錄裡放著原始 log(新的),兩者都拒絕
            main(["segments", str(raw / "x.BIN"), "--out", str(out)])
    assert {d: sorted(x.name for x in d.iterdir()) for d in (raw, stash)} == before      # 一個檔案都沒多
    # 對照組:沒有原始 log 的目錄(含:輸入 JSON 所在的目錄、放著它的子目錄、空目錄、還不存在的目錄)照常可以寫;原始目錄底下的子目錄也可以(刻意的)
    ok = tmp_path / "ok"
    ok.mkdir()
    (ok / "notes.md").write_text("x", encoding="utf-8")
    (raw / "sub").mkdir()
    for out in (ok, derived / "rate", raw / "sub", tmp_path / "does_not_exist_yet"):
        assert main(["compare", str(rate_json), str(rate_json), "--out", str(out)]) == 0, out
        assert (out / "compare.json").is_file()
    assert sorted(x.name for x in raw.iterdir()) == ["sub", "x.BIN"]


# ================================================================ Stage 1:閉包掃描 / 全倉掃描 / 執行期補洞

#: Stage 6:``ui.pid.worker`` 的閉包裡的 ui 模組(``ui`` / ``ui.pid`` 是父套件;``ui.pid.session`` 是 worker 匯入的純資料模組)
GUI_CLOSURE_MODULES = {"ui", "ui.pid", "ui.pid.worker", "ui.pid.session"}
PID_MODULES_TODAY = {"pid_advisor", "pid_advisor.__main__", "pid_advisor.api", "pid_advisor.balance", "pid_advisor.compare", "pid_advisor.dflog", "pid_advisor.f32",
                     "pid_advisor.firmware", "pid_advisor.frames", "pid_advisor.inventory", "pid_advisor.metrics", "pid_advisor.paramfile", "pid_advisor.rate",
                     "pid_advisor.segments", "pid_advisor.windows", "pid_advisor.yawloop"}


def test_import_closure_scan_matches_the_registered_sites():
    """PID 路徑的 import 閉包(含函式內的延遲匯入)只准有登記過的『函式限定』禁用入口,登記過期也算失敗。
    目前閉包 = 16 個 pid_advisor 模組(Stage 4 起含 ``windows``、Stage 5 起含 ``api``、Stage 7 起含 ``frames``)+ ``core.dflog`` 的 3 個登記點;共用讀取器的新違規(例:在 core/dflog.py 加 ``mavserial``)只有這一層抓得到。"""
    closure = ps.import_closure(ps.PID_ENTRIES + ps.GUI_ENTRIES)
    assert set(ps.REQUIRED_ENTRIES) <= set(closure)
    assert PID_MODULES_TODAY <= set(closure), PID_MODULES_TODAY - set(closure)
    # Stage 6:GUI 背景工作 ui.pid.worker 是進入點,所以閉包裡有 ui 的這幾個模組(套件本身、worker、純資料的 session);其餘的 ui 模組(面板、頁面、圖)、cli、main、
    # core.crash 一律不可以在閉包裡,而且閉包裡的 ui 模組都不含 Qt / matplotlib(worker 在背景執行緒跑,不碰任何 GUI 物件)
    assert {m for m in closure if m.split(".")[0] == "ui"} == GUI_CLOSURE_MODULES, sorted(closure)
    assert not [m for m in closure if m.split(".")[0] in ("cli", "main") or m.startswith("core.crash")], sorted(closure)
    for m in GUI_CLOSURE_MODULES:
        src = closure[m].read_text(encoding="utf-8")
        tops = {n.split(".")[0] for node in ast.walk(ast.parse(src)) if isinstance(node, (ast.Import, ast.ImportFrom)) for n in
                ([a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""])}
        assert not (tops & {"PyQt6", "matplotlib"}), (m, tops & {"PyQt6", "matplotlib"})
    assert "ui.pid.worker" in closure and "ui.pid.worker" in ps.REQUIRED_ENTRIES and "ui.pid.worker" in ps.GUI_ENTRIES
    found = ps.scan_files(closure.values())
    unregistered, stale = ps.compare(found, ps.PID_SITES)
    assert unregistered == {}, unregistered
    assert stale == [], stale
    assert {k for k in found if k[0] == "core/dflog.py"} == set(ps.PID_SITES)         # 共用讀取器恰好 3 個登記點
    assert not [k for k in found if k[0].startswith("pid_advisor/")]                   # pid_advisor 本身一個都沒有
    # Stage 3:機型模型與中性型別在閉包內(它們是進入點,PID 轉接器也匯入它們),而且沒有任何登記處所——只用標準庫,沒有連線 / 行程 / 第三方讀取入口
    new_core = {"core.vehicle", "core.pid_types", "core.flightwin"}                 # Stage 4:core.flightwin(單一空中判斷核心)也是進入點
    assert new_core <= set(closure) and new_core <= set(ps.REQUIRED_ENTRIES)
    assert not [k for k in found if k[0] in ("core/vehicle.py", "core/pid_types.py", "core/flightwin.py")]
    assert "pid_advisor.windows" in closure and not [k for k in found if k[0] == "pid_advisor/windows.py"]
    assert "pid_advisor.frames" in closure and not [k for k in found if k[0] == "pid_advisor/frames.py"]       # Stage 7:馬達幾何分群(純函式),沒有登記處所
    # Stage 5:無頭 API 是進入點(命令列與 GUI 背景工作的共用入口),必須在閉包內、被列為必要進入點,而且沒有任何登記處所(寫檔只有 write_files,連線 / 行程入口一個都沒有)
    assert "pid_advisor.api" in closure and "pid_advisor.api" in ps.REQUIRED_ENTRIES and "pid_advisor.api" in ps.PID_ENTRIES
    assert not [k for k in found if k[0] == "pid_advisor/api.py"]


def test_repo_wide_scan_matches_the_registered_sites():
    """全倉(``core/``、``ui/``、``cli.py``、``main.py``、``pid_advisor/``)用同一份規則:除了登記的處所一個都沒有——『離線』是整個倉庫的性質
    (唯一的例外是登記過的「從飛控下載 log」,見下一個測試),以後 core 新增的程式碼不會悄悄溜過去。``_legacy_*``(含 mavutil)已搬出 core/logio.py,
    所以 ``core/logio.py`` 沒有命中。"""
    found = ps.repo_sites()
    unregistered, stale = ps.compare(found, ps.REPO_SITES)
    assert unregistered == {}, unregistered
    assert stale == [], stale
    assert not [k for k in found if k[0] == "core/logio.py"]
    assert len(ps.repo_files()) > 50


def test_crash_plugin_loader_importlib_is_unreachable_from_the_pid_path():
    """``core/crash/engine.py`` 的 importlib(偵測器外掛載入)只登記在全倉清單;證明它不在任何 PID 進入點的閉包內。"""
    closure = ps.import_closure(ps.PID_ENTRIES + ps.GUI_ENTRIES)
    assert not [m for m in closure if m.startswith("core.crash")]
    assert ("core/crash/engine.py", "") in ps.REPO_SITES and ("core/crash/engine.py", "") not in ps.PID_SITES


#: 「從飛控下載 log」的登記處所(全倉清單才有;它的用途就是開 COM 口 / TCP)
MAVLOG_SITES = {("core/mavlog.py", ""), ("core/mavlog.py", "SerialLink.__init__"), ("core/mavlog.py", "list_ports"), ("cli.py", "main")}


def test_mavlog_download_sites_are_unreachable_from_the_pid_path():
    """``core/mavlog.py`` 的 serial / socket 與 ``cli.py`` 的 ``__import__`` 只登記在全倉清單;證明下載 log 的模組(含模擬飛控端與對話框)都不在任何 PID 進入點的閉包內。"""
    closure = ps.import_closure(ps.PID_ENTRIES + ps.GUI_ENTRIES)
    assert not [m for m in closure if m in ("core.mavlog", "core.sim_mavlog", "core.flowcal", "ui.mavlog", "ui.flowcal", "cli", "main")], sorted(closure)
    assert MAVLOG_SITES <= set(ps.REPO_SITES) and not MAVLOG_SITES & set(ps.PID_SITES)
    assert {k for k in ps.REPO_SITES if k[0] in ("core/mavlog.py", "cli.py")} == MAVLOG_SITES


def _tree(root: Path, files: dict[str, str]) -> Path:
    for rel, src in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    return root


_DFLOG_OK = """
def mode_mapping(t):
    from pymavlink import mavutil
    return mavutil.mode_mapping_bynumber(t)

class LogIndex:
    def mode_labels(self, k):
        from pymavlink import mavutil
        return mavutil.mode_string_acm(k)

    @classmethod
    def open(cls, path, *, allow_fallback=True):
        from pymavlink import mavutil
        return mavutil.mavlink_connection(path)
"""
_PID_FILES = {"core/__init__.py": "", "pid_advisor/__init__.py": "",
              "pid_advisor/__main__.py": "def main():\n    from core import dflog\n    return dflog\n", "core/dflog.py": _DFLOG_OK}


def test_site_scanner_catches_new_connections_and_stale_registrations(tmp_path):
    """證明閉包掃描真的會抓:基準樹綠;共用讀取器新增違規處所 / 登記過期 / 只靠函式內延遲匯入與相對匯入才到得了的模組有違規 → 都失敗。"""
    counter = [0]

    def run(files, entries=("pid_advisor.__main__",)):
        counter[0] += 1
        root = _tree(tmp_path / f"t{counter[0]}", files)
        return ps.compare(ps.closure_sites(entries, root), ps.PID_SITES)

    assert run(_PID_FILES) == ({}, [])
    # C:共用讀取器新增一個連線入口(函式限定名稱不在登記表)
    sneaky = {**_PID_FILES, "core/dflog.py": _DFLOG_OK + "\ndef sneaky():\n    from pymavlink import mavutil\n    return mavutil.mavserial('COM3')\n"}
    unregistered, stale = run(sneaky)
    assert ("core/dflog.py", "sneaky") in unregistered and stale == []
    # 已登記的函式裡多一個禁用名稱(名稱集合不同)也算
    wider = {**_PID_FILES, "core/dflog.py": _DFLOG_OK.replace("return mavutil.mode_string_acm(k)", "import socket\n        return mavutil.mode_string_acm(k)")}
    unregistered, _ = run(wider)
    assert unregistered[("core/dflog.py", "LogIndex.mode_labels")] == ["mavutil", "socket"]
    # 登記過期:程式碼已經沒有那個處所
    gone = {**_PID_FILES, "core/dflog.py": _DFLOG_OK.replace("    def mode_labels(self, k):\n        from pymavlink import mavutil\n        return mavutil.mode_string_acm(k)\n", "")}
    unregistered, stale = run(gone)
    assert stale == [("core/dflog.py", "LogIndex.mode_labels")] and unregistered == {}
    # 函式內才匯入的模組、相對匯入的模組、``from pkg import mod``,裡面的違規都要被抓到
    lazy = {**_PID_FILES,
            "pid_advisor/__main__.py": "def main():\n    from core import dflog\n    from . import helper\n    return dflog, helper\n",
            "pid_advisor/helper.py": "def go():\n    from .deep import x\n    return x\n",
            "pid_advisor/deep.py": "import subprocess\nx = 1\n"}
    unregistered, _ = run(lazy)
    assert unregistered == {("pid_advisor/deep.py", ""): ["subprocess"]}
    # 閉包之外的模組不在 PID 掃描範圍,但全倉掃描會抓
    outside = _tree(tmp_path / "outside", {**_PID_FILES, "core/other.py": "import socket\n"})
    assert ("core/other.py", "") not in ps.closure_sites(("pid_advisor.__main__",), outside)
    assert ("core/other.py", "") in ps.repo_sites(outside)
    # 動態匯入也算
    assert ps.sites("def f():\n    return __import__('socket')\n") == {"f": {"__import__"}}


def test_closure_scan_catches_dormant_subprocess_escapes(tmp_path):
    """第二輪審查:休眠(從未執行)的子行程 / 連線逃逸,以前只有『執行到才發事件』的審計 hook 看得到,靜態掃描一個都沒抓。
    放在閉包內只靠函式內匯入才到得了的模組裡,每一種都必須被抓到。"""
    shapes = {
        "ProcessPoolExecutor": "import concurrent.futures as cf\n\ndef go():\n    with cf.ProcessPoolExecutor(1) as ex:\n        return ex.submit(abs, 1).result()\n",
        "_winapi": "def go():\n    import _winapi\n    return _winapi.CreateProcess(None, 'cmd', None, None, False, 0, None, None, None)\n",
        "os.exec/spawn/fork": "import os\n\ndef go():\n    os.execv('cmd.exe', ['cmd'])\n    os.spawnl(os.P_NOWAIT, 'cmd.exe', 'cmd')\n    os.fork()\n",
        "os 別名": "import os as _o\n\ndef go():\n    _o.execv('cmd.exe', ['cmd'])\n",
        "_socket": "def go():\n    import _socket\n    s = _socket.socket()\n    s.connect(('203.0.113.1', 80))\n",
        "nt/posix": "def go():\n    import nt\n    nt.system('cmd')\n",
        "pty": "def go():\n    import pty\n    pty.spawn(['sh'])\n",
    }
    for i, (label, src) in enumerate(shapes.items()):
        files = {**_PID_FILES, "pid_advisor/__main__.py": "def main():\n    from core import dflog\n    from . import deep\n    return dflog, deep\n", "pid_advisor/deep.py": src}
        root = _tree(tmp_path / f"s{i}", files)
        unregistered, _ = ps.compare(ps.closure_sites(("pid_advisor.__main__",), root), ps.PID_SITES)
        assert [k for k in unregistered if k[0] == "pid_advisor/deep.py"], (label, unregistered)


def test_extended_hardware_guard_entries_are_blocked(hardware_blocked):
    """整合計畫補上的入口(原本的 guard 沒擋)真的會被記錄並擲例外。"""
    attempts = [("socket.bind", lambda: socket.socket.bind(None, ("127.0.0.1", 0))),
                ("socket.sendto", lambda: socket.socket.sendto(None, b"x", ("127.0.0.1", 9))),
                ("socket.listen", lambda: socket.socket.listen(None)),
                ("os.spawnv", lambda: os.spawnv(os.P_WAIT, "x", ["x"])),
                ("os.execv", lambda: os.execv("x", ["x"])),
                ("subprocess.getoutput", lambda: subprocess.getoutput("echo x")),
                ("subprocess.getstatusoutput", lambda: subprocess.getstatusoutput("echo x"))]
    for n in ("mavchildexec", "mavwebsocket", "mavwebsocket_client"):
        if hasattr(mavutil, n):
            attempts.append((f"mavutil.{n}", lambda n=n: getattr(mavutil, n)("x")))
    assert any(a[0] == "mavutil.mavchildexec" for a in attempts), "這版 pymavlink 應該有 mavchildexec(會執行檔案的入口)"
    # 第二輪審查補上:不經過 subprocess 的子行程入口
    import concurrent.futures
    import multiprocessing
    attempts += [("concurrent.futures.ProcessPoolExecutor", lambda: concurrent.futures.ProcessPoolExecutor(1)),
                 ("multiprocessing.Process.start", lambda: multiprocessing.Process(target=abs, args=(1,)).start())]
    if os.name == "nt":
        import _winapi
        attempts.append(("_winapi.CreateProcess", lambda: _winapi.CreateProcess(None, "cmd.exe /c exit 0", None, None, False, 0, None, None, None)))
    for n in ("fork", "forkpty"):
        if hasattr(os, n):
            attempts.append((f"os.{n}", lambda n=n: getattr(os, n)()))
    for name, fn in attempts:
        with pytest.raises(RuntimeError):
            fn()
        assert hardware_blocked[-1] == name
    assert len(hardware_blocked) == len(attempts)
    hardware_blocked.clear()


@pytest.fixture(scope="module")
def _module_scoped_probe():
    """module 範圍的 fixture 裡呼叫被攔截的入口:function 層級的 guard 這時還沒安裝(舊 guard 的洞,例如 test_pid_yawloop 的重分析 fixture)。"""
    try:
        subprocess.run(["definitely-not-a-real-program"])
    except RuntimeError as e:        # 被攔截了
        return str(e)
    except OSError as e:             # 沒被攔截:真的去執行了
        return f"NOT BLOCKED: {e}"
    return "NOT BLOCKED"


def test_module_level_guard_is_active_for_module_scoped_fixtures(_module_scoped_probe, module_hardware_blocked):
    assert _module_scoped_probe == "測試攔截：subprocess.run"
    assert module_hardware_blocked == ["subprocess.run"]
    module_hardware_blocked.clear()             # 故意呼叫的,不算違規


def _module_level_imports(src: str, module: str) -> set[str]:
    """模組層級 ``from <module> import …`` 匯入的名稱(註解、字串、函式裡的不算)。"""
    return {a.name for n in ast.parse(src).body if isinstance(n, ast.ImportFrom) and n.module == module and n.level == 0 for a in n.names}


def test_every_pid_test_module_imports_the_module_level_guard_and_audit():
    """每個 ``tests/test_pid_*.py`` 都匯入 function 範圍與 module 範圍的硬體 guard,以及審計 fixture(module 範圍,autouse)。"""
    files = sorted(Path(__file__).parent.glob("test_pid_*.py"))
    assert len(files) >= 8
    need = {"tests.pid_guard": {"block_hardware", "block_hardware_module"}, "tests.pid_audit": {"audit_module"}}
    missing: dict[str, dict[str, list[str]]] = {}
    for p in files:
        src = p.read_text(encoding="utf-8")
        for mod, want in need.items():
            lack = sorted(want - _module_level_imports(src, mod))
            if lack:
                missing.setdefault(p.name, {})[mod] = lack
    assert missing == {}
    assert _module_level_imports("from tests.pid_guard import block_hardware, block_hardware_module\n", "tests.pid_guard") == {"block_hardware", "block_hardware_module"}
    assert _module_level_imports("def f():\n    from tests.pid_audit import audit_module\n", "tests.pid_audit") == set()


def test_pid_gui_files_have_no_qt_level_network_process_or_browser_entry_points():
    """``ui/pid/**``、``ui/jobs.py``、``ui/tuning.py``、``ui/pid_card.py``、``ui/card_base.py`` 沒有 Qt 層級的連線 / 子行程 / 外部程式入口(``tests/pid_scope.py`` 的 ``qt_sites``)。
    Stage 11 的匯出沒有『開啟資料夾』(``QDesktopServices`` 在禁用清單),拖放只收本機檔案路徑。"""
    rels = {p.resolve().relative_to(ps.ROOT.resolve()).as_posix() for p in ps.qt_files()}
    assert {"ui/jobs.py", "ui/tuning.py", "ui/pid/panel.py", "ui/pid/worker.py", "ui/pid/session.py", "ui/pid/charts.py", "ui/pid/pages/yaw.py",
            "ui/pid/pages/events.py",
            "ui/pid_card.py", "ui/card_base.py", "ui/pid/pages/summary.py", "ui/pid/pages/params.py",
            "ui/pid/pages/compare.py", "ui/pid/pages/report.py", "ui/pid/compare_model.py", "ui/pid/exporting.py",
            "ui/pid/pages/advice.py"} <= rels, sorted(rels)
    # 掃描真的有東西可掃(Stage 10:摘要卡、摘要頁、參數頁;Stage 11:比較頁、報告頁、比較的資料模型、匯出;判讀 S2:判讀頁)
    assert len(rels) >= 14
    assert ps.qt_sites() == {}, ps.qt_sites()


def test_qt_scanner_catches_network_process_and_desktop_services(tmp_path):
    """掃描器自己會分類(否則上面的『沒有命中』什麼都不證明):Qt 網路 / 序列埠 / 內嵌瀏覽器模組、行程與外部程式類別，匯入或屬性存取都抓得到；一般的 Qt 用法不誤報。"""
    bad = {
        "from PyQt6.QtNetwork import QNetworkAccessManager": 2,
        "from PyQt6.QtCore import QProcess": 1,
        "from PyQt6 import QtNetwork": 1,
        "import PyQt6.QtWebEngineCore": 1,
        "from PyQt6.QtGui import QDesktopServices": 1,
        "from PyQt6 import QtGui\nQtGui.QDesktopServices.openUrl(None)": 1,
        "from PyQt6 import QtCore\nQtCore.QProcess.startDetached('x')": 1,
        "from PyQt6.QtSerialPort import QSerialPort": 2,
    }
    for src, n in bad.items():
        assert len(ps.qt_violations(src)) >= n, (src, ps.qt_violations(src))
    ok = "from PyQt6.QtCore import QTimer, Qt, pyqtSignal\nfrom PyQt6.QtWidgets import QLabel, QProcessLikeName\nx = QTimer.singleShot(0, lambda: None)\n"
    assert ps.qt_violations(ok) == []
    root = tmp_path
    (root / "ui" / "pid" / "pages").mkdir(parents=True)
    (root / "ui" / "pid" / "pages" / "yaw.py").write_text("from PyQt6.QtNetwork import QNetworkAccessManager\nfrom PyQt6.QtCore import QProcess\n", encoding="utf-8")
    (root / "ui" / "pid" / "panel.py").write_text("from PyQt6.QtCore import QTimer\n", encoding="utf-8")
    (root / "ui" / "jobs.py").write_text("", encoding="utf-8")
    (root / "ui" / "tuning.py").write_text("", encoding="utf-8")
    found = ps.qt_sites(root)
    assert set(found) == {"ui/pid/pages/yaw.py"} and len(found["ui/pid/pages/yaw.py"]) >= 3, found
