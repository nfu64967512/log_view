"""「PID 調參」分頁的**判讀頁**(``ui/pid/pages/advice.py``)與它在面板、報告、匯出的接線(``ui/pid/panel.py`` 的 ``_build_advice``、``ui/pid/exporting.py``)的測試
(offscreen Qt,pytest)。

* **頁面契約**:``state`` / ``state_tip`` / ``placeholder_text``、四個佔位方法、``set_time``、``export_png``、``texts()``、``shown``;佔位放掉模型與畫好的列 / 節點;
* **圖形化、文字預算**(D13 不豁免):Hero 的判讀頁只有中止條件格、R14 分層樹、機型 chip、判不了條數;看得到的文字 ≤ 證據頁的預算(320 字,非空白),
  判讀全文只在報告頁開頭的『判讀』一節;收合的判不了 / 未驗證條目不算;
* **Hero**:中止格『明顯振盪（疑似）』在『需你判斷』(▲)、橫幅帶『不是飛行指令』、頁頂看得到免責 chip 與短免責句、C 層 Yaw 暫緩、E / F / G / H 尚無分析、
  H / G 在『Step 11 後』區塊、沒有 I 層;tooltip 不帶判讀全文;點有證據的列 → 沿用摘要卡的跳轉(切到 Yaw 頁、移播放頭);報告的『判讀』一節與
  advice.json 記下規則表檔案與知識檔的 sha256(知識檔在產生報告時重算);
* **符號與收合清單**(判讀頁待決事項):形狀符號 == 報告的 ``OUTCOME_SYMBOL``(▲ ○ ◇ ※ ？,不用分頁標籤的 ● — ✗),分層樹下面一行圖例;
  判不了清單的琥珀條目帶層級標記、標題不和原因重複;未驗證條目只收別處沒有顯示的;琥珀層級的資料品質旗標排成 chip,不藏在收合裡;
* **灰化**:上游節點有旗標 → 下游節點寫『暫緩：先處理 X 層』;**分層樹的欄序**照 R14,而且與 ``core.pid_advice.NODES`` 的上游深度一致;
* **機型**:多旋翼 → 整份不適用,寫明摘要卡的量測仍有效;固定翼 → 不適用佔位;
* **面板**:摘要卡的每一種佔位(沒有 log、只有位置、模擬資料、J1 失敗、事件切段不適用 / 失敗、等事件切段、等追蹤、摘要卡重建失敗)判讀頁都換成
  同一個佔位、放掉舊的判讀,『尚未包含』寫同一個原因;``evaluate`` 丟例外 / 規則表讀不到 → 只有判讀頁顯示失敗,摘要卡與 header 照常;合併報告寫
  『判讀(失敗:…)』,摘要卡 PNG 的匯出確認不列判讀(卡片本來就不含它);
* **沒有綠色、不寫『正常』**,沒有可點的外部連結(``setOpenExternalLinks`` / ``QDesktopServices``)。

真實 log 用 ``tests/real_logs.require``;合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。測試不寫進專案(只寫 ``tmp_path``)。
"""

from __future__ import annotations

import ast
import dataclasses
import json
import os
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QEventLoop, QPoint, Qt, QTimer  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QFileDialog, QLabel, QMessageBox, QWidget  # noqa: E402

from core import logio, pid_advice, sim_tuning  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402,F401  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import exporting  # noqa: E402
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402
from ui.pid.pages import advice as adv_page  # noqa: E402
from ui.pid.pages.advice import AdvicePage  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import EVIDENCE_KINDS, STAGE_SEGMENTS, CoreStage  # noqa: E402
from ui.pid.style import STATUS_DONE, rgba  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
#: 證據頁的文字預算(``tests/test_pid_pages_ui.py`` 的 ``test_per_page_text_budget_is_small``:Hero 320、log 124 420,非空白字元)
BUDGET_HERO, BUDGET_COPTER = 320, 420
VERDICT_WORDS = ("正常", "通過", "健康", "安全", "可以繼續")
#: 頁面文字裡准許的數字:判不了 / 未驗證條目的條數、『Step 11 後』、『R14』、『4+1』
_PAGE_DIGITS_OK = re.compile(r"Step 11|R14|4\+1|\d+ 條")


# ================================================================ 工具

def pump(ms: int = 60) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait_until(pred, timeout_ms: int = 60000) -> bool:
    waited = 0
    while waited < timeout_ms:
        if pred():
            return True
        pump(20)
        waited += 20
    return False


def nonspace(texts) -> int:
    return sum(len("".join(str(t).split())) for t in texts)


def logdata_of(path: Path) -> LogData:
    """合成 .bin(沒有位置訊息,``logio.load_bin`` 會拒絕)→ GUI 用的 LogData:共用索引 + ARM 事件 + 一條只提供 ``t_base`` 的假位置來源(同 test_pid_card)。"""
    ix = LogIndex.open_dataflash(path)
    rate_t = ix.raw_table("RATE")["t"]
    arm = ix.raw_table("ARM")
    events = [LogEvent(float(t), EV_ARM if int(s) else EV_DISARM) for t, s in zip(arm["t"], arm["ArmState"], strict=True)] if arm is not None else []
    src = TrajSource("VISP", KIND_NED, np.array([float(rate_t[0]) - 2.0, float(rate_t[-1]) + 3.0]), ned=np.zeros((2, 3)))
    return LogData(sources={"VISP": src}, path=str(path), events=events, index=ix)


def page_styles(root: QWidget) -> str:
    return "\n".join(w.styleSheet() for w in [root, *root.findChildren(QWidget)])


def page_tooltips(root: QWidget) -> list[str]:
    return [t for t in (w.toolTip() for w in [root, *root.findChildren(QWidget)]) if t]


def visible_labels(page: AdvicePage) -> list[QLabel]:
    return [w for w in page.content.findChildren(QLabel) if w.isVisibleTo(page.content) and w.text()]


def assert_no_full_text_in_tooltips(page: AdvicePage, m) -> None:
    """D13 / 待決 1:判讀全文(``judgment`` / ``do_not``)只在報告頁——頁面上看得到的文字與 tooltip 都沒有。"""
    tips = "\n".join(page_tooltips(page.content))
    for r in m.results:
        for t in (r.judgment, r.do_not):
            assert not t or t not in tips, (r.rule_id, t)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth_ld(tmp_path_factory):
    d = tmp_path_factory.mktemp("pid_advice_ui")
    return {"qp": logdata_of(dfsynth.make_flight(d / "qp.BIN")), "cop": logdata_of(dfsynth.make_copter_flight(d / "cop.BIN"))}


@pytest.fixture(scope="module")
def sim_tables():
    """多旋翼模擬 p_high 的記憶體表格(沒有 .bin 位元組):只有引擎 A。"""
    return sim_tuning.make_tuning_sim("p_high", fast_log=True, pid_log=True)[0]


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture
def make_panel(qapp, tmp_path):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = None) -> PidPanel:
        p = PidPanel()
        p.export_root = tmp_path / "export_root"          # 預設目錄的建立不碰專案的 var/
        if inner == "events":
            p.tabs.setCurrentWidget(p.page_events)
        elif inner == "advice":
            p.tabs.setCurrentWidget(p.page_advice)
        p.resize(1300, 860)
        if show:
            p.show()
            pump(40)
        made.append(p)
        return p

    yield make
    for p in made:
        p.shutdown()
        p.close()
    pump(60)                  # ui/tuning.py 的 QTimer.singleShot(0, …)要在元件還活著時跑完
    for p in made:
        p.deleteLater()
    pump(40)


@pytest.fixture
def make_page(qapp):
    made: list[AdvicePage] = []

    def make(model=None) -> AdvicePage:
        page = AdvicePage()
        page.resize(1200, 760)
        if model is not None:
            page.set_model(model)
        made.append(page)
        return page

    yield make
    for page in made:
        page.close()
        page.deleteLater()
    pump(20)


def run_j1(panel: PidPanel, ld, timeout_ms: int = 60000) -> None:
    n = panel.job_core.started
    panel.set_logdata(ld)
    assert panel.isVisible()
    assert wait_until(lambda: panel.job_core.started > n, 5000), "分頁顯示著,換 log 之後 J1 應該啟動"
    assert wait_until(lambda: not panel.job_core.active, timeout_ms), "J1 逾時"
    assert panel.last_error == "", panel.last_error
    pump(60)


def wait_chain(p: PidPanel, timeout_ms: int = 120000) -> None:
    """等三個證據分析都有結果(或失敗)、工作都停了、摘要卡 / 判讀 / 報告重建完。"""
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in EVIDENCE_KINDS) and not any(j.active for j in p.job_ev.values()),
                      timeout_ms), {k: (j.started, j.active) for k, j in p.job_ev.items()}
    pump(200)


def same_placeholder(p: PidPanel) -> None:
    """判讀頁跟著摘要頁換成同一個佔位(同一個原因與狀態),而且放掉舊的判讀;有 log 時『尚未包含』列出判讀,原因與佔位的種類一致。"""
    a, s = p.page_advice, p.page_summary
    assert s.placeholder_text and a.placeholder_text == s.placeholder_text, (a.placeholder_text, s.placeholder_text)
    assert a.state == s.state and a.model is None and a.content is None and a.rows == {} and a.nodes == {}
    assert p.advice_model() is None and "advice" not in p.products(advice=True)
    assert p._glyphs[a].state == a.state
    if p.session is None:
        assert "advice" not in p.report_missing()
        return
    why = p.report_missing()["advice"]
    if a.state == PT.STATUS_NA:
        assert why.startswith("不適用:"), why
    elif a.state == PT.STATUS_FAIL:
        assert why.startswith("失敗:"), why
    else:
        assert why == ("未執行" if a.placeholder_text == panel_mod.MSG_LAZY else "分析中"), (why, a.placeholder_text)
    assert f"{exporting._KIND_NAME['advice']}({why})" in p.report_text()


# ================================================================ 1. 頁面契約(獨立的頁面)

def test_page_contract_and_placeholders(make_page, synth_ld, tmp_path):
    """四個佔位方法、狀態符號、``texts()``、``set_time``、``export_png``、``shown``;佔位放掉模型與畫好的列 / 節點;同一份模型不重畫。"""
    page = make_page()
    assert page.placeholder_text == adv_page.MSG_NO_LOG and page.state is None and page.texts() == [adv_page.MSG_NO_LOG]
    page.show_pending()
    assert page.placeholder_text == "分析中…" and page.state is None
    page.show_na("沒有解鎖/起飛證據,請用 --t0/--t1 指定")
    assert page.state == PT.STATUS_NA and "--t0" not in page.placeholder_text and page.placeholder_text.startswith("—  不適用:")
    page.show_failure("ValueError: 壞了\n\nTraceback (most recent call last):\n  File x")
    assert page.state == PT.STATUS_FAIL and page.placeholder_text == "✗  分析失敗:ValueError: 壞了" and "Traceback" in page.state_tip
    assert page.set_time(12.0) is None
    m = pid_advice.evaluate(pid_advice.load_registry(), {}, None, SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1))
    page.set_model(m)
    assert page.model is m and page.placeholder_text == "" and page.stack.currentIndex() == 1
    assert set(page.rows) == set(pid_advice.ABORT_CONDITIONS) and set(page.nodes) == {n[0] for n in pid_advice.NODES}
    # 待決 6:全域免責放頁頂、看得到(chip + 短句;全文只在報告頁)
    disc = next(r for r in m.results if r.rule_id == "ADV:disclaimer")
    labs = visible_labels(page)
    chip_disc = next(w for w in labs if w.text() == f"▲ {disc.title}")
    assert adv_page.TIP_MORE in chip_disc.toolTip() and disc.judgment not in chip_disc.toolTip()
    assert page.lbl_disclaimer is not None and page.lbl_disclaimer.text() == adv_page.DISCLAIMER_SHORT and adv_page.DISCLAIMER_SHORT in page.texts()
    assert pid_advice.text_problems(adv_page.DISCLAIMER_SHORT) == []
    page.show()
    pump(40)
    tops = [w.mapTo(page.content, QPoint(0, 0)).y() for w in (chip_disc, page.lbl_disclaimer)]
    assert max(tops) < min(row.mapTo(page.content, QPoint(0, 0)).y() for row in page.rows.values())      # 在中止格之上
    page.hide()                                                                         # 下面再 show 一次,驗 shown 訊號
    assert not any(w.text() == "▲ 韌體未查證" for w in labs)                                   # 韌體已查證 / 不知道:沒有韌體 chip
    assert_no_full_text_in_tooltips(page, m)
    page_fw = make_page(dataclasses.replace(m, firmware_verified=False))
    chip_fw = next(w for w in visible_labels(page_fw) if w.text() == "▲ 韌體未查證")
    assert pid_advice.FW_NOTE in chip_fw.toolTip() and adv_page.TIP_MORE in chip_fw.toolTip()
    assert_no_full_text_in_tooltips(page_fw, m)
    content = page.content
    page.set_model(dataclasses.replace(m))                                              # 相等的模型:不重畫
    assert page.content is content
    hits: list[int] = []
    page.shown.connect(lambda: hits.append(1))
    page.show()
    pump(40)
    assert hits
    out = tmp_path / "advice.png"
    assert page.export_png(str(out)) and out.stat().st_size > 0
    for how in ("clear", "show_pending", "show_na", "show_failure"):
        page.set_model(m)
        assert page.model is not None and page.rows
        getattr(page, how)("x")
        assert page.model is None and page.content is None and page.rows == {} and page.nodes == {} and page.texts() == [page.placeholder_text]
        assert page.banner is None and page.btn_cannot is None and page.lbl_disclaimer is None


def test_vehicle_cases_on_the_page(make_page):
    """多旋翼:整份不適用,只有 chip 與『摘要卡的量測仍有效』那一句(沒有中止格、沒有分層樹);4+1 判讀不沿用:同樣只有一句;固定翼:不適用佔位;
    缺 PARM(框架未知):照常畫,但機型 chip 是琥珀色的『初步』。"""
    reg = pid_advice.load_registry()
    cop = page = make_page(pid_advice.evaluate(reg, {}, None, SimpleNamespace(kind="copter", lift_layout="", frame_class=2)))
    assert page.state == PT.STATUS_NA and "摘要卡的量測仍有效" in page.state_tip and page.rows == {} and page.nodes == {}
    assert any("摘要卡的量測仍有效" in t for t in page.texts()) and nonspace(page.texts()) <= BUDGET_COPTER
    page = make_page(pid_advice.evaluate(reg, {}, None, SimpleNamespace(kind="quadplane", lift_layout="tailsitter", frame_class=1)))
    assert page.state == PT.STATUS_NA and any("4+1 判讀不沿用" in t for t in page.texts()) and page.rows == {}
    page = make_page(pid_advice.evaluate(reg, {}, None, SimpleNamespace(kind="plane", lift_layout="", frame_class=None)))
    assert page.state == PT.STATUS_NA and adv_page.NOT_PROVIDED in page.placeholder_text and page.model is None
    page = make_page(pid_advice.evaluate(reg, {}, None, SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=None)))
    assert page.model is not None and page.model.gate.mode == "prelim" and page.rows
    assert any(t.startswith("▲ 初步") for t in page.texts())
    for pg in (cop, page):
        assert theme.S_GOOD not in page_styles(pg) and not any(w in t for t in pg.texts() for w in VERDICT_WORDS)


def test_glyphs_legend_and_collapsed_lists_do_not_repeat(make_page):
    """判讀頁待決事項:形狀符號 == 報告的 ``OUTCOME_SYMBOL``(▲ 判讀起點不分中止類、※ 提示、？ 判不了;不用分頁標籤的 ●『已分析』、—『不適用』、✗『失敗』),
    分層樹下面一行圖例;琥珀層級的資料品質旗標排成 chip(帶層級標記);未驗證條目不重複頁頂 chip、判不了清單與 chip 已有的;
    沒有中止旗標而中止條件判不了時,結論寫出判不了的條件個數。"""
    assert adv_page.GLYPH is pid_advice.OUTCOME_SYMBOL
    assert adv_page.LEGEND == "格與樹：▲ 判讀起點　○ 未見旗標　◇ 參考值　※ 提示　？ 判不了"
    m = pid_advice.evaluate(pid_advice.load_registry(), {}, None, SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1))
    assert m.headline == "未見中止旗標；六個中止條件判不了，首飛程序與目視結果需你確認"           # 沒有任何產物:六個條件都判不了

    def with_heuristic(outcome: str):
        rs = tuple(dataclasses.replace(r, outcome=outcome, reason="") if r.rule_id == "ADV:analyzer-heuristic" else r for r in m.results)
        return dataclasses.replace(m, results=rs, cannot_judge_count=sum(r.outcome == "cannot_judge" for r in rs))

    page = make_page(with_heuristic("flagged"))
    texts = page.texts()
    assert page.banner is not None and page.banner.text() == m.headline and adv_page.LEGEND in texts
    assert "▲ 〔工程〕落地段內的事件不計" in texts                                               # 琥珀層級的判讀起點看得到(不藏在收合裡)
    assert page.btn_amber is None                                                            # 其餘琥珀條目都已經在頁頂 chip / 判不了清單
    cells = [w.text() for row in [*page.rows.values(), *page.nodes.values()] for w in row.findChildren(QLabel)]
    assert not any(g in t for t in cells for g in ("●", "—", "✕", "✗")), cells
    assert any("？" in t for t in cells)
    page.btn_cannot.setChecked(True)
    shown = [w.text() for w in visible_labels(page)]
    amber_cj = [f"？ {adv_page._level_tag(r.levels)}{r.title}（{pid_advice.REASON_TEXT[r.reason]}）" for r in page.model.results if r.amber and r.outcome == "cannot_judge"]
    assert amber_cj and all(t in shown for t in amber_cj)
    page = make_page(with_heuristic("no_flag"))
    assert "▲ 〔工程〕落地段內的事件不計" not in page.texts()
    assert page.btn_amber is not None and page.btn_amber.text() == f"▶ ▲ {adv_page.AMBER_TEXT} 1 條"
    page.btn_amber.setChecked(True)
    assert "〔工程〕落地段內的事件不計" in [w.text() for w in visible_labels(page)]


def test_upstream_flag_greys_downstream_nodes(make_page):
    """分層樹的灰化:上游節點有旗標 → 下游節點寫『暫緩：先處理 X 層』(灰色);規則灰化的軸寫『Yaw 暫緩』;節點沒有旗標時不寫暫緩。"""
    m = pid_advice.evaluate(pid_advice.load_registry(), {}, None, SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1))
    layers = tuple(dataclasses.replace(n, blocked_by=("A",)) if n.node_id in ("hover", "C") else
                   dataclasses.replace(n, greyed=(("C.yaw", "ADV:yaw-gain-hold"),)) if n.node_id == "D" else n for n in m.layers)
    page = make_page(dataclasses.replace(m, layers=layers))
    texts = {nid: [w.text() for w in node.findChildren(QLabel)] for nid, node in page.nodes.items()}
    assert f"{adv_page.TEXT_HOLD}：先處理 A 層" in texts["hover"] and f"{adv_page.TEXT_HOLD}：先處理 A 層" in texts["C"]
    assert "Yaw 暫緩" in texts["D"]
    assert not any(adv_page.TEXT_HOLD in t for t in texts["A"] + texts["B"])
    assert theme.SURFACE in page.nodes["C"].styleSheet() and theme.SURFACE not in page.nodes["A"].styleSheet()      # 被擋住的節點底色變暗
    assert all(adv_page.TEXT_NOT_ANALYZED in texts[n] for n in ("E", "F", "G", "H"))
    assert "I" not in page.nodes


def test_tree_columns_follow_r14_and_the_core_node_depths(make_page):
    """分層樹主列由左到右 = R14:A → 基本懸停 → {懸停工作點、B}(同一欄、上下疊) → C → D → E → F;頁面的欄(``TREE_STEPS``)== ``core.pid_advice.NODES``
    主群組依上游深度分欄(頁面與核心不會各走各的);H、G 在主列下方的『Step 11 後』區塊。"""
    nodes = {n[0]: n for n in pid_advice.NODES}
    depth: dict[str, int] = {}
    for nid, _label, _group, ups in pid_advice.NODES:                                      # NODES 依拓撲順序:上游一定先出現
        depth[nid] = 1 + max((depth[u] for u in ups), default=-1)
    main = [nid for nid, n in nodes.items() if n[2] == "main"]
    cols: dict[int, list[str]] = {}
    for nid in main:
        cols.setdefault(depth[nid], []).append(nid)
    assert adv_page.TREE_STEPS == tuple(tuple(cols[d]) for d in sorted(cols))
    assert adv_page.TREE_STEPS == (("A",), ("hover",), ("E-op", "B"), ("C",), ("D",), ("E",), ("F",))
    m = pid_advice.evaluate(pid_advice.load_registry(), {}, None, SimpleNamespace(kind="quadplane", lift_layout="fixed_lift", frame_class=1))
    page = make_page(m)
    page.show()
    pump(60)
    pos = {nid: w.mapTo(page.content, QPoint(0, 0)) for nid, w in page.nodes.items()}
    xs = [pos[step[0]].x() for step in adv_page.TREE_STEPS]
    assert xs == sorted(xs) and len(set(xs)) == len(xs), xs                                 # 一欄一個 x,由左到右
    assert pos["E-op"].x() == pos["B"].x() and pos["E-op"].y() < pos["B"].y()               # 懸停工作點與 B 同一欄
    assert all(pos[k].y() > max(pos[n].y() for n in main) for k in ("H", "G"))             # Step 11 後的區塊在主列下方


# ================================================================ 2. Hero:面板接線、圖形化、文字預算、跳轉、報告

def test_real_hero_advice_page_report_and_jump(make_panel, hero_ld, tmp_path, monkeypatch):
    """Hero:摘要卡建好之後同步建判讀(沒有新的背景工作);判讀頁只有圖形化元素且 ≤ 320 字;中止格『明顯振盪』在『需你判斷』;橫幅帶『不是飛行指令』;
    C 層 Yaw 暫緩;H / G 在『Step 11 後』;判不了預設收合只顯示條數;點『明顯振盪』那列 → Yaw 頁、播放頭移到旗標視窗;報告頁開頭是『判讀』一節(全文在那裡)。"""
    p = make_panel(inner="advice")
    assert p.tabs.currentWidget() is p.page_advice
    seeks: list[float] = []
    p.seekRequested.connect(seeks.append)
    run_j1(p, hero_ld, timeout_ms=120000)
    wait_chain(p)
    assert [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 1, 1]                      # 判讀頁顯示著也啟動鏈(同一組工作鍵,沒有新的背景工作)
    page, m = p.page_advice, p.advice_model()
    assert m is not None and page.model is m and p.summary_model() is not None
    assert m.gate.mode == "full" and page.state == PT.STATUS_WARN and page.state_tip == m.headline and p._glyphs[page].state == PT.STATUS_WARN
    texts = page.texts()
    n = nonspace(texts)
    assert 100 < n <= BUDGET_HERO, (n, texts)
    joined = "\n".join(texts)
    assert page.banner is not None and pid_advice.NOT_FLIGHT_ORDER in page.banner.text() and page.banner.text().startswith("▲")
    assert rgba(theme.S_WARN, 0.22) in page.banner.styleSheet()                            # 琥珀色橫幅(不是綠色)
    assert adv_page.ABORT_TITLE in joined and adv_page.TREE_TITLE in joined and adv_page.AFTER_TITLE in joined
    assert not re.search(r"\d", _PAGE_DIGITS_OK.sub("", joined)), joined                   # 數字只有條數、Step 11、R14
    assert not any(w in joined for w in VERDICT_WORDS) and theme.S_GOOD not in page_styles(page)
    for r in m.results:                                                                    # 判讀全文不在頁面上(D13:只在報告頁)
        assert not r.judgment or r.judgment not in joined
    assert_no_full_text_in_tooltips(page, m)                                               # tooltip 也沒有(待決 1)
    assert "▲ 免責" in texts and adv_page.DISCLAIMER_SHORT in texts                          # 待決 6:全域免責看得到
    assert adv_page.LEGEND in texts and page.lbl_legend is not None                         # 形狀符號的圖例(待決事項)
    osc = next(c for c in m.aborts if c.condition == "明顯振盪")
    assert osc.needs_user == ("ADV:ABORT-osc",)
    row = page.rows["明顯振盪"]
    cells = [w.text() for w in row.findChildren(QLabel)]
    assert cells[0] == "明顯振盪" + adv_page.SUSPECT and cells[1 + [f for f, _n in adv_page.ABORT_COLS].index("needs_user")] == "▲"      # 待決 4:疑似
    assert all(w.text() == name for name, r in page.rows.items() if name != "明顯振盪" for w in r.findChildren(QLabel)[:1])
    glyphs = set(pid_advice.OUTCOME_SYMBOL.values())                                       # 格與樹只用判讀的形狀符號(▲ ○ ◇ ※ ？)
    cell_texts = [w.text() for r in page.rows.values() for w in r.findChildren(QLabel)[1:]]
    node_glyphs = [w.text() for n in page.nodes.values() for w in n.findChildren(QLabel) if w.text() and set(w.text().split()) <= glyphs]
    assert {g for t in cell_texts for g in t.split()} <= glyphs and {"▲", "○", "？", "※"} <= {g for t in cell_texts for g in t.split()}
    assert {"◇", "○", "※", "？"} <= {g for t in node_glyphs for g in t.split()}
    assert "Yaw 暫緩" in [w.text() for w in page.nodes["C"].findChildren(QLabel)]
    assert all(adv_page.TEXT_NOT_ANALYZED in [w.text() for w in page.nodes[k].findChildren(QLabel)] for k in ("E", "F", "G", "H"))
    assert page.btn_cannot is not None and page.btn_cannot.text().endswith(f"{adv_page.CANNOT_TEXT} {m.cannot_judge_count} 條") and not page.btn_cannot.isChecked()
    page.btn_cannot.setChecked(True)                                                       # 展開才看得到每一條(收合時不算在預算裡)
    assert nonspace(page.texts()) > n
    page.btn_cannot.setChecked(False)
    assert nonspace(page.texts()) == n
    assert page.btn_amber is not None and page.btn_amber.text() == f"▶ ▲ {adv_page.AMBER_TEXT} 1 條" and not page.btn_amber.isChecked()
    page.btn_cannot.setChecked(True)
    page.btn_amber.setChecked(True)
    shown = [w.text() for w in visible_labels(page)]
    assert "？ 〔工程〕振動大小、估測品質與其餘各層（此工具尚無分析）" in shown and "〔工程〕落地段內的事件不計" in shown   # 機型、免責不再重複列進未驗證條目
    cj = [r for r in m.results if r.outcome == "cannot_judge"]
    assert all(r.title != pid_advice.REASON_TEXT[r.reason] for r in cj) and len([t for t in shown if t.startswith("？ ")]) == len(cj)   # 標題不和原因同字
    page.btn_cannot.setChecked(False)
    page.btn_amber.setChecked(False)
    # 點有證據的列 → 摘要卡同一條跳轉:Yaw 頁 + 播放頭
    ref = row.ref
    assert ref is not None and ref.product == "yaw" and ref.t0 is not None
    QTest.mouseClick(row, Qt.MouseButton.LeftButton)
    pump(80)
    assert p.tabs.currentWidget() is p.page_yaw and seeks and seeks[-1] == pytest.approx(ref.t0)
    # 報告頁 / 合併報告:開頭是『判讀』一節(to_markdown 全文),其後各分析的章節照舊;匯出各分析時另寫 advice.json / advice.md
    kb = p._kb_sha256                                                                      # 版本標記:規則表檔案與知識檔的 sha256(產生報告時算)
    assert kb is not None and set(kb) == set(pid_advice.KB_FILES) and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in kb.values())
    reg_sha = pid_advice.registry_file_sha256()
    md = pid_advice.to_markdown(m, registry_sha256=reg_sha, kb_sha256=kb)
    assert f"- 規則表內容雜湊：`{m.registry_digest}`" in md and f"- 規則表檔案 sha256：`{reg_sha}`" in md
    assert all(f"  - `{f}`：`{h}`" in md for f, h in kb.items()) and md.startswith(pid_advice.to_markdown(m).rstrip("\n"))
    data = p.products(advice=True)["advice"][0]
    assert data["provenance"] == {"registry_sha256": reg_sha, "kb_sha256": dict(sorted(kb.items()))}
    assert {k: v for k, v in data.items() if k != "provenance"} == json.loads(json.dumps(dataclasses.asdict(m), ensure_ascii=False))
    # 知識檔雜湊記『產生這份報告時』的檔:別的 session 中途改了知識庫,報告與 advice.json 跟著換(判讀模型本身不變)
    fake = {f: "0" * 64 for f in pid_advice.KB_FILES}
    real_digests = pid_advice.kb_digests
    monkeypatch.setattr(pid_advice, "kb_digests", lambda *a, **k: dict(fake))
    data2, md2 = p.products(advice=True)["advice"]
    assert data2["provenance"]["kb_sha256"] == fake and p._kb_sha256 == fake and p.advice_model() is m
    assert md2 == pid_advice.to_markdown(m, registry_sha256=reg_sha, kb_sha256=fake)
    # 知識檔讀不到(別的程式鎖住):報告與匯出照常,保留上一份;重建判讀時不印知識檔雜湊,下一次產生報告再讀

    def locked(*_a, **_k):
        raise PermissionError("locked")

    monkeypatch.setattr(pid_advice, "kb_digests", locked)
    assert p.products(advice=True)["advice"] == (data2, md2) and md2 in p.report_text()
    p._build_summary_now()
    assert p.advice_model() is not None and "知識檔 sha256" not in p.products(advice=True)["advice"][1]
    monkeypatch.setattr(pid_advice, "kb_digests", real_digests)
    assert p.products(advice=True)["advice"][1] == md
    rep = p.report_text()
    assert p.products(advice=True)["advice"][1] == md and "advice" not in p.products()
    assert md in rep and rep.index(md) < rep.index(p.products()["inventory"][1])
    assert "`advice`、`param_vs_log`、`compare_manual` 是 GUI 才有的產物" in rep
    p.tabs.setCurrentWidget(p.page_report)
    assert wait_until(lambda: p.page_report.md == rep, 5000)
    out = tmp_path / "products"
    written = p.export_to("products", str(out))
    assert [Path(w).name for w in written[:2]] == ["advice.json", "advice.md"] and (out / "advice.md").read_text(encoding="utf-8") == md
    # 換 log:判讀頁回到佔位、放掉舊的判讀
    p.set_logdata(None)
    pump(150)
    same_placeholder(p)


# ================================================================ 3. 面板:摘要卡的每一種佔位、例外隔離

def test_every_summary_placeholder_path_puts_the_advice_page_in_the_same_placeholder(make_panel, synth_ld, sim_tables, monkeypatch):
    """``_build_summary_now`` 的每一條提早 return(沒有 log、只有位置、模擬資料、J1 失敗、事件切段不適用、事件切段失敗、等事件切段、等追蹤)、
    摘要卡重建失敗與重新分析:判讀頁 = 摘要頁的佔位,舊的判讀放掉,『尚未包含』寫同一個原因(``same_placeholder``)。"""
    p = make_panel()
    pump(80)
    same_placeholder(p)                                                                    # 沒有 log
    assert p.page_advice.placeholder_text == panel_mod.MSG_NO_LOG
    # 有判讀之後才換:每一條路都要放掉
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    assert p.advice_model() is not None and p.page_advice.model is p.advice_model() and p.page_advice.rows
    # 只有位置來源
    ld = LogData(sources={"VISP": TrajSource("VISP", KIND_NED, np.array([1.0, 9.0]), ned=np.zeros((2, 3)))}, path="(只有位置)")
    p.set_logdata(ld)
    pump(150)
    same_placeholder(p)
    assert panel_mod.NOTE_NO_INDEX in p.page_advice.placeholder_text and p.page_advice.state == PT.STATUS_NA
    # 模擬資料
    run_j1(p, sim_tables)
    pump(120)
    same_placeholder(p)
    assert panel_mod.SUMMARY_SIMULATED in p.page_advice.placeholder_text
    # 事件切段不適用(改判成固定翼)
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    assert p.advice_model() is not None
    p.set_vehicle_override("plane")
    assert wait_until(lambda: not p.job_core.active and p._seg_stage is not None, 60000)
    pump(150)
    same_placeholder(p)
    assert p.page_advice.state == PT.STATUS_NA
    p.set_vehicle_override(None)
    # 事件切段失敗(不是不適用)
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    assert p.advice_model() is not None
    p._on_partial(p.job_core.generation, "advisor-core", STAGE_SEGMENTS, CoreStage(STAGE_SEGMENTS, error="ValueError: 切段壞了\n\nTraceback"))
    pump(150)
    same_placeholder(p)
    assert p.page_advice.state == PT.STATUS_FAIL and p.page_advice.placeholder_text == "✗  分析失敗:ValueError: 切段壞了"
    assert p.report_missing()["advice"] == "失敗:ValueError: 切段壞了"
    # 摘要卡重建失敗(build_summary 丟例外):判讀頁 ✗、沒有判讀,『尚未包含』寫同一個失敗
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    assert p.advice_model() is not None
    real_build = panel_mod.build_summary
    monkeypatch.setattr(panel_mod, "build_summary", lambda *a, **k: (_ for _ in ()).throw(KeyError("卡片壞了")))
    p._schedule_summary()
    assert wait_until(lambda: p.page_advice.state == PT.STATUS_FAIL, 5000)
    same_placeholder(p)
    assert p.page_summary.state == PT.STATUS_FAIL and p.report_missing()["advice"] == "失敗:KeyError: '卡片壞了'"
    monkeypatch.setattr(panel_mod, "build_summary", real_build)
    p._schedule_summary()
    assert wait_until(lambda: p.advice_model() is not None, 5000) and "advice" not in p.report_missing()
    # J1 失敗
    real = worker.run_core
    monkeypatch.setattr(worker, "run_core", lambda *a, **k: (_ for _ in ()).throw(ValueError("FMT 全壞")))
    p.set_logdata(synth_ld["qp"])
    assert wait_until(lambda: p._core_error != "", 30000)
    pump(150)
    same_placeholder(p)
    assert p.page_advice.state == PT.STATUS_FAIL and "FMT 全壞" in p.page_advice.placeholder_text
    monkeypatch.setattr(worker, "run_core", real)
    # 等追蹤(rate 還在跑)
    gate = threading.Event()
    real_ev = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real_ev(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    run_j1(p, synth_ld["qp"])
    assert wait_until(lambda: p.job_ev["rate"].active, 5000)
    pump(120)
    same_placeholder(p)
    assert p.page_advice.placeholder_text == panel_mod.MSG_PENDING_RATE
    gate.set()
    wait_chain(p)
    assert p.advice_model() is not None
    # 重新分析,J1 還在跑(等事件切段):判讀頁 = 摘要頁的『分析中…』
    core_gate = threading.Event()
    real_core = worker.run_core

    def slow_core(*a, **k):
        core_gate.wait(10)
        return real_core(*a, **k)

    monkeypatch.setattr(worker, "run_core", slow_core)
    p.refresh()
    assert wait_until(lambda: p.job_core.active, 5000)
    pump(120)
    same_placeholder(p)
    assert p.page_advice.placeholder_text == "分析中…" and p.report_missing()["advice"] == "分析中"
    core_gate.set()
    wait_chain(p)
    assert p.advice_model() is not None


@pytest.mark.parametrize("broken", ["evaluate", "load_registry"])
def test_advice_failure_never_touches_the_summary_card_or_header(make_panel, synth_ld, monkeypatch, capsys, tmp_path, broken):
    """``evaluate`` 丟例外 / 規則表讀不到:只有判讀頁顯示失敗佔位(✗);摘要卡、header 的結論 chip 照常;報告的『尚未包含』寫『判讀(失敗:…)』;
    修好之後下一次重建就回來。"""
    real = getattr(pid_advice, broken)
    monkeypatch.setattr(pid_advice, broken, lambda *a, **k: (_ for _ in ()).throw(RuntimeError("規則表壞了")))
    p = make_panel()
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    m = p.summary_model()
    assert m is not None and p.page_summary.model is m and p.page_summary.placeholder_text == ""
    assert p.header.chip_verdict is not None and p.header.chip_verdict.toolTip() == m.headline
    a = p.page_advice
    assert a.state == PT.STATUS_FAIL and a.placeholder_text == "✗  分析失敗:RuntimeError: 規則表壞了" and a.model is None and p.advice_model() is None
    assert p._glyphs[a].state == PT.STATUS_FAIL and p._glyphs[p.page_summary].state != PT.STATUS_FAIL
    assert p.report_missing()["advice"] == "失敗:RuntimeError: 規則表壞了" and "advice" not in p.missing_kinds()
    assert "判讀(失敗:RuntimeError: 規則表壞了)" in p.report_text() and "advice" not in p.products(advice=True)
    asked: list[str] = []
    paths = [tmp_path / "card.png", tmp_path / "products"]
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(paths.pop(0)), ""))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(paths.pop(0)))
    monkeypatch.setattr(QMessageBox, "question", lambda _p, _t, text, *a, **k: (asked.append(str(text)), QMessageBox.StandardButton.Yes)[1])
    assert p.export("card_png") == [str(tmp_path / "card.png")] and asked == []           # 摘要卡 PNG 本來就不含判讀:不問
    assert p.export("products") and len(asked) == 1 and "判讀(失敗:RuntimeError: 規則表壞了)" in asked[0]
    capsys.readouterr()
    monkeypatch.setattr(pid_advice, broken, real)
    p._schedule_summary()
    assert wait_until(lambda: p.advice_model() is not None, 5000)
    assert a.model is p.advice_model() and a.state in (STATUS_DONE, PT.STATUS_WARN) and "advice" not in p.report_missing()


def test_copter_log_is_not_applicable_but_the_card_stays(make_panel, synth_ld):
    """多旋翼(合成):摘要卡照常;判讀頁整份不適用(—),寫明摘要卡的量測仍有效;報告的『判讀』一節也只有那一句;文字 ≤ 420。"""
    p = make_panel(inner="advice")
    run_j1(p, synth_ld["cop"])
    wait_chain(p)
    m, a = p.advice_model(), p.page_advice
    assert p.summary_model() is not None and m is not None and m.gate.mode == "not_applicable"
    assert a.state == PT.STATUS_NA and "摘要卡的量測仍有效" in a.state_tip and a.rows == {} and nonspace(a.texts()) <= BUDGET_COPTER
    assert [r.rule_id for r in m.results] == ["ADV:vehicle-gate"] and m.results[0].reason == "not_applicable_vehicle"
    assert "多旋翼記錄：摘要卡的量測仍有效，知識庫判讀不適用" in p.report_text()


# ================================================================ 4. 原始碼

def test_advice_page_source_has_no_links_no_green_and_no_normal():
    """判讀頁:沒有可點的外部連結(``setOpenExternalLinks`` / ``QDesktopServices`` / ``openUrl``)、沒有綠色(``S_GOOD``)、不寫『正常』這類結論字、
    不印東西、模組層不匯入 ``pid_advisor``;ui/pid 底下任何檔案都沒有 ``setOpenExternalLinks``。"""
    src = (ROOT / "ui" / "pid" / "pages" / "advice.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not names & {"setOpenExternalLinks", "QDesktopServices", "openUrl", "S_GOOD", "print"}
    assert not any(w in src for w in VERDICT_WORDS)
    assert not [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) and "pid_advisor" in (getattr(n, "module", "") or "")]
    for f in (ROOT / "ui" / "pid").rglob("*.py"):
        assert "setOpenExternalLinks" not in f.read_text(encoding="utf-8"), f
    assert exporting.GUI_ONLY_STEMS[0] == "advice" and exporting.PRODUCT_ORDER[0] == "advice"
