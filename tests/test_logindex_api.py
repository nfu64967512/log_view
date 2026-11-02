"""LogIndex 的結構化加法 API 驗證(不需 PyQt6):python tests/test_logindex_api.py

共用讀取器(計畫 Stage 2a)新增的公開存取:schema() / column() / sha256() / file_size / is_bin_backed,
以及 _Fmt.type_id、_BinStore.undecodable / raw_counts。逐項驗證:

- schema() 與該 log 自己的 FMT 列一致(合成、範例 .bin、有真實 log 時 Hero 與 120),count == len(raw_table(name)["t"])
- 竄改 FMT 長度 → ok=False + 與舊 PID 讀取器相同的說明;messages()/raw_table()/raw_positions() 的既有行為(隱藏、歸零)不變
- 檔尾被截斷的合成 log:raw_count == count + 1,未截斷的 log(含 Hero)兩者相等
- sha256() == hashlib 對檔案;惰性、快取、多執行緒只算一次;載入後檔案被改,sha256 仍是「被解碼的位元組」的雜湊
- column():uint64 的 TimeUS、與 raw_table 位元相同、唯讀、錯誤用 KeyError
- 記憶體表格(from_tables)索引:is_bin_backed False、sha256 None、schema 仍可用
- 開檔後 pymavlink 的 offsets(上千萬個 Python int 的 list)要自己清掉,不等循環垃圾回收(同一行程反覆開檔不會疊加記憶體)
- 損毀 FMT(宣告某型別的訊息長度為 0)必須立刻 CorruptDataFlash,不能讓 pymavlink 的索引迴圈永遠不結束(子行程 + 時間 / 記憶體上限監看,所有開檔入口都驗)
- raw_positions() 唯讀(誤寫會讓之後所有解碼讀錯位置);column() 對 'a'(int16[32])欄回 (n, 32) 而不是丟 ValueError
真實 log 缺檔就略過該項(大小不符則視為錯誤)。
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import os
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

from core import dflog  # noqa: E402
from core.dflog import LogIndex, MsgSchema  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_logmutate as mutate  # noqa: E402
from tests import real_logs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = [os.path.join(ROOT, "output", "sample_sim.bin"), os.path.join(ROOT, "output", "sample_multi_flight.bin")]
_META = {"FMT", "FMTU", "UNIT", "MULT"}


def _open(path: str) -> LogIndex:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):   # pymavlink 對損毀檔會印 "bad header"
        return LogIndex.open_dataflash(path)


def _flight(d: str) -> str:
    return str(dfsynth.make_flight(Path(d) / "flight.BIN"))


def _write(d: str, name: str, data: bytes) -> str:
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


def _fmt_rows(ix: LogIndex) -> dict[str, tuple[int, int, str, list[str]]]:
    """該 log 自己的 FMT 列:{名稱: (Type, Length, Format, [欄位])};同名重複定義取最後一筆(同 pymavlink)。"""
    t = ix.raw_table("FMT")
    assert t is not None
    out = {}
    for ty, ln, nm, fm, cols in zip(t["Type"], t["Length"], t["Name"], t["Format"], t["Columns"]):
        out[str(nm)] = (int(ty), int(ln), str(fm), str(cols).split(","))
    return out


# ---------------- schema ----------------

def _check_schema(ix: LogIndex, label: str, allow_truncated: bool = False, deep: bool = True) -> int:
    """deep=False(382 MB 的 log 124):count 只對幾個大訊息核對 raw_table(整張解碼要好幾 GB),其餘項目照全部核對。"""
    sc = ix.schema()
    assert isinstance(sc, dict) and sc, label
    rows = _fmt_rows(ix)
    for name, (ty, ln, fm, cols) in rows.items():
        s = sc[name]
        assert isinstance(s, MsgSchema) and s.name == name, (label, name)
        assert (s.type_id, s.length, s.fmt) == (ty, ln, fm), (label, name, s, (ty, ln, fm))
        assert list(s.columns) == cols and s.columns[0] == "TimeUS" or "TimeUS" not in cols, (label, name)
        assert s.ok and s.problem == "", (label, name, s.problem)
        if deep or name in ("RATE", "CTUN", "PIDR", "ATT", "MODE", "PARM", "ARM"):
            tb = ix.raw_table(name)
            assert s.count == (0 if tb is None else len(tb["t"])), (label, name, s.count)
        if allow_truncated:      # SD 卡 log:檔尾可能多一筆不完整的
            assert s.raw_count - s.count in (0, 1), (label, name, s.raw_count, s.count)
        else:
            assert s.raw_count == s.count, (label, name, s.raw_count, s.count)
    assert set(rows) <= set(sc), label
    # FMT / FMTU / UNIT / MULT 在 schema() 看得到;messages() 照舊隱藏它們
    assert _META & set(sc) and not (_META & set(ix.messages())), label
    # messages() 列的正是 schema() 裡有資料的(去掉描述格式用的四種)
    assert set(ix.messages()) == {n for n, s in sc.items() if s.count > 0} - _META, label
    # 順序 = FMT 在檔案裡第一次出現的順序(同 pymavlink 的 id_to_name);單一查詢與整張表一致
    t = ix.raw_table("FMT")
    first_seen = list(dict.fromkeys(str(n) for n in t["Name"]))
    assert list(sc) == first_seen, label
    some = next(iter(sc))
    assert ix.schema(some) == sc[some] and ix.schema("NOPE_X") is None
    return len(sc)


def test_schema_matches_the_logs_own_fmt():
    n = {}
    with tempfile.TemporaryDirectory() as d:
        n["synth flight"] = _check_schema(_open(_flight(d)), "synth flight")
        v2 = str(dfsynth.make_flight(Path(d) / "v2.BIN", vibe_instances=2, alt_m=1.5, alt_to_m=6.0, idle_s=2.0))
        n["synth vibe2"] = _check_schema(_open(v2), "synth vibe2")
    for p in SAMPLES:
        if os.path.exists(p):
            n[os.path.basename(p)] = _check_schema(_open(p), p)
    for key in ("hero", "120", "124"):
        if real_logs.present(key) and not real_logs.problems(key):
            n[f"real {key}"] = _check_schema(_open(str(real_logs.get(key).path)), key, allow_truncated=key != "hero", deep=key != "124")
    assert len(n) >= 2
    print("  schema 與 FMT 一致:" + "、".join(f"{k} {v} 種" for k, v in n.items()))


def test_schema_is_frozen_and_cached():
    with tempfile.TemporaryDirectory() as d:
        ix = _open(_flight(d))
        s = ix.schema("RATE")
        try:
            s.count = 5  # type: ignore[misc]
        except Exception:  # noqa: BLE001  frozen dataclass:FrozenInstanceError
            pass
        else:
            raise AssertionError("MsgSchema 應是 frozen")
        assert ix.schema("RATE") is ix.schema("RATE")
        a, b = ix.schema(), ix.schema()
        assert a == b and a is not b            # 每次給新 dict,不讓呼叫端改到快取
        a.pop("RATE")
        assert "RATE" in ix.schema()
    print("  MsgSchema frozen;schema() 快取,整張表每次回新 dict")


def test_corrupt_fmt_is_visible_in_schema_and_hidden_where_it_was():
    with tempfile.TemporaryDirectory() as d:
        clean = _open(_flight(d))
        n_rate = clean.schema("RATE").count
        names_clean = set(clean.messages())
        bad_p = _write(d, "fmt_len_bad.BIN", mutate.variants(open(os.path.join(d, "flight.BIN"), "rb").read())["fmt_len_bad"])
        ix = _open(bad_p)
        s = ix.schema("RATE")
        assert s.ok is False
        assert s.problem == "RATE：FMT 長度 65 與格式 'Qfffffffffffff' 推得的 63 不符", s.problem     # 全形冒號,與舊 PID 讀取器同字
        # raw_count:pymavlink 依錯誤的長度索引到的筆數(同步已亂,不等於乾淨 log 的筆數),但 > 0 ——舊讀取器靠這個大聲失敗
        assert s.count == 0 and s.raw_count > 0 and s.type_id == clean.schema("RATE").type_id and s.length == clean.schema("RATE").length + 2
        assert s.columns == clean.schema("RATE").columns
        # 既有行為不變:messages() 隱藏、raw_table / raw_positions 為 None、其他訊息不受影響
        assert "RATE" not in ix.messages() and ix.raw_table("RATE") is None and ix.raw_positions("RATE") is None
        assert set(ix.messages()) == names_clean - {"RATE"}
        assert ix.has("RATE") is False
        try:
            ix.column("RATE", "R")
        except KeyError:
            pass
        else:
            raise AssertionError("不可解碼的訊息 column() 應丟 KeyError")
        ok_others = [x for x in ix.schema().values() if x.name != "RATE"]
        assert all(x.ok and x.problem == "" for x in ok_others)
        assert ix._store.undecodable == {"RATE": (s.problem, s.raw_count)}    # 獨立 map;offsets 歸零的行為沒動
        assert ix._store.offsets["RATE"].size == 0
    print(f"  RATE 的 FMT 長度被改 → schema ok=False、說明文字同舊讀取器、raw_count={s.raw_count}(乾淨 log 是 {n_rate});messages()/raw_table 照舊隱藏")


def test_truncated_tail_raw_count():
    with tempfile.TemporaryDirectory() as d:
        base = _flight(d)
        data = open(base, "rb").read()
        clean = _open(base)
        v = mutate.variants(data)
        p = _write(d, "trunc_tail.BIN", v["trunc_tail"])
        ix = _open(p)
        diff = [(s.name, s.count, s.raw_count) for s in ix.schema().values() if s.raw_count != s.count]
        assert len(diff) == 1 and diff[0][2] == diff[0][1] + 1, diff        # 最後 5 個位元組只截壞檔尾那一筆
        name = diff[0][0]
        assert diff[0][1] == clean.schema(name).count - 1
        assert len(ix.raw_table(name)["t"]) == diff[0][1]                  # count 就是實際可讀的筆數
        assert not [s for s in clean.schema().values() if s.raw_count != s.count]
        # 從中段切斷:同樣只影響被切到的那一筆
        ix2 = _open(_write(d, "trunc_mid.BIN", v["trunc_mid"]))
        d2 = [(s.name, s.count, s.raw_count) for s in ix2.schema().values() if s.raw_count != s.count]
        assert len(d2) == 1 and d2[0][2] == d2[0][1] + 1, d2
    for key in ("hero", "120"):
        if real_logs.present(key) and not real_logs.problems(key):
            r = _open(str(real_logs.get(key).path))
            t = [(s.name, s.count, s.raw_count) for s in r.schema().values() if s.raw_count != s.count]
            if key == "hero":
                assert t == [], t                                        # Hero 檔尾完整:兩者相等
            else:
                assert len(t) == 1 and t[0][2] == t[0][1] + 1, t         # SD 卡 log:檔尾那一筆不完整(120 的 PIDY)
                print(f"  真實 log 120:{t[0][0]} count={t[0][1]} raw_count={t[0][2]}")
    print(f"  截斷檔尾:{name} 的 raw_count == count + 1,其餘相等;完整的 log 全部相等")


# ---------------- sha256 / file_size / is_bin_backed ----------------

def test_sha256_is_the_hash_of_the_decoded_bytes():
    with tempfile.TemporaryDirectory() as d:
        p = _flight(d)
        want = hashlib.sha256(open(p, "rb").read()).hexdigest()
        ix = _open(p)
        assert ix.is_bin_backed is True and ix.file_size == os.path.getsize(p)
        h = ix.sha256()
        assert h == want and ix.sha256() is h                     # 惰性 + 快取(同一個物件)
        # 多執行緒同時第一次呼叫:結果一致
        ix2 = _open(p)
        got: list[str | None] = []
        ths = [threading.Thread(target=lambda: got.append(ix2.sha256())) for _ in range(16)]
        [t.start() for t in ths]
        [t.join() for t in ths]
        assert got == [want] * 16, got
        # 載入之後檔案被附加:sha256() 仍是「被解碼的位元組」的雜湊(與磁碟新內容不同 → 呼叫端據此判斷檔案被改過)
        ix3 = _open(p)
        with open(p, "ab") as f:
            f.write(b"\x00")
        assert ix3.sha256() == want
        assert hashlib.sha256(open(p, "rb").read()).hexdigest() != want
        assert ix3.file_size == os.path.getsize(p) - 1
    for key in ("hero",):
        if real_logs.present(key) and not real_logs.problems(key):
            r = real_logs.get(key)
            assert _open(str(r.path)).sha256() == r.sha256
            print(f"  真實 log {key}:sha256() == 釘選的 {r.sha256[:12]}")
    print("  sha256() == hashlib;惰性快取;16 執行緒一致;載入後檔案被改仍回傳載入當時的雜湊")


def test_in_memory_tables_index():
    t = np.arange(0, 10, 0.1)
    ix = LogIndex.from_tables({"ATT": {"t": t, "Roll": np.sin(t), "Pitch": np.cos(t)}})
    assert ix.is_bin_backed is False and ix.file_size == 0 and ix.sha256() is None
    s = ix.schema("ATT")
    assert s.count == t.size == s.raw_count and s.ok and s.fmt == "" and s.type_id == -1 and "Roll" in s.columns
    assert list(ix.schema()) == ["ATT"]
    assert np.array_equal(ix.column("ATT", "Roll"), np.sin(t))
    for bad in (("ATT", "TimeUS"), ("NOPE", "Roll")):
        try:
            ix.column(*bad)
        except KeyError:
            pass
        else:
            raise AssertionError(bad)
    print("  from_tables 索引:is_bin_backed False、file_size 0、sha256 None;schema/column 仍可用")


# ---------------- column ----------------

def test_column_is_file_order_readonly_and_matches_raw_table():
    with tempfile.TemporaryDirectory() as d:
        base = _flight(d)
        v = mutate.variants(open(base, "rb").read())
        for label, path in (("flight", base), ("t_nonmono", _write(d, "t_nonmono.BIN", v["t_nonmono"]))):
            ix = _open(path)
            for name in ("RATE", "QTUN", "VIBE", "XKF4"):
                s = ix.schema(name)
                tb = ix.raw_table(name)
                us = ix.column(name, "TimeUS")
                assert us.dtype == np.uint64 and us.shape == (s.count,) and not us.flags.writeable, (label, name)
                assert np.array_equal(us.astype(np.float64) * 1e-6, tb["t"]), (label, name)        # 與 raw_table 的 t 位元相同
                assert ix.column(name, "TimeUS") is not us                                         # 不快取:每次新解一欄
                for c in s.columns[1:]:
                    col = ix.column(name, c)
                    assert col.dtype == tb[c].dtype and np.array_equal(col, tb[c], equal_nan=col.dtype.kind == "f"), (label, name, c)
                    assert not col.flags.writeable
            if label == "t_nonmono":
                assert not np.all(np.diff(ix.column("RATE", "TimeUS").astype(np.int64)) >= 0)      # 倒退的時間戳照原順序,沒有排序
        ix = _open(base)
        for bad in (("RATE", "Nope"), ("NOPE", "R"), ("FMT", "Nope")):
            try:
                ix.column(*bad)
            except KeyError:
                pass
            else:
                raise AssertionError(bad)
        inst = ix.schema("VIBE").columns[ix.schema("VIBE").columns.index("IMU")]
        assert inst == "IMU" and ix.column("VIBE", "IMU").dtype.kind == "u"
    print("  column():uint64 TimeUS、與 raw_table 位元相同、檔案順序(倒退的時間不排序)、唯讀、錯誤用 KeyError")


def _live_index_readers() -> list:
    import gc
    from pymavlink import DFReader
    return [o for o in gc.get_objects() if isinstance(o, DFReader.DFReader_binary)]


def test_open_does_not_keep_the_pymavlink_offsets_alive():
    """開檔後 pymavlink 的 offsets(幾百萬個 Python int 的 list)不能繼續佔著記憶體:DFReader 有參照循環,reader 物件要等循環垃圾回收,
    所以 open 要自己清掉 offsets——否則同一行程反覆開檔(PID 七個子命令、121 的 11 步黃金重跑)會一份份疊加(實測 8.2 GB vs 清掉後 3.2 GB)。
    對照組:改回只關檔不清 offsets,殘留的 reader 就帶著 offsets。"""
    import gc
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        p = _flight(d)
        gc.collect()
        gc.disable()
        try:
            ix = _open(p)
            assert ix.raw_table("RATE") is not None
            assert all(sum(len(x) for x in r.offsets) == 0 for r in _live_index_readers())
            gc.collect()
            orig = dflog._release_reader
            dflog._release_reader = lambda m: m.close()            # 舊行為:只關檔
            try:
                _open(p)
                kept = [r for r in _live_index_readers() if sum(len(x) for x in r.offsets) > 0]
                assert kept, "對照組沒有殘留 offsets——這個測試的前提(DFReader 的參照循環)變了"
            finally:
                dflog._release_reader = orig
        finally:
            gc.enable()
            gc.collect()
    print("  開檔後 reader 的 offsets 已清空(不等垃圾回收);對照組(只關檔)確實會殘留")


def test_existing_behaviour_unchanged_by_the_additions():
    """加法 API 不改既有行為:allow_fallback / names / count / table 在合成與範例 log 上仍和 DFReader 路徑一致。"""
    with tempfile.TemporaryDirectory() as d:
        ix = _open(_flight(d))
        assert ix.vehicle in ("plane", "unknown") or ix.vehicle
        for name in ix.messages():
            assert ix.messages()[name].count == ix.schema(name).count
            assert ix.table(name)["t"].size <= ix.schema(name).count        # table() 只留最低 instance、依時間排序
    for p in SAMPLES:
        if os.path.exists(p):
            a, b = LogIndex.open(p), LogIndex.open_dataflash(p)
            assert set(a.messages()) == set(b.messages()) and a.sha256() == b.sha256() == hashlib.sha256(open(p, "rb").read()).hexdigest()
    print("  messages().count == schema().count;開檔路徑(open / open_dataflash)的索引與 sha256 相同")


# ---------------- 損毀 FMT:訊息長度 0 不能讓索引迴圈卡死 ----------------

def _fmt_msg(type_id: int, length: int, name: str, fmt: str, cols: str) -> bytes:
    import struct
    return bytes([0xA3, 0x95, 0x80]) + struct.pack("<BB4s16s64s", type_id, length, name.encode(), fmt.encode(), cols.encode())


_FMT_OF_FMT = _fmt_msg(0x80, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")


def _len0_log(d: str, name: str = "len0_msg.BIN", n_msgs: int = 1) -> str:
    """FMT-of-FMT + 宣告型別 0x81 長度 0 + 之後真的出現該型別的訊息(審查實測:130 位元組就讓 pymavlink 的索引迴圈永遠不結束、RSS 一路長)。"""
    return _write(d, name, _FMT_OF_FMT + _fmt_msg(0x81, 0, "ZZZ", "", "") + (bytes([0xA3, 0x95, 0x81]) + bytes(10)) * n_msgs)


def _zero_fmt_length(data: bytes, name: str) -> bytes:
    """把 log 自己某個型別的 FMT 長度位元組改成 0(其餘一個位元組都不動)。"""
    import re
    m = re.search(rb"\xa3\x95\x80.(.)" + re.escape(name.encode()) + rb"\x00", data, re.S)      # A3 95 80, Type, Length, Name(4 位元組)
    if m is None:
        raise AssertionError(f"找不到 {name} 的 FMT")
    ba = bytearray(data)
    ba[m.start(1)] = 0
    return bytes(ba)


_WATCH_CHILD = r'''
import json, sys
sys.path.insert(0, %r)
from pymavlink import mavutil
calls = []
def _spy(*a, **k):
    calls.append(a)
    raise RuntimeError("spy: mavlink_connection")
mavutil.mavlink_connection = _spy
from core import logio
from core.dflog import LogIndex
from pid_advisor.dflog import DataFlashLog
path = sys.argv[1]
entries = {
    "open_dataflash": lambda: LogIndex.open_dataflash(path),
    "open_no_fallback": lambda: LogIndex.open(path, allow_fallback=False),
    "open_default": lambda: LogIndex.open(path),
    "pid_adapter": lambda: DataFlashLog(path),
    "gui_load_bin": lambda: logio.load_bin(path),
}
for name, fn in entries.items():
    n0 = len(calls)
    try:
        fn()
        res = ("OPENED", "")
    except Exception as e:
        res = (type(e).__name__, str(e)[:160])
    print(json.dumps({"entry": name, "exc": res[0], "msg": res[1], "mavlink_connection": len(calls) - n0}, ensure_ascii=False), flush=True)
''' % ROOT


def _watched_open(path: str, seconds: float = 30.0, cap_mb: int = 1500) -> tuple[list[dict], float, float, str | None]:
    """在子行程裡用所有開檔入口各開一次;父行程監看時間與記憶體,超過就殺掉(沒修好時索引迴圈永遠不結束、記憶體無限長)。
    回傳 (每個入口的結果, 耗時秒, 峰值 RSS MB, 被殺的原因或 None)。"""
    import json
    import subprocess
    import time

    try:
        import psutil
    except ImportError:          # requirements.txt 沒有 psutil:沒裝就只剩時間上限(沒修好時 30 s 內約長到 1 GB,可接受)
        psutil = None
    t0 = time.time()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", _WATCH_CHILD, path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         text=True, encoding="utf-8", errors="replace", env=env)
    ps = psutil.Process(p.pid) if psutil is not None else None
    peak, killed = 0.0, None
    while p.poll() is None:
        if ps is not None:
            try:
                peak = max(peak, ps.memory_info().rss / 1e6)
            except psutil.Error:
                pass
        if peak > cap_mb:
            killed = f"記憶體超過 {cap_mb} MB"
            p.kill()
            break
        if time.time() - t0 > seconds:
            killed = f"逾時 {seconds:.0f} s"
            p.kill()
            break
        time.sleep(0.05)
    out, _ = p.communicate()
    rows = [json.loads(x) for x in out.splitlines() if x.startswith("{")]
    return rows, time.time() - t0, peak, killed


def test_fmt_length_zero_fails_fast_instead_of_hanging():
    """宣告訊息長度 0 的 FMT(之後真的有該型別的訊息)以前會讓 pymavlink 的索引迴圈永遠不結束、offsets 無限變長。
    現在每個開檔入口(open_dataflash / open 兩種模式 / PID 轉接器 / GUI load_bin)都立刻丟 CorruptDataFlash(ValueError 的子類別),
    而且不退回 mavlink_connection(它的索引器會同樣卡死)。三個檔案:最小的 FMT 檔、重複多筆、真實 Hero 只改 ATT 的 FMT 長度位元組。"""
    cases = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        cases.append(("最小檔", _len0_log(d)))
        cases.append(("多筆訊息", _len0_log(d, "many.BIN", n_msgs=10)))
        if real_logs.present("hero") and not real_logs.problems("hero"):
            cases.append(("Hero 的 ATT 長度改 0", _write(d, "hero_att0.BIN", _zero_fmt_length(open(str(real_logs.get("hero").path), "rb").read(), "ATT"))))
        for label, path in cases:
            rows, secs, peak, killed = _watched_open(path)
            assert killed is None, f"{label}:{killed}(索引迴圈沒有結束)"
            assert [r["entry"] for r in rows] == ["open_dataflash", "open_no_fallback", "open_default", "pid_adapter", "gui_load_bin"], rows
            for r in rows:
                assert r["exc"] == "CorruptDataFlash" and "長度為 0" in r["msg"], (label, r)
                assert r["mavlink_connection"] == 0, (label, r)
            assert secs < 30 and peak < 600, (label, secs, peak)          # peak 在沒有 psutil 時是 0
            print(f"  {label}:5 個入口都在 {secs:.1f} s 內丟 CorruptDataFlash(峰值 {peak:.0f} MB),mavlink_connection 0 次")
    assert issubclass(dflog.CorruptDataFlash, ValueError)


def test_other_fmt_lengths_keep_their_old_behaviour():
    """只擋長度 0:長度 1、2(比 3 位元組標頭還短)索引器照樣前進,仍由 schema() 標成 ok=False 並說明;長度 3(空格式)與 255 正常開檔。"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        for ln in (1, 2):
            p = _write(d, f"len{ln}.BIN", _FMT_OF_FMT + _fmt_msg(0x81, ln, "ZZZ", "", "") + bytes([0xA3, 0x95, 0x81]) * 10)
            s = _open(p).schema("ZZZ")
            assert s.ok is False and s.length == ln and "FMT 長度" in s.problem, s
        p3 = _write(d, "len3.BIN", _FMT_OF_FMT + _fmt_msg(0x81, 3, "ZZZ", "", "") + bytes([0xA3, 0x95, 0x81]) * 1000)
        s3 = _open(p3).schema("ZZZ")
        assert s3.ok and s3.raw_count >= 999, s3                      # pymavlink 的迴圈條件 ofs+3 < 檔長:恰好在檔尾、沒有內容的最後一筆不算
        p255 = _write(d, "len255.BIN", _FMT_OF_FMT + _fmt_msg(0x81, 255, "BIG", "ZZZ", "A,B,C") + (bytes([0xA3, 0x95, 0x81]) + b"A" * 252) * 20)
        s255 = _open(p255).schema("BIG")
        assert s255.ok is False and s255.raw_count == 20, s255        # 3 個 Z 只有 192 位元組,和 255 不符:仍是舊的 ok=False
        # 長度 0 但該型別之後沒有訊息:FMT 宣告本身就不合法,同樣拒絕(不論有沒有出現)
        p0 = _write(d, "len0_unused.BIN", _FMT_OF_FMT + _fmt_msg(0x81, 0, "ZZZ", "", ""))
        try:
            _open(p0)
        except dflog.CorruptDataFlash:
            pass
        else:
            raise AssertionError("長度 0 的 FMT 宣告應被拒絕")
    print("  長度 1/2 → ok=False 照舊;長度 3 與 255 照舊;長度 0 → CorruptDataFlash")


def test_fast_indexer_is_routed_through_the_checked_python_indexer():
    """pymavlink 在 C 版索引器(dfindexer)可用時會改呼叫 init_arrays_fast——我們的 reader 一律把它導向受檢查的純 Python 索引,
    所以長度 0 的檢查不會被繞過。這台機器沒有 dfindexer,測試把 ``available`` 暫時設成 True 來證明導向有效(沒導向時會是 AttributeError)。"""
    from pymavlink import DFReader
    saved_env = os.environ.pop("PYMAVLINK_FAST_INDEX", None)
    saved = DFReader.dfindexer.available
    DFReader.dfindexer.available = True
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            ix = _open(_flight(d))
            assert ix.schema("RATE").count > 0 and ix.schema("RATE").ok
            try:
                _open(_len0_log(d))
            except dflog.CorruptDataFlash:
                pass
            else:
                raise AssertionError("fast 模式下長度 0 沒被拒絕")
    finally:
        DFReader.dfindexer.available = saved
        if saved_env is not None:
            os.environ["PYMAVLINK_FAST_INDEX"] = saved_env
    print("  dfindexer 視為可用時:正常 log 照常開、長度 0 照樣被拒絕(init_arrays_fast 已導向受檢查的索引)")


# ---------------- raw_positions 唯讀 / 'a' 欄 ----------------

def test_raw_positions_is_read_only_and_cannot_corrupt_later_decodes():
    """raw_positions 回的是 store 自己的位移陣列:可寫的話,誤寫一個元素就讓之後所有解碼悄悄讀錯位置(審查實測 Hero 的 ATT.TimeUS 前 3 筆被換掉)。"""
    def check(ix: LogIndex, name: str, label: str) -> None:
        pos = ix.raw_positions(name)
        assert pos is not None and pos.size >= 6 and not pos.flags.writeable, (label, name)
        before = ix.column(name, "TimeUS").copy()
        try:
            pos[:3] = pos[3:6]
        except ValueError:
            pass
        else:
            raise AssertionError(f"{label}:raw_positions 可寫")
        assert np.array_equal(ix.column(name, "TimeUS"), before), label
        assert not ix._store.positions(name).flags.writeable, label
        assert ix.raw_positions(name) is not None and np.array_equal(ix.raw_positions(name), ix._store.positions(name))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        check(_open(_flight(d)), "ATT", "合成")
    mem = LogIndex.from_tables({"ATT": {"t": np.arange(8.0), "Roll": np.zeros(8)}})
    assert not mem.raw_positions("ATT").flags.writeable                       # 記憶體表格索引也一樣
    if real_logs.present("hero") and not real_logs.problems("hero"):
        check(_open(str(real_logs.get("hero").path)), "ATT", "Hero")
    print("  raw_positions 唯讀(合成、記憶體表格、Hero);嘗試覆寫丟 ValueError 且之後的解碼不變")


def test_column_of_an_int16_array_field():
    """'a'(int16[32])欄:column() 以前丟 ValueError(numpy 不能 view 成子陣列 dtype),現在回 (n, 32) int16,與 raw_table 位元相同、唯讀。"""
    import struct
    rows = [list(range(i, i + 32)) for i in (0, 100, -300)]
    msgs = b"".join(bytes([0xA3, 0x95, 0x81]) + struct.pack("<Q32h", 1000 * (k + 1), *r) for k, r in enumerate(rows))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        ix = _open(_write(d, "arr.BIN", _FMT_OF_FMT + _fmt_msg(0x81, 3 + 8 + 64, "ARR", "Qa", "TimeUS,Arr") + msgs))
        c = ix.column("ARR", "Arr")
        assert c.shape == (3, 32) and c.dtype == np.int16 and not c.flags.writeable
        assert np.array_equal(c, np.asarray(rows, np.int16))
        assert np.array_equal(c, ix.raw_table("ARR")["Arr"])
        assert ix.column("ARR", "TimeUS").tolist() == [1000, 2000, 3000]
    if real_logs.present("120") and not real_logs.problems("120"):
        r = _open(str(real_logs.get("120").path))
        sc = r.schema("ISBD")
        assert sc is not None and sc.count > 0
        a = r.column("ISBD", "x")
        assert a.ndim == 2 and a.shape == (sc.count, 32) and np.array_equal(a, r.raw_table("ISBD")["x"])
    print("  'a' 欄 column() = (n, 32) int16,與 raw_table 位元相同(合成;有 120 時再對 ISBD.x)")


def main():
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    failed = 0
    for fn in tests:
        print(f"\n[{fn.__name__}]")
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  !! 失敗:{type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
    print(f"\n{'=' * 60}\n{len(tests) - failed}/{len(tests)} 通過")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
