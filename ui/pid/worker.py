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
* Stage 10:各產物的 **Markdown 一併保留**(``CoreStage.md`` / ``InventoryModel.md`` / ``Evidence.md``,與 CLI 的 ``<stem>.md`` 逐字相同;匯出與報告用);
  參數頁的背景工作 ``log_params``(log 內的調參參數與飛行中變更)、``param_file``(載入的 .param == CLI ``pid params``,另算檔案 → log 的差異)、
  ``firmware_choices``(參數名清單的選項)。這裡不匯入任何新的 ``ui.pid.*`` 模組(離線守衛釘住了 worker 的閉包)。
* Stage 11:比較頁的 ``rate_of_file``(『vs 另一份 .bin』:另一份 log 自己開索引、跑完就關,不取代目前的 log)與 ``compare_rates``(J5,
  兩份 rate 結果交給不變的分析器 ``compare``)。
"""
from __future__ import annotations

import copy
import time
from typing import Any

from core.vehicle import KIND_QUADPLANE, detect, facts_from_index

from .session import (CORE_STAGES, EVIDENCE_KINDS, STAGE_INVENTORY, STAGE_PROFILE, STAGE_SEGMENTS, AdvisorWindow, CoreStage, Evidence,
                      InventoryModel, LogParams, ParamFileResult, ParamRow, ProfileInfo, RateRow, Tile, UnitChip)

NOTE_SIMULATED = "模擬資料沒有 .bin 位元組(記憶體表格)：只有『調參』頁可用"
NOTE_NO_PARM = "這份 log 沒有 PARM(參數紀錄)"
LOG_PARAMS_LABEL = "log 內參數"          # ``paramfile.from_params`` 的顯示名(差異的 b 端)
#: 參數頁的名單選項(``--firmware`` 的值);``57591cb`` 是 ``copter-4.6.1``、``3fc7011`` 是 ``plane-4.6.3`` 的別名(同一份檔),不重複列
FIRMWARE_KEYS = ("874611a", "plane-4.6.3", "copter-4.6.1")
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
    """盤點產物 → 畫圖用的模型(12 個能力磚、訊息速率、log 自己宣告的單位)。數字全部來自 ``api.run_inventory`` 的 dict,這裡只重排;
    產物 dict 與 Markdown 原樣放在 ``data`` / ``md``(摘要卡與匯出用)。"""
    from pid_advisor import api, inventory
    prof = info.profile
    prod = api.run_inventory(info.log)
    entry = prod.data["files"][0]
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
    return InventoryModel(tuple(tiles), tuple(rows), tuple(units), entry.get("duration_s"), len(census), data=prod.data, md=prod.md)


def segments_product(info: ProfileInfo) -> dict[str, Any]:
    """事件切段產物(``api.run_segments(...).data``，與 CLI 的 segments.json 同一份內容)。"""
    from pid_advisor import api
    return api.run_segments(info.log).data


def segments_md(data: dict[str, Any]) -> str:
    """事件切段產物 → 它的 Markdown。``api._segments_md`` 是 ``api.run_segments(...).md`` 的**同一個**產生函式(``api._segments_product``),
    所以與 CLI 的 segments.md 逐字相同(測試固定);事件切段只算一次(``segments_product``),不為了 Markdown 再跑一次。"""
    from pid_advisor import api
    return api._segments_md(data)


def firmware_choices() -> tuple[tuple[str, str], ...]:
    """參數頁『名單』下拉的選項:``(--firmware 的值, 名單出處說明)``,取自 ``pid_advisor.firmware.PARAM_LIST_SOURCE``(別名 ``57591cb`` 不重複列)。
    GUI 預設**不選任何名單**(D7:不替 4.6.3 的 log 默默套 874611a 的名單)。"""
    from pid_advisor import firmware
    return tuple((k, str(firmware.PARAM_LIST_SOURCE[k]["label"])) for k in FIRMWARE_KEYS)


def log_params(info: ProfileInfo) -> LogParams:
    """log 內的調參相關參數(``DataFlashLog.params()`` 的最後值,依 ``paramfile.groups_for(profile)`` 分組)與飛行中變更。
    數值文字用分析器的 ``f32.fmt_param``(與 ``params`` 報告同一個格式);模擬資料 / 沒有 PARM → ``LogParams((), note=原因)``。"""
    if info.log is None:
        return LogParams((), note=NOTE_SIMULATED)
    from pid_advisor import f32, paramfile
    last, changes = info.log.params()
    if not last:
        return LogParams((), note=NOTE_NO_PARM)
    groups = paramfile.groups_for(info.profile)
    by_group = paramfile.grouped(paramfile.from_params(last, LOG_PARAMS_LABEL), groups)
    def fmt(v: Any) -> str:
        try:
            return f32.fmt_param(float(v))
        except (TypeError, ValueError):            # 非有限的值(NaN / inf):分析器的格式化拒絕,這裡只顯示破折號
            return "—"

    hist: dict[str, list[tuple[float, str, str]]] = {}
    for c in changes:
        hist.setdefault(str(c["name"]).upper(), []).append((float(c["t"]), fmt(c["old"]), fmt(c["new"])))
    rows: list[ParamRow] = []
    for label, _prefixes in groups:
        for name, v in sorted(by_group.get(label, {}).items()):
            rows.append(ParamRow(name, label, float(v), fmt(v), tuple(hist.get(name, ()))))
    return LogParams(tuple(rows), n_params=len(last), n_changes=sum(1 for r in rows if r.changes))


def param_file(info: ProfileInfo, path: str, firmware: str | None, against: str | None = None) -> ParamFileResult:
    """載入一份 .param:``api.run_params(path, firmware=…, against=…)``(不帶 ``vehicle`` ⇒ 與 CLI ``pid params <path> [--against B] [--firmware X]`` 逐位元相同),
    另算**檔案 → log** 的差異 ``paramfile.diff(檔案, log 內參數, groups_for(profile))``(相對變化 = (log − 檔案)／|檔案|;log 沒有 PARM 或是模擬資料時為 None)。
    例外照常往外丟(背景工作的 ``failed``)。只讀檔,不寫任何東西。"""
    from pid_advisor import api, paramfile
    prod = api.run_params(path, firmware=firmware, against=against)
    log_diff = None
    if info.log is not None:
        last, _changes = info.log.params()
        if last:
            log_diff = paramfile.diff(paramfile.parse(path), paramfile.from_params(last, LOG_PARAMS_LABEL), paramfile.groups_for(info.profile))
    return ParamFileResult(str(path), str(against) if against else None, firmware, prod.data, prod.md, log_diff)


def rate_of_file(path: str, ctx: Any) -> tuple[dict[str, Any], str]:
    """比較頁的『vs 另一份 .bin』(Stage 11,D12c):對**另一份** log 跑 rate(預設視窗、預設 ``max_lag_s`` 0.5,與 J2 相同)。
    ``api.run_rate(path)`` 自己開 ``DataFlashLog(Path)``(``LogIndex.open_dataflash``),用完由 ``api._use_log`` 關掉——**不碰目前的 log**、不取代它;
    回傳 ``(產物 dict, Markdown)``(純資料,不帶索引)。取消只在開跑前、跑完後生效。"""
    ctx.check()
    ctx.progress("rate", 0, 1)
    from pid_advisor import api
    prod = api.run_rate(str(path))
    ctx.check()
    ctx.progress("done", 1, 1)
    return prod.data, prod.md


def compare_rates(before: dict[str, Any], after: dict[str, Any], ctx: Any) -> tuple[dict[str, Any], str]:
    """J5 ``advisor-compare``:兩份 rate 結果(純 dict)交給**不變的**分析器 ``api.run_compare``(``compare.compare`` + ``to_report``)。
    跨機型照分析器的規則拒絕(``refused: true`` 與原因);回傳 ``(產物 dict, Markdown)``,與 CLI ``pid compare`` 同一份內容。"""
    ctx.check()
    ctx.progress("compare", 0, 1)
    from pid_advisor import api
    prod = api.run_compare(before, after)
    ctx.progress("done", 1, 1)
    return prod.data, prod.md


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
    return Evidence(kind, prod.data, sink, notes, "", t0, t1, time.perf_counter() - start, api.capability(prof, kind), prod.md)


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
            md = _guard("md", lambda: segments_md(st.value))         # Markdown 產生失敗(例:測試替換的產物缺欄位)只是少了報告的這一節
            st = CoreStage(STAGE_SEGMENTS, st.value, st.error, st.note, st.seconds + wins.seconds, wins.value if wins.ok else (),
                           md.value if md.ok else "")
    ctx.partial(STAGE_SEGMENTS, st)
    timings[STAGE_SEGMENTS] = st.seconds
    ctx.progress("done", total, total)
    return timings
