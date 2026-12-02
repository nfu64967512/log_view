"""PID 看板的卡片模型(改版計畫 2;docs/superpowers/specs/2026-12-02-app-redesign-design.md 目標 3、5)。

只讀引擎 A 的 ``TuningReport``、政策閘門 ``ProposalGate``、整份 PARM(``ld.index.param_values()``)與 balance 產物,轉成凍結的卡片模型;
不算任何新指標,也不含 Qt(``BoardPage`` 只負責畫)。

* **D6**:``gate.show_values`` 為 False(草案未勾選 / 不提供)時,模型裡沒有任何建議值、百分比、參數名或原因:每一格建議欄都是「—」,
  不用引擎 A 的 finding 標題(那是建議的原因),狀態只寫「有旗標 / 未見旗標」,相關性只看 finding 的 code(不看被藏起來的建議參數名)。
  現在值與量測(延遲、追蹤誤差)是事實,照常給。勾選後顯示的草案建議,headline 後面加「（草案）」。
* **用字**:沒有旗標寫「未見旗標」、沒有建議寫「沒有建議」——不寫「正常 / 良好」(引擎 A 給乾淨軸的 SEV_OK finding「追蹤良好」不用);
  狀態只用 level ``none`` / ``warn`` / ``crit``(``ok`` 的 ✓ 會被讀成「健康」,不用)。
* **「維持」只給引擎 A 會評估的參數**(Rate 的 P / I / D / FF、懸停油門、陷波開關);其他參數(油門 PID、爬升、高度、推力曲線、陀螺儀 / D 項 / 目標濾波)
  引擎 A 不給數值建議,建議欄寫「—」,免得讀成工具背書了現值。
* **白話詞**:P 反應力、I 補偏差、D 抑制晃動、FF 預先推。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from core.tuning_model import DIR_DOWN, DIR_SET, DIR_UP, SEV_BAD, SEV_INFO, SEV_OK, SEV_ORDER, SEV_WARN

from ..tuning import fmt_param
from .pages.motors import default_window_index, motor_basis

AXES = ("roll", "pitch", "yaw")
_AXIS_CODE = {"roll": "RLL", "pitch": "PIT", "yaw": "YAW"}
_AXIS_TITLE = {"roll": "Roll Rate PID", "pitch": "Pitch Rate PID", "yaw": "Yaw Rate PID"}
TERMS = (("P", "反應力", "打桿後多快跟上。太大會抖，太小會鈍"),
         ("I", "補偏差", "長時間偏一邊時慢慢拉回"),
         ("D", "抑制晃動", "抑制衝過頭和晃動。太大馬達會燙"),
         ("FF", "預先推", "依打桿量直接先推一把"))
NO_FLAG = "未見旗標"
FLAGGED = "有旗標"
NO_SUGGESTION = "沒有建議"
HIDDEN_HEADLINE = "勾選上方的草案確認才顯示建議"
DRAFT_SUFFIX = "（草案）"
NO_AXIS = "這一軸沒有可分析的資料"
MSG_NO_FLIGHT = "範圍內沒有可分析的飛行資料"
_SEV_STATUS = {SEV_OK: ("none", NO_FLAG), SEV_INFO: ("none", "可改善"), SEV_WARN: ("warn", "建議調整"), SEV_BAD: ("crit", "需要處理")}
_HOVER_CODES = ("hover_high", "hover_low", "hover_param")
_FILTER_CODES = ("vibration", "gyro_noise")
_THRUST_CODES = ("thrust_loss", "motor_saturation", "motor_sat_low")
_NA_CODES = ("unsupported", "no_index", "no_attitude_data", "no_flight")
MOTORS_LINE = "只量出力差，不判原因：先查重心、機構與馬達"


@dataclass(frozen=True)
class Row:
    label: str
    param: str
    current: str
    suggested: str
    changed: bool
    tip: str = ""


@dataclass(frozen=True)
class Card:
    key: str
    title: str
    level: str
    status: str
    headline: str
    line: str
    rows: tuple[Row, ...] = ()
    bars: tuple[tuple[str, float, float], ...] = ()      # (標籤, 值, 與平均的差)
    unit: str = ""


@dataclass(frozen=True)
class Step:
    n: int
    title: str
    state: str                                            # "now" / "next"


@dataclass(frozen=True)
class Track:
    axis: str
    t: np.ndarray
    des: np.ndarray
    act: np.ndarray
    lag_ms: float | None
    rms_err: float | None
    overshoot_pct: float | None
    unit: str = "°/s"                                     # 角度層級(沒有 RATE / PID 記錄)是 °


# ---------------------------------------------------------------- 小工具

def _prefixes(report) -> tuple[str, str, str]:
    pre = getattr(report, "param_prefix", "") or "ATC_"
    qp = pre == "Q_A_"
    return pre, ("Q_M_" if qp else "MOT_"), ("Q_P_" if qp else "PSC_")


def _unit(level: str) -> str:
    return "°/s" if level == "rate" else "°"


def _current(name: str, report, params: Mapping[str, Any] | None) -> Any:
    v = report.params.get(name) if report is not None else None
    if v is None and params:
        v = params.get(name)
    return v


def _value_suggestions(report) -> dict:
    return {s.param: s for s in report.suggestions() if s.direction in (DIR_UP, DIR_DOWN, DIR_SET) and s.proposed is not None}


def _row(label: str, param: str, report, gate, params, sugs: dict, tip: str = "", current: str | None = None,
         evaluated: bool = True) -> Row:
    cur = current if current is not None else fmt_param(_current(param, report, params))
    if not gate.show_values:
        return Row(label, param, cur, "—", False, tip)
    s = sugs.get(param)
    if s is None:
        return Row(label, param, cur, "維持" if evaluated else "—", False, tip)
    return Row(label, param, cur, "→ " + fmt_param(s.proposed), True, tip)


def _status(severity: str, gate) -> tuple[str, str]:
    level, text = _SEV_STATUS.get(severity, ("none", NO_FLAG))
    if not gate.show_values:                               # 草案:不寫「建議調整 / 可改善」(那是建議的一部分),只說有沒有旗標
        text = NO_FLAG if severity == SEV_OK else FLAGGED
        level = level if severity in (SEV_WARN, SEV_BAD) else "none"
    return level, text


def _worst(findings) -> str:
    return max((f.severity for f in findings), key=SEV_ORDER.get, default=SEV_OK)


def _gate_headline(gate, rows: tuple[Row, ...], fmt) -> str:
    if not gate.show_values:
        return HIDDEN_HEADLINE if gate.requires_ack else (gate.reason or NO_SUGGESTION)
    changed = [r for r in rows if r.changed]
    if not changed:
        return NO_SUGGESTION
    return "、".join(fmt(r) for r in changed[:2]) + (DRAFT_SUFFIX if gate.draft else "")


def _touches(f, pred, codes: tuple[str, ...], gate) -> bool:
    """這個 finding 屬於某一組嗎:code 符合;顯示建議值時,建議的參數名符合也算(草案時不看,免得被藏起來的建議牽動卡片)。"""
    return f.code in codes or (gate.show_values and any(pred(s.param) for s in f.suggestions))


def _metrics_line(ax) -> str:
    m = ax.metrics or {}
    parts = []
    if m.get("lag_ms") is not None:
        parts.append(f"延遲 {m['lag_ms']:.0f} ms")
    if m.get("rms_err") is not None:
        parts.append(f"追蹤誤差 {m['rms_err']:.1f} {_unit(ax.level)}")
    return "、".join(parts)


def na_reason(report) -> str:
    """看板不適用時的原因:引擎 A 自己說明為什麼沒有分析(不支援的機型、沒有欄位、沒有姿態記錄、飛行不足),找不到才寫沒有飛行資料。"""
    f = next((f for f in getattr(report, "findings", []) if f.code in _NA_CODES), None)
    return f.title if f is not None else MSG_NO_FLIGHT


# ---------------------------------------------------------------- 卡片

def rate_card(report, axis: str, gate, params: Mapping[str, Any] | None = None) -> Card:
    pre, _mp, _pp = _prefixes(report)
    names = [(f"{term} {word}", f"{pre}RAT_{_AXIS_CODE[axis]}_{term}", tip) for term, word, tip in TERMS]
    ax = report.axes.get(axis)
    if ax is None:
        rows = tuple(Row(label, p, fmt_param(_current(p, report, params)), "—", False, tip) for label, p, tip in names)
        return Card(axis, _AXIS_TITLE[axis], "none", "沒有資料", NO_AXIS, "", rows)
    sugs = _value_suggestions(report)
    rows = tuple(_row(label, p, report, gate, params, sugs, tip) for label, p, tip in names)
    level, status = _status(ax.verdict, gate)
    headline = _gate_headline(gate, rows, lambda r: f"{r.label.split(' ')[0]} {r.current} {r.suggested}")
    first = next((f for f in report.findings if f.axis == axis and f.severity != SEV_OK), None) if gate.show_values else None
    return Card(axis, _AXIS_TITLE[axis], level, status, headline, first.title if first is not None else _metrics_line(ax), rows)


def throttle_card(report, gate, params: Mapping[str, Any] | None = None) -> Card:
    _pre, mp, pp = _prefixes(report)
    spec = (("懸停油門", mp + "THST_HOVER", True), ("油門 P（垂直加速度）", pp + "ACCZ_P", False), ("油門 I", pp + "ACCZ_I", False),
            ("油門 D", pp + "ACCZ_D", False), ("爬升速度 P", pp + "VELZ_P", False), ("高度 P", pp + "POSZ_P", False),
            ("推力曲線", mp + "THST_EXPO", False))
    sugs = _value_suggestions(report)
    rows = tuple(_row(label, p, report, gate, params, sugs, p, evaluated=ev) for label, p, ev in spec)
    rel = [f for f in report.findings if f.code in _HOVER_CODES]
    level, status = _status(_worst(rel), gate)
    if not gate.show_values:                               # 懸停實測值就是建議值(hover_param 的 proposed = 實測),草案時連同 finding 標題都不寫
        headline = (HIDDEN_HEADLINE if gate.requires_ack else (gate.reason or NO_SUGGESTION)) if rel else "懸停油門未旗標"
        return Card("thr", "油門 / 高度 PID", level, status, headline, "", rows)
    hov = next((f.metrics.get("hover_thr") for f in rel if f.metrics.get("hover_thr") is not None), None)
    headline = f"懸停實際用到 {hov * 100:.0f}% 油門" if hov is not None else "懸停油門未旗標"
    if hov is not None and gate.draft and any(r.changed for r in rows):
        headline += DRAFT_SUFFIX
    return Card("thr", "油門 / 高度 PID", level, status, headline, rel[0].title if rel else "", rows)


def filter_card(report, gate, params: Mapping[str, Any] | None = None) -> Card:
    pre, _mp, _pp = _prefixes(report)
    sugs = _value_suggestions(report)
    en = _current("INS_HNTCH_ENABLE", report, params)
    notch = "—" if en is None else ("開" if float(en) >= 1 else "關")
    rows = (_row("陀螺儀濾波", "INS_GYRO_FILTER", report, gate, params, sugs, "INS_GYRO_FILTER", evaluated=False),
            _row("D 項濾波", pre + "RAT_RLL_FLTD", report, gate, params, sugs, pre + "RAT_RLL_FLTD", evaluated=False),
            _row("目標濾波", pre + "RAT_RLL_FLTT", report, gate, params, sugs, pre + "RAT_RLL_FLTT", evaluated=False),
            _row("陷波濾波", "INS_HNTCH_ENABLE", report, gate, params, sugs, "INS_HNTCH_ENABLE", current=notch))
    rel = [f for f in report.findings if _touches(f, lambda p: p.startswith("INS_"), _FILTER_CODES, gate)]
    level, status = _status(_worst(rel), gate)
    if gate.show_values:
        ins = [s for p, s in sugs.items() if p.startswith("INS_")]
        headline = (f"{ins[0].param} → {fmt_param(ins[0].proposed)}" + (DRAFT_SUFFIX if gate.draft else "")) if ins else NO_SUGGESTION
        line = rel[0].title if rel else ""
    else:
        headline, line = _gate_headline(gate, rows, lambda r: r.label), ""
    return Card("filter", "濾波", level, status, headline, line, rows)


def steps(report, gate=None) -> tuple[Step, ...]:
    """調參順序;草案時(``gate.show_values`` 為 False)只用 finding 的 code 分組,不看被藏起來的建議參數名。"""
    show = gate is None or gate.show_values
    pre, _mp, _pp = _prefixes(report)
    groups = (("推力 / 懸停油門", lambda p: "THST_" in p or "HOVER" in p, _THRUST_CODES, ()),
              ("濾波 / 振動", lambda p: p.startswith("INS_"), _FILTER_CODES, ()),
              ("Rate PID", lambda p: p.startswith(pre + "RAT_"), (), ("rate_", "d_", "slew")),
              ("姿態角", lambda p: p.startswith((pre + "ANG_", pre + "ACCEL_")) or p == pre + "INPUT_TC", (), ("angle_",)),
              ("定點 / 位置控制", lambda p: False, (), ()))

    def member(f, pred, codes, code_prefixes) -> bool:
        if f.code in codes or (code_prefixes and f.code.startswith(code_prefixes)):
            return True
        return show and any(pred(s.param) for s in f.suggestions)

    sev = [_worst([f for f in report.findings if member(f, pred, codes, cp)]) if i < 4 else SEV_OK
           for i, (_t, pred, codes, cp) in enumerate(groups)]
    now = next((i for i, s in enumerate(sev) if s in (SEV_WARN, SEV_BAD)), None)
    if now is None:
        now = next((i for i, s in enumerate(sev) if s == SEV_INFO), None)
    return tuple(Step(i + 1, title, "now" if i == now else "next") for i, (title, _p, _c, _cp) in enumerate(groups))


def motors_card(balance: dict | None) -> Card | None:
    windows = (balance or {}).get("windows") or []
    if not windows:
        return None
    w = windows[default_window_index(windows)]
    motors = {int(k): v for k, v in (w.get("motors") or {}).items()}
    if not motors:
        return None
    unit, basis = motor_basis(motors, sorted(motors))
    mean = sum(basis.values()) / len(basis)
    bars = tuple((f"M{m}", basis[m], basis[m] - mean) for m in sorted(basis))
    lab, _v, dev = max(bars, key=lambda b: abs(b[2]))
    headline = f"{lab} 比平均{'高' if dev >= 0 else '低'} {abs(dev):.1f} {unit}"
    return Card("motors", "馬達出力", "none", "已量測", headline, MOTORS_LINE, bars=bars, unit=unit)


def track_series(report, axis: str, max_points: int = 1500) -> Track | None:
    ax = report.axes.get(axis) if report is not None else None
    if ax is None or ax.t is None or len(ax.t) == 0:
        return None
    s = max(1, len(ax.t) // max_points)
    m = ax.metrics or {}
    return Track(axis, np.asarray(ax.t)[::s], np.asarray(ax.des)[::s], np.asarray(ax.act)[::s],
                 m.get("lag_ms"), m.get("rms_err"), m.get("overshoot_pct"), _unit(ax.level))


__all__ = ["AXES", "TERMS", "NO_FLAG", "FLAGGED", "NO_SUGGESTION", "HIDDEN_HEADLINE", "DRAFT_SUFFIX", "NO_AXIS", "MSG_NO_FLIGHT", "MOTORS_LINE",
           "Row", "Card", "Step", "Track", "na_reason", "rate_card", "throttle_card", "filter_card", "steps", "motors_card", "track_series"]
