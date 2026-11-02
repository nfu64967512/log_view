"""共用讀取器(``core.dflog.LogIndex``)的**二進位專用開檔**與離線唯讀契約(整合計畫第 6 節 (a)(b)(c)(d))。

背景:``LogIndex.open`` 對非二進位檔(文字 .log / .txt)或索引失敗會退回 ``mavutil.mavlink_connection(path)``——它依『字串』派送:
``udp:`` / ``tcp:`` 前綴開網路、含 ``:`` 的 Windows 磁碟路徑可能走 UDP、``.elf`` 或 ``/bin/`` 路徑會**執行檔案**、不存在的路徑去開序列埠。
PID 路徑(離線唯讀)只准用 ``LogIndex.open_dataflash``:先 ``is_dataflash_bin`` 預檢(不是就在任何 pymavlink 呼叫之前丟 ``NotDataFlash``),
其餘以 ``allow_fallback=False`` 開檔,索引失敗直接重新丟出原例外。這裡證明:

(a) 非 DataFlash 檔(各種副檔名與檔頭)一律 ``NotDataFlash``,且 ``mavlink_connection`` 0 次(對照組:預設 ``open`` 會走到,guard 看得到);
(b) 含 pymavlink 不支援的格式字元 ``X`` 的檔以 ``allow_fallback=False`` 開啟 → 丟 pymavlink 例外且 0 次 ``mavlink_connection``(有後備時 1 次),失敗後檔案不被鎖住;
(c) 全部 7 個子指令與 ``open_dataflash`` 在 guard + 審計 hook 下:0 個禁用事件、對輸入檔 0 次寫入式 ``open``、每個 ``mmap`` 都是 ``ACCESS_READ``;
(d) 審計守門自己會分類(用 ``sys.audit`` 發合成事件;零 I/O,所以也不會被 pid_guard 先攔下)。

Stage 2 起 PID 路徑(``pid_advisor.dflog.DataFlashLog``)是共用讀取器上的轉接器,只經 ``LogIndex.open_dataflash`` 開檔:
(e) 轉接器層也守同一個契約(最下面的 ``test_pid_adapter_*``)——非 DataFlash 檔 / 缺檔 / X 格式字元 都不會走到 ``mavlink_connection``,
    而且轉接器原始碼對 ``LogIndex`` 只用 ``open_dataflash``(AST)。
"""

from __future__ import annotations

import hashlib
import mmap
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core.dflog import LogIndex, NotDataFlash, is_dataflash_bin  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module, recording  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

TEXT_LOG = "FMT, 128, 89, FMT, BBnNZ, Type,Length,Name,Format,Columns\n"


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _fmt_msg(type_id: int, length: int, name: str, fmt: str, cols: str) -> bytes:
    return bytes([0xA3, 0x95, 0x80]) + struct.pack("<BB4s16s64s", type_id, length, name.encode(), fmt.encode(), cols.encode())


def _unsupported_format_log(path: Path) -> Path:
    """檔頭是正常 DataFlash(A3 95 80),但有一個訊息的格式字元 ``X`` 是 pymavlink 不支援的。"""
    b = _fmt_msg(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")
    b += _fmt_msg(129, 3 + 8 + 1, "ZZZ", "QX", "TimeUS,Bad")
    b += bytes([0xA3, 0x95, 129]) + struct.pack("<Qb", 1000, 5)
    path.write_bytes(b)
    return path


# ---------------------------------------------------------------- (a) 非 DataFlash 檔

@pytest.mark.parametrize("suffix", [".BIN", ".bin", ".log", ".txt", ".dat"])
def test_non_dataflash_file_is_refused_before_any_pymavlink_call(tmp_path, suffix, hardware_blocked):
    """文字 log(依副檔名也可能被當成 UDP / 序列埠 / 可執行檔):``open_dataflash`` 與 ``open(allow_fallback=False)`` 都在碰 pymavlink 之前丟 ``NotDataFlash``。"""
    p = tmp_path / f"x{suffix}"
    p.write_text(TEXT_LOG, encoding="utf-8")
    assert not is_dataflash_bin(p)
    with pytest.raises(NotDataFlash, match="不是 DataFlash"):
        LogIndex.open_dataflash(p)
    with pytest.raises(NotDataFlash, match="不是 DataFlash"):
        LogIndex.open(str(p), allow_fallback=False)
    assert hardware_blocked == []
    assert isinstance(NotDataFlash("x"), ValueError)               # 舊的 `pytest.raises(ValueError, match="不是 DataFlash")` 契約仍成立


@pytest.mark.parametrize("head", [b"", b"\xa3", b"\xa3\x95", b"\xa3\x95\x7f" + bytes(64), b"\x95\xa3\x80" + bytes(64), b"MZ" + bytes(64)],
                         ids=["empty", "one-byte", "two-bytes", "A3-95-7F", "swapped", "pe-header"])
def test_wrong_headers_are_refused_before_any_pymavlink_call(tmp_path, head, hardware_blocked):
    """檔頭不是 A3 95 80(含只有 A3 95 的二位元組檔頭——舊的 ``_is_binary_log`` 會放行)一律在 pymavlink 之前拒絕。"""
    p = tmp_path / "x.BIN"
    p.write_bytes(head)
    with pytest.raises(NotDataFlash):
        LogIndex.open_dataflash(p)
    assert hardware_blocked == []


def test_missing_file_raises_file_not_found_without_touching_pymavlink(tmp_path, hardware_blocked):
    """不存在的路徑(``mavlink_connection`` 會把它當序列埠去開)——先擋成 FileNotFoundError;目錄也一樣。"""
    for p in (tmp_path / "nope.BIN", tmp_path, tmp_path / "COM3", "udp:127.0.0.1:14550", "tcp:127.0.0.1:5760"):
        with pytest.raises(FileNotFoundError, match="找不到 Log"):
            LogIndex.open_dataflash(p)
    assert hardware_blocked == []


def test_default_open_of_a_text_log_does_reach_mavlink_connection(tmp_path, hardware_blocked):
    """對照組:預設(``allow_fallback=True``,GUI 的 ``load_bin`` 用)遇到文字 log 會走 ``mavutil.mavlink_connection``——guard 看得到,
    證明上面的『0 次』是 ``open_dataflash`` 的功勞,不是 guard 失效或測試寫錯。"""
    p = tmp_path / "x.log"
    p.write_text(TEXT_LOG, encoding="utf-8")
    with pytest.raises(RuntimeError, match="測試攔截"):
        LogIndex.open(str(p))
    assert hardware_blocked == ["mavutil.mavlink_connection"]
    hardware_blocked.clear()                                       # 故意呼叫的,不算違規


# ---------------------------------------------------------------- (b) 索引失敗不退回 mavlink_connection

def test_unsupported_format_char_is_reraised_not_retried_through_mavlink_connection(tmp_path, hardware_blocked):
    p = _unsupported_format_log(tmp_path / "x.BIN")
    assert is_dataflash_bin(p)
    for opener in (lambda: LogIndex.open_dataflash(p), lambda: LogIndex.open(str(p), allow_fallback=False)):
        with pytest.raises(Exception, match="Unsupported format char") as ei:
            opener()
        assert not isinstance(ei.value, NotDataFlash)              # 檔頭是對的;這是 pymavlink 的原例外
    assert hardware_blocked == []
    # 對照組:允許後備時,索引失敗會再去 mavutil.mavlink_connection 試一次(實測 1 次)
    with pytest.raises(RuntimeError, match="測試攔截"):
        LogIndex.open(str(p))
    assert hardware_blocked == ["mavutil.mavlink_connection"]
    hardware_blocked.clear()
    # 失敗之後檔案不能被鎖住(Windows 上沒關 handle / mmap 就改不了名也刪不掉)
    q = p.with_name("moved.BIN")
    p.rename(q)
    q.unlink()
    assert not q.exists()


def test_a_valid_log_opens_the_same_way_with_and_without_the_fallback_switch(tmp_path, hardware_blocked):
    """二進位快路徑的結果與預設 ``open`` 相同(``allow_fallback`` 只改失敗時的行為);``str`` 與 ``Path`` 都可以。"""
    p = dfsynth.make_flight(tmp_path / "f.BIN")
    a, b = LogIndex.open(str(p)), LogIndex.open_dataflash(p)
    assert sorted(a.messages()) == sorted(b.messages()) and "RATE" in b.messages()
    for name in ("RATE", "ATT", "PARM"):
        ta, tb = a.raw_table(name), b.raw_table(name)
        assert list(ta) == list(tb)
        for k in ta:
            assert np.array_equal(ta[k], tb[k], equal_nan=ta[k].dtype.kind == "f"), (name, k)
    assert b.path == str(p) and b.vehicle == a.vehicle
    assert hardware_blocked == []


@pytest.mark.parametrize("key", ["hero", "120"], ids=["hero-quadplane", "log120-copter"])
def test_real_logs_open_dataflash_equals_the_default_open_and_stays_read_only(key, hardware_blocked, audit_guard):
    """真實 log(Hero QuadPlane 20 MB、Copter 120 約 15 MB;檔案不在就略過,大小不符就失敗):``open_dataflash`` 與預設 ``open`` 的訊息集合與每個
    欄位位元相同;全程沒有禁用事件、沒有對 log 的寫入、每個 mmap 都是 ACCESS_READ;sha256 前後不變。"""
    p = real_logs.require(key)
    audit_guard.protect(p)
    before = _sha(p)
    a, b = LogIndex.open(str(p)), LogIndex.open_dataflash(p)
    assert sorted(a.messages()) == sorted(b.messages()) and len(b.messages()) > 20
    checked = 0
    for name in sorted(b.messages())[:12]:                          # 前 12 種訊息(含大量資料的 IMU / RATE / XKF*)全欄位比對
        ta, tb = a.raw_table(name), b.raw_table(name)
        assert list(ta) == list(tb), name
        for k in ta:
            assert np.array_equal(ta[k], tb[k], equal_nan=ta[k].dtype.kind == "f"), (name, k)
            checked += 1
    assert checked > 50
    assert audit_guard.mmaps and all(m == mmap.ACCESS_READ for m in audit_guard.mmap_accesses())
    assert audit_guard.writes == [] and audit_guard.forbidden == [] and hardware_blocked == []
    assert _sha(p) == before


# ---------------------------------------------------------------- (c) 全流程:無禁用事件、無寫入、mmap 唯讀

def test_open_dataflash_reads_only_and_maps_read_only(tmp_path, hardware_blocked, audit_guard):
    log = dfsynth.make_flight(tmp_path / "f.BIN")
    audit_guard.protect(log)
    before = _sha(log)
    ix = LogIndex.open_dataflash(log)
    assert ix.raw_table("RATE") is not None and ix.params()
    assert audit_guard.mmaps, "讀取器應該用 mmap 讀(沒有的話這個測試的前提變了)"
    assert all(a == mmap.ACCESS_READ for a in audit_guard.mmap_accesses()), audit_guard.mmaps
    assert audit_guard.writes == [] and audit_guard.forbidden == []
    assert _sha(log) == before
    assert hardware_blocked == []


def test_full_pipeline_under_guard_and_audit_never_writes_inputs_or_connects(tmp_path, hardware_blocked, audit_guard):
    """全部 7 個子指令(inventory、params、segments、rate、balance、yaw、compare)在 guard + 審計 hook 下:
    沒有禁用事件、沒有對任何輸入檔(log、.param、--against 的第二個輸入)的寫入式 open / 改名 / 刪除,每個 mmap 都是 ACCESS_READ。"""
    raw = tmp_path / "raw"
    raw.mkdir()
    log = dfsynth.make_flight(raw / "f.BIN")
    ylog = dfsynth.make_yaw_flight(raw / "y.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),))
    prm = raw / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    prm2 = tmp_path / "other.param"
    prm2.write_text("Q_A_RAT_RLL_P,0.15\n", encoding="utf-8")
    inputs = (log, ylog, prm, prm2)
    audit_guard.protect(*inputs)
    before = {p: _sha(p) for p in inputs}
    out = tmp_path / "derived"
    for cmd in (["inventory", str(raw)], ["params", str(prm), "--against", str(prm2)], ["segments", str(log)], ["rate", str(log)],
                ["balance", str(log)], ["yaw", str(ylog)]):
        assert main([*cmd, "--out", str(out / cmd[0])]) == 0
    assert main(["compare", str(out / "rate" / "rate.json"), str(out / "rate" / "rate.json"), "--out", str(out / "compare")]) == 0
    assert audit_guard.mmaps, "讀取器應該用 mmap 讀(沒有的話這個測試的前提變了)"
    assert all(a == mmap.ACCESS_READ for a in audit_guard.mmap_accesses()), audit_guard.mmaps
    assert audit_guard.writes == [] and audit_guard.forbidden == []
    assert {p: _sha(p) for p in inputs} == before
    assert hardware_blocked == []


# ---------------------------------------------------------------- (d) 審計守門自己會分類

def test_audit_guard_itself_works(tmp_path, audit_guard):
    """審計守門真的會分類:連線、外部行程、對受保護檔的寫入式 open / 改名 / 刪除、非唯讀 mmap(否則『沒事件』什麼都證明不了)。
    用 ``sys.audit`` 手動發事件(公開 API;零 I/O,所以不會被 pid_guard 的 monkeypatch 先攔下);
    『真的呼叫時直譯器會發這些事件』是 PEP 578 的契約,已在 Python 3.14 以真呼叫驗證過(socket.connect、subprocess.Popen、open 'ab'、os.remove/rename、mmap)。"""
    f = tmp_path / "in.bin"
    f.write_bytes(b"x")
    audit_guard.protect(f)
    sys.audit("socket.connect", None, ("127.0.0.1", 9))
    sys.audit("socket.bind", None, ("127.0.0.1", 0))
    sys.audit("subprocess.Popen", "x", ["x"], None, None)
    sys.audit("os.system", "x")
    sys.audit("os.spawn", 0, "x", [], None)
    sys.audit("os.exec", "x", [], None)
    sys.audit("webbrowser.open", "http://example.com")
    sys.audit("open", str(f), "ab", os.O_WRONLY | os.O_APPEND)
    sys.audit("open", str(f), "r+b", os.O_RDWR)
    sys.audit("open", str(f), None, os.O_WRONLY | os.O_CREAT)                  # os.open 形式(mode 是 None,看旗標)
    sys.audit("os.remove", str(f), -1)
    sys.audit("os.rename", str(f), str(tmp_path / "moved"), -1, -1)
    sys.audit("shutil.copyfile", str(tmp_path / "src"), str(f))                  # 目的地是受保護檔
    # 以下都不算違規
    sys.audit("open", str(f), "rb", os.O_RDONLY)                                 # 唯讀開檔
    sys.audit("open", str(tmp_path / "other.json"), "w", os.O_WRONLY | os.O_CREAT)   # 沒保護的輸出檔
    sys.audit("os.remove", str(tmp_path / "other.json"), -1)
    sys.audit("shutil.copyfile", str(f), str(tmp_path / "copy"))                 # 受保護檔當來源只是讀
    sys.audit("socket.gethostname")                                              # platform.system() 會呼叫
    sys.audit("winreg.OpenKey", 1, "Time Zones", 0, 1)                           # dateutil / matplotlib 讀時區
    sys.audit("socket.__new__", None, 2, 1, 0)
    sys.audit("mmap.__new__", 3, 300, mmap.ACCESS_READ, 0)
    sys.audit("mmap.__new__", 3, 300, mmap.ACCESS_WRITE, 0)
    kinds = [e for e, _ in audit_guard.forbidden]
    assert kinds == ["socket.connect", "socket.bind", "subprocess.Popen", "os.system", "os.spawn", "os.exec", "webbrowser.open"], kinds
    assert [w[1] for w in audit_guard.writes] == ["ab", "r+b", "None", "os.remove", "os.rename", "shutil.copyfile"], audit_guard.writes
    assert audit_guard.mmap_accesses() == [mmap.ACCESS_READ, mmap.ACCESS_WRITE]
    audit_guard.clear()                                                          # 故意觸發的,不算違規


def test_audit_records_are_nested_and_the_innermost_one_gets_the_events(audit_guard, module_audit):
    """``audit_module``(整個模組)與 ``audit_guard``(單一測試)疊在一起時,事件只送最內層;最內層關閉後外層恢復記錄。"""
    sys.audit("socket.connect", None, ("127.0.0.1", 9))
    assert [e for e, _ in audit_guard.forbidden] == ["socket.connect"] and module_audit.forbidden == []
    audit_guard.clear()
    with recording() as inner:
        sys.audit("os.system", "x")
    assert [e for e, _ in inner.forbidden] == ["os.system"] and audit_guard.forbidden == []
    sys.audit("os.system", "y")
    assert [e for e, _ in audit_guard.forbidden] == ["os.system"]
    audit_guard.clear()


# ---------------------------------------------------------------- (e) PID 轉接器層(pid_advisor.dflog.DataFlashLog)也守同一個契約

@pytest.mark.parametrize("suffix", [".BIN", ".bin", ".log", ".txt", ".dat"])
def test_pid_adapter_refuses_non_dataflash_files_without_touching_pymavlink(tmp_path, suffix, hardware_blocked):
    """``DataFlashLog(path)``(PID 的每個子指令都從這裡開檔):文字 log / 改了副檔名的檔案 → ValueError('不是 DataFlash …'),``mavlink_connection`` 0 次。"""
    from pid_advisor.dflog import DataFlashLog

    p = tmp_path / f"x{suffix}"
    p.write_text(TEXT_LOG, encoding="utf-8")
    with pytest.raises(ValueError, match="不是 DataFlash"):
        DataFlashLog(p)
    with pytest.raises(FileNotFoundError, match="找不到 Log"):
        DataFlashLog(tmp_path / "nope.BIN")
    assert hardware_blocked == []


def test_pid_adapter_reraises_an_unsupported_format_char_without_the_fallback(tmp_path, hardware_blocked):
    """含 pymavlink 不支援的格式字元 X:轉接器丟 pymavlink 的原例外(不是 NotDataFlash),``mavlink_connection`` 0 次,失敗後檔案不被鎖住。"""
    from pid_advisor.dflog import DataFlashLog

    p = _unsupported_format_log(tmp_path / "x.BIN")
    with pytest.raises(Exception, match="Unsupported format char") as ei:
        DataFlashLog(p)
    assert not isinstance(ei.value, NotDataFlash)
    assert hardware_blocked == []
    q = p.with_name("moved.BIN")
    p.rename(q)
    q.unlink()
    assert not q.exists()


def test_pid_adapter_opens_logindex_only_through_open_dataflash():
    """轉接器原始碼對 ``LogIndex`` 類別只准用 ``open_dataflash``(沒有 ``LogIndex.open`` / ``from_reader`` / ``from_tables``——它們有後備或繞過檔頭預檢)。"""
    import ast as _ast

    src = (Path(__file__).resolve().parents[1] / "pid_advisor" / "dflog.py").read_text(encoding="utf-8")
    used = {n.attr for n in _ast.walk(_ast.parse(src)) if isinstance(n, _ast.Attribute) and isinstance(n.value, _ast.Name) and n.value.id == "LogIndex"}
    assert used == {"open_dataflash"}, used
    assert "is_dataflash_bin(self.path)" in src                        # 轉接器自己也先預檢檔頭(open_dataflash 內還有第二道)


# ---------------------------------------------------------------- (f) 損毀 / 惡意輸入:要乾淨地失敗,不能卡死、不能無限吃記憶體

def _run_with_deadline(fn, seconds: float = 15.0) -> dict:
    """在背景執行緒跑 ``fn``;逾時就用非同步例外打斷那個執行緒並讓測試失敗。
    沒修好時 pymavlink 的索引迴圈永遠不結束、offsets 一路變長,所以不能直接在測試執行緒裡跑(會卡死整個 pytest)。
    回傳 ``{"ok": 結果}`` 或 ``{"err": 例外}``。"""
    import ctypes
    import threading

    box: dict = {}

    def target():
        try:
            box["ok"] = fn()
        except BaseException as e:  # noqa: BLE001 — 例外本身就是被檢查的結果
            box["err"] = e

    th = threading.Thread(target=target, daemon=True)
    th.start()
    th.join(seconds)
    if th.is_alive():
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(th.ident), ctypes.py_object(SystemExit))
        th.join(10)
        pytest.fail(f"{seconds:.0f} s 內沒有結束(索引迴圈卡死?)")
    return box


def _len0_log(path: Path, extra_types: bytes = b"", tail: bytes = bytes([0xA3, 0x95, 129]) + bytes(10)) -> Path:
    """FMT-of-FMT + (選用的正常型別)+ 宣告型別 129 的訊息長度為 0 + 之後真的出現該型別的訊息(審查實測 130 位元組就讓索引迴圈永遠不結束)。"""
    path.write_bytes(_fmt_msg(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns") + extra_types + _fmt_msg(129, 0, "ZZZ", "", "") + tail)
    return path


_HOSTILE_LEN0 = {
    "one-message": dict(),
    "many-messages": dict(tail=(bytes([0xA3, 0x95, 129]) + bytes(10)) * 10),
    "after-a-valid-type": dict(extra_types=_fmt_msg(130, 3 + 8 + 4, "AAA", "Qf", "TimeUS,V"),
                               tail=bytes([0xA3, 0x95, 130]) + bytes(12) + bytes([0xA3, 0x95, 129]) + bytes(10)),
    "message-header-only": dict(tail=bytes([0xA3, 0x95, 129])),
}


@pytest.mark.parametrize("variant", list(_HOSTILE_LEN0))
def test_fmt_length_zero_is_rejected_quickly_by_every_entry_point(tmp_path, variant, hardware_blocked):
    """FMT 宣告某型別的訊息長度為 0、之後真的出現該型別的訊息(一個損毀的位元組就夠):``ofs += 0`` 讓 pymavlink 的索引迴圈永遠不結束、
    offsets 無限變長——開檔永遠不回來並吃光記憶體。每個入口(``open_dataflash``、兩種 ``open`` 模式、PID 轉接器 ``DataFlashLog``)
    都必須立刻丟 ``CorruptDataFlash``(``ValueError`` 的子類別),預設的 ``open`` 也不退回 ``mavlink_connection``,失敗後檔案不被鎖住。"""
    from core.dflog import CorruptDataFlash
    from pid_advisor.dflog import DataFlashLog

    p = _len0_log(tmp_path / "x.BIN", **_HOSTILE_LEN0[variant])
    assert is_dataflash_bin(p)
    for label, opener in (("open_dataflash", lambda: LogIndex.open_dataflash(p)),
                          ("open(allow_fallback=False)", lambda: LogIndex.open(str(p), allow_fallback=False)),
                          ("open(預設,會退回後備)", lambda: LogIndex.open(str(p))),
                          ("DataFlashLog", lambda: DataFlashLog(p))):
        r = _run_with_deadline(opener)
        assert "ok" not in r, (label, "竟然開起來了")
        assert isinstance(r["err"], CorruptDataFlash) and isinstance(r["err"], ValueError), (label, r["err"])
        assert "長度為 0" in str(r["err"]), (label, str(r["err"]))
        assert hardware_blocked == [], label                      # 預設 open 也沒走到 mavlink_connection
    q = p.with_name("moved.BIN")
    p.rename(q)                                                   # 失敗後不鎖檔(Windows 上沒關 handle / mmap 就改不了名)
    q.unlink()


def test_fmt_length_zero_in_a_real_log_is_rejected_quickly(tmp_path, hardware_blocked):
    """真實 Hero log 只把 ATT 的 FMT 長度位元組(一個位元組)改成 0:以前開檔卡死並吃到數 GB,現在立刻 CorruptDataFlash。"""
    import re

    from core.dflog import CorruptDataFlash

    src = real_logs.require("hero")
    data = src.read_bytes()
    m = re.search(rb"\xa3\x95\x80.(.)ATT\x00", data, re.S)
    assert m is not None
    ba = bytearray(data)
    ba[m.start(1)] = 0
    p = tmp_path / "hero_att0.BIN"
    p.write_bytes(bytes(ba))
    r = _run_with_deadline(lambda: LogIndex.open_dataflash(p))
    assert isinstance(r.get("err"), CorruptDataFlash) and "ATT" in str(r["err"]), r
    assert hardware_blocked == []


@pytest.mark.parametrize("length", [1, 2, 3, 255])
def test_other_fmt_lengths_do_not_hang(tmp_path, length, hardware_blocked):
    """只有長度 0 會讓索引迴圈卡死;1、2、3、255 都在時限內結束(開得起來,或丟例外),且不走 ``mavlink_connection``。"""
    b = _fmt_msg(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns") + _fmt_msg(129, length, "ZZZ", "", "") + (bytes([0xA3, 0x95, 129]) + b"A" * 8) * 20
    p = tmp_path / f"len{length}.BIN"
    p.write_bytes(b)
    r = _run_with_deadline(lambda: LogIndex.open_dataflash(p))
    assert "ok" in r or isinstance(r["err"], Exception), r
    assert hardware_blocked == []


def test_hostile_files_finish_cleanly(tmp_path, hardware_blocked):
    """一批損毀 / 惡意的 DataFlash 檔案(截斷、隨機位元組、只有檔頭、FMT 定義不完整、重複的訊息標頭…):每一個都在時限內開得起來或乾淨地丟例外,
    不卡死、不走 ``mavlink_connection``(審查另外模糊測試 30 個隨機損毀檔也都乾淨失敗)。"""
    import random

    fmtfmt = _fmt_msg(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")
    rnd = random.Random(1)
    cases = {
        "head-only": b"\xa3\x95\x80",
        "head-two-bytes": b"\xa3\x95",
        "random-after-head": b"\xa3\x95\x80" + bytes(rnd.getrandbits(8) for _ in range(16384)),
        "fmt-then-random": fmtfmt + bytes(rnd.getrandbits(8) for _ in range(16384)),
        "repeated-headers": fmtfmt + _fmt_msg(129, 11, "TMO", "Q", "TimeUS") + (bytes([0xA3, 0x95, 129]) + bytes(8)) * 2000,
        "unknown-type-messages": fmtfmt + bytes([0xA3, 0x95, 0x7E]) * 100,
        "fmt-redefines-fmt-short": fmtfmt + _fmt_msg(128, 3, "FMT", "", "") + fmtfmt,
        "non-ascii-names": fmtfmt + b"\xa3\x95\x80" + b"\x81\x0c" + b"\xff\xfe\xfd\xfc" + b"\xff" * 80,
    }
    for cut in (4, 10, 40, 88, 89 + 10, 89 + 50):                 # 在 FMT 中間切斷
        cases[f"fmt-cut-at-{cut}"] = (fmtfmt + _fmt_msg(129, 11, "TMO", "Q", "TimeUS"))[:cut]
    for name, data in cases.items():
        p = tmp_path / f"{name}.BIN"
        p.write_bytes(data)
        r = _run_with_deadline(lambda p=p: LogIndex.open_dataflash(p))
        assert "ok" in r or isinstance(r["err"], Exception), (name, r)
        assert hardware_blocked == [], name


# ---------------------------------------------------------------- (g) 子行程逃逸:審計守門與 pid_guard 的第二輪補洞

def test_audit_guard_classifies_the_second_round_process_events(audit_guard):
    """審查證明:``ProcessPoolExecutor`` / ``multiprocessing`` 的 spawn 與直接呼叫 ``_winapi.CreateProcess`` 只發 ``_winapi.CreateProcess`` 這個事件
    (不發 ``subprocess.Popen``),原本的清單漏掉它,連 cmd.exe 被執行了守門也是綠的。現在這些都算禁用事件。"""
    sys.audit("_winapi.CreateProcess", None, "cmd.exe /c echo x", None, None, False, 0, None, None, None)
    sys.audit("multiprocessing.connection.Client", ("127.0.0.1", 1))
    sys.audit("pty.spawn", "x")
    sys.audit("os.fork")
    sys.audit("os.forkpty")
    sys.audit("os.posix_spawn", "x", [], None)
    sys.audit("_posixsubprocess.fork_exec", [], None)
    # 不算:Windows 檔案 / 登錄檔的讀取類事件
    sys.audit("_winapi.CreateFile", "x", 0, 0, 3, 0)
    kinds = [e for e, _ in audit_guard.forbidden]
    assert kinds == ["_winapi.CreateProcess", "multiprocessing.connection.Client", "pty.spawn", "os.fork", "os.forkpty", "os.posix_spawn",
                     "_posixsubprocess.fork_exec"], kinds
    audit_guard.clear()


def test_audit_write_tracking_classifies_writes_outside_the_declared_directories(tmp_path, audit_guard):
    """寫入範圍檢查自己會分類(否則下面『CLI 的寫入都在 --out 內』什麼都證明不了):受保護清單看不到的寫入——任何位置的寫入式 open、mkdir、rmtree、
    copytree、junction——只要不在宣告的目錄內就被抓到;目錄內、tempfile 探測檔、位元碼快取不算。"""
    out = tmp_path / "out"
    audit_guard.track_writes = True
    sys.audit("open", str(out / "a.json"), "w", os.O_WRONLY | os.O_CREAT)                      # 目錄內:OK
    sys.audit("os.mkdir", str(out / "sub"), 0o777, -1)                                         # 目錄內:OK
    sys.audit("open", str(tmp_path / "tmpab12cd34"), None, os.O_RDWR | os.O_CREAT)             # 探測檔(在 probe 目錄、名稱像 tempfile 的):OK
    sys.audit("open", str(tmp_path / "pkg" / "__pycache__" / "m.cpython-314.pyc"), "wb", os.O_WRONLY)   # 位元碼快取:OK
    sys.audit("open", str(out / "a.json"), "rb", os.O_RDONLY)                                  # 唯讀:不是寫入
    sys.audit("open", str(tmp_path), "w+", 0x8382)                                             # Python 3.14 的 NamedTemporaryFile 對 dir 本身發的 open:OK
    assert audit_guard.stray_writes([out], probe_dirs=[tmp_path]) == []
    # 以下都是『目錄外』的寫入
    sys.audit("open", str(tmp_path / "leak.md"), "w", os.O_WRONLY | os.O_CREAT)                # 目錄外的檔案(--out 的上一層)
    sys.audit("open", str(tmp_path / "tmpNOTAPROBE"), "w", os.O_WRONLY)                        # 名稱不像 tempfile 的
    sys.audit("open", str(tmp_path / "x" / "tmpab12cd34"), None, os.O_RDWR | os.O_CREAT)       # 像探測檔,但不在 probe 目錄
    sys.audit("open", str(out) + "_evil" + os.sep + "a.json", "w", os.O_WRONLY)                # 前綴相同但不是子目錄
    sys.audit("os.mkdir", str(tmp_path / "elsewhere"), 0o777, -1)
    sys.audit("shutil.rmtree", str(tmp_path / "raw"), -1)
    sys.audit("shutil.copytree", str(out), str(tmp_path / "copy"))
    sys.audit("os.rename", str(out / "a.json"), str(tmp_path / "moved.json"), -1, -1)          # 目的地在目錄外
    sys.audit("os.utime", str(tmp_path / "raw.BIN"), None, None, None, -1)
    stray = audit_guard.stray_writes([out], probe_dirs=[tmp_path])
    names = [(os.path.basename(p.rstrip(os.sep)).lower(), how) for p, how in stray]     # _norm 在 Windows 會轉小寫
    assert names == [("leak.md", "w"), ("tmpnotaprobe", "w"), ("tmpab12cd34", "flags=%#x" % (os.O_RDWR | os.O_CREAT)), ("a.json", "w"),
                     ("elsewhere", "os.mkdir"), ("raw", "shutil.rmtree"), ("copy", "shutil.copytree"), ("moved.json", "os.rename"),
                     ("raw.bin", "os.utime")], names
    audit_guard.clear()


def test_cli_writes_stay_inside_the_declared_out_directories(tmp_path, hardware_blocked, audit_guard):
    """7 個子指令在審計 hook 下**所有**寫入(不只是受保護的輸入檔)都落在各自宣告的 ``--out`` 目錄內:
    不在 log 旁邊、不在 --out 的上一層、不在工作目錄;唯一的例外是 CLI 在分析前確認 --out 可寫入的 ``tempfile`` 探測檔,它隨即消失(目錄清單驗證)。
    (以前只檢查原始目錄的內容與受保護的輸入檔,CLI 多寫一個檔案到 --out 的上兩層沒人發現。)"""
    raw = tmp_path / "raw"
    raw.mkdir()
    log = dfsynth.make_flight(raw / "f.BIN")
    ylog = dfsynth.make_yaw_flight(raw / "y.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),))
    prm = raw / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    prm2 = tmp_path / "other.param"
    prm2.write_text("Q_A_RAT_RLL_P,0.15\n", encoding="utf-8")
    audit_guard.protect(log, ylog, prm, prm2)
    out = tmp_path / "derived"
    audit_guard.track_writes = True
    for cmd in (["inventory", str(raw)], ["params", str(prm), "--against", str(prm2)], ["segments", str(log)], ["rate", str(log)],
                ["balance", str(log)], ["yaw", str(ylog)]):
        assert main([*cmd, "--out", str(out / cmd[0])]) == 0
    assert main(["compare", str(out / "rate" / "rate.json"), str(out / "rate" / "rate.json"), "--out", str(out / "compare")]) == 0
    audit_guard.track_writes = False
    stray = audit_guard.stray_writes([out], probe_dirs=[tmp_path, out])
    assert stray == [], f"--out 以外的寫入:{stray}"
    # 對照組:真的有寫入(7 個子指令各 .json + .md),而且全在各自的 --out 內
    out_n = os.path.normcase(os.path.abspath(out))
    in_out = sorted((os.path.basename(os.path.dirname(p)), os.path.splitext(p)[1]) for p, _ in audit_guard.written if os.path.dirname(os.path.dirname(p)) == out_n)
    assert in_out == sorted((c, ext) for c in ("inventory", "params", "segments", "rate", "balance", "yaw", "compare") for ext in (".json", ".md")), in_out
    # 探測檔沒有殘留:tmp_path 只有原始目錄、--against 檔與輸出根目錄;輸出根目錄只有 7 個子目錄
    assert sorted(x.name for x in tmp_path.iterdir()) == ["derived", "other.param", "raw"]
    assert sorted(x.name for x in out.iterdir()) == sorted(["inventory", "params", "segments", "rate", "balance", "yaw", "compare"])
    assert sorted(x.name for x in raw.iterdir()) == ["a.param", "f.BIN", "y.BIN"]
    assert audit_guard.writes == [] and audit_guard.forbidden == [] and hardware_blocked == []
