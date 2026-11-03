"""PID 調參的中性結果型別:``EvidenceRef`` / ``Check`` / ``AxisRow`` / ``SummaryModel`` / ``ProposalGate``(**只用標準庫**,不匯入專案內任何模組)。

這些是兩個分析引擎(引擎 A ``core.tuning``、引擎 B ``pid_advisor``)、摘要卡、GUI 分頁與 CLI 之間共用的「資料長相」:每一列檢查清單都是**一個量測數字**加一個狀態,
N/A 的列要寫缺哪個訊息;分析器的 dict 產物(黃金檔與 CLI 的 JSON)照舊不動,這裡的型別是**從 dict 建出來的檢視**,不是平行的第二套階層。
全部是不可變的 dataclass,建構時就驗證(狀態字串、標題長度、步驟數),建構錯誤是 ``ValueError``——建摘要的程式有 bug 時要大聲失敗,不能默默畫出壞卡片。

``proposal_gate`` 是政策閘門(誰能看到調參**數值**、誰能匯出 ``.param``):多旋翼照舊(今天的行為);QuadPlane 的建議是未查證的草案,數值預設隱藏、
要勾選「我了解這是未查證草案」才顯示,而且韌體未查證就永遠不匯出 ``.param``;直升機 / 固定翼 / 未知機型不提供建議。閘門套在 API 邊緣(GUI 與 CLI 的 ``tune --param``)。
它只看 ``profile.kind``(字串,與 ``core.vehicle.KIND_*`` 相同——測試斷言兩邊一致),所以這個檔不必匯入 ``core.vehicle``。

Stage 10(摘要卡)新增:``TracedNumber``(卡片上一個數字與它的 JSON 出處,``core.pid_summary.traced_value`` 能從產物重算出它)、``CardPlot``(主圖的視窗與軸)、
``CardBlock``(迷你事件條的一段),以及 ``Check`` / ``AxisRow`` / ``SummaryModel`` 尾端**有預設值**的欄位(舊的位置參數建構照常可用)。
"""

from __future__ import annotations

import math
import numbers
from dataclasses import dataclass
from typing import Any

__all__ = [
    "STATUS_OK", "STATUS_WARN", "STATUS_BAD", "STATUS_NA", "STATUS_FAIL", "STATUSES", "AXES", "HEADLINE_MAX_CHARS", "NEXT_STEPS_MAX",
    "EvidenceRef", "Check", "AxisRow", "SummaryModel", "ProposalGate", "proposal_gate",
    "TracedNumber", "CardPlot", "CardBlock", "TRACE_OPS",
]

STATUS_OK, STATUS_WARN, STATUS_BAD, STATUS_NA, STATUS_FAIL = "ok", "warn", "bad", "na", "fail"
#: ok 良好 / warn 注意 / bad 明顯問題 / na 此機型或此資料不適用(要寫缺什麼)/ fail 分析本身失敗(例外、資料損毀)
STATUSES = (STATUS_OK, STATUS_WARN, STATUS_BAD, STATUS_NA, STATUS_FAIL)
AXES = ("roll", "pitch", "yaw")
HEADLINE_MAX_CHARS = 30         # 摘要卡標題的字數上限(每個字元算 1,CJK 也是)
NEXT_STEPS_MAX = 3              # 摘要卡「下一步」的項數上限(量測動作,不是參數值)
#: ``TracedNumber.op``:value = 路徑恰好解出一個數字;count_true = 解出的值中為真的個數;count = 解出的元素個數
TRACE_OPS = ("value", "count_true", "count")
_CARD_LANES = ("armed", "mode", "hover")     # 迷你事件條的車道(上 → 下)


def _finite_or_none(name: str, x: Any) -> None:
    if x is not None and not (isinstance(x, numbers.Real) and not isinstance(x, bool) and math.isfinite(x)):
        raise ValueError(f"{name} 必須是有限的數字或 None，收到 {x!r}")


def _as_str_tuple(name: str, x: Any) -> tuple[str, ...]:
    if isinstance(x, str):           # ('RATE') 這種單一字串不能被 tuple() 拆成字元
        x = (x,)
    out = tuple(x)
    if not all(isinstance(i, str) for i in out):
        raise ValueError(f"{name} 必須是字串的序列，收到 {x!r}")
    return out


def _finite(name: str, x: Any) -> float:
    """必填的有限實數(不可是 bool)→ ``float``。"""
    if x is None:
        raise ValueError(f"{name} 必須是有限的數字，收到 None")
    _finite_or_none(name, x)
    return float(x)


def _span_or_none(name: str, x: Any) -> tuple[float, float] | None:
    """``(t0, t1)``(有限、t1 ≥ t0)或 None;list 等序列轉成 float 的 tuple。"""
    if x is None:
        return None
    try:
        a, b = x
        out = (float(a), float(b))
    except (TypeError, ValueError):
        raise ValueError(f"{name} 必須是 (t0, t1) 或 None，收到 {x!r}") from None
    if isinstance(a, bool) or isinstance(b, bool) or not (math.isfinite(out[0]) and math.isfinite(out[1])) or out[1] < out[0]:
        raise ValueError(f"{name} 不合法：{x!r}")
    return out


@dataclass(frozen=True)
class EvidenceRef:
    """一個數字的出處:哪個分析產物(``rate`` / ``segments`` / ``balance`` / ``yaw`` / ``params`` / ``inventory`` / ``tuning``)、JSON 路徑、對應的時間範圍(絕對 log 秒)。
    GUI 用它做「跳到證據視窗」的連結,卡片用它註明來源。"""
    product: str
    json_path: str = ""
    t0: float | None = None
    t1: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.product, str) or not self.product:
            raise ValueError("EvidenceRef.product 不可為空")
        _finite_or_none("EvidenceRef.t0", self.t0)
        _finite_or_none("EvidenceRef.t1", self.t1)
        if (self.t0 is None) != (self.t1 is None):
            raise ValueError("EvidenceRef 的 t0 與 t1 要同時給或同時不給")
        if self.t0 is not None and self.t1 < self.t0:       # type: ignore[operator]
            raise ValueError(f"EvidenceRef 的時間範圍反了：t0={self.t0} > t1={self.t1}")


@dataclass(frozen=True)
class Check:
    """檢查清單的一列 = 一個量測。``value`` 是數字或已格式化的字串(含單位);``missing`` 是 N/A 時缺的訊息名稱(例 ``('RATE',)``)。

    Stage 10 的尾端欄位:``note`` 是值下面的一行小字;``judged`` 為假 = 分析器對這個量測**沒有判定門檻**(卡片畫中性的 ●,結論不看它;
    ``STATUSES`` 不能加新值,所以狀態仍是 ok);``numbers`` 是 ``SummaryModel.numbers`` 的鍵——``value`` / ``note`` 裡的數字只能來自這些
    ``TracedNumber`` 的文字(以及 ``missing`` 名稱裡的數字)。"""
    key: str
    status: str
    label: str
    value: float | int | str | None = None
    evidence: EvidenceRef | None = None
    missing: tuple[str, ...] = ()
    note: str = ""
    judged: bool = True
    numbers: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"Check.status 必須是 {STATUSES} 之一，收到 {self.status!r}")
        if not isinstance(self.key, str) or not self.key:
            raise ValueError("Check.key 不可為空")
        if self.value is not None and not isinstance(self.value, str):
            _finite_or_none("Check.value", self.value)
        if self.evidence is not None and not isinstance(self.evidence, EvidenceRef):
            raise ValueError("Check.evidence 必須是 EvidenceRef 或 None")
        object.__setattr__(self, "missing", _as_str_tuple("Check.missing", self.missing))
        if not isinstance(self.note, str):
            raise ValueError(f"Check.note 必須是字串，收到 {self.note!r}")
        if not isinstance(self.judged, bool):
            raise ValueError(f"Check.judged 必須是 bool，收到 {self.judged!r}")
        object.__setattr__(self, "numbers", _as_str_tuple("Check.numbers", self.numbers))


@dataclass(frozen=True)
class AxisRow:
    """一個軸的追蹤指標:RMSE(deg/s)、延遲(ms;``lag_reliable`` 為假就不可當結論)、``kinematic``(延遲接近 1/4 週期 = 運動學假象,不是內環延遲)、
    LIMIT 佔比(%)、I 項均值(持續補償)、``bias``(穩態偏差)。沒有的指標是 None。
    Stage 10 的尾端欄位:``lag_note`` = 延遲不可當數字時的原因(固定字句,不含數字);``evidence`` = 這一列的出處(rate 產物的視窗與軸)。"""
    axis: str
    rmse_dps: float | None = None
    lag_ms: float | None = None
    lag_reliable: bool = False
    kinematic: bool = False
    limit_pct: float | None = None
    i_mean: float | None = None
    bias: float | None = None
    lag_note: str = ""
    evidence: EvidenceRef | None = None

    def __post_init__(self) -> None:
        if self.axis not in AXES:
            raise ValueError(f"AxisRow.axis 必須是 {AXES} 之一，收到 {self.axis!r}")
        for n in ("rmse_dps", "lag_ms", "limit_pct", "i_mean", "bias"):
            _finite_or_none(f"AxisRow.{n}", getattr(self, n))
        if not isinstance(self.lag_note, str):
            raise ValueError(f"AxisRow.lag_note 必須是字串，收到 {self.lag_note!r}")
        if self.evidence is not None and not isinstance(self.evidence, EvidenceRef):
            raise ValueError("AxisRow.evidence 必須是 EvidenceRef 或 None")


@dataclass(frozen=True)
class TracedNumber:
    """卡片上的一個數字與它的出處。``key`` 是位置 id(卡片繪製時的 gid = ``'num:' + key``);``text`` 是畫出的數字字串(不含單位);``value`` 是格式化前的數字。
    ``op``:``value`` = ``evidence.json_path`` 恰好解出一個數字,``value == 該數字 × scale``;``count_true`` = 解出的值中為真的個數;``count`` = 解出的元素個數
    (``core.pid_summary.traced_value`` 依這個規則從產物重算,測試逐一比對)。"""
    key: str
    text: str
    value: float
    evidence: EvidenceRef
    op: str = "value"
    scale: float = 1.0

    def __post_init__(self) -> None:
        for n in ("key", "text"):
            v = getattr(self, n)
            if not isinstance(v, str) or not v:
                raise ValueError(f"TracedNumber.{n} 必須是非空字串，收到 {v!r}")
        if self.op not in TRACE_OPS:
            raise ValueError(f"TracedNumber.op 必須是 {TRACE_OPS} 之一，收到 {self.op!r}")
        if not isinstance(self.evidence, EvidenceRef):
            raise ValueError("TracedNumber.evidence 必須是 EvidenceRef")
        object.__setattr__(self, "value", _finite("TracedNumber.value", self.value))
        object.__setattr__(self, "scale", _finite("TracedNumber.scale", self.scale))


@dataclass(frozen=True)
class CardPlot:
    """摘要卡的主圖:``product`` 產物(``rate``)的一個視窗(``label`` = ``SeriesSink`` 鍵 ``('rate', label, axis)`` 的第二項)、一個軸,
    畫 ``(t0, t1)`` 這一段(絕對 log 秒,約 20 s);``window`` 是整個分析視窗(絕對秒)。``note`` 非空 = 沒有可畫的序列,卡片畫斜線並寫這句(固定字句,不含數字)。"""
    product: str
    label: str
    axis: str
    t0: float
    t1: float
    window: tuple[float, float]
    title: str
    note: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.product, str) or not self.product:
            raise ValueError("CardPlot.product 不可為空")
        if self.axis not in AXES:
            raise ValueError(f"CardPlot.axis 必須是 {AXES} 之一，收到 {self.axis!r}")
        for n in ("label", "title", "note"):
            if not isinstance(getattr(self, n), str):
                raise ValueError(f"CardPlot.{n} 必須是字串，收到 {getattr(self, n)!r}")
        t0, t1 = _finite("CardPlot.t0", self.t0), _finite("CardPlot.t1", self.t1)
        if t1 < t0:
            raise ValueError(f"CardPlot 的時間範圍反了：t0={t0} > t1={t1}")
        window = _span_or_none("CardPlot.window", self.window)
        if window is None:
            raise ValueError("CardPlot.window 必須是 (t0, t1)")
        object.__setattr__(self, "t0", t0)
        object.__setattr__(self, "t1", t1)
        object.__setattr__(self, "window", window)


@dataclass(frozen=True)
class CardBlock:
    """迷你事件條的一段(絕對 log 秒)。``lane``:``armed`` | ``mode`` | ``hover``;``label``:模式名(機型 profile 的表),其他車道為空字串。"""
    lane: str
    t0: float
    t1: float
    label: str = ""

    def __post_init__(self) -> None:
        if self.lane not in _CARD_LANES:
            raise ValueError(f"CardBlock.lane 必須是 {_CARD_LANES} 之一，收到 {self.lane!r}")
        if not isinstance(self.label, str):
            raise ValueError(f"CardBlock.label 必須是字串，收到 {self.label!r}")
        t0, t1 = _finite("CardBlock.t0", self.t0), _finite("CardBlock.t1", self.t1)
        if t1 < t0:
            raise ValueError(f"CardBlock 的時間範圍反了：t0={t0} > t1={t1}")
        object.__setattr__(self, "t0", t0)
        object.__setattr__(self, "t1", t1)


@dataclass(frozen=True)
class SummaryModel:
    """摘要卡的資料(純資料,由 ``core.pid_summary.build_summary`` 從分析 dict 建出;卡片與 CLI 的 ``pid card`` 共用)。
    ``vehicle`` / ``firmware`` 是 header chip 的文字;``scope`` 是範圍(例 ``ARM 1 · 348.8–624.6 s``);``headline`` ≤ 30 字;``next_steps`` ≤ 3 項(量測動作,
    任何地方都沒有參數值);``key_window`` 是主圖的時間範圍(絕對 log 秒)或 None。

    Stage 10 的尾端欄位(都有預設值):``vehicle_kind``(``profile.kind``)、``t_base``(顯示零點,絕對秒)、``plot``(主圖)、``events``(迷你事件條)、
    ``span``(迷你事件條的 x 範圍)、``scope_span``(``scope`` 文字裡那段時間,絕對秒)、``lag_max_ms``(延遲軌的滿刻度 = ``rate.params.max_lag_s`` × 1000)、
    ``numbers``(卡片上每個數字的出處,鍵不重複)、``headline_numbers`` / ``step_numbers``(標題與每個下一步用到的數字鍵;``step_numbers`` 一步一組)、
    ``pending``(還在跑 / 還沒跑的分析)、``verdict_text``(結論 chip 的字)、``source``(log 檔名)。
    檢查清單、標題、下一步引用的數字鍵都必須在 ``numbers`` 裡——卡片上的每個數字都能追到分析器 JSON 的某個路徑。"""
    vehicle: str
    firmware: str
    scope: str
    axes: tuple[AxisRow, ...]
    checks: tuple[Check, ...]
    headline: str
    verdict: str
    next_steps: tuple[str, ...] = ()
    key_window: tuple[float, float] | None = None
    vehicle_kind: str = ""
    t_base: float = 0.0
    plot: CardPlot | None = None
    events: tuple[CardBlock, ...] = ()
    span: tuple[float, float] | None = None
    scope_span: tuple[float, float] | None = None
    lag_max_ms: float | None = None
    numbers: tuple[TracedNumber, ...] = ()
    headline_numbers: tuple[str, ...] = ()
    step_numbers: tuple[tuple[str, ...], ...] = ()
    pending: tuple[str, ...] = ()
    verdict_text: str = ""
    source: str = ""

    def __post_init__(self) -> None:
        if len(self.headline) > HEADLINE_MAX_CHARS:
            raise ValueError(f"SummaryModel.headline 不可超過 {HEADLINE_MAX_CHARS} 字（收到 {len(self.headline)} 字）：{self.headline!r}")
        if self.verdict not in STATUSES:
            raise ValueError(f"SummaryModel.verdict 必須是 {STATUSES} 之一，收到 {self.verdict!r}")
        steps = _as_str_tuple("SummaryModel.next_steps", self.next_steps)
        if len(steps) > NEXT_STEPS_MAX:
            raise ValueError(f"SummaryModel.next_steps 不可超過 {NEXT_STEPS_MAX} 項（收到 {len(steps)} 項）")
        axes, checks = tuple(self.axes), tuple(self.checks)
        if not all(isinstance(a, AxisRow) for a in axes) or not all(isinstance(c, Check) for c in checks):
            raise ValueError("SummaryModel.axes 必須是 AxisRow、checks 必須是 Check")
        kw = self.key_window
        if kw is not None:
            if len(kw) != 2:
                raise ValueError("SummaryModel.key_window 必須是 (t0, t1) 或 None")
            kw = (float(kw[0]), float(kw[1]))
            if not (math.isfinite(kw[0]) and math.isfinite(kw[1])) or kw[1] < kw[0]:
                raise ValueError(f"SummaryModel.key_window 不合法：{self.key_window!r}")
        object.__setattr__(self, "next_steps", steps)
        object.__setattr__(self, "axes", axes)
        object.__setattr__(self, "checks", checks)
        object.__setattr__(self, "key_window", kw)
        self._validate_stage10(steps, checks)

    def _validate_stage10(self, steps: tuple[str, ...], checks: tuple[Check, ...]) -> None:
        """Stage 10 尾端欄位的驗證與正規化(tuple 化、型別、數字鍵的參照完整性)。"""
        for n in ("vehicle_kind", "verdict_text", "source"):
            if not isinstance(getattr(self, n), str):
                raise ValueError(f"SummaryModel.{n} 必須是字串，收到 {getattr(self, n)!r}")
        object.__setattr__(self, "t_base", _finite("SummaryModel.t_base", self.t_base))
        if self.plot is not None and not isinstance(self.plot, CardPlot):
            raise ValueError("SummaryModel.plot 必須是 CardPlot 或 None")
        events = tuple(self.events)
        if not all(isinstance(e, CardBlock) for e in events):
            raise ValueError("SummaryModel.events 必須是 CardBlock 的序列")
        object.__setattr__(self, "events", events)
        object.__setattr__(self, "span", _span_or_none("SummaryModel.span", self.span))
        object.__setattr__(self, "scope_span", _span_or_none("SummaryModel.scope_span", self.scope_span))
        if self.lag_max_ms is not None:
            lm = _finite("SummaryModel.lag_max_ms", self.lag_max_ms)
            if lm <= 0:
                raise ValueError(f"SummaryModel.lag_max_ms 必須 > 0，收到 {self.lag_max_ms!r}")
            object.__setattr__(self, "lag_max_ms", lm)
        nums = tuple(self.numbers)          # (區域變數不叫 numbers:模組層級的 ``numbers`` 是標準庫的數字型別模組)
        if not all(isinstance(n, TracedNumber) for n in nums):
            raise ValueError("SummaryModel.numbers 必須是 TracedNumber 的序列")
        keys = [n.key for n in nums]
        if len(set(keys)) != len(keys):
            raise ValueError(f"SummaryModel.numbers 的鍵重複：{sorted(k for k in set(keys) if keys.count(k) > 1)}")
        object.__setattr__(self, "numbers", nums)
        head = _as_str_tuple("SummaryModel.headline_numbers", self.headline_numbers)
        object.__setattr__(self, "headline_numbers", head)
        if isinstance(self.step_numbers, str):
            raise ValueError(f"SummaryModel.step_numbers 必須是『每一步一組鍵』的序列，收到 {self.step_numbers!r}")
        step_nums = tuple(_as_str_tuple("SummaryModel.step_numbers[]", s) for s in self.step_numbers)
        if step_nums and len(step_nums) != len(steps):
            raise ValueError(f"SummaryModel.step_numbers 要嘛是空的,要嘛每個下一步一組（{len(steps)} 步，收到 {len(step_nums)} 組）")
        object.__setattr__(self, "step_numbers", step_nums)
        object.__setattr__(self, "pending", _as_str_tuple("SummaryModel.pending", self.pending))
        known = set(keys)
        used = [k for c in checks for k in c.numbers] + list(head) + [k for s in step_nums for k in s]
        unknown = [k for k in used if k not in known]
        if unknown:
            raise ValueError(f"SummaryModel 引用了 numbers 裡沒有的數字鍵：{sorted(set(unknown))}")


# ================================================================ 政策閘門

@dataclass(frozen=True)
class ProposalGate:
    """調參建議的呈現政策。``show_values``:能不能顯示建議**數值**;``allow_param_export``:能不能匯出 ``.param``(不變式:能匯出就一定能顯示);
    ``label`` 是橫幅 / chip 文字(空字串 = 不需要橫幅);``reason`` 說明為什麼;``draft`` = 建議是未查證的草案;``requires_ack`` = 要使用者勾選「我了解這是未查證草案」才會顯示數值。"""
    show_values: bool
    allow_param_export: bool
    label: str = ""
    reason: str = ""
    draft: bool = False
    requires_ack: bool = False

    def __post_init__(self) -> None:
        if self.allow_param_export and not self.show_values:
            raise ValueError("ProposalGate 不能匯出沒有顯示的數值（allow_param_export 需要 show_values）")


_UNSUPPORTED_LABEL = "不提供調參建議"


def proposal_gate(profile: Any, fw_verified: bool, acknowledged: bool = False) -> ProposalGate:
    """``profile``(``core.vehicle.VehicleProfile``,只用 ``kind`` / ``reason`` / ``label``)→ 政策閘門。

    - copter:數值與 ``.param`` 匯出都開(與今天的行為相同)。
    - quadplane:建議是未查證的草案。數值預設隱藏,``acknowledged`` 才顯示;``.param`` 只有 ``fw_verified and acknowledged`` 才匯出
      (Hero 的韌體永遠是「未查證」,所以永遠不匯出)。``acknowledged`` 每次 session 重設,由呼叫端保管。
    - heli / plane / unknown(以及任何其他字串):都不給。
    """
    kind = getattr(profile, "kind", None)
    if kind == "copter":
        return ProposalGate(True, True, "", "多旋翼：建議與 .param 匯出照舊")
    if kind == "quadplane":
        ack = bool(acknowledged)
        reason = ("QuadPlane 的建議是未經證據驗證的草案（啟發式）；勾選「我了解這是未查證草案」才會顯示數值。"
                  + ("" if (fw_verified and ack) else "韌體未查證或尚未確認時不匯出 .param。"))
        return ProposalGate(ack, bool(fw_verified) and ack, "草案（啟發式，未經證據驗證）", reason, draft=True, requires_ack=True)
    why = getattr(profile, "reason", "") or f"{getattr(profile, 'label', '') or '這個機型'}不提供調參建議"
    return ProposalGate(False, False, _UNSUPPORTED_LABEL, why)
