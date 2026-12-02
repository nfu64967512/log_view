"""「失事分析」頁的顯示模型(改版計畫 4):從 CrashReport 組出各卡的文字與數字。

只重用 ``ui.crash_card`` 既有的結論句 / 縮寫表 / 下一步,不算新指標、不改判定。
狀態一律「符號 + 文字」,不用綠色、不寫「正常 / 良好」;缺必要證據、信心封頂、占比非機率都要寫出來。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import crash_card as cc

G0 = 9.80665
SHARE_NOTE = "分數占比，非機率"
NA_NOTE = "無法判斷的項目不代表沒問題"
_STATUS = {"ranked": ("✕ 最可能", "crit"), "contributing": ("▲ 貢獻", "warn"), "candidate": ("▲ 候選（未證實）", "warn"),
           "minor": ("· 次要", "none")}
_OUT = {"ruled_out": "— 已排除", "not_applicable": "— 不適用", "no_evidence": "— 無證據"}
_IMPACT_CLS = ("hard_impact", "hard_landing")      # ground_contact 是一般觸地,不算撞擊
# 後果 / 事後不是原因:不上色(和 16:9 摘要圖一樣用灰)
_TAG_LEVEL = {"precursor": "warn", "development": "warn", "standing": "warn"}


@dataclass(frozen=True)
class CauseRow:
    title: str
    share: str
    status: str
    level: str          # crit / warn / none / out(StatusChip 的 level)
    note: str = ""
    hyp: object = field(default=None, compare=False, repr=False)   # 原本的 HypScore(選一列看證據 / 排除依據)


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
    causes_head: str = ""        # 可能原因卡的一句:證據不足 = 「候選，不是結論」;沒有排名 = 說明
    share_note: str = SHARE_NOTE
    na_note: str = ""            # 有「不適用 / 無證據」列時提醒:不代表沒問題
    limits: str = ""             # 限制:模組沒跑、門檻校準、缺遙測…(16:9 摘要圖頁尾同一套)
    events: list[EventRow] = field(default_factory=list)
    actions: list[tuple[str, str]] = field(default_factory=list)
    chart_head: str = ""
    detail_full: str = ""        # rep.summary_zh 全文(滑鼠停留);detail 只取第一句白話結論


def _first_sentence(s: str) -> str:
    s = re.sub(r"^結論[:：]\s*", "", (s or "").strip())
    i = s.find("。")
    return s if i < 0 else s[:i + 1]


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
    peaks = [float(i["peak"]) for i in (a.impacts if a is not None else [])
             if i.get("peak") is not None and i.get("cls") in _IMPACT_CLS]
    if peaks:
        out.append(("最大撞擊", f"{max(peaks) / G0:.1f} g"))
    return out


def _causes(rep) -> list[CauseRow]:
    rows = []
    for h in sorted((h for h in rep.hypotheses if h.status in _STATUS), key=lambda h: -h.score):
        status, level = _STATUS[h.status]
        rows.append(CauseRow(cc.HYP_HEAD.get(h.id, h.title_zh), f"{h.share * 100:.0f}%", status, level,
                             "" if h.gate_ok else f"缺必要證據：{h.gate_note}", h))
    for h in rep.hypotheses:
        if h.status in _OUT:
            capped = h.status == "ruled_out" and h.rule_out_conf == "中"
            rows.append(CauseRow(cc.HYP_HEAD.get(h.id, h.title_zh), "—", _OUT[h.status] + ("（信心中）" if capped else ""),
                                 "out", h.rule_out_note if capped else "", h))
    return rows


def _causes_head(rep, rows) -> str:
    if not rows:
        return "沒有原因排名（沒有失事或未解鎖）"
    return "候選，不是結論" if rep.verdict == "insufficient" else ""


def _chart_head(a) -> str:
    if a is None or a.t_warn is None or a.t_loss is None or a.t_loss < a.t_warn:
        return ""
    return f"姿態誤差 >10° 到 >30° 花了 {a.t_loss - a.t_warn:.1f} s"


def crash_summary(rep) -> CrashSummary | None:
    if rep is None:
        return None
    causes = _causes(rep)
    na = any(h.status in ("not_applicable", "no_evidence") for h in rep.hypotheses)
    events = [EventRow(float(e.t), _clk(e.t), cc.TAG_ZH.get(e.tag, e.tag), e.label, _TAG_LEVEL.get(e.tag, "none"))
              for e in rep.timeline]
    return CrashSummary(cc.headline(rep), _first_sentence(rep.summary_zh), _kpis(rep), causes, _causes_head(rep, causes), SHARE_NOTE,
                        NA_NOTE if na else "", "　·　".join(cc._limit_bits(rep)), events,
                        [(s, rec) for s, _c, rec in cc.action_items(rep)], _chart_head(rep.anchors),
                        rep.summary_zh or "")


__all__ = ["CauseRow", "EventRow", "CrashSummary", "crash_summary", "SHARE_NOTE", "NA_NOTE"]
