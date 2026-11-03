"""「PID 調參」分頁的**比較頁**(Stage 11;``ui/pid/pages/compare.py``、``ui/pid/panel.py`` 的基準 / 比較工作、``ui/pid/worker.py`` 的
``rate_of_file`` / ``compare_rates``)的測試(offscreen Qt,pytest;Stage 10–11 設計 §7.3)。

* **Hero 與自己比較**:比較頁顯示出來就啟動 rate(只有 rate);〔設為「修改前」〕→〔比較〕:4 個視窗都可比、0 個旗標、箭頭中性(只有灰階,沒有綠色)、
  每列都有條件行;分析器的比較結果原樣進產物;
* **基準跨 log**(D12a):換 log、重新分析、J1 失敗都不動基準列;基準只存純 dict,舊 log 的 ``LogIndex`` 照樣釋放(weakref);
* **配對**(D12):標籤不同 → 打開配對編輯器(不是空頁),套用後的列標成『手動配對』、產物是 ``compare_manual``;已經自動配對的視窗也能重新配對 / 排除,
  〔還原自動配對〕回到 4 列;
* **拒絕與錯誤**:Hero 對 log 124(另一份 .bin,背景工作分析)→ 分析器拒絕跨機型、訊息原樣;別的分析 / 缺鍵的 JSON → 一句可讀的話,不是 traceback,
  基準不變;換基準先問,換了就清掉舊的比較(頁面、產物、報告);
* **另一份 .bin**(D12c):自己開的索引跑完就釋放、不取代目前的 log;同一個檔再載入一次也重跑。

真實 log 用 ``tests/real_logs.require``(釘選大小 / sha256);合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import copy
import gc
import json
import os
import sys
import threading
import weakref
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from core import logio  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from pid_advisor import api  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402,F401  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import compare_model as cm  # noqa: E402
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402
from ui.pid.pages import compare as cmp_page  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import STAGE_SEGMENTS, CoreStage  # noqa: E402
from ui.pid.style import STATUS_DONE, gui_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden" / "hero" / "v1"
RATE_JSON = GOLDEN / "rate" / "rate.json"
BALANCE_JSON = GOLDEN / "balance" / "balance.json"
HERO_LABELS = ("QSTABILIZE", "QHOVER", "QLOITER", "QLOITER #2")
NEUTRAL = {theme.INK_2, theme.MUTED}


# ================================================================ 工具(與 test_pid_tab_ui 相同的小工具;各檔自給自足)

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


def logdata_of(path: Path) -> LogData:
    """合成 .bin(沒有位置訊息,``logio.load_bin`` 會拒絕)→ GUI 用的 LogData:共用索引 + ARM 事件 + 一條只提供 ``t_base`` 的假位置來源。"""
    ix = LogIndex.open_dataflash(path)
    rate_t = ix.raw_table("RATE")["t"]
    arm = ix.raw_table("ARM")
    events = [LogEvent(float(t), EV_ARM if int(s) else EV_DISARM) for t, s in zip(arm["t"], arm["ArmState"], strict=True)] if arm is not None else []
    src = TrajSource("VISP", KIND_NED, np.array([float(rate_t[0]) - 2.0, float(rate_t[-1]) + 3.0]), ned=np.zeros((2, 3)))
    return LogData(sources={"VISP": src}, path=str(path), events=events, index=ix)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    d = tmp_path_factory.mktemp("pid_compare")
    paths = {"qp": dfsynth.make_flight(d / "qp.BIN")}
    return {"paths": paths, "qp": logdata_of(paths["qp"])}


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture
def make_panel(qapp, tmp_path):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = "compare") -> PidPanel:
        p = PidPanel()
        p.export_root = tmp_path / "export_root"
        if inner == "compare":
            p.tabs.setCurrentWidget(p.page_compare)    # 比較頁顯示著:只啟動 rate(D1 的鏈)
        elif inner == "events":
            p.tabs.setCurrentWidget(p.page_events)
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


def run_j1(panel: PidPanel, ld, timeout_ms: int = 60000) -> None:
    n = panel.job_core.started
    panel.set_logdata(ld)
    assert panel.isVisible()
    assert wait_until(lambda: panel.job_core.started > n, 5000), "分頁顯示著,換 log 之後 J1 應該啟動"
    assert wait_until(lambda: not panel.job_core.active, timeout_ms), "J1 逾時"
    assert panel.last_error == "", panel.last_error
    pump(60)


def wait_rate(p: PidPanel, timeout_ms: int = 60000) -> None:
    assert wait_until(lambda: ("rate" in p._evidence or "rate" in p._ev_failed) and not p.job_ev["rate"].active, timeout_ms)
    pump(120)


def compare_and_wait(p: PidPanel, mapping=None, timeout_ms: int = 30000) -> cm.CompareView:
    n = p.job_compare.started
    assert p.run_compare(mapping), p.page_compare.lbl_status.text()
    assert wait_until(lambda: p.job_compare.started > n and not p.job_compare.active, timeout_ms)
    pump(80)
    assert p.page_compare.view is not None, p.page_compare.lbl_status.text()
    return p.page_compare.view


def apply_pairing(p: PidPanel, choose: dict[str, str]) -> cm.CompareView:
    """配對編輯器:把 ``choose`` 裡的修改後標籤選到指定的修改前標籤(或 EXCLUDE),按〔套用配對〕。"""
    pg = p.page_compare
    for after, before in choose.items():
        cmb = pg.pairing_combo(after)
        assert cmb is not None, after
        i = cmb.findData(before)
        assert i >= 0, (after, before)
        cmb.setCurrentIndex(i)
    n = p.job_compare.started
    pg.btn_apply_pairing.click()
    assert wait_until(lambda: p.job_compare.started > n and not p.job_compare.active, 30000)
    pump(80)
    return pg.view


@pytest.fixture
def answers(monkeypatch):
    """``QMessageBox.question`` 換成記錄 + 依序回答(預設 Yes);其他對話框不准跳出來(沒有 pytest-timeout,模態對話框會卡死)。"""
    asked: list[tuple[str, str]] = []
    replies: list = []

    def question(_parent, title, text, *a, **k):
        asked.append((title, text))
        return replies.pop(0) if replies else QMessageBox.StandardButton.Yes

    def boom(*a, **k):
        raise AssertionError(f"不該跳出的對話框:{a[1:3]}")

    monkeypatch.setattr(QMessageBox, "question", question)
    for name in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, name, boom)
    return {"asked": asked, "replies": replies}


# ================================================================ 1. Hero 與自己比較

def test_hero_self_compare_all_comparable_zero_flagged_neutral_arrows(make_panel, hero_ld, answers):
    """比較頁顯示著:J1 → 只有 rate(balance / yaw 不跑);〔設為「修改前」〕→〔比較〕:4 列都可比、0 旗標、沒有配不上的、延遲沒有灰掉;
    格子只有中性的灰階(沒有綠色、沒有琥珀);每列都有條件行;分頁 ●『已分析』;產物 == 分析器 ``api.run_compare`` 對同樣兩份 dict 的結果。"""
    p = make_panel()
    assert p.tabs.currentWidget() is p.page_compare
    assert p.page_compare.placeholder_text == cmp_page.MSG_NO_LOG and not p.page_compare.btn_compare.isEnabled() and p.page_compare.state is None
    run_j1(p, hero_ld)
    wait_rate(p)
    assert p.job_ev["rate"].started == 1 and p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0     # 比較頁的鏈只要 rate
    pg = p.page_compare
    assert pg.placeholder_text == cmp_page.HINT_NO_BASELINE and pg.btn_before.isEnabled() and not pg.btn_compare.isEnabled()
    assert pg.btn_compare.toolTip() == cmp_page.TIP_NEED_BASELINE and p.header.btn_before.isEnabled()
    p.header.btn_before.click()                                                        # header 的〔設為「修改前」〕
    pump(60)
    b = p.baseline
    assert b is not None and b.origin == "current" and b.labels == HERO_LABELS and b.path == hero_ld.path
    assert b.rate == cm.roundtrip(p._evidence["rate"].data) and b.rate is not p._evidence["rate"].data            # 純 dict 的副本
    assert pg.lbl_base.text() == f"修改前:{os.path.basename(hero_ld.path)}(目前的 log)· 視窗 " + "、".join(HERO_LABELS)
    assert pg.btn_compare.isEnabled() and pg.placeholder_text == cmp_page.HINT_READY and answers["asked"] == []
    v = compare_and_wait(p)
    assert not v.refused and len(v.rows) == 4 and {r.label for r in v.rows} == set(HERO_LABELS)
    assert v.n_flagged == 0 and all(r.comparable and not r.manual and r.flagged_text == "" for r in v.rows)
    assert v.unmatched_before == () and v.unmatched_after == () and v.excluded == () and v.lag_note == "" and not v.needs_pairing
    for r in v.rows:
        assert {ch.state for ch in r.conditions} <= {"within", "unchecked"}
        assert next(ch for ch in r.conditions if ch.field == "bat_volt_mean").state == "unchecked"          # Hero 沒有 BAT
        for c in r.cells:
            assert c.arrow in ("→", "") and c.badge == ""                                                     # 自己比自己:箭頭只有『相同』
    grid = pg.grid
    grid.flush_draw()
    assert grid.colours and grid.colours <= NEUTRAL, grid.colours                                            # 沒有綠色、沒有琥珀
    assert theme.S_GOOD not in grid.colours and theme.S_WARN not in grid.colours
    assert len(grid.cond_texts) == 4 and all(row for row in grid.cond_texts)                                 # 每列都有條件行
    assert any(t.startswith("門檻內 ") for t in grid.cond_texts[0]) and any("電壓 未檢查" in t for t in grid.cond_texts[0])
    assert len(grid.cells) == 4 * 9 and all(c["arrow"] in ("→", "") for c in grid.cells)
    assert grid.footer[-1] == v.caveat and cm.CAVEAT in v.caveat                                             # 提醒永遠顯示
    assert pg.state == STATUS_DONE and p._glyphs[pg].state == STATUS_DONE and pg.stack_result.currentIndex() == 1
    rate = p._evidence["rate"].data
    expect = api.run_compare(cm.roundtrip(rate), cm.roundtrip(rate))
    prods = p.products()
    assert "compare" in prods and "compare_manual" not in prods
    assert prods["compare"][0] == expect.data and prods["compare"][1] == expect.md
    assert pg.btn_pairing.isEnabled() and not pg.pairing_box.isVisible()
    assert pg.lbl_status.text() == "已比較 4 個視窗"


def test_compare_page_starts_rate_and_keeps_the_baseline_label(make_panel, hero_ld, synth, answers):
    """有基準(Hero)之後,**比較頁還是目前的頁**時換成合成 QuadPlane:新的 log 的 rate 由比較頁啟動;基準列在 ``set_logdata``、``refresh``、
    J1 失敗(``_on_failed``)之後都還寫著同一個基準;舊的比較被清掉。"""
    p = make_panel()
    run_j1(p, hero_ld)
    wait_rate(p)
    assert p.set_before()
    compare_and_wait(p)
    b = p.baseline
    label = p.page_compare.lbl_base.text()
    assert "修改前:" in label and "QLOITER #2" in label
    n = p.job_ev["rate"].started
    run_j1(p, synth["qp"])
    assert p.tabs.currentWidget() is p.page_compare
    assert p.baseline is b and p.page_compare.lbl_base.text() == label and p.comparison is None and p.page_compare.view is None
    assert wait_until(lambda: p.job_ev["rate"].started > n, 5000), "比較頁顯示著:新 log 的 rate 應該啟動"
    wait_rate(p)
    assert p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0
    assert p.page_compare.placeholder_text == cmp_page.HINT_READY and p.page_compare.btn_compare.isEnabled()
    v = compare_and_wait(p)                                                            # Hero(修改前)對合成 QuadPlane(修改後):同機型,照比
    assert not v.refused and {r.label for r in v.rows} == {"QSTABILIZE", "QHOVER"} and set(v.unmatched_before) == {"QLOITER", "QLOITER #2"}
    assert p.page_compare.state == PT.STATUS_WARN and "配不上" in p.page_compare.state_tip                          # 配不上的視窗 → ▲
    p.refresh()
    pump(120)
    assert p.baseline is b and p.page_compare.lbl_base.text() == label and p.comparison is None
    assert wait_until(lambda: not p.job_core.active, 30000)
    pump(100)
    p._on_failed(p.job_core.generation, "advisor-core", "RuntimeError: 測試用的 J1 失敗\n\nTraceback (most recent call last):\n")
    pump(150)
    assert p.page_compare.lbl_base.text() == label and p.baseline is b
    assert p.page_compare.state == PT.STATUS_FAIL and "測試用的 J1 失敗" in p.page_compare.placeholder_text
    assert "Traceback" not in p.page_compare.placeholder_text


# ================================================================ 2. 配對

def test_different_labels_show_manual_pairing_not_an_empty_page(make_panel, hero_ld, tmp_path, answers):
    """修改前(Hero 黃金 rate.json,標籤全部改名)與修改後(Hero)沒有同名視窗:自動配對 0 列 → 配對編輯器自動打開(不是空頁);
    在編輯器把每個修改後視窗配到改名後的同一個視窗 → 4 列都標『手動配對』、0 旗標;產物是 ``compare_manual``(GUI 才有),報告寫出配對。"""
    rate = json.loads(RATE_JSON.read_text(encoding="utf-8"))
    rename = {lab: f"第一趟 {i + 1}" for i, lab in enumerate(HERO_LABELS)}
    for w in rate["windows"]:
        w["label"] = rename[w["label"]]
    base = tmp_path / "before" / "renamed_rate.json"
    base.parent.mkdir()
    base.write_text(json.dumps(rate, ensure_ascii=False, indent=1), encoding="utf-8")
    p = make_panel()
    run_j1(p, hero_ld)
    wait_rate(p)
    assert p.load_baseline_json(str(base))
    assert p.baseline.origin == "file" and p.baseline.labels == tuple(rename.values())
    v = compare_and_wait(p)
    pg = p.page_compare
    assert v.rows == () and v.needs_pairing and set(v.unmatched_before) == set(rename.values())
    assert pg.pairing_box.isVisible() and pg.stack_result.currentIndex() == 1                               # 編輯器打開,結果區不是空頁
    assert {lab: c.currentData() for lab, c in pg._pair_rows} == {lab: cm.EXCLUDE for lab in HERO_LABELS}       # 預設:沒有同名 → 排除
    assert pg.state == PT.STATUS_WARN
    v = apply_pairing(p, rename)
    assert len(v.rows) == 4 and all(r.manual for r in v.rows) and v.n_flagged == 0 and not v.needs_pairing
    assert {r.label for r in v.rows} == set(rename.values()) and v.unmatched_before == () and v.excluded == ()
    prods = p.products()
    assert "compare_manual" in prods and "compare" not in prods and prods["compare_manual"][0]["rows"]
    assert p.comparison.mapping == rename
    notes = p._report_notes()
    assert any(n.startswith("手動配對:修改後 QSTABILIZE → 修改前 第一趟 1") for n in notes), notes
    pump(150)
    assert "手動配對:" in p.report_text() and "# 修改前後比較" in p.report_text()
    assert pg.state == PT.STATUS_WARN and "手動配對" in pg.state_tip                                         # 手動配對的列:▲ 說明


def test_edit_pairing_repairs_an_auto_matched_window(make_panel, hero_ld, answers):
    """修改前 = Hero 黃金 rate.json(與現場同名的 4 個視窗,自動配對 4 列);在編輯器把修改後的 ``QLOITER`` 配到修改前的 ``QLOITER #2``、
    修改後的 ``QLOITER #2`` 排除 → ``QLOITER #2`` 那列是手動配對、``QLOITER`` 只在修改前、``QLOITER #2`` 列在排除;〔還原自動配對〕→ 4 列同名。"""
    p = make_panel()
    run_j1(p, hero_ld)
    wait_rate(p)
    assert p.load_baseline_json(str(RATE_JSON))
    v = compare_and_wait(p)
    assert len(v.rows) == 4 and not any(r.manual for r in v.rows) and v.lag_note == ""                       # 黃金 rate 用預設 max_lag 0.5:延遲照常並排
    pg = p.page_compare
    assert not pg.pairing_box.isVisible() and pg.btn_pairing.isEnabled()
    pg.btn_pairing.click()
    assert pg.pairing_box.isVisible()
    assert {lab: c.currentData() for lab, c in pg._pair_rows} == {lab: lab for lab in HERO_LABELS}
    v = apply_pairing(p, {"QLOITER": "QLOITER #2", "QLOITER #2": cm.EXCLUDE})
    row = next(r for r in v.rows if r.label == "QLOITER #2")
    assert row.manual and [r.label for r in v.rows if r.manual] == ["QLOITER #2"]
    assert v.unmatched_before == ("QLOITER",) and v.excluded == ("QLOITER #2",) and v.unmatched_after == ()
    assert not row.comparable and row.flagged_text.startswith("▲ 條件可能不可比") and "高度" in row.flagged_text    # 近地 QLOITER 對 5 m 的 QLOITER #2
    pg.grid.flush_draw()
    footer = pg.grid.footer
    assert "只在修改前:QLOITER" in footer and "排除:QLOITER #2" in footer
    assert theme.S_WARN in pg.grid.colours and theme.S_GOOD not in pg.grid.colours                          # 琥珀只配 ▲ 的條件旗標,沒有綠色
    assert "compare_manual" in p.products()
    n = p.job_compare.started
    pg.btn_auto_pairing.click()
    assert wait_until(lambda: p.job_compare.started > n and not p.job_compare.active, 30000)
    pump(80)
    v = pg.view
    assert len(v.rows) == 4 and not any(r.manual for r in v.rows) and v.excluded == () and v.unmatched_before == ()
    assert "compare" in p.products() and "compare_manual" not in p.products() and p.comparison.mapping is None


# ================================================================ 3. 拒絕、錯誤、換基準

def test_hero_vs_124_is_refused_with_the_analyzers_message(make_panel, hero_ld, answers):
    """目前 = Hero(QuadPlane),修改前 = log 124(多旋翼;『vs 另一份 .bin』在背景分析):分析器拒絕跨機型比較,訊息原樣顯示;分頁 —『不適用』;
    沒有比較列、沒有配對編輯器;比較產物照樣是分析器的拒絕結果(與 CLI 相同的形狀)。"""
    p = make_panel()
    run_j1(p, hero_ld)
    wait_rate(p)
    l124 = real_logs.require("124")
    assert p.load_baseline_bin(str(l124))
    assert wait_until(lambda: p.job_otherbin.started == 1 and not p.job_otherbin.active, 120000)
    pump(100)
    b = p.baseline
    assert b is not None and b.origin == "bin" and b.name == os.path.basename(str(l124)) and b.labels
    assert p.session.path == hero_ld.path and p.session.index is hero_ld.index                                # 不取代目前的 log
    v = compare_and_wait(p)
    pg = p.page_compare
    assert v.refused and v.rows == () and v.error.startswith("跨機型比較被拒絕")
    assert pg.lbl_status.text().startswith("跨機型比較被拒絕") and pg.lbl_status.text() == v.error
    assert pg.state == PT.STATUS_NA and p._glyphs[pg].state == PT.STATUS_NA and pg.state_tip == v.error
    assert v.error in pg.placeholder_text and pg.stack_result.currentIndex() == 0 and not pg.pairing_box.isVisible()
    assert not pg.btn_pairing.isEnabled()
    data = p.products()["compare"][0]
    assert data["refused"] is True and data["rows"] == [] and data["error"] == v.error


def test_loading_a_bad_baseline_json_shows_a_readable_message(make_panel, hero_ld, tmp_path, answers, capsys):
    """載入別的分析的 JSON(balance.json)、缺鍵的舊格式、壞掉的 JSON:一句可讀的話(檔名開頭;不是 traceback / KeyError),基準不變,分頁 ✗;
    拖放 .json 走同一條路並切到比較頁;下一次成功的操作清掉 ✗。"""
    p = make_panel(inner="events")
    run_j1(p, hero_ld)
    assert p.load_baseline_json(str(RATE_JSON))
    b = p.baseline
    pg = p.page_compare
    old = json.loads(RATE_JSON.read_text(encoding="utf-8"))
    for w in old["windows"]:
        del w["conditions"]
    missing = tmp_path / "old_rate.json"
    missing.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    broken = tmp_path / "broken.json"
    broken.write_text('{"windows": [', encoding="utf-8")
    msgs: list[str] = []
    p.message.connect(msgs.append)
    for path, words in ((BALANCE_JSON, ("balance.json", "不是 rate.json")), (missing, ("old_rate.json", "缺 conditions")),
                        (broken, ("broken.json", "JSON 格式錯誤"))):
        assert p.load_baseline_json(str(path)) is False
        text = pg.lbl_status.text()
        assert all(w in text for w in words), text
        assert "Traceback" not in text and "KeyError" not in text and msgs[-1] == text
        assert p.baseline is b and pg.state == PT.STATUS_FAIL and p._glyphs[pg].state == PT.STATUS_FAIL
    p.tabs.setCurrentWidget(p.page_events)
    p.handle_dropped([str(BALANCE_JSON)])
    assert p.tabs.currentWidget() is pg and "balance.json" in pg.lbl_status.text() and p.baseline is b
    assert answers["asked"] == []                                                       # 壞檔不會走到『要不要取代』
    p.handle_dropped([str(RATE_JSON)])                                                  # 同一份好的基準:先問要不要取代(Yes)
    assert len(answers["asked"]) == 1 and p.baseline is not b and pg.state != PT.STATUS_FAIL
    assert "Traceback" not in capsys.readouterr().err


def test_replacing_the_baseline_asks_and_clears_the_old_comparison(make_panel, hero_ld, tmp_path, answers):
    """已經有比較時換基準:先問(No → 基準、比較都不變);Yes → 舊的比較清掉(頁面、``products()``、報告都沒有比較那一節);清除基準同樣清掉。"""
    p = make_panel()
    run_j1(p, hero_ld)
    wait_rate(p)
    assert p.set_before()
    compare_and_wait(p)
    pump(150)
    assert "compare" in p.products() and "# 修改前後比較" in p.report_text()
    b = p.baseline
    answers["replies"].append(QMessageBox.StandardButton.No)
    assert p.load_baseline_json(str(RATE_JSON)) is False
    assert len(answers["asked"]) == 1 and answers["asked"][0][0] == "取代修改前基準?"
    assert os.path.basename(hero_ld.path) in answers["asked"][0][1] and "rate.json" in answers["asked"][0][1]
    assert p.baseline is b and p.comparison is not None and p.page_compare.view is not None
    answers["replies"].append(QMessageBox.StandardButton.Yes)
    assert p.load_baseline_json(str(RATE_JSON)) is True
    pump(200)
    assert p.baseline is not b and p.baseline.origin == "file" and p.comparison is None and p.page_compare.view is None
    assert "compare" not in p.products() and "# 修改前後比較" not in p.report_text() and "比較的修改前基準" not in p.report_text()
    assert p.page_compare.placeholder_text == cmp_page.HINT_READY
    compare_and_wait(p)
    p.page_compare.btn_clear.click()
    pump(150)
    assert p.baseline is None and p.comparison is None and "compare" not in p.products()
    assert p.page_compare.lbl_base.text() == cmp_page.NO_BASELINE_TEXT and p.page_compare.placeholder_text == cmp_page.HINT_NO_BASELINE
    assert p.page_compare.state is None and not p.page_compare.btn_compare.isEnabled()
    assert p.run_compare() is False and p.page_compare.lbl_status.text() == panel_mod.MSG_NEED_BASELINE


# ================================================================ 4. 另一份 .bin 與記憶體

def test_vs_other_bin_opens_and_releases_its_own_index(make_panel, synth, tmp_path, monkeypatch, answers):
    """『vs 另一份 .bin』:背景工作自己開另一份 log 的索引(``LogIndex.open_dataflash``),跑完 rate 就釋放(weakref 是 None);目前的 log 的索引不變;
    ``clear_baseline()`` 之後再載入同一份 .bin 會重跑(``force``)。(換 log 不作廢這個工作:見 ``test_vs_other_bin_survives_set_logdata``。)"""
    (tmp_path / "other").mkdir()
    other = dfsynth.make_flight(tmp_path / "other" / "o.BIN")
    refs: list[weakref.ref] = []
    real = LogIndex.open_dataflash

    def recording(cls, path, progress_cb=None):
        ix = real(path, progress_cb)
        refs.append(weakref.ref(ix))
        return ix

    p = make_panel()
    ld = synth["qp"]
    run_j1(p, ld)
    wait_rate(p)
    monkeypatch.setattr(LogIndex, "open_dataflash", classmethod(recording))
    assert p.load_baseline_bin(str(other))
    assert p.header.lbl_busy.isVisible() and "修改前 log" in p.header.lbl_busy.text()
    assert wait_until(lambda: not p.job_otherbin.active, 60000)
    pump(100)
    assert p.baseline is not None and p.baseline.origin == "bin" and p.baseline.path == str(other)
    assert p.session.index is ld.index and p.session.path == ld.path                                          # 目前的 log 沒有被取代
    assert len(refs) == 1
    for _ in range(3):
        gc.collect()
        pump(30)
    assert refs[0]() is None, "另一份 log 的索引在工作結束後應該已經釋放"
    assert p.job_otherbin.key == ("bin", str(other)) and not p.header.lbl_busy.isVisible()
    v = compare_and_wait(p)
    assert not v.refused and len(v.rows) == 2 and v.n_flagged == 0                                             # 同一個合成架次的兩份檔:可比
    p.clear_baseline()
    assert p.baseline is None and p.job_otherbin.key is None
    n = p.job_otherbin.started
    assert p.load_baseline_bin(str(other)) and p.job_otherbin.started == n + 1
    assert wait_until(lambda: not p.job_otherbin.active, 60000)
    pump(80)
    assert p.baseline is not None and len(refs) == 2
    assert p.load_baseline_bin(str(tmp_path / "missing.bin")) is False and "讀不到檔案" in p.page_compare.lbl_status.text()


def test_vs_other_bin_survives_set_logdata(make_panel, synth, tmp_path, monkeypatch, answers):
    """換 log 不作廢『vs 另一份 .bin』的工作(它的鍵只有路徑,結果是跨 log 的基準;D12c):工作進行中換 log → 工作還在、鍵不變、結果沒有被丟棄
    (``dropped`` 不變),跑完照樣成為基準(``origin == 'bin'``);目前的 log 是新換的那一份;它的進度文字在換 log 之後還在(只有舊的比較的狀態才清掉)。"""
    (tmp_path / "other").mkdir()
    other = dfsynth.make_flight(tmp_path / "other" / "o.BIN")
    cop = logdata_of(dfsynth.make_copter_flight(tmp_path / "cop.BIN"))
    gate, entered = threading.Event(), threading.Event()
    real = worker.rate_of_file

    def slow(path, ctx):
        entered.set()
        gate.wait(30)
        return real(path, ctx)

    monkeypatch.setattr(worker, "rate_of_file", slow)                       # panel 在工作裡才查 ``worker.rate_of_file``:換掉就生效
    p = make_panel()
    run_j1(p, synth["qp"])
    wait_rate(p)
    pg = p.page_compare
    try:
        assert p.load_baseline_bin(str(other))
        assert wait_until(entered.is_set, 10000) and p.job_otherbin.active
        d0 = p.job_otherbin.dropped
        assert "分析另一份 log 的追蹤中" in pg.lbl_status.text()
        p.set_logdata(cop)                                                  # 工作卡在 rate_of_file 裡的時候換 log
        assert p.job_otherbin.active and p.job_otherbin.key == ("bin", str(other))
        assert "分析另一份 log 的追蹤中" in pg.lbl_status.text()
    finally:
        gate.set()
    assert wait_until(lambda: not p.job_otherbin.active, 60000)
    pump(100)
    assert p.job_otherbin.dropped == d0, "換 log 不可以丟棄『vs 另一份 .bin』的結果"
    assert p.baseline is not None and p.baseline.origin == "bin" and p.baseline.path == str(other)
    assert p.session.path == cop.path and p.session.index is cop.index                                  # 沒有取代剛換的 log
    assert wait_until(lambda: not p.job_core.active, 30000)
    pump(60)


def test_compare_status_line_is_cleared_on_reanalyze_and_log_change(make_panel, synth, tmp_path, monkeypatch, answers):
    """比較頁的狀態行(『已比較 n 個視窗』、拒絕原因、『比較中…』)屬於舊的比較:〔重新分析〕與換 log 都清掉它(結果區同時回到『按〔比較〕』);
    比較還在跑時按〔重新分析〕:作廢的比較不會再送結果回來,所以『比較中…』也要當場清掉,不能一直留著。"""
    p = make_panel()
    pg = p.page_compare
    run_j1(p, synth["qp"])
    wait_rate(p)
    assert p.set_before()
    compare_and_wait(p)
    assert pg.lbl_status.text().startswith("已比較 ")
    p.refresh()
    pump(60)
    assert pg.lbl_status.text() == "" and p.comparison is None
    assert wait_until(lambda: not p.job_core.active, 30000)
    wait_rate(p)
    assert pg.placeholder_text == cmp_page.HINT_READY
    gate = threading.Event()
    real = worker.compare_rates

    def slow(before, after, ctx):
        gate.wait(30)
        return real(before, after, ctx)

    monkeypatch.setattr(worker, "compare_rates", slow)
    try:
        assert p.run_compare() and pg.lbl_status.text() == "比較中…"
        p.refresh()                                                         # 比較進行中按〔重新分析〕
        pump(60)
        assert pg.lbl_status.text() == "" and not p.job_compare.active
    finally:
        gate.set()
    assert wait_until(lambda: not p.job_compare.is_alive(), 30000)
    pump(100)
    assert pg.lbl_status.text() == "" and p.comparison is None                                           # 作廢的比較沒有送結果回來
    assert wait_until(lambda: not p.job_core.active, 30000)
    wait_rate(p)
    monkeypatch.setattr(worker, "compare_rates", real)
    compare_and_wait(p)
    assert pg.lbl_status.text().startswith("已比較 ")
    p.set_logdata(logdata_of(dfsynth.make_copter_flight(tmp_path / "cop.BIN")))
    assert pg.lbl_status.text() == "" and p.comparison is None and pg.view is None
    assert wait_until(lambda: not p.job_core.active, 30000)
    pump(60)


def test_compare_page_says_not_applicable_when_segments_are_not_applicable(make_panel, synth, answers):
    """事件切段不適用(改判成固定翼):rate 永遠不會跑——比較頁顯示著也不寫『切到這個分頁時開始分析』,而是 —『不適用』與事件切段的原因(同摘要頁);
    〔設為「修改前」〕(header 與比較頁)與〔比較〕的 tooltip 寫同一個原因,不叫使用者去開頁面。事件切段失敗走同一條路(✗ 與錯誤的第一行)。"""
    p = make_panel()
    p.set_vehicle_override("plane")
    run_j1(p, synth["qp"])
    pump(150)
    st = p._seg_stage
    assert p.profile_info.profile.kind == "plane" and st is not None and st.note and p._seg is None
    pg = p.page_compare
    assert p.tabs.currentWidget() is pg and pg.isVisible() and p.job_ev["rate"].started == 0
    note = gui_text(st.note)
    assert pg.placeholder_text == f"—  不適用:{note}" and pg.placeholder_text != panel_mod.MSG_LAZY
    assert pg.state == PT.STATUS_NA and p._glyphs[pg].state == PT.STATUS_NA
    ok, tip = p._rate_ready()
    assert not ok and note in tip
    for t in (p.header.btn_before.toolTip(), pg.btn_before.toolTip()):
        assert note in t and "先開" not in t, t
    assert p.load_baseline_json(str(RATE_JSON))                                                          # 有基準:〔比較〕也寫同一個原因
    pump(60)
    assert not pg.btn_compare.isEnabled() and note in pg.btn_compare.toolTip() and "先開" not in pg.btn_compare.toolTip()
    assert pg.placeholder_text == f"—  不適用:{note}" and pg.state == PT.STATUS_NA
    err = "ValueError: 切段壞了\n\nTraceback (most recent call last):\n"
    p._on_partial(p.job_core.generation, "advisor-core", STAGE_SEGMENTS, CoreStage(STAGE_SEGMENTS, error=err))       # 事件切段失敗(不是不適用)
    pump(150)
    assert pg.state == PT.STATUS_FAIL and pg.placeholder_text == "✗  分析失敗:ValueError: 切段壞了"
    ok, tip = p._rate_ready()
    assert not ok and tip == "事件切段失敗:ValueError: 切段壞了"
    assert pg.btn_before.toolTip() == tip and "Traceback" not in p.header.btn_before.toolTip()


def test_baseline_survives_set_logdata_and_holds_no_logindex(make_panel, tmp_path, answers):
    """D10 / D12a:基準在換 log 之後還在(內容不變),但它只有純 dict——舊 log 的 ``PidSession`` 與 ``LogIndex`` 照樣釋放(weakref 是 None);
    每個背景工作的鍵都不留舊的工作階段。"""
    p = make_panel()
    (tmp_path / "a").mkdir()
    ld_a = logdata_of(dfsynth.make_flight(tmp_path / "a" / "a.BIN"))
    ref_ix = weakref.ref(ld_a.index)
    run_j1(p, ld_a)
    wait_rate(p)
    assert p.set_before()
    compare_and_wait(p)
    ref_session = weakref.ref(p.session)
    snapshot = copy.deepcopy(p.baseline.rate)
    p.tabs.setCurrentWidget(p.page_report)                                              # 報告頁也看過(它只留文字)
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in ("balance", "yaw")), 60000)
    pump(200)
    assert p.page_report.md
    del ld_a
    ld_b = logdata_of(dfsynth.make_copter_flight(tmp_path / "b.BIN"))
    p.set_logdata(ld_b)
    pump(150)
    for _ in range(3):
        gc.collect()
        pump(30)
    assert ref_ix() is None, "換 log 之後舊 LogIndex 應該已經釋放(基準只存純 dict)"
    assert ref_session() is None
    assert p.baseline is not None and p.baseline.rate == snapshot and p.baseline.origin == "current"
    jobs = (p.job_core, *p.job_ev.values(), p.job_logparams, p.job_paramfile, p.job_otherbin, p.job_compare)
    assert all(j.key is None or j.key is p.session or (isinstance(j.key, tuple) and any(x is p.session for x in j.key)) for j in jobs), [j.key for j in jobs]


# ================================================================ 5. 頁面本身

def test_compare_page_contract_acts_on_the_result_area_only(qapp):
    """頁面契約(``clear`` / ``show_pending`` / ``show_na`` / ``show_failure``)只動結果區:基準列與按鈕不受影響;``show_failure`` 只寫第一行。
    箭頭與徽章:延遲設定不同(命令列 rate_lag3 的 max_lag 3 對黃金 rate 的 0.5)→ 整欄延遲變灰、▲ chip 寫原因、灰掉的格不畫啞鈴。"""
    pg = cmp_page.ComparePage()
    pg.resize(1200, 700)
    pg.show()
    pump(40)
    lag3 = json.loads((GOLDEN / "rate_lag3" / "rate.json").read_text(encoding="utf-8"))
    rate = json.loads(RATE_JSON.read_text(encoding="utf-8"))
    pg.set_baseline(cm.make_baseline(lag3, "file", "rate_lag3.json", str(GOLDEN / "rate_lag3" / "rate.json")))
    label = pg.lbl_base.text()
    assert "rate_lag3.json" in label and "rate.json" in label
    c = api.run_compare(lag3, rate).data
    v = cm.compare_view(c, lag3, rate)
    pg.set_view(v)
    pg.grid.flush_draw()
    assert v.lag_note and "max_lag_s 3" in v.lag_note and "0.5" in v.lag_note
    assert [ch.text() for ch in pg.chip_labels][0] == "▲ " + v.lag_note
    lag_cells = [x for x in pg.grid.cells if x["metric"] == "lag_s"]
    assert lag_cells and all(x["greyed"] and x["text"] == "—" and x["arrow"] == "" for x in lag_cells)
    assert pg.state == PT.STATUS_WARN and v.lag_note in pg.state_tip
    for how, arg in (("clear", "x"), ("show_pending", "分析中…"), ("show_na", "測試的不適用"), ("show_failure", "ValueError: 壞了\n\nTraceback…")):
        getattr(pg, how)(arg)
        assert pg.lbl_base.text() == label and pg.view is None and pg.stack_result.currentIndex() == 0
        assert "Traceback" not in pg.placeholder_text
    assert pg.state == PT.STATUS_FAIL and pg.placeholder_text == "✗  分析失敗:ValueError: 壞了"
    pg.set_baseline(None)
    assert pg.lbl_base.text() == cmp_page.NO_BASELINE_TEXT
    pg.close()
    pg.deleteLater()
    pump(30)
