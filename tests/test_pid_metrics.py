"""metrics 純函式：用解析解檢查（輸入全是合成訊號）。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import math

import numpy as np
import pytest

from tests.pid_dfsynth import second_order_step  # noqa: E402
from pid_advisor import metrics  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402


def test_tracking_known_values():
    t = np.linspace(0, 10, 2001)
    des = 10 * np.sin(2 * np.pi * 0.5 * t)
    act = 0.9 * des  # 誤差＝0.1·des ⇒ RMSE＝0.1·RMS(des)
    r = metrics.tracking(des, act, min_target_rms=3.0)
    assert r["rmse"] == pytest.approx(0.1 * 10 / math.sqrt(2), rel=1e-3)
    assert r["bias"] == pytest.approx(0.0, abs=1e-9)
    assert r["corr"] == pytest.approx(1.0)
    assert r["rel_rmse"] == pytest.approx(0.1, rel=1e-3)


def test_tracking_no_relative_error_near_zero_command():
    des = np.zeros(100)
    act = np.full(100, 0.5)
    r = metrics.tracking(des, act, min_target_rms=3.0)
    assert r["rel_rmse"] is None  # 接近零命令不給百分比
    assert r["bias"] == pytest.approx(-0.5)
    assert r["corr"] is None


@pytest.mark.parametrize("lag", [0.0, 0.02, 0.06])
def test_lag_recovers_injected_delay(lag):
    t = np.arange(0, 20, 0.0025)
    des = 30 * np.sin(2 * np.pi * 0.7 * t) + 10 * np.sin(2 * np.pi * 1.9 * t)
    act = 30 * np.sin(2 * np.pi * 0.7 * (t - lag)) + 10 * np.sin(2 * np.pi * 1.9 * (t - lag))
    r = metrics.estimate_lag(t, des, act)
    assert r["lag_s"] == pytest.approx(lag, abs=0.0025 + 1e-9)
    assert r["corr_at_lag"] > 0.99
    assert not r["at_search_edge"]


def test_lag_handles_gaps_and_reports_method():
    t = np.concatenate([np.arange(0, 5, 0.005), np.arange(8, 13, 0.005)])  # 中間斷 3 s
    des = 20 * np.sin(2 * np.pi * 1.0 * t)
    act = 20 * np.sin(2 * np.pi * 1.0 * (t - 0.03))
    r = metrics.estimate_lag(t, des, act)
    assert r["chunks_used"] == 2
    assert r["lag_s"] == pytest.approx(0.03, abs=0.005)
    assert "正值＝實際落後目標" in r["method"]


def test_lag_none_when_too_short():
    t = np.arange(0, 1, 0.01)
    r = metrics.estimate_lag(t, np.sin(t), np.sin(t))
    assert r["lag_s"] is None and "連續段" in r["reason"]


def test_contiguous_chunks_split_on_gap():
    t = np.array([0, 0.01, 0.02, 0.03, 1.0, 1.01, 1.02])
    ch = metrics.contiguous_chunks(t)
    assert [(c.start, c.stop) for c in ch] == [(0, 4), (4, 7)]


def _step_signal(zeta=0.5, wn=20.0):
    t = np.arange(0, 6, 0.005)
    des = np.where((t >= 2.0) & (t < 4.0), 30.0, 0.0)
    act = np.array([30 * second_order_step(x - 2.0, zeta, wn) - 30 * second_order_step(x - 4.0, zeta, wn) for x in t])
    return t, des, act


def test_step_detection_and_overshoot_matches_theory():
    zeta = 0.5
    t, des, act = _step_signal(zeta)
    steps = metrics.detect_steps(t, des, min_jump=20)
    assert [round(s.t_step, 3) for s in steps] == [2.0, 4.0]  # 上升與回落兩個階躍都要抓到
    theory = 100 * math.exp(-zeta * math.pi / math.sqrt(1 - zeta * zeta))  # 16.3 %
    for s in steps:
        r = metrics.step_response(t, act, s)
        assert r["applicable"]
        assert r["overshoot_pct"] == pytest.approx(theory, abs=0.5)
        assert r["settled_within_hold"]
        assert 0.15 < r["settling_s"] < 0.4


def test_no_steps_in_continuous_command():
    t = np.arange(0, 10, 0.005)
    des = 40 * np.sin(2 * np.pi * 0.5 * t)
    assert metrics.detect_steps(t, des, min_jump=20) == []


def test_slow_ramp_is_not_a_step():
    t = np.arange(0, 6, 0.005)
    des = np.clip((t - 2.0) * 30, 0, 30)  # 1 s 才爬到 30，不是乾淨階躍
    assert metrics.detect_steps(t, des, min_jump=20, rise_max_s=0.1) == []


def test_dominant_freq():
    t = np.arange(0, 30, 0.01)
    assert metrics.dominant_freq(t, np.sin(2 * np.pi * 0.8 * t)) == pytest.approx(0.8, abs=0.05)


def test_sampling_reports_gaps():
    t = np.concatenate([np.arange(0, 1, 0.005), np.arange(2, 3, 0.005)])
    s = metrics.sampling(t)
    assert s["gaps"] == 1 and s["rate_hz"] == pytest.approx(200, rel=1e-6)
