"""懸停的持續補償（balance）、頻帶能量、延遲可採信性、每實例速率——合成資料，答案是造資料時決定的。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest

from tests import pid_dfsynth as dfsynth  # noqa: E402
from pid_advisor import balance, metrics, rate  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402


def test_motor_channels_from_servo_functions():
    p = {"SERVO9_FUNCTION": 33, "SERVO10_FUNCTION": 34, "SERVO11_FUNCTION": 35, "SERVO12_FUNCTION": 36,
         "SERVO3_FUNCTION": 70, "SERVO13_FUNCTION": 82, "SERVO14_FUNCTION": 0, "SERVO1_FUNCTION": 4}
    assert balance.motor_channels(p) == {1: 9, 2: 10, 3: 11, 4: 12, 9: 13}  # 70（前推油門）、4（副翼）不是升力馬達


def test_quad_x_table_matches_874611a_geometry():
    assert balance.QUAD_X == {1: (45.0, "CCW"), 2: (-135.0, "CCW"), 3: (-45.0, "CW"), 4: (135.0, "CW")}


@pytest.fixture(scope="module")
def flight(tmp_path_factory):
    return dfsynth.make_flight(tmp_path_factory.mktemp("bal") / "b.BIN")


def test_balance_recovers_scripted_imbalance(flight):
    with DataFlashLog(flight) as log:
        res = balance.analyze(log)
    assert res["motor_channels"] == {1: 9, 2: 10, 3: 11, 4: 12} and res["frame"]["quad_x"] is True
    agg = res["steady_hover_weighted"]
    i = agg["imbalance_us"]
    assert i["front_minus_rear"] == pytest.approx(-150.0)
    assert i["right_minus_left"] == pytest.approx(100.0)
    assert i["ccw_minus_cw"] == pytest.approx(-50.0)
    assert i["spread_max_minus_min"] == pytest.approx(250.0)
    assert agg["terms"]["roll_I_mean"] == pytest.approx(0.002, abs=1e-6)
    w = next(x for x in res["windows"] if x["label"] == "steady_hover")
    assert w["motors"][4]["mean_us"] == pytest.approx(1650.0) and w["motors"][4]["mean_frac"] == pytest.approx(0.65)
    md = balance.to_report(res)
    assert "不判定原因" in md and "Motor4＝RCOU.C12" in md


def test_balance_unverified_frame_only_gives_per_motor(tmp_path):
    """Q_FRAME_CLASS=3（Octa）的馬達幾何未查證：只給逐顆輸出（Stage 7 之前這句寫「不是 Quad／X」，對 hexa X 等已查證的框架是錯的）。"""
    p = dfsynth.make_flight(tmp_path / "octa.BIN", frame_class=3)
    with DataFlashLog(p) as log:
        res = balance.analyze(log)
    assert res["frame"]["quad_x"] is False and any("幾何未查證" in x for x in res["limitations"]) and not any("不是 Quad／X" in x for x in res["limitations"])
    assert all("imbalance_us" not in w for w in res["windows"]) and res["windows"][0]["motors"][1]["mean_us"] == pytest.approx(1450.0)
    assert res["geometry"]["verified"] is False and res["geometry_source"] is None


def test_balance_hexa_x_with_only_four_motors_mapped_gives_per_motor(tmp_path):
    """已查證的 hexa X，但 SERVOn_FUNCTION 只對到 Motor1–4（合成的 QuadPlane 只有 4 個通道）：框架的馬達沒有全部對到 → 不算不平衡，限制句指名缺的 Motor5、Motor6。"""
    p = dfsynth.make_flight(tmp_path / "hexa.BIN", frame_class=2)
    with DataFlashLog(p) as log:
        res = balance.analyze(log)
    assert res["frame"]["quad_x"] is False and res["geometry"]["verified"] and res["geometry"]["name"] == "hexa X"
    assert any("Motor[5, 6]" in x for x in res["limitations"]) and not any("不是 Quad／X" in x for x in res["limitations"])
    assert all("imbalance_us" not in w for w in res["windows"]) and res["windows"][0]["motors"][1]["mean_us"] == pytest.approx(1450.0)


def test_balance_missing_data_is_loud(tmp_path):
    p = dfsynth.make_flight(tmp_path / "norcou.BIN", include={"VER", "MSG", "PARM", "MODE", "ARM", "STAT", "RATE"})
    with DataFlashLog(p) as log:
        assert "RCOU" in balance.analyze(log)["error"]
    p2 = dfsynth.make_flight(tmp_path / "noparm.BIN", include={"VER", "MSG", "MODE", "ARM", "STAT", "RATE", "RCOU"})
    with DataFlashLog(p2) as log:
        res = balance.analyze(log)
    assert any("SERVOn_FUNCTION" in x for x in res["limitations"]) and res["windows"] == []


def test_balance_cli(flight, tmp_path):
    assert main(["balance", str(flight), "--out", str(tmp_path / "o")]) == 0
    assert (tmp_path / "o" / "balance.json").is_file()


def test_band_rms_known_signal():
    t = np.arange(0, 60, 0.005)
    x = 10 * np.sin(2 * np.pi * 2.0 * t) + 4 * np.sin(2 * np.pi * 20.0 * t)
    b = metrics.band_rms(t, x, (0.05, 1.0, 3.0, 10.0, 30.0, 100.0, 250.0))
    assert b[1] == pytest.approx(10 / np.sqrt(2), rel=0.05)  # 1–3 Hz
    assert b[3] == pytest.approx(4 / np.sqrt(2), rel=0.05)  # 10–30 Hz
    assert b[0] < 0.3 and b[2] < 0.5 and b[4] < 0.3
    assert b[5] is None  # 100–250 Hz 超過 Nyquist（100 Hz）


def test_lag_reliability_flags():
    t = np.arange(0, 30, 0.005)
    rng = np.random.default_rng(1)
    des = 20 * np.sin(2 * np.pi * 0.7 * t) + 8 * np.sin(2 * np.pi * 1.9 * t)
    ok = metrics.estimate_lag(t, des, 20 * np.sin(2 * np.pi * 0.7 * (t - 0.04)) + 8 * np.sin(2 * np.pi * 1.9 * (t - 0.04)))
    assert ok["reliable"] is True and ok["lag_s"] == pytest.approx(0.04, abs=0.006)
    noise = metrics.estimate_lag(t, des, rng.normal(0, 20, t.size))
    assert noise["reliable"] is False and noise["corr_at_lag"] < metrics.MIN_LAG_CORR  # 沒有關係的訊號不報延遲
    far = metrics.estimate_lag(t, des, 20 * np.sin(2 * np.pi * 0.7 * (t - 0.75)) + 8 * np.sin(2 * np.pi * 1.9 * (t - 0.75)), max_lag_s=0.5)
    assert far["reliable"] is False  # 真正的延遲超出搜尋範圍或落在邊界


def test_rate_max_lag_option_widens_the_search(tmp_path):
    p = dfsynth.make_flight(tmp_path / "slow.BIN", lag_s=0.7)  # 實際比目標慢 0.7 s，超出預設 0.5 s 的搜尋範圍
    with DataFlashLog(p) as log:
        narrow = rate.analyze(log)["windows"][0]["axes"]["roll"]["lag"]
        wide = rate.analyze(log, max_lag_s=1.5)["windows"][0]["axes"]["roll"]["lag"]
    assert narrow["reliable"] is False and narrow["at_search_edge"] is True  # 預設範圍抓不到：標不可採信
    assert wide["reliable"] is True and wide["lag_s"] == pytest.approx(0.7, abs=0.02) and wide["max_lag_s"] == 1.5
    assert main(["rate", str(p), "--max-lag", "1.5", "--out", str(tmp_path / "o")]) == 0


def test_rate_report_marks_unreliable_lag_and_has_bands(flight):
    with DataFlashLog(flight) as log:
        res = rate.analyze(log)
    ax = res["windows"][0]["axes"]["roll"]
    assert ax["lag"]["reliable"] is True and len(ax["bands"]["actual"]) == len(ax["bands"]["edges_hz"]) - 1
    assert "mean" in ax["output"]
    md = rate.to_report(res)
    assert "頻帶 RMS" in md and "不可採信" not in md
    ax["lag"].update(reliable=False, at_search_edge=True)
    assert "不可採信：在搜尋邊界" in rate.to_report(res)


def test_attitude_check_handles_yaw_wrap_and_reports_inconsistency(flight):
    with DataFlashLog(flight) as log:
        res = rate.analyze(log)
    w = next(x for x in res["windows"] if x["label"] == "QSTABILIZE")  # 15–40 s
    att = w["attitude"]
    span = w["t1"] - w["t0"]
    # ATT.Yaw 從 355° 以 0.5°/s 轉、20 s 跨過 360°：unwrap 後變化量必須是 0.5×區段長度，不是 −360°
    assert att["yaw_change_deg"]["att_yaw"] == pytest.approx(dfsynth.YAW_DRIFT_DPS * span, abs=0.2)
    assert att["yaw_change_deg"]["att_desyaw"] == pytest.approx(0.0, abs=1e-6)
    # RATE.Y 是零平均小擺動：陀螺積分約 0，與 ATT.Yaw 變化不一致 ⇒ 報告要把兩個數字都列出來
    # 1 deg/s、0.3 Hz 的正弦積分最多約 ±1.06°（2/ω），遠小於 ATT.Yaw 的 12.5° 變化
    assert abs(att["yaw_change_deg"]["integral_rate_y"]) < 2.0 < att["yaw_change_deg"]["att_yaw"]
    # yaw 角度誤差＝wrap(DesYaw−Yaw)：誤差隨時間 0.5×(t−10)，RMS 要用 wrap 後的值（沒 wrap 會是 ~355°）
    assert 3.0 < att["att_error_rms_deg"]["yaw"] < 20.0
    assert att["att_error_rms_deg"]["roll"] == pytest.approx(0.5 / np.sqrt(2), rel=0.1)
    md = rate.to_report(res)
    assert "姿態角誤差 RMS" in md and "差很多＝姿態估測與陀螺不一致" in md


def test_census_reports_per_instance_rate(tmp_path):
    p = dfsynth.make_flight(tmp_path / "two.BIN", vibe_instances=2)
    with DataFlashLog(p) as log:
        c = log.census()["VIBE"]
    assert c["n_instances"] == 2 and c["rate_hz_per_instance"] == pytest.approx(c["rate_hz"] / 2)
