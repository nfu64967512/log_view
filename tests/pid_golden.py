"""PID 顧問「黃金母帶」比對工具:Stage 0 凍結基準,之後每個階段的『行為不變』閘門。

母帶 = 用**整合之前**的程式碼(舊讀取器 ``pid_advisor.dflog.DataFlashLog``)對真實 log 跑出來的 JSON + Markdown。之後任何階段重跑同樣的指令,
輸出必須和母帶**位元相同**(或落在被明確宣告的差異內)。母帶只證明重構安全,不證明分析正確(計畫 R13)。

三種比對模式(``--mode`` 或環境變數 ``PID_GOLDEN_MODE``;預設 ``manifest``)
  exact     Markdown 位元相同;JSON 逐葉相等(浮點必須完全相等,NaN 視為相等;鍵的順序、型別也算數)
  ulp4      Markdown 位元相同;JSON 只允許浮點葉節點差 <= 4 ulp,其餘都要相等
  manifest  任何差異都允許,但**差異集合必須恰等於** ``tests/golden/EXPECTED_DIFFS.json`` 裡被啟用(``active_ids``)的條目——多一條或少一條都失敗;
            例外:沒宣告的 JSON 浮點葉節點差 <= 4 ulp 視為數值雜訊(2026-11-30 起:同一份程式碼在這台機器上 ``estimate_lag`` 的 np.dot 結果差 1~4 ulp,
            原因未查明;使用者同意容許,不重錄母帶)。母帶要在 ``OPENBLAS_CORETYPE=Haswell`` 下才重現(閘門 ``run_gate.child_env`` 會設;
            直接跑 pytest 要自己設,否則 OpenBLAS 自動選的 AVX-512 核心讓 yaw 等結果差上千 ulp)
            (Stage 2 起啟用 E-TRUNC-N / E-SCALE-124,Stage 4 起再啟用 E-ARM-FIRST,所以預設是 manifest;沒有宣告過差異的 case 就等於 exact。
            要證明『完全沒有差異』時明確用 ``--mode exact``)。Stage 4 起還有 ``superseded``(``active_superseded``):整個檔案被『機型感知』刻意改寫的 Copter
            產品(舊程式把 Copter 當 Plane 分析,母帶的 inventory / segments / rate / balance / yaw 全是錯的模式名與地面視窗),宣告該檔新輸出的 sha256——
            檔案內容必須**恰等於**釘住的那一份(再多動一個位元就失敗),而且必須真的和母帶不同(宣告了卻沒改也失敗)。
永遠忽略 JSON 的 ``renames_table`` 鍵(params.json 裡舊資料夾的絕對路徑,隨資料夾位置而變)。
``tests/golden/additive_keys.json`` 的 ``EXPECTED_ADDED_KEYS`` 列出**允許新增**的 JSON 路徑(其餘鍵逐位元不變);Stage 4 起是 segments 的 ``$.vehicle`` 與 inventory 每個 .bin 項目的 ``vehicle``。
陣列長度不同時先把元素對齊再比(``_list_diffs``):中間插入一列只算一條『新增』,不會讓其後每一列都「改了」。
母帶不會為了讓測試通過而重錄:``record`` 遇到既有母帶一律拒絕,除非明確加 ``--force``(之後的階段不該用)。

指令(從專案根;``PYTHONDONTWRITEBYTECODE=1``;所有輸出寫在暫存目錄,不寫進專案)
  python tests/pid_golden.py check                  # 預設集合:hero 20 檔 + 引擎 A 文字母帶 + copter120(缺 log 的 case 乾淨略過)
  python tests/pid_golden.py check --all            # 再加 117~124(慢,約 4 分鐘;121 約 10 分鐘,要 --case copter121)
  python tests/pid_golden.py check --case copter124 --mode manifest
  python tests/pid_golden.py check --case hero --reader gui   # 共用索引:index = LogIndex.open_dataflash、gui = core.logio.load_bin(...).index(Stage 4 起 Hero 有宣告差異,要用預設的 manifest,exact 會失敗)
  python tests/pid_golden.py masters                # 只驗母帶檔本身的 sha256 清單(不需要真實 log)
  python tests/pid_golden.py record --case copter117  # 用目前的程式碼建立一份新的 Copter 母帶(Stage 0 專用)

黃金指令用**相對輸入路徑**(母帶 JSON 內嵌 ``var\\pid_advisor\\flights\\…``)與**絕對** ``--out``;本模組在跑之前 chdir 到專案根、跑完還原。
全程在行程內呼叫 ``pid_advisor.__main__.main``(不起子行程——測試在硬體攔截之下也要能跑)。
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import io
import json
import math
import os
import platform
import re
import struct
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True   # 專案追蹤了 42 個 __pycache__ 檔:跑黃金時不要弄髒工作樹
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

GOLDEN = ROOT / "tests" / "golden"
CORPUS_PATH = ROOT / "tests" / "tools" / "corpus.json"
EXPECTED_DIFFS_PATH = GOLDEN / "EXPECTED_DIFFS.json"
ADDITIVE_KEYS_PATH = GOLDEN / "additive_keys.json"
COPTER_MANIFEST_PATH = GOLDEN / "copter_pre" / "MANIFEST.json"
HERO_MANIFEST_PATH = GOLDEN / "hero" / "v1" / "MANIFEST.json"
ENGINE_A_DIR = GOLDEN / "engine_a"
SYNTHETIC_DIR = GOLDEN / "synthetic"      # 合成 / 竄改 log 的母帶(進版控;由 tests/tools/reader_parity.py 管理)

IGNORE_KEYS = frozenset({"renames_table"})
MODES = ("exact", "ulp4", "manifest")
ULP_LIMIT = 4


# ----------------------------------------------------------------------------- 小工具
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def load_json(p: Path) -> Any:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_corpus() -> dict[str, Any]:
    return load_json(CORPUS_PATH)


def default_mode() -> str:
    m = os.environ.get("PID_GOLDEN_MODE", "manifest")
    if m not in MODES:
        raise SystemExit(f"PID_GOLDEN_MODE 必須是 {MODES} 之一,不是 {m!r}")
    return m


def env_info() -> dict[str, str]:
    import numpy
    return {"python": platform.python_version(), "numpy": numpy.__version__, "platform": platform.platform()}


# ----------------------------------------------------------------------------- 要跑哪些指令
def build_steps(case: dict[str, Any]) -> list[dict[str, Any]]:
    """case -> [{'name', 'argv'}|{'name', 'compare_of'}]。name 同時是輸出子目錄名(= 母帶的子目錄名)。"""
    kind = case["kind"]
    if kind == "hero_v1":
        b, prm = case["bin"], case["param"]
        a, c = (str(x) for x in case["yaw_window"])
        return [
            {"name": "inventory", "argv": ["inventory", case["raw_dir"]]},
            {"name": "params_874611a", "argv": ["params", prm, "--firmware", case["firmware"]]},
            {"name": "params_vs_vendor", "argv": ["params", prm, "--against", case["against"]]},
            {"name": "segments", "argv": ["segments", b]},
            {"name": "rate", "argv": ["rate", b]},
            {"name": "rate_lag3", "argv": ["rate", b, "--max-lag", "3.0"]},
            {"name": "balance", "argv": ["balance", b]},
            {"name": "yaw", "argv": ["yaw", b]},
            {"name": "yaw_ge3m", "argv": ["yaw", b, "--t0", a, "--t1", c]},
            {"name": "compare_self", "compare_of": "rate_lag3"},
        ]
    if kind == "copter":
        from tests import real_logs
        b = real_logs.get(case["real_log"]).rel
        a, c = (_num(x) for x in case["window"])
        return [
            {"name": "inventory", "argv": ["inventory", b]},
            {"name": "segments", "argv": ["segments", b]},
            {"name": "rate", "argv": ["rate", b]},
            {"name": "rate_lag3", "argv": ["rate", b, "--max-lag", "3.0"]},
            {"name": "balance", "argv": ["balance", b]},
            {"name": "yaw", "argv": ["yaw", b]},
            {"name": "rate_window", "argv": ["rate", b, "--t0", a, "--t1", c]},
            {"name": "balance_window", "argv": ["balance", b, "--t0", a, "--t1", c]},
            {"name": "yaw_window", "argv": ["yaw", b, "--t0", a, "--t1", c]},
            {"name": "compare_self", "compare_of": "rate_lag3"},
            {"name": "compare_self_rate", "compare_of": "rate"},
        ]
    raise ValueError(f"未知的 case kind:{kind}")


def _num(x: Any) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def case_log_key(case: dict[str, Any]) -> str:
    return case["real_log"]


def master_dir(case: dict[str, Any]) -> Path:
    """母帶目錄。Copter 母帶在 git 忽略的 var/;有 ``master_committed``(log 124 的副本,進版控)的 case 在 var/ 沒有時退到那份。"""
    p = ROOT / case["master"]
    alt = case.get("master_committed")
    if not p.exists() and alt and (ROOT / alt).exists():
        return ROOT / alt
    return p


def corpus_case(name: str, corpus: dict[str, Any] | None = None) -> dict[str, Any]:
    return (corpus or load_corpus())["cases"][name]


def declared_master_dir(case_name: str) -> Path:
    """宣告差異的 case 的母帶目錄:真實 log 的 case 在 corpus.json;合成 / 竄改 log 的 case(syn_*)在 tests/golden/synthetic/。"""
    if case_name.startswith("syn_"):
        return SYNTHETIC_DIR / case_name
    return master_dir(load_corpus()["cases"][case_name])


def master_dirs(case: dict[str, Any]) -> list[Path]:
    """所有存在的母帶位置(var/ 與進版控的副本);完整性檢查兩份都要驗。"""
    return [d for d in (ROOT / case["master"], ROOT / case["master_committed"] if case.get("master_committed") else None) if d is not None and d.exists()]


# ----------------------------------------------------------------------------- 產生輸出
READER_MODES = ("path", "index", "gui")


def _shared_index_factory(case: dict[str, Any], reader: str):
    """reader='index'/'gui':開一次索引,十個產品共用它(模擬 GUI 開一次 log 之後 PID 分頁重用同一份)。回傳 factory(path)。

    index = ``LogIndex.open_dataflash``(PID 路徑自己開的二進位專用索引);gui = ``core.logio.load_bin(...).index``(主視窗載入 log 時建的那份)。
    不是這個 case 的 .bin(例如 inventory 掃到旁邊的其他檔案)就照舊用路徑開。
    """
    from pid_advisor.dflog import DataFlashLog

    bin_path = (ROOT / case["bin"]).resolve()
    if reader == "index":
        from core.dflog import LogIndex
        index = LogIndex.open_dataflash(str(bin_path))
    else:
        from core import logio
        index = logio.load_bin(str(bin_path)).index

    def factory(p: Any) -> Any:
        if Path(p).resolve() == bin_path:
            return DataFlashLog.from_index(index, p)
        return DataFlashLog(p)

    return factory


ENTRY_MODES = ("cli", "api")


def _run_step_via_api(argv: list[str], out: Path) -> None:
    """黃金指令的 argv 改走 ``pid_advisor.api``(Stage 5):命令列做的事——``check_output_dir`` → ``run_*`` → ``write_files``——原樣在這裡做一遍,
    所以『經 CLI』與『經 API』兩條路都要對上同一份母帶。只認黃金用到的旗標(--firmware / --against / --max-lag / --t0 / --t1)。"""
    import pid_advisor.api as papi

    cmd, rest = argv[0], list(argv[1:])
    if cmd == "compare":                          # compare <before> <after>:兩個位置參數,沒有旗標
        papi.check_output_dir([], out)
        prod = papi.run_compare(Path(rest[0]), Path(rest[1]))
        papi.write_files(out, prod.stem, prod.data, prod.md)
        return
    pos = rest.pop(0)
    flags = {rest[i]: rest[i + 1] for i in range(0, len(rest), 2)}
    num = lambda k: float(flags[k]) if k in flags else None  # noqa: E731
    f = Path(pos)
    if cmd == "inventory":
        papi.check_output_dir([f], out)
        prod = papi.run_inventory([f], firmware=flags.get("--firmware"))
    elif cmd == "params":
        against = flags.get("--against")
        papi.check_output_dir([f, *([Path(against)] if against else [])], out)
        prod = papi.run_params(f, firmware=flags.get("--firmware"), against=against)
    else:
        papi.check_output_dir([f], out)
        if cmd == "segments":
            prod = papi.run_segments(f)
        elif cmd == "rate":
            prod = papi.run_rate(f, modes=papi.parse_modes(flags.get("--modes")), t0=num("--t0"), t1=num("--t1"), max_lag_s=num("--max-lag") or 0.5)
        elif cmd == "balance":
            prod = papi.run_balance(f, t0=num("--t0"), t1=num("--t1"))
        elif cmd == "yaw":
            prod = papi.run_yaw(f, modes=papi.parse_modes(flags.get("--modes")), t0=num("--t0"), t1=num("--t1"))
        else:
            raise ValueError(f"api 入口不認得的子指令:{cmd}")
    papi.write_files(out, prod.stem, prod.data, prod.md)


def run_case(name: str, out_root: Path, *, corpus: dict[str, Any] | None = None, reader: str = "path", entry: str = "cli") -> dict[str, Any]:
    """對 case 跑全部指令,輸出寫到 out_root/<step>/。回傳 {'timings', 'errors', 'wall_s'}。呼叫端要確認 log 存在。

    reader:'path'(預設;每個產品自己 ``DataFlashLog(path)``)/ 'index' / 'gui'(共用索引,見 ``_shared_index_factory``,只支援有 ``bin`` 的 hero)。
    entry:'cli'(預設;行程內呼叫 ``pid_advisor.__main__.main``)/ 'api'(直接呼叫 ``pid_advisor.api.run_*`` + ``write_files``,不經 argparse 與 stdout)。
    """
    import pid_advisor.api as papi
    import pid_advisor.inventory as pinv
    from pid_advisor.__main__ import main as pid_main

    if reader not in READER_MODES:
        raise ValueError(f"reader 必須是 {READER_MODES} 之一")
    if entry not in ENTRY_MODES:
        raise ValueError(f"entry 必須是 {ENTRY_MODES} 之一")
    if reader != "path" and "bin" not in corpus_case(name, corpus):
        raise ValueError(f"reader={reader} 只支援有單一 .bin 的 case(hero),{name} 不行")

    corpus = corpus or load_corpus()
    case = corpus["cases"][name]
    out_root = Path(out_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    timings: dict[str, float] = {}
    errors: dict[str, str] = {}
    cwd = os.getcwd()
    t_all = time.perf_counter()
    saved = (papi.DataFlashLog, pinv.DataFlashLog)
    if reader != "path":
        fac = _shared_index_factory(case, reader)
        papi.DataFlashLog = fac         # type: ignore[assignment]   Stage 5 起命令列經 ``pid_advisor.api.open_log`` 開檔
        pinv.DataFlashLog = fac         # type: ignore[assignment]   inventory 的 ``inventory_bin`` 自己開檔
    os.chdir(ROOT)
    try:
        for st in build_steps(case):
            argv = st.get("argv")
            if argv is None:
                src = out_root / st["compare_of"] / "rate.json"
                if not src.exists():
                    errors[st["name"]] = f"來源 {st['compare_of']}/rate.json 不存在"
                    continue
                argv = ["compare", str(src), str(src)]
            t0 = time.perf_counter()
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    if entry == "api":
                        _run_step_via_api(argv, out_root / st["name"])
                        rc = 0
                    else:
                        rc = pid_main([*argv, "--out", str(out_root / st["name"])])
                if rc != 0:
                    errors[st["name"]] = f"rc={rc}"
            except SystemExit as e:
                errors[st["name"]] = f"SystemExit: {e}"
            except Exception as e:  # noqa: BLE001 — 任何例外都記成該步驟的錯誤,讓比對報告顯示
                errors[st["name"]] = f"{type(e).__name__}: {str(e)[:300]}"
            timings[st["name"]] = round(time.perf_counter() - t0, 2)
    finally:
        os.chdir(cwd)
        papi.DataFlashLog, pinv.DataFlashLog = saved  # type: ignore[assignment]
    return {"timings": timings, "errors": errors, "wall_s": round(time.perf_counter() - t_all, 1)}


# ----------------------------------------------------------------------------- 差異
def _ulp_dist(a: float, b: float) -> float:
    if a == b:
        return 0.0
    if any(math.isnan(x) or math.isinf(x) for x in (a, b)):
        return math.inf
    ia, ib = (struct.unpack("<q", struct.pack("<d", x))[0] for x in (a, b))
    ia = -(ia & 0x7FFFFFFFFFFFFFFF) if ia < 0 else ia
    ib = -(ib & 0x7FFFFFFFFFFFFFFF) if ib < 0 else ib
    return float(abs(ia - ib))


def _strip(o: Any, counter: list[int]) -> Any:
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if k in IGNORE_KEYS:
                counter[0] += 1
                continue
            out[k] = _strip(v, counter)
        return out
    if isinstance(o, list):
        return [_strip(v, counter) for v in o]
    return o


def _rec(case: str, file: str, kind: str, op: str, where: Any, old: Any = None, new: Any = None, **extra: Any) -> dict[str, Any]:
    d = {"case": case, "file": file, "kind": kind, "op": op, "where": where, "old": old, "new": new}
    d.update(extra)
    return d


def _json_diffs(a: Any, b: Any, path: str, ctx: tuple[str, str], out: list[dict[str, Any]]) -> None:
    case, file = ctx
    if isinstance(a, dict) and isinstance(b, dict):
        ka, kb = list(a), list(b)
        for k in ka:
            if k not in b:
                out.append(_rec(case, file, "json", "remove", f"{path}.{k}", old=a[k]))
        for k in kb:
            if k not in a:
                out.append(_rec(case, file, "json", "add", f"{path}.{k}", new=b[k]))
        for k in ka:
            if k in b:
                _json_diffs(a[k], b[k], f"{path}.{k}", ctx, out)
        ca, cb = [k for k in ka if k in b], [k for k in kb if k in a]
        if ca != cb:
            out.append(_rec(case, file, "json", "reorder", path, old=ca, new=cb))
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) == len(b):
            for i in range(len(a)):
                _json_diffs(a[i], b[i], f"{path}[{i}]", ctx, out)
        else:
            _list_diffs(a, b, path, ctx, out)
    elif type(a) is not type(b):
        out.append(_rec(case, file, "json", "change", path, old=a, new=b, why="type"))
    elif isinstance(a, float):
        if a != b and not (math.isnan(a) and math.isnan(b)):
            out.append(_rec(case, file, "json", "change", path, old=a, new=b, ulp=_ulp_dist(a, b)))
    elif a != b:
        out.append(_rec(case, file, "json", "change", path, old=a, new=b))


def _list_diffs(a: list[Any], b: list[Any], path: str, ctx: tuple[str, str], out: list[dict[str, Any]]) -> None:
    """長度不同的陣列:先把元素對齊(``SequenceMatcher`` 對元素的 JSON 文字),只回報真正插入 / 刪除 / 改動的元素。

    以索引一對一比對會讓『中間插入一列』變成其後每一列都「改了」(Stage 4 的 E-ARM-FIRST 在 Hero 的 segments 最前面插一列 armed,索引比對會產生 433 條假差異)。
    ``where`` 的索引:remove 用舊陣列的索引;add 與對齊後改動的元素用新陣列的索引。長度相同的陣列仍照索引比(宣告過的差異路徑不變)。
    """
    case, file = ctx
    dump = lambda v: json.dumps(v, ensure_ascii=False, allow_nan=True)  # noqa: E731
    sm = difflib.SequenceMatcher(None, [dump(x) for x in a], [dump(x) for x in b], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        n = min(i2 - i1, j2 - j1) if tag == "replace" else 0
        for k in range(n):
            _json_diffs(a[i1 + k], b[j1 + k], f"{path}[{j1 + k}]", ctx, out)
        for i in range(i1 + n, i2):
            out.append(_rec(case, file, "json", "remove", f"{path}[{i}]", old=a[i]))
        for j in range(j1 + n, j2):
            out.append(_rec(case, file, "json", "add", f"{path}[{j}]", new=b[j]))


def _md_diffs(a: str, b: str, ctx: tuple[str, str], out: list[dict[str, Any]]) -> None:
    case, file = ctx
    la, lb = a.split("\n"), b.split("\n")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                out.append(_rec(case, file, "md", "change", i1 + k + 1, old=la[i1 + k], new=lb[j1 + k]))
            continue
        for k in range(i1, i2):
            out.append(_rec(case, file, "md", "remove", k + 1, old=la[k]))
        for k in range(j1, j2):
            out.append(_rec(case, file, "md", "add", k + 1, new=lb[k]))


def list_files(root: Path) -> list[str]:
    """產品檔(在 <步驟>/ 子目錄裡)。母帶根目錄的檔案(hero.param、hero_bin.sha256、MANIFEST.json)是輸入與清單,不是產品,不列入。"""
    root = Path(root)
    rels = (p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and not p.name.endswith(".stdout.txt"))
    return sorted(r for r in rels if "/" in r)


def compare_trees(case: str, master: Path, new: Path) -> dict[str, Any]:
    """master 與 new 兩個目錄逐檔比對。回傳 {'files': [{file,status,n_diffs}], 'diffs': [...], 'n_files'}。"""
    files, diffs = [], []
    names = sorted(set(list_files(master)) | set(list_files(new)))
    for rel in names:
        pm, pn = Path(master) / rel, Path(new) / rel
        before = len(diffs)
        if not pm.exists():
            diffs.append(_rec(case, rel, "file", "add", ""))
        elif not pn.exists():
            diffs.append(_rec(case, rel, "file", "remove", ""))
        else:
            ba, bb = pm.read_bytes(), pn.read_bytes()
            if ba != bb:
                if rel.endswith(".json"):
                    cnt = [0]
                    ja, jb = _strip(json.loads(ba.decode("utf-8")), cnt), _strip(json.loads(bb.decode("utf-8")), cnt)
                    _json_diffs(ja, jb, "$", (case, rel), diffs)
                    if len(diffs) == before and cnt[0] == 0:       # 解析後相等、也沒有忽略任何鍵,位元卻不同 = 只有排版/跳脫不同
                        diffs.append(_rec(case, rel, "json", "bytes", "$", old=sha256_bytes(ba)[:12], new=sha256_bytes(bb)[:12]))
                else:
                    _md_diffs(ba.decode("utf-8"), bb.decode("utf-8"), (case, rel), diffs)
                    if len(diffs) == before:                         # 行相同但位元不同(例如換行字元)
                        diffs.append(_rec(case, rel, "md", "bytes", 0, old=sha256_bytes(ba)[:12], new=sha256_bytes(bb)[:12]))
        n = len(diffs) - before
        status = "identical" if n == 0 else ("missing_in_new" if not pn.exists() else ("extra_in_new" if not pm.exists() else "different"))
        files.append({"file": rel, "status": status, "n_diffs": n})
    return {"files": files, "diffs": diffs, "n_files": len(names)}


def ident(d: dict[str, Any]) -> tuple[Any, ...]:
    """差異的身分(不含 ulp 等附註):宣告與實測用同一把尺比。"""
    c = lambda v: json.dumps(v, ensure_ascii=False, allow_nan=True)  # noqa: E731
    return (d["case"], d["file"], d["kind"], d["op"], c(d["where"]), c(d.get("old")), c(d.get("new")))


def _glob_re(pat: str) -> re.Pattern[str]:
    out = []
    i = 0
    while i < len(pat):
        if pat.startswith("[*]", i):
            out.append(r"\[\d+\]")
            i += 3
        elif pat[i] == "*":
            out.append(".*")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def load_additive_patterns() -> list[tuple[re.Pattern[str], re.Pattern[str]]]:
    spec = load_json(ADDITIVE_KEYS_PATH)["EXPECTED_ADDED_KEYS"]
    pats = []
    for s in spec:
        f, p = s.split("::", 1)
        pats.append((_glob_re(f), _glob_re(p)))
    return pats


def load_declared(case: str) -> tuple[list[dict[str, Any]], list[str]]:
    """EXPECTED_DIFFS.json 裡啟用中的(active_ids)條目;回傳 (這個 case 的條目, 啟用的 id 清單)。"""
    spec = load_json(EXPECTED_DIFFS_PATH)
    active = list(spec.get("active_ids", []))
    unknown = [i for i in active if i not in spec.get("diffs", {})]
    if unknown:
        raise SystemExit(f"EXPECTED_DIFFS.json 啟用了不存在的 id:{unknown}")
    entries = [e for i in active for e in spec["diffs"][i]["entries"] if e["case"] == case]
    return entries, active


def load_superseded(case: str) -> dict[str, dict[str, str]]:
    """``EXPECTED_DIFFS.json`` 裡啟用中的(``active_superseded``)整檔改寫宣告:這個 case 的 ``{檔案相對路徑: {'id', 'sha256'}}``。"""
    spec = load_json(EXPECTED_DIFFS_PATH)
    active = list(spec.get("active_superseded", []))
    unknown = [i for i in active if i not in spec.get("superseded", {})]
    if unknown:
        raise SystemExit(f"EXPECTED_DIFFS.json 啟用了不存在的 superseded id:{unknown}")
    out: dict[str, dict[str, str]] = {}
    for i in active:
        for rel, sha in spec["superseded"][i]["cases"].get(case, {}).items():
            out[rel] = {"id": i, "sha256": sha}
    return out


def apply_superseded(case: str, cmp: dict[str, Any], new_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """把『整檔改寫』宣告套到 ``compare_trees`` 的結果:新檔的 sha256 等於宣告 → 該檔的差異視為已宣告(狀態 'superseded');不等 → 差異照留並加一條 pin 不符;
    宣告了但檔案其實沒變(或不存在)→ 回傳『宣告了卻沒出現』。回傳 (新的 cmp, 宣告了卻沒出現的清單)。"""
    decl = load_superseded(case)
    if not decl:
        return cmp, []
    status = {f["file"]: f["status"] for f in cmp["files"]}
    drop: set[str] = set()
    extra: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    for rel, spec in decl.items():
        p = Path(new_dir) / rel
        if status.get(rel) != "different" or not p.exists():
            missing.append(_rec(case, rel, "file", "superseded", rel, new=spec["sha256"], id=spec["id"]))
        elif sha256_file(p) == spec["sha256"]:
            drop.add(rel)
        else:
            extra.append(_rec(case, rel, "file", "pin_mismatch", rel, old=spec["sha256"], new=sha256_file(p), id=spec["id"]))
    files = [({**f, "status": "superseded", "n_diffs": 0} if f["file"] in drop else f) for f in cmp["files"]]
    diffs = [d for d in cmp["diffs"] if d["file"] not in drop] + extra
    return {**cmp, "files": files, "diffs": diffs, "superseded_files": sorted(drop)}, missing


def _ulp_noise(d: dict[str, Any]) -> bool:
    return d["kind"] == "json" and d["op"] == "change" and d.get("ulp") is not None and d["ulp"] <= ULP_LIMIT


def evaluate(case: str, diffs: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    """依模式判定。回傳 {'ok', 'bad': [...], 'allowed_added': n, 'missing_declared': [...], 'mode'}。"""
    if mode not in MODES:
        raise ValueError(f"mode 必須是 {MODES} 之一")
    pats = load_additive_patterns()
    allowed_added, rest = 0, []
    for d in diffs:
        if d["kind"] == "json" and d["op"] == "add" and any(f.match(d["file"]) and p.match(str(d["where"])) for f, p in pats):
            allowed_added += 1
        else:
            rest.append(d)
    missing: list[dict[str, Any]] = []
    noise = 0
    if mode == "exact":
        bad = rest
    elif mode == "ulp4":
        bad = [d for d in rest if not _ulp_noise(d)]
    else:
        declared, _ = load_declared(case)
        want = {ident(e): e for e in declared}
        got = {ident(d): d for d in rest}
        extra = [d for k, d in got.items() if k not in want]
        bad = [d for d in extra if not _ulp_noise(d)]
        noise = len(extra) - len(bad)
        missing = [e for k, e in want.items() if k not in got]
    return {"ok": not bad and not missing, "bad": bad, "missing_declared": missing, "allowed_added": allowed_added, "mode": mode, "noise": noise}


def check_case(name: str, *, mode: str | None = None, work_dir: Path | None = None, corpus: dict[str, Any] | None = None, reader: str = "path",
               entry: str = "cli") -> dict[str, Any]:
    """重跑 case 並和母帶比對。母帶或 log 缺 → status 'skipped'(附原因);其餘回傳判定。"""
    from tests import real_logs

    corpus = corpus or load_corpus()
    case = corpus["cases"][name]
    mode = mode or default_mode()
    master = master_dir(case)
    key = case_log_key(case)
    if not real_logs.present(key):
        return {"case": name, "status": "skipped", "reason": real_logs.skip_reason(key)}
    pr = real_logs.problems(key)
    if pr:
        return {"case": name, "status": "error", "reason": f"log {key} 與釘選不符:{pr}"}
    if not master.exists():
        if case["kind"] == "copter":   # Copter 母帶在 git 忽略的 var/ 底下:乾淨 clone 沒有,略過;要比對就從備份還原
            return {"case": name, "status": "skipped", "reason": f"母帶不在 {case['master']}(var/ 不進版控;請從備份還原,不要重錄)"}
        return {"case": name, "status": "error", "reason": f"母帶不存在:{case['master']}(它是進版控的,不該不見)"}
    ctx = tempfile.TemporaryDirectory(prefix=f"pid_golden_{name}_") if work_dir is None else contextlib.nullcontext(str(work_dir))
    with ctx as tmp:
        out = Path(tmp)
        res = run_case(name, out, corpus=corpus, reader=reader, **({} if entry == "cli" else {"entry": entry}))
        cmp = compare_trees(name, master, out)
        sup_missing: list[dict[str, Any]] = []
        if mode == "manifest":
            cmp, sup_missing = apply_superseded(name, cmp, out)
    ev = evaluate(name, cmp["diffs"], mode)
    # 整檔改寫的檔案:它原本的逐項宣告(E-TRUNC-N / E-SCALE-124 對 inventory / segments 的條目)已包含在釘住的新輸出裡,不再單獨要求『必須出現』
    gone = set(cmp.get("superseded_files", ()))
    ev["missing_declared"] = [*[m for m in ev["missing_declared"] if m["file"] not in gone], *sup_missing]
    ev["ok"] = not ev["bad"] and not ev["missing_declared"]
    n_ident = sum(1 for f in cmp["files"] if f["status"] == "identical")
    n_sup = sum(1 for f in cmp["files"] if f["status"] == "superseded")
    ok = ev["ok"] and not sup_missing and not res["errors"]
    return {"case": name, "status": "ok" if ok else "FAIL", "mode": mode, "reader": reader, "entry": entry, "n_files": cmp["n_files"], "identical": n_ident, "superseded": n_sup,
            "errors": res["errors"], "wall_s": res["wall_s"], "n_diffs": len(cmp["diffs"]) - ev["noise"], "ulp_noise": ev["noise"], "bad": ev["bad"],
            "missing_declared": ev["missing_declared"], "allowed_added": ev["allowed_added"], "files": cmp["files"]}


# ----------------------------------------------------------------------------- 母帶檔本身的完整性(不需要真實 log)
def _read_manifest(p: Path) -> dict[str, Any]:
    return load_json(p) if p.exists() else {}


def verify_masters(names: list[str] | None = None) -> list[str]:
    """母帶檔的 sha256 / 大小是否和清單相符。回傳問題清單(空 = 好)。母帶目錄不存在 → 該 case 略過(var/ 不進版控)。"""
    corpus = load_corpus()
    problems: list[str] = []
    hero = _read_manifest(HERO_MANIFEST_PATH)
    copt = _read_manifest(COPTER_MANIFEST_PATH).get("cases", {})
    for name, case in corpus["cases"].items():
        if names and name not in names:
            continue
        mds = master_dirs(case)
        expected = hero.get("files") if name == "hero" else copt.get(name, {}).get("files")
        if expected is None:
            if mds:
                problems.append(f"{name}: 母帶目錄存在但清單裡沒有")
            continue
        if not mds:
            if name == "hero":
                problems.append(f"{name}: 母帶目錄 {case['master']} 不見了(它是進版控的)")
            elif case.get("master_committed"):
                problems.append(f"{name}: 進版控的母帶副本 {case['master_committed']} 不見了")
            continue
        if case.get("master_committed") and not (ROOT / case["master_committed"]).exists():
            problems.append(f"{name}: 進版控的母帶副本 {case['master_committed']} 不見了")
        for md in mds:
            actual = list_files(md)
            for rel in sorted(set(actual) | set(expected)):
                p = md / rel
                where = md.relative_to(ROOT).as_posix()
                if rel not in expected:
                    problems.append(f"{name}: {where} 有清單外的檔案 {rel}")
                elif not p.exists():
                    problems.append(f"{name}: {where} 缺檔 {rel}")
                else:
                    b = p.read_bytes()
                    e = expected[rel]
                    if len(b) != e["size"] or sha256_bytes(b) != e["sha256"]:
                        problems.append(f"{name}: {where}/{rel} 被改動(size {len(b)} / sha {sha256_bytes(b)[:12]} != {e['size']} / {e['sha256'][:12]})")
    return problems


def window_problems(corpus: dict[str, Any] | None = None) -> list[str]:
    """各 case 的區間必須在 data_span_s 之內(0 <= t0 < t1 且夾在資料範圍裡);data_span_s 缺 → 回報。"""
    corpus = corpus or load_corpus()
    out = []
    for name, case in corpus["cases"].items():
        span = case.get("data_span_s")
        if span is None:
            out.append(f"{name}: data_span_s 沒有記錄")
            continue
        wins = [case["yaw_window"]] if "yaw_window" in case else []
        if "window" in case:
            wins.append(case["window"])
        for a, b in wins:
            if not (span[0] <= a < b <= span[1]):
                out.append(f"{name}: 區間 {a}~{b} 不在資料範圍 {span} 內")
    return out


# ----------------------------------------------------------------------------- 引擎 A(core.tuning)文字母帶
def engine_a_manifest() -> dict[str, Any]:
    return load_json(ENGINE_A_DIR / "MANIFEST.json")


def engine_a_master_problems() -> list[str]:
    """母帶檔本身:sha256 / 大小和 MANIFEST 相符(不需要 log)。"""
    man = engine_a_manifest()
    out = []
    for m in man["masters"]:
        for kind in ("report", "param"):
            p = ENGINE_A_DIR / m[kind]["file"]
            if not p.exists():
                out.append(f"{m['name']}.{kind}: 缺檔 {p.name}")
                continue
            b = p.read_bytes()
            if len(b) != m[kind]["size"] or sha256_bytes(b) != m[kind]["sha256"]:
                out.append(f"{m['name']}.{kind}: 被改動({len(b)} B, {sha256_bytes(b)[:12]})")
    return out


def engine_a_check(only: list[str] | None = None) -> list[dict[str, Any]]:
    """重跑 ``cli tune``(與 ``python main.py --cli tune …`` 同一條程式路徑,只是 log 載入結果在同一支 log 的幾次分析間共用),
    報告與 .param 必須和母帶**逐位元相同**。log 不存在 → 該母帶略過。"""
    from tests import real_logs
    import cli

    man = engine_a_manifest()
    loaded: dict[str, Any] = {}
    cur: dict[str, Any] = {}
    real_load = cli._load

    def cached_load(args: Any) -> Any:
        key = cur["key"]
        if key not in loaded:
            loaded[key] = real_load(args)
        return loaded[key]

    rows = []
    cwd = os.getcwd()
    os.chdir(ROOT)
    cli._load = cached_load
    try:
        for m in man["masters"]:
            if only and m["name"] not in only:
                continue
            key = m["real_log"]
            if not real_logs.present(key):
                rows.append({"name": m["name"], "status": "skipped", "reason": real_logs.skip_reason(key)})
                continue
            pr = real_logs.problems(key)
            if pr:
                rows.append({"name": m["name"], "status": "error", "reason": f"log {key} 與釘選不符:{pr}"})
                continue
            cur["key"] = key
            with tempfile.TemporaryDirectory(prefix="pid_golden_engine_a_") as tmp:
                rp, pp = Path(tmp) / "report.txt", Path(tmp) / "out.param"
                t0 = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    rc = cli.main([*m["argv"], "--report", str(rp), "--param", str(pp)])
                got_r, got_p = (rp.read_bytes() if rp.exists() else b""), (pp.read_bytes() if pp.exists() else b"")
            want_r, want_p = (ENGINE_A_DIR / m["report"]["file"]).read_bytes(), (ENGINE_A_DIR / m["param"]["file"]).read_bytes()
            ok = rc == 0 and got_r == want_r and got_p == want_p
            rows.append({"name": m["name"], "status": "ok" if ok else "FAIL", "rc": rc, "report_bytes": len(got_r), "report_master_bytes": len(want_r),
                         "report_identical": got_r == want_r, "param_identical": got_p == want_p, "wall_s": round(time.perf_counter() - t0, 1)})
    finally:
        cli._load = real_load
        os.chdir(cwd)
    return rows


# ----------------------------------------------------------------------------- record(只用於建立新母帶)
def record_case(name: str, *, force: bool = False) -> dict[str, Any]:
    """用目前的程式碼對 case 的真實 log 產生母帶並更新 copter_pre/MANIFEST.json。既有母帶一律拒絕(除非 force)。"""
    from tests import real_logs

    corpus = load_corpus()
    case = corpus["cases"][name]
    if case["kind"] != "copter":
        raise SystemExit("record 只用於 Copter 母帶;Hero 母帶是整合前就凍結的,不重錄")
    md = master_dir(case)
    if md.exists() and any(md.iterdir()) and not force:
        raise SystemExit(f"母帶已存在,拒絕覆蓋:{md}(黃金不為了讓測試通過而重錄;真的要重錄請 --force 並在 EXPECTED_DIFFS 說明)")
    key = case_log_key(case)
    if not real_logs.present(key) or real_logs.problems(key):
        raise SystemExit(f"log {key} 不存在或與釘選不符:{real_logs.problems(key)}")
    md.mkdir(parents=True, exist_ok=True)
    res = run_case(name, md, corpus=corpus)
    if res["errors"]:
        raise SystemExit(f"{name} 有步驟失敗:{res['errors']}")
    files = {rel: {"sha256": sha256_file(md / rel), "size": (md / rel).stat().st_size} for rel in list_files(md)}
    man = _read_manifest(COPTER_MANIFEST_PATH) or {"schema": 1, "cases": {}}
    lg = real_logs.get(key)
    man["cases"][name] = {"bin": {"path": lg.rel, "size": lg.size, "sha256": lg.sha256}, "window": case["window"], "env": env_info(),
                          "producer": "舊讀取器 pid_advisor.dflog.DataFlashLog(Stage 0,尚未做任何整合改動)", "timings_s": res["timings"], "files": files}
    COPTER_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    COPTER_MANIFEST_PATH.write_text(json.dumps(man, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {"case": name, "files": len(files), "wall_s": res["wall_s"]}


# ----------------------------------------------------------------------------- CLI
def _print_case(r: dict[str, Any]) -> None:
    if r["status"] in ("skipped", "error"):
        print(f"[{r['status']:7s}] {r['case']}: {r['reason']}")
        return
    head = (f"[{r['status']:7s}] {r['case']:10s} mode={r['mode']} reader={r.get('reader', 'path')}"
            + (f" entry={r['entry']}" if r.get("entry", "cli") != "cli" else "") + f": {r['identical']}/{r['n_files']} files identical, "
            f"{r.get('superseded', 0)} superseded (pinned), "
            f"{r['n_diffs']} diffs ({len(r['bad'])} not allowed, {len(r['missing_declared'])} declared-but-absent, {r['allowed_added']} added keys allowed), {r['wall_s']}s")
    print(head)
    for k, v in r["errors"].items():
        print(f"           step {k} failed: {v}")
    for d in r["bad"][:12]:
        print(f"           {d['file']} {d['kind']}/{d['op']} @ {d['where']}: {str(d.get('old'))[:80]} -> {str(d.get('new'))[:80]}")
    for d in r["missing_declared"][:12]:
        print(f"           declared but not observed: {d['file']} @ {d['where']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pid_golden", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("check")
    pc.add_argument("--case", action="append", help="只跑指定 case(可重複;hero / copter117…copter124 / engine_a)")
    pc.add_argument("--all", action="store_true", help="含全部 Copter case(慢;121 要明確 --case copter121)")
    pc.add_argument("--mode", choices=MODES, default=None)
    pc.add_argument("--reader", choices=READER_MODES, default="path", help="path=每個產品自己開檔;index/gui=共用索引(只有 hero 支援)")
    pc.add_argument("--entry", choices=ENTRY_MODES, default="cli", help="cli=行程內呼叫 pid_advisor.__main__.main;api=直接呼叫 pid_advisor.api.run_* + write_files(Stage 5)")
    pc.add_argument("--keep", help="把重跑的輸出留在這個(絕對路徑)目錄,方便手動 diff")
    sub.add_parser("masters")
    pr = sub.add_parser("record")
    pr.add_argument("--case", action="append", required=True)
    pr.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "masters":
        pb = verify_masters() + engine_a_master_problems() + window_problems()
        for x in pb:
            print("PROBLEM", x)
        print(f"母帶完整性:{'全部相符' if not pb else str(len(pb)) + ' 個問題'}")
        return 1 if pb else 0
    if args.cmd == "record":
        for n in args.case:
            r = record_case(n, force=args.force)
            print(f"[recorded] {r['case']}: {r['files']} files in {r['wall_s']}s")
        return 0

    corpus = load_corpus()
    wanted = args.case or []
    names = [n for n in corpus["cases"] if (n in wanted) or (not wanted and (corpus["cases"][n].get("default_check") or (args.all and not corpus["cases"][n].get("optional"))))]
    bad = 0
    for n in names:
        work = Path(args.keep) / n if args.keep else None
        r = check_case(n, mode=args.mode, work_dir=work, corpus=corpus, reader=args.reader, entry=args.entry)
        _print_case(r)
        bad += r["status"] in ("FAIL", "error")
    if not wanted or "engine_a" in wanted:
        for r in engine_a_check():
            print(f"[{r['status']:7s}] engine_a/{r['name']}: " + (r.get("reason") or f"report {r['report_bytes']} B (master {r['report_master_bytes']} B) identical={r['report_identical']} param identical={r['param_identical']} {r['wall_s']}s"))
            bad += r["status"] in ("FAIL", "error")
    pb = verify_masters() + engine_a_master_problems()
    for x in pb:
        print("PROBLEM", x)
    bad += len(pb)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
