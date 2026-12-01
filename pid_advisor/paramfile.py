"""參數檔（.param／.parm）解析、目標韌體版本檢查、兩份差異。只讀檔，不產生可匯入的修改檔。

格式：Mission Planner ``NAME,VALUE``、SITL ``NAME VALUE``、QGroundControl ``<sys> <comp> NAME VALUE <type>``（tab 分隔）。
跟來源專案（vtol-hil-studio）的 ``vtol_hil.params.values.parse_param_file`` 不同：這裡**大聲回報**無法解析的行與重複的名稱，並認得 QGC 格式（那個解析器會把 QGC 的
系統編號當成參數名）。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core import vehicle as vmod
from core.vehicle import KIND_COPTER, KIND_HELI, VehicleProfile
from pid_advisor.f32 import as_f32, fmt_param
from pid_advisor import firmware as fwmod
from pid_advisor.dflog import sha256_file

_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,15}$")
_RENAMES_PATH = Path(__file__).resolve().parent / "data" / "param_renames.json"

#: 調參相關群組（只用來把報告分組；不代表要改）
TUNING_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("VTOL rate（C）", ("Q_A_RAT_",)),
    ("VTOL 姿態與命令整形（D）", ("Q_A_ANG_", "Q_A_ACCEL_", "Q_A_RATE_", "Q_A_INPUT_TC", "Q_A_ANGLE_", "Q_A_SLEW_", "Q_A_THR_", "Q_ANGLE_MAX")),
    ("濾波（B）", ("INS_GYRO_FILTER", "INS_ACCEL_FILTER", "INS_HNTCH_", "INS_HNTC2_", "FFT_", "INS_LOG_BAT_", "INS_RAW_LOG_OPT", "INS_FAST_SAMPLE")),
    ("馬達與推力（A／E）", ("Q_M_",)),
    ("VTOL 垂直與水平位置控制（E／F）", ("Q_P_",)),
    ("Loiter／WP（F）", ("Q_LOIT_", "Q_WP_")),
    ("轉換與輔助（H）", ("Q_ASSIST_", "Q_TRANS", "Q_TRANSITION_MS", "Q_FWD_", "Q_VFWD_", "ARSPD_", "AIRSPEED_")),
    ("固定翼（G）", ("RLL_RATE_", "PTCH_RATE_", "YAW_RATE_", "RLL2SRV_", "PTCH2SRV_", "YAW2SRV_", "TECS_")),
    ("構型（A）", ("Q_FRAME_", "Q_TILT_", "Q_TAILSIT_", "Q_ENABLE", "SERVO_BLH_", "SERVO_DSHOT_")),
    ("記錄設定", ("LOG_BITMASK", "LOG_DISARMED", "SCHED_LOOP_RATE")),
)


#: 多旋翼（ArduCopter）的調參相關群組：姿態控制器是 ``ATC_``（QuadPlane 的 ``Q_A_``）、馬達 ``MOT_``（``Q_M_``）、位置 ``PSC_``（``Q_P_``）、``WPNAV_`` / ``LOIT_``（``Q_WP_`` / ``Q_LOIT_``）。
#: 順序有意義（``group_of`` 取第一個符合的）：``ATC_RAT_`` 先於其餘 ``ATC_``。沒有 VTOL／轉換／固定翼的群組。
COPTER_TUNING_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("rate（C）", ("ATC_RAT_",)),
    ("姿態與命令整形（D）", ("ATC_",)),
    ("濾波（B）", ("INS_GYRO_FILTER", "INS_ACCEL_FILTER", "INS_HNTCH_", "INS_HNTC2_", "FFT_", "INS_LOG_BAT_", "INS_RAW_LOG_OPT", "INS_FAST_SAMPLE")),
    ("馬達與推力（A／E）", ("MOT_",)),
    ("垂直與水平位置控制（E／F）", ("PSC_",)),
    ("Loiter／WP（F）", ("LOIT_", "WPNAV_")),
    ("構型（A）", ("FRAME_", "SERVO_BLH_", "SERVO_DSHOT_")),
    ("記錄設定", ("LOG_BITMASK", "LOG_DISARMED", "SCHED_LOOP_RATE")),
)


def groups_for(prof: VehicleProfile | None) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """機型 → 調參相關群組表：多旋翼（以及同一份 ArduCopter 韌體的直升機）用 ``COPTER_TUNING_GROUPS``；QuadPlane、固定翼、**無法判定**維持現行的
    ``TUNING_GROUPS``（舊行為：只有參數名證據不夠時不擅自換表；分組只是報告的排版，不代表要改）。"""
    return COPTER_TUNING_GROUPS if prof is not None and prof.kind in (KIND_COPTER, KIND_HELI) else TUNING_GROUPS


#: 被「ENABLE 旗標」隱藏的群組：旗標參數為 0 時，群組內其他參數不會出現在讀回的全表（參數名清單因此沒有它們），但原始碼裡存在。
#: 只收已讀原始碼確認的前綴。
ENABLE_GATED_PREFIXES: dict[str, tuple[str, str]] = {
    "BATT_": ("BATT_MONITOR", "874611a libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:58（MONITOR 帶 AP_PARAM_FLAG_ENABLE）"),
}


@dataclass
class ParamFile:
    path: Path
    sha256: str
    fmt: str  # "mp" / "space" / "qgc" / "mixed"
    values: dict[str, float]
    comments: dict[str, str] = field(default_factory=dict)
    bad_lines: list[tuple[int, str]] = field(default_factory=list)
    duplicates: list[tuple[str, float, float]] = field(default_factory=list)


def parse(path: Path | str) -> ParamFile:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    values: dict[str, float] = {}
    comments: dict[str, str] = {}
    bad: list[tuple[int, str]] = []
    dups: list[tuple[str, float, float]] = []
    kinds: set[str] = set()
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        body, _, comment = line.partition("#")
        body = body.strip()
        if "," in body:
            parts = [x.strip() for x in body.split(",")]
            kind = "mp"
        else:
            parts = body.split()
            kind = "space"
        # QGC：sys comp NAME VALUE TYPE
        if len(parts) >= 4 and parts[0].isdigit() and parts[1].isdigit() and _NAME_RE.match(parts[2].upper() or "_"):
            parts = parts[2:4]
            kind = "qgc"
        if len(parts) < 2 or not _NAME_RE.match(parts[0].upper()):
            bad.append((lineno, raw))
            continue
        name = parts[0].upper()
        try:
            v = float(parts[1])
        except ValueError:
            bad.append((lineno, raw))
            continue
        if not math.isfinite(v):
            bad.append((lineno, raw))
            continue
        if name in values and as_f32(values[name]) != as_f32(v):
            dups.append((name, values[name], v))
        values[name] = v
        if comment.strip():
            comments[name] = comment.strip()
        kinds.add(kind)
    fmt = kinds.pop() if len(kinds) == 1 else ("mixed" if kinds else "empty")
    return ParamFile(p, sha256_file(p), fmt, values, comments, bad, dups)


def load_renames(path: Path | None = None) -> list[dict[str, Any]]:
    """舊名→新名對照（含倍率與出處）。檔不存在回空清單——此時舊名只會被列成「不在目標版本」。"""
    p = path or _RENAMES_PATH
    if not p.is_file():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    return list(data.get("renames", []))


def group_of(name: str, groups: tuple[tuple[str, tuple[str, ...]], ...] = TUNING_GROUPS) -> str | None:
    for label, prefixes in groups:
        if any(name == pre or name.startswith(pre) for pre in prefixes):
            return label
    return None


def from_params(values: Mapping[str, Any], label: str = "（記憶體中的參數）") -> ParamFile:
    """記憶體裡的參數表（例如 log 的 PARM 最後值：``DataFlashLog.params()[0]``）→ ``ParamFile``，讓版本檢查、分組、差異對 .param 檔與 log 一視同仁。

    ``label`` 當作檔名顯示；``sha256`` 是『依名稱排序的 ``名稱,值`` 逐行文字』的雜湊（同一組參數得到同一個值，與來源檔格式無關）；沒有註解、壞行與重複。
    名稱一律轉大寫、值轉 float；非有限的值（NaN／inf）略過（與 ``parse`` 同規則）。
    """
    vals: dict[str, float] = {}
    for k, v in values.items():
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if math.isfinite(f):
            vals[str(k).upper()] = f
    text = "\n".join(f"{n},{vals[n]!r}" for n in sorted(vals)) + "\n"
    return ParamFile(Path(label), hashlib.sha256(text.encode("utf-8")).hexdigest(), "memory", vals)


def profile_of(pf: ParamFile, vehicle: str | None = None) -> VehicleProfile:
    """.param 的機型（只靠參數名：沒有韌體字串，所以信心 low；``Q_A_RAT_RLL_P`` → QuadPlane、``ATC_RAT_RLL_P`` → 多旋翼、都沒有 → 無法判定）。``vehicle``：手動改判。"""
    return vmod.detect(vmod.facts_from_params(pf.values), override=vehicle)


_FAMILY_LABEL = {fwmod.FAMILY_PLANE: "ArduPlane（QuadPlane／固定翼）", fwmod.FAMILY_COPTER: "ArduCopter（多旋翼）"}
#: 機型 → 它的參數表屬於哪個家族（None＝無法判定，不擋）
_KIND_FAMILY = {vmod.KIND_QUADPLANE: fwmod.FAMILY_PLANE, vmod.KIND_PLANE: fwmod.FAMILY_PLANE, vmod.KIND_COPTER: fwmod.FAMILY_COPTER, vmod.KIND_HELI: fwmod.FAMILY_COPTER}


def check_version(pf: ParamFile, firmware: str, profile: VehicleProfile | None = None) -> dict[str, Any]:
    """逐名對照目標韌體的參數名清單。回報不存在的名字、其中屬於已知舊名者（新名＋倍率＋出處），以及 ``importable_ok``。

    名單是某個**機型家族**的參數表（``firmware.PARAM_LIST_FAMILY``）：.param 的機型（``profile``，不給就由參數名判定）家族不同 → ``checked=False``，
    不逐名比對（把 Copter 的檔拿去對 Plane 的名單，幾乎所有名稱都會被標成『未知』，那是假訊息）；機型無法判定時不擋（舊行為）。
    改名表（``param_renames.json``）是 ArduPlane 4.6.3 → 874611a 的搬遷，只在對照 874611a 名單（``firmware.RENAMES_TARGET_LIST``）時套用：
    以 4.6.3 名單為目標時舊名本來就是對的名字，不存在的名字一律算「未知」。名單不是由原始碼建置（``verified_source`` 為 False）時附 ``list_source``。
    """
    try:
        names = fwmod.load_param_names(firmware)
    except KeyError as e:
        return {"firmware": firmware, "checked": False, "reason": str(e), "importable_ok": False,
                "unknown": [], "renamed": [], "n": len(pf.values)}
    family = fwmod.param_list_family(firmware) or fwmod.FAMILY_PLANE
    prof = profile if profile is not None else profile_of(pf)
    file_family = _KIND_FAMILY.get(prof.kind)
    if file_family is not None and file_family != family:
        return {"firmware": firmware, "checked": False, "importable_ok": False, "unknown": [], "renamed": [], "n": len(pf.values),
                "reason": f"名單 {firmware} 是{_FAMILY_LABEL[family]}的參數表，這份參數判定為{prof.label}（{'；'.join(prof.evidence) or '參數名'}，信心 {prof.confidence}）："
                          f"兩種機型的參數名不同，逐名比對沒有意義（幾乎所有名稱都會被標成『未知』）；要檢查請改用該機型的名單或用 --vehicle 改判",
                "list_family": family, "file_kind": prof.kind}
    plane = family == fwmod.FAMILY_PLANE
    key = fwmod.param_list_key(firmware)
    use_renames = plane and key == fwmod.RENAMES_TARGET_LIST
    renames = {r["old"]: r for r in load_renames()} if use_renames else {}
    unknown: list[str] = []
    renamed: list[dict[str, Any]] = []
    for n in sorted(pf.values):
        if n in names:
            continue
        if n in renames:
            r = renames[n]
            renamed.append({"old": n, "value": pf.values[n], "new": r.get("new"), "scale": r.get("scale"), "from_version": r.get("from_version"),
                            "unit_old": r.get("unit_old"), "unit_new": r.get("unit_new"),
                            "status": r.get("status"), "evidence": r.get("evidence")})
        else:
            unknown.append(n)
    maybe_gated = [n for n in unknown if any(n.startswith(p) and n != flag for p, (flag, _src) in ENABLE_GATED_PREFIXES.items())]
    out = {
        "firmware": firmware,
        "checked": True,
        "n": len(pf.values),
        "unknown": unknown,
        "maybe_gated": maybe_gated,  # unknown 的子集：可能只是被 ENABLE 旗標隱藏，不一定不存在（仍要查 var_info 確認）
        "renamed": renamed,
        # 有任何名字不在目標版本、或檔案有壞行／重複，就不准產生可匯入檔
        "importable_ok": not unknown and not renamed and not pf.bad_lines and not pf.duplicates,
        "renames_table": ((str(_RENAMES_PATH) if _RENAMES_PATH.is_file() else "（尚未建立：舊名無法自動對到新名）") if use_renames
                          else "（目標就是 ArduPlane 4.6.3：改名表只用在對照 874611a 時）" if plane
                          else "（多旋翼名單沒有改名表：改名表只涵蓋 ArduPlane 4.6.3 → 874611a）"),
    }
    if not fwmod.PARAM_LIST_SOURCE[key]["verified_source"]:       # 名單不是由原始碼建置：要明說(874611a 名單維持現行輸出，黃金不變)
        out["list_source"] = dict(fwmod.PARAM_LIST_SOURCE[key])
    return out


def grouped(pf: ParamFile, groups: tuple[tuple[str, tuple[str, ...]], ...] = TUNING_GROUPS) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for n in sorted(pf.values):
        g = group_of(n, groups)
        if g:
            out.setdefault(g, {})[n] = pf.values[n]
    return out


def diff(a: ParamFile, b: ParamFile, groups: tuple[tuple[str, tuple[str, ...]], ...] = TUNING_GROUPS) -> dict[str, Any]:
    """a→b 的差異（以 float32 比較，MAVLink 的參數值是 float32）。相對變化在 |a| 太小時不算（回 None）。``groups``：``changed[].group`` 用的群組表（``groups_for``）。"""
    changed = []
    for n in sorted(set(a.values) & set(b.values)):
        va, vb = a.values[n], b.values[n]
        if as_f32(va) == as_f32(vb):
            continue
        rel = (vb - va) / abs(va) if abs(va) > 1e-9 else None
        changed.append({"name": n, "a": fmt_param(va), "b": fmt_param(vb), "delta": vb - va, "rel": rel, "group": group_of(n, groups)})
    return {
        "a": str(a.path), "b": str(b.path),
        "changed": changed,
        "only_a": sorted(set(a.values) - set(b.values)),
        "only_b": sorted(set(b.values) - set(a.values)),
    }


def _vehicle_line(prof: VehicleProfile) -> str:
    """報告的機型行（QuadPlane 不寫：Hero 的 Markdown 逐位元沿用現行）。機型只靠參數名判定，所以寫出信心與分組表的選擇。"""
    base = f"- 機型（由參數名判定，信心 {prof.confidence}）：{' '.join(x for x in (prof.label, prof.frame_text) if x)}"
    if prof.kind in (KIND_COPTER, KIND_HELI):
        return base + "；調參群組用多旋翼的 ATC_／MOT_／PSC_ 表"
    if prof.kind == vmod.KIND_UNKNOWN:
        return base + "（沒有 Q_A_RAT_ 或 ATC_RAT_ 的證據）；調參群組沿用 QuadPlane 的 Q_ 表，名單逐名檢查不擋"
    return base


def to_report(pf: ParamFile, version: dict[str, Any] | None, d: dict[str, Any] | None, profile: VehicleProfile | None = None) -> str:
    """``profile``：這份參數的機型（``profile_of``）；不給就由參數名判定。決定機型行與調參群組表（多旋翼 ATC_／MOT_／PSC_、其餘沿用 Q_）。"""
    prof = profile if profile is not None else profile_of(pf)
    lines = [f"# 參數檔檢查：{pf.path.name}", "", f"- sha256：`{pf.sha256}`", f"- 格式：{pf.fmt}；參數數：{len(pf.values)}"]
    if prof.kind != vmod.KIND_QUADPLANE:
        lines.append(_vehicle_line(prof))
    if pf.bad_lines:
        lines.append(f"- ⚠ 無法解析的行 {len(pf.bad_lines)} 行：" + "；".join(f"第 {n} 行 `{t.strip()[:60]}`" for n, t in pf.bad_lines[:10]))
    if pf.duplicates:
        lines.append(f"- ⚠ 重複名稱且值不同 {len(pf.duplicates)} 個（以最後一個為準）：" + "、".join(n for n, _, _ in pf.duplicates[:20]))
    if version is not None:
        lines += ["", f"## 對照目標韌體 {version['firmware']}", ""]
        if not version.get("checked"):
            lines.append(f"- **未檢查**：{version.get('reason')}。名稱與單位一律標「未驗證」，不產生可匯入檔。")
        else:
            lines.append(f"- 不在目標版本參數名清單的名字：{len(version['unknown'])} 個" + ("：" + "、".join(version["unknown"][:40]) if version["unknown"] else ""))
            if version["unknown"]:
                src_txt = "清單是 SITL 讀回的全表" if not version.get("list_source") else "清單是某份 log 開機寫出的 PARM 全表（不是原始碼）"
                lines.append(f"  - 「不在清單」不等於「不存在」：{src_txt}，ENABLE 關閉時隱藏的群組（例如 BATT_MONITOR=0 時的 BATT_*、"
                             "INS_HNTCH_ENABLE=0 時的子參數）不會出現；也可能是改名表沒收的改名。要以原始碼 var_info 確認，確認前一律未驗證。")
            if version.get("maybe_gated"):
                flags = "；".join(f"`{p}*` 受 `{f}` 控制（{s}）" for p, (f, s) in ENABLE_GATED_PREFIXES.items())
                lines.append(f"  - 其中 {'、'.join(version['maybe_gated'])} 屬被 ENABLE 旗標隱藏的群組成員，很可能只是目標板旗標為 0 所致：{flags}。"
                             "要寫入前先確認旗標值；名稱本身仍要對 var_info 確認。")
            if version["renamed"]:
                lines += ["", "| 舊名＝值 | 874611a 名 | 舊版 | 換算 | 舊單位 → 新單位 | 依據 |", "|---|---|---|---|---|---|"]
            for r in version["renamed"]:
                ev = str(r.get("evidence") or "").split("；")
                ev_s = "；".join(ev[:2]) + (f"…（共 {len(ev)} 筆，見改名表）" if len(ev) > 2 else "")
                lines.append(f"| `{r['old']}`={fmt_param(r['value'])} | `{r['new']}` | {r.get('from_version') or '?'} | {r.get('scale')} | "
                             f"{r.get('unit_old')} → {r.get('unit_new')} | {r.get('status')}：{ev_s} |")
            if version["renamed"]:
                lines += ["", "**舊名不可只改名照搬數值**：用名稱寫入（GCS 載入 .param、PARAM_SET、SITL --defaults）時韌體完全不換算；"
                              "只有開機時 EEPROM 裡的舊 key 在條件成立下會自動換算一次（見 `pid_advisor/knowledge/parameter_version_map.md`）。"]
            if version.get("list_source"):
                lines.append(f"- 名單出處：{version['list_source']['label']}" + ("" if version["list_source"]["verified_source"] else "；**不是由原始碼建置**，被 ENABLE 旗標關閉的功能其參數不在名單內"))
            lines.append(f"- 可產生可匯入檔：{'是' if version['importable_ok'] else '否'}")
    lines += ["", "## 調參相關參數（只列出，不代表要改）", ""]
    for g, vals in grouped(pf, groups_for(prof)).items():
        lines.append(f"### {g}")
        lines.append("")
        lines.append("| 參數 | 值 | 檔內註解 |")
        lines.append("|---|---|---|")
        for n, v in vals.items():
            lines.append(f"| `{n}` | {fmt_param(v)} | {pf.comments.get(n, '')} |")
        lines.append("")
    if d is not None:
        lines += [f"## 與 {Path(d['b']).name} 的差異", ""]
        if d.get("vehicle_note"):
            lines += [f"- ⚠ {d['vehicle_note']}", ""]
        lines += ["| 參數 | 本檔 | 對照檔 | 相對變化 | 群組 |", "|---|---|---|---|---|"]
        for c in d["changed"]:
            rel = f"{c['rel'] * 100:+.1f} %" if c["rel"] is not None else "—"
            lines.append(f"| `{c['name']}` | {c['a']} | {c['b']} | {rel} | {c['group'] or ''} |")
        lines.append("")
        lines.append(f"- 只在本檔：{len(d['only_a'])} 個；只在對照檔：{len(d['only_b'])} 個")
    return "\n".join(lines) + "\n"
