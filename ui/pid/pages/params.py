"""「參數」頁(Stage 10):log 內的調參參數、載入的 .param 與它們的差異(事實),以及引擎 A 的調參草案(受 ``ProposalGate`` 管制)。

由上而下:

1. 控制列(常駐,不受佔位影響):參數名清單下拉(**預設不檢查任何名單**,D7——不替 4.6.3 的 log 默默套 874611a 的名單;選了才對照,
   機型家族不同時照分析器的回報顯示 ``checked: false`` 與原因)、〔載入 .param…〕(槽 A)、〔對照 .param(--against)…〕(槽 B,= CLI 的
   ``pid params A --against B``)、〔移除參數檔〕、檔名與 sha256、狀態文字(排隊、讀檔失敗)。
2. 「log 內的調參參數」:依機型的調參群組(``paramfile.groups_for``)分組的樹,欄位:參數｜log 值(PARM 最後值,分析器的 ``f32.fmt_param``)｜
   飛行中變更(『改 n 次(首次 m:ss)』)｜檔案值｜檔案→log(相對變化 = (log − 檔案)／|檔案|,分析器 ``paramfile.diff`` 的 ``rel``)。
3. 「與 .param 的差異」:檔案 → log 相對變化的橫條圖(單一中性色,|相對變化| 前 16 名)、計數 chip(只在檔案 / 只在 log / 不同、名單檢查的結果、
   壞行 / 重複);載入了槽 B 時多一張兩份參數檔的差異表(分析器的字串)與機型不同的警告。
4. 範圍說明(D6)、安全須知,然後是**草案區**(``draft_box``):閘門的標籤與原因、『我了解這是未查證草案』勾選框(只有需要確認的機型才出現)、
   引擎 A 的建議(勾選之前**沒有任何參數名、數值、百分比、原因或時間**;勾選之後每列一條建議 + 〔跳到 m:ss〕證據連結)。

**數值隱藏只套用在草案區**(D6):log 內的參數值與 .param 的差異是事實,照常顯示;『調參』頁維持 Stage 6 的行為(橫幅下照常顯示數值)。
頁面契約(``clear`` / ``show_pending`` / ``show_na`` / ``show_failure``)只作用在第 2–3 段(``stack_facts``):草案區與範圍說明一直都在,
所以模擬資料(只有引擎 A)也看得到草案。這一頁不保留引擎 A 報告的參照(只留按鈕對應的時間)。
"""
from __future__ import annotations

import html
import os
import re
from collections.abc import Sequence
from typing import Any

import numpy as np
from matplotlib.ticker import FuncFormatter
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea, QSplitter,
                             QStackedWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from core.pid_summary import clock_text
from core.pid_types import STATUS_FAIL, STATUS_NA, STATUS_WARN
from core.tuning_model import DIR_CHECK

from ... import theme
from ...plots import PlotWidget, _style_axes
from ...tuning import FindingCard, SafetyBanner
from ..charts import TERM_COLOR
from ..session import LogParams, ParamFileResult
from ..style import STATUS_DONE, FlowLayout, chip, gui_text

MSG_NO_LOG = "載入 log 後,切到這個分頁顯示參數"
FW_NONE_TEXT = "不檢查名單(預設)"
ACK_TEXT = "我了解這是未查證草案"
SCOPE_TEXT = "數值隱藏只套用在下面的『草案』區(引擎 A 的建議值);log 內的參數值與 .param 的差異是事實,照常顯示。"
NO_REPORT = "引擎 A 還沒有結果(切到『調參』頁或按『重新分析』)"
HIDDEN_ACK = "數值已隱藏:勾選『" + ACK_TEXT + "』之後才顯示引擎 A 的建議(參數、建議值、變動與證據時間)"
HIDDEN_NA = "這個機型不提供調參建議的數值"
NO_SUGG = "引擎 A 沒有調參建議"
NO_FILE = "載入 .param 後,這裡畫檔案與 log 內參數的差異"
NO_LOG_PARM = "這份 log 沒有 PARM:無法與檔案比對"
NO_CHANGED = "檔案與 log 內參數沒有可畫的相對變化"
TREE_HEADERS = ("參數", "log 值", "飛行中變更", "檔案值", "檔案→log")
SAME_TEXT = "相同"
FILE_MISSING = "檔案沒有"
_TAG_RE = re.compile(r"<[^>]+>")


def _plain(text: str) -> str:
    """rich text → 純文字(測試與文字檢查用):``<br>`` 換行、拿掉標籤、解開 HTML 實體(``&nbsp;`` 變成不換行空白)。"""
    s = re.sub(r"<br\s*/?>", "\n", text or "", flags=re.I)
    return html.unescape(_TAG_RE.sub("", s))


def rel_text(rel: Any) -> str:
    """相對變化(分析器的比值)→ ``+x.x %``(與 ``paramfile.to_report`` 同一個格式,ASCII 正負號);沒有 → ``—``。"""
    return f"{float(rel) * 100:+.1f} %" if rel is not None else "—"


class ParamDiffPlot(PlotWidget):
    """檔案 → log 的相對變化(%)橫條圖:``log_diff['changed']`` 裡有群組、有相對變化的參數,依 |相對變化| 取前 ``TOP_N`` 名,單一中性色(TERM_COLOR),
    刻度與數字用 ASCII 減號。數字全部是分析器 ``paramfile.diff`` 的 ``rel`` × 100(這裡不重算)。``bars`` = 畫出的 (參數, %)(由大到小;測試用)。"""

    TOP_N = 16
    TITLE = "檔案 → log 相對變化(%)"

    def __init__(self, parent=None):
        super().__init__(parent, toolbar=False)
        self.bars: list[tuple[str, float]] = []

    def _clear(self):
        super()._clear()
        self.bars = []

    def show_diff(self, changed: Sequence[dict]) -> None:
        rows = [(str(c["name"]), float(c["rel"]) * 100.0) for c in changed if c.get("group") and c.get("rel") is not None]
        rows.sort(key=lambda r: (-abs(r[1]), r[0]))
        rows = rows[: self.TOP_N]
        if not rows:
            self.show_placeholder(NO_CHANGED)
            return
        self.render({"rows": rows}, None)

    def draw_result(self, d: dict, _) -> None:
        rows = d["rows"]
        ax = self.fig.add_subplot(111)
        _style_axes(ax)
        ax.grid(False, axis="y")
        y = np.arange(len(rows), dtype=float)[::-1]                     # 最大的在最上面
        vals = [v for _n, v in rows]
        ax.barh(y, vals, 0.6, color=TERM_COLOR, zorder=3)
        ax.axvline(0.0, color=theme.BASELINE, lw=1.0, zorder=2)
        ax.set_yticks(y)
        ax.set_yticklabels([n for n, _v in rows], fontsize=8)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}"))      # ASCII 減號(預設的 U+2212 在中文字型常缺字形)
        ax.tick_params(axis="x", labelsize=8)
        lo, hi = min(vals + [0.0]), max(vals + [0.0])
        pad = (hi - lo) * 0.25 or 1.0
        ax.set_xlim(lo - (pad if lo < 0 else 0.0), hi + (pad if hi > 0 else 0.0))
        for yi, v in zip(y, vals, strict=True):
            ax.text(v, yi, f" {v:+.1f}" if v >= 0 else f"{v:+.1f} ", ha="left" if v >= 0 else "right", va="center", fontsize=7.5,
                    color=theme.INK_2, zorder=5)
        ax.set_title(self.TITLE, loc="left", fontsize=9.5)
        self.fig.subplots_adjust(left=0.34, right=0.96, top=0.9, bottom=0.1)
        self.bars = list(rows)


class ParamsPage(QWidget):
    """參數頁。頁面契約(``state`` / ``state_tip`` / ``placeholder_text`` 與四個佔位方法)只作用在事實區(``stack_facts``)。"""

    shown = pyqtSignal()
    seekRequested = pyqtSignal(float)             # 草案的證據連結 → 播放頭(絕對 log 秒)
    loadRequested = pyqtSignal(str)               # 'a' = 載入 .param、'b' = 對照 .param(--against)
    unloadRequested = pyqtSignal()
    firmwareChanged = pyqtSignal(object)          # 名單的 --firmware 值(None = 不檢查)
    acknowledgedChanged = pyqtSignal(bool)        # 『我了解這是未查證草案』

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: str | None = None
        self.state_tip = ""
        self.placeholder_text = ""
        self._lp: LogParams | None = None
        self._res: ParamFileResult | None = None
        self._t_base = 0.0
        self._values_shown = False
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        # ---- 1. 控制列(常駐)
        row = QHBoxLayout()
        row.setSpacing(8)
        lab = QLabel("名單")
        lab.setObjectName("Hint")
        row.addWidget(lab)
        self.cmb_fw = QComboBox()
        self.cmb_fw.setToolTip("對照哪一份韌體的參數名清單(預設不檢查;名單屬於某個機型家族,家族不同時分析器回報『不適用』)")
        self.cmb_fw.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.cmb_fw.addItem(FW_NONE_TEXT, None)
        self.cmb_fw.activated.connect(lambda _i: self.firmwareChanged.emit(self.firmware()))
        row.addWidget(self.cmb_fw)
        self.btn_load = QPushButton("載入 .param…")
        self.btn_load.setToolTip("載入 .param／.parm,與 log 內的參數比對(只讀,不寫入飛控)")
        self.btn_load.clicked.connect(lambda: self.loadRequested.emit("a"))
        self.btn_against = QPushButton("對照 .param(--against)…")
        self.btn_against.setToolTip("再載入一份參數檔,列出兩份的差異(= 命令列 pid params A --against B)")
        self.btn_against.clicked.connect(lambda: self.loadRequested.emit("b"))
        self.btn_unload = QPushButton("移除參數檔")
        self.btn_unload.setToolTip("移除載入的參數檔(只影響這個分頁的顯示)")
        self.btn_unload.clicked.connect(self.unloadRequested)
        for b in (self.btn_load, self.btn_against, self.btn_unload):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            row.addWidget(b)
        self.lbl_file = QLabel("")
        self.lbl_file.setObjectName("Hint")
        self.lbl_file.setTextFormat(Qt.TextFormat.PlainText)
        row.addWidget(self.lbl_file)
        row.addStretch(1)
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("Hint")
        self.lbl_status.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_status.setWordWrap(True)
        row.addWidget(self.lbl_status)
        root.addLayout(row)

        self.split = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(self.split, 1)

        # ---- 2–3. 事實區(佔位只作用在這裡)
        self.stack_facts = QStackedWidget()
        self.lbl_placeholder = QLabel("")
        self.lbl_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_placeholder.setWordWrap(True)
        self.lbl_placeholder.setStyleSheet(f"color:{theme.MUTED};font-size:11pt;background:{theme.SURFACE};padding:24px;")
        self.stack_facts.addWidget(self.lbl_placeholder)
        facts = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(4)
        t2 = QLabel("log 內的調參參數")
        t2.setObjectName("SectionTitle")
        lv.addWidget(t2)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(len(TREE_HEADERS))
        self.tree.setHeaderLabels(list(TREE_HEADERS))
        self.tree.setRootIsDecorated(True)
        self.tree.setUniformRowHeights(True)
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lv.addWidget(self.tree, 1)
        facts.addWidget(left)
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(4)
        t3 = QLabel("與 .param 的差異")
        t3.setObjectName("SectionTitle")
        rv.addWidget(t3)
        self.chip_host = QWidget()
        self.chip_flow = FlowLayout(self.chip_host, 6)
        self.chip_labels: list[QLabel] = []
        rv.addWidget(self.chip_host)
        self.diff_plot = ParamDiffPlot()
        self.diff_plot.setMinimumHeight(180)
        rv.addWidget(self.diff_plot, 1)
        self.lbl_against = QLabel("兩份參數檔的差異(分析器 paramfile.diff,本檔 → 對照檔)")
        self.lbl_against.setObjectName("Hint")
        rv.addWidget(self.lbl_against)
        self.tree_against = QTreeWidget()
        self.tree_against.setColumnCount(5)
        self.tree_against.setRootIsDecorated(False)
        self.tree_against.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        rv.addWidget(self.tree_against, 1)
        facts.addWidget(right)
        facts.setStretchFactor(0, 3)
        facts.setStretchFactor(1, 2)
        self.stack_facts.addWidget(facts)
        self.split.addWidget(self.stack_facts)

        # ---- 4. 範圍說明、安全須知、草案區(不受佔位影響)
        bottom = QWidget()
        bv = QVBoxLayout(bottom)
        bv.setContentsMargins(0, 0, 0, 0)
        bv.setSpacing(6)
        self.lbl_scope = QLabel(SCOPE_TEXT)
        self.lbl_scope.setObjectName("Hint")
        self.lbl_scope.setWordWrap(True)
        self.lbl_scope.setTextFormat(Qt.TextFormat.PlainText)
        bv.addWidget(self.lbl_scope)
        self.banner = SafetyBanner()
        bv.addWidget(self.banner)
        self.draft_box = QFrame()
        self.draft_box.setObjectName("DraftBox")
        self.draft_box.setStyleSheet(f"QFrame#DraftBox{{background:{theme.PANEL};border:1px solid {theme.BORDER};border-radius:8px;}}"
                                     f"QFrame#DraftBox QLabel{{background:transparent;}}")
        dv = QVBoxLayout(self.draft_box)
        dv.setContentsMargins(10, 8, 10, 8)
        dv.setSpacing(6)
        self.lbl_draft_title = QLabel("草案:引擎 A 的調參建議")
        self.lbl_draft_title.setObjectName("SectionTitle")
        dv.addWidget(self.lbl_draft_title)
        self.lbl_gate = QLabel("")
        self.lbl_gate.setWordWrap(True)
        self.lbl_gate.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_gate.setStyleSheet(f"color:{theme.S_WARN};")
        dv.addWidget(self.lbl_gate)
        self.chk_ack = QCheckBox(ACK_TEXT)
        self.chk_ack.setToolTip("QuadPlane 的建議是未經證據驗證的啟發式草案:勾選後才顯示數值(每換一份 log 就重設;Hero 永遠不匯出 .param)")
        self.chk_ack.toggled.connect(lambda on: self.acknowledgedChanged.emit(bool(on)))
        self.chk_ack.hide()
        dv.addWidget(self.chk_ack)
        self.lbl_draft_note = QLabel("")
        self.lbl_draft_note.setWordWrap(True)
        self.lbl_draft_note.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_draft_note.setStyleSheet(f"color:{theme.MUTED};")
        dv.addWidget(self.lbl_draft_note)
        self.sugg_host = QWidget()
        self.sugg_layout = QVBoxLayout(self.sugg_host)
        self.sugg_layout.setContentsMargins(0, 0, 0, 0)
        self.sugg_layout.setSpacing(4)
        self.sugg_host.hide()
        dv.addWidget(self.sugg_host)
        bv.addWidget(self.draft_box)
        bv.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(bottom)
        self.split.addWidget(scroll)
        self.split.setStretchFactor(0, 3)
        self.split.setStretchFactor(1, 2)
        self.set_load_enabled(False)
        self.clear()

    # ---------------- 控制列 ----------------
    def set_load_enabled(self, on: bool, tip: str = "") -> None:
        """有可以比對的 log(不是模擬資料)才能載入參數檔;``tip`` 說明為什麼不行(停用的按鈕一定有說明)。"""
        self.btn_load.setEnabled(bool(on))
        self.cmb_fw.setEnabled(bool(on))
        self.btn_load.setToolTip("載入 .param／.parm,與 log 內的參數比對(只讀,不寫入飛控)" if on or not tip else tip)
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        loaded = self._res is not None and self.btn_load.isEnabled()
        self.btn_against.setEnabled(loaded)
        self.btn_unload.setEnabled(loaded)

    def set_firmware_choices(self, choices: Sequence[tuple[str, str]]) -> None:
        """名單選項(``worker.firmware_choices()``):第 0 項永遠是『不檢查名單(預設)』;重建後選回原本選的(不發訊號)。"""
        keep = self.firmware()
        self.cmb_fw.blockSignals(True)
        self.cmb_fw.clear()
        self.cmb_fw.addItem(FW_NONE_TEXT, None)
        for key, label in choices:
            self.cmb_fw.addItem(f"{key} · {label}", key)
        i = self.cmb_fw.findData(keep) if keep is not None else 0
        self.cmb_fw.setCurrentIndex(i if i >= 0 else 0)
        self.cmb_fw.blockSignals(False)

    def firmware(self) -> str | None:
        v = self.cmb_fw.currentData()
        return None if v is None else str(v)

    def set_status(self, text: str) -> None:
        self.lbl_status.setText(text or "")

    # ---------------- 佔位(只作用在事實區) ----------------
    def _placeholder(self, text: str, state: str | None = None, tip: str = "") -> None:
        self._lp = None
        self._res = None
        self.state, self.state_tip, self.placeholder_text = state, tip, text
        self.lbl_placeholder.setText(text)
        self.stack_facts.setCurrentIndex(0)
        self.tree.clear()
        self.tree_against.clear()
        self._set_chips([])
        self.diff_plot.show_placeholder("")
        self.lbl_file.setText("")
        self._sync_buttons()

    def clear(self, text: str = "") -> None:
        self._placeholder(text or MSG_NO_LOG)
        self.set_status("")

    def show_pending(self, text: str = "分析中…") -> None:
        self._placeholder(text)

    def show_na(self, note: str) -> None:
        note = gui_text(note)
        self._placeholder(f"—  不適用:{note}", STATUS_NA, note)

    def show_failure(self, msg: str) -> None:
        self._placeholder(f"✗  分析失敗:{msg.splitlines()[0] if msg else '未知錯誤'}", STATUS_FAIL, msg)

    # ---------------- 事實:log 內的參數、參數檔 ----------------
    def set_log_params(self, lp: LogParams, t_base: float) -> None:
        """log 內的調參參數到了(``worker.log_params``)。``lp.note`` 非空 → 事實區佔位(草案區不受影響)。"""
        self._t_base = float(t_base)
        if lp.note:
            self.show_na(lp.note)
            return
        self._lp = lp
        self.placeholder_text = ""
        self.stack_facts.setCurrentIndex(1)
        self._fill_tree()
        self._fill_diff()
        self._sync_state()

    def set_param_file(self, res: ParamFileResult | None) -> None:
        """載入的 .param 的結果(``worker.param_file``);None = 沒有載入(或移除)。事實區正在佔位時只記下,log 內的參數到了再一起畫。"""
        self._res = res
        if res is None:
            self.lbl_file.setText("")
        else:
            sha = str(res.data.get("sha256") or "")
            text = os.path.basename(res.path) + (f"(sha256 {sha[:12]}…)" if sha else "")
            if res.against:
                text += f" · 對照 {os.path.basename(res.against)}"
            self.lbl_file.setText(text)
            self.lbl_file.setToolTip("\n".join(x for x in (res.path, res.against or "") if x))
        self._sync_buttons()
        if self.stack_facts.currentIndex() == 1 and self._lp is not None:
            self._fill_tree()
            self._fill_diff()
            self._sync_state()

    def _fill_tree(self) -> None:
        self.tree.clear()
        lp = self._lp
        if lp is None:
            return
        diff = self._res.log_diff if self._res is not None else None
        changed = {str(c["name"]): c for c in ((diff or {}).get("changed") or ())}
        only_b = set((diff or {}).get("only_b") or ())
        groups: dict[str, QTreeWidgetItem] = {}
        for r in lp.rows:
            g = groups.get(r.group)
            if g is None:
                g = QTreeWidgetItem([r.group])
                g.setFirstColumnSpanned(True)
                self.tree.addTopLevelItem(g)
                groups[r.group] = g
            chg = ""
            if r.changes:
                chg = f"改 {len(r.changes)} 次(首次 {clock_text(r.changes[0][0], self._t_base)})"
            if diff is None:
                fval, rel = "", ""
            elif r.name in changed:
                fval, rel = str(changed[r.name]["a"]), rel_text(changed[r.name].get("rel"))
            elif r.name in only_b:
                fval, rel = FILE_MISSING, ""
            else:
                fval, rel = SAME_TEXT, ""
            it = QTreeWidgetItem([r.name, r.text, chg, fval, rel])
            if r.changes:
                it.setToolTip(2, "\n".join(f"{clock_text(t, self._t_base, 1)}  {a} → {b}" for t, a, b in r.changes))
            g.addChild(it)
        for g in groups.values():
            g.setText(0, f"{g.text(0)}({g.childCount()})")
            g.setExpanded(True)

    def _set_chips(self, items) -> None:
        flow = self.chip_flow
        while flow.count():
            it = flow.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.chip_labels = [c for c in items if c is not None]
        for c in self.chip_labels:
            flow.addWidget(c)
        self.chip_host.updateGeometry()

    def _fill_diff(self) -> None:
        res = self._res
        self.tree_against.clear()
        if res is None:
            self.diff_plot.show_placeholder(NO_FILE)
            self._set_chips([])
            self.lbl_against.hide()
            self.tree_against.hide()
            return
        chips = []
        d = res.log_diff
        if d is not None:
            self.diff_plot.show_diff(d.get("changed") or ())
            only_a, only_b, changed = d.get("only_a") or (), d.get("only_b") or (), d.get("changed") or ()
            chips += [chip(f"只在檔案 {len(only_a)}", None, "、".join(only_a[:40])), chip(f"只在 log {len(only_b)}", None, "、".join(only_b[:40])),
                      chip(f"不同 {len(changed)}", None, "檔案與 log 內參數(PARM 最後值)不同的參數(以 float32 比較)")]
        else:
            self.diff_plot.show_placeholder(NO_LOG_PARM)
        data = res.data
        vc = data.get("version_check")
        if vc is None:
            chips.append(chip("未檢查名單", None, "要檢查名稱是否存在於目標韌體,在上面的『名單』選一份參數名清單"))
        elif not vc.get("checked"):
            chips.append(chip("▲ 名單不適用", theme.S_WARN, str(vc.get("reason") or "")))
        else:
            chips += [chip(f"不在名單 {len(vc.get('unknown') or ())}", None, "、".join((vc.get("unknown") or [])[:40])),
                      chip(f"改名 {len(vc.get('renamed') or ())}", None, "、".join(str(r.get("old")) for r in (vc.get("renamed") or [])[:40])),
                      chip(f"可能被 ENABLE 隱藏 {len(vc.get('maybe_gated') or ())}", None, "、".join((vc.get("maybe_gated") or [])[:40])),
                      chip("可匯入:是" if vc.get("importable_ok") else "可匯入:否", None, f"對照名單 {vc.get('firmware')}")]
        if data.get("bad_lines"):
            chips.append(chip(f"▲ 無法解析 {len(data['bad_lines'])} 行", theme.S_WARN, "參數檔裡有無法解析的行(見報告)"))
        if data.get("duplicates"):
            chips.append(chip(f"▲ 重複名稱 {len(data['duplicates'])}", theme.S_WARN, "同一個名稱出現多次且值不同(以最後一個為準)"))
        dd = data.get("diff")
        if dd is not None:
            a_name = os.path.basename(res.path)
            b_name = os.path.basename(res.against or str(dd.get("b") or ""))
            self.tree_against.setHeaderLabels(["參數", a_name, b_name, "相對變化", "群組"])
            for c in dd.get("changed") or ():
                self.tree_against.addTopLevelItem(QTreeWidgetItem([str(c["name"]), str(c["a"]), str(c["b"]), rel_text(c.get("rel")), str(c.get("group") or "")]))
            chips += [chip(f"只在 {a_name} {len(dd.get('only_a') or ())}", None, "、".join((dd.get("only_a") or [])[:40])),
                      chip(f"只在 {b_name} {len(dd.get('only_b') or ())}", None, "、".join((dd.get("only_b") or [])[:40]))]
            if dd.get("vehicle_note"):
                chips.append(chip("▲ " + str(dd["vehicle_note"]), theme.S_WARN, str(dd["vehicle_note"])))
            self.lbl_against.show()
            self.tree_against.show()
        else:
            self.lbl_against.hide()
            self.tree_against.hide()
        self._set_chips(chips)

    def _sync_state(self) -> None:
        """分頁標籤:飛行中改過參數、名單不適用、參數檔有壞行 / 重複、兩份參數檔不同 → ▲(原因放 tooltip);否則中性的『已分析』。"""
        lp = self._lp
        if lp is None or self.stack_facts.currentIndex() != 1:
            return
        tips = []
        if lp.n_changes:
            tips.append(f"飛行中改過 {lp.n_changes} 個參數")
        res = self._res
        if res is not None:
            vc = res.data.get("version_check")
            if vc is not None and not vc.get("checked"):
                tips.append("參數名清單不適用(見 chip 的說明)")
            if res.data.get("bad_lines"):
                tips.append(f"參數檔有 {len(res.data['bad_lines'])} 行無法解析")
            if res.data.get("duplicates"):
                tips.append(f"參數檔有 {len(res.data['duplicates'])} 個重複名稱")
            dd = res.data.get("diff")
            if dd is not None and dd.get("changed"):
                tips.append(f"兩份參數檔不同 {len(dd['changed'])} 項")
        self.state = STATUS_WARN if tips else STATUS_DONE
        self.state_tip = chr(10).join(tips)

    # ---------------- 草案(引擎 A;受 ProposalGate 管制) ----------------
    def _clear_suggestions(self) -> None:
        lay = self.sugg_layout
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def set_draft(self, report: Any, gate: Any, t_base: float) -> None:
        """引擎 A 的報告 + 閘門 → 草案區。``gate.show_values`` 為假:不放任何參數名、數值、百分比、原因或時間(只有閘門的說明);
        為真:每條建議一列(``FindingCard._sugg_html``,與『調參』頁同一個格式)+ 〔跳到 m:ss〕(所屬發現的 ``t_focus``,否則它的視窗起點)。
        不保留 ``report`` 的參照(只留按鈕對應的時間)。"""
        self._clear_suggestions()
        self._values_shown = False
        label, reason = str(getattr(gate, "label", "") or ""), str(getattr(gate, "reason", "") or "")
        self.lbl_gate.setText("：".join(x for x in (label, reason) if x))
        self.chk_ack.setVisible(bool(getattr(gate, "requires_ack", False)))
        self.sugg_host.hide()
        if report is None:
            self.lbl_draft_note.setText(NO_REPORT)
            return
        if not getattr(gate, "show_values", False):
            self.lbl_draft_note.setText(HIDDEN_ACK if getattr(gate, "requires_ack", False) else HIDDEN_NA)
            return
        owner = {id(s): f for f in report.findings for s in f.suggestions}
        items = [s for s in report.suggestions() if s.direction != DIR_CHECK or s.param]
        if not items:
            self.lbl_draft_note.setText(NO_SUGG)
            return
        self.lbl_draft_note.setText("")
        for s in items:
            line = QWidget()
            h = QHBoxLayout(line)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(8)
            lab = QLabel(FindingCard._sugg_html(s, True))
            lab.setTextFormat(Qt.TextFormat.RichText)
            lab.setWordWrap(True)
            h.addWidget(lab, 1)
            f = owner.get(id(s))
            t: float | None = None
            if f is not None:
                focus = f.t_focus if f.t_focus is not None else (f.window[0] if f.window else None)
                t = None if focus is None else float(focus)
            if t is not None:
                btn = QPushButton(f"跳到 {clock_text(t, float(t_base))}")
                btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                btn.setToolTip("播放頭跳到這條建議所屬發現的時間(證據)")
                btn.clicked.connect(lambda _checked=False, tt=t: self.seekRequested.emit(tt))
                h.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
            self.sugg_layout.addWidget(line)
        self.sugg_host.show()
        self._values_shown = True

    def reset_ack(self) -> None:
        """勾選框回到未勾(不發訊號;每換一份 log 由面板呼叫,D5)。"""
        self.chk_ack.blockSignals(True)
        self.chk_ack.setChecked(False)
        self.chk_ack.blockSignals(False)

    def draft_values_shown(self) -> bool:
        return self._values_shown

    def draft_texts(self) -> list[str]:
        """草案區裡看得到的所有文字(純文字;rich text 去掉標籤)。測試用:勾選之前不得有任何數字或參數名。"""
        out: list[str] = []
        for w in self.draft_box.findChildren(QWidget):
            if not w.isVisibleTo(self.draft_box):
                continue
            if isinstance(w, (QLabel, QPushButton, QCheckBox)):
                t = _plain(w.text())
                if t.strip():
                    out.append(t)
        return out

    # ---------------- 頁面契約的其餘部分 ----------------
    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        self.shown.emit()

    def set_time(self, t) -> None:          # 沒有時間軸
        return None

    def export_png(self, path: str) -> bool:
        return bool(self.grab().save(path, "PNG"))

    def texts(self) -> list[str]:
        out = [self.lbl_file.text(), self.lbl_status.text()]
        out += [self.lbl_placeholder.text()] if self.stack_facts.currentIndex() == 0 else [c.text() for c in self.chip_labels]
        return [t for t in out if t] + self.draft_texts()


__all__ = ["ACK_TEXT", "FW_NONE_TEXT", "HIDDEN_ACK", "HIDDEN_NA", "MSG_NO_LOG", "NO_REPORT", "ParamDiffPlot", "ParamsPage", "SCOPE_TEXT", "TREE_HEADERS",
           "rel_text"]
