"""閘門工具本身的測試(Stage 0):``tests/tools/run_gate.py``、``tests/tools/old_folder_audit.py``、``tests/real_logs.py``。

這些工具是之後每個階段的把關人,所以它們自己要有測試:閘門會抓到『多出來的紅燈』『過期的已知紅燈』『計數漂移』;稽核工具**真的唯讀**
(對一個合成的『舊資料夾』跑完後,裡面每個檔案的內容與修改時間都沒變、不會產生任何新檔),抓得到舊資料夾獨有的檔案與內容差異;
釘選工具對『缺檔 → 略過』『大小不符 → 失敗』的區分。全部用合成資料,不需要真實 log。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from tests.tools import mutate_guard, old_folder_audit, run_gate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

DFLOG_OUT = """\
[test_a]
  ok(0.1 s)

[test_sim_sources_unchanged]
  !! 失敗:AssertionError: ('single', 7)
Traceback (most recent call last):

============================================================
18/19 通過
"""


# ---------------------------------------------------------------- run_gate

def test_gate_parses_script_summaries_and_failed_names():
    p = run_gate.parse_script(DFLOG_OUT)
    assert (p["passed"], p["total"]) == (18, 19) and p["failed_names"] == ["test_sim_sources_unchanged"]
    assert run_gate.parse_script("[OK] x\n[OK] y\n[FAIL] z\n全部通過\n")["checks_ok"] == 2
    assert run_gate.parse_script("x\n3 項失敗\n")["summary"] == "3 項失敗"


def test_gate_known_red_is_a_name_whitelist(monkeypatch):
    monkeypatch.setattr(run_gate, "known_red", lambda: {"tests/test_dflog.py": {"test_sim_sources_unchanged"}})
    spec = {"file": "tests/test_dflog.py", "total": 19, "passed": 18}
    assert run_gate.judge_script(spec, 1, DFLOG_OUT)["ok"]                                   # 基準:18/19,唯一的紅燈在清單內
    second = DFLOG_OUT.replace("[test_a]\n  ok(0.1 s)", "[test_a]\n  !! 失敗:ValueError: x").replace("18/19", "17/19")
    j = run_gate.judge_script(spec, 1, second)
    assert not j["ok"] and any("KNOWN_RED" in n for n in j["notes"])                         # 清單外多一個紅燈 → 失敗
    j = run_gate.judge_script({"file": "tests/test_dflog.py", "total": 19, "passed": 19}, 0, "x\n19/19 通過\n")
    assert not j["ok"] and any("過期" in n for n in j["notes"])                              # 清單內的已經好了 → 清單過期 → 失敗
    j = run_gate.judge_script({"file": "tests/test_core.py", "total": 36, "passed": 36}, 0, "x\n35/35 通過\n")
    assert not j["ok"] and any("計數" in n for n in j["notes"])                              # 計數漂移 → 失敗(不只看結束碼)
    j = run_gate.judge_script({"file": "tests/test_core.py"}, 1, "boom\n")
    assert not j["ok"]                                                                       # 非 0 結束碼又抓不到名稱 → 失敗
    j = run_gate.judge_script({"file": "tests/test_gui.py", "checks": 2}, 0, "  [OK]  a\n  [OK]  b\n\n全部通過\n")
    assert j["ok"]
    assert not run_gate.judge_script({"file": "tests/test_gui.py", "checks": 3}, 0, "  [OK]  a\n  [OK]  b\n\n全部通過\n")["ok"]


def test_gate_pytest_judgement_uses_the_baseline_counts():
    base = json.loads((ROOT / "tests" / "tools" / "gate_baseline.json").read_text(encoding="utf-8"))["pid_pytest"]
    n = base["min_passed"]
    assert run_gate.judge_pytest(0, f"....\n{n} passed in 20.00s\n")["ok"]
    assert run_gate.judge_pytest(0, f"....\n{n + 5} passed in 20.00s\n")["ok"]                # 測試只會增加
    assert not run_gate.judge_pytest(0, f"....\n{n - 1} passed in 20.00s\n")["ok"]             # 少一個 → 失敗
    assert not run_gate.judge_pytest(1, f"F\n1 failed, {n} passed in 20.00s\n")["ok"]
    assert not run_gate.judge_pytest(0, f"....\n{n} passed, 1 skipped in 20.00s\n")["ok"]      # 本機不該有任何略過


def test_gate_pytest_judgement_uses_each_suites_own_baseline():
    """每個 pytest 套件各有自己的基準(改版計畫 1 的 shell_pytest 只有二十幾個測試,不能拿 pid_pytest 的 1000 多個來比)。"""
    bases = json.loads((ROOT / "tests" / "tools" / "gate_baseline.json").read_text(encoding="utf-8"))
    assert all(n in bases for n, sp in run_gate.suites().items() if sp["kind"] == "pytest")
    n = bases["shell_pytest"]["min_passed"]
    assert run_gate.judge_pytest(0, f"....\n{n} passed in 0.30s\n", "shell_pytest")["ok"]
    assert not run_gate.judge_pytest(0, f"....\n{n - 1} passed in 0.30s\n", "shell_pytest")["ok"]

def test_gate_definitions_cover_the_plan():
    s = run_gate.suites()
    assert run_gate.GATES["fast"] == ["pid_pytest", "test_dflog", "test_logindex_api", "test_tuning_fast", "test_core", "test_expr", "golden"]
    assert sum(s[n]["total"] for n in run_gate.CRASH_TESTS) == 405
    for g, names in run_gate.GATES.items():
        for n in names:
            assert n in s, (g, n)
            if s[n]["kind"] == "script":
                assert (ROOT / s[n]["file"]).exists(), s[n]["file"]
    assert s["test_tuning_fast"]["env"] == {"TUNING_MATRIX": "0"} and "env" not in s["test_tuning_full"]
    assert any(a.endswith("test_pid_golden.py") for a in s["pid_pytest"]["argv"]) and "-p" in s["pid_pytest"]["argv"]
    env = run_gate.child_env()
    assert env["PYTHONDONTWRITEBYTECODE"] == "1" and env["QT_QPA_PLATFORM"] == "offscreen" and env["PYTHONIOENCODING"] == "utf-8"


def test_gate_mutants_judgement():
    """G-GUARD(離線守衛的變異測試):任何 [FAIL] 行、結束碼不是 0、或根本沒跑完整(OK 行太少)都算失敗。"""
    n = run_gate.EXPECTED_MUTANTS
    good = "[OK  ] baseline(未變異拷貝)\n" + "".join(f"[OK  ] M{i} x\n" for i in range(n)) + f"mutate_guard: 全部被預定的那一層抓到({n} 個變異體)\n"
    assert run_gate.judge_mutants(0, good)["ok"]
    assert not run_gate.judge_mutants(1, good)["ok"]
    assert not run_gate.judge_mutants(0, good.replace("[OK  ] M3", "[FAIL] M3"))["ok"]
    short = "[OK  ] baseline\n" + "".join(f"[OK  ] M{i} x\n" for i in range(n - 1)) + f"mutate_guard: all caught ({n - 1})\n"      # 少一個變異體也不算完整
    assert not run_gate.judge_mutants(0, short)["ok"]
    if os.name == "nt":                                                                          # 變異體的個數釘在 mutate_guard 本身(新增變異體時 EXPECTED_MUTANTS 一起調)
        assert n == len(mutate_guard.MUTANTS), (n, sorted(mutate_guard.MUTANTS))
    partial = "[OK  ] baseline\n" + "".join(f"[OK  ] M{i} x\n" for i in range(12)) + "mutate_guard: all caught (12)\n"
    assert not run_gate.judge_mutants(0, partial)["ok"]                                       # 只跑了一部分變異體(--only)不算整個閘門通過
    assert not run_gate.judge_mutants(0, "[OK  ] baseline(未變異拷貝)\nmutate_guard: 有問題(0 個變異體)\n")["ok"]
    assert run_gate.GATES["guard"] == ["guard_mutants"] and "guard_mutants" in run_gate.GATES["all"]
    assert run_gate.suites()["guard_mutants"]["argv"] == ["tests/tools/mutate_guard.py"]


def test_gate_budget_judgement():
    """G-BUDGET(共用讀取器的時間 / 記憶體預算):任何 [FAIL ] 行、結束碼不是 0、或一項都沒量到(全部缺檔略過)都算失敗。"""
    good = "[ok   ] hero_open   wall 0.35 s  peak 112.3 MB\n[ok   ] copter124_rate wall 4.6 s peak 1238.0 MB\n[skip ] copter121_open: 真實 log 121 不在這台機器上\n"
    assert run_gate.judge_budget(0, good)["ok"]
    assert not run_gate.judge_budget(1, good)["ok"]
    assert not run_gate.judge_budget(0, good + "[FAIL ] copter124_yaw wall 5 s peak 1600.0 MB\n")["ok"]
    assert not run_gate.judge_budget(0, "[skip ] hero_open: 缺檔\n")["ok"]                      # 什麼都沒量到 = 沒證明任何事
    assert run_gate.GATES["budget"] == ["reader_budget"] and "reader_budget" in run_gate.GATES["all"]
    assert run_gate.suites()["reader_budget"]["argv"] == ["tests/tools/reader_budget.py", "gate"]


def test_gate_golden_judgement_accepts_declared_hero_changes():
    """G-FAST 的黃金判定(Stage 4 起 Hero 有宣告差異,不再是 20/20 位元相同):Hero 那一行必須是 [ok]、而且跑完 20 個檔;任何 [FAIL] / [error] 行或結束碼不是 0 都失敗。"""
    hero_ok = "[ok     ] hero       mode=manifest reader=path: 9/20 files identical, 0 superseded (pinned), 12 diffs (0 not allowed, 0 declared-but-absent, 10 added keys allowed), 2.6s"
    engine = "[ok     ] engine_a/124_seg1: report 5478 B (master 5478 B) identical=True param identical=True 4.7s"
    assert run_gate.judge_golden(0, f"{hero_ok}\n{engine}\n")["ok"]
    assert not run_gate.judge_golden(1, f"{hero_ok}\n{engine}\n")["ok"]
    assert not run_gate.judge_golden(1, hero_ok.replace("[ok     ]", "[FAIL   ]") + "\n")["ok"]
    assert not run_gate.judge_golden(0, "[ok     ] copter120  mode=manifest reader=path: 1/22 files identical, 21 superseded (pinned), 0 diffs\n")["ok"]      # 沒有 Hero 那一行 = 沒證明任何事
    assert not run_gate.judge_golden(0, hero_ok.replace("9/20", "9/19") + "\n")["ok"]                                                          # 沒跑完 20 個檔


# ---------------------------------------------------------------- real_logs

def test_real_logs_pins_are_well_formed():
    assert set(real_logs.LOGS) == {"hero", *real_logs.COPTER_KEYS}
    assert sum(lg.size for lg in real_logs.COPTER.values()) == 2_169_958_400                  # 約 2.17 GB
    for lg in (*real_logs.LOGS.values(), real_logs.HERO_PARAM):
        assert len(lg.sha256) == 64 and int(lg.sha256, 16) >= 0 and lg.size > 0
    assert real_logs.HERO.size == 20_755_925 and real_logs.HERO.sha256.startswith("d1d9c093abce")


def test_real_logs_missing_skips_but_wrong_content_fails(tmp_path, monkeypatch):
    f = tmp_path / "x.bin"
    monkeypatch.setitem(real_logs.LOGS, "tmp", real_logs.RealLog("tmp", str(f), 5, hashlib.sha256(b"hello").hexdigest(), "multicopter", "t"))
    assert not real_logs.present("tmp") and real_logs.problems("tmp") == ["缺檔"]
    with pytest.raises(pytest.skip.Exception):                                                 # 缺檔 → 乾淨略過
        real_logs.require("tmp")
    f.write_bytes(b"hello")
    assert real_logs.problems("tmp", full=True) == [] and real_logs.require("tmp", full=True) == f
    f.write_bytes(b"hello!")                                                                   # 大小不符
    with pytest.raises(pytest.fail.Exception):
        real_logs.require("tmp")
    f.write_bytes(b"jello")                                                                    # 大小相同、內容不同:只有 sha256 抓得到
    assert real_logs.problems("tmp") == []
    real_logs.sha256_of.cache_clear()
    assert real_logs.problems("tmp", full=True) and "sha256" in real_logs.problems("tmp", full=True)[0]
    with pytest.raises(pytest.fail.Exception):
        real_logs.require("tmp", full=True)
    real_logs.sha256_of.cache_clear()


# ---------------------------------------------------------------- old_folder_audit(唯讀)

def _tree(root: Path, files: dict[str, bytes]) -> None:
    for rel, b in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)


def _snapshot(root: Path) -> dict[str, tuple[str, int]]:
    return {p.relative_to(root).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir", p.stat().st_mtime_ns)
            for p in sorted(root.rglob("*"))}


def test_old_folder_audit_is_read_only_and_finds_differences(tmp_path):
    old, proj = tmp_path / "old", tmp_path / "proj"
    same = {"pid_advisor/a.py": b"a", "tests/test_pid_x.py": b"t", "docs/HANDOFF_pid_advisor_zh.md": b"old note", "pid_advisor/PORTING.md": b"old port",
            "core/x.py": b"x", "var/pid_advisor/f.bin": b"v"}
    _tree(old, {**same, "only_in_old.txt": b"o", "pid_advisor/gone.md": b"g", ".pytest_cache/c": b"c", "core/__pycache__/x.pyc": b"p", "readme.md": b"r Projects\\vio_ate_studio"})
    _tree(proj, {**same, "docs/HANDOFF_pid_advisor_zh.md": b"new note", "pid_advisor/PORTING.md": b"new port", "pid_advisor/a.py": b"CHANGED", "only_in_proj.txt": b"p"})
    before = _snapshot(old)
    rep = old_folder_audit.audit(old, proj, [], full_sha=False)
    assert _snapshot(old) == before                                                          # 舊資料夾:內容、修改時間、檔案清單都沒變
    assert rep["files"]["old_only"] == ["only_in_old.txt", "pid_advisor/gone.md", "readme.md"]  # 快取不算
    assert "only_in_proj.txt" in rep["files"]["project_only"]
    assert rep["identity"]["unexpected_different"] == ["pid_advisor/a.py"]                    # 例外清單之外的差異被抓到
    assert set(rep["identity"]["different"]) == {"pid_advisor/a.py", "docs/HANDOFF_pid_advisor_zh.md", "pid_advisor/PORTING.md"}
    assert not rep["ok"] and any("獨有" in b or "舊資料夾有" in b for b in rep["blocking"])
    assert rep["old_is_git_repo"] is False
    md = old_folder_audit.to_markdown(rep)
    assert "only_in_old.txt" in md and "阻擋項" in md


def test_old_folder_audit_clean_case_and_missing_old(tmp_path):
    old, proj = tmp_path / "old", tmp_path / "proj"
    files = {"pid_advisor/a.py": b"a", "core/x.py": b"x"}
    _tree(old, files)
    _tree(proj, {**files, "extra.py": b"e"})
    rep = old_folder_audit.audit(old, proj, [], full_sha=False)
    assert rep["files"]["old_only"] == [] and rep["identity"]["unexpected_different"] == []
    assert not any("舊資料夾有" in b for b in rep["blocking"])                                 # (阻擋項只可能來自本機真實 log 的釘選,與這裡的合成樹無關)
    gone = old_folder_audit.audit(tmp_path / "nope", proj, [], full_sha=False)
    assert not gone["ok"] and "不存在" in gone["blocking"][0]


def test_old_folder_audit_refuses_to_write_inside_the_old_folder(tmp_path):
    old = tmp_path / "old"
    _tree(old, {"a.txt": b"a"})
    with pytest.raises(SystemExit):
        old_folder_audit.main(["--old", str(old), "--project", str(tmp_path), "--out", str(old / "reports")])
    assert not (old / "reports").exists()


def test_old_folder_audit_source_never_opens_for_writing():
    """原始碼層級的保證:稽核工具對舊資料夾只用 scandir / open(…, 'rb');沒有任何 write / rename / remove / subprocess 呼叫,也不匯入舊資料夾。"""
    import ast
    src = (ROOT / "tests" / "tools" / "old_folder_audit.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_attrs = {"unlink", "rmdir", "rename", "replace", "remove", "rmtree", "copy", "copy2", "copytree", "move", "utime", "chmod", "touch", "symlink_to", "system", "popen"}
    hits = [f"{n.lineno}: .{n.attr}" for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in banned_attrs]
    assert hits == [], hits
    imports = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not ({"subprocess", "shutil", "socket"} & imports), imports
    opens = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "open"]
    assert opens and all(len(c.args) >= 2 and getattr(c.args[1], "value", None) == "rb" for c in opens)   # 每個 open 都是明確的 'rb'
    writes = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in ("write_text", "write_bytes", "mkdir")]
    assert len(writes) == 3 and all(src.splitlines()[w - 1].lstrip().startswith(("(out", "out.mkdir")) for w in writes), writes   # 只寫報告目錄(--out,已檢查不在舊資料夾內)
