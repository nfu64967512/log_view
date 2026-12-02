"""「PID 調參」分頁本體(主視窗的第二個分頁，``main_window.p_tune`` 是它的別名)。骨架仿 ``ui.crash.CrashPanel``：

  常駐 header(機型 / 韌體 / 模擬資料 / 結論 chip、範圍選擇器、忙碌條、按鈕)
  內層分頁(順序固定):摘要(預設頁)| 判讀(知識庫判讀,圖形化)| 事件(甘特圖)| 盤點(12 個能力磚 + 訊息速率)| 調參(內嵌既有的 ``TuningPanel``，引擎 A)|
  追蹤 | 馬達 | Yaw(Stage 9 的證據頁)| 參數(Stage 10)| 比較 | 報告(Stage 11)

**代理 TuningPanel 的公開 API**(``set_report`` / ``set_busy`` / ``set_time`` / ``report`` / ``selected_axis`` / ``select_axis`` / ``is_busy``、
``seekRequested(float)``、``analyzeRequested``)，所以 ``test_gui.py`` 與 ``test_tuning_ui.py`` 不必改；``_run_tuning`` / ``_tune_gen`` 仍留在 main_window
(引擎 A 的分析流程、400 ms debounce 與『分頁沒開時不分析』都不動)。

這裡新增的是 J1 ``advisor-core``(機型 → 盤點 → 事件切段，``ui.pid.worker``)：

* **惰性**:分頁第一次顯示(``showEvent`` / ``activate()``)才啟動，分頁藏著時絕不啟動；換 log(``set_logdata``)取消並作廢舊結果；關閉視窗(``shutdown``)停止執行緒。
* **逐階段**送出部分結果，每個階段到了就畫(Hero 約 1 s、log 124 約 2 s 看到第一張圖)；不使用 multiprocessing。
* 一份 log 只有一個 ``LogIndex``(``PidSession`` 重用 ``ld.index``)。

**證據頁**(追蹤 = rate、馬達 = balance、Yaw = yaw;``ui.pid.pages.{tracking,motors,yaw}``)各有自己的背景工作 J2 / J3 / J4(``advisor-rate`` / ``advisor-balance`` / ``advisor-yaw``)：
**該頁第一次顯示時才啟動**(頁面藏著、或 J1 的事件切段還沒回來都不啟動)，重用 J1 算好的 ``segments``(``segment()`` 全程只算一次)與同一個 ``LogIndex``；
忙碌條顯示『分析中 追蹤』。結果的圖直接畫分析器的 ``SeriesSink`` 陣列與產物數字,UI 不重算任何指標。header 的範圍選擇器在事件切段階段到了之後多出 advisor 視窗
(QuadPlane 的 ``QSTABILIZE 0:01–0:42``、多旋翼的模式名 ``LOITER 5:41–10:16``，時間相對 log 起點)；選到的視窗等於證據頁的某個分析視窗時,頁面的視窗下拉跟著切換。
『重新分析』時若範圍是『自訂』，證據頁以那個區間重算(手動按鈕，不從拖曳去 debounce——1 GB log 的 rate 要 6 s)。

**摘要頁**(Stage 10,``ui.pid.pages.summary``,內層預設頁):一張摘要卡(``core.pid_summary.build_summary`` → ``ui.pid_card``,與 CLI ``pid card`` 同一個模型)。
摘要頁**顯示出來**也會啟動證據工作(D1),而且用**同一組工作鍵** ``(工作階段, 事件切段序號, 自訂區間)``——之後再看追蹤 / 馬達 / Yaw 頁不會重跑;
先跑 rate(第一張卡要它),rate 結束後才跑 balance 與 yaw(三個執行緒同時跑會互相拖慢)。卡片隨結果到達逐步重畫(最多 3 次,藏著時延後)。
模擬資料(記憶體表格,只有引擎 A)→ 內層頁自動切到『調參』,摘要頁寫出原因;之後載入真的 log 而使用者還停在『調參』,就切回摘要。

**判讀頁**(``ui.pid.pages.advice``,緊接在摘要之後):摘要卡建好之後,在**自己的** try/except 裡同步呼叫 ``core.pid_advice.evaluate``(同一份產物、
同一張卡片;沒有新的背景工作,顯示出來時用摘要頁同一組工作鍵啟動證據分析)。只有圖形化元素(中止條件格、R14 分層樹、機型 chip、判不了條數;D13),
判讀全文與出處是報告頁開頭的『判讀』一節(``to_markdown``)。判讀失敗只讓判讀頁顯示失敗佔位,摘要卡與 header 不受影響;摘要卡的每一種佔位
(沒有 log、只有位置、模擬資料、J1 失敗、事件切段不適用或失敗、等事件切段、等追蹤)判讀頁都跟著換成同一個佔位並放掉舊的模型。
判讀是 GUI 才有的產物(``advice``,同 ``param_vs_log``):``products(advice=True)``(報告與匯出)才含它;它的 JSON 與『判讀』一節的版本另記規則表檔案與
知識檔的 sha256(``kb_digests``:產生報告與匯出時重算——別的 session 中途改了知識庫,記的是當下的檔;讀不到時保留上一份,不拖垮報告與匯出)。沒有判讀時,合併報告與匯出確認的『尚未包含』寫出原因(同摘要卡的佔位)。

**參數頁**(Stage 10,``ui.pid.pages.params``):log 內的調參參數與飛行中變更(背景工作 ``advisor-logparams``,參數頁顯示時才跑)、載入的 .param
(``advisor-paramfile``;機型還沒偵測完就排隊)與差異,以及引擎 A 的草案(``ProposalGate``:QuadPlane 預設隱藏數值,勾選『我了解這是未查證草案』才顯示;
每換一份 log 重設,D5)。**數值隱藏只套用在草案區**(D6),log 內的參數值與 .param 的差異是事實,照常顯示。

**比較頁**(Stage 11,``ui.pid.pages.compare``):修改前基準(D12:〔設為「修改前」〕= 目前 log 的 rate 結果、載入的 rate.json、或在背景分析的另一份 .bin;
都只存 JSON 往返過的純 dict,**換 log 之後仍在**)對目前 log 的 rate 結果,交給不變的分析器 ``compare``(背景工作 ``advisor-compare``,手動按〔比較〕);
標籤不同時在 GUI 端改名修改後視窗的**副本**再比(手動配對)。換基準先問;換基準、換 log、重新分析都清掉舊的比較。比較頁顯示出來也會啟動 rate(D1 的鏈)。
**報告頁**(``ui.pid.pages.report``):各產物的 Markdown 原文串接(``exporting.merged_report``,唯讀純文字 + 複製),顯示出來啟動全部證據分析。
**匯出**(header 的〔匯出 ▾〕;``export``):預設目錄在專案根目錄的 ``var/pid_advisor/derived/gui_<飛行標籤>_<檔名>``(只在通過檢查後才建)、對話框之後
**重新檢查**不寫在原始 log / 參數檔 / 基準來源旁邊(``check_output_dir``)、列出還沒有結果的分析與會被覆寫的檔案並確認;各分析 JSON／Markdown 經
``api.write_files``(與 CLI 逐位元相同);沒有 .param 匯出。**拖放**:.param／.parm → 參數頁、.json → 比較頁的基準(子元件一律不收拖放,事件交給面板)。

QuadPlane → 『調參』頁出現草案橫幅『草案（啟發式，未經證據驗證）』並在勾選確認前停用 .param 匯出(``proposal_gate``)；多旋翼與今天完全相同。
heli / 固定翼 / 未知機型只偵測並標示不適用與原因。

**內層分頁標籤的狀態符號**:●『已分析』(中性灰，沒有缺陷旗標)/ ▲『注意』(分析器旗標了發現、這頁有限制、指定區間未驗證在空中)/ —『不適用』/ ✗『失敗』。
**沒有綠色的『正常』**:一頁沒有旗標不等於飛機沒問題(符號不是從頁面上的數字推出『好』)。

時間:分頁內所有訊號與分析是**絕對 log 秒**，與 ``seekRequested`` / ``set_time`` / ``windowRequested`` 同單位；``PidSession`` 是唯一換算相對秒的地方(只給顯示文字)。

記憶體:頁面、摘要卡與面板保留的只有純資料(產物 dict、凍結的結果型別、``SeriesSink``、浮點數);**任何鍵或函式參照到工作階段的背景工作都在
``set_logdata`` 作廢**,所以換 log 之後舊的 ``PidSession`` / ``LogIndex`` 會被釋放。
"""
from __future__ import annotations

import dataclasses
import json
import os
import time
import traceback
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QLabel, QMessageBox, QTabBar, QTabWidget, QVBoxLayout, QWidget

from core import pid_advice
from core.pid_summary import build_summary, span_text
from core.pid_types import STATUS_BAD, STATUS_FAIL, STATUS_NA, STATUS_WARN, ProposalGate, SummaryModel, proposal_gate
from core.tuning_model import SEV_BAD, SEV_WARN
from core.vehicle import KINDS

from .. import pid_card
from ..jobs import BackgroundJob
from ..plots import PlotWidget
from ..tuning import TuningPanel
from . import exporting, worker
from .compare_model import (EXCLUDE, ORIGIN_TEXT, Baseline, CompareInputError, CompareView, classify_drop, compare_view, default_mapping,
                            labels_of, load_rate_json, make_baseline, relabel, roundtrip)
from .header import RANGE_CUSTOM, TIP_BEFORE_NEED, PidHeader
from .pages.advice import AdvicePage
from .pages.compare import HINT_NO_BASELINE, HINT_READY, ComparePage
from .pages.events import EventsPage
from .pages.inventory import EVIDENCE_TILES, InventoryPage
from .pages.motors import MotorsPage
from .pages.params import ParamsPage
from .pages.report import ReportPage
from .pages.summary import SUMMARY_SIMULATED, SummaryPage
from .pages.tracking import TrackingPage
from .pages.yaw import YawPage
from .pages.board import BoardPage
from .session import (CORE_STAGE_TEXT, EVIDENCE_KINDS, EVIDENCE_TEXT, STAGE_INVENTORY, STAGE_PROFILE, STAGE_SEGMENTS, CoreStage, Evidence,
                      LogParams, ParamFileResult, PidSession, ProfileInfo)
from .style import STATE_COLOR, STATE_GLYPH, STATE_TEXT, STATUS_DONE, gui_text

DRAFT_REASON = "QuadPlane 的調參建議是啟發式草案，沒有經過證據驗證；到「參數」頁勾選「我了解這是未查證草案」後才能匯出 .param。請以事件、追蹤、馬達、Yaw 頁的量測為準。"
MSG_NO_LOG = "載入 log 後，切到這個分頁顯示"
MSG_LAZY = "切到這個分頁時開始分析"
MSG_WAIT_SEG = "等待事件切段…"              # 使用者已經在證據頁上，但 J1 的事件切段還沒回來(證據工作要用它)；不能再寫『切到這個分頁時開始分析』
MSG_PENDING_RATE = "分析中…(追蹤)"          # 摘要卡要等 rate(第一張卡的主圖與三軸數字)
NOTE_NO_INDEX = "這份資料沒有 log 欄位(只有位置來源)，沒有訊息可以盤點或切段"
MSG_PARAM_QUEUED = "等機型偵測完成後載入…"
SUMMARY_DEBOUNCE_MS = 50                      # 結果到達後重建摘要卡的單發計時器(同一輪到達的幾個結果只重建一次)
#: 摘要卡要的產物(``build_summary`` 只看這幾個;參數檔 / 比較不進卡片)
LOG_STEMS = ("inventory", "segments", "rate", "balance", "yaw")
#: 點摘要卡的檢查列 → 哪個產物對應哪一頁
_CARD_PAGES = ("rate", "balance", "yaw", "segments", "inventory")
_NOTE_CLIP = 80
# ---- Stage 11:比較 / 報告 / 匯出 / 拖放
REPORT_DEBOUNCE_MS = 100                      # 產物變了之後重建報告頁的單發計時器
MSG_NO_LOG_COMPARE = "載入 log 後,切到這個分頁比較修改前後"
COMPARE_SIMULATED = "模擬資料(記憶體表格)沒有 .bin 位元組:沒有追蹤分析可以比較,只有『調參』頁可用"
REPORT_SIMULATED = "模擬資料(記憶體表格)沒有 .bin 位元組:沒有分析器的產物可以合併成報告,只有『調參』頁可用"
MSG_NEED_BASELINE = "先設定修改前基準(〔設為「修改前」〕、〔載入 rate.json…〕或〔vs 另一份 .bin…〕)"
MSG_NEED_RATE = "目前的 log 還沒有追蹤分析結果:切到『比較』『摘要』或『追蹤』頁讓它跑完"
MSG_RATE_EMPTY = "目前 log 的追蹤分析沒有任何視窗:不能當修改前基準"
MSG_NO_PRODUCTS = "還沒有分析產物(切到『摘要』或各分析頁讓分析跑完)"
MSG_NO_CARD = "摘要卡還沒有內容(切到『摘要』頁)"
MSG_LOG_CHANGED = "⚠ 選檔期間換了 log,未匯出 — 請再匯出一次"
#: header 結論 chip:摘要卡還缺、但工作**沒有在跑**的證據分析(只有摘要 / 報告頁顯示著、或匯出時才啟動 balance / yaw)——不能寫『分析中』
VERDICT_NOT_STARTED = "未執行"
TIP_NOT_STARTED = "切到『摘要』或『報告』頁時開始分析"
#: 匯出對話框的標題與篩選(``products`` 是選目錄)
EXPORT_TITLES = {"page_png": "儲存目前頁的圖", "card_png": "儲存摘要圖(1600×900 PNG)", "report_md": "匯出合併報告(.md)",
                 "proposal_md": "匯出變更提案草案(.md,不是 .param)"}
EXPORT_FILTERS = {"page_png": "PNG 影像 (*.png)", "card_png": "PNG 影像 (*.png)", "report_md": "Markdown (*.md)", "proposal_md": "Markdown (*.md)"}
#: 匯出前要列出『還沒有結果的分析』的種類(其他種類不含分析產物)
_EXPORT_NEEDS_EVIDENCE = ("card_png", "products", "report_md")


@dataclass(frozen=True)
class CompareResult:
    """一次比較(J5 ``advisor-compare``)的結果,只有純資料:分析器的產物 ``data`` / ``md``、配對表(None = 自動配對)、被排除的修改後視窗、
    實際拿去比較的修改後 rate(JSON 往返過、手動配對時是改名後的副本)、當時的基準序號、檢視模型。"""
    data: dict = field(repr=False)
    md: str = field(repr=False)
    mapping: dict | None
    excluded: tuple[str, ...]
    after_used: dict = field(repr=False)
    baseline_serial: int
    view: CompareView | None = field(default=None, repr=False)


def _first_line(msg: str) -> str:
    lines = str(msg or "").strip().splitlines()
    return lines[0].strip() if lines else ""


def _clip(text: str, n: int = _NOTE_CLIP) -> str:
    t = _first_line(text)
    return t if len(t) <= n else t[: n - 1] + "…"


def _stat(path: str | None) -> tuple[int, int] | None:
    """檔案的 ``(st_mtime_ns, st_size)``(背景工作的鍵:同一個檔改過就重跑);``OSError`` 往外丟。"""
    if not path:
        return None
    st = os.stat(path)
    return (st.st_mtime_ns, st.st_size)


def _run_log_params(info: ProfileInfo, ctx) -> tuple[LogParams, tuple[tuple[str, str], ...]]:
    """參數頁的背景工作:log 內的調參參數 + 名單選項(``pid_advisor`` 只在 worker 的函式裡匯入)。"""
    ctx.check()
    ctx.progress("logparams", 0, 1)
    out = (worker.log_params(info), worker.firmware_choices())
    ctx.progress("done", 1, 1)
    return out


def _run_param_file(info: ProfileInfo, a: str, firmware: str | None, b: str | None, ctx) -> ParamFileResult:
    """參數頁的背景工作:載入 .param(sha256 + 名單載入 + 分析器的差異;不在 GUI 執行緒呼叫 ``pid_advisor``)。"""
    ctx.check()
    ctx.progress("params", 0, 1)
    res = worker.param_file(info, a, firmware, b)
    ctx.progress("done", 1, 1)
    return res


class _TabGlyph(QLabel):
    """內層分頁標籤左邊的狀態符號(顏色 + 形狀；滑鼠停留看原因)。不吃滑鼠事件，點它等於點分頁。"""

    def __init__(self) -> None:
        super().__init__("")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.state: str | None = None

    def set_state(self, state: str | None, tip: str = "") -> None:
        self.state = state
        if state is None:
            self.setText("")
            self.setStyleSheet("background:transparent;")
            self.setToolTip("")
            return
        self.setText(STATE_GLYPH[state])
        self.setStyleSheet(f"color:{STATE_COLOR[state]};background:transparent;font-weight:700;")
        self.setToolTip(STATE_TEXT[state] + (chr(10) + tip if tip else ""))


class PidPanel(QWidget):
    seekRequested = pyqtSignal(float)            # 事件頁單擊 / 調參頁診斷 / 摘要卡的證據連結 → 播放頭(絕對 log 秒)
    analyzeRequested = pyqtSignal()              # 「重新分析」→ main_window 重跑引擎 A
    windowRequested = pyqtSignal(float, float)   # 範圍選擇器 / 事件頁雙擊區塊 → 分析區間(絕對 log 秒)
    message = pyqtSignal(str)                    # 給狀態列的一行訊息(例:已存 PNG)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PidPanel")
        self._ld = None
        self._session: PidSession | None = None
        self._info: ProfileInfo | None = None
        self._window: tuple[float, float] | None = None
        self._t: float | None = None
        self._override: str | None = None          # 手動改判的機型(None = 自動偵測)
        self._seg: dict | None = None              # J1 的事件切段產物(證據頁的 J2 / J3 / J4 重用它;None = 還沒有 / 不適用)
        self._seg_stage: CoreStage | None = None
        self._inv_stage: CoreStage | None = None   # J1 的盤點階段(只用它的 note / error 說明『尚未包含』)
        self._core_serial = 0                      # 每次拿到新的事件切段 +1(證據工作的鍵)
        self._ev_window: tuple[float, float] | None = None     # 『重新分析』時的自訂區間(None = 預設視窗)
        self.core_timings: dict[str, float] = {}
        self.last_error = ""
        # ---- Stage 10:產物與狀態(只有純資料:產物 dict、凍結的結果型別、SeriesSink;不留 PidSession / LogIndex)
        self._inventory: tuple[dict, str] | None = None        # 盤點產物 (data, md)(模擬資料沒有)
        self._seg_md = ""                                      # 事件切段的 Markdown(_seg 仍是 dict)
        self._core_error = ""                                  # J1 失敗的訊息(last_error 維持原本的意思:最近一次失敗)
        self._evidence: dict[str, Evidence] = {}               # 證據工作的結果(含只有 note 的不適用結果)
        self._ev_failed: dict[str, str] = {}                   # 證據工作失敗的訊息
        self._log_params: LogParams | None = None
        self._all_params: dict[str, float] = {}                # 整份 PARM(看板的油門 / 濾波卡要 PSC_ / Q_P_ 等引擎 A 沒收的參數;換 log 時算一次)
        self._param_req: tuple[str, str | None] | None = None  # 參數頁要載入的 (槽 A, 槽 B)
        self._param_res: ParamFileResult | None = None
        self._profile_serial = 0                               # 每次拿到機型 +1(參數工作的鍵:群組表依機型而定)
        self._ack = False                                      # D5:『我了解這是未查證草案』,每換一份 log 重設,不存檔
        self._forced_tuning = False                            # 『調參』頁是因為模擬資料才被選的(之後載入真的 log 要切回摘要)
        self._chain_export = False                             # 匯出要求所有證據分析(Stage 11 的匯出流程設定)
        self._summary_model: SummaryModel | None = None
        self._advice: pid_advice.AdviceModel | None = None     # 知識庫判讀(摘要卡建好之後同步建;佔位時 None)
        self._advice_product: tuple[dict, str] | None = None   # GUI 才有的產物 advice:(JSON 往返過的 dict, 報告的『判讀』一節)
        self._advice_error = ""                                # 判讀失敗的訊息(只影響判讀頁,摘要卡與 header 不受影響)
        self._advice_missing = ""                              # 沒有判讀的原因(摘要卡佔位的原因;『尚未包含』用,空的 = 還沒建 → 未執行)
        self._kb_sha256: dict[str, str] | None = None          # 目前判讀產物裡記的知識檔 sha256(版本標記;products(advice=True) 時重算)
        self._tune_t_base = 0.0                                # 引擎 A 報告的顯示零點(set_report 給的)
        # ---- Stage 11:比較與匯出(基準與 export_root 換 log 之後仍在;其餘每換一份 log 重設)
        self._compare: CompareResult | None = None
        self._baseline: Baseline | None = None                 # 修改前基準(D12a:純 dict,換 log 後仍在)
        self._baseline_serial = 0                              # 每換一次基準 +1(比較工作的鍵;不用 id())
        self._otherbin_replace_ok = False                      # 『vs 另一份 .bin』開跑前已經問過要不要取代現有基準
        #: 匯出預設目錄的根(``exporting.ROOT`` = 專案根目錄;測試改成 tmp_path,預設目錄的建立才不會碰到專案的 var/)
        self.export_root: Path = exporting.ROOT

        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(8)
        self.header = PidHeader()
        self.header.windowRequested.connect(self.windowRequested)
        self.header.reanalyzeRequested.connect(self._on_reanalyze)
        self.header.paramLoadRequested.connect(lambda: self._param_dialog("a", switch=True))
        self.header.setBeforeRequested.connect(self._slot(self.set_before))
        self.header.exportRequested.connect(self.export)
        self.header.vehicleOverrideRequested.connect(self._on_override_requested)
        v.addWidget(self.header)

        self.tabs = QTabWidget()
        self.tabs.tabBar().setStyleSheet("QTabBar::tab{padding:7px 8px 7px 15px;}")        # 右邊留給狀態符號
        v.addWidget(self.tabs, 1)
        self.page_summary = SummaryPage()
        self.page_summary.evidenceRequested.connect(self._on_card_evidence)
        self.page_advice = AdvicePage()
        self.page_advice.evidenceRequested.connect(self._on_card_evidence)     # 點中止格的列 / 分層樹的節點:與摘要卡同一條跳轉
        self.page_events = EventsPage()
        self.page_events.seekRequested.connect(self.seekRequested)
        self.page_events.windowRequested.connect(self.windowRequested)
        self.tuning = TuningPanel()
        self.tuning.set_embedded(True)
        self.tuning.seekRequested.connect(self.seekRequested)
        self.tuning.analyzeRequested.connect(self.analyzeRequested)
        self.page_inventory = InventoryPage()
        self.page_tracking = TrackingPage()
        self.page_tracking.seekRequested.connect(self.seekRequested)
        self.page_motors = MotorsPage()
        self.page_yaw = YawPage()
        self.page_params = ParamsPage()
        self.page_params.seekRequested.connect(self.seekRequested)
        self.page_params.loadRequested.connect(lambda slot: self._param_dialog(slot))
        self.page_params.unloadRequested.connect(self._on_params_unload)
        self.page_params.firmwareChanged.connect(lambda _fw: self._maybe_start_paramfile())
        self.page_params.acknowledgedChanged.connect(self.set_acknowledged)
        self.page_params.shown.connect(self._maybe_start_logparams)
        self.page_compare = ComparePage()
        self.page_compare.setBeforeRequested.connect(self._slot(self.set_before))
        self.page_compare.loadJsonRequested.connect(self._slot(self._baseline_json_dialog))
        self.page_compare.loadBinRequested.connect(self._slot(self._baseline_bin_dialog))
        self.page_compare.compareRequested.connect(self._slot(self.run_compare))
        self.page_compare.clearRequested.connect(self._slot(self.clear_baseline))
        self.page_report = ReportPage()
        #: 證據頁:分析種類 → 頁面(J2 / J3 / J4 各對應一頁)
        self.evidence_pages = {"rate": self.page_tracking, "balance": self.page_motors, "yaw": self.page_yaw}
        self.page_board = BoardPage()
        self.page_board.ackChanged.connect(self.set_acknowledged)
        #: 內層分頁(順序固定;12 頁:看板是預設頁〔改版計畫 2〕,判讀緊接在摘要之後)。分頁列藏起來,由 header 的「頁面 ▾」切換
        self._pages: list[tuple[QWidget, str]] = [
            (self.page_board, "看板"), (self.page_summary, "摘要"), (self.page_advice, "判讀"), (self.page_events, "事件"), (self.page_inventory, "盤點"), (self.tuning, "調參"),
            (self.page_tracking, "追蹤"), (self.page_motors, "馬達"), (self.page_yaw, "Yaw"), (self.page_params, "參數"),
            (self.page_compare, "比較"), (self.page_report, "報告")]
        #: 顯示出來就要證據分析的頁 → 要哪幾種(D1;同一組工作鍵,不重複跑):摘要、判讀與報告要全部,比較頁只要 rate
        self._chain_kinds: dict[QWidget, tuple[str, ...]] = {self.page_board: EVIDENCE_KINDS, self.page_summary: EVIDENCE_KINDS, self.page_advice: EVIDENCE_KINDS,
                                                             self.page_report: EVIDENCE_KINDS, self.page_compare: ("rate",)}
        self._glyphs: dict[QWidget, _TabGlyph] = {}
        for page, name in self._pages:
            i = self.tabs.addTab(page, name)
            g = _TabGlyph()
            self._glyphs[page] = g
            self.tabs.tabBar().setTabButton(i, QTabBar.ButtonPosition.RightSide, g)
        self.tabs.tabBar().hide()
        self._page_actions: dict[QWidget, Any] = {}
        menu = self.header.btn_pages.menu()
        for page, name in self._pages:
            a = menu.addAction(name)
            a.triggered.connect(lambda _=False, pg=page: self.tabs.setCurrentWidget(pg))
            self._page_actions[page] = a
        self.tabs.setCurrentWidget(self.page_board)         # 預設頁 = 看板(改版計畫 2;原 D1 的摘要改由「頁面 ▾」切換)
        self.tabs.currentChanged.connect(self._on_inner_tab)

        self.job_core = BackgroundJob("advisor-core", self)
        self.job_core.progress.connect(self._on_progress)
        self.job_core.partial.connect(self._on_partial)
        self.job_core.done.connect(self._on_done)
        self.job_core.failed.connect(self._on_failed)
        #: J2 / J3 / J4:該頁(或摘要頁)第一次顯示才啟動(鍵 = (工作階段, 事件切段序號, 自訂區間))
        self.job_ev = {k: BackgroundJob(f"advisor-{k}", self) for k in EVIDENCE_KINDS}
        for job in self.job_ev.values():
            job.done.connect(self._on_ev_done)
            job.failed.connect(self._on_ev_failed)
        for page in self.evidence_pages.values():
            page.shown.connect(self._ensure_evidence)
        for page in self._chain_kinds:
            page.shown.connect(self._ensure_evidence)
        #: 參數頁的背景工作(Stage 10):log 內的參數(參數頁顯示時)、載入的 .param(使用者要求時)
        self.job_logparams = BackgroundJob("advisor-logparams", self)
        self.job_logparams.done.connect(self._on_logparams_done)
        self.job_logparams.failed.connect(self._on_logparams_failed)
        self.job_paramfile = BackgroundJob("advisor-paramfile", self)
        self.job_paramfile.done.connect(self._on_paramfile_done)
        self.job_paramfile.failed.connect(self._on_paramfile_failed)
        #: 比較頁的背景工作(Stage 11):另一份 .bin 的 rate(鍵只有路徑:結果是跨 log 的基準,換 log 不作廢)、J5 比較(手動)
        self.job_otherbin = BackgroundJob("advisor-otherbin", self)
        self.job_otherbin.done.connect(self._on_otherbin_done)
        self.job_otherbin.failed.connect(self._on_otherbin_failed)
        self.job_compare = BackgroundJob("advisor-compare", self)
        self.job_compare.done.connect(self._on_compare_done)
        self.job_compare.failed.connect(self._on_compare_failed)
        self._summary_timer = QTimer(self)
        self._summary_timer.setSingleShot(True)
        self._summary_timer.setInterval(SUMMARY_DEBOUNCE_MS)
        self._summary_timer.timeout.connect(self._rebuild_summary)
        self._report_timer = QTimer(self)
        self._report_timer.setSingleShot(True)
        self._report_timer.setInterval(REPORT_DEBOUNCE_MS)
        self._report_timer.timeout.connect(self._rebuild_report)
        self.set_logdata(None)
        #: 拖放(D15):面板收 .param／.parm／.json;所有子元件(報告的文字框、下拉、matplotlib 畫布…)都不收,Qt 才會把拖放交給面板
        self.setAcceptDrops(True)
        self._disable_child_drops()

    # ================= 對外 API:TuningPanel 的代理 =================
    def set_report(self, report, t_base: float = 0.0, scope_text: str = "", message: str = "") -> None:
        self._apply_draft(report)                         # 先決定草案模式，匯出鍵的狀態才會跟著報告一起算對
        self.tuning.set_report(report, t_base, scope_text, message)
        self._tune_t_base = float(t_base)
        self._sync_tuning_glyph()
        self._refresh_draft()

    def set_busy(self, on: bool) -> None:
        self.tuning.set_busy(on)

    def report(self):
        return self.tuning.report()

    def selected_axis(self) -> str:
        return self.tuning.selected_axis()

    def select_axis(self, axis: str) -> None:
        self.tuning.select_axis(axis)

    def is_busy(self) -> bool:
        return self.tuning.is_busy()

    # ================= 對外 API:main_window 用 =================
    @property
    def session(self) -> PidSession | None:
        return self._session

    @property
    def profile_info(self) -> ProfileInfo | None:
        return self._info

    def set_logdata(self, ld) -> None:
        """換 log(或清空):取消進行中的 J1、作廢舊結果、各頁回到佔位。分頁正顯示著就開始(下一輪事件)，否則等第一次顯示。
        所有鍵或函式參照到工作階段的背景工作都作廢(舊的 ``PidSession`` / ``LogIndex`` 才會被釋放);『我了解這是未查證草案』重設(D5)。
        修改前基準(``_baseline``)與匯出根目錄留著(D12a);『vs 另一份 .bin』的工作也不作廢(它的鍵只有路徑,結果是跨 log 的基準)。"""
        self.job_core.invalidate()
        for job in self.job_ev.values():
            job.invalidate()
        self.job_logparams.invalidate()
        self.job_paramfile.invalidate()
        self.job_compare.invalidate()
        self._ld = ld
        self._all_params = self._param_values(ld)
        self._info = None
        self._seg = self._seg_stage = self._inv_stage = None
        self._ev_window = None
        self.last_error = ""
        self.core_timings = {}
        self._inventory = None
        self._seg_md = ""
        self._core_error = ""
        self._evidence = {}
        self._ev_failed = {}
        self._log_params = None
        self._param_req = None
        self._param_res = None
        self._chain_export = False
        self._summary_model = None
        self._drop_advice()
        self._kb_sha256 = None
        self._compare = None
        self._ack = False
        self.page_params.reset_ack()
        self._session = PidSession.from_logdata(ld) if ld is not None else None
        s = self._session
        self.header.set_session(s)
        self._apply_draft(None)
        text = MSG_NO_LOG if s is None else MSG_LAZY
        self.page_compare.set_view(None)
        if not self.job_otherbin.active:                   # 舊的比較的狀態文字(已比較 n 個視窗、拒絕原因、比較中…)不屬於新的 log;『vs 另一份 .bin』的進度保留(那個工作不作廢)
            self._status_compare("")
        for page in self._status_pages():
            page.clear(text)
        self.page_compare.set_baseline(self._baseline)        # 基準列不受佔位影響(冪等)
        self._sync_compare_area()                              # 比較 / 報告頁的佔位立刻寫對(不等計時器)
        self._rebuild_report()
        self.page_params.set_load_enabled(s is not None and not s.simulated, "模擬資料沒有 .bin 與 PARM:參數頁只顯示草案" if s is not None else "先載入 log")
        if s is not None and s.simulated:                  # D1:模擬資料只有引擎 A → 『調參』頁;摘要頁寫出原因
            self.tabs.setCurrentWidget(self.tuning)
            self._forced_tuning = True                     # (在切頁之後才設:切頁發出的 currentChanged 不會把它清掉)
        elif s is not None and self._forced_tuning and self.tabs.currentWidget() is self.tuning:
            self.tabs.setCurrentWidget(self.page_board)     # 剛才是模擬資料硬切到『調參』、使用者沒有動:回到預設頁
            self._forced_tuning = False
        self._refresh_draft()
        self._refresh_busy()
        self._sync_glyphs()
        self._schedule_summary()
        self._sync_actions()
        if self._window is not None and s is not None:
            self.header.set_window(*self._window)
        if s is not None:
            # 分頁正顯示著就開始;晚一輪事件再判斷:主視窗換 log 時緊接著會切到別的分頁(那時就是藏著,不該啟動)
            QTimer.singleShot(0, self._activate_if_shown)

    def _activate_if_shown(self) -> None:
        try:
            if self.isVisible():
                self.activate()
        except RuntimeError:                      # 元件已被刪除(測試 / 關閉視窗時計時器才到)
            return

    def activate(self) -> bool:
        """分頁正在顯示:啟動 J1(同一份 log 只啟動一次)。沒有 log、已啟動過、**或分頁藏著** → False(藏著時絕不啟動;第一次顯示由 ``showEvent`` 呼叫)。"""
        s = self._session
        if s is None or not self.isVisible():
            return False
        if s.index is None:                       # 只有位置來源、沒有 LogIndex 的資料:沒有任何訊息可分析
            for page in self._status_pages():
                page.show_na(NOTE_NO_INDEX)
            self.page_compare.set_baseline(self._baseline)
            self._sync_glyphs()
            return False
        started = self.job_core.start(s, lambda ctx: worker.run_core(s.index, s.path, ctx, vehicle=self._override))
        if started:
            self.header.set_busy(True, "分析中 1/3 機型", 0, 3)
            self.page_events.show_pending("分析中…")
            self.page_inventory.show_pending("分析中…")
            for page in (*self.evidence_pages.values(), self.page_params):
                page.show_pending("分析中…" if page.isVisible() else MSG_LAZY)
            self._schedule_summary()
            self._sync_glyphs()
        return started

    def refresh(self) -> bool:
        """強制重跑 J1(『重新分析』、改判機型)。分頁藏著就只作廢,等下一次顯示才重新開始。載入的參數檔(請求)保留:新的機型到了再重新分析它們。"""
        if self._session is None:
            return False
        self.job_core.invalidate()
        for job in self.job_ev.values():
            job.invalidate()
        self.job_logparams.invalidate()
        self.job_paramfile.invalidate()
        self.job_compare.invalidate()
        self._seg = self._seg_stage = self._inv_stage = None
        self._inventory = None
        self._seg_md = ""
        self._core_error = ""
        self._evidence = {}
        self._ev_failed = {}
        self._log_params = None
        self._param_res = None
        self._summary_model = None
        self._drop_advice()
        self._chain_export = False              # 之前的匯出已經結束:重新分析 / 改判之後不再替它啟動藏著的證據分析
        self._compare = None                    # 重新分析:舊的比較(用舊的 rate)作廢
        self.page_compare.set_view(None)
        if not self.job_otherbin.active:        # 舊的比較的狀態文字一起清掉(『vs 另一份 .bin』的進度保留)
            self._status_compare("")
        self.page_events.show_pending("切到這個分頁時開始分析" if not self.isVisible() else "分析中…")
        self.page_inventory.show_pending("切到這個分頁時開始分析" if not self.isVisible() else "分析中…")
        for page in (*self.evidence_pages.values(), self.page_params, self.page_summary, self.page_advice):
            page.show_pending("切到這個分頁時開始分析" if not page.isVisible() else "分析中…")
        self._refresh_busy()
        self._sync_glyphs()
        self._schedule_summary()
        return self.activate()

    @property
    def vehicle_override(self) -> str | None:
        return self._override

    def set_vehicle_override(self, kind: str | None) -> None:
        """手動改判機型(``core.vehicle.KINDS`` 之一;None = 自動偵測)並重跑 J1。引擎 A 有自己的偵測(之後的階段才改吃 profile)，這裡只影響 chip、盤點與事件。
        草案的閘門同時看引擎 A 自己的 QuadPlane 判斷(``gate()``),所以把 Hero 改判成多旋翼仍要勾選確認才匯出。"""
        if kind is not None and kind not in KINDS:
            raise ValueError(f"未知的機型 {kind!r}(可用:{', '.join(KINDS)})")
        self._override = kind
        self.header.set_override(kind)
        self.refresh()

    def _on_override_requested(self, kind) -> None:
        """header 的〔改判 ▾〕(Qt 訊號的槽:例外只記錄)。"""
        try:
            self.set_vehicle_override(kind)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def set_window(self, t0: float, t1: float) -> None:
        """左側欄的分析區間(絕對秒)改了:header 的範圍選擇器與事件頁的區間標示跟著(只動 UI，不重算任何東西)。"""
        self._window = (float(t0), float(t1))
        self.header.set_window(t0, t1)
        self.page_events.set_window(t0, t1)
        for page in self.evidence_pages.values():
            page.follow_range(float(t0), float(t1))          # 剛好等於某個分析視窗就跟著切(其他區間維持原樣)

    def set_time(self, t: float | None) -> None:
        """播放頭(絕對 log 秒)。只轉給目前可見的內層頁；換頁與結果到達時會重送。"""
        self._t = None if t is None else float(t)
        w = self.tabs.currentWidget()
        if w is not None and hasattr(w, "set_time"):
            w.set_time(self._t)

    def shutdown(self) -> None:
        """關閉視窗:停止背景執行緒。先對所有工作發出取消旗標，再用**共用的**期限(1 s)等它們收尾——取消只在階段交界生效，逐一各等 1 s 會讓有幾個工作在跑的視窗關閉時卡好幾秒。
        沒收尾的是 daemon 執行緒，不擋關閉。"""
        self._summary_timer.stop()
        self._report_timer.stop()
        jobs = [self.job_core, *self.job_ev.values(), self.job_logparams, self.job_paramfile, self.job_otherbin, self.job_compare]
        for job in jobs:
            job.invalidate()
        deadline = time.monotonic() + 1.0
        for job in jobs:
            job.stop(timeout=max(0.0, deadline - time.monotonic()))

    def export_png(self, path: str) -> bool:
        """目前這一頁存成 PNG(``main_window.on_export_png`` 的後備；成功回 True)。摘要頁存的是恰好 1600×900 的摘要卡。"""
        w = self.tabs.currentWidget()
        if w is None:
            return False
        if hasattr(w, "export_png"):
            return bool(w.export_png(path))
        if w is self.tuning:
            pw = self.tuning.tabs.currentWidget()
            if isinstance(pw, PlotWidget):
                pw.save_png(path)
                return True
        return bool(w.grab().save(path, "PNG"))

    # ================= 對外 API:Stage 10(產物、摘要、閘門、參數檔) =================
    def products(self, *, advice: bool = False) -> dict[str, tuple[dict, str]]:
        """目前有的分析產物 ``{stem: (data, md)}``(``exporting.PRODUCT_ORDER`` 的順序;與 CLI 的 ``<stem>.json`` / ``<stem>.md`` 同一份內容)。
        只放真的有資料的(不適用 / 失敗 / 還在跑的不放,**沒有 None**);``param_vs_log`` 是 GUI 才有的產物(參數檔 → log 內參數的差異);
        比較:自動配對 → ``compare``(== CLI ``pid compare``),手動配對 → ``compare_manual``(GUI 才有:修改後視窗改名後的副本)。
        ``advice=True``(報告頁、合併報告與各分析的匯出)另含 GUI 才有的 ``advice``(知識庫判讀:``AdviceModel`` 的 JSON 與報告的『判讀』一節);
        預設不含——它不是分析器的產物,沿用的呼叫端(摘要卡的輸入、『有沒有產物』)只看分析產物。"""
        out: dict[str, tuple[dict, str]] = {}
        if advice and self._advice is not None:
            kb = self._kb_digests_now()                          # 知識檔雜湊記『產生這份報告時』的檔(只讀位元組,不解析)
            if self._advice_product is None or (kb is not None and kb != self._kb_sha256):
                self._advice_product = self._advice_bundle(self._advice, kb or {})
            out["advice"] = self._advice_product
        if self._inventory is not None:
            out["inventory"] = self._inventory
        if self._seg is not None:
            out["segments"] = (self._seg, self._seg_md)
        for k in EVIDENCE_KINDS:
            ev = self._evidence.get(k)
            if ev is not None and ev.data is not None:
                out[k] = (ev.data, ev.md)
        res = self._param_res
        if res is not None:
            out["params"] = (res.data, res.md)
            if res.log_diff is not None:
                s = self._session
                out["param_vs_log"] = (res.log_diff, exporting.param_vs_log_md(res.log_diff, file_name=os.path.basename(res.path),
                                                                                log_name=s.name if s is not None else ""))
        c = self._compare
        if c is not None:
            out["compare_manual" if c.mapping else "compare"] = (c.data, c.md)
        return {stem: (data, md) for stem, data, md in exporting.ordered(out)}

    def missing_kinds(self) -> dict[str, str]:
        """還沒有產物的分析 → 原因(``分析中`` / ``未執行`` / ``不適用:…`` / ``失敗:<第一行>``);匯出確認與合併報告的『尚未包含』用。沒有 log → 空的。
        證據分析(rate / balance / yaw)的 ``未執行`` 只用在『之後還會跑』:J1 失敗、或事件切段不適用 / 失敗時它們**永遠不會跑**,寫事件切段的原因
        (與證據頁寫的同一個原因);balance / yaw 不沿用 rate 自己的不適用(rate 不適用時它們照樣會跑)。"""
        s = self._session
        if s is None:
            return {}
        out: dict[str, str] = {}
        core_active = self.job_core.active
        seg_st = self._seg_stage
        for stem, have, st in (("inventory", self._inventory is not None, self._inv_stage), ("segments", self._seg is not None, self._seg_stage)):
            if have:
                continue
            if core_active:
                out[stem] = "分析中"
            elif self._core_error:
                out[stem] = f"失敗:{_first_line(self._core_error)}"
            elif st is not None and st.note:
                out[stem] = f"不適用:{_clip(st.note)}"
            elif st is not None and st.error:
                out[stem] = f"失敗:{_first_line(st.error)}"
            else:
                out[stem] = "未執行"
        for k in EVIDENCE_KINDS:
            ev = self._evidence.get(k)
            if ev is not None and ev.data is not None:
                continue
            if ev is not None and ev.note:
                out[k] = f"不適用:{_clip(ev.note)}"
            elif k in self._ev_failed:
                out[k] = f"失敗:{_first_line(self._ev_failed[k])}"
            elif self.job_ev[k].active:
                out[k] = "分析中"
            elif self._core_error and not core_active:
                out[k] = f"失敗:{_first_line(self._core_error)}"
            elif seg_st is not None and not seg_st.ok and seg_st.note:
                out[k] = f"不適用:{_clip(seg_st.note)}"
            elif seg_st is not None and not seg_st.ok and seg_st.error:
                out[k] = f"失敗:事件切段 {_first_line(seg_st.error)}"
            else:
                out[k] = "未執行"
        return out

    def report_missing(self) -> dict[str, str]:
        """合併報告與匯出確認的『尚未包含』:``missing_kinds()``,有 log 而沒有判讀時另加 ``advice``——判讀失敗(或摘要卡重建失敗)寫
        『判讀(失敗:…)』,摘要卡是佔位時寫同一個原因(``不適用:…`` / ``失敗:…`` / ``分析中`` / ``未執行``),還沒建過寫『未執行』。
        判讀全文只在報告裡(D13),所以缺了它一定要說。"""
        out = self.missing_kinds()
        if self._session is not None and self._advice_product is None:
            if self._advice_error:
                out["advice"] = f"失敗:{_first_line(self._advice_error)}"
            else:
                out["advice"] = self._advice_missing or "未執行"
        return out

    def advice_model(self) -> pid_advice.AdviceModel | None:
        """目前的知識庫判讀(摘要卡還沒建好 / 佔位中 / 判讀失敗是 None)。"""
        return self._advice

    def summary_model(self) -> SummaryModel | None:
        """目前摘要卡的模型(還沒建好 / 佔位中是 None)。與 CLI ``pid card`` 用同一個 ``build_summary``、同樣的輸入。"""
        return self._summary_model

    def gate(self) -> ProposalGate:
        """草案的政策閘門:機型 profile 的閘門與『引擎 A 自己看出是 QuadPlane(``param_prefix == 'Q_A_'``)』的閘門取**比較嚴的**
        (依 ``(show_values, allow_param_export)``;平手取需要勾選確認的)——所以把 Hero 改判成多旋翼仍要勾選才匯出 .param。
        哪一個比較嚴,用**勾選之後**的閘門比(勾選只會放寬),再回傳那一個在目前勾選狀態下的閘門:勾選不會換掉生效的閘門——
        Hero 改判成固定翼 / 直升機永遠是『不提供』(不出現一勾就消失、永遠不會給數值的勾選框)。機型還沒偵測、引擎 A 已經看出 QuadPlane →
        用 QuadPlane 的閘門(還不知道的機型不算『不提供』)。"""
        info = self._info
        fw = bool(info.fw_verified) if info is not None else False
        profiles: list[Any] = [info.profile] if info is not None else []
        rep = self.tuning.report()
        if rep is not None and getattr(rep, "param_prefix", "") == "Q_A_":
            profiles.append(SimpleNamespace(kind="quadplane"))
        if not profiles:
            profiles = [None]

        def strictness(g: ProposalGate) -> tuple[bool, bool, bool]:
            return (g.show_values, g.allow_param_export, not g.requires_ack)

        binding = min(profiles, key=lambda pr: strictness(proposal_gate(pr, fw, True)))
        return proposal_gate(binding, fw, self._ack)

    @property
    def acknowledged(self) -> bool:
        return self._ack

    def set_acknowledged(self, on: bool) -> None:
        """『我了解這是未查證草案』(D5:只存在記憶體,換 log 就重設)。同步參數頁的勾選框(不發訊號)並重畫草案區。"""
        self._ack = bool(on)
        chk = self.page_params.chk_ack
        chk.blockSignals(True)
        chk.setChecked(self._ack)
        chk.blockSignals(False)
        self._apply_draft(self.tuning.report())             # 勾選會開關「調參」頁的 .param 匯出鍵
        self._refresh_draft()

    def load_param_file(self, path: str, slot: str = "a") -> bool:
        """載入一份參數檔到參數頁(``slot`` 'a' = 本檔,換掉兩個槽;'b' = 對照檔,保留 a)。沒有 log / 模擬資料 / 沒有 a 就載 b → 訊息,False。
        機型還沒偵測完就**排隊**(機型到了才開始;參數的群組表依機型而定)。分析在背景工作(sha256、名單載入);只讀,不寫任何東西。"""
        s = self._session
        if slot not in ("a", "b"):
            raise ValueError(f"未知的參數檔槽 {slot!r}(可用:a、b)")
        if s is None:
            self.message.emit("先載入 log")
            return False
        if s.simulated:
            self.message.emit("模擬資料沒有 .bin:參數頁只顯示草案")
            return False
        if slot == "b" and self._param_req is None:
            self.message.emit("先載入參數檔(本檔),再載入對照檔")
            self.page_params.set_status("先載入參數檔(本檔),再載入對照檔")
            return False
        if not os.path.isfile(str(path)):
            why = f"讀不到檔案:{os.path.basename(str(path)) or path}"
            self.page_params.set_status(why)
            self.message.emit(why)
            return False
        if slot == "b" and self._param_req is not None:
            self._param_req = (self._param_req[0], str(path))
        else:
            self._param_req = (str(path), None)
        if self._info is None:
            self.page_params.set_status(MSG_PARAM_QUEUED)
            return True
        return self._maybe_start_paramfile(force=True)

    def export_inputs(self) -> list[str]:
        """匯出時不可以寫在它們旁邊的輸入檔:目前的 log、載入的參數檔(要求的,以及 ``products()`` 實際匯出的那一份結果的——
        新的參數檔還在分析時,產物仍是上一份)、修改前基準的來源(另一份 log 或 rate.json)。"""
        s = self._session
        out: list[str] = []
        if s is not None and s.path and os.path.exists(s.path):
            out.append(s.path)
        if self._param_req is not None:
            out += [p for p in self._param_req if p]
        res = self._param_res
        if res is not None:
            out += [p for p in (res.path, res.against) if p and p not in out]
        b = self._baseline
        if b is not None and b.path and os.path.exists(b.path) and b.path not in out:
            out.append(b.path)
        return out

    def check_export_target(self, path: str) -> None:
        """存檔目標 ``path`` 所在的目錄可以寫嗎(不可以是 log / 參數檔所在的目錄、不可以放著原始 DataFlash log);不行丟 ``ValueError``(訊息給使用者看)。
        沒有 log → 不檢查。給主視窗的『存 PNG』用(Stage 11 的匯出流程在對話框之後也呼叫同一個檢查)。"""
        if self._session is None:
            return
        exporting.check_target(self.export_inputs(), Path(path).parent)

    # ================= 對外 API:Stage 11(修改前基準、比較、報告、匯出) =================
    @property
    def baseline(self) -> Baseline | None:
        """修改前基準(純 dict;換 log 之後仍在,D12a)。"""
        return self._baseline

    @property
    def comparison(self) -> CompareResult | None:
        return self._compare

    def set_before(self) -> bool:
        """〔設為「修改前」〕:目前 log 的 rate 結果(要有視窗)存成基準(JSON 往返過的副本)。已經有基準會先問要不要取代。"""
        s = self._session
        ok, why = self._rate_ready()
        if s is None or not ok:
            self._status_compare(why, error=False)
            return False
        ev = self._evidence["rate"]
        try:
            b = make_baseline(ev.data or {}, "current", s.name, s.path)
        except CompareInputError as e:
            self._status_compare(str(e), error=True)
            return False
        if not self._confirm_replace(b.name):
            return False
        self._cancel_otherbin()
        self._set_baseline(b)
        self._status_compare(f"修改前基準:{b.name}({ORIGIN_TEXT['current']});開修改後的 log,按〔比較〕")
        return True

    def load_baseline_json(self, path: str) -> bool:
        """載入 rate.json 當基準(同步讀:小檔、只用標準庫)。舊格式 / 缺鍵 / 別的分析的 JSON / 壞檔 → 可讀的一句話(狀態列與比較頁),基準不變。"""
        try:
            rate = load_rate_json(path)
            b = make_baseline(rate, "file", os.path.basename(str(path)), str(path))
        except CompareInputError as e:
            self._status_compare(str(e), error=True)
            return False
        if not self._confirm_replace(b.name):
            return False
        self._cancel_otherbin()
        self._set_baseline(b)
        self._status_compare(f"修改前基準:{b.name}({ORIGIN_TEXT['file']},視窗 {len(b.labels)} 個)")
        return True

    def load_baseline_bin(self, path: str) -> bool:
        """『vs 另一份 .bin』:在背景工作對另一份 log 跑 rate(它自己開索引、跑完就關;**不取代目前的 log**),結果當基準。
        同一個檔再載入一次也重跑(``force``)。已經有基準會先問(開跑之前)。"""
        path = str(path)
        if not os.path.isfile(path):
            self._status_compare(f"讀不到檔案:{os.path.basename(path) or path}", error=True)
            return False
        if not self._confirm_replace(os.path.basename(path)):
            return False
        self._otherbin_replace_ok = True
        started = self.job_otherbin.start(("bin", path), lambda ctx: (*worker.rate_of_file(path, ctx), path), force=True)
        self._status_compare(f"分析另一份 log 的追蹤中…({os.path.basename(path)})")
        self._refresh_busy()
        return started

    def clear_baseline(self) -> None:
        """移除修改前基準(只在記憶體;不刪任何檔案)。比較結果一起清掉。"""
        self.job_otherbin.invalidate()
        self._set_baseline(None)
        self._status_compare("")

    def run_compare(self, mapping: Mapping[str, str] | None = None) -> bool:
        """J5:修改前基準 vs 目前 log 的 rate 結果,交給不變的分析器(背景工作)。``mapping``(手動配對):修改後標籤 → 修改前標籤或 ``EXCLUDE``,
        在 GUI 端改名修改後視窗的**副本**再比較;None = 分析器的同名配對。需要基準與目前的 rate 結果,否則寫原因並回 False。"""
        s, b = self._session, self._baseline
        if b is None:
            self._status_compare(MSG_NEED_BASELINE)
            return False
        ev = self._evidence.get("rate")
        if s is None or ev is None or ev.data is None:
            self._status_compare(MSG_NEED_RATE)
            return False
        try:
            after0 = roundtrip(ev.data)
            after, excluded = relabel(after0, mapping, b.labels) if mapping else (after0, ())
        except CompareInputError as e:
            self._status_compare(str(e), error=True)
            return False
        before, serial = b.rate, self._baseline_serial
        mp = dict(mapping) if mapping else None
        key = (serial, s, self._core_serial, self._ev_window, tuple(sorted((mapping or {}).items())))
        started = self.job_compare.start(key, lambda ctx: (*worker.compare_rates(before, after, ctx), after0, after, excluded, mp, serial), force=True)
        if started:
            self._status_compare("比較中…")
            self._refresh_busy()
        return started

    def report_text(self) -> str:
        """合併報告的全文(『報告』頁顯示的與『合併報告 .md』寫出的是同一段);沒有 log → 空字串。"""
        s = self._session
        if s is None:
            return ""
        return exporting.merged_report(self.products(advice=True), log_name=s.name, scope=self._scope_text(), notes=self._report_notes(),
                                       missing=self.report_missing())

    def export(self, kind: str) -> list[str]:
        """〔匯出 ▾〕的一項(對話框流程,§6.3):預設目錄 → 對話框 → 副檔名 → **重新檢查目標目錄** → 確認(還沒有結果的分析、會被覆寫的檔案)→ 寫檔。
        回傳寫出的檔案(取消 / 被拒絕 → 空的)。任何例外只顯示錯誤對話框,不往外丟(Qt 訊號的槽)。"""
        try:
            return self._export_dialog(kind)
        except Exception as e:  # noqa: BLE001 — Qt 訊號的槽:未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()
            try:
                QMessageBox.critical(self, "匯出失敗", f"{type(e).__name__}: {e}")
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            return []

    def export_to(self, kind: str, target: str) -> list[str]:
        """沒有對話框、沒有確認的匯出(測試與對話框之後的寫檔共用同一條路):補副檔名 → 檢查目標目錄(不可以寫在原始 log / 參數檔 / 基準來源旁邊,
        違反丟 ``ValueError``)→ 寫(**已存在的檔案直接覆寫**)。回傳寫出的檔案。"""
        if kind not in exporting.EXPORT_KINDS:
            raise ValueError(f"未知的匯出種類 {kind!r}(可用:{', '.join(exporting.EXPORT_KINDS)})")
        if self._session is None:
            raise ValueError("先載入 log")
        snap = self._snapshot()
        path = exporting.ensure_suffix(kind, str(target))
        out_dir = Path(path) if kind == "products" else Path(path).parent
        exporting.check_target(snap.inputs, out_dir)
        return self._write(kind, path, snap)

    def handle_dropped(self, paths: Iterable[str]) -> None:
        """拖放進來的檔案(D15):.param／.parm → 參數頁載入(槽 A);.json → 比較頁的修改前基準(驗證;換基準先問);其他 → 一行訊息,不處理。"""
        for path in paths:
            path = str(path)
            kind = classify_drop(path)
            if kind == "param":
                if self.load_param_file(path, "a"):
                    self.tabs.setCurrentWidget(self.page_params)
            elif kind == "json":
                self.load_baseline_json(path)
                self.tabs.setCurrentWidget(self.page_compare)          # 成功或失敗都在比較頁看得到(狀態文字)
            else:
                self.message.emit(f"不支援的檔案:{os.path.basename(path) or path}(可拖放 .param／.parm／.json;另一份 .bin 請用『比較』頁的『vs 另一份 .bin…』)")

    # ---- 拖放的 Qt 事件(子元件都不收拖放,事件一律到這裡) ----
    @staticmethod
    def _local_paths(ev) -> list[str]:
        md = ev.mimeData()
        if md is None or not md.hasUrls():
            return []
        return [u.toLocalFile() for u in md.urls() if u.isLocalFile()]

    def dragEnterEvent(self, ev):  # noqa: N802
        try:
            if self._local_paths(ev):
                ev.acceptProposedAction()
            else:
                ev.ignore()
        except Exception:  # noqa: BLE001 — Qt 事件處理內未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()

    def dragMoveEvent(self, ev):  # noqa: N802
        self.dragEnterEvent(ev)

    def dropEvent(self, ev):  # noqa: N802
        try:
            paths = self._local_paths(ev)
            if not paths:
                ev.ignore()
                return
            ev.setDropAction(Qt.DropAction.CopyAction)
            ev.accept()
            self.handle_dropped(paths)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _disable_child_drops(self) -> None:
        """所有子元件都不收拖放(報告的 ``QPlainTextEdit`` 與它的 viewport、下拉、matplotlib 畫布…),Qt 才會把拖放交給面板。"""
        for w in self.findChildren(QWidget):
            w.setAcceptDrops(False)

    # ================= 內部 =================
    def _status_pages(self) -> list[Any]:
        """有佔位 / 狀態符號契約的內層頁(『調參』頁以外的全部;參數頁的契約只作用在事實區)。頁面契約是 duck typing
        (``state`` / ``state_tip`` / ``clear`` / ``show_pending`` / ``show_na`` / ``show_failure``),所以型別寫 ``Any``。"""
        return [p for p, _name in self._pages if p is not self.tuning and p is not self.page_board]

    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        try:
            self._disable_child_drops()          # 之後才建的子元件(chip、配對下拉、…)也不收拖放
            self.activate()
        except Exception:  # noqa: BLE001 — Qt 事件處理內未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()

    @staticmethod
    def _slot(fn):
        """包成 Qt 訊號的槽:例外只記錄(槽內未捕捉的例外會讓 PyQt6 直接中止程式)。"""
        def run(*args):
            try:
                fn(*args)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        return run

    def _on_reanalyze(self) -> None:
        custom = self._window if (self.header.range_kind() == RANGE_CUSTOM and self._window is not None) else None
        self._ev_window = custom                # 範圍是『自訂』:證據頁以那個區間重算;其他情況用分析器的預設視窗
        self.refresh()
        self.analyzeRequested.emit()

    def _on_inner_tab(self, _i: int) -> None:
        w = self.tabs.currentWidget()
        self._sync_pages_button()
        if w is not self.tuning:
            self._forced_tuning = False             # 使用者(或程式)換到別頁:不再是『因為模擬資料才停在調參』
        if w is not None and hasattr(w, "set_time"):
            w.set_time(self._t)
        self._ensure_evidence()
        self._maybe_start_logparams()

    # ---- 草案模式 ----
    def _draft_wanted(self, report) -> bool:
        info = self._info
        if info is not None and proposal_gate(info.profile, info.fw_verified, acknowledged=False).draft:
            return True
        return report is not None and getattr(report, "param_prefix", "") == "Q_A_"      # 引擎 A 自己看出是 QuadPlane(J1 還沒回來也一樣擋)

    def _apply_draft(self, report) -> None:
        draft = self._draft_wanted(report)
        self.tuning.set_draft_only(draft, DRAFT_REASON if draft else "", export_ok=draft and self.gate().allow_param_export)

    def _refresh_draft(self) -> None:
        """參數頁的草案區跟著引擎 A 的報告、機型與勾選重畫(『調參』頁維持 Stage 6 的行為,不受影響,D6)。"""
        try:
            s = self._session
            self.page_params.set_draft(self.tuning.report(), self.gate(), s.t_base if s is not None else self._tune_t_base)
        except Exception:  # noqa: BLE001 — 由訊號 / 計時器呼叫:未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()
        self._refresh_board()

    @staticmethod
    def _param_values(ld) -> dict[str, float]:
        idx = getattr(ld, "index", None) if ld is not None else None
        try:
            return dict(idx.param_values()) if idx is not None else {}
        except Exception:  # noqa: BLE001 — 讀不到 PARM 時看板只少現在值,不影響其他頁
            return {}

    def _refresh_board(self) -> None:
        """看板跟著引擎 A 的報告、閘門(機型 / 勾選)、整份 PARM 與 balance 證據重畫。"""
        try:
            s = self._session
            t_base = s.t_base if s is not None else self._tune_t_base
            rep = self.tuning.report()
            self.page_board.set_data(rep, self.gate(), self._all_params, t_base)
            if rep is None and s is not None:              # 已載入 log:照主視窗給調參頁的訊息寫(還沒分析 / 區間無效 / 分析失敗)
                msg = self.tuning.lbl_msg.text()
                if msg.startswith("分析失敗"):
                    self.page_board.show_failure(msg.split(":", 1)[-1].strip() or msg)
                elif msg:
                    self.page_board.clear(msg)
            self._refresh_board_motors()
            self._sync_board_glyph()
        except Exception:  # noqa: BLE001 — 由訊號 / 計時器呼叫:未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()

    def _refresh_board_motors(self) -> None:
        """看板的馬達卡:有 balance 產物就畫;沒有時照馬達頁的狀態寫原因(事件切段 / J1 不適用或失敗時 balance 不會啟動)。"""
        ev = self._evidence.get("balance")
        if ev is not None and ev.data is not None:
            self.page_board.set_balance(ev.data)
            return
        st = self.page_motors.state
        if st == STATUS_FAIL:
            self.page_board.set_balance(None, self.page_motors.state_tip or self._ev_failed.get("balance", ""), "失敗")
        elif st == STATUS_NA:
            self.page_board.set_balance(None, self.page_motors.state_tip, "不適用")
        else:
            self.page_board.set_balance(None)

    def _sync_board_glyph(self) -> None:
        self._set_glyph(self.page_board, self.page_board.state, self.page_board.state_tip)

    def _sync_pages_button(self) -> None:
        cur = self.tabs.currentWidget()
        name = next((n for p, n in self._pages if p is cur), "")
        self.header.btn_pages.setText(f"{name} ▾")

    def _sync_actions(self) -> None:
        """header 的〔設為「修改前」〕、匯出項目與比較頁的按鈕跟著產物 / 摘要模型更新(停用一定附原因)。
        目前頁 PNG ⇔ 有 log;摘要圖 ⇔ 有摘要模型;各分析 / 合併報告 ⇔ 有產物;變更提案草案 ⇔ 有 log(內容受閘門管制,D14)。"""
        try:
            s = self._session
            h = self.header
            ok, why = self._rate_ready()
            h.set_before_enabled(ok, why)
            self.page_compare.set_ready(ok, why)
            has_products = bool(self.products())
            no_card, no_products = self._no_card_reason(), self._no_products_reason()
            h.set_export_enabled("page_png", s is not None, "先載入 log")
            h.set_export_enabled("card_png", self._summary_model is not None, no_card)
            h.set_export_enabled("products", has_products, no_products)
            h.set_export_enabled("report_md", has_products, no_products)
            h.set_export_enabled("proposal_md", s is not None, "先載入 log")
        except Exception:  # noqa: BLE001 — 由計時器 / 訊號的槽呼叫
            traceback.print_exc()

    def _no_card_reason(self) -> str:
        """摘要圖停用的原因:只有分析還**可能**做出摘要卡時才叫使用者切到摘要頁;只有位置 / 模擬資料 / J1 失敗 / 事件切段不適用或失敗 → 寫那個原因
        (與摘要頁的佔位同一套順序,``_build_summary_now``)。"""
        s = self._session
        if s is not None and s.index is None:
            return NOTE_NO_INDEX
        if s is not None and s.simulated:
            return SUMMARY_SIMULATED
        if self._core_error:
            return f"分析失敗:{_first_line(self._core_error)}"
        st = self._seg_stage
        if st is not None and st.note:
            return f"不適用:{gui_text(st.note)}"
        if st is not None and st.error:
            return f"事件切段失敗:{_first_line(st.error)}"
        return MSG_NO_CARD

    def _no_products_reason(self) -> str:
        """各分析 / 合併報告停用的原因(同 ``_no_card_reason``:分析做不出任何產物時不叫使用者去開頁面)。"""
        s = self._session
        if s is not None and s.index is None:
            return NOTE_NO_INDEX
        if s is not None and s.simulated:
            return REPORT_SIMULATED
        if self._core_error:
            return f"分析失敗:{_first_line(self._core_error)}"
        return MSG_NO_PRODUCTS

    def _rate_ready(self) -> tuple[bool, str]:
        """目前 log 有沒有可以當基準 / 拿來比較的 rate 結果(有視窗);沒有 → 原因。原因與比較頁結果區的佔位同一套順序(``_sync_compare_area``):
        只有位置 / 模擬資料 / J1 失敗 / 事件切段不適用或失敗 / rate 失敗或不適用時寫真正的原因;只有分析還會做出 rate 時才叫使用者去開頁面。"""
        s = self._session
        if s is None:
            return False, "先載入 log"
        ev = self._evidence.get("rate")
        if ev is not None and ev.data is not None:
            return (True, "") if ev.data.get("windows") else (False, MSG_RATE_EMPTY)
        if s.index is None:
            return False, NOTE_NO_INDEX
        if s.simulated:
            return False, COMPARE_SIMULATED
        if self._core_error:
            return False, f"分析失敗:{_first_line(self._core_error)}"
        st = self._seg_stage
        if st is not None and st.note:
            return False, f"不適用:{gui_text(st.note)}"
        if st is not None and st.error:
            return False, f"事件切段失敗:{_first_line(st.error)}"
        if "rate" in self._ev_failed:
            return False, f"追蹤分析失敗:{_first_line(self._ev_failed['rate'])}(可按〔重新分析〕)"
        if ev is not None:
            return False, f"不適用:{gui_text(ev.note)}" if ev.note else "追蹤分析不適用"
        if self.job_ev["rate"].active:
            return False, "追蹤分析中…"
        if self.job_core.active:
            return False, "分析中…"
        return False, TIP_BEFORE_NEED

    # ---- 分頁標籤的狀態符號 ----
    def _set_glyph(self, page: QWidget, state: str | None, tip: str = "") -> None:
        a = self._page_actions.get(page) if hasattr(self, "_page_actions") else None
        if a is not None:
            name = next((n for p, n in self._pages if p is page), "")
            a.setText(f"{name} {STATE_GLYPH[state]}" if state is not None else name)
        self._glyphs[page].set_state(state, tip)

    def _sync_tuning_glyph(self) -> None:
        rep = self.tuning.report()
        if rep is None:
            self._set_glyph(self.tuning, None)
            return
        if rep.flight_s <= 0 or not rep.axes:                  # 範圍內沒有飛行資料(例:地面 log):不是『正常』，是不適用
            self._set_glyph(self.tuning, STATUS_NA, "範圍內沒有可分析的飛行資料")
            return
        sev = rep.verdict
        state = STATUS_BAD if sev == SEV_BAD else STATUS_WARN if sev == SEV_WARN else STATUS_DONE          # 引擎 A 沒旗標 = 已分析，不是『正常』
        tip = ""
        if self.tuning.is_draft_only():
            state, tip = STATUS_WARN if state == STATUS_DONE else state, "草案（啟發式，未經證據驗證）"
        self._set_glyph(self.tuning, state, tip)

    def _sync_glyphs(self) -> None:
        for page in self._status_pages():
            self._set_glyph(page, page.state, page.state_tip)
        self._sync_tuning_glyph()
        self._refresh_board_motors()
        self._sync_board_glyph()

    # ---- J1 的訊號 ----
    def _on_progress(self, _gen: int, _name: str, stage: str, done: int, total: int) -> None:
        if stage in CORE_STAGE_TEXT:
            self.header.set_busy(True, f"分析中 {done + 1}/{total} {CORE_STAGE_TEXT[stage]}", done, total)

    def _on_partial(self, _gen: int, _name: str, stage: str, st: CoreStage) -> None:
        s = self._session
        if s is None:
            return
        if stage == STAGE_PROFILE:
            if st.ok:
                self._info = st.value
                self._profile_serial += 1
                self.header.set_profile(self._info)
                self._apply_draft(self.tuning.report())
                self._sync_tuning_glyph()
                self._refresh_draft()
                self._maybe_start_logparams()
                self._maybe_start_paramfile()          # 機型偵測前就要求載入的參數檔(排隊中)現在開始
            return
        if self._info is None:
            return
        prof = self._info.profile
        if stage == STAGE_INVENTORY:
            self.page_inventory.set_stage(st, prof)
            self._inv_stage = st
            if st.ok and getattr(st.value, "data", None) is not None:      # 模擬資料送的是 value=None 的 N/A
                self._inventory = (st.value.data, st.value.md)
        elif stage == STAGE_SEGMENTS:
            self.page_events.set_stage(st, s, prof)
            if self._window is not None:
                self.page_events.set_window(*self._window)
            if self.tabs.currentWidget() is self.page_events:
                self.page_events.set_time(self._t)
            self._seg_stage = st
            self._seg = st.value if st.ok else None
            self._seg_md = st.md if st.ok else ""
            self._core_serial += 1
            self.header.set_advisor_windows(st.extra if st.ok else ())
            if st.ok:
                self._ensure_evidence()
            else:                                    # 事件切段不適用 / 失敗:證據頁沒有視窗可分析，寫出同一個原因
                for page in self.evidence_pages.values():
                    if st.note:
                        page.show_na(st.note)
                    else:
                        page.show_failure(st.error)
        self._schedule_summary()
        self._sync_glyphs()

    def _on_done(self, _gen: int, _name: str, timings) -> None:
        self.core_timings = dict(timings or {})
        self._refresh_busy()
        self._ensure_evidence()                      # J1 結束後才可能有證據頁等著(它們顯示著、事件切段剛到)
        self._schedule_summary()

    def _on_failed(self, _gen: int, _name: str, msg: str) -> None:
        self.last_error = msg
        self._core_error = msg
        self._drop_advice()
        for page in self._status_pages():
            page.show_failure(msg)
        self.page_compare.set_baseline(self._baseline)        # 基準列不受佔位影響(冪等)
        self._refresh_busy()
        self._sync_glyphs()
        self._schedule_summary()

    # ---- J2 / J3 / J4:證據頁的背景工作(該頁或摘要頁第一次顯示才啟動) ----
    def _refresh_busy(self) -> None:
        """忙碌條:J1 在跑就用 J1 自己的階段文字；否則看證據 / 參數工作(『分析中 追蹤、Yaw』，不確定進度的來回條)；都沒有就收起。"""
        if self.job_core.active:
            return
        busy = [EVIDENCE_TEXT[k] for k in EVIDENCE_KINDS if self.job_ev[k].active]
        if self.job_logparams.active or self.job_paramfile.active:
            busy.append("參數")
        if self.job_otherbin.active:
            busy.append("修改前 log")
        if self.job_compare.active:
            busy.append("比較")
        if busy:
            self.header.set_busy(True, "分析中 " + "、".join(busy), 0, 0)
        else:
            self.header.set_busy(False)

    def _ensure_evidence(self) -> None:
        """目前**看得到**的證據頁，若還沒開始分析就啟動它的背景工作(藏著的頁面絕不啟動；事件切段還沒回來就等它回來)；
        看得到的摘要頁(D1)同樣啟動它要的證據分析(同一組鍵:不重複跑)。"""
        for kind, page in self.evidence_pages.items():
            if page.isVisible():
                self._start_evidence(kind)
        for page, kinds in self._chain_kinds.items():
            if page.isVisible():
                self._ensure_chain(page, kinds)
        if self._chain_export:
            if self.isVisible():
                self._ensure_chain(self, EVIDENCE_KINDS)
            seg_dead = self._seg_stage is not None and not self._seg_stage.ok         # 事件切段不適用 / 失敗:證據分析永遠不會跑
            if all(k in self._evidence or k in self._ev_failed for k in EVIDENCE_KINDS) or seg_dead or self._core_error:
                self._chain_export = False

    def _rate_key(self) -> tuple | None:
        s = self._session
        return None if s is None else (s, self._core_serial, self._ev_window)

    def _rate_settled(self) -> bool:
        """目前這份事件切段的 rate 工作做完了(成功或失敗;鍵相同而且不在跑)。"""
        job = self.job_ev["rate"]
        key = self._rate_key()
        return key is not None and job.key == key and not job.active

    def _ensure_chain(self, trigger: QWidget, kinds) -> None:
        """``trigger`` 顯示著:先 rate(第一張摘要卡要它;三個執行緒同時跑會互相拖慢),rate 結束後才啟動其他種類。"""
        if "rate" in kinds:
            self._start_evidence("rate", trigger)
            if not self._rate_settled():
                return
        for k in kinds:
            if k != "rate":
                self._start_evidence(k, trigger)

    def _start_evidence(self, kind: str, trigger: QWidget | None = None) -> bool:
        s, info, seg = self._session, self._info, self._seg
        page = self.evidence_pages[kind]
        gate_w = trigger if trigger is not None else page
        visible = gate_w.isVisible()
        if s is None or info is None or seg is None or info.log is None or not visible:
            if trigger is None and s is not None and page.isVisible() and self.job_core.active and page.data is None and page.placeholder_text == MSG_LAZY:
                page.show_pending(MSG_WAIT_SEG)          # 已經在這一頁上、只是在等 J1 的事件切段:不要還寫著『切到這個分頁時開始分析』
            return False
        win = self._ev_window
        t0, t1 = (None, None) if win is None else win
        started = self.job_ev[kind].start((s, self._core_serial, win), lambda ctx: worker.run_evidence(kind, info, seg, ctx, t0=t0, t1=t1))
        if started:
            page.show_pending("分析中…")
            self._refresh_busy()
            self._sync_glyphs()
            self._schedule_summary()
        return started

    def _on_ev_done(self, _gen: int, _name: str, ev: Evidence) -> None:
        s, info = self._session, self._info
        if s is None or info is None or ev.kind not in self.evidence_pages:
            return
        self._evidence[ev.kind] = ev
        self._ev_failed.pop(ev.kind, None)
        page = self.evidence_pages[ev.kind]
        page.set_result(ev, s, info.profile, self._seg, self._window)
        if ev.kind == "balance":
            self._refresh_board()                        # 看板的馬達卡
        if ev.kind in EVIDENCE_TILES:                    # 盤點磚跟著證據判定:訊息齊全、但沒有可分析的飛行(例:從未解鎖的 log)的磚不能寫成一切就緒
            self.page_inventory.set_evidence(ev.kind, page.state_tip if page.state == STATUS_NA else None)
        if self.tabs.currentWidget() is page:
            page.set_time(self._t)
        self._refresh_busy()
        self._sync_glyphs()
        self._schedule_summary()
        if ev.kind == "rate" or self._chain_export:
            self._ensure_evidence()                      # 摘要頁的鏈:rate 結束才啟動 balance / yaw;匯出要求的鏈全部有結果時放下

    def _on_ev_failed(self, _gen: int, name: str, msg: str) -> None:
        kind = name.split("-", 1)[-1]
        page = self.evidence_pages.get(kind)
        if page is not None:
            page.show_failure(msg)
            self._ev_failed[kind] = msg
            self._evidence.pop(kind, None)
        self.last_error = msg
        self._refresh_busy()
        if kind == "balance":
            self._refresh_board()                        # 看板的馬達卡寫失敗原因
        self._sync_glyphs()
        self._schedule_summary()
        if kind == "rate" or self._chain_export:
            self._ensure_evidence()

    # ---- 摘要卡(Stage 10) ----
    def _schedule_summary(self) -> None:
        """產物變了:50 ms 後重建摘要卡(同一輪到達的幾個結果只重建一次);報告頁也跟著排程。"""
        self._summary_timer.start()
        self._schedule_report()

    def _rebuild_summary(self) -> None:
        """計時器的槽:重建摘要卡;任何例外只記錄並寫在摘要頁(計時器槽內未捕捉的例外會讓 PyQt6 直接中止程式)。"""
        try:
            self._build_summary_now()
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._summary_model = None
            self._drop_advice()
            self._advice_error = f"{type(e).__name__}: {e}"                       # 沒有卡片就沒有判讀(判讀依卡片的列):『尚未包含』寫同一個失敗
            try:
                self.page_summary.show_failure(self._advice_error)
                self.header.set_verdict(None)
                self.page_advice.show_failure(self._advice_error)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        try:
            self._sync_compare_area()
            self._sync_actions()
            self._sync_glyphs()
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _summary_placeholder(self, how: str, text: str) -> None:
        """摘要卡換成佔位:判讀頁跟著換成同一個佔位(同一個原因),並放掉舊的判讀;『尚未包含』記下同一個原因。"""
        self._summary_model = None
        getattr(self.page_summary, how)(text)
        self.header.set_verdict(None)
        missing = {"show_na": f"不適用:{_clip(text)}", "show_failure": f"失敗:{_first_line(text)}",
                   "show_pending": "未執行" if text == MSG_LAZY else "分析中"}.get(how, "")
        self._drop_advice(missing)
        getattr(self.page_advice, how)(text)

    def _drop_advice(self, missing: str = "") -> None:
        """放掉判讀(模型、產物、失敗訊息);``missing`` = 『尚未包含』要寫的原因(空的 = 未執行)。"""
        self._advice = self._advice_product = None
        self._advice_error = ""
        self._advice_missing = missing

    def _build_summary_now(self) -> None:
        s = self._session
        if s is None:
            self._summary_placeholder("clear", MSG_NO_LOG)
            return
        if s.index is None:                                  # 只有位置來源(同 activate() 寫的原因)
            self._summary_placeholder("show_na", NOTE_NO_INDEX)
            return
        if s.simulated:
            self._summary_placeholder("show_na", SUMMARY_SIMULATED)
            return
        if self._core_error:
            self._summary_placeholder("show_failure", self._core_error)
            return
        st = self._seg_stage
        if st is not None and st.note:
            self._summary_placeholder("show_na", st.note)
            return
        if st is not None and st.error:
            self._summary_placeholder("show_failure", st.error)
            return
        if self._seg is None or self._info is None:
            self._summary_placeholder("show_pending", "分析中…" if self.job_core.active else MSG_LAZY)
            return
        if "rate" not in self._evidence and "rate" not in self._ev_failed:
            self._summary_placeholder("show_pending", MSG_PENDING_RATE if self.job_ev["rate"].active else MSG_LAZY)
            return
        info = self._info
        products = {k: d for k, (d, _md) in self.products().items() if k in LOG_STEMS}
        failed = dict(self._ev_failed)
        inv = self._inv_stage
        if self._inventory is None and inv is not None and inv.error:       # J1 的盤點階段失敗(事件切段照做):與 CLI pid card 的 run.errors 同樣的輸入
            failed["inventory"] = inv.error
        pending = [k for k in EVIDENCE_KINDS if k not in self._evidence and k not in self._ev_failed]
        notes = {k: e.note for k, e in self._evidence.items() if e.data is None and e.note}
        model = build_summary(products, (), info.profile, s.t_base, pending=pending, failed=failed, notes=notes)
        rate_ev = self._evidence.get("rate")
        sinks = {"rate": rate_ev.sink} if rate_ev is not None and rate_ev.sink is not None else {}
        self._summary_model = model
        self.page_summary.set_model(model, sinks)
        self._build_advice(products, model, info.profile, pending, failed, notes)
        # header 的結論 chip:摘要卡還缺、而且工作沒有在跑的證據分析(只有摘要 / 報告頁顯示著才啟動 balance / yaw)→ 中性的『未執行』,
        # 不寫『分析中』、也不用缺了它們才推得出的『未見旗標』(卡片本身不變:它只在摘要頁看,那時鏈已經啟動)。已經旗標的結論(失敗 / 有問題 /
        # 注意)是真的,缺的分析改變不了它——照常顯示,tooltip 另外列出還沒跑的分析
        not_started = [k for k in model.pending if k in self.job_ev and not self.job_ev[k].active]
        if not_started:
            names = "、".join(EVIDENCE_TEXT.get(k, k) for k in not_started)
            tip = f"{VERDICT_NOT_STARTED}:{names}({TIP_NOT_STARTED})"
            if model.verdict in (STATUS_FAIL, STATUS_BAD, STATUS_WARN):
                self.header.set_verdict(model.verdict, f"{model.headline}\n{tip}", model.verdict_text)
            else:
                self.header.set_verdict(STATUS_NA, tip, VERDICT_NOT_STARTED)
        else:
            self.header.set_verdict(model.verdict, model.headline, model.verdict_text)

    def _build_advice(self, products: Mapping[str, dict], model: SummaryModel, profile, pending: list[str], failed: Mapping[str, str],
                      notes: Mapping[str, str]) -> None:
        """摘要卡建好之後**同步**建知識庫判讀(``core.pid_advice.evaluate``:同一份產物、同一張卡片、同樣的 pending / failed / notes;範圍只取自卡片)。
        在**自己的** try/except 裡:規則表讀不到、驗證失敗或評估丟例外,只讓判讀頁顯示失敗佔位——摘要卡與 header 已經畫好,不受影響。"""
        try:
            adv = pid_advice.evaluate(pid_advice.load_registry(), products, model, profile, pending=pending, failed=failed, notes=notes)
            product = self._advice_bundle(adv, self._kb_digests_now() or {})
            self.page_advice.set_model(adv)
        except Exception as e:  # noqa: BLE001 — 計時器槽內:判讀的失敗不能波及摘要卡
            traceback.print_exc()
            self._drop_advice()
            self._advice_error = f"{type(e).__name__}: {e}"
            try:
                self.page_advice.show_failure(self._advice_error)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            return
        self._advice, self._advice_product, self._advice_error = adv, product, ""

    @staticmethod
    def _kb_digests_now() -> dict[str, str] | None:
        """知識檔的 sha256;讀不到(別的程式鎖住檔案、存檔途中被換掉)→ None。版本標記讀失敗不能拖垮判讀、報告頁或任何匯出。"""
        try:
            return pid_advice.kb_digests()
        except OSError:
            traceback.print_exc()
            return None

    def _advice_bundle(self, adv: pid_advice.AdviceModel, kb: dict[str, str]) -> tuple[dict, str]:
        """判讀產物 ``(JSON 往返過的 dict, 報告的『判讀』一節)``,版本記規則表檔案 sha256(與 ``load_registry`` 共用快取,不再讀檔)與給定的知識檔 sha256
        (空的 = 這次讀不到,報告不印知識檔雜湊;下一次產生報告時再讀)。兩樣都建好才記下 ``_kb_sha256``,不會和產物對不上。"""
        reg_sha = pid_advice.registry_file_sha256()
        data = json.loads(json.dumps(dataclasses.asdict(adv), ensure_ascii=False))
        data["provenance"] = {"registry_sha256": reg_sha, "kb_sha256": dict(sorted(kb.items()))}
        product = (data, pid_advice.to_markdown(adv, registry_sha256=reg_sha, kb_sha256=kb))
        self._kb_sha256 = dict(kb)
        return product

    def _on_card_evidence(self, ref) -> None:
        """點摘要卡的檢查列:切到那個分析的頁;有時間範圍就讓證據頁跟著那個視窗並把播放頭移過去(``seekRequested``;不發 ``windowRequested``——那會重跑引擎 A)。"""
        try:
            pages = dict(zip(_CARD_PAGES, (self.page_tracking, self.page_motors, self.page_yaw, self.page_events, self.page_inventory), strict=True))
            page = pages.get(getattr(ref, "product", ""))
            if page is None:
                return
            self.tabs.setCurrentWidget(page)
            if ref.t0 is not None:
                if page in self.evidence_pages.values():
                    page.follow_range(float(ref.t0), float(ref.t1))
                self.seekRequested.emit(float(ref.t0))
        except Exception:  # noqa: BLE001 — Qt 訊號的槽:未捕捉的例外會讓 PyQt6 直接中止程式
            traceback.print_exc()

    # ---- 參數頁(Stage 10) ----
    def _maybe_start_logparams(self) -> bool:
        """參數頁**顯示著**而且機型已偵測:啟動 log 內參數的背景工作(鍵 = (工作階段, 機型序號);同一份 log、同一個機型只做一次)。"""
        s, info = self._session, self._info
        if s is None or info is None or not self.page_params.isVisible():
            return False
        started = self.job_logparams.start((s, self._profile_serial), lambda ctx: _run_log_params(info, ctx))
        if started:
            self.page_params.show_pending("分析中…")
            self._refresh_busy()
            self._sync_glyphs()
        return started

    def _on_logparams_done(self, _gen: int, _name: str, result) -> None:
        try:
            s = self._session
            if s is None:
                return
            lp, choices = result
            self._log_params = lp
            self.page_params.set_firmware_choices(choices)
            self.page_params.set_log_params(lp, s.t_base)
            self.page_params.set_param_file(self._param_res)      # 佔位時放掉的參數檔結果:重新畫上
            self._refresh_busy()
            self._sync_glyphs()
        except Exception as e:  # noqa: BLE001 — 訊號的槽
            traceback.print_exc()
            self.page_params.show_failure(f"{type(e).__name__}: {e}")

    def _on_logparams_failed(self, _gen: int, _name: str, msg: str) -> None:
        try:
            self.page_params.show_failure(msg)
            self._refresh_busy()
            self._sync_glyphs()
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _maybe_start_paramfile(self, force: bool = False) -> bool:
        """有載入請求、機型已偵測:背景分析參數檔(鍵含兩個檔的修改時間與大小、名單;``force`` = 使用者重新要求,同一個檔也重跑)。"""
        req, info, s = self._param_req, self._info, self._session
        if req is None or info is None or s is None:
            return False
        a, b = req
        fw = self.page_params.firmware()
        try:
            key = (s, self._profile_serial, a, _stat(a), b, _stat(b), fw)
        except OSError as e:
            self.page_params.set_status(f"讀不到檔案:{e.strerror or e}")
            self.message.emit(f"讀不到參數檔:{e.strerror or e}")
            return False
        started = self.job_paramfile.start(key, lambda ctx: _run_param_file(info, a, fw, b, ctx), force=force)
        if started:
            self.page_params.set_status("分析參數檔中…")
            self._refresh_busy()
        return started

    def _on_paramfile_done(self, _gen: int, _name: str, res) -> None:
        try:
            if self._session is None:
                return
            self._param_res = res
            self.page_params.set_param_file(res)
            self.page_params.set_status("")
            self._refresh_busy()
            self._sync_glyphs()
            self._sync_actions()
            self._schedule_report()
        except Exception as e:  # noqa: BLE001 — 訊號的槽
            traceback.print_exc()
            self.page_params.set_status(f"{type(e).__name__}: {e}")

    def _on_paramfile_failed(self, _gen: int, _name: str, msg: str) -> None:
        """參數檔的工作失敗(例:讀檔被拒)。失敗的是目前的要求;留著的上一份結果是**別的檔**時就放掉它(頁面、產物、報告、草案的 sha256
        都不能把舊檔的結果當成這次要求的)。"""
        try:
            first = _first_line(msg)
            self.page_params.set_status(first)
            self.message.emit(first)
            res, req = self._param_res, self._param_req
            if res is not None and (req is None or (res.path, res.against) != tuple(req)):
                self._param_res = None
                self.page_params.set_param_file(None)
                self._sync_glyphs()
                self._sync_actions()
                self._schedule_report()
            self._refresh_busy()
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _on_params_unload(self) -> None:
        self._param_req = self._param_res = None
        self.job_paramfile.invalidate()
        self.page_params.set_param_file(None)
        self.page_params.set_status("")
        self._refresh_busy()
        self._sync_glyphs()
        self._sync_actions()
        self._schedule_report()

    def _param_dialog(self, slot: str = "a", switch: bool = False) -> None:
        """選檔對話框 → ``load_param_file``(header 的〔載入 .param…〕會順便切到參數頁)。"""
        try:
            s = self._session
            start = os.path.dirname(s.path) if s is not None and s.path and os.path.exists(s.path) else ""
            title = "載入參數檔" if slot == "a" else "載入對照參數檔(--against)"
            path, _flt = QFileDialog.getOpenFileName(self, title, start, "參數檔 (*.param *.parm);;所有檔案 (*)")
            if path and self.load_param_file(path, slot) and switch:
                self.tabs.setCurrentWidget(self.page_params)
        except Exception:  # noqa: BLE001 — 訊號的槽
            traceback.print_exc()

    # ---- 報告頁(Stage 11) ----
    def _schedule_report(self) -> None:
        """產物 / 比較 / 參數檔變了:100 ms 後重建報告頁(同一輪的幾個變化只重建一次)。"""
        self._report_timer.start()

    def _rebuild_report(self) -> None:
        """計時器的槽:報告頁 = ``report_text()``(與『合併報告 .md』同一段);任何例外只記錄並寫在報告頁。"""
        try:
            s, pg = self._session, self.page_report
            if s is None:
                pg.clear()
            elif s.index is None:
                pg.show_na(NOTE_NO_INDEX)
            elif s.simulated:
                pg.show_na(REPORT_SIMULATED)
            elif self._core_error:
                pg.show_failure(self._core_error)
            elif not self.products():
                pg.show_pending("分析中…" if self.job_core.active else MSG_LAZY)
            else:
                pg.set_text(self.report_text())
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            try:
                self.page_report.show_failure(f"{type(e).__name__}: {e}")
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        try:
            self._sync_glyphs()
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _scope_text(self) -> str:
        """報告與草案的範圍文字(D4:相對 m:ss):有摘要模型就用它的 ``scope``,否則是整份 log。"""
        m = self._summary_model
        if m is not None and m.scope:
            return m.scope
        s = self._session
        if s is None:
            return "—"
        return f"整份 log · {span_text(s.t_base, s.t_last, s.t_base)}"

    def _report_notes(self) -> list[str]:
        """合併報告開頭的附註:比較用的修改前基準、手動配對(『修改後 A → 修改前 B;排除 C』)與延遲設定不同的原因。"""
        c, b = self._compare, self._baseline
        if c is None or b is None:
            return []
        notes = [f"比較的修改前基準:{b.name}({ORIGIN_TEXT.get(b.origin, b.origin)})"]
        if c.mapping:
            pairs = [f"修改後 {k} → 修改前 {v}" for k, v in c.mapping.items() if v != EXCLUDE and v != k]
            parts = (["、".join(pairs)] if pairs else []) + (["排除 " + "、".join(c.excluded)] if c.excluded else [])
            if parts:
                notes.append("手動配對:" + ";".join(parts))
        if c.view is not None and c.view.lag_note:
            notes.append(c.view.lag_note)
        return notes

    # ---- 比較頁(Stage 11) ----
    def _status_compare(self, text: str, error: bool = False) -> None:
        """比較頁的狀態文字(同一句也送到主視窗的狀態列)。"""
        self.page_compare.set_status(text, error=error)
        if text:
            self.message.emit(text)
        self._sync_glyphs()

    def _cancel_otherbin(self) -> None:
        """使用者改選了別的基準:還在跑的『vs 另一份 .bin』作廢(它的結果不會再蓋掉剛選的基準)。"""
        if self.job_otherbin.active:
            self.job_otherbin.invalidate()

    def _confirm_replace(self, new_name: str) -> bool:
        """已經有基準:問要不要取代(No → 什麼都不變)。沒有基準 → True。"""
        old = self._baseline
        if old is None:
            return True
        ans = QMessageBox.question(self, "取代修改前基準?", f"目前的修改前是 {old.name}。要換成 {new_name} 嗎?")
        return ans == QMessageBox.StandardButton.Yes

    def _set_baseline(self, b: Baseline | None) -> None:
        """換基準(含清除):作廢進行中的比較、清掉舊的比較結果(頁面、產物、報告),重設按鈕(spec-lens 11)。"""
        self._baseline = b
        self._baseline_serial += 1
        self._otherbin_replace_ok = False
        self.job_compare.invalidate()
        self._compare = None
        self.page_compare.set_view(None)
        self.page_compare.set_baseline(b)
        self._sync_compare_area()
        self._refresh_busy()
        self._schedule_report()
        self._sync_actions()
        self._sync_glyphs()

    def _sync_compare_area(self) -> None:
        """比較頁的結果區(還沒有比較時):依目前 log 的狀態寫佔位(沒有 log / 模擬資料 / 分析失敗 / 事件切段不適用或失敗 / 追蹤分析中)或怎麼開始。
        有比較結果時不動。事件切段不適用 / 失敗時 rate 永遠不會跑:寫那個原因(同摘要頁),不寫『切到這個分頁時開始分析』。"""
        if self._compare is not None:
            return
        s, pg = self._session, self.page_compare
        ev = self._evidence.get("rate")
        st = self._seg_stage
        if s is None:
            want: tuple[str, str] = ("clear", MSG_NO_LOG_COMPARE)
        elif s.index is None:
            want = ("show_na", NOTE_NO_INDEX)
        elif s.simulated:
            want = ("show_na", COMPARE_SIMULATED)
        elif self._core_error:
            want = ("show_failure", self._core_error)
        elif st is not None and st.note:
            want = ("show_na", st.note)
        elif st is not None and st.error:
            want = ("show_failure", st.error)
        elif "rate" in self._ev_failed:
            want = ("show_failure", self._ev_failed["rate"])
        elif ev is not None and ev.data is None:
            want = ("show_na", ev.note or "追蹤分析不適用")
        elif ev is None:
            want = ("show_pending", MSG_PENDING_RATE if self.job_ev["rate"].active or self.job_core.active else MSG_LAZY)
        else:
            want = ("hint", "")
        if want[0] == "hint":
            if pg.view is not None or pg.placeholder_text not in (HINT_NO_BASELINE, HINT_READY):
                pg.set_view(None)
        else:
            getattr(pg, want[0])(want[1])
        pg.set_baseline(self._baseline)

    def _baseline_json_dialog(self) -> None:
        s = self._session
        start = os.path.dirname(s.path) if s is not None and s.path and os.path.exists(s.path) else ""
        path, _flt = QFileDialog.getOpenFileName(self, "載入修改前基準(rate.json)", start, "rate 結果 (*.json);;所有檔案 (*)")
        if path:
            self.load_baseline_json(path)

    def _baseline_bin_dialog(self) -> None:
        s = self._session
        start = os.path.dirname(s.path) if s is not None and s.path and os.path.exists(s.path) else ""
        path, _flt = QFileDialog.getOpenFileName(self, "修改前的 log(另一份 .bin)", start, "DataFlash log (*.bin *.BIN);;所有檔案 (*)")
        if path:
            self.load_baseline_bin(path)

    def _on_otherbin_done(self, _gen: int, _name: str, result) -> None:
        try:
            data, _md, path = result
            name = os.path.basename(str(path))
            try:
                b = make_baseline(data, "bin", name, str(path))
            except CompareInputError as e:
                self._otherbin_replace_ok = False
                self._refresh_busy()
                self._status_compare(str(e), error=True)
                return
            if not self._otherbin_replace_ok and not self._confirm_replace(name):        # (開跑前已經問過就不再問)
                self._refresh_busy()
                return
            self._set_baseline(b)
            self._status_compare(f"修改前基準:{name}({ORIGIN_TEXT['bin']},視窗 {len(b.labels)} 個)")
        except Exception as e:  # noqa: BLE001 — 訊號的槽
            traceback.print_exc()
            self._status_compare(f"{type(e).__name__}: {e}", error=True)

    def _on_otherbin_failed(self, _gen: int, _name: str, msg: str) -> None:
        try:
            self._otherbin_replace_ok = False
            self._refresh_busy()
            self._status_compare(f"另一份 log 的追蹤分析失敗:{_first_line(msg)}", error=True)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _on_compare_done(self, _gen: int, _name: str, result) -> None:
        try:
            data, md, after0, after, excluded, mapping, serial = result
            b = self._baseline
            if b is None or serial != self._baseline_serial or self._session is None:
                return                                          # (工作已作廢時不會送到這裡;保險)
            view = compare_view(data, b.rate, after, mapping=mapping, excluded=excluded)
            self._compare = CompareResult(data, md, mapping, tuple(excluded), after, serial, view)
            self.page_compare.set_view(view)
            after_labels = labels_of(after0)
            self.page_compare.set_pairing(after_labels, b.labels, mapping or default_mapping(after_labels, b.labels))
            if view.refused:
                self._status_compare(view.error)
            else:
                n_manual = sum(1 for r in view.rows if r.manual)
                self._status_compare(f"已比較 {len(view.rows)} 個視窗" + (f"(手動配對 {n_manual} 個)" if n_manual else "")
                                     + ("" if not view.needs_pairing else ":兩邊的視窗標籤配不上,請用下面的配對編輯器"))
            self._refresh_busy()
            self._schedule_report()
            self._sync_actions()
            self._sync_glyphs()
        except Exception as e:  # noqa: BLE001 — 訊號的槽
            traceback.print_exc()
            self._refresh_busy()
            self._status_compare(f"{type(e).__name__}: {e}", error=True)

    def _on_compare_failed(self, _gen: int, _name: str, msg: str) -> None:
        try:
            self._refresh_busy()
            self._status_compare(f"比較失敗:{_first_line(msg)}", error=True)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    # ---- 匯出(Stage 11,§6.3) ----
    def _snapshot(self) -> SimpleNamespace:
        """匯出要的東西,在對話框**之前**抓好(對話框期間換了 log 就放棄;只是暫時的區域變數)。"""
        s = self._session
        rate_ev = self._evidence.get("rate")
        return SimpleNamespace(session=s, products=self.products(advice=True), inputs=self.export_inputs(), model=self._summary_model,
                               sinks={"rate": rate_ev.sink} if rate_ev is not None and rate_ev.sink is not None else {},
                               gate=self.gate(), report=self.tuning.report(), missing=self.report_missing(),
                               page_name=self.tabs.tabText(self.tabs.currentIndex()), scope=self._scope_text(), notes=self._report_notes(),
                               info=self._info, param_res=self._param_res)

    def _export_dialog(self, kind: str) -> list[str]:
        if kind not in exporting.EXPORT_KINDS:
            raise ValueError(f"未知的匯出種類 {kind!r}(可用:{', '.join(exporting.EXPORT_KINDS)})")
        s = self._session
        if s is None:
            self.message.emit("先載入 log")
            return []
        if kind in _EXPORT_NEEDS_EVIDENCE:                      # 匯出要全部的證據:開始還沒跑的(同一組鍵;沒跑完的列在確認裡,不會包含)
            self._chain_export = True
            self._ensure_evidence()
        snap = self._snapshot()
        if kind == "card_png" and snap.model is None:
            self.message.emit(MSG_NO_CARD)
            return []
        if kind in ("products", "report_md") and not snap.products:
            self.message.emit(MSG_NO_PRODUCTS)
            return []
        target = exporting.default_target(kind, s.path, root=self.export_root, page_name=snap.page_name)
        d = target if kind == "products" else target.parent
        try:                                                     # 預設目錄只是方便:通過檢查才建(在 export_root 底下)
            exporting.check_target(snap.inputs, d)
            d.mkdir(parents=True, exist_ok=True)
        except (ValueError, OSError):
            target = Path(target.name)
        if kind == "products":
            path = QFileDialog.getExistingDirectory(self, "匯出各分析(JSON／Markdown)", str(target))
        else:
            path, _flt = QFileDialog.getSaveFileName(self, EXPORT_TITLES[kind], str(target), EXPORT_FILTERS[kind],
                                                     options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return []
        if self._session is not snap.session:
            self.message.emit(MSG_LOG_CHANGED)
            return []
        path = exporting.ensure_suffix(kind, str(path))
        out_dir = Path(path) if kind == "products" else Path(path).parent
        try:
            exporting.check_target(snap.inputs, out_dir)          # 對話框之後重新檢查(D11):不寫在原始 log / 參數檔 / 基準來源旁邊
        except ValueError as e:
            QMessageBox.warning(self, "無法匯出", str(e))
            return []
        lines = []
        missing = {k: v for k, v in snap.missing.items() if k != "advice"} if kind == "card_png" else snap.missing    # 摘要卡 PNG 本來就不含判讀
        if kind in _EXPORT_NEEDS_EVIDENCE and missing:
            lines.append("下列分析還沒有結果,不會包含:" + exporting.missing_text(missing))
        over = exporting.existing(exporting.planned_files(kind, path, snap.products))
        if over:
            shown = "\n".join(f"  {p}" for p in over[:12]) + (f"\n  …共 {len(over)} 個" if len(over) > 12 else "")
            lines.append("下列檔案已經存在,會被覆寫:\n" + shown)
        if lines:
            ans = QMessageBox.question(self, "確認匯出", "\n\n".join(lines) + "\n\n要繼續匯出嗎?")
            if ans != QMessageBox.StandardButton.Yes:
                return []
        try:
            written = self._write(kind, path, snap)
        except OSError as e:
            QMessageBox.critical(self, "寫入失敗", str(e))
            return []
        self.message.emit(f"已匯出 {len(written)} 個檔案到 {out_dir}")
        return written

    def _write(self, kind: str, path: str, snap: SimpleNamespace) -> list[str]:
        """寫出一類匯出(呼叫前已經檢查過目標目錄)。各分析經 ``api.write_files``(與 CLI 逐位元相同);其他種類沒有 CLI 對應,
        用 ``Path.write_text``(UTF-8)、``savefig`` 或截圖。**沒有任何 .param**。"""
        if kind == "products":
            return [str(p) for p in exporting.write_products(path, snap.products)]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if kind == "page_png":
            if not self.export_png(path):
                raise OSError("無法寫入 PNG")
        elif kind == "card_png":
            if snap.model is None:
                raise OSError(MSG_NO_CARD)
            pid_card.save_card_png(snap.model, path, sinks=snap.sinks)
        elif kind == "report_md":
            exporting.write_text(path, exporting.merged_report(snap.products, log_name=snap.session.name, scope=snap.scope, notes=snap.notes,
                                                               missing=snap.missing))
        elif kind == "proposal_md":
            exporting.write_text(path, self._proposal_text(snap))
        else:
            raise ValueError(f"未知的匯出種類 {kind!r}")
        return [str(path)]

    def _proposal_text(self, snap: SimpleNamespace) -> str:
        """變更提案草案(D14):引擎 A 的數值只在閘門 ``show_values`` 時才填;log 的 sha256 取自分析器產物(不在 GUI 執行緒重算 382 MB 的雜湊)。
        基準資料的範圍 = §1 的數值**實際**算的區間:有引擎 A 的報告 → 『引擎 A 分析區間 m:ss–m:ss』(``report.t0`` / ``t1``,同 ``ui.tuning.default_scope``),
        顧問(摘要卡 / 報告頁)的範圍另外標名附在後面;沒有引擎 A 的報告才只寫顧問的範圍。"""
        info, s = snap.info, snap.session
        vehicle = (info.profile.chip_text or info.profile.label) if info is not None else ""
        pf = None
        if snap.param_res is not None:
            pf = (os.path.basename(snap.param_res.path), str(snap.param_res.data.get("sha256") or ""))
        scope = snap.scope
        rep = snap.report
        r0, r1 = getattr(rep, "t0", None), getattr(rep, "t1", None)
        if rep is not None and r0 is not None and r1 is not None:
            engine = f"引擎 A 分析區間 {span_text(float(r0), float(r1), s.t_base)}"
            scope = f"{engine};顧問分析範圍 {snap.scope}" if snap.scope else engine
        return exporting.proposal_draft(gate=snap.gate, report=snap.report, vehicle_text=vehicle, fw_label=info.fw_label if info is not None else "",
                                        fw_verified=bool(info.fw_verified) if info is not None else False, log_name=s.name,
                                        sha256=_log_sha(snap.products), scope=scope, t_base=s.t_base, param_file=pf)


def _log_sha(products: Mapping[str, tuple[dict, str]]) -> str:
    """log 的 sha256(分析器產物裡記的:事件切段 / 追蹤 / 盤點);都沒有 → 空字串。"""
    for stem in ("segments", "rate", "balance", "yaw"):
        d = products.get(stem, (None, ""))[0]
        if isinstance(d, dict) and d.get("sha256"):
            return str(d["sha256"])
    inv = products.get("inventory", (None, ""))[0]
    files = inv.get("files") if isinstance(inv, dict) else None
    if isinstance(files, list) and files and isinstance(files[0], dict) and files[0].get("sha256"):
        return str(files[0]["sha256"])
    return ""


__all__ = ["COMPARE_SIMULATED", "CompareResult", "DRAFT_REASON", "LOG_STEMS", "MSG_LAZY", "MSG_NEED_BASELINE", "MSG_NEED_RATE", "MSG_NO_CARD",
           "MSG_NO_LOG", "MSG_NO_PRODUCTS", "MSG_PARAM_QUEUED", "MSG_PENDING_RATE", "MSG_WAIT_SEG", "NOTE_NO_INDEX", "PidPanel", "REPORT_SIMULATED",
           "SUMMARY_SIMULATED"]
