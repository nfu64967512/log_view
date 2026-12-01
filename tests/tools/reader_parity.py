"""共用讀取器(LogIndex 上的 DataFlashLog 轉接器)對舊 PID 讀取器的對拍工具——計畫 Stage 2b;pytest 與命令列共用。

兩層證據(缺一不可):
  * 管線層:PID 顧問的七個子命令(inventory / segments / rate / rate --max-lag 3.0 / balance / yaw / compare 自比)對合成 log 與竄改 log
    跑出的 JSON + Markdown,和**舊讀取器**事先錄下的母帶(tests/golden/synthetic/)逐位元比對;唯一允許的差異是 EXPECTED_DIFFS.json
    宣告的(E-TRUNC-N:檔尾被截斷時 census 的 n)。母帶是整合之前用凍結的舊讀取器(tests/legacy/pid_dflog_v0.py)錄的,之後不重錄。
  * 讀取層:同一份檔案同時用舊讀取器與新轉接器開,逐訊息、逐欄位比對位元(dtype、形狀、位元組)、schema(單位 / 倍率)、census、time_span、
    params、text_messages、sha256;格式字元 c/C/e/E/L 的欄位是唯一已宣告的差異(舊 int*0.01 → pymavlink 一致的 int/100.0,
    見 tests/golden/expected_reader_diffs.json),且新值必須**恰等於**用原始整數重算的除法結果、與舊值最多差 1 ulp。

合成 log 由 tests/pid_dfsynth.py 產生(實測是確定性的:同樣參數 → 同樣位元組;母帶清單記下每份 .BIN 的 sha256,產生器若變了會先在這裡被抓到),
竄改 log 由 tests/pid_logmutate.py 從 syn_flight 衍生。檔案都在暫存目錄,不寫進專案。

命令列(從專案根,PYTHONDONTWRITEBYTECODE=1):
  python tests/tools/reader_parity.py record-synthetic            用凍結的舊讀取器錄合成母帶(已存在就拒絕;--force 才覆蓋,階段 2 之後不該用)
  python tests/tools/reader_parity.py check-synthetic [--case N]  新轉接器對母帶(差異必須恰等於宣告)
  python tests/tools/reader_parity.py fieldwise LOG...            舊讀取器 vs 新轉接器逐欄位比對(也可給真實 log)
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_golden as golden  # noqa: E402
from tests import pid_logmutate as logmutate  # noqa: E402

SYN_DIR = ROOT / "tests" / "golden" / "synthetic"
SYN_MANIFEST = SYN_DIR / "MANIFEST.json"

#: 母帶用的七個子命令(名稱同時是輸出子目錄名 = 母帶的子目錄名)
STEP_NAMES = ("inventory", "segments", "rate", "rate_lag3", "balance", "yaw", "compare_self")
#: pymavlink 對損毀檔會逐位元組印的雜訊(舊讀取器的 init_clock 與 LogIndex 的索引各掃一遍,份數不同);不比對,只記一個計數
_NOISE = ("bad header", "Failed to parse", "Skipped ", "unpack requires", "DFFormat: Unsupported")


# ----------------------------------------------------------------------------- 合成 log
def _yaw_alt(t: float) -> float:
    return 1.0 + 0.05 * max(0.0, t - 20.0)


BASES: dict[str, Callable[[Path], Path]] = {
    "flight": lambda p: dfsynth.make_flight(p),
    "vibe2": lambda p: dfsynth.make_flight(p, vibe_instances=2, alt_m=1.5, alt_to_m=6.0, idle_s=2.0),
    "yaw": lambda p: dfsynth.make_yaw_flight(p, t_end=90.0, pulses=((30.0, 1.0, 30.0), (50.0, 1.0, -30.0)), alt_profile=_yaw_alt),
}
VARIANTS = ("trunc_tail", "trunc_mid", "garbage_tail", "dup_last", "fmt_len_bad", "fmt_char_x", "t_nonmono", "no_fmtu", "tzero")


def case_names() -> list[str]:
    return [f"syn_{b}" for b in BASES] + [f"syn_{v}" for v in VARIANTS]


def build_case(case: str, dest: Path) -> Path:
    """在 dest 底下產生 case 的 .BIN(檔名 <case>.BIN)並回傳路徑。"""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / f"{case}.BIN"
    name = case.removeprefix("syn_")
    if name in BASES:
        BASES[name](out)
    elif name in VARIANTS:
        base = dest / "_base_flight.BIN"
        if not base.exists():
            BASES["flight"](base)
        out.write_bytes(logmutate.variants(base.read_bytes())[name])
    else:
        raise KeyError(f"未知的合成 case:{case}")
    return out


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ----------------------------------------------------------------------------- 跑七個子命令
def legacy_factory() -> Callable[[Any], Any]:
    from tests.legacy.pid_dflog_v0 import DataFlashLog
    return DataFlashLog


def new_factory() -> Callable[[Any], Any]:
    from pid_advisor.dflog import DataFlashLog
    return DataFlashLog


def run_steps(bin_name: str, workdir: Path, out_root: Path, factory: Callable[[Any], Any]) -> dict[str, dict[str, Any]]:
    """在 workdir 內以**相對**路徑 bin_name 跑七個子命令(輸出寫到絕對路徑 out_root/<步驟>/);factory 取代兩處建構讀取器的地方。

    回傳 {步驟: {rc, error, stderr(去掉 [已寫入] 行與 pymavlink 雜訊), stdout_sha256(去掉雜訊後的 stdout)}}。
    步驟的例外記在 error(不往外丟),讓壞檔也能比較「怎麼壞的」。
    """
    import pid_advisor.__main__ as pm
    import pid_advisor.api as papi
    import pid_advisor.inventory as pinv

    out_root = Path(out_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    saved = (papi.DataFlashLog, pinv.DataFlashLog)
    papi.DataFlashLog = factory        # type: ignore[assignment]   Stage 5 起命令列經 ``pid_advisor.api.open_log`` 開檔(``api.DataFlashLog``)
    pinv.DataFlashLog = factory        # type: ignore[assignment]   inventory 自己開檔(``inventory_bin``)
    cwd = os.getcwd()
    os.chdir(workdir)
    res: dict[str, dict[str, Any]] = {}
    try:
        steps: list[tuple[str, list[str] | None]] = [
            ("inventory", ["inventory", bin_name]),
            ("segments", ["segments", bin_name]),
            ("rate", ["rate", bin_name]),
            ("rate_lag3", ["rate", bin_name, "--max-lag", "3.0"]),
            ("balance", ["balance", bin_name]),
            ("yaw", ["yaw", bin_name]),
            ("compare_self", None),
        ]
        for name, argv in steps:
            if argv is None:
                src = out_root / "rate_lag3" / "rate.json"
                if not src.exists():
                    res[name] = {"rc": None, "error": "來源 rate_lag3/rate.json 不存在", "stderr": [], "stdout_sha256": ""}
                    continue
                argv = ["compare", str(src), str(src)]
            so, se = io.StringIO(), io.StringIO()
            rc, err = None, None
            try:
                with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                    rc = pm.main([*argv, "--out", str(out_root / name)])
            except SystemExit as e:
                err = f"SystemExit: {e}"
            except Exception as e:  # noqa: BLE001 — 壞檔的失敗方式也是要比對的東西
                err = f"{type(e).__name__}: {str(e)[:300]}"
            out_lines = [ln for ln in so.getvalue().splitlines() if not ln.startswith(_NOISE)]
            err_lines = [ln for ln in se.getvalue().splitlines() if not ln.startswith("[已寫入]") and not ln.startswith(_NOISE)]
            res[name] = {"rc": rc, "error": err, "stderr": err_lines,
                         "stdout_sha256": hashlib.sha256(chr(10).join(out_lines).encode("utf-8")).hexdigest()}
    finally:
        os.chdir(cwd)
        papi.DataFlashLog, pinv.DataFlashLog = saved  # type: ignore[assignment]
    return res


# ----------------------------------------------------------------------------- 母帶
def _read_manifest() -> dict[str, Any]:
    return json.loads(SYN_MANIFEST.read_text(encoding="utf-8")) if SYN_MANIFEST.exists() else {"schema": 1, "cases": {}}


def record_synthetic(cases: list[str] | None = None, *, force: bool = False) -> list[str]:
    """用凍結的舊讀取器錄合成母帶。既有的 case 一律拒絕(除非 force)。回傳錄了哪些 case。"""
    man = _read_manifest()
    done = []
    for case in cases or case_names():
        cdir = SYN_DIR / case
        if cdir.exists() and any(cdir.iterdir()) and not force:
            raise SystemExit(f"母帶已存在,拒絕覆蓋:{cdir}(黃金不為了讓測試通過而重錄)")
        with tempfile.TemporaryDirectory(prefix="reader_parity_rec_", ignore_cleanup_errors=True) as tmp:   # 舊讀取器開檔失敗會留著 mmap(Windows 刪不掉)
            work = Path(tmp)
            bin_path = build_case(case, work)
            if cdir.exists():
                import shutil
                shutil.rmtree(cdir)
            res = run_steps(bin_path.name, work, cdir, legacy_factory())
            files = {rel: {"sha256": golden.sha256_file(cdir / rel), "size": (cdir / rel).stat().st_size} for rel in golden.list_files(cdir)}
            man["cases"][case] = {"bin": {"size": bin_path.stat().st_size, "sha256": sha256_file(bin_path)}, "steps": res, "files": files,
                                  "producer": "凍結的舊讀取器 tests/legacy/pid_dflog_v0.py(Stage 2b 換轉接器之前)", "env": golden.env_info()}
        done.append(case)
    SYN_DIR.mkdir(parents=True, exist_ok=True)
    SYN_MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return done


def master_problems(cases: list[str] | None = None) -> list[str]:
    """母帶檔本身的完整性(sha256 / 大小 / 沒有清單外的檔案)。"""
    man = _read_manifest()["cases"]
    out = []
    for case in cases or case_names():
        if case not in man:
            out.append(f"{case}: 清單裡沒有")
            continue
        cdir = SYN_DIR / case
        expected = man[case]["files"]
        actual = golden.list_files(cdir) if cdir.exists() else []
        for rel in sorted(set(actual) | set(expected)):
            p = cdir / rel
            if rel not in expected:
                out.append(f"{case}: 清單外的檔案 {rel}")
            elif not p.exists():
                out.append(f"{case}: 缺檔 {rel}")
            else:
                b = p.read_bytes()
                if len(b) != expected[rel]["size"] or golden.sha256_bytes(b) != expected[rel]["sha256"]:
                    out.append(f"{case}: {rel} 被改動")
    return out


def check_synthetic(case: str, factory: Callable[[Any], Any] | None = None, *, mode: str = "manifest") -> dict[str, Any]:
    """重跑 case 並和母帶比對。mode 同 pid_golden(manifest = 差異必須恰等於 EXPECTED_DIFFS.json 啟用的條目)。"""
    man = _read_manifest()["cases"][case]
    factory = factory or new_factory()
    with tempfile.TemporaryDirectory(prefix="reader_parity_chk_", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        bin_path = build_case(case, work)
        bin_ok = (bin_path.stat().st_size, sha256_file(bin_path)) == (man["bin"]["size"], man["bin"]["sha256"])
        out = work / "out"
        steps = run_steps(bin_path.name, work, out, factory)
        cmp = golden.compare_trees(case, SYN_DIR / case, out)
    ev = golden.evaluate(case, cmp["diffs"], mode)
    # 有宣告差異的步驟:stdout(= 印出來的那份 Markdown)本來就跟著變,已由檔案層的比對負責,這裡只比 rc / 錯誤 / stderr
    changed = {d["file"].split("/")[0] for d in cmp["diffs"]} if ev["ok"] else set()
    step_diffs = {}
    for k in STEP_NAMES:
        got, want = dict(steps[k]), dict(man["steps"][k])
        if k in changed:
            got.pop("stdout_sha256", None)
            want.pop("stdout_sha256", None)
        if got != want:
            step_diffs[k] = {"got": got, "want": want}
    return {"case": case, "ok": bin_ok and ev["ok"] and not step_diffs, "bin_ok": bin_ok, "bad": ev["bad"], "missing_declared": ev["missing_declared"],
            "step_diffs": step_diffs, "n_files": cmp["n_files"], "n_diffs": len(cmp["diffs"]) - ev["noise"], "ulp_noise": ev["noise"], "mode": mode}


# ----------------------------------------------------------------------------- 讀取層:逐欄位比對
def _bits_equal(a: np.ndarray, b: np.ndarray) -> bool:
    if a.dtype.kind == "O" or b.dtype.kind == "O":
        return a.shape == b.shape and a.tolist() == b.tolist()
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def _ulp_gap(a: np.ndarray, b: np.ndarray) -> float:
    """兩個 float64 陣列逐元素相差幾個 ulp 的最大值(有限值)。"""
    with np.errstate(invalid="ignore"):
        sp = np.spacing(np.maximum(np.abs(a), np.abs(b)))
        d = np.abs(a - b)
        ok = np.isfinite(d) & (sp > 0)
        return float((d[ok] / sp[ok]).max()) if ok.any() else 0.0


_SCALE = {"c": 100.0, "C": 100.0, "e": 100.0, "E": 100.0, "L": 1.0e7}   # 格式字元 → 除數(pymavlink:v / (1/mult))


def scale_divisor(fmt: str) -> float | None:
    return _SCALE.get(fmt)


def compare_readers(old: Any, new: Any) -> dict[str, Any]:
    """舊讀取器(old)與新轉接器(new)逐項比對。回傳 {'problems': [...], 'stats': {...}};problems 空 = 只有已宣告的差異。

    已宣告的差異:
      * 格式字元 c/C/e/E/L 欄位:新值 == 原始整數 / 100.0(或 1e7),與舊值最多差 1 ulp(舊讀取器是整數 * 0.01);
      * census 的 n:檔尾被截斷時新值是可讀筆數、舊值多算被截斷的那筆;新增 raw_count(= 舊 n)與 truncated_tail。
    其餘一律是問題。
    """
    pb: list[str] = []
    stats = {"messages": 0, "fields": 0, "scaled_fields": 0, "scaled_differing": 0, "truncated": []}
    if old.size != new.size or old.sha256 != new.sha256:
        pb.append(f"size/sha256 不同:{old.size}/{old.sha256[:12]} vs {new.size}/{new.sha256[:12]}")
    mo, mn = old.messages, new.messages
    if list(mo) != list(mn):
        pb.append(f"messages 的名稱或順序不同:{sorted(set(mo) ^ set(mn))[:8]}")
    trunc: dict[str, tuple[int, int]] = {}
    for name in mo:
        a, b = mo[name], mn.get(name)
        if b is None:
            continue
        if (a.name, a.type_id, a.fmt, a.length, a.fields) != (b.name, b.type_id, b.fmt, b.length, b.fields):
            pb.append(f"{name}: 欄位定義(單位 / 倍率 / 格式)不同")
        if a.count != b.count:
            if b.count == a.count - 1:
                trunc[name] = (a.count, b.count)
            else:
                pb.append(f"{name}: count {a.count} → {b.count}(只允許檔尾截斷造成的 -1)")
        if old.has(name) != new.has(name) and not (name in trunc and a.count == 1):
            pb.append(f"{name}: has() 不同")
    bad_msgs = set()
    for name, a in mo.items():
        if a.count == 0:
            continue
        stats["messages"] += 1
        b = mn[name]
        try:
            ro = old.read(name)
            ex_o = None
        except ValueError as e:
            ro, ex_o = None, str(e)
        try:
            rn = new.read(name)
            ex_n = None
        except ValueError as e:
            rn, ex_n = None, str(e)
        if ex_o is not None or ex_n is not None:
            bad_msgs.add(name)
            if ex_o != ex_n:
                pb.append(f"{name}: read() 失敗的方式不同:{ex_o!r} vs {ex_n!r}")
            continue
        if list(ro) != list(rn):
            pb.append(f"{name}: read() 的鍵或順序不同:{list(ro)[:5]} vs {list(rn)[:5]}")
            continue
        for fld, va in ro.items():
            vb = rn[fld]
            stats["fields"] += 1
            if vb.flags.writeable and vb.dtype.kind != "O":
                pb.append(f"{name}.{fld}: 新轉接器回傳的陣列應是唯讀的")
            fc = next((f.fmt for f in a.fields if f.name == fld), "")
            div = scale_divisor(fc)
            if div is None or fld in ("t", "TimeUS"):
                if not _bits_equal(va, vb):
                    pb.append(f"{name}.{fld}: 位元不同(dtype {va.dtype}/{vb.dtype})")
                continue
            stats["scaled_fields"] += 1
            raw = np.rint(va * div)
            want = raw / div
            if vb.dtype != np.float64 or not np.array_equal(vb, want, equal_nan=True):
                pb.append(f"{name}.{fld}: 縮放欄位不等於 原始整數/{div:g} 的結果")
            if not _bits_equal(va, vb):
                stats["scaled_differing"] += 1
                gap = _ulp_gap(va, vb)
                if gap > 1.0:
                    pb.append(f"{name}.{fld}: 與舊值差 {gap:g} ulp(> 1)")
    # census
    try:
        co = old.census()
        eo = None
    except ValueError as e:
        co, eo = None, str(e)
    try:
        cn = new.census()
        en = None
    except ValueError as e:
        cn, en = None, str(e)
    if eo is not None or en is not None:
        if eo != en:
            pb.append(f"census() 失敗的方式不同:{eo!r} vs {en!r}")
    else:
        if list(co) != list(cn):
            pb.append("census 的訊息名稱或順序不同")
        for name, a in co.items():
            b = cn.get(name)
            if b is None:
                continue
            if name in trunc:
                if (b["n"], b.get("raw_count"), b.get("truncated_tail")) != (a["n"] - 1, a["n"], True):
                    pb.append(f"{name}: 截斷的 census 應是 n={a['n'] - 1}, raw_count={a['n']}, truncated_tail=True,實際 {b['n']}/{b.get('raw_count')}/{b.get('truncated_tail')}")
                stats["truncated"].append(name)
                b = {k: v for k, v in b.items() if k not in ("raw_count", "truncated_tail")}
                a = {k: v for k, v in a.items() if k != "n"}
                b = {k: v for k, v in b.items() if k != "n"}
            elif "raw_count" in b or "truncated_tail" in b:
                pb.append(f"{name}: 沒被截斷卻有 raw_count / truncated_tail")
            if a != b and json.dumps(a, sort_keys=True, default=repr) != json.dumps(b, sort_keys=True, default=repr):
                pb.append(f"{name}: census 內容不同")
    # time_span / params / text_messages
    for what in ("time_span", "params", "text_messages"):
        try:
            xo, eo = getattr(old, what)(), None
        except ValueError as e:
            xo, eo = None, str(e)
        try:
            xn, en = getattr(new, what)(), None
        except ValueError as e:
            xn, en = None, str(e)
        if eo != en or repr(xo) != repr(xn):
            pb.append(f"{what}() 不同")
    return {"problems": pb, "stats": stats}


# ----------------------------------------------------------------------------- 宣告差異(E-TRUNC-N)
def truncated_messages(bin_path: Path) -> list[tuple[str, int, int]]:
    """[(訊息, 可讀筆數, 索引到的筆數)]:檔尾被截斷的訊息。由共用讀取器的 schema() 得出(與 PID 轉接器無關的獨立來源)。"""
    from core.dflog import LogIndex
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        ix = LogIndex.open_dataflash(str(bin_path))
    return [(s.name, s.count, s.raw_count) for s in ix.schema().values() if s.ok and s.raw_count != s.count]


def truncation_entries(case: str, rows: list[tuple[str, int, int]], master: Path) -> list[dict[str, Any]]:
    """E-TRUNC-N 在 EXPECTED_DIFFS.json 的條目:舊母帶的 n 變成可讀筆數,新增 raw_count 與 truncated_tail,inventory.md 對應的表格列。"""
    inv = json.loads((master / "inventory" / "inventory.json").read_text(encoding="utf-8"))
    md_lines = (master / "inventory" / "inventory.md").read_bytes().decode("utf-8").split(chr(10))
    out: list[dict[str, Any]] = []
    for name, count, raw in rows:
        where = f"$.files[0].messages.{name}"
        assert inv["files"][0]["messages"][name]["n"] == raw, (case, name)          # 舊讀取器多算了被截斷的那一筆
        out.append({"case": case, "file": "inventory/inventory.json", "kind": "json", "op": "change", "where": f"{where}.n", "old": raw, "new": count})
        head = f"| {name} | {raw} |"
        idx = [i for i, ln in enumerate(md_lines) if ln.startswith(head)]
        assert len(idx) == 1, (case, name, idx)
        old = md_lines[idx[0]]
        out.append({"case": case, "file": "inventory/inventory.md", "kind": "md", "op": "change", "where": idx[0] + 1, "old": old,
                    "new": old.replace(head, f"| {name} | {count} |", 1)})
        out.append({"case": case, "file": "inventory/inventory.json", "kind": "json", "op": "add", "where": f"{where}.raw_count", "old": None, "new": raw})
        out.append({"case": case, "file": "inventory/inventory.json", "kind": "json", "op": "add", "where": f"{where}.truncated_tail", "old": None, "new": True})
    return out


# ----------------------------------------------------------------------------- 命令列
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="reader_parity", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("record-synthetic")
    pr.add_argument("--case", action="append")
    pr.add_argument("--force", action="store_true")
    pc = sub.add_parser("check-synthetic")
    pc.add_argument("--case", action="append")
    pc.add_argument("--mode", default="manifest", choices=golden.MODES)
    pf = sub.add_parser("fieldwise")
    pf.add_argument("logs", nargs="+")
    args = ap.parse_args(argv)

    if args.cmd == "record-synthetic":
        t0 = time.perf_counter()
        done = record_synthetic(args.case, force=args.force)
        print(f"[recorded] {len(done)} case,{time.perf_counter() - t0:.1f} s:{', '.join(done)}")
        return 0
    if args.cmd == "check-synthetic":
        bad = 0
        for case in args.case or case_names():
            t0 = time.perf_counter()
            r = check_synthetic(case, mode=args.mode)
            print(f"[{'ok' if r['ok'] else 'FAIL':4s}] {case:18s} {r['n_files']} 檔,{r['n_diffs']} 個差異,{len(r['bad'])} 個未宣告,{len(r['missing_declared'])} 個宣告了卻沒出現,"
                  f"{len(r['step_diffs'])} 個步驟的 rc/錯誤/stderr/stdout 不同,{time.perf_counter() - t0:.1f} s")
            for d in r["bad"][:6]:
                print(f"         {d['file']} {d['kind']}/{d['op']} @ {d['where']}: {str(d.get('old'))[:60]} -> {str(d.get('new'))[:60]}")
            for k, v in list(r["step_diffs"].items())[:4]:
                print(f"         step {k}: {v}")
            bad += not r["ok"]
        for x in master_problems(args.case):
            print("PROBLEM", x)
            bad += 1
        return 1 if bad else 0
    # fieldwise
    bad = 0
    old_cls, new_cls = legacy_factory(), new_factory()
    for p in args.logs:
        with contextlib.redirect_stdout(io.StringIO()):
            old, new = old_cls(p), new_cls(p)
        with old, new:
            r = compare_readers(old, new)
        st = r["stats"]
        print(f"[{'ok' if not r['problems'] else 'FAIL':4s}] {os.path.basename(p)}: {st['messages']} 訊息 / {st['fields']} 欄;縮放欄 {st['scaled_fields']}(與舊值不同 {st['scaled_differing']});截斷 {st['truncated']}")
        for x in r["problems"][:20]:
            print("        ", x)
        bad += bool(r["problems"])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
