"""失事分析 · QuadPlane(ArduPlane + Q_ENABLE)支援:python -m tests.test_crash_quadplane 或 pytest tests/test_crash_quadplane.py

(1) Ctx 對應:CTUN → QTUN(爬升率 m/s → cm/s)、PIDR/P/Y → PIQR/P/Y、Q_ 參數 → Copter 同義名、STAT.isFlying → 落地狀態;
    Copter log 與 Q_ENABLE=0 的固定翼 log 不受影響
(2) 終點:硬撞擊後很久才上鎖(QuadPlane 沒有 CRASH_CHECK)仍判 hard_impact;撞擊後又起飛不算;Copter 撞擊後 EV18 也適用;
    撞擊後按下緊急停止 = 撞擊後的處置不是原因;STAT.isFlying 約 3 s 的固有延遲不算「落地辨識失敗」
(3) 00000017(真實 QuadPlane 失事:QLOITER 油門頂滿仍下沉 → 撞地 → 飛手按緊急停止,13 s 後才上鎖):
    放在 output/00000017.BIN(或環境變數 CRASH_QP_LOG 指定的路徑)才跑,否則略過
"""
from __future__ import annotations

import os
import sys
import types

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import crashkit  # noqa: E402
from test_crash_endstate import anchors_for, build_synth, by_id, check, check_all_ids  # noqa: E402

from core.crash import det_endstate as D  # noqa: E402
from core.crash import engine as E  # noqa: E402
from core.crash.ctx import Ctx  # noqa: E402
from core.crash.types import HIT  # noqa: E402
from core.dflog import LogIndex  # noqa: E402

REAL_17 = os.environ.get("CRASH_QP_LOG") or os.path.join(crashkit.OUT, "00000017.BIN")   # 環境變數可指向別處


# =============================================================== (1) Ctx 對應

def _parm(params: dict) -> dict:
    names = sorted(params)
    return {"t": np.zeros(len(names)), "Name": np.array(names), "Value": np.array([params[n] for n in names], float)}


def _ctx_from(tables: dict, vehicle: str, units: dict | None = None, t_last: float = 30.0) -> Ctx:
    ix = LogIndex.from_tables(tables, vehicle=vehicle, units=units)
    return Ctx(types.SimpleNamespace(index=ix, t_base=0.0, t_last=t_last, events=[]))


def _plane_tables(q_enable: float = 1.0, with_qtun: bool = True) -> dict:
    t = np.arange(0.0, 30.0, 0.1)
    tb = {
        # Plane 的 CTUN:固定翼欄位,VTOL 飛行時推進油門 ThO = 0
        "CTUN": {"t": t, "NavRoll": np.zeros_like(t), "ThO": np.zeros_like(t), "As": np.zeros_like(t)},
        "PIDR": {"t": t, "I": np.zeros_like(t)},          # 固定翼 roll PID(VTOL 時是 0)
        "PIQR": {"t": t, "I": np.full_like(t, 0.38)},     # VTOL roll rate PID
        "STAT": {"t": t, "isFlying": ((t >= 2.0) & (t < 20.0)).astype(float)},
        "PARM": _parm({"Q_ENABLE": q_enable, "Q_M_THST_HOVER": 0.63, "Q_M_SPIN_MIN": 0.15, "Q_A_RAT_RLL_IMAX": 0.5,
                       "Q_PILOT_SPD_UP": 1.5, "Q_LOIT_SPEED": 500.0, "Q_FRAME_CLASS": 1.0}),
    }
    if with_qtun:
        tb["QTUN"] = {"t": t, "ThI": np.full_like(t, 0.6), "ThO": np.full_like(t, 0.6), "ThH": np.full_like(t, 0.63),
                      "Alt": np.full_like(t, 5.0), "CRt": np.full_like(t, -1.5), "DCRt": np.full_like(t, 0.5)}
    return tb


def test_ctx_quadplane_aliases():
    ctx = _ctx_from(_plane_tables(), "plane", units={"QTUN": {"CRt": "m/s", "DCRt": "m/s"}})
    check(ctx.vehicle == "plane" and ctx.quadplane, (ctx.vehicle, ctx.quadplane))
    ct = ctx.table("CTUN")
    check(ct is not None and "ThH" in ct and "NavRoll" not in ct, f"CTUN 應改讀 QTUN:{sorted(ct or {})}")
    check(np.allclose(ct["ThO"], 0.6), "CTUN.ThO 應是 VTOL 升力油門(QTUN.ThO),不是固定翼推進油門")
    check(np.allclose(ct["CRt"], -150.0) and np.allclose(ct["DCRt"], 50.0), "QTUN 爬升率 m/s 要換成 Copter 的 cm/s")
    s = ctx.series("CTUN.CRt")
    check(s is not None and np.allclose(s[1], -150.0), "series('CTUN.CRt') 要和 table 一樣換單位")
    check(ctx.has("CTUN.ThH") and not ctx.has("CTUN.NavRoll"), "has() 也要改讀 QTUN")
    check(np.allclose(ctx.table("PIDR")["I"], 0.38), "PIDR 應改讀 VTOL 的 PIQR(Plane 的 PIDR 是固定翼 PID)")
    for k, v in (("MOT_THST_HOVER", 0.63), ("MOT_SPIN_MIN", 0.15), ("ATC_RAT_RLL_IMAX", 0.5), ("LOIT_SPEED", 500.0),
                 ("PILOT_SPEED_UP", 150.0), ("FRAME_CLASS", 1.0)):
        check(ctx.param(k) is not None and abs(ctx.param(k) - v) < 1e-6, f"參數 {k} = {ctx.param(k)}(預期 {v})")
    check(ctx.land_source() == "stat", ctx.land_source())
    iv = types.SimpleNamespace(t0=0.0, t1=29.9)
    steps = ctx.landed_steps(iv)
    check([s for _, s in steps] == [True, False, True] and abs(steps[1][0] - 2.0) < 0.11 and abs(steps[2][0] - 20.0) < 0.11, steps)
    check(ctx.landed_at(10.0, iv) is False and ctx.landed_at(25.0, iv) is True, "STAT.isFlying 的落地狀態")
    check(ctx.land_lag_s() == 3.0, ctx.land_lag_s())
    print("  CTUN→QTUN(cm/s)、PIDR→PIQR、Q_ 參數→Copter 名、STAT.isFlying→落地階梯(延遲 3 s)")


def test_ctx_copter_and_fixed_wing_unchanged():
    t = np.arange(0.0, 30.0, 0.1)
    cop = _ctx_from({"CTUN": {"t": t, "ThO": np.full_like(t, 0.4), "CRt": np.full_like(t, -30.0)},
                     "EV": {"t": np.array([2.0, 20.0]), "Id": np.array([28.0, 18.0])},
                     "PARM": _parm({"MOT_THST_HOVER": 0.35})}, "copter")
    check(not cop.quadplane and np.allclose(cop.table("CTUN")["CRt"], -30.0), "Copter 的 CTUN 不得改單位")
    check(cop.land_source() == "ev" and cop.land_lag_s() == 0.0, (cop.land_source(), cop.land_lag_s()))
    check(cop.param("MOT_THST_HOVER") == 0.35, cop.param("MOT_THST_HOVER"))
    fw = _ctx_from(_plane_tables(q_enable=0.0, with_qtun=False), "plane")
    check(not fw.quadplane and "NavRoll" in fw.table("CTUN") and fw.param("MOT_THST_HOVER") is None,
          "Q_ENABLE=0 的固定翼:不做 QuadPlane 對應")
    print("  Copter log、Q_ENABLE=0 的固定翼 log 不受影響")


# =============================================================== (2) 終點判定

def _stat(dur: float, flying: list[tuple[float, float]]) -> dict:
    """STAT(5 Hz):flying = [(t_on, t_off)] 期間 isFlying = 1。"""
    t = np.arange(0.0, dur, 0.2)
    f = np.zeros_like(t)
    for a_, b_ in flying:
        f[(t >= a_) & (t < b_)] = 1.0
    return {"t": t, "isFlying": f}


def _qp_case(flying, ev=(), spikes=(), arm=(5.0, 45.0), dur=60.0):
    ctx, iv = build_synth(dur=dur, arm=arm, method=0, spikes=list(spikes), ev=list(ev))
    ctx._tables[("STAT", None)] = _stat(dur, flying)
    ctx.vehicle, ctx.quadplane = "plane", True
    a = anchors_for(ctx)
    fs = D.run(ctx, a)
    check_all_ids(fs, "quadplane")
    return ctx, iv, a, fs


def test_late_disarm_after_impact_is_crash():
    # 撞擊 30 s → 0.4 s 後按緊急停止 → STAT.isFlying=0 33.8 s → 15 s 後才上鎖(在 [t_d−6, t_d+1] 視窗外)
    ctx, iv, a, fs = _qp_case(flying=[(6.0, 33.8)], ev=[(30.4, 54)], spikes=[(30.0, 0.1, 75.0, -1)])
    check(a.end_type == "hard_impact", (a.end_type, a.notes))
    check(a.t_detect is not None and abs(a.t_detect - 33.8) < 0.21, a.t_detect)
    check(a.t_first_hit is not None and abs(a.t_first_hit - 30.0) < 0.1, a.t_first_hit)
    check(any("之後沒有再起飛" in n and "緊急停止" in n for n in a.notes), a.notes)
    stop = [f for f in by_id(fs, "abnormal_disarm_classifier") if f.context.startswith("emergency_stop")]
    check(len(stop) == 1 and stop[0].context == "emergency_stop_after_impact" and stop[0].severity == "high"
          and "不是失事原因" in stop[0].text_zh, [(f.context, f.severity, f.text_zh) for f in stop])
    reasons = E.interval_abnormal_reasons(ctx, iv)
    check(any("緊急停止" in r for r in reasons), reasons)
    print(f"  撞擊 30.0 s、上鎖 45 s → hard_impact,t_detect {a.t_detect:.1f} s;緊急停止標為撞擊後的處置")


def test_impact_then_refly_is_not_end():
    # 同樣的撞擊,但 STAT 顯示 36 s 又起飛、43 s 才落地 → 撞擊不是終點
    ctx, iv, a, fs = _qp_case(flying=[(6.0, 33.8), (36.0, 43.0)], spikes=[(30.0, 0.1, 75.0, -1)])
    check(a.end_type == "normal_landing", (a.end_type, a.notes))
    # 撞擊後 10 s 內沒有宣告落地(STAT 一直是 1)→ 也不是終點
    ctx, iv, a, fs = _qp_case(flying=[(6.0, 43.0)], spikes=[(30.0, 0.1, 75.0, -1)])
    check(a.end_type == "normal_landing", (a.end_type, a.notes))
    print("  撞擊後又起飛 / 10 s 內沒宣告落地 → 不當成終點")


def test_copter_impact_then_land_declared():
    # Copter(EV):撞擊 30 s → EV18 31 s → 45 s 才上鎖 → hard_impact(以前要撞擊在上鎖前 6 s 內)
    ctx, iv = build_synth(dur=60, arm=(5, 45), method=0, spikes=[(30.0, 0.1, 75.0, -1)], ev=[(6.0, 28), (31.0, 18)])
    a = anchors_for(ctx)
    D.run(ctx, a)
    check(a.end_type == "hard_impact" and abs(a.t_detect - 31.0) < 1e-6, (a.end_type, a.t_detect))
    print("  Copter:撞擊後 1 s LAND_COMPLETE、14 s 後才上鎖 → hard_impact")


def test_stat_landing_lag_is_not_unrecognised():
    # 正常觸地(26 m/s²)後 STAT 2.9 s 才變 0(Hero 實測):在 2 s + 3 s 的時限內,不算落地辨識失敗
    ctx, iv, a, fs = _qp_case(flying=[(6.0, 42.9)], spikes=[(40.0, 0.04, 26.0, -1)])
    check(a.end_type == "normal_landing", a.end_type)
    bad = [f for f in by_id(fs, "impact_shock_clusters") if f.context in ("ground_contact_unrecognised", "ground_contact_late")]
    check(not bad, [(f.context, f.text_zh) for f in bad])
    print("  STAT.isFlying 2.9 s 才落地 → 落地辨識正常")


def test_estop_in_air_without_impact():
    ctx, iv, a, fs = _qp_case(flying=[(6.0, 33.8)], ev=[(30.0, 54)])
    stop = [f for f in by_id(fs, "abnormal_disarm_classifier") if f.context.startswith("emergency_stop")]
    check(len(stop) == 1 and stop[0].context == "emergency_stop_in_air" and stop[0].status == HIT
          and stop[0].severity == "critical", [(f.context, f.severity) for f in stop])
    print("  沒有撞擊的空中緊急停止 → critical")


# =============================================================== (3) 真實 QuadPlane 失事

def test_real_00000017():
    if not os.path.exists(REAL_17):
        msg = f"沒有 {REAL_17}(把 00000017.BIN 複製到 output/,或設 CRASH_QP_LOG 指向它)"
        if "pytest" in sys.modules:
            import pytest
            pytest.skip(msg)
        print("  略過:" + msg)
        return
    from core import logio
    rep = E.analyze(logio.load_bin(REAL_17))
    a = rep.anchors
    check(rep.vehicle == "quadplane", rep.vehicle)
    check(rep.end_type == "hard_impact" and rep.verdict == "ranked", (rep.end_type, rep.verdict))
    check(abs(a.t_first_hit - 201.845) < 0.05 and abs(a.t_detect - 205.68) < 0.05, (a.t_first_hit, a.t_detect))
    top = rep.top()
    check(top is not None and top.id == "H_MOTOR_THRUST", top and top.id)
    check(rep.finding("motor_thrust_loss_check").status == HIT, "推力損失(QTUN.ThI ≥ 0.9 仍下沉)要成立")
    check(rep.intervals[0]["abnormal"], rep.intervals[0])
    text = rep.format_text()
    check("QuadPlane" in text and "正常結束" not in text, "報告要標明 QuadPlane、不得寫正常結束")
    print(f"  00000017:{rep.end_type}、第一名 {top.id}、撞擊 {a.t_first_hit:.2f} s、判定 {a.t_detect:.2f} s")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in tests:
        print(f"\n[{fn.__name__}]")
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  !! 失敗:{type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
    print(f"\n{'=' * 60}\n{len(tests) - failed}/{len(tests)} 通過")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
