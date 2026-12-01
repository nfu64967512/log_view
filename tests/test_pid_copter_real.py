"""多旋翼(hexa X,ArduCopter 4.6.1)真實 log 上的 Stage 8 數字:yaw 的負對照與空中桿脈衝、機型感知的 params / compare、人工審閱過的母帶。

資料的限制(誠實說在前面):只有一種機體(hexa X、12S、預設增益、全 LOITER、VIO 輔助),只有 log 124(兩次飛行)與 121(一次)有飛;**沒有真實的多旋翼 yaw 階躍 / doublet**,
只有飛手偶然的 2 次空中 yaw 桿脈衝(124 飛行 2:1060.9 s 與 1067.4 s)。所以這裡的 yaw 數字是『負對照 + 這兩次脈衝』,不能驗證調參方向;串級模型在多旋翼上的有效性未驗證(CAPS 標 prelim)。

數字的獨立性:每個關鍵數字都另用**不經 ``pid_advisor``** 的程式重算——只用 ``core.dflog.LogIndex`` 的 ``raw_table`` + numpy / scipy(yaw 誤差的標準差、桿量候選與高度、
ω_r 的最小平方擬合)——在同一個測試裡對照,不是只對照釘住的常數。

真實 log 缺檔就略過(``tests/real_logs.py``:大小 + sha256 釘選,被換掉的 log 不略過、直接失敗)。
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gc  # noqa: E402
import hashlib  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from scipy import optimize  # noqa: E402

from pid_advisor import api, compare, yawloop  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_golden as pg  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden"
REVIEWED = GOLDEN / "copter124_reviewed"

#: 124 飛行 2 的空中桿脈衝(獨立重算:起點 1060.9 s / 1067.4 s、桿量 −115 / +100 µs、高度 41.8 / 41.9 m;計畫記載 ≈1060.9 與 ≈1067.5、−117 / +98 µs,差在中位數的取法)
AIR_PULSES = ((1060.9, -115.0), (1067.4, 100.0))
#: 其餘 5 個桿量候選:解鎖 / 上鎖舵量(±420 µs;153.4 s 是一次解鎖嘗試、341.3 與 879.2 s 是解鎖、625.0 s 是上鎖)與 1265.9 s(FC 沒認出落地、翻覆的尾段)
GROUND_CANDIDATES = (153.4, 341.3, 625.0, 879.2, 1265.9)


# ------------------------------------------------------------------ 獨立重算(只用 LogIndex + numpy / scipy;沒有任何 pid_advisor 的程式碼)

class Raw:
    """log 的原始陣列(``LogIndex.raw_table``):只複製需要的欄位就放掉索引(121 的索引約 3 GB,不能一直留著)。"""

    def __init__(self, key: str):
        from core.dflog import LogIndex
        ix = LogIndex.open_dataflash(str(real_logs.require(key)))
        want = {"ANG": ("t", "DesYaw", "Yaw"), "RATE": ("t", "YDes", "Y"), "RCIN": ("t", "C4"), "POS": ("t", "RelHomeAlt")}
        self.ang, self.rate, self.rc, self.pos = ({c: np.array(ix.raw_table(n)[c]) for c in cols} for n, cols in want.items())
        del ix
        gc.collect()

    def yaw_err_std(self, a: float, b: float) -> float:
        m = (self.ang["t"] >= a) & (self.ang["t"] <= b)
        e = (self.ang["DesYaw"][m] - self.ang["Yaw"][m] + 180.0) % 360.0 - 180.0
        return float(np.degrees(np.unwrap(np.radians(e))).std())

    def candidates(self, centre: float) -> list[tuple[float, float, float]]:
        """(起點 s, 桿量峰值 µs, 當時高度 m):|C4 − centre| > 80 µs,相隔 > 1 s 分次。"""
        t, c4 = self.rc["t"], self.rc["C4"].astype(float)
        dev = c4 - centre
        idx = np.where(np.abs(dev) > 80)[0]
        out = []
        for g in np.split(idx, np.where(np.diff(t[idx]) > 1.0)[0] + 1) if idx.size else []:
            t0 = float(t[g[0]])
            am = (self.pos["t"] >= t0 - 0.3) & (self.pos["t"] <= t0 + 3.0)
            out.append((t0, float(dev[g][np.argmax(np.abs(dev[g]))]), float(np.nanmedian(self.pos["RelHomeAlt"][am]))))
        return out

    def omega_r(self, t0: float) -> tuple[float, float]:
        """脈衝窗口(起點前 0.3 s ~ 後 3.0 s)擬合 Y' = ω(YDes − Y):scipy least_squares(解析者的程式用 minimize_scalar + 自己的迴圈,這裡獨立實作)。回 (ω, R²)。"""
        rt, yd, y = self.rate["t"], self.rate["YDes"], self.rate["Y"]
        m = (rt >= t0 - 0.3) & (rt <= t0 + 3.0)
        tt, ydm, ym = rt[m], yd[m], y[m]
        dt = np.diff(tt)

        def resid(w):
            sim = np.empty_like(ym)
            sim[0] = ym[0]
            for k in range(1, ym.size):
                sim[k] = sim[k - 1] + w[0] * (ydm[k - 1] - sim[k - 1]) * dt[k - 1]
            return sim - ym

        r = optimize.least_squares(resid, [1.0], bounds=(0.05, 5.0))
        return float(r.x[0]), 1.0 - float(np.sum(r.fun ** 2)) / float(np.sum((ym - ym.mean()) ** 2))


_RAW: dict[str, Raw] = {}
_YAW: dict[tuple, dict] = {}
_OPEN: dict[str, DataFlashLog] = {}


@pytest.fixture(scope="module", autouse=True)
def _release_logs():
    """模組結束時放掉開著的 log 與原始陣列(124 的 log 在模組內只開一次;121 每次用完就關)。"""
    yield
    for lg in _OPEN.values():
        lg.close()
    _OPEN.clear()
    _RAW.clear()
    _YAW.clear()
    gc.collect()


def raw(key: str) -> Raw:
    if key not in _RAW:
        _RAW[key] = Raw(key)
    return _RAW[key]


def yaw(key: str, t0: float | None = None, t1: float | None = None) -> dict:
    """``api.run_yaw`` 的結果(同一組參數只算一次;124 的 log 開一次共用,121 與其他每次開了就關)。"""
    k = (key, t0, t1)
    if k not in _YAW:
        if key == "124":
            if key not in _OPEN:
                _OPEN[key] = DataFlashLog(real_logs.require(key))
            _YAW[k] = api.run_yaw(_OPEN[key], t0=t0, t1=t1).data
        else:
            _YAW[k] = api.run_yaw(real_logs.require(key), t0=t0, t1=t1).data
    return _YAW[k]


def one(res: dict) -> dict:
    ws = [w for w in res["windows"] if not w.get("skipped")]
    assert len(ws) == 1
    return ws[0]


# ------------------------------------------------------------------ 124:懸停負對照

def test_real_124_hover_is_a_negative_control_for_ringing_and_has_no_inner_loop_bandwidth():
    """124 懸停 [420,600](飛行 1):yaw 誤差 std 0.47° ≤ 1°、單頻比例 27% ≤ 40%(不是單一頻率)、沒有擺動旗標、沒有 ω_r(窗口裡沒有桿脈衝);串級比對『不適用』(沒有東西可比)。"""
    r = yaw("124", 420.0, 600.0)
    w = one(r)
    assert w["error"]["std_deg"] <= 1.0 and w["error"]["std_deg"] == pytest.approx(0.47, abs=0.02)
    assert w["error"]["std_deg"] == pytest.approx(raw("124").yaw_err_std(420.0, 600.0), abs=0.02)                  # 獨立重算(ANG 的 DesYaw − Yaw)
    assert w["ringing"]["band_power_frac"] <= 0.40 and w["ringing"]["band_power_frac"] == pytest.approx(0.27, abs=0.02) and w["ringing"]["single_tone"] is False
    assert w["ringing"]["error_band_rms_deg"] < 0.5                                                                # 帶內擺幅 0.29°:沒有任何會被誤認成擺動的量級
    sp = r["stick_pulses"]
    assert sp["n_events"] == 0 and "omega_r_median_1ps" not in sp and sp["airborne_windows"] == [[420.0, 600.0]]    # 沒有 ω_r
    assert w["cascade"]["applicable"] is False and "模型與實測不一致" not in yawloop.to_report(r)
    assert r["vehicle"]["kind"] == "copter" and r["preliminary"]["level"] == "prelim" and w["window_source"] == "手動區間(未驗證在空中)" and "window_note" not in w      # 全在空中:沒有涵蓋率警告
    assert list(r["params_used"]) == ["ATC_RAT_YAW_P", "ATC_ANG_YAW_P", "ATC_RAT_YAW_I", "ATC_RAT_YAW_FF"]
    assert list(r["params_used"].values()) == pytest.approx([0.24, 4.5, 0.018, 0.0], rel=1e-6)                     # 與 log 的 PARM 一致(預設增益)


def test_real_124_flight_2_has_exactly_two_airborne_pulses_and_the_ground_ones_are_excluded_by_the_window():
    """124 飛行 2 [895,1250]:yaw 誤差 0.79°、單頻比例 42% @ 0.391 Hz(幅度只有 0.7°,不是擺動);**恰好 2 個空中脈衝**(1060.9、1067.4 s),ω_r 2.15 與 2.22 1/s(±10%)、
    R² ≥ 0.95、τ ≈ 0.46 s;另 5 個候選(解鎖 / 上鎖 / 落地翻覆)不在空中視窗內,列在 excluded——不是靠 R² 低才被丟掉。"""
    r = yaw("124", 895.0, 1250.0)
    w = one(r)
    assert w["error"]["std_deg"] == pytest.approx(0.79, abs=0.02) and w["error"]["std_deg"] == pytest.approx(raw("124").yaw_err_std(895.0, 1250.0), abs=0.02)
    assert w["ringing"]["band_power_frac"] == pytest.approx(0.42, abs=0.02) and w["ringing"]["f_hz"] == pytest.approx(0.391, abs=0.02) and w["ringing"]["error_band_rms_deg"] < 1.0
    sp = r["stick_pulses"]
    assert sp["n_events"] == 2 and sp["n_used"] == 2 and sp["airborne_only"] is True
    ev = sp["events"]
    assert [e["t_on_s"] for e in ev] == pytest.approx([p[0] for p in AIR_PULSES], abs=0.2) and [e["peak_dev_us"] for e in ev] == pytest.approx([p[1] for p in AIR_PULSES], abs=5)
    assert [e["omega_r_1ps"] for e in ev] == pytest.approx([2.15, 2.22], rel=0.10) and all(e["r2"] >= 0.95 for e in ev) and all(e["tau_s"] == pytest.approx(0.46, abs=0.05) for e in ev)
    assert all(e["alt_m"] == pytest.approx(41.9, abs=0.3) for e in ev) and sp["omega_r_median_1ps"] == pytest.approx(2.18, rel=0.05)
    ex = sp["excluded"]
    assert ex["n"] == 5 and [e["t_on_s"] for e in ex["events"]] == pytest.approx(list(GROUND_CANDIDATES), abs=0.2)
    assert sorted(abs(e["peak_dev_us"]) for e in ex["events"]) == pytest.approx([97, 416, 423, 424, 424], abs=3)
    # 獨立重算:原始 RCIN 的候選恰是這 7 個(2 個在 40 m 高處、5 個在地面或落地尾段),擬合的 ω_r 與分析器的在 3% 內
    centre = float(np.median(raw("124").rc["C4"][(raw("124").rc["t"] >= 348.8) & (raw("124").rc["t"] <= 624.6)].astype(float)))
    cands = raw("124").candidates(centre)
    assert [c[0] for c in cands] == pytest.approx([*GROUND_CANDIDATES[:4], *(p[0] for p in AIR_PULSES), GROUND_CANDIDATES[4]], abs=0.2)
    assert [c[0] for c in cands if c[2] > 3.0] == pytest.approx([p[0] for p in AIR_PULSES], abs=0.2) and sum(1 for c in cands if c[2] <= 3.0) == 5
    for e in ev:
        w_ind, r2_ind = raw("124").omega_r(e["t_on_s"])
        assert w_ind == pytest.approx(e["omega_r_1ps"], rel=0.03) and r2_ind == pytest.approx(e["r2"], abs=0.02)


def test_real_124_default_windows_trim_the_landing_tail_and_find_the_same_two_pulses():
    """預設視窗(不指定區間):LOITER 與 LOITER #2(來源 EV 28→17/18),飛行 2 的落地尾段(FC 沒認出落地)被油門修掉 → 1265.9 s 的桿量不在視窗內;脈衝仍恰好 2 個、排除恰好 5 個。"""
    r = yaw("124")
    assert [w["label"] for w in r["windows"]] == ["LOITER", "LOITER #2"] and all(w["window_source"] == "EV 28→17/18" for w in r["windows"])
    a, b = r["windows"]
    assert (a["t0"], a["t1"]) == pytest.approx((348.8, 623.7), abs=0.3) and (b["t0"], b["t1"]) == pytest.approx((887.2, 1264.7), abs=0.3)
    assert b["t1"] < 1270.3 and any("落地偵測缺失" in x for x in r["segment_limitations"])                          # EV 17 在 1270.3 s,視窗終點比它早
    sp = r["stick_pulses"]
    assert sp["n_events"] == 2 and [round(e["t_on_s"], 1) for e in sp["events"]] == [1060.9, 1067.4]
    assert sp["excluded"]["n"] == 5 and round(sp["excluded"]["events"][-1]["t_on_s"], 1) == 1265.9
    assert a["error"]["std_deg"] == pytest.approx(0.51, abs=0.03) and b["error"]["std_deg"] == pytest.approx(0.80, abs=0.03)       # 飛行 1 與 2(落地尾段已修掉)
    md = yawloop.to_report(r)
    for bad in ("Q_A_", "VTOL", "QTUN", "PIQ", "Q 模式"):
        assert bad not in md + json.dumps(r, ensure_ascii=False), bad
    assert "排除 5 次不在空中視窗內的桿量" in md and "153.4 s（+424 µs）" in md and "1265.9 s（+97 µs）" in md


def test_real_124_explicit_window_with_ground_time_is_warned_about():
    """corpus 的明確區間 [340,600] 含起飛前的地面 8.8 s(解鎖在 343.4 s):照指定分析,但要警告統計含地面;這個區間的 yaw 誤差 std 3.1° 就是被地面 / 起飛暫態主導。"""
    r = yaw("124", 340.0, 600.0)
    w = one(r)
    assert "不在空中區間內" in w["window_note"] and "空中區間 348.8–623.7 s、887.2–1264.7 s" in w["window_note"] and w["error"]["std_deg"] > 2.0
    assert yaw("124", 420.0, 600.0)["windows"][0]["error"]["std_deg"] < 1.0                                       # 同一段懸停去掉起飛前的地面:std 0.47°


# ------------------------------------------------------------------ 121 與地面 log

def test_real_121_has_no_valid_pulses_and_its_ground_candidates_are_excluded():
    """121 [250,630]:yaw 誤差 0.77°、單頻比例 30% @ 0.146 Hz(不是單一頻率)、零個有效脈衝;3 個候選(96.4 / 241.9 / 630.6 s:解鎖 / 上鎖舵量)都在地面,不在空中視窗內。"""
    r = yaw("121", 250.0, 630.0)
    w = one(r)
    assert w["error"]["std_deg"] == pytest.approx(0.77, abs=0.02) and w["error"]["std_deg"] == pytest.approx(raw("121").yaw_err_std(250.0, 630.0), abs=0.02)
    assert w["ringing"]["band_power_frac"] == pytest.approx(0.30, abs=0.02) and w["ringing"]["single_tone"] is False and w["ringing"]["f_hz"] == pytest.approx(0.146, abs=0.02)
    sp = r["stick_pulses"]
    assert sp["n_events"] == 0 and sp.get("n_used", 0) == 0 and "omega_r_median_1ps" not in sp
    assert [e["t_on_s"] for e in sp["excluded"]["events"]] == pytest.approx([96.4, 241.9, 630.6], abs=0.2) and sp["excluded"]["n"] == 3
    centre = float(np.median(raw("121").rc["C4"][(raw("121").rc["t"] >= 251.1) & (raw("121").rc["t"] <= 630.3)].astype(float)))
    assert all(c[2] <= 3.0 for c in raw("121").candidates(centre)) and len(raw("121").candidates(centre)) == 3          # 獨立重算:3 個候選都在地面
    assert "window_note" not in w                                                                                  # 只有起降邊界的 1.4 s 不在空中:不警告


def test_real_bench_log_yaw_exits_zero_with_no_windows_and_no_pulses(tmp_path):
    """從未解鎖的地面 log(120):預設視窗為零、零個脈衝、『沒有解鎖/起飛證據』的限制句,結束碼 0;指定區間照算但視窗來源標『手動區間(未驗證在空中)』、桿脈衝『沒有空中區間』。"""
    path = real_logs.require("120")
    assert main(["yaw", str(path), "--out", str(tmp_path / "d")]) == 0
    d = json.loads((tmp_path / "d" / "yaw.json").read_text(encoding="utf-8"))
    assert d["windows"] == [] and d["stick_pulses"] is None and any("沒有解鎖/起飛證據,請用 --t0/--t1 指定" in x for x in d["segment_limitations"]) and d["vehicle"]["kind"] == "copter"
    assert main(["yaw", str(path), "--t0", "20", "--t1", "60", "--out", str(tmp_path / "e")]) == 0
    e = json.loads((tmp_path / "e" / "yaw.json").read_text(encoding="utf-8"))
    w = one(e)
    assert w["window_source"] == "手動區間(未驗證在空中)" and "這份 log 沒有空中區間" in w["window_note"]
    assert e["stick_pulses"]["n_events"] == 0 and e["stick_pulses"]["airborne_windows"] == [] and "沒有空中區間" in e["stick_pulses"]["reason"]


def test_real_124_yaw_sink_is_a_pure_side_channel():
    """sink 開 == 關(真實資料、預設視窗):JSON 逐位元相同;sink 收到兩個視窗的誤差與自相關。"""
    off = yaw("124")
    sink = api.SeriesSink()
    on = api.run_yaw(real_logs.require("124"), sink=sink).data
    assert json.dumps(on, ensure_ascii=False) == json.dumps(off, ensure_ascii=False)
    assert sorted(sink.keys(), key=str) == sorted([("yaw", "LOITER"), ("yaw", "LOITER #2"), ("yaw_acf", "LOITER"), ("yaw_acf", "LOITER #2")], key=str)
    e = sink.get(("yaw", "LOITER #2"))
    assert e["meta"]["n"] <= 4000 and e["meta"]["n_full"] > 70000 and e["meta"]["t0"] == pytest.approx(887.2, abs=0.3)


# ------------------------------------------------------------------ compare:同機型可用、跨機型拒絕

def test_real_compare_124_with_itself_is_usable_and_hero_against_124_is_refused():
    rate_124 = api.run_rate(real_logs.require("124")).data
    rate_hero = api.run_rate(real_logs.require("hero")).data
    c = compare.compare(rate_124, rate_124)
    assert "refused" not in c and [r["label"] for r in c["rows"]] == ["LOITER", "LOITER #2"] and all(r["comparable"] and r["fully_checked"] for r in c["rows"])
    assert c["vehicle"]["same_kind"] is True and c["vehicle"]["before"]["kind"] == "copter" and c["vehicle"]["before"]["frame_text"] == "hexa X"
    for before, after in ((rate_hero, rate_124), (rate_124, rate_hero)):
        x = compare.compare(before, after)
        assert x["refused"] is True and x["rows"] == [] and "跨機型比較被拒絕" in x["error"] and "QuadPlane" in x["error"] and "多旋翼 hexa X" in x["error"]
    prod = api.run_compare(rate_hero, rate_124)
    assert prod.data["refused"] is True and "已拒絕比較" in prod.md
    assert "refused" not in compare.compare(rate_hero, rate_hero) and compare.compare(rate_hero, rate_hero)["vehicle"]["before"]["kind"] == "quadplane"      # Hero 自比照舊可用


# ------------------------------------------------------------------ 人工審閱過的母帶(log 124,corpus 的明確區間 [340,600] 的 5 個產品)

REVIEWED_STEPS = {"inventory": ("inventory",), "segments": ("segments",), "rate_window": ("rate",), "balance_window": ("balance",), "yaw_window": ("yaw",)}


def _pins() -> dict[str, str]:
    """EXPECTED_DIFFS.json 裡 copter124 這 5 個產品(10 個檔)被釘住的 sha256(S4 / S7 / S8 各管各的,每個檔只被一個 id 釘住)。"""
    exp = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for did in exp["active_superseded"]:
        for rel, sha in exp["superseded"][did]["cases"].get("copter124", {}).items():
            assert rel not in out, rel
            out[rel] = sha
    return out


def test_reviewed_masters_of_124_are_exactly_the_pinned_outputs():
    """``tests/golden/copter124_reviewed/``(進版控的可讀副本,好 diff)的每個檔,sha256 恰等於 EXPECTED_DIFFS.json 的釘住值:副本與釘住不能各改各的。不需要真實 log。"""
    pins = _pins()
    files = sorted(p.relative_to(REVIEWED).as_posix() for p in REVIEWED.rglob("*") if p.is_file())
    want = sorted(f"{step}/{stem}.{ext}" for step, (stem,) in REVIEWED_STEPS.items() for ext in ("json", "md"))
    assert files == want
    for rel in files:
        assert hashlib.sha256((REVIEWED / rel).read_bytes()).hexdigest() == pins[rel], rel
    md = (REVIEWED / "yaw_window" / "yaw.md").read_text(encoding="utf-8")
    assert "手動區間(未驗證在空中)" in md and "不在空中區間內" in md and "ATC_RAT_YAW_P" in md                       # 審閱時要看見的警告都在


def test_reviewed_masters_are_reproduced_from_the_real_log(tmp_path):
    """用真實 log 重跑(相對輸入路徑、絕對 --out,與黃金工具同一組指令):5 個產品 10 個檔等於進版控的審閱副本——
    Markdown 逐位元;JSON 逐葉相等,只容許浮點差 <= 4 ulp 的數值雜訊(見 tests/pid_golden.py 的 manifest 說明)。"""
    real_logs.require("124", full=True)
    corpus = json.loads((ROOT / "tests" / "tools" / "corpus.json").read_text(encoding="utf-8"))["cases"]["copter124"]
    a, b = (str(x) for x in corpus["window"])
    rel = real_logs.get("124").rel
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        for argv in (["inventory", rel], ["segments", rel], ["rate", rel, "--t0", a, "--t1", b], ["balance", rel, "--t0", a, "--t1", b], ["yaw", rel, "--t0", a, "--t1", b]):
            step = {"inventory": "inventory", "segments": "segments"}.get(argv[0], f"{argv[0]}_window")
            assert main([*argv, "--out", str(tmp_path / step)]) == 0
    finally:
        os.chdir(cwd)
    for step, (stem,) in REVIEWED_STEPS.items():
        new, old = tmp_path / step / f"{stem}.json", REVIEWED / step / f"{stem}.json"
        if new.read_bytes() != old.read_bytes():
            diffs: list = []
            pg._json_diffs(json.loads(old.read_text(encoding="utf-8")), json.loads(new.read_text(encoding="utf-8")), "$", ("copter124", f"{step}/{stem}.json"), diffs)
            assert diffs and all(pg._ulp_noise(d) for d in diffs), (f"{step}/{stem}.json", diffs[:5])
        assert (tmp_path / step / f"{stem}.md").read_bytes() == (REVIEWED / step / f"{stem}.md").read_bytes(), f"{step}/{stem}.md"
