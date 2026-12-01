"""PID 顧問黃金母帶測試(Stage 0 凍結基準;docs/DATA_MANIFEST.md、tests/golden/README.md)。

* 母帶檔本身沒被改動(sha256 清單)、語料區間在資料範圍內、宣告差異機制的形狀與 Stage 0 的契約——不需要真實 log;
* 比對引擎自己會抓錯(合成母帶竄改:浮點差 1 ulp / 5 ulp、型別、鍵新增 / 移除 / 換序、Markdown 一行;ulp4 / manifest / additive 的判定);
* Hero 實機 log 重跑 10 個產品(20 個檔):Stage 4 起恰有 3 個檔不同(inventory.json 與 segments.json 多一個 ``vehicle`` 鍵、segments 多一列 armed = E-ARM-FIRST),
  其餘 17 個位元相同;差異集合必須恰等於宣告(manifest);重跑不寫進專案、不動原始檔;
* 引擎 A(core.tuning,``cli tune``)的文字母帶(Hero + log 124)逐位元相同;
* Copter 母帶(``var/pid_advisor/golden_pre/``,git 忽略)重跑:``copter120`` 預設就跑,其餘要 ``PID_GOLDEN_SLOW=1``(121 要 ``=all``);
  Stage 2 起 E-TRUNC-N / E-SCALE-124 已啟用(``active_ids``)、Stage 4 起 E-ARM-FIRST 與 ``superseded`` 的 S4-COPTER-VEHICLE(機型感知刻意改寫了 Copter 的產品,
  新輸出的 sha256 逐檔釘住)已啟用,Copter 以 manifest 模式比對:差異必須恰等於宣告。
真實 log 不在這台機器上 → 乾淨略過(``tests/real_logs.py``);在但大小 / sha256 不符 → 失敗。依專案規則,本檔匯入硬體攔截 fixture。
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from tests import pid_golden as pg  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden"
SLOW = os.environ.get("PID_GOLDEN_SLOW", "")


def _fmt(r: dict) -> str:
    bad = "\n".join(f"  {d['file']} {d['kind']}/{d['op']} @ {d['where']}: {str(d.get('old'))[:70]} -> {str(d.get('new'))[:70]}" for d in r.get("bad", [])[:15])
    miss = "\n".join(f"  declared-but-absent {d['file']} @ {d['where']}" for d in r.get("missing_declared", [])[:15])
    return f"{r.get('case')} {r.get('status')} errors={r.get('errors')} reason={r.get('reason')}\n{bad}\n{miss}"


# ---------------------------------------------------------------- 1. 母帶檔本身與語料(不需要真實 log)

def test_hero_master_is_20_files_plus_param_and_sha():
    v1 = GOLDEN / "hero" / "v1"
    files = pg.list_files(v1)
    products = [f for f in files if f.endswith((".json", ".md")) and "/" in f]
    assert len(products) == 20, products
    assert {f.split("/")[0] for f in products} == {"inventory", "params_874611a", "params_vs_vendor", "segments", "rate", "rate_lag3",
                                                   "balance", "yaw", "yaw_ge3m", "compare_self"}
    assert (v1 / "hero.param").read_bytes() and (v1 / "hero_bin.sha256").read_text(encoding="utf-8").startswith(real_logs.HERO.sha256)
    man = json.loads((v1 / "MANIFEST.json").read_text(encoding="utf-8"))
    assert man["bin"]["sha256"] == real_logs.HERO.sha256 and man["bin"]["size"] == real_logs.HERO.size
    assert man["param"]["sha256"] == real_logs.HERO_PARAM.sha256
    assert hashlib.sha256((v1 / "hero.param").read_bytes()).hexdigest() == real_logs.HERO_PARAM.sha256


def test_master_files_are_intact():
    """Hero / 引擎 A / (在的話)Copter 母帶的 sha256 與大小和清單相符:母帶不會被悄悄改掉再『通過』。"""
    assert pg.verify_masters() == []
    assert pg.engine_a_master_problems() == []


def test_corpus_windows_are_inside_the_data_span():
    assert pg.window_problems() == []
    corpus = pg.load_corpus()
    assert set(corpus["cases"]) == {"hero", *(f"copter{k}" for k in real_logs.COPTER_KEYS)}
    for name, case in corpus["cases"].items():
        assert real_logs.get(case["real_log"]).vehicle == ("quadplane" if name == "hero" else "multicopter")


def test_declaration_files_have_the_contract_shape():
    """宣告檔的形狀:Stage 2 起 E-TRUNC-N / E-SCALE-124 啟用(共用讀取器的兩個已宣告差異)、Stage 4 起 E-ARM-FIRST(逐項)與 S4-COPTER-VEHICLE(整檔 sha256 釘住)啟用、
    Stage 7 起 E-GEOM-SRC(balance 的 geometry_source:沒有框架資訊就不聲稱 Quad X 的出處)與 S7-COPTER-RATE-BALANCE(rate / balance / compare 的整檔釘住)啟用;
    Stage 8 起 S8-COPTER-YAW-COMPARE(yaw / compare 的整檔釘住)啟用;PID 規劃 S0 起 E-FW-463(Hero 與 syn_yaw 的 4.6.3 模式名／單位註記,逐項)啟用;
    允許新增的鍵只有 ``vehicle``(segments / rate / rate_lag3 / balance / yaw / yaw_ge3m / compare_self / params 頂層、inventory 每個 .bin 項目);讀取層的差異只有兩條規則。"""
    exp = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    assert exp["schema"] == 1 and set(exp["diffs"]) == {"E-TRUNC-N", "E-SCALE-124", "E-ARM-FIRST", "E-GEOM-SRC", "E-FW-463"}
    assert exp["active_ids"] == ["E-TRUNC-N", "E-SCALE-124", "E-ARM-FIRST", "E-GEOM-SRC", "E-FW-463"]
    syn_cases = {f"syn_{k}" for k in ("trunc_tail", "trunc_mid", "yaw")}
    stages = {"E-ARM-FIRST": "4f", "E-GEOM-SRC": "7", "E-FW-463": "pid-S0"}
    for did, spec in exp["diffs"].items():
        assert spec["stage"] == stages.get(did, "2b") and spec["summary"] and spec["entries"], did
        for e in spec["entries"]:
            assert {"case", "file", "kind", "op", "where", "old", "new"} <= set(e), (did, e)
            assert e["case"] in pg.load_corpus()["cases"] or e["case"] in syn_cases, e
            assert e["op"] in ("change", "add")
    assert json.loads((GOLDEN / "additive_keys.json").read_text(encoding="utf-8"))["EXPECTED_ADDED_KEYS"] == [
        "balance/balance.json::$.vehicle", "compare_self/compare.json::$.vehicle", "inventory/inventory.json::$.files[*].vehicle", "params_874611a/params.json::$.vehicle",
        "params_vs_vendor/params.json::$.vehicle", "rate/rate.json::$.vehicle", "rate_lag3/rate.json::$.vehicle", "segments/segments.json::$.vehicle",
        "yaw/yaw.json::$.vehicle", "yaw_ge3m/yaw.json::$.vehicle"]                                 # Stage 7:rate、rate_lag3、balance;Stage 8:yaw、yaw_ge3m、compare_self、兩個 params
    rd = json.loads((GOLDEN / "expected_reader_diffs.json").read_text(encoding="utf-8"))["expected_reader_diffs"]
    assert [x["kind"] for x in rd] == ["scale_division", "census_truncated_tail"]
    # E-TRUNC-N 的每個被截斷訊息:n 改變 + raw_count / truncated_tail 新增(inventory.json),外加 inventory.md 的一列
    tr = exp["diffs"]["E-TRUNC-N"]["entries"]
    per_msg: dict[tuple[str, str], list[str]] = {}
    for e in tr:
        if e["file"] == "inventory/inventory.json":
            msg = e["where"].split(".")[-2]
            per_msg.setdefault((e["case"], msg), []).append(e["where"].split(".")[-1])
    assert all(sorted(v) == ["n", "raw_count", "truncated_tail"] for v in per_msg.values()), per_msg
    assert len(per_msg) == 8 + 2 and len([e for e in tr if e["kind"] == "md"]) == 10                       # 8 個 SD 卡 Copter log + 2 個合成 log
    # E-ARM-FIRST:Hero segments 多一列 armed(JSON 一個新增元素 + Markdown 一行),不動其他任何東西
    arm = exp["diffs"]["E-ARM-FIRST"]["entries"]
    assert [(e["case"], e["file"], e["kind"], e["op"]) for e in arm] == [("hero", "segments/segments.json", "json", "add"), ("hero", "segments/segments.md", "md", "add")]
    row = arm[0]["new"]
    span = pg.load_corpus()["cases"]["hero"]["data_span_s"]
    assert arm[0]["where"] == "$.segments[0]" and row["kind"] == "armed" and round(row["start_s"], 2) == span[0] and row["fields"] == ["ARM.ArmState"]     # 起點 = log 資料起點
    assert row["end_s"] == pytest.approx(182.01, abs=0.005) and row["duration_s"] == row["end_s"] - row["start_s"]                                     # 終點 = 第一筆上鎖事件
    assert "| armed | 62.18 | 182.01 |" in arm[1]["new"]


def test_superseded_declaration_has_the_contract_shape():
    """整檔改寫的宣告(``superseded``):S4-COPTER-VEHICLE(Stage 4:機型感知刻意改寫了 Copter 的 inventory / segments 等,舊程式把 Copter 當 Plane 分析)、
    S7-COPTER-RATE-BALANCE(Stage 7:rate / balance / compare 又被機型感知改寫)與 S8-COPTER-YAW-COMPARE(Stage 8:yaw 的參數名 / 配平 / 視窗 / 空中桿脈衝與 compare 的 vehicle 鍵)。
    每個 case 逐檔釘住新輸出的 sha256;釘住的檔案必須是該 case 母帶裡真的存在的檔案,而且**每個檔案只被一個 id 釘住**(Stage 7 把 rate 家族從 S4 移到 S7,Stage 8 把 yaw / compare 移到 S8)。"""
    exp = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    ids = ["S4-COPTER-VEHICLE", "S7-COPTER-RATE-BALANCE", "S8-COPTER-YAW-COMPARE"]
    assert exp["active_superseded"] == ids and set(exp["superseded"]) == set(ids)
    s4, s7, s8 = (exp["superseded"][i] for i in ids)
    assert s4["stage"] == "4" and s4["summary"] and s4["reviewed"] and [m["to"] for m in s4["moved"]] == ids[1:]
    assert s7["stage"] == "7" and s7["summary"] and len(s7["reviewed"]) >= 5 and all(isinstance(x, str) and x for x in s7["reviewed"]) and [m["to"] for m in s7["moved"]] == ids[2:]
    assert s8["stage"] == "8" and s8["summary"] and len(s8["reviewed"]) >= 8 and all(isinstance(x, str) and x for x in s8["reviewed"]) and "moved" not in s8
    copt = json.loads((GOLDEN / "copter_pre" / "MANIFEST.json").read_text(encoding="utf-8"))["cases"]
    want_cases = {f"copter{k}" for k in real_logs.COPTER_KEYS}                                                     # 8 個 Copter log(含 121)
    assert set(s4["cases"]) == set(s7["cases"]) == set(s8["cases"]) == want_cases
    for case in want_cases:
        p4, p7, p8 = s4["cases"][case], s7["cases"][case], s8["cases"][case]
        assert not (set(p4) & set(p7)) and not (set(p4) & set(p8)) and not (set(p7) & set(p8)), case             # 每個檔案只被一個 id 釘住
        pins = {**p4, **p7, **p8}
        assert pins and set(pins) <= set(copt[case]["files"]) and len(pins) == 22, case                           # 22 個檔全被釘住(Copter 的每個產品都被機型感知改寫過)
        assert all(re.fullmatch(r"[0-9a-f]{64}", sha) for sha in pins.values()), case
        assert set(p4) == {"inventory/inventory.json", "inventory/inventory.md", "segments/segments.json", "segments/segments.md"}, case                 # Stage 4 的釘住:inventory / segments
        assert all(f.startswith(("rate", "balance")) for f in p7) and p7.get("rate/rate.json") and p7.get("balance/balance.json"), case                  # Stage 7 的釘住:rate 家族與 balance
        assert set(p8) == {f"{d}/{n}.{e}" for d, n in (("yaw", "yaw"), ("yaw_window", "yaw"), ("compare_self", "compare"), ("compare_self_rate", "compare")) for e in ("json", "md")}, case   # Stage 8 的釘住


def test_declared_catalogue_entries_point_at_pinned_masters():
    """E-TRUNC-N / E-SCALE-124 的每一條『舊值』必須真的在對應的母帶檔裡(目錄不會悄悄過期);op=add 的鍵在母帶裡必須**不存在**。
    合成 log 的母帶進版控(一定檢查);Copter 母帶不在(乾淨 clone)就略過那一條。"""
    exp = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    every = [e for spec in exp["diffs"].values() for e in spec["entries"]]
    checked = checked_real = 0
    for did, spec in exp["diffs"].items():
        for e in spec["entries"]:
            if e["kind"] == "json" and e["op"] == "change":
                e = {**e, "where": _master_where(e, every)}
            p = pg.declared_master_dir(e["case"]) / e["file"]
            if not p.exists():
                assert not e["case"].startswith("syn_"), e                                   # 合成母帶進版控,不該不見
                continue
            if e["kind"] == "md" and e["op"] == "add":
                assert e["old"] is None and e["where"] - 1 <= len(p.read_bytes().decode("utf-8").split("\n")), (did, e["file"], e["where"])
            elif e["kind"] == "md":
                assert p.read_bytes().decode("utf-8").split("\n")[e["where"] - 1] == e["old"], (did, e["file"], e["where"])   # 位元組層級:行尾含 \r
            else:
                cur = json.loads(p.read_text(encoding="utf-8"))
                toks = _tokens(e["where"])
                for tok in toks[:-1]:
                    cur = cur[tok[0]] if tok[0] else cur[int(tok[1])]
                last = toks[-1][0] or int(toks[-1][1])
                if e["op"] == "add":
                    assert e["old"] is None and ((last <= len(cur)) if isinstance(cur, list) else (last not in cur)), (did, e["file"], e["where"])      # 新增:陣列元素插在索引上;物件的鍵母帶裡不存在
                else:
                    assert cur[last] == e["old"], (did, e["file"], e["where"], cur[last])
            checked += 1
            checked_real += not e["case"].startswith("syn_")
    assert checked > 0
    if not checked_real:
        pytest.skip("Copter 母帶不在這台機器上(var/ 不進版控);合成 log 的條目已檢查")


def test_known_red_list_parses_and_names_exist():
    lines = [ln.split("#")[0].strip() for ln in (ROOT / "tests" / "KNOWN_RED.txt").read_text(encoding="utf-8").splitlines()]
    names = [ln for ln in lines if ln]
    assert names == ["tests/test_dflog.py::test_sim_sources_unchanged"]
    f, _, fn = names[0].partition("::")
    assert f"def {fn}(" in (ROOT / f).read_text(encoding="utf-8")


def test_data_manifest_document_matches_the_pins():
    doc = (ROOT / "docs" / "DATA_MANIFEST.md").read_text(encoding="utf-8")
    for lg in (*real_logs.LOGS.values(), real_logs.HERO_PARAM):
        assert lg.sha256 in doc and str(lg.size) in doc, lg.key
    for rel in pg.list_files(GOLDEN / "hero" / "v1"):
        if rel.endswith((".json", ".md")):
            assert rel.split("/")[0] in doc


# ---------------------------------------------------------------- 2. 比對引擎自己會抓錯(合成母帶)

def _write_tree(root: Path, json_obj: dict, md: str) -> None:
    (root / "x").mkdir(parents=True)
    (root / "x" / "x.json").write_text(json.dumps(json_obj, ensure_ascii=False, indent=1), encoding="utf-8")
    (root / "x" / "x.md").write_text(md, encoding="utf-8")


BASE = {"file": "a.bin", "n": 3, "v": [1.5, 2.5, {"k": 0.1}], "keys": {"a": 1, "b": 2}, "s": "x"}
BASE_MD = "# T\n\n| a | 1 |\n| b | 2 |\n"


def _diffs(tmp_path: Path, new_obj: dict, new_md: str = BASE_MD) -> list[dict]:
    a, b = tmp_path / "m", tmp_path / "n"
    _write_tree(a, BASE, BASE_MD)
    _write_tree(b, new_obj, new_md)
    return pg.compare_trees("syn", a, b)["diffs"]


def test_diff_engine_identical_trees_have_no_diffs(tmp_path):
    assert _diffs(tmp_path, BASE) == []


def test_diff_engine_detects_every_kind_of_change(tmp_path):
    d = copy.deepcopy(BASE)
    d["v"][0] = math.nextafter(1.5, 2.0)
    ds = _diffs(tmp_path / "ulp1", d)
    assert [(x["op"], x["where"], x["ulp"]) for x in ds] == [("change", "$.v[0]", 1.0)]
    d = copy.deepcopy(BASE)
    d["n"] = 3.0                                    # 3 -> 3.0:文字不同,型別變了
    assert [x["why"] for x in _diffs(tmp_path / "type", d)] == ["type"]
    d = copy.deepcopy(BASE)
    d["new"] = 1
    del d["s"]
    assert sorted((x["op"], x["where"]) for x in _diffs(tmp_path / "keys", d)) == [("add", "$.new"), ("remove", "$.s")]
    d = copy.deepcopy(BASE)
    d["keys"] = {"b": 2, "a": 1}
    assert [(x["op"], x["where"]) for x in _diffs(tmp_path / "order", d)] == [("reorder", "$.keys")]
    ds = _diffs(tmp_path / "md", BASE, "# T\n\n| a | 9 |\n| b | 2 |\n")
    assert [(x["kind"], x["op"], x["where"]) for x in ds] == [("md", "change", 3)]
    ds = _diffs(tmp_path / "mdadd", BASE, BASE_MD + "| c | 3 |\n")
    assert [x["op"] for x in ds] == ["add"] or [x["op"] for x in ds] == ["change", "add"]


def test_diff_engine_ignores_renames_table_everywhere(tmp_path):
    a, b = tmp_path / "m", tmp_path / "n"
    _write_tree(a, {"version_check": {"renames_table": "C:\\old\\x.json", "n": 1}}, "m\n")
    _write_tree(b, {"version_check": {"renames_table": "C:\\new\\y.json", "n": 1}}, "m\n")
    assert pg.compare_trees("syn", a, b)["diffs"] == []
    _write_tree(tmp_path / "c", {"version_check": {"renames_table": "C:\\new\\y.json", "n": 2}}, "m\n")
    assert [x["where"] for x in pg.compare_trees("syn", a, tmp_path / "c")["diffs"]] == ["$.version_check.n"]


def test_diff_engine_missing_and_extra_files(tmp_path):
    a, b = tmp_path / "m", tmp_path / "n"
    _write_tree(a, BASE, BASE_MD)
    _write_tree(b, BASE, BASE_MD)
    (b / "x" / "extra.md").write_text("e", encoding="utf-8")
    (a / "x" / "gone.md").write_text("g", encoding="utf-8")
    assert sorted((x["file"], x["op"]) for x in pg.compare_trees("syn", a, b)["diffs"]) == [("x/extra.md", "add"), ("x/gone.md", "remove")]


def test_modes_exact_ulp4_manifest_and_additive(tmp_path, monkeypatch):
    one = copy.deepcopy(BASE)
    one["v"][0] = math.nextafter(1.5, 2.0)
    five = copy.deepcopy(BASE)
    for _ in range(5):
        five["v"][0] = math.nextafter(five["v"][0], 2.0)
    d1, d5 = _diffs(tmp_path / "a", one), _diffs(tmp_path / "b", five)
    assert not pg.evaluate("syn", d1, "exact")["ok"]
    assert pg.evaluate("syn", d1, "ulp4")["ok"] and not pg.evaluate("syn", d5, "ulp4")["ok"]
    md = _diffs(tmp_path / "c", BASE, "# T\n\n| a | 9 |\n| b | 2 |\n")
    assert not pg.evaluate("syn", md, "ulp4")["ok"]                      # Markdown 在 ulp4 仍要位元相同
    # manifest:差異集合必須恰等於宣告
    decl = [{k: v for k, v in d.items() if k != "ulp"} for d in d5]
    monkeypatch.setattr(pg, "load_declared", lambda case: (decl if case == "syn" else [], ["T"]))
    assert pg.evaluate("syn", d5, "manifest")["ok"]
    assert not pg.evaluate("syn", [*d5, *md], "manifest")["ok"]           # 多一條(沒宣告)
    r = pg.evaluate("syn", [], "manifest")
    assert not r["ok"] and len(r["missing_declared"]) == 1               # 少一條(宣告了卻沒發生)
    monkeypatch.setattr(pg, "load_declared", lambda case: ([], []))
    assert pg.evaluate("syn", [], "manifest")["ok"]
    assert pg.evaluate("syn", d1, "manifest")["ok"] and not pg.evaluate("syn", d5, "manifest")["ok"]       # 沒宣告的浮點差 <= 4 ulp 是數值雜訊;5 ulp 就不是
    # additive:只有『新增的鍵』且符合模式才被允許
    added = copy.deepcopy(BASE)
    added["vehicle"] = {"kind": "x"}
    da = _diffs(tmp_path / "d", added)
    assert not pg.evaluate("syn", da, "exact")["ok"]
    monkeypatch.setattr(pg, "load_additive_patterns", lambda: [(pg._glob_re("x/*.json"), pg._glob_re("$.vehicle"))])
    ev = pg.evaluate("syn", da, "exact")
    assert ev["ok"] and ev["allowed_added"] == 1
    changed = copy.deepcopy(added)
    changed["n"] = 4
    assert not pg.evaluate("syn", _diffs(tmp_path / "e", changed), "exact")["ok"]   # 允許新增不等於允許改既有值
    assert pg._glob_re("$.a[*].b").match("$.a[12].b") and not pg._glob_re("$.a[*].b").match("$.a[x].b")


def _tokens(where: str) -> list[tuple[str, str]]:
    return re.findall(r"\.([^.\[\]]+)|\[(\d+)\]", where[1:] if where.startswith("$") else where)


def _master_where(e: dict, every: list[dict]) -> str:
    """差異引擎的 JSON 路徑用**新輸出**的索引:同一個陣列前面被插入元素(op=add)時,換回母帶的索引。"""
    where = e["where"]
    for a in every:
        if (a["case"], a["file"], a["kind"], a["op"]) != (e["case"], e["file"], "json", "add") or not str(a["where"]).endswith("]"):
            continue
        prefix, _, k = a["where"][:-1].rpartition("[")
        m = re.match(re.escape(prefix) + r"\[(\d+)\]", where)
        if m and int(m.group(1)) > int(k):
            where = f"{prefix}[{int(m.group(1)) - 1}]" + where[m.end():]
    return where


# 套用順序:JSON 新增先做(改動的路徑用新索引)、Markdown 改動先做(改動用母帶行號,新增用新行號)
_APPLY_ORDER = {("json", "add"): 0, ("json", "change"): 1, ("md", "change"): 2, ("md", "add"): 3}


def _apply_entry(root: Path, e: dict) -> None:
    """把一條宣告差異『套用』到母帶副本上(先確認舊值真的在那裡),模擬 Stage 2 之後的輸出。"""
    p = root / e["file"]
    if e["kind"] == "md":
        lines = p.read_bytes().decode("utf-8").split("\n")
        if e["op"] == "add":
            lines.insert(e["where"] - 1, e["new"])
        else:
            assert lines[e["where"] - 1] == e["old"]
            lines[e["where"] - 1] = e["new"]
        p.write_bytes("\n".join(lines).encode("utf-8"))
        return
    obj = json.loads(p.read_text(encoding="utf-8"))
    toks = _tokens(e["where"])
    cur = obj
    for t in toks[:-1]:
        cur = cur[t[0]] if t[0] else cur[int(t[1])]
    key = toks[-1][0] or int(toks[-1][1])
    if e["op"] == "add" and isinstance(cur, list):
        cur.insert(key, e["new"])
    elif e["op"] == "add":
        assert key not in cur
        cur[key] = e["new"]
    else:
        assert cur[key] == e["old"]
        cur[key] = e["new"]
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


_CATALOGUE_CASES = sorted({e["case"] for spec in json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))["diffs"].values() for e in spec["entries"]})


@pytest.mark.parametrize("case", _CATALOGUE_CASES)
def test_declared_catalogue_applies_to_the_master_and_manifest_mode_accepts_exactly_it(case, tmp_path, monkeypatch):
    """把 E-TRUNC-N / E-SCALE-124 / E-ARM-FIRST 的條目套用到母帶副本 = 模擬宣告之後的輸出:manifest 模式在 id 都啟用時通過、exact 失敗;
    少宣告一條或多出一條未宣告的差異都失敗——宣告機制在真實條目(含 md 行尾的 CR、JSON 路徑與新增的鍵)上端到端有效。"""
    exp = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    entries = [e for spec in exp["diffs"].values() for e in spec["entries"] if e["case"] == case]
    md = pg.declared_master_dir(case)
    if not md.exists():
        pytest.skip("Copter 母帶不在這台機器上(var/ 不進版控)")
    new = tmp_path / "new"
    shutil.copytree(md, new)
    for e in sorted(entries, key=lambda x: _APPLY_ORDER[(x["kind"], x["op"])]):
        _apply_entry(new, e)
    diffs = pg.compare_trees(case, md, new)["diffs"]
    assert len(diffs) == len(entries) and entries
    monkeypatch.setattr(pg, "load_declared", lambda c: ([x for x in entries if x["case"] == c], list(exp["diffs"])))
    assert pg.evaluate(case, diffs, "manifest")["ok"]
    assert not pg.evaluate(case, diffs, "exact")["ok"]
    monkeypatch.setattr(pg, "load_declared", lambda c: (entries[:-1], list(exp["diffs"])))                      # 少宣告一條
    assert not pg.evaluate(case, diffs, "manifest")["ok"]
    monkeypatch.setattr(pg, "load_declared", lambda c: (entries, list(exp["diffs"])))
    assert not pg.evaluate(case, diffs[:-1], "manifest")["ok"]                                                  # 宣告了卻沒發生


def test_real_expected_diffs_file_enforces_exactly_the_declared_entries():
    """沒有 monkeypatch 時,真實 EXPECTED_DIFFS.json 的 id 是啟用的:manifest 模式要求差異集合恰等於宣告(沒發生宣告的差異也失敗)。
    Hero 的宣告是 E-ARM-FIRST 那兩條加 E-FW-463 的 29 條;沒有宣告過的 case,任何差異都不被允許。"""
    entries, active = pg.load_declared("copter124")
    assert active == ["E-TRUNC-N", "E-SCALE-124", "E-ARM-FIRST", "E-GEOM-SRC", "E-FW-463"] and len(entries) == 6                     # 4 條 E-TRUNC-N(n、raw_count、truncated_tail、md 列)+ 2 條 E-SCALE-124
    assert {(e["file"], e["op"]) for e in entries} == {("inventory/inventory.json", "change"), ("inventory/inventory.json", "add"), ("inventory/inventory.md", "change"),
                                                       ("segments/segments.json", "change"), ("segments/segments.md", "change")}
    undeclared = [{"case": "copter124", "file": "x/x.json", "kind": "json", "op": "change", "where": "$.a", "old": 1, "new": 2}]
    assert not pg.evaluate("copter124", [], "manifest")["ok"]                                  # 宣告了卻沒發生:失敗
    assert not pg.evaluate("copter124", [*[dict(e) for e in entries], *undeclared], "manifest")["ok"]       # 多出一條沒宣告的:失敗
    assert pg.evaluate("copter124", [dict(e) for e in entries], "manifest")["ok"]
    hero_entries, _ = pg.load_declared("hero")
    assert [(e["file"], e["op"]) for e in hero_entries[:2]] == [("segments/segments.json", "add"), ("segments/segments.md", "add")]            # E-ARM-FIRST
    assert len(hero_entries) == 2 + 29 and {e["op"] for e in hero_entries[2:]} == {"change"}                                                  # E-FW-463:模式名／單位註記的改寫
    assert {e["file"] for e in hero_entries[2:]} == {"inventory/inventory.json", "inventory/inventory.md", "rate/rate.json", "rate_lag3/rate.json", "segments/segments.json", "segments/segments.md"}
    assert pg.evaluate("hero", [dict(e) for e in hero_entries], "manifest")["ok"] and not pg.evaluate("hero", [], "manifest")["ok"]       # 少一條(宣告了卻沒發生)也失敗
    hero_undeclared = [{**undeclared[0], "case": "hero"}]
    assert not pg.evaluate("hero", [*[dict(e) for e in hero_entries], *hero_undeclared], "manifest")["ok"]
    assert pg.evaluate("syn_flight", [], "manifest")["ok"] and not pg.evaluate("syn_flight", [{**undeclared[0], "case": "syn_flight"}], "manifest")["ok"]    # 沒有逐項宣告的 case 仍是 exact
    assert pg.default_mode() == "manifest"


# ---------------------------------------------------------------- 3. Hero 實機 log:重跑 20 個檔位元相同

@pytest.fixture(scope="module")
def hero_run(tmp_path_factory):
    if not real_logs.present("hero"):
        pytest.skip(real_logs.skip_reason("hero"))
    real_logs.require("hero", full=True)
    out = tmp_path_factory.mktemp("hero_golden")
    cwd = os.getcwd()
    res = pg.run_case("hero", out)
    assert os.getcwd() == cwd                                            # run_case 還原工作目錄
    return out, res


def test_hero_golden_reproduces_exactly_the_declared_changes(hero_run):
    """Hero 重跑 20 個檔:8 個位元相同(全部 Markdown);12 個檔不同,而且差異恰等於宣告——
    十個 json 的 ``vehicle`` 鍵(允許新增的鍵;Stage 7 起 rate、rate_lag3、balance,Stage 8 起 yaw、yaw_ge3m、compare_self、兩個 params 也有)、segments 多一列 armed(E-ARM-FIRST)、
    4.6.3 的模式名與單位註記(E-FW-463:inventory、segments、rate／rate_lag3 的 ROut 註記)。其餘 json 與 Markdown(含 yaw、compare、params)一個位元都不能變。"""
    out, res = hero_run
    assert res["errors"] == {}
    cmp = pg.compare_trees("hero", pg.master_dir(pg.load_corpus()["cases"]["hero"]), out)
    changed = sorted(f["file"] for f in cmp["files"] if f["status"] != "identical")
    assert cmp["n_files"] == 20 and changed == ["balance/balance.json", "compare_self/compare.json", "inventory/inventory.json", "inventory/inventory.md", "params_874611a/params.json", "params_vs_vendor/params.json",
                                                "rate/rate.json", "rate_lag3/rate.json", "segments/segments.json", "segments/segments.md", "yaw/yaw.json", "yaw_ge3m/yaw.json"], changed
    ev = pg.evaluate("hero", cmp["diffs"], pg.default_mode())
    assert ev["ok"] and ev["allowed_added"] == 10 and not ev["missing_declared"], _fmt({"case": "hero", **ev})
    veh_only = ("rate/rate.json", "rate_lag3/rate.json", "balance/balance.json", "yaw/yaw.json", "yaw_ge3m/yaw.json", "compare_self/compare.json", "params_874611a/params.json", "params_vs_vendor/params.json")
    adds = [d for d in cmp["diffs"] if d["file"] in veh_only and d["op"] == "add"]
    assert sorted((d["file"], d["where"], d["op"]) for d in adds) == sorted((f, "$.vehicle", "add") for f in veh_only)             # 這八個 json 新增的只有頂層 vehicle 一個鍵
    other = {(d["file"], d["where"]) for d in cmp["diffs"] if d["file"] in veh_only and d["op"] != "add" and not pg._ulp_noise(d)}   # 數值雜訊(<= 4 ulp)不算
    assert other == {(f, f"$.windows[{i}].axes.roll.output.note") for f in ("rate/rate.json", "rate_lag3/rate.json") for i in range(4)}   # 其餘只有 E-FW-463 的 ROut 註記
    assert not pg.evaluate("hero", cmp["diffs"], "exact")["ok"]
    # Markdown:segments.md 多一行(E-ARM-FIRST),其餘只有 E-FW-463 宣告的改行
    assert sorted((d["file"], d["op"]) for d in cmp["diffs"] if d["file"].endswith(".md") and d["op"] == "add") == [("segments/segments.md", "add")]


def test_hero_check_case_api(hero_run, tmp_path, monkeypatch):
    """check_case(公開入口,CLI / 閘門用的那條)在『重跑』結果等於母帶加宣告差異時回 ok(8/20 位元相同);重跑本身用上面已產生的輸出代替,不再跑第二次。"""
    out, res = hero_run
    monkeypatch.setattr(pg, "run_case", lambda name, dst, corpus=None, reader="path": (shutil.copytree(out, dst, dirs_exist_ok=True), res)[1])
    r = pg.check_case("hero", mode="manifest", work_dir=tmp_path / "w")
    assert r["status"] == "ok" and r["n_files"] == 20 and r["identical"] == 8 and r["superseded"] == 0 and r["n_diffs"] == 12 + 29 and r["allowed_added"] == 10, _fmt(r)
    assert pg.check_case("hero", mode="exact", work_dir=tmp_path / "w2")["status"] == "FAIL"


def test_tampered_hero_master_is_caught(hero_run, tmp_path):
    """母帶竄改 1 ulp:exact 失敗、ulp4 通過;改一個字元的 Markdown:兩者都失敗——比對引擎在真實資料上也有效。"""
    out, _ = hero_run
    fake = tmp_path / "master"
    shutil.copytree(GOLDEN / "hero" / "v1", fake)
    rj = fake / "rate" / "rate.json"
    obj = json.loads(rj.read_text(encoding="utf-8"))
    floats = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, path + [k])
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + [i])
        elif isinstance(o, float) and not math.isnan(o) and o != 0.0:
            floats.append(path)

    walk(obj, [])
    assert floats
    cur = obj
    for k in floats[0][:-1]:
        cur = cur[k]
    cur[floats[0][-1]] = math.nextafter(cur[floats[0][-1]], math.inf)
    rj.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    before = {d["where"] for d in pg.compare_trees("hero", GOLDEN / "hero" / "v1", out)["diffs"] if d["file"] == "rate/rate.json"}
    cmp = pg.compare_trees("hero", fake, out)
    rate_diffs = [d for d in cmp["diffs"] if d["file"] == "rate/rate.json" and d["where"] not in before]          # (宣告差異、vehicle 鍵與數值雜訊竄改前就有;這裡只看被竄改的那個浮點)
    assert len(rate_diffs) == 1 and rate_diffs[0]["ulp"] == 1.0
    assert not pg.evaluate("hero", rate_diffs, "exact")["ok"]
    assert pg.evaluate("hero", rate_diffs, "ulp4")["ok"]
    mdp = fake / "segments" / "segments.md"
    mdp.write_bytes(mdp.read_bytes().replace("事件".encode("utf-8"), "事故".encode("utf-8"), 1))
    cmp = pg.compare_trees("hero", fake, out)
    assert not pg.evaluate("hero", cmp["diffs"], "ulp4")["ok"]


def test_hero_raw_log_unchanged_by_golden_run(hero_run):
    assert real_logs.problems("hero", full=True) == []


# ---------------------------------------------------------------- 4. 引擎 A 文字母帶(Hero + log 124)

def test_engine_a_text_masters_are_bit_identical():
    if not (real_logs.present("hero") or real_logs.present("124")):
        pytest.skip("Hero 與 log 124 都不在這台機器上")
    rows = pg.engine_a_check()
    ran = [r for r in rows if r["status"] != "skipped"]
    assert ran, rows
    assert all(r["status"] == "ok" for r in ran), rows
    if real_logs.present("124"):
        seg = {r["name"]: r for r in rows}
        assert seg["124_seg1"]["report_bytes"] == 5478 and seg["124_seg2"]["report_bytes"] == 5154


# ---------------------------------------------------------------- 5. Copter 母帶(舊讀取器對真實 log 產生)

@pytest.mark.parametrize("name", ["copter120"])
def test_copter_small_golden_reproduces_bit_for_bit(name, tmp_path):
    case = pg.load_corpus()["cases"][name]
    if not real_logs.present(case["real_log"]):
        pytest.skip(real_logs.skip_reason(case["real_log"]))
    if not pg.master_dir(case).exists():
        pytest.skip("Copter 母帶(var/pid_advisor/golden_pre/)不在這台機器上")
    real_logs.require(case["real_log"], full=True)
    r = pg.check_case(name, mode="manifest", work_dir=tmp_path / "w")
    # Stage 4:機型感知刻意改寫了 Copter 的產品(S4-COPTER-VEHICLE,逐檔釘住新輸出的 sha256);Stage 7:rate / balance / compare 又被改寫(S7-COPTER-RATE-BALANCE);Stage 8:yaw / compare(S8-COPTER-YAW-COMPARE)。
    # log 120 的 22 個檔全部被改寫(包含 inventory 的 E-TRUNC-N 逐項宣告,已併入釘住的新輸出;Stage 4 時只有 balance_window/balance.md 的空表位元相同,
    # Stage 7 起連它也多了機型行與分群說明);沒有剩餘的差異
    assert r["status"] == "ok" and r["n_files"] == 22 and r["identical"] == 0 and r["superseded"] == 22 and r["n_diffs"] == 0, _fmt(r)
    assert pg.check_case(name, mode="exact", work_dir=tmp_path / "w2")["status"] == "FAIL"       # 差異確實存在:exact 不通過


if SLOW:   # 慢測試只在要求時才『存在』(用 skipif 會讓預設的 G-FAST 出現 7 個略過,而閘門要求 0 個略過)
    @pytest.mark.parametrize("name", ["copter117", "copter118", "copter119", "copter122", "copter123", "copter124", "copter121"])
    def test_copter_golden_reproduces_bit_for_bit(name, tmp_path):
        """PID_GOLDEN_SLOW=1:117~119、122~124(約 4 分鐘);PID_GOLDEN_SLOW=all 再加 121(1 GB,約 3 分鐘、峰值 RAM 約 4 GB)。"""
        case = pg.load_corpus()["cases"][name]
        if name == "copter121" and SLOW != "all":
            pytest.skip("121 要 PID_GOLDEN_SLOW=all")
        if not real_logs.present(case["real_log"]):
            pytest.skip(real_logs.skip_reason(case["real_log"]))
        if not pg.master_dir(case).exists():
            pytest.skip("Copter 母帶(var/pid_advisor/golden_pre/)不在這台機器上")
        real_logs.require(case["real_log"], full=True)
        r = pg.check_case(name, mode="manifest", work_dir=tmp_path / "w")
        assert r["status"] == "ok", _fmt(r)
        assert r["n_files"] == 22 and r["identical"] + r["superseded"] == 22 and r["superseded"] >= 18 and r["n_diffs"] == 0, _fmt(r)      # 機型感知改寫的檔逐檔釘住(S4 / S7 / S8)


# ---------------------------------------------------------------- 6. 陣列對齊(Stage 4:E-ARM-FIRST 在陣列中間 / 最前面插入一列)與整檔改寫(superseded)

LIST_BASE = {"segments": [{"k": "a", "v": 1}, {"k": "b", "v": 2}, {"k": "c", "v": 3}, {"k": "d", "v": 4}]}


def _list_diffs(tmp_path: Path, segs: list) -> list[tuple]:
    a, b = tmp_path / "m", tmp_path / "n"
    _write_tree(a, LIST_BASE, BASE_MD)
    _write_tree(b, {"segments": segs}, BASE_MD)
    return [(d["op"], d["where"], d.get("old"), d.get("new")) for d in pg.compare_trees("syn", a, b)["diffs"] if d["file"].endswith(".json")]


def test_list_diff_aligns_inserted_and_removed_elements(tmp_path):
    base = LIST_BASE["segments"]
    ins = {"k": "x", "v": 9}
    assert _list_diffs(tmp_path / "front", [ins, *base]) == [("add", "$.segments[0]", None, ins)]                    # 最前面插一列:一條新增(不是其後每一列都「改了」)
    assert _list_diffs(tmp_path / "mid", [*base[:2], ins, *base[2:]]) == [("add", "$.segments[2]", None, ins)]
    assert _list_diffs(tmp_path / "tail", [*base, ins]) == [("add", "$.segments[4]", None, ins)]                      # 尾端新增:與舊的索引比對結果相同
    assert _list_diffs(tmp_path / "del", [base[0], base[2], base[3]]) == [("remove", "$.segments[1]", base[1], None)]
    assert _list_diffs(tmp_path / "deltail", base[:3]) == [("remove", "$.segments[3]", base[3], None)]
    two = _list_diffs(tmp_path / "two", [ins, *base[:2], {"k": "y", "v": 8}, *base[2:]])
    assert two == [("add", "$.segments[0]", None, ins), ("add", "$.segments[3]", None, {"k": "y", "v": 8})]


def test_list_diff_pairs_changed_elements_and_keeps_same_length_behaviour(tmp_path):
    base = LIST_BASE["segments"]
    changed = [*base[:1], {"k": "b", "v": 22}, *base[2:]]
    assert _list_diffs(tmp_path / "same_len", changed) == [("change", "$.segments[1].v", 2, 22)]                      # 長度相同:仍照索引逐葉比(宣告過的路徑不變)
    both = [{"k": "x", "v": 0}, base[0], {"k": "b", "v": 22}, *base[2:]]                                           # 插入 + 改動:新增一條、改動一條,索引用新陣列
    assert _list_diffs(tmp_path / "both", both) == [("add", "$.segments[0]", None, {"k": "x", "v": 0}), ("change", "$.segments[2].v", 2, 22)]
    assert _list_diffs(tmp_path / "empty", []) == [("remove", f"$.segments[{i}]", base[i], None) for i in range(4)]


def _sup_tree(root: Path, body: str) -> Path:
    (root / "inventory").mkdir(parents=True)
    (root / "inventory" / "inventory.json").write_text(body, encoding="utf-8")
    (root / "rate").mkdir(parents=True)
    (root / "rate" / "rate.json").write_text("{}", encoding="utf-8")
    return root


def test_superseded_pin_accepts_exactly_the_pinned_bytes(tmp_path, monkeypatch):
    master, new = _sup_tree(tmp_path / "m", '{"a": 1}'), _sup_tree(tmp_path / "n", '{"a": 2}')
    pin = hashlib.sha256((new / "inventory" / "inventory.json").read_bytes()).hexdigest()
    monkeypatch.setattr(pg, "load_superseded", lambda case: {"inventory/inventory.json": {"id": "S", "sha256": pin}} if case == "c" else {})
    cmp = pg.compare_trees("c", master, new)
    assert [d["file"] for d in cmp["diffs"]] == ["inventory/inventory.json"]
    out, missing = pg.apply_superseded("c", cmp, new)
    assert out["diffs"] == [] and missing == [] and out["superseded_files"] == ["inventory/inventory.json"]
    assert {f["file"]: f["status"] for f in out["files"]} == {"inventory/inventory.json": "superseded", "rate/rate.json": "identical"}
    assert pg.apply_superseded("other", cmp, new)[0] is cmp                                              # 沒有宣告的 case:原樣
    # 多動一個位元 → pin 不符,差異照留(外加一條 pin_mismatch),manifest 判定失敗
    (new / "inventory" / "inventory.json").write_text('{"a": 3}', encoding="utf-8")
    out, missing = pg.apply_superseded("c", pg.compare_trees("c", master, new), new)
    assert missing == [] and {d["op"] for d in out["diffs"]} == {"change", "pin_mismatch"} and not pg.evaluate("c", out["diffs"], "manifest")["ok"]


def test_superseded_declared_but_unchanged_or_missing_is_a_failure(tmp_path, monkeypatch):
    master, new = _sup_tree(tmp_path / "m", '{"a": 1}'), _sup_tree(tmp_path / "n", '{"a": 1}')
    sha = hashlib.sha256(b"x").hexdigest()
    monkeypatch.setattr(pg, "load_superseded", lambda case: {"inventory/inventory.json": {"id": "S", "sha256": sha}, "gone/x.json": {"id": "S", "sha256": sha}})
    out, missing = pg.apply_superseded("c", pg.compare_trees("c", master, new), new)
    assert sorted(m["file"] for m in missing) == ["gone/x.json", "inventory/inventory.json"] and out["diffs"] == []        # 宣告了卻沒改 / 檔案不見 = 『宣告了卻沒出現』


def test_superseded_is_only_applied_in_manifest_mode_and_unknown_ids_are_rejected(tmp_path, monkeypatch):
    spec = json.loads((GOLDEN / "EXPECTED_DIFFS.json").read_text(encoding="utf-8"))
    bad = tmp_path / "ed.json"
    bad.write_text(json.dumps({**spec, "active_superseded": ["NOPE"]}), encoding="utf-8")
    monkeypatch.setattr(pg, "EXPECTED_DIFFS_PATH", bad)
    with pytest.raises(SystemExit, match="NOPE"):
        pg.load_superseded("copter120")
