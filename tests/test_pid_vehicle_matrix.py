"""機型矩陣(計畫第 4 節)的 inventory / segments 部分:每種機型看到的分析需求表、``vehicle`` 鍵、``--vehicle`` 覆寫、不支援機型的處理。

* QuadPlane 的需求表是**同一個** ``ANALYSIS_NEEDS`` dict 物件(標籤『VTOL rate 追蹤（C）』等不變,Hero 黃金釘住);
* 多旋翼:中性標籤、``CTUN`` / ``PIDx``、起降事件 EV;『轉換（H）』列是 N/A(明示,不默默略過);不再出現『非 ArduPlane』的限制;
* 不支援的機型(固定翼、直升機、未知):census 與模式照給,其餘列 N/A 並附機型的原因;segments 走現行(Plane)路徑,直升機用同一份 ArduCopter 的模式表;
* ``vehicle`` 鍵:inventory 在每個 .bin 項目裡、segments 在頂層,內容是 ``VehicleProfile.to_dict()``;``--vehicle copter|quadplane`` 手動改判。

rate(Stage 7,第 4 節)的矩陣:視窗(多旋翼 = 解鎖 ∩ 空中 ∩ 非特殊模式、不用 RATE 連續性)、PIDx / CTUN、單位字句、N/A、sink、compare 的油門鍵家族;balance 的矩陣在 ``test_pid_frames.py``;
yaw / params / compare 的機型矩陣(compare 的 vehicle 鍵與跨機型拒絕、params 的 --vehicle、CAPS)在第 5 節(Stage 8);yaw 的 Copter 數值與真實 log 分別在 test_pid_yawloop / test_pid_copter_real。本檔用合成 log(``dfsynth``),Hero 與 124 的真實 log 數字在 ``test_pid_windows.py`` 與本檔最後一節。
"""

from __future__ import annotations

import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core import vehicle as V  # noqa: E402
from pid_advisor import api, compare, firmware, inventory, rate, segments, yawloop  # noqa: E402
from pid_advisor import windows as winmod  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

#: 現行 QuadPlane 的標籤(一個字都不能變:Hero 的 inventory 黃金釘住)
QUADPLANE_LABELS = ["模式與事件切段", "VTOL rate 追蹤（C）", "VTOL PID 各項與 LIMIT 旗標（C）", "VTOL 姿態（D）", "VTOL 垂直（E）", "VTOL 水平（F）", "振動（A）",
                    "陀螺頻譜（B，需 batch sampler 或 raw IMU）", "馬達輸出與限制（A／E）", "電池與壓降（A）", "轉換（H）", "估測（A）"]
COPTER_LABELS = ["模式與事件切段", "rate 追蹤（C）", "PID 各項與 LIMIT 旗標（C）", "姿態（D）", "垂直（E）", "水平（F）", "振動（A）", "陀螺頻譜（B，需 batch sampler 或 raw IMU）",
                 "馬達輸出與限制（A／E）", "電池與壓降（A）", "估測（A）", "轉換（H）"]


@pytest.fixture(scope="module")
def logs(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("matrix")
    return {
        "quadplane": dfsynth.make_flight(d / "quad.BIN"),
        "copter": dfsynth.make_copter_flight(d / "copter.BIN"),
        "plane": dfsynth.make_flight(d / "plane.BIN", include={"VER", "MSG", "RATE", "MODE", "ARM", "STAT"}),     # ArduPlane 韌體、沒有 Q_ENABLE / Q_A_ / PIQR / QTUN → 固定翼
        "unknown": dfsynth.make_flight(d / "unknown.BIN", include={"RATE", "MODE", "ARM", "STAT"}),             # 沒有任何韌體或機型證據
    }


def _profile(path: Path) -> V.VehicleProfile:
    with DataFlashLog(path) as log:
        return log.profile


# ================================================================ 1. 需求表

def test_needs_tables_by_vehicle(logs):
    q, c = _profile(logs["quadplane"]), _profile(logs["copter"])
    assert (q.kind, c.kind) == ("quadplane", "copter")
    assert inventory.needs_for(q) is inventory.ANALYSIS_NEEDS and inventory.needs_for(None) is inventory.ANALYSIS_NEEDS      # 同一個 dict 物件
    assert list(inventory.ANALYSIS_NEEDS) == QUADPLANE_LABELS
    assert inventory.needs_for(c) is inventory.COPTER_ANALYSIS_NEEDS and [*inventory.COPTER_ANALYSIS_NEEDS, *inventory.COPTER_NA] == COPTER_LABELS
    assert all("VTOL" not in k for k in COPTER_LABELS)
    msgs = {m for rows in inventory.COPTER_ANALYSIS_NEEDS.values() for m, _f in rows}
    assert {"CTUN", "PIDR", "PIDP", "PIDY", "PIDA", "EV"} <= msgs and not msgs & {"QTUN", "PIQR", "PIQP", "PIQY", "PIQA", "STAT"}
    assert set(inventory.COPTER_NA) == {"轉換（H）"}
    for kind in ("plane", "unknown"):
        assert inventory.needs_for(_profile(logs[kind])) == {}
    assert _profile(logs["plane"]).kind == "plane" and _profile(logs["unknown"]).kind == "unknown"


def test_quadplane_inventory_rows_are_unchanged(logs):
    inv = inventory.inventory_bin(logs["quadplane"])
    assert list(inv["analyses"]) == QUADPLANE_LABELS
    assert all(set(a) <= {"ok", "missing", "note"} for a in inv["analyses"].values())              # 沒有新的欄位(na)
    assert inv["analyses"]["VTOL rate 追蹤（C）"]["ok"] and inv["analyses"]["轉換（H）"]["ok"] is False
    assert inv["vehicle"]["kind"] == "quadplane" and inv["vehicle"]["firmware"]["vehicle"] == "ArduPlane"
    md = inventory.to_report({"files": [inv], "n_files": 1})
    assert "N/A" not in md and "| VTOL rate 追蹤（C） | 是 |" in md


def test_copter_inventory_rows(logs):
    inv = inventory.inventory_bin(logs["copter"])
    a = inv["analyses"]
    assert list(a) == COPTER_LABELS
    for k in ("模式與事件切段", "rate 追蹤（C）", "PID 各項與 LIMIT 旗標（C）", "姿態（D）", "垂直（E）", "振動（A）", "電池與壓降（A）", "估測（A）"):
        assert a[k]["ok"] and a[k]["missing"] == [] and not a[k].get("na"), k                          # 合成 Copter log 有 EV / CTUN / PIDx / RATE …
    assert a["轉換（H）"] == {"ok": False, "na": True, "missing": [], "note": "N/A：多旋翼沒有 VTOL／固定翼轉換"}
    assert a["水平（F）"]["ok"] is False and any("PSCN" in m for m in a["水平（F）"]["missing"])
    text = json.dumps(inv, ensure_ascii=False)
    assert "非 ArduPlane" not in text and "VTOL" not in json.dumps(list(a), ensure_ascii=False)
    assert {m["name"] for m in inv["modes"]} == {"STABILIZE", "LOITER", "LAND"}
    md = inventory.to_report({"files": [inv], "n_files": 1})
    assert "| 轉換（H） | N/A | N/A：多旋翼沒有 VTOL／固定翼轉換 |" in md and "| rate 追蹤（C） | 是 |" in md


def test_copter_inventory_says_what_is_missing(tmp_path):
    """缺 EV(起降事件)→ 『模式與事件切段』不可做、缺 EV;缺 RATE → rate 列缺 RATE;缺 CTUN/PIDA → 垂直列說明缺什麼。"""
    p = dfsynth.make_copter_flight(tmp_path / "noev.BIN", ev_arm=False, ev_flight=False)
    a = inventory.inventory_bin(p)["analyses"]
    assert not a["模式與事件切段"]["ok"] and any("EV" in m for m in a["模式與事件切段"]["missing"])
    p = dfsynth.make_copter_flight(tmp_path / "norate.BIN", include={"VER", "MSG", "PARM", "MODE", "ARM", "CTUN"})
    a = inventory.inventory_bin(p)["analyses"]
    assert not a["rate 追蹤（C）"]["ok"] and any("RATE" in m for m in a["rate 追蹤（C）"]["missing"])
    assert not a["垂直（E）"]["ok"] and any("PIDA" in m for m in a["垂直（E）"]["missing"]) and not any("CTUN" in m for m in a["垂直（E）"]["missing"])


@pytest.mark.parametrize("kind", ["plane", "unknown"])
def test_unsupported_vehicle_gets_census_and_modes_but_no_analysis_rows(logs, kind):
    inv = inventory.inventory_bin(logs[kind])
    prof = inv["vehicle"]
    assert not prof["supported"] and prof["kind"] == kind
    assert inv["messages"] and [m["num"] for m in inv["modes"]] == [17, 18]                          # census 與模式照給
    assert list(inv["analyses"]) == [*inventory.COPTER_ANALYSIS_NEEDS, *inventory.COPTER_NA]
    for name, row in inv["analyses"].items():
        assert row["ok"] is False and row["na"] is True and row["missing"] == [] and row["note"] == prof["reason"], name
    md = inventory.to_report({"files": [inv], "n_files": 1})
    table = md.split("<details>")[0].split("| 分析 |")[1]
    assert prof["reason"] in table and "| 是 |" not in table and "| 否 |" not in table and table.count("| N/A |") == len(inv["analyses"])


# ================================================================ 2. vehicle 鍵與 --vehicle 覆寫

def test_every_bin_product_carries_the_vehicle_key(logs, tmp_path):
    for kind in ("quadplane", "copter"):
        inv = inventory.inventory_bin(logs[kind])
        with DataFlashLog(logs[kind]) as log:
            seg = segments.segment(log)
        for v in (inv["vehicle"], seg["vehicle"]):
            assert v["kind"] == kind and v["supported"] and v["confidence"] == ("medium" if kind == "quadplane" else "high") and v["evidence"] and v["overridden"] is False   # 合成 QuadPlane log 沒有 Q_ENABLE → medium
        assert inv["vehicle"] == seg["vehicle"] == json.loads(json.dumps(_profile(logs[kind]).to_dict()))
    # inventory 一次可以盤點多個檔:vehicle 在每個 .bin 項目裡,不是整份輸出的頂層
    res = inventory.inventory([logs["quadplane"], logs["copter"]])
    assert [f["vehicle"]["kind"] for f in res["files"]] == ["quadplane", "copter"] and "vehicle" not in res
    # 非 .bin 的項目沒有機型
    prm = tmp_path / "x.param"
    prm.write_text("Q_A_RAT_RLL_P,0.1\n", encoding="utf-8")
    assert "vehicle" not in inventory.inventory([prm])["files"][0]


def test_vehicle_override_flows_through_the_cli(logs, tmp_path, capsys):
    out = tmp_path / "ov"
    assert main(["segments", str(logs["copter"]), "--vehicle", "quadplane", "--out", str(out / "a")]) == 0
    a = json.loads((out / "a" / "segments.json").read_text(encoding="utf-8"))
    assert a["vehicle"]["kind"] == "quadplane" and a["vehicle"]["overridden"] is True and a["vehicle"]["confidence"] == "high"
    assert any("手動改判" in e for e in a["vehicle"]["evidence"])
    # 改判成 QuadPlane 就走 QuadPlane 的路徑:用 Plane 的模式表(Copter 的 0 / 5 / 9 變成 MANUAL / FBWA / MODE9,而且標明對照不適用)、flying 看 STAT.isFlying(Copter log 沒有)
    modes = {s["detail"]["name"] for s in a["segments"] if s["kind"] == "mode"}
    assert modes == {f"{n}?（非 ArduPlane，編號對照不適用）" for n in ("MANUAL", "FBWA", "MODE9")} and not [s for s in a["segments"] if s["kind"] == "flying"]
    assert main(["segments", str(logs["quadplane"]), "--vehicle", "copter", "--out", str(out / "b")]) == 0
    b = json.loads((out / "b" / "segments.json").read_text(encoding="utf-8"))
    assert b["vehicle"]["kind"] == "copter" and b["vehicle"]["overridden"] is True
    assert main(["inventory", str(logs["quadplane"]), "--vehicle", "copter", "--out", str(out / "c")]) == 0
    c = json.loads((out / "c" / "inventory.json").read_text(encoding="utf-8"))
    assert c["files"][0]["vehicle"]["kind"] == "copter" and "轉換（H）" in c["files"][0]["analyses"] and "VTOL rate 追蹤（C）" not in c["files"][0]["analyses"]
    for bad in ("plane", "heli", "multicopter"):
        with pytest.raises(SystemExit) as e:
            main(["segments", str(logs["copter"]), "--vehicle", bad, "--out", str(out / "d")])
        assert e.value.code == 2
    capsys.readouterr()
    assert not (out / "d").exists()


def test_vehicle_option_is_offered_by_the_bin_subcommands_only(capsys):
    """讀 .BIN 的五個子指令有 --vehicle;``compare`` 沒有 log 可判(機型來自 rate 結果的 vehicle 鍵)。``params`` 從 Stage 8 起也有(機型由參數名推,可改判),見下面的第 5 節。"""
    from pid_advisor import __main__ as pm
    for cmd in ("inventory", "segments", "rate", "balance", "yaw"):
        with pytest.raises(SystemExit) as e:
            pm.main([cmd, "--help"])
        assert e.value.code == 0 and "--vehicle" in capsys.readouterr().out
    assert pm.VEHICLE_CHOICES == ("copter", "quadplane") and set(pm.VEHICLE_CHOICES) <= set(V.KINDS)
    with pytest.raises(SystemExit) as e:
        pm.main(["compare", "--help"])
    assert e.value.code == 0 and "--vehicle" not in capsys.readouterr().out


def test_heli_uses_the_copter_family_path(logs, tmp_path):
    """直升機(同一份 ArduCopter 韌體)不支援調參,但模式名用 Copter 的表、空中判斷用起降事件(不是 Plane 的表 / STAT.isFlying)。"""
    with DataFlashLog(logs["copter"], vehicle="heli") as log:
        res = segments.segment(log)
        assert log.profile.kind == "heli" and not log.profile.supported
    assert {s["detail"]["name"] for s in res["segments"] if s["kind"] == "mode"} == {"STABILIZE", "LOITER", "LAND"}
    assert [s["detail"]["source"] for s in res["segments"] if s["kind"] == "flying"] == ["EV 28→17/18"]
    inv = inventory.inventory_bin(logs["copter"], vehicle="heli")
    assert inv["vehicle"]["kind"] == "heli" and all(r["na"] for r in inv["analyses"].values())
    assert {m["name"] for m in inv["modes"]} == {"STABILIZE", "LOITER", "LAND"}


def test_plane_and_unknown_keep_the_legacy_segment_path(logs):
    """固定翼 / 未知機型沒有多旋翼的視窗規則:segments 照現行(Plane 表、STAT.isFlying),限制字句照舊——不新增、不吞掉。"""
    for kind in ("plane", "unknown"):
        with DataFlashLog(logs[kind]) as log:
            res = segments.segment(log)
        assert res["vehicle"]["kind"] == kind and not res["vehicle"]["supported"] and not any("EV 28" in x for x in res["limitations"])
        modes = [s["detail"]["name"] for s in res["segments"] if s["kind"] == "mode"]
        want = ["QSTABILIZE", "QHOVER"] if kind == "plane" else ["QSTABILIZE（編號依 874611a，未驗證）", "QHOVER（編號依 874611a，未驗證）"]       # plane 的韌體是已查證的 874611aa;unknown 沒有韌體資訊 → 加註未驗證
        assert modes == want
        assert [s["detail"]["source"] for s in res["segments"] if s["kind"] == "flying"] == ["Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）"]     # STAT.isFlying 路徑
        assert any(s["kind"] == "pid_limit" for s in res["segments"]) is False                          # 這兩個合成 log 沒有 PIQx;重點是沒有誤用 PIDx


# ================================================================ 3. 真實 log

def test_real_hero_inventory_keeps_the_quadplane_rows():
    path = real_logs.require("hero")
    inv = inventory.inventory_bin(path)
    assert list(inv["analyses"]) == QUADPLANE_LABELS and inv["vehicle"]["kind"] == "quadplane" and inv["vehicle"]["frame_text"].endswith("X")
    assert not any(r.get("na") for r in inv["analyses"].values())


def test_real_copter_logs_are_never_labelled_with_the_plane_mode_table():
    for key in ("120", "124"):
        path = real_logs.require(key)
        inv = inventory.inventory_bin(path)
        names = {m["name"] for m in inv["modes"]}
        assert names <= {"STABILIZE", "LOITER", "ALT_HOLD", "LAND"}, (key, names)
        assert not any(("FBWA" in n or "MANUAL" in n or "?" in n) for n in names)
        assert firmware.mode_name(0, firmware.identify(DataFlashLog(path))) != "STABILIZE"           # 沒給 profile 的舊呼叫仍是 Plane 表(只給 profile 才會用 Copter 表)



# ================================================================ 4. Stage 7:rate 的機型矩陣(視窗、PID 訊息、條件鍵、單位字句、N/A、sink、compare)
# balance 的矩陣(馬達幾何、分群、PWM 範圍)在 test_pid_frames.py。

def _rate(path, **kw) -> dict:
    with DataFlashLog(path) as log:
        return rate.analyze(log, **kw)


def _spans(res: dict) -> list[tuple[str, float, float]]:
    return [(w["label"], round(w["t0"], 2), round(w["t1"], 2)) for w in res["windows"]]


def _no_stale_quadplane_wording(res: dict) -> None:
    text = json.dumps(res, ensure_ascii=False) + rate.to_report(res)
    for stale in ("VTOL", "PIQ", "qtun", "Q_A_", "Q 模式", "QTUN"):
        assert stale not in text, stale


def test_copter_rate_windows_are_armed_flying_and_non_excluded_modes(logs):
    """合成 Copter:STABILIZE 0 / LOITER 5 / LAND 9;空中 = EV 28(15 s)→ EV 17(65 s)。解鎖後的地面 5 s(RATE 已在寫)不在視窗內——不用 RATE 連續性。"""
    res = _rate(logs["copter"])
    assert _spans(res) == [("STABILIZE", 15.0, 30.0), ("LOITER", 30.0, 56.0), ("LAND", 56.0, 65.0)]
    assert [w["window_source"] for w in res["windows"]] == [winmod.WINDOW_SRC_EV] * 3 and res["vehicle"]["kind"] == "copter"
    assert list(res)[:5] == ["file", "sha256", "firmware", "firmware_verified", "vehicle"]
    _no_stale_quadplane_wording(res)
    md = rate.to_report(res)
    assert "- 機型：多旋翼 hexa X" in md and "視窗來源：EV 28→17/18" in md and "（VTOL 段" not in md
    rd = _rate(logs["copter"])["windows"][0]["sampling"]["rate_hz"]
    assert rd == pytest.approx(200.0, rel=0.01)


def test_copter_rate_conditions_pid_and_units(logs):
    """油門條件鍵 = ``<thr_msg>_tho_mean``(ctun_*);PID 活動讀 PIDR/PIDP/PIDY(合成 I = 0.002);單位字句不宣稱 4.6.x 原始碼已查證。"""
    w = _rate(logs["copter"])["windows"][1]
    assert {"ctun_tho_mean", "ctun_thh_mean"} <= set(w["conditions"]) and not any(k.startswith("qtun") for k in w["conditions"])
    assert w["conditions"]["ctun_tho_mean"] == pytest.approx(0.15, abs=1e-6) and w["conditions"]["ctun_thh_mean"] == pytest.approx(0.14, abs=1e-6)
    for axis in ("roll", "pitch", "yaw"):
        pid = w["axes"][axis]["pid"]
        assert pid["I_mean"] == pytest.approx(0.002, abs=1e-6) and pid["n"] > 100                       # 讀的是 PIDR/PIDP/PIDY(這個 log 沒有 PIQx)
        assert "原始碼層面未驗證" in w["axes"][axis]["units"] and w["axes"][axis]["fields"][0].startswith("RATE.")
    q = _rate(logs["quadplane"])["windows"][0]
    assert q["axes"]["roll"]["units"] == "deg/s（RATE 的 FMTU；874611a 原始碼 AC_AttitudeControl_Logging.cpp:33-47 以 RAD_TO_DEG 換算）"     # QuadPlane 逐字沿用(Hero 黃金)
    assert {"qtun_tho_mean", "qtun_thh_mean"} <= set(q["conditions"]) and "window_source" not in q and q["axes"]["roll"]["pid"]["I_mean"] == pytest.approx(0.002, abs=1e-6)


def test_copter_rate_excludes_special_modes_and_numbers_repeated_labels(logs, tmp_path, monkeypatch):
    """排除 AUTOTUNE(15)與 TURTLE(28)(增益在變 / 特技);同名的模式視窗第 2 個起加 #n;--modes 只留指定的。"""
    monkeypatch.setattr(dfsynth, "CT_MODES", ((10.0, 0), (20.0, 15), (30.0, 5), (40.0, 28), (50.0, 0), (56.0, 9)))
    p = dfsynth.make_copter_flight(tmp_path / "modes.BIN")
    res = _rate(p)
    assert _spans(res) == [("STABILIZE", 15.0, 20.0), ("LOITER", 30.0, 40.0), ("STABILIZE #2", 50.0, 56.0), ("LAND", 56.0, 65.0)]       # AUTOTUNE 20–30、TURTLE 40–50 不在
    assert [w["label"] for w in _rate(p, modes={"STABILIZE"})["windows"]] == ["STABILIZE", "STABILIZE #2"]
    assert _rate(p, modes={"LOITER"})["segment_limitations"] == _rate(p)["segment_limitations"]               # 合法的模式名:不加註
    with DataFlashLog(p) as log:
        assert log.profile.exclude_modes == frozenset({14, 15, 18, 25, 26, 28})


def test_copter_rate_modes_option_is_checked_against_the_vehicles_own_table(logs):
    """``--modes QHOVER`` 對 Copter 不是模式(同名跨機型不安全):不默默回空,限制字句指名它;QuadPlane 的合法名稱不加註。"""
    res = _rate(logs["copter"], modes={"QHOVER", "LOITER"})
    assert [w["label"] for w in res["windows"]] == ["LOITER"] and any("QHOVER" in x and "不在 ArduCopter 的模式表" in x for x in res["segment_limitations"])
    assert not any("不在" in x for x in _rate(logs["quadplane"], modes={"QHOVER"})["segment_limitations"])
    q_loiter = _rate(logs["quadplane"], modes={"LOITER"})                                           # LOITER 在 Plane 的表裡(定翼模式 12):合法名稱,只是不是 Q 模式 → 沒有視窗,也不加註
    assert q_loiter["windows"] == [] and not any("不在" in x for x in q_loiter["segment_limitations"])


def test_copter_rate_window_source_when_no_landing_events_and_manual_window(logs, tmp_path):
    p = dfsynth.make_copter_flight(tmp_path / "noev.BIN", ev_flight=False)                                  # 沒有起降事件,CTUN 油門 + 高度
    res = _rate(p)
    assert res["windows"] and {w["window_source"] for w in res["windows"]} == {winmod.WINDOW_SRC_THROTTLE}
    man = _rate(logs["copter"], t0=35.0, t1=50.0)
    assert _spans(man) == [("指定區間", 35.0, 50.0)] and man["windows"][0]["window_source"] == winmod.WINDOW_SRC_MANUAL
    assert "未驗證在空中" in rate.to_report(man)


def test_copter_rate_warns_when_the_window_tail_may_be_on_the_ground(tmp_path):
    """FC 沒認出落地(EV 17 / 18 太晚):空中區間尾端含地面段(``segments`` 已有警告)→ 與那個尾端重疊的 rate 視窗加 ``window_note``,不裁切視窗、數字照給。"""
    p = dfsynth.make_copter_flight(tmp_path / "late.BIN", land_ev_delay_s=8.0)
    res = _rate(p)
    assert [w["label"] for w in res["windows"]] == ["STABILIZE", "LOITER", "LAND"] and res["windows"][-1]["t1"] == pytest.approx(69.0)         # 視窗到上鎖為止(沒裁切)
    assert "window_note" not in res["windows"][0] and "window_note" not in res["windows"][1]
    note = res["windows"][-1]["window_note"]
    assert winmod.LANDING_MISSING_SENTENCE in note and "65.0 s 起歸零" in note and "4.0 s" in note
    assert f"**注意**：{note}" in rate.to_report(res)
    ok = _rate(dfsynth.make_copter_flight(tmp_path / "ok.BIN"))
    assert all("window_note" not in w for w in ok["windows"])                                              # 落地偵測正常:沒有警告


def test_copter_rate_without_airborne_evidence_has_no_windows_and_says_so(tmp_path):
    for kw in ({"flight": False}, {"ev_flight": False, "include": {"VER", "MSG", "PARM", "ARM", "MODE", "RATE", "PIDR", "PIDP", "PIDY"}}):
        res = _rate(dfsynth.make_copter_flight(tmp_path / f"g{len(kw)}.BIN", **kw))
        assert res["windows"] == [] and any(winmod.NO_EVIDENCE_SENTENCE in x for x in res["segment_limitations"])
        md = rate.to_report(res)
        assert "沒有解鎖且在空中的非特殊模式區段" in md and "Q 模式" not in md


def test_unsupported_vehicles_get_an_explicit_not_applicable_rate(logs, tmp_path):
    """固定翼 / 直升機 / 未知:資料齊全也不分析(不用錯的假設),輸出 N/A 與機型的原因;缺 RATE 還是先報缺 RATE(資料缺失的字句不變)。"""
    with DataFlashLog(logs["copter"], vehicle="heli") as log:
        heli = rate.analyze(log)
    for res, kind, why in ((_rate(logs["plane"]), "plane", "固定翼"), (_rate(logs["unknown"]), "unknown", "無法判定機型"), (heli, "heli", "傳統直升機")):
        assert res["vehicle"]["kind"] == kind and res["unsupported"] is True and res["windows"] == [] and why in res["error"] and "不支援的機型" in res["error"], kind
        assert "無法分析" in rate.to_report(res) and why in rate.to_report(res)
    norate = dfsynth.make_flight(tmp_path / "norate.BIN", include={"VER", "MSG", "MODE", "ARM", "STAT"})          # 固定翼、又沒有 RATE:先說缺 RATE
    res = _rate(norate)
    assert res["vehicle"]["kind"] == "plane" and "RATE" in res["error"] and "unsupported" not in res


def test_quadplane_rate_windows_are_the_legacy_ones(logs):
    """QuadPlane 沿用 RATE 連續性 + STAT.isFlying;沒有 window_source;標籤就是 Q 模式名。"""
    res = _rate(logs["quadplane"])
    assert [w["label"] for w in res["windows"]] == ["QSTABILIZE", "QHOVER"] and all("window_source" not in w for w in res["windows"])
    with DataFlashLog(logs["quadplane"]) as log:
        seg = segments.segment(log)
        assert [(a, b, lab) for a, b, lab, src in rate.rate_windows(seg, log.read("RATE", ("RDes",))["t"], None, log.profile)] == [(w["t0"], w["t1"], w["label"]) for w in res["windows"]]
        assert all(src is None for *_x, src in rate.rate_windows(seg, log.read("RATE", ("RDes",))["t"], None, log.profile))
        assert rate.window_prefix(log.profile) == "VTOL 區段："


def test_rate_series_sink_is_a_pure_side_channel(logs):
    for key in ("quadplane", "copter"):
        off = _rate(logs[key])
        sink = api.SeriesSink(max_points=100)
        on = _rate(logs[key], sink=sink)
        assert json.dumps(on, ensure_ascii=False) == json.dumps(off, ensure_ascii=False), key
        assert sorted(sink.keys()) == sorted(("rate", w["label"], ax) for w in off["windows"] for ax in ("roll", "pitch", "yaw"))
        for w in off["windows"]:
            for ax in ("roll", "pitch", "yaw"):
                got = sink.get(("rate", w["label"], ax))
                assert set(got["arrays"]) == {"t", "des", "act", "out"} and got["meta"]["unit"] == "deg/s" and got["meta"]["t0"] == w["t0"]
                assert 2 <= got["meta"]["n"] <= 100 and got["meta"]["n_full"] > 100 and not any(a.flags.writeable for a in got["arrays"].values())
                assert got["arrays"]["t"][0] >= w["t0"] and got["arrays"]["t"][-1] <= w["t1"]


def test_rate_does_not_write_into_the_readers_arrays(logs, monkeypatch):
    """讀取器回傳唯讀 view(分析器若原地修改輸入會立刻 ValueError);再用『可寫的拷貝』重跑:結果相同(沒有隱性依賴唯讀)。QuadPlane 與多旋翼各一。"""
    base = {k: json.dumps(_rate(logs[k]), ensure_ascii=False) for k in ("quadplane", "copter")}
    orig = DataFlashLog.read

    def writable(self, name, fields=None, *, physical=False):
        return {k: np.array(v) for k, v in orig(self, name, fields, physical=physical).items()}

    monkeypatch.setattr(DataFlashLog, "read", writable)
    for k in ("quadplane", "copter"):
        assert json.dumps(_rate(logs[k]), ensure_ascii=False) == base[k], k


def test_api_analyze_all_fills_the_sink_without_changing_any_product(logs):
    base = api.analyze_all(logs["copter"])
    sink = api.SeriesSink()
    run = api.analyze_all(logs["copter"], ctx=api.RunContext(sink=sink))
    assert run.ok and base.ok and {s: p.data for s, p in run.products.items()} == {s: p.data for s, p in base.products.items()}
    assert {s: p.md for s, p in run.products.items()} == {s: p.md for s, p in base.products.items()}
    keys = sink.keys()
    assert any(k[0] == "rate" for k in keys) and any(k[0] == "balance" for k in keys) and run.caps["rate"] == "prelim" and run.caps["balance"] == "full"


def test_series_sink_contract():
    s = api.SeriesSink(max_points=10)
    t = np.arange(1000.0)
    s.put(("a", "x y", 1), {"t": t, "v": t * 2}, unit="u")
    got = s.get(("a", "x y", 1))
    assert got["arrays"]["t"][0] == 0.0 and got["arrays"]["t"][-1] == 999.0 and got["meta"] == {"unit": "u", "n_full": 1000, "n": 10} and ("a", "x y", 1) in s and len(s) == 1
    assert np.array_equal(got["arrays"]["v"], got["arrays"]["t"] * 2) and not got["arrays"]["t"].flags.writeable
    t[0] = -5.0                                                                                      # 改原陣列不影響已存的拷貝
    assert s.get(("a", "x y", 1))["arrays"]["t"][0] == 0.0
    s.put(("a", "x y", 1), {"t": np.arange(5.0)})                                                    # 小陣列不降採樣;同 key 覆蓋
    assert s.get(("a", "x y", 1))["meta"] == {"n_full": 5, "n": 5} and s.get(("nope",)) is None
    for bad_key in ("rate", (), (1.5,), ["a"]):
        with pytest.raises(ValueError, match="key"):
            s.put(bad_key, {"t": t})
    with pytest.raises(ValueError, match="等長的一維"):
        s.put(("b",), {"t": np.arange(3.0), "v": np.arange(4.0)})
    with pytest.raises(ValueError, match="等長的一維"):
        s.put(("b",), {})
    with pytest.raises(ValueError, match="max_points"):
        api.SeriesSink(max_points=1)


def test_compare_uses_the_vehicles_throttle_condition_family(logs):
    """油門條件鍵 ``<thr_msg>_tho_mean``:QuadPlane 的比較逐項沿用 qtun_*(Hero 黃金);多旋翼用 ctun_*;舊格式(沒有 vehicle 鍵)看視窗條件。"""
    assert compare.comparability_for("qtun") == compare.COMPARABILITY and list(compare.comparability_for("qtun")) == list(compare.COMPARABILITY)
    cop = compare.comparability_for("ctun")
    assert list(cop) == [k.replace("qtun_", "ctun_") for k in compare.COMPARABILITY] and list(cop.values()) == list(compare.COMPARABILITY.values())
    rc, rq = _rate(logs["copter"]), _rate(logs["quadplane"])
    assert compare.thr_family(rc) == "ctun" and compare.thr_family(rq) == "qtun"
    legacy = json.loads(json.dumps(rc))
    del legacy["vehicle"]
    assert compare.thr_family(legacy) == "ctun"                                                      # 舊格式:從條件鍵認
    legacy_q = json.loads(json.dumps(rq))
    del legacy_q["vehicle"]
    assert compare.thr_family(legacy_q) == "qtun" and compare.thr_family({"windows": []}) == "qtun"
    for res, fam in ((rc, "ctun"), (rq, "qtun")):
        c = compare.compare(res, res)
        assert c["unmatched_before"] == c["unmatched_after"] == [] and all(r["comparable"] for r in c["rows"])
        fields = [x["field"] for x in c["rows"][0]["conditions"]]
        assert f"{fam}_tho_mean" in fields and f"{fam}_thh_mean" in fields and set(c["comparability_thresholds"]) >= {f"{fam}_tho_mean", f"{fam}_thh_mean"}
        assert not any(f.startswith("qtun" if fam == "ctun" else "ctun") for f in fields)
        assert "VTOL" not in compare.to_report(c)
    # 把油門條件改成差很多:Copter 的 ctun 家族會被旗標(不再因為鍵名不對而『未檢查』)
    after = json.loads(json.dumps(rc))
    for w in after["windows"]:
        w["conditions"]["ctun_thh_mean"] *= 2
    c = compare.compare(rc, after)
    assert all("ctun_thh_mean" in r["flagged"] and not r["comparable"] for r in c["rows"])


def test_cli_rate_help_is_not_quadplane_only(capsys):
    from pid_advisor import __main__ as pm
    with pytest.raises(SystemExit):
        pm.main(["rate", "--help"])
    out = capsys.readouterr().out
    flat = "".join(out.split())                                                                     # argparse 會折行
    assert "LOITER,STABILIZE" in flat and "多旋翼的所有姿態模式" in flat and "QHOVER,QSTABILIZE" in flat


# ---------------------------------------------------------------- 真實 log(缺檔略過)

_REAL_RATE: dict[str, tuple[dict, dict]] = {}


def _real_rate(key: str) -> tuple[dict, dict]:
    """(rate 結果, 同一份 log 帶 sink 重跑的結果);每個 log 只算一次。"""
    path = real_logs.require(key)
    if key not in _REAL_RATE:
        with DataFlashLog(path) as log:
            seg = segments.segment(log)
            plain = rate.analyze(log, seg=copy.deepcopy(seg))
            sink = api.SeriesSink()
            with_sink = rate.analyze(log, seg=copy.deepcopy(seg), sink=sink)
        assert json.dumps(plain, ensure_ascii=False) == json.dumps(with_sink, ensure_ascii=False)         # sink 開 == sink 關(真實資料)
        assert len(sink) == 3 * len(plain["windows"])
        _REAL_RATE[key] = (plain, seg)
    return _REAL_RATE[key]


def test_real_124_rate_windows_numbers_and_wording():
    """log 124(hexa X):rate 視窗 = LOITER 348.8–624.6 與 LOITER #2 887.2–1270.3;RMSE 3.38/3.10/2.50(±0.15)、PID I 均值 0.0011/0.0419/−0.0234(±0.01)、
    ctun_tho_mean ≈ ctun_thh_mean ≈ 0.148(±0.01);沒有『(VTOL 段)』、沒有地面視窗;sink 開 == 關(_real_rate 內檢查)。數字另有獨立重算(scratch 驗證:RMSE 3.3831/3.1011/2.5030)。"""
    res, seg = _real_rate("124")
    assert res["vehicle"]["kind"] == "copter" and res["vehicle"]["frame_text"] == "hexa X"
    assert _spans(res)[0][0] == "LOITER" and _spans(res)[0][1:] == pytest.approx((348.8, 624.6), abs=0.1)
    assert _spans(res)[1][0] == "LOITER #2" and _spans(res)[1][1:] == pytest.approx((887.2, 1270.3), abs=0.1) and len(res["windows"]) == 2
    assert all(w["t0"] > 343.4 for w in res["windows"]) and [w["window_source"] for w in res["windows"]] == [winmod.WINDOW_SRC_EV] * 2        # 解鎖前 RATE 就在寫,但沒有地面視窗
    f1 = res["windows"][0]
    assert [f1["axes"][a]["tracking"]["rmse"] for a in ("roll", "pitch", "yaw")] == pytest.approx([3.38, 3.10, 2.50], abs=0.15)
    assert [f1["axes"][a]["pid"]["I_mean"] for a in ("roll", "pitch", "yaw")] == pytest.approx([0.0011, 0.0419, -0.0234], abs=0.01)
    assert f1["conditions"]["ctun_tho_mean"] == pytest.approx(0.148, abs=0.01) and f1["conditions"]["ctun_thh_mean"] == pytest.approx(0.148, abs=0.01)
    assert f1["sampling"]["rate_hz"] == pytest.approx(400.0, rel=0.01) and f1["attitude"]["att_rate_hz"] == pytest.approx(10.0, rel=0.1)       # Copter 的 ATT 只有 10 Hz
    _no_stale_quadplane_wording(res)
    assert any(winmod.LANDING_MISSING_SENTENCE in x for x in res["segment_limitations"])                                                      # 飛行 2:落地偵測缺失,尾端可能含地面段
    f2 = res["windows"][1]
    assert "window_note" not in f1 and winmod.LANDING_MISSING_SENTENCE in f2["window_note"] and "1264.1 s 起歸零" in f2["window_note"]               # 飛行 2:尾端 6.2 s 是地面段 / 翻覆
    assert f2["axes"]["roll"]["tracking"]["rmse"] > 5 * f1["axes"]["roll"]["tracking"]["rmse"]                                                 # 飛行 2 含翻覆尾段:roll RMSE 22.4(飛行 1 是 3.4)——誠實呈現,不裁切


def test_real_124_compare_with_itself_is_usable():
    res, _ = _real_rate("124")
    c = compare.compare(res, res)
    assert [r["label"] for r in c["rows"]] == ["LOITER", "LOITER #2"] and all(r["comparable"] and r["fully_checked"] for r in c["rows"]) and c["unmatched_before"] == []
    assert {"ctun_tho_mean", "ctun_thh_mean"} <= {x["field"] for x in c["rows"][0]["conditions"]}
    prod = api.run_compare(res, res)
    assert prod.data == c and "VTOL" not in prod.md


def test_real_bench_logs_have_no_rate_windows_and_exit_zero(tmp_path):
    for key in ("120",):
        path = real_logs.require(key)
        res = _rate(path)
        assert res["windows"] == [] and any(winmod.NO_EVIDENCE_SENTENCE in x for x in res["segment_limitations"]) and res["vehicle"]["kind"] == "copter"
        assert main(["rate", str(path), "--out", str(tmp_path / key)]) == 0


def test_real_hero_rate_quick_page_numbers_are_unchanged():
    """Hero 的 rate 視窗(快速頁基準):QSTABILIZE 63.3–104.0、QHOVER 104.0–130.8、QLOITER 130.8–180.9、QLOITER #2 264.7–323.5,共 176.4 s;沒有 window_source。"""
    res = _rate(real_logs.require("hero"))
    assert [(w["label"], round(w["t0"], 1), round(w["t1"], 1)) for w in res["windows"]] == [
        ("QSTABILIZE", 63.3, 104.0), ("QHOVER", 104.0, 130.8), ("QLOITER", 130.8, 180.9), ("QLOITER #2", 264.7, 323.5)]
    assert sum(w["duration_s"] for w in res["windows"]) == pytest.approx(176.4, abs=0.05) and all("window_source" not in w for w in res["windows"])
    assert res["vehicle"]["kind"] == "quadplane" and "qtun_tho_mean" in res["windows"][0]["conditions"]


# ================================================================ 5. Stage 8:compare 的 vehicle 鍵與跨機型拒絕、params 的 --vehicle、yaw 的機型矩陣

def _json_roundtrip(x):
    return json.loads(json.dumps(x, ensure_ascii=False))


def test_cross_vehicle_compare_is_refused(logs, tmp_path, capsys):
    """QuadPlane 與多旋翼的 rate 結果並排沒有意義(PIQx／PIDx、QTUN／CTUN、視窗規則、單位都不同):一律拒絕,附原因,不產生任何比較列。"""
    rq, rc = _json_roundtrip(_rate(logs["quadplane"])), _json_roundtrip(_rate(logs["copter"]))
    for before, after in ((rq, rc), (rc, rq)):
        c = compare.compare(before, after)
        assert c["refused"] is True and c["rows"] == [] and c["unmatched_before"] == c["unmatched_after"] == [] and c["vehicle"]["same_kind"] is False
        assert "跨機型比較被拒絕" in c["error"] and "QuadPlane" in c["error"] and "多旋翼 hexa X" in c["error"] and "QTUN" in c["error"] and "CTUN" in c["error"]
        md = compare.to_report(c)
        assert "已拒絕比較" in md and "| 條件 |" not in md and "提示欄位" not in md
    prod = api.run_compare(rq, rc)
    assert prod.data["refused"] is True and "已拒絕比較" in prod.md and prod.data == compare.compare(rq, rc)
    # 命令列:寫出的 JSON / Markdown 說明原因,結束碼 0(與『無法分析』同一套慣例),stdout 印出 Markdown
    for n, res in (("q", rq), ("c", rc)):
        (tmp_path / f"{n}.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "cmp"
    assert main(["compare", str(tmp_path / "q.json"), str(tmp_path / "c.json"), "--out", str(out)]) == 0
    data = json.loads((out / "compare.json").read_text(encoding="utf-8"))
    assert data["refused"] is True and data["rows"] == [] and "已拒絕比較" in (out / "compare.md").read_text(encoding="utf-8") and "已拒絕比較" in capsys.readouterr().out


def test_same_vehicle_compare_carries_the_vehicle_key_and_labels_copter_only(logs):
    for key, label, line in (("quadplane", "QuadPlane", False), ("copter", "多旋翼", True)):
        res = _json_roundtrip(_rate(logs[key]))
        c = compare.compare(res, res)
        assert "refused" not in c and "frame_note" not in c and c["vehicle"]["same_kind"] is True
        for side in ("before", "after"):
            v = c["vehicle"][side]
            assert set(v) == {"kind", "label", "frame_text", "thr_msg", "supported", "source"} and v["kind"] == key and v["label"] == label and v["source"] == "vehicle" and v["supported"] is True
        assert c["vehicle"]["before"]["thr_msg"] == ("QTUN" if key == "quadplane" else "CTUN")
        md = compare.to_report(c)
        assert ("- 機型：多旋翼 hexa X" in md) is line and ("機型" in md) is line                       # QuadPlane 的 Markdown 沿用現行(Hero 黃金):沒有機型行
        assert api.run_compare(res, res).data == c


def test_compare_refuses_results_of_unsupported_vehicles(logs):
    rc = _json_roundtrip(_rate(logs["copter"]))
    for kind, label in (("plane", "固定翼"), ("heli", "直升機"), ("unknown", "未知")):
        with DataFlashLog(logs["copter"], vehicle=kind) as log:
            bad = _json_roundtrip(rate.analyze(log))
        assert bad["unsupported"] is True and bad["vehicle"]["kind"] == kind
        for before, after, who in ((bad, rc, "修改前"), (rc, bad, "修改後"), (bad, bad, "修改前")):
            c = compare.compare(before, after)
            assert c["refused"] is True and c["rows"] == [] and f"{who}的 rate 結果是{label}" in c["error"] and "不分析" in c["error"], (kind, who)


def test_compare_infers_the_vehicle_of_legacy_results(logs):
    """舊格式(沒有 ``vehicle`` 鍵):由視窗條件的油門鍵推斷(qtun → QuadPlane、ctun → 多旋翼);推斷不出來(沒有視窗)的不擋——舊行為。"""
    rq, rc = _json_roundtrip(_rate(logs["quadplane"])), _json_roundtrip(_rate(logs["copter"]))
    lq, lc = ({k: v for k, v in r.items() if k != "vehicle"} for r in (rq, rc))
    assert compare.vehicle_brief(lq) == {"kind": "quadplane", "label": "QuadPlane", "frame_text": "", "thr_msg": "QTUN", "supported": True, "source": "legacy"}
    assert compare.vehicle_brief(lc)["kind"] == "copter" and compare.vehicle_brief(lc)["thr_msg"] == "CTUN"
    assert "refused" not in compare.compare(lq, lq) and "refused" not in compare.compare(lc, lc)
    assert compare.compare(lq, lc)["refused"] is True and compare.compare(lc, rq)["refused"] is True                # 新舊格式混著比也一樣
    empty = {"windows": []}
    c = compare.compare(empty, empty)
    assert "refused" not in c and c["vehicle"]["same_kind"] is None and c["vehicle"]["before"]["kind"] is None and c["vehicle"]["before"]["source"] == "unknown"
    c2 = compare.compare(empty, rc)
    assert "refused" not in c2 and c2["vehicle"]["same_kind"] is None and c2["vehicle"]["after"]["kind"] == "copter"          # 一邊推斷不出來:不擋


def test_a_frame_change_inside_one_vehicle_kind_is_noted_not_refused(logs):
    rc = _json_roundtrip(_rate(logs["copter"]))
    after = _json_roundtrip(rc)
    after["vehicle"]["frame_text"] = "quad X"
    c = compare.compare(rc, after)
    assert "refused" not in c and c["frame_note"].startswith("機架不同：hexa X → quad X") and c["rows"]
    md = compare.to_report(c)
    assert "- ⚠ 機架不同：hexa X → quad X" in md and md.index("機型：多旋翼 hexa X") < md.index("機架不同")
    assert "frame_note" not in compare.compare(rc, rc)


def test_compare_keeps_pairing_by_label_and_does_not_invent_a_pairing(logs):
    """全不配對時(例如兩次飛行的模式不同):維持以標籤配對、不硬配——列在 unmatched,GUI 之後給手動配對。"""
    rc = _json_roundtrip(_rate(logs["copter"]))
    other = _json_roundtrip(rc)
    for w in other["windows"]:
        w["label"] = "X-" + w["label"]
    c = compare.compare(rc, other)
    assert c["rows"] == [] and c["unmatched_before"] and c["unmatched_after"] and "refused" not in c
    assert "無法配對的區段" in compare.to_report(c)


def test_vehicle_option_is_offered_by_params_but_not_by_compare(capsys):
    """Stage 8:``params`` 吃機型(由參數名推,可用 --vehicle 改判);``compare`` 沒有 log 可判(機型來自 rate 結果的 vehicle 鍵),不提供。"""
    from pid_advisor import __main__ as pm
    with pytest.raises(SystemExit) as e:
        pm.main(["params", "--help"])
    out = capsys.readouterr().out
    assert e.value.code == 0 and "--vehicle" in out and "copter-4.6.1" in "".join(out.split())
    with pytest.raises(SystemExit) as e:
        pm.main(["compare", "--help"])
    assert e.value.code == 0 and "--vehicle" not in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        pm.main(["yaw", "--help"])
    flat = "".join(capsys.readouterr().out.split())
    assert "LOITER,STABILIZE" in flat and "QHOVER,QLOITER" in flat and "多旋翼的所有姿態模式" in flat


def test_caps_table_is_truthful_for_stage_8():
    """Copter:balance full;rate / yaw / params / compare prelim(rate 沒有階躍測試、yaw 的串級模型在多旋翼上未驗證、名單取自 log、compare 比的是 rate);QuadPlane 全套 full(tune 是 draft)。"""
    cop, qp = api.CAPS["copter"], api.CAPS["quadplane"]
    assert {a: cop[a] for a in api.ANALYSES} == {"inventory": "full", "params": "prelim", "segments": "full", "rate": "prelim", "balance": "full", "yaw": "prelim", "compare": "prelim", "tune": "full"}
    assert {a: qp[a] for a in api.ANALYSES} == {"inventory": "full", "params": "full", "segments": "full", "rate": "full", "balance": "full", "yaw": "full", "compare": "full", "tune": "draft"}
    assert "na" not in set(cop.values()) and "na" not in set(qp.values())                      # 兩種支援的機型沒有任何 N/A 分析
    for kind in ("plane", "heli", "unknown"):
        assert [a for a, v in api.CAPS[kind].items() if v != "na"] == ["inventory"]


def test_every_pid_product_of_a_copter_log_is_vehicle_aware(logs, tmp_path):
    """多旋翼的七個產品(inventory / params / segments / rate / balance / yaw / compare)都帶 copter 的 vehicle 鍵,而且沒有任何 QuadPlane 字句(Q_A_ / VTOL / QTUN / PIQ)。"""
    run = api.analyze_all(logs["copter"])
    assert run.ok
    prm = tmp_path / "c.param"
    prm.write_text("ATC_RAT_RLL_P,0.135" + chr(10) + "MOT_THST_HOVER,0.14" + chr(10), encoding="utf-8")
    prods = [*run.products.values(), api.run_params(prm, firmware="copter-4.6.1"), api.run_compare(run.products["rate"].data, run.products["rate"].data)]
    for p in prods:
        v = p.data["files"][0]["vehicle"] if p.stem == "inventory" else (p.data["vehicle"]["before"] if p.stem == "compare" else p.data["vehicle"])
        assert v["kind"] == "copter", p.stem
    for p in prods:
        if p.stem in ("inventory", "segments"):          # 這兩個是 Stage 4 的產品:本來就有機型字句,字句檢查只針對 Stage 7~8 的五個產品
            continue
        text = json.dumps(p.data, ensure_ascii=False) + p.md
        for bad in ("Q_A_", "Q_M_", "VTOL", "QTUN", "PIQ", "不是 Quad"):
            assert bad not in text, (p.stem, bad)


def test_sim_tuning_bins_discriminate_p_high_by_the_band_rms_and_say_no_ang_for_yaw(tmp_path):
    """sim 對照(計畫 Stage 8 驗收):引擎 A 的模擬 log(``core.sim_tuning``,400 Hz 的 RATE / PIDx,多旋翼)——roll 在 3~10 Hz 的**實際**頻帶 RMS,p_high(roll / pitch 的 P 過高 ×3,中頻震盪)
    至少是 good 的 2 倍(實測 14.93 / 6.38 = 2.34,明確區間 [80,170] s);這些 bin 沒有 ANG,yaw 回報『沒有 ANG』而不是當掉。"""
    from core import sim_tuning as st
    got: dict[str, float] = {}
    for sc in ("good", "p_high"):
        ld, _info = st.make_tuning_sim(sc, fast_log=True, pid_log=True, log_hz=400.0)
        p = tmp_path / f"sim_{sc}.bin"
        st.write_tuning_bin(ld, str(p))
        with DataFlashLog(p) as log:
            assert log.profile.kind == "copter" and log.profile.supported
            res = rate.analyze(log, t0=80.0, t1=170.0)
            y = yawloop.analyze(log)
        w = res["windows"][0]
        bands = w["axes"]["roll"]["bands"]
        assert bands["edges_hz"][2:4] == [3.0, 10.0] and w["window_source"] == "手動區間(未驗證在空中)"
        got[sc] = bands["actual"][2]                                                            # 3~10 Hz 的實際頻帶 RMS(deg/s)
        assert y["windows"] == [] and "ANG" in y["error"] and y["vehicle"]["kind"] == "copter"
    assert got["good"] == pytest.approx(6.38, abs=0.05) and got["p_high"] == pytest.approx(14.93, abs=0.05)
    assert got["p_high"] >= 2.0 * got["good"] and got["p_high"] / got["good"] == pytest.approx(2.34, abs=0.02)


def test_real_hero_yaw_headlines_are_unchanged():
    """Q1 的 Hero 定性(Stage 8 驗收):yaw 在 4 個視窗全部是單一頻率的擺動(單頻比例 67~76%、0.195~0.244 Hz),合併 ζ 0.175(reliable、30.9 個週期),15 / 15 次桿脈衝,
    ω_r 中位數 0.453 1/s(四分位 0.366~0.580)、τ 2.21 s;≥ 3 m 的指定區間(273.4~311.8 s)ζ 0.504、reliable = False。參數名維持 Q_A_*,輸出沒有任何多旋翼才有的鍵。"""
    path = real_logs.require("hero")
    with DataFlashLog(path) as log:
        res = yawloop.analyze(log)
        ge3 = yawloop.analyze(log, t0=273.4, t1=311.8)
    ws = [w for w in res["windows"] if not w.get("skipped")]
    assert [w["label"] for w in ws] == ["QSTABILIZE", "QHOVER", "QLOITER", "QLOITER #2"] and all(w["ringing"]["single_tone"] for w in ws)
    fr = [w["ringing"]["band_power_frac"] for w in ws]
    assert 0.67 <= min(fr) and max(fr) <= 0.76 and sorted(round(w["ringing"]["f_hz"], 3) for w in ws) == [0.195, 0.22, 0.22, 0.244]
    pz = res["pooled"]
    assert pz["zeta"] == pytest.approx(0.175, abs=0.001) and pz["reliable"] is True and pz["cycles_total"] == pytest.approx(30.9, abs=0.1) and pz["n_windows"] == 4
    sp = res["stick_pulses"]
    assert sp["n_events"] == 15 and sp["n_used"] == 15 and sp["omega_r_median_1ps"] == pytest.approx(0.453, abs=0.001)
    assert (sp["omega_r_q25_1ps"], sp["omega_r_q75_1ps"]) == pytest.approx((0.366, 0.580), abs=0.001) and sp["tau_median_s"] == pytest.approx(2.21, abs=0.01)
    g = ge3["pooled"]
    assert g["zeta"] == pytest.approx(0.504, abs=0.001) and g["reliable"] is False
    assert list(res["params_used"]) == ["Q_A_RAT_YAW_P", "Q_A_ANG_YAW_P", "Q_A_RAT_YAW_I", "Q_A_RAT_YAW_FF"] and res["vehicle"]["kind"] == "quadplane"
    assert "preliminary" not in res and all("window_source" not in w for w in res["windows"]) and "airborne_only" not in sp
