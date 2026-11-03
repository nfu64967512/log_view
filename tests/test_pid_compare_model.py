"""『比較』頁的資料模型 ``ui/pid/compare_model.py``(Stage 11,套件 A3;不含 Qt)的測試。

設計(design_v2 §2.5、§7.3;決定 D2、D10、D12):
* 修改前基準的驗證(D12b):別的產物、缺鍵的舊 / 壞 JSON、讀不到的檔案 → 一句可讀的 ``CompareInputError``,不是 traceback;Hero 的 rate.json 原樣通過。
* 手動配對(D12):只改**副本**的標籤(``EXCLUDE`` 移除視窗),分析器 ``compare.compare`` 不變;改名衝突大聲失敗。
* 檢視模型:數字全取自分析器(不重算;延遲 / LIMIT 沒有相對差),箭頭是中性符號,沒有顏色欄位;條件 chip 只有 within / flagged / unchecked(沒有 ok);
  『重量、風、輸出裕度沒檢查』永遠顯示。
* 延遲:『※運動學』用追蹤頁的規則(D2,從兩份 rate 結果讀);延遲設定不同(命令列 rate_lag3 的 ``max_lag_s=3`` 對 GUI 的 0.5)⇒ 整欄變灰並寫原因。

資料:Hero 黃金母帶(``tests/golden/hero/v1/rate*``,唯讀)與 Hero 實機 log 的現場 rate 結果(``real_logs.require("hero")``;約 0.4 s)。
"""

from __future__ import annotations

import ast
import copy
import json
import os
import re
import sys
from dataclasses import asdict, fields
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import pid_types as PT  # noqa: E402
from pid_advisor import api, compare  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui.pid import compare_model as cm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden" / "hero" / "v1"
RATE_JSON = GOLDEN / "rate" / "rate.json"
LAG3_JSON = GOLDEN / "rate_lag3" / "rate.json"
HERO_LABELS = ("QSTABILIZE", "QHOVER", "QLOITER", "QLOITER #2")
EXPECTED_CELLS = [(a, m) for a in ("roll", "pitch", "yaw") for m in ("rmse", "lag_s", "limit_frac")]


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rate() -> dict:
    """Hero 的 rate 黃金母帶(GUI 的預設 ``max_lag_s=0.5``;舊格式,沒有 ``vehicle`` 鍵)。每個測試拿深拷貝,不會互相影響。"""
    return _load(RATE_JSON)


@pytest.fixture(scope="module")
def lag3() -> dict:
    """命令列的 ``rate --max-lag 3`` 基準(``max_lag_s=3``;yaw 延遲在 QSTABILIZE / QHOVER / QLOITER #2 可採信且約 1/4 週期)。"""
    return _load(LAG3_JSON)


@pytest.fixture(scope="module")
def live_rate() -> dict:
    """Hero 實機 log 的現場 rate 結果(與 GUI 的 J2 相同:預設視窗、``max_lag_s=0.5``;有 ``vehicle`` 鍵)。"""
    path = real_logs.require("hero")
    return api.run_rate(str(path)).data


def _window(r: dict, label: str) -> dict:
    return next(w for w in r["windows"] if w["label"] == label)


def _row(view: cm.CompareView, label: str) -> cm.RowView:
    return next(r for r in view.rows if r.label == label)


def _module_assigns(path: Path, names: set[str]) -> dict:
    """模組層級 ``NAME = <常值>`` 的值(只讀原始碼,不匯入——追蹤頁是 Qt 模組)。"""
    out = {}
    for n in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in names:
            out[n.targets[0].id] = ast.literal_eval(n.value)
    return out


# ================================================================ 1. 結構與釘住的常數

def test_compare_model_is_qt_free_stdlib_only_and_offline():
    src_path = ROOT / "ui" / "pid" / "compare_model.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    tops = {n.split(".")[0] for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom)) and getattr(node, "level", 0) == 0
            for n in ([a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""])}
    assert tops <= set(sys.stdlib_module_names) | {"__future__"}, sorted(tops - set(sys.stdlib_module_names))
    assert not [n for n in ast.walk(tree) if isinstance(n, (ast.ImportFrom,)) and n.level]            # 連相對匯入都沒有
    assert not [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print"]
    # import 閉包(含父套件):只有 ui / ui.pid / 它自己,三個都不含 Qt / matplotlib / pid_advisor
    closure = ps.import_closure(("ui.pid.compare_model",))
    assert set(closure) == {"ui", "ui.pid", "ui.pid.compare_model"}, sorted(closure)
    for m, f in closure.items():
        mods = {n.split(".")[0] for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))) if isinstance(node, (ast.Import, ast.ImportFrom))
                for n in ([a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""])}
        assert not (mods & {"PyQt6", "matplotlib", "pid_advisor", "numpy"}), (m, mods)
    assert ps.sites(src_path.read_text(encoding="utf-8")) == {}                                      # 沒有任何連線 / 行程 / 網路入口
    assert ps.qt_violations(src_path.read_text(encoding="utf-8")) == []


def test_constants_are_pinned_to_their_sources(rate):
    assert cm.METRICS == compare.METRICS
    assert cm.AXES == PT.AXES
    trk = _module_assigns(ROOT / "ui" / "pid" / "pages" / "tracking.py", {"KINEMATIC", "AXIS_NAME"})
    assert cm.KINEMATIC == trk["KINEMATIC"] == "※運動學"
    assert cm.AXIS_NAME == trk["AXIS_NAME"]
    c = api.run_compare(rate, rate).data
    assert cm.CAVEAT in compare.to_report(c)                                                        # 分析器的報告文字真的有這句(資料裡沒有)
    # 每一個分析器會比的條件欄位(兩個油門家族 + 高度)都有短名稱;不認得的欄位回原名
    for fam in ("qtun", "ctun"):
        for k in [*compare.comparability_for(fam), *compare.ALT_FIELDS]:
            assert k in cm.FIELD_TEXT and cm.field_text(k) == cm.FIELD_TEXT[k] and cm.FIELD_TEXT[k], k
    assert cm.field_text("xtun_thh_mean") == "懸停油門" and cm.field_text("xtun_tho_mean") == "油門"
    assert cm.field_text("something_new") == "something_new"
    assert cm.FIELD_TEXT["bat_volt_mean"] == "電壓" and cm.FIELD_TEXT["alt_median_m"] == "高度" and cm.FIELD_TEXT["yaw_target_rms_dps"] == "Yaw 指令量"
    assert cm.CELL_METRICS == ("rmse", "lag_s", "limit_frac") and set(cm.CELL_METRIC_TEXT) == set(cm.CELL_METRICS)
    assert cm.COND_STATES == ("within", "flagged", "unchecked") and "ok" not in cm.COND_STATES
    assert cm.ORIGINS == ("current", "file", "bin") and set(cm.ORIGIN_TEXT) == set(cm.ORIGINS)
    assert "\x00" in cm.EXCLUDE and issubclass(cm.CompareInputError, ValueError)


# ================================================================ 2. 基準的驗證與載入(D12b)

def _write_json(tmp: Path, name: str, obj) -> Path:
    p = tmp / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def _mutated(rate: dict, fn) -> dict:
    r = copy.deepcopy(rate)
    fn(r)
    return r


#: (案例 id, 產生檔案的函式 (tmp, rate) → 路徑, 訊息裡應有的字)
BAD_CASES = [
    ("yaw_json", lambda tmp, r: GOLDEN / "yaw" / "yaw.json", "這是 yaw.json"),
    ("balance_json", lambda tmp, r: GOLDEN / "balance" / "balance.json", "這是 balance.json"),
    ("segments_json", lambda tmp, r: GOLDEN / "segments" / "segments.json", "這是 segments.json"),
    ("compare_json", lambda tmp, r: GOLDEN / "compare_self" / "compare.json", "這是 compare.json"),
    ("inventory_json", lambda tmp, r: GOLDEN / "inventory" / "inventory.json", "這是 inventory.json"),
    ("params_json", lambda tmp, r: GOLDEN / "params_874611a" / "params.json", "這是 params.json"),
    ("top_level_list", lambda tmp, r: _write_json(tmp, "list.json", [r]), "最外層必須是物件"),
    ("top_level_number", lambda tmp, r: _write_json(tmp, "num.json", 3), "最外層必須是物件"),
    ("no_windows", lambda tmp, r: _write_json(tmp, "nowin.json", {"file": "x.bin", "params": {}}), "沒有 windows 清單"),
    ("missing_conditions", lambda tmp, r: _write_json(tmp, "nocond.json", _mutated(r, lambda d: d["windows"][1].pop("conditions"))),
     "第 2 個視窗(QHOVER)缺 conditions"),
    ("missing_yaw_tracking", lambda tmp, r: _write_json(tmp, "notrack.json", _mutated(r, lambda d: d["windows"][0]["axes"]["yaw"].pop("tracking"))),
     "第 1 個視窗(QSTABILIZE)缺 axes.yaw.tracking"),
    ("missing_pitch_axis", lambda tmp, r: _write_json(tmp, "noaxis.json", _mutated(r, lambda d: d["windows"][3]["axes"].pop("pitch"))),
     "第 4 個視窗(QLOITER #2)缺 axes.pitch"),
    ("missing_roll_lag", lambda tmp, r: _write_json(tmp, "nolag.json", _mutated(r, lambda d: d["windows"][2]["axes"]["roll"].pop("lag"))),
     "缺 axes.roll.lag"),
    ("tracking_metric_string", lambda tmp, r: _write_json(tmp, "str.json", _mutated(r, lambda d: d["windows"][0]["axes"]["roll"]["tracking"].update(rmse="6.8"))),
     "axes.roll.tracking.rmse 不是數字(是字串)"),
    ("tracking_metric_bool", lambda tmp, r: _write_json(tmp, "bool.json", _mutated(r, lambda d: d["windows"][0]["axes"]["roll"]["tracking"].update(corr=True))),
     "axes.roll.tracking.corr 不是數字(是布林值)"),
    ("lag_string", lambda tmp, r: _write_json(tmp, "lagstr.json", _mutated(r, lambda d: d["windows"][0]["axes"]["yaw"]["lag"].update(lag_s="0.5"))),
     "axes.yaw.lag.lag_s 不是數字"),
    ("pid_limit_string", lambda tmp, r: _write_json(tmp, "pidstr.json", _mutated(r, lambda d: d["windows"][0]["axes"]["yaw"]["pid"].update(limit_frac="1%"))),
     "axes.yaw.pid.limit_frac 不是數字"),
    ("pid_not_object", lambda tmp, r: _write_json(tmp, "pidlist.json", _mutated(r, lambda d: d["windows"][0]["axes"]["yaw"].update(pid=[1]))),
     "axes.yaw.pid 不是物件(是清單)"),
    ("duration_string", lambda tmp, r: _write_json(tmp, "dur.json", _mutated(r, lambda d: d["windows"][0].update(duration_s="40 s"))),
     "duration_s 不是數字"),
    ("missing_label", lambda tmp, r: _write_json(tmp, "nolabel.json", _mutated(r, lambda d: d["windows"][0].pop("label"))), "第 1 個視窗缺 label"),
    ("window_not_object", lambda tmp, r: _write_json(tmp, "winstr.json", _mutated(r, lambda d: d["windows"].append("QLOITER"))), "第 5 個視窗不是物件"),
    ("empty_windows", lambda tmp, r: _write_json(tmp, "empty.json", _mutated(r, lambda d: d.update(windows=[]))),
     "沒有任何分析視窗(沒有 BAT"),
    ("error_result", lambda tmp, r: _write_json(tmp, "error.json", {"file": "x.bin", "error": "不支援的機型（固定翼）：沒有 VTOL", "unsupported": True, "windows": []}),
     "這份 rate 結果是分析失敗/不適用:不支援的機型"),
    ("duplicate_labels", lambda tmp, r: _write_json(tmp, "dup.json", _mutated(r, lambda d: d["windows"][2].update(label="QHOVER"))), "視窗標籤重複:QHOVER"),
    ("label_is_exclude", lambda tmp, r: _write_json(tmp, "excl.json", _mutated(r, lambda d: d["windows"][0].update(label=cm.EXCLUDE))), "保留字"),
    ("bad_json", lambda tmp, r: (tmp / "bad.json").write_text('{\n "windows": [\n  {"label": "QHOVER",\n', encoding="utf-8") and tmp / "bad.json",
     "JSON 格式錯誤(第 "),
    ("non_utf8", lambda tmp, r: (tmp / "big5.json").write_bytes('{"windows": [], "note": "修改前"}'.encode("cp950")) and tmp / "big5.json", "不是 UTF-8 文字檔"),
    ("utf16", lambda tmp, r: (tmp / "u16.json").write_bytes(json.dumps(r).encode("utf-16")) and tmp / "u16.json", "不是 UTF-8 文字檔"),
    ("missing_file", lambda tmp, r: tmp / "nope.json", "讀不到檔案"),
    ("directory", lambda tmp, r: (tmp / "adir.json").mkdir() or tmp / "adir.json", "讀不到檔案"),
]


@pytest.mark.parametrize("case", BAD_CASES, ids=[c[0] for c in BAD_CASES])
def test_validate_rate_rejects_with_readable_messages(case, rate, tmp_path):
    _cid, make, want = case
    path = make(tmp_path, rate)
    with pytest.raises(cm.CompareInputError) as ei:
        cm.load_rate_json(path)
    msg = str(ei.value)
    assert msg and "Traceback" not in msg and "KeyError" not in msg and "\x00" not in msg, msg
    assert msg.startswith(f"{Path(path).name}:"), msg                                               # 訊息以檔名開頭(GUI 直接顯示)
    assert want in msg, msg
    assert len(msg.splitlines()) == 1, msg                                                           # 一句話,不是多行的 traceback
    assert ei.value.__cause__ is None and (ei.value.__context__ is None or ei.value.__suppress_context__)   # 不帶原本的例外鏈


def test_the_analyzer_really_crashes_on_what_the_validator_rejects(rate):
    """驗證器擋下的缺鍵,分析器本身會變成 ``KeyError``(所以 GUI 不能直接把載入的 JSON 丟給 ``compare.compare``)。"""
    for fn in (lambda d: d["windows"][1].pop("conditions"), lambda d: d["windows"][0]["axes"]["yaw"].pop("tracking"),
               lambda d: d["windows"][2]["axes"]["roll"].pop("lag"), lambda d: d["windows"][0].pop("duration_s")):
        bad = _mutated(rate, fn)
        with pytest.raises(KeyError):
            compare.compare(bad, rate)
        with pytest.raises(cm.CompareInputError):
            cm.validate_rate(bad)
    with pytest.raises(cm.CompareInputError, match="^rate 結果:最外層必須是物件"):                   # 沒給 source:訊息以『rate 結果』開頭
        cm.validate_rate(None)
    with pytest.raises(cm.CompareInputError, match="^修改後:"):
        cm.validate_rate([], source="修改後")


def test_hero_golden_rate_passes_unchanged(rate, lag3, live_rate, tmp_path):
    for p in (RATE_JSON, LAG3_JSON):
        before = p.read_bytes()
        obj = cm.load_rate_json(p)
        assert obj == _load(p) and p.read_bytes() == before                                           # 原樣(值相同),檔案沒被碰
        assert cm.labels_of(obj) == HERO_LABELS
    for r in (rate, lag3, live_rate):
        snap = copy.deepcopy(r)
        assert cm.validate_rate(r, source="x") is r                                                  # 同一個物件,不複製
        assert r == snap                                                                             # 也不修改
    assert cm.labels_of(live_rate) == HERO_LABELS and live_rate["vehicle"]["kind"] == "quadplane"
    # UTF-8 BOM(記事本存檔)也收
    bom = tmp_path / "bom_rate.json"
    bom.write_bytes(b"\xef\xbb\xbf" + RATE_JSON.read_bytes())
    assert cm.load_rate_json(bom) == rate
    assert cm.labels_of({}) == () and cm.labels_of({"windows": "x"}) == () and cm.labels_of(None) == ()


def test_make_baseline_holds_a_plain_round_tripped_copy(rate, live_rate):
    b = cm.make_baseline(live_rate, "current", "2026-10-26 15-32-54.bin", "C:/logs/2026-10-26 15-32-54.bin")
    assert b.origin == "current" and b.name == "2026-10-26 15-32-54.bin" and b.path.endswith(".bin") and b.labels == HERO_LABELS
    assert b.rate == cm.roundtrip(live_rate) and b.rate is not live_rate
    assert b.rate["windows"][0] is not live_rate["windows"][0]
    orig = copy.deepcopy(rate)
    bf = cm.make_baseline(orig, "file", "rate.json", str(RATE_JSON))
    orig["windows"][0]["label"] = "changed"                                                          # 原本的物件之後怎麼改都不影響基準
    orig["windows"][0]["axes"]["roll"]["tracking"]["rmse"] = -1.0
    assert bf.rate == rate and bf.labels == HERO_LABELS and bf.origin == "file" and bf.path == str(RATE_JSON)

    def plain(o) -> bool:
        if isinstance(o, dict):
            return all(isinstance(k, str) and plain(v) for k, v in o.items())
        if isinstance(o, list):
            return all(plain(v) for v in o)
        return o is None or isinstance(o, (str, int, float, bool))

    assert plain(b.rate)                                                                             # 只有 JSON 型別(D10:不帶 session / index / 陣列)
    assert "rate=" not in repr(b)                                                                    # repr 不印整份結果
    with pytest.raises(ValueError) as ei:
        cm.make_baseline(rate, "nope", "x")
    assert type(ei.value) is ValueError
    with pytest.raises(cm.CompareInputError, match="^other.bin:沒有任何分析視窗"):                  # 另一份 .bin 沒有視窗:可讀的訊息,以檔名開頭
        cm.make_baseline({**rate, "windows": []}, "bin", "other.bin", "C:/x/other.bin")
    with pytest.raises(cm.CompareInputError, match="^另一份 .bin:"):
        cm.make_baseline({"windows": []}, "bin", "")


def test_roundtrip_matches_the_cli_serialisation(live_rate, tmp_path):
    """``roundtrip`` 的值 == 命令列寫出的 rate.json 讀回來的值(``api.write_files`` 的序列化)。"""
    jp, _ = api.write_files(tmp_path / "out", "rate", live_rate, "")
    assert cm.roundtrip(live_rate) == json.loads(jp.read_text(encoding="utf-8"))
    assert cm.roundtrip({"t": (1, 2), "p": Path("a/b"), "x": None}) == {"t": [1, 2], "p": str(Path("a/b")), "x": None}


# ================================================================ 3. 手動配對(D12)

def test_relabel_is_a_copy_excludes_and_refuses_collisions(rate):
    before_labels = cm.labels_of(rate)
    snap = copy.deepcopy(rate)
    out, ex = cm.relabel(rate, {"QLOITER": "QLOITER #2", "QLOITER #2": cm.EXCLUDE}, before_labels)
    assert cm.labels_of(out) == ("QSTABILIZE", "QHOVER", "QLOITER #2") and ex == ("QLOITER #2",)
    assert rate == snap                                                                              # 原本的沒被改
    moved = _window(out, "QLOITER #2")
    assert moved == {**_window(rate, "QLOITER"), "label": "QLOITER #2"}                              # 內容是修改後的 QLOITER,只換標籤
    assert all(w is not v for w in out["windows"] for v in rate["windows"]) and out["windows"] is not rate["windows"]
    assert {k: v for k, v in out.items() if k != "windows"} == {k: v for k, v in rate.items() if k != "windows"}
    # 沒有配對表 = 深拷貝
    for m in (None, {}):
        plain, ex0 = cm.relabel(rate, m, before_labels)
        assert plain == rate and plain is not rate and plain["windows"][0] is not rate["windows"][0] and ex0 == ()
    # 全部排除:視窗清單變空,排除清單依修改後視窗的順序
    out, ex = cm.relabel(rate, dict.fromkeys(reversed(HERO_LABELS), cm.EXCLUDE), before_labels)
    assert out["windows"] == [] and ex == HERO_LABELS
    # 衝突:沒配對的 QLOITER #2 保留原名,QLOITER 又被配到 QLOITER #2
    with pytest.raises(cm.CompareInputError, match="兩個修改後視窗配到同一個修改前視窗:QLOITER #2"):
        cm.relabel(rate, {"QLOITER": "QLOITER #2"}, before_labels)
    with pytest.raises(cm.CompareInputError, match="兩個修改後視窗配到同一個修改前視窗:QHOVER"):
        cm.relabel(rate, {"QLOITER": "QHOVER", "QLOITER #2": "QHOVER", "QHOVER": cm.EXCLUDE}, before_labels)
    with pytest.raises(cm.CompareInputError, match="修改後沒有的視窗:FBWA"):
        cm.relabel(rate, {"FBWA": "QHOVER"}, before_labels)
    with pytest.raises(cm.CompareInputError, match="配到修改前沒有的視窗:QLAND"):
        cm.relabel(rate, {"QHOVER": "QLAND"}, before_labels)
    assert rate == snap                                                                              # 失敗也不留半套修改


def test_default_mapping_and_manual_labels(rate):
    assert cm.default_mapping(("QHOVER", "A", "QLOITER"), ("QLOITER", "QHOVER")) == {"QHOVER": "QHOVER", "A": cm.EXCLUDE, "QLOITER": "QLOITER"}
    assert list(cm.default_mapping(("b", "a"), ())) == ["b", "a"]                                     # 依修改後視窗的順序
    assert cm.manual_labels({"QLOITER": "QLOITER #2", "QHOVER": "QHOVER", "X": cm.EXCLUDE, "B": "A"}) == ("A", "QLOITER #2")
    assert cm.manual_labels(None) == () and cm.manual_labels({}) == ()
    # 標籤完全不同的兩份(例:另一個人的 rate.json 改過標籤):自動配對 0 列 → 需要手動配對,而不是空頁
    before = _mutated(rate, lambda d: [w.update(label="第一趟 " + w["label"]) for w in d["windows"]])
    c = compare.compare(before, rate)
    v = cm.compare_view(c, before, rate)
    assert v.rows == () and v.needs_pairing and v.unmatched_before == tuple(sorted("第一趟 " + x for x in HERO_LABELS))
    assert set(cm.default_mapping(cm.labels_of(rate), cm.labels_of(before)).values()) == {cm.EXCLUDE}
    mapping = {lab: "第一趟 " + lab for lab in HERO_LABELS}
    after, ex = cm.relabel(rate, mapping, cm.labels_of(before))
    c2 = compare.compare(before, after)
    v2 = cm.compare_view(c2, before, after, mapping=mapping, excluded=ex)
    assert len(v2.rows) == 4 and all(r.manual and r.comparable for r in v2.rows) and v2.n_flagged == 0
    assert not v2.needs_pairing and v2.unmatched_before == () and v2.unmatched_after == () and v2.excluded == ()
    auto = cm.compare_view(compare.compare(rate, rate), rate, rate)
    for r2 in v2.rows:                                                                               # 改名的副本內容沒變:數字與自比相同
        r1 = _row(auto, r2.label.removeprefix("第一趟 "))
        assert [(x.text, x.before, x.after) for x in r2.cells] == [(x.text, x.before, x.after) for x in r1.cells]
        assert not r1.manual


def test_edit_pairing_repairs_an_auto_matched_window(rate):
    """自動配對也能重配(spec-lens 3):修改後的 QLOITER → 修改前的 QLOITER #2,修改後的 QLOITER #2 排除。"""
    mapping = {**cm.default_mapping(HERO_LABELS, HERO_LABELS), "QLOITER": "QLOITER #2", "QLOITER #2": cm.EXCLUDE}
    after, ex = cm.relabel(rate, mapping, HERO_LABELS)
    c = compare.compare(rate, after)
    v = cm.compare_view(c, rate, after, mapping=mapping, excluded=ex)
    assert [r.label for r in v.rows] == ["QHOVER", "QLOITER #2", "QSTABILIZE"]
    assert [r.label for r in v.rows if r.manual] == ["QLOITER #2"]
    assert v.unmatched_before == ("QLOITER",) and v.unmatched_after == () and v.excluded == ("QLOITER #2",) and not v.needs_pairing
    row = _row(v, "QLOITER #2")                                                                      # 修改前 5.4 m 對修改後 0.6 m:高度條件被標出來
    assert not row.comparable and v.n_flagged == 1 and row.flagged_text.startswith("▲ 條件可能不可比") and "高度" in row.flagged_text
    assert {ch.field for ch in row.conditions if ch.state == "flagged"} == set(next(r for r in c["rows"] if r["label"] == "QLOITER #2")["flagged"])
    # 還原自動配對:四列都是同名配對
    v0 = cm.compare_view(compare.compare(rate, rate), rate, rate, mapping=None)
    assert [r.label for r in v0.rows] == sorted(HERO_LABELS) and not any(r.manual for r in v0.rows) and v0.excluded == ()


def test_needs_pairing(rate):
    assert cm.needs_pairing({"refused": False, "unmatched_before": ["A"], "unmatched_after": ["B"]})
    assert not cm.needs_pairing({"refused": True, "unmatched_before": ["A"], "unmatched_after": ["B"]})
    assert not cm.needs_pairing({"unmatched_before": ["A"], "unmatched_after": []})
    assert not cm.needs_pairing({"unmatched_before": [], "unmatched_after": ["B"]})
    assert not cm.needs_pairing({})
    assert not cm.needs_pairing(compare.compare(rate, rate))
    one_side = compare.compare(rate, _mutated(rate, lambda d: d["windows"].pop()))                     # 只有修改前多一個:照比,不強迫配對
    assert one_side["unmatched_before"] == ["QLOITER #2"] and not cm.needs_pairing(one_side)
    both = compare.compare(rate, _mutated(rate, lambda d: d["windows"][3].update(label="QLOITER #3")))
    assert cm.needs_pairing(both) and cm.compare_view(both, rate, rate).needs_pairing


def test_lag_settings_mismatch_reads_the_json(rate, lag3):
    assert cm.lag_settings_mismatch(rate, rate) == "" and cm.lag_settings_mismatch(lag3, lag3) == ""
    assert cm.lag_settings_mismatch(lag3, rate) == "延遲設定不同(修改前 max_lag_s 3、修改後 0.5)"
    assert cm.lag_settings_mismatch(rate, lag3) == "延遲設定不同(修改前 max_lag_s 0.5、修改後 3)"
    old = _mutated(rate, lambda d: d.pop("params"))
    assert cm.lag_settings_mismatch(old, rate) == cm.lag_settings_mismatch(rate, old) == "其中一份沒有記錄延遲設定(舊格式)"
    assert cm.lag_settings_mismatch(_mutated(rate, lambda d: d.update(params="x")), rate) == "其中一份沒有記錄延遲設定(舊格式)"
    tgt = _mutated(lag3, lambda d: d["params"].update(min_target_rms_dps=5.0))
    msg = cm.lag_settings_mismatch(rate, tgt)
    assert "修改前 max_lag_s 0.5、修改後 3" in msg and "修改前 min_target_rms_dps 3、修改後 5" in msg
    assert cm.lag_settings_mismatch(rate, _mutated(rate, lambda d: d["params"].pop("max_lag_s"))) == "延遲設定不同(修改前 max_lag_s 0.5、修改後 沒有記錄)"
    assert cm.lag_settings_mismatch(rate, _mutated(rate, lambda d: d["params"].update(step_min_jump_dps=99))) == ""    # 不影響延遲的設定不算


def test_classify_drop():
    for p, want in (("a.param", "param"), ("C:/x/Hero.PARAM", "param"), ("b.parm", "param"), ("x.Parm", "param"), ("rate.json", "json"),
                    ("D:/dir/RATE.JSON", "json"), ("log.bin", ""), ("00000124.BIN", ""), ("notes.txt", ""), ("noext", ""), ("x.json.bak", ""),
                    ("x.param.md", ""), ("", "")):
        assert cm.classify_drop(p) == want, p


# ================================================================ 4. 檢視模型:中性、不重算

#: 檢視模型的欄位名不可以帶任何好壞 / 顏色的意思(顏色由頁面依 state / greyed 決定,而且比較一律中性)
FORBIDDEN_FIELD_WORDS = {"color", "colour", "style", "good", "bad", "better", "worse", "improved", "improvement", "green", "red", "ok", "healthy", "pass", "fail"}


def test_compare_view_cells_and_neutral_arrows(rate):
    c = api.run_compare(rate, rate).data
    snap = copy.deepcopy(c)
    v = cm.compare_view(c, rate, rate)
    assert c == snap                                                                                 # 只讀
    assert not v.refused and v.error == "" and v.lag_note == "" and v.notes == () and v.vehicle_text == "QuadPlane"   # 黃金母帶是舊格式:機型由油門鍵推斷
    assert [r.label for r in v.rows] == [r["label"] for r in c["rows"]] == sorted(HERO_LABELS)
    for cls in (cm.Cell, cm.CondChip, cm.RowView, cm.CompareView):
        words = {w for f in fields(cls) for w in f.name.split("_")}
        assert not (words & FORBIDDEN_FIELD_WORDS), (cls.__name__, words & FORBIDDEN_FIELD_WORDS)
    assert not re.search(r"#[0-9a-fA-F]{6}\b", json.dumps(asdict(v), ensure_ascii=False))           # 沒有任何色碼
    for r, cr in zip(v.rows, c["rows"], strict=True):
        assert [(x.axis, x.metric) for x in r.cells] == EXPECTED_CELLS
        for x in r.cells:
            src = cr["axes"][x.axis][x.metric]
            assert (x.before, x.after) == (src["before"], src["after"])                              # 數字就是分析器的
            assert x.arrow in {"↑", "↓", "→", ""} and not x.greyed
            assert (x.arrow == "") == (x.text == "—")
            assert x.arrow in {"→", ""}                                                              # 自比:沒有任何變化
            if x.metric == "rmse":
                assert x.rel == src["rel"] == 0.0 and x.text == f"{src['before']:.2f} → {src['after']:.2f}"
            else:
                assert x.rel is None                                                                 # 分析器沒給相對差:不重算
    q = _row(v, "QSTABILIZE")
    assert q.cell("roll", "rmse").text == "6.84 → 6.84" and q.cell("roll", "lag_s").text == "95 → 95 ms" and q.cell("roll", "limit_frac").text == "0.1 → 0.1%"
    assert q.cell("yaw", "lag_s").text == "—" and q.cell("yaw", "lag_s").before is None              # 不可採信(在搜尋邊界):分析器不給數字
    assert q.cell("yaw", "lag_s").badge == "" and q.cell("roll", "nope") is None
    # 改過的修改後:RMSE 減半 → ↓、加倍 → ↑、沒有值 → —;LIMIT 變大 → ↑(相對差仍然不算)
    after = copy.deepcopy(rate)
    h = _window(after, "QHOVER")["axes"]
    h["roll"]["tracking"]["rmse"] /= 2
    h["pitch"]["tracking"]["rmse"] *= 2
    h["yaw"]["tracking"]["rmse"] = None
    h["roll"]["pid"]["limit_frac"] = 0.25
    c2 = api.run_compare(rate, after).data
    v2 = cm.compare_view(c2, rate, after)
    r2, cr2 = _row(v2, "QHOVER"), next(r for r in c2["rows"] if r["label"] == "QHOVER")
    b = _window(rate, "QHOVER")["axes"]["roll"]["tracking"]["rmse"]
    assert r2.cell("roll", "rmse").arrow == "↓" and r2.cell("roll", "rmse").text == f"{b:.2f} → {b / 2:.2f}"
    assert r2.cell("roll", "rmse").rel == cr2["axes"]["roll"]["rmse"]["rel"] and r2.cell("roll", "rmse").rel == pytest.approx(-0.5)
    assert r2.cell("pitch", "rmse").arrow == "↑" and r2.cell("pitch", "rmse").rel == cr2["axes"]["pitch"]["rmse"]["rel"]
    assert r2.cell("yaw", "rmse").text == "—" and r2.cell("yaw", "rmse").arrow == "" and r2.cell("yaw", "rmse").rel is None
    assert r2.cell("roll", "limit_frac").text == "0.0 → 25.0%" and r2.cell("roll", "limit_frac").arrow == "↑" and r2.cell("roll", "limit_frac").rel is None
    assert all(x.arrow == "→" or x.text == "—" for r in v2.rows if r.label != "QHOVER" for x in r.cells)


def test_condition_chips_states_and_caveat(rate):
    c = api.run_compare(rate, rate).data
    v = cm.compare_view(c, rate, rate)
    assert v.n_flagged == 0
    for r, cr in zip(v.rows, c["rows"], strict=True):
        assert [ch.field for ch in r.conditions] == [x["field"] for x in cr["conditions"]] and len(r.conditions) == 11    # 一個條件一個 chip
        assert r.comparable and r.flagged_text == ""
        states = {ch.field: ch.state for ch in r.conditions}
        assert states.pop("bat_volt_mean") == "unchecked" and set(states.values()) == {"within"}    # Hero 沒有 BAT:電壓是『未檢查』,不是門檻內
        assert all(ch.state in cm.COND_STATES and ch.state != "ok" and "✓" not in ch.text for ch in r.conditions)
        bat = next(ch for ch in r.conditions if ch.field == "bat_volt_mean")
        assert bat.text == "— 電壓 未檢查" and bat.rel is None
        assert next(ch for ch in r.conditions if ch.field == "alt_median_m").text == "高度 +0%"
        assert next(ch for ch in r.conditions if ch.field == "qtun_thh_mean").text == "懸停油門 +0%"
    assert cm.CAVEAT in compare.to_report(c) and cm.CAVEAT in v.caveat and c["note"] in v.caveat and v.caveat.endswith("提示欄位以外的" + cm.CAVEAT)
    # 修改前的 QLOITER 高度 ×10:那一列被標『條件可能不可比』,其他列不受影響;提醒照樣顯示
    before = _mutated(rate, lambda d: _window(d, "QLOITER")["conditions"].update(alt_median_m=_window(d, "QLOITER")["conditions"]["alt_median_m"] * 10))
    c2 = api.run_compare(before, rate).data
    v2 = cm.compare_view(c2, before, rate)
    row = _row(v2, "QLOITER")
    rel = next(x for x in next(r for r in c2["rows"] if r["label"] == "QLOITER")["conditions"] if x["field"] == "alt_median_m")["rel"]
    chip = next(ch for ch in row.conditions if ch.field == "alt_median_m")
    assert chip.state == "flagged" and chip.text == f"▲ 高度 {rel * 100:+.0f}%" == "▲ 高度 -90%" and chip.rel == rel
    assert not row.comparable and row.flagged_text == "▲ 條件可能不可比:高度" and v2.n_flagged == 1
    assert all(r.comparable and r.flagged_text == "" for r in v2.rows if r.label != "QLOITER")
    assert cm.CAVEAT in v2.caveat
    # 超過門檻但沒有相對差(較小者接近 0):只有 ▲ 與名稱
    hand = {"rows": [{"label": "X", "comparable": False, "flagged": ["alt_median_m"], "unchecked": [], "axes": {},
                      "conditions": [{"field": "alt_median_m", "before": 0.0, "after": 3.0, "rel": None, "flag": True}]}],
            "unmatched_before": [], "unmatched_after": [], "note": ""}
    hv = cm.compare_view(hand, None, None)
    assert hv.rows[0].conditions[0].text == "▲ 高度" and hv.caveat == "提示欄位以外的" + cm.CAVEAT
    assert [x.text for x in hv.rows[0].cells] == ["—"] * 9                                           # 缺 axes 也不丟例外


def test_refused_comparison_is_a_view_without_rows(rate):
    """跨機型(例:Hero 對 124 hexa X):分析器拒絕,原因原樣傳給頁面;不產生任何列、不要求配對。"""
    copter = _mutated(rate, lambda d: d.update(vehicle={"kind": "copter", "label": "多旋翼", "frame_text": "hexa X", "thr_msg": "CTUN", "supported": True}))
    copter["windows"][3]["label"] = "LOITER"                                                         # 配不上的標籤也不會叫出配對編輯器
    c = compare.compare(rate, copter)
    v = cm.compare_view(c, rate, copter)
    assert c["refused"] and v.refused and v.error == c["error"] and v.error.startswith("跨機型比較被拒絕")
    assert v.rows == () and not v.needs_pairing and v.n_flagged == 0 and v.lag_note == "" and v.vehicle_text == "QuadPlane"
    assert v.caveat == c["note"]


# ================================================================ 5. 延遲:※運動學徽章與設定不同(D2、spec-lens 2)

def test_lag_cells_badge_and_settings_mismatch(rate, lag3, live_rate):
    kin_windows = {"QSTABILIZE", "QHOVER", "QLOITER #2"}
    for w in lag3["windows"]:                                                                       # 前提:黃金母帶就是這樣(追蹤頁的規則)
        lag = w["axes"]["yaw"]["lag"]
        assert bool(lag["reliable"] and lag.get("near_quarter_period")) == (w["label"] in kin_windows)
    v = cm.compare_view(api.run_compare(lag3, lag3).data, lag3, lag3)
    assert v.lag_note == ""
    for r in v.rows:
        assert r.cell("yaw", "lag_s").badge == (cm.KINEMATIC if r.label in kin_windows else ""), r.label
        assert r.cell("roll", "lag_s").badge == r.cell("pitch", "lag_s").badge == ""
        assert not any(x.greyed for x in r.cells) and all(x.badge == "" for x in r.cells if x.metric != "lag_s")
    assert _row(v, "QSTABILIZE").cell("yaw", "lag_s").text == "1175 → 1175 ms" and _row(v, "QLOITER").cell("yaw", "lag_s").text == "814 → 814 ms"
    # GUI 的 rate(0.5 s)沒有任何軸是運動學延遲
    v05 = cm.compare_view(api.run_compare(rate, rate).data, rate, rate)
    assert not [x for r in v05.rows for x in r.cells if x.badge]
    # 修改後那一邊從**改名後的副本**讀:修改後的 QLOITER #2(運動學)配到修改前的 QLOITER(不是)→ 那一列有徽章
    mapping = {"QLOITER #2": "QLOITER", "QLOITER": cm.EXCLUDE}
    after, ex = cm.relabel(lag3, mapping, cm.labels_of(lag3))
    c = api.run_compare(lag3, after).data
    row = _row(cm.compare_view(c, lag3, after, mapping=mapping, excluded=ex), "QLOITER")
    assert row.manual and row.cell("yaw", "lag_s").badge == cm.KINEMATIC
    assert _row(cm.compare_view(c, lag3, lag3, mapping=mapping), "QLOITER").cell("yaw", "lag_s").badge == ""   # 對照組:用原標籤去查就查不到
    # 延遲設定不同(命令列 rate_lag3 對 GUI 的 0.5 s):整欄延遲變灰、不並排,寫出原因;其他欄照常
    for after_rate in (rate, live_rate):
        cx = api.run_compare(lag3, after_rate).data
        vx = cm.compare_view(cx, lag3, after_rate)
        lag_cells = [x for r in vx.rows for x in r.cells if x.metric == "lag_s"]
        assert len(lag_cells) == 12 and all(x.greyed and x.text == "—" and x.arrow == "" and x.badge == "" and x.rel is None for x in lag_cells)
        assert "max_lag_s 3" in vx.lag_note and "0.5" in vx.lag_note and vx.lag_note == cm.lag_settings_mismatch(lag3, after_rate)
        assert not [x for r in vx.rows for x in r.cells if x.metric != "lag_s" and x.greyed]
        assert vx.n_flagged == 0 and len(vx.rows) == 4
    # 沒給兩份 rate 結果:無法確認設定 ⇒ 一樣變灰並說明
    vn = cm.compare_view(api.run_compare(rate, rate).data)
    assert vn.lag_note and all(x.greyed for r in vn.rows for x in r.cells if x.metric == "lag_s")
    assert cm.compare_view(api.run_compare(rate, rate).data, rate, None).lag_note == vn.lag_note


def test_live_hero_rate_is_a_valid_baseline_and_self_compares_cleanly(live_rate):
    """現場的 Hero rate(GUI 的 J2 同一份產物)當基準、與自己比:4 列都可比、0 個 flagged、沒有配不上的視窗、延遲照常並排;機型文字含機架。"""
    b = cm.make_baseline(live_rate, "current", "2026-10-26 15-32-54.bin")
    after = cm.roundtrip(live_rate)
    c = api.run_compare(b.rate, after).data
    v = cm.compare_view(c, b.rate, after)
    assert len(v.rows) == 4 and all(r.comparable and not r.manual for r in v.rows) and v.n_flagged == 0
    assert v.unmatched_before == v.unmatched_after == () and not v.needs_pairing and v.lag_note == "" and v.notes == ()
    assert v.vehicle_text == "QuadPlane quad X"
    assert {x.arrow for r in v.rows for x in r.cells} <= {"→", ""}
    assert not [x for r in v.rows for x in r.cells if x.badge or x.greyed]
