"""「PID 調參」分頁的**匯出、報告頁、拖放與主視窗的存 PNG**(Stage 11;``ui/pid/panel.py`` 的 ``export`` / ``export_to`` / 拖放、
``ui/pid/pages/report.py``、``ui/pid/header.py`` 的匯出選單、``ui/main_window.py`` 的 ``on_export_png``)的測試(offscreen Qt,pytest;設計 §7.3)。

* **位元組 == CLI**:各分析的 JSON／Markdown 經 ``api.write_files`` 寫出,與 ``cli.main(["pid", <分析>, …, "--out", d])`` 逐位元相同(Hero:
  inventory / segments / rate / balance / yaw / params);
* **目標目錄**(D11):預設目錄在 ``export_root`` 底下(通過檢查才建);對話框之後**重新檢查**,五種匯出都拒絕寫在原始 log 旁邊(什麼都不寫);
  已存在的檔案先問(No → 不動、Yes → 覆寫);存檔名一律補上該類的副檔名(``x.param`` → ``x.param.md``,永遠沒有 .param 檔);還沒有結果的分析列在確認裡、
  合併報告寫『尚未包含』;選檔期間換了 log → 放棄;
* **報告頁**(D13):唯讀的純文字 = ``merged_report``(各分析 Markdown 串接),〔複製〕到剪貼簿;顯示出來啟動全部證據分析;
* **變更提案草案**(D14):.md,QuadPlane 沒勾選確認時數值隱藏、勾選後有數值與風險欄;Hero 永遠沒有 .param;
* **拖放**(D15):.param → 參數頁、.json → 比較頁、其他 → 訊息;沒有任何子元件收拖放;
* **主視窗的存 PNG**(D8):PID 分頁的摘要頁 → 恰好 1600×900、目標在原始 log 目錄 → 拒絕;失事分頁(只有 ``save_card_png``)→ 1600×900;
  只有 ``save_card_png`` 而且回 None 的分頁 → 錯誤對話框,不丟例外;
* **header**(D17):匯出項目依狀態啟用,停用一定說明缺什麼,沒有『尚未開放』;〔改判 ▾〕接到 ``set_vehicle_override``,不繞過草案閘門。

所有對話框(``QFileDialog`` / ``QMessageBox``)都換成假的(沒有 pytest-timeout,模態對話框會卡死)。寫入範圍用 ``audit_guard``(``track_writes``)檢查。
真實 log 用 ``tests/real_logs.require``;合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import json
import os
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtCore import QEventLoop, QMimeData, QPoint, QPointF, Qt, QTimer, QUrl  # noqa: E402
from PyQt6.QtGui import QDragEnterEvent, QDropEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox, QWidget  # noqa: E402

import cli  # noqa: E402
from core import logio, tuning  # noqa: E402
from core import pid_types as PT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.pid_summary import span_text  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import exporting  # noqa: E402
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402
from ui.pid.pages import report as report_page  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import EVIDENCE_KINDS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_RATE = ROOT / "tests" / "golden" / "hero" / "v1" / "rate" / "rate.json"
LOG_STEMS = ("inventory", "segments", "rate", "balance", "yaw")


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


def logdata_of(path: Path) -> LogData:
    """合成 .bin(沒有位置訊息,``logio.load_bin`` 會拒絕)→ GUI 用的 LogData:共用索引 + ARM 事件 + 一條只提供 ``t_base`` 的假位置來源。"""
    ix = LogIndex.open_dataflash(path)
    rate_t = ix.raw_table("RATE")["t"]
    arm = ix.raw_table("ARM")
    events = [LogEvent(float(t), EV_ARM if int(s) else EV_DISARM) for t, s in zip(arm["t"], arm["ArmState"], strict=True)] if arm is not None else []
    src = TrajSource("VISP", KIND_NED, np.array([float(rate_t[0]) - 2.0, float(rate_t[-1]) + 3.0]), ned=np.zeros((2, 3)))
    return LogData(sources={"VISP": src}, path=str(path), events=events, index=ix)


def png_size(path) -> tuple[int, int]:
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", head[16:24])


def listing(d: Path) -> list[str]:
    return sorted(os.listdir(d))


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    """合成 QuadPlane 放在自己的 ``raw`` 目錄(匯出不可以寫在這裡),另一份合成多旋翼。"""
    d = tmp_path_factory.mktemp("pid_export")
    (d / "raw").mkdir()
    (d / "raw2").mkdir()
    paths = {"qp": dfsynth.make_flight(d / "raw" / "qp.BIN"), "cop": dfsynth.make_copter_flight(d / "raw2" / "cop.BIN")}
    return {"paths": paths, "qp": logdata_of(paths["qp"]), "cop": logdata_of(paths["cop"])}


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture(scope="module")
def hero_report(hero_ld):
    """引擎 A 對整份 Hero 的報告(QuadPlane:``param_prefix == 'Q_A_'``;建議 ``Q_A_RAT_YAW_P`` 0.18 → 0.144)。"""
    return tuning.analyze(hero_ld, hero_ld.t_base, hero_ld.t_last)


@pytest.fixture
def make_panel(qapp, tmp_path):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = "events") -> PidPanel:
        p = PidPanel()
        p.export_root = tmp_path / "export_root"          # 預設目錄的建立不碰專案的 var/
        if inner == "events":
            p.tabs.setCurrentWidget(p.page_events)
        elif inner == "report":
            p.tabs.setCurrentWidget(p.page_report)
        elif inner == "summary":
            p.tabs.setCurrentWidget(p.page_summary)          # 改版計畫 2:預設頁是看板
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


def wait_chain(p: PidPanel, timeout_ms: int = 90000) -> None:
    """等三個證據分析都有結果(或失敗)、工作都停了、摘要卡 / 報告重建完。"""
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in EVIDENCE_KINDS) and not any(j.active for j in p.job_ev.values()),
                      timeout_ms), {k: (j.started, j.active) for k, j in p.job_ev.items()}
    pump(200)


class Dialogs:
    """假的對話框:``QFileDialog`` 回傳預先排好的路徑(或執行一個函式)、``QMessageBox`` 記錄並依序回答(預設 Yes)。"""

    def __init__(self, monkeypatch):
        self.paths: list = []
        self.replies: list = []
        self.calls: list[tuple[str, str, str]] = []
        self.save_args: list[tuple] = []
        mp = monkeypatch
        mp.setattr(QFileDialog, "getSaveFileName", self._save)
        mp.setattr(QFileDialog, "getExistingDirectory", self._dir)
        mp.setattr(QFileDialog, "getOpenFileName", self._save)
        for name in ("question", "warning", "critical", "information"):
            mp.setattr(QMessageBox, name, self._box(name))

    def _next(self):
        assert self.paths, "沒有排好的對話框回答"
        v = self.paths.pop(0)
        return str(v()) if callable(v) else str(v)

    def _save(self, *a, **k):
        self.save_args.append((a, k))
        return self._next(), ""

    def _dir(self, *a, **k):
        self.save_args.append((a, k))
        return self._next()

    def _box(self, name):
        def box(_parent, title, text, *a, **k):
            self.calls.append((name, str(title), str(text)))
            if name == "question":
                return self.replies.pop(0) if self.replies else QMessageBox.StandardButton.Yes
            return QMessageBox.StandardButton.Ok
        return box

    def of(self, name: str) -> list[tuple[str, str, str]]:
        return [c for c in self.calls if c[0] == name]


@pytest.fixture
def dialogs(monkeypatch):
    return Dialogs(monkeypatch)


# ================================================================ 1. 位元組 == CLI

def test_exported_json_md_bytes_equal_the_cli(make_panel, hero_ld, tmp_path, capsys, audit_guard):  # noqa: F811
    """Hero:摘要頁的鏈跑完、載入 hero.param 之後 ``export_to("products", out)``:每個 ``<stem>.json`` / ``<stem>.md`` 與 CLI 逐位元相同
    (inventory / segments / rate / balance / yaw / params);GUI 才有的 ``param_vs_log`` 也寫出;寫入都在宣告的目錄內。"""
    log = real_logs.require("hero")
    hero_param = real_logs.HERO_PARAM.path
    p = make_panel(inner=None)
    run_j1(p, hero_ld)
    wait_chain(p)
    n = p.job_paramfile.started
    assert p.load_param_file(str(hero_param))
    assert wait_until(lambda: p.job_paramfile.started > n and not p.job_paramfile.active, 30000)
    pump(100)
    prods = p.products()
    assert list(prods) == ["inventory", "segments", "rate", "balance", "yaw", "params", "param_vs_log"]
    out, cli_root = tmp_path / "gui", tmp_path / "cli"
    audit_guard.protect(log, hero_param)
    audit_guard.track_writes = True
    written = p.export_to("products", str(out))
    full = p.products(advice=True)                                                # 匯出另含 GUI 才有的判讀(advice,排第一)
    assert list(full) == ["advice", *prods] and full["advice"][1].startswith("## 判讀")
    assert written == [str(x) for x in exporting.planned_files("products", out, full)]
    assert json.loads((out / "advice.json").read_text(encoding="utf-8")) == full["advice"][0]
    assert (out / "advice.md").read_text(encoding="utf-8") == full["advice"][1]
    argv = {st: ["pid", st, str(log)] for st in LOG_STEMS}
    argv["params"] = ["pid", "params", str(hero_param)]
    for stem, a in argv.items():
        d = cli_root / stem
        assert cli.main([*a, "--out", str(d)]) == 0, stem
        for ext in (".json", ".md"):
            assert (out / f"{stem}{ext}").read_bytes() == (d / f"{stem}{ext}").read_bytes(), (stem, ext)
    assert (out / "param_vs_log.md").read_text(encoding="utf-8").startswith("# 參數檔與 log 內參數的差異(GUI)")
    capsys.readouterr()
    assert audit_guard.stray_writes([out, cli_root], probe_dirs=[tmp_path, cli_root, out]) == []
    assert not list(tmp_path.rglob("*.param"))
    audit_guard.clear()


# ================================================================ 2. 目標目錄、覆寫、副檔名、還沒有結果的分析

def test_dialog_target_is_rechecked_and_overwrite_is_confirmed(make_panel, synth, tmp_path, dialogs, audit_guard):  # noqa: F811
    """對話框回傳原始 log 的目錄 → 警告、什麼都不寫;預設目錄只建在 ``export_root`` 底下;已經存在的檔案先問:No → 檔案不動、Yes → 覆寫回分析器的內容。"""
    log = Path(synth["paths"]["qp"])
    raw_before = listing(log.parent)
    p = make_panel(inner=None)
    run_j1(p, synth["qp"])
    wait_chain(p)
    audit_guard.protect(log)
    audit_guard.track_writes = True
    dialogs.paths.append(log.parent)
    assert p.export("products") == []
    assert [c[1] for c in dialogs.of("warning")] == ["無法匯出"] and "原始資料所在目錄" in dialogs.of("warning")[0][2]
    assert listing(log.parent) == raw_before
    default = exporting.default_dir(str(log), root=p.export_root)
    assert default.is_dir() and str(default).startswith(str(p.export_root))                           # 預設目錄:通過檢查才建,而且在 export_root 底下
    assert dialogs.save_args[-1][0][2] == str(default)                                                # 對話框從預設目錄開始
    out = tmp_path / "out"
    dialogs.paths.append(out)
    written = p.export("products")
    assert [Path(x).name for x in written] == [f"{s}{e}" for s in ("advice", *LOG_STEMS) for e in (".json", ".md")]     # 判讀(GUI 才有)排第一
    assert dialogs.of("question") == []                                                               # 全部都有結果、目錄是空的:不問
    good = (out / "rate.json").read_bytes()
    (out / "rate.json").write_text("改過", encoding="utf-8")
    dialogs.paths.append(out)
    dialogs.replies.append(QMessageBox.StandardButton.No)
    assert p.export("products") == []
    q = dialogs.of("question")
    assert len(q) == 1 and "會被覆寫" in q[0][2] and str(out / "rate.json") in q[0][2]
    assert (out / "rate.json").read_text(encoding="utf-8") == "改過"
    dialogs.paths.append(out)
    dialogs.replies.append(QMessageBox.StandardButton.Yes)
    assert len(p.export("products")) == 12
    assert (out / "rate.json").read_bytes() == good
    assert listing(log.parent) == raw_before
    assert audit_guard.stray_writes([out, p.export_root], probe_dirs=[tmp_path, out]) == []
    assert audit_guard.problems() == []
    audit_guard.clear()


@pytest.mark.parametrize("kind", exporting.EXPORT_KINDS)
def test_every_export_kind_refuses_the_raw_log_directory(make_panel, synth, tmp_path, dialogs, audit_guard, kind):  # noqa: F811
    """五種匯出:對話框選在原始 log 的目錄 → 『無法匯出』,原始目錄沒有多任何檔案;所有寫入(預設目錄、可寫入探測)都在宣告的範圍內。"""
    log = Path(synth["paths"]["qp"])
    raw_before = listing(log.parent)
    p = make_panel(inner=None)
    run_j1(p, synth["qp"])
    wait_chain(p)
    assert p.summary_model() is not None
    audit_guard.protect(log)
    audit_guard.track_writes = True
    dialogs.paths.append(log.parent if kind == "products" else log.parent / "x.png")
    assert p.export(kind) == []
    assert [c[1] for c in dialogs.calls] == ["無法匯出"], dialogs.calls
    assert listing(log.parent) == raw_before
    with pytest.raises(ValueError):
        p.export_to(kind, str(log.parent if kind == "products" else log.parent / "y"))
    assert listing(log.parent) == raw_before
    assert audit_guard.stray_writes([p.export_root], probe_dirs=[tmp_path]) == []
    assert audit_guard.problems() == []
    audit_guard.clear()


def test_save_dialog_names_get_the_right_suffix(make_panel, synth, tmp_path, dialogs):
    """存檔名一律補上該類的副檔名:合併報告存成 ``x.param`` → ``x.param.md``;草案 ``y.param`` → ``y.param.md``;摘要圖 ``c`` → ``c.png``(恰好 1600×900);
    任何匯出都不會產生 .param 檔。"""
    p = make_panel(inner="summary")
    run_j1(p, synth["qp"])
    wait_chain(p)
    out = tmp_path / "out"
    out.mkdir()
    for kind, name, expect in (("report_md", "x.param", "x.param.md"), ("proposal_md", "y.param", "y.param.md"), ("card_png", "c", "c.png"),
                               ("page_png", "page.PNG", "page.PNG")):
        dialogs.paths.append(out / name)
        written = p.export(kind)
        assert written == [str(out / expect)], (kind, written)
    assert listing(out) == sorted(["x.param.md", "y.param.md", "c.png", "page.PNG"])
    assert png_size(out / "c.png") == (1600, 900) and png_size(out / "page.PNG") == (1600, 900)          # 目前頁 = 摘要頁:同一張卡
    assert not list(tmp_path.rglob("*.param"))
    assert (out / "x.param.md").read_text(encoding="utf-8") == p.report_text()
    assert dialogs.save_args[0][1].get("options") == QFileDialog.Option.DontConfirmOverwrite                 # 覆寫由我們自己在檢查之後確認


def test_export_lists_kinds_that_are_not_ready(make_panel, synth, tmp_path, dialogs, monkeypatch):
    """只有 J1 的產物時匯出各分析:匯出啟動證據分析的鏈(rate 先),確認對話框列出還沒有結果的追蹤 / 馬達 / Yaw;合併報告的開頭寫『尚未包含』。"""
    import threading
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel()                                                                   # 事件頁:J1 之後證據分析都沒有跑
    run_j1(p, synth["qp"])
    assert all(j.started == 0 for j in p.job_ev.values())
    out = tmp_path / "out"
    dialogs.paths.append(out)
    written = p.export("products")
    assert p.job_ev["rate"].started == 1 and p.job_ev["balance"].started == 0                          # 匯出啟動了鏈:rate 先
    q = dialogs.of("question")
    assert len(q) == 1 and "下列分析還沒有結果,不會包含:" in q[0][2]
    assert "追蹤(分析中)" in q[0][2] and "馬達(未執行)" in q[0][2] and "Yaw(未執行)" in q[0][2]
    assert [Path(x).name for x in written] == ["inventory.json", "inventory.md", "segments.json", "segments.md"]
    dialogs.paths.append(out / "report.md")
    assert p.export("report_md") == [str(out / "report.md")]
    text = (out / "report.md").read_text(encoding="utf-8")
    assert "- 尚未包含:追蹤(分析中)、馬達(未執行)、Yaw(未執行)" in text and "# 資料盤點" in text
    gate.set()
    wait_chain(p)
    assert p._chain_export is False and [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 1, 1]           # 匯出要求的鏈跑完就放下


def test_report_and_export_say_not_applicable_when_segments_are_not_applicable(make_panel, synth, tmp_path, dialogs):
    """事件切段不適用(改判成固定翼):追蹤 / 馬達 / Yaw 永遠不會跑——報告的『尚未包含』與匯出確認寫『不適用:<事件切段的原因>』(同證據頁),
    不寫『未執行』(那是『之後還會跑』);匯出要求的鏈立刻放下,什麼證據工作都不啟動。"""
    p = make_panel()
    p.set_vehicle_override("plane")
    run_j1(p, synth["qp"])
    pump(150)
    st = p._seg_stage
    assert st is not None and st.note and p._seg is None and "inventory" in p.products()
    mk = p.missing_kinds()
    assert mk["segments"].startswith("不適用:") and all(mk[k] == mk["segments"] for k in EVIDENCE_KINDS), mk
    text = p.report_text()
    assert "追蹤(不適用:" in text and "馬達(不適用:" in text and "Yaw(不適用:" in text and "(未執行)" not in text
    assert p.page_report.md == text                                                    # 報告頁是同一段
    out = tmp_path / "out"
    dialogs.paths.append(out)
    written = p.export("products")
    assert p._chain_export is False and all(j.started == 0 for j in p.job_ev.values())
    q = dialogs.of("question")
    assert len(q) == 1 and "下列分析還沒有結果,不會包含:" in q[0][2] and "追蹤(不適用:" in q[0][2] and "(未執行)" not in q[0][2]
    assert [Path(x).name for x in written][:2] == ["inventory.json", "inventory.md"]


def test_reanalyze_drops_a_pending_export_chain(make_panel, synth, tmp_path, dialogs, monkeypatch):
    """匯出要求所有證據分析(鏈)之後按〔重新分析〕:那次匯出已經結束,新的 J1 不再替它啟動藏著的證據分析(只看得到事件頁:rate 不重跑、balance / yaw 不啟動)。"""
    import threading
    gate = threading.Event()
    real = worker.run_evidence

    def slow(kind, info, seg, ctx, **kw):
        gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel()                                                                   # 事件頁:J1 之後證據分析都沒有跑
    run_j1(p, synth["qp"])
    dialogs.paths.append(tmp_path / "out")
    try:
        p.export("products")
        assert p._chain_export and p.job_ev["rate"].started == 1 and p.job_ev["rate"].active          # 匯出啟動了鏈,rate 還卡著
        n = p.job_core.started
        p.refresh()
        assert p._chain_export is False
        assert wait_until(lambda: p.job_core.started > n and not p.job_core.active, 30000)
        pump(150)
        assert p._seg is not None and [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 0, 0]
    finally:
        gate.set()
    assert wait_until(lambda: not any(j.is_alive() for j in p.job_ev.values()), 20000)
    pump(60)


def test_log_change_during_the_dialog_aborts(make_panel, synth, tmp_path, dialogs):
    """對話框開著時換了 log:什麼都不寫,狀態列說明要再匯出一次。"""
    p = make_panel()
    run_j1(p, synth["qp"])
    msgs: list[str] = []
    p.message.connect(msgs.append)
    out = tmp_path / "out"

    def swap():
        p.set_logdata(synth["cop"])
        return out

    dialogs.paths.append(swap)
    assert p.export("products") == []
    assert msgs[-1] == panel_mod.MSG_LOG_CHANGED and not out.exists()
    msgs.clear()
    dialogs.paths.append(lambda: (p.set_logdata(synth["qp"]), out / "p.md")[1])
    assert p.export("proposal_md") == [] and not out.exists()                          # (草案只要有 log:對話框真的開過)
    assert msgs == [panel_mod.MSG_LOG_CHANGED] and dialogs.paths == []


# ================================================================ 3. 報告頁、變更提案草案

def test_report_page_is_plain_text_concatenation_and_copy(make_panel, synth, qapp):
    """報告頁(D13):顯示出來就啟動全部證據分析;唯讀、等寬的純文字 = ``merged_report(products(), …)``(每一節是分析器的 Markdown,依固定順序);
    〔複製〕到剪貼簿的是同一段;頁面不渲染 Markdown(沒有 setMarkdown / QTextEdit)、文字框不收拖放。"""
    p = make_panel(inner="report")
    assert p.tabs.currentWidget() is p.page_report and p.page_report.placeholder_text == report_page.MSG_NO_LOG and p.page_report.state is None
    run_j1(p, synth["qp"])
    wait_chain(p)
    assert [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 1, 1]
    pg = p.page_report
    s = p.session
    expect = exporting.merged_report(p.products(advice=True), log_name=s.name, scope=p._scope_text(), notes=p._report_notes(), missing=p.report_missing())
    assert pg.md == expect == p.report_text() and pg.text.toPlainText() == expect
    assert pg.text.isReadOnly() and pg.state is not None and pg.placeholder_text == ""
    assert list(p.products(advice=True))[0] == "advice" and "\n## 判讀\n" in expect                 # 開頭是『判讀』一節(判讀全文只在報告頁)
    assert expect.index("\n## 判讀\n") < expect.index(p.products()["inventory"][1])
    pos = 0
    for stem, (_data, md) in p.products(advice=True).items():                          # 每一節依固定順序出現
        i = expect.find(md, pos)
        assert i > pos, stem
        pos = i + len(md)
    assert "尚未包含" not in expect and expect.startswith("# PID 調參顧問報告\n\n- log:`qp.BIN`\n- 範圍:")
    pg.btn_copy.click()
    assert QApplication.clipboard().text() == expect
    assert not pg.text.acceptDrops() and not pg.text.viewport().acceptDrops()
    tree = ast.parse((ROOT / "ui" / "pid" / "pages" / "report.py").read_text(encoding="utf-8"))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert "setMarkdown" not in names and "QTextEdit" not in names and "QPlainTextEdit" in names
    p.set_logdata(None)
    pump(200)
    assert pg.md == "" and pg.placeholder_text == report_page.MSG_NO_LOG and not pg.btn_copy.isEnabled()


def test_proposal_export_is_md_and_gated(make_panel, hero_ld, hero_report, tmp_path):
    """變更提案草案(D14):Hero(QuadPlane)沒勾選確認 → 數值隱藏的佔位列,沒有 0.144、沒有建議的參數名;勾選之後有數值與風險欄
    『引擎 A 啟發式、未經證據驗證(發現 @ 時間)』;閘門永遠不允許 .param,任何地方都沒有 .param 檔。"""
    p = make_panel()
    run_j1(p, hero_ld)
    p.set_report(hero_report, hero_ld.t_base)
    out = tmp_path / "out"
    assert not p.acknowledged
    hidden = Path(p.export_to("proposal_md", str(out / "hidden"))[0])
    assert hidden.name == "hidden.md"
    text = hidden.read_text(encoding="utf-8")
    names = {s.param for s in hero_report.suggestions() if s.param}
    assert "Q_A_RAT_YAW_P" in names
    assert "（數值隱藏：" in text and "0.144" not in text and not [n for n in names if n in text]
    assert "| 機體 | QuadPlane quad X · ArduPlane 4.6.3 |" in text
    fw_row = next(ln for ln in text.splitlines() if ln.startswith("| 韌體（完整版本＋hash） |"))
    assert "ArduPlane" in fw_row and fw_row.endswith("(未查證) |"), fw_row                      # 韌體只是標籤:未查證照實寫
    p.set_acknowledged(True)
    shown = Path(p.export_to("proposal_md", str(out / "shown.md"))[0]).read_text(encoding="utf-8")
    assert "`Q_A_RAT_YAW_P` | 0.18 | 0.144 |" in shown and f"{exporting.RISK_TEXT}(" in shown
    assert p.gate().allow_param_export is True and p.gate().show_values is True          # .param 由「調參」頁匯出,這裡的提案仍只有 .md
    assert sorted(os.listdir(out)) == ["hidden.md", "shown.md"] and not list(tmp_path.rglob("*.param"))


def test_proposal_baseline_range_is_engine_a_interval(make_panel, hero_ld, tmp_path):
    """變更提案草案的『基準資料』範圍 = §1 的數值**實際**算的區間:範圍選擇器選 ARM 1 → 引擎 A 只分析 ARM 1(``tuning.analyze(ld, t0, t1)``),
    基準資料寫『引擎 A 分析區間 0:00–2:00』;顧問的範圍(摘要卡:4 個分析視窗,含 ARM 2)只在後面另外標名,不當成這些數值的區間。"""
    p = make_panel(inner=None)                                                         # 摘要頁:鏈跑完,摘要卡的範圍是顧問的分析視窗
    run_j1(p, hero_ld)
    wait_chain(p)
    advisor = p._scope_text()
    assert p.summary_model() is not None and advisor == p.summary_model().scope and "分析視窗" in advisor
    arm1 = hero_ld.segments[0]
    rep = tuning.analyze(hero_ld, arm1.t0, arm1.t1)
    assert rep.param_prefix == "Q_A_" and (rep.t0, rep.t1) == (arm1.t0, arm1.t1)
    p.set_report(rep, hero_ld.t_base)
    p.set_acknowledged(True)
    text = Path(p.export_to("proposal_md", str(tmp_path / "out" / "arm1.md"))[0]).read_text(encoding="utf-8")
    row = next(ln for ln in text.splitlines() if ln.startswith("| 基準資料 |"))
    engine = f"引擎 A 分析區間 {span_text(rep.t0, rep.t1, hero_ld.t_base)}"
    assert engine == "引擎 A 分析區間 0:00–2:00"
    assert row.split("、範圍 ", 1)[1].startswith(f"{engine};顧問分析範圍 {advisor}"), row


# ================================================================ 4. 拖放

def _drop(p: PidPanel, *paths) -> tuple[bool, bool]:
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(x)) for x in paths])
    enter = QDragEnterEvent(QPoint(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    enter.setAccepted(False)
    p.dragEnterEvent(enter)
    drop = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    drop.setAccepted(False)
    p.dropEvent(drop)
    return enter.isAccepted(), drop.isAccepted()


def test_drop_param_json_and_others(make_panel, synth, tmp_path, dialogs):
    """拖放(D15):.param → 參數檔工作啟動、切到參數頁;.json(rate)→ 修改前基準、切到比較頁;.txt → 訊息,不處理;沒有本機路徑 → 不收。"""
    prm = tmp_path / "drop.param"
    prm.write_text("Q_A_RAT_RLL_P,0.10\n", encoding="utf-8")
    txt = tmp_path / "note.txt"
    txt.write_text("x", encoding="utf-8")
    p = make_panel()
    run_j1(p, synth["qp"])
    msgs: list[str] = []
    p.message.connect(msgs.append)
    assert p.acceptDrops()
    assert _drop(p, prm) == (True, True)
    assert p.job_paramfile.started == 1 and p.tabs.currentWidget() is p.page_params
    assert wait_until(lambda: not p.job_paramfile.active, 30000)
    pump(80)
    assert p._param_res is not None and Path(p._param_res.path) == prm
    assert _drop(p, GOLDEN_RATE) == (True, True)
    assert p.tabs.currentWidget() is p.page_compare and p.baseline is not None and p.baseline.origin == "file"
    assert Path(p.baseline.path) == GOLDEN_RATE
    n_msgs = len(msgs)
    assert _drop(p, txt) == (True, True)
    assert len(msgs) == n_msgs + 1 and msgs[-1].startswith("不支援的檔案:note.txt") and p.tabs.currentWidget() is p.page_compare
    mime = QMimeData()
    mime.setText("不是檔案")
    enter = QDragEnterEvent(QPoint(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    enter.setAccepted(True)
    p.dragEnterEvent(enter)
    assert not enter.isAccepted()
    assert dialogs.calls == []                                                          # (第一份基準:不必問要不要取代)


def test_no_child_widget_accepts_drops(make_panel, synth, dialogs):
    """面板收拖放,**沒有任何**子元件收(報告的文字框與它的 viewport、下拉、畫布…),Qt 才會把拖放交給面板;之後才建的子元件(比較結果、配對下拉)也一樣。"""
    p = make_panel(inner=None)
    run_j1(p, synth["qp"])
    wait_chain(p)
    p.tabs.setCurrentWidget(p.page_compare)
    pump(100)
    assert p.set_before()
    n = p.job_compare.started
    assert p.run_compare()
    assert wait_until(lambda: p.job_compare.started > n and not p.job_compare.active, 30000)
    pump(100)
    assert p.page_compare._pair_rows
    p.hide()
    p.show()                                                                           # 顯示時再掃一次(之後才建的子元件)
    pump(60)
    kids = p.findChildren(QWidget)
    assert len(kids) > 50 and p.acceptDrops()
    assert [type(w).__name__ for w in kids if w.acceptDrops()] == []


# ================================================================ 5. 主視窗的存 PNG、header

@pytest.fixture
def main_window(qapp):
    w = MainWindow()
    w.resize(1500, 980)
    w.show()
    pump(300)
    yield w
    w.p_pid.shutdown()
    w.close()
    pump(100)
    w.deleteLater()
    pump(60)


def test_main_window_png_on_pid_summary_and_crash_tabs(main_window, tmp_path, monkeypatch, audit_guard):  # noqa: F811
    """主視窗的『存 PNG』(D8):PID 分頁停在摘要頁 → 恰好 1600×900;目標在原始 log 的目錄 → 『無法存圖』,什麼都不寫;失事分頁(只有
    ``save_card_png``)→ 1600×900;只有 ``save_card_png`` 而且回 None 的分頁 → 『寫入失敗』對話框,不丟例外。"""
    w = main_window
    log = real_logs.require("124")
    calls: list[tuple[str, str]] = []
    for name in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda _p, title, text, *a, _n=name, **k: calls.append((_n, str(title), str(text))) or QMessageBox.StandardButton.Ok)
    target: list[Path] = []
    monkeypatch.setattr("ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(target[-1]), ""))
    w.set_logdata(logio.load_bin(str(log)))
    pump(200)
    w.p_pid.tabs.setCurrentWidget(w.p_pid.page_summary)
    w.tabs.setCurrentWidget(w.p_pid)
    assert wait_until(lambda: w.p_pid.summary_model() is not None and w.p_pid.page_summary.card.drawn >= 1, 90000)
    audit_guard.protect(log)
    audit_guard.track_writes = True
    target.append(tmp_path / "pid_summary.png")
    w.on_export_png()
    assert png_size(tmp_path / "pid_summary.png") == (1600, 900) and calls == []
    before = listing(log.parent)
    bad = log.parent / "__pid_png_should_not_exist.png"
    target.append(bad)
    try:
        w.on_export_png()
        assert not bad.exists()
    finally:
        if bad.exists():                                                                # (只有失敗時才會出現:這個測試自己寫的檔)
            bad.unlink()
    assert calls and calls[-1][:2] == ("warning", "無法存圖") and "原始資料所在目錄" in calls[-1][2]
    assert listing(log.parent) == before
    assert audit_guard.stray_writes([tmp_path], probe_dirs=[tmp_path]) == []
    audit_guard.clear()
    w.tabs.setCurrentWidget(w.p_crash)                                                   # 失事分頁:切過去才分析
    assert wait_until(lambda: w.p_crash._rep is not None, 180000), "失事分析逾時"
    target.append(tmp_path / "crash.png")
    calls.clear()
    w.on_export_png()
    assert calls == [] and png_size(tmp_path / "crash.png") == (1600, 900)

    class OnlyCard(QWidget):
        def save_card_png(self, path):
            return None

    fake = OnlyCard()
    monkeypatch.setattr(w.tabs, "currentWidget", lambda: fake)
    target.append(tmp_path / "none.png")
    w.on_export_png()                                                                  # 不丟例外
    assert calls and calls[-1][:2] == ("critical", "寫入失敗") and "沒有摘要圖" in calls[-1][2]
    assert not (tmp_path / "none.png").exists()
    fake.deleteLater()


def test_header_actions_enabled_by_state_and_never_say_soon(make_panel, synth, dialogs):
    """header(D17):沒有 log → 只有說明;J1 之後各分析 / 合併報告 / 草案可用、摘要圖停用並說明缺摘要卡、〔設為「修改前」〕停用並說明;
    摘要頁的鏈跑完 → 摘要圖與〔設為「修改前」〕可用;每個按鈕與項目都有 tooltip,沒有『尚未開放』或開發階段的字樣;選單發出對應的匯出種類。"""
    p = make_panel()
    h = p.header

    def tips():
        return [h.btn_param.toolTip(), h.btn_before.toolTip(), h.btn_export.toolTip(), h.btn_override.toolTip()] + [a.toolTip() for a in h.export_actions.values()]

    assert not any(a.isEnabled() for a in h.export_actions.values()) and not h.btn_before.isEnabled()
    run_j1(p, synth["qp"])
    pump(100)
    assert h.act_png.isEnabled() and h.act_products.isEnabled() and h.act_report_md.isEnabled() and h.act_proposal_md.isEnabled()
    assert not h.act_card_png.isEnabled() and h.act_card_png.toolTip().startswith(panel_mod.MSG_NO_CARD)
    assert not h.btn_before.isEnabled() and h.btn_before.toolTip()
    assert all(t and "尚未開放" not in t and "階段" not in t for t in tips()), tips()
    p.tabs.setCurrentWidget(p.page_summary)
    wait_chain(p)
    assert h.act_card_png.isEnabled() and h.btn_before.isEnabled() and p.page_compare.btn_before.isEnabled()
    assert all(t and "尚未開放" not in t and "階段" not in t for t in tips()), tips()
    asked: list[str] = []
    p.header.exportRequested.disconnect()
    p.header.exportRequested.connect(asked.append)
    for a in h.export_actions.values():
        a.trigger()
    assert asked == list(exporting.EXPORT_KINDS)


def test_override_menu_drives_set_vehicle_override_and_keeps_the_gate(make_panel, synth, monkeypatch):
    """〔改判 ▾〕→ ``set_vehicle_override``(重跑 J1);引擎 A 自己看出是 QuadPlane 時,改判成多旋翼仍要勾選確認、不允許 .param(``gate()`` 取比較嚴的)。"""
    p = make_panel()
    run_j1(p, synth["qp"])
    monkeypatch.setattr(p.tuning, "report", lambda: SimpleNamespace(param_prefix="Q_A_", flight_s=0.0, axes=(), findings=()))
    n = p.job_core.started
    p.header.override_actions["copter"].trigger()
    assert p.vehicle_override == "copter" and p.job_core.started == n + 1 and "多旋翼" in p.header.btn_override.text()
    assert wait_until(lambda: not p.job_core.active and p.profile_info is not None and p.profile_info.profile.kind == "copter", 30000)
    g = p.gate()
    assert g.show_values is False and g.allow_param_export is False and g.requires_ack
    p.header.override_actions[None].trigger()
    assert p.vehicle_override is None and p.header.btn_override.text() == "改判 ▾"
    assert wait_until(lambda: not p.job_core.active, 30000)
    assert PT.proposal_gate(SimpleNamespace(kind="copter"), False, False).show_values is True              # (只看機型會放行)


def test_page_png_goes_through_the_same_checks(make_panel, synth, tmp_path, dialogs):
    """『目前頁存成 PNG』走同一條匯出流程(預設目錄、檢查、確認):header 的項目發出 ``page_png``,寫出目前頁;原始 log 的目錄被拒絕。"""
    log = Path(synth["paths"]["qp"])
    p = make_panel()
    run_j1(p, synth["qp"])
    dialogs.paths.append(tmp_path / "events")
    p.header.act_png.trigger()
    pump(60)
    assert (tmp_path / "events.png").is_file() and (tmp_path / "events.png").stat().st_size > 2000
    assert dialogs.save_args[-1][0][2].endswith("pid_事件.png")
    dialogs.paths.append(log.parent / "events.png")
    p.header.act_png.trigger()
    pump(60)
    assert dialogs.of("warning") and "原始資料所在目錄" in dialogs.of("warning")[-1][2] and not (log.parent / "events.png").exists()
