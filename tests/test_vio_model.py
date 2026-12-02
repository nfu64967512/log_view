"""誤差分析頁的結論模型 ``ui/vio_model.py``(改版計畫 3 Task 1;不建 Qt 視窗)。

只取 ``res.stats`` 既有數字與 ``res.t`` / ``res.e3``;沒有判定門檻就不寫好壞,三軸差不多時不亂點名一個方向。
"""
from __future__ import annotations

import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from ui.vio_model import vio_summary  # noqa: E402


def fake_res(e3, axes_p95=(0.31, 0.38, 0.71), t0=100.0):
    e3 = np.asarray(e3, float)
    s = {"n": len(e3), "3d": {"rmse": 0.42, "p95": 0.88, "max": float(np.nanmax(e3)) if np.isfinite(e3).any() else 0.0},
         "2d": {"rmse": 0.29}, "axes": {k: {"p95": v} for k, v in zip("ENU", axes_p95)}}
    return SimpleNamespace(stats=s, t=t0 + np.arange(len(e3)) * 0.5, e3=e3)


def test_summary_text_and_worst_axis():
    e3 = np.full(400, 0.3)
    e3[236] = 1.31                                          # 236 × 0.5 s = 118 s = 01:58
    v = vio_summary(fake_res(e3), 100.0)
    assert v.verdict == "偏差 RMSE 0.42 m，95% 在 0.88 m 以內。偏差最大的方向：高度。"         # RMSE 不叫「平均」:統計表的平均是 mean
    assert v.headlines["err"] == "最大 1.31 m，在 01:58" and v.headlines["axis"] == "高度偏最多（95% 在 0.71 m 內）"
    assert v.headlines["dist"] == "95% 在 0.88 m 以內" and v.headlines["top"] == "" and v.worst_axis == "U"
    assert v.headlines["kpi"] == ""                         # 結論已寫在頁頂,重點數字卡不重複


def test_summary_degenerate():
    v = vio_summary(fake_res([np.nan, np.nan], axes_p95=(0.5, 0.5, 0.52)), 0.0)
    assert v.worst_axis is None and v.headlines["axis"] == "三個方向差不多" and "方向" not in v.verdict
    assert v.headlines["err"].startswith("最大 ") and "在" not in v.headlines["err"]
    assert vio_summary(fake_res([0.2], t0=0.0), 0.0).headlines["err"] == "最大 0.20 m，在 00:00"
    for tiny in ((0.0, 0.0, 0.0), (0.004, 0.003, 0.002)):            # 全是 0 或小到 2 位小數看不出差別:不點名方向
        z = vio_summary(fake_res([0.1, 0.2], axes_p95=tiny), 0.0)
        assert z.worst_axis is None and z.headlines["axis"] == "三個方向差不多", tiny


def test_summary_none():
    assert vio_summary(None, 0.0) is None


def test_no_judgement_words():
    v = vio_summary(fake_res(np.full(10, 0.3)), 0.0)
    assert not any(w in v.verdict + "".join(v.headlines.values()) for w in ("良好", "正常", "偏大", "太差"))
