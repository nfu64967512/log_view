"""失事摘要圖:把 CrashReport 畫成一張 16:9 圖卡 —— 一句結論、型態圖示、一張關鍵訊號圖、原因檢查、下一步。

純 matplotlib(不 import Qt):UI「失事分析 → 摘要圖」分頁與 CLI `crash --png` 共用。

    render_card(rep, logdata, fig)                  畫在任何 Figure 上(非 16:9 時置中留邊、字級等比縮放)
    save_card_png(rep, logdata, path, 1600, 900)    headless 存 PNG(Figure + FigureCanvasAgg)

只畫報告裡有的東西:
  結論 / 原因狀態 / 信心  = 假說評分(rep.hypotheses)
  數字                    = 偵測器 values、anchors(取不到就不顯示,不推估)
  下一步                  = rep.recommendations 的縮寫(ACTIONS 的 key 必須是建議原文的片段,找不到就用原文第一句)
  後果(失控 / 撞擊 / 判定)一律灰色,和原因分開;已排除 = ✓(每項最多一個數字),不適用 / 無證據 = —(不是 ✓)。
版面以 1600×900「設計像素」描述(y 向上);字級以 pt 指定,依卡片寬度 / 16 in 等比縮放。
"""
from __future__ import annotations

import math
import os
import re
from types import SimpleNamespace

import matplotlib
import numpy as np
from matplotlib import patches as mp
from matplotlib import transforms as mtrans
from matplotlib.lines import Line2D
from matplotlib.text import Text

from core.crash import util
from core.crash.engine import SCENARIO_ZH, consequence_boundary, tag_time

from . import theme

# ---------------------------------------------------------------- 尺寸 / 預算
W, H = 1600.0, 900.0              # 設計像素(16:9)
PX_PER_PT = 100.0 / 72.0          # 設計像素 / pt(與實際 dpi 無關)
G0 = 9.80665
TEXT_BUDGET = {"failure": 400, "normal": 400, "unarmed": 260, "empty": 60}   # 畫面文字上限(非空白字元,含刻度)
HEADLINE_MAX = 30                 # 大標字數上限
ACTIONS_MAX = 3                   # 下一步最多幾項
ACTION_MAX_CHARS = 16             # 沒有縮寫表時,建議原文第一句截到幾個字
KPI_MAX = 2                       # 失事卡左下的關鍵數字磚
CHART_PRE_S = 2.5                 # 關鍵訊號圖:第一個事件前留幾秒
CHART_POST_S = 0.8                # 判定 / 上鎖後留幾秒
CHART_MAX_S = 40.0                # 視窗最長
ALT_PRE_S = 8.0                   # 高度圖(墜落 / 重落地)至少往前看幾秒
GROUND_REF_S = 3.0                # 解鎖後前 3 s 的高度中位數 = 地面
LABEL_GAP_PX = 10                 # 事件標籤最小間距
BADGE_GAP_PX = 34                 # 編號徽章最小間距
SPAN_LABEL_MIN_PX = 46            # 區段寬於此才標秒數
FONT_FLOOR_PT = 7.5               # 卡片縮小(UI 小視窗)時字級的下限(實際 pt;100 dpi ≈ 10 px);設計字級本身不放大
MODE_LABEL_PT = 9.5               # 模式色帶上的模式名
MODE_ABBR = {"ALT_HOLD": "ALTH", "LOITER": "LOIT", "STABILIZE": "STAB", "POSHOLD": "PHLD", "GUIDED": "GUID",
             "SMART_RTL": "SRTL", "AUTOTUNE": "ATUN", "FLOWHOLD": "FHLD", "CIRCLE": "CIRC", "BRAKE": "BRAK",
             "TAKEOFF": "TKOF", "FOLLOW": "FOLL", "ZIGZAG": "ZZAG", "SYSTEMID": "SYID", "AUTOROTATE": "AROT"}

# ---------------------------------------------------------------- 版面(設計像素,y 向上)
BODY_TOP, BODY_BOT = 748.0, 64.0
COL_L = (30.0, 300.0)
COL_M = (350.0, 680.0)
COL_R = (1050.0, 520.0)
PICTO_Y = 470.0                   # 左欄型態圖示面板的下緣

# ---------------------------------------------------------------- 顏色(全部取自 ui.theme)
BG = theme.SURFACE
PANEL = theme.PANEL
LINE = theme.BORDER
INK, INK2, MUTED = theme.INK, theme.INK_2, theme.MUTED
RED, AMBER, ORANGE, GREEN = theme.S_CRIT, theme.S_WARN, theme.S_SERIOUS, theme.S_GOOD
TILE = "#2a2a28"
GREY_LINE = "#77756f"             # 後果段的訊號線
GREY_DASH = "#5e5d58"
SOFT_C = "#a8a69c"                # 健康觀察「提醒」(SOFT)
DARK_TXT = "#111111"

TAG_ZH = {"precursor": "先兆", "development": "發展", "consequence": "後果", "post_crash": "事後",
          "standing": "持續", "ground_info": "地面", "": ""}
PHASE_COLOR = {"precursor": AMBER, "development": ORANGE, "consequence": MUTED, "post_crash": MUTED,
               "standing": INK2, "ground_info": MUTED, "": INK2}
CAUSE_TAGS = ("precursor", "development", "standing")
HYP_STATUS = {"ranked": ("最可能", RED), "contributing": ("貢獻", AMBER), "candidate": ("候選", INK2),
              "minor": ("次要", MUTED), "ruled_out": ("已排除", GREEN), "not_applicable": ("不適用", MUTED),
              "no_evidence": ("無證據", MUTED)}

# ---------------------------------------------------------------- 短字(畫面用;完整說法在「完整報告」分頁)
SCEN_SHORT = {"GROUND_TIPOVER": "地面翻覆", "HARD_LANDING": "重落地", "FREE_FALL": "空中墜落",
              "AIR_LOSS_OF_CONTROL": "空中失控", "COMMANDED_FLIP": "刻意翻滾", "UNKNOWN": "型態不明"}
END_SHORT = {"crash_check": "飛控判定墜機", "crash_check_replay": "重算判定墜機", "abnormal_disarm": "非正常上鎖",
             "hard_impact": "偵測到硬撞擊", "log_ended_armed": "解鎖中 log 中斷", "tumble": "機身翻覆",
             "normal_landing": "正常降落後上鎖", "normal_end": "正常結束", "not_armed": "未解鎖",
             "unknown": "結束型態不明", "": "結束型態不明"}
HYP_HEAD = {"H_LAND_TIPOVER": "觸地後未判定落地", "H_NAV_FAILURE": "導航估計漂移", "H_MOTOR_THRUST": "馬達推力損失",
            "H_POWER": "電池 / 電源失效", "H_VIBRATION_IMU": "振動 / IMU 異常", "H_COMPASS_YAW": "羅盤 / 航向錯誤",
            "H_CONTROL_PILOT": "飛手操作", "H_FAILSAFE_ACTION": "失效保護動作", "H_EXTERNAL_IMPACT": "外力撞擊"}
HYP_SHORT = {"H_LAND_TIPOVER": "觸地未判定落地", "H_NAV_FAILURE": "導航估計漂移", "H_MOTOR_THRUST": "馬達推力",
             "H_POWER": "電池電源", "H_VIBRATION_IMU": "振動 IMU", "H_COMPASS_YAW": "羅盤航向",
             "H_CONTROL_PILOT": "飛手操作", "H_FAILSAFE_ACTION": "失效保護", "H_EXTERNAL_IMPACT": "外力撞擊"}
DOMAIN_SHORT = {"end_state": "終點", "attitude": "姿態", "ground": "地面", "motor": "馬達", "power": "電源",
                "vibration": "振動", "nav": "導航", "compass": "羅盤", "failsafe": "失效保護"}

# 下一步:各假說建議(advice_zh)的縮寫。(畫面短句, 建議原文片段);片段不在 rep.recommendations 裡就不顯示。
# tests/test_crash_card.py 會檢查每個片段都還在 hypotheses.py 的 advice_zh 裡(建議改字時這裡要跟著改)。
ACTIONS = {
    "H_LAND_TIPOVER": [("降落最後階段改用 LAND", "降落最後階段改用 LAND 模式"),
                       ("觸地後立刻上鎖", "觸地後立刻把油門拉到底並上鎖"),
                       ("降落前確認 VIO / EKF 一致", "降落前確認 VIO/EKF 位置與速度一致"),
                       ("查降落偵測為何沒成立", "檢查降落偵測為何沒成立")],
    "H_NAV_FAILURE": [("確認來源組有水平速度", "確認使用中的來源組是否有水平速度來源"),
                      ("GPS 無定位勿切 GPS 組", "GPS 無定位時不要把開關切到 GPS 組"),
                      ("監看 EKF 與 VIO 位置差", "飛行中即時監看 EKF 與 VIO 位置差")],
    "H_MOTOR_THRUST": [("檢查馬達 / 槳 / 電調", "檢查各馬達/槳/電調外觀與安裝"),
                       ("加裝 ESC 遙測與電流計", "加裝電調遙測")],
    "H_POWER": [("檢查電池接頭與焊點", "檢查電池接頭、焊點與電源模組"), ("修好並校正電流計", "修好電流計"),
                ("修正電池保護參數", "修正電池保護參數")],
    "H_VIBRATION_IMU": [("檢查槳平衡與避震", "檢查槳葉平衡"), ("確認 IMU 濾波參數", "確認 IMU 取樣率與濾波參數")],
    "H_COMPASS_YAW": [("重新校正羅盤", "重新校正羅盤"), ("羅盤遠離電源線與電調", "將羅盤遠離電源線與電調")],
    "H_CONTROL_PILOT": [("檢查遙控操作與模式", "檢查遙控器操作與模式設定"), ("以錄影確認操作", "以錄影確認操作過程")],
    "H_FAILSAFE_ACTION": [("查明失效保護觸發來源", "檢查被觸發的失效保護來源"),
                          ("確認失效保護動作與門檻", "確認失效保護動作與門檻合理")],
    "H_EXTERNAL_IMPACT": [("檢查機架 / 起落架 / 槳", "檢查機架、起落架、槳葉與飛控固定"),
                          ("回溯撞擊前環境", "回溯撞擊前的環境")],
}
ACTIONS_INSUFFICIENT = [("補齊缺少資料後再分析", "補齊缺少的資料"), ("勿把單一假說當結論", "請勿把任何單一假說當成結論")]


# ================================================================ 小工具
_FONTS: list[str] | None = None


def _fonts() -> list[str]:
    """theme.FONT_STACK 中實際裝了的字型 + DejaVu Sans。明確清單(不是泛稱 'sans-serif')matplotlib 才會逐字退回:
    正黑體沒有 ≤ ≥,由 DejaVu 補;FontProperties 建立時就記下,存檔 / 重繪在 rc_context 之外也不會掉字。"""
    global _FONTS
    if _FONTS is None:
        from matplotlib import font_manager
        have = {f.name for f in font_manager.fontManager.ttflist}
        _FONTS = list(dict.fromkeys([n for n in theme.FONT_STACK if n in have] + ["DejaVu Sans"]))
    return _FONTS


def _rc() -> dict:
    cap = SimpleNamespace(rcParams={})
    theme.apply_mpl(cap)
    rc = dict(cap.rcParams)
    rc.update({"axes.grid": False, "figure.facecolor": BG, "savefig.facecolor": BG, "font.family": _fonts(),
               "axes.unicode_minus": False})
    return rc


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _tw(s: str, size: float) -> float:
    """文字寬度估計(設計像素;量不到 renderer 時用):CJK 1 em、窄標點 0.3、其他 0.58 em。"""
    em = sum(1.0 if ord(c) >= 0x2E80 else (0.3 if c in " ·.,:;|/" else 0.58) for c in s)
    return em * size * PX_PER_PT


def _clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n - 1] + "…"


def _g(ms2) -> str:
    return f"{ms2 / G0:.1f} g"


def _vals(f) -> dict:
    return (f.values or {}) if f is not None else {}


def _finds(rep, det, statuses=None, pred=None):
    return [f for f in rep.findings if f.id == det and (statuses is None or f.status in statuses)
            and (pred is None or pred(f))]


def _val(rep, det, key, statuses=("CLEAR",)):
    for f in _finds(rep, det, statuses):
        v = _vals(f).get(key)
        if v is not None:
            return v
    return None


def _thr(f, key):
    for k in ("thresholds", "thr"):
        d = _vals(f).get(k)
        if isinstance(d, dict) and key in d:
            return _num(d[key])
    return None


def _finding_for(rep, det, t):
    """證據(det, t_onset)→ 對應的 Finding。"""
    for f in rep.findings:
        if f.id != det:
            continue
        if (f.t_onset is None and t is None) or (f.t_onset is not None and t is not None and abs(f.t_onset - t) < 1e-6):
            return f
    return None


def _short_title(title: str) -> str:
    s = re.split(r"[(（,,]", title or "")[0].strip()
    return _clip(s, 12)


def _first_clause(s: str) -> str:
    s = re.sub(r"^\(候選[^)]*\)", "", s or "")
    s = re.sub(r"^若要驗證「[^」]*」[::]", "", s)
    for part in re.split(r"[;;。]", s):
        part = re.split(r"[((,,]", part)[0].strip()
        if part:
            return part
    return ""


def scenario_short(code: str) -> str:
    if code in SCEN_SHORT:
        return SCEN_SHORT[code]
    return re.split(r"[(（]", SCENARIO_ZH.get(code, code or ""))[0].strip() or "型態不明"


def _undetermined(rep) -> bool:
    return rep.verdict == "insufficient" and not rep.hypotheses


def card_kind(rep) -> str:
    """failure(失事:排出原因或證據不足)/ normal(正常結束或結束型態不明)/ unarmed / empty。"""
    if rep is None:
        return "empty"
    if rep.end_type == "not_armed":
        return "unarmed"
    if rep.verdict == "no_failure" or _undetermined(rep):
        return "normal"
    return "failure"


def headline(rep) -> str:
    """一句結論(≤ HEADLINE_MAX 字):失事 = 「原因 → 型態」;證據不足 = 「型態,原因無法確定」。"""
    if rep is None:
        return "尚未分析"
    if rep.end_type == "not_armed":
        return "未解鎖，沒有飛行可分析"
    if rep.verdict == "no_failure":
        return "正常降落，沒有失事" if rep.end_type == "normal_landing" else "正常結束，沒有失事"
    if _undetermined(rep):
        return "無法判定是否失事"
    scen = scenario_short(rep.scenario)
    top = rep.top() if rep.verdict == "ranked" else None
    if top is not None:
        return _clip(f"{HYP_HEAD.get(top.id, _short_title(top.title_zh))} → {scen}", HEADLINE_MAX)
    return _clip(f"{scen}，原因無法確定", HEADLINE_MAX)


def summary_line(rep) -> tuple[str, str]:
    """UI 頂端一行字(結論 + 第一名 + 信心)與它的顏色。"""
    if rep is None:
        return "", MUTED
    kind = card_kind(rep)
    head = headline(rep)
    if kind == "unarmed":
        return head, MUTED
    if kind == "normal":
        tiles, _ = health_tiles(rep)
        n_hit = sum(1 for t in tiles if t["status"] == "HIT")
        extra = f"  ·  {len(tiles)} 項健康觀察" + (f"({n_hit} 項需注意)" if n_hit else "") if tiles else ""
        return head + extra, (AMBER if _undetermined(rep) else GREEN)
    top = rep.top() if rep.verdict == "ranked" else None
    if top is not None:
        return f"{head}  ·  最可能原因 · 信心{top.confidence or '—'}", ORANGE
    return f"{head}  ·  證據不足", AMBER


def _limit_bits(rep) -> list[str]:
    """頁尾一行限制說明。「非機率」不放這裡(失事卡右欄的占比旁已註明;健康 / 未解鎖卡沒有分數)。
    未解鎖:沒有任何偵測器判斷過,門檻校準說明不適用。"""
    out = []
    lims = " ".join((rep.limitations or []) + (rep.notes or [])) if rep is not None else ""
    if ("一次真實失事" in lims or "1 次" in lims) and card_kind(rep) != "unarmed":
        out.append("門檻以 1 次真實失事校準")
    if "電調遙測" in lims:
        out.append("無 ESC 遙測")
    if "測距儀" in lims:
        out.append("無測距儀")
    if "BAT.Curr" in lims:
        out.append("電流計無效")
    if rep is not None and (rep.missing_modules or getattr(rep, "failed_modules", None)):
        out.append("部分偵測模組未執行")
    return out


# ================================================================ 下一步(rep.recommendations 的縮寫)
def action_items(rep) -> list[tuple[str, str, str]]:
    """[(畫面短句, 顏色, 來源建議原文)];最多 ACTIONS_MAX 項。只用 rep.recommendations 裡的建議。"""
    if rep is None:
        return []
    recs = [r for r in (rep.recommendations or []) if r]
    if not recs:
        return []
    out: list[tuple[str, str, str]] = []

    def take(table, rec, color, n):
        got = 0
        for short, key in table:
            if got >= n or len(out) >= ACTIONS_MAX:
                break
            if key in rec and short not in [o[0] for o in out]:
                out.append((short, color, rec))
                got += 1
        if got == 0 and len(out) < ACTIONS_MAX:            # 縮寫表對不上(建議改字):用原文第一句
            c = _first_clause(rec)
            if c and _clip(c, ACTION_MAX_CHARS) not in [o[0] for o in out]:
                out.append((_clip(c, ACTION_MAX_CHARS), color, rec))
                got = 1
        return got

    if rep.verdict == "ranked":
        def rec_of(h):
            return next((r for r in recs if h.advice_zh and h.advice_zh in r), None)
        top = rep.top()
        contrib = [h for h in rep.hypotheses if h.status == "contributing"]
        if top is not None and rec_of(top):
            take(ACTIONS.get(top.id, []), rec_of(top), RED, 2)
        for h in contrib:
            if rec_of(h):
                take(ACTIONS.get(h.id, []), rec_of(h), AMBER, 1)
        if top is not None and rec_of(top):
            take(ACTIONS.get(top.id, []), rec_of(top), RED, ACTIONS_MAX)
    else:
        take(ACTIONS_INSUFFICIENT, recs[0], AMBER, 2)
    return out[:ACTIONS_MAX]


# ================================================================ 已排除:每項最多一個關鍵數字(取自排除依據的偵測器)
def ruled_out_number(rep, h) -> str | None:
    hid = h.id
    try:
        if hid == "H_MOTOR_THRUST":
            v = _num(_val(rep, "motor_thrust_loss_check", "pwm_headroom"))
            if v is not None:
                return f"PWM 餘裕 {v:.0f} µs"
            v = _num(_val(rep, "motor_thrust_imbalance", "max_cum_8s"))
            return None if v is None else f"空中失衡 {v:.1f} s"
        if hid == "H_POWER":
            v = _num(_val(rep, "power_low_voltage", "v1_min_per_cell"))
            if v is not None:
                return f"最低 {v:.2f} V/cell"
            v = _num(_val(rep, "power_voltage_collapse", "max_drop_1s_v"))
            return None if v is None else f"最大壓降 {v:.1f} V"
        if hid == "H_VIBRATION_IMU":
            fs = _finds(rep, "vibration_flight_level", ("CLEAR",))
            v = _num(_vals(fs[0]).get("p95")) if fs else None
            if v is not None:
                lim = _thr(fs[0], "marginal_p95")
                return f"振動 p95 {v:.1f}" + (f"(<{lim:.0f})" if lim else "")
            return None
        if hid == "H_COMPASS_YAW":
            v = _num(_val(rep, "ekf_yaw_reset_lane_switch", "lane_yaw_spread_max_deg"))
            if v is not None:
                return f"EKF 航向差 {v:.1f}°"
            v = _num(_val(rep, "compass_sensor_health", "n_compasses"))
            return None if v is None else f"{v:.0f} 顆羅盤健康"
        if hid == "H_CONTROL_PILOT":
            fs = _finds(rep, "pilot_input_context")
            for f in fs:
                d = _num(_vals(f).get("delay_s"))
                if d is not None and f.tag not in CAUSE_TAGS:
                    return f"預警後 {d:.1f} s 才動桿"
            if fs and all(f.status == "CLEAR" for f in fs):
                return "預警前無大動作"
            return None
        if hid == "H_FAILSAFE_ACTION":
            return "飛行中 0 次" if _finds(rep, "inflight_failsafe_or_mode_change", ("CLEAR",)) else None
        if hid == "H_EXTERNAL_IMPACT":
            hard = [f for f in _finds(rep, "impact_shock_clusters", ("HIT", "SOFT"))
                    if _vals(f).get("cls") == "hard_impact" and _num(_vals(f).get("ae_at_impact")) is not None]
            if hard:
                hard.sort(key=lambda f: f.t_onset if f.t_onset is not None else 1e18)
                return f"撞擊前誤差 {_num(hard[0].values['ae_at_impact']):.0f}°"
            return None
        if hid == "H_NAV_FAILURE":
            v = _val(rep, "ekf_testratio_gate", "pre_crash_max")
            if isinstance(v, dict) and v:
                return f"EKF 測試比 ≤{max(float(x) for x in v.values()):.2f}"
    except Exception:  # noqa: BLE001 — 只是附註數字;取不到就只顯示 ✓
        return None
    return None


# ================================================================ 關鍵數字磚(失事:原因證據)
def _evidence_tile(det: str, f, rep) -> dict | None:
    """一筆原因證據 → 大數字磚 {big, label, sub};沒有對應的抽取規則或缺數字 → None。"""
    v = _vals(f)
    try:
        if det == "touchdown_not_recognised":
            s = _num(v.get("no_ev_s"))
            win = _thr(f, "recognise_win_s")
            if s is not None:
                return dict(big=f"{s:.1f} s", label="未判定落地", sub=f"正常 ≤ {win:.0f} s" if win else "")
        if det == "lean_without_pilot":
            p = _num(v.get("lean_peak"))
            thr = _thr(f, "ground" if v.get("kind") == "ground_idle" else "air")
            if p is not None:
                return dict(big=f"{p:.0f}°", label="搖桿置中仍要求傾斜", sub=f"門檻 {thr:.0f}°" if thr else "")
        if det == "idle_motor_asymmetry":
            p = _num(v.get("spread_med_us"))
            thr = _thr(f, "spread_us")
            if p is not None:
                return dict(big=f"{p:.0f} µs", label="怠速 PWM 指令全距", sub=f"門檻 {thr:.0f} µs" if thr else "")
        if det == "vio_dropout":
            d = _num((v.get("event") or {}).get("dur"))
            if d is not None:
                return dict(big=f"{d:.1f} s", label="VIO 中斷", sub="")
        if det == "impact_shock_clusters" and v.get("cls") == "ground_contact":
            p = _num(v.get("peak"))
            hp = _num(v.get("hard_peak"))
            if p is not None:
                return dict(big=_g(p), label="觸地衝擊", sub=f"硬撞擊 ≥ {_g(hp)}" if hp else "")
        if det == "vibration_flight_level":
            p = _num(v.get("p95"))
            lim = _thr(f, "marginal_p95")
            if p is not None:
                return dict(big=f"{p:.1f}", label="振動 p95(m/s²)", sub=f"注意值 {lim:.0f}" if lim else "")
        if det == "power_low_voltage":
            p = _num(v.get("v1_min_per_cell"))
            if p is not None:
                return dict(big=f"{p:.2f} V", label="最低電壓 / cell", sub="")
        if det == "ekf_aiding_timeout":
            runs = [r for r in (v.get("runs") or []) if isinstance(r, dict) and _num(r.get("dur")) is not None]
            if runs:
                return dict(big=f"{max(_num(r['dur']) for r in runs):.1f} s", label="EKF 無位置輔助", sub="")
        if det == "motor_thrust_loss_check":
            s = _num(v.get("a_longest_s"))
            sat = _num(v.get("pre_event_sat_longest_s"))
            if s is not None and s > 0:
                return dict(big=f"{s:.1f} s", label="油門頂滿仍下降",
                            sub=f"PWM 頂到上限 {sat:.1f} s" if sat else "")
            if sat:
                return dict(big=f"{sat:.1f} s", label="馬達 PWM 頂到上限", sub="")
        if det == "uncommanded_yaw_or_sink":
            e = _num(v.get("sink_err_min_cms"))
            if e is not None and e < 0:
                return dict(big=f"{e / 100.0:.1f} m/s", label="下沉比指令快", sub="")
    except Exception:  # noqa: BLE001
        return None
    return None


def cause_tiles(rep) -> list[dict]:
    """第一名(與貢獻因素)的證據,依貢獻排序,取有數字規則的前 KPI_MAX 筆;證據不足時取候選的證據。"""
    if rep is None:
        return []
    if rep.verdict == "ranked":
        hs = [h for h in (rep.top(),) if h is not None] + [h for h in rep.hypotheses if h.status == "contributing"]
    else:
        hs = sorted([h for h in rep.hypotheses if h.status == "candidate"], key=lambda h: -h.score)
    out, seen = [], set()
    for h in hs:
        col = HYP_STATUS.get(h.status, ("", INK2))[1]
        for e in sorted(h.evidence, key=lambda e: -e["contrib"]):
            if e["contrib"] <= 0 or e["det"] in seen or e.get("tag") not in CAUSE_TAGS:
                continue
            f = _finding_for(rep, e["det"], e["t_onset"])
            spec = _evidence_tile(e["det"], f, rep) if f is not None else None
            if spec is None:
                continue
            seen.add(e["det"])
            spec.update(det=e["det"], tag=e.get("tag", ""), hyp=h.id, accent=col)
            out.append(spec)
            if len(out) >= KPI_MAX:
                return out
    return out


# ================================================================ 健康觀察磚(正常結束)
_SEV = {"HIT": 0, "SOFT": 1, "CLEAR": 2}


def health_tiles(rep) -> tuple[list[dict], int]:
    """rep.observations → 大數字磚(每個偵測器一塊)。只收 HIT / SOFT;CLEAR(衛生 / 正常範圍)只計數。
    排序 = 有時間的依時間先後(和圖上的編號徽章一致),沒有時間的(設定類)排最後。回傳 (tiles, CLEAR 數)。"""
    if rep is None:
        return [], 0
    groups: dict[str, list] = {}
    for o in rep.observations or []:
        groups.setdefault(o["id"], []).append(o)
    tiles, n_clear = [], 0
    for oid, obs in groups.items():
        st = min((o["status"] for o in obs), key=lambda s: _SEV.get(s, 3))
        if st not in ("HIT", "SOFT"):
            n_clear += 1
            continue
        fs = [f for f in rep.findings if f.id == oid and f.status in ("HIT", "SOFT")]
        spec = _tile_spec(oid, fs, obs)
        spec.update(id=oid, status=st, color=AMBER if st == "HIT" else SOFT_C)
        spec.setdefault("spans", [])
        tiles.append(spec)
    timed = sorted([t for t in tiles if t.get("t") is not None], key=lambda t: t["t"])
    untimed = sorted([t for t in tiles if t.get("t") is None], key=lambda t: _SEV.get(t["status"], 3))
    tiles = timed + untimed
    for i, t in enumerate(tiles, 1):
        t["n"] = i
    return tiles, n_clear


_FS_NAME = (("EKF", "EKF 失效保護"), ("RADIO", "遙控失效保護"), ("遙控", "遙控失效保護"), ("電池", "電池失效保護"),
            ("BATT", "電池失效保護"), ("GCS", "GCS 失效保護"), ("振動", "振動失效保護"), ("VIBE", "振動失效保護"))


def _tile_spec(oid: str, fs: list, obs: list) -> dict:
    v = lambda f, k: _vals(f).get(k)  # noqa: E731
    t_obs = next((o.get("t_onset") for o in obs if o.get("t_onset") is not None), None)
    try:
        if oid == "vio_dropout":
            evs = [v(f, "event") or {} for f in fs]
            bounded = [(_num(e.get("dur")), _num(e.get("t_onset"))) for e in evs if not e.get("permanent")]
            bounded = [b for b in bounded if b[0] is not None]
            perm = [e for e in evs if e.get("permanent")]
            spans = [(_num(e.get("t_onset")), _num(e.get("t_onset")) + _num(e.get("dur")), bool(e.get("permanent")))
                     for e in evs if _num(e.get("t_onset")) is not None and _num(e.get("dur")) is not None]
            pd, pt = (_num(perm[0].get("dur")), _num(perm[0].get("t_onset"))) if perm else (None, None)
            bd, bt = max(bounded, key=lambda b: b[0]) if bounded else (None, None)
            if pd is not None and (bd is None or pd >= bd):
                # 最長的是「沒有恢復」那一段 → 大數字就是它(否則「最長 17.5 s」會比副標的 124 s 還短)
                sub = f"另 {len(bounded)} 次已恢復 · 最長 {bd:.1f} s" if bd is not None else ""
                return dict(big=f"{pd:.0f} s", title="VIO 中斷未恢復", sub=sub, t=pt, spans=spans, lane="vio")
            if bd is not None:
                sub = f"共 {len(evs)} 次"
                if pd is not None:
                    sub += f" · 末段 {pd:.0f} s 未恢復"
                return dict(big=f"{bd:.1f} s", title="VIO 中斷(最長)", sub=sub, t=bt, spans=spans, lane="vio")
            return dict(big="中斷", title="VIO 中斷", sub="", t=t_obs, spans=spans, lane="vio")
        if oid == "inflight_failsafe_or_mode_change":
            trs = [tr for f in fs for tr in (v(f, "triggers") or []) if isinstance(tr, dict)]
            if trs:
                tr = trs[0]
                lab = str(tr.get("label", ""))
                name = next((n for k, n in _FS_NAME if k in lab), "失效保護")
                to = tr.get("mode_to")
                t_fs = _num(tr.get("t_mode")) or _num(tr.get("t"))
                changes = [c for f in fs for c in (v(f, "mode_changes") or []) if isinstance(c, dict)]
                return dict(big=f"→ {to}" if to else "觸發", title=name, sub=_failsafe_sub(tr, to, t_fs, changes),
                            t=t_fs)
            return dict(big="觸發", title="飛行中失效保護", sub="", t=t_obs)
        if oid == "ekf_aiding_timeout":
            runs = [r for f in fs for r in (v(f, "runs") or []) if isinstance(r, dict) and r.get("airborne", True)
                    and _num(r.get("dur")) is not None]
            if runs:
                r = max(runs, key=lambda r: _num(r["dur"]))
                lag, src = _num(r.get("lag_s")), r.get("last_pos_src")
                return dict(big=f"{_num(r['dur']):.1f} s", title="EKF 無位置輔助",
                            sub=f"{src} 斷線後 {lag:.0f} s 逾時" if lag is not None and src else "",
                            t=_num(r.get("t_start")),
                            spans=[(_num(rr.get("t_start")), _num(rr.get("t_end")), False) for rr in runs
                                   if _num(rr.get("t_start")) is not None and _num(rr.get("t_end")) is not None],
                            lane="ekf")
        if oid == "source_switch_position_jump":
            sw = [s for f in fs for s in (v(f, "switches") or []) if isinstance(s, dict) and _num(s.get("jump_m")) is not None]
            if sw:
                s = max(sw, key=lambda s: _num(s["jump_m"]))
                pair = str(s.get("pair", "")).upper().replace("->", " → ")
                return dict(big=f"{_num(s['jump_m']):.1f} m", title="切換來源位置跳變", sub=pair, t=_num(s.get("t")))
        if oid == "motor_thrust_imbalance":
            f = fs[0]
            pr = _num(v(f, "peak_ratio"))
            latch = _thr(f, "latch")
            ch = v(f, "peak_motor_channel")
            sub = " · ".join(x for x in (f"門檻 {latch:.1f}×" if latch else "", f"通道 C{ch}" if ch else "") if x)
            return dict(big=f"{pr:.2f}×" if pr else "失衡", title="空中推力失衡", sub=sub, t=f.t_onset)
        if oid == "power_failsafe_config_audit":
            f = fs[0]
            iss = list(v(f, "issues") or [])
            crt, low = _num(v(f, "batt_crt_volt")), _num(v(f, "batt_low_volt"))
            sub = f"CRT {crt:.0f} V ≥ LOW {low:.0f} V" if "crt_ge_low" in iss and crt and low else ""
            return dict(big=f"{len(iss)} 項" if iss else "設定", title="電池保護參數錯誤", sub=sub, t=None)
        if oid == "ekf_yaw_reset_lane_switch":
            f = fs[0]
            ls = [s for s in (v(f, "lane_switches") or []) if isinstance(s, dict)]
            if ls:
                return dict(big=f"{len(ls)} 次", title="EKF 核心切換", sub="", t=_num(ls[0].get("t")))
            return dict(big="重置", title="EKF 航向重置", sub="", t=f.t_onset)
        if oid == "compass_motor_interference":
            f = fs[0]
            r, rb = _num(v(f, "used_ratio")), _num(v(f, "backup_ratio"))
            return dict(big=f"{r * 100:.0f}%" if r is not None else "干擾", title="羅盤受馬達干擾",
                        sub=f"備援羅盤 {rb * 100:.0f}%" if rb is not None else "", t=None)
        if oid == "vibration_flight_level":
            f = fs[0]
            p, lim = _num(v(f, "p95")), _thr(f, "marginal_p95")
            return dict(big=f"{p:.1f}" if p is not None else "偏高", title="振動 p95(m/s²)",
                        sub=f"注意值 {lim:.0f}" if lim else "", t=None)
    except Exception:  # noqa: BLE001 — 數字取不到就用通用磚
        pass
    dom = (obs[0].get("domain") if obs else "") or ""
    first = _first_clause(obs[0].get("text_zh", "")) if obs else ""
    st = min((o["status"] for o in obs), key=lambda s: _SEV.get(s, 3)) if obs else "SOFT"
    return dict(big="成立" if st == "HIT" else "弱", title=DOMAIN_SHORT.get(dom, dom) or "其他",
                sub=_clip(first, 16), t=t_obs)


def _failsafe_sub(tr: dict, to, t_fs, changes: list) -> str:
    """失效保護磚的副標 —— 大數字是「→ 模式」,所以副標講的是這個模式:維持多久、之後被誰切到哪
    (取自 values['mode_changes'],例:121 LAND 只維持 2.2 s 就被飛手切 ALT_HOLD)。
    沒有模式變化資料時才退回失效保護本身(ERR)的持續時間,並寫明是「異常」的時間,不是模式的。"""
    if to and t_fs is not None and changes:
        cs = sorted((c for c in changes if _num(c.get("t")) is not None), key=lambda c: _num(c["t"]))
        i = next((k for k, c in enumerate(cs) if abs(_num(c["t"]) - t_fs) < 0.05 and c.get("to") == to), None)
        if i is not None:
            nxt = cs[i + 1] if i + 1 < len(cs) else None
            if nxt is None or not nxt.get("to"):
                return "維持到上鎖"
            who = "飛手切" if nxt.get("cls") == "pilot" else "切"
            return f"{_num(nxt['t']) - t_fs:.1f} s 後{who} {nxt['to']}"
    dur = _num(tr.get("duration"))
    if not dur:
        return ""
    base = next((n for k, n in _FS_NAME if k in str(tr.get("label", ""))), "").replace("失效保護", "").strip()
    return f"{base} 異常 {dur:.1f} s".strip()


def _bench_volt(rep) -> tuple[float | None, bool]:
    txt = " ".join([d.get("text_zh", "") for d in (rep.na_domains or [])] + list(rep.notes or []))
    m = re.search(r"BAT\.Volt 中位數\s*([0-9.]+)\s*V", txt)
    return (float(m.group(1)) if m else None), ("USB" in txt)


# ================================================================ 文字統計(測試 / 預算用)
def drawn_texts(fig) -> list[Text]:
    """實際畫在圖上的文字(不含關掉的座標軸刻度、空字串)。呼叫前請先 fig.canvas.draw()。"""
    hidden = set()
    for ax in fig.axes:
        if not ax.axison:
            for t in (ax.get_xticklabels() + ax.get_yticklabels()
                      + [ax.xaxis.label, ax.yaxis.label, ax.xaxis.get_offset_text(), ax.yaxis.get_offset_text()]):
                hidden.add(id(t))
    out = []
    for t in fig.findobj(Text):
        if id(t) in hidden or not t.get_visible() or not t.get_text().strip():
            continue
        if t.axes is not None and not t.axes.get_visible():
            continue
        out.append(t)
    return out


def count_chars(fig) -> int:
    """畫面文字的非空白字元數(TEXT_BUDGET 的單位)。"""
    return sum(sum(1 for c in t.get_text() if not c.isspace()) for t in drawn_texts(fig))


# ================================================================ 卡片
class _Card:
    def __init__(self, fig, rep, ld):
        self.fig, self.rep, self.ld = fig, rep, ld
        fw, fh = fig.get_figwidth(), fig.get_figheight()
        self.k = min(fw / 16.0, fh / 9.0)
        cw, ch = 16.0 * self.k / fw, 9.0 * self.k / fh
        self.rect = ((1.0 - cw) / 2.0, (1.0 - ch) / 2.0, cw, ch)
        fig.set_facecolor(BG)
        if not hasattr(fig.canvas, "get_renderer"):
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(fig)
        cv = fig.add_axes(self.rect, zorder=0)
        cv.set_xlim(0, W)
        cv.set_ylim(0, H)
        cv.axis("off")
        cv.set_facecolor(BG)
        cv.set_navigate(False)
        self.cv = cv
        tb = getattr(ld, "t_base", None) if ld is not None else None
        self.tb = float(tb if tb is not None else (getattr(rep, "t_base", 0.0) or 0.0))
        self.info: dict = {"kind": card_kind(rep), "headline": headline(rep)}

    # ---------------------------------------------------------------- 基本繪圖
    def fs(self, pt: float, floor: bool = True) -> float:
        """設計字級(pt)→ 實際字級。卡片縮小時小字不低於 FONT_FLOOR_PT(但不超過設計字級本身),
        UI 小視窗(k≈0.55)的頁尾 / 刻度 / 「中信心」才讀得到;1600×900(k = 1)不受影響。
        floor=False:跟著圖形等比縮放的字(圖示裡的「?」)。"""
        v = pt * self.k
        return max(v, min(pt, FONT_FLOOR_PT)) if floor else v

    def dpt(self, pt: float) -> float:
        """實際畫出來的字級換回設計 pt(估字寬 / 排版間距用;有字級下限時會比 pt 大)。"""
        return self.fs(pt) / self.k

    def _px(self, t) -> float:
        """文字寬度(設計像素):用 renderer 量,量不到用估計。"""
        try:
            r = self.fig.canvas.get_renderer()
            bb = t.get_window_extent(renderer=r)
            return bb.width * W / (self.rect[2] * self.fig.bbox.width)
        except Exception:  # noqa: BLE001
            return _tw(t.get_text(), t.get_fontsize() / self.k)

    def text(self, x, y, s, size=12.0, color=INK, weight="normal", ha="left", va="center", ax=None, gid=None,
             floor=True, **kw):
        ax = ax or self.cv
        kw.setdefault("zorder", 6)
        t = ax.text(x, y, s, fontsize=self.fs(size, floor), color=color, fontweight=weight, ha=ha, va=va, **kw)
        if gid:
            t.set_gid(gid)
        return t

    def box(self, x, y, w, h, fc=PANEL, ec=LINE, lw=1.0, r=10.0, z=1.0, alpha=1.0, ls="-", hatch=None, gid=None):
        p = mp.FancyBboxPatch((x, y), w, h, boxstyle=mp.BoxStyle("Round", pad=0, rounding_size=r), fc=fc, ec=ec,
                              lw=lw * self.k, zorder=z, alpha=alpha, ls=ls, hatch=hatch)
        if gid:
            p.set_gid(gid)
        self.cv.add_patch(p)
        return p

    def chip(self, x, y, s, fg=INK2, bg="#2e2e2b", ec=None, size=11.5, weight="normal", icon=None, h=30.0,
             ha="left", gid=None) -> float:
        """圓角標籤;回傳另一端的 x(ha=left → 右端,ha=right → 左端)。"""
        pad, ic = 12.0, (20.0 if icon else 0.0)
        t = self.text(x + pad + ic, y, s, size=size, color=fg, weight=weight, zorder=5, gid=gid)
        w = self._px(t) + 2 * pad + ic
        x0 = x if ha == "left" else x - w
        if ha != "left":
            t.set_x(x0 + pad + ic)
        self.box(x0, y - h / 2, w, h, fc=bg, ec=ec or bg, r=h / 2, z=4)
        if icon:
            self.icon(x0 + pad + 7, y, icon, r=8, color=fg)
        return x0 + w if ha == "left" else x0

    def panel(self, x, y, w, h, title=None, right=None, gid=None):
        self.box(x, y, w, h, fc=PANEL, ec=LINE, r=12, z=1, gid=gid)
        if title:
            self.text(x + 20, y + h - 26, title, size=13, color=INK2, weight="bold")
        if right:
            self.text(x + w - 20, y + h - 26, right, size=10.5, color=MUTED, ha="right")

    def sub_ax(self, x, y, w, h):
        rx, ry, rw, rh = self.rect
        ax = self.fig.add_axes((rx + x / W * rw, ry + y / H * rh, w / W * rw, h / H * rh), zorder=2)
        ax.set_facecolor("none")
        return ax

    def _ax_px(self, ax) -> tuple[float, float]:
        pos = ax.get_position()
        return pos.width / self.rect[2] * W, pos.height / self.rect[3] * H

    # ---------------------------------------------------------------- 圖示(全部用圖形畫,不靠字型)
    def icon(self, cx, cy, kind, r=14.0, color=MUTED, z=7.0, gid=None):
        cv = self.cv
        lw = 2.2 * self.k * max(0.6, r / 14.0)
        first = None

        def add(p):
            nonlocal first
            p.set_zorder(z)
            cv.add_patch(p)
            if first is None:
                first = p
            return p

        def line(xs, ys, c, w=lw):
            cv.add_line(Line2D(xs, ys, color=c, lw=w, solid_capstyle="round", solid_joinstyle="round", zorder=z + 0.1))

        if kind == "bang":                                        # 實心圓 + 驚嘆號
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx, cx], [cy - r * 0.08, cy + r * 0.48], "white", lw * 1.3)
            add(mp.Circle((cx, cy - r * 0.42), r * 0.12, fc="white", ec="none")).set_zorder(z + 0.1)
        elif kind == "check_solid":                               # 實心圓 + 白勾
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx - r * 0.45, cx - r * 0.1, cx + r * 0.5], [cy, cy - r * 0.36, cy + r * 0.38], "white", lw * 1.5)
        elif kind == "check":                                     # 已排除 ✓
            add(mp.Circle((cx, cy), r, fc=color, ec="none", alpha=0.20))
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8))
            line([cx - r * 0.45, cx - r * 0.1, cx + r * 0.5], [cy, cy - r * 0.38, cy + r * 0.4], color, lw * 1.2)
        elif kind == "half":                                      # 貢獻因素
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw))
            add(mp.Wedge((cx, cy), r, 90, 270, fc=color, ec="none"))
        elif kind == "q":                                         # 候選 / 無法確定
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw))
            self.text(cx, cy - r * 0.04, "?", size=r * 0.95 / PX_PER_PT, color=color, weight="bold", ha="center",
                      zorder=z + 0.2, floor=False, gid="icon_glyph")
        elif kind == "minor":
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8))
            add(mp.Circle((cx, cy), r * 0.28, fc=color, ec="none"))
        elif kind == "warn":                                      # 需注意:三角形 + 驚嘆號
            add(mp.Polygon([(cx - r, cy - r * 0.8), (cx + r, cy - r * 0.8), (cx, cy + r * 0.95)], closed=True,
                           fc=color, ec=color, joinstyle="round", lw=lw * 0.5))
            line([cx, cx], [cy - r * 0.1, cy + r * 0.42], DARK_TXT, lw * 1.0)
            add(mp.Circle((cx, cy - r * 0.45), r * 0.11, fc=DARK_TXT, ec="none")).set_zorder(z + 0.1)
        elif kind == "info":                                      # 提醒:圓 + i
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx, cx], [cy - r * 0.5, cy + r * 0.12], DARK_TXT, lw * 1.0)
            add(mp.Circle((cx, cy + r * 0.45), r * 0.12, fc=DARK_TXT, ec="none")).set_zorder(z + 0.1)
        elif kind == "dash_solid":                                # 未飛行(頁首狀態)
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx - r * 0.45, cx + r * 0.45], [cy, cy], DARK_TXT, lw * 1.5)
        else:                                                     # dash:不適用 / 無證據(虛線圓 + 橫線,不是 ✓)
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8, ls=(0, (2, 2))))
            line([cx - r * 0.45, cx + r * 0.45], [cy, cy], color)
        if gid and first is not None:
            first.set_gid(gid)

    def conf_meter(self, x, y, conf, size=11.0, gid=None) -> None:
        """信心 ▮▮▮(中性色;高 3 格、中 2、低 1)。x = 左端。"""
        n = {"高": 3, "中": 2, "低": 1}.get(conf or "", 0)
        t = self.text(x, y, "信心", size=size, color=MUTED)
        x0 = x + self._px(t) + 8
        for i in range(3):
            self.box(x0 + i * 14, y - 8, 10, 16, fc=INK if i < n else "#3d3d39", ec="none", r=2, z=5)
        self.text(x0 + 3 * 14 + 6, y, conf or "—", size=size + 2, color=INK, weight="bold", gid=gid)

    # ---------------------------------------------------------------- 頁首 / 頁尾
    def header(self, state: str, head: str, chips: list[dict]):
        col = {"crash": RED, "insufficient": AMBER, "normal": GREEN}.get(state, MUTED)
        self.box(24, 778, 8, 98, fc=col, ec=col, r=4, z=2)
        kind = {"crash": "bang", "insufficient": "q", "normal": "check_solid"}.get(state, "dash_solid")
        self.icon(80, 827, kind, r=31, color=col, gid=f"state:{state}")
        self.text(132, 848, head, size=30, color=INK, weight="bold", gid="headline")
        x = 132.0
        for c in chips:
            if c and c.get("s"):
                x = self.chip(x, 795, **c) + 10

    def footer(self):
        bits = _limit_bits(self.rep)
        if bits:
            self.icon(40, 28, "info", r=8, color=MUTED)
            self.text(56, 28, "  ·  ".join(bits), size=10.5, color=MUTED, gid="footer")
        rep = self.rep
        right = []
        p = (getattr(rep, "path", "") if rep is not None else "") or getattr(self.ld, "path", "") or ""
        if p:
            right.append(os.path.basename(p))
        iv = rep.interval if rep is not None else None
        if iv:
            n = len(rep.intervals) or 1
            right.append(f"飛行 {iv.get('index', 0) + 1}/{n}")
        if right:
            self.text(W - 30, 28, "  ·  ".join(right), size=10.5, color=MUTED, ha="right", gid="source")

    # ================================================================ 版型
    def draw(self):
        kind = self.info["kind"]
        if kind == "empty":
            self.header("none", "尚未分析", [])
        elif kind == "unarmed":
            self.draw_unarmed()
        elif kind == "normal":
            self.draw_health(undetermined=_undetermined(self.rep))
        else:
            self.draw_failure()
        if kind != "empty":
            self.footer()

    # ---------------------------------------------------------------- 失事(排出原因 / 證據不足)
    def draw_failure(self):
        rep = self.rep
        top = rep.top() if rep.verdict == "ranked" else None
        if top is not None:
            stamp = dict(s=f"最可能原因 · 信心{top.confidence or '—'}", fg="white", bg=RED, weight="bold", gid="stamp")
        else:
            stamp = dict(s="證據不足", fg=DARK_TXT, bg=AMBER, weight="bold", gid="stamp")
        self.header("crash" if top is not None else "insufficient", headline(rep),
                    [stamp, dict(s=END_SHORT.get(rep.end_type, rep.end_type), gid="end")])
        # 左:型態圖示 + 關鍵數字
        lx, lw = COL_L
        self.panel(lx, PICTO_Y, lw, BODY_TOP - PICTO_Y, gid="panel:picto")
        ax = self.sub_ax(lx + 10, PICTO_Y + 10, lw - 20, BODY_TOP - PICTO_Y - 20)
        self.pictogram(ax, rep.scenario or "UNKNOWN", lw - 20, BODY_TOP - PICTO_Y - 20)
        self.kpi_tiles(lx, BODY_BOT, lw, PICTO_Y - 18 - BODY_BOT, candidates=top is None)
        # 中:關鍵訊號 + 下一步
        mx, mw = COL_M
        self.panel(mx, 248, mw, BODY_TOP - 248, gid="panel:chart")
        self.key_chart(mx, 248, mw, BODY_TOP - 248)
        self.panel(mx, BODY_BOT, mw, 166, "下一步", gid="panel:actions")
        self.actions(mx, BODY_BOT, mw, 166)
        # 右:原因
        rx, rw = COL_R
        self.causes(rx, BODY_BOT, rw, BODY_TOP - BODY_BOT)

    def kpi_tiles(self, x, y, w, h, candidates: bool):
        specs = cause_tiles(self.rep)
        self.info["tiles"] = specs
        top_y = y + h
        if candidates:
            self.text(x + 4, top_y - 10, "候選證據(未證實)", size=11.5, color=MUTED)
            top_y -= 26
        if not specs:
            self.box(x, y, w, top_y - y, fc=TILE, ec=LINE, r=10)
            self.text(x + w / 2, (y + top_y) / 2, "沒有可量化的證據", size=12, color=MUTED, ha="center")
            return
        gap = 16.0
        n = len(specs)
        th = (top_y - y - gap * (n - 1)) / n               # 填滿左欄:最後一塊的下緣 = BODY_BOT,和中 / 右欄對齊
        for i, s in enumerate(specs):
            ty = top_y - (i + 1) * th - i * gap
            self.box(x, ty, w, th, fc=TILE, ec=LINE, r=10, z=2, gid=f"kpi_box:{i}")
            self.box(x, ty, 6, th, fc=s["accent"], ec="none", r=3, z=3)
            tag = s.get("tag", "")
            xe = x + 20
            if TAG_ZH.get(tag):
                xe = self.chip(x + 20, ty + th - 28, TAG_ZH[tag], fg=PHASE_COLOR.get(tag, INK2), bg="none",
                               ec=PHASE_COLOR.get(tag, INK2), size=10.5, h=24, gid=f"kpi_tag:{s['det']}:{tag}") + 8
            self.text(xe, ty + th - 28, s["label"], size=12.5, color=INK2, zorder=5)
            self.text(x + 20, ty + th * 0.47, s["big"], size=34, color=INK, weight="bold", zorder=5,
                      gid=f"kpi:{s['det']}")
            if s.get("sub"):
                self.text(x + 20, ty + 24, s["sub"], size=11.5, color=MUTED, zorder=5)

    # ---------------------------------------------------------------- 下一步
    def actions(self, x, y, w, h):
        items = action_items(self.rep)
        self.info["actions"] = items
        if not items:
            self.text(x + 24, y + h / 2 - 14, "報告沒有建議項目", size=13, color=MUTED)
            return
        yy = y + h - 66
        for i, (s, col, _rec) in enumerate(items):
            self.cv.add_patch(mp.Polygon([(x + 26, yy - 8), (x + 26, yy + 8), (x + 39, yy)], closed=True, fc=col,
                                         ec="none", zorder=5))
            self.text(x + 50, yy, s, size=15, color=INK, gid=f"action:{i}")
            yy -= 36

    # ---------------------------------------------------------------- 原因(右欄)
    def causes(self, x, y, w, h):
        rep = self.rep
        self.panel(x, y, w, h, gid="panel:causes")
        self.text(x + 20, y + h - 28, "可能原因", size=13, color=INK2, weight="bold")
        self.text(x + w - 20, y + h - 28, "分數占比，非機率", size=10.5, color=MUTED, ha="right", gid="share_note")
        hs = list(rep.hypotheses)
        strong = sorted([hh for hh in hs if hh.status in ("ranked", "contributing", "candidate")], key=lambda hh: -hh.score)
        minor = sorted([hh for hh in hs if hh.status == "minor"], key=lambda hh: -hh.score)
        out = [hh for hh in hs if hh.status == "ruled_out"]
        na = [hh for hh in hs if hh.status in ("not_applicable", "no_evidence")]
        card_h, row_h, sec_h, gap = 92.0, 38.0, 40.0, 10.0
        need = (len(strong) * (card_h + gap) + len(minor) * row_h + (sec_h + len(out) * row_h if out else 0)
                + (sec_h + len(na) * row_h if na else 0))
        avail = h - 56 - 12
        if need > avail:
            s = max(0.6, avail / need)
            card_h, row_h, sec_h, gap = card_h * s, row_h * s, sec_h * s, gap * s
        yy = y + h - 52
        ix, iw = x + 16, w - 32
        for hh in strong:
            self.cause_card(ix, yy - card_h, iw, card_h, hh)
            yy -= card_h + gap
        for hh in minor:
            self.cause_row(ix, yy - row_h, iw, row_h, hh)
            yy -= row_h
        if out:
            self.text(ix + 4, yy - sec_h / 2 - 2, f"已排除 {len(out)} 項", size=12.5, color=INK2, weight="bold",
                      gid="ruled_out_title")
            yy -= sec_h
            for hh in out:
                self.ruled_row(ix, yy - row_h, iw, row_h, hh)
                yy -= row_h
        if na:
            self.text(ix + 4, yy - sec_h / 2 - 2, "無法判斷(不代表正常)", size=12.5, color=INK2, weight="bold")
            yy -= sec_h
            for hh in na:
                self.na_row(ix, yy - row_h, iw, row_h, hh)
                yy -= row_h

    def cause_card(self, x, y, w, h, hh):
        lab, col = HYP_STATUS.get(hh.status, (hh.status, INK2))
        fc = {"ranked": "#3a2323", "contributing": "#3a3221"}.get(hh.status, TILE)
        self.box(x, y, w, h, fc=fc, ec=col, lw=1.8 if hh.status == "ranked" else 1.2, r=10, z=2,
                 ls="-" if hh.status != "candidate" else (0, (4, 3)))
        self.box(x, y, 6, h, fc=col, ec="none", r=3, z=3)
        cy1, cy2 = y + h * 0.68, y + h * 0.29
        self.icon(x + 30, cy1, {"ranked": "bang", "contributing": "half"}.get(hh.status, "q"), r=13, color=col,
                  gid=f"icon:{hh.status}:{hh.id}")
        self.text(x + 52, cy1, HYP_SHORT.get(hh.id, _short_title(hh.title_zh)), size=16, color=INK, weight="bold",
                  gid=f"cause:{hh.id}")
        self.conf_meter(x + w - 128, cy1, hh.confidence, gid=f"conf:{hh.id}")
        xe = self.chip(x + 52, cy2, lab, fg=DARK_TXT if hh.status != "candidate" else INK, bg=col if hh.status != "candidate" else "#3d3d39",
                       size=10.5, h=24, weight="bold", gid=f"status:{hh.id}")
        bx0, bx1 = xe + 14, x + w - 70
        if bx1 > bx0 + 20:
            self.box(bx0, cy2 - 4, bx1 - bx0, 8, fc="#3d3d39", ec="none", r=4, z=3)
            self.box(bx0, cy2 - 4, max(4.0, (bx1 - bx0) * max(0.0, min(1.0, hh.share))), 8, fc=col, ec="none", r=4, z=4)
        self.text(x + w - 14, cy2, f"{hh.share * 100:.0f}%", size=15, color=INK, weight="bold", ha="right",
                  gid=f"share:{hh.id}")

    def cause_row(self, x, y, w, h, hh):
        self.icon(x + 16, y + h / 2, "minor", r=10, color=MUTED, gid=f"icon:minor:{hh.id}")
        self.text(x + 36, y + h / 2, HYP_SHORT.get(hh.id, _short_title(hh.title_zh)), size=13.5, color=INK2,
                  gid=f"cause:{hh.id}")
        self.text(x + w - 8, y + h / 2, f"次要 {hh.share * 100:.0f}%", size=12.5, color=MUTED, ha="right",
                  gid=f"share:{hh.id}")

    def ruled_row(self, x, y, w, h, hh):
        conf = hh.rule_out_conf or "高"
        col = GREEN if conf == "高" else AMBER
        cy = y + h / 2
        self.cv.add_line(Line2D([x, x + w], [y + h, y + h], color="#2f2f2c", lw=1.0 * self.k, zorder=2))
        self.icon(x + 16, cy, "check", r=11, color=col, gid=f"check:{hh.id}:{conf}")
        t = self.text(x + 38, cy, HYP_SHORT.get(hh.id, _short_title(hh.title_zh)), size=13.5, color=INK2,
                      gid=f"ruled_out:{hh.id}")
        if conf != "高":
            self.chip(x + 38 + self._px(t) + 10, cy, f"{conf}信心", fg=AMBER, bg="none", ec=AMBER, size=10, h=22,
                      gid=f"roc:{hh.id}")
        num = ruled_out_number(self.rep, hh)
        if num:
            self.text(x + w - 8, cy, num, size=12.5, color=INK, ha="right", gid=f"ruled_num:{hh.id}")

    def na_row(self, x, y, w, h, hh):
        cy = y + h / 2
        self.icon(x + 16, cy, "dash", r=11, color=MUTED, gid=f"na:{hh.id}")
        self.text(x + 38, cy, HYP_SHORT.get(hh.id, _short_title(hh.title_zh)), size=13.5, color=MUTED,
                  gid=f"na_name:{hh.id}")
        self.text(x + w - 8, cy, "不適用" if hh.status == "not_applicable" else "無證據", size=12, color=MUTED,
                  ha="right")

    # ================================================================ 關鍵訊號圖
    def key_chart(self, x, y, w, h):
        rep = self.rep
        ax = self.sub_ax(x + 96, y + 62, w - 96 - 30, h - 62 - 132)
        alt = rep.scenario in ("FREE_FALL", "HARD_LANDING")
        try:
            ok = self.chart_altitude(ax) if alt else self.chart_attitude(ax)
            if not ok and alt:
                ok = self.chart_attitude(ax)
        except Exception:  # noqa: BLE001 — 訊號圖壞掉不該讓整張卡失敗
            ok = False
        if not ok:                                   # 沒有訊號:仍畫報告裡的事件時間與階段色帶
            ax.cla()
            try:
                ok = self.chart_events_only(ax)
            except Exception:  # noqa: BLE001
                ok = False
        if not ok:
            ax.cla()
            ax.axis("off")
            self.text(x + w / 2, y + h / 2, "沒有可用的姿態 / 高度資料", size=14, color=MUTED, ha="center")

    def chart_events_only(self, ax) -> bool:
        win = self._window()
        if win is None:
            return False
        lo, hi, ref, ref_lab = win
        segs, _ = self._phases(lo, hi)
        self._style(ax)
        ax.set_xlim(lo - ref, hi - ref)
        ax.set_ylim(0, 1)
        ax.set_yticks([])
        self._phase_bg(ax, segs, ref)
        ax.text(0.5, 0.5, "沒有姿態資料(只顯示事件時間)", transform=ax.transAxes, ha="center", va="center",
                fontsize=self.fs(13), color=MUTED, zorder=6,
                bbox=dict(boxstyle="round,pad=0.4", fc=PANEL, ec="none", alpha=0.9))
        self._ribbon(ax, segs, ref)
        self._event_labels(ax, self._events(lo, hi), ref)
        self._x_axis(ax, lo, hi, ref, ref_lab)
        return True

    def _ser(self, *keys):
        ix = getattr(self.ld, "index", None) if self.ld is not None else None
        if ix is None:
            return None
        for k in keys:
            try:
                s = ix.series(k)
            except Exception:  # noqa: BLE001
                s = None
            if s is not None and len(s[0]):
                return np.asarray(s[0], float) - self.tb, np.asarray(s[1], float)
        return None

    def _att(self, lo, hi):
        """ANG(沒有就 ATT)的 Roll / Pitch / DesRoll / DesPitch,切在 [lo, hi](相對秒)。"""
        for src in ("ANG", "ATT"):
            R, P = self._ser(f"{src}.Roll"), self._ser(f"{src}.Pitch")
            if R is None or P is None:
                continue
            t = R[0]
            m = (t >= lo) & (t <= hi)
            if m.sum() < 5:
                continue
            out = {"t": t[m], "roll": R[1][m], "pitch": np.interp(t[m], P[0], P[1])}
            DR, DP = self._ser(f"{src}.DesRoll"), self._ser(f"{src}.DesPitch")
            if DR is not None and DP is not None:
                out["droll"] = np.interp(t[m], DR[0], DR[1])
                out["dpitch"] = np.interp(t[m], DP[0], DP[1])
            return out
        return None

    def _event_ref(self):
        a = self.rep.anchors
        if a is None:
            return None, ""
        if a.t_touch is not None and (a.t_warn is None or a.t_touch <= a.t_warn + 0.01):
            return a.t_touch, "觸地"
        for v, lab in ((a.t_warn, "姿態預警"), (a.t_first_hit, "第一次撞擊"), (a.t_detect, "判定失事"),
                       (a.t_disarm, "上鎖")):
            if v is not None:
                return v, lab
        return None, ""

    def _window(self):
        a = self.rep.anchors
        ref, lab = self._event_ref()
        if ref is None:
            return None
        starts = [v for v in (a.t_first_anomaly, a.t_touch, a.t_warn) if v is not None]
        lo = min([ref] + starts) - CHART_PRE_S
        ends = [v for v in (a.t_detect, a.t_rest, a.t_impact_peak, a.t_disarm) if v is not None]
        hi = (max(ends) if ends else ref + 8.0) + CHART_POST_S
        hi = min(hi, lo + CHART_MAX_S)
        if self.rep.interval:
            lo = max(lo, self.rep.interval["t0"])
        return lo, hi, ref, lab

    def _phases(self, lo, hi):
        """[(t0, t1, tag)]:先兆 → 發展 → 後果(邊界 = t_warn、engine.consequence_boundary)。"""
        a = self.rep.anchors
        cb = consequence_boundary(a)
        tw = a.t_warn
        out = []
        if tw is not None:
            if tw > lo:
                out.append((lo, min(tw, hi), "precursor"))
            end = min(hi, cb) if cb is not None else hi
            if end > max(lo, tw):
                out.append((max(lo, tw), end, "development"))
        else:
            end = min(hi, cb) if cb is not None else hi
            if end > lo:
                out.append((lo, end, "precursor"))
        if cb is not None and cb < hi:
            out.append((max(cb, lo), hi, "consequence"))
        return [s for s in out if s[1] > s[0]], cb

    def _style(self, ax):
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(theme.BASELINE)
        ax.tick_params(colors=MUTED, labelsize=self.fs(10.5), length=0, pad=6 * self.k, labelfontfamily=_fonts())
        ax.set_facecolor("none")

    def _phase_bg(self, ax, segs, ref):
        for a0, a1, tag in segs:
            if tag == "consequence":
                ax.axvspan(a0 - ref, a1 - ref, color="#000000", alpha=0.22, lw=0, zorder=0)
                ax.axvspan(a0 - ref, a1 - ref, fc="none", ec="#36362f", hatch="///", lw=0, zorder=0)
            else:
                ax.axvspan(a0 - ref, a1 - ref, color=PHASE_COLOR[tag], alpha=0.07 if tag == "precursor" else 0.11,
                           lw=0, zorder=0)

    def _ribbon(self, ax, segs, ref):
        """圖上方的階段色帶:先兆 / 發展 / 後果 · 非原因。"""
        _, hpx = self._ax_px(ax)
        wpx, _ = self._ax_px(ax)
        x0, x1 = ax.get_xlim()
        tr = ax.get_xaxis_transform()
        y0, y1 = 1 + 6 / hpx, 1 + 30 / hpx
        names = {"precursor": "先兆", "development": "發展", "consequence": "後果 · 非原因"}
        for a0, a1, tag in segs:
            xa, xb = a0 - ref, a1 - ref
            cons = tag == "consequence"
            p = mp.Rectangle((xa, y0), xb - xa, y1 - y0, transform=tr, clip_on=False, zorder=3,
                             fc="#34342f" if cons else PHASE_COLOR[tag], ec=PANEL, lw=1.5 * self.k,
                             hatch="///" if cons else None)
            p.set_gid(f"ribbon:{tag}")
            ax.add_patch(p)
            seg_px = (xb - xa) / (x1 - x0) * wpx
            lab = names[tag]
            if seg_px < _tw(lab, self.dpt(11)) + 10 and cons:
                lab = "後果"
            if seg_px >= _tw(lab, self.dpt(11)) + 10:
                ax.text((xa + xb) / 2, (y0 + y1) / 2, lab, transform=tr, ha="center", va="center", clip_on=False,
                        fontsize=self.fs(11), color=INK2 if cons else DARK_TXT, fontweight="bold", zorder=4,
                        gid=f"phase:{tag}")

    def _split_line(self, ax, x, y, xb, color, lw, ls="-", gid="line"):
        """訊號線在後果邊界處切開:之前用原色,之後灰色(後果不是原因)。"""
        kw = dict(lw=lw * self.k, ls=ls, solid_capstyle="round")
        if xb is None or xb >= x[-1]:
            ax.plot(x, y, color=color, zorder=5, **kw)[0].set_gid(f"{gid}:cause")
            return
        i = int(np.searchsorted(x, xb))
        if i > 0:
            ax.plot(x[:i + 1], y[:i + 1], color=color, zorder=5, **kw)[0].set_gid(f"{gid}:cause")
        grey = GREY_LINE if ls == "-" else GREY_DASH
        ax.plot(x[max(i - 1, 0):], y[max(i - 1, 0):], color=grey, zorder=4, **{**kw, "lw": lw * 0.8 * self.k}
                )[0].set_gid(f"{gid}:consequence")

    def _events(self, lo, hi):
        """圖上方的事件標籤:觸地 / 失控 / 撞擊 / 判定;顏色 = engine.tag_time(後果 = 灰)。"""
        rep, a = self.rep, self.rep.anchors
        ev = []
        if a.t_touch is not None and lo <= a.t_touch <= hi:
            tn = rep.finding("touchdown_not_recognised")
            pk = _num(_vals(tn).get("peak_ms2")) if tn is not None and tn.status == "HIT" else None
            if pk is None:
                gc = [im for im in (a.impacts or []) if im.get("cls") == "ground_contact"
                      and abs((im.get("t_start") or -1e9) - a.t_touch) < 0.5]
                pk = _num(gc[0].get("peak")) if gc else None
            ev.append(dict(t=a.t_touch, s=f"觸地 {_g(pk)}" if pk else "觸地", key="touch"))
        if a.t_loss is not None and lo <= a.t_loss <= hi:
            ev.append(dict(t=a.t_loss, s="姿態誤差 >30°", key="loss"))
        for im in a.impacts or []:
            t = im.get("t_hard") or im.get("t_peak")
            if im.get("cls") == "hard_impact" and t is not None and lo <= t <= hi and _num(im.get("peak")):
                ev.append(dict(t=t, s=f"撞擊 {_g(im['peak'])}", key="impact"))
        if a.t_detect is not None and lo <= a.t_detect <= hi:
            late = (a.t_detect - a.t_impact_peak) if a.t_impact_peak is not None else None
            s = "判定墜機" + (f" 晚 {late:.1f} s" if late is not None and late >= 0.3 else "")
            ev.append(dict(t=a.t_detect, s=s, key="detect"))
        elif a.t_disarm is not None and lo <= a.t_disarm <= hi:
            ev.append(dict(t=a.t_disarm, s="上鎖", key="disarm"))
        for e in ev:
            e["tag"] = tag_time(e["t"], a)
        return ev

    def _event_labels(self, ax, ev, ref):
        if not ev:
            return
        x0, x1 = ax.get_xlim()
        wpx, hpx = self._ax_px(ax)
        sc = (x1 - x0) / wpx
        tr = ax.get_xaxis_transform()
        rows = [1 + 56 / hpx, 1 + 90 / hpx]
        gap = LABEL_GAP_PX * sc
        items = []
        for e in sorted(ev, key=lambda e: e["t"]):
            cause = e["tag"] in CAUSE_TAGS
            col = PHASE_COLOR.get(e["tag"], INK2) if cause else INK2
            t = ax.text(e["t"] - ref, rows[0], e["s"], transform=tr, ha="center", va="center", clip_on=False, zorder=6,
                        fontsize=self.fs(12), color=col, fontweight="bold" if cause else "normal",
                        gid=f"event:{e['tag']}:{e['key']}",
                        bbox=dict(boxstyle="round,pad=0.2", fc=PANEL, ec="none"))
            items.append(dict(e=e, t=t, xx=e["t"] - ref, half=(self._px(t) + 8) * sc / 2, cause=cause, col=col))
        # 兩列:每個標籤放進「需要平移最少」的那一列,再把每列在圖寬內排開(不重疊、盡量貼近實際時間)
        ends = [-1e18, -1e18]
        by_row: list[list[dict]] = [[], []]
        for it in items:
            need, r = min((max(0.0, ends[r] + gap - (it["xx"] - it["half"])), r) for r in (0, 1))
            ends[r] = it["xx"] + need + it["half"]
            by_row[r].append(it)
        for r, its in enumerate(by_row):
            for it, p in zip(its, _pack([(it["xx"], it["half"]) for it in its], gap, x0, x1)):
                it["xc"], it["row"] = p, r
        placed = []
        y_rib = 1 + 30 / hpx
        for it in items:
            e, xx, xc, r = it["e"], it["xx"], it["xc"], it["row"]
            it["t"].set_position((xc, rows[r]))
            lc = PHASE_COLOR.get(e["tag"], MUTED) if it["cause"] else MUTED
            ls = "-" if it["cause"] else (0, (3, 2))
            ax.plot([xc, xx], [rows[r] - 13 / hpx, y_rib], transform=tr, color=lc, lw=1.2 * self.k, ls=ls,
                    clip_on=False, zorder=5)
            ax.plot([xx, xx], [y_rib, 0], transform=tr, color=lc, lw=1.2 * self.k, ls=ls, clip_on=False, zorder=4,
                    alpha=0.9)[0].set_gid(f"evline:{e['tag']}:{e['key']}")
            placed.append(dict(e, color=it["col"]))
        self.info["events"] = placed

    def _x_axis(self, ax, lo, hi, ref, ref_lab):
        xt = np.arange(math.ceil((lo - ref) / 2.0) * 2.0, (hi - ref) + 1e-6, 2.0)
        ax.set_xticks(xt, [("0" if abs(v) < 1e-9 else f"{v:+.0f}") for v in xt])
        ax.set_xlabel(f"秒(0 = {ref_lab})", fontsize=self.fs(10.5), color=MUTED, labelpad=4 * self.k)

    def chart_attitude(self, ax) -> bool:
        win = self._window()
        if win is None:
            return False
        lo, hi, ref, ref_lab = win
        S = self._att(lo - 0.3, hi + 0.3)
        if S is None:
            return False
        t = S["t"]
        tilt = util.tilt_deg(S["roll"], S["pitch"])
        lean = np.hypot(S["droll"], S["dpitch"]) if "droll" in S else None
        segs, cb = self._phases(lo, hi)
        self._style(ax)
        ax.set_xlim(lo - ref, hi - ref)
        ymax = float(np.nanmax(tilt)) if np.isfinite(tilt).any() else 0.0
        if lean is not None and np.isfinite(lean).any():
            ymax = max(ymax, float(np.nanmax(lean[(t >= lo) & (t <= hi)])) if ((t >= lo) & (t <= hi)).any() else 0.0)
        top = 195.0 if ymax > 100 else max(65.0, ymax + 15.0)
        ax.set_ylim(-12, top)
        ticks = [v for v in (0, 90, 180) if v <= top] if top >= 90 else [0, 30, 60]
        names = {0: "0° 水平", 90: "90° 側立", 180: "180° 倒扣", 30: "30°", 60: "60°"}
        ax.set_yticks(ticks, [names[v] for v in ticks])
        for v in ticks:
            ax.axhline(v, color=theme.GRID, lw=1.0 * self.k, zorder=0.5)
        self._phase_bg(ax, segs, ref)
        X = t - ref
        xb = (cb - ref) if cb is not None else None
        if lean is not None:
            self._split_line(ax, X, lean, xb, INK, 2.2, ls=(0, (5, 2.5)), gid="line:demand")
        self._split_line(ax, X, tilt, xb, theme.C_REF, 3.0, gid="line:actual")
        # 訊號從 lo - 0.3 s 開始取,X[0] 在圖框左邊之外:標籤要從圖框內起算,不然會掛進刻度欄
        ax.text(max(float(X[0]), ax.get_xlim()[0]) + (hi - lo) * 0.01, 9.0, "機身傾角", color=theme.C_REF,
                fontsize=self.fs(12), fontweight="bold", ha="left", va="bottom", zorder=6, gid="lab:actual")
        if lean is not None:
            self._lean_callout(ax, t, lean, tilt, lo, hi, ref)
        self._ribbon(ax, segs, ref)
        self._event_labels(ax, self._events(lo, hi), ref)
        self._x_axis(ax, lo, hi, ref, ref_lab)
        return True

    def _lean_callout(self, ax, t, lean, tilt, lo, hi, ref):
        """搖桿置中卻由飛控要求傾斜(lean_without_pilot HIT):箭頭指到虛線(飛控要求)上「機身還沒傾斜」的一點
        —— 要求與實際差最多、且實際傾角 < 要求的 1/4 處。不指峰值:峰值剛好是藍線(機身傾角)穿過虛線的地方,
        會被看成在講藍線。說明框前面畫一小段同樣的虛線當圖例。"""
        fs = [f for f in _finds(self.rep, "lean_without_pilot", ("HIT",)) if f.t_onset is not None and lo <= f.t_onset <= hi]
        span = hi - lo
        if fs:
            f = fs[0]
            v = _vals(f)
            lp = _num(v.get("lean_peak"))
            t_end = _num(v.get("t_end")) or (f.t_onset + 1.5)
            m = (t >= f.t_onset - 0.05) & (t <= t_end + 0.05) & np.isfinite(lean)
            if m.any():
                gap = np.where(m & np.isfinite(tilt) & (tilt < 0.25 * lean), lean - tilt, -np.inf)
                i = int(np.argmax(gap)) if np.isfinite(gap).any() else int(np.nanargmax(np.where(m, lean, -np.inf)))
                lab = f"飛控自行要求傾斜 {lp:.0f}°" if lp is not None else "飛控自行要求傾斜"
                wpx, hpx = self._ax_px(ax)
                sc = span / wpx                                   # 設計像素 → 秒
                tr = ax.get_xaxis_transform()
                tx, ty = lo - ref + span * 0.03, 0.62
                kx = tx + 34 * sc                                 # 文字左緣(前面 26 px 是虛線圖例)
                ax.plot([tx, tx + 26 * sc], [ty, ty], transform=tr, color=INK, lw=2.2 * self.k, ls=(0, (5, 2.5)),
                        zorder=8, clip_on=False)[0].set_gid("callout_key")
                ax.annotate(lab, xy=(t[i] - ref, lean[i]), xytext=(kx, ty),
                            textcoords=tr, fontsize=self.fs(13), color=INK, fontweight="bold",
                            ha="left", va="center", zorder=8, gid="callout",
                            bbox=dict(boxstyle="round,pad=0.3", fc=PANEL, ec="none", alpha=0.92),
                            arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.6 * self.k, mutation_scale=15 * self.k,
                                            shrinkA=4, shrinkB=3, connectionstyle="arc3,rad=-0.2"))
                self.info["callout_xy"] = (float(t[i] - ref), float(lean[i]), float(tilt[i]))
                if _thr(f, "stick_us") is not None:          # 偵測器的前提:搖桿在置中容許範圍內
                    ax.text(kx, ty - 28 * self.dpt(11) / 11 / hpx, "搖桿置中", transform=tr, fontsize=self.fs(11),
                            color=INK2, ha="left", va="center", zorder=8, gid="callout_sub",
                            bbox=dict(boxstyle="round,pad=0.2", fc=PANEL, ec="none", alpha=0.92))
                return
        m = (t >= lo) & (t <= hi) & np.isfinite(lean)
        if m.any():
            i = int(np.nanargmax(np.where(m, lean, -np.inf)))
            ax.text(t[i] - ref, lean[i] + 4, "飛控要求傾角", color=INK2, fontsize=self.fs(11), ha="center", va="bottom",
                    zorder=6, gid="lab:demand")

    def chart_altitude(self, ax) -> bool:
        rep = self.rep
        win = self._window()
        A = self._ser("CTUN.Alt")
        if win is None or A is None:
            return False
        lo, hi, ref, ref_lab = win
        lo = min(lo, ref - ALT_PRE_S)
        if rep.interval:
            lo = max(lo, rep.interval["t0"])
        g = None
        if rep.interval:
            m0 = (A[0] >= rep.interval["t0"]) & (A[0] <= rep.interval["t0"] + GROUND_REF_S)
            g = float(np.nanmedian(A[1][m0])) if m0.any() else None
        m = (A[0] >= lo) & (A[0] <= hi)
        if m.sum() < 3:
            return False
        t, v = A[0][m], A[1][m] - (g or 0.0)
        segs, cb = self._phases(lo, hi)
        self._style(ax)
        ax.set_xlim(lo - ref, hi - ref)
        top = max(2.0, float(np.nanmax(v)))
        ax.set_ylim(min(-0.5, float(np.nanmin(v)) - 0.3), top * 1.15)
        self._phase_bg(ax, segs, ref)
        ax.axhline(0, color="#6f6e69", lw=1.4 * self.k, zorder=1)
        self._split_line(ax, t - ref, v, (cb - ref) if cb is not None else None, theme.C_REF, 3.0, gid="line:alt")
        ax.set_ylabel("離地高度(m)", fontsize=self.fs(10.5), color=MUTED)
        self._ribbon(ax, segs, ref)
        self._event_labels(ax, self._events(lo, hi), ref)
        self._x_axis(ax, lo, hi, ref, ref_lab)
        xt = ax.get_xticks()
        if len(xt) > 8:
            ax.set_xticks(xt[::2], [("0" if abs(x) < 1e-9 else f"{x:+.0f}") for x in xt[::2]])
        return True

    # ---------------------------------------------------------------- 型態圖示
    def _final_tilt(self):
        a = self.rep.anchors
        t0 = a.t_rest if a.t_rest is not None else (a.t_disarm - 0.6 if a.t_disarm is not None else None)
        if t0 is None:
            return None
        S = self._att(t0, t0 + 0.6)
        if S is None:
            return None
        v = util.tilt_deg(S["roll"], S["pitch"])
        return float(np.nanmedian(v)) if np.isfinite(v).any() else None

    def pictogram(self, ax, kind, w_px, h_px):
        hgt = 10.0 * h_px / w_px
        ax.set_xlim(0, 10)
        ax.set_ylim(0, hgt)
        ax.set_aspect("equal")
        ax.axis("off")
        k = self.k
        air = kind in ("FREE_FALL", "AIR_LOSS_OF_CONTROL", "COMMANDED_FLIP")
        gy = 1.0 if air or kind == "HARD_LANDING" else max(1.2, hgt * 0.30)

        def ground():
            ax.add_line(Line2D([0.3, 9.7], [gy, gy], color="#6f6e69", lw=2.0 * k, zorder=2))
            for xx in np.arange(0.5, 9.7, 0.45):
                ax.add_line(Line2D([xx, xx - 0.3], [gy, gy - 0.3], color="#4a4a46", lw=1.0 * k, zorder=1))

        body = INK2
        ground()
        if kind == "GROUND_TIPOVER":
            ft = self._final_tilt()
            ang = ft if ft is not None else (180.0 if self.rep.anchors.t_inverted is not None else 100.0)
            _drone(ax, 2.45, gy, 0.84, 0, "#8a8984", alpha=0.45, k=k, rest=True)          # 觸地時(正立)
            _drone(ax, 7.45, gy, 0.84, -ang, body, k=k, rest=True)                        # 結束時的實際傾角
            ax.add_patch(mp.FancyArrowPatch((2.9, gy + 2.7), (6.9, gy + 2.7), connectionstyle="arc3,rad=-0.45",
                                            arrowstyle="-|>", mutation_scale=24 * k, lw=3.2 * k, color=RED, zorder=6))
            end = "倒扣" if ang >= 150 else ("側翻" if ang >= 60 else "傾倒")
            for xx, lab, col in ((2.45, "觸地", MUTED), (7.45, end, INK2)):
                ax.text(xx, gy - 0.85, lab, fontsize=self.fs(12), color=col, ha="center", va="center", zorder=6,
                        gid=f"picto:{lab}")
        elif kind == "HARD_LANDING":
            _drone(ax, 5.0, gy, 0.75, 0, body, k=k, rest=True)
            ax.add_patch(mp.FancyArrowPatch((5.0, hgt - 0.3), (5.0, gy + 1.8), arrowstyle="-|>",
                                            mutation_scale=26 * k, lw=4 * k, color=RED, zorder=6))
        elif kind == "FREE_FALL":
            _drone(ax, 4.0, hgt - 1.5, 0.6, 18, body, k=k)
            ax.add_patch(mp.FancyArrowPatch((4.6, hgt - 2.4), (6.2, gy + 0.5), connectionstyle="arc3,rad=0.25",
                                            arrowstyle="-|>", mutation_scale=22 * k, lw=2.4 * k, color=RED,
                                            ls=(0, (4, 3)), zorder=6))
        elif kind == "AIR_LOSS_OF_CONTROL":
            _drone(ax, 5.0, hgt * 0.6, 0.62, -55, body, k=k)
            for (x0, y0), (x1, y1) in (((2.6, hgt * 0.42), (3.0, hgt * 0.92)), ((7.4, hgt * 0.92), (7.0, hgt * 0.38))):
                ax.add_patch(mp.FancyArrowPatch((x0, y0), (x1, y1), connectionstyle="arc3,rad=-0.6", arrowstyle="-|>",
                                                mutation_scale=20 * k, lw=2.4 * k, color=RED, zorder=6))
        elif kind == "COMMANDED_FLIP":
            _drone(ax, 5.0, hgt * 0.6, 0.58, 150, body, k=k)
            ax.add_patch(mp.Arc((5.0, hgt * 0.6), 5.6, 3.2, theta1=20, theta2=320, color=AMBER, lw=2.4 * k, zorder=6))
        elif kind == "NORMAL":
            _drone(ax, 4.4, gy, 1.05, 0, body, k=k, rest=True)
            cx, cy = 8.5, hgt - 1.1
            ax.add_patch(mp.Circle((cx, cy), 0.75, fc=GREEN, ec="none", zorder=6))
            ax.add_line(Line2D([cx - 0.36, cx - 0.08, cx + 0.4], [cy + 0.02, cy - 0.3, cy + 0.32], color="white",
                               lw=4 * k, solid_capstyle="round", solid_joinstyle="round", zorder=7))
        elif kind == "NOT_ARMED":
            _drone(ax, 4.4, gy, 1.05, 0, "#6f6e69", k=k, rest=True)
            cx, cy = 8.5, hgt - 1.3
            ax.add_patch(mp.FancyBboxPatch((cx - 0.6, cy - 0.55), 1.2, 0.95, boxstyle=mp.BoxStyle("Round", pad=0,
                                           rounding_size=0.15), fc=MUTED, ec="none", zorder=6))
            ax.add_patch(mp.Arc((cx, cy + 0.4), 0.8, 1.0, theta1=0, theta2=180, color=MUTED, lw=4 * k, zorder=6))
            ax.add_patch(mp.Circle((cx, cy - 0.1), 0.13, fc=PANEL, ec="none", zorder=7))
        else:  # UNKNOWN
            _drone(ax, 4.2, gy, 0.7, 0, "#8a8984", k=k, rest=True)
            ax.text(8.2, hgt - 1.5, "?", fontsize=self.fs(46), color=AMBER, fontweight="bold", ha="center",
                    va="center", zorder=6)

    # ================================================================ 正常結束 / 結束型態不明
    def draw_health(self, undetermined: bool):
        rep = self.rep
        tiles, n_clear = health_tiles(rep)
        self.info["tiles"] = tiles
        self.info["n_clear"] = n_clear
        n_hit = sum(1 for t in tiles if t["status"] == "HIT")
        n_soft = len(tiles) - n_hit
        if undetermined:
            chips = [dict(s="結束型態不明", fg=DARK_TXT, bg=AMBER, weight="bold", gid="stamp")]
        else:
            chips = [dict(s="無失事", fg=DARK_TXT, bg=GREEN, weight="bold", gid="stamp")]
        if n_hit:
            chips.append(dict(s=f"{n_hit} 項需注意", fg=AMBER, bg="#3a3221", icon="warn", gid="count:hit"))
        if n_soft:
            chips.append(dict(s=f"{n_soft} 項提醒", fg=SOFT_C, bg="#2e2e2b", icon="info", gid="count:soft"))
        self.header("insufficient" if undetermined else "normal", headline(rep), chips)
        # 左:圖示 + 兩個大數字
        lx, lw = COL_L
        self.panel(lx, PICTO_Y, lw, BODY_TOP - PICTO_Y)
        ax = self.sub_ax(lx + 10, PICTO_Y + 10, lw - 20, BODY_TOP - PICTO_Y - 20)
        self.pictogram(ax, "UNKNOWN" if undetermined else "NORMAL", lw - 20, BODY_TOP - PICTO_Y - 20)
        stats = []
        iv = rep.interval or {}
        if iv:
            d = iv["t1"] - iv["t0"]
            stats.append((f"{int(d // 60)}:{int(d % 60):02d}", "解鎖時間", "stat:armed"))
        touch = [im for im in (rep.anchors.impacts or []) if im.get("cls") == "ground_contact"
                 and iv and iv["t0"] <= (im.get("t_peak") or -1) <= iv["t1"] + 1] if rep.anchors else []
        if touch and _num(touch[-1].get("peak")):
            stats.append((_g(touch[-1]["peak"]), "最後觸地", "stat:touch"))
        self.stat_tiles(lx, BODY_BOT, lw, PICTO_Y - 18 - BODY_BOT, stats)
        # 中:整趟飛行
        mx, mw = COL_M
        self.panel(mx, BODY_BOT, mw, BODY_TOP - BODY_BOT, gid="panel:overview")
        try:
            ok = self.overview(mx, BODY_BOT, mw, BODY_TOP - BODY_BOT, tiles)
        except Exception:  # noqa: BLE001
            ok = False
        if not ok:
            self.text(mx + mw / 2, (BODY_BOT + BODY_TOP) / 2, "沒有可用的高度資料", size=14, color=MUTED, ha="center")
        # 右:健康觀察
        rx, rw = COL_R
        self.health_grid(rx, BODY_BOT, rw, BODY_TOP - BODY_BOT, tiles, n_clear, undetermined)

    def stat_tiles(self, x, y, w, h, stats):
        if not stats:
            return
        gap = 16.0
        n = len(stats)
        th = (h - gap * (n - 1)) / n                        # 填滿左欄:最後一塊的下緣 = BODY_BOT,和中 / 右欄對齊
        top_y = y + h
        big_pt = 34.0 if th >= 130 else 28.0
        for i, (big, lab, gid) in enumerate(stats):
            ty = top_y - (i + 1) * th - i * gap
            self.box(x, ty, w, th, fc=TILE, ec=LINE, r=10, z=2, gid=f"stat_box:{i}")
            self.text(x + 20, ty + th - 24, lab, size=12.5, color=INK2, zorder=5)
            self.text(x + 20, ty + (th - 34) * 0.48, big, size=big_pt, color=INK, weight="bold", zorder=5, gid=gid)

    def overview(self, x, y, w, h, tiles) -> bool:
        rep = self.rep
        iv = rep.interval or {}
        A = self._ser("CTUN.Alt")
        if not iv or A is None:
            return False
        t0, t1 = iv["t0"], iv["t1"]
        m = (A[0] >= t0) & (A[0] <= t1 + 2)
        if m.sum() < 3:
            return False
        m0 = (A[0] >= t0) & (A[0] <= t0 + GROUND_REF_S)
        g = float(np.nanmedian(A[1][m0])) if m0.any() else 0.0
        tm, v = (A[0][m] - t0) / 60.0, A[1][m] - g
        xr = (t1 - t0) / 60.0
        # 下方的直接標名色帶:模式 / VIO 中斷 / EKF 無位置
        lanes = []
        modes = _mode_spans(self.ld, self.tb, t0, t1)
        if modes:
            lanes.append(("模式", "mode"))
        if any(tl.get("lane") == "vio" and tl.get("spans") for tl in tiles):
            lanes.append(("VIO 中斷", "vio"))
        if any(tl.get("lane") == "ekf" and tl.get("spans") for tl in tiles):
            lanes.append(("EKF 無位置", "ekf"))
        lane_h = 28.0
        left, right = 112.0, 28.0
        axl = None
        y_l = y + 62
        # 模式名:色帶裡放得下就寫在裡面(全名,不行就縮寫);放不下的(例:121 只維持 2.2 s 的 LAND)
        # 寫在色帶上方一列、引線指到那一段 —— 每一段有顏色的模式都要有名字,不能只靠顏色
        mode_labs, lab_pt = [], self.dpt(MODE_LABEL_PT)
        for a0, a1, name in modes:
            xa, xb = (a0 - t0) / 60, (a1 - t0) / 60
            seg = (xb - xa) / (xr * 1.01) * (w - left - right)
            abbr = MODE_ABBR.get(name.upper(), name)
            if seg > _tw(name, lab_pt) + 10:
                mode_labs.append((xa, xb, name, name, "in"))
            elif seg > _tw(abbr, lab_pt) + 8:
                mode_labs.append((xa, xb, name, abbr, "in"))
            else:
                mode_labs.append((xa, xb, name, name, "above"))
        row_h = 22.0 * lab_pt / MODE_LABEL_PT if any(m[4] == "above" for m in mode_labs) else 0.0
        if lanes:
            axl = self.sub_ax(x + left, y_l, w - left - right, lane_h * len(lanes))
        y_a = y_l + lane_h * len(lanes) + (12 + row_h if lanes else 0)
        ax = self.sub_ax(x + left, y_a, w - left - right, y + h - 112 - y_a)
        self._style(ax)
        ymax = max(3.0, float(np.nanmax(v)))
        ax.set_ylim(min(-0.05 * ymax, float(np.nanmin(v))), ymax * 1.12)
        ax.set_xlim(0, xr * 1.01)
        ax.fill_between(tm, 0, v, color=theme.C_REF, alpha=0.14, lw=0, zorder=2)
        ax.plot(tm, v, color=theme.C_REF, lw=2.2 * self.k, zorder=3)
        ax.axhline(0, color="#6f6e69", lw=1.2 * self.k, zorder=2)
        ax.set_ylabel("離地高度(m)", fontsize=self.fs(10.5), color=MUTED)
        yt = [t for t in ax.get_yticks() if 0 <= t <= ymax * 1.05]
        ax.set_yticks(yt, [f"{t:.0f}" for t in yt])
        tr = ax.get_xaxis_transform()
        # 降落(最後一次觸地)
        touch = [im for im in (rep.anchors.impacts or []) if im.get("cls") == "ground_contact"
                 and t0 <= (im.get("t_peak") or -1) <= t1 + 1] if rep.anchors else []
        if touch and rep.verdict == "no_failure":
            xt = (touch[-1]["t_peak"] - t0) / 60
            ax.plot([xt], [0], marker="v", ms=self.fs(11), color=GREEN, zorder=6, clip_on=False)
            ax.text(xt - xr * 0.02, ymax * 0.06, "落地", color=GREEN, fontsize=self.fs(12), fontweight="bold",
                    ha="right", va="bottom", zorder=6, gid="mark:landing",
                    bbox=dict(boxstyle="round,pad=0.2", fc=PANEL, ec="none", alpha=0.92))
        # 編號徽章(和右邊磚同號;依時間排列):一列排開,引線折到實際時間
        timed = [tl for tl in tiles if tl.get("t") is not None and t0 - 1 <= tl["t"] <= t1 + 1]
        if timed:
            wpx, hpx = self._ax_px(ax)
            want = [(tl["t"] - t0) / 60 for tl in timed]
            gap = BADGE_GAP_PX * (xr * 1.01) / wpx
            pos = _spread(want, gap, xr * 0.02, xr * 0.99)
            yb = 1 + 44 / hpx
            for tl, xx, p in zip(timed, want, pos):
                ax.plot([p, xx, xx], [yb - 16 / hpx, 1.0 + 4 / hpx, 0], transform=tr, color=tl["color"],
                        lw=1.1 * self.k, ls=(0, (3, 2)), zorder=4, clip_on=False)
                ax.plot([p], [yb], transform=tr, marker="o", ms=self.fs(19), mfc=tl["color"], mec=PANEL,
                        mew=1.2 * self.k, zorder=8, clip_on=False)
                ax.text(p, yb, str(tl["n"]), transform=tr, fontsize=self.fs(11), color=DARK_TXT, fontweight="bold",
                        ha="center", va="center", zorder=9, clip_on=False, gid=f"badge:{tl['n']}")
        if axl is None:
            ax.set_xlabel("解鎖後(分鐘)", fontsize=self.fs(10.5), color=MUTED)
            return True
        ax.tick_params(labelbottom=False)
        # 色帶
        self._style(axl)
        axl.set_xlim(ax.get_xlim())
        axl.set_ylim(len(lanes), 0)
        axl.set_yticks([i + 0.5 for i in range(len(lanes))], [n for n, _ in lanes])
        axl.tick_params(axis="y", labelsize=self.fs(11), colors=INK2)
        axl.set_xlabel("解鎖後(分鐘)", fontsize=self.fs(10.5), color=MUTED)
        lwpx, _ = self._ax_px(axl)
        for i, (_, kind) in enumerate(lanes):
            axl.add_patch(mp.Rectangle((0, i + 0.12), xr, 0.76, fc="#2a2a28", ec="none", zorder=1))
            if kind == "mode":
                above = []
                for xa, xb, name, lab, where in mode_labs:
                    axl.add_patch(mp.Rectangle((xa, i + 0.12), xb - xa, 0.76, fc=theme.mode_color(name), ec=PANEL,
                                               lw=0.6 * self.k, alpha=0.85, zorder=2, gid=f"mode_seg:{name}"))
                    if where == "in":
                        axl.text((xa + xb) / 2, i + 0.5, lab, fontsize=self.fs(MODE_LABEL_PT), color=DARK_TXT,
                                 ha="center", va="center", zorder=3, fontweight="bold", gid=f"mode_in:{name}")
                    else:
                        above.append((xa, xb, name))
                if above:                                  # 色帶上方一列(只有模式色帶在最上面,i = 0)
                    _, lhpx = self._ax_px(axl)
                    sc = (xr * 1.01) / lwpx
                    yc = 1 + (12 + row_h) / 2 / lhpx
                    tr = axl.get_xaxis_transform()
                    items = [((xa + xb) / 2, (_tw(nm, lab_pt) / 2 + 4) * sc) for xa, xb, nm in above]
                    for (xa, xb, nm), xc in zip(above, _pack(items, 6 * sc, 0.0, xr * 1.01)):
                        col = theme.mode_color(nm)
                        axl.text(xc, yc, nm, transform=tr, fontsize=self.fs(MODE_LABEL_PT), color=col, ha="center",
                                 va="center", zorder=6, fontweight="bold", clip_on=False, gid=f"mode_lab:{nm}")
                        axl.plot([xc, (xa + xb) / 2], [yc - 8 * lab_pt / MODE_LABEL_PT / lhpx, 1.0], transform=tr,
                                 color=col, lw=1.0 * self.k, zorder=5, clip_on=False)
                continue
            for tl in tiles:
                if tl.get("lane") != kind:
                    continue
                for sp in tl.get("spans", []):
                    a0, a1, open_ = sp[0], min(sp[1], t1), (len(sp) > 2 and sp[2])
                    xa, xb = (a0 - t0) / 60, (a1 - t0) / 60
                    axl.add_patch(mp.Rectangle((xa, i + 0.12), max(xb - xa, xr * 0.004), 0.76,
                                               fc="none" if open_ else tl["color"], ec=tl["color"],
                                               hatch="///" if open_ else None, lw=0.8 * self.k, zorder=2,
                                               gid=f"span:{kind}"))
                    dur = sp[1] - sp[0]
                    if (xb - xa) / (xr * 1.01) * lwpx >= SPAN_LABEL_MIN_PX:
                        axl.text((xa + xb) / 2, i + 0.5, f"{dur:.0f} s" if dur >= 100 else f"{dur:.1f} s",
                                 fontsize=self.fs(10), color=INK if open_ else DARK_TXT, ha="center", va="center",
                                 zorder=3, fontweight="bold",
                                 bbox=dict(boxstyle="round,pad=0.15", fc=PANEL, ec="none") if open_ else None)
        return True

    def health_grid(self, x, y, w, h, tiles, n_clear, undetermined):
        self.panel(x, y, w, h, "觀察到的異常" if undetermined else "健康觀察",
                   right=("未計分，不是原因結論" if undetermined else "保養參考，不是失事原因") if tiles else None,
                   gid="panel:health")
        n = len(tiles)
        if not n:
            cx, cy = x + w / 2, y + h / 2 + 40
            self.icon(cx, cy, "check", r=60, color=GREEN)
            self.text(cx, cy - 100, "各項檢查沒有異常", size=17, color=INK, ha="center", weight="bold")
            return
        lx, ly = x + 20, y + h - 62
        if any(t["status"] == "HIT" for t in tiles):
            self.icon(lx + 9, ly, "warn", r=9, color=AMBER)
            t = self.text(lx + 24, ly, "需注意(先檢查)", size=11, color=INK2)
            lx += 24 + self._px(t) + 22
        if any(t["status"] == "SOFT" for t in tiles):
            self.icon(lx + 9, ly, "info", r=9, color=SOFT_C)
            self.text(lx + 24, ly, "提醒", size=11, color=INK2)
        cols = 1 if n <= 3 else 2
        gap = 12.0 if cols == 2 else 16.0
        top_y = y + h - 84
        bottom = y + (44 if n_clear else 16)
        rows = math.ceil(n / cols)
        th = min(150.0 if cols == 2 else 190.0, (top_y - bottom - gap * (rows - 1)) / rows)
        tw = (w - 32 - gap * (cols - 1)) / cols
        for i, tl in enumerate(tiles):
            r, c = divmod(i, cols)
            px = x + 16 + c * (tw + gap)
            py = top_y - (r + 1) * th - r * gap
            self.health_tile(px, py, tw, th, tl)
        if n_clear:
            self.icon(x + 30, y + 26, "check", r=9, color=GREEN)
            self.text(x + 46, y + 26, f"另 {n_clear} 項正常", size=11, color=MUTED, gid="n_clear")

    def health_tile(self, x, y, w, h, tl):
        hit = tl["status"] == "HIT"
        self.box(x, y, w, h, fc="#2f2a1f" if hit else TILE, ec=AMBER if hit else LINE, lw=1.3, r=10, z=2,
                 gid=f"tile_box:{tl['id']}")
        self.cv.add_patch(mp.Circle((x + 24, y + h - 24), 13, fc=tl["color"], ec="none", zorder=5))
        self.text(x + 24, y + h - 24.5, str(tl["n"]), size=11, color=DARK_TXT, weight="bold", ha="center",
                  gid=f"tile_n:{tl['n']}")
        self.text(x + 46, y + h - 24, tl["title"], size=12.5, color=INK2, zorder=5, gid=f"tile_title:{tl['id']}")
        self.icon(x + w - 22, y + h - 24, "warn" if hit else "info", r=9, color=tl["color"])
        big_y = 0.43
        if tl.get("sub"):
            # 副標一行放不下(UI 小視窗時小字有下限,相對變寬)→ 折成兩行、大數字往上移;不縮到下限以下、不截字
            t = self.text(x + 18, y + 20, tl["sub"], size=11, color=MUTED, zorder=5, gid=f"tile_sub:{tl['id']}")
            two = _wrap2(tl["sub"]) if self._px(t) > w - 28 else None
            if two:
                lh = 1.25 * self.dpt(11) * PX_PER_PT
                t.set_text(two[0])
                t.set_y(y + 13 + lh)
                self.text(x + 18, y + 13, two[1], size=11, color=MUTED, zorder=5, gid=f"tile_sub2:{tl['id']}")
                big_y = 0.55
        self.text(x + 18, y + h * big_y, tl["big"], size=28 if w < 300 else (40 if h >= 170 else 32), color=INK,
                  weight="bold", zorder=5, gid=f"tile:{tl['id']}")

    # ================================================================ 未解鎖
    def draw_unarmed(self):
        rep = self.rep
        self.header("none", headline(rep), [dict(s="未飛行", fg=DARK_TXT, bg=MUTED, weight="bold", gid="stamp"),
                                            dict(s="桌上 / 手持 log")])
        lx, lw = COL_L
        self.panel(lx, PICTO_Y, lw, BODY_TOP - PICTO_Y)
        ax = self.sub_ax(lx + 10, PICTO_Y + 10, lw - 20, BODY_TOP - PICTO_Y - 20)
        self.pictogram(ax, "NOT_ARMED", lw - 20, BODY_TOP - PICTO_Y - 20)
        stats = [(f"{len(rep.intervals)} 次", "解鎖", "stat:arms"),
                 (f"{len(rep.ground_events or [])} 筆", "地面事件(只當資訊)", "stat:ground")]
        volt, usb = _bench_volt(rep)
        if volt is not None:
            stats.append((f"{volt:.2f} V", "電池電壓" + (" · USB 供電" if usb else ""), "stat:volt"))
        self.stat_tiles(lx, BODY_BOT, lw, PICTO_Y - 18 - BODY_BOT, stats)
        x, w = COL_M[0], COL_R[0] + COL_R[1] - COL_M[0]
        doms = list(rep.na_domains) or [{"domain": k, "domain_zh": v} for k, v in DOMAIN_SHORT.items()]
        self.panel(x, BODY_BOT, w, BODY_TOP - BODY_BOT, f"{len(doms)} 個分析領域", right="不適用 ≠ 正常",
                   gid="panel:domains")
        cols = 3
        rows = math.ceil(len(doms) / cols)
        gx, gy = 18.0, 18.0
        top_y = BODY_TOP - 64
        pw = (w - 40 - gx * (cols - 1)) / cols
        ph = min(170.0, (top_y - BODY_BOT - 20 - gy * (rows - 1)) / rows)
        for i, d in enumerate(doms):
            r, c = divmod(i, cols)
            px = x + 20 + c * (pw + gx)
            py = top_y - (r + 1) * ph - r * gy
            self.box(px, py, pw, ph, fc="#262624", ec="#3a3a36", r=10, z=2, ls=(0, (4, 3)))
            self.icon(px + 42, py + ph / 2, "dash", r=18, color=MUTED, gid=f"na_domain:{d['domain']}")
            self.text(px + 76, py + ph / 2 + 15, DOMAIN_SHORT.get(d["domain"], d.get("domain_zh", d["domain"])),
                      size=17, color=INK2, weight="bold")
            self.text(px + 76, py + ph / 2 - 17, "不適用", size=12, color=MUTED)


# ================================================================ 模組層工具
def _pack(items: list[tuple[float, float]], gap: float, lo: float, hi: float) -> list[float]:
    """一列寬度不同的標籤 [(想要的中心, 半寬)](已依中心排序)→ 中心位置:不重疊(間距 ≥ gap)、夾在 [lo, hi]。"""
    pos: list[list[float]] = []
    for c, h in items:
        p = max(c, lo + h)
        if pos:
            p = max(p, pos[-1][0] + pos[-1][1] + gap + h)
        pos.append([p, h])
    if pos and pos[-1][0] + pos[-1][1] > hi:            # 右邊超出:由右往左推回
        pos[-1][0] = hi - pos[-1][1]
        for i in range(len(pos) - 2, -1, -1):
            pos[i][0] = min(pos[i][0], pos[i + 1][0] - pos[i + 1][1] - gap - pos[i][1])
    return [p for p, _ in pos]


def _wrap2(s: str) -> tuple[str, str] | None:
    """一行副標折成兩行:優先在最後一個「 · 」,其次最後一個空白;折不了 → None。"""
    for sep in (" · ", " "):
        i = s.rfind(sep)
        if 0 < i < len(s) - len(sep):
            return s[:i].strip(), s[i + len(sep):].strip()
    return None


def _spread(want: list[float], gap: float, lo: float, hi: float) -> list[float]:
    """一維標籤排開:保持順序、間距 ≥ gap,整組盡量對齊原位置,夾在 [lo, hi]。"""
    if not want:
        return []
    pos: list[float] = []
    for x in want:
        pos.append(x if not pos else max(x, pos[-1] + gap))
    shift = (sum(want) - sum(pos)) / len(pos)
    pos = [p + shift for p in pos]
    for i in range(len(pos)):
        pos[i] = max(pos[i], lo if i == 0 else pos[i - 1] + gap)
    if pos[-1] > hi:
        pos[-1] = hi
        for i in range(len(pos) - 2, -1, -1):
            pos[i] = min(pos[i], pos[i + 1] - gap)
    return pos


def _mode_spans(ld, tb, t0, t1):
    """[(相對秒起, 迄, 模式名)](解鎖區間內;相鄰同名合併)。"""
    evs = sorted(((e.t - tb, e.label or "?") for e in (getattr(ld, "events", None) or [])
                  if getattr(e, "kind", "") == "mode"), key=lambda p: p[0])
    cur, out = None, []
    for t, name in evs:
        if t <= t0:
            cur = name
            continue
        if t >= t1:
            break
        out.append((out[-1][1] if out else t0, t, cur or "?"))
        cur = name
    if cur is not None or out:
        out.append((out[-1][1] if out else t0, t1, cur or "?"))
    merged: list[tuple[float, float, str]] = []
    for a, b, n in out:
        if merged and merged[-1][2] == n:
            merged[-1] = (merged[-1][0], b, n)
        elif b > a:
            merged.append((a, b, n))
    return merged


def _drone(ax, x, y, s, ang, color, alpha=1.0, k=1.0, rest=False):
    """側視多旋翼。rest=True:(x, y) = 旋轉後最低點落地、水平置中的位置;否則 (x, y) = 機身中心。"""
    pts = np.array([[-2.0, 0.5], [2.0, 0.5], [-1.05, -0.78], [1.05, -0.78], [-2.75, 0.47], [2.75, 0.47],
                    [-2.12, 0.15], [2.12, 0.15], [0, -0.3], [0, 0.27]])
    base = mtrans.Affine2D().scale(s).rotate_deg(ang)
    if rest:
        p = base.transform(pts)
        off = (x - (p[:, 0].min() + p[:, 0].max()) / 2, y - p[:, 1].min())
    else:
        off = (x, y)
    T = base + mtrans.Affine2D().translate(*off) + ax.transData
    lw = 2.6 * k

    def L(xs, ys, w=lw):
        ax.add_line(Line2D(xs, ys, color=color, lw=w, transform=T, alpha=alpha, solid_capstyle="round", zorder=4))

    def P(patch):
        patch.set_transform(T)
        patch.set_alpha(alpha)
        patch.set_zorder(4)
        ax.add_patch(patch)

    L([-0.9, -2.0], [0.05, 0.18])
    L([0.9, 2.0], [0.05, 0.18])
    L([-0.45, -0.85], [-0.22, -0.78], w=lw * 0.8)
    L([0.45, 0.85], [-0.22, -0.78], w=lw * 0.8)
    L([-1.05, -0.6], [-0.78, -0.78])
    L([0.6, 1.05], [-0.78, -0.78])
    P(mp.FancyBboxPatch((-0.95, -0.25), 1.9, 0.52, boxstyle=mp.BoxStyle("Round", pad=0, rounding_size=0.2),
                        fc=color, ec="none"))
    P(mp.Rectangle((-2.14, 0.15), 0.28, 0.24, fc=color, ec="none"))
    P(mp.Rectangle((1.86, 0.15), 0.28, 0.24, fc=color, ec="none"))
    P(mp.Ellipse((-2.0, 0.47), 1.5, 0.12, fc=color, ec="none"))
    P(mp.Ellipse((2.0, 0.47), 1.5, 0.12, fc=color, ec="none"))
    P(mp.Circle((0.62, -0.32), 0.13, fc=theme.C_MISSION, ec="none"))       # VIO 相機


# ================================================================ 對外
def render_card(rep, logdata, fig) -> dict:
    """把 CrashReport 畫成摘要圖(覆蓋 fig 原本內容)。回傳畫了什麼(kind / headline / tiles / actions / events)。"""
    fig.clf()
    with matplotlib.rc_context(_rc()):
        card = _Card(fig, rep, logdata)
        card.draw()
    return card.info


def save_card_png(rep, logdata, path: str, width_px: int = 1600, height_px: int = 900) -> str:
    """headless 存 PNG(Figure + FigureCanvasAgg,不需要 Qt)。"""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    dpi = 100
    fig = Figure(figsize=(width_px / dpi, height_px / dpi), dpi=dpi)
    FigureCanvasAgg(fig)
    render_card(rep, logdata, fig)
    fig.savefig(path, dpi=dpi, facecolor=BG)
    return path
