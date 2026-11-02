"""「Yaw」頁:yaw 串級(角度外環 + 速率內環)的擺動診斷,三張疊圖(``YawPlot``)——

1. yaw 誤差(實際 − 期望，與追蹤頁同號)與 0.08–1.5 Hz 帶通誤差,標出偵測到的擺動週期;
2. 誤差自相關:第一個負谷與其後的第一個正峰,ζ 讀數(本窗與合併);
3. 串級模型 vs 實測:f_n 與 ζ 的啞鈴、飛手桿脈衝的內環頻寬 ω_r 點(與模型的 ω_r 對照)、模型敏感度格。

數字全部取自 ``yaw`` 產物與 sink(``ringing`` / ``cascade`` / ``pooled`` / ``stick_pulses``)。**證據不足的子圖畫斜線並寫原因,不畫成結果**:

* 週期數 < 6(自相關阻尼本窗不可採信)、沒有 ANG(整頁佔位,原因取自分析器的 ``error``)、桿脈衝 0 次、視窗太短被略過;
* 多旋翼的串級比對不適用(沒有單一頻率的擺動,或偏航權限 k 不可採信)→ f_n / ζ 啞鈴與**敏感度格**灰階 + 斜線 + 原因(分析器的 ``not_applicable_reason``)——敏感度格是用不可採信的 k 算出來的,不是結果;
* 多旋翼整頁標『初步』;視窗內有桿脈衝又偵測到單一頻率時加警告:脈衝激出的暫態與持續振鈴在這份分析裡分不開(log 124 飛行 2 的擺動旗標只有 2 次空中桿脈衝可依據)。
"""
from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout

from ... import theme
from ..charts import YawPlot, YawView, figure_texts
from ..style import chip
from .evidence import PRELIM, EvidencePage, ground_chip, ground_tail_span

PRELIM_TIP_DEFAULT = "串級模型只在 QuadPlane 實機與合成資料上驗證;在多旋翼上的有效性未驗證,結論標初步。"


def window_pulses(sp: dict[str, Any] | None, t0: float, t1: float) -> tuple[dict[str, Any], ...]:
    """頂層 ``stick_pulses.events`` 中發生在視窗 ``[t0, t1]`` 內的脈衝(只是依 ``t_on_s`` 篩選,不重算)。"""
    if not sp:
        return ()
    return tuple(e for e in sp.get("events", ()) if t0 <= float(e["t_on_s"]) <= t1)


def pulse_reason(sp: dict[str, Any] | None, n_in_window: int) -> str:
    """視窗內沒有桿脈衝的原因:沒有 RCIN → 沒有桿量資料;整份都沒有 → 分析器自己的 ``reason``;別的視窗有 → 說明。"""
    if sp is None:
        return "這份 log 沒有 yaw 桿(RCIN)資料"
    if not sp.get("n_events"):
        return str(sp.get("reason", "沒有 yaw 桿脈衝"))
    return f"這個視窗內沒有脈衝(全部視窗共 {sp['n_events']} 次,在別的視窗)"


def pulse_transient(w: dict[str, Any], pulses: tuple[dict[str, Any], ...], prelim) -> bool:
    """多旋翼視窗內有桿脈衝、又偵測到單一頻率 → 這個『擺動』可能只是脈衝激出的暫態(這份分析裡分不開，所以是警告不是量測)。"""
    return bool(prelim and not w.get("skipped") and pulses and w["ringing"].get("single_tone"))


def yaw_view(w: dict[str, Any], data: dict[str, Any], sink, t_base: float) -> YawView:
    """一個 yaw 視窗 dict + 頂層產物 + sink → ``YawView``(只挑欄位、篩選事件,不算數字)。"""
    label = w["label"]
    if w.get("skipped"):
        return YawView(label, float(w["t0"]), float(w["t1"]), t_base, None, None, {}, {}, {}, (), None, "", skipped=str(w["skipped"]))
    sp = data.get("stick_pulses")
    pulses = window_pulses(sp, float(w["t0"]), float(w["t1"]))
    err = sink.get(("yaw", label)) if sink is not None else None
    acf = sink.get(("yaw_acf", label)) if sink is not None else None
    return YawView(label, float(w["t0"]), float(w["t1"]), t_base, None if err is None else err["arrays"], None if acf is None else acf["arrays"],
                   w["ringing"], w["cascade"], data.get("pooled") or {}, pulses, sp, pulse_reason(sp, len(pulses)),
                   float((data.get("constants") or {}).get("min_cycles", 6.0)), bool(data.get("preliminary")),
                   transient=pulse_transient(w, pulses, data.get("preliminary")))


class YawPage(EvidencePage):
    kind = "yaw"
    MSG_NO_LOG = "載入 log 後,切到這個分頁顯示 Yaw"

    def _build_body(self, lay: QVBoxLayout) -> None:
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(self.cmb_window)
        top.addWidget(self.chip_host, 1)
        lay.addLayout(top)
        self.plot = YawPlot()
        lay.addWidget(self.plot, 1)
        self.cmb_window.currentIndexChanged.connect(self._render)
        self.view: YawView | None = None

    def figures(self):
        return [self.plot]

    def _drop_refs(self) -> None:
        super()._drop_refs()
        self.view = None

    def _show(self, ev, session, profile, seg, follow) -> None:
        idx = self.match_window(*follow) if follow is not None else None
        first_ok = next((i for i, w in enumerate(self.windows) if not w.get("skipped")), 0)
        self._fill_windows([self.window_label(i) + ("(略過)" if w.get("skipped") else "") for i, w in enumerate(self.windows)], idx if idx is not None else first_ok)
        warn: list[str] = []
        if self.data.get("preliminary"):
            warn.append(PRELIM)
        for w in self.windows:
            if not w.get("skipped") and w["ringing"].get("single_tone"):
                r = w["ringing"]
                warn.append(f"{w['label']}:分析器旗標『擺動』 {float(r['f_hz']):.3f} Hz，佔帶內功率 {float(r['band_power_frac']) * 100:.0f}%")
            if w.get("window_note"):
                warn.append(f"{w['label']}:{w['window_note']}")
        self.set_page_state(warn + self.range_warns())
        self._render()

    def _render(self, *_a) -> None:
        if self.data is None or not self.windows:
            return
        w = self.windows[self.window_index()]
        s = self.session
        v = self.view = yaw_view(w, self.data, self.evidence.sink, s.t_base)
        self.plot.show_view(v)
        chips = list(self.range_chips(w))
        prelim = self.data.get("preliminary")
        if prelim:
            chips.append(chip(PRELIM, theme.S_WARN, chr(10).join(prelim.get("notes", ())) or PRELIM_TIP_DEFAULT))
        if v.transient:
            n = len(v.pulses)
            chips.append(chip(f"▲ 擺動可能來自 {n} 次桿脈衝", theme.S_WARN,
                              f"這個視窗內有 {n} 次飛手 yaw 桿脈衝,並偵測到單一頻率的擺動:脈衝激出的暫態與持續振鈴在這份分析裡分不開,"
                              "『單一頻率』、ζ 與『模型說得通』都只能當線索,不能當持續振鈴的證據。"))
        g = ground_chip(w.get("window_note"), ground_tail_span(float(w["t0"]), float(w["t1"]), self.seg))
        if g is not None:
            chips.append(g)
        self.set_chips(chips)

    def set_time(self, t) -> None:
        self.plot.set_time(t)

    def texts(self) -> list[str]:
        if self.stack.currentIndex() == 0:
            return super().texts()
        return super().texts() + figure_texts(self.plot.fig)
