"""「光流校準」頁 ``ui/flowcal.py`` 的小工具板(改版計畫 5 Task 2)。光流模擬資料;版面存在暫存 ini。"""
from __future__ import annotations

import dataclasses
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from core import flowcal, sim_flow  # noqa: E402
from ui import theme  # noqa: E402
from ui.flow_model import flow_summary  # noqa: E402
from ui.flowcal import FlowCalPanel  # noqa: E402


@pytest.fixture(scope="module")
def sim():
    ld, _ = sim_flow.make_flow_sim()
    return ld, flowcal.analyze(ld)


@pytest.fixture
def panel(tmp_path):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    p = FlowCalPanel(settings=QSettings(str(tmp_path / "f.ini"), QSettings.Format.IniFormat))
    p.resize(1500, 1000)
    p.show()
    QApplication.processEvents()
    yield p
    p.close()


def test_default_cards(panel):
    assert panel.board.visible_keys() == ["sug", "replay", "fit", "tips", "checks"]          # 主圖在第一屏
    assert [panel.board.span(k) for k in ("sug", "replay", "fit", "tips", "checks")] == [12, 12, 6, 6, 12]   # 表格的「說明」欄要看得到   # 表格的「說明」欄要看得到
    assert set(panel.board.state()["hidden"]) == {"ofca", "report"}
    assert not hasattr(panel, "btn_focus") and not hasattr(panel, "tabs")
    for b in (panel.btn_edit, panel.btn_analyze, panel.btn_copy_param, panel.btn_save_param):
        assert b.toolTip()


def test_flow_page_placeholder(panel, sim):
    ld, res = sim
    assert "載入 log" in panel.lbl_verdict.text()
    panel.set_result(res, ld)
    s = flow_summary(res)
    assert panel.lbl_verdict.text() == s.verdict and panel.board.card("sug").lbl_headline.text() == s.heads["sug"]
    assert panel.board.card("checks").chip.text() == "▲ 2 項注意"
    assert panel.tbl.item(0, 2).foreground().color().name().lower() == theme.S_WARN.lower()     # 有改的建議值 = 注意色
    assert "信心" in panel.lbl_summary.text() and theme.S_GOOD.lower() not in panel.lbl_summary.text().lower()
    panel.set_result(dataclasses.replace(res, ok=False, message="沒有 OF 訊息"), ld)
    assert panel.lbl_verdict.text() == "▲ 無法校準：沒有 OF 訊息" and panel.board.card("sug").lbl_headline.text() == ""
    panel.set_result(None, ld, message="分析區間無效")
    assert panel.lbl_verdict.text() == "分析區間無效" and not panel.board.card("checks").chip.isVisibleTo(panel)


def test_no_green_status(panel, sim):
    ld, res = sim
    panel.set_result(res, ld)
    greens = [(t, r, c) for t in (panel.tbl, panel.tbl_chk) for r in range(t.rowCount()) for c in range(t.columnCount())
              if t.item(r, c) is not None and t.item(r, c).foreground().color().name().lower() == theme.S_GOOD.lower()]
    assert greens == []


def test_set_time_only_visible(panel, sim, monkeypatch):
    ld, res = sim
    panel.set_result(res, ld)
    calls = []
    monkeypatch.setattr(panel.p_time, "set_time", calls.append)
    panel.board.scroll.ensureWidgetVisible(panel.board.card("replay"))
    QApplication.processEvents()
    calls.clear()
    panel.set_time(3.0)
    assert calls == [3.0]
    panel.board.set_hidden("replay", True)
    QApplication.processEvents()
    calls.clear()
    panel.set_time(4.0)
    assert calls == []
    panel.board.set_hidden("replay", False)
    panel.board.scroll.ensureWidgetVisible(panel.board.card("replay"))
    for _ in range(3):
        QApplication.processEvents()
    assert calls and calls[-1] == 4.0


def test_export_png_falls_back_to_fit(panel, sim, tmp_path, monkeypatch):
    ld, res = sim
    panel.set_result(res, ld)
    got = []
    monkeypatch.setattr(panel.p_time, "save_png", lambda path, dpi=160: got.append(("time", path)))
    monkeypatch.setattr(panel.p_fit, "save_png", lambda path, dpi=160: got.append(("fit", path)))
    assert panel.export_png("a.png") and got[-1] == ("time", "a.png")
    panel.board.set_hidden("replay", True)
    assert panel.export_png("b.png") and got[-1] == ("fit", "b.png")


def test_set_time_checks_canvas_not_toolbar(panel, sim, monkeypatch):
    """只露出工具列 / 提示列、畫布在畫面外:不能 blit。"""
    from PyQt6.QtGui import QRegion
    ld, res = sim
    panel.set_result(res, ld)
    calls = []
    monkeypatch.setattr(panel.p_time, "set_time", calls.append)
    monkeypatch.setattr(panel.p_time.canvas, "visibleRegion", lambda: QRegion())
    panel.set_time(5.0)
    assert calls == []


def test_verdict_names_serious_checks_and_axis_warnings(panel, sim):
    ld, res = sim
    bad = dataclasses.replace(res, checks=res.checks + [flowcal.Check("EK3_SRCn_VELXY", "0", "三組都沒用光流", flowcal.LEVEL_BAD)])
    panel.set_result(bad, ld)
    assert panel.lbl_verdict.text().startswith("▲ 設定檢查有 1 項嚴重問題。")
    assert panel.board.card("checks").chip.text() == "✕ 3 項注意" and panel.board.card("checks").lbl_headline.text() == ""
