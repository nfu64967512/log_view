"""參數值的 float32 語意與精確格式化（從 vtol-hil-studio 的 ``vtol_hil/params/values.py`` 複製的最小子集）。

MAVLink 的 ``param_value`` 是 float32，比較一律在 float32 的格上做；``fmt_param`` 回傳**能精確讀回同一個 float32** 的最短十進位字串
（禁止 ``%.6f``：``4e-07`` 會變 ``0``）。原始實作 port 自 aeroplan ``mission/param_backup.py``。
"""

from __future__ import annotations

import math
import struct

_INT_EXACT_LIMIT = 1 << 24  # float32 能精確表示每個整數的上限


def as_f32(v: float) -> float:
    """把值壓成 float32 實際能表示的那個 double。超出範圍飽和成 ±inf。"""
    d = float(v)
    try:
        return struct.unpack("<f", struct.pack("<f", d))[0]
    except OverflowError:
        return math.inf if d > 0 else -math.inf


def fmt_param(v: float) -> str:
    """能**精確讀回同一個 float32** 的最短十進位字串。"""
    f = as_f32(v)
    if not math.isfinite(f):
        raise ValueError(f"參數值不是有限數：{v!r}")
    if f == int(f) and abs(f) < _INT_EXACT_LIMIT:
        return str(int(f))
    for precision in range(1, 10):
        s = f"{f:.{precision}g}"
        if as_f32(float(s)) == f:
            return s
    return repr(f)  # float32 九位有效數字必然足夠，理論上到不了
