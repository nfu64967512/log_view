"""PID 摘要卡的繪圖(``ui/pid_card.py``)與它的繪圖原語(``ui/card_base.py``)的測試(Stage 10–11 設計 §2.3、§2.4、§4、§7.2;headless,不建任何 Qt 視窗)。

* **文字預算**:畫面文字(非空白字元,含刻度)≤ ``CARD_TEXT_BUDGET``(350)、大標 ≤ 30 字(Hero、log 124、合成 QuadPlane / 多旋翼、不支援的機型);
* **版面**:6 種圖面大小下文字不重疊、不超出圖面;小字不低於 ``FONT_FLOOR_PT``(1600×900 時 = 設計字級);沒有缺字警告;
* **每個數字都追得到**(設計 §4.3):畫出的每一段文字的數字只能來自它宣告的數字鍵(``num:`` / 檢查列 / 標題 / 下一步 / 範圍),標題、機型 chip、
  檔名逐字等於產物重建的值,其他文字一律不含數字;每個 ``TracedNumber`` 都能從產物重算;
* **沒有參數名稱或參數值**:把 yaw 產物的 ``params_used`` / ``cascade.inputs`` / 敏感度格換成哨兵值,卡片上看不到任何哨兵;
* **沒有播放游標**、沒有 ``rate`` 的 ``SeriesSink`` 也能畫(主圖斜線);
* **Hero 卡**:yaw 擺動 ζ≈0.18、4/4 窗、馬達輸出差 273 µs、延遲軌滿刻度 500 ms;**log 124 卡**:沒有擺動旗標、機型 chip 寫 hexa X;
* ``save_card_png`` 恰好 1600×900;兩個模組不匯入 Qt / ``ui.plots`` / ``ui.pid`` / ``ui.crash_card`` / ``core.crash`` / ``pid_advisor``。

真實 log 用 ``tests/real_logs.require``(釘選大小 / sha256);合成 log 不代表實機。依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import itertools
import math
import os
import re
import struct
import sys
import time
import warnings
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir("C:/Windows/Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.text import Text  # noqa: E402

from core import logio  # noqa: E402
from core import pid_summary as PS  # noqa: E402
from core import pid_types as PT  # noqa: E402
from pid_advisor import api  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_guard, audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402
from ui import card_base as CB  # noqa: E402
from ui import pid_card as PC  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CASES = ("hero", "l124", "synth_qp", "synth_cop", "unsupported")
SIZES = ((16.0, 9.0), (8.8, 4.95), (10.0, 5.6), (11.0, 6.19), (10.0, 8.0), (14.0, 6.0))
PARAM_NAME_RE = re.compile(r"\b(Q_A_|ATC_|Q_M_|MOT_|Q_P_|PSC_|INS_)\w*")
#: 數字鍵 → 文字的固定格式(與 tests/test_pid_summary.py 相同的登記;新增數字鍵要在這裡登記)
INT_KEYS = {"scope.n", "yaw.flagged", "yaw.total", "yaw.transient", "limit.n", "battery.n"}


# ================================================================ fixtures

def _products(log: DataFlashLog, sink) -> dict:
    """與 GUI 背景工作相同的呼叫(J1 的事件切段 ``seg`` 給 rate / balance / yaw 重用);rate 的 ``SeriesSink`` 給主圖。"""
    seg = api.run_segments(log).data
    return {"inventory": api.run_inventory(log).data, "segments": seg, "rate": api.run_rate(log, seg=seg, sink=sink).data,
            "balance": api.run_balance(log, seg=seg).data, "yaw": api.run_yaw(log, seg=seg).data}


def _case(key: str, products: dict, profile, t_base: float, sinks: dict, **kw) -> SimpleNamespace:
    return SimpleNamespace(key=key, products=products, profile=profile, t_base=t_base, sinks=sinks,
                           model=PS.build_summary(products, (), profile, t_base, **kw))


def _real_case(key: str, name: str) -> SimpleNamespace:
    """真實 log:``t_base`` 取自 GUI 的 ``logio.load_bin``(LogData.t_base);產物用同一份共用索引。索引不留在回傳值裡。"""
    ld = logio.load_bin(str(real_logs.require(key)))
    log = DataFlashLog.from_index(ld.index, ld.path)
    sink = api.SeriesSink()
    try:
        prods = _products(log, sink)
        prof = log.profile
    finally:
        log.close()
    return _case(name, prods, prof, float(ld.t_base), {"rate": sink})


@pytest.fixture(scope="module")
def hero():
    return _real_case("hero", "hero")


@pytest.fixture(scope="module")
def l124():
    return _real_case("124", "l124")


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    """合成 log:QuadPlane(``make_flight``)、多旋翼(``make_copter_flight``);不支援的機型(固定翼的 profile)只有盤點與事件切段、三個證據分析都是 N/A。"""
    d = tmp_path_factory.mktemp("pid_card")
    out = {}
    for name, path in (("synth_qp", dfsynth.make_flight(d / "qp.BIN")), ("synth_cop", dfsynth.make_copter_flight(d / "cop.BIN"))):
        sink = api.SeriesSink()
        with DataFlashLog(path) as log:
            out[name] = _case(name, _products(log, sink), log.profile, 1.5, {"rate": sink})
    qp = out["synth_qp"].products
    plane = SimpleNamespace(kind="plane", label="固定翼", supported=False, chip_text="固定翼 · ArduPlane 4.6.3", reason="固定翼:沒有多旋翼姿態控制器可調",
                            pid_msgs={}, mode_name=lambda n: f"MODE{int(n)}")
    na = {k: "固定翼:沒有多旋翼姿態控制器可調" for k in ("rate", "balance", "yaw")}
    out["unsupported"] = _case("unsupported", {k: qp[k] for k in ("inventory", "segments")}, plane, 1.5, {}, notes=na)
    return out


def _get(request, name: str) -> SimpleNamespace:
    if name in ("hero", "l124"):
        return request.getfixturevalue(name)
    return request.getfixturevalue("synth")[name]


# ================================================================ helpers

def render(model, sinks, size=(16.0, 9.0)):
    """畫一張卡(1600×900 = 16×9 in @ 100 dpi);回傳 (fig, info, 缺字警告)。"""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        fig = Figure(figsize=size, dpi=100)
        FigureCanvasAgg(fig)
        info = PC.render_card(model, fig, sinks=sinks)
        fig.canvas.draw()
    glyph = [str(x.message) for x in w if "Glyph" in str(x.message) or "missing from" in str(x.message)]
    return fig, info, glyph


def by_gid(fig) -> dict[str, list[Text]]:
    """gid → 畫出的文字(同 gid 可能多個,例:圖例);沒有 gid 的放在 '' 底下。"""
    out: dict[str, list[Text]] = {}
    for t in CB.drawn_texts(fig):
        out.setdefault(t.get_gid() or "", []).append(t)
    return out


def text_of(fig, gid: str) -> str:
    ts = by_gid(fig).get(gid, [])
    assert len(ts) == 1, (gid, [t.get_text() for t in ts])
    return ts[0].get_text()


def patch_gids(fig) -> set[str]:
    return {a.get_gid() for a in fig.findobj(lambda a: bool(getattr(a, "get_gid", lambda: None)()))}


def tick_ids(fig) -> set[int]:
    return {id(t) for ax in fig.axes for t in ax.get_xticklabels() + ax.get_yticklabels()}


def png_size(path) -> tuple[int, int]:
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", head[16:24])


def _overlaps(fig, min_frac=0.12):
    """(超出圖面的文字, 彼此重疊的文字對);抄自 ``tests/test_crash_card.py`` 的同名函式(文字清單改用 ``card_base.drawn_texts``)。"""
    r = fig.canvas.get_renderer()
    boxes = []
    for t in CB.drawn_texts(fig):
        bb = Text.get_window_extent(t, renderer=r)       # Annotation 只算文字本身(不含箭頭)
        if bb.width > 0 and bb.height > 0:
            boxes.append((t, bb))
    W, Hh = fig.bbox.width, fig.bbox.height
    outside = [t.get_text() for t, bb in boxes if bb.x0 < -1 or bb.y0 < -1 or bb.x1 > W + 1 or bb.y1 > Hh + 1]
    bad = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (ta, a), (tb, b) = boxes[i], boxes[j]
            w = min(a.x1, b.x1) - max(a.x0, b.x0)
            h = min(a.y1, b.y1) - max(a.y0, b.y0)
            if w > 0 and h > 0 and w * h > min_frac * min(a.width * a.height, b.width * b.height):
                bad.append((ta.get_text(), tb.get_text()))
    return outside, bad


def _fmt(key: str, v: float) -> str:
    if key in INT_KEYS:
        assert v == int(v), (key, v)
        return str(int(v))
    if key.endswith(".rmse") or key == "yaw.zeta":
        return f"{v:.2f}"
    if key.endswith(".lag") or key in ("rate.max_lag", "motor.spread", "landing.gap"):
        return f"{v:.0f}"
    raise AssertionError(f"沒有登記格式的數字鍵 {key!r}")


def _basename(p) -> str:
    return re.split(r"[\\/]", str(p))[-1] if p else ""


# ================================================================ 1. 文字預算 / 大標

@pytest.mark.parametrize("name", CASES)
def test_card_text_budget_and_headline(request, record_property, name):
    c = _get(request, name)
    t0 = time.perf_counter()
    fig, info, glyph = render(c.model, c.sinks)
    record_property("render_s", round(time.perf_counter() - t0, 3))
    n = CB.count_chars(fig)
    record_property("chars", n)
    head = text_of(fig, "headline")
    assert head == info["headline"] == c.model.headline
    assert len(head) <= PT.HEADLINE_MAX_CHARS == 30
    assert 100 < n <= PC.CARD_TEXT_BUDGET == 350, (name, n)
    assert not glyph, glyph[:2]
    assert info["verdict"] == c.model.verdict and info["checks"] == [k.key for k in c.model.checks[:6]]
    assert info["next_steps"] == list(c.model.next_steps) and info["pending"] == list(c.model.pending)


# ================================================================ 2. 版面:不重疊、字級下限、沒有缺字

@pytest.mark.parametrize("size", SIZES, ids=[f"{w:g}x{h:g}" for w, h in SIZES])
@pytest.mark.parametrize("name", CASES)
def test_card_text_does_not_overlap(request, name, size):
    c = _get(request, name)
    fig, info, glyph = render(c.model, c.sinks, size)
    outside, bad = _overlaps(fig)
    assert outside == [], (name, size, outside[:3])
    assert bad == [], (name, size, bad[:3])
    assert not glyph, (name, size, glyph[:2])
    small = [(t.get_text(), round(t.get_fontsize(), 2)) for t in CB.drawn_texts(fig)
             if t.get_gid() != "icon_glyph" and t.get_fontsize() < CB.FONT_FLOOR_PT - 1e-6]
    assert small == [], (name, size, small[:4])
    for ax in fig.axes:                                      # 沒有『範圍外的刻度』:它們不畫,文字物件卻還在圖上(會被算進預算、重疊檢查)
        if ax.axison:
            for ticks, lim in ((ax.get_xticks(), ax.get_xlim()), (ax.get_yticks(), ax.get_ylim())):
                lo, hi = sorted(lim)
                assert all(lo - 1e-9 * (hi - lo) <= v <= hi + 1e-9 * (hi - lo) for v in ticks), (name, size, list(ticks), lim)
    if size == (16.0, 9.0):                                  # 1600×900:字級 = 設計字級
        T = by_gid(fig)
        assert abs(T["headline"][0].get_fontsize() - PC.HEADLINE_PT) < 1e-6
        assert abs(T["footer"][0].get_fontsize() - 10.5) < 1e-6 and abs(T["source"][0].get_fontsize() - 10.5) < 1e-6
        assert all(abs(t.get_fontsize() - 12.5) < 1e-6 for g, ts in T.items() if g.startswith("next:") for t in ts)
        assert all(abs(t.get_fontsize() - 10.0) < 1e-6 for g, ts in T.items() if g.startswith("check:") and g.endswith(":note") for t in ts)
    else:                                                    # 非 16:9 / 縮小:卡片置中、等比
        x0, y0, w, h = info["rect"]
        assert 0.0 <= x0 and 0.0 <= y0 and x0 + w <= 1.0 + 1e-9 and y0 + h <= 1.0 + 1e-9
        fw, fh = size
        assert math.isclose(w * fw / (h * fh), 16.0 / 9.0, rel_tol=1e-9)


# ================================================================ 3. 每個數字都追得到(設計 §4.3)

@pytest.mark.parametrize("name", CASES)
def test_every_digit_on_the_card_is_traced(request, name):
    c = _get(request, name)
    m, P = c.model, c.products
    fig, info, _ = render(m, c.sinks)
    N = {n.key: n for n in m.numbers}
    checks = {k.key: k for k in m.checks}
    runs = PS.digit_runs

    def R(keys) -> set[str]:
        return {r for k in keys for r in runs(N[k].text)}

    ticks = tick_ids(fig)
    seen: set[str] = set()
    n_num = 0
    for t in CB.drawn_texts(fig):
        if id(t) in ticks:                                   # 刻度 = 主圖陣列的尺度,不算
            continue
        s, g = t.get_text(), t.get_gid() or ""
        D = set(runs(s))
        seen.add(g)
        if g.startswith("num:"):
            k = g[4:]
            assert k in N and N[k].text in s and D <= set(runs(N[k].text)), (g, s)
            n_num += 1
        elif g.startswith("check:") and g.endswith((":value", ":note")):
            ck = checks[g.split(":")[1]]
            assert D <= R(ck.numbers) | {r for x in ck.missing for r in runs(x)}, (g, s, ck.numbers)
        elif g == "headline":
            assert D <= R(m.headline_numbers), (s, m.headline_numbers)
        elif g.startswith("next:") and g[5:].isdigit():
            i = int(g[5:])
            assert D <= R(m.step_numbers[i] if m.step_numbers else ()), (s, m.step_numbers)
        elif g == "scope":
            if m.scope_span is None:
                assert D == set(), s
            else:
                assert D <= R([k for k in ("scope.n",) if k in N]) | set(runs(PS.span_text(*m.scope_span, m.t_base))), s
        elif g == "plot_title":
            p = m.plot
            assert s == p.title
            if p.note:
                assert s == PS.KIND_TEXT["rate"] and D == set()
            else:                                            # 從產物重建標題(軸名、視窗標籤、主圖那一段的時間)
                w = next(w for w in P["rate"]["windows"] if w["label"] == p.label)
                mid, half = (w["t0"] + w["t1"]) / 2.0, min(PS.PLOT_SPAN_S / 2.0, (w["t1"] - w["t0"]) / 2.0)
                assert s == f"{PS.AXIS_NAME[p.axis]} · {w['label']} · {PS.span_text(mid - half, mid + half, c.t_base)}"
        elif g == "chip:vehicle":
            assert s == m.vehicle == c.profile.chip_text
        elif g == "source":
            src = P.get("rate") or P.get("segments")
            assert s == m.source == _basename(src["file"])
        else:                                                # 其他文字(註記、圖例、車道、標題、頁尾、chip …)一律不含數字
            assert D == set(), (g, s)
    assert {"headline", "chip:vehicle", "chip:fw", "chip:verdict", "plot_title", "source", "footer"} <= seen, sorted(seen)
    if name != "unsupported":
        assert n_num >= 3 and "scope" in seen, (n_num, sorted(seen))
    for n in m.numbers:                                      # 每個 TracedNumber 都能從產物重算、文字是它的值的固定格式
        assert math.isclose(PS.traced_value(P, n), n.value, rel_tol=1e-9, abs_tol=0.0), n
        assert n.text == _fmt(n.key, n.value), n
    assert info["numbers"] == {n.key: n.text for n in m.numbers}


# ================================================================ 4. 沒有參數名稱或參數值

@pytest.mark.parametrize("name", ("hero", "l124"))
def test_card_never_shows_parameter_names_or_values(request, name):
    c = _get(request, name)
    fig, _, _ = render(c.model, c.sinks)
    texts = [t.get_text() for t in CB.drawn_texts(fig)]
    assert not [s for s in texts if PARAM_NAME_RE.search(s)], [s for s in texts if PARAM_NAME_RE.search(s)]
    prods = copy.deepcopy(c.products)
    sentinels: list[float] = []
    counter = itertools.count(1)

    def mark() -> float:
        v = 987650.0 + 11.0 * next(counter) + 0.123
        sentinels.append(v)
        return v

    y = prods["yaw"]
    for k in y["params_used"]:
        y["params_used"][k] = mark()
    for w in y["windows"]:
        cas = w.get("cascade") or {}
        for k in list(cas.get("inputs") or {}):
            if isinstance(cas["inputs"][k], (int, float)):
                cas["inputs"][k] = mark()
        for r in (cas.get("sensitivity") or {}).get("rows", []):
            for k in ("P", "K"):
                if k in r:
                    r[k] = mark()
    assert len(sentinels) > 10                                # 真的換掉了
    m = PS.build_summary(prods, (), c.profile, c.t_base)
    fig, _, _ = render(m, c.sinks)
    blob = "\n".join(t.get_text() for t in CB.drawn_texts(fig))
    for v in sentinels:
        for txt in (f"{v:.0f}", f"{v:.1f}", f"{v:.2f}", f"{v:.3f}", f"{v:g}"):
            assert txt not in blob, (name, txt)
    assert PARAM_NAME_RE.search(blob) is None


# ================================================================ 5. 沒有播放游標(繪圖這一半;``PidCardPlot`` / 摘要頁那一半在下面 B1 的段落)

def test_card_has_no_cursor_artist(hero):
    fig = Figure(figsize=(16, 9), dpi=100)
    FigureCanvasAgg(fig)
    PC.render_card(hero.model, fig, sinks=hero.sinks)
    info = PC.render_card(hero.model, fig, sinks=hero.sinks)        # 同一張圖重畫(GUI 改大小時):不會疊出第二份
    fig.canvas.draw()
    assert info["plot"] is not None and info["plot"]["n_points"] > 100
    assert [a for a in fig.findobj() if getattr(a, "get_animated", lambda: False)()] == []
    assert len(fig.axes) == 3                                # 整張卡 + 主圖 + 迷你事件條
    main = next(ax for ax in fig.axes if any(ln.get_gid() == "series:des" for ln in ax.lines))
    assert sorted(ln.get_gid() for ln in main.lines) == ["series:act", "series:des"]      # 沒有垂直游標線、沒有別的線
    assert [a.get_gid() for a in main.collections] == ["series:err"]
    src = (ROOT / "ui" / "pid_card.py").read_text(encoding="utf-8") + (ROOT / "ui" / "card_base.py").read_text(encoding="utf-8")
    for word in ("update_cursor", "set_animated", "axvline", "animated=True", "_animated("):
        assert word not in src, word


# ================================================================ 6. 沒有 rate 的序列也能畫

def test_card_renders_without_a_rate_sink(hero):
    m = hero.model
    empty = api.SeriesSink()
    far = api.SeriesSink()
    far.put(("rate", m.plot.label, m.plot.axis), {"t": [0.0, 0.1, 0.2], "des": [1.0, 2.0, 3.0], "act": [1.0, 2.0, 3.0]})   # 這個視窗以外的時間
    for sinks in ({}, None, {"rate": empty}, {"rate": far}, {"balance": hero.sinks["rate"]}):
        fig, info, glyph = render(m, sinks)
        assert info["hatched"] == {"plot": PC.NO_SERIES}, sinks
        assert text_of(fig, "plot:hatch") == PC.NO_SERIES and not glyph
        assert info["plot"]["n_points"] == 0 and info["plot"]["label"] == m.plot.label
        assert not [ln for ax in fig.axes for ln in ax.lines if (ln.get_gid() or "").startswith("series:")]
        assert CB.count_chars(fig) <= PC.CARD_TEXT_BUDGET and _overlaps(fig) == ([], [])
        assert text_of(fig, "plot_title") == m.plot.title         # 標題照常(出處在模型),只有圖是斜線
        assert "legend" not in by_gid(fig) and "plot_unit" not in by_gid(fig)       # 斜線佔位不畫圖例與單位
    # 模型本身沒有可畫的主圖(rate 失敗):標題是『追蹤』、斜線寫模型的固定字句
    mf = PS.build_summary(hero.products, (), hero.profile, hero.t_base, failed={"rate": "ValueError: x"})
    fig, info, _ = render(mf, hero.sinks)
    assert info["hatched"] == {"plot": "追蹤分析失敗"} and info["plot"] is None and text_of(fig, "plot_title") == "追蹤"
    assert text_of(fig, "headline") == "分析失敗:追蹤" and "icon:yaw_oscillation:warn" in patch_gids(fig)


# ================================================================ 7. Hero / log 124 卡

def test_hero_card_shows_yaw_ringing_and_motor_spread(hero):
    m = hero.model
    fig, info, glyph = render(m, hero.sinks)
    assert not glyph
    nums = info["numbers"]
    assert nums["yaw.zeta"] == "0.18" and (nums["yaw.flagged"], nums["yaw.total"]) == ("4", "4") and nums["motor.spread"] == "273"
    assert text_of(fig, "headline") == "Yaw 擺動:ζ≈0.18、4/4 窗單頻"
    assert text_of(fig, "check:yaw_oscillation:value") == "ζ≈0.18 · 4/4 窗"
    assert text_of(fig, "check:motor_spread:value") == "273 µs"
    assert text_of(fig, "chip:fw") == "韌體未查證" and text_of(fig, "chip:verdict") == "注意"
    assert text_of(fig, "scope") == "4 個分析視窗 · 0:01–4:21"
    g = patch_gids(fig)
    assert {"icon:yaw_oscillation:warn", "icon:motor_spread:minor", "icon:limit_air:check", "icon:battery_sag:dash", "icon:spectrum:dash"} <= g
    assert "vehicle_icon:quadplane" in g and "chip:verdict:icon:warn" in g
    assert not {x for x in g if x.startswith("icon:") and x.endswith((":square", ":cross"))}
    # 延遲軌的滿刻度 = rate.params.max_lag_s × 1000 = 500 ms;點的位置 = 延遲 / 500
    assert m.lag_max_ms == info["lag_max_ms"] == 500.0
    lines = {ln.get_gid(): ln for ln in fig.axes[0].lines if ln.get_gid()}
    patches = {p.get_gid(): p for p in fig.axes[0].patches if p.get_gid()}
    ax = {a.axis: a for a in m.axes}
    N = {n.key: n for n in m.numbers}
    for a in PT.AXES:
        assert list(lines[f"lag_track:{a}"].get_xdata()) == [PC.LAG_X0, PC.LAG_X1]
    for a in ("roll", "pitch"):
        x = patches[f"lag_dot:{a}"].center[0]
        assert math.isclose((x - PC.LAG_X0) / (PC.LAG_X1 - PC.LAG_X0), ax[a].lag_ms / 500.0, rel_tol=1e-9)
        assert text_of(fig, f"num:axis.{a}.lag") == f"{N[f'axis.{a}.lag'].text} ms" == f"{ax[a].lag_ms:.0f} ms"
    assert "lag_dot:yaw" not in patches and text_of(fig, "axis:yaw:lag") == "—" and text_of(fig, "axis:yaw:note") == "不可採信:在搜尋邊界"
    assert not [x for x in by_gid(fig) if x.endswith(":badge")]       # D2:Hero 沒有任何一軸觸發『※運動學』
    assert [text_of(fig, f"num:axis.{a}.rmse") for a in PT.AXES] == ["7.22", "7.21", "26.91"]
    # 主圖 = sink 的陣列(QLOITER #2 的 yaw,主圖那一段),不重算
    p = m.plot
    assert (info["plot"]["label"], info["plot"]["axis"]) == ("QLOITER #2", "yaw")
    arr = hero.sinks["rate"].get(("rate", p.label, p.axis))["arrays"]
    sel = (arr["t"] >= p.t0) & (arr["t"] <= p.t1)
    main = next(a_ for a_ in fig.axes if any(ln.get_gid() == "series:des" for ln in a_.lines))
    des = next(ln for ln in main.lines if ln.get_gid() == "series:des")
    assert info["plot"]["n_points"] == int(sel.sum()) and list(des.get_ydata()) == list(arr["des"][sel])
    assert list(des.get_xdata()) == list(arr["t"][sel] - hero.t_base)
    assert info["n_blocks"] == len(m.events) >= 7 and "key_window" in g
    assert [r["key"] for r in info["rows"]] == [k.key for k in m.checks] and all(r["evidence"] == k.evidence for r, k in zip(info["rows"], m.checks, strict=True))
    assert [text_of(fig, f"next:{i}") for i in range(3)] == ["查重心／馬達不對稱 273 µs", "開批次取樣記錄", "同條件再飛一次"]


def test_124_card_has_no_oscillation_flag_and_says_hexa_x(l124):
    m = l124.model
    fig, info, glyph = render(m, l124.sinks)
    assert not glyph
    rows = {k.key: k for k in m.checks}
    assert rows["yaw_oscillation"].status == "ok"
    g = patch_gids(fig)
    assert "icon:yaw_oscillation:check" in g and "icon:yaw_oscillation:warn" not in g
    assert text_of(fig, "check:yaw_oscillation:label") == "Yaw 擺動(初步)" and text_of(fig, "check:yaw_oscillation:value") == "0/2 窗"
    assert text_of(fig, "check:yaw_oscillation:note") == "1 窗單頻但有桿脈衝"
    head = text_of(fig, "headline")
    assert "擺動" not in head and head == "落地偵測缺失:落地段 6 s"
    assert "hexa X" in text_of(fig, "chip:vehicle") and "vehicle_icon:copter" in g
    assert {"icon:landing_gap:warn", "icon:battery_sag:warn", "icon:motor_spread:minor"} <= g
    assert (info["plot"]["label"], info["plot"]["axis"]) == ("LOITER", "roll") and info["plot"]["n_points"] > 100
    assert text_of(fig, "plot_title") == "Roll · LOITER · 7:49–8:09"
    assert text_of(fig, "axis:roll:note") == text_of(fig, "axis:yaw:note") == "期望太小，不估"


def test_long_texts_keep_the_layout(hero):
    """版面的邊界情況:N/A 列缺很多訊息 → 從尾端整個名稱拿掉(加『…』,不從名稱中間切,所以數字仍只來自缺的訊息名稱);主圖標題很長 → 圖例移到下一行。"""
    m = hero.model
    miss = ("ISBH", "ISBD", "IMU2", "GYR3", "ACC10", "VIBE", "XKF4", "NKF1", "BARO2", "MAG3")
    checks = tuple(dataclasses.replace(c, value="缺 " + "、".join(miss), missing=miss) if c.key == "spectrum" else c for c in m.checks)
    plot = dataclasses.replace(m.plot, title=m.plot.title + " · 很長的視窗標籤" * 2)
    m2 = dataclasses.replace(m, checks=checks, plot=plot)
    for size in ((16.0, 9.0), (8.8, 4.95)):
        fig, info, glyph = render(m2, hero.sinks, size)
        assert _overlaps(fig) == ([], []) and not glyph, size
        v = text_of(fig, "check:spectrum:value")
        assert v.startswith("缺 ISBH、") and v.endswith("…") and len(v) < len("缺 " + "、".join(miss)), v
        assert set(v[2:-1].split("、")) <= set(miss)              # 只拿掉整個名稱
        assert set(PS.digit_runs(v)) <= {r for x in miss for r in PS.digit_runs(x)}
        assert {round(t.get_position()[1]) for t in by_gid(fig)["legend"]} == {698}
        assert text_of(fig, "plot_title") == plot.title
    # 誇張的長標題:縮字(不低於字級下限)再從尾端截斷,不跑出中欄面板
    huge = dataclasses.replace(m, plot=dataclasses.replace(m.plot, title=m.plot.title + " · " + "很長的視窗標籤" * 6))
    for size in ((16.0, 9.0), (8.8, 4.95)):
        fig, info, glyph = render(huge, hero.sinks, size)
        assert _overlaps(fig) == ([], []) and not glyph, size
        t = by_gid(fig)["plot_title"][0]
        assert t.get_text().endswith("…") and huge.plot.title.startswith(t.get_text()[:-1]) and t.get_fontsize() >= CB.FONT_FLOOR_PT - 1e-6


# ================================================================ 8. PNG

def test_save_card_png_is_1600x900(hero, tmp_path, audit_guard):  # noqa: F811
    audit_guard.track_writes = True
    out = tmp_path / "nested" / "dir" / "pid_card.png"          # 上層目錄不存在:自己建立
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        t0 = time.perf_counter()
        got = PC.save_card_png(hero.model, str(out), sinks=hero.sinks)
        dt = time.perf_counter() - t0
    assert got == str(out) and out.is_file()
    assert png_size(out) == (1600, 900) and out.stat().st_size > 20000
    assert not [str(x.message) for x in w if "Glyph" in str(x.message) or "missing from" in str(x.message)]
    assert dt < 5.0, dt                                         # (設計目標 < 1 s;這裡只防退化成數秒)
    assert audit_guard.stray_writes([tmp_path]) == []           # 只寫了 tmp_path 底下
    small = PC.save_card_png(hero.model, str(tmp_path / "small.png"), sinks=hero.sinks, width_px=880, height_px=495)
    assert png_size(small) == (880, 495)


def test_save_card_png_writes_png_bytes_under_any_name(hero, tmp_path):
    """``save_card_png`` 寫死 ``format="png"``:沒有副檔名時 matplotlib 不再自己補 ``.png``(回傳的路徑就是磁碟上的檔),``.jpg`` / ``.svg`` 名稱也只寫 PNG 位元組。"""
    for name in ("noext", "x.jpg", "x.svg"):
        got = PC.save_card_png(hero.model, str(tmp_path / name), sinks=hero.sinks)
        assert got == str(tmp_path / name) and png_size(tmp_path / name) == (1600, 900), name
    assert sorted(os.listdir(tmp_path)) == ["noext", "x.jpg", "x.svg"]


# ================================================================ 9. 模組的匯入(headless)

def _imports(path: Path, pkg: str) -> set[str]:
    """所有匯入的模組全名(含函式內;相對匯入換成絕對名;``from a import b`` 記 ``a`` 與 ``a.b``)。"""
    out: set[str] = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level:
                up = pkg.split(".")
                base = ".".join(up[: len(up) - (n.level - 1)] + ([n.module] if n.module else []))
            out.add(base)
            out |= {f"{base}.{a.name}" for a in n.names}
    return out


def test_card_modules_import_no_qt_and_no_crash_card():
    from ui import crash_card as cc                           # (測試可以匯入失事卡來比對複製的原語;被測模組不行)
    from ui.pid.pages import events

    forbidden = ("PyQt6", "ui.plots", "ui.pid", "ui.crash_card", "ui.crash", "core.crash", "pid_advisor", "ui.tuning", "ui.main_window")
    allowed = {
        "ui/card_base.py": ("__future__", "math", "types", "matplotlib", "ui.theme"),
        "ui/pid_card.py": ("__future__", "collections.abc", "pathlib", "typing", "matplotlib", "numpy", "ui.theme", "ui.card_base", "core.pid_types",
                           "core.pid_summary"),
    }
    for rel, ok in allowed.items():
        f = ROOT / rel
        mods = _imports(f, "ui")
        bad = sorted(m for m in mods if any(m == x or m.startswith(x + ".") for x in forbidden))
        assert bad == [], (rel, bad)
        stray = sorted(m for m in mods if m != "ui" and not any(m == x or m.startswith(x + ".") for x in ok))      # 'ui' = ``from . import theme`` 的父套件
        assert stray == [], (rel, stray)
        src = f.read_text(encoding="utf-8")
        assert ps.violations(src) == [] and ps.qt_violations(src) == [], rel
        assert "crash_card" not in {n.id for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Name)}
    assert PC.LANE_COLOR.items() <= events.LANE_COLOR.items()
    # 複製的原語與失事卡的原版一致(常數、顏色、排版工具)
    for k in ("W", "H", "PX_PER_PT", "FONT_FLOOR_PT", "BODY_TOP", "BODY_BOT", "BG", "PANEL", "LINE", "INK", "INK2", "MUTED", "RED", "AMBER", "ORANGE",
              "GREEN", "TILE", "DARK_TXT"):
        assert getattr(CB, k) == getattr(cc, k), k
    assert CB.fonts() == cc._fonts() and CB.rc() == cc._rc()
    for s in ("Yaw 擺動:ζ≈0.18", "QuadPlane quad X · ArduPlane 4.6.3", ""):
        assert CB.tw(s, 11.5) == cc._tw(s, 11.5) and CB.clip(s, 8) == cc._clip(s, 8) and CB.wrap2(s) == cc._wrap2(s)
    items = [(10.0, 30.0), (40.0, 20.0), (60.0, 25.0)]
    assert CB.pack(items, 8.0, 0.0, 120.0) == cc._pack(items, 8.0, 0.0, 120.0)
    assert CB.spread([5.0, 6.0, 7.0, 90.0], 10.0, 0.0, 80.0) == cc._spread([5.0, 6.0, 7.0, 90.0], 10.0, 0.0, 80.0)
    assert (CB.num("1.5"), CB.num(float("nan")), CB.num(None)) == (cc._num("1.5"), cc._num(float("nan")), cc._num(None)) == (1.5, None, None)


# ================================================================ B1:CLI(``pid card``)與摘要頁 / 面板的測試(Stage 10 套件 B1 接在這一行之後)

# (B1 的段落要開 Qt 視窗:``ui.main_window`` 必須在 QApplication 建立之前匯入——它載入 QtWebEngine;上面的繪圖測試不建任何 Qt 物件)
import gc  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import weakref  # noqa: E402

import numpy as np  # noqa: E402
from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import cli  # noqa: E402
from core import sim_tuning  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from core.types import EV_ARM, EV_DISARM, KIND_NED, LogData, LogEvent, TrajSource  # noqa: E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402,F401  (QtWebEngine 必須在 QApplication 建立之前載入)
from ui.pid import panel as panel_mod  # noqa: E402
from ui.pid import worker  # noqa: E402
from ui.pid.pages.summary import SUMMARY_SIMULATED, PidCardPlot, SummaryPage  # noqa: E402
from ui.pid.panel import PidPanel  # noqa: E402
from ui.pid.session import EVIDENCE_KINDS, Evidence  # noqa: E402
from ui.pid.style import STATUS_DONE as STATUS_DONE_UI  # noqa: E402
from ui.plots import PlotWidget  # noqa: E402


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
    """合成 .bin(沒有位置訊息,``logio.load_bin`` 會拒絕)→ GUI 用的 LogData:共用索引 + ARM 事件 + 一條只提供 ``t_base`` 的假位置來源(同 test_pid_tab_ui)。"""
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
def synth_ld(tmp_path_factory):
    d = tmp_path_factory.mktemp("pid_card_gui")
    return {"qp": logdata_of(dfsynth.make_flight(d / "qp.BIN")), "cop": logdata_of(dfsynth.make_copter_flight(d / "cop.BIN"))}


@pytest.fixture(scope="module")
def sim_tables():
    """多旋翼模擬 p_high 的記憶體表格(沒有 .bin 位元組):只有引擎 A。"""
    return sim_tuning.make_tuning_sim("p_high", fast_log=True, pid_log=True)[0]


@pytest.fixture(scope="module")
def hero_ld():
    return logio.load_bin(str(real_logs.require("hero")))


@pytest.fixture(scope="module")
def ld124():
    return logio.load_bin(str(real_logs.require("124")))


@pytest.fixture
def make_panel(qapp):
    made: list[PidPanel] = []

    def make(show: bool = True, inner: str | None = "events") -> PidPanel:
        p = PidPanel()
        if inner == "events":
            p.tabs.setCurrentWidget(p.page_events)  # 舊行為:先切到事件頁(摘要頁顯示著會啟動證據分析)
        elif inner == "summary":
            p.tabs.setCurrentWidget(p.page_summary)  # 改版計畫 2:預設頁是看板;要看摘要卡的測試先切到摘要頁
        p.resize(1300, 800)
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
    """等三個證據分析都有結果(或失敗)、工作都停了、摘要卡重建完。"""
    assert wait_until(lambda: all(k in p._evidence or k in p._ev_failed for k in EVIDENCE_KINDS) and not any(j.active for j in p.job_ev.values()),
                      timeout_ms), {k: (j.started, j.active) for k, j in p.job_ev.items()}
    pump(150)
    p.page_summary.card.flush_draw()


# ---------------- CLI:pid card ----------------

@pytest.mark.parametrize("key", ("hero", "124"), ids=("hero", "l124"))
def test_cli_pid_card_writes_png(key, tmp_path, capsys, monkeypatch, record_property, audit_guard):  # noqa: F811
    """``python main.py --cli pid card <log> --png <檔>``:結束碼 0、恰好 1600×900、印『已寫出』;繪圖(分析之後)< 1 s;只寫在 ``--png`` 的目錄。"""
    log = real_logs.require(key)
    out = tmp_path / "card" / "c.png"
    times: list[float] = []
    real = PC.save_card_png

    def timed(*a, **k):
        t0 = time.perf_counter()
        r = real(*a, **k)
        times.append(time.perf_counter() - t0)
        return r

    monkeypatch.setattr(PC, "save_card_png", timed)
    audit_guard.protect(log)
    audit_guard.track_writes = True
    t0 = time.perf_counter()
    assert cli.main(["pid", "card", str(log), "--png", str(out)]) == 0
    record_property("cli_s", round(time.perf_counter() - t0, 2))
    assert png_size(out) == (1600, 900) and out.stat().st_size > 20000
    cap = capsys.readouterr()
    assert f"已寫出 {out}" in cap.out
    assert len(times) == 1
    record_property("draw_s", round(times[0], 3))
    assert times[0] < 1.0, f"繪圖 {times[0]:.2f} s(設計目標:分析之後 < 1 s)"
    assert audit_guard.stray_writes([tmp_path], probe_dirs=[tmp_path]) == []
    assert sorted(os.listdir(out.parent)) == ["c.png"]


def test_cli_and_gui_build_the_same_summary_model(make_panel, hero_ld):
    """CLI 的 ``_pid_card_model`` 與 GUI 摘要頁(預設頁顯示 → J1 → rate → balance / yaw)建出**同一個** ``SummaryModel``(D4:``t_base`` 都是 LogData 的)。"""
    p = make_panel(inner="summary")
    assert p.tabs.currentWidget() is p.page_summary
    run_j1(p, hero_ld)
    wait_chain(p)
    m_gui = p.summary_model()
    assert m_gui is not None and m_gui.pending == () and p.page_summary.model == m_gui
    m_cli, sink = cli._pid_card_model(str(real_logs.require("hero")))
    assert m_cli == m_gui
    assert m_cli.headline == "Yaw 擺動:ζ≈0.18、4/4 窗單頻" and m_cli.t_base == pytest.approx(hero_ld.t_base)
    assert sink.get(("rate", m_cli.plot.label, m_cli.plot.axis)) is not None
    assert p.header.chip_verdict is not None and p.header.chip_verdict.text() == "▲ 注意" and p.header.chip_verdict.toolTip() == m_gui.headline


def test_cli_pid_card_refuses_writing_next_to_the_raw_log(tmp_path, capsys, audit_guard):  # noqa: F811
    """``--png`` 的目錄不可以是 log 所在的目錄、不可以放著原始 DataFlash log(不看副檔名)——在載入任何東西之前就拒絕(結束碼 2),一個檔都不多。"""
    raw = tmp_path / "raw"
    raw.mkdir()
    log = dfsynth.make_flight(raw / "x.BIN")
    stash = tmp_path / "stash"
    stash.mkdir()
    (stash / "backup.dat").write_bytes(b"\xa3\x95\x80" + bytes(100))
    before = {d: sorted(os.listdir(d)) for d in (raw, stash)}
    audit_guard.protect(log)
    audit_guard.track_writes = True
    for png in (raw / "c.png", stash / "c.png"):
        assert cli.main(["pid", "card", str(log), "--png", str(png)]) == 2
        err = capsys.readouterr().err
        assert "輸出目錄" in err and "--png" in err, err
    assert {d: sorted(os.listdir(d)) for d in (raw, stash)} == before
    # --png 寫成目錄(結尾分隔符號 / 「\.」):Path 會去掉結尾分隔符號、.parent 變成上一層而通過目錄檢查,matplotlib 卻寫出 <目錄>\.png——一律拒絕
    for png in (str(raw) + os.sep, str(raw) + os.sep + ".", str(raw) + "/", str(stash) + os.sep, str(raw)):
        assert cli.main(["pid", "card", str(log), "--png", png]) == 2, png
        err = capsys.readouterr().err
        assert "--png" in err and "不是目錄" in err, (png, err)
        assert {d: sorted(os.listdir(d)) for d in (raw, stash)} == before, png
    # 目錄可以寫、log 讀不了(合成 log 沒有位置來源,``logio.logdata_from_index`` 拒絕):結束碼 2、可讀的訊息、目錄沒有被建立
    ok = tmp_path / "ok"
    assert cli.main(["pid", "card", str(log), "--png", str(ok / "c.png")]) == 2
    assert "無法讀取 log" in capsys.readouterr().err and not ok.exists()
    assert audit_guard.stray_writes([ok], probe_dirs=[tmp_path]) == []
    assert audit_guard.problems() == []
    assert {d: sorted(os.listdir(d)) for d in (raw, stash)} == before


def test_cli_pid_card_appends_the_png_suffix_and_prints_the_written_path(hero, tmp_path, capsys, monkeypatch, audit_guard):  # noqa: F811
    """``--png`` 不是 ``.png`` 結尾(不分大小寫)就補上 ``.png``(與 GUI 的 ``ensure_suffix("card_png", …)`` 同一條規則):``c`` → ``c.png``、
    ``d.jpg`` → ``d.jpg.png``(內容一律是 PNG)、``E.PNG`` 不變;印出的『已寫出』就是磁碟上的那個檔。分析換成 Hero 模組 fixture 的模型(只測路徑處理)。"""
    monkeypatch.setattr(cli, "_pid_card_analyze", lambda log_path, vehicle=None: (hero.model, hero.sinks["rate"], {}))
    log = real_logs.require("hero")
    out = tmp_path / "card"
    audit_guard.protect(log)
    audit_guard.track_writes = True
    for name, written in (("c", "c.png"), ("d.jpg", "d.jpg.png"), ("E.PNG", "E.PNG")):
        assert cli.main(["pid", "card", str(log), "--png", str(out / name)]) == 0, name
        cap = capsys.readouterr()
        assert f"已寫出 {out / written}" in cap.out, (name, cap.out)
        assert png_size(out / written) == (1600, 900), name
    assert sorted(os.listdir(out)) == ["E.PNG", "c.png", "d.jpg.png"]           # 沒有別的檔(c / d.jpg 本身都不存在)
    assert audit_guard.stray_writes([out], probe_dirs=[tmp_path]) == []


_TEXT_LOG = "FMT, 128, 89, FMT, BBnNZ, Type,Length,Name,Format,Columns\n"


def _fmt_msg(type_id: int, length: int, name: str, fmt: str, cols: str) -> bytes:
    """一筆 DataFlash FMT 訊息(同 ``tests/test_pid_shared_reader_safety.py``)。"""
    return bytes([0xA3, 0x95, 0x80]) + struct.pack("<BB4s16s64s", type_id, length, name.encode(), fmt.encode(), cols.encode())


def _mavlink_connection_recorder(monkeypatch) -> list:
    """把 ``mavutil.mavlink_connection`` 換成記錄器(被呼叫就記下參數並擲 ``RuntimeError``——不會真的建 socket 或執行檔案);回傳記錄。"""
    from pymavlink import mavutil

    calls: list = []

    def rec(*a, **k):
        calls.append(a)
        raise RuntimeError("測試攔截:mavutil.mavlink_connection")

    monkeypatch.setattr(mavutil, "mavlink_connection", rec)
    return calls


def test_cli_pid_card_refuses_a_non_dataflash_file_before_any_pymavlink_call(tmp_path, capsys, monkeypatch, hardware_blocked, audit_guard):  # noqa: F811
    """不是 DataFlash 的檔(CSV、``bin/`` 底下的文字檔、文字 .log)以**絕對路徑**給 ``pid card``:結束碼 2、『無法讀取 log:不是 DataFlash』,
    ``mavutil.mavlink_connection`` 0 次(以前 ``logio.load_bin`` 的後備會把它交給 ``mavlink_connection``:含 ``:`` 的 Windows 路徑走 ``mavudp`` 建 UDP socket、
    含 ``/bin/`` 的路徑走 ``mavchildexec`` 執行檔案)、沒有 socket / 子行程事件、什麼都沒寫(``--png`` 的目錄沒被建立)。"""
    calls = _mavlink_connection_recorder(monkeypatch)
    inp = tmp_path / "in"
    (inp / "bin").mkdir(parents=True)
    files = [inp / "flight.csv", inp / "bin" / "notes.txt", inp / "x.log"]
    files[0].write_text("t,roll,pitch\n0.0,1.0,2.0\n0.1,1.1,2.1\n", encoding="utf-8")
    files[1].write_text("not a log\n", encoding="utf-8")
    files[2].write_text(_TEXT_LOG, encoding="utf-8")
    out = tmp_path / "o"
    before = sorted(os.listdir(tmp_path)), sorted(os.listdir(inp))
    audit_guard.protect(*files)
    audit_guard.track_writes = True
    for f in files:
        path = str(f.resolve())
        assert os.path.isabs(path) and (":" in path or sys.platform != "win32"), path      # Windows 的絕對路徑含 ':'(以前的 mavudp 分支)
        assert cli.main(["pid", "card", path, "--png", str(out / "c.png")]) == 2, path
        err = capsys.readouterr().err
        assert "無法讀取 log" in err and "不是 DataFlash" in err, (path, err)
    assert calls == [] and hardware_blocked == []
    assert audit_guard.problems() == []
    assert audit_guard.stray_writes([], probe_dirs=[tmp_path]) == []                       # 只有 check_output_dir 的可寫入探測檔(隨即消失)
    assert not out.exists() and (sorted(os.listdir(tmp_path)), sorted(os.listdir(inp))) == before


def test_cli_pid_card_maps_every_open_failure_to_exit_2(tmp_path, capsys, monkeypatch, hardware_blocked, audit_guard):  # noqa: F811
    """二進位專用開檔(``LogIndex.open_dataflash``)的每一種失敗都是結束碼 2 +『無法讀取 log:…』,不是 traceback,也不走 ``mavlink_connection``:
    找不到檔(``FileNotFoundError``)、FMT 長度 0(``CorruptDataFlash``)、pymavlink 不支援的格式字元(pymavlink 的 ``Exception``),以及
    ``allow_fallback=False`` 原樣重新丟出的 ``_BinStore.from_reader`` 例外(``AttributeError`` / ``TypeError`` / ``KeyError`` / ``IndexError``)。"""
    from core import dflog as dflog_mod

    calls = _mavlink_connection_recorder(monkeypatch)
    inp = tmp_path / "in"
    inp.mkdir()
    fmtfmt = _fmt_msg(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")
    len0 = inp / "len0.BIN"
    len0.write_bytes(fmtfmt + _fmt_msg(129, 0, "ZZZ", "", "") + bytes([0xA3, 0x95, 129]) + bytes(10))
    fmt_x = inp / "fmt_x.BIN"
    fmt_x.write_bytes(fmtfmt + _fmt_msg(129, 3 + 8 + 1, "ZZZ", "QX", "TimeUS,Bad") + bytes([0xA3, 0x95, 129]) + struct.pack("<Qb", 1000, 5))
    good = dfsynth.make_flight(inp / "good.BIN")
    out = tmp_path / "o"
    audit_guard.protect(len0, fmt_x, good)
    audit_guard.track_writes = True

    def run(path) -> str:
        assert cli.main(["pid", "card", str(path), "--png", str(out / "c.png")]) == 2, path
        return capsys.readouterr().err

    for path, why in ((inp / "nope.BIN", "找不到 Log"), (len0, "長度為 0"), (fmt_x, "Unsupported format char")):
        err = run(path)
        assert "無法讀取 log" in err and why in err, (path, err)
    for exc in (AttributeError, TypeError, KeyError, IndexError):
        def boom(cls, *a, exc=exc, **k):
            raise exc("測試注入的索引失敗")
        monkeypatch.setattr(dflog_mod._BinStore, "from_reader", classmethod(boom))
        err = run(good)
        assert "無法讀取 log" in err and exc.__name__ in err and "測試注入的索引失敗" in err, (exc, err)
    assert calls == [] and hardware_blocked == []
    assert audit_guard.problems() == []
    assert audit_guard.stray_writes([], probe_dirs=[tmp_path]) == [] and not out.exists()


def test_cli_pid_routing_is_unchanged(capsys):
    """``pid card`` 之外的路由不變:``pid nope`` → 2、``pid --help`` 列出原本的子指令;``pid card --help`` 列出 ``--png``;少了 ``--png`` → 2。"""
    with pytest.raises(SystemExit) as e:
        cli.main(["pid", "nope"])
    assert e.value.code == 2
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        cli.main(["pid", "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    assert all(w in out for w in ("inventory", "yaw", "compare"))
    with pytest.raises(SystemExit) as e:
        cli.main(["pid", "card", "--help"])
    assert e.value.code == 0
    assert "--png" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        cli.main(["pid", "card", "x.bin"])
    assert e.value.code == 2
    tree = ast.parse((ROOT / "cli.py").read_text(encoding="utf-8"))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not [m for m in mods if (m or "").startswith(("PyQt6", "matplotlib"))]                     # 摘要圖經 ui.pid_card(純 matplotlib Agg,函式內匯入)
    top = {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names} | {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
    assert not [m for m in top if (m or "").startswith(("pid_advisor", "ui", "core.pid_summary"))]


# ---------------- 摘要頁 = 預設頁(D1) ----------------

def test_summary_is_the_default_page_and_triggers_rate_then_balance_yaw(make_panel, synth_ld, monkeypatch, tmp_path):
    """摘要頁是預設頁;顯示著 → J1 → **先** rate(此時 balance / yaw 不啟動),rate 結束才 balance / yaw;之後看追蹤 / 馬達 / Yaw 頁不重跑(同一組鍵)。"""
    gate = threading.Event()
    real = worker.run_evidence
    order: list[str] = []

    def slow(kind, info, seg, ctx, **kw):
        order.append(kind)
        if kind == "rate":
            gate.wait(10)
        return real(kind, info, seg, ctx, **kw)

    monkeypatch.setattr(worker, "run_evidence", slow)
    p = make_panel(inner=None)
    assert p.tabs.currentWidget() is p.page_board                                               # 改版計畫 2:看板是預設頁
    p.tabs.setCurrentWidget(p.page_summary)
    pump(40)
    assert p.page_summary.isVisible()
    run_j1(p, synth_ld["qp"])
    assert wait_until(lambda: p.job_ev["rate"].started == 1, 5000)
    pump(200)
    assert p.job_ev["balance"].started == 0 and p.job_ev["yaw"].started == 0                    # rate 先跑(第一張卡要它)
    assert p.page_summary.placeholder_text == panel_mod.MSG_PENDING_RATE and p.page_summary.model is None
    gate.set()
    wait_chain(p)
    assert [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 1, 1] and order[0] == "rate" and sorted(order) == ["balance", "rate", "yaw"]
    m = p.page_summary.model
    assert m is not None and p.summary_model() is m and not m.pending and p.page_summary.card.drawn >= 1
    assert p.page_summary.state == (STATUS_DONE_UI if m.verdict == "ok" else m.verdict) and p._glyphs[p.page_summary].state == p.page_summary.state
    assert p.header.chip_verdict is not None and p.header.chip_verdict.toolTip() == m.headline
    for page in (p.page_tracking, p.page_motors, p.page_yaw):
        p.tabs.setCurrentWidget(page)
        pump(100)
        assert page.data is not None or page.placeholder_text, page.kind
    assert [p.job_ev[k].started for k in EVIDENCE_KINDS] == [1, 1, 1]                           # 同一組鍵:不重跑
    assert set(p.products()) == {"inventory", "segments", "rate", "balance", "yaw"} and p.missing_kinds() == {}
    p.tabs.setCurrentWidget(p.page_summary)
    pump(80)
    out = tmp_path / "summary.png"
    assert p.export_png(str(out)) and png_size(out) == (1600, 900)                              # 目前頁 = 摘要卡:恰好 1600×900


def test_hidden_panel_with_summary_page_starts_nothing(make_panel, synth_ld):
    """分頁(外層)沒開:摘要頁是目前的內層頁也不啟動任何東西——J1、證據、參數工作都是 0。"""
    p = make_panel(show=False, inner=None)
    p.set_logdata(synth_ld["qp"])
    pump(200)
    assert p.activate() is False
    assert p.job_core.started == 0 and all(j.started == 0 for j in p.job_ev.values())
    assert p.job_logparams.started == 0 and p.job_paramfile.started == 0
    assert p.page_summary.placeholder_text == panel_mod.MSG_LAZY and p.summary_model() is None


def test_real_124_first_card_within_six_seconds(make_panel, ld124, record_property, capsys):
    """log 124:分頁顯示後 ≤ 6 s 出現第一張摘要卡(J1 的事件切段 + rate + 繪圖;載入 log 不算)。各階段的到達時間記錄下來。"""
    p = make_panel(show=False, inner="summary")
    p.set_logdata(ld124)
    pump(50)
    arrived: dict[str, float] = {}
    t0 = [0.0]
    p.job_core.partial.connect(lambda _g, _n, st, _payload: arrived.setdefault(st, time.perf_counter() - t0[0]))
    p.job_ev["rate"].done.connect(lambda *_a: arrived.setdefault("rate", time.perf_counter() - t0[0]))
    t0[0] = time.perf_counter()
    p.show()
    ok = wait_until(lambda: p.page_summary.card.drawn >= 1, 60000)
    dt = time.perf_counter() - t0[0]
    msg = f"log 124 第一張摘要卡 {dt:.2f} s;到達 " + ", ".join(f"{k} {v:.2f}s" for k, v in arrived.items())
    for k, v in arrived.items():
        record_property(f"arrive_{k}_s", round(v, 2))
    record_property("first_card_s", round(dt, 2))
    with capsys.disabled():
        print("\n" + msg)
    assert ok and dt < 6.0, msg
    m = p.summary_model()
    assert m is not None and "hexa X" in m.vehicle and m.plot.title == "Roll · LOITER · 7:49–8:09"
    wait_chain(p, 120000)


def test_simulated_session_lands_on_tuning_and_summary_explains_why(make_panel, sim_tables, synth_ld):
    """D1:模擬資料(記憶體表格,只有引擎 A)→ 內層頁切到『調參』,摘要頁寫原因(N/A);之後載入真的 log 而使用者沒動 → 回到摘要;
    使用者自己換到別頁(事件)之後再載入 → 留在使用者選的頁。"""
    p = make_panel(inner=None)
    run_j1(p, sim_tables)
    assert p.tabs.currentWidget() is p.tuning
    pump(120)
    assert p.page_summary.state == PT.STATUS_NA and SUMMARY_SIMULATED in p.page_summary.placeholder_text
    assert p.page_summary.state_tip == SUMMARY_SIMULATED and p._glyphs[p.page_summary].state == PT.STATUS_NA
    assert all(j.started == 0 for j in p.job_ev.values()) and p.summary_model() is None
    assert not p.header.btn_param.isEnabled() and "模擬資料" in p.header.btn_param.toolTip()
    run_j1(p, synth_ld["qp"])
    assert p.tabs.currentWidget() is p.page_board                                                # 剛才是被模擬資料硬切到『調參』:回到預設頁(改版計畫 2:看板)
    assert p.header.btn_param.isEnabled()
    run_j1(p, sim_tables)
    assert p.tabs.currentWidget() is p.tuning
    p.tabs.setCurrentWidget(p.page_events)                                                       # 使用者自己換頁
    run_j1(p, synth_ld["cop"])
    assert p.tabs.currentWidget() is p.page_events


def test_logdata_without_index_says_no_index_on_the_summary(make_panel):
    """只有位置來源的 LogData(``index`` 是 None):摘要頁寫『沒有 log 欄位』,不是模擬資料的原因;什麼都不啟動。"""
    p = make_panel(inner=None)
    ld = LogData(sources={"VISP": TrajSource("VISP", KIND_NED, np.array([1.0, 9.0]), ned=np.zeros((2, 3)))}, path="(只有位置)")
    p.set_logdata(ld)
    pump(150)
    assert p.session.index is None and p.job_core.started == 0
    assert p.page_summary.state == PT.STATUS_NA and panel_mod.NOTE_NO_INDEX in p.page_summary.placeholder_text
    assert SUMMARY_SIMULATED not in p.page_summary.placeholder_text and p.summary_model() is None


def test_summary_survives_failed_and_not_applicable_evidence(make_panel, synth_ld, sim_tables, capsys):
    """只有 note 的不適用結果與失敗的證據工作不會讓計時器槽丟例外;``products()`` 沒有 None;摘要卡不搬分析器的原文(『--t0/--t1』);
    模擬資料的 J1 不留下盤點產物。"""
    p = make_panel()
    run_j1(p, synth_ld["qp"])
    p._on_ev_done(p.job_ev["rate"].generation, "advisor-rate", Evidence("rate", note="沒有解鎖/起飛證據,請用 --t0/--t1 指定"))
    pump(150)
    prods = p.products()
    assert "rate" not in prods and {"inventory", "segments"} <= set(prods) and all(d is not None and isinstance(md, str) for d, md in prods.values())
    m = p.summary_model()
    assert m is not None and m.plot is not None and m.plot.note == "追蹤分析不適用" and set(m.pending) == {"balance", "yaw"}
    assert "--t0" not in json.dumps(dataclasses.asdict(m), ensure_ascii=False)
    assert p.missing_kinds()["rate"].startswith("不適用:") and p.missing_kinds()["yaw"] == "未執行"
    p._on_ev_failed(p.job_ev["yaw"].generation, "advisor-yaw", "ValueError: 壞了\n\nTraceback (most recent call last):\n  File x\n")
    pump(150)
    m = p.summary_model()
    assert m.verdict == PT.STATUS_FAIL and m.headline == "分析失敗:Yaw"
    assert p.missing_kinds()["yaw"] == "失敗:ValueError: 壞了" and all(v is not None for v in p.products().values())
    p.page_summary.card.flush_draw()                                                             # 藏著的卡片:延後的繪製做完也不丟例外
    assert p.page_summary.card.info.get("headline") == "分析失敗:Yaw"
    assert "Traceback" not in capsys.readouterr().err
    run_j1(p, sim_tables)
    pump(120)
    assert p._inventory is None and p.products() == {} and p.summary_model() is None


def test_summary_page_releases_the_old_logindex(make_panel, tmp_path):
    """D10:摘要頁(模型 + SeriesSink)、參數頁與面板的產物都不留舊的 ``PidSession`` / ``LogIndex``:換 log、``gc.collect()`` 之後舊索引的 weakref 是 None。"""
    p = make_panel(inner=None)
    ld_a = logdata_of(dfsynth.make_flight(tmp_path / "a.BIN"))
    ref = weakref.ref(ld_a.index)
    run_j1(p, ld_a)
    wait_chain(p)
    assert p.page_summary.model is not None and p.page_summary.card.drawn >= 1
    p.tabs.setCurrentWidget(p.page_params)
    assert wait_until(lambda: p._log_params is not None and not p.job_logparams.active, 30000)
    p.tabs.setCurrentWidget(p.page_summary)
    pump(60)
    del ld_a
    ld_b = logdata_of(dfsynth.make_copter_flight(tmp_path / "b.BIN"))
    p.set_logdata(ld_b)
    pump(150)
    for _ in range(3):
        gc.collect()
        pump(30)
    assert ref() is None, "換 log 之後舊 LogIndex 應該已經釋放"
    assert all(j.key is None or j.key[0] is p.session for j in (*p.job_ev.values(), p.job_logparams, p.job_paramfile))


def test_summary_page_has_no_cursor_and_a_click_opens_the_evidence(make_panel, synth_ld):
    """摘要卡沒有播放游標(``PidCardPlot`` 不覆寫 ``update_cursor``、沒有 animated artist;``set_time`` 什麼都不畫);
    點檢查清單的一列 → 切到那個分析的頁,有時間範圍就發出 ``seekRequested``(不發 ``windowRequested``)。"""
    assert PidCardPlot.update_cursor is PlotWidget.update_cursor and SummaryPage.set_time is not PlotWidget.set_time
    p = make_panel(inner="summary")
    run_j1(p, synth_ld["qp"])
    wait_chain(p)
    card = p.page_summary.card
    n = card.drawn
    p.set_time(synth_ld["qp"].t_base + 20.0)
    pump(60)
    assert card._anim == [] and card.drawn == n
    assert [a for a in card.fig.findobj() if getattr(a, "get_animated", lambda: False)()] == []
    rows = [r for r in card.info["rows"] if r["evidence"] is not None]
    assert rows
    pages = {"rate": p.page_tracking, "balance": p.page_motors, "yaw": p.page_yaw, "segments": p.page_events, "inventory": p.page_inventory}
    seeks: list[float] = []
    wins: list[tuple] = []
    p.seekRequested.connect(seeks.append)
    p.windowRequested.connect(lambda a, b: wins.append((a, b)))
    x0, y0, w, h = card.info["rect"]
    fw, fh = card.fig.bbox.width, card.fig.bbox.height
    for r in rows:
        p.tabs.setCurrentWidget(p.page_summary)
        pump(60)
        a, b, c, d = r["bbox"]
        px = (x0 + w * ((a + c) / 2.0) / CB.W) * fw
        py = (y0 + h * ((b + d) / 2.0) / CB.H) * fh
        assert card.row_at(px, py) is r
        n_seek = len(seeks)
        card._on_press(SimpleNamespace(button=1, x=px, y=py))
        pump(40)
        ref = r["evidence"]
        assert p.tabs.currentWidget() is pages[ref.product], r["key"]
        if ref.t0 is not None:
            assert seeks[n_seek:] == [pytest.approx(ref.t0)]
        else:
            assert len(seeks) == n_seek
    assert wins == []
    assert card.row_at(5.0, 5.0) is None
