"""可調小工具板 ``ui.board.WidgetBoard`` / ``BoardCard``(改版計畫 1 Task 5)。

12 格網格、卡片可往前 / 往後移、換寬(4 / 6 / 8 / 12)、收起、從清單勾回、還原預設;版面存在 QSettings(測試用暫存 ini)。
容錯:舊版設定(有卡被移除 / 新增)、壞掉的 JSON、不合法的寬度都不當機;窄視窗(< 840 px)每張卡佔整列;全部收起時顯示提示。
"""
from __future__ import annotations

import json
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication, QLabel

import ui.board as board_mod
from ui import theme
from ui.board import BoardCard, WidgetBoard


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


def make_board(s: QSettings) -> WidgetBoard:
    b = WidgetBoard("t", settings=s)
    for key, span, hidden in (("a", 4, False), ("b", 4, False), ("c", 4, False), ("d", 8, False), ("e", 4, True)):
        b.add_card(BoardCard(key, key.upper(), QLabel(key), span=span, hidden=hidden))
    b.resize(1400, 900)
    QApplication.processEvents()
    return b


@pytest.fixture
def board(qapp, tmp_path):
    s = QSettings(str(tmp_path / "b.ini"), QSettings.Format.IniFormat)
    return make_board(s), s


def test_default_order_and_hidden(board):
    b, _ = board
    assert b.visible_keys() == ["a", "b", "c", "d"] and b.span("d") == 8


def test_move_swaps_among_visible(board):
    b, _ = board
    b.move("c", -1)
    assert b.visible_keys() == ["a", "c", "b", "d"]
    b.move("a", -1)                                     # 第一張再往前不動
    assert b.visible_keys() == ["a", "c", "b", "d"]


def test_cycle_width_wraps(board):
    b, _ = board
    for want in (6, 8, 12, 4):
        b.cycle_width("a")
        assert b.span("a") == want


def test_hide_and_tray_restore(board):
    b, _ = board
    b.set_edit(True)
    b.set_hidden("b", True)
    assert "b" not in b.visible_keys() and not b.tray_checks["b"].isChecked()
    b.tray_checks["e"].setChecked(True)
    assert b.visible_keys()[-1] == "e"


def test_state_persists_across_instances(board, qapp):
    b, s = board
    b.move("d", -3)
    b.cycle_width("a")
    b2 = make_board(s)
    b2.restore()
    assert b2.visible_keys() == ["d", "a", "b", "c"] and b2.span("a") == 6


def test_restore_tolerates_stale_and_corrupt(board, qapp):
    _, s = board
    s.setValue("board/t", json.dumps({"v": 1, "order": ["zz", "c", "a"], "span": {"a": 5}, "hidden": []}))
    b = make_board(s)
    b.restore()
    assert b.visible_keys() == ["c", "a", "b", "d"] and b.span("a") == 4     # zz 忽略、b/d 依預設插回、5 不合法
    s.setValue("board/t", "{not json")
    b3 = make_board(s)
    b3.restore()
    assert b3.visible_keys() == ["a", "b", "c", "d"]
    for bad in ({"v": 1, "order": 5}, {"v": 1, "order": [["a"]], "span": {}, "hidden": []}, {"v": 1, "order": ["a"], "hidden": [{}]},
                {"v": 1, "order": ["a", "b"], "span": {"a": 4.0, "b": True}, "hidden": []}, {"v": 1, "order": None, "span": [], "hidden": "a"}):
        s.setValue("board/t", json.dumps(bad))
        b4 = make_board(s)
        b4.restore()                                    # 型別不對也不當機,不合法的部分用預設
        assert set(b4.visible_keys()) == {"a", "b", "c", "d"} and all(type(b4.span(k)) is int for k in b4.visible_keys()), bad


def test_narrow_board_stacks_full_width(board):
    b, _ = board
    b.resize(800, 900)
    QApplication.processEvents()
    assert all(b.span(k) == 12 for k in b.visible_keys())


def test_all_hidden_shows_hint(board):
    b, _ = board
    for k in b.visible_keys():
        b.set_hidden(k, True)
    assert b.empty_hint.isVisibleTo(b) and "編排版面" in b.empty_hint.text()


def test_card_status_chip_has_glyph_and_level(qapp):
    c = BoardCard("x", "ROLL RATE PID", QLabel("body"))
    c.set_status("反應偏慢", "warn")
    assert c.chip.text() == "▲ 反應偏慢" and c.chip.property("level") == "warn"
    c.set_headline("")
    assert not c.lbl_headline.isVisibleTo(c)


def test_edit_buttons_only_in_edit_mode(board):
    b, _ = board
    assert not b.card("a").btn_hide.isVisibleTo(b.card("a"))
    b.set_edit(True)
    assert b.card("a").btn_hide.isVisibleTo(b.card("a")) and b.tray.isVisibleTo(b)
    b.card("a").btn_hide.click()
    assert "a" not in b.visible_keys()


def test_settings_name_matches_app():
    from ui import mavlog
    assert board_mod.SETTINGS == mavlog.SETTINGS


def test_hidden_card_is_never_a_top_level_window(board):
    b, _ = board
    b.set_hidden("a", True)
    b.set_hidden("a", False)
    assert not any(b.card(k).isWindow() for k in "abcde")


def test_default_settings_follow_default_format(qapp, tmp_path):
    """沒給 settings 時用 QSettings.defaultFormat():正式執行是 NativeFormat(登錄),測試設 IniFormat + setPath 才真的隔離。
    (QSettings(org, app) 這個建構子固定用 NativeFormat、不理 setDefaultFormat——test_gui 曾因此每跑一次就改寫使用者的版面。)"""
    old = QSettings.defaultFormat()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    try:
        b = WidgetBoard("iso")
        assert b._settings.format() == QSettings.Format.IniFormat and str(tmp_path).replace("\\", "/").lower() in b._settings.fileName().lower()
    finally:
        QSettings.setDefaultFormat(old)


def test_on_screen_looks_at_the_canvas(qapp):
    """matplotlib 圖要看畫布:工具列 / 提示列露出、畫布本身在畫面外時不能 blit(原生閃退)。"""
    from PyQt6.QtWidgets import QVBoxLayout, QWidget
    from ui.board import on_screen
    w = QWidget()
    v = QVBoxLayout(w)
    w.canvas = QLabel("canvas")
    v.addWidget(QLabel("toolbar"))
    v.addWidget(w.canvas)
    w.resize(300, 200)
    w.show()
    qapp.processEvents()
    assert on_screen(w)
    w.canvas.hide()
    assert w.isVisible() and not on_screen(w)
    plain = QLabel("沒有畫布的元件看自己")
    plain.show()
    qapp.processEvents()
    assert on_screen(plain)
    plain.hide()
    assert not on_screen(plain)
