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
    warn_n: int = 0


def _leak_text(leak) -> str:
    if leak is None:
        return ""
    a = float(leak.overall)
    return f"整段 α = {a:.2f}（0 = 只跟 VIO、1 = 跟 GPS）" if math.isfinite(a) else "整段 α 不可判定（GPS 與 VIO 太接近）"


def ekf_summary(info, leak, message: str = "") -> EkfSummary | None:
    """message:沒有洩漏係數的原因(``set_leak(None, message)``);空 = 還沒算 ATE。"""
    if info is None:
        return None
    warn = [sg for sg in info.segments if ekfsrc.judge(info, sg).startswith("⚠")]
    used = sorted({sg.set_n for sg in info.segments})
    gps = [n for n in used if n in info.sets and info.sets[n].gps_axes]     # 設定層:允許用 GPS,不等於實際有融合
    parts = []
    if warn:
        parts.append(f"▲ 有 {len(warn)} 段設定是純 VIO，EKF 輸出卻明顯跟著 GPS。")
    if not used:
        parts.append("log 裡看不出使用中的來源組。")
    else:
        names = "、".join(str(n) if n in info.sets else f"{n}（設定未知）" for n in used)
        head = f"log 沒有來源組切換紀錄，假設整段用來源組 {names}，" if info.assumed else f"log 裡用了來源組 {names}，"
        parts.append(head + (f"其中 {'、'.join(map(str, gps))} 的設定允許用 GPS。" if gps else "設定都不用 GPS。"))
    lt = _leak_text(leak)
    if lt:
        parts.append(f"{lt.replace('整段 α', '整段洩漏係數 α')}。")
    else:
        parts.append(f"{message.rstrip('。')}。" if message else "還沒驗證實際融合（計算 ATE 後才有）。")
    return EkfSummary("".join(parts), {"sets": "★ = 這一軸設定用 GPS", "segs": "", "leak": lt},
                      "warn" if warn else "none", len(warn))


__all__ = ["EkfSummary", "ekf_summary"]
