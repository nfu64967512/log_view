"""改版計畫 6:單卡頁 ``ui/page_board.py``(資料總覽、軌跡播放、報告、欄位瀏覽、參數、訊息)。

只有一張卡的頁面不用小工具板(編排只會把唯一的卡收掉),改成撐滿整頁的卡片外框;資料總覽另有一句結論。
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtGui import QRegion  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QTextEdit  # noqa: E402

from ui import plots, theme  # noqa: E402
from ui.page_board import framed  # noqa: E402


@pytest.fixture
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


def show(w, size=(1200, 800)):
    w.resize(*size)
    w.show()
    QApplication.processEvents()
    return w


def test_card_fills_the_page(qapp):
    """報告框 / 圖要跟著頁面長高,不能停在元件預設高度(QTextEdit 192 px、圖 500 px 左右)。"""
    txt = QTextEdit("報告")
    w = show(framed("ATE 文字報告", txt))
    assert txt.height() > 0.8 * w.height(), (txt.height(), w.height())
    plot = plots.OverviewPlot()
    p = show(framed("位置來源", plot, verdict=True), (1200, 1000))
    p.set_verdict("2 個位置來源。")
    QApplication.processEvents()
    assert plot.height() > 0.75 * p.height(), (plot.height(), p.height())


def test_verdict_and_tool_frame(qapp):
    body = QLabel("欄位")
    w = show(framed("欄位瀏覽", body))
    assert w.card.lbl_title.text() == "欄位瀏覽" and w.card.body is body
    assert not w.card.btn_hide.isVisibleTo(w) and not hasattr(w, "btn_edit")
    w.set_verdict("x")
    assert not w.lbl_verdict.isVisibleTo(w)                 # 工具型頁面沒有結論句
    v = show(framed("位置來源", QLabel("p"), verdict=True))
    assert not v.lbl_verdict.isVisibleTo(v)
    v.set_verdict("2 個位置來源。")
    assert v.lbl_verdict.text() == "2 個位置來源。" and v.lbl_verdict.isVisibleTo(v)


def test_set_time_only_on_screen(qapp, monkeypatch):
    plot = plots.OverviewPlot()
    p = show(framed("位置來源", plot))
    calls = []
    monkeypatch.setattr(plot, "set_time", calls.append)
    p.set_time(1.0)
    assert calls == [1.0]
    monkeypatch.setattr(plot.canvas, "visibleRegion", lambda: QRegion())
    p.set_time(2.0)
    assert calls == [1.0]
    m = show(framed("訊息", QLabel("m")))
    m.set_time(3.0)                                            # 沒有圖的工具頁:不出錯


def test_export_png_only_for_plots(qapp, monkeypatch):
    plot = plots.OverviewPlot()
    p = show(framed("位置來源", plot))
    got = []
    monkeypatch.setattr(plot, "save_png", lambda path, dpi=160: got.append(path))
    assert p.export_png("a.png") and got == ["a.png"]
    r = show(framed("ATE 文字報告", QTextEdit("x")))
    assert not callable(getattr(r, "export_png", None))     # 報告頁不是圖:主視窗照舊回「目前分頁不是圖表」
