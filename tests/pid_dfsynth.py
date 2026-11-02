"""**合成** DataFlash（.BIN）產生器——只用來證明 ``pid_advisor`` 算對，**不代表任何實機或 SITL 行為**。

訊息格式（名稱、格式字元、欄位）照 874611a SITL Log 的 FMT 抄（2026-10-26 從 D: 上的 SITL Log 讀出）；數值全部是解析式造的，
所以測試可以用解析解檢查（注入的延遲、二階系統的超調、事件時刻）。

``make_flight`` / ``make_yaw_flight`` 產生 QuadPlane（ArduPlane + Q_ENABLE）的架次，輸出位元組固定（黃金母帶的 sha256 釘住它們；``make_yaw_flight`` 與
``make_copter_yaw_flight`` 共用同一份串級動力學 ``_yaw_cascade``——重構前後的位元組逐位元相同）；``make_copter_flight`` 產生多旋翼
（ArduCopter 4.6.1 風格：``CTUN`` 的 ``CRt`` 是 int16 cm/s + FMTU 乘數、起降事件 EV 28 / 17 / 18、``PIDR`` 系列、Copter 模式編號）的架次，用另一組訊息定義
（``COPTER_DEFS``），所以不會動到前兩者的位元組。
"""

from __future__ import annotations

import math
import random
import struct
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pymavlink.DFReader import FORMAT_TO_STRUCT

HEAD = bytes([0xA3, 0x95])


def _struct_chars(fmt: str) -> str:
    out = "<"
    for c in fmt:
        out += "64s" if c == "a" else FORMAT_TO_STRUCT[c][0]
    return out


@dataclass
class _Def:
    name: str
    type_id: int
    fmt: str
    columns: list[str]
    units: str
    mults: str
    packer: struct.Struct = field(init=False)

    def __post_init__(self) -> None:
        self.packer = struct.Struct(_struct_chars(self.fmt))


UNITS = {"-": "", "s": "s", "d": "deg", "k": "deg/s", "m": "m", "n": "m/s", "o": "m/s/s", "v": "V", "A": "A", "#": "instance", "%": "%", "Y": "us", "h": "degheading"}
MULTS = {"-": 0.0, "0": 1.0, "B": 0.01, "F": 1e-6, "?": 1.0}

# 名稱, 型別 id, 格式, 欄位, 單位字元, 倍率字元（照 874611a）
DEFS: list[tuple[str, int, str, str, str, str]] = [
    ("UNIT", 177, "QbZ", "TimeUS,Id,Label", "s--", "F--"),
    ("MULT", 178, "Qbd", "TimeUS,Id,Mult", "s--", "F--"),
    ("FMTU", 179, "QBNN", "TimeUS,FmtType,UnitIds,MultIds", "s---", "F---"),
    ("VER", 180, "QBHBBBBIZHBBII", "TimeUS,BT,BST,Maj,Min,Pat,FWT,GH,FWS,APJ,BU,FV,IMI,ICI", "s-------------", "F-------------"),
    ("MSG", 181, "QBBZ", "TimeUS,ID,Seq,Message", "s---", "F---"),
    ("PARM", 182, "QNff", "TimeUS,Name,Value,Default", "s---", "F---"),
    ("MODE", 183, "QMBB", "TimeUS,Mode,ModeNum,Rsn", "s---", "F---"),
    ("ARM", 184, "QBIBB", "TimeUS,ArmState,ArmChecks,Forced,Method", "s----", "F----"),
    ("STAT", 185, "QBfBBBBBBB", "TimeUS,isFlying,isFlyProb,Armed,Safety,Crash,Still,Stage,Hit,Sup", "s---------", "F---------"),
    ("RATE", 186, "Qfffffffffffff", "TimeUS,RDes,R,ROut,PDes,P,POut,YDes,Y,YOut,ADes,A,AOut,AOutSlew", "skk-kk-kk-oo--", "F?????????BB--"),
    ("PIQR", 187, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIQP", 188, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIQY", 189, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIQA", 190, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("QTUN", 191, "QffffffeccfBB", "TimeUS,ThI,ABst,ThO,ThH,DAlt,Alt,BAlt,DCRt,CRt,TMix,Trn,Ast", "s----mmmnn---", "F----000BB---"),
    ("BAT", 192, "QBfffffcfBBB", "TimeUS,Inst,Volt,VoltR,Curr,CurrTot,EnrgTot,Temp,Res,RemPct,H,SH", "s#vvA-------", "F-00000-----"),
    ("VIBE", 193, "QBfffI", "TimeUS,IMU,VibeX,VibeY,VibeZ,Clip", "s#ooo-", "F-000-"),
    ("XKF4", 194, "QBcccccfffHBIHb", "TimeUS,C,SV,SP,SH,SM,SVT,errRP,OFN,OFE,FS,TS,SS,GPS,PI", "s#-----mm------", "F-----------0--"),
    ("RCOU", 195, "QHHHHHHHHHHHHHH", "TimeUS,C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12,C13,C14", "sYYYYYYYYYYYYYY", "F-" + "-" * 13),
    ("ATT", 196, "QffffffB", "TimeUS,DesRoll,Roll,DesPitch,Pitch,DesYaw,Yaw,AEKF", "sddddhh-", "F0000000"),
    ("ANG", 197, "Qfffffff", "TimeUS,DesRoll,Roll,DesPitch,Pitch,DesYaw,Yaw,Dt", "sddddhh-", "F0000000"),
    ("RCIN", 198, "QHHHHHHHHHHHHHH", "TimeUS,C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12,C13,C14", "sYYYYYYYYYYYYYY", "F-" + "-" * 13),
    ("POS", 199, "QLLfff", "TimeUS,Lat,Lng,Alt,RelHomeAlt,RelOriginAlt", "s--mmm", "F--000"),
]


#: 多旋翼用的訊息定義(照 ArduCopter 4.6.1 的真實 FMT:log 120 / 124):共用的那幾個沿用上面的定義,再加 EV / CTUN / PIDR 系列。型別 id 200 以後避開上面用到的。
#: ``CTUN.CRt`` / ``DCRt`` 是 ``h``(int16,原始值 cm/s)加 FMTU 單位 ``m/s`` 乘數 ``B``(0.01)——這是 Copter 4.6.1 的真實寫法,也是單位陷阱:
#: 把原始整數當 m/s 讀,爬升率會大 100 倍。
_COPTER_SHARED = ("UNIT", "MULT", "FMTU", "VER", "MSG", "PARM", "MODE", "ARM", "RATE", "BAT", "VIBE", "XKF4", "RCOU", "ATT", "ANG", "RCIN", "POS")
COPTER_DEFS: list[tuple[str, int, str, str, str, str]] = [
    *[d for d in DEFS if d[0] in _COPTER_SHARED],
    ("EV", 200, "QB", "TimeUS,Id", "s-", "F-"),
    ("CTUN", 201, "Qffffffefffhh", "TimeUS,ThI,ABst,ThO,ThH,DAlt,Alt,BAlt,DSAlt,SAlt,TAlt,DCRt,CRt", "s----mmmmmmnn", "F----00B000BB"),
    ("PIDR", 202, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIDP", 203, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIDY", 204, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
    ("PIDA", 205, "QffffffffffB", "TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags", "s-----------", "F-----------"),
]


class DFWriter:
    def __init__(self, defs: list[tuple[str, int, str, str, str, str]] | None = None, *, no_fmtu: frozenset[str] = frozenset()) -> None:
        """``defs`` 不給 = QuadPlane 的 ``DEFS``(位元組固定);``no_fmtu`` = 不寫這些訊息的 FMTU(模擬沒有單位資訊的舊韌體)。"""
        self.defs = {n: _Def(n, t, f, c.split(","), u, m) for n, t, f, c, u, m in (DEFS if defs is None else defs)}
        self.no_fmtu = no_fmtu
        self.records: list[tuple[int, bytes]] = []  # (TimeUS, 封包)

    def write(self, name: str, time_s: float, **vals: Any) -> None:
        d = self.defs[name]
        tus = int(round(time_s * 1e6))
        args: list[Any] = []
        for col, fc in zip(d.columns, d.fmt, strict=True):
            if col == "TimeUS":
                args.append(tus)
                continue
            v = vals.get(col, 0)
            if fc in "nNZa":
                args.append(v.encode() if isinstance(v, str) else bytes(v))
            elif fc in "cCeE":
                args.append(int(round(float(v) * 100)))
            elif fc == "L":
                args.append(int(round(float(v) * 1e7)))
            elif fc in "fdg":
                args.append(float(v))
            else:
                args.append(int(v))
        self.records.append((tus, HEAD + bytes([d.type_id]) + d.packer.pack(*args)))

    def to_bytes(self) -> bytes:
        fmt = struct.Struct("<BB4s16s64s")
        out = bytearray()
        out += HEAD + bytes([0x80]) + fmt.pack(0x80, 89, b"FMT", b"BBnNZ", b"Type,Length,Name,Format,Columns")
        for d in self.defs.values():
            out += HEAD + bytes([0x80]) + fmt.pack(d.type_id, 3 + d.packer.size, d.name.encode(), d.fmt.encode(), ",".join(d.columns).encode())
        meta = []
        for k, lab in UNITS.items():
            meta.append(self._pack("UNIT", 0, Id=ord(k), Label=lab))
        for k, m in MULTS.items():
            meta.append(self._pack("MULT", 0, Id=ord(k), Mult=m))
        for d in self.defs.values():
            if d.name not in self.no_fmtu:
                meta.append(self._pack("FMTU", 0, FmtType=d.type_id, UnitIds=d.units, MultIds=d.mults))
        for b in meta:
            out += b
        for _t, b in sorted(self.records, key=lambda r: r[0]):
            out += b
        return bytes(out)

    def _pack(self, name: str, time_s: float, **vals: Any) -> bytes:
        n = len(self.records)
        self.write(name, time_s, **vals)
        return self.records.pop(n)[1]

    def save(self, path: Path) -> Path:
        path.write_bytes(self.to_bytes())
        return path


def second_order_step(t: float, zeta: float, wn: float) -> float:
    """單位階躍響應（0→1），t<0 為 0。"""
    if t <= 0:
        return 0.0
    wd = wn * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * wn * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))


#: 合成的 yaw：起點 355°、每秒 +0.5°（RATE.Y 是零平均的小擺動 ⇒ 與 ATT.Yaw 的變化「不一致」，測試要看到兩個數字不同）
YAW_START_DEG = 355.0
YAW_DRIFT_DPS = 0.5

#: 合成的升力馬達輸出（µs，Motor1–4＝RCOU.C9–C12）：M4 最高、M3 最低 ⇒ 前(M1,M3)−後(M2,M4)＝−150、右(M1,M4)−左(M2,M3)＝+100、CCW(M1,M2)−CW(M3,M4)＝−50
MOTOR_US = (1450, 1500, 1400, 1650)

#: 合成架次的劇本（時間，秒）
T_ARM, T_TAKEOFF, T_QHOVER, T_LAND, T_DISARM = 10.0, 15.0, 40.0, 65.0, 69.0
ROLL_SINE = (25.0, 35.0, 40.0, 0.5)  # 開始、結束、振幅 deg/s、頻率 Hz
PITCH_STEPS = ((46.0, 30.0), (48.0, 0.0))  # (時刻, 新目標 deg/s)
ZETA, WN = 0.5, 20.0
SAG = (28.0, 29.0, 1.5)  # 壓降開始、結束、伏
EKF_SPIKE = (55.0, 56.0, 1.5)
CLIP_AT = 33.0
LIMIT_GROUND = (10.0, 14.9)
LIMIT_AIR = (30.0, 31.0)


def make_flight(path: Path, *, lag_s: float = 0.04, rate_hz: float = 200.0, volt: float = 50.0, git: int = 0x874611AA,
                fws: str = "ArduPlane V4.8.0-dev (874611aa)", include: set[str] | None = None,
                frame_class: int = 1, vibe_instances: int = 1, idle_s: float = 0.0, alt_m: float | None = None, alt_to_m: float | None = None) -> Path:
    """合成一個 QuadPlane 架次。``include`` 給了就只寫那些 message（測缺資料的處理）。``alt_m`` 給了才寫 POS（飛行中的離地高度 m，其餘時間 0）；``alt_to_m`` 再給就在飛行期間從 ``alt_m`` 線性爬升（或下降）到 ``alt_to_m``。"""
    w = DFWriter()

    def want(n: str) -> bool:
        return include is None or n in include

    if want("VER"):
        w.write("VER", 1.0, BT=0, Maj=4, Min=8, Pat=0, FWT=0, GH=git, FWS=fws)
    if want("MSG"):
        w.write("MSG", 1.0, Message=fws)
    if want("PARM"):
        w.write("PARM", 2.0, Name="Q_A_RAT_RLL_P", Value=0.12, Default=0.25)
        w.write("PARM", 2.0, Name="Q_M_THST_HOVER", Value=0.37, Default=0.35)
        w.write("PARM", 41.0, Name="Q_A_RAT_RLL_P", Value=0.13, Default=0.25)
        for n, fn in zip((9, 10, 11, 12), (33, 34, 35, 36), strict=True):  # Motor1–4 在 RCOU.C9–C12（與 Hero 實機的 SERVO9–12 相同）
            w.write("PARM", 2.0, Name=f"SERVO{n}_FUNCTION", Value=fn, Default=0)
        for name, val in (("Q_FRAME_CLASS", frame_class), ("Q_FRAME_TYPE", 1), ("Q_M_PWM_MIN", 1000), ("Q_M_PWM_MAX", 2000)):
            w.write("PARM", 2.0, Name=name, Value=val, Default=0)
    if want("ARM"):
        w.write("ARM", T_ARM, ArmState=1)
        w.write("ARM", T_DISARM, ArmState=0)
    if want("MODE"):
        w.write("MODE", T_ARM, Mode=17, ModeNum=17, Rsn=1)
        w.write("MODE", T_QHOVER, Mode=18, ModeNum=18, Rsn=1)
    t = T_ARM
    while t <= T_DISARM + 1e-9:
        if want("STAT"):
            fly = 1 if T_TAKEOFF <= t <= T_LAND else 0
            w.write("STAT", t, isFlying=fly, isFlyProb=float(fly), Armed=1)
        t = round(t + 0.2, 6)

    def roll_des(tt: float) -> float:
        a, b, amp, f = ROLL_SINE
        return amp * math.sin(2 * math.pi * f * (tt - a)) if a <= tt <= b else 0.0

    def pitch_des(tt: float) -> float:
        v = 0.0
        for ts, nv in PITCH_STEPS:
            if tt >= ts:
                v = nv
        return v

    def pitch_act(tt: float) -> float:
        y, prev = 0.0, 0.0
        for ts, nv in PITCH_STEPS:
            y += (nv - prev) * second_order_step(tt - ts, ZETA, WN)
            prev = nv
        return y

    n = int((T_DISARM - T_ARM) * rate_hz)
    for i in range(n + 1):
        tt = T_ARM + i / rate_hz
        small = 1.0 * math.sin(2 * math.pi * 0.3 * tt)  # 懸停時的小幅擾動（deg/s）
        rd = roll_des(tt)
        r = roll_des(tt - lag_s) if rd or roll_des(tt - lag_s) else small
        pd = pitch_des(tt)
        p = pitch_act(tt) if 45.0 <= tt <= 50.0 else small
        if want("RATE"):
            w.write("RATE", tt, RDes=rd, R=r, ROut=0.1 * rd / 40.0, PDes=pd, P=p, POut=0.05 * pd / 30.0,
                    YDes=0.0, Y=small, YOut=0.0, ADes=0.0, A=0.0, AOut=0.4)
    t = T_ARM
    while t <= T_DISARM + 1e-9:
        lim = 1 if (LIMIT_GROUND[0] <= t <= LIMIT_GROUND[1] or LIMIT_AIR[0] <= t <= LIMIT_AIR[1]) else 0
        for name in ("PIQR", "PIQP", "PIQY", "PIQA"):
            if want(name):
                w.write(name, t, Tar=0.0, Act=0.0, P=0.01, I=0.002, D=0.001, FF=0.0, Flags=lim)
        t = round(t + 0.02, 6)
    t = T_ARM
    while t <= T_DISARM + 1e-9:
        if want("QTUN"):
            w.write("QTUN", t, ThO=(0.05 if t < T_ARM + idle_s else 0.4), ThH=0.38, CRt=0.0, DCRt=0.0, Trn=0)  # idle_s：解鎖後的地面怠速（油門遠低於懸停）
        if want("BAT"):
            v = volt - (SAG[2] if SAG[0] <= t <= SAG[1] else 0.0)
            w.write("BAT", t, Inst=0, Volt=v, Curr=30.0)
        t = round(t + 0.1, 6)
    t = T_ARM
    while t <= T_DISARM + 1e-9:
        if want("ATT"):
            # roll／pitch 小幅擺動；yaw 以 YAW_DRIFT_DPS 緩慢轉動（起點 355° ⇒ 在 20 s 跨過 360°，測 wrap），目標固定在 355°
            w.write("ATT", t, DesRoll=0.0, Roll=0.5 * math.sin(t), DesPitch=0.0, Pitch=-0.5 * math.sin(t),
                    DesYaw=YAW_START_DEG, Yaw=(YAW_START_DEG + YAW_DRIFT_DPS * (t - T_ARM)) % 360.0)
        t = round(t + 0.05, 6)
    t = T_ARM
    while t <= T_DISARM + 1e-9:
        if want("RCOU"):
            w.write("RCOU", t, **{f"C{9 + i}": us for i, us in enumerate(MOTOR_US)})
        t = round(t + 0.1, 6)
    t = T_ARM
    while alt_m is not None and want("POS") and t <= T_DISARM + 1e-9:
        h = 0.0
        if T_TAKEOFF <= t <= T_LAND:
            h = alt_m if alt_to_m is None else alt_m + (alt_to_m - alt_m) * (t - T_TAKEOFF) / (T_LAND - T_TAKEOFF)
        w.write("POS", t, Lat=23.0, Lng=120.0, Alt=30.0 + h, RelHomeAlt=h)
        t = round(t + 0.1, 6)
    t = T_ARM
    clip = 0
    while t <= T_DISARM + 1e-9:
        if want("VIBE"):
            if t >= CLIP_AT and clip == 0:
                clip = 1
            for inst in range(vibe_instances):
                w.write("VIBE", t, IMU=inst, VibeX=5.0, VibeY=5.0, VibeZ=8.0, Clip=clip)
        if want("XKF4"):
            r_ = EKF_SPIKE[2] if EKF_SPIKE[0] <= t <= EKF_SPIKE[1] else 0.2
            w.write("XKF4", t, C=0, SV=r_, SP=0.2, SH=0.2, SM=0.2)
        t = round(t + 0.04, 6)
    return w.save(path)


def _yaw_cascade(*, k_dps2: float, p_gain: float, i_gain: float, k_outer: float, d_std_dps2: float, bias_out: float, seed: int, t_arm: float, t_end: float,
                 pulses: tuple[tuple[float, float, float], ...], rate_hz: float):
    """yaw 串級的動力學(``make_yaw_flight`` 與 ``make_copter_yaw_flight`` 共用;依序產生每個取樣的 ``(i, tt, cmd, yd, y, u, des, psi)``)。

    模型（和 ``yawloop`` 檔頭的假設同一套，所以真值已知）：外環 ``YDes = K·(DesYaw − Yaw) + 飛手速率指令``（線性）；內環 P/I；
    受控體 ``dY/dt = k·u + 擾動 + k·bias_out``（積分器；擾動是 0.7 Hz 低通的隨機扭矩，``d_std_dps2`` 是它的標準差；bias_out 是等效輸出偏置）。
    """
    rng = random.Random(seed)
    dt = 1.0 / rate_hz
    a = math.exp(-2 * math.pi * 0.7 * dt)
    d = 0.0
    psi = des = y = integ = pr = 0.0
    n = int((t_end - t_arm) * rate_hz)
    for i in range(n + 1):
        tt = t_arm + i * dt
        cmd = 0.0
        for ts, dur, amp in pulses:
            if ts <= tt < ts + dur:
                cmd = amp
        pr += (cmd - pr) * dt / 0.2
        des += pr * dt
        yd = k_outer * (des - psi) + pr
        err_rad = math.radians(yd - y)
        integ += i_gain * err_rad * dt
        u = p_gain * err_rad + integ
        d = a * d + math.sqrt(1 - a * a) * d_std_dps2 * rng.gauss(0.0, 1.0)
        y += (k_dps2 * (u + bias_out) + d) * dt
        psi += y * dt
        yield i, tt, cmd, yd, y, u, des, psi


def make_yaw_flight(path: Path, *, k_dps2: float = 157.0, p_gain: float = 0.18, i_gain: float = 0.018, k_outer: float = 4.5,
                    d_std_dps2: float = 9.0, bias_out: float = 0.1, seed: int = 1, t_end: float = 140.0,
                    pulses: tuple[tuple[float, float, float], ...] = (), rate_hz: float = 200.0,
                    alt_profile: Callable[[float], float] | None = None, extra_params: tuple[tuple[str, float], ...] = ()) -> Path:
    """合成 yaw 串級的 QHOVER 架次，只用來證明 ``yawloop`` 算對。``extra_params``：多寫幾個 PARM（例如 ``Q_TILT_ENABLE``：傾轉型 QuadPlane）；預設沒有，位元組不變。

    動力學見 ``_yaw_cascade``。``pulses`` ＝ ((開始 s, 持續 s, 速率指令 deg/s), …) 模擬飛手 yaw 桿；桿偏移 µs ＝ 指令/30·140。
    ``alt_profile`` ＝ 時間 s → 離地高度 m 的函式；給了才寫 ``POS``（0.1 s 一筆）。
    解析真值：ω_r ＝ P·rad(k)，f_n ＝ √(K·ω_r)/2π，ζ ＝ ½·√(ω_r/K)。
    """
    w = DFWriter()
    w.write("VER", 1.0, BT=0, Maj=4, Min=6, Pat=3, FWT=0, GH=0x3FC7011A, FWS="ArduPlane V4.6.3 (3fc7011a)")
    w.write("MSG", 1.0, Message="ArduPlane V4.6.3 (3fc7011a)")
    for name, val in (("Q_A_RAT_YAW_P", p_gain), ("Q_A_RAT_YAW_I", i_gain), ("Q_A_ANG_YAW_P", k_outer), ("RCMAP_YAW", 4),
                      ("RC4_DZ", 30), ("RC4_TRIM", 1500), ("Q_A_RAT_YAW_FF", 0.0)):
        w.write("PARM", 2.0, Name=name, Value=val, Default=0)
    for name, val in extra_params:
        w.write("PARM", 2.0, Name=name, Value=val, Default=0)
    t_arm, t_fly = 10.0, 15.0
    w.write("ARM", t_arm, ArmState=1)
    w.write("ARM", t_end + 4.0, ArmState=0)
    w.write("MODE", t_arm, Mode=18, ModeNum=18, Rsn=1)
    t = t_arm
    while t <= t_end + 4.0 + 1e-9:
        fly = 1 if t_fly <= t <= t_end else 0
        w.write("STAT", t, isFlying=fly, isFlyProb=float(fly), Armed=1)
        w.write("QTUN", t, ThO=0.4, ThH=0.38, CRt=0.0, DCRt=0.0, Trn=0)
        t = round(t + 0.2, 6)
    for i, tt, cmd, yd, y, u, des, psi in _yaw_cascade(k_dps2=k_dps2, p_gain=p_gain, i_gain=i_gain, k_outer=k_outer, d_std_dps2=d_std_dps2, bias_out=bias_out,
                                                         seed=seed, t_arm=t_arm, t_end=t_end, pulses=pulses, rate_hz=rate_hz):
        w.write("RATE", tt, YDes=yd, Y=y, YOut=u)
        w.write("ANG", tt, DesYaw=(YAW_START_DEG + des) % 360.0, Yaw=(YAW_START_DEG + psi) % 360.0)
        if i % 4 == 0:
            w.write("RCIN", tt, C1=1500, C2=1500, C3=1500, C4=int(round(1500 + cmd / 30.0 * 140.0)))
        if alt_profile is not None and i % 20 == 0:
            w.write("POS", tt, Lat=23.0, Lng=120.0, Alt=30.0 + alt_profile(tt), RelHomeAlt=alt_profile(tt))
    return w.save(path)


def make_copter_yaw_flight(path: Path, *, k_dps2: float = 157.0, p_gain: float = 0.18, i_gain: float = 0.018, k_outer: float = 4.5,
                           d_std_dps2: float = 9.0, bias_out: float = 0.1, seed: int = 1, t_end: float = 140.0,
                           pulses: tuple[tuple[float, float, float], ...] = (), rate_hz: float = 200.0, alt_m: float = 10.0,
                           ground_gestures: tuple[tuple[float, float, float], ...] = (), land_ev_delay_s: float = 0.0, ang: bool = True,
                           fws: str = "ArduCopter V4.6.1 (57591cb8)", git: int = 0x57591CB8) -> Path:
    """合成**多旋翼**（ArduCopter 4.6.1 風格，hexa X）的 yaw 串級架次，只用來證明 ``yawloop`` 的多旋翼分支算對。

    動力學與 ``make_yaw_flight`` 完全相同（``_yaw_cascade``，解析真值 ω_r ＝ P·rad(k)、f_n ＝ √(K·ω_r)/2π、ζ ＝ ½·√(ω_r/K)），差別只在多旋翼的訊息與參數：
    ``ATC_RAT_YAW_P`` / ``ATC_ANG_YAW_P``、``CTUN``（油門 0.15、懸停 0.14；地面油門 0）、解鎖 / 起降事件 EV 10 / 28 / 17 / 18 / 11、Copter 的模式編號（LOITER ＝ 5）。
    解鎖 10 s、起飛事件 15 s、懸停到 ``t_end``（EV 17 / 18）、上鎖 ``t_end + 4 + land_ev_delay_s``。
    ``ground_gestures`` ＝ ((開始 s, 持續 s, 偏移 µs), …)：只寫進 ``RCIN.C4``、**不餵給動力學**的桿量（飛機在地面不會轉；模擬解鎖／上鎖時的舵量 ±420 µs，
    以及 FC 沒認出落地時的落地尾段）。``land_ev_delay_s``：EV 17 / 18 延後這麼多秒（油門仍在 ``t_end`` 歸零）——『FC 沒認出落地』。
    ``ang=False``：不寫 ANG（舊韌體／模擬 bin），yaw 應回報『沒有 ANG』。
    """
    w = DFWriter(COPTER_DEFS, no_fmtu=frozenset())
    w.write("VER", 1.0, BT=0, Maj=4, Min=6, Pat=1, FWT=0, GH=git, FWS=fws, BU=2)
    w.write("MSG", 1.0, Message=fws)
    w.write("MSG", 1.1, Message="Frame: HEXA/X")
    for name, val in (("ATC_RAT_YAW_P", p_gain), ("ATC_RAT_YAW_I", i_gain), ("ATC_ANG_YAW_P", k_outer), ("ATC_RAT_YAW_FF", 0.0), ("RCMAP_YAW", 4),
                      ("RC4_DZ", 30), ("RC4_TRIM", 1500), ("MOT_THST_HOVER", 0.14), ("FRAME_CLASS", 2), ("FRAME_TYPE", 1)):
        w.write("PARM", 2.0, Name=name, Value=val, Default=0)
    t_arm, t_fly = 10.0, 15.0
    t_land = t_end
    t_disarm = t_end + 4.0 + land_ev_delay_s
    w.write("ARM", t_arm, ArmState=1)
    w.write("ARM", t_disarm, ArmState=0)
    w.write("EV", t_arm, Id=10)
    w.write("EV", t_fly, Id=28)
    w.write("EV", t_land + land_ev_delay_s, Id=17)
    w.write("EV", t_land + land_ev_delay_s + 0.8, Id=18)
    w.write("EV", t_disarm, Id=11)
    w.write("MODE", t_arm, Mode=5, ModeNum=5, Rsn=1)
    t = t_arm
    while t <= t_disarm + 1e-9:
        fly = t_fly <= t <= t_land
        h = alt_m if fly else 0.0
        w.write("CTUN", t, ThI=0.15 if fly else 0.0, ThO=0.15 if fly else 0.0, ThH=0.14, Alt=h, DAlt=h, BAlt=h, CRt=0, DCRt=0)
        w.write("POS", t, Lat=23.0, Lng=120.0, Alt=30.0 + h, RelHomeAlt=h)
        t = round(t + 0.1, 6)
    for i, tt, cmd, yd, y, u, des, psi in _yaw_cascade(k_dps2=k_dps2, p_gain=p_gain, i_gain=i_gain, k_outer=k_outer, d_std_dps2=d_std_dps2, bias_out=bias_out,
                                                         seed=seed, t_arm=t_arm, t_end=t_end, pulses=pulses, rate_hz=rate_hz):
        w.write("RATE", tt, YDes=yd, Y=y, YOut=u)
        if ang:
            w.write("ANG", tt, DesYaw=(YAW_START_DEG + des) % 360.0, Yaw=(YAW_START_DEG + psi) % 360.0)
        if i % 4 == 0:
            gest = sum(us for ts, dur, us in ground_gestures if ts <= tt < ts + dur)
            w.write("RCIN", tt, C1=1500, C2=1500, C3=1500, C4=int(round(1500 + cmd / 30.0 * 140.0 + gest)))
    tt = t_end + 0.1                                            # 動力學在 t_end 結束；RCIN 繼續寫到上鎖（落地尾段與上鎖舵量要看得到）
    while tt <= t_disarm + 1e-9:
        gest = sum(us for ts, dur, us in ground_gestures if ts <= tt < ts + dur)
        w.write("RCIN", tt, C1=1500, C2=1500, C3=1500, C4=int(round(1500 + gest)))
        tt = round(tt + 0.02, 6)
    return w.save(path)


#: 合成多旋翼架次的劇本（時間，秒）。解鎖 10 s、起飛事件 15 s（爬升到 10 m 到 20 s）、懸停到 60 s、降落（EV 17 / 18）65 s、上鎖 69 s。
CT_ARM, CT_TAKEOFF, CT_CLIMB_END, CT_DESCEND, CT_LAND, CT_DISARM = 10.0, 15.0, 20.0, 60.0, 65.0, 69.0
CT_ALT_M = 10.0
#: 懸停時 ``CTUN.CRt`` 的原始整數（cm/s）：換算後 0.08 m/s（小於 0.5 m/s 的懸停門檻）；把它誤當 m/s 就是 8 m/s，steady_hover 會全部消失
CT_HOVER_CRT_RAW = 8
CT_CLIMB_CRT_RAW = 100          # 爬升 1.0 m/s
CT_DESCEND_CRT_RAW = -170       # 下降 1.7 m/s
#: 多旋翼的 MODE 編號（Copter 的表）：0 STABILIZE、5 LOITER、9 LAND——同樣的編號在 Plane 的表是 MANUAL / FBWA / MODE9
CT_MODES = ((CT_ARM, 0), (30.0, 5), (CT_DESCEND - 4.0, 9))


def make_copter_flight(path: Path, *, fws: str = "ArduCopter V4.6.1 (57591cb8)", git: int = 0x57591CB8, frame_class: int = 2, frame_type: int = 1,
                       arm: bool = True, ev_arm: bool = True, ev_flight: bool = True, flight: bool = True, ang: bool = False, crt_fmtu: bool = True,
                       land_ev_delay_s: float = 0.0, idle_thr: float = 0.0, rate_hz: float = 200.0, volt: float = 48.0,
                       include: set[str] | None = None, motor_us: tuple[int, ...] | None = None) -> Path:
    """合成一個**多旋翼**（ArduCopter 4.6.1 風格，hexa X）架次。

    ``arm``：寫 ARM 訊息；``ev_arm``：寫 EV 10 / 11（解鎖 / 上鎖）；``ev_flight``：寫 EV 28 / 17 / 18（起降）——都關掉就是『沒有任何解鎖 / 起降證據』的 log；
    ``flight=False``：沒有起飛（地面解鎖，油門 ``idle_thr``，高度 0）；``ang``：另寫 ANG（全速率姿態）；``crt_fmtu=False``：CTUN 沒有 FMTU（舊韌體，單位未知）；
    ``land_ev_delay_s``：落地偵測太晚（EV 17 / 18 延後這麼多秒，油門仍在 ``CT_LAND`` 歸零）——模擬『FC 沒認出落地』的 log 124 飛行 2。
    ``include`` 給了就只寫那些 message（測缺資料的處理；VER / MSG / PARM 以外都可以拿掉）。
    ``motor_us``：Motor1–6 的 RCOU 輸出（µs；預設 ``1450 + 15 * i``）——讓 balance 的分群有已知的答案。
    """
    w = DFWriter(COPTER_DEFS, no_fmtu=frozenset() if crt_fmtu else frozenset({"CTUN"}))

    def want(n: str) -> bool:
        return include is None or n in include

    if want("VER"):
        w.write("VER", 1.0, BT=0, Maj=4, Min=6, Pat=1, FWT=0, GH=git, FWS=fws, BU=2)
    if want("MSG"):
        w.write("MSG", 1.0, Message=fws)
        w.write("MSG", 1.1, Message="Frame: HEXA/X")
    if want("PARM"):
        for name, val in (("ATC_RAT_RLL_P", 0.135), ("ATC_RAT_PIT_P", 0.135), ("ATC_RAT_YAW_P", 0.18), ("ATC_ANG_YAW_P", 4.5), ("MOT_THST_HOVER", 0.14),
                          ("FRAME_CLASS", frame_class), ("FRAME_TYPE", frame_type), ("MOT_PWM_MIN", 1000), ("MOT_PWM_MAX", 2000), ("LOG_BITMASK", 176126)):
            w.write("PARM", 2.0, Name=name, Value=val, Default=0)
        for n, fn in zip(range(1, 7), range(33, 39), strict=True):          # Motor1–6 在 SERVO1–6（hexa）
            w.write("PARM", 2.0, Name=f"SERVO{n}_FUNCTION", Value=fn, Default=0)
    t_end = CT_DISARM
    t_land_ev = CT_LAND + land_ev_delay_s
    if want("ARM") and arm:
        w.write("ARM", CT_ARM, ArmState=1)
        w.write("ARM", t_end, ArmState=0)
    if want("EV"):
        if ev_arm:
            w.write("EV", CT_ARM, Id=10)
            w.write("EV", t_end, Id=11)
        if ev_flight and flight:
            w.write("EV", CT_TAKEOFF, Id=28)
            w.write("EV", t_land_ev, Id=17)
            w.write("EV", t_land_ev + 0.8, Id=18)
    if want("MODE"):
        for tm, num in CT_MODES:
            w.write("MODE", tm, Mode=num, ModeNum=num, Rsn=1)

    def roll_des(tt: float) -> float:
        a, b, amp, f = ROLL_SINE
        return amp * math.sin(2 * math.pi * f * (tt - a)) if a <= tt <= b else 0.0

    def pitch_des(tt: float) -> float:
        v = 0.0
        for ts, nv in PITCH_STEPS:
            if tt >= ts:
                v = nv
        return v

    def pitch_act(tt: float) -> float:
        y, prev = 0.0, 0.0
        for ts, nv in PITCH_STEPS:
            y += (nv - prev) * second_order_step(tt - ts, ZETA, WN)
            prev = nv
        return y

    def alt(tt: float) -> float:
        if not flight or tt < CT_TAKEOFF or tt >= CT_LAND:
            return 0.0
        if tt < CT_CLIMB_END:
            return CT_ALT_M * (tt - CT_TAKEOFF) / (CT_CLIMB_END - CT_TAKEOFF)
        if tt < CT_DESCEND:
            return CT_ALT_M
        return CT_ALT_M * (1.0 - (tt - CT_DESCEND) / (CT_LAND - CT_DESCEND))

    def crt_raw(tt: float) -> int:
        if not flight or tt < CT_TAKEOFF or tt >= CT_LAND:
            return 0
        if tt < CT_CLIMB_END:
            return CT_CLIMB_CRT_RAW
        if tt < CT_DESCEND:
            return CT_HOVER_CRT_RAW
        return CT_DESCEND_CRT_RAW

    def thr_out(tt: float) -> float:
        return 0.15 if (flight and CT_TAKEOFF <= tt < CT_LAND) else idle_thr

    n = int((t_end - CT_ARM) * rate_hz)
    for i in range(n + 1):
        tt = CT_ARM + i / rate_hz
        small = 1.0 * math.sin(2 * math.pi * 0.3 * tt)
        rd = roll_des(tt)
        r = roll_des(tt - 0.04) if rd or roll_des(tt - 0.04) else small
        pd = pitch_des(tt)
        p = pitch_act(tt) if 45.0 <= tt <= 50.0 else small
        if want("RATE"):
            w.write("RATE", tt, RDes=rd, R=r, ROut=0.1 * rd / 40.0, PDes=pd, P=p, POut=0.05 * pd / 30.0, YDes=0.0, Y=small, YOut=0.0, ADes=0.0, A=0.0, AOut=0.4)
    t = CT_ARM
    while t <= t_end + 1e-9:
        lim = 1 if (LIMIT_GROUND[0] <= t <= LIMIT_GROUND[1] or LIMIT_AIR[0] <= t <= LIMIT_AIR[1]) else 0
        for name in ("PIDR", "PIDP", "PIDY", "PIDA"):
            if want(name):
                w.write(name, t, Tar=0.0, Act=0.0, P=0.01, I=0.002, D=0.001, FF=0.0, Flags=lim)
        t = round(t + 0.02, 6)
    t = CT_ARM
    while t <= t_end + 1e-9:
        if want("CTUN"):
            w.write("CTUN", t, ThI=thr_out(t), ABst=0.0, ThO=thr_out(t), ThH=0.14, DAlt=alt(t), Alt=alt(t), BAlt=alt(t), DCRt=crt_raw(t), CRt=crt_raw(t))
        if want("BAT"):
            w.write("BAT", t, Inst=0, Volt=volt - (SAG[2] if SAG[0] <= t <= SAG[1] else 0.0), Curr=30.0)
        t = round(t + 0.1, 6)
    t = CT_ARM
    while t <= t_end + 1e-9:                                   # Copter 的 ATT 只有 10 Hz；ANG（選配）與 RATE 同速率
        if want("ATT"):
            w.write("ATT", t, DesRoll=0.0, Roll=0.5 * math.sin(t), DesPitch=0.0, Pitch=-0.5 * math.sin(t), DesYaw=YAW_START_DEG,
                    Yaw=(YAW_START_DEG + YAW_DRIFT_DPS * (t - CT_ARM)) % 360.0)
        if want("RCOU"):
            w.write("RCOU", t, **{f"C{1 + i}": (1450 + 15 * i if motor_us is None else motor_us[i]) for i in range(6)})
        t = round(t + 0.1, 6)
    if ang and want("ANG"):
        t = CT_ARM
        while t <= t_end + 1e-9:
            w.write("ANG", t, DesRoll=0.0, Roll=0.5 * math.sin(t), DesPitch=0.0, Pitch=-0.5 * math.sin(t), DesYaw=YAW_START_DEG,
                    Yaw=(YAW_START_DEG + YAW_DRIFT_DPS * (t - CT_ARM)) % 360.0)
            t = round(t + 0.005, 6)
    t = CT_ARM
    clip = 0
    while t <= t_end + 1e-9:
        if want("VIBE"):
            if t >= CLIP_AT and clip == 0:
                clip = 1
            w.write("VIBE", t, IMU=0, VibeX=5.0, VibeY=5.0, VibeZ=8.0, Clip=clip)
        if want("XKF4"):
            w.write("XKF4", t, C=0, SV=(EKF_SPIKE[2] if EKF_SPIKE[0] <= t <= EKF_SPIKE[1] else 0.2), SP=0.2, SH=0.2, SM=0.2)
        t = round(t + 0.04, 6)
    return w.save(path)
