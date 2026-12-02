"""「PID 調參」分頁(``ui/pid/*``、``ui/jobs.py``,整合計畫第 5 節與 Stage 6)的測試(offscreen Qt,pytest)。

* **BackgroundJob**:世代、鍵、取消只在階段之間生效、過期世代的訊號被丟棄、單飛、停止執行緒;
* **背景工作 ``ui.pid.worker``**(不含 Qt):階段順序、取消、模擬資料、不支援機型、一個索引只包一次;
* **面板**:每頁沒有 log 時有佔位文字;QuadPlane / 多旋翼 / 模擬資料各顯示正確的機型 chip;分頁沒開不啟動、第一次顯示才啟動、換 log 取消並作廢、關閉視窗停止執行緒;
  ``LogIndex.open`` 在載入 + PID 分析後計數仍為 1;時間軸 ``set_time`` 每次 < 15 ms;範圍選擇器經 ``windowRequested`` 驅動主視窗;
* **事件甘特圖**:單擊發出**絕對 log 秒**(Hero 相對 211.2 s ↔ 絕對 273.4 s;log 124 的 ``t_base`` 8.159 s)、雙擊區塊發出 ``windowRequested(t0, t1)``、
  模式名稱取自機型 profile 的表(Copter 絕不出現 Plane 的名稱)、解鎖車道取自 ``LogData.segments``、空車道隱藏、地面異常畫空心;
* **盤點頁**:12 個能力磚(穩定 id)、速率圖的需求線與引擎 A 的門檻一致;
* **主視窗整合**:15 個分頁(含光流校準)、``tabText(1) == 'PID 調參'``、``p_tune`` 是別名;QuadPlane 出現草案橫幅且 ``.param`` 匯出在勾選確認前停用;多旋翼模擬的 ``p_high`` 照舊產生
  ``ATC_RAT_RLL_P`` 下調建議且 ``.param`` 可匯出;
* **真實 log(缺檔就略過)**:Hero、log 124(兩次飛行)、地面 log 117(從未解鎖:誠實的不適用頁,不能崩潰)、log 124 上 J1 期間 GUI 執行緒的最長停頓(記錄數字)。

合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import dataclasses
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QEventLoop, QPoint, Qt, QTimer  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from core import fakebin, logio, sim_tuning  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core import vehicle as V  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.pid_summary import build_summary  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui import tuning as tui  # noqa: E402
from ui.jobs import BackgroundJob, JobCancelled  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402

AMBER_RGB = "rgba({},{},{}".format(*(int(theme.S_WARN[i:i + 2], 16) for i in (1, 3, 5)))   # 琥珀色 chip 的前綴(跟著 theme.S_WARN)
from ui.pid.pages import events as ev_page  # noqa: E402
from ui.pid.pages import inventory as inv_page  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.style import STATUS_DONE  # noqa: E402
from ui.pid.session import (CORE_STAGES, STAGE_INVENTORY, STAGE_PROFILE, STAGE_SEGMENTS, CoreStage, InventoryModel,  # noqa: E402
                            PidSession, RateRow, Tile)

ROOT = Path(__file__).resolve().parents[1]
HERO_T_BASE = 62.19          # 計畫第 5 節:Hero 的 t_base(顯示零點)
L124_T_BASE = 8.159          # log 124


# ================================================================ 工具

def pump(ms: int = 60) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait_until(pred, timeout_ms: int = 60000) -> bool:
    waited = 0
    while waited < timeout_ms:
        if pred():
            return True
        pump(20)
        waited += 20
    return False


def logdata_of(path: Path) -> LogData:
    """合成 .bin(沒有位置訊息,``logio.load_bin`` 會拒絕)→ GUI 用的 LogData:共用索引 + ARM 事件 + 一條只提供 ``t_base`` 的假位置來源。"""
    ix = LogIndex.open_dataflash(path)
    rate_t = ix.raw_table("RATE")["t"]
    arm = ix.raw_table("ARM")
    events = [LogEvent(float(t), EV_ARM if int(s) else EV_DISARM) for t, s in zip(arm["t"], arm["ArmState"], strict=True)] if arm is not None else []
    src = TrajSource("VISP", KIND_NED, np.array([float(rate_t[0]) - 2.0, float(rate_t[-1]) + 3.0]), ned=np.zeros((2, 3)))      # 整份 log 比 ARM 段略長(兩者不重合)
    return LogData(sources={"VISP": src}, path=str(path), events=events, index=ix)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    """合成 QuadPlane(dfsynth)與多旋翼(dfsynth,hexa X / ArduCopter 4.6.1)的 LogData。"""
    d = tmp_path_factory.mktemp("pid_tab")
    return {"qp": logdata_of(dfsynth.make_flight(d / "qp.BIN")), "copter": logdata_of(dfsynth.make_copter_flight(d / "copter.BIN"))}


@pytest.fixture(scope="module")
def sim_p_high(tmp_path_factory):
    """多旋翼模擬(``core.sim_tuning`` 的 p_high):記憶體表格版與 fakebin 寫成 .bin 再載入的版本。"""
    ld, _info = sim_tuning.make_tuning_sim("p_high", fast_log=True, pid_log=True)
    p = tmp_path_factory.mktemp("sim_bin") / "sim.bin"
    fakebin.write_logdata_to_bin(ld, str(p))
    return {"tables": ld, "bin": logio.load_bin(str(p))}


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture(scope="module")
def ld124():
    return logio.load_bin(str(real_logs.require("124")))


@pytest.fixture
def make_panel(qapp):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = "events") -> PidPanel:
        p = PidPanel()
        if inner == "events":
            p.tabs.setCurrentWidget(p.page_events)  # D1:摘要是預設頁;舊測試先切到事件頁,原本的『頁面沒開就不啟動』才成立
        p.resize(1300, 800)
        if show:
            p.show()
            pump(40)
        made.append(p)
        return p

    yield make
    for p in made:
        p.shutdown()
        p.close()
    pump(60)                  # 先讓 ui/tuning.py 的 QTimer.singleShot(0, …)(表格列高)在元件還活著時跑完;刪掉元件之後才到的計時器會讓 PyQt6 直接中止程式
    for p in made:
        p.deleteLater()
    pump(40)


def run_j1(panel: PidPanel, ld: LogData, timeout_ms: int = 60000) -> None:
    """面板(必須已顯示)載入 log 並等 J1 啟動、結束;失敗(逾時 / 例外)就讓測試失敗。"""
    n = panel.job_core.started
    panel.set_logdata(ld)
    assert panel.isVisible()
    assert wait_until(lambda: panel.job_core.started > n, 5000), "分頁顯示著,換 log 之後 J1 應該啟動"
    assert wait_until(lambda: not panel.job_core.active, timeout_ms), "J1 逾時"
    assert panel.last_error == "", panel.last_error
    pump(60)


def flush(panel: PidPanel) -> None:
    for page in (panel.page_events.gantt, panel.page_inventory.plot):
        page.flush_draw()


# ================================================================ 1. BackgroundJob

def test_job_runs_in_a_thread_and_reports_partial_then_done(qapp):
    job = BackgroundJob("t")
    seen = []
    job.partial.connect(lambda g, n, s, p: seen.append(("partial", s, p, threading.current_thread() is threading.main_thread())))
    job.done.connect(lambda g, n, r: seen.append(("done", r)))
    job.progress.connect(lambda g, n, s, d, t: seen.append(("progress", s, d, t)))
    main = threading.get_ident()
    where = []

    def fn(ctx):
        where.append(threading.get_ident())
        ctx.progress("a", 0, 2)
        ctx.partial("a", 1)
        ctx.partial("b", 2)
        return "ok"

    assert job.start("k", fn) is True and job.started == 1
    assert wait_until(lambda: not job.active, 5000)
    pump(30)
    assert where and where[0] != main                                            # 不在 GUI 執行緒
    assert [s for s in seen if s[0] == "partial"] == [("partial", "a", 1, True), ("partial", "b", 2, True)]       # 訊號在 GUI 執行緒送達,順序不變
    assert ("done", "ok") in seen and ("progress", "a", 0, 2) in seen
    job.stop()


def test_job_same_key_does_not_restart_unless_forced(qapp):
    job = BackgroundJob("t")
    n = []
    assert job.start("k", lambda ctx: n.append(1)) is True
    assert wait_until(lambda: not job.active, 5000)
    assert job.start("k", lambda ctx: n.append(2)) is False                      # 同一個鍵:不重做
    assert job.start("k", lambda ctx: n.append(3), force=True) is True            # 強制:重做
    assert wait_until(lambda: not job.active, 5000)
    assert job.start("other", lambda ctx: n.append(4)) is True
    assert wait_until(lambda: not job.is_alive(), 5000)
    assert n == [1, 3, 4] and job.started == 3
    job.invalidate()
    assert job.start("k", lambda ctx: None) is True                              # invalidate 之後同一個鍵可以再開始
    job.stop()


def test_job_stale_generation_results_are_dropped(qapp):
    """世代過期(換 log):舊工作在被取消之後才送來的部分結果與完成訊號一律丟棄,公開訊號只帶目前世代。"""
    job = BackgroundJob("t")
    got = []
    job.partial.connect(lambda g, n, s, p: got.append(("partial", g, p)))
    job.done.connect(lambda g, n, r: got.append(("done", g, r)))
    gate, entered = threading.Event(), threading.Event()

    def slow(ctx):
        entered.set()
        gate.wait(10)
        ctx.partial("late", "stale-partial")        # 已經被取消:partial 照送(不檢查),但世代過期
        ctx.check()                                 # 階段交界:取消旗標被設 → JobCancelled
        return "stale-done"

    job.start("old", slow)
    assert entered.wait(5)
    g_old = job.generation
    job.start("new", lambda ctx: (ctx.partial("p", "fresh"), "fresh-done")[1])        # 新世代(單飛:等舊的結束)
    assert job.generation == g_old + 1
    gate.set()
    assert wait_until(lambda: not job.active, 10000)
    pump(60)
    assert got == [("partial", job.generation, "fresh"), ("done", job.generation, "fresh-done")], got
    assert job.dropped >= 1                                                      # 舊世代的 partial 被丟了
    # 直接模擬過期的原始訊號(世代 = 舊的)
    n = job.dropped
    job._raw_done.emit(g_old, "t", "zombie")
    pump(30)
    assert job.dropped == n + 1 and not any(x[2] == "zombie" for x in got)
    job.stop()


def test_job_cancel_takes_effect_between_stages_and_cancelled_job_is_silent(qapp):
    job = BackgroundJob("t")
    out = []
    job.done.connect(lambda g, n, r: out.append(("done", r)))
    job.failed.connect(lambda g, n, m: out.append(("failed", m)))
    stage1_done, proceed = threading.Event(), threading.Event()
    ran = []

    def fn(ctx):
        ran.append(1)
        stage1_done.set()
        proceed.wait(10)
        ctx.check()                                  # 階段交界:已被取消 → JobCancelled(BaseException)
        ran.append(2)                                # 取消後不會再往下做
        return "x"

    job.start("k", fn)
    assert stage1_done.wait(5)
    job.invalidate()
    proceed.set()
    assert wait_until(lambda: not job.is_alive(), 5000)
    pump(60)
    assert ran == [1] and out == [], out             # 沒有 done、也沒有 failed
    assert issubclass(JobCancelled, BaseException) and not issubclass(JobCancelled, Exception)


def test_job_failure_is_reported_and_stop_ends_the_thread(qapp):
    job = BackgroundJob("t")
    failed = []
    job.failed.connect(lambda g, n, m: failed.append(m))

    def boom(ctx):
        raise ValueError("壞掉了")

    job.start("k", boom)
    assert wait_until(lambda: failed, 5000)
    assert failed[0].splitlines()[0] == "ValueError: 壞掉了" and "Traceback" in failed[0]

    job2 = BackgroundJob("t2")

    def loop(ctx):
        while True:
            ctx.check()
            time.sleep(0.01)

    job2.start("k", loop)
    assert wait_until(job2.is_alive, 2000)
    job2.stop(timeout=3.0)
    assert not job2.is_alive()                       # 關閉視窗:取消 + 限時等待


def test_job_is_single_flight(qapp):
    """新世代等舊執行緒結束才開始跑(不會同時對同一份 log 跑兩套分析)。"""
    job = BackgroundJob("t")
    live, peak = [0], [0]
    lock = threading.Lock()
    gate = threading.Event()

    def fn(ctx):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        gate.wait(5)
        with lock:
            live[0] -= 1

    job.start("a", fn)
    job.start("b", fn)
    time.sleep(0.2)
    gate.set()
    assert wait_until(lambda: not job.is_alive(), 5000)
    assert peak[0] == 1
    job.stop()


# ================================================================ 2. 背景工作函式(不含 Qt)

class FakeCtx:
    """測試用的 ctx:記錄 partial / progress;``cancel_after`` 個階段之後 ``check()`` 丟 JobCancelled。"""

    def __init__(self, cancel_after: int | None = None):
        self.parts: list[tuple[str, CoreStage]] = []
        self.progress_log: list[tuple[str, int, int]] = []
        self.cancel_after = cancel_after

    def check(self):
        if self.cancel_after is not None and len(self.parts) >= self.cancel_after:
            raise JobCancelled("fake")

    def partial(self, stage, payload):
        self.parts.append((stage, payload))

    def progress(self, stage, done=0, total=0):
        self.progress_log.append((stage, done, total))


def test_worker_stages_for_quadplane_and_copter(synth):
    for key, kind in (("qp", "quadplane"), ("copter", "copter")):
        ld = synth[key]
        ctx = FakeCtx()
        timings = worker.run_core(ld.index, ld.path, ctx)
        assert [s for s, _ in ctx.parts] == list(CORE_STAGES) and set(timings) == set(CORE_STAGES)
        assert ctx.progress_log[0] == (STAGE_PROFILE, 0, 3) and ctx.progress_log[-1][0] == "done"
        prof = ctx.parts[0][1].value.profile
        assert prof.kind == kind
        inv = ctx.parts[1][1].value
        assert isinstance(inv, InventoryModel) and len(inv.tiles) == 12
        seg = ctx.parts[2][1].value
        assert {"segments", "limitations", "vehicle"} <= set(seg) and seg["vehicle"]["kind"] == kind


def test_worker_cancel_only_between_stages(synth):
    ld = synth["qp"]
    ctx = FakeCtx(cancel_after=1)
    with pytest.raises(JobCancelled):
        worker.run_core(ld.index, ld.path, ctx)
    assert [s for s, _ in ctx.parts] == [STAGE_PROFILE]            # 機型階段完成後才檢查取消:盤點與事件沒有開始


def test_worker_shares_the_open_index_and_never_reopens(synth, monkeypatch):
    """GUI 載入時開好的 LogIndex 就是分析用的那一份:worker 只包它(DataFlashLog.from_index),不呼叫 LogIndex.open / open_dataflash。"""
    ld = synth["copter"]
    opens = []
    real = LogIndex.open.__func__

    def counting(cls, *a, **k):
        opens.append(a)
        return real(cls, *a, **k)

    monkeypatch.setattr(LogIndex, "open", classmethod(counting))
    ctx = FakeCtx()
    worker.run_core(ld.index, ld.path, ctx)
    assert opens == []
    info = ctx.parts[0][1].value
    assert info.log._ix() is ld.index and info.log.sha256 == ld.index.sha256()


def test_worker_unsupported_vehicle_has_na_tiles_and_no_segments(synth):
    ld = synth["qp"]
    ctx = FakeCtx()
    worker.run_core(ld.index, ld.path, ctx, vehicle="plane")
    info = ctx.parts[0][1].value
    assert info.profile.kind == "plane" and info.profile.overridden and not info.profile.supported
    inv = ctx.parts[1][1].value
    assert {t.status for t in inv.tiles} == {"na"} and len(inv.tiles) == 12 and all(t.note == info.profile.reason for t in inv.tiles)
    seg = ctx.parts[2][1]
    assert seg.value is None and seg.note == info.profile.reason           # 事件切段 = 不適用(CAPS['plane']['segments'] == 'na'),附原因


def test_worker_simulated_index_only_detects_the_vehicle(sim_p_high):
    ld = sim_p_high["tables"]
    assert not ld.index.is_bin_backed
    ctx = FakeCtx()
    worker.run_core(ld.index, ld.path, ctx)
    stages = dict(ctx.parts)
    info = stages[STAGE_PROFILE].value
    assert info.simulated and info.log is None and info.profile.kind == "copter"
    for st in (STAGE_INVENTORY, STAGE_SEGMENTS):
        assert stages[st].value is None and stages[st].note == worker.NOTE_SIMULATED


def test_worker_stage_error_is_isolated(synth, monkeypatch):
    """盤點失敗(例:損毀的 FMT)只記在盤點那一階段,事件切段照做。"""
    ld = synth["qp"]
    monkeypatch.setattr(worker, "inventory_model", lambda info: (_ for _ in ()).throw(ValueError("FMT 壞了")))
    ctx = FakeCtx()
    worker.run_core(ld.index, ld.path, ctx)
    d = dict(ctx.parts)
    assert d[STAGE_INVENTORY].error == "ValueError: FMT 壞了" and d[STAGE_INVENTORY].value is None
    assert d[STAGE_SEGMENTS].ok


# ================================================================ 3. 面板:佔位、機型 chip、惰性啟動

def test_every_page_has_placeholder_text_without_a_log(make_panel):
    p = make_panel(inner=None)
    assert p.session is None and not p.header.cmb_range.isEnabled() and not p.header.btn_reanalyze.isEnabled()
    assert p.page_events.placeholder_text and p.page_inventory.placeholder_text
    assert p.page_events.model is None and p.page_inventory.model is None
    assert p.tuning.lbl_msg.text()                                          # 調參頁:既有的『載入 log 後分析』
    for page in (p.page_events.gantt, p.page_inventory.plot):
        page.flush_draw()
        assert page.fig.axes and any(t.get_text() for ax in page.fig.axes for t in ax.texts)      # 圖面上真的有佔位文字,不是空白軸
    p.set_logdata(None)
    assert p.job_core.started == 0 and p.header.chip_vehicle is None
    assert p.tabs.count() == 12 and p.tabs.currentWidget() is p.page_board                     # 看板(預設,改版計畫 2)| 摘要 | 判讀 | 事件 | 盤點 | 調參 | 追蹤 | 馬達 | Yaw | 參數 | 比較 | 報告
    assert p.page_advice.placeholder_text and p.page_advice.state is None and p.page_advice.model is None        # 判讀頁(緊接在摘要之後)沒有 log 也有佔位文字
    for page in p.evidence_pages.values():                                                       # 證據頁(追蹤 / 馬達 / Yaw)沒有 log 也有佔位文字(細節見 test_pid_pages_ui)
        assert page.placeholder_text and page.state is None
        for f in page.figures():
            f.flush_draw()
            assert len(f.fig.axes) == 1


def test_vehicle_chips_for_quadplane_copter_and_simulated(make_panel, synth, sim_p_high):
    p = make_panel()
    run_j1(p, synth["copter"])
    assert p.header.chip_vehicle.text() == "多旋翼 hexa X · ArduCopter 4.6.1"
    assert p.profile_info.profile.kind == "copter" and p.profile_info.profile.confidence == "high"
    tip = p.header.chip_vehicle.toolTip()
    assert "信心" in tip and "VER: ArduCopter V4.6.1" in tip                      # tooltip = profile.evidence + 信心
    assert AMBER_RGB not in p.header.chip_vehicle.styleSheet()           # 信心高 → 中性色
    assert p.header.chip_fw.text() == "韌體未查證" and AMBER_RGB in p.header.chip_fw.styleSheet()     # 韌體:只有標籤(琥珀色)
    assert p.header.chip_sim is None
    run_j1(p, synth["qp"])
    assert p.header.chip_vehicle.text() == "QuadPlane quad X · ArduPlane 4.8.0" or p.header.chip_vehicle.text().startswith("QuadPlane quad X")
    assert p.profile_info.profile.kind == "quadplane"
    run_j1(p, sim_p_high["bin"])
    assert p.header.chip_vehicle.text() == "多旋翼 quad X"
    run_j1(p, sim_p_high["tables"])                                              # 記憶體表格:模擬資料
    assert p.header.chip_sim is not None and p.header.chip_sim.text() == "模擬資料" and p.header.chip_fw is None
    assert p.header.chip_vehicle.text() == "多旋翼 quad X"
    assert p.page_events.placeholder_text.startswith("—  不適用") and "只有『調參』頁可用" in p.page_events.placeholder_text
    assert p.page_inventory.state == PT.STATUS_NA


def test_low_confidence_vehicle_chip_is_amber(make_panel, synth):
    """信心不是『高』或機型不支援 → 琥珀色。"""
    p = make_panel()
    p.set_vehicle_override("plane")
    run_j1(p, synth["qp"])
    chip = p.header.chip_vehicle
    assert "固定翼" in chip.text() and AMBER_RGB in chip.styleSheet() and "不支援" in chip.toolTip()
    assert "手動改判" in chip.toolTip()
    p.set_vehicle_override(None)
    assert wait_until(lambda: not p.job_core.active, 30000)
    assert p.profile_info.profile.kind == "quadplane" and not p.profile_info.profile.overridden
    with pytest.raises(ValueError):
        p.set_vehicle_override("blimp")


def test_logdata_without_an_index_shows_na_and_starts_nothing(make_panel):
    p = make_panel()
    ld = LogData(sources={"VISP": TrajSource("VISP", KIND_NED, np.array([1.0, 9.0]), ned=np.zeros((2, 3)))}, path="(只有位置)")
    p.set_logdata(ld)
    pump(120)
    assert p.job_core.started == 0 and p.session.simulated
    for page in (p.page_events, p.page_inventory):
        assert page.state == PT.STATUS_NA and "沒有 log 欄位" in page.placeholder_text
    assert p.header.chip_vehicle is None


def test_disabled_tooltips_never_send_the_user_to_pages_that_cannot_run(make_panel, sim_p_high):
    """停用的〔設為「修改前」〕(header 與比較頁)、摘要圖、各分析、合併報告:模擬資料(只有引擎 A)永遠做不出 rate、摘要卡與分析器產物——
    tooltip 寫模擬資料的原因,不叫使用者『先開…』『切到…』頁;只有位置來源(沒有索引)的資料同樣寫『沒有 log 欄位』。"""
    p = make_panel(inner=None)
    run_j1(p, sim_p_high["tables"])
    pump(150)
    h = p.header
    assert p.session.simulated and p.tabs.currentWidget() is p.tuning
    assert not h.btn_before.isEnabled() and not h.act_card_png.isEnabled() and not h.act_products.isEnabled() and not h.act_report_md.isEnabled()

    def tips():
        return {"header 修改前": h.btn_before.toolTip(), "比較頁 修改前": p.page_compare.btn_before.toolTip(), "摘要圖": h.act_card_png.toolTip(),
                "各分析": h.act_products.toolTip(), "合併報告": h.act_report_md.toolTip()}

    for name, t in tips().items():
        assert "模擬資料" in t and "先開" not in t and "切到" not in t, (name, t)
    ld = LogData(sources={"VISP": TrajSource("VISP", KIND_NED, np.array([1.0, 9.0]), ned=np.zeros((2, 3)))}, path="(只有位置)")
    p.set_logdata(ld)
    pump(150)
    assert p.session.index is None
    for name, t in tips().items():
        assert panel_mod.NOTE_NO_INDEX in t and "先開" not in t and "切到" not in t, (name, t)


def test_failed_inventory_stage_reaches_the_summary_card_like_the_cli(make_panel, synth, monkeypatch):
    """J1 的盤點階段失敗、事件切段照做(``test_worker_stage_error_is_isolated``):摘要卡拿到與 CLI ``pid card``(``failed=run.errors``)同樣的
    ``failed``(含 inventory)→ 結論 fail『分析失敗:盤點』;不是沒有盤點產物就把缺資料的列當成『0 段』而給出正常的結論。"""
    monkeypatch.setattr(worker, "inventory_model", lambda info: (_ for _ in ()).throw(ValueError("FMT 壞了")))
    p = make_panel(inner=None)                                                  # 摘要頁:鏈跑完
    run_j1(p, synth["qp"])
    st = p._inv_stage
    assert st is not None and st.error == "ValueError: FMT 壞了" and p._inventory is None and p._seg is not None
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in ("rate", "balance", "yaw"))
                      and not any(j.active for j in p.job_ev.values()), 90000)
    pump(200)
    m = p.summary_model()
    assert m is not None and m.verdict == PT.STATUS_FAIL and m.headline == "分析失敗:盤點"
    prods = {k: d for k, (d, _md) in p.products().items() if k in panel_mod.LOG_STEMS}
    assert "inventory" not in prods
    notes = {k: e.note for k, e in p._evidence.items() if e.data is None and e.note}
    assert m == build_summary(prods, (), p.profile_info.profile, p.session.t_base, failed={**p._ev_failed, "inventory": st.error}, notes=notes)
    assert p.missing_kinds()["inventory"] == "失敗:ValueError: FMT 壞了"
    chip = p.header.chip_verdict
    assert chip is not None and "分析失敗" in chip.text() and chip.toolTip() == m.headline


def test_header_verdict_does_not_say_analysing_for_evidence_never_started(make_panel, synth, monkeypatch):
    """J1 之前就切到追蹤頁:只有 rate 跑;rate 結束後 balance / yaw 沒有啟動(鏈只在摘要 / 報告頁顯示時才走)——header 的結論 chip 不能寫『分析中』
    (忙碌條也收起了),寫中性的 —『未執行』(tooltip 列出哪幾個);卡片的模型不變。切到摘要頁 → balance / yaw 啟動,跑的時候 chip 是摘要卡自己的結論,
    跑完 = 摘要卡的大標。"""
    real_build = panel_mod.build_summary
    as_ok = {"on": False}

    def build(*a, **kw):                    # 讓『沒有旗標』那一支也被測到(合成 log 只跑 rate 時,事件切段的列已經旗標了『注意』)
        mm = real_build(*a, **kw)
        return dataclasses.replace(mm, verdict=PT.STATUS_OK, verdict_text="分析中" if mm.pending else "未見旗標") if as_ok["on"] else mm

    monkeypatch.setattr(panel_mod, "build_summary", build)
    p = make_panel(inner=None)
    p.tabs.setCurrentWidget(p.page_tracking)
    run_j1(p, synth["qp"])
    assert wait_until(lambda: ("rate" in p._evidence or "rate" in p._ev_failed) and not p.job_ev["rate"].active, 60000)
    pump(200)
    m = p.summary_model()
    assert m is not None and set(m.pending) == {"balance", "yaw"}
    assert p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0 and not p.header.lbl_busy.isVisible()
    chip = p.header.chip_verdict
    assert chip is not None and "分析中" not in chip.text() and "分析中" not in chip.toolTip(), chip.text()
    assert "馬達" in chip.toolTip() and "Yaw" in chip.toolTip()
    if m.verdict in (PT.STATUS_FAIL, PT.STATUS_BAD, PT.STATUS_WARN):             # 已經旗標的結論照常顯示(缺的分析改變不了它),tooltip 另外列出還沒跑的
        assert chip.text().endswith(m.verdict_text) and chip.toolTip().startswith(m.headline) and "未執行" in chip.toolTip()
    as_ok["on"] = True                                                          # 沒有旗標:不能寫『分析中』,也不能寫缺了分析才推得出的『未見旗標』
    p._build_summary_now()
    m = p.summary_model()
    assert m.verdict == PT.STATUS_OK and set(m.pending) == {"balance", "yaw"}
    chip = p.header.chip_verdict
    assert chip is not None and chip.text() == "— 未執行", chip.text()
    assert "馬達" in chip.toolTip() and "Yaw" in chip.toolTip() and "分析中" not in chip.toolTip()
    assert AMBER_RGB not in chip.styleSheet()                            # 中性(不是琥珀色的『注意』)
    as_ok["on"] = False
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    try:
        p.tabs.setCurrentWidget(p.page_summary)
        assert wait_until(lambda: p.job_ev["balance"].started == 1 and p.job_ev["yaw"].started == 1, 5000)
        pump(150)
        m = p.summary_model()
        chip = p.header.chip_verdict
        assert chip is not None and "未執行" not in chip.text() and chip.text().endswith(m.verdict_text) and chip.toolTip() == m.headline
        if m.verdict == PT.STATUS_OK:
            assert chip.text() == "● 分析中"                                     # 真的在跑:『分析中』
    finally:
        gate.set()
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in ("balance", "yaw")) and not any(j.active for j in p.job_ev.values()), 60000)
    pump(200)
    m = p.summary_model()
    assert not m.pending and p.header.chip_verdict.toolTip() == m.headline and "未執行" not in p.header.chip_verdict.text()


@pytest.mark.parametrize("broken", ["rate", "inventory"])
def test_header_verdict_keeps_a_failure_when_other_evidence_never_started(make_panel, synth, monkeypatch, broken):
    """審查後的回歸:追蹤頁上 rate 失敗(或盤點階段失敗),balance / yaw 從沒啟動——失敗是確定的結論(缺的分析改變不了它),
    header 的 chip 仍寫『分析失敗』、tooltip 以摘要卡的大標開頭並列出還沒跑的分析,不被中性的『未執行』蓋掉。"""
    if broken == "rate":
        real = worker.run_evidence

        def boom(kind, info, seg, ctx, **kw):
            if kind == "rate":
                raise ValueError("rate 壞了")
            return real(kind, info, seg, ctx, **kw)

        monkeypatch.setattr(worker, "run_evidence", boom)
    else:
        monkeypatch.setattr(worker, "inventory_model", lambda info: (_ for _ in ()).throw(ValueError("FMT 壞了")))
    p = make_panel(inner=None)
    p.tabs.setCurrentWidget(p.page_tracking)
    p.set_logdata(synth["qp"])                                                  # rate 失敗會寫 last_error,所以不用 run_j1(它要求沒有錯誤)
    assert wait_until(lambda: p.job_core.started >= 1 and not p.job_core.active, 60000)
    assert wait_until(lambda: ("rate" in p._evidence or "rate" in p._ev_failed) and not p.job_ev["rate"].active, 60000)
    pump(200)
    m = p.summary_model()
    assert m is not None and m.verdict == PT.STATUS_FAIL and set(m.pending) == {"balance", "yaw"}
    assert m.headline == ("分析失敗:追蹤" if broken == "rate" else "分析失敗:盤點")
    assert p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0
    chip = p.header.chip_verdict
    assert chip is not None and "分析失敗" in chip.text() and "未執行" not in chip.text(), chip.text()
    assert chip.toolTip().startswith(m.headline) and "馬達" in chip.toolTip() and "Yaw" in chip.toolTip()


def test_hidden_tab_starts_nothing_and_first_show_starts_once(make_panel, synth):
    p = make_panel(show=False)
    p.set_logdata(synth["qp"])
    assert p.activate() is False                                    # 藏著:連明確呼叫也不啟動
    pump(100)
    assert p.job_core.started == 0 and not p.job_core.active
    assert p.page_events.placeholder_text == "切到這個分頁時開始分析"
    p.show()
    assert wait_until(lambda: p.job_core.started == 1, 2000)
    assert wait_until(lambda: not p.job_core.active, 30000)
    assert p.page_events.model is not None and p.page_inventory.model is not None
    p.hide()
    p.show()
    p.activate()
    assert p.job_core.started == 1                                  # 同一份 log 只做一次
    # 藏著時換 log:作廢舊結果、不啟動;重新顯示才啟動
    p.hide()
    p.set_logdata(synth["copter"])
    pump(60)
    assert p.job_core.started == 1 and p.page_events.model is None and p.header.chip_vehicle is None
    p.show()
    assert wait_until(lambda: p.job_core.started == 2, 2000) and wait_until(lambda: not p.job_core.active, 30000)
    assert p.profile_info.profile.kind == "copter"


def test_changing_the_log_cancels_and_drops_the_old_results(make_panel, synth, monkeypatch):
    """J1 還沒回來就換 log:舊的結果(即使晚到)不會畫出來;新的照常畫。"""
    gate, entered = threading.Event(), threading.Event()
    real = worker.run_core

    def slow(index, path, ctx, *, vehicle=None):
        if "qp" in str(path):
            entered.set()
            gate.wait(10)
            ctx.partial(STAGE_PROFILE, CoreStage(STAGE_PROFILE, error="舊 log 的過期結果"))      # 取消後才送:世代過期
            ctx.check()
        return real(index, path, ctx, vehicle=vehicle)

    monkeypatch.setattr(worker, "run_core", slow)
    p = make_panel()
    p.set_logdata(synth["qp"])
    assert wait_until(entered.is_set, 10000) and p.job_core.active
    p.set_logdata(synth["copter"])                                  # 換 log:世代 +1、取消旗標設起來
    gate.set()
    assert wait_until(lambda: p.page_events.model is not None and not p.job_core.active, 30000)         # 新 log 的 J1(在下一輪事件啟動)完成
    pump(100)
    assert p.profile_info.profile.kind == "copter" and p.header.chip_vehicle.text().startswith("多旋翼")
    assert p.job_core.dropped >= 1 and p.last_error == ""


def test_busy_bar_and_stage_text(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.run_core

    def slow(index, path, ctx, *, vehicle=None):
        ctx.progress(STAGE_INVENTORY, 1, 3)
        gate.wait(10)
        return real(index, path, ctx, vehicle=vehicle)

    monkeypatch.setattr(worker, "run_core", slow)
    p = make_panel()
    p.set_logdata(synth["qp"])
    assert wait_until(lambda: "盤點" in p.header.lbl_busy.text(), 5000)
    assert p.header.lbl_busy.isVisible() and p.header.bar.isVisible() and p.header.lbl_busy.text() == "分析中 2/3 盤點"
    gate.set()
    assert wait_until(lambda: not p.job_core.active, 30000)
    pump(60)
    assert not p.header.lbl_busy.isVisible() and not p.header.bar.isVisible()


def test_close_stops_the_worker_thread(make_panel, synth, monkeypatch):
    def forever(index, path, ctx, *, vehicle=None):
        while True:
            ctx.check()
            time.sleep(0.01)

    monkeypatch.setattr(worker, "run_core", forever)
    p = make_panel()
    p.set_logdata(synth["qp"])
    assert wait_until(p.job_core.is_alive, 2000)
    p.shutdown()
    assert not p.job_core.is_alive()


def test_failed_job_shows_a_failure_page_not_a_crash(make_panel, synth, monkeypatch):
    def boom(index, path, ctx, *, vehicle=None):
        raise RuntimeError("讀不了")

    monkeypatch.setattr(worker, "run_core", boom)
    p = make_panel()
    p.set_logdata(synth["qp"])
    assert wait_until(lambda: p.last_error != "", 10000)
    pump(60)
    assert "讀不了" in p.page_events.placeholder_text and p.page_events.state == PT.STATUS_FAIL and p.page_inventory.state == PT.STATUS_FAIL
    assert not p.header.lbl_busy.isVisible()
    assert p._glyphs[p.page_events].state == PT.STATUS_FAIL


def test_logindex_open_count_stays_one_through_load_and_pid_analysis(make_panel, tmp_path, monkeypatch):
    """GUI 載入一次(LogIndex.open × 1)→ PID 分析(J1)重用同一個索引:計數仍為 1;沒有第二份檔案在記憶體。"""
    opens = []
    real = LogIndex.open.__func__

    def counting(cls, path, *a, **k):
        opens.append(str(path))
        return real(cls, path, *a, **k)

    monkeypatch.setattr(LogIndex, "open", classmethod(counting))
    path = dfsynth.make_flight(tmp_path / "one.BIN")
    ld = logdata_of(path)                                           # = 載入 .bin 的那一次 open
    assert opens == [str(path)]
    p = make_panel()
    run_j1(p, ld)
    assert p.session.index is ld.index and p.profile_info.log._ix() is ld.index
    assert opens == [str(path)]                                      # J1 全流程之後仍只有一次


# ================================================================ 4. 時間軸:set_time、範圍選擇器、視窗

def test_set_time_goes_only_to_the_visible_inner_page_and_is_fast(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"])
    ld = synth["qp"]
    calls = []
    for name, page in (("events", p.page_events), ("tuning", p.tuning), ("inv", p.page_inventory)):
        page.set_time = (lambda n: lambda t: calls.append((n, t)))(name)           # 記錄誰被叫到
    p.tabs.setCurrentWidget(p.page_events)
    calls.clear()
    p.set_time(ld.t_base + 5.0)
    assert calls == [("events", ld.t_base + 5.0)]                  # 只有可見的那一頁
    p.tabs.setCurrentWidget(p.tuning)
    assert calls[-1] == ("tuning", ld.t_base + 5.0)                # 換頁時重送目前的播放頭
    p.set_time(None)
    assert calls[-1] == ("tuning", None)
    for page in (p.page_events, p.tuning, p.page_inventory):
        del page.set_time
    p.tabs.setCurrentWidget(p.page_events)
    flush(p)
    pump(120)
    ts = np.linspace(ld.t_base + 1.0, ld.t_last - 1.0, 240)
    times = []
    for t in ts:
        t0 = time.perf_counter()
        p.set_time(float(t))
        times.append(time.perf_counter() - t0)
    assert float(np.percentile(times, 95)) < 0.015, f"p95 {np.percentile(times, 95) * 1000:.1f} ms"
    assert max(times) < 0.05
    assert p.page_events.gantt._cur.get_visible()                    # 游標在圖上(blit 的 animated artist)


def test_range_selector_drives_window_requests_and_follows_the_sidebar(make_panel, synth):
    p = make_panel()
    ld = synth["copter"]
    run_j1(p, ld)
    cmb = p.header.cmb_range
    texts = [cmb.itemText(i) for i in range(cmb.count())]
    assert texts[0] == "整份 log" and texts[-1].startswith("自訂") and sum(t.startswith("ARM") for t in texts) == len(ld.segments) >= 1
    got = []
    p.windowRequested.connect(lambda a, b: got.append((a, b)))
    cmb.setCurrentIndex(1)
    cmb.activated.emit(1)                                           # 使用者選了第一個 ARM
    assert got == [(ld.segments[0].t0, ld.segments[0].t1)]           # 絕對 log 秒
    cmb.setCurrentIndex(0)
    cmb.activated.emit(0)
    assert got[-1] == (ld.t_base, ld.t_last)
    n = len(got)
    cmb.setCurrentIndex(cmb.count() - 1)
    cmb.activated.emit(cmb.count() - 1)
    assert len(got) == n                                            # 『自訂』= 跟著左側欄,選它不做任何事
    # 左側欄的區間改了 → 選單跟著(不發訊號)
    s0 = ld.segments[0]
    p.set_window(s0.t0 + 0.01, s0.t1 - 0.01)
    assert p.header.range_kind() == "arm" and cmb.currentIndex() == 1
    p.set_window(ld.t_base, ld.t_last)
    assert p.header.range_kind() == "whole"
    p.set_window(ld.t_base + 3.0, ld.t_base + 9.0)
    assert p.header.range_kind() == "custom" and p.header.lbl_range.text() == "0:03.0–0:09.0"
    assert len(got) == n


def test_header_buttons_are_not_dead_looking(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"])
    h = p.header
    assert h.btn_reanalyze.isEnabled()
    assert h.btn_param.isEnabled() and h.btn_param.toolTip()            # Stage 10:〔載入 .param…〕開放
    assert not h.btn_before.isEnabled() and h.btn_before.toolTip()      # 停用的按鈕一定有 tooltip 說明(事件頁:追蹤分析還沒跑)
    assert h.btn_export.menu() is not None and h.act_png.isEnabled()
    acts = [h.act_card_png, h.act_products, h.act_report_md, h.act_proposal_md]
    assert all(a.toolTip() for a in acts)                               # Stage 11:每一項都說明寫出什麼(停用時說明缺什麼)
    assert h.act_products.isEnabled() and h.act_report_md.isEnabled() and not h.act_card_png.isEnabled()      # J1 的產物已在;摘要卡還沒有
    got = []
    p.analyzeRequested.connect(lambda: got.append(1))
    started = p.job_core.started
    h.btn_reanalyze.click()
    assert got == [1] and p.job_core.started == started + 1            # 重新分析:引擎 A(analyzeRequested)+ J1 強制重跑
    assert wait_until(lambda: not p.job_core.active, 30000)


# ================================================================ 5. 事件甘特圖

SEG = {"segments": [
    {"kind": "mode", "start_s": 10.0, "end_s": 20.0, "detail": {"num": 0, "name": "MANUAL（編號依 874611a，未驗證）"}},
    {"kind": "mode", "start_s": 20.0, "end_s": 30.0, "detail": {"num": 2, "name": "STABILIZE"}},
    {"kind": "mode", "start_s": 30.0, "end_s": 40.0, "detail": {"num": 5, "name": "FBWA"}},
    {"kind": "flying", "start_s": 12.0, "end_s": 38.0, "detail": {}},
    {"kind": "steady_hover", "start_s": 22.0, "end_s": 28.0, "detail": {}},
    {"kind": "maneuver_roll", "start_s": 24.0, "end_s": 25.0, "detail": {"peak_des_dps": 120.0}},
    {"kind": "pid_limit", "start_s": 11.0, "end_s": 13.0, "detail": {"message": "PIDR", "in_flight": "否"}},
    {"kind": "pid_limit", "start_s": 26.0, "end_s": 27.0, "detail": {"message": "PIDR", "in_flight": "是"}},
    {"kind": "pid_limit", "start_s": 5.0, "end_s": 6.0, "detail": {"message": "PIDP", "in_flight": "未知（沒有空中判斷證據）"}},
    {"kind": "pid_limit", "start_s": 36.0, "end_s": 41.0, "detail": {"message": "PIDR", "in_flight": "部分"}},
    {"kind": "mode_vtol_fw_switch", "start_s": 30.0, "end_s": 30.0, "detail": {"from": "QLOITER", "to": "AUTO"}},
    {"kind": "qtun_trn_change", "start_s": 31.0, "end_s": 31.0, "detail": {}},
    {"kind": "armed", "start_s": 11.0, "end_s": 39.0, "detail": {}},
], "limitations": ["沒有 BAT：無法看壓降"], "config": {"maneuver_des_dps": 15.0}}


def _profile(kind: str):
    ix_params = {"copter": {"ATC_RAT_RLL_P": 0.1}, "quadplane": {"Q_A_RAT_RLL_P": 0.1}}[kind]
    return V.detect(V.facts_from_params(ix_params))


def test_mode_names_come_from_the_profile_table_never_the_plane_table_on_a_copter():
    arm = [SimpleNamespace(t0=11.0, t1=39.0, label="ARM 1", open_start=False)]
    m = ev_page.events_model(SEG, arm, _profile("copter"))
    assert [b.label for b in m.blocks if b.lane == "mode"] == ["STABILIZE", "ALT_HOLD", "LOITER"]       # Copter 的 0 / 2 / 5(Plane 表會是 MANUAL / STABILIZE / FBWA)
    assert not any("MANUAL" in b.label or "FBWA" in b.label or "未驗證" in b.label for b in m.blocks)
    q = ev_page.events_model({"segments": [{"kind": "mode", "start_s": 0, "end_s": 5, "detail": {"num": 17, "name": "x（編號依 874611a，未驗證）"}},
                                           {"kind": "mode", "start_s": 5, "end_s": 9, "detail": {"num": 19, "name": "y"}}]}, [], _profile("quadplane"))
    assert [b.label for b in q.blocks] == ["QSTABILIZE", "QLOITER"]                                      # 乾淨的名稱(沒有『未驗證』後綴;韌體狀態在 chip)


def test_events_model_lanes_blocks_and_hollow_anomalies():
    arm = [SimpleNamespace(t0=11.0, t1=39.0, label="ARM 1", open_start=True)]
    m = ev_page.events_model(SEG, arm, _profile("copter"))
    assert m.lanes() == ["armed", "flying", "mode", "hover", "op_roll", "limit", "vtol_fw"]               # 空車道不出現;順序固定
    armed = [b for b in m.blocks if b.lane == "armed"]
    assert [(b.t0, b.t1, b.label) for b in armed] == [(11.0, 39.0, "ARM 1")]                              # 解鎖車道取自 LogData.segments,不是 segments 產物的 armed 列
    assert not any(b.lane == "armed" and b.t0 == 11.0 and b.label == "" for b in m.blocks)
    assert not any(b.t0 == 31.0 for b in m.blocks)                                                         # qtun_trn_change 不畫(數值意義依韌體而定)
    lim = {(b.t0): b for b in m.blocks if b.lane == "limit"}
    assert lim[11.0].hollow and lim[5.0].hollow and lim[36.0].hollow and not lim[26.0].hollow             # 地面 / 部分 / 沒有空中證據 → 空心;全程在空中 → 實心
    assert "空中:是" in lim[26.0].detail and [b.value for b in m.blocks if b.lane == "op_roll"] == [120.0]
    assert m.has_flight() and m.limitations == ("沒有 BAT：無法看壓降",)
    assert not ev_page.events_model({"segments": [s for s in SEG["segments"] if s["kind"] == "mode"]}, [], _profile("copter")).has_flight()


def test_gantt_click_and_double_click_emit_absolute_seconds(make_panel, synth):
    """合成 QuadPlane:單擊 → 絕對秒(= PidSession.abs(相對秒));雙擊區塊 → windowRequested(區塊起訖,絕對秒);點事件(游標)與缺口不誤報。"""
    p = make_panel()
    ld = synth["qp"]
    run_j1(p, ld)
    g = p.page_events.gantt
    g.flush_draw()
    s = p.session
    seeks, wins = [], []
    g.seekRequested.connect(seeks.append)
    g.windowRequested.connect(lambda a, b: wins.append((a, b)))
    rel = 12.0
    x = s.abs(rel)
    assert x == pytest.approx(rel + ld.t_base)
    ev = SimpleNamespace(button=1, inaxes=g._ax, x=100.0, y=100.0, xdata=x, ydata=0.0, dblclick=False)
    g._on_press(ev)
    g._on_release(ev)
    assert seeks == [x]
    # 雙擊模式區塊
    modes = [b for b in g._blocks if b.lane == "mode"]
    b = modes[0]
    row = g._lane_row["mode"]
    mid = (b.t0 + b.t1) / 2
    ev = SimpleNamespace(button=1, inaxes=g._ax, x=200.0, y=100.0, xdata=mid, ydata=float(row), dblclick=True)
    g._on_press(ev)
    g._on_release(ev)
    assert wins == [(b.t0, b.t1)] and len(seeks) == 1                  # 雙擊只要求分析區間(不再多發一次 seek)
    # 區塊之外的空白處雙擊:沒有區間
    ev = SimpleNamespace(button=1, inaxes=g._ax, x=200.0, y=100.0, xdata=mid, ydata=float(row) + 0.45, dblclick=True)
    g._on_press(ev)
    g._on_release(ev)
    assert len(wins) == 1 and seeks == [x, mid]                         # 沒有區塊:不要求區間,當成一般點擊(跳到那一刻)
    # 拖曳(游標移動超過 4 px)不算點擊
    a = SimpleNamespace(button=1, inaxes=g._ax, x=100.0, y=100.0, xdata=x, ydata=0.0, dblclick=False)
    g._on_press(a)
    g._on_release(SimpleNamespace(button=1, inaxes=g._ax, x=140.0, y=100.0, xdata=x + 5, ydata=0.0, dblclick=False))
    assert len(seeks) == 2
    # 非左鍵、在圖外都不發
    for bad in (SimpleNamespace(button=3, inaxes=g._ax, x=1.0, y=1.0, xdata=x, ydata=0.0, dblclick=False),
                SimpleNamespace(button=1, inaxes=None, x=1.0, y=1.0, xdata=None, ydata=None, dblclick=False)):
        g._on_press(bad)
        g._on_release(bad)
    assert len(seeks) == 2 and len(wins) == 1


def test_gantt_click_through_qt_reaches_the_same_absolute_second(make_panel, synth):
    """真的經過 Qt 滑鼠事件 → matplotlib → seekRequested:誤差只有像素解析度(橫軸每像素約 0.1~0.3 s)。"""
    p = make_panel()
    ld = synth["qp"]
    run_j1(p, ld)
    p.tabs.setCurrentWidget(p.page_events)
    pump(80)
    g = p.page_events.gantt
    g.flush_draw()
    pump(80)
    got = []
    g.seekRequested.connect(got.append)
    ax = g._ax
    target = ld.t_base + 0.5 * (ld.t_last - ld.t_base)
    px, py = ax.transData.transform((target, 0.0))
    h = g.canvas.height()
    ratio = g.canvas.devicePixelRatioF()
    QTest.mouseClick(g.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(round(px / ratio)), int(round(h - py / ratio))))
    pump(60)
    assert len(got) == 1
    px_s = (ld.t_last - ld.t_base) / max(ax.get_window_extent().width, 1.0)
    assert abs(got[0] - target) < 2.5 * px_s + 0.05, (got, target, px_s)


def test_armed_lane_and_modes_of_the_synthetic_logs(make_panel, synth):
    p = make_panel()
    ld = synth["copter"]
    run_j1(p, ld)
    m = p.page_events.model
    assert [(b.t0, b.t1, b.label) for b in m.blocks if b.lane == "armed"] == [(s.t0, s.t1, s.label) for s in ld.segments]
    names = {b.label for b in m.blocks if b.lane == "mode"}
    assert names and not (names & {"MANUAL", "FBWA", "FBWB", "CIRCLE?"}) and not any("?" in n or "未驗證" in n for n in names)
    assert p.page_events.state in (STATUS_DONE, PT.STATUS_WARN)


def test_gantt_hover_block_lookup_and_tooltip_text(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"])
    g = p.page_events.gantt
    g.flush_draw()
    b = next(b for b in g._blocks if b.lane == "mode")
    row = g._lane_row["mode"]
    assert g.block_at((b.t0 + b.t1) / 2, float(row)) == b
    assert g.block_at((b.t0 + b.t1) / 2, float(row) + 0.7) is None            # 車道之間的縫
    tip = g.block_tip(b)
    assert b.label in tip and p.session.clock(b.t0) in tip                    # 時間文字是相對 log 起點的 m:ss


def test_events_window_overlay_is_blitted_not_redrawn(make_panel, synth):
    p = make_panel()
    ld = synth["qp"]
    run_j1(p, ld)
    p.tabs.setCurrentWidget(p.page_events)
    g = p.page_events.gantt
    g.flush_draw()
    pump(80)
    assert not g._win.get_visible()
    s0 = ld.segments[0]
    p.set_window(s0.t0, s0.t1)
    assert g._win.get_visible() and g._win.get_x() == pytest.approx(s0.t0) and g._win.get_width() == pytest.approx(s0.t1 - s0.t0)
    p.set_window(ld.t_base, ld.t_last)
    assert not g._win.get_visible()                                             # 涵蓋整份 log:不畫區間標示
    p.set_window(s0.t0, s0.t1)
    assert g._win in g._anim                                                    # animated artist:由 blit 疊在快取底圖上
    p.set_window(ld.t_last + 10, ld.t_last + 20)
    assert not g._win.get_visible()                                             # 區間在圖外:不畫


# ================================================================ 6. 盤點頁

TILE_IDS = {"events", "rate", "pid", "attitude", "vertical", "horizontal", "vibration", "spectrum", "motors", "battery", "transition", "estimator"}


def test_inventory_tiles_have_stable_ids_for_both_vehicle_kinds(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"])
    st_q = p.page_inventory.tile_states()
    assert set(st_q) == TILE_IDS and len(p.page_inventory.tiles) == 12
    run_j1(p, synth["copter"])
    st_c = p.page_inventory.tile_states()
    assert set(st_c) == TILE_IDS
    assert st_c["transition"] == "na"                                          # 多旋翼沒有 VTOL / 固定翼轉換:明示 N/A,不默默略過
    assert all(s in ("ok", "missing", "na") for s in st_c.values())
    tile = next(t for t in p.page_inventory.tiles if t.tile.id == "transition")
    assert "不適用" in tile.lbl_state.text() and "多旋翼" in tile.toolTip()


def test_inventory_rate_rows_and_required_rate_lines():
    assert inv_page.NEED_HZ["rate"] == inv_page.NEED_HZ["pid"] == tui.LOW_RATE_NYQ * 2                 # 與引擎 A 的門檻一致(不會悄悄漂移)
    from core import tuning as T
    assert inv_page.NEED_HZ["attitude"] == T.STEP_RULE_MIN_HZ_ANG and inv_page.FS_TOL == 0.95
    rows = [RateRow("RATE", 400.0, 1000, 1, ("rate",), True), RateRow("PIQR", 17.0, 100, 1, ("pid",), True), RateRow("ATT", 19.1, 90, 1, ("attitude",), True),
            RateRow("ATT2", 9.9, 90, 1, ("attitude",), True), RateRow("MODE", 0.01, 3, 1, ("events",), True), RateRow("BAT", None, 0, 0, ("battery",), False),
            RateRow("CTUN", 10.0, 90, 1, ("vertical",), True)]
    by = {r.msg: r for r in rows}
    assert inv_page.need_hz(by["PIQR"]) == 50.0 and inv_page.need_hz(by["CTUN"]) is None
    assert inv_page.is_low(by["PIQR"]) and not inv_page.is_low(by["RATE"]) and not inv_page.is_low(by["ATT"]) and inv_page.is_low(by["ATT2"])      # 19.1 ≥ 20 × 0.95
    assert not inv_page.is_low(by["BAT"]) and not inv_page.is_low(by["CTUN"])
    model = InventoryModel((), tuple(rows), ())
    assert {r.msg for r in inv_page.chart_rows(model)} == {"RATE", "PIQR", "ATT", "ATT2", "BAT", "CTUN"}      # 只被事件切段用到的事件訊息(MODE)不畫速率


def test_inventory_missing_tile_text_names_the_messages():
    t = Tile("spectrum", "陀螺頻譜", "missing", ("ISBH（沒有）", "ISBD（有格式但 0 筆）", "RATE 缺欄位 RDes,R", "X（沒有）"))
    assert inv_page._short_missing(t.missing) == "ISBH、ISBD、RATE…"
    assert inv_page._short_missing(("A（沒有）",)) == "A"


def test_unsupported_vehicle_shows_all_na_with_the_reason(make_panel, synth):
    p = make_panel()
    p.set_vehicle_override("plane")
    run_j1(p, synth["qp"])
    inv = p.page_inventory
    assert set(inv.tile_states().values()) == {"na"} and len(inv.tiles) == 12
    assert inv.state == STATUS_DONE or inv.state == PT.STATUS_WARN
    assert p.page_events.state == PT.STATUS_NA and p.page_events.placeholder_text.startswith("—  不適用")
    assert p.profile_info.profile.reason in p.page_events.placeholder_text
    inv.plot.flush_draw()
    assert any(p.profile_info.profile.reason in t.get_text() for ax in inv.plot.fig.axes for t in ax.texts)


# ================================================================ 7. TuningPanel 的草案模式 / 內嵌模式

@pytest.fixture(scope="module")
def p_high_report(sim_p_high):
    from core import tuning
    ld = sim_p_high["tables"]
    return tuning.analyze(ld, ld.t_base, ld.t_last), ld.t_base


def test_draft_title_matches_the_policy_gate():
    gate = PT.proposal_gate(_profile("quadplane"), fw_verified=False)
    assert tui.DRAFT_TITLE == gate.label == "草案（啟發式，未經證據驗證）" and gate.draft and not gate.allow_param_export
    assert not PT.proposal_gate(_profile("copter"), fw_verified=False).draft


def test_tuning_panel_draft_mode_disables_param_export(qapp, p_high_report, tmp_path):
    rep, tb = p_high_report
    w = tui.TuningPanel()
    w.resize(1100, 700)
    w.show()
    w.set_report(rep, tb)
    assert w.btn_export.isEnabled() and not w.is_draft_only() and not w.draft_banner.isVisible() and not w.is_embedded()       # 預設:與今天相同
    path = tmp_path / "a.param"
    assert w.export_param(str(path)) >= 1 and "ATC_RAT_RLL_P" in path.read_text(encoding="utf-8")
    w.set_draft_only(True, "原因說明")
    assert w.is_draft_only() and w.draft_banner.isVisible() and tui.DRAFT_TITLE in w.lbl_draft.text() and "原因說明" in w.lbl_draft.text()
    assert not w.btn_export.isEnabled() and "草案" in w.btn_export.toolTip() and "勾選" in w.btn_export.toolTip()
    path2 = tmp_path / "b.param"
    assert w.export_param(str(path2)) == 0 and not path2.exists()              # 程式呼叫也不輸出
    w.btn_export.click()                                                       # 停用的按鈕不會動作;_on_export 本身也擋
    w._on_export()
    assert w.copy_tsv()                                                         # 建議本身照常顯示、可複製
    w.set_draft_only(True, "原因說明", export_ok=True)                          # 使用者勾選確認後:能匯出,檔頭註明草案
    assert w.btn_export.isEnabled() and w.export_param(str(path2)) >= 1
    assert path2.read_text(encoding="utf-8").startswith(f"# {tui.DRAFT_TITLE}")
    path2.unlink()
    w.set_draft_only(False)
    assert w.btn_export.isEnabled() and not w.draft_banner.isVisible() and w.export_param(str(path2)) >= 1
    w.set_embedded(True)
    assert w.is_embedded() and not w.lbl_title.isVisible() and not w.btn_analyze.isVisible()
    w.set_embedded(False)
    assert w.lbl_title.isVisible() and w.btn_analyze.isVisible()
    w.close()
    # 收尾同 make_panel:ui/tuning.py 的 QTimer.singleShot(0, …)(表格列高)要在元件還活著時跑完,再明確刪掉。
    # 否則這個獨立的 TuningPanel 在之後某次 gc 時才被回收、計時器打到已刪除的元件 → PyQt6 直接中止程式(0xC0000409;
    # 何時發生取決於 gc 的時機,整套 test_pid_*.py 一起跑、前面的模組變多時才出現)。
    pump(60)
    w.deleteLater()
    pump(40)


def test_pid_panel_proxies_the_tuning_panel_api(make_panel, p_high_report):
    rep, tb = p_high_report
    p = make_panel()
    for name in ("set_report", "set_busy", "set_time", "report", "selected_axis", "select_axis", "is_busy"):
        assert callable(getattr(p, name))
    assert p.report() is None and not p.is_busy()
    seeks, analyzes = [], []
    p.seekRequested.connect(seeks.append)
    p.analyzeRequested.connect(lambda: analyzes.append(1))
    p.set_busy(True)
    assert p.is_busy() and p.tuning.is_busy()
    p.set_busy(False)
    p.set_report(rep, tb, "整份 log")
    assert p.report() is rep and p.tuning.report() is rep and p.selected_axis() == p.tuning.selected_axis()
    p.select_axis("yaw")
    assert p.selected_axis() == "yaw"
    p.tuning.seekRequested.emit(12.5)
    assert seeks == [12.5]
    p.tuning.analyzeRequested.emit()
    assert analyzes == [1]
    assert p._glyphs[p.tuning].state in (STATUS_DONE, PT.STATUS_WARN, PT.STATUS_BAD)          # 調參分頁標籤有狀態符號
    p.set_report(None, message="x")
    assert p.report() is None and p._glyphs[p.tuning].state is None
    assert p.tuning.is_embedded() and not p.tuning.is_draft_only()


def test_tuning_tab_glyph_is_na_when_the_report_has_no_flight_data(make_panel, p_high_report):
    """地面 log:引擎 A 說『飛行資料不足』(flight_s == 0、沒有任何軸)——分頁標籤是『不適用』,不是綠色的『正常』。"""
    import dataclasses
    rep, tb = p_high_report
    p = make_panel()
    p.set_report(dataclasses.replace(rep, flight_s=0.0, axes={}), tb)
    assert p._glyphs[p.tuning].state == PT.STATUS_NA and "沒有可分析的飛行資料" in p._glyphs[p.tuning].toolTip()
    p.set_report(rep, tb)
    assert p._glyphs[p.tuning].state in (STATUS_DONE, PT.STATUS_WARN, PT.STATUS_BAD)


def test_draft_follows_the_engine_a_report_even_before_j1_returns(make_panel):
    """引擎 A 的報告自己說是 QuadPlane(``param_prefix == 'Q_A_'``):J1 還沒回來也已經草案 + 不匯出。"""
    p = make_panel()
    rep = SimpleNamespace(param_prefix="Q_A_")
    assert p._draft_wanted(rep) and not p._draft_wanted(SimpleNamespace(param_prefix="ATC_")) and not p._draft_wanted(None)


# ================================================================ 8. 主視窗整合

@pytest.fixture(scope="module")
def main_window(qapp):
    w = MainWindow()
    w.resize(1500, 980)
    w.show()
    pump(300)
    yield w
    w.close()
    pump(100)


def test_main_window_tab_layout_and_alias(main_window):
    w = main_window
    assert w.tabs.count() == 12 and w.tabs.tabText(1) == "PID 調參" and w.tabs.tabText(0) == "3D 地圖"      # 改版計畫 1–3:左側頁搬進 tabs、VIO 7 頁合成誤差分析
    assert w.p_tune is w.p_pid and isinstance(w.p_pid, PidPanel) and w.tabs.widget(1) is w.p_pid


def test_main_window_lazy_start_and_log_change(main_window, synth):
    w = main_window
    w.tabs.setCurrentIndex(0)
    pump(60)
    started = w.p_pid.job_core.started
    w.set_logdata(synth["qp"])
    pump(250)
    assert w.tabs.currentWidget() is not w.p_pid
    assert w.p_pid.job_core.started == started and w.p_pid.session is not None          # 分頁沒開:J1 不啟動(換 log 只作廢)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(lambda: w.p_pid.job_core.started == started + 1, 3000)
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    assert w.p_pid.profile_info.profile.kind == "quadplane"
    w.tabs.setCurrentIndex(0)
    w.tabs.setCurrentWidget(w.p_pid)
    pump(60)
    assert w.p_pid.job_core.started == started + 1                                      # 切來切去不重算
    g = w._tune_gen
    w.set_logdata(synth["copter"])                                                       # 換 log:J1 作廢、引擎 A 也作廢
    pump(250)
    assert w._tune_gen > g and w.p_pid.profile_info is None and w.p_pid.page_events.model is None
    assert w.p_pid.job_core.started == started + 1                                      # 換 log 後分頁藏著(set_logdata 切到別的分頁):不啟動


def test_main_window_range_selector_writes_the_sidebar_window(main_window, synth):
    w = main_window
    ld = synth["copter"]
    w.set_logdata(ld)
    pump(200)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    cmb = w.p_pid.header.cmb_range
    cmb.setCurrentIndex(1)
    cmb.activated.emit(1)
    pump(200)
    s0 = ld.segments[0]
    assert w.spn_t0.value() == pytest.approx(s0.t0 - ld.t_base, abs=0.06) and w.spn_t1.value() == pytest.approx(s0.t1 - ld.t_base, abs=0.06)
    assert w.p_pid.header.range_kind() == "arm"                                          # 寫回側欄後,選單仍停在 ARM 1
    w.spn_t0.setValue(w.spn_t0.value() + 2.0)
    pump(500)
    assert w.p_pid.header.range_kind() == "custom"                                       # 側欄改成別的起訖 → 『自訂』
    # 事件頁雙擊區塊 → 同一條路(windowRequested → _on_window_requested)
    g = w.p_pid.page_events.gantt
    g.flush_draw()
    b = next(b for b in g._blocks if b.lane == "mode")
    w.p_pid.windowRequested.emit(b.t0, b.t1)
    pump(200)
    assert w.spn_t0.value() == pytest.approx(b.t0 - ld.t_base, abs=0.06)


def test_main_window_time_fanout_and_png_export(main_window, synth, tmp_path, monkeypatch):
    w = main_window
    w.set_logdata(synth["qp"])
    pump(200)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    w.p_pid.tabs.setCurrentWidget(w.p_pid.page_events)
    pump(80)
    t = synth["qp"].t_base + 7.0
    w._on_time(t)                                                                        # hasattr(w, 'set_time') 的分發
    assert w.p_pid._t == t
    out = tmp_path / "gantt.png"
    monkeypatch.setattr("ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(out), ""))
    w.on_export_png()                                                                    # duck-typed export_png 後備
    assert out.is_file() and out.stat().st_size > 2000
    w.p_pid.tabs.setCurrentWidget(w.p_pid.page_inventory)
    out2 = tmp_path / "inventory.png"
    monkeypatch.setattr("ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(out2), ""))
    w.on_export_png()
    assert out2.is_file() and out2.stat().st_size > 2000


def test_main_window_copter_sim_p_high_still_suggests_and_exports_param(main_window, tmp_path):
    w = main_window
    w.on_load_tuning_sim("p_high")
    assert wait_until(lambda: w.p_tune.report() is not None, 60000)
    rep = w.p_tune.report()
    assert w.tabs.currentWidget() is w.p_tune
    sugg = [(s.param, s.direction) for s in rep.suggestions()]
    assert ("ATC_RAT_RLL_P", "decrease") in sugg, sugg
    tun = w.p_pid.tuning
    assert not tun.is_draft_only() and not tun.draft_banner.isVisible()                  # 多旋翼:與今天完全相同
    assert tun.btn_export.isEnabled()
    path = tmp_path / "p_high.param"
    assert tun.export_param(str(path)) >= 1
    assert "ATC_RAT_RLL_P" in path.read_text(encoding="utf-8")
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    assert w.p_pid.header.chip_sim is not None and w.p_pid.header.chip_vehicle.text() == "多旋翼 quad X"       # 記憶體表格:模擬資料 chip
    assert w.p_pid.page_events.state == PT.STATUS_NA


def test_main_window_quadplane_gets_draft_banner_and_no_param_export(main_window, synth, tmp_path):
    w = main_window
    w.set_logdata(synth["qp"])
    pump(200)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(lambda: w.p_tune.report() is not None, 60000)
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    tun = w.p_pid.tuning
    assert tun.is_draft_only() and w.p_pid.profile_info.profile.kind == "quadplane"            # 草案由 J1 的機型 profile 決定(引擎 A 自己的偵測不影響)
    assert not tun.btn_export.isEnabled() and "草案" in tun.btn_export.toolTip()
    assert tun.export_param(str(tmp_path / "x.param")) == 0 and not (tmp_path / "x.param").exists()
    assert w.p_pid._glyphs[tun].state in (PT.STATUS_NA, PT.STATUS_WARN, PT.STATUS_BAD)       # 合成 log 沒有飛行資料時引擎 A 的報告是『不適用』


def test_main_window_close_stops_pid_threads(qapp, synth, monkeypatch):
    def forever(index, path, ctx, *, vehicle=None):
        while True:
            ctx.check()
            time.sleep(0.01)

    monkeypatch.setattr(worker, "run_core", forever)
    w = MainWindow()
    w.resize(1400, 900)
    w.show()
    pump(200)
    w.set_logdata(synth["qp"])
    pump(100)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(w.p_pid.job_core.is_alive, 3000)
    w.close()
    assert wait_until(lambda: not w.p_pid.job_core.is_alive(), 5000)


# ================================================================ 9. 真實 log

def _wait_core(panel: PidPanel, limit_s: float, started_before: int = 0) -> float:
    """等 J1 啟動(換 log 之後在下一輪事件啟動)並結束;回傳秒數。"""
    t0 = time.perf_counter()
    assert wait_until(lambda: panel.job_core.started > started_before, 5000), "J1 沒有啟動"
    assert wait_until(lambda: not panel.job_core.active, int(limit_s * 1000)), "J1 逾時"
    return time.perf_counter() - t0


def test_real_hero_events_inventory_and_absolute_click(make_panel, hero_ld):
    p = make_panel()
    run_j1(p, hero_ld)
    s = p.session
    assert s.t_base == pytest.approx(HERO_T_BASE, abs=0.01)
    assert p.header.chip_vehicle.text() == "QuadPlane quad X · ArduPlane 4.6.3"
    assert p.profile_info.profile.confidence == "high" and AMBER_RGB not in p.header.chip_vehicle.styleSheet()
    assert p.header.chip_fw.text() == "韌體未查證"
    m = p.page_events.model
    assert [b.label for b in m.blocks if b.lane == "mode"] == ["QSTABILIZE", "QHOVER", "QLOITER"]
    assert [(b.t0, b.t1, b.label) for b in m.blocks if b.lane == "armed"] == [(a.t0, a.t1, a.label) for a in hero_ld.segments]
    assert {"armed", "flying", "mode", "hover", "op_roll", "op_pitch", "op_yaw", "limit"} <= set(m.lanes()) and "vsag" not in m.lanes() and "vtol_fw" not in m.lanes()
    # 相對 211.2 s ⇔ 絕對 273.4 s
    assert s.abs(211.2) == pytest.approx(273.4, abs=0.02) and s.rel(273.4) == pytest.approx(211.2, abs=0.02)
    g = p.page_events.gantt
    g.flush_draw()
    got = []
    g.seekRequested.connect(got.append)
    ev = SimpleNamespace(button=1, inaxes=g._ax, x=50.0, y=50.0, xdata=s.abs(211.2), ydata=0.0, dblclick=False)
    g._on_press(ev)
    g._on_release(ev)
    assert got == [pytest.approx(273.4, abs=0.02)]
    assert s.clock(s.abs(211.2)) == "3:31.2"
    # 盤點:12 磚、缺 BAT 與批次取樣
    st = p.page_inventory.tile_states()
    assert set(st) == TILE_IDS and st["battery"] == "missing" and st["spectrum"] == "missing" and st["rate"] == "ok" and st["transition"] == "ok"
    rows = {r.msg: r for r in p.page_inventory.model.rates}
    assert rows["RATE"].rate_hz > 100 and inv_page.is_low(rows["PIQR"]) and not rows["BAT"].present
    assert {"RATE.ADes", "RATE.A", "PIQR.Tar"} <= {u.field for u in p.page_inventory.model.units if u.note}          # FMTU 單位註記(單位依韌體而定)


def test_real_hero_draft_banner_and_no_param_export_through_the_main_window(main_window, hero_ld, tmp_path):
    w = main_window
    w.set_logdata(hero_ld)
    pump(300)
    w.tabs.setCurrentWidget(w.p_tune)
    assert wait_until(lambda: w.p_tune.report() is not None, 90000)
    assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
    tun = w.p_pid.tuning
    w.p_pid.tabs.setCurrentWidget(tun)                                                   # 內層頁回到『調參』(橫幅在那一頁)
    pump(60)
    rep = w.p_tune.report()
    assert any(s.proposed is not None for s in rep.suggestions())                       # 引擎 A 確實有可匯出的建議(沒有草案政策就會匯出)
    assert tun.is_draft_only() and tun.draft_banner.isVisible() and tui.DRAFT_TITLE in tun.lbl_draft.text()
    assert not tun.btn_export.isEnabled()
    assert tun.export_param(str(tmp_path / "hero.param")) == 0 and not (tmp_path / "hero.param").exists()      # 沒勾選確認就不匯出
    assert w.p_pid._glyphs[tun].state in (PT.STATUS_WARN, PT.STATUS_BAD) and "草案" in w.p_pid._glyphs[tun].toolTip()
    assert rep.param_file().count(",") >= 1                                              # (報告物件本身不動:建議仍照常顯示,只是不再以檔案交出去)


def test_real_124_events_use_the_copter_mode_table_and_the_t_base_conversion(make_panel, ld124):
    p = make_panel()
    run_j1(p, ld124)
    s = p.session
    assert s.t_base == pytest.approx(L124_T_BASE, abs=0.01)
    assert p.header.chip_vehicle.text() == "多旋翼 hexa X · ArduCopter 4.6.1" and p.header.chip_fw.text() == "韌體未查證"
    m = p.page_events.model
    names = {b.label for b in m.blocks if b.lane == "mode"}
    assert names == {"LOITER"} or names <= {"STABILIZE", "LOITER"}                       # 絕不出現 Plane 的名稱(FBWA? / MANUAL?)
    arms = [b for b in m.blocks if b.lane == "armed"]
    assert len(arms) == 2 and [b.label for b in arms] == ["ARM 1", "ARM 2"]
    assert arms[0].t0 == pytest.approx(343.4, abs=1.5) and arms[1].t0 == pytest.approx(881.3, abs=1.5)
    assert len([b for b in m.blocks if b.lane == "hover"]) == 6                          # steady_hover 6 段
    assert p.page_inventory.tile_states()["transition"] == "na" and p.page_inventory.tile_states()["rate"] == "ok"
    g = p.page_events.gantt
    g.flush_draw()
    got = []
    g.seekRequested.connect(got.append)
    ev = SimpleNamespace(button=1, inaxes=g._ax, x=50.0, y=50.0, xdata=s.abs(400.0), ydata=0.0, dblclick=False)
    g._on_press(ev)
    g._on_release(ev)
    assert got == [pytest.approx(400.0 + L124_T_BASE, abs=0.01)]                         # 相對 400 s → 絕對 408.159 s
    assert s.clock(got[0]) == "6:40.0"
    hol = [b for b in g._blocks if b.lane == "limit"]
    assert hol and any(b.hollow for b in hol)                                            # 地面怠速的 LIMIT 畫成空心
    pa = p.page_inventory.model.rates
    att = next(r for r in pa if r.msg == "ATT")
    assert inv_page.is_low(att) and not inv_page.is_low(next(r for r in pa if r.msg == "RATE"))        # ATT 10 Hz < 20 Hz(角度層步階需要)


def test_real_ground_log_117_shows_honest_na_pages_and_does_not_crash(make_panel):
    path = real_logs.require("117")
    p = make_panel()
    run_j1(p, logio.load_bin(str(path)), timeout_ms=120000)
    assert p.header.chip_vehicle.text().startswith("多旋翼")
    m = p.page_events.model
    assert m is not None and not m.has_flight() and p.page_events.state == PT.STATUS_WARN              # 沒有解鎖 / 空中:誠實說明,不假裝有飛行
    assert "沒有解鎖／空中區段" in p.page_events.state_tip
    assert p.page_inventory.tile_states()["events"] == "missing"                                      # 缺 ARM
    flush(p)
    assert p.page_events.gantt.fig.axes and any("沒有解鎖／空中區段" in t.get_text() for t in p.page_events.gantt._ax.texts)
    assert all(b.hollow for b in m.blocks if b.lane == "limit")                                      # 沒有空中證據:LIMIT 全部空心


def test_real_124_gui_thread_stall_during_j1(make_panel, ld124, capsys, record_property):
    """J1 在 log 124 上的 GUI 執行緒最長停頓(含 matplotlib 重畫):以 5 ms 計時器量測相鄰兩次觸發的最大間隔;數字記錄下來,不當嚴格的 pass / fail(只擋『卡死』)。"""
    p = make_panel()
    gaps: list[float] = []
    last = [time.perf_counter()]

    def tick():
        now = time.perf_counter()
        gaps.append(now - last[0])
        last[0] = now

    timer = QTimer()
    timer.setInterval(5)
    timer.timeout.connect(tick)
    timer.start()
    pump(200)
    gaps.clear()
    last[0] = time.perf_counter()
    t0 = time.perf_counter()
    n0 = p.job_core.started
    p.set_logdata(ld124)
    arrived: dict[str, float] = {}
    p.job_core.partial.connect(lambda g, n, st, payload: arrived.setdefault(st, time.perf_counter() - t0))
    wall = _wait_core(p, 60, n0)
    pump(300)
    timer.stop()
    worst = max(gaps) * 1000
    msg = (f"log 124 的 J1:全部 {wall:.2f} s;階段到達 " + ", ".join(f"{k} {v:.2f}s" for k, v in arrived.items())
           + f";GUI 執行緒最長停頓 {worst:.0f} ms(5 ms 計時器 {len(gaps)} 次)")
    record_property("gui_stall_ms", round(worst))
    with capsys.disabled():
        print("\n" + msg)
    assert wall < 30 and worst < 1000, msg
    assert arrived[STAGE_PROFILE] < 5 and arrived[STAGE_INVENTORY] < 10, msg                # 計畫目標:第一張圖約 5 s


def test_real_hero_first_picture_is_fast(make_panel, hero_ld):
    p = make_panel()
    t0 = time.perf_counter()
    p.set_logdata(hero_ld)
    assert wait_until(lambda: p.page_inventory.model is not None, 15000)
    first = time.perf_counter() - t0
    assert wait_until(lambda: p.page_events.model is not None, 15000)
    assert first < 5.0                                                                       # 計畫:Hero 約 1 s(寬鬆門檻,只擋退化)


# ================================================================ 10. 結構

def test_ui_pid_sources_have_no_prints_and_worker_is_qt_free():
    files = [*(ROOT / "ui" / "pid").rglob("*.py"), ROOT / "ui" / "jobs.py"]
    assert len(files) >= 9
    for f in files:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        prints = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print"]
        assert prints == [], (f.name, prints)
    for name in ("worker.py", "session.py"):
        tops = {n.split(".")[0] for node in ast.walk(ast.parse((ROOT / "ui" / "pid" / name).read_text(encoding="utf-8"))) if isinstance(node, (ast.Import, ast.ImportFrom))
                for n in ([a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""])}
        assert not (tops & {"PyQt6", "matplotlib"}), (name, tops)
    # pid_advisor 只在函式內匯入(分層測試另有一條;這裡確認 worker 真的有延遲匯入)
    w = ast.parse((ROOT / "ui" / "pid" / "worker.py").read_text(encoding="utf-8"))
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) and "pid_advisor" in ast.dump(n) for n in w.body)
    assert any("pid_advisor" in ast.dump(n) for n in ast.walk(w) if isinstance(n, (ast.Import, ast.ImportFrom)))


def test_session_owns_the_only_rel_abs_conversion(synth):
    s = PidSession.from_logdata(synth["qp"])
    assert s.index is synth["qp"].index and not s.simulated and s.name == "qp.BIN"
    assert s.abs(s.rel(123.456)) == pytest.approx(123.456) and s.rel(s.t_base) == 0.0
    assert s.clock(s.t_base + 59.99, 0) == "1:00" and s.clock(s.t_base + 119.999, 0) == "2:00"        # 整秒顯示四捨五入
    assert s.clock(s.t_base + 211.2) == "3:31.2" and s.span_text(s.t_base + 5, s.t_base + 65) == "0:05–1:05"
    assert PidSession.from_logdata(SimpleNamespace(index=None, path="(模擬資料)", t_base=1.0, t_last=2.0, segments=[])).simulated
