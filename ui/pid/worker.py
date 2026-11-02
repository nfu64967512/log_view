"""PID 分頁的背景工作函式(**不含 Qt**):J1 ``advisor-core`` = 機型 → 盤點 → 事件切段,逐階段用 ``ctx.partial`` 送出部分結果(GUI 不必等全部做完才有第一張圖)。

* 這個模組是離線守衛的進入點(``tests/pid_scope.py`` 的 ``GUI_ENTRIES``):它的 import 閉包(含函式內的延遲匯入)受同一份禁用清單掃描——沒有連線、序列埠、子行程。
  ``pid_advisor`` **只在函式裡**匯入(``import pid_advisor.__main__`` 要 1.65 s、867 個模組,因為 scipy;沒開 PID 分頁就不該付這個代價;分層測試強制)。
* 資料來源是 GUI 載入 .bin 時開好的 ``LogIndex``(``ld.index``):用 ``DataFlashLog.from_index`` 包它,**不再 ``LogIndex.open`` 第二次**;唯讀,從不寫檔。
* ``ctx`` 以 duck typing 使用(``check()`` / ``partial(stage, x)`` / ``progress(stage, done, total)``;GUI 傳 ``ui.jobs.JobContext``,測試可傳假的),
  取消只在階段交界(``ctx.check()``)生效。
* 模擬資料(``LogIndex.from_tables``:記憶體表格,沒有 FMT / sha256 / 位元組)不能包成 ``DataFlashLog``:只做機型偵測(``core.vehicle.facts_from_index``),
  盤點與事件切段回傳 N/A 的原因——這時只有引擎 A 的『調參』頁可用。
* 各分析是否適用看 ``pid_advisor.api.CAPS``(``capability``):不支援的機型(固定翼、直升機、未知)事件切段是 ``na``,不跑。
* J2 / J3 / J4(``run_evidence``，Stage 9):追蹤頁(rate)、馬達頁(balance)、Yaw 頁(yaw)**第一次顯示**時才各跑一次，重用 J1 算好的事件切段(``seg=``，``segment()`` 全程只算一次)，
  並放一個 ``api.SeriesSink`` 收集分析器**實際用來算的**降採樣陣列——圖直接畫它，UI 不重算任何數字。取消同樣只在交界(開跑前、跑完後)生效。
"""
from __future__ import annotations

import copy
import time
from typing import Any

from core.vehicle import KIND_QUADPLANE, detect, facts_from_index

from .session import (CORE_STAGES, EVIDENCE_KINDS, STAGE_INVENTORY, STAGE_PROFILE, STAGE_SEGMENTS, AdvisorWindow, CoreStage, Evidence,
                      InventoryModel, ProfileInfo, RateRow, Tile, UnitChip)

NOTE_SIMULATED = "模擬資料沒有 .bin 位元組(記憶體表格)：只有『調參』頁可用"
#: 單位晶片優先列出的欄位(依這個機型的訊息名展開;log 沒有的略過)
_KEY_FIELDS = (("RATE", "R"), ("RATE", "ROut"), ("ATT", "Roll"), ("{thr}", "CRt"), ("{thr}", "ThO"), ("{pid}", "P"), ("RCOU", "C1"), ("BAT", "Volt"))


def _guard(stage: str, fn) -> CoreStage:
    """階段內的例外記在這個階段的結果裡(損毀的 FMT 的 ``ValueError`` 等),不拖垮其他階段;``MemoryError`` 與取消照常往外丟。"""
    t0 = time.perf_counter()
    try:
        value = fn()
    except MemoryError:
        raise
    except Exception as e:  # noqa: BLE001
        return CoreStage(stage, error=f"{type(e).__name__}: {e}", seconds=time.perf_counter() - t0)
    return CoreStage(stage, value=value, seconds=time.perf_counter() - t0)


def profile_info(index: Any, path: str, vehicle: str | None = None) -> ProfileInfo:
    """機型 profile + 韌體標籤。``vehicle``：手動改判(``core.vehicle.KINDS`` 之一)。"""
    if not getattr(index, "is_bin_backed", False):
        return ProfileInfo(detect(facts_from_index(index), override=vehicle), "", False, True, None)
    from pid_advisor import firmware
    from pid_advisor.dflog import DataFlashLog
    log = DataFlashLog.from_index(index, path, vehicle=vehicle)       # 共用已開好的索引:不開第二份
    fw = firmware.identify(log)
    return ProfileInfo(log.profile, fw.label() if (fw.version or fw.git_hash) else "", bool(fw.verified), False, log)


def inventory_model(info: ProfileInfo) -> InventoryModel:
    """盤點產物 → 畫圖用的模型(12 個能力磚、訊息速率、log 自己宣告的單位)。數字全部來自 ``api.run_inventory`` 的 dict,這裡只重排。"""
    from pid_advisor import api, inventory
    prof = info.profile
    entry = api.run_inventory(info.log).data["files"][0]
    tiles = []
    for label, a in entry["analyses"].items():
        aid = api.analysis_id(label)                      # 不認得的標籤丟 KeyError:新增標籤要先登記穩定 id
        if a.get("na"):
            tiles.append(Tile(aid, label, "na", (), str(a.get("note", ""))))
        else:
            tiles.append(Tile(aid, label, "ok" if a["ok"] else "missing", tuple(a["missing"]), str(a.get("note", ""))))
    census = entry["messages"]
    by_msg: dict[str, list[str]] = {}
    for label, needs in inventory.needs_for(prof).items():
        aid = api.analysis_id(label)
        for msg, _fields in needs:
            ids = by_msg.setdefault(msg, [])
            if aid not in ids:
                ids.append(aid)
    rows = []
    for msg, ids in by_msg.items():
        c = census.get(msg)
        if c is None:
            rows.append(RateRow(msg, None, 0, 0, tuple(ids), False))
            continue
        rate = c.get("rate_hz_per_instance") or c.get("rate_hz")
        rows.append(RateRow(msg, float(rate) if rate else None, int(c["n"]), int(c.get("n_instances", 1)), tuple(ids), True))
    rows.sort(key=lambda r: (not r.present, -(r.rate_hz or 0.0), r.msg))
    notes = {n["field"]: str(n["note"]) for n in entry.get("field_unit_notes", [])}
    wanted: list[tuple[str, str]] = []
    for msg, fld in _KEY_FIELDS:
        msg = msg.format(thr=prof.thr_msg, pid=prof.pid_msgs.get("roll", ""))
        if msg:
            wanted.append((msg, fld))
    seen = {f"{m}.{f}" for m, f in wanted}
    for key in notes:                                     # 有單位註記的欄位一定要列出(即使不在上面的常用清單)
        if key not in seen and "." in key:
            m, _, f = key.partition(".")
            wanted.append((m, f))
    units = []
    for msg, fld in wanted:
        fi = census.get(msg, {}).get("fields", {}).get(fld)
        if fi is not None:
            units.append(UnitChip(f"{msg}.{fld}", str(fi.get("unit") or ""), fi.get("mult"), notes.get(f"{msg}.{fld}", "")))
    return InventoryModel(tuple(tiles), tuple(rows), tuple(units), entry.get("duration_s"), len(census))


def segments_product(info: ProfileInfo) -> dict[str, Any]:
    """事件切段產物(``api.run_segments(...).data``，與 CLI 的 segments.json 同一份內容)。"""
    from pid_advisor import api
    return api.run_segments(info.log).data


def advisor_windows(info: ProfileInfo, seg: dict[str, Any]) -> tuple[AdvisorWindow, ...]:
    """advisor 分析的預設視窗清單(給 header 範圍選擇器)。用分析器自己的 ``pid_advisor.rate.rate_windows``(QuadPlane：飛行中且 RATE 連續的 VTOL 段，標籤是模式名；
    多旋翼：解鎖 ∩ 空中 ∩ 非特殊模式，標籤是模式名、重複者 ``#n``，附空中證據來源)——和 ``rate.json`` 的視窗同一個函式、同一組 ``seg``。不適用的機型回空 tuple。"""
    from pid_advisor import api, rate
    prof = info.profile
    log = info.log
    if log is None or api.capability(prof, "rate") == "na":
        return ()
    import numpy as np
    rate_t = log.read("RATE", ("RDes",))["t"] if (prof.kind == KIND_QUADPLANE and log.has("RATE", ("RDes",))) else np.zeros(0)       # 多旋翼不看 RATE 連續性
    return tuple(AdvisorWindow(str(lab), float(a), float(b), str(src or "")) for a, b, lab, src in rate.rate_windows(copy.deepcopy(seg), rate_t, None, prof))


def run_evidence(kind: str, info: ProfileInfo, seg: dict[str, Any], ctx: Any, *, t0: float | None = None, t1: float | None = None) -> Evidence:
    """J2 / J3 / J4：追蹤(``rate``)、馬達(``balance``)、Yaw(``yaw``)的分析。重用共用索引與 J1 的 ``seg``；``t0`` / ``t1`` 給了就分析指定區間(絕對秒)，
    否則用分析器的預設視窗。回傳的 ``Evidence.data`` 與 ``api.run_*`` / CLI 的 JSON 是同一份內容(測試固定)。"""
    if kind not in EVIDENCE_KINDS:
        raise ValueError(f"未知的證據分析 {kind!r}(可用:{', '.join(EVIDENCE_KINDS)})")
    ctx.check()
    ctx.progress(kind, 0, 1)
    if info.log is None:
        return Evidence(kind, note=NOTE_SIMULATED, t0=t0, t1=t1)
    from pid_advisor import api
    prof = info.profile
    if api.capability(prof, kind) == "na":
        return Evidence(kind, note=prof.reason or f"{prof.label}不提供這項分析", t0=t0, t1=t1, level="na")
    sink = api.SeriesSink()
    start = time.perf_counter()
    if kind == "rate":
        prod = api.run_rate(info.log, t0=t0, t1=t1, seg=seg, sink=sink)
    elif kind == "balance":
        prod = api.run_balance(info.log, t0=t0, t1=t1, seg=seg, sink=sink)
    else:
        prod = api.run_yaw(info.log, t0=t0, t1=t1, seg=seg, sink=sink)
    ctx.check()
    notes: dict[int, str] = {}
    if kind == "balance":                              # balance 的產物沒有 window_note；落地尾巴警告用分析器自己的函式(rate.tail_note，rate / yaw 的 window_note 同一個)
        from pid_advisor import rate
        for i, w in enumerate(prod.data.get("windows", [])):
            n = rate.tail_note(float(w["t0"]), float(w["t1"]), seg)
            if n:
                notes[i] = n
    ctx.progress("done", 1, 1)
    return Evidence(kind, prod.data, sink, notes, "", t0, t1, time.perf_counter() - start, api.capability(prof, kind))


def run_core(index: Any, path: str, ctx: Any, *, vehicle: str | None = None) -> dict[str, float]:
    """J1：機型 → 盤點 → 事件切段。回傳各階段秒數；每個階段結束就 ``ctx.partial(stage, CoreStage)``。"""
    total = len(CORE_STAGES)
    ctx.check()
    ctx.progress(STAGE_PROFILE, 0, total)
    st = _guard(STAGE_PROFILE, lambda: profile_info(index, path, vehicle))
    ctx.partial(STAGE_PROFILE, st)
    timings = {STAGE_PROFILE: st.seconds}
    if not st.ok:
        raise RuntimeError(f"機型偵測失敗：{st.error}")
    info: ProfileInfo = st.value
    if info.simulated:                # 模擬資料:不載入 pid_advisor(也用不到),盤點與事件切段都是 N/A
        for stage in (STAGE_INVENTORY, STAGE_SEGMENTS):
            ctx.check()
            ctx.partial(stage, CoreStage(stage, note=NOTE_SIMULATED))
        ctx.progress("done", total, total)
        return timings
    from pid_advisor import api       # 函式內匯入(延遲)
    ctx.check()
    ctx.progress(STAGE_INVENTORY, 1, total)
    st = _guard(STAGE_INVENTORY, lambda: inventory_model(info))
    ctx.partial(STAGE_INVENTORY, st)
    timings[STAGE_INVENTORY] = st.seconds
    ctx.check()
    ctx.progress(STAGE_SEGMENTS, 2, total)
    prof = info.profile
    if api.capability(prof, "segments") == "na":
        st = CoreStage(STAGE_SEGMENTS, note=prof.reason or f"{prof.label}不提供事件切段")
    else:
        st = _guard(STAGE_SEGMENTS, lambda: segments_product(info))
        if st.ok:                                    # header 的範圍選擇器要列出 advisor 視窗；算不出來不拖垮事件頁(只是選擇器少了那幾項)
            wins = _guard("windows", lambda: advisor_windows(info, st.value))
            st = CoreStage(STAGE_SEGMENTS, st.value, st.error, st.note, st.seconds + wins.seconds, wins.value if wins.ok else ())
    ctx.partial(STAGE_SEGMENTS, st)
    timings[STAGE_SEGMENTS] = st.seconds
    ctx.progress("done", total, total)
    return timings
