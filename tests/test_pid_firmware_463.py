"""ArduPlane 4.6.3（``3fc7011a``，Hero 實機）的逐項查證：模式表、欄位單位註記、參數名清單 ``plane-4.6.3``。

整個版本仍是「未查證」（``FirmwareId.verified`` 為 False，``.param`` 匯出閘門不變）：這裡只釘住『已對照 4.6.3 原始碼的那幾項』
（``firmware.PARTIAL_CHECKS``，出處 SRC-463-LOCAL），以及 4.6.3 名單的行為（取自 Hero log 的 PARM，非原始碼）。
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core import pid_types as PT  # noqa: E402
from core import vehicle as V  # noqa: E402
from pid_advisor import firmware, paramfile, segments  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

FW_463 = firmware.FirmwareId("ArduPlane", "4.6.3", "3fc7011a", None, "VER", {})
FW_874 = firmware.FirmwareId("ArduPlane", "4.8.0-dev", "874611aa", None, "VER", {})
FW_OTHER = firmware.FirmwareId("ArduPlane", "4.7.1", "dbe79216", None, "VER", {})


def _write(p, text):
    p.write_text(text, encoding="utf-8")
    return p


# ================================================================ 1. 整個版本仍是未查證

def test_463_is_partially_checked_but_still_unverified_so_export_stays_closed():
    assert "3fc7011a" not in firmware.KNOWN_FIRMWARE and FW_463.verified is False
    checks = firmware.PARTIAL_CHECKS["3fc7011a"]
    assert {"modes", "pid_flags", "PIQR", "RATE", "units"} <= set(checks)
    assert all(":" in checks[k] for k in ("modes", "pid_flags", "PIQR", "RATE"))          # 每項都附 檔名:行號
    qp =V.detect(V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 1.0}))
    assert PT.proposal_gate(qp, FW_463.verified, acknowledged=False).allow_param_export is False      # 匯出只看勾選(2026-11-30),未查證不擋


# ================================================================ 2. 模式表

def test_463_mode_table_is_874611a_without_autoland():
    assert firmware.PLANE_MODES_463 == {n: s for n, s in firmware.PLANE_MODES_874611A.items() if n != 26}
    assert 26 not in firmware.PLANE_MODES_463 and firmware.PLANE_MODES_874611A[26] == "AUTOLAND"
    assert firmware.PLANE_MODE_TABLES["3fc7011a"] == (firmware.PLANE_MODES_463, firmware.PLANE_MODES_463_SOURCE)
    assert firmware.PLANE_MODE_TABLES["874611aa"] == (firmware.PLANE_MODES_874611A, firmware.PLANE_MODES_SOURCE)
    assert set(firmware.Q_MODES) <= set(firmware.PLANE_MODES_463)                          # VTOL 模式編號在 4.6.3 都存在


def test_463_mode_names_have_no_unverified_tag_but_other_versions_still_do():
    for n, s in firmware.PLANE_MODES_463.items():
        assert firmware.mode_name(n, FW_463) == s
        assert firmware.mode_name(n, FW_874) == s                                          # 兩版同名
        assert firmware.mode_name(n, FW_OTHER) == s + "（編號依 874611a，未驗證）"
    assert firmware.mode_name(26, FW_463) == "MODE26" and firmware.mode_name(26, FW_874) == "AUTOLAND"
    assert firmware.mode_name(17, None) == "QSTABILIZE（編號依 874611a，未驗證）"
    copter_fw = firmware.FirmwareId("ArduCopter", "4.6.3", "3fc7011a", None, "VER", {})
    assert firmware.mode_name(17, copter_fw) == "QSTABILIZE?（非 ArduPlane，編號對照不適用）"   # 機型不對仍先擋


def test_mode_names_source_follows_the_checked_table():
    assert firmware.mode_names_source(None, FW_463) == firmware.PLANE_MODES_463_SOURCE
    assert firmware.mode_names_source(None, FW_874) == firmware.PLANE_MODES_SOURCE
    assert firmware.mode_names_source(None, FW_OTHER) == firmware.PLANE_MODES_SOURCE == firmware.mode_names_source()
    cprof = V.detect(V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 2.0}))
    assert firmware.mode_names_source(cprof, FW_463) == V.COPTER_MODES_SOURCE


# ================================================================ 3. 欄位單位

def test_463_field_notes_say_cm_per_s2_for_rate_accel_and_874611a_notes_are_unchanged():
    ades, a = firmware.field_note(FW_463, "RATE", "ADes"), firmware.field_note(FW_463, "RATE", "A")
    assert "cm/s²" in ades and "與 874611a 不同" in ades and "cm/s²" in a
    assert "rad/s" in firmware.field_note(FW_463, "PIQR", "Tar") and "Multi.cpp:458" in firmware.field_note(FW_463, "PIQR", "Tar")
    assert "get_roll_ff" in firmware.field_note(FW_463, "RATE", "ROut")
    assert firmware.field_note(FW_874, "RATE", "ADes").startswith("實際寫入 m/s²")
    assert "未驗證" in firmware.field_note(FW_OTHER, "RATE", "ADes")
    assert all("未驗證" not in firmware.field_note(FW_463, m, f) for m, f in firmware.FIELD_UNIT_NOTES)


# ================================================================ 4. 參數名清單

def test_plane_463_name_list_keys_aliases_and_source():
    names = firmware.load_param_names("plane-4.6.3")
    assert len(names) == 1264
    assert firmware.load_param_names("3fc7011") == names == firmware.load_param_names("3fc7011a") == firmware.load_param_names("PLANE-4.6.3")
    assert {"Q_P_ACCZ_P", "Q_A_ACCEL_R_MAX", "Q_M_THST_EXPO", "QWIK_ENABLE", "Q_A_RAT_RLL_D"} <= names     # 4.6.3 的舊名都在
    assert not {"Q_P_D_ACC_P", "Q_A_ACC_R_MAX"} & names                                                     # 874611a 的新名不在
    assert firmware.param_list_family("plane-4.6.3") == firmware.FAMILY_PLANE == firmware.param_list_family("3fc7011a")
    assert firmware.PARAM_LIST_SOURCE["plane-4.6.3"]["verified_source"] is False
    assert firmware.param_list_key("4.6.3") is None and firmware.param_list_family("4.6.3") is None         # 光寫版本號不夠（Copter 也有 4.6.3）
    with pytest.raises(KeyError):
        firmware.load_param_names("463")


def test_check_version_against_463_uses_no_rename_table(tmp_path):
    pf = paramfile.parse(_write(tmp_path / "x.param", "Q_P_ACCZ_P,0.3\nQ_P_D_ACC_P,0.03\nQ_A_RAT_RLL_P,0.25\n"))
    r = paramfile.check_version(pf, "plane-4.6.3")
    assert r["checked"] is True and r["unknown"] == ["Q_P_D_ACC_P"] and r["renamed"] == [] and r["importable_ok"] is False
    assert "目標就是 ArduPlane 4.6.3" in r["renames_table"] and r["list_source"]["verified_source"] is False
    r874 = paramfile.check_version(pf, "874611a")                                                           # 874611a 照舊：舊名列為改名
    assert [x["old"] for x in r874["renamed"]] == ["Q_P_ACCZ_P"] and "list_source" not in r874
    ok = paramfile.check_version(paramfile.parse(_write(tmp_path / "ok.param", "Q_P_ACCZ_P,0.3\nQ_A_RAT_RLL_P,0.25\n")), "plane-4.6.3")
    assert ok["importable_ok"] is True
    cop = paramfile.parse(_write(tmp_path / "c.param", "ATC_RAT_RLL_P,0.1\nFRAME_CLASS,2\n"))
    assert paramfile.check_version(cop, "plane-4.6.3")["checked"] is False                                  # 家族不同照樣不比


# ================================================================ 5. 真實 Hero log（缺檔就略過）

def test_hero_log_is_463_and_its_names_and_modes_line_up():
    path = real_logs.require("hero")
    with DataFlashLog(path) as log:
        fw = firmware.identify(log)
        params, _changes = log.params()
        seg = segments.segment(log)
        sha = log.sha256
    assert (fw.version, fw.git_hash, fw.verified) == ("4.6.3", "3fc7011a", False)
    assert set(params) == firmware.load_param_names("plane-4.6.3")                                           # 名單就是這份 log 的 PARM
    header = firmware.PARAM_NAME_LISTS["plane-4.6.3"].read_text(encoding="utf-8").splitlines()[1]
    assert sha in header
    modes = [s for s in seg["segments"] if s["kind"] == "mode"]
    assert {s["detail"]["name"] for s in modes} == {"QSTABILIZE", "QHOVER", "QLOITER"}
    assert {s["detail"]["names_source"] for s in modes} == {firmware.PLANE_MODES_463_SOURCE}


def test_hero_log_units_match_the_463_notes():
    """PIQR.Act 是 rad/s（RATE.R 是 deg/s）、RATE.A 是 cm/s²（懸停附近幅度約 1 m/s² ⇒ 數十到上百）。

    在 PIQR（25 Hz）的時刻取 RATE.R（200 Hz）來比：反過來把 25 Hz 內插到 200 Hz 會被 RATE 裡約 50 Hz 的成分混疊拉偏（比值只剩約 44）。"""
    path = real_logs.require("hero")
    with DataFlashLog(path) as log:
        r = log.read("RATE", ("R", "A"))
        q = log.read("PIQR", ("Act",))
    air = lambda t: ((t > 63.3) & (t < 180.9)) | ((t > 264.7) & (t < 323.5))  # noqa: E731
    m, mq = air(r["t"]), air(q["t"])
    ra = np.asarray(r["A"][m], float)
    act = np.asarray(q["Act"][mq], float)
    rr = np.interp(q["t"][mq], r["t"][m], np.asarray(r["R"][m], float))
    ratio = float(np.dot(rr, act) / np.dot(act, act))
    assert abs(ratio - 180.0 / np.pi) / (180.0 / np.pi) < 0.03
    p1, p99 = np.percentile(ra, [1, 99])
    assert p99 - p1 > 20.0                                                                                    # m/s² 的話只有個位數
