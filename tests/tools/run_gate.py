"""PID 整合的閘門執行器(計畫第 9 節『通用規則』的 G-FAST / G-ENGINE / G-GUI / G-CRASH)。

  python tests/tools/run_gate.py fast      # G-FAST   約 6 分鐘:pid pytest + test_dflog + test_logindex_api + TUNING_MATRIX=0 test_tuning + test_core + test_expr + pid_golden check
  python tests/tools/run_gate.py engine    # G-ENGINE 約 2 分鐘:test_sim_tuning、完整矩陣 test_tuning、test_tuning_ui
  python tests/tools/run_gate.py gui       # G-GUI    約 1 分鐘:test_gui、test_plots_ui、test_timeline_ui、test_fieldplot_ui、test_map3d
  python tests/tools/run_gate.py crash     # G-CRASH  約 4 分鐘:十個 test_crash_* + test_crash_card(凡是 core/dflog.py、core/logio.py 有改就必跑)
  python tests/tools/run_gate.py copter    # G-COPTER 約 6 分鐘:pid_golden check --all(117~124 的 Copter 母帶重跑;121 不含)
  python tests/tools/run_gate.py guard     # G-GUARD  約 4 分鐘:離線守衛的變異測試(tests/tools/mutate_guard.py;B/C/D/E 等變異體必須被預定的那一層抓到)
  python tests/tools/run_gate.py budget    # G-BUDGET 約 1.5 分鐘:共用讀取器與無頭 API 的時間 / 記憶體預算(tests/tools/reader_budget.py;Hero 開檔、log 124 一個子命令、log 121 開檔、三份 log 的 analyze_all 全流程)
  python tests/tools/run_gate.py all       # fast + engine + gui + crash + guard + budget

每個子行程用同一組環境:``PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen``、``python -X utf8``、從專案根目錄執行、pytest 一律 ``-p no:cacheprovider``
(專案追蹤了 42 個 ``__pycache__`` 檔,不關 bytecode 會弄髒工作樹)。判定:

* 腳本式測試(tests/test_*.py 自己有 main):結束碼 + 結尾的 ``N/M 通過`` 或 ``全部通過``;失敗的測試名稱集合必須**恰等於** ``tests/KNOWN_RED.txt`` 裡屬於該檔的名稱
  (清單外多一個紅燈、或清單內的已經好了,都算失敗);已知紅燈只讓『18/19』這種計數成立,不會掩蓋第二個失敗;
* pytest:``failed == 0``、``passed >= tests/tools/gate_baseline.json`` 的 ``min_passed``(測試只會增加)、略過數不超過 ``max_skipped``;
* 閘門前後 ``git status --porcelain -uall`` 與其中每個檔案的 sha256 必須完全一致(測試不弄髒工作樹)。
用法細節:``--only NAME`` 只跑一個套件;``--json FILE`` 另存結果。結束碼 0 = 全部通過。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

BASELINE_PATH = ROOT / "tests" / "tools" / "gate_baseline.json"
KNOWN_RED_PATH = ROOT / "tests" / "KNOWN_RED.txt"

CRASH_TESTS = {  # 檔名 -> 基準測試數(405 項)
    "test_crash_engine": 37, "test_crash_vibration": 57, "test_crash_attitude": 31, "test_crash_compass": 52, "test_crash_endstate": 38,
    "test_crash_failsafe": 39, "test_crash_ground": 28, "test_crash_motor": 39, "test_crash_nav": 44, "test_crash_power": 40,
}


def known_red() -> dict[str, set[str]]:
    """{'tests/test_dflog.py': {'test_sim_sources_unchanged'}}"""
    out: dict[str, set[str]] = {}
    for ln in KNOWN_RED_PATH.read_text(encoding="utf-8").splitlines():
        ln = ln.split("#")[0].strip()
        if ln:
            f, _, name = ln.partition("::")
            out.setdefault(f, set()).add(name)
    return out


def suites() -> dict[str, dict]:
    from tests import real_logs
    pid_tests = sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "tests").glob("test_pid_*.py"))
    s: dict[str, dict] = {
        "pid_pytest": {"kind": "pytest", "argv": ["-m", "pytest", *pid_tests, "-p", "no:cacheprovider", "-q"]},
        "test_dflog": {"kind": "script", "file": "tests/test_dflog.py", "total": 19, "passed": 18},
        "test_logindex_api": {"kind": "script", "file": "tests/test_logindex_api.py", "total": 14, "passed": 14},
        "test_tuning_fast": {"kind": "script", "file": "tests/test_tuning.py", "env": {"TUNING_MATRIX": "0"}, "total": 41, "passed": 41},
        "test_core": {"kind": "script", "file": "tests/test_core.py", "total": 36, "passed": 36},
        "test_expr": {"kind": "script", "file": "tests/test_expr.py", "total": 29, "passed": 29},
        "golden": {"kind": "golden", "argv": ["tests/pid_golden.py", "check"]},
        "test_sim_tuning": {"kind": "script", "file": "tests/test_sim_tuning.py", "total": 19, "passed": 19},
        "test_tuning_full": {"kind": "script", "file": "tests/test_tuning.py", "total": 41, "passed": 41},
        "test_tuning_ui": {"kind": "script", "file": "tests/test_tuning_ui.py", "checks": 106},
        "test_gui": {"kind": "script", "file": "tests/test_gui.py", "checks": 141},
        "shell_pytest": {"kind": "pytest", "argv": ["-m", "pytest", "tests/test_shell_ui.py", "tests/test_board_ui.py", "tests/test_vio_model.py", "tests/test_vio_page_ui.py", "tests/test_crash_model.py", "tests/test_crash_page_ui.py", "tests/test_flow_model.py", "tests/test_flow_page_ui.py", "tests/test_ekf_model.py", "tests/test_ekf_page_ui.py", "tests/test_overview_model.py", "tests/test_board_page_ui.py", "-p", "no:cacheprovider", "-q"]},
        "test_plots_ui": {"kind": "script", "file": "tests/test_plots_ui.py", "checks": 39},
        "test_timeline_ui": {"kind": "script", "file": "tests/test_timeline_ui.py", "checks": 191},
        "test_fieldplot_ui": {"kind": "script", "file": "tests/test_fieldplot_ui.py", "checks": 180},
        "test_map3d": {"kind": "script", "file": "tests/test_map3d.py", "checks": 124},
        "golden_copter": {"kind": "golden", "argv": ["tests/pid_golden.py", "check", "--all"], "timeout": 1800},
        "guard_mutants": {"kind": "mutants", "argv": ["tests/tools/mutate_guard.py"], "timeout": 1200},
        "reader_budget": {"kind": "budget", "argv": ["tests/tools/reader_budget.py", "gate"], "timeout": 1200},
    }
    for name, n in CRASH_TESTS.items():
        s[name] = {"kind": "script", "file": f"tests/{name}.py", "total": n, "passed": n}
    n_card = 16 if real_logs.present("121") else 8
    s["test_crash_card"] = {"kind": "script", "file": "tests/test_crash_card.py", "total": n_card, "passed": n_card}
    return s


GATES = {
    "fast": ["pid_pytest", "test_dflog", "test_logindex_api", "test_tuning_fast", "test_core", "test_expr", "golden"],
    "engine": ["test_sim_tuning", "test_tuning_full", "test_tuning_ui"],
    "gui": ["test_gui", "shell_pytest", "test_plots_ui", "test_timeline_ui", "test_fieldplot_ui", "test_map3d"],
    "crash": [*CRASH_TESTS, "test_crash_card"],
    "copter": ["golden_copter"],
    "guard": ["guard_mutants"],
    "budget": ["reader_budget"],
}
GATES["all"] = [*GATES["fast"], *GATES["engine"], *GATES["gui"], *GATES["crash"], *GATES["guard"], *GATES["budget"]]


def child_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen"})
    # 黃金母帶是逐位元比對:OpenBLAS 在這台 Ryzen 9900X 自動選的 AVX-512 核心會讓 yaw 的結果差上千 ulp;固定 Haswell 核心才重現母帶(2026-11-30)
    env.setdefault("OPENBLAS_CORETYPE", "Haswell")
    env.pop("TUNING_MATRIX", None)
    env.update(extra or {})
    return env


def run_py(argv: list[str], env_extra: dict[str, str] | None, timeout: int) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    try:
        cp = subprocess.run([sys.executable, "-X", "utf8", *argv], cwd=ROOT, env=child_env(env_extra), capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=timeout)
        return cp.returncode, (cp.stdout or "") + "\n" + (cp.stderr or ""), time.perf_counter() - t0
    except subprocess.TimeoutExpired as e:
        return 124, f"TIMEOUT after {timeout}s\n{(e.stdout or b'')!r}", time.perf_counter() - t0


def parse_script(out: str) -> dict:
    m = re.findall(r"^\s*(\d+)/(\d+)\s*通過", out, flags=re.M)
    res: dict = {"summary": None}
    if m:
        res["passed"], res["total"] = int(m[-1][0]), int(m[-1][1])
        res["summary"] = f"{m[-1][0]}/{m[-1][1]} 通過"
    elif re.search(r"^\s*全部通過", out, flags=re.M):
        res["summary"] = "全部通過"
    else:
        mm = re.findall(r"^\s*(\d+) 項失敗", out, flags=re.M)
        if mm:
            res["summary"] = f"{mm[-1]} 項失敗"
    res["checks_ok"] = len(re.findall(r"\[OK\]", out))
    res["checks_fail"] = len(re.findall(r"\[FAIL\]", out))
    failed, cur = set(), None
    for ln in out.splitlines():
        h = re.match(r"^\[(test_\w+)\]\s*$", ln)
        if h:
            cur = h.group(1)
        elif cur and "!! 失敗" in ln:
            failed.add(cur)
    res["failed_names"] = sorted(failed)
    return res


def judge_script(spec: dict, rc: int, out: str) -> dict:
    p = parse_script(out)
    kr = known_red().get(spec["file"], set())
    failed = set(p["failed_names"])
    notes: list[str] = []
    ok = True
    if rc == 0:
        if kr:
            ok = False
            notes.append(f"KNOWN_RED 過期:{sorted(kr)} 已經不紅了,請從清單移除")
    else:
        if not failed:
            ok = False
            notes.append("結束碼非 0,但抓不到失敗的測試名稱")
        elif failed != kr:
            ok = False
            notes.append(f"紅燈集合 {sorted(failed)} != KNOWN_RED {sorted(kr)}")
    if "total" in spec and (p.get("total") != spec["total"] or p.get("passed") != spec["passed"]):
        ok = False
        notes.append(f"計數 {p.get('passed')}/{p.get('total')} != 基準 {spec['passed']}/{spec['total']}")
    if "checks" in spec:
        if p["checks_ok"] != spec["checks"] or p["checks_fail"]:
            ok = False
            notes.append(f"檢查數 OK {p['checks_ok']} FAIL {p['checks_fail']} != 基準 {spec['checks']} / 0")
    if rc == 0 and p["summary"] is None:
        ok = False
        notes.append("抓不到結尾的通過摘要")
    return {"ok": ok, "summary": p["summary"], "passed": p.get("passed"), "total": p.get("total"), "checks_ok": p["checks_ok"],
            "checks_fail": p["checks_fail"], "failed_names": sorted(failed), "known_red_only": bool(failed) and failed == kr, "notes": notes}


def judge_pytest(rc: int, out: str, suite: str = "pid_pytest") -> dict:
    base = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))[suite]
    line = ""
    for ln in out.splitlines():
        if re.search(r"\b(passed|failed|error|errors|skipped)\b", ln) and re.search(r"\bin [\d.]+s\b", ln):
            line = ln.strip()
    cnt = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|errors?|skipped|deselected|xfailed|xpassed)", line)}
    passed, failed = cnt.get("passed", 0), cnt.get("failed", 0) + cnt.get("error", 0) + cnt.get("errors", 0)
    skipped = cnt.get("skipped", 0)
    notes = []
    ok = rc == 0 and failed == 0
    if passed < base["min_passed"]:
        ok = False
        notes.append(f"passed {passed} < 基準 {base['min_passed']}(測試只會增加)")
    if skipped > base["max_skipped"]:
        ok = False
        notes.append(f"skipped {skipped} > {base['max_skipped']}")
    return {"ok": ok, "summary": line, "passed": passed, "failed": failed, "skipped": skipped, "notes": notes}


def judge_golden(rc: int, out: str) -> dict:
    notes = []
    ok = rc == 0
    rows = [ln for ln in out.splitlines() if ln.startswith("[")]
    bad = [ln for ln in rows if ln.startswith(("[FAIL", "[error"))]
    if bad:
        ok = False
        notes += bad
    hero = [ln for ln in rows if "hero" in ln and "files identical" in ln]
    if "--all" not in out and not any(re.search(r"\b\d+/20 files identical", ln) and ln.startswith("[ok") for ln in hero):
        ok = False
        notes.append("hero 沒有跑完 20 個檔、或不是 [ok](Stage 4 起 Hero 有宣告差異:少數檔案不是位元相同,但差異集合必須恰等於宣告)")
    return {"ok": ok, "summary": " | ".join(r[:110] for r in rows), "notes": notes}


#: mutate_guard.MUTANTS 的個數（Windows；Stage 3 起含 V、Stage 5 起含 W、Stage 7 起含 X、第四批審查起含 Z）。test_pid_gate_tools 釘住它與 mutate_guard 一致，新增變異體時兩處一起調。
EXPECTED_MUTANTS = 29


def judge_mutants(rc: int, out: str) -> dict:
    """tests/tools/mutate_guard.py:結束碼 0 且基準 + 每個變異體都 [OK](任何 [FAIL] 行都算失敗)。"""
    rows = [ln for ln in out.splitlines() if ln.startswith(("[OK", "[FAIL"))]
    bad = [ln for ln in rows if ln.startswith("[FAIL")]
    ok = rc == 0 and not bad and any("baseline" in ln for ln in rows) and sum(ln.startswith("[OK") for ln in rows) >= EXPECTED_MUTANTS + 1
    notes = bad or ([] if ok else [f"變異測試沒有跑完整(少於 {EXPECTED_MUTANTS + 1} 個 OK 行:基準 + {EXPECTED_MUTANTS} 個變異體)或結束碼不是 0"])
    last = [ln for ln in out.splitlines() if ln.startswith("mutate_guard:")]
    return {"ok": ok, "summary": last[-1] if last else "", "notes": notes}


def judge_budget(rc: int, out: str) -> dict:
    """tests/tools/reader_budget.py gate:每一行 [ok   ] 是一項預算(時間 / 峰值記憶體)通過、[FAIL ] 超標或 probe 失敗、[skip ] log 不在這台機器上。
    結束碼 0、沒有 [FAIL ]、至少有一項真的量過(全部略過 = 沒有證明任何事)才算過。"""
    rows = [ln for ln in out.splitlines() if ln.startswith(("[ok", "[FAIL", "[skip"))]
    bad = [ln for ln in rows if ln.startswith("[FAIL")]
    n_ok = sum(ln.startswith("[ok") for ln in rows)
    ok = rc == 0 and not bad and n_ok >= 1
    notes = bad or ([] if ok else ["沒有任何一項預算被量到(log 全部缺檔?)或結束碼不是 0"])
    return {"ok": ok, "summary": f"{n_ok} 項預算通過,{sum(ln.startswith('[skip') for ln in rows)} 項略過", "notes": notes, "rows": [r[:150] for r in rows]}


def git_snapshot() -> dict[str, str]:
    cp = subprocess.run(["git", "status", "--porcelain=v1", "-uall"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    snap: dict[str, str] = {}
    for ln in cp.stdout.splitlines():
        path = ln[3:].strip().strip('"')
        p = ROOT / path
        sha = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and p.stat().st_size < 200_000_000 else "-"
        snap[f"{ln[:2]} {path}"] = sha
    return snap


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gate", choices=sorted(GATES))
    ap.add_argument("--only", action="append", help="只跑這個套件(可重複)")
    ap.add_argument("--json", help="結果另存 JSON")
    ap.add_argument("--no-git-check", action="store_true")
    args = ap.parse_args(argv)
    spec = suites()
    names = [n for n in GATES[args.gate] if not args.only or n in args.only]
    before = None if args.no_git_check else git_snapshot()
    results = []
    t_all = time.perf_counter()
    for n in names:
        sp = spec[n]
        if sp["kind"] == "pytest":
            rc, out, secs = run_py(sp["argv"], None, sp.get("timeout", 1200))
            j = judge_pytest(rc, out, n)
        elif sp["kind"] == "golden":
            rc, out, secs = run_py(sp["argv"], None, sp.get("timeout", 900))
            j = judge_golden(rc, out)
        elif sp["kind"] == "mutants":
            rc, out, secs = run_py(sp["argv"], None, sp.get("timeout", 1200))
            j = judge_mutants(rc, out)
        elif sp["kind"] == "budget":
            rc, out, secs = run_py(sp["argv"], None, sp.get("timeout", 1200))
            j = judge_budget(rc, out)
            for r in j.get("rows", []):
                print("        " + r)
        else:
            rc, out, secs = run_py([sp["file"]], sp.get("env"), sp.get("timeout", 1200))
            j = judge_script(sp, rc, out)
        results.append({"name": n, "rc": rc, "secs": round(secs, 1), **j})
        flag = "OK  " if j["ok"] else "FAIL"
        extra = " (已知紅燈)" if j.get("known_red_only") else ""
        print(f"[{flag}] {n:20s} {secs:6.1f}s rc={rc}  {j.get('summary') or ''}{extra}", flush=True)
        for note in j["notes"]:
            print(f"        - {note}")
        if not j["ok"]:
            print("        ---- 輸出尾端 ----")
            for ln in out.strip().splitlines()[-12:]:
                print("        " + ln[:200])
    git_ok = True
    if before is not None:
        after = git_snapshot()
        if after != before:
            git_ok = False
            changed = sorted(set(before) ^ set(after)) or sorted(k for k in after if after[k] != before.get(k))
            print(f"[FAIL] git status / 工作樹內容在閘門前後不同:{changed[:10]}")
        else:
            print(f"[OK  ] git status 與其中 {len(after)} 個檔案的內容在閘門前後完全相同")
    ok = all(r["ok"] for r in results) and git_ok
    total = round(time.perf_counter() - t_all, 1)
    print(f"G-{args.gate.upper()}: {'全綠' if ok else '有失敗'}({len(results)} 個套件,{total}s)")
    if args.json:
        Path(args.json).write_text(json.dumps({"gate": args.gate, "ok": ok, "secs": total, "git_unchanged": git_ok, "results": results}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
