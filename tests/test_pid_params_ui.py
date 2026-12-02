"""「PID 調參」分頁的**參數頁**與它的背景工作(Stage 10;``ui/pid/pages/params.py``、``ui/pid/panel.py`` 的參數工作與閘門、``ui/pid/worker.py`` 的
``log_params`` / ``param_file`` / ``firmware_choices`` 與保留的 Markdown)的測試(offscreen Qt,pytest;Stage 10–11 設計 §7.2)。

* **D6 範圍**:QuadPlane 的草案區在勾選『我了解這是未查證草案』之前沒有任何數字與建議的參數名;勾選之後有(Hero:``Q_A_RAT_YAW_P`` 0.18 → 0.144);
  log 內的參數值與 .param 的差異是事實,照常顯示,頁面上寫明這個範圍;
* **閘門**:改判成多旋翼的 Hero 仍要勾選(引擎 A 自己的 QuadPlane 判斷)、Hero 永遠不允許 .param 匯出;勾選每換一份 log 就重設(D5);
  多旋翼 ``p_high`` 照舊列出 ``ATC_RAT_RLL_P`` 下調(沒有勾選框),模擬資料的事實區寫原因但草案區照常;
* **事實**:log 內的調參參數依機型分組並標出飛行中變更;載入的 .param 產物與 CLI ``pid params``(含 ``--firmware`` / ``--against``)逐位元相同;
  檔案 → log 的差異方向(相對變化 = (log − 檔案)／|檔案|);名單預設不檢查,選了不同家族的名單照分析器的回報顯示『不適用』(D7);
* **工作**:參數檔在機型偵測前排隊、換 log 作廢參數工作(舊結果不畫上來、鍵清掉);背景工作保留各產物的 Markdown(與 ``api.run_*`` 相同)。

真實 log 用 ``tests/real_logs.require``(釘選大小 / sha256);合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import os
import re
import sys
import threading
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import cli  # noqa: E402
from core import fakebin, logio, sim_tuning, tuning  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.pid_summary import clock_text  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from pid_advisor import api, paramfile  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402,F401  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402
from ui.pid.pages import params as params_page  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import STAGE_INVENTORY, STAGE_SEGMENTS, LogParams, ParamFileResult, ProfileInfo  # noqa: E402
from ui.pid.style import STATUS_DONE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VENDOR_HERO = ROOT / "pid_advisor" / "aircraft" / "vendor" / "Hero_VTOL_V4.6.3.param"
DIGIT = re.compile(r"[0-9]")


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
    def __init__(self):
        self.parts: list = []

    def check(self):
        pass

    def partial(self, stage, payload):
        self.parts.append((stage, payload))

    def progress(self, stage, done=0, total=0):
        pass


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    d = tmp_path_factory.mktemp("pid_params")
    paths = {"qp": dfsynth.make_flight(d / "qp.BIN"), "cop": dfsynth.make_copter_flight(d / "cop.BIN")}
    return {"paths": paths, "qp": logdata_of(paths["qp"]), "cop": logdata_of(paths["cop"])}


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture(scope="module")
def hero_report(hero_ld):
    """引擎 A 對整份 Hero 的報告(QuadPlane:``param_prefix == 'Q_A_'``;建議 ``Q_A_RAT_YAW_P`` 0.18 → 0.144)。"""
    return tuning.analyze(hero_ld, hero_ld.t_base, hero_ld.t_last)


@pytest.fixture(scope="module")
def ld124():
    return logio.load_bin(str(real_logs.require("124")))


@pytest.fixture(scope="module")
def sim_p_high(tmp_path_factory):
    """多旋翼模擬 p_high:記憶體表格版與 fakebin 寫成 .bin 再載入的版本,各帶引擎 A 的報告。"""
    ld, _info = sim_tuning.make_tuning_sim("p_high", fast_log=True, pid_log=True)
    p = tmp_path_factory.mktemp("sim_bin") / "sim.bin"
    fakebin.write_logdata_to_bin(ld, str(p))
    bin_ld = logio.load_bin(str(p))
    return {"tables": (ld, tuning.analyze(ld, ld.t_base, ld.t_last)), "bin": (bin_ld, tuning.analyze(bin_ld, bin_ld.t_base, bin_ld.t_last))}


@pytest.fixture
def make_panel(qapp):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = "events") -> PidPanel:
        p = PidPanel()
        if inner == "events":
            p.tabs.setCurrentWidget(p.page_events)  # 摘要頁顯示著會啟動證據分析;這裡的測試只看參數頁
        p.resize(1300, 860)
        if show:
            p.show()
            pump(40)
        made.append(p)
        return p

    yield make
    for p in made:
        p.shutdown()
        p.close()
    pump(60)
    for p in made:
        p.deleteLater()
    pump(40)


def run_j1(panel: PidPanel, ld, timeout_ms: int = 60000) -> None:
    n = panel.job_core.started
    panel.set_logdata(ld)
    assert panel.isVisible()
    assert wait_until(lambda: panel.job_core.started > n, 5000), "分頁顯示著,換 log 之後 J1 應該啟動"
    assert wait_until(lambda: not panel.job_core.active, timeout_ms), "J1 逾時"
    assert panel.last_error == "", panel.last_error
    pump(60)


def show_params(p: PidPanel) -> None:
    """切到參數頁並等 log 內參數的工作結束。"""
    p.tabs.setCurrentWidget(p.page_params)
    assert wait_until(lambda: p.job_logparams.started > 0 and not p.job_logparams.active, 30000)
    pump(80)


def load_and_wait(p: PidPanel, path, slot: str = "a") -> ParamFileResult:
    n = p.job_paramfile.started
    assert p.load_param_file(str(path), slot)
    assert wait_until(lambda: p.job_paramfile.started > n and not p.job_paramfile.active, 30000)
    pump(80)
    assert p._param_res is not None, p.page_params.lbl_status.text()
    return p._param_res


def tree_rows(tree) -> dict[str, list[str]]:
    """樹的參數列:名稱 → 各欄文字(群組列不算)。"""
    out = {}
    for i in range(tree.topLevelItemCount()):
        g = tree.topLevelItem(i)
        for j in range(g.childCount()):
            it = g.child(j)
            out[it.text(0)] = [it.text(c) for c in range(tree.columnCount())]
    return out


# ================================================================ 1. 草案區:D6、閘門、勾選

def test_quadplane_draft_has_no_numbers_until_acknowledged(make_panel, hero_ld, hero_report):
    """Hero(QuadPlane):勾選之前草案區**沒有任何數字、沒有建議的參數名**(範圍說明寫明只套用在草案區);勾選之後有 ``Q_A_RAT_YAW_P`` 與 0.144 和證據連結。"""
    p = make_panel()
    run_j1(p, hero_ld)
    p.set_report(hero_report, hero_ld.t_base)
    show_params(p)
    pg = p.page_params
    names = {s.param for s in hero_report.suggestions() if s.param}
    assert "Q_A_RAT_YAW_P" in names
    hid = pg.draft_texts()
    assert hid and not [t for t in hid if DIGIT.search(t)], hid
    assert not [n for n in names if any(n in t for t in hid)], hid
    assert pg.chk_ack.isVisible() and not pg.chk_ack.isChecked() and not pg.draft_values_shown()
    assert pg.lbl_scope.isVisible() and pg.lbl_scope.text() == params_page.SCOPE_TEXT and "草案" in pg.lbl_scope.text()
    assert not p.acknowledged and p.gate().show_values is False
    rows = tree_rows(pg.tree)                                                          # 事實照常顯示(log 內的參數值有數字)
    assert rows["Q_A_RAT_YAW_P"][1] == "0.18" and pg.state in (STATUS_DONE, PT.STATUS_WARN)
    pg.chk_ack.click()
    pump(60)
    assert p.acknowledged and pg.draft_values_shown()
    shown = "\n".join(pg.draft_texts())
    assert "Q_A_RAT_YAW_P" in shown and "0.144" in shown and "跳到 " in shown
    seeks: list[float] = []
    p.seekRequested.connect(seeks.append)
    btns = [w for w in pg.sugg_host.findChildren(type(pg.btn_load)) if w.text().startswith("跳到 ")]
    assert btns
    btns[0].click()
    assert len(seeks) == 1 and hero_ld.t_base <= seeks[0] <= hero_ld.t_last
    assert btns[0].text() == f"跳到 {clock_text(seeks[0], hero_ld.t_base)}"
    pg.chk_ack.click()                                                                # 取消勾選:又隱藏
    pump(60)
    assert not p.acknowledged and not [t for t in pg.draft_texts() if DIGIT.search(t)]
    assert not pg.draft_values_shown() and not pg.sugg_host.isVisible()


def test_override_to_copter_on_hero_still_needs_ack(make_panel, hero_ld, hero_report):
    """把 Hero 改判成多旋翼:機型的閘門會給數值,但引擎 A 自己看出是 QuadPlane(``Q_A_``)→ 取比較嚴的:仍要勾選,勾選後才匯出 .param。"""
    p = make_panel()
    run_j1(p, hero_ld)
    p.set_report(hero_report, hero_ld.t_base)
    p.set_vehicle_override("copter")
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "copter" and not p.job_core.active, 30000)
    pump(80)
    assert PT.proposal_gate(p.profile_info.profile, p.profile_info.fw_verified, False).show_values is True       # 只看機型會放行
    g = p.gate()
    assert g.show_values is False and g.allow_param_export is False and g.requires_ack
    p.set_acknowledged(True)
    g = p.gate()
    assert g.show_values is True and g.allow_param_export is True
    assert p.page_params.chk_ack.isChecked() and p.page_params.draft_values_shown()
    p.set_vehicle_override(None)
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "quadplane" and not p.job_core.active, 30000)


def test_override_to_plane_on_hero_never_offers_the_ack_box(make_panel, hero_ld, hero_report):
    """把 Hero 改判成固定翼:生效的閘門用『勾選之後』比(勾選只會放寬)——固定翼的『不提供』比勾選後的 QuadPlane 嚴,所以**勾選前後**都是它:
    沒有勾選框(不會出現一勾就消失、永遠不給數值的勾選框),草案區寫『這個機型不提供』,永遠沒有數值、不匯出 .param。"""
    p = make_panel()
    run_j1(p, hero_ld)
    p.set_report(hero_report, hero_ld.t_base)
    p.set_vehicle_override("plane")
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "plane" and not p.job_core.active, 30000)
    pump(80)
    show_params(p)
    pg = p.page_params
    for ack in (False, True):
        p.set_acknowledged(ack)
        pump(40)
        g = p.gate()
        assert g.requires_ack is False and g.show_values is False and g.allow_param_export is False, (ack, g)
        assert pg.chk_ack.isHidden() and not pg.chk_ack.isVisible() and not pg.draft_values_shown(), ack
        assert pg.lbl_draft_note.text() == params_page.HIDDEN_NA, ack
    p.set_vehicle_override(None)
    assert wait_until(lambda: p.profile_info is not None and p.profile_info.profile.kind == "quadplane" and not p.job_core.active, 30000)
    p.set_acknowledged(False)
    assert p.gate().requires_ack and pg.chk_ack.isVisible()                          # 自動偵測回到 QuadPlane:勾選框回來


def test_ack_resets_on_every_log_change(make_panel, synth, hero_ld, hero_report):
    """D5:『我了解這是未查證草案』只對這一份 log;換 log(合成 QuadPlane → Hero)就重設,勾選框回到未勾,不存檔。"""
    p = make_panel()
    run_j1(p, synth["qp"])
    p.set_report(hero_report, hero_ld.t_base)                                         # (任何 QuadPlane 報告都行)
    show_params(p)
    p.page_params.chk_ack.click()
    pump(40)
    assert p.acknowledged and p.page_params.chk_ack.isChecked()
    run_j1(p, hero_ld)
    assert not p.acknowledged and not p.page_params.chk_ack.isChecked()
    p.set_report(hero_report, hero_ld.t_base)
    assert p.gate().show_values is False and not p.page_params.draft_values_shown()


def test_hero_param_export_opens_only_after_acknowledgment(make_panel, hero_ld, hero_report, tmp_path):
    """Hero 的韌體是『未查證』:勾選後才允許 .param 匯出(「調參」頁的匯出鍵跟著開關),取消勾選又關上。"""
    p = make_panel()
    run_j1(p, hero_ld)
    p.set_report(hero_report, hero_ld.t_base)
    assert p.profile_info.profile.kind == "quadplane" and not p.profile_info.fw_verified
    for ack in (False, True, False):
        p.set_acknowledged(ack)
        g = p.gate()
        assert g.allow_param_export is ack and g.show_values is ack and g.draft
        assert p.tuning.is_draft_only() and p.tuning.btn_export.isEnabled() is ack
    assert p.tuning.export_param(str(tmp_path / "no.param")) == 0 and not (tmp_path / "no.param").exists()
    p.set_acknowledged(True)
    out = tmp_path / "hero.param"
    assert p.tuning.export_param(str(out)) >= 1
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# 草案") and "Q_A_RAT_YAW_P,0.144" in text


@pytest.mark.parametrize("which", ("bin", "tables"))
def test_copter_p_high_draft_lists_atc_rat_rll_p_decrease(make_panel, sim_p_high, which):
    """多旋翼 p_high:草案區照舊列出 ``ATC_RAT_RLL_P`` 的『↓ 調低』(沒有勾選框,閘門照舊顯示數值);
    記憶體表格(模擬資料)的事實區寫原因,草案區照常看得到(code-lens 10)。"""
    ld, rep = sim_p_high[which]
    p = make_panel()
    run_j1(p, ld)
    p.set_report(rep, ld.t_base)
    show_params(p)
    pg = p.page_params
    g = p.gate()
    assert g.show_values and g.allow_param_export and not g.requires_ack
    assert not pg.chk_ack.isVisible() and pg.draft_values_shown()
    shown = "\n".join(pg.draft_texts())
    assert "ATC_RAT_RLL_P" in shown and "↓ 調低" in shown
    assert pg.draft_box.isVisible() and pg.lbl_scope.isVisible()
    if which == "tables":
        assert pg.state == PT.STATUS_NA and worker.NOTE_SIMULATED in pg.placeholder_text and pg.stack_facts.currentIndex() == 0
        assert not pg.btn_load.isEnabled() and p.load_param_file(str(ROOT / "x.param")) is False
    else:
        assert pg.stack_facts.currentIndex() == 1 and tree_rows(pg.tree)["ATC_RAT_RLL_P"][1]


# ================================================================ 2. 事實:log 內的參數、參數檔、差異方向、名單

def test_log_params_grouped_with_inflight_changes(make_panel, synth):
    """合成 QuadPlane:``Q_A_RAT_RLL_P`` 在 41 s 從 0.12 改成 0.13 → 樹的『VTOL rate』群組、log 值 0.13、『改 1 次(首次 m:ss)』;分頁 ▲『飛行中改過 1 個參數』。"""
    ld = synth["qp"]
    lp = worker.log_params(worker.profile_info(ld.index, ld.path))
    assert lp.note == "" and lp.n_changes == 1 and lp.n_params >= len(lp.rows) > 0
    row = next(r for r in lp.rows if r.name == "Q_A_RAT_RLL_P")
    assert row.group == "VTOL rate（C）" and row.text == "0.13" and row.changes == ((pytest.approx(41.0), "0.12", "0.13"),)
    present = list(dict.fromkeys(r.group for r in lp.rows))                           # 群組依 groups_for 的順序,群組內依名稱
    assert present == [g for g, _ in paramfile.TUNING_GROUPS if g in present]
    for g in present:
        names = [r.name for r in lp.rows if r.group == g]
        assert names == sorted(names)
    p = make_panel()
    run_j1(p, ld)
    show_params(p)
    pg = p.page_params
    rows = tree_rows(pg.tree)
    assert rows["Q_A_RAT_RLL_P"][:3] == ["Q_A_RAT_RLL_P", "0.13", f"改 1 次(首次 {clock_text(41.0, ld.t_base)})"]
    assert rows["Q_A_RAT_RLL_P"][3:] == ["", ""]                                      # 沒有載入參數檔:檔案欄是空的
    assert [pg.tree.headerItem().text(c) for c in range(5)] == list(params_page.TREE_HEADERS)
    assert pg.state == PT.STATUS_WARN and pg.state_tip == "飛行中改過 1 個參數" and p._glyphs[pg].state == PT.STATUS_WARN
    assert pg.cmb_fw.currentData() is None and pg.cmb_fw.itemText(0) == params_page.FW_NONE_TEXT          # D7:預設不檢查名單
    assert [pg.cmb_fw.itemData(i) for i in range(pg.cmb_fw.count())] == [None, "874611a", "plane-4.6.3", "copter-4.6.1"]
    assert p.job_logparams.started == 1
    p.tabs.setCurrentWidget(p.page_events)
    p.tabs.setCurrentWidget(pg)
    pump(60)
    assert p.job_logparams.started == 1                                               # 同一份 log、同一個機型:不重做


@pytest.mark.parametrize("variant", ("plain", "firmware", "against"))
def test_param_file_bytes_equal_cli(make_panel, hero_ld, tmp_path, variant, audit_guard):  # noqa: F811
    """載入 Hero 的 ``hero.param``(+ ``--firmware 874611a`` / ``--against`` 廠商參數檔):參數頁的產物寫成檔案,與 CLI ``pid params`` 的輸出逐位元相同。"""
    hero_param = real_logs.HERO_PARAM.path
    assert hero_param.is_file(), hero_param
    p = make_panel()
    run_j1(p, hero_ld)
    show_params(p)
    pg = p.page_params
    argv = ["pid", "params", str(hero_param)]
    if variant == "firmware":
        i = pg.cmb_fw.findData("874611a")
        pg.cmb_fw.setCurrentIndex(i)
        pg.cmb_fw.activated.emit(i)
        argv += ["--firmware", "874611a"]
    res = load_and_wait(p, hero_param)
    if variant == "against":
        res = load_and_wait(p, VENDOR_HERO, "b")
        argv += ["--against", str(VENDOR_HERO)]
        assert res.against == str(VENDOR_HERO) and res.data["diff"] is not None
        assert pg.tree_against.isVisible() and pg.tree_against.topLevelItemCount() == len(res.data["diff"]["changed"])
    assert res.firmware == ("874611a" if variant == "firmware" else None)
    gui, cli_dir = tmp_path / "gui", tmp_path / "cli"
    audit_guard.protect(hero_param, real_logs.require("hero"))
    audit_guard.track_writes = True
    api.write_files(gui, "params", res.data, res.md)
    assert cli.main([*argv, "--out", str(cli_dir)]) == 0
    for name in ("params.json", "params.md"):
        assert (gui / name).read_bytes() == (cli_dir / name).read_bytes(), name
    assert audit_guard.stray_writes([tmp_path], probe_dirs=[tmp_path]) == []
    assert set(p.products()) >= {"params", "param_vs_log"} and p.products()["params"] == (res.data, res.md)
    vc = res.data["version_check"]
    chips = [c.text() for c in pg.chip_labels]
    if variant == "firmware":
        assert vc["checked"] is True and any(t.startswith("不在名單 ") for t in chips) and "未檢查名單" not in chips
    else:
        assert vc is None and "未檢查名單" in chips
    assert p._glyphs[pg].state in (STATUS_DONE, PT.STATUS_WARN)


def test_log_diff_direction_is_file_to_log(make_panel, synth, tmp_path):
    """檔案 ``Q_A_RAT_RLL_P,0.10`` vs log 0.13 → 相對變化 +30 %(= (log − 檔案)／|檔案|,分析器 ``paramfile.diff``);欄名『檔案→log』;
    log 有、檔案沒有的參數寫『檔案沒有』;GUI 才有的產物 ``param_vs_log`` 進產物清單。"""
    prm = tmp_path / "a.param"
    prm.write_text("Q_A_RAT_RLL_P,0.10\nQ_M_THST_HOVER,0.37\nFILE_ONLY_X,1\n", encoding="utf-8")
    p = make_panel()
    run_j1(p, synth["qp"])
    show_params(p)
    res = load_and_wait(p, prm)
    d = res.log_diff
    c = next(x for x in d["changed"] if x["name"] == "Q_A_RAT_RLL_P")
    assert c["a"] == "0.1" and c["b"] == "0.13" and c["rel"] == pytest.approx(0.30, abs=1e-6)
    assert d["only_a"] == ["FILE_ONLY_X"] and "Q_M_THST_HOVER" not in [x["name"] for x in d["changed"]]
    pg = p.page_params
    rows = tree_rows(pg.tree)
    assert pg.tree.headerItem().text(4) == "檔案→log"
    assert rows["Q_A_RAT_RLL_P"][3:] == ["0.1", "+30.0 %"] and rows["Q_M_THST_HOVER"][3] == params_page.SAME_TEXT
    assert any(v[3] == params_page.FILE_MISSING for k, v in rows.items() if k in d["only_b"])
    pg.diff_plot.flush_draw()
    assert pg.diff_plot.bars == [("Q_A_RAT_RLL_P", pytest.approx(30.0, abs=1e-4))]
    assert {"只在檔案 1", "不同 1", "未檢查名單"} <= {t.text() for t in pg.chip_labels}
    prods = p.products()
    assert prods["param_vs_log"][0] is d and "檔案 → log" in prods["param_vs_log"][1] and "+30.0 %" in prods["param_vs_log"][1]
    assert os.path.basename(str(prm)) in pg.lbl_file.text() and res.data["sha256"][:12] in pg.lbl_file.text()
    assert pg.btn_against.isEnabled() and pg.btn_unload.isEnabled()
    pg.btn_unload.click()
    pump(60)
    assert p._param_res is None and p._param_req is None and "params" not in p.products() and pg.lbl_file.text() == ""
    assert not pg.btn_against.isEnabled() and tree_rows(pg.tree)["Q_A_RAT_RLL_P"][3:] == ["", ""]


def test_firmware_combo_defaults_to_no_list_and_family_mismatch_is_reported(make_panel, ld124, tmp_path):
    """log 124(ArduCopter 4.6.1):名單預設不檢查(不替它默默套 874611a);選了 ArduPlane 的 874611a 名單 → 分析器回報 ``checked: false``,
    頁面照它顯示『▲ 名單不適用』(原因在 tooltip),分頁 ▲;改選 copter-4.6.1 → 逐名檢查。"""
    prm = tmp_path / "copter.param"
    prm.write_text("ATC_RAT_RLL_P,0.135\nATC_RAT_PIT_P,0.135\nMOT_THST_HOVER,0.2\n", encoding="utf-8")
    p = make_panel()
    run_j1(p, ld124, timeout_ms=120000)
    show_params(p)
    pg = p.page_params
    assert pg.firmware() is None
    res = load_and_wait(p, prm)
    assert res.data["version_check"] is None and "未檢查名單" in [c.text() for c in pg.chip_labels]
    n = p.job_paramfile.started
    i = pg.cmb_fw.findData("874611a")
    pg.cmb_fw.setCurrentIndex(i)
    pg.cmb_fw.activated.emit(i)                                                       # 換名單 → 重新分析(同一個檔)
    assert wait_until(lambda: p.job_paramfile.started > n and not p.job_paramfile.active, 30000)
    pump(80)
    vc = p._param_res.data["version_check"]
    assert vc["checked"] is False and vc["firmware"] == "874611a" and vc["reason"]
    chip = next(c for c in pg.chip_labels if c.text() == "▲ 名單不適用")
    assert chip.toolTip() == vc["reason"]
    assert pg.state == PT.STATUS_WARN and "參數名清單不適用" in pg.state_tip
    i = pg.cmb_fw.findData("copter-4.6.1")
    pg.cmb_fw.setCurrentIndex(i)
    pg.cmb_fw.activated.emit(i)
    assert wait_until(lambda: p._param_res is not None and p._param_res.firmware == "copter-4.6.1" and not p.job_paramfile.active, 30000)
    pump(80)
    assert p._param_res.data["version_check"]["checked"] is True and "▲ 名單不適用" not in [c.text() for c in pg.chip_labels]


# ================================================================ 3. 工作:排隊、換 log 作廢、拒絕的情況、Markdown

def test_param_file_request_is_queued_until_the_profile_arrives(make_panel, synth, tmp_path):
    """機型還沒偵測(分頁還沒顯示、J1 沒跑)就要求載入:排隊並寫『等機型偵測…』,參數工作不啟動;機型一到就開始。"""
    prm = tmp_path / "q.param"
    prm.write_text("Q_A_RAT_RLL_P,0.10\n", encoding="utf-8")
    p = make_panel(show=False)
    p.set_logdata(synth["qp"])
    pump(80)
    assert p.load_param_file(str(prm)) is True
    assert p.page_params.lbl_status.text() == panel_mod.MSG_PARAM_QUEUED and p.job_paramfile.started == 0 and p.job_core.started == 0
    p.show()
    assert wait_until(lambda: p.job_paramfile.started == 1 and not p.job_paramfile.active, 30000)
    pump(80)
    assert p._param_res is not None and p._param_res.path == str(prm) and p._param_res.log_diff is not None
    assert p.page_params.lbl_status.text() == ""


def test_params_jobs_are_invalidated_on_log_change(make_panel, synth, tmp_path, monkeypatch):
    """換 log 時參數工作一律作廢(code-lens 3):卡住的參數檔工作放行後,它的結果被丟棄(``dropped``)、不畫上新的 log、鍵清掉——
    鍵裡的舊 ``PidSession`` 不會讓舊的 LogIndex 活著。"""
    gate, entered = threading.Event(), threading.Event()
    real = worker.param_file

    def slow(info, path, firmware, against=None):
        entered.set()
        gate.wait(10)
        return real(info, path, firmware, against)

    monkeypatch.setattr(worker, "param_file", slow)
    prm = tmp_path / "b.param"
    prm.write_text("Q_A_RAT_RLL_P,0.10\n", encoding="utf-8")
    p = make_panel()
    run_j1(p, synth["qp"])
    show_params(p)
    assert p.job_logparams.key is not None and p._log_params is not None
    p.tabs.setCurrentWidget(p.page_events)                                            # 參數頁藏著:新 log 不會再啟動 log 內參數的工作
    assert p.load_param_file(str(prm)) is True
    assert wait_until(entered.is_set, 10000) and p.job_paramfile.active
    p.set_logdata(synth["cop"])
    assert p.job_paramfile.key is None and p.job_logparams.key is None and not p.job_paramfile.active
    assert p._param_res is None and p._param_req is None and p._log_params is None
    dropped = p.job_paramfile.dropped
    gate.set()
    assert wait_until(lambda: not p.job_paramfile.is_alive(), 10000)
    pump(150)
    assert p.job_paramfile.dropped > dropped and p._param_res is None and "params" not in p.products()
    assert p.page_params.lbl_file.text() == ""
    assert wait_until(lambda: p.job_core.started >= 2 and not p.job_core.active, 30000)
    pump(60)
    assert p.job_logparams.key is None and p._param_res is None


def test_a_new_param_file_protects_then_drops_the_previous_result(make_panel, synth, tmp_path, monkeypatch):
    """D11:載入 P1(目錄 A)成功後再載入 P2(目錄 B)。P2 還在分析時 ``products()`` 仍是 P1 的結果 → P1 的目錄也受保護(``export_inputs`` 含 P1,
    匯出到 A 被拒、A 沒有多任何檔案);P2 讀檔失敗(例:被鎖住)→ P1 的結果放掉(產物、頁面、報告都不再把 P1 當成這次的要求)。"""
    a_dir, b_dir = tmp_path / "p1", tmp_path / "p2"
    a_dir.mkdir()
    b_dir.mkdir()
    p1, p2 = a_dir / "P1.param", b_dir / "P2.param"
    for prm in (p1, p2):
        prm.write_text("Q_A_RAT_RLL_P,0.10\n", encoding="utf-8")
    p = make_panel()
    run_j1(p, synth["qp"])
    res1 = load_and_wait(p, p1)
    assert res1.path == str(p1) and "params" in p.products()
    gate, entered = threading.Event(), threading.Event()
    real = worker.param_file

    def locked(info, path, firmware, against=None):
        if os.path.basename(str(path)) == "P2.param":
            entered.set()
            gate.wait(10)
            raise PermissionError(13, "檔案被鎖住", str(path))
        return real(info, path, firmware, against)

    monkeypatch.setattr(worker, "param_file", locked)
    msgs: list[str] = []
    p.message.connect(msgs.append)
    try:
        assert p.load_param_file(str(p2)) is True
        assert wait_until(entered.is_set, 10000) and p.job_paramfile.active
        assert p._param_req == (str(p2), None) and p._param_res is res1 and p.products()["params"][0] is res1.data      # 進行中:產物仍是 P1
        assert str(p1) in p.export_inputs() and str(p2) in p.export_inputs()
        with pytest.raises(ValueError):
            p.export_to("products", str(a_dir))                                      # 不可以寫在 P1 旁邊(產物裡有 P1 的結果)
        assert sorted(os.listdir(a_dir)) == ["P1.param"]
    finally:
        gate.set()
    assert wait_until(lambda: not p.job_paramfile.active, 10000)
    pump(150)
    assert msgs and "PermissionError" in msgs[-1] and "PermissionError" in p.page_params.lbl_status.text()
    assert p._param_res is None and "params" not in p.products() and "param_vs_log" not in p.products()
    assert p.page_params.lbl_file.text() == "" and p._param_req == (str(p2), None)
    assert str(p1) not in p.export_inputs() and res1.md.strip() and res1.md not in p.report_text()


def test_load_param_file_refusals(make_panel, synth, tmp_path, qapp):
    """沒有 log、對照檔沒有本檔、檔案讀不到 → 訊息、不啟動;header 的〔載入 .param…〕有 log 才可用;未知的槽是程式錯誤。"""
    p = make_panel()
    msgs: list[str] = []
    p.message.connect(msgs.append)
    assert p.load_param_file(str(tmp_path / "x.param")) is False and msgs[-1] == "先載入 log"
    assert not p.header.btn_param.isEnabled() and p.header.btn_param.toolTip()
    run_j1(p, synth["qp"])
    assert p.header.btn_param.isEnabled()
    assert p.load_param_file(str(tmp_path / "y.param"), "b") is False and "本檔" in msgs[-1]
    assert p.load_param_file(str(tmp_path / "missing.param")) is False and "讀不到" in p.page_params.lbl_status.text()
    assert p.job_paramfile.started == 0
    with pytest.raises(ValueError):
        p.load_param_file(str(tmp_path / "x.param"), "c")


def test_worker_keeps_markdown(synth):
    """背景工作保留各產物的 Markdown,與 ``api.run_*`` 逐字相同(匯出 / 報告用);盤點的產物 dict 也原樣保留。"""
    ld = synth["qp"]
    ctx = FakeCtx()
    worker.run_core(ld.index, ld.path, ctx)
    st = dict(ctx.parts)
    info = worker.profile_info(ld.index, ld.path)
    with DataFlashLog(synth["paths"]["qp"]) as log:
        inv = api.run_inventory(log)
        seg = api.run_segments(log)
        prods = {k: getattr(api, f"run_{k}")(log) for k in ("rate", "balance", "yaw")}
    im = st[STAGE_INVENTORY].value
    assert im.md == inv.md and im.data["files"][0]["analyses"] == inv.data["files"][0]["analyses"]
    assert st[STAGE_SEGMENTS].md == seg.md and worker.segments_md(st[STAGE_SEGMENTS].value) == seg.md
    for k, prod in prods.items():
        ev = worker.run_evidence(k, info, st[STAGE_SEGMENTS].value, FakeCtx())
        assert ev.md == prod.md, k
    assert worker.firmware_choices() == (("874611a", "ArduPlane V4.8.0-dev (874611aa) A8 SITL 全表"),
                                         ("plane-4.6.3", "ArduPlane V4.6.3 (3fc7011a)，取自 Hero 2026-10-26 log 的 PARM（非原始碼；被 ENABLE 關掉的參數群不在表內）"),
                                         ("copter-4.6.1", "ArduCopter V4.6.1 (57591cb8) 全表，取自 log 00000124.BIN 的 PARM（非原始碼）"))
    sim = worker.log_params(ProfileInfo(info.profile, simulated=True))
    assert sim == LogParams((), note=worker.NOTE_SIMULATED)
