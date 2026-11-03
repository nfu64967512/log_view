"""PID 摘要卡:把 ``core.pid_types.SummaryModel``(``core.pid_summary.build_summary`` 從分析器產物建出)畫成一張 16:9 圖卡。

純 matplotlib(**不 import Qt、不匯入 ``ui.plots`` / ``ui.pid`` / ``ui.crash_card`` / ``pid_advisor``**):GUI 的『摘要』頁(``ui/pid/pages/summary.py`` 的
``PidCardPlot``)與命令列 ``pid card <log> --png <檔>`` 共用。

    render_card(model, fig, sinks=…)                  畫在任何 Figure 上(非 16:9 時置中留邊、字級等比縮放、小字有下限)
    save_card_png(model, path, sinks=…, 1600, 900)    headless 存 PNG(Figure + FigureCanvasAgg,恰好 1600×900)

**卡片上的東西只來自模型與 ``SeriesSink``**,這裡不重算任何指標:

* 數字 = ``SummaryModel.numbers`` 的 ``TracedNumber.text``(每個都帶分析器 JSON 的路徑);檢查清單 / 標題 / 下一步的字句裡的數字只來自它們宣告的數字鍵,
  其他字句(註記、頁尾、圖例、車道名)一律不含數字——``tests/test_pid_card.py`` 逐一追溯畫出的每一段數字;
* 主圖 = ``sinks['rate'].get(('rate', 視窗標籤, 軸))`` 的 ``t`` / ``des`` / ``act``(分析器實際用來算的降採樣陣列)在 ``CardPlot`` 的 ``(t0, t1)`` 這一段;
  沒有序列 → 斜線 +『沒有這個視窗的序列』(不畫看起來像結果的東西);**沒有播放游標**(摘要是靜態的);
* **沒有任何參數名稱或參數值**(模型本身就沒有這種欄位);
* 狀態色永遠配形狀:○✓ 中性(分析器沒旗標 ≠ 健康,所以不用綠色)、● 沒有判定門檻的量測、▲ 注意、■ 明顯問題、— 不適用、✗ 分析失敗。

版面(設計像素,y 向上,1600×900):頁首(結論色條、機型圖示、大標、chip 列:機型 / 韌體 / 結論 / 範圍)、左欄三軸追蹤(RMSE 長條 + 延遲軌)、中欄主圖
(期望 / 實際 / 誤差帶)與迷你事件條(解鎖 / 模式 / 懸停,白框 = 主圖那一段)、右上檢查清單(≤ 6 列,每列一個量測 + 證據連結)、右下『下一步』(≤ 3 項量測動作)、
頁尾(數字來源與 log 檔名)。繪圖原語在 ``ui/card_base.py``(從失事卡複製,不匯入它)。
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import BoxStyle, Circle, FancyBboxPatch, Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator

from core.pid_summary import AXIS_NAME, KIND_TEXT, VERDICT_TEXT, clock_text
from core.pid_types import AXES, STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_OK, STATUS_WARN, AxisRow, CardPlot, Check, SummaryModel

from . import theme
from .card_base import AMBER, BG, FONT_FLOOR_PT, INK, INK2, MUTED, RED, CardBase, rc, tw

__all__ = ["CARD_TEXT_BUDGET", "LANE_COLOR", "NO_SERIES", "render_card", "save_card_png"]

CARD_TEXT_BUDGET = 350          # 畫面文字上限(非空白字元,含刻度;card_base.count_chars)
#: 迷你事件條的車道顏色(== ``ui/pid/pages/events.py`` 的 ``LANE_COLOR`` 同名項;測試固定相等);模式車道 = ``theme.mode_color(模式名)``
LANE_COLOR = {"armed": "#5d7592", "hover": "#b5d6a7"}
LANE_TEXT = {"armed": "解鎖", "mode": "模式", "hover": "懸停"}
NO_SERIES = "沒有這個視窗的序列"
HEADLINE_PT = 28.0
RMSE_BAR = "#77756f"
#: 延遲軌:x 從 LAG_X0 到 LAG_X1 = 0 → ``model.lag_max_ms``(右端留給延遲數字,數字靠右對齊在 x = 310)
LAG_X0, LAG_X1 = 100.0, 225.0
AXIS_Y = (640.0, 470.0, 300.0)                     # 三軸列的中心(roll / pitch / yaw)
CHECK_Y0, CHECK_STEP = 690.0, 64.0
STEP_Y = (222.0, 172.0, 122.0)
LEGEND = (("— 期望", theme.C_REF), ("— 實際", theme.C_EST), ("▒ 誤差", theme.C_ERR))      # 用語同『追蹤』頁(期望 / 實際 / 誤差)
VERDICT_BAR = {STATUS_OK: INK2, STATUS_WARN: AMBER, STATUS_BAD: RED, STATUS_FAIL: RED, STATUS_NA: MUTED}
VERDICT_ICON = {STATUS_OK: ("minor", INK2), STATUS_WARN: ("warn", AMBER), STATUS_BAD: ("square", RED), STATUS_NA: ("dash", MUTED),
                STATUS_FAIL: ("cross", RED)}
#: 檢查列的圖示:ok 是中性的勾(不是綠色、不是『正常』);沒有判定門檻的量測(``judged`` 為假)畫 ●
CHECK_ICON = {STATUS_OK: ("check", INK2), STATUS_WARN: ("warn", AMBER), STATUS_BAD: ("square", RED), STATUS_NA: ("dash", MUTED),
              STATUS_FAIL: ("cross", RED)}
VALUE_COLOR = {STATUS_OK: INK, STATUS_WARN: AMBER, STATUS_BAD: RED, STATUS_NA: MUTED, STATUS_FAIL: RED}


def _inside(locator, lim: tuple[float, float]) -> list[float]:
    """``locator`` 在 ``lim`` 上的刻度,只留範圍內的(含端點)。"""
    lo, hi = sorted((float(lim[0]), float(lim[1])))
    eps = (hi - lo) * 1e-9
    return [float(v) for v in locator.tick_values(lo, hi) if lo - eps <= v <= hi + eps]


def _fw_color(text: str) -> str:
    if "未查證" in text:
        return AMBER
    if "已查證" in text:
        return INK2
    return MUTED


class _PidCard(CardBase):
    """一次 ``render_card`` 的繪圖狀態。``info`` 是回傳給呼叫端(GUI 點擊對應、測試)的『畫了什麼』。"""

    def __init__(self, fig, model: SummaryModel, sinks: Mapping[str, Any] | None):
        super().__init__(fig)
        self.m = model
        self.sinks = sinks if isinstance(sinks, Mapping) else {}
        self.N = {n.key: n for n in model.numbers}
        self.tb = float(model.t_base)
        self.info: dict[str, Any] = {
            "verdict": model.verdict, "headline": model.headline, "checks": [], "numbers": {n.key: n.text for n in model.numbers},
            "next_steps": list(model.next_steps[:3]), "pending": list(model.pending), "plot": None, "hatched": {}, "n_blocks": 0,
            "rect": tuple(self.rect), "rows": [], "lag_max_ms": model.lag_max_ms,
        }

    def draw(self) -> None:
        self.draw_header()
        self.draw_axes()
        self.draw_plot()
        self.draw_strip()
        self.draw_checks()
        self.draw_next()
        self.footer("數字取自分析器 JSON", self.m.source)

    # ---------------------------------------------------------------- 頁首
    def _vehicle_icon(self, cx: float, cy: float, r: float) -> None:
        """機型圖示(中性色):多旋翼 = 機身 + 四個旋翼圓;QuadPlane = 機翼 + 機身 + 四個升力旋翼圓;其他 = —。"""
        kind = self.m.vehicle_kind
        cv, col, z = self.cv, INK2, 7.0
        lw = 2.2 * self.k
        if kind == "copter":
            d = r * 0.62
            pts = [(cx + sx * d * 0.7071, cy + sy * d * 0.7071) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            for x, y in pts:
                cv.add_line(Line2D([cx, x], [cy, y], color=col, lw=lw, solid_capstyle="round", zorder=z))
                cv.add_patch(Circle((x, y), r * 0.3, fc="none", ec=col, lw=lw * 0.8, zorder=z))
            body = Circle((cx, cy), r * 0.22, fc=col, ec=col, zorder=z + 0.1)
            body.set_gid("vehicle_icon:copter")
            cv.add_patch(body)
        elif kind == "quadplane":
            wing = FancyBboxPatch((cx - r, cy + r * 0.05), 2 * r, r * 0.2, boxstyle=BoxStyle("Round", pad=0, rounding_size=r * 0.08),
                                  fc=col, ec=col, zorder=z)
            wing.set_gid("vehicle_icon:quadplane")
            cv.add_patch(wing)
            cv.add_line(Line2D([cx, cx], [cy - r * 0.9, cy + r * 0.75], color=col, lw=lw * 1.3, solid_capstyle="round", zorder=z))
            cv.add_line(Line2D([cx - r * 0.38, cx + r * 0.38], [cy - r * 0.78, cy - r * 0.78], color=col, lw=lw, solid_capstyle="round", zorder=z))
            for sx in (-1, 1):
                x = cx + sx * r * 0.55
                cv.add_line(Line2D([x, x], [cy - r * 0.45, cy + r * 0.62], color=col, lw=lw * 0.8, solid_capstyle="round", zorder=z))
                for y in (cy - r * 0.45, cy + r * 0.62):
                    cv.add_patch(Circle((x, y), r * 0.22, fc="none", ec=col, lw=lw * 0.8, zorder=z))
        else:
            self.icon(cx, cy, "dash", r=r, color=col, gid=f"vehicle_icon:{kind or 'unknown'}")

    def draw_header(self) -> None:
        m = self.m
        v_icon, v_col = VERDICT_ICON.get(m.verdict, ("dash", MUTED))
        chips = [
            dict(s=m.vehicle, fg=INK2, gid="chip:vehicle"),
            dict(s=m.firmware, fg=_fw_color(m.firmware), gid="chip:fw"),
            dict(s=m.verdict_text or VERDICT_TEXT.get(m.verdict, ""), fg=v_col, icon=v_icon, gid="chip:verdict"),
        ]
        x = self.header(VERDICT_BAR.get(m.verdict, MUTED), self._vehicle_icon, m.headline, chips, size=HEADLINE_PT)
        if m.scope:
            self.text(x + 2, 795, m.scope, size=11.5, color=MUTED, gid="scope")

    # ---------------------------------------------------------------- 左欄:三軸追蹤
    def draw_axes(self) -> None:
        m = self.m
        self.panel(30, 64, 300, 684, title="三軸追蹤 RMSE", right="°/s")
        rows = {a.axis: a for a in m.axes}
        rm = [a.rmse_dps for a in m.axes if a.rmse_dps is not None and a.rmse_dps > 0]
        mx = max(rm) if rm else None
        lm = m.lag_max_ms
        for ax_name, y in zip(AXES, AXIS_Y, strict=True):
            a = rows.get(ax_name) or AxisRow(ax_name)
            self.text(50, y + 38, AXIS_NAME[ax_name], size=15, color=INK, weight="bold", gid=f"axis:{ax_name}:name")
            key = f"axis.{ax_name}.rmse"
            if a.rmse_dps is not None and key in self.N:
                self.text(310, y + 38, self.N[key].text, size=15, color=INK, weight="bold", ha="right", gid=f"num:{key}")
                if mx:
                    w = 240.0 * max(0.0, a.rmse_dps) / mx
                    if w > 0.5:
                        self.box(50, y + 6, w, 12, fc=RMSE_BAR, ec="none", r=min(3.0, w / 2.0), z=3, gid=f"rmse_bar:{ax_name}")
            else:
                self.text(310, y + 38, "—", size=15, color=MUTED, weight="bold", ha="right", gid=f"axis:{ax_name}:rmse")
            self.text(50, y - 24, "延遲", size=11, color=MUTED, gid=f"axis:{ax_name}:lag_label")
            if lm is not None:                         # 延遲軌:0 → max_lag(分析器的搜尋範圍),不畫刻度文字
                self.cv.add_line(Line2D([LAG_X0, LAG_X1], [y - 24, y - 24], color=theme.BASELINE, lw=2.0 * self.k, solid_capstyle="round", zorder=3,
                                        gid=f"lag_track:{ax_name}"))
                if a.lag_reliable and a.lag_ms is not None:
                    f = min(1.0, max(0.0, a.lag_ms / lm))
                    dot = Circle((LAG_X0 + (LAG_X1 - LAG_X0) * f, y - 24), 6.0, fc=INK2, ec=INK2, zorder=4)
                    dot.set_gid(f"lag_dot:{ax_name}")
                    self.cv.add_patch(dot)
            lkey = f"axis.{ax_name}.lag"
            if a.lag_ms is not None and lkey in self.N:
                self.text(310, y - 24, f"{self.N[lkey].text} ms", size=12, color=INK, ha="right", gid=f"num:{lkey}")
            else:
                self.text(310, y - 24, "—", size=12, color=MUTED, ha="right", gid=f"axis:{ax_name}:lag")
            if a.lag_note:
                self.text(310, y - 50, a.lag_note, size=10, color=MUTED, ha="right", gid=f"axis:{ax_name}:note")
            if a.kinematic:                            # D2:追蹤頁同一條規則(reliable and near_quarter_period)
                self.text(100, y - 50, "※運動學", size=10, color=AMBER, gid=f"axis:{ax_name}:badge")

    # ---------------------------------------------------------------- 中欄:主圖
    def _series(self, p: CardPlot) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
        """``sinks['rate']`` 裡這個視窗、這個軸的 (t, des, act),只取 ``p.t0 ≤ t ≤ p.t1``;沒有 / 少於 2 點 → None。"""
        sink = self.sinks.get("rate")
        get = getattr(sink, "get", None)
        if not callable(get):
            return None
        got = get(("rate", p.label, p.axis))
        arr = got.get("arrays") if isinstance(got, Mapping) else None
        if not isinstance(arr, Mapping) or not all(k in arr for k in ("t", "des", "act")):
            return None
        t = np.asarray(arr["t"], dtype=float)
        des = np.asarray(arr["des"], dtype=float)
        act = np.asarray(arr["act"], dtype=float)
        if t.ndim != 1 or des.shape != t.shape or act.shape != t.shape:
            return None
        mask = (t >= p.t0) & (t <= p.t1)
        if int(mask.sum()) < 2:
            return None
        return t[mask], des[mask], act[mask]

    def _fit_width(self, t, room: float) -> None:
        """文字寬於 ``room``(設計像素)時:先縮字(不低於字級下限),仍放不下才從尾端截掉加『…』(分析器的視窗標籤一般很短,實際上用不到)。"""
        w = self._px(t)
        if w <= room:
            return
        t.set_fontsize(max(FONT_FLOOR_PT, t.get_fontsize() * room / w))
        s = t.get_text()
        while len(s) > 2 and self._px(t) > room:
            s = s[:-1]
            t.set_text(s + "…")

    def draw_plot(self) -> None:
        p = self.m.plot
        title = self.panel(350, 64, 680, 684, title=p.title if p is not None else KIND_TEXT["rate"], title_gid="plot_title")
        if title is not None:
            self._fit_width(title, 640.0)
        series = self._series(p) if p is not None and not p.note and p.t1 > p.t0 else None
        if series is not None:                         # 圖例與單位只在真的有序列時畫(斜線佔位不需要)
            legend = []
            x = 1010.0
            for s, col in reversed(LEGEND):
                t = self.text(x, 722, s, size=10.5, color=col, ha="right", gid="legend")
                legend.append(t)
                x -= self._px(t) + 14.0
            if title is not None and 370.0 + self._px(title) + 16.0 > x + 14.0:     # 標題太長:圖例移到標題下一行
                for t in legend:
                    t.set_y(698)
            self.text(400, 692, "°/s", size=9.5, color=MUTED, gid="plot_unit")
        ax = self.sub_ax(400, 230, 610, 450)
        if series is None or p is None:
            reason = p.note if p is not None and p.note else NO_SERIES
            self.hatch(ax, reason, 11.0).set_gid("plot:hatch")
            self.info["hatched"]["plot"] = reason
            if p is not None and not p.note:
                self.info["plot"] = {"label": p.label, "axis": p.axis, "t0": p.t0, "t1": p.t1, "n_points": 0}
            return
        t, des, act = series
        xs = t - self.tb
        ax.plot(xs, des, color=theme.C_REF, lw=1.4, zorder=3, gid="series:des")
        ax.plot(xs, act, color=theme.C_EST, lw=1.2, zorder=4, gid="series:act")
        ax.fill_between(xs, des, act, color=theme.C_ERR, alpha=0.25, lw=0, zorder=2, gid="series:err")
        ax.set_xlim(p.t0 - self.tb, p.t1 - self.tb)
        ax.set_ylim(*ax.get_ylim())                    # 固定自動範圍,刻度依它算
        self._style(ax)
        ax.grid(False)
        # 刻度位置先用 MaxNLocator(3) 算,再只留在範圍內的(FixedLocator):範圍外的刻度雖然不畫,文字物件仍在圖上,會被算進文字預算與重疊檢查
        ax.xaxis.set_major_locator(FixedLocator(_inside(MaxNLocator(3, steps=[1, 2, 5, 10], integer=True), ax.get_xlim())))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: clock_text(v, 0.0)))
        ax.yaxis.set_major_locator(FixedLocator(_inside(MaxNLocator(3), ax.get_ylim())))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:g}"))
        self.info["plot"] = {"label": p.label, "axis": p.axis, "t0": p.t0, "t1": p.t1, "n_points": int(t.size)}

    def draw_strip(self) -> None:
        """迷你事件條(整份 log):解鎖 / 模式 / 懸停,白框 = 主圖那一段。沒有範圍或沒有區塊就不畫。"""
        m = self.m
        lanes = [ln for ln in ("armed", "mode", "hover") if any(b.lane == ln for b in m.events)]
        if m.span is None or not lanes or not m.span[1] > m.span[0]:
            return
        n = len(lanes)
        ax = self.sub_ax(400, 100, 610, 80)
        ax.axis("off")
        ax.set_xlim(*m.span)
        ax.set_ylim(0, n)
        min_w = (m.span[1] - m.span[0]) * 0.002
        drawn = 0
        for b in m.events:
            if b.lane not in lanes:
                continue
            yc = n - lanes.index(b.lane) - 0.5
            col = theme.mode_color(b.label) if b.lane == "mode" else LANE_COLOR[b.lane]
            ax.add_patch(Rectangle((b.t0, yc - 0.34), max(b.t1 - b.t0, min_w), 0.68, fc=col, ec="none", zorder=2))
            drawn += 1
        kw = m.key_window
        if kw is not None:
            ax.add_patch(Rectangle((kw[0], 0.03), max(kw[1] - kw[0], min_w * 2), n - 0.06, fc="none", ec=INK, lw=1.5 * self.k, zorder=4,
                                   gid="key_window"))
        for i, ln in enumerate(lanes):
            self.text(392, 100 + 80.0 * (n - i - 0.5) / n, LANE_TEXT[ln], size=9.5, color=MUTED, ha="right", gid=f"lane:{ln}")
        self.text(400, 190, "整份 log", size=9.5, color=MUTED, gid="strip_caption")
        self.info["n_blocks"] = drawn

    # ---------------------------------------------------------------- 右欄:檢查清單、下一步
    def _value_text(self, c: Check, room: float) -> str:
        """值的文字;N/A 的『缺 A、B、C』太長時從尾端整個名稱拿掉(加『…』),不從名稱中間切(切出的半個名稱可能帶不屬於任何名稱的數字)。"""
        v = c.value
        s = "—" if v is None else str(v)
        if not (c.status == STATUS_NA and c.missing and s.startswith("缺 ") and "、" in s):
            return s
        names = s[2:].split("、")
        while len(names) > 1 and tw(s, self.dpt(13)) * 1.08 > room:          # 粗體比估計寬一點
            names = names[:-1]
            s = "缺 " + "、".join(names) + "…"
        return s

    def draw_checks(self) -> None:
        m = self.m
        self.panel(1050, 300, 520, 448, title="檢查")
        for i, c in enumerate(m.checks[:6]):
            y = CHECK_Y0 - CHECK_STEP * i
            kind, col = ("minor", INK2) if (c.status == STATUS_OK and not c.judged) else CHECK_ICON.get(c.status, ("dash", MUTED))
            self.icon(1080, y, kind, r=11, color=col, gid=f"icon:{c.key}:{kind}")
            lab = self.text(1104, y, c.label, size=12.5, color=INK, gid=f"check:{c.key}:label")
            room = 1550.0 - (1104.0 + self._px(lab)) - 16.0
            self.text(1550, y, self._value_text(c, room), size=13, color=VALUE_COLOR.get(c.status, INK), weight="bold", ha="right",
                      gid=f"check:{c.key}:value")
            if c.note:
                self.text(1104, y - 22, c.note, size=10, color=MUTED, gid=f"check:{c.key}:note")
            self.info["checks"].append(c.key)
            self.info["rows"].append({"key": c.key, "bbox": (1060.0, y - 32.0, 1560.0, y + 30.0), "evidence": c.evidence})
        if m.pending:
            self.text(1080, 322, "分析中:" + "、".join(KIND_TEXT.get(k, k) for k in m.pending), size=10.5, color=MUTED, gid="pending")
        elif not m.checks:
            self.text(1080, CHECK_Y0, "沒有可列的檢查", size=12, color=MUTED, gid="checks:none")

    def draw_next(self) -> None:
        self.panel(1050, 64, 520, 220, title="下一步")
        steps = self.m.next_steps[:3]
        for i, s in enumerate(steps):
            y = STEP_Y[i]
            self.icon(1080, y, "minor", r=5, color=INK2)
            self.text(1096, y, s, size=12.5, color=INK, gid=f"next:{i}")
        if not steps:
            self.text(1080, STEP_Y[0], "—", size=12.5, color=MUTED, gid="next:none")


# ================================================================ 對外
def render_card(model: SummaryModel, fig, *, sinks: Mapping[str, Any] | None = None) -> dict:
    """把 ``model`` 畫成摘要卡(覆蓋 ``fig`` 原本的內容;``fig`` 沒有 renderer 時掛上 Agg 畫布)。``sinks``:產物名稱 → ``SeriesSink``
    (``get(key) -> {'arrays', 'meta'} | None``);可以是空的或沒有 ``'rate'``(主圖畫斜線)。

    回傳畫了什麼:``verdict`` / ``headline`` / ``checks``(列的鍵)/ ``numbers``(數字鍵 → 文字)/ ``next_steps`` / ``pending`` /
    ``plot``(``label`` / ``axis`` / ``t0`` / ``t1`` / ``n_points``;沒有主圖 = None)/ ``hatched``(區域 → 原因)/ ``n_blocks``(迷你事件條的區塊數)/
    ``rect``(卡片在圖面上的位置,figure 分數 ``(x0, y0, w, h)``)/ ``rows``(檢查列:``key``、``bbox`` = 設計像素 ``(x0, y0, x1, y1)``、``evidence``)/
    ``lag_max_ms``(延遲軌的滿刻度)。"""
    fig.clf()
    with matplotlib.rc_context(rc()):
        card = _PidCard(fig, model, sinks)
        card.draw()
    return card.info


def save_card_png(model: SummaryModel, path: str, *, sinks: Mapping[str, Any] | None = None, width_px: int = 1600, height_px: int = 900) -> str:
    """headless 存 PNG(Figure + FigureCanvasAgg,不需要 Qt;恰好 ``width_px`` × ``height_px``,不裁邊)。上層目錄不存在就建立。回傳 ``path``。
    ``format="png"`` 寫死:不論副檔名都只寫 PNG 位元組,matplotlib 也不會改檔名(沒有副檔名時它會自己補 ``.png``),所以回傳的 ``path`` 就是磁碟上的檔案。"""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    dpi = 100
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig = Figure(figsize=(width_px / dpi, height_px / dpi), dpi=dpi)
    FigureCanvasAgg(fig)
    render_card(model, fig, sinks=sinks)
    fig.savefig(path, dpi=dpi, facecolor=BG, format="png")
    return path

