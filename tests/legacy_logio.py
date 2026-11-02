"""舊版 load_bin:逐筆 recv_match 掃描(只給測試比對「新版向量化 load_bin == 舊版逐筆掃描」)。

原本放在 core/logio.py(_legacy_load_bin / _legacy_scan / _legacy_parse_event / _legacy_available_types),
內含 3 處 mavutil;Stage 1 為了讓離線守衛的全倉掃描在 core/ 下不再有 mavlink_connection 的登記點,原樣搬到這裡
(行為一字不改;只是從 core.logio 匯入共用常數)。**只准測試使用**,正式程式碼不得匯入本模組。
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from core.dflog import EV_ARMED as _EV_ARMED, EV_DISARMED as _EV_DISARMED
from core.logio import _EVENT_SET, _MIN_SAMPLES, _RESET_FIELDS, _SCAN_TYPES, CANDIDATE_TYPES, _fix_latlng
from core.types import (EV_ARM, EV_DISARM, EV_MODE, EV_RESET, KIND_GLOBAL, KIND_NED, LogData, LogEvent,
                        TrajSource)

# ======================================================================
# 舊版:逐筆 recv_match 掃描(原樣保留,只給 tests/test_dflog.py 比對新舊結果)
# ======================================================================

def _instance_of(m) -> int | None:
    for f in ("I", "C", "Instance"):
        if hasattr(m, f):
            try:
                return int(getattr(m, f))
            except (TypeError, ValueError):
                return None
    return None


def _legacy_load_bin(path: str, progress_cb=None) -> LogData:
    """舊版 load_bin(逐筆 recv_match)。只給測試用。"""
    from pymavlink import mavutil  # 延遲載入,加快程式啟動

    mlog = mavutil.mavlink_connection(path)
    try:
        return _legacy_scan(mlog, path, progress_cb)
    finally:
        try:
            mlog.close()   # Windows 上不關會鎖住檔案
        except Exception:  # noqa: BLE001
            pass


def _legacy_scan(mlog, path: str, progress_cb) -> LogData:
    buckets: dict[tuple[str, int | None], dict[str, list]] = defaultdict(lambda: defaultdict(list))
    origin_ekf = None      # ORGN Type==0(EKF 原點,優先)
    origin_any = None
    count = 0
    arm_evs: list[LogEvent] = []     # 來自 ARM 訊息
    ev_evs: list[LogEvent] = []      # 來自 EV 10/11(沒有 ARM 訊息時才用)
    mode_evs: list[LogEvent] = []
    reset_field: dict[str, str | None] = {}            # 訊息名稱 → 重置計數欄位
    reset_last: dict[tuple[str, int | None], int] = {}
    reset_hits: list[tuple[tuple[str, int | None], float]] = []

    while True:
        m = mlog.recv_match(type=_SCAN_TYPES)
        if m is None:
            break
        name = m.get_type()
        count += 1
        if progress_cb is not None and count % 5000 == 0:
            pct = getattr(mlog, "percent", None)
            if pct is not None:
                progress_cb(int(pct))

        if name in _EVENT_SET:
            ev = _legacy_parse_event(m, name, mlog)
            if ev is not None:
                (arm_evs if name == "ARM" else ev_evs if name == "EV" else mode_evs).append(ev)
            continue

        if name == "ORGN":
            try:
                o = (float(m.Lat), float(m.Lng), float(m.Alt))
                o = (o[0] * 1e-7 if abs(o[0]) > 400 else o[0],
                     o[1] * 1e-7 if abs(o[1]) > 400 else o[1], o[2])
                if int(getattr(m, "Type", 0)) == 0:
                    origin_ekf = o
                origin_any = o
            except (AttributeError, TypeError, ValueError):
                pass
            continue

        t_us = getattr(m, "TimeUS", None)
        if t_us is None:
            continue
        key = (name, _instance_of(m))
        b = buckets[key]
        b["t"].append(float(t_us) * 1e-6)

        rf = reset_field.get(name, "")
        if rf == "":
            fields = m.get_fieldnames()
            rf = reset_field[name] = next((f for f in _RESET_FIELDS if f in fields), None)
        if rf is not None:
            try:
                rc = int(getattr(m, rf))
            except (AttributeError, TypeError, ValueError):
                rc = None
            if rc is not None:
                prev = reset_last.get(key)
                if prev is not None and rc != prev:      # 第一筆不算
                    reset_hits.append((key, float(t_us) * 1e-6))
                reset_last[key] = rc

        if hasattr(m, "Lat") and (hasattr(m, "Lng") or hasattr(m, "Lon")):
            b["lat"].append(float(m.Lat))
            b["lng"].append(float(getattr(m, "Lng", getattr(m, "Lon", 0.0))))
            b["alt"].append(float(getattr(m, "Alt", 0.0)))
            if hasattr(m, "Status"):
                b["status"].append(int(m.Status))
        elif hasattr(m, "PX"):
            b["px"].append(float(m.PX)); b["py"].append(float(m.PY)); b["pz"].append(float(m.PZ))
        elif hasattr(m, "PN"):
            b["px"].append(float(m.PN)); b["py"].append(float(m.PE)); b["pz"].append(float(m.PD))
        else:
            b["t"].pop()  # 不是位置訊息,收回

    if progress_cb is not None:
        progress_cb(100)

    # 每個訊息名稱有哪些 instance(決定顯示名稱)
    inst_map: dict[str, list] = defaultdict(list)
    for (name, inst), _ in buckets.items():
        inst_map[name].append(inst)

    sources: dict[str, TrajSource] = {}
    key_label: dict[tuple[str, int | None], str] = {}   # 實際收下的來源 → 顯示名稱
    notes: list[str] = []
    for (name, inst), b in sorted(buckets.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
        t = np.asarray(b["t"], dtype=float)
        if t.size == 0:
            continue

        label = name
        if len(inst_map[name]) > 1 or (inst not in (None, 0)):
            label = f"{name}[{inst}]"
            if name == "GPS" and inst == 1:
                label = "GPS[1] (GPS2)"

        if "lat" in b:
            kind = KIND_GLOBAL
            lat = _fix_latlng(np.asarray(b["lat"], dtype=float))
            lng = _fix_latlng(np.asarray(b["lng"], dtype=float))
            alt = np.asarray(b["alt"], dtype=float)
            cols = [lat, lng, alt]
            if "status" in b and len(b["status"]) == t.size:
                ok = np.asarray(b["status"]) >= 3
                dropped = int((~ok).sum())
                if dropped and ok.sum() >= _MIN_SAMPLES:
                    t, cols = t[ok], [c[ok] for c in cols]
                    notes.append(f"{label}:濾除 {dropped} 筆非 3D-fix 樣本")
            lat, lng, alt = cols
            ned = None
        else:
            kind = KIND_NED
            ned = np.column_stack([b["px"], b["py"], b["pz"]]).astype(float)
            lat = lng = alt = None

        # 有效值 → 時間排序 → 去除重複時間戳(內插要求嚴格遞增)
        if kind == KIND_GLOBAL:
            good = np.isfinite(t) & np.isfinite(lat) & np.isfinite(lng) & np.isfinite(alt)
        else:
            good = np.isfinite(t) & np.all(np.isfinite(ned), axis=1)
        sel = np.flatnonzero(good)
        sel = sel[np.argsort(t[sel], kind="stable")]
        if sel.size:
            ts = t[sel]
            sel = sel[np.concatenate([[True], np.diff(ts) > 1e-9])]
        t = t[sel]
        if kind == KIND_GLOBAL:
            lat, lng, alt = lat[sel], lng[sel], alt[sel]
        else:
            ned = ned[sel]

        if t.size < _MIN_SAMPLES:
            notes.append(f"{label}:樣本不足({t.size} 筆),略過")
            continue

        sources[label] = TrajSource(label, kind, t, lat=lat, lng=lng, alt=alt, ned=ned)
        key_label[(name, inst)] = label

    origin = origin_ekf or origin_any
    origin_desc = "ORGN(EKF 原點)" if origin_ekf else ("ORGN" if origin_any else "")
    if not sources:
        raise ValueError(
            "log 中找不到任何可用的位置訊息(找過 "
            + "、".join(CANDIDATE_TYPES) + ")。\n\n"
            "這份 log 實際包含的訊息型別:\n" + _legacy_available_types(mlog) + "\n\n"
            "若你的 VIO 位置記在別的訊息名稱下,請把該名稱告知或加進 "
            "core/logio.py 的 CANDIDATE_TYPES。")
    # ARM 與 EV 常同時記錄同一次解鎖:有 ARM 訊息就只用 ARM,避免重複計算
    events = (arm_evs or ev_evs) + mode_evs
    events += [LogEvent(t, EV_RESET, key_label[key]) for key, t in reset_hits if key in key_label]
    events.sort(key=lambda e: e.t)
    logdata = LogData(sources=sources, origin=origin, origin_desc=origin_desc,
                      path=path, notes=notes, events=events)
    n_seg = len(logdata.segments)
    if n_seg >= 2:
        notes.append(f"這份 log 有 {n_seg} 個 ARM 飛行段(開機到關機一份 log)— 可在時間軸選段分析")
    return logdata


def _legacy_parse_event(m, name: str, mlog) -> LogEvent | None:
    """ARM / EV / MODE 訊息 → LogEvent(不相關的 EV Id 回傳 None)。"""
    t_us = getattr(m, "TimeUS", None)
    if t_us is None:
        return None
    t = float(t_us) * 1e-6
    try:
        if name == "ARM":
            return LogEvent(t, EV_ARM if int(m.ArmState) else EV_DISARM)
        if name == "EV":
            eid = int(m.Id)
            if eid == _EV_ARMED:
                return LogEvent(t, EV_ARM)
            if eid == _EV_DISARMED:
                return LogEvent(t, EV_DISARM)
            return None
    except (AttributeError, TypeError, ValueError):
        return None
    # MODE:DFReader 在 recv_match 回傳前已依機種把編號解成名稱
    label = getattr(mlog, "flightmode", None)
    if not label or label == "UNKNOWN":
        num = getattr(m, "ModeNum", None) if "ModeNum" in m.get_fieldnames() else getattr(m, "Mode", "?")
        label = f"MODE {num}"
    return LogEvent(t, EV_MODE, str(label))


def _legacy_available_types(mlog, per_line: int = 12) -> str:
    """列出 log 中實際定義過的訊息名稱 — 找不到位置訊息時給使用者的線索。"""
    try:
        names = sorted({f.name for f in mlog.formats.values()})
    except AttributeError:
        return "(無法列出)"
    if not names:
        return "(無)"
    return "\n".join("  " + "  ".join(names[i:i + per_line])
                     for i in range(0, len(names), per_line))
