"""PID 顧問的**無頭 API**（整合計畫第 7、9 節 Stage 5）：命令列與（之後的）GUI 分頁共用的唯一入口，沒有 Qt、沒有 matplotlib、不印東西。

``run_*`` 各回一個 ``Product(stem, data, md)``——``data`` 與 ``md`` 就是 ``python -m pid_advisor <子指令>`` 寫出的 JSON 與 Markdown（逐位元相同，
Hero 十個產品經 CLI 與經這裡都對上黃金母帶）。讀 .BIN 的 ``run_*`` 吃路徑（自己開、用完關）或**已經開好的** ``DataFlashLog``（不關它）；
``params`` / ``compare`` 沒有 log，吃檔案路徑（``compare`` 也吃已載入的 dict）。

``analyze_all(log, opts, want, ctx)``：同一份 log **只開一次**、``segments.segment()`` **只算一次**（以前 rate / balance / yaw 各自重算，1 GB 的 log 每次 3.6 s），
依序跑 ``inventory → segments → rate → balance → yaw``（可用 ``want`` 選），結果等於各子指令之和。階段之間檢查 ``RunContext`` 的取消旗標
（沒有『分析到一半』的取消：已經開始的階段會跑完）；取消丟 ``Cancelled``（``BaseException``，先例 ``core.logio._Cancelled``：不會被『except Exception』吞掉）；
``analyze_all`` 本身不寫任何檔案，所以取消不會留下半截輸出。某個階段丟例外（例如損毀的 FMT 的 ``ValueError``）記進 ``AllRun.errors``，其餘階段照跑。

``CAPS[機型][分析]`` 是能力標示（``full`` / ``prelim`` / ``draft`` / ``na``），給 GUI 與盤點磚讀；**它不是閘門**：``run_*`` 不依它拒絕（命令列行為不變），
多旋翼的 balance 是 ``full``（Stage 7：hexa 幾何有資料守門）；rate / yaw / params / compare 是 ``prelim``：rate（Stage 7）沒有真實的多旋翼階躍測試、yaw（Stage 8）的串級模型只在 QuadPlane 實機與合成資料上驗證過
（多旋翼上的有效性未驗證）、params 的多旋翼名單**取自 log 不是原始碼**、compare 比的就是 rate 的數字。
``RunContext.sink`` 給了 ``SeriesSink`` 時，rate / balance / yaw 把**實際用來算的**（降採樣後的）陣列放進去，給 GUI 畫圖用（yaw：誤差 / 帶通誤差與其自相關）；它只收集、不改任何分析結果（sink 開 == sink 關，JSON 逐位元相同）。
``write_files`` / ``write_all`` 寫檔（``json.dumps(ensure_ascii=False, indent=1, default=str)``，與 CLI 同一組位元組）；``check_output_dir`` 在分析**之前**確認輸出目錄可用
（不是輸入檔所在目錄、目錄裡沒有原始 DataFlash log、真的寫得進去），違反丟 ``ValueError``（CLI 轉成 ``SystemExit``）。

離線唯讀（計畫第 6 節）：這個模組在 PID 路徑的 import 閉包內（``tests/pid_scope.py``），沒有任何登記的連線／行程入口；只經 ``DataFlashLog`` 讀檔，寫檔只有 ``write_files``。
"""

from __future__ import annotations

import contextlib
import copy
import json
import os
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np

from core.vehicle import KIND_COPTER, KIND_HELI, KIND_PLANE, KIND_QUADPLANE, KIND_UNKNOWN, KINDS, VehicleProfile
from pid_advisor import DEFAULT_OUT_ROOT, balance, compare, inventory, paramfile, rate, segments, yawloop
from pid_advisor.dflog import DataFlashLog, is_dataflash_bin

__all__ = ["ANALYSES", "ANALYSIS_ID", "CAPS", "LEVELS", "LOG_STAGES", "VEHICLE_CHOICES", "AllRun", "AnalysisOptions", "Cancelled", "Product", "RunContext", "SeriesSink",
           "analysis_id", "analyze_all", "capability", "check_output_dir", "default_out_dir", "flight_tag", "open_log", "parse_modes", "run_balance",
           "run_compare", "run_inventory", "run_params", "run_rate", "run_segments", "run_yaw", "write_all", "write_files"]

#: ``--vehicle`` 可手動改判的機型（支援分析的兩種；偵測不到或偵測錯時用）
VEHICLE_CHOICES = ("copter", "quadplane")
#: 讀 .BIN 的階段，也是 ``analyze_all`` 的執行順序
LOG_STAGES = ("inventory", "segments", "rate", "balance", "yaw")
#: 全部分析（``params`` / ``compare`` 不讀 .BIN；``tune`` 是引擎 A，只出現在 ``CAPS``，這裡的 ``run_*`` 沒有它）
ANALYSES = ("inventory", "params", "segments", "rate", "balance", "yaw", "compare", "tune")

#: 能力等級：full＝已在該機型的真實資料上驗證；prelim＝初步（數字可看，結論標初步）；draft＝草案（預設隱藏，要使用者明確確認）；na＝不適用／尚未支援
LEVELS = ("full", "prelim", "draft", "na")


def _caps(**kw: str) -> Mapping[str, str]:
    assert set(kw) == set(ANALYSES) and set(kw.values()) <= set(LEVELS), kw
    return MappingProxyType(dict(kw))


_NA_ALL = dict(params="na", segments="na", rate="na", balance="na", yaw="na", compare="na", tune="na")
#: 能力表 ``CAPS[機型][分析]``。QuadPlane：pid_advisor 全套（Hero 黃金）；引擎 A 的建議是草案（``proposal_gate``）。
#: 多旋翼：盤點與事件切段已機型感知（Stage 4）、引擎 A 照舊；rate（Stage 7）是 ``prelim``——數值核心與 QuadPlane 相同、在 log 124 / 121 的真實 hexa 資料上量過，
#: 但沒有真實的多旋翼階躍 / doublet 測試（只有連續飛行資料），結論標初步（計畫 R5）；balance（Stage 7）是 ``full``——馬達幾何有資料守門
#: （corr(RATE.xOut, 以幾何加權的 RCOU 差動) 在 log 124 飛行 1：pitch +0.885、roll −0.909、yaw +0.993）、hover 馬達輸出與 spread 在真實 log 上重現。
#: Stage 8：yaw 是 ``prelim``（參數名 / 配平 / 視窗 / 空中桿脈衝都機型感知，數字在 log 124 / 121 上重現；但串級模型在多旋翼上的有效性未驗證，真實資料只有 2 次空中桿脈衝）；
#: params 是 ``prelim``（ATC_／MOT_／PSC_ 群組與 ``copter-4.6.1`` 名單；名單取自 log 124 的 PARM，不是原始碼）；compare 是 ``prelim``（比的是 rate 的數字，跨機型一律拒絕）。
#: 其他機型（固定翼、直升機、未知）：只有盤點（census、模式、機型原因），其餘 N/A。
CAPS: Mapping[str, Mapping[str, str]] = MappingProxyType({
    KIND_QUADPLANE: _caps(inventory="full", params="full", segments="full", rate="full", balance="full", yaw="full", compare="full", tune="draft"),
    KIND_COPTER: _caps(inventory="full", params="prelim", segments="full", rate="prelim", balance="full", yaw="prelim", compare="prelim", tune="full"),
    KIND_PLANE: _caps(inventory="full", **_NA_ALL),
    KIND_HELI: _caps(inventory="full", **_NA_ALL),
    KIND_UNKNOWN: _caps(inventory="full", **_NA_ALL),
})
assert set(CAPS) == set(KINDS)

#: 盤點的『可做與不可做的分析』列標籤 → 穩定 id（QuadPlane 與多旋翼的標籤不同，id 相同；GUI 以 id 找磚）
ANALYSIS_ID: Mapping[str, str] = MappingProxyType({
    "模式與事件切段": "events",
    "VTOL rate 追蹤（C）": "rate", "rate 追蹤（C）": "rate",
    "VTOL PID 各項與 LIMIT 旗標（C）": "pid", "PID 各項與 LIMIT 旗標（C）": "pid",
    "VTOL 姿態（D）": "attitude", "姿態（D）": "attitude",
    "VTOL 垂直（E）": "vertical", "垂直（E）": "vertical",
    "VTOL 水平（F）": "horizontal", "水平（F）": "horizontal",
    "振動（A）": "vibration",
    "陀螺頻譜（B，需 batch sampler 或 raw IMU）": "spectrum",
    "馬達輸出與限制（A／E）": "motors",
    "電池與壓降（A）": "battery",
    "轉換（H）": "transition",
    "估測（A）": "estimator",
})


def capability(kind: str | VehicleProfile, analysis: str) -> str:
    """``CAPS`` 的查詢：``kind`` 可以是機型字串或 ``VehicleProfile``；未知的機型字串視同 ``unknown``，未知的分析名稱丟 ``KeyError``。"""
    k = kind.kind if isinstance(kind, VehicleProfile) else kind
    row = CAPS.get(k, CAPS[KIND_UNKNOWN])
    if analysis not in row:
        raise KeyError(f"未知的分析 {analysis!r}（可用：{', '.join(ANALYSES)}）")
    return row[analysis]


def analysis_id(label: str) -> str:
    """盤點列標籤 → 穩定 id；不認得的標籤丟 ``KeyError``（新增標籤要來 ``ANALYSIS_ID`` 登記，測試會抓）。"""
    return ANALYSIS_ID[label]


# ---------------------------------------------------------------- 結果、取消、進度

@dataclass(frozen=True)
class Product:
    """一個分析產品：``stem`` 是輸出檔名（``<stem>.json`` / ``<stem>.md``），``data`` 是 JSON 內容，``md`` 是 Markdown。"""
    stem: str
    data: dict[str, Any]
    md: str


class Cancelled(BaseException):
    """使用者取消（``RunContext.cancel_event`` 被設定）。繼承 ``BaseException``：不會被分析途中的 ``except Exception`` 吞掉（先例 ``core.logio._Cancelled``）。"""


class SeriesSink:
    """圖表資料收集器(唯讀):分析器把**實際用來算的**陣列(例:rate 視窗的 t / 目標 / 實際 / 輸出)降採樣後放進來,GUI 之後從這裡取同一份陣列畫圖,不必重讀 log、也不會和 JSON 的數字對不上。

    ``put(key, arrays, **meta)``:``key`` 是字串 / 整數的 tuple(rate:``('rate', 視窗標籤, 軸)``;balance:``('balance', 視窗索引)``);``arrays`` 是等長的一維陣列
    (名稱 → 陣列)。超過 ``max_points`` 就均勻抽點(含第一點與最後一點;決定性),存的是**唯讀的拷貝**(不與讀取器的共用緩衝區連動、GUI 也改不到)。
    ``meta`` 原樣存下並加 ``n_full``(原始點數)、``n``(存下的點數)。同一個 key 再 put 會覆蓋。收集是純旁路:不改傳進來的陣列、不影響任何分析結果。
    """

    def __init__(self, max_points: int = 4000) -> None:
        if int(max_points) < 2:
            raise ValueError(f"max_points 至少要 2，收到 {max_points!r}")
        self.max_points = int(max_points)
        self._lock = threading.Lock()
        self._items: dict[tuple, dict[str, Any]] = {}

    def put(self, key: tuple, arrays: Mapping[str, Any], **meta: Any) -> None:
        if not isinstance(key, tuple) or not key or not all(isinstance(k, (str, int)) for k in key):
            raise ValueError(f"SeriesSink 的 key 必須是字串 / 整數的非空 tuple，收到 {key!r}")
        cols = {name: np.asarray(v) for name, v in arrays.items()}
        shapes = {name: v.shape for name, v in cols.items()}
        if not cols or any(len(sh) != 1 for sh in shapes.values()) or len({sh[0] for sh in shapes.values()}) != 1:
            raise ValueError(f"SeriesSink.put({key!r}) 需要等長的一維陣列，收到 {shapes}")
        n = next(iter(shapes.values()))[0]
        idx = np.arange(n) if n <= self.max_points else np.unique(np.linspace(0, n - 1, self.max_points).round().astype(np.int64))
        stored: dict[str, np.ndarray] = {}
        for name, v in cols.items():
            c = np.array(v[idx])                       # 拷貝(fancy index 本來就是拷貝;n <= max_points 時 arange 也是拷貝)
            c.setflags(write=False)
            stored[name] = c
        with self._lock:
            self._items[key] = {"arrays": stored, "meta": {**meta, "n_full": int(n), "n": int(idx.size)}}

    def get(self, key: tuple) -> dict[str, Any] | None:
        """``{'arrays': {名稱: 唯讀陣列}, 'meta': {...}}``;沒有這個 key 回 None。"""
        with self._lock:
            return self._items.get(key)

    def keys(self) -> list[tuple]:
        with self._lock:
            return list(self._items)

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._items

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)


@dataclass
class RunContext:
    """一次執行的環境：``progress(階段, 已完成階段數, 階段總數)`` 在每個階段**開始前**呼叫（開檔前另呼叫一次 ``('open', 0, 總數)``，全部完成後 ``('done', 總數, 總數)``）；
    ``cancel_event`` 被設定後，下一個檢查點丟 ``Cancelled``；``sink``：``SeriesSink``（或有同樣 ``put(key, arrays, **meta)`` 的物件）時，rate / balance 把實際用來算的降採樣陣列放進去給 GUI 畫圖（Stage 7 實作、Stage 9 使用）；預設 ``None``，**不會改變輸出**。"""
    progress: Callable[[str, int, int], None] | None = None
    cancel_event: threading.Event | None = None
    sink: Any = None

    def cancelled(self) -> bool:
        return self.cancel_event is not None and self.cancel_event.is_set()

    def check(self) -> None:
        if self.cancelled():
            raise Cancelled("已取消")

    def report(self, stage: str, done: int, total: int) -> None:
        if self.progress is not None:
            self.progress(stage, done, total)


@dataclass(frozen=True)
class AnalysisOptions:
    """``analyze_all`` 的選項（與各子指令的旗標同名同義）。``modes``：模式名（大寫）集合，rate 與 yaw 用；``t0`` / ``t1``：絕對 log 秒（rate / balance / yaw）；
    ``vehicle``：手動改判機型（只在 ``analyze_all`` 自己開檔時有效；傳入已開的 log 時必須與它的覆寫一致）。"""
    modes: frozenset[str] | None = None
    t0: float | None = None
    t1: float | None = None
    max_lag_s: float = 0.5
    vehicle: str | None = None


@dataclass
class AllRun:
    """``analyze_all`` 的結果。``products``：階段 → ``Product``（只含成功的階段，依執行順序）；``errors``：階段 → ``'例外名稱: 訊息'``；
    ``timings``：階段 → 秒（含 ``'open'``，若是自己開檔）；``caps``：這個機型各分析的能力等級（``CAPS[profile.kind]`` 的拷貝）。"""
    path: str
    profile: VehicleProfile
    products: dict[str, Product] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    timings: dict[str, float] = field(default_factory=dict)
    caps: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_modes(text: str | None) -> frozenset[str] | None:
    """``--modes QHOVER,QSTABILIZE`` → ``{'QHOVER', 'QSTABILIZE'}``（大寫、去空白）；沒給回 ``None``。"""
    return frozenset(m.strip().upper() for m in text.split(",")) if text else None


# ---------------------------------------------------------------- 開檔

_LOG_TYPE = DataFlashLog     # isinstance 用；測試會替換模組層級的 ``DataFlashLog``（共用索引工廠），所以另存真正的型別


def open_log(path: Path | str, vehicle: str | None = None) -> DataFlashLog:
    """開 .BIN（唯讀、只走二進位快路徑）。``vehicle``：手動改判機型（``core.vehicle.KINDS`` 之一）；沒給就維持單一參數的呼叫。"""
    return DataFlashLog(Path(path), vehicle=vehicle) if vehicle else DataFlashLog(Path(path))


@contextlib.contextmanager
def _use_log(src: Any, vehicle: str | None = None) -> Iterator[DataFlashLog]:
    """路徑 → 開檔、用完關；已開的 ``DataFlashLog`` → 原樣用、不關。已開的 log 又指定了不同的機型覆寫 → ``ValueError``（機型要在開檔時決定）。"""
    if isinstance(src, _LOG_TYPE):
        if vehicle and vehicle != src.vehicle_override:
            raise ValueError(f"log 已經開好（機型覆寫 {src.vehicle_override!r}），不能再指定 vehicle={vehicle!r}：請在開檔時指定（DataFlashLog(…, vehicle=…)）")
        yield src
        return
    log = open_log(src, vehicle)
    try:
        yield log
    finally:
        log.close()


# ---------------------------------------------------------------- 單一產品（與各子指令逐位元相同）

def _segments_md(res: dict[str, Any]) -> str:
    md = ["# 事件切段", "", f"- 檔案：`{res['file']}`（sha256 `{res['sha256'][:12]}…`）", f"- 韌體：{res['firmware']}",
          f"- 切段門檻（找區段用，不是判準）：{res['config']}", "", "| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |", "|---|---|---|---|---|---|"]
    for s in res["segments"]:
        md.append(f"| {s['kind']} | {s['start_s']:.2f} | {s['end_s']:.2f} | {s['duration_s']:.2f} | {s['detail']} | {', '.join(s['fields'])} |")
    if res["limitations"]:
        md += ["", "## 限制", ""] + [f"- {x}" for x in res["limitations"]]
    return "\n".join(md) + "\n"


def _segments_product(log: DataFlashLog, seg: dict[str, Any] | None) -> Product:
    res = dict(seg) if seg is not None else segments.segment(log)       # 淺拷貝：``unchanged_after_read`` 不要回寫到共用的 seg
    res["unchanged_after_read"] = log.verify_unchanged()
    return Product("segments", res, _segments_md(res))


def _rate_product(log: DataFlashLog, opts: AnalysisOptions, seg: dict[str, Any] | None, sink: Any = None) -> Product:
    res = rate.analyze(log, modes=opts.modes, t0=opts.t0, t1=opts.t1, max_lag_s=opts.max_lag_s, seg=copy.deepcopy(seg) if seg is not None else None, sink=sink)
    res["unchanged_after_read"] = log.verify_unchanged()
    return Product("rate", res, rate.to_report(res))


def _balance_product(log: DataFlashLog, opts: AnalysisOptions, seg: dict[str, Any] | None, sink: Any = None) -> Product:
    res = balance.analyze(log, t0=opts.t0, t1=opts.t1, seg=copy.deepcopy(seg) if seg is not None else None, sink=sink)
    res["unchanged_after_read"] = log.verify_unchanged()
    return Product("balance", res, balance.to_report(res))


def _yaw_product(log: DataFlashLog, opts: AnalysisOptions, seg: dict[str, Any] | None, sink: Any = None) -> Product:
    res = yawloop.analyze(log, modes=opts.modes, t0=opts.t0, t1=opts.t1, seg=copy.deepcopy(seg) if seg is not None else None, sink=sink)
    res["unchanged_after_read"] = log.verify_unchanged()
    return Product("yaw", res, yawloop.to_report(res))


def _inventory_product(inv: dict[str, Any]) -> Product:
    return Product("inventory", inv, inventory.to_report(inv))


def run_inventory(src: Any, *, firmware: str | None = None, vehicle: str | None = None) -> Product:
    """盤點。``src``：檔案／目錄路徑（或路徑清單；目錄遞迴列出，``.param`` / ``.csv`` 等一併盤點）或一個已開的 ``DataFlashLog``（只盤點它）。"""
    if isinstance(src, _LOG_TYPE):
        if vehicle and vehicle != src.vehicle_override:
            raise ValueError(f"log 已經開好（機型覆寫 {src.vehicle_override!r}），不能再指定 vehicle={vehicle!r}")
        return _inventory_product(inventory.inventory_of_log(src))
    paths = [src] if isinstance(src, (str, os.PathLike)) else list(src)
    return _inventory_product(inventory.inventory([Path(p) for p in paths], firmware=firmware, vehicle=vehicle))


def run_params(file: Path | str, *, firmware: str | None = None, against: Path | str | None = None, vehicle: str | None = None) -> Product:
    """.param 檔：格式、壞行與重複、目標版本名稱檢查（``firmware``）、調參相關參數、與另一份（``against``）的差異。

    機型由參數名判定（``paramfile.profile_of``：``Q_A_RAT_RLL_P`` → QuadPlane、``ATC_RAT_RLL_P`` → 多旋翼；沒有韌體字串，信心 low），``vehicle`` 手動改判。
    機型決定調參群組表（多旋翼 ATC_／MOT_／PSC_），以及 ``firmware`` 名單是否適用（名單的機型家族不同 → ``checked=False``）。
    """
    f = Path(file)
    pf = paramfile.parse(f)
    prof = paramfile.profile_of(pf, vehicle)
    groups = paramfile.groups_for(prof)
    vc = paramfile.check_version(pf, firmware, prof) if firmware else None
    d = None
    if against:
        other = paramfile.parse(against)
        d = paramfile.diff(pf, other, groups)
        # 兩份檔的機型都判得出來又不同：差異大多是名稱不重疊，不是『參數被改了』——要說出來(任一邊判不出來就不說)
        po = paramfile.profile_of(other)
        if prof.kind != po.kind and KIND_UNKNOWN not in (prof.kind, po.kind):
            d["vehicle_note"] = f"兩份參數的機型不同（本檔：{prof.label}；對照檔：{po.label}）：兩種機型的參數名不同，下面的差異多半是名稱不重疊，不是參數被改過"
    data = {"file": str(f), "sha256": pf.sha256, "vehicle": prof.to_dict(), "format": pf.fmt, "n": len(pf.values), "bad_lines": pf.bad_lines,
            "duplicates": pf.duplicates, "version_check": vc, "diff": d, "grouped": paramfile.grouped(pf, groups)}
    return Product("params", data, paramfile.to_report(pf, vc, d, prof))


def run_segments(log: Any, *, vehicle: str | None = None) -> Product:
    """事件切段。``log``：.BIN 路徑或已開的 ``DataFlashLog``。"""
    with _use_log(log, vehicle) as lg:
        return _segments_product(lg, None)


def run_rate(log: Any, *, modes: Iterable[str] | None = None, t0: float | None = None, t1: float | None = None, max_lag_s: float = 0.5,
             vehicle: str | None = None, seg: dict[str, Any] | None = None, sink: Any = None) -> Product:
    """rate 目標／實際比較。``seg``：已經算好的 ``segments.segment(log)``（只讀）；不給就自己算。``sink``：選配的 ``SeriesSink``（只收集，不改輸出）。"""
    opts = AnalysisOptions(modes=frozenset(modes) if modes else None, t0=t0, t1=t1, max_lag_s=max_lag_s)
    with _use_log(log, vehicle) as lg:
        return _rate_product(lg, opts, seg, sink)


def run_balance(log: Any, *, t0: float | None = None, t1: float | None = None, vehicle: str | None = None, seg: dict[str, Any] | None = None,
                sink: Any = None) -> Product:
    """懸停的持續補償。``sink``：選配的 ``SeriesSink``（只收集，不改輸出）。"""
    with _use_log(log, vehicle) as lg:
        return _balance_product(lg, AnalysisOptions(t0=t0, t1=t1), seg, sink)


def run_yaw(log: Any, *, modes: Iterable[str] | None = None, t0: float | None = None, t1: float | None = None, vehicle: str | None = None,
            seg: dict[str, Any] | None = None, sink: Any = None) -> Product:
    """yaw 串級擺動診斷。``sink``：選配的 ``SeriesSink``（誤差與自相關的實際陣列；只收集，不改輸出）。"""
    with _use_log(log, vehicle) as lg:
        return _yaw_product(lg, AnalysisOptions(modes=frozenset(modes) if modes else None, t0=t0, t1=t1), seg, sink)


def run_compare(before: Any, after: Any) -> Product:
    """兩份 rate 結果（JSON 路徑或已載入的 dict）的修改前後比較。"""
    b = before if isinstance(before, dict) else compare.load(Path(before))
    a = after if isinstance(after, dict) else compare.load(Path(after))
    c = compare.compare(b, a)
    return Product("compare", c, compare.to_report(c))


# ---------------------------------------------------------------- 全流程

def analyze_all(log: Any, opts: AnalysisOptions | None = None, want: Iterable[str] | None = None, ctx: RunContext | None = None) -> AllRun:
    """同一份 log 開一次、``segment()`` 算一次，依序跑 ``LOG_STAGES``（``want`` 選子集，預設全部）。結果等於各子指令（同選項）之和。

    ``log``：.BIN 路徑（自己開、結束關；``opts.vehicle`` 為機型覆寫）或已開的 ``DataFlashLog``（不關）。取消（``ctx``）在開檔前、開檔後與每個階段前檢查，
    丟 ``Cancelled``（自己開的 log 照樣關閉）。階段的例外記進 ``AllRun.errors``；``segment()`` 本身失敗時，需要它的階段（segments / rate / balance / yaw）都記同一個錯誤。
    """
    opts = opts or AnalysisOptions()
    ctx = ctx or RunContext()
    wanted = (want,) if isinstance(want, str) else (LOG_STAGES if want is None else tuple(want))
    bad = [w for w in wanted if w not in LOG_STAGES]
    if bad:
        raise ValueError(f"analyze_all 只跑讀 .BIN 的階段 {LOG_STAGES}，不含 {bad}（params / compare 請用 run_params / run_compare）")
    stages = [s for s in LOG_STAGES if s in wanted]
    total = len(stages)
    owns = not isinstance(log, _LOG_TYPE)
    timings: dict[str, float] = {}
    ctx.check()
    if owns:
        ctx.report("open", 0, total)
        t0 = time.perf_counter()
        lg = open_log(log, opts.vehicle)
        timings["open"] = round(time.perf_counter() - t0, 3)
    else:
        if opts.vehicle and opts.vehicle != log.vehicle_override:
            raise ValueError(f"log 已經開好（機型覆寫 {log.vehicle_override!r}），不能再指定 vehicle={opts.vehicle!r}：請在開檔時指定")
        lg = log
    try:
        ctx.check()
        prof = lg.profile
        run = AllRun(path=str(lg.path), profile=prof, timings=timings, caps=dict(CAPS.get(prof.kind, CAPS[KIND_UNKNOWN])))
        shared: dict[str, Any] = {}         # {'seg': 結果} 或 {'exc': 例外}：全流程唯一的一次 segment()

        def get_seg() -> dict[str, Any]:
            if "exc" in shared:
                raise shared["exc"]
            if "seg" not in shared:
                try:
                    shared["seg"] = segments.segment(lg)
                except Exception as e:  # noqa: BLE001  — 需要它的階段都記同一個錯誤，不再重算
                    shared["exc"] = e
                    raise
            return shared["seg"]

        for i, stage in enumerate(stages):
            ctx.check()
            ctx.report(stage, i, total)
            t0 = time.perf_counter()
            try:
                if stage == "inventory":
                    prod = _inventory_product(inventory.inventory_of_log(lg))
                elif stage == "segments":
                    prod = _segments_product(lg, get_seg())
                elif stage == "rate":
                    prod = _rate_product(lg, opts, get_seg(), ctx.sink)
                elif stage == "balance":
                    prod = _balance_product(lg, opts, get_seg(), ctx.sink)
                else:
                    prod = _yaw_product(lg, opts, get_seg(), ctx.sink)
                run.products[stage] = prod
            except MemoryError:
                raise
            except Exception as e:  # noqa: BLE001  — 一個階段失敗不拖垮其他階段（Cancelled 是 BaseException，不會進來）
                run.errors[stage] = f"{type(e).__name__}: {e}"
            timings[stage] = round(time.perf_counter() - t0, 3)
        ctx.report("done", total, total)
        return run
    finally:
        if owns:
            lg.close()


# ---------------------------------------------------------------- 輸出目錄與寫檔

_BAD_NAME_CHARS = '<>"|?*:'


def flight_tag(p: Path | str) -> str:
    """預設輸出目錄名用的飛行標籤：輸入所在的資料夾名（在 ``raw`` 裡就用它的上一層），這樣每一趟飛行的預設輸出不會互相覆蓋。"""
    q = Path(p).resolve()
    d = q if q.is_dir() else q.parent
    if d.name.lower() == "raw" and d.parent.name:
        d = d.parent
    return d.name or "root"


def default_out_dir(stem: str, *inputs: Path | str) -> Path:
    """子指令的預設輸出目錄（只決定路徑，**不建立**），在 ``DEFAULT_OUT_ROOT`` 底下、相對於目前工作目錄。
    ``inventory``：第一個輸入的飛行標籤；``compare``：兩份 JSON 各自的上層資料夾名；其餘：``<stem>_<飛行標籤>_<檔名主幹>``。"""
    root = Path(DEFAULT_OUT_ROOT)
    if stem == "inventory":
        return root / ("inventory_" + flight_tag(inputs[0]))
    if stem == "compare":
        b, a = Path(inputs[0]), Path(inputs[1])
        return root / f"compare_{b.parent.name}_vs_{a.parent.name}"
    f = Path(inputs[0])
    return root / f"{stem}_{flight_tag(f)}_{f.stem}"


def _check_out_usable(out: Path, label: str) -> None:
    """輸出路徑要在分析開始**之前**就確認可用，不留任何東西：已存在的必須是目錄；路徑不能含 Windows 不允許的字元；
    最近的既有上層必須是目錄，而且真的能寫一個暫存檔（Windows 的 ``os.access`` 對目錄永遠回 True，所以用實際寫入探測，探測檔隨即消失）。"""
    if out.exists() and not out.is_dir():
        raise ValueError(f"{label} 不是目錄：{out}")
    if os.name == "nt":
        bad = [p for p in (out.parts[1:] if out.anchor else out.parts) if any(c in p for c in _BAD_NAME_CHARS)]
        if bad:
            raise ValueError(f"{label} 路徑含 Windows 不允許的字元：{bad[0]!r}")
    anc = out.resolve()
    while not anc.exists() and anc != anc.parent:
        anc = anc.parent
    if not anc.is_dir():
        raise ValueError(f"{label} 的上層不是目錄（或磁碟機不存在）：{anc}")
    try:
        with tempfile.TemporaryFile(dir=anc):
            pass
    except OSError as e:
        raise ValueError(f"{label} 所在位置無法寫入（{anc}）：{e}") from e


def _guard_no_raw_logs(out: Path, label: str) -> None:
    """輸出目錄裡（不含子目錄）不可以放著任何 DataFlash 檔：檔頭是 ``A3 95 80`` 就拒絕，**不看副檔名**（``.dat``、``.bak`` 也一樣）。

    補上『只比對輸入檔所在目錄』的洞：``compare`` 的輸入是 JSON、``params`` 的輸入可以在別處，輸出目錄卻能指到別人放原始 .BIN 的目錄，
    結果檔就寫在原始 log 旁邊。這條只看目錄現有內容，不依賴輸入檔在哪裡；目錄還不存在（由我們建）時沒有東西可擋。
    """
    try:
        entries = list(os.scandir(out))
    except OSError:      # 不存在、不是目錄、讀不了：交給 _check_out_usable 去說明
        return
    for e in entries:
        try:
            raw = e.is_file() and is_dataflash_bin(e.path)
        except OSError:
            raw = False
        if raw:
            raise ValueError(f"輸出目錄裡放著原始 DataFlash log（{e.name}）：{out}（原始 log 旁邊不寫東西；請用 {label} 指到別處，預設是 {DEFAULT_OUT_ROOT}/）")


_BS = chr(92)                                   # 反斜線(程式碼裡不直接寫,避免跳脫字元問題)
_EXT_PREFIX = _BS * 2 + "?" + _BS                 # Windows 的 extended-length 前綴
_EXT_UNC_PREFIX = _EXT_PREFIX + "UNC" + _BS


def _canon_dir(p: Path | str) -> Path:
    """比對用的標準路徑:先去掉 Windows 的 extended-length 前綴(Path.resolve() 不會去掉它,同一個目錄換個寫法就繞過相等比對)再解析。"""
    s = str(p)
    if s.startswith(_EXT_UNC_PREFIX):
        s = _BS * 2 + s[len(_EXT_UNC_PREFIX):]
    elif s.startswith(_EXT_PREFIX):
        s = s[len(_EXT_PREFIX):]
    return Path(os.path.realpath(s))


def check_output_dir(inputs: Iterable[Path | str], out: Path | str, *, label: str = "--out") -> None:
    """輸出目錄不可以**剛好就是**任何一個輸入檔所在的目錄，也不可以是放著原始 DataFlash log 的目錄（原始檔旁邊不寫東西）；而且要真的寫得進去。違反丟 ``ValueError``。

    輸入目錄的比對只看「相等」：輸入目錄底下的子目錄不會被擋（刻意的，測試與整理資料會用到）；已存在的輸出檔會被直接覆蓋（不問、不備份），
    所以要保留的基準輸出請用不同的目錄。``inputs`` 可以是空的（``compare`` 的輸入是衍生的 JSON，不在乎它們旁邊有什麼，但輸出目錄一樣不能放著原始 log）；
    ``params`` 的 ``--against`` 檔也要放進 ``inputs``。``label``：訊息裡對這個目錄的稱呼（CLI 是 ``--out``）。
    """
    out = Path(out)
    if isinstance(inputs, (str, os.PathLike)):        # 單一路徑:不能被當成「字元的可迭代物件」而讓比對靜默失效
        inputs = [inputs]
    out_canon = _canon_dir(out)
    for p in inputs:
        p = Path(p)
        src_dir = _canon_dir(p if p.is_dir() else p.parent)
        if out_canon == src_dir:
            raise ValueError(f"輸出目錄不可以是原始資料所在目錄：{out}（請用 {label} 指到別處，預設是 {DEFAULT_OUT_ROOT}/）")
    _guard_no_raw_logs(out, label)
    _check_out_usable(out, label)


def write_files(out: Path | str, stem: str, data: dict[str, Any], md: str) -> tuple[Path, Path]:
    """把一個產品寫成 ``<out>/<stem>.json`` 與 ``<stem>.md``（目錄不存在就建）。JSON 先序列化完才動磁碟：序列化失敗不會留下半截檔案。"""
    out = Path(out)
    text = json.dumps(data, ensure_ascii=False, indent=1, default=str)
    out.mkdir(parents=True, exist_ok=True)
    jp, mp = out / f"{stem}.json", out / f"{stem}.md"
    jp.write_text(text, encoding="utf-8")
    mp.write_text(md, encoding="utf-8")
    return jp, mp


def write_all(out: Path | str, products: Iterable[Product], ctx: RunContext | None = None) -> list[Path]:
    """一組產品全寫進同一個目錄（GUI 匯出用）。取消只在**開始寫之前**檢查：要嘛一個檔都沒有（連目錄都不建），要嘛整組寫完。"""
    prods = list(products)
    if ctx is not None:
        ctx.check()
    paths: list[Path] = []
    for p in prods:
        paths += list(write_files(out, p.stem, p.data, p.md))
    return paths
