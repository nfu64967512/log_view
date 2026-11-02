"""修改前後比較：兩份 ``rate.analyze`` 的 JSON，依「模式標籤＋軸」配對比較指標，並先檢查條件是否可比。

可比性提示門檻（``COMPARABILITY``）是**報告用的提示值，沒有文獻依據**：超過就標「條件可能不可比」，提醒不要把差異全歸因於參數。
真正的判準是試飛卡上「與基準同條件區段」的對照，見 ``docs/pid_advisor.md`` §5、§9。

油門條件鍵依機型：QuadPlane 的 ``rate.json`` 是 ``qtun_tho_mean`` / ``qtun_thh_mean``、多旋翼是 ``ctun_…``（``<thr_msg>_tho_mean`` 家族；``rate.json`` 的 ``vehicle.thr_msg``
告訴我們用哪一族，舊格式沒有 ``vehicle`` 鍵就看視窗條件裡出現哪一族，都沒有當 QuadPlane）。

**機型**：結果的 ``vehicle`` 鍵是 ``{before, after, same_kind}``（各自是 ``rate.json`` 的機型摘要：kind／label／frame_text／thr_msg；舊格式沒有 ``vehicle`` 鍵就由油門條件鍵推斷，推斷不出來是 ``kind: null``）。
**跨機型比較一律拒絕**（``refused: true`` 加原因，不產生任何列）：QuadPlane 與多旋翼的控制器訊息（PIQx／PIDx）、油門表（QTUN／CTUN）、視窗規則與單位都不同，把兩者的 RMSE 並排沒有意義；
不支援的機型（固定翼、直升機、未知）的 ``rate.json`` 本來就沒有視窗，同樣拒絕。任一邊的機型推斷不出來（舊格式又沒有視窗）時不擋，照舊比較。
同機型但機架不同（例如 hexa X 對 quad X）：照比，但加 ``frame_note``（馬達數、力臂與推力分配都不同，差異不能全歸因於參數）。
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from core.vehicle import KIND_COPTER, KIND_LABELS, KIND_QUADPLANE, SUPPORTED_KINDS

#: 條件欄位 → 允許的相對差（提示用）。這是 QuadPlane 的鍵(``qtun_*``);其他機型的油門鍵用 ``comparability_for`` 換掉前綴(順序不變)
COMPARABILITY: dict[str, float] = {
    "bat_volt_mean": 0.05,
    "qtun_thh_mean": 0.10,
    "qtun_tho_mean": 0.15,
    "roll_target_rms_dps": 0.30,
    "pitch_target_rms_dps": 0.30,
    "yaw_target_rms_dps": 0.30,
    "roll_target_main_hz": 0.50,
    "pitch_target_main_hz": 0.50,
    "yaw_target_main_hz": 0.50,
}
#: 離地高度（``POS.RelHomeAlt``）的提示規則（都沒有文獻依據）：中位數**任一方向**差超過 ``ALT_RATIO`` 倍就標（較小的那個至少當 ``ALT_FLOOR_M``，免得 0.2 m 對 0.9 m 這種近地差異被標）；
#: 區段內高度變化範圍（max−min）相差超過 ``ALT_RANGE_TOL_M`` 就標（定高懸停對爬升／下降）。任一邊沒有 POS 就**未檢查**，會列在 ``unchecked``。
ALT_RATIO = 2.0
ALT_FLOOR_M = 0.5
ALT_RANGE_TOL_M = 2.0
ALT_FIELDS = ("alt_median_m", "alt_range_m")
METRICS = ("rmse", "mae", "peak_abs_err", "bias", "rel_rmse", "corr")


def thr_family(res: dict[str, Any]) -> str:
    """這份 rate 結果的油門條件鍵家族(小寫的 ``thr_msg``:``qtun`` / ``ctun``)。"""
    tm = (res.get("vehicle") or {}).get("thr_msg")
    if tm:
        return str(tm).lower()
    for w in res.get("windows", []):                      # 舊格式(沒有 vehicle 鍵):看條件裡出現哪一族
        for k in w.get("conditions", {}):
            if k.endswith(("_tho_mean", "_thh_mean")):
                return k.split("_")[0]
    return "qtun"


def comparability_for(family: str) -> dict[str, float]:
    """``COMPARABILITY`` 的油門鍵換成 ``family`` 家族(順序與門檻不變);``qtun`` 回傳的內容與 ``COMPARABILITY`` 逐項相同。"""
    return {(f"{family}_{k.split('_', 1)[1]}" if k.startswith("qtun_") else k): v for k, v in COMPARABILITY.items()}


def _num(x: Any) -> float | None:
    """條件值只收有限的數字；None、NaN、inf、字串都當「沒有資料」（會列入 ``unchecked``）。"""
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def _rel(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or abs(a) < 1e-12:
        return None
    return (b - a) / abs(a)


def _alt_flag(field: str, a: float | None, b: float | None) -> bool | None:
    """高度欄位的提示旗標；任一邊沒有值回 None（未檢查）。"""
    if a is None or b is None:
        return None
    if field == "alt_median_m":
        hi, lo = max(abs(a), abs(b)), min(abs(a), abs(b))
        return hi > ALT_RATIO * max(lo, ALT_FLOOR_M)
    return abs(a - b) > ALT_RANGE_TOL_M


def _legacy_kind(res: dict[str, Any]) -> str | None:
    """舊格式（沒有 ``vehicle`` 鍵）的機型：視窗條件裡的油門鍵家族（qtun → QuadPlane、ctun → 多旋翼）；都沒有 → None（推斷不出來）。"""
    for w in res.get("windows", []):
        for k in w.get("conditions", {}):
            if k.endswith(("_tho_mean", "_thh_mean")):
                return {"qtun": KIND_QUADPLANE, "ctun": KIND_COPTER}.get(k.split("_")[0])
    return None


def vehicle_brief(res: dict[str, Any]) -> dict[str, Any]:
    """一份 rate 結果的機型摘要 ``{kind, label, frame_text, thr_msg, source}``：``rate.json`` 的 ``vehicle`` 鍵（source＝``vehicle``）；舊格式由油門條件鍵推斷（source＝``legacy``）；
    推斷不出來 ``kind`` 是 None（source＝``unknown``）。"""
    v = res.get("vehicle")
    if isinstance(v, dict) and v.get("kind"):
        return {"kind": v["kind"], "label": v.get("label") or KIND_LABELS.get(v["kind"], v["kind"]), "frame_text": v.get("frame_text") or "",
                "thr_msg": v.get("thr_msg") or "", "supported": bool(v.get("supported", v["kind"] in SUPPORTED_KINDS)), "source": "vehicle"}
    k = _legacy_kind(res)
    if k:
        return {"kind": k, "label": KIND_LABELS[k], "frame_text": "", "thr_msg": "QTUN" if k == KIND_QUADPLANE else "CTUN", "supported": True, "source": "legacy"}
    return {"kind": None, "label": "", "frame_text": "", "thr_msg": "", "supported": None, "source": "unknown"}


def refusal(vb: dict[str, Any], va: dict[str, Any]) -> str | None:
    """不能比較的原因（zh-TW）；可以比較回 None。規則見模組說明。"""
    kb, ka = vb["kind"], va["kind"]
    if kb is None or ka is None:
        return None
    for who, v in (("修改前", vb), ("修改後", va)):
        if not v["supported"]:
            return f"{who}的 rate 結果是{v['label']}：這個工具不分析{v['label']}（沒有視窗與指標），無從比較"
    if kb != ka:
        return (f"跨機型比較被拒絕：修改前是{vb['label']}{(' ' + vb['frame_text']) if vb['frame_text'] else ''}、修改後是{va['label']}{(' ' + va['frame_text']) if va['frame_text'] else ''}。"
                f"兩種機型的控制器訊息（{vb['thr_msg'] or '?'}／{va['thr_msg'] or '?'} 等）、視窗規則與單位不同，把兩份 RMSE 並排沒有意義；請用同一機型的兩份 rate 結果")
    return None


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    vb, va = vehicle_brief(before), vehicle_brief(after)
    veh = {"before": vb, "after": va, "same_kind": (vb["kind"] == va["kind"]) if vb["kind"] and va["kind"] else None}
    why = refusal(vb, va)
    if why:
        return {"before": before.get("file"), "after": after.get("file"), "vehicle": veh, "refused": True, "error": why, "rows": [],
                "unmatched_before": [], "unmatched_after": [], "firmware_note": None,
                "note": "跨機型（或不支援機型）的比較一律拒絕，不產生任何比較列。"}
    frame_note = None
    if vb["kind"] and vb["kind"] == va["kind"] and vb["frame_text"] and va["frame_text"] and vb["frame_text"] != va["frame_text"]:
        frame_note = f"機架不同：{vb['frame_text']} → {va['frame_text']}（馬達數、力臂與推力分配都不同，差異不能全歸因於參數）"
    if before.get("firmware") != after.get("firmware"):
        fw_note = f"韌體不同：{before.get('firmware')} → {after.get('firmware')}（參數名與欄位單位要重新確認）"
    else:
        fw_note = None
    comp = comparability_for(thr_family(before))
    bw = {w["label"]: w for w in before.get("windows", [])}
    aw = {w["label"]: w for w in after.get("windows", [])}
    rows = []
    for label in sorted(set(bw) & set(aw)):
        b, a = bw[label], aw[label]
        cond = []
        for k, tol in comp.items():
            bv, av = _num(b["conditions"].get(k)), _num(a["conditions"].get(k))
            r = _rel(bv, av)
            cond.append({"field": k, "before": bv, "after": av, "rel": r, "flag": (r is not None and abs(r) > tol)})
        for k in ALT_FIELDS:
            bv, av = _num(b["conditions"].get(k)), _num(a["conditions"].get(k))
            cond.append({"field": k, "before": bv, "after": av, "rel": _rel(bv, av), "flag": bool(_alt_flag(k, bv, av))})
        axes = {}
        for axis in ("roll", "pitch", "yaw"):
            tb, ta = b["axes"][axis]["tracking"], a["axes"][axis]["tracking"]
            axes[axis] = {m: {"before": tb.get(m), "after": ta.get(m), "rel": _rel(tb.get(m), ta.get(m))} for m in METRICS}
            # 延遲只採「可採信」的（rate.analyze 的 lag.reliable；舊格式沒有這個鍵就不採用）
            lb, la = b["axes"][axis]["lag"], a["axes"][axis]["lag"]
            axes[axis]["lag_s"] = {"before": lb.get("lag_s") if lb.get("reliable") else None,
                                   "after": la.get("lag_s") if la.get("reliable") else None}
            pb, pa = b["axes"][axis].get("pid") or {}, a["axes"][axis].get("pid") or {}
            axes[axis]["limit_frac"] = {"before": pb.get("limit_frac"), "after": pa.get("limit_frac")}
        flagged = [c["field"] for c in cond if c["flag"]]
        unchecked = [c["field"] for c in cond if c["before"] is None or c["after"] is None]
        rows.append({"label": label, "duration_s": {"before": b["duration_s"], "after": a["duration_s"]},
                     "conditions": cond, "comparable": not flagged, "flagged": flagged, "unchecked": unchecked,
                     "fully_checked": not unchecked, "axes": axes})
    return {
        "before": before.get("file"), "after": after.get("file"),
        "vehicle": veh,
        **({"frame_note": frame_note} if frame_note else {}),
        "firmware_note": fw_note,
        "unmatched_before": sorted(set(bw) - set(aw)), "unmatched_after": sorted(set(aw) - set(bw)),
        "rows": rows,
        "comparability_thresholds": {**comp, "alt_median_m": f"任一方向差 > {ALT_RATIO:g} 倍（較小者至少當 {ALT_FLOOR_M:g} m）",
                                     "alt_range_m": f"相差 > {ALT_RANGE_TOL_M:g} m"},
        "note": "可比性門檻是提示值、沒有文獻依據；條件差異大時不宣稱改善完全來自參數修改。",
    }


def load(path: Path | str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def to_report(c: dict[str, Any]) -> str:
    def f(x: Any, nd: int = 2) -> str:
        return "—" if x is None else f"{x:.{nd}f}"

    lines = ["# 修改前後比較", "", f"- 修改前：`{c['before']}`", f"- 修改後：`{c['after']}`"]
    if c.get("refused"):
        return "\n".join(lines + ["", f"**已拒絕比較**：{c['error']}"]) + "\n"
    veh = (c.get("vehicle") or {}).get("before") or {}
    if veh.get("kind") and veh["kind"] != KIND_QUADPLANE:           # QuadPlane 的 Markdown 逐位元沿用現行（Hero 黃金）
        lines.append(f"- 機型：{' '.join(x for x in (veh['label'], veh['frame_text']) if x)}")
    if c.get("frame_note"):
        lines.append(f"- ⚠ {c['frame_note']}")
    if c["firmware_note"]:
        lines.append(f"- ⚠ {c['firmware_note']}")
    lines.append(f"- {c['note']}")
    if c["unmatched_before"] or c["unmatched_after"]:
        lines.append(f"- 無法配對的區段：前 {c['unmatched_before']}、後 {c['unmatched_after']}")
    for r in c["rows"]:
        unchecked_txt = f"；**未檢查（任一邊沒有資料）：{'、'.join(r['unchecked'])}**" if r.get("unchecked") else ""
        if r["comparable"]:
            verdict = "提示欄位都在門檻內" + unchecked_txt + "；重量、風、輸出裕度沒檢查"
        else:
            verdict = "條件可能不可比：" + "、".join(r["flagged"]) + unchecked_txt
        lines += ["", f"## {r['label']}（{verdict}）", "",
                  "| 條件 | 前 | 後 | 相對差 |", "|---|---|---|---|"]
        for x in r["conditions"]:
            lines.append(f"| {x['field']}{' ⚠' if x['flag'] else ''} | {f(x['before'])} | {f(x['after'])} | {f(x['rel'] * 100 if x['rel'] is not None else None, 1)} % |")
        lines += ["", "| 軸 | RMSE 前→後 | MAE 前→後 | 峰值誤差 前→後 | 延遲 (s) 前→後 | LIMIT 比例 前→後 |", "|---|---|---|---|---|---|"]
        for axis, a in r["axes"].items():
            lines.append(f"| {axis} | {f(a['rmse']['before'])}→{f(a['rmse']['after'])} | {f(a['mae']['before'])}→{f(a['mae']['after'])} | "
                         f"{f(a['peak_abs_err']['before'])}→{f(a['peak_abs_err']['after'])} | {f(a['lag_s']['before'], 3)}→{f(a['lag_s']['after'], 3)} | "
                         f"{f(a['limit_frac']['before'], 3)}→{f(a['limit_frac']['after'], 3)} |")
    return "\n".join(lines) + "\n"
