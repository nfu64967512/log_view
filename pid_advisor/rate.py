"""rate 內迴圈：目標（``RATE.xDes``）對實際（``RATE.x``）的追蹤指標，加上同區段 ``PIxx`` 的 P/I/D/FF 活動與 LIMIT 旗標。

多旋翼與 QuadPlane 的 VTOL 部分共用同一份數值（``tracking`` / ``estimate_lag`` / 梯形 ``band_rms`` / 乾淨階躍偵測），只有『訊息名、視窗、條件鍵』依機型
（``VehicleProfile``，見 ``core.vehicle``）：

- 目標與實際取自**同一筆 RATE message**（同一時間戳，874611a 由 ``AC_AttitudeControl::Write_Rate`` 寫，單位 deg/s），不需內插對齊。
- PID 活動：QuadPlane 讀 ``PIQR/PIQP/PIQY``、多旋翼讀 ``PIDR/PIDP/PIDY``（QuadPlane 的 ``PIDx`` 是固定翼控制器，不能用）。
- 區段（預設，``rate_windows``）：
  QuadPlane＝飛行中、RATE 連續在記錄的時段，依模式標籤（``vtol_windows``；AUTO 裡的 VTOL 起降段也算，標籤「模式（VTOL 段 k）」）。
  多旋翼＝解鎖 ∩ 空中 ∩ 非特殊模式（排除 AUTOTUNE／FLIP／THROW／SYSTEMID／AUTOROTATE／TURTLE，即 ``profile.exclude_modes``），標籤＝模式名、重複者加「 #n」；
  **不用 RATE 連續性**（多旋翼解鎖前 RATE 就持續寫入：log 124 的 RATE 從 8.1 s 起、第一次解鎖在 343.4 s）；每個視窗附 ``window_source``（空中證據的來源）。
  也可指定 ``--t0/--t1``。
- 超調／安定時間只對偵測到的乾淨階躍計算；連續操控時標「不適用」。
- 條件摘要（電壓、油門、指令幅度與主頻）一併輸出，給修改前後比較判斷可比性；油門條件鍵依機型：``qtun_tho_mean`` / ``ctun_tho_mean``（``<thr_msg>_tho_mean``）。
- 不支援的機型（固定翼、直升機、未知）：明示 N/A 並附原因，不用錯誤的假設分析。

``sink``（選配）：給了就把**實際用來算的**每個視窗、每個軸的 (t, 目標, 實際, 輸出) 陣列（降採樣）放進去（鍵 ``("rate", 視窗標籤, 軸)``）；不改任何輸出。
"""

from __future__ import annotations

from typing import Any

import numpy as np

from core import flightwin
from core.vehicle import KIND_COPTER, KIND_QUADPLANE, VehicleProfile
from pid_advisor import firmware as fwmod
from pid_advisor import metrics
from pid_advisor import windows as winmod
from pid_advisor.dflog import DataFlashLog, MissingData
from pid_advisor.segments import mode_windows, segment

#: (軸, 目標欄, 實際欄, 輸出欄, QuadPlane 的 PID 訊息)。第 5 欄只是 QuadPlane 的舊寫法;實際讀哪個訊息由 ``profile.pid_msgs[軸]`` 決定(多旋翼 PIDR/PIDP/PIDY)
AXES = (("roll", "RDes", "R", "ROut", "PIQR"), ("pitch", "PDes", "P", "POut", "PIQP"), ("yaw", "YDes", "Y", "YOut", "PIQY"))
#: 相對誤差與延遲估計只在目標 RMS 高於此值時報告（deg/s）；接近零命令時百分比與互相關都不穩定
MIN_TARGET_RMS_DPS = 3.0
#: 階躍偵測最小跳幅（deg/s）
STEP_MIN_JUMP_DPS = 20.0
#: 頻帶能量的邊界（Hz）；RATE 約 200 Hz 取樣，所以最高到 100 Hz
BAND_EDGES_HZ = (0.05, 1.0, 3.0, 10.0, 30.0, 100.0)


#: RATE 間隔超過這麼久就當成 VTOL 控制中斷（例如 AUTO 的固定翼段），切成不同區段
RATE_GAP_S = 1.0
MIN_WINDOW_S = 2.0
#: 視窗標籤前綴（``balance`` 的「所有飛行區段」列用）：QuadPlane 沿用「VTOL 區段：」，多旋翼沒有 VTOL
WINDOW_PREFIX = {KIND_QUADPLANE: "VTOL 區段：", KIND_COPTER: "飛行區段："}


def window_prefix(prof: VehicleProfile) -> str:
    """``balance`` 把 ``rate_windows`` 的視窗併進自己的視窗清單時用的標籤前綴（機型相依；其他機型不會走到這裡）。"""
    return WINDOW_PREFIX.get(prof.kind, "飛行區段：")


def _unique_labels(items: list[tuple]) -> list[tuple]:
    """標籤要唯一（compare 依標籤配對）：同名的第 2 個起加 #n。每個元素是 ``(lo, hi, 標籤, …)``，標籤以外的欄位原樣保留。"""
    seen: dict[str, int] = {}
    out = []
    for lo, hi, lab, *rest in items:
        seen[lab] = seen.get(lab, 0) + 1
        out.append((lo, hi, lab if seen[lab] == 1 else f"{lab} #{seen[lab]}", *rest))
    return out


def vtol_windows(seg: dict[str, Any], rate_t: np.ndarray, modes: set[str] | None) -> list[tuple[float, float, str]]:
    """QuadPlane 的預設分析區段＝飛行中、且 RATE 連續在記錄的時段，依模式標籤。

    RATE 只在 VTOL 姿態控制在跑時寫（874611a ArduPlane/quadplane.cpp:1825、4899），所以 AUTO／GUIDED／RTL 裡的 VTOL 起降段也會被選到，
    固定翼段不會。``modes`` 給了就只留那些模式。**多旋翼不能用這個**（它的 RATE 在解鎖前就持續寫入）：用 ``rate_windows``。
    """
    out: list[tuple[float, float, str]] = []
    t = np.asarray(rate_t, dtype=float)
    if t.size < 2:
        return out
    breaks = np.where(np.diff(t) > RATE_GAP_S)[0]
    starts = np.concatenate([[0], breaks + 1])
    ends = np.concatenate([breaks, [t.size - 1]])
    chunks = [(float(t[a]), float(t[b])) for a, b in zip(starts, ends, strict=True)]
    for a, b, name in mode_windows(seg, modes, flying_only=True):
        k = 0
        for c0, c1 in chunks:
            lo, hi = max(a, c0), min(b, c1)
            if hi - lo >= MIN_WINDOW_S:
                k += 1
                out.append((lo, hi, f"{name}（VTOL 段 {k}）" if name not in {fwmod.PLANE_MODES_874611A[n] for n in fwmod.Q_MODES} else name))
    return _unique_labels(out)


def flight_windows(seg: dict[str, Any], modes: set[str] | None, prof: VehicleProfile) -> list[tuple[float, float, str, str]]:
    """多旋翼的預設分析區段＝解鎖 ∩ 空中 ∩ 非特殊模式。回 ``(起, 終, 標籤, 空中證據來源)``。

    空中區間來自 ``segments``（EV 28→17/18，沒有才用 CTUN 油門 + 高度；兩者都沒有就沒有視窗），本來就在解鎖段內，這裡再與解鎖區間求交集（有解鎖證據時）；
    每個模式區間逐一與空中區間求交（所以同一個模式橫跨兩次飛行會得到兩個視窗：``LOITER``、``LOITER #2``）。
    排除 ``prof.exclude_modes``（AUTOTUNE／FLIP／THROW／SYSTEMID／AUTOROTATE／TURTLE：增益在變或特技）；``modes`` 給了就只留那些模式名。
    不看 RATE 連續性；短於 ``MIN_WINDOW_S`` 的片段丟掉。
    """
    segs = seg["segments"]
    fly = [(s["start_s"], s["end_s"], str(s["detail"].get("source", ""))) for s in segs if s["kind"] == "flying"]
    armed = [(s["start_s"], s["end_s"]) for s in segs if s["kind"] == "armed"]
    out: list[tuple[float, float, str, str]] = []
    for s in segs:
        if s["kind"] != "mode" or s["detail"].get("num") in prof.exclude_modes:
            continue
        name = str(s["detail"]["name"]).split("（")[0].rstrip("?")
        if modes and name not in modes:
            continue
        for f0, f1, src in fly:
            ivs = flightwin.intersect([(s["start_s"], s["end_s"])], [(f0, f1)])
            if armed:
                ivs = flightwin.intersect(ivs, armed)
            out += [(lo, hi, name, src) for lo, hi in ivs if hi - lo >= MIN_WINDOW_S]
    return _unique_labels(out)


def tail_note(a: float, b: float, seg: dict[str, Any]) -> str | None:
    """視窗尾端與『落地偵測缺失』的空中區間尾端重疊時的警告(``segments`` 的 flying 細節有 ``ground_tail_s``):這個視窗的誤差指標可能被落地 / 翻覆的暫態主導。
    啟發式、未驗證(``windows.tail_note``);只警告,不裁切視窗。"""
    for s in seg["segments"]:
        d = s["detail"]
        if s["kind"] == "flying" and "ground_tail_s" in d and a < s["end_s"] and b > s["start_s"] and abs(b - s["end_s"]) <= 1.0:
            return (f"{winmod.LANDING_MISSING_SENTENCE}：視窗尾端落在空中區間 {s['start_s']:.1f}–{s['end_s']:.1f} s 的尾端，CTUN 油門從 {d['throttle_zero_from_s']:.1f} s 起歸零"
                    f"（最後 {d['ground_tail_s']:.1f} s 可能是地面段／翻覆）；這個視窗的誤差指標可能被落地的暫態主導")
    return None


def rate_windows(seg: dict[str, Any], rate_t: np.ndarray, modes: set[str] | None, prof: VehicleProfile) -> list[tuple[float, float, str, str | None]]:
    """機型相依的預設視窗 ``(起, 終, 標籤, 來源或 None)``：QuadPlane＝``vtol_windows``（來源 None，輸出沒有 ``window_source``）；多旋翼＝``flight_windows``。"""
    if prof.kind == KIND_QUADPLANE:
        return [(a, b, lab, None) for a, b, lab in vtol_windows(seg, rate_t, modes)]
    return flight_windows(seg, modes, prof)


def _window(d: dict[str, np.ndarray], t0: float, t1: float) -> dict[str, np.ndarray]:
    m = (d["t"] >= t0) & (d["t"] <= t1)
    return {k: v[m] for k, v in d.items()}


def _pid_activity(log: DataFlashLog, msg: str, t0: float, t1: float) -> dict[str, Any] | None:
    if not log.has(msg, ("P", "I", "D", "FF", "Flags")):
        return None
    d = _window(log.read(msg, ("P", "I", "D", "FF", "Flags")), t0, t1)
    if d["t"].size == 0:
        return {"n": 0}
    fl = d["Flags"].astype(int)
    return {
        "n": int(d["t"].size),
        "rate_hz": metrics.sampling(d["t"]).get("rate_hz"),
        "P_rms": metrics.rms(d["P"]), "I_rms": metrics.rms(d["I"]), "D_rms": metrics.rms(d["D"]), "FF_rms": metrics.rms(d["FF"]),
        "I_mean": float(np.mean(d["I"])),
        "limit_frac": float(np.mean((fl & fwmod.PID_FLAGS["LIMIT"]) != 0)),
        "pd_sum_limit_frac": float(np.mean((fl & fwmod.PID_FLAGS["PD_SUM_LIMIT"]) != 0)),
        "reset_count": int(np.sum((fl & fwmod.PID_FLAGS["RESET"]) != 0)),
        "flags_source": fwmod.PID_FLAGS_SOURCE,
    }


def _wrap180(x: np.ndarray) -> np.ndarray:
    return (np.asarray(x, dtype=float) + 180.0) % 360.0 - 180.0


def _attitude_check(log: DataFlashLog, t0: float, t1: float, rate: dict[str, np.ndarray]) -> dict[str, Any] | None:
    """姿態角誤差（ATT 目標−實際）與 yaw 的一致性檢查：ATT.Yaw 的變化量對 RATE.Y 的積分。

    兩者差很多 ⇒ 姿態估測與陀螺不一致（先查估測／磁力計）；兩者一致而 ``RATE.YDes`` 的積分遠大於實際變化 ⇒ 飛機沒有照 yaw 角速率目標轉。
    """
    need = ("DesRoll", "Roll", "DesPitch", "Pitch", "DesYaw", "Yaw")
    if not log.has("ATT", need):
        return None
    d = _window(log.read("ATT", need), t0, t1)
    if d["t"].size < 3:
        return None
    yaw = np.rad2deg(np.unwrap(np.deg2rad(d["Yaw"])))
    dyaw = np.rad2deg(np.unwrap(np.deg2rad(d["DesYaw"])))
    t = rate["t"]
    dt = np.diff(t, prepend=t[0])
    dt[dt > 3 * float(np.median(dt[1:]) if dt.size > 2 else 0.005)] = 0.0  # 間斷處不積分
    return {
        "att_error_rms_deg": {
            "roll": metrics.rms(d["DesRoll"] - d["Roll"]), "pitch": metrics.rms(d["DesPitch"] - d["Pitch"]),
            "yaw": metrics.rms(_wrap180(d["DesYaw"] - d["Yaw"])),
        },
        "yaw_change_deg": {"att_yaw": float(yaw[-1] - yaw[0]), "att_desyaw": float(dyaw[-1] - dyaw[0]),
                           "integral_rate_y": float(np.sum(rate["Y"] * dt)), "integral_rate_ydes": float(np.sum(rate["YDes"] * dt))},
        "att_rate_hz": metrics.sampling(d["t"]).get("rate_hz"),
    }


def _quarter_period_hint(lag: dict[str, Any], t: np.ndarray, target: np.ndarray) -> None:
    """目標由角度外環從姿態誤差算出來時（機頭／姿態鎖定），目標→實際的互相關延遲約等於目標主頻週期的 1/4——運動學造成的，不是內迴圈延遲。

    只加提示欄位：``quarter_period_s``、``near_quarter_period``（差距 ≤ 30%）。區段太短或沒有明顯主頻就不加。
    """
    if lag.get("lag_s") is None or t[-1] - t[0] < 12.0:
        return
    dt = 0.005
    g = np.arange(t[0], t[-1], dt)
    mf = metrics.main_freq(np.interp(g, t, target), dt)
    q = 0.25 / mf["f_hz"]
    lag["target_main_hz"] = mf["f_hz"]
    lag["quarter_period_s"] = q
    lag["near_quarter_period"] = bool(abs(lag["lag_s"] - q) <= 0.3 * q)


def _conditions(log: DataFlashLog, prof: VehicleProfile, t0: float, t1: float, rate: dict[str, np.ndarray]) -> dict[str, Any]:
    c: dict[str, Any] = {}
    if log.has("BAT", ("Volt",)):
        b = _window(log.read("BAT", ("Volt",)), t0, t1)
        if b["t"].size:
            c["bat_volt_mean"] = float(np.mean(b["Volt"]))
            c["bat_volt_min"] = float(np.min(b["Volt"]))
    tm = prof.thr_msg                                  # 升力油門表：QuadPlane QTUN、多旋翼 CTUN；條件鍵 ``<thr_msg>_tho_mean``
    if log.has(tm, ("ThO", "ThH")):
        q = _window(log.read(tm, ("ThO", "ThH")), t0, t1)
        if q["t"].size:
            c[f"{tm.lower()}_tho_mean"] = float(np.mean(q["ThO"]))
            c[f"{tm.lower()}_thh_mean"] = float(np.mean(q["ThH"]))
    if log.has("POS", ("RelHomeAlt",)):  # 離地高度會改變地面效應、擾動與推力，是修改前後比較時最容易被忽略的條件
        p = _window(log.read("POS", ("RelHomeAlt",)), t0, t1)
        h = p["RelHomeAlt"][np.isfinite(p["RelHomeAlt"])]  # NaN 不算（整個區段都是 NaN 就不寫欄位，compare 會列為「未檢查」）
        if h.size:
            c["alt_median_m"] = float(np.median(h))
            c["alt_max_m"] = float(np.max(h))
            c["alt_range_m"] = float(np.max(h) - np.min(h))
    for axis, des, *_ in AXES:
        c[f"{axis}_target_rms_dps"] = metrics.rms(rate[des])
        c[f"{axis}_target_main_hz"] = metrics.dominant_freq(rate["t"], rate[des])
    return c


#: RATE 的單位說明。QuadPlane 沿用現行字串(Hero 黃金);多旋翼的 4.6.x 原始碼本機沒有,只能說 log 自己的 FMTU 標 deg/s、出處是 874611a 的同一支共用程式庫
RATE_UNITS = {
    KIND_QUADPLANE: "deg/s（RATE 的 FMTU；874611a 原始碼 AC_AttitudeControl_Logging.cpp:33-47 以 RAD_TO_DEG 換算）",
    KIND_COPTER: "deg/s（RATE 的 FMTU；出處 874611a AC_AttitudeControl_Logging.cpp:33-47 以 RAD_TO_DEG 換算——這個多旋翼韌體的原始碼本機沒有，與 log 的 FMTU 一致，原始碼層面未驗證）",
}


def mode_filter_notes(modes: set[str] | None, prof: VehicleProfile) -> list[str]:
    """``--modes`` 的名稱依**這個機型的模式表**驗證(同名在不同機型編號不同,絕不跨機型查):不在表裡的名稱寫進限制,不默默回空。"""
    bad = sorted(m for m in (modes or ()) if prof.mode_number(m) is None)
    return [f"--modes 的 {'、'.join(bad)} 不在 {prof.fw_vehicle or prof.label} 的模式表裡（模式名依機型：Copter 的 LOITER 是 5、Plane 的 LOITER 是定翼模式 12）：沒有對應的視窗"] if bad else []


def analyze(log: DataFlashLog, *, modes: set[str] | None = None, t0: float | None = None, t1: float | None = None,
            max_lag_s: float = 0.5, seg: dict[str, Any] | None = None, sink: Any = None) -> dict[str, Any]:
    """``seg``：已經算好的 ``segments.segment(log)`` 結果（只讀；``api.analyze_all`` 一次算好分給 rate / balance / yaw，1 GB 的 log 每次 3.6 s）。不給就自己算。
    ``sink``：選配的圖表資料收集器（``put(key, arrays, **meta)``；不改輸出）。"""
    prof = log.profile
    need = ("RDes", "R", "ROut", "PDes", "P", "POut", "YDes", "Y", "YOut")
    try:
        log.require("RATE", need)
    except MissingData as e:
        return {"file": str(log.path), "error": str(e), "windows": [], "vehicle": prof.to_dict()}
    if not prof.supported:                                 # 資料齊全但機型不支援(固定翼、直升機、未知):明示 N/A 與原因,不用錯誤的假設分析
        return {"file": str(log.path), "vehicle": prof.to_dict(), "error": f"不支援的機型（{prof.label}）：{prof.reason}", "unsupported": True, "windows": []}
    fw = fwmod.identify(log)
    rate_all = log.read("RATE", need)
    seg = seg if seg is not None else segment(log)
    cop = prof.kind != KIND_QUADPLANE                      # 多旋翼才有 window_source（QuadPlane 輸出形狀不變：Hero 黃金）
    if t0 is not None or t1 is not None:
        span = log.time_span() or (0.0, 0.0)
        windows = [(t0 if t0 is not None else span[0], t1 if t1 is not None else span[1], "指定區間", winmod.WINDOW_SRC_MANUAL)]
    else:
        windows = rate_windows(seg, rate_all["t"], modes, prof)
    out_windows = []
    for a, b, label, src in windows:
        r = _window(rate_all, a, b)
        if r["t"].size < 10:
            continue
        w: dict[str, Any] = {"label": label, "t0": a, "t1": b, "duration_s": b - a, "sampling": metrics.sampling(r["t"]),
                             "conditions": _conditions(log, prof, a, b, r), "attitude": _attitude_check(log, a, b, r), "axes": {}}
        if cop:
            w["window_source"] = src
            note = tail_note(a, b, seg)
            if note:
                w["window_note"] = note
        for axis, des, act, outk, _pid in AXES:
            tr = metrics.tracking(r[des], r[act], min_target_rms=MIN_TARGET_RMS_DPS)
            lag = (metrics.estimate_lag(r["t"], r[des], r[act], max_lag_s=max_lag_s) if (tr.get("target_rms") or 0) >= MIN_TARGET_RMS_DPS
                   else {"lag_s": None, "reason": f"目標 RMS < {MIN_TARGET_RMS_DPS} deg/s，延遲估計不穩定，不報"})
            _quarter_period_hint(lag, r["t"], r[des])
            steps =metrics.detect_steps(r["t"], r[des], min_jump=STEP_MIN_JUMP_DPS)
            step_res = [metrics.step_response(r["t"], r[act], s) for s in steps]
            w["axes"][axis] = {
                "fields": [f"RATE.{des}", f"RATE.{act}", f"RATE.{outk}"],
                "units": RATE_UNITS[prof.kind],
                "tracking": tr,
                "lag": lag,
                "steps": step_res if step_res else "不適用（沒有偵測到乾淨階躍：連續操控不硬當 step response）",
                "output": {"field": f"RATE.{outk}", "mean": float(np.mean(r[outk])),
                           "abs_percentiles": metrics.percentiles(np.abs(r[outk]), (50, 95, 99)),
                           "note": fwmod.field_note(fw, "RATE", "ROut") if axis == "roll" else None},
                "bands": {"edges_hz": list(BAND_EDGES_HZ), "unit": "deg/s（Welch 功率譜在帶內積分的 RMS；只到取樣率一半，不是完整陀螺頻譜）",
                          "actual": metrics.band_rms(r["t"], r[act], BAND_EDGES_HZ),
                          "target": metrics.band_rms(r["t"], r[des], BAND_EDGES_HZ),
                          "error": metrics.band_rms(r["t"], r[des] - r[act], BAND_EDGES_HZ)},
                "pid": _pid_activity(log, prof.pid_msgs[axis], a, b),
            }
            if sink is not None:
                sink.put(("rate", label, axis), {"t": r["t"], "des": r[des], "act": r[act], "out": r[outk]}, label=label, t0=a, t1=b, unit="deg/s")
        out_windows.append(w)
    return {
        "file": str(log.path),
        "sha256": log.sha256,
        "firmware": fw.label(),
        "firmware_verified": fw.verified,
        "vehicle": prof.to_dict(),
        "definitions": "docs/pid_advisor.md §9",
        "params": {"min_target_rms_dps": MIN_TARGET_RMS_DPS, "step_min_jump_dps": STEP_MIN_JUMP_DPS, "max_lag_s": max_lag_s},
        "windows": out_windows,
        "segment_limitations": [*seg["limitations"], *mode_filter_notes(modes, prof)],
    }


def to_report(res: dict[str, Any]) -> str:
    lines = [f"# Rate 追蹤分析：{res['file']}", ""]
    if res.get("error"):
        return "\n".join(lines + [f"**無法分析**：{res['error']}"]) + "\n"
    veh = res.get("vehicle") or {}
    cop = veh.get("kind") == KIND_COPTER                  # 多旋翼才有機型行與視窗來源（QuadPlane 的 Markdown 逐位元沿用現行：Hero 黃金）
    chip = [f"- 機型：{veh.get('label', '')} {veh.get('frame_text', '')}".rstrip()] if cop else []
    lines += [f"- sha256：`{res['sha256']}`", f"- 韌體：{res['firmware']}（{'已查證版本' if res['firmware_verified'] else '未查證版本：欄位單位與模式編號未驗證'}）", *chip,
              f"- 指標定義：{res['definitions']}；相對誤差與延遲只在目標 RMS ≥ {res['params']['min_target_rms_dps']} deg/s 時報告", ""]
    if not res["windows"]:
        lines.append("沒有可分析的區段（沒有解鎖且在空中的非特殊模式區段，或 RATE 樣本太少）。" if cop else "沒有可分析的區段（沒有飛行中的 Q 模式區段，或 RATE 樣本太少）。")
    for w in res["windows"]:
        s = w["sampling"]
        src = [f"視窗來源：{w['window_source']}", ""] if cop and w.get("window_source") else []
        if w.get("window_note"):
            src += [f"**注意**：{w['window_note']}", ""]
        lines += [f"## {w['label']}  {w['t0']:.1f}–{w['t1']:.1f} s（{w['duration_s']:.1f} s）", "", *src,
                  f"RATE 取樣：{s.get('rate_hz') or float('nan'):.1f} Hz（中位數），間斷 {s.get('gaps')} 次；條件：{w['conditions']}", "",
                  "| 軸 | RMSE | MAE | 峰值誤差 | 偏差 | 目標 RMS | 實際 RMS | 相關 | 延遲 (s) | 階躍 | \\|Out\\| p95 | I 平均 | LIMIT 比例 |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        quarter_note = False
        for axis, a in w["axes"].items():
            tr, lag, pid = a["tracking"], a["lag"], a["pid"] or {}
            steps = "不適用" if isinstance(a["steps"], str) else f"{len(a['steps'])} 個"
            op = (a["output"]["abs_percentiles"] or {}).get("p95")

            def f(x: Any, nd: int = 2) -> str:
                return "—" if x is None else f"{x:.{nd}f}"

            lag_s = lag.get("lag_s")
            if lag_s is None:
                lag_txt = "—"
            elif lag.get("reliable"):
                lag_txt = f"{lag_s:.3f}"
            else:
                why = "在搜尋邊界" if lag.get("at_search_edge") else f"峰值相關 {f(lag.get('corr_at_lag'))} 太低"
                lag_txt = f"（{lag_s:.3f}，不可採信：{why}）"
            if lag_s is not None and lag.get("near_quarter_period"):
                lag_txt += "※"
                quarter_note = True
            lines.append(f"| {axis} | {f(tr.get('rmse'))} | {f(tr.get('mae'))} | {f(tr.get('peak_abs_err'))} | {f(tr.get('bias'))} | "
                         f"{f(tr.get('target_rms'))} | {f(tr.get('actual_rms'))} | {f(tr.get('corr'))} | {lag_txt} | {steps} | "
                         f"{f(op, 3)} | {f(pid.get('I_mean'), 4)} | {f(pid.get('limit_frac'), 3)} |")
        if quarter_note:
            lines += ["", "※ 延遲約等於目標主頻週期的 1/4：目標由角度外環從姿態誤差算出時（機頭／姿態鎖定），這是運動學造成的相位差，**不是內迴圈延遲**；"
                          "yaw 要看內迴圈請用 `yaw` 子指令（桿脈衝與 YOut→Y）。"]
        e = w["axes"]["roll"]["bands"]["edges_hz"]
        lines += ["", f"頻帶 RMS（deg/s；{'／'.join(f'{lo:g}–{hi:g} Hz' for lo, hi in zip(e[:-1], e[1:], strict=True))}；只到取樣率一半，不是完整陀螺頻譜）：", "",
                  "| 軸 | 實際 | 目標 | 誤差 | 輸出均值（RATE.xOut） |", "|---|---|---|---|---|"]
        for axis, a in w["axes"].items():
            bd = a["bands"]
            fmt = lambda v: "／".join("—" if x is None else f"{x:.2f}" for x in v)  # noqa: E731
            lines.append(f"| {axis} | {fmt(bd['actual'])} | {fmt(bd['target'])} | {fmt(bd['error'])} | {a['output']['mean']:+.3f} |")
        att = w.get("attitude")
        if att:
            e, y = att["att_error_rms_deg"], att["yaw_change_deg"]
            lines += ["", f"姿態角誤差 RMS（ATT 目標−實際，約 {att['att_rate_hz'] or 0:.0f} Hz）：roll {e['roll']:.2f}°、pitch {e['pitch']:.2f}°、yaw {e['yaw']:.2f}°。"
                      f"yaw 在本區段的變化量：ATT.Yaw {y['att_yaw']:+.1f}°、∫RATE.Y {y['integral_rate_y']:+.1f}°（兩者應接近；差很多＝姿態估測與陀螺不一致）；"
                      f"目標：ATT.DesYaw {y['att_desyaw']:+.1f}°、∫RATE.YDes {y['integral_rate_ydes']:+.1f}°（∫YDes 遠大於實際變化＝飛機沒有照 yaw 角速率目標轉）。"]
        lines.append("")
    if res.get("segment_limitations"):
        lines += ["## 限制", ""] + [f"- {x}" for x in res["segment_limitations"]]
    return "\n".join(lines) + "\n"
