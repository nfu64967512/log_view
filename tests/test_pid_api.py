"""無頭 API(``pid_advisor/api.py``)與『命令列只是 API 外面的 argparse』的測試(整合計畫 Stage 5)。

* **產品**:``run_*`` 的 ``data`` / ``md`` 與命令列寫出的檔案逐位元相同(合成 log 七個子指令;Hero 十個產品經 CLI 與經 API 都對上黃金母帶,三種讀取器模式);
* **analyze_all**:開檔一次、``segment()`` 只算一次,結果等於各子指令之和(dict 與 Markdown 都相等:合成 QuadPlane / 多旋翼、Hero、真實多旋翼 log 120 與 124);
* **取消與進度**:階段之間檢查取消(已開始的階段跑完、下一階段不啟動、自己開的 log 照樣關、不留任何檔案),``Cancelled`` 是 ``BaseException``;
  單一階段的例外被隔離(記進 ``errors``),``segment()`` 失敗時需要它的階段記同一個錯誤且不重算;
* **輸出目錄與寫檔**:``check_output_dir`` 拒絕原始資料所在目錄、放著原始 DataFlash log 的目錄(含 ``--against`` 的輸入),命令列用的是同一個檢查;``write_files`` 序列化失敗不留半截檔案;
* **能力表 / 穩定 id**:``CAPS`` 的形狀、多旋翼 balance 為 ``full``、rate / yaw / params / compare 為 ``prelim``(Stage 8)、``tune`` 列與 ``proposal_gate`` 一致;``ANALYSIS_ID`` 涵蓋盤點的每個標籤;
* **無頭**:``run_*`` / ``analyze_all`` 不印東西、不寫檔(審計 hook 的寫入追蹤);``api.py`` 沒有 ``print``;
* **預算**:``tests/tools/reader_budget.py`` 的全流程預算與計畫 Stage 5 的數字一致(實際量測在 G-BUDGET)。

依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。真實 log 缺檔就略過。
"""

from __future__ import annotations

import ast
import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from core import pid_types as PT  # noqa: E402
from core import vehicle as V  # noqa: E402
from pid_advisor import api, balance, compare, inventory, paramfile, rate, segments, yawloop  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_golden as pg  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
STAGES = api.LOG_STAGES


@pytest.fixture(scope="module")
def logs(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("api_logs")
    return {"qp": dfsynth.make_flight(d / "qp.BIN"), "yaw": dfsynth.make_yaw_flight(d / "yaw.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),)),
            "copter": dfsynth.make_copter_flight(d / "copter.BIN")}


def _separate(stage: str, src, **kw) -> api.Product:
    """與 analyze_all 同選項、各自開檔各自算 segment() 的『單一子指令』。"""
    if stage == "inventory":
        return api.run_inventory([src] if not isinstance(src, DataFlashLog) else src)
    return {"segments": api.run_segments, "rate": api.run_rate, "balance": api.run_balance, "yaw": api.run_yaw}[stage](src, **kw)


def _count_segment(monkeypatch) -> list[int]:
    """把所有 ``segment`` 的名稱綁定(segments 本身與 rate / balance / yawloop 匯入的那一份)換成計數包裝;回傳呼叫記錄。"""
    calls: list[int] = []
    real = segments.segment

    def counting(*a, **k):
        calls.append(1)
        return real(*a, **k)

    for mod in (segments, rate, balance, yawloop):
        monkeypatch.setattr(mod, "segment", counting)
    return calls


# ================================================================ 1. 產品與命令列檔案逐位元相同

def test_run_products_are_byte_identical_to_the_cli_files(logs, tmp_path, capsys):
    """七個子指令:命令列寫出的 json / md 檔,和 ``api.run_*`` + ``write_files`` 寫的逐位元相同;命令列印在 stdout 的就是 ``Product.md``。"""
    raw = tmp_path / "raw"
    raw.mkdir()
    flight = dfsynth.make_flight(raw / "f.BIN")
    yflight = dfsynth.make_yaw_flight(raw / "y.BIN", t_end=60.0, pulses=((30.0, 1.0, 30.0),))
    prm = raw / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\nQ_A_RAT_YAW_P,0.18\n", encoding="utf-8")
    prm2 = tmp_path / "b.param"
    prm2.write_text("Q_A_RAT_RLL_P,0.15\nQ_A_RAT_YAW_P,0.2\n", encoding="utf-8")
    cases = {
        "inventory": (["inventory", str(raw), "--firmware", "874611a"], lambda: api.run_inventory([raw], firmware="874611a")),
        "params": (["params", str(prm), "--firmware", "874611a", "--against", str(prm2)], lambda: api.run_params(prm, firmware="874611a", against=prm2)),
        "segments": (["segments", str(flight)], lambda: api.run_segments(flight)),
        "rate": (["rate", str(flight), "--modes", "qhover,QSTABILIZE", "--max-lag", "0.8"], lambda: api.run_rate(flight, modes=["QHOVER", "QSTABILIZE"], max_lag_s=0.8)),
        "balance": (["balance", str(flight), "--t0", "20", "--t1", "60"], lambda: api.run_balance(flight, t0=20.0, t1=60.0)),
        "yaw": (["yaw", str(yflight)], lambda: api.run_yaw(yflight)),
    }
    for cmd, (argv, run) in cases.items():
        out_cli, out_api = tmp_path / "cli" / cmd, tmp_path / "api" / cmd
        capsys.readouterr()
        assert main([*argv, "--out", str(out_cli)]) == 0, cmd
        cap = capsys.readouterr()
        prod = run()
        assert prod.stem == cmd
        api.write_files(out_api, prod.stem, prod.data, prod.md)
        for ext in (".json", ".md"):
            assert (out_cli / f"{cmd}{ext}").read_bytes() == (out_api / f"{cmd}{ext}").read_bytes(), (cmd, ext)
        assert cap.out == prod.md + "\n" and "[已寫入]" in cap.err, cmd                       # print(md) 加上換行;路徑印在 stderr
    rate_json = tmp_path / "api" / "rate" / "rate.json"
    assert main(["compare", str(rate_json), str(rate_json), "--out", str(tmp_path / "cli" / "compare")]) == 0
    cmp = api.run_compare(rate_json, rate_json)
    api.write_files(tmp_path / "api" / "compare", cmp.stem, cmp.data, cmp.md)
    for ext in (".json", ".md"):
        assert (tmp_path / "cli" / "compare" / f"compare{ext}").read_bytes() == (tmp_path / "api" / "compare" / f"compare{ext}").read_bytes()
    assert api.run_compare(json.loads(rate_json.read_text(encoding="utf-8")), json.loads(rate_json.read_text(encoding="utf-8"))).data == cmp.data       # dict 也行


@pytest.mark.parametrize("entry, reader", [("cli", "path"), ("api", "path"), ("api", "gui")])
def test_hero_ten_products_match_the_golden_via_cli_and_via_api(entry, reader, tmp_path):
    """Hero 的十個產品(20 個檔)經命令列、經 ``api.run_*`` + ``write_files``(自己開檔)、經 API 加上 GUI 載入的共用索引,都對上黃金母帶:
    8 個檔位元相同(全部 md 除了 E-ARM-FIRST 的 segments.md 與 E-FW-463 的 inventory.md),其餘 12 個恰是宣告的差異(十個 JSON 的 ``vehicle`` 鍵:inventory / params ×2 / segments / rate / rate_lag3 / balance / yaw ×2 / compare,
    E-ARM-FIRST 的 armed 列,與 E-FW-463 的 4.6.3 模式名稱、出處與欄位單位註記;manifest 模式)。
    (命令列 × 共用索引兩種讀取器另在 test_pid_reader_parity 驗證。)"""
    real_logs.require("hero", full=True)
    r = pg.check_case("hero", mode="manifest", work_dir=tmp_path / "w", reader=reader, entry=entry)
    assert r["status"] == "ok" and r["n_files"] == 20 and r["identical"] == 8 and r["errors"] == {}, r
    assert sorted(f["file"] for f in r["files"] if f["status"] != "identical") == [
        "balance/balance.json", "compare_self/compare.json", "inventory/inventory.json", "inventory/inventory.md", "params_874611a/params.json", "params_vs_vendor/params.json", "rate/rate.json",
        "rate_lag3/rate.json", "segments/segments.json", "segments/segments.md", "yaw/yaw.json", "yaw_ge3m/yaw.json"]


def test_golden_harness_api_entry_bypasses_the_cli(tmp_path, monkeypatch):
    """黃金工具的 ``entry='api'`` 真的繞過命令列(不經 ``pid_advisor.__main__.main``),否則『經 API 也對上母帶』什麼都沒證明;
    ``entry='cli'`` 則一定經過它。"""
    import pid_advisor.__main__ as pm

    def cli_called(*a, **k):
        raise RuntimeError("cli called")

    monkeypatch.setattr(pm, "main", cli_called)
    f = dfsynth.make_flight(tmp_path / "f.BIN")
    steps = [{"name": "segments", "argv": ["segments", str(f)]}, {"name": "rate", "argv": ["rate", str(f), "--max-lag", "0.7"]},
             {"name": "balance", "argv": ["balance", str(f), "--t0", "20", "--t1", "60"]}]
    monkeypatch.setattr(pg, "build_steps", lambda case: steps)
    res = pg.run_case("x", tmp_path / "api", corpus={"cases": {"x": {}}}, entry="api")
    assert res["errors"] == {} and sorted(x.name for x in (tmp_path / "api").iterdir()) == ["balance", "rate", "segments"]
    res = pg.run_case("x", tmp_path / "cli", corpus={"cases": {"x": {}}}, entry="cli")
    assert set(res["errors"]) == {"segments", "rate", "balance"} and all("cli called" in v for v in res["errors"].values())
    with pytest.raises(ValueError, match="entry"):
        pg.run_case("x", tmp_path / "bad", corpus={"cases": {"x": {}}}, entry="nope")
    with pytest.raises(ValueError, match="不認得"):
        pg._run_step_via_api(["nope", str(f)], tmp_path / "x")


# ================================================================ 2. analyze_all = 各子指令之和

@pytest.mark.parametrize("key, kind", [("qp", "quadplane"), ("yaw", "quadplane"), ("copter", "copter")])
def test_analyze_all_equals_the_sum_of_the_subcommands(logs, key, kind):
    """開檔一次、segment() 一次的全流程,每個階段的 dict 與 Markdown 都等於『單獨跑那個子指令』(各自開檔、各自算 segment)。"""
    run = api.analyze_all(logs[key])
    assert run.ok and run.errors == {} and list(run.products) == list(STAGES)
    assert run.profile.kind == kind and run.caps == dict(api.CAPS[kind]) and run.path == str(logs[key])
    assert set(run.timings) == {"open", *STAGES} and all(v >= 0 for v in run.timings.values())
    for st in STAGES:
        sep = _separate(st, logs[key])
        assert run.products[st].stem == st
        assert run.products[st].data == sep.data, (key, st)
        assert run.products[st].md == sep.md, (key, st)
        assert st == "inventory" or run.products[st].data["unchanged_after_read"] is True


def test_analyze_all_options_and_subsets(logs):
    """選項(t0 / t1 / modes / max_lag_s)原樣到各階段;``want`` 只跑指定階段且仍依 LOG_STAGES 的順序。"""
    opts = api.AnalysisOptions(modes=api.parse_modes("qhover, QSTABILIZE"), t0=20.0, t1=60.0, max_lag_s=0.9)
    assert opts.modes == frozenset({"QHOVER", "QSTABILIZE"}) and api.parse_modes(None) is None and api.parse_modes("") is None
    run = api.analyze_all(logs["qp"], opts, want=("yaw", "rate", "balance"))
    assert list(run.products) == ["rate", "balance", "yaw"] and "segments" not in run.products
    assert run.products["rate"].data == api.run_rate(logs["qp"], modes=opts.modes, t0=20.0, t1=60.0, max_lag_s=0.9).data
    assert run.products["balance"].data == api.run_balance(logs["qp"], t0=20.0, t1=60.0).data
    assert run.products["yaw"].data == api.run_yaw(logs["qp"], modes=opts.modes, t0=20.0, t1=60.0).data
    assert api.analyze_all(logs["qp"], want="inventory").products.keys() == {"inventory"}                  # 單一字串也行
    for bad in (("params",), ("rate", "compare"), ("nope",)):
        with pytest.raises(ValueError, match="只跑讀 .BIN 的階段"):
            api.analyze_all(logs["qp"], want=bad)
    with pytest.raises(FileNotFoundError, match="找不到 Log"):
        api.analyze_all(logs["qp"].parent / "missing.BIN")


def test_analyze_all_accepts_an_open_log_and_never_closes_it(logs):
    with DataFlashLog(logs["qp"]) as log:
        run = api.analyze_all(log)
        assert run.ok and "open" not in run.timings                                  # 沒有自己開檔
        assert log.read("RATE", ("R",))["R"].size > 0                               # 還沒關
        for st in STAGES:
            assert run.products[st].data == _separate(st, log).data                  # 用同一個已開的 log 單獨跑也一樣
        assert api.run_inventory(log).data["files"][0]["path"] == str(log.path)


@pytest.mark.skipif(not real_logs.present("hero"), reason=real_logs.skip_reason("hero"))
def test_analyze_all_on_hero_matches_the_cli_files(tmp_path):
    """真實 Hero:全流程五個階段寫出的檔案和命令列 ``inventory <bin>`` / ``segments`` / ``rate`` / ``balance`` / ``yaw`` 的檔案逐位元相同。"""
    path = real_logs.require("hero")
    run = api.analyze_all(path)
    assert run.ok and run.profile.kind == "quadplane" and run.caps["rate"] == "full"
    api.write_all(tmp_path / "all", run.products.values())
    for st in STAGES:
        assert main([st, str(path), "--out", str(tmp_path / "cli" / st)]) == 0
        for ext in (".json", ".md"):
            assert (tmp_path / "all" / f"{st}{ext}").read_bytes() == (tmp_path / "cli" / st / f"{st}{ext}").read_bytes(), (st, ext)


@pytest.mark.skipif(not real_logs.present("120"), reason=real_logs.skip_reason("120"))
def test_analyze_all_on_a_real_copter_log_equals_the_subcommands():
    """真實多旋翼(log 120,從未解鎖:零視窗 + 限制字句):全流程等於各子指令,機型 copter、rate 是 prelim、balance 是 full、yaw 是 prelim(Stage 8)。"""
    path = real_logs.require("120")
    run = api.analyze_all(path)
    assert run.ok and run.profile.kind == "copter" and [run.caps[k] for k in ("rate", "balance", "yaw")] == ["prelim", "full", "prelim"]
    for st in STAGES:
        sep = _separate(st, path)
        assert run.products[st].data == sep.data and run.products[st].md == sep.md, st


@pytest.mark.skipif(not real_logs.present("124"), reason=real_logs.skip_reason("124"))
def test_analyze_all_on_124_shares_one_segment_and_equals_the_subcommands(monkeypatch):
    """真實多旋翼 log 124(兩次飛行,預設視窗全有東西):同一個已開的 log 上,全流程(segment 一次)== 各子指令各自重算 segment()(rate / balance / yaw 各一次)。"""
    path = real_logs.require("124")
    with DataFlashLog(path) as log:
        calls = _count_segment(monkeypatch)
        run = api.analyze_all(log)
        assert len(calls) == 1 and run.ok
        calls.clear()
        sep = {st: _separate(st, log) for st in STAGES if st != "inventory"}               # (inventory 的等價在其他 log 上驗證;這裡省 2 s)
        assert len(calls) == 4                                                       # segments + rate + balance + yaw 各自重算
        for st, prod in sep.items():
            assert run.products[st].data == prod.data and run.products[st].md == prod.md, st
        assert run.products["rate"].data["windows"], "log 124 的預設視窗應該有東西"


# ================================================================ 3. segment() 只算一次

def test_segment_is_computed_exactly_once(logs, monkeypatch):
    calls = _count_segment(monkeypatch)
    api.analyze_all(logs["qp"])
    assert len(calls) == 1                                                           # 全流程:一次(以前 segments + rate + balance + yaw = 4 次)
    calls.clear()
    for st, key in (("segments", "qp"), ("rate", "qp"), ("balance", "qp"), ("yaw", "yaw")):             # yaw 要有 ANG 的專用合成 log,否則它在算 segment() 之前就回「缺資料」
        _separate(st, logs[key])
    assert len(calls) == 4                                                           # 對照:單獨呼叫各自重算,所以計數包裝是真的看得到呼叫
    calls.clear()
    api.analyze_all(logs["qp"], want=("inventory",))
    assert calls == []                                                               # 沒有階段需要 segment() 就不算
    api.analyze_all(logs["qp"], want=("rate", "yaw"))
    assert len(calls) == 1                                                           # 需要的階段共用同一份,也不產生 segments 產品
    calls.clear()
    with DataFlashLog(logs["qp"]) as log:
        seg = segments.segment(log)
        calls.clear()
        api.run_rate(log, seg=seg)
        api.run_balance(log, seg=seg)
        api.run_yaw(log, seg=seg)
        assert calls == []                                                           # 給了 seg 就完全不重算
        assert api.run_rate(log, seg=seg).data == api.run_rate(log).data


def test_analyzers_do_not_mutate_the_shared_segments_result(logs):
    """共用的 segment() 結果是只讀的:三個分析器用完之後,內容和用之前一模一樣;各產品之間也不共用可變物件。"""
    import copy
    with DataFlashLog(logs["qp"]) as log:
        seg = segments.segment(log)
        before = copy.deepcopy(seg)
        rate.analyze(log, seg=seg)
        balance.analyze(log, seg=seg)
        yawloop.analyze(log, seg=seg)
        assert seg == before
        run = api.analyze_all(log)
        lim_a, lim_b = run.products["segments"].data["limitations"], run.products["rate"].data["segment_limitations"]
        assert lim_a == lim_b and lim_a is not lim_b
        run.products["rate"].data["segment_limitations"].append("x")
        assert "x" not in run.products["balance"].data["segment_limitations"] and "x" not in run.products["segments"].data["limitations"]


# ================================================================ 4. 取消與進度

def test_progress_reports_every_stage_in_order(logs):
    seen: list[tuple[str, int, int]] = []
    api.analyze_all(logs["qp"], ctx=api.RunContext(progress=lambda s, i, n: seen.append((s, i, n))))
    assert seen == [("open", 0, 5), ("inventory", 0, 5), ("segments", 1, 5), ("rate", 2, 5), ("balance", 3, 5), ("yaw", 4, 5), ("done", 5, 5)]
    seen.clear()
    with DataFlashLog(logs["qp"]) as log:
        api.analyze_all(log, want=("segments", "yaw"), ctx=api.RunContext(progress=lambda s, i, n: seen.append((s, i, n))))
    assert seen == [("segments", 0, 2), ("yaw", 1, 2), ("done", 2, 2)]                # 借來的 log 沒有 open 步驟;總數隨 want


def test_cancel_between_stages_does_not_start_the_next_stage(logs, monkeypatch, tmp_path):
    """階段之間設定取消旗標:已經開始的階段跑完,下一個階段不啟動;自己開的 log 照樣關;不留任何檔案(analyze_all 本身不寫檔)。"""
    monkeypatch.chdir(tmp_path)
    started: list[str] = []
    for mod, name in ((rate, "analyze"), (balance, "analyze"), (yawloop, "analyze")):
        real = getattr(mod, name)
        monkeypatch.setattr(mod, name, lambda *a, _r=real, _m=mod.__name__, **k: (started.append(_m), _r(*a, **k))[1])
    opened: list[DataFlashLog] = []
    real_cls = api.DataFlashLog
    monkeypatch.setattr(api, "DataFlashLog", lambda *a, **k: opened.append(real_cls(*a, **k)) or opened[-1])
    ev = threading.Event()

    def progress(stage, done, total):
        if stage == "segments":
            ev.set()                                                                 # segments 已通過檢查、正要開始時取消

    with pytest.raises(api.Cancelled):
        api.analyze_all(logs["qp"], ctx=api.RunContext(progress=progress, cancel_event=ev))
    assert started == [] and len(opened) == 1 and opened[0]._li is None              # rate / balance / yaw 一個都沒啟動;log 已關
    assert list(tmp_path.iterdir()) == []                                            # 沒有任何檔案或目錄
    assert not issubclass(api.Cancelled, Exception) and issubclass(api.Cancelled, BaseException)


def test_cancel_before_anything_opens_nothing(logs, monkeypatch):
    opened: list[int] = []
    real_cls = api.DataFlashLog
    monkeypatch.setattr(api, "DataFlashLog", lambda *a, **k: opened.append(1) or real_cls(*a, **k))
    ev = threading.Event()
    ev.set()
    ctx = api.RunContext(cancel_event=ev)
    assert ctx.cancelled()
    with pytest.raises(api.Cancelled):
        api.analyze_all(logs["qp"], ctx=ctx)
    assert opened == []
    with pytest.raises(api.Cancelled):
        ctx.check()
    assert not api.RunContext().cancelled() and api.RunContext().check() is None and api.RunContext().sink is None


def test_cancel_with_a_borrowed_log_leaves_it_open_and_usable(logs):
    ev = threading.Event()
    with DataFlashLog(logs["qp"]) as log:
        with pytest.raises(api.Cancelled):
            api.analyze_all(log, ctx=api.RunContext(progress=lambda s, i, n: ev.set() if s == "rate" else None, cancel_event=ev))
        assert log.read("RATE", ("R",))["R"].size > 0                                # 借來的 log 沒被關


def test_write_all_checks_cancellation_only_before_writing(logs, tmp_path):
    run = api.analyze_all(logs["qp"], want=("inventory", "segments"))
    ev = threading.Event()
    ev.set()
    with pytest.raises(api.Cancelled):
        api.write_all(tmp_path / "out", run.products.values(), api.RunContext(cancel_event=ev))
    assert not (tmp_path / "out").exists()                                           # 連目錄都沒建
    paths = api.write_all(tmp_path / "out", run.products.values())
    assert sorted(p.name for p in paths) == ["inventory.json", "inventory.md", "segments.json", "segments.md"]
    assert sorted(x.name for x in (tmp_path / "out").iterdir()) == sorted(p.name for p in paths)


def test_cancelled_passes_through_the_per_stage_error_isolation(logs, monkeypatch):
    """階段的 ``except Exception`` 隔離不能吞掉 ``Cancelled``(它是 BaseException);普通例外則被隔離。"""
    monkeypatch.setattr(rate, "analyze", lambda *a, **k: (_ for _ in ()).throw(api.Cancelled("x")))
    with pytest.raises(api.Cancelled):
        api.analyze_all(logs["qp"])


# ================================================================ 5. 錯誤隔離

def test_a_failing_stage_is_recorded_and_the_others_still_run(logs, monkeypatch):
    def boom(*a, **k):
        raise ValueError("boom")

    monkeypatch.setattr(rate, "analyze", boom)
    run = api.analyze_all(logs["qp"])
    assert run.errors == {"rate": "ValueError: boom"} and not run.ok
    assert list(run.products) == ["inventory", "segments", "balance", "yaw"]


def test_a_failing_segment_is_shared_by_the_stages_that_need_it_and_not_recomputed(logs, monkeypatch):
    calls: list[int] = []

    def boom(*a, **k):
        calls.append(1)
        raise ValueError("bad segments")

    monkeypatch.setattr(segments, "segment", boom)
    run = api.analyze_all(logs["qp"])
    assert len(calls) == 1                                                           # 失敗也只試一次
    assert list(run.products) == ["inventory"]
    assert run.errors == {st: "ValueError: bad segments" for st in ("segments", "rate", "balance", "yaw")}


def test_memory_error_is_not_swallowed(logs, monkeypatch):
    monkeypatch.setattr(balance, "analyze", lambda *a, **k: (_ for _ in ()).throw(MemoryError()))
    with pytest.raises(MemoryError):
        api.analyze_all(logs["qp"])


# ================================================================ 6. 機型覆寫

def test_vehicle_override_reaches_every_product(logs):
    for fn in (api.run_rate, api.run_balance, api.run_yaw):
        assert fn(logs["qp"], vehicle="copter").data["unchanged_after_read"] is True                  # 覆寫對每個分析都能開檔、跑完
    seg = api.run_segments(logs["qp"], vehicle="copter").data
    assert seg["vehicle"]["kind"] == "copter" and seg["vehicle"]["overridden"] is True
    assert api.run_segments(logs["qp"]).data["vehicle"]["kind"] == "quadplane"
    inv = api.run_inventory([logs["qp"]], vehicle="copter").data["files"][0]
    assert inv["vehicle"]["kind"] == "copter" and inv["analyses"]["轉換（H）"]["na"] is True                  # 多旋翼的需求表(轉換列 N/A)
    run = api.analyze_all(logs["qp"], api.AnalysisOptions(vehicle="copter"))
    assert run.profile.kind == "copter" and run.caps == dict(api.CAPS["copter"]) and run.products["segments"].data["vehicle"]["overridden"] is True
    with pytest.raises(ValueError, match="未知的機型覆寫"):
        api.run_segments(logs["qp"], vehicle="submarine")


def test_vehicle_cannot_be_overridden_on_an_already_open_log(logs):
    with DataFlashLog(logs["qp"]) as log:
        with pytest.raises(ValueError, match="已經開好"):
            api.run_segments(log, vehicle="copter")
        with pytest.raises(ValueError, match="已經開好"):
            api.analyze_all(log, api.AnalysisOptions(vehicle="copter"))
        with pytest.raises(ValueError, match="已經開好"):
            api.run_inventory(log, vehicle="copter")
        assert api.run_segments(log, vehicle=None).data["vehicle"]["kind"] == "quadplane"
    with DataFlashLog(logs["qp"], vehicle="copter") as log:                            # 開檔時就覆寫:再傳同一個值沒問題,傳別的不行
        assert api.analyze_all(log, api.AnalysisOptions(vehicle="copter")).profile.kind == "copter"
        with pytest.raises(ValueError, match="已經開好"):
            api.run_rate(log, vehicle="quadplane")


# ================================================================ 7. 輸出目錄與寫檔

def _raw_dir(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()
    dfsynth.make_flight(raw / "f.BIN")
    return raw


def test_check_output_dir_refuses_the_input_directory_and_directories_holding_raw_logs(tmp_path):
    raw = _raw_dir(tmp_path)
    f = raw / "f.BIN"
    for out in (raw, raw / ".", tmp_path / "raw" / ".." / "raw"):                    # 同一個目錄的各種寫法
        with pytest.raises(ValueError, match="輸出目錄不可以是原始資料所在目錄"):
            api.check_output_dir([f], out)
    # 輸入在別處,輸出目錄卻放著原始 log(compare 的輸入是 JSON、params 的輸入可以在別處):靠『目錄裡有 DataFlash 檔』抓,不看副檔名
    rate_json = tmp_path / "elsewhere" / "rate.json"
    rate_json.parent.mkdir()
    rate_json.write_text("{}", encoding="utf-8")
    (raw / "renamed.dat").write_bytes(f.read_bytes())
    with pytest.raises(ValueError, match="原始 DataFlash log"):
        api.check_output_dir([], raw)
    with pytest.raises(ValueError, match="原始 DataFlash log"):
        api.check_output_dir([rate_json], raw)
    # 對照組:子目錄、還不存在的目錄、沒有原始 log 的目錄都可以;輸入可以是字串
    for out in (raw / "sub", tmp_path / "not_yet" / "deeper", tmp_path / "elsewhere"):
        assert api.check_output_dir([str(f)], out) is None
    assert not (tmp_path / "not_yet").exists()                                        # 檢查不建目錄、探測檔也不留
    assert sorted(x.name for x in tmp_path.iterdir()) == ["elsewhere", "raw"]


def test_check_output_dir_covers_the_against_input_of_params(tmp_path):
    """``params --against`` 的檔案也是輸入:輸出目錄不可以是它所在的目錄(CLI 把 [file, against] 都放進 inputs)。"""
    d1, d2 = tmp_path / "one", tmp_path / "two"
    d1.mkdir()
    d2.mkdir()
    a, b = d1 / "a.param", d2 / "b.param"
    a.write_text("Q_A_RAT_RLL_P,0.1\n", encoding="utf-8")
    b.write_text("Q_A_RAT_RLL_P,0.2\n", encoding="utf-8")
    api.check_output_dir([a], d2)                                                     # 只檢查 a:d2 沒問題
    with pytest.raises(ValueError, match="輸出目錄不可以是原始資料所在目錄"):
        api.check_output_dir([a, b], d2)                                              # 把 --against 的 b 也放進去:d2 被擋
    with pytest.raises(SystemExit, match="輸出目錄不可以是原始資料所在目錄"):               # 命令列用的是同一個檢查,只是轉成 SystemExit
        main(["params", str(a), "--against", str(b), "--out", str(d2)])
    assert sorted(x.name for x in d2.iterdir()) == ["b.param"]                       # 什麼都沒寫


def test_check_output_dir_rejects_an_unusable_path(tmp_path):
    f = tmp_path / "file.txt"
    f.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="--out 不是目錄"):
        api.check_output_dir([], f)
    with pytest.raises(ValueError, match="輸出 不是目錄"):
        api.check_output_dir([], f, label="輸出")                                      # GUI 用自己的稱呼
    with pytest.raises(ValueError, match="上層不是目錄"):
        api.check_output_dir([], f / "sub")
    if os.name == "nt":
        with pytest.raises(ValueError, match="Windows 不允許的字元"):
            api.check_output_dir([], tmp_path / "a<b")


def test_default_out_dir_naming(tmp_path):
    raw = _raw_dir(tmp_path)
    flight_dir = tmp_path / "flight1"
    (flight_dir / "raw").mkdir(parents=True)
    f = flight_dir / "raw" / "x.bin"
    f.write_bytes(b"")
    root = Path(api.DEFAULT_OUT_ROOT)
    assert api.flight_tag(f) == "flight1"                                              # 在 raw 裡就用它的上一層
    assert api.flight_tag(raw / "f.BIN") == tmp_path.name and api.flight_tag(raw) == tmp_path.name
    assert api.default_out_dir("inventory", f) == root / "inventory_flight1"
    assert api.default_out_dir("rate", f) == root / "rate_flight1_x"
    assert api.default_out_dir("params", flight_dir / "raw" / "hero.param") == root / "params_flight1_hero"
    assert api.default_out_dir("compare", tmp_path / "a" / "rate.json", tmp_path / "b" / "rate.json") == root / "compare_a_vs_b"


def test_write_files_bytes_and_no_half_written_files(tmp_path):
    out = tmp_path / "o" / "deep"
    jp, mp = api.write_files(out, "thing", {"b": [1, 2.5], "a": "中文", "p": Path("x")}, "# md\n")
    assert jp.read_text(encoding="utf-8") == json.dumps({"b": [1, 2.5], "a": "中文", "p": "x"}, ensure_ascii=False, indent=1)        # default=str;UTF-8、不轉成 \u 跳脫
    assert mp.read_text(encoding="utf-8") == "# md\n" and (jp.parent, mp.parent) == (out, out)
    circ: dict = {}
    circ["self"] = circ
    with pytest.raises(ValueError):
        api.write_files(tmp_path / "never", "bad", circ, "x")
    assert not (tmp_path / "never").exists()                                          # 序列化失敗:連目錄都沒建


# ================================================================ 8. 命令列只是 API 外面的 argparse

def test_cli_module_is_argparse_over_the_api():
    tree = ast.parse((ROOT / "pid_advisor" / "__main__.py").read_text(encoding="utf-8"))
    imported: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module and n.module.split(".")[0] == "pid_advisor":
            imported |= {f"{n.module}.{a.name}" for a in n.names}
        elif isinstance(n, ast.Import):
            imported |= {a.name for a in n.names if a.name.split(".")[0] == "pid_advisor"}
    assert imported == {"pid_advisor.api", "pid_advisor.api.VEHICLE_CHOICES"}, imported            # 不直接碰分析器、DataFlashLog、paramfile
    assert main.__module__ == "pid_advisor.__main__" and api.VEHICLE_CHOICES == ("copter", "quadplane")


def test_cli_options_reach_the_api(logs, tmp_path, monkeypatch):
    """命令列旗標原樣(換成 API 的型別)交給 ``api.run_*``;``--vehicle`` 在讀 .BIN 的五個子指令都有。"""
    seen: dict[str, dict] = {}

    def spy(name):
        real = getattr(api, name)

        def f(*a, **k):
            seen[name] = {"args": a, "kw": k}
            return real(*a, **k)
        return f

    for name in ("run_inventory", "run_segments", "run_rate", "run_balance", "run_yaw", "run_params"):
        monkeypatch.setattr(api, name, spy(name))
    p = str(logs["qp"])
    assert main(["rate", p, "--modes", "qhover,qstabilize", "--t0", "5", "--t1", "50", "--max-lag", "0.7", "--vehicle", "quadplane", "--out", str(tmp_path / "r")]) == 0
    assert seen["run_rate"]["kw"] == {"modes": frozenset({"QHOVER", "QSTABILIZE"}), "t0": 5.0, "t1": 50.0, "max_lag_s": 0.7, "vehicle": "quadplane"}
    assert main(["balance", p, "--t0", "6", "--vehicle", "copter", "--out", str(tmp_path / "b")]) == 0
    assert seen["run_balance"]["kw"] == {"t0": 6.0, "t1": None, "vehicle": "copter"}
    assert main(["yaw", str(logs["yaw"]), "--modes", "QHOVER", "--out", str(tmp_path / "y")]) == 0
    assert seen["run_yaw"]["kw"] == {"modes": frozenset({"QHOVER"}), "t0": None, "t1": None, "vehicle": None}
    (tmp_path / "x.param").write_text("ATC_RAT_RLL_P,0.1" + chr(10), encoding="utf-8")
    assert main(["params", str(tmp_path / "x.param"), "--firmware", "copter-4.6.1", "--vehicle", "copter", "--out", str(tmp_path / "pm")]) == 0
    assert seen["run_params"]["kw"] == {"firmware": "copter-4.6.1", "against": None, "vehicle": "copter"}
    assert main(["segments", p, "--vehicle", "copter", "--out", str(tmp_path / "s")]) == 0
    assert seen["run_segments"]["kw"] == {"vehicle": "copter"}
    assert main(["inventory", p, "--firmware", "874611a", "--vehicle", "copter", "--out", str(tmp_path / "i")]) == 0
    assert seen["run_inventory"]["kw"] == {"firmware": "874611a", "vehicle": "copter"}
    assert json.loads((tmp_path / "s" / "segments.json").read_text(encoding="utf-8"))["vehicle"]["overridden"] is True


def test_cli_checks_the_output_directory_before_any_analysis(logs, tmp_path, monkeypatch):
    """輸出目錄不能用 → 在開 log 之前就以 SystemExit 結束(沒有任何分析被執行、沒有任何檔案)。"""
    raw = _raw_dir(tmp_path)
    ran: list[str] = []
    monkeypatch.setattr(api, "run_segments", lambda *a, **k: ran.append("x"))
    with pytest.raises(SystemExit, match="輸出目錄不可以是原始資料所在目錄"):
        main(["segments", str(raw / "f.BIN"), "--out", str(raw)])
    assert ran == [] and sorted(x.name for x in raw.iterdir()) == ["f.BIN"]


def test_help_says_pid_times_are_absolute_log_seconds(capsys):
    for cmd in ("rate", "balance", "yaw"):
        with pytest.raises(SystemExit):
            main([cmd, "--help"])
        out = capsys.readouterr().out
        assert "絕對 log 秒" in out and "--vehicle" in out


# ================================================================ 9. 能力表與穩定 id

def test_caps_table_shape_and_this_stages_values():
    assert set(api.CAPS) == set(V.KINDS)
    for kind, row in api.CAPS.items():
        assert set(row) == set(api.ANALYSES) and set(row.values()) <= set(api.LEVELS), kind
    qp, cop = api.CAPS["quadplane"], api.CAPS["copter"]
    assert all(qp[a] == "full" for a in api.ANALYSES if a != "tune") and qp["tune"] == "draft"
    assert [cop[a] for a in ("inventory", "segments")] == ["full", "full"]                                      # Stage 4 已機型感知
    assert [cop[a] for a in ("rate", "balance")] == ["prelim", "full"]                                           # Stage 7:機型感知的視窗 / PIDx / CTUN / hexa 幾何;rate 沒有真實階躍測試 → 初步
    assert [cop[a] for a in ("yaw", "params", "compare")] == ["prelim"] * 3                                    # Stage 8:參數名 / 配平 / 視窗 / 空中桿脈衝 / 名單 / 跨機型拒絕都機型感知;串級模型在多旋翼上未驗證、名單取自 log → 初步
    assert cop["tune"] == "full"                                                                                # 引擎 A 照舊
    for kind in (V.KIND_PLANE, V.KIND_HELI, V.KIND_UNKNOWN):
        assert api.CAPS[kind]["inventory"] == "full" and all(v == "na" for a, v in api.CAPS[kind].items() if a != "inventory")
    with pytest.raises(TypeError):
        api.CAPS["copter"]["rate"] = "full"                                                                     # 唯讀
    with pytest.raises(TypeError):
        api.CAPS["new"] = {}
    assert set(api.LOG_STAGES) < set(api.ANALYSES) and api.LOG_STAGES == ("inventory", "segments", "rate", "balance", "yaw")


FACTS = {
    V.KIND_COPTER: V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 2.0}),
    V.KIND_QUADPLANE: V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 1.0}),
    V.KIND_PLANE: V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 0.0}),
    V.KIND_HELI: V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 6.0}),
    V.KIND_UNKNOWN: V.LogFacts(),
}


@pytest.mark.parametrize("kind", V.KINDS)
def test_caps_tune_row_agrees_with_the_proposal_gate(kind):
    """``CAPS[kind]['tune']`` 與 ``proposal_gate`` 的政策表一致:多旋翼照舊(full)、QuadPlane 草案(draft)、其他不給(na)。"""
    prof = V.detect(FACTS[kind])
    assert prof.kind == kind
    g = PT.proposal_gate(prof, fw_verified=True, acknowledged=True)
    expect = "draft" if g.draft else ("full" if g.show_values else "na")
    assert api.CAPS[kind]["tune"] == expect and api.capability(prof, "tune") == expect and api.capability(kind, "inventory") == "full"


def test_capability_lookup_edges():
    assert api.capability("submarine", "rate") == "na"                                # 不認得的機型視同 unknown
    assert api.capability(V.detect(FACTS[V.KIND_COPTER]), "rate") == "prelim" and api.capability(V.detect(FACTS[V.KIND_COPTER]), "yaw") == "prelim"
    with pytest.raises(KeyError, match="未知的分析"):
        api.capability("copter", "nope")


def test_analysis_ids_cover_every_inventory_label():
    labels = set(inventory.ANALYSIS_NEEDS) | set(inventory.COPTER_ANALYSIS_NEEDS) | set(inventory.COPTER_NA)
    assert set(api.ANALYSIS_ID) == labels                                              # 不多不少(新增或改名一個標籤,這裡就紅)
    ids = {api.analysis_id(k) for k in labels}
    assert len(ids) == 12 and all(i.isidentifier() for i in ids)
    for qp_label in inventory.ANALYSIS_NEEDS:                                           # QuadPlane 與多旋翼的標籤不同、id 相同
        assert api.analysis_id(qp_label) in ids
    assert api.analysis_id("VTOL rate 追蹤（C）") == api.analysis_id("rate 追蹤（C）") == "rate"
    assert api.analysis_id("轉換（H）") == "transition"
    with pytest.raises(KeyError):
        api.analysis_id("不存在的分析")


def test_every_inventory_row_of_each_kind_maps_to_an_id(logs):
    for key in ("qp", "copter"):
        rows = api.run_inventory([logs[key]]).data["files"][0]["analyses"]
        ids = [api.analysis_id(label) for label in rows]
        assert len(ids) == len(set(ids)) == len(rows) and {"events", "rate", "pid", "transition"} <= set(ids)


# ================================================================ 10. 無頭:不印、不寫

def test_run_functions_print_nothing_and_write_nothing(logs, tmp_path, capsys, audit_guard):
    prm = tmp_path / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.12\n", encoding="utf-8")
    audit_guard.protect(*logs.values(), prm)
    audit_guard.track_writes = True
    capsys.readouterr()
    prods = [api.run_inventory([logs["qp"], prm]), api.run_params(prm, firmware="874611a"), api.run_segments(logs["qp"]), api.run_rate(logs["qp"]),
             api.run_balance(logs["qp"]), api.run_yaw(logs["yaw"])]
    prods.append(api.run_compare(prods[3].data, prods[3].data))
    run = api.analyze_all(logs["copter"])
    audit_guard.track_writes = False
    cap = capsys.readouterr()
    assert cap.out == "" and cap.err == ""
    assert audit_guard.written == [] and audit_guard.mutated == []                    # 沒有任何寫入(連暫存檔都沒有)
    assert [p.stem for p in prods] == ["inventory", "params", "segments", "rate", "balance", "yaw", "compare"] and run.ok
    assert all(p.md.startswith("#") for p in prods)


def test_api_source_has_no_print_and_no_gui_or_plot_imports():
    tree = ast.parse((ROOT / "pid_advisor" / "api.py").read_text(encoding="utf-8"))
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"]
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods.add(n.module.split(".")[0])
    assert not (mods & {"PyQt6", "matplotlib", "ui", "cli", "main", "sys"}), mods
    assert {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("core")} == {"core.vehicle"}      # 只從 core.vehicle 匯入(Stage 8:未新增 core 其他模組)


# ================================================================ 11. 預算(量測在 G-BUDGET;這裡釘住門檻本身)

def test_flow_budgets_match_the_plan():
    from tests.tools import reader_budget
    rows = {name: (max_s, max_mb) for name, _key, _args, max_s, max_mb in reader_budget.BUDGETS}
    assert rows["hero_flow"][0] == 1.5 and rows["copter124_flow"][0] == 14.0                    # 計畫 Stage 5:Hero <= 1.5 s、log 124 <= 14 s
    assert rows["copter121_flow"] == (45.0, 4000)                                               # log 121 一次開檔全流程 <= 45 s、峰值 <= 4.0 GB
    assert rows["copter124_flow"][1] <= 1500 and rows["hero_flow"][1] <= 300
    assert all(args[0] == "flow" for name, _key, args, _s, _m in reader_budget.BUDGETS if name.endswith("_flow"))
    # 計畫 Stage 7:Hero rate+balance <= 1.5 s(相加);log 124 的 rate 與 balance 各 <= 6 s(wall_s 取較大者)
    assert rows["hero_rate_balance"] == (1.5, 300) and rows["copter124_rate_balance"] == (6.0, 1500)
    assert all(args[0] == "ratebal" for name, _key, args, _s, _m in reader_budget.BUDGETS if name.endswith("_rate_balance"))


# ---------------------------------------------------------------- 批次 2 審查補強:輸出目錄守衛的兩個繞過

def test_check_output_dir_single_path_input_is_not_iterated_as_characters(tmp_path):
    """傳單一路徑(字串或 Path)而不是清單:不能被當成字元的可迭代物件而讓「輸出不可是輸入所在目錄」的比對靜默失效。"""
    src_dir = tmp_path / "in"
    src_dir.mkdir()
    src = src_dir / "a.bin"
    src.write_bytes(b"x")
    for single in (str(src), src):
        with pytest.raises(ValueError, match="原始資料所在目錄"):
            api.check_output_dir(single, src_dir)
    api.check_output_dir(str(src), tmp_path / "elsewhere")             # 別的目錄照常放行


@pytest.mark.skipif(os.name != "nt", reason="extended-length 前綴只有 Windows 有")
def test_check_output_dir_extended_length_prefix_is_not_a_bypass(tmp_path):
    """同一個目錄用 extended-length 前綴換個寫法,也要被擋(Path.resolve() 不會去掉前綴)。"""
    bs = chr(92)
    src_dir = tmp_path / "in"
    src_dir.mkdir()
    src = src_dir / "a.bin"
    src.write_bytes(b"x")
    ext = Path(bs * 2 + "?" + bs + str(src_dir))
    with pytest.raises(ValueError, match="原始資料所在目錄"):
        api.check_output_dir([src], ext)
    with pytest.raises(ValueError, match="原始資料所在目錄"):
        api.check_output_dir(str(src), ext)
