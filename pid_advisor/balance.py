"""懸停的「持續補償」：各升力馬達輸出分配、rate PID 的 I 項平均、yaw 偏置（``RATE.YOut``）。

用途：官方流程與調參原則都要求「I 不能掩蓋機械問題」——持續偏離零的 I 項與不對稱的馬達輸出，先查重心、馬達與槳、機臂對正、ESC，再談增益。
這個模組只量「有多不對稱」，**不判定原因**（重心偏移、某顆馬達／槳／ESC 效率不同、安裝角都會造成同樣的圖樣）。

**機型感知**（``VehicleProfile``，見 ``core.vehicle``）：QuadPlane 與多旋翼走同一份數值程式，只有『參數名、訊息名、視窗』依機型：

- 馬達通道：從 Log 內 PARM 的 ``SERVOn_FUNCTION``（33–40＝Motor1–8、82–85＝Motor9–12；874611a ``SRV_Channel.h:82-129``）找出各馬達在哪個 ``RCOU.Cn``。
- 幾何：``core.vehicle.FRAMES`` 裡**已查證**的框架（quad / hexa 的 + 與 X；QuadPlane 讀 ``Q_FRAME_CLASS/TYPE``、多旋翼讀 ``FRAME_CLASS/TYPE``，由 ``profile.frame`` 決定前綴）。
  馬達**依力臂符號分群**（``pid_advisor.frames``）：前＝cos(角度)>0、右＝sin(角度)>0、CCW 組；力臂為 0 的馬達（hexa X 的 M1／M2 沒有俯仰力臂）不進該組，輸出載明。
  馬達清單＝該框架的**全部**馬達（hexa 是 6 顆，不再寫死 1–4）；框架的馬達沒有全部對到 ``SERVOn_FUNCTION`` 時只給逐顆輸出。
  未查證的框架（Octa / Deca / Y6 / Tri / H / V / BF / DJI / CW-X、傾轉、尾座）：只給所有對得到的馬達的逐顆統計，不算不平衡（``imbalance_us`` 為 ``None``），寫『幾何未查證』。
- 區段：預設用 ``segments`` 切出的 ``steady_hover``（rate RMS 小、爬升率小的懸停），另給「所有飛行區段」（``rate.rate_windows``：QuadPlane＝RATE 連續的 VTOL 段，
  多旋翼＝空中且非特殊模式）；也可指定時間。I 項走 ``profile.pid_msgs``（PIQx／PIDx）、油門走 ``profile.thr_msg``（QTUN／CTUN）。
- 輸出是 PWM（µs）與「PWM 在 ``MOT_PWM_MIN``–``MOT_PWM_MAX``（QuadPlane ``Q_M_``）之間的比例」。比例不等於推力（推力曲線非線性，見 ``*_THST_EXPO``）。
  多旋翼的 ``MOT_PWM_MIN/MAX`` 沒設（0）時，退而用該馬達通道的 ``SERVOn_MIN/MAX``（未查證，輸出的 ``pwm_range.source`` 載明）。

**輸出形狀**：QuadPlane 沿用現行形狀（``frame`` 用 ``Q_FRAME_*`` 與 ``quad_x``；Hero 黃金逐位元不變，只多頂層 ``vehicle``）；Quad X 的 QuadPlane 沒有額外的鍵。
多旋翼（以及非 Quad X 的 QuadPlane）多 ``geometry`` 區塊（每顆馬達的角度、旋向、力臂與分群）與 ``pwm_range``；多旋翼的 ``frame`` 用 ``FRAME_CLASS／FRAME_TYPE``；
算不出不平衡時多旋翼的視窗明寫 ``"imbalance_us": null``。

``sink``（選配）：給了就把**實際用來算的**每個視窗的馬達輸出時間序列（降採樣）放進去（鍵 ``("balance", 視窗索引)``）；不改任何輸出。
"""

from __future__ import annotations

from typing import Any

import numpy as np

from core.vehicle import KIND_COPTER, KIND_QUADPLANE, VehicleProfile
from pid_advisor import firmware as fwmod
from pid_advisor import frames
from pid_advisor.dflog import DataFlashLog, MissingData
from pid_advisor.frames import MOTOR_FUNCTION_SOURCE, QUAD_X, QUAD_X_SOURCE   # noqa: F401  （舊的公開名稱:balance.QUAD_X / QUAD_X_SOURCE / MOTOR_FUNCTION_SOURCE）
from pid_advisor.rate import rate_windows, window_prefix
from pid_advisor.segments import segment

__all__ = ["MOTOR_FUNCTION_SOURCE", "QUAD_X", "QUAD_X_SOURCE", "analyze", "motor_channels", "to_report"]

#: 沒有幾何時最多列幾顆馬達(SERVOn_FUNCTION 33–40＝Motor1–8、82–85＝Motor9–12)
MAX_MOTORS = 12


def motor_channels(params: dict[str, float], max_motor: int = MAX_MOTORS) -> dict[int, int]:
    """馬達編號（1 起）→ servo 通道（1 起），依 ``SERVOn_FUNCTION``。"""
    out: dict[int, int] = {}
    for n in range(1, 33):
        fn = params.get(f"SERVO{n}_FUNCTION")
        if fn is None:
            continue
        fn = int(fn)
        motor = fn - 32 if 33 <= fn <= 40 else (fn - 81 + 8 if 82 <= fn <= 85 else None)
        if motor is not None and motor <= max_motor:
            out[motor] = n
    return dict(sorted(out.items()))


def _window(d: dict[str, np.ndarray], t0: float, t1: float) -> dict[str, np.ndarray]:
    m = (d["t"] >= t0) & (d["t"] <= t1)
    return {k: v[m] for k, v in d.items()}


def _pwm_range(params: dict[str, float], prof: VehicleProfile, chans: dict[int, int], listed: tuple[int, ...]) -> dict[str, Any]:
    """PWM 範圍：``<mot>PWM_MIN/MAX``（有效時）；多旋翼沒設就退到各馬達通道的 ``SERVOn_MIN/MAX``。回 ``{'lo', 'hi', 'source', 'per_channel'}``。"""
    lo, hi = params.get(prof.p("mot", "PWM_MIN")), params.get(prof.p("mot", "PWM_MAX"))
    if lo is not None and hi is not None and hi > lo:
        return {"lo": lo, "hi": hi, "source": f"{prof.mot}PWM_MIN/MAX", "per_channel": None}
    if prof.kind == KIND_COPTER:
        per = {m: (params.get(f"SERVO{chans[m]}_MIN"), params.get(f"SERVO{chans[m]}_MAX")) for m in listed if m in chans}
        per = {m: (a, b) for m, (a, b) in per.items() if a is not None and b is not None and b > a}
        if per:
            return {"lo": None, "hi": None, "source": "SERVOn_MIN/MAX（MOT_PWM_MIN/MAX 沒設；未查證這個韌體是否以此為 0% / 100%）", "per_channel": per}
    return {"lo": None, "hi": None, "source": None, "per_channel": None}


def _frac_range(rng: dict[str, Any], m: int) -> tuple[float, float] | None:
    if rng["per_channel"] is not None:
        return rng["per_channel"].get(m)
    if rng["lo"] is not None and rng["hi"] is not None and rng["hi"] > rng["lo"]:
        return rng["lo"], rng["hi"]
    return None


def _balance_one(rcou: dict[str, np.ndarray], chans: dict[int, int], listed: tuple[int, ...], groups: frames.MotorGroups | None,
                 rng: dict[str, Any], t0: float, t1: float, explicit_null: bool) -> tuple[dict[str, Any], dict[str, np.ndarray]] | None:
    r = _window(rcou, t0, t1)
    if r["t"].size < 5:
        return None
    motors: dict[int, dict[str, float]] = {}
    for m in listed:
        if m not in chans:
            continue
        v = r[f"C{chans[m]}"].astype(float)
        motors[m] = {"channel": chans[m], "mean_us": float(v.mean()), "std_us": float(v.std()), "min_us": float(v.min()), "max_us": float(v.max())}
        fr = _frac_range(rng, m)
        if fr is not None:
            motors[m]["mean_frac"] = float((v.mean() - fr[0]) / (fr[1] - fr[0]))
    out: dict[str, Any] = {"t0": t0, "t1": t1, "duration_s": t1 - t0, "motors": motors}
    if groups is not None and all(m in motors for m in groups.all):
        out["imbalance_us"] = frames.imbalance({m: motors[m]["mean_us"] for m in motors}, groups)
    elif explicit_null:
        out["imbalance_us"] = None
    return out, r


def _terms(log: DataFlashLog, prof: VehicleProfile, t0: float, t1: float) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for axis in ("roll", "pitch", "yaw"):
        msg = prof.pid_msgs[axis]
        if log.has(msg, ("I",)):
            d = _window(log.read(msg, ("I",)), t0, t1)
            if d["t"].size:
                out[f"{axis}_I_mean"] = float(np.mean(d["I"]))
    if log.has("RATE", ("ROut", "POut", "YOut")):
        d = _window(log.read("RATE", ("ROut", "POut", "YOut")), t0, t1)
        if d["t"].size:
            out.update(roll_out_mean=float(np.mean(d["ROut"])), pitch_out_mean=float(np.mean(d["POut"])), yaw_out_mean=float(np.mean(d["YOut"])))
    tm = prof.thr_msg
    if log.has(tm, ("ThO", "ThH")):
        d = _window(log.read(tm, ("ThO", "ThH")), t0, t1)
        if d["t"].size:
            out[f"{tm.lower()}_tho_mean"] = float(np.mean(d["ThO"]))
            out[f"{tm.lower()}_thh_mean"] = float(np.mean(d["ThH"]))
    return out


def _unsupported(res: dict[str, Any], prof: VehicleProfile) -> dict[str, Any]:
    res["error"] = f"不支援的機型（{prof.label}）：{prof.reason}"
    res["unsupported"] = True
    return res


def analyze(log: DataFlashLog, *, t0: float | None = None, t1: float | None = None, seg: dict[str, Any] | None = None, sink: Any = None) -> dict[str, Any]:
    """``seg``：已經算好的 ``segments.segment(log)`` 結果（只讀；不給就自己算）。``sink``：選配的圖表資料收集器（``put(key, arrays, **meta)``；不改輸出）。"""
    fw = fwmod.identify(log)
    prof = log.profile
    legacy = prof.kind == KIND_QUADPLANE                       # QuadPlane 的輸出形狀沿用現行（Hero 黃金）
    geom = prof.geometry if prof.supported else None
    quad_x_plane = legacy and geom is not None and (geom.frame_class, geom.frame_type) == (1, 1)
    res: dict[str, Any] = {"file": str(log.path), "sha256": log.sha256, "firmware": fw.label(), "firmware_verified": fw.verified, "vehicle": prof.to_dict(),
                           "geometry_source": frames.geometry_source(geom), "channel_source": MOTOR_FUNCTION_SOURCE, "windows": [], "limitations": []}
    try:
        log.require("RCOU")
    except MissingData as e:
        res["error"] = str(e)
        return res
    params, _changes = log.params()
    chans = motor_channels(params)
    res["motor_channels"] = chans
    if not params:
        res["limitations"].append("Log 沒有 PARM：找不到 SERVOn_FUNCTION，無法知道哪個 RCOU 通道是哪顆馬達")
        return res
    if not prof.supported:                                 # 資料齊全但機型不支援(固定翼、直升機、未知):明示 N/A 與原因,不用錯誤的假設分析
        return _unsupported(res, prof)
    groups = frames.groups_of(geom) if geom is not None else None
    listed = groups.all if groups is not None else tuple(chans)
    missing = [m for m in listed if m not in chans]
    if missing:
        res["limitations"].append(f"SERVOn_FUNCTION 沒有指到 Motor{missing}：只能分析有對應的馬達")
    if geom is None and not chans:
        res["limitations"].append("SERVOn_FUNCTION 沒有指到任何馬達（Motor1–12）：沒有逐顆輸出可給")
    if geom is not None and any(m not in listed for m in chans):
        extra = [m for m in chans if m not in listed]
        res["limitations"].append(f"SERVOn_FUNCTION 指到 {geom.name} 沒有的 Motor{extra}：不進分群與逐顆統計")
    cls, typ = params.get(prof.p("frame", "FRAME_CLASS")), params.get(prof.p("frame", "FRAME_TYPE"))
    cls_i, typ_i = (None if x is None else int(x) for x in (cls, typ))
    if legacy:
        res["frame"] = {"Q_FRAME_CLASS": cls, "Q_FRAME_TYPE": typ, "quad_x": cls == 1 and typ == 1}
    else:
        res["frame"] = {"FRAME_CLASS": cls_i, "FRAME_TYPE": typ_i, "frame_text": geom.name if geom is not None else prof.frame_text, "geometry_verified": geom is not None}
    if geom is None:
        why = (f"{prof.lift_layout} 型 QuadPlane" if prof.lift_layout not in ("", "fixed_lift") else
               f"框架（{prof.frame}FRAME_CLASS={cls_i}、{prof.frame}FRAME_TYPE={typ_i}{'；' + prof.frame_text if prof.frame_text else ''}）")
        res["limitations"].append(f"{why}的馬達幾何未查證（FRAMES 只有 quad / hexa 的 + 與 X）：只給逐顆輸出，不算前後左右與旋向差異")
    rng = _pwm_range(params, prof, chans, listed)
    if not quad_x_plane:
        res["geometry"] = frames.geometry_block(geom)
        res["pwm_range"] = {"lo": rng["lo"], "hi": rng["hi"], "source": rng["source"],
                            "per_channel": None if rng["per_channel"] is None else {str(m): list(v) for m, v in rng["per_channel"].items()}}
        if rng["source"] is None:
            res["limitations"].append(f"{prof.mot}PWM_MIN/MAX 沒設或無效" + ("且沒有 SERVOn_MIN/MAX 可退" if prof.kind == KIND_COPTER else "") + "：只給 PWM（µs），不給輸出比例")
    rcou = log.read("RCOU")
    seg = seg if seg is not None else segment(log)
    res["segment_limitations"] = seg["limitations"]
    wins: list[tuple[float, float, str]] = []
    if t0 is not None or t1 is not None:
        span = log.time_span() or (0.0, 0.0)
        wins.append((t0 if t0 is not None else span[0], t1 if t1 is not None else span[1], "指定區間"))
    else:
        for s in seg["segments"]:
            if s["kind"] == "steady_hover":
                wins.append((s["start_s"], s["end_s"], "steady_hover"))
        if log.has("RATE"):
            rt = log.read("RATE", ("RDes",))["t"]
            wins += [(a, b, f"{window_prefix(prof)}{label}") for a, b, label, _src in rate_windows(seg, rt, None, prof)]
    for a, b, label in wins:
        got = _balance_one(rcou, chans, listed, groups, rng, a, b, explicit_null=not legacy)
        if got is None:
            continue
        one, r = got
        one["label"] = label
        one["terms"] = _terms(log, prof, a, b)
        if sink is not None:
            sink.put(("balance", len(res["windows"])), {"t": r["t"], **{f"M{m}": r[f"C{chans[m]}"].astype(float) for m in one["motors"]}},
                     label=label, t0=a, t1=b, unit="µs", motors=sorted(one["motors"]))
        res["windows"].append(one)
    # 所有 steady_hover 區段合計（依長度加權）
    hov = [w for w in res["windows"] if w["label"] == "steady_hover" and w.get("imbalance_us")]
    if hov:
        tot = sum(w["duration_s"] for w in hov)
        agg: dict[str, Any] = {"n_segments": len(hov), "duration_s": tot, "imbalance_us": {}, "terms": {}}
        for k in hov[0]["imbalance_us"]:
            if k != "note":
                vals = [w["imbalance_us"][k] for w in hov]
                agg["imbalance_us"][k] = None if any(v is None for v in vals) else float(sum(w["imbalance_us"][k] * w["duration_s"] for w in hov) / tot)
        for k in hov[0]["terms"]:
            if all(k in w["terms"] for w in hov):
                agg["terms"][k] = float(sum(w["terms"][k] * w["duration_s"] for w in hov) / tot)
        res["steady_hover_weighted"] = agg
    return res


def to_report(res: dict[str, Any]) -> str:
    lines = [f"# 懸停的持續補償：{res['file']}", ""]
    if res.get("error"):
        return "\n".join(lines + [f"**無法分析**：{res['error']}"]) + "\n"
    veh = res.get("vehicle") or {}
    fr = res.get("frame")                                          # Log 沒有 PARM 時還沒有 frame（analyze 在那之前就回傳了）
    legacy = fr is not None and "quad_x" in fr                     # QuadPlane 的現行形狀（Hero 黃金）
    chips = [] if veh.get("kind") == KIND_QUADPLANE or not veh else [f"- 機型：{veh.get('label', '')} {veh.get('frame_text', '')}".rstrip()]
    if fr is None:
        frame_line = []
    elif legacy:
        frame_line = [f"- 幾何：{fr}；{res['geometry_source'] or '幾何未查證'}"]
    else:
        where = f"{fr['frame_text'] or '未知框架'}（FRAME_CLASS={fr['FRAME_CLASS']}、FRAME_TYPE={fr['FRAME_TYPE']}）"
        frame_line = [f"- 幾何：{where}；{res['geometry_source']}" if fr["geometry_verified"] else f"- 幾何：{where}：未查證"]
    lines += [f"- sha256：`{res['sha256']}`", f"- 韌體：{res['firmware']}", *chips,
              f"- 馬達通道（SERVOn_FUNCTION；{res['channel_source']}）：" + "、".join(f"Motor{m}＝RCOU.C{c}" for m, c in res.get("motor_channels", {}).items()),
              *frame_line,
              "- **這份只量「有多不對稱」，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。", ""]
    geo = res.get("geometry") or {}
    if geo.get("verified"):
        lines += [f"- 分群（依力臂符號）：{frames.describe_groups(_groups_from_block(geo))}", ""]
    for x in res.get("limitations", []):
        lines.append(f"- 限制：{x}")
    f = lambda v, nd=0: "—" if v is None else f"{v:.{nd}f}"  # noqa: E731
    cols = set(range(1, 5)) if legacy else set()                   # 現行 QuadPlane 的表固定有 M1–M4 四欄（沒對到的列 —）
    cols |= {m for w in res["windows"] for m in w["motors"]} | {int(k) for k in geo.get("motors", {})}
    ms = sorted(cols)
    hdr = (f"| 區段 | 時間 s | {' | '.join(f'M{m}' for m in ms)} | 前−後 µs | 右−左 µs | CCW−CW µs | 最大−最小 µs | roll I | pitch I | yaw I | YOut 均值 |",
           "|---|---|" + "---|" * len(ms) + "---|---|---|---|---|---|---|---|")
    lines += ["", *hdr]
    for w in res["windows"]:
        mt = w["motors"]
        imb = w.get("imbalance_us") or {}
        tm = w["terms"]
        lines.append(f"| {w['label']} | {w['t0']:.1f}–{w['t1']:.1f} | " + " | ".join(f(mt.get(m, {}).get("mean_us")) for m in ms)
                     + f" | {f(imb.get('front_minus_rear'))} | {f(imb.get('right_minus_left'))} | {f(imb.get('ccw_minus_cw'))} | {f(imb.get('spread_max_minus_min'))}"
                     + f" | {f(tm.get('roll_I_mean'), 3)} | {f(tm.get('pitch_I_mean'), 3)} | {f(tm.get('yaw_I_mean'), 3)} | {f(tm.get('yaw_out_mean'), 3)} |")
    agg = res.get("steady_hover_weighted")
    if agg:
        i, tm = agg["imbalance_us"], agg["terms"]
        lines += ["", f"steady_hover 合計（{agg['n_segments']} 段，共 {agg['duration_s']:.0f} s，依長度加權）：前−後 {f(i['front_minus_rear'])} µs、右−左 {f(i['right_minus_left'])} µs、"
                  f"CCW−CW {f(i['ccw_minus_cw'])} µs、最大−最小 {f(i['spread_max_minus_min'])} µs；roll／pitch／yaw I 平均 "
                  f"{f(tm.get('roll_I_mean'), 3)}／{f(tm.get('pitch_I_mean'), 3)}／{f(tm.get('yaw_I_mean'), 3)}；`RATE.YOut` 均值 {f(tm.get('yaw_out_mean'), 3)}。"]
    lines += ["", "註：`RATE.YOut` 的官方判讀（無風、無桿量懸停時超過 0.1 要修機構）見 `pid_advisor/knowledge/official_docs_notes.md` §2 Step 8；"
              "只有「無風、無桿量」的懸停才適用，打桿或有風的區段只能當參考。"]
    return "\n".join(lines) + "\n"


def _groups_from_block(geo: dict[str, Any]) -> frames.MotorGroups:
    g = geo["groups"]
    allm = tuple(sorted(int(k) for k in geo["motors"]))
    return frames.MotorGroups(all=allm, **{k: tuple(g[k]) for k in ("front", "rear", "right", "left", "ccw", "cw", "no_pitch_arm", "no_roll_arm")})
