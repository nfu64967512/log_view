"""參數檔解析、目標版本檢查、差異（測試用的參數檔是臨時寫的小檔）。"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from pathlib import Path

import pytest

from pid_advisor import api, firmware, paramfile  # noqa: E402
from pid_advisor.__main__ import main as pm_main  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402


def _write(p, text):
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_formats_bad_lines_and_duplicates(tmp_path):
    mp = paramfile.parse(_write(tmp_path / "a.param", "# c\nQ_A_RAT_RLL_P,0.12   # 註解\nQ_M_THST_HOVER,0.3733949\nGARBAGE LINE HERE\nQ_A_RAT_RLL_P,0.15\n"))
    assert mp.values["Q_A_RAT_RLL_P"] == 0.15 and mp.fmt == "mp"
    assert mp.duplicates == [("Q_A_RAT_RLL_P", 0.12, 0.15)]
    assert [n for n, _ in mp.bad_lines] == [4]
    assert mp.comments["Q_A_RAT_RLL_P"] == "註解"
    qgc = paramfile.parse(_write(tmp_path / "b.params", "# Onboard parameters\n1\t1\tQ_A_RAT_PIT_P\t0.18\t9\n1\t1\tSERVO3_FUNCTION\t70\t6\n"))
    assert qgc.fmt == "qgc" and qgc.values == {"Q_A_RAT_PIT_P": 0.18, "SERVO3_FUNCTION": 70.0}  # 不能把系統編號當參數名
    sp = paramfile.parse(_write(tmp_path / "c.parm", "Q_P_D_ACC_P 0.03\n"))
    assert sp.fmt == "space" and sp.values == {"Q_P_D_ACC_P": 0.03}


def test_874611a_name_list_has_new_poscontrol_names():
    names = firmware.load_param_names("874611a")
    assert {"Q_P_D_ACC_P", "Q_P_NE_VEL_P", "Q_A_RAT_RLL_P", "Q_LOIT_SPEED_MS"} <= names
    assert "Q_P_ACCZ_P" not in names and "Q_LOIT_SPEED" not in names
    with pytest.raises(KeyError, match="沒有"):
        firmware.load_param_names("463")


def test_check_version_unknown_and_renamed(tmp_path, monkeypatch):
    pf = paramfile.parse(_write(tmp_path / "v463.param", "Q_A_RAT_RLL_P,0.12\nQ_P_ACCZ_P,0.3\nNOT_A_PARAM_X,1\n"))
    monkeypatch.setattr(paramfile, "_RENAMES_PATH", tmp_path / "none.json")
    r = paramfile.check_version(pf, "874611a")
    assert r["checked"] and set(r["unknown"]) == {"Q_P_ACCZ_P", "NOT_A_PARAM_X"} and r["importable_ok"] is False
    table = {"renames": [{"old": "Q_P_ACCZ_P", "new": "Q_P_D_ACC_P", "scale": "測試用", "status": "測試", "evidence": "測試"}]}
    (tmp_path / "ren.json").write_text(json.dumps(table), encoding="utf-8")
    monkeypatch.setattr(paramfile, "_RENAMES_PATH", tmp_path / "ren.json")
    r = paramfile.check_version(pf, "874611a")
    assert r["unknown"] == ["NOT_A_PARAM_X"] and r["renamed"][0]["new"] == "Q_P_D_ACC_P"
    md = paramfile.to_report(pf, r, None)
    assert "不可只改名照搬數值" in md and "可產生可匯入檔：否" in md


def test_real_rename_table_has_source_backed_scales(tmp_path):
    """data/param_renames.json（由 pid_advisor/scripts/build_renames.py 從 knowledge/data/renames.json 產生）的關鍵條目。"""
    table = {(r["old"], r["from_version"]): r for r in paramfile.load_renames()}
    acc = table[("Q_P_ACCZ_P", "4.6.3")]
    assert acc["new"] == "Q_P_D_ACC_P" and acc["scale"] == 0.1 and acc["status"] == "原始碼證實"
    assert table[("Q_P_ACCZ_IMAX", "4.6.3")]["scale"] == 0.001
    assert table[("Q_ANGLE_MAX", "4.6.3")]["new"] == "Q_A_ANGLE_MAX" and table[("Q_ANGLE_MAX", "4.6.3")]["scale"] == 0.01
    assert table[("Q_P_NE_JERK", "4.7.1")]["new"] == "Q_P_JERK_NE"  # 4.7.1 與 874611a 的 jerk 命名不同
    names = firmware.load_param_names("874611a")
    assert all(r["new"] in names for r in table.values())  # 新名都必須真的在 874611a
    assert not any(r["old"] in names for r in table.values())  # 舊名都不在 874611a
    pf = paramfile.parse(_write(tmp_path / "v.param", "Q_P_ACCZ_P,0.3\nQ_P_NE_JERK,5\n"))
    r = paramfile.check_version(pf, "874611a")
    assert {x["old"] for x in r["renamed"]} == {"Q_P_ACCZ_P", "Q_P_NE_JERK"} and r["unknown"] == []
    assert "| `Q_P_ACCZ_P`=0.3 | `Q_P_D_ACC_P` | 4.6.3 | 0.1 |" in paramfile.to_report(pf, r, None)


def test_arming_check_is_a_semantic_inversion_not_a_scale(tmp_path):
    table = {(r["old"], r["from_version"]): r for r in paramfile.load_renames()}
    r = table[("ARMING_CHECK", "4.6.3")]
    assert r["new"] == "ARMING_SKIPCHK" and isinstance(r["scale"], str) and "語意反相" in r["scale"]
    pf = paramfile.parse(_write(tmp_path / "v.param", "ARMING_CHECK,1\nQ_A_RAT_RLL_P,0.12\n"))
    res = paramfile.check_version(pf, "874611a")
    assert [x["old"] for x in res["renamed"]] == ["ARMING_CHECK"] and res["unknown"] == [] and res["importable_ok"] is False
    assert "語意反相" in paramfile.to_report(pf, res, None)


def test_enable_gated_group_is_flagged_not_declared_nonexistent(tmp_path):
    pf = paramfile.parse(_write(tmp_path / "v.param", "BATT_CAPACITY,22000\nNOT_A_PARAM_X,1\n"))
    res = paramfile.check_version(pf, "874611a")
    assert set(res["unknown"]) == {"BATT_CAPACITY", "NOT_A_PARAM_X"}
    assert res["maybe_gated"] == ["BATT_CAPACITY"]  # 被 BATT_MONITOR 旗標隱藏；NOT_A_PARAM_X 不是
    assert res["importable_ok"] is False
    md = paramfile.to_report(pf, res, None)
    assert "BATT_CAPACITY 屬被 ENABLE 旗標隱藏" in md and "BATT_MONITOR" in md


def test_rename_table_in_sync_with_research_data():
    import importlib.util

    p = Path(__file__).resolve().parents[1] / "pid_advisor" / "scripts" / "build_renames.py"
    spec = importlib.util.spec_from_file_location("pid_advisor_build_renames", p)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--check"]) == 0


def test_check_version_without_name_list_is_unverified(tmp_path):
    pf = paramfile.parse(_write(tmp_path / "x.param", "Q_A_RAT_RLL_P,0.12\n"))
    r = paramfile.check_version(pf, "4.6.3")
    assert r["checked"] is False and r["importable_ok"] is False
    assert "未檢查" in paramfile.to_report(pf, r, None)


def test_diff_relative_change_and_float32(tmp_path):
    a = paramfile.parse(_write(tmp_path / "a.param", "Q_A_RAT_RLL_P,0.12\nQ_A_RAT_RLL_I,0.1\nQ_M_THST_HOVER,0.3733949\nONLY_A,1\n"))
    b = paramfile.parse(_write(tmp_path / "b.param", "Q_A_RAT_RLL_P,0.15\nQ_A_RAT_RLL_I,0.1\nQ_M_THST_HOVER,0.37339490000001\nONLY_B,1\n"))
    d = paramfile.diff(a, b)
    assert [c["name"] for c in d["changed"]] == ["Q_A_RAT_RLL_P"]  # float32 相同的不算變更
    assert d["changed"][0]["rel"] == pytest.approx(0.25)
    assert d["only_a"] == ["ONLY_A"] and d["only_b"] == ["ONLY_B"]
    assert paramfile.group_of("Q_A_RAT_RLL_P") == "VTOL rate（C）"
    assert paramfile.group_of("INS_HNTCH_FREQ") == "濾波（B）"


# ================================================================ Stage 8:機型感知的參數檔(群組表、名單 key 與機型家族、from_params、--vehicle)

COPTER_PARAMS = "ATC_RAT_RLL_P,0.135" + chr(10) + "ATC_RAT_YAW_P,0.24" + chr(10) + "MOT_THST_HOVER,0.14" + chr(10) + "PSC_POSXY_P,1.0" + chr(10) + "FRAME_CLASS,2" + chr(10) + "FRAME_TYPE,1" + chr(10)
QP_PARAMS = "Q_A_RAT_RLL_P,0.25" + chr(10) + "Q_M_THST_HOVER,0.34" + chr(10) + "Q_P_D_ACC_P,0.03" + chr(10) + "Q_ENABLE,1" + chr(10)


def test_copter_name_list_is_registered_with_its_family_and_honest_about_its_source():
    names = firmware.load_param_names("copter-4.6.1")
    assert len(names) == 1154 and {"ATC_RAT_YAW_P", "ATC_ANG_YAW_P", "MOT_THST_HOVER", "PSC_POSXY_P", "WPNAV_SPEED", "LOIT_SPEED", "FRAME_CLASS"} <= names
    assert not any(n.startswith("Q_") for n in names)                                      # 沒有 Q_ 系列(ArduCopter 沒有 QuadPlane)
    assert firmware.load_param_names("57591cb8") == names and firmware.load_param_names("COPTER-4.6.1") == names             # git hash 與大小寫
    assert firmware.param_list_family("copter-4.6.1") == "copter" and firmware.param_list_family("874611aa") == "plane" and firmware.param_list_family("4.6.3") is None
    assert firmware.PARAM_LIST_SOURCE["copter-4.6.1"]["verified_source"] is False and firmware.PARAM_LIST_SOURCE["874611a"]["verified_source"] is True
    head = [x for x in firmware.PARAM_NAME_LISTS["copter-4.6.1"].read_text(encoding="utf-8").splitlines() if x.startswith("#")]
    assert any("取自 log，非原始碼" in x for x in head) and any("00000124" in x for x in head) and set(firmware.PARAM_LIST_FAMILY) == set(firmware.PARAM_NAME_LISTS)
    assert firmware.load_param_names("874611a") == firmware.load_param_names("874611aa")                 # 現行名單不變(7 碼前綴)
    assert b"\r" not in firmware.PARAM_NAME_LISTS["copter-4.6.1"].read_bytes()                             # LF 換行(與 A8 名單一致)


def test_check_version_copter_file_against_the_copter_list(tmp_path):
    pf = paramfile.parse(_write(tmp_path / "c.param", COPTER_PARAMS + "NOT_A_PARAM_X,1" + chr(10)))
    r = paramfile.check_version(pf, "copter-4.6.1")
    assert r["checked"] and r["unknown"] == ["NOT_A_PARAM_X"] and r["importable_ok"] is False and r["renamed"] == []
    assert r["list_source"]["verified_source"] is False and "多旋翼名單沒有改名表" in r["renames_table"]
    ok = paramfile.check_version(paramfile.parse(_write(tmp_path / "ok.param", COPTER_PARAMS)), "copter-4.6.1")
    assert ok["checked"] and ok["unknown"] == [] and ok["importable_ok"] is True
    md = paramfile.to_report(pf, r, None)
    assert "名單出處：ArduCopter V4.6.1 (57591cb8) 全表，取自 log 00000124.BIN 的 PARM（非原始碼）；**不是由原始碼建置**" in md and "某份 log 開機寫出的 PARM 全表（不是原始碼）" in md
    assert "SITL 讀回的全表" not in md


def test_the_plane_rename_table_is_not_applied_to_the_copter_list(tmp_path):
    """改名表是 ArduPlane 4.6.3 → 874611a 的搬遷:Plane 家族的名單才套用;多旋翼的檔裡出現同名字串就是『未知』,不是『改名』。"""
    pf = paramfile.parse(_write(tmp_path / "c.param", "ATC_RAT_RLL_P,0.1" + chr(10) + "Q_P_ACCZ_P,0.3" + chr(10)))
    assert paramfile.profile_of(pf).kind == "copter"
    r = paramfile.check_version(pf, "copter-4.6.1")
    assert r["checked"] and r["unknown"] == ["Q_P_ACCZ_P"] and r["renamed"] == []
    q = paramfile.parse(_write(tmp_path / "q.param", "Q_A_RAT_RLL_P,0.1" + chr(10) + "Q_P_ACCZ_P,0.3" + chr(10)))
    assert [x["old"] for x in paramfile.check_version(q, "874611a")["renamed"]] == ["Q_P_ACCZ_P"]           # Plane 家族照舊


def test_check_version_refuses_a_list_of_the_other_vehicle(tmp_path):
    """名單的機型家族與這份參數的機型不同 → ``checked=False``(不逐名比對:今天把 Copter 的檔拿去對 Plane 的名單會有幾百個『未知』);無法判定機型時照舊檢查。"""
    cop = paramfile.parse(_write(tmp_path / "c.param", COPTER_PARAMS))
    r = paramfile.check_version(cop, "874611a")
    assert r["checked"] is False and r["importable_ok"] is False and r["unknown"] == [] and r["list_family"] == "plane" and r["file_kind"] == "copter"
    assert "ArduPlane" in r["reason"] and "多旋翼" in r["reason"] and "逐名比對沒有意義" in r["reason"]
    assert "未檢查" in paramfile.to_report(cop, r, None)
    qp = paramfile.parse(_write(tmp_path / "q.param", QP_PARAMS))
    r2 = paramfile.check_version(qp, "copter-4.6.1")
    assert r2["checked"] is False and r2["list_family"] == "copter" and r2["file_kind"] == "quadplane" and "ArduCopter" in r2["reason"]
    unk = paramfile.parse(_write(tmp_path / "u.param", "BATT_CAPACITY,22000" + chr(10) + "NOT_A_PARAM_X,1" + chr(10)))
    assert paramfile.profile_of(unk).kind == "unknown"
    assert paramfile.check_version(unk, "874611a")["checked"] is True and paramfile.check_version(unk, "copter-4.6.1")["checked"] is True      # 判不出機型:不擋(舊行為)
    forced = paramfile.check_version(unk, "874611a", paramfile.profile_of(unk, "copter"))                                                         # --vehicle 改判後才擋
    assert forced["checked"] is False and forced["file_kind"] == "copter"
    assert paramfile.check_version(cop, "copter-4.6.1", paramfile.profile_of(cop, "quadplane"))["checked"] is False        # 改判成 QuadPlane 去對 Copter 名單


def test_groups_follow_the_vehicle_and_the_default_table_is_unchanged():
    assert paramfile.group_of("Q_A_RAT_RLL_P") == "VTOL rate（C）" and paramfile.group_of("ATC_RAT_RLL_P") is None                      # 預設表(Hero 黃金)沒變
    g = paramfile.COPTER_TUNING_GROUPS
    want = {"ATC_RAT_YAW_P": "rate（C）", "ATC_ANG_YAW_P": "姿態與命令整形（D）", "ATC_ACCEL_Y_MAX": "姿態與命令整形（D）", "INS_GYRO_FILTER": "濾波（B）", "MOT_THST_HOVER": "馬達與推力（A／E）",
            "PSC_POSXY_P": "垂直與水平位置控制（E／F）", "WPNAV_SPEED": "Loiter／WP（F）", "LOIT_SPEED": "Loiter／WP（F）", "FRAME_CLASS": "構型（A）", "LOG_BITMASK": "記錄設定"}
    for name, grp in want.items():
        assert paramfile.group_of(name, g) == grp, name
    assert paramfile.group_of("Q_A_RAT_RLL_P", g) is None and paramfile.group_of("Q_M_THST_HOVER", g) is None                         # 多旋翼的表沒有 Q_ 系列
    assert not any("VTOL" in label or "轉換" in label or "固定翼" in label for label, _ in g)
    assert paramfile.groups_for(None) is paramfile.TUNING_GROUPS


def test_groups_for_by_profile():
    from core import vehicle as V
    cop = V.detect(V.facts_from_params({"ATC_RAT_RLL_P": 0.1}))
    qp = V.detect(V.facts_from_params({"Q_A_RAT_RLL_P": 0.1}))
    unk = V.detect(V.facts_from_params({"SERVO1_FUNCTION": 33.0}))
    heli = V.detect(V.facts_from_params({"ATC_RAT_RLL_P": 0.1}), override="heli")
    assert paramfile.groups_for(cop) is paramfile.COPTER_TUNING_GROUPS and paramfile.groups_for(heli) is paramfile.COPTER_TUNING_GROUPS
    assert paramfile.groups_for(qp) is paramfile.TUNING_GROUPS and paramfile.groups_for(unk) is paramfile.TUNING_GROUPS            # 判不出機型:沿用現行表


def test_grouped_and_diff_use_the_given_group_table(tmp_path):
    a = paramfile.parse(_write(tmp_path / "a.param", "ATC_RAT_RLL_P,0.1" + chr(10) + "MOT_THST_HOVER,0.14" + chr(10) + "Q_A_RAT_RLL_P,0.2" + chr(10)))
    b = paramfile.parse(_write(tmp_path / "b.param", "ATC_RAT_RLL_P,0.15" + chr(10) + "MOT_THST_HOVER,0.14" + chr(10) + "Q_A_RAT_RLL_P,0.3" + chr(10)))
    g = paramfile.COPTER_TUNING_GROUPS
    assert paramfile.grouped(a, g) == {"rate（C）": {"ATC_RAT_RLL_P": 0.1}, "馬達與推力（A／E）": {"MOT_THST_HOVER": 0.14}}
    assert list(paramfile.grouped(a)) == ["VTOL rate（C）"]                                         # 預設表:只有 Q_A_
    d = paramfile.diff(a, b, g)
    assert {c["name"]: c["group"] for c in d["changed"]} == {"ATC_RAT_RLL_P": "rate（C）", "Q_A_RAT_RLL_P": None}
    assert {c["name"]: c["group"] for c in paramfile.diff(a, b)["changed"]} == {"ATC_RAT_RLL_P": None, "Q_A_RAT_RLL_P": "VTOL rate（C）"}


def test_from_params_builds_a_paramfile_from_memory():
    """記憶體裡的參數(例如 log 的 PARM 最後值)→ ``ParamFile``:版本檢查、分組、差異對 .param 檔與 log 一視同仁。"""
    pf = paramfile.from_params({"atc_rat_rll_p": 0.135, "MOT_THST_HOVER": "0.14", "BAD": float("nan"), "WORSE": "x"}, "log124 的 PARM")
    assert pf.values == {"ATC_RAT_RLL_P": 0.135, "MOT_THST_HOVER": 0.14} and pf.fmt == "memory" and pf.path.name == "log124 的 PARM" and pf.bad_lines == [] and pf.duplicates == []
    assert pf.sha256 == paramfile.from_params({"MOT_THST_HOVER": 0.14, "ATC_RAT_RLL_P": 0.135}).sha256            # 與順序、大小寫無關
    assert pf.sha256 != paramfile.from_params({"MOT_THST_HOVER": 0.15, "ATC_RAT_RLL_P": 0.135}).sha256 and len(pf.sha256) == 64
    r = paramfile.check_version(pf, "copter-4.6.1")
    assert r["checked"] and r["unknown"] == [] and r["importable_ok"] is True
    assert list(paramfile.grouped(pf, paramfile.COPTER_TUNING_GROUPS)) == ["rate（C）", "馬達與推力（A／E）"]
    assert "參數檔檢查：log124 的 PARM" in paramfile.to_report(pf, r, None)


def test_report_has_a_vehicle_line_except_for_quadplane(tmp_path):
    """Hero 的 Markdown 逐位元沿用現行 → QuadPlane 不加機型行;多旋翼寫出機型與分組表的選擇;判不出機型要說(並說明沿用 Q_ 表)。"""
    q = paramfile.parse(_write(tmp_path / "q.param", QP_PARAMS))
    c = paramfile.parse(_write(tmp_path / "c.param", COPTER_PARAMS))
    u = paramfile.parse(_write(tmp_path / "u.param", "SERVO1_FUNCTION,33" + chr(10)))
    assert "機型" not in paramfile.to_report(q, None, None)
    md = paramfile.to_report(c, None, None)
    assert "- 機型（由參數名判定，信心 low）：多旋翼 hexa X；調參群組用多旋翼的 ATC_／MOT_／PSC_ 表" in md and "### rate（C）" in md and "VTOL" not in md
    mu = paramfile.to_report(u, None, None)
    assert "機型（由參數名判定，信心 low）：未知" in mu and "沿用 QuadPlane 的 Q_ 表" in mu


def test_run_params_api_carries_the_vehicle_and_picks_the_tables(tmp_path):
    c = _write(tmp_path / "c.param", COPTER_PARAMS)
    q = _write(tmp_path / "q.param", QP_PARAMS)
    prod = api.run_params(c, firmware="copter-4.6.1")
    d = prod.data
    assert list(d)[:3] == ["file", "sha256", "vehicle"] and d["vehicle"]["kind"] == "copter" and d["vehicle"]["confidence"] == "low" and d["vehicle"]["frame_text"] == "hexa X"
    assert d["version_check"]["checked"] and d["version_check"]["importable_ok"]
    assert set(d["grouped"]) >= {"rate（C）", "馬達與推力（A／E）", "垂直與水平位置控制（E／F）", "構型（A）"} and "機型" in prod.md
    r = api.run_params(c, firmware="874611a").data["version_check"]
    assert r["checked"] is False and r["file_kind"] == "copter"                                              # Copter 的檔對 Plane 的名單
    dq = api.run_params(q, firmware="874611a").data
    assert dq["vehicle"]["kind"] == "quadplane" and dq["version_check"]["checked"] is True and list(dq["grouped"])[0] == "VTOL rate（C）"
    assert api.run_params(q, firmware="copter-4.6.1").data["version_check"]["checked"] is False
    forced = api.run_params(q, vehicle="copter").data
    assert forced["vehicle"]["kind"] == "copter" and forced["vehicle"]["overridden"] is True and "Q_A_RAT_RLL_P" not in json.dumps(forced["grouped"])
    # --against:兩份參數的機型都判得出來又不同 → 說出來(差異多半是名稱不重疊,不是參數被改)
    both = api.run_params(c, against=q)
    assert "兩份參數的機型不同（本檔：多旋翼；對照檔：QuadPlane）" in both.data["diff"]["vehicle_note"] and "兩份參數的機型不同" in both.md
    same = api.run_params(q, against=_write(tmp_path / "q2.param", QP_PARAMS.replace("0.25", "0.3")))
    assert "vehicle_note" not in same.data["diff"]


def test_cli_params_vehicle_option_and_copter_firmware(tmp_path, capsys):
    c = _write(tmp_path / "c.param", COPTER_PARAMS)
    out = tmp_path / "o"
    assert pm_main(["params", str(c), "--firmware", "copter-4.6.1", "--out", str(out)]) == 0
    data = json.loads((out / "params.json").read_text(encoding="utf-8"))
    assert data["vehicle"]["kind"] == "copter" and data["version_check"]["importable_ok"] is True
    assert pm_main(["params", str(c), "--firmware", "874611a", "--vehicle", "quadplane", "--out", str(tmp_path / "o2")]) == 0           # 改判成 QuadPlane:對 Plane 名單檢查(Copter 的名字全是未知)
    forced = json.loads((tmp_path / "o2" / "params.json").read_text(encoding="utf-8"))
    assert forced["vehicle"]["kind"] == "quadplane" and forced["version_check"]["checked"] is True and "ATC_RAT_RLL_P" in forced["version_check"]["unknown"]
    with pytest.raises(SystemExit) as e:
        pm_main(["params", str(c), "--vehicle", "plane", "--out", str(tmp_path / "o3")])
    assert e.value.code == 2
    capsys.readouterr()


# ---- 真實資料:由 log 124 的 PARM 輸出的 .param + --firmware copter-4.6.1 → 0 個『未知』(今天對 Plane 名單是 489 / 1154)

def test_real_124_parm_imports_with_zero_unknown_names(tmp_path):
    from tests import real_logs
    from pid_advisor.dflog import DataFlashLog
    path = real_logs.require("124")
    with DataFlashLog(path) as log:
        params, _changes = log.params()
    assert len(params) == 1154
    f = tmp_path / "124.param"
    f.write_text(chr(10).join(f"{n},{v:.9g}" for n, v in sorted(params.items())) + chr(10), encoding="utf-8")        # 與 Mission Planner 匯出同格式(NAME,VALUE)
    prod = api.run_params(f, firmware="copter-4.6.1")
    vc = prod.data["version_check"]
    assert vc["checked"] and vc["unknown"] == [] and vc["renamed"] == [] and vc["importable_ok"] is True and prod.data["n"] == 1154
    assert prod.data["vehicle"]["kind"] == "copter" and prod.data["vehicle"]["frame_text"] == "hexa X"
    groups = prod.data["grouped"]
    assert {"rate（C）", "姿態與命令整形（D）", "濾波（B）", "馬達與推力（A／E）", "垂直與水平位置控制（E／F）", "Loiter／WP（F）"} <= set(groups)
    assert groups["rate（C）"]["ATC_RAT_YAW_P"] == pytest.approx(0.24) and groups["姿態與命令整形（D）"]["ATC_ANG_YAW_P"] == pytest.approx(4.5)
    assert all(k.startswith("ATC_RAT_") for k in groups["rate（C）"]) and all(k.startswith("MOT_") for k in groups["馬達與推力（A／E）"])
    assert all(k.startswith("PSC_") for k in groups["垂直與水平位置控制（E／F）"])
    # 同一份參數(記憶體版)結果相同;Plane 名單不比對(今天會有 489 個未知)
    mem = paramfile.check_version(paramfile.from_params(params, "124"), "copter-4.6.1")
    assert mem["checked"] and mem["unknown"] == []
    wrong = api.run_params(f, firmware="874611a").data["version_check"]
    assert wrong["checked"] is False and wrong["unknown"] == [] and wrong["file_kind"] == "copter"
    forced = paramfile.check_version(paramfile.parse(f), "874611a", paramfile.profile_of(paramfile.parse(f), "quadplane"))
    assert forced["checked"] and len(forced["unknown"]) == 489 and len(forced["renamed"]) == 1             # 計畫記載的『今天』數字:強制用 Plane 名單就是 489 個『未知』(另 1 個是改名表收的 ARMING_CHECK)
    assert "ATC_RAT_YAW_P" in forced["unknown"] and forced["renamed"][0]["old"] == "ARMING_CHECK"
