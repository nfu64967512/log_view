"""事件切段：解鎖／上鎖、離地／落地、模式、穩定懸停、各軸操作、轉換、輸出受限、電壓與估測異常、振動 clipping。

每個區段都附使用的 message／欄位；切段用的門檻是「找區段」的啟發式設定（``SegmentConfig``，會寫進輸出），**不是好壞判準**。
缺 message 時不硬做，記在 ``limitations``。

**機型感知**（``VehicleProfile``，見 ``core.vehicle``）：QuadPlane 沿用現行路徑（``STAT.isFlying``、Plane 模式表、``QTUN``、``PIQx``）；多旋翼用
Copter 的模式表、``EV 28→17/18``（或 ``CTUN`` 油門 + 高度）判斷空中、``CTUN``（``CRt`` 先依 FMTU 轉成 m/s）與 ``PIDx``，沒有 ``QTUN.Trn`` 與 VTOL／固定翼
轉換；沒有任何空中證據時**不產生視窗**（地面 log 的模式時段不再被當成飛行）。解鎖與空中的判斷在 ``pid_advisor.windows``。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

from core.vehicle import VehicleProfile
from pid_advisor import firmware as fwmod
from pid_advisor import windows as winmod
from pid_advisor.dflog import DataFlashLog, MissingData
from pid_advisor.windows import intervals_from_events as _intervals_from_events
from pid_advisor.windows import runs as _runs


@dataclass(frozen=True)
class SegmentConfig:
    hover_min_s: float = 5.0  # 穩定懸停最短長度
    hover_rate_rms_dps: float = 10.0  # 1 s 滑動 RMS：三軸角速度都低於此
    hover_climb_mps: float = 0.5  # |QTUN.CRt|（多旋翼是 CTUN.CRt，先轉成 m/s）低於此
    hover_min_thr_frac: float = 0.7  # QTUN.ThO ≥ 此比例 × QTUN.ThH 才算懸停（排除地面怠速／升力馬達剛啟動；Plane 的 isFlying 在解鎖後很快就為 1）
    maneuver_des_dps: float = 15.0  # |RATE.xDes| 超過此視為該軸有操作
    maneuver_merge_s: float = 1.0  # 兩段操作間隔小於此就合併
    maneuver_min_s: float = 0.3
    volt_sag_v: float = 1.0  # BAT.Volt 相對前 5 s 中位數下降超過此
    ekf_test_ratio: float = 1.0  # XKF4 的 SV/SP/SH/SM 超過此（EKF 創新值檢驗比）
    limit_min_s: float = 0.2  # PID LIMIT 旗標連續至少這麼久才列為區段


@dataclass
class Segment:
    kind: str
    start_s: float
    end_s: float
    detail: dict[str, Any] = field(default_factory=dict)
    fields: tuple[str, ...] = ()

    @property
    def duration_s(self) -> float:
        return self.end_s - self.start_s

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["duration_s"] = self.duration_s
        d["fields"] = list(self.fields)
        return d


def _rolling_rms(t: np.ndarray, x: np.ndarray, win_s: float) -> np.ndarray:
    """以時間為窗的滑動 RMS（累積和；樣本不等間隔也成立，窗內取平均）。"""
    c = np.concatenate([[0.0], np.cumsum(x * x)])
    lo = np.searchsorted(t, t - win_s / 2, side="left")
    hi = np.searchsorted(t, t + win_s / 2, side="right")
    cnt = np.maximum(hi - lo, 1)
    return np.sqrt((c[hi] - c[lo]) / cnt)


def _attitude_mode(prof: VehicleProfile, num: int) -> bool:
    """這個模式下多旋翼姿態控制器在跑、且不是增益在變／特技（Copter：全部模式扣掉 ``exclude_modes``；直升機同一份表）。"""
    return (prof.attitude_modes is None or num in prof.attitude_modes) and num not in prof.exclude_modes


def segment(log: DataFlashLog, cfg: SegmentConfig | None = None, prof: VehicleProfile | None = None) -> dict[str, Any]:
    """切段。``prof`` 不給就用 ``log.profile``（偵測或 ``--vehicle`` 覆寫的機型）；多旋翼（含同韌體的直升機）走 Copter 分支，其餘走現行（Plane）分支。"""
    cfg = cfg or SegmentConfig()
    prof = prof if prof is not None else log.profile
    cop = winmod.arm_family(prof)
    fw = fwmod.identify(log)
    span = log.time_span()
    t_end = span[1] if span else 0.0
    segs: list[Segment] = []
    lim: list[str] = []

    # 解鎖（ARM → 多旋翼 EV 10／11、其他 STAT.Armed）與離地（QuadPlane 的 STAT.isFlying；多旋翼的 EV 28→17／18 或 CTUN 油門 + 高度）：pid_advisor.windows
    armed, lim_a = winmod.armed_spans(log, prof, span)
    segs += [Segment("armed", s.t0, s.t1, dict(s.detail), s.fields) for s in armed]
    lim += lim_a
    flying, lim_f = winmod.flying_spans(log, prof, armed, span)
    segs += [Segment("flying", s.t0, s.t1, dict(s.detail), s.fields) for s in flying]
    lim += lim_f

    # 模式
    modes: list[tuple[float, float, int]] = []
    if log.has("MODE", ("ModeNum",)):
        d = log.read("MODE", ("Mode", "ModeNum", "Rsn"))
        for (t0, t1, num), rsn in zip(_intervals_from_events(d["t"], d["ModeNum"], t_end), d["Rsn"], strict=True):
            modes.append((t0, t1, int(num)))
            segs.append(Segment("mode", t0, t1, {"num": int(num), "name": fwmod.mode_name(int(num), fw, prof), "reason": int(rsn),
                                                  "names_source": fwmod.mode_names_source(prof, fw)}, ("MODE.ModeNum", "MODE.Rsn")))
        # 轉換：Q 模式 ↔ 非 Q 模式（只標時刻；轉換過程的細節看 QTUN.Trn）。多旋翼沒有 VTOL／固定翼轉換
        if not cop:
            for (_a0, _a1, an), (b0, _b1, bn) in zip(modes, modes[1:], strict=False):
                if (an in fwmod.Q_MODES) != (bn in fwmod.Q_MODES):
                    segs.append(Segment("mode_vtol_fw_switch", b0, b0, {"from": fwmod.mode_name(an, fw), "to": fwmod.mode_name(bn, fw)},
                                        ("MODE.ModeNum",)))
    else:
        lim.append("沒有 MODE：無法依模式切段")

    if not cop and log.has("QTUN", ("Trn",)):
        d = log.read("QTUN", ("Trn",))
        tr = d["Trn"]
        ch = np.where(np.diff(tr) != 0)[0] + 1
        for i in ch:
            segs.append(Segment("qtun_trn_change", float(d["t"][i]), float(d["t"][i]),
                                {"from": float(tr[i - 1]), "to": float(tr[i]), "note": "Trn 數值意義依韌體而定，未在此解讀"}, ("QTUN.Trn",)))

    # 懸停與各軸操作（RATE）
    if log.has("RATE", ("RDes", "R", "PDes", "P", "YDes", "Y")):
        d = log.read("RATE", ("RDes", "R", "PDes", "P", "YDes", "Y"))
        t = d["t"]
        rr = np.maximum.reduce([_rolling_rms(t, d[k], 1.0) for k in ("R", "P", "Y")])
        calm = rr < cfg.hover_rate_rms_dps
        climb_ok = np.ones_like(calm)
        fields = ["RATE.R", "RATE.P", "RATE.Y"]
        tm = prof.thr_msg if cop else "QTUN"           # 升力油門表：多旋翼 CTUN、QuadPlane QTUN（CTUN.CRt 的單位是 cm/s，QTUN.CRt 是 m/s）
        if log.has(tm, ("CRt",)):
            if cop:
                q_t, q_crt, note = winmod.climb_rate_mps(log, tm)
                if note:
                    lim.append(note)
            else:
                q = log.read(tm, ("CRt",))
                q_t, q_crt = q["t"], q["CRt"]
            climb_ok = np.abs(np.interp(t, q_t, q_crt)) < cfg.hover_climb_mps
            fields.append(f"{tm}.CRt")
        else:
            lim.append(f"沒有 {tm}.CRt：懸停判斷沒有用爬升率")
        if log.has(tm, ("ThO", "ThH")):
            q2 = log.read(tm, ("ThO", "ThH"))
            tho = np.interp(t, q2["t"], q2["ThO"])
            thh = np.interp(t, q2["t"], q2["ThH"])
            climb_ok = climb_ok & (tho >= cfg.hover_min_thr_frac * thh)
            fields.append(f"{tm}.ThO／ThH")
        else:
            lim.append(f"沒有 {tm}.ThO／ThH：懸停判斷沒有用油門，地面怠速可能被當成懸停")
        qmode = np.zeros_like(calm)
        for t0, t1, num in modes:
            if _attitude_mode(prof, num) if cop else num in fwmod.Q_MODES:
                qmode |= (t >= t0) & (t < t1)
        flying_mask = np.ones_like(calm)
        fly_segs = [s for s in segs if s.kind == "flying"]
        if fly_segs:
            flying_mask = np.zeros_like(calm)
            for s in fly_segs:
                flying_mask |= (t >= s.start_s) & (t <= s.end_s)
        elif cop:                                      # 多旋翼沒有空中證據：沒有懸停（不能把地面時段當成懸停）
            flying_mask = np.zeros_like(calm)
        mask = calm & climb_ok & (qmode if modes else True) & flying_mask
        for i0, i1 in _runs(mask):
            if t[i1] - t[i0] >= cfg.hover_min_s:
                segs.append(Segment("steady_hover", float(t[i0]), float(t[i1]),
                                    {"max_rate_rms_dps": float(rr[i0 : i1 + 1].max())}, tuple(fields)))
        for axis, key in (("roll", "RDes"), ("pitch", "PDes"), ("yaw", "YDes")):
            act = np.abs(d[key]) > cfg.maneuver_des_dps
            runs = _runs(act)
            merged: list[list[int]] = []
            for i0, i1 in runs:
                if merged and t[i0] - t[merged[-1][1]] <= cfg.maneuver_merge_s:
                    merged[-1][1] = i1
                else:
                    merged.append([i0, i1])
            for i0, i1 in merged:
                if t[i1] - t[i0] >= cfg.maneuver_min_s:
                    segs.append(Segment(f"maneuver_{axis}", float(t[i0]), float(t[i1]),
                                        {"peak_des_dps": float(np.max(np.abs(d[key][i0 : i1 + 1])))}, (f"RATE.{key}",)))
    else:
        lim.append("沒有 RATE（或缺 RDes/R/PDes/P/YDes/Y）：無法切懸停與各軸操作")

    # 輸出受限（PID LIMIT 旗標）：多旋翼 PIDR/PIDP/PIDY/PIDA、QuadPlane PIQR/PIQP/PIQY/PIQA（PIDx 在 QuadPlane 是固定翼控制器）
    for msg in (prof.pid_msgs.values() if cop else ("PIQR", "PIQP", "PIQY", "PIQA")):
        if not log.has(msg, ("Flags",)):
            continue
        d = log.read(msg, ("Flags",))
        lim_mask = (d["Flags"].astype(int) & fwmod.PID_FLAGS["LIMIT"]) != 0
        for i0, i1 in _runs(lim_mask):
            if d["t"][i1] - d["t"][i0] >= cfg.limit_min_s:
                segs.append(Segment("pid_limit", float(d["t"][i0]), float(d["t"][i1]),
                                    {"message": msg, "flag_source": fwmod.PID_FLAGS_SOURCE}, (f"{msg}.Flags",)))

    # 電壓
    if log.has("BAT", ("Volt",)):
        d = log.read("BAT", ("Inst", "Volt") if log.has("BAT", ("Inst",)) else ("Volt",))
        inst = d.get("Inst", np.zeros_like(d["Volt"]))
        for k in np.unique(inst):
            m = inst == k
            t, v = d["t"][m], d["Volt"][m]
            if t.size < 5:
                continue
            base = np.array([np.median(v[max(0, np.searchsorted(t, ti - 5.0)) : i + 1]) for i, ti in enumerate(t)])
            sag = base - v
            for i0, i1 in _runs(sag > cfg.volt_sag_v):
                segs.append(Segment("voltage_sag", float(t[i0]), float(t[i1]),
                                    {"instance": int(k), "max_sag_v": float(sag[i0 : i1 + 1].max()), "min_v": float(v[i0 : i1 + 1].min())},
                                    ("BAT.Volt",)))
    else:
        lim.append("沒有 BAT：無法看壓降（也就無法判斷推力的電壓補償是否起作用）")

    # 估測（EKF 創新值檢驗比）
    if log.has("XKF4", ("SV", "SP", "SH", "SM")):
        d = log.read("XKF4", ("C", "SV", "SP", "SH", "SM"))
        core0 = d["C"] == np.min(d["C"])
        ratio = np.maximum.reduce([d[k][core0] for k in ("SV", "SP", "SH", "SM")])
        tt = d["t"][core0]
        for i0, i1 in _runs(ratio > cfg.ekf_test_ratio):
            segs.append(Segment("ekf_test_ratio_high", float(tt[i0]), float(tt[i1]),
                                {"core": int(np.min(d["C"])), "max_ratio": float(ratio[i0 : i1 + 1].max())}, ("XKF4.SV", "XKF4.SP", "XKF4.SH", "XKF4.SM")))
    else:
        lim.append("沒有 XKF4：無法看 EKF 創新值檢驗比")

    # 振動 clipping（計數增加）
    if log.has("VIBE", ("Clip",)):
        d = log.read("VIBE", ("IMU", "Clip") if log.has("VIBE", ("IMU",)) else ("Clip",))
        imu = d.get("IMU", np.zeros_like(d["Clip"]))
        for k in np.unique(imu):
            m = imu == k
            c = d["Clip"][m].astype(np.int64)
            inc = np.where(np.diff(c) > 0)[0] + 1
            for i in inc:
                segs.append(Segment("vibe_clip_increase", float(d["t"][m][i]), float(d["t"][m][i]),
                                    {"imu": int(k), "clip_total": int(c[i])}, ("VIBE.Clip",)))

    # 異常類區段標註是否在飛行中（地面怠速時 PID 的 LIMIT 旗標本來就會亮，不能當成飛行中飽和）
    fly_iv = [(s.start_s, s.end_s) for s in segs if s.kind == "flying"]
    for s in segs:
        if s.kind in ("pid_limit", "voltage_sag", "ekf_test_ratio_high", "vibe_clip_increase"):
            if not fly_iv:
                s.detail["in_flight"] = "未知（沒有空中判斷證據）" if cop else "未知（沒有 STAT.isFlying）"
                continue
            dur = max(s.end_s - s.start_s, 0.0)
            ov = sum(max(0.0, min(s.end_s, b) - max(s.start_s, a)) for a, b in fly_iv)
            inside = any(a <= s.start_s <= b for a, b in fly_iv)
            s.detail["in_flight"] = ("是" if (ov >= 0.9 * dur and (dur > 0 or inside)) else ("否" if ov == 0 and not inside else "部分"))

    segs.sort(key=lambda s: (s.start_s, s.kind))
    return {
        "file": str(log.path),
        "sha256": log.sha256,
        "firmware": fw.label(),
        "firmware_verified": fw.verified,
        "vehicle": prof.to_dict(),
        "time_span_s": list(span) if span else None,
        "config": asdict(cfg),
        "segments": [s.to_dict() for s in segs],
        "limitations": lim,
    }


def mode_windows(result: dict[str, Any], modes: set[str] | None = None, *, flying_only: bool = True) -> list[tuple[float, float, str]]:
    """從 ``segment()`` 結果取模式區段（可與 flying 交集）。模式名比對忽略「（…未驗證）」註記。"""
    segs = result["segments"]
    fly = [(s["start_s"], s["end_s"]) for s in segs if s["kind"] == "flying"]
    strict = (result.get("vehicle") or {}).get("kind") in ("copter", "heli")      # 多旋翼沒有空中證據 = 沒有視窗（不是『整段模式都算』）
    out: list[tuple[float, float, str]] = []
    for s in segs:
        if s["kind"] != "mode":
            continue
        name = str(s["detail"]["name"]).split("（")[0].rstrip("?")
        if modes and name not in modes:
            continue
        a, b = s["start_s"], s["end_s"]
        if flying_only and (fly or strict):
            for f0, f1 in fly:
                lo, hi = max(a, f0), min(b, f1)
                if hi > lo:
                    out.append((lo, hi, name))
        else:
            out.append((a, b, name))
    return out


__all__ = ["MissingData", "Segment", "SegmentConfig", "mode_windows", "segment"]
