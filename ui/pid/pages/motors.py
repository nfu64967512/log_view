"""「馬達」頁:懸停時各馬達的持續補償。

左:俯視機架圖(``FramePlot``):圓盤 = 馬達,顏色 = 平均輸出比例(``mean_frac``)偏離全部馬達平均的程度(沒有 PWM 範圍時退用 ``mean_us``);箭頭 = 前後 / 左右 / 旋向不平衡
(分析器的 ``imbalance_us``，指向輸出較高的一側,長度 ∝ µs)。quad X 與 hexa X(及 +)的幾何取自 ``core.vehicle.FRAMES`` 已查證的框架(Hero 的 QuadPlane 輸出沒有 ``geometry`` 區塊，用 ``Q_FRAME_*`` = 1/1 的 quad X)。
右:各馬達輸出範圍(最小–最大與平均)、I 項均值(roll / pitch / yaw)、油門 ThO vs 懸停 ThH。

**未知框架**(Octa / Y6 / Tri / H / V…、傾轉、尾座):沒有查證的幾何 → 不畫機架圖(斜線佔位),只有逐馬達的長條與『幾何未查證』chip,不畫不平衡箭頭。
視窗含落地 / 地面段(log 124 飛行 2 的『飛行區段』):警告 chip(原文 = 分析器的 ``rate.tail_note``)——馬達輸出的最小 / 最大值被落地暫態拉開。
指定區間(『重新分析』的自訂範圍)沒有被空中區間涵蓋:琥珀色『指定區間(未驗證在空中)』chip——停在地上的區間是怠速的 1000 µs 與 +0 µs 的箭頭，看起來像完美平衡，其實是沒有飛。
分頁標籤:幾何未查證 / 落地段 / 指定區間未驗證 → ▲，否則是中性的『已分析』——馬達頁只量不對稱、不判定原因，所以不寫『正常』。
"""
from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from core.vehicle import frame_geometry

from ... import theme
from ..charts import FramePlot, FrameView, MotorBarsPlot, MotorBarsView, TermsPlot, figure_texts
from ..style import chip
from .evidence import EvidencePage, ground_chip, ground_tail_span

UNVERIFIED = "幾何未查證"
UNVERIFIED_TIP = "這個框架的馬達幾何沒有查證(只有 quad / hexa 的 + 與 X)：只給逐顆輸出，不畫機架圖、不算前後左右與旋向差異。"


def frame_geometry_of(data: dict[str, Any]) -> tuple[str, tuple[tuple[int, float, str], ...]] | None:
    """balance 產物 → ``(框架名稱, ((馬達編號, 角度, 旋向), …))``；幾何未查證回 None。
    非 Quad X 的輸出有 ``geometry`` 區塊；QuadPlane 的 Quad X 輸出（Hero 黃金）沒有它，用 ``frame.quad_x`` ＋ ``core.vehicle.FRAMES[(1, 1)]``。"""
    geo = data.get("geometry")
    if geo is not None:
        if not geo.get("verified"):
            return None
        motors = tuple((int(k), float(v["angle_deg"]), str(v["direction"])) for k, v in sorted(geo["motors"].items(), key=lambda kv: int(kv[0])))
        return str(geo["name"]), motors
    fr = data.get("frame") or {}
    if fr.get("quad_x"):
        g = frame_geometry(1, 1)
        if g is not None:
            return g.name, tuple((m.number, m.angle_deg, m.direction) for m in sorted(g.motors, key=lambda m: m.number))
    return None


def motor_basis(motors: dict[int, dict[str, float]], numbers) -> tuple[str, dict[int, float]]:
    """色階的依據:這些馬達都有 ``mean_frac`` → ``('%', 輸出比例 × 100)``，否則 ``('µs', mean_us)``。只是挑欄位與換單位,不算新指標。"""
    if numbers and all(m in motors and motors[m].get("mean_frac") is not None for m in numbers):
        return "%", {m: float(motors[m]["mean_frac"]) * 100.0 for m in numbers}
    return "µs", {m: float(motors[m]["mean_us"]) for m in numbers if m in motors}


def default_window_index(windows: list[dict[str, Any]]) -> int:
    """預設視窗:最長的 steady_hover(沒有就第一個)——懸停的持續補償看那裡最有意義。"""
    best, best_d = 0, -1.0
    for i, w in enumerate(windows):
        if w.get("label") == "steady_hover" and float(w.get("duration_s", 0.0)) > best_d:
            best, best_d = i, float(w.get("duration_s", 0.0))
    return best


class MotorsPage(EvidencePage):
    kind = "balance"
    MSG_NO_LOG = "載入 log 後,切到這個分頁顯示馬達"

    def _build_body(self, lay: QVBoxLayout) -> None:
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(self.cmb_window)
        top.addWidget(self.chip_host, 1)
        lay.addLayout(top)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.frame_plot = FramePlot()
        row.addWidget(self.frame_plot, 5)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.bars = MotorBarsPlot()
        self.terms = TermsPlot()
        col.addWidget(self.bars, 3)
        col.addWidget(self.terms, 2)
        host = QWidget()
        host.setLayout(col)
        host.setMinimumWidth(330)
        row.addWidget(host, 4)
        lay.addLayout(row, 1)
        self.cmb_window.currentIndexChanged.connect(self._render)
        self.geometry: tuple[str, tuple[tuple[int, float, str], ...]] | None = None

    def figures(self):
        return [self.frame_plot, self.bars, self.terms]

    def _drop_refs(self) -> None:
        super()._drop_refs()
        self.geometry = None

    def _show(self, ev, session, profile, seg, follow) -> None:
        self.geometry = frame_geometry_of(self.data)
        idx = self.match_window(*follow) if follow is not None else None
        self._fill_windows([self.window_label(i) for i in range(len(self.windows))], idx if idx is not None else default_window_index(self.windows))
        warn: list[str] = []
        if self.geometry is None:
            warn.append(UNVERIFIED)
        for i, n in sorted(ev.notes.items()):
            warn.append(f"{self.windows[i]['label']}:{n}")
        self.set_page_state(warn + self.range_warns())
        self._render()

    def _render(self, *_a) -> None:
        if self.data is None or not self.windows:
            return
        i = self.window_index()
        w = self.windows[i]
        motors = {int(k): v for k, v in w["motors"].items()}
        geom = self.geometry
        numbers = [m for m, _a, _d in geom[1]] if geom is not None else sorted(motors)
        unit, basis = motor_basis(motors, [m for m in numbers if m in motors])
        if geom is None:
            self.frame_plot.show_unverified(f"{UNVERIFIED}\n只有逐顆輸出")
        else:
            imb = w.get("imbalance_us")
            self.frame_plot.show_frame(FrameView(geom[0], geom[1], basis, unit, {m: f"{motors[m]['mean_us']:.0f}" for m in motors},
                                                 None if imb is None else {k: imb.get(k) for k in ("front_minus_rear", "right_minus_left", "ccw_minus_cw")}))
        mean = sum(basis.values()) / len(basis) if basis else 0.0
        devs = {m: v - mean for m, v in basis.items()}
        vmax = max([abs(d) for d in devs.values()] + [1e-9])
        rows = tuple((m, float(motors[m]["mean_us"]), float(motors[m]["min_us"]), float(motors[m]["max_us"]), devs.get(m, 0.0)) for m in sorted(motors))
        self.bars.show_motors(MotorBarsView(rows, vmax))
        terms = w.get("terms") or {}
        tho = next((float(v) for k, v in terms.items() if k.endswith("_tho_mean")), None)
        thh = next((float(v) for k, v in terms.items() if k.endswith("_thh_mean")), None)
        self.terms.show_terms({ax: terms.get(f"{ax}_I_mean") for ax in ("roll", "pitch", "yaw")}, tho, thh)
        chips = []
        if geom is not None:
            chips.append(chip(geom[0], None, "框架(分析器的 geometry / FRAMES 已查證的馬達幾何)"))
        else:
            chips.append(chip("▲ " + UNVERIFIED, theme.S_WARN, UNVERIFIED_TIP))
        chips += self.range_chips(w)
        g = ground_chip(self.evidence.notes.get(i), ground_tail_span(float(w["t0"]), float(w["t1"]), self.seg) if i in self.evidence.notes else None)
        if g is not None:
            chips.append(g)
        self.set_chips(chips)

    def disc_count(self) -> int:
        return len(self.frame_plot.discs)

    def texts(self) -> list[str]:
        if self.stack.currentIndex() == 0:
            return super().texts()
        out = super().texts()
        for f in self.figures():
            out += figure_texts(f.fig)
        return out
