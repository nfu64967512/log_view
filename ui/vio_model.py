"""「誤差分析」頁的白話結論(改版計畫 3):從 ATE 結果的既有數字組成一句結論與各卡的 headline。

只取 ``res.stats`` 的 ``3d.rmse`` / ``3d.p95`` / ``3d.max`` / ``axes[E|N|U].p95`` 與 ``res.t`` / ``res.e3``,不算任何新指標;
沒有判定門檻,所以只寫量測、不寫好壞(不出現「良好 / 正常 / 偏大」)。三軸的 P95 最大值沒有比第二大高出 10% 時,不點名「偏差最大的方向」。
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

AXIS_ZH = {"E": "東西", "N": "南北", "U": "高度"}
_AXIS_MARGIN = 1.10                 # 最大軸要比第二大高出 10% 才點名;差不多時點名只是雜訊


@dataclass(frozen=True)
class VioSummary:
    verdict: str
    headlines: dict[str, str] = field(default_factory=dict)
    worst_axis: str | None = None


def _mmss(sec: float) -> str:
    sec = max(0.0, float(sec))
    return f"{int(sec // 60):02d}:{int(sec % 60):02d}"


def vio_summary(res, t_base: float) -> VioSummary | None:
    if res is None:
        return None
    s = res.stats
    rmse, p95, mx = s["3d"]["rmse"], s["3d"]["p95"], s["3d"]["max"]
    # 比的是顯示用的 2 位小數:全是 0 或小到看不出差別時不點名(0 >= 0 × 1.1 也成立,要另外排除)
    p95s = sorted(((round(float(s["axes"][k]["p95"]), 2), k) for k in ("E", "N", "U")), reverse=True)
    worst = p95s[0][1] if p95s[0][0] > 0 and p95s[0][0] >= p95s[1][0] * _AXIS_MARGIN else None
    verdict = f"偏差 RMSE {rmse:.2f} m，95% 在 {p95:.2f} m 以內。" + (f"偏差最大的方向：{AXIS_ZH[worst]}。" if worst else "")
    e3 = np.asarray(res.e3, dtype=float)
    if np.isfinite(e3).any():
        err = f"最大 {mx:.2f} m，在 {_mmss(float(res.t[int(np.nanargmax(e3))]) - t_base)}"
    else:
        err = f"最大 {mx:.2f} m"
    axis = f"{AXIS_ZH[worst]}偏最多（95% 在 {s['axes'][worst]['p95']:.2f} m 內）" if worst else "三個方向差不多"
    heads = {"kpi": "", "err": err,                    # kpi:結論已在頁頂,卡片不重複
              "axis": axis, "dist": f"95% 在 {p95:.2f} m 以內", "top": "", "heat": "", "stats": "", "p3d": ""}
    return VioSummary(verdict, heads, worst)


__all__ = ["AXIS_ZH", "VioSummary", "vio_summary"]
