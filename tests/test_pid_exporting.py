"""『匯出』純函式 ``ui/pid/exporting.py``(Stage 11,套件 A4;不含 Qt)的測試(design_v2 §2.6、§7.3;決定 D11、D13、D14)。

* **預設目錄**錨定在專案根目錄(換了目前工作目錄也一樣)、沿用命令列 ``default_out_dir`` 的命名、**不建立**任何東西;
* **目標檢查** = ``api.check_output_dir``:拒絕輸入檔所在目錄(log、參數檔)、放著原始 DataFlash log 的目錄、不是目錄的路徑;單一路徑字串不被拆成字元;
* **副檔名**:``x.param`` → ``x.param.md``,任何檔名都不會變成 ``.param``;
* **產物寫檔**與命令列 ``python main.py --cli pid <子指令> … --out`` 的 json / md **逐位元相同**(Hero 實機 log 的五個階段 + 參數檔 + 比較);
* **合併報告**:固定開頭 + 各產物 Markdown 依固定順序串接,『尚未包含』列出還沒有結果的分析(證據分析在前、原因只取第一行);
* **param_vs_log**:只排版(值是分析器的字串,相對變化的格式與 ``paramfile.to_report`` 相同);
* **變更提案草案**:用**真的**範本檔,表頭列以第一格比對、整列替換(基準資料那列原本的說明文字不見了),§1 空白列與 §2 Log 項目被填上;範本缺列 → ``ValueError``;
  數值只在閘門允許時出現(多旋翼有值與『引擎 A 啟發式、未經證據驗證(代碼 @ 時間)』;QuadPlane 未勾選 → 佔位列,沒有 0.144、沒有參數名、沒有發現的說明文字);
  永遠不產生 ``.param`` 內容、不呼叫 ``report.param_file()``;
* ``fmt_param`` / ``fmt_pct`` 與 ``ui/tuning.py`` 的同名函式逐字相同;模組本身不匯入 Qt / matplotlib,``pid_advisor`` 只在函式內匯入、沒有 ``print``。

寫檔的測試都用 ``audit_guard`` 的寫入追蹤確認所有寫入落在宣告的目錄內。真實 log 用 ``tests/real_logs.require``(釘選大小 / sha256)。
依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import copy
import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

import cli  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.tuning_model import DIR_CHECK, DIR_DOWN, DIR_SET, DIR_UP, SEV_BAD, SEV_INFO, SEV_WARN, Finding, Suggestion, TuningReport  # noqa: E402
from pid_advisor import DEFAULT_OUT_ROOT, api, paramfile  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui.pid import exporting as ex  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden" / "hero" / "v1"
RATE_JSON = GOLDEN / "rate" / "rate.json"
HERO_PARAM = GOLDEN / "hero.param"
DF_HEAD = b"\xa3\x95\x80"                     # DataFlash 檔頭(``core.dflog.is_dataflash_bin`` 看的三個位元組)
LOG_STEMS = api.LOG_STAGES


def _gate(kind: str, ack: bool = False) -> PT.ProposalGate:
    return PT.proposal_gate(SimpleNamespace(kind=kind, label="", reason=""), fw_verified=False, acknowledged=ack)


@pytest.fixture(scope="module")
def hero_products() -> dict[str, tuple[dict, str]]:
    """Hero 實機 log 的五個階段(``analyze_all``:與各子指令逐位元相同,test_pid_api 已證)+ 黃金 ``hero.param`` 的 params + rate 黃金的自我比較。"""
    path = real_logs.require("hero")
    run = api.analyze_all(path)
    assert run.ok, run.errors
    prods = {st: (p.data, p.md) for st, p in run.products.items()}
    pp = api.run_params(HERO_PARAM)
    prods["params"] = (pp.data, pp.md)
    cp = api.run_compare(RATE_JSON, RATE_JSON)
    prods["compare"] = (cp.data, cp.md)
    return prods


# ================================================================ 1. 預設目錄

def test_default_dir_is_project_root_anchored(tmp_path, monkeypatch, audit_guard):
    """``default_dir`` = 專案根目錄 / ``api.default_out_dir('gui', log)``,與目前工作目錄無關;``default_target`` 各種類的檔名;只算路徑,不建立。"""
    assert ex.ROOT == ROOT
    log = tmp_path / "flights" / "20261026_hero_01" / "raw" / "2026-10-26 15-32-54.bin"          # 不必存在:只算路徑
    work = tmp_path / "elsewhere"
    work.mkdir()
    monkeypatch.chdir(work)
    audit_guard.track_writes = True
    d = ex.default_dir(str(log))
    assert d.is_absolute() and d == ROOT / DEFAULT_OUT_ROOT / "gui_20261026_hero_01_2026-10-26 15-32-54"
    assert d == ROOT / api.default_out_dir("gui", str(log))                                            # 命名與命令列相同(stem = gui)
    assert not str(d).startswith(str(work)) and not d.exists()
    hero = real_logs.get("hero").path
    assert ex.default_dir(str(hero)) == ROOT / "var" / "pid_advisor" / "derived" / "gui_20261026_hero_01_2026-10-26 15-32-54"
    root = tmp_path / "root"
    rd = ex.default_dir(str(log), root=root)
    assert rd == root / DEFAULT_OUT_ROOT / "gui_20261026_hero_01_2026-10-26 15-32-54"
    assert ex.default_target("products", str(log), root=root) == rd
    assert ex.default_target("card_png", str(log), root=root) == rd / "pid_card.png" == rd / ex.CARD_FILE
    assert ex.default_target("report_md", str(log), root=root) == rd / "pid_report.md" == rd / ex.REPORT_FILE
    assert ex.default_target("proposal_md", str(log), root=root) == rd / "change_proposal_draft.md" == rd / ex.PROPOSAL_FILE
    assert ex.default_target("page_png", str(log), root=root, page_name="摘要") == rd / "pid_摘要.png"
    assert ex.default_target("page_png", str(log), root=root, page_name="a/b:c") == rd / "pid_a_b_c.png"          # 頁名不會變成子目錄或壞字元
    with pytest.raises(ValueError, match="未知的匯出種類"):
        ex.default_target("param", str(log), root=root)
    assert set(ex.EXPORT_KINDS) == {"page_png", "card_png", "products", "report_md", "proposal_md"}
    assert not root.exists() and sorted(p.name for p in tmp_path.iterdir()) == ["elsewhere"]          # 什麼都沒建
    assert audit_guard.stray_writes([]) == []


# ================================================================ 2. 目標檢查

def test_check_target_refuses_input_and_raw_log_dirs(tmp_path, audit_guard):
    """``check_target`` = ``api.check_output_dir(…, label="匯出目錄")``:輸入檔(log、參數檔、修改前基準)所在目錄、放著原始 DataFlash log 的目錄、
    不是目錄的路徑都拒絕(``ValueError``);單一路徑字串不被當成字元序列;可用的目錄只檢查、不建立;原始 log 一個位元組都沒被動。"""
    raw = tmp_path / "flight" / "raw"
    raw.mkdir(parents=True)
    log = raw / "a.bin"
    log.write_bytes(DF_HEAD + bytes(200))
    prm_dir = tmp_path / "params"
    prm_dir.mkdir()
    prm = prm_dir / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    other = tmp_path / "other"
    other.mkdir()
    (other / "copy.dat").write_bytes(DF_HEAD + bytes(50))                     # 副檔名不是 .bin 也算原始 log
    afile = tmp_path / "file.txt"
    afile.write_text("x", encoding="utf-8")
    before = log.read_bytes()
    audit_guard.protect(log, prm)
    audit_guard.track_writes = True
    for inputs, out, why in (([str(log)], raw, "原始資料所在目錄"), (str(log), raw, "原始資料所在目錄"),          # 單一字串
                             ([str(log), str(prm)], prm_dir, "原始資料所在目錄"),                              # --against 也是輸入
                             ([str(log)], other, "原始 DataFlash log"), ([str(log)], afile, "不是目錄")):
        with pytest.raises(ValueError, match=why) as e:
            ex.check_target(inputs, out)
        assert "匯出目錄" in str(e.value), str(e.value)                       # 訊息用『匯出目錄』稱呼(不是命令列的 --out)
        assert "Traceback" not in str(e.value)
    ok = tmp_path / "exports" / "x"
    ex.check_target([str(log), str(prm)], ok)                                  # 可用:不丟
    ex.check_target(iter([log]), ok)                                           # 任何可迭代物件
    assert not ok.exists() and not (tmp_path / "exports").exists()             # 只檢查,不建立
    assert audit_guard.stray_writes([], probe_dirs=[tmp_path]) == []           # 只有可寫入探測的暫存檔(隨即消失)
    assert not [p for p in tmp_path.iterdir() if p.name.startswith("tmp")]
    assert log.read_bytes() == before and sorted(p.name for p in raw.iterdir()) == ["a.bin"]


# ================================================================ 3. 副檔名

def test_ensure_suffix():
    """檔案類一律以該類副檔名結尾(不分大小寫):``x.param`` → ``x.param.md``;``products`` 是目錄,原樣;任何輸入都不會產生 ``.param`` / ``.parm``。"""
    assert ex.ensure_suffix("report_md", "x") == "x.md"
    assert ex.ensure_suffix("report_md", "x.md") == "x.md"
    assert ex.ensure_suffix("report_md", "X.MD") == "X.MD"
    assert ex.ensure_suffix("report_md", "x.param") == "x.param.md"
    assert ex.ensure_suffix("proposal_md", "draft.parm") == "draft.parm.md"
    assert ex.ensure_suffix("proposal_md", "C:/out/提案") == "C:/out/提案.md"
    assert ex.ensure_suffix("card_png", "card") == "card.png"
    assert ex.ensure_suffix("card_png", "card.PNG") == "card.PNG"
    assert ex.ensure_suffix("page_png", "p.jpg") == "p.jpg.png"
    assert ex.ensure_suffix("page_png", "x.param") == "x.param.png"
    assert ex.ensure_suffix("products", "C:/out/dir") == "C:/out/dir"
    assert ex.SUFFIX == {"page_png": ".png", "card_png": ".png", "report_md": ".md", "proposal_md": ".md"}
    for kind in ex.SUFFIX:
        for name in ("x.param", "X.PARAM", "y.parm", "z", "w.md.param", "v.png.param"):
            got = ex.ensure_suffix(kind, name)
            assert got.lower().endswith(ex.SUFFIX[kind]) and not got.lower().endswith((".param", ".parm")), (kind, name, got)
    with pytest.raises(ValueError, match="未知的匯出種類"):
        ex.ensure_suffix("param", "x")


# ================================================================ 4. 產物寫檔 == 命令列

def test_write_products_bytes_equal_cli(hero_products, tmp_path, capsys, audit_guard):
    """Hero:``write_products`` 寫的每個 ``<stem>.json`` / ``<stem>.md`` 與 ``cli.main(["pid", <子指令>, …, "--out", d])`` 寫的逐位元相同
    (inventory / segments / rate / balance / yaw / params / compare);回傳的檔案 == ``planned_files``,依固定順序;所有寫入都在宣告的目錄內。"""
    path = real_logs.require("hero")
    scrambled = {k: hero_products[k] for k in ("yaw", "compare", "inventory", "params", "rate", "segments", "balance")}
    out = tmp_path / "products"
    cli_root = tmp_path / "cli"
    audit_guard.protect(path, HERO_PARAM, RATE_JSON)
    audit_guard.track_writes = True
    written = ex.write_products(out, scrambled)
    assert written == ex.planned_files("products", out, scrambled)
    assert [p.name for p in written] == [f"{s}{e}" for s in ("inventory", "segments", "rate", "balance", "yaw", "params", "compare") for e in (".json", ".md")]
    assert ex.existing(written) == written
    argv = {st: ["pid", st, str(path)] for st in LOG_STEMS}
    argv["params"] = ["pid", "params", str(HERO_PARAM)]
    argv["compare"] = ["pid", "compare", str(RATE_JSON), str(RATE_JSON)]
    for stem, a in argv.items():
        d = cli_root / stem
        assert cli.main([*a, "--out", str(d)]) == 0, stem
        for ext in (".json", ".md"):
            assert (out / f"{stem}{ext}").read_bytes() == (d / f"{stem}{ext}").read_bytes(), (stem, ext)
    capsys.readouterr()
    assert json.loads((out / "rate.json").read_text(encoding="utf-8")) == json.loads(json.dumps(hero_products["rate"][0], ensure_ascii=False, default=str))
    assert audit_guard.stray_writes([out, cli_root], probe_dirs=[tmp_path, cli_root]) == []
    assert not [p for p in tmp_path.rglob("tmp*") if p.is_file()]                                            # 可寫入探測檔都消失了


def test_planned_files_existing_ordered_and_write_text(tmp_path, audit_guard):
    """``ordered``:固定順序在前、未知產物依名稱排在後;``planned_files`` / ``existing``(覆寫確認用);``write_text`` 建上層目錄、UTF-8。"""
    prods = {"zz": ({}, "# z\n"), "compare_manual": ({}, "# m\n"), "aa": ({}, "# a\n"), "segments": ({"s": 1}, "# s\n"), "param_vs_log": ({}, "# p\n")}
    assert [s for s, _d, _m in ex.ordered(prods)] == ["segments", "param_vs_log", "compare_manual", "aa", "zz"]
    assert ex.ordered({}) == []
    d = tmp_path / "out"
    assert ex.planned_files("products", d, prods) == [d / f"{s}{e}" for s in ("segments", "param_vs_log", "compare_manual", "aa", "zz") for e in (".json", ".md")]
    assert ex.planned_files("products", d) == []
    assert ex.planned_files("report_md", d / "r.md", prods) == [d / "r.md"]
    assert ex.existing(ex.planned_files("products", d, prods)) == []
    audit_guard.track_writes = True
    p = ex.write_text(d / "sub" / "報告.md", "# 報告\n數字 0.18\n")
    assert p == d / "sub" / "報告.md" and p.read_text(encoding="utf-8") == "# 報告\n數字 0.18\n"
    w = ex.write_products(d, {"segments": prods["segments"]})
    assert ex.existing([*ex.planned_files("products", d, prods), p]) == [*w, p]
    assert audit_guard.stray_writes([d]) == []


# ================================================================ 5. 合併報告

def test_merged_report_is_the_concatenation_with_missing_kinds(hero_products):
    """固定開頭(log、範圍、說明;有缺的才寫『尚未包含』;附註一行一個)+ 各產物 Markdown 依固定順序、每節前空一行;內容逐字是產物的 md。"""
    prods = {"zz_extra": ({}, "# Z 額外\n\n- z\n"), "params": ({}, "# 參數檔檢查：a.param\n\n- p\n"), "segments": ({}, "# 事件切段\n\n| a |\n"),
             "compare_manual": ({}, "# 修改前後比較\n\n- m\n")}
    missing = {"inventory": "未執行", "yaw": "失敗:ValueError: boom\n\nTraceback (most recent call last):\n  File \"x\"", "balance": "分析中",
               "rate": "不適用:模擬資料"}
    head = ("# PID 調參顧問報告\n\n- log:`a.bin`\n- 範圍:整份 log · 0:00–5:00\n"
            "- 每一節是對應分析的 Markdown(與 CLI 的 <stem>.md 相同;`advice`、`param_vs_log`、`compare_manual` 是 GUI 才有的產物)\n")
    body = "\n# 事件切段\n\n| a |\n" + "\n# 參數檔檢查：a.param\n\n- p\n" + "\n# 修改前後比較\n\n- m\n" + "\n# Z 額外\n\n- z\n"
    txt = ex.merged_report(prods, log_name="a.bin", scope="整份 log · 0:00–5:00", notes=("手動配對:修改後 A → 修改前 B", "延遲設定不同"), missing=missing)
    assert txt == (head + "- 尚未包含:追蹤(不適用:模擬資料)、馬達(分析中)、Yaw(失敗:ValueError: boom)、盤點(未執行)\n"
                   + "- 手動配對:修改後 A → 修改前 B\n- 延遲設定不同\n" + body)
    assert "Traceback" not in txt
    assert ex.merged_report(prods, log_name="a.bin", scope="整份 log · 0:00–5:00") == head + body
    assert ex.merged_report(prods, log_name="a.bin", scope="整份 log · 0:00–5:00", missing={}) == head + body       # 空的『缺』不寫那一行
    assert ex.merged_report({}, log_name="a.bin", scope="s") == head.replace("整份 log · 0:00–5:00", "s")
    assert ex.missing_text(missing) == "追蹤(不適用:模擬資料)、馬達(分析中)、Yaw(失敗:ValueError: boom)、盤點(未執行)"
    assert ex.missing_text({}) == "" and ex.missing_text({"segments": "", "compare": "未執行"}) == "事件、比較(未執行)"
    # 結尾沒有換行的 md 補一個;空的 md 寫一句佔位(不讓一節靜默消失)
    odd = ex.merged_report({"rate": ({}, "# 追蹤\n- x"), "yaw": ({}, "")}, log_name="a", scope="s")
    assert odd.endswith("\n# 追蹤\n- x\n\n# yaw\n\n- (這個產物沒有 Markdown 內容)\n")
    # 真實 Hero:每一節逐字是產物的 md,依固定順序
    real = ex.merged_report(hero_products, log_name="2026-10-26 15-32-54.bin", scope="整份 log")
    order = ("inventory", "segments", "rate", "balance", "yaw", "params", "compare")
    assert real == ex.merged_report({}, log_name="2026-10-26 15-32-54.bin", scope="整份 log") + "".join("\n" + hero_products[s][1] for s in order)
    pos = [real.index(hero_products[s][1]) for s in order]
    assert pos == sorted(pos)


# ================================================================ 6. param_vs_log

def test_param_vs_log_md_formats_only(tmp_path):
    """只排版:值是分析器已格式化的字串(哨兵原樣出現)、相對變化 ``+x.x %`` / ``—``(與 ``paramfile.to_report`` 同格式)、只在檔案 / 只在 log 的個數;不改輸入。"""
    diff = {"a": "f.param", "b": "log 內參數", "only_a": ["P1", "P2"], "only_b": ["Q1"],
            "changed": [{"name": "Q_A_RAT_RLL_P", "a": "A_SENTINEL", "b": "B_SENTINEL", "delta": 9.0, "rel": 0.3, "group": "姿態 rate PID"},
                        {"name": "Q_M_PWM_MIN", "a": "0", "b": "1000", "delta": 1000.0, "rel": None, "group": None},
                        {"name": "Q_A_RAT_YAW_P", "a": "0.18", "b": "0.144", "delta": -0.036, "rel": -0.2, "group": "姿態 rate PID"}]}
    snap = copy.deepcopy(diff)
    md = ex.param_vs_log_md(diff, file_name="f.param", log_name="a.bin")
    assert md == ("# 參數檔與 log 內參數的差異(GUI)\n\n- 參數檔:`f.param`\n- log:`a.bin`(PARM 最後值)\n"
                  "- 方向:檔案 → log(相對變化 = (log − 檔案)／|檔案|,分析器 paramfile.diff)\n\n"
                  "| 參數 | 檔案 | log | 相對變化 | 群組 |\n|---|---|---|---|---|\n"
                  "| `Q_A_RAT_RLL_P` | A_SENTINEL | B_SENTINEL | +30.0 % | 姿態 rate PID |\n"
                  "| `Q_M_PWM_MIN` | 0 | 1000 | — |  |\n"
                  "| `Q_A_RAT_YAW_P` | 0.18 | 0.144 | -20.0 % | 姿態 rate PID |\n\n"
                  "- 只在檔案:2 個;只在 log:1 個\n")
    assert diff == snap
    assert "9" not in md.replace("2026", "")                                        # delta(9.0)不出現:不另外算差值
    # 分析器真正的 diff(檔案 → log):相對變化 = (log − 檔案)/|檔案|
    prm = tmp_path / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.10\nQ_A_RAT_YAW_P,0.18\nFILE_ONLY,1\n", encoding="utf-8")
    real = paramfile.diff(paramfile.parse(prm), paramfile.from_params({"Q_A_RAT_RLL_P": 0.13, "Q_A_RAT_YAW_P": 0.18, "LOG_ONLY": 2}, "log 內參數"))
    c = next(x for x in real["changed"] if x["name"] == "Q_A_RAT_RLL_P")
    assert abs(c["rel"] - 0.3) < 1e-6 and [x["name"] for x in real["changed"]] == ["Q_A_RAT_RLL_P"]
    md2 = ex.param_vs_log_md(real, file_name="a.param", log_name="a.bin")
    assert f"| `Q_A_RAT_RLL_P` | {c['a']} | {c['b']} | +30.0 % | {c['group'] or ''} |" in md2.splitlines()
    assert "- 只在檔案:1 個;只在 log:1 個" in md2 and "Q_A_RAT_YAW_P" not in md2 and md2.endswith("\n")
    assert "⚠" in ex.param_vs_log_md({**real, "vehicle_note": "兩份參數的機型不同"}, file_name="a.param", log_name="a.bin")


# ================================================================ 7. 變更提案草案:真的範本

def test_proposal_draft_fills_the_real_template():
    """真的 ``pid_advisor/templates/change_proposal.md``:表頭三列以第一格比對、整列替換(基準資料那列原本的說明文字整個拿掉)、§1 空白列與 §2 Log 項目被填上,
    其餘每一行原樣、順序不變;範本缺任何一列 → ``ValueError``;CRLF 範本結果相同;輸出沒有任何 ``.param`` 格式的行。"""
    tpl = ex.TEMPLATE.read_text(encoding="utf-8")
    tl = tpl.splitlines()
    assert ex.TEMPLATE == ROOT / "pid_advisor" / "templates" / "change_proposal.md"
    assert "| 基準資料 | `.param` 檔名＋sha256、`.BIN` 檔名＋時間區間 |" in tl                       # 範本的那一列不是空格(設計 §0.14)
    kw = dict(gate=_gate("copter"), report=None, vehicle_text="多旋翼 hexa X · ArduCopter 4.6.3", fw_label="ArduCopter V4.6.3 (3fc7011a)",
              fw_verified=True, log_name="00000124.BIN", sha256="23817f07b8dfe28e359d31efa581af415b6d055b4bc6d2557441b41eaca012f9",
              scope="整份 log · 0:00–21:02", t_base=8.159)
    out = ex.proposal_draft(**kw)
    ol = out.splitlines()
    assert len(ol) == len(tl) and out.endswith("\n")
    idx = {f: next(i for i, ln in enumerate(tl) if ln.startswith(f"| {f} |")) for f in ex.TEMPLATE_ROWS}
    i_s1, i_log = tl.index(ex.TEMPLATE_EMPTY_S1), tl.index(ex.TEMPLATE_LOG_BULLET)
    assert ol[idx["機體"]] == "| 機體 | 多旋翼 hexa X · ArduCopter 4.6.3 |"
    assert ol[idx["韌體（完整版本＋hash）"]] == "| 韌體（完整版本＋hash） | ArduCopter V4.6.3 (3fc7011a) |"
    assert ol[idx["基準資料"]] == "| 基準資料 | `00000124.BIN`(sha256 `23817f07b8df…`)、範圍 整份 log · 0:00–21:02 |"
    assert ol[i_s1] == "| （沒有引擎 A 的建議） | | | | | | |"
    assert ol[i_log] == ex.TEMPLATE_LOG_BULLET + " `00000124.BIN`;引擎 A 沒有結果"
    changed = {*idx.values(), i_s1, i_log}
    assert [ln for i, ln in enumerate(ol) if i not in changed] == [ln for i, ln in enumerate(tl) if i not in changed]        # 其他行一字不差
    assert "`.param` 檔名＋sha256、`.BIN` 檔名＋時間區間" not in out and ex.TEMPLATE_EMPTY_S1 not in ol
    assert ex.proposal_draft(**kw, template=tpl) == out
    assert ex.proposal_draft(**kw, template=tpl.replace("\n", "\r\n")) == out                                                # CRLF 的範本
    # 韌體未查證、沒有名稱;有參數檔
    o2 = ex.proposal_draft(**{**kw, "fw_label": "", "fw_verified": False}, param_file=("hero.param", "a83fdc08ecabd6f28a69cfc1675252c34e3d7b23239172c1dbfa6e44dbb76639"))
    o2l = o2.splitlines()
    assert o2l[idx["韌體（完整版本＋hash）"]] == "| 韌體（完整版本＋hash） | 未知(未查證) |"
    assert o2l[idx["基準資料"]].endswith("、範圍 整份 log · 0:00–21:02、`.param` `hero.param`(sha256 `a83fdc08ecab…`) |")
    # 範本缺列 → 大聲失敗(不靜默輸出半套)
    for drop, named in (("| 機體 | |", "機體"), ("| 韌體（完整版本＋hash） | |", "韌體"), (tl[idx["基準資料"]], "基準資料"), (ex.TEMPLATE_EMPTY_S1, "§1"),
                        (ex.TEMPLATE_LOG_BULLET, "§2")):
        assert drop in tl
        bad = "\n".join(ln for ln in tl if ln != drop) + "\n"
        with pytest.raises(ValueError, match="變更提案範本格式變了:缺") as e:
            ex.proposal_draft(**kw, template=bad)
        assert named in str(e.value), (drop, str(e.value))
    with pytest.raises(ValueError, match="機體.*基準資料"):
        ex.proposal_draft(**kw, template="# 空的範本\n")
    for text in (out, o2):
        assert not [ln for ln in text.splitlines() if re.match(r"^\s*[A-Za-z][A-Za-z0-9_]*\s*,\s*[-+0-9.]", ln)]                  # 沒有 NAME,值 的 .param 行


# ================================================================ 8. 變更提案草案:閘門

def _synthetic_report() -> TuningReport:
    """手工的引擎 A 報告:發現帶視窗 / 只有 t_focus / 都沒有;有 DIR_CHECK 與沒有建議值的建議;說明文字與理由帶哨兵與數字。"""
    f1 = Finding("rate_osc_mid", SEV_BAD, "roll", "Roll 震盪 TITLE_SENTINEL", "細節 DETAIL_SENTINEL 0.777 Hz",
                 [Suggestion("ATC_RAT_RLL_P", DIR_DOWN, "理由 REASON_SENTINEL 0.888", 0.4050000011920929, 0.324, -20.0, 1)],
                 t_focus=97.15, window=(96.51, 97.79))
    f2 = Finding("x_focus", SEV_WARN, "pitch", "t2", "d2 DETAIL_SENTINEL", [Suggestion("ATC_RAT_PIT_D", DIR_UP, "r REASON_SENTINEL", 0.0036, 0.004, 11.1, 2)],
                 t_focus=125.0)
    f3 = Finding("notch_off", SEV_INFO, None, "t3", "d3 DETAIL_SENTINEL",
                 [Suggestion("INS_LOG_BAT_MASK", DIR_SET, "r3", 0.0, 1.0, None, 3), Suggestion("重心 / 馬達 / 螺旋槳", DIR_CHECK, "r4", priority=4)])
    f4 = Finding("lag_only", SEV_INFO, "yaw", "t5", "d5", [Suggestion("ATC_RAT_YAW_P", DIR_UP, "r5", 0.18, None, None, 5)], t_focus=150.0)
    return TuningReport(t0=60.0, t1=200.0, flight_s=120.0, vehicle="copter", frame="hexa X", param_prefix="ATC_", data={}, axes={},
                        findings=[f1, f2, f3, f4], params={"ATC_RAT_RLL_P": 0.405})


def _section1(text: str) -> list[str]:
    ls = text.splitlines()
    i = ls.index("| 參數 | 目前值 | 建議值 | 單位 | 相對變化 | 預期效果 | 主要風險 |") + 2
    j = ls.index("聯動理由（若有）：")
    return [ln for ln in ls[i:j] if ln]


def _log_bullet(text: str) -> str:
    return next(ln for ln in text.splitlines() if ln.startswith(ex.TEMPLATE_LOG_BULLET))


def test_proposal_draft_gates_values(monkeypatch):
    """多旋翼 → 每個有建議值的參數一列(目前、建議、相對變化、『引擎 A 啟發式、未經證據驗證(代碼 @ m:ss…)』),Log 項目列出發現與時間;
    QuadPlane 未勾選 / 不支援的機型 → 一列佔位(閘門的標籤與原因),沒有任何建議值、參數名、發現代碼、說明文字或理由;勾選後才有值。
    任何情況都不呼叫 ``report.param_file()``、不搬 ``Finding.detail`` / ``Suggestion.reason`` / 標題。"""
    rep = _synthetic_report()
    monkeypatch.setattr(rep, "param_file", lambda: pytest.fail("proposal_draft 不可以產生 .param 內容"), raising=False)
    kw = dict(report=rep, vehicle_text="多旋翼", fw_label="ArduCopter V4.6.3", fw_verified=False, log_name="sim.bin", sha256="ab" * 32,
              scope="整份 log", t_base=60.0)
    out = ex.proposal_draft(gate=_gate("copter"), **kw)
    assert _section1(out) == [
        "| `ATC_RAT_RLL_P` | 0.405 | 0.324 | | -20 % | | 引擎 A 啟發式、未經證據驗證(rate_osc_mid @ 0:37–0:38) |",
        "| `ATC_RAT_PIT_D` | 0.0036 | 0.004 | | +11 % | | 引擎 A 啟發式、未經證據驗證(x_focus @ 1:05) |",
        "| `INS_LOG_BAT_MASK` | 0 | 1 | | — | | 引擎 A 啟發式、未經證據驗證(notch_off) |",
    ]
    assert _log_bullet(out) == (ex.TEMPLATE_LOG_BULLET + " `sim.bin`;引擎 A 的發現:rate_osc_mid(0:37–0:38)、x_focus(1:05)、notch_off(引擎 A 啟發式、未經證據驗證)")
    for sentinel in ("DETAIL_SENTINEL", "REASON_SENTINEL", "TITLE_SENTINEL", "0.777", "0.888", "重心 / 馬達 / 螺旋槳", "ATC_RAT_YAW_P", "lag_only"):
        assert sentinel not in out, sentinel
    assert ex.RISK_TEXT == "引擎 A 啟發式、未經證據驗證"
    for g in (_gate("quadplane"), _gate("plane"), _gate("heli"), _gate("unknown")):
        assert not g.show_values
        hid = ex.proposal_draft(gate=g, **kw)
        assert _section1(hid) == [f"| （數值隱藏：{g.label}；{g.reason}） | | | | | | |"]
        assert _log_bullet(hid) == ex.TEMPLATE_LOG_BULLET + " `sim.bin`;引擎 A 草案數值已隱藏(未勾選『我了解這是未查證草案』或此機型不提供)"
        for s in ("0.324", "0.405", "0.0036", "ATC_RAT_RLL_P", "ATC_RAT_PIT_D", "INS_LOG_BAT_MASK", "rate_osc_mid", "notch_off", "x_focus", "-20 %", "+11 %",
                  "DETAIL_SENTINEL", "REASON_SENTINEL", ex.RISK_TEXT):
            assert s not in hid, (g.label, s)
    assert _section1(ex.proposal_draft(gate=_gate("quadplane", ack=True), **kw)) == _section1(out)                     # 勾選後才有值
    none = ex.proposal_draft(gate=_gate("copter"), **{**kw, "report": TuningReport(60.0, 200.0, 1.0, "copter", "", "ATC_", {}, {}, [], {})})
    assert _section1(none) == ["| （引擎 A 沒有數值建議） | | | | | | |"] and _log_bullet(none).endswith(";引擎 A 沒有數值建議")


def test_proposal_draft_hero_quadplane_hides_engine_a_values_until_acknowledged():
    """Hero 實機(QuadPlane、引擎 A 建議 ``Q_A_RAT_YAW_P`` 0.18 → 0.144):未勾選 → 沒有 0.144、沒有任何建議的參數名、沒有發現的說明文字;勾選後有值與風險欄。"""
    from core import logio, tuning
    ld = logio.load_bin(str(real_logs.require("hero")))
    rep = tuning.analyze(ld, ld.t_base, ld.t_last)
    assert rep.param_prefix == "Q_A_"
    sugg = [s for s in rep.suggestions()]
    assert any(s.param == "Q_A_RAT_YAW_P" and s.proposed == pytest.approx(0.144) for s in sugg)
    kw = dict(report=rep, vehicle_text="QuadPlane quad X · ArduPlane 4.6.3", fw_label="ArduPlane V4.6.3", fw_verified=False, log_name="2026-10-26 15-32-54.bin",
              sha256=real_logs.HERO.sha256, scope="整份 log", t_base=ld.t_base)
    hid = ex.proposal_draft(gate=_gate("quadplane"), **kw)
    assert "0.144" not in hid and ex.RISK_TEXT not in hid
    assert not [s.param for s in sugg if s.param in hid]
    assert not [f.code for f in rep.findings if f.code in hid]
    assert not [f.detail for f in rep.findings if f.detail and f.detail in hid] and not [s.reason for s in sugg if s.reason and s.reason in hid]
    shown = ex.proposal_draft(gate=_gate("quadplane", ack=True), **kw)
    rows = _section1(shown)
    assert "| `Q_A_RAT_YAW_P` | 0.18 | 0.144 | | -20 % | | 引擎 A 啟發式、未經證據驗證(rate_underdamped @ 4:03) |" in rows
    assert rows and all(r.startswith("| `") and r.endswith(" |") and ex.RISK_TEXT in r for r in rows)
    assert not [f.detail for f in rep.findings if f.detail and f.detail in shown]
    assert "0.144" not in "".join(ln for ln in shown.splitlines() if ln.startswith(ex.TEMPLATE_LOG_BULLET))                    # Log 項目只有代碼與時間


# ================================================================ 9. 格式化與模組本身

def test_fmt_helpers_match_ui_tuning():
    """``fmt_param`` / ``fmt_pct`` 與 ``ui/tuning.py``(匯入 PyQt6,這個模組不能用)逐字相同。"""
    from ui import tuning as tui
    params = [None, "x", "0.25", float("nan"), float("inf"), -float("inf"), 0, 0.0, -0.0, 1, 1.0, -3, 180223, 180223.0, 1e9, 1e9 + 0.5, 2e9, 123.456,
              -123.456, 100.0, 99.99, 99.995, 0.18000000715255737, 0.144, 0.0036, -0.5, 12.3456789, 0.00012345, 1.5e-7, True]
    pcts = [None, "x", float("nan"), 0, 0.0, -0.0, 0.4, -0.4, 0.5, -0.5, 1.5, 20, -20, -20.0, -25.6, 11.1, 100.5, 1e6, "-10"]
    for v in params:
        assert ex.fmt_param(v) == tui.fmt_param(v), v
    for v in pcts:
        assert ex.fmt_pct(v) == tui.fmt_pct(v), v
    assert ex.MINUS == tui.MINUS == "-" and ex.fmt_pct(-20.0) == "-20 %" and ex.fmt_param(0.18000000715255737) == "0.18"


def test_exporting_module_is_qt_free_and_imports_pid_advisor_only_in_functions():
    """``ui/pid/exporting.py``:任何層級都不匯入 PyQt6 / matplotlib / ``ui.tuning`` / ``ui.plots``;``pid_advisor`` 只在函式內匯入;沒有 ``print``;
    頂層只匯入標準庫、``core.pid_summary`` 與 ``ui.pid.session``(都不含 Qt)。"""
    src = (ROOT / "ui" / "pid" / "exporting.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(("." * n.level) + (n.module or ""))
    assert not {m for m in mods if m.split(".")[0] in ("PyQt6", "matplotlib") or m.lstrip(".") in ("tuning", "plots", "ui.tuning", "ui.plots")}, mods
    top = set()
    for n in tree.body:
        if isinstance(n, ast.Import):
            top |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            top.add(("." * n.level) + (n.module or ""))
    assert not any("pid_advisor" in m for m in top), top
    assert top <= {"__future__", "math", "os", "collections.abc", "pathlib", "typing", "core.pid_summary", ".session"}, top
    assert "pid_advisor" in mods                                                         # 函式內的延遲匯入
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"]
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "param_file"]   # 不產生 .param 內容
