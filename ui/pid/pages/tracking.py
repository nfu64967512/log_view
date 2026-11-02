"""「追蹤」頁:rate 內迴圈的期望對實際。

左:``PidTrackingPlot``(沿用引擎 A 的追蹤圖——期望藍 / 實際橘 / 誤差洋紅;餵 ``SeriesSink`` 的降採樣陣列);上方:軸分段〔Roll | Pitch | Yaw〕、視窗下拉、chip 列。
右:頻帶 RMS 分組長條(實際 / 期望 / 誤差 × 5 個頻帶)、PID 各項長條(P / I / D / FF RMS、I 均值標記、LIMIT %)、四個指標磚(RMSE、延遲、LIMIT %、I 均值)。

數字全部來自 ``rate`` 產物(``tracking`` / ``lag`` / ``bands`` / ``pid``)與 sink;這裡只重排,不算任何指標。誠實標示:

* 延遲只在 ``lag.reliable`` 時當數字;``near_quarter_period``(約 1/4 週期)加『※運動學』徽章(目標由角度外環算出時,這個延遲是運動學造成的,不是內環延遲);
* 視窗含落地 / 地面段(log 124 飛行 2 約 6 s 的翻覆,roll / pitch RMSE 因此膨脹約 6 倍):警告 chip(原文放 tooltip)+ 圖上落地段斜線;
* 多旋翼:『初步』chip(沒有真實的多旋翼階躍測試)；
* 指定區間(『重新分析』的自訂範圍)沒有被空中區間涵蓋:琥珀色『指定區間(未驗證在空中)』chip。

分頁標籤的狀態符號:有上述任一項警告 → ▲，否則是中性的『已分析』——追蹤頁沒有判定門檻，所以不寫『正常』。
"""
from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from core.pid_types import AXES

from ... import theme
from ..charts import BandBarsPlot, PidTrackingPlot, TermBarsPlot, figure_texts
from ..style import chip
from .evidence import PRELIM, EvidencePage, MetricTile, ground_chip, ground_tail_span

AXIS_NAME = {"roll": "Roll", "pitch": "Pitch", "yaw": "Yaw"}
#: I 項平均小於這個值(輸出量，無單位)時不寫『持續補償』——+0.001 沒有在補償任何東西。這是顯示用的下限，不是分析器的判定門檻
I_MEAN_NEGLIGIBLE = 0.02
PRELIM_TIP = "多旋翼的 rate 追蹤:數值核心與 QuadPlane 相同、在真實 hexa 資料上量過，但沒有真實的多旋翼階躍 / doublet 測試(只有連續飛行資料)，結論標初步。"
KINEMATIC = "※運動學"
KINEMATIC_TIP = "延遲約等於期望主頻週期的 1/4:期望由角度外環從姿態誤差算出時,這是運動學造成的相位差,不是內迴圈延遲(yaw 要看內迴圈請看 Yaw 頁)。"


def lag_text(lag: dict[str, Any]) -> tuple[str, str, bool, str]:
    """延遲磚的內容 ``(數字, 補充, 是否變暗, 提示)``:只有 ``reliable`` 才給數字;不可採信的寫原因(取自分析器的欄位),不給數字。"""
    s = lag.get("lag_s")
    if s is None:
        return "—", "期望太小，不估", True, str(lag.get("reason", ""))
    if lag.get("reliable"):
        return f"{s * 1000:.0f} ms", "實際落後期望", False, str(lag.get("method", ""))
    why = "在搜尋邊界" if lag.get("at_search_edge") else f"相關 {lag.get('corr_at_lag', float('nan')):.2f} 太低"
    return "—", f"不可採信:{why}", True, f"互相關峰值落在 {s * 1000:.0f} ms,但{why},不當結論"


class TrackingPage(EvidencePage):
    kind = "rate"
    MSG_NO_LOG = "載入 log 後,切到這個分頁顯示追蹤"

    seekRequested = pyqtSignal(float)            # 點追蹤圖 → 播放頭(絕對 log 秒)

    def _build_body(self, lay: QVBoxLayout) -> None:
        top = QHBoxLayout()
        top.setSpacing(8)
        self.axis_group = QButtonGroup(self)
        self.axis_group.setExclusive(True)
        self.axis_buttons: dict[str, QPushButton] = {}
        seg = QHBoxLayout()
        seg.setSpacing(0)
        for ax in AXES:
            b = QPushButton(AXIS_NAME[ax])
            b.setCheckable(True)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet(f"QPushButton{{padding:4px 14px;border:1px solid {theme.BORDER};background:{theme.PANEL};color:{theme.INK_2};}}"
                            f"QPushButton:checked{{background:{theme.C_REF};color:{theme.INK};border-color:{theme.C_REF};font-weight:600;}}")
            self.axis_group.addButton(b)
            self.axis_buttons[ax] = b
            seg.addWidget(b)
        self.axis_buttons["roll"].setChecked(True)
        top.addLayout(seg)
        top.addWidget(self.cmb_window)
        top.addWidget(self.chip_host, 1)
        lay.addLayout(top)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.plot = PidTrackingPlot()
        self.plot.seeked.connect(self.seekRequested)
        row.addWidget(self.plot, 5)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.bands = BandBarsPlot()
        self.terms = TermBarsPlot()
        col.addWidget(self.bands, 3)
        col.addWidget(self.terms, 3)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.tile_rmse = MetricTile("RMSE")
        self.tile_lag = MetricTile("延遲")
        self.tile_limit = MetricTile("LIMIT")
        self.tile_imean = MetricTile("I 均值")
        for i, t in enumerate((self.tile_rmse, self.tile_lag, self.tile_limit, self.tile_imean)):
            grid.addWidget(t, i // 2, i % 2)
        col.addLayout(grid)
        host = QWidget()
        host.setLayout(col)
        host.setMinimumWidth(330)
        host.setMaximumWidth(460)
        row.addWidget(host, 2)
        lay.addLayout(row, 1)
        self.cmb_window.currentIndexChanged.connect(self._render)
        self.axis_group.buttonToggled.connect(lambda _b, on: self._render() if on else None)

    def figures(self):
        return [self.plot, self.bands, self.terms]

    # ---------------- 結果 ----------------
    def axis(self) -> str:
        return next(a for a, b in self.axis_buttons.items() if b.isChecked())

    def select_axis(self, axis: str) -> None:
        self.axis_buttons[axis].setChecked(True)

    def _show(self, ev, session, profile, seg, follow) -> None:
        idx = self.match_window(*follow) if follow is not None else None
        self._fill_windows([self.window_label(i) for i in range(len(self.windows))], idx or 0)
        warn: list[str] = []
        if ev.level == "prelim":
            warn.append(PRELIM)
        for w in self.windows:
            if w.get("window_note"):
                warn.append(f"{w['label']}:{w['window_note']}")
        self.set_page_state(warn + self.range_warns())
        self._render()

    def _render(self, *_a) -> None:
        if self.data is None or not self.windows:
            return
        ev, s = self.evidence, self.session
        w = self.windows[self.window_index()]
        axis = self.axis()
        a = w["axes"][axis]
        tr, lag, pid = a["tracking"], a["lag"], a.get("pid")
        item = ev.sink.get(("rate", w["label"], axis)) if ev.sink is not None else None
        span = ground_tail_span(float(w["t0"]), float(w["t1"]), self.seg)
        if item is None:
            self.plot.show_placeholder("沒有這個視窗的序列")
        else:
            arr = item["arrays"]
            self.plot.show_series(axis, arr["t"], arr["des"], arr["act"], (w.get("sampling") or {}).get("rate_hz"), s.t_base, rmse=tr.get("rmse"),
                                  tail=None if span is None else (span[0], span[1]))
        bd = a["bands"]
        self.bands.show_bands(bd["edges_hz"], bd["actual"], bd["target"], bd["error"])
        self.terms.show_terms(pid)
        rmse = tr.get("rmse")
        self.tile_rmse.set_value("—" if rmse is None else f"{rmse:.2f}", "°/s", "期望與實際的均方根誤差(分析器 tracking.rmse)", dim=rmse is None)
        val, sub, dim, tip = lag_text(lag)
        kin = bool(lag.get("reliable") and lag.get("near_quarter_period"))
        self.tile_lag.set_value(val, sub, (KINEMATIC_TIP if kin else tip), dim=dim, badge=KINEMATIC if kin else "")
        limit = None if not pid or pid.get("limit_frac") is None else float(pid["limit_frac"]) * 100.0
        self.tile_limit.set_value("—" if limit is None else f"{limit:.1f}%", "輸出受限", "PID 輸出旗標 LIMIT 的時間佔比(分析器 pid.limit_frac)", dim=limit is None)
        im = None if not pid or pid.get("I_mean") is None else float(pid["I_mean"])
        comp = im is not None and abs(im) >= I_MEAN_NEGLIGIBLE
        self.tile_imean.set_value("—" if im is None else f"{im:+.3f}", "持續補償" if comp else "", "I 項平均(持續偏離 0 = 靠 I 項在補償機構 / 重心問題)", dim=im is None)
        chips = list(self.range_chips(w))
        if self.evidence.level == "prelim":
            chips.append(chip(PRELIM, theme.S_WARN, PRELIM_TIP))
        g = ground_chip(w.get("window_note"), span)
        if g is not None:
            chips.append(g)
        self.set_chips(chips)

    # ---------------- 游標 / 文字 ----------------
    def set_time(self, t) -> None:
        self.plot.set_time(t)

    def texts(self) -> list[str]:
        if self.stack.currentIndex() == 0:
            return super().texts()
        out = super().texts() + [b.text() for b in self.axis_buttons.values()]
        for t in (self.tile_rmse, self.tile_lag, self.tile_limit, self.tile_imean):
            out += t.texts()
        for f in self.figures():
            out += figure_texts(f.fig)
        return out
