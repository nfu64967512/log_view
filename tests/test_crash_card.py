"""失事摘要圖(ui/crash_card.py)驗證:python tests\\test_crash_card.py

(1) 4 個真實案例 headless 出圖(Figure + FigureCanvasAgg):124 失事(預設)、124 飛行 1(正常降落)、
    121(正常降落,但飛行中有 VIO 中斷 / EKF 失效保護 / 位置跳變等健康問題)、117(從未解鎖)
    —— PNG 1600×900、沒有例外、沒有缺字警告
(2) 文字預算:畫面文字(非空白字元,含刻度)≤ TEXT_BUDGET;大標 ≤ HEADLINE_MAX
(3) 關鍵元素:結論、第一名、信心、已排除 ✓(排除信心「中」另標)、未解鎖、不適用用 —(不是 ✓)
(4) 原因 / 後果分開:後果事件與後果段訊號線是灰色、原因階段有色;切點 = engine.consequence_boundary
(5) 畫面數字 = 報告數字(占比、關鍵數字磚、撞擊 g、判定延遲、已排除的數字也在排除依據原文裡、健康觀察)
(6) 下一步可追溯到 rep.recommendations;ACTIONS 的片段仍在 hypotheses.py 的建議原文裡
(7) 版面:文字彼此不重疊、不超出圖面;非 16:9 / 沒有 logdata / 沒有報告 / 證據不足 / 結束型態不明 都能畫;
    左欄下緣與中 / 右欄對齊;UI 小視窗時小字有字級下限;說明箭頭指在虛線(飛控要求)上
(8) CLI `crash --png`;UI「摘要圖」是失事分析的第一個(預設)分頁(此時不重複顯示一行結論)、存 PNG、
    改大小重畫(offscreen Qt)

設 CRASH_CARD_PNG_DIR 環境變數時,4 張 PNG 另存到該資料夾(人工檢查用)。
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import io
import os
import re
import struct
import sys
import tempfile
import time
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import crashkit  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from core.crash import engine as E  # noqa: E402
from core.crash import hypotheses as H  # noqa: E402
from core.crash import report as R  # noqa: E402
from ui import crash_card as cc  # noqa: E402
from ui import theme  # noqa: E402

CASES = {  # key → (log, interval_index, 預期 kind)
    "crash124": ("00000124", None, "failure"),
    "flight1_124": ("00000124", 0, "normal"),
    "normal121": ("00000121", None, "normal"),
    "unarmed117": ("00000117", None, "unarmed"),
}
_REP: dict = {}
_TMP = tempfile.mkdtemp(prefix="crash_card_")


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def case(key):
    """(rep, logdata);同一行程只分析一次(121 的 .BIN 約 1 GB)。"""
    if key not in _REP:
        name, idx, _ = CASES[key]
        ctx = crashkit.load_ctx(name)
        _REP[key] = (E.analyze_ctx(ctx, path=crashkit.real_path(name), interval_index=idx), ctx.ld)
    return _REP[key]


def render(rep, ld, size=(16.0, 9.0)):
    """畫一張卡(1600×900 = 16×9 in @ 100 dpi);回傳 (fig, info, 缺字警告)。"""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        fig = Figure(figsize=size, dpi=100)
        FigureCanvasAgg(fig)
        info = cc.render_card(rep, ld, fig)
        fig.canvas.draw()
    glyph = [str(x.message) for x in w if "Glyph" in str(x.message) or "missing from" in str(x.message)]
    return fig, info, glyph


def texts(fig) -> dict:
    """gid → 文字;沒有 gid 的放在 None 底下(list)。"""
    out: dict = {None: []}
    for t in cc.drawn_texts(fig):
        g = t.get_gid()
        if g:
            out[g] = t
        else:
            out[None].append(t)
    return out


def all_text(fig) -> str:
    return "\n".join(t.get_text() for t in cc.drawn_texts(fig))


def gids(fig, prefix) -> list:
    return [a.get_gid() for a in fig.findobj(lambda a: (a.get_gid() or "").startswith(prefix))]


def png_size(path) -> tuple[int, int]:
    with open(path, "rb") as f:
        head = f.read(24)
    check(head[:8] == b"\x89PNG\r\n\x1a\n", f"{path} 不是 PNG")
    return struct.unpack(">II", head[16:24])


def same_color(a, b) -> bool:
    from matplotlib.colors import to_rgba
    return all(abs(x - y) < 1e-3 for x, y in zip(to_rgba(a)[:3], to_rgba(b)[:3]))


# =============================================================== (1) 出圖 / (2) 文字預算

def test_render_four_cases_png():
    """4 個案例存 PNG:1600×900、沒有例外、沒有缺字;種類符合預期。"""
    out_dir = os.environ.get("CRASH_CARD_PNG_DIR") or _TMP
    os.makedirs(out_dir, exist_ok=True)
    for key, (_, _, kind) in CASES.items():
        rep, ld = case(key)
        check(cc.card_kind(rep) == kind, f"{key}: kind={cc.card_kind(rep)}(預期 {kind})")
        path = os.path.join(out_dir, f"{key}.png")
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cc.save_card_png(rep, ld, path)
        glyph = [str(x.message) for x in w if "Glyph" in str(x.message) or "missing from" in str(x.message)]
        check(not glyph, f"{key}: 缺字 {glyph[:2]}")
        check(os.path.getsize(path) > 20000, f"{key}: PNG 太小")
        check(png_size(path) == (1600, 900), f"{key}: PNG 大小 {png_size(path)}")
        print(f"  {key}: {kind} → {path}")


def test_text_budget():
    """畫面文字量:大標 ≤ HEADLINE_MAX 字;全部文字(含刻度)≤ TEXT_BUDGET[kind](只算非空白字元)。"""
    for key in CASES:
        rep, ld = case(key)
        fig, info, glyph = render(rep, ld)
        check(not glyph, f"{key}: 缺字 {glyph[:2]}")
        n = cc.count_chars(fig)
        head = texts(fig)["headline"].get_text()
        check(head == info["headline"] == cc.headline(rep), f"{key}: 大標不一致")
        check(len(head) <= cc.HEADLINE_MAX, f"{key}: 大標 {len(head)} 字")
        check(n <= cc.TEXT_BUDGET[info["kind"]], f"{key}: 文字 {n} 字 > 預算 {cc.TEXT_BUDGET[info['kind']]}")
        print(f"  {key}: 大標「{head}」{len(head)} 字;畫面文字 {n} / {cc.TEXT_BUDGET[info['kind']]}")


# =============================================================== (3) 關鍵元素

def test_crash124_key_elements():
    """124:結論 = 原因 → 型態、最可能原因 + 信心、第一名 / 貢獻因素、7 項已排除 ✓(馬達 / 電源標「中信心」)。"""
    rep, ld = case("crash124")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    top = rep.top()
    check(top.id == "H_LAND_TIPOVER" and top.confidence == "高", "前提:124 第一名觸地翻覆、信心高")
    check(T["headline"].get_text() == "觸地後未判定落地 → 地面翻覆", T["headline"].get_text())
    check(T["stamp"].get_text() == f"最可能原因 · 信心{top.confidence}", T["stamp"].get_text())
    check("已找出主因" not in all_text(fig), "不得宣稱「已找出主因」(分數不是機率)")
    check(T["status:H_LAND_TIPOVER"].get_text() == "最可能", "第一名標「最可能」")
    check(T["status:H_NAV_FAILURE"].get_text() == "貢獻", "導航漂移標「貢獻」")
    check(T["conf:H_NAV_FAILURE"].get_text() == rep.hypothesis("H_NAV_FAILURE").confidence, "貢獻因素信心")
    check("share_note" in T and "非機率" in T["share_note"].get_text(), "占比旁註明「非機率」")
    out = [h for h in rep.hypotheses if h.status == "ruled_out"]
    check(len(out) == 7, f"前提:已排除 7 項,實得 {len(out)}")
    check(T["ruled_out_title"].get_text() == f"已排除 {len(out)} 項", T["ruled_out_title"].get_text())
    for h in out:
        check(f"ruled_out:{h.id}" in T, f"已排除清單缺 {h.id}")
        conf = h.rule_out_conf or "高"
        check(gids(fig, f"check:{h.id}:{conf}"), f"{h.id} 沒有 ✓ 圖示(排除信心 {conf})")
        check((f"roc:{h.id}" in T) == (conf != "高"), f"{h.id}:排除信心 {conf} 的標示不對")
    check({h.id for h in out if h.rule_out_conf == "中"} == {"H_MOTOR_THRUST", "H_POWER"},
          "前提:馬達 / 電源的排除信心被封頂為中(無 ESC 遙測 / 電流計無效)")
    check(T["roc:H_MOTOR_THRUST"].get_text() == "中信心", "馬達:中信心標示")
    check(not gids(fig, "na:"), "124 沒有不適用的假說,不該畫 —")
    check(T["footer"].get_text().startswith("門檻以 1 次真實失事校準"), "頁尾限制說明")
    for w in ("無 ESC 遙測", "無測距儀", "電流計無效"):
        check(w in T["footer"].get_text(), f"頁尾缺「{w}」")
    # 「非機率」只說一次(右欄占比旁),頁尾不重複
    check("非機率" not in T["footer"].get_text() and all_text(fig).count("非機率") == 1, "「非機率」重複出現")
    print(f"  大標「{T['headline'].get_text()}」、{T['stamp'].get_text()}、已排除 {len(out)} 項(中信心 2 項)")


def test_unarmed117_not_applicable_is_not_check():
    """117:未解鎖;9 個領域都是 —(不適用 ≠ 正常),整張卡沒有任何 ✓;USB 供電 0.08 V。"""
    rep, ld = case("unarmed117")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    check(T["headline"].get_text().startswith("未解鎖"), T["headline"].get_text())
    check(len(rep.na_domains) == 9, f"前提:9 個不適用領域,實得 {len(rep.na_domains)}")
    check(len(gids(fig, "na_domain:")) == len(rep.na_domains), "每個領域一個 — 圖示")
    check(sum(1 for t in T[None] if t.get_text() == "不適用") == len(rep.na_domains), "每個領域都寫「不適用」")
    check("不適用 ≠ 正常" in all_text(fig), "註明不適用 ≠ 正常")
    check(not gids(fig, "check:") and not gids(fig, "ruled_out:"), "未解鎖的卡不得出現 ✓")
    check(T["stat:arms"].get_text() == "0 次", T["stat:arms"].get_text())
    check(T["stat:ground"].get_text() == f"{len(rep.ground_events)} 筆", "地面事件數")
    check(T["stat:volt"].get_text() == "0.08 V", T["stat:volt"].get_text())
    check("最可能" not in all_text(fig) and "失事原因" not in all_text(fig).replace("不是失事原因", ""),
          "未解鎖不談失事原因")
    # 沒有偵測器判斷過:門檻校準 / 非機率 的說明不適用(頁尾不出現)
    check("門檻以" not in all_text(fig) and "非機率" not in all_text(fig), f"未解鎖頁尾:{all_text(fig)[-80:]}")
    print(f"  {T['headline'].get_text()};{len(rep.na_domains)} 個 —;0 次解鎖、{len(rep.ground_events)} 筆地面事件、0.08 V")


# =============================================================== (4) 原因 / 後果分開

def test_crash124_causes_vs_consequences():
    """後果(失控 / 撞擊 / 判定)的標籤與訊號線是灰的;原因階段(觸地)有色;切點 = consequence_boundary。"""
    rep, ld = case("crash124")
    fig, info, _ = render(rep, ld)
    a = rep.anchors
    cb = E.consequence_boundary(a)
    check(abs(cb - a.t_loss) < 1e-9, "前提:124 的後果邊界 = t_loss")
    ev = {e["key"]: e for e in info["events"] if e["key"] != "impact"}
    impacts = [e for e in info["events"] if e["key"] == "impact"]
    check(set(ev) == {"touch", "loss", "detect"} and len(impacts) == 2, f"事件:{[e['key'] for e in info['events']]}")
    for e in info["events"]:
        check(e["tag"] == E.tag_time(e["t"], a), f"{e['key']}:標籤要用 engine.tag_time")
    check(ev["touch"]["tag"] == "precursor" and same_color(ev["touch"]["color"], theme.S_WARN), "觸地 = 先兆(琥珀)")
    for e in [ev["loss"], ev["detect"]] + impacts:
        check(e["tag"] == "consequence", f"{e['s']} 應為後果")
        check(same_color(e["color"], cc.INK2), f"{e['s']}:後果標籤要灰色,實得 {e['color']}")
    T = texts(fig)
    check(T["phase:consequence"].get_text() == "後果 · 非原因", "色帶標「後果 · 非原因」")
    lines = {ln.get_gid(): ln for ax in fig.axes for ln in ax.lines if ln.get_gid()}
    ref = a.t_touch
    cause, cons = lines["line:actual:cause"], lines["line:actual:consequence"]
    check(same_color(cause.get_color(), theme.C_REF), "原因段機身傾角 = 藍")
    check(same_color(cons.get_color(), cc.GREY_LINE), "後果段機身傾角 = 灰")
    check(abs(max(cause.get_xdata()) - (cb - ref)) < 0.05, "原因段止於後果邊界")
    check(abs(min(cons.get_xdata()) - (cb - ref)) < 0.05, "後果段始於後果邊界")
    check(same_color(lines["line:demand:consequence"].get_color(), cc.GREY_DASH), "後果段的飛控要求線 = 灰")
    for s in info["tiles"]:
        check(s["tag"] in cc.CAUSE_TAGS, f"關鍵數字磚只放原因證據,{s['det']} 是 {s['tag']}")
    print(f"  邊界 {cb - ref:+.2f} s(觸地 = 0);後果事件 {1 + len(impacts) + 1} 個皆灰,觸地為先兆")


def test_crash124_callout_points_at_demand_line():
    """「飛控自行要求傾斜」的箭頭指在虛線(飛控要求)上、機身傾角還接近 0° 的地方 —— 不是藍線穿過虛線的那一點;
    說明框前有虛線圖例;「機身傾角」標籤在圖框內(不掛進刻度欄)。"""
    import numpy as np
    from matplotlib.text import Annotation
    rep, ld = case("crash124")
    fig, info, _ = render(rep, ld)
    r = fig.canvas.get_renderer()
    lines = {ln.get_gid(): ln for ax in fig.axes for ln in ax.lines if ln.get_gid()}
    dem, act = lines["line:demand:cause"], lines["line:actual:cause"]
    ax = act.axes
    ann = next(a for a in fig.findobj(Annotation) if a.get_gid() == "callout")
    x, y = ann.xy
    check(abs(np.interp(x, dem.get_xdata(), dem.get_ydata()) - y) < 0.5, f"箭頭不在虛線上:{x:+.2f} s, {y:.1f}°")
    tilt = float(np.interp(x, act.get_xdata(), act.get_ydata()))
    check(tilt < 0.25 * y and y - tilt >= 10.0, f"箭頭處機身傾角 {tilt:.1f}° 不夠接近 0°(要求 {y:.1f}°)")
    p_dem = ax.transData.transform((x, y))
    p_act = ax.transData.transform((x, tilt))
    check(p_dem[1] - p_act[1] >= 15, f"箭頭離藍線只有 {p_dem[1] - p_act[1]:.0f} px")
    lean = _f(rep, "lean_without_pilot", lambda f: f.status == "HIT")
    check(ann.get_text() == f"飛控自行要求傾斜 {lean.values['lean_peak']:.0f}°", "說明框仍用 lean_peak")
    key = lines["callout_key"]
    check(key.get_linestyle() == dem.get_linestyle() and same_color(key.get_color(), dem.get_color()),
          "說明框前的圖例 = 虛線樣式")
    lab = texts(fig)["lab:actual"]
    check(lab.get_window_extent(r).x0 >= ax.get_window_extent(r).x0 - 0.5,
          f"「機身傾角」超出圖框左緣:{lab.get_window_extent(r).x0:.0f} < {ax.get_window_extent(r).x0:.0f}")
    print(f"  箭頭 {x:+.2f} s:要求 {y:.1f}°、機身 {tilt:.1f}°(相距 {p_dem[1] - p_act[1]:.0f} px);標籤在圖框內")


# =============================================================== (5) 數字 = 報告

def _f(rep, det, pred=lambda f: True):
    fs = [f for f in rep.findings if f.id == det and pred(f)]
    check(fs, f"報告沒有 {det}")
    return fs[0]


def test_crash124_numbers_match_report():
    rep, ld = case("crash124")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    a = rep.anchors
    for h in rep.hypotheses:
        if h.status in ("ranked", "contributing"):
            check(T[f"share:{h.id}"].get_text() == f"{h.share * 100:.0f}%", f"{h.id} 占比")
            check(T[f"conf:{h.id}"].get_text() == h.confidence, f"{h.id} 信心")
    tn = _f(rep, "touchdown_not_recognised", lambda f: f.status == "HIT")
    lean = _f(rep, "lean_without_pilot", lambda f: f.status == "HIT")
    check(T["kpi:touchdown_not_recognised"].get_text() == f"{tn.values['no_ev_s']:.1f} s" == "6.9 s", "未判定落地秒數")
    check(T["kpi:lean_without_pilot"].get_text() == f"{lean.values['lean_peak']:.0f}°" == "25°", "要求傾角")
    check("門檻 8°" in all_text(fig) and "正常 ≤ 2 s" in all_text(fig), "關鍵數字的門檻")
    hard = [im for im in a.impacts if im.get("cls") == "hard_impact"]
    shown = sorted(e["s"] for e in info["events"] if e["key"] == "impact")
    check(shown == sorted(f"撞擊 {im['peak'] / 9.80665:.1f} g" for im in hard) == ["撞擊 6.0 g", "撞擊 9.0 g"], shown)
    det = next(e["s"] for e in info["events"] if e["key"] == "detect")
    check(det == f"判定墜機 晚 {a.t_detect - a.t_impact_peak:.1f} s" == "判定墜機 晚 2.6 s", det)
    touch = next(e["s"] for e in info["events"] if e["key"] == "touch")
    check(touch == f"觸地 {tn.values['peak_ms2'] / 9.80665:.1f} g" == "觸地 2.9 g", touch)
    check(T["callout"].get_text() == f"飛控自行要求傾斜 {lean.values['lean_peak']:.0f}°", T["callout"].get_text())
    # 已排除:每項的數字都要出現在該假說的排除依據原文裡(數字只取報告、不另算)
    expect = {"H_MOTOR_THRUST": "PWM 餘裕 389 µs", "H_POWER": "最低 3.73 V/cell", "H_VIBRATION_IMU": "振動 p95 9.6(<15)",
              "H_COMPASS_YAW": "EKF 航向差 0.3°", "H_CONTROL_PILOT": "預警後 1.9 s 才動桿",
              "H_FAILSAFE_ACTION": "飛行中 0 次", "H_EXTERNAL_IMPACT": "撞擊前誤差 40°"}
    for hid, s in expect.items():
        got = T[f"ruled_num:{hid}"].get_text()
        check(got == s, f"{hid}:{got}(預期 {s})")
        basis = " ".join(rep.hypothesis(hid).ruled_out_basis)
        for num in re.findall(r"\d+(?:\.\d+)?", got):
            check(num in basis, f"{hid}:畫面數字 {num} 不在排除依據原文裡")
    pilot = _f(rep, "pilot_input_context")
    check(f"{pilot.values['delay_s']:.1f}" == "1.9", "飛手反應延遲 = delay_s")
    print("  占比 / 信心 / 6.9 s / 25° / 2.9 g / 6.0 g / 9.0 g / 晚 2.6 s / 7 個排除數字 皆與報告一致")


def test_normal121_health_tiles():
    """121:正常降落但有健康觀察 —— 數量一致(標頭 = 磚 = HIT+SOFT,CLEAR 另計)、數字 = 報告、編號依時間。"""
    rep, ld = case("normal121")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    check(T["headline"].get_text() == "正常降落，沒有失事", T["headline"].get_text())
    check("最可能" not in all_text(fig) and "下一步" not in all_text(fig), "正常降落不排原因、沒有下一步")
    tiles, n_clear = info["tiles"], info["n_clear"]
    groups = {}
    for o in rep.observations:
        groups.setdefault(o["id"], []).append(o["status"])
    n_hit = sum(1 for v in groups.values() if "HIT" in v)
    n_soft = sum(1 for v in groups.values() if "HIT" not in v and "SOFT" in v)
    check(len(tiles) == n_hit + n_soft == 7 and n_clear == 1, f"磚 {len(tiles)}、CLEAR {n_clear}")
    check(T["count:hit"].get_text() == f"{n_hit} 項需注意" and T["count:soft"].get_text() == f"{n_soft} 項提醒",
          "標頭計數 = 磚數")
    check(T["n_clear"].get_text() == f"另 {n_clear} 項正常", T["n_clear"].get_text())
    for i, tl in enumerate(tiles, 1):
        check(tl["n"] == i and T[f"tile_n:{i}"].get_text() == str(i), "磚編號")
    timed = [tl for tl in tiles if tl.get("t") is not None]
    check([tl["t"] for tl in timed] == sorted(tl["t"] for tl in timed), "有時間的磚依時間排列")
    xs = [T[f"badge:{tl['n']}"].get_position()[0] for tl in timed]
    check(xs == sorted(xs), f"圖上編號由左到右 = 1..n:{xs}")
    tile = {tl["id"]: tl for tl in tiles}
    # VIO:最長的一段是「沒有恢復」的 124 s → 大數字就是它;已恢復的最長 17.5 s 放副標(標題不能寫「最長」卻比副標短)
    vio = [f for f in rep.findings if f.id == "vio_dropout" and f.status in ("HIT", "SOFT")]
    bounded = [f.values["event"]["dur"] for f in vio if not f.values["event"].get("permanent")]
    perm = [f.values["event"] for f in vio if f.values["event"].get("permanent")]
    check(len(perm) == 1 and perm[0]["dur"] > max(bounded), "前提:121 末段 124 s 未恢復,比任何已恢復的中斷長")
    check(T["tile:vio_dropout"].get_text() == f"{perm[0]['dur']:.0f} s" == "124 s", T["tile:vio_dropout"].get_text())
    check(T["tile_title:vio_dropout"].get_text() == "VIO 中斷未恢復", T["tile_title:vio_dropout"].get_text())
    check(tile["vio_dropout"]["sub"] == f"另 {len(bounded)} 次已恢復 · 最長 {max(bounded):.1f} s"
          == "另 4 次已恢復 · 最長 17.5 s", tile["vio_dropout"]["sub"])
    check(abs(tile["vio_dropout"]["t"] - perm[0]["t_onset"]) < 1e-6, "VIO 磚的時間 = 未恢復那一段的起點")
    for tl in tiles:                                      # 通則:標題寫「最長」時,副標裡不能有更長的秒數
        if "最長" in tl["title"]:
            big = float(re.findall(r"[\d.]+", tl["big"])[0])
            check(all(float(s) <= big for s in re.findall(r"([\d.]+) s", tl["sub"])), f"{tl['title']}:{tl['sub']}")
    sw = _f(rep, "source_switch_position_jump")
    check(T["tile:source_switch_position_jump"].get_text() == f"{sw.values['max_jump_m']:.1f} m" == "7.7 m", "位置跳變")
    mi = _f(rep, "motor_thrust_imbalance", lambda f: f.status == "HIT")
    check(T["tile:motor_thrust_imbalance"].get_text() == f"{mi.values['peak_ratio']:.2f}×", "推力失衡峰值比")
    fs = _f(rep, "inflight_failsafe_or_mode_change", lambda f: f.status == "HIT")
    tr = fs.values["triggers"][0]
    check(T["tile:inflight_failsafe_or_mode_change"].get_text() == f"→ {tr['mode_to']}" == "→ LAND", "失效保護 → LAND")
    # 失效保護磚的副標講的是 LAND 這個模式(維持 2.2 s 就被飛手切 ALT_HOLD),不是 ERR 的 10.4 s
    ch = sorted(fs.values["mode_changes"], key=lambda c: c["t"])
    i = next(k for k, c in enumerate(ch) if c["to"] == "LAND" and c["reason"] == "EKF_FAILSAFE")
    land_s, nxt = ch[i + 1]["t"] - ch[i]["t"], ch[i + 1]
    check(nxt["cls"] == "pilot" and nxt["to"] == "ALT_HOLD", "前提:LAND 之後飛手切 ALT_HOLD")
    sub = tile["inflight_failsafe_or_mode_change"]["sub"]
    check(sub == f"{land_s:.1f} s 後飛手切 ALT_HOLD" == "2.2 s 後飛手切 ALT_HOLD", f"失效保護副標:{sub}")
    check(f"{tr['duration']:.1f}" not in sub and "持續" not in sub, f"副標不能把 ERR 持續 {tr['duration']} s 寫成模式時間")
    check(sub in all_text(fig), "失效保護副標畫在圖上")
    # 模式色帶:每一段有顏色的模式都有名字(LAND 2.2 s、ALT_HOLD 21 s 太窄 → 寫在色帶上方)
    segs = gids(fig, "mode_seg:")
    named = {g.split(":", 1)[1] for g in gids(fig, "mode_in:") + gids(fig, "mode_lab:")}
    check({g.split(":", 1)[1] for g in segs} == named == {"LOITER", "LAND", "ALT_HOLD"}, f"模式色帶 {segs} 名稱 {named}")
    check(T["mode_lab:LAND"].get_text() == "LAND" and T["mode_lab:ALT_HOLD"].get_text() == "ALT_HOLD", "窄段模式名")
    check(same_color(T["mode_lab:LAND"].get_color(), theme.mode_color("LAND")), "模式名顏色 = 色帶顏色")
    run = max(_f(rep, "ekf_aiding_timeout").values["runs"], key=lambda r: r["dur"])
    check(T["tile:ekf_aiding_timeout"].get_text() == f"{run['dur']:.1f} s" == "10.4 s", "EKF 無位置輔助")
    pa = _f(rep, "power_failsafe_config_audit")
    check(T["tile:power_failsafe_config_audit"].get_text() == f"{len(pa.values['issues'])} 項", "電池保護參數")
    check(gids(fig, "span:vio") and gids(fig, "span:ekf"), "整趟飛行圖有 VIO 中斷 / EKF 無位置色帶")
    check("需注意(先檢查)" in all_text(fig), "需注意 = 先檢查")
    print(f"  {n_hit} 需注意 + {n_soft} 提醒 = {len(tiles)} 磚(另 {n_clear} 正常);編號依時間;數字皆與報告一致")


def test_flight1_124_normal_landing():
    rep, ld = case("flight1_124")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    check(rep.verdict == "no_failure" and rep.end_type == "normal_landing", "前提:飛行 1 正常降落")
    check(T["headline"].get_text() == "正常降落，沒有失事", T["headline"].get_text())
    check(T["stamp"].get_text() == "無失事", T["stamp"].get_text())
    check({t["id"] for t in info["tiles"]} == {"power_failsafe_config_audit", "source_switch_position_jump"},
          f"磚:{[t['id'] for t in info['tiles']]}")
    sw = _f(rep, "source_switch_position_jump")
    check(T["tile:source_switch_position_jump"].get_text() == f"{sw.values['max_jump_m']:.1f} m", "位置跳變")
    iv = rep.interval
    d = iv["t1"] - iv["t0"]
    check(T["stat:armed"].get_text() == f"{int(d // 60)}:{int(d % 60):02d}", "解鎖時間")
    check("最可能" not in all_text(fig) and "後果" not in all_text(fig), "正常降落不談原因 / 後果")
    print(f"  {T['headline'].get_text()};{len(info['tiles'])} 磚;解鎖 {T['stat:armed'].get_text()}")


# =============================================================== (6) 下一步可追溯

def test_actions_traceable_to_recommendations():
    for hid, items in cc.ACTIONS.items():
        check(hid in H.HYP_BY_ID, f"ACTIONS 有不存在的假說 {hid}")
        for short, key in items:
            check(key in H.HYP_BY_ID[hid].advice_zh, f"{hid}:「{key}」已不在建議原文裡(請同步 ACTIONS)")
            check(len(short) <= 20, f"{hid}:縮寫「{short}」太長")
    rep, ld = case("crash124")
    acts = cc.action_items(rep)
    check(1 <= len(acts) <= cc.ACTIONS_MAX, f"124 下一步 {len(acts)} 項")
    for short, _col, rec in acts:
        check(rec in rep.recommendations, f"「{short}」的來源不在 rep.recommendations")
        keys = [k for items in cc.ACTIONS.values() for s, k in items if s == short]
        check(any(k in rec for k in keys) or short.rstrip("…") in rec, f"「{short}」對不到建議原文")
    fig, info, _ = render(rep, ld)
    T = texts(fig)
    check([T[f"action:{i}"].get_text() for i in range(len(acts))] == [a[0] for a in acts], "畫面上的下一步")
    check(acts[0][0] == "降落最後階段改用 LAND" and same_color(acts[0][1], theme.S_CRIT), "第一項來自第一名(紅)")
    check(any(same_color(c, theme.S_WARN) for _, c, _ in acts), "貢獻因素的建議(琥珀)")
    # 證據不足:只用報告的「補資料、勿當結論」建議
    r = copy.deepcopy(rep)
    r.verdict = "insufficient"
    for h in r.hypotheses:
        if h.score > 0:
            h.status = "candidate"
    r.recommendations = R.build_recommendations(r)
    ins = cc.action_items(r)
    check([a[0] for a in ins] == [s for s, _ in cc.ACTIONS_INSUFFICIENT], f"證據不足的下一步:{ins}")
    check(all(k in r.recommendations[0] for _, k in cc.ACTIONS_INSUFFICIENT), "證據不足建議原文")
    # 正常 / 未解鎖:報告沒有建議 → 沒有下一步
    for key in ("flight1_124", "normal121", "unarmed117"):
        check(cc.action_items(case(key)[0]) == [], f"{key} 不該有下一步")
    # 建議改字(縮寫表對不上)→ 用原文第一句,不編造
    r2 = copy.deepcopy(rep)
    r2.recommendations = ["改用新的降落程序並重新校正;其他說明"] + r2.recommendations[1:]
    r2.top().advice_zh = r2.recommendations[0]
    first = cc.action_items(r2)[0][0]
    check(first == "改用新的降落程序並重新校正", f"原文第一句備援:{first}")
    print(f"  124:{[a[0] for a in acts]};證據不足:{[a[0] for a in ins]};ACTIONS 片段皆在建議原文")


# =============================================================== (7) 版面 / 變形

def _overlaps(fig, min_frac=0.12):
    from matplotlib.text import Text
    r = fig.canvas.get_renderer()
    boxes = []
    for t in cc.drawn_texts(fig):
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


def test_layout_no_text_overlap():
    for key in CASES:
        rep, ld = case(key)
        fig, _, _ = render(rep, ld)
        outside, bad = _overlaps(fig)
        check(not outside, f"{key}:文字超出圖面 {outside[:3]}")
        check(not bad, f"{key}:文字重疊 {bad[:3]}")
    print(f"  {len(CASES)} 張卡:文字不重疊、不超出圖面")


def _box_bottoms(fig, prefix) -> list:
    """gid 以 prefix 開頭的圓角框 → 下緣(設計像素)。"""
    return [p.get_y() for p in fig.findobj(lambda a: (a.get_gid() or "").startswith(prefix))]


def test_left_column_bottom_aligned():
    """左欄的數字磚填滿欄高:最後一塊的下緣 = BODY_BOT,和中 / 右欄面板對齊(2 塊或 3 塊都一樣)。"""
    r117, ld117 = case("unarmed117")
    two = copy.deepcopy(r117)                            # 118–120:沒有 USB 電壓那塊 → 只有 2 塊
    two.notes = [n for n in (two.notes or []) if "BAT.Volt" not in n]
    two.na_domains = [dict(d, text_zh=d.get("text_zh", "").replace("BAT.Volt", "BAT")) for d in two.na_domains]
    variants = [(k, *case(k)) for k in ("crash124", "flight1_124", "normal121", "unarmed117")] + [("unarmed_2", two, ld117)]
    for key, rep, ld in variants:
        fig, info, _ = render(rep, ld)
        prefix = "kpi_box:" if info["kind"] == "failure" else "stat_box:"
        ys = _box_bottoms(fig, prefix)
        check(ys, f"{key}:沒有左欄數字磚")
        check(abs(min(ys) - cc.BODY_BOT) < 0.5, f"{key}:左欄下緣 {min(ys):.1f} ≠ BODY_BOT {cc.BODY_BOT}({len(ys)} 塊)")
        print(f"  {key}:{len(ys)} 塊,下緣 {min(ys):.1f}")
    check(len(_box_bottoms(render(two, ld117)[0], "stat_box:")) == 2, "前提:2 塊的未解鎖卡")


def test_small_window_font_floor():
    """UI 小視窗(1000×650 視窗裡的卡片 ≈ 9×5 in,k ≈ 0.55):小字不低於 FONT_FLOOR_PT,版面仍不重疊;
    1600×900 的字級不受影響。"""
    rep, ld = case("crash124")
    for key in ("crash124", "normal121", "unarmed117"):
        r, ldk = case(key)
        for size in ((8.8, 4.95), (10.0, 5.6)):
            fig, info, glyph = render(r, ldk, size)
            small = [(t.get_text(), round(t.get_fontsize(), 2)) for t in cc.drawn_texts(fig)
                     if t.get_gid() != "icon_glyph" and t.get_fontsize() < cc.FONT_FLOOR_PT - 1e-6]
            check(not small, f"{key} {size}:字太小 {small[:4]}")
            outside, bad = _overlaps(fig)
            check(not glyph and not outside and not bad, f"{key} {size}:{outside[:2]} {bad[:2]}")
            rr = fig.canvas.get_renderer()                 # 健康觀察磚的副標(可能折成兩行)不超出磚
            boxes = {a.get_gid().split(":", 1)[1]: a.get_window_extent(rr)
                     for a in fig.findobj(lambda a: (a.get_gid() or "").startswith("tile_box:"))}
            for t in cc.drawn_texts(fig):
                g = t.get_gid() or ""
                if g.startswith(("tile_sub:", "tile_sub2:", "tile:", "tile_title:")):
                    bb, tb = t.get_window_extent(rr), boxes[g.split(":", 1)[1]]
                    check(bb.x1 <= tb.x1 - 2 and bb.y0 >= tb.y0, f"{key} {size}:「{t.get_text()}」超出磚")
    fig, _, _ = render(rep, ld)
    T = texts(fig)
    check(abs(T["footer"].get_fontsize() - 10.5) < 1e-6 and abs(T["roc:H_MOTOR_THRUST"].get_fontsize() - 10) < 1e-6,
          "1600×900 的字級要等於設計字級")
    print(f"  k≈0.55 / 0.62:所有文字 ≥ {cc.FONT_FLOOR_PT} pt、不重疊;1600×900 不變")


def test_variants_render():
    """證據不足 / 沒有 logdata / 沒有報告 / 結束型態不明 / 非 16:9 / 只有部分訊號:都能畫,且用語正確。"""
    rep, ld = case("crash124")
    r = copy.deepcopy(rep)
    r.verdict = "insufficient"
    for h in r.hypotheses:
        if h.score > 0:
            h.status, h.confidence = "candidate", ""
    r.recommendations = R.build_recommendations(r)
    fig, info, glyph = render(r, ld)
    T = texts(fig)
    check(not glyph, f"證據不足:缺字 {glyph[:2]}")
    check(T["headline"].get_text() == "地面翻覆，原因無法確定" and T["stamp"].get_text() == "證據不足", "證據不足用語")
    check("最可能" not in all_text(fig) and "候選證據(未證實)" in all_text(fig), "證據不足:不出現「最可能」")
    check(gids(fig, "state:insufficient"), "證據不足:琥珀 ? 狀態")
    check(cc.count_chars(fig) <= cc.TEXT_BUDGET["failure"], "證據不足:文字預算")
    # 沒有 logdata:仍有事件時間與階段色帶
    fig, info, _ = render(rep, None)
    check("沒有姿態資料(只顯示事件時間)" in all_text(fig) and len(info["events"]) == 5, "沒有 logdata 時只畫事件")
    # 沒有報告
    fig, info, _ = render(None, None)
    check(info["kind"] == "empty" and texts(fig)["headline"].get_text() == "尚未分析", "沒有報告")
    # 結束型態不明(不排名,只列觀察)
    r121, ld121 = case("normal121")
    u = copy.deepcopy(r121)
    u.verdict, u.end_type, u.hypotheses = "insufficient", "unknown", []
    fig, info, _ = render(u, ld121)
    check(texts(fig)["headline"].get_text() == "無法判定是否失事" and "觀察到的異常" in all_text(fig), "結束型態不明")
    check("未計分" in all_text(fig) and "無失事" not in all_text(fig), "結束型態不明:未計分、不說無失事")
    # 不適用 / 無證據 / 次要 混合,高度圖(墜落型態)
    m = copy.deepcopy(rep)
    m.scenario = "FREE_FALL"
    m.hypothesis("H_NAV_FAILURE").status = "minor"
    m.hypothesis("H_MOTOR_THRUST").status = "not_applicable"
    m.hypothesis("H_POWER").status = "no_evidence"
    fig, info, _ = render(m, ld)
    check(gids(fig, "na:H_MOTOR_THRUST") and gids(fig, "na:H_POWER"), "不適用 / 無證據畫 —")
    check(not gids(fig, "check:H_MOTOR_THRUST") and not gids(fig, "check:H_POWER"), "不適用 / 無證據不得畫 ✓")
    check(gids(fig, "line:alt:cause"), "墜落型態用高度圖")
    outside, bad = _overlaps(fig)
    check(not outside and not bad, f"墜落型態版面:{outside[:2]} {bad[:2]}")
    # 非 16:9(UI 視窗):置中留邊、字級縮放,文字不重疊
    for size in ((11.0, 6.19), (10.0, 8.0), (14.0, 6.0)):
        fig, info, glyph = render(rep, ld, size)
        outside, bad = _overlaps(fig)
        check(not glyph and not outside and not bad, f"{size}:{outside[:2]} {bad[:2]}")
    print("  證據不足 / 沒有 logdata / 沒有報告 / 結束型態不明 / 不適用混合 / 非 16:9 皆正確")


# =============================================================== (8) CLI / UI

def test_cli_crash_png():
    import cli
    rep, ld = case("crash124")
    path = os.path.join(_TMP, "cli_card.png")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli._crash(argparse.Namespace(report=None, json=None, png=path), ld)
    check(rc == 0, f"cli 回傳 {rc}")
    check(os.path.exists(path) and png_size(path) == (1600, 900), "cli --png 輸出 1600×900")
    check(f"已寫出 {path}" in buf.getvalue(), "cli 印出輸出路徑")
    help_out = io.StringIO()
    with contextlib.redirect_stdout(help_out), contextlib.redirect_stderr(io.StringIO()):
        try:
            cli.main(["crash", "--help"])
        except SystemExit:
            pass
    check("--png" in help_out.getvalue(), "crash 子命令的說明有 --png")
    print(f"  cli crash --png → {path}")


def test_qt_panel_card_tab():
    """UI:摘要圖是第一個且預設的分頁、一行結論、存 PNG、改大小會重畫、沒有報告時停用。"""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QEventLoop, QTimer
    from PyQt6.QtWidgets import QApplication

    from ui.crash import CrashPanel
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)

    def pump(ms=200):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    rep, ld = case("crash124")
    p = CrashPanel()
    p.resize(1500, 950)
    p.set_logdata(ld)
    p.set_report(None, message="分析中")
    check(not p.btn_png.isEnabled(), "沒有報告時「存 PNG」停用")
    p.show()
    pump(150)
    p.set_report(rep)
    pump(300)
    check([p.tabs.tabText(i) for i in range(p.tabs.count())] == ["摘要圖", "總覽", "證據圖", "完整報告"], "分頁順序")
    check(p.tabs.currentIndex() == 0 and p.tabs.currentWidget() is p.card, "摘要圖是預設分頁")
    banner = p.lbl_summary.text()
    check("<br" not in banner and not p.lbl_summary.wordWrap(), "頂端結論只有一行")
    check(cc.headline(rep) in banner and "信心高" in banner and len(re.sub("<[^>]+>", "", banner)) <= 40,
          f"一行結論:{banner}")
    # 摘要圖分頁:卡片本身就有同一句大標 → 一行結論藏起來;其他分頁才顯示
    check(not p.lbl_summary.isVisible(), "摘要圖分頁不該重複顯示一行結論")
    for i in (1, 2, 3):
        p.tabs.setCurrentIndex(i)
        check(p.lbl_summary.isVisible(), f"「{p.tabs.tabText(i)}」分頁要顯示一行結論")
    p.tabs.setCurrentIndex(0)
    pump(300)
    check(not p.lbl_summary.isVisible(), "回到摘要圖:一行結論再藏起來")
    p.card.flush_draw()
    p.card.canvas.draw()
    shown = all_text(p.card.fig)
    check(cc.headline(rep) in shown, "摘要圖畫在畫面上")
    check(p.btn_png.isEnabled(), "有報告時「存 PNG」可用")
    path = os.path.join(_TMP, "ui_card.png")
    check(p.save_card_png(path) == path and png_size(path) == (1600, 900), "UI 存 PNG = 1600×900")
    size0 = p.card._drawn_size
    p.resize(1000, 700)
    pump(600)
    check(p.card._drawn_size is not None and p.card._drawn_size != size0, f"改大小後重畫:{size0} → {p.card._drawn_size}")
    p.set_time(ld.t_base + 1255.0)                     # 播放頭:摘要圖沒有游標,不能出錯
    p.tabs.setCurrentIndex(2)
    pump(150)
    p.set_time(ld.t_base + 1256.0)
    p.set_report(None, message="載入 log 後分析")
    check(not p.btn_png.isEnabled() and p.card._args is None, "清掉報告")
    p.close()
    print(f"  分頁 {[p.tabs.tabText(i) for i in range(p.tabs.count())]};一行結論;存 PNG;重畫 {size0} → 新大小")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in tests:
        print(f"\n[{fn.__name__}]")
        t = time.time()
        try:
            fn()
            print(f"  ok({time.time() - t:.1f} s)")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  !! 失敗:{type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
    print(f"\n{'=' * 60}\n{len(tests) - failed}/{len(tests)} 通過")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
