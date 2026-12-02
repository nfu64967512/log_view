"""「EKF 來源」頁 ``ui/ekfsource.py`` 的小工具板(改版計畫 5 Task 3)。來源組資訊用替身,版面存在暫存 ini。"""
from __future__ import annotations

import os
import sys
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from test_ekf_model import info  # noqa: E402

from core import ekfsrc  # noqa: E402
from core.ekfsrc import Segment  # noqa: E402
from ui import ekfsource, theme  # noqa: E402
from ui.ekfsource import EkfSourcePanel  # noqa: E402

LD = SimpleNamespace(t_base=100.0)


@pytest.fixture
def panel(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    monkeypatch.setattr(ekfsrc, "inspect", lambda ld: info([Segment(100, 110, 1), Segment(110, 130, 2)]))
    monkeypatch.setattr(ekfsrc, "apply_leak", lambda inf, res: None)
    p = EkfSourcePanel(settings=QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat))
    monkeypatch.setattr(p.plot, "render_leak", lambda res, segs, ld: None)
    p.resize(1500, 1000)
    p.show()
    QApplication.processEvents()
    yield p
    p.close()


def test_default_cards(panel):
    assert panel.board.visible_keys() == ["sets", "segs", "leak"] and panel.btn_edit.toolTip()


def test_ekf_page_verdict(panel):
    assert "載入 log" in panel.lbl_verdict.text()
    panel.set_logdata(LD)
    assert panel.lbl_verdict.text().startswith("log 裡用了來源組 1、2，其中 1 的設定允許用 GPS。")
    assert panel.board.card("sets").lbl_headline.text() == "★ = 這一軸設定用 GPS"
    panel.set_leak(SimpleNamespace(overall=0.05))
    assert panel.lbl_verdict.text().endswith("整段洩漏係數 α = 0.05（0 = 只跟 VIO、1 = 跟 GPS）。")
    assert panel.board.card("leak").lbl_headline.text() == "整段 α = 0.05（0 = 只跟 VIO、1 = 跟 GPS）"
    panel.set_leak(None, "無法計算洩漏係數:x")
    assert panel.lbl_verdict.text().endswith("無法計算洩漏係數:x。") and "無法計算洩漏係數" not in panel.lbl_note.text()   # 原因只寫一次
    panel.set_logdata(None)
    assert "載入 log" in panel.lbl_verdict.text() and not panel.board.card("leak").lbl_headline.isVisibleTo(panel)


def test_pure_vio_set_not_green(panel):
    panel.set_logdata(LD)
    row = len(ekfsrc.AXES)
    assert panel.tbl_sets.item(row, 2).foreground().color().name().lower() != theme.S_GOOD.lower()


def test_set_time_only_visible(panel, monkeypatch):
    calls = []
    monkeypatch.setattr(panel.plot, "set_time", calls.append)
    panel.board.scroll.ensureWidgetVisible(panel.board.card("leak"))
    QApplication.processEvents()
    panel.set_time(5.0)
    assert calls == [5.0]
    panel.board.set_hidden("leak", True)
    QApplication.processEvents()
    calls.clear()
    panel.set_time(6.0)
    assert calls == []
    panel.board.set_hidden("leak", False)
    panel.board.scroll.ensureWidgetVisible(panel.board.card("leak"))
    for _ in range(3):
        QApplication.processEvents()
    assert calls and calls[-1] == 6.0
    assert ekfsource is not None


def test_sets_table_shows_every_row(panel):
    """來源組設定表(含最後一列「判定」)不用捲動就看得到:高度照實際列高算,不寫死每列 28 px。"""
    panel.set_logdata(LD)
    t = panel.tbl_sets
    need = t.horizontalHeader().height() + sum(t.rowHeight(i) for i in range(t.rowCount())) + 2 * t.frameWidth()
    assert t.minimumHeight() >= need, (t.minimumHeight(), need)
