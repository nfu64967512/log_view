"""改版計畫 4:失事分析頁的顯示模型(ui/crash_model.py)。用假報告,不讀真實 log。"""
from __future__ import annotations

from core.crash.engine import CrashReport, TimelineEvent
from core.crash.hypotheses import HypScore
from core.crash.types import Anchors
from ui import crash_card
from ui.crash_model import crash_summary

ADVICE = "降落最後階段改用 LAND 模式,或觸地後立刻把油門拉到底並上鎖"


def ranked_rep(**kw) -> CrashReport:
    a = Anchors(t_touch=1255.2, t_warn=1255.9, t_loss=1258.1,
                impacts=[{"t_peak": 1255.3, "peak": 28.4}, {"t_peak": 1259.0, "peak": 45.1}])
    hs = [HypScore("H_LAND_TIPOVER", "觸地後未判定落地", score=6.9, status="ranked", confidence="高", share=0.69,
                   advice_zh=ADVICE),
          HypScore("H_NAV_FAILURE", "導航估計漂移", score=3.1, status="contributing", confidence="中", share=0.31,
                   gate_ok=False, gate_note="沒有 VIO 位置"),
          HypScore("H_VIBRATION_IMU", "振動", score=0.4, status="minor", share=0.04),
          HypScore("H_MOTOR_THRUST", "馬達推力損失", status="ruled_out"),
          HypScore("H_POWER", "電池 / 電源失效", status="ruled_out")]
    tl = [TimelineEvent(1254.2, "derived", "觸地前水平速度 1.1 m/s", tag="precursor"),
          TimelineEvent(1255.2, "derived", "觸地", tag="development"),
          TimelineEvent(1258.9, "derived", "倒扣", tag="consequence"),
          TimelineEvent(1262.0, "msg", "上鎖", tag="post_crash")]
    base = dict(t_base=100.0, end_type="tumble", scenario="GROUND_TIPOVER", verdict="ranked", anchors=a,
                hypotheses=hs, timeline=tl, recommendations=[ADVICE], summary_zh="觸地後飛控沒判定落地。")
    base.update(kw)
    return CrashReport(**base)


def test_summary_none():
    assert crash_summary(None) is None


def test_summary_kinds():
    s = crash_summary(ranked_rep())
    assert s.headline == crash_card.headline(ranked_rep()) and s.detail == "觸地後飛控沒判定落地。"
    assert s.kpis == [("信心", "高"), ("觸地時刻", "1255.2 s"), ("最大撞擊", "4.6 g")]
    un = crash_summary(CrashReport(end_type="not_armed", verdict="no_failure"))
    assert "未解鎖" in un.headline and un.kpis == [] and un.causes == [] and un.events == []
    ok = crash_summary(CrashReport(end_type="normal_landing", verdict="no_failure"))
    assert "沒有失事" in ok.headline and ok.causes == [] and ok.actions == []
    ins = crash_summary(ranked_rep(verdict="insufficient", hypotheses=[
        HypScore("H_NAV_FAILURE", "導航估計漂移", score=1.0, status="candidate", share=1.0)]))
    assert "原因無法確定" in ins.headline and [k for k, _ in ins.kpis] == ["觸地時刻", "最大撞擊"]
    capped = crash_summary(ranked_rep(hypotheses=[HypScore("H_LAND_TIPOVER", "x", score=5, status="ranked",
                                                           confidence="低", share=1.0, confidence_note="只靠分類")]))
    assert capped.kpis[0] == ("信心", "低（封頂）")


def test_cause_rows_keep_honesty_notes():
    s = crash_summary(ranked_rep())
    assert [c.title for c in s.causes] == ["觸地後未判定落地", "導航估計漂移", "振動 / IMU 異常"]
    assert [c.share for c in s.causes] == ["69%", "31%", "4%"]
    assert [c.status for c in s.causes] == ["✕ 最可能", "△ 貢獻", "· 次要"]
    assert [c.level for c in s.causes] == ["crit", "warn", "none"]
    assert "缺必要證據" in s.causes[1].note and "沒有 VIO 位置" in s.causes[1].note
    assert "非機率" in s.share_note
    assert s.ruled_out == "已排除：馬達推力損失、電池 / 電源失效"
    text = " ".join([s.headline, s.share_note, s.ruled_out] + [c.status + c.note for c in s.causes])
    assert "正常" not in text and "良好" not in text


def test_events_and_actions():
    s = crash_summary(ranked_rep())
    assert [(e.time, e.tag, e.level) for e in s.events] == [
        ("1254.2 s", "先兆", "warn"), ("1255.2 s", "發展", "warn"), ("1258.9 s", "後果", "crit"), ("1262.0 s", "事後", "none")]
    assert s.events[0].t == 1254.2
    assert s.actions and all(rec == ADVICE for _s, rec in s.actions)
    assert s.actions[0][0] == "降落最後階段改用 LAND"


def test_chart_head():
    assert crash_summary(ranked_rep()).chart_head == "姿態誤差 >10° 到 >30° 花了 2.2 s"
    a = Anchors(t_warn=10.0)
    assert crash_summary(ranked_rep(anchors=a)).chart_head == ""
