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


def test_status_chips_never_use_good_green():
    chip_rules = [line for line in theme.QSS.splitlines() if "StatusChip" in line]
    assert chip_rules and not any(theme.S_GOOD.lower() in line.lower() for line in chip_rules)
