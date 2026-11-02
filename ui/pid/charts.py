"""PID 證據頁(追蹤 / 馬達 / Yaw)的圖表元件(matplotlib，全部畫在深色表面上，沿用 ``ui.plots.PlotWidget``:延後繪製、blit 游標、存圖都不另外做)。

**圖上的每一個數字都來自分析器的產物或 ``SeriesSink``**(頁面把產物 dict 重排成下面的 ``*View``，這裡只畫):

* ``PidTrackingPlot``  沿用引擎 A 的 ``TrackingPlot``(期望藍 / 實際橘 / 誤差洋紅、時間軸 m:ss、點圖跳到該時刻)，餵 sink 的降採樣陣列；
  誤差子圖角落的數字由 ``TrackingPlot`` 的『陣列 RMS』換成分析器 JSON 的 ``tracking.rmse``(降採樣後的陣列算出來的 RMS 不等於分析器算的 RMSE)；落地段畫斜線帶。
* ``BandBarsPlot`` / ``TermBarsPlot``  頻帶 RMS 分組長條、PID 各項長條(P / I / D / FF RMS、I 均值標記、LIMIT %)。
* ``FramePlot`` / ``MotorBarsPlot`` / ``TermsPlot``  俯視機架圖(圓盤顏色 = 輸出偏離平均、箭頭 = 前後 / 左右 / 旋向不平衡)、各馬達輸出範圍、I 項與油門。
* ``YawPlot``  三張疊圖:yaw 誤差(標週期)、自相關(谷 / 峰與 ζ)、串級模型 vs 實測(f_n、ζ 啞鈴、桿脈衝 ω_r 點、敏感度格)。
  證據不足的子圖**畫斜線並寫原因**(``hatch_box``)，不留空白、不畫看起來像結果的東西。

色彩:期望 = 藍、實際 = 橘、誤差 = 洋紅(全 app 一致)；『高於 / 低於平均』用藍—灰—橘的發散色階(中點是中性灰)；狀態色(琥珀)只配形狀符號與文字。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, Rectangle
from PyQt6.QtCore import QTimer

from .. import theme
from ..plots import MINUS, PlotWidget, _set_vline, _style_axes
from ..tuning import _ANNOT_BOX, TrackingPlot, _clock_formatter, _ClockLocator

#: 全頁用語:期望(= 分析器的 target / des)、實際、誤差 = 實際 − 期望。與『調參』頁(引擎 A 的追蹤圖)同一套詞，不混用『目標』
#: 第一張圖的週期標記最多畫幾個(窗內超過這麼多個週期就不逐一標，見 ``YawPlot._draw_error``)
MARK_MAX_CYCLES = 12
BAND_COLORS = (("actual", "實際", theme.C_EST), ("target", "期望", theme.C_REF), ("error", "誤差", theme.C_ERR))
TERM_COLOR = theme.SEQ_RAMP[5]                 # 單一序列的長條(P / I / D / FF 是類別，不是序列)
#: 發散色階(低於平均 = 藍、高於平均 = 橘，中點是中性灰)；用在馬達輸出偏離平均
CMAP_DIV = LinearSegmentedColormap.from_list("pid_div", ["#3987e5", "#55554f", "#e8833a"])


def wrap_text(text: str, max_units: float) -> str:
    """依寬度折行(CJK 字元算 1、半形算 0.55 個單位)；matplotlib 的 ``wrap=True`` 以整張圖為準，會超出小子圖，所以自己折。"""
    out: list[str] = []
    for para in text.split("\n"):
        line, w = "", 0.0
        for ch in para:
            cw = 1.0 if ord(ch) > 0x2E7F else 0.55
            if w + cw > max_units and line:
                out.append(line)
                line, w = "", 0.0
            line += ch
            w += cw
        out.append(line)
    return "\n".join(out)


def _fit(ax, text: str, size: float) -> str:
    """把 ``text`` 折到放得進 ``ax`` 的寬度(用圖面目前的像素大小估;字寬以 ``size`` pt 換算)。"""
    fig = ax.figure
    w_px = ax.get_position().width * fig.get_figwidth() * fig.dpi
    return wrap_text(text, max(4.0, (w_px - 26.0) / (size * fig.dpi / 72.0)))


def hatch_box(ax, text: str, *, size: float = 9.0) -> None:
    """證據不足:整個子圖畫斜線，中間寫原因(折行到放得進子圖)。刻度與座標軸全部關掉(沒有座標，就不會被讀成數字)。"""
    text = _fit(ax, text, size)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.set_facecolor(theme.SURFACE)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color(theme.BASELINE)
    ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="none", edgecolor=theme.BASELINE, hatch="////", linewidth=0, zorder=1))
    ax.text(0.5, 0.5, text, transform=ax.transAxes, ha="center", va="center", color=theme.INK_2, fontsize=size, zorder=5,
            bbox=dict(boxstyle="round,pad=0.45", fc=theme.SURFACE, ec=theme.BORDER, alpha=0.96))


def _fmt(v: float | None, nd: int = 2) -> str:
    return "—" if v is None or not np.isfinite(v) else f"{v:.{nd}f}".replace("-", MINUS)


def figure_texts(fig) -> list[str]:
    """圖上看得到的文字(標題、軸標籤、註解、圖例；不含刻度數字)——測試的文字預算與『圖上有沒有這個字』用。"""
    out: list[str] = []
    for ax in fig.axes:
        for t in (ax.get_title("left"), ax.get_title("center"), ax.get_title("right"), ax.get_xlabel(), ax.get_ylabel()):
            if t:
                out.append(t)
        out += [t.get_text() for t in ax.texts if t.get_visible() and t.get_text()]
        leg = ax.get_legend()
        if leg is not None:
            out += [t.get_text() for t in leg.get_texts()]
    out += [t.get_text() for t in fig.texts if t.get_text()]
    return out


# ================================================================ 追蹤

class PidTrackingPlot(TrackingPlot):
    """追蹤圖(引擎 A 的 ``TrackingPlot``)餵分析器 sink 的降採樣陣列。``show_series(axis, t, des, act, hz, t_base, rmse=…, tail=…)``。

    ``rmse``:分析器 JSON 的 ``tracking.rmse``(deg/s)——誤差子圖角落的數字用它，不用降採樣陣列算的 RMS；``tail``:``(油門歸零時刻, 空中區間終點)``(絕對秒)，畫落地段斜線帶。
    點圖面 → ``seeked(絕對秒)``(父類)。
    """

    def show_series(self, axis: str, t, des, act, hz: float | None, t_base: float, *, rmse: float | None = None, tail: tuple[float, float] | None = None) -> None:
        from core.tuning_model import AxisAnalysis
        aa = AxisAnalysis(axis=axis, level="rate", sample_hz=float(hz) if hz else 0.0, t=np.asarray(t, float), des=np.asarray(des, float), act=np.asarray(act, float))
        self.show_axis(aa, t_base, rmse=rmse, tail=tail)

    def draw_axis(self, aa, kw: dict) -> None:
        super().draw_axis(aa, kw)
        axs = self.fig.axes
        if len(axs) < 2:                       # 資料不足的說明頁(父類 _empty)
            return
        rmse = kw.get("rmse")
        for t in list(axs[1].texts):           # 父類在誤差子圖角落寫的『RMS …』(陣列算的)→ 換成分析器的 RMSE
            if t.get_text().startswith("RMS "):
                if rmse is None or not np.isfinite(rmse):
                    t.remove()
                else:
                    t.set_text(f"RMSE {rmse:.2f} {self._unit}")
        tail = kw.get("tail")
        if tail is not None:
            tb = self.t_base
            for i, a in enumerate(axs):
                xl = a.get_xlim()
                a.axvspan(tail[0] - tb, tail[1] - tb, facecolor="none", edgecolor=theme.S_WARN, hatch="///", linewidth=0, alpha=0.75, zorder=1)
                a.set_xlim(xl)                 # axvspan 不改視野
                if i == 0:
                    a.annotate("▲ 落地段", xy=(tail[0] - tb, 1.0), xycoords=("data", "axes fraction"), xytext=(-4, -3), textcoords="offset points",
                               ha="right", va="top", color=theme.S_WARN, fontsize=8.5, bbox=_ANNOT_BOX, zorder=7)


class BandBarsPlot(PlotWidget):
    """頻帶能量分組長條:每個頻帶 3 根(實際 / 目標 / 誤差)。數字 = 分析器 ``bands``(Welch 功率譜在帶內積分的 RMS)。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.heights: dict[str, list[float]] = {}

    def _clear(self):
        super()._clear()
        self.heights = {}

    def show_bands(self, edges, actual, target, error, unit: str = "deg/s") -> None:
        self.render({"edges": list(edges), "actual": list(actual), "target": list(target), "error": list(error), "unit": unit}, None)

    def draw_result(self, d: dict, _) -> None:
        edges = d["edges"]
        n = len(edges) - 1
        ax = self.fig.add_subplot(111)
        _style_axes(ax)
        ax.grid(False, axis="x")
        x = np.arange(n, dtype=float)
        w = 0.27
        for k, (key, name, col) in enumerate(BAND_COLORS):
            v = np.array([np.nan if y is None else float(y) for y in d[key]], dtype=float)
            ax.bar(x + (k - 1) * w, v, w - 0.04, color=col, label=name, zorder=3)
            self.heights[key] = [float(y) for y in v]
        ax.set_xticks(x)
        ax.set_xticklabels([f"{lo:g}–{hi:g}" for lo, hi in zip(edges[:-1], edges[1:], strict=True)], fontsize=8)
        ax.set_xlabel("頻帶 (Hz)", fontsize=8.5, color=theme.MUTED)
        ax.set_title("頻帶 RMS (" + d["unit"].replace("deg/s", "°/s") + ")", loc="left", fontsize=9.5)       # 單位放標題:y 軸標籤在窄圖上會被左邊界切掉一半
        ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncols=3, fontsize=8, borderaxespad=0.15, handlelength=1.1, columnspacing=1.0, frameon=False)
        self.fig.subplots_adjust(left=0.1, right=0.98, top=0.82, bottom=0.2)


class TermBarsPlot(PlotWidget):
    """PID 各項長條:P / I / D / FF 的 RMS、I 均值標記(菱形，可為負)、LIMIT 佔比(%，獨立的小圖，不與 RMS 共用縱軸)。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.heights: list[float] = []
        self.limit_pct: float | None = None
        self.i_mean: float | None = None

    def _clear(self):
        super()._clear()
        self.heights, self.limit_pct, self.i_mean = [], None, None

    def show_terms(self, pid: dict | None, reason: str = "") -> None:
        if not pid or not pid.get("n"):
            self.render({"pid": None, "reason": reason or "沒有 PID 各項記錄\n(開 LOG_BITMASK 的 PID 位元)"}, None)
        else:
            self.render({"pid": pid}, None)

    def draw_result(self, d: dict, _) -> None:
        pid = d["pid"]
        if pid is None:
            ax = self.fig.add_subplot(111)
            hatch_box(ax, d["reason"], size=8.5)
            return
        gs = self.fig.add_gridspec(1, 2, width_ratios=[4.2, 1], left=0.2, right=0.97, top=0.82, bottom=0.27, wspace=0.42)
        ax = self.fig.add_subplot(gs[0, 0])
        _style_axes(ax)
        ax.grid(False, axis="x")
        names = ("P", "I", "D", "FF")
        vals = [float(pid[f"{k}_rms"]) for k in names]
        self.heights = vals
        ax.bar(range(4), vals, 0.56, color=TERM_COLOR, zorder=3)
        imean = pid.get("I_mean")
        self.i_mean = None if imean is None else float(imean)
        top = max(vals + [1e-9]) * 1.35
        lo = 0.0
        if self.i_mean is not None:
            ax.plot([1], [self.i_mean], marker="D", ms=7, mfc=theme.INK, mec=theme.SURFACE, mew=1.2, ls="none", zorder=5)
            ax.set_xlabel(f"◆ I 均值 {_fmt(self.i_mean, 3)}", fontsize=8.5, color=theme.INK_2, labelpad=3)       # 放在軸下方:右上標題會與左邊的『PID 各項 RMS』撞在一起
            lo = min(0.0, self.i_mean * 1.5)
            top = max(top, self.i_mean * 1.35)
        ax.axhline(0, color=theme.BASELINE, lw=1.0, zorder=2)
        ax.set_ylim(lo, top)
        ax.set_xticks(range(4))
        ax.set_xticklabels(names, fontsize=9)
        ax.set_title("PID 各項 RMS", loc="left", fontsize=9.5)
        ax.set_ylabel("輸出量(無單位)", fontsize=8, color=theme.MUTED, labelpad=2)
        lim = pid.get("limit_frac")
        ax2 = self.fig.add_subplot(gs[0, 1])
        _style_axes(ax2)
        ax2.grid(False, axis="x")
        if lim is None:
            hatch_box(ax2, "—", size=8.5)
        else:
            self.limit_pct = float(lim) * 100.0
            ax2.bar([0], [self.limit_pct], 0.56, color=theme.MUTED, zorder=3)
            ax2.set_ylim(0, max(self.limit_pct * 1.4, 2.0))               # 縱軸至少到 2 %:接近 0 的數字不要被放大成滿格
            ax2.set_xticks([0])
            ax2.set_xticklabels(["LIMIT"], fontsize=8.5)
            ax2.text(0, self.limit_pct, f"{self.limit_pct:.1f}%", ha="center", va="bottom", fontsize=8.5, color=theme.INK_2, zorder=6)
            ax2.tick_params(axis="y", labelsize=7.5)


# ================================================================ 馬達

@dataclass(frozen=True)
class FrameView:
    """俯視機架圖的輸入。``motors``:(編號, 從機頭順時針的角度 deg, 'CCW'|'CW')(取自 ``core.vehicle.FRAMES`` 或分析器的 ``geometry`` 區塊)；``value``:馬達編號 →
    平均輸出(``mean_frac`` 乘 100 的 % 或 ``mean_us``)；``unit``:'%' 或 'µs'；``label``:馬達編號 → 圖上第二行文字(平均 µs)；``imbalance``:分析器的 ``imbalance_us``(或 None)。"""
    name: str
    motors: tuple[tuple[int, float, str], ...]
    value: dict[int, float]
    unit: str
    label: dict[int, str]
    imbalance: dict[str, float | None] | None = None


def _rot_arrow(ax, cx: float, cy: float, radius: float, ccw: bool, color: str, lw: float = 1.4, head: float = 6.0, a0: float = 35.0, a1: float = 305.0) -> None:
    """圓弧箭頭(俯視、機頭朝上，所以螢幕上的逆時針 = 從上面看的逆時針)。"""
    ax.add_patch(Arc((cx, cy), 2 * radius, 2 * radius, theta1=a0, theta2=a1, color=color, lw=lw, zorder=4))
    th = math.radians(a1 if ccw else a0)
    phi = (a1 + 90.0) if ccw else (a0 - 90.0)                       # 圓上該點的行進方向(CCW = 角度增加的方向)
    ax.plot([cx + radius * math.cos(th)], [cy + radius * math.sin(th)], marker=(3, 0, phi - 90.0), ms=head, color=color, ls="none", zorder=5)


class FramePlot(PlotWidget):
    """俯視機架圖:圓盤 = 馬達(顏色 = 輸出偏離平均的發散色階)、箭頭 = 前後 / 左右 / 旋向不平衡(指向輸出**較高**的一側；長度 ∝ µs，附 100 µs 比例尺)。
    幾何是 ``core.vehicle.FRAMES`` 已查證的框架(quad / hexa 的 + 與 X)；``show_unverified`` 畫斜線佔位(不畫任何圓盤)。"""

    R, R_DISC = 1.0, 0.30

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.discs: list[tuple[int, Any, float]] = []       # (馬達編號, 圓盤 patch, 顏色對應的數值)
        self.arrows: dict[str, float] = {}                  # 畫出的箭頭 → 它的 µs 值(測試用)
        self.view: FrameView | None = None

    def _clear(self):
        super()._clear()
        self.discs, self.arrows, self.view = [], {}, None

    def show_frame(self, view: FrameView) -> None:
        self.render(view, None)

    def show_unverified(self, text: str) -> None:
        self.render(None, text)

    def draw_result(self, view: FrameView | None, text) -> None:
        if view is None:
            hatch_box(self.fig.add_subplot(111), text, size=10)
            return
        self.view = view
        fig = self.fig
        ax = fig.add_axes([0.02, 0.12, 0.96, 0.84])
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-2.75, 2.75)
        ax.set_ylim(-2.4, 2.1)
        ax.axis("off")
        R, rd = self.R, self.R_DISC
        vals = list(view.value.values())
        mean = float(np.mean(vals)) if vals else 0.0
        dev = {m: v - mean for m, v in view.value.items()}
        vmax = max([abs(x) for x in dev.values()] + [1e-9])
        vmax = vmax if vmax > 1e-6 else 1.0
        norm = Normalize(-vmax, vmax)
        ax.plot([0, 0], [0, 0], marker="o", ms=5, color=theme.BASELINE, zorder=2)
        ax.annotate("機頭", xy=(0, 1.62), ha="center", va="bottom", fontsize=8.5, color=theme.MUTED)
        ax.plot([0], [1.58], marker="^", ms=7, color=theme.MUTED, ls="none")
        for num, ang, direction in view.motors:
            a = math.radians(ang)
            x, y = R * math.sin(a), R * math.cos(a)               # 從機頭順時針
            ax.plot([0, x], [0, y], color=theme.BASELINE, lw=2.0, zorder=1, solid_capstyle="round")
            has = num in view.value
            if has:
                col = CMAP_DIV(norm(dev[num]))
                patch = Circle((x, y), rd, facecolor=col, edgecolor=theme.SURFACE, linewidth=2.0, zorder=3)
            else:                                                 # 這顆馬達沒對到 RCOU 通道:空心，不畫顏色
                patch = Circle((x, y), rd, facecolor="none", edgecolor=theme.MUTED, linewidth=1.2, linestyle=":", zorder=3)
            ax.add_patch(patch)
            self.discs.append((num, patch, view.value.get(num, float("nan"))))
            ax.text(x, y + 0.045, f"M{num}", ha="center", va="center", fontsize=10, fontweight="bold", color=theme.INK, zorder=6)
            if has:
                ax.text(x, y - 0.115, view.label.get(num, ""), ha="center", va="center", fontsize=7.5, color=theme.INK, zorder=6)
            _rot_arrow(ax, x, y, rd + 0.095, ccw=(direction == "CCW"), color=theme.INK_2, lw=1.1, head=5.0)
        imb = view.imbalance
        ink = theme.INK_2
        if imb is None:
            ax.text(0, -2.05, "不平衡未計算(馬達不齊全)", ha="center", va="center", fontsize=8.5, color=theme.MUTED)
        else:
            biggest = max([abs(x) for x in (imb.get("front_minus_rear"), imb.get("right_minus_left"), imb.get("ccw_minus_cw")) if x is not None] + [0.0])
            sc = next((c for c in (100.0, 200.0, 300.0, 500.0, 1000.0) if biggest / c <= 0.9), 1000.0)      # 比例尺:100 / 200 / 300 / 500 µs 中讓最大的箭頭 ≤ 0.9 的那個(圖上的 100 µs 比例尺跟著變長短)

            def arrow(x0, y0, dx, dy):
                ax.annotate("", xy=(x0 + dx, y0 + dy), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=ink, lw=2.2, mutation_scale=13, shrinkA=0, shrinkB=0), zorder=5)

            fr, rl, cc = imb.get("front_minus_rear"), imb.get("right_minus_left"), imb.get("ccw_minus_cw")
            if fr is not None:
                arrow(-2.15, 0.0, 0.0, max(-1.15, min(1.15, fr / sc)))
                ax.plot([-2.3, -2.0], [0, 0], color=theme.BASELINE, lw=1.0, zorder=2)
                ax.text(-2.15, -1.5, f"前{MINUS}後\n{fr:+.0f} µs", ha="center", va="center", fontsize=8.5, color=ink)
                self.arrows["front_minus_rear"] = float(fr)
            if rl is not None:
                arrow(0.0, -1.85, max(-1.15, min(1.15, rl / sc)), 0.0)
                ax.plot([0, 0], [-1.98, -1.72], color=theme.BASELINE, lw=1.0, zorder=2)
                ax.text(0.0, -2.2, f"右{MINUS}左 {rl:+.0f} µs", ha="center", va="center", fontsize=8.5, color=ink)
                self.arrows["right_minus_left"] = float(rl)
            if cc is not None:
                _rot_arrow(ax, 2.1, 1.0, 0.36, ccw=(cc >= 0), color=ink, lw=2.2, head=8.0)
                ax.text(2.1, 0.4, f"CCW{MINUS}CW\n{cc:+.0f} µs", ha="center", va="center", fontsize=8.5, color=ink)
                self.arrows["ccw_minus_cw"] = float(cc)
            # 比例尺:100 µs
            ax.plot([1.5, 1.5 + 100.0 / sc], [-1.85, -1.85], color=ink, lw=2.2, solid_capstyle="butt")
            ax.text(1.5 + 50.0 / sc, -2.0, "100 µs", ha="center", va="center", fontsize=8, color=theme.MUTED)
        ax.text(-2.7, 2.0, "箭頭指向輸出較高的一側", ha="left", va="center", fontsize=8.5, color=theme.MUTED)
        cax = fig.add_axes([0.3, 0.045, 0.4, 0.022])
        cb = fig.colorbar(ScalarMappable(norm=norm, cmap=CMAP_DIV), cax=cax, orientation="horizontal")
        cb.outline.set_edgecolor(theme.BASELINE)
        cb.ax.tick_params(colors=theme.MUTED, labelsize=7.5, length=2)
        cb.set_label(f"輸出 {MINUS} 平均 ({view.unit})", color=theme.MUTED, fontsize=8, labelpad=2)
        cax.xaxis.set_label_position("top")
        cax.xaxis.tick_bottom()


@dataclass(frozen=True)
class MotorBarsView:
    """各馬達輸出的範圍:(編號, 平均, 最小, 最大, 偏離平均的色階值)。單位 µs。``norm_abs`` 是色階對稱的半寬。"""
    motors: tuple[tuple[int, float, float, float, float], ...]
    norm_abs: float = 1.0


class MotorBarsPlot(PlotWidget):
    """各馬達輸出:色塊 = 最小–最大範圍(顏色同俯視圖的圓盤)、橫線 = 平均。範圍條不從 0 起算(PWM 差幾十 µs 在 0 起算的長條上看不見)，所以畫成浮動範圍而不是長條。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.means: list[float] = []
        self.ranges: list[tuple[float, float]] = []

    def _clear(self):
        super()._clear()
        self.means, self.ranges = [], []

    def show_motors(self, view: MotorBarsView) -> None:
        self.render(view, None)

    def draw_result(self, view: MotorBarsView, _) -> None:
        ax = self.fig.add_subplot(111)
        _style_axes(ax)
        ax.grid(False, axis="x")
        norm = Normalize(-view.norm_abs, view.norm_abs)
        lows, highs = [], []
        for i, (num, mean, lo, hi, dev) in enumerate(view.motors):
            ax.bar(i, hi - lo, 0.5, bottom=lo, color=CMAP_DIV(norm(dev)), alpha=0.7, zorder=3)
            ax.hlines(mean, i - 0.3, i + 0.3, colors=theme.INK, lw=2.4, zorder=5)
            ax.text(i, hi, f"{mean:.0f}", ha="center", va="bottom", fontsize=8.5, color=theme.INK_2, zorder=6)
            self.means.append(float(mean))
            self.ranges.append((float(lo), float(hi)))
            lows.append(lo)
            highs.append(hi)
        span = max(max(highs) - min(lows), 20.0)                # 至少 20 µs 的縱軸範圍:停在地上(全部 1000 µs)的區間不會被放大成 ±0.05 的『+1e3』刻度
        ax.set_ylim(min(lows) - span * 0.08, max(highs) + span * 0.2)
        ax.ticklabel_format(axis="y", useOffset=False)
        ax.set_xticks(range(len(view.motors)))
        ax.set_xticklabels([f"M{m[0]}" for m in view.motors], fontsize=9)
        ax.set_title("各馬達輸出 (µs)", loc="left", fontsize=9.5)
        ax.set_xlabel("橫線 = 平均　色塊 = 最小–最大", fontsize=8, color=theme.MUTED)
        self.fig.subplots_adjust(left=0.13, right=0.98, top=0.88, bottom=0.2)


class TermsPlot(PlotWidget):
    """I 項均值(roll / pitch / yaw，可為負)與油門(實際 ThO vs 懸停 ThH)。數字 = 分析器 ``terms``。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.i_values: dict[str, float] = {}
        self.throttle: tuple[float, float] | None = None

    def _clear(self):
        super()._clear()
        self.i_values, self.throttle = {}, None

    def show_terms(self, i_means: dict[str, float | None], tho: float | None, thh: float | None) -> None:
        self.render({"i": i_means, "tho": tho, "thh": thh}, None)

    def draw_result(self, d: dict, _) -> None:
        gs = self.fig.add_gridspec(1, 2, width_ratios=[1.5, 1], left=0.12, right=0.97, top=0.82, bottom=0.2, wspace=0.5)
        ax = self.fig.add_subplot(gs[0, 0])
        _style_axes(ax)
        ax.grid(False, axis="x")
        names = [("roll", "Roll"), ("pitch", "Pitch"), ("yaw", "Yaw")]
        vals = [d["i"].get(k) for k, _ in names]
        ok = [v for v in vals if v is not None]
        if not ok:
            hatch_box(ax, "沒有 I 項記錄", size=8.5)
        else:
            for i, ((k, _), v) in enumerate(zip(names, vals, strict=True)):
                if v is None:
                    continue
                self.i_values[k] = float(v)
                ax.bar(i, v, 0.56, color=TERM_COLOR, zorder=3)
                ax.text(i, v, _fmt(v, 3), ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=theme.INK_2, zorder=6)
            m = max(abs(v) for v in ok)
            ax.set_ylim(min(0.0, min(ok)) - m * 0.35, max(0.0, max(ok)) + m * 0.35)
            ax.axhline(0, color=theme.BASELINE, lw=1.0, zorder=2)
            ax.set_xticks(range(3))
            ax.set_xticklabels([n for _, n in names], fontsize=9)
            ax.set_title("I 項均值", loc="left", fontsize=9.5)
        ax2 = self.fig.add_subplot(gs[0, 1])
        tho, thh = d["tho"], d["thh"]
        if tho is None or thh is None:
            hatch_box(ax2, "沒有油門記錄", size=8.5)
            return
        self.throttle = (float(tho), float(thh))
        _style_axes(ax2)
        ax2.grid(False, axis="y")
        hi = max(tho, thh, 0.05)
        ax2.set_xlim(0, hi * 1.45)
        ax2.set_ylim(-1, 1)
        ax2.hlines(0, min(tho, thh), max(tho, thh), colors=theme.BASELINE, lw=3.0, zorder=2)
        ax2.plot([tho], [0], "o", ms=9, mfc=theme.INK, mec=theme.SURFACE, mew=1.5, zorder=4)
        ax2.plot([thh], [0], "o", ms=9, mfc="none", mec=theme.INK, mew=1.8, zorder=4)
        # 文字一定要留在軸內:點靠右就向左伸(ha=right)、靠左就向右伸、中間置中(窄圖上『實際 0.15』原本會被右邊界切掉)
        span = hi * 1.45

        def side(x: float) -> str:
            f = x / span
            return "left" if f < 0.3 else "right" if f > 0.5 else "center"

        ax2.text(tho, 0.38, f"實際 {tho:.2f}", ha=side(tho), va="bottom", fontsize=8.5, color=theme.INK_2)
        ax2.text(thh, -0.38, f"懸停 {thh:.2f}", ha=side(thh), va="top", fontsize=8.5, color=theme.INK_2)
        ax2.set_yticks([])
        ax2.set_title("油門", loc="left", fontsize=9.5)


# ================================================================ Yaw

@dataclass(frozen=True)
class YawView:
    """Yaw 頁三張疊圖的輸入(全部取自 yaw 產物與 sink)。

    ``err``:sink 的 ``("yaw", 視窗)``(t / err / err_bp)或 None；``acf``:``("yaw_acf", 視窗)``(lag_s / acf)或 None；``ring`` / ``cascade``:視窗 dict 的 ``ringing`` / ``cascade``；
    ``pooled``:頂層 ``pooled``；``pulses``:這個視窗內的桿脈衝事件(取自頂層 ``stick_pulses.events`` 依 ``t_on_s`` 篩選，不重算)；``pulse_summary``:頂層 ``stick_pulses``；
    ``pulse_reason``:沒有脈衝時的原因；``min_cycles``:自相關阻尼可採信的週期數門檻(分析器 ``constants.min_cycles``)。
    """
    label: str
    t0: float
    t1: float
    t_base: float
    err: dict[str, np.ndarray] | None
    acf: dict[str, np.ndarray] | None
    ring: dict[str, Any]
    cascade: dict[str, Any]
    pooled: dict[str, Any]
    pulses: tuple[dict[str, Any], ...]
    pulse_summary: dict[str, Any] | None
    pulse_reason: str
    min_cycles: float = 6.0
    preliminary: bool = False
    skipped: str | None = None
    transient: bool = False          # 多旋翼:視窗內有桿脈衝又偵測到單一頻率 → 『擺動』可能只是脈衝暫態(第一張圖的標題寫明；與頁面上的警告 chip 同一個判斷)


class YawPlot(PlotWidget):
    """三張疊圖:(1) yaw 誤差，標出偵測到的週期；(2) 誤差的自相關，標第一谷 / 第一峰與 ζ 讀數；(3) 串級模型 vs 實測:f_n 與 ζ 的啞鈴、桿脈衝的 ω_r 點、模型敏感度格。"""

    EXPORT_CURSOR = False

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.view: YawView | None = None
        self._ax_err = None
        self._cur = None
        self._rng: tuple[float, float] | None = None
        self.hatched: dict[str, str] = {}            # 子圖名 → 畫斜線的原因(測試用)
        self.dots: list[float] = []                  # ω_r 點的數值(測試用)
        self.dumbbells: dict[str, tuple[float, float]] = {}
        self.marks: dict[str, float] = {}
        self._drawn_w = 0.0                          # 上次繪製時的畫布寬度(斜線佔位的折行依它估;寬度變很多就重畫)
        self._reflow = QTimer(self)
        self._reflow.setSingleShot(True)
        self._reflow.setInterval(150)
        self._reflow.timeout.connect(self._on_reflow)
        self.canvas.mpl_connect("resize_event", self._on_resize)

    def _clear(self):
        super()._clear()
        self.view = self._ax_err = self._cur = self._rng = None
        self.hatched, self.dots, self.dumbbells, self.marks = {}, [], {}, {}

    def show_view(self, view: YawView) -> None:
        self.t_base = float(view.t_base)
        self.render(view, None)

    def _on_resize(self, _ev) -> None:
        w = float(self.fig.get_figwidth()) * self.fig.dpi
        if self.view is not None and self._drawn_w > 0 and abs(w - self._drawn_w) > 0.12 * self._drawn_w:
            self._reflow.start()                    # 斜線佔位裡的文字是依當時的寬度折行的:寬度變很多就用新寬度重畫一次

    def _on_reflow(self) -> None:
        if self.view is not None:
            self.render(self.view, None)

    # ---------- 繪製 ----------
    def draw_result(self, v: YawView, _) -> None:
        self.view = v
        fig = self.fig
        self._drawn_w = float(fig.get_figwidth()) * fig.dpi
        if v.skipped:
            ax = fig.add_subplot(111)
            hatch_box(ax, f"這個視窗略過\n{v.skipped}", size=10)
            self.hatched["all"] = v.skipped
            return
        gs = fig.add_gridspec(3, 4, height_ratios=[2.3, 1.9, 2.3], width_ratios=[1, 1, 1.1, 1.5], left=0.07, right=0.985, top=0.94, bottom=0.075, hspace=0.78, wspace=0.42)
        self._draw_error(fig.add_subplot(gs[0, :]), v)
        self._draw_acf(fig.add_subplot(gs[1, :]), v)
        c = v.cascade
        bad = c.get("error") or (c.get("applicable") is False and (c.get("not_applicable_reason") or "不適用"))
        a_fn, a_z, a_w, a_s = (fig.add_subplot(gs[2, i]) for i in range(4))
        if bad:
            for name, ax in (("fn", a_fn), ("zeta", a_z)):
                ax.set_title("f_n (Hz)" if name == "fn" else "ζ", loc="left", fontsize=9.5)         # 標題在框上方(同 ω_r 與敏感度)，框內只寫原因
                hatch_box(ax, f"模型比對不適用\n{bad}", size=8)
                self.hatched[name] = str(bad)
        else:
            self._draw_dumbbell(a_fn, "fn", "f_n (Hz)", c["fn_hz"], c.get("observed_fn_hz"), v)
            self._draw_dumbbell(a_z, "zeta", "ζ", c["zeta"], c.get("observed_zeta_acf"), v)
        self._draw_pulses(a_w, v)
        self._draw_sensitivity(a_s, v, bad)

    def _draw_error(self, ax, v: YawView) -> None:
        self._ax_err = ax
        if v.err is None:
            hatch_box(ax, "沒有這個視窗的 yaw 誤差序列", size=9)
            self.hatched["error"] = "no series"
            return
        _style_axes(ax)
        tb = self.t_base
        x = np.asarray(v.err["t"], float) - tb
        # 符號與追蹤頁一致(誤差 = 實際 − 期望)。分析器的 yaw 誤差是 DesYaw − Yaw，這裡只反號顯示，幅度逐點相同(測試固定)；週期、ζ、ρ 都與符號無關
        sign = -1.0
        ax.plot(x, sign * np.asarray(v.err["err"], float), color=theme.C_ERR, lw=0.8, alpha=0.35, label=f"誤差(實際 {MINUS} 期望)", zorder=2)
        ax.plot(x, sign * np.asarray(v.err["err_bp"], float), color=theme.C_ERR, lw=1.3, label="0.08–1.5 Hz 帶通", zorder=3)
        ax.axhline(0, color=theme.BASELINE, lw=1.0, zorder=1)
        ax.set_xlim(x[0], x[-1])
        lim = float(np.nanpercentile(np.abs(np.asarray(v.err["err"], float)), 99.5)) * 1.35
        ax.set_ylim(-max(lim, 0.5), max(lim, 0.5))
        ax.xaxis.set_major_locator(_ClockLocator())
        ax.xaxis.set_major_formatter(_clock_formatter(ax))
        ax.set_ylabel("yaw 誤差 (°)", fontsize=8.5)
        r = v.ring
        f_hz, period = float(r["f_hz"]), float(r["period_s"])
        single = bool(r["single_tone"])
        frac = float(r["band_power_frac"]) * 100.0
        title = (f"擺動 {f_hz:.3f} Hz · 週期 {period:.1f} s · 佔 {frac:.0f}%" if single else f"沒有單一頻率(主頻 {f_hz:.3f} Hz 只佔 {frac:.0f}%)")
        if single and v.transient:
            title += "　▲ 可能為脈衝暫態"                  # 主要的但書不能只放在一顆小 chip 裡
        ax.set_title(title, loc="left", fontsize=9.5)
        self.marks["period_s"] = period
        self.marks["f_hz"] = f_hz
        # 週期標記:從窗頭附近帶通誤差的最大正峰起,每隔一個週期一個三角。只在窗內週期數不多時畫(≤ MARK_MAX_CYCLES):
        # 長窗(log 124 飛行 2:380 s、週期 2.6 s)只標窗頭的前幾個，會擠在窗頭、被讀成那裡才發生的事件，所以長窗不畫，週期寫在標題上
        bp = np.asarray(v.err["err_bp"], float)
        head = x <= x[0] + 1.5 * period
        x0 = float(x[head][int(np.argmax(bp[head]))]) if head.any() else float(x[0])
        n_marks = int((x[-1] - x0) / period) + 1
        if single and n_marks <= MARK_MAX_CYCLES:           # 沒有單一頻率就不標週期(分析器說這不是一個擺動)
            xs = x0 + np.arange(0, n_marks) * period
            ax.plot(xs, np.full(xs.shape, 0.975), marker="v", ms=5.5, ls="none", mfc=theme.INK, mec=theme.INK, mew=1.1,
                    transform=ax.get_xaxis_transform(), clip_on=False, zorder=6)
            self.marks["n_period_marks"] = float(n_marks)
        ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncols=2, fontsize=8, borderaxespad=0.15, handlelength=1.4, columnspacing=1.2, frameon=False)
        self._cur = self._animated(ax.plot([], [], color=theme.INK, lw=1.1, zorder=8, transform=ax.get_xaxis_transform())[0])
        self._rng = (float(v.err["t"][0]), float(v.err["t"][-1]))

    def _draw_acf(self, ax, v: YawView) -> None:
        if v.acf is None:
            hatch_box(ax, "沒有這個視窗的自相關序列", size=9)
            self.hatched["acf"] = "no series"
            return
        _style_axes(ax)
        lag = np.asarray(v.acf["lag_s"], float)
        ac = np.asarray(v.acf["acf"], float)
        ax.plot(lag, ac, color=theme.C_ERR, lw=1.4, zorder=3)
        ax.axhline(0, color=theme.BASELINE, lw=1.0, zorder=1)
        ax.set_xlim(0, min(float(lag[-1]), 20.0))
        ax.set_ylim(-1.05, 1.1)
        ax.set_xlabel("延遲 (s)", fontsize=8.5)
        ax.set_ylabel("ρ", fontsize=9)
        ax.set_title("誤差自相關", loc="left", fontsize=9.5)
        a = v.ring["acf"]
        reliable = bool(a.get("reliable"))
        if a.get("valley") is not None:
            self.marks["valley_lag_s"] = float(a["valley_lag_s"])
            ax.plot([a["valley_lag_s"]], [a["valley"]], marker="v", ms=8, mfc=theme.INK if reliable else "none", mec=theme.INK, mew=1.4, ls="none", zorder=5)
            ax.annotate(f"谷 {_fmt(a['valley'])}", xy=(a["valley_lag_s"], a["valley"]), xytext=(9, 0), textcoords="offset points", fontsize=8, color=theme.INK_2, va="center")
        z = a.get("zeta")
        if z is not None:
            self.marks["peak_lag_s"] = float(a["period_from_acf_s"])
            ax.plot([a["period_from_acf_s"]], [a["rho_at_period"]], marker="^", ms=8, mfc=theme.INK if reliable else "none", mec=theme.INK, mew=1.4, ls="none", zorder=5)
            ax.annotate(f"峰 {_fmt(a['rho_at_period'])}", xy=(a["period_from_acf_s"], a["rho_at_period"]), xytext=(7, 4), textcoords="offset points", fontsize=8, color=theme.INK_2)
        pz = v.pooled or {}
        parts = []
        if z is not None:
            parts.append(f"ζ {z:.2f}")
            self.marks["zeta"] = float(z)
        if pz.get("zeta") is not None:
            parts.append(f"合併 ζ {pz['zeta']:.3f}" + ("" if pz.get("reliable") else "(不可採信)"))
            self.marks["zeta_pooled"] = float(pz["zeta"])
        if z is None:
            parts.insert(0, f"ζ 量不到:{a.get('reason', '')}")
        reading = " · ".join(parts)
        single = bool(v.ring.get("single_tone"))
        if z is not None and not single:
            reading += f"\n非單一頻率(佔 {float(v.ring['band_power_frac']) * 100:.0f}%):不是擺動的阻尼"
            self.hatched["acf_zeta"] = "not single tone"
        elif z is not None and not reliable:
            cyc = float(v.ring["cycles_in_window"])
            reading += f"\n本窗不可採信:週期數 {cyc:.1f} < {v.min_cycles:g}"
            self.hatched["acf_zeta"] = f"cycles {cyc:.1f} < {v.min_cycles:g}"
        if z is None:
            self.hatched["acf_zeta"] = str(a.get("reason", ""))
        box = ax.text(0.985, 0.94, reading, transform=ax.transAxes, ha="right", va="top", fontsize=9, color=theme.INK if (z is not None and reliable and single) else theme.MUTED,
                      bbox=dict(boxstyle="round,pad=0.35", fc=theme.SURFACE, ec=theme.BORDER, alpha=0.95), zorder=7)
        if "acf_zeta" in self.hatched:
            box.set_bbox(dict(boxstyle="round,pad=0.35", fc=theme.SURFACE, ec=theme.BORDER, alpha=0.95, hatch="////"))

    def _draw_dumbbell(self, ax, key: str, title: str, model: float, observed: float | None, v: YawView) -> None:
        _style_axes(ax)
        ax.grid(False, axis="y")
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.set_yticks([])
        ax.set_ylim(-1, 1)
        if observed is None:
            hatch_box(ax, "實測量不到", size=8)
            self.hatched[key] = "no observation"
            return
        lo, hi = min(model, observed), max(model, observed)
        pad = max(hi - lo, 0.02 * max(hi, 1e-9), 1e-6)
        ax.set_xlim(max(0.0, lo - pad * 2.2), hi + pad * 2.2)
        ax.hlines(0, lo, hi, colors=theme.BASELINE, lw=3.0, zorder=2)
        ax.plot([model], [0], "o", ms=10, mfc=theme.C_REF, mec=theme.SURFACE, mew=1.6, zorder=4)
        ax.plot([observed], [0], "o", ms=10, mfc=theme.C_EST, mec=theme.SURFACE, mew=1.6, zorder=4)
        left_is_model = model <= observed
        ax.text(model, 0.3, f"模型 {model:.3g}", ha="right" if left_is_model else "left", va="bottom", fontsize=8.5, color=theme.INK_2)
        ax.text(observed, -0.3, f"實測 {observed:.3g}", ha="left" if left_is_model else "right", va="top", fontsize=8.5, color=theme.INK_2)
        self.dumbbells[key] = (float(model), float(observed))
        if key == "zeta":
            ok = bool(v.cascade.get("consistent"))
            # 『說得通』只表示模型與實測相符，不是健康——所以是中性色，不用綠色；不一致才用琥珀(配 ▲)
            ax.set_title(("● 說得通" if ok else "▲ 與實測不一致") + ("(初步)" if v.preliminary else ""), loc="right", fontsize=8.5, fontweight="normal",
                         color=theme.INK_2 if (ok or v.preliminary) else theme.S_WARN)

    def _draw_pulses(self, ax, v: YawView) -> None:
        ax.set_title("桿脈衝 ω_r (1/s)", loc="left", fontsize=9.5)
        if not v.pulses:
            hatch_box(ax, f"桿脈衝 0 次\n{v.pulse_reason}", size=8)
            self.hatched["pulses"] = v.pulse_reason
            return
        _style_axes(ax)
        ax.grid(False, axis="y")
        vals = [float(e["omega_r_1ps"]) for e in v.pulses]
        used = [e["r2"] >= (v.pulse_summary or {}).get("min_r2", 0.5) for e in v.pulses]
        ys = np.arange(len(vals), dtype=float)
        self.dots = list(vals)
        for y, w, u in zip(ys, vals, used, strict=True):
            ax.plot([w], [y], "o", ms=8, mfc=theme.C_EST if u else "none", mec=theme.C_EST, mew=1.6, zorder=4)
        med = (v.pulse_summary or {}).get("omega_r_median_1ps")
        xs = list(vals)
        handles = [Line2D([], [], marker="o", ls="none", ms=6, mfc=theme.C_EST, mec=theme.C_EST, label="脈衝" + ("(空心 = 未採用)" if not all(used) else ""))]       # 橘點是每一次脈衝量到的 ω_r，要有名字
        if med is not None:
            ax.axvline(med, color=theme.INK_2, lw=1.0, zorder=2)
            handles.append(Line2D([], [], color=theme.INK_2, lw=1.0, label=f"中位 {med:.2f}({int((v.pulse_summary or {}).get('n_used', 0))} 次)"))
            self.marks["omega_r_median"] = float(med)
            xs.append(float(med))
        mod = v.cascade.get("omega_r_1ps")
        if mod is not None and not v.cascade.get("error"):
            ax.plot([mod], [-0.9], marker="D", ms=8, mfc=theme.C_REF, mec=theme.SURFACE, mew=1.4, ls="none", zorder=5)
            ax.text(mod, -1.5, f"模型 {mod:.2f}", ha="center", va="top", fontsize=8, color=theme.INK_2)
            xs.append(float(mod))
            ax.set_ylim(-2.0, len(vals) - 0.4 + 0.3)
        else:
            ax.set_ylim(-0.7, len(vals) - 0.4 + 0.3)
        lo, hi = min(xs), max(xs)
        pad = max((hi - lo) * 0.3, 0.1)
        ax.set_xlim(max(0.0, lo - pad), hi + pad)
        ax.set_yticks([])
        ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=len(handles), fontsize=7.5, frameon=False, handlelength=1.2,
                  columnspacing=1.0, borderaxespad=0.0)

    def _draw_sensitivity(self, ax, v: YawView, bad) -> None:
        ax.set_title("敏感度(模型)", loc="left", fontsize=9.5)
        c = v.cascade
        rows = ((c.get("sensitivity") or {}).get("rows")) if not c.get("error") else None
        if not rows:
            hatch_box(ax, "沒有模型敏感度", size=8)
            self.hatched["sensitivity"] = str(c.get("error", ""))
            return
        pscales = sorted({r["P_scale"] for r in rows})
        kscales = sorted({r["K_scale"] for r in rows}, reverse=True)
        grid = np.full((len(kscales), len(pscales)), np.nan)
        for r in rows:
            grid[kscales.index(r["K_scale"]), pscales.index(r["P_scale"])] = r["zeta"]
        grey = bool(bad)
        ax.imshow(grid, cmap="Greys" if grey else LinearSegmentedColormap.from_list("pid_seq", theme.SEQ_RAMP[:6]), aspect="auto", alpha=0.35 if grey else 1.0,
                  vmin=0, vmax=max(float(np.nanmax(grid)), 0.1) * 1.1, zorder=2)
        for i in range(len(kscales)):
            for j in range(len(pscales)):
                ax.text(j, i, f"{grid[i, j]:.2f}", ha="center", va="center", fontsize=8.5, color="#5e5e5a" if grey else theme.INK)
        ax.set_xticks(range(len(pscales)))
        ax.set_xticklabels([f"P×{p:g}" for p in pscales], fontsize=7.5)
        ax.set_yticks(range(len(kscales)))
        ax.set_yticklabels([f"K×{k:.2g}" for k in kscales], fontsize=7.5)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_color(theme.BASELINE)
        ax.set_xlabel("格內 = 預測 ζ;模型敏感度,不是建議值", fontsize=7.5, color=theme.MUTED)
        if grey:                                              # k 不可採信 / 模型比對不適用:灰階 + 斜線 + 原因,不是結果
            ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="none", edgecolor=theme.BASELINE, hatch="////", linewidth=0, zorder=4))
            ax.text(0.5, 0.5, _fit(ax, f"不是結果:模型比對不適用\n{bad}", 8.0), transform=ax.transAxes, ha="center", va="center", fontsize=8, color=theme.INK_2, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.35", fc=theme.SURFACE, ec=theme.BORDER, alpha=0.97))
            self.hatched["sensitivity"] = str(bad)

    # ---------- 游標 ----------
    def update_cursor(self, t):
        if self._cur is None or self._rng is None:
            return False
        inside = t is not None and self._rng[0] - 1e-6 <= t <= self._rng[1] + 1e-6
        _set_vline(self._cur, (t - self.t_base) if inside else None)
        return False


__all__ = ["BandBarsPlot", "CMAP_DIV", "FramePlot", "FrameView", "MotorBarsPlot", "MotorBarsView", "PidTrackingPlot", "TermBarsPlot", "TermsPlot",
           "YawPlot", "YawView", "figure_texts", "hatch_box"]
