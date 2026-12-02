"""「資料總覽」頁的一句結論(改版計畫 6):位置來源、log 長度、解鎖飛行段。只讀 LogData 既有欄位。"""
from __future__ import annotations


def _mmss(sec: float) -> str:
    sec = max(0.0, float(sec))
    return f"{int(sec // 60):02d}:{int(sec % 60):02d}"


def overview_summary(logdata) -> str:
    if logdata is None:
        return ""
    names = sorted(k for k, s in logdata.sources.items() if s.n)
    if not names:
        return "log 裡沒有位置來源。"
    # log 長 = t_last − t_base:含事件 / 訊息,和時間軸、解鎖段的截止點一致(duration 只算位置資料)
    head = f"{len(names)} 個位置來源（{'、'.join(names)}），log 長 {_mmss(logdata.t_last - logdata.t_base)}，"
    segs = logdata.segments
    if not segs:
        return head + "log 裡沒有解鎖飛行段。"
    return head + f"解鎖飛行 {len(segs)} 段（共 {_mmss(sum(s.t1 - s.t0 for s in segs))}）。"


__all__ = ["overview_summary"]
