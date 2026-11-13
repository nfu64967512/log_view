"""知識庫判讀規則表 ``pid_advisor/data/advice_rules.json`` 的結構與錨點一致性(規劃 §3.2、§7『規則表』;待決 7、9)。

* **結構**:頂層欄位(``schema`` / ``kb_note`` / ``not_analyzed_layers`` / ``tensions`` 掛點 / ``rules``)、每條規則的允許集合(layer / kind / level / node)、
  id 唯一且帶命名空間 ``ADV:``(和知識庫 ID 分開)、謂詞在白名單內(不 eval)、``after`` 無環且不引用不存在的規則、``when`` 只引用 ``after`` 裡的規則;
* **錨點一致性**:讀**目前的**知識檔,逐條比對 ``kb_refs``(標題 / 表格首格 / 粗體 ID / 條列子字串,不存行號)、``external_refs`` 的代號與時間戳、門檻原文、
  分析器出處;故意改壞一個錨點(合成)要被抓到——改知識庫標題或 ID 的人要在同一個變更裡更新規則表(待決 9),這條測試就是閘門;
* ``ADVICE_INVENTORY_IDS`` 是 ``pid_advisor.api.ANALYSIS_ID`` 的子集(測試可以匯入 pid_advisor,core 不行)。

只讀檔,不寫入工作樹。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import pid_advice as PA  # noqa: E402
from core import pid_summary as PS  # noqa: E402
from pid_advisor import api  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "pid_advisor" / "data" / "advice_rules.json"
KB_REF = {"file": "quadplane_tuning_rules.md", "anchor": {"kind": "heading", "text": "R2. I 不能掩蓋機械問題"}}
#: 外部代號的命名空間 → 要在哪個知識檔裡找得到那個代號
_NS_FILE = {"OFF": "official_docs_notes.md", "EXP": "experience_table.md", "VID": "video_notes.md"}


def _kb() -> dict[str, str]:
    return {f: (PA.KB_DIR / f).read_text(encoding="utf-8") for f in PA.KB_FILES}


def anchor_problems(reg: dict, kb: dict[str, str]) -> list[str]:
    """規則表對知識檔的出處問題(空 = 一致)。``kb`` = 檔名 → 內容(測試傳入目前的知識檔,或改壞的合成內容)。"""
    out: list[str] = []
    every = "\n".join(kb.values())
    for r in reg["rules"]:
        rid = r["id"]
        for ref in r.get("kb_refs", []):
            a = ref["anchor"]
            if not PA.find_anchor(kb.get(ref["file"], ""), a["kind"], a["text"]):
                out.append(f"{rid}:{ref['file']} 找不到 {a['kind']}「{a['text']}」")
        for e in r.get("external_refs", []):
            if "code" in e:
                ns, _sep, tok = e["code"].partition(":")
                if ns in _NS_FILE:
                    if not re.search(rf"(?<![A-Za-z0-9-]){re.escape(tok)}(?![0-9])", kb.get(_NS_FILE[ns], "")):
                        out.append(f"{rid}:{_NS_FILE[ns]} 找不到 {e['code']}")
                elif e["code"] not in every:
                    out.append(f"{rid}:知識檔找不到錨點代號 {e['code']}")
            elif f"{e['video']} {e['t']}" not in every:
                out.append(f"{rid}:知識檔找不到影片條目與時間戳 {e['video']} {e['t']}")
        th = r.get("threshold")
        if th is not None and th["text"] not in kb.get(th["kb_file"], ""):
            out.append(f"{rid}:{th['kb_file']} 找不到門檻原文「{th['text']}」")
        for a in r.get("analyzer_refs", []):
            mod, name = a.split(".", 1)
            p = ROOT / "pid_advisor" / f"{mod}.py"
            if not p.is_file() or not re.search(rf"\b{re.escape(name)}\b", p.read_text(encoding="utf-8")):
                out.append(f"{rid}:分析器 pid_advisor/{mod}.py 找不到 {name}")
    return out


def _rule(rid: str = "ADV:t", **kw) -> dict:
    r = {"id": rid, "layer": "A", "kind": "diagnosis", "level": ["官方"], "trigger": {"pred": "always", "args": {"outcome": "info"}}, "kb_refs": [KB_REF],
         "text": {"title": "測試規則", "judgment": "測試判讀"}}
    r.update(kw)
    return r


def _reg(*rules: dict) -> dict:
    return {"schema": 1, "kb_note": "測試", "not_analyzed_layers": [], "tensions": [], "rules": list(rules)}


# ================================================================ 1. 結構

def test_seed_registry_is_valid():
    raw = json.loads(RULES.read_text(encoding="utf-8"))
    assert PA.registry_problems(raw) == [] and PA.load_registry() == raw
    PA.validate_registry(raw)
    assert list(raw) == ["schema", "kb_note", "not_analyzed_layers", "tensions", "rules"] and raw["schema"] == PA.SCHEMA_VERSION == 1
    assert raw["tensions"] == []                                                              # 官方與影片的張力:第一批只留掛點(待決 7)
    assert set(raw["not_analyzed_layers"]) <= {n[0] for n in PA.NODES}
    assert "同一個變更" in raw["kb_note"] and len(raw["rules"]) >= 3
    preds = {r["trigger"]["pred"] for r in raw["rules"]}
    assert preds <= set(PA.PREDICATES) and {"vehicle_gate", "check_status"} <= preds
    for r in raw["rules"]:
        assert r["layer"] in PA.LAYERS and r["kind"] in PA.KINDS and set(r["level"]) <= set(PA.LEVELS)
        assert r.get("kb_refs") or r.get("analyzer_refs")
        if r["kind"] == "abort":
            assert r["abort"] in PA.ABORT_CONDITIONS


def test_rule_ids_are_unique_and_namespaced():
    reg = PA.load_registry()
    ids = [r["id"] for r in reg["rules"]]
    assert len(ids) == len(set(ids)) and all(i.startswith("ADV:") for i in ids)
    for bad_id in ("R2", "C-08", "ADV:", "adv:R2", "ADV:R2 excl", "ADV:-x", 3):
        assert any("命名空間" in p for p in PA.registry_problems(_reg(_rule(bad_id)))), bad_id
    assert any("重複" in p for p in PA.registry_problems(_reg(_rule("ADV:a"), _rule("ADV:a"))))


def test_predicates_are_a_whitelist():
    assert set(PA._PRED_ARGS) == set(PA.PREDICATES)
    assert all(callable(f) and f.__module__ == "core.pid_advice" for f in PA.PREDICATES.values())
    for pred in ("eval", "exec", "__import__", "lambda s: True", "check_status ", "", None):
        assert any("白名單" in p for p in PA.registry_problems(_reg(_rule(trigger={"pred": pred, "args": {}})))), pred
    for args in ({"outcome": "flagged"}, {"outcome": "no_flag"}, {"outcome": "cannot_judge:maybe"}, {"outcome": "info", "code": "x"}):
        assert PA.registry_problems(_reg(_rule(trigger={"pred": "always", "args": args}))), args
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "check_status", "args": {}})))                      # 缺 key
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "check_status", "args": {"key": "k", "flag": ["ok"]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "seg_in_flight", "args": {"kinds": ["qtun_trn_change"]}})))   # 這種區段沒有 in_flight
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "seg_in_flight", "args": {"kinds": ["x"], "tiers": []}})))
    assert any("tiers" in p for p in PA.registry_problems(_reg(_rule(trigger={"pred": "seg_in_flight", "args": {"tiers": []}}))))   # 空的層:評估時會 KeyError
    assert any("key" in p for p in PA.registry_problems(_reg(_rule(trigger={"pred": "check_status", "args": {"key": "yaw_oscilation"}}))))  # 拼錯的 key
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "inventory_missing", "args": {"ids": ["spectrum"], "present": "no_flag"}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "inventory_missing", "args": {"ids": ["nope"]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "path_reference", "args": {"product": "balance", "values": [{"name": "x", "path": "x", "fmt": ".1f"}]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "path_reference", "args": {"product": "balance", "values": [{"name": "x", "path": "$.a", "fmt": "%d"}]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "steps_absent", "args": {"axes": ["alt"]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "kinematic_lag", "args": {"sources": ["balance"]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "always", "args": {"outcome": "info"}, "requires": {"inventory": ["nope"]}})))
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "always", "args": {"outcome": "info"}, "eval": "1"})))


def test_after_is_acyclic_and_when_needs_after():
    reg = PA.load_registry()
    order, probs = PA._topo(reg["rules"])
    assert probs == [] and sorted(order) == list(range(len(reg["rules"])))
    a, b, c = _rule("ADV:a", after=["ADV:c"]), _rule("ADV:b", after=["ADV:a"]), _rule("ADV:c", after=["ADV:b"])
    assert any("環" in p for p in PA.registry_problems(_reg(a, b, c)))
    assert any("不存在" in p for p in PA.registry_problems(_reg(_rule("ADV:a", after=["ADV:zz"]))))
    assert any("環" in p for p in PA.registry_problems(_reg(_rule("ADV:a", after=["ADV:a"]))))
    ok = _reg(_rule("ADV:b", after=["ADV:a"], when={"any": [{"rule": "ADV:a", "outcomes": ["flagged"]}]}), _rule("ADV:a"))
    assert PA.registry_problems(ok) == [] and [ok["rules"][i]["id"] for i in PA._topo(ok["rules"])[0]] == ["ADV:a", "ADV:b"]
    for when in ({"any": [{"rule": "ADV:x", "outcomes": ["flagged"]}]}, {"any": [{"rule": "ADV:a", "outcomes": ["ok"]}]}, {"any": []}, {"all": []},
                 {"any": [{"rule": "ADV:a"}]}):
        bad = _reg(_rule("ADV:b", after=["ADV:a"], when=when), _rule("ADV:a"))
        assert any("when" in p for p in PA.registry_problems(bad)), when


def test_schema_rejects_malformed_registries():
    base = _reg(_rule())
    assert PA.registry_problems(base) == []
    top_bad = [dict(schema=2), dict(tensions=[{"rule": "R9"}]), dict(not_analyzed_layers=["Z"]), dict(rules={}), dict(extra=1)]
    for change in top_bad:
        reg = copy.deepcopy(base)
        reg.update(change)
        assert PA.registry_problems(reg), change
    for k in ("schema", "kb_note", "not_analyzed_layers", "tensions", "rules"):
        reg = copy.deepcopy(base)
        del reg[k]
        assert PA.registry_problems(reg), k
    rule_bad = [dict(layer="Z"), dict(kind="advice"), dict(level=[]), dict(level=["猜測"]), dict(node="nowhere"), dict(applies_to={"kinds": ["boat"]}),
                dict(applies_to={"frame_class": ["1"]}), dict(applies_to={"vehicle": "x"}), dict(kb_refs=[], analyzer_refs=[]),
                dict(kb_refs=[{"file": "quadplane_tuning_rules.md", "line": 450}]),
                dict(kb_refs=[{"file": "quadplane_tuning_rules.md", "anchor": {"kind": "line", "text": "450"}}]),
                dict(kb_refs=[{"file": "README.md", "anchor": {"kind": "heading", "text": "x"}}]),
                dict(analyzer_refs=["windows"]), dict(text={"title": "x"}), dict(text="判讀"), dict(abort="明顯振盪"), dict(kind="abort", abort="其他"),
                dict(grey_nodes=["Z"]), dict(grey_nodes=["C.alt"]), dict(after="ADV:x"), dict(user_facts="無風"), dict(unknown_field=1)]
    for change in rule_bad:
        reg = copy.deepcopy(base)
        reg["rules"][0].update(change)
        assert PA.registry_problems(reg), change
    assert PA.registry_problems(_reg(_rule(kb_refs=[], analyzer_refs=["windows.tail_note"]))) == []      # 出處是分析器(不是知識庫)也可以
    with pytest.raises(ValueError, match="規則表不合法"):
        PA.validate_registry(_reg(_rule(layer="Z")))
    assert PA.registry_problems([]) and PA.registry_problems(None)


# ================================================================ 2. 錨點一致性

def test_anchor_consistency_against_current_kb():
    """種子規則表的每個出處,在**目前的**知識檔裡都找得到(標題 / 表格首格 / 粗體 ID / 條列子字串;不靠行號);§4 的六個中止條件、R14 都還在。"""
    kb = _kb()
    reg = PA.load_registry()
    assert anchor_problems(reg, kb) == []
    n_refs = sum(len(r.get("kb_refs", [])) + len(r.get("external_refs", [])) for r in reg["rules"])
    assert n_refs >= 8                                                                         # 真的有東西被比對到
    q = kb["quadplane_tuning_rules.md"]
    for cond in PA.ABORT_CONDITIONS:
        assert PA.find_anchor(q, "table_first_cell", cond), cond
    assert PA.find_anchor(q, "heading", "4. 中止條件（先停止該調參階段、排查後再繼續）")
    assert any(PA.find_anchor(q, "heading", h) for h in ("R14. 由內而外，但承認依賴（手冊 §7 第 3 條）",))
    assert "4+1" in q.splitlines()[0]                                                          # 『4+1 判讀不沿用』的稱呼取自檔頭標題
    # 分析器出處的比對器本身(ADV:analyzer-heuristic、ADV:ABORT-sensor 用到):windows.tail_note 存在、亂寫的不存在
    assert anchor_problems(_reg(_rule(kb_refs=[], analyzer_refs=["windows.tail_note"])), kb) == []
    assert anchor_problems(_reg(_rule(kb_refs=[], analyzer_refs=["windows.no_such_symbol"])), kb)


def test_broken_anchor_is_caught():
    kb = _kb()
    reg = PA.load_registry()
    for rid, change in (("ADV:ABORT-osc", ("kb_refs", 0, "明顯振盪（改名）")), ("ADV:R1-needs-step", ("kb_refs", 0, "R1. P:D 不是唯一的證據")),
                        ("ADV:vehicle-gate", ("kb_refs", 1, "0.2 來源"))):
        bad = copy.deepcopy(reg)
        r = next(x for x in bad["rules"] if x["id"] == rid)
        r[change[0]][change[1]]["anchor"]["text"] = change[2]
        assert PA.registry_problems(bad) == []                                                 # 結構照樣合法:只有讀知識檔才抓得到
        probs = anchor_problems(bad, kb)
        assert len(probs) == 1 and rid in probs[0] and change[2] in probs[0], probs
    # 外部代號、影片時間戳、門檻原文寫錯也要抓到
    bad = copy.deepcopy(reg)
    osc = next(x for x in bad["rules"] if x["id"] == "ADV:ABORT-osc")
    osc["external_refs"] = [{"code": "TP#step-99-no-such-step"}, {"video": "V3-30", "t": "21:48"}, {"code": "OFF:C999"}]
    assert len(anchor_problems(bad, kb)) == 3
    th = _rule(trigger={"pred": "path_reference", "args": {"product": "balance", "values": [{"name": "x", "path": "$.a", "fmt": ".1f"}]}},
               threshold={"tag": "官方原文", "policy": "display_only", "text": "長期大於 0.1（官方門檻", "kb_file": "quadplane_tuning_rules.md"})
    assert anchor_problems(_reg(th), kb) == []
    th["threshold"]["text"] = "長期大於 0.2（官方門檻"
    assert anchor_problems(_reg(th), kb)
    # 知識檔那一邊改名(合成):標題改了、表格首格改了 → 同一份規則表變紅
    kb2 = dict(kb)
    kb2["quadplane_tuning_rules.md"] = kb["quadplane_tuning_rules.md"].replace("### R1. P:D 不是唯一證據", "### R1. P 與 D 的比例不是唯一證據").replace(
        "| 明顯振盪 |", "| 明顯的振盪 |")
    probs = anchor_problems(reg, kb2)
    assert {":".join(p.split(":", 2)[:2]) for p in probs} == {"ADV:R1-needs-step", "ADV:ABORT-osc"}, probs


def test_find_anchor_semantics():
    md = "# 標題\n\n### R2. I 不能掩蓋機械問題\n\n| 條件 | 說明 |\n|---|---|\n| 明顯振盪 | 目視 |\n\n- **C-08** 某軸沒有操作\n  1. 先查振盪頻率\n文字 **A-14** 段落\n"
    F = PA.find_anchor
    assert F(md, "heading", "R2. I 不能掩蓋機械問題") and F(md, "heading", "標題")
    assert not F(md, "heading", "R2. I 不能掩蓋") and not F(md, "heading", "明顯振盪")              # 標題要整句相同
    assert F(md, "table_first_cell", "明顯振盪") and F(md, "table_first_cell", "條件")
    assert not F(md, "table_first_cell", "目視") and not F(md, "table_first_cell", "明顯")           # 只比第一格、整格相同
    assert F(md, "bold_id", "C-08") and F(md, "bold_id", "A-14") and not F(md, "bold_id", "C-0")
    assert F(md, "list_substring", "某軸沒有操作") and F(md, "list_substring", "先查振盪頻率")
    assert not F(md, "list_substring", "段落")                                                    # 不在條列項目裡
    for bad in (("line", "3"), ("heading", ""), ("heading", None), ("bold", "C-08")):
        assert not F(md, *bad), bad


#: 第一批 20 條 + 判讀頁待決事項後加的 ``ADV:yaw-limit``(只看 Yaw 的空中受限,灰化 C 層 Yaw)
FIRST_BATCH = ("ADV:vehicle-gate", "ADV:fw-unverified", "ADV:ABORT-limit", "ADV:ABORT-sag", "ADV:ABORT-osc", "ADV:yaw-limit", "ADV:yaw-gain-hold",
               "ADV:R2-excl",
               "ADV:ABORT-sensor", "ADV:ABORT-power", "ADV:ABORT-transition", "ADV:A-hover-ref", "ADV:R3-kinematic", "ADV:R1-needs-step",
               "ADV:C-08-maneuver", "ADV:B-spectrum", "ADV:analyzer-heuristic", "ADV:R10", "ADV:not-analyzed", "ADV:headline", "ADV:disclaimer")


def test_first_batch_matches_the_reviewed_plan():
    """規劃 §4『第一批規則(已依審查修正)』:恰好這 20 條,加上判讀頁待決事項後加的航向輸出受限(提示,和 Yaw 擺動旗標一樣灰化 C 層 Yaw);旗標 → §4 中止條件的對應(待決 4 核准);R2 不由馬達輸出差觸發、只在 ABORT-osc 旗標成立時評估;
    轉換用模式切換(判不了)與 Trn 變化(提示)兩層;R3 用逐窗的運動學謂詞;分析器啟發式只引分析器;門檻只掛在兩條參考值規則上;免責分開兩組影片。"""
    reg = PA.load_registry()
    R = {r["id"]: r for r in reg["rules"]}
    assert tuple(R) == FIRST_BATCH
    abort_map = {rid: r["abort"] for rid, r in R.items() if r["kind"] == "abort"}
    assert abort_map == {"ADV:ABORT-limit": "反覆輸出受限", "ADV:ABORT-sag": "不明壓降", "ADV:ABORT-osc": "明顯振盪", "ADV:ABORT-sensor": "顯著感測器／估測異常",
                         "ADV:ABORT-power": "動力或結構異常", "ADV:ABORT-transition": "轉換行為不符預期"}
    assert {R[k]["trigger"]["args"]["key"] for k in ("ADV:ABORT-limit", "ADV:ABORT-sag", "ADV:ABORT-osc")} == {"limit_air", "battery_sag", "yaw_oscillation"}
    assert R["ADV:R2-excl"]["when"] == {"any": [{"rule": "ADV:ABORT-osc", "outcomes": ["flagged"]}]} and R["ADV:R2-excl"]["after"] == ["ADV:ABORT-osc"]
    assert R["ADV:yaw-gain-hold"]["when"] == {"any": [{"rule": "ADV:ABORT-osc", "outcomes": ["flagged"]}, {"rule": "ADV:yaw-limit", "outcomes": ["info"]}]}
    assert R["ADV:yaw-gain-hold"]["after"] == ["ADV:ABORT-osc", "ADV:yaw-limit"]
    assert R["ADV:yaw-limit"]["trigger"] == {"pred": "seg_in_flight", "args": {"kinds": ["pid_limit"], "pid_axes": ["yaw"], "on_hit": "info"}}
    # 判讀頁的判不了清單寫『標題（原因）』:標題不准和任何原因字同字(曾經是『此工具尚無分析（此工具尚無分析）』)
    assert not [rid for rid, r in R.items() if r["text"]["title"] in PA.REASON_TEXT.values()]
    assert "motor_spread" not in json.dumps(reg) and R["ADV:yaw-gain-hold"]["grey_nodes"] == ["C.yaw"]
    assert R["ADV:R2-excl"]["user_facts"] == ["無風", "無桿量"] and R["ADV:ABORT-osc"]["user_facts"]
    tiers = R["ADV:ABORT-transition"]["trigger"]["args"]["tiers"]
    assert [(t["kinds"], t["on_hit"]) for t in tiers] == [(["mode_vtol_fw_switch"], "cannot_judge:not_analyzed"), (["qtun_trn_change"], "info")]
    assert R["ADV:ABORT-sensor"]["trigger"]["requires"] == {"inventory": ["estimator", "vibration"]}
    assert R["ADV:R3-kinematic"]["trigger"]["pred"] == "kinematic_lag" and R["ADV:R1-needs-step"]["trigger"]["pred"] == "steps_absent"
    assert R["ADV:ABORT-power"]["trigger"]["args"] == {"outcome": "cannot_judge:not_analyzed"}
    assert not R["ADV:analyzer-heuristic"].get("kb_refs") and R["ADV:analyzer-heuristic"]["analyzer_refs"] == ["windows.tail_note"]
    assert {rid for rid, r in R.items() if "threshold" in r} == {"ADV:R2-excl", "ADV:A-hover-ref"}
    assert R["ADV:R10"]["when"] == {"any": [{"verdict": ["warn", "bad"]}]}
    assert set(R["ADV:not-analyzed"]["log_fields"]) >= {"VIBE", "XKF4", "ISBH"} and "振動大小" in R["ADV:not-analyzed"]["text"]["judgment"]
    disc = R["ADV:disclaimer"]["text"]["judgment"]
    assert "模擬或實機" in disc and "八吋" in disc and "多旋翼" in disc and "QuadPlane" in disc and "不複製數字" in disc
    assert {e.get("video") for e in R["ADV:disclaimer"]["external_refs"]} == {"V1-01", "V7-05"}
    # 『yaw 常先受限』只寫成知識庫說法,不依軸排序
    assert "知識庫的說法" in R["ADV:ABORT-limit"]["text"]["check_first"] and "沒有依軸排序" in R["ADV:ABORT-limit"]["text"]["check_first"]


def test_check_status_keys_match_the_card_rows():
    """``check_status`` 的 key 白名單 == ``build_summary`` 的證據列 key(拼錯的 key 在驗證時就紅,不會默默變成『此工具尚無分析』)。"""
    src = (ROOT / "core" / "pid_summary.py").read_text(encoding="utf-8")
    assert set(PA._CHECK_KEYS) == set(re.findall(r'(?:Check\(|_seg_count_row\(|key = |key, label = )"([a-z_]+)"', src))
    for key in PA._CHECK_KEYS:
        assert f'"{key}"' in src, key
        assert PA.registry_problems(_reg(_rule(trigger={"pred": "check_status", "args": {"key": key}}))) == [], key
    reg = PA.load_registry()
    assert {r["trigger"]["args"]["key"] for r in reg["rules"] if r["trigger"]["pred"] == "check_status"} <= set(PA._CHECK_KEYS)


def test_advice_inventory_ids_are_a_subset_of_api_analysis_id():
    assert PA.ADVICE_INVENTORY_IDS.items() <= dict(api.ANALYSIS_ID).items()
    assert set(PA.ADVICE_INVENTORY_IDS.values()) == {"vibration", "estimator", "transition", "events"}
    assert not set(PA.ADVICE_INVENTORY_IDS) & set(PS.INVENTORY_IDS)
    assert set(PA.ADVICE_INVENTORY_IDS.values()) | set(PS.INVENTORY_IDS.values()) <= set(api.ANALYSIS_ID.values())


def test_module_docstring_states_the_maintenance_rule():
    """待決 9:改知識庫標題或 ID 的人要在同一個變更裡更新規則表——寫在模組說明裡,而且指向這支測試。"""
    doc = PA.__doc__ or ""
    for w in ("同一個變更", "advice_rules.json", "錨點一致性", "test_pid_advice_rules.py", "tensions"):
        assert w in doc, w
    assert PA.DEFAULT_RULES_PATH == RULES and PA.KB_DIR == ROOT / "pid_advisor" / "knowledge"
