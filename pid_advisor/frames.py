"""馬達幾何的分群與不平衡量(``balance`` 用):``core.vehicle.FRAMES`` 的每顆馬達 → 依**力臂符號**分群,再把各馬達的平均輸出算成前後 / 左右 / 旋向差。

純函式,只吃數字(馬達編號 → 平均 PWM µs),不讀 log、不碰 ``DataFlashLog``:``balance`` 從 log 取馬達輸出,這裡只負責『哪幾顆算前、哪幾顆算右、哪幾顆 CCW』。

為什麼用力臂符號而不是『|角度| < 90』(舊的 Quad X 寫死版本):

* 前後力臂 = ``cos(角度)``、左右力臂 = ``sin(角度)``(角度從機頭順時針,前 0°、右 +90°)。前 = 前後力臂 > 0,後 = < 0,右 = 左右力臂 > 0,左 = < 0。
* **力臂為 0 的馬達不進該組**:hexa X 的 M1(+90°)與 M2(−90°)在機身正側面,對俯仰沒有力臂,所以 ``前 − 後`` 只用 M3、M5(前)與 M4、M6(後);
  quad + 的 M1 / M2 在正側面、M3 / M4 在正前後,同理。這件事在輸出裡載明(``geometry.groups.no_pitch_arm`` / ``no_roll_arm``),不默默略過。
* 旋向組(CCW / CW)不看力臂:六顆馬達全進。
* Quad X 的分群與舊的『|角度| < 90、角度 > 0』逐顆相同(測試固定),數值路徑逐位元不變(Hero 黃金)。

只有 ``FRAMES`` 裡**已查證**的框架(quad / hexa 的 + 與 X)有幾何;其他框架(Octa / Deca / Y6 / Tri / H / V / BF / DJI / CW-X、傾轉、尾座)不聲稱——呼叫端拿到 ``None``,
要寫『幾何未查證』並只給逐顆輸出(``imbalance = None``)。幾何的來源與資料驗證(``corr(RATE.xOut, 以幾何加權的 RCOU 差動)``:log 124 飛行 1 的 pitch +0.885、roll −0.909、
yaw +0.993;Hero quad X:+0.919、−0.74、+0.996)見 ``core.vehicle``。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from core.vehicle import FRAMES, FrameGeom

__all__ = ["QUAD_X", "QUAD_X_SOURCE", "MOTOR_FUNCTION_SOURCE", "IMBALANCE_NOTE", "IMBALANCE_KEYS", "MotorGroups", "groups_of", "geometry_source",
           "geometry_block", "describe_groups", "imbalance"]

#: Quad X 的馬達:編號 → (從機頭順時針的角度 deg, 旋向 'CCW'／'CW')。874611a AP_MotorsMatrix.cpp:592-602(陣列順序＝馬達編號);與 ``FRAMES[(1, 1)]`` 是同一份資料
QUAD_X: dict[int, tuple[float, str]] = FRAMES[(1, 1)].as_dict()
QUAD_X_SOURCE = "874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:592-602"
MOTOR_FUNCTION_SOURCE = "874611a libraries/SRV_Channel/SRV_Channel.h:82-129（33–40＝Motor1–8、82–85＝Motor9–12）"
IMBALANCE_NOTE = "正值＝前（右、CCW 組）的輸出較高。馬達輸出較高的一側不一定是「較重的一側」：效率較低的馬達／槳也要更高的輸出才出同樣的推力。"
#: ``imbalance`` 回傳的數值鍵(順序固定;JSON 輸出的鍵序)
IMBALANCE_KEYS = ("front_minus_rear", "right_minus_left", "ccw_minus_cw", "mean_all", "spread_max_minus_min")


@dataclass(frozen=True)
class MotorGroups:
    """一個框架的馬達分群(每組是升序的馬達編號)。``no_pitch_arm`` / ``no_roll_arm`` 是力臂為 0 的馬達(不進 front / rear、right / left)。"""
    all: tuple[int, ...]
    front: tuple[int, ...]
    rear: tuple[int, ...]
    right: tuple[int, ...]
    left: tuple[int, ...]
    ccw: tuple[int, ...]
    cw: tuple[int, ...]
    no_pitch_arm: tuple[int, ...]
    no_roll_arm: tuple[int, ...]

    def as_dict(self) -> dict[str, list[int]]:
        return {k: list(getattr(self, k)) for k in ("front", "rear", "right", "left", "ccw", "cw", "no_pitch_arm", "no_roll_arm")}


def groups_of(geom: FrameGeom) -> MotorGroups:
    """框架幾何 → 依力臂符號分群(力臂 0 的馬達不進該組)。"""
    ms = sorted(geom.motors, key=lambda m: m.number)

    def pick(pred) -> tuple[int, ...]:
        return tuple(m.number for m in ms if pred(m))

    return MotorGroups(
        all=pick(lambda m: True),
        front=pick(lambda m: m.front_arm > 0), rear=pick(lambda m: m.front_arm < 0),
        right=pick(lambda m: m.right_arm > 0), left=pick(lambda m: m.right_arm < 0),
        ccw=pick(lambda m: m.direction == "CCW"), cw=pick(lambda m: m.direction == "CW"),
        no_pitch_arm=pick(lambda m: m.front_arm == 0), no_roll_arm=pick(lambda m: m.right_arm == 0),
    )


def geometry_source(geom: FrameGeom | None) -> str | None:
    """幾何來源字串。Quad X 沿用舊的字串(Hero 黃金逐位元不變);其他已查證框架用 ``FrameGeom.source``;沒有幾何 → None。"""
    if geom is None:
        return None
    return QUAD_X_SOURCE if (geom.frame_class, geom.frame_type) == (1, 1) else geom.source


def geometry_block(geom: FrameGeom | None, reason: str = "") -> dict[str, Any]:
    """輸出 JSON 的 ``geometry`` 區塊(Quad X 的 QuadPlane 輸出沒有它:Hero 黃金不變)。已查證 → 每顆馬達的角度 / 旋向 / 力臂與分群;未查證 → ``verified: False`` 與原因。"""
    if geom is None:
        return {"verified": False, "reason": reason or "這個框架的馬達幾何未查證（FRAMES 只有 quad / hexa 的 + 與 X）：只給逐顆輸出，不算前後左右與旋向差異"}
    g = groups_of(geom)
    return {
        "verified": True, "name": geom.name, "frame_class": geom.frame_class, "frame_type": geom.frame_type, "source": geometry_source(geom),
        "motors": {str(m.number): {"angle_deg": m.angle_deg, "direction": m.direction, "front_arm": round(m.front_arm, 6), "right_arm": round(m.right_arm, 6)}
                   for m in sorted(geom.motors, key=lambda x: x.number)},
        "groups": g.as_dict(),
    }


def describe_groups(g: MotorGroups) -> str:
    """分群的一行文字(Markdown 報告用)。"""
    def ms(xs: tuple[int, ...]) -> str:
        return "、".join(f"M{m}" for m in xs) if xs else "（無）"

    s = (f"前 {ms(g.front)}｜後 {ms(g.rear)}｜右 {ms(g.right)}｜左 {ms(g.left)}｜CCW {ms(g.ccw)}｜CW {ms(g.cw)}")
    extra = []
    if g.no_pitch_arm:
        extra.append(f"{ms(g.no_pitch_arm)} 在機身正側面，沒有俯仰力臂，不進「前−後」")
    if g.no_roll_arm:
        extra.append(f"{ms(g.no_roll_arm)} 在機身正前／後，沒有橫滾力臂，不進「右−左」")
    return s + ("；" + "；".join(extra) if extra else "")


def imbalance(means: Mapping[int, float], groups: MotorGroups) -> dict[str, Any]:
    """各馬達平均輸出(µs)→ 不平衡量。數值路徑與舊的 Quad X 寫死版本逐位元相同:每組取 ``float(np.mean([...]))``(升序編號),差 = 兩組平均相減。
    某一組是空的(例如框架沒有『後』)→ 該差為 None。``means`` 必須含 ``groups.all`` 的每一顆。"""
    def avg(ms: tuple[int, ...]) -> float | None:
        return float(np.mean([means[m] for m in ms])) if ms else None

    def diff(a: tuple[int, ...], b: tuple[int, ...]) -> float | None:
        x, y = avg(a), avg(b)
        return None if x is None or y is None else x - y

    vals = [means[m] for m in groups.all]
    return {
        "front_minus_rear": diff(groups.front, groups.rear),
        "right_minus_left": diff(groups.right, groups.left),
        "ccw_minus_cw": diff(groups.ccw, groups.cw),
        "mean_all": avg(groups.all),
        "spread_max_minus_min": max(vals) - min(vals),
        "note": IMBALANCE_NOTE,
    }
