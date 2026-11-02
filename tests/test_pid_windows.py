"""單一空中判斷(``core/flightwin.py``)與機型感知的分析視窗(``pid_advisor/windows.py`` + ``segments`` + ``firmware.mode_name``)的測試。

* **flightwin**:區間代數、起降事件配對、油門 + 高度判斷各條規則;引擎 A(``core.tuning``)的私有名稱仍可解析、且和這份核心是同一個物件 / 同一個結果;
* **windows(合成 log)**:QuadPlane 沿用 ``STAT.isFlying``;多旋翼用 EV 28→17/18,依序後備 CTUN 油門 + 高度、再沒有就**零視窗**並說明;解鎖的 ARM → EV 10/11 後備;
  第一筆 ARM 是上鎖(E-ARM-FIRST);落地尾巴警告;``CTUN.CRt`` 的單位陷阱(cm/s 要先換算才當 m/s);
* **模式表**:Copter 的 0/2/5/9 是 STABILIZE/ALT_HOLD/LOITER/LAND(絕不出現 ``FBWA?`` / ``MANUAL?``),QuadPlane 的每個編號文字與舊函式逐字相同;
* **真實 log(缺檔就略過)**:log 124(兩次飛行)、121、六個地面 log、Hero(新增的 armed 列)。

合成 log 不代表實機;真實 log 的數字是 Stage 4 的實測(計畫 4.1)。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core import flightwin as fw  # noqa: E402
from core import tuning as T  # noqa: E402
from core import vehicle as V  # noqa: E402
from pid_advisor import firmware, inventory, rate, segments  # noqa: E402
from pid_advisor import windows as winmod  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
BENCH = ("117", "118", "119", "120", "122", "123")


def _seg(path, **kw) -> dict:
    with DataFlashLog(path, **kw) as log:
        return segments.segment(log)


def _kinds(res: dict, kind: str) -> list[dict]:
    return [s for s in res["segments"] if s["kind"] == kind]


def _span(res: dict, kind: str) -> list[tuple[float, float]]:
    return [(round(s["start_s"], 2), round(s["end_s"], 2)) for s in _kinds(res, kind)]


# ================================================================ 1. flightwin:區間代數與兩種空中證據

def test_interval_algebra():
    assert fw.merge([(5, 6), (0, 1), (1, 2), (3, 3), (4, 3)]) == [(0.0, 2.0), (5.0, 6.0)]                     # 空區間與反向區間被丟掉;相接的合併
    assert fw.merge([(0, 1), (1.5, 2)], gap=0.5) == [(0.0, 2.0)] and fw.merge([(0, 1), (1.6, 2)], gap=0.5) == [(0.0, 1.0), (1.6, 2.0)]
    assert fw.intersect([(0, 10), (20, 30)], [(5, 25)]) == [(5.0, 10.0), (20.0, 25.0)] and fw.intersect([(0, 1)], [(2, 3)]) == []
    assert fw.subtract([(0, 10)], [(2, 3), (5, 6)]) == [(0.0, 2.0), (3.0, 5.0), (6.0, 10.0)] and fw.subtract([(0, 1)], [(0, 1)]) == []
    t = np.array([0.0, 0.1, 0.2, 5.0, 5.1, 5.2])
    assert fw.bool_intervals(t, np.array([1, 1, 1, 1, 1, 1], bool), max_gap=1.0) == [(0.0, 0.2), (5.0, 5.2)]       # 取樣間隔 > max_gap 也切開
    assert fw.bool_intervals(t, np.zeros(6, bool), 1.0) == [] and fw.bool_intervals(np.array([]), np.array([], bool), 1.0) == []
    assert fw.in_intervals(t, [(0.05, 0.15), (5.15, 9)]).tolist() == [False, True, False, False, False, True]
    assert fw.total([(0, 1.5), (3, 4)]) == pytest.approx(2.5)


@pytest.mark.parametrize("events, want", [
    ([(5.0, True), (20.0, False)], [(5.0, 20.0)]),                                    # 起飛 → 落地
    ([(5.0, True), (6.0, True), (20.0, False), (21.0, False)], [(5.0, 20.0)]),          # 已在空中時重複的起飛、落地後重複的落地都忽略
    ([(5.0, True), (20.0, False), (30.0, True), (40.0, False)], [(5.0, 20.0), (30.0, 40.0)]),
    ([(5.0, True)], [(5.0, 100.0)]),                                                  # 起飛後一直沒落地:到解鎖段結束 b
    ([(20.0, False)], [(0.0, 20.0)]),                                                 # 第一個事件就是落地:log 從空中開始,從 a 算起
    ([(20.0, False), (30.0, False)], [(0.0, 20.0)]),                                  # 第二個落地事件不再開一段
    ([], []),
])
def test_event_airborne_rules(events, want):
    assert fw.event_airborne(events, 0.0, 100.0) == want


def test_throttle_airborne_rules():
    t = np.arange(0.0, 60.0, 0.1)
    tho = np.where((t >= 10) & (t < 50), 0.3, 0.0)
    alt = np.where((t >= 12) & (t < 50), 5.0, 0.0)
    assert fw.throttle_airborne(t, tho, alt, 0, 60, None) == [(pytest.approx(12.0), pytest.approx(49.9))]            # 高度 > 該段最低點 + 0.5 m 才算(油門 10 s 起,高度 12 s 起)
    only_thr = fw.throttle_airborne(t, tho, None, 0, 60, None)
    assert only_thr[0][0] == pytest.approx(10.0)                                                                       # 沒有高度:只看油門
    assert fw.throttle_airborne(t, tho, alt, 0, 60, hover=0.9) == []                                                   # 門檻 = max(0.08, 0.5 × hover) = 0.45 > 0.3
    assert fw.throttle_airborne(t, tho, alt, 0, 60, hover=0.1)                                                         # 0.5 × 0.1 < 0.08 → 門檻 0.08
    assert fw.throttle_airborne(t, tho, alt, 20.0, 20.1, None) == []                                                  # 範圍內少於 3 筆
    short = np.where((t >= 10) & (t < 10.5), 0.3, 0.0)
    assert fw.throttle_airborne(t, short, None, 0, 60, None) == []                                                     # 短於 1 s 的丟掉
    gap = np.concatenate([np.arange(0, 10, 0.1), np.arange(13, 23, 0.1)])
    assert len(fw.throttle_airborne(gap, np.full(gap.size, 0.3), None, 0, 30, None)) == 2                              # 取樣間隔 3 s > 1 s:切成兩段
    nan_alt = np.full(t.size, np.nan)
    assert fw.throttle_airborne(t, tho, nan_alt, 0, 60, None)                                                          # 高度全是 NaN:不用高度


def test_engine_a_names_are_the_flightwin_objects():
    """引擎 A 把區間代數、常數與兩種空中證據搬到 ``core.flightwin``,舊的私有名稱仍可從 ``core.tuning`` 取用,而且就是同一個物件(不是另一份拷貝)。"""
    for old, new in (("_merge", "merge"), ("_intersect", "intersect"), ("_subtract", "subtract"), ("_bool_intervals", "bool_intervals"),
                     ("_in_intervals", "in_intervals"), ("_total", "total")):
        assert getattr(T, old) is getattr(fw, new), old
    assert T.event_airborne is fw.event_airborne and T.throttle_airborne is fw.throttle_airborne and T.Interval is fw.Interval
    assert (T.FLIGHT_THR_FRAC, T.FLIGHT_THR_MIN, T.FLIGHT_ALT_MIN_M) == (fw.FLIGHT_THR_FRAC, fw.FLIGHT_THR_MIN, fw.FLIGHT_ALT_MIN_M) == (0.5, 0.08, 0.5)


class _FakeIndex:
    """只有 ``table(name)``(引擎 A 的 ``_throttle_airborne`` 用的唯一介面)。"""

    def __init__(self, tables):
        self._t = tables

    def table(self, name):
        return self._t.get(name)


def test_engine_a_throttle_airborne_is_the_flightwin_array_core():
    t = np.arange(0.0, 60.0, 0.1)
    tho = np.where((t >= 10) & (t < 50), 0.3, 0.0)
    alt = np.where((t >= 12) & (t < 50), 5.0, 0.0)
    ix = _FakeIndex({"CTUN": {"t": t, "ThO": tho, "Alt": alt}, "QTUN": {"t": t, "ThO": tho}})
    assert T._throttle_airborne(ix, 0.0, 60.0, None) == fw.throttle_airborne(t, tho, alt, 0.0, 60.0, None)
    assert T._throttle_airborne(ix, 0.0, 60.0, 0.1, quadplane=True) == fw.throttle_airborne(t, tho, None, 0.0, 60.0, 0.1)    # QuadPlane 用 QTUN(這裡沒有 Alt)
    assert T._throttle_airborne(_FakeIndex({}), 0.0, 60.0, None) is None and T._throttle_airborne(None, 0.0, 60.0, None) is None   # 沒有油門表 = 無法判斷


def test_engine_a_flight_intervals_use_the_shared_event_pairing(monkeypatch):
    """``flight_intervals`` 的起降事件配對呼叫 ``flightwin.event_airborne``(單一空中判斷),不是自己再寫一份。"""
    seen = []
    real = fw.event_airborne

    def spy(events, a, b):
        seen.append((list(events), a, b))
        return real(events, a, b)

    monkeypatch.setattr(T, "event_airborne", spy)
    from core.types import EV_EVENT, LogEvent
    ev = [LogEvent(t=20.0, kind=EV_EVENT, label="NOT_LANDED"), LogEvent(t=80.0, kind=EV_EVENT, label="LAND_COMPLETE")]
    ld = SimpleNamespace(index=None, sources=(), segments=[], events=ev)
    iv, _ = T.flight_intervals(ld, 0.0, 100.0)
    assert seen and seen[0][0] == [(20.0, True), (80.0, False)]
    assert iv == [(pytest.approx(22.0), pytest.approx(78.0))]                       # 起降各裁 2 s(引擎 A 的規則不變)


# ================================================================ 2. windows(合成 log)

@pytest.fixture(scope="module")
def tmp_logs(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("copter_logs")


@pytest.fixture(scope="module")
def copter(tmp_logs) -> Path:
    return dfsynth.make_copter_flight(tmp_logs / "copter.BIN")


@pytest.fixture(scope="module")
def quad(tmp_logs) -> Path:
    return dfsynth.make_flight(tmp_logs / "quad.BIN")


def test_copter_synthetic_windows_and_modes(copter):
    res = _seg(copter)
    assert res["vehicle"]["kind"] == "copter" and res["limitations"] == []
    assert _span(res, "armed") == [(10.0, 69.0)] and _span(res, "flying") == [(15.0, 65.0)]
    assert _kinds(res, "flying")[0]["detail"]["source"] == winmod.WINDOW_SRC_EV == "EV 28→17/18"
    names = [s["detail"]["name"] for s in _kinds(res, "mode")]
    assert names == ["STABILIZE", "LOITER", "LAND"]                                  # Copter 的 0 / 5 / 9;不是 Plane 表的 MANUAL / FBWA / MODE9
    assert all("?" not in n and "（" not in n for n in names) and _kinds(res, "mode")[0]["detail"]["names_source"] == V.COPTER_MODES_SOURCE
    assert not _kinds(res, "mode_vtol_fw_switch") and not _kinds(res, "qtun_trn_change")           # 多旋翼沒有 VTOL / 固定翼轉換
    assert {s["detail"]["message"] for s in _kinds(res, "pid_limit")} <= {"PIDR", "PIDP", "PIDY", "PIDA"}   # 多旋翼的 PID 訊息,不是 PIQx
    hov = _span(res, "steady_hover")
    assert len(hov) == 2 and all(15.0 < a and b < 65.0 and b - a >= 5.0 for a, b in hov)           # 只在空中、爬升 / 下降 / 操控的時段不算
    assert _kinds(res, "steady_hover")[0]["fields"] == ["RATE.R", "RATE.P", "RATE.Y", "CTUN.CRt", "CTUN.ThO／ThH"]
    in_flight = {(round(s["start_s"]), s["detail"]["in_flight"]) for s in _kinds(res, "pid_limit")}
    assert (10, "否") in in_flight and (30, "是") in in_flight                       # 地面怠速的 LIMIT 不能當成飛行中飽和


def test_copter_modes_never_use_the_plane_table(copter, quad):
    for n in range(0, 30):
        cop = firmware.mode_name(n, None, V.detect(V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 2.0})))
        assert "FBWA" not in cop and "MANUAL" not in cop and "?" not in cop, (n, cop)
    prof = _seg(copter)["vehicle"]["kind"]
    assert prof == "copter"
    cprof = DataFlashLog(copter).profile
    assert [firmware.mode_name(n, None, cprof) for n in (0, 2, 5, 9, 28)] == ["STABILIZE", "ALT_HOLD", "LOITER", "LAND", "TURTLE"]
    assert firmware.mode_name(0, None, cprof) != firmware.mode_name(0, None)         # 同一個編號:Copter 的 STABILIZE ≠ Plane 的 MANUAL
    assert firmware.mode_names_source(cprof) == V.COPTER_MODES_SOURCE and firmware.mode_names_source(None) == firmware.PLANE_MODES_SOURCE


def test_quadplane_mode_names_are_byte_identical_to_the_legacy_function(quad):
    """QuadPlane(以及沒有 profile)的每個編號、每種韌體狀態:新舊文字逐字相同(Hero 的 segments 黃金釘住它)。"""
    qprof = DataFlashLog(quad).profile
    assert qprof.kind == "quadplane"
    for fwid in (None, firmware.FirmwareId("ArduPlane", "4.8.0-dev", "874611aa", None, "VER", {}), firmware.FirmwareId("ArduPlane", "4.6.3", "3fc7011a", None, "VER", {}),
                 firmware.FirmwareId("ArduCopter", "4.6.1", "57591cb8", None, "VER", {})):
        for n in range(0, 40):
            assert firmware.mode_name(n, fwid, qprof) == firmware.mode_name(n, fwid) and firmware.mode_name(n, fwid, None) == firmware.mode_name(n, fwid)
    assert qprof.modes == firmware.PLANE_MODES_874611A and qprof.attitude_modes == firmware.Q_MODES


def test_quadplane_path_is_unchanged(quad):
    res = _seg(quad)
    assert res["vehicle"]["kind"] == "quadplane"
    assert _kinds(res, "flying")[0]["detail"] == {"source": "Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）"} and _kinds(res, "flying")[0]["fields"] == ["STAT.isFlying"]
    assert _kinds(res, "armed")[0]["detail"] == {} and _kinds(res, "armed")[0]["fields"] == ["ARM.ArmState"]
    assert {s["detail"]["message"] for s in _kinds(res, "pid_limit")} <= {"PIQR", "PIQP", "PIQY", "PIQA"}
    assert _kinds(res, "steady_hover")[0]["fields"][3:] == ["QTUN.CRt", "QTUN.ThO／ThH"]
    assert res["segments"] and res["limitations"] == []


@pytest.mark.parametrize("kw, armed_fields, fly_source, fly_span, limit_has", [
    ({}, ("ARM.ArmState",), "EV 28→17/18", (15.0, 65.0), None),
    ({"ev_flight": False}, ("ARM.ArmState",), "CTUN 油門+高度", (15.3, 64.7), None),                  # 沒有起降事件 → 油門 + 高度(15 s 起飛、爬升 5 s)
    ({"arm": False}, ("EV.Id",), "EV 28→17/18", (15.0, 65.0), None),                               # 沒有 ARM → EV 10 / 11
    ({"ev_arm": False, "ev_flight": False}, ("ARM.ArmState",), "CTUN 油門+高度", (15.3, 64.7), None),
    ({"arm": False, "ev_arm": False, "ev_flight": False}, None, "CTUN 油門+高度", (15.3, 64.7), "沒有 ARM 也沒有 EV 10／11"),       # 沒有解鎖證據:整份 log 搭配油門(同引擎 A)
])
def test_copter_evidence_fallback_chain(tmp_logs, kw, armed_fields, fly_source, fly_span, limit_has):
    p = dfsynth.make_copter_flight(tmp_logs / ("fb_" + "_".join(sorted(kw)) + ".BIN"), **kw)
    res = _seg(p)
    arm = _kinds(res, "armed")
    assert (tuple(arm[0]["fields"]) if arm else None) == armed_fields
    fly = _kinds(res, "flying")
    assert len(fly) == 1 and fly[0]["detail"]["source"] == fly_source
    assert (round(fly[0]["start_s"], 1), round(fly[0]["end_s"], 1)) == pytest.approx(fly_span, abs=0.15)
    assert (limit_has is None and res["limitations"] == []) or (limit_has and any(limit_has in x for x in res["limitations"]))
    assert len(_kinds(res, "steady_hover")) == 2                                                    # 不管哪種證據,懸停都找得到


@pytest.mark.parametrize("kw", [{"flight": False}, {"flight": False, "arm": False, "ev_arm": False}, {"flight": False, "ev_arm": False},
                                {"flight": False, "idle_thr": 0.15}])             # 最後一個:地面解鎖、油門在懸停水準(螺旋槳拆掉轉馬達)——油門 / 爬升率看起來像懸停,但沒有空中證據就不能算
def test_no_flight_evidence_means_no_windows_and_says_so(tmp_logs, kw):
    """地面 log(從未起飛 / 從未解鎖):不產生空中視窗、沒有懸停、限制字句寫明『請用 --t0/--t1 指定』;rate / balance / yaw 照常結束碼 0,視窗是空的。"""
    p = dfsynth.make_copter_flight(tmp_logs / ("ground_" + "_".join(sorted(kw)) + ".BIN"), **kw)
    res = _seg(p)
    assert _kinds(res, "flying") == [] and _kinds(res, "steady_hover") == []
    assert any(winmod.NO_EVIDENCE_SENTENCE in x for x in res["limitations"]) and winmod.NO_EVIDENCE_SENTENCE == "沒有解鎖/起飛證據,請用 --t0/--t1 指定"
    assert segments.mode_windows(res, flying_only=True) == []                                      # 地面的模式時段不再被當成飛行
    assert all(s["detail"]["in_flight"].startswith("未知") for s in _kinds(res, "pid_limit"))
    out = tmp_logs / "out_ground"
    for cmd in ("segments", "rate", "balance", "yaw"):
        assert main([cmd, str(p), "--out", str(out / cmd)]) == 0
    with DataFlashLog(p) as log:
        r = rate.analyze(log)
    assert r["windows"] == [] and any(winmod.NO_EVIDENCE_SENTENCE in x for x in r["segment_limitations"])


def test_manual_window_is_the_users_responsibility(tmp_logs):
    """沒有空中證據時,rate 仍可用 --t0/--t1 手動指定(視窗標籤『指定區間』;不被『沒有證據』擋住)。"""
    p = dfsynth.make_copter_flight(tmp_logs / "manual.BIN", flight=False)
    with DataFlashLog(p) as log:
        r = rate.analyze(log, t0=20.0, t1=40.0)
    assert [w["label"] for w in r["windows"]] == ["指定區間"] and winmod.WINDOW_SRC_MANUAL == "手動區間(未驗證在空中)"


def test_landing_tail_warning(tmp_logs):
    """FC 沒認出落地(EV 17 / 18 太晚):油門已歸零的尾巴 > 3 s 時警告(限制字句 + 區段細節),視窗本身不改。"""
    late = _seg(dfsynth.make_copter_flight(tmp_logs / "late.BIN", land_ev_delay_s=5.0))
    fly = _kinds(late, "flying")[0]
    assert fly["end_s"] == pytest.approx(69.0) and fly["detail"]["throttle_zero_from_s"] == pytest.approx(65.0) and fly["detail"]["ground_tail_s"] == pytest.approx(4.0)
    assert any(winmod.LANDING_MISSING_SENTENCE in x for x in late["limitations"]) and winmod.LANDING_MISSING_SENTENCE == "落地偵測缺失,視窗尾端可能含地面段"
    ok = _seg(dfsynth.make_copter_flight(tmp_logs / "ontime.BIN"))
    assert "throttle_zero_from_s" not in _kinds(ok, "flying")[0]["detail"] and ok["limitations"] == []


def test_tail_note_rules():
    t = np.arange(0.0, 40.0, 0.1)
    alt = np.where(t < 30, 8.0, 0.2)
    tho = np.where(t < 30, 0.15, 0.0)
    assert winmod.tail_note(t, tho, alt, 0.0, 40.0) == {"throttle_zero_from_s": pytest.approx(30.0), "ground_tail_s": pytest.approx(10.0)}
    assert winmod.tail_note(t, tho, alt, 0.0, 32.0) is None                                          # 尾巴只有 2 s(<= 3 s):不警告
    assert winmod.tail_note(t, tho, np.full(t.size, 2.0), 0.0, 40.0) is None                          # 從來沒到過 3 m(室內低空飛行):無法判斷,不警告
    assert winmod.tail_note(t, tho, None, 0.0, 40.0) is None                                          # 沒有高度
    blip = tho.copy()
    blip[(t >= 30) & (t < 30.5)] = 0.0
    blip[(t >= 30.5) & (t < 31.0)] = 0.1
    assert winmod.tail_note(t, np.where(t < 30, 0.15, np.where(t < 36, 0.1, 0.0)), alt, 0.0, 40.0)["throttle_zero_from_s"] == pytest.approx(36.0)   # 歸零要持續 >= 1 s、從最後一次高處之後算
    assert winmod.tail_note(t[:2], tho[:2], alt[:2], 0.0, 40.0) is None


def test_crt_unit_regression_synthetic(copter, tmp_logs, monkeypatch):
    """``CTUN.CRt`` 的原始整數是 cm/s:先依 FMTU 換成 m/s 才拿去比 0.5 m/s 的懸停門檻。把原始值當 m/s,懸停會全部消失(log 124:6 段 → 0 段)。"""
    with DataFlashLog(copter) as log:
        raw = log.read("CTUN", ("CRt",))["CRt"]
        t, crt, note = winmod.climb_rate_mps(log, "CTUN")
    assert note is None and np.abs(raw).max() == dfsynth.CT_DESCEND_CRT_RAW * -1 and np.abs(crt).max() == pytest.approx(1.7)
    hover = crt[(t > 25) & (t < 55)]
    assert np.abs(hover).max() == pytest.approx(dfsynth.CT_HOVER_CRT_RAW / 100.0) and np.abs(raw[(t > 25) & (t < 55)]).max() == dfsynth.CT_HOVER_CRT_RAW
    assert len(_kinds(_seg(copter), "steady_hover")) == 2

    def raw_as_mps(log, msg):                                       # 迴歸:跳過換算,把 cm/s 的原始整數當 m/s
        d = log.read(msg, ("CRt",))
        return d["t"], d["CRt"].astype(float), None

    monkeypatch.setattr(winmod, "climb_rate_mps", raw_as_mps)
    assert _kinds(_seg(copter), "steady_hover") == []               # 8 cm/s 被當成 8 m/s:沒有任何懸停


def test_crt_without_fmtu_falls_back_to_the_arducopter_convention(tmp_logs):
    p = dfsynth.make_copter_flight(tmp_logs / "nofmtu.BIN", crt_fmtu=False)
    with DataFlashLog(p) as log:
        assert log.info("CTUN").field("CRt").mult is None
        t, crt, note = winmod.climb_rate_mps(log, "CTUN")
    assert note and "沒有 FMTU" in note and np.abs(crt).max() == pytest.approx(1.7)
    res = _seg(p)
    assert len(_kinds(res, "steady_hover")) == 2 and any("沒有 FMTU" in x for x in res["limitations"])


def test_qtun_crt_is_untouched(quad):
    with DataFlashLog(quad) as log:
        t, crt, note = winmod.climb_rate_mps(log, "QTUN")
        direct = log.read("QTUN", ("CRt",))["CRt"]
    assert note is None and np.array_equal(crt, direct)             # QTUN.CRt 是 c 格式(讀出來已是 m/s):不再換算


class _StubLog:
    """只有 ``has / read / time_span``(``windows.armed_spans`` 用到的介面)的假 log,測第一筆 ARM 是上鎖的情況。"""

    def __init__(self, t, state, span):
        self._t, self._s, self._span = np.asarray(t, float), np.asarray(state, np.uint8), span

    def has(self, name, fields=()):
        return name == "ARM"

    def read(self, name, fields=()):
        return {"t": self._t, "ArmState": self._s}

    def time_span(self):
        return self._span


@pytest.mark.parametrize("t, state, want", [
    ([182.0, 263.0, 325.0], [0, 1, 0], [(62.0, 182.0, True), (263.0, 325.0, False)]),               # E-ARM-FIRST:log 開始時已解鎖,補 [log 起點, 第一筆上鎖]
    ([263.0, 325.0], [1, 0], [(263.0, 325.0, False)]),
    ([62.0, 100.0], [0, 1], [(100.0, 340.0, False)]),                                                 # 第一筆上鎖就在 log 起點:沒有東西可補
    ([300.0], [1], [(300.0, 340.0, False)]),
    ([200.0], [0], [(62.0, 200.0, True)]),
])
def test_first_arm_row_being_a_disarm_adds_the_leading_span(t, state, want):
    prof = V.detect(V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 1.0}))
    spans, lim = winmod.armed_spans(_StubLog(t, state, (62.0, 340.0)), prof, (62.0, 340.0))
    assert lim == [] and [(s.t0, s.t1, "note" in s.detail) for s in spans] == want
    assert all(s.source == "ARM" and s.fields == ("ARM.ArmState",) for s in spans)


def test_quadplane_armed_falls_back_to_stat_armed_and_says_so_when_nothing_is_left(tmp_logs):
    p = dfsynth.make_flight(tmp_logs / "noarm.BIN", include={"VER", "MSG", "PARM", "MODE", "STAT", "RATE", "QTUN"})
    armed = _kinds(_seg(p), "armed")
    assert len(armed) == 1 and armed[0]["fields"] == ["STAT.Armed"] and armed[0]["detail"] == {"source": "STAT 取樣，邊界誤差 ≤ 1 個 STAT 週期"}
    assert (armed[0]["start_s"], armed[0]["end_s"]) == pytest.approx((dfsynth.T_ARM, dfsynth.T_DISARM), abs=0.25)
    bare = _seg(dfsynth.make_flight(tmp_logs / "bare.BIN", include={"VER", "MSG", "PARM", "RATE", "QTUN"}))
    assert not _kinds(bare, "armed") and "沒有 ARM 也沒有 STAT.Armed：無法切出解鎖區間" in bare["limitations"]            # QuadPlane 的限制字句逐字不變(不提 EV)
    assert "沒有 STAT.isFlying：離地／落地只能從高度推估，本版未做" in bare["limitations"]


def test_mode_windows_strict_for_multicopter_legacy_for_the_rest():
    res = {"vehicle": {"kind": "copter"}, "segments": [{"kind": "mode", "start_s": 0.0, "end_s": 100.0, "detail": {"name": "LOITER"}}]}
    assert segments.mode_windows(res, flying_only=True) == []                                        # 多旋翼沒有 flying 區段 = 沒有視窗
    assert segments.mode_windows(res, flying_only=False) == [(0.0, 100.0, "LOITER")]
    res["segments"].append({"kind": "flying", "start_s": 10.0, "end_s": 20.0, "detail": {}})
    assert segments.mode_windows(res, flying_only=True) == [(10.0, 20.0, "LOITER")]
    legacy = {"vehicle": {"kind": "quadplane"}, "segments": [{"kind": "mode", "start_s": 0.0, "end_s": 100.0, "detail": {"name": "QHOVER"}}]}
    assert segments.mode_windows(legacy, flying_only=True) == [(0.0, 100.0, "QHOVER")]               # 現行行為:沒有 flying 資料就整段都算
    assert segments.mode_windows({"segments": legacy["segments"]}, flying_only=True) == [(0.0, 100.0, "QHOVER")]      # 舊格式(沒有 vehicle 鍵)照舊


# ---------------------------------------------------------------- identify():機型 / 版本字串只在 detect 解析一次

def _legacy_identify(log):
    """Stage 4 之前的 ``firmware.identify``(自己用一份正規表示式解析),當作新版委派給 ``log.profile`` 的對拍基準。"""
    import re
    ver_re = re.compile(r"(ArduPlane|ArduCopter|ArduRover|ArduSub|AntennaTracker|Blimp)\s+V(\d+\.\d+\.\d+[-\w]*)\s*\(([0-9a-fA-F]{6,8})\)")
    raw = {}
    if log.has("VER"):
        d = log.read("VER")
        row = {k: (v[0].item() if hasattr(v[0], "item") else v[0]) for k, v in d.items() if len(v)}
        raw["VER"] = row
        m = ver_re.search(str(row.get("FWS", "")))
        gh = row.get("GH")
        git = f"{int(gh):08x}" if isinstance(gh, int) and gh else (m.group(3).lower() if m else None)
        if m or git:
            return firmware.FirmwareId(m.group(1) if m else None, m.group(2) if m else None, git, None, "VER", raw)
    for _t, text in log.text_messages()[:80]:
        m = ver_re.search(text)
        if m:
            raw["MSG"] = text
            return firmware.FirmwareId(m.group(1), m.group(2), m.group(3).lower(), None, "MSG", raw)
    return firmware.FirmwareId(None, None, None, None, "未知", raw)


@pytest.mark.parametrize("make", [
    lambda p: dfsynth.make_flight(p),
    lambda p: dfsynth.make_flight(p, git=0x12345678, fws="ArduPlane V4.6.3 (12345678)"),
    lambda p: dfsynth.make_flight(p, git=0x0ABCDEF0, fws="ArduPlane V4.6.3 (12345678)"),          # GH 與字串裡的 hash 不同:以 GH 為準(舊行為)
    lambda p: dfsynth.make_flight(p, git=0, fws="ArduPlane V4.6.3 (12345678)"),                  # GH = 0:hash 取自字串
    lambda p: dfsynth.make_flight(p, git=0x0ABCDEF0, fws="garbage"),                              # VER 有 GH 但字串不是版本:只有 hash
    lambda p: dfsynth.make_flight(p, git=0, fws="garbage"),                                        # 什麼都沒有
    lambda p: dfsynth.make_flight(p, include={"MSG", "RATE"}),                                     # 沒有 VER:取自開機 MSG
    lambda p: dfsynth.make_flight(p, include={"RATE"}),                                            # 沒有 VER 也沒有 MSG
    lambda p: dfsynth.make_copter_flight(p),
    lambda p: dfsynth.make_copter_flight(p, fws="ArduCopter V4.5.7 (2a3dc4b7)", git=0x2A3DC4B7),
    lambda p: dfsynth.make_copter_flight(p, include={"MSG", "ARM"}),
], ids=["quad", "quad-4.6.3", "quad-gh-differs", "quad-gh0", "ver-gh-only", "ver-nothing", "msg-only", "bare", "copter", "copter-4.5.7", "copter-msg-only"])
def test_identify_delegates_to_the_profile_without_changing_results(make, tmp_logs, request):
    p = make(tmp_logs / (request.node.callspec.id + ".BIN"))
    with DataFlashLog(p) as log:
        new, old = firmware.identify(log), _legacy_identify(log)
    assert (new.vehicle, new.version, new.git_hash, new.board, new.source) == (old.vehicle, old.version, old.git_hash, old.board, old.source)
    assert new.verified == old.verified and new.label() == old.label()
    assert new.raw.get("VER") == old.raw.get("VER") and ("MSG" in new.raw) == ("MSG" in old.raw)


def test_identify_ignores_the_vehicle_override(copter):
    """``--vehicle`` 只改機型判斷,不改韌體字串的解析:identify 看到的永遠是 log 自己寫的。"""
    with DataFlashLog(copter, vehicle="quadplane") as log:
        assert log.profile.kind == "quadplane" and log.profile.overridden
        fwid = firmware.identify(log)
    assert (fwid.vehicle, fwid.version, fwid.git_hash) == ("ArduCopter", "4.6.1", "57591cb8")


# ================================================================ 3. 真實 log(缺檔略過)

_SEG_CACHE: dict[str, dict] = {}


def _real_seg(key: str) -> dict:
    path = real_logs.require(key)
    if key not in _SEG_CACHE:
        _SEG_CACHE[key] = _seg(path)
    return _SEG_CACHE[key]


def test_real_124_modes_windows_and_hover():
    res = _real_seg("124")
    assert res["vehicle"]["kind"] == "copter" and res["vehicle"]["confidence"] == "high"
    mode_names = {s["detail"]["name"] for s in _kinds(res, "mode")}
    assert mode_names == {"STABILIZE", "LOITER"}                                                      # 絕不出現 FBWA? / MANUAL?
    armed, flying = _span(res, "armed"), _span(res, "flying")
    assert len(armed) == 2 and armed[0] == pytest.approx((343.4, 627.3), abs=1.0) and armed[1] == pytest.approx((881.3, 1270.3), abs=1.0)
    assert len(flying) == 2 and flying[0] == pytest.approx((348.8, 624.6), abs=1.0) and flying[1] == pytest.approx((887.2, 1270.3), abs=1.0)
    hov = _span(res, "steady_hover")
    assert len(hov) == 6 and hov[1] == pytest.approx((916.9, 1056.8), abs=1.0)                        # 6 段(±1);飛行 2 的第一段約 916.9–1056.8 s
    assert [h for h in hov if 340 < h[0] < 630] == [pytest.approx((385.1, 574.5), abs=1.0)]           # 飛行 1 的一段
    assert _kinds(res, "pid_limit") and {s["detail"]["message"] for s in _kinds(res, "pid_limit")} <= {"PIDR", "PIDP", "PIDY", "PIDA"}
    assert not any("沒有 STAT" in x for x in res["limitations"])
    assert not _kinds(res, "mode_vtol_fw_switch")
    # 落地尾巴:飛行 2 在 1263.4 s 落地、FC 沒認出(EV 17 在 1270.3 s):油門 1264.1 s 起歸零 → 警告,視窗終點不變;飛行 1(EV 17 與油門歸零同時)不警告
    assert "throttle_zero_from_s" not in _kinds(res, "flying")[0]["detail"]
    tail = _kinds(res, "flying")[1]["detail"]
    assert tail["throttle_zero_from_s"] <= 1264.5 and tail["ground_tail_s"] > 3.0
    assert any(winmod.LANDING_MISSING_SENTENCE in x for x in res["limitations"])


def test_real_124_crt_is_metres_per_second_only_after_the_physical_conversion(monkeypatch):
    """log 124:``CTUN.CRt`` 原始整數 p95 約 107(cm/s);換算後 p95 約 1.07 m/s。把原始值當 m/s,steady_hover 從 6 段變 0 段。"""
    path = real_logs.require("124")
    base = _real_seg("124")
    assert len(_kinds(base, "steady_hover")) == 6
    with DataFlashLog(path) as log:
        t, crt, note = winmod.climb_rate_mps(log, "CTUN")
        raw = np.abs(log.read("CTUN", ("CRt",))["CRt"])
    assert note is None and float(np.percentile(np.abs(crt), 95)) == pytest.approx(float(np.percentile(raw, 95)) / 100.0) and 0.9 < float(np.percentile(np.abs(crt), 95)) < 1.3

    def raw_as_mps(log, msg):
        d = log.read(msg, ("CRt",))
        return d["t"], d["CRt"].astype(float), None

    monkeypatch.setattr(winmod, "climb_rate_mps", raw_as_mps)
    assert _kinds(_seg(path), "steady_hover") == []


def test_real_124_inventory_rows():
    path = real_logs.require("124")
    inv = inventory.inventory_bin(path)
    assert inv["vehicle"]["kind"] == "copter"
    a = inv["analyses"]
    assert a["模式與事件切段"]["ok"] and a["rate 追蹤（C）"]["ok"] and a["PID 各項與 LIMIT 旗標（C）"]["ok"] and a["垂直（E）"]["ok"]
    assert a["轉換（H）"]["na"] and not a["轉換（H）"]["ok"] and a["轉換（H）"]["missing"] == []
    assert all("VTOL" not in k for k in a)                                                          # 中性標籤
    assert {m["name"] for m in inv["modes"]} == {"STABILIZE", "LOITER"}


@pytest.mark.parametrize("key", BENCH)
def test_real_bench_logs_have_no_windows_and_say_so(key):
    res = _real_seg(key)
    assert res["vehicle"]["kind"] == "copter"
    assert _kinds(res, "flying") == [] and _kinds(res, "armed") == [] and _kinds(res, "steady_hover") == []
    assert any(winmod.NO_EVIDENCE_SENTENCE in x for x in res["limitations"])
    assert segments.mode_windows(res, flying_only=True) == []
    assert not {s["detail"]["name"] for s in _kinds(res, "mode")} & {"MANUAL", "FBWA"} and all("?" not in s["detail"]["name"] for s in _kinds(res, "mode"))


def test_real_bench_log_runs_every_subcommand_with_exit_code_zero(tmp_path):
    path = real_logs.require("120")
    for cmd in ("inventory", "segments", "rate", "balance", "yaw"):
        assert main([cmd, str(path), "--out", str(tmp_path / cmd)]) == 0
    r = json.loads((tmp_path / "rate" / "rate.json").read_text(encoding="utf-8"))
    assert r["windows"] == [] and any(winmod.NO_EVIDENCE_SENTENCE in x for x in r["segment_limitations"])
    assert json.loads((tmp_path / "balance" / "balance.json").read_text(encoding="utf-8"))["windows"] == []


def test_real_121_windows_stop_at_the_end_of_the_armed_period():
    res = _real_seg("121")
    assert _span(res, "armed") == [pytest.approx((243.9, 633.1), abs=0.05)]
    flying = _span(res, "flying")
    assert len(flying) == 1 and flying[0] == pytest.approx((251.1, 630.3), abs=0.1)
    mw = segments.mode_windows(res, flying_only=True)
    assert mw and max(b for _a, b, _n in mw) <= 633.1 + 1e-6                                          # 以前是 3585 s(最後一個模式一路延伸到 log 結尾)
    assert {n for _a, _b, n in mw} == {"LOITER", "LAND", "ALT_HOLD"}
    assert not any(winmod.LANDING_MISSING_SENTENCE in x for x in res["limitations"])                  # EV 17 與油門歸零同時:沒有疑慮


def test_real_hero_segments_unchanged_except_the_leading_armed_span():
    res = _real_seg("hero")
    assert res["vehicle"]["kind"] == "quadplane"
    armed = _kinds(res, "armed")
    assert [(round(s["start_s"], 2), round(s["end_s"], 2)) for s in armed] == [(62.18, 182.01), (263.37, 324.93)]
    assert "note" in armed[0]["detail"] and armed[1]["detail"] == {}
    with DataFlashLog(real_logs.require("hero")) as log:                                              # 獨立的佐證:STAT.Armed 在同一段也是解鎖狀態
        d = log.read("STAT", ("Armed",))
        first = d["t"][np.flatnonzero(d["Armed"] > 0)[0]]
    assert abs(first - armed[0]["start_s"]) < 0.5
    assert {s["detail"]["message"] for s in _kinds(res, "pid_limit")} <= {"PIQR", "PIQP", "PIQY", "PIQA"}       # PIDR/PIDP/PIDY 在 QuadPlane 是固定翼控制器,不納入
    assert Counter(s["kind"] for s in res["segments"])["flying"] >= 1 and not _kinds(res, "flying")[0]["detail"].get("throttle_zero_from_s")


def test_real_sim_bins_use_event_flight_windows():
    for key, n in (("sample_sim.bin", 1), ("sample_multi_flight.bin", 2)):
        p = ROOT / "output" / key
        if not p.is_file():
            pytest.skip(f"{key} 不在這台機器上")
        res = _seg(p)
        assert res["vehicle"]["kind"] == "copter" and len(_kinds(res, "flying")) == n
        assert all(s["detail"]["source"] == "EV 28→17/18" for s in _kinds(res, "flying"))
