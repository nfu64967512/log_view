"""摘要卡模型 ``core/pid_summary.py``(``build_summary`` 與它的小工具)與 Stage 10 新型別(``core/pid_types.py`` 的 ``TracedNumber`` / ``CardPlot`` / ``CardBlock``
及 ``Check`` / ``AxisRow`` / ``SummaryModel`` 的尾端欄位)的測試(Stage 10–11 設計 §2.1、§2.2、§3、§7.1;不建任何 Qt 視窗)。

* **分層**:``core/pid_summary.py`` 只用標準庫 + 相對匯入的 ``core.pid_types``(AST);
* **型別**:新型別的驗證、舊的位置參數建構照常可用、``dataclasses.asdict`` → JSON 來回、數字鍵的參照完整性;
* **JSON 路徑**:``resolve_path`` 的每一種步驟(含 ``[]``、``[0,2]``、引號鍵、``[!skipped]``、``[kind=pid_limit&detail.in_flight=是]``)與寫錯的路徑;
* **與頁面一致**:``clock_text`` / ``span_text`` == ``PidSession.clock`` / ``span_text``;``lag_note`` / ``pulse_transient`` / ``in_landing_tail`` 與追蹤頁、Yaw 頁、
  ``evidence.ground_tail_span`` 逐一對拍(Hero、log 124、``rate_lag3`` 黃金、合成);``INVENTORY_IDS`` 是 ``api.ANALYSIS_ID`` 的子集;
* **預期結果**(設計 §3.5):Hero 顯示 yaw 擺動(ζ≈0.18、4/4 窗)與馬達輸出差 273 µs;log 124 **沒有**擺動旗標、顯示 hexa X、落地偵測缺失 6 s;
* **出處**:每個 ``TracedNumber`` 都能從產物重算(``traced_value``,rel 1e-9)、文字是它的值的固定格式;模型裡每段字句的數字都來自宣告的數字鍵;
* **沒有參數值**:把 yaw 的 ``params_used``、``cascade.inputs``、敏感度格換成哨兵值,模型完全不變、哨兵不出現;
* **不修改輸入**、分析中 / 失敗 / 不適用的路徑(N/A 與失敗列不搬分析器原文)、額外列上限 6、不支援的機型;
* **事件計數列**:『指定區間』只算範圍內的區段(log 124 自訂 520–560 s)、空中『未知』是 N/A 不是 0、沒有盤點產物不判 ok、有懸停視窗但算不出不平衡。

真實 log 用 ``tests/real_logs.require``(釘選大小 / sha256);合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import itertools
import json
import math
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import logio  # noqa: E402
from core import pid_summary as PS  # noqa: E402
from core import pid_types as PT  # noqa: E402
from pid_advisor import api  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui.pid.pages import evidence as ev_page  # noqa: E402  (純函式 ground_tail_span;不建視窗)
from ui.pid.pages import motors as mot_page  # noqa: E402  (純函式 default_window_index)
from ui.pid.pages import tracking as trk_page  # noqa: E402  (純函式 lag_text)
from ui.pid.pages import yaw as yaw_page  # noqa: E402  (純函式 window_pulses / pulse_transient)
from ui.pid.session import PidSession  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden" / "hero" / "v1"
PULSES = ((30.0, 2.0, 40.0), (60.0, 2.0, -40.0))
CUSTOM_124 = (520.0, 560.0)              # log 124 的自訂範圍(絕對秒;t_base 8.1593 → 8:32–9:12):兩段壓降與落地尾段都不在裡面
#: 數字鍵 → 文字的固定格式(獨立於實作寫一次;新增數字鍵要在這裡登記)
INT_KEYS = {"scope.n", "yaw.flagged", "yaw.total", "yaw.transient", "limit.n", "battery.n"}
PARAM_NAME_RE = re.compile(r"\b(Q_A_|ATC_|Q_M_|MOT_|Q_P_|PSC_|INS_)\w*")


# ================================================================ fixtures

def _products(log: DataFlashLog) -> dict:
    """與 GUI 背景工作相同的呼叫(``worker.segments_product`` / ``run_evidence``:rate / balance / yaw 重用事件切段產物 ``seg``)。"""
    seg = api.run_segments(log).data
    return {"inventory": api.run_inventory(log).data, "segments": seg, "rate": api.run_rate(log, seg=seg).data,
            "balance": api.run_balance(log, seg=seg).data, "yaw": api.run_yaw(log, seg=seg).data}


def _custom_products(log: DataFlashLog, seg: dict, window: tuple[float, float]) -> dict:
    """『重新分析』自訂範圍的產物:與 ``worker.run_evidence(kind, …, t0=, t1=)`` 相同——rate / balance / yaw 在指定區間重跑(重用整份 log 的 ``seg``);
    盤點與事件切段仍是 J1 整份 log 的產物(J1 不帶範圍)。"""
    t0, t1 = window
    return {"rate": api.run_rate(log, t0=t0, t1=t1, seg=seg).data, "balance": api.run_balance(log, t0=t0, t1=t1, seg=seg).data,
            "yaw": api.run_yaw(log, t0=t0, t1=t1, seg=seg).data}


def _real_case(key: str, window: tuple[float, float] | None = None) -> SimpleNamespace:
    """真實 log:``t_base`` 取自 GUI 的 ``logio.load_bin``(LogData.t_base);產物用同一份共用索引(``DataFlashLog.from_index``)。索引不留在回傳值裡。
    ``window``(絕對秒)給了,另外在 ``custom`` 放自訂範圍重跑的 rate / balance / yaw(``_custom_products``)。"""
    ld = logio.load_bin(str(real_logs.require(key)))
    log = DataFlashLog.from_index(ld.index, ld.path)
    try:
        prods = _products(log)
        custom = _custom_products(log, prods["segments"], window) if window is not None else None
        prof = log.profile
    finally:
        log.close()
    return SimpleNamespace(key=key, products=prods, profile=prof, t_base=float(ld.t_base), custom=custom)


@pytest.fixture(scope="module")
def hero():
    return _real_case("hero")


@pytest.fixture(scope="module")
def l124():
    return _real_case("124", CUSTOM_124)


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    """合成 log:QuadPlane(``make_flight``)、含桿脈衝的 QuadPlane / 多旋翼 yaw 架次、多旋翼(``make_copter_flight``)。"""
    d = tmp_path_factory.mktemp("pid_summary")
    paths = {"qp": dfsynth.make_flight(d / "qp.BIN"), "qp_yaw": dfsynth.make_yaw_flight(d / "qp_yaw.BIN", pulses=PULSES),
             "cop": dfsynth.make_copter_flight(d / "cop.BIN"), "cop_yaw": dfsynth.make_copter_yaw_flight(d / "cop_yaw.BIN", pulses=PULSES)}
    out = {}
    for k, p in paths.items():
        with DataFlashLog(p) as log:
            out[k] = SimpleNamespace(key=k, products=_products(log), profile=log.profile, t_base=1.5)
    return out


def _build(case: SimpleNamespace, **kw) -> PT.SummaryModel:
    return PS.build_summary(case.products, (), case.profile, case.t_base, **kw)


def _runs(texts) -> set[str]:
    return {r for t in texts for r in PS.digit_runs(t)}


def _fmt(key: str, v: float) -> str:
    if key in INT_KEYS:
        assert v == int(v), (key, v)
        return str(int(v))
    if key.endswith(".rmse") or key == "yaw.zeta":
        return f"{v:.2f}"
    if key.endswith(".lag") or key in ("rate.max_lag", "motor.spread", "landing.gap"):
        return f"{v:.0f}"
    raise AssertionError(f"沒有登記格式的數字鍵 {key!r}")


def _assert_model_provenance(m: PT.SummaryModel) -> None:
    """模型層級的出處規則(卡片繪製前的同一條規則,設計 §4.3):每段字句的數字只能來自它宣告的數字鍵(N/A 另可來自缺的訊息名稱);其他字句不含數字。"""
    N = {n.key: n for n in m.numbers}

    def R(keys) -> set[str]:
        return _runs(N[k].text for k in keys)

    for c in m.checks:
        assert set(PS.digit_runs(str(c.value if c.value is not None else ""))) | set(PS.digit_runs(c.note)) <= R(c.numbers) | _runs(c.missing), c
        assert not PS.digit_runs(c.label.replace("Yaw", "")), c.label
    assert set(PS.digit_runs(m.headline)) <= R(m.headline_numbers), (m.headline, m.headline_numbers)
    assert len(m.step_numbers) == len(m.next_steps)
    for s, keys in zip(m.next_steps, m.step_numbers, strict=True):
        assert set(PS.digit_runs(s)) <= R(keys), (s, keys)
    if m.scope_span is None:
        assert PS.digit_runs(m.scope) == []
    else:
        assert set(PS.digit_runs(m.scope)) <= R([k for k in ("scope.n",) if k in N]) | set(PS.digit_runs(PS.span_text(*m.scope_span, m.t_base)))
    for t in [a.lag_note for a in m.axes] + [m.verdict_text, m.firmware, m.plot.note if m.plot else ""] + list(m.pending):
        assert PS.digit_runs(t) == [], t


# ================================================================ 1. 分層

def test_pid_summary_imports_only_stdlib_and_relative_pid_types():
    """``core/pid_summary.py`` 只用標準庫,專案內只相對匯入 ``core.pid_types`` 公開的名稱(沒有 numpy / core.timeline / pid_advisor / Qt);沒有連線 / 子行程入口。
    (``test_pid_integration.test_pid_layering`` 不算相對匯入,這裡補上:相對匯入也只准 ``.pid_types``。)"""
    src = (ROOT / "core" / "pid_summary.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    absolute: set[str] = set()
    relative: set[tuple[int, str | None]] = set()
    rel_names: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            absolute |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                relative.add((n.level, n.module))
                rel_names |= {a.name for a in n.names}
            else:
                absolute.add((n.module or "").split(".")[0])
    assert absolute <= stdlib, sorted(absolute - stdlib)
    assert not (absolute & {"numpy", "pid_advisor", "PyQt6", "matplotlib", "ui", "core", "cli"})
    assert relative == {(1, "pid_types")}
    assert rel_names <= set(PT.__all__), sorted(rel_names - set(PT.__all__))
    low = src.lower()
    for word in ("mavutil", "pymavlink"):
        assert word not in low, word
    assert not ps.violations(src)
    assert set(PS.__all__) >= {"build_summary", "resolve_path", "traced_value", "digit_runs", "span_text", "clock_text", "lag_note", "pulse_transient",
                               "in_landing_tail", "AXIS_NAME", "KIND_TEXT", "VERDICT_TEXT", "PENDING_TEXT", "PLOT_SPAN_S", "DIGIT_RE", "INVENTORY_IDS"}
    assert all(hasattr(PS, n) for n in PS.__all__)


# ================================================================ 2. 型別

def test_new_pid_types_validate_and_serialise():
    assert PT.TRACE_OPS == ("value", "count_true", "count")
    assert {"TracedNumber", "CardPlot", "CardBlock", "TRACE_OPS"} <= set(PT.__all__)
    ev = PT.EvidenceRef("yaw", "$.pooled.zeta")
    n = PT.TracedNumber("yaw.zeta", "0.18", 0.175, ev)
    assert (n.op, n.scale, n.value) == ("value", 1.0, 0.175)
    assert type(PT.TracedNumber("k", "4", 4, ev, "count").value) is float
    for bad in (dict(key=""), dict(text=""), dict(key=3), dict(op="sum"), dict(value=float("nan")), dict(value=True), dict(value=None), dict(value="1"),
                dict(scale=float("inf")), dict(scale=False), dict(evidence="yaw")):
        kw = dict(key="k", text="1", value=1.0, evidence=ev)
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.TracedNumber(**kw)

    p = PT.CardPlot("rate", "QLOITER #2", "yaw", 284, 304.1, [264.7, 323.5], "Yaw · QLOITER #2 · 3:42–4:02")
    assert p.window == (264.7, 323.5) and isinstance(p.t0, float) and p.note == ""
    assert PT.CardPlot("rate", "", "roll", 0, 0, (0, 0), "追蹤", "沒有可分析的區段").t1 == 0.0
    for bad in (dict(axis="alt"), dict(t0=5.0, t1=1.0), dict(t0=float("nan")), dict(window=(2.0, 1.0)), dict(window=None), dict(window=(1.0,)),
                dict(window=("a", "b")), dict(product=""), dict(title=None), dict(note=3), dict(label=None)):
        kw = dict(product="rate", label="L", axis="roll", t0=1.0, t1=2.0, window=(0.0, 3.0), title="t")
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.CardPlot(**kw)

    b = PT.CardBlock("mode", 1, 2, "QHOVER")
    assert (b.lane, b.t0, b.t1, b.label) == ("mode", 1.0, 2.0, "QHOVER") and PT.CardBlock("armed", 1.0, 1.0).label == ""
    for bad in (dict(lane="flying"), dict(t0=3.0), dict(label=3), dict(t0=float("inf")), dict(t1=None)):
        kw = dict(lane="hover", t0=1.0, t1=2.0)
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.CardBlock(**kw)

    # Check / AxisRow:舊的位置參數建構照常可用,新欄位有預設值
    c = PT.Check("yaw_hunting", "warn", "Yaw 振盪", 0.21, ev, ("RATE",))
    assert (c.note, c.judged, c.numbers) == ("", True, ())
    c2 = PT.Check("k", "ok", "l", "273 µs", None, (), "幾何未查證", False, ["motor.spread"])
    assert (c2.judged, c2.numbers) == (False, ("motor.spread",)) and PT.Check("k", "ok", "l", numbers="a").numbers == ("a",)
    for bad in (dict(judged="yes"), dict(judged=1), dict(note=None), dict(note=3), dict(numbers=[1]), dict(status="info")):
        kw = dict(key="k", status="ok", label="l")
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.Check(**kw)
    r = PT.AxisRow("roll", 3.38, 42.0, True, False, 0.4, 0.0011, None)
    assert (r.lag_note, r.evidence) == ("", None)
    r2 = PT.AxisRow("yaw", lag_note="不可採信:在搜尋邊界", evidence=PT.EvidenceRef("rate", "$.windows[3].axes.yaw", 1.0, 2.0))
    assert r2.evidence.t1 == 2.0
    for bad in (dict(evidence="rate"), dict(lag_note=None)):
        with pytest.raises(ValueError):
            PT.AxisRow("roll", **bad)

    # SummaryModel:舊的 9 個位置參數照常可用;新欄位的正規化、參照完整性、JSON 來回
    old = PT.SummaryModel("v", "f", "s", (PT.AxisRow("roll"),), (PT.Check("a", "ok", "A"),), "h", "ok", ("x",), (1, 2))
    assert (old.vehicle_kind, old.t_base, old.plot, old.events, old.span, old.scope_span, old.lag_max_ms, old.numbers, old.headline_numbers,
            old.step_numbers, old.pending, old.verdict_text, old.source) == ("", 0.0, None, (), None, None, None, (), (), (), (), "", "")
    nums = [PT.TracedNumber("motor.spread", "273", 273.1, PT.EvidenceRef("balance", "$.x")), PT.TracedNumber("rate.max_lag", "500", 500.0,
            PT.EvidenceRef("rate", "$.params.max_lag_s"), scale=1000.0)]
    full = dict(vehicle="QuadPlane quad X · ArduPlane 4.6.3", firmware="韌體未查證", scope="4 個分析視窗 · 0:01–4:21", axes=[PT.AxisRow("roll")],
                checks=[PT.Check("motor_spread", "ok", "馬達輸出差", "273 µs", None, (), "", False, ("motor.spread",))], headline="h", verdict="warn",
                next_steps=["查重心／馬達不對稱 273 µs", "同條件再飛一次"], key_window=(1.0, 2.0), vehicle_kind="quadplane", t_base=62, plot=p,
                events=[b], span=[0, 10], scope_span=(1, 9), lag_max_ms=500, numbers=nums, headline_numbers=[], step_numbers=[["motor.spread"], []],
                pending=["yaw"], verdict_text="注意", source="x.bin")
    s = PT.SummaryModel(**full)
    assert (s.t_base, s.span, s.scope_span, s.lag_max_ms, s.events, s.numbers, s.step_numbers, s.pending) == (
        62.0, (0.0, 10.0), (1.0, 9.0), 500.0, (b,), tuple(nums), (("motor.spread",), ()), ("yaw",))
    d = json.loads(json.dumps(dataclasses.asdict(s), ensure_ascii=False))
    assert d["numbers"][1]["evidence"]["json_path"] == "$.params.max_lag_s" and d["numbers"][1]["scale"] == 1000.0
    assert d["plot"]["window"] == [264.7, 323.5] and d["events"][0]["lane"] == "mode" and d["step_numbers"] == [["motor.spread"], []]
    assert d["checks"][0]["judged"] is False and d["checks"][0]["numbers"] == ["motor.spread"]
    assert s == dataclasses.replace(s) and isinstance(hash(s), int)
    for bad in (dict(checks=[PT.Check("k", "ok", "l", numbers=("nope",))]), dict(headline_numbers=("nope",)), dict(step_numbers=[["nope"], []]),
                dict(step_numbers=[["motor.spread"]]), dict(step_numbers="motor.spread"), dict(numbers=nums + [nums[0]]), dict(numbers=["273"]),
                dict(lag_max_ms=0), dict(lag_max_ms=-1.0), dict(lag_max_ms=float("nan")), dict(span=(2.0, 1.0)), dict(scope_span=(1.0,)),
                dict(plot="rate"), dict(events=[p]), dict(t_base=float("nan")), dict(t_base=True), dict(t_base=None), dict(vehicle_kind=None),
                dict(verdict_text=3), dict(source=None), dict(pending=[1])):
        kw = dict(full)
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.SummaryModel(**kw)
    # ProposalGate 沒有被動到(6 個鍵)
    assert set(dataclasses.asdict(PT.proposal_gate(SimpleNamespace(kind="quadplane"), False, False))) == {
        "show_values", "allow_param_export", "label", "reason", "draft", "requires_ack"}


# ================================================================ 3. JSON 路徑

def test_resolve_path_grammar():
    b0 = {"kind": "pid_limit", "detail": {"in_flight": "是", "message": "PIQR"}, "s": True}
    b1 = {"kind": "voltage_sag", "detail": {"in_flight": "否"}, "skipped": "太短"}
    b2 = {"kind": "pid_limit", "detail": {"in_flight": "是", "message": "PIQA"}, "s": 0}
    doc = {"segments": [b0, b1, b2], "電池與壓降（A）": {"missing": ["BAT"]}, "n": 3, "m": {"p": 1, "q": 2}, "w": [{"v": True}, {"v": False}]}
    RP = PS.resolve_path
    assert RP(doc, "$") == [doc] and RP(doc, "$.n") == [3]
    assert RP(doc, "$.zz") == [] and RP(doc, "$.n.x") == [] and RP(doc, "$.n[0]") == [] and RP(doc, "$.n[*]") == [] and RP(doc, "$.n[k]") == []
    assert RP(doc, '$["電池與壓降（A）"].missing') == [["BAT"]] and RP(doc, '$["電池與壓降（A）"].missing[*]') == ["BAT"]
    assert RP(doc, '$["n"]') == [3] and RP(doc, '$["沒有"]') == []
    assert RP(doc, "$.m[*]") == [1, 2]                                                    # dict 的值
    assert RP(doc, "$.segments[]") == [] and RP(doc, "$.segments[].kind") == []           # 空聯集(零個的計數)
    assert RP(doc, "$.segments[0,2].detail.message") == ["PIQR", "PIQA"] and RP(doc, "$.segments[1,0].kind") == ["voltage_sag", "pid_limit"]
    assert RP(doc, "$.segments[!skipped]") == [b0, b2] and RP(doc, "$.segments[skipped]") == [b1]
    assert RP(doc, "$.segments[kind=pid_limit&detail.in_flight=是]") == [b0, b2]
    assert RP(doc, "$.segments[kind=pid_limit&detail.in_flight=是].detail.message") == ["PIQR", "PIQA"]
    assert RP(doc, "$.segments[kind=pid_limit&s]") == [b0] and RP(doc, "$.segments[!s]") == [b1, b2]
    assert RP(doc, "$.segments[!kind=pid_limit]") == [b1] and RP(doc, "$.segments[detail.message=PIQA]") == [b2]
    assert RP(doc, "$.segments[detail.nope=x]") == [] and RP(doc, "$.segments[!detail.nope]") == [b0, b1, b2]
    assert RP(doc, "$.segments[*].detail.in_flight") == ["是", "否", "是"]
    assert RP(doc, "$.w[v=True]") == [{"v": True}] and RP(doc, "$.w[v]") == [{"v": True}]   # 比的是 str(值)
    assert RP([1, 2, 3], "$[1]") == [2] and RP([[1, 2], [3]], "$[*][0]") == [1, 3]
    with pytest.raises(ValueError, match="超出範圍"):
        RP(doc, "$.segments[3]")
    with pytest.raises(ValueError):
        RP(doc, "$.segments[0,5]")
    for bad in ("", "a.b", "$.", "$..a", "$.a[", '$["x]', '$["x"', "$.a[0", "$.a[-1]", "$.a[x y]", "$.a[&]", "$.a[1,]", "$.1a", "$ .a", "$.a]",
                "$.a[!]", "$.a[=x]", "$.a[x&]", "$a", None, 3):
        with pytest.raises(ValueError):
            RP(doc, bad)
    # traced_value:三種運算、scale、缺產物、解出的不是恰好一個數字
    prods = {"segments": doc, "rate": {"params": {"max_lag_s": 0.5}, "flags": [True, False, True]}}
    tv = PS.traced_value
    E = PT.EvidenceRef
    assert tv(prods, PT.TracedNumber("a", "500", 500.0, E("rate", "$.params.max_lag_s"), scale=1000.0)) == 500.0
    assert tv(prods, PT.TracedNumber("b", "2", 2, E("rate", "$.flags[*]"), "count_true")) == 2.0
    assert tv(prods, PT.TracedNumber("c", "3", 3, E("rate", "$.flags[*]"), "count")) == 3.0
    assert tv(prods, PT.TracedNumber("d", "0", 0, E("segments", "$.segments[]"), "count")) == 0.0
    with pytest.raises(KeyError):
        tv(prods, PT.TracedNumber("e", "1", 1, E("yaw", "$.x")))
    for path in ("$.flags[*]", "$.nope", "$.flags[0]"):                                     # 兩個值 / 沒有值 / bool 不是數字
        with pytest.raises(ValueError):
            tv(prods, PT.TracedNumber("f", "1", 1, E("rate", path)))


# ================================================================ 4. 時間字串

def test_span_text_matches_pid_session():
    rng = random.Random(20261103)
    rels = [59.5, 119.999, 3599.6, 3600, -0.4, -0.6, 0.0, 0.5, 1.5, 2.5, 59.49, 59.95, 59.96, 3599.96, 3599.4, 7322.4, -61.5, -0.05, 0.04999, 600.0]
    rels += [round(rng.uniform(-120.0, 8000.0), rng.choice((0, 1, 2, 3, 6))) for _ in range(180)]
    rels += [k + 0.5 for k in range(-3, 3)]
    assert len(rels) >= 200
    for tb in (0.0, 62.189713, 8.1593):
        s = PidSession(path="", index=None, t_base=tb, t_last=0.0)
        for rel in rels:
            t = rel + tb
            for dec in (-1, 0, 1, 2):
                assert PS.clock_text(t, tb, dec) == s.clock(t, dec), (tb, rel, dec)
        for a, b in zip(rels, rels[1:]):
            assert PS.span_text(a + tb, b + tb, tb) == s.span_text(a + tb, b + tb), (a, b)
            assert PS.span_text(a + tb, b + tb, tb, 1) == s.span_text(a + tb, b + tb, 1)
        for bad in (float("nan"), float("inf"), float("-inf")):
            assert PS.clock_text(bad, tb, 1) == s.clock(bad, 1) == "—"
            assert PS.clock_text(bad, tb, 0) == "—" and PS.span_text(bad, 1.0 + tb, tb).startswith("—–")
            with pytest.raises((ValueError, OverflowError)):          # 已知差異:PidSession.clock 在整秒模式對非有限數字會丟例外,clock_text 回『—』
                s.clock(bad, 0)
    assert PS.clock_text(62.19 + 221.92, 62.19) == "3:42" and PS.span_text(62.19 + 1.13, 62.19 + 261.32, 62.19) == "0:01–4:21"
    assert PS.clock_text(3600.4, 0.0) == "1:00:00" and PS.clock_text(-0.4, 0.0) == "0:00" and PS.clock_text(-0.6, 0.0) == "-0:01"
    assert PS.digit_runs("ζ≈0.18 · 4/4 窗") == ["0.18", "4", "4"] and PS.digit_runs("—") == []


# ================================================================ 5. 與頁面相同的規則

def _lags(rate: dict):
    for w in rate.get("windows", []):
        for ax in PT.AXES:
            yield w["axes"][ax]["lag"]


def test_rule_helpers_match_the_pages(hero, l124, synth):
    lag3 = json.loads((GOLDEN / "rate_lag3" / "rate.json").read_text(encoding="utf-8"))
    rates = [hero.products["rate"], l124.products["rate"], lag3] + [c.products["rate"] for c in synth.values()]
    branches: Counter[str] = Counter()
    for rate in rates:
        for lag in _lags(rate):
            num, why = PS.lag_note(lag)
            page = trk_page.lag_text(lag)
            assert PS.digit_runs(why) == [], why
            if lag.get("lag_s") is None:
                assert (num, why) == page[:2] == ("—", "期望太小，不估")
                branches["none"] += 1
            elif lag.get("reliable"):
                assert float(num) == float(page[0].split()[0]) and why == "" and page[0].endswith(" ms")
                branches["reliable"] += 1
            elif lag.get("at_search_edge"):
                assert (num, why) == page[:2] == ("—", "不可採信:在搜尋邊界")
                branches["edge"] += 1
            else:
                assert num == page[0] == "—" and page[1].startswith("不可採信:相關") and why == "不可採信:相關太低"
                branches["corr"] += 1
    assert set(branches) == {"none", "reliable", "edge", "corr"}, branches                 # 四個分支都真的對拍到

    found_transient = False
    n_windows = 0
    for y in (hero.products["yaw"], l124.products["yaw"], synth["cop_yaw"].products["yaw"], synth["qp_yaw"].products["yaw"]):
        sp = y.get("stick_pulses")
        for w in y["windows"]:
            ref = yaw_page.pulse_transient(w, yaw_page.window_pulses(sp, float(w["t0"]), float(w["t1"])), y.get("preliminary"))
            assert PS.pulse_transient(w, y) == ref, w["label"]
            found_transient |= ref
            n_windows += 1
    assert found_transient and n_windows >= 8                                               # log 124 飛行 2(LOITER #2)是脈衝暫態
    hy = hero.products["yaw"]
    assert [len(yaw_page.window_pulses(hy["stick_pulses"], w["t0"], w["t1"])) for w in hy["windows"]] == [1, 3, 7, 4]
    assert "preliminary" not in hy and not any(PS.pulse_transient(w, hy) for w in hy["windows"])     # Hero 有脈衝但不是多旋翼:不扣

    for case in (l124, hero):
        seg = case.products["segments"]
        tails = [ev_page.ground_tail_span(float(f["start_s"]), float(f["end_s"]), seg) for f in seg["segments"] if f["kind"] == "flying"]
        tails = [t for t in tails if t is not None]
        n_in = 0
        for s in seg["segments"]:
            exp = any(s["start_s"] <= t[1] and s["end_s"] >= t[0] for t in tails)
            assert PS.in_landing_tail(s, seg) == exp, s
            n_in += exp
        if case is l124:
            assert len(tails) == 1 and tails[0][:2] == pytest.approx((1264.1, 1270.284653)) and n_in >= 15
        else:
            assert tails == [] and n_in == 0

    assert PS.INVENTORY_IDS.items() <= dict(api.ANALYSIS_ID).items()
    ids = {"rate", "pid", "attitude", "motors", "battery", "spectrum"}
    assert set(PS.INVENTORY_IDS) == {lab for lab, i in api.ANALYSIS_ID.items() if i in ids}
    assert set(PS.INVENTORY_IDS.values()) == ids


# ================================================================ 6. 預期結果(設計 §3.5)

def test_hero_summary_expected_outcome(hero):
    m = _build(hero)
    P = hero.products
    rows = {c.key: c for c in m.checks}
    assert [c.key for c in m.checks] == ["yaw_oscillation", "motor_spread", "limit_air", "battery_sag", "spectrum"]          # 沒有落地列
    y = rows["yaw_oscillation"]
    assert (y.status, y.label, y.value, y.note, y.judged, y.numbers) == ("warn", "Yaw 擺動", "ζ≈0.18 · 4/4 窗", "", True, ("yaw.zeta", "yaw.flagged", "yaw.total"))
    assert y.evidence == PT.EvidenceRef("yaw", "$.windows[0].ringing", P["yaw"]["windows"][0]["t0"], P["yaw"]["windows"][0]["t1"])
    mo = rows["motor_spread"]
    assert (mo.status, mo.judged, mo.value, mo.note, mo.numbers) == ("ok", False, "273 µs", "", ("motor.spread",))
    assert mo.evidence.json_path == "$.steady_hover_weighted.imbalance_us.spread_max_minus_min"
    assert (rows["limit_air"].status, rows["limit_air"].value) == ("ok", "0 段")      # 唯一的空中 pid_limit 是 PIQA(高度),不算
    assert (rows["battery_sag"].status, rows["battery_sag"].value, rows["battery_sag"].missing) == ("na", "缺 BAT", ("BAT",))
    assert rows["battery_sag"].evidence.json_path == '$.files[0].analyses["電池與壓降（A）"].missing'
    assert (rows["spectrum"].status, rows["spectrum"].value, rows["spectrum"].missing) == ("na", "缺 ISBH、ISBD", ("ISBH", "ISBD"))
    N = {n.key: n for n in m.numbers}
    assert N["yaw.zeta"].value == P["yaw"]["pooled"]["zeta"] == 0.17537977927214524 and N["yaw.zeta"].text == "0.18"
    assert (N["yaw.flagged"].text, N["yaw.total"].text) == ("4", "4") and "yaw.transient" not in N
    assert N["motor.spread"].value == P["balance"]["steady_hover_weighted"]["imbalance_us"]["spread_max_minus_min"] == 273.1383753775038
    assert N["motor.spread"].text == "273" and N["limit.n"].text == "0" and N["scope.n"].text == "4"
    assert (m.verdict, m.verdict_text) == ("warn", "注意")
    assert m.headline == "Yaw 擺動:ζ≈0.18、4/4 窗單頻" and m.headline_numbers == ("yaw.zeta", "yaw.flagged", "yaw.total")
    assert m.next_steps == ("查重心／馬達不對稱 273 µs", "開批次取樣記錄", "同條件再飛一次") and m.step_numbers == (("motor.spread",), (), ())
    assert m.lag_max_ms == 500.0 and N["rate.max_lag"].value == 500.0
    assert m.vehicle == hero.profile.chip_text == "QuadPlane quad X · ArduPlane 4.6.3" and m.vehicle_kind == "quadplane"
    assert m.firmware == "韌體未查證" and m.scope == "4 個分析視窗 · 0:01–4:21" and m.source == "2026-10-26 15-32-54.bin"
    w3 = P["rate"]["windows"][3]
    assert (m.plot.product, m.plot.label, m.plot.axis, m.plot.note) == ("rate", "QLOITER #2", "yaw", "")
    assert (m.plot.t0, m.plot.t1) == pytest.approx((284.11, 304.11), abs=0.01) and m.plot.window == (w3["t0"], w3["t1"])
    assert m.plot.title == "Yaw · QLOITER #2 · 3:42–4:02" and m.key_window == (m.plot.t0, m.plot.t1)
    assert m.scope_span == (P["rate"]["windows"][0]["t0"], w3["t1"]) and m.span == tuple(P["segments"]["time_span_s"])
    ax = {a.axis: a for a in m.axes}
    assert [(a.axis, f"{a.rmse_dps:.2f}") for a in m.axes] == [("roll", "7.22"), ("pitch", "7.21"), ("yaw", "26.91")]
    assert (N["axis.roll.lag"].text, N["axis.pitch.lag"].text) == ("195", "130") and "axis.yaw.lag" not in N
    assert ax["roll"].lag_reliable and ax["pitch"].lag_reliable and ax["yaw"].lag_ms is None and ax["yaw"].lag_note == "不可採信:在搜尋邊界"
    assert not any(a.kinematic for a in m.axes)                                              # D2:Hero 沒有任何一軸觸發『※運動學』
    assert ax["yaw"].evidence == PT.EvidenceRef("rate", "$.windows[3].axes.yaw", w3["t0"], w3["t1"])
    assert m.pending == () and m.t_base == hero.t_base
    kinds = {"armed": "armed", "mode": "mode", "steady_hover": "hover"}
    want = [(kinds[s["kind"]], s["start_s"], s["end_s"]) for s in P["segments"]["segments"] if s["kind"] in kinds]
    assert [(b.lane, b.t0, b.t1) for b in m.events] == want and len(want) >= 7
    assert {b.label for b in m.events if b.lane == "mode"} <= {"QSTABILIZE", "QHOVER", "QLOITER"}
    assert all(b.label == hero.profile.mode_name(s["detail"]["num"]) for b, s in zip([b for b in m.events if b.lane == "mode"],
                                                                                   [s for s in P["segments"]["segments"] if s["kind"] == "mode"], strict=True))
    _assert_model_provenance(m)
    # 沒有 profile:改用產物裡的 vehicle dict,得到同一張卡片(除了模式名稱的來源)
    m2 = PS.build_summary(P, (), None, hero.t_base)
    assert m2.vehicle == m.vehicle and m2.checks == m.checks and m2.headline == m.headline and m2.numbers == m.numbers


def test_124_summary_expected_outcome(l124):
    m = _build(l124)
    P = l124.products
    rows = {c.key: c for c in m.checks}
    assert [c.key for c in m.checks] == ["yaw_oscillation", "motor_spread", "limit_air", "battery_sag", "landing_gap"]
    y = rows["yaw_oscillation"]
    assert (y.status, y.label, y.value, y.note) == ("ok", "Yaw 擺動(初步)", "0/2 窗", "1 窗單頻但有桿脈衝")          # 沒有擺動旗標:單頻的那一窗有桿脈衝
    assert y.numbers == ("yaw.flagged", "yaw.total", "yaw.transient")
    mo = rows["motor_spread"]
    assert (mo.status, mo.judged, mo.value) == ("ok", False, "55 µs")
    assert (rows["limit_air"].status, rows["limit_air"].value) == ("ok", "0 段")       # 空中的 PIDR/P/Y 全在 1264.1–1270.3 的落地尾段
    assert (rows["battery_sag"].status, rows["battery_sag"].value) == ("warn", "2 段")
    N = {n.key: n for n in m.numbers}
    sags = PS.resolve_path(P["segments"], N["battery.n"].evidence.json_path)
    assert [(round(s["start_s"], 1), round(s["end_s"], 1)) for s in sags] == [(349.2, 351.0), (887.6, 889.3)]
    assert rows["battery_sag"].evidence.t0 == sags[0]["start_s"]
    lg = rows["landing_gap"]
    assert (lg.status, lg.value, lg.note) == ("warn", "6 s", "落地段內的事件不計") and N["landing.gap"].value == 6.2
    assert (lg.evidence.t0, lg.evidence.t1) == pytest.approx((1264.1, 1270.284653))
    assert N["motor.spread"].value == 55.07449250840347 and "yaw.zeta" not in N
    assert (m.verdict, m.verdict_text) == ("warn", "注意")
    assert m.headline == "落地偵測缺失:落地段 6 s" and m.headline_numbers == ("landing.gap",) and "擺動" not in m.headline
    assert m.next_steps == ("查落地偵測與降落程序", "量電池與接頭壓降", "同條件再飛一次") and m.step_numbers == ((), (), ())
    assert "hexa X" in m.vehicle and m.vehicle == l124.profile.chip_text == "多旋翼 hexa X · ArduCopter 4.6.1" and m.vehicle_kind == "copter"
    assert m.firmware == "韌體未查證" and m.scope == "2 個分析視窗 · 5:41–21:02" and m.source == "00000124.BIN"
    assert P["rate"]["windows"][1]["window_note"]                                           # LOITER #2 有落地尾巴註記 → 不當主圖
    assert (m.plot.label, m.plot.axis, m.plot.title) == ("LOITER", "roll", "Roll · LOITER · 7:49–8:09")
    assert (m.plot.t0, m.plot.t1) == pytest.approx((476.67, 496.67), abs=0.01)
    ax = {a.axis: a for a in m.axes}
    assert [(a.axis, f"{a.rmse_dps:.2f}") for a in m.axes] == [("roll", "3.38"), ("pitch", "3.10"), ("yaw", "2.50")]
    assert ax["roll"].lag_note == ax["yaw"].lag_note == "期望太小，不估" and ax["pitch"].lag_note == "" and N["axis.pitch.lag"].text == "112"
    assert m.lag_max_ms == 500.0 and m.pending == ()
    _assert_model_provenance(m)


# ================================================================ 7. 出處

def test_every_traced_number_resolves(hero, l124, synth):
    cases = [hero, l124] + list(synth.values())
    for case in cases:
        m = _build(case)
        assert m.numbers, case.key
        for n in m.numbers:
            assert n.evidence.product in case.products, (case.key, n.key)
            got = PS.traced_value(case.products, n)
            assert math.isclose(got, n.value, rel_tol=1e-9, abs_tol=0.0), (case.key, n.key, got, n.value)
            assert n.text == _fmt(n.key, n.value), (case.key, n.key, n.text, n.value)
            assert n.op in PT.TRACE_OPS and (n.op == "value" or n.scale == 1.0)
        _assert_model_provenance(m)
        assert {"scope.n", "rate.max_lag", "axis.roll.rmse"} <= {n.key for n in m.numbers}, case.key
    # 合成 QuadPlane:注入的空中 LIMIT(30–31 s 的姿態軸)與壓降(28–29 s)真的被數到
    mq = _build(synth["qp"])
    rq = {c.key: c for c in mq.checks}
    assert rq["limit_air"].status == "warn" and rq["battery_sag"].status == "warn" and mq.vehicle_kind == "quadplane"
    assert [c.key for c in _build(synth["cop"]).checks][:2] == ["yaw_oscillation", "motor_spread"]


def test_no_parameter_value_reaches_the_model(hero, l124):
    for case in (hero, l124):
        prods = copy.deepcopy(case.products)
        sentinels: list[float] = []
        counter = itertools.count(1)

        def mark() -> float:
            v = 987650.0 + 11.0 * next(counter) + 0.123
            sentinels.append(v)
            return v

        y = prods["yaw"]
        for k in y["params_used"]:
            y["params_used"][k] = mark()
        for w in y["windows"]:
            c = w.get("cascade") or {}
            for k in list((c.get("inputs") or {})):
                if isinstance(c["inputs"][k], (int, float)):
                    c["inputs"][k] = mark()
            for r in (c.get("sensitivity") or {}).get("rows", []):
                for k in ("P", "K"):
                    if k in r:
                        r[k] = mark()
        assert len(sentinels) > 10, case.key                                                 # 真的換掉了
        m = PS.build_summary(prods, (), case.profile, case.t_base)
        assert m == _build(case)                                                              # 參數值不影響模型的任何欄位
        blob = json.dumps(dataclasses.asdict(m), ensure_ascii=False)
        for v in sentinels:
            for txt in (repr(v), f"{v:.0f}", f"{v:.2f}", f"{v:.3f}"):
                assert txt not in blob, (case.key, txt)
        assert PARAM_NAME_RE.search(blob) is None, PARAM_NAME_RE.search(blob)
        for n in m.numbers:
            assert n.evidence.product not in ("params", "tuning"), n
            assert not any(w in n.evidence.json_path for w in ("params_used", "inputs", "sensitivity", "grouped", "version_check")), n
        for c in m.checks:
            assert c.evidence is None or c.evidence.product not in ("params", "tuning")


# ================================================================ 8. 不修改輸入、分析中 / 失敗 / 不適用

def test_build_summary_does_not_mutate_products(hero, l124, synth):
    for case in [hero, l124] + list(synth.values()):
        before = copy.deepcopy(case.products)
        failed, notes, pending = {"x": "ValueError: y"}, {"z": "n"}, ["rate", "balance", "yaw"]
        args = (copy.deepcopy(failed), copy.deepcopy(notes), list(pending))
        m1 = PS.build_summary(case.products, (), case.profile, case.t_base, pending=args[2], failed=args[0], notes=args[1])
        assert case.products == before and args == (failed, notes, pending), case.key
        m2 = PS.build_summary(case.products, (), case.profile, case.t_base, pending=pending, failed=failed, notes=notes)
        assert m1 == m2                                                                       # 決定性
    assert _build(hero) == _build(hero)


def test_pending_failed_and_na_paths(hero, l124):
    P, prof, tb = hero.products, hero.profile, hero.t_base
    sub = lambda *ks: {k: P[k] for k in ks}                                               # noqa: E731

    # 分析中:沒有列、結論 chip 寫『分析中』、標題列出還在跑的
    m = PS.build_summary(sub("inventory", "segments", "rate"), (), prof, tb, pending=("yaw", "balance"))
    keys = [c.key for c in m.checks]
    assert "yaw_oscillation" not in keys and "motor_spread" not in keys and m.pending == ("balance", "yaw")
    assert (m.verdict, m.verdict_text, m.headline) == ("ok", "分析中", "分析中:馬達、Yaw")
    m = PS.build_summary(sub("inventory", "segments", "rate", "balance"), (), prof, tb, pending=("rate", "balance", "yaw"), notes={"yaw": "x"})
    assert m.pending == () and m.verdict_text != "分析中"                                   # 有產物、不適用的都不是『分析中』
    assert {c.key: c.status for c in m.checks}["yaw_oscillation"] == "na"

    # rate 失敗 / 不適用 / 還在跑:主圖佔位(固定字句)、三軸是空列、沒有延遲軌刻度;失敗的原文不進模型
    msg = "ValueError: 壞掉 123.4\n\nTraceback (most recent call last):\n  File \"x.py\", line 9"
    for prods, kw, note in ((sub("inventory", "segments", "balance", "yaw"), dict(failed={"rate": msg}), "追蹤分析失敗"),
                            (P, dict(failed={"rate": msg}), "追蹤分析失敗"),                    # 失敗優先於產物
                            (sub("inventory", "segments"), dict(notes={"rate": "請用 --t0/--t1 指定 12 s"}), "追蹤分析不適用"),
                            (sub("inventory", "segments"), dict(pending=("rate",)), "追蹤分析中"),
                            ({**sub("inventory", "segments"), "rate": {"file": "x", "error": "沒有 RATE（請用 --t0/--t1 指定）", "windows": []}}, {}, "沒有可分析的區段")):
        m = PS.build_summary(prods, (), prof, tb, **kw)
        assert m.plot.note == note and (m.plot.t0, m.plot.t1, m.plot.window) == (0.0, 0.0, (0.0, 0.0)) and m.key_window is None, note
        assert [a.rmse_dps for a in m.axes] == [None, None, None] and m.lag_max_ms is None and [a.axis for a in m.axes] == list(PT.AXES)
        assert m.scope.startswith("整份 log · ") and m.scope_span == tuple(P["segments"]["time_span_s"])
        blob = json.dumps(dataclasses.asdict(m), ensure_ascii=False)
        assert "壞掉" not in blob and "Traceback" not in blob and "--t0" not in blob and "沒有 RATE" not in blob
        _assert_model_provenance(m)
        if "failed" in kw:
            assert (m.verdict, m.headline, m.verdict_text) == ("fail", "分析失敗:追蹤", "分析失敗")

    # yaw / balance 失敗或不適用:列寫固定字句、出處只開頁面;原文(含數字與命令列旗標)不進模型
    m = PS.build_summary(sub("inventory", "segments", "rate"), (), prof, tb, failed={"yaw": "KeyError: 'ringing' 42"},
                         notes={"balance": "QuadPlane 不提供(請用 --t0/--t1 指定 7 次)"})
    rows = {c.key: c for c in m.checks}
    assert (rows["yaw_oscillation"].status, rows["yaw_oscillation"].value, rows["yaw_oscillation"].note) == ("fail", "分析失敗", "")
    assert rows["yaw_oscillation"].evidence == PT.EvidenceRef("yaw", "$")
    assert (rows["motor_spread"].status, rows["motor_spread"].value, rows["motor_spread"].evidence) == ("na", "不適用", PT.EvidenceRef("balance", "$"))
    assert (m.verdict, m.headline) == ("fail", "分析失敗:Yaw")
    blob = json.dumps(dataclasses.asdict(m), ensure_ascii=False)
    assert "--t0" not in blob and "ringing' 42" not in blob and "7 次" not in blob
    _assert_model_provenance(m)

    # 產物本身帶 error:N/A 寫盤點缺的訊息(沒有缺就寫『不適用』),不搬 error 原文
    inv = copy.deepcopy(P["inventory"])
    an = inv["files"][0]["analyses"]
    an["VTOL 姿態（D）"] = {"ok": False, "missing": ["ANG（有格式但 0 筆）", "ATT"]}
    an["馬達輸出與限制（A／E）"] = {"ok": False, "missing": ["RCOU"]}
    yaw_err = {"file": "x.bin", "error": "缺 ANG：請用 --t0/--t1 指定 3 個視窗", "windows": []}
    bal_err = {"file": "x.bin", "error": "沒有 RCOU（12 個通道）", "windows": []}
    m = PS.build_summary({**sub("segments", "rate"), "inventory": inv, "yaw": yaw_err, "balance": bal_err}, (), prof, tb)
    rows = {c.key: c for c in m.checks}
    assert (rows["yaw_oscillation"].status, rows["yaw_oscillation"].value, rows["yaw_oscillation"].missing) == ("na", "缺 ANG、ATT", ("ANG", "ATT"))
    assert rows["yaw_oscillation"].evidence.json_path == '$.files[0].analyses["VTOL 姿態（D）"].missing'
    assert PS.resolve_path(inv, rows["yaw_oscillation"].evidence.json_path) == [["ANG（有格式但 0 筆）", "ATT"]]
    assert (rows["motor_spread"].value, rows["motor_spread"].missing) == ("缺 RCOU", ("RCOU",))
    m = PS.build_summary({**sub("inventory", "segments", "rate"), "yaw": yaw_err, "balance": bal_err}, (), prof, tb)
    rows = {c.key: c for c in m.checks}
    assert rows["yaw_oscillation"].value == rows["motor_spread"].value == "不適用"
    blob = json.dumps(dataclasses.asdict(m), ensure_ascii=False)
    assert "--t0" not in blob and "12 個通道" not in blob

    # yaw 全部視窗被略過 → N/A;balance 沒有加權值 → 取最長的 steady_hover(馬達頁的規則);沒有懸停視窗 → N/A
    y_skip = copy.deepcopy(P["yaw"])
    for w in y_skip["windows"]:
        w["skipped"] = "視窗太短(< 15 s)"
    b_nohw = copy.deepcopy(P["balance"])
    del b_nohw["steady_hover_weighted"]
    m = PS.build_summary({**sub("inventory", "segments", "rate"), "yaw": y_skip, "balance": b_nohw}, (), prof, tb)
    rows = {c.key: c for c in m.checks}
    assert (rows["yaw_oscillation"].status, rows["yaw_oscillation"].value) == ("na", "沒有可分析的視窗")
    i = mot_page.default_window_index(b_nohw["windows"])
    wi = b_nohw["windows"][i]
    assert wi["label"] == "steady_hover"
    assert rows["motor_spread"].value == f"{wi['imbalance_us']['spread_max_minus_min']:.0f} µs" == "268 µs"
    assert rows["motor_spread"].evidence == PT.EvidenceRef("balance", f"$.windows[{i}].imbalance_us.spread_max_minus_min", wi["t0"], wi["t1"])
    for w in b_nohw["windows"]:
        w["label"] = "VTOL 區段:X"
    m = PS.build_summary({**sub("inventory", "segments", "rate"), "balance": b_nohw}, (), prof, tb)
    assert {c.key: c.value for c in m.checks}["motor_spread"] == "沒有懸停視窗"
    # 有懸停視窗、但分析器沒給不平衡(SERVOn_FUNCTION 沒對到全部馬達 → balance 不給 imbalance_us、也就沒有加權值):N/A『算不出不平衡』,
    # 不是『沒有懸停視窗』;出處指向那個懸停視窗(原因留在馬達頁)
    b_noimb = copy.deepcopy(P["balance"])
    del b_noimb["steady_hover_weighted"]
    for w in b_noimb["windows"]:
        w.pop("imbalance_us", None)
    i = mot_page.default_window_index(b_noimb["windows"])
    assert b_noimb["windows"][i]["label"] == "steady_hover" and sum(w["label"] == "steady_hover" for w in b_noimb["windows"]) == 3
    m = PS.build_summary({**sub("inventory", "segments", "rate"), "balance": b_noimb}, (), prof, tb)
    mo = {c.key: c for c in m.checks}["motor_spread"]
    assert (mo.status, mo.value, mo.note, mo.numbers, mo.evidence) == ("na", "算不出不平衡", "", (), PT.EvidenceRef("balance", f"$.windows[{i}]"))
    assert mo.value != "沒有懸停視窗" and "motor.spread" not in {n.key for n in m.numbers}
    _assert_model_provenance(m)

    # 不支援的機型:結論 N/A、標題說不提供(不在事件切段上下判斷;分析器的能力表裡事件切段是 na)
    plane = SimpleNamespace(kind="plane", label="固定翼", supported=False, chip_text="固定翼 · ArduPlane 4.6.3", reason="固定翼:沒有多旋翼姿態控制器可調",
                            pid_msgs={}, mode_name=lambda n: f"MODE{int(n)}")
    na = {k: "固定翼:沒有多旋翼姿態控制器可調(請用 --t0/--t1)" for k in ("rate", "balance", "yaw")}
    m = PS.build_summary(sub("inventory", "segments"), (), plane, tb, notes=na)
    assert (m.verdict, m.verdict_text, m.headline) == ("na", "證據不足", "固定翼:不提供 PID 分析") and m.vehicle_kind == "plane"
    assert not {"limit_air", "battery_sag", "landing_gap"} & {c.key for c in m.checks} and m.plot.note == "追蹤分析不適用"
    assert "--t0" not in json.dumps(dataclasses.asdict(m), ensure_ascii=False)
    _assert_model_provenance(m)
    m = PS.build_summary({}, (), None, 0.0)
    assert (m.verdict, m.headline, m.scope, m.vehicle, m.firmware, m.plot.note, m.checks) == ("na", "證據不足", "—", "機型未知", "韌體未知", "沒有追蹤分析", ())

    # 額外的檢查列:接在證據列之後,總數上限 6(先丟額外的);會影響結論
    extra = [PT.Check("e1", "ok", "E1"), PT.Check("e2", "warn", "E2")]
    m = PS.build_summary(P, extra, prof, tb)
    assert [c.key for c in m.checks] == ["yaw_oscillation", "motor_spread", "limit_air", "battery_sag", "spectrum", "e1"]
    m = PS.build_summary(sub("inventory", "segments", "rate"), extra, prof, tb, pending=("balance", "yaw"))
    assert [c.key for c in m.checks][-2:] == ["e1", "e2"] and m.verdict == "warn" and m.headline == "E2"
    assert m.next_steps[-1] == "同條件再飛一次"
    m = PS.build_summary(l124.products, [PT.Check("e0", "ok", "E0")] * 3, l124.profile, l124.t_base)
    assert len(m.checks) == 6 and m.checks[-1].key == "e0"
    with pytest.raises(ValueError):                                                          # 額外列引用不存在的數字鍵:大聲失敗
        PS.build_summary(sub("inventory"), [PT.Check("e3", "ok", "E3", numbers=("nope",))], prof, tb)


def test_golden_lag3_products_mark_the_kinematic_yaw_lag():
    """D2 的『※運動學』只沿用追蹤頁的規則(``reliable and near_quarter_period``):GUI 預設(max_lag 0.5 s)的 Hero 沒有任何一軸觸發,
    CLI 的 ``rate --max-lag 3.0`` 黃金(``rate_lag3``)的 QLOITER #2 yaw 延遲可採信且接近 1/4 週期 → 這一軸標運動學;延遲軌滿刻度 = max_lag × 1000。
    也確認黃金檔(沒有 ``vehicle`` 鍵)在沒有 profile 時照樣建得出模型,只是機型未知、沒有空中 LIMIT 列(不知道 PID 訊息名稱)。"""
    P = {k: json.loads((GOLDEN / d / f"{k}.json").read_text(encoding="utf-8"))
         for k, d in (("rate", "rate_lag3"), ("segments", "segments"), ("balance", "balance"), ("yaw", "yaw"), ("inventory", "inventory"))}
    m = PS.build_summary(P, (), None, 62.189713)
    ax = {a.axis: a for a in m.axes}
    w = P["rate"]["windows"][3]
    assert w["label"] == "QLOITER #2" and w["axes"]["yaw"]["lag"]["reliable"] and w["axes"]["yaw"]["lag"]["near_quarter_period"]
    assert ax["yaw"].kinematic and not ax["roll"].kinematic and not ax["pitch"].kinematic
    assert ax["yaw"].lag_ms == w["axes"]["yaw"]["lag"]["lag_s"] * 1000.0 and ax["yaw"].lag_note == ""
    N = {n.key: n for n in m.numbers}
    assert N["axis.yaw.lag"].text == "1232" and m.lag_max_ms == 3000.0 and N["rate.max_lag"].text == "3000"
    assert m.vehicle == "機型未知" and "limit_air" not in {c.key for c in m.checks}
    for n in m.numbers:
        assert math.isclose(PS.traced_value(P, n), n.value, rel_tol=1e-9) and n.text == _fmt(n.key, n.value)
    _assert_model_provenance(m)


def test_scope_and_key_window_variants(hero):
    """範圍字句的三種形式、主圖視窗的選法(排除落地尾巴註記、同值取較前的視窗與 AXES 順序)。"""
    P, prof, tb = hero.products, hero.profile, hero.t_base
    rate = copy.deepcopy(P["rate"])
    rate["windows"][2]["label"] = "指定區間"
    m = PS.build_summary({**P, "rate": rate}, (), prof, tb)
    assert m.scope == "指定區間 · " + PS.span_text(rate["windows"][0]["t0"], rate["windows"][3]["t1"], tb) and "scope.n" in {n.key for n in m.numbers}
    _assert_model_provenance(m)
    # 最大 RMSE 的視窗有落地尾巴註記 → 改用其他視窗;全部都有註記 → 全部都算
    rate = copy.deepcopy(P["rate"])
    rate["windows"][3]["window_note"] = "落地偵測缺失"
    m = PS.build_summary({**P, "rate": rate}, (), prof, tb)
    assert (m.plot.label, m.plot.axis) == ("QSTABILIZE", "yaw")                                   # 22.47 是其餘視窗的最大
    for w in rate["windows"]:
        w["window_note"] = "x"
    assert PS.build_summary({**P, "rate": rate}, (), prof, tb).plot.label == "QLOITER #2"
    # 同值:較前的視窗、再依 roll → pitch → yaw
    rate = copy.deepcopy(P["rate"])
    for w in rate["windows"]:
        for ax in PT.AXES:
            w["axes"][ax]["tracking"]["rmse"] = 5.0
    m = PS.build_summary({**P, "rate": rate}, (), prof, tb)
    assert (m.plot.label, m.plot.axis) == ("QSTABILIZE", "roll")
    # 短視窗:主圖畫整個視窗(不足 20 s)
    rate["windows"][0]["t1"] = rate["windows"][0]["t0"] + 8.0
    m = PS.build_summary({**P, "rate": rate}, (), prof, tb)
    assert (m.plot.t0, m.plot.t1) == pytest.approx((rate["windows"][0]["t0"], rate["windows"][0]["t1"]))
    assert m.plot.t1 - m.plot.t0 <= PS.PLOT_SPAN_S


# ================================================================ 9. 事件計數列:指定區間、空中未知、沒有盤點

def _assert_numbers_resolve(products: dict, m: PT.SummaryModel) -> None:
    for n in m.numbers:
        got = PS.traced_value(products, n)
        assert math.isclose(got, n.value, rel_tol=1e-9, abs_tol=0.0), (n.key, got, n.value)
        assert n.text == _fmt(n.key, n.value), (n.key, n.text, n.value)
    _assert_model_provenance(m)


def test_custom_range_counts_only_events_in_the_range(l124):
    """『重新分析』自訂範圍(log 124,abs 520–560 s):rate / balance / yaw 在範圍內重跑,事件切段仍是整份 log 的產物。卡片的範圍字句是
    『指定區間 · 8:32–9:12』,所以空中 LIMIT、電池壓降、落地偵測缺失只算與範圍重疊的區段——兩段壓降(5:41、14:39)與落地尾段(20:56–21:02)
    都不在範圍裡,不可以出現在這張卡的列、標題、結論與下一步。只有『指定區間』才篩(預設視窗的 §3.5 結果不變,``test_124_summary_expected_outcome``)。"""
    P = {**l124.products, **l124.custom}
    assert [(w["label"], w["t0"], w["t1"]) for w in P["rate"]["windows"]] == [("指定區間", *CUSTOM_124)]
    m = PS.build_summary(P, (), l124.profile, l124.t_base)
    assert m.scope == "指定區間 · 8:32–9:12" and m.scope_span == CUSTOM_124
    rows = {c.key: c for c in m.checks}
    assert "landing_gap" not in rows
    assert (rows["battery_sag"].status, rows["battery_sag"].value, rows["battery_sag"].evidence) == ("ok", "0 段", PT.EvidenceRef("segments", "$.segments[]"))
    assert (rows["limit_air"].status, rows["limit_air"].value) == ("ok", "0 段")
    assert not m.headline.startswith(("落地偵測缺失", "電池壓降"))
    assert not {"查落地偵測與降落程序", "量電池與接頭壓降"} & set(m.next_steps)
    N = {n.key: n for n in m.numbers}
    assert "landing.gap" not in N and N["battery.n"].text == N["limit.n"].text == "0"
    _assert_numbers_resolve(P, m)
    # 同一份事件切段在整份 log 上確實有那些事件(上面的 0 是篩選的結果,不是沒有資料)
    full = {c.key: c for c in _build(l124).checks}
    assert (full["battery_sag"].value, full["landing_gap"].value) == ("2 段", "6 s")
    # 馬達輸出差:自訂範圍的 balance 只有『指定區間』視窗(不判懸停、可能停在地上)→ 不寫『沒有懸停視窗』,也不搬它的數字;證據指向那個視窗
    bw = P["balance"]["windows"]
    assert [w["label"] for w in bw] == ["指定區間"] and "steady_hover_weighted" not in P["balance"]
    mot = rows["motor_spread"]
    assert (mot.status, mot.value) == ("na", "指定區間:見馬達頁") and not mot.numbers and "motor.spread" not in N
    assert mot.evidence == PT.EvidenceRef("balance", "$.windows[0]", bw[0]["t0"], bw[0]["t1"])
    assert not any("馬達不對稱" in s for s in m.next_steps)

    # 範圍與事件重疊時照常計數(只改指定區間的範圍;數字的出處照樣解得回來)
    sags = PS.resolve_path(l124.products["segments"], "$.segments[kind=voltage_sag&detail.in_flight=是]")
    for (t0, t1), want_sag, want_gap in (((340.0, 360.0), "1 段", None), ((1250.0, 1268.0), "0 段", "6 s"), ((340.0, 1268.0), "2 段", "6 s")):
        rate = copy.deepcopy(P["rate"])
        rate["windows"][0]["t0"], rate["windows"][0]["t1"] = t0, t1
        Pq = {**P, "rate": rate}
        mq = PS.build_summary(Pq, (), l124.profile, l124.t_base)
        rq = {c.key: c for c in mq.checks}
        assert mq.scope.startswith("指定區間 · ") and mq.scope_span == (t0, t1)
        assert rq["battery_sag"].value == want_sag and rq["battery_sag"].status == ("ok" if want_sag == "0 段" else "warn"), (t0, t1)
        if want_sag != "0 段":
            assert rq["battery_sag"].evidence.t0 == sags[0]["start_s"]
        assert (rq["landing_gap"].value if "landing_gap" in rq else None) == want_gap, (t0, t1)
        assert (rq["limit_air"].status, rq["limit_air"].value) == ("ok", "0 段")             # 空中的 PIDR/P/Y 全在落地尾段,照樣不算
        _assert_numbers_resolve(Pq, mq)
    # 不是『指定區間』的視窗(預設的分析視窗):不篩,照舊算整份 log
    rate = copy.deepcopy(P["rate"])
    rate["windows"][0]["label"] = "LOITER"
    mq = PS.build_summary({**P, "rate": rate}, (), l124.profile, l124.t_base)
    rq = {c.key: c for c in mq.checks}
    assert mq.scope == "1 個分析視窗 · 8:32–9:12" and (rq["battery_sag"].value, rq["landing_gap"].value) == ("2 段", "6 s")


def _no_flight_evidence(seg: dict, text: str) -> dict:
    """沒有空中證據時的事件切段(``segments.segment``:沒有 ``flying`` 區段 → 每個異常類區段的 ``in_flight`` 都是『未知(…)』)。"""
    s = copy.deepcopy(seg)
    s["segments"] = [x for x in s["segments"] if x["kind"] != "flying"]
    for x in s["segments"]:
        if "in_flight" in x["detail"]:
            x["detail"]["in_flight"] = text
    return s


def test_unknown_in_flight_is_na_not_zero(l124, synth):
    """分析器說不出是否在空中(多旋翼沒有起飛證據『未知(沒有空中判斷證據)』、QuadPlane 缺 STAT.isFlying『未知(沒有 STAT.isFlying)』):
    空中 LIMIT 與電池壓降是 N/A『無法判斷是否在空中』(出處 = 那幾段的 ``detail.in_flight``),不是 ✓『0 段』;結論不是『未見旗標』;
    不建議『接電池監測後再記錄』(電池有記錄,缺的是空中判斷)。"""
    for case, text in ((l124, "未知（沒有空中判斷證據）"), (synth["qp"], "未知（沒有 STAT.isFlying）")):
        P = case.products
        seg_u = _no_flight_evidence(P["segments"], text)
        prods = {"inventory": P["inventory"], "segments": seg_u}
        m = PS.build_summary(prods, (), case.profile, case.t_base)
        rows = {c.key: c for c in m.checks}
        msgs = {case.profile.pid_msgs[a] for a in PT.AXES if case.profile.pid_msgs.get(a)}
        want = {"battery_sag": [i for i, x in enumerate(seg_u["segments"]) if x["kind"] == "voltage_sag"],
                "limit_air": [i for i, x in enumerate(seg_u["segments"]) if x["kind"] == "pid_limit" and x["detail"].get("message") in msgs]}
        for key, idx in want.items():
            c = rows[key]
            assert idx, (case.key, key)                                                       # 真的有這類事件
            assert (c.status, c.value, c.numbers, c.missing, c.note) == ("na", "無法判斷是否在空中", (), (), ""), (case.key, c)
            assert c.evidence == PT.EvidenceRef("segments", "$.segments[" + ",".join(map(str, idx)) + "].detail.in_flight")
            assert PS.resolve_path(seg_u, c.evidence.json_path) == [text] * len(idx)
        N = {n.key for n in m.numbers}
        assert not {"limit.n", "battery.n"} & N and "landing_gap" not in rows
        assert (m.verdict, m.verdict_text, m.headline) == ("na", "證據不足", "證據不足"), case.key
        assert "接電池監測後再記錄" not in m.next_steps
        _assert_numbers_resolve(prods, m)
        # 對照:同一份產物、分析器有空中證據時,這些事件照常判 warn(N/A 是因為『未知』,不是沒有事件)
        m0 = PS.build_summary({"inventory": P["inventory"], "segments": P["segments"]}, (), case.profile, case.t_base)
        assert {c.key: c.status for c in m0.checks}["battery_sag"] == "warn", case.key


def test_missing_inventory_is_never_judged_ok(hero):
    """沒有盤點產物時,事件計數列不知道缺不缺訊息(Hero 根本沒有 BAT):不可以判 ✓『0 段』。盤點報告失敗(CLI 的 ``run.errors``、GUI 的盤點階段錯誤)
    → 列是『分析失敗』(陀螺頻譜也是)、結論『分析失敗:盤點』;只是沒有盤點產物 → N/A『盤點未完成』。原文不進模型。"""
    P, prof, tb = hero.products, hero.profile, hero.t_base
    no_inv = {k: v for k, v in P.items() if k != "inventory"}
    m = PS.build_summary(no_inv, (), prof, tb)
    rows = {c.key: c for c in m.checks}
    for k in ("limit_air", "battery_sag"):
        assert (rows[k].status, rows[k].value, rows[k].evidence, rows[k].numbers, rows[k].missing) == ("na", "盤點未完成", PT.EvidenceRef("inventory", "$"), (), ()), k
    assert "spectrum" not in rows and not {"limit.n", "battery.n"} & {n.key for n in m.numbers}
    assert "接電池監測後再記錄" not in m.next_steps and m.verdict == "warn"                 # Yaw 擺動照樣是 warn
    _assert_numbers_resolve(no_inv, m)

    err = "ValueError: FMT 長度不符〔壞掉的格式〕"
    for prods in (no_inv, P):                                                                 # 失敗優先:產物還在也一樣
        m = PS.build_summary(prods, (), prof, tb, failed={"inventory": err})
        rows = {c.key: c for c in m.checks}
        for k in ("limit_air", "battery_sag", "spectrum"):
            assert (rows[k].status, rows[k].value, rows[k].note, rows[k].evidence) == ("fail", "分析失敗", "", PT.EvidenceRef("inventory", "$")), k
        assert [c.key for c in m.checks] == ["yaw_oscillation", "motor_spread", "limit_air", "battery_sag", "spectrum"]
        assert (m.verdict, m.verdict_text, m.headline) == ("fail", "分析失敗", "分析失敗:盤點")
        blob = json.dumps(dataclasses.asdict(m), ensure_ascii=False)
        assert "FMT" not in blob and "壞掉的格式" not in blob
        _assert_numbers_resolve(prods, m)
    # 沒有盤點、也沒有事件切段:沒有輸入就沒有這兩列(不是 N/A)
    m = PS.build_summary({k: P[k] for k in ("rate", "balance", "yaw")}, (), prof, tb)
    assert not {"limit_air", "battery_sag"} & {c.key for c in m.checks}
