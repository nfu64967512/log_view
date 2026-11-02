"""「事件」頁:一張甘特圖看整份 log 發生了什麼(解鎖 / 空中 / 模式 / 懸停 / 各軸操作 / 異常)。

車道(上到下;沒有內容的車道整條不畫):解鎖(取自 ``LogData.segments``，即 ``core.timeline.arm_segments``，已處理第一筆就是上鎖的 log)、空中、
模式(顏色 = ``theme.mode_color``，**名稱取自這份 log 機型 profile 的模式表**——Copter 的 0/2/5 是 STABILIZE/ALT_HOLD/LOITER，絕不套 Plane 的表)、
懸停(steady_hover)、Roll / Pitch / Yaw 操作(顏色 = 期望角速度峰值)、異常(輸出受限、電壓下陷、EKF 檢驗比、震動 clip，以及僅 QuadPlane 的 VTOL↔FW 切換)。

**誠實的外觀**:異常類區塊只有『全程在空中』才畫實心(地面怠速時 PID 的 LIMIT 旗標本來就會亮)；其餘(地面、部分在空中、沒有空中判斷證據)畫成淡色斜線，圖上方有圖例，
不會一條 49 分鐘的地面怠速琥珀色大塊壓過真正在空中的那一小段。空中車道的尾端若落在『落地偵測缺失』(油門已歸零卻仍算在空中，例:log 124 飛行 2 的 6 s 地面翻覆)，
那一段畫成琥珀色斜線短柱並進圖例；分頁標籤的狀態符號:有限制 / 沒有飛行 → ▲，否則是中性的『已分析』(不寫『正常』)。

互動(橫軸資料座標就是**絕對 log 秒**，刻度文字才減 ``t_base``):單擊 → ``seekRequested(絕對秒)``；雙擊一個區塊 → ``windowRequested(t0, t1)``(分析區間，絕對秒)；
滑鼠停在區塊上顯示名稱與時間；播放游標與分析區間用 ``PlotWidget.update_cursor`` 的 blit 疊在快取底圖上(播放時不必整張重畫)。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, to_rgb, to_rgba
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter, Locator
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor, QCursor
from PyQt6.QtWidgets import QToolTip, QVBoxLayout, QWidget

from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_WARN
from core.vehicle import VehicleProfile

from ... import theme
from ...plots import CMAP_ERR, PlotWidget, _set_vline, _style_axes
from ..session import CoreStage, PidSession
from ..style import STATUS_DONE, gui_text

# ---------------------------------------------------------------- 資料模型(純資料;不含 Qt 物件)

#: (車道 id, 顯示名稱) 由上到下
LANES = (("armed", "解鎖"), ("flying", "空中"), ("mode", "模式"), ("hover", "懸停"),
         ("op_roll", "Roll 操作"), ("op_pitch", "Pitch 操作"), ("op_yaw", "Yaw 操作"),
         ("limit", "輸出受限"), ("vsag", "電壓下陷"), ("ekf", "EKF 檢驗比"), ("clip", "震動 clip"), ("vtol_fw", "VTOL↔FW"))
LANE_NAME = dict(LANES)
#: segments 產物的 kind → 車道(armed 不在這裡:解鎖車道取自 LogData.segments;qtun_trn_change 的數值意義依韌體而定，不畫)
KIND_LANE = {"flying": "flying", "mode": "mode", "steady_hover": "hover", "maneuver_roll": "op_roll", "maneuver_pitch": "op_pitch",
             "maneuver_yaw": "op_yaw", "pid_limit": "limit", "voltage_sag": "vsag", "ekf_test_ratio_high": "ekf",
             "vibe_clip_increase": "clip", "mode_vtol_fw_switch": "vtol_fw"}
#: 沒有寬度的事件(只有時刻)：畫成短豎線，不是區塊
POINT_LANES = frozenset({"clip", "vtol_fw"})
OP_LANES = ("op_roll", "op_pitch", "op_yaw")
ANOMALY_LANES = frozenset({"limit", "vsag", "ekf", "clip"})
LANE_COLOR = {"armed": "#5d7592", "flying": "#86b6ef", "hover": "#b5d6a7", "limit": theme.S_WARN, "vsag": theme.S_SERIOUS,
              "ekf": theme.S_CRIT, "clip": theme.C_ERR, "vtol_fw": theme.C_ERR2}
BAR_H = 0.62
WINDOW_FULL_FRAC = 0.995      # 分析區間涵蓋橫軸這麼多以上 = 整份 log:不畫區間標示
MIN_BLOCK_FRAC = 0.0016     # 區塊最小視覺寬度(佔橫軸全長的比例)
TAIL_LABEL = "落地偵測缺失"
HOLLOW_FILL_ALPHA, HOLLOW_EDGE_MIX = 0.04, 0.42      # 淡色斜線區塊:底色極淡，斜線與外框是原色混入底色的不透明色(matplotlib 的斜線顏色不吃 alpha)


@dataclass(frozen=True)
class Block:
    """甘特圖的一個區塊(絕對 log 秒)。``value``:操作車道的期望角速度峰值(°/s)；點事件 ``t0 == t1``。"""
    lane: str
    t0: float
    t1: float
    label: str = ""
    value: float | None = None
    detail: str = ""
    hollow: bool = False          # 異常類區塊不是『全程在空中』(地面怠速時 PID 的 LIMIT 旗標本來就會亮;部分在空中;或根本沒有空中判斷證據):畫成淡色斜線，不當成飛行中的問題
    tail: bool = False            # 空中車道尾端的『落地偵測缺失』短柱(油門歸零時刻 → 空中區間終點;取自切段產物 flying 區間的 detail):畫在空中區塊上，不是一個可以雙擊成分析區間的區塊


@dataclass(frozen=True)
class EventsModel:
    blocks: tuple[Block, ...]
    limitations: tuple[str, ...] = ()
    des_threshold_dps: float = 15.0          # 切段的操作門檻(SegmentConfig.maneuver_des_dps)，當操作色階的下限

    def lanes(self) -> list[str]:
        """有內容的車道(依 ``LANES`` 的順序)。"""
        have = {b.lane for b in self.blocks}
        return [lid for lid, _ in LANES if lid in have]

    def has_flight(self) -> bool:
        return any(b.lane in ("armed", "flying") for b in self.blocks)


def events_model(seg: dict, arm, profile: VehicleProfile) -> EventsModel:
    """``segments`` 產物(dict) + ARM 飛行段(絕對秒) + 機型 profile → 甘特圖區塊。模式名稱查 profile 的表。"""
    blocks: list[Block] = [Block("armed", float(s.t0), float(s.t1), s.label, detail="開頭就已解鎖(推定)" if getattr(s, "open_start", False) else "") for s in arm]
    for s in seg.get("segments", []):
        lane = KIND_LANE.get(s["kind"])
        if lane is None:
            continue
        d = s.get("detail", {})
        t0, t1 = float(s["start_s"]), float(s["end_s"])
        label, value, extra = "", None, ""
        if s["kind"] == "mode":
            label = profile.mode_name(int(d["num"])) if "num" in d else str(d.get("name", ""))
        elif lane in OP_LANES:
            value = float(d["peak_des_dps"]) if d.get("peak_des_dps") is not None else None
            extra = f"期望角速度峰值 {value:.0f} °/s" if value is not None else ""
        elif s["kind"] == "pid_limit":
            extra = f"{d.get('message', '')} LIMIT"
        elif s["kind"] == "voltage_sag":
            extra = f"下陷 {d.get('max_sag_v', 0):.1f} V(最低 {d.get('min_v', 0):.1f} V)"
        elif s["kind"] == "ekf_test_ratio_high":
            extra = f"檢驗比最高 {d.get('max_ratio', 0):.2f}"
        elif s["kind"] == "vibe_clip_increase":
            extra = f"IMU {d.get('imu', 0)} clip 累計 {d.get('clip_total', 0)}"
        elif s["kind"] == "mode_vtol_fw_switch":
            extra = f"{d.get('from', '')} → {d.get('to', '')}"
        hollow = False
        if lane in ANOMALY_LANES and d.get("in_flight"):
            extra += f"(空中:{d['in_flight']})"
            hollow = d["in_flight"] != "是"           # 只有全程在空中才實心；否 / 部分 / 未知(沒有空中判斷證據)都空心(tooltip 寫明)
        blocks.append(Block(lane, t0, t1, label, value, extra, hollow))
        if s["kind"] == "flying" and "ground_tail_s" in d and "throttle_zero_from_s" in d and float(d["throttle_zero_from_s"]) < t1:
            blocks.append(Block("flying", float(d["throttle_zero_from_s"]), t1, TAIL_LABEL, None, f"油門歸零後仍算在空中 {float(d['ground_tail_s']):.0f} s(落地偵測缺失):這一段可能是地面", tail=True))
    cfg = seg.get("config") or {}
    return EventsModel(tuple(blocks), tuple(seg.get("limitations", [])), float(cfg.get("maneuver_des_dps", 15.0)))


# ---------------------------------------------------------------- 橫軸:相對 t_base 的 m:ss 刻度，資料座標是絕對秒

class _RelClockLocator(Locator):
    """刻度落在『相對 t_base 的整數步長』(1 s … 1 h)，位置是絕對秒:標籤才會是漂亮的 m:ss。"""
    STEPS = (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600)

    def __init__(self, t_base: float, target: int = 8) -> None:
        self.t_base = float(t_base)
        self.target = target

    def __call__(self):
        lo, hi = self.axis.get_view_interval()
        return self.tick_values(lo, hi)

    def tick_values(self, vmin, vmax):
        span = max(float(vmax) - float(vmin), 1e-9)
        step = next((s for s in self.STEPS if span / s <= self.target), self.STEPS[-1])
        k0 = math.ceil((vmin - self.t_base) / step)
        k1 = math.floor((vmax - self.t_base) / step)
        return np.array([self.t_base + k * step for k in range(k0, k1 + 1)], dtype=float)


def _dim(color: str, mix: float = HOLLOW_EDGE_MIX) -> tuple[float, float, float]:
    """``color`` 以 ``mix`` 的比例混進圖面底色(不透明):斜線 / 外框用它，才不會比實心區塊還搶眼。"""
    c, b = to_rgb(color), to_rgb(theme.SURFACE)
    return tuple(b[i] + (c[i] - b[i]) * mix for i in range(3))


def _text_color(bg: str) -> str:
    return "#0d0d0d" if QColor(bg).lightness() > 140 else theme.INK


# ---------------------------------------------------------------- 甘特圖

class SegmentsGantt(PlotWidget):
    """事件甘特圖(``PlotWidget``：延後繪製、blit 游標、存圖都沿用)。資料座標 = 絕對 log 秒。"""

    seekRequested = pyqtSignal(float)            # 單擊 → 播放頭(絕對秒)
    windowRequested = pyqtSignal(float, float)   # 雙擊一個區塊 → 分析區間(絕對秒)

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=True)
        self._blocks: list[Block] = []
        self._lane_row: dict[str, int] = {}
        self._ax = None
        self._cur = None
        self._win = None
        self._xr = (0.0, 1.0)
        self._win_rng: tuple[float, float] | None = None
        self._session: PidSession | None = None
        self.legend_labels: list[str] = []         # 圖例目前的文字(測試用)
        self._press = None
        self._skip_release = False
        self._hover: Block | None = None
        self.canvas.mpl_connect("button_press_event", self._on_press)
        self.canvas.mpl_connect("button_release_event", self._on_release)
        self.canvas.mpl_connect("motion_notify_event", self._on_motion)
        self.canvas.mpl_connect("figure_leave_event", lambda _e: self._set_hover(None))

    # ---------- 繪製 ----------
    def _clear(self):
        super()._clear()
        self._blocks, self._lane_row = [], {}
        self._ax = self._cur = self._win = None
        self._hover = None
        self.legend_labels = []
        self._session = None                  # 帶著整份 LogIndex:換 log / 回到佔位時一定要放掉(draw_result 會重新設)

    def show_events(self, model: EventsModel, session: PidSession) -> None:
        self.render(model, session)

    def draw_result(self, model: EventsModel, session: PidSession) -> None:
        self._session = session
        lanes = model.lanes()
        if not lanes:
            self.show_placeholder("這份 log 沒有可畫的事件")
            return
        self.t_base = float(session.t_base)
        lo, hi = float(session.t_base), float(session.t_last)
        if not hi > lo:
            hi = lo + 1.0
        self._xr = (lo, hi)
        self._lane_row = {lid: i for i, lid in enumerate(lanes)}
        self._blocks = list(model.blocks)
        ax = self._ax = self.fig.add_subplot(111)
        ax.set_facecolor(theme.SURFACE)
        _style_axes(ax)
        ax.grid(False, axis="y")
        n = len(lanes)
        ax.set_ylim(n - 0.5, -0.5)
        ax.set_yticks(range(n))
        ax.set_yticklabels([LANE_NAME[lid] for lid in lanes], color=theme.INK_2, fontsize=9)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(lo, hi)
        ax.xaxis.set_major_locator(_RelClockLocator(session.t_base))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _p=None: session.clock(x, 0)))
        hollow = any(b.hollow for b in model.blocks)
        tails = any(b.tail for b in model.blocks)
        ax.set_xlabel("時間(m:ss，相對 log 起點)", color=theme.MUTED, fontsize=8.5)
        peaks = [b.value for b in model.blocks if b.lane in OP_LANES and b.value is not None]
        norm = Normalize(vmin=model.des_threshold_dps, vmax=max(max(peaks, default=0.0), model.des_threshold_dps + 1.0))
        min_w = (hi - lo) * MIN_BLOCK_FRAC          # 太短的區塊至少畫出這麼寬(約 2 像素)，不然整條車道看起來是空的;命中測試仍用真實的起訖
        labelled: list[tuple[Block, float, str]] = []      # 區塊內的文字等版面定案(知道每秒幾像素)再決定要不要畫
        for lid in lanes:
            y = self._lane_row[lid]
            bl = [b for b in model.blocks if b.lane == lid]
            if lid in POINT_LANES:
                ax.vlines([b.t0 for b in bl], y - BAR_H / 2, y + BAR_H / 2, colors=LANE_COLOR[lid], lw=1.8, zorder=3)
                continue
            spans = lambda items: [(b.t0, max(b.t1 - b.t0, min_w)) for b in items]  # noqa: E731
            yb = (y - BAR_H / 2, BAR_H)
            if lid == "mode":
                for b in bl:
                    col = theme.mode_color(b.label)
                    ax.broken_barh(spans([b]), yb, facecolors=col, edgecolors=theme.SURFACE, linewidth=0.8, zorder=2)
                    labelled.append((b, y, _text_color(col)))
            elif lid in OP_LANES:
                for b in bl:
                    ax.broken_barh(spans([b]), yb, facecolors=[CMAP_ERR(norm(b.value if b.value is not None else norm.vmin))], zorder=2)
            else:
                col = LANE_COLOR[lid]
                solid = [b for b in bl if not b.hollow and not b.tail]
                if solid:
                    ax.broken_barh(spans(solid), yb, facecolors=col, edgecolors=theme.SURFACE, linewidth=0.8, zorder=2)
                hol = [b for b in bl if b.hollow]
                if hol:                          # 地面 / 部分在空中 / 沒有空中證據的異常:極淡底色 + 半透明斜線(不壓過真正在空中的部分)
                    ax.broken_barh(spans(hol), yb, facecolors=to_rgba(col, HOLLOW_FILL_ALPHA), edgecolors=[_dim(col)], linewidth=0.6, hatch="////", zorder=2)
                tl = [b for b in bl if b.tail]
                if tl:                           # 落地偵測缺失:空中區塊尾端的琥珀色斜線短柱
                    ax.broken_barh(spans(tl), yb, facecolors=to_rgba(theme.S_WARN, 0.30), edgecolors=theme.S_WARN, linewidth=0.0, hatch="////", zorder=3)
                if lid == "armed":
                    labelled += [(b, y, _text_color(col)) for b in bl]
        handles = []
        if hollow:
            handles += [Patch(facecolor=theme.INK_2, edgecolor="none", label="實心 = 全程在空中"),
                        Patch(facecolor=to_rgba(theme.INK_2, HOLLOW_FILL_ALPHA), edgecolor=_dim(theme.INK_2, 0.8), hatch="////", linewidth=0.6, label="斜線 = 地面或部分在空中")]
        if tails:
            handles.append(Patch(facecolor=to_rgba(theme.S_WARN, 0.30), edgecolor=theme.S_WARN, hatch="////", linewidth=0.0, label=f"▲ {TAIL_LABEL}(油門歸零後仍算空中)"))
        self.legend_labels = [h.get_label() for h in handles]
        if handles:
            ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.012), ncols=len(handles), fontsize=8, frameon=False, handlelength=1.6, columnspacing=1.4,
                      borderaxespad=0.0, labelcolor=theme.INK_2)
        if not model.has_flight():
            ax.text(1.0, 1.015, "—  沒有解鎖／空中區段(這份 log 沒有飛行)", transform=ax.transAxes, ha="right", va="bottom", color=theme.MUTED, fontsize=9.5)
        self.fig.tight_layout(rect=(0, 0, 1, 0.915) if (peaks or handles) else (0, 0, 1, 0.97 if not model.has_flight() else 1))
        w_px = max(ax.get_window_extent().width, 1.0)
        for b, y, color in labelled:                 # 文字放得下才畫(估計每個字約 7 像素);放不下就留白,滑鼠停留看名稱
            if (b.t1 - b.t0) / (hi - lo) * w_px >= 7.0 * len(b.label) + 10.0:
                self._bar_text(ax, b, y, color)
        if peaks:                                    # 操作色階:右上角一條小色階(顏色不單靠猜)
            cax = self.fig.add_axes([0.78, 0.955, 0.19, 0.016])
            cb = self.fig.colorbar(ScalarMappable(norm=norm, cmap=CMAP_ERR), cax=cax, orientation="horizontal")
            cb.outline.set_edgecolor(theme.BASELINE)
            cb.ax.tick_params(colors=theme.MUTED, labelsize=7, length=2)
            cb.set_label("操作強度:期望角速度峰值(°/s)", color=theme.MUTED, fontsize=7.5, labelpad=2)
            cax.xaxis.set_label_position("top")
            cax.xaxis.tick_bottom()
        tr = ax.get_xaxis_transform()
        self._cur = self._animated(ax.plot([], [], color=theme.INK, lw=1.1, zorder=9, transform=tr)[0])
        self._win = self._animated(ax.add_patch(Rectangle((lo, 0.0), 0.0, 1.0, transform=tr, facecolor=theme.C_REF, alpha=0.16,
                                                          edgecolor=theme.C_REF, linewidth=1.0, zorder=1)))
        self._apply_window()

    @staticmethod
    def _bar_text(ax, b: Block, y: float, color: str) -> None:
        """區塊內的文字(模式名 / ARM n)，裁在區塊內:太窄就只露出一部分，不會溢出到隔壁。"""
        if not b.label or b.t1 <= b.t0:
            return
        rect = Rectangle((b.t0, y - BAR_H / 2), b.t1 - b.t0, BAR_H, transform=ax.transData)
        t = ax.text((b.t0 + b.t1) / 2, y, b.label, ha="center", va="center", color=color, fontsize=8, fontweight="bold", clip_on=True, zorder=4)
        t.set_clip_path(rect)

    # ---------- 游標與分析區間(blit) ----------
    def update_cursor(self, t):
        if self._cur is None:
            return False
        x = float(t) if (t is not None and self._xr[0] <= float(t) <= self._xr[1]) else None
        _set_vline(self._cur, x)
        return False

    def set_window(self, t0: float | None, t1: float | None) -> None:
        """分析區間(絕對秒；None = 不標示)。用 blit 更新，不重畫整張圖。"""
        self._win_rng = None if t0 is None or t1 is None or not t1 > t0 else (float(t0), float(t1))
        self._apply_window()
        if self._anim:
            self.set_time(self._t)

    def _apply_window(self) -> None:
        w = self._win
        if w is None:
            return
        if self._win_rng is None:
            w.set_visible(False)
            return
        a, b = self._win_rng
        a, b = max(a, self._xr[0]), min(b, self._xr[1])
        if b <= a or (b - a) >= WINDOW_FULL_FRAC * (self._xr[1] - self._xr[0]):      # 區間涵蓋(幾乎)整份 log:不畫(整張圖蓋一層藍色沒有資訊)
            w.set_visible(False)
            return
        w.set_x(a)
        w.set_width(b - a)
        w.set_visible(True)

    # ---------- 命中測試與滑鼠 ----------
    def block_at(self, x: float, y: float) -> Block | None:
        """資料座標 (x 絕對秒, y 車道列) 底下的區塊；重疊時取最短的。點事件容許 ±4 像素。"""
        if self._ax is None or not self._lane_row:
            return None
        row = int(round(y))
        lid = next((k for k, v in self._lane_row.items() if v == row), None)
        if lid is None or abs(y - row) > BAR_H / 2 + 0.08:
            return None
        w_px = max(self._ax.get_window_extent().width, 1.0)
        tol = (self._xr[1] - self._xr[0]) * 4.0 / w_px
        best, best_len = None, math.inf
        for b in self._blocks:
            if b.lane != lid:
                continue
            lo, hi = (b.t0 - tol, b.t1 + tol) if lid in POINT_LANES else (b.t0, b.t1)
            if lo <= x <= hi and (b.t1 - b.t0) < best_len:
                best, best_len = b, b.t1 - b.t0
        return best

    def _on_press(self, ev):
        if ev.button != 1 or ev.inaxes is not self._ax or self._ax is None:
            self._press = None
            return
        self._press = (ev.x, ev.y)
        self._skip_release = False
        if getattr(ev, "dblclick", False) and ev.xdata is not None:
            b = self.block_at(ev.xdata, ev.ydata)
            if b is not None and b.t1 > b.t0 and not b.tail:
                self._skip_release = True
                self.windowRequested.emit(b.t0, b.t1)

    def _on_release(self, ev):
        p, self._press = self._press, None
        skip, self._skip_release = self._skip_release, False
        if p is None or skip or ev.button != 1 or ev.inaxes is not self._ax or ev.xdata is None:
            return
        if self.toolbar is not None and self.toolbar.mode != "":
            return                         # 縮放 / 平移模式
        if abs(ev.x - p[0]) > 4 or abs(ev.y - p[1]) > 4:
            return
        self.seekRequested.emit(float(ev.xdata))

    def _on_motion(self, ev):
        if ev.inaxes is not self._ax or self._ax is None or ev.xdata is None:
            self._set_hover(None)
            return
        self._set_hover(self.block_at(ev.xdata, ev.ydata))

    def _set_hover(self, b: Block | None) -> None:
        if b == self._hover:
            return
        self._hover = b
        if b is None:
            QToolTip.hideText()
            return
        QToolTip.showText(QCursor.pos(), self.block_tip(b), self.canvas)

    def block_tip(self, b: Block) -> str:
        """區塊的說明文字(時間是相對 log 起點的 m:ss)。"""
        s = self._session
        name = b.label or LANE_NAME.get(b.lane, b.lane)
        if s is None:
            return name
        when = s.clock(b.t0) if b.t1 <= b.t0 else f"{s.clock(b.t0)}–{s.clock(b.t1)}(共 {b.t1 - b.t0:.1f} s)"
        return " · ".join(x for x in (LANE_NAME.get(b.lane, "") if b.label else "", name, when, b.detail) if x)


# ---------------------------------------------------------------- 頁面

class EventsPage(QWidget):
    """事件頁:甘特圖 + 佔位。``state`` / ``state_tip`` 給分頁標籤的狀態符號用。"""

    seekRequested = pyqtSignal(float)
    windowRequested = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.gantt = SegmentsGantt()
        self.gantt.seekRequested.connect(self.seekRequested)
        self.gantt.windowRequested.connect(self.windowRequested)
        lay.addWidget(self.gantt)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""            # 目前顯示的佔位文字(空字串 = 正在顯示圖)
        self.model: EventsModel | None = None
        self.clear()

    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.model = None
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.gantt.show_placeholder(text)

    def clear(self, text: str = "載入 log 後,切到這個分頁顯示事件") -> None:
        self._placeholder(text)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    def set_stage(self, st: CoreStage, session: PidSession, profile: VehicleProfile) -> None:
        """J1 的 segments 階段到了:畫圖，或寫出為什麼沒有圖(不適用 / 失敗)。"""
        if st.note:
            self._placeholder(f"—  不適用:{st.note}", STATUS_NA, st.note)
        elif st.error:
            self._placeholder(f"✗  事件切段失敗:{st.error}", STATUS_FAIL, st.error)
        else:
            self.model = events_model(st.value, session.arm, profile)
            tips = ([] if self.model.has_flight() else ["沒有解鎖／空中區段"]) + [gui_text(x) for x in self.model.limitations[:6]]
            self.state = STATUS_WARN if tips else STATUS_DONE          # 有限制 / 沒有飛行 → ▲;否則是中性的『已分析』
            self.state_tip, self.placeholder_text = chr(10).join(tips), ""
            self.gantt.show_events(self.model, session)

    def set_window(self, t0, t1) -> None:
        self.gantt.set_window(t0, t1)

    def set_time(self, t) -> None:
        self.gantt.set_time(t)

    def export_png(self, path: str) -> bool:
        self.gantt.save_png(path)
        return True
