"""改版計畫 6:資料總覽頁的一句結論(ui/overview_model.py)。"""
from __future__ import annotations

from types import SimpleNamespace as NS

from ui.overview_model import overview_summary


def ld(sources, duration, segs):
    return NS(sources={k: NS(n=n) for k, n in sources.items()}, duration=duration,
              segments=[NS(t0=a, t1=b) for a, b in segs])


def test_overview_summary():
    s = overview_summary(ld({"VISP": 10, "GPS": 5, "POS": 0}, 125.4, [(10, 40), (50, 80.5)]))
    assert s == "2 個位置來源（GPS、VISP），log 長 02:05，解鎖飛行 2 段（共 01:00）。"


def test_overview_summary_edge_cases():
    assert overview_summary(None) == ""
    assert overview_summary(ld({}, 0.0, [])) == "log 裡沒有位置來源。"
    assert overview_summary(ld({"GPS": 3}, 61.0, [])) == "1 個位置來源（GPS），log 長 01:01，log 裡沒有解鎖飛行段。"
