"""韌體辨識與「依版本而定」的事實表。每一筆都附 874611a 原始碼出處；其他版本沒有查證就不套用（回傳「未驗證」）。

874611a＝本專案 HIL／SITL 的自訂 ArduPlane V4.8.0-dev（WSL 唯讀樹 ``~/ardupilot-airframe``，上游基底 85d417ee）。
實機若跑 4.6.3／4.7.x 等別的版本，這裡的模式編號、Log 欄位單位、參數名都要另行查證後才能用。

ArduPlane 4.6.3（``3fc7011a``，Hero 實機）只**逐項**查證過一部分（``PARTIAL_CHECKS``：模式編號、PID 旗標位元、寫入條件、幾個欄位的單位），
整個版本仍是「未查證」（``FirmwareId.verified`` 為 False）：知識庫與判讀規則大多引用 874611a 原始碼，沒有逐條對照到 4.6.3；
GUI 的 .param 匯出條件見 ``core.pid_types.proposal_gate``。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.vehicle import COPTER_MODES_SOURCE, KIND_COPTER, KIND_HELI, VehicleProfile
from pid_advisor.dflog import DataFlashLog

#: 已查證過的韌體（git hash 前 8 碼）→ 說明
KNOWN_FIRMWARE: dict[str, str] = {
    "874611aa": "ArduPlane V4.8.0-dev 自訂分支 airframe_base（本專案 HIL／SITL；上游基底 85d417ee＝2026-04-06 master）",
}

#: 不在 ``KNOWN_FIRMWARE``、但個別事實已對照原始碼的版本（git hash 前 8 碼）→ 查證過的項目與出處（其餘一律未驗證）。
#: 3fc7011a：本機原始碼樹 SRC-463-LOCAL（``knowledge/source_registry.md``；HEAD 3fc7011a7d「Plane: version to 4.6.3」），行號都在該樹讀過。
PARTIAL_CHECKS: dict[str, dict[str, str]] = {
    "3fc7011a": {
        "label": "ArduPlane V4.6.3 (3fc7011a)",
        "modes": "ArduPlane/mode.h:33-65（enum Number：0–25 與 874611a 相同，沒有 26 AUTOLAND）",
        "pid_flags": "libraries/AP_Logger/LogFile.cpp:481-518（Write_PID：LIMIT／PD_SUM_LIMIT／RESET／I_TERM_SET 的位元與 874611a 相同）",
        "PIQR": "ArduPlane/Log.cpp:29-35：距上次 VTOL 姿態控制 < 100 ms 才寫（與 874611a 相同）",
        "RATE": "ArduPlane/quadplane.cpp:1795-1806：馬達啟動、spool 不是 SHUT_DOWN、system ID 沒在跑時，每個主迴圈寫一次",
        "units": "FIELD_UNIT_NOTES 的 3fc7011a 條目：RATE.ADes／A（cm/s²，與 874611a 不同）、RATE.ROut、PIQR.Tar",
    },
}

#: ArduPlane 模式編號（874611a ArduPlane/mode.h:38-73，enum Number）。QAUTOTUNE 只在 QAUTOTUNE_ENABLED 時存在、AUTOLAND 只在 MODE_AUTOLAND_ENABLED 時存在。
PLANE_MODES_874611A: dict[int, str] = {
    0: "MANUAL", 1: "CIRCLE", 2: "STABILIZE", 3: "TRAINING", 4: "ACRO", 5: "FBWA", 6: "FBWB", 7: "CRUISE",
    8: "AUTOTUNE", 10: "AUTO", 11: "RTL", 12: "LOITER", 13: "TAKEOFF", 14: "AVOID_ADSB", 15: "GUIDED",
    16: "INITIALISING", 17: "QSTABILIZE", 18: "QHOVER", 19: "QLOITER", 20: "QLAND", 21: "QRTL", 22: "QAUTOTUNE",
    23: "QACRO", 24: "THERMAL", 25: "LOITER_ALT_QLAND", 26: "AUTOLAND",
}
PLANE_MODES_SOURCE = "874611a ArduPlane/mode.h:38-73"

#: ArduPlane 4.6.3 的模式編號（3fc7011a ArduPlane/mode.h:33-65）：與 874611a 相同，只少 26 AUTOLAND。
PLANE_MODES_463: dict[int, str] = {n: s for n, s in PLANE_MODES_874611A.items() if n != 26}
PLANE_MODES_463_SOURCE = "3fc7011a ArduPlane/mode.h:33-65"

#: 模式表已對照原始碼的韌體（git hash 前 8 碼）→（表, 出處）。在這裡的版本，模式名稱不加「未驗證」註記（即使整個版本不在 ``KNOWN_FIRMWARE``）。
PLANE_MODE_TABLES: dict[str, tuple[dict[int, str], str]] = {
    "874611aa": (PLANE_MODES_874611A, PLANE_MODES_SOURCE),
    "3fc7011a": (PLANE_MODES_463, PLANE_MODES_463_SOURCE),
}

#: VTOL（Q）模式編號（依上表）
Q_MODES = frozenset({17, 18, 19, 20, 21, 22, 23, 25})

#: PID 系列 message（PIQR/PIQP/PIQY/PIQA、PIDR/PIDP/PIDY）的 Flags 位元（874611a libraries/AP_Logger/LogFile.cpp:504-525）
PID_FLAGS: dict[str, int] = {"LIMIT": 1 << 0, "PD_SUM_LIMIT": 1 << 1, "RESET": 1 << 2, "I_TERM_SET": 1 << 3}
PID_FLAGS_SOURCE = "874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）"

#: 寫入條件（874611a）
LOG_CONDITIONS: dict[str, str] = {
    "PIQR": "ArduPlane/Log.cpp:30-35：距上次 VTOL 姿態控制 < 100 ms 才寫（固定翼段沒有）",
    "RATE": "ArduPlane/quadplane.cpp:1825、4899 呼叫 attitude_control->Write_Rate（VTOL 姿態控制在跑時）",
}

#: 已知「FMTU 標示與實際寫入值不一致」或單位依版本而定的欄位。key＝(message, field)。
FIELD_UNIT_NOTES: dict[tuple[str, str], dict[str, str]] = {
    ("RATE", "ADes"): {
        "874611aa": "實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝−accel_target_ned_mss.z），"
                    "但 LogStructure.h:202 的 FMTU mult 是 'B'（×0.01）⇒ 依 FMTU 換算會錯 100 倍；本工具不套 FMTU mult。",
        "3fc7011a": "實際寫入 cm/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝accel_target.z，AC_PosControl.h:324 get_accel_target_cmss），"
                    "LogStructure.h:202 的 FMTU mult 'B'（×0.01）換算後是 m/s²——與 874611a 不同（874611a 寫的是 m/s²）；本工具不套 FMTU mult。",
    },
    ("RATE", "A"): {
        "874611aa": "實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)），FMTU mult 同樣是 'B'。",
        "3fc7011a": "實際寫入 cm/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)×100），FMTU mult 'B' 換算後是 m/s²（與 874611a 不同）。",
    },
    ("RATE", "ROut"): {
        "874611aa": "＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41），馬達混控前的正規化 roll 輸入，無單位。",
        "3fc7011a": "＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41，與 874611a 相同），馬達混控前的正規化 roll 輸入，無單位。",
    },
    ("PIQR", "Tar"): {
        "874611aa": "rate PID 的輸入是 rad/s（AC_AttitudeControl_Multi.cpp:473 update_all(ang_vel_body.x, gyro_rads.x, …)）；FMTU 沒標單位。",
        "3fc7011a": "rate PID 的輸入是 rad/s（AC_AttitudeControl_Multi.cpp:458 update_all(ang_vel_body.x, gyro.x, …)，與 874611a 相同）；FMTU 沒標單位。",
    },
}


@dataclass(frozen=True)
class FirmwareId:
    vehicle: str | None
    version: str | None  # 例 "4.8.0-dev"
    git_hash: str | None  # 8 碼
    board: str | None
    source: str  # "VER" / "MSG" / "未知"
    raw: dict[str, Any]

    @property
    def verified(self) -> bool:
        return bool(self.git_hash) and self.git_hash in KNOWN_FIRMWARE

    def label(self) -> str:
        if not self.version and not self.git_hash:
            return "未知（Log 沒有 VER／版本訊息）"
        return f"{self.vehicle or '?'} V{self.version or '?'} ({self.git_hash or '?'})"


def identify(log: DataFlashLog) -> FirmwareId:
    """先看 VER message（FWS 字串＋GH），沒有再看開機 MSG 文字。

    機型／版本字串只在 ``core.vehicle.detect`` 解析一次（``log.profile``：VER.FWS → 前 80 筆 MSG；一份 log 一個解析器），這裡只補 VER 的原始列
    與 GH（git hash 的整數，優先於字串裡的 hash）。
    """
    raw: dict[str, Any] = {}
    git_gh = None
    has_ver = log.has("VER")
    if has_ver:
        d = log.read("VER")
        row = {k: (v[0].item() if hasattr(v[0], "item") else v[0]) for k, v in d.items() if len(v)}
        raw["VER"] = row
        gh = row.get("GH")
        git_gh = f"{int(gh):08x}" if isinstance(gh, int) and gh else None
    prof = log.profile
    named = prof.fw_source in ("VER", "MSG")             # 'VER.BU'（只有 build type）不是韌體字串
    veh, ver, git = (prof.fw_vehicle, prof.fw_version, prof.fw_hash) if named else (None, None, None)
    if has_ver and (prof.fw_source == "VER" or git_gh):
        if prof.fw_source == "VER":
            return FirmwareId(veh, ver, git_gh or git, None, "VER", raw)
        return FirmwareId(None, None, git_gh, None, "VER", raw)
    if prof.fw_source == "MSG":
        raw["MSG"] = next((t for _t, t in log.text_messages()[:80] if f"{veh} V{ver}" in t), "")
        return FirmwareId(veh, ver, git, None, "MSG", raw)
    return FirmwareId(None, None, None, None, "未知", raw)


def mode_names_source(prof: VehicleProfile | None = None, fw: FirmwareId | None = None) -> str:
    """模式名稱表的出處（寫進 segments 的 ``names_source``）：多旋翼用 Copter 表，其餘用 Plane 表（``fw`` 的模式表查證過就用那一版的出處）。"""
    if prof is not None and prof.kind in (KIND_COPTER, KIND_HELI):
        return COPTER_MODES_SOURCE
    table = PLANE_MODE_TABLES.get(fw.git_hash or "") if fw is not None else None
    return table[1] if table is not None else PLANE_MODES_SOURCE


def mode_name(num: int, fw: FirmwareId | None, prof: VehicleProfile | None = None) -> str:
    """模式編號 → 名稱。

    多旋翼（以及同一份 ArduCopter 韌體的直升機）用 ``prof`` 自帶的 Copter 表（出處見 ``mode_names_source``，4.6.x 未驗證）：Copter 的 0／2／5／9
    是 STABILIZE／ALT_HOLD／LOITER／LAND，絕不套用 Plane 的表（會變成 MANUAL?／FBWA?）。其他機型維持現行：Plane 表；韌體的模式表沒有對照過原始碼
    （不在 ``PLANE_MODE_TABLES``）時，用 874611a 的表並加註「未驗證」（Plane 的編號多年穩定，但仍以原始碼為準）。
    """
    if prof is not None and prof.kind in (KIND_COPTER, KIND_HELI):
        return prof.mode_name(num)
    name = PLANE_MODES_874611A.get(int(num), f"MODE{int(num)}")
    if fw is not None and fw.vehicle not in (None, "ArduPlane"):
        return f"{name}?（非 ArduPlane，編號對照不適用）"
    table = PLANE_MODE_TABLES.get(fw.git_hash or "") if fw is not None else None
    if table is None:
        return f"{name}（編號依 874611a，未驗證）"
    return table[0].get(int(num), f"MODE{int(num)}")


def field_note(fw: FirmwareId | None, message: str, field_name: str) -> str | None:
    notes = FIELD_UNIT_NOTES.get((message, field_name))
    if not notes:
        return None
    if fw is not None and fw.git_hash in notes:
        return notes[fw.git_hash]
    return "此欄位的單位依韌體版本而定（874611a 的說明：" + next(iter(notes.values())) + "）；本 Log 的版本未查證，單位未驗證。"


# ---- 參數名清單 ----
_DATA = Path(__file__).resolve().parent / "data"
#: 名單 key（``--firmware`` 的值）→ 檔案。key 是**一份名單**的名字，不是機型：同一份名單只適用它的機型家族（``PARAM_LIST_FAMILY``）。
#: ``874611a``：ArduPlane（含 QuadPlane）874611a 的 SITL 全表（取自原始碼建置的 SITL）；``copter-4.6.1``（別名 ``57591cb``＝log 裡的 git hash）：ArduCopter 4.6.1，
#: **取自 log 124 的 PARM，非原始碼**；``plane-4.6.3``（別名 ``3fc7011``）：ArduPlane 4.6.3，**取自 Hero 實機 log 的 PARM，非原始碼**（被 ENABLE 關掉的參數群不在表內）。
PARAM_NAME_LISTS: dict[str, Path] = {
    "874611a": _DATA / "param_names_A8_874611a.txt",
    "copter-4.6.1": _DATA / "param_names_copter_4.6.1.txt",
    "57591cb": _DATA / "param_names_copter_4.6.1.txt",
    "plane-4.6.3": _DATA / "param_names_plane_4.6.3.txt",
    "3fc7011": _DATA / "param_names_plane_4.6.3.txt",
}
FAMILY_PLANE = "plane"            # ArduPlane（QuadPlane、固定翼共用同一份參數表）
FAMILY_COPTER = "copter"          # ArduCopter 多旋翼
#: 名單 key → 機型家族。.param 的機型（``core.vehicle.detect``）家族不同 → ``paramfile.check_version`` 回 ``checked=False``（逐名比對沒有意義）
PARAM_LIST_FAMILY: dict[str, str] = {"874611a": FAMILY_PLANE, "copter-4.6.1": FAMILY_COPTER, "57591cb": FAMILY_COPTER,
                                     "plane-4.6.3": FAMILY_PLANE, "3fc7011": FAMILY_PLANE}
#: 名單的出處說明（顯示在報告裡；``verified_source``＝是不是由原始碼建置而來）
PARAM_LIST_SOURCE: dict[str, dict[str, Any]] = {
    "874611a": {"label": "ArduPlane V4.8.0-dev (874611aa) A8 SITL 全表", "verified_source": True},
    "copter-4.6.1": {"label": "ArduCopter V4.6.1 (57591cb8) 全表，取自 log 00000124.BIN 的 PARM（非原始碼）", "verified_source": False},
    "57591cb": {"label": "ArduCopter V4.6.1 (57591cb8) 全表，取自 log 00000124.BIN 的 PARM（非原始碼）", "verified_source": False},
    "plane-4.6.3": {"label": "ArduPlane V4.6.3 (3fc7011a)，取自 Hero 2026-10-26 log 的 PARM（非原始碼；被 ENABLE 關掉的參數群不在表內）", "verified_source": False},
    "3fc7011": {"label": "ArduPlane V4.6.3 (3fc7011a)，取自 Hero 2026-10-26 log 的 PARM（非原始碼；被 ENABLE 關掉的參數群不在表內）", "verified_source": False},
}
#: 改名表（``data/param_renames.json``：ArduPlane 4.6.3 → 874611a）只在對照這份名單時套用；以 4.6.3 為目標時舊名本來就是對的名字
RENAMES_TARGET_LIST = "874611a"


def param_list_key(firmware: str) -> str | None:
    """``--firmware`` 的值 → 名單 key：精確比對優先，其次取前 7 碼（git hash 的慣用長度，例 ``874611aa`` → ``874611a``）；沒有這份名單回 None。"""
    k = firmware.lower().strip()
    if k in PARAM_NAME_LISTS:
        return k
    return k[:7] if k[:7] in PARAM_NAME_LISTS else None


def param_list_family(firmware: str) -> str | None:
    """名單所屬的機型家族（``FAMILY_PLANE`` / ``FAMILY_COPTER``）；沒有這份名單回 None。"""
    k = param_list_key(firmware)
    return None if k is None else PARAM_LIST_FAMILY[k]


def load_param_names(firmware: str) -> frozenset[str]:
    key = param_list_key(firmware)
    path = PARAM_NAME_LISTS.get(key) if key else None
    if path is None:
        raise KeyError(f"沒有 {firmware} 的參數名清單（目前只有：{', '.join(PARAM_NAME_LISTS)}）")
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            names.add(s)
    return frozenset(names)
