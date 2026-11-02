"""執行期的**審計守門**:``sys.addaudithook``——補 ``tests/pid_guard.py``(換掉名稱)的盲區。

``pid_guard`` 靠 monkeypatch 換掉「名稱」,所以匯入時就綁定的名稱(``from os import system``)、沒列在清單內的入口(``socket.bind``、
``os.spawn*``…)與任何第三方程式碼裡的呼叫都攔不到。審計 hook 在直譯器層級看到事件,與名稱怎麼綁定無關,也涵蓋共用讀取器
(``core.dflog``)與所有第三方程式碼。它抓的事件:

* **連線 / 外部行程**:``socket.connect/bind/sendto/sendmsg/getaddrinfo/gethostbyname/…``(CPython 沒有 ``socket.listen`` 事件,但 listen 之前一定先 bind;
  清單裡仍保留 ``socket.listen`` 以防日後版本新增)、``subprocess.Popen``、``os.system/exec*/spawn*/fork/startfile``、
  ``webbrowser.open``、``urllib.Request``、``http.client.* / ftplib.* / smtplib.* / telnetlib.*``、
  **``_winapi.CreateProcess``**(``concurrent.futures.ProcessPoolExecutor`` / ``multiprocessing`` 的 spawn 與直接呼叫 ``_winapi`` 都只會發這個事件,
  不會發 ``subprocess.Popen``——第二輪審查證明原本的清單漏掉它)、``multiprocessing.*``、``pty.spawn``。
* **對受保護路徑(``record.protect(path)`` 登記的輸入檔)的寫入**:寫入模式的 ``open``(含 ``os.open`` 旗標)、``os.remove/rename/truncate/chmod/utime/…``、
  ``shutil.copyfile/move`` 的目的地——原始 log 一個位元組都不准動,旁邊也不准多檔案由別處去判斷(各測試 assert 目錄內容)。
* **``mmap``**:每次 ``mmap.__new__`` 的參數都記下來,測試要求它們全是 ``ACCESS_READ``。
* **寫入範圍(``track_writes=True``)**:不只受保護的輸入檔——**每一個**寫入式 ``open`` 與路徑改動事件(含 ``os.mkdir``、``shutil.rmtree/copytree``)都記下來,
  測試用 ``rec.written`` / ``rec.mutated`` 驗證『所有寫入都落在宣告的 --out 目錄內』(例:CLI 多寫一個檔案到 --out 的上兩層,受保護檔清單看不到,這個看得到)。

排除實測出來的誤報:``winreg.*``(dateutil / matplotlib 讀 Windows 時區登錄檔,唯讀、非連線)、``socket.gethostname``(``platform.system()`` 會呼叫,純本機查詢)、
``socket.__new__``(建立未連線的 socket 物件不算連線)。

**限制(誠實說明)**:hook 一旦安裝就拿不掉(所以用旗標開關:沒有任何記錄在『作用中』時事件直接略過);只看得到 CPython 有發審計事件的入口;
完全看不到原生程式或 Chromium(Qt WebEngine,3D 地圖載入 CesiumJS 需要網路)的網路流量——所以只能主張「Python 層級的 PID 路徑離線」。

用法:測試模組匯入 ``from tests.pid_audit import audit_module, audit_guard  # noqa: F401``

* ``audit_module``(module 範圍、autouse):整個模組期間都在記錄,**含 module 範圍的 fixture**(例如 ``test_pid_yawloop`` 的重分析),結束時不得有禁用事件;
* ``audit_guard``(function 範圍,測試要用才取):回傳一個獨立的記錄物件,可 ``.protect(path…)``;結束時不得有禁用事件或對受保護檔的寫入。
  要故意觸發事件的自我測試,結尾自己 ``clear()``。事件只送給『最內層』的記錄,所以 ``audit_guard`` 作用期間 ``audit_module`` 看不到(由前者負責)。

不在 pytest 下(``tests/tools/*.py``、腳本)用 ``with recording(protect=[...]) as rec:``。
"""

from __future__ import annotations

import contextlib
import mmap
import os
import re
import sys
import threading
from dataclasses import dataclass, field

import pytest

# 不含 winreg.*、socket.gethostname、socket.__new__(見模組說明)
FORBIDDEN_EXACT = frozenset({
    "socket.connect", "socket.bind", "socket.listen", "socket.sendto", "socket.sendmsg", "socket.getaddrinfo",
    "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
    "subprocess.Popen", "os.system", "os.startfile", "os.posix_spawn", "os.fork", "os.forkpty", "webbrowser.open", "urllib.Request",
    "_winapi.CreateProcess", "pty.spawn",
})
FORBIDDEN_PREFIX = ("os.exec", "os.spawn", "http.client.", "ftplib.", "smtplib.", "telnetlib.", "multiprocessing.", "_posixsubprocess.")
#: 事件名 → 事件參數中『被改動的路徑』的位置(只在路徑是受保護檔時才算違規)
PATH_MUTATIONS = {
    "os.remove": (0,), "os.rmdir": (0,), "os.truncate": (0,), "os.chmod": (0,), "os.chown": (0,), "os.utime": (0,),
    "os.rename": (0, 1), "shutil.move": (0, 1), "shutil.copyfile": (1,), "os.link": (0, 1), "os.symlink": (1,),
    "os.mkdir": (0,), "os.mkfifo": (0,), "os.mknod": (0,), "shutil.rmtree": (0,), "shutil.copytree": (1,), "shutil.copymode": (1,),
    "shutil.copystat": (1,), "_winapi.CreateJunction": (0, 1),
}
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
_PROBE_RX = re.compile(r"^tmp[a-z0-9_]{8}$")        # tempfile 的暫存檔名(前綴 tmp + 8 個隨機字元)


def _norm(p) -> str | None:
    if isinstance(p, bytes):
        p = p.decode(errors="replace")
    if isinstance(p, (str, os.PathLike)):
        return os.path.normcase(os.path.abspath(os.fspath(p)))
    return None


def mmap_access(args: tuple) -> int | None:
    """``mmap.__new__`` 事件參數裡的 access:Windows 是 ``(fileno, length, access, offset)``、POSIX 是 ``(length, flags, prot, access, offset)``。"""
    if len(args) == 4:
        return args[2]
    if len(args) == 5:
        return args[3]
    return None


@dataclass
class AuditRecord:
    forbidden: list[tuple[str, str]] = field(default_factory=list)
    writes: list[tuple[str, str]] = field(default_factory=list)       # 對受保護路徑的寫入 / 改動(路徑, 模式或事件)
    mmaps: list[tuple] = field(default_factory=list)                  # mmap.__new__ 的參數(access 必須是 ACCESS_READ)
    protected: set[str] = field(default_factory=set)
    track_writes: bool = False                                        # True:另外記下『所有』寫入(不限受保護檔),給『寫入範圍』測試用
    written: list[tuple[str, str]] = field(default_factory=list)      # track_writes:每個寫入式 open(絕對路徑, 模式或旗標)
    mutated: list[tuple[str, str]] = field(default_factory=list)      # track_writes:每個路徑改動事件(絕對路徑, 事件名)

    def protect(self, *paths) -> None:
        for p in paths:
            n = _norm(p)
            if n is not None:
                self.protected.add(n)

    def mmap_accesses(self) -> list[int | None]:
        return [mmap_access(a) for a in self.mmaps]

    def stray_writes(self, allowed_roots, probe_dirs=()) -> list[tuple[str, str]]:
        """``track_writes`` 記下的寫入(寫入式 open + 路徑改動事件)裡,**不在** ``allowed_roots`` 底下的那些。

        兩類良性的例外不算:(1) ``probe_dirs`` 直屬的 ``tmpXXXXXXXX``(``tempfile.TemporaryFile(dir=…)`` 的可寫入探測檔,CLI 的 ``--out`` 預檢用,隨即消失;
        呼叫端要另外確認它們真的不在了),以及 3.14 在那之前對 ``dir`` 本身發的 ``open``(目錄不可能被當檔案寫);
        (2) 路徑含 ``__pycache__`` 的位元碼快取(直譯器第一次匯入模組時寫的,不是程式碼的寫入)。
        回傳 [(路徑, 方式或事件)];空 = 所有寫入都落在宣告的目錄內。
        """
        roots = [r for r in (_norm(x) for x in allowed_roots) if r is not None]
        probes = {r for r in (_norm(x) for x in probe_dirs) if r is not None}

        def inside(n: str) -> bool:
            return any(n == r or n.startswith(r.rstrip(os.sep) + os.sep) for r in roots)

        out = []
        for is_open, (n, how) in [*((True, w) for w in self.written), *((False, m) for m in self.mutated)]:
            if inside(n):
                continue
            if os.path.dirname(n) in probes and _PROBE_RX.match(os.path.basename(n)):
                continue
            if is_open and n in probes:      # Python 3.14 的 NamedTemporaryFile 把 ``dir`` 本身當檔名交給 io.open(實際的暫存檔由 opener 在 dir 底下建立,上一行處理)
                continue
            if "__pycache__" in n.split(os.sep):
                continue
            out.append((n, how))
        return out

    def clear(self) -> None:
        self.forbidden.clear()
        self.writes.clear()
        self.mmaps.clear()
        self.written.clear()
        self.mutated.clear()

    def problems(self) -> list[str]:
        return [f"禁用事件 {e} {a}" for e, a in self.forbidden] + [f"對受保護輸入的寫入 {p} ({m})" for p, m in self.writes]


_state: dict = {"installed": False}
_stack: list[AuditRecord] = []
_lock = threading.Lock()


def _hook(event: str, args: tuple) -> None:
    if not _stack:
        return
    rec = _stack[-1]
    try:
        if event in FORBIDDEN_EXACT or event.startswith(FORBIDDEN_PREFIX):
            rec.forbidden.append((event, repr(args)[:120]))
        elif event == "open":
            path, mode, flags = args
            n = _norm(path)
            if n is not None and (rec.track_writes or n in rec.protected):
                writing = any(c in (mode or "") for c in "wax+") or (isinstance(flags, int) and bool(flags & _WRITE_FLAGS))
                if writing:
                    if n in rec.protected:
                        rec.writes.append((n, str(mode)))
                    if rec.track_writes:
                        rec.written.append((n, str(mode) if mode else f"flags={flags:#x}" if isinstance(flags, int) else "?"))
        elif event == "mmap.__new__":
            rec.mmaps.append(args)
        elif event in PATH_MUTATIONS:
            for i in PATH_MUTATIONS[event]:
                n = _norm(args[i]) if len(args) > i else None
                if n is not None:
                    if n in rec.protected:
                        rec.writes.append((n, event))
                    if rec.track_writes:
                        rec.mutated.append((n, event))
    except Exception:  # noqa: BLE001  守門本身的錯誤不能打斷被守的程式
        pass


def _install() -> None:
    with _lock:
        if not _state["installed"]:
            sys.addaudithook(_hook)
            _state["installed"] = True


@contextlib.contextmanager
def recording(protect=(), track_writes: bool = False):
    """開始記錄(推到記錄堆疊的最上層);離開時不檢查,由呼叫端看 ``rec.problems()``。``track_writes=True`` 另外記下所有寫入(見模組說明)。"""
    _install()
    rec = AuditRecord()
    rec.protect(*protect)
    rec.track_writes = track_writes
    with _lock:
        _stack.append(rec)
    try:
        yield rec
    finally:
        with _lock:
            _stack.remove(rec)


@pytest.fixture(scope="module", autouse=True, name="module_audit")
def audit_module():
    """整個測試模組期間都在記錄(含 module 範圍的 fixture);結束時不得有禁用事件。"""
    with recording() as rec:
        yield rec
    assert rec.problems() == [], f"模組期間審計到違規:{rec.problems()}"


@pytest.fixture
def audit_guard():
    """開一個獨立的記錄;測試結束時不得有禁用事件或對受保護輸入的寫入(要故意觸發的測試,結尾自己 ``clear()``)。"""
    with recording() as rec:
        yield rec
    assert rec.problems() == [], f"審計到違規:{rec.problems()}"
