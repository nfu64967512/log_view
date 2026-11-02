"""共用讀取器的時間 / 記憶體預算閘門(計畫 Stage 2 驗收 6;每個量測都在**全新的行程**裡跑,量該行程的峰值工作集)。

預算(全是上限):
  hero_open        Hero(20 MB)``DataFlashLog(path)`` 開檔:<= 1 s、峰值 <= 150 MB(整個行程,含 Python / numpy 本身)
  copter124_<cmd>  log 124(382 MB)跑**一個**完整子命令(inventory / segments / rate / balance / yaw):峰值 <= 1.5 GB(舊讀取器 1.52~1.57 GB)
  copter121_open   log 121(1.06 GB)開檔:<= 15 s、峰值 <= 3.5 GB(舊讀取器 3.92 GB)
Stage 5 起另有『全流程』預算(``pid_advisor.api.analyze_all(路徑)``:開檔一次、segment() 一次,依序 inventory / segments / rate / balance / yaw,預設選項、不指定區間):
  hero_flow        Hero 全流程:<= 1.5 s、峰值 <= 300 MB(含 Python / numpy / scipy 本身;計畫 Stage 5 只規定時間)
  copter124_flow   log 124 全流程:<= 14 s(舊:各 CLI 分開跑 16.3 s)、峰值 <= 1.5 GB(和單一子命令同一個上限:峰值在開檔)
  copter121_flow   log 121 全流程:<= 45 s、峰值 <= 4.0 GB(舊:各 CLI 分開跑共 99 s;單是開檔就 3.15 GB——這個記憶體閘門證明 analyze_all 的表格快取沒有把峰值推過去)
Stage 7 起另有『rate + balance』預算(``pid_advisor.api.run_rate`` / ``run_balance`` 在**已開好的 log** 與**已算好的 segment()** 上,預設選項;開檔與 segment 不算在內,另印出):
  hero_rate_balance      Hero:rate + balance 兩者相加 <= 1.5 s、峰值 <= 300 MB(計畫 Stage 7:「Hero rate+balance <= 1.5 s」)
  copter124_rate_balance log 124:rate 與 balance **各自** <= 6 s(``wall_s`` 取兩者較大者)、峰值 <= 1.5 GB(計畫 Stage 7:「124 各 <= 6 s」)
log 不在這台機器上 → 該項略過(不算失敗);大小不符釘選值 → 失敗。

  python tests/tools/reader_budget.py gate [--only hero,124,121]   跑全部預算,逐項印數字,有超標就回傳 1
  python tests/tools/reader_budget.py probe open hero             (內部用)在目前行程量一件事,印一行 JSON
  python tests/tools/reader_budget.py probe cmd 124 rate
  python tests/tools/reader_budget.py probe flow 121
  python tests/tools/reader_budget.py probe ratebal 124
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import real_logs  # noqa: E402

MB = 1_000_000
BUDGETS = [
    # (名稱, log, probe 參數, 秒上限, 峰值 MB 上限)
    ("hero_open", "hero", ["open", "hero"], 1.0, 150),
    *[(f"copter124_{c}", "124", ["cmd", "124", c], None, 1500) for c in ("inventory", "segments", "rate", "balance", "yaw")],
    ("copter121_open", "121", ["open", "121"], 15.0, 3500),
    ("hero_flow", "hero", ["flow", "hero"], 1.5, 300),
    ("copter124_flow", "124", ["flow", "124"], 14.0, 1500),
    ("copter121_flow", "121", ["flow", "121"], 45.0, 4000),
    ("hero_rate_balance", "hero", ["ratebal", "hero"], 1.5, 300),
    ("copter124_rate_balance", "124", ["ratebal", "124"], 6.0, 1500),
]


def _peak_mb() -> float:
    try:
        import psutil
        mi = psutil.Process().memory_info()
        return round(getattr(mi, "peak_wset", mi.rss) / MB, 1)
    except ImportError:                      # 沒有 psutil:Windows 用 GetProcessMemoryInfo 的 PeakWorkingSetSize
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
        return round(pmc.PeakWorkingSetSize / MB, 1)


def probe(kind: str, key: str, cmd: str | None) -> dict:
    """在目前行程量一件事;印出一行 JSON(wall_s、peak_mb)。"""
    from pid_advisor.dflog import DataFlashLog
    path = str(real_logs.get(key).path)
    out: dict = {"kind": kind, "log": key, "cmd": cmd}
    if kind == "open":
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            log = DataFlashLog(path)
        out["wall_s"] = round(time.perf_counter() - t0, 2)
        out["size_mb"] = round(log.size / MB, 1)
        log.close()
    elif kind == "ratebal":
        from pid_advisor import api, segments
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            t0 = time.perf_counter()
            log = DataFlashLog(path)
            out["open_s"] = round(time.perf_counter() - t0, 2)
            t0 = time.perf_counter()
            seg = segments.segment(log)
            out["segment_s"] = round(time.perf_counter() - t0, 2)
            t0 = time.perf_counter()
            pr = api.run_rate(log, seg=seg)
            out["rate_s"] = round(time.perf_counter() - t0, 2)
            t0 = time.perf_counter()
            pb = api.run_balance(log, seg=seg)
            out["balance_s"] = round(time.perf_counter() - t0, 2)
            log.close()
        out["wall_s"] = round(out["rate_s"] + out["balance_s"], 2) if key == "hero" else max(out["rate_s"], out["balance_s"])     # Hero:相加;其餘:各自
        out["rc"] = 0 if pr.data.get("windows") and pb.data.get("windows") else 1
    elif kind == "flow":
        from pid_advisor import api
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            run = api.analyze_all(path)
        out["wall_s"] = round(time.perf_counter() - t0, 2)
        out["rc"] = 0 if run.ok and set(run.products) == set(api.LOG_STAGES) else 1
        out["timings"] = run.timings
        out["errors"] = run.errors
    else:
        from pid_advisor.__main__ import main
        argv = {"inventory": ["inventory", real_logs.get(key).rel], "segments": ["segments", real_logs.get(key).rel],
                "rate": ["rate", real_logs.get(key).rel], "balance": ["balance", real_logs.get(key).rel],
                "yaw": ["yaw", real_logs.get(key).rel]}[cmd or ""]
        # 區間:沿用 corpus.json 的 case(log 124 的 340~600 s),讓 rate / balance / yaw 有東西可算(沒有 Q 模式視窗的多旋翼 log 預設會回「沒有視窗」)
        corpus = json.loads((ROOT / "tests" / "tools" / "corpus.json").read_text(encoding="utf-8"))["cases"].get(f"copter{key}")
        if corpus and cmd in ("rate", "balance", "yaw"):
            argv += ["--t0", str(corpus["window"][0]), "--t1", str(corpus["window"][1])]
        os.chdir(ROOT)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            t0 = time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = main([*argv, "--out", tmp])
            out["wall_s"] = round(time.perf_counter() - t0, 2)
            out["rc"] = rc
    out["peak_mb"] = _peak_mb()
    return out


def run_gate(only: list[str] | None = None) -> int:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    bad = 0
    for name, key, args, max_s, max_mb in BUDGETS:
        if only and key not in only:
            continue
        pr = real_logs.problems(key)
        if pr == ["缺檔"]:
            print(f"[skip ] {name}: {real_logs.skip_reason(key)}")
            continue
        if pr:
            print(f"[FAIL ] {name}: log 與釘選不符:{pr}")
            bad += 1
            continue
        p = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "probe", *args], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("{")), None)
        if p.returncode != 0 or line is None:
            print(f"[FAIL ] {name}: probe 失敗 rc={p.returncode}\n{p.stderr[-600:]}")
            bad += 1
            continue
        r = json.loads(line)
        ok = r["peak_mb"] <= max_mb and (max_s is None or r["wall_s"] <= max_s) and r.get("rc", 0) == 0
        bad += not ok
        lim = f"<= {max_mb} MB" + (f", <= {max_s} s" if max_s else "")
        print(f"[{'ok   ' if ok else 'FAIL '}] {name:22s} wall {r['wall_s']:6.2f} s  peak {r['peak_mb']:8.1f} MB   (預算 {lim})")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="reader_budget", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate")
    g.add_argument("--only", default=None, help="逗號分隔的 log 鍵(hero,124,121)")
    pr = sub.add_parser("probe")
    pr.add_argument("kind", choices=["open", "cmd", "flow", "ratebal"])
    pr.add_argument("key")
    pr.add_argument("sub", nargs="?")
    args = ap.parse_args(argv)
    if args.cmd == "gate":
        return run_gate(args.only.split(",") if args.only else None)
    print(json.dumps(probe(args.kind, args.key, args.sub)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
