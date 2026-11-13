"""知識庫判讀:``evaluate(registry, products, summary, profile)`` 把人工維護的規則表(``pid_advisor/data/advice_rules.json``)套在引擎 B 的分析產物上,
建出 ``AdviceModel``——回答『問題落在哪一層、先查哪些 Log 欄位、現在不該做什麼、有沒有命中中止條件、哪些事這個工具判不了』,每條都附出處。

**純函式、只用標準庫**(``copy`` / ``functools`` / ``hashlib`` / ``json`` / ``math`` / ``numbers`` / ``re`` / ``collections.abc`` / ``dataclasses`` / ``pathlib`` /
``typing``)加上相對匯入的
``core.pid_types`` 與 ``core.pid_summary`` 的公開 helper;不匯入 numpy、``pid_advisor``、``ui``、Qt,也不在 ``ui.pid.worker`` 的匯入閉包裡。不連網、不開子行程;
檔案 I/O 只有 ``load_registry`` / ``registry_file_sha256`` / ``kb_digests`` 讀檔(執行期**不解析**知識庫 .md,只算雜湊)。

* **判定在 Python,文字在 JSON**:規則表每條只寫謂詞名稱與參數(``trigger.pred`` / ``trigger.args``),謂詞是這裡的白名單 ``PREDICATES``,不 eval 任何字串。
  觸發優先用摘要卡的 ``Check`` 狀態(``check_status``),區段判定重用卡片同一組 helper(``in_landing_tail``、``_overlaps``),所以判讀和卡片不會互相矛盾。
* **五種結果**(``OUTCOMES``):``flagged``(分析器旗標觸發,寫成『判讀起點』)、``no_flag``(輸入齊全、沒觸發,顯示『未見旗標』)、``reference``(並列量測值,
  不下判定)、``info``(流程或解讀提示)、``cannot_judge``(附原因碼 ``REASONS``)。**沒跑的分析、盤點缺的訊息、``in_flight`` 未知,一律不給 no_flag**
  (與 ``test_pid_summary`` 的『空中未知是 N/A 不是 0』『沒有盤點不判 ok』同一條規則)。分析失敗優先於產物(同 ``build_summary`` 的『失敗優先』)。
* **機型閘門**(``VehicleGate``):QuadPlane + 固定升力 + 四旋翼框架 → 完整適用;缺 PARM(框架推不出來)→ 初步;傾轉、尾坐、非四旋翼框架 → 只有一條『4+1 判讀不沿用』;
  多旋翼 → 整份不適用(``cannot_judge`` / ``not_applicable_vehicle``,並寫明摘要卡的量測仍有效);固定翼、直升機、未知 → 不顯示判讀。
* **數字的出處**:模型裡的每個數字都是 ``TracedNumber``(``AdviceModel.numbers``),``core.pid_summary.traced_value`` 能從產物重算;規則表的文字欄位**不准有阿拉伯數字**、
  不准點名參數(``PARAM_NAME_RE``,Log 欄位只寫在 ``log_fields``)、不准出現來源專案字樣與『正常／通過／健康／安全／可以繼續』這類結論字(``text_problems``)。
  〔官方原文〕門檻只能 ``display_only``,與量測值並列、標『條件未確認,不是本專案判準』,永遠不出旗標。
* **出處錨點**:``kb_refs`` 只存檔名 + 標題 / 表格首格 / 粗體 ID / 條列子字串(``ANCHOR_KINDS``,``find_anchor`` 判斷),**不存行號**;``external_refs`` 只存錨點代號與時間戳,
  不抄段落文字與數值。
* **判不了時不說觸發時的話**:``text.judgment`` 是旗標、提示或參考值成立時的字句;``cannot_judge`` 的結果只帶 ``text.cannot``(可選,要寫成對每一種判不了的原因都成立),
  沒有就留空(GUI 與報告只顯示原因、缺的訊息與先查)。謂詞本身只會判不了的規則(固定判不了、``steps_absent``、``maneuver_absent`` 的 ``present`` 是判不了)
  的 ``judgment`` 就是判不了時的字句,不另給 ``cannot``。
* **範圍單一來源**:指定範圍一律取自摘要卡(範圍是『指定區間』時的 ``scope_span``),卡片的列與區段謂詞看同一段;``evaluate`` 的 ``scope`` 只用來核對,和卡片不同就丟 ``ValueError``。

**維護責任(待決 9)**:改知識庫標題或條目 ID 的人,要在**同一個變更**裡同步更新 ``pid_advisor/data/advice_rules.json`` 的錨點;
``tests/test_pid_advice_rules.py`` 的錨點一致性測試讀目前的知識檔逐條比對,對不上就紅(這是刻意的)。官方與影片的張力(R9、OFF:C15/C16/V16 等)第一批不呈現,
規則表只留 ``tensions`` 掛點(待決 7)。advice 是 GUI 才有的產物,沒有命令列子指令與黃金母帶(待決 10)。
"""

from __future__ import annotations

import copy
import functools
import hashlib
import json
import math
import numbers
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .pid_summary import AXIS_NAME, INVENTORY_IDS, _overlaps, build_summary, in_landing_tail, resolve_path
from .pid_types import AXES, STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_WARN, STATUSES, EvidenceRef, SummaryModel, TracedNumber

__all__ = ["ABORT_CONDITIONS", "ADVICE_INVENTORY_IDS", "ANCHOR_KINDS", "AXIS_STATE_TEXT", "DEFAULT_RULES_PATH", "FLAG_NEEDS_USER", "FW_NOTE", "KB_DIR",
           "KB_FILES", "KINDS", "LAYERS", "LEVELS", "NODES", "NOT_FLIGHT_ORDER", "OUTCOMES", "OUTCOME_SYMBOL", "OUTCOME_TEXT", "PARAM_NAME_RE", "PREDICATES", "REASONS",
           "REASON_TEXT", "SCHEMA_VERSION", "THRESHOLD_LABEL", "AbortCell", "AdviceModel", "LayerNode", "RuleResult", "VehicleGate", "evaluate", "find_anchor",
           "kb_digests", "load_registry", "registry_digest", "registry_file_sha256", "registry_problems", "text_problems", "to_markdown", "validate_registry"]

SCHEMA_VERSION = 1
_ROOT = Path(__file__).resolve().parents[1]
#: 規則表的預設位置(工具執行期資料,與 ``param_renames.json`` 同一個目錄;``knowledge/data/`` 是原始碼研究資料,不放這裡)
DEFAULT_RULES_PATH = _ROOT / "pid_advisor" / "data" / "advice_rules.json"
#: 知識庫目錄與 ``kb_refs`` 可以引用的檔案
KB_DIR = _ROOT / "pid_advisor" / "knowledge"
KB_FILES = ("quadplane_tuning_rules.md", "experience_table.md", "official_docs_notes.md", "video_notes.md", "source_registry.md", "parameter_version_map.md")

#: 盤點列標籤 → 穩定 id(``pid_advisor.api.ANALYSIS_ID`` 中判讀用到、摘要卡沒用到的那幾列;測試確認是它的子集)
ADVICE_INVENTORY_IDS: dict[str, str] = {
    "振動（A）": "vibration",
    "估測（A）": "estimator",
    "轉換（H）": "transition",
    "模式與事件切段": "events",
}
_ALL_INV_IDS: dict[str, str] = {**INVENTORY_IDS, **ADVICE_INVENTORY_IDS}

# ---- 結果語意
OUTCOMES = ("flagged", "no_flag", "reference", "info", "cannot_judge")
REASONS = ("missing_data", "not_analyzed", "needs_user", "needs_test", "not_applicable_vehicle", "pending", "stage_failed")
OUTCOME_TEXT = {"flagged": "判讀起點", "no_flag": "未見旗標", "reference": "參考值", "info": "提示", "cannot_judge": "判不了"}
REASON_TEXT = {"missing_data": "缺資料", "not_analyzed": "此工具尚無分析", "needs_user": "需你確認", "needs_test": "需要專門的測試飛行",
               "not_applicable_vehicle": "機型不適用", "pending": "分析中", "stage_failed": "分析失敗"}
_FLAGGED, _NO_FLAG, _REFERENCE, _INFO, _CANNOT = OUTCOMES

# ---- 規則表的允許集合
#: 控制分層 A–I,加上流程、中止、資料品質
LAYERS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "FLOW", "ABORT", "DATA")
KINDS = ("abort", "gate", "diagnosis", "next_check", "process")
#: 證據層級(知識庫原標,去掉括號):〔官方〕〔官方原文〕〔作者〕〔原理〕〔工程〕〔874611a〕〔韌體預設〕〔待驗證〕【推論】
LEVELS = ("官方", "官方原文", "作者", "原理", "工程", "874611a", "韌體預設", "待驗證", "推論")
_AMBER_LEVELS = frozenset({"待驗證", "工程", "推論"})
ANCHOR_KINDS = ("heading", "table_first_cell", "bold_id", "list_substring")
#: 知識庫 §4 的六個中止條件(表格首格原文;``kind == 'abort'`` 的規則要對到其中一個)
ABORT_CONDITIONS = ("明顯振盪", "動力或結構異常", "顯著感測器／估測異常", "不明壓降", "反覆輸出受限", "轉換行為不符預期")
#: R14 分層樹(依知識庫 R14 的依賴順序):(id, 顯示名, 群組, 上游)。H、G 在評估通過後另排,不含 I 層。
NODES: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    ("A", "A 機械、動力、量測", "main", ()),
    ("hover", "基本懸停", "main", ("A",)),
    ("E-op", "懸停工作點", "main", ("hover",)),
    ("B", "B 濾波", "main", ("hover",)),
    ("C", "C 內迴圈", "main", ("E-op", "B")),
    ("D", "D 姿態與命令整形", "main", ("C",)),
    ("E", "E 垂直", "main", ("D",)),
    ("F", "F 水平", "main", ("E",)),
    ("H", "H 轉換", "after_eval", ("D",)),
    ("G", "G 固定翼", "after_eval", ("D",)),
)
_NODE_IDS = tuple(n[0] for n in NODES)
#: 不在分層樹上的位置:頁頂、中止格、流程、資料品質
_PLACES = ("top", "abort", "flow", "data")
_DEFAULT_NODE = {"ABORT": "abort", "FLOW": "flow", "DATA": "data", "I": "flow"}
_VEHICLE_KINDS = ("copter", "quadplane", "plane", "heli", "unknown")
_LIFT_LAYOUTS = ("fixed_lift", "tilt", "tailsitter")
_LOG_KINDS = ("inventory", "segments", "rate", "balance", "yaw")          # == pid_advisor.api.LOG_STAGES
_IN_FLIGHT_KINDS = frozenset({"pid_limit", "voltage_sag", "ekf_test_ratio_high", "vibe_clip_increase"})   # 分析器會標 detail.in_flight 的區段
#: ``check_status`` 可以引用的摘要卡列(== ``build_summary`` 的證據列 key;GUI 呼叫時引擎 A 的額外列固定是空的,所以不收)
_CHECK_KEYS = ("yaw_oscillation", "motor_spread", "limit_air", "battery_sag", "landing_gap", "spectrum")
_CUSTOM_LABEL = "指定區間"

# ---- 文字政策(規則表的文字欄位與這個檔的固定字句都要遵守)
#: 參數名的通用樣式(大寫、含底線;前後不是 ASCII 字母數字底線——CJK 字元在 \b 眼中也是字,所以不用 \b)
PARAM_NAME_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Z][A-Z0-9]*_[A-Z0-9_]+(?![A-Za-z0-9_])")
#: 看起來像參數名、其實是 Log 內容的名稱(錯誤子系統、事件、轉換狀態)
_LOG_NAME_WHITELIST = frozenset({"THRUST_LOSS_CHECK", "EKF_YAW_RESET", "AIRSPEED_WAIT"})
_LOG_FIELD_RE = re.compile(r"[A-Z][A-Z0-9]{1,4}(?:\.[A-Za-z][A-Za-z0-9]*)?")
_VERDICT_WORDS = ("正常", "通過", "健康", "安全", "可以繼續")
_SOURCE_WORDS_ASCII = ("vtol_hil", "CLAUDE#", "HIL", "SITL", "HARVEST", "ARC", "Q26", "--t0")
_SOURCE_WORDS_OTHER = ("aeroplan", "當次同意")
#: 文字欄位裡唯一准許的數字詞:知識庫對機型的稱呼『4+1』(待決 1–6 核准的『4+1 判讀不沿用』)
_DIGIT_TERMS = ("4+1",)
_DIGIT_RE = re.compile(r"\d")
_TEXT_KEYS = ("title", "judgment", "check_first", "do_not", "cannot")
_EXT_CODE_RE = re.compile(r"(?:(?:TP|OV|QP|TR|PL|QT|TIPS|BQ)#[a-z0-9-]+|OFF:[A-Z]+\d+|EXP:[A-I]-\d+|VID:V\d+-\d+)")
_VIDEO_RE = re.compile(r"V\d+-\d+")
_TIME_RE = re.compile(r"\d{1,2}:\d{2}(?::\d{2})?")
_ID_RE = re.compile(r"ADV:[A-Za-z0-9][A-Za-z0-9-]*")
_ANALYZER_REF_RE = re.compile(r"[a-z_]+\.[A-Za-z_][A-Za-z0-9_]*")
_NAME_RE = re.compile(r"[a-z_][a-z0-9_.]*")
_FMT_RE = re.compile(r"\.[0-6]f")
_SEG_KIND_RE = re.compile(r"[a-z][a-z0-9_]*")

# ---- 固定字句(都不含數字;多數也是 GUI 的字)
FW_NOTE = "韌體未查證，僅供參考"
FLAG_NEEDS_USER = "旗標成立，前提需你確認"
THRESHOLD_LABEL = "條件未確認，不是本專案判準"
NOT_FLIGHT_ORDER = "不是飛行指令"
_HEAD_STOP = "建議先停在目前調參階段（不是飛行指令）"
_HEAD_NONE = "未見中止旗標；首飛程序與目視結果需你確認"
_HEAD_NONE_CANNOT = "未見中止旗標；{n}個中止條件判不了，首飛程序與目視結果需你確認"      # 有中止條件判不了(動力或結構異常固定判不了)
_COUNT_ZH = ("", "一", "兩", "三", "四", "五", "六")          # 條件個數寫國字:模型的文字不准有阿拉伯數字(``text_problems``),§4 只有六個條件
_HEAD_PENDING = "中止條件仍在分析中"
_HEAD_FAILED = "部分分析失敗，中止條件沒有判完"
_GATE_TEXT = {
    "full": ("完整適用（未經飛行驗證）", ""),
    "prelim": ("初步（缺參數，框架未確認）", "這份記錄沒有參數，推不出框架與升力配置；判讀先當初步"),
    "not_carried": ("4+1 判讀不沿用", "傾轉、尾坐或非四旋翼框架的推力與航向物理不同，這套判讀不沿用；摘要卡的量測仍有效"),
    "not_applicable": ("知識庫判讀不適用", "多旋翼記錄：摘要卡的量測仍有效，知識庫判讀不適用"),
    "none": ("", ""),
}


# ================================================================ 型別

def _strs(name: str, x: Any) -> tuple[str, ...]:
    if isinstance(x, str):
        x = (x,)
    out = tuple(x)
    if not all(isinstance(i, str) for i in out):
        raise ValueError(f"{name} 必須是字串的序列，收到 {x!r}")
    return out


@dataclass(frozen=True)
class VehicleGate:
    """機型閘門。``mode``:``full`` / ``prelim`` / ``not_carried`` / ``not_applicable`` / ``none``;``chip`` 是頁頂 chip 的字,``sentence`` 是說明句(都不含數字,除了『4+1』)。"""
    mode: str
    chip: str
    sentence: str
    kind: str = ""
    lift_layout: str = ""
    frame_class: int | None = None

    def __post_init__(self) -> None:
        if self.mode not in _GATE_TEXT:
            raise ValueError(f"VehicleGate.mode 必須是 {tuple(_GATE_TEXT)} 之一，收到 {self.mode!r}")


@dataclass(frozen=True)
class RuleResult:
    """一條規則的判讀結果。``outcome`` ∈ ``OUTCOMES``;``reason`` 只在 ``cannot_judge`` 時非空(``REASONS``)。文字欄位抄自規則表——``judgment`` 在
    ``cannot_judge`` 時是規則表的 ``text.cannot``(沒有就是空字串,絕不是觸發時的字句;見模組說明);``notes`` 是固定的加註
    (韌體未查證、前提需你確認、門檻條件未確認)。``numbers`` 是 ``AdviceModel.numbers`` 的鍵;``evidence`` 是可點的出處(跳到證據頁);``missing`` 是缺的訊息名稱;
    ``axes`` 是逐軸的細節 ``(軸, 狀態)``;``greys`` 是這條規則成立時要灰化的分層樹節點;``kb_refs`` 是 ``(檔名, 錨點種類, 錨點文字)``。"""
    rule_id: str
    layer: str
    node: str
    kind: str
    outcome: str
    reason: str = ""
    title: str = ""
    judgment: str = ""
    check_first: str = ""
    do_not: str = ""
    levels: tuple[str, ...] = ()
    amber: bool = False
    log_fields: tuple[str, ...] = ()
    user_facts: tuple[str, ...] = ()
    kb_refs: tuple[tuple[str, str, str], ...] = ()
    external_refs: tuple[str, ...] = ()
    analyzer_refs: tuple[str, ...] = ()
    evidence: tuple[EvidenceRef, ...] = ()
    numbers: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    axes: tuple[tuple[str, str], ...] = ()
    notes: tuple[str, ...] = ()
    threshold: tuple[str, str, str] | None = None
    abort: str = ""
    greys: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.outcome not in OUTCOMES:
            raise ValueError(f"RuleResult.outcome 必須是 {OUTCOMES} 之一，收到 {self.outcome!r}")
        if (self.outcome == _CANNOT) != bool(self.reason) or (self.reason and self.reason not in REASONS):
            raise ValueError(f"RuleResult.reason 只在 cannot_judge 時給、且必須是 {REASONS} 之一：{self.outcome!r} / {self.reason!r}")
        for n in ("levels", "log_fields", "user_facts", "external_refs", "analyzer_refs", "numbers", "missing", "notes", "greys"):
            object.__setattr__(self, n, _strs(f"RuleResult.{n}", getattr(self, n)))
        object.__setattr__(self, "kb_refs", tuple(tuple(r) for r in self.kb_refs))
        object.__setattr__(self, "axes", tuple(tuple(a) for a in self.axes))
        ev = tuple(self.evidence)
        if not all(isinstance(e, EvidenceRef) for e in ev):
            raise ValueError("RuleResult.evidence 必須是 EvidenceRef 的序列")
        object.__setattr__(self, "evidence", ev)


@dataclass(frozen=True)
class AbortCell:
    """中止條件格的一列(§4 的一個條件):``hard`` = 分析器旗標直接成立的規則、``needs_user`` = 旗標成立但前提要你確認的規則、``soft`` = 參考值或提示、
    ``cannot`` = 判不了的規則、``clear`` = 評估過而未見旗標的規則(都是規則 id;四格與 ``clear`` 全空 = 這個條件沒有規則被評估)。"""
    condition: str
    hard: tuple[str, ...] = ()
    needs_user: tuple[str, ...] = ()
    soft: tuple[str, ...] = ()
    cannot: tuple[str, ...] = ()
    clear: tuple[str, ...] = ()


@dataclass(frozen=True)
class LayerNode:
    """R14 分層樹的一個節點。``rules`` 是落在這個節點的規則 id;``blocked_by`` 是有旗標成立的上游節點(GUI 灰化);``greyed`` 是被規則灰化的 ``(目標, 規則 id)``
    (目標是節點 id 或 ``節點.軸``);``not_analyzed`` = 規則表的 ``not_analyzed_layers`` 列了它(此工具尚無分析)。"""
    node_id: str
    label: str
    group: str
    rules: tuple[str, ...] = ()
    blocked_by: tuple[str, ...] = ()
    greyed: tuple[tuple[str, str], ...] = ()
    not_analyzed: bool = False


@dataclass(frozen=True)
class AdviceModel:
    """一次判讀的結果(純資料;``dataclasses.asdict`` 後可直接 ``json.dumps``)。``results`` 依拓撲順序;``skipped`` 是沒有評估的規則 ``(規則 id, 原因)``
    (``condition`` = ``when`` 不成立或謂詞這次沒有話說,例如韌體已查證 / ``applies_to`` / 閘門模式);``numbers`` 是模型裡每個數字的出處;``headline`` 是頁頂結論(不含阿拉伯數字;判不了的中止條件個數寫國字)。"""
    gate: VehicleGate
    results: tuple[RuleResult, ...] = ()
    skipped: tuple[tuple[str, str], ...] = ()
    numbers: tuple[TracedNumber, ...] = ()
    layers: tuple[LayerNode, ...] = ()
    aborts: tuple[AbortCell, ...] = ()
    headline: str = ""
    firmware_verified: bool | None = None
    applicable: bool = False
    cannot_judge_count: int = 0
    scope_span: tuple[float, float] | None = None
    pending: tuple[str, ...] = ()
    tensions: tuple[str, ...] = ()
    schema: int = SCHEMA_VERSION
    registry_digest: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.gate, VehicleGate):
            raise ValueError("AdviceModel.gate 必須是 VehicleGate")
        res = tuple(self.results)
        if not all(isinstance(r, RuleResult) for r in res):
            raise ValueError("AdviceModel.results 必須是 RuleResult 的序列")
        ids = [r.rule_id for r in res]
        if len(set(ids)) != len(ids):
            raise ValueError(f"AdviceModel.results 的規則 id 重複：{ids}")
        nums = tuple(self.numbers)
        keys = [n.key for n in nums]
        if not all(isinstance(n, TracedNumber) for n in nums) or len(set(keys)) != len(keys):
            raise ValueError("AdviceModel.numbers 必須是鍵不重複的 TracedNumber 序列")
        unknown = sorted({k for r in res for k in r.numbers} - set(keys))
        if unknown:
            raise ValueError(f"AdviceModel 引用了 numbers 裡沒有的數字鍵：{unknown}")
        object.__setattr__(self, "results", res)
        object.__setattr__(self, "numbers", nums)
        object.__setattr__(self, "skipped", tuple(tuple(s) for s in self.skipped))
        object.__setattr__(self, "layers", tuple(self.layers))
        object.__setattr__(self, "aborts", tuple(self.aborts))
        object.__setattr__(self, "pending", _strs("AdviceModel.pending", self.pending))
        object.__setattr__(self, "tensions", _strs("AdviceModel.tensions", self.tensions))
        if self.scope_span is not None:
            object.__setattr__(self, "scope_span", (float(self.scope_span[0]), float(self.scope_span[1])))


# ================================================================ 文字政策與錨點

def text_problems(text: str, where: str = "", *, digits: bool = True) -> list[str]:
    """一段判讀文字違反政策的地方:阿拉伯數字(『4+1』除外;``digits=False`` 時不查——知識庫的錨點與〔官方原文〕門檻本來就有數字)、
    參數名(``PARAM_NAME_RE``,扣掉 Log 名稱白名單)、結論字(正常／通過／健康／安全／可以繼續)、來源專案字樣。回傳可讀的問題清單(空 = 合規)。"""
    out: list[str] = []
    if not isinstance(text, str):
        return [f"{where}:必須是字串，收到 {text!r}"]
    t = text
    for term in _DIGIT_TERMS:
        t = t.replace(term, "")
    if digits and _DIGIT_RE.search(t):
        out.append(f"{where}:不准有阿拉伯數字：{text!r}")
    names = [m for m in PARAM_NAME_RE.findall(text) if m not in _LOG_NAME_WHITELIST]
    if names:
        out.append(f"{where}:不准點名參數 {names}：{text!r}")
    for w in _VERDICT_WORDS:
        if w in text:
            out.append(f"{where}:不准用結論字「{w}」：{text!r}")
    for w in _SOURCE_WORDS_ASCII:          # 字首 / 字尾是英數字時才要求邊界(CLAUDE#3、HIL 板都要抓到;HILLS、SEARCH 不算)
        pre = r"(?<![A-Za-z0-9_])" if w[0].isalnum() else ""
        post = r"(?![A-Za-z0-9_])" if w[-1].isalnum() else ""
        if re.search(pre + re.escape(w) + post, text):
            out.append(f"{where}:不准出現來源專案字樣「{w}」：{text!r}")
    low = text.lower()
    for w in _SOURCE_WORDS_OTHER:
        if w.lower() in low:
            out.append(f"{where}:不准出現來源專案字樣「{w}」：{text!r}")
    return out


def _heading_text(line: str) -> str | None:
    s = line.strip()
    if not s.startswith("#"):
        return None
    return s.lstrip("#").strip()


def find_anchor(md_text: str, kind: str, text: str) -> bool:
    """知識檔內容 ``md_text`` 裡有沒有這個錨點(純字串比對,不存行號):``heading`` = 某個標題的文字(去掉 ``#``)恰好等於 ``text``;``table_first_cell`` = 某個表格列的
    第一格恰好等於 ``text``;``bold_id`` = 出現 ``**text**``;``list_substring`` = 某個條列項目(``-`` / ``*`` / ``1.`` 開頭)含 ``text``。"""
    if not isinstance(text, str) or not text:
        return False
    if kind == "bold_id":
        return f"**{text}**" in md_text
    for line in md_text.splitlines():
        if kind == "heading":
            if _heading_text(line) == text:
                return True
        elif kind == "table_first_cell":
            s = line.strip()
            if s.startswith("|"):
                cells = s.split("|")
                if len(cells) > 2 and cells[1].strip() == text:
                    return True
        elif kind == "list_substring":
            if re.match(r"\s*(?:[-*]|\d+\.)\s", line) and text in line:
                return True
    return False


# ================================================================ 規則表:驗證、載入、雜湊

_TOP_KEYS = ("schema", "kb_note", "not_analyzed_layers", "tensions", "rules")
_RULE_KEYS = {"id", "layer", "node", "kind", "level", "applies_to", "trigger", "after", "when", "kb_refs", "external_refs", "analyzer_refs", "text",
              "log_fields", "user_facts", "threshold", "abort", "grey_nodes"}
_REQUIRED_RULE_KEYS = ("id", "layer", "kind", "level", "trigger", "text")


def _spec(s: Any) -> tuple[str, str] | None:
    """結果規格字串 ``'flagged'`` / ``'info'`` / ``'reference'`` / ``'no_flag'`` / ``'cannot_judge:<原因碼>'`` → ``(outcome, reason)``;不合法 → None。"""
    if not isinstance(s, str):
        return None
    if s.startswith(_CANNOT + ":"):
        r = s.split(":", 1)[1]
        return (_CANNOT, r) if r in REASONS else None
    return (s, "") if s in OUTCOMES and s != _CANNOT else None


def _is_str_list(x: Any) -> bool:
    return isinstance(x, list) and all(isinstance(i, str) for i in x)


def _check_axes(where: str, args: Mapping[str, Any], out: list[str]) -> None:
    ax = args.get("axes", list(AXES))
    if not _is_str_list(ax) or not ax or not set(ax) <= set(AXES):
        out.append(f"{where}:axes 必須是 {AXES} 的非空子集")


def _check_args(where: str, pred: str, args: Any, out: list[str]) -> None:
    """謂詞參數的結構檢查(只檢查形狀與允許值;語意在謂詞裡)。"""
    if not isinstance(args, Mapping):
        out.append(f"{where}:args 必須是物件")
        return
    allowed = _PRED_ARGS[pred]
    extra = set(args) - set(allowed)
    if extra:
        out.append(f"{where}:謂詞 {pred} 不認得的參數 {sorted(extra)}")
    if pred == "check_status":
        if args.get("key") not in _CHECK_KEYS:          # 拼錯的 key 會默默變成『此工具尚無分析』:在這裡擋
            out.append(f"{where}:check_status 的 key 必須是摘要卡的證據列 {_CHECK_KEYS} 之一,收到 {args.get('key')!r}")
        if not _is_str_list(args.get("products", [])) or not set(args.get("products", [])) <= set(_LOG_KINDS):
            out.append(f"{where}:products 必須是 {_LOG_KINDS} 的子集")
        if not _is_str_list(args.get("flag", ["warn"])) or not set(args.get("flag", ["warn"])) <= {STATUS_WARN, STATUS_BAD} or not args.get("flag", ["warn"]):
            out.append(f"{where}:flag 必須是 warn / bad 的非空子集")
        if args.get("absent", "not_analyzed") not in ("no_flag", "not_analyzed"):
            out.append(f"{where}:absent 必須是 no_flag 或 not_analyzed")
        refs = args.get("axis_refs", [])
        if not isinstance(refs, list):
            out.append(f"{where}:axis_refs 必須是清單")
            refs = []
        for i, v in enumerate(refs):
            if not isinstance(v, Mapping) or set(v) - {"name", "field", "fmt", "scale"} or not {"name", "field", "fmt"} <= set(v):
                out.append(f"{where}:axis_refs[{i}] 要有 name / field / fmt(可選 scale)")
                continue
            if not isinstance(v["name"], str) or not _NAME_RE.fullmatch(v["name"]):
                out.append(f"{where}:axis_refs[{i}].name 不合法:{v['name']!r}")
            if not isinstance(v["field"], str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*", v["field"]):
                out.append(f"{where}:axis_refs[{i}].field 必須是點分隔的欄位名(例 pid.limit_frac)")
            if not isinstance(v["fmt"], str) or not _FMT_RE.fullmatch(v["fmt"]):
                out.append(f"{where}:axis_refs[{i}].fmt 必須是 .Nf(N 為 0–6)")
            sc = v.get("scale", 1.0)
            if isinstance(sc, bool) or not isinstance(sc, (int, float)) or not math.isfinite(sc) or sc == 0:
                out.append(f"{where}:axis_refs[{i}].scale 必須是非零的有限數字")
    elif pred == "seg_in_flight":
        tiers = args.get("tiers")
        if ("kinds" in args) == (tiers is not None):
            out.append(f"{where}:seg_in_flight 要嘛給 kinds(單層)、要嘛給 tiers,不能兩個都給或都不給")
        if tiers is not None and (not isinstance(tiers, list) or not tiers):
            out.append(f"{where}:tiers 必須是非空清單")
        for i, t in enumerate(tiers if isinstance(tiers, list) else [args]):
            if not isinstance(t, Mapping):
                out.append(f"{where}:tiers[{i}] 必須是物件")
                continue
            if tiers is not None and set(t) - {"kinds", "in_flight", "on_hit"}:
                out.append(f"{where}:tiers[{i}] 不認得的鍵 {sorted(set(t) - {'kinds', 'in_flight', 'on_hit'})}")
            kinds = t.get("kinds")
            if not _is_str_list(kinds) or not kinds or not all(_SEG_KIND_RE.fullmatch(k) for k in kinds):
                out.append(f"{where}:tiers[{i}].kinds 必須是事件切段 kind 名稱的非空清單")
                continue
            inf = t.get("in_flight", True)
            if not isinstance(inf, bool):
                out.append(f"{where}:tiers[{i}].in_flight 必須是 bool")
            elif inf and not set(kinds) <= _IN_FLIGHT_KINDS:
                out.append(f"{where}:tiers[{i}] 要求空中,但 {sorted(set(kinds) - _IN_FLIGHT_KINDS)} 沒有 detail.in_flight(只有 {sorted(_IN_FLIGHT_KINDS)} 有)")
            if _spec(t.get("on_hit", _FLAGGED)) is None or t.get("on_hit") == _NO_FLAG:
                out.append(f"{where}:tiers[{i}].on_hit 不合法:{t.get('on_hit')!r}")
        if _spec(args.get("on_miss", _NO_FLAG)) is None:
            out.append(f"{where}:on_miss 不合法:{args.get('on_miss')!r}")
        if "pid_axes" in args:
            pa = args["pid_axes"]
            if not _is_str_list(pa) or not pa or not set(pa) <= set(AXES):
                out.append(f"{where}:pid_axes 必須是 {AXES} 的非空子集")
            if any(isinstance(t, Mapping) and t.get("kinds") != ["pid_limit"] for t in (tiers if isinstance(tiers, list) else [args])):
                out.append(f"{where}:pid_axes 只能配 kinds 只有 pid_limit 的層(只有輸出受限區段帶 PID 訊息名稱)")
    elif pred == "inventory_missing":
        ids = args.get("ids")
        if not _is_str_list(ids) or not ids or not set(ids) <= set(_ALL_INV_IDS.values()):
            out.append(f"{where}:ids 必須是盤點 id({sorted(set(_ALL_INV_IDS.values()))})的非空子集")
        sp = _spec(args.get("present", "cannot_judge:not_analyzed"))
        if sp is None or sp[0] in (_FLAGGED, _NO_FLAG):
            out.append(f"{where}:present 只能是 info / reference / cannot_judge:<原因碼>(盤點齊全不等於沒有問題)")
    elif pred == "path_reference":
        if args.get("product") not in _LOG_KINDS:
            out.append(f"{where}:product 必須是 {_LOG_KINDS} 之一")
        vals = args.get("values")
        if not isinstance(vals, list) or not vals:
            out.append(f"{where}:values 必須是非空清單")
            vals = []
        for i, v in enumerate(vals):
            if not isinstance(v, Mapping) or set(v) - {"name", "path", "fmt", "scale"} or not {"name", "path", "fmt"} <= set(v):
                out.append(f"{where}:values[{i}] 要有 name / path / fmt(可選 scale)")
                continue
            if not isinstance(v["name"], str) or not _NAME_RE.fullmatch(v["name"]):
                out.append(f"{where}:values[{i}].name 不合法:{v['name']!r}")
            try:
                resolve_path({}, v["path"])
            except ValueError as e:
                out.append(f"{where}:values[{i}].path 不合法:{e}")
            if not isinstance(v["fmt"], str) or not _FMT_RE.fullmatch(v["fmt"]):
                out.append(f"{where}:values[{i}].fmt 必須是 .Nf(N 為 0–6)")
            sc = v.get("scale", 1.0)
            if isinstance(sc, bool) or not isinstance(sc, (int, float)) or not math.isfinite(sc) or sc == 0:
                out.append(f"{where}:values[{i}].scale 必須是非零的有限數字")
    elif pred in ("steps_absent", "maneuver_absent"):
        _check_axes(where, args, out)
        if pred == "maneuver_absent":
            sp = _spec(args.get("present", _NO_FLAG))
            if sp is None or sp[0] == _FLAGGED:
                out.append(f"{where}:present 只能是 no_flag / info / reference / cannot_judge:<原因碼>(有操作段不是旗標)")
    elif pred == "kinematic_lag":
        src = args.get("sources", ["rate", "yaw"])
        if not _is_str_list(src) or not src or not set(src) <= {"rate", "yaw"}:
            out.append(f"{where}:sources 必須是 rate / yaw 的非空子集")
        _check_axes(where, args, out)
    elif pred == "always":
        sp = _spec(args.get("outcome"))
        if sp is None or sp[0] not in (_INFO, _CANNOT):
            out.append(f"{where}:always 的 outcome 只能是 info 或 cannot_judge:<原因碼>(不能憑空出旗標或未見旗標)")


def _only_cannot(trigger: Any) -> bool:
    """這個觸發是不是**只會**判不了(固定判不了、``steps_absent``、``maneuver_absent`` 的 ``present`` 是判不了)——這種規則的 ``judgment`` 就是判不了時的字句。"""
    if not isinstance(trigger, Mapping):
        return False
    pred, args = trigger.get("pred"), trigger.get("args", {})
    args = args if isinstance(args, Mapping) else {}
    if pred == "steps_absent":
        return True
    if pred == "always":
        return (_spec(args.get("outcome")) or ("", ""))[0] == _CANNOT
    if pred == "maneuver_absent":
        return (_spec(args.get("present", _NO_FLAG)) or ("", ""))[0] == _CANNOT
    return False


def _check_rule(i: int, r: Any, out: list[str]) -> None:
    where = f"rules[{i}]"
    if not isinstance(r, Mapping):
        out.append(f"{where}:必須是物件")
        return
    rid = r.get("id")
    where = f"{where}({rid})"
    miss = [k for k in _REQUIRED_RULE_KEYS if k not in r]
    if miss:
        out.append(f"{where}:缺必要欄位 {miss}")
    extra = set(r) - _RULE_KEYS
    if extra:
        out.append(f"{where}:不認得的欄位 {sorted(extra)}")
    if not isinstance(rid, str) or not _ID_RE.fullmatch(rid):
        out.append(f"{where}:id 必須帶命名空間 ADV:(例 ADV:ABORT-osc),和知識庫 ID 分開")
    layer = r.get("layer")
    if layer not in LAYERS:
        out.append(f"{where}:layer 必須是 {LAYERS} 之一")
    node = r.get("node")
    if node is not None and node not in _NODE_IDS + _PLACES:
        out.append(f"{where}:node 必須是 {_NODE_IDS + _PLACES} 之一")
    kind = r.get("kind")
    if kind not in KINDS:
        out.append(f"{where}:kind 必須是 {KINDS} 之一")
    lv = r.get("level")
    if not _is_str_list(lv) or not lv or not set(lv) <= set(LEVELS):
        out.append(f"{where}:level 必須是 {LEVELS} 的非空子集")
    ap = r.get("applies_to")
    if ap is not None:
        if not isinstance(ap, Mapping) or set(ap) - {"kinds", "lift_layout", "frame_class"}:
            out.append(f"{where}:applies_to 只能有 kinds / lift_layout / frame_class")
        else:
            if not _is_str_list(ap.get("kinds", [])) or not set(ap.get("kinds", [])) <= set(_VEHICLE_KINDS):
                out.append(f"{where}:applies_to.kinds 必須是 {_VEHICLE_KINDS} 的子集")
            if not _is_str_list(ap.get("lift_layout", [])) or not set(ap.get("lift_layout", [])) <= set(_LIFT_LAYOUTS):
                out.append(f"{where}:applies_to.lift_layout 必須是 {_LIFT_LAYOUTS} 的子集")
            fc = ap.get("frame_class", [])
            if not isinstance(fc, list) or not all(isinstance(x, int) and not isinstance(x, bool) for x in fc):
                out.append(f"{where}:applies_to.frame_class 必須是整數清單")
    tr = r.get("trigger")
    if not isinstance(tr, Mapping) or set(tr) - {"pred", "args", "requires"}:
        out.append(f"{where}:trigger 只能有 pred / args / requires")
    else:
        pred = tr.get("pred")
        if pred not in PREDICATES:
            out.append(f"{where}:謂詞 {pred!r} 不在白名單 {tuple(PREDICATES)}")
        else:
            _check_args(where, pred, tr.get("args", {}), out)
        req = tr.get("requires", {})
        if not isinstance(req, Mapping) or set(req) - {"products", "inventory"}:
            out.append(f"{where}:requires 只能有 products / inventory")
        else:
            if not _is_str_list(req.get("products", [])) or not set(req.get("products", [])) <= set(_LOG_KINDS):
                out.append(f"{where}:requires.products 必須是 {_LOG_KINDS} 的子集")
            if not _is_str_list(req.get("inventory", [])) or not set(req.get("inventory", [])) <= set(_ALL_INV_IDS.values()):
                out.append(f"{where}:requires.inventory 必須是盤點 id 的子集")
    after = r.get("after", [])
    if not _is_str_list(after):
        out.append(f"{where}:after 必須是規則 id 的清單")
    when = r.get("when")
    if when is not None:
        conds = when.get("any") if isinstance(when, Mapping) and set(when) == {"any"} else None
        if not isinstance(conds, list) or not conds:
            out.append(f"{where}:when 必須是 {{\"any\": [{{\"rule\": id, \"outcomes\": [...]}} 或 {{\"verdict\": [...]}}]}}")
        else:
            for c in conds:
                if isinstance(c, Mapping) and set(c) == {"verdict"}:          # 摘要卡的結論(例:有警示時才提醒只和相近架次比)
                    if not _is_str_list(c["verdict"]) or not c["verdict"] or not set(c["verdict"]) <= set(STATUSES):
                        out.append(f"{where}:when.any 的 verdict 必須是 {STATUSES} 的非空子集")
                elif (not isinstance(c, Mapping) or set(c) != {"rule", "outcomes"} or not _is_str_list(c.get("outcomes")) or not c.get("outcomes")
                        or not set(c["outcomes"]) <= set(OUTCOMES)):
                    out.append(f"{where}:when.any 的每一項要有 rule 與 outcomes(OUTCOMES 的非空子集),或只有 verdict")
                elif not _is_str_list(after) or c["rule"] not in after:
                    out.append(f"{where}:when 引用的 {c['rule']!r} 必須列在 after 裡")
    refs = r.get("kb_refs", [])
    ana = r.get("analyzer_refs", [])
    if not isinstance(refs, list):
        out.append(f"{where}:kb_refs 必須是清單")
        refs = []
    for j, ref in enumerate(refs):
        anc = ref.get("anchor") if isinstance(ref, Mapping) else None
        if (not isinstance(ref, Mapping) or set(ref) != {"file", "anchor"} or ref.get("file") not in KB_FILES or not isinstance(anc, Mapping)
                or set(anc) != {"kind", "text"} or anc.get("kind") not in ANCHOR_KINDS or not isinstance(anc.get("text"), str) or not anc.get("text")):
            out.append(f"{where}:kb_refs[{j}] 必須是 {{file: {KB_FILES} 之一, anchor: {{kind: {ANCHOR_KINDS} 之一, text}}}}(不存行號)")
        else:                                           # 錨點文字會印進報告:數字可以(知識庫標題本來就有),參數名、結論字、來源專案字樣不行
            out += text_problems(anc["text"], f"{where}.kb_refs[{j}].anchor.text", digits=False)
    if not _is_str_list(ana) or not all(_ANALYZER_REF_RE.fullmatch(a) for a in ana):
        out.append(f"{where}:analyzer_refs 必須是『模組.名稱』的清單(例 windows.tail_note)")
    if not refs and not ana:
        out.append(f"{where}:kb_refs 與 analyzer_refs 至少要有一個(每條判讀都要有出處)")
    ext = r.get("external_refs", [])
    if not isinstance(ext, list):
        out.append(f"{where}:external_refs 必須是清單")
        ext = []
    for j, e in enumerate(ext):
        ok = isinstance(e, Mapping) and ((set(e) == {"code"} and isinstance(e.get("code"), str) and _EXT_CODE_RE.fullmatch(e["code"]) is not None)
                                         or (set(e) == {"video", "t"} and isinstance(e.get("video"), str) and _VIDEO_RE.fullmatch(e["video"]) is not None
                                             and isinstance(e.get("t"), str) and _TIME_RE.fullmatch(e["t"]) is not None))
        if not ok:
            out.append(f"{where}:external_refs[{j}] 只能存錨點代號 {{code}} 或 {{video, t}}(不抄段落文字與數值):{e!r}")
    text = r.get("text")
    if not isinstance(text, Mapping) or set(text) - set(_TEXT_KEYS) or not text.get("title") or not text.get("judgment"):
        out.append(f"{where}:text 要有 title、judgment(可選 check_first、do_not、cannot),不能有其他鍵")
    else:
        for k in _TEXT_KEYS:
            out += text_problems(text.get(k, ""), f"{where}.text.{k}")
        if "cannot" in text and (not isinstance(text["cannot"], str) or not text["cannot"]):
            out.append(f"{where}:text.cannot 給了就不能是空的")
        if "cannot" in text and _only_cannot(tr):
            out.append(f"{where}:這條規則只會判不了,judgment 就是判不了時的字句,不要另給 text.cannot")
    lf = r.get("log_fields", [])
    if not _is_str_list(lf) or not all(_LOG_FIELD_RE.fullmatch(f) for f in lf):
        out.append(f"{where}:log_fields 只准 MSG 或 MSG.Field 格式(例 RATE.YOut、XKF4):{lf!r}")
    uf = r.get("user_facts", [])
    if not _is_str_list(uf):
        out.append(f"{where}:user_facts 必須是字串清單")
    else:
        for k, f in enumerate(uf):
            out += text_problems(f, f"{where}.user_facts[{k}]")
    th = r.get("threshold")
    if th is not None:
        if (not isinstance(th, Mapping) or set(th) - {"tag", "policy", "text", "kb_file", "ref"} or th.get("tag") != "官方原文"
                or th.get("policy") != "display_only" or not isinstance(th.get("text"), str) or not th.get("text") or th.get("kb_file") not in KB_FILES):
            out.append(f"{where}:threshold 只准 tag=官方原文、policy=display_only,並給 text 與 kb_file(作者或本專案的數值一律擋掉)")
        else:
            out += text_problems(th["text"], f"{where}.threshold.text", digits=False)      # 官方原文有數字;參數名、結論字、來源專案字樣照樣擋
            if "ref" in th and (not isinstance(th["ref"], str) or not _EXT_CODE_RE.fullmatch(th["ref"])):
                out.append(f"{where}:threshold.ref 必須是錨點代號")
        if isinstance(tr, Mapping) and tr.get("pred") != "path_reference":
            out.append(f"{where}:有門檻的規則只能用 path_reference(並列量測值,永遠不出旗標)")
    ab = r.get("abort")
    if kind == "abort":
        if ab not in ABORT_CONDITIONS:
            out.append(f"{where}:中止類規則要指明 §4 的條件 {ABORT_CONDITIONS}")
        for k in ("judgment", "cannot"):
            if isinstance(text, Mapping) and (k == "judgment" or k in text) and NOT_FLIGHT_ORDER not in str(text.get(k, "")):
                out.append(f"{where}:中止類規則的 {k} 一定要寫「{NOT_FLIGHT_ORDER}」")
    elif ab is not None:
        out.append(f"{where}:只有 kind=abort 的規則可以有 abort")
    gn = r.get("grey_nodes", [])
    if not _is_str_list(gn) or not all(g.split(".")[0] in _NODE_IDS and (g.count(".") == 0 or (g.count(".") == 1 and g.split(".")[1] in AXES)) for g in gn):
        out.append(f"{where}:grey_nodes 必須是節點 id 或『節點.軸』:{gn!r}")


def _topo(rules: Sequence[Mapping[str, Any]]) -> tuple[list[int], list[str]]:
    """依 ``after`` 的拓撲順序(同層保持規則表順序);回傳 ``(順序, 問題)``——引用不存在的 id 或有環都是問題。"""
    ids = [r.get("id") for r in rules]
    pos = {rid: i for i, rid in enumerate(ids)}
    probs: list[str] = []
    deps: list[set[int]] = []
    for r in rules:
        d = set()
        for a in r.get("after", []) if isinstance(r.get("after", []), list) else []:
            if a not in pos:
                probs.append(f"{r.get('id')}:after 引用不存在的規則 {a!r}")
            else:
                d.add(pos[a])
        deps.append(d)
    order: list[int] = []
    done: set[int] = set()
    while len(order) < len(rules):
        ready = [i for i in range(len(rules)) if i not in done and deps[i] <= done]
        if not ready:
            probs.append(f"after 有環:{sorted(str(ids[i]) for i in range(len(rules)) if i not in done)}")
            break
        order.append(ready[0])
        done.add(ready[0])
    return order, probs


def registry_problems(reg: Any) -> list[str]:
    """規則表的所有問題(空 = 合規):頂層欄位、每條規則的結構與允許值、謂詞白名單與參數、文字政策、出處格式、門檻政策、id 唯一、``after`` 無環。
    **不**比對知識檔(錨點一致性在測試裡讀檔比對,執行期不解析 .md)。"""
    out: list[str] = []
    if not isinstance(reg, Mapping):
        return ["規則表必須是 JSON 物件"]
    miss = [k for k in _TOP_KEYS if k not in reg]
    if miss:
        out.append(f"缺頂層欄位 {miss}")
    extra = set(reg) - set(_TOP_KEYS)
    if extra:
        out.append(f"不認得的頂層欄位 {sorted(extra)}")
    if reg.get("schema") != SCHEMA_VERSION:
        out.append(f"schema 必須是 {SCHEMA_VERSION}")
    out += text_problems(reg.get("kb_note", ""), "kb_note")
    nal = reg.get("not_analyzed_layers", [])
    if not _is_str_list(nal) or not set(nal) <= set(_NODE_IDS):
        out.append(f"not_analyzed_layers 必須是分層樹節點 {_NODE_IDS} 的子集")
    if reg.get("tensions", []) != []:
        out.append("tensions 是保留給官方與影片張力的掛點(待決 7),第一批必須是空清單")
    rules = reg.get("rules")
    if not isinstance(rules, list):
        return out + ["rules 必須是清單"]
    for i, r in enumerate(rules):
        _check_rule(i, r, out)
    ids = [r.get("id") for r in rules if isinstance(r, Mapping)]
    dup = sorted({str(i) for i in ids if ids.count(i) > 1})
    if dup:
        out.append(f"規則 id 重複:{dup}")
    if all(isinstance(r, Mapping) for r in rules):
        out += _topo(rules)[1]
    return out


def validate_registry(reg: Any) -> None:
    """``registry_problems`` 不是空的就丟 ``ValueError``(列出全部問題)——規則表寫錯時大聲失敗,不默默畫出壞判讀。"""
    probs = registry_problems(reg)
    if probs:
        raise ValueError("規則表不合法:\n  " + "\n  ".join(probs))


@functools.lru_cache(maxsize=8)
def _load_cached(path: str) -> tuple[Any, str]:
    raw = Path(path).read_bytes()
    reg = json.loads(raw.decode("utf-8"))
    validate_registry(reg)
    return reg, hashlib.sha256(raw).hexdigest()


def load_registry(path: str | Path | None = None) -> dict[str, Any]:
    """讀規則表(預設 ``DEFAULT_RULES_PATH``)、驗證、回傳一份深拷貝(呼叫端改了也不影響快取)。同一個路徑只讀一次檔(``lru_cache``)。"""
    p = Path(path) if path is not None else DEFAULT_RULES_PATH
    return copy.deepcopy(_load_cached(str(p.resolve()))[0])


def registry_file_sha256(path: str | Path | None = None) -> str:
    """規則表檔案位元組的 sha256(報告記錄用;與 ``load_registry`` 共用快取)。"""
    p = Path(path) if path is not None else DEFAULT_RULES_PATH
    return _load_cached(str(p.resolve()))[1]


def registry_digest(reg: Mapping[str, Any]) -> str:
    """規則表內容的 sha256(``json.dumps(sort_keys=True)``;與檔案排版無關,合成的規則表也有):``AdviceModel.registry_digest``。"""
    return hashlib.sha256(json.dumps(reg, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def kb_digests(kb_dir: str | Path | None = None, files: Sequence[str] = KB_FILES) -> dict[str, str]:
    """知識檔的 sha256(執行期用 hashlib 算,不寫死在規則表裡——寫死會過期):``{檔名: sha256}``;檔案不存在的不列。只讀位元組,不解析。"""
    d = Path(kb_dir) if kb_dir is not None else KB_DIR
    out: dict[str, str] = {}
    for f in files:
        p = d / f
        if p.is_file():
            out[f] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


# ================================================================ 評估

def _real(x: Any) -> float | None:
    """有限的實數(不是 bool)→ ``float``;其他 → None(同 ``core.pid_summary._real``)。"""
    if isinstance(x, bool) or not isinstance(x, numbers.Real):
        return None
    v = float(x)
    return v if math.isfinite(v) else None


def _idx_path(prefix: str, idx: Sequence[int], suffix: str = "") -> str:
    return f"{prefix}[{','.join(str(i) for i in idx)}]{suffix}"


def _list(x: Any) -> list[Any]:
    return x if isinstance(x, list) else []


@dataclass(frozen=True)
class _Hit:
    """謂詞的回傳:結果、原因碼、缺的訊息、出處、數字鍵(已登記在 ``_Ctx.numbers``)、逐軸細節。"""
    outcome: str
    reason: str = ""
    missing: tuple[str, ...] = ()
    evidence: tuple[EvidenceRef, ...] = ()
    numbers: tuple[str, ...] = ()
    axes: tuple[tuple[str, str], ...] = ()


def _cannot(reason: str, **kw: Any) -> _Hit:
    return _Hit(_CANNOT, reason, **kw)


def _card_span(summary: SummaryModel) -> tuple[float, float] | None:
    """卡片的指定範圍:只有範圍是『指定區間』時才篩區段(與 ``build_summary`` 的 ``custom_span`` 相同),否則 None(整份)。"""
    if summary.scope.startswith(_CUSTOM_LABEL) and summary.scope_span is not None:
        return (float(summary.scope_span[0]), float(summary.scope_span[1]))
    return None


class _Ctx:
    """一次 ``evaluate`` 的工作狀態(輸入的正規化、卡片的列、數字表)。"""

    def __init__(self, products: Mapping[str, Mapping[str, Any]], summary: SummaryModel, gate: VehicleGate,
                 pending: Collection[str], failed: Mapping[str, str] | None, notes: Mapping[str, str] | None,
                 pid_msgs: Mapping[str, str] | None = None):
        self.products = products
        self.gate = gate
        self.pid_msgs = dict(pid_msgs or {})         # 姿態軸 → PID 訊息名稱(與摘要卡同一個取法,``_pid_msgs``)
        self.failed = dict(failed or {})
        self.notes = dict(notes or {})
        # 已經有產物、失敗或不適用的分析不是『分析中』(同 build_summary)
        self.pending = tuple(k for k in dict.fromkeys(str(k) for k in (pending or ())) if k not in products and k not in self.failed and k not in self.notes)
        self.summary = summary
        self.checks = {c.key: c for c in summary.checks}
        self.sum_numbers = {n.key: n for n in summary.numbers}
        inv = self.product("inventory")
        files = inv.get("files") if inv is not None else None
        first = files[0] if isinstance(files, list) and files and isinstance(files[0], Mapping) else None
        self.inv_file: Mapping[str, Any] | None = first
        an = first.get("analyses") if first is not None else None
        self.inv_analyses: Mapping[str, Any] = an if isinstance(an, Mapping) else {}
        self.span = _card_span(summary)              # 範圍只有一個來源:卡片(卡片的列與區段謂詞看同一段)
        self.numbers: dict[str, TracedNumber] = {}
        self.fw_verified, self.fw_evidence = self._firmware()

    def product(self, kind: str) -> Mapping[str, Any] | None:
        """產物;這個分析被報告為失敗時視同沒有(失敗優先,同 ``build_summary``)。"""
        if kind in self.failed:
            return None
        d = self.products.get(kind)
        return d if isinstance(d, Mapping) else None

    def need(self, kinds: Sequence[str]) -> _Hit | None:
        """這幾個分析都有產物 → None;否則判不了:任何一個失敗 → ``stage_failed``(優先),還在跑 → ``pending``,其他(沒跑、不適用)→ ``not_analyzed``。"""
        ks = list(dict.fromkeys(kinds))
        for k in ks:
            if k in self.failed:
                return _cannot("stage_failed", evidence=(EvidenceRef(k, "$"),))
        for k in ks:
            if self.product(k) is None and k in self.pending:
                return _cannot("pending")
        for k in ks:
            if self.product(k) is None:
                return _cannot("not_analyzed")
        return None

    def inv_need(self, ids: Sequence[str]) -> _Hit | None:
        """盤點的這幾列都不缺訊息 → None;盤點本身失敗 / 分析中 / 沒有 → 對應的判不了;缺訊息 → ``missing_data``(列出訊息名稱,出處 = 第一個缺的列)。
        比照 ``build_summary`` 的 ``inv_missing``:``ok`` 為假且不是 ``na`` 的列才算缺,名稱去掉『(有格式但 0 筆)』之類的說明。"""
        h = self.need(("inventory",))
        if h is not None:
            return h
        names: list[str] = []
        first: str | None = None
        for aid in ids:
            for label, a in self.inv_analyses.items():
                if _ALL_INV_IDS.get(label) != aid or not isinstance(a, Mapping) or a.get("ok") or a.get("na"):
                    continue
                got = [m for m in (str(x).split("（")[0].strip() for x in (a.get("missing") or ())) if m]
                if got and first is None:
                    first = label
                names += [m for m in got if m not in names]
        if names:
            return _cannot("missing_data", missing=tuple(names), evidence=(EvidenceRef("inventory", f'$.files[0].analyses["{first}"].missing'),))
        return None

    def _firmware(self) -> tuple[bool | None, EvidenceRef | None]:
        """韌體是否查證(與摘要卡 ``firmware()`` 同一個順序:rate / segments / yaw / balance 的 ``firmware_verified``,再來是盤點)。"""
        for k in ("rate", "segments", "yaw", "balance"):
            d = self.product(k)
            v = d.get("firmware_verified") if d is not None else None
            if isinstance(v, bool):
                return v, EvidenceRef(k, "$.firmware_verified")
        fw = self.inv_file.get("firmware") if self.inv_file is not None else None
        v = fw.get("verified") if isinstance(fw, Mapping) else None
        if isinstance(v, bool):
            return v, EvidenceRef("inventory", "$.files[0].firmware.verified")
        return None, None

    def add(self, key: str, text: str, value: float, product: str, path: str, op: str = "value", scale: float = 1.0) -> str:
        self.numbers[key] = TracedNumber(key, text, value, EvidenceRef(product, path), op, scale)
        return key

    def count(self, key: str, n: int, product: str, path: str, op: str = "count") -> str:
        return self.add(key, str(int(n)), float(n), product, path, op)


# ---------------------------------------------------------------- 謂詞(白名單)

def _axis_refs(ctx: _Ctx, rid: str, refs: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    """摘要卡逐軸列(``SummaryModel.axes``)出處視窗裡的欄位,只當參考值並列(例:主圖視窗各軸的 LIMIT 佔比,與卡片同一個視窗)。
    解不出一個有限數字的軸就不列(不影響結果);鍵是 ``規則 id|名稱.軸``。"""
    keys: list[str] = []
    for v in refs:
        sc = float(v.get("scale", 1.0))
        for row in ctx.summary.axes:
            ev = row.evidence
            D = ctx.product(ev.product) if ev is not None else None
            if ev is None or D is None:
                continue
            path = f"{ev.json_path}.{v['field']}"
            try:
                got = resolve_path(D, path)
            except ValueError:
                continue
            x = _real(got[0]) if len(got) == 1 else None
            if x is None:
                continue
            val = x * sc
            keys.append(ctx.add(f"{rid}|{v['name']}.{row.axis}", format(val, v["fmt"]), val, ev.product, path, "value", sc))
    return tuple(keys)


def _p_check_status(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """摘要卡的一列(``Check.key``):fail → ``stage_failed``;na → 缺訊息時 ``missing_data``(列出訊息),否則產物失敗 / 分析中 / 沒跑或不適用 → 對應的
    stage_failed / pending / not_analyzed(例『盤點未完成』、``notes`` 裡的分析),產物都在 → ``missing_data``(例『無法判斷是否在空中』、沒有分析視窗);
    沒有判定門檻的列 → ``reference``;狀態在 ``flag`` 裡 → ``flagged``;其他 → ``no_flag``。
    列不存在:產物失敗 / 分析中 / 沒跑 → 對應的判不了;產物都在 → ``absent``(預設 ``not_analyzed``;落地偵測缺失這種『沒事就沒有列』的用 ``no_flag``)。
    ``axis_refs``(可選):列有判定時,另外並列卡片逐軸列出處視窗裡的欄位(``_axis_refs``,只當參考,不影響結果)。"""
    key = args["key"]
    prods = list(args.get("products", []))
    flag = set(args.get("flag", [STATUS_WARN]))
    c = ctx.checks.get(key)
    if c is None:
        h = ctx.need(prods)
        if h is not None:
            return h
        return _Hit(_NO_FLAG) if args.get("absent", "not_analyzed") == "no_flag" else _cannot("not_analyzed")
    ev = (c.evidence,) if c.evidence is not None else ()
    if c.status == STATUS_FAIL:
        return _cannot("stage_failed", evidence=ev)
    nums = tuple(ctx.add(f"{rid}|{k}", ctx.sum_numbers[k].text, ctx.sum_numbers[k].value, ctx.sum_numbers[k].evidence.product,
                         ctx.sum_numbers[k].evidence.json_path, ctx.sum_numbers[k].op, ctx.sum_numbers[k].scale) for k in c.numbers)
    if c.status != STATUS_NA:
        nums += _axis_refs(ctx, rid, args.get("axis_refs", ()))
    if c.status == STATUS_NA:
        if c.missing:
            return _cannot("missing_data", missing=c.missing, evidence=ev)
        h = ctx.need(prods)
        if h is not None:
            return h
        return _cannot("missing_data", evidence=ev)
    if not c.judged:
        return _Hit(_REFERENCE, evidence=ev, numbers=nums)
    if c.status in flag:
        return _Hit(_FLAGGED, evidence=ev, numbers=nums)
    return _Hit(_NO_FLAG, evidence=ev, numbers=nums)


def _p_seg_in_flight(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """事件切段(與卡片的計數列同一組規則):候選 = kind 符合、不在落地尾段、範圍是『指定區間』時與它重疊的區段;要求空中的層:候選裡有 ``in_flight`` 『未知(…)』
    → ``missing_data``(不當成 0),只數 ``in_flight == '是'``。依序試每一層,第一個有命中的層給 ``on_hit``;都沒有 → ``on_miss``(預設 ``no_flag``)。
    ``pid_axes``(可選,只配 ``pid_limit``):只算這幾個姿態軸的 PID 訊息的受限區段(``detail.message``;卡片的空中 LIMIT 列是三軸合計);
    不知道這個機型的 PID 訊息名稱 → ``not_analyzed``(分不出哪些區段屬於這幾軸);沒有命中而 PID 盤點缺訊息 → ``missing_data``(不說『未見』)。"""
    h = ctx.need(("inventory", "segments"))
    if h is not None:
        return h
    msgs: set[str] | None = None
    if args.get("pid_axes"):
        msgs = {str(ctx.pid_msgs[a]) for a in args["pid_axes"] if ctx.pid_msgs.get(a)}
        if not msgs:
            return _cannot("not_analyzed")
    S = ctx.product("segments")
    assert S is not None
    segs = _list(S.get("segments"))
    tiers = args.get("tiers") or [{"kinds": args["kinds"], "in_flight": args.get("in_flight", True), "on_hit": args.get("on_hit", _FLAGGED)}]
    for t in tiers:
        kinds = set(t["kinds"])
        inf = t.get("in_flight", True)
        cand = [i for i, s in enumerate(segs) if isinstance(s, Mapping) and s.get("kind") in kinds and (not inf or not in_landing_tail(s, S))
                and (ctx.span is None or _overlaps(s, ctx.span)) and (msgs is None or str((s.get("detail") or {}).get("message", "")) in msgs)]
        if inf:
            unk = [i for i in cand if str((segs[i].get("detail") or {}).get("in_flight", "")).startswith("未知")]
            if unk:
                return _cannot("missing_data", evidence=(EvidenceRef("segments", _idx_path("$.segments", unk, ".detail.in_flight")),))
            hits = [i for i in cand if (segs[i].get("detail") or {}).get("in_flight") == "是"]
        else:
            hits = cand
        if hits:
            path = _idx_path("$.segments", hits)
            key = ctx.count(f"{rid}|segments.{'+'.join(t['kinds'])}", len(hits), "segments", path)     # 鍵用區段 kind(報告裡印得出意思,不是層的序號)
            t0, t1 = _real(segs[hits[0]].get("start_s")), _real(segs[hits[0]].get("end_s"))
            ev = EvidenceRef("segments", path, t0, t1) if t0 is not None and t1 is not None and t1 >= t0 else EvidenceRef("segments", path)
            o, r = _spec(t.get("on_hit", _FLAGGED)) or (_FLAGGED, "")
            return _Hit(o, r, evidence=(ev,), numbers=(key,))
    if msgs is not None:                          # 沒有命中:PID 盤點缺訊息時不能說『未見』(同卡片的空中 LIMIT 列)
        short = ctx.inv_need(("pid",))
        if short is not None:
            return short
    o, r = _spec(args.get("on_miss", _NO_FLAG)) or (_NO_FLAG, "")
    return _Hit(o, r)


def _p_inventory_missing(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """盤點缺這幾列的訊息 → ``missing_data``(列出訊息);盤點齊全 → ``present``(預設 ``cannot_judge:not_analyzed``:有訊息不等於這個工具分析了它)。"""
    h = ctx.inv_need(args["ids"])
    if h is not None:
        return h
    o, r = _spec(args.get("present", "cannot_judge:not_analyzed")) or (_CANNOT, "not_analyzed")
    return _Hit(o, r)


def _p_path_reference(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """只取值、不比較:每個路徑恰好解出一個數字 → ``reference``(數字依 ``fmt`` 格式化並登記出處);任何一個解不出 → ``missing_data``。"""
    p = args["product"]
    h = ctx.need((p,))
    if h is not None:
        return h
    D = ctx.product(p)
    keys: list[str] = []
    for v in args["values"]:
        got = resolve_path(D, v["path"])
        x = _real(got[0]) if len(got) == 1 else None
        if x is None:
            return _cannot("missing_data", evidence=(EvidenceRef(p, v["path"]),))
        sc = float(v.get("scale", 1.0))
        val = x * sc
        keys.append(ctx.add(f"{rid}|{v['name']}", format(val, v["fmt"]), val, p, v["path"], "value", sc))
    return _Hit(_REFERENCE, evidence=tuple(EvidenceRef(p, v["path"]) for v in args["values"]), numbers=tuple(keys))


def _p_steps_absent(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """rate 各軸有沒有乾淨階躍:要求的軸**全部**沒有 → ``needs_test``(要階躍或雙向脈衝才能談過衝);有任何一軸有 → ``not_analyzed``(本工具不判讀過衝)。"""
    h = ctx.need(("rate",))
    if h is not None:
        return h
    R = ctx.product("rate")
    assert R is not None
    wins = [w for w in _list(R.get("windows")) if isinstance(w, Mapping)]
    if R.get("error") or not wins:
        return _cannot("missing_data", evidence=(EvidenceRef("rate", "$.windows"),))
    axes = []
    for ax in args.get("axes", list(AXES)):
        has = any(isinstance(st := ((w.get("axes") or {}).get(ax) or {}).get("steps"), list) and len(st) > 0 for w in wins)
        axes.append((ax, "steps" if has else "no_steps"))
    reason = "needs_test" if all(s == "no_steps" for _a, s in axes) else "not_analyzed"
    return _cannot(reason, axes=tuple(axes), evidence=(EvidenceRef("rate", "$.windows"),))


def _p_maneuver_absent(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """事件切段的 ``maneuver_<軸>`` 區段(範圍是『指定區間』時只算重疊的):有軸一段都沒有 → ``needs_test``(該軸追蹤結論要專門的操作);每軸都有 → ``present``
    (預設 ``no_flag``;操作段只是『期望角速率超過門檻』,分不出是不是單軸、回中握桿的專門激勵時,規則表用 ``cannot_judge:needs_user``)。"""
    h = ctx.need(("segments",))
    if h is not None:
        return h
    S = ctx.product("segments")
    assert S is not None
    segs = _list(S.get("segments"))
    axes, keys = [], []
    for ax in args.get("axes", list(AXES)):
        idx = [i for i, s in enumerate(segs) if isinstance(s, Mapping) and s.get("kind") == f"maneuver_{ax}" and (ctx.span is None or _overlaps(s, ctx.span))]
        keys.append(ctx.count(f"{rid}|maneuver.{ax}", len(idx), "segments", _idx_path("$.segments", idx)))
        axes.append((ax, "present" if idx else "absent"))
    if any(s == "absent" for _a, s in axes):
        return _cannot("needs_test", axes=tuple(axes), numbers=tuple(keys))
    o, r = _spec(args.get("present", _NO_FLAG)) or (_NO_FLAG, "")
    return _Hit(o, r, axes=tuple(axes), numbers=tuple(keys))


def _p_kinematic_lag(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """逐窗找『外環運動學,不是內迴圈延遲』:yaw 的 ``quadrature.reliable and matches_quarter_period``,或 rate 某軸 ``lag.reliable and near_quarter_period``
    (追蹤頁 ※運動學 的同一條規則)。有命中 → ``info``(數字 = 命中窗數 / 窗數);都沒有:有來源失敗 / 分析中 / 沒跑 / 帶 error / 一個可分析的視窗都沒有
    (yaw 全被略過、rate 沒有視窗)→ 對應的判不了(沒有視窗是 ``missing_data``,同 ``steps_absent``),每個來源都有視窗而沒命中才是 ``no_flag``。"""
    src = list(args.get("sources", ["rate", "yaw"]))
    keys: list[str] = []
    axes: list[tuple[str, str]] = []
    evs: list[EvidenceRef] = []
    unresolved: list[_Hit] = []
    if "yaw" in src:
        Y = ctx.product("yaw")
        if Y is None or Y.get("error"):
            unresolved.append(ctx.need(("yaw",)) or _cannot("missing_data", evidence=(EvidenceRef("yaw", "$.error"),)))
        else:
            ws = _list(Y.get("windows"))
            live = [j for j, w in enumerate(ws) if isinstance(w, Mapping) and not w.get("skipped")]
            if not live:
                unresolved.append(_cannot("missing_data", evidence=(EvidenceRef("yaw", "$.windows"),)))
            idx = [j for j in live if (q := ws[j].get("quadrature") or {}).get("reliable") and q.get("matches_quarter_period")]
            if idx:
                keys.append(ctx.count(f"{rid}|yaw.quadrature", len(idx), "yaw", _idx_path("$.windows", idx, ".quadrature.matches_quarter_period"), "count_true"))
                keys.append(ctx.count(f"{rid}|yaw.windows", len(live), "yaw", "$.windows[!skipped]"))
                axes.append(("yaw", "quadrature"))
                evs.append(EvidenceRef("yaw", _idx_path("$.windows", idx, ".quadrature")))
    if "rate" in src:
        R = ctx.product("rate")
        wins = [w for w in _list(R.get("windows")) if isinstance(w, Mapping)] if R is not None else []
        if R is None or R.get("error"):
            unresolved.append(ctx.need(("rate",)) or _cannot("missing_data", evidence=(EvidenceRef("rate", "$.error"),)))
        else:
            if not wins:
                unresolved.append(_cannot("missing_data", evidence=(EvidenceRef("rate", "$.windows"),)))
            for ax in args.get("axes", list(AXES)):
                idx = [i for i, w in enumerate(wins) if (lag := (((w.get("axes") or {}).get(ax) or {}).get("lag") or {})).get("reliable")
                       and lag.get("near_quarter_period")]
                if idx:
                    keys.append(ctx.count(f"{rid}|rate.{ax}.kinematic", len(idx), "rate", _idx_path("$.windows", idx, f".axes.{ax}.lag.near_quarter_period"),
                                          "count_true"))
                    axes.append((ax, "lag"))
                    evs.append(EvidenceRef("rate", _idx_path("$.windows", idx, f".axes.{ax}.lag")))
    if keys:
        return _Hit(_INFO, evidence=tuple(evs), numbers=tuple(keys), axes=tuple(axes))
    for want in ("stage_failed", "pending", "not_analyzed", "missing_data"):
        for u in unresolved:
            if u.reason == want:
                return u
    return _Hit(_NO_FLAG)


def _p_firmware_unverified(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit | None:
    """韌體未查證 → ``info``(全域加註,不是分析器旗標,所以不是『判讀起點』);已查證 → None(沒有要加註的,這條不出結果、記在 ``skipped``);
    不知道 → 盤點的 pending / stage_failed / not_analyzed,否則 ``missing_data``。"""
    v, ev = ctx.fw_verified, ctx.fw_evidence
    if v is False:
        return _Hit(_INFO, evidence=(ev,) if ev is not None else ())
    if v is True:
        return None
    return ctx.need(("inventory",)) or _cannot("missing_data")


def _p_vehicle_gate(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """頁頂的機型 chip:多旋翼 → ``not_applicable_vehicle``;其他會被評估到的模式(完整、初步、不沿用)→ ``info``。閘門本身在 ``_gate`` 算。"""
    g = ctx.gate
    if g.mode == "not_applicable":
        return _cannot("not_applicable_vehicle")
    return _Hit(_INFO)


def _p_always(ctx: _Ctx, rid: str, args: Mapping[str, Any]) -> _Hit:
    """固定結果(流程提示、免責句、『此工具尚無分析』):``info`` 或 ``cannot_judge:<原因碼>``。"""
    o, r = _spec(args["outcome"]) or (_INFO, "")
    return _Hit(o, r)


#: 謂詞白名單:名稱 → 函式。規則表只能用這些名稱,參數形狀見 ``_PRED_ARGS``。回傳 ``_Hit``;None = 這條規則這次沒有話說(不出結果,記在 ``skipped``)。
PREDICATES = {
    "check_status": _p_check_status,
    "seg_in_flight": _p_seg_in_flight,
    "inventory_missing": _p_inventory_missing,
    "path_reference": _p_path_reference,
    "steps_absent": _p_steps_absent,
    "maneuver_absent": _p_maneuver_absent,
    "kinematic_lag": _p_kinematic_lag,
    "firmware_unverified": _p_firmware_unverified,
    "vehicle_gate": _p_vehicle_gate,
    "always": _p_always,
}
_PRED_ARGS: dict[str, tuple[str, ...]] = {
    "check_status": ("key", "products", "flag", "absent", "axis_refs"),
    "seg_in_flight": ("kinds", "in_flight", "on_hit", "tiers", "on_miss", "pid_axes"),
    "inventory_missing": ("ids", "present"),
    "path_reference": ("product", "values"),
    "steps_absent": ("axes",),
    "maneuver_absent": ("axes", "present"),
    "kinematic_lag": ("sources", "axes"),
    "firmware_unverified": (),
    "vehicle_gate": (),
    "always": ("outcome",),
}


# ---------------------------------------------------------------- 機型閘門

def _vehicle_facts(products: Mapping[str, Mapping[str, Any]], profile: Any, failed: Mapping[str, str]) -> tuple[str, str, int | None]:
    """``(kind, lift_layout, frame_class)``:先看 ``profile``(duck typing,``core.vehicle.VehicleProfile``),再看產物裡的 ``vehicle`` dict(rate / segments / yaw / balance,
    再來是盤點的第一個檔)。"""
    if profile is not None:
        fc = getattr(profile, "frame_class", None)
        return (str(getattr(profile, "kind", "") or ""), str(getattr(profile, "lift_layout", "") or ""),
                fc if isinstance(fc, int) and not isinstance(fc, bool) else None)
    vd: Mapping[str, Any] = {}
    for k in ("rate", "segments", "yaw", "balance"):
        d = products.get(k) if k not in failed else None
        if isinstance(d, Mapping) and isinstance(d.get("vehicle"), Mapping):
            vd = d["vehicle"]
            break
    else:
        inv = products.get("inventory") if "inventory" not in failed else None
        files = inv.get("files") if isinstance(inv, Mapping) else None
        if isinstance(files, list) and files and isinstance(files[0], Mapping) and isinstance(files[0].get("vehicle"), Mapping):
            vd = files[0]["vehicle"]
    fc = vd.get("frame_class")
    return str(vd.get("kind") or ""), str(vd.get("lift_layout") or ""), fc if isinstance(fc, int) and not isinstance(fc, bool) else None


def _pid_msgs(products: Mapping[str, Mapping[str, Any]], profile: Any) -> dict[str, str]:
    """姿態軸 → PID 訊息名稱,與摘要卡(``core.pid_summary`` 的機型取法)同一個順序:``profile.pid_msgs``,再看 rate / segments / yaw / balance 的 ``vehicle.pid_msgs``。"""
    if profile is not None:
        got = getattr(profile, "pid_msgs", None) or {}
    else:
        got = {}
        for k in ("rate", "segments", "yaw", "balance"):
            d = products.get(k)
            if isinstance(d, Mapping) and isinstance(d.get("vehicle"), Mapping):
                got = d["vehicle"].get("pid_msgs") or {}
                break
    return {str(a): str(m) for a, m in dict(got).items() if m} if isinstance(got, Mapping) else {}


def _gate(kind: str, layout: str, fclass: int | None) -> VehicleGate:
    """機型閘門(知識庫檔頭的狀態列與 §0.2:工作假設是一般 4+1、非尾坐、非傾轉)。缺 PARM 時 ``lift_layout`` 是預設推出來的 ``fixed_lift``、``frame_class`` 是 None → 初步。"""
    if kind == "quadplane":
        if layout in ("tilt", "tailsitter") or (fclass is not None and fclass != 1):
            mode = "not_carried"
        elif fclass is None:
            mode = "prelim"
        else:
            mode = "full"
    elif kind == "copter":
        mode = "not_applicable"
    else:
        mode = "none"
    chip, sentence = _GATE_TEXT[mode]
    return VehicleGate(mode, chip, sentence, kind, layout, fclass)


def _applies(rule: Mapping[str, Any], gate: VehicleGate) -> bool:
    ap = rule.get("applies_to")
    if not ap:
        return True
    if ap.get("kinds") and gate.kind not in ap["kinds"]:
        return False
    if ap.get("lift_layout") and gate.lift_layout and gate.lift_layout not in ap["lift_layout"]:
        return False
    if ap.get("frame_class") and gate.frame_class is not None and gate.frame_class not in ap["frame_class"]:      # 框架未知(初步)不擋
        return False
    return True


# ---------------------------------------------------------------- 主流程

def _node_of(rule: Mapping[str, Any]) -> str:
    n = rule.get("node")
    if n:
        return str(n)
    layer = str(rule.get("layer"))
    return _DEFAULT_NODE.get(layer, layer if layer in _NODE_IDS else "flow")


def _ext_text(e: Mapping[str, Any]) -> str:
    return e["code"] if "code" in e else f"{e['video']} {e['t']}"


def _make_result(rule: Mapping[str, Any], hit: _Hit, ctx: _Ctx) -> RuleResult:
    text = rule["text"]
    levels = tuple(rule["level"])
    uf = tuple(rule.get("user_facts", []))
    notes: list[str] = []
    if hit.outcome == _FLAGGED and uf:
        notes.append(FLAG_NEEDS_USER)
    if "874611a" in levels and ctx.fw_verified is False:
        notes.append(FW_NOTE)
    th = rule.get("threshold")
    threshold = None
    if th is not None:
        threshold = (th["text"], th.get("ref", ""), THRESHOLD_LABEL)
        notes.append(THRESHOLD_LABEL)
    fired = hit.outcome in (_FLAGGED, _INFO)
    if hit.outcome != _CANNOT:
        judgment = text["judgment"]
    elif "cannot" in text:                        # 判不了:只說判不了時成立的話,絕不搬觸發時的字句
        judgment = text["cannot"]
    elif _only_cannot(rule["trigger"]):           # 只會判不了的規則:judgment 本來就是判不了時的字句
        judgment = text["judgment"]
    else:
        judgment = ""
    return RuleResult(
        rule_id=rule["id"], layer=rule["layer"], node=_node_of(rule), kind=rule["kind"], outcome=hit.outcome, reason=hit.reason,
        title=text["title"], judgment=judgment, check_first=text.get("check_first", ""), do_not=text.get("do_not", ""),
        levels=levels, amber=bool(set(levels) & _AMBER_LEVELS), log_fields=tuple(rule.get("log_fields", [])), user_facts=uf,
        kb_refs=tuple((r["file"], r["anchor"]["kind"], r["anchor"]["text"]) for r in rule.get("kb_refs", [])),
        external_refs=tuple(_ext_text(e) for e in rule.get("external_refs", [])), analyzer_refs=tuple(rule.get("analyzer_refs", [])),
        evidence=hit.evidence, numbers=hit.numbers, missing=hit.missing, axes=hit.axes, notes=tuple(notes), threshold=threshold,
        abort=str(rule.get("abort") or ""), greys=tuple(rule.get("grey_nodes", [])) if fired else ())


def _ancestors(nid: str) -> list[str]:
    ups = {n[0]: n[3] for n in NODES}
    out: list[str] = []
    stack = list(ups.get(nid, ()))
    while stack:
        u = stack.pop(0)
        if u not in out:
            out.append(u)
            stack += list(ups.get(u, ()))
    return out


def evaluate(registry: Mapping[str, Any], products: Mapping[str, Mapping[str, Any]], summary: SummaryModel | None = None, profile: Any = None, *,
             scope: tuple[float, float] | None = None, pending: Collection[str] = (), failed: Mapping[str, str] | None = None,
             notes: Mapping[str, str] | None = None, t_base: float = 0.0) -> AdviceModel:
    """規則表 + 分析產物 → ``AdviceModel``(純函式,決定性,從不修改輸入)。

    ``registry``:``load_registry()`` 的結果或合成的 dict(先 ``validate_registry``,不合法丟 ``ValueError``)。``products`` / ``profile`` / ``pending`` / ``failed`` /
    ``notes`` 與 ``build_summary`` 相同;``summary`` 是同一份輸入建出的摘要卡模型(None 時在這裡用 ``build_summary`` 建,``t_base`` 只影響卡片的時間字句)。
    ``scope``:指定範圍(絕對秒)只有一個來源——摘要卡(範圍是『指定區間』時的 ``scope_span``;卡片的計數列與這裡的區段謂詞因此看同一段)。
    給 ``scope`` 只是核對:和卡片的指定區間不同(或卡片不是指定區間)就丟 ``ValueError``,不讓一份判讀混用兩種範圍。

    規則依 ``after`` 的拓撲順序評估;``when`` 不成立的規則不出結果(記在 ``skipped``),但它依賴的規則還在跑或失敗時,改給同樣的判不了(不默默消失)。
    ``when`` 的條件是『某條規則的結果在清單裡』,或『摘要卡的結論(``SummaryModel.verdict``)在清單裡』。
    謂詞先跑;``trigger.requires``(產物、盤點列)不符時,把謂詞的結果改成判不了並列出缺的訊息——但謂詞找到的**旗標**照樣保留
    (例:缺 XKF4 時,空中的 VIBE.Clip 區段仍是中止條件的判讀起點;規則只是不能因此說『未見旗標』)。"""
    validate_registry(registry)
    if summary is None:
        summary = build_summary(products, (), profile, t_base, pending=pending, failed=failed, notes=notes)
    if scope is not None:
        card = _card_span(summary)
        if card is None or not all(math.isclose(float(a), b, rel_tol=0.0, abs_tol=1e-6) for a, b in zip(scope, card)):
            raise ValueError(f"scope {tuple(scope)!r} 必須等於摘要卡的指定區間 {card!r}(範圍只有一個來源,卡片的列與判讀不能混用兩種範圍)")
    ctx = _Ctx(products, summary, _gate(*_vehicle_facts(products, profile, dict(failed or {}))), pending, failed, notes, _pid_msgs(products, profile))
    rules: list[Mapping[str, Any]] = list(registry["rules"])
    order, _probs = _topo(rules)
    results: dict[str, RuleResult] = {}
    skipped: list[tuple[str, str]] = []
    for i in order:
        rule = rules[i]
        rid = rule["id"]
        pred = rule["trigger"]["pred"]
        if ctx.gate.mode == "none":
            skipped.append((rid, "vehicle_none"))
            continue
        if ctx.gate.mode in ("not_carried", "not_applicable") and pred != "vehicle_gate":
            skipped.append((rid, ctx.gate.mode))
            continue
        if not _applies(rule, ctx.gate):
            skipped.append((rid, "applies_to"))
            continue
        hit: _Hit | None = None
        when = rule.get("when")
        if when is not None:
            conds = when["any"]
            met = any(summary.verdict in c["verdict"] if "verdict" in c else (c["rule"] in results and results[c["rule"]].outcome in c["outcomes"])
                      for c in conds)
            if not met:
                blocked = [results[c["rule"]] for c in conds
                           if "rule" in c and c["rule"] in results and results[c["rule"]].reason in ("stage_failed", "pending")]
                if not blocked:
                    skipped.append((rid, "condition"))
                    continue
                hit = _cannot("stage_failed" if any(b.reason == "stage_failed" for b in blocked) else "pending")
        if hit is None:
            got = PREDICATES[pred](ctx, rid, rule["trigger"].get("args", {}))
            if got is None:                       # 謂詞這次沒有話說(例:韌體已查證,沒有要加註的)
                skipped.append((rid, "condition"))
                continue
            hit = got
            if hit.outcome != _FLAGGED:           # 缺伴隨訊息不能壓掉已經找到的旗標,只能擋掉『未見旗標』這類需要輸入齊全的結果
                req = rule["trigger"].get("requires", {})
                short = ctx.need(req["products"]) if req.get("products") else None
                if short is None and req.get("inventory"):
                    short = ctx.inv_need(req["inventory"])
                if short is not None:
                    hit = short
        results[rid] = _make_result(rule, hit, ctx)

    res = tuple(results.values())
    used = {k for r in res for k in r.numbers}
    nums = tuple(n for k, n in ctx.numbers.items() if k in used)
    # ---- 分層樹
    nal = set(registry.get("not_analyzed_layers", []))
    flagged_nodes = {r.node for r in res if r.outcome == _FLAGGED}
    layers = []
    for nid, label, group, _ups in NODES:
        layers.append(LayerNode(
            nid, label, group, tuple(r.rule_id for r in res if r.node == nid),
            tuple(u for u in _ancestors(nid) if u in flagged_nodes),
            tuple((g, r.rule_id) for r in res for g in r.greys if g.split(".")[0] == nid), nid in nal))
    # ---- 中止條件格
    aborts = []
    for cond in ABORT_CONDITIONS:
        rs = [r for r in res if r.abort == cond]
        aborts.append(AbortCell(cond, tuple(r.rule_id for r in rs if r.outcome == _FLAGGED and not r.user_facts),
                                tuple(r.rule_id for r in rs if r.outcome == _FLAGGED and r.user_facts),
                                tuple(r.rule_id for r in rs if r.outcome in (_REFERENCE, _INFO)),
                                tuple(r.rule_id for r in rs if r.outcome == _CANNOT), tuple(r.rule_id for r in rs if r.outcome == _NO_FLAG)))
    # ---- 頁頂結論
    applicable = ctx.gate.mode in ("full", "prelim")
    ab = [r for r in res if r.kind == "abort"]
    if not applicable:
        headline = ctx.gate.sentence
    elif any(r.outcome == _FLAGGED for r in ab):
        headline = _HEAD_STOP
    elif any(r.reason == "pending" for r in ab):
        headline = _HEAD_PENDING
    elif any(r.reason == "stage_failed" for r in ab):
        headline = _HEAD_FAILED
    else:
        # 判不了 = 這個條件有判不了的規則,或沒有任何規則被評估(中止格那一列全空);只有參考值 / 提示的條件不算判不了
        n_cannot = sum(1 for c in aborts if c.cannot or not (c.hard or c.needs_user or c.soft or c.clear))
        headline = _HEAD_NONE_CANNOT.format(n=_COUNT_ZH[n_cannot]) if n_cannot else _HEAD_NONE
    return AdviceModel(
        gate=ctx.gate, results=res, skipped=tuple(skipped), numbers=nums, layers=tuple(layers), aborts=tuple(aborts), headline=headline,
        firmware_verified=ctx.fw_verified, applicable=applicable, cannot_judge_count=sum(1 for r in res if r.outcome == _CANNOT),
        scope_span=ctx.span, pending=ctx.pending, tensions=(), schema=SCHEMA_VERSION, registry_digest=registry_digest(registry))


# ================================================================ Markdown(報告頁的『判讀』一節)

#: 結果 → 形狀符號(判讀頁與報告的『判讀』一節共用;全是 Big5 字元,中文字型裡都有,不會印成方塊)。判讀起點不分中止類一律 ▲(== 分頁標籤的『注意』);
#: 不用 ●(分頁標籤的『已分析』)、—(不適用)、✗(失敗);提示的 ※ 同追蹤頁與比較頁的『※運動學』
OUTCOME_SYMBOL = {_FLAGGED: "▲", _NO_FLAG: "○", _REFERENCE: "◇", _INFO: "※", _CANNOT: "？"}
#: ``RuleResult.axes`` 的狀態 → 顯示字
AXIS_STATE_TEXT = {"steps": "有階躍", "no_steps": "沒有階躍", "present": "有操作段", "absent": "沒有操作段", "quadrature": "外環運動學（Yaw 頁）",
                   "lag": "外環運動學（追蹤頁）"}


def _outcome_text(r: RuleResult) -> str:
    if r.outcome == _CANNOT:
        return f"{OUTCOME_TEXT[_CANNOT]}（{REASON_TEXT[r.reason]}）"
    return OUTCOME_TEXT[r.outcome]


def _result_md(r: RuleResult, N: Mapping[str, TracedNumber]) -> list[str]:
    sym = OUTCOME_SYMBOL[r.outcome]
    lv = "".join(f"【{x}】" if x == "推論" else f"〔{x}〕" for x in r.levels)
    out = [f"- {sym} **{r.title}**：{_outcome_text(r)} {lv}".rstrip()]
    if r.outcome != _NO_FLAG and r.judgment:          # 判不了且規則表沒有判不了時的字句:不印(只印原因、缺的訊息與先查)
        out.append(f"  - 判讀：{r.judgment}")
    for t in r.notes:
        out.append(f"  - 註：{t}")
    if r.check_first:
        out.append(f"  - 先查：{r.check_first}")
    if r.do_not:
        out.append(f"  - 現在不要：{r.do_not}")
    if r.user_facts:
        out.append(f"  - 需你確認：{'、'.join(r.user_facts)}")
    if r.missing:
        out.append(f"  - 缺：{'、'.join(r.missing)}")
    if r.axes:
        out.append(f"  - 逐軸：{'、'.join(f'{AXIS_NAME.get(a, a)} {AXIS_STATE_TEXT.get(s, s)}' for a, s in r.axes)}")
    if r.log_fields:
        out.append(f"  - Log 欄位：{'、'.join(f'`{f}`' for f in r.log_fields)}")
    if r.threshold is not None:
        out.append(f"  - 〔官方原文〕{r.threshold[0]}" + (f"（{r.threshold[1]}）" if r.threshold[1] else "") + f"：{r.threshold[2]}")
    for k in r.numbers:
        n = N[k]
        out.append(f"  - 證據：{k.split('|', 1)[1]} = {n.text}（{n.evidence.product} `{n.evidence.json_path}`）")
    refs = [f"{f}〈{t}〉" for f, _k, t in r.kb_refs] + list(r.external_refs) + [f"分析器 {a}" for a in r.analyzer_refs]
    if refs:
        out.append(f"  - 出處：{'；'.join(refs)}")
    return out


def to_markdown(model: AdviceModel, *, registry_sha256: str = "", kb_sha256: Mapping[str, str] | None = None) -> str:
    """``AdviceModel`` → 報告頁『判讀』一節的 Markdown(長文字只放這裡,判讀頁本身只有圖形化元素):頁頂(機型、韌體、免責、結論)、中止條件格、
    依分層樹排序的判讀全文與出處、判不了的清單、版本。決定性;文字裡的數字只來自 ``model.numbers``、出處代號、Log 欄位、〔官方原文〕門檻、計數與雜湊。

    版本一節固定有規則表內容雜湊;``registry_sha256``(規則表檔案位元組,``registry_file_sha256``)與 ``kb_sha256``(產生報告時算的知識檔雜湊,``kb_digests``)
    由呼叫端傳入——這裡不讀檔(維持純函式)。規則表檔案雜湊是判讀當時讀到的檔,知識檔雜湊是產生這份報告時的檔(知識庫並行編輯時用來核對轉述漂移;
    判讀本身不解析知識檔)。"""
    N = {n.key: n for n in model.numbers}
    g = model.gate
    lines = ["## 判讀", ""]
    if g.mode == "none":
        lines += ["這個機型不提供知識庫判讀。", ""]
        return "\n".join(lines)
    lines.append(f"- 機型：{g.chip}" + (f"；{g.sentence}" if g.sentence else ""))
    if model.firmware_verified is False and model.applicable:             # 不適用的機型沒有引用原始碼的判讀,不加註
        lines.append(f"- 韌體：{FW_NOTE}")
    for r in model.results:
        if r.node == "top" and r.outcome == _INFO and r.kind == "process":       # 頁頂的固定字句(免責、中止規則)
            lines.append(f"- {r.title}：{r.judgment}")
    lines.append(f"- 結論：{model.headline}")
    lines.append("")
    by_node: dict[str, list[RuleResult]] = {}
    for r in model.results:
        by_node.setdefault(r.node, []).append(r)
    if model.applicable:
        lines += [f"### 中止條件（{NOT_FLIGHT_ORDER}）", "", f"| 條件 | 硬觸發 | 軟證據 | 需你判斷 | 判不了 | {OUTCOME_TEXT[_NO_FLAG]} |", "|---|---|---|---|---|---|"]
        for c in model.aborts:
            cells = (c.hard, c.soft, c.needs_user, c.cannot, c.clear)
            lines.append(f"| {c.condition} | " + " | ".join("、".join(x) or "—" for x in cells) + " |")
        lines.append("")
    sections = [("top", "頁頂"), ("abort", "中止條件")] + [(n[0], n[1]) for n in NODES] + [("flow", "流程"), ("data", "資料品質")]
    if any(r.outcome != _CANNOT for r in model.results):
        lines += ["### 判讀全文", ""]
    for nid, label in sections:
        rs = [r for r in by_node.get(nid, []) if r.outcome != _CANNOT]
        if not rs:
            continue
        lines.append(f"#### {label}")
        for r in rs:
            lines += _result_md(r, N)
        lines.append("")
    cj = [r for r in model.results if r.outcome == _CANNOT]
    lines += [f"### 判不了（{model.cannot_judge_count} 條）", ""]
    for r in cj:
        lines += _result_md(r, N)
    if not cj:
        lines.append("（沒有）")
    lines += ["", "### 版本", "", f"- 規則表內容雜湊：`{model.registry_digest}`"]
    if registry_sha256:
        lines.append(f"- 規則表檔案 sha256：`{registry_sha256}`")
    if kb_sha256:
        lines.append("- 知識檔 sha256（產生這份報告時計算）：")
        lines += [f"  - `{f}`：`{h}`" for f, h in sorted(kb_sha256.items())]
    lines.append("")
    return "\n".join(lines)
