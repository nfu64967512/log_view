"""知識庫判讀的文字與數字政策(規劃 §3.2、§3.3、§7『政策』;待決 2、3、4)。

* 規則表的文字欄位(title / judgment / check_first / do_not / user_facts / kb_note)**不准有阿拉伯數字**(唯一例外是知識庫對機型的稱呼『4+1』)、
  不准點名參數(通用樣式 ``[A-Z][A-Z0-9]*_[A-Z0-9_]+``,扣掉 Log 名稱白名單;CJK 緊貼也要抓到)、不准出現來源專案字樣與『正常／通過／健康／安全／可以繼續』;
  這裡用**獨立於實作**的正規式再掃一次,不只信 ``text_problems``;
* ``log_fields`` 只准 ``MSG`` / ``MSG.Field``(可以有數字);``external_refs`` 只存錨點代號與時間戳;
* 門檻只准〔官方原文〕+ ``display_only``,而且只能掛在只取值的 ``path_reference`` 上(永遠不出旗標),顯示時標『條件未確認,不是本專案判準』;
* 評估出的模型與 Markdown:所有字句合規、``no_flag`` 寫成『未見旗標』、中止類一定帶『不是飛行指令』、判不了不搬觸發時的字句;Markdown **每一行**的數字
  都要是那一行實際印出的出處字串(``untraced_digits``:證據值連同它的 JSON 路徑、〔官方原文〕門檻、出處錨點與代號、時間戳、證據層級標籤〔874611a〕、
  Log 欄位、規則 id、判不了的條數、規則表雜湊)——不用全域的數字集合比對,巧合的數字不會混過去;
* 知識庫錨點文字與〔官方原文〕門檻也會印進報告:數字可以,參數名、結論字、來源專案字樣不行。

依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import copy
import os
import re
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import pid_advice as PA  # noqa: E402
from core import pid_types as PT  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

#: 獨立於實作的政策正規式(與 core.pid_advice 的寫法刻意不同)
DIGITS = re.compile(r"[0-9０-９٠-٩]")
PARAM = re.compile(r"(?:^|[^A-Za-z0-9_])([A-Z][A-Z0-9]*_[A-Z0-9_]+)(?=$|[^A-Za-z0-9_])")
LOG_NAME_OK = {"THRUST_LOSS_CHECK", "EKF_YAW_RESET", "AIRSPEED_WAIT"}
VERDICT = ("正常", "通過", "健康", "安全", "可以繼續")
SOURCE = ("vtol_hil", "CLAUDE#", "HIL", "SITL", "HARVEST", "ARC", "Q26", "aeroplan", "當次同意", "--t0")
QP = SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1, label="QuadPlane", supported=True, chip_text="QuadPlane",
                     pid_msgs={"roll": "PIQR", "pitch": "PIQP", "yaw": "PIQY"}, mode_name=None)
KB_REF = {"file": "quadplane_tuning_rules.md", "anchor": {"kind": "heading", "text": "R2. I 不能掩蓋機械問題"}}


def _independent_problems(text: str) -> list[str]:
    out = []
    if DIGITS.search(text.replace("4+1", "")):
        out.append("digit")
    if [m for m in PARAM.findall(text) if m not in LOG_NAME_OK]:
        out.append("param")
    if any(w in text for w in VERDICT):
        out.append("verdict")
    for w in SOURCE:
        if re.fullmatch(r"[A-Z0-9]+", w):                   # 全大寫的縮寫:要是獨立的字(HILLS、SEARCH 不算)
            hit = re.search(rf"(?<![A-Za-z0-9]){w}(?![A-Za-z0-9])", text) is not None
        else:
            hit = w.lower() in text.lower()
        if hit:
            out.append("source")
            break
    return out


def _rule(**kw) -> dict:
    r = {"id": "ADV:t", "layer": "A", "kind": "diagnosis", "level": ["官方"], "trigger": {"pred": "always", "args": {"outcome": "info"}}, "kb_refs": [KB_REF],
         "text": {"title": "測試規則", "judgment": "測試判讀"}}
    r.update(kw)
    return r


def _reg(*rules: dict) -> dict:
    return {"schema": 1, "kb_note": "測試", "not_analyzed_layers": [], "tensions": [], "rules": list(rules)}


def untraced_digits(md: str, m: PA.AdviceModel) -> list[str]:
    """``to_markdown(m)`` 裡、拿掉該行實際印出的出處字串之後還有數字的行(空 = 每個數字都追得到出處)。證據值只能以『= 值(產物 `JSON 路徑`)』的完整形式
    出現(值與它自己的路徑綁在一起);其他出處(錨點、代號、時間戳、層級、Log 欄位、規則 id、門檻、機型 chip、判不了條數、雜湊)整串拿掉,由長到短。"""
    ev = [f"= {n.text}（{n.evidence.product} `{n.evidence.json_path}`）" for n in m.numbers]
    src: set[str] = {m.registry_digest, m.gate.chip, f"判不了（{m.cannot_judge_count} 條）"}
    for r in m.results:
        src |= {*r.external_refs, *r.log_fields, r.rule_id, *(t for _f, _k, t in r.kb_refs), *r.levels, *r.analyzer_refs, *(r.threshold or ())}
    order = ev + sorted((x for x in src if x), key=len, reverse=True)
    bad = []
    for line in md.splitlines():
        rest = line
        for x in order:
            rest = rest.replace(x, "")
        if DIGITS.search(rest):
            bad.append(line)
    return bad


def _texts(reg: dict) -> list[tuple[str, str]]:
    out = [("kb_note", reg["kb_note"])]
    for r in reg["rules"]:
        out += [(f"{r['id']}.{k}", r["text"].get(k, "")) for k in ("title", "judgment", "check_first", "do_not", "cannot")]
        out += [(f"{r['id']}.anchor", a["anchor"]["text"]) for a in r.get("kb_refs", [])]
        out += [(f"{r['id']}.threshold", r["threshold"]["text"])] if "threshold" in r else []
        out += [(f"{r['id']}.user_facts", f) for f in r.get("user_facts", [])]
    return out


# ================================================================ 1. 規則表的文字欄位

def test_seed_registry_text_fields_pass_policy():
    reg = PA.load_registry()
    assert PA.registry_problems(reg) == []
    texts = _texts(reg)
    assert len(texts) >= 1 + 5 * len(reg["rules"])
    for where, t in texts:
        digits = not where.endswith((".anchor", ".threshold"))                                # 錨點與官方原文本來就有數字
        assert PA.text_problems(t, where, digits=digits) == [], where
        assert [p for p in _independent_problems(t) if digits or p != "digit"] == [], (where, t)
    for r in reg["rules"]:
        if r["kind"] == "abort":
            assert PA.NOT_FLIGHT_ORDER in r["text"]["judgment"], r["id"]
            assert PA.NOT_FLIGHT_ORDER in r["text"].get("cannot", PA.NOT_FLIGHT_ORDER), r["id"]
        assert set(r["text"]) <= {"title", "judgment", "check_first", "do_not", "cannot"}


@pytest.mark.parametrize("text, kind", [
    ("門檻是 0.1", "digit"), ("全形數字１", "digit"), ("第3步", "digit"), ("改Q_A_RAT_YAW_P", "param"), ("看 INS_HNTCH_ENABLE 值", "param"),
    ("SERVO9_FUNCTION", "param"), ("這樣算正常", "verdict"), ("可以繼續調", "verdict"), ("比較安全", "verdict"), ("測試通過", "verdict"), ("很健康", "verdict"),
    ("來自 vtol_hil 的流程", "source"), ("HIL 板", "source"), ("SITL 結果", "source"), ("見 CLAUDE#3", "source"), ("Aeroplan 檔", "source"), ("當次同意", "source"),
    ("用 --t0 指定", "source"), ("ARC 模型", "source"), ("Q26 機", "source"), ("HARVEST 資料", "source"),
])
def test_text_problems_catches_each_banned_kind(text, kind):
    probs = PA.text_problems(text, "x")
    assert probs, text
    assert kind in _independent_problems(text)
    word = {"digit": "數字", "param": "參數", "verdict": "結論字", "source": "來源專案"}[kind]
    assert any(word in p for p in probs), probs


def test_text_problems_allows_log_names_and_the_4plus1_term():
    for ok in ("4+1 判讀不沿用", "ERR 子系統 THRUST_LOSS_CHECK", "事件 EKF_YAW_RESET", "Yaw 有單一頻率的擺動旗標", "看 RATE 與 PIQY", "SEARCH 字樣",
               "HILLS", "未見旗標"):
        assert PA.text_problems(ok) == [], ok
    assert PA.text_problems(3) and PA.text_problems("4+12")            # 『4+1』以外的數字照樣擋


def test_validator_rejects_policy_violations_in_rule_text():
    base = _reg(_rule(user_facts=["無風", "無桿量"]))
    assert PA.registry_problems(base) == []
    for path, bad in ((("text", "judgment"), "峰值超過 30% 就停"), (("text", "do_not"), "不要改 Q_A_RAT_YAW_D"), (("text", "check_first"), "確認一切正常"),
                      (("text", "title"), "HIL 的結果"), (("user_facts", 0), "風速小於 3 m/s")):
        reg = copy.deepcopy(base)
        tgt = reg["rules"][0]
        tgt[path[0]][path[1]] = bad
        assert PA.registry_problems(reg), (path, bad)
    reg = copy.deepcopy(base)
    reg["kb_note"] = "第 3 版"
    assert any("kb_note" in p for p in PA.registry_problems(reg))
    for path, bad in ((("text", "cannot"), "第 3 段判不了"), (("text", "cannot"), "看 Q_M_THST_HOVER")):
        reg = copy.deepcopy(base)
        reg["rules"][0][path[0]][path[1]] = bad
        assert PA.registry_problems(reg), (path, bad)
    # 錨點文字與〔官方原文〕門檻會印進報告:數字可以,參數名、結論字、來源專案字樣照樣擋
    vals = {"product": "balance", "values": [{"name": "x", "path": "$.a", "fmt": ".1f"}]}
    th = {"tag": "官方原文", "policy": "display_only", "text": "約 0.3–0.6", "kb_file": "quadplane_tuning_rules.md"}
    assert PA.registry_problems(_reg(_rule(trigger={"pred": "path_reference", "args": vals}, threshold=th))) == []
    for bad in ("Q_M_THST_HOVER 約 0.3–0.6", "約 0.3–0.6 屬正常範圍", "HIL 量到約 0.3"):
        assert any("threshold.text" in p for p in PA.registry_problems(_reg(_rule(trigger={"pred": "path_reference", "args": vals},
                                                                                  threshold=dict(th, text=bad))))), bad
    assert PA.registry_problems(_reg(_rule(kb_refs=[{"file": "quadplane_tuning_rules.md", "anchor": {"kind": "heading", "text": "R2. I 不能掩蓋機械問題"}}]))) == []
    for bad in ("Q_A_RAT_YAW_P 正常", "R7. 先排除 SITL 的陷阱", "調完就安全"):
        assert any("anchor.text" in p for p in PA.registry_problems(_reg(_rule(kb_refs=[{"file": "quadplane_tuning_rules.md",
                                                                                         "anchor": {"kind": "heading", "text": bad}}])))), bad
    reg = copy.deepcopy(base)
    reg["rules"][0]["text"]["extra"] = "x"                            # 文字欄位只准五個鍵
    assert PA.registry_problems(reg)
    reg = copy.deepcopy(base)
    reg["rules"][0].update(kind="abort", abort="明顯振盪")             # 中止類一定要寫『不是飛行指令』
    assert any("不是飛行指令" in p for p in PA.registry_problems(reg))
    reg["rules"][0]["text"]["judgment"] = "疑似振盪（不是飛行指令）"
    assert PA.registry_problems(reg) == []


def test_log_fields_format():
    for ok in (["RATE.YOut", "PIQY.Flags", "XKF4", "ISBH", "VIBE.Clip", "MOTB.FailFlags", "ESC.RPM", "XKF4.SM"],):
        assert PA.registry_problems(_reg(_rule(log_fields=ok))) == []
    for bad in (["rate.yout"], ["RATE."], ["RATE_YOut"], ["Q_A_RAT_YAW_P"], ["RATE.YOut 大於 0.1"], ["RATE.YOut", 3], "RATE.YOut", ["TOOLONGMSG.X"]):
        assert any("log_fields" in p for p in PA.registry_problems(_reg(_rule(log_fields=bad)))), bad


def test_external_refs_store_only_anchor_codes_and_timestamps():
    ok = [{"code": "TP#step-8-yaw-bias"}, {"code": "OFF:C15"}, {"code": "OFF:V16"}, {"code": "VID:V7-03"}, {"code": "EXP:A-14"}, {"video": "V3-30", "t": "21:47"},
          {"video": "V2-48", "t": "1:02:03"}]
    assert PA.registry_problems(_reg(_rule(external_refs=ok))) == []
    for bad in ({"code": "TP#step-8 說 RATE.YOut 大於 0.1"}, {"code": "TP#Step-8"}, {"text": "官方說要修機構"}, {"video": "V3-30"}, {"video": "V3-30", "t": "21:47",
                                                                                                                       "note": "作者說"},
                {"video": "V3", "t": "21:47"}, {"video": "V3-30", "t": "21m47s"}, {"code": "R2"}, "TP#step-8-yaw-bias"):
        assert any("external_refs" in p for p in PA.registry_problems(_reg(_rule(external_refs=[bad])))), bad


def test_threshold_only_official_original_and_display_only():
    vals = {"product": "balance", "values": [{"name": "yaw_out_mean", "path": "$.steady_hover_weighted.terms.yaw_out_mean", "fmt": ".3f"}]}
    th = {"tag": "官方原文", "policy": "display_only", "text": "長期大於 0.1", "kb_file": "quadplane_tuning_rules.md", "ref": "TP#step-8-yaw-bias"}
    good = _rule(trigger={"pred": "path_reference", "args": vals}, threshold=th, level=["官方原文"])
    assert PA.registry_problems(_reg(good)) == []
    for change in ({"tag": "作者"}, {"tag": "工程"}, {"policy": "flag"}, {"policy": "compare"}, {"kb_file": "notes.md"}, {"text": ""}, {"ref": "step 8"},
                   {"value": 0.1}):
        bad = copy.deepcopy(good)
        bad["threshold"].update(change)
        assert any("threshold" in p for p in PA.registry_problems(_reg(bad))), change
    for pred, args in (("check_status", {"key": "yaw_oscillation", "products": ["yaw"]}), ("always", {"outcome": "info"})):
        bad = copy.deepcopy(good)
        bad["trigger"] = {"pred": pred, "args": args}
        assert any("path_reference" in p for p in PA.registry_problems(_reg(bad))), pred
    # 評估:門檻規則只會是參考值,並列量測值與官方原文,標『條件未確認,不是本專案判準』
    P = {"balance": {"steady_hover_weighted": {"terms": {"yaw_out_mean": -0.25}}}}
    m = PA.evaluate(_reg(good), P, PT.SummaryModel("v", "f", "整份 log", (), (), "h", "na"), QP)
    r = m.results[0]
    assert (r.outcome, r.threshold) == ("reference", ("長期大於 0.1", "TP#step-8-yaw-bias", PA.THRESHOLD_LABEL)) and PA.THRESHOLD_LABEL in r.notes
    assert PA.THRESHOLD_LABEL == "條件未確認，不是本專案判準"
    md = PA.to_markdown(m)
    assert "〔官方原文〕長期大於 0.1" in md and "-0.250" in md and "▲" not in md and "●" not in md


# ================================================================ 2. 評估出的模型與 Markdown

def _policy_registry() -> dict:
    """涵蓋每種結果與每個位置的規則表(合成;文字合規)。"""
    return _reg(
        _rule(id="ADV:gate", layer="FLOW", node="top", kind="gate", level=["工程"], trigger={"pred": "vehicle_gate", "args": {}}),
        _rule(id="ADV:disc", layer="FLOW", node="top", kind="process", level=["工程"], text={"title": "免責", "judgment": "知識庫沒有任何一條經模擬或實機驗證"}),
        _rule(id="ADV:osc", layer="ABORT", kind="abort", abort="明顯振盪", user_facts=["目視或聽覺有振盪"], log_fields=["RATE.Y", "PIQY.Dmod"],
              trigger={"pred": "check_status", "args": {"key": "yaw_oscillation", "products": ["yaw"]}},
              external_refs=[{"code": "TP#step-6-initial-aircraft-tune"}, {"video": "V3-30", "t": "21:47"}],
              text={"title": "明顯振盪（疑似）", "judgment": "疑似明顯振盪，建議先停在目前調參階段（不是飛行指令）", "check_first": "振盪頻率", "do_not": "不要加大增益"}),
        _rule(id="ADV:sag", layer="ABORT", kind="abort", abort="不明壓降", trigger={"pred": "check_status", "args": {"key": "battery_sag", "products": ["inventory"]}},
              text={"title": "不明壓降", "judgment": "電池壓降旗標（不是飛行指令）"}),
        _rule(id="ADV:r2", layer="A", level=["官方原文"], trigger={"pred": "path_reference", "args": {"product": "balance", "values": [
            {"name": "yaw_out_mean", "path": "$.steady_hover_weighted.terms.yaw_out_mean", "fmt": ".4f"}]}},
            threshold={"tag": "官方原文", "policy": "display_only", "text": "長期大於 0.1", "kb_file": "quadplane_tuning_rules.md"}),
        _rule(id="ADV:r1", layer="C", level=["待驗證"], trigger={"pred": "steps_absent", "args": {}}),
        _rule(id="ADV:c08", layer="C", level=["推論"], trigger={"pred": "maneuver_absent", "args": {}}),
        _rule(id="ADV:none", layer="E", trigger={"pred": "always", "args": {"outcome": "cannot_judge:not_analyzed"}}),
        _rule(id="ADV:land", layer="DATA", kind="process", trigger={"pred": "check_status", "args": {"key": "landing_gap", "products": ["segments"],
                                                                                                    "absent": "no_flag"}}),
    )


def _cases() -> list[tuple[dict, PT.SummaryModel, object]]:
    zeta = PT.TracedNumber("yaw.zeta", "0.18", 0.175, PT.EvidenceRef("yaw", "$.pooled.zeta"))
    yaw = PT.Check("yaw_oscillation", "warn", "Yaw 擺動", "x", PT.EvidenceRef("yaw", "$.pooled"), (), "", True, ("yaw.zeta",))
    sag = PT.Check("battery_sag", "na", "電池壓降", "缺 BAT", None, ("BAT",))
    P = {"yaw": {"pooled": {"zeta": 0.175}}, "balance": {"steady_hover_weighted": {"terms": {"yaw_out_mean": -0.0815}}},
         "rate": {"windows": [{"axes": {"roll": {"steps": "不適用"}, "pitch": {"steps": "不適用"}, "yaw": {"steps": "不適用"}}}]},
         "segments": {"segments": [{"kind": "maneuver_roll", "start_s": 1.0, "end_s": 2.0, "detail": {}}]}, "inventory": {"files": [{"firmware": {"verified": False}}]}}
    s = PT.SummaryModel("v", "韌體未查證", "整份 log", (), (yaw, sag), "h", "warn", numbers=(zeta,))
    s_ok = PT.SummaryModel("v", "韌體未查證", "整份 log", (), (), "h", "na")
    out = [(P, s, QP), (P, s_ok, QP), ({}, s_ok, QP)]
    for kind, layout, fc in (("quadplane", "tilt", 1), ("quadplane", "fixed_lift", None), ("copter", "", 2), ("plane", "", None)):
        out.append((P, s, SimpleNamespace(kind=kind, lift_layout=layout, frame_class=fc)))
    return out


def test_model_texts_and_markdown_follow_policy():
    _check_model_policy(_policy_registry(), every_outcome=True)


def test_first_batch_registry_model_and_markdown_follow_policy():
    """第一批規則表本身(``load_registry``)套在同一組合成輸入上:字句、Markdown 的結論字與參數名、數字出處都合規。"""
    _check_model_policy(PA.load_registry(), every_outcome=False)


def _check_model_policy(reg: dict, every_outcome: bool) -> None:
    assert PA.registry_problems(reg) == []
    fixed = [PA.FW_NOTE, PA.FLAG_NEEDS_USER, PA.THRESHOLD_LABEL, PA.NOT_FLIGHT_ORDER] + list(PA.OUTCOME_TEXT.values()) + list(PA.REASON_TEXT.values()) + list(
        PA.AXIS_STATE_TEXT.values()) + [n[1] for n in PA.NODES] + list(PA.ABORT_CONDITIONS)
    fixed += [getattr(PA, n) for n in dir(PA) if n.startswith("_HEAD_")] + [t for pair in PA._GATE_TEXT.values() for t in pair]
    for t in fixed:
        assert PA.text_problems(t, "fixed") == [] and _independent_problems(t) == [], t
    assert PA.OUTCOME_TEXT["no_flag"] == "未見旗標"
    seen_outcomes: set[str] = set()
    for P, s, prof in _cases():
        m = PA.evaluate(reg, P, s, prof)
        N = {n.key: n for n in m.numbers}
        texts = [m.headline, m.gate.chip, m.gate.sentence] + [lab for lay in m.layers for lab in (lay.label,)]
        for r in m.results:
            seen_outcomes.add(r.outcome)
            texts += [r.title, r.judgment, r.check_first, r.do_not, *r.notes, *r.user_facts]
            if r.kind == "abort" and r.judgment:                                             # 判不了而沒有判不了時的字句:judgment 是空的
                assert PA.NOT_FLIGHT_ORDER in r.judgment
        for t in texts:
            assert PA.text_problems(t, "model") == [] and _independent_problems(t) == [], t
        md = PA.to_markdown(m)
        assert not any(w in md for w in VERDICT), md
        assert not [x for x in PARAM.findall(md) if x not in LOG_NAME_OK], md
        assert "source" not in _independent_problems(md), md
        assert untraced_digits(md, m) == [], untraced_digits(md, m)
        rules = {r["id"]: r for r in reg["rules"]}
        for r in m.results:                                                                   # 判不了:judgment 只會是判不了時的字句或空字串
            if r.outcome == "cannot_judge":
                t = rules[r.rule_id]["text"]
                assert r.judgment in (t.get("cannot", ""), t["judgment"] if PA._only_cannot(rules[r.rule_id]["trigger"]) else ""), r.rule_id
        for r in m.results:
            if r.outcome == "no_flag":
                assert f"**{r.title}**：未見旗標" in md
            if r.outcome == "flagged" and r.kind == "abort":
                assert f"▲ **{r.title}**" in md
        assert len(N) == len(m.numbers)
    if every_outcome:
        assert seen_outcomes == set(PA.OUTCOMES)                                              # 五種結果都真的掃到
