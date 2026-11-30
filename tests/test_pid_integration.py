"""PID 調參顧問(pid_advisor)與本工具(core / ui / cli)的整合測試。

pid_advisor 是從獨立資料夾搬進來的模組(見 docs/HANDOFF_pid_advisor_zh.md 的搬遷註記);這裡驗證「搬進來之後」:
  1. `python main.py --cli pid ...` 原樣轉給 pid_advisor,結果和直接呼叫相同;說明文字列得出來;
     既有的 `--cli info / ate` 沒被攔截轉發影響。
  2. 兩個工具讀同一份 log 互不干擾(原始檔 sha256 不變;Copter log 被標成非 ArduPlane);**整個專案只有一個 .bin 解析器**(core/dflog.py 的 LogIndex),
     pid_advisor/dflog.py 只是它上面的薄轉接器(Stage 2:舊的『兩個 dflog 各管各的』測試已改寫成 test_single_bin_reader)。
  3. 分層與匯入方向受控(test_pid_layering / test_pid_importers_are_whitelisted):pid_advisor 只准用 core 的共用模組(目前只有 core.dflog),
     core 不依賴 ui / PyQt6 / pid_advisor;能匯入 pid_advisor 的只有白名單內的檔案,而且只能在函式裡(延遲匯入)。
  4. 版控與相依:var/ 不進版控、requirements 有 scipy / pytest、文件與 README 有交代。
  5. (有 var/ 才跑)搬過來的 Hero 實機 log 和當初分析時是同一份(sha256 相同),盤點得出同樣的韌體 / 時間範圍。

PID 顧問測試的共通規則:每個 tests/test_pid_*.py 都匯入硬體攔截 fixture(連線 / 序列埠 / 外部行程 / 網路一律攔截,
測試結束時被呼叫過就判失敗)——整合路徑(cli → pid_advisor)也在這個攔截下跑。
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import cli  # noqa: E402
from pid_advisor.__main__ import main as pid_main  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_COPTER = ROOT / "output" / "sample_sim.bin"          # 本工具的模擬 Copter log(進版控)
HERO_RAW = ROOT / "var" / "pid_advisor" / "flights" / "20261026_hero_01" / "raw"
HERO_INV = ROOT / "var" / "pid_advisor" / "derived" / "20261026_hero_01" / "inventory" / "inventory.json"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _norm(d):
    """JSON 比對用:去掉輸出目錄這類會因 --out 不同而不同的欄位。"""
    if isinstance(d, dict):
        return {k: _norm(v) for k, v in d.items() if k not in ("out_dir", "out")}
    if isinstance(d, list):
        return [_norm(v) for v in d]
    return d


@pytest.fixture(scope="module")
def plane_log(tmp_path_factory) -> Path:
    return dfsynth.make_flight(tmp_path_factory.mktemp("integ") / "plane.BIN")


# ---------------------------------------------------------------- 1. CLI 轉發

def test_cli_pid_matches_direct_call(plane_log, tmp_path, capsys):
    """cli.main(['pid', ...]) 和 pid_advisor.main([...]) 對同一份 log 產出相同的 JSON,回傳碼都是 0。"""
    before = _sha(plane_log)
    for sub in ("inventory", "segments"):
        out_a, out_b = tmp_path / f"direct_{sub}", tmp_path / f"cli_{sub}"
        assert pid_main([sub, str(plane_log), "--out", str(out_a)]) == 0
        assert cli.main(["pid", sub, str(plane_log), "--out", str(out_b)]) == 0
        ja, jb = (json.loads(next(d.glob("*.json")).read_text(encoding="utf-8")) for d in (out_a, out_b))
        assert _norm(ja) == _norm(jb), sub
        assert (out_b / f"{sub}.md").stat().st_size > 100
    assert _sha(plane_log) == before                              # 原始檔沒被動過
    assert "事件切段" in capsys.readouterr().out                    # 子指令的 Markdown 有印到主控台


def test_cli_pid_yaw_and_params_through_cli(tmp_path):
    """其他子指令(yaw 需要專用合成 log、params 吃 .param)也能經 CLI 轉發。"""
    ylog = dfsynth.make_yaw_flight(tmp_path / "y.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),))
    assert cli.main(["pid", "yaw", str(ylog), "--out", str(tmp_path / "yaw")]) == 0
    assert (tmp_path / "yaw" / "yaw.json").exists()
    prm = tmp_path / "a.param"
    prm.write_text("Q_A_RAT_YAW_P,0.18\nQ_A_RAT_YAW_I,0.018\n", encoding="utf-8")
    assert cli.main(["pid", "params", str(prm), "--out", str(tmp_path / "prm")]) == 0
    assert (tmp_path / "prm" / "params.json").exists()


def test_cli_help_lists_pid_and_forwards_help(capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["-h"])
    assert e.value.code == 0
    assert "pid" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:                           # `pid --help` 是 pid_advisor 自己的說明
        cli.main(["pid", "--help"])
    out = capsys.readouterr().out
    assert e.value.code == 0 and "inventory" in out and "yaw" in out and "compare" in out


def test_cli_pid_bad_subcommand_is_clean_error(capsys):
    """打錯子指令:argparse 的用法錯誤(結束碼 2),不是 traceback、也不會去載入位置 log。"""
    with pytest.raises(SystemExit) as e:
        cli.main(["pid", "nope"])
    assert e.value.code == 2
    assert capsys.readouterr().err                                 # 有錯誤訊息(措辭依 Python 版本,不比對)


def test_existing_cli_commands_unaffected(capsys):
    """轉發只攔 pid:info / ate(含模擬資料)照常。"""
    assert cli.main(["info", "--sim"]) == 0
    assert "GPS" in capsys.readouterr().out
    assert cli.main(["ate", "--sim", "--align", "se3"]) == 0
    assert "ATE RMSE" in capsys.readouterr().out


# ---------------------------------------------------------------- 2. 兩個工具讀同一份 log

def test_both_tools_read_the_same_copter_log(tmp_path):
    """本工具的模擬 Copter log:core.logio 與 pid_advisor 都讀得動、互不干擾;pid_advisor 判成多旋翼(ArduCopter),分析需求表用多旋翼的版本。"""
    from core import logio
    from pid_advisor.dflog import DataFlashLog
    assert SAMPLE_COPTER.exists()
    before = _sha(SAMPLE_COPTER)
    ld = logio.load_bin(str(SAMPLE_COPTER))
    assert {"GPS", "VISP"} <= set(ld.sources)
    assert cli.main(["pid", "inventory", str(SAMPLE_COPTER), "--out", str(tmp_path / "inv")]) == 0
    inv = json.loads((tmp_path / "inv" / "inventory.json").read_text(encoding="utf-8"))
    f = inv["files"][0]
    assert f["firmware"]["vehicle"] == "ArduCopter" and f["unchanged_after_read"] is True
    assert f["sha256"] == before
    # 多旋翼:機型感知(Stage 4)——用中性標籤的分析需求表(沒有『VTOL』字樣),轉換列是 N/A;模擬 log 沒有 RATE(core.sim 不寫),所以 rate 列不可做、缺 RATE,不會給出假結論。
    # (舊版這裡斷言『VTOL rate 追蹤（C）』的列不 ok——那是 QuadPlane 專屬標籤;Copter 的 rate 列能不能做要看 log 有沒有 RATE,sample_sim 沒有。)
    assert f["vehicle"]["kind"] == "copter" and f["vehicle"]["firmware"]["vehicle"] == "ArduCopter"
    assert "VTOL rate 追蹤（C）" not in f["analyses"] and all("VTOL" not in k for k in f["analyses"])
    rate = f["analyses"]["rate 追蹤（C）"]
    assert not rate["ok"] and any("RATE" in m for m in rate["missing"]) and not rate.get("na")
    assert f["analyses"]["轉換（H）"]["na"] is True and f["analyses"]["轉換（H）"]["missing"] == []
    with DataFlashLog(str(SAMPLE_COPTER)) as log:                    # 直接用 pid_advisor 的讀取器也行
        assert log is not None
    assert _sha(SAMPLE_COPTER) == before                             # 兩個工具都只讀


# 專案內的非測試 .py(不含 tests/、var/、output/、docs/ 與各種快取目錄)
_SKIP_DIRS = {"tests", "var", "output", "docs", ".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist", ".mypy_cache", ".pytest_cache", ".ruff_cache"}


def _project_sources() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.py") if not (set(p.relative_to(ROOT).parts[:-1]) & _SKIP_DIRS))


def _tree(p: Path) -> ast.Module:
    return ast.parse(p.read_text(encoding="utf-8"))


_READER_NAMES = {"DFReader", "DFReader_binary", "DFReader_text", "mavlink_connection"}


def _reader_references(tree: ast.AST) -> set[str]:
    """AST 層級引用 pymavlink 檔案讀取器 / 連線函式的地方(註解與字串不算)。"""
    hits: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in _READER_NAMES:
            hits.add(n.id)
        elif isinstance(n, ast.Attribute) and n.attr in _READER_NAMES:
            hits.add(n.attr)
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module and n.module.split(".")[0] == "pymavlink":
            hits.add(f"from {n.module} import {', '.join(a.name for a in n.names)}")
        elif isinstance(n, ast.Import):
            hits |= {f"import {a.name}" for a in n.names if a.name.split(".")[0] == "pymavlink"}
    return hits


#: 不是 .bin 解析器、卻需要 pymavlink 的檔案:MAVLink 線上協定的編解碼(從飛控下載 log 與它的模擬飛控端)。每個檔案只准這一行(完全比對);
#: 同一檔案裡出現 DFReader / mavlink_connection 或其他 pymavlink 匯入照樣算違規,登記了卻已不存在也算失敗(過期項目會悄悄放寬)
_PROTOCOL_CODEC = {"core/mavlog.py": {"from pymavlink.dialects.v20 import ardupilotmega"},
                   "core/sim_mavlog.py": {"from pymavlink.dialects.v20 import ardupilotmega"}}


def test_single_bin_reader():
    """整個專案只有**一個** .bin 解析器:非測試的 .py 中只有 core/dflog.py 可以引用 DFReader / DFReader_binary / mavlink_connection(含 import pymavlink.DFReader);
    pid_advisor 不得自己解碼位元組(沒有 mmap / frombuffer / memmap / as_strided / pymavlink;struct 只有 f32.py 的 float32 取整用)。
    tests/ 全部豁免:tests/legacy/pid_dflog_v0.py 是凍結的舊讀取器(只給對拍),test_dflog 等拿 pymavlink 當對照。
    ``_PROTOCOL_CODEC`` 的檔案(從飛控下載 log)只准匯入 MAVLink 協定的 dialect,不是 .bin 解析器。"""
    refs = {rel: hits for p in _project_sources() if (rel := p.relative_to(ROOT).as_posix()) != "core/dflog.py" and (hits := _reader_references(_tree(p)))}
    offenders = {rel: sorted(hits - _PROTOCOL_CODEC.get(rel, set())) for rel, hits in refs.items() if hits - _PROTOCOL_CODEC.get(rel, set())}
    assert not offenders, offenders
    stale = {rel: sorted(allowed - refs.get(rel, set())) for rel, allowed in _PROTOCOL_CODEC.items() if allowed - refs.get(rel, set())}
    assert not stale, stale
    assert _reader_references(_tree(ROOT / "core" / "dflog.py")), "core/dflog.py 應是唯一的 .bin 解析器(引用 DFReader)"
    decode_names = {"mmap", "frombuffer", "memmap", "as_strided", "pymavlink", "mavutil"}
    for p in (ROOT / "pid_advisor").rglob("*.py"):
        rel = p.relative_to(ROOT).as_posix()
        seen: set[str] = set()
        for n in ast.walk(_tree(p)):
            if isinstance(n, ast.Attribute):
                seen.add(n.attr)
            elif isinstance(n, ast.Name):
                seen.add(n.id)
            elif isinstance(n, ast.Import):
                seen |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                seen.add(n.module.split(".")[0])
        assert not (seen & decode_names), (rel, sorted(seen & decode_names))
        if rel != "pid_advisor/f32.py":
            assert not (seen & {"struct", "unpack", "unpack_from", "Struct"}), (rel, sorted(seen & {"struct", "unpack", "unpack_from", "Struct"}))
    # 兩個 dflog 模組現在的關係:pid_advisor.dflog 的 DataFlashLog 建在 core.dflog 的 LogIndex 上
    import core.dflog as a
    import pid_advisor.dflog as b
    assert a is not b and a.__name__ == "core.dflog" and b.__name__ == "pid_advisor.dflog"
    assert b.LogIndex is a.LogIndex and b.is_dataflash_bin is a.is_dataflash_bin and b.NotDataFlash is a.NotDataFlash        # 同一份,不是複製
    assert hasattr(b, "DataFlashLog") and not hasattr(a, "DataFlashLog")


# ---------------------------------------------------------------- 3. 耦合方向

def _imported_modules(tree: ast.AST) -> set[str]:
    """絕對匯入的完整模組名(含函式內的 import)。``from core import dflog`` 記成 ``core`` 與 ``core.dflog``。"""
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            out.add(n.module)
            out |= {f"{n.module}.{a.name}" for a in n.names}
    return out


#: pid_advisor 可以用的 core 模組(Stage 3/4 新增 vehicle / pid_types / flightwin 時這份名單就已經涵蓋)
_PID_ALLOWED_CORE = {"core.dflog", "core.vehicle", "core.pid_types", "core.flightwin"}
_PID_FORBIDDEN_TOP = {"ui", "cli", "main", "PyQt6", "matplotlib"}
_PID_FORBIDDEN_CORE = {"core.tuning", "core.tuning_model", "core.sim_tuning", "core.logio", "core.timeline", "core.types"}


def test_pid_layering():
    """分層(取代舊的『pid_advisor 不依賴 core / ui』):
    1. pid_advisor 只准匯入專案內的 core.dflog / core.vehicle / core.pid_types / core.flightwin(後三個 Stage 3~4 才出現);不可匯入 ui / cli / main / PyQt6 / matplotlib /
       core.tuning* / core.logio / core.timeline / core.types。
    2. core/* 不匯入 ui / PyQt6 / pid_advisor(core 是下層)。
    3. 若 core/vehicle.py、core/pid_types.py、core/pid_summary.py、core/pid_advice.py 存在,只准用標準庫;core/flightwin.py 只准標準庫 + numpy;文字中不得出現 mavutil。
    4. ui/pid/* 若存在,不得在模組頂層匯入 pid_advisor(PID 分析要延遲匯入:scipy 讓 import 要 1.65 s)。"""
    for p in (ROOT / "pid_advisor").rglob("*.py"):
        mods = _imported_modules(_tree(p))
        rel = p.relative_to(ROOT).as_posix()
        top = {m.split(".")[0] for m in mods}
        assert not (top & _PID_FORBIDDEN_TOP), (rel, sorted(top & _PID_FORBIDDEN_TOP))
        core_used = {m for m in mods if m == "core" or m.startswith("core.")} - {"core"}
        core_mods = {m for m in core_used if m.count(".") == 1}                      # core.X(``from core import X`` 會多出 core.X 這種)
        assert not (core_mods & _PID_FORBIDDEN_CORE), (rel, sorted(core_mods & _PID_FORBIDDEN_CORE))
        assert core_mods <= _PID_ALLOWED_CORE, (rel, sorted(core_mods - _PID_ALLOWED_CORE))
    assert any("core.dflog" in _imported_modules(_tree(p)) for p in (ROOT / "pid_advisor").rglob("*.py"))      # 轉接器真的建在共用讀取器上
    for p in (ROOT / "core").rglob("*.py"):
        top = {m.split(".")[0] for m in _imported_modules(_tree(p))}
        assert not (top & {"ui", "PyQt6", "pid_advisor"}), (p.relative_to(ROOT).as_posix(), sorted(top & {"ui", "PyQt6", "pid_advisor"}))
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    for rel, extra in (("core/vehicle.py", set()), ("core/pid_types.py", set()), ("core/pid_summary.py", set()), ("core/pid_advice.py", set()),
                       ("core/flightwin.py", {"numpy"})):
        f = ROOT / rel
        if f.exists():
            top = {m.split(".")[0] for m in _imported_modules(_tree(f))}
            assert top <= stdlib | extra, (rel, sorted(top - stdlib - extra))
            assert "mavutil" not in f.read_text(encoding="utf-8"), rel
    for f in (ROOT / "ui" / "pid").rglob("*.py") if (ROOT / "ui" / "pid").exists() else []:
        assert not any("pid_advisor" in ast.dump(n) for n in _tree(f).body if isinstance(n, (ast.Import, ast.ImportFrom))), f.name


#: 可以匯入 pid_advisor 的檔案(而且只能在函式裡匯入——沒用到 PID 時不載入它,也不改 stdout 編碼):命令列轉發與(之後的)PID 分頁
_PID_IMPORTER_WHITELIST = ("cli.py", "ui/pid_card.py", "ui/main_window.py")
_PID_IMPORTER_WHITELIST_DIRS = ("ui/pid/",)


def _function_level_imports(tree: ast.AST, module_prefix: str) -> list[tuple[int, bool]]:
    """[(行號, 是否在函式內)]:所有匯入 module_prefix 的 import。"""
    found: list[tuple[int, bool]] = []

    def visit(node: ast.AST, in_func: bool) -> None:
        for ch in ast.iter_child_nodes(node):
            inside = in_func or isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
            if isinstance(ch, ast.Import) and any(a.name.split(".")[0] == module_prefix for a in ch.names):
                found.append((ch.lineno, in_func))
            elif isinstance(ch, ast.ImportFrom) and ch.level == 0 and ch.module and ch.module.split(".")[0] == module_prefix:
                found.append((ch.lineno, in_func))
            visit(ch, inside)

    visit(tree, False)
    return found


def test_pid_importers_are_whitelisted():
    """取代『只有 cli.py 匯入 pid_advisor』:能匯入 pid_advisor 的只有白名單(cli.py、ui/pid/**、ui/pid_card.py、ui/main_window.py),
    而且每一個匯入都在函式裡(延遲匯入:實測 ``import pid_advisor.__main__`` 要 1.65 s、867 個模組,因為 scipy)。core/ 與 main.py 絕對不行。"""
    importers: dict[str, list[tuple[int, bool]]] = {}
    for p in _project_sources():
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("pid_advisor/"):
            continue
        found = _function_level_imports(_tree(p), "pid_advisor")
        if found:
            importers[rel] = found
    not_listed = [r for r in importers if r not in _PID_IMPORTER_WHITELIST and not r.startswith(_PID_IMPORTER_WHITELIST_DIRS)]
    assert not not_listed, not_listed
    top_level = {r: [ln for ln, in_func in v if not in_func] for r, v in importers.items() if any(not in_func for _, in_func in v)}
    assert not top_level, top_level                                       # 頂層匯入 = 沒用 pid 子命令也會載入它(並改 stdout 編碼)
    assert "cli.py" in importers                                          # 命令列轉發(--cli pid)確實存在
    assert not [r for r in importers if r.startswith("core/") or r == "main.py"]


# ---------------------------------------------------------------- 4. 版控與相依

def test_repo_hygiene():
    ig = [ln.strip() for ln in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
    assert "var/" in ig                                                # 原始飛行資料 / 衍生輸出不進版控
    assert "output/*.BIN" in ig                                        # 原本的規則還在
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "scipy" in req and "pytest" in req and "numpy" in req       # pid_advisor 的相依
    for rel in ("docs/pid_advisor.md", "docs/HANDOFF_pid_advisor_zh.md", "pid_advisor/README.md", "pid_advisor/PORTING.md"):
        assert (ROOT / rel).exists(), rel
    for rel in ("docs/HANDOFF_pid_advisor_zh.md", "pid_advisor/PORTING.md"):
        assert "搬遷註記" in (ROOT / rel).read_text(encoding="utf-8"), rel
    readme = (ROOT / "README.md").read_bytes()
    assert b"\x00" not in readme                                       # 曾經夾了 UTF-16 殘留,git 會把它當二進位檔
    text = readme.decode("utf-8")
    assert "--cli pid" in text and "pid_advisor" in text


def test_this_module_imports_the_guard():
    """(offline_guard 測試對每個 test_pid_*.py 也檢查;這裡確保本檔自己在名單內且有匯入)"""
    me = Path(__file__).resolve()
    assert me.name.startswith("test_pid_")
    assert "from tests.pid_guard import block_hardware" in me.read_text(encoding="utf-8")


# ---------------------------------------------------------------- 5. Hero 實機 log(有 var/ 才跑)

@pytest.mark.skipif(not (HERO_RAW.exists() and HERO_INV.exists()), reason="var/ 不進版控:乾淨 clone 沒有 Hero 實機 log")
def test_hero_real_log_is_the_same_file_as_analysed(tmp_path):
    """搬過來的 Hero 實機 log 和當初分析時是同一份:sha256、韌體、時間範圍與當時的盤點相同;重跑後原始檔不變。"""
    old = json.loads(HERO_INV.read_text(encoding="utf-8"))["files"]
    old_bin = next(f for f in old if f["kind"] == "dataflash_bin")
    raw = next(HERO_RAW.glob("*.bin"))
    before = _sha(raw)
    assert before == old_bin["sha256"]
    assert cli.main(["pid", "inventory", str(HERO_RAW), "--out", str(tmp_path / "inv")]) == 0
    new = json.loads((tmp_path / "inv" / "inventory.json").read_text(encoding="utf-8"))["files"]
    new_bin = next(f for f in new if f["kind"] == "dataflash_bin")
    assert new_bin["sha256"] == before and new_bin["unchanged_after_read"] is True
    assert new_bin["firmware"]["label"] == old_bin["firmware"]["label"] == "ArduPlane V4.6.3 (3fc7011a)"
    assert new_bin["time_span_s"] == old_bin["time_span_s"]
    assert new_bin["n_params_in_log"] == old_bin["n_params_in_log"]
    assert _sha(raw) == before


# ---------------------------------------------------------------- 6. 結構測試自己會抓到違規(掃描器自我測試)

def test_structure_scanners_catch_violations():
    """上面三個結構測試用的掃描函式,對『新增的違規』要有反應(否則它們全綠也證明不了什麼)。"""
    assert _reader_references(ast.parse("from pymavlink import DFReader")) == {"from pymavlink import DFReader"}
    assert _reader_references(ast.parse("import pymavlink.DFReader as d")) == {"import pymavlink.DFReader"}
    assert _reader_references(ast.parse("x = obj.DFReader_binary(p)")) == {"DFReader_binary"}
    assert _reader_references(ast.parse("m = mavutil.mavlink_connection(p)")) == {"mavlink_connection"}
    assert _reader_references(ast.parse('"""DFReader mavlink_connection"""\n# DFReader\nx = 1')) == set()          # 註解 / 字串不算
    assert _function_level_imports(ast.parse("import pid_advisor\ndef f():\n    import pid_advisor.x\n"), "pid_advisor") == [(1, False), (3, True)]
    assert _function_level_imports(ast.parse("from pid_advisor import dflog\nclass C:\n    def m(self):\n        from pid_advisor import y"), "pid_advisor") == [(1, False), (4, True)]
    assert {"core.dflog", "core.tuning"} <= _imported_modules(ast.parse("from core import dflog\nimport core.tuning"))
    assert "ui" in {m.split(".")[0] for m in _imported_modules(ast.parse("def f():\n    from ui.main_window import X"))}
