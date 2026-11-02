"""馬達幾何的分群與 balance 的機型感知(Stage 7):``pid_advisor/frames.py`` + ``pid_advisor/balance.py``。

* **frames(純函式)**:每個已查證的框架(quad / hexa 的 + 與 X)依力臂符號分群、力臂為 0 的馬達不進該組;Quad X 的分群與舊的『|角度| < 90』寫死版本逐顆相同,
  不平衡量的算術與舊版**逐位元**相同(Hero 黃金);空的組回 None;``geometry_block`` 的形狀。
* **合成 log(答案是造資料時決定的)**:多旋翼 hexa X / hexa + / quad X 的前後 / 左右 / 旋向差有已知答案(包含『力臂為 0 的馬達不得進前−後』的辨別力);
  未查證的框架(Octa)只給逐顆統計、``imbalance_us`` 為 ``null``;PWM 範圍後備;直升機明示 N/A;``sink`` 開 == 關。
* **真實 log(缺檔略過)**:log 124 飛行 1(hexa X):6 顆馬達、hover 馬達輸出 1461/1439/1487/1409/1461/1439 µs、spread、steady_hover 加權前−後 / 右−左 / CCW−CW、
  線性混控預測的各馬達偏差與實測 PWM 偏差的相關(**獨立於 FRAMES 的幾何**:測試裡自己寫 HEXA X 的角度與旋向);Hero(QuadPlane quad X)的快速頁基準數字。

依專案規則,本檔匯入硬體攔截 fixture 與審計 hook。
"""

from __future__ import annotations

import ast
import copy
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core import vehicle as V  # noqa: E402
from pid_advisor import api, balance, frames, segments  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
QUAD_X_GEOM = V.FRAMES[(1, 1)]
HEXA_X_GEOM = V.FRAMES[(2, 1)]


# ================================================================ 1. frames.py(純函式)

def test_quad_x_groups_are_the_old_hardcoded_split():
    """舊寫法:前 = |角度| < 90、右 = 角度 > 0、CCW 組;力臂符號分群在 Quad X 上逐顆相同(Hero 黃金不變的前提)。"""
    g = frames.groups_of(QUAD_X_GEOM)
    old_front = tuple(m for m, (a, _s) in frames.QUAD_X.items() if abs(a) < 90)
    old_right = tuple(m for m, (a, _s) in frames.QUAD_X.items() if a > 0)
    old_ccw = tuple(m for m, (_a, s) in frames.QUAD_X.items() if s == "CCW")
    assert (g.front, g.right, g.ccw) == (old_front, old_right, old_ccw) == ((1, 3), (1, 4), (1, 2))
    assert (g.rear, g.left, g.cw) == ((2, 4), (2, 3), (3, 4)) and g.all == (1, 2, 3, 4) and g.no_pitch_arm == () and g.no_roll_arm == ()
    assert balance.QUAD_X is frames.QUAD_X and balance.QUAD_X == {1: (45.0, "CCW"), 2: (-135.0, "CCW"), 3: (-45.0, "CW"), 4: (135.0, "CW")}


def test_hexa_x_groups_by_lever_arm_sign_zero_arm_motors_are_listed_not_grouped():
    """hexa X:M1(+90°)、M2(−90°)在機身正側面,沒有俯仰力臂 → 不進前 / 後;前 = M3、M5(±30°)、後 = M4、M6(±150°)。右 = sin>0 = M1、M4、M5;左 = M2、M3、M6。"""
    g = frames.groups_of(HEXA_X_GEOM)
    assert g.all == (1, 2, 3, 4, 5, 6)
    assert (g.front, g.rear) == ((3, 5), (4, 6)) and g.no_pitch_arm == (1, 2)
    assert (g.right, g.left) == ((1, 4, 5), (2, 3, 6)) and g.no_roll_arm == ()
    assert (g.ccw, g.cw) == ((2, 4, 5), (1, 3, 6))


def test_plus_frames_groups():
    q = frames.groups_of(V.FRAMES[(1, 0)])                                    # quad +:M1 +90° CCW、M2 −90° CCW、M3 0° CW、M4 180° CW
    assert (q.front, q.rear, q.no_pitch_arm) == ((3,), (4,), (1, 2)) and (q.right, q.left, q.no_roll_arm) == ((1,), (2,), (3, 4))
    h = frames.groups_of(V.FRAMES[(2, 0)])                                    # hexa +:0° / 180° 在正前後(沒有橫滾力臂)
    assert (h.front, h.rear, h.no_pitch_arm) == ((1, 4, 5), (2, 3, 6), ()) and (h.right, h.left, h.no_roll_arm) == ((4, 6), (3, 5), (1, 2))


@pytest.mark.parametrize("key", sorted(V.FRAMES))
def test_every_verified_frame_partitions_cleanly(key):
    """每個已查證的框架:前 / 後 / 無俯仰力臂 三者互斥且湊成全部;右 / 左 / 無橫滾力臂 同理;CCW / CW 互斥且湊成全部;全部升序。"""
    g = frames.groups_of(V.FRAMES[key])
    full = set(g.all)
    assert len(g.all) == V.FRAMES[key].n_motors and list(g.all) == sorted(g.all)
    for a, b, z in ((g.front, g.rear, g.no_pitch_arm), (g.right, g.left, g.no_roll_arm)):
        assert set(a) | set(b) | set(z) == full and not (set(a) & set(b)) and not (set(a) & set(z)) and not (set(b) & set(z))
    assert set(g.ccw) | set(g.cw) == full and not (set(g.ccw) & set(g.cw))
    for grp in (g.front, g.rear, g.right, g.left, g.ccw, g.cw, g.no_pitch_arm, g.no_roll_arm):
        assert list(grp) == sorted(grp)
    d = g.as_dict()
    assert set(d) == {"front", "rear", "right", "left", "ccw", "cw", "no_pitch_arm", "no_roll_arm"} and all(isinstance(v, list) for v in d.values())


def _old_quad_x_imbalance(mean: dict[int, float]) -> dict:
    """舊的 Quad X 寫死版本(Stage 7 之前的 ``balance._balance_one``),原樣搬進來當對照。"""
    front = [m for m, (a, _s) in frames.QUAD_X.items() if abs(a) < 90]
    rear = [m for m in frames.QUAD_X if m not in front]
    right = [m for m, (a, _s) in frames.QUAD_X.items() if a > 0]
    left = [m for m in frames.QUAD_X if m not in right]
    ccw = [m for m, (_a, s) in frames.QUAD_X.items() if s == "CCW"]
    cw = [m for m in frames.QUAD_X if m not in ccw]
    avg = lambda ms: float(np.mean([mean[m] for m in ms]))  # noqa: E731
    return {"front_minus_rear": avg(front) - avg(rear), "right_minus_left": avg(right) - avg(left), "ccw_minus_cw": avg(ccw) - avg(cw),
            "mean_all": avg(list(frames.QUAD_X)), "spread_max_minus_min": max(mean.values()) - min(mean.values()), "note": frames.IMBALANCE_NOTE}


def test_quad_x_imbalance_is_bitwise_the_old_arithmetic():
    rng = np.random.default_rng(7)
    g = frames.groups_of(QUAD_X_GEOM)
    for _ in range(200):
        mean = {m: float(x) for m, x in zip((1, 2, 3, 4), rng.uniform(1000, 2000, 4), strict=True)}
        assert frames.imbalance(mean, g) == _old_quad_x_imbalance(mean)                    # == 對浮點是『逐位元相同』(沒有 NaN)
    assert list(frames.imbalance({1: 1, 2: 2, 3: 3, 4: 4}, g)) == [*frames.IMBALANCE_KEYS, "note"]


def test_hexa_x_imbalance_known_answer_and_the_zero_arm_motors_do_not_leak_into_front_rear():
    g = frames.groups_of(HEXA_X_GEOM)
    # M1 / M2 極端:前−後 必須是 0(它們沒有俯仰力臂);右−左 = (M1 + M4 + M5)/3 − (M2 + M3 + M6)/3
    imb = frames.imbalance({1: 1700.0, 2: 1300.0, 3: 1500.0, 4: 1500.0, 5: 1500.0, 6: 1500.0}, g)
    assert imb["front_minus_rear"] == 0.0 and imb["right_minus_left"] == pytest.approx(400.0 / 3) and imb["ccw_minus_cw"] == pytest.approx(-400.0 / 3)
    assert imb["spread_max_minus_min"] == 400.0 and imb["mean_all"] == 1500.0
    ramp = frames.imbalance({m: 1450.0 + 15 * (m - 1) for m in range(1, 7)}, g)
    assert (ramp["front_minus_rear"], ramp["right_minus_left"], ramp["ccw_minus_cw"], ramp["spread_max_minus_min"], ramp["mean_all"]) == (-15.0, -5.0, 5.0, 75.0, 1487.5)


def test_imbalance_with_an_empty_group_is_none():
    g = frames.MotorGroups(all=(1, 2), front=(1,), rear=(), right=(), left=(2,), ccw=(1,), cw=(2,), no_pitch_arm=(2,), no_roll_arm=(1,))
    imb = frames.imbalance({1: 1500.0, 2: 1600.0}, g)
    assert imb["front_minus_rear"] is None and imb["right_minus_left"] is None and imb["ccw_minus_cw"] == -100.0 and imb["spread_max_minus_min"] == 100.0


def test_geometry_source_and_block():
    assert frames.geometry_source(QUAD_X_GEOM) == frames.QUAD_X_SOURCE == "874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:592-602"        # Hero 黃金的舊字串
    assert frames.geometry_source(HEXA_X_GEOM) == HEXA_X_GEOM.source and "780-805" in HEXA_X_GEOM.source and frames.geometry_source(None) is None
    blk = frames.geometry_block(HEXA_X_GEOM)
    assert blk["verified"] and blk["name"] == "hexa X" and blk["frame_class"] == 2 and blk["frame_type"] == 1 and list(blk["motors"]) == ["1", "2", "3", "4", "5", "6"]
    assert blk["motors"]["1"] == {"angle_deg": 90.0, "direction": "CW", "front_arm": 0.0, "right_arm": 1.0}
    assert blk["motors"]["3"]["front_arm"] == pytest.approx(0.866025) and blk["motors"]["3"]["right_arm"] == pytest.approx(-0.5) and blk["groups"]["no_pitch_arm"] == [1, 2]
    json.dumps(blk)
    unk = frames.geometry_block(None)
    assert unk["verified"] is False and "未查證" in unk["reason"]
    assert "沒有俯仰力臂" in frames.describe_groups(frames.groups_of(HEXA_X_GEOM)) and "沒有橫滾力臂" not in frames.describe_groups(frames.groups_of(HEXA_X_GEOM))


def test_frames_module_is_pure():
    """frames.py 只匯入標準庫、numpy 與 core.vehicle;沒有 DataFlashLog、沒有 mavutil、沒有檔案 / 連線入口。"""
    tree = ast.parse((ROOT / "pid_advisor" / "frames.py").read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add((n.module or "").split(".")[0] if not n.level else ".")
    assert mods <= {"__future__", "collections", "dataclasses", "typing", "numpy", "core"}, mods
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"mavutil", "DataFlashLog", "open", "Path", "LogIndex"}, names                          # 程式碼裡(不看說明文字)沒有讀 log / 開檔的名稱


# ================================================================ 2. 合成 log(答案是造資料時決定的)

@pytest.fixture(scope="module")
def logs(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("frames")
    return {
        "hexa_ramp": dfsynth.make_copter_flight(d / "hexa_ramp.BIN"),                                                      # hexa X,馬達 1450 + 15·i
        "hexa_zero_arm": dfsynth.make_copter_flight(d / "hexa_zero_arm.BIN", motor_us=(1700, 1300, 1500, 1500, 1500, 1500)),   # M1 / M2 極端
        "hexa_plus": dfsynth.make_copter_flight(d / "hexa_plus.BIN", frame_type=0),
        "quad_x": dfsynth.make_copter_flight(d / "quad_x.BIN", frame_class=1, frame_type=1),                               # 4 顆馬達的框架,SERVO5/6 多對了兩顆
        "octa": dfsynth.make_copter_flight(d / "octa.BIN", frame_class=3),                                                 # 幾何未查證
        "heli": dfsynth.make_copter_flight(d / "heli.BIN", frame_class=6),                                                  # 傳統直升機:不支援
        "quadplane": dfsynth.make_flight(d / "quadplane.BIN"),
    }


def _bal(path: Path, **kw) -> dict:
    with DataFlashLog(path) as log:
        return balance.analyze(log, **kw)


def _imb(res: dict, label: str) -> dict:
    return next(w for w in res["windows"] if w["label"] == label)["imbalance_us"]


def test_hexa_x_lists_all_six_motors_and_groups_them(logs):
    res = _bal(logs["hexa_ramp"])
    assert res["vehicle"]["kind"] == "copter" and res["motor_channels"] == {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6} and res["limitations"] == []
    assert res["frame"] == {"FRAME_CLASS": 2, "FRAME_TYPE": 1, "frame_text": "hexa X", "geometry_verified": True}
    assert res["geometry"]["verified"] and res["geometry"]["groups"]["front"] == [3, 5] and res["geometry"]["groups"]["no_pitch_arm"] == [1, 2]
    assert res["geometry_source"] == HEXA_X_GEOM.source and res["pwm_range"] == {"lo": 1000, "hi": 2000, "source": "MOT_PWM_MIN/MAX", "per_channel": None}
    w = next(x for x in res["windows"] if x["label"] == "steady_hover")
    assert sorted(w["motors"]) == [1, 2, 3, 4, 5, 6] and w["motors"][6]["channel"] == 6 and w["motors"][6]["mean_us"] == pytest.approx(1525.0)
    assert w["motors"][6]["mean_frac"] == pytest.approx(0.525) and "imbalance_us" in w
    i = _imb(res, "steady_hover")
    assert (i["front_minus_rear"], i["right_minus_left"], i["ccw_minus_cw"], i["spread_max_minus_min"], i["mean_all"]) == (-15.0, -5.0, 5.0, 75.0, 1487.5)
    agg = res["steady_hover_weighted"]
    assert agg["n_segments"] == 2 and agg["imbalance_us"]["front_minus_rear"] == pytest.approx(-15.0) and agg["terms"]["roll_I_mean"] == pytest.approx(0.002, abs=1e-6)


def test_hexa_x_zero_arm_motors_do_not_enter_front_minus_rear(logs):
    i = _imb(_bal(logs["hexa_zero_arm"]), "steady_hover")
    assert i["front_minus_rear"] == 0.0                                                             # M1 = 1700、M2 = 1300 都沒有俯仰力臂
    assert i["right_minus_left"] == pytest.approx(400.0 / 3) and i["ccw_minus_cw"] == pytest.approx(-400.0 / 3) and i["spread_max_minus_min"] == 400.0


def test_hexa_plus_and_quad_x_on_a_copter(logs):
    p = _bal(logs["hexa_plus"])
    assert p["geometry"]["name"] == "hexa +" and p["geometry"]["groups"]["no_roll_arm"] == [1, 2] and p["frame"]["FRAME_TYPE"] == 0
    i = _imb(p, "steady_hover")
    assert (i["front_minus_rear"], i["right_minus_left"], i["ccw_minus_cw"]) == (-5.0, 15.0, 5.0)    # 前 = M1、M4、M5;右 = M4、M6
    q = _bal(logs["quad_x"])
    assert q["geometry"]["name"] == "quad X" and q["geometry_source"] == frames.QUAD_X_SOURCE and sorted(q["windows"][0]["motors"]) == [1, 2, 3, 4]
    assert any("Motor[5, 6]" in x and "沒有的" in x for x in q["limitations"])                          # SERVO5/6 多對了兩顆:載明、不進分群
    i = _imb(q, "steady_hover")
    assert (i["front_minus_rear"], i["right_minus_left"], i["ccw_minus_cw"], i["spread_max_minus_min"]) == (-15.0, 0.0, -30.0, 45.0)


def test_unverified_frame_gives_per_motor_stats_and_null_imbalance(logs):
    res = _bal(logs["octa"])
    assert res["frame"]["geometry_verified"] is False and res["geometry"]["verified"] is False and res["geometry_source"] is None
    assert any("幾何未查證" in x and "FRAME_CLASS=3" in x for x in res["limitations"]) and not any("Quad" in x for x in res["limitations"])
    assert res["windows"] and all(w["imbalance_us"] is None for w in res["windows"]) and "steady_hover_weighted" not in res
    assert sorted(res["windows"][0]["motors"]) == [1, 2, 3, 4, 5, 6] and res["windows"][0]["motors"][1]["mean_us"] == pytest.approx(1450.0)      # 逐顆統計照給
    md = balance.to_report(res)
    assert "未查證" in md and "M6" in md


def test_copter_wording_is_vehicle_neutral(logs):
    """舊輸出的『VTOL 區段』『Q_FRAME_CLASS』『不是 Quad／X』對多旋翼是錯的;新輸出用『飛行區段』與 FRAME_CLASS。"""
    res = _bal(logs["hexa_ramp"])
    txt = json.dumps(res, ensure_ascii=False) + balance.to_report(res)
    for stale in ("VTOL", "Q_FRAME", "Q_M_", "不是 Quad", "PIQ", "qtun"):
        assert stale not in txt, stale
    assert [w["label"] for w in res["windows"]][2:] == ["飛行區段：STABILIZE", "飛行區段：LOITER", "飛行區段：LAND"]
    assert set(res["windows"][0]["terms"]) >= {"ctun_tho_mean", "ctun_thh_mean", "roll_I_mean"}
    md = balance.to_report(res)
    assert "| M1 | M2 | M3 | M4 | M5 | M6 |" in md and "前 M3、M5｜後 M4、M6" in md and "M1、M2 在機身正側面，沒有俯仰力臂" in md and "機型：多旋翼 hexa X" in md


def test_quadplane_output_shape_is_the_legacy_one(logs):
    """QuadPlane quad X:沒有 geometry / pwm_range 這些新鍵(Hero 黃金);只有頂層 vehicle 是新的。"""
    res = _bal(logs["quadplane"])
    assert "geometry" not in res and "pwm_range" not in res and res["frame"] == {"Q_FRAME_CLASS": 1.0, "Q_FRAME_TYPE": 1.0, "quad_x": True}
    assert res["geometry_source"] == frames.QUAD_X_SOURCE and res["vehicle"]["kind"] == "quadplane"
    assert [w["label"] for w in res["windows"]][-2:] == ["VTOL 區段：QSTABILIZE", "VTOL 區段：QHOVER"] and set(res["windows"][0]["terms"]) >= {"qtun_tho_mean", "qtun_thh_mean"}
    assert list(res)[:6] == ["file", "sha256", "firmware", "firmware_verified", "vehicle", "geometry_source"]


def test_heli_is_explicitly_not_applicable(logs):
    """傳統直升機:資料齊全但機型不支援 → 明示 N/A 與原因(不拿多旋翼的假設去分析);md 說『無法分析』。"""
    res = _bal(logs["heli"])
    assert res["vehicle"]["kind"] == "heli" and res["unsupported"] is True and "傳統直升機" in res["error"] and res["windows"] == []
    assert "無法分析" in balance.to_report(res)


def test_pwm_range_falls_back_to_servo_min_max_for_a_copter():
    """多旋翼的 MOT_PWM_MIN/MAX 沒設(0)→ 退到各馬達通道的 SERVOn_MIN/MAX,並載明來源;兩者都沒有 → 不給比例。QuadPlane 不走後備(沿用現行)。"""
    prof = V.detect(V.facts_from_params({"FRAME_CLASS": 2.0, "FRAME_TYPE": 1.0, "ATC_RAT_RLL_P": 0.1}))
    assert prof.kind == "copter"
    chans = {1: 1, 2: 2}
    ok = balance._pwm_range({"MOT_PWM_MIN": 1100.0, "MOT_PWM_MAX": 2000.0}, prof, chans, (1, 2))
    assert (ok["lo"], ok["hi"], ok["source"]) == (1100.0, 2000.0, "MOT_PWM_MIN/MAX")
    fb = balance._pwm_range({"MOT_PWM_MIN": 0.0, "MOT_PWM_MAX": 0.0, "SERVO1_MIN": 1000.0, "SERVO1_MAX": 1900.0, "SERVO2_MIN": 1100.0, "SERVO2_MAX": 1900.0}, prof, chans, (1, 2))
    assert fb["per_channel"] == {1: (1000.0, 1900.0), 2: (1100.0, 1900.0)} and "SERVOn_MIN/MAX" in fb["source"]
    assert balance._frac_range(fb, 1) == (1000.0, 1900.0) and balance._frac_range(fb, 3) is None
    none = balance._pwm_range({"MOT_PWM_MIN": 0.0, "MOT_PWM_MAX": 0.0}, prof, chans, (1, 2))
    assert none["source"] is None and balance._frac_range(none, 1) is None
    qp = V.detect(V.facts_from_params({"Q_ENABLE": 1.0, "Q_A_RAT_RLL_P": 0.1}))
    assert balance._pwm_range({"Q_M_PWM_MIN": 0.0, "Q_M_PWM_MAX": 0.0, "SERVO1_MIN": 1000.0, "SERVO1_MAX": 1900.0}, qp, chans, (1, 2))["source"] is None


def test_balance_series_sink_is_a_pure_side_channel(logs):
    """sink 開 == sink 關(JSON 逐位元相同);sink 裡是實際用來算的馬達輸出時間序列(唯讀;沒降採樣時與 JSON 的平均完全一致,降採樣時含頭尾、不超過 max_points)。"""
    for key in ("hexa_ramp", "quadplane", "octa"):
        off = _bal(logs[key])
        small, big = api.SeriesSink(max_points=50), api.SeriesSink(max_points=100_000)
        on_small, on_big = _bal(logs[key], sink=small), _bal(logs[key], sink=big)
        assert json.dumps(on_small, ensure_ascii=False) == json.dumps(off, ensure_ascii=False) == json.dumps(on_big, ensure_ascii=False), key
        want_keys = [("balance", i) for i in range(len(off["windows"]))]
        assert small.keys() == big.keys() == want_keys and len(big) == len(off["windows"])
        for i, w in enumerate(off["windows"]):
            sm, bg = small.get(("balance", i)), big.get(("balance", i))
            assert bg["meta"]["label"] == w["label"] and bg["meta"]["t0"] == w["t0"] and bg["meta"]["t1"] == w["t1"] and bg["meta"]["motors"] == sorted(w["motors"])
            assert bg["meta"]["n"] == bg["meta"]["n_full"] > 50 and 2 <= sm["meta"]["n"] <= 50 and sm["meta"]["n_full"] == bg["meta"]["n_full"]
            for m, st in w["motors"].items():
                full, sub = bg["arrays"][f"M{m}"], sm["arrays"][f"M{m}"]
                assert not full.flags.writeable and not sub.flags.writeable and full.size == bg["arrays"]["t"].size and sub.size == sm["arrays"]["t"].size
                assert float(full.mean()) == st["mean_us"]                                    # 沒降採樣:就是算平均用的那組陣列
                assert sub[0] == full[0] and sub[-1] == full[-1] and sm["arrays"]["t"][-1] == bg["arrays"]["t"][-1]


def test_balance_does_not_write_into_the_readers_arrays(logs, monkeypatch):
    """讀取器回傳唯讀 view;分析器若原地修改輸入會立刻 ValueError。再用『可寫的拷貝』重跑:結果相同(沒有隱性依賴唯讀)。"""
    base = _bal(logs["hexa_ramp"])
    orig = DataFlashLog.read

    def writable(self, name, fields=None, *, physical=False):
        return {k: np.array(v) for k, v in orig(self, name, fields, physical=physical).items()}

    monkeypatch.setattr(DataFlashLog, "read", writable)
    assert json.dumps(_bal(logs["hexa_ramp"]), ensure_ascii=False) == json.dumps(base, ensure_ascii=False)


def test_balance_cli_on_a_copter(logs, tmp_path):
    assert main(["balance", str(logs["hexa_ramp"]), "--out", str(tmp_path / "o")]) == 0
    data = json.loads((tmp_path / "o" / "balance.json").read_text(encoding="utf-8"))
    assert data["vehicle"]["kind"] == "copter" and data["geometry"]["name"] == "hexa X"
    assert main(["balance", str(logs["hexa_ramp"]), "--vehicle", "quadplane", "--out", str(tmp_path / "q")]) == 0        # 手動改判:照 QuadPlane 讀 Q_FRAME_* → 這份多旋翼 log 沒有 → 幾何未查證
    forced = json.loads((tmp_path / "q" / "balance.json").read_text(encoding="utf-8"))
    assert forced["vehicle"]["kind"] == "quadplane" and forced["vehicle"]["overridden"] is True
    assert forced["geometry"]["verified"] is False and all("imbalance_us" not in w for w in forced["windows"]) and any("幾何未查證" in x for x in forced["limitations"])


# ================================================================ 3. 真實 log(缺檔略過)

#: HEXA X 的幾何:**不從 core.vehicle.FRAMES 讀**,依 AP_MotorsMatrix 的 roll_factor = cos(angle + 90°)、pitch_factor = cos(angle)、CCW = +1 另寫一份,
#: 用實際的 RATE.xOut 與 RCOU 差動驗證 FRAMES 與分群(獨立的物理驗證)
_HEXA_X_INDEP = {1: (90, "CW"), 2: (-90, "CCW"), 3: (-30, "CW"), 4: (150, "CCW"), 5: (30, "CCW"), 6: (-150, "CW")}

_REAL: dict[str, SimpleNamespace] = {}


def _real124() -> SimpleNamespace:
    path = real_logs.require("124")
    if "124" not in _REAL:
        with DataFlashLog(path) as log:
            seg = segments.segment(log)
            res = balance.analyze(log, seg=copy.deepcopy(seg))
            hover = balance.analyze(log, t0=420.0, t1=600.0, seg=copy.deepcopy(seg))
            rate_t = log.read("RATE", ("ROut", "POut", "YOut"))
            rcou = log.read("RCOU")
            arr = SimpleNamespace(rate_t=rate_t["t"].copy(), out={k: rate_t[k].copy() for k in ("ROut", "POut", "YOut")}, rcou_t=rcou["t"].copy(),
                                  c={i: rcou[f"C{i}"].astype(float) for i in range(1, 7)})
        _REAL["124"] = SimpleNamespace(res=res, hover=hover, arr=arr, seg=seg)
    return _REAL["124"]


def test_real_124_balance_lists_six_motors_in_hexa_x_geometry():
    r = _real124().res
    assert r["vehicle"]["kind"] == "copter" and r["frame"] == {"FRAME_CLASS": 2, "FRAME_TYPE": 1, "frame_text": "hexa X", "geometry_verified": True}
    assert r["motor_channels"] == {m: m for m in range(1, 7)} and r["geometry"]["name"] == "hexa X" and r["geometry"]["groups"]["no_pitch_arm"] == [1, 2]
    assert r["pwm_range"]["lo"] == 1100.0 and r["pwm_range"]["hi"] == 2000.0 and r["pwm_range"]["source"] == "MOT_PWM_MIN/MAX"        # 這台的 MOT_PWM_MIN 是 1100
    assert all(sorted(w["motors"]) == [1, 2, 3, 4, 5, 6] for w in r["windows"]) and len(r["windows"]) == 8
    assert [w["label"] for w in r["windows"]].count("steady_hover") == 6 and r["limitations"] == []
    txt = json.dumps(r, ensure_ascii=False) + balance.to_report(r)
    assert not any(s in txt for s in ("VTOL", "Q_FRAME", "不是 Quad", "PIQ", "qtun"))


def test_real_124_hover_motor_outputs_and_spread():
    """計畫的 hover 馬達輸出 1461/1439/1487/1409/1461/1439 µs 是 [420, 600] s 的平均;spread ≤ 100 µs。"""
    h = _real124().hover["windows"][0]
    assert h["label"] == "指定區間" and [round(h["motors"][m]["mean_us"]) for m in range(1, 7)] == pytest.approx([1461, 1439, 1487, 1409, 1461, 1439], abs=2)
    assert h["imbalance_us"]["spread_max_minus_min"] <= 100.0
    r = _real124().res
    spreads = [w["imbalance_us"]["spread_max_minus_min"] for w in r["windows"]]
    assert 30 < min(spreads) and max(spreads) <= 100.0, spreads                                                # 實測 37.4–84.8 µs
    assert all(w["imbalance_us"] is not None and w["motors"][1]["mean_frac"] == pytest.approx((w["motors"][1]["mean_us"] - 1100.0) / 900.0) for w in r["windows"])


def test_real_124_steady_hover_weighted_imbalance():
    """steady_hover 6 段(489 s)依長度加權:前−後 +33、右−左 +1.8、CCW−CW −20.6 µs(計畫的實測);M1/M2 不進前−後。"""
    agg = _real124().res["steady_hover_weighted"]
    i = agg["imbalance_us"]
    assert agg["n_segments"] == 6 and agg["duration_s"] == pytest.approx(489.0, abs=1.5)
    assert i["front_minus_rear"] == pytest.approx(33.0, abs=1.5) and i["right_minus_left"] == pytest.approx(1.8, abs=0.5) and i["ccw_minus_cw"] == pytest.approx(-20.6, abs=0.5)
    assert agg["terms"]["yaw_out_mean"] == pytest.approx(-0.019, abs=0.003) and agg["terms"]["ctun_thh_mean"] == pytest.approx(0.15, abs=0.01)


def test_real_124_geometry_is_physically_right_independent_of_frames():
    """獨立驗證:用測試自己寫的 hexa X 角度 / 旋向,把各視窗的平均 RATE.ROut / POut / YOut 線性混控成各馬達的預測偏差,與實測 RCOU 平均偏差比——
    8 個視窗 × 6 顆 = 48 個點的相關 ≥ 0.95(實測 0.996;每個視窗 0.98–0.998)。幾何錯了(例如把 M1/M2 放進前−後)相關會明顯下降。"""
    r, a = _real124().res, _real124().arr
    roll_f = {m: -np.sin(np.radians(ang)) for m, (ang, _d) in _HEXA_X_INDEP.items()}
    pitch_f = {m: np.cos(np.radians(ang)) for m, (ang, _d) in _HEXA_X_INDEP.items()}
    yaw_f = {m: (1.0 if d == "CCW" else -1.0) for m, (_ang, d) in _HEXA_X_INDEP.items()}
    pred_all, meas_all = [], []
    for w in r["windows"]:
        mo = (a.rate_t >= w["t0"]) & (a.rate_t <= w["t1"])
        ro, po, yo = (float(np.mean(a.out[k][mo])) for k in ("ROut", "POut", "YOut"))
        pred = np.array([roll_f[m] * ro + pitch_f[m] * po + yaw_f[m] * yo for m in range(1, 7)])
        meas = np.array([w["motors"][m]["mean_us"] for m in range(1, 7)])
        c = float(np.corrcoef(pred - pred.mean(), meas - meas.mean())[0, 1])
        assert c > 0.9, (w["label"], c)
        pred_all += list(pred - pred.mean())
        meas_all += list(meas - meas.mean())
    assert float(np.corrcoef(pred_all, meas_all)[0, 1]) >= 0.95
    # 同一份幾何的符號:pitch I 為正(機頭持續被推向同一邊)→ 前馬達(M3、M5)高於後馬達(M4、M6);yaw I 為負 → CW 組高於 CCW 組
    agg = _real124().res["steady_hover_weighted"]
    assert agg["terms"]["pitch_I_mean"] > 0 and agg["imbalance_us"]["front_minus_rear"] > 0
    assert agg["terms"]["yaw_I_mean"] < 0 and agg["imbalance_us"]["ccw_minus_cw"] < 0


def test_real_hero_quad_x_quick_page_numbers_are_unchanged():
    """Hero(QuadPlane quad X)的快速頁基準:steady_hover 3 段共 26.2 s、前−後 −156 / 右−左 +117 / CCW−CW −53 / spread 273 µs、I −0.151/−0.191/−0.090;
    輸出形狀是現行的(沒有 geometry),比黃金檔更直接的一組數字。"""
    with DataFlashLog(real_logs.require("hero")) as log:
        r = balance.analyze(log)
    assert r["vehicle"]["kind"] == "quadplane" and "geometry" not in r and r["motor_channels"] == {1: 9, 2: 10, 3: 11, 4: 12}
    hov = [(round(w["t0"], 1), round(w["t1"], 1)) for w in r["windows"] if w["label"] == "steady_hover"]
    assert hov == [(135.8, 143.9), (148.7, 155.4), (283.6, 295.0)]
    agg = r["steady_hover_weighted"]
    assert agg["duration_s"] == pytest.approx(26.2, abs=0.05)
    assert [round(agg["imbalance_us"][k]) for k in ("front_minus_rear", "right_minus_left", "ccw_minus_cw", "spread_max_minus_min")] == [-156, 117, -53, 273]
    assert [round(agg["terms"][k], 3) for k in ("roll_I_mean", "pitch_I_mean", "yaw_I_mean")] == [-0.151, -0.191, -0.090]


def test_real_bench_log_balance_runs_with_exit_code_zero(tmp_path):
    """從未解鎖的地面 log(120):balance 不當機、零 steady_hover,但逐顆輸出照給(沒有飛行區段時不編造)。"""
    path = real_logs.require("120")
    assert main(["balance", str(path), "--out", str(tmp_path / "b")]) == 0
    data = json.loads((tmp_path / "b" / "balance.json").read_text(encoding="utf-8"))
    assert data["vehicle"]["kind"] == "copter" and data["windows"] == [] and "steady_hover_weighted" not in data
