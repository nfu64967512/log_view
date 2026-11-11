"""光流校準模擬資料:HereFlow(DroneCAN)懸停搖擺 + 慢速平移,注入已知的安裝角、尺度誤差與延遲。

感測器模型與 ArduPilot 相同(AP_OpticalFlow_HereFlow::_push_state):
    raw = 感測器座標的真實光流 / 真實尺度(鏡頭焦距誤差)
    OF.flow = R(FLOW_ORIENT_YAW) · diag(1 + 0.001·FLOW_FxSCALER) · raw
    OF.body = R(FLOW_ORIENT_YAW) · 感測器陀螺儀
真實光流(機體座標)= 角速度 − LOS,LOS = (v_y / range, −v_x / range)(EKF3 慣例)。
光流與感測器陀螺儀都是 [t − 延遲 − dt, t − 延遲] 的區間平均。

ofca=True 時另外模擬一次飛控內建校準(RCx_OPTION = 158):依 AP_OpticalFlow_Calibrator 的規則收樣本、
寫 OFCA / FlowCal: 訊息,校準完成後把新的 FLOW_FXSCALER / FYSCALER 寫進 PARM 並從此套用。
"""
from __future__ import annotations

import math

import numpy as np

from . import frames
from .flowcal import (CAL_MAX_SAMPLES, CAL_RP_MIN, CAL_YAW_MAX, FlowParams, _box_avg, _rot,
                      ap_calibrate, scale_to_param, yaw_deg_to_cd)

G = 9.80665
ORIGIN = (23.70295, 120.43120, 35.0)
HZ = 400.0
T_BOOT = 100.0


def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _window(t, a, b, ramp=1.5):
    """a ~ b 之間為 1、前後各 ramp 秒平滑上升 / 下降。"""
    return _smoothstep((t - a) / ramp) * _smoothstep((b - t) / ramp)


def _gm(n, dt, tau, sigma, rng):
    a = math.exp(-dt / tau)
    w = rng.normal(0, sigma * math.sqrt(1 - a * a), n)
    out = np.empty(n)
    acc = 0.0
    for i in range(n):
        acc = a * acc + w[i]
        out[i] = acc
    return out


def make_flow_sim(seed: int = 5, *, yaw_true_deg: float = 93.0, scale_true=(1.07, 0.95),
                  cur: FlowParams | None = None, delay_s: float = 0.035, of_hz: float = 20.0,
                  flow_type: int = 6, ofca: bool = False, gps: bool = True):
    """回傳 (LogData, 真值 dict)。預設:感測器實際轉了 93°、參數只設 90°;X 尺度 +7 %、Y −5 %。"""
    from .dflog import LogIndex
    from .logio import logdata_from_index

    cur = cur or (FlowParams(0, 0, 0) if ofca else FlowParams(9000, 0, 0))
    if ofca:
        yaw_true_deg = cur.yaw_deg
    rng = np.random.default_rng(seed)
    t_arm, t_to, t_hov, t_land, t_dis, t_end = 110.0, 112.0, 116.0, 196.0, 202.0, 205.0
    t = np.arange(T_BOOT, t_end, 1.0 / HZ)
    n = t.size

    # --- 高度、姿態劇本 ---
    h = 0.08 + (1.5 - 0.08) * _smoothstep((t - t_to) / 4.0) * _smoothstep((t_land + 4.0 - t) / 4.0)
    h = h + 0.15 * np.sin(2 * np.pi * 0.05 * (t - t_hov)) * _window(t, t_hov, t_land, 3.0)
    roll = np.radians(15.0) * np.sin(2 * np.pi * 0.8 * t) * _window(t, 118, 136)
    pitch = np.radians(15.0) * np.sin(2 * np.pi * 0.75 * t) * _window(t, 138, 156)
    roll += np.radians(12.0) * np.sin(2 * np.pi * 0.7 * t + 0.3) * _window(t, 158, 176)
    pitch += np.radians(12.0) * np.sin(2 * np.pi * 1.1 * t + 1.1) * _window(t, 158, 176)
    # 平移段:幾個低頻傾角 → 0.5 ~ 1 m/s 的前後左右移動
    roll += np.radians(5.0) * np.sin(2 * np.pi * 0.12 * t) * _window(t, 178, 194)
    pitch += np.radians(5.0) * np.sin(2 * np.pi * 0.09 * t + 0.7) * _window(t, 178, 194)
    air = _window(t, t_to + 1.0, t_land, 1.0)
    dtn = 1.0 / HZ
    roll += np.radians(0.8) * _gm(n, dtn, 0.4, 1.0, rng) * air
    pitch += np.radians(0.8) * _gm(n, dtn, 0.4, 1.0, rng) * air
    yaw = np.radians(30.0) + np.radians(90.0) * _smoothstep((t - 160.0) / 20.0)
    yaw += np.radians(2.0) * _gm(n, dtn, 2.0, 1.0, rng) * air

    # --- 平移動力學(傾角 → 水平加速度,線性阻力) ---
    v = np.zeros((n, 3))
    a_f = -G * np.tan(pitch)
    a_r = G * np.tan(roll)
    an = a_f * np.cos(yaw) - a_r * np.sin(yaw)
    ae = a_f * np.sin(yaw) + a_r * np.cos(yaw)
    vn = ve = 0.0
    for i in range(1, n):
        if air[i] <= 0:
            vn = ve = 0.0
        else:
            vn += (an[i] - 0.6 * vn) * dtn
            ve += (ae[i] - 0.6 * ve) * dtn
        v[i, 0], v[i, 1] = vn, ve
    v[:, 2] = -np.gradient(h, t)
    pos = np.column_stack([np.cumsum(v[:, 0]) * dtn, np.cumsum(v[:, 1]) * dtn, -(h - 0.08)])

    # --- 機體角速度 ---
    dr, dp, dy = (np.gradient(a, t) for a in (roll, pitch, yaw))
    p_ = dr - dy * np.sin(pitch)
    q_ = dp * np.cos(roll) + dy * np.sin(roll) * np.cos(pitch)
    r_ = -dp * np.sin(roll) + dy * np.cos(roll) * np.cos(pitch)
    w = np.column_stack([p_, q_, r_])

    # --- 真實 LOS 與光流(機體座標) ---
    from .flowcal import _body_from_ned
    vb = _body_from_ned(v, roll, pitch, yaw)
    rng_true = h / (np.cos(roll) * np.cos(pitch))
    los = np.column_stack([vb[:, 1] / rng_true, -vb[:, 0] / rng_true])
    f_veh = w[:, :2] - los

    # --- HereFlow 取樣 ---
    t_of = np.arange(T_BOOT + 1.0, t_end - 0.5, 1.0 / of_hz)
    t_of = np.sort(t_of + rng.uniform(-0.002, 0.002, t_of.size))
    m = t_of.size
    dt_of = np.full(m, 1.0 / of_hz)
    psi_m = math.radians(yaw_true_deg)
    f_s = _rot(f_veh, -psi_m)
    g_s = _rot(w[:, :2], -psi_m)
    raw = np.column_stack([_box_avg(t, f_s[:, i], t_of - delay_s, dt_of, 0.5) for i in range(2)])
    raw[:, 0] /= scale_true[0]
    raw[:, 1] /= scale_true[1]
    raw += rng.normal(0, 0.02, raw.shape)
    gyr_s = np.column_stack([_box_avg(t, g_s[:, i], t_of - delay_s, dt_of, 0.5) for i in range(2)])
    gyr_s += rng.normal(0, 0.004, gyr_s.shape) + np.array([0.004, -0.003])
    w_avg = np.column_stack([_box_avg(t, w[:, i], t_of - delay_s, dt_of, 0.5) for i in range(3)])
    h_of = np.interp(t_of, t, h)
    air_of = h_of > 0.3
    qual = np.where(air_of, rng.integers(140, 210, m), rng.integers(0, 40, m)).astype(np.uint8)
    los_of = np.column_stack([_box_avg(t, los[:, i], t_of - delay_s, dt_of, 0.5) for i in range(2)])

    def log_flow(par: FlowParams, sel):
        fr = raw[sel].copy()
        fr[:, 0] *= par.kx
        fr[:, 1] *= par.ky
        fl = _rot(fr, math.radians(par.yaw_deg))
        bl = _rot(gyr_s[sel], math.radians(par.yaw_deg)) if flow_type in (1, 6) else w_avg[sel, :2]
        return fl, bl

    allm = np.ones(m, bool)
    f_log, b_log = log_flow(cur, allm)
    msgs = [(T_BOOT + 0.0, "ArduCopter V4.6.2 (6a2fd3b1)"), (T_BOOT + 0.01, "ChibiOS: 6e2c5d1a"),
            (T_BOOT + 0.02, "CubeOrange 0037002F 3239510B 33353834"), (T_BOOT + 0.03, "Frame: QUAD/X"),
            (T_BOOT + 0.5, "EKF3 IMU0 initialised"), (T_BOOT + 4.0, "EKF3 IMU0 origin set")]
    parm_changes: list[tuple[float, str, float]] = []
    truth = {"yaw_true_deg": yaw_true_deg, "scale_true": tuple(scale_true), "delay_s": delay_s,
             "expect": FlowParams(float(yaw_deg_to_cd(yaw_true_deg)), float(scale_to_param(scale_true[0])),
                                  float(scale_to_param(scale_true[1]))),
             "current": cur}
    ofca_rows = []
    if ofca:
        t_start = 120.0
        msgs.append((t_start, "FlowCal: Started"))
        cnt = [0, 0]
        last_rep = t_start
        t_done = None
        for k in np.flatnonzero(t_of >= t_start):
            if abs(w_avg[k, 2]) > CAL_YAW_MAX:
                continue
            fr_e = -f_log[k]
            br = b_log[k] - np.array([0.004, -0.003])        # EKF 已估掉感測器陀螺偏差
            lp = los_of[k] + rng.normal(0, 0.01, 2)
            for a in (0, 1):
                if abs(br[a]) >= CAL_RP_MIN and abs(fr_e[a]) >= CAL_RP_MIN and cnt[a] < CAL_MAX_SAMPLES:
                    ofca_rows.append((t_of[k] + 0.02, a, cnt[a], fr_e[a], br[a], lp[a]))
                    cnt[a] += 1
            if t_of[k] - last_rep > 3.0:
                last_rep = t_of[k]
                msgs.append((t_of[k], f"FlowCal: x:{cnt[0] * 2}% y:{cnt[1] * 2}%"))
            if min(cnt) >= CAL_MAX_SAMPLES:
                t_done = float(t_of[k]) + 0.05
                break
        if t_done is not None:
            msgs.append((t_done, "FlowCal: samples collected"))
            rows = np.array(ofca_rows)
            new = []
            for a, old in ((0, cur.fx), (1, cur.fy)):
                s = rows[rows[:, 1] == a]
                r = ap_calibrate(s[:, 3], s[:, 4], s[:, 5], old)
                msgs.append((t_done + 0.01, f"FlowCal: scalar{'xy'[a]}:{r.scalar:4.3f} fit:{r.fitness:4.2f}"))
                new.append(r.new_param if r.ok else int(old))
            msgs.append((t_done + 0.02, f"FlowCal: FLOW_FXSCALER={new[0]}, FLOW_FYSCALER={new[1]}"))
            parm_changes += [(t_done + 0.02, "FLOW_FXSCALER", float(new[0])),
                             (t_done + 0.02, "FLOW_FYSCALER", float(new[1]))]
            after = t_of > t_done + 0.02
            newp = FlowParams(cur.yaw_cd, float(new[0]), float(new[1]))
            f_log[after], b_log[after] = log_flow(newp, after)
            truth["ofca_new"] = (new[0], new[1])
            truth["after"] = newp

    tables: dict[str, dict[str, np.ndarray]] = {}
    msgs.sort(key=lambda x: x[0])
    tables["MSG"] = {"t": np.array([x[0] for x in msgs]), "Message": np.array([x[1] for x in msgs], dtype=str)}
    params = [("FLOW_TYPE", flow_type, 0), ("FLOW_ORIENT_YAW", cur.yaw_cd, 0), ("FLOW_FXSCALER", cur.fx, 0),
              ("FLOW_FYSCALER", cur.fy, 0), ("FLOW_POS_X", 0, 0), ("FLOW_POS_Y", 0, 0), ("FLOW_POS_Z", 0, 0),
              ("FLOW_ADDR", 0, 0), ("FLOW_OPTIONS", 0, 0),
              ("EK3_ENABLE", 1, 1), ("EK3_FLOW_USE", 1, 1), ("EK3_FLOW_DELAY", 10, 10),
              ("EK3_MAX_FLOW", 2.5, 2.5), ("EK3_FLOW_M_NSE", 0.25, 0.25), ("EK3_FLOW_I_GATE", 300, 300),
              ("EK3_RNG_USE_HGT", -1, -1),
              ("EK3_SRC1_POSXY", 0, 3), ("EK3_SRC1_VELXY", 5, 3), ("EK3_SRC1_POSZ", 1, 1),
              ("EK3_SRC1_VELZ", 0, 3), ("EK3_SRC1_YAW", 1, 1),
              ("EK3_SRC2_POSXY", 3, 0), ("EK3_SRC2_VELXY", 3, 0), ("EK3_SRC2_POSZ", 1, 0),
              ("EK3_SRC2_VELZ", 3, 0), ("EK3_SRC2_YAW", 1, 0), ("EK3_SRC_OPTIONS", 1, 1),
              ("RNGFND1_TYPE", 24, 0), ("RNGFND1_ORIENT", 25, 25), ("RNGFND1_MIN", 0.05, 0.2),
              ("RNGFND1_MAX", 4.0, 7.0), ("GPS_DELAY_MS", 0, 0), ("LOG_BITMASK", 180222, 180222),
              ("RC7_OPTION", 158 if ofca else 0, 0)]
    pt = [T_BOOT + 0.05 + 0.001 * i for i in range(len(params))]
    names = [p[0] for p in params] + [c[1] for c in parm_changes]
    vals = [float(p[1]) for p in params] + [c[2] for c in parm_changes]
    dflt = [float(p[2]) for p in params] + [0.0 for _ in parm_changes]
    pt += [c[0] for c in parm_changes]
    tables["PARM"] = {"t": np.array(pt), "Name": np.array(names, dtype=str),
                      "Value": np.array(vals, dtype=np.float32), "Default": np.array(dflt, dtype=np.float32)}
    tables["ARM"] = {"t": np.array([t_arm, t_dis]), "ArmState": np.array([1, 0], np.uint8),
                     "ArmChecks": np.ones(2, np.uint32), "Forced": np.zeros(2, np.uint8),
                     "Method": np.array([1, 13], np.uint8)}
    tables["MODE"] = {"t": np.array([T_BOOT + 1.0, t_hov + 1.0, 178.0]),
                      "Mode": np.array([0, 2, 5], np.int8), "ModeNum": np.array([0, 2, 5], np.uint8),
                      "Rsn": np.array([0, 1, 1], np.uint8)}
    tables["EV"] = {"t": np.array([t_arm, t_to + 0.5, t_land + 4.2, t_dis]),
                    "Id": np.array([10, 28, 18, 11], np.uint8)}
    tables["ORGN"] = {"t": np.array([T_BOOT + 4.0]), "Type": np.array([0], np.uint8),
                      "Lat": np.array([ORIGIN[0]]), "Lng": np.array([ORIGIN[1]]), "Alt": np.array([ORIGIN[2]])}

    def grid(hz):
        return np.arange(T_BOOT + 0.5, t_end - 0.01, 1.0 / hz)

    ta = grid(25.0)
    yaw_deg = np.degrees(np.interp(ta, t, yaw)) % 360.0
    tables["ATT"] = {"t": ta, "DesRoll": np.degrees(np.interp(ta, t, roll)),
                     "Roll": np.degrees(np.interp(ta, t, roll)), "DesPitch": np.degrees(np.interp(ta, t, pitch)),
                     "Pitch": np.degrees(np.interp(ta, t, pitch)), "DesYaw": yaw_deg, "Yaw": yaw_deg,
                     "ErrRP": np.full(ta.size, 0.01), "ErrYaw": np.full(ta.size, 0.02)}
    ti = grid(200.0)
    gb = np.array([0.002, -0.0015, 0.001])
    tables["IMU[0]"] = {"t": ti, **{f"Gyr{a}": np.interp(ti, t, w[:, i]) + gb[i] + rng.normal(0, 0.003, ti.size)
                                    for i, a in enumerate("XYZ")},
                        "AccX": rng.normal(0, 0.3, ti.size), "AccY": rng.normal(0, 0.3, ti.size),
                        "AccZ": -G + rng.normal(0, 0.3, ti.size)}
    tr = grid(20.0)
    dist = np.interp(tr, t, rng_true) + rng.normal(0, 0.01, tr.size)
    tables["RFND[0]"] = {"t": tr, "Instance": np.zeros(tr.size, np.uint8), "Dist": dist,
                         "Stat": np.where((dist > 0.05) & (dist < 4.0), 4, 1).astype(np.uint8),
                         "Orient": np.full(tr.size, 25, np.uint8), "Quality": np.full(tr.size, -1, np.int8)}
    tables["OF"] = {"t": t_of, "Qual": qual, "flowX": f_log[:, 0], "flowY": f_log[:, 1],
                    "bodyX": b_log[:, 0], "bodyY": b_log[:, 1]}
    if ofca_rows:
        rows = np.array(ofca_rows)
        tables["OFCA"] = {"t": rows[:, 0], "Axis": rows[:, 1].astype(np.uint8), "Num": rows[:, 2].astype(np.uint8),
                          "FRate": rows[:, 3], "BRate": rows[:, 4], "LPred": rows[:, 5]}
    enu = np.column_stack([pos[:, 1], pos[:, 0], -pos[:, 2]])
    if gps:
        tg = grid(10.0)
        lag = 0.12
        vg = np.column_stack([np.interp(tg - lag, t, v[:, i]) for i in range(3)]) + rng.normal(0, 0.04, (tg.size, 3))
        eg = np.column_stack([np.interp(tg - lag, t, enu[:, i]) for i in range(3)])
        eg[:, :2] += np.column_stack([_gm(tg.size, 0.1, 20.0, 0.3, rng), _gm(tg.size, 0.1, 20.0, 0.3, rng)])
        lat, lng, alt = frames.enu_to_geodetic(eg, ORIGIN)
        tables["GPS[0]"] = {"t": tg, "Status": np.full(tg.size, 3, np.uint8), "Lat": lat, "Lng": lng,
                            "Alt": alt, "Spd": np.hypot(vg[:, 0], vg[:, 1]),
                            "GCrs": np.degrees(np.arctan2(vg[:, 1], vg[:, 0])) % 360.0, "VZ": vg[:, 2],
                            "NSats": np.full(tg.size, 16, np.uint8), "HDop": np.full(tg.size, 0.7)}
        truth["gps_lag"] = lag
    tk = grid(10.0)
    tables["XKF1[0]"] = {"t": tk, "C": np.zeros(tk.size, np.uint8),
                         "Roll": np.degrees(np.interp(tk, t, roll)), "Pitch": np.degrees(np.interp(tk, t, pitch)),
                         "Yaw": np.degrees(np.interp(tk, t, yaw)) % 360.0,
                         "VN": np.interp(tk, t, v[:, 0]), "VE": np.interp(tk, t, v[:, 1]), "VD": np.interp(tk, t, v[:, 2]),
                         "PN": np.interp(tk, t, pos[:, 0]), "PE": np.interp(tk, t, pos[:, 1]),
                         "PD": np.interp(tk, t, pos[:, 2])}
    # XKF5:EKF 光流創新(用 log 的光流算 —— 參數錯時會看到明顯的創新值)
    ofi = los_of + f_log - b_log
    tables["XKF5[0]"] = {"t": t_of, "C": np.zeros(m, np.uint8), "NI": np.zeros(m, np.uint8),
                         "FIX": np.where(air_of, ofi[:, 0], 0.0), "FIY": np.where(air_of, ofi[:, 1], 0.0),
                         "AFI": np.zeros(m), "HAGL": h_of, "TOfs": np.zeros(m),
                         "RI": np.zeros(m), "rng": np.interp(t_of, t, rng_true)}
    path = "(模擬資料:光流校準 HereFlow" + (",含飛控內建校準" if ofca else "") + ")"
    index = LogIndex.from_tables(tables, vehicle="copter", path=path)
    logdata = logdata_from_index(index, path)
    logdata.notes.append(
        f"光流校準模擬:實際安裝角 {yaw_true_deg:g}°(參數 {cur.yaw_deg:g}°)、真實尺度 X {scale_true[0]:g} / "
        f"Y {scale_true[1]:g}、光流延遲 {delay_s * 1000:.0f} ms")
    return logdata, truth
