"""改版計畫 5:光流校準頁的結論模型(ui/flow_model.py)。用光流模擬資料的真實分析結果。"""
from __future__ import annotations

import dataclasses

import pytest

from core import flowcal, sim_flow
from core.flowcal import FlowParams
from ui.flow_model import flow_summary


@pytest.fixture(scope="module")
def res():
    ld, _ = sim_flow.make_flow_sim()
    return flowcal.analyze(ld)


def test_flow_summary_none():
    assert flow_summary(None) is None


def test_flow_summary_suggests_changes(res):
    s = flow_summary(res)
    assert s.verdict.startswith("改 4 個參數：安裝方向、X 縮放、Y 縮放、光流延遲。")
    assert f"擬合 R² {res.fit.r2:.2f}，信心高。" in s.verdict
    assert s.heads["sug"] == "改 4 個：安裝方向、X 縮放、Y 縮放、光流延遲"
    assert s.heads["fit"] == f"R² {res.fit.r2:.2f} · 信心高"
    assert s.check_n == 2 and s.check_level == "warn" and s.heads["checks"] == "2 項注意"
    text = s.verdict + " ".join(s.heads.values())
    assert "正常" not in text and "良好" not in text


def test_flow_summary_no_change(res):
    same = dataclasses.replace(res, suggested=res.current, suggest_delay_ms=None,
                               checks=[c for c in res.checks if c.level != flowcal.LEVEL_WARN])
    s = flow_summary(same)
    assert s.verdict.startswith("建議值和目前一樣，不用改。") and s.heads["sug"] == "不用改"
    assert s.check_n == 0 and s.check_level == "none" and s.heads["checks"] == "沒有需要注意的設定"


def test_flow_summary_failed_and_no_suggestion(res):
    bad = dataclasses.replace(res, ok=False, message="沒有 OF 訊息")
    s = flow_summary(bad)
    assert s.verdict == "無法校準：沒有 OF 訊息" and s.heads["sug"] == "" and s.heads["fit"] == ""
    nos = dataclasses.replace(res, suggested=None, fit=None, message="激勵不足")
    s = flow_summary(nos)
    assert s.verdict == "沒有建議值：激勵不足" and s.heads["fit"] == ""


def test_flow_summary_keeps_warnings(res):
    mir = dataclasses.replace(res, fit=dataclasses.replace(res.fit, mirrored="X 軸方向相反"))
    assert "▲ X 軸方向相反" in flow_summary(mir).verdict
    bad = dataclasses.replace(res, checks=res.checks + [flowcal.Check("X", "1", "壞", flowcal.LEVEL_BAD)])
    s = flow_summary(bad)
    assert s.check_level == "crit" and s.check_n == 3
    yaw_only = dataclasses.replace(res, suggested=FlowParams(9300.0, 0.0, 0.0), suggest_delay_ms=None)
    assert flow_summary(yaw_only).heads["sug"] == "改 1 個：安裝方向"
