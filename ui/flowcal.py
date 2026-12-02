"""「光流校準」頁:從 log 回放 FLOW_ORIENT_YAW / FLOW_FXSCALER / FLOW_FYSCALER 的校準結果(改版計畫 5:小工具板)。

卡片:建議值表(log 目前值 → 建議值)、設定檢查(FLOW_* / EK3_SRC* / 測距)、試試看(回放參數 + 時序圖:
X / Y 軸 OF.flow、OF.body、IMU.Gyr 與回放後的光流、機體速度)、擬合散佈圖、校準飛行建議;
飛控內建校準(OFCA)與文字報告預設收起。頁頂一句結論由 ui.flow_model 組出。
"""
from __future__ import annotations

import math

import numpy as np
from PyQt6.QtCore import QSettings, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout,
                             QHeaderView, QLabel, QPushButton, QSizePolicy, QSpinBox, QTableWidget,
                             QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget)

from core import flowcal
from core.flowcal import FlowParams

from . import flow_model, theme
from .board import BoardCard, WidgetBoard
from .plots import PlotWidget, ZoomPanMixin, _in_range, _set_vline, _style_axes

C_GYRO = theme.C_REF          # 飛控 IMU 陀螺儀(真值)
C_BODY = theme.C_ERR2         # OF.body(HereFlow 陀螺儀)
C_FLOW = theme.C_EST          # OF.flow(log 原值)
C_NEW = theme.S_GOOD          # 回放後的光流
C_EXP = theme.INK_2           # 預期光流 = 陀螺儀 - LOS

_LEVEL_COLOR = {flowcal.LEVEL_OK: theme.C_REF,          # ✓ 用藍,不用綠(專案規則)
                flowcal.LEVEL_WARN: theme.S_WARN,
                flowcal.LEVEL_BAD: theme.S_CRIT, flowcal.LEVEL_INFO: None}
_LEVEL_MARK = {flowcal.LEVEL_OK: "✓", flowcal.LEVEL_WARN: "⚠", flowcal.LEVEL_BAD: "✗", flowcal.LEVEL_INFO: "·"}
_MAX_PTS = 12000


def _runs(mask: np.ndarray):
    """True 連續段的 (起, 終) 索引。"""
    if not mask.any():
        return []
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1))


def _legend_above(ax, ncol: int):
    """圖例放在軸框外上緣(不蓋住資料);tight_layout 會留出空間。"""
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=ncol, fontsize=7, frameon=False,
              borderaxespad=0.1, handlelength=1.8, columnspacing=1.2)


class FlowTimePlot(ZoomPanMixin, PlotWidget):
    """回放時序:X 軸角速率、Y 軸角速率、機體前向速度、機體右向速度(共用時間軸)。

    滾輪 = 以游標為中心縮放時間軸(各列縱軸跟著可見資料重新取範圍);左鍵拖曳 / Shift+滾輪 = 平移;
    Ctrl+滾輪 = 只縮放游標所在那一列的縱軸(之後這一列不再自動貼合);雙擊 / 工具列「首頁」= 還原。
    改回放參數重畫時保留目前的縮放;換分析區間 / 參考速度(新的分析結果)才還原。
    """

    ZP_HINT = ("滾輪:縮放時間軸(縱軸自動貼合)· 左鍵拖曳 / Shift+滾輪:平移 · "
               "Ctrl+滾輪:縮放該列縱軸 · 雙擊:還原")
    PAN_FRAC = 0.12          # Shift+滾輪每一格平移的視野比例

    def __init__(self, parent=None):
        # 狀態要在 PlotWidget.__init__ 之前就有(它會呼叫 _clear)
        self._axs: list = []
        self._zt = np.empty(0)              # 取樣時間(相對 log 起點)
        self._zys: list = []                # 每列的資料陣列(與 _zt 對齊),縱軸貼合用
        self._zy0: list = []                # 每列畫完時的縱軸範圍(全範圍時用)
        self._zfull = (0.0, 1.0)
        self._zmin = 0.2                    # 最小時間跨度(秒)
        self._zx = None                     # 使用者的時間視野;None = 全範圍
        self._ym: dict = {}                 # 手動調過縱軸的列 → (lo, hi)
        self._zq = 0                        # >0:程式自己改視野,不算使用者操作
        self._zlast = None
        self._key = None
        super().__init__(parent, toolbar=True)
        self._rng = (0.0, 0.0)
        self._lines = []
        self._cur = []
        self._zp_init(self.ZP_HINT)

    def _clear(self):
        # 先放掉軸清單:fig.clear() 會把舊軸重設成 (0, 1) 並觸發它們的 xlim_changed 回呼
        self._axs = []
        self._zlast = None
        super()._clear()

    def render_flow(self, res, rep_new, logdata):
        key = (id(logdata), round(float(res.t0), 3), round(float(res.t1), 3), res.ref)
        if key != self._key:                # 新的分析結果:視野還原;只改回放參數則保留
            self._key = key
            self._zx = None
            self._ym = {}
        self._redraw(self.draw_result, res, rep_new, logdata)

    def draw_result(self, res, rep_new, logdata):
        d = res.data
        tb = logdata.t_base
        w = (d.t >= res.t0) & (d.t <= res.t1)
        idx = np.flatnonzero(w)
        if idx.size > _MAX_PTS:
            idx = idx[:: int(math.ceil(idx.size / _MAX_PTS))]
        t = d.t[idx] - tb
        have_ref = res.ref != "none" and np.isfinite(d.los).any()
        axs = list(self.fig.subplots(4 if have_ref else 2, 1, sharex=True))
        ys = [[] for _ in axs]

        def line(k, y, **kw):
            axs[k].plot(t, y, **kw)
            ys[k].append(np.asarray(y, dtype=float))

        expect = d.gyro[:, :2] - (d.los if have_ref else 0.0)
        cur = res.replay_cur
        for k, (ax, nm) in enumerate(zip(axs[:2], "XY")):
            ax.set_facecolor(theme.SURFACE)
            for a, b in _runs(d.mask[idx]):
                ax.axvspan(t[a], t[b], color=theme.C_REF, alpha=0.06, lw=0)
            line(k, d.gyro[idx, k], color=C_GYRO, lw=1.3, label=f"IMU.Gyr{nm}(飛控陀螺儀)")
            line(k, d.body_log[idx, k], color=C_BODY, lw=1.0, label=f"OF.body{nm}")
            line(k, d.flow_log[idx, k], color=C_FLOW, lw=1.0, label=f"OF.flow{nm}(log)")
            if have_ref:
                line(k, expect[idx, k], color=C_EXP, lw=0.8, ls=":", label="預期光流 = Gyr - LOS")
            if rep_new is not None:
                line(k, rep_new.flow[idx, k], color=C_NEW, lw=1.1, ls="--", label=f"flow{nm} 回放")
            ax.set_ylabel(f"{nm} rad/s", fontsize=8)
            _style_axes(ax)
            _legend_above(ax, 5)
        if have_ref:
            for k, (ax, nm) in enumerate(zip(axs[2:], ("前", "右"))):
                ax.set_facecolor(theme.SURFACE)
                line(2 + k, d.vref[idx, k], color=C_GYRO, lw=1.3, label=f"參考速度({flowcal.REF_LABEL[res.ref]})")
                if cur is not None:
                    line(2 + k, cur.vel[idx, k], color=C_FLOW, lw=1.0, label="光流推算(log 參數)")
                if rep_new is not None:
                    line(2 + k, rep_new.vel[idx, k], color=C_NEW, lw=1.1, ls="--", label="光流推算(回放參數)")
                ax.set_ylabel(f"{nm} m/s", fontsize=8)
                lim = np.nanpercentile(np.abs(d.vref[idx, k][d.mask[idx]]), 99) * 1.6 if d.mask[idx].any() else 1.0
                ax.set_ylim(-max(lim, 0.3), max(lim, 0.3))
                _style_axes(ax)
                _legend_above(ax, 3)
        axs[-1].set_xlabel("時間(秒,相對 log 起點;淡藍底 = 用於擬合的樣本)")
        if t.size:
            axs[-1].set_xlim(t[0], t[-1])
        self.t_base = tb
        self._rng = (float(d.t[idx[0]]) if idx.size else 0.0, float(d.t[idx[-1]]) if idx.size else 0.0)
        self._cur = [self._animated(ax.plot([], [], color=theme.INK, lw=1.0, zorder=8,
                                            transform=ax.get_xaxis_transform())[0]) for ax in axs]
        self.fig.tight_layout(h_pad=0.4)
        # 縮放狀態:畫完才登記(圖面的自動範圍就是「全範圍」);再套回使用者上次的視野
        self._axs = axs
        self._zt = t
        self._zys = ys
        self._zy0 = [tuple(ax.get_ylim()) for ax in axs]
        self._zfull = (float(t[0]), float(t[-1])) if t.size > 1 else (0.0, 1.0)
        dt = np.diff(t)
        self._zmin = min(max(0.2, 5.0 * float(np.median(dt))) if dt.size else 0.2,
                         max(self._zfull[1] - self._zfull[0], 1e-6) / 4.0)
        self._zlast = None
        for k, ax in enumerate(axs):
            ax.callbacks.connect("xlim_changed", self._on_xlim)
            ax.callbacks.connect("ylim_changed", lambda a, _k=k: self._on_ylim(_k, a))
        self._zp_capture_home()
        self._apply_view()

    def update_cursor(self, t):
        x = t - self.t_base if _in_range(t, *self._rng) else None
        for ln in self._cur:
            _set_vline(ln, x)
        return False

    # ---------------- 視野 ----------------

    def _is_full(self, lim) -> bool:
        lo, hi = self._zfull
        eps = 1e-6 * max(hi - lo, 1.0)
        return abs(lim[0] - lo) <= eps and abs(lim[1] - hi) <= eps

    def _x_valid(self) -> tuple[float, float]:
        lo, hi = self._zfull
        if self._zx is None:
            return lo, hi
        a, b = max(self._zx[0], lo), min(self._zx[1], hi)
        return (lo, hi) if b - a < 0.999 * self._zmin else (a, b)

    def _apply_view(self) -> None:
        """套用 _zx(時間視野)與 _ym(手動縱軸),其餘列的縱軸貼合可見資料。"""
        axs = self._axs
        if not axs:
            return
        a, b = self._x_valid()
        self._zq += 1
        try:
            axs[-1].set_xlim(a, b)
            for k, (lo, hi) in self._ym.items():
                if k < len(axs):
                    axs[k].set_ylim(lo, hi)
        finally:
            self._zq -= 1
        self._fit_y()

    def _fit_y(self) -> None:
        """沒有手動調過縱軸的列:全範圍用畫圖時的範圍,放大時貼合可見資料(上下各留 8 %)。"""
        axs = self._axs
        if not axs or self._zt.size == 0:
            return
        a, b = axs[-1].get_xlim()
        full = self._is_full((a, b))
        i0 = int(np.searchsorted(self._zt, a, "left"))
        i1 = int(np.searchsorted(self._zt, b, "right"))
        self._zq += 1
        try:
            for k, ax in enumerate(axs):
                if k in self._ym:
                    continue
                if full:
                    lo, hi = self._zy0[k]
                else:
                    chunks = [y[i0:i1] for y in self._zys[k]]
                    v = np.concatenate(chunks) if chunks else np.empty(0)
                    v = v[np.isfinite(v)]
                    if v.size == 0:
                        continue
                    lo, hi = float(v.min()), float(v.max())
                    pad = (hi - lo) * 0.08 or max(abs(hi) * 0.05, 0.05)
                    lo, hi = lo - pad, hi + pad
                ax.set_ylim(lo, hi)
        finally:
            self._zq -= 1

    def _on_xlim(self, ax) -> None:
        """工具列的縮放 / 平移(或其他程式)改了時間視野:記下來、縱軸跟著貼合。"""
        if self._zq or ax not in self._axs:
            return
        lim = (float(ax.get_xlim()[0]), float(ax.get_xlim()[1]))
        if lim == self._zlast:              # 共用 x 的其他列也會各觸發一次
            return
        self._zlast = lim
        self._zx = None if self._is_full(lim) else lim
        self._fit_y()

    def _on_ylim(self, k: int, ax) -> None:
        if self._zq or ax not in self._axs:
            return
        self._ym[k] = (float(ax.get_ylim()[0]), float(ax.get_ylim()[1]))

    def reset_view(self) -> None:
        if not self._axs:
            return
        self._zx = None
        self._ym = {}
        self._zlast = None
        self._apply_view()
        self._zp_changed()

    # ---------------- 滑鼠 ----------------

    def _zp_axes(self) -> list:
        axs = self._axs
        return list(axs) if axs and axs[0] in self.fig.axes else []

    def _zp_hit(self, ev):
        """游標所在的列;圖例所在的列間空隙(軸框外、同一欄範圍內)算最近的那一列。"""
        axs = self._zp_axes()
        if not axs or ev.x is None or ev.y is None:
            return None
        if ev.inaxes in axs:
            return ev.inaxes
        top, bot = axs[0].bbox, axs[-1].bbox
        if top.x0 <= ev.x <= top.x1 and bot.y0 <= ev.y <= top.y1 + self._zp_px(24):
            return min(axs, key=lambda a: abs(ev.y - (a.bbox.y0 + a.bbox.y1) / 2))
        return None

    def _x_at(self, x_px: float) -> float:
        return float(self._axs[0].transData.inverted().transform((x_px, 0))[0])

    def _clamp(self, a: float, b: float) -> tuple[float, float]:
        """視野限制在全範圍內(平移到邊界就停,不改變跨度)。"""
        lo, hi = self._zfull
        span = b - a
        if span >= hi - lo:
            return lo, hi
        if a < lo:
            a, b = lo, lo + span
        if b > hi:
            a, b = hi - span, hi
        return a, b

    def _set_x(self, a: float, b: float) -> None:
        self._axs[-1].set_xlim(a, b)        # 不靜音:_on_xlim 會記下視野並貼合縱軸
        self._zp_changed()

    def _zp_wheel(self, ax, ev, step: float) -> None:
        axs = self._axs
        f = self.ZP_STEP ** step
        if self._zp_mod(ev, Qt.KeyboardModifier.ControlModifier):       # Ctrl+滾輪:只縮放這一列的縱軸
            lo, hi = ax.get_ylim()
            yc = float(ax.transData.inverted().transform((ev.x, ev.y))[1])
            yc = min(max(yc, min(lo, hi)), max(lo, hi))
            ax.set_ylim(yc - (yc - lo) * f, yc + (hi - yc) * f)
            self._zp_changed()
            return
        x0, x1 = axs[-1].get_xlim()
        if self._zp_mod(ev, Qt.KeyboardModifier.ShiftModifier):        # Shift+滾輪:平移
            d = -(x1 - x0) * self.PAN_FRAC * step
            a, b = self._clamp(x0 + d, x1 + d)
        else:
            xc = min(max(self._x_at(ev.x), x0), x1)
            lo, hi = self._zfull
            span = min(max((x1 - x0) * f, self._zmin), hi - lo)
            r = (xc - x0) / max(x1 - x0, 1e-12)
            a, b = self._clamp(xc - r * span, xc - r * span + span)
        if (a, b) != (x0, x1):
            self._set_x(a, b)

    def _zp_begin(self, ax):
        return tuple(self._axs[-1].get_xlim())

    def _zp_drag(self, ax, st, dx: float, dy: float) -> None:
        x0, x1 = st
        scale = (x1 - x0) / max(self._axs[-1].bbox.width, 1.0)
        a, b = self._clamp(x0 - dx * scale, x1 - dx * scale)
        self._set_x(a, b)

    def _zp_reset(self, ax) -> None:
        self.reset_view()


class FlowFitPlot(ZoomPanMixin, PlotWidget):
    """擬合:感測器 X / Y 軸 原始光流 vs 目標(陀螺儀 - LOS,轉到感測器座標),殘差隨安裝角。

    滾輪以游標為中心縮放游標所在那張圖(x、y 一起)、左鍵拖曳平移、雙擊還原那張圖。
    """

    ZP_HINT = "滾輪:以游標為中心縮放該圖 · 左鍵拖曳:平移 · 雙擊:還原該圖 · 工具列「首頁」:全部還原"

    def __init__(self, parent=None):
        self._zp_home = {}
        super().__init__(parent, toolbar=True)
        self._zp_init(self.ZP_HINT)

    def _clear(self):
        super()._clear()
        self._zp_home = {}

    def render_fit(self, res):
        self._redraw(self.draw_result, res)

    def draw_result(self, res):
        d, f = res.data, res.fit
        m = d.mask
        have_ref = res.ref != "none"
        tg = d.gyro[:, :2] - (d.los if have_ref else 0.0)
        ys = flowcal._rot(tg[m], -math.radians(f.yaw_deg))
        fr = d.flow_raw[m]
        sel = np.arange(fr.shape[0])
        if sel.size > 5000:
            sel = sel[:: int(math.ceil(sel.size / 5000))]
        gs = self.fig.add_gridspec(2, 2, height_ratios=[3, 2])
        cur = res.current
        for k, (nm, s_fit, s_cur) in enumerate((("X", f.sx, cur.kx), ("Y", f.sy, cur.ky))):
            ax = self.fig.add_subplot(gs[0, k])
            ax.set_facecolor(theme.SURFACE)
            ax.plot(fr[sel, k], ys[sel, k], ".", ms=2.5, color=theme.C_REF, alpha=0.35, label="樣本")
            lim = float(np.nanpercentile(np.abs(fr[:, k]), 99.5)) * 1.1 if fr.size else 1.0
            xx = np.array([-lim, lim])
            ax.plot(xx, xx * s_cur, color=C_FLOW, lw=1.4, ls="--", label=f"log 參數(×{s_cur:.3f})")
            ax.plot(xx, xx * s_fit, color=C_NEW, lw=1.8, label=f"擬合(×{s_fit:.3f})")
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-lim * 1.3, lim * 1.3)
            ax.set_xlabel(f"感測器 {nm} 原始光流 rad/s")
            ax.set_ylabel("目標 = 陀螺儀 - LOS" if have_ref else "目標 = 陀螺儀")
            ax.set_title(f"感測器 {nm} 軸:FLOW_F{nm}SCALER → {flowcal.scale_to_param(s_fit):+d}", fontsize=10)
            _style_axes(ax)
            ax.legend(loc="upper left", fontsize=7)
        ax = self.fig.add_subplot(gs[1, :])
        ax.set_facecolor(theme.SURFACE)
        j = np.sqrt(np.maximum(f.curve_j, 0) / max(f.n * 2, 1))
        ok = np.isfinite(j)
        ax.plot(f.curve_yaw[ok], j[ok], color=theme.INK, lw=1.2)
        ax.axvline(f.yaw_deg, color=C_NEW, lw=1.6, label=f"擬合 {f.yaw_deg:.1f}°")
        ax.axvline(flowcal.wrap_180(cur.yaw_deg), color=C_FLOW, lw=1.2, ls="--", label=f"log 參數 {cur.yaw_deg:g}°")
        if res.yaw_gyro is not None:
            ax.axvline(res.yaw_gyro.yaw_deg, color=C_BODY, lw=1.2, ls=":",
                       label=f"HereFlow 陀螺儀 {res.yaw_gyro.yaw_deg:.1f}°")
        ax.set_xlim(-180, 180)
        if ok.any():
            ax.set_ylim(0, float(np.nanpercentile(j[ok], 98)) * 1.1)
        ax.set_xlabel("FLOW_ORIENT_YAW(度)")
        ax.set_ylabel("殘差 RMS rad/s")
        _style_axes(ax)
        ax.legend(loc="upper right", fontsize=7, ncol=3)
        self.fig.tight_layout()
        self._zp_capture_home()


class FlowCalPanel(QWidget):
    """光流校準頁(改版計畫 5):小工具板。頁頂一句結論(``ui.flow_model``);卡片 = 建議值、設定檢查、
    試試看(回放參數 + 時序圖)、擬合、校準飛行怎麼飛;飛控內建校準(OFCA)與文字報告預設收起。"""
    analyzeRequested = pyqtSignal()
    message = pyqtSignal(str)

    def __init__(self, parent=None, *, settings: QSettings | None = None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 4)
        v.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(10)
        self.btn_edit = QPushButton("編排版面")
        self.btn_edit.setCheckable(True)
        self.btn_edit.setToolTip("移動、換寬、收起小工具,或從清單勾回(圖太矮時把其他卡收起)")
        head.addWidget(self.btn_edit)
        head.addWidget(QLabel("參考速度"))
        self.cmb_ref = QComboBox()
        for k, txt in flowcal.REF_CHOICES:
            self.cmb_ref.addItem(txt, k)
        self.cmb_ref.setToolTip("光流換算成速度要比對的真值:自動 = GPS → VIO(VISV / VISP)→ EKF;"
                                "「只看旋轉」假設沒有平移,只能判斷安裝角")
        self.cmb_ref.currentIndexChanged.connect(lambda _i: self.analyzeRequested.emit())
        head.addWidget(self.cmb_ref)
        self.btn_analyze = QPushButton("重新分析")
        self.btn_analyze.setToolTip("用目前的分析區間與參考速度重新校準")
        self.btn_analyze.clicked.connect(self.analyzeRequested.emit)
        self.btn_copy_param = QPushButton("複製 .param")
        self.btn_copy_param.setToolTip("把建議參數複製到剪貼簿")
        self.btn_copy_param.clicked.connect(self._copy_param)
        self.btn_save_param = QPushButton("匯出 .param…")
        self.btn_save_param.setToolTip("把建議參數存成 .param(寫入飛控前請逐項確認)")
        self.btn_save_param.clicked.connect(self._save_param)
        for b in (self.btn_edit, self.btn_analyze, self.btn_copy_param, self.btn_save_param):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for b in (self.btn_analyze, self.btn_copy_param, self.btn_save_param):
            head.addWidget(b)
        head.addStretch(1)
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("Hint")
        head.addWidget(self.lbl_status)
        v.addLayout(head)
        self.lbl_verdict = QLabel("")
        self.lbl_verdict.setWordWrap(True)
        self.lbl_verdict.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_verdict.setStyleSheet(f"color:{theme.INK};font-size:13pt;font-weight:600;background:transparent;")
        v.addWidget(self.lbl_verdict)

        # --- 建議值:表 + 詳細數字 ---
        sug = QWidget()
        sv = QVBoxLayout(sug)
        sv.setContentsMargins(0, 0, 0, 0)
        self.tbl = self._table(["參數", "log 目前值", "建議值", "說明"], 4)
        self.tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._fit_table_height()
        sv.addWidget(self.tbl)
        self.lbl_summary = QLabel("")                 # 感測器、參考、樣本、信心、創新 RMS、延遲、備註(小字)
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)
        self.lbl_summary.setStyleSheet(f"color:{theme.INK_2};background:transparent;")
        sv.addWidget(self.lbl_summary)
        sv.addStretch(1)

        # --- 試試看:回放參數 + 時序圖 ---
        replay = QWidget()
        rv = QVBoxLayout(replay)
        rv.setContentsMargins(0, 0, 0, 0)
        rp = QHBoxLayout()
        rp.addWidget(QLabel("FLOW_ORIENT_YAW"))
        self.spn_yaw = QDoubleSpinBox()
        self.spn_yaw.setRange(-179.9, 180.0)
        self.spn_yaw.setDecimals(1)
        self.spn_yaw.setSingleStep(0.5)
        self.spn_yaw.setSuffix(" °")
        self.spn_yaw.setWrapping(True)
        rp.addWidget(self.spn_yaw)
        rp.addWidget(QLabel("FXSCALER"))
        self.spn_fx = QSpinBox()
        self.spn_fx.setRange(-flowcal.SCALER_LIMIT, flowcal.SCALER_LIMIT)
        rp.addWidget(self.spn_fx)
        rp.addWidget(QLabel("FYSCALER"))
        self.spn_fy = QSpinBox()
        self.spn_fy.setRange(-flowcal.SCALER_LIMIT, flowcal.SCALER_LIMIT)
        rp.addWidget(self.spn_fy)
        self.btn_use_sug = QPushButton("用建議值")
        self.btn_use_sug.clicked.connect(lambda: self._set_spins(self._res.suggested if self._res else None))
        self.btn_use_cur = QPushButton("用 log 目前值")
        self.btn_use_cur.clicked.connect(lambda: self._set_spins(self._res.current if self._res else None))
        for b in (self.btn_use_sug, self.btn_use_cur):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            rp.addWidget(b)
        rp.addStretch(1)
        rv.addLayout(rp)
        self.lbl_replay = QLabel("")
        self.lbl_replay.setObjectName("Hint")
        self.lbl_replay.setWordWrap(True)
        rv.addWidget(self.lbl_replay)
        for s in (self.spn_yaw, self.spn_fx, self.spn_fy):
            s.valueChanged.connect(lambda _v: self._replay_timer.start())
        self._replay_timer = QTimer(self)
        self._replay_timer.setSingleShot(True)
        self._replay_timer.setInterval(250)
        self._replay_timer.timeout.connect(self._do_replay)
        self.p_time = FlowTimePlot()
        self.p_time.setMinimumHeight(520)
        rv.addWidget(self.p_time, 1)

        self.p_fit = FlowFitPlot()
        self.p_fit.setMinimumHeight(360)
        self.tbl_chk = self._table(["", "項目", "目前值", "說明"], 0)
        self.tbl_chk.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl_chk.setWordWrap(False)
        self.tbl_chk.setMinimumHeight(300)
        ofca = QWidget()
        ov = QVBoxLayout(ofca)
        ov.setContentsMargins(0, 0, 0, 0)
        self.lbl_ofca = QLabel("")
        self.lbl_ofca.setObjectName("Hint")
        self.lbl_ofca.setWordWrap(True)
        ov.addWidget(self.lbl_ofca)
        self.tbl_ofca = self._table(["次", "時段", "軸", "樣本", "scalar", "fit(原 1.0)", "結果", "飛控回報"], 0)
        self.tbl_ofca.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.tbl_ofca.setMinimumHeight(200)
        ov.addWidget(self.tbl_ofca, 1)
        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        self.txt_report.setMinimumHeight(420)
        mono = self.txt_report.font()
        mono.setFamily("Consolas")
        self.txt_report.setFont(mono)
        self.lbl_tips = QLabel(flowcal.CAL_FLIGHT_TIPS)
        self.lbl_tips.setWordWrap(True)
        self.lbl_tips.setStyleSheet(f"color:{theme.INK_2};background:transparent;")

        self.board = WidgetBoard("flow", settings=settings)
        for key, title, body, span, hidden in (
                ("sug", "建議值", sug, 6, False), ("checks", "設定檢查（EK3_SRC / 測距）", self.tbl_chk, 6, False),
                ("replay", "試試看：改值看效果", replay, 12, False), ("fit", "擬合", self.p_fit, 6, False),
                ("tips", "校準飛行怎麼飛", self.lbl_tips, 6, False),
                ("ofca", "飛控內建校準（OFCA）", ofca, 12, True), ("report", "文字報告", self.txt_report, 12, True)):
            self.board.add_card(BoardCard(key, title, body, span=span, hidden=hidden))
        self.board.restore()
        v.addWidget(self.board, 1)
        self.btn_edit.toggled.connect(self.board.set_edit)
        self.board.layoutChanged.connect(self._catch_up)
        self.board.scroll.verticalScrollBar().valueChanged.connect(self._catch_up)

        self._res = None
        self._ld = None
        self._rep_new = None
        self._t = None
        self.set_result(None, None, message="載入 log 後,切到這個分頁分析光流校準")

    @staticmethod
    def _table(headers, rows) -> QTableWidget:
        t = QTableWidget(rows, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return t

    @staticmethod
    def _put(tbl, r, c, text, bold=False, color=None):
        it = QTableWidgetItem(text)
        it.setToolTip(text)
        it.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        if bold:
            f = it.font()
            f.setBold(True)
            it.setFont(f)
        if color:
            it.setForeground(QColor(color))
        tbl.setItem(r, c, it)

    # ---------------- 公開 API ----------------

    def ref(self) -> str:
        return self.cmb_ref.currentData() or "auto"

    def set_logdata(self, ld):
        self._ld = ld
        self.set_result(None, ld, message="切到這個分頁時開始分析" if ld is not None
                        else "載入 log 後,切到這個分頁分析光流校準")

    def set_busy(self, busy: bool):
        self.btn_analyze.setEnabled(not busy)
        self.cmb_ref.setEnabled(not busy)
        self.lbl_status.setText("分析中…" if busy else "")

    def set_result(self, res, ld, message: str = ""):
        self._res = res
        if ld is not None:
            self._ld = ld
        self._rep_new = None
        has = res is not None and res.ok
        for w in (self.btn_copy_param, self.btn_save_param, self.btn_use_sug, self.btn_use_cur,
                  self.spn_yaw, self.spn_fx, self.spn_fy):
            w.setEnabled(has and (res.suggested is not None or w in (self.spn_yaw, self.spn_fx, self.spn_fy,
                                                                     self.btn_use_cur)))
        self.tbl.clearContents()
        self.tbl_chk.setRowCount(0)
        self.tbl_ofca.setRowCount(0)
        self.lbl_replay.setText("")
        s = flow_model.flow_summary(res)
        self.lbl_verdict.setText(s.verdict if s is not None else message)
        for key in self.board.state()["order"]:
            self.board.card(key).set_headline(s.heads.get(key, "") if s is not None else "")
        if s is not None and s.check_n:
            self.board.card("checks").set_status(f"{s.check_n} 項注意", s.check_level)
        else:
            self.board.card("checks").set_status("")
        if res is None:
            self.lbl_summary.setText("")
            self.p_time.show_placeholder(message)
            self.p_fit.show_placeholder(message)
            self.txt_report.setPlainText(message)
            self.lbl_ofca.setText("")
            return
        if self._ld is not None:
            self.txt_report.setPlainText(flowcal.format_report(self._ld, res))
        self._fill_checks(res)
        self._fill_ofca(res)
        if not res.ok:
            self.lbl_summary.setText("")
            self.p_time.show_placeholder(res.message)
            self.p_fit.show_placeholder(res.message)
            return
        self._fill_summary(res)
        self._fill_table(res)
        self._set_spins(res.suggested or res.current, emit=False)
        self._rep_new = res.replay_new
        self._update_replay_label()
        self.p_time.render_flow(res, self._rep_new, self._ld)
        if res.fit is not None:
            self.p_fit.render_fit(res)
        else:
            self.p_fit.show_placeholder(res.message or "樣本不足,無法擬合")

    def set_time(self, t):
        """播放頭只轉給畫面上看得到的時序圖(捲出畫面的圖被 blit 會原生閃退);捲回 / 展開時由 _catch_up 補上。"""
        self._t = t
        if self.p_time.isVisible() and not self.p_time.visibleRegion().isEmpty():
            self.p_time.set_time(t)

    def _catch_up(self, *_a) -> None:
        if self._t is not None:
            QTimer.singleShot(0, lambda: self.set_time(self._t))

    def export_png(self, path: str) -> bool:
        """主視窗「匯出目前圖表 PNG」:存回放時序圖;「試試看」卡收起時改存擬合圖。"""
        w = self.p_time if "replay" in self.board.visible_keys() or "fit" not in self.board.visible_keys() else self.p_fit
        w.save_png(path, dpi=160)
        return True

    def param_text(self) -> str:
        return flowcal.param_file(self._res) if self._res is not None and self._res.ok else ""

    def export_param(self, path: str) -> int:
        text = self.param_text()
        if not text:
            return 0
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return sum(1 for ln in text.splitlines() if ln.strip() and not ln.startswith("#"))

    # ---------------- 內部 ----------------

    def _fill_summary(self, res):
        f = res.fit
        conf_col = {"高": theme.INK, "中": theme.S_WARN}.get(res.confidence, theme.S_CRIT)
        parts = [f"<b>{res.sensor_name}</b>", f"參考:{res.ref_name}"]
        if f is not None:
            parts.append(f"{f.n} 筆樣本、R² {f.r2:.3f}")
            parts.append(f"信心 <b style='color:{conf_col}'>{res.confidence}</b>")
        line2 = []
        a = res.replay_cur.stats if res.replay_cur else None
        b = res.replay_new.stats if res.replay_new else None
        if a is not None and b is not None:
            line2.append(f"EKF 光流創新 RMS {max(a.innov_rms):.3f} → <b>{max(b.innov_rms):.3f}</b> rad/s")
            if np.isfinite(a.vel_rms[0]):
                line2.append(f"光流推算速度誤差 {max(a.vel_rms):.2f} → <b>{max(b.vel_rms):.2f}</b> m/s")
        if np.isfinite(res.lag_flow):
            line2.append(f"光流延遲 {res.lag_flow * 1000:.0f} ms(EK3_FLOW_DELAY {res.flow_delay_ms:g})")
        warn = [n for n in res.notes]
        txt = " · ".join(parts)
        if line2:
            txt += "<br>" + " · ".join(line2)
        if res.fit is not None and res.fit.mirrored:
            txt += f"<br><span style='color:{theme.S_CRIT}'>⚠ {res.fit.mirrored}</span>"
        if warn:
            txt += "<br><span style='color:%s'>%s</span>" % (theme.MUTED, "<br>".join(warn))
        self.lbl_summary.setText(txt)

    def _fill_table(self, res):
        cur, sg = res.current, res.suggested
        rows = [("FLOW_ORIENT_YAW", f"{cur.yaw_cd:.0f}({cur.yaw_deg:g}°)",
                 f"{sg.yaw_cd:.0f}({sg.yaw_deg:g}°)" if sg else "—", sg is not None and sg.yaw_cd != cur.yaw_cd),
                ("FLOW_FXSCALER", f"{cur.fx:.0f}", f"{sg.fx:.0f}" if sg else "—", sg is not None and sg.fx != cur.fx),
                ("FLOW_FYSCALER", f"{cur.fy:.0f}", f"{sg.fy:.0f}" if sg else "—", sg is not None and sg.fy != cur.fy)]
        d_ms = res.suggest_delay_ms
        lag_txt = (f"估計光流比 IMU 慢 {res.lag_flow * 1000:.0f} ms(R² {res.lag_flow_r2:.2f})"
                   if np.isfinite(res.lag_flow) else "判斷不出延遲")
        rows.append(("EK3_FLOW_DELAY", f"{res.flow_delay_ms:g} ms", f"{d_ms} ms" if d_ms is not None else "維持",
                     d_ms is not None))
        texts = [res.verdicts.get(r[0], "") for r in rows[:3]] + [lag_txt]
        for r, ((name, a, b, changed), tx) in enumerate(zip(rows, texts)):
            self._put(self.tbl, r, 0, name, bold=True)
            self._put(self.tbl, r, 1, a)
            self._put(self.tbl, r, 2, b, bold=changed, color=theme.S_WARN if changed else None)   # 要改的值 = 注意色
            self._put(self.tbl, r, 3, tx, color=theme.S_CRIT if tx.startswith("⚠") else None)
        self._fit_table_height()

    def _fit_table_height(self):
        """建議值表固定 4 列:高度剛好放下表頭 + 4 列,不出現捲軸。"""
        t = self.tbl
        rows = sum(t.rowHeight(r) for r in range(t.rowCount())) or t.rowCount() * t.verticalHeader().defaultSectionSize()
        t.setFixedHeight(t.horizontalHeader().sizeHint().height() + rows + 2 * t.frameWidth() + 2)

    def _fill_checks(self, res):
        cs = res.checks
        self.tbl_chk.setRowCount(len(cs))
        for r, c in enumerate(cs):
            col = _LEVEL_COLOR.get(c.level)
            self._put(self.tbl_chk, r, 0, _LEVEL_MARK.get(c.level, "·"), color=col)
            self._put(self.tbl_chk, r, 1, c.key, bold=True)
            self._put(self.tbl_chk, r, 2, c.value)
            self._put(self.tbl_chk, r, 3, c.text, color=col if c.level in (flowcal.LEVEL_WARN, flowcal.LEVEL_BAD) else None)

    def _fill_ofca(self, res):
        tb = self._ld.t_base if self._ld is not None else 0.0
        note = flowcal.ap_axis_note(res.current.yaw_deg) if res.ok else ""
        if not res.ofca:
            self.lbl_ofca.setText("這份 log 沒有飛控內建光流校準的紀錄(OFCA)。要用飛控內建校準:設一個 RC 開關 "
                                  "RCx_OPTION = 158(Optflow Calibration),懸停中撥上、左右前後搖擺到「samples collected」,"
                                  "結果會寫進 FLOW_FXSCALER / FYSCALER;之後載入那份 log 就能在這裡逐次回放。"
                                  + (f"\n⚠ {note}" if note else ""))
            return
        self.lbl_ofca.setText("用與 AP_OpticalFlow_Calibrator 相同的演算法重算每一次校準(每軸 50 筆、"
                              "|角速率| ≥ 20°/s、yaw < 20°/s);fit = 均方殘差,< 0.5 且比 scalar 1.0 好才算成功。"
                              + (f"\n⚠ {note}" if note else ""))
        rows = []
        for i, run in enumerate(res.ofca, 1):
            for ax, a in zip("XY", run.axes):
                rep = ""
                if run.logged_fx is not None:
                    rep = f"FLOW_F{ax}SCALER={run.logged_fx if ax == 'X' else run.logged_fy}"
                res_txt = (f"FLOW_F{ax}SCALER {a.old_param:g} → {a.new_param}" if a.ok else f"失敗:{a.reason}")
                rows.append((str(i), f"{run.t0 - tb:.1f} ~ {run.t1 - tb:.1f} s", ax, str(a.n),
                             "—" if not np.isfinite(a.scalar) else f"{a.scalar:.3f}",
                             "—" if not np.isfinite(a.fitness) else f"{a.fitness:.3f}({a.fitness_orig:.3f})",
                             res_txt, rep, a.ok))
        self.tbl_ofca.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, tx in enumerate(row[:-1]):
                self._put(self.tbl_ofca, r, c, tx,
                          color=(None if row[-1] else theme.S_WARN) if c == 6 else None)

    def _set_spins(self, p, emit: bool = True):
        if p is None:
            return
        for s, val in ((self.spn_yaw, flowcal.wrap_180(p.yaw_deg)), (self.spn_fx, int(round(p.fx))),
                       (self.spn_fy, int(round(p.fy)))):
            s.blockSignals(True)
            s.setValue(val)
            s.blockSignals(False)
        if emit:
            self._do_replay()

    def _spin_params(self) -> FlowParams:
        return FlowParams(float(flowcal.yaw_deg_to_cd(self.spn_yaw.value())), float(self.spn_fx.value()),
                          float(self.spn_fy.value()))

    def _do_replay(self):
        res = self._res
        if res is None or not res.ok or res.data is None:
            return
        p = self._spin_params()
        self._rep_new = flowcal.replay(res.data, p, res.body_from_sensor, res.noise, res.gate)
        self._update_replay_label()
        self.p_time.render_flow(res, self._rep_new, self._ld)

    def _update_replay_label(self):
        res, rn = self._res, self._rep_new
        if res is None or rn is None or res.replay_cur is None:
            self.lbl_replay.setText("")
            return
        a, b = res.replay_cur.stats, rn.stats
        txt = f"創新 RMS X {a.innov_rms[0]:.3f}→{b.innov_rms[0]:.3f}、Y {a.innov_rms[1]:.3f}→{b.innov_rms[1]:.3f} rad/s"
        if np.isfinite(a.vel_rms[0]):
            txt += f";速度誤差 前 {a.vel_rms[0]:.2f}→{b.vel_rms[0]:.2f}、右 {a.vel_rms[1]:.2f}→{b.vel_rms[1]:.2f} m/s"
        self.lbl_replay.setText(txt)

    def _copy_param(self):
        text = self.param_text()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.lbl_status.setText("已複製建議參數")

    def _save_param(self):
        if not self.param_text():
            return
        path, _ = QFileDialog.getSaveFileName(self, "匯出光流校準建議", "flow_calibration.param",
                                              "參數檔 (*.param *.parm);;所有檔案 (*)")
        if path:
            n = self.export_param(path)
            self.lbl_status.setText(f"已匯出 {n} 個參數(寫入飛控前請逐項確認)")
            self.message.emit(f"已匯出光流校準建議:{path}")
