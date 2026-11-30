"""離線守衛的**靜態範圍**:import 閉包 + 函式限定的禁用入口掃描(不是測試檔;給 ``tests/test_pid_*.py`` 與 ``tests/tools/mutate_guard.py`` 共用)。

為什麼需要它(整合計畫第 6 節):舊的 AST 掃描只掃 ``pid_advisor/**/*.py``——程式一搬、一共用(PID 路徑改走 ``core.dflog.LogIndex``)
就不被覆蓋。這裡改成:

1. **import 閉包**:從 PID 路徑的進入點(``pid_advisor.__main__``、``pid_advisor.api``、``core.dflog``、``core.vehicle``、``core.pid_types``、
   ``core.flightwin``;GUI 背景工作 ``ui.pid.worker``)出發,沿著 ``import`` / ``from … import`` 展開專案內的模組(**含函式內的延遲匯入**,
   也含相對匯入與父套件的 ``__init__``)。尚未存在的進入點(後續階段才建)直接略過,建好的下一刻就自動被涵蓋。
2. **函式限定的禁用入口**:套用既有的禁用模組 / 名稱規則(serial、socket、subprocess、ctypes、urllib、http、importlib、multiprocessing、asyncio …;
   ``mavutil``、``mavlink_connection``),但命中位置帶著「類別.方法」的限定名稱;**只有登記在 ``PID_SITES`` / ``REPO_SITES`` 的處所**
   才允許出現,新增一處就失敗;**登記了卻已不存在的項目也算失敗**(過期項目會悄悄放寬守衛)。
3. 全倉掃描(``core/``、``ui/``、``cli.py``、``main.py``、``pid_advisor/``)用同一份規則與清單,另登記不在閉包內的 ``core/crash/engine.py`` 的 ``importlib``(外掛載入)
   與「從飛控下載 log」(``core/mavlog.py`` 的 serial / socket、``cli.py`` 取預設值的 ``__import__``;它的用途就是連線,不是 PID 路徑)。

限制(誠實說明):只看專案內的 Python 原始碼;第三方套件(numpy / scipy / pymavlink)與 Qt WebEngine(3D 地圖載入 CesiumJS 需要網路)不在掃描範圍,
所以這是輔助;真正的守門是執行期的 ``tests/pid_guard.py``(換掉入口)與 ``tests/pid_audit.py``(``sys.addaudithook``)。
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ---- 規則(與原本 test_pid_offline_guard.py 相同;``__import__`` 是新增:字串形式的動態匯入也算) ----
BANNED_MODULES = {"serial", "socket", "subprocess", "ctypes", "urllib", "http", "ftplib", "smtplib", "paramiko", "requests", "multiprocessing",
                  "asyncio", "telnetlib", "webbrowser", "importlib",
                  # 第二輪審查補上的洞:下面這些能不經過上面的名稱開子行程 / 連線——
                  # concurrent.futures.ProcessPoolExecutor 以 multiprocessing 的 spawn 開子行程;_winapi.CreateProcess、_posixsubprocess.fork_exec 是
                  # subprocess 底下的 C 模組;nt / posix 是 os 底下的 C 模組(nt.system、posix.fork…);_socket 是 socket 底下的;pty 開偽終端上的子行程;
                  # select / selectors / ssl 是網路輔助。要用執行緒池請改用 threading,真的需要再來這裡登記並說明為什麼安全。
                  "concurrent", "_winapi", "_posixsubprocess", "_socket", "nt", "posix", "pty", "select", "selectors", "ssl"}
BANNED_NAMES = {"mavutil", "mavlink_connection", "spawn_wsl", "run_wsl", "urlopen", "__import__", "ProcessPoolExecutor"}
BANNED_OS_ATTRS = {"system", "popen", "startfile",
                   # 第二輪審查補上:直接取代 / 分出行程的 os 入口(原本只擋 system / popen / startfile)
                   "fork", "forkpty", "posix_spawn", "posix_spawnp",
                   "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
                   "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe"}

# ---- 進入點 ----
#: PID 分析路徑。``core.dflog`` 是共用讀取器(``LogIndex.open_dataflash``);``core.vehicle`` / ``core.pid_types`` 是機型模型與中性結果型別(Stage 3,只用標準庫);
#: ``core.flightwin`` 是 Stage 4 的單一空中判斷核心(標準庫 + numpy);``pid_advisor.api`` 是 Stage 5 的無頭 API(命令列與之後的 GUI 背景工作共用的入口)。
PID_ENTRIES = ("pid_advisor.__main__", "pid_advisor.api", "core.dflog", "core.vehicle", "core.pid_types", "core.flightwin")
#: GUI 分頁的背景工作(Stage 6 建好):J1 ``advisor-core``(機型 → 盤點 → 事件切段)。它刻意不含 Qt(只匯入 ``ui.pid.session`` 這個純資料模組),
#: ``pid_advisor`` 只在它的函式內才匯入;閉包因此含 ``ui`` / ``ui.pid`` / ``ui.pid.worker`` / ``ui.pid.session`` 與 ``core.timeline`` / ``core.types``(計畫第 6 節:GUI worker 閉包)。
GUI_ENTRIES = ("ui.pid.worker",)
#: 現在就必須存在的進入點(其餘略過);測試用它確認掃描真的有東西可掃。``core.vehicle`` / ``core.pid_types`` 是 Stage 3、``core.flightwin`` 是 Stage 4、
#: ``pid_advisor.api`` 是 Stage 5、``ui.pid.worker``(GUI 分頁的背景工作)是 Stage 6 建好的(都沒有任何登記處所:它們不碰連線、行程或第三方讀取入口)。
REQUIRED_ENTRIES = ("pid_advisor.__main__", "pid_advisor.api", "core.dflog", "core.vehicle", "core.pid_types", "core.flightwin", "ui.pid.worker")

#: 全倉掃描的範圍(相對專案根目錄)。
REPO_TARGETS = ("core", "ui", "cli.py", "main.py", "pid_advisor")

#: PID 閉包內唯一允許的禁用入口處所(函式限定 → 允許的名稱)。新增任何一處都要來這裡明確登記,並說明為什麼安全。
PID_SITES: dict[tuple[str, str], frozenset[str]] = {
    # mode_mapping_bynumber:純查表
    ("core/dflog.py", "mode_mapping"): frozenset({"mavutil"}),
    # mode_string_acm:純查表
    ("core/dflog.py", "LogIndex.mode_labels"): frozenset({"mavutil"}),
    # 文字 log 的逐筆慢路徑:只有 allow_fallback=True 才走得到;PID 路徑一律走 LogIndex.open_dataflash(allow_fallback=False,
    # 且先 is_dataflash_bin 預檢),所以不可達(tests/test_pid_shared_reader_safety.py 以 hardware_blocked 證明)。
    ("core/dflog.py", "LogIndex.open"): frozenset({"mavutil", "mavlink_connection"}),
}
#: 全倉掃描的登記:PID 閉包的那幾處 + 不在閉包內的外掛載入 + 從飛控下載 log。
REPO_SITES: dict[tuple[str, str], frozenset[str]] = {
    **PID_SITES,
    # 失事分析的偵測器外掛載入(importlib.import_module(f"core.crash.{m}"));不在 PID 閉包內(test_pid_offline_guard 證明不可達)
    ("core/crash/engine.py", ""): frozenset({"importlib"}),
    # 從飛控下載 log(``ui/mavlog.py`` 對話框與 ``--cli mavlog``):這個功能的用途就是開 COM 口 / TCP,與離線的 PID 顧問無關(docs/pid_advisor.md §2.1 管的是顧問)。
    # 不在 PID 閉包內(test_pid_offline_guard 證明不可達);只登記在全倉清單,PID_SITES 不變
    ("core/mavlog.py", ""): frozenset({"socket"}),                       # 模組層 import socket:TcpLink(tcp: = SITL)
    ("core/mavlog.py", "SerialLink.__init__"): frozenset({"serial"}),    # serial.Serial(port):開 COM 口
    ("core/mavlog.py", "list_ports"): frozenset({"serial"}),             # serial.tools.list_ports:只列舉 COM 口,不開埠
    # 命令列建 argparse 時以 __import__ 取 core.flowcal.REF_CHOICES / core.mavlog.DEFAULT_BAUD 當預設值(只讀常數,不連線)
    ("cli.py", "main"): frozenset({"__import__"}),
}


# ---------------------------------------------------------------- 掃描


def _os_names(tree: ast.AST) -> frozenset[str]:
    """這份原始碼裡指向 ``os`` 模組的名稱:``os`` 本身加上 ``import os as _os`` 的別名(別名會讓 ``_os.execv`` 逃過只看 ``os.`` 的規則)。"""
    return frozenset({"os"} | {a.asname for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names if a.name == "os" and a.asname})


def violations(src: str) -> list[str]:
    """``src`` 裡的連線／外部行程／網路入口(匯入、名稱、``os.system`` 這類屬性)。不分位置的舊介面(``test_pid_offline_guard`` 的原始 8 項用它)。"""
    hits: list[str] = []
    tree = ast.parse(src)
    os_names = _os_names(tree)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            hits += [f"{n.lineno}: import {a.name}" for a in n.names if a.name.split(".")[0] in BANNED_MODULES]
        elif isinstance(n, ast.ImportFrom):
            mod = (n.module or "").split(".")[0]
            if mod in BANNED_MODULES:
                hits.append(f"{n.lineno}: from {n.module} import …")
            if mod == "os":
                hits += [f"{n.lineno}: from os import {a.name}" for a in n.names if a.name in BANNED_OS_ATTRS]
            hits += [f"{n.lineno}: import {a.name}" for a in n.names if a.name in BANNED_NAMES]
        elif isinstance(n, ast.Name) and n.id in BANNED_NAMES:
            hits.append(f"{n.lineno}: {n.id}")
        elif isinstance(n, ast.Attribute):
            if n.attr in BANNED_NAMES:
                hits.append(f"{n.lineno}: .{n.attr}")
            if isinstance(n.value, ast.Name) and n.value.id in os_names and n.attr in BANNED_OS_ATTRS:
                hits.append(f"{n.lineno}: os.{n.attr}")
    return hits


class _Sites(ast.NodeVisitor):
    """禁用入口出現的位置,帶函式限定名稱(``類別.方法``;模組層級是空字串)。"""

    def __init__(self, os_names: frozenset[str] = frozenset({"os"})) -> None:
        self.scope: list[str] = []
        self.hits: list[tuple[str, str]] = []
        self.os_names = os_names

    def _add(self, name: str) -> None:
        self.hits.append((".".join(self.scope), name))

    def visit_FunctionDef(self, n):
        self.scope.append(n.name)
        self.generic_visit(n)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef

    def visit_Import(self, n):
        for a in n.names:
            if a.name.split(".")[0] in BANNED_MODULES:
                self._add(a.name.split(".")[0])

    def visit_ImportFrom(self, n):
        if (n.module or "").split(".")[0] in BANNED_MODULES:
            self._add((n.module or "").split(".")[0])
        for a in n.names:
            if a.name in BANNED_NAMES or (n.module == "os" and a.name in BANNED_OS_ATTRS):
                self._add(a.name)

    def visit_Name(self, n):
        if n.id in BANNED_NAMES:
            self._add(n.id)

    def visit_Attribute(self, n):
        if n.attr in BANNED_NAMES:
            self._add(n.attr)
        if isinstance(n.value, ast.Name) and n.value.id in self.os_names and n.attr in BANNED_OS_ATTRS:
            self._add("os." + n.attr)
        self.generic_visit(n)


def sites(src: str) -> dict[str, set[str]]:
    """``{函式限定名稱: {命中的禁用名稱}}``。"""
    tree = ast.parse(src)
    v = _Sites(_os_names(tree))
    v.visit(tree)
    out: dict[str, set[str]] = {}
    for scope, name in v.hits:
        out.setdefault(scope, set()).add(name)
    return out


# ---------------------------------------------------------------- import 閉包


def _modfile(root: Path, mod: str) -> Path | None:
    p = root / (mod.replace(".", "/") + ".py")
    if p.is_file():
        return p
    p = root / mod.replace(".", "/") / "__init__.py"
    return p if p.is_file() else None


def import_closure(entries, root: Path = ROOT) -> dict[str, Path]:
    """從入口模組出發,沿 ``import`` / ``from … import``(含函式內的延遲匯入、相對匯入、父套件)展開 ``root`` 內的模組。"""
    seen: dict[str, Path] = {}
    stack = list(entries)
    while stack:
        m = stack.pop()
        if m in seen or (f := _modfile(root, m)) is None:
            continue
        seen[m] = f
        parts = m.split(".")
        stack += [".".join(parts[:i]) for i in range(1, len(parts))]
        pkg = m if f.name == "__init__.py" else m.rpartition(".")[0]
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                stack += [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    up = pkg.split(".") if pkg else []
                    base = ".".join(up[: max(len(up) - (n.level - 1), 0)] + ([n.module] if n.module else []))
                stack.append(base)
                stack += [f"{base}.{a.name}" for a in n.names]
    return seen


def scan_files(files, root: Path = ROOT) -> dict[tuple[str, str], set[str]]:
    """``{(相對路徑, 函式限定名稱): {禁用名稱}}``。"""
    found: dict[tuple[str, str], set[str]] = {}
    for path in files:
        rel = Path(path).resolve().relative_to(root.resolve()).as_posix()
        for scope, names in sites(Path(path).read_text(encoding="utf-8")).items():
            found[(rel, scope)] = names
    return found


def closure_sites(entries=PID_ENTRIES + GUI_ENTRIES, root: Path = ROOT) -> dict[tuple[str, str], set[str]]:
    return scan_files(import_closure(entries, root).values(), root)


def repo_files(root: Path = ROOT, targets=REPO_TARGETS) -> list[Path]:
    out: list[Path] = []
    for t in targets:
        p = root / t
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            out += sorted(x for x in p.rglob("*.py") if "__pycache__" not in x.parts)
    return out


def repo_sites(root: Path = ROOT, targets=REPO_TARGETS) -> dict[tuple[str, str], set[str]]:
    return scan_files(repo_files(root, targets), root)


def compare(found: dict[tuple[str, str], set[str]], allowed: dict[tuple[str, str], frozenset[str]]) -> tuple[dict, list]:
    """``(未登記的處所, 過期的登記)``。名稱集合不同(多出或少了)都算未登記 / 過期。"""
    unregistered = {k: sorted(v) for k, v in found.items() if allowed.get(k) != v}
    stale = sorted(k for k, v in allowed.items() if found.get(k) != set(v))
    return unregistered, stale


# ---------------------------------------------------------------- GUI(Qt)層級的禁用入口
# 上面的規則看的是 Python 層級的連線 / 子行程入口(``socket``、``subprocess``…)。PID 分頁是 GUI，Qt 自己也有能連線、開子行程、開外部程式的類別
# (``QNetworkAccessManager``、``QProcess``、``QDesktopServices.openUrl``)，它們不經過上面任何一個名稱——第四批審查實測:在 ``ui/pid/pages/yaw.py`` 匯入
# ``PyQt6.QtNetwork`` / ``QProcess``，全倉掃描與閉包掃描都抓不到。這一層補上，只掃 PID 分頁的 GUI 檔案(3D 地圖的 WebEngine 需要網路，不在這裡:
# 它不是 PID 路徑，也已經聲明過『只主張 Python 層級的 PID 路徑離線』)。
#: PID 分頁的 GUI 檔案(相對專案根目錄;目錄遞迴):分頁本體與各頁(``ui/pid``)、背景工作(``ui/jobs.py``)、內嵌的引擎 A 面板(``ui/tuning.py``)、
#: Stage 10 的摘要卡繪圖(``ui/pid_card.py``)與它的繪圖原語(``ui/card_base.py``;GUI 的摘要頁與命令列 ``pid card`` 共用)
QT_TARGETS = ("ui/pid", "ui/jobs.py", "ui/tuning.py", "ui/pid_card.py", "ui/card_base.py")
#: 不准匯入的 Qt 模組(網路、序列埠、藍牙、內嵌瀏覽器、遠端物件)
QT_BANNED_MODULES = {"QtNetwork", "QtSerialPort", "QtSerialBus", "QtBluetooth", "QtNfc", "QtWebEngineCore", "QtWebEngineWidgets", "QtWebEngineQuick",
                     "QtWebChannel", "QtWebSockets", "QtRemoteObjects", "QtHttpServer"}
#: 不准使用的 Qt 類別(即使不是從上面的模組匯入，例如 ``QtCore.QProcess`` / ``QtGui.QDesktopServices``)
QT_BANNED_NAMES = {"QProcess", "QProcessEnvironment", "QDesktopServices", "QNetworkAccessManager", "QNetworkRequest", "QNetworkReply", "QAbstractSocket",
                   "QTcpSocket", "QTcpServer", "QUdpSocket", "QSslSocket", "QLocalSocket", "QLocalServer", "QWebSocket", "QSerialPort",
                   "QWebEngineView", "QWebEnginePage", "QWebEngineProfile"}


def qt_violations(src: str) -> list[str]:
    """``src`` 裡的 Qt 層級禁用入口(匯入的模組、類別名稱、屬性):``['行號: 說明', …]``。"""
    hits: list[str] = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            hits += [f"{n.lineno}: import {a.name}" for a in n.names if QT_BANNED_MODULES & set(a.name.split("."))]
        elif isinstance(n, ast.ImportFrom):
            if QT_BANNED_MODULES & set((n.module or "").split(".")):
                hits.append(f"{n.lineno}: from {n.module} import …")
            hits += [f"{n.lineno}: from {n.module or '.'} import {a.name}" for a in n.names if a.name in QT_BANNED_MODULES or a.name in QT_BANNED_NAMES]
        elif isinstance(n, ast.Name) and n.id in QT_BANNED_NAMES:
            hits.append(f"{n.lineno}: {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr in QT_BANNED_NAMES | QT_BANNED_MODULES:
            hits.append(f"{n.lineno}: .{n.attr}")
    return sorted(set(hits), key=lambda h: (int(h.split(":")[0]), h))


def qt_files(root: Path = ROOT, targets=QT_TARGETS) -> list[Path]:
    return repo_files(root, targets)


def qt_sites(root: Path = ROOT, targets=QT_TARGETS) -> dict[str, list[str]]:
    """``{相對路徑: [命中]}``(沒有命中的檔案不列)。"""
    out: dict[str, list[str]] = {}
    for p in qt_files(root, targets):
        hits = qt_violations(p.read_text(encoding="utf-8"))
        if hits:
            out[p.resolve().relative_to(root.resolve()).as_posix()] = hits
    return out
