"""「失事分析」頁 ``ui/crash.py`` 的小工具板(改版計畫 4 Task 2)。

假報告(tests/test_crash_model.py),版面存在暫存 ini;摘要圖的繪製換成替身(真實 log 的出圖在 test_crash_card 驗)。
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from test_crash_model import ADVICE, ranked_rep  # noqa: E402

from ui import crash_card, theme  # noqa: E402
from ui.crash import CrashPanel  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture
def panel(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(crash_card, "render_card", lambda rep, ld, fig: None)
    p = CrashPanel(settings=QSettings(str(tmp_path / "c.ini"), QSettings.Format.IniFormat))
    p.resize(1500, 1000)
    p.show()
    QApplication.processEvents()
    yield p
    p.close()


def test_default_cards(panel):
    assert panel.board.visible_keys() == ["verdict", "causes", "events", "evidence", "actions"]
    assert set(panel.board.state()["hidden"]) >= {"card", "report"}
    assert [panel.board.span(k) for k in ("verdict", "causes", "events", "evidence", "actions")] == [4, 4, 4, 8, 4]
    for b in (panel.btn_edit, panel.btn_analyze, panel.btn_png, panel.btn_report, panel.btn_copy, panel.btn_save):
        assert b.toolTip()


def test_crash_page_placeholder(panel):
    panel.set_report(None, message="載入 log 後分析")
    assert panel.lbl_head.text() == "載入 log 後分析" and panel.tbl_h.rowCount() == 0 and panel.tbl_t.rowCount() == 0
    assert not panel.btn_png.isEnabled() and not panel.btn_copy.isEnabled()
    panel.set_report(ranked_rep(failed_modules=["motor"]))
    assert panel.tbl_h.rowCount() == 6 and panel.tbl_t.rowCount() == 4 and panel.btn_png.isEnabled()
    assert "缺必要證據" in panel.tbl_h.item(1, 2).toolTip() and "非機率" in panel.lbl_share.text()
    assert panel.tbl_h.item(4, 2).text() == "— 已排除（信心中）" and "不代表沒問題" in panel.lbl_na.text()
    assert panel.tbl_h.item(1, 2).text().endswith("▲ 缺證據") and "缺證據" not in panel.tbl_h.item(4, 2).text()
    assert panel.lbl_head.toolTip() == "觸地後飛控沒判定落地。"
    assert "部分偵測模組未執行" in panel.lbl_limits.text()
    assert "後果不是原因" in panel.board.card("events").lbl_headline.text()
    panel.tbl_h.selectRow(4)
    assert "排除依據" in panel.txt_detail.toPlainText() and "15.8 V" in panel.txt_detail.toPlainText()
    assert "1255.2 s" in panel.lbl_kpis.text() and "4.6 g" in panel.lbl_kpis.text()
    assert panel.board.card("verdict").lbl_headline.text() == crash_card.headline(ranked_rep())
    assert panel.lbl_actions[0].text().endswith("降落最後階段改用 LAND") and panel.lbl_actions[0].toolTip() == ADVICE
    assert panel.board.card("evidence").lbl_headline.text() == "姿態誤差 >10° 到 >30° 花了 2.2 s"
    panel.set_report(None, message="清掉")
    assert panel.tbl_h.rowCount() == 0 and not panel.board.card("evidence").lbl_headline.isVisibleTo(panel)
    assert all(not lab.isVisibleTo(panel) for lab in panel.lbl_actions[1:])
    assert panel.lbl_na.text() == "" and panel.lbl_limits.text() == "" and not panel.board.card("causes").lbl_headline.isVisibleTo(panel)


def test_event_click_seeks(panel):
    panel.set_report(ranked_rep())
    got = []
    panel.seekRequested.connect(got.append)
    panel.tbl_t.cellClicked.emit(2, 0)
    assert got == [100.0 + 1258.9]


def test_set_time_only_visible(panel, monkeypatch):
    calls = []
    monkeypatch.setattr(panel.plot, "set_time", calls.append)
    panel.set_time(5.0)
    assert calls == [5.0]
    panel.board.set_hidden("evidence", True)
    QApplication.processEvents()
    calls.clear()
    panel.set_time(6.0)
    assert calls == []
    panel.board.set_hidden("evidence", False)
    for _ in range(3):
        QApplication.processEvents()
    assert calls == [6.0]


def test_report_button_toggles_card(panel):
    assert "report" not in panel.board.visible_keys()
    panel.btn_report.click()
    assert "report" in panel.board.visible_keys() and panel.btn_report.isChecked()
    panel.btn_report.click()
    assert "report" not in panel.board.visible_keys()
    panel.board.set_hidden("report", False)
    assert panel.btn_report.isChecked()


def test_png_export_with_card_hidden(panel, tmp_path, monkeypatch):
    got = []
    monkeypatch.setattr(crash_card, "save_card_png", lambda rep, ld, path: got.append(path))
    assert panel.save_card_png(str(tmp_path / "x.png")) is None
    panel.set_report(ranked_rep())
    assert "card" not in panel.board.visible_keys()
    assert panel.save_card_png(str(tmp_path / "x")) == str(tmp_path / "x.png") and got == [str(tmp_path / "x.png")]


def test_causes_headline_for_insufficient_and_no_failure(panel):
    from core.crash.engine import CrashReport
    from core.crash.hypotheses import HypScore
    from core.crash.types import Anchors
    panel.set_report(ranked_rep(verdict="insufficient", hypotheses=[
        HypScore("H_NAV_FAILURE", "導航估計漂移", score=1.0, status="candidate", share=1.0)]))
    assert panel.board.card("causes").lbl_headline.text() == "候選，不是結論"
    panel.set_report(CrashReport(end_type="normal_landing", verdict="no_failure", anchors=Anchors()))
    assert panel.board.card("causes").lbl_headline.text() == "沒有原因排名（沒有失事或未解鎖）"


def test_resize_from_narrow_catches_up_playhead(panel, monkeypatch):
    """窄版時證據圖排在畫面外、拿不到播放頭;放寬後它回到畫面上,要補上目前的時刻(不用捲動)。"""
    calls = []
    monkeypatch.setattr(panel.plot, "set_time", calls.append)
    panel.resize(800, 1000)
    for _ in range(3):
        QApplication.processEvents()
    panel.set_time(7.0)
    assert calls == []
    panel.resize(1500, 1000)
    for _ in range(3):
        QApplication.processEvents()
    assert calls and calls[-1] == 7.0
