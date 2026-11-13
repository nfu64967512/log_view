"""知識庫判讀的評估器 ``core/pid_advice.py`` 的測試(規劃 §3.1–§3.4、§7『評估器』;不建任何 Qt 視窗)。

* **分層**:``core/pid_advice.py`` 只用標準庫 + 相對匯入的 ``core.pid_types`` / ``core.pid_summary`` 公開名稱(AST);不在 ``ui.pid.worker`` 的匯入閉包裡;沒有連線 / 子行程入口;
* **型別**:``RuleResult`` / ``AdviceModel`` / ``VehicleGate`` 的驗證(結果與原因碼的搭配、數字鍵的參照完整性)、``dataclasses.asdict`` → JSON;
* **每個謂詞**的 flagged / no_flag / cannot_judge / pending / stage_failed 路徑(合成 dict):沒跑的分析、盤點缺訊息、``in_flight`` 未知一律不給 no_flag
  (比照 ``test_pid_summary`` 的『空中未知是 N/A 不是 0』『沒有盤點不判 ok』);指定範圍時只算重疊的區段;
* **評估流程**:``after`` 的拓撲順序、``when`` 不成立時略過(依賴還在跑 / 失敗時改給同樣的判不了)、``requires``、灰化節點、分層樹的上游旗標、中止條件格、頁頂結論;
* **機型閘門**:copter(整份不適用)、plane / heli / unknown(不顯示)、QuadPlane 的傾轉 / 尾坐 / 非四旋翼框架(只有一條『4+1 判讀不沿用』)/ 缺 PARM(初步);韌體未查證的加註;
* **真實 log**(``tests/real_logs``):第一批規則表在 Hero 上的結果等於規劃 §4『Hero 預期結果』(含 pending / 失敗路徑)、在 log 124(多旋翼)上整份不適用,
  每個數字都能用 ``traced_value`` 重算;另用一份測試內的規則表把第一批的謂詞逐一套在 Hero 產物上;第一批需要的引擎擴充(``axis_refs``、``present``、``when.verdict``);
  合成 QuadPlane / 多旋翼 log 的端到端;決定性、不修改輸入、可序列化;``load_registry`` 的快取與深拷貝。

依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import hashlib
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import logio  # noqa: E402
from core import pid_advice as PA  # noqa: E402
from core import pid_summary as PS  # noqa: E402
from core import pid_types as PT  # noqa: E402
from pid_advisor import api  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from tests.test_pid_advice_policy import untraced_digits  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QP = SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1, frame_type=1, label="QuadPlane", supported=True,
                     chip_text="QuadPlane quad X · ArduPlane 4.6.3", pid_msgs={"roll": "PIQR", "pitch": "PIQP", "yaw": "PIQY"}, mode_name=None)
KB_REF = {"file": "quadplane_tuning_rules.md", "anchor": {"kind": "heading", "text": "R1. P:D 不是唯一證據"}}
LIMIT_LABEL = "VTOL PID 各項與 LIMIT 旗標（C）"
HEAD_STOP = "建議先停在目前調參階段（不是飛行指令）"
#: 沒有中止旗標時的結論:判不了的中止條件個數(含沒有規則被評估的條件)寫國字;合成規則表只有一兩條中止規則,其餘條件那一列是空的
HEAD_NONE = {0: "未見中止旗標；首飛程序與目視結果需你確認", 1: "未見中止旗標；一個中止條件判不了，首飛程序與目視結果需你確認",
             4: "未見中止旗標；四個中止條件判不了，首飛程序與目視結果需你確認", 5: "未見中止旗標；五個中止條件判不了，首飛程序與目視結果需你確認"}


# ================================================================ 合成輸入

def _rule(pred: str, args: dict | None = None, **kw) -> dict:
    r = {"id": "ADV:t", "layer": "C", "kind": "diagnosis", "level": ["官方"], "trigger": {"pred": pred, "args": args or {}}, "kb_refs": [KB_REF],
         "text": {"title": "測試規則", "judgment": "測試判讀"}}
    r.update(kw)
    return r


def _reg(*rules: dict, nal: tuple[str, ...] = ()) -> dict:
    return {"schema": 1, "kb_note": "測試用的規則表", "not_analyzed_layers": list(nal), "tensions": [], "rules": list(rules)}


def _sum(checks=(), nums=(), scope: str = "整份 log", span=None) -> PT.SummaryModel:
    return PT.SummaryModel("v", "韌體未知", scope, (), tuple(checks), "h", "na", numbers=tuple(nums), scope_span=span)


def _eval(reg: dict, products: dict, summary=None, profile=QP, **kw) -> PA.AdviceModel:
    return PA.evaluate(reg, products, summary if summary is not None else _sum(), profile, **kw)


def _eval_card(reg: dict, products: dict, **kw) -> PA.AdviceModel:
    """讓評估器自己用 ``build_summary`` 建卡片(卡片的列、範圍都來自產物)。"""
    return PA.evaluate(reg, products, None, QP, **kw)


def _res(m: PA.AdviceModel, rid: str = "ADV:t") -> PA.RuleResult:
    return {r.rule_id: r for r in m.results}[rid]


def _oc(r: PA.RuleResult) -> tuple[str, str]:
    return r.outcome, r.reason


def _inv(missing: dict[str, list[str]] | None = None, verified: bool | None = False) -> dict:
    labels = ["模式與事件切段", "振動（A）", "估測（A）", "轉換（H）", LIMIT_LABEL, "電池與壓降（A）", "陀螺頻譜（B，需 batch sampler 或 raw IMU）"]
    an = {lab: {"ok": True, "missing": []} for lab in labels}
    for lab, m in (missing or {}).items():
        an[lab] = {"ok": False, "missing": m}
    f = {"kind": "dataflash_bin", "analyses": an}
    if verified is not None:
        f["firmware"] = {"verified": verified}
    return {"files": [f]}


def _seg(kind: str, t0: float, t1: float, inf: str | None = "是") -> dict:
    return {"kind": kind, "start_s": t0, "end_s": t1, "detail": {} if inf is None else {"in_flight": inf}}


def _segs(*segs: dict, tail: bool = False) -> dict:
    fly = {"kind": "flying", "start_s": 0.0, "end_s": 100.0, "detail": {"ground_tail_s": 6.0, "throttle_zero_from_s": 94.0} if tail else {}}
    return {"segments": [fly, *segs], "time_span_s": [0.0, 120.0]}


def _assert_traced(products: dict, m: PA.AdviceModel) -> None:
    for n in m.numbers:
        assert math.isclose(PS.traced_value(products, n), n.value, rel_tol=1e-9, abs_tol=0.0), n
    assert {k for r in m.results for k in r.numbers} <= {n.key for n in m.numbers}


def _real_case(key: str) -> SimpleNamespace:
    """真實 log(``tests/test_pid_summary._real_case`` 的同一個模式):``t_base`` 取自 GUI 的 ``logio.load_bin``;產物用同一份共用索引;索引不留在回傳值裡。"""
    ld = logio.load_bin(str(real_logs.require(key)))
    log = DataFlashLog.from_index(ld.index, ld.path)
    try:
        seg = api.run_segments(log).data
        prods = {"inventory": api.run_inventory(log).data, "segments": seg, "rate": api.run_rate(log, seg=seg).data,
                 "balance": api.run_balance(log, seg=seg).data, "yaw": api.run_yaw(log, seg=seg).data}
        prof = log.profile
    finally:
        log.close()
    return SimpleNamespace(key=key, products=prods, profile=prof, t_base=float(ld.t_base))


@pytest.fixture(scope="module")
def hero():
    return _real_case("hero")


@pytest.fixture(scope="module")
def l124():
    return _real_case("124")


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    d = tmp_path_factory.mktemp("pid_advice")
    out = {}
    for k, p in (("qp", dfsynth.make_flight(d / "qp.BIN")), ("cop", dfsynth.make_copter_flight(d / "cop.BIN")),
                 ("qp_noparm", dfsynth.make_flight(d / "qp_noparm.BIN", include={"VER", "MSG", "ARM", "MODE", "STAT", "RATE", "ATT", "RCOU", "BAT", "XKF4", "VIBE",
                                                                                   "PIQR", "PIQP", "PIQY", "PIQA", "QTUN", "IMU"}))):
        with DataFlashLog(p) as log:
            seg = api.run_segments(log).data
            prods = {"inventory": api.run_inventory(log).data, "segments": seg, "rate": api.run_rate(log, seg=seg).data,
                     "balance": api.run_balance(log, seg=seg).data, "yaw": api.run_yaw(log, seg=seg).data}
            out[k] = SimpleNamespace(key=k, products=prods, profile=log.profile, t_base=1.5)
    return out


# ================================================================ 1. 分層

def test_pid_advice_imports_only_stdlib_and_relative_core():
    """只用標準庫,專案內只相對匯入 ``.pid_types`` / ``.pid_summary`` 的公開名稱(``_overlaps`` 已加進 ``pid_summary.__all__``);沒有連線 / 子行程入口;
    不在 GUI 背景工作的匯入閉包裡(``GUI_CLOSURE_MODULES`` 不變)。"""
    src = (ROOT / "core" / "pid_advice.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    absolute: set[str] = set()
    relative: dict[str, set[str]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            absolute |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                assert n.level == 1, n.module
                relative.setdefault(str(n.module), set()).update(a.name for a in n.names)
            else:
                absolute.add((n.module or "").split(".")[0])
    assert absolute <= stdlib, sorted(absolute - stdlib)
    assert not (absolute & {"numpy", "scipy", "pid_advisor", "PyQt6", "matplotlib", "ui", "core", "cli", "subprocess", "socket", "urllib", "http"})
    assert set(relative) == {"pid_types", "pid_summary"}
    assert relative["pid_types"] <= set(PT.__all__) and relative["pid_summary"] <= set(PS.__all__), relative
    assert "_overlaps" in PS.__all__ and "_overlaps" in relative["pid_summary"]
    assert not ps.violations(src)
    assert "mavutil" not in src.lower()
    closure = ps.import_closure(ps.PID_ENTRIES + ps.GUI_ENTRIES)
    assert "core.pid_advice" not in closure and "core.pid_summary" not in closure
    assert all(hasattr(PA, n) for n in PA.__all__)
    assert set(PA.PREDICATES) == {"check_status", "seg_in_flight", "inventory_missing", "path_reference", "steps_absent", "maneuver_absent", "kinematic_lag",
                                  "firmware_unverified", "vehicle_gate", "always"}
    assert PA.OUTCOMES == ("flagged", "no_flag", "reference", "info", "cannot_judge")
    assert set(PA.REASONS) == {"missing_data", "not_analyzed", "needs_user", "needs_test", "not_applicable_vehicle", "pending", "stage_failed"}


# ================================================================ 2. 型別

def test_result_types_validate_and_serialise():
    r = PA.RuleResult("ADV:a", "C", "C", "diagnosis", "cannot_judge", "needs_test", axes=[["yaw", "no_steps"]], levels="官方")
    assert r.axes == (("yaw", "no_steps"),) and r.levels == ("官方",)
    for bad in (dict(outcome="ok"), dict(outcome="flagged", reason="pending"), dict(outcome="cannot_judge", reason=""), dict(outcome="cannot_judge", reason="x"),
                dict(evidence=["rate"]), dict(numbers=[1])):
        kw = dict(rule_id="ADV:a", layer="C", node="C", kind="diagnosis", outcome="info")
        kw.update(bad)
        with pytest.raises(ValueError):
            PA.RuleResult(**kw)
    with pytest.raises(ValueError):
        PA.VehicleGate("maybe", "", "")
    g = PA.VehicleGate("full", "完整適用（未經飛行驗證）", "", "quadplane", "fixed_lift", 1)
    n = PT.TracedNumber("ADV:a|x", "1", 1.0, PT.EvidenceRef("rate", "$.x"))
    m = PA.AdviceModel(g, [PA.RuleResult("ADV:a", "C", "C", "diagnosis", "reference", numbers=("ADV:a|x",))], numbers=[n], scope_span=[1, 2])
    assert m.scope_span == (1.0, 2.0) and m.numbers == (n,)
    d = json.loads(json.dumps(dataclasses.asdict(m), ensure_ascii=False))
    assert d["results"][0]["numbers"] == ["ADV:a|x"] and d["gate"]["mode"] == "full"
    for bad in (dict(results=[PA.RuleResult("ADV:a", "C", "C", "diagnosis", "reference", numbers=("nope",))]), dict(numbers=[n, n]),
                dict(results=[PA.RuleResult("ADV:a", "C", "C", "diagnosis", "info")] * 2), dict(gate="full"), dict(results=["x"])):
        kw = dict(gate=g)
        kw.update(bad)
        with pytest.raises(ValueError):
            PA.AdviceModel(**kw)


# ================================================================ 3. 謂詞

def _yaw_check(status: str, missing=(), judged: bool = True) -> tuple[PT.Check, tuple[PT.TracedNumber, ...]]:
    nums = (PT.TracedNumber("yaw.zeta", "0.18", 0.175, PT.EvidenceRef("yaw", "$.pooled.zeta")),) if status in ("warn", "ok") else ()
    return PT.Check("yaw_oscillation", status, "Yaw 擺動", "x", PT.EvidenceRef("yaw", "$.windows[0].ringing"), tuple(missing), "", judged,
                    tuple(n.key for n in nums)), nums


def test_check_status_paths():
    reg = _reg(_rule("check_status", {"key": "yaw_oscillation", "products": ["yaw"], "flag": ["warn"]}))
    P = {"yaw": {"pooled": {"zeta": 0.175}}}
    for status, missing, want in (("warn", (), ("flagged", "")), ("ok", (), ("no_flag", "")), ("fail", (), ("cannot_judge", "stage_failed")),
                                  ("na", ("ANG", "ATT"), ("cannot_judge", "missing_data")), ("na", (), ("cannot_judge", "missing_data"))):
        c, nums = _yaw_check(status, missing)
        m = _eval(reg, P, _sum([c], nums))
        r = _res(m)
        assert _oc(r) == want, status
        assert r.missing == tuple(missing) and r.evidence == (c.evidence,)
        if status in ("warn", "ok"):
            assert r.numbers == ("ADV:t|yaw.zeta",) and m.numbers[0].evidence == nums[0].evidence and m.numbers[0].text == "0.18"
            _assert_traced(P, m)
    # 沒有判定門檻的列 → 只當參考;warn 不在 flag 裡 → 未見旗標
    c, nums = _yaw_check("ok", judged=False)
    assert _oc(_res(_eval(reg, P, _sum([c], nums)))) == ("reference", "")
    reg_bad = _reg(_rule("check_status", {"key": "yaw_oscillation", "products": ["yaw"], "flag": ["bad"]}))
    c, nums = _yaw_check("warn")
    assert _oc(_res(_eval(reg_bad, P, _sum([c], nums)))) == ("no_flag", "")
    # N/A 而產物還在跑 / 失敗 → 分析中 / 分析失敗(不是缺資料)
    c, nums = _yaw_check("na")
    assert _oc(_res(_eval(reg, {}, _sum([c]), pending=("yaw",)))) == ("cannot_judge", "pending")
    # 列不存在:產物失敗(失敗優先於產物)/ 分析中 / 沒跑 / 產物都在
    assert _oc(_res(_eval(reg, P, failed={"yaw": "ValueError: x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}, pending=("yaw",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {}, pending=("yaw",), notes={"yaw": "不適用"}))) == ("cannot_judge", "not_analyzed")      # notes 裡的不是分析中
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")
    assert _oc(_res(_eval(reg, P))) == ("cannot_judge", "not_analyzed")
    # N/A 而產物沒跑 / 不適用 → 此工具尚無分析(不是『缺資料』卻什麼都沒列)
    c, nums = _yaw_check("na")
    assert _oc(_res(_eval(reg, {}, _sum([c]), notes={"yaw": "不適用"}))) == ("cannot_judge", "not_analyzed")
    assert _oc(_res(_eval(reg, {}, _sum([c])))) == ("cannot_judge", "not_analyzed")
    reg_lim = _reg(_rule("check_status", {"key": "limit_air", "products": ["inventory", "segments"]}))
    m = _eval_card(reg_lim, {"segments": _segs()})                                          # 盤點沒跑:卡片『盤點未完成』
    assert {c.key: c.status for c in PS.build_summary({"segments": _segs()}, (), QP).checks}["limit_air"] == "na"
    assert _oc(_res(m)) == ("cannot_judge", "not_analyzed") and _res(m).missing == ()
    reg_abs =_reg(_rule("check_status", {"key": "landing_gap", "products": ["segments"], "absent": "no_flag"}))
    assert _oc(_res(_eval(reg_abs, {"segments": _segs()}))) == ("no_flag", "")
    assert _oc(_res(_eval(reg_abs, {}, pending=("segments",)))) == ("cannot_judge", "pending")


def test_seg_in_flight_paths():
    reg = _reg(_rule("seg_in_flight", {"kinds": ["ekf_test_ratio_high", "vibe_clip_increase"]}, layer="ABORT", kind="abort", abort="顯著感測器／估測異常",
                     text={"title": "感測器或估測異常", "judgment": "分析器切段啟發式，不是知識庫門檻（不是飛行指令）"},
                     **{"trigger": {"pred": "seg_in_flight", "args": {"kinds": ["ekf_test_ratio_high", "vibe_clip_increase"]},
                                    "requires": {"inventory": ["estimator", "vibration"]}}}))
    inv = _inv()

    def run(seg, **kw):
        P = {"inventory": inv, "segments": seg}
        P.update(kw.pop("extra", {}))
        m = _eval(reg, P, **kw)
        return m, _res(m)

    seg = _segs(_seg("ekf_test_ratio_high", 10.0, 12.0), _seg("vibe_clip_increase", 50.0, 50.0, "否"))
    m, r = run(seg)
    assert _oc(r) == ("flagged", "") and r.evidence == (PT.EvidenceRef("segments", "$.segments[1]", 10.0, 12.0),)
    assert [n.text for n in m.numbers] == ["1"] and m.numbers[0].op == "count"
    _assert_traced({"segments": seg}, m)
    assert m.aborts[2].condition == "顯著感測器／估測異常" and m.aborts[2].hard == ("ADV:t",) and m.headline == "建議先停在目前調參階段（不是飛行指令）"
    # 『否』『部分』不算;落地尾段內的不算;沒有區段 → 未見旗標
    for s in (_segs(_seg("ekf_test_ratio_high", 10.0, 12.0, "否"), _seg("vibe_clip_increase", 20.0, 21.0, "部分")),
              _segs(_seg("ekf_test_ratio_high", 95.0, 97.0), tail=True), _segs()):
        m, r = run(s)
        assert _oc(r) == ("no_flag", "") and m.numbers == () and m.headline == HEAD_NONE[5]
    # 空中未知 → 缺資料(不當成 0),出處 = 那幾段的 detail.in_flight
    m, r = run(_segs(_seg("ekf_test_ratio_high", 10.0, 12.0, "未知（沒有 STAT.isFlying）")))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.evidence == (PT.EvidenceRef("segments", "$.segments[1].detail.in_flight"),)
    # requires:盤點缺訊息、又沒有旗標 → 缺資料並列出(不給未見旗標);沒有盤點 / 分析中 / 失敗
    inv_miss = _inv({"估測（A）": ["XKF4（沒有）"], "振動（A）": ["VIBE（有格式但 0 筆）"]})
    r = _res(_eval(reg, {"inventory": inv_miss, "segments": _segs()}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.missing == ("XKF4", "VIBE")
    assert r.evidence[0].json_path == '$.files[0].analyses["估測（A）"].missing'
    # 缺伴隨訊息不壓掉已找到的旗標:缺 XKF4(例:舊的 EKF2 記錄)時,空中的 VIBE.Clip 區段照樣是判讀起點
    clip = _segs(_seg("vibe_clip_increase", 30.0, 31.0))
    r = _res(_eval(reg, {"inventory": _inv({"估測（A）": ["XKF4（沒有）"]}), "segments": clip}))
    assert _oc(r) == ("flagged", "") and r.missing == () and r.evidence[0].json_path == "$.segments[1]"
    assert _oc(_res(_eval(reg, {"inventory": _inv({"估測（A）": ["XKF4（沒有）"]}), "segments": _segs()}))) == ("cannot_judge", "missing_data")
    assert _oc(_res(_eval(reg, {"segments": seg}))) == ("cannot_judge", "not_analyzed")
    assert _oc(_res(_eval(reg, {"segments": seg}, pending=("inventory",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"segments": seg, "inventory": inv}, failed={"inventory": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {"inventory": inv}, pending=("segments",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"inventory": inv, "segments": seg}, failed={"segments": "x"}))) == ("cannot_judge", "stage_failed")
    # 指定範圍:卡片的範圍是『指定區間』時只算重疊的區段(明確給的 scope 必須和卡片相同)
    assert _oc(run(seg, summary=_sum(scope="指定區間 · x", span=(11.0, 30.0)), scope=(11.0, 30.0))[1]) == ("flagged", "")
    assert _oc(run(seg, summary=_sum(scope="指定區間 · x", span=(30.0, 60.0)))[1]) == ("no_flag", "")
    assert run(seg, summary=_sum(scope="指定區間 · x", span=(30.0, 60.0)))[0].scope_span == (30.0, 60.0)
    assert _oc(run(seg, summary=_sum(scope="1 個分析視窗", span=(30.0, 60.0)))[1]) == ("flagged", "")        # 不是『指定區間』:不篩
    # 多層:第一個有命中的層決定;不要求空中的層不看 in_flight
    reg2 = _reg(_rule("seg_in_flight", {"tiers": [{"kinds": ["mode_vtol_fw_switch"], "in_flight": False, "on_hit": "cannot_judge:not_analyzed"},
                                                  {"kinds": ["qtun_trn_change"], "in_flight": False, "on_hit": "info"}]}))
    trn = _seg("qtun_trn_change", 5.0, 5.0, None)
    assert _oc(_res(_eval(reg2, {"inventory": inv, "segments": _segs(trn)}))) == ("info", "")
    assert _oc(_res(_eval(reg2, {"inventory": inv, "segments": _segs(trn, _seg("mode_vtol_fw_switch", 6.0, 6.0, None))}))) == ("cannot_judge", "not_analyzed")
    assert _oc(_res(_eval(reg2, {"inventory": inv, "segments": _segs()}))) == ("no_flag", "")


def test_inventory_missing_paths():
    reg = _reg(_rule("inventory_missing", {"ids": ["spectrum"]}, layer="B"))
    spec = "陀螺頻譜（B，需 batch sampler 或 raw IMU）"
    r = _res(_eval(reg, {"inventory": _inv({spec: ["ISBH（有格式但 0 筆）", "ISBD（有格式但 0 筆）"]})}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.missing == ("ISBH", "ISBD")
    assert _oc(_res(_eval(reg, {"inventory": _inv()}))) == ("cannot_judge", "not_analyzed")       # 有訊息 ≠ 分析了
    inv_na = _inv()
    inv_na["files"][0]["analyses"][spec] = {"ok": False, "na": True, "missing": ["ISBH"]}
    assert _oc(_res(_eval(reg, {"inventory": inv_na}))) == ("cannot_judge", "not_analyzed")        # na 的列不算缺(同卡片)
    reg_info = _reg(_rule("inventory_missing", {"ids": ["spectrum"], "present": "info"}))
    assert _oc(_res(_eval(reg_info, {"inventory": _inv()}))) == ("info", "")
    assert _oc(_res(_eval(reg, {}, pending=("inventory",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"inventory": _inv()}, failed={"inventory": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")


def test_path_reference_paths():
    vals = [{"name": "yaw_out_mean", "path": "$.steady_hover_weighted.terms.yaw_out_mean", "fmt": ".4f"},
            {"name": "ccw_minus_cw", "path": "$.steady_hover_weighted.imbalance_us.ccw_minus_cw", "fmt": ".1f"},
            {"name": "thh_pct", "path": "$.steady_hover_weighted.terms.qtun_thh_mean", "fmt": ".0f", "scale": 100}]
    reg = _reg(_rule("path_reference", {"product": "balance", "values": vals}, layer="A"))
    B = {"steady_hover_weighted": {"terms": {"yaw_out_mean": -0.08154409624189736, "qtun_thh_mean": 0.3446}, "imbalance_us": {"ccw_minus_cw": -52.61115}}}
    m = _eval(reg, {"balance": B})
    r = _res(m)
    assert _oc(r) == ("reference", "") and [m_.text for m_ in m.numbers] == ["-0.0815", "-52.6", "34"]
    assert m.numbers[2].scale == 100.0 and m.numbers[2].value == pytest.approx(34.46)
    _assert_traced({"balance": B}, m)
    B2 = copy.deepcopy(B)
    del B2["steady_hover_weighted"]["terms"]["yaw_out_mean"]
    r = _res(_eval(reg, {"balance": B2}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.evidence == (PT.EvidenceRef("balance", vals[0]["path"]),)
    B3 = copy.deepcopy(B)
    B3["steady_hover_weighted"]["terms"]["yaw_out_mean"] = True                       # bool 不是數字
    assert _oc(_res(_eval(reg, {"balance": B3}))) == ("cannot_judge", "missing_data")
    assert _oc(_res(_eval(reg, {}, pending=("balance",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"balance": B}, failed={"balance": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")


def _rate(*axes_steps: dict) -> dict:
    return {"windows": [{"label": f"W{i}", "axes": {ax: {"steps": st} for ax, st in a.items()}} for i, a in enumerate(axes_steps)]}


def test_steps_absent_paths():
    reg = _reg(_rule("steps_absent", {"axes": ["roll", "pitch", "yaw"]}))
    no = "不適用（沒有偵測到乾淨階躍）"
    r = _res(_eval(reg, {"rate": _rate({"roll": no, "pitch": no, "yaw": no}, {"roll": [], "pitch": no, "yaw": no})}))
    assert _oc(r) == ("cannot_judge", "needs_test") and r.axes == (("roll", "no_steps"), ("pitch", "no_steps"), ("yaw", "no_steps"))
    r = _res(_eval(reg, {"rate": _rate({"roll": no, "pitch": [{"overshoot": 0.1}], "yaw": no})}))
    assert _oc(r) == ("cannot_judge", "not_analyzed") and dict(r.axes)["pitch"] == "steps"             # 有階躍也不判讀過衝:絕不給未見旗標
    assert _oc(_res(_eval(reg, {"rate": {"error": "沒有 RATE", "windows": []}}))) == ("cannot_judge", "missing_data")
    assert _oc(_res(_eval(reg, {"rate": {"windows": []}}))) == ("cannot_judge", "missing_data")
    assert _oc(_res(_eval(reg, {}, pending=("rate",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"rate": _rate({"roll": no})}, failed={"rate": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")


def test_maneuver_absent_paths():
    reg = _reg(_rule("maneuver_absent", {"axes": ["roll", "pitch", "yaw"]}))
    seg = _segs(_seg("maneuver_roll", 10.0, 11.0, None), _seg("maneuver_pitch", 20.0, 21.0, None), _seg("maneuver_yaw", 30.0, 31.0, None),
                _seg("maneuver_yaw", 40.0, 41.0, None))
    m = _eval(reg, {"segments": seg})
    r = _res(m)
    assert _oc(r) == ("no_flag", "") and [n.text for n in m.numbers] == ["1", "1", "2"]
    _assert_traced({"segments": seg}, m)
    m = _eval(reg, {"segments": seg}, _sum(scope="指定區間 · x", span=(25.0, 45.0)))         # 指定範圍:roll / pitch 的操作段不在裡面
    r = _res(m)
    assert _oc(r) == ("cannot_judge", "needs_test") and r.axes == (("roll", "absent"), ("pitch", "absent"), ("yaw", "present"))
    assert [n.text for n in m.numbers] == ["0", "0", "2"] and m.numbers[0].evidence.json_path == "$.segments[]"
    _assert_traced({"segments": seg}, m)
    assert _oc(_res(_eval(reg, {}, pending=("segments",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"segments": seg}, failed={"segments": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")


def test_kinematic_lag_paths():
    reg = _reg(_rule("kinematic_lag", {"sources": ["rate", "yaw"], "axes": ["roll", "pitch", "yaw"]}))
    Y = {"windows": [{"quadrature": {"reliable": True, "matches_quarter_period": True}}, {"quadrature": {"reliable": True, "matches_quarter_period": False}},
                     {"quadrature": {"reliable": False, "matches_quarter_period": True}}, {"skipped": "太短", "quadrature": {"reliable": True, "matches_quarter_period": True}}]}
    R0 = {"windows": [{"axes": {ax: {"lag": {"reliable": True, "near_quarter_period": False}} for ax in PT.AXES}}]}
    m = _eval(reg, {"yaw": Y, "rate": R0})
    r = _res(m)
    assert _oc(r) == ("info", "") and r.axes == (("yaw", "quadrature"),) and [(n.key, n.text) for n in m.numbers] == [
        ("ADV:t|yaw.quadrature", "1"), ("ADV:t|yaw.windows", "3")]
    _assert_traced({"yaw": Y, "rate": R0}, m)
    R1 = copy.deepcopy(R0)
    R1["windows"][0]["axes"]["pitch"]["lag"]["near_quarter_period"] = True
    m = _eval(reg, {"rate": R1}, failed={"yaw": "x"})                                        # 有命中:別的來源失敗也照樣是提示
    assert _oc(_res(m)) == ("info", "") and _res(m).axes == (("pitch", "lag"),)
    _assert_traced({"rate": R1}, m)
    Yn = {"windows": [{"quadrature": {"reliable": True, "matches_quarter_period": False}}]}
    assert _oc(_res(_eval(reg, {"yaw": Yn, "rate": R0}))) == ("no_flag", "")
    assert _oc(_res(_eval(reg, {"rate": R0}, failed={"yaw": "x"}))) == ("cannot_judge", "stage_failed")           # 沒命中又有來源沒跑:不給未見旗標
    assert _oc(_res(_eval(reg, {"rate": R0}, pending=("yaw",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"rate": R0}))) == ("cannot_judge", "not_analyzed")
    assert _oc(_res(_eval(reg, {"rate": R0, "yaw": {"error": "缺 ANG", "windows": []}}))) == ("cannot_judge", "missing_data")
    reg_y = _reg(_rule("kinematic_lag", {"sources": ["yaw"]}))
    assert _oc(_res(_eval(reg_y, {"yaw": Yn}, failed={"rate": "x"}))) == ("no_flag", "")           # 只看 yaw:rate 失敗與它無關
    # 一個可分析的視窗都沒有(地面 log、沒有懸停的指定範圍):判不了,不是未見旗標(同 steps_absent、卡片的 Yaw N/A)
    for P in ({"yaw": {"windows": []}, "rate": {"windows": []}}, {"yaw": {"windows": [{"skipped": "太短"}]}, "rate": {"windows": []}},
              {"yaw": Yn, "rate": {"windows": []}}, {"yaw": {"windows": []}, "rate": R0}):
        r = _res(_eval(reg, P))
        assert _oc(r) == ("cannot_judge", "missing_data") and r.evidence[0].json_path == "$.windows", P
    assert _oc(_res(_eval(reg_y, {"yaw": {"windows": [{"skipped": "太短"}]}}))) == ("cannot_judge", "missing_data")


def test_firmware_unverified_paths():
    reg = _reg(_rule("firmware_unverified", layer="FLOW", node="top", kind="gate"),
               _rule("always", {"outcome": "info"}, id="ADV:src", level=["874611a"]), _rule("always", {"outcome": "info"}, id="ADV:off", level=["官方"]))
    m = _eval(reg, {"inventory": _inv(verified=False)})
    assert _oc(_res(m)) == ("info", "") and m.firmware_verified is False                     # 全域加註:提示,不是『判讀起點』
    assert _res(m).evidence == (PT.EvidenceRef("inventory", "$.files[0].firmware.verified"),)
    assert _res(m, "ADV:src").notes == (PA.FW_NOTE,) and _res(m, "ADV:off").notes == ()          # 只有引用 874611a 的判讀加註
    assert "▲" not in PA.to_markdown(m)                                                       # 提示,不是判讀起點的 ▲
    m = _eval(reg, {"inventory": _inv(verified=False), "rate": {"firmware_verified": True, "windows": []}})        # 與卡片同一個順序:rate 先
    assert "ADV:t" not in {r.rule_id for r in m.results} and ("ADV:t", "condition") in m.skipped   # 已查證:沒有要加註的,不出『未查證:未見旗標』
    assert m.firmware_verified is True and _res(m, "ADV:src").notes == ()
    assert _oc(_res(_eval(reg, {"inventory": _inv(verified=None)}))) == ("cannot_judge", "missing_data")
    assert _oc(_res(_eval(reg, {}, pending=("inventory",)))) == ("cannot_judge", "pending")
    assert _oc(_res(_eval(reg, {"inventory": _inv()}, failed={"inventory": "x"}))) == ("cannot_judge", "stage_failed")
    assert _oc(_res(_eval(reg, {}))) == ("cannot_judge", "not_analyzed")


def _gate_reg() -> dict:
    return _reg(_rule("vehicle_gate", id="ADV:gate", layer="FLOW", node="top", kind="gate"), _rule("always", {"outcome": "info"}, id="ADV:x"),
                _rule("always", {"outcome": "cannot_judge:not_analyzed"}, id="ADV:y"))


def test_vehicle_gate_cases():
    reg = _gate_reg()

    def prof(kind: str, layout: str = "", fc: int | None = None) -> SimpleNamespace:
        return SimpleNamespace(kind=kind, lift_layout=layout, frame_class=fc, label=kind, supported=kind in ("copter", "quadplane"), chip_text=kind,
                               pid_msgs={}, mode_name=None)

    m = _eval(reg, {}, profile=prof("quadplane", "fixed_lift", 1))
    assert (m.gate.mode, m.gate.chip, m.applicable) == ("full", "完整適用（未經飛行驗證）", True) and [r.rule_id for r in m.results] == ["ADV:gate", "ADV:x", "ADV:y"]
    assert _oc(_res(m, "ADV:gate")) == ("info", "") and m.cannot_judge_count == 1
    m = _eval(reg, {}, profile=prof("quadplane", "fixed_lift", None))                   # 缺 PARM:框架推不出來 → 初步
    assert (m.gate.mode, m.applicable) == ("prelim", True) and m.gate.chip.startswith("初步") and len(m.results) == 3
    for layout, fc in (("tilt", 1), ("tailsitter", 1), ("fixed_lift", 2), ("tailsitter", None)):
        m = _eval(reg, {}, profile=prof("quadplane", layout, fc))
        assert (m.gate.mode, m.gate.chip, m.applicable) == ("not_carried", "4+1 判讀不沿用", False), (layout, fc)
        assert [_oc(r) for r in m.results] == [("info", "")] and dict(m.skipped) == {"ADV:x": "not_carried", "ADV:y": "not_carried"}
        assert m.headline == m.gate.sentence and "摘要卡的量測仍有效" in m.gate.sentence
    m = _eval(reg, {}, profile=prof("copter", "", 2))
    assert (m.gate.mode, m.applicable) == ("not_applicable", False) and [(r.rule_id, *_oc(r)) for r in m.results] == [
        ("ADV:gate", "cannot_judge", "not_applicable_vehicle")]
    assert "摘要卡的量測仍有效" in m.gate.sentence and "不適用" in m.gate.sentence and m.headline == m.gate.sentence and m.cannot_judge_count == 1
    for kind in ("plane", "heli", "unknown", ""):
        m = _eval(reg, {}, profile=prof(kind))
        assert (m.gate.mode, m.results, m.applicable, m.headline, m.aborts[0].hard) == ("none", (), False, "", ()), kind
        assert {s for _r, s in m.skipped} == {"vehicle_none"} and "不提供知識庫判讀" in PA.to_markdown(m)
    # 沒有 profile:改用產物裡的 vehicle dict(rate / segments / yaw / balance,再來是盤點);失敗的產物不看
    vd = {"kind": "quadplane", "lift_layout": "fixed_lift", "frame_class": 1}
    assert _eval(reg, {"rate": {"vehicle": vd, "windows": []}}, profile=None).gate.mode == "full"
    assert _eval(reg, {"rate": {"vehicle": vd, "windows": []}}, profile=None, failed={"rate": "x"}).gate.mode == "none"
    assert _eval(reg, {"inventory": {"files": [{"vehicle": {**vd, "lift_layout": "tilt"}}]}}, profile=None).gate.mode == "not_carried"
    # applies_to:框架未知(初步)不擋;機型或升力配置不符就略過
    reg2 = _reg(_rule("always", {"outcome": "info"}, applies_to={"kinds": ["quadplane"], "lift_layout": ["fixed_lift"], "frame_class": [1]}),
                _rule("always", {"outcome": "info"}, id="ADV:z", applies_to={"lift_layout": ["tilt"]}))
    m = _eval(reg2, {}, profile=prof("quadplane", "fixed_lift", None))
    assert [r.rule_id for r in m.results] == ["ADV:t"] and dict(m.skipped) == {"ADV:z": "applies_to"}


def test_seg_in_flight_pid_axes_counts_only_that_axis():
    """``pid_axes``(判讀頁待決事項:只有 Yaw 受限也要灰化 C 層 Yaw):只算那幾軸的 PID 訊息的空中受限區段(卡片的空中 LIMIT 列是三軸合計);
    落地尾段、空中未知照舊;沒有命中時 PID 盤點缺訊息 → 缺資料;不知道機型的 PID 訊息名稱 → 此工具尚無分析;``pid_axes`` 只配 ``pid_limit``。"""
    reg = _reg(_rule("seg_in_flight", {"kinds": ["pid_limit"], "pid_axes": ["yaw"], "on_hit": "info"}))

    def lim(msg: str, t0: float = 10.0, inf: str = "是") -> dict:
        return {"kind": "pid_limit", "start_s": t0, "end_s": t0 + 2.0, "detail": {"in_flight": inf, "message": msg}}

    seg = _segs(lim("PIQR", 5.0), lim("PIQY", 20.0), lim("PIQY", 40.0), lim("PIQA", 60.0))
    m = _eval(reg, {"inventory": _inv(), "segments": seg})
    r = _res(m)
    assert _oc(r) == ("info", "") and r.evidence == (PT.EvidenceRef("segments", "$.segments[2,3]", 20.0, 22.0),)
    assert [n.text for n in m.numbers] == ["2"] and m.numbers[0].key == "ADV:t|segments.pid_limit"
    _assert_traced({"segments": seg}, m)
    for s in (_segs(lim("PIQR"), lim("PIQP"), lim("PIQA")), _segs(lim("PIQY", 95.0), tail=True), _segs(lim("PIQY", inf="否")), _segs()):
        assert _oc(_res(_eval(reg, {"inventory": _inv(), "segments": s}))) == ("no_flag", ""), s
    r = _res(_eval(reg, {"inventory": _inv(), "segments": _segs(lim("PIQY", inf="未知（沒有 STAT.isFlying）"))}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.evidence == (PT.EvidenceRef("segments", "$.segments[1].detail.in_flight"),)
    r = _res(_eval(reg, {"inventory": _inv({LIMIT_LABEL: ["PIQY（沒有）"]}), "segments": _segs()}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.missing == ("PIQY",)                # 沒有 PIQY 不能說『未見』
    r = _res(_eval(reg, {"inventory": _inv({LIMIT_LABEL: ["PIQR（沒有）"]}), "segments": _segs(lim("PIQY"))}))
    assert _oc(r) == ("info", "")                                                             # 找到的區段不因別軸缺訊息而消失
    no_msgs = SimpleNamespace(**{**vars(QP), "pid_msgs": {}})
    assert _oc(_res(_eval(reg, {"inventory": _inv(), "segments": seg}, profile=no_msgs))) == ("cannot_judge", "not_analyzed")
    # 沒有 profile:與摘要卡同一個取法,從產物的 vehicle.pid_msgs 拿
    seg_v = dict(seg, vehicle={"kind": "quadplane", "lift_layout": "fixed_lift", "frame_class": 1, "pid_msgs": dict(QP.pid_msgs)})
    assert _oc(_res(_eval(reg, {"inventory": _inv(), "segments": seg_v}, profile=None))) == ("info", "")
    for bad in ({"kinds": ["pid_limit", "voltage_sag"], "pid_axes": ["yaw"]}, {"kinds": ["pid_limit"], "pid_axes": ["alt"]},
                {"kinds": ["pid_limit"], "pid_axes": []}, {"tiers": [{"kinds": ["pid_limit"]}, {"kinds": ["voltage_sag"]}], "pid_axes": ["yaw"]}):
        with pytest.raises(ValueError, match="pid_axes"):
            _eval(_reg(_rule("seg_in_flight", bad)), {})


def test_yaw_limit_greys_yaw_gain_like_the_oscillation_flag():
    """規則表的 ``ADV:yaw-gain-hold`` 接法(``when`` 任一成立):Yaw 擺動旗標或只看 Yaw 的空中受限 → 灰化 C 層 Yaw;只有 Roll / Pitch 受限不灰化;
    航向受限是提示,不算判讀起點,也不擋下游各層。"""
    rules = {r["id"]: r for r in PA.load_registry()["rules"]}
    reg = _reg(*(copy.deepcopy(rules[i]) for i in ("ADV:ABORT-osc", "ADV:yaw-limit", "ADV:yaw-gain-hold")))
    c_ok, nums_ok = _yaw_check("ok")

    def run(*msgs: str) -> PA.AdviceModel:
        segs = _segs(*({"kind": "pid_limit", "start_s": 10.0 + 5 * i, "end_s": 12.0 + 5 * i, "detail": {"in_flight": "是", "message": m}}
                       for i, m in enumerate(msgs)))
        return _eval(reg, {"inventory": _inv(), "segments": segs, "yaw": {}}, _sum([c_ok], nums_ok))

    m = run("PIQY")
    L = {n.node_id: n for n in m.layers}
    assert _oc(_res(m, "ADV:yaw-limit")) == ("info", "") and _oc(_res(m, "ADV:yaw-gain-hold")) == ("info", "")
    assert L["C"].greyed == (("C.yaw", "ADV:yaw-gain-hold"),) and all(n.blocked_by == () for n in m.layers)
    assert not any(r.outcome == "flagged" for r in m.results)
    m = run("PIQR", "PIQP")
    assert _oc(_res(m, "ADV:yaw-limit")) == ("no_flag", "") and ("ADV:yaw-gain-hold", "condition") in m.skipped
    assert {n.node_id: n for n in m.layers}["C"].greyed == ()


def test_headline_counts_abort_conditions_that_cannot_be_judged():
    """判讀頁待決事項:沒有中止旗標而有中止條件判不了時,結論寫出判不了的條件個數(國字;模型文字不准有阿拉伯數字)。判不了 = 那個條件有判不了的規則,
    或沒有規則被評估;只有參考值 / 提示的條件不算判不了。"""
    kinds = {"明顯振盪": "pid_limit", "動力或結構異常": "voltage_sag", "顯著感測器／估測異常": "ekf_test_ratio_high", "不明壓降": "vibe_clip_increase",
             "反覆輸出受限": "pid_limit", "轉換行為不符預期": "voltage_sag"}

    def abort_rule(i: int, cond: str, pred: str = "seg_in_flight", args: dict | None = None) -> dict:
        return _rule(pred, args if args is not None else {"kinds": [kinds[cond]]}, id=f"ADV:a{i}", layer="ABORT", kind="abort", abort=cond,
                     text={"title": cond, "judgment": f"{cond}（不是飛行指令）"})

    P = {"inventory": _inv(), "segments": _segs()}
    clear = [abort_rule(i, c) for i, c in enumerate(PA.ABORT_CONDITIONS)]
    assert _eval(_reg(*clear), P).headline == HEAD_NONE[0]
    one = clear[:1] + [abort_rule(1, PA.ABORT_CONDITIONS[1], "always", {"outcome": "cannot_judge:not_analyzed"})] + clear[2:]
    assert _eval(_reg(*one), P).headline == HEAD_NONE[1]
    info = clear[:-1] + [abort_rule(5, PA.ABORT_CONDITIONS[5], "always", {"outcome": "info"})]
    assert _eval(_reg(*info), P).headline == HEAD_NONE[0]                                    # 只有提示的條件不算判不了
    assert _eval(_reg(*clear[:2]), P).headline == HEAD_NONE[4]                               # 沒有規則被評估的四個條件
    assert len(PA._COUNT_ZH) == len(PA.ABORT_CONDITIONS) + 1


def test_flow_when_requires_greys_layers_and_headline():
    """``after`` 的拓撲順序(與規則表順序無關)、``when``(不成立 → 略過;依賴還在跑 / 失敗 → 同樣的判不了)、``requires``、灰化、分層樹、中止條件格、頁頂結論。"""
    osc = _rule("check_status", {"key": "yaw_oscillation", "products": ["yaw"]}, id="ADV:osc", layer="ABORT", kind="abort", abort="明顯振盪",
                user_facts=["目視或聽覺有振盪"], text={"title": "明顯振盪（疑似）", "judgment": "疑似振盪（不是飛行指令）"})
    hold = _rule("always", {"outcome": "info"}, id="ADV:hold", after=["ADV:osc"], when={"any": [{"rule": "ADV:osc", "outcomes": ["flagged"]}]},
                 grey_nodes=["C.yaw"], layer="C")
    a_node = _rule("check_status", {"key": "motor_spread", "products": ["balance"]}, id="ADV:a", layer="A")
    reg = _reg(hold, a_node, osc, nal=("E", "F"))
    c, nums = _yaw_check("warn")
    cm = PT.Check("motor_spread", "warn", "馬達輸出差", "x", None)
    m = _eval(reg, {"yaw": {}, "balance": {}}, _sum([c, cm], nums))
    assert [r.rule_id for r in m.results] == ["ADV:a", "ADV:osc", "ADV:hold"]               # hold 排在它依賴的 osc 之後
    assert _oc(_res(m, "ADV:osc")) == ("flagged", "") and _res(m, "ADV:osc").notes == (PA.FLAG_NEEDS_USER,)
    assert _res(m, "ADV:hold").greys == ("C.yaw",)
    L = {n.node_id: n for n in m.layers}
    assert [n.node_id for n in m.layers] == ["A", "hover", "E-op", "B", "C", "D", "E", "F", "H", "G"]
    assert L["C"].greyed == (("C.yaw", "ADV:hold"),) and L["C"].rules == ("ADV:hold",) and L["A"].rules == ("ADV:a",)
    assert L["C"].blocked_by == ("A",) and L["hover"].blocked_by == ("A",) and L["A"].blocked_by == () and L["H"].blocked_by == ("A",)
    assert (L["E"].not_analyzed, L["F"].not_analyzed, L["C"].not_analyzed) == (True, True, False)
    cell = m.aborts[0]
    assert (cell.condition, cell.hard, cell.needs_user) == ("明顯振盪", (), ("ADV:osc",)) and m.headline == "建議先停在目前調參階段（不是飛行指令）"
    # osc 未見旗標 → hold 略過(不出結果、不灰化)
    c, nums = _yaw_check("ok")
    m = _eval(reg, {"yaw": {}, "balance": {}}, _sum([c, cm], nums))
    assert "ADV:hold" not in {r.rule_id for r in m.results} and ("ADV:hold", "condition") in m.skipped
    assert {n.node_id: n for n in m.layers}["C"].greyed == () and m.headline == HEAD_NONE[5]
    # osc 還在跑 / 失敗 → hold 同樣判不了(不默默消失);頁頂結論說還在分析 / 沒判完
    m = _eval(reg, {"balance": {}}, _sum([cm]), pending=("yaw",))
    assert _oc(_res(m, "ADV:hold")) == ("cannot_judge", "pending") and m.headline == "中止條件仍在分析中"
    m = _eval(reg, {"balance": {}, "yaw": {}}, _sum([cm]), failed={"yaw": "x"})
    assert _oc(_res(m, "ADV:hold")) == ("cannot_judge", "stage_failed") and m.headline == "部分分析失敗，中止條件沒有判完"
    # requires:產物或盤點列不符 → 判不了並列出缺的訊息,不呼叫謂詞
    req = _rule("always", {"outcome": "info"}, **{"trigger": {"pred": "always", "args": {"outcome": "info"},
                                                             "requires": {"products": ["rate"], "inventory": ["battery"]}}})
    assert _oc(_res(_eval(_reg(req), {"inventory": _inv()}))) == ("cannot_judge", "not_analyzed")
    r = _res(_eval(_reg(req), {"rate": {}, "inventory": _inv({"電池與壓降（A）": ["BAT（有格式但 0 筆）"]})}))
    assert _oc(r) == ("cannot_judge", "missing_data") and r.missing == ("BAT",)
    assert _oc(_res(_eval(_reg(req), {"rate": {}, "inventory": _inv()}))) == ("info", "")
    # 不合法的規則表:評估前就大聲失敗
    with pytest.raises(ValueError, match="白名單"):
        _eval(_reg(_rule("eval", {})), {})


def test_scope_is_single_sourced_with_the_card():
    """範圍只有一個來源(規劃 §7『指定範圍時只算重疊區段』):卡片的範圍是『指定區間』時,卡片列(``check_status``)與區段謂詞(``seg_in_flight``)看同一段;
    明確給的 ``scope`` 只核對,和卡片不同就丟 ``ValueError``(不會出現『範圍外的 LIMIT 區段撐起停下的結論』)。"""
    reg = _reg(_rule("check_status", {"key": "limit_air", "products": ["inventory", "segments"]}, id="ADV:limit", layer="ABORT", kind="abort",
                     abort="反覆輸出受限", text={"title": "反覆輸出受限", "judgment": "空中輸出受限（不是飛行指令）"}),
               _rule("seg_in_flight", {"kinds": ["ekf_test_ratio_high"]}, id="ADV:sensor", layer="ABORT", kind="abort", abort="顯著感測器／估測異常",
                     text={"title": "感測器或估測異常", "judgment": "估測異常（不是飛行指令）"}))
    lim = {"kind": "pid_limit", "start_s": 10.0, "end_s": 12.0, "detail": {"in_flight": "是", "message": "PIQY"}}
    ekf = _seg("ekf_test_ratio_high", 10.0, 12.0)
    custom = {"windows": [{"label": "指定區間", "t0": 50.0, "t1": 60.0, "axes": {}}]}
    for t0, want in ((10.0, ("flagged", "")), (52.0, ("flagged", "")), (80.0, ("no_flag", ""))):
        segs = _segs(dict(lim, start_s=t0, end_s=t0 + 2.0), dict(ekf, start_s=t0, end_s=t0 + 2.0))
        P = {"inventory": _inv(), "segments": segs, "rate": custom}
        m = _eval_card(reg, P)
        assert m.scope_span == (50.0, 60.0)
        inside = 50.0 <= t0 <= 60.0
        got = (_oc(_res(m, "ADV:limit")), _oc(_res(m, "ADV:sensor")))
        assert got == ((want if inside else ("no_flag", "")),) * 2, (t0, got)                 # 兩種規則對同一段給同樣的答案
        assert m.headline == (HEAD_STOP if inside else HEAD_NONE[4])
        assert _eval_card(reg, P, scope=(50.0, 60.0)) == m                                    # 和卡片相同的 scope:只是核對
        whole = {"inventory": _inv(), "segments": segs}                                       # 卡片是整份:兩種規則都看整份
        mw = _eval_card(reg, whole)
        assert mw.scope_span is None and {_oc(r) for r in mw.results} == {("flagged", "")}, t0
    for P, scope in (({"inventory": _inv(), "segments": _segs(), "rate": custom}, (40.0, 60.0)), ({"inventory": _inv(), "segments": _segs()}, (50.0, 60.0))):
        with pytest.raises(ValueError, match="指定區間"):
            _eval_card(reg, P, scope=scope)


def test_cannot_judge_hides_the_fired_case_judgment():
    """判不了時不說觸發時的話(§3.3 誠實語意):``judgment`` 換成 ``text.cannot``,沒有就留空(報告只印原因、缺的訊息與先查);
    只會判不了的規則(固定判不了、``steps_absent``、``present`` 是判不了的 ``maneuver_absent``)的 ``judgment`` 就是判不了時的字句,不准另給 ``cannot``。"""
    fired = "空中有輸出受限的區段，建議先停（不是飛行指令）"
    lim = _rule("check_status", {"key": "limit_air", "products": ["inventory", "segments"]}, layer="ABORT", kind="abort", abort="反覆輸出受限",
                text={"title": "反覆輸出受限", "judgment": fired, "check_first": "推力裕度"})
    for P, kw, want in (({}, {"pending": ("inventory", "segments")}, "pending"), ({"segments": _segs()}, {}, "not_analyzed"),
                        ({"inventory": _inv({LIMIT_LABEL: ["PIQY（沒有）"]}), "segments": _segs()}, {}, "missing_data"),
                        ({"inventory": _inv(), "segments": _segs()}, {"failed": {"inventory": "x"}}, "stage_failed")):
        m = _eval_card(_reg(lim), P, **kw)
        r = _res(m)
        assert _oc(r) == ("cannot_judge", want) and r.judgment == "", want
        md = PA.to_markdown(m)
        assert fired not in md and "判讀：" not in md and "先查：推力裕度" in md, want
    lim2 = copy.deepcopy(lim)
    lim2["text"]["cannot"] = "這一列沒有判完（不是飛行指令）"
    r = _res(_eval_card(_reg(lim2), {"segments": _segs()}))
    assert r.judgment == "這一列沒有判完（不是飛行指令）"
    lim_ok = _res(_eval_card(_reg(lim2), {"inventory": _inv(), "segments": _segs(dict(_seg("pid_limit", 5.0, 6.0), detail={"in_flight": "是", "message": "PIQY"}))}))
    assert _oc(lim_ok) == ("flagged", "") and lim_ok.judgment == fired
    for only in (_rule("always", {"outcome": "cannot_judge:not_analyzed"}), _rule("steps_absent", {}), _rule("maneuver_absent", {"present": "cannot_judge:needs_user"})):
        assert _res(_eval(_reg(only), {})).judgment == "測試判讀"                              # 只會判不了:judgment 就是判不了時的字句
        bad = copy.deepcopy(only)
        bad["text"]["cannot"] = "多餘"
        assert any("text.cannot" in p for p in PA.registry_problems(_reg(bad)))
    assert any("cannot 一定要寫" in p for p in PA.registry_problems(_reg(dict(lim, text={**lim["text"], "cannot": "沒判完"}))))
    assert any("text.cannot" in p for p in PA.registry_problems(_reg(dict(lim, text={**lim["text"], "cannot": ""}))))


# ================================================================ 4. 決定性、不修改輸入、可序列化、快取

def test_evaluate_is_deterministic_pure_and_serialisable(synth):
    reg = PA.load_registry()
    for case in synth.values():
        before = copy.deepcopy(case.products)
        reg0 = copy.deepcopy(reg)
        failed, notes, pending = {"x": "ValueError: y"}, {"z": "n"}, ["rate"]
        args = (copy.deepcopy(failed), copy.deepcopy(notes), list(pending))
        m1 = PA.evaluate(reg, case.products, None, case.profile, failed=args[0], notes=args[1], pending=args[2], t_base=case.t_base)
        assert case.products == before and reg == reg0 and args == (failed, notes, pending), case.key
        m2 = PA.evaluate(copy.deepcopy(reg), copy.deepcopy(case.products), None, case.profile, failed=failed, notes=notes, pending=pending)
        assert m1 == m2 and PA.to_markdown(m1) == PA.to_markdown(m2)
        d = json.loads(json.dumps(dataclasses.asdict(m1), ensure_ascii=False))
        assert d["registry_digest"] == PA.registry_digest(reg) and d["schema"] == 1
        _assert_traced(case.products, m1)
    # 給同一份輸入建的卡片 == 讓評估器自己建
    q = synth["qp"]
    s = PS.build_summary(q.products, (), q.profile, q.t_base)
    assert PA.evaluate(reg, q.products, s, q.profile) == PA.evaluate(reg, q.products, None, q.profile, t_base=q.t_base)


def test_load_registry_is_cached_copied_and_hashed():
    a, b = PA.load_registry(), PA.load_registry(PA.DEFAULT_RULES_PATH)
    assert a == b and a is not b
    a["rules"].clear()
    assert PA.load_registry()["rules"]                                                       # 呼叫端改了不影響快取
    raw = PA.DEFAULT_RULES_PATH.read_bytes()
    assert PA.registry_file_sha256() == hashlib.sha256(raw).hexdigest()
    assert PA.registry_digest(b) == PA.registry_digest(json.loads(raw.decode("utf-8")))
    dig = PA.kb_digests()
    assert set(dig) == set(PA.KB_FILES) and all(len(v) == 64 for v in dig.values())
    assert dig["quadplane_tuning_rules.md"] == hashlib.sha256((PA.KB_DIR / "quadplane_tuning_rules.md").read_bytes()).hexdigest()
    assert PA.kb_digests(files=("nope.md",)) == {}


# ================================================================ 5. 真實 Hero 與合成 log

#: 規劃 §4 第一批的 Hero(2026-10-26 架次)預期結果(依規則表順序;``after`` 不改變這個順序);``ADV:yaw-limit`` 是判讀頁待決事項後加的(Hero 空中沒有 LIMIT)
HERO_EXPECTED = (
    ("ADV:vehicle-gate", "info", ""), ("ADV:fw-unverified", "info", ""), ("ADV:ABORT-limit", "no_flag", ""),
    ("ADV:ABORT-sag", "cannot_judge", "missing_data"), ("ADV:ABORT-osc", "flagged", ""), ("ADV:yaw-limit", "no_flag", ""),
    ("ADV:yaw-gain-hold", "info", ""),
    ("ADV:R2-excl", "reference", ""), ("ADV:ABORT-sensor", "no_flag", ""), ("ADV:ABORT-power", "cannot_judge", "not_analyzed"),
    ("ADV:ABORT-transition", "info", ""), ("ADV:A-hover-ref", "reference", ""), ("ADV:R3-kinematic", "info", ""),
    ("ADV:R1-needs-step", "cannot_judge", "needs_test"), ("ADV:C-08-maneuver", "cannot_judge", "needs_user"),
    ("ADV:B-spectrum", "cannot_judge", "missing_data"), ("ADV:analyzer-heuristic", "no_flag", ""), ("ADV:R10", "info", ""),
    ("ADV:not-analyzed", "cannot_judge", "not_analyzed"), ("ADV:headline", "info", ""), ("ADV:disclaimer", "info", ""),
)


def test_hero_first_batch_expected_outcome(hero):
    """規劃 §4『Hero 預期結果』:判讀起點只有 ABORT-osc(需你確認,連帶灰化 yaw 增益);韌體未查證是全域加註(提示);R2 排除項與懸停推力只當參考
    (並列〔官方原文〕,標『條件未確認』);R3 外環運動學 3/4 窗、轉換只有 Trn 變化 → 提示;R1、C-08、頻譜、壓降(缺 BAT)、動力 → 判不了;
    感測器區段未見旗標、振動大小列在『此工具尚無分析』;空中 LIMIT(含只看 Yaw 的航向輸出受限)未見旗標,逐軸受限佔比三軸相同、只當參考(不依 yaw 排序)。"""
    P = hero.products
    reg = PA.load_registry()
    m = PA.evaluate(reg, P, None, hero.profile, t_base=hero.t_base)
    assert (m.gate.mode, m.gate.kind, m.gate.lift_layout, m.gate.frame_class, m.applicable) == ("full", "quadplane", "fixed_lift", 1, True)
    assert tuple((r.rule_id, *_oc(r)) for r in m.results) == HERO_EXPECTED and m.skipped == ()
    assert [r["id"] for r in reg["rules"]] == [e[0] for e in HERO_EXPECTED]                 # 第一批 20 條 + ADV:yaw-limit
    card = PS.build_summary(P, (), hero.profile, hero.t_base)
    rows = {c.key: c for c in card.checks}
    N = {n.key: n for n in m.numbers}
    # 中止類:與卡片同一列、同一個出處
    osc = _res(m, "ADV:ABORT-osc")
    assert osc.evidence == (rows["yaw_oscillation"].evidence,) and osc.notes == (PA.FLAG_NEEDS_USER,) and osc.amber is False
    assert [N[k].text for k in osc.numbers] == ["0.18", "4", "4"] and N["ADV:ABORT-osc|yaw.zeta"].value == P["yaw"]["pooled"]["zeta"]
    lim = _res(m, "ADV:ABORT-limit")
    assert lim.evidence == (rows["limit_air"].evidence,) and N["ADV:ABORT-limit|limit.n"].text == "0"
    pct = [N[f"ADV:ABORT-limit|limit_pct.{ax}"] for ax in PT.AXES]
    assert [n.text for n in pct] == ["5.5", "5.5", "5.5"] and len({n.value for n in pct}) == 1           # 三軸相同:不能讀成『yaw 最先受限』
    assert [n.evidence.json_path for n in pct] == [f"{a.evidence.json_path}.pid.limit_frac" for a in card.axes]   # 與卡片的主圖視窗同一個
    assert PA.FW_NOTE in lim.notes and "沒有依軸排序" in lim.check_first
    sag = _res(m, "ADV:ABORT-sag")
    assert sag.missing == ("BAT",) and sag.evidence == (rows["battery_sag"].evidence,)
    assert sag.judgment == "" and sag.do_not.startswith("有壓降時")                          # 判不了:不說『空中有電池壓降的區段』
    assert _res(m, "ADV:ABORT-sensor").numbers == () and _res(m, "ADV:ABORT-sensor").analyzer_refs == ("segments.SegmentConfig",)
    trn = _res(m, "ADV:ABORT-transition")
    assert N["ADV:ABORT-transition|segments.qtun_trn_change"].text == "3" and all(s["kind"] == "qtun_trn_change"
                                                                   for s in PS.resolve_path(P["segments"], trn.evidence[0].json_path))
    # 連帶:yaw 增益灰化、R2 排除項(不由馬達輸出差觸發,只在 ABORT-osc 旗標成立時)
    assert _res(m, "ADV:yaw-gain-hold").greys == ("C.yaw",)
    ylim = _res(m, "ADV:yaw-limit")
    assert ylim.numbers == () and ylim.node == "C" and PA.FW_NOTE in ylim.notes and ylim.amber is False
    r2 = _res(m, "ADV:R2-excl")
    assert (N["ADV:R2-excl|yaw_out_mean"].text, N["ADV:R2-excl|ccw_minus_cw"].text) == ("-0.0815", "-52.6")
    assert r2.threshold == ("無風、無桿量懸停時 `RATE.YOut` 長期大於 0.1", "TP#step-8-yaw-bias", PA.THRESHOLD_LABEL)
    assert r2.user_facts == ("無風", "無桿量") and PA.THRESHOLD_LABEL in r2.notes and PA.FLAG_NEEDS_USER not in r2.notes
    hov = _res(m, "ADV:A-hover-ref")
    assert N["ADV:A-hover-ref|thh_mean"].text == "0.34" and hov.threshold[:2] == ("約 0.3–0.6", "TP#step-7-test-qhover")
    assert (N["ADV:R3-kinematic|yaw.quadrature"].text, N["ADV:R3-kinematic|yaw.windows"].text) == ("3", "4")
    assert _res(m, "ADV:R3-kinematic").axes == (("yaw", "quadrature"),)
    assert _res(m, "ADV:R1-needs-step").axes == (("roll", "no_steps"), ("pitch", "no_steps"), ("yaw", "no_steps"))
    assert _res(m, "ADV:C-08-maneuver").axes == (("roll", "present"), ("pitch", "present"), ("yaw", "present"))
    assert [N[f"ADV:C-08-maneuver|maneuver.{ax}"].text for ax in PT.AXES] == ["7", "14", "17"]
    assert _res(m, "ADV:B-spectrum").missing == ("ISBH", "ISBD")
    assert "振動大小" in _res(m, "ADV:not-analyzed").judgment and _res(m, "ADV:not-analyzed").title == "振動大小、估測品質與其餘各層"
    assert _res(m, "ADV:analyzer-heuristic").kb_refs == () and _res(m, "ADV:analyzer-heuristic").analyzer_refs == ("windows.tail_note",)
    assert _res(m, "ADV:vehicle-gate").amber is True and _res(m, "ADV:disclaimer").amber is True        # 〔工程〕:琥珀標記
    # 分層樹、中止條件格、頁頂
    L = {n.node_id: n for n in m.layers}
    assert L["C"].greyed == (("C.yaw", "ADV:yaw-gain-hold"),) and all(n.blocked_by == () for n in m.layers)
    assert L["A"].rules == ("ADV:R2-excl", "ADV:A-hover-ref") and L["B"].rules == ("ADV:B-spectrum",)
    assert L["C"].rules == ("ADV:yaw-limit", "ADV:yaw-gain-hold", "ADV:R3-kinematic", "ADV:R1-needs-step", "ADV:C-08-maneuver")
    assert [n.node_id for n in m.layers if n.not_analyzed] == ["E", "F", "H", "G"]
    assert {c.condition: (c.hard, c.needs_user, c.soft, c.cannot, c.clear) for c in m.aborts} == {
        "明顯振盪": ((), ("ADV:ABORT-osc",), (), (), ()), "動力或結構異常": ((), (), (), ("ADV:ABORT-power",), ()),
        "顯著感測器／估測異常": ((), (), (), (), ("ADV:ABORT-sensor",)), "不明壓降": ((), (), (), ("ADV:ABORT-sag",), ()),
        "反覆輸出受限": ((), (), (), (), ("ADV:ABORT-limit",)), "轉換行為不符預期": ((), (), ("ADV:ABORT-transition",), (), ())}
    assert [r.rule_id for r in m.results if r.outcome == "flagged"] == ["ADV:ABORT-osc"]       # 判讀起點只有一條
    assert m.firmware_verified is False and m.headline == "建議先停在目前調參階段（不是飛行指令）" and m.cannot_judge_count == 6
    assert m.pending == () and m.scope_span is None and m.tensions == ()
    _assert_traced(P, m)
    md = PA.to_markdown(m)
    for s in ("## 判讀", "▲ **明顯振盪（疑似）**", "判不了（6 條）", PA.FW_NOTE, "**感測器或估測異常**：未見旗標",
              "〔官方原文〕無風、無桿量懸停時 `RATE.YOut` 長期大於 0.1（TP#step-8-yaw-bias）：條件未確認，不是本專案判準",
              "- 免責：知識庫沒有任何一條經模擬或實機飛行驗證", "| 明顯振盪 | — | — | ADV:ABORT-osc | — | — |",
              "| 反覆輸出受限 | — | — | — | — | ADV:ABORT-limit |", "分析器 windows.tail_note", "**韌體版本未查證**：提示", "高度軸的輸出受限不計入這一列"):
        assert s in md, s
    assert md.count("▲") == 1 and md.count("●") == 0 and not any(w in md for w in ("正常", "通過", "健康", "安全", "可以繼續"))
    assert not [x for x in PA.PARAM_NAME_RE.findall(md) if x not in PA._LOG_NAME_WHITELIST]
    assert untraced_digits(md, m) == []                                                      # 真實 log 的 Markdown:每個數字都追得到出處
    rules = {r["id"]: r for r in reg["rules"]}
    cj = md.split("### 判不了", 1)[1]
    assert rules["ADV:ABORT-sag"]["text"]["judgment"] not in md and rules["ADV:B-spectrum"]["text"]["judgment"] not in md   # 判不了區不搬觸發時的字句
    assert rules["ADV:B-spectrum"]["text"]["cannot"] in cj and rules["ADV:ABORT-power"]["text"]["judgment"] in cj      # 只會判不了的規則照印
    json.dumps(dataclasses.asdict(m), ensure_ascii=False)


def test_hero_first_batch_pending_and_failed(hero):
    """還在跑 / 失敗的分析:依賴它的規則同樣判不了(不默默消失、不給未見旗標);頁頂結論說還在分析。"""
    P = hero.products
    reg = PA.load_registry()
    noyaw = {k: v for k, v in P.items() if k != "yaw"}
    m = PA.evaluate(reg, noyaw, None, hero.profile, pending=("yaw",), t_base=hero.t_base)
    got = {r.rule_id: _oc(r) for r in m.results}
    for rid in ("ADV:ABORT-osc", "ADV:yaw-gain-hold", "ADV:R2-excl", "ADV:R3-kinematic"):
        assert got[rid] == ("cannot_judge", "pending"), rid
    assert m.headline == "中止條件仍在分析中" and m.pending == ("yaw",) and {n.node_id: n for n in m.layers}["C"].greyed == ()
    assert _res(m, "ADV:ABORT-osc").judgment == "" and "單一頻率的擺動旗標" not in PA.to_markdown(m)      # 還在分析:不說『有擺動旗標』
    m = PA.evaluate(reg, P, None, hero.profile, failed={"rate": "ValueError: x"}, t_base=hero.t_base)
    got = {r.rule_id: _oc(r) for r in m.results}
    assert got["ADV:R1-needs-step"] == ("cannot_judge", "stage_failed") and got["ADV:ABORT-osc"] == ("flagged", "")
    assert got["ADV:R3-kinematic"] == ("info", "")                                           # yaw 有命中:rate 失敗不影響
    assert not [k for k in (n.key for n in m.numbers) if "limit_pct" in k]                   # 失敗的產物不拿來當參考值
    _assert_traced(P, m)


def test_124_copter_whole_advice_not_applicable(l124):
    """規劃 §4『log 124』:多旋翼整份不適用,只有機型一條(判不了 / 機型不適用);摘要卡照常顯示它的電池壓降 warn 與落地偵測缺失,
    判讀寫清楚『卡片的量測仍有效,知識庫判讀不適用』,兩邊不矛盾。"""
    P = l124.products
    reg = PA.load_registry()
    m = PA.evaluate(reg, P, None, l124.profile, t_base=l124.t_base)
    assert (m.gate.mode, m.gate.kind, m.applicable) == ("not_applicable", "copter", False)
    assert [(r.rule_id, *_oc(r)) for r in m.results] == [("ADV:vehicle-gate", "cannot_judge", "not_applicable_vehicle")]
    assert [r for r, _s in m.skipped] == [r["id"] for r in reg["rules"][1:]] and {s for _r, s in m.skipped} == {"not_applicable"}
    assert m.headline == m.gate.sentence == "多旋翼記錄：摘要卡的量測仍有效，知識庫判讀不適用" and m.cannot_judge_count == 1
    assert m.numbers == () and all(c.hard == c.needs_user == c.soft == c.cannot == () for c in m.aborts)
    assert all(n.rules == () and n.greyed == () for n in m.layers)
    rows = {c.key: c for c in PS.build_summary(P, (), l124.profile, l124.t_base).checks}
    assert (rows["battery_sag"].status, rows["landing_gap"].status) == ("warn", "warn")      # 卡片的量測照常
    md = PA.to_markdown(m)
    assert "摘要卡的量測仍有效" in md and "判不了（1 條）" in md and "▲" not in md and "●" not in md
    assert PA.FW_NOTE not in md and "### 中止條件" not in md and "### 判讀全文" not in md
    json.dumps(dataclasses.asdict(m), ensure_ascii=False)


def test_first_batch_engine_extensions():
    """第一批規則需要的三個小擴充:``check_status`` 的 ``axis_refs``(卡片逐軸列出處視窗的參考值,不影響結果)、``maneuver_absent`` 的 ``present``、
    ``when`` 的卡片結論條件(``verdict``)。"""
    # axis_refs:跟著卡片的逐軸列出處;解不出的軸不列;列 N/A 時不附
    rate = {"windows": [{"axes": {ax: {"pid": {"limit_frac": f}} for ax, f in zip(PT.AXES, (0.1, 0.2, None))}}]}
    axes = tuple(PT.AxisRow(ax, evidence=PT.EvidenceRef("rate", f"$.windows[0].axes.{ax}")) for ax in PT.AXES)
    chk = PT.Check("limit_air", "warn", "空中 LIMIT", "x", PT.EvidenceRef("segments", "$.segments[1]"))
    summ = PT.SummaryModel("v", "f", "整份 log", axes, (chk,), "h", "warn")
    reg = _reg(_rule("check_status", {"key": "limit_air", "products": ["inventory", "segments"],
                                      "axis_refs": [{"name": "limit_pct", "field": "pid.limit_frac", "fmt": ".1f", "scale": 100}]}))
    m = _eval(reg, {"rate": rate}, summ)
    assert _oc(_res(m)) == ("flagged", "") and [(n.key, n.text) for n in m.numbers] == [("ADV:t|limit_pct.roll", "10.0"), ("ADV:t|limit_pct.pitch", "20.0")]
    _assert_traced({"rate": rate}, m)
    assert _eval(reg, {"rate": rate}, summ, failed={"rate": "x"}).numbers == ()
    summ_na = PT.SummaryModel("v", "f", "整份 log", axes, (PT.Check("limit_air", "na", "空中 LIMIT", "缺 PIQR", None, ("PIQR",)),), "h", "na")
    assert _oc(_res(m := _eval(reg, {"rate": rate}, summ_na))) == ("cannot_judge", "missing_data") and m.numbers == ()
    for bad in ([{"name": "x", "field": "a b", "fmt": ".1f"}], [{"name": "x", "field": "a", "fmt": "%d"}], [{"name": "x", "fmt": ".1f"}],
                [{"name": "X!", "field": "a", "fmt": ".1f"}], [{"name": "x", "field": "a", "fmt": ".1f", "scale": 0}], {"name": "x"}):
        assert PA.registry_problems(_reg(_rule("check_status", {"key": "k", "axis_refs": bad}))), bad
    # maneuver_absent 的 present:每軸都有操作段時的結果(不能是旗標)
    seg = _segs(*(_seg(f"maneuver_{ax}", 10.0, 11.0, None) for ax in PT.AXES))
    r = _res(_eval(_reg(_rule("maneuver_absent", {"present": "cannot_judge:needs_user"})), {"segments": seg}))
    assert _oc(r) == ("cannot_judge", "needs_user") and dict(r.axes) == {ax: "present" for ax in PT.AXES}
    assert _oc(_res(_eval(_reg(_rule("maneuver_absent", {"present": "cannot_judge:needs_user"})), {"segments": _segs()}))) == ("cannot_judge", "needs_test")
    for bad in ("flagged", "cannot_judge:maybe", "ok"):
        assert PA.registry_problems(_reg(_rule("maneuver_absent", {"present": bad}))), bad
    # when.verdict:卡片結論在清單裡才評估,否則略過
    r10 = _rule("always", {"outcome": "info"}, when={"any": [{"verdict": ["warn", "bad"]}]})
    assert PA.registry_problems(_reg(r10)) == []
    assert _oc(_res(_eval(_reg(r10), {}, PT.SummaryModel("v", "f", "整份 log", (), (), "h", "warn")))) == ("info", "")
    m = _eval(_reg(r10), {}, PT.SummaryModel("v", "f", "整份 log", (), (), "h", "ok"))
    assert m.results == () and m.skipped == (("ADV:t", "condition"),)
    for bad in ({"any": [{"verdict": []}]}, {"any": [{"verdict": ["maybe"]}]}, {"any": [{"verdict": ["warn"], "rule": "ADV:x"}]}):
        assert PA.registry_problems(_reg(_rule("always", {"outcome": "info"}, when=bad))), bad


def test_hero_first_batch_predicates_match_plan(hero):
    """第一批規劃(§4)的謂詞套在 Hero 產物上(測試內的規則表;規則文字與錨點由規則表本身負責):空中 LIMIT 未見旗標(唯一的空中 LIMIT 是高度)、電池壓降缺 BAT、
    感測器區段未見旗標、頻譜缺 ISBH / ISBD、轉換只有 Trn 變化 → 提示、外環運動學 3/4 窗、R2 的參考值(yaw 輸出均值、ccw−cw)、懸停推力參考值、每軸都有操作段。"""
    P = hero.products
    R = [_rule("check_status", {"key": "limit_air", "products": ["inventory", "segments"]}, id="ADV:limit"),
         _rule("check_status", {"key": "battery_sag", "products": ["inventory", "segments"]}, id="ADV:sag"),
         _rule("seg_in_flight", {"kinds": ["ekf_test_ratio_high", "vibe_clip_increase"]}, id="ADV:sensor"),
         _rule("check_status", {"key": "spectrum", "products": ["inventory"]}, id="ADV:spec"),
         _rule("seg_in_flight", {"tiers": [{"kinds": ["mode_vtol_fw_switch"], "in_flight": False, "on_hit": "cannot_judge:not_analyzed"},
                                           {"kinds": ["qtun_trn_change"], "in_flight": False, "on_hit": "info"}]}, id="ADV:trn"),
         _rule("kinematic_lag", {}, id="ADV:r3"),
         _rule("path_reference", {"product": "balance", "values": [
             {"name": "yaw_out_mean", "path": "$.steady_hover_weighted.terms.yaw_out_mean", "fmt": ".4f"},
             {"name": "ccw_minus_cw", "path": "$.steady_hover_weighted.imbalance_us.ccw_minus_cw", "fmt": ".1f"}]}, id="ADV:r2"),
         _rule("path_reference", {"product": "balance", "values": [{"name": "thh", "path": "$.steady_hover_weighted.terms.qtun_thh_mean", "fmt": ".2f"}]},
               id="ADV:hover"),
         _rule("maneuver_absent", {}, id="ADV:c08"),
         _rule("inventory_missing", {"ids": ["vibration"]}, id="ADV:vibe-size")]
    m = PA.evaluate(_reg(*R), P, None, hero.profile, t_base=hero.t_base)
    got = {r.rule_id: _oc(r) for r in m.results}
    assert got == {"ADV:limit": ("no_flag", ""), "ADV:sag": ("cannot_judge", "missing_data"), "ADV:sensor": ("no_flag", ""),
                   "ADV:spec": ("cannot_judge", "missing_data"), "ADV:trn": ("info", ""), "ADV:r3": ("info", ""), "ADV:r2": ("reference", ""),
                   "ADV:hover": ("reference", ""), "ADV:c08": ("no_flag", ""), "ADV:vibe-size": ("cannot_judge", "not_analyzed")}
    assert _res(m, "ADV:sag").missing == ("BAT",) and _res(m, "ADV:spec").missing == ("ISBH", "ISBD")
    N = {n.key: n.text for n in m.numbers}
    assert (N["ADV:r3|yaw.quadrature"], N["ADV:r3|yaw.windows"]) == ("3", "4") and _res(m, "ADV:r3").axes == (("yaw", "quadrature"),)
    assert (N["ADV:r2|yaw_out_mean"], N["ADV:r2|ccw_minus_cw"], N["ADV:hover|thh"]) == ("-0.0815", "-52.6", "0.34")
    assert N["ADV:trn|segments.qtun_trn_change"] == "3"
    _assert_traced(P, m)


def test_synthetic_quadplane_and_copter_logs(synth):
    reg = PA.load_registry()
    q = synth["qp"]
    m = PA.evaluate(reg, q.products, None, q.profile)
    assert m.gate.mode == "full" and m.firmware_verified is True and len(m.results) + len(m.skipped) == len(reg["rules"])
    assert {s for _r, s in m.skipped} <= {"condition"}                                       # 只有 when 不成立的規則略過
    # 合成 QuadPlane 的 EKF / VIBE.Clip 區段在空中:感測器規則判讀起點、範圍外就沒有
    sensor = _reg(_rule("seg_in_flight", {"kinds": ["ekf_test_ratio_high", "vibe_clip_increase"]}, layer="ABORT", kind="abort", abort="顯著感測器／估測異常",
                        text={"title": "感測器或估測異常", "judgment": "分析器切段啟發式（不是飛行指令）"}))
    segs = q.products["segments"]["segments"]
    hits = [s for s in segs if s["kind"] in ("ekf_test_ratio_high", "vibe_clip_increase") and s["detail"].get("in_flight") == "是"]
    ms = PA.evaluate(sensor, q.products, None, q.profile)
    assert hits and _oc(_res(ms)) == ("flagged", "") and ms.numbers[0].value == len(hits)
    _assert_traced(q.products, ms)
    # 多旋翼:整份不適用,只有一條
    c = synth["cop"]
    mc = PA.evaluate(reg, c.products, None, c.profile)
    assert (mc.gate.mode, mc.applicable, [(r.rule_id, *_oc(r)) for r in mc.results]) == (
        "not_applicable", False, [("ADV:vehicle-gate", "cannot_judge", "not_applicable_vehicle")])
    assert "摘要卡的量測仍有效" in PA.to_markdown(mc)
    # 缺 PARM 的 QuadPlane:框架推不出來 → 初步
    n = synth["qp_noparm"]
    assert n.profile.kind == "quadplane" and n.profile.frame_class is None and n.profile.lift_layout == "fixed_lift"
    assert PA.evaluate(reg, n.products, None, n.profile).gate.mode == "prelim"
