"""資料盤點：列檔、sha256、Log 的 message／欄位／單位／速率、韌體版本、機型、模式、可做與不可做的分析。只讀。

「可做與不可做的分析」依機型（``VehicleProfile``）：QuadPlane 用 ``ANALYSIS_NEEDS``（現行標籤，Hero 黃金不變）；多旋翼用 ``COPTER_ANALYSIS_NEEDS``（中性標籤、
``CTUN`` / ``PIDx``、起降事件 EV；轉換列是 N/A）；不支援的機型（固定翼、直升機、未知）只給 census 與模式，其餘列 N/A 並附機型的原因。
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from core.vehicle import KIND_COPTER, KIND_QUADPLANE, VehicleProfile
from pid_advisor import firmware as fwmod
from pid_advisor import paramfile
from pid_advisor.dflog import DataFlashLog, is_dataflash_bin, sha256_file

#: 每種分析需要的 message 與欄位（欄位名照 874611a；別的版本以該 Log 的 FMT 為準，缺了就列出來）
ANALYSIS_NEEDS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "模式與事件切段": [("MODE", ("ModeNum",)), ("ARM", ("ArmState",)), ("STAT", ("isFlying",))],
    "VTOL rate 追蹤（C）": [("RATE", ("RDes", "R", "ROut", "PDes", "P", "POut", "YDes", "Y", "YOut"))],
    "VTOL PID 各項與 LIMIT 旗標（C）": [("PIQR", ("P", "I", "D", "FF", "Flags")), ("PIQP", ("P", "I", "D", "FF", "Flags")), ("PIQY", ("P", "I", "D", "FF", "Flags"))],
    "VTOL 姿態（D）": [("ATT", ("DesRoll", "Roll", "DesPitch", "Pitch"))],
    "VTOL 垂直（E）": [("QTUN", ("ThO", "ThH", "DCRt", "CRt", "DAlt", "Alt")), ("PIQA", ("P", "I", "D", "Flags"))],
    "VTOL 水平（F）": [("PSCN", ()), ("PSCE", ())],
    "振動（A）": [("VIBE", ("VibeX", "VibeY", "VibeZ", "Clip"))],
    "陀螺頻譜（B，需 batch sampler 或 raw IMU）": [("ISBH", ()), ("ISBD", ())],
    "馬達輸出與限制（A／E）": [("RCOU", ()), ("MOTB", ("ThLimit", "LiftMax"))],
    "電池與壓降（A）": [("BAT", ("Volt", "Curr"))],
    "轉換（H）": [("QTUN", ("Trn", "Ast")), ("ARSP", ("Airspeed",)), ("CTUN", ("ThO",))],
    "估測（A）": [("XKF4", ("SV", "SP", "SH", "SM"))],
}


#: 多旋翼的需求表：標籤中性（沒有「VTOL」）、油門表 CTUN、PID 是 PIDR/PIDP/PIDY/PIDA、空中判斷證據是 EV（NOT_LANDED / LAND_COMPLETE；沒有 STAT.isFlying）。
#: 「轉換（H）」多旋翼沒有（VTOL／固定翼轉換）→ ``COPTER_NA`` 列出來並標 N/A，不默默省略。
COPTER_ANALYSIS_NEEDS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "模式與事件切段": [("MODE", ("ModeNum",)), ("ARM", ("ArmState",)), ("EV", ("Id",))],
    "rate 追蹤（C）": [("RATE", ("RDes", "R", "ROut", "PDes", "P", "POut", "YDes", "Y", "YOut"))],
    "PID 各項與 LIMIT 旗標（C）": [("PIDR", ("P", "I", "D", "FF", "Flags")), ("PIDP", ("P", "I", "D", "FF", "Flags")), ("PIDY", ("P", "I", "D", "FF", "Flags"))],
    "姿態（D）": [("ATT", ("DesRoll", "Roll", "DesPitch", "Pitch"))],
    "垂直（E）": [("CTUN", ("ThO", "ThH", "DCRt", "CRt", "DAlt", "Alt")), ("PIDA", ("P", "I", "D", "Flags"))],
    "水平（F）": [("PSCN", ()), ("PSCE", ())],
    "振動（A）": [("VIBE", ("VibeX", "VibeY", "VibeZ", "Clip"))],
    "陀螺頻譜（B，需 batch sampler 或 raw IMU）": [("ISBH", ()), ("ISBD", ())],
    "馬達輸出與限制（A／E）": [("RCOU", ()), ("MOTB", ("ThLimit", "LiftMax"))],
    "電池與壓降（A）": [("BAT", ("Volt", "Curr"))],
    "估測（A）": [("XKF4", ("SV", "SP", "SH", "SM"))],
}
COPTER_NA: dict[str, str] = {"轉換（H）": "N/A：多旋翼沒有 VTOL／固定翼轉換"}


def needs_for(prof: VehicleProfile | None) -> dict[str, list[tuple[str, tuple[str, ...]]]]:
    """這個機型要檢查的分析需求。QuadPlane（以及沒有 profile 時）回**同一個** ``ANALYSIS_NEEDS`` dict 物件；多旋翼回 ``COPTER_ANALYSIS_NEEDS``；
    其他機型（固定翼、直升機、未知）沒有需求表（``{}``）：``_availability`` 把所有列標成 N/A。"""
    if prof is None or prof.kind == KIND_QUADPLANE:
        return ANALYSIS_NEEDS
    return COPTER_ANALYSIS_NEEDS if prof.kind == KIND_COPTER else {}


def _availability(log: DataFlashLog, census: dict[str, dict[str, Any]], prof: VehicleProfile | None = None) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if prof is not None and not prof.supported:
        # 不支援的機型：census 與模式照給（在別處），所有分析列 N/A 並附原因（不假裝『缺資料』）
        return {name: {"ok": False, "na": True, "missing": [], "note": prof.reason} for name in (*COPTER_ANALYSIS_NEEDS, *COPTER_NA)}
    for name, needs in needs_for(prof).items():
        missing = []
        for msg, fields in needs:
            if not log.has(msg):
                info = log.messages.get(msg)
                missing.append(f"{msg}（{'有格式但 0 筆' if info else '沒有'}）")
                continue
            lack = [f for f in fields if f not in log.info(msg).field_names]
            if lack:
                missing.append(f"{msg} 缺欄位 {','.join(lack)}")
        out[name] = {"ok": not missing, "missing": missing}
    if prof is not None and prof.kind == KIND_COPTER:
        out.update({name: {"ok": False, "na": True, "missing": [], "note": why} for name, why in COPTER_NA.items()})
    # 頻譜的額外限制：沒有 batch sampler 時，只能說明 IMU 速率
    spec = out["陀螺頻譜（B，需 batch sampler 或 raw IMU）"]
    if not spec["ok"]:
        if log.has("GYR"):
            spec["note"] = "有 GYR（raw IMU）可用，但要先確認取樣率與缺樣"
        elif log.has("IMU"):
            c = census.get("IMU", {})
            per = c.get("rate_hz_per_instance") or c.get("rate_hz") or 0
            spec["note"] = f"只有一般 IMU（每個實例約 {per:.0f} Hz，共 {c.get('n_instances', 1)} 個實例），不足以評估完整陀螺頻譜"
    return out


def inventory_log(log: DataFlashLog) -> dict[str, Any]:
    """已經開好的 ``DataFlashLog`` 的盤點項目（``inventory_bin`` 開檔後做的事；``api.analyze_all`` 開一次檔就能跑完全流程）。不關閉 ``log``。"""
    prof = log.profile
    fw = fwmod.identify(log)
    census = log.census()
    params, changes = log.params()
    modes = []
    if log.has("MODE", ("ModeNum",)):
        d = log.read("MODE", ("ModeNum",))
        for t, n in zip(d["t"], d["ModeNum"], strict=True):
            modes.append({"t": float(t), "num": int(n), "name": fwmod.mode_name(int(n), fw, prof)})
    notes = []
    for (msg, fld), _v in fwmod.FIELD_UNIT_NOTES.items():
        if log.has(msg, (fld,)):
            n = fwmod.field_note(fw, msg, fld)
            if n:
                notes.append({"field": f"{msg}.{fld}", "note": n})
    span = log.time_span()
    return {
        "kind": "dataflash_bin",
        "path": str(log.path),
        "size": log.size,
        "sha256": log.sha256,
        "firmware": {"label": fw.label(), "vehicle": fw.vehicle, "version": fw.version, "git": fw.git_hash,
                     "source": fw.source, "verified": fw.verified},
        "vehicle": prof.to_dict(),
        "time_span_s": list(span) if span else None,
        "duration_s": (span[1] - span[0]) if span else None,
        "n_params_in_log": len(params),
        "param_changes_in_log": changes,
        "modes": modes,
        "messages": census,
        "analyses": _availability(log, census, prof),
        "field_unit_notes": notes,
        "unchanged_after_read": log.verify_unchanged(),
    }


def inventory_bin(path: Path, vehicle: str | None = None) -> dict[str, Any]:
    """``vehicle``：手動改判機型（``--vehicle``；``core.vehicle.KINDS`` 之一），不給就用偵測的。"""
    with (DataFlashLog(path, vehicle=vehicle) if vehicle else DataFlashLog(path)) as log:
        res = inventory_log(log)
    res["path"] = str(path)         # 呼叫端給什麼就寫什麼（字串與 Path 的斜線寫法不同）；鍵的位置不變
    return res


def inventory_of_log(log: DataFlashLog) -> dict[str, Any]:
    """只有這一份已開 log 的盤點（形狀同 ``inventory([這個 .bin])``）。"""
    return {"files": [inventory_log(log)], "n_files": 1}


def inventory_csv(path: Path, max_rows: int = 2_000_000) -> dict[str, Any]:
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        rd = csv.reader(fh)
        header = next(rd, [])
        n = 0
        for _ in rd:
            n += 1
            if n >= max_rows:
                break
    tcols = [c for c in header if c.lower() in ("timeus", "time_us", "timestamp", "time", "time_s", "t")]
    return {"kind": "csv", "path": str(path), "size": path.stat().st_size, "sha256": sha256_file(path), "columns": header,
            "rows": n, "rows_truncated": n >= max_rows, "time_columns": tcols,
            "note": "CSV 沒有單位與型別資訊：使用前要問清楚是哪個工具匯出的、時間基準與單位" + ("" if tcols else "；**找不到時間欄**")}


def inventory_param(path: Path, firmware: str | None) -> dict[str, Any]:
    pf = paramfile.parse(path)
    res: dict[str, Any] = {"kind": "param", "path": str(path), "size": path.stat().st_size, "sha256": pf.sha256, "format": pf.fmt,
                           "n": len(pf.values), "bad_lines": pf.bad_lines, "duplicates": pf.duplicates}
    if firmware:
        res["version_check"] = paramfile.check_version(pf, firmware)
    return res


def classify(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".bin",) or is_dataflash_bin(path):
        return "bin" if is_dataflash_bin(path) else "bin_unreadable"
    if ext in (".param", ".parm", ".params"):
        return "param"
    if ext == ".csv":
        return "csv"
    if ext == ".tlog":
        return "tlog"
    if ext == ".log":
        return "text_log"
    return "other"


def inventory(paths: list[Path], *, firmware: str | None = None, vehicle: str | None = None) -> dict[str, Any]:
    files: list[Path] = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(x for x in p.rglob("*") if x.is_file())
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"找不到：{p}")
    items = []
    for f in files:
        k = classify(f)
        try:
            if k == "bin":
                items.append(inventory_bin(f, vehicle))
            elif k == "param":
                items.append(inventory_param(f, firmware))
            elif k == "csv":
                items.append(inventory_csv(f))
            else:
                items.append({"kind": k, "path": str(f), "size": f.stat().st_size, "sha256": sha256_file(f),
                              "note": {"tlog": "MAVLink 遙測紀錄：本版不解析（rate 分析用 .BIN）",
                                       "text_log": "文字格式 DataFlash 或其他 .log：本版不解析",
                                       "bin_unreadable": "副檔名 .bin 但開頭不是 DataFlash 封包"}.get(k, "未知類型，不解析")})
        except Exception as e:  # noqa: BLE001  單一檔失敗不影響其他檔，但要大聲記下
            items.append({"kind": k, "path": str(f), "error": f"{type(e).__name__}: {e}"})
    return {"files": items, "n_files": len(items)}


def to_report(inv: dict[str, Any]) -> str:
    lines = ["# 資料盤點", "", "| 檔案 | 類型 | 大小 | sha256（前 12） | 摘要 |", "|---|---|---|---|---|"]
    for it in inv["files"]:
        summ = it.get("error") or ""
        if it["kind"] == "dataflash_bin":
            summ = f"{it['firmware']['label']}；{(it['duration_s'] or 0):.0f} s；{len(it['messages'])} 種 message；模式 {len(it['modes'])} 次切換"
        elif it["kind"] == "param":
            summ = f"{it['n']} 個參數（{it['format']}）"
            vc = it.get("version_check")
            if vc and vc.get("checked"):
                summ += f"；不在 {vc['firmware']}：{len(vc['unknown'])}、舊名 {len(vc['renamed'])}"
        elif it["kind"] == "csv":
            summ = f"{len(it['columns'])} 欄 × {it['rows']} 列；時間欄：{', '.join(it['time_columns']) or '無'}"
        elif "note" in it:
            summ = it["note"]
        lines.append(f"| `{Path(it['path']).name}` | {it['kind']} | {it.get('size', '')} | `{str(it.get('sha256', ''))[:12]}` | {summ} |")
    for it in inv["files"]:
        if it["kind"] != "dataflash_bin":
            continue
        lines += ["", f"## {Path(it['path']).name}", "",
                  f"- 韌體：{it['firmware']['label']}（來源 {it['firmware']['source']}；{'已查證版本' if it['firmware']['verified'] else '**未查證版本**：模式編號、欄位單位與參數名都要另行確認'}）",
                  f"- 時間：{it['time_span_s']}；Log 內參數 {it['n_params_in_log']} 個；飛行中參數變更 {len(it['param_changes_in_log'])} 筆",
                  f"- 讀取前後 sha256 相同：{it['unchanged_after_read']}",
                  "- 模式序列：" + "、".join(f"{m['t']:.1f}s {m['name']}" for m in it["modes"][:30]), "",
                  "| 分析 | 可做 | 缺什麼 |", "|---|---|---|"]
        for name, a in it["analyses"].items():
            lines.append(f"| {name} | {'N/A' if a.get('na') else ('是' if a['ok'] else '否')} | {'；'.join([*a['missing'], *([a['note']] if a.get('note') else [])])} |")
        if it["field_unit_notes"]:
            lines += ["", "欄位單位注意："] + [f"- `{n['field']}`：{n['note']}" for n in it["field_unit_notes"]]
        lines += ["", "<details><summary>message 普查（筆數、速率、欄位單位）</summary>", "", "| message | 筆數 | 速率 Hz | 欄位（單位） |", "|---|---|---|---|"]
        for m, c in it["messages"].items():
            flds = ", ".join(
                (f"{k}({v['unit']}" + (f"×{v['mult']:g}" if v.get("mult") not in (None, 0.0, 1.0) else "") + ")") if v.get("unit") else k
                for k, v in c["fields"].items())
            rate = c.get("rate_hz")
            rate_txt = "" if rate is None else f"{rate:.1f}"
            if c.get("n_instances", 1) > 1:
                rate_txt += f"（{c['n_instances']} 實例，每實例 {c['rate_hz_per_instance']:.1f}）"
            lines.append(f"| {m} | {c['n']} | {rate_txt} | {flds} |")
        lines += ["", "</details>"]
    return "\n".join(lines) + "\n"
