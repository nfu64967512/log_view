"""「誤差分析」頁 ``ui/vio_page.py``(改版計畫 3 Task 3):小工具板 + 右側可收起的 ATE 設定抽屜 + 一句白話結論。

版面存在暫存 ini(不碰使用者的登錄);內容用替身元件,真正的 plot 在 test_gui 驗。
"""
from __future__ import annotations

import json
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

from ui import theme  # noqa: E402
from ui.vio_model import VioSummary  # noqa: E402
from ui.vio_page import MSG_NO_RESULT, VioPage  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


def make(tmp_path):
    plots = {k: QLabel(k) for k in ("kpi", "top", "err", "axis", "dist", "heat", "stats", "p3d")}
    spec = [("kpi", "重點數字", plots["kpi"], 12, False), ("top", "平面軌跡", plots["top"], 6, False), ("err", "偏差隨時間", plots["err"], 6, False),
            ("axis", "哪個方向偏最多", plots["axis"], 4, False), ("dist", "偏差分佈", plots["dist"], 4, False),
            ("heat", "哪裡偏差大", plots["heat"], 4, False), ("stats", "統計表", plots["stats"], 6, True), ("p3d", "3D 軌跡", plots["p3d"], 6, True)]
    p = VioPage(spec, QLabel("drawer"), settings=QSettings(str(tmp_path / "v.ini"), QSettings.Format.IniFormat))
    p.resize(1500, 1000)
    p.show()
    QApplication.processEvents()
    return p


def test_vio_page_cards_and_defaults(qapp, tmp_path):
    p = make(tmp_path)
    assert p.board.visible_keys() == ["kpi", "top", "err", "axis", "dist", "heat"] and p.drawer.isVisibleTo(p)
    p.btn_settings.click()
    assert not p.drawer.isVisibleTo(p)
    p.show_settings(True)
    assert p.drawer.isVisibleTo(p) and p.btn_settings.isChecked()


def test_vio_page_placeholder(qapp, tmp_path):
    p = make(tmp_path)
    assert p.lbl_verdict.text() == MSG_NO_RESULT
    p.set_summary(VioSummary("平均偏差 0.42 m。", {"kpi": "平均偏差 0.42 m。", "err": "最大 1.31 m，在 01:58"}, "U"))
    assert p.lbl_verdict.text() == "平均偏差 0.42 m。" and p.board.card("err").lbl_headline.text() == "最大 1.31 m，在 01:58"
    p.set_summary(None)
    assert p.lbl_verdict.text() == MSG_NO_RESULT and not p.board.card("err").lbl_headline.isVisibleTo(p)


def test_vio_page_forwards_time_to_visible_cards(qapp, tmp_path):
    got = []

    class Spy(QLabel):
        def set_time(self, t):
            got.append((self.text(), t))

    spec = [("a", "A", Spy("a"), 6, False), ("b", "B", Spy("b"), 6, True)]
    p = VioPage(spec, QLabel("d"), settings=QSettings(str(tmp_path / "w.ini"), QSettings.Format.IniFormat))
    p.resize(1400, 900)
    p.show()
    QApplication.processEvents()
    p.set_time(5.0)
    assert got == [("a", 5.0)]


def test_vio_page_restores_layout(qapp, tmp_path):
    s = QSettings(str(tmp_path / "r.ini"), QSettings.Format.IniFormat)
    s.setValue("board/vio", json.dumps({"v": 1, "order": ["err", "kpi"], "span": {}, "hidden": []}))
    p = VioPage([("kpi", "K", QLabel("k"), 12, False), ("err", "E", QLabel("e"), 6, False)], QLabel("d"), settings=s)
    assert p.board.visible_keys() == ["err", "kpi"]


def test_vio_page_edit_toggle_and_export(qapp, tmp_path):
    p = make(tmp_path)
    p.btn_edit.click()
    assert p.board.is_edit()
    assert p.export_png(str(tmp_path / "v.png")) and (tmp_path / "v.png").stat().st_size > 1000


def test_vio_page_skips_cards_scrolled_out_of_view(qapp, tmp_path):
    """播放頭只轉給畫面上看得到的卡:捲到可視範圍外的圖(例:預設排在最下面的 3D 軌跡)被 blit 會讓 Qt 原生崩潰(PlotWidget.set_time 的契約是只對可見的圖呼叫)。"""
    got = []

    class Spy(QLabel):
        def set_time(self, t):
            got.append(self.text())

    spec = []
    for k in ("a", "b", "c"):
        s = Spy(k)
        s.setMinimumHeight(700)
        spec.append((k, k.upper(), s, 12, False))
    p = VioPage(spec, QLabel("d"), settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    p.resize(1400, 900)
    p.show()
    QApplication.processEvents()
    p.set_time(1.0)
    assert got and "c" not in got


def test_vio_page_catches_up_after_scroll_and_reopen(qapp, tmp_path):
    """I2:捲出畫面時略過的卡,捲回來或重新打開後要補上目前的播放頭(暫停時各圖不能停在不同時刻)。"""
    got = {}

    class Spy(QLabel):
        def set_time(self, t):
            got[self.text()] = t

    spec = []
    for k in ("a", "b", "c"):
        s = Spy(k)
        s.setMinimumHeight(700)
        spec.append((k, k.upper(), s, 12, False))
    p = VioPage(spec, QLabel("d"), settings=QSettings(str(tmp_path / "c.ini"), QSettings.Format.IniFormat))
    p.resize(1400, 900)
    p.show()
    QApplication.processEvents()
    p.set_time(1.0)
    bar = p.board.scroll.verticalScrollBar()
    bar.setValue(bar.maximum())
    QApplication.processEvents()
    p.set_time(2.0)
    bar.setValue(0)
    QApplication.processEvents()
    QApplication.processEvents()
    assert got["a"] == 2.0
    p.board.set_hidden("a", True)
    p.set_time(3.0)
    p.board.set_hidden("a", False)
    QApplication.processEvents()
    QApplication.processEvents()
    assert got["a"] == 3.0


def test_drawer_width_fits_panel_and_keeps_two_columns(qapp, tmp_path):
    """I3:抽屜寬度依面板內容(約 348 px + 捲軸),不寫死 400;app 預設寬 1560 時看板仍是兩欄(不掉進 < 900 px 的窄版)。"""
    from PyQt6.QtWidgets import QScrollArea, QWidget
    inner = QWidget()
    inner.setMinimumWidth(348)
    sc = QScrollArea()
    sc.setWidget(inner)
    sc.setWidgetResizable(True)
    p = VioPage([("top", "T", QLabel("t"), 6, False), ("err", "E", QLabel("e"), 6, False)], sc,
                settings=QSettings(str(tmp_path / "d.ini"), QSettings.Format.IniFormat))
    p.resize(1316, 900)                                   # 1560 − 導覽欄 240 − 邊距
    p.show()
    QApplication.processEvents()
    assert 348 <= p.drawer.width() <= 380 and p.board.span("top") == 6
