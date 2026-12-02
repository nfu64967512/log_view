"""PID 顧問測試共用的守門：攔截所有會碰硬體、外部行程或網路的入口（autouse）。

用法：在每個 ``tests/test_pid_*.py`` 開頭加
``from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402``（以及 ``tests/pid_audit.py`` 的 ``audit_module``）——
fixture 是 autouse，匯入到測試模組的命名空間就對該檔的每個測試生效；
需要看呼叫記錄的測試用參數 ``hardware_blocked`` 取得。
**新增的 PID 顧問測試檔一定要加這幾行**（aesil_log_viewer 沒有全域 conftest；刻意不加，免得影響既有的 ``test_core.py``、``test_gui.py``）。

攔截清單比照來源專案 vtol-hil-studio 的 ``tests/conftest.py``，再補上整合計畫第 6 節列的洞：``mavutil`` 的連線入口（含 ``mavchildexec`` / ``mavwebsocket*``）、
``serial.Serial``、``subprocess`` 的啟動函式（含 ``getoutput`` / ``getstatusoutput``）、``os.system``／``popen``／``startfile``／``spawn*``／``exec*``／``posix_spawn*``、
``socket`` 的 ``connect``／``connect_ex``／``bind``／``listen``／``sendto``／``create_connection``，
以及第二輪審查補上的『不經過 ``subprocess`` 的子行程入口』：``_winapi.CreateProcess``（``concurrent.futures.ProcessPoolExecutor`` / ``multiprocessing`` 的 spawn 在
Windows 上最後都走它）、``multiprocessing`` 的 ``BaseProcess.start``、``ProcessPoolExecutor`` 的建構、``os.fork`` / ``os.forkpty``。
測試結束時若有任何一次被呼叫（就算呼叫端吞掉了例外）就判失敗；要故意呼叫來證明攔截有效的測試，結尾要自己 ``calls.clear()``。

兩個層級：``block_hardware``（function 範圍，名稱 ``hardware_blocked``）與 ``block_hardware_module``（module 範圍，名稱 ``module_hardware_blocked``，用
``pytest.MonkeyPatch()``）。後者補上『module 範圍的分析 fixture 在 function 層級 guard 生效前就執行』的洞（例如 ``test_pid_yawloop.py`` 的重分析）：
pytest 先建高範圍的 autouse fixture，所以它早於同模組任何 module 範圍的 fixture。

**範圍與限制（不是「證明一切」）**：這是換掉『名稱』的攔截——在匯入時就綁定名稱的寫法（``from os import system``、``from socket import create_connection``）攔不到，
所以 ``test_pid_offline_guard.py`` 的原始碼掃描與 ``tests/pid_audit.py`` 的審計 hook 另外擋；``test_every_pid_test_module_imports_the_hardware_guard``
保證每個 ``test_pid_*.py`` 都匯入了這個 fixture。
"""

from __future__ import annotations

import concurrent.futures.process
import multiprocessing.process
import os
import socket
import subprocess

import pytest
from pymavlink import mavutil

try:
    import _winapi
except ImportError:  # 非 Windows
    _winapi = None

try:
    import serial
except ImportError:  # pyserial 沒裝：沒有序列埠入口可攔
    serial = None

CONNECTION_NAMES = ("mavlink_connection", "mavserial", "mavtcp", "mavtcpin", "mavudp", "mavmcast",
                    "mavchildexec", "mavwebsocket", "mavwebsocket_client")
SUBPROCESS_NAMES = ("Popen", "run", "call", "check_call", "check_output", "getoutput", "getstatusoutput")
OS_NAMES = ("system", "popen", "startfile", "fork", "forkpty", "posix_spawn", "posix_spawnp",
            "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe",
            "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe")
SOCKET_METHODS = ("connect", "connect_ex", "bind", "sendto", "listen")


def install(mp, calls: list[str]) -> None:
    """用 ``mp``（``pytest.MonkeyPatch``）換掉所有入口；被呼叫時把名稱記進 ``calls`` 並擲 ``RuntimeError``。"""

    def blocker(name: str):
        def _blocked(*a, **k):
            calls.append(name)
            raise RuntimeError(f"測試攔截：{name}")
        return _blocked

    for n in CONNECTION_NAMES:
        if hasattr(mavutil, n):
            mp.setattr(mavutil, n, blocker(f"mavutil.{n}"))
    if serial is not None and hasattr(serial, "Serial"):
        mp.setattr(serial, "Serial", blocker("serial.Serial"))
    for n in SUBPROCESS_NAMES:
        if hasattr(subprocess, n):
            mp.setattr(subprocess, n, blocker(f"subprocess.{n}"))
    for n in OS_NAMES:
        if hasattr(os, n):
            mp.setattr(os, n, blocker(f"os.{n}"))
    for n in SOCKET_METHODS:
        mp.setattr(socket.socket, n, blocker(f"socket.{n}"))
    mp.setattr(socket, "create_connection", blocker("socket.create_connection"))
    # 不經過 subprocess 的子行程入口(ProcessPoolExecutor / multiprocessing 的 spawn / 直接呼叫 _winapi):換掉『類別 / 模組上的屬性』,
    # 所以不論怎麼匯入(``from concurrent.futures.process import ProcessPoolExecutor``)拿到的都是同一個被換掉的類別
    if _winapi is not None and hasattr(_winapi, "CreateProcess"):
        mp.setattr(_winapi, "CreateProcess", blocker("_winapi.CreateProcess"))
    mp.setattr(multiprocessing.process.BaseProcess, "start", blocker("multiprocessing.Process.start"))
    mp.setattr(concurrent.futures.process.ProcessPoolExecutor, "__init__", blocker("concurrent.futures.ProcessPoolExecutor"))


@pytest.fixture(autouse=True, name="hardware_blocked")
def block_hardware(monkeypatch):
    """換掉所有會碰硬體／外部行程／網路的入口；回傳被呼叫的記錄（正常應該一直是空的）。"""
    calls: list[str] = []
    install(monkeypatch, calls)
    yield calls
    assert calls == [], f"測試中呼叫了被攔截的入口：{calls}"


@pytest.fixture(autouse=True, scope="module", name="module_hardware_blocked")
def block_hardware_module():
    """整個測試模組期間都換掉入口（含 module 範圍的 fixture）；回傳模組層級的呼叫記錄。"""
    calls: list[str] = []
    mp = pytest.MonkeyPatch()
    install(mp, calls)
    try:
        yield calls
    finally:
        mp.undo()
    assert calls == [], f"模組層級（fixture 或測試之間）呼叫了被攔截的入口：{calls}"
