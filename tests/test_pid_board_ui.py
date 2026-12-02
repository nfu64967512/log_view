"""PID 看板頁 ``ui/pid/pages/board.py``(改版計畫 2 Task 2)與它在 ``PidPanel`` 的接線(Task 3)。

看板只讀引擎 A 的報告、政策閘門、PARM 與 balance 產物;卡片可編排(計畫 1 的 ``WidgetBoard``),版面存在暫存 ini(不碰使用者的登錄)。
依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from core.pid_types import STATUS_NA, STATUS_WARN, ProposalGate  # noqa: E402
from core.tuning_model import DIR_UP, SEV_OK, SEV_WARN, AxisAnalysis, Finding, Suggestion, TuningReport  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.pid.pages.board import BoardPage  # noqa: E402

OPEN = ProposalGate(True, True, "", "")
DRAFT = ProposalGate(False, False, "草案（啟發式，未經證據驗證）", "要勾選", draft=True, requires_ack=True)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


def sample_report(prefix="ATC_", flight_s=10.0, t_off=0.0):
    t = t_off + np.arange(800) * 0.0025
    axes = {a: AxisAnalysis(a, "rate", 400.0, t, 60 * np.sin(t * 3), 60 * np.sin(t * 3 - 0.1),
                            metrics={"lag_ms": 40.0, "rms_err": 6.2, "overshoot_pct": 3.0}, verdict=SEV_OK)
            for a in ("roll", "pitch", "yaw")} if flight_s > 0 else {}
    f = [Finding("rate_soft", SEV_WARN, "roll", "Roll 反應偏慢", "", [Suggestion(prefix + "RAT_RLL_P", DIR_UP, "", 0.27, 0.3)])] if axes else []
    if axes:
        axes["roll"].verdict = SEV_WARN
    return TuningReport(0.0, 2.0, flight_s, "copter", "quad X", prefix, {}, axes, f, {prefix + "RAT_RLL_P": 0.27})


def sample_balance():
    return {"windows": [{"label": "steady_hover", "duration_s": 5.0,
                         "motors": {"1": {"mean_us": 1550, "min_us": 1500, "max_us": 1600, "mean_frac": 0.55},
                                    "2": {"mean_us": 1470, "min_us": 1400, "max_us": 1500, "mean_frac": 0.47}}}]}


def make_page(tmp_path) -> BoardPage:
    p = BoardPage(settings=QSettings(str(tmp_path / "board.ini"), QSettings.Format.IniFormat))
    p.resize(1400, 1000)
    p.show()                                   # 版面要顯示過才有真正的寬度(否則 WidgetBoard 以為是窄版)
    QApplication.processEvents()
    return p


def text_of(p: BoardPage) -> str:
    return "\n".join(p.texts())


def test_board_cards_and_default_layout(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    QApplication.processEvents()
    assert list(p.cards) == ["roll", "pitch", "yaw", "track", "thr", "motors", "steps", "filter"]
    assert [p.board.span(k) for k in p.cards] == [4, 4, 4, 8, 4, 4, 4, 4]


def test_board_shows_model_text(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, {"ATC_RAT_RLL_P": 0.27}, 0.0)
    t = text_of(p)
    assert "Roll Rate PID" in t and "P 反應力" in t and "→ 0.3" in t and "建議調整" in t and "正常" not in t
    assert p.cards["roll"].chip.text() == "▲ 建議調整" and p.state == STATUS_WARN


def test_board_placeholders(qapp, tmp_path):
    p = make_page(tmp_path)
    p.clear()
    assert p.placeholder_text and p.state is None
    p.set_data(sample_report(flight_s=0.0), OPEN, None, 0.0)
    assert p.state == STATUS_NA and "飛行" in p.placeholder_text


def test_ack_checkbox_only_for_draft_and_emits(qapp, tmp_path):
    p = make_page(tmp_path)
    got = []
    p.ackChanged.connect(got.append)
    p.set_data(sample_report(prefix="Q_A_"), DRAFT, None, 0.0)
    assert p.chk_ack.isVisibleTo(p) and "→" not in text_of(p)
    p.chk_ack.setChecked(True)
    assert got == [True]
    p.set_data(sample_report(), OPEN, None, 0.0)
    assert not p.chk_ack.isVisibleTo(p)


def test_track_chart_styles_and_readout(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(t_off=100.0), OPEN, None, 100.0)          # 絕對秒 100 起;顯示用相對秒
    c = p.chart
    assert c.line_target.get_linestyle() == "-" and c.line_actual.get_linestyle() == "--"
    r = c.readout(0.5)
    assert r.startswith("0.50 s") and "目標" in r and "實際" in r
    p.axis_buttons["pitch"].click()
    assert p.chart.axis == "pitch"


def test_motors_card_placeholder(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    p.set_balance(None, "這個機型不適用")
    assert "不適用" in text_of(p)
    p.set_balance(sample_balance())
    assert "M1 比平均高" in text_of(p)


def test_edit_toggle_drives_board(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    p.btn_edit.click()
    assert p.board.is_edit() and p.board.tray.isVisibleTo(p)


def test_export_png(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    assert p.export_png(str(tmp_path / "b.png")) and (tmp_path / "b.png").stat().st_size > 1000


# ================================================================ Task 3:PidPanel 的接線

@pytest.fixture(scope="module")
def sim_ld():
    from core import sim_tuning
    ld, _info = sim_tuning.make_tuning_sim("p_high", fast_log=True, pid_log=True)
    return ld


@pytest.fixture(scope="module")
def sim_report(sim_ld):
    from core import tuning
    return tuning.analyze(sim_ld, sim_ld.t_base, sim_ld.t_last)


@pytest.fixture(scope="module")
def qp_report(sim_report):
    import dataclasses
    return dataclasses.replace(sim_report, param_prefix="Q_A_")          # 引擎 A 看出 QuadPlane:草案,要勾選才顯示建議值


@pytest.fixture(scope="module")
def ground_report():
    return TuningReport(0.0, 60.0, 0.0, "copter", "quad X", "ATC_", {}, {}, [], {})


@pytest.fixture
def make_panel(qapp):
    from ui.pid.panel import PidPanel
    made = []

    def make():
        p = PidPanel()
        p.resize(1300, 900)
        p.show()
        QApplication.processEvents()
        made.append(p)
        return p

    yield make
    for p in made:
        p.shutdown()
        p.close()
    QApplication.processEvents()


def test_board_is_default_page_and_more_menu(make_panel):
    p = make_panel()
    assert p.tabs.widget(0) is p.page_board and p.tabs.currentWidget() is p.page_board
    assert not p.tabs.tabBar().isVisible()
    names = [a.text().split(" ")[0] for a in p.header.btn_pages.menu().actions()]
    assert names[:3] == ["看板", "摘要", "判讀"] and len(names) == 12
    p.header.btn_pages.menu().actions()[1].trigger()
    assert p.tabs.currentWidget() is p.page_summary and p.header.btn_pages.text().startswith("摘要")


def test_board_follows_engine_a_report(make_panel, sim_report):
    p = make_panel()
    p.set_report(sim_report, 0.0)
    assert p.page_board.state is not None and "Roll Rate PID" in "\n".join(p.page_board.texts())


def test_board_hides_values_until_acknowledged(make_panel, qp_report):
    p = make_panel()
    p.set_report(qp_report, 0.0)
    assert "→" not in "\n".join(p.page_board.texts()) and p.page_board.chk_ack.isVisibleTo(p.page_board)
    p.page_board.chk_ack.setChecked(True)
    assert p.acknowledged and p.page_params.chk_ack.isChecked()
    assert "→" in "\n".join(p.page_board.texts())                       # 勾選後才看得到建議值


def test_board_na_for_ground_report(make_panel, ground_report):
    p = make_panel()
    p.set_report(ground_report, 0.0)
    assert p.page_board.state == STATUS_NA and p._glyphs[p.page_board].state == STATUS_NA


def test_board_clears_on_new_log(make_panel, sim_report):
    p = make_panel()
    p.set_report(sim_report, 0.0)
    p.set_logdata(None)
    p.set_report(None)
    assert "Roll Rate PID" not in "\n".join(p.page_board.texts()) and p.page_board.placeholder_text


# ================================================================ 審查修正(計畫 2 的最後審查)

def test_board_shows_engine_failure_and_progress(make_panel, sim_ld):
    """I2:已載入 log 時,引擎 A 還沒跑或失敗,看板照主視窗給調參頁的訊息寫,不寫「載入 log 後…」。"""
    from core.pid_types import STATUS_FAIL
    p = make_panel()
    p.set_logdata(sim_ld)
    p.set_report(None, message="切到這個分頁時開始分析")
    assert p.page_board.placeholder_text == "切到這個分頁時開始分析"
    p.set_report(None, message="分析失敗:ValueError: x")
    assert p.page_board.state == STATUS_FAIL and "ValueError: x" in p.page_board.placeholder_text


def test_motors_card_failure_reason(qapp, tmp_path, make_panel):
    """I4:balance 失敗只寫第一行並標「✕ 失敗」;上游(事件切段 / J1)讓馬達頁不適用時,看板照馬達頁的原因寫。"""
    pg = make_page(tmp_path)
    pg.set_data(sample_report(), OPEN, None, 0.0)
    pg.set_balance(None, "ValueError: boom\n\nTraceback (most recent call last):\n  x", "失敗")
    t = text_of(pg)
    assert "ValueError: boom" in t and "Traceback" not in t and pg.cards["motors"].chip.text() == "✕ 失敗"
    p = make_panel()
    p.page_motors.show_na("這個框架沒有可分析的懸停")
    p._sync_glyphs()
    assert "這個框架沒有可分析的懸停" in p.page_board.lbl_motors.text() and p.page_board.cards["motors"].chip.text() == "不適用"


def test_angle_level_chart_units(qapp, tmp_path):
    """I6:角度層級的軸,讀數與數字磚寫 °,不寫 °/s。"""
    r = sample_report()
    for a in r.axes.values():
        a.level = "angle"
    pg = make_page(tmp_path)
    pg.set_data(r, OPEN, None, 0.0)
    assert "°/s" not in pg.chart.readout(0.5) and pg.metric_labels["rms"].text().endswith(" °")
