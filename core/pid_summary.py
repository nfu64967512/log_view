"""摘要卡的模型:``build_summary(products, checks, profile, t_base)`` 把引擎 B(``pid_advisor``)的分析產物 dict 整理成 ``core.pid_types.SummaryModel``。

**純函式、只用標準庫**(``math`` / ``numbers`` / ``re`` / ``collections.abc`` / ``typing``)加上相對匯入的 ``core.pid_types``;不匯入 numpy、``core.timeline``、``pid_advisor``、Qt——
GUI 的『摘要』頁與命令列的 ``pid card`` 用同一個函式、同一份輸入,所以兩邊畫出的是同一張卡片。

* **輸入**:``products`` = 產物名稱(``inventory`` / ``segments`` / ``rate`` / ``balance`` / ``yaw``)→ ``api.Product.data``(與 CLI 寫的 JSON 同一份內容);
  任何一個都可以缺。**從不修改**輸入(測試比對前後的深拷貝)。``pending`` / ``failed`` / ``notes`` 說明缺的那幾個是還在跑、失敗了、還是不適用。
* **數字的出處**:卡片上的每個數字都是一個 ``TracedNumber``(``SummaryModel.numbers``),帶著 JSON 路徑(``resolve_path`` 的小語法)與重算規則;
  ``traced_value(products, n)`` 從產物重算出 ``n.value``,測試逐一比對。檢查清單、標題、下一步只用這些數字的文字(``Check.numbers`` /
  ``headline_numbers`` / ``step_numbers``),其他字句一律不含數字;N/A 與失敗的列**不搬分析器的原文**(原文可能帶未追溯的數字,例如『請用 --t0/--t1 指定』),
  只寫缺哪些訊息或固定字句,原因留在證據頁。
* **沒有參數值**:模型沒有任何參數值欄位;``yaw.params_used``、``cascade.inputs``、敏感度格、參數檔產物都不讀。
* **判定規則**都抄自既有頁面或分析器欄位,不發明新的門檻:延遲的『※運動學』= ``lag.reliable and near_quarter_period``(追蹤頁)、
  yaw 擺動 = 單一頻率(``ringing.single_tone``)扣掉多旋翼桿脈衝的暫態(Yaw 頁的 ``pulse_transient``)、馬達輸出差 = 分析器的
  ``steady_hover_weighted.imbalance_us.spread_max_minus_min``(**沒有判定門檻**,畫中性的 ●)、空中 LIMIT 只算姿態三軸(高度 PIQA / PIDA 不算)、
  落地偵測缺失的空中尾段內的事件不計(``in_landing_tail``,與 ``evidence.ground_tail_span`` 同一組欄位)。事件計數列只數 ``in_flight == '是'``;
  分析器標『未知(…)』(沒有空中證據)→ N/A,不當成 0;沒有盤點產物 → 失敗或 N/A,不判 ok。範圍是『指定區間』時,空中 LIMIT、電池壓降、
  落地偵測缺失只算與那個範圍重疊的區段(事件切段是整份 log 的產物,卡片的範圍字句說的是指定區間)。
* 時間:產物都是絕對 log 秒;顯示字串經 ``clock_text`` / ``span_text`` 減 ``t_base``(與 ``ui.pid.session.PidSession.clock`` / ``span_text`` 逐字相同,測試固定)。
"""

from __future__ import annotations

import math
import numbers
import re
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from .pid_types import (AXES, HEADLINE_MAX_CHARS, NEXT_STEPS_MAX, STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_OK, STATUS_WARN, AxisRow, CardBlock,
                        CardPlot, Check, EvidenceRef, SummaryModel, TracedNumber)

__all__ = ["AXIS_NAME", "DIGIT_RE", "INVENTORY_IDS", "KIND_TEXT", "PENDING_TEXT", "PLOT_SPAN_S", "VERDICT_TEXT", "build_summary", "clock_text",
           "digit_runs", "in_landing_tail", "lag_note", "pulse_transient", "resolve_path", "span_text", "traced_value",
           "_overlaps"]      # _overlaps:core.pid_advice 的區段判定要和卡片同一條規則(名稱保留底線,行為不變)

AXIS_NAME = {"roll": "Roll", "pitch": "Pitch", "yaw": "Yaw"}
KIND_TEXT = {"inventory": "盤點", "segments": "事件", "rate": "追蹤", "balance": "馬達", "yaw": "Yaw"}
VERDICT_TEXT = {"ok": "未見旗標", "warn": "注意", "bad": "有問題", "na": "證據不足", "fail": "分析失敗"}
PENDING_TEXT = "分析中"
PLOT_SPAN_S = 20.0                       # 主圖畫的長度(秒;視窗較短就畫整個視窗)
DIGIT_RE = re.compile(r"\d+(?:\.\d+)?")
#: 盤點『可做與不可做的分析』列標籤 → 穩定 id(``pid_advisor.api.ANALYSIS_ID`` 中摘要卡用到的那幾列;QuadPlane 與多旋翼標籤不同、id 相同;測試確認是它的子集)
INVENTORY_IDS: dict[str, str] = {
    "VTOL rate 追蹤（C）": "rate", "rate 追蹤（C）": "rate",
    "VTOL PID 各項與 LIMIT 旗標（C）": "pid", "PID 各項與 LIMIT 旗標（C）": "pid",
    "VTOL 姿態（D）": "attitude", "姿態（D）": "attitude",
    "陀螺頻譜（B，需 batch sampler 或 raw IMU）": "spectrum",
    "馬達輸出與限制（A／E）": "motors",
    "電池與壓降（A）": "battery",
}

_EVIDENCE_KINDS = ("rate", "balance", "yaw")                          # == ui.pid.session.EVIDENCE_KINDS(這個檔不匯入 ui)
_LOG_KINDS = ("inventory", "segments", "rate", "balance", "yaw")      # == pid_advisor.api.LOG_STAGES(標題『分析失敗:…』的順序)
_CUSTOM_LABEL = "指定區間"                                            # 『重新分析』自訂範圍的 rate 視窗標籤
# ---- 固定字句(都不含數字:N/A 與失敗列、主圖佔位不搬分析器的原文)
_NA_TEXT = "不適用"
_FAIL_TEXT = "分析失敗"
_NO_YAW_WINDOW = "沒有可分析的視窗"
_NO_HOVER = "沒有懸停視窗"
_NO_IMBALANCE = "算不出不平衡"            # 有懸停視窗、分析器沒給不平衡(例:SERVOn_FUNCTION 沒對到全部馬達;原因留在馬達頁)
_CUSTOM_MOTOR = "指定區間:見馬達頁"       # 『重新分析』的自訂範圍:balance 只有『指定區間』視窗(分析器不判它是不是懸停,也可能停在地上),卡片不搬它的數字
_NO_INVENTORY = "盤點未完成"              # 沒有盤點產物(也沒有報告失敗):事件計數列不知道缺不缺訊息,不判 ok
_IN_FLIGHT_UNKNOWN = "無法判斷是否在空中"  # 事件切段把區段標成 in_flight『未知(…)』:不當成 0
_GEOM_UNVERIFIED = "幾何未查證"
_LANDING_NOTE = "落地段內的事件不計"
_PLOT_FAILED = "追蹤分析失敗"
_PLOT_NA = "追蹤分析不適用"
_PLOT_EMPTY = "沒有可分析的區段"
_PLOT_PENDING = "追蹤分析中"
_PLOT_ABSENT = "沒有追蹤分析"
_NO_VEHICLE = "機型未知"
_HEAD_OK = "分析器未旗標問題"            # 不寫『正常』:分析器沒有旗標 ≠ 證明健康
_HEAD_NA = "證據不足"
_REPEAT_STEP = "同條件再飛一次"


# ================================================================ 時間字串(== PidSession.clock / span_text)

def _format_clock(sec: float, decimals: int) -> str:
    """``core.timeline.format_clock`` 的拷貝(這個檔不匯入 numpy / core.timeline;``np.isfinite`` 換成 ``math.isfinite``,對 float 結果相同;
    小時分支的整數秒改名 ``si`` 只為了型別檢查,算法逐字相同)。"""
    if not math.isfinite(sec):
        return "—"
    sign = "-" if sec < 0 else ""
    sec = abs(float(sec))
    if sec >= 3600:
        h = int(sec // 3600)
        m = int(sec % 3600 // 60)
        si = int(sec % 60)
        return f"{sign}{h}:{m:02d}:{si:02d}"
    m = int(sec // 60)
    s = sec - m * 60
    if decimals <= 0:
        return f"{sign}{m}:{int(s):02d}"
    w = 3 + decimals
    txt = f"{s:0{w}.{decimals}f}"
    if txt.startswith("60"):          # 四捨五入進位
        m += 1
        txt = f"{0.0:0{w}.{decimals}f}"
    return f"{sign}{m}:{txt}"


def clock_text(t_abs: float, t_base: float, decimals: int = 0) -> str:
    """絕對 log 秒 → 顯示字串(相對 ``t_base``),與 ``PidSession.clock`` 相同:``decimals <= 0`` 時整秒是**四捨五入**(1:59.9999 不顯示成 1:59)、
    負號只在四捨五入後仍 < 0 時出現(−0.4 s → ``0:00``)、≥ 3600 s 是 ``h:mm:ss``。不是有限數字 → ``—``(``PidSession.clock`` 在 ``decimals <= 0`` 時
    對 NaN / inf 會丟例外,這裡不丟——卡片的計時器不可以因為一個壞數字中斷)。"""
    rel = float(t_abs) - float(t_base)
    if not math.isfinite(rel):
        return "—"
    return _format_clock(float(round(rel)) if decimals <= 0 else rel, decimals)


def span_text(t0: float, t1: float, t_base: float, decimals: int = 0) -> str:
    """``起–訖``(U+2013),== ``PidSession.span_text``。"""
    return f"{clock_text(t0, t_base, decimals)}–{clock_text(t1, t_base, decimals)}"


def digit_runs(text: str) -> list[str]:
    """字串裡的數字段(``DIGIT_RE``;``0.18`` 是一段,``4/4`` 是兩段):卡片『每個數字都能追溯』的測試用它比對。"""
    return DIGIT_RE.findall(text)


# ================================================================ JSON 路徑(JSONPath 的小子集)

_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_NAME_RE = re.compile(_NAME)
_INTS_RE = re.compile(r"\d+(?:,\d+)*")
_COND_RE = re.compile(rf"(!?)({_NAME}(?:\.{_NAME})*)(?:=(.*))?", re.S)


def _parse_sel(sel: str, path: str) -> tuple:
    if sel == "*":
        return ("all",)
    if sel == "":
        return ("none",)
    if _INTS_RE.fullmatch(sel):
        return ("idx", tuple(int(x) for x in sel.split(",")))
    conds = []
    for part in sel.split("&"):
        m = _COND_RE.fullmatch(part)
        if m is None:
            raise ValueError(f"JSON 路徑的篩選條件不合法:{part!r}(路徑 {path!r})")
        conds.append((m.group(1) == "!", tuple(m.group(2).split(".")), m.group(3)))
    return ("filter", tuple(conds))


def _parse_path(path: str) -> list[tuple]:
    if not isinstance(path, str) or not path.startswith("$"):
        raise ValueError(f"JSON 路徑必須以 $ 開頭,收到 {path!r}")
    steps: list[tuple] = []
    i, n = 1, len(path)
    while i < n:
        c = path[i]
        if c == ".":
            m = _NAME_RE.match(path, i + 1)
            if m is None:
                raise ValueError(f"JSON 路徑在第 {i} 個字元後缺名稱:{path!r}")
            steps.append(("key", m.group()))
            i = m.end()
        elif c == "[":
            if path.startswith('"', i + 1):
                j = path.find('"', i + 2)
                if j < 0 or not path.startswith("]", j + 1):
                    raise ValueError(f"JSON 路徑的引號鍵沒有收尾:{path!r}")
                steps.append(("key", path[i + 2:j]))
                i = j + 2
            else:
                j = path.find("]", i + 1)
                if j < 0:
                    raise ValueError(f"JSON 路徑的 [ 沒有收尾:{path!r}")
                steps.append(_parse_sel(path[i + 1:j], path))
                i = j + 1
        else:
            raise ValueError(f"JSON 路徑在第 {i} 個字元不合法({c!r}):{path!r}")
    return steps


def _dig(x: Any, names: tuple[str, ...]) -> tuple[bool, Any]:
    for nm in names:
        if not isinstance(x, Mapping) or nm not in x:
            return False, None
        x = x[nm]
    return True, x


def _cond_ok(e: Any, cond: tuple) -> bool:
    neg, names, lit = cond
    found, v = _dig(e, names)
    ok = found and (bool(v) if lit is None else str(v) == lit)
    return not ok if neg else ok


def resolve_path(obj: Any, path: str) -> list[Any]:
    """在 ``obj`` 上解 JSON 路徑,回傳**所有**符合的值(聯集,依出現順序)。語法::

        path  := "$" step*
        step  := "." NAME | "[" sel "]"                    NAME := [A-Za-z_][A-Za-z0-9_]*
        sel   := "*" | "" | INT ("," INT)* | '"' TEXT '"' | cond ("&" cond)*
        cond  := ["!"] DOTTED ["=" LIT]                     DOTTED := NAME ("." NAME)* ; LIT := 除了 & 與 ] 以外的任何字元

    ``.NAME`` / ``["鍵"]``:dict 有這個鍵 → 它的值,否則丟掉(非 dict 也丟掉);``[*]``:list 的元素 / dict 的值;``[]``:什麼都沒有(空聯集,零個的計數用它);
    ``[i,j]``:list 的這幾個元素(超出範圍 → ``ValueError``);``[條件…]``:篩選 list 元素——``!a.b`` = 缺或為假、``a.b`` = 為真、``a.b=LIT`` = ``str(值) == LIT``、
    多個條件以 ``&`` 串起來是『且』。路徑寫錯 → ``ValueError``。"""
    steps = _parse_path(path)
    nodes: list[Any] = [obj]
    for st in steps:
        kind = st[0]
        out: list[Any] = []
        for x in nodes:
            if kind == "key":
                if isinstance(x, Mapping) and st[1] in x:
                    out.append(x[st[1]])
            elif kind == "all":
                if isinstance(x, (list, tuple)):
                    out.extend(x)
                elif isinstance(x, Mapping):
                    out.extend(x.values())
            elif kind == "idx":
                if isinstance(x, (list, tuple)):
                    for k in st[1]:
                        if k >= len(x):
                            raise ValueError(f"JSON 路徑的索引 {k} 超出範圍(長度 {len(x)}):{path!r}")
                        out.append(x[k])
            elif kind == "filter":
                if isinstance(x, (list, tuple)):
                    out.extend(e for e in x if all(_cond_ok(e, c) for c in st[1]))
            # kind == "none":空聯集
        nodes = out
    return nodes


def _real(x: Any) -> float | None:
    """有限的實數(不是 bool;numpy 的純量也算)→ ``float``;其他 → None。"""
    if isinstance(x, bool) or not isinstance(x, numbers.Real):
        return None
    v = float(x)
    return v if math.isfinite(v) else None


def traced_value(products: Mapping[str, Mapping[str, Any]], n: TracedNumber) -> float:
    """從產物重算 ``n.value``:``products[n.evidence.product]`` 上解 ``n.evidence.json_path``,依 ``n.op``——``value``:恰好一個數字 × ``scale``;
    ``count_true``:為真的個數;``count``:元素個數。缺產物 → ``KeyError``;``value`` 解出的不是恰好一個數字 → ``ValueError``。"""
    vals = resolve_path(products[n.evidence.product], n.evidence.json_path)
    if n.op == "value":
        v = _real(vals[0]) if len(vals) == 1 else None
        if v is None:
            raise ValueError(f"{n.key}:路徑 {n.evidence.json_path!r} 沒有恰好解出一個數字(解出 {len(vals)} 個)")
        return v * n.scale
    if n.op == "count_true":
        return float(sum(1 for v in vals if v))
    return float(len(vals))


# ================================================================ 與頁面相同的規則(測試逐一比對頁面上的函式)

def lag_note(lag: Mapping[str, Any]) -> tuple[str, str]:
    """延遲的 ``(數字文字, 原因)``:分支與追蹤頁的 ``tracking.lag_text`` 相同,但原因**不含任何數字**(卡片上的數字都要能追溯)——
    沒有估(``lag_s`` 為 None)→ ``('—', '期望太小，不估')``;``reliable`` → ``(f'{lag_s*1000:.0f}', '')``;在搜尋邊界 → ``('—', '不可採信:在搜尋邊界')``;
    其他(相關太低)→ ``('—', '不可採信:相關太低')``(追蹤頁的字句帶相關係數,卡片不帶)。"""
    s = lag.get("lag_s")
    if s is None:
        return "—", "期望太小，不估"
    if lag.get("reliable"):
        return f"{s * 1000:.0f}", ""
    if lag.get("at_search_edge"):
        return "—", "不可採信:在搜尋邊界"
    return "—", "不可採信:相關太低"


def _window_pulses(sp: Any, t0: float, t1: float) -> tuple[Mapping[str, Any], ...]:
    """== ``yaw.window_pulses``:頂層 ``stick_pulses.events`` 中 ``t_on_s`` 落在 ``[t0, t1]`` 的脈衝(只篩選,不重算)。"""
    if not sp or not isinstance(sp, Mapping):
        return ()
    out = []
    for e in sp.get("events", ()) or ():
        t = _real(e.get("t_on_s")) if isinstance(e, Mapping) else None
        if t is not None and t0 <= t <= t1:
            out.append(e)
    return tuple(out)


def pulse_transient(w: Mapping[str, Any], yaw: Mapping[str, Any]) -> bool:
    """== ``yaw.pulse_transient(w, yaw.window_pulses(sp, t0, t1), data['preliminary'])``:多旋翼(``preliminary``)視窗內有桿脈衝、又偵測到單一頻率 →
    這個『擺動』可能只是脈衝激出的暫態,不算擺動旗標。"""
    if not yaw.get("preliminary") or w.get("skipped"):
        return False
    t0, t1 = _real(w.get("t0")), _real(w.get("t1"))
    if t0 is None or t1 is None:
        return False
    pulses = _window_pulses(yaw.get("stick_pulses"), t0, t1)
    return bool(pulses and (w.get("ringing") or {}).get("single_tone"))


def _tail_of(f: Mapping[str, Any]) -> tuple[float, float] | None:
    """一個 ``flying`` 區段的落地尾段 ``(油門歸零的時刻, 空中區間終點)``;沒有 ``detail.ground_tail_s`` → None。"""
    d = f.get("detail") or {}
    if f.get("kind") != "flying" or "ground_tail_s" not in d:
        return None
    tz, end = _real(d.get("throttle_zero_from_s")), _real(f.get("end_s"))
    if tz is None or end is None:
        return None
    return tz, end


def in_landing_tail(s: Mapping[str, Any], seg: Mapping[str, Any]) -> bool:
    """區段 ``s`` 是否與某個 ``flying`` 區段的落地尾段 ``[detail.throttle_zero_from_s, end_s]`` 重疊(閉區間;那個 flying 區段要有 ``detail.ground_tail_s``)。
    欄位與 ``evidence.ground_tail_span``(以及分析器 ``rate.tail_note``)相同:log 124 飛行 2 的最後 6.2 s 是落地 / 翻覆,裡面的 LIMIT 與壓降不是飛行中的狀況。"""
    s0, s1 = _real(s.get("start_s")), _real(s.get("end_s"))
    if s0 is None or s1 is None:
        return False
    for f in seg.get("segments", ()) or ():
        tail = _tail_of(f) if isinstance(f, Mapping) else None
        if tail is not None and s0 <= tail[1] and s1 >= tail[0]:
            return True
    return False


def _overlaps(s: Mapping[str, Any], span: tuple[float, float]) -> bool:
    """區段 ``s`` 的 ``[start_s, end_s]`` 與 ``span`` 重疊(閉區間,同 ``in_landing_tail``);缺時間 → 不重疊。"""
    s0, s1 = _real(s.get("start_s")), _real(s.get("end_s"))
    return s0 is not None and s1 is not None and s0 <= span[1] and s1 >= span[0]


# ================================================================ build_summary

def _basename(p: Any) -> str:
    return re.split(r"[\\/]", str(p))[-1] if p else ""


def _list(x: Any) -> list[Any]:
    """產物裡的 list 欄位;不是 list(缺、None、壞掉的)→ 空 list。"""
    return x if isinstance(x, list) else []


def _clip(text: str, n: int = HEADLINE_MAX_CHARS) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def _idx_path(prefix: str, idx: Sequence[int], suffix: str = "") -> str:
    """``$.segments`` + ``[3,7]`` + 後綴;沒有元素時是 ``[]``(空聯集,計數為 0)。"""
    return f"{prefix}[{','.join(str(i) for i in idx)}]{suffix}"


class _Builder:
    """一次 ``build_summary`` 的工作狀態(數字表、輸入的正規化)。"""

    def __init__(self, products: Mapping[str, Mapping[str, Any]], profile: Any, t_base: float, pending: Collection[str],
                 failed: Mapping[str, str] | None, notes: Mapping[str, str] | None):
        self.products = products
        self.profile = profile
        self.t_base = float(t_base)
        self.failed = dict(failed or {})
        self.notes = dict(notes or {})
        self.numbers: dict[str, TracedNumber] = {}
        self.R = self._product("rate")
        self.B = self._product("balance")
        self.Y = self._product("yaw")
        self.S = self._product("segments")
        inv = products.get("inventory")
        files = inv.get("files") if isinstance(inv, Mapping) else None
        first = files[0] if isinstance(files, list) and files and isinstance(files[0], Mapping) else None
        self.inv_file: Mapping[str, Any] | None = first
        an = first.get("analyses") if first is not None else None
        self.inv_analyses: Mapping[str, Any] = an if isinstance(an, Mapping) else {}
        pend = list(pending or ())
        ordered = [k for k in _EVIDENCE_KINDS if k in pend] + [str(k) for k in pend if k not in _EVIDENCE_KINDS]
        # 已經有產物、失敗或不適用的分析不是『分析中』(notes 裡的是 N/A)
        self.pending = tuple(k for k in dict.fromkeys(ordered) if k not in products and k not in self.failed and k not in self.notes)
        self.headline_yaw = ""                                   # Yaw 擺動列為 warn 時的標題與它用到的數字鍵(row_yaw 設定)
        self.headline_yaw_numbers: tuple[str, ...] = ()
        self.motor_text = ""                                     # 馬達輸出差的數字文字(row_motor 設定;下一步『查重心／馬達不對稱』用)
        self.custom_span: tuple[float, float] | None = None      # 範圍是『指定區間』時的 (起, 訖)(scope 設定;事件計數列與落地列只算與它重疊的區段)
        self._vehicle()

    def _product(self, kind: str) -> Mapping[str, Any] | None:
        """產物;這個分析被報告為失敗時視同沒有(失敗優先)。"""
        if kind in self.failed:
            return None
        d = self.products.get(kind)
        return d if isinstance(d, Mapping) else None

    # ---- 數字表
    def add(self, key: str, text: str, value: float, product: str, path: str, op: str = "value", scale: float = 1.0) -> str:
        self.numbers[key] = TracedNumber(key, text, value, EvidenceRef(product, path), op, scale)
        return key

    def count(self, key: str, n: int, product: str, path: str, op: str = "count") -> str:
        return self.add(key, str(int(n)), float(n), product, path, op)

    # ---- 機型
    def _vehicle(self) -> None:
        p = self.profile
        if p is not None:
            self.vehicle = str(getattr(p, "chip_text", "") or getattr(p, "label", "") or _NO_VEHICLE)
            self.kind = str(getattr(p, "kind", "") or "")
            self.label = str(getattr(p, "label", "") or "")
            self.supported = getattr(p, "supported", None)
            self.pid_msgs = dict(getattr(p, "pid_msgs", None) or {})
            self.mode_name = getattr(p, "mode_name", None)
            return
        vd: Mapping[str, Any] = {}
        for k in ("rate", "segments", "yaw", "balance"):
            d = self.products.get(k)
            if isinstance(d, Mapping) and isinstance(d.get("vehicle"), Mapping):
                vd = d["vehicle"]
                break
        left = " ".join(str(x) for x in (vd.get("label"), vd.get("frame_text")) if x)
        fw: Mapping[str, Any] = vd["firmware"] if isinstance(vd.get("firmware"), Mapping) else {}
        right = " ".join(str(x) for x in (fw.get("vehicle"), fw.get("version")) if x)       # == VehicleProfile.chip_text
        self.vehicle = (f"{left} · {right}" if right else left) or _NO_VEHICLE
        self.kind = str(vd.get("kind") or "")
        self.label = str(vd.get("label") or "")
        self.supported = vd.get("supported")
        self.pid_msgs = dict(vd.get("pid_msgs") or {})
        self.mode_name = None

    @property
    def unsupported(self) -> bool:
        return self.supported is False

    def firmware(self) -> str:
        for k in ("rate", "segments", "yaw", "balance"):
            d = self.products.get(k)
            v = d.get("firmware_verified") if isinstance(d, Mapping) else None
            if isinstance(v, bool):
                return "韌體已查證" if v else "韌體未查證"
        fw = self.inv_file.get("firmware") if self.inv_file is not None else None
        v = fw.get("verified") if isinstance(fw, Mapping) else None
        if isinstance(v, bool):
            return "韌體已查證" if v else "韌體未查證"
        return "韌體未知"

    def source(self) -> str:
        for d in (self.R, self.S, self.Y, self.B):
            if d is not None and d.get("file"):
                return _basename(d["file"])
        return _basename(self.inv_file.get("path")) if self.inv_file is not None else ""

    # ---- 盤點:缺哪些訊息
    def inv_missing(self, ids: Sequence[str]) -> tuple[list[str], str | None]:
        """``ids`` 的盤點列中 ``ok`` 為假且不是 ``na`` 的,缺的訊息名稱(去掉『(有格式但 0 筆)』之類的說明;去重、保留順序)與第一個這樣的列標籤。"""
        names: list[str] = []
        first: str | None = None
        for aid in ids:
            for label, a in self.inv_analyses.items():
                if INVENTORY_IDS.get(label) != aid or not isinstance(a, Mapping) or a.get("ok") or a.get("na"):
                    continue
                got = [str(m).split("（")[0].strip() for m in (a.get("missing") or ())]
                got = [m for m in got if m]
                if got and first is None:
                    first = label
                for m in got:
                    if m not in names:
                        names.append(m)
        return names, first

    def na_missing(self, key: str, label: str, ids: Sequence[str], fallback: str, ev_product: str, ev_path: str = "$") -> Check:
        """N/A 列:盤點缺訊息 → 『缺 X、Y』(出處 = 盤點那一列的 ``missing``),否則固定字句。"""
        miss, lab = self.inv_missing(ids)
        if miss:
            return Check(key, STATUS_NA, label, "缺 " + "、".join(miss), EvidenceRef("inventory", f'$.files[0].analyses["{lab}"].missing'), tuple(miss))
        return Check(key, STATUS_NA, label, fallback, EvidenceRef(ev_product, ev_path))

    # ---- 範圍、主圖、三軸
    def windows(self) -> list[Mapping[str, Any]]:
        if self.R is None or self.R.get("error"):
            return []
        return [w for w in _list(self.R.get("windows")) if isinstance(w, Mapping)]

    def scope(self, wins: list[Mapping[str, Any]]) -> tuple[str, tuple[float, float] | None]:
        spans: list[tuple[float, float]] = []
        for w in wins:
            a, b = _real(w.get("t0")), _real(w.get("t1"))
            if a is not None and b is not None:
                spans.append((a, b))
        if spans:
            sp = (min(a for a, _b in spans), max(b for _a, b in spans))
            txt = span_text(sp[0], sp[1], self.t_base)
            n = self.count("scope.n", len(wins), "rate", "$.windows[*]")         # rate 有視窗就一定有這個數字(指定區間時不畫出來)
            if any(w.get("label") == _CUSTOM_LABEL for w in wins):
                self.custom_span = sp
                return f"{_CUSTOM_LABEL} · {txt}", sp
            return f"{self.numbers[n].text} 個分析視窗 · {txt}", sp
        ts = self.S.get("time_span_s") if self.S is not None else None
        if isinstance(ts, (list, tuple)) and len(ts) == 2 and _real(ts[0]) is not None and _real(ts[1]) is not None:
            sp = (float(ts[0]), float(ts[1]))
            return f"整份 log · {span_text(sp[0], sp[1], self.t_base)}", sp
        return "—", None

    def key_window(self, wins: list[Mapping[str, Any]]) -> tuple[int, str] | None:
        """主圖的 (視窗, 軸):沒有落地尾巴註記(``window_note``)的視窗中 RMSE 最大的那一軸(全部都有註記就全部都算;同值取較前的視窗、再依 AXES 順序)。"""
        if not wins:
            return None
        cand = [i for i, w in enumerate(wins) if not w.get("window_note")] or list(range(len(wins)))
        best: tuple[float, int, str] | None = None
        for i in cand:
            for ax in AXES:
                r = _real(((((wins[i].get("axes") or {}).get(ax)) or {}).get("tracking") or {}).get("rmse"))
                if r is not None and (best is None or r > best[0]):
                    best = (r, i, ax)
        return (best[1], best[2]) if best is not None else (cand[0], AXES[0])

    def axis_rows(self, wins: list[Mapping[str, Any]], key: tuple[int, str] | None) -> tuple[AxisRow, ...]:
        if key is None:
            return tuple(AxisRow(ax) for ax in AXES)
        i = key[0]
        w = wins[i]
        t0, t1 = _real(w.get("t0")), _real(w.get("t1"))
        ev_t = (t0, t1) if t0 is not None and t1 is not None and t1 >= t0 else (None, None)
        rows = []
        for ax in AXES:
            a = (w.get("axes") or {}).get(ax) or {}
            tr, lag, pid = a.get("tracking") or {}, a.get("lag") or {}, a.get("pid") or {}
            rmse = _real(tr.get("rmse"))
            if rmse is not None:
                self.add(f"axis.{ax}.rmse", f"{rmse:.2f}", rmse, "rate", f"$.windows[{i}].axes.{ax}.tracking.rmse")
            lag_s = _real(lag.get("lag_s"))
            reliable = bool(lag.get("reliable")) and lag_s is not None
            lag_ms = lag_s * 1000.0 if reliable and lag_s is not None else None
            if lag_ms is not None:
                self.add(f"axis.{ax}.lag", f"{lag_ms:.0f}", lag_ms, "rate", f"$.windows[{i}].axes.{ax}.lag.lag_s", scale=1000.0)
            lim = _real(pid.get("limit_frac"))
            rows.append(AxisRow(ax, rmse, lag_ms, reliable, bool(lag.get("reliable") and lag.get("near_quarter_period")),
                                None if lim is None else lim * 100.0, _real(pid.get("I_mean")), _real(tr.get("bias")),
                                lag_note(lag)[1], EvidenceRef("rate", f"$.windows[{i}].axes.{ax}", *ev_t)))
        return tuple(rows)

    def plot(self, wins: list[Mapping[str, Any]], key: tuple[int, str] | None) -> CardPlot:
        if key is not None:
            i, ax = key
            w = wins[i]
            t0, t1 = _real(w.get("t0")), _real(w.get("t1"))
            if t0 is not None and t1 is not None and t1 >= t0:
                mid, half = (t0 + t1) / 2.0, min(PLOT_SPAN_S / 2.0, (t1 - t0) / 2.0)
                label = str(w.get("label", ""))
                return CardPlot("rate", label, ax, mid - half, mid + half, (t0, t1),
                                f"{AXIS_NAME[ax]} · {label} · {span_text(mid - half, mid + half, self.t_base)}")
        if "rate" in self.failed:
            note = _PLOT_FAILED
        elif self.R is not None:
            note = _PLOT_NA if self.R.get("unsupported") else _PLOT_EMPTY      # CLI 對不支援的機型照跑,產物帶 unsupported: True
        elif "rate" in self.notes:
            note = _PLOT_NA
        elif "rate" in self.pending:
            note = _PLOT_PENDING
        else:
            note = _PLOT_ABSENT
        return CardPlot("rate", "", AXES[0], 0.0, 0.0, (0.0, 0.0), KIND_TEXT["rate"], note)

    def events(self) -> tuple[tuple[CardBlock, ...], tuple[float, float] | None]:
        if self.S is None:
            return (), None
        blocks = []
        lanes = {"armed": "armed", "mode": "mode", "steady_hover": "hover"}
        for s in self.S.get("segments", ()) or ():
            lane = lanes.get(str(s.get("kind"))) if isinstance(s, Mapping) else None
            t0, t1 = (_real(s.get("start_s")), _real(s.get("end_s"))) if lane else (None, None)
            if lane is None or t0 is None or t1 is None:
                continue
            label = ""
            if lane == "mode":
                d = s.get("detail") or {}
                num = d.get("num")
                if num is not None and callable(self.mode_name):
                    label = str(self.mode_name(int(num)))
                else:
                    label = str(d.get("name", "")).split("（")[0].strip()
            blocks.append(CardBlock(lane, t0, t1, label))
        ts = self.S.get("time_span_s")
        span = (float(ts[0]), float(ts[1])) if isinstance(ts, (list, tuple)) and len(ts) == 2 and _real(ts[0]) is not None and _real(ts[1]) is not None else None
        return tuple(blocks), span

    # ---- 檢查清單
    def row_yaw(self) -> Check | None:
        Y = self.Y
        key = "yaw_oscillation"
        label = "Yaw 擺動" + ("(初步)" if Y is not None and Y.get("preliminary") else "")
        if "yaw" in self.failed:
            return Check(key, STATUS_FAIL, label, _FAIL_TEXT, EvidenceRef("yaw", "$"))
        if Y is None:
            return Check(key, STATUS_NA, label, _NA_TEXT, EvidenceRef("yaw", "$")) if "yaw" in self.notes else None
        if Y.get("error"):
            return self.na_missing(key, label, ("rate", "attitude"), _NA_TEXT, "yaw", "$.error")
        ws = _list(Y.get("windows"))
        W = [j for j, w in enumerate(ws) if isinstance(w, Mapping) and not w.get("skipped")]
        if not W:
            return Check(key, STATUS_NA, label, _NO_YAW_WINDOW, EvidenceRef("yaw", "$.windows"))
        tone = [j for j in W if (ws[j].get("ringing") or {}).get("single_tone")]
        trans = [j for j in tone if pulse_transient(ws[j], Y)]
        flagged = [j for j in tone if j not in trans]
        pooled = Y.get("pooled") or {}
        zeta = _real(pooled.get("zeta"))
        keys: list[str] = []
        k_txt = self.numbers[self.count("yaw.flagged", len(flagged), "yaw", _idx_path("$.windows", flagged, ".ringing.single_tone"), "count_true")].text
        n_txt = self.numbers[self.count("yaw.total", len(W), "yaw", "$.windows[!skipped]")].text
        if flagged and pooled.get("reliable") and zeta is not None:
            z_txt = self.numbers[self.add("yaw.zeta", f"{zeta:.2f}", zeta, "yaw", "$.pooled.zeta")].text
            value = f"ζ≈{z_txt} · {k_txt}/{n_txt} 窗"
            keys.append("yaw.zeta")
            self.headline_yaw = f"Yaw 擺動:ζ≈{z_txt}、{k_txt}/{n_txt} 窗單頻"
        else:
            value = f"{k_txt}/{n_txt} 窗"
            self.headline_yaw = f"Yaw 擺動:{k_txt}/{n_txt} 窗單頻"
        keys += ["yaw.flagged", "yaw.total"]
        head = tuple(keys)                    # 標題用到的數字 = 值用到的(不含註記的桿脈衝數)
        note = ""
        if trans:
            t_txt = self.numbers[self.count("yaw.transient", len(trans), "yaw", _idx_path("$.windows", trans, ".ringing.single_tone"), "count_true")].text
            note = f"{t_txt} 窗單頻但有桿脈衝"
            keys.append("yaw.transient")
        self.headline_yaw_numbers = head
        j = flagged[0] if flagged else W[0]
        t0, t1 = _real(ws[j].get("t0")), _real(ws[j].get("t1"))
        ev = EvidenceRef("yaw", f"$.windows[{j}].ringing", *((t0, t1) if t0 is not None and t1 is not None and t1 >= t0 else (None, None)))
        return Check(key, STATUS_WARN if flagged else STATUS_OK, label, value, ev, (), note, True, tuple(keys))

    def row_motor(self) -> Check | None:
        B = self.B
        key, label = "motor_spread", "馬達輸出差"
        if "balance" in self.failed:
            return Check(key, STATUS_FAIL, label, _FAIL_TEXT, EvidenceRef("balance", "$"))
        if B is None:
            return Check(key, STATUS_NA, label, _NA_TEXT, EvidenceRef("balance", "$")) if "balance" in self.notes else None
        if B.get("error"):
            return self.na_missing(key, label, ("motors",), _NA_TEXT, "balance", "$.error")
        geo = B.get("geometry")
        frame = B.get("frame") or {}
        unverified = (isinstance(geo, Mapping) and geo.get("verified") is False) or (geo is None and not frame.get("quad_x"))
        shw = B.get("steady_hover_weighted") or {}
        v = _real((shw.get("imbalance_us") or {}).get("spread_max_minus_min")) if isinstance(shw, Mapping) else None
        if v is not None:
            path = "$.steady_hover_weighted.imbalance_us.spread_max_minus_min"
            ev = EvidenceRef("balance", path)                        # 加權了數個懸停段,沒有單一時間範圍
        else:
            ws = _list(B.get("windows"))
            best, best_d = None, -1.0
            for i, w in enumerate(ws):                                # 最長的 steady_hover(馬達頁 default_window_index 的規則)
                d = _real(w.get("duration_s")) if isinstance(w, Mapping) else None
                if isinstance(w, Mapping) and w.get("label") == "steady_hover" and (d if d is not None else 0.0) > best_d:
                    best, best_d = i, (d if d is not None else 0.0)
            if best is None:
                ci = next((i for i, w in enumerate(ws) if isinstance(w, Mapping) and w.get("label") == _CUSTOM_LABEL), None)
                if ci is not None:                                    # 自訂範圍:不是『沒有懸停視窗』;數字(與『未驗證在空中』的警告)在馬達頁
                    t0, t1 = _real(ws[ci].get("t0")), _real(ws[ci].get("t1"))
                    return Check(key, STATUS_NA, label, _CUSTOM_MOTOR,
                                 EvidenceRef("balance", f"$.windows[{ci}]", *((t0, t1) if t0 is not None and t1 is not None and t1 >= t0 else (None, None))))
                return Check(key, STATUS_NA, label, _NO_HOVER, EvidenceRef("balance", "$.windows"))
            v = _real((ws[best].get("imbalance_us") or {}).get("spread_max_minus_min"))
            if v is None:                                             # 有懸停視窗、但沒有不平衡:不是『沒有懸停視窗』
                return Check(key, STATUS_NA, label, _GEOM_UNVERIFIED if unverified else _NO_IMBALANCE, EvidenceRef("balance", f"$.windows[{best}]"))
            path = f"$.windows[{best}].imbalance_us.spread_max_minus_min"
            t0, t1 = _real(ws[best].get("t0")), _real(ws[best].get("t1"))
            ev = EvidenceRef("balance", path, *((t0, t1) if t0 is not None and t1 is not None and t1 >= t0 else (None, None)))
        txt = self.numbers[self.add("motor.spread", f"{v:.0f}", v, "balance", path)].text
        self.motor_text = txt
        return Check(key, STATUS_OK, label, f"{txt} µs", ev, (), _GEOM_UNVERIFIED if unverified else "", False, ("motor.spread",))

    def _seg_count_row(self, key: str, label: str, inv_id: str, number: str, pick) -> Check | None:
        """事件切段計數列(空中 LIMIT、電池壓降):盤點失敗 → 失敗列;沒有盤點產物 → N/A『盤點未完成』(不知道缺不缺訊息,不判 ok);盤點缺訊息 → N/A;
        否則候選 = ``pick(s)`` 為真、不在落地尾段(範圍是『指定區間』時另須與 ``custom_span`` 重疊)的區段——候選裡有 ``in_flight`` 是『未知(…)』的
        (分析器沒有空中證據)→ N/A『無法判斷是否在空中』(出處 = 那幾段的 ``detail.in_flight``,不當成 0);否則數 ``in_flight == '是'`` 的(『否』『部分』不算)。"""
        if self.unsupported:                  # 不支援的機型:分析器能力表裡事件切段是 na(GUI 不跑),卡片不在這裡下判斷
            return None
        if "inventory" in self.failed:        # 失敗優先(同 _product)
            return Check(key, STATUS_FAIL, label, _FAIL_TEXT, EvidenceRef("inventory", "$"))
        if not isinstance(self.products.get("inventory"), Mapping):
            return None if self.S is None else Check(key, STATUS_NA, label, _NO_INVENTORY, EvidenceRef("inventory", "$"))
        miss, lab = self.inv_missing((inv_id,))
        if miss:
            return Check(key, STATUS_NA, label, "缺 " + "、".join(miss), EvidenceRef("inventory", f'$.files[0].analyses["{lab}"].missing'), tuple(miss))
        S = self.S
        if S is None:
            return None
        segs = _list(S.get("segments"))
        sp = self.custom_span
        cand = [i for i, s in enumerate(segs) if isinstance(s, Mapping) and pick(s) and not in_landing_tail(s, S) and (sp is None or _overlaps(s, sp))]
        unk = [i for i in cand if str((segs[i].get("detail") or {}).get("in_flight", "")).startswith("未知")]
        if unk:
            return Check(key, STATUS_NA, label, _IN_FLIGHT_UNKNOWN, EvidenceRef("segments", _idx_path("$.segments", unk, ".detail.in_flight")))
        idx = [i for i in cand if (segs[i].get("detail") or {}).get("in_flight") == "是"]
        path = _idx_path("$.segments", idx)
        txt = self.numbers[self.count(number, len(idx), "segments", path)].text
        ev = EvidenceRef("segments", path)
        if idx:
            t0, t1 = _real(segs[idx[0]].get("start_s")), _real(segs[idx[0]].get("end_s"))
            if t0 is not None and t1 is not None and t1 >= t0:
                ev = EvidenceRef("segments", path, t0, t1)
        return Check(key, STATUS_WARN if idx else STATUS_OK, label, f"{txt} 段", ev, numbers=(number,))

    def row_limit(self) -> Check | None:
        msgs = {str(self.pid_msgs[a]) for a in AXES if self.pid_msgs.get(a)}            # 姿態三軸;高度(PIQA / PIDA)不算
        if not msgs and not self.inv_missing(("pid",))[0]:
            return None                       # 不知道這個機型的 PID 訊息名稱:沒有輸入就沒有這一列
        return self._seg_count_row("limit_air", "空中 LIMIT", "pid", "limit.n",
                                   lambda s: s.get("kind") == "pid_limit" and (s.get("detail") or {}).get("message") in msgs)

    def row_battery(self) -> Check | None:
        return self._seg_count_row("battery_sag", "電池壓降", "battery", "battery.n", lambda s: s.get("kind") == "voltage_sag")

    def row_landing(self) -> Check | None:
        if self.unsupported or self.S is None:
            return None
        segs = _list(self.S.get("segments"))
        sp = self.custom_span
        for i, f in enumerate(segs):
            if not isinstance(f, Mapping) or f.get("kind") != "flying":
                continue
            gap = _real((f.get("detail") or {}).get("ground_tail_s"))
            if gap is None:
                continue
            tail = _tail_of(f)
            if sp is not None and (tail is None or not (tail[0] <= sp[1] and tail[1] >= sp[0])):
                continue                      # 指定區間:只算與範圍重疊的落地尾段
            txt = self.numbers[self.add("landing.gap", f"{gap:.0f}", gap, "segments", f"$.segments[{i}].detail.ground_tail_s")].text
            ev = EvidenceRef("segments", f"$.segments[{i}]", *(tail if tail is not None and tail[1] >= tail[0] else (None, None)))
            return Check("landing_gap", STATUS_WARN, "落地偵測缺失", f"{txt} s", ev, (), _LANDING_NOTE, True, ("landing.gap",))
        return None

    def row_spectrum(self) -> Check | None:
        if "inventory" in self.failed:        # 盤點失敗:不知道缺不缺頻譜訊息,寫失敗(原文不搬)
            return Check("spectrum", STATUS_FAIL, "陀螺頻譜", _FAIL_TEXT, EvidenceRef("inventory", "$"))
        miss, lab = self.inv_missing(("spectrum",))
        if not miss:
            return None
        return Check("spectrum", STATUS_NA, "陀螺頻譜", "缺 " + "、".join(miss), EvidenceRef("inventory", f'$.files[0].analyses["{lab}"].missing'), tuple(miss))


def build_summary(products: Mapping[str, Mapping[str, Any]], checks: Sequence[Check] = (), profile: Any = None, t_base: float = 0.0, *,
                  pending: Collection[str] = (), failed: Mapping[str, str] | None = None,
                  notes: Mapping[str, str] | None = None) -> SummaryModel:
    """分析器產物 → 摘要卡的 ``SummaryModel``(純函式,決定性;只會丟 dataclass 驗證的 ``ValueError``——建模型的程式有 bug 時大聲失敗)。

    ``products``:產物名稱 → ``api.Product.data``(``inventory`` / ``segments`` / ``rate`` / ``balance`` / ``yaw``,都可以缺;從不修改)。
    ``checks``:額外的檢查列(Stage 12 引擎 A 的列),接在證據列之後,總數上限 6(超過時先丟額外的)。
    ``profile``:``core.vehicle.VehicleProfile``(duck typing:``kind`` / ``label`` / ``chip_text`` / ``supported`` / ``pid_msgs`` / ``mode_name()``);
    None 時改用產物裡的 ``vehicle`` dict。``t_base``:顯示零點(絕對秒,GUI 的 ``LogData.t_base``)。
    ``pending``:還在跑 / 還沒跑的分析(rate / balance / yaw 的子集;沒有列,結論 chip 寫『分析中』);``failed``:分析 → ``'例外名稱: 訊息'``(列寫『分析失敗』,
    原文不搬);``notes``:分析 → 不適用的原因(``Evidence.note``;列寫『不適用』,原文不搬)。``notes`` 裡的分析是 N/A,不是 pending。

    規則見 Stage 10–11 設計 §3(檢查清單固定順序:Yaw 擺動、馬達輸出差、空中 LIMIT、電池壓降、落地偵測缺失、陀螺頻譜;輸入不存在的列不出現)。"""
    b = _Builder(products, profile, t_base, pending, failed, notes)
    wins = b.windows()
    scope, scope_span = b.scope(wins)
    lag_max = None
    params = b.R.get("params") if b.R is not None else None
    mx = _real(params.get("max_lag_s")) if isinstance(params, Mapping) else None
    if mx is not None and mx > 0:
        lag_max = mx * 1000.0
        b.add("rate.max_lag", f"{lag_max:.0f}", lag_max, "rate", "$.params.max_lag_s", scale=1000.0)
    key = b.key_window(wins)
    axes = b.axis_rows(wins, key)
    plot = b.plot(wins, key)
    key_window = (plot.t0, plot.t1) if not plot.note else None
    events, span = b.events()
    rows = {"yaw": b.row_yaw(), "motor": b.row_motor(), "limit": b.row_limit(), "battery": b.row_battery(), "landing": b.row_landing(),
            "spectrum": b.row_spectrum()}
    ev_rows = [c for c in rows.values() if c is not None]
    extra = [c for c in checks][: max(0, 6 - len(ev_rows))]
    all_rows = ev_rows + extra

    # ---- 結論
    judged = [c.status for c in all_rows if c.judged]
    if b.failed or any(c.status == STATUS_FAIL for c in all_rows):
        verdict = STATUS_FAIL
    elif STATUS_BAD in judged:
        verdict = STATUS_BAD
    elif STATUS_WARN in judged:
        verdict = STATUS_WARN
    elif STATUS_OK in judged:
        verdict = STATUS_OK
    else:
        verdict = STATUS_NA
    verdict_text = PENDING_TEXT if b.pending and verdict == STATUS_OK else VERDICT_TEXT[verdict]

    # ---- 標題(第一個符合的)
    def warn(name: str) -> bool:
        c = rows[name]
        return c is not None and c.status == STATUS_WARN

    head_numbers: tuple[str, ...] = ()
    if verdict == STATUS_FAIL:
        k = next((k for k in _LOG_KINDS if k in b.failed), None) or next(iter(b.failed), None)
        if k is not None:
            headline = f"分析失敗:{KIND_TEXT.get(k, k)}"
        else:
            headline = f"分析失敗:{next(c for c in all_rows if c.status == STATUS_FAIL).label}"
    elif verdict == STATUS_BAD:
        headline = next(c for c in all_rows if c.judged and c.status == STATUS_BAD).label
    elif warn("yaw"):
        headline, head_numbers = b.headline_yaw, b.headline_yaw_numbers
    elif warn("limit"):
        headline, head_numbers = f"空中 LIMIT {b.numbers['limit.n'].text} 段", ("limit.n",)
    elif warn("landing"):
        headline, head_numbers = f"落地偵測缺失:落地段 {b.numbers['landing.gap'].text} s", ("landing.gap",)
    elif warn("battery"):
        headline, head_numbers = f"電池壓降:空中 {b.numbers['battery.n'].text} 段", ("battery.n",)
    elif verdict == STATUS_WARN:
        headline = next(c for c in all_rows if c.judged and c.status == STATUS_WARN).label
    elif verdict == STATUS_OK and b.pending:
        headline = "分析中:" + "、".join(KIND_TEXT.get(k, k) for k in b.pending)
    elif verdict == STATUS_OK:
        headline = _HEAD_OK
    elif b.unsupported:
        headline = f"{b.label or b.vehicle}:不提供 PID 分析"
    else:
        headline = _HEAD_NA
    if len(headline) > HEADLINE_MAX_CHARS:
        headline, head_numbers = _clip(headline), ()        # (目前的字句都遠短於 30 字;截斷後數字可能不完整,所以不再宣稱它們)

    # ---- 下一步(量測動作;沒有任何參數名或參數值)
    cands: list[tuple[str, tuple[str, ...]]] = []
    if warn("yaw"):
        cands.append((f"查重心／馬達不對稱 {b.motor_text} µs", ("motor.spread",)) if b.motor_text else ("查 yaw 機構與重心", ()))
    if warn("limit"):
        cands.append(("查馬達飽和與推重比", ()))
    if warn("landing"):
        cands.append(("查落地偵測與降落程序", ()))
    if warn("battery"):
        cands.append(("量電池與接頭壓降", ()))
    if rows["spectrum"] is not None and rows["spectrum"].status == STATUS_NA:
        cands.append(("開批次取樣記錄", ()))
    if rows["battery"] is not None and rows["battery"].status == STATUS_NA and rows["battery"].missing:     # 只在盤點缺電池訊息時(不是『無法判斷是否在空中』)
        cands.append(("接電池監測後再記錄", ()))
    if verdict in (STATUS_WARN, STATUS_BAD):
        steps = cands[: NEXT_STEPS_MAX - 1] + [(_REPEAT_STEP, ())]
    else:
        steps = cands[:NEXT_STEPS_MAX]

    return SummaryModel(
        vehicle=b.vehicle, firmware=b.firmware(), scope=scope, axes=axes, checks=tuple(all_rows), headline=headline, verdict=verdict,
        next_steps=tuple(s for s, _k in steps), key_window=key_window, vehicle_kind=b.kind, t_base=b.t_base, plot=plot, events=events, span=span,
        scope_span=scope_span, lag_max_ms=lag_max, numbers=tuple(b.numbers.values()), headline_numbers=head_numbers,
        step_numbers=tuple(k for _s, k in steps), pending=b.pending, verdict_text=verdict_text, source=b.source())
