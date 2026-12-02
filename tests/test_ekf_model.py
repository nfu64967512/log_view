"""改版計畫 5:EKF 來源頁的結論模型(ui/ekf_model.py)。用手組的來源組 / 分段,不讀 log。"""
from __future__ import annotations

from types import SimpleNamespace

from core.ekfsrc import AXES, EkfSourceInfo, Segment, SourceSet
from ui.ekf_model import ekf_summary

GPS = {a: (3 if a != "YAW" else 2) for a, _ in AXES}          # 每軸都用 GPS
VIO = {a: 6 for a, _ in AXES}                                    # 每軸都用 ExternalNav(VIO)


def info(segs):
    return EkfSourceInfo({1: SourceSet(1, GPS), 2: SourceSet(2, VIO), 3: SourceSet(3, {a: 0 for a, _ in AXES})}, segs)


def test_ekf_summary_none():
    assert ekf_summary(None, None) is None


def test_ekf_summary_config_only():
    s = ekf_summary(info([Segment(0, 10, 1), Segment(10, 20, 2)]), None)
    assert s.verdict == "log 裡用了來源組 1、2，其中 1 的設定允許用 GPS。還沒驗證實際融合（計算 ATE 後才有）。"
    assert s.heads["sets"] == "★ = 這一軸設定用 GPS" and s.heads["leak"] == ""
    s = ekf_summary(info([Segment(0, 10, 2)]), None)
    assert s.verdict.startswith("log 裡用了來源組 2，設定都不用 GPS。")
    assert ekf_summary(info([]), None).verdict.startswith("log 裡看不出使用中的來源組。")


def test_ekf_summary_with_leak():
    leak = SimpleNamespace(overall=0.12)
    s = ekf_summary(info([Segment(0, 10, 2, alpha=0.1)]), leak)
    assert s.verdict.endswith("整段洩漏係數 α = 0.12（0 = 只跟 VIO、1 = 跟 GPS）。")
    assert s.heads["leak"] == "整段 α = 0.12（0 = 只跟 VIO、1 = 跟 GPS）"
    s = ekf_summary(info([Segment(0, 10, 2)]), SimpleNamespace(overall=float("nan")))
    assert s.verdict.endswith("整段洩漏係數 α 不可判定（GPS 與 VIO 太接近）。")


def test_ekf_summary_flags_leak():
    s = ekf_summary(info([Segment(0, 10, 2, alpha=0.7), Segment(10, 20, 2, alpha=0.9), Segment(20, 30, 1, alpha=0.9)]),
                    SimpleNamespace(overall=0.8))
    assert s.verdict.startswith("▲ 有 2 段設定是純 VIO，EKF 輸出卻明顯跟著 GPS。")
    assert s.level == "warn"
    assert "正常" not in s.verdict and "良好" not in s.verdict


def test_ekf_summary_honest_about_assumptions():
    inf = info([Segment(0, 10, 1)])
    inf.assumed = True
    assert ekf_summary(inf, None).verdict.startswith("log 沒有來源組切換紀錄，假設整段用來源組 1，其中 1 的設定允許用 GPS。")
    assert ekf_summary(info([Segment(0, 10, 2)]), None, "洩漏係數需要:參考 = GPS").verdict.endswith("洩漏係數需要:參考 = GPS。")
    assert "來源組 7（設定未知）" in ekf_summary(info([Segment(0, 10, 7)]), None).verdict
