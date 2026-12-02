"""改版外殼(計畫 1):石板藍配色 token、左側分組導覽 ``ui.shell.NavRail``、log 卡 ``ui.shell.LogCard``。

配色值照 ``docs/superpowers/specs/2026-12-02-app-redesign-design.md``;文字對比用 WCAG 相對亮度比(卡片底上的字 >= 4.5)。
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel

from ui import theme


def _lum(hex_color: str) -> float:
    def ch(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


# ---------------------------------------------------------------- 配色

def test_tokens_match_spec():
    assert (theme.PLANE, theme.CARD, theme.INSET, theme.NAV) == ("#0F172A", "#1B2336", "#141C2E", "#0B1120")
    assert (theme.ACCENT, theme.PRIMARY, theme.S_WARN, theme.C_EST) == ("#60A5FA", "#2563EB", "#FBBF24", "#FB923C")


def test_text_contrast_on_card_passes_aa():
    assert contrast(theme.MUTED, theme.CARD) >= 4.5 and contrast(theme.INK_2, theme.CARD) >= 4.5
    assert contrast(theme.S_WARN, "#2A220C") >= 4.5


def test_qss_has_shell_selectors():
    for sel in ("QPushButton#NavItem", "QFrame#BoardCard", "QLabel#CardHeadline", 'QLabel#StatusChip[level="warn"]', "QFrame#LogCard"):
        assert sel in theme.QSS


def test_selection_highlights_keep_text_readable():
    rules = [line for line in theme.QSS.splitlines() if "selection-background-color" in line or "::item:selected" in line]
    assert rules and not any(theme.C_REF in line for line in rules)       # 亮藍底配白字只有 2.5:1
    assert contrast("#FFFFFF", theme.PRIMARY) >= 4.5


def test_status_chips_never_use_good_green():
    chip_rules = [line for line in theme.QSS.splitlines() if "StatusChip" in line]
    assert chip_rules and not any(theme.S_GOOD.lower() in line.lower() for line in chip_rules)


# ---------------------------------------------------------------- 導覽與 log 卡

GROUPS = [("回放", [("map", "3D 地圖", "M2 4l4-1.5"), ("play", "軌跡播放", "M4 3l9 5-9 5z")]),
          ("飛控", [("pid", "PID 調參", "M2 11c2 0 2-6 4-6")])]


def test_nav_click_emits_and_checks(qapp):
    from ui.shell import NavRail
    nav = NavRail(GROUPS)
    got = []
    nav.pageRequested.connect(got.append)
    nav.button("pid").click()
    assert got == ["pid"] and nav.current() == "pid"
    assert nav.button("pid").isChecked() and not nav.button("map").isChecked()


def test_set_current_is_silent(qapp):
    from ui.shell import NavRail
    nav = NavRail(GROUPS)
    got = []
    nav.pageRequested.connect(got.append)
    nav.set_current("play")
    assert got == [] and nav.current() == "play"


def test_nav_groups_and_order(qapp):
    from ui.shell import NavRail
    nav = NavRail(GROUPS)
    assert nav.keys() == ["map", "play", "pid"]
    assert [lab.text() for lab in nav.findChildren(QLabel, "NavGroup")] == ["回放", "飛控"]


def test_nav_buttons_do_not_take_focus(qapp):
    from ui.shell import NavRail
    nav = NavRail(GROUPS)
    assert all(nav.button(k).focusPolicy() == Qt.FocusPolicy.NoFocus for k in nav.keys())


def test_svg_icon_renders(qapp):
    from ui.shell import svg_icon
    assert not svg_icon("M4 3l9 5-9 5z", "#CBD5E1").isNull()


def test_log_card_states(qapp):
    from ui.shell import LogCard
    c = LogCard()
    assert (c.lbl_name.text(), c.lbl_window.text()) == ("尚未載入", "")
    c.set_log("00000124.BIN", "Hero · QuadPlane · 飛行 03:05")
    c.set_window("12.0 – 184.5 s")
    assert c.lbl_name.text() == "00000124.BIN" and "12.0" in c.lbl_window.text()
    hits = []
    c.openRequested.connect(lambda: hits.append("o"))
    c.simRequested.connect(lambda: hits.append("s"))
    c.btn_open.click()
    c.btn_sim.click()
    assert hits == ["o", "s"]
    assert c.btn_open.focusPolicy() == Qt.FocusPolicy.NoFocus and c.btn_sim.focusPolicy() == Qt.FocusPolicy.NoFocus


def test_checked_buttons_look_pressed():
    rule = next((line for line in theme.QSS.splitlines() if line.strip().startswith("QPushButton:checked")), "")
    assert theme.ACCENT in rule and "background" in rule


def test_log_card_progress_hidden_by_default(qapp):
    from ui.shell import LogCard
    c = LogCard()
    assert not c.progress.isVisibleTo(c) and (c.progress.minimum(), c.progress.maximum()) == (0, 100)
