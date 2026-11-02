"""DataFlash 讀取、切段、rate 分析、盤點、比較、CLI——全部用 ``dfsynth`` 的**合成** Log（不代表實機）。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from pathlib import Path

import numpy as np
import pytest

from tests import pid_dfsynth as dfsynth  # noqa: E402
from pid_advisor import compare, firmware, inventory, rate, segments  # noqa: E402
from pid_advisor.__main__ import main  # noqa: E402
from pid_advisor.dflog import DataFlashLog, MissingData, is_dataflash_bin  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402


@pytest.fixture(scope="module")
def flight(tmp_path_factory) -> Path:
    return dfsynth.make_flight(tmp_path_factory.mktemp("df") / "synth.BIN")


def test_reader_schema_units_and_scaling(flight):
    assert is_dataflash_bin(flight)
    with DataFlashLog(flight) as log:
        rate_info = log.info("RATE")
        assert rate_info.field("RDes").unit == "deg/s"
        ades = rate_info.field("ADes")
        assert ades.unit == "m/s/s" and ades.mult == pytest.approx(0.01)  # FMTU 的倍率只回報，不套用
        q = log.read("QTUN", ("CRt", "BAlt"))
        assert q["CRt"].dtype == np.float64  # 'c' 格式套了 ×0.01
        x = log.read("XKF4", ("SV",))
        assert x["SV"].max() == pytest.approx(dfsynth.EKF_SPIKE[2])
        r = log.read("RATE", ("RDes",))
        assert r["t"][0] == pytest.approx(dfsynth.T_ARM)
        assert log.verify_unchanged()


def test_missing_message_and_field_messages(tmp_path):
    p = dfsynth.make_flight(tmp_path / "norate.BIN", include={"VER", "MSG", "MODE", "ARM", "STAT"})
    with DataFlashLog(p) as log:
        with pytest.raises(MissingData, match="RATE"):
            log.require("RATE", ("RDes",))
        with pytest.raises(MissingData, match="缺欄位 Nope"):
            log.require("MODE", ("Nope",))
        res = rate.analyze(log)
        assert "RATE" in res["error"]


def test_not_a_dataflash_file(tmp_path):
    p = tmp_path / "x.BIN"
    p.write_bytes(b"hello")
    assert not is_dataflash_bin(p)
    with pytest.raises(ValueError, match="不是 DataFlash"):
        DataFlashLog(p)


def test_firmware_identify_and_modes(flight, tmp_path):
    with DataFlashLog(flight) as log:
        fw = firmware.identify(log)
    assert (fw.vehicle, fw.version, fw.git_hash, fw.verified) == ("ArduPlane", "4.8.0-dev", "874611aa", True)
    assert firmware.mode_name(18, fw) == "QHOVER"
    other = dfsynth.make_flight(tmp_path / "v463.BIN", git=0x12345678, fws="ArduPlane V4.6.3 (12345678)")
    with DataFlashLog(other) as log:
        fw2 = firmware.identify(log)
    assert fw2.version == "4.6.3" and not fw2.verified
    assert "未驗證" in firmware.mode_name(18, fw2)
    assert "未驗證" in (firmware.field_note(fw2, "RATE", "ADes") or "")


def test_segments_find_scripted_events(flight):
    with DataFlashLog(flight) as log:
        res = segments.segment(log)
    kinds = {}
    for s in res["segments"]:
        kinds.setdefault(s["kind"], []).append(s)
    assert kinds["armed"][0]["start_s"] == pytest.approx(dfsynth.T_ARM)
    assert kinds["flying"][0]["start_s"] == pytest.approx(dfsynth.T_TAKEOFF, abs=0.21)
    assert [m["detail"]["name"] for m in kinds["mode"]] == ["QSTABILIZE", "QHOVER"]
    assert any(s["start_s"] < 25 and s["duration_s"] >= 5 for s in kinds["steady_hover"])
    roll = kinds["maneuver_roll"]
    assert len(roll) == 1 and roll[0]["start_s"] == pytest.approx(25.0, abs=0.3) and roll[0]["end_s"] == pytest.approx(35.0, abs=0.3)
    assert len(kinds["maneuver_pitch"]) == 1
    lim = {(round(s["start_s"]), s["detail"]["in_flight"]) for s in kinds["pid_limit"]}
    assert (10, "否") in lim and (30, "是") in lim  # 地面怠速的 LIMIT 不能當成飛行中飽和
    sag = kinds["voltage_sag"][0]
    assert sag["start_s"] == pytest.approx(dfsynth.SAG[0]) and sag["detail"]["max_sag_v"] == pytest.approx(dfsynth.SAG[2], abs=1e-4)
    assert kinds["ekf_test_ratio_high"][0]["start_s"] == pytest.approx(dfsynth.EKF_SPIKE[0], abs=0.05)
    assert kinds["vibe_clip_increase"][0]["start_s"] == pytest.approx(dfsynth.CLIP_AT, abs=0.05)
    assert res["limitations"] == []


def test_ground_idle_is_not_counted_as_hover(tmp_path):
    """Plane 的 isFlying 在解鎖後很快就是 1；油門遠低於懸停值（升力馬達剛啟動／地面怠速）不能當成懸停。"""
    p = dfsynth.make_flight(tmp_path / "idle.BIN", idle_s=8.0)  # 解鎖後 8 s 都是怠速（15 s 才離地的合成劇本裡，怠速到 18 s）
    with DataFlashLog(p) as log:
        hov = [s for s in segments.segment(log)["segments"] if s["kind"] == "steady_hover"]
    assert hov and min(s["start_s"] for s in hov) >= dfsynth.T_ARM + 8.0 - 0.3
    with DataFlashLog(dfsynth.make_flight(tmp_path / "noidle.BIN")) as log:
        hov0 = [s for s in segments.segment(log)["segments"] if s["kind"] == "steady_hover"]
    assert min(s["start_s"] for s in hov0) < dfsynth.T_ARM + 8.0  # 沒有怠速時，同一個劇本的懸停較早開始


def test_segments_report_limitations_when_data_missing(tmp_path):
    p = dfsynth.make_flight(tmp_path / "bare.BIN", include={"VER", "RATE"})
    with DataFlashLog(p) as log:
        res = segments.segment(log)
    joined = "；".join(res["limitations"])
    for m in ("ARM", "STAT.isFlying", "MODE", "BAT", "XKF4"):
        assert m in joined


def test_rate_analysis_recovers_lag_and_overshoot(flight):
    with DataFlashLog(flight) as log:
        res = rate.analyze(log)
    labels = [w["label"] for w in res["windows"]]
    assert labels == ["QSTABILIZE", "QHOVER"]
    qs = res["windows"][0]
    assert qs["axes"]["roll"]["lag"]["lag_s"] == pytest.approx(0.04, abs=0.005)
    assert qs["axes"]["roll"]["steps"].startswith("不適用")  # 正弦操控不硬當階躍
    assert qs["axes"]["pitch"]["tracking"]["rel_rmse"] is None  # 目標≈0 不給百分比
    qh = res["windows"][1]
    steps = qh["axes"]["pitch"]["steps"]
    assert len(steps) == 2
    for s in steps:
        assert s["overshoot_pct"] == pytest.approx(16.3, abs=0.5)
    assert qh["axes"]["roll"]["pid"]["limit_frac"] == 0.0
    assert qs["axes"]["roll"]["pid"]["limit_frac"] > 0  # 30–31 s 的 LIMIT
    assert qs["conditions"]["bat_volt_mean"] < 50.0


def test_rate_vtol_windows_in_non_q_mode():
    seg = {"segments": [
        {"kind": "flying", "start_s": 0.0, "end_s": 100.0, "detail": {}},
        {"kind": "mode", "start_s": 0.0, "end_s": 100.0, "detail": {"name": "AUTO"}},
    ]}
    t = np.concatenate([np.arange(5, 20, 0.005), np.arange(70, 90, 0.005)])  # 中間是固定翼段（沒有 RATE）
    w = rate.vtol_windows(seg, t, None)
    assert [x[2] for x in w] == ["AUTO（VTOL 段 1）", "AUTO（VTOL 段 2）"]


def test_inventory_and_param_file(flight, tmp_path):
    pf = tmp_path / "a.param"
    pf.write_text("Q_A_RAT_RLL_P,0.12\nQ_P_ACCZ_P,0.3\n", encoding="utf-8")
    inv = inventory.inventory([flight, pf], firmware="874611a")
    b = next(x for x in inv["files"] if x["kind"] == "dataflash_bin")
    assert b["firmware"]["verified"] and b["unchanged_after_read"]
    assert b["analyses"]["VTOL rate 追蹤（C）"]["ok"]
    spec = b["analyses"]["陀螺頻譜（B，需 batch sampler 或 raw IMU）"]
    assert not spec["ok"] and "ISBH" in "；".join(spec["missing"])
    assert b["param_changes_in_log"] == [{"t": pytest.approx(41.0), "name": "Q_A_RAT_RLL_P", "old": pytest.approx(0.12), "new": pytest.approx(0.13)}]
    p = next(x for x in inv["files"] if x["kind"] == "param")
    assert "Q_P_ACCZ_P" in p["version_check"]["unknown"] + [r["old"] for r in p["version_check"]["renamed"]]
    assert p["version_check"]["importable_ok"] is False
    md = inventory.to_report(inv)
    assert "m/s/s×0.01" in md  # FMTU 倍率要看得到，讓 RATE.ADes 的不一致一眼可見


def test_compare_flags_condition_change(tmp_path):
    a = dfsynth.make_flight(tmp_path / "a.BIN", lag_s=0.04, volt=50.0)
    b = dfsynth.make_flight(tmp_path / "b.BIN", lag_s=0.02, volt=44.0)
    with DataFlashLog(a) as la, DataFlashLog(b) as lb:
        ra, rb = rate.analyze(la), rate.analyze(lb)
    c = compare.compare(json.loads(json.dumps(ra)), json.loads(json.dumps(rb)))
    row = next(r for r in c["rows"] if r["label"] == "QSTABILIZE")
    assert not row["comparable"] and "bat_volt_mean" in row["flagged"]
    assert row["axes"]["roll"]["lag_s"]["before"] == pytest.approx(0.04, abs=0.005)
    assert row["axes"]["roll"]["lag_s"]["after"] == pytest.approx(0.02, abs=0.005)
    assert "不宣稱改善完全來自參數修改" in compare.to_report(c)


def test_cli_end_to_end_and_refuses_writing_beside_raw(flight, tmp_path):
    out = tmp_path / "out"
    assert main(["inventory", str(flight), "--out", str(out)]) == 0
    assert (out / "inventory.json").is_file() and (out / "inventory.md").is_file()
    assert main(["segments", str(flight), "--out", str(out)]) == 0
    assert main(["rate", str(flight), "--modes", "QHOVER", "--out", str(out)]) == 0
    res = json.loads((out / "rate.json").read_text(encoding="utf-8"))
    assert [w["label"] for w in res["windows"]] == ["QHOVER"] and res["unchanged_after_read"]
    assert main(["compare", str(out / "rate.json"), str(out / "rate.json"), "--out", str(out / "cmp")]) == 0
    with pytest.raises(SystemExit, match="原始資料所在目錄"):
        main(["inventory", str(flight), "--out", str(flight.parent)])


def test_rate_conditions_include_altitude_and_compare_flags_an_altitude_change(tmp_path):
    low = dfsynth.make_flight(tmp_path / "low.BIN", alt_m=1.0)
    high = dfsynth.make_flight(tmp_path / "high.BIN", alt_m=4.0)
    with DataFlashLog(low) as a, DataFlashLog(high) as b:
        ra, rb = rate.analyze(a, modes={"QHOVER"}), rate.analyze(b, modes={"QHOVER"})
    assert ra["windows"][0]["conditions"]["alt_median_m"] == pytest.approx(1.0)
    assert rb["windows"][0]["conditions"]["alt_median_m"] == pytest.approx(4.0)
    c = compare.compare(ra, rb)
    row = c["rows"][0]
    assert "alt_median_m" in row["flagged"] and row["comparable"] is False
    same = compare.compare(ra, ra)["rows"][0]
    assert "alt_median_m" not in same["flagged"] and same["comparable"] is True
    md = compare.to_report(c)
    assert "條件可能不可比" in md and "alt_median_m" in md
    assert "重量、風、輸出裕度沒檢查" in compare.to_report(compare.compare(ra, ra))


def test_old_rate_json_without_altitude_is_not_flagged_for_altitude(tmp_path):
    with DataFlashLog(dfsynth.make_flight(tmp_path / "x.BIN", alt_m=4.0)) as log:
        new = rate.analyze(log, modes={"QHOVER"})
    with DataFlashLog(dfsynth.make_flight(tmp_path / "y.BIN")) as log:  # 沒有 POS ⇒ 沒有 alt 欄位（舊格式／缺資料）
        old = rate.analyze(log, modes={"QHOVER"})
    assert "alt_median_m" not in old["windows"][0]["conditions"]
    assert "alt_median_m" not in compare.compare(old, new)["rows"][0]["flagged"]  # 缺資料就不標；報告要靠人工比對高度


def test_altitude_check_is_symmetric_and_catches_climb_vs_steady(tmp_path):
    flights = {"low": dict(alt_m=1.0), "near": dict(alt_m=1.4), "high": dict(alt_m=4.0), "climb": dict(alt_m=1.0, alt_to_m=7.0)}
    res = {}
    for name, kw in flights.items():
        with DataFlashLog(dfsynth.make_flight(tmp_path / f"{name}.BIN", **kw)) as log:
            res[name] = rate.analyze(log, modes={"QHOVER"})

    def flagged(a, b):
        return compare.compare(res[a], res[b])["rows"][0]["flagged"]

    # 中位數：任一方向差超過 2 倍都要標；差不多的（1.0 對 1.4）不標
    assert "alt_median_m" in flagged("low", "high") and "alt_median_m" in flagged("high", "low")
    assert "alt_median_m" not in flagged("low", "near") and "alt_median_m" not in flagged("near", "low")
    # 爬升／下降的區段對定高區段：中位數接近（5.5 對 4.0）但高度變化範圍差 > 2 m
    assert "alt_median_m" not in flagged("high", "climb")
    assert "alt_range_m" in flagged("high", "climb") and "alt_range_m" in flagged("climb", "high")
    assert res["climb"]["windows"][0]["conditions"]["alt_range_m"] > 2.0 and res["high"]["windows"][0]["conditions"]["alt_range_m"] == 0.0


def test_compare_lists_unchecked_fields_instead_of_silently_passing(tmp_path):
    with DataFlashLog(dfsynth.make_flight(tmp_path / "nopos.BIN")) as log:  # 沒有 POS
        r = rate.analyze(log, modes={"QHOVER"})
    row = compare.compare(r, r)["rows"][0]
    assert {"alt_median_m", "alt_range_m"} <= set(row["unchecked"])
    assert row["comparable"] is True  # JSON 仍標沒有欄位超標；但報告要把「沒檢查」寫出來
    md = compare.to_report(compare.compare(r, r))
    assert "未檢查" in md and "alt_median_m" in md and "重量、風、輸出裕度沒檢查" in md


def test_inventory_default_output_name_includes_the_flight_directory(tmp_path, monkeypatch):
    raw = tmp_path / "20261030_hero_02" / "raw"
    raw.mkdir(parents=True)
    dfsynth.make_flight(raw / "f.BIN")
    monkeypatch.chdir(tmp_path)  # 預設輸出相對於目前工作目錄
    assert main(["inventory", str(raw)]) == 0
    assert (tmp_path / "var" / "pid_advisor" / "derived" / "inventory_20261030_hero_02" / "inventory.json").is_file()
    # 其他子指令的預設名稱也帶飛行標籤（ArduPilot SD 卡的日誌檔名常都是 00000001.BIN，不帶就會互相覆蓋）
    assert main(["segments", str(raw / "f.BIN")]) == 0
    assert (tmp_path / "var" / "pid_advisor" / "derived" / "segments_20261030_hero_02_f" / "segments.json").is_file()


def test_nan_altitude_is_unchecked_not_comparable_by_accident(tmp_path):
    with DataFlashLog(dfsynth.make_flight(tmp_path / "nan.BIN", alt_m=float("nan"))) as log:
        r_nan = rate.analyze(log, modes={"QHOVER"})
    with DataFlashLog(dfsynth.make_flight(tmp_path / "ok.BIN", alt_m=4.0)) as log:
        r_ok = rate.analyze(log, modes={"QHOVER"})
    assert "alt_median_m" not in r_nan["windows"][0]["conditions"]  # 全是 NaN ⇒ 不寫欄位，而不是寫 NaN
    row = compare.compare(r_ok, r_nan)["rows"][0]
    assert {"alt_median_m", "alt_range_m"} <= set(row["unchecked"]) and row["fully_checked"] is False
    # 舊的 rate.json 裡若已經有 NaN 值，一樣當沒有資料（不能靜默通過）
    r_ok["windows"][0]["conditions"]["alt_median_m"] = float("nan")
    row = compare.compare(r_ok, r_ok)["rows"][0]
    assert "alt_median_m" in row["unchecked"] and "alt_median_m" not in row["flagged"]


def test_unchecked_fields_are_listed_in_the_flagged_heading_too(tmp_path):
    with DataFlashLog(dfsynth.make_flight(tmp_path / "low.BIN", alt_m=1.0)) as log:
        low = rate.analyze(log, modes={"QHOVER"})
    with DataFlashLog(dfsynth.make_flight(tmp_path / "high.BIN", alt_m=4.0)) as log:
        high = rate.analyze(log, modes={"QHOVER"})
    del high["windows"][0]["conditions"]["qtun_thh_mean"]
    c = compare.compare(low, high)
    row = c["rows"][0]
    assert "alt_median_m" in row["flagged"] and "qtun_thh_mean" in row["unchecked"]
    md = compare.to_report(c)
    heading = next(line for line in md.splitlines() if line.startswith("## "))
    assert "條件可能不可比：alt_median_m" in heading and "未檢查" in heading and "qtun_thh_mean" in heading
