"""「光流校準」頁的白話結論(改版計畫 5):從 ``core.flowcal.FlowCalResult`` 的既有欄位組出頁頂一句話與各卡 headline。

不算新指標、不改判定;不用「正常 / 良好」。鏡像警告(``fit.mirrored``)一定寫進結論。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from core import flowcal

_LEVEL = {flowcal.LEVEL_BAD: "crit", flowcal.LEVEL_WARN: "warn"}


@dataclass(frozen=True)
class FlowSummary:
    verdict: str
    heads: dict[str, str] = field(default_factory=dict)
    check_n: int = 0                 # 要注意(warn / bad)的設定檢查項數
    check_level: str = "none"        # crit / warn / none(StatusChip)


def _changed(res) -> list[str]:
    cur, sg = res.current, res.suggested
    out = [name for name, a, b in (("安裝方向", cur.yaw_cd, sg.yaw_cd), ("X 縮放", cur.fx, sg.fx), ("Y 縮放", cur.fy, sg.fy))
           if a != b]
    if res.suggest_delay_ms is not None:
        out.append("光流延遲")
    return out


def _checks(res) -> tuple[int, str, str]:
    bad = [c for c in res.checks if c.level in _LEVEL]
    level = "crit" if any(c.level == flowcal.LEVEL_BAD for c in bad) else ("warn" if bad else "none")
    return len(bad), level, (f"{len(bad)} 項注意" if bad else "沒有需要注意的設定")


def flow_summary(res) -> FlowSummary | None:
    if res is None:
        return None
    n, level, chk = _checks(res)
    heads = {"sug": "", "fit": "", "checks": "" if n else chk, "replay": "", "tips": "", "ofca": "", "report": ""}  # 有注意項時數量在 chip
    n_bad = sum(1 for c in res.checks if c.level == flowcal.LEVEL_BAD)
    lead = f"▲ 設定檢查有 {n_bad} 項嚴重問題。" if n_bad else ""
    if not res.ok:
        return FlowSummary(f"{lead}▲ 無法校準：{res.message}", heads, n, level)
    parts = [lead] if lead else []
    if res.suggested is None:
        parts.append(f"沒有建議值：{res.message or '樣本不足'}")
    else:
        ch = _changed(res)
        if ch:
            parts.append(f"改 {len(ch)} 個參數：{'、'.join(ch)}。")
            heads["sug"] = f"改 {len(ch)} 個：{'、'.join(ch)}"
        else:
            parts.append("建議值和目前一樣，不用改。")
            heads["sug"] = "不用改"
        heads["replay"] = "改參數看效果：光流換算的速度越貼近參考越好"
    f = res.fit
    if f is not None:
        parts.append(f"擬合 R² {f.r2:.2f}，信心{res.confidence}。")
        heads["fit"] = f"R² {f.r2:.2f} · 信心{res.confidence}"
        if f.mirrored:
            parts.append(f"▲ {f.mirrored}")
    # 只寫在建議值表「說明」欄的警告(例:和 HereFlow 陀螺儀比對差超過 5°)也拉到結論
    parts += [f"▲ {v.lstrip('⚠').strip()}" for v in res.verdicts.values() if v.startswith("⚠")]
    if res.ofca:                                  # 內建校準在安裝角不是 0 / 180° 時 X / Y 會寫反;OFCA 卡預設收起
        note = flowcal.ap_axis_note(res.current.yaw_deg)
        if note:
            parts.append(f"▲ {note}")
            heads["ofca"] = note
    return FlowSummary("".join(parts), heads, n, level)


__all__ = ["FlowSummary", "flow_summary"]
