"""「PID 調參」分頁的**證據頁**(追蹤 / 馬達 / Yaw,``ui/pid/pages/{tracking,motors,yaw}.py``、``ui/pid/charts.py``;整合計畫第 5 節與 Stage 9)的測試(offscreen Qt,pytest)。

* **純函式**:``empty_reason``(空結果的真正原因)、``ground_tail_span``(與分析器 ``rate.tail_note`` 同一個判斷)、框架幾何的取得、桿脈衝依視窗篩選、延遲磚的內容;
* **背景工作 ``worker.run_evidence``**:產物 == ``api.run_*``(逐位元同一份內容)、重用 J1 的 ``seg``(``segment()`` 全程只算一次)、CAPS 不適用 / 模擬資料、取消;
* **每頁**:沒有資料有佔位文字(每張圖 ``show_placeholder``)、``flush_draw`` 之後 ``fig.axes`` 的數量、藏在分頁後延後繪製、``set_time`` < 15 ms、文字預算;
* **圖上數字 == 分析器 JSON 數字**(``rtol=1e-9``;合成 QuadPlane / 多旋翼與真實 Hero、log 124):頻帶長條、PID 各項、RMSE、序列陣列、馬達輸出與不平衡箭頭、f_n / ζ 啞鈴、桿脈衝點、敏感度格;
* **馬達頁**:Hero quad X 畫 4 顆、log 124 hexa X 畫 6 顆、未知框架只有長條 + 『幾何未查證』chip;
* **Yaw 頁**:Hero 顯示環振(0.195–0.244 Hz、合併 ζ 0.175)、log 124 飛行 1 顯示『桿脈衝 0 次』佔位、沒有 ANG 的 log 顯示分析器的原因、log 121 的敏感度格畫斜線並寫原因(不是結果);
* **誠實性**:log 124 飛行 2 的視窗含落地段 → 警告 chip + 圖上斜線;多旋翼整頁『初步』;空結果顯示分析器真正的原因(地面 log 117);
* **面板**:分頁順序、證據頁第一次顯示才啟動(藏著 / 事件切段沒回來都不啟動)、換 log 作廢、``LogIndex.open`` 計數仍為 1、``segment()`` 只算一次、advisor 視窗進範圍選擇器、
  『重新分析』以自訂區間重算、主視窗的範圍選擇器 → 側欄 → 頁面視窗跟著切換。

真實 log 的測試缺檔就略過(``tests/real_logs.py``)。合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import json
import os
import re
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
from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QTabWidget  # noqa: E402

from core import logio  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.jobs import JobCancelled  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import charts, worker  # noqa: E402
from ui.pid.pages import evidence as ev_mod  # noqa: E402
from ui.pid.pages import events as ev_page  # noqa: E402
from ui.pid.pages import inventory as inv_page  # noqa: E402
from ui.pid.pages import motors as mot_page  # noqa: E402
from ui.pid.pages import tracking as trk_page  # noqa: E402
from ui.pid.pages import yaw as yaw_page  # noqa: E402
from ui.pid.pages.motors import MotorsPage  # noqa: E402
from ui.pid.pages.tracking import TrackingPage  # noqa: E402
from ui.pid.pages.yaw import YawPage  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import EVIDENCE_KINDS, Evidence, PidSession  # noqa: E402
from ui.pid.style import STATUS_DONE  # noqa: E402

KINDS = EVIDENCE_KINDS
PAGE_CLS = {"rate": TrackingPage, "balance": MotorsPage, "yaw": YawPage}


# ================================================================ 工具(與 test_pid_tab_ui 相同的小工具;各檔自給自足)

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
    src = TrajSource("VISP", KIND_NED, np.array([float(rate_t[0]) - 2.0, float(rate_t[-1]) + 3.0]), ned=np.zeros((2, 3)))
    return LogData(sources={"VISP": src}, path=str(path), events=events, index=ix)


class FakeCtx:
    """測試用的 ctx(同 ``ui.jobs.JobContext`` 的介面);``cancel_after`` 個 ``check()`` 之後丟 JobCancelled。"""

    def __init__(self, cancel_after: int | None = None):
        self.progress_log: list[tuple[str, int, int]] = []
        self.checks = 0
        self.cancel_after = cancel_after

    def check(self):
        self.checks += 1
        if self.cancel_after is not None and self.checks > self.cancel_after:
            raise JobCancelled("fake")

    def partial(self, stage, payload):
        pass

    def progress(self, stage, done=0, total=0):
        self.progress_log.append((stage, done, total))


def evidence_set(ld: LogData, t0: float | None = None, t1: float | None = None) -> SimpleNamespace:
    """一份 log 的 J1(機型 + 事件切段)+ 三個證據工作的結果(與面板背景工作做的事相同,同步執行)。"""
    info = worker.profile_info(ld.index, ld.path)
    seg = worker.segments_product(info)
    evs = {k: worker.run_evidence(k, info, seg, FakeCtx(), t0=t0, t1=t1) for k in KINDS}
    return SimpleNamespace(ld=ld, info=info, seg=seg, ev=evs, session=PidSession.from_logdata(ld))


def nonspace(texts) -> int:
    return sum(len("".join(t.split())) for t in texts)


def jdump(d) -> str:
    return json.dumps(d, ensure_ascii=False, indent=1, default=str, sort_keys=True)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    """合成 log 的 LogData 與證據結果:QuadPlane(``make_flight``)、含桿脈衝的 QuadPlane / 多旋翼 yaw 架次、多旋翼(有 / 沒有 ANG)、未知框架(FRAME_CLASS 3)。"""
    d = tmp_path_factory.mktemp("pid_pages")
    pulses = ((30.0, 2.0, 40.0), (60.0, 2.0, -40.0))
    paths = {"qp": dfsynth.make_flight(d / "qp.BIN"), "qp_yaw": dfsynth.make_yaw_flight(d / "qp_yaw.BIN", pulses=pulses),
             "cop": dfsynth.make_copter_flight(d / "cop.BIN"), "cop_ang": dfsynth.make_copter_flight(d / "cop_ang.BIN", ang=True),
             "cop_y3": dfsynth.make_copter_flight(d / "cop_y3.BIN", frame_class=3, frame_type=1),
             "cop_yaw": dfsynth.make_copter_yaw_flight(d / "cop_yaw.BIN", pulses=pulses)}
    out = {k: evidence_set(logdata_of(p)) for k, p in paths.items()}
    out["paths"] = paths
    return out


@pytest.fixture(scope="module")
def hero(qapp):
    ld = logio.load_bin(str(real_logs.require("hero")))
    return evidence_set(ld)


@pytest.fixture(scope="module")
def l124(qapp):
    ld = logio.load_bin(str(real_logs.require("124")))
    return evidence_set(ld)


@pytest.fixture
def make_page(qapp):
    made = []

    def make(kind: str, es: SimpleNamespace | None = None, show: bool = True, size=(1250, 720)):
        page = PAGE_CLS[kind]()
        page.resize(*size)
        if show:
            page.show()
            pump(30)
        if es is not None:
            page.set_result(es.ev[kind], es.session, es.info.profile, es.seg)
            flush(page)
        made.append(page)
        return page

    yield make
    for p in made:
        p.close()
    pump(40)
    for p in made:
        p.deleteLater()
    pump(30)


def flush(page) -> None:
    for f in page.figures():
        f.flush_draw()
    pump(20)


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
    pump(60)                  # ui/tuning.py 的 QTimer.singleShot(0, …)(表格列高)要在元件還活著時跑完
    for p in made:
        p.deleteLater()
    pump(40)


def run_j1(panel: PidPanel, ld: LogData, timeout_ms: int = 60000) -> None:
    n = panel.job_core.started
    panel.set_logdata(ld)
    assert panel.isVisible()
    assert wait_until(lambda: panel.job_core.started > n, 5000), "分頁顯示著,換 log 之後 J1 應該啟動"
    assert wait_until(lambda: not panel.job_core.active, timeout_ms), "J1 逾時"
    assert panel.last_error == "", panel.last_error
    pump(60)


def show_inner(panel: PidPanel, page, timeout_ms: int = 60000) -> None:
    """切到一個證據頁並等它的背景工作結束、畫完。"""
    job = panel.job_ev[page.kind]
    n = job.started
    panel.tabs.setCurrentWidget(page)
    assert wait_until(lambda: job.started > n, 5000), f"{page.kind} 沒有啟動"
    assert wait_until(lambda: not job.active, timeout_ms), f"{page.kind} 逾時"
    pump(80)
    assert page.data is not None or page.placeholder_text, page.kind
    flush(page)


# ================================================================ 1. 純函式

def test_empty_reason_prefers_the_analyzers_error_then_the_segment_limitations():
    assert ev_mod.empty_reason({"error": "沒有 ANG", "windows": [], "segment_limitations": ["x"]}) == "沒有 ANG"
    assert ev_mod.empty_reason({"windows": [], "segment_limitations": ["沒有 ARM", "沒有起降事件"], "limitations": ["y"]}) == "沒有 ARM；沒有起降事件"
    assert ev_mod.empty_reason({"windows": [], "segment_limitations": [], "limitations": ["SERVO 沒指到"]}) == "SERVO 沒指到"
    assert "沒有可分析的區段" in ev_mod.empty_reason({"windows": []})                     # 分析器什麼都沒說才用通用句
    assert ev_mod.empty_reason({"windows": [{"label": "A"}], "segment_limitations": ["x"]}) is None       # 有視窗 = 有內容


SEG_TAIL = {"segments": [{"kind": "flying", "start_s": 887.2, "end_s": 1270.3, "detail": {"source": "EV 28→17/18", "ground_tail_s": 6.2, "throttle_zero_from_s": 1264.1}},
                         {"kind": "flying", "start_s": 348.8, "end_s": 624.6, "detail": {"source": "EV 28→17/18"}}]}


def test_ground_tail_span_uses_the_same_predicate_as_the_analyzer():
    assert ev_mod.ground_tail_span(887.2, 1270.3, SEG_TAIL) == pytest.approx((1264.1, 1270.3, 6.2))
    assert ev_mod.ground_tail_span(887.2, 1269.5, SEG_TAIL) is not None             # 終點差 ≤ 1 s
    assert ev_mod.ground_tail_span(887.2, 1262.0, SEG_TAIL) is None                 # 視窗在落地之前就結束:不含地面段
    assert ev_mod.ground_tail_span(348.8, 624.6, SEG_TAIL) is None                  # 這次飛行落地偵測正常(沒有 ground_tail_s)
    assert ev_mod.ground_tail_span(1.0, 2.0, None) is None and ev_mod.ground_tail_span(1.0, 2.0, {"segments": []}) is None


def test_lag_tile_only_gives_a_number_when_reliable():
    assert trk_page.lag_text({"lag_s": 0.095, "reliable": True})[:2] == ("95 ms", "實際落後期望")
    val, sub, dim, _tip = trk_page.lag_text({"lag_s": 0.5, "reliable": False, "at_search_edge": True})
    assert val == "—" and dim and "搜尋邊界" in sub
    val, sub, dim, _ = trk_page.lag_text({"lag_s": 0.2, "reliable": False, "corr_at_lag": 0.12})
    assert val == "—" and "0.12" in sub
    val, sub, dim, tip = trk_page.lag_text({"lag_s": None, "reason": "目標 RMS < 3 deg/s，延遲估計不穩定，不報"})
    assert val == "—" and dim and "不穩定" in tip


def test_frame_geometry_of_legacy_quad_x_geometry_block_and_unverified():
    name, motors = mot_page.frame_geometry_of({"frame": {"quad_x": True}})                 # Hero(QuadPlane 現行形狀:沒有 geometry 區塊)
    assert name == "quad X" and [(m, a, d) for m, a, d in motors] == [(1, 45.0, "CCW"), (2, -135.0, "CCW"), (3, -45.0, "CW"), (4, 135.0, "CW")]
    blk = {"geometry": {"verified": True, "name": "hexa X", "motors": {"2": {"angle_deg": -90.0, "direction": "CCW"}, "1": {"angle_deg": 90.0, "direction": "CW"}}}}
    assert mot_page.frame_geometry_of(blk) == ("hexa X", ((1, 90.0, "CW"), (2, -90.0, "CCW")))       # 依馬達編號排序
    assert mot_page.frame_geometry_of({"geometry": {"verified": False, "reason": "x"}}) is None
    assert mot_page.frame_geometry_of({"frame": {"quad_x": False}}) is None and mot_page.frame_geometry_of({}) is None


def test_window_pulses_are_selected_by_onset_and_the_reason_says_where_they_are():
    sp = {"n_events": 2, "events": [{"t_on_s": 10.0, "omega_r_1ps": 1.0}, {"t_on_s": 50.0, "omega_r_1ps": 2.0}]}
    assert [e["t_on_s"] for e in yaw_page.window_pulses(sp, 0.0, 20.0)] == [10.0] and yaw_page.window_pulses(sp, 20.0, 40.0) == ()
    assert yaw_page.window_pulses(None, 0.0, 1.0) == ()
    assert "全部視窗共 2 次" in yaw_page.pulse_reason(sp, 0)
    assert yaw_page.pulse_reason({"n_events": 0, "reason": "沒有偏離中位超過 80 µs 的桿量"}, 0) == "沒有偏離中位超過 80 µs 的桿量"
    assert "RCIN" in yaw_page.pulse_reason(None, 0)


def test_motor_basis_uses_the_output_fraction_when_every_motor_has_it():
    m = {1: {"mean_us": 1500.0, "mean_frac": 0.5}, 2: {"mean_us": 1400.0, "mean_frac": 0.4}}
    assert mot_page.motor_basis(m, [1, 2]) == ("%", {1: 50.0, 2: 40.0})
    del m[2]["mean_frac"]
    assert mot_page.motor_basis(m, [1, 2]) == ("µs", {1: 1500.0, 2: 1400.0})


def test_default_motor_window_is_the_longest_steady_hover():
    ws = [{"label": "VTOL 區段：A", "duration_s": 99.0}, {"label": "steady_hover", "duration_s": 5.0}, {"label": "steady_hover", "duration_s": 20.0}]
    assert mot_page.default_window_index(ws) == 2 and mot_page.default_window_index([ws[0]]) == 0


def test_wrap_text_keeps_every_character_and_respects_the_width():
    t = "沒有單一頻率的擺動可比對（模型預測的擺動沒有出現，或 k 的估計不可採信）"
    w = charts.wrap_text(t, 10.0)
    assert w.replace("\n", "") == t and all(len(line) <= 12 for line in w.split("\n")) and w.count("\n") >= 2


# ================================================================ 2. 背景工作 worker.run_evidence

def _strip(d):          # 比對用:unchanged_after_read 是檔案雜湊檢查,兩次都 True
    return jdump(d)


def test_run_evidence_products_equal_the_headless_api_for_both_vehicle_kinds(synth):
    from pid_advisor import api
    for key in ("qp", "cop_ang"):
        es = synth[key]
        ref = {"rate": api.run_rate(es.info.log).data, "balance": api.run_balance(es.info.log).data, "yaw": api.run_yaw(es.info.log).data}
        for kind in KINDS:
            assert _strip(es.ev[kind].data) == _strip(ref[kind]), (key, kind)                 # 與 api.run_* / CLI 的 JSON 同一份內容
            assert es.ev[kind].level == api.capability(es.info.profile, kind)


def test_run_evidence_reuses_the_segments_and_the_sink_changes_nothing(synth, monkeypatch):
    from pid_advisor import api, balance, rate, segments, yawloop
    es = synth["cop_ang"]
    calls = []
    for mod in (segments, rate, balance, yawloop):
        real = mod.segment if mod is not segments else segments.segment
        monkeypatch.setattr(mod, "segment", (lambda r: lambda *a, **k: (calls.append(1), r(*a, **k))[1])(real))
    for kind in KINDS:
        got = worker.run_evidence(kind, es.info, es.seg, FakeCtx())
        assert got.sink is not None and len(got.sink) >= 1
    assert calls == []                                                                         # 有 seg 就不再 segment()(1 GB 的 log 每次 3.6 s)
    sinkless = api.run_rate(es.info.log, seg=es.seg).data
    assert _strip(sinkless) == _strip(es.ev["rate"].data)                                       # sink 開 == sink 關


def test_run_evidence_sink_arrays_are_what_the_charts_draw(synth):
    es = synth["qp"]
    ev = es.ev["rate"]
    for w in ev.data["windows"]:
        for ax in ("roll", "pitch", "yaw"):
            item = ev.sink.get(("rate", w["label"], ax))
            assert item is not None and not item["arrays"]["t"].flags.writeable and item["meta"]["t0"] == pytest.approx(w["t0"])


def test_run_evidence_cancel_na_and_simulated(synth):
    es = synth["qp"]
    ctx = FakeCtx(cancel_after=0)
    with pytest.raises(JobCancelled):
        worker.run_evidence("rate", es.info, es.seg, ctx)
    with pytest.raises(ValueError):
        worker.run_evidence("tune", es.info, es.seg, FakeCtx())
    # CAPS 不適用的機型:不跑,note 寫原因
    plane = worker.profile_info(es.ld.index, es.ld.path, vehicle="plane")
    got = worker.run_evidence("rate", plane, es.seg, FakeCtx())
    assert got.data is None and got.sink is None and got.note == plane.profile.reason and got.level == "na"
    # 模擬資料(沒有 .bin 位元組):N/A
    sim = SimpleNamespace(log=None, profile=es.info.profile)
    got = worker.run_evidence("yaw", sim, es.seg, FakeCtx())
    assert got.data is None and got.note == worker.NOTE_SIMULATED


def test_run_evidence_explicit_window_is_passed_through(synth):
    es = synth["qp"]
    ev = worker.run_evidence("rate", es.info, es.seg, FakeCtx(), t0=20.0, t1=38.0)
    assert [w["label"] for w in ev.data["windows"]] == ["指定區間"] and (ev.t0, ev.t1) == (20.0, 38.0)
    assert ev.data["windows"][0]["t0"] == 20.0 and ev.sink.get(("rate", "指定區間", "roll")) is not None


def test_advisor_windows_are_the_analyzers_rate_windows(synth):
    for key in ("qp", "cop_ang", "cop_yaw", "qp_yaw"):
        es = synth[key]
        wins = worker.advisor_windows(es.info, es.seg)
        rate = es.ev["rate"].data["windows"]
        assert [(w.label, w.t0, w.t1) for w in wins] == [(w["label"], w["t0"], w["t1"]) for w in rate], key


# ================================================================ 3. 每頁:佔位、圖的數量、延後繪製

@pytest.mark.parametrize("kind", KINDS)
def test_every_page_and_figure_has_placeholder_text_without_data(make_page, kind):
    page = make_page(kind)
    assert page.placeholder_text and page.state is None and page.stack.currentIndex() == 0 and page.data is None
    flush(page)
    for f in page.figures():
        assert len(f.fig.axes) == 1 and any(page.placeholder_text in t.get_text() for t in f.fig.axes[0].texts)          # 每張圖都 show_placeholder
    page.show_pending()
    assert page.placeholder_text == "分析中…"
    page.show_na("原因")
    assert page.state == PT.STATUS_NA and "原因" in page.placeholder_text
    page.show_failure("ValueError: x\ntraceback")
    assert page.state == PT.STATUS_FAIL and page.placeholder_text == "✗  分析失敗:ValueError: x"


def test_figure_axes_counts_after_flush_draw(make_page, synth, hero):
    for es, es_yaw in ((synth["qp"], synth["qp_yaw"]), (hero, hero)):
        t = make_page("rate", es)
        assert len(t.plot.fig.axes) == 2 and len(t.bands.fig.axes) == 1 and len(t.terms.fig.axes) == 2           # 角速度 + 誤差(Sink 沒有 ATT:沒有角度層)
        m = make_page("balance", es)
        assert len(m.frame_plot.fig.axes) == 2 and len(m.bars.fig.axes) == 1 and len(m.terms.fig.axes) == 2     # 機架圖 + 色階
        y = make_page("yaw", es_yaw)
        assert len(y.plot.fig.axes) == 6                                                                           # 誤差、自相關、f_n、ζ、ω_r、敏感度


@pytest.mark.parametrize("kind", KINDS)
def test_hidden_behind_another_tab_draws_only_when_shown(make_page, synth, kind, qapp):
    es = synth["cop_ang"] if kind != "balance" else synth["qp"]
    host = QTabWidget()
    host.addTab(QLabel("其他分頁"), "地圖")
    page = PAGE_CLS[kind]()
    host.addTab(page, "PID")
    host.resize(1250, 740)
    host.show()
    pump(80)
    page.set_result(es.ev[kind], es.session, es.info.profile, es.seg)
    assert any(f.has_pending_draw() for f in page.figures())                                                      # 藏著:延後
    host.setCurrentIndex(1)
    pump(150)
    assert not any(f.has_pending_draw() for f in page.figures())                                                  # 顯示後畫完
    assert page.stack.currentIndex() == 1 and all(len(f.fig.axes) >= 1 for f in page.figures()) and page.data is not None
    host.close()


def test_page_is_a_real_tab_child_and_emits_shown(make_panel):
    p = make_panel()
    for page in p.evidence_pages.values():
        assert p.tabs.indexOf(page) >= 0 and page.parent() is p.tabs.widget(0).parent()
    got = []
    p.page_yaw.shown.connect(lambda: got.append(1))
    p.tabs.setCurrentWidget(p.page_yaw)
    pump(60)
    assert got


@pytest.mark.parametrize("key", ["qp_yaw", "cop_ang"])
def test_set_time_is_fast_and_moves_the_cursor(make_page, synth, key):
    es = synth[key]
    for kind in ("rate", "yaw"):
        page = make_page(kind, es)
        w0 = page.windows[page.window_index()]
        ts = np.linspace(w0["t0"] + 0.5, w0["t1"] - 0.5, 200)
        times = []
        for t in ts:
            t_ = time.perf_counter()
            page.set_time(float(t))
            times.append(time.perf_counter() - t_)
        assert float(np.percentile(times, 95)) < 0.015 and max(times) < 0.05, f"{kind} p95 {np.percentile(times, 95) * 1000:.1f} ms"
        assert any(a.get_visible() for a in page.figures()[0]._anim)                                                 # 游標畫在圖上(blit 的 animated artist)
        page.set_time(None)
        assert not any(a.get_visible() for a in page.figures()[0]._anim)
    mp = make_page("balance", es)
    mp.set_time(1.0)                                                                                                  # 馬達頁沒有時間軸:不做任何事、不出錯


def test_tracking_click_emits_absolute_seconds(make_page, synth):
    es = synth["qp"]
    page = make_page("rate", es)
    got = []
    page.seekRequested.connect(got.append)
    page.plot.seeked.emit(123.0)
    assert got == [123.0]
    x_rel = 5.0
    ev = SimpleNamespace(button=1, inaxes=page.plot.fig.axes[0], x=10.0, y=10.0, xdata=x_rel)
    page.plot._on_press(ev)
    page.plot._on_release(ev)
    assert got[-1] == pytest.approx(x_rel + es.session.t_base)                                                       # 圖的橫軸是相對 t_base,發出的是絕對秒


# ================================================================ 4. 圖上的數字 == 分析器 JSON 的數字(rtol 1e-9)

def _allclose(a, b):
    np.testing.assert_allclose(np.asarray(a, float), np.asarray(b, float), rtol=1e-9, atol=0.0, equal_nan=True)


def check_tracking_numbers(page: TrackingPage) -> None:
    ev, data = page.evidence, page.data
    for wi, w in enumerate(data["windows"]):
        page.cmb_window.setCurrentIndex(wi)
        for ax in ("roll", "pitch", "yaw"):
            page.select_axis(ax)
            pump(10)
            flush(page)
            a = w["axes"][ax]
            bd = a["bands"]
            for key in ("actual", "target", "error"):
                _allclose([np.nan if v is None else v for v in bd[key]], page.bands.heights[key])
            pid = a.get("pid")
            if pid:
                _allclose([pid["P_rms"], pid["I_rms"], pid["D_rms"], pid["FF_rms"]], page.terms.heights)
                _allclose(pid["limit_frac"] * 100.0, page.terms.limit_pct)
                _allclose(pid["I_mean"], page.terms.i_mean)
                assert page.tile_limit.lbl_value.text() == f"{pid['limit_frac'] * 100.0:.1f}%" and page.tile_imean.lbl_value.text() == f"{pid['I_mean']:+.3f}"
            rmse = a["tracking"]["rmse"]
            note = next(t.get_text() for t in page.plot.fig.axes[1].texts if t.get_text().startswith("RMSE"))
            assert note == f"RMSE {rmse:.2f} °/s" and page.tile_rmse.lbl_value.text() == f"{rmse:.2f}"           # 不是降採樣陣列算的 RMS
            item = ev.sink.get(("rate", w["label"], ax))["arrays"]
            lines = page.plot._lines
            _allclose(item["des"], lines[0][3])
            _allclose(item["act"], lines[1][3])
            _allclose(np.asarray(item["act"], float) - np.asarray(item["des"], float), lines[2][3])
            _allclose(item["t"], lines[0][1] + page.session.t_base)                                                 # 橫軸 = 絕對秒 − t_base
            lag = a["lag"]
            if lag.get("reliable"):
                assert page.tile_lag.lbl_value.text() == f"{lag['lag_s'] * 1000:.0f} ms"
            else:
                assert page.tile_lag.lbl_value.text() == "—"                                                         # 不可採信:不給數字


def check_motors_numbers(page: MotorsPage) -> None:
    data = page.data
    for wi, w in enumerate(data["windows"]):
        page.cmb_window.setCurrentIndex(wi)
        pump(10)
        flush(page)
        ms = {int(k): v for k, v in w["motors"].items()}
        order = sorted(ms)
        _allclose([ms[m]["mean_us"] for m in order], page.bars.means)
        _allclose([[ms[m]["min_us"], ms[m]["max_us"]] for m in order], page.bars.ranges)
        if page.geometry is not None:
            assert [n for n, _p, _v in page.frame_plot.discs] == [m for m, _a, _d in page.geometry[1]]
            if all(ms[m].get("mean_frac") is not None for m in order):
                _allclose([ms[n]["mean_frac"] * 100.0 for n, _p, _v in page.frame_plot.discs], [v for _n, _p, v in page.frame_plot.discs])
            imb = w.get("imbalance_us")
            if imb is not None:
                for k, v in page.frame_plot.arrows.items():
                    _allclose(imb[k], v)
                assert set(page.frame_plot.arrows) == {k for k in ("front_minus_rear", "right_minus_left", "ccw_minus_cw") if imb.get(k) is not None}
        terms = w["terms"]
        for ax, v in page.terms.i_values.items():
            _allclose(terms[f"{ax}_I_mean"], v)
        tho = next(v for k, v in terms.items() if k.endswith("_tho_mean"))
        thh = next(v for k, v in terms.items() if k.endswith("_thh_mean"))
        _allclose([tho, thh], page.terms.throttle)


def check_yaw_numbers(page: YawPage) -> None:
    data = page.data
    for wi, w in enumerate(data["windows"]):
        page.cmb_window.setCurrentIndex(wi)
        pump(10)
        flush(page)
        if w.get("skipped"):
            assert "all" in page.plot.hatched
            continue
        pl = page.plot
        r, c = w["ringing"], w["cascade"]
        _allclose(r["f_hz"], pl.marks["f_hz"])
        _allclose(r["period_s"], pl.marks["period_s"])
        a = r["acf"]
        if a.get("zeta") is not None:
            _allclose(a["zeta"], pl.marks["zeta"])
            _allclose([a["valley_lag_s"], a["period_from_acf_s"]], [pl.marks["valley_lag_s"], pl.marks["peak_lag_s"]])
        if data["pooled"].get("zeta") is not None:
            _allclose(data["pooled"]["zeta"], pl.marks["zeta_pooled"])
        if "fn" in pl.dumbbells:
            _allclose([c["fn_hz"], c["observed_fn_hz"]], pl.dumbbells["fn"])
            _allclose([c["zeta"], c["observed_zeta_acf"]], pl.dumbbells["zeta"])
        in_win = [e["omega_r_1ps"] for e in (data["stick_pulses"] or {}).get("events", []) if w["t0"] <= e["t_on_s"] <= w["t1"]]
        _allclose(in_win, pl.dots)
        item = page.evidence.sink.get(("yaw", w["label"]))["arrays"]
        line = pl.fig.axes[0].lines
        _allclose(-np.asarray(item["err"], float), line[0].get_ydata())          # 顯示反號:分析器的 yaw 誤差是 DesYaw − Yaw，這一頁與追蹤頁同號(實際 − 期望);幅度逐點相同
        _allclose(-np.asarray(item["err_bp"], float), line[1].get_ydata())
        assert f"誤差(實際 {charts.MINUS} 期望)" in charts.figure_texts(pl.fig)
        acf = page.evidence.sink.get(("yaw_acf", w["label"]))["arrays"]
        _allclose(acf["acf"], pl.fig.axes[1].lines[0].get_ydata())
        if not pl.hatched.get("sensitivity") and c.get("sensitivity"):
            grid_text = sorted(t.get_text() for t in pl.fig.axes[5].texts if re.fullmatch(r"\d\.\d\d", t.get_text()))
            assert grid_text == sorted(f"{r_['zeta']:.2f}" for r_ in c["sensitivity"]["rows"])


@pytest.mark.parametrize("key", ["qp", "cop_ang", "qp_yaw", "cop_yaw"])
def test_chart_numbers_equal_analyzer_numbers_on_synthetic_logs(make_page, synth, key):
    es = synth[key]
    if es.ev["rate"].data and es.ev["rate"].data["windows"]:
        check_tracking_numbers(make_page("rate", es))
    if es.ev["balance"].data and es.ev["balance"].data["windows"]:
        check_motors_numbers(make_page("balance", es))
    if es.ev["yaw"].data and es.ev["yaw"].data["windows"]:
        check_yaw_numbers(make_page("yaw", es))


def test_chart_numbers_equal_analyzer_numbers_on_the_real_hero_log(make_page, hero):
    check_tracking_numbers(make_page("rate", hero))
    check_motors_numbers(make_page("balance", hero))
    check_yaw_numbers(make_page("yaw", hero))


def test_chart_numbers_equal_analyzer_numbers_on_real_log_124(make_page, l124):
    check_tracking_numbers(make_page("rate", l124))
    check_motors_numbers(make_page("balance", l124))
    check_yaw_numbers(make_page("yaw", l124))


# ================================================================ 5. 馬達頁

def test_motors_page_draws_four_discs_for_hero_quad_x(make_page, hero):
    page = make_page("balance", hero)
    assert page.geometry[0] == "quad X" and page.disc_count() == 4 and [c.text() for c in page.chip_labels] == ["quad X"]
    assert page.state == STATUS_DONE and page.state_tip == ""                         # 沒有旗標 = 『已分析』(中性)，不是『正常』
    w = page.windows[page.window_index()]
    assert w["label"] == "steady_hover" and w["duration_s"] == max(x["duration_s"] for x in page.windows if x["label"] == "steady_hover")       # 預設 = 最長的懸停
    assert set(page.frame_plot.arrows) == {"front_minus_rear", "right_minus_left", "ccw_minus_cw"}
    agg = hero.ev["balance"].data["steady_hover_weighted"]["imbalance_us"]                                          # 分析器的加權數字(F−R −156、R−L +117、CCW−CW −53)
    assert agg["front_minus_rear"] == pytest.approx(-156.08, abs=0.01) and agg["right_minus_left"] == pytest.approx(117.06, abs=0.01)


def test_motors_page_draws_six_discs_for_log_124_hexa_x(make_page, l124):
    page = make_page("balance", l124)
    assert page.geometry[0] == "hexa X" and page.disc_count() == 6 and len(page.bars.means) == 6
    w = page.windows[page.window_index()]
    assert w["label"] == "steady_hover" and sorted(int(k) for k in w["motors"]) == [1, 2, 3, 4, 5, 6]


def test_motors_page_unknown_frame_has_only_bars_and_a_geometry_not_verified_chip(make_page, synth):
    es = synth["cop_y3"]
    assert es.ev["balance"].data["geometry"]["verified"] is False and es.ev["balance"].data["windows"]
    page = make_page("balance", es)
    assert page.geometry is None and page.disc_count() == 0 and page.frame_plot.arrows == {}
    assert len(page.bars.means) == 6 and len(page.bars.fig.axes) == 1                                                  # 逐顆長條仍在
    assert any(c.text() == "▲ 幾何未查證" for c in page.chip_labels)
    assert page.state == PT.STATUS_WARN and "幾何未查證" in page.state_tip
    assert len(page.frame_plot.fig.axes) == 1 and any("幾何未查證" in t.get_text() for t in page.frame_plot.fig.axes[0].texts)          # 機架圖位置是斜線佔位
    assert not any("前" in t for t in charts.figure_texts(page.frame_plot.fig))                                         # 沒有任何不平衡箭頭或標示


def test_motors_page_follows_the_selected_window_and_chips(make_page, l124):
    page = make_page("balance", l124)
    tail = [i for i, w in enumerate(page.windows) if i in l124.ev["balance"].notes]
    assert tail and page.windows[tail[0]]["label"] == "飛行區段：LOITER #2"                                              # log 124 飛行 2 的飛行區段含落地尾巴
    page.cmb_window.setCurrentIndex(tail[0])
    pump(20)
    assert any(c.text().startswith("▲ 視窗含落地") for c in page.chip_labels)
    assert any(c.toolTip() == l124.ev["balance"].notes[tail[0]] for c in page.chip_labels)                              # tooltip = 分析器 rate.tail_note 的原文
    page.cmb_window.setCurrentIndex(0)
    pump(20)
    assert not any(c.text().startswith("▲ 視窗含落地") for c in page.chip_labels)
    assert page.state == PT.STATUS_WARN and "飛行區段：LOITER #2" in page.state_tip


# ================================================================ 6. Yaw 頁

def test_yaw_page_shows_the_hero_ringing(make_page, hero):
    page = make_page("yaw", hero)
    d = hero.ev["yaw"].data
    assert [w["label"] for w in d["windows"]] == ["QSTABILIZE", "QHOVER", "QLOITER", "QLOITER #2"] and page.chip_labels == []
    assert page.state == PT.STATUS_WARN and page.state_tip.count("分析器旗標『擺動』") == 4          # 分析器旗標了四個視窗的擺動:分頁標籤是 ▲，不是綠色的『正常』
    fs = []
    for i in range(4):
        page.cmb_window.setCurrentIndex(i)
        pump(20)
        flush(page)
        fs.append(page.plot.marks["f_hz"])
        assert d["windows"][i]["ringing"]["single_tone"] and page.view.preliminary is False
    assert 0.195 <= min(fs) and max(fs) <= 0.2445                                                                       # 0.195–0.244 Hz
    assert page.plot.marks["zeta_pooled"] == pytest.approx(0.175, abs=0.001) and d["pooled"]["reliable"]                  # 合併 ζ 0.175(可採信)
    texts = " ".join(charts.figure_texts(page.plot.fig))
    assert "合併 ζ 0.175" in texts and "週期" in texts and "不可採信" not in texts
    assert not page.plot.hatched.get("fn") and not page.plot.hatched.get("sensitivity")


def test_yaw_page_marks_unreliable_zeta_when_fewer_than_six_periods(make_page, hero):
    page = make_page("yaw", hero)
    i = next(i for i, w in enumerate(page.windows) if not w["ringing"]["acf"]["reliable"])                              # QHOVER:5.9 個週期
    page.cmb_window.setCurrentIndex(i)
    pump(20)
    flush(page)
    assert "acf_zeta" in page.plot.hatched and "cycles 5.9 < 6" in page.plot.hatched["acf_zeta"]
    assert any("週期數 5.9 < 6" in t for t in charts.figure_texts(page.plot.fig))


def test_yaw_page_log_124_flight_1_shows_the_zero_pulses_placeholder_and_no_model_result(make_page, l124):
    page = make_page("yaw", l124)
    w = page.windows[page.window_index()]
    assert w["label"] == "LOITER" and page.view.pulses == () and page.plot.dots == []
    assert page.plot.hatched["pulses"].startswith("這個視窗內沒有脈衝") and any("桿脈衝 0 次" in t for t in charts.figure_texts(page.plot.fig))
    reason = w["cascade"]["not_applicable_reason"]
    assert w["cascade"]["applicable"] is False and page.plot.hatched["fn"] == reason == page.plot.hatched["zeta"]          # 模型比對不適用:啞鈴畫斜線 + 分析器的原因
    assert page.plot.hatched["sensitivity"] == reason                                                                    # 敏感度格是用不可採信的 k 算的:灰階 + 斜線,不是結果
    assert "fn" not in page.plot.dumbbells and not w["ringing"]["single_tone"]
    assert "acf_zeta" in page.plot.hatched and "not single tone" == page.plot.hatched["acf_zeta"]                       # 沒有單一頻率:ζ 不是擺動的阻尼
    assert any(c.text() == "初步" for c in page.chip_labels) and page.state == PT.STATUS_WARN                              # 多旋翼整頁『初步』
    assert not any("桿脈衝" in c.text() for c in page.chip_labels)                                                        # 飛行 1 沒有脈衝:沒有『擺動來自脈衝』警告


def test_yaw_page_log_124_flight_2_warns_the_tone_may_come_from_the_two_pulses_and_the_ground_tail(make_page, l124):
    page = make_page("yaw", l124)
    page.cmb_window.setCurrentIndex(1)
    pump(20)
    flush(page)
    w = page.windows[1]
    assert w["label"] == "LOITER #2" and len(page.view.pulses) == 2 and w["ringing"]["single_tone"]
    texts = [c.text() for c in page.chip_labels]
    assert "初步" in texts and "▲ 擺動可能來自 2 次桿脈衝" in texts
    assert not any(t.startswith("▲ 視窗含落地") for t in texts) and not w.get("window_note")                           # yaw 視窗已被油門修掉落地尾段(1264.7 s 結束):沒有地面段可警告
    chip = next(c for c in page.chip_labels if "桿脈衝" in c.text())
    assert "分不開" in chip.toolTip() and "持續振鈴" in chip.toolTip()
    assert page.plot.hatched.get("pulses") is None and len(page.plot.dots) == 2
    assert any("初步" in t for t in charts.figure_texts(page.plot.fig))                                                   # 『說得通』旁邊也寫初步


def test_yaw_page_without_ang_shows_the_analyzers_reason(make_page, synth):
    es = synth["cop"]
    d = es.ev["yaw"].data
    assert "ANG" in d["error"] and d["windows"] == []
    page = make_page("yaw", es)
    assert page.state == PT.STATUS_NA and "ANG" in page.placeholder_text and d["error"] in page.placeholder_text         # 缺 ANG:整頁佔位,原因取自分析器
    assert len(page.plot.fig.axes) == 1


def test_yaw_page_synthetic_quadplane_and_copter_with_pulses(make_page, synth):
    qp = make_page("yaw", synth["qp_yaw"])
    assert qp.view.preliminary is False and not any(c.text() == "初步" for c in qp.chip_labels)
    cp = make_page("yaw", synth["cop_yaw"])
    assert cp.view.preliminary is True and any(c.text() == "初步" for c in cp.chip_labels)
    assert len(cp.view.pulses) >= 1 and any("桿脈衝" in c.text() for c in cp.chip_labels) == bool(cp.view.ring.get("single_tone"))


@pytest.mark.skipif(not real_logs.present("121"), reason="沒有 output/00000121.BIN")
def test_yaw_page_log_121_sensitivity_grid_is_hatched_with_the_reason_not_a_result(make_page, qapp):
    """log 121(1 GB):k = 105、相關 0.43,模型比對不適用 → 敏感度格灰階 + 斜線 + 原因,不是結果。"""
    from pid_advisor.dflog import DataFlashLog
    from ui.pid.session import ProfileInfo
    from pid_advisor import api
    log = DataFlashLog(real_logs.require("121"))
    try:
        info = ProfileInfo(log.profile, "", False, False, log)
        seg = api.run_segments(log).data
        ev = worker.run_evidence("yaw", info, seg, FakeCtx())
    finally:
        log.close()
    w = ev.data["windows"][0]
    k = w["authority"]["regression"]
    assert w["label"] == "LOITER" and k["k_dps2"] == pytest.approx(105, abs=1) and k["corr"] == pytest.approx(0.43, abs=0.01) and w["cascade"]["applicable"] is False
    page = make_page("yaw")
    page.set_result(ev, SimpleNamespace(t_base=8.179, span_text=lambda a, b: f"{a:.0f}–{b:.0f}"), info.profile, seg)
    flush(page)
    reason = w["cascade"]["not_applicable_reason"]
    assert page.plot.hatched["sensitivity"] == reason == page.plot.hatched["fn"]
    assert page.plot.view.pulses == () and "初步" in [c.text() for c in page.chip_labels]
    assert len(w["cascade"]["sensitivity"]["rows"]) == 12                                                                # 表本身仍在分析器的輸出裡(只是頁面不把它當結果)
    skipped = next(i for i, x in enumerate(page.windows) if x.get("skipped"))                                           # 2 s 的 LAND 視窗被分析器略過:整張圖畫斜線 + 原因
    page.cmb_window.setCurrentIndex(skipped)
    pump(20)
    flush(page)
    assert page.windows[skipped]["label"] == "LAND" and "all" in page.plot.hatched and "15 s" in page.plot.hatched["all"] and len(page.plot.fig.axes) == 1


# ================================================================ 7. 誠實性:地面段警告、初步、空結果的真正原因

def test_tracking_page_warns_when_the_window_includes_the_ground_tail(make_page, l124):
    page = make_page("rate", l124)
    assert page.windows[0]["label"] == "LOITER" and not page.windows[0].get("window_note") and not any(c.text().startswith("▲ 視窗含落地") for c in page.chip_labels)
    assert "初步" in [c.text() for c in page.chip_labels] and "EV 28→17/18" in [c.text() for c in page.chip_labels]
    page.cmb_window.setCurrentIndex(1)
    pump(20)
    flush(page)
    w = page.windows[1]
    assert w["label"] == "LOITER #2" and "落地偵測缺失" in w["window_note"]
    g = next(c for c in page.chip_labels if c.text().startswith("▲ 視窗含落地"))
    assert g.toolTip() == w["window_note"] and "6 s" in g.text()                                                          # 原文在 tooltip;chip 寫地面段秒數
    span = ev_mod.ground_tail_span(w["t0"], w["t1"], l124.seg)
    assert span is not None and span[2] == pytest.approx(6.2, abs=0.05)
    hatched = [p for a in page.plot.fig.axes for p in a.patches if p.get_hatch()]
    assert len(hatched) == 2 and any("落地段" in t.get_text() for t in page.plot.fig.axes[0].texts)                       # 圖上畫落地段斜線
    page.select_axis("roll")
    assert float(page.tile_rmse.lbl_value.text()) == pytest.approx(22.44, abs=0.01)                                       # roll RMSE 膨脹約 6 倍(飛行 1 是 3.38)
    page.cmb_window.setCurrentIndex(0)
    pump(20)
    assert float(page.tile_rmse.lbl_value.text()) == pytest.approx(3.38, abs=0.01)
    assert page.state == PT.STATUS_WARN and "LOITER #2" in page.state_tip


def test_tail_span_exists_exactly_for_the_windows_the_analyzer_warns_about(l124):
    from pid_advisor import rate
    for kind in ("rate", "yaw"):
        for w in l124.ev[kind].data["windows"]:
            assert bool(ev_mod.ground_tail_span(w["t0"], w["t1"], l124.seg)) == bool(rate.tail_note(w["t0"], w["t1"], l124.seg)), (kind, w["label"])
    for i, w in enumerate(l124.ev["balance"].data["windows"]):
        assert (i in l124.ev["balance"].notes) == bool(ev_mod.ground_tail_span(w["t0"], w["t1"], l124.seg)), w["label"]


def test_copter_pages_carry_the_preliminary_chip_and_quadplane_does_not(make_page, hero, l124):
    assert "初步" in [c.text() for c in make_page("rate", l124).chip_labels] and "初步" in [c.text() for c in make_page("yaw", l124).chip_labels]
    assert "初步" not in [c.text() for c in make_page("balance", l124).chip_labels]                                        # CAPS:balance 對多旋翼是 full
    assert not any(c.text() == "初步" for p in (make_page("rate", hero), make_page("yaw", hero)) for c in p.chip_labels)
    tip = next(c for c in make_page("yaw", l124).chip_labels if c.text() == "初步").toolTip()
    assert "多旋翼" in tip and "未驗證" in tip


@pytest.mark.parametrize("kind", KINDS)
def test_empty_results_show_the_real_reason_not_a_generic_message(make_page, synth, kind):
    es = synth["qp"]
    reasons = ["沒有 ARM 也沒有 EV 10／11 解鎖事件：無法切出解鎖區間", "沒有解鎖/起飛證據,請用 --t0/--t1 指定"]
    for data in ({"windows": [], "segment_limitations": reasons}, {"windows": [], "limitations": reasons[:1]}):
        ev = Evidence(kind, dict(data), None)
        page = make_page(kind)
        page.set_result(ev, es.session, es.info.profile, es.seg)
        assert page.state == PT.STATUS_NA and reasons[0] in page.placeholder_text and page.state_tip.startswith(reasons[0])
        assert "沒有可分析的區段" not in page.placeholder_text
    page = make_page(kind)
    page.set_result(Evidence(kind, note="固定翼：沒有多旋翼姿態控制器可調"), es.session, es.info.profile, es.seg)
    assert page.state == PT.STATUS_NA and "固定翼" in page.placeholder_text


# ================================================================ 8. 文字預算(header 以外)

@pytest.mark.parametrize("name,limit", [("hero", 320), ("l124", 420)])
def test_per_page_text_budget_is_small(make_page, request, name, limit):
    es = request.getfixturevalue(name)
    seen = {}
    for kind in KINDS:
        page = make_page(kind, es)
        for wi in range(len(page.windows)):
            page.cmb_window.setCurrentIndex(wi)
            pump(10)
            flush(page)
            seen[(kind, wi)] = nonspace(page.texts())
    worst = {k: v for k, v in seen.items() if v > limit}
    assert not worst, f"圖頁文字超過預算 {limit}(非空白字元):{worst};全部 {seen}"
    assert max(seen.values()) > 100                                                                                     # 預算測試本身有東西可數(不是量到空字串)


def test_page_text_helpers_ignore_hidden_placeholder_state(make_page):
    page = make_page("rate")
    assert page.texts() == [page.lbl_placeholder.text()]


# ================================================================ 9. 面板:順序、惰性啟動、鍵、advisor 視窗、重新分析

def test_inner_tab_order_and_glyphs(make_panel, synth):
    p = make_panel(inner=None)
    assert [p.tabs.tabText(i) for i in range(p.tabs.count())] == ["看板", "摘要", "判讀", "事件", "盤點", "調參", "追蹤", "馬達", "Yaw", "參數", "比較", "報告"]
    assert p.tabs.currentWidget() is p.page_board                                                                       # 改版計畫 2:看板是預設頁(原 D1 的摘要改由「頁面 ▾」切換)
    assert p.page_tracking.kind == "rate" and p.page_motors.kind == "balance" and p.page_yaw.kind == "yaw"
    assert all(p._glyphs[page].state is None for page in p.evidence_pages.values())
    for page in p.evidence_pages.values():
        assert "載入 log" in page.placeholder_text and page.state is None


def test_evidence_jobs_start_only_when_their_page_is_shown_and_only_once(make_panel, synth, monkeypatch):
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    assert all(j.started == 0 for j in p.job_ev.values()) and p.tabs.currentWidget() is p.page_events              # J1 完成、頁面沒開:證據工作一個都沒啟動
    assert all(page.placeholder_text == "切到這個分頁時開始分析" for page in p.evidence_pages.values())
    show_inner(p, p.page_tracking)
    assert p.job_ev["rate"].started == 1 and p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0       # 只有被打開的那一頁
    assert p.page_tracking.data is not None and p.page_tracking.state in (STATUS_DONE, PT.STATUS_WARN)
    p.tabs.setCurrentWidget(p.tuning)
    p.tabs.setCurrentWidget(p.page_tracking)
    pump(80)
    assert p.job_ev["rate"].started == 1                                                                                # 再次顯示:同一個鍵,不重做
    show_inner(p, p.page_yaw)
    show_inner(p, p.page_motors)
    assert [p.job_ev[k].started for k in KINDS] == [1, 1, 1] and p._glyphs[p.page_motors].state is not None
    assert not p.header.lbl_busy.isVisible()


def test_evidence_waits_for_the_segments_and_never_starts_while_the_panel_is_hidden(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.segments_product

    def slow(info):
        gate.wait(10)
        return real(info)

    monkeypatch.setattr(worker, "segments_product", slow)
    p = make_panel(show=False)
    p.tabs.setCurrentWidget(p.page_tracking)
    p.set_logdata(synth["qp"].ld)
    pump(80)
    assert p.job_core.started == 0 and p.job_ev["rate"].started == 0                                                    # 面板藏著:什麼都不啟動
    p.show()
    assert wait_until(lambda: p.job_core.started == 1, 5000)
    assert p.page_tracking.isVisible()
    pump(150)
    assert p.job_ev["rate"].started == 0 and p.page_tracking.placeholder_text == "分析中…"                              # 事件切段還沒回來:等它
    gate.set()
    assert wait_until(lambda: p.job_ev["rate"].started == 1 and not p.job_ev["rate"].active, 30000)                  # 回來之後這一頁(正顯示著)自動啟動
    pump(100)
    assert p.page_tracking.data is not None and p.job_ev["balance"].started == 0


def test_changing_the_log_invalidates_evidence_and_drops_stale_results(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    p.tabs.setCurrentWidget(p.page_tracking)
    assert wait_until(lambda: p.job_ev["rate"].started == 1, 5000) and p.job_ev["rate"].active
    assert p.header.lbl_busy.isVisible() and p.header.lbl_busy.text() == "分析中 追蹤"                                     # 忙碌條寫是哪一頁在算
    p.set_logdata(synth["cop_ang"].ld)                                                                                 # 換 log:作廢
    assert not p.job_ev["rate"].active and p.page_tracking.placeholder_text and p.page_tracking.data is None
    gate.set()
    pump(300)
    d = p.page_tracking.data
    assert d is None or d["file"] == str(synth["paths"]["cop_ang"])                                                    # 舊 log(QuadPlane)的結果沒有畫上來;新 log 的結果可以(頁面正顯示著,J1 回來後自動啟動)
    assert wait_until(lambda: p.job_core.started >= 2 and not p.job_core.active, 30000)
    pump(100)


def test_close_stops_the_evidence_threads(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    p.tabs.setCurrentWidget(p.page_yaw)
    assert wait_until(lambda: p.job_ev["yaw"].started == 1 and p.job_ev["yaw"].is_alive(), 5000)
    gate.set()
    p.shutdown()
    assert wait_until(lambda: not any(j.is_alive() for j in p.job_ev.values()), 5000)


def test_segment_runs_once_and_the_index_is_opened_once_through_every_page(make_panel, tmp_path, monkeypatch):
    from pid_advisor import balance, rate, segments, yawloop
    opens, calls = [], []
    real_open = LogIndex.open.__func__

    def counting(cls, path, *a, **k):
        opens.append(str(path))
        return real_open(cls, path, *a, **k)

    monkeypatch.setattr(LogIndex, "open", classmethod(counting))
    path = dfsynth.make_copter_flight(tmp_path / "one.BIN", ang=True)
    ld = logdata_of(path)
    assert opens == [str(path)]
    for mod in (segments, rate, balance, yawloop):
        real_seg = mod.segment if mod is not segments else segments.segment
        monkeypatch.setattr(mod, "segment", (lambda r: lambda *a, **k: (calls.append(1), r(*a, **k))[1])(real_seg))
    p = make_panel()
    run_j1(p, ld)
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        show_inner(p, page)
    assert len(calls) == 1                                                                                              # J1 算一次;J2 / J3 / J4 重用
    assert opens == [str(path)] and p.profile_info.log._ix() is ld.index


def test_advisor_windows_are_in_the_range_selector_and_drive_window_requests(make_panel, synth):
    p = make_panel()
    ld = synth["qp"].ld
    run_j1(p, ld)
    s = p.session
    items = p.header.advisor_items()
    rate = synth["qp"].ev["rate"].data["windows"]
    assert [i[0] for i in items] == [f"{w['label']} {s.span_text(w['t0'], w['t1'])}" for w in rate] and len(items) == 2                  # 'QSTABILIZE 0:15–…'
    assert [(a, b) for _t, a, b in items] == [(w["t0"], w["t1"]) for w in rate]                                               # 絕對秒
    got = []
    p.windowRequested.connect(lambda a, b: got.append((a, b)))
    idx = [i for i in range(p.header.cmb_range.count()) if p.header.cmb_range.itemText(i) == items[1][0]][0]
    p.header.cmb_range.setCurrentIndex(idx)
    p.header.cmb_range.activated.emit(idx)
    assert got == [(items[1][1], items[1][2])]
    p.set_window(items[1][1], items[1][2])
    assert p.header.cmb_range.currentIndex() == idx and p.header.range_kind() == "advisor"                                # 側欄回報同一個起訖 → 選單停在它
    p.set_window(items[1][1] + 3.0, items[1][2])
    assert p.header.range_kind() == "custom"
    order = [p.header._ranges[i][0] for i in range(p.header.cmb_range.count())]
    assert order == ["whole", *["arm"] * len(s.arm), "advisor", "advisor", "custom"]                                         # 順序:整份 | ARM | advisor 視窗 | 自訂


def test_copter_advisor_windows_use_the_copter_mode_names(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["cop_ang"].ld)
    names = [t.split(" ")[0] for t, _a, _b in p.header.advisor_items()]
    assert names == ["STABILIZE", "LOITER", "LAND"]                                                                      # Copter 的 0 / 5 / 9(Plane 的表會是 MANUAL / LOITER / FBWA…)


def test_range_selector_window_selects_the_same_window_in_the_pages(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["cop_ang"].ld)
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        show_inner(p, page)
    items = p.header.advisor_items()
    t0, t1 = items[1][1], items[1][2]                                                                                    # LOITER(STABILIZE / LOITER / LAND)
    p.set_window(t0, t1)
    pump(40)
    assert p.page_tracking.window_index() == 1 and p.page_yaw.windows[p.page_yaw.window_index()]["label"] == "LOITER"
    p.set_window(t0 + 1.0, t1 - 1.0)                                                                                     # 不等於任何視窗:維持原樣
    assert p.page_tracking.window_index() == 1
    p.set_window(items[0][1], items[0][2])
    assert p.page_tracking.window_index() == 0


def test_reanalyze_with_a_custom_range_recomputes_the_visited_page_for_that_range(make_panel, synth):
    p = make_panel()
    ld = synth["qp"].ld
    run_j1(p, ld)
    show_inner(p, p.page_tracking)
    assert p.page_tracking.evidence.t0 is None
    a, b = 20.0, 38.0
    p.set_window(a, b)
    assert p.header.range_kind() == "custom"
    n = p.job_ev["rate"].started
    p.header.btn_reanalyze.click()
    assert wait_until(lambda: p.job_ev["rate"].started > n and not p.job_ev["rate"].active, 30000)
    pump(100)
    ev = p.page_tracking.evidence
    assert (ev.t0, ev.t1) == (a, b) and [w["label"] for w in p.page_tracking.windows] == ["指定區間"] and "指定區間" in [c.text() for c in p.page_tracking.chip_labels]
    p.set_window(0.0 + ld.t_base, ld.t_last)                                                                             # 整份 log 再按:回到預設視窗
    p.header.btn_reanalyze.click()
    assert wait_until(lambda: p.job_ev["rate"].started > n + 1 and not p.job_ev["rate"].active, 30000)
    pump(100)
    assert p.page_tracking.evidence.t0 is None and len(p.page_tracking.windows) == 2


def test_simulated_data_and_unsupported_vehicles_show_na_on_every_evidence_page(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    p.set_vehicle_override("plane")
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "plane" and not p.job_core.active, 30000)
    pump(100)
    for page in p.evidence_pages.values():
        assert page.state == PT.STATUS_NA and p.profile_info.profile.reason in page.placeholder_text and p.job_ev[page.kind].started == 0
    p.set_vehicle_override(None)
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "quadplane" and not p.job_core.active, 30000)
    pump(100)
    show_inner(p, p.page_motors)
    assert p.page_motors.data is not None


def test_main_window_range_selector_to_pages(synth, qapp):
    w = MainWindow()
    w.resize(1500, 980)
    w.show()
    pump(300)
    try:
        ld = synth["qp"].ld
        w.set_logdata(ld)
        pump(250)
        w.p_pid.tabs.setCurrentWidget(w.p_pid.page_events)                  # D1:摘要頁顯示著會啟動追蹤分析;先切到事件頁,下面的 show_inner 才看得到『追蹤頁啟動』
        w.tabs.setCurrentWidget(w.p_pid)
        assert wait_until(lambda: not w.p_pid.job_core.active, 30000)
        show_inner(w.p_pid, w.p_pid.page_tracking)
        items = w.p_pid.header.advisor_items()
        idx = [i for i in range(w.p_pid.header.cmb_range.count()) if w.p_pid.header.cmb_range.itemText(i) == items[1][0]][0]
        w.p_pid.header.cmb_range.setCurrentIndex(idx)
        w.p_pid.header.cmb_range.activated.emit(idx)
        pump(300)
        assert w.spn_t0.value() == pytest.approx(items[1][1] - ld.t_base, abs=0.06) and w.spn_t1.value() == pytest.approx(items[1][2] - ld.t_base, abs=0.06)
        assert w.p_pid.header.range_kind() == "advisor" and w.p_pid.page_tracking.window_index() == 1                     # 側欄 → 範圍選擇器 → 頁面視窗都跟著
        assert w.tabs.count() == 19 and w.tabs.tabText(1) == "PID 調參"
        w.p_pid.tabs.setCurrentWidget(w.p_pid.page_tracking)
        t = ld.t_base + 4.0
        w._on_time(t)
        assert w.p_pid._t == t
    finally:
        w.close()
        pump(100)


# ================================================================ 10. 真實 log

def test_real_hero_panel_flow_advisor_windows_and_pages(make_panel, hero):
    p = make_panel()
    run_j1(p, hero.ld)
    items = p.header.advisor_items()
    assert [t for t, _a, _b in items] == ["QSTABILIZE 0:01–0:42", "QHOVER 0:42–1:09", "QLOITER 1:09–1:59", "QLOITER #2 3:23–4:21"]     # 相對 log 起點(t_base 62.19 s)的 m:ss
    assert [(a, b) for _t, a, b in items] == [(w["t0"], w["t1"]) for w in hero.ev["rate"].data["windows"]]
    assert items[0][1] == pytest.approx(63.31, abs=0.01) and items[3][2] == pytest.approx(323.51, abs=0.01)                                  # 絕對 log 秒
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        show_inner(p, page)
        assert page.data is not None, page.kind
        assert page.state == (PT.STATUS_WARN if page.kind == "yaw" else STATUS_DONE), page.kind          # Hero:yaw 被旗標擺動 → ▲;追蹤 / 馬達沒有旗標 → 中性的『已分析』
    assert p.page_tracking.cmb_window.itemText(0) == "QSTABILIZE 0:01–0:42"
    assert p.page_motors.disc_count() == 4 and p.page_yaw.plot.marks["zeta_pooled"] == pytest.approx(0.175, abs=0.001)


def test_real_124_panel_flow_copter_names_and_first_picture_time(make_panel, l124):
    p = make_panel()
    t0 = time.perf_counter()
    run_j1(p, l124.ld, timeout_ms=120000)
    assert [t for t, _a, _b in p.header.advisor_items()] == ["LOITER 5:41–10:16", "LOITER #2 14:39–21:02"]                                   # 絕不是 Plane 的模式表
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        t1 = time.perf_counter()
        show_inner(p, page, timeout_ms=120000)
        assert page.data is not None and page.state == PT.STATUS_WARN, page.kind                                                           # 124:初步 / 落地段 → ▲
        assert time.perf_counter() - t1 < 20.0, f"{page.kind} 太慢"
    assert p.page_motors.disc_count() == 6
    assert time.perf_counter() - t0 < 90.0


def test_real_124_gui_thread_stall_while_the_evidence_workers_run(make_panel, l124, capsys, record_property):
    """J2 / J3 / J4 在 log 124 上的 GUI 執行緒停頓:5 ms 計時器量相鄰兩次觸發的最大間隔,分成『背景工作執行期間』(GIL 競爭造成的)與『結果到達後的畫圖』(matplotlib 在 GUI 執行緒畫 3–4 張圖)。
    數字記錄下來,不當嚴格的 pass / fail(只擋『卡死』)；工作函式的迴圈不需要讓步。"""
    p = make_panel()
    run_j1(p, l124.ld, timeout_ms=120000)
    stamps: list[tuple[float, float]] = []
    last = [time.perf_counter()]

    def tick():
        now = time.perf_counter()
        stamps.append((now, now - last[0]))
        last[0] = now

    timer = QTimer()
    timer.setInterval(5)
    timer.timeout.connect(tick)
    timer.start()
    msgs = []
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        job = p.job_ev[page.kind]
        p.tabs.setCurrentWidget(page)
        pump(30)
        stamps.clear()
        last[0] = time.perf_counter()
        done_at: list[float] = []
        job.done.connect(lambda *a, d=done_at: d.append(time.perf_counter()))
        t0 = time.perf_counter()
        assert wait_until(lambda: job.started > 0 and not job.active, 120000)
        pump(250)
        flush(page)
        assert done_at, page.kind
        during = [g for t, g in stamps if t < done_at[0]]
        after = [g for t, g in stamps if t >= done_at[0]]
        worker_gap, draw_gap = (max(during) if during else 0.0) * 1000, max(after) * 1000
        record_property(f"gui_stall_ms_{page.kind}", round(worker_gap))
        record_property(f"gui_draw_ms_{page.kind}", round(draw_gap))
        msgs.append(f"{page.kind} 工作 {done_at[0] - t0:.2f} s、工作期間最長停頓 {worker_gap:.0f} ms、結果畫圖最長停頓 {draw_gap:.0f} ms")
        assert worker_gap < 1000 and draw_gap < 1000, msgs[-1]
    timer.stop()
    with capsys.disabled():
        print("\nlog 124 證據頁:" + ";".join(msgs))


def test_real_ground_log_117_shows_na_with_reasons_on_every_evidence_page_and_does_not_crash(make_panel):
    path = real_logs.require("117")
    p = make_panel()
    run_j1(p, logio.load_bin(str(path)), timeout_ms=120000)
    assert p.header.advisor_items() == []                                                                                # 沒有空中證據:沒有 advisor 視窗
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        show_inner(p, page, timeout_ms=120000)
        flush(page)
        assert page.state == PT.STATUS_NA and page.data is None, page.kind
        assert "沒有 ARM 也沒有 EV 10／11 解鎖事件" in page.placeholder_text and "沒有解鎖/起飛證據" in page.placeholder_text        # 分析器的 segment_limitations,不是通用句
        assert all(len(f.fig.axes) == 1 for f in page.figures())
    assert all(p._glyphs[page].state == PT.STATUS_NA for page in p.evidence_pages.values())
    assert p.last_error == ""


def test_ui_pid_page_sources_have_no_prints_and_do_not_import_pid_advisor_at_module_level():
    import ast
    root = Path(__file__).resolve().parents[1] / "ui" / "pid"
    for rel in ("charts.py", "pages/evidence.py", "pages/tracking.py", "pages/motors.py", "pages/yaw.py", "pages/summary.py", "pages/advice.py",
                "pages/params.py", "pages/compare.py", "pages/report.py", "compare_model.py", "exporting.py"):
        src = (root / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"], rel
        for n in tree.body:                                                                                              # 模組層級:不匯入 pid_advisor(匯入它要 1.65 s)
            if isinstance(n, ast.ImportFrom):
                assert not (n.module or "").startswith("pid_advisor"), rel
            if isinstance(n, ast.Import):
                assert not any(a.name.startswith("pid_advisor") for a in n.names), rel



# ================================================================ 11. 第四批審查修正(UX 與執行緒 / 安全)

def _gantt_model(limitation: bool, tail: bool, hollow: bool, profile):
    """手工的事件切段產物:一段 15–65 s 的空中(可帶落地偵測缺失的尾巴)與一個地面 LIMIT(空心)。"""
    flying = {"kind": "flying", "start_s": 15.0, "end_s": 65.0, "detail": {}}
    if tail:
        flying["detail"] = {"ground_tail_s": 6.0, "throttle_zero_from_s": 59.0}
    segs = [flying, {"kind": "mode", "start_s": 15.0, "end_s": 65.0, "detail": {"num": 17}}]
    if hollow:
        segs.append({"kind": "pid_limit", "start_s": 2.0, "end_s": 12.0, "detail": {"message": "PIDR", "in_flight": "否"}})
    seg = {"segments": segs, "limitations": ["落地偵測缺失:油門歸零 6 s 後仍算在空中"] if limitation else [], "config": {}}
    return seg, ev_page.events_model(seg, (), profile)


def test_tab_glyph_vocabulary_has_no_green_ok_and_never_says_normal(qapp):
    from ui.pid import style
    from ui.pid.panel import _TabGlyph
    assert style.STATE_TEXT[style.STATUS_DONE] == "已分析" and style.STATE_GLYPH[style.STATUS_DONE] == "●"
    assert style.STATE_COLOR[style.STATUS_DONE] != theme.S_GOOD and not any("正常" in t for t in style.STATE_TEXT.values())
    g = _TabGlyph()
    g.set_state(style.STATUS_DONE, "")
    assert g.text() == "●" and g.toolTip() == "已分析" and theme.S_GOOD not in g.styleSheet()
    g.set_state(PT.STATUS_WARN, "原因")
    assert g.text() == "▲" and g.toolTip() == "注意" + chr(10) + "原因"
    # 判讀頁的形狀符號(▲ ○ ◇ ※ ？):不用分頁標籤的 ✓(通過)/ ■(有問題)/ ✗(失敗),也不用 ●(已分析)/ —(不適用),免得兩邊同一個符號兩種意思;
    # 不寫『正常』。▲ 兩邊都是『要注意』(判讀頁裡是判讀起點)
    from ui.pid.pages import advice as adv_page
    used = set(adv_page.GLYPH.values())
    assert not used & {style.STATE_GLYPH[k] for k in (style.STATUS_OK, style.STATUS_BAD, style.STATUS_FAIL, style.STATUS_DONE, style.STATUS_NA)}, used
    assert style.STATE_GLYPH[PT.STATUS_WARN] == adv_page.GLYPH["flagged"]
    assert not any("正常" in t for t in (*adv_page.GLYPH.values(), adv_page.ABORT_TITLE, adv_page.TREE_TITLE, *(n for _f, n in adv_page.ABORT_COLS)))


@pytest.mark.parametrize("key", ["qp", "qp_yaw", "cop_ang", "cop_yaw", "cop_y3"])
@pytest.mark.parametrize("kind", KINDS)
def test_no_evidence_page_ever_reports_a_green_ok(make_page, synth, kind, key):
    page = make_page(kind, synth[key])
    assert page.state in (STATUS_DONE, PT.STATUS_WARN, PT.STATUS_NA), (kind, key, page.state)
    assert page.state != PT.STATUS_OK and (page.state != STATUS_DONE or page.state_tip == "")


def test_yaw_consistent_title_is_neutral_not_green(make_page, hero):
    page = make_page("yaw", hero)
    from matplotlib.colors import to_hex
    titles = [(a.get_title("right"), to_hex(a._right_title.get_color())) for a in page.plot.fig.axes if a.get_title("right")]
    ok = [c for t, c in titles if "說得通" in t]
    assert ok and all(c == to_hex(theme.INK_2) and c != to_hex(theme.S_GOOD) for c in ok), titles                 # 『說得通』= 模型相符，不是健康:中性色


def test_yaw_page_error_is_actual_minus_desired_like_the_tracking_page(make_page, synth):
    yaw, trk = make_page("yaw", synth["qp_yaw"]), make_page("rate", synth["qp_yaw"])
    assert f"誤差(實際 {charts.MINUS} 期望)" in charts.figure_texts(yaw.plot.fig)
    assert any(t.get_text() == f"誤差(實際 {charts.MINUS} 期望)" for t in trk.plot.fig.axes[1].texts) or trk.plot.fig.axes[1].get_title("left") == f"誤差(實際 {charts.MINUS} 期望)"
    assert not any("目標" in t for t in yaw.texts() + trk.texts())                                                # 全頁用語:期望(不混用『目標』)


# ---------------- 指定區間 ----------------

def test_empty_reason_for_a_custom_range_states_the_range_not_a_log_limitation():
    data = {"windows": [], "segment_limitations": ["沒有 BAT：無法看壓降", "沒有解鎖/起飛證據,請用 --t0/--t1 指定"]}
    first, _, rest = ev_mod.empty_reason(data, custom=True).partition(chr(10))
    assert first == "指定區間內沒有解鎖且在空中的區段"                                                              # 真正的原因在第一行
    assert rest == "這份 log 的限制:沒有 BAT：無法看壓降"                                                          # 整份 log 的限制另起一行;『請自己指定區間』的建議對已經指定的人沒有意義
    plain = ev_mod.empty_reason(data)                                                                            # 沒指定區間:分析器的字句，命令列旗標換成 GUI 的操作
    assert "--t0" not in plain and "--t1" not in plain and "重新分析" in plain and plain.startswith("沒有 BAT")
    assert ev_mod.empty_reason({"windows": [], "segment_limitations": []}, custom=True) == "指定區間內沒有解鎖且在空中的區段"


@pytest.mark.parametrize("kind", KINDS)
def test_custom_range_without_a_window_says_so_instead_of_blaming_the_battery_log(make_page, synth, kind):
    es = synth["qp"]
    ev = Evidence(kind, {"windows": [], "segment_limitations": ["沒有 BAT：無法看壓降"], "file": "x"}, None, {}, "", 150.0, 200.0)
    page = make_page(kind)
    page.set_result(ev, es.session, es.info.profile, es.seg)
    assert page.state == PT.STATUS_NA
    lines = page.placeholder_text.split(chr(10))
    assert lines[0] == "—  不適用:指定區間內沒有解鎖且在空中的區段" and lines[1] == "這份 log 的限制:沒有 BAT：無法看壓降", lines
    assert page.session is None and page.seg is None                                                           # 佔位:放掉上一份的參照


@pytest.mark.parametrize("key", ["qp", "cop_ang"])
def test_custom_range_on_the_ground_is_flagged_unverified_on_every_page_and_both_vehicle_kinds(make_page, synth, key):
    yaw_key = {"qp": "qp_yaw", "cop_ang": "cop_yaw"}[key]               # 基本合成 log 沒有 ANG(yaw 頁不適用);另有帶 ANG 的 yaw 架次(15 s 起飛;沒有 RCOU)
    for kind in KINDS:
        ld = synth[yaw_key if kind == "yaw" else key].ld
        ground = evidence_set(ld, ld.t_base + 1.0, 14.5) if kind == "yaw" else evidence_set(ld, 2.0, 12.0)         # 都在起飛(15 s)之前
        air = evidence_set(ld, 33.0, 58.0) if kind == "yaw" else evidence_set(ld, 20.0, 38.0)
        page = make_page(kind, ground)
        texts = [c.text() for c in page.chip_labels]
        assert any("未驗證在空中" in t for t in texts), (kind, key, texts)
        assert page.state == PT.STATUS_WARN and "未驗證在空中" in page.state_tip, (kind, key, page.state, page.state_tip)
        assert any(t.startswith("▲") for t in texts)
        page = make_page(kind, air)
        texts = [c.text() for c in page.chip_labels]
        analyzer_tag = key == "cop_ang" and kind in ("rate", "yaw")           # 多旋翼的 rate / yaw:分析器自己把手動區間標成『手動區間(未驗證在空中)』，頁面照它的說法(琥珀色)
        if analyzer_tag:
            assert any("未驗證在空中" in t for t in texts) and page.state == PT.STATUS_WARN, (kind, texts)
        else:                                                                 # 空中的指定區間:中性『指定區間』,沒有警告
            assert "指定區間" in texts and not any("未驗證" in t for t in texts), (kind, key, texts)
            assert page.state in (STATUS_DONE, PT.STATUS_WARN)
    for kind in KINDS:                                                        # 預設視窗(沒有指定區間):沒有『指定區間』chip
        page = make_page(kind, synth[yaw_key if kind == "yaw" else key])
        assert not any("指定區間" in c.text() or "手動區間" in c.text() for c in page.chip_labels)


def test_reanalyze_a_ground_range_marks_the_motors_page_unverified(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    show_inner(p, p.page_motors)
    assert p.page_motors.state in (STATUS_DONE, PT.STATUS_WARN) and p.page_motors.evidence.t0 is None
    p.set_window(2.0, 12.0)
    n = p.job_ev["balance"].started
    p.header.btn_reanalyze.click()
    assert wait_until(lambda: p.job_ev["balance"].started > n and not p.job_ev["balance"].active, 30000)
    pump(100)
    page = p.page_motors
    assert any("未驗證在空中" in c.text() for c in page.chip_labels) and page.state == PT.STATUS_WARN
    assert p._glyphs[page].state == PT.STATUS_WARN and "未驗證在空中" in p._glyphs[page].toolTip()


# ---------------- 盤點磚 ----------------

def test_capability_tiles_say_messages_present_not_can_do_and_admit_which_have_no_analysis(make_panel, synth):
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    tiles = {t.tile.id: t for t in p.page_inventory.tiles}
    assert len(tiles) == 12
    for tid, t in tiles.items():
        assert "可做" not in t.lbl_state.text() and "可做" not in t.toolTip(), tid
        if t.tile.status == "ok":
            assert t.lbl_state.text() == (inv_page.TEXT_NO_ANALYSIS if tid in inv_page.NO_ANALYSIS else inv_page.TEXT_PRESENT), tid
            assert (t.lbl_glyph.text() == inv_page.GLYPH_NO_ANALYSIS) == (tid in inv_page.NO_ANALYSIS)
    assert inv_page.NO_ANALYSIS == {"vibration", "vertical", "horizontal", "transition", "battery", "estimator"}
    ok = [i for i in ("rate", "pid", "motors") if tiles[i].tile.status == "ok"]
    assert ok, {i: tiles[i].tile.status for i in ("rate", "pid", "motors")}
    p.page_inventory.set_evidence("rate", "沒有解鎖/起飛證據")                       # 追蹤頁判定沒有可分析的飛行 → rate / pid 兩塊跟著
    for tid in ("rate", "pid"):
        if tiles[tid].tile.status == "ok":
            assert tiles[tid].lbl_state.text() == inv_page.TEXT_NO_FLIGHT and "沒有解鎖/起飛證據" in tiles[tid].toolTip()
    if tiles["motors"].tile.status == "ok":
        assert tiles["motors"].lbl_state.text() == inv_page.TEXT_PRESENT         # 馬達頁沒有判定 N/A:不受影響
    p.page_inventory.set_evidence("rate", None)
    assert all(tiles[i].lbl_state.text() == inv_page.TEXT_PRESENT for i in ("rate", "pid") if tiles[i].tile.status == "ok")


def test_inventory_tab_glyph_is_a_warning_when_a_rate_bar_is_too_low(make_panel, hero):
    p = make_panel()
    run_j1(p, hero.ld)
    inv = p.page_inventory
    low = [r for r in inv_page.chart_rows(inv.model) if inv_page.is_low(r)]
    assert low and inv.state == PT.STATUS_WARN and all(r.msg in inv.state_tip for r in low)                              # Hero:PIQ* 17.3 Hz < 50 Hz
    assert p._glyphs[p.page_inventory].state == PT.STATUS_WARN


# ---------------- 事件頁 ----------------

def test_events_model_hatches_the_landing_gap_and_the_legend_explains_solid_and_hatched(synth):
    prof = synth["qp"].info.profile
    seg, m = _gantt_model(limitation=True, tail=True, hollow=True, profile=prof)
    tails = [b for b in m.blocks if b.tail]
    assert [(b.lane, b.t0, b.t1, b.label) for b in tails] == [("flying", 59.0, 65.0, "落地偵測缺失")] and "地面" in tails[0].detail
    assert [b for b in m.blocks if b.hollow] and not any(b.hollow for b in tails)
    g = ev_page.SegmentsGantt()
    g.resize(1200, 600)
    g.show_events(m, synth["qp"].session)
    g.flush_draw()
    labs = g.legend_labels
    assert any("實心" in x for x in labs) and any("斜線" in x for x in labs) and any("落地偵測缺失" in x for x in labs), labs
    row = g._lane_row["flying"]
    assert g.block_at(62.0, float(row)).tail and not g.block_at(30.0, float(row)).tail                              # 尾巴短，命中測試取最短 = 提示寫『落地偵測缺失』
    got = []
    g.windowRequested.connect(lambda a, b: got.append((a, b)))
    g._on_press(SimpleNamespace(button=1, inaxes=g._ax, x=10, y=10, xdata=62.0, ydata=float(row), dblclick=True))
    assert got == []                                                                                                 # 雙擊尾巴不是一個分析區間
    g._on_press(SimpleNamespace(button=1, inaxes=g._ax, x=10, y=10, xdata=30.0, ydata=float(row), dblclick=True))
    assert got == [(15.0, 65.0)]
    _seg, plain = _gantt_model(limitation=False, tail=False, hollow=False, profile=prof)
    g.show_events(plain, synth["qp"].session)
    g.flush_draw()
    assert g.legend_labels == []                                                                                     # 沒有空心 / 尾巴:沒有圖例
    g.close()


def test_events_tab_glyph_comes_from_limitations_not_from_a_green_check(synth):
    from ui.pid.session import CoreStage
    page = ev_page.EventsPage()
    es = synth["qp"]
    seg, _ = _gantt_model(limitation=True, tail=True, hollow=False, profile=es.info.profile)
    page.set_stage(CoreStage("segments", seg), es.session, es.info.profile)
    assert page.state == PT.STATUS_WARN and "落地偵測缺失" in page.state_tip
    seg, _ = _gantt_model(limitation=False, tail=False, hollow=False, profile=es.info.profile)
    page.set_stage(CoreStage("segments", seg), es.session, es.info.profile)
    assert page.state == STATUS_DONE and page.state_tip == ""
    page.show_na("沒有解鎖/起飛證據,請用 --t0/--t1 指定")
    assert "--t0" not in page.placeholder_text and "重新分析" in page.placeholder_text                                  # GUI 沒有命令列旗標
    page.close()


@pytest.mark.skipif(not real_logs.present("124"), reason="沒有 output/00000124.BIN")
def test_real_124_events_show_the_landing_gap_stub(l124):
    m = ev_page.events_model(l124.seg, l124.ld.segments, l124.info.profile)
    tails = [b for b in m.blocks if b.tail]
    assert tails and all(b.t0 < b.t1 and abs(l124.session.rel(b.t1) - 1262.13) < 2.0 for b in tails)                # 飛行 2:落地翻覆約 6 s 仍算空中(時刻是相對 log 起點)
    g = ev_page.SegmentsGantt()
    g.resize(1300, 650)
    g.show_events(m, l124.session)
    g.flush_draw()
    assert any("落地偵測缺失" in x for x in g.legend_labels)
    g.close()


# ---------------- Yaw 頁 ----------------

def test_yaw_period_markers_only_on_short_windows_and_the_pulse_caveat_is_in_the_title(make_page, hero):
    page = make_page("yaw", hero)
    for i in range(4):
        page.cmb_window.setCurrentIndex(i)
        pump(20)
        flush(page)
        n = page.plot.marks.get("n_period_marks")
        assert n is not None and 1 <= n <= charts.MARK_MAX_CYCLES, (i, n)                                          # Hero 窗內只有 5–9 個週期:全標
        assert "可能為脈衝暫態" not in " ".join(charts.figure_texts(page.plot.fig))                                    # Hero 是 QuadPlane:沒有這個警告


@pytest.mark.skipif(not real_logs.present("124"), reason="沒有 output/00000124.BIN")
def test_real_124_flight_2_long_window_has_no_bunched_markers_and_titles_the_pulse_caveat(make_page, l124):
    page = make_page("yaw", l124)
    i = next(k for k, w in enumerate(page.windows) if not w.get("skipped") and w["ringing"].get("single_tone") and w["duration_s"] > 300)
    page.cmb_window.setCurrentIndex(i)
    pump(20)
    flush(page)
    assert "n_period_marks" not in page.plot.marks                                                                  # 380 s / 2.6 s 的長窗:不畫(原本 12 個三角擠在窗頭 30 s)
    texts = charts.figure_texts(page.plot.fig)
    assert any("週期" in t and "可能為脈衝暫態" in t for t in texts), texts                                           # 但書在標題，不只在一顆小 chip


def test_pulse_panel_names_its_dots_and_hatched_titles_sit_above_the_box(make_page, synth):
    page = make_page("yaw", synth["qp_yaw"])
    texts = charts.figure_texts(page.plot.fig)
    assert "脈衝" in texts and any(t.startswith("中位") for t in texts), texts                                          # 橘點有名字(原本只有藍 ◆ 標『模型』)
    page = make_page("yaw", synth["cop_yaw"])
    ax_titles = [a.get_title("left") for a in page.plot.fig.axes]
    if page.plot.hatched.get("fn"):                                                                                  # 模型比對不適用:標題仍在框上方(同 ω_r 與敏感度)
        assert "f_n (Hz)" in ax_titles and "ζ" in ax_titles


# ---------------- 圖面小處 ----------------

def test_band_bars_have_the_unit_in_the_title_not_a_clipped_axis_label_and_terms_say_unitless(make_page, synth):
    page = make_page("rate", synth["qp"])
    ax = page.bands.fig.axes[0]
    assert ax.get_ylabel() == "" and "°/s" in ax.get_title("left")
    assert any("無單位" in t for t in charts.figure_texts(page.terms.fig))


@pytest.mark.parametrize("width", [330, 430, 1250])
def test_throttle_labels_stay_inside_their_axes_at_any_width(qapp, width):
    plot = charts.TermsPlot()
    plot.resize(width, 260)
    plot.show()
    pump(20)
    for tho, thh in ((0.15, 0.148), (0.32, 0.35), (0.02, 0.5), (0.7, 0.05), (0.3, 0.2)):
        plot.show_terms({"roll": 0.1, "pitch": -0.1, "yaw": 0.02}, tho, thh)
        plot.flush_draw()
        plot.canvas.draw()
        ax = plot.fig.axes[1]
        box = ax.get_window_extent()
        for t in ax.texts:
            bb = t.get_window_extent()
            assert box.x0 - 1.0 <= bb.x0 and bb.x1 <= box.x1 + 1.0, (width, tho, thh, t.get_text(), bb, box)
    plot.close()


def test_i_mean_tile_drops_the_compensation_caption_when_the_value_is_negligible(make_page, synth):
    import copy
    import dataclasses
    es = synth["qp"]
    page = make_page("rate", es)
    big = es.ev["rate"].data["windows"][0]["axes"]["roll"]["pid"]["I_mean"]
    data = copy.deepcopy(es.ev["rate"].data)
    pid = data["windows"][0]["axes"]["roll"]["pid"]
    for val, caption in ((0.001, ""), (-0.15, "持續補償"), (0.0199, ""), (0.0201, "持續補償")):
        pid["I_mean"] = val
        page.set_result(dataclasses.replace(es.ev["rate"], data=data), es.session, es.info.profile, es.seg)
        page.select_axis("roll")
        page.cmb_window.setCurrentIndex(0)
        page._render()
        assert page.tile_imean.lbl_value.text() == f"{val:+.3f}" and page.tile_imean.lbl_sub.text() == caption, (val, page.tile_imean.texts())
    assert big is not None


# ---------------- 面板 ----------------

def test_clicking_an_evidence_tab_while_j1_runs_says_it_is_waiting_for_the_segments(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.segments_product

    def slow(info):
        gate.wait(10)
        return real(info)

    monkeypatch.setattr(worker, "segments_product", slow)
    p = make_panel()
    p.set_logdata(synth["qp"].ld)
    assert wait_until(lambda: p.job_core.started == 1, 5000)
    assert p.tabs.currentWidget() is p.page_events and p.page_tracking.placeholder_text == "切到這個分頁時開始分析"    # 還沒切過去:是惰性的說明
    p.tabs.setCurrentWidget(p.page_tracking)
    pump(120)
    assert p.job_core.active and p.job_ev["rate"].started == 0
    assert p.page_tracking.placeholder_text == "等待事件切段…"                                                         # 已經在這一頁:不能還寫『切到這個分頁時開始分析』
    gate.set()
    assert wait_until(lambda: p.job_ev["rate"].started == 1 and not p.job_ev["rate"].active, 30000)
    pump(100)
    assert p.page_tracking.data is not None and p.page_tracking.placeholder_text == ""


def test_shutdown_cancels_every_job_first_and_waits_on_one_shared_deadline(make_panel, synth, monkeypatch):
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        p.tabs.setCurrentWidget(page)
        assert wait_until(lambda: p.job_ev[page.kind].started == 1 and p.job_ev[page.kind].is_alive(), 5000)
    t0 = time.perf_counter()
    p.shutdown()
    dt = time.perf_counter() - t0
    assert dt < 1.6, f"三個工作都卡在階段中:共用期限 1 s，不是各 1 s(實測 {dt:.2f} s)"
    gate.set()
    assert wait_until(lambda: not any(j.is_alive() for j in p.job_ev.values()), 5000)


# ---------------- 換 log 之後不留舊 log 的索引 ----------------

def _index_alive_after(make_panel, paths, second, na_second: bool, visit: bool = True):
    """開 paths[0] 的 log(``LogData`` 只有一個區域變數持有),走過所有頁,換成 second;``gc.collect()`` 之後舊索引還活著嗎?(回傳 weakref 解開的結果)"""
    import gc
    import weakref
    p = make_panel()
    ld_a = logdata_of(paths[0])
    ref = weakref.ref(ld_a.index)
    run_j1(p, ld_a)
    if visit:
        for page in (p.page_events, p.page_inventory, p.page_tracking, p.page_motors, p.page_yaw):
            if page in p.evidence_pages.values():
                show_inner(p, page)
            else:
                p.tabs.setCurrentWidget(page)
                pump(60)
                if hasattr(page, "gantt"):
                    page.gantt.flush_draw()
    del ld_a
    ld_b = logdata_of(second)
    p.set_logdata(ld_b)
    if na_second:
        p.set_vehicle_override("plane")                     # 固定翼:三個證據頁都是不適用
        assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "plane" and not p.job_core.active, 30000)
        for page in p.evidence_pages.values():
            p.tabs.setCurrentWidget(page)
            pump(80)
    pump(150)
    for _ in range(3):
        gc.collect()
        pump(30)
    return ref() is not None, p, ld_b


def test_switching_logs_releases_the_old_logindex_even_when_the_new_log_is_not_applicable(make_panel, synth):
    """第四批審查:證據頁與甘特圖留著上一份的 ``PidSession``(帶整份 LogIndex),換 log 後沒有重新看過每一頁就不釋放(121 → Hero 之後 RSS 3.7 GB),N/A 的 log 永遠不釋放。"""
    paths = synth["paths"]
    alive, p, _ld = _index_alive_after(make_panel, [paths["qp"]], paths["cop_ang"], na_second=False)
    assert not alive, "換成另一份 log、沒有重新看那些頁:舊 LogIndex 應該已經釋放"
    alive, p, _ld = _index_alive_after(make_panel, [paths["cop_ang"]], paths["qp"], na_second=True)
    assert not alive, "換成不適用的 log(三個證據頁都是不適用):舊 LogIndex 應該已經釋放"
    for page in p.evidence_pages.values():
        assert page.session is None and page.seg is None and page.profile is None


def test_only_the_events_page_drawn_then_switching_logs_releases_the_index(make_panel, synth):
    alive, p, _ld = _index_alive_after(make_panel, [synth["paths"]["qp"]], synth["paths"]["cop_ang"], na_second=False, visit=False)
    assert not alive


def test_placeholders_drop_every_reference_to_the_previous_log(make_page, synth):
    page = make_page("balance", synth["qp"])
    assert page.session is not None and page.seg is not None and page.profile is not None and page.geometry is not None
    page.clear("換 log")
    assert page.session is page.seg is page.profile is page.evidence is None and page.geometry is None and page.data is None
    page = make_page("yaw", synth["qp_yaw"])
    assert page.view is not None
    page.show_pending("分析中…")
    assert page.view is None and page.session is None
    from core import pid_advice
    from ui.pid.pages.advice import AdvicePage
    adv = AdvicePage()                                                                    # 判讀頁:佔位放掉模型與畫好的列 / 節點
    adv.set_model(pid_advice.evaluate(pid_advice.load_registry(), {}, None, synth["qp"].info.profile))
    assert adv.model is not None and adv.nodes and adv.rows
    adv.clear("換 log")
    assert adv.model is None and adv.nodes == {} and adv.rows == {} and adv.content is None and adv.texts() == ["換 log"]
    adv.close()
    g = ev_page.SegmentsGantt()
    seg, m = _gantt_model(False, False, False, synth["qp"].info.profile)
    g.show_events(m, synth["qp"].session)
    g.flush_draw()
    assert g._session is not None
    g.show_placeholder("換 log")
    assert g._session is None
    g.close()


# ---------------- 寫入範圍 ----------------

def _gui_flow(p, ld, out_dir: Path) -> None:
    run_j1(p, ld)
    for page in (p.page_events, p.page_inventory, p.page_tracking, p.page_motors, p.page_yaw):
        if page in p.evidence_pages.values():
            show_inner(p, page)
        else:
            p.tabs.setCurrentWidget(page)
            pump(60)
        p.set_time(ld.t_base + 20.0)
        pump(20)
    t0, t1 = ld.t_base + 20.0, ld.t_base + 38.0
    p.set_window(t0, t1)
    p.tabs.setCurrentWidget(p.page_tracking)
    n = p.job_ev["rate"].started
    p.header.btn_reanalyze.click()
    assert wait_until(lambda: p.job_ev["rate"].started > n and not p.job_ev["rate"].active, 30000)
    pump(100)
    assert p.export_png(str(out_dir / "page.png"))                       # 使用者按『匯出』選的路徑:唯一允許的寫入


def test_gui_flow_writes_only_into_the_declared_directory_and_never_next_to_the_log(make_panel, synth, tmp_path, audit_guard):
    """第四批審查:GUI 測試沒有用 ``audit_guard.protect`` / ``track_writes``，一個在 ``set_time`` 旁邊寫 sidecar 的頁面不會被任何 GUI 測試抓到。"""
    path = Path(synth["paths"]["qp"])
    out = tmp_path / "out"
    out.mkdir()
    before = sorted(os.listdir(path.parent))
    audit_guard.protect(path)
    audit_guard.track_writes = True
    ld = logdata_of(path)
    p = make_panel()
    _gui_flow(p, ld, out)
    assert sorted(os.listdir(path.parent)) == before                                  # 原始 log 旁邊沒有多任何檔案
    stray = audit_guard.stray_writes([out], probe_dirs=[tmp_path, path.parent])
    assert stray == [], stray
    assert [name for name in os.listdir(out)] == ["page.png"] and audit_guard.problems() == []
    # 自我測試:同一個檢查抓得到『頁面在 log 旁邊寫 sidecar』(否則上面的 == [] 什麼都沒證明)
    side = str(path) + ".sidecar"
    with open(side, "w", encoding="utf-8") as f:
        f.write("x")
    os.remove(side)
    names = [os.path.basename(x).lower() for x, _how in audit_guard.stray_writes([out], probe_dirs=[tmp_path])]
    assert os.path.basename(side).lower() in names
    audit_guard.clear()


@pytest.mark.skipif(not real_logs.present("hero"), reason="沒有 Hero 的 .bin")
def test_real_hero_gui_flow_writes_nothing_outside_the_declared_directory(make_panel, tmp_path, audit_guard):
    path = Path(real_logs.require("hero"))
    out = tmp_path / "out"
    out.mkdir()
    audit_guard.protect(path)
    audit_guard.track_writes = True
    ld = logio.load_bin(str(path))
    p = make_panel()
    run_j1(p, ld)
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        show_inner(p, page)
    p.set_time(ld.t_base + 100.0)
    assert p.export_png(str(out / "hero.png"))
    stray = audit_guard.stray_writes([out], probe_dirs=[tmp_path])
    assert stray == [], stray
    assert audit_guard.problems() == []


def test_inventory_tiles_follow_the_evidence_pages_verdict_through_the_panel(make_panel, synth):
    """追蹤 / 馬達頁判定『沒有可分析的飛行』時，盤點頁對應的磚不能還寫成一切就緒(從未解鎖的 log:Rate 追蹤與馬達輸出原本寫『可做』，而兩頁寫不適用)。"""
    p = make_panel()
    run_j1(p, synth["qp"].ld)
    show_inner(p, p.page_tracking)
    show_inner(p, p.page_motors)
    tiles = {t.tile.id: t for t in p.page_inventory.tiles}
    ok_ids = [i for i in ("rate", "pid", "motors") if tiles[i].tile.status == "ok"]
    assert ok_ids and all(tiles[i].lbl_state.text() == inv_page.TEXT_PRESENT for i in ok_ids)
    gen = p.job_ev["rate"].generation
    p._on_ev_done(gen, "advisor-rate", Evidence("rate", note="沒有解鎖/起飛證據,請用 --t0/--t1 指定"))
    assert p.page_tracking.state == PT.STATUS_NA and "--t0" not in p.page_tracking.placeholder_text
    for i in ("rate", "pid"):
        if tiles[i].tile.status == "ok":
            assert tiles[i].lbl_state.text() == inv_page.TEXT_NO_FLIGHT and "重新分析" in tiles[i].toolTip(), i           # 原因在 tooltip(GUI 用字)
    if tiles["motors"].tile.status == "ok":
        assert tiles["motors"].lbl_state.text() == inv_page.TEXT_PRESENT                                              # 馬達頁沒有判定不適用:不受影響
    p._on_ev_done(p.job_ev["balance"].generation, "advisor-balance", Evidence("balance", note="沒有馬達輸出"))
    if tiles["motors"].tile.status == "ok":
        assert tiles["motors"].lbl_state.text() == inv_page.TEXT_NO_FLIGHT
    p._on_ev_done(gen, "advisor-rate", synth["qp"].ev["rate"])                                                       # 有結果回來:回到預設
    assert all(tiles[i].lbl_state.text() == inv_page.TEXT_PRESENT for i in ("rate", "pid") if tiles[i].tile.status == "ok")
    assert p.page_tracking.data is not None


def test_disabled_header_buttons_do_not_leak_development_stage_wording(qapp):
    from ui.pid.header import PidHeader
    h = PidHeader()
    tips = [h.btn_param.toolTip(), h.btn_before.toolTip(), h.btn_export.toolTip()]                                     # Stage 11:全部開放(停用時說明缺什麼)
    tips += [a.toolTip() for a in (h.act_card_png, h.act_products, h.act_report_md, h.act_proposal_md)]
    assert len(tips) == 7
    assert all(t and "尚未開放" not in t and "階段" not in t for t in tips), tips
    h.deleteLater()
