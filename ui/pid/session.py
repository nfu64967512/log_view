"""PID 分頁的一份 log 工作階段與背景工作的結果型別(**不含 Qt**:背景工作函式 ``ui.pid.worker`` 會匯入這裡,離線守衛的 import 閉包不可帶進 Qt)。

``PidSession.from_logdata(ld)`` **重用** ``ld.index``(GUI 載入 .bin 時開好的那一份 ``LogIndex``;分析端用 ``DataFlashLog.from_index`` 包它,檔案在記憶體只有一份、
``LogIndex.open`` 不會被再呼叫),並且擁有整個分頁**唯一**的相對 / 絕對時間轉換:所有分析產物與訊號都是絕對 log 秒(``TimeUS × 1e-6``,等同
``seekRequested`` / ``set_time`` / ``windowRequested`` 的單位),只有顯示字串才經過 ``rel`` / ``clock`` 減 ``t_base``(Hero 62.19 s、log 124 8.159 s)。
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from core.timeline import format_clock
from core.vehicle import VehicleProfile

# ---------------------------------------------------------------- 工作階段


@dataclass(eq=False)
class PidSession:
    """一份已載入的 log。``eq=False``:以身分比較(job 的 key 用物件本身,換 log 就是新的 session)。"""
    path: str
    index: Any                      # core.dflog.LogIndex(與 GUI 的 LogData.index 同一個物件;模擬資料是記憶體表格,沒有 .bin 位元組)
    t_base: float                   # LogData.t_base:顯示用的零點(絕對 log 秒)
    t_last: float                   # 時間軸終點(絕對 log 秒)
    arm: tuple = ()                 # LogData.segments:ARM→DISARM 飛行段(core.types.TimeSegment,絕對秒)
    simulated: bool = False         # True = 記憶體表格(LogIndex.from_tables):沒有 FMT / sha256,只有引擎 A 的『調參』頁可用

    @classmethod
    def from_logdata(cls, ld: Any) -> PidSession:
        ix = getattr(ld, "index", None)
        simulated = ix is None or not getattr(ix, "is_bin_backed", False)
        return cls(path=str(getattr(ld, "path", "") or ""), index=ix, t_base=float(ld.t_base), t_last=float(ld.t_last),
                   arm=tuple(ld.segments), simulated=simulated)

    @property
    def name(self) -> str:
        p = self.path
        return p.strip("()") if p.startswith("(") else (os.path.basename(p) or "模擬資料")

    # ---- 唯一的相對 / 絕對轉換處 ----
    def rel(self, t_abs: float) -> float:
        """絕對 log 秒 → 相對 ``t_base`` 的秒(只給顯示用)。"""
        return float(t_abs) - self.t_base

    def abs(self, t_rel: float) -> float:
        """相對秒(使用者看到的 ``m:ss``)→ 絕對 log 秒(訊號與分析的單位)。"""
        return float(t_rel) + self.t_base

    def clock(self, t_abs: float, decimals: int = 1) -> str:
        """絕對 log 秒 → 顯示字串 ``m:ss.s``(相對 ``t_base``)。"""
        rel = self.rel(t_abs)
        return format_clock(float(round(rel)) if decimals <= 0 else rel, decimals)       # 整秒顯示是四捨五入(1:59.9999 不能顯示成 1:59)

    def span_text(self, t0: float, t1: float, decimals: int = 0) -> str:
        return f"{self.clock(t0, decimals)}–{self.clock(t1, decimals)}"


# ---------------------------------------------------------------- 背景工作(J1 advisor-core)的結果型別

STAGE_PROFILE, STAGE_INVENTORY, STAGE_SEGMENTS = "profile", "inventory", "segments"
#: J1 的階段(也是 ``partial`` 送出的順序)與顯示名稱
CORE_STAGES = (STAGE_PROFILE, STAGE_INVENTORY, STAGE_SEGMENTS)
CORE_STAGE_TEXT = {STAGE_PROFILE: "機型", STAGE_INVENTORY: "盤點", STAGE_SEGMENTS: "事件"}


@dataclass(frozen=True)
class ProfileInfo:
    """機型階段的結果。``log`` 是包著共用索引的 ``DataFlashLog``(之後的 job 重用,不再重建);模擬資料沒有。"""
    profile: VehicleProfile
    fw_label: str = ""              # 例 'ArduPlane V4.6.3 (3fc7011a)';空字串 = 沒有韌體字串
    fw_verified: bool = False       # 是否為已查證的韌體(pid_advisor.firmware.KNOWN_FIRMWARE);永遠只是標籤,不是閘門
    simulated: bool = False
    log: Any = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class CoreStage:
    """J1 一個階段的結果:``value`` 是產物(失敗或不適用時為 None);``error`` 非空 = 這個階段失敗;``note`` 非空 = 不適用(寫原因);
    ``extra`` 是階段的附帶產出(事件切段階段:advisor 視窗清單 ``tuple[AdvisorWindow, ...]``，給 header 的範圍選擇器)。
    ``md``(Stage 10,尾端欄位):事件切段階段成功時 = 分析器自己的 Markdown(與 CLI 的 ``segments.md`` 逐字相同);其他情況是空字串。"""
    stage: str
    value: Any = None
    error: str = ""
    note: str = ""
    seconds: float = 0.0
    extra: Any = None
    md: str = field(default="", compare=False, repr=False)

    @property
    def ok(self) -> bool:
        return self.value is not None and not self.error


@dataclass(frozen=True)
class Tile:
    """盤點的一個能力磚。``id`` 是 ``pid_advisor.api.ANALYSIS_ID`` 的穩定 id(events / rate / pid / attitude / vertical / horizontal / vibration / spectrum /
    motors / battery / transition / estimator);``status``:ok 可做、missing 缺訊息(``missing`` 列出缺哪些)、na 此機型不適用(``note`` 是原因)。"""
    id: str
    label: str
    status: str
    missing: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class RateRow:
    """一種訊息的平均速率。``needed_by``:用到它的分析 id;``present`` 為假 = 這份 log 沒有(或 0 筆)。"""
    msg: str
    rate_hz: float | None
    n: int
    instances: int
    needed_by: tuple[str, ...]
    present: bool


@dataclass(frozen=True)
class UnitChip:
    """log 自己的 FMTU 宣告的單位(``field`` 例 ``RATE.R``);``note`` 非空 = 這個欄位的單位依韌體而定(來源:inventory 的 field_unit_notes)。"""
    field: str
    unit: str
    mult: float | None = None
    note: str = ""


@dataclass(frozen=True)
class InventoryModel:
    """盤點頁的模型。Stage 10 的尾端欄位:``data`` / ``md`` = ``api.run_inventory`` 的產物 dict 與 Markdown 原樣(摘要卡的 N/A 列、匯出與報告用;
    與 CLI 的 ``inventory.json`` / ``inventory.md`` 同一份內容)。"""
    tiles: tuple[Tile, ...]
    rates: tuple[RateRow, ...]
    units: tuple[UnitChip, ...]
    duration_s: float | None = None
    n_messages: int = 0
    data: dict | None = field(default=None, compare=False, repr=False)
    md: str = field(default="", compare=False, repr=False)


# ---------------------------------------------------------------- 證據頁(追蹤 / 馬達 / Yaw)的背景工作結果型別

#: 證據頁對應的分析(``pid_advisor.api.CAPS`` 的鍵):追蹤頁 = rate、馬達頁 = balance、Yaw 頁 = yaw
EVIDENCE_KINDS = ("rate", "balance", "yaw")
EVIDENCE_TEXT = {"rate": "追蹤", "balance": "馬達", "yaw": "Yaw"}


@dataclass(frozen=True)
class AdvisorWindow:
    """advisor 分析的一個預設視窗(絕對 log 秒)；``label`` 是視窗標籤(QuadPlane 的 ``QSTABILIZE``、多旋翼的模式名 ``LOITER`` / ``LOITER #2``)，``source`` 是空中證據的來源(多旋翼才有)。
    與 ``rate.json`` 的視窗用同一個函式 ``pid_advisor.rate.rate_windows`` 算(不重新發明視窗)。"""
    label: str
    t0: float
    t1: float
    source: str = ""


@dataclass(frozen=True)
class Evidence:
    """J2 / J3 / J4 (``rate`` / ``balance`` / ``yaw``)的結果。``data`` 是 ``api.run_*`` 回的產物 dict(與 CLI 寫的 JSON 同一份內容；不適用時為 None，``note`` 寫原因)；
    ``sink`` 是 ``api.SeriesSink``(分析器**實際用來算的**降採樣陣列，圖直接畫它，UI 不重算任何數字)；
    ``notes``：balance 的視窗索引 → 落地尾巴警告(分析器自己的 ``rate.tail_note``，balance 的產物沒有這個欄位)；
    ``t0`` / ``t1``：指定區間(絕對秒)，None = 預設視窗；``md``(Stage 10,尾端欄位):分析器自己的 Markdown(與 CLI 的 ``<kind>.md`` 逐字相同;不適用時是空字串)。"""
    kind: str
    data: dict | None = None
    sink: Any = field(default=None, compare=False, repr=False)
    notes: dict = field(default_factory=dict, compare=False)
    note: str = ""
    t0: float | None = None
    t1: float | None = None
    seconds: float = 0.0
    level: str = ""                  # ``api.CAPS[機型][分析]``:full / prelim / draft / na(多旋翼的 rate / yaw 是 prelim:頁面標『初步』)
    md: str = field(default="", compare=False, repr=False)


# ---------------------------------------------------------------- 參數頁(Stage 10)的背景工作結果型別

@dataclass(frozen=True)
class ParamRow:
    """log 內的一個調參相關參數(PARM 的最後值)。``group`` 是 ``pid_advisor.paramfile.groups_for(profile)`` 的群組名;``text`` = ``pid_advisor.f32.fmt_param(value)``;
    ``changes`` = 飛行中變更 ``(絕對 log 秒, 舊值文字, 新值文字)``(同一個參數在 log 裡出現多次而且值不同;``DataFlashLog.params()`` 的變更紀錄)。"""
    name: str
    group: str
    value: float
    text: str
    changes: tuple[tuple[float, str, str], ...] = ()


@dataclass(frozen=True)
class LogParams:
    """參數頁的『log 內的調參參數』:``rows`` 只含調參群組的參數(群組依 ``groups_for`` 的順序,群組內依名稱);``n_params`` = log 裡全部參數的個數;
    ``n_changes`` = ``rows`` 裡有飛行中變更的參數個數;``note`` 非空 = 不適用(模擬資料、log 沒有 PARM)。"""
    rows: tuple[ParamRow, ...]
    n_params: int = 0
    n_changes: int = 0
    note: str = ""


@dataclass(frozen=True)
class ParamFileResult:
    """載入的 .param:``data`` / ``md`` = ``api.run_params(path, firmware=…, against=…)`` 的產物(與 CLI ``pid params <path> [--against B] [--firmware X]``
    逐位元相同);``log_diff`` = ``paramfile.diff(檔案 → log 內參數, groups_for(profile))``(相對變化 = (log − 檔案)／|檔案|;log 沒有 PARM 時是 None)。"""
    path: str
    against: str | None
    firmware: str | None
    data: dict = field(default_factory=dict, compare=False, repr=False)
    md: str = field(default="", compare=False, repr=False)
    log_diff: dict | None = field(default=None, compare=False, repr=False)
