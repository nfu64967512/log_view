"""PID 看板模型 ``ui/pid/board_model.py``(改版計畫 2 Task 1;不建任何 Qt 視窗)。

引擎 A 的 ``TuningReport`` + ``ProposalGate`` + 整份 PARM → 凍結的卡片模型:Rate(Roll / Pitch / Yaw)、油門 / 高度、濾波、調參順序、馬達出力、追蹤序列。
重點:D6(QuadPlane 沒勾選確認時,沒有任何建議值、百分比、原因,也不標哪一格有建議)、沒有「正常 / 良好」、缺軸與缺資料不當機。
依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from core.pid_types import ProposalGate  # noqa: E402
from core.tuning_model import (DIR_SET, DIR_UP, SEV_INFO, SEV_OK, SEV_WARN, AxisAnalysis, Finding, Suggestion,  # noqa: E402
                               TuningReport)
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui.pid.board_model import (AXES, HIDDEN_HEADLINE, filter_card, motors_card, rate_card, steps,  # noqa: E402
                                throttle_card, track_series)

OPEN = ProposalGate(True, True, "", "")
DRAFT = ProposalGate(False, False, "草案（啟發式，未經證據驗證）", "要勾選", draft=True, requires_ack=True)
NONE = ProposalGate(False, False, "不提供", "這個機型不提供調參建議")


def rep(prefix="ATC_", findings=(), params=None, axes_only=AXES, axes_t=None, axes_des=None, flight_s=10.0):
    t = np.arange(800) * 0.0025
    axes = {}
    for a in axes_only:
        tt = axes_t if (a == "roll" and axes_t is not None) else t
        des = axes_des if (a == "roll" and axes_des is not None) else np.sin(tt)
        axes[a] = AxisAnalysis(a, "rate", 400.0, tt, des, np.sin(tt - 0.04), metrics={"lag_ms": 40.0, "rms_err": 6.2}, verdict=SEV_OK)
    for f in findings:
        if f.axis in axes and f.severity != SEV_OK:
            axes[f.axis].verdict = f.severity
    return TuningReport(0.0, 10.0, flight_s, "copter", "quad X", prefix, {}, axes, list(findings), dict(params or {}))


def test_rate_card_rows_current_and_suggestion():
    r = rep(params={"ATC_RAT_RLL_P": 0.27, "ATC_RAT_RLL_I": 0.27, "ATC_RAT_RLL_D": 0.004, "ATC_RAT_RLL_FF": 0.0},
            findings=[Finding("rate_soft", SEV_WARN, "roll", "Roll 反應偏慢", "", [Suggestion("ATC_RAT_RLL_P", DIR_UP, "", 0.27, 0.3)])])
    c = rate_card(r, "roll", OPEN)
    assert c.title == "Roll Rate PID" and [x.label for x in c.rows] == ["P 反應力", "I 補偏差", "D 抑制晃動", "FF 預先推"]
    assert (c.rows[0].current, c.rows[0].suggested, c.rows[0].changed) == ("0.27", "→ 0.3", True)
    assert c.rows[1].suggested == "維持" and c.headline == "P 0.27 → 0.3" and (c.level, c.status) == ("warn", "建議調整")
    assert c.line == "Roll 反應偏慢"
    assert c.rows[0].param == "ATC_RAT_RLL_P" and "打桿後多快跟上" in c.rows[0].tip


def test_draft_gate_hides_every_suggestion():
    r = rep(prefix="Q_A_", params={"Q_A_RAT_RLL_P": 0.27},
            findings=[Finding("x", SEV_WARN, "roll", "t", "", [Suggestion("Q_A_RAT_RLL_P", DIR_UP, "因為", 0.27, 0.3, 11.0)])])
    cards = [rate_card(r, a, DRAFT) for a in AXES] + [throttle_card(r, DRAFT), filter_card(r, DRAFT)]
    text = repr(cards)
    assert "0.3" not in text and "11" not in text and "因為" not in text and "→" not in text
    assert all(x.suggested == "—" and not x.changed for c in cards for x in c.rows)
    assert cards[0].headline == HIDDEN_HEADLINE and cards[0].rows[0].current == "0.27"           # 現在值是事實,照常顯示
    assert rate_card(r, "roll", NONE).headline == "這個機型不提供調參建議"


def test_no_flag_wording_and_levels():
    c = rate_card(rep(), "pitch", OPEN)
    assert (c.level, c.status, c.headline) == ("none", "未見旗標", "沒有建議")
    assert "正常" not in repr(c) and "良好" not in repr(c)
    assert c.line == "延遲 40 ms、追蹤誤差 6.2 °/s"


def test_missing_axis_card():
    c = rate_card(rep(axes_only=("roll",)), "yaw", OPEN)
    assert (c.status, c.headline) == ("沒有資料", "這一軸沒有可分析的資料") and all(x.suggested == "—" for x in c.rows)
    assert track_series(rep(axes_only=("roll",)), "yaw") is None


def test_throttle_card_names_by_vehicle_and_hover():
    qp = rep(prefix="Q_A_", findings=[Finding("hover_param", SEV_INFO, None, "Q_M_THST_HOVER 與實際懸停油門不符", "",
                                              [Suggestion("Q_M_THST_HOVER", DIR_SET, "", 0.35, 0.41)], metrics={"hover_thr": 0.41})])
    c = throttle_card(qp, OPEN, {"Q_M_THST_HOVER": 0.35, "Q_P_ACCZ_P": 0.3, "Q_P_ACCZ_I": 0.6})
    assert [x.param for x in c.rows] == ["Q_M_THST_HOVER", "Q_P_ACCZ_P", "Q_P_ACCZ_I", "Q_P_ACCZ_D", "Q_P_VELZ_P", "Q_P_POSZ_P", "Q_M_THST_EXPO"]
    assert c.rows[0].suggested == "→ 0.41" and c.rows[1].current == "0.3" and c.rows[3].current == "—"
    assert c.headline == "懸停實際用到 41% 油門" and c.line.startswith("Q_M_THST_HOVER")
    assert [x.param for x in throttle_card(rep(), OPEN).rows][:2] == ["MOT_THST_HOVER", "PSC_ACCZ_P"]
    assert throttle_card(rep(), OPEN).headline == "懸停油門未旗標"


def test_filter_card_notch_on_off():
    c = filter_card(rep(params={"INS_GYRO_FILTER": 30, "INS_HNTCH_ENABLE": 0}), OPEN)
    assert [x.current for x in c.rows][0] == "30" and c.rows[3].current == "關"
    assert filter_card(rep(params={"INS_HNTCH_ENABLE": 1}), OPEN).rows[3].current == "開"


def test_steps_pick_first_warning_group():
    r = rep(findings=[Finding("rate_soft", SEV_INFO, "roll", "t", "", [Suggestion("ATC_RAT_RLL_P", DIR_UP, "", 0.2, 0.25)]),
                      Finding("vibration", SEV_WARN, None, "振動", "", [])])
    s = steps(r)
    assert [x.title for x in s] == ["推力 / 懸停油門", "濾波 / 振動", "Rate PID", "姿態角", "定點 / 位置控制"]
    assert [x.state for x in s] == ["next", "now", "next", "next", "next"]
    assert all(x.state == "next" for x in steps(rep()))
    info_only = rep(findings=[Finding("rate_soft", SEV_INFO, "roll", "t", "", [Suggestion("ATC_RAT_RLL_P", DIR_UP, "", 0.2, 0.25)])])
    assert [x.state for x in steps(info_only)] == ["next", "next", "now", "next", "next"]


def test_motors_card_none_and_values():
    assert motors_card(None) is None and motors_card({"windows": []}) is None
    bal = {"windows": [{"label": "steady_hover", "duration_s": 5.0,
                        "motors": {"1": {"mean_us": 1550, "min_us": 1500, "max_us": 1600, "mean_frac": 0.55},
                                   "2": {"mean_us": 1470, "min_us": 1400, "max_us": 1500, "mean_frac": 0.47}}}]}
    c = motors_card(bal)
    assert c.unit == "%" and [b[0] for b in c.bars] == ["M1", "M2"] and abs(c.bars[0][2] - 4.0) < 1e-9
    assert c.headline == "M1 比平均高 4.0 %" and "不判原因" in c.line and c.level == "none"


def test_track_series_decimates_and_keeps_gaps():
    t = np.arange(10000) * 0.0025
    des = np.sin(t)
    des[5000] = np.nan
    tr = track_series(rep(axes_t=t, axes_des=des), "roll", max_points=1000)
    assert len(tr.t) <= 1000 + 1 and np.isnan(tr.des).any() and tr.lag_ms == 40.0 and tr.rms_err == 6.2


# ================================================================ 審查修正(計畫 2 的最後審查)

DRAFT_ACKED = ProposalGate(True, True, "草案（啟發式，未經證據驗證）", "已勾選", draft=True, requires_ack=True)


def test_draft_hides_hover_and_notch_findings():
    """C1:草案時油門卡不能用懸停 finding 寫出建議值或參數名、濾波卡與調參順序不能被藏起來的 INS_ 建議牽動;finding 的標題(原因)一律不用。"""
    r = rep(prefix="Q_A_", findings=[
        Finding("hover_param", SEV_INFO, None, "Q_M_THST_HOVER 與實際懸停油門不符", "", [Suggestion("Q_M_THST_HOVER", DIR_SET, "", 0.35, 0.41)],
                metrics={"hover_thr": 0.41}),
        Finding("notch_setup", SEV_WARN, None, "陀螺儀在 180 Hz 有馬達噪音,建議啟用陷波", "",
                [Suggestion("INS_HNTCH_ENABLE", DIR_SET, "", 0.0, 1.0), Suggestion("INS_HNTCH_FREQ", DIR_SET, "", None, 180.0)]),
        Finding("rate_d_high", SEV_WARN, "roll", "Roll D 項輸出過大", "", [Suggestion("Q_A_RAT_RLL_D", DIR_UP, "", 0.004, 0.003)])])
    cards = [rate_card(r, a, DRAFT) for a in AXES] + [throttle_card(r, DRAFT), filter_card(r, DRAFT)]
    shown = " ".join(c.headline + " " + c.line + " " + c.status for c in cards)
    for leak in ("41", "THST_HOVER", "陷波", "180", "D 項", "建議調整"):
        assert leak not in shown, leak
    assert cards[3].headline == HIDDEN_HEADLINE and cards[4].status == "未見旗標"
    assert cards[0].status == "有旗標" and cards[0].level == "warn" and cards[0].line.startswith("延遲")
    st = steps(r, DRAFT)
    assert [x.state for x in st][1] == "next"                     # 濾波 / 振動 不被藏起來的陷波建議標成「現在」


def test_ok_findings_never_write_good():
    """I1:引擎 A 對乾淨的軸會給 SEV_OK 的「追蹤良好」:說明行改用指標句,不寫「良好」。"""
    c = rate_card(rep(findings=[Finding("ok", SEV_OK, "yaw", "Yaw 追蹤良好", "", [])]), "yaw", OPEN)
    assert "良好" not in c.line and c.line.startswith("延遲")


def test_na_reason_uses_engine_finding():
    """I3:不適用的原因照引擎 A 的 finding(不支援的機型、沒有欄位、沒有姿態記錄、飛行不足),找不到才寫沒有飛行資料。"""
    from ui.pid.board_model import MSG_NO_FLIGHT, na_reason
    u = rep(flight_s=0.0, axes_only=(), findings=[Finding("unsupported", SEV_INFO, None, "這個機型不支援 PID 調參建議", "", [])])
    assert na_reason(u) == "這個機型不支援 PID 調參建議"
    assert na_reason(rep(flight_s=0.0, axes_only=())) == MSG_NO_FLIGHT


def test_unevaluated_rows_show_dash():
    """I5:引擎 A 不會給數值建議的參數(油門 PID、爬升、高度、推力曲線、陀螺儀 / D 項 / 目標濾波)建議欄寫「—」,不寫「維持」。"""
    thr = throttle_card(rep(), OPEN)
    assert thr.rows[0].suggested == "維持" and all(x.suggested == "—" for x in thr.rows[1:])
    flt = filter_card(rep(), OPEN)
    assert [x.suggested for x in flt.rows] == ["—", "—", "—", "維持"]
    assert all(x.suggested == "維持" for x in rate_card(rep(), "roll", OPEN).rows)


def test_angle_level_units():
    """I6:沒有 RATE / PID 記錄時軸是角度層級(°),不是 °/s。"""
    r = rep()
    r.axes["roll"].level = "angle"
    assert track_series(r, "roll").unit == "°" and track_series(r, "pitch").unit == "°/s"
    assert rate_card(r, "roll", OPEN).line == "延遲 40 ms、追蹤誤差 6.2 °"


def test_acknowledged_draft_marks_suggestions():
    """M4(依 spec 升級):勾選後顯示的 QuadPlane 建議值旁保留「草案」標示。"""
    r = rep(prefix="Q_A_", findings=[Finding("x", SEV_WARN, "roll", "t", "", [Suggestion("Q_A_RAT_RLL_P", DIR_UP, "", 0.27, 0.3)])])
    assert rate_card(r, "roll", DRAFT_ACKED).headline.endswith("（草案）")
    assert not rate_card(r, "roll", OPEN).headline.endswith("（草案）")
