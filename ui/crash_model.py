"""「失事分析」頁的顯示模型(改版計畫 4):從 CrashReport 組出各卡的文字與數字。

只重用 ``ui.crash_card`` 既有的結論句 / 縮寫表 / 下一步,不算新指標、不改判定。
狀態一律「符號 + 文字」,不用綠色、不寫「正常 / 良好」;缺必要證據、信心封頂、占比非機率都要寫出來。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import crash_card as cc

G0 = 9.80665
SHARE_NOTE = "分數占比，非機率"
_STATUS = {"ranked": ("✕ 最可能", "crit"), "contributing": ("▲ 貢獻", "warn"), "candidate": ("▲ 候選", "warn"),
           "minor": ("· 次要", "none")}
CAUSE_STATUSES = tuple(_STATUS)            # 列進「可能原因」的狀態(順序 = 分數,不是這個 tuple)
_TAG_LEVEL = {"precursor": "warn", "development": "warn", "standing": "warn", "consequence": "crit"}


@dataclass(frozen=True)
class CauseRow:
    title: str
    share: str
    status: str
    level: str          # crit / warn / none(StatusChip 的 level)
    note: str = ""


@dataclass(frozen=True)
class EventRow:
    t: float            # 相對秒
    time: str
    tag: str
    label: str
    level: str


@dataclass(frozen=True)
class CrashSummary:
    headline: str
    detail: str
    kpis: list[tuple[str, str]] = field(default_factory=list)
    causes: list[CauseRow] = field(default_factory=list)
    ruled_out: str = ""
    share_note: str = SHARE_NOTE
    events: list[EventRow] = field(default_factory=list)
    actions: list[tuple[str, str]] = field(default_factory=list)
    chart_head: str = ""


def _clk(t: float) -> str:
    return f"{float(t):.1f} s"


def _kpis(rep) -> list[tuple[str, str]]:
    out = []
    top = rep.top() if rep.verdict == "ranked" else None
    if top is not None and top.confidence:
        out.append(("信心", top.confidence + ("（封頂）" if top.confidence_note else "")))
    a = rep.anchors
    if a is not None and a.t_touch is not None:
        out.append(("觸地時刻", _clk(a.t_touch)))
    peaks = [float(i["peak"]) for i in (a.impacts if a is not None else []) if i.get("peak") is not None]
    if peaks:
        out.append(("最大撞擊", f"{max(peaks) / G0:.1f} g"))
    return out


def _causes(rep) -> tuple[list[CauseRow], str]:
    hs = sorted((h for h in rep.hypotheses if h.status in CAUSE_STATUSES), key=lambda h: -h.score)
    rows = []
    for h in hs:
        status, level = _STATUS[h.status]
        rows.append(CauseRow(cc.HYP_HEAD.get(h.id, h.title_zh), f"{h.share * 100:.0f}%", status, level,
                             "" if h.gate_ok else f"缺必要證據：{h.gate_note}"))
    out = [cc.HYP_HEAD.get(h.id, h.title_zh) for h in rep.hypotheses if h.status == "ruled_out"]
    return rows, ("已排除：" + "、".join(out)) if out else ""


def _chart_head(a) -> str:
    if a is None or a.t_warn is None or a.t_loss is None or a.t_loss < a.t_warn:
        return ""
    return f"姿態誤差 >10° 到 >30° 花了 {a.t_loss - a.t_warn:.1f} s"


def crash_summary(rep) -> CrashSummary | None:
    if rep is None:
        return None
    causes, ruled = _causes(rep)
    events = [EventRow(float(e.t), _clk(e.t), cc.TAG_ZH.get(e.tag, e.tag), e.label, _TAG_LEVEL.get(e.tag, "none"))
              for e in rep.timeline]
    return CrashSummary(cc.headline(rep), rep.summary_zh or "", _kpis(rep), causes, ruled, SHARE_NOTE, events,
                        [(s, rec) for s, _c, rec in cc.action_items(rep)], _chart_head(rep.anchors))


__all__ = ["CAUSE_STATUSES", "CauseRow", "EventRow", "CrashSummary", "crash_summary", "SHARE_NOTE"]
