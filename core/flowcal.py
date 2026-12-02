"""光流校準回放:從 log 重算 FLOW_ORIENT_YAW、FLOW_FXSCALER、FLOW_FYSCALER(HereFlow / DroneCAN 為主)。

做法(全部離線、只讀 log):
 1. **還原原始讀值**:log 的 OF.flowX/Y 是飛控套過「當時」FLOW_* 參數後的值
    (HereFlow:先乘 1 + 0.001·FLOW_FxSCALER(感測器座標),再轉 FLOW_ORIENT_YAW 到機體座標;
    OF.bodyX/Y 是 HereFlow 自己的陀螺儀,同樣轉過 yaw、不乘尺度)。逐筆套用當時的參數值反推
    感測器原始讀值 —— 飛行中改過參數(例如做過內建校準)也不會算錯。
 2. **真值**:飛控 IMU 陀螺儀(IMU.GyrX/Y,在光流積分區間內平均)+ 參考速度(GPS / VIO / EKF)
    與測距算出的視線角速率 LOS。依 EKF3 的慣例(AP_NavEKF3_OptFlowFusion):
        losPred = (v_y / range, −v_x / range)、創新值 = losPred + flow − body
    所以「正確的」光流應滿足 flow = body − LOS。
 3. **擬合**:S·f_raw ≈ R(−ψ)·(gyro − LOS),對 ψ(安裝角)做全域搜尋,每個 ψ 的兩軸尺度有閉式解
    (只需要幾個加總量),再用時間分塊估計不確定度。HereFlow 另外用 OF.body vs IMU.Gyr
    獨立估一次安裝角當交叉驗證,並由互相關估出光流相對 IMU 的延遲(對應 EK3_FLOW_DELAY)。
 4. **飛控內建校準(OFCA)回放**:log 有 OFCA 樣本(RCx_OPTION = 158 執行過)時,用和
    AP_OpticalFlow_Calibrator 相同的演算法重算每一次校準的 scalar / fitness / 新參數。
 5. **what-if 回放**:任意給一組 FLOW_* 值,重算光流、EKF 創新值與光流推算速度,和參考速度比較。

本模組不依賴 Qt。
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import ekfsrc
from .types import LogData

# ---------------- 常數(與 ArduPilot 原始碼一致) ----------------

FLOW_TYPES = {0: "未啟用", 1: "PX4Flow", 2: "Pixart", 3: "Bebop", 4: "CXOF", 5: "MAVLink",
              6: "DroneCAN(HereFlow)", 7: "MSP", 8: "UPFLOW", 10: "SITL"}
# body rate 來自感測器自己的陀螺儀(且同樣轉過 FLOW_ORIENT_YAW)的驅動;其他驅動的 body rate = 飛控 AHRS 陀螺儀
SENSOR_GYRO_TYPES = {1, 6}

# AP_OpticalFlow_Calibrator
CAL_YAW_MAX = math.radians(20.0)
CAL_RP_MIN = math.radians(20.0)
CAL_SCALE_MIN, CAL_SCALE_MAX = 0.20, 4.0
CAL_FITNESS_THRESH = 0.5
CAL_MAX_SAMPLES = 50

SCALER_LIMIT = 800                  # FLOW_FxSCALER 範圍 −800 ~ +800
REF_CHOICES = [("auto", "自動"), ("GPS", "GPS 速度"), ("VISV", "VIO 速度(VISV)"),
               ("VISP", "VIO 位置微分(VISP)"), ("XKF1", "EKF 速度(XKF1)"), ("none", "不用(只看旋轉)")]
REF_LABEL = dict(REF_CHOICES)

# Copter LOG_BITMASK
_LOG_BIT_OPTFLOW = 11
_LOG_BIT_IMU = 7

LEVEL_OK, LEVEL_INFO, LEVEL_WARN, LEVEL_BAD = "ok", "info", "warn", "bad"


# ---------------- 資料模型 ----------------

@dataclass
class FlowParams:
    yaw_cd: float = 0.0             # FLOW_ORIENT_YAW(centi-degree)
    fx: float = 0.0                 # FLOW_FXSCALER(千分之一)
    fy: float = 0.0                 # FLOW_FYSCALER

    @property
    def yaw_deg(self) -> float:
        return self.yaw_cd / 100.0

    @property
    def kx(self) -> float:
        return 1.0 + 0.001 * self.fx

    @property
    def ky(self) -> float:
        return 1.0 + 0.001 * self.fy

    def as_dict(self) -> dict[str, float]:
        return {"FLOW_ORIENT_YAW": self.yaw_cd, "FLOW_FXSCALER": self.fx, "FLOW_FYSCALER": self.fy}


@dataclass
class Check:
    key: str                        # 參數或項目
    value: str                      # 目前值(顯示用)
    text: str                       # 說明 / 判讀
    level: str = LEVEL_INFO


@dataclass
class OfcaAxis:
    n: int
    scalar: float                   # 演算法算出的 scalar(未判斷成敗)
    fitness: float                  # 新 scalar 的均方殘差
    fitness_orig: float             # scalar = 1 的均方殘差
    ok: bool
    reason: str
    old_param: float                # 校準當時的 FLOW_FxSCALER
    new_param: int | None           # 成功時飛控會存的值


@dataclass
class OfcaRun:
    t0: float
    t1: float
    axes: list[OfcaAxis]            # [x, y]
    msgs: list[tuple[float, str]]   # 期間的 FlowCal: 訊息
    logged_fx: int | None = None    # 「FlowCal: FLOW_FXSCALER=…」回報的值
    logged_fy: int | None = None
    yaw_cd: float = 0.0             # 校準當時的 FLOW_ORIENT_YAW
    samples: dict = field(default_factory=dict)   # 軸 → (FRate, BRate, LPred) 陣列

    @property
    def ok(self) -> bool:
        return all(a.ok for a in self.axes)


@dataclass
class YawGyro:
    """OF.body(HereFlow 陀螺儀)對飛控 IMU 陀螺儀:安裝角、陀螺儀增益、吻合度。"""
    yaw_deg: float
    gain: float
    r2: float
    n: int


@dataclass
class Fit:
    yaw_deg: float                  # 最佳安裝角
    sx: float                       # 感測器 X 軸總尺度(1 + 0.001·FXSCALER)
    sy: float
    yaw_std: float                  # 分塊估計的標準誤(度);NaN = 算不出
    sx_std: float
    sy_std: float
    r2: float                       # 1 − 殘差 / 目標總變異
    rms_resid: float                # rad/s
    n: int
    exc_x: float                    # 感測器 X 軸目標訊號 RMS(rad/s)= 激勵量
    exc_y: float
    exc_rot: float                  # 旋轉激勵 RMS(|gyro_xy|)
    exc_los: float                  # 平移激勵 RMS(|LOS|)
    curve_yaw: np.ndarray           # 殘差隨安裝角(畫圖用)
    curve_j: np.ndarray
    blocks: list[tuple[float, float, float]]   # 每塊 (yaw, sx, sy)
    mirrored: str = ""              # 某一軸方向相反時的說明


@dataclass
class ReplayStats:
    innov_rms: tuple[float, float]  # EKF 創新值 RMS(機體 X / Y,rad/s)
    vel_rms: tuple[float, float]    # 光流推算速度 − 參考速度 RMS(m/s;沒有參考時 NaN)
    gate_frac: float                # |創新| 超過 EK3_FLOW_I_GATE × EK3_FLOW_M_NSE 的比例(近似)


@dataclass
class Replay:
    params: FlowParams
    flow: np.ndarray                # N×2 機體座標(套用 params 後)
    body: np.ndarray                # N×2
    innov: np.ndarray               # N×2 losPred + flow − body
    vel: np.ndarray                 # N×2 光流推算的機體速度(m/s)
    stats: ReplayStats


@dataclass
class FlowData:
    """OF 取樣時刻上的對齊資料(整份 log;mask 標出用於擬合的樣本)。"""
    t: np.ndarray
    qual: np.ndarray
    flow_log: np.ndarray            # N×2 log 的 OF.flowX/Y
    body_log: np.ndarray            # N×2 OF.bodyX/Y
    yaw0: np.ndarray                # 每筆當時的 FLOW_ORIENT_YAW(rad)
    kx0: np.ndarray                 # 每筆當時的 1 + 0.001·FXSCALER
    ky0: np.ndarray
    flow_raw: np.ndarray            # N×2 感測器原始讀值(rad/s,未乘尺度、感測器座標)
    body_s: np.ndarray              # N×2 感測器座標的 body rate(sensor gyro)或機體座標(AHRS gyro)
    gyro: np.ndarray                # N×3 IMU 陀螺儀(光流積分區間平均,rad/s)
    rng: np.ndarray                 # 測距(m,沿機體 Z);NaN = 無效
    los: np.ndarray                 # N×2 losPred(rad/s);NaN = 沒有參考速度
    vref: np.ndarray                # N×2 參考速度(機體 X 前 / Y 右,含光流位置偏移的旋轉項)
    mask: np.ndarray                # 用於擬合
    mask_rot: np.ndarray            # 用於「只看旋轉」/ 延遲估計(不需要參考速度)
    dt: np.ndarray                  # 每筆積分區間(s)


@dataclass
class FlowCalResult:
    ok: bool
    message: str = ""
    t0: float = 0.0
    t1: float = 0.0
    flow_type: int | None = None
    sensor_name: str = ""
    body_from_sensor: bool = True
    gyro_name: str = ""
    range_name: str = ""
    ref: str = "none"               # 實際使用的參考
    ref_name: str = ""
    current: FlowParams = field(default_factory=FlowParams)
    params_varied: bool = False     # 分析區間內 FLOW_* 有改變
    lag_flow: float = float("nan")  # 光流相對 IMU 的延遲(s)
    lag_flow_r2: float = float("nan")
    lag_body: float = float("nan")
    lag_ref: float = float("nan")   # 參考速度的延遲(s)
    lag_ref_r2: float = float("nan")
    flow_delay_ms: float = 10.0     # EK3_FLOW_DELAY 目前值
    yaw_gyro: YawGyro | None = None
    fit: Fit | None = None
    suggested: FlowParams | None = None
    suggest_delay_ms: int | None = None
    confidence: str = ""
    verdicts: dict[str, str] = field(default_factory=dict)   # 參數 → 說明
    ap_emul: list[OfcaAxis] = field(default_factory=list)    # 以相同演算法跑分析區間的全部樣本
    ofca: list[OfcaRun] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    data: FlowData | None = None
    replay_cur: Replay | None = None
    replay_new: Replay | None = None
    noise: float = 0.25             # EK3_FLOW_M_NSE
    gate: float = 3.0               # EK3_FLOW_I_GATE / 100


# ---------------- 小工具 ----------------

def _rot(v: np.ndarray, ang) -> np.ndarray:
    """Vector2f::rotate:x' = x·cos − y·sin、y' = x·sin + y·cos(ang 可為逐筆陣列)。"""
    c, s = np.cos(ang), np.sin(ang)
    return np.column_stack([c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]])


def wrap_180(deg: float) -> float:
    d = (deg + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def yaw_deg_to_cd(deg: float) -> int:
    """安裝角(度)→ FLOW_ORIENT_YAW:取到 10 cdeg(參數的 Increment),範圍 −17999 ~ 18000。"""
    cd = int(round(wrap_180(deg) * 10.0)) * 10
    if cd <= -18000:
        cd += 36000
    return cd


def scale_to_param(s: float) -> int:
    return int(round((s - 1.0) * 1000.0))


def _params(logdata: LogData) -> dict[str, float]:
    if logdata.index is None:
        return {}
    try:
        return logdata.index.param_values()
    except Exception:  # noqa: BLE001
        return {}


def param_at(index, name: str, t: np.ndarray, default: float) -> np.ndarray:
    """參數在各時刻的值(依 PARM 變更紀錄;第一筆之前用第一筆的值)。"""
    t = np.asarray(t, dtype=float)
    hist = index.param_history(name) if index is not None else []
    if not hist:
        return np.full(t.shape, float(default))
    ht = np.array([h[0] for h in hist])
    hv = np.array([h[1] for h in hist])
    i = np.clip(np.searchsorted(ht, t, side="right") - 1, 0, hv.size - 1)
    return hv[i]


def _interp_gap(ts: np.ndarray, vs: np.ndarray, tq: np.ndarray, max_gap: float) -> np.ndarray:
    """線性內插;落在資料外、或跨過大於 max_gap 的空洞 → NaN。"""
    out = np.interp(tq, ts, vs)
    if ts.size < 2:
        out[:] = np.nan
        return out
    i1 = np.clip(np.searchsorted(ts, tq), 1, ts.size - 1)
    gap = ts[i1] - ts[i1 - 1]
    bad = (tq < ts[0]) | (tq > ts[-1]) | (gap > max_gap)
    out[bad] = np.nan
    return out


def _box_avg(ts: np.ndarray, vs: np.ndarray, t_end: np.ndarray, dt: np.ndarray,
             max_gap: float = 0.05) -> np.ndarray:
    """vs 在 [t_end − dt, t_end] 的平均(梯形累積積分相減);資料不足 → NaN。"""
    if ts.size < 2:
        return np.full(t_end.shape, np.nan)
    c = np.concatenate([[0.0], np.cumsum(0.5 * (vs[1:] + vs[:-1]) * np.diff(ts))])
    a = t_end - dt
    out = (np.interp(t_end, ts, c) - np.interp(a, ts, c)) / dt
    i1 = np.clip(np.searchsorted(ts, t_end), 1, ts.size - 1)
    i0 = np.clip(np.searchsorted(ts, a), 1, ts.size - 1)
    gap = np.maximum(ts[i1] - ts[i1 - 1], ts[i0] - ts[i0 - 1])
    out[(a < ts[0]) | (t_end > ts[-1]) | (gap > max_gap)] = np.nan
    return out


def _cfit(zb: np.ndarray, zg: np.ndarray) -> tuple[complex, float]:
    """複數最小平方 zg ≈ c·zb(旋轉 + 尺度);回傳 (c, R²)。"""
    num = np.sum(zg * np.conj(zb))
    db = float(np.sum(np.abs(zb) ** 2))
    dg = float(np.sum(np.abs(zg) ** 2))
    if db <= 0 or dg <= 0:
        return complex(np.nan, np.nan), float("nan")
    return num / db, float(abs(num) ** 2 / (db * dg))


def _body_from_ned(v: np.ndarray, roll: np.ndarray, pitch: np.ndarray, yaw: np.ndarray) -> np.ndarray:
    """NED 速度 → 機體座標(ZYX 尤拉角,弧度)。回傳 N×3。"""
    cr, sr = np.cos(roll), np.sin(roll)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cy, sy = np.cos(yaw), np.sin(yaw)
    vn, ve, vd = v[:, 0], v[:, 1], v[:, 2]
    bx = cp * cy * vn + cp * sy * ve - sp * vd
    by = (sr * sp * cy - cr * sy) * vn + (sr * sp * sy + cr * cy) * ve + sr * cp * vd
    bz = (cr * sp * cy + sr * sy) * vn + (cr * sp * sy - sr * cy) * ve + cr * cp * vd
    return np.column_stack([bx, by, bz])


def _series(idx, key: str):
    if idx is None or not idx.has(key):
        return None
    s = idx.series(key)
    if s is None or not len(s[0]):
        return None
    return s


# ---------------- 讀資料 ----------------

def _gyro_source(idx):
    """IMU 陀螺儀(rad/s):IMU(最小 instance)→ 退而求其次 RATE(deg/s,AHRS 已濾波)。"""
    for name in ("IMU", "IMU[0]"):
        sx, sy, sz = (_series(idx, f"{name}.Gyr{a}") for a in "XYZ")
        if sx is not None and sy is not None:
            z = sz[1] if sz is not None and sz[0].size == sx[0].size else np.zeros_like(sx[1])
            return sx[0], np.column_stack([sx[1], sy[1], z]), "IMU.GyrX/Y/Z"
    r, p, y = (_series(idx, f"RATE.{a}") for a in ("R", "P", "Y"))
    if r is not None and p is not None:
        z = y[1] if y is not None and y[0].size == r[0].size else np.zeros_like(r[1])
        return r[0], np.radians(np.column_stack([r[1], p[1], z])), "RATE.R/P/Y(AHRS)"
    return None


def _range_source(idx, pv: dict, t: np.ndarray):
    """測距(m,沿機體 Z)內插到 t:找朝下(Orient 25)的 RFND instance;沒有就用 XKF5.HAGL / cos(傾角)。"""
    msgs = idx.messages() if idx is not None else {}
    info = msgs.get("RFND")
    if info is not None:
        insts = info.instances or [None]
        pick = None
        for i in insts:
            tbl = idx.table("RFND", i)
            if tbl is None or "Dist" not in tbl:
                continue
            if "Orient" in tbl and tbl["Orient"].size and np.median(tbl["Orient"]) != 25:
                continue
            pick = (i, tbl)
            break
        if pick is None:
            i = insts[0]
            tbl = idx.table("RFND", i)
            if tbl is not None and "Dist" in tbl:
                pick = (i, tbl)
        if pick is not None:
            i, tbl = pick
            ts, d = np.asarray(tbl["t"], float), np.asarray(tbl["Dist"], float).copy()
            if "Stat" in tbl:
                d[np.asarray(tbl["Stat"]) != 4] = np.nan    # 4 = Good
            r = _interp_gap(ts, np.nan_to_num(d, nan=-1.0), t, 0.5)
            r[r <= 0] = np.nan
            lab = "RFND" + (f"[{i}]" if i is not None else "") + ".Dist"
            return r, lab
    s = _series(idx, "XKF5.HAGL")
    if s is not None:
        return _interp_gap(s[0], s[1], t, 0.5), "XKF5.HAGL(EKF 地面高度)"
    return None, ""


def _rng_limits(pv: dict) -> tuple[float, float]:
    """朝下測距的有效範圍(m):RNGFNDn_MIN/MAX(4.6+,公尺)或 RNGFNDn_MIN_CM/MAX_CM。"""
    for n in range(1, 11):
        p = f"RNGFND{n}_"
        if pv.get(p + "TYPE", 0) and int(pv.get(p + "ORIENT", 25)) == 25:
            if p + "MAX" in pv:
                return float(pv.get(p + "MIN", 0.2)), float(pv[p + "MAX"])
            if p + "MAX_CM" in pv:
                return float(pv.get(p + "MIN_CM", 20)) / 100.0, float(pv[p + "MAX_CM"]) / 100.0
    return 0.05, 40.0


def _ref_velocity(logdata: LogData, kind: str):
    """參考速度 → (t, N×3 NED, 名稱, 預設延遲 s, 航向來源);沒有 → None。"""
    idx = logdata.index
    pv = _params(logdata)
    if kind == "GPS":
        spd, crs = _series(idx, "GPS.Spd"), _series(idx, "GPS.GCrs")
        if spd is None or crs is None:
            return None
        vz = _series(idx, "GPS.VZ")
        st = _series(idx, "GPS.Status")
        t = spd[0]
        ok = np.ones(t.size, bool) if st is None else st[1] >= 3
        c = np.radians(crs[1])
        v = np.column_stack([spd[1] * np.cos(c), spd[1] * np.sin(c),
                             vz[1] if vz is not None and vz[0].size == t.size else np.zeros(t.size)])
        if ok.sum() < 10:
            return None
        lag = float(pv.get("GPS_DELAY_MS", 0) or 0) / 1000.0 or 0.2
        return t[ok], v[ok], "GPS.Spd / GCrs / VZ", lag, "ATT"
    if kind == "VISV":
        vx, vy, vz = (_series(idx, f"VISV.V{a}") for a in "XYZ")
        if vx is None or vy is None:
            return None
        z = vz[1] if vz is not None else np.zeros_like(vx[1])
        lag = float(pv.get("VISO_DELAY_MS", 0) or 0) / 1000.0
        return vx[0], np.column_stack([vx[1], vy[1], z]), "VISV.VX / VY / VZ", lag, "ATT"
    if kind == "VISP":
        px, py, pz = (_series(idx, f"VISP.P{a}") for a in "XYZ")
        if px is None or py is None or px[0].size < 10:
            return None
        t = px[0]
        p = np.column_stack([px[1], py[1], pz[1] if pz is not None else np.zeros_like(px[1])])
        keep = np.concatenate([[True], np.diff(t) > 1e-4])
        t, p = t[keep], p[keep]
        v = np.gradient(p, t, axis=0)
        k = 5
        ker = np.ones(k) / k
        v = np.column_stack([np.convolve(v[:, i], ker, mode="same") for i in range(3)])
        lag = float(pv.get("VISO_DELAY_MS", 0) or 0) / 1000.0
        return t, v, "VISP 位置微分", lag, "ATT"
    if kind == "XKF1":
        for nm in ("XKF1", "XKF1[0]", "NKF1"):
            vn, ve, vd = (_series(idx, f"{nm}.V{a}") for a in "NED")
            if vn is not None and ve is not None:
                z = vd[1] if vd is not None else np.zeros_like(vn[1])
                return vn[0], np.column_stack([vn[1], ve[1], z]), f"{nm}.VN / VE / VD", 0.0, "ATT"
    return None


def _attitude(idx, t: np.ndarray):
    r, p, y = (_series(idx, f"ATT.{a}") for a in ("Roll", "Pitch", "Yaw"))
    if r is None or p is None or y is None:
        r, p, y = (_series(idx, f"AHR2.{a}") for a in ("Roll", "Pitch", "Yaw"))
    if r is None or p is None or y is None:
        return None
    yaw = np.unwrap(np.radians(y[1]))
    return (np.radians(_interp_gap(r[0], r[1], t, 0.5)), np.radians(_interp_gap(p[0], p[1], t, 0.5)),
            _interp_gap(y[0], yaw, t, 0.5))


# ---------------- 主要分析 ----------------

def _pick_ref(logdata: LogData, want: str, t_air: np.ndarray):
    order = [want] if want not in ("auto", None) else ["GPS", "VISV", "VISP", "XKF1"]
    for k in order:
        if k == "none":
            return None
        r = _ref_velocity(logdata, k)
        if r is None:
            continue
        if want in ("auto", None) and t_air.size:
            # 自動:參考在離地樣本的時間範圍內要有 ≥ 50 % 涵蓋
            cov = np.isfinite(_interp_gap(r[0], np.zeros(r[0].size), t_air, 1.0)).mean()
            if cov < 0.5:
                continue
        return k, r
    return None


def _lag_scan(t, dt, gyro_t, gyro_v, zb, mask, lags):
    """在 lags 中找讓 zb(複數 2D)與 IMU 陀螺儀(區間平均)最吻合的延遲。回傳 (lag, R², 曲線)。"""
    best = (float("nan"), -1.0)
    r2s = []
    for lag in lags:
        gx = _box_avg(gyro_t, gyro_v[:, 0], t - lag, dt)
        gy = _box_avg(gyro_t, gyro_v[:, 1], t - lag, dt)
        m = mask & np.isfinite(gx) & np.isfinite(gy)
        if m.sum() < 20:
            r2s.append(np.nan)
            continue
        zg = (gx[m] - gx[m].mean()) + 1j * (gy[m] - gy[m].mean())
        z = zb[m] - zb[m].mean()
        _, r2 = _cfit(z, zg)
        r2s.append(r2)
        if r2 > best[1]:
            best = (float(lag), r2)
    r2s = np.array(r2s)
    i = int(np.nanargmax(r2s)) if np.isfinite(r2s).any() else -1
    lag = best[0]
    if 0 < i < len(lags) - 1 and np.all(np.isfinite(r2s[i - 1:i + 2])):
        a, b, c = r2s[i - 1], r2s[i], r2s[i + 1]
        den = a - 2 * b + c
        if den < 0:
            lag = float(lags[i] + 0.5 * (a - c) / den * (lags[1] - lags[0]))
    return lag, best[1], r2s


def _suff(fr: np.ndarray, tg: np.ndarray) -> dict:
    """閉式擬合需要的加總量:fr = 原始光流(感測器座標)、tg = 目標(機體座標 gyro − LOS)。"""
    fx, fy, tx, ty = fr[:, 0], fr[:, 1], tg[:, 0], tg[:, 1]
    return {"A": float(fx @ fx), "B": float(fy @ fy), "Pxx": float(fx @ tx), "Pxy": float(fx @ ty),
            "Qyx": float(fy @ tx), "Qyy": float(fy @ ty), "T": float(tx @ tx + ty @ ty), "n": fr.shape[0]}


def _j_curve(S: dict, psi: np.ndarray, positive: bool = True):
    """每個安裝角 ψ 的最佳尺度與殘差:y = R(−ψ)·tg;s_x = Σfx·y_x / Σfx²。"""
    c, s = np.cos(psi), np.sin(psi)
    nx = c * S["Pxx"] + s * S["Pxy"]
    ny = -s * S["Qyx"] + c * S["Qyy"]
    sx = nx / S["A"] if S["A"] > 0 else np.full(psi.shape, np.nan)
    sy = ny / S["B"] if S["B"] > 0 else np.full(psi.shape, np.nan)
    j = S["T"] - (nx ** 2 / S["A"] if S["A"] > 0 else 0) - (ny ** 2 / S["B"] if S["B"] > 0 else 0)
    if positive:
        j = np.where((sx > 0) & (sy > 0), j, np.inf)
    return j, sx, sy


def _best_yaw(S: dict, positive: bool = True, around: float | None = None, span: float = 180.0):
    if around is None:
        g = np.radians(np.arange(-180.0, 180.0, 0.25))
    else:
        g = np.radians(np.arange(around - span, around + span + 1e-9, 0.05))
    j, sx, sy = _j_curve(S, g, positive)
    if not np.isfinite(j).any():
        return None
    i = int(np.argmin(j))
    fine = np.radians(np.degrees(g[i]) + np.arange(-0.3, 0.3001, 0.002))
    jf, sxf, syf = _j_curve(S, fine, positive)
    k = int(np.argmin(jf))
    return wrap_180(float(np.degrees(fine[k]))), float(sxf[k]), float(syf[k]), float(jf[k])


def _fit(fr: np.ndarray, tg: np.ndarray, t: np.ndarray, rot_exc: float, los_exc: float) -> Fit | None:
    S = _suff(fr, tg)
    if S["n"] < 30 or S["A"] <= 0 or S["B"] <= 0 or S["T"] <= 0:
        return None
    best = _best_yaw(S, positive=True)
    free = _best_yaw(S, positive=False)
    if best is None:
        return None
    yaw, sx, sy, j = best
    mirrored = ""
    if free is not None:
        _, fsx, fsy, fj = free
        if (fsx < 0) != (fsy < 0) and fj < 0.6 * j:
            ax = "X" if fsx < 0 else "Y"
            mirrored = (f"感測器 {ax} 軸看起來方向相反(鏡像安裝,或感測器正反面裝反)。"
                        "FLOW_ORIENT_YAW 只能轉向、修不了鏡像 —— 請先檢查安裝方向")
    grid = np.arange(-180.0, 180.0, 0.5)
    jc, _, _ = _j_curve(S, np.radians(grid), positive=True)
    # 時間分塊:估計不確定度、看各段是否一致
    blocks = []
    nb = 5
    edges = np.linspace(0, S["n"], nb + 1).astype(int)
    order = np.argsort(t)
    for a, b in zip(edges[:-1], edges[1:]):
        sel = order[a:b]
        if sel.size < 30:
            continue
        Sb = _suff(fr[sel], tg[sel])
        if Sb["A"] <= 0 or Sb["B"] <= 0:
            continue
        r = _best_yaw(Sb, positive=True, around=yaw, span=30.0)
        if r is not None:
            blocks.append((r[0], r[1], r[2]))
    if len(blocks) >= 3:
        by = np.array([wrap_180(b[0] - yaw) for b in blocks])
        k = math.sqrt(len(blocks))
        ystd = float(np.std(by, ddof=1) / k)
        xstd = float(np.std([b[1] for b in blocks], ddof=1) / k)
        ysd = float(np.std([b[2] for b in blocks], ddof=1) / k)
    else:
        ystd = xstd = ysd = float("nan")
    n = S["n"]
    rot_t = _rot(tg, -math.radians(yaw))
    return Fit(yaw, sx, sy, ystd, xstd, ysd, 1.0 - j / S["T"], math.sqrt(max(j, 0.0) / (2 * n)), n,
               float(np.sqrt(np.mean(rot_t[:, 0] ** 2))), float(np.sqrt(np.mean(rot_t[:, 1] ** 2))),
               rot_exc, los_exc, grid, jc, blocks, mirrored)


def ap_calibrate(frate: np.ndarray, brate: np.ndarray, lpred: np.ndarray, old_param: float) -> OfcaAxis:
    """AP_OpticalFlow_Calibrator::calc_scalars 的同一套算法(單軸)。

    樣本是 EKF 的 getOptFlowSample:frate = −OF.flow(EKF 的正負號慣例)、brate = OF.body − 陀螺偏差、
    lpred = EKF 預測的 LOS。殘差 = brate + frate·s − lpred。
    """
    fr, br, lp = (np.asarray(a, float) for a in (frate, brate, lpred))
    n = fr.size
    if n == 0:
        return OfcaAxis(0, float("nan"), float("nan"), float("nan"), False, "沒有樣本", old_param, None)

    def msr(s):
        return float(np.mean((br + fr * s - lp) ** 2))

    res1 = np.abs(br + fr - lp)
    tot = float(res1.sum())
    if tot == 0:
        return OfcaAxis(n, 1.0, 0.0, 0.0, True, "完全吻合(scalar 1.0)", old_param, int(old_param))
    nz = fr != 0
    best = np.where(nz, (lp - br) / np.where(nz, fr, 1.0), 0.0)
    scalar = float(np.sum(best * res1 / tot))
    fit_new, fit_orig = msr(scalar), msr(1.0)
    new = int(math.trunc(((1.0 + old_param * 0.001) * scalar - 1.0) * 1000.0))
    if scalar < CAL_SCALE_MIN:
        return OfcaAxis(n, scalar, fit_new, fit_orig, False, f"scalar {scalar:.3f} 太小(< {CAL_SCALE_MIN})",
                        old_param, None)
    if scalar > CAL_SCALE_MAX:
        return OfcaAxis(n, scalar, fit_new, fit_orig, False, f"scalar {scalar:.3f} 太大(> {CAL_SCALE_MAX})",
                        old_param, None)
    if fit_new > CAL_FITNESS_THRESH:
        return OfcaAxis(n, scalar, fit_new, fit_orig, False,
                        f"fitness {fit_new:.3f} 太差(> {CAL_FITNESS_THRESH})", old_param, None)
    if fit_new <= fit_orig:
        return OfcaAxis(n, scalar, fit_new, fit_orig, True, f"scalar {scalar:.3f}、fit {fit_new:.3f}",
                        old_param, new)
    return OfcaAxis(n, scalar, fit_new, fit_orig, False,
                    f"沒有比 1.0 更好的 scalar(fit {fit_new:.3f} > 原本 {fit_orig:.3f})", old_param, None)


_RE_RESULT = re.compile(r"FLOW_FXSCALER=(-?\d+),\s*FLOW_FYSCALER=(-?\d+)")


def ofca_runs(logdata: LogData) -> list[OfcaRun]:
    """log 裡的飛控內建光流校準(OFCA 樣本 + FlowCal: 訊息),逐次用相同演算法重算。"""
    idx = logdata.index
    if idx is None or not idx.has("OFCA"):
        return []
    tbl = idx.table("OFCA")
    if tbl is None or not tbl["t"].size or not all(k in tbl for k in ("Axis", "Num", "FRate", "BRate", "LPred")):
        return []
    t = np.asarray(tbl["t"], float)
    ax = np.asarray(tbl["Axis"]).astype(int)
    num = np.asarray(tbl["Num"]).astype(int)
    fr, br, lp = (np.asarray(tbl[k], float) for k in ("FRate", "BRate", "LPred"))
    # 每次校準:某軸的 Num 回到 0(而該軸在這一次已經有樣本)就是新的一次
    run_id = np.zeros(t.size, int)
    cur, seen = 0, {0: False, 1: False}
    last_t = -1e18
    for i in range(t.size):
        a = ax[i]
        if (num[i] == 0 and seen.get(a, False)) or t[i] - last_t > 130.0 and i > 0:
            cur += 1
            seen = {0: False, 1: False}
        seen[a] = True
        run_id[i] = cur
        last_t = t[i]
    msgs = [(m.t, m.text) for m in idx.log_messages() if getattr(m, "kind", "") == "msg"
            and "FlowCal" in m.text] if hasattr(idx, "log_messages") else []
    runs = []
    nruns = int(run_id.max()) + 1
    for r in range(nruns):
        sel = run_id == r
        t0, t1 = float(t[sel].min()), float(t[sel].max())
        nxt = float(t[run_id == r + 1].min()) if r + 1 < nruns else float("inf")
        win = [(mt, tx) for mt, tx in msgs if t0 - 130.0 <= mt <= min(t1 + 15.0, nxt)]
        yaw_cd = float(param_at(idx, "FLOW_ORIENT_YAW", np.array([t0 - 0.01]), 0.0)[0])
        axes, samples = [], {}
        for a, pname in ((0, "FLOW_FXSCALER"), (1, "FLOW_FYSCALER")):
            m = sel & (ax == a)
            old = float(param_at(idx, pname, np.array([t0 - 0.01]), 0.0)[0])
            axes.append(ap_calibrate(fr[m], br[m], lp[m], old))
            samples[a] = (fr[m], br[m], lp[m])
        run = OfcaRun(t0, t1, axes, [w for w in win if w[0] >= t0 - 130.0], yaw_cd=yaw_cd, samples=samples)
        for _, tx in win:
            mm = _RE_RESULT.search(tx)
            if mm:
                run.logged_fx, run.logged_fy = int(mm.group(1)), int(mm.group(2))
        runs.append(run)
    return runs


def load_flow_data(logdata: LogData, t0: float | None = None, t1: float | None = None,
                   ref: str = "auto") -> tuple[FlowData | None, dict]:
    """讀 OF / IMU / 測距 / 姿態 / 參考速度,對齊到 OF 時刻。第二個回傳值是中間資訊(名稱、延遲…)。"""
    idx = logdata.index
    info: dict = {"notes": []}
    of = idx.table("OF") if idx is not None and idx.has("OF") else None
    if of is None or not of["t"].size or not all(k in of for k in ("flowX", "flowY", "bodyX", "bodyY")):
        info["message"] = ("log 沒有光流資料(OF 訊息)。確認 FLOW_TYPE 已設定、感測器有接上,"
                           f"並在 LOG_BITMASK 打開 OPTFLOW(Copter bit {_LOG_BIT_OPTFLOW})")
        return None, info
    pv = _params(logdata)
    ftype = int(pv["FLOW_TYPE"]) if "FLOW_TYPE" in pv else None
    info["flow_type"] = ftype
    body_sensor = ftype in SENSOR_GYRO_TYPES if ftype is not None else True
    info["body_from_sensor"] = body_sensor

    t = np.asarray(of["t"], float)
    keep = np.concatenate([[True], np.diff(t) > 1e-4])
    t = t[keep]
    q = np.asarray(of["Qual"], float)[keep] if "Qual" in of else np.full(t.size, 255.0)
    f_log = np.column_stack([np.asarray(of["flowX"], float)[keep], np.asarray(of["flowY"], float)[keep]])
    b_log = np.column_stack([np.asarray(of["bodyX"], float)[keep], np.asarray(of["bodyY"], float)[keep]])
    n = t.size
    d = np.diff(t)
    med = float(np.median(d)) if d.size else 0.05
    dt = np.clip(np.concatenate([[med], d]), 0.005, max(0.2, 1.5 * med))
    dt = np.where(dt > 2.5 * med, med, dt)          # 資料空洞後的第一筆:積分區間仍是一般長度

    yaw0 = np.radians(param_at(idx, "FLOW_ORIENT_YAW", t, 0.0) / 100.0)
    kx0 = 1.0 + 0.001 * param_at(idx, "FLOW_FXSCALER", t, 0.0)
    ky0 = 1.0 + 0.001 * param_at(idx, "FLOW_FYSCALER", t, 0.0)
    f_raw = _rot(f_log, -yaw0)
    f_raw[:, 0] /= kx0
    f_raw[:, 1] /= ky0
    b_s = _rot(b_log, -yaw0) if body_sensor else b_log.copy()

    g = _gyro_source(idx)
    if g is None:
        info["message"] = (f"log 沒有 IMU 陀螺儀(IMU.GyrX/Y)也沒有 RATE:LOG_BITMASK 打開 IMU(Copter bit {_LOG_BIT_IMU})")
        return None, info
    g_t, g_v, info["gyro_name"] = g
    # 只留分析區間附近的陀螺儀:長 log 的 IMU 可能有上百萬筆,延遲搜尋要做上百次區間平均
    lo = (t0 if t0 is not None else float(t[0])) - 2.0
    hi = (t1 if t1 is not None else float(t[-1])) + 2.0
    sl = (g_t >= lo) & (g_t <= hi)
    g_t, g_v = g_t[sl], g_v[sl]

    rng, info["range_name"] = _range_source(idx, pv, t)
    if rng is None:
        rng = np.full(n, np.nan)
        info["notes"].append("沒有測距(RFND)也沒有 XKF5.HAGL:無法算平移造成的光流,只能看旋轉")
    rmin, rmax = _rng_limits(pv)
    info["rng_limits"] = (rmin, rmax)

    in_win = np.ones(n, bool)
    if t0 is not None:
        in_win &= t >= t0
    if t1 is not None:
        in_win &= t <= t1
    max_flow = float(pv.get("EK3_MAX_FLOW", 2.5))
    rng_ok = np.isfinite(rng) & (rng >= max(0.3, rmin)) & (rng <= 0.95 * rmax)
    base = (in_win & (q > 0) & (np.hypot(f_log[:, 0], f_log[:, 1]) < min(max_flow, 4.2))
            & (np.hypot(b_log[:, 0], b_log[:, 1]) < 4.2) & rng_ok)
    info["n_window"] = int(in_win.sum())
    info["n_air"] = int(base.sum())

    # --- 延遲:光流 / body 相對 IMU(只用旋轉明顯的樣本;平移造成的光流當成雜訊) ---
    lags = np.arange(-0.04, 0.3001, 0.005)
    g_xy_now = np.column_stack([_box_avg(g_t, g_v[:, i], t, dt) for i in range(3)])
    rot_mask = base & (np.abs(g_xy_now[:, 2]) < CAL_YAW_MAX) & (np.hypot(g_xy_now[:, 0], g_xy_now[:, 1]) > 0.15)
    if rot_mask.sum() < 40:
        rot_mask = base & (np.abs(np.nan_to_num(g_xy_now[:, 2])) < CAL_YAW_MAX)
    lag_f, r2_f, _ = _lag_scan(t, dt, g_t, g_v, f_log[:, 0] + 1j * f_log[:, 1], rot_mask, lags)
    lag_b, r2_b = float("nan"), float("nan")
    if body_sensor:
        lag_b, r2_b, _ = _lag_scan(t, dt, g_t, g_v, b_log[:, 0] + 1j * b_log[:, 1], rot_mask, lags)
    lag = lag_f if np.isfinite(lag_f) and r2_f > 0.3 else (lag_b if np.isfinite(lag_b) and r2_b > 0.3 else 0.01)
    info.update(lag_flow=lag_f, lag_flow_r2=r2_f, lag_body=lag_b, lag_body_r2=r2_b, lag_used=lag)
    gyro = np.column_stack([_box_avg(g_t, g_v[:, i], t - lag, dt) for i in range(3)])

    # --- 姿態、參考速度、LOS ---
    att = _attitude(idx, t - lag - dt / 2)
    los = np.full((n, 2), np.nan)
    vref = np.full((n, 2), np.nan)
    pick = _pick_ref(logdata, ref, t[base])
    info["ref"], info["ref_name"] = "none", REF_LABEL["none"]
    if ref not in ("auto", "none", None) and pick is None:
        info["notes"].append(f"選擇的參考「{REF_LABEL.get(ref, ref)}」這份 log 沒有,改用「只看旋轉」")
    if pick is not None and att is None:
        info["notes"].append("沒有 ATT / AHR2 姿態:無法把參考速度轉到機體座標,改用「只看旋轉」")
        pick = None
    if pick is not None:
        kind, (rt, rv, rname, rlag0, _) = pick
        offs = np.array([pv.get("FLOW_POS_X", 0.0), pv.get("FLOW_POS_Y", 0.0), pv.get("FLOW_POS_Z", 0.0)], float)

        def los_at(rlag):
            # 參考速度在 tr 回報的是 tr − rlag 時刻的速度:要取光流區間中點 τ 的速度 → 讀 τ + rlag
            tm = t - lag - dt / 2 + rlag
            v = np.column_stack([_interp_gap(rt, rv[:, i], tm, 1.0) for i in range(3)])
            vb = _body_from_ned(v, *att)
            w = gyro
            rel_x = vb[:, 0] + (w[:, 1] * offs[2] - w[:, 2] * offs[1])
            rel_y = vb[:, 1] + (w[:, 2] * offs[0] - w[:, 0] * offs[2])
            return np.column_stack([rel_y / rng, -rel_x / rng]), np.column_stack([rel_x, rel_y])

        # 參考速度的延遲:flow − gyro ≈ −LOS,用旋轉 + 尺度不變的複數擬合找最吻合的延遲
        zt = (gyro[:, 0] - f_log[:, 0]) + 1j * (gyro[:, 1] - f_log[:, 1])
        best_lag, best_r2, curve = rlag0, -1.0, []
        for rl in np.arange(0.0, 0.6001, 0.02):
            L, _ = los_at(rl)
            m = base & np.isfinite(L).all(axis=1) & np.isfinite(zt)
            if m.sum() < 40:
                curve.append(np.nan)
                continue
            _, r2 = _cfit(L[m, 0] + 1j * L[m, 1], zt[m])
            curve.append(r2)
            if r2 > best_r2:
                best_lag, best_r2 = float(rl), r2
        exc = los_at(best_lag)[0]
        mm = base & np.isfinite(exc).all(axis=1)
        los_rms = float(np.sqrt(np.mean(np.sum(exc[mm] ** 2, axis=1)))) if mm.any() else 0.0
        if best_r2 < 0.3 or los_rms < 0.05:
            best_lag = rlag0                        # 平移太少,延遲判不出來:用預設值
        info.update(lag_ref=best_lag, lag_ref_r2=best_r2)
        los, vref = los_at(best_lag)
        info["ref"], info["ref_name"] = kind, f"{REF_LABEL[kind]}({rname})"
        if kind == "XKF1":
            info["notes"].append("參考速度用 EKF(XKF1):若 EKF 正在用光流當水平速度來源,結果會被光流本身"
                                 "影響(循環論證)—— 有 GPS 或 VIO 時請改用它們")

    gz_ok = np.abs(np.nan_to_num(gyro[:, 2], nan=9.0)) < CAL_YAW_MAX
    fin = np.isfinite(gyro).all(axis=1)
    mask_rot = base & gz_ok & fin
    mask = mask_rot & np.isfinite(los).all(axis=1) if info["ref"] != "none" else mask_rot.copy()
    data = FlowData(t, q, f_log, b_log, yaw0, kx0, ky0, f_raw, b_s, gyro, rng, los, vref, mask, mask_rot, dt)
    return data, info


def replay(data: FlowData, p: FlowParams | None, body_from_sensor: bool = True,
           noise: float = 0.25, gate: float = 3.0, mask: np.ndarray | None = None) -> Replay:
    """用一組 FLOW_* 值重算光流;p = None → 逐筆用 log 當時的參數(= log 原值)。"""
    if p is None:
        flow = data.flow_log.copy()
        body = data.body_log.copy()
        p_show = FlowParams(float(np.degrees(np.median(data.yaw0)) * 100.0),
                            float((np.median(data.kx0) - 1) * 1000), float((np.median(data.ky0) - 1) * 1000))
    else:
        fr = data.flow_raw.copy()
        fr[:, 0] *= p.kx
        fr[:, 1] *= p.ky
        psi = math.radians(p.yaw_deg)
        flow = _rot(fr, psi)
        body = _rot(data.body_s, psi) if body_from_sensor else data.body_s.copy()
        p_show = p
    los = data.los if np.isfinite(data.los).any() else np.zeros_like(flow)
    innov = los + flow - body
    vel = np.column_stack([data.rng * (flow[:, 1] - body[:, 1]), data.rng * (body[:, 0] - flow[:, 0])])
    m = data.mask if mask is None else mask
    if not m.any():
        st = ReplayStats((float("nan"),) * 2, (float("nan"),) * 2, float("nan"))
    else:
        ir = tuple(float(np.sqrt(np.nanmean(innov[m, i] ** 2))) for i in range(2))
        if np.isfinite(data.vref[m]).all() and m.any():
            vr = tuple(float(np.sqrt(np.nanmean((vel[m, i] - data.vref[m, i]) ** 2))) for i in range(2))
        else:
            vr = (float("nan"),) * 2
        thr = gate * max(noise, 0.05) * math.sqrt(2.0)   # 近似:創新變異 ≈ R_LOS + 同量級的狀態不確定度
        gf = float(np.mean((np.abs(innov[m]) > thr).any(axis=1)))
        st = ReplayStats(ir, vr, gf)
    return Replay(p_show, flow, body, innov, vel, st)


def _mode(a: np.ndarray) -> float:
    v, c = np.unique(np.round(a, 6), return_counts=True)
    return float(v[np.argmax(c)])


def analyze(logdata: LogData, t0: float | None = None, t1: float | None = None,
            ref: str = "auto") -> FlowCalResult:
    """光流校準回放:建議 FLOW_ORIENT_YAW / FLOW_FXSCALER / FLOW_FYSCALER(+ EK3_FLOW_DELAY)與設定檢查。"""
    t0 = logdata.t_base if t0 is None else float(t0)
    t1 = logdata.t_last if t1 is None else float(t1)
    pv = _params(logdata)
    res = FlowCalResult(ok=False, t0=t0, t1=t1)
    res.noise = float(pv.get("EK3_FLOW_M_NSE", 0.25))
    res.gate = float(pv.get("EK3_FLOW_I_GATE", 300)) / 100.0
    res.flow_delay_ms = float(pv.get("EK3_FLOW_DELAY", 10))
    try:
        res.ofca = ofca_runs(logdata)
    except Exception as e:  # noqa: BLE001 — OFCA 解析失敗不影響主要分析
        res.notes.append(f"OFCA 校準紀錄解析失敗:{type(e).__name__}: {e}")
    data, info = load_flow_data(logdata, t0, t1, ref)
    res.flow_type = info.get("flow_type", int(pv["FLOW_TYPE"]) if "FLOW_TYPE" in pv else None)
    res.sensor_name = FLOW_TYPES.get(res.flow_type, f"類型 {res.flow_type}") if res.flow_type is not None \
        else "(log 沒有 FLOW_TYPE)"
    res.body_from_sensor = bool(info.get("body_from_sensor", True))
    res.gyro_name = info.get("gyro_name", "")
    res.range_name = info.get("range_name", "")
    res.notes += info.get("notes", [])
    res.checks = config_checks(logdata, res, data, info)
    if data is None:
        res.message = info.get("message", "沒有光流資料")
        return res
    res.data = data
    res.ref, res.ref_name = info["ref"], info["ref_name"]
    res.lag_flow, res.lag_flow_r2 = info["lag_flow"], info["lag_flow_r2"]
    res.lag_body = info["lag_body"]
    res.lag_ref, res.lag_ref_r2 = info.get("lag_ref", float("nan")), info.get("lag_ref_r2", float("nan"))
    m = data.mask
    if not m.any():
        if info.get("n_window", 0) == 0:
            res.message = "分析區間內沒有光流樣本"
        elif info.get("n_air", 0) == 0:
            res.message = ("分析區間內沒有可用的光流樣本:需要離地(測距 ≥ 0.3 m 且在有效範圍內)、"
                           "OF.Qual > 0。請把分析區間設在飛行段")
        else:
            res.message = "可用樣本都在大幅轉 yaw(> 20°/s)或缺陀螺儀資料"
        return res

    yv, xv, fv = data.yaw0[m], data.kx0[m], data.ky0[m]
    res.current = FlowParams(float(round(_mode(np.degrees(yv)) * 100.0)), float(round((_mode(xv) - 1) * 1000.0)),
                             float(round((_mode(fv) - 1) * 1000.0)))
    res.params_varied = bool(np.ptp(yv) > 1e-6 or np.ptp(xv) > 1e-9 or np.ptp(fv) > 1e-9)
    if res.params_varied:
        res.notes.append("分析區間內 FLOW_* 參數有改變(例如飛行中做過內建校準):已逐筆套用當時的參數值還原原始讀值")

    # --- HereFlow:OF.body(感測器陀螺儀)vs IMU → 安裝角 ---
    if res.body_from_sensor:
        mg = data.mask_rot & np.isfinite(data.gyro[:, :2]).all(axis=1)
        if mg.sum() >= 30:
            zb = data.body_s[mg, 0] + 1j * data.body_s[mg, 1]
            zg = data.gyro[mg, 0] + 1j * data.gyro[mg, 1]
            c, r2 = _cfit(zb - zb.mean(), zg - zg.mean())
            if np.isfinite(r2):
                res.yaw_gyro = YawGyro(wrap_180(math.degrees(np.angle(c))), float(abs(c)), r2, int(mg.sum()))

    # --- 主擬合 ---
    target = data.gyro[:, :2] - (data.los if res.ref != "none" else 0.0)
    rot_exc = float(np.sqrt(np.mean(np.sum(data.gyro[m, :2] ** 2, axis=1))))
    los_exc = float(np.sqrt(np.mean(np.sum(data.los[m] ** 2, axis=1)))) if res.ref != "none" else 0.0
    res.fit = _fit(data.flow_raw[m], target[m], data.t[m], rot_exc, los_exc)

    # --- ArduPilot 演算法(同一份樣本,機體座標、log 當時的參數) ---
    if res.ref != "none":
        L = data.los
        # 只用「當時參數 = 分析區間主要參數」的樣本(飛行中改過參數時,另一段的 log 值尺度不同)
        same = (np.isclose(data.kx0, res.current.kx) & np.isclose(data.ky0, res.current.ky)
                & np.isclose(np.degrees(data.yaw0) * 100.0, res.current.yaw_cd, atol=0.5))
        for a, pname in ((0, "fx"), (1, "fy")):
            sel = (m & same & (np.abs(data.body_log[:, a]) >= CAL_RP_MIN)
                   & (np.abs(data.flow_log[:, a]) >= CAL_RP_MIN))
            res.ap_emul.append(ap_calibrate(-data.flow_log[sel, a], data.body_log[sel, a], L[sel, a],
                                            getattr(res.current, pname)))

    _suggest(res)
    res.replay_cur = replay(data, None, res.body_from_sensor, res.noise, res.gate)
    if res.suggested is not None:
        res.replay_new = replay(data, res.suggested, res.body_from_sensor, res.noise, res.gate)
    res.checks = config_checks(logdata, res, data, info)
    res.ok = True
    return res


def _suggest(res: FlowCalResult) -> None:
    f, cur = res.fit, res.current
    v = res.verdicts
    if f is None:
        res.message = "樣本太少或沒有激勵,無法擬合"
        return
    good_exc_x, good_exc_y = f.exc_x >= 0.15, f.exc_y >= 0.15
    yg = res.yaw_gyro
    if yg is not None and yg.r2 >= 0.8 and abs(wrap_180(yg.yaw_deg - f.yaw_deg)) > 5.0:
        v["FLOW_ORIENT_YAW"] = (f"⚠ 光流擬合 {f.yaw_deg:.1f}° 與 HereFlow 陀螺儀比對 {yg.yaw_deg:.1f}° 差超過 5°"
                                "(感測器陀螺儀與光流軸不一致、或參考速度 / 測距有問題)—— 先以光流擬合為準")
    if f.mirrored:
        v["FLOW_ORIENT_YAW"] = "⚠ " + f.mirrored

    # 安裝角:差異小於 max(1°, 2σ) 視為誤差範圍內 → 維持目前值
    yaw_cd = float(yaw_deg_to_cd(f.yaw_deg))
    dd = wrap_180(f.yaw_deg - cur.yaw_deg)
    sd = f.yaw_std if np.isfinite(f.yaw_std) else 0.0
    sd_txt = f"(±{f.yaw_std:.1f}°)" if np.isfinite(f.yaw_std) else ""
    if abs(dd) < max(1.0, 2.0 * sd):
        yaw_cd = cur.yaw_cd
        v.setdefault("FLOW_ORIENT_YAW", f"差 {dd:+.1f}°{sd_txt},在誤差範圍內:維持目前值")
    else:
        v.setdefault("FLOW_ORIENT_YAW", f"安裝角差 {dd:+.1f}°{sd_txt}")

    def scaler(key, s, s_std, cur_v, exc_ok, exc, ax):
        new = scale_to_param(s)
        if res.ref == "none":
            v[key] = (f"沒有參考速度:擬合值 {new}(尺度 {s:.3f})不可靠 —— 搖擺時飛機跟著平移,會被當成旋轉而低估尺度;"
                      "維持目前值,請改用 GPS / VIO / EKF 參考")
            return cur_v
        if not exc_ok:
            v[key] = f"感測器 {ax} 軸激勵不足(RMS {exc:.2f} rad/s < 0.15):維持目前值"
            return cur_v
        if abs(new) > SCALER_LIMIT:
            v[key] = (f"⚠ 算出 {new}(尺度 {s:.3f}),超過 ±{SCALER_LIMIT}:感測器 / 鏡頭 / 測距可能有問題,"
                      "或安裝角差很多 —— 先不要改")
            return cur_v
        d = new - cur_v
        sdp = s_std * 1000.0 if np.isfinite(s_std) else 0.0
        sdt = f"(±{sdp / 10:.1f} %)" if np.isfinite(s_std) else ""
        if abs(d) < max(10.0, 2.0 * sdp):
            v[key] = f"差 {d:+.0f}(約 {d / 10:+.1f} %){sdt},在誤差範圍內:維持目前值"
            return cur_v
        v[key] = f"尺度差 {d / 10:+.1f} %{sdt}"
        return float(new)

    fx = scaler("FLOW_FXSCALER", f.sx, f.sx_std, cur.fx, good_exc_x, f.exc_x, "X")
    fy = scaler("FLOW_FYSCALER", f.sy, f.sy_std, cur.fy, good_exc_y, f.exc_y, "Y")
    res.suggested = FlowParams(yaw_cd, fx, fy)

    # 信心
    ystd = f.yaw_std if np.isfinite(f.yaw_std) else 99.0
    sstd = max(f.sx_std if np.isfinite(f.sx_std) else 1.0, f.sy_std if np.isfinite(f.sy_std) else 1.0)
    if (res.ref != "none" and f.r2 >= 0.85 and ystd <= 1.0 and sstd <= 0.015 and f.n >= 200
            and good_exc_x and good_exc_y):
        res.confidence = "高"
    elif f.r2 >= 0.6 and ystd <= 3.0 and sstd <= 0.04 and f.n >= 80:
        res.confidence = "中"
    else:
        res.confidence = "低"
    if res.ref == "none":
        res.notes.append("沒有參考速度:假設飛機沒有平移(LOS ≈ 0),只用旋轉擬合 —— 搖擺時飛機多少會跟著平移,"
                         "尺度容易被低估;盡量在定點懸停中做小幅快速的 roll / pitch 搖擺,或加上 GPS / VIO")
    # 延遲
    if np.isfinite(res.lag_flow) and res.lag_flow_r2 >= 0.6:
        ms = int(np.clip(int(round(res.lag_flow * 1000.0)), 0, 250))
        if abs(ms - res.flow_delay_ms) >= 10:
            res.suggest_delay_ms = ms


# ---------------- 設定檢查(FLOW_* / EK3_SRC* / 測距) ----------------

def config_checks(logdata: LogData, res: FlowCalResult, data: FlowData | None, info: dict) -> list[Check]:
    pv = _params(logdata)
    C: list[Check] = []

    def g(k, d=None):
        return pv.get(k, d)

    ft = res.flow_type
    if ft is None:
        C.append(Check("FLOW_TYPE", "—", "log 沒有參數表 / 沒有 FLOW_TYPE", LEVEL_WARN))
    elif ft == 0:
        C.append(Check("FLOW_TYPE", "0", "光流未啟用", LEVEL_BAD))
    else:
        txt = FLOW_TYPES.get(ft, f"類型 {ft}")
        if ft in SENSOR_GYRO_TYPES:
            txt += ":OF.body 來自感測器自己的陀螺儀(同樣轉過 FLOW_ORIENT_YAW)—— 可以和 IMU 比對安裝角"
        else:
            txt += ":OF.body = 飛控 AHRS 陀螺儀(不轉 yaw)—— 安裝角只能從光流本身判斷"
        C.append(Check("FLOW_TYPE", f"{ft}", txt, LEVEL_OK))
    for k in ("FLOW_ORIENT_YAW", "FLOW_FXSCALER", "FLOW_FYSCALER"):
        hist = logdata.index.param_history(k) if logdata.index is not None else []
        val = f"{g(k, 0):g}" + (f"(log 中改過 {len(hist) - 1} 次)" if len(hist) > 1 else "")
        C.append(Check(k, val, res.verdicts.get(k, ""), LEVEL_INFO))
    pos = [g(f"FLOW_POS_{a}", 0.0) for a in "XYZ"]
    C.append(Check("FLOW_POS_X/Y/Z", "/".join(f"{x:g}" for x in pos),
                   "光流鏡頭相對重心的位置(m);旋轉時的槓桿速度已計入回放", LEVEL_INFO))

    # EKF 光流相關
    use = g("EK3_FLOW_USE")
    if use is not None:
        u = int(use)
        txt = {0: "不使用光流", 1: "導航(融合進 EKF 速度)", 2: "只用來估地形高度"}.get(u, f"值 {u}")
        C.append(Check("EK3_FLOW_USE", f"{u}", txt, LEVEL_OK if u == 1 else LEVEL_WARN))
    dly = res.flow_delay_ms
    if res.suggest_delay_ms is not None:
        C.append(Check("EK3_FLOW_DELAY", f"{dly:g} ms",
                       f"估計光流比 IMU 慢 {res.lag_flow * 1000:.0f} ms(吻合度 R² {res.lag_flow_r2:.2f}):"
                       f"建議 {res.suggest_delay_ms} ms", LEVEL_WARN))
    elif np.isfinite(res.lag_flow):
        C.append(Check("EK3_FLOW_DELAY", f"{dly:g} ms",
                       f"估計延遲 {res.lag_flow * 1000:.0f} ms(R² {res.lag_flow_r2:.2f})"
                       + ("—— 與設定一致" if res.lag_flow_r2 >= 0.6 else "—— 旋轉激勵不足,參考就好"), LEVEL_OK))
    mf = float(g("EK3_MAX_FLOW", 2.5))
    if data is not None:
        win = (data.t >= res.t0) & (data.t <= res.t1) & (data.qual > 0) & np.isfinite(data.rng)
        if win.any():
            over = float(np.mean(np.hypot(data.flow_log[win, 0], data.flow_log[win, 1]) >= mf))
            C.append(Check("EK3_MAX_FLOW", f"{mf:g} rad/s",
                           f"{over * 100:.1f}% 的樣本超過 → 被 EKF 丟掉" + ("(太多:飛慢一點 / 飛高一點)" if over > 0.05 else ""),
                           LEVEL_WARN if over > 0.05 else LEVEL_OK))
    nse = res.noise
    if res.replay_new is not None and res.replay_cur is not None:
        a, b = res.replay_cur.stats, res.replay_new.stats
        C.append(Check("EK3_FLOW_M_NSE", f"{nse:g} rad/s",
                       f"回放創新值 RMS:目前 {max(a.innov_rms):.3f} → 建議值 {max(b.innov_rms):.3f} rad/s;"
                       f"超過閘門(EK3_FLOW_I_GATE {res.gate * 100:g})約 {a.gate_frac * 100:.0f}% → {b.gate_frac * 100:.0f}%",
                       LEVEL_WARN if max(b.innov_rms) > 2 * nse else LEVEL_OK))
    # 光流品質
    if data is not None:
        win = (data.t >= res.t0) & (data.t <= res.t1) & np.isfinite(data.rng) & (data.rng >= 0.3)
        if win.any():
            qq = data.qual[win]
            low = float(np.mean(qq < 50))
            C.append(Check("OF.Qual(離地)", f"中位數 {np.median(qq):.0f}",
                           f"{low * 100:.0f}% 低於 50、{np.mean(qq == 0) * 100:.0f}% 為 0(EKF 不用)"
                           + ("—— 地面紋理不足 / 光線太暗 / 太高" if low > 0.2 else ""),
                           LEVEL_WARN if low > 0.2 else LEVEL_OK))

    # 測距
    rmin, rmax = info.get("rng_limits", (0.05, 40.0))
    dn = next((n for n in range(1, 11) if g(f"RNGFND{n}_TYPE", 0) and int(g(f"RNGFND{n}_ORIENT", 25)) == 25), None)
    if dn is None:
        C.append(Check("RNGFND", "—", "沒有朝下(ORIENT 25)的測距儀:光流要靠 EKF 估的地面高度,誤差大", LEVEL_WARN))
    else:
        C.append(Check(f"RNGFND{dn}_TYPE / ORIENT", f"{int(g(f'RNGFND{dn}_TYPE')):d} / 25",
                       f"有效範圍 {rmin:g} ~ {rmax:g} m(來源 {res.range_name or '—'})", LEVEL_OK))
        if data is not None:
            win = (data.t >= res.t0) & (data.t <= res.t1) & (data.qual > 0)
            r = data.rng[win]
            if r.size and np.isfinite(r).any():
                hi = float(np.mean(r[np.isfinite(r)] > 0.95 * rmax))
                C.append(Check("飛行高度(測距)", f"中位數 {np.nanmedian(r):.2f} m",
                               f"{hi * 100:.0f}% 超過測距上限" + ("—— 超過的部分光流無法換算速度" if hi > 0.05 else ""),
                               LEVEL_WARN if hi > 0.05 else LEVEL_OK))
    hgt = g("EK3_RNG_USE_HGT")
    if hgt is not None:
        C.append(Check("EK3_RNG_USE_HGT", f"{hgt:g}",
                       "-1 = 不用測距當高度;> 0 = 低於測距上限的這個百分比時改用測距", LEVEL_INFO))

    # EKF 來源組
    try:
        sets, opt = ekfsrc.source_sets(logdata)
        segs, assumed = ekfsrc.active_segments(logdata)
    except Exception:  # noqa: BLE001
        sets, opt, segs, assumed = {}, int(g("EK3_SRC_OPTIONS", 0)), [], True
    used = sorted({s.set_n for s in segs if s.t1 > res.t0 and s.t0 < res.t1}) or [1]
    any_flow = False
    for n in (1, 2, 3):
        ss = sets.get(n)
        if ss is None or not ss.configured:
            continue
        c = ss.codes
        flow_vel = c.get("VELXY", 0) == 5
        any_flow |= flow_vel
        parts = [f"POSXY={c.get('POSXY', 0)}", f"VELXY={c.get('VELXY', 0)}", f"POSZ={c.get('POSZ', 0)}",
                 f"VELZ={c.get('VELZ', 0)}", f"YAW={c.get('YAW', 0)}"]
        txt, lvl = [], LEVEL_INFO
        if flow_vel:
            txt.append("水平速度用光流")
            lvl = LEVEL_OK
            if c.get("POSXY", 0) == 3:
                txt.append("水平位置用 GPS(GPS 好時光流只是輔助)")
            elif c.get("POSXY", 0) == 6:
                txt.append("水平位置用 ExtNav(VIO)+ 光流速度:"
                           + ("EK3_SRC_OPTIONS bit 1 已開(用光流時對齊 ExtNav 位置)" if opt & 2
                              else "可考慮開 EK3_SRC_OPTIONS bit 1(AlignExtNavPosWhenUsingOptFlow)"))
            elif c.get("POSXY", 0) == 0:
                txt.append("沒有水平位置來源(純光流:位置會慢慢漂)")
            if c.get("POSZ", 0) == 2:
                txt.append("高度用測距儀(注意測距上限)")
            elif c.get("POSZ", 0) == 1:
                txt.append("高度用氣壓計")
        else:
            txt.append(f"水平速度用 {ss.name('VELXY')}(不是光流)")
        star = "(分析區間使用中)" if n in used else ""
        C.append(Check(f"EK3_SRC{n}_*{star}", " ".join(parts), ";".join(txt), lvl))
    if sets and not any_flow:
        C.append(Check("EK3_SRCn_VELXY", "—", "三組來源都沒有把光流(5)當水平速度:光流不會用來導航"
                       "(只有 EK3_FLOW_USE = 2 時用來估地形)。要用光流定位請設 EK3_SRC1_VELXY = 5",
                       LEVEL_BAD if res.flow_type else LEVEL_INFO))
    bits = []
    if opt & 1:
        bits.append("bit 0 FuseAllVelocities:EK3_SRC1/2/3_VEL* 裡的速度來源會「同時」融合"
                    "(例如光流 + GPS)—— 想看純光流表現請關掉")
    if opt & 2:
        bits.append("bit 1 AlignExtNavPosWhenUsingOptFlow:用光流時把 ExtNav 位置對齊 EKF(切換來源不跳)")
    if opt & 8:
        bits.append("bit 3 UsePerCoreEKFSources:EKF core 1/2/3 各用 SRC1/2/3")
    C.append(Check("EK3_SRC_OPTIONS", f"{opt}", ";".join(bits) if bits else "0:一次只用一組來源",
                   LEVEL_WARN if (opt & 1 and any_flow) else LEVEL_INFO))
    if assumed:
        C.append(Check("XKFS / 來源切換", "—", "log 沒有來源切換紀錄:整段假設用 EK3_SRC1", LEVEL_INFO))
    return C


# ---------------- 輸出 ----------------

def param_file(res: FlowCalResult, include_delay: bool = True) -> str:
    lines = ["# aesil_log_viewer 光流校準回放建議 — 僅供參考:先在安全環境低空試飛確認"]
    p = res.suggested
    if p is not None:
        lines += [f"FLOW_ORIENT_YAW,{p.yaw_cd:g}", f"FLOW_FXSCALER,{p.fx:g}", f"FLOW_FYSCALER,{p.fy:g}"]
    if include_delay and res.suggest_delay_ms is not None:
        lines.append(f"EK3_FLOW_DELAY,{res.suggest_delay_ms:d}")
    return "\n".join(lines) + "\n"


def ap_axis_note(yaw_deg: float) -> str:
    """FLOW_ORIENT_YAW 不是 0 / 180° 時,飛控內建校準會套錯軸(它在機體座標算比例、參數卻在感測器座標)。"""
    yd = abs(wrap_180(yaw_deg))
    if not (1.0 < yd < 179.0):
        return ""
    swap = "(接近 ±90°:X / Y 整個對調)" if abs(yd - 90.0) < 20.0 else ""
    return (f"FLOW_ORIENT_YAW = {yaw_deg:g}° 不是 0 / 180°:飛控內建校準在機體座標算 X / Y 比例,卻寫進感測器座標的 "
            f"FXSCALER / FYSCALER{swap},結果會套錯軸 —— 以本工具的感測器座標擬合為準")


def _fmt(x, f="{:.3f}") -> str:
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f.format(x)


def format_report(logdata: LogData, res: FlowCalResult) -> str:
    tb = logdata.t_base
    L = ["光流校準回放 — aesil_log_viewer", f"資料來源:{logdata.path or '(模擬)'}",
         f"分析區間:{res.t0 - tb:.1f} ~ {res.t1 - tb:.1f} s(相對 log 起點)",
         f"感測器:{res.sensor_name};陀螺儀:{res.gyro_name or '—'};測距:{res.range_name or '—'}",
         f"參考速度:{res.ref_name or '—'}", ""]
    if not res.ok:
        L.append(f"無法分析:{res.message}")
    else:
        f, cur, sg = res.fit, res.current, res.suggested
        if f is not None:
            L += [f"擬合:{f.n} 筆樣本,R² {f.r2:.3f},殘差 RMS {f.rms_resid:.3f} rad/s;"
                  f"激勵 旋轉 {f.exc_rot:.2f} / 平移 {f.exc_los:.2f} rad/s;信心 {res.confidence}",
                  ""]
        L.append(f"{'參數':<18}{'log 目前值':>12}{'建議值':>12}   說明")
        if sg is not None:
            L.append(f"{'FLOW_ORIENT_YAW':<18}{cur.yaw_cd:>12.0f}{sg.yaw_cd:>12.0f}   {res.verdicts.get('FLOW_ORIENT_YAW', '')}")
            L.append(f"{'FLOW_FXSCALER':<18}{cur.fx:>12.0f}{sg.fx:>12.0f}   {res.verdicts.get('FLOW_FXSCALER', '')}")
            L.append(f"{'FLOW_FYSCALER':<18}{cur.fy:>12.0f}{sg.fy:>12.0f}   {res.verdicts.get('FLOW_FYSCALER', '')}")
        dtxt = str(res.suggest_delay_ms) if res.suggest_delay_ms is not None else "維持"
        L.append(f"{'EK3_FLOW_DELAY':<18}{res.flow_delay_ms:>12.0f}{dtxt:>12}   "
                 f"估計延遲 {_fmt(res.lag_flow * 1000, '{:.0f}')} ms(R² {_fmt(res.lag_flow_r2, '{:.2f}')})")
        if f is not None:
            L += ["", f"擬合細節:安裝角 {f.yaw_deg:.2f}° ± {_fmt(f.yaw_std, '{:.2f}')}°;"
                  f"感測器 X 尺度 {f.sx:.4f} ± {_fmt(f.sx_std, '{:.4f}')};Y 尺度 {f.sy:.4f} ± {_fmt(f.sy_std, '{:.4f}')}"]
        if res.yaw_gyro is not None:
            y = res.yaw_gyro
            L.append(f"HereFlow 陀螺儀 vs IMU:安裝角 {y.yaw_deg:.2f}°、增益 {y.gain:.3f}、R² {y.r2:.3f}({y.n} 筆)")
        if res.replay_cur is not None:
            a = res.replay_cur.stats
            L.append(f"回放(log 原參數):EKF 創新 RMS X {a.innov_rms[0]:.3f} / Y {a.innov_rms[1]:.3f} rad/s;"
                     f"速度誤差 RMS 前 {_fmt(a.vel_rms[0])} / 右 {_fmt(a.vel_rms[1])} m/s")
        if res.replay_new is not None:
            b = res.replay_new.stats
            L.append(f"回放(建議參數):EKF 創新 RMS X {b.innov_rms[0]:.3f} / Y {b.innov_rms[1]:.3f} rad/s;"
                     f"速度誤差 RMS 前 {_fmt(b.vel_rms[0])} / 右 {_fmt(b.vel_rms[1])} m/s")
        if res.ap_emul:
            L.append("")
            L.append("ArduPilot 內建校準演算法(用同一段樣本模擬;機體座標、只看 ≥ 20°/s 的樣本):")
            for ax, a in zip("XY", res.ap_emul):
                L.append(f"  {ax}:{a.n} 筆,scalar {_fmt(a.scalar)},fit {_fmt(a.fitness)} → "
                         + (f"FLOW_F{ax}SCALER = {a.new_param}" if a.ok else f"失敗:{a.reason}"))
            note = ap_axis_note(cur.yaw_deg)
            if note:
                L.append("  註:" + note)
    if res.ofca:
        L += ["", "飛控內建校準紀錄(OFCA):"]
        for i, r in enumerate(res.ofca, 1):
            L.append(f"  第 {i} 次 {r.t0 - tb:.1f} ~ {r.t1 - tb:.1f} s:" + ("成功" if r.ok else "失敗"))
            for ax, a in zip("XY", r.axes):
                L.append(f"    {ax}:{a.n} 筆 scalar {_fmt(a.scalar)} fit {_fmt(a.fitness)}(原 {_fmt(a.fitness_orig)})"
                         f" → {('FLOW_F' + ax + 'SCALER ' + format(a.old_param, 'g') + ' → ' + str(a.new_param)) if a.ok else a.reason}")
            if r.logged_fx is not None:
                L.append(f"    飛控回報:FLOW_FXSCALER={r.logged_fx}, FLOW_FYSCALER={r.logged_fy}")
    if res.checks:
        L += ["", "設定檢查:"]
        mark = {LEVEL_OK: "✓", LEVEL_INFO: "·", LEVEL_WARN: "⚠", LEVEL_BAD: "✗"}
        for c in res.checks:
            L.append(f"  {mark.get(c.level, '·')} {c.key} = {c.value}  {c.text}")
    for n in res.notes:
        L.append(f"註:{n}")
    return "\n".join(L)


CAL_FLIGHT_TIPS = (
    "校準飛行建議:離地 1–3 m(在測距範圍內)、地面要有紋理且光線充足;"
    "懸停中左右(roll)、前後(pitch)各搖擺 ±15–20°、約每秒一次,各做 10 秒以上;"
    "不要轉 yaw(< 20°/s)。有 GPS 或 VIO 時再加一段慢速前後左右平移(≤ 1 m/s),安裝角與尺度會更準。")
