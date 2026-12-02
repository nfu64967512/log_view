"""改版計畫 6:通用的看板頁 ``ui/page_board.py``(資料總覽、軌跡播放、報告)與工具型頁面的外框。"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtGui import QRegion  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QTextEdit  # noqa: E402

from ui import plots, theme  # noqa: E402
from ui.page_board import BoardPage, framed  # noqa: E402


@pytest.fixture
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


def make(tmp_path, verdict=True):
    plot = plots.OverviewPlot()
    p = BoardPage("t", [("sources", "資料來源", plot, 12, False)], verdict=verdict,
                  settings=QSettings(str(tmp_path / "p.ini"), QSettings.Format.IniFormat))
    p.resize(1200, 900)
    p.show()
    QApplication.processEvents()
    return p, plot


def test_verdict_and_edit(qapp, tmp_path):
    p, _ = make(tmp_path)
    assert p.board.visible_keys() == ["sources"] and p.btn_edit.toolTip()
    assert not p.lbl_verdict.isVisibleTo(p)
    p.set_verdict("2 個位置來源。")
    assert p.lbl_verdict.text() == "2 個位置來源。" and p.lbl_verdict.isVisibleTo(p)
    p.btn_edit.click()
    assert p.board.is_edit()
    q, _ = make(tmp_path, verdict=False)
    q.set_verdict("x")
    assert not q.lbl_verdict.isVisibleTo(q)


def test_set_time_only_on_screen(qapp, tmp_path, monkeypatch):
    p, plot = make(tmp_path)
    calls = []
    monkeypatch.setattr(plot, "set_time", calls.append)
    p.set_time(1.0)
    assert calls == [1.0]
    monkeypatch.setattr(plot.canvas, "visibleRegion", lambda: QRegion())
    p.set_time(2.0)
    assert calls == [1.0]
    monkeypatch.undo()
    monkeypatch.setattr(plot, "set_time", calls.append)
    p.board.set_hidden("sources", True)
    p.board.set_hidden("sources", False)
    for _ in range(3):
        QApplication.processEvents()
    assert calls[-1] == 2.0


def test_export_png_uses_the_plot(qapp, tmp_path, monkeypatch):
    p, plot = make(tmp_path)
    got = []
    monkeypatch.setattr(plot, "save_png", lambda path, dpi=160: got.append(path))
    assert p.export_png("a.png") and got == ["a.png"]
    t = BoardPage("r", [("report", "文字報告", QTextEdit("x"), 12, False)],
                  settings=QSettings(str(tmp_path / "r.ini"), QSettings.Format.IniFormat))
    t.resize(600, 400)
    t.show()
    QApplication.processEvents()
    out = str(tmp_path / "r.png")
    assert t.export_png(out) and os.path.getsize(out) > 0


def test_framed_tool_page(qapp):
    body = QLabel("欄位")
    w = framed("欄位瀏覽", body)
    w.show()
    QApplication.processEvents()
    assert w.card.lbl_title.text() == "欄位瀏覽" and w.card.body is body and body.isVisibleTo(w)
    assert not w.card.btn_hide.isVisibleTo(w)
