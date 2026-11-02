"""機型模型:``VehicleProfile`` 與純函式 ``detect(facts)``——多旋翼(ArduCopter)與 QuadPlane(ArduPlane + Q_ENABLE)的所有「機型相關的事實」
(參數前綴、PID/油門訊息名、模式表、LOG_BITMASK 位元、馬達幾何、單位陷阱)只在這裡定義一次,不再散落在各分析模組裡。

**只用標準庫**,不匯入專案內的任何模組、也不碰讀取 .bin 的函式庫:``facts_from_index`` / ``facts_from_reader`` 以 duck typing 吃兩種讀取介面
(``core.dflog.LogIndex``、``pid_advisor.dflog.DataFlashLog``)的物件,把偵測需要的事實收進一個不可變的 ``LogFacts``,``detect`` 只看 ``LogFacts``
(所以不需要任何 log 就能單元測試)。分層測試(``tests/test_pid_integration.py::test_pid_layering``)用 AST 強制這一點。

偵測規則(實測:10/10 真實 log、14 組竄改 facts 全部正確;以 LogIndex 或 DataFlashLog 的 facts 結果相同):

1. 基底機型:``VER.FWS`` 的版本字串 → 否則前 80 筆 ``MSG`` → 否則 ``VER.BU``(2 copter、3 plane、13 heli)→ 否則讀取器自己的 ``vehicle``
   (模擬資料 ``LogIndex.from_tables`` 沒有 VER/MSG,靠這個)。
2. ArduPlane:``Q_ENABLE>=1`` → quadplane/high;``Q_ENABLE==0`` → plane/high(不支援);沒有 ``Q_ENABLE`` 但有 ``Q_A_RAT_RLL_P`` 或 ``PIQR`` 或
   ``QTUN`` → quadplane/medium(合成 log 需要這條);其餘 plane/medium。
3. ArduCopter:``FRAME_CLASS`` 是 6/11/13 或 ``VER.BU==13`` → heli(不支援);其餘 copter/high;Copter 上卻出現 ``Q_`` 參數或 PIQR/QTUN → 降為 low 並附警告。
4. 沒有任何韌體字串:``Q_A_RAT_RLL_P`` 或 ``PIQR`` → quadplane/low;``ATC_RAT_RLL_P`` 或(``PIDA`` 且 ``CTUN``)→ copter/low;有 ``ATT`` → copter/low
   (與 ``core.tuning._vehicle`` 的後備一致);否則 unknown。
5. **絕不**只因 ``PIDR`` 就判 copter:QuadPlane 的 log 也有 ``PIDR/PIDP/PIDY``(Hero 5285 列),那是**固定翼**控制器;多旋翼的 VTOL 控制器是 ``PIQR/PIQP/PIQY``。
6. 覆寫:``detect(facts, override=...)``(CLI 的 ``--vehicle``、分頁 chip 的「改判」選單);信心 high,證據裡留下偵測結果。
7. 已查證韌體清單(``pid_advisor.firmware.KNOWN_FIRMWARE``)只是標籤,不是閘門:實測所有真實 log 都「未查證」,拿它當閘門整個分析都會消失。

本檔有「未驗證」的地方都明講:ArduCopter 4.6.x / ArduPlane 4.6.x 的原始碼本機沒有(只有 874611a,上游基底 85d417ee),下列模式表與位元表出自
874611a;欄位語意與參數更名在 4.6.x 的 log 上「與 log 一致,原始碼層面未驗證」。
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "KIND_COPTER", "KIND_QUADPLANE", "KIND_PLANE", "KIND_HELI", "KIND_UNKNOWN", "KINDS", "KIND_LABELS", "SUPPORTED_KINDS",
    "CONF_HIGH", "CONF_MEDIUM", "CONF_LOW", "HELI_FRAME_CLASSES", "BU_HELI",
    "ROLE_MANUAL_ANGLE", "ROLE_ALT_HOLD", "ROLE_MANUAL_RATE", "ROLE_POS_HOLD", "ROLE_AUTO", "ROLE_EXCLUDED", "ROLE_FIXED_WING", "ROLES",
    "COPTER_MODES", "COPTER_MODES_SOURCE", "PLANE_MODES", "PLANE_MODES_SOURCE", "COPTER_ROLES", "PLANE_ROLES",
    "COPTER_LOG_BITS", "PLANE_LOG_BITS", "COPTER_LOG_BITS_SOURCE", "PLANE_LOG_BITS_SOURCE",
    "MotorGeom", "FrameGeom", "FRAMES", "FRAMES_SOURCE", "frame_geometry", "canon_mode_name",
    "LogFacts", "VehicleProfile", "detect", "facts_from_index", "facts_from_reader", "facts_from_params",
]

KIND_COPTER, KIND_QUADPLANE, KIND_PLANE, KIND_HELI, KIND_UNKNOWN = "copter", "quadplane", "plane", "heli", "unknown"
KINDS = (KIND_COPTER, KIND_QUADPLANE, KIND_PLANE, KIND_HELI, KIND_UNKNOWN)
KIND_LABELS = {KIND_COPTER: "多旋翼", KIND_QUADPLANE: "QuadPlane", KIND_PLANE: "固定翼", KIND_HELI: "直升機", KIND_UNKNOWN: "未知"}
#: 這個工具能分析的機型(多旋翼 + QuadPlane 的 VTOL 部分)
SUPPORTED_KINDS = (KIND_COPTER, KIND_QUADPLANE)
CONF_HIGH, CONF_MEDIUM, CONF_LOW = "high", "medium", "low"

#: 傳統直升機的 FRAME_CLASS(Heli、Heli_Dual、HeliQuad;與 core.tuning._HELI_CLASSES 相同)
HELI_FRAME_CLASSES = (6, 11, 13)
#: VER.BU 的機型編號(AP_Logger 的 build type);13 = Heli 韌體。13 對 ArduPilot 常數的對應「未驗證」(只有第三方解析函式庫的表可佐證)
VER_BU_VEHICLES = {1: "ArduRover", 2: "ArduCopter", 3: "ArduPlane", 4: "AntennaTracker", 7: "ArduSub", 12: "Blimp", 13: "ArduCopter"}
BU_HELI = 13
#: 共用讀取器自己給的 vehicle 字串 → 韌體名稱
READER_VEHICLES = {"copter": "ArduCopter", "heli": "ArduCopter", "plane": "ArduPlane", "rover": "ArduRover", "sub": "ArduSub",
                   "tracker": "AntennaTracker", "blimp": "Blimp"}
#: 韌體版本字串;**必須**與 ``pid_advisor.firmware._VER_RE`` 相同(firmware.identify 的機型/版本字串委派給這裡)
_VER_RE = re.compile(r"(ArduPlane|ArduCopter|ArduRover|ArduSub|AntennaTracker|Blimp)\s+V(\d+\.\d+\.\d+[-\w]*)\s*\(([0-9a-fA-F]{6,8})\)")
_FRAME_MSG_RE = re.compile(r"^(?:QuadPlane )?Frame:\s*([A-Za-z0-9_]+)(?:/([A-Za-z0-9_\-]+))?")
#: facts 收的 MSG 筆數上限(開機訊息:版本、機架都在前 80 筆內;實測 Hero 第 10 筆、Copter 第 11 筆)
FACTS_MSG_LIMIT = 80
#: 描述格式用的訊息(不算「有資料的訊息」;與 LogIndex.messages() 的隱藏規則相同)
_META_MESSAGES = frozenset({"FMT", "FMTU", "UNIT", "MULT"})

# ================================================================ 模式表(自帶、附原始碼出處)
# 同樣的名稱在兩種機型有不同的編號(STABILIZE 在 Copter 是 0、在 Plane 是 2;LOITER 在 Copter 是 5、在 Plane 是定翼模式 12),
# 所以「名稱 → 編號」與「編號 → 名稱」都必須依機型的表,絕不跨機型查。

COPTER_MODES_SOURCE = "874611a ArduCopter/mode.h:77-103(enum class Number);4.6.x 實際原始碼本機沒有,未驗證"
COPTER_MODES: dict[int, str] = {
    0: "STABILIZE", 1: "ACRO", 2: "ALT_HOLD", 3: "AUTO", 4: "GUIDED", 5: "LOITER", 6: "RTL", 7: "CIRCLE", 9: "LAND",
    11: "DRIFT", 13: "SPORT", 14: "FLIP", 15: "AUTOTUNE", 16: "POSHOLD", 17: "BRAKE", 18: "THROW", 19: "AVOID_ADSB",
    20: "GUIDED_NOGPS", 21: "SMART_RTL", 22: "FLOWHOLD", 23: "FOLLOW", 24: "ZIGZAG", 25: "SYSTEMID", 26: "AUTOROTATE",
    27: "AUTO_RTL", 28: "TURTLE",
}

PLANE_MODES_SOURCE = "874611a ArduPlane/mode.h:38-73(enum Number);QAUTOTUNE 只在 QAUTOTUNE_ENABLED、AUTOLAND 只在 MODE_AUTOLAND_ENABLED 時存在"
#: 文字與 ``pid_advisor.firmware.PLANE_MODES_874611A`` 完全相同(Hero 的 segments 黃金釘住;測試斷言兩者相等)
PLANE_MODES: dict[int, str] = {
    0: "MANUAL", 1: "CIRCLE", 2: "STABILIZE", 3: "TRAINING", 4: "ACRO", 5: "FBWA", 6: "FBWB", 7: "CRUISE",
    8: "AUTOTUNE", 10: "AUTO", 11: "RTL", 12: "LOITER", 13: "TAKEOFF", 14: "AVOID_ADSB", 15: "GUIDED",
    16: "INITIALISING", 17: "QSTABILIZE", 18: "QHOVER", 19: "QLOITER", 20: "QLAND", 21: "QRTL", 22: "QAUTOTUNE",
    23: "QACRO", 24: "THERMAL", 25: "LOITER_ALT_QLAND", 26: "AUTOLAND",
}

#: 模式角色(``mode_role``):這個模式下姿態目標是誰給的,決定哪些指標適用
ROLE_MANUAL_ANGLE = "manual_angle"      # 搖桿直接給角度目標(STABILIZE / QSTABILIZE)
ROLE_ALT_HOLD = "alt_hold"              # 搖桿給角度、油門自動(ALT_HOLD / QHOVER)
ROLE_MANUAL_RATE = "manual_rate"        # 搖桿給角速度(ACRO / SPORT / QACRO)
ROLE_POS_HOLD = "pos_hold"              # 姿態目標來自位置迴路(LOITER / POSHOLD / BRAKE / QLOITER…):角度環 |H| / 階躍指標不適用
ROLE_AUTO = "auto_like"                 # 任務 / 導引 / 降落等自動模式(Plane 的 AUTO / GUIDED / RTL 只在 RATE 連續的 VTOL 段內才算姿態窗)
ROLE_EXCLUDED = "excluded"              # 增益在變或刻意的特技動作(AUTOTUNE / FLIP / THROW / SYSTEMID / AUTOROTATE / TURTLE、QAUTOTUNE)
ROLE_FIXED_WING = "fixed_wing_only"     # 定翼專用模式:永遠不是姿態窗
ROLES = (ROLE_MANUAL_ANGLE, ROLE_ALT_HOLD, ROLE_MANUAL_RATE, ROLE_POS_HOLD, ROLE_AUTO, ROLE_EXCLUDED, ROLE_FIXED_WING)

#: Copter 角色。計畫列出的對應(0 / 1·13 / 2 / 5·16·17 / AUTO·GUIDED·RTL·LAND·SMART_RTL / 14·15·18·25·26·28)以外的模式是依 mode.h 註解的**判斷**,未驗證:
#: DRIFT·FLOWHOLD 當 pos_hold、CIRCLE·GUIDED_NOGPS·AVOID_ADSB·FOLLOW·ZIGZAG·AUTO_RTL 當 auto_like。
COPTER_ROLES: dict[int, str] = {
    0: ROLE_MANUAL_ANGLE, 1: ROLE_MANUAL_RATE, 2: ROLE_ALT_HOLD, 3: ROLE_AUTO, 4: ROLE_AUTO, 5: ROLE_POS_HOLD, 6: ROLE_AUTO, 7: ROLE_AUTO,
    9: ROLE_AUTO, 11: ROLE_POS_HOLD, 13: ROLE_MANUAL_RATE, 14: ROLE_EXCLUDED, 15: ROLE_EXCLUDED, 16: ROLE_POS_HOLD, 17: ROLE_POS_HOLD,
    18: ROLE_EXCLUDED, 19: ROLE_AUTO, 20: ROLE_AUTO, 21: ROLE_AUTO, 22: ROLE_POS_HOLD, 23: ROLE_AUTO, 24: ROLE_AUTO, 25: ROLE_EXCLUDED,
    26: ROLE_EXCLUDED, 27: ROLE_AUTO, 28: ROLE_EXCLUDED,
}
#: Plane / QuadPlane 角色(同上:計畫列出的 + 判斷)。AVOID_ADSB·INITIALISING·THERMAL·AUTOLAND 當定翼專用;TAKEOFF 當 auto_like(可能是 VTOL 起飛)。
PLANE_ROLES: dict[int, str] = {
    0: ROLE_FIXED_WING, 1: ROLE_FIXED_WING, 2: ROLE_FIXED_WING, 3: ROLE_FIXED_WING, 4: ROLE_FIXED_WING, 5: ROLE_FIXED_WING,
    6: ROLE_FIXED_WING, 7: ROLE_FIXED_WING, 8: ROLE_FIXED_WING, 10: ROLE_AUTO, 11: ROLE_AUTO, 12: ROLE_FIXED_WING, 13: ROLE_AUTO,
    14: ROLE_FIXED_WING, 15: ROLE_AUTO, 16: ROLE_FIXED_WING, 17: ROLE_MANUAL_ANGLE, 18: ROLE_ALT_HOLD, 19: ROLE_POS_HOLD, 20: ROLE_AUTO,
    21: ROLE_AUTO, 22: ROLE_EXCLUDED, 23: ROLE_MANUAL_RATE, 24: ROLE_FIXED_WING, 25: ROLE_AUTO, 26: ROLE_FIXED_WING,
}

#: QuadPlane 跑多旋翼姿態控制器的模式(= ``pid_advisor.firmware.Q_MODES``;測試斷言相等)
_QP_ATTITUDE_MODES = frozenset({17, 18, 19, 20, 21, 22, 23, 25})
#: 多旋翼 / QuadPlane「搖桿直接設姿態」的模式(角度環階躍與 |H| 指標適用):STABILIZE ACRO ALT_HOLD SPORT | QSTABILIZE QHOVER QACRO
_COPTER_PILOT = frozenset({0, 1, 2, 13})
_QP_PILOT = frozenset({17, 18, 23})

#: 模式名稱的別名 → 規範寫法。第三方解析函式庫的 Plane 表把 25 寫成 LOITERALTQLAND(原始碼是 LOITER_ALT_QLAND),兩種寫法正規化成同一個
_MODE_ALIASES = {"LOITERALTQLAND": "LOITER_ALT_QLAND", "FLY_BY_WIRE_A": "FBWA", "FLY_BY_WIRE_B": "FBWB"}


def canon_mode_name(name: str) -> str:
    """模式名稱 → 規範寫法(大寫、空白與連字號當底線、別名合併):``LOITERALTQLAND`` / ``loiter alt qland`` → ``LOITER_ALT_QLAND``。"""
    s = re.sub(r"[\s\-]+", "_", str(name).strip()).upper()
    return _MODE_ALIASES.get(s, s)


# ================================================================ LOG_BITMASK(按機型;同一個位元在兩種機型意義不同)

COPTER_LOG_BITS_SOURCE = "874611a ArduCopter/defines.h:94-115(MASK_LOG_*)"
#: 名稱 → 遮罩。注意 bit 20 在 Copter 是 VIDEO_STABILISATION(log 124 的 LOG_BITMASK=3588095 設了它,但 ATT 仍是 10 Hz),在 Plane 才是 ATTITUDE_FULLRATE
COPTER_LOG_BITS: dict[str, int] = {"att_fast": 1 << 0, "att_med": 1 << 1, "pid": 1 << 12, "motbatt": 1 << 17, "imu_fast": 1 << 18,
                                   "imu_raw": 1 << 19, "video_stab": 1 << 20}
PLANE_LOG_BITS_SOURCE = "874611a ArduPlane/defines.h:102-121(MASK_LOG_*)"
#: Plane:bit 0 的 ATT 是 25 Hz;沒有 PID 位元(bit 12 是 CAMERA);RATE / ANG 在 VTOL 姿態控制跑時與位元遮罩無關,以主迴圈頻率寫入
PLANE_LOG_BITS: dict[str, int] = {"att_fast": 1 << 0, "att_med": 1 << 1, "camera": 1 << 12, "rc": 1 << 13, "att_fullrate": 1 << 20,
                                  "video_stab": 1 << 21, "notch_fullrate": 1 << 22}

# ================================================================ 框架名稱(FRAME_CLASS / FRAME_TYPE 參數文件的值)

#: ArduCopter Parameters.cpp:683 的 FRAME_CLASS 值
_FRAME_CLASS_COPTER = {1: "quad", 2: "hexa", 3: "octa", 4: "octaquad", 5: "y6", 6: "heli", 7: "tri", 8: "single", 9: "coax", 10: "bicopter",
                       11: "heli dual", 12: "dodecahexa", 13: "heliquad", 14: "deca", 15: "scripting", 16: "6dof", 17: "dynamic"}
#: ArduPlane quadplane.cpp:150 的 Q_FRAME_CLASS 值(10 是 Single/Dual,不是 BiCopter;沒有 Heli)
_FRAME_CLASS_QUADPLANE = {1: "quad", 2: "hexa", 3: "octa", 4: "octaquad", 5: "y6", 7: "tri", 10: "single/dual", 12: "dodecahexa", 14: "deca",
                          15: "scripting", 17: "dynamic"}
_FRAME_TYPE_NAMES = {0: "+", 1: "X", 2: "V", 3: "H", 4: "V-tail", 5: "A-tail", 10: "Y6B", 11: "Y6F", 12: "BF-X", 13: "DJI-X", 14: "CW-X",
                     15: "I", 18: "BF-X rev", 19: "Y4"}

# ================================================================ 馬達幾何

FRAMES_SOURCE = "874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:581-603(quad +/X)、780-805(hexa +/X);馬達編號 = MotorDef 陣列索引 + 1"


@dataclass(frozen=True)
class MotorGeom:
    """一顆馬達:``angle_deg`` 從機頭**順時針**量(前 0°、右 +90°、後 180°、左 −90°);``direction`` 螺旋槳轉向 ``CCW`` / ``CW``。"""
    number: int
    angle_deg: float
    direction: str

    @property
    def yaw_sign(self) -> int:
        """+1 = CCW、−1 = CW(AP_MOTORS_MATRIX_YAW_FACTOR_CCW = +1:CCW 馬達推力大時機體往 CW 偏航)。"""
        return 1 if self.direction == "CCW" else -1

    @property
    def front_arm(self) -> float:
        """前後力臂 = cos(angle):> 0 前、< 0 後;±90° 的馬達是 0(hexa X 的 M1 / M2:沒有俯仰力臂)。"""
        v = math.cos(math.radians(self.angle_deg))
        return 0.0 if abs(v) < 1e-12 else v

    @property
    def right_arm(self) -> float:
        """左右力臂 = sin(angle):> 0 右、< 0 左;0° / 180° 的馬達是 0。"""
        v = math.sin(math.radians(self.angle_deg))
        return 0.0 if abs(v) < 1e-12 else v


@dataclass(frozen=True)
class FrameGeom:
    """一種已查證的框架:(frame_class, frame_type) → 馬達 1..n 的幾何。其他框架(Octa / Deca / Y6 / Tri / H / V / BF / DJI / CW-X、傾轉、尾座)**不聲稱**。"""
    frame_class: int
    frame_type: int
    name: str
    motors: tuple[MotorGeom, ...]
    source: str = FRAMES_SOURCE

    @property
    def n_motors(self) -> int:
        return len(self.motors)

    def motor(self, number: int) -> MotorGeom:
        for m in self.motors:
            if m.number == int(number):
                return m
        raise KeyError(f"{self.name} 沒有馬達 {number}")

    def as_dict(self) -> dict[int, tuple[float, str]]:
        """{馬達編號: (角度, 轉向)}——與 ``pid_advisor.balance.QUAD_X`` 同一種表示法。"""
        return {m.number: (m.angle_deg, m.direction) for m in self.motors}


def _geom(cls: int, typ: int, name: str, spec: list[tuple[float, str]]) -> FrameGeom:
    return FrameGeom(cls, typ, name, tuple(MotorGeom(i + 1, float(a), d) for i, (a, d) in enumerate(spec)))


#: (frame_class, frame_type) → 幾何。資料驗證:``corr(RATE.xOut, 以幾何加權的 RCOU 差動(扣除集體量))``,log 124 flight 1(hexa X):
#: pitch +0.885、roll −0.909、yaw +0.993;Hero(quad X):+0.919、−0.74、+0.996(``tests/test_pid_vehicle.py`` 的守門測試)。
FRAMES: dict[tuple[int, int], FrameGeom] = {
    (1, 0): _geom(1, 0, "quad +", [(90, "CCW"), (-90, "CCW"), (0, "CW"), (180, "CW")]),
    (1, 1): _geom(1, 1, "quad X", [(45, "CCW"), (-135, "CCW"), (-45, "CW"), (135, "CW")]),
    (2, 0): _geom(2, 0, "hexa +", [(0, "CW"), (180, "CCW"), (-120, "CW"), (60, "CCW"), (-60, "CCW"), (120, "CW")]),
    (2, 1): _geom(2, 1, "hexa X", [(90, "CW"), (-90, "CCW"), (-30, "CW"), (150, "CCW"), (30, "CCW"), (-150, "CW")]),
}


def frame_geometry(frame_class: int | None, frame_type: int | None) -> FrameGeom | None:
    """已查證的框架幾何;沒有(或 class / type 未知)回 None——呼叫端要寫「幾何未查證」,不能猜。"""
    if frame_class is None or frame_type is None:
        return None
    return FRAMES.get((int(frame_class), int(frame_type)))


# ================================================================ facts

@dataclass(frozen=True)
class LogFacts:
    """``detect`` 唯一看的東西:由 ``facts_from_*`` 從 log(或 .param)抽出,所以偵測是純函式。"""
    reader_vehicle: str | None = None                 # 共用讀取器自己判的 vehicle('copter' / 'plane' / …);'unknown' 與沒有都是 None
    ver_fws: str | None = None                        # VER.FWS(例 'ArduPlane V4.6.3 (3fc7011a)')
    ver_bu: int | None = None                         # VER.BU(build type)
    texts: tuple[str, ...] = ()                       # 前 FACTS_MSG_LIMIT 筆 MSG 文字(檔案順序)
    params: Mapping[str, float] = field(default_factory=dict)         # 參數最後的值
    fields: Mapping[str, frozenset[str]] = field(default_factory=dict)   # 有 ≥1 列資料的訊息 → 欄位名集合(不含 TimeUS;不含 FMT/FMTU/UNIT/MULT)
    modes: tuple[int, ...] = ()                       # MODE 訊息的模式編號(檔案順序)


def _num(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _firmware(facts: LogFacts) -> tuple[str | None, str | None, str | None, str]:
    """(韌體名稱, 版本, git hash 小寫, 來源)。VER.FWS → 前 80 筆 MSG → VER.BU。"""
    for src, txt in (("VER", facts.ver_fws), *(("MSG", t) for t in facts.texts)):
        if txt:
            m = _VER_RE.search(txt)
            if m:
                return m.group(1), m.group(2), m.group(3).lower(), src
    if facts.ver_bu in VER_BU_VEHICLES:
        return VER_BU_VEHICLES[facts.ver_bu], None, None, "VER.BU"
    return None, None, None, "none"


# ================================================================ 機型表(依 kind)

@dataclass(frozen=True)
class _Tables:
    modes: Mapping[int, str]
    roles: Mapping[int, str]
    attitude_modes: frozenset[int] | None
    exclude_modes: frozenset[int]
    pilot_modes: frozenset[int]
    att: str
    mot: str
    pos: str
    frame: str
    pid_msgs: Mapping[str, str]
    thr_msg: str
    log_bits: Mapping[str, int]
    att_sources: tuple[str, ...]


_COPTER_EXCLUDE = frozenset(n for n, r in COPTER_ROLES.items() if r == ROLE_EXCLUDED)        # 14 15 18 25 26 28
_PLANE_EXCLUDE = frozenset(n for n, r in PLANE_ROLES.items() if r == ROLE_EXCLUDED)          # 22
_PID_COPTER = {"roll": "PIDR", "pitch": "PIDP", "yaw": "PIDY", "alt": "PIDA"}
_PID_QUADPLANE = {"roll": "PIQR", "pitch": "PIQP", "yaw": "PIQY", "alt": "PIQA"}

_TABLES: dict[str, _Tables] = {
    KIND_COPTER: _Tables(COPTER_MODES, COPTER_ROLES, None, _COPTER_EXCLUDE, _COPTER_PILOT, "ATC_", "MOT_", "PSC_", "", _PID_COPTER, "CTUN",
                         COPTER_LOG_BITS, ("ATT",)),
    KIND_QUADPLANE: _Tables(PLANE_MODES, PLANE_ROLES, _QP_ATTITUDE_MODES, _PLANE_EXCLUDE, _QP_PILOT, "Q_A_", "Q_M_", "Q_P_", "Q_", _PID_QUADPLANE, "QTUN",
                            PLANE_LOG_BITS, ("ATT",)),
}
# 直升機:用 Copter 的名稱(只為了顯示與錯誤訊息;不支援,沒有任何分析會用到);固定翼 / 未知:沒有多旋翼姿態控制器,所有前綴與訊息都是空的
_TABLES[KIND_HELI] = _Tables(COPTER_MODES, COPTER_ROLES, None, _COPTER_EXCLUDE, frozenset(), "ATC_", "MOT_", "PSC_", "", _PID_COPTER, "CTUN",
                             COPTER_LOG_BITS, ())
_TABLES[KIND_PLANE] = _Tables(PLANE_MODES, {n: ROLE_FIXED_WING for n in PLANE_MODES}, frozenset(), frozenset(), frozenset(), "", "", "", "", {}, "CTUN",
                              PLANE_LOG_BITS, ())
_TABLES[KIND_UNKNOWN] = _Tables({}, {}, frozenset(), frozenset(), frozenset(), "", "", "", "", {}, "", {}, ())

#: QuadPlane 參數前綴 → 多旋翼同名前綴(實測 ATC_↔Q_A_ 60/60、MOT_↔Q_M_ 23/23、PSC_↔Q_P_ 32/32、WPNAV_↔Q_WP_ 10/10、LOIT_↔Q_LOIT_ 6/6、FRAME_*↔Q_FRAME_*,
#: Hero 與 log 124 的參數名集合逐一對應);其他 Q_ 參數(Q_ENABLE、Q_ASSIST_*、Q_TRANS_*…)沒有多旋翼對應,原樣
_QP_PREFIX_MAP = (("Q_A_", "ATC_"), ("Q_M_", "MOT_"), ("Q_P_", "PSC_"), ("Q_WP_", "WPNAV_"), ("Q_LOIT_", "LOIT_"), ("Q_FRAME_", "FRAME_"))

_UNSUPPORTED_REASON = {
    KIND_PLANE: "固定翼：沒有多旋翼姿態控制器可調（這個工具只分析多旋翼與 QuadPlane 的 VTOL 部分）",
    KIND_HELI: "傳統直升機（H_ 參數、FF 為主）調參方式不同",
    KIND_UNKNOWN: "無法判定機型（沒有 VER／MSG 韌體字串，也沒有 ATC_／Q_A_ 證據）",
}


# ================================================================ VehicleProfile

@dataclass(frozen=True)
class VehicleProfile:
    kind: str                                     # copter | quadplane | plane | heli | unknown
    label: str                                    # zh-TW 顯示名
    supported: bool                               # copter 或 quadplane
    reason: str                                   # 不支援的原因(zh-TW);支援時為空
    confidence: str                               # high | medium | low
    evidence: tuple[str, ...]                     # 判斷依據(chip 的 tooltip)
    fw_vehicle: str | None                        # 'ArduPlane' / 'ArduCopter' …
    fw_version: str | None                        # '4.6.3'
    fw_hash: str | None                           # git hash(小寫,6~8 碼)
    # ---- 參數 / 訊息命名
    att: str                                      # 姿態控制器參數前綴 'ATC_' | 'Q_A_'
    mot: str                                      # 馬達函式庫 'MOT_' | 'Q_M_'
    pos: str                                      # 位置控制器 'PSC_' | 'Q_P_'
    frame: str                                    # 框架參數 '' | 'Q_'
    pid_msgs: dict[str, str] = field(compare=False, default_factory=dict)   # roll/pitch/yaw/alt → 'PIDR…' | 'PIQR…'(PIDx 在 QuadPlane 是固定翼控制器!)
    thr_msg: str = ""                             # 升力油門表 'CTUN' | 'QTUN'(欄位名相同,但 CRt 單位不同:CTUN cm/s、QTUN m/s——讀取時用 physical=True)
    # ---- 模式
    modes: dict[int, str] = field(compare=False, default_factory=dict)
    mode_roles: dict[int, str] = field(compare=False, default_factory=dict)
    attitude_modes: frozenset[int] | None = None  # None = 每個模式都跑多旋翼姿態控制器(Copter);QuadPlane = Q 模式
    exclude_modes: frozenset[int] = frozenset()   # 增益在變 / 特技:不納入
    pilot_modes: frozenset[int] = frozenset()     # 搖桿直接設姿態的模式
    att_sources: tuple[str, ...] = ()             # 姿態來源訊息(兩種機型都先用 ATT;改用 ANG 屬於行為變更,Stage 15)
    # ---- 記錄設定
    log_bits: dict[str, int] = field(compare=False, default_factory=dict)
    # ---- 框架
    frame_class: int | None = None
    frame_type: int | None = None
    frame_text: str = ""                          # 'hexa X'
    lift_layout: str = ""                         # QuadPlane:fixed_lift | tilt | tailsitter;其他 ''
    overridden: bool = False                      # True = 使用者手動改判(--vehicle / chip 選單)
    fw_source: str = ""                           # 韌體字串的來源:'VER'(VER.FWS)| 'MSG'(開機訊息)| 'VER.BU'(只有 build type,沒有字串)| 'none'

    # ---- 參數名稱
    def p(self, group: str, suffix: str) -> str:
        """類別 + 後綴 → 這個機型的真實參數名:``p('att', 'RAT_RLL_P')`` → ``'ATC_RAT_RLL_P'`` | ``'Q_A_RAT_RLL_P'``。group:att / mot / pos / frame。"""
        if group not in ("att", "mot", "pos", "frame"):
            raise ValueError(f"未知的參數群組 {group!r}（att / mot / pos / frame）")
        if not self.supported and self.kind != KIND_HELI:
            raise ValueError(f"{self.label}沒有多旋翼的 {group} 參數群組")
        return getattr(self, group) + suffix

    def canon(self, name: str) -> str:
        """真實參數名 → 多旋翼的規範名(``PARAM_RANGES`` 等表用):QuadPlane 的 ``Q_A_RAT_RLL_P`` → ``ATC_RAT_RLL_P``;沒有對應的原樣。"""
        if self.kind == KIND_QUADPLANE:
            for q, c in _QP_PREFIX_MAP:
                if name.startswith(q):
                    return c + name[len(q):]
        return name

    def real(self, canon_name: str) -> str:
        """``canon`` 的反向:多旋翼規範名 → 這個機型的真實參數名(QuadPlane:``ATC_RAT_RLL_P`` → ``Q_A_RAT_RLL_P``)。"""
        if self.kind == KIND_QUADPLANE:
            for q, c in _QP_PREFIX_MAP:
                if canon_name.startswith(c):
                    return q + canon_name[len(c):]
        return canon_name

    def resolve(self, params: Mapping[str, Any], *aliases: str) -> str | None:
        """多旋翼規範名的**別名清單**(參數在韌體版本間改過名,例 ``ATC_ACCEL_R_MAX`` 與 ``ATC_ACC_R_MAX``)→ log 自己的 PARM 裡**真的存在**的那個真實名稱
        (依清單順序,第一個存在的);都不存在回 None。以 log 為準,不憑版本猜。"""
        for a in aliases:
            real = self.real(a)
            if real in params:
                return real
        return None

    # ---- 模式
    def mode_name(self, num: int) -> str:
        """模式編號 → 名稱(這個機型的表);表裡沒有的編號回 ``MODE<n>``。不加『未驗證』註記(那是 ``pid_advisor.firmware.mode_name`` 的事)。"""
        return self.modes.get(int(num), f"MODE{int(num)}")

    def mode_number(self, name: str) -> int | None:
        """模式名稱 → 編號(**這個機型的表**;別名與大小寫正規化);不在表裡回 None。``--modes`` 依這個驗證:Copter 的 LOITER 是 5,Plane 的 LOITER 是定翼模式 12。"""
        c = canon_mode_name(name)
        for n, nm in self.modes.items():
            if canon_mode_name(nm) == c:
                return n
        return None

    def mode_role(self, num: int) -> str | None:
        """模式編號 → 角色(``ROLE_*``);表裡沒有的編號回 None。"""
        return self.mode_roles.get(int(num))

    def mode_role_by_name(self, name: str) -> str | None:
        n = self.mode_number(name)
        return None if n is None else self.mode_role(n)

    def is_attitude_mode(self, num: int) -> bool:
        """這個模式下多旋翼姿態控制器在跑、且不是特技 / 增益在變的模式。固定翼 / 未知:永遠 False。"""
        if not self.supported:
            return False
        n = int(num)
        return (self.attitude_modes is None or n in self.attitude_modes) and n not in self.exclude_modes

    # ---- LOG_BITMASK
    def log_flag(self, bitmask: float | int | None, name: str) -> bool | None:
        """``LOG_BITMASK`` 的某個位元(``log_bits`` 的名稱)是否設起來:設了 True、沒設 False;**這個機型沒有這個位元** → None(不是 False)。
        例:log 124(Copter)的 3588095 設了 bit 20,但那是 ``video_stab``,Copter 沒有 ``att_fullrate``,所以 ``log_flag(3588095, 'att_fullrate')`` 是 None。"""
        bit = self.log_bits.get(name)
        v = _num(bitmask)
        if bit is None or v is None:
            return None
        return bool(int(v) & bit)

    # ---- 框架
    @property
    def geometry(self) -> FrameGeom | None:
        """已查證的馬達幾何;傾轉 / 尾座、未知框架、不支援的機型 → None(不聲稱)。"""
        if not self.supported or self.lift_layout not in ("", "fixed_lift"):
            return None
        return frame_geometry(self.frame_class, self.frame_type)

    @property
    def is_vtol_family(self) -> bool:
        return self.kind in SUPPORTED_KINDS

    @property
    def chip_text(self) -> str:
        """分頁 header 的機型 chip:``多旋翼 hexa X · ArduCopter 4.6.1`` / ``QuadPlane quad X · ArduPlane 4.6.3``。"""
        left = " ".join(x for x in (self.label, self.frame_text) if x)
        right = " ".join(x for x in (self.fw_vehicle, self.fw_version) if x)
        return f"{left} · {right}" if right else left

    def to_dict(self) -> dict[str, Any]:
        """JSON 就緒的摘要(不含模式表 / 位元表):給輸出檔的 ``vehicle`` 鍵與 GUI tooltip 用。"""
        return {"kind": self.kind, "label": self.label, "supported": self.supported, "reason": self.reason, "confidence": self.confidence,
                "evidence": list(self.evidence), "firmware": {"vehicle": self.fw_vehicle, "version": self.fw_version, "hash": self.fw_hash},
                "overridden": self.overridden, "prefix": {"att": self.att, "mot": self.mot, "pos": self.pos, "frame": self.frame},
                "pid_msgs": dict(self.pid_msgs), "thr_msg": self.thr_msg, "frame_class": self.frame_class, "frame_type": self.frame_type,
                "frame_text": self.frame_text, "lift_layout": self.lift_layout}


# ================================================================ detect

def detect(facts: LogFacts, *, override: str | None = None) -> VehicleProfile:
    """``LogFacts`` → ``VehicleProfile``(規則見模組說明)。``override`` ∈ ``KINDS``:手動改判(信心 high,證據裡留下偵測結果)。"""
    if override is not None and override not in KINDS:
        raise ValueError(f"未知的機型覆寫 {override!r}（可用：{', '.join(KINDS)}）")
    P, M = facts.params, facts.fields
    ev: list[str] = []
    fwv, ver, git, src = _firmware(facts)
    if fwv:
        ev.append(f"{src}: {fwv}" + (f" V{ver}" if ver else ""))
    base = fwv
    if base is None and facts.reader_vehicle in READER_VEHICLES:
        base = READER_VEHICLES[facts.reader_vehicle]
        ev.append(f"reader.vehicle={facts.reader_vehicle}")
    q_en = _num(P.get("Q_ENABLE"))
    fc_plain = _num(P.get("FRAME_CLASS"))
    has_q_ctrl, has_atc, has_piq, has_qtun = "Q_A_RAT_RLL_P" in P, "ATC_RAT_RLL_P" in P, "PIQR" in M, "QTUN" in M
    kind, conf, reason = KIND_UNKNOWN, CONF_LOW, ""
    if base == "ArduPlane":
        if q_en is not None and q_en >= 1:
            kind, conf = KIND_QUADPLANE, CONF_HIGH
            ev.append(f"Q_ENABLE={q_en:g}")
        elif q_en is not None and q_en < 1:
            kind, conf = KIND_PLANE, CONF_HIGH
            ev.append("Q_ENABLE=0")
            reason = "固定翼（Q_ENABLE=0）：沒有多旋翼姿態控制器可調"
        elif has_q_ctrl or has_piq or has_qtun:
            kind, conf = KIND_QUADPLANE, CONF_MEDIUM
            ev.append("Q_ENABLE 未記錄；有 " + "／".join(x for x, ok in (("Q_A_RAT_RLL_P", has_q_ctrl), ("PIQR", has_piq), ("QTUN", has_qtun)) if ok))
        else:
            kind, conf = KIND_PLANE, CONF_MEDIUM
            reason = "固定翼（沒有 Q_ENABLE／Q_A_／PIQR／QTUN 證據）"
    elif base == "ArduCopter":
        heli_bu = facts.ver_bu == BU_HELI or facts.reader_vehicle == "heli"
        if fc_plain is not None and int(fc_plain) in HELI_FRAME_CLASSES:
            kind, conf = KIND_HELI, CONF_HIGH
            ev.append(f"FRAME_CLASS={int(fc_plain)}")
            reason = _UNSUPPORTED_REASON[KIND_HELI]
        elif heli_bu:
            kind, conf = KIND_HELI, CONF_MEDIUM
            ev.append("VER.BU=13" if facts.ver_bu == BU_HELI else "reader.vehicle=heli")
            reason = _UNSUPPORTED_REASON[KIND_HELI]
        else:
            kind, conf = KIND_COPTER, CONF_HIGH
            if fc_plain is not None:
                ev.append(f"FRAME_CLASS={int(fc_plain)}")
        if q_en is not None or has_q_ctrl or has_piq or has_qtun:
            ev.append("警告：Copter 韌體卻有 Q_ 參數或 PIQR／QTUN（矛盾）")
            conf = CONF_LOW
    elif base is None:
        if has_q_ctrl or has_piq:
            kind, conf = KIND_QUADPLANE, CONF_LOW
            ev.append("無韌體字串；有 " + "／".join(x for x, ok in (("Q_A_RAT_RLL_P", has_q_ctrl), ("PIQR", has_piq)) if ok))
            if has_atc:
                ev.append("警告：同時有 ATC_RAT_RLL_P（矛盾）")
            if q_en is not None:
                ev.append(f"Q_ENABLE={q_en:g}")
        elif has_atc or ("PIDA" in M and "CTUN" in M):
            kind, conf = KIND_COPTER, CONF_LOW
            ev.append("無韌體字串；有 " + ("ATC_RAT_RLL_P" if has_atc else "PIDA＋CTUN"))
        elif "ATT" in M:
            kind, conf = KIND_COPTER, CONF_LOW
            ev.append("無韌體字串；只有 ATT（後備：與 core.tuning 的後備判斷一致）")
    else:
        reason = f"{base}：不支援（這個工具只分析多旋翼與 QuadPlane 的 VTOL 部分）"
        ev.append(f"韌體 {base}")
    if override is not None:
        ev.append(f"手動改判為「{KIND_LABELS[override]}」（偵測：{KIND_LABELS[kind]}／{conf}）")
        kind, conf, reason = override, CONF_HIGH, ""
    supported = kind in SUPPORTED_KINDS
    if not supported and not reason:
        reason = _UNSUPPORTED_REASON[kind]
    tb = _TABLES[kind]
    fr = tb.frame
    fc = _num(P.get(fr + "FRAME_CLASS")) if kind in (KIND_COPTER, KIND_QUADPLANE, KIND_HELI) else None
    ft = _num(P.get(fr + "FRAME_TYPE")) if kind in (KIND_COPTER, KIND_QUADPLANE, KIND_HELI) else None
    frame_class = int(fc) if fc is not None else None
    frame_type = int(ft) if ft is not None else None
    layout = ""
    if kind == KIND_QUADPLANE:
        layout = ("tailsitter" if (_num(P.get("Q_TAILSIT_ENABLE")) or 0) >= 1 else "tilt" if (_num(P.get("Q_TILT_ENABLE")) or 0) >= 1 else "fixed_lift")
        if layout != "fixed_lift":
            ev.append(f"lift_layout={layout}（姿態控制器相同，但推力／yaw 的物理不同：標示初步）")
    frame_text = ""
    if kind in (KIND_COPTER, KIND_QUADPLANE, KIND_HELI):
        for t in facts.texts:
            m = _FRAME_MSG_RE.match(t or "")
            if m:
                frame_text = m.group(1).lower() + (f" {m.group(2)}" if m.group(2) else "")      # 最後一筆勝出(同 core.tuning 的作法)
        if not frame_text and frame_class is not None:
            names = _FRAME_CLASS_QUADPLANE if kind == KIND_QUADPLANE else _FRAME_CLASS_COPTER
            frame_text = names.get(frame_class, f"class {frame_class}")
            if frame_type is not None:
                frame_text += " " + _FRAME_TYPE_NAMES.get(frame_type, f"type {frame_type}")
    if tb.modes:        # 模式編號不在表內(未查證的韌體 / 自訂模式):只記證據,不改判斷
        unknown = sorted({int(n) for n in facts.modes} - set(tb.modes))
        if unknown:
            ev.append("模式編號 " + "、".join(str(n) for n in unknown) + f" 不在{KIND_LABELS[kind]}的模式表內（韌體未查證或自訂模式）")
    return VehicleProfile(
        kind=kind, label=KIND_LABELS[kind], supported=supported, reason=reason, confidence=conf, evidence=tuple(ev),
        fw_vehicle=fwv, fw_version=ver, fw_hash=git, fw_source=src, att=tb.att, mot=tb.mot, pos=tb.pos, frame=tb.frame,
        pid_msgs=dict(tb.pid_msgs), thr_msg=tb.thr_msg, modes=dict(tb.modes), mode_roles=dict(tb.roles), attitude_modes=tb.attitude_modes,
        exclude_modes=tb.exclude_modes, pilot_modes=tb.pilot_modes, att_sources=tb.att_sources, log_bits=dict(tb.log_bits),
        frame_class=frame_class, frame_type=frame_type, frame_text=frame_text, lift_layout=layout, overridden=override is not None)


# ================================================================ facts 轉接(duck typing)

def _mode_numbers(col: Any) -> tuple[int, ...]:
    """MODE 的數值欄 → 模式編號;字串欄(舊 log 的 Mode 是名稱)不算。"""
    if col is None or getattr(getattr(col, "dtype", None), "kind", "") in ("U", "S", "O"):
        return ()
    return tuple(int(x) for x in col.tolist())


def facts_from_index(ix: Any) -> LogFacts:
    """``core.dflog.LogIndex`` → ``LogFacts``(只用 ``messages() / raw_table() / param_values() / vehicle``)。"""
    infos = ix.messages()
    ver_fws = ver_bu = None
    if "VER" in infos:
        tb = ix.raw_table("VER")
        if tb is not None and tb["t"].size:
            ver_fws = str(tb["FWS"][0]) if "FWS" in tb else None
            ver_bu = int(tb["BU"][0]) if "BU" in tb else None
    texts: tuple[str, ...] = ()
    if "MSG" in infos:
        tb = ix.raw_table("MSG")
        if tb is not None and "Message" in tb:
            texts = tuple(str(x) for x in tb["Message"][:FACTS_MSG_LIMIT].tolist())
    modes: tuple[int, ...] = ()
    if "MODE" in infos:
        tb = ix.raw_table("MODE")
        if tb is not None:
            modes = _mode_numbers(tb.get("ModeNum", tb.get("Mode")))
    rv = getattr(ix, "vehicle", None)
    return LogFacts(None if rv in (None, "unknown") else rv, ver_fws, ver_bu, texts, dict(ix.param_values()),
                    {n: frozenset(i.fields) for n, i in infos.items() if i.count > 0 and n not in _META_MESSAGES}, modes)


def facts_from_reader(log: Any) -> LogFacts:
    """``pid_advisor.dflog.DataFlashLog`` → ``LogFacts``(只用 ``has / read / info / messages / text_messages / params / reader_vehicle``)。
    同一份 log 與 ``facts_from_index`` 的結果逐欄相等(測試於所有可用的真實 log 驗證)。"""
    params, _changes = log.params()
    ver_fws = ver_bu = None
    if log.has("VER"):
        names = log.info("VER").field_names
        want = tuple(n for n in ("FWS", "BU") if n in names)
        d = log.read("VER", want) if want else {}
        ver_fws = str(d["FWS"][0]) if "FWS" in d and len(d["FWS"]) else None
        ver_bu = int(d["BU"][0]) if "BU" in d and len(d["BU"]) else None
    texts = tuple(t for _, t in log.text_messages()[:FACTS_MSG_LIMIT])
    modes: tuple[int, ...] = ()
    for col in ("ModeNum", "Mode"):
        if log.has("MODE", (col,)):
            modes = _mode_numbers(log.read("MODE", (col,))[col])
            break
    rv = getattr(log, "reader_vehicle", None)
    return LogFacts(None if rv in (None, "unknown") else rv, ver_fws, ver_bu, texts, dict(params),
                    {n: frozenset(f for f in i.field_names if f != "TimeUS") for n, i in log.messages.items() if i.count > 0 and n not in _META_MESSAGES}, modes)


def facts_from_params(params: Mapping[str, Any]) -> LogFacts:
    """只有參數(.param 檔)的 facts:沒有韌體字串、沒有訊息,所以判斷只靠 ``Q_A_`` 與 ``ATC_`` 前綴(信心 low)。"""
    return LogFacts(params={str(k): float(v) for k, v in params.items()})
