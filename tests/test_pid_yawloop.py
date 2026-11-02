"""yaw 串級擺動診斷（``pid_advisor.yawloop``）。資料全部是**合成**的（``dfsynth.make_yaw_flight``，解析真值已知），
只證明程式算對、不代表任何實機行為。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import math

import numpy as np
import pytest

from tests import pid_dfsynth as dfsynth  # noqa: E402
from pid_advisor import api, rate, segments, yawloop  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

K_TRUE = 157.0  # deg/s² 每單位輸出
K_OUTER = 4.5
PULSES = ((40.0, 1.0, 30.0), (55.0, 1.0, -30.0), (70.0, 1.0, 30.0), (85.0, 1.0, -30.0), (100.0, 1.0, 30.0), (115.0, 1.0, -30.0))


def truth(p_gain: float) -> dict[str, float]:
    wr = p_gain * math.radians(K_TRUE)
    return {"omega_r": wr, "fn_hz": math.sqrt(K_OUTER * wr) / (2 * math.pi), "zeta": 0.5 * math.sqrt(wr / K_OUTER)}


@pytest.fixture(scope="module")
def low_p(tmp_path_factory):
    return dfsynth.make_yaw_flight(tmp_path_factory.mktemp("yaw") / "low.BIN", p_gain=0.18, pulses=PULSES)


@pytest.fixture(scope="module")
def high_p(tmp_path_factory):
    return dfsynth.make_yaw_flight(tmp_path_factory.mktemp("yaw") / "high.BIN", p_gain=0.5, pulses=PULSES)


@pytest.fixture(scope="module")
def low_res(low_p):
    with DataFlashLog(low_p) as log:
        return yawloop.analyze(log)


@pytest.fixture(scope="module")
def high_res(high_p):
    with DataFlashLog(high_p) as log:
        return yawloop.analyze(log)


def one_window(res):
    ws = [w for w in res["windows"] if not w.get("skipped")]
    assert len(ws) == 1
    return ws[0]


def test_cascade_model_formula():
    m = yawloop.cascade_model(0.18, 4.5, 157.0)
    t = truth(0.18)
    assert m["omega_r_1ps"] == pytest.approx(t["omega_r"])
    assert m["fn_hz"] == pytest.approx(t["fn_hz"])
    assert m["zeta"] == pytest.approx(t["zeta"])
    assert m["inner_over_outer"] == pytest.approx(t["omega_r"] / 4.5)


def test_zeta_from_acf_recovers_analytic_damping():
    dt = 0.005
    tau = np.arange(0, 30, dt)
    for zeta, fn in ((0.10, 0.25), (0.20, 0.25), (0.35, 0.4)):
        wn = 2 * math.pi * fn
        wd = wn * math.sqrt(1 - zeta ** 2)
        acf = np.exp(-zeta * wn * tau) * (np.cos(wd * tau) + zeta * wn / wd * np.sin(wd * tau))
        r = yawloop.zeta_from_acf(acf, dt)
        assert r["zeta"] == pytest.approx(zeta, rel=0.05)
        assert r["period_from_acf_s"] == pytest.approx(1 / (fn * math.sqrt(1 - zeta ** 2)), rel=0.02)


def test_zeta_from_acf_says_so_when_not_oscillatory():
    tau = np.arange(0, 20, 0.005)
    r = yawloop.zeta_from_acf(np.exp(-tau / 2), 0.005)
    assert r["zeta"] is None and "負谷" in r["reason"]


def test_ringing_frequency_and_damping_match_truth(low_res):
    w = one_window(low_res)
    t = truth(0.18)
    assert w["ringing"]["single_tone"]
    assert w["ringing"]["f_hz"] == pytest.approx(t["fn_hz"], rel=0.15)
    pz = low_res["pooled"]
    assert pz["reliable"]
    # 自相關阻尼是粗估（白雜訊假設、有限樣本）：合成測試落在真值的 0.5～1.3 倍
    assert 0.5 * t["zeta"] <= pz["zeta"] <= 1.3 * t["zeta"]


def test_inner_loop_bandwidth_from_stick_pulses(low_res):
    sp = low_res["stick_pulses"]
    assert sp["n_events"] == len(PULSES) and sp["n_used"] >= 5
    # 合成測試偏高約 10%，容許 ±25%
    assert sp["omega_r_median_1ps"] == pytest.approx(truth(0.18)["omega_r"], rel=0.25)
    assert sp["tau_median_s"] == pytest.approx(1 / sp["omega_r_median_1ps"])


def test_authority_is_close_but_biased_low(low_res):
    k = one_window(low_res)["authority"]
    assert 0.7 * K_TRUE <= k["k_used_dps2"] <= 1.1 * K_TRUE
    cs = k["cross_spectral"]
    assert cs["phase_ok"] and cs["coherence"] > 0.8  # 積分器：相位接近 −90°


def test_cascade_model_is_consistent_with_observation(low_res):
    c = one_window(low_res)["cascade"]
    assert c["consistent"] is True
    assert c["omega_r_1ps"] == pytest.approx(truth(0.18)["omega_r"], rel=0.25)
    assert c["inputs"]["K_source"] == "實測 err→YDes"
    rows = c["sensitivity"]["rows"]
    base = next(r for r in rows if r["P_scale"] == 1.0 and r["K_scale"] == 1.0)
    assert base["zeta"] == pytest.approx(c["zeta"])
    # 敏感度：P 變大或 K 變小，預測阻尼都變大
    assert next(r for r in rows if r["P_scale"] == 2.0 and r["K_scale"] == 1.0)["zeta"] > base["zeta"]
    assert next(r for r in rows if r["P_scale"] == 1.0 and r["K_scale"] == 0.5)["zeta"] > base["zeta"]


def test_target_to_actual_lag_is_quarter_period_not_inner_loop_delay(low_p, low_res):
    """桿在中位時 YDes→Y 的延遲 ≈ 擺動週期 1/4（外環運動學），而內環其實沒有純延遲（受控體是積分器、沒有延遲）。"""
    q = one_window(low_res)["quadrature"]
    assert q["matches_quarter_period"] is True and q["reliable"]
    assert 0.7 * q["quarter_period_s"] <= q["lag_s"] <= 1.3 * q["quarter_period_s"]
    with DataFlashLog(low_p) as log:
        r = rate.analyze(log, max_lag_s=3.0)
    lag = r["windows"][0]["axes"]["yaw"]["lag"]
    assert lag["near_quarter_period"] is True and lag["reliable"]
    assert "※" in rate.to_report(r)


def test_higher_p_gives_faster_inner_loop_and_more_damping(low_res, high_res):
    lo, hi = low_res["stick_pulses"]["omega_r_median_1ps"], high_res["stick_pulses"]["omega_r_median_1ps"]
    assert hi / lo == pytest.approx(0.5 / 0.18, rel=0.25)
    assert high_res["pooled"]["zeta"] > low_res["pooled"]["zeta"]
    assert one_window(high_res)["ringing"]["f_hz"] > one_window(low_res)["ringing"]["f_hz"]
    assert one_window(high_res)["error"]["std_deg"] < one_window(low_res)["error"]["std_deg"]


def test_stick_pulses_without_stick_activity():
    t = np.arange(0, 30, 0.005)
    r = yawloop.stick_pulses(t, np.zeros_like(t), np.zeros_like(t), t[::4], np.full(t[::4].size, 1500.0), centre=1500.0)
    assert r["n_events"] == 0 and "沒有偏離中位" in r["reason"]


def test_stick_pulses_respects_windows(low_p):
    with DataFlashLog(low_p) as log:
        rt = log.read("RATE", ("YDes", "Y"))
        rc = log.read("RCIN", ("C4",))
    args = (rt["t"], rt["YDes"], rt["Y"], rc["t"], rc["C4"].astype(float))
    assert yawloop.stick_pulses(*args, centre=1500.0, windows=[(30.0, 60.0)])["n_events"] == 2  # 40 s、55 s 兩次
    assert yawloop.stick_pulses(*args, centre=1500.0, windows=[(0.0, 5.0)])["n_events"] == 0


def test_missing_ang_is_reported_not_crashed(tmp_path):
    p = dfsynth.make_flight(tmp_path / "noang.BIN", include={"VER", "MSG", "RATE", "MODE", "ARM", "STAT"})
    with DataFlashLog(p) as log:
        res = yawloop.analyze(log)
    assert res["windows"] == [] and "ANG" in res["error"]
    assert "無法分析" in yawloop.to_report(res)


def test_wrap_around_heading_is_handled(low_res):
    # 合成的目標機頭起點 355°，擺動會跨過 360°：誤差必須是小角度，而不是 ±360° 的跳變
    e = one_window(low_res)["error"]
    assert e["ptp_deg"] < 60.0 and abs(e["p1_deg"]) < 30.0 and abs(e["p99_deg"]) < 30.0


def test_cli_writes_json_and_markdown_and_refuses_beside_raw(low_p, tmp_path):
    out = tmp_path / "out"
    assert main(["yaw", str(low_p), "--out", str(out)]) == 0
    data = json.loads((out / "yaw.json").read_text(encoding="utf-8"))
    assert data["unchanged_after_read"] is True and data["pooled"]["zeta"] is not None
    md = (out / "yaw.md").read_text(encoding="utf-8")
    assert "桿脈衝" in md and "合併估計" in md and "不是建議值" in md
    with pytest.raises(SystemExit):
        main(["yaw", str(low_p), "--out", str(low_p.parent)])


def test_explicit_interval_skips_short_windows(low_p):
    with DataFlashLog(low_p) as log:
        res = yawloop.analyze(log, t0=40.0, t1=50.0)
    assert res["windows"][0]["skipped"] and "15" in res["windows"][0]["skipped"]


# ---- 離地高度（POS.RelHomeAlt）：區段高度統計、是否定高、桿脈衝依高度分組 ----

@pytest.fixture(scope="module")
def alt_flat(tmp_path_factory):
    return dfsynth.make_yaw_flight(tmp_path_factory.mktemp("yawalt") / "flat.BIN", pulses=PULSES, alt_profile=lambda t: 4.0)


@pytest.fixture(scope="module")
def alt_step(tmp_path_factory):
    # 前半（< 75 s）1 m、後半 5 m：區段高度範圍 4 m，不是定高；3 次脈衝在低處、3 次在高處
    return dfsynth.make_yaw_flight(tmp_path_factory.mktemp("yawalt") / "step.BIN", pulses=PULSES, alt_profile=lambda t: 1.0 if t < 75.0 else 5.0)


def test_altitude_is_reported_and_steady_when_flat(alt_flat):
    with DataFlashLog(alt_flat) as log:
        res = yawloop.analyze(log)
    w = one_window(res)
    al = w["altitude"]
    assert al["median_m"] == pytest.approx(4.0) and al["steady"] is True and al["frac_above_split"] == pytest.approx(1.0)
    ba = res["stick_pulses"]["by_altitude"]
    assert ba["below"]["n"] == 0 and ba["above"]["n"] == res["stick_pulses"]["n_used"] >= 5
    assert all(ev["alt_m"] == pytest.approx(4.0) for ev in res["stick_pulses"]["events"])
    md = yawloop.to_report(res)
    assert "離地高度（POS.RelHomeAlt）：中位 4.00 m" in md and "不是定高" not in md


def test_altitude_change_inside_a_window_is_flagged_and_pulses_are_split(alt_step):
    with DataFlashLog(alt_step) as log:
        res = yawloop.analyze(log)
    w = one_window(res)
    assert w["altitude"]["steady"] is False and w["altitude"]["range_m"] == pytest.approx(4.0)
    ba = res["stick_pulses"]["by_altitude"]
    assert ba["below"]["n"] == 3 and ba["above"]["n"] == 3
    md = yawloop.to_report(res)
    assert "不是定高懸停" in md and "依離地高度分組" in md


def test_missing_pos_is_said_not_assumed(low_res):
    assert one_window(low_res)["altitude"] is None
    assert low_res["stick_pulses"].get("by_altitude") is None
    assert "沒有 `POS.RelHomeAlt`" in yawloop.to_report(low_res)


def test_altitude_stats_ignores_nan_and_reports_empty_windows():
    t = np.arange(0.0, 10.0, 0.1)
    h = np.where(t < 5.0, np.nan, 2.0)
    al = yawloop.altitude_stats(t, h, 0.0, 10.0)
    assert al["median_m"] == pytest.approx(2.0) and al["steady"] is True and al["frac_above_split"] == 0.0
    assert yawloop.altitude_stats(t, np.full_like(t, np.nan), 0.0, 10.0) is None
    assert yawloop.altitude_stats(t, h, 20.0, 30.0) is None


def test_pulses_without_valid_altitude_are_counted_as_unassigned(low_p):
    with DataFlashLog(low_p) as log:
        rt = log.read("RATE", ("YDes", "Y"))
        rc = log.read("RCIN", ("C4",))
    nan_alt = (np.array([0.0, 200.0]), np.array([np.nan, np.nan]))
    sp = yawloop.stick_pulses(rt["t"], rt["YDes"], rt["Y"], rc["t"], rc["C4"].astype(float), centre=1500.0, alt=nan_alt)
    ba = sp["by_altitude"]
    assert ba["below"]["n"] == 0 and ba["above"]["n"] == 0 and ba["unassigned"] == sp["n_used"] >= 5
    assert all(ev["alt_m"] is None for ev in sp["events"])


def test_missing_valid_altitude_in_a_window_is_said_apart_from_missing_pos(tmp_path):
    p = dfsynth.make_yaw_flight(tmp_path / "nan.BIN", pulses=PULSES, alt_profile=lambda t: float("nan"))
    with DataFlashLog(p) as log:
        res = yawloop.analyze(log)
    w = one_window(res)
    assert w["altitude"] is None and "沒有有效" in w["altitude_note"]
    md = yawloop.to_report(res)
    assert "沒有有效（非 NaN）" in md and "沒有 `POS.RelHomeAlt`" not in md


def test_pulses_too_close_to_the_end_of_the_data_say_why():
    t = np.arange(0.0, 10.0, 0.005)
    rc_t = np.arange(0.0, 10.0, 0.02)
    rc = np.where(rc_t >= 9.9, 1650.0, 1500.0)  # 脈衝在資料尾端：窗口樣本 < 100
    sp = yawloop.stick_pulses(t, np.zeros_like(t), np.zeros_like(t), rc_t, rc, centre=1500.0)
    assert sp["n_events"] == 0 and "樣本不足" in sp["reason"]
    md = yawloop.to_report({"file": "x", "sha256": "0", "firmware": "f", "params_used": {}, "windows": [], "pooled": {}, "stick_pulses": sp, "segment_limitations": []})
    assert "樣本不足" in md and "沒有桿量資料" not in md


# ================================================================ Stage 8:多旋翼分支(合成 Copter 架次,解析真值同一套)
# 真實 log(124 / 121)的數字在 tests/test_pid_copter_real.py。

#: 地面的桿量:解鎖(11 s,+420 µs)與上鎖(143 s,−420 µs)——只寫進 RCIN、不餵給動力學(飛機在地面不會轉)
GROUND_GESTURES = ((11.0, 2.0, 420.0), (143.0, 2.0, -420.0))


@pytest.fixture(scope="module")
def cop_p(tmp_path_factory):
    return dfsynth.make_copter_yaw_flight(tmp_path_factory.mktemp("copyaw") / "cop.BIN", p_gain=0.18, pulses=PULSES, ground_gestures=GROUND_GESTURES)


@pytest.fixture(scope="module")
def cop_res(cop_p):
    with DataFlashLog(cop_p) as log:
        return yawloop.analyze(log)


def _stale(res: dict) -> None:
    text = json.dumps(res, ensure_ascii=False) + yawloop.to_report(res)
    for bad in ("Q_A_", "VTOL", "QTUN", "PIQ", "Q 模式", "（VTOL"):
        assert bad not in text, bad


def test_copter_yaw_uses_copter_parameter_names_windows_and_marks_itself_preliminary(cop_p, cop_res):
    """參數名走 ``profile.p``(ATC_*,不是 Q_A_*)、預設視窗＝空中 ∩ 非特殊模式(標籤是模式名,附視窗來源)、結果標『初步』;沒有任何 QuadPlane 字句。"""
    r = cop_res
    assert r["vehicle"]["kind"] == "copter" and r["vehicle"]["frame_text"] == "hexa X" and list(r)[:5] == ["file", "sha256", "firmware", "firmware_verified", "vehicle"]
    assert r["params_used"] == pytest.approx({"ATC_RAT_YAW_P": 0.18, "ATC_ANG_YAW_P": 4.5, "ATC_RAT_YAW_I": 0.018, "ATC_RAT_YAW_FF": 0.0}, rel=1e-6)
    w = one_window(r)
    assert w["label"] == "LOITER" and (w["t0"], w["t1"]) == pytest.approx((15.0, 140.0)) and w["window_source"] == "EV 28→17/18" and w["trim_note"] is None
    assert r["preliminary"]["level"] == "prelim" and len(r["preliminary"]["notes"]) == 2 and w["cascade"]["preliminary"] is True
    md = yawloop.to_report(r)
    assert "- 機型：多旋翼 hexa X" in md and "- **初步**：" in md and "視窗來源：EV 28→17/18" in md and "參數 ATC_ANG_YAW_P = 4.50" in md and "指定區間" not in md
    _stale(r)


def test_quadplane_yaw_keeps_its_legacy_shape(low_res):
    """QuadPlane 的輸出形狀不變(Hero 黃金):參數名 Q_A_*、沒有 window_source / preliminary / airborne_only,Markdown 沿用 Q_A_ANG_YAW_P。"""
    assert list(low_res["params_used"]) == ["Q_A_RAT_YAW_P", "Q_A_ANG_YAW_P", "Q_A_RAT_YAW_I", "Q_A_RAT_YAW_FF"]
    w = one_window(low_res)
    assert "window_source" not in w and "window_note" not in w and "preliminary" not in low_res and "preliminary" not in w["cascade"] and "applicable" not in w["cascade"]
    assert "airborne_only" not in low_res["stick_pulses"] and "excluded" not in low_res["stick_pulses"]
    md = yawloop.to_report(low_res)
    assert "參數 Q_A_ANG_YAW_P = 4.50" in md and "- 機型" not in md and "初步" not in md and "視窗來源" not in md and "只認空中" not in md


def test_copter_synthetic_truth_is_recovered_within_the_documented_bias(cop_res):
    """合成 Copter 的解析真值(ω_r = P·rad(k)、f_n、ζ):內環頻寬由桿脈衝量,偏高約 10%(文件記載的偏差,容許 0.95~1.25 倍);偏航權限 k 偏低 5~30%(容許 0.70~1.10 倍)。"""
    t = truth(0.18)
    sp, w = cop_res["stick_pulses"], one_window(cop_res)
    assert sp["n_events"] == len(PULSES) and sp["n_used"] >= 5
    assert 0.95 <= sp["omega_r_median_1ps"] / t["omega_r"] <= 1.25
    assert 0.70 * K_TRUE <= w["authority"]["k_used_dps2"] <= 1.10 * K_TRUE
    assert w["ringing"]["single_tone"] and w["ringing"]["f_hz"] == pytest.approx(t["fn_hz"], rel=0.15)
    assert 0.5 * t["zeta"] <= cop_res["pooled"]["zeta"] <= 1.3 * t["zeta"] and cop_res["pooled"]["reliable"]
    assert w["cascade"]["consistent"] is True and w["cascade"]["inputs"]["K_source"] == "實測 err→YDes" and "applicable" not in w["cascade"]


def test_copter_and_quadplane_share_one_numeric_core(cop_res, low_res):
    """同一組動力學(``_yaw_cascade``)、同一份分析:Copter 與 QuadPlane 的擺動頻率、阻尼、桿脈衝 ω_r、偏航權限逐位相同——差別只在參數名、視窗與標籤。"""
    a, b = one_window(cop_res), one_window(low_res)
    assert a["ringing"]["f_hz"] == b["ringing"]["f_hz"] and a["ringing"]["acf"] == b["ringing"]["acf"] and a["error"] == b["error"]
    assert a["authority"]["k_used_dps2"] == pytest.approx(b["authority"]["k_used_dps2"], rel=1e-12)
    assert cop_res["stick_pulses"]["omega_r_median_1ps"] == pytest.approx(low_res["stick_pulses"]["omega_r_median_1ps"], rel=1e-12)
    assert cop_res["pooled"]["zeta"] == low_res["pooled"]["zeta"]


def test_copter_stick_pulses_only_count_in_the_air(cop_res):
    """地面的解鎖 / 上鎖舵量(±420 µs)不是 yaw 指令:不在空中視窗內就不納入(不是靠 R² 低才被丟掉),而且列在 ``excluded``。"""
    sp = cop_res["stick_pulses"]
    assert sp["airborne_only"] is True and sp["airborne_windows"] == [[15.0, 140.0]]
    assert sp["n_events"] == len(PULSES) == sp["n_used"] and [e["t_on_s"] for e in sp["events"]] == [p[0] for p in PULSES]
    ex = sp["excluded"]
    assert ex["n"] == 2 and [round(e["t_on_s"]) for e in ex["events"]] == [11, 143] and [round(e["peak_dev_us"]) for e in ex["events"]] == [420, -420]
    md = yawloop.to_report(cop_res)
    assert "排除 2 次不在空中視窗內的桿量" in md and "11.0 s（+420 µs）" in md and "143.0 s（-420 µs）" in md


def test_copter_pulses_stay_in_the_air_for_a_user_interval_too(cop_p):
    """指定區間涵蓋地面時段(10~144 s):分析視窗照指定,但桿脈衝仍只認空中——地面舵量不進內環頻寬;區間有一段不在空中時附警告(統計含起降暫態)。"""
    with DataFlashLog(cop_p) as log:
        r = yawloop.analyze(log, t0=10.0, t1=144.0)
    w = one_window(r)
    assert (w["t0"], w["t1"]) == (10.0, 144.0) and w["window_source"] == "手動區間(未驗證在空中)"
    assert r["stick_pulses"]["n_events"] == len(PULSES) and r["stick_pulses"]["excluded"]["n"] == 2
    assert "不在空中區間內" in w["window_note"] and "空中區間 15.0–140.0 s" in w["window_note"] and "不要當成懸停結果" in yawloop.to_report(r)
    with DataFlashLog(cop_p) as log:                                                                # 全在空中:沒有警告
        ok = yawloop.analyze(log, t0=20.0, t1=130.0)
    assert "window_note" not in one_window(ok) and ok["stick_pulses"]["excluded"]["n"] == 2


def test_copter_landing_tail_is_excluded_by_the_throttle_trim(tmp_path):
    """FC 沒認出落地(EV 17 / 18 晚 8 s)、落地尾段有桿量:空中區間(EV)含這段,但油門在 140 s 歸零 → 修掉 → 尾段的桿量被排除(log 124 飛行 2 的 1265.9 s 就是這種)。"""
    p = dfsynth.make_copter_yaw_flight(tmp_path / "late.BIN", pulses=PULSES, ground_gestures=((143.0, 2.0, 100.0),), land_ev_delay_s=8.0)
    with DataFlashLog(p) as log:
        seg = segments.segment(log)
        fly = [(s["start_s"], s["end_s"]) for s in seg["segments"] if s["kind"] == "flying"]
        r = yawloop.analyze(log, seg=seg)
    assert fly == [(15.0, pytest.approx(148.0))] and any("落地偵測缺失" in x for x in seg["limitations"])       # EV 的空中區間含 143 s 的桿量……
    w = one_window(r)
    assert w["t1"] == pytest.approx(138.0, abs=0.5)                                                       # ……視窗被油門修到 140 s 之前(歸零時刻再退 2 s)
    ex = r["stick_pulses"]["excluded"]
    assert r["stick_pulses"]["n_events"] == len(PULSES) and ex["n"] == 1 and round(ex["events"][0]["t_on_s"]) == 143


def test_copter_hover_trim_reads_the_vehicles_throttle_message(cop_p):
    """配平讀 ``profile.thr_msg``:Copter 是 CTUN(沒有 QTUN);指定區間不修,預設視窗才修。"""
    with DataFlashLog(cop_p) as log:
        lo, hi, note = yawloop._hover_trim(log, 10.0, 144.0, "CTUN")
        assert note is None and lo == pytest.approx(19.0) and hi == pytest.approx(138.0)                  # ThO >= 0.7 ThH 的 15~140 s,頭退 4 s、尾退 2 s
        lo2, hi2, note2 = yawloop._hover_trim(log, 10.0, 144.0, "QTUN")
        assert (lo2, hi2) == (10.0, 144.0) and note2 == "沒有 QTUN：沒修掉起飛前的地面怠速與降落尾段"


def test_copter_without_ang_says_so_and_keeps_the_vehicle(tmp_path):
    p = dfsynth.make_copter_yaw_flight(tmp_path / "noang.BIN", ang=False, t_end=60.0)
    with DataFlashLog(p) as log:
        res = yawloop.analyze(log)
    assert res["windows"] == [] and "ANG" in res["error"] and res["vehicle"]["kind"] == "copter" and "unsupported" not in res
    md = yawloop.to_report(res)
    assert "無法分析" in md and "ANG" in md


@pytest.mark.parametrize("kind, why", [("plane", "固定翼"), ("heli", "傳統直升機"), ("unknown", "無法判定機型")])
def test_unsupported_vehicle_yaw_is_an_explicit_not_applicable(cop_p, kind, why):
    """資料齊全(RATE + ANG)但機型不支援:不用錯的假設分析,輸出 N/A 與機型的原因。"""
    with DataFlashLog(cop_p, vehicle=kind) as log:
        res = yawloop.analyze(log)
    assert res["vehicle"]["kind"] == kind and res["unsupported"] is True and res["windows"] == [] and "不支援的機型" in res["error"] and why in res["error"]
    assert "無法分析" in yawloop.to_report(res) and why in yawloop.to_report(res)


def test_copter_modes_option_is_checked_against_the_vehicles_own_table(cop_p):
    with DataFlashLog(cop_p) as log:
        res = yawloop.analyze(log, modes={"QHOVER", "LOITER"})
    assert [w["label"] for w in res["windows"]] == ["LOITER"] and any("QHOVER" in x and "不在 ArduCopter 的模式表" in x for x in res["segment_limitations"])
    with DataFlashLog(cop_p) as log:
        assert yawloop.analyze(log, modes={"STABILIZE"})["windows"] == []                                  # 這個架次只有 LOITER


def test_without_a_single_tone_the_cascade_comparison_is_not_applicable(cop_p, low_p, monkeypatch):
    """沒有單一頻率的擺動 → 多旋翼的串級模型比對不適用,不寫『模型與實測不一致』(沒有東西可比);QuadPlane 維持現行輸出(Hero 黃金)。"""
    monkeypatch.setattr(yawloop, "MIN_BAND_FRAC", 2.0)                                                  # 帶內功率比例不可能 >= 2:任何窗口都不是單一頻率
    with DataFlashLog(cop_p) as log:
        res = yawloop.analyze(log)
    w = one_window(res)
    assert w["ringing"]["single_tone"] is False and w["cascade"]["applicable"] is False and "沒有單一頻率的擺動可比對" in w["cascade"]["not_applicable_reason"]
    md = yawloop.to_report(res)
    assert "（模型比對不適用）" in md and "模型與實測不一致" not in md and "模型說得通" not in md
    with DataFlashLog(low_p) as log:
        q = one_window(yawloop.analyze(log))
    assert "applicable" not in q["cascade"]


@pytest.mark.parametrize("kind", ["quadplane", "copter"])
def test_yaw_series_sink_is_a_pure_side_channel(kind, low_p, cop_p):
    """sink 開 == sink 關(JSON 逐位元相同);sink 收到的是實際用來算的誤差 / 帶通誤差與其自相關(唯讀拷貝)。"""
    path = low_p if kind == "quadplane" else cop_p
    with DataFlashLog(path) as log:
        off = yawloop.analyze(log)
        sink = api.SeriesSink(max_points=500)
        on = yawloop.analyze(log, sink=sink)
    assert json.dumps(on, ensure_ascii=False) == json.dumps(off, ensure_ascii=False)
    w = one_window(off)
    assert sorted(sink.keys(), key=str) == sorted([("yaw", w["label"]), ("yaw_acf", w["label"])], key=str)
    e = sink.get(("yaw", w["label"]))
    assert set(e["arrays"]) == {"t", "err", "err_bp"} and e["meta"]["unit"] == "deg" and e["meta"]["t0"] == w["t0"] and e["meta"]["n_full"] > 500 and e["meta"]["n"] <= 500
    assert e["arrays"]["t"][0] >= w["t0"] and e["arrays"]["t"][-1] <= w["t1"] and not any(a.flags.writeable for a in e["arrays"].values())
    a = sink.get(("yaw_acf", w["label"]))
    assert set(a["arrays"]) == {"lag_s", "acf"} and a["arrays"]["acf"][0] == pytest.approx(1.0) and a["arrays"]["lag_s"][0] == 0.0 and a["meta"]["dt"] == yawloop.DT


def test_api_analyze_all_passes_the_sink_to_yaw(cop_p):
    sink = api.SeriesSink()
    run = api.analyze_all(cop_p, ctx=api.RunContext(sink=sink))
    base = api.analyze_all(cop_p)
    assert run.ok and run.products["yaw"].data == base.products["yaw"].data and run.products["yaw"].md == base.products["yaw"].md
    assert any(k[0] == "yaw" for k in sink.keys()) and any(k[0] == "yaw_acf" for k in sink.keys())


def test_cli_yaw_on_a_copter_log(cop_p, tmp_path):
    out = tmp_path / "out"
    assert main(["yaw", str(cop_p), "--out", str(out)]) == 0
    data = json.loads((out / "yaw.json").read_text(encoding="utf-8"))
    assert data["vehicle"]["kind"] == "copter" and data["stick_pulses"]["n_events"] == len(PULSES) and data["unchanged_after_read"] is True
    md = (out / "yaw.md").read_text(encoding="utf-8")
    assert "ATC_RAT_YAW_P" in md and "初步" in md
    assert main(["yaw", str(cop_p), "--vehicle", "quadplane", "--out", str(tmp_path / "q")]) == 0               # 改判成 QuadPlane:Copter 的 ANG / RATE 還在,但用 Q_A_ 的參數名找不到
    q = json.loads((tmp_path / "q" / "yaw.json").read_text(encoding="utf-8"))
    assert q["vehicle"]["kind"] == "quadplane" and q["vehicle"]["overridden"] is True and list(q["params_used"]) == ["Q_A_RAT_YAW_P", "Q_A_ANG_YAW_P", "Q_A_RAT_YAW_I", "Q_A_RAT_YAW_FF"]
    assert all(v is None for v in q["params_used"].values())


def test_dfsynth_yaw_flights_are_deterministic_and_the_quadplane_one_is_unchanged(tmp_path):
    """合成 log 是確定性的(黃金母帶的 sha256 釘住 QuadPlane 版);Copter 版同參數同位元組。重構成共用動力學後,QuadPlane 版的位元組逐位元不變(下面的雜湊是重構前量的)。"""
    import hashlib
    a = dfsynth.make_copter_yaw_flight(tmp_path / "a.BIN", pulses=PULSES[:2], t_end=40.0)
    b = dfsynth.make_copter_yaw_flight(tmp_path / "b.BIN", pulses=PULSES[:2], t_end=40.0)
    assert a.read_bytes() == b.read_bytes()
    q = dfsynth.make_yaw_flight(tmp_path / "q.BIN")
    assert hashlib.sha256(q.read_bytes()).hexdigest() == "aebe69b447870b4b3daf9f1d0b51687d3f36d0f018a27dda149a2a214c9d66e8"


@pytest.mark.parametrize("param, layout", [("Q_TILT_ENABLE", "tilt"), ("Q_TAILSIT_ENABLE", "tailsitter")])
def test_tilt_and_tailsitter_quadplane_yaw_is_an_explicit_not_applicable(tmp_path, param, layout):
    """傾轉 / 尾座 QuadPlane:姿態控制器相同,但 yaw 由傾轉機構 / 舵面產生,串級模型的受控體不成立——只偵測並明示,不用錯的假設分析(鎖定決定 g)。固定翼推力的 QuadPlane 照舊。"""
    p = dfsynth.make_yaw_flight(tmp_path / f"{layout}.BIN", pulses=PULSES, t_end=60.0, extra_params=((param, 1.0),))
    with DataFlashLog(p) as log:
        assert log.profile.kind == "quadplane" and log.profile.supported and log.profile.lift_layout == layout
        res = yawloop.analyze(log)
    assert res["unsupported"] is True and res["windows"] == [] and layout in res["error"] and "不分析" in res["error"] and res["vehicle"]["lift_layout"] == layout
    assert "無法分析" in yawloop.to_report(res) and "stick_pulses" not in res
    plain = dfsynth.make_yaw_flight(tmp_path / "plain.BIN", pulses=PULSES, t_end=60.0)
    with DataFlashLog(plain) as log:
        assert log.profile.lift_layout == "fixed_lift" and "error" not in yawloop.analyze(log)
