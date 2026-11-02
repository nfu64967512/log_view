"""PID 調參的中性結果型別:``EvidenceRef`` / ``Check`` / ``AxisRow`` / ``SummaryModel`` / ``ProposalGate``(**只用標準庫**,不匯入專案內任何模組)。

這些是兩個分析引擎(引擎 A ``core.tuning``、引擎 B ``pid_advisor``)、摘要卡、GUI 分頁與 CLI 之間共用的「資料長相」:每一列檢查清單都是**一個量測數字**加一個狀態,
N/A 的列要寫缺哪個訊息;分析器的 dict 產物(黃金檔與 CLI 的 JSON)照舊不動,這裡的型別是**從 dict 建出來的檢視**,不是平行的第二套階層。
全部是不可變的 dataclass,建構時就驗證(狀態字串、標題長度、步驟數),建構錯誤是 ``ValueError``——建摘要的程式有 bug 時要大聲失敗,不能默默畫出壞卡片。

``proposal_gate`` 是政策閘門(誰能看到調參**數值**、誰能匯出 ``.param``):多旋翼照舊(今天的行為);QuadPlane 的建議是未查證的草案,數值預設隱藏、
要勾選「我了解這是未查證草案」才顯示,而且韌體未查證就永遠不匯出 ``.param``;直升機 / 固定翼 / 未知機型不提供建議。閘門套在 API 邊緣(GUI 與 CLI 的 ``tune --param``)。
它只看 ``profile.kind``(字串,與 ``core.vehicle.KIND_*`` 相同——測試斷言兩邊一致),所以這個檔不必匯入 ``core.vehicle``。
"""

from __future__ import annotations

import math
import numbers
from dataclasses import dataclass
from typing import Any

__all__ = [
    "STATUS_OK", "STATUS_WARN", "STATUS_BAD", "STATUS_NA", "STATUS_FAIL", "STATUSES", "AXES", "HEADLINE_MAX_CHARS", "NEXT_STEPS_MAX",
    "EvidenceRef", "Check", "AxisRow", "SummaryModel", "ProposalGate", "proposal_gate",
]

STATUS_OK, STATUS_WARN, STATUS_BAD, STATUS_NA, STATUS_FAIL = "ok", "warn", "bad", "na", "fail"
#: ok 良好 / warn 注意 / bad 明顯問題 / na 此機型或此資料不適用(要寫缺什麼)/ fail 分析本身失敗(例外、資料損毀)
STATUSES = (STATUS_OK, STATUS_WARN, STATUS_BAD, STATUS_NA, STATUS_FAIL)
AXES = ("roll", "pitch", "yaw")
HEADLINE_MAX_CHARS = 30         # 摘要卡標題的字數上限(每個字元算 1,CJK 也是)
NEXT_STEPS_MAX = 3              # 摘要卡「下一步」的項數上限(量測動作,不是參數值)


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
    """檢查清單的一列 = 一個量測。``value`` 是數字或已格式化的字串(含單位);``missing`` 是 N/A 時缺的訊息名稱(例 ``('RATE',)``)。"""
    key: str
    status: str
    label: str
    value: float | int | str | None = None
    evidence: EvidenceRef | None = None
    missing: tuple[str, ...] = ()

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


@dataclass(frozen=True)
class AxisRow:
    """一個軸的追蹤指標:RMSE(deg/s)、延遲(ms;``lag_reliable`` 為假就不可當結論)、``kinematic``(延遲接近 1/4 週期 = 運動學假象,不是內環延遲)、
    LIMIT 佔比(%)、I 項均值(持續補償)、``bias``(穩態偏差)。沒有的指標是 None。"""
    axis: str
    rmse_dps: float | None = None
    lag_ms: float | None = None
    lag_reliable: bool = False
    kinematic: bool = False
    limit_pct: float | None = None
    i_mean: float | None = None
    bias: float | None = None

    def __post_init__(self) -> None:
        if self.axis not in AXES:
            raise ValueError(f"AxisRow.axis 必須是 {AXES} 之一，收到 {self.axis!r}")
        for n in ("rmse_dps", "lag_ms", "limit_pct", "i_mean", "bias"):
            _finite_or_none(f"AxisRow.{n}", getattr(self, n))


@dataclass(frozen=True)
class SummaryModel:
    """摘要卡的資料(純資料,由 ``core.pid_summary.build_summary`` 從分析 dict 建出;卡片與 CLI 的 ``pid card`` 共用)。
    ``vehicle`` / ``firmware`` 是 header chip 的文字;``scope`` 是範圍(例 ``ARM 1 · 348.8–624.6 s``);``headline`` ≤ 30 字;``next_steps`` ≤ 3 項(量測動作,
    任何地方都沒有參數值);``key_window`` 是主圖的時間範圍(絕對 log 秒)或 None。"""
    vehicle: str
    firmware: str
    scope: str
    axes: tuple[AxisRow, ...]
    checks: tuple[Check, ...]
    headline: str
    verdict: str
    next_steps: tuple[str, ...] = ()
    key_window: tuple[float, float] | None = None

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
