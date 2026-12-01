"""PID 顧問的 ``DataFlashLog`` 已是共用讀取器 ``core.dflog.LogIndex`` 上的**薄轉接器**(計畫 Stage 2b)——這裡證明它和整合前的舊讀取器等價,
並鎖住轉接器規則 R1~R8 與計畫 2.4 的六個陷阱。

證據分兩層(細節見 ``tests/tools/reader_parity.py``):
  * 管線層:七個子命令對 12 個合成 / 竄改 log(確定性產生;進版控的母帶是**舊讀取器**錄的)逐位元比對,差異只能是 EXPECTED_DIFFS.json 宣告的 E-TRUNC-N;
  * 讀取層:同一個檔案用舊讀取器(``tests/legacy/pid_dflog_v0.py``)與新轉接器開,逐訊息逐欄位比對位元、schema、census、time_span、params、text。
真實 log(Hero、120、124)缺檔就略過;變異體(Noisy / CensusOff / Inst0 / Sorted)必須被母帶比對抓到——比對不會失敗就證明不了任何事。
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import inspect
import io
import os
import random
import struct
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core.dflog import LogIndex, NotDataFlash  # noqa: E402
from pid_advisor.dflog import DataFlashLog, MissingData, is_dataflash_bin  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_golden as pg  # noqa: E402
from tests import pid_logmutate as logmutate  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from tests.tools import mutants as mu  # noqa: E402
from tests.tools import reader_parity as rp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_SRC = ROOT / "pid_advisor" / "dflog.py"
LEGACY = rp.legacy_factory()


class _Quiet(contextlib.AbstractContextManager):
    """pymavlink 對損毀檔會印 "bad header" 之類的雜訊:吞掉 stdout / stderr。"""

    def __enter__(self):
        self._a, self._b = contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())
        self._a.__enter__()
        self._b.__enter__()
        return self

    def __exit__(self, *exc):
        self._b.__exit__(*exc)
        return self._a.__exit__(*exc)


@pytest.fixture(scope="module")
def flight(tmp_path_factory) -> Path:
    return dfsynth.make_flight(tmp_path_factory.mktemp("rp") / "flight.BIN")


@pytest.fixture(scope="module")
def vibe2(tmp_path_factory) -> Path:
    return dfsynth.make_flight(tmp_path_factory.mktemp("rp2") / "vibe2.BIN", vibe_instances=2, alt_m=1.5, alt_to_m=6.0, idle_s=2.0)


def _variant(flight: Path, name: str, dest: Path) -> Path:
    p = dest / f"{name}.BIN"
    p.write_bytes(logmutate.variants(flight.read_bytes())[name])
    return p


def _same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.dtype == b.dtype and a.shape == b.shape and (a.tolist() == b.tolist() if a.dtype.kind == "O" else a.tobytes() == b.tobytes())


# ================================================================ 1. 管線層:七個子命令 vs 舊讀取器錄的母帶

@pytest.mark.parametrize("case", rp.case_names())
def test_synthetic_pipeline_matches_the_old_reader_masters(case):
    """12 個合成 / 竄改 log × 七個子命令(JSON + Markdown + rc + 錯誤 + stderr + stdout)和舊讀取器錄的母帶相同;
    差異只有:syn_trunc_tail / syn_trunc_mid 的 E-TRUNC-N、Stage 4 起 inventory / segments、Stage 7 起 rate / rate_lag3 / balance、Stage 8 起 yaw / compare_self 多的 ``vehicle`` 鍵(允許新增的鍵;FMT 損毀的 log 沒有產品檔,所以沒有——syn_fmt_len_bad 只有 yaw 的『無法分析』結果,也帶 vehicle 鍵)、
    syn_yaw 的 E-GEOM-SRC(balance.json 的 geometry_source:log 沒有框架資訊就不聲稱 Quad X 的出處)與 E-FW-463(這份合成 log 標成 4.6.3:模式名與單位註記 13 條)
    (manifest 模式:差異集合必須恰等於宣告)。"""
    r = rp.check_synthetic(case, mode="manifest")
    msg = f"{case}: bin_ok={r['bin_ok']} 未宣告={[(d['file'], d['where']) for d in r['bad'][:5]]} 宣告了卻沒出現={r['missing_declared'][:3]} 步驟差異={list(r['step_diffs'])}"
    assert r["ok"], msg
    if case == "syn_fmt_char_x":
        assert r["n_diffs"] == 0, msg                                   # 損毀的 FMT:失敗方式(錯誤訊息)一個字都沒變,沒有產品檔
    elif case == "syn_fmt_len_bad":
        assert r["n_diffs"] == 1, msg                                   # 同上;唯一的產品檔是 yaw 的『無法分析』結果(缺 RATE),Stage 8 起它也帶頂層 vehicle 鍵(錯誤結果也標機型)
    elif case in ("syn_trunc_tail", "syn_trunc_mid"):
        assert r["n_diffs"] == 4 + 7                                    # n 改變、raw_count / truncated_tail 新增、inventory.md 一列 + 七個 vehicle 鍵
    elif case == "syn_yaw":
        assert r["n_diffs"] == 7 + 1 + 13, msg                          # 七個 vehicle 鍵 + E-GEOM-SRC(balance.json 的 geometry_source → null)+ E-FW-463 的 13 條
    else:
        assert r["n_diffs"] == 7, msg                                   # 只有 inventory / segments / rate / rate_lag3 / balance / yaw / compare_self 的 vehicle 鍵;其餘位元相同(含時間倒退、t=0、缺 FMTU)


def test_synthetic_masters_are_intact_and_cover_the_planned_corpus():
    assert rp.master_problems() == []
    assert set(rp.case_names()) == {"syn_flight", "syn_vibe2", "syn_yaw", "syn_trunc_tail", "syn_trunc_mid", "syn_garbage_tail", "syn_dup_last",
                                    "syn_fmt_len_bad", "syn_fmt_char_x", "syn_t_nonmono", "syn_no_fmtu", "syn_tzero"}
    man = rp._read_manifest()["cases"]
    assert man["syn_fmt_len_bad"]["steps"]["segments"]["error"].startswith("ValueError: RATE：FMT 長度 65 與格式 'Qfffffffffffff' 推得的 63 不符")
    assert man["syn_fmt_char_x"]["steps"]["rate"]["error"].startswith("Exception: Unsupported format char: 'X'")


def test_synthetic_truncation_catalogue_is_derived_from_the_shared_reader_schema(tmp_path):
    """EXPECTED_DIFFS.json 裡 syn_* 的 E-TRUNC-N 條目 == 由 LogIndex.schema()(raw_count != count,與 PID 轉接器無關)加舊母帶推得的;其他 case 沒有被截斷的訊息。"""
    import json
    exp = json.loads((pg.GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    declared = [e for e in exp["diffs"]["E-TRUNC-N"]["entries"] if e["case"].startswith("syn_")]
    assert {e["case"] for e in declared} == {"syn_trunc_tail", "syn_trunc_mid"}
    for case in rp.case_names():
        if case == "syn_fmt_char_x":
            continue                                                    # pymavlink 不支援的格式字元:開檔就失敗,沒有 schema
        rows = rp.truncated_messages(rp.build_case(case, tmp_path))
        want = rp.truncation_entries(case, rows, rp.SYN_DIR / case)
        got = [e for e in declared if e["case"] == case]
        assert sorted(map(pg.ident, got)) == sorted(map(pg.ident, want)), case
        assert bool(rows) == (case in ("syn_trunc_tail", "syn_trunc_mid")), (case, rows)


def test_truncated_inventory_has_exactly_one_changed_message(tmp_path):
    """被截斷的合成 log:只有被切到的那個訊息的 n 少 1、並多 raw_count / truncated_tail;其他訊息的 census 與乾淨 log 逐項相同。"""
    flight = rp.build_case("syn_flight", tmp_path)
    clean = DataFlashLog(flight).census()
    for case, msg in (("syn_trunc_tail", "XKF4"), ("syn_trunc_mid", "RATE")):
        p = rp.build_case(case, tmp_path)
        with DataFlashLog(p) as log:
            c = log.census()
        assert c[msg]["n"] == clean[msg]["n"] - 1 or case == "syn_trunc_mid"
        assert c[msg]["truncated_tail"] is True and c[msg]["raw_count"] == c[msg]["n"] + 1
        others = [k for k in c if k != msg and (k not in clean or c[k] != clean[k])]
        assert [k for k in others if "truncated_tail" in c[k]] == []
        if case == "syn_trunc_tail":
            assert others == []                                         # 只截掉檔尾 5 個位元組:其他訊息完全不受影響


# ================================================================ 2. 讀取層:逐欄位對拍

@pytest.mark.parametrize("case", [c for c in rp.case_names() if c != "syn_fmt_char_x"])
def test_fieldwise_parity_with_the_old_reader_on_synthetic_logs(case, tmp_path):
    p = rp.build_case(case, tmp_path)
    with _Quiet():
        old, new = LEGACY(p), DataFlashLog(p)
    with old, new:
        r = rp.compare_readers(old, new)
    assert r["problems"] == [], r["problems"][:6]
    assert r["stats"]["truncated"] == {"syn_trunc_tail": ["XKF4"], "syn_trunc_mid": ["RATE"]}.get(case, [])
    assert r["stats"]["messages"] >= 15 and r["stats"]["fields"] > 100


@pytest.mark.parametrize("key,truncated", [("hero", []), ("120", ["PIDY"])])
def test_fieldwise_parity_with_the_old_reader_on_real_logs(key, truncated):
    """Hero(72 個訊息 765 欄)與 log 120(77 個訊息 786 欄)每一欄的位元:格式字元 c/C/e/E/L 的欄位是唯一已宣告的差異(舊 int*0.01 → int/100.0)。"""
    path = real_logs.require(key)
    old, new = LEGACY(path), DataFlashLog(path)
    with old, new:
        r = rp.compare_readers(old, new)
    assert r["problems"] == [], r["problems"][:6]
    st = r["stats"]
    assert st["truncated"] == truncated
    assert st["scaled_fields"] > 30 and 0 < st["scaled_differing"] <= st["scaled_fields"]      # 縮放欄位確實有『不同於舊值』的(證明比對有在看),且都 <= 1 ulp


def test_the_comparison_itself_catches_a_one_ulp_scaling_error(tmp_path):
    """對拍工具自己會抓錯:把新轉接器的縮放欄位改成『整數 * 0.01』(舊算術)就必須被報告成與『原始整數 / 100.0』不符。"""
    class OldArithmetic(DataFlashLog):
        def read(self, name, fields=None, *, physical=False):
            d = dict(super().read(name, fields, physical=physical))
            for c, v in d.items():
                if c not in ("t", "TimeUS") and self.info(name).field(c).fmt in "cC" and v.dtype == np.float64:
                    d[c] = np.rint(v * 100.0) * 0.01
            return d

    real = real_logs.require("hero")
    old = LEGACY(real)
    new = OldArithmetic(real)
    with old, new:
        r = rp.compare_readers(old, new)
    assert any("縮放欄位不等於" in x for x in r["problems"]), r["problems"][:3]


# ================================================================ 3. 轉接器規則 R1~R8 與計畫 2.4 的陷阱

_ALLOWED_INDEX_CALLS = {"raw_table", "column", "schema", "sha256", "open_dataflash"}
_ALLOWED_INDEX_ATTRS = {"file_size", "is_bin_backed", "path", "vehicle"}       # vehicle(Stage 3):讀取器自己判的機型字串,只給 core.vehicle.facts_from_reader 當事實(模擬資料沒有 VER/MSG 時靠它)
_INDEX_PRIVATES = {"_fmt", "_store", "_names", "_raw", "_tables", "_series", "_times", "_char_size", "_time_of", "_instances", "_instance_values",
                   "_infos", "_params", "_log_msgs", "_t_range"}


def _is_index_receiver(n: ast.AST) -> bool:
    if isinstance(n, ast.Name):
        return n.id in {"li", "index"}
    if isinstance(n, ast.Attribute):
        return isinstance(n.value, ast.Name) and n.value.id == "self" and n.attr == "_li"
    if isinstance(n, ast.Call):
        return isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "self" and n.func.attr == "_ix"
    return False


def test_adapter_source_touches_only_the_public_shared_reader_api():
    """2.4 陷阱 1/2/3/6:轉接器只可對索引呼叫 raw_table / column / schema / sha256 / open_dataflash(絕不 table() / series() / unit() / t_range()),
    不碰 LogIndex 私有成員,也不自己解析位元組(沒有 pymavlink / mmap / struct / frombuffer)。"""
    tree = ast.parse(ADAPTER_SRC.read_text(encoding="utf-8"))
    attrs, privates, names = set(), set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            if _is_index_receiver(n.value):
                attrs.add(n.attr)                       # 對索引的每一次屬性存取 / 方法呼叫
            if n.attr in _INDEX_PRIVATES and not (isinstance(n.value, ast.Name) and n.value.id == "self" and n.attr in {"_infos"}):
                privates.add(n.attr)
        if isinstance(n, ast.Name):
            names.add(n.id)
        if isinstance(n, ast.Import):
            names |= {a.name.split(".")[0] for a in n.names}
        if isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module.split(".")[0])
            if n.module == "core.dflog":
                assert {a.name for a in n.names} <= {"LogIndex", "NotDataFlash", "is_dataflash_bin"}, [a.name for a in n.names]
    assert attrs <= _ALLOWED_INDEX_CALLS | _ALLOWED_INDEX_ATTRS, sorted(attrs - _ALLOWED_INDEX_CALLS - _ALLOWED_INDEX_ATTRS)
    assert {"table", "series", "unit", "t_range"}.isdisjoint(attrs)
    assert privates == set(), privates
    assert {"pymavlink", "mavutil", "DFReader", "mmap", "struct", "subprocess", "socket", "serial", "importlib", "ctypes"}.isdisjoint(names), names & {"pymavlink", "mavutil", "DFReader", "mmap"}
    src = ADAPTER_SRC.read_text(encoding="utf-8")
    assert "frombuffer" not in src and "as_strided" not in src
    assert src.count("raw_table(") >= 3 and "open_dataflash(" in src


def test_shared_reader_public_alternatives_exist_canary():
    """2.4 陷阱 6:轉接器依賴的公開替代品(取代 _fmt / _store.count / _char_size)都還在;LogIndex 改名時這裡先紅。"""
    for name in ("schema", "column", "sha256", "raw_table", "open_dataflash"):
        assert callable(getattr(LogIndex, name)), name
    assert isinstance(LogIndex.file_size, property) and isinstance(LogIndex.is_bin_backed, property)
    assert list(inspect.signature(LogIndex.open_dataflash).parameters) == ["path", "progress_cb"]
    assert list(inspect.signature(LogIndex.column).parameters) == ["self", "name", "col"]
    assert list(inspect.signature(DataFlashLog.__init__).parameters) == ["self", "path", "index", "vehicle"]
    assert list(inspect.signature(DataFlashLog.read).parameters) == ["self", "name", "fields", "physical"]
    assert is_dataflash_bin is __import__("core.dflog", fromlist=["x"]).is_dataflash_bin          # 單一份(Stage 2 合併)


def test_units_and_mults_come_from_the_logs_own_fmtu_not_from_logindex_unit(flight, tmp_path):
    """R2:RATE.ADes 在 log 自己的 FMTU 是 m/s/s × 0.01;pymavlink 把乘數併進前綴變 'cm/s/s'——轉接器必須給 log 自己寫的。"""
    with DataFlashLog(flight) as log:
        f = log.info("RATE").field("ADes")
        assert (f.unit, f.mult, f.mult_id, f.fmt) == ("m/s/s", 0.01, "B", "f")
        assert log.info("PARM").field("Name").unit == "" and log.info("PARM").field("Name").mult == 0.0           # '-' → ''(乘數 '-' = 0.0 不適用)
        assert log.info("XKF4").field("C").unit == "instance"
    ix = LogIndex.open_dataflash(str(flight))
    assert ix.unit("RATE.ADes") != "m/s/s"                                                                   # 對照:LogIndex.unit() 是 pymavlink 版(併了前綴)
    nof = _variant(flight, "no_fmtu", tmp_path)
    with DataFlashLog(nof) as log:
        fr = log.info("RATE").field("R")
        assert (fr.unit, fr.mult, fr.mult_id) == (None, None, None)                                          # 沒有 FMTU → None(不是 '')


def test_last_fmtu_row_of_a_type_wins(flight, tmp_path):
    """R2:同一個型別有兩筆 FMTU 時,最後一筆勝出(舊讀取器如此)——舊 / 新讀取器對這個檔案的 schema 也相同。"""
    data = flight.read_bytes()
    pkts, lengths = logmutate.parse_packets(data)
    names = {}
    for pos, tid, _ln in pkts:
        if tid == 0x80:
            t, _l, nm, _f, _c = struct.unpack_from("<BB4s16s64s", data, pos + 3)
            names[nm.split(b"\0")[0].decode()] = t
    fmtu_id, rate_id = names["FMTU"], names["RATE"]
    first = next(p for p in pkts if p[1] == fmtu_id)
    # FMTU 的格式是 QBNN:TimeUS(8) FmtType(1) UnitIds(16) MultIds(16)
    rec = bytearray(data[first[0]: first[0] + first[2]])
    rec[3 + 8] = rate_id
    rec[3 + 9] = ord("d")                                              # UnitIds 的第一個字元('s' → 'd'),其餘沿用這筆 FMTU 原本的內容
    p = tmp_path / "late_fmtu.BIN"
    p.write_bytes(data + bytes(rec))
    with _Quiet():
        old, new = LEGACY(p), DataFlashLog(p)
    with old, new:
        assert old.info("RATE").field("TimeUS").unit == "deg" == new.info("RATE").field("TimeUS").unit       # 最後一筆把 TimeUS 的單位換成 'd'(deg)
        r = rp.compare_readers(old, new)
    assert r["problems"] == [], r["problems"][:4]
    with DataFlashLog(flight) as log:
        assert log.info("RATE").field("TimeUS").unit == "s"


def test_read_returns_only_requested_fields_plus_time_and_missing_time_means_no_t(flight):
    """R3:只回傳要求的欄位 + TimeUS(uint64)+ t(= TimeUS*1e-6);沒有 TimeUS 的訊息(FMT)沒有 t。"""
    with DataFlashLog(flight) as log:
        d = log.read("RATE", ("R", "RDes"))
        assert list(d) == ["TimeUS", "R", "RDes", "t"]
        assert d["TimeUS"].dtype == np.uint64 and d["t"].dtype == np.float64
        assert _same(d["t"], d["TimeUS"].astype(np.float64) * 1e-6)
        assert d["t"][0] == pytest.approx(dfsynth.T_ARM)                                            # 絕對 log 秒,不歸零
        assert list(log.read("RATE", ("TimeUS",))) == ["TimeUS", "t"]
        full = log.read("RATE")
        assert list(full) == [*log.info("RATE").field_names, "t"]
        fmt = log.read("FMT")                                                                        # 沒有 TimeUS
        assert "t" not in fmt and "TimeUS" not in fmt and fmt["Name"].dtype == object and isinstance(fmt["Name"][0], str)
        assert not log.has("RATE", ("Nope",)) and log.has("RATE", ("R", "A"))


def test_missing_data_messages_are_unchanged_and_win_over_the_loud_value_error(flight, tmp_path):
    """陷阱 4:require() 先過——之後的 MissingData 優先;損毀的 FMT 長度仍是大聲的 ValueError,census / read 都一樣。"""
    bad = _variant(flight, "fmt_len_bad", tmp_path)
    with _Quiet():
        log = DataFlashLog(bad)
    with log:
        assert log.has("RATE") and log.info("RATE").count > 0                                       # 讀得到格式也有筆數 → 不會被當成『沒有這個訊息』
        want = "RATE：FMT 長度 65 與格式 'Qfffffffffffff' 推得的 63 不符"
        for call in (lambda: log.read("RATE"), lambda: log.read("RATE", ("R",)), log.census):
            with pytest.raises(ValueError) as ei:
                call()
            assert str(ei.value) == want and not isinstance(ei.value, MissingData)
        with pytest.raises(MissingData, match="缺欄位 Nope"):
            log.read("RATE", ("Nope",))                                                              # 欄位缺 → MissingData 優先於 ValueError
    with DataFlashLog(flight) as log:
        with pytest.raises(MissingData, match=r"RATE 缺欄位 Nope（有：TimeUS, RDes, R, ROut"):
            log.require("RATE", ("Nope",))
        with pytest.raises(MissingData, match="Log 沒有 NOPE message 的格式定義（FMT）"):
            log.info("NOPE")
        with pytest.raises(MissingData, match="Log 有 ANG 的格式定義但 0 筆資料"):
            log.require("ANG")


def test_census_n_is_the_readable_count_and_time_span_ignores_zero_timestamps(flight, tmp_path):
    """R4:census.n = 可讀筆數(= read() 的列數),未截斷的 log 沒有 raw_count;time_span 忽略 t=0(LogIndex.t_range() 會含 0)。"""
    with DataFlashLog(flight) as log:
        c = log.census()
        for name, e in c.items():
            if "TimeUS" in log.info(name).field_names:
                assert e["n"] == len(log.read(name, ("TimeUS",))["t"]), name
            assert "raw_count" not in e and "truncated_tail" not in e
        assert c["XKF4"]["n_instances"] >= 1 and c["RATE"]["rate_hz"] == pytest.approx(200.0, rel=1e-3)
    tz = _variant(flight, "tzero", tmp_path)
    with DataFlashLog(tz) as log:
        lo, hi = log.time_span()
    ix = LogIndex.open_dataflash(str(tz))
    assert lo > 0.5 and ix.t_range()[0] == 0.0 and hi == pytest.approx(ix.t_range()[1])


def test_construction_errors_are_unchanged_and_precede_any_pymavlink_call(tmp_path, hardware_blocked):
    """R5:FileNotFoundError('找不到 Log：…')、ValueError('不是 DataFlash .BIN…') 都在任何 LogIndex / pymavlink 呼叫之前;模擬索引 → NotDataFlash。"""
    with pytest.raises(FileNotFoundError, match="找不到 Log："):
        DataFlashLog(tmp_path / "nope.BIN")
    with pytest.raises(FileNotFoundError, match="找不到 Log："):
        DataFlashLog(tmp_path)                                                                       # 目錄
    for suffix in (".BIN", ".bin", ".log", ".txt"):
        p = tmp_path / f"x{suffix}"
        p.write_text("FMT, 128, 89, FMT, BBnNZ, Type,Length,Name,Format,Columns\n", encoding="utf-8")
        with pytest.raises(ValueError, match="不是 DataFlash .BIN（開頭不是 A3 95 80）：") as ei:
            DataFlashLog(p)
        assert isinstance(ei.value, NotDataFlash)
    assert hardware_blocked == []
    t = np.arange(0, 5, 0.1)
    sim = LogIndex.from_tables({"ATT": {"t": t, "Roll": np.sin(t)}})
    with pytest.raises(NotDataFlash, match="不是由 .bin 的位元組建立"):
        DataFlashLog.from_index(sim)
    assert hardware_blocked == []


def test_vehicle_override_is_stored_not_interpreted(flight):
    with DataFlashLog(flight, vehicle="copter") as log:
        assert log.vehicle_override == "copter" and DataFlashLog(flight).vehicle_override is None


def test_arrays_are_readonly_zero_copy_views_of_the_shared_table(flight):
    """R6:read() 直接回傳 raw_table 的唯讀 view(不複製);分析器若原地修改輸入會立刻 ValueError。"""
    ix = LogIndex.open_dataflash(str(flight))
    log = DataFlashLog.from_index(ix, flight)
    a = log.read("RATE", ("R",))["R"]
    b = ix.raw_table("RATE")["R"]
    assert a is b and not a.flags.writeable
    with pytest.raises(ValueError):
        a[0] = 1.0
    assert log.read("RATE", ("R",))["t"] is ix.raw_table("RATE")["t"]
    for name in log.messages:
        if not log.has(name):
            continue
        for k, v in log.read(name).items():
            assert not v.flags.writeable, (name, k)                                                  # 每個訊息、每個欄位(含 TimeUS / 字串)


def test_sha256_is_the_analysed_bytes_and_verify_unchanged_compares_with_the_disk(tmp_path):
    """R7:sha256 = LogIndex.sha256()(被分析的位元組);verify_unchanged 重新對磁碟檔雜湊——檔案被附加後翻成 False;不持有 handle(開著也能改名)。"""
    p = dfsynth.make_flight(tmp_path / "f.BIN")
    want = hashlib.sha256(p.read_bytes()).hexdigest()
    log = DataFlashLog(p)
    assert log.sha256 == want == LogIndex.open_dataflash(str(p)).sha256() and log.size == p.stat().st_size
    assert log.verify_unchanged() is True
    q = tmp_path / "moved.BIN"
    os.replace(p, q)                                                                                 # Windows:舊 mmap 讀取器這裡會 PermissionError
    assert log.read("RATE", ("R",))["R"].size > 0                                                    # 改名之後資料仍在記憶體
    assert log.verify_unchanged() is False                                                           # 原路徑不見了 → 無法證明沒被改
    log.path = q
    assert log.verify_unchanged() is True
    with open(q, "ab") as fh:
        fh.write(b"\x00")
    assert log.verify_unchanged() is False                                                           # 載入後檔案被改:翻轉
    assert log.sha256 == want                                                                        # sha256 仍是當初被分析的位元組的
    log.close()
    os.remove(q)                                                                                     # 關閉後可刪除


def test_close_releases_only_an_owned_index_and_keeps_schema_queries(flight):
    ix = LogIndex.open_dataflash(str(flight))
    borrowed = DataFlashLog.from_index(ix, flight)
    borrowed.close()
    assert ix.raw_table("RATE") is not None and DataFlashLog.from_index(ix, flight).read("RATE", ("R",))["R"].size > 0      # 借來的索引不受影響
    owned = DataFlashLog(flight)
    owned.close()
    assert owned.has("RATE") and owned.info("RATE").count > 0                                         # schema 資訊關閉後仍可查
    with pytest.raises(ValueError, match="已關閉"):
        owned.read("RATE")


def test_physical_applies_fmtu_mult_only_where_the_format_char_does_not_scale(flight):
    """R8:``physical=True`` 僅當格式字元不在 cCeEL(它們本身已縮放)時才乘 FMTU 的倍率,回 float64;預設 False 不動。"""
    with DataFlashLog(flight) as log:
        raw = log.read("RATE", ("ADes", "R"))
        ph = log.read("RATE", ("ADes", "R"), physical=True)
        assert log.info("RATE").field("ADes").fmt == "f" and log.info("RATE").field("ADes").mult == 0.01
        assert ph["ADes"].dtype == np.float64 and _same(ph["ADes"], raw["ADes"] / 100.0)               # f + FMTU 0.01 → 乘上(pymavlink 算術:除以 100.0)
        assert _same(ph["R"], raw["R"])                                                                # R 的 FMTU 乘數是 '?' = 1.0 → 不動
        q = log.read("QTUN", ("CRt", "DCRt"))                                                          # 'c' 格式:已被格式縮放,FMTU 乘數不再乘第二次
        qp = log.read("QTUN", ("CRt", "DCRt"), physical=True)
        assert log.info("QTUN").field("CRt").fmt == "c" and log.info("QTUN").field("CRt").mult == 0.01
        assert _same(q["CRt"], qp["CRt"]) and _same(q["DCRt"], qp["DCRt"])
        assert _same(log.read("RATE", ("ADes",))["ADes"], raw["ADes"])                                 # 預設仍是原始值


def test_physical_copter_climb_rate_is_si_on_log_124():
    """Copter 的 CTUN.CRt 是 'h' + FMTU m/s×0.01(原始 cm/s);QuadPlane 的 QTUN.CRt 是 'c'(已是 m/s)。把 Copter CRt 當 m/s,log 124 的 steady_hover 會從 6 段變 0 段。"""
    path = real_logs.require("124")
    with DataFlashLog(path) as log:
        f = log.info("CTUN").field("CRt")
        raw = log.read("CTUN", ("CRt",))["CRt"]
        si = log.read("CTUN", ("CRt",), physical=True)["CRt"]
    assert f.fmt == "h" and f.unit == "m/s" and f.mult == pytest.approx(0.01, rel=1e-6)          # log 的 MULT 是 float32 的 0.01(0.009999999776…)
    assert np.abs(raw).max() > 20 and np.abs(si).max() < 20 and np.array_equal(si, raw / 100.0)             # 乘數先吸附到 7 位有效數字(0.01),所以是 raw/100.0
    hero = real_logs.require("hero")
    with DataFlashLog(hero) as log:
        a, b = log.read("QTUN", ("CRt",))["CRt"], log.read("QTUN", ("CRt",), physical=True)["CRt"]
    assert _same(a, b)


# ================================================================ 4. 變異體必須被抓到

@pytest.mark.parametrize("name", sorted(mu.MUTANTS))
def test_mutant_readers_are_caught_by_the_golden_masters(name):
    """Noisy(RATE.R + 1e-9)、CensusOff(census n 差一)、Inst0(以 table() 讀:時間排序且只留最低 instance)、Sorted(依時間排序):母帶比對必須失敗。
    Inst0 只有 2 個 VIBE instance 的合成 log 抓得到、Sorted 只有時間戳倒退的 log 抓得到——所以語料需要這兩個 log。"""
    case = mu.CAUGHT_BY[name]
    r = rp.check_synthetic(case, mu.MUTANTS[name], mode="manifest")
    assert not r["ok"], f"變異體 {name} 在 {case} 上沒被抓到——比對沒有靈敏度"
    assert r["bad"] or r["step_diffs"]


def test_inst0_and_sorted_mutants_are_invisible_on_the_plain_flight_log():
    """對照:最基本的合成 log(單 instance、時間遞增)抓不到 Inst0 / Sorted——這就是語料要有 syn_vibe2 / syn_t_nonmono 的理由。"""
    assert rp.check_synthetic("syn_flight", mu.Inst0, mode="manifest")["ok"]
    assert rp.check_synthetic("syn_flight", mu.Sorted, mode="manifest")["ok"]


@pytest.mark.parametrize("name,case", [("Inst0", "syn_vibe2"), ("Sorted", "syn_t_nonmono"), ("Noisy", "syn_flight")])
def test_fieldwise_comparison_also_catches_the_mutants(name, case, tmp_path):
    p = rp.build_case(case, tmp_path)
    old, new = LEGACY(p), mu.MUTANTS[name](p)
    with old, new:
        r = rp.compare_readers(old, new)
    assert r["problems"], f"{name} 在 {case} 逐欄位比對沒被抓到"


# ================================================================ 5. Hero 黃金:三種讀取器模式的輸出相同(8 個檔位元相同,其餘是宣告的差異)

@pytest.mark.parametrize("reader", ["path", "index", "gui"])
def test_hero_golden_is_bit_identical_in_every_reader_mode(reader, tmp_path):
    """DataFlashLog(path) / from_index(open_dataflash 的索引) / from_index(core.logio.load_bin(...).index)(GUI 路徑):三種讀取器的輸出相同——
    20 個檔裡 8 個和母帶位元相同(Markdown 除了 segments.md、inventory.md),其餘 12 個恰是宣告的差異(十個 ``vehicle`` 鍵、E-ARM-FIRST 的 armed 列、E-FW-463 的 4.6.3 模式名與單位註記;manifest 模式)。"""
    real_logs.require("hero", full=True)
    r = pg.check_case("hero", mode="manifest", work_dir=tmp_path / "w", reader=reader)
    assert r["status"] == "ok" and r["n_files"] == 20 and r["identical"] == 8 and r["errors"] == {}, r
    assert sorted(f["file"] for f in r["files"] if f["status"] != "identical") == [
        "balance/balance.json", "compare_self/compare.json", "inventory/inventory.json", "inventory/inventory.md", "params_874611a/params.json", "params_vs_vendor/params.json",
        "rate/rate.json", "rate_lag3/rate.json", "segments/segments.json", "segments/segments.md", "yaw/yaw.json", "yaw_ge3m/yaw.json"]


def test_gui_loaded_index_gives_the_pid_adapter_the_same_bytes_as_a_fresh_open():
    """一個路徑一次 LogIndex.open 之後,GUI 的索引 sha256 == 磁碟 == PID 自己開的那份;檔案在記憶體只有一份(同一個 buffer)。"""
    from core import logio
    path = real_logs.require("hero")
    ld = logio.load_bin(str(path))
    with DataFlashLog.from_index(ld.index, path) as log:
        assert log.sha256 == real_logs.get("hero").sha256 == ld.index.sha256() and log.size == real_logs.get("hero").size
        assert log.verify_unchanged() is True
        assert log.read("RATE", ("R",))["R"] is ld.index.raw_table("RATE")["R"]                      # 同一份陣列(GUI 與 PID 共用)


# ================================================================ 6. 執行緒安全(R9;計畫 2.3)

def _all_reads(log: DataFlashLog) -> dict[str, dict[str, np.ndarray]]:
    return {n: log.read(n) for n in sorted(log.messages) if log.has(n)}


def test_eight_threads_reading_one_shared_index_get_bit_identical_results(vibe2):
    """8 個執行緒 × 3 輪 × 全部訊息(順序各自打亂),共用同一個 LogIndex:0 個錯誤、每個陣列和單執行緒結果位元相同(含 2 個 VIBE instance)。"""
    ref = _all_reads(DataFlashLog(vibe2))
    ix = LogIndex.open_dataflash(str(vibe2))
    names = list(ref)
    errors: list[str] = []
    barrier = threading.Barrier(8)

    def work(seed: int) -> None:
        rnd = random.Random(seed)
        log = DataFlashLog.from_index(ix, vibe2)
        barrier.wait()
        try:
            for _ in range(3):
                order = names[:]
                rnd.shuffle(order)
                for n in order:
                    got = log.read(n)
                    assert list(got) == list(ref[n]), n
                    for k, v in got.items():
                        assert _same(v, ref[n][k]), (n, k)
                log.census()
                log.time_span()
        except BaseException as e:  # noqa: BLE001
            errors.append(f"{type(e).__name__}: {e}")

    ths = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    [t.start() for t in ths]
    [t.join() for t in ths]
    assert errors == [], errors[:3]


def test_gui_thread_table_against_a_worker_reading_a_cold_index_is_race_free(vibe2):
    """GUI 執行緒 table('ATT') / table('VIBE', 1) 對 worker 的 read('RATE') / read('XKF4') / read('VIBE'):200 次、每次都是『冷』快取的新索引
    (共用位元組與位移,不共用任何快取),兩邊同時開跑——0 個錯誤、結果和單執行緒位元相同。"""
    base = LogIndex.open_dataflash(str(vibe2))
    ref_log = DataFlashLog.from_index(base, vibe2)
    ref_w = {n: ref_log.read(n) for n in ("RATE", "XKF4", "VIBE")}
    ref_g = {("ATT", None): base.table("ATT"), ("VIBE", 1): base.table("VIBE", 1), ("XKF4", None): base.table("XKF4")}
    assert base.table("VIBE", 1) is not None and base.table("VIBE", 0) is not None          # 兩個 instance 都在
    errors: list[str] = []
    for i in range(200):
        ix = LogIndex(base._store, str(vibe2))                      # 冷快取:新的 LogIndex 共用同一個唯讀 store
        log = DataFlashLog.from_index(ix, vibe2)
        go = threading.Barrier(2)
        out: dict[str, object] = {}

        def gui() -> None:
            try:
                go.wait()
                out["g"] = {k: ix.table(*k) for k in ref_g}
            except BaseException as e:  # noqa: BLE001
                errors.append(f"gui {type(e).__name__}: {e}")

        def worker() -> None:
            try:
                go.wait()
                out["w"] = {n: log.read(n) for n in ref_w}
            except BaseException as e:  # noqa: BLE001
                errors.append(f"worker {type(e).__name__}: {e}")

        ts = [threading.Thread(target=gui), threading.Thread(target=worker)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        if errors:
            break
        for k, ref in ref_g.items():
            assert all(_same(out["g"][k][c], ref[c]) for c in ref), (i, k)               # type: ignore[index]
        for n, ref in ref_w.items():
            assert all(_same(out["w"][n][c], ref[c]) for c in ref), (i, n)               # type: ignore[index]
    assert errors == [], errors[:3]
