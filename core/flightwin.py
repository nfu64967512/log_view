"""空中判斷的**單一核心**:時間區間代數 + 「現在在不在空中」的兩種證據(起降事件、油門 + 高度)。

引擎 A(``core.tuning.flight_intervals``,多旋翼調參分頁用)與 PID 顧問(``pid_advisor.windows``,``segments`` / ``rate`` 用)判斷空中的規則只有這一份,
不再各寫各的:

* ``merge / intersect / subtract / bool_intervals / in_intervals / total``:區間代數(``Interval`` = ``(t0, t1)`` 秒)。
* ``event_airborne``:一個解鎖段內的起降事件(EV 28 NOT_LANDED → EV 17 / 18 LAND_COMPLETE)配成空中區間。
* ``throttle_airborne``:沒有起降事件時,用升力油門 + 高度判斷(陣列版,不依賴任何讀取器)。

**只用標準庫 + numpy**(分層測試 ``tests/test_pid_integration.py::test_pid_layering`` 強制),不匯入專案內的其他模組、不碰讀取 .bin 的函式庫;
所以 ``core.tuning``(取自 ``LogIndex.table``)與 ``pid_advisor``(取自 ``DataFlashLog.read``)可以各自取陣列再呼叫同一份判斷。
從 ``core/tuning.py`` 原封不動搬出來(引擎 A 的文字母帶位元不變是這一步的驗收)。
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np

__all__ = [
    "Interval", "FLIGHT_THR_FRAC", "FLIGHT_THR_MIN", "FLIGHT_ALT_MIN_M",
    "merge", "intersect", "subtract", "bool_intervals", "in_intervals", "total", "event_airborne", "throttle_airborne",
]

Interval = tuple[float, float]

FLIGHT_THR_FRAC = 0.5       # 沒有起降事件時:CTUN.ThO > 0.5 × MOT_THST_HOVER 視為在空中
FLIGHT_THR_MIN = 0.08       # …且至少 0.08
FLIGHT_ALT_MIN_M = 0.5      # …且 CTUN.Alt 比該段最低點高 0.5 m


# =====================================================================
# 時間區間工具
# =====================================================================

def merge(iv: list[Interval], gap: float = 0.0) -> list[Interval]:
    out: list[list[float]] = []
    for a, b in sorted((float(a), float(b)) for a, b in iv if b > a):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def intersect(a: list[Interval], b: list[Interval]) -> list[Interval]:
    out = []
    for x0, x1 in a:
        for y0, y1 in b:
            lo, hi = max(x0, y0), min(x1, y1)
            if hi > lo:
                out.append((lo, hi))
    return merge(out)


def subtract(a: list[Interval], b: list[Interval]) -> list[Interval]:
    out = list(a)
    for y0, y1 in b:
        nxt = []
        for x0, x1 in out:
            if y1 <= x0 or y0 >= x1:
                nxt.append((x0, x1))
                continue
            if y0 > x0:
                nxt.append((x0, y0))
            if y1 < x1:
                nxt.append((y1, x1))
        out = nxt
    return merge(out)


def bool_intervals(t: np.ndarray, m: np.ndarray, max_gap: float) -> list[Interval]:
    """布林遮罩 → 連續為真的時間區間(相鄰樣本間隔 > max_gap 也切開)。"""
    t = np.asarray(t, float)
    m = np.asarray(m, bool)
    if not t.size or not m.any():
        return []
    idx = np.flatnonzero(m)
    brk = np.flatnonzero((np.diff(idx) > 1) | (np.diff(t[idx]) > max_gap)) + 1
    return [(float(t[idx[s]]), float(t[idx[e - 1]]))
            for s, e in zip(np.r_[0, brk], np.r_[brk, idx.size]) if e - 1 >= s]


def in_intervals(t: np.ndarray, iv: list[Interval]) -> np.ndarray:
    t = np.asarray(t, float)
    m = np.zeros(t.shape, bool)
    for a, b in iv:
        m |= (t >= a) & (t <= b)
    return m


def total(iv: list[Interval]) -> float:
    return float(sum(b - a for a, b in iv))


# =====================================================================
# 空中判斷
# =====================================================================

def event_airborne(events: Iterable[tuple[float, bool]], a: float, b: float) -> list[Interval]:
    """一個解鎖段 ``[a, b]`` 內的起降事件 → 空中區間。

    ``events`` = ``[(t, is_takeoff)]``,依時間排序、且都落在 ``[a, b]`` 內:``is_takeoff`` 為真是 NOT_LANDED(EV 28),
    為假是 LAND_COMPLETE_MAYBE / LAND_COMPLETE(EV 17 / 18)。規則:

    * 起飛(已經在空中時重複的起飛事件忽略)開始一段空中,第一個落地事件結束它;
    * 第一個事件就是落地:解鎖時 log 已經在空中,從 ``a`` 到該落地事件算空中;
    * 起飛後一直沒有落地事件:到 ``b``(解鎖段結束)。
    """
    out: list[Interval] = []
    start: float | None = None
    first = True
    for t, takeoff in events:
        if takeoff:
            if start is None:
                start = t
        elif start is not None:
            out.append((start, t))
            start = None
        elif first:                    # 第一個事件就是落地:之前已在空中(log 從空中開始)
            out.append((a, t))
        first = False
    if start is not None:
        out.append((start, b))
    return out


def throttle_airborne(t: np.ndarray, tho: np.ndarray, alt: np.ndarray | None, a: float, b: float, hover: float | None) -> list[Interval]:
    """沒有起降事件時:升力油門 + 高度判斷 ``[a, b]`` 內哪些時段在空中。

    ``t / tho / alt`` 是同一張油門表(Copter 的 CTUN、QuadPlane 的 QTUN)的整欄陣列(``alt`` 沒有就給 ``None``);``hover`` 是懸停油門
    (``MOT_THST_HOVER``,不知道就給 ``None``)。油門高於 ``max(FLIGHT_THR_MIN, FLIGHT_THR_FRAC × hover)``、且(有高度時)比該段最低點高
    ``FLIGHT_ALT_MIN_M`` 才算空中;間隔 > 1 s 切開、再把間隔 <= 1 s 的合併、丟掉短於 1 s 的。範圍內少於 3 筆樣本 → ``[]``。
    """
    t = np.asarray(t, float)
    m = (t >= a) & (t <= b)
    if m.sum() < 3:
        return []
    tt = t[m]
    tho = np.asarray(tho, float)[m]
    thr = max(FLIGHT_THR_MIN, FLIGHT_THR_FRAC * hover) if hover else FLIGHT_THR_MIN
    air = tho > thr
    if alt is not None:
        al = np.asarray(alt, float)[m]
        if np.isfinite(al).any():
            air &= (al - np.nanmin(al)) > FLIGHT_ALT_MIN_M
    iv = bool_intervals(tt, air, max_gap=1.0)
    return [(x, y) for x, y in merge(iv, gap=1.0) if y - x >= 1.0]
