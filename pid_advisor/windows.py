"""分析視窗的基礎(機型感知):**解鎖區間**與**空中區間**,附來源標籤與限制字句。

``segments`` 切段、``rate`` / ``balance`` / ``yaw`` 的預設視窗都建在這裡的結果上;空中判斷的規則只有 ``core.flightwin`` 那一份
(與引擎 A 的 ``flight_intervals`` 共用區間代數、起降事件配對、油門 + 高度判斷)。

機型分支(``VehicleProfile.kind``):

* **QuadPlane**(以及非多旋翼的其他機型,沿用現行路徑,Hero 黃金逐位元不變):解鎖 = ``ARM`` → ``STAT.Armed``;空中 = ``STAT.isFlying``
  (Plane 自己的 is_flying 判斷)。
* **多旋翼**(以及同一份 ArduCopter 韌體的直升機):解鎖 = ``ARM`` → ``EV 10／11``;空中 = 解鎖段內的 ``EV 28 NOT_LANDED`` →
  ``EV 17／18 LAND_COMPLETE``;該段沒有起降事件時改用 ``CTUN.ThO`` + ``Alt``(``flightwin.throttle_airborne``);兩者都沒有 → **不產生視窗**
  並寫出限制字句「沒有解鎖/起飛證據,請用 --t0/--t1 指定」(從未解鎖的地面 log 就是這樣)。EV 17／18 缺失或太晚時,以 ``CTUN`` 的油門歸零
  偵測落地尾巴,有疑慮只**警告**(限制字句 + 區段細節),不改視窗(啟發式,只在 log 124 / 121 驗證,見 ``tail_note``)。

沒有任何一個函式寫檔、連線或改輸入:只用 ``DataFlashLog`` 的唯讀 ``read`` / ``has`` / ``params``。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from core import flightwin
from core.vehicle import KIND_COPTER, KIND_HELI, VehicleProfile
from pid_advisor.dflog import DataFlashLog

__all__ = [
    "WINDOW_SRC_STAT", "WINDOW_SRC_EV", "WINDOW_SRC_THROTTLE", "WINDOW_SRC_MANUAL", "NO_EVIDENCE_SENTENCE", "LANDING_MISSING_SENTENCE",
    "TAIL_ALT_M", "TAIL_THR_ZERO", "TAIL_ZERO_MIN_S", "TAIL_WARN_S",
    "Span", "arm_family", "armed_spans", "flying_spans", "climb_rate_mps", "tail_note", "runs", "intervals_from_events",
]

#: 視窗來源標籤(``window_source`` / 區段細節的 ``source``)
WINDOW_SRC_STAT = "STAT.isFlying"
WINDOW_SRC_EV = "EV 28→17/18"
WINDOW_SRC_THROTTLE = "CTUN 油門+高度"
WINDOW_SRC_MANUAL = "手動區間(未驗證在空中)"

#: 多旋翼沒有任何空中證據時的限制字句(計畫 4.1;測試比對這串)
NO_EVIDENCE_SENTENCE = "沒有解鎖/起飛證據,請用 --t0/--t1 指定"
#: EV 17／18 缺失或太晚時的限制字句(計畫 4.1)
LANDING_MISSING_SENTENCE = "落地偵測缺失,視窗尾端可能含地面段"

#: 落地尾巴偵測(啟發式,**未驗證**,只在 log 124 兩次飛行與 log 121 量過):最後一次高度 > TAIL_ALT_M 之後,油門(CTUN.ThO)< TAIL_THR_ZERO
#: 連續 >= TAIL_ZERO_MIN_S 的起點 = 油門歸零;視窗終點比它晚超過 TAIL_WARN_S 就警告。
TAIL_ALT_M = 3.0
TAIL_THR_ZERO = 0.02
TAIL_ZERO_MIN_S = 1.0
TAIL_WARN_S = 3.0


@dataclass(frozen=True)
class Span:
    """一段時間 ``[t0, t1]``(絕對 log 秒)與它的來源:``source`` 是來源標籤、``fields`` 是用到的 message.欄位、``detail`` 會原樣進區段的細節。"""
    t0: float
    t1: float
    source: str
    fields: tuple[str, ...]
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def interval(self) -> tuple[float, float]:
        return (self.t0, self.t1)


def arm_family(prof: VehicleProfile) -> bool:
    """這份 log 的韌體是 ArduCopter 家族(多旋翼、傳統直升機)?是 → 用 Copter 的模式表與起降事件;否 → 現行(Plane)路徑。"""
    return prof.kind in (KIND_COPTER, KIND_HELI)


# ----------------------------------------------------------------------------- 小工具(segments 也用)
def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """布林陣列中連續 True 的 [i0, i1](含端點)。"""
    m = np.asarray(mask, dtype=bool)
    if not m.size:
        return []
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    starts = np.where(d == 1)[0]
    ends = np.where(d == -1)[0] - 1
    return list(zip(starts.tolist(), ends.tolist(), strict=True))


def intervals_from_events(times: np.ndarray, values: np.ndarray, t_end: float) -> list[tuple[float, float, Any]]:
    """事件序列(時間, 值)→ 每個值持續到下一個事件(最後一個到 ``t_end``)的區間。"""
    out = []
    for i in range(len(times)):
        t0 = float(times[i])
        t1 = float(times[i + 1]) if i + 1 < len(times) else t_end
        out.append((t0, t1, values[i].item() if hasattr(values[i], "item") else values[i]))
    return out


# ----------------------------------------------------------------------------- 解鎖
def _armed_from_states(times: np.ndarray, states: np.ndarray, t_start: float | None, t_end: float, source: str, fields: tuple[str, ...]) -> list[Span]:
    """解鎖狀態序列 → 解鎖區間。**第一筆是上鎖**(解鎖發生在 log 開始之前)→ 補一段 ``[log 起點, 該筆]``(E-ARM-FIRST:以前這段被漏掉)。"""
    ivs = intervals_from_events(times, states, t_end)
    out: list[Span] = []
    if ivs and int(ivs[0][2]) == 0 and t_start is not None and ivs[0][0] > t_start:
        out.append(Span(float(t_start), ivs[0][0], source, fields, {"note": "log 開始時已解鎖：第一筆事件是上鎖，起點取 log 的起點"}))
    out += [Span(t0, t1, source, fields, {}) for t0, t1, v in ivs if int(v) == 1]
    return out


def armed_spans(log: DataFlashLog, prof: VehicleProfile, span: tuple[float, float] | None = None) -> tuple[list[Span], list[str]]:
    """解鎖區間 + 限制字句。QuadPlane：``ARM`` → ``STAT.Armed``；多旋翼：``ARM`` → ``EV 10／11``。"""
    span = log.time_span() if span is None else span
    t_start = span[0] if span else None
    t_end = span[1] if span else 0.0
    if log.has("ARM", ("ArmState",)):
        d = log.read("ARM", ("ArmState",))
        return _armed_from_states(d["t"], d["ArmState"], t_start, t_end, "ARM", ("ARM.ArmState",)), []
    if arm_family(prof) and log.has("EV", ("Id",)):
        d = log.read("EV", ("Id",))
        m = (d["Id"] == 10) | (d["Id"] == 11)          # 10 ARMED、11 DISARMED
        if m.any():
            return _armed_from_states(d["t"][m], (d["Id"][m] == 10).astype(np.int8), t_start, t_end, "EV 10/11", ("EV.Id",)), []
    if not arm_family(prof) and log.has("STAT", ("Armed",)):
        d = log.read("STAT", ("Armed",))
        return [Span(float(d["t"][i0]), float(d["t"][i1]), "STAT.Armed", ("STAT.Armed",), {"source": "STAT 取樣，邊界誤差 ≤ 1 個 STAT 週期"})
                for i0, i1 in runs(d["Armed"] > 0)], []
    if arm_family(prof):
        return [], ["沒有 ARM 也沒有 EV 10／11 解鎖事件：無法切出解鎖區間(從未解鎖的地面 log 就是這樣)"]
    return [], ["沒有 ARM 也沒有 STAT.Armed：無法切出解鎖區間"]


# ----------------------------------------------------------------------------- 單位
def climb_rate_mps(log: DataFlashLog, msg: str) -> tuple[np.ndarray, np.ndarray, str | None]:
    """``msg``(``CTUN`` / ``QTUN``)的爬升率 → ``(t, CRt [m/s], 說明或 None)``。

    單位以 log 自己的 FMTU 為準（``read(physical=True)``）：4.6.1 的 ``CTUN.CRt`` 是 ``h`` 加 FMTU 乘數 0.01（原始整數是 cm/s）→ 轉成 m/s；
    ``QTUN.CRt`` 是 ``c``（讀出來已是 m/s）→ 不變；新韌體的 ``f`` 格式乘數 1 → 不變。**沒有 FMTU** 又是整數格式（舊 Copter log）→ 依 ArduCopter
    的慣例當 cm/s 轉換並附說明——把 cm/s 當 m/s 會讓 steady_hover 全部消失（log 124：6 段 → 0 段）。
    """
    d = log.read(msg, ("CRt",), physical=True)
    fi = log.info(msg).field("CRt")
    crt = d["CRt"]
    note = None
    if fi.mult is None and fi.fmt in "bBhHiI":
        crt = crt.astype(np.float64) / 100.0
        note = f"{msg}.CRt 沒有 FMTU 單位：整數格式，依 ArduCopter 慣例當 cm/s 轉成 m/s"
    return d["t"], crt, note


# ----------------------------------------------------------------------------- 空中
def _read_ev(log: DataFlashLog) -> list[tuple[float, bool]]:
    """EV 28 NOT_LANDED（起飛）與 EV 17／18 LAND_COMPLETE_MAYBE／LAND_COMPLETE（落地），依時間排序；(時間, 是起飛)。"""
    if not log.has("EV", ("Id",)):
        return []
    d = log.read("EV", ("Id",))
    ev = [(float(t), int(i) == 28) for t, i in zip(d["t"], d["Id"], strict=True) if int(i) in (28, 17, 18)]
    return sorted(ev, key=lambda e: e[0])


def tail_note(t: np.ndarray, tho: np.ndarray, alt: np.ndarray | None, s0: float, s1: float) -> dict[str, float] | None:
    """EV 判斷的空中區間 ``[s0, s1]`` 的**落地尾巴**檢查（啟發式，未驗證）。

    最後一次高度 > ``TAIL_ALT_M`` 之後，油門 < ``TAIL_THR_ZERO`` 連續 >= ``TAIL_ZERO_MIN_S`` 的起點叫「油門歸零」。區間終點比它晚超過
    ``TAIL_WARN_S`` → 回傳 ``{"throttle_zero_from_s", "ground_tail_s"}``（落地偵測缺失：FC 沒認出落地，EV 17／18 來得太晚或根本沒有）；否則 ``None``。
    沒有高度、整段都沒到過 ``TAIL_ALT_M``（室內低空飛行）→ ``None``（無法判斷，不警告）。實測：log 124 飛行 1（EV 17 與油門歸零同時）與 log 121 不觸發；
    log 124 飛行 2（1263.4 s 落地後翻覆，EV 17 在 1270.3 s）觸發。
    """
    if alt is None:
        return None
    t, tho, alt = np.asarray(t, float), np.asarray(tho, float), np.asarray(alt, float)
    m = (t >= s0) & (t <= s1)
    if m.sum() < 3:
        return None
    tt, th, al = t[m], tho[m], alt[m]
    high = np.flatnonzero(np.isfinite(al) & (al > TAIL_ALT_M))
    if not high.size:
        return None
    after = np.arange(tt.size) > high[-1]
    for a, b in flightwin.bool_intervals(tt, after & (th < TAIL_THR_ZERO), max_gap=1.0):
        if b - a >= TAIL_ZERO_MIN_S:
            tail = s1 - a
            return {"throttle_zero_from_s": round(a, 2), "ground_tail_s": round(tail, 1)} if tail > TAIL_WARN_S else None
    return None


def flying_spans(log: DataFlashLog, prof: VehicleProfile, armed: list[Span] | None = None,
                 span: tuple[float, float] | None = None) -> tuple[list[Span], list[str]]:
    """空中區間 + 限制字句（機型分支見模組說明）。``armed`` 給了就不重算（``segments`` 已經算過）。"""
    if not arm_family(prof):
        if log.has("STAT", ("isFlying",)):
            d = log.read("STAT", ("isFlying",))
            return [Span(float(d["t"][i0]), float(d["t"][i1]), WINDOW_SRC_STAT, ("STAT.isFlying",), {"source": "Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）"})
                    for i0, i1 in runs(d["isFlying"] > 0)], []
        return [], ["沒有 STAT.isFlying：離地／落地只能從高度推估，本版未做"]
    span = log.time_span() if span is None else span
    if armed is None:
        armed, _ = armed_spans(log, prof, span)
    lim: list[str] = []
    segs = [s.interval for s in armed] or ([span] if span else [])        # 沒有解鎖證據：與引擎 A 一樣以整份 log 搭配油門 / 高度判斷
    ev = _read_ev(log)
    thr = None
    if log.has("CTUN", ("ThO",)):
        thr = log.read("CTUN", ("ThO", "Alt") if log.has("CTUN", ("Alt",)) else ("ThO",))
    hover = log.params()[0].get(prof.mot + "THST_HOVER")
    out: list[Span] = []
    for a, b in segs:
        inside = [e for e in ev if a <= e[0] <= b]
        if inside:
            for x0, x1 in flightwin.event_airborne(inside, a, b):
                detail: dict[str, Any] = {"source": WINDOW_SRC_EV}
                if thr is not None:
                    tn = tail_note(thr["t"], thr["ThO"], thr.get("Alt"), x0, x1)
                    if tn is not None:
                        detail.update(tn)
                        lim.append(f"{LANDING_MISSING_SENTENCE}（{x0:.1f}–{x1:.1f} s：CTUN 油門從 {tn['throttle_zero_from_s']:.1f} s 起歸零，"
                                   f"比視窗終點早 {tn['ground_tail_s']:.1f} s；EV 17／18 缺失或太晚）")
                out.append(Span(x0, x1, WINDOW_SRC_EV, ("EV.Id",), detail))
        elif thr is not None:
            for x0, x1 in flightwin.throttle_airborne(thr["t"], thr["ThO"], thr.get("Alt"), a, b, hover):
                out.append(Span(x0, x1, WINDOW_SRC_THROTTLE, ("CTUN.ThO", "CTUN.Alt") if "Alt" in thr else ("CTUN.ThO",), {"source": WINDOW_SRC_THROTTLE}))
    if not out:
        why = "沒有 EV 28／17／18 起降事件，" + ("CTUN 油門與高度也判斷不出在空中" if thr is not None else "也沒有 CTUN 油門可判斷")
        lim.append(f"{NO_EVIDENCE_SENTENCE}（{why}）")
    return out, lim
