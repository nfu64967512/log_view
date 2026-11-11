r"""光流校準回放(core/flowcal.py)測試:用注入已知誤差的 HereFlow 模擬資料(core/sim_flow.py)驗證。

  python tests\test_flowcal.py        (或 python -m pytest tests/test_flowcal.py -q)

涵蓋:安裝角 / 尺度 / 延遲 / GPS 延遲的還原、參考速度自動選擇、MAVLink 型(body = AHRS 陀螺儀)、
飛控內建校準(OFCA)逐次回放與飛控回報一致、飛行中改參數的逐筆還原、鏡像安裝偵測、
沒有光流 / 不在空中的錯誤訊息、AP 校準演算法的數學、.param / 報告 / CLI、欄位圖預設組。
"""
from __future__ import annotations

import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from core import flowcal, presets, sim, sim_flow  # noqa: E402
from core.flowcal import FlowParams  # noqa: E402

_CACHE: dict = {}


def _sim(**kw):
    key = tuple(sorted(kw.items()))
    if key not in _CACHE:
        _CACHE[key] = sim_flow.make_flow_sim(**kw)
    return _CACHE[key]


def test_recovers_injected_errors_with_gps():
    ld, truth = _sim()
    res = flowcal.analyze(ld)
    assert res.ok, res.message
    assert res.ref == "GPS", res.ref
    f = res.fit
    assert abs(flowcal.wrap_180(f.yaw_deg - truth["yaw_true_deg"])) < 0.5, f.yaw_deg
    assert abs(f.sx - truth["scale_true"][0]) < 0.015, f.sx
    assert abs(f.sy - truth["scale_true"][1]) < 0.015, f.sy
    exp = truth["expect"]
    sg = res.suggested
    assert sg.yaw_cd == exp.yaw_cd, (sg, exp)
    assert abs(sg.fx - exp.fx) <= 15 and abs(sg.fy - exp.fy) <= 15, (sg, exp)
    assert res.confidence == "高"
    assert abs(res.lag_flow - truth["delay_s"]) < 0.008, res.lag_flow
    assert abs(res.lag_ref - truth["gps_lag"]) < 0.041, res.lag_ref
    assert res.suggest_delay_ms is not None and abs(res.suggest_delay_ms - 35) <= 8
    # HereFlow 陀螺儀比對:獨立估出同一個安裝角
    assert res.yaw_gyro is not None and abs(res.yaw_gyro.yaw_deg - truth["yaw_true_deg"]) < 0.3
    assert abs(res.yaw_gyro.gain - 1.0) < 0.02 and res.yaw_gyro.r2 > 0.98
    # 回放:建議參數讓 EKF 創新值與速度誤差都變小
    a, b = res.replay_cur.stats, res.replay_new.stats
    assert max(b.innov_rms) < 0.75 * max(a.innov_rms), (a, b)     # 剩下的是感測器雜訊 + GPS 雜訊
    assert max(b.vel_rms) < 0.75 * max(a.vel_rms), (a, b)
    # 參數 90° 時,飛控內建校準會把 X / Y 套反:報告要提醒
    assert "對調" in flowcal.format_report(ld, res)


def test_replay_identity_and_current_params():
    ld, _ = _sim()
    res = flowcal.analyze(ld)
    d = res.data
    r0 = flowcal.replay(d, None, True)
    assert np.allclose(r0.flow, d.flow_log) and np.allclose(r0.body, d.body_log)
    r1 = flowcal.replay(d, res.current, True)          # 參數整段不變:用目前值回放 = log 原值
    assert np.allclose(r1.flow, d.flow_log, atol=1e-5), np.abs(r1.flow - d.flow_log).max()
    assert np.allclose(r1.body, d.body_log, atol=1e-5)


def test_ekf_reference_when_no_gps():
    ld, truth = _sim(gps=False)
    res = flowcal.analyze(ld)
    assert res.ok and res.ref == "XKF1", res.ref
    assert any("循環" in n for n in res.notes)
    assert abs(res.fit.yaw_deg - truth["yaw_true_deg"]) < 0.5
    assert abs(res.fit.sx - truth["scale_true"][0]) < 0.015


def test_rotation_only_keeps_scalers():
    ld, truth = _sim()
    res = flowcal.analyze(ld, ref="none")
    assert res.ok and res.ref == "none"
    assert abs(res.fit.yaw_deg - truth["yaw_true_deg"]) < 3.0       # 安裝角還判得出來
    assert res.suggested.fx == res.current.fx and res.suggested.fy == res.current.fy
    assert "不可靠" in res.verdicts["FLOW_FXSCALER"]
    assert res.confidence != "高"


def test_mavlink_type_body_from_ahrs():
    ld, truth = _sim(flow_type=5)
    res = flowcal.analyze(ld)
    assert res.ok and not res.body_from_sensor
    assert res.yaw_gyro is None                         # body = 飛控陀螺儀:不能拿來比安裝角
    assert abs(res.fit.yaw_deg - truth["yaw_true_deg"]) < 0.5
    r1 = flowcal.replay(res.data, FlowParams(0, 0, 0), False)
    assert np.allclose(r1.body, res.data.body_log)      # AHRS 型:改 yaw 不轉 body


def test_ofca_replay_matches_flight_controller():
    ld, truth = _sim(ofca=True)
    res = flowcal.analyze(ld)
    assert res.ok
    assert len(res.ofca) == 1
    run = res.ofca[0]
    assert run.ok and all(a.n == flowcal.CAL_MAX_SAMPLES for a in run.axes)
    assert (run.axes[0].new_param, run.axes[1].new_param) == truth["ofca_new"]
    assert (run.logged_fx, run.logged_fy) == truth["ofca_new"]
    assert any("FlowCal: Started" in m for _, m in run.msgs)
    # 校準後參數變了:逐筆套用當時的參數,擬合結果仍然是真值
    assert res.params_varied
    assert abs(res.fit.sx - truth["scale_true"][0]) < 0.015 and abs(res.fit.sy - truth["scale_true"][1]) < 0.015
    exp = truth["expect"]
    assert abs(res.suggested.fx - exp.fx) <= 15 and abs(res.suggested.fy - exp.fy) <= 15
    # 主要參數 = 校準後的值(大部分樣本)
    assert (res.current.fx, res.current.fy) == tuple(float(v) for v in truth["ofca_new"])


def test_ap_calibrate_math():
    s_true = 1.25
    fr = np.array([-0.5, 0.6, -0.8, 0.9, 0.7])
    lp = np.array([0.05, -0.02, 0.0, 0.1, -0.05])
    br = lp - fr * s_true                                # 殘差 = br + fr·s − lp = 0 於 s = 1.25
    r = flowcal.ap_calibrate(fr, br, lp, 0.0)
    assert r.ok and abs(r.scalar - s_true) < 1e-12 and r.fitness < 1e-20
    assert r.new_param == 250
    r2 = flowcal.ap_calibrate(fr, br, lp, 100.0)         # 舊值 100 → (1.1·1.25 − 1)·1000 = 375
    assert r2.new_param == 375
    bad = flowcal.ap_calibrate(fr, lp - fr * 5.0, lp, 0.0)
    assert not bad.ok and "太大" in bad.reason
    perfect = flowcal.ap_calibrate(fr, lp - fr, lp, 30.0)
    assert perfect.ok and perfect.scalar == 1.0 and perfect.new_param == 30


def test_mirrored_axis_detected():
    ld, _ = sim_flow.make_flow_sim(seed=9, scale_true=(1.0, -1.0), cur=FlowParams(9300, 0, 0))
    res = flowcal.analyze(ld)
    assert res.ok and res.fit is not None
    assert res.fit.mirrored, "Y 軸反向應該被偵測為鏡像安裝"
    assert res.verdicts["FLOW_ORIENT_YAW"].startswith("⚠")


def test_errors_without_flow_or_airborne_samples():
    res = flowcal.analyze(sim.make_sim_logdata())
    assert not res.ok and "OF" in res.message
    ld, _ = _sim()
    res = flowcal.analyze(ld, ld.t_base, ld.t_base + 8.0)     # 還在地上
    assert not res.ok and "離地" in res.message


def test_yaw_and_param_helpers():
    assert flowcal.yaw_deg_to_cd(180.0) == 18000
    assert flowcal.yaw_deg_to_cd(-180.0) == 18000
    assert flowcal.yaw_deg_to_cd(93.04) == 9300
    assert flowcal.yaw_deg_to_cd(-0.04) == 0
    assert flowcal.yaw_deg_to_cd(-90.0) == -9000
    assert flowcal.scale_to_param(1.07) == 70 and flowcal.scale_to_param(0.95) == -50
    v = np.array([[1.0, 0.0]])
    assert np.allclose(flowcal._rot(v, math.pi / 2), [[0.0, 1.0]])   # Vector2f::rotate:+90° 把 X 轉到 Y(右)


def test_config_checks_cover_ek3_sources():
    ld, _ = _sim()
    res = flowcal.analyze(ld)
    keys = {c.key: c for c in res.checks}
    assert keys["FLOW_TYPE"].level == flowcal.LEVEL_OK
    src1 = next(c for k, c in keys.items() if k.startswith("EK3_SRC1_"))
    assert "VELXY=5" in src1.value and "光流" in src1.text
    assert keys["EK3_SRC_OPTIONS"].level == flowcal.LEVEL_WARN and "FuseAllVelocities" in keys["EK3_SRC_OPTIONS"].text
    assert keys["EK3_FLOW_DELAY"].level == flowcal.LEVEL_WARN


def test_param_file_report_and_cli():
    ld, _ = _sim()
    res = flowcal.analyze(ld)
    txt = flowcal.param_file(res)
    lines = [ln for ln in txt.splitlines() if not ln.startswith("#")]
    assert "FLOW_ORIENT_YAW,9300" in lines and any(ln.startswith("FLOW_FXSCALER,") for ln in lines)
    assert any(ln.startswith("EK3_FLOW_DELAY,") for ln in lines)
    rep = flowcal.format_report(ld, res)
    for s in ("FLOW_ORIENT_YAW", "FLOW_FXSCALER", "FLOW_FYSCALER", "EK3_FLOW_DELAY", "設定檢查"):
        assert s in rep
    import cli
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "flow.param")
        rc = cli.main(["flowcal", "--sim-flow", "--param", p])
        assert rc == 0 and os.path.isfile(p)
        assert "FLOW_ORIENT_YAW,9300" in open(p, encoding="utf-8").read()


def test_presets_for_flow_comparison():
    ld, _ = _sim()
    av = presets.available_presets(ld.index)
    flow = [p for p in av if p.group == presets.G_FLOW]
    names = {p.name: [s.expr for s in p.series] for p in flow}
    assert names["X 軸:OF.flowX / OF.bodyX / IMU.GyrX"] == ["OF.flowX", "OF.bodyX", "IMU.GyrX"]
    assert names["Y 軸:OF.flowY / OF.bodyY / IMU.GyrY"] == ["OF.flowY", "OF.bodyY", "IMU.GyrY"]
    assert any(n.startswith("機體前向速度") for n in names)


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    ok = 0
    for n, f in tests:
        try:
            f()
            ok += 1
            print(f"  [OK]   {n}")
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"  [FAIL] {n}: {type(e).__name__}: {e}")
    print(f"{ok}/{len(tests)} 通過" if ok < len(tests) else f"全部通過({ok}/{len(tests)})")
    return 0 if ok == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
