"""「盤點」頁:這份 log 能做哪些分析、缺什麼。

* 12 個能力磚(✓ 訊息齊全 / ▲ 缺哪些訊息 / — 此機型不適用),磚的 id 是 ``pid_advisor.api.ANALYSIS_ID`` 的穩定 id，所以 QuadPlane 與多旋翼的標籤不同也找得到同一塊。
  **磚只說『這份 log 的訊息夠不夠』，不說『這個工具會做這個分析』**：沒有對應分析的磚(振動、垂直、水平、轉換、電池、EKF 估測)寫『此工具尚無分析』(空心 ○);
  訊息齊全、但追蹤 / 馬達頁的證據判定沒有可分析的飛行(例:從未解鎖的 log)時，那幾塊改寫『訊息齊全，但沒有可分析的飛行』(``CapTile.set_evidence``)；
* 訊息速率長條圖(Hz，對數橫軸):各分析用到的訊息在這份 log 的平均速率，取樣率不夠的長條轉琥珀色，並畫出該分析所需的速率線；
* log 自己的 FMTU 宣告的單位 chip(有單位註記的欄位——單位依韌體而定——標成琥珀色，滑鼠停留看說明)。

數字全部來自 ``api.run_inventory`` 的 dict(背景工作 ``ui.pid.worker`` 重排成 ``InventoryModel``)，這裡只畫。
"""
from __future__ import annotations

import re

from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_OK, STATUS_WARN
from core.vehicle import VehicleProfile

from ... import theme
from ...plots import PlotWidget, _style_axes
from ..session import CoreStage, InventoryModel, RateRow, Tile
from ..style import STATE_COLOR, STATE_GLYPH, STATUS_DONE, FlowLayout, chip, gui_text, rgba

#: 能力磚的短名稱(id → 名稱)。順序不在這裡決定：磚依盤點產物的順序排。
TILE_NAME = {"events": "事件切段", "rate": "Rate 追蹤", "pid": "PID 各項", "attitude": "姿態", "vertical": "垂直", "horizontal": "水平",
             "vibration": "振動", "spectrum": "陀螺頻譜", "motors": "馬達輸出", "battery": "電池", "transition": "轉換", "estimator": "EKF 估測"}
TILE_COLS = 4
#: 這個工具**沒有**對應分析的磚(訊息齊全也只是『資料在那裡』)。其餘:events → 事件頁、rate / pid → 追蹤頁、motors → 馬達頁、attitude / spectrum → 調參頁(引擎 A)
NO_ANALYSIS = frozenset({"vibration", "vertical", "horizontal", "transition", "battery", "estimator"})
#: 證據頁的判定會影響哪幾塊磚:追蹤頁(rate 分析)→ rate、pid；馬達頁(balance 分析)→ motors
EVIDENCE_TILES = {"rate": ("rate", "pid"), "balance": ("motors",)}
TEXT_PRESENT, TEXT_NO_ANALYSIS, TEXT_NO_FLIGHT = "訊息齊全", "此工具尚無分析", "訊息齊全，但沒有可分析的飛行"
GLYPH_NO_ANALYSIS = "○"

#: 各分析需要的最低取樣率(Hz)；沒有列的分析不依賴取樣率。來源是引擎 A 的門檻(``tests/test_pid_tab_ui.py`` 對照常數，不會悄悄漂移):
#: rate / pid——Nyquist ≥ 25 Hz 才看得到常見的 5–20 Hz PID 震盪(``ui.tuning.LOW_RATE_NYQ`` × 2);
#: attitude——角度層的步階判讀 ≥ 20 Hz(``core.tuning.STEP_RULE_MIN_HZ_ANG``)。
NEED_HZ = {"rate": 50.0, "pid": 50.0, "attitude": 20.0}
NEED_TEXT = {50.0: "rate／PID 至少 50 Hz(看得到 5–20 Hz 震盪)", 20.0: "姿態至少 20 Hz(角度層步階)"}
#: 只被『事件切段』用到的訊息(MODE / ARM / STAT / EV…)是事件驅動，沒有取樣率可言:不畫在速率圖
_EVENT_ONLY = ("events",)
FS_TOL = 0.95            # 取樣率至少約 need(容許 5 % 計時誤差;同 core.tuning._fs_ok)
HZ_LO, HZ_HI = 0.005, 4000.0


def _short_missing(missing: tuple[str, ...], limit: int = 3) -> str:
    names: list[str] = []
    for m in missing:
        mm = re.match(r"[A-Za-z0-9_]+", m)
        n = mm.group(0) if mm else m
        if n not in names:
            names.append(n)
    return "、".join(names[:limit]) + ("…" if len(names) > limit else "")


def need_hz(row: RateRow) -> float | None:
    """這種訊息被用到的分析中，最嚴格的取樣率需求(Hz)；沒有需求回 None。"""
    vals = [NEED_HZ[a] for a in row.needed_by if a in NEED_HZ]
    return max(vals) if vals else None


def is_low(row: RateRow) -> bool:
    n = need_hz(row)
    return bool(row.present and n is not None and row.rate_hz is not None and row.rate_hz < n * FS_TOL)      # 容許 5 % 計時誤差(同 core.tuning._fs_ok)


def chart_rows(model: InventoryModel) -> list[RateRow]:
    """速率圖要畫的列(去掉只被事件切段用到的事件訊息)；已依『有資料在前、速率大到小』排序。"""
    return [r for r in model.rates if tuple(r.needed_by) != _EVENT_ONLY]


class CapTile(QFrame):
    """一個能力磚:形狀符號 + 名稱 + 一行狀態。文字只說『訊息齊全』(資料在那裡)，不說『可做』(這個工具不一定有對應的分析)。"""

    def __init__(self, tile: Tile, parent=None):
        super().__init__(parent)
        self.tile = tile
        self.setObjectName("CapTile")
        state = {"ok": STATUS_OK, "missing": STATUS_WARN, "na": STATUS_NA}[tile.status]
        self.state = state
        self.no_analysis = tile.status == "ok" and tile.id in NO_ANALYSIS
        self.setStyleSheet("QFrame#CapTile QLabel{background:transparent;}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(8)
        self.lbl_glyph = QLabel("")
        self.lbl_glyph.setFixedWidth(26)
        self.lbl_glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.lbl_glyph)
        col2 = QVBoxLayout()
        col2.setSpacing(0)
        self.lbl_name = QLabel(TILE_NAME.get(tile.id, tile.label))
        self.lbl_state = QLabel("")
        col2.addWidget(self.lbl_name)
        col2.addWidget(self.lbl_state)
        lay.addLayout(col2, 1)
        self.setMinimumHeight(52)
        self.override: str | None = None             # 證據頁判定『沒有可分析的飛行』時的原因(None = 沒有覆寫)
        self._apply()

    def _style(self, glyph: str, col: str, fill: float, name_col: str, text: str, text_col: str, tip_lines: list[str]) -> None:
        self.setStyleSheet(f"QFrame#CapTile{{background:{rgba(col, fill)};border:1px solid {rgba(col, 0.55)};border-radius:8px;}}"
                           f"QFrame#CapTile QLabel{{background:transparent;}}")
        self.lbl_glyph.setText(glyph)
        self.lbl_glyph.setStyleSheet(f"color:{col};font-size:17pt;font-weight:700;")
        self.lbl_name.setStyleSheet(f"color:{name_col};font-size:10pt;font-weight:600;")
        self.lbl_state.setText(text)
        self.lbl_state.setStyleSheet(f"color:{text_col};font-size:8.5pt;")
        self.setToolTip(chr(10).join(tip_lines))

    def _apply(self) -> None:
        tile, state = self.tile, self.state
        col = STATE_COLOR[state]
        tip = [tile.label]
        if tile.status == "missing":
            self._style(STATE_GLYPH[state], col, 0.10, theme.INK, f"缺 {_short_missing(tile.missing)}", col, tip + ["▲ 缺：" + "；".join(tile.missing)])
        elif tile.status == "na":
            self._style(STATE_GLYPH[state], col, 0.0, theme.MUTED, "此機型不適用", theme.MUTED, tip + ["— 不適用"] + ([tile.note] if tile.note else []))
        elif self.override is not None:
            self._style(STATE_GLYPH[STATUS_NA], theme.MUTED, 0.0, theme.MUTED, TEXT_NO_FLIGHT, theme.MUTED, tip + ["訊息齊全，但對應的分頁沒有可分析的飛行：" + self.override])
        elif self.no_analysis:
            self._style(GLYPH_NO_ANALYSIS, theme.MUTED, 0.0, theme.INK_2, TEXT_NO_ANALYSIS, theme.MUTED, tip + ["訊息齊全，但這個工具沒有對應的分析（只盤點資料在不在）"] + ([tile.note] if tile.note else []))
        else:
            self._style(STATE_GLYPH[state], col, 0.10, theme.INK, TEXT_PRESENT, theme.MUTED, tip + ["✓ 這份 log 的訊息齊全（是否有可分析的飛行，看對應分頁）"] + ([tile.note] if tile.note else []))

    def set_evidence(self, reason: str | None) -> None:
        """證據頁判定沒有可分析的飛行(``reason`` = 原因)→ 這塊改寫『訊息齊全，但沒有可分析的飛行』；None = 回到預設。缺訊息 / 不適用 / 沒有對應分析的磚不受影響。"""
        if self.tile.status != "ok" or self.no_analysis:
            return
        self.override = reason
        self._apply()


class RateBarPlot(PlotWidget):
    """訊息速率長條圖(Hz，對數橫軸)。沒有這種訊息的列只畫一個空心記號與『沒有』。"""

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)

    def draw_result(self, model: InventoryModel, _unused=None) -> None:
        rows = chart_rows(model)
        if not rows:
            self.show_placeholder("沒有需要取樣率的訊息可畫")
            return
        n = len(rows)
        ax = self.fig.add_subplot(111)
        ax.set_facecolor(theme.SURFACE)
        _style_axes(ax)
        ax.grid(False, axis="y")
        ax.set_xscale("log")
        rates = [r.rate_hz for r in rows if r.present and r.rate_hz]
        hi = max(HZ_HI if not rates else min(max(rates) * 4.0, HZ_HI), 500.0)
        ax.set_xlim(HZ_LO, hi)
        ax.set_ylim(n - 0.5, -0.5)
        ax.set_yticks(range(n))
        ax.set_yticklabels([r.msg for r in rows], fontsize=8.5, color=theme.INK_2, fontfamily="Consolas")
        ax.tick_params(axis="y", length=0)
        ticks = [t for t in (0.01, 0.1, 1, 10, 100, 1000) if HZ_LO <= t <= hi]
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p=None: f"{v:g}"))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel("平均取樣率 (Hz，對數軸)", color=theme.MUTED, fontsize=8.5)
        for i, r in enumerate(rows):
            if not r.present or not r.rate_hz:
                ax.plot([HZ_LO * 1.15], [i], marker="o", ms=7, mfc="none", mec=theme.MUTED, mew=1.2, zorder=4)
                ax.text(HZ_LO * 1.8, i, "沒有這個訊息" if not r.present else "沒有速率(只有 1 筆)", va="center", ha="left", color=theme.MUTED, fontsize=8.5)
                continue
            low = is_low(r)
            col = theme.S_WARN if low else theme.C_REF
            ax.barh(i, r.rate_hz - HZ_LO, left=HZ_LO, height=0.58, color=col, zorder=3)
            lab = f"{r.rate_hz:.0f} Hz" if r.rate_hz >= 100 else f"{r.rate_hz:.1f} Hz"
            if r.instances > 1:
                lab += f"(每實例,共 {r.instances})"
            ax.text(r.rate_hz * 1.12, i, ("▲ " if low else "") + lab, va="center", ha="left", color=theme.S_WARN if low else theme.INK_2, fontsize=8.5, zorder=5)
        needs = sorted({need_hz(r) for r in rows if r.present and need_hz(r) is not None})
        for k, v in enumerate(needs):
            ax.axvline(v, color=theme.INK_2, lw=1.0, ls="--", alpha=0.75, zorder=2)
            ax.text(v * 1.05, 0.012 + 0.07 * k, NEED_TEXT.get(v, f"至少 {v:g} Hz"), transform=ax.get_xaxis_transform(),
                    va="bottom", ha="left", color=theme.INK_2, fontsize=8, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.2", fc=theme.SURFACE, ec="none", alpha=0.85))
        self.fig.tight_layout()


class InventoryPage(QWidget):
    """盤點頁。``state`` / ``state_tip`` 給分頁標籤的狀態符號用；``placeholder_text`` 非空 = 正在顯示佔位。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self.model: InventoryModel | None = None
        self.tiles: list[CapTile] = []
        self._ev_reasons: dict[str, str] = {}      # 證據頁判定『沒有可分析的飛行』的原因(分析種類 → 原因);換 log / 回到佔位時清空
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        root.addWidget(self.stack)
        self.lbl_placeholder = QLabel("")
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_placeholder.setWordWrap(True)
        self.lbl_placeholder.setStyleSheet(f"color:{theme.MUTED};font-size:11pt;background:{theme.SURFACE};")
        self.stack.addWidget(self.lbl_placeholder)
        body = QWidget()
        bv = QVBoxLayout(body)
        bv.setContentsMargins(10, 10, 10, 8)
        bv.setSpacing(8)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        for c in range(TILE_COLS):
            self.grid.setColumnStretch(c, 1)
        bv.addWidget(self.grid_host)
        self.plot = RateBarPlot()
        bv.addWidget(self.plot, 1)
        self.units_host = QWidget()
        self.units = FlowLayout(self.units_host, 6)
        bv.addWidget(self.units_host)
        self.stack.addWidget(body)
        self.clear()

    # ---------- 狀態 ----------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self.model = None
        self._ev_reasons = {}
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.lbl_placeholder.setText(text)
        self.stack.setCurrentIndex(0)
        self._clear_tiles()
        self.plot.show_placeholder(text)

    def clear(self, text: str = "載入 log 後,切到這個分頁顯示盤點") -> None:
        self._placeholder(text)

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    def _clear_tiles(self) -> None:
        for t in self.tiles:
            t.setParent(None)
            t.deleteLater()
        self.tiles = []
        while self.units.count():
            it = self.units.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def set_stage(self, st: CoreStage, profile: VehicleProfile) -> None:
        """J1 的 inventory 階段到了。"""
        if st.note:
            self._placeholder(f"—  不適用:{st.note}", STATUS_NA, st.note)
            return
        if st.error:
            self._placeholder(f"✗  盤點失敗:{st.error}", STATUS_FAIL, st.error)
            return
        self.set_model(st.value, profile)

    def set_model(self, model: InventoryModel, profile: VehicleProfile) -> None:
        self._clear_tiles()
        self.model = model
        self.placeholder_text = ""
        for i, t in enumerate(model.tiles):
            w = CapTile(t)
            self.tiles.append(w)
            self.grid.addWidget(w, i // TILE_COLS, i % TILE_COLS)
        for u in model.units:
            txt = f"{u.field}  {u.unit or '—'}" + (f" ×{u.mult:g}" if u.mult not in (None, 0.0, 1.0) else "")
            if u.note:
                self.units.addWidget(chip("▲ " + txt, theme.S_WARN, u.note))
            else:
                self.units.addWidget(chip(txt, None, f"{u.field}：log 的 FMTU 宣告的單位 {u.unit or '(無)'}"))
        if not profile.supported:
            self.plot.show_placeholder(f"—  不適用:{profile.reason}")
        else:
            self.plot.render(model, None)
        # 分頁標籤:缺訊息的磚、取樣率低於所需的訊息(速率圖上的琥珀長條) → ▲;否則是中性的『已分析』(盤點只說資料在不在，不說這架飛機正常)
        missing = [t for t in model.tiles if t.status == "missing"]
        low = [r for r in chart_rows(model) if is_low(r)] if profile.supported else []
        tips = [f"{TILE_NAME.get(t.id, t.label)}：缺 {_short_missing(t.missing, 6)}" for t in missing]
        tips += [f"{r.msg} 只有 {r.rate_hz:.1f} Hz，低於所需的 {need_hz(r):g} Hz" for r in low]
        self.state = STATUS_WARN if tips else STATUS_DONE
        self.state_tip = chr(10).join(tips)
        self.stack.setCurrentIndex(1)
        for kind, reason in self._ev_reasons.items():
            self.set_evidence(kind, reason)

    def set_evidence(self, kind: str, reason: str | None) -> None:
        """追蹤頁(``rate``)/ 馬達頁(``balance``)的證據判定沒有可分析的飛行(``reason`` = 原因)→ 對應的磚改寫『訊息齊全，但沒有可分析的飛行』；None = 回到預設。"""
        if reason is None:
            self._ev_reasons.pop(kind, None)
        else:
            self._ev_reasons[kind] = reason
        for t in self.tiles:
            if t.tile.id in EVIDENCE_TILES.get(kind, ()):
                t.set_evidence(reason)

    def tile_states(self) -> dict[str, str]:
        """{磚 id: ok|missing|na}(測試用)。"""
        return {t.tile.id: t.tile.status for t in self.tiles}

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))

    def set_time(self, _t) -> None:   # 盤點沒有播放游標
        return None
