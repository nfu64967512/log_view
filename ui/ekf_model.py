"""「EKF 來源」頁的白話結論(改版計畫 5):從 ``core.ekfsrc`` 的來源組、分段與洩漏係數組出一句話與卡片 headline。

判讀照 ``ekfsrc.judge``(開頭 ⚠ = 設定純 VIO 卻跟著 GPS);不算新指標、不寫「正常 / 良好」。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from core import ekfsrc


@dataclass(frozen=True)
class EkfSummary:
    verdict: str
    heads: dict[str, str] = field(default_factory=dict)
    level: str = "none"          # warn:有一段設定純 VIO 卻跟著 GPS


def _leak_text(leak) -> str:
    if leak is None:
        return ""
    a = float(leak.overall)
    return f"整段 α = {a:.2f}（0 = 只跟 VIO、1 = 跟 GPS）" if math.isfinite(a) else "整段 α 不可判定（GPS 與 VIO 太接近）"


def ekf_summary(info, leak) -> EkfSummary | None:
    if info is None:
        return None
    warn = [sg for sg in info.segments if ekfsrc.judge(info, sg).startswith("⚠")]
    used = sorted({sg.set_n for sg in info.segments})
    gps = [n for n in used if n in info.sets and info.sets[n].gps_axes]
    parts = []
    if warn:
        parts.append(f"▲ 有 {len(warn)} 段設定是純 VIO，EKF 輸出卻明顯跟著 GPS。")
    if not used:
        parts.append("log 裡看不出使用中的來源組。")
    else:
        names = "、".join(map(str, used))
        parts.append(f"飛行中用了來源組 {names}，" + (f"其中 {'、'.join(map(str, gps))} 會用 GPS。" if gps else "都不用 GPS。"))
    lt = _leak_text(leak)
    parts.append(f"{lt.replace('整段 α', '整段洩漏係數 α')}。" if lt else "還沒驗證實際融合（計算 ATE 後才有）。")
    return EkfSummary("".join(parts), {"sets": "★ = 這一軸設定用 GPS", "segs": "", "leak": lt}, "warn" if warn else "none")


__all__ = ["EkfSummary", "ekf_summary"]
