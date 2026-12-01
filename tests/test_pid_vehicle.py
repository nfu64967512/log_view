"""機型模型 ``core/vehicle.py``(VehicleProfile + detect + 自帶模式表 + LOG_BITMASK + 馬達幾何)的測試。

* **偵測**:14 組竄改 facts(固定翼 / 缺 Q_ENABLE / 傾轉 / 尾座 / 直升機 / 矛盾 / 無韌體字串 / rover / 空)、規則逐條、覆寫、只有 Hero 的 PIDR 事實時不可判成 copter;
* **兩種讀取介面事實相同**:``facts_from_index == facts_from_reader``(Hero 與 117~124,以及 sample bin);真實 log 缺檔就略過、檔案被換掉就失敗(``tests/real_logs.py``);
* **與 ``core.tuning._vehicle`` 的差分**:10 個 sim 情境、``make_log`` 變體、dfsynth、後備分支、Hero、124——唯一允許的差異是『Plane 沒有 Q_ENABLE 卻有 Q_ 證據』;
* **模式表**:Hero 的模式文字與舊 ``firmware.mode_name`` 相同、Copter 0/2/5/9/28、25 的兩種拼法、與第三方解析函式庫的表對照;
* **LOG_BITMASK / 參數命名 / 幾何守門 / CRt 單位陷阱**。
"""

from __future__ import annotations

import ast
import dataclasses
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from pymavlink import mavutil  # noqa: E402

from core import vehicle as V  # noqa: E402
from core.dflog import LogIndex  # noqa: E402
from pid_advisor import balance, firmware  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import pid_dfsynth as dfsynth  # noqa: E402
from tests import pid_scope as ps  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

ROOT = Path(__file__).resolve().parents[1]
FW_PLANE = "ArduPlane V4.6.3 (3fc7011a)"
FW_COPTER = "ArduCopter V4.6.1 (57591cb8)"


def F(**kw) -> V.LogFacts:
    """測試用 facts:fields 可以直接給名稱序列。"""
    fl = kw.pop("fields", {})
    if not isinstance(fl, dict):
        fl = {n: frozenset({"TimeUS"}) for n in fl}
    return V.LogFacts(fields=fl, **kw)


# ================================================================ 1. 偵測:14 組竄改 facts

TAMPERED = {
    "plane Q_ENABLE=0": (F(ver_fws=FW_PLANE, params={"Q_ENABLE": 0.0}), V.KIND_PLANE, V.CONF_HIGH, False),
    "plane 沒有 Q 證據": (F(ver_fws=FW_PLANE, params={"PTCH2SRV_P": 1.0}), V.KIND_PLANE, V.CONF_MEDIUM, False),
    "plane 缺 Q_ENABLE 但有 Q_A_": (F(ver_fws=FW_PLANE, params={"Q_A_RAT_RLL_P": 0.2}), V.KIND_QUADPLANE, V.CONF_MEDIUM, True),
    "plane Q_ENABLE=1 傾轉": (F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0, "Q_TILT_ENABLE": 1.0}), V.KIND_QUADPLANE, V.CONF_HIGH, True),
    "plane Q_ENABLE=1 尾座": (F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0, "Q_TAILSIT_ENABLE": 1.0}), V.KIND_QUADPLANE, V.CONF_HIGH, True),
    "copter 直升機 FRAME_CLASS=6": (F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 6.0}), V.KIND_HELI, V.CONF_HIGH, False),
    "只有 VER.BU=13": (F(ver_bu=13), V.KIND_HELI, V.CONF_MEDIUM, False),
    "copter quad": (F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 1.0, "FRAME_TYPE": 1.0, "ATC_RAT_RLL_P": 0.1}), V.KIND_COPTER, V.CONF_HIGH, True),
    "無韌體字串 + ATC_": (F(params={"ATC_RAT_RLL_P": 0.1}), V.KIND_COPTER, V.CONF_LOW, True),
    "無韌體字串 + PIQR": (F(fields=["PIQR"]), V.KIND_QUADPLANE, V.CONF_LOW, True),
    "全空": (F(), V.KIND_UNKNOWN, V.CONF_LOW, False),
    "copter + Q_ENABLE(矛盾)": (F(ver_fws=FW_COPTER, params={"Q_ENABLE": 1.0}), V.KIND_COPTER, V.CONF_LOW, True),
    "rover": (F(ver_fws="ArduRover V4.6.0 (abcdef12)"), V.KIND_UNKNOWN, V.CONF_LOW, False),
    "只有讀取器說 plane": (F(reader_vehicle="plane", fields=["PIQR", "QTUN"]), V.KIND_QUADPLANE, V.CONF_MEDIUM, True),
}


def test_there_are_fourteen_tampered_fact_sets():
    assert len(TAMPERED) == 14


@pytest.mark.parametrize("name", list(TAMPERED))
def test_tampered_facts_are_classified_correctly(name):
    facts, kind, conf, supported = TAMPERED[name]
    p = V.detect(facts)
    assert (p.kind, p.confidence, p.supported) == (kind, conf, supported), (name, p.evidence, p.reason)
    assert p.label == V.KIND_LABELS[kind]
    assert bool(p.reason) == (not supported)                                  # 不支援一定附原因,支援一定沒有
    assert p.is_vtol_family == supported and not p.overridden
    assert all(isinstance(e, str) and e for e in p.evidence) and (p.evidence or name == "全空")


def test_tampered_details():
    p = V.detect(TAMPERED["plane Q_ENABLE=0"][0])
    assert "固定翼" in p.reason and "Q_ENABLE=0" in p.evidence and p.att == "" and p.pid_msgs == {} and p.thr_msg == "CTUN"
    p = V.detect(TAMPERED["plane 缺 Q_ENABLE 但有 Q_A_"][0])
    assert p.att == "Q_A_" and any("Q_ENABLE 未記錄" in e and "Q_A_RAT_RLL_P" in e for e in p.evidence)
    for name, layout in (("plane Q_ENABLE=1 傾轉", "tilt"), ("plane Q_ENABLE=1 尾座", "tailsitter")):
        p = V.detect(TAMPERED[name][0])
        assert p.lift_layout == layout and p.geometry is None and any("初步" in e for e in p.evidence)      # 傾轉 / 尾座:同一組控制器,但不聲稱幾何
    assert V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0})).lift_layout == "fixed_lift"
    p = V.detect(TAMPERED["copter 直升機 FRAME_CLASS=6"][0])
    assert "直升機" in p.reason and p.frame_class == 6 and "FRAME_CLASS=6" in p.evidence
    assert V.HELI_FRAME_CLASSES == (6, 11, 13)
    for cls in (6, 11, 13):                                                   # Heli、Heli_Dual、HeliQuad(用字面值,不跟著常數一起被改掉)
        assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": float(cls)})).kind == V.KIND_HELI
    for cls in (1, 2, 3, 5, 7, 14):
        assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": float(cls)})).kind == V.KIND_COPTER
    p = V.detect(TAMPERED["只有 VER.BU=13"][0])
    assert p.fw_vehicle == "ArduCopter" and "VER.BU=13" in p.evidence
    p = V.detect(TAMPERED["copter + Q_ENABLE(矛盾)"][0])
    assert any("警告" in e and "矛盾" in e for e in p.evidence)
    p = V.detect(TAMPERED["全空"][0])
    assert "無法判定機型" in p.reason and p.fw_vehicle is None and p.modes == {} and p.att == ""
    p = V.detect(TAMPERED["rover"][0])
    assert p.fw_vehicle == "ArduRover" and "ArduRover" in p.reason and p.kind == V.KIND_UNKNOWN


def test_pidr_alone_never_means_copter():
    """QuadPlane 的 log 也有 PIDR/PIDP/PIDY(Hero 5285 列)——那是固定翼控制器。只有這些事實、沒有韌體字串時絕不判成 copter。"""
    for fields in (["PIDR", "PIDP", "PIDY"], ["PIDR", "PIDP", "PIDY", "CTUN"], ["PIDR", "PIDP", "PIDY", "PIDE", "PIDN", "RATE"]):
        p = V.detect(F(fields=fields))
        assert p.kind == V.KIND_UNKNOWN and not p.supported, fields
    # 多旋翼的證據是 PIDA(多旋翼高度 PID)+ CTUN,或 ATC_ 參數
    assert V.detect(F(fields=["PIDR", "PIDA", "CTUN"])).kind == V.KIND_COPTER
    # 有 PIQR 就是 QuadPlane 的 VTOL 控制器,即使同時有 PIDR
    p = V.detect(F(fields=["PIDR", "PIDP", "PIDY", "PIQR", "PIQP", "PIQY", "QTUN"]))
    assert (p.kind, p.confidence) == (V.KIND_QUADPLANE, V.CONF_LOW)


def test_firmware_string_sources_and_priority():
    # VER.FWS 優先於 MSG;MSG 優先於 VER.BU;VER.BU 優先於讀取器
    p = V.detect(F(ver_fws=FW_PLANE, texts=(FW_COPTER,), ver_bu=2, reader_vehicle="copter", params={"Q_ENABLE": 1.0}))
    assert (p.kind, p.fw_vehicle, p.fw_version, p.fw_hash) == (V.KIND_QUADPLANE, "ArduPlane", "4.6.3", "3fc7011a") and p.evidence[0].startswith("VER:")
    p = V.detect(F(texts=("GPS 1: detected", "ArduCopter V4.5.7 (2A3DC4B7)"), ver_bu=3, reader_vehicle="plane"))
    assert (p.kind, p.fw_version, p.fw_hash) == (V.KIND_COPTER, "4.5.7", "2a3dc4b7") and p.evidence[0].startswith("MSG:")             # hash 一律小寫
    p = V.detect(F(ver_bu=3, reader_vehicle="copter", params={"Q_ENABLE": 1.0}))
    assert (p.kind, p.fw_vehicle, p.fw_version) == (V.KIND_QUADPLANE, "ArduPlane", None) and p.evidence[0] == "VER.BU: ArduPlane"
    # 模擬資料:沒有 VER/MSG,靠讀取器自己的 vehicle(MSG 文字 'ArduCopter V4.5.7 (test)' 的括號不是 hash,不算版本字串)
    p = V.detect(F(texts=("ArduCopter V4.5.7 (test)",), reader_vehicle="copter"))
    assert (p.kind, p.confidence, p.fw_vehicle) == (V.KIND_COPTER, V.CONF_HIGH, None) and "reader.vehicle=copter" in p.evidence
    p = V.detect(F(reader_vehicle="plane", params={"Q_ENABLE": 1.0}))
    assert (p.kind, p.confidence) == (V.KIND_QUADPLANE, V.CONF_HIGH)
    for rv, fw in (("rover", "ArduRover"), ("sub", "ArduSub"), ("tracker", "AntennaTracker"), ("blimp", "Blimp")):
        p = V.detect(F(reader_vehicle=rv))
        assert p.kind == V.KIND_UNKNOWN and fw in p.reason
    assert V.detect(F(reader_vehicle="heli")).kind == V.KIND_HELI
    # 沒有 hash 的版本字串不被接受(與 pid_advisor.firmware._VER_RE 相同)
    assert V.detect(F(ver_fws="ArduCopter V4.6.1")).kind == V.KIND_UNKNOWN


def test_fw_source_records_where_the_firmware_string_came_from():
    """``fw_source``(Stage 4):``firmware.identify`` 的來源欄位('VER' / 'MSG')由它而來,機型 / 版本字串只在 ``detect`` 解析一次。
    只有 build type(VER.BU)不是韌體字串;它不進 ``to_dict``(輸出檔的 ``vehicle`` 鍵形狀不變)。"""
    assert V.detect(F(ver_fws=FW_COPTER)).fw_source == "VER"
    assert V.detect(F(ver_fws="garbage", texts=(FW_COPTER,))).fw_source == "MSG"
    assert V.detect(F(texts=(FW_COPTER,))).fw_source == "MSG"
    assert V.detect(F(ver_bu=2)).fw_source == "VER.BU" and V.detect(F()).fw_source == "none"
    assert V.detect(F(ver_fws=FW_COPTER), override="quadplane").fw_source == "VER"                     # 覆寫只改機型判斷,不改韌體字串的來源
    assert "fw_source" not in V.detect(F(ver_fws=FW_COPTER)).to_dict()


def test_no_firmware_string_rules_and_their_order():
    assert (V.detect(F(params={"Q_A_RAT_RLL_P": 0.1})).kind, V.detect(F(fields=["PIQR"])).kind) == (V.KIND_QUADPLANE, V.KIND_QUADPLANE)
    assert V.detect(F(params={"ATC_RAT_RLL_P": 0.1})).kind == V.KIND_COPTER
    assert V.detect(F(fields=["PIDA", "CTUN"])).kind == V.KIND_COPTER
    p = V.detect(F(fields=["ATT"]))                                       # core.tuning._vehicle 的後備:有 ATT 就當 copter(信心 low)
    assert (p.kind, p.confidence) == (V.KIND_COPTER, V.CONF_LOW)
    assert V.detect(F(fields=["PIDA"])).kind == V.KIND_UNKNOWN            # 單獨的 PIDA(沒有 CTUN)不夠
    p = V.detect(F(params={"Q_A_RAT_RLL_P": 0.1, "ATC_RAT_RLL_P": 0.1}))  # 兩種前綴都有 = 矛盾:仍依序判 quadplane,但附警告
    assert p.kind == V.KIND_QUADPLANE and p.confidence == V.CONF_LOW and any("矛盾" in e for e in p.evidence)
    # .param 檔:只有參數
    assert V.detect(V.facts_from_params({"ATC_RAT_RLL_P": 0.135, "MOT_THST_HOVER": 0.3})).kind == V.KIND_COPTER
    assert V.detect(V.facts_from_params({"Q_A_RAT_RLL_P": 0.135, "Q_ENABLE": 1})).kind == V.KIND_QUADPLANE
    assert V.detect(V.facts_from_params({"SERVO1_FUNCTION": 33})).kind == V.KIND_UNKNOWN
    assert V.facts_from_params({"a": 1}).params == {"a": 1.0} and V.facts_from_params({}).fields == {}


def test_override_wins_and_keeps_the_detection_in_the_evidence():
    facts = TAMPERED["plane Q_ENABLE=1 傾轉"][0]
    base = V.detect(facts)
    p = V.detect(facts, override=V.KIND_COPTER)
    assert (p.kind, p.confidence, p.overridden, p.supported, p.att, p.thr_msg) == (V.KIND_COPTER, V.CONF_HIGH, True, True, "ATC_", "CTUN")
    assert any("手動改判" in e and base.label in e for e in p.evidence) and p.reason == ""
    assert V.detect(F(ver_fws=FW_COPTER), override=V.KIND_QUADPLANE).att == "Q_A_"
    p = V.detect(F(ver_fws=FW_COPTER), override=V.KIND_PLANE)
    assert (p.kind, p.supported, p.overridden) == (V.KIND_PLANE, False, True) and "固定翼" in p.reason
    assert V.detect(F(ver_fws=FW_COPTER), override=V.KIND_HELI).supported is False
    assert V.detect(F(ver_fws=FW_COPTER), override=V.KIND_COPTER).overridden is True        # 指定與偵測一致也算手動指定
    for bad in ("quad", "Copter", "", "multirotor"):
        with pytest.raises(ValueError, match="未知的機型覆寫"):
            V.detect(F(), override=bad)


def test_detect_is_pure_and_deterministic():
    facts = F(ver_fws=FW_PLANE, texts=("QuadPlane Frame: QUAD/X",), params={"Q_ENABLE": 1.0, "Q_FRAME_CLASS": 1.0, "Q_FRAME_TYPE": 1.0}, fields=["PIQR", "QTUN"], modes=(17, 18))
    before = dataclasses.replace(facts, params=dict(facts.params))
    a, b = V.detect(facts), V.detect(facts)
    assert a == b and hash(a) == hash(b) and facts == before and facts.params == before.params
    assert a != V.detect(facts, override=V.KIND_COPTER)
    # 表是每個 profile 自己的副本:改一個 profile 的模式表不會影響之後的偵測或模組常數
    a.modes[17] = "X"
    a.pid_msgs["roll"] = "X"
    a.log_bits["att_fast"] = 0
    c = V.detect(facts)
    assert c.modes[17] == "QSTABILIZE" and c.pid_msgs["roll"] == "PIQR" and c.log_bits["att_fast"] == 1 and V.PLANE_MODES[17] == "QSTABILIZE"
    for bad in ("nan", float("nan"), float("inf"), None, "abc"):                       # Q_ENABLE 不是有限數字 = 當作沒記錄
        p = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": bad}))
        assert p.kind == V.KIND_PLANE and p.confidence == V.CONF_MEDIUM, bad


def test_frame_text_and_class_names():
    p = V.detect(F(ver_fws=FW_PLANE, texts=(FW_PLANE, "QuadPlane Frame: QUAD/X"), params={"Q_ENABLE": 1.0}))
    assert p.frame_text == "quad X"                                                 # Hero 的開機訊息是 'QuadPlane Frame: QUAD/X'
    p = V.detect(F(ver_fws=FW_COPTER, texts=("Frame: QUAD/PLUS", "Frame: HEXA/X")))
    assert p.frame_text == "hexa X"                                                 # 最後一筆勝出(同 core.tuning._frame_text)
    p = V.detect(F(ver_fws=FW_COPTER, texts=(FW_COPTER,), params={"FRAME_CLASS": 2.0, "FRAME_TYPE": 0.0}))
    assert (p.frame_text, p.frame_class, p.frame_type) == ("hexa +", 2, 0)
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 2.0})).frame_text == "hexa"
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 99.0, "FRAME_TYPE": 77.0})).frame_text == "class 99 type 77"
    # 同樣的 class 編號 10:Copter 文件是 BiCopter,Plane 的 Q_FRAME_CLASS 文件是 Single/Dual
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 10.0})).frame_text == "bicopter"
    assert V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0, "Q_FRAME_CLASS": 10.0})).frame_text == "single/dual"
    # QuadPlane 讀 Q_FRAME_*,不讀 FRAME_*
    p = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0, "Q_FRAME_CLASS": 2.0, "Q_FRAME_TYPE": 1.0, "FRAME_CLASS": 1.0}))
    assert (p.frame_class, p.frame_type, p.geometry.name) == (2, 1, "hexa X")
    assert V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 0.0, "Q_FRAME_CLASS": 1.0})).frame_class is None             # 固定翼沒有框架概念


def test_unknown_mode_numbers_are_recorded_but_do_not_change_the_verdict():
    p = V.detect(F(ver_fws=FW_COPTER, modes=(0, 5, 77)))
    assert p.kind == V.KIND_COPTER and any("77" in e and "模式表" in e for e in p.evidence)
    assert not any("模式表" in e for e in V.detect(F(ver_fws=FW_COPTER, modes=(0, 5, 28))).evidence)


def test_profile_naming_helpers():
    cp = V.detect(F(ver_fws=FW_COPTER))
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    assert (cp.p("att", "RAT_RLL_P"), qp.p("att", "RAT_RLL_P")) == ("ATC_RAT_RLL_P", "Q_A_RAT_RLL_P")
    assert (cp.p("mot", "THST_HOVER"), qp.p("mot", "THST_HOVER")) == ("MOT_THST_HOVER", "Q_M_THST_HOVER")
    assert (cp.p("pos", "ACCZ_P"), qp.p("pos", "ACCZ_P")) == ("PSC_ACCZ_P", "Q_P_ACCZ_P")
    assert (cp.p("frame", "FRAME_CLASS"), qp.p("frame", "FRAME_CLASS")) == ("FRAME_CLASS", "Q_FRAME_CLASS")
    assert (cp.pid_msgs["yaw"], qp.pid_msgs["yaw"], cp.pid_msgs["alt"], qp.pid_msgs["alt"]) == ("PIDY", "PIQY", "PIDA", "PIQA") and (cp.thr_msg, qp.thr_msg) == ("CTUN", "QTUN")
    assert cp.att_sources == qp.att_sources == ("ATT",)                              # ANG 屬於行為變更(Stage 15)
    for q, c in (("Q_A_RAT_RLL_P", "ATC_RAT_RLL_P"), ("Q_M_THST_HOVER", "MOT_THST_HOVER"), ("Q_P_POSZ_P", "PSC_POSZ_P"), ("Q_WP_SPEED", "WPNAV_SPEED"),
                 ("Q_LOIT_SPEED", "LOIT_SPEED"), ("Q_FRAME_CLASS", "FRAME_CLASS")):
        assert qp.canon(q) == c and qp.real(c) == q and cp.canon(c) == c and cp.real(c) == c
    for same in ("Q_ENABLE", "Q_ASSIST_SPEED", "Q_TRANS_DECEL", "INS_GYRO_FILTER", "LOG_BITMASK", "ATC_RAT_RLL_P"):       # 沒有多旋翼對應 / 本來就是規範名:原樣
        assert qp.canon(same) == same
    assert qp.real("INS_GYRO_FILTER") == "INS_GYRO_FILTER"
    with pytest.raises(ValueError):
        cp.p("bogus", "X")
    for kind in (V.KIND_PLANE, V.KIND_UNKNOWN):
        with pytest.raises(ValueError, match="沒有多旋翼"):
            V.detect(F(ver_fws=FW_PLANE) if kind == V.KIND_PLANE else F()).p("att", "RAT_RLL_P")
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 6.0})).p("att", "RAT_RLL_P") == "ATC_RAT_RLL_P"      # 直升機用 Copter 的名稱(只為了顯示)
    # resolve:以 log 自己的 PARM 為準,依別名順序取第一個真的存在的真實名稱
    assert cp.resolve({"ATC_ACC_R_MAX": 1.0}, "ATC_ACCEL_R_MAX", "ATC_ACC_R_MAX") == "ATC_ACC_R_MAX"
    assert qp.resolve({"Q_A_ACCEL_R_MAX": 1.0}, "ATC_ACCEL_R_MAX", "ATC_ACC_R_MAX") == "Q_A_ACCEL_R_MAX"
    assert qp.resolve({"Q_A_ACCEL_R_MAX": 1.0, "Q_A_ACC_R_MAX": 2.0}, "ATC_ACC_R_MAX", "ATC_ACCEL_R_MAX") == "Q_A_ACC_R_MAX"       # 別名順序決定
    assert cp.resolve({"Q_A_ACCEL_R_MAX": 1.0}, "ATC_ACCEL_R_MAX") is None                                              # Copter 不會去找 Q_ 名稱
    assert cp.resolve({}, "ATC_ACCEL_R_MAX") is None


def test_chip_text_and_to_dict():
    p = V.detect(F(ver_fws=FW_COPTER, texts=("Frame: HEXA/X",), params={"FRAME_CLASS": 2.0, "FRAME_TYPE": 1.0}))
    assert p.chip_text == "多旋翼 hexa X · ArduCopter 4.6.1"
    q = V.detect(F(ver_fws=FW_PLANE, texts=("QuadPlane Frame: QUAD/X",), params={"Q_ENABLE": 1.0}))
    assert q.chip_text == "QuadPlane quad X · ArduPlane 4.6.3"
    assert V.detect(F()).chip_text == "未知"
    d = q.to_dict()
    assert json.loads(json.dumps(d, ensure_ascii=False)) == d                                  # JSON 就緒
    assert d["kind"] == "quadplane" and d["firmware"] == {"vehicle": "ArduPlane", "version": "4.6.3", "hash": "3fc7011a"} and d["prefix"]["att"] == "Q_A_"
    assert d["pid_msgs"]["roll"] == "PIQR" and d["evidence"] == list(q.evidence) and d["overridden"] is False


# ================================================================ 2. 兩種讀取介面的事實相同 + 真實 log

class _Opened:
    """一次開一份真實 log(``LogIndex.open_dataflash``)並快取;``DataFlashLog.from_index`` 共用同一份索引(整個專案只有一個讀取器)。"""

    def __init__(self) -> None:
        self.index: dict[str, LogIndex] = {}
        self.log: dict[str, DataFlashLog] = {}

    def get(self, key: str) -> tuple[LogIndex, DataFlashLog]:
        path = real_logs.require(key)
        if key not in self.index:
            ix = self.index[key] = LogIndex.open_dataflash(path)
            self.log[key] = DataFlashLog.from_index(ix, path)
        return self.index[key], self.log[key]

    def release(self, key: str) -> None:
        self.log.pop(key, None)
        self.index.pop(key, None)


@pytest.fixture(scope="module")
def opened():
    return _Opened()


@pytest.fixture(scope="module")
def hero(opened):
    ix, log = opened.get("hero")
    return ix, log


@pytest.fixture(scope="module")
def c124(opened):
    ix, log = opened.get("124")
    return ix, log


def _assert_facts_agree(ix: LogIndex, log: DataFlashLog) -> V.LogFacts:
    a, b = V.facts_from_index(ix), V.facts_from_reader(log)
    for f in dataclasses.fields(V.LogFacts):                       # 逐欄比對,失敗訊息才看得出哪一欄
        assert getattr(a, f.name) == getattr(b, f.name), f.name
    assert a == b
    return a


def test_facts_agree_on_synthetic_logs(tmp_path):
    """合成 log(含缺 VER/MSG、缺 PARM、2 個 VIBE instance、yaw 飛行):兩種讀取介面抽出的 facts 相同。"""
    variants = {
        "flight": dict(),
        "no_ver_msg": dict(include={"PARM", "RATE", "PIQR", "PIQP", "PIQY", "QTUN", "ARM", "MODE", "STAT"}),
        "no_parm": dict(include={"VER", "MSG", "RATE", "PIQR", "PIQP", "PIQY", "PIQA", "QTUN", "ARM", "MODE", "STAT"}),
        "only_rate": dict(include={"RATE", "ARM", "MODE"}),
        "vibe2": dict(vibe_instances=2),
    }
    for name, kw in variants.items():
        path = dfsynth.make_flight(tmp_path / f"{name}.BIN", **kw)
        ix = LogIndex.open_dataflash(path)
        with DataFlashLog.from_index(ix, path) as log:
            facts = _assert_facts_agree(ix, log)
        assert facts.modes == ((17, 18) if "MODE" in (kw.get("include") or {"MODE"}) else ()), name
    p = V.detect(V.facts_from_reader(DataFlashLog(dfsynth.make_flight(tmp_path / "x.BIN", include={"RATE", "ARM", "MODE"}))))
    assert p.kind == V.KIND_UNKNOWN                                                    # 只有 RATE:什麼都判不出
    assert V.detect(V.facts_from_reader(DataFlashLog(dfsynth.make_flight(tmp_path / "y.BIN", include={"PARM", "RATE", "PIQR", "ARM", "MODE"})))).kind == V.KIND_QUADPLANE


def test_hero_is_a_high_confidence_quad_x_quadplane(hero):
    ix, log = hero
    facts = _assert_facts_agree(ix, log)
    assert facts.reader_vehicle == "plane" and facts.ver_fws == FW_PLANE and facts.ver_bu == 3
    assert facts.modes[:3] == (17, 18, 19) and facts.texts[0] == FW_PLANE and "QuadPlane Frame: QUAD/X" in facts.texts
    assert {"PIQR", "PIQP", "PIQY", "PIQA", "QTUN", "PIDR", "PIDP", "PIDY", "STAT", "RATE", "ATT"} <= set(facts.fields)
    assert not ({"FMT", "FMTU", "UNIT", "MULT"} & set(facts.fields)) and all("TimeUS" not in v for v in facts.fields.values())
    p = V.detect(facts)
    assert (p.kind, p.confidence, p.supported, p.label) == (V.KIND_QUADPLANE, V.CONF_HIGH, True, "QuadPlane")
    assert (p.fw_vehicle, p.fw_version, p.fw_hash) == ("ArduPlane", "4.6.3", "3fc7011a")
    assert (p.frame_class, p.frame_type, p.frame_text, p.lift_layout) == (1, 1, "quad X", "fixed_lift") and p.geometry.name == "quad X"
    assert p.evidence == ("VER: ArduPlane V4.6.3", "Q_ENABLE=1")
    assert log.profile == p and log.profile is log.profile                  # 轉接器的惰性 profile:快取、與直接偵測相同
    assert p.chip_text == "QuadPlane quad X · ArduPlane 4.6.3"
    # Hero 只有 PIDR 事實、拿掉所有韌體字串與 Q 證據時,不可判成 copter(PIDR/PIDP/PIDY 是固定翼控制器)
    stripped = dataclasses.replace(facts, reader_vehicle=None, ver_fws=None, ver_bu=None, texts=(), params={},
                                   fields={n: v for n, v in facts.fields.items() if n in ("PIDR", "PIDP", "PIDY", "PIDE", "PIDN", "RATE", "CTUN")})
    assert V.detect(stripped).kind == V.KIND_UNKNOWN
    # 留著 PIQR 與 QTUN 的 facts(沒有韌體字串)= quadplane/low
    q_only = dataclasses.replace(facts, reader_vehicle=None, ver_fws=None, ver_bu=None, texts=(), params={})
    assert (V.detect(q_only).kind, V.detect(q_only).confidence) == (V.KIND_QUADPLANE, V.CONF_LOW)


@pytest.mark.parametrize("key", ["117", "118", "119", "120", "122", "123", "124"])
def test_copter_logs_are_high_confidence_hexa_x(key, opened):
    ix, log = opened.get(key)
    facts = _assert_facts_agree(ix, log)
    p = V.detect(facts)
    assert (p.kind, p.confidence, p.supported) == (V.KIND_COPTER, V.CONF_HIGH, True), p.evidence
    assert (p.fw_vehicle, p.fw_version, p.fw_hash) == ("ArduCopter", "4.6.1", "57591cb8")
    assert (p.frame_class, p.frame_type, p.frame_text, p.lift_layout) == (2, 1, "hexa X", "") and p.geometry.name == "hexa X"
    assert p.evidence == ("VER: ArduCopter V4.6.1", "FRAME_CLASS=2") and "Frame: HEXA/X" in facts.texts
    assert "PIQR" not in facts.fields and "QTUN" not in facts.fields and "Q_ENABLE" not in facts.params
    assert log.profile == p
    assert not any("模式表" in e for e in p.evidence)                         # 這些 log 的模式編號都在 Copter 表內
    if key != "124":
        opened.release(key)


def test_copter_121_one_gigabyte_log_is_detected_from_the_shared_reader(opened):
    """1 GB 的飛行 log:偵測只讀 VER / MSG / PARM / MODE 與格式表,不碰大訊息(實測 facts 約 0.13 s)。"""
    ix, log = opened.get("121")
    facts = _assert_facts_agree(ix, log)
    p = V.detect(facts)
    assert (p.kind, p.confidence, p.frame_text) == (V.KIND_COPTER, V.CONF_HIGH, "hexa X")
    opened.release("121")


@pytest.mark.parametrize("name", ["sample_sim.bin", "sample_multi_flight.bin"])
def test_sample_bins_are_copters_named_by_their_msg(name):
    path = ROOT / "output" / name
    if not path.is_file():
        pytest.skip(f"{path} 不在這台機器上")
    ix = LogIndex.open_dataflash(path)
    with DataFlashLog.from_index(ix, path) as log:
        facts = _assert_facts_agree(ix, log)
        p = V.detect(facts)
    assert (p.kind, p.confidence, p.fw_vehicle, p.fw_version, p.frame_text) == (V.KIND_COPTER, V.CONF_HIGH, "ArduCopter", "4.5.7", "quad X")
    assert p.evidence[0] == "MSG: ArduCopter V4.5.7"            # 這兩個 bin 的 VER 訊息沒有版本字串,版本取自 MSG


def test_facts_cost_is_negligible_next_to_the_open(hero):
    import time
    ix, log = hero
    t0 = time.perf_counter()
    for _ in range(20):
        V.facts_from_reader(log)
    assert (time.perf_counter() - t0) / 20 < 0.05


# ================================================================ 3. 與 core.tuning._vehicle 的差分

def _legacy_family(v: dict) -> str:
    """``core.tuning._vehicle`` 的結果 → VehicleProfile.kind。"""
    if v["vehicle"] == "copter":
        return V.KIND_COPTER
    if v["vehicle"] == "heli":
        return V.KIND_HELI
    if v["vehicle"] == "plane":
        return V.KIND_QUADPLANE if v["quadplane"] else V.KIND_PLANE
    return V.KIND_UNKNOWN


def _differences(ix: LogIndex, prof: V.VehicleProfile) -> list[str]:
    """profile 與舊的 ``core.tuning._vehicle`` 的不同之處(空 = 一致)。"""
    from core import tuning as T
    v = T._vehicle(ix, ix.param_values())
    out = []
    if _legacy_family(v) != prof.kind:
        out.append(f"kind legacy={_legacy_family(v)} profile={prof.kind}/{prof.confidence}")
    if v["supported"] != prof.supported:
        out.append(f"supported legacy={v['supported']} profile={prof.supported}")
    if v["supported"] and prof.supported:
        if v["prefix"] != prof.att:
            out.append(f"prefix {v['prefix']} != {prof.att}")
        if {k: n for k, n in prof.pid_msgs.items() if k != "alt"} != v["pid_msg"]:
            out.append(f"pid_msgs {v['pid_msg']} != {prof.pid_msgs}")
        if v["frame_class"] != prof.frame_class:
            out.append(f"frame_class {v['frame_class']} != {prof.frame_class}")
        if v["frame"] != prof.frame_text:
            out.append(f"frame {v['frame']!r} != {prof.frame_text!r}")
    return out


def _is_the_one_allowed_difference(ix: LogIndex, prof: V.VehicleProfile) -> bool:
    """計畫 3.3:Plane 沒有 Q_ENABLE 卻有 Q_ 馬達 / 姿態證據 → profile 給 quadplane/medium,舊 ``_vehicle`` 給 plane(不支援)。"""
    from core import tuning as T
    v = T._vehicle(ix, ix.param_values())
    return (v["vehicle"] == "plane" and not v["quadplane"] and "Q_ENABLE" not in ix.param_values()
            and (prof.kind, prof.confidence) == (V.KIND_QUADPLANE, V.CONF_MEDIUM) and any("Q_ENABLE 未記錄" in e for e in prof.evidence))


def _profile_of(ix: LogIndex) -> V.VehicleProfile:
    return V.detect(V.facts_from_index(ix))


def test_differential_ten_sim_scenarios_match_the_legacy_router():
    from core import sim_tuning as ST
    assert len(ST.SCENARIOS) == 10
    for i, sc in enumerate(ST.SCENARIOS):
        for frame in ("quad", "hexa") if i == 0 else ("hexa",) if i % 2 else ("quad",):
            ld, _ = ST.make_tuning_sim(sc, duration_s=40.0, fast_log=bool(i % 2), frame=frame)
            prof = _profile_of(ld.index)
            assert _differences(ld.index, prof) == [], (sc, frame)
            assert (prof.kind, prof.confidence, prof.frame_text) == (V.KIND_COPTER, V.CONF_HIGH, f"{frame} X")        # 模擬資料:靠讀取器的 vehicle
            assert "reader.vehicle=copter" in prof.evidence and ld.index.vehicle == "copter"


def test_differential_make_log_variants_match_the_legacy_router():
    from tests import test_tuning as tt
    cases = {
        "copter 預設": dict(),
        "copter 無 EV": dict(ev=False),
        "copter hexa": dict(params={"FRAME_CLASS": 2.0}),
        "copter 直升機 FRAME_CLASS=6": dict(params={"FRAME_CLASS": 6.0}),
        "quadplane": dict(quadplane=True),
        "quadplane 無 QTUN": dict(quadplane=True, qtun=False),
        "quadplane Q_ENABLE=0": dict(quadplane=True, params={"Q_ENABLE": 0.0}),
        "quadplane 傾轉": dict(quadplane=True, params={"Q_TILT_ENABLE": 1.0}),
        "quadplane 開 PID 訊息": dict(quadplane=True, pid=True),
    }
    expect = {"copter 預設": (V.KIND_COPTER, True), "copter 無 EV": (V.KIND_COPTER, True), "copter hexa": (V.KIND_COPTER, True),
              "copter 直升機 FRAME_CLASS=6": (V.KIND_HELI, False), "quadplane": (V.KIND_QUADPLANE, True), "quadplane 無 QTUN": (V.KIND_QUADPLANE, True),
              "quadplane Q_ENABLE=0": (V.KIND_PLANE, False), "quadplane 傾轉": (V.KIND_QUADPLANE, True), "quadplane 開 PID 訊息": (V.KIND_QUADPLANE, True)}
    for name, kw in cases.items():
        ld = tt.make_log(dur=20.0, **kw)
        prof = _profile_of(ld.index)
        assert _differences(ld.index, prof) == [], name
        assert (prof.kind, prof.supported) == expect[name], (name, prof.evidence)
    assert _profile_of(tt.make_log(dur=20.0, quadplane=True, params={"Q_TILT_ENABLE": 1.0}).index).lift_layout == "tilt"


def test_differential_dfsynth_has_exactly_the_one_allowed_difference(tmp_path):
    """合成 QuadPlane log 沒有 Q_ENABLE 卻有 Q_A_ / PIQR / QTUN:舊 ``_vehicle`` 說固定翼(不支援),profile 說 quadplane/medium——計畫釘住的唯一差異。"""
    flight = dfsynth.make_flight(tmp_path / "f.BIN")
    ix = LogIndex.open_dataflash(flight)
    prof = _profile_of(ix)
    diffs = _differences(ix, prof)
    assert diffs and all(d.startswith(("kind legacy=plane", "supported legacy=False")) for d in diffs), diffs
    assert _is_the_one_allowed_difference(ix, prof)
    assert prof.supported and prof.att == "Q_A_" and prof.fw_hash == "874611aa"
    # 補上 Q_ENABLE = 1 的事實,兩者就一致了(差異確實只來自缺這個參數)
    facts = V.facts_from_index(ix)
    fixed = V.detect(dataclasses.replace(facts, params={**facts.params, "Q_ENABLE": 1.0}))
    assert (fixed.kind, fixed.confidence) == (V.KIND_QUADPLANE, V.CONF_HIGH)
    # 沒有 VER/MSG 的後備分支與舊的 _vehicle 一致
    nover = dfsynth.make_flight(tmp_path / "nover.BIN", include={"PARM", "RATE", "PIQR", "PIQP", "PIQY", "QTUN", "ARM", "MODE", "STAT"})
    ix2 = LogIndex.open_dataflash(nover)
    p2 = _profile_of(ix2)
    assert ix2.vehicle == "unknown" and (p2.kind, p2.confidence) == (V.KIND_QUADPLANE, V.CONF_LOW) and _differences(ix2, p2) == []
    yaw = dfsynth.make_yaw_flight(tmp_path / "y.BIN", t_end=60.0)
    ix3 = LogIndex.open_dataflash(yaw)
    p3 = _profile_of(ix3)
    assert (p3.kind, p3.confidence) == (V.KIND_QUADPLANE, V.CONF_MEDIUM) and _is_the_one_allowed_difference(ix3, p3)


def test_differential_no_firmware_fallback_branches_match_the_legacy_router():
    """``from_tables(vehicle='unknown')`` 走 ``_vehicle`` 的後備:ATC_RAT_RLL_P → copter、Q_A_RAT_RLL_P → QuadPlane、只有 ATT → copter(第 3058 行)、什麼都沒有 → 不支援。"""
    def idx(params: dict, tables: dict | None = None):
        names = sorted(params)
        tb = {"PARM": {"t": np.zeros(len(names)), "Name": np.array(names), "Value": np.array([params[n] for n in names], float)}} if names else {}
        tb.update(tables or {})
        return LogIndex.from_tables(tb, vehicle="unknown")

    att = {"ATT": {"t": np.arange(5.0), "Roll": np.zeros(5), "Pitch": np.zeros(5)}}
    cases = [({"ATC_RAT_RLL_P": 0.1}, None, V.KIND_COPTER), ({"Q_A_RAT_RLL_P": 0.1}, None, V.KIND_QUADPLANE), ({"X": 1.0}, att, V.KIND_COPTER),
             ({"X": 1.0}, None, V.KIND_UNKNOWN), ({"ATC_RAT_RLL_P": 0.1}, att, V.KIND_COPTER)]
    for params, tables, kind in cases:
        ix = idx(params, tables)
        prof = _profile_of(ix)
        assert prof.kind == kind and _differences(ix, prof) == [], (params, bool(tables), prof.evidence)
        assert prof.confidence == (V.CONF_LOW)
    assert _profile_of(idx({"ATC_RAT_RLL_P": 0.1})).evidence[0].startswith("無韌體字串")


def test_differential_hero_and_log124_match_the_legacy_router(hero, c124):
    for ix, kind in ((hero[0], V.KIND_QUADPLANE), (c124[0], V.KIND_COPTER)):
        prof = _profile_of(ix)
        assert prof.kind == kind and _differences(ix, prof) == []
        assert not _is_the_one_allowed_difference(ix, prof)                   # 真實 log 一律帶 Q_ENABLE / 韌體字串


# ================================================================ 4. 模式表

def test_plane_mode_table_is_the_old_firmware_table():
    assert V.PLANE_MODES == firmware.PLANE_MODES_874611A
    assert V._QP_ATTITUDE_MODES == firmware.Q_MODES
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    assert qp.modes == firmware.PLANE_MODES_874611A and qp.attitude_modes == firmware.Q_MODES
    # 舊的 firmware.mode_name 在『模式表沒查證過的韌體』時加註記、已驗證時就是裸名稱;裸名稱必須與 profile 的完全相同
    # (4.6.3 的 3fc7011a 模式表已逐項查證,不再當『未驗證』的例子,見 test_pid_firmware_463.py;這裡改用 4.7.1)
    unverified = firmware.FirmwareId("ArduPlane", "4.7.1", "dbe79216", None, "VER", {})
    verified = firmware.FirmwareId("ArduPlane", "4.8.0-dev", "874611aa", None, "VER", {})
    assert verified.verified and not unverified.verified
    for n in list(firmware.PLANE_MODES_874611A) + [9, 27, 99]:
        assert firmware.mode_name(n, verified) == qp.mode_name(n)
        assert firmware.mode_name(n, unverified) == qp.mode_name(n) + "（編號依 874611a，未驗證）"
    assert qp.mode_name(9) == "MODE9"


def test_hero_mode_texts_equal_the_old_firmware_mode_name(hero):
    ix, log = hero
    fw = firmware.identify(log)
    nums = sorted({int(x) for x in log.read("MODE", ("ModeNum",))["ModeNum"]})
    assert nums == [17, 18, 19]
    for n in nums:
        assert firmware.mode_name(n, fw) == log.profile.mode_name(n)          # Hero 是 4.6.3(3fc7011a):模式表已逐項查證,不再加『未驗證』
    assert [log.profile.mode_name(n) for n in nums] == ["QSTABILIZE", "QHOVER", "QLOITER"]


def test_copter_mode_names_are_never_the_plane_names(c124):
    cp = V.detect(F(ver_fws=FW_COPTER))
    assert [cp.mode_name(n) for n in (0, 2, 5, 9, 28)] == ["STABILIZE", "ALT_HOLD", "LOITER", "LAND", "TURTLE"]
    ix, log = c124
    nums = sorted({int(x) for x in log.read("MODE", ("ModeNum",))["ModeNum"]})
    assert nums == [0, 5]
    names = [log.profile.mode_name(n) for n in nums]
    assert names == ["STABILIZE", "LOITER"] and not any("?" in n or n in ("MANUAL", "FBWA") for n in names)     # 舊程式在這份 log 上印成 MANUAL? / FBWA?
    for n in V.COPTER_MODES:
        assert "?" not in cp.mode_name(n) and not cp.mode_name(n).startswith("MODE")
    assert cp.mode_name(8) == "MODE8" and cp.mode_name(10) == "MODE10"
    assert V.COPTER_MODES[28] == "TURTLE" and V.PLANE_MODES[25] == "LOITER_ALT_QLAND"


def test_mode_25_spellings_canonicalise():
    spellings = ["LOITERALTQLAND", "LOITER_ALT_QLAND", "loiteraltqland", " Loiter Alt QLand ", "loiter-alt-qland"]
    assert {V.canon_mode_name(s) for s in spellings} == {"LOITER_ALT_QLAND"}
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    assert {qp.mode_number(s) for s in spellings} == {25}
    assert V.canon_mode_name("fly_by_wire_a") == "FBWA" and V.canon_mode_name(" ALT_HOLD ") == "ALT_HOLD"
    assert qp.mode_role_by_name("LOITERALTQLAND") == V.ROLE_AUTO


def test_mode_tables_agree_with_the_third_party_tables_except_the_documented_differences():
    """對照第三方解析函式庫自己的 Copter / Plane 表:編號 → 名稱一致,差異恰好是已知的幾條。"""
    ours_c = {n: V.canon_mode_name(s) for n, s in V.COPTER_MODES.items()}
    theirs_c = {n: V.canon_mode_name(s) for n, s in mavutil.mode_mapping_acm.items()}
    assert {n for n in ours_c if theirs_c.get(n) != ours_c[n]} == {28}                  # TURTLE:該表停在 27
    assert {n for n in theirs_c if n not in ours_c} == {8, 10}                           # POSITION / OF_LOITER:舊版模式,874611a 的 mode.h 已經沒有
    ours_p = {n: V.canon_mode_name(s) for n, s in V.PLANE_MODES.items()}
    theirs_p = {n: V.canon_mode_name(s) for n, s in mavutil.mode_mapping_apm.items()}
    assert ours_p == theirs_p                                                           # 25 的兩種拼法正規化後一致


def test_mode_names_are_looked_up_per_vehicle_never_across():
    cp = V.detect(F(ver_fws=FW_COPTER))
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    assert (cp.mode_number("STABILIZE"), qp.mode_number("STABILIZE")) == (0, 2)
    assert (cp.mode_number("LOITER"), qp.mode_number("LOITER")) == (5, 12)              # Plane 的 LOITER 是定翼模式
    assert (cp.mode_number("QHOVER"), qp.mode_number("QHOVER")) == (None, 18)
    assert (cp.mode_number("ALT_HOLD"), qp.mode_number("ALT_HOLD")) == (2, None)
    assert cp.mode_number("loiter") == 5 and cp.mode_number("NOPE") is None
    assert qp.mode_role(12) == V.ROLE_FIXED_WING and cp.mode_role(5) == V.ROLE_POS_HOLD       # 同一個名稱,角色不同


def test_mode_roles_and_attitude_sets():
    cp = V.detect(F(ver_fws=FW_COPTER))
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    plan = {cp: {0: V.ROLE_MANUAL_ANGLE, 2: V.ROLE_ALT_HOLD, 1: V.ROLE_MANUAL_RATE, 13: V.ROLE_MANUAL_RATE, 5: V.ROLE_POS_HOLD, 16: V.ROLE_POS_HOLD, 17: V.ROLE_POS_HOLD,
                  3: V.ROLE_AUTO, 4: V.ROLE_AUTO, 6: V.ROLE_AUTO, 9: V.ROLE_AUTO, 21: V.ROLE_AUTO, 14: V.ROLE_EXCLUDED, 15: V.ROLE_EXCLUDED, 18: V.ROLE_EXCLUDED,
                  25: V.ROLE_EXCLUDED, 26: V.ROLE_EXCLUDED, 28: V.ROLE_EXCLUDED},
            qp: {17: V.ROLE_MANUAL_ANGLE, 18: V.ROLE_ALT_HOLD, 23: V.ROLE_MANUAL_RATE, 19: V.ROLE_POS_HOLD, 20: V.ROLE_AUTO, 21: V.ROLE_AUTO, 25: V.ROLE_AUTO,
                 10: V.ROLE_AUTO, 15: V.ROLE_AUTO, 11: V.ROLE_AUTO, 22: V.ROLE_EXCLUDED, 0: V.ROLE_FIXED_WING, 1: V.ROLE_FIXED_WING, 5: V.ROLE_FIXED_WING,
                 6: V.ROLE_FIXED_WING, 7: V.ROLE_FIXED_WING, 8: V.ROLE_FIXED_WING, 12: V.ROLE_FIXED_WING}}
    for prof, roles in plan.items():
        for n, r in roles.items():
            assert prof.mode_role(n) == r, (prof.kind, n)
        assert set(prof.mode_roles) == set(prof.modes) and set(prof.mode_roles.values()) <= set(V.ROLES)        # 表裡每個模式都有角色
        assert prof.mode_role(99) is None
        # 搖桿直接設姿態的模式 = manual_angle / alt_hold / manual_rate
        assert prof.pilot_modes == {n for n, r in prof.mode_roles.items() if r in (V.ROLE_MANUAL_ANGLE, V.ROLE_ALT_HOLD, V.ROLE_MANUAL_RATE)}
        assert prof.exclude_modes == {n for n, r in prof.mode_roles.items() if r == V.ROLE_EXCLUDED}
    assert cp.exclude_modes == {14, 15, 18, 25, 26, 28} and cp.pilot_modes == {0, 1, 2, 13} and cp.attitude_modes is None
    assert qp.exclude_modes == {22} and qp.pilot_modes == {17, 18, 23} and qp.attitude_modes == {17, 18, 19, 20, 21, 22, 23, 25}
    assert [cp.is_attitude_mode(n) for n in (0, 5, 3, 28, 15, 14)] == [True, True, True, False, False, False]
    assert [qp.is_attitude_mode(n) for n in (17, 19, 25, 22, 10, 5, 12, 2)] == [True, True, True, False, False, False, False, False]
    assert not any(V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 0.0})).is_attitude_mode(n) for n in range(30))       # 固定翼:永遠不是姿態窗
    assert not any(V.detect(F()).is_attitude_mode(n) for n in range(30))
    assert not V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 6.0})).is_attitude_mode(0)                              # 直升機不支援


# ================================================================ 5. LOG_BITMASK

def test_log_bits_are_per_vehicle_and_bit20_is_not_a_cross_vehicle_flag():
    cp = V.detect(F(ver_fws=FW_COPTER))
    qp = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0}))
    assert cp.log_bits == V.COPTER_LOG_BITS and qp.log_bits == V.PLANE_LOG_BITS
    assert cp.log_bits["pid"] == 1 << 12 and cp.log_bits["motbatt"] == 1 << 17 and cp.log_bits["video_stab"] == 1 << 20
    assert qp.log_bits["att_fullrate"] == 1 << 20 and qp.log_bits["camera"] == 1 << 12 and "pid" not in qp.log_bits       # Plane 沒有 PID 位元(bit 12 是 CAMERA)
    assert cp.log_bits["att_fast"] == qp.log_bits["att_fast"] == 1 and cp.log_bits["att_med"] == qp.log_bits["att_med"] == 2
    # log 124 的 LOG_BITMASK=3588095 設了 bit 20——在 Copter 是 VIDEO_STABILISATION,ATT 仍是 10 Hz
    assert cp.log_flag(3588095, "video_stab") is True and cp.log_flag(3588095, "att_fullrate") is None
    assert cp.log_flag(3588095, "pid") is True and cp.log_flag(3588095, "att_fast") is True and cp.log_flag(3588095, "motbatt") is True
    # 同一個數字在 QuadPlane:bit 20 才是 ATTITUDE_FULLRATE,沒有 pid / video_stab(那是 bit 21)
    assert qp.log_flag(3588095, "att_fullrate") is True and qp.log_flag(3588095, "pid") is None and qp.log_flag(3588095, "video_stab") is True
    assert qp.log_flag(65535, "att_fullrate") is False and qp.log_flag(65535, "camera") is True                         # Hero:65535
    assert cp.log_flag(176126, "att_fast") is False and cp.log_flag(176126, "pid") is False                             # 仿使用者舊 log 的 LOG_BITMASK 176126:沒有 bit 0、沒有 PID 位元
    assert cp.log_flag(None, "pid") is None and cp.log_flag(float("nan"), "pid") is None and cp.log_flag(3.0, "att_fast") is True
    assert V.detect(F()).log_bits == {} and V.detect(F()).log_flag(65535, "att_fast") is None


def test_real_logs_log_bitmask_reading(hero, c124):
    for (ix, log), name, expected in ((hero, "att_fullrate", False), (c124, "video_stab", True)):
        params, _ = log.params()
        assert log.profile.log_flag(params["LOG_BITMASK"], name) is expected
    assert hero[1].profile.log_flag(hero[1].params()[0]["LOG_BITMASK"], "pid") is None
    assert c124[1].profile.log_flag(c124[1].params()[0]["LOG_BITMASK"], "att_fullrate") is None


# ================================================================ 6. 參數命名(真實 log)

def test_param_prefix_maps_are_one_to_one_on_the_real_logs(hero, c124):
    """實測:Hero(ArduPlane 4.6.3)與 log 124(ArduCopter 4.6.1)的參數名集合依前綴互換一一對應(ATC_↔Q_A_ 等,兩邊都沒有多出來的)。"""
    qp, cp = hero[1].profile, c124[1].profile
    hp, cpar = hero[1].params()[0], c124[1].params()[0]
    for q_prefix, c_prefix in (("Q_A_", "ATC_"), ("Q_M_", "MOT_"), ("Q_P_", "PSC_"), ("Q_WP_", "WPNAV_"), ("Q_LOIT_", "LOIT_")):
        qn = {n for n in hp if n.startswith(q_prefix)}
        cn = {n for n in cpar if n.startswith(c_prefix)}
        assert qn and {qp.canon(n) for n in qn} == cn, (q_prefix, sorted({qp.canon(n) for n in qn} ^ cn))
        assert {qp.real(n) for n in cn} == qn
    assert qp.p("att", "RAT_YAW_P") in hp and cp.p("att", "RAT_YAW_P") in cpar and qp.p("mot", "THST_HOVER") in hp and cp.p("mot", "THST_HOVER") in cpar
    assert hp[qp.p("frame", "FRAME_CLASS")] == 1.0 and cpar[cp.p("frame", "FRAME_CLASS")] == 2.0
    # 姿態加速度上限在 4.6.x 的 log 叫 ACCEL_R_MAX(874611a 的原始碼叫 ACC_R_MAX)——resolve 以 log 自己的 PARM 為準
    assert qp.resolve(hp, "ATC_ACC_R_MAX", "ATC_ACCEL_R_MAX") == "Q_A_ACCEL_R_MAX" and cp.resolve(cpar, "ATC_ACC_R_MAX", "ATC_ACCEL_R_MAX") == "ATC_ACCEL_R_MAX"
    assert qp.resolve(hp, "ATC_ACCEL_R_MAX") == "Q_A_ACCEL_R_MAX" and hp["Q_TILT_ENABLE"] == 0.0 and hp["Q_TAILSIT_ENABLE"] == 0.0


# ================================================================ 7. 馬達幾何

def test_frames_table_shape_and_source_values():
    assert set(V.FRAMES) == {(1, 0), (1, 1), (2, 0), (2, 1)}
    assert V.FRAMES[(1, 1)].as_dict() == balance.QUAD_X == {1: (45.0, "CCW"), 2: (-135.0, "CCW"), 3: (-45.0, "CW"), 4: (135.0, "CW")}      # 與 pid_advisor.balance.QUAD_X 相同
    assert V.FRAMES[(2, 1)].as_dict() == {1: (90.0, "CW"), 2: (-90.0, "CCW"), 3: (-30.0, "CW"), 4: (150.0, "CCW"), 5: (30.0, "CCW"), 6: (-150.0, "CW")}
    assert V.FRAMES[(1, 0)].as_dict() == {1: (90.0, "CCW"), 2: (-90.0, "CCW"), 3: (0.0, "CW"), 4: (180.0, "CW")}
    assert V.FRAMES[(2, 0)].as_dict() == {1: (0.0, "CW"), 2: (180.0, "CCW"), 3: (-120.0, "CW"), 4: (60.0, "CCW"), 5: (-60.0, "CCW"), 6: (120.0, "CW")}
    assert [g.name for g in (V.FRAMES[(1, 0)], V.FRAMES[(1, 1)], V.FRAMES[(2, 0)], V.FRAMES[(2, 1)])] == ["quad +", "quad X", "hexa +", "hexa X"]
    assert "AP_MotorsMatrix.cpp" in V.FRAMES_SOURCE and V.frame_geometry(2, 1) is V.FRAMES[(2, 1)]
    for cls, typ in ((3, 1), (5, 10), (7, 1), (14, 1), (1, 3), (None, 1), (1, None), (None, None)):                # 其他框架:不聲稱
        assert V.frame_geometry(cls, typ) is None


@pytest.mark.parametrize("key", [(1, 0), (1, 1), (2, 0), (2, 1)])
def test_every_frame_is_physically_balanced(key):
    g = V.FRAMES[key]
    assert [m.number for m in g.motors] == list(range(1, g.n_motors + 1)) and g.n_motors == {1: 4, 2: 6}[key[0]]
    assert sum(m.yaw_sign for m in g.motors) == 0                                                                # 一半 CW、一半 CCW
    assert abs(sum(m.front_arm for m in g.motors)) < 1e-12 and abs(sum(m.right_arm for m in g.motors)) < 1e-12     # 力臂和為 0
    assert all(-180.0 < m.angle_deg <= 180.0 and m.direction in ("CW", "CCW") for m in g.motors)
    assert g.motor(1).number == 1
    with pytest.raises(KeyError):
        g.motor(g.n_motors + 1)


def test_arm_signs_group_the_motors_the_way_balance_needs():
    hx = V.FRAMES[(2, 1)]
    zero_pitch_arm = sorted(m.number for m in hx.motors if m.front_arm == 0.0)
    assert zero_pitch_arm == [1, 2]                                              # hexa X 的 M1 / M2 在 ±90°:沒有俯仰力臂(不能用 |angle|<90 分前後)
    assert sorted(m.number for m in hx.motors if m.front_arm > 0) == [3, 5] and sorted(m.number for m in hx.motors if m.front_arm < 0) == [4, 6]
    assert sorted(m.number for m in hx.motors if m.right_arm > 0) == [1, 4, 5] and sorted(m.number for m in hx.motors if m.right_arm < 0) == [2, 3, 6]
    qx = V.FRAMES[(1, 1)]
    assert [m.yaw_sign for m in qx.motors] == [1, 1, -1, -1]
    assert {m.number for m in qx.motors if m.front_arm > 0} == {1, 3} and {m.number for m in qx.motors if m.right_arm > 0} == {1, 4}
    assert not any(m.front_arm == 0.0 or m.right_arm == 0.0 for m in qx.motors)


def _channels(params: dict, n: int) -> dict[int, int]:
    """馬達編號 → RCOU 通道:SERVOn_FUNCTION = 33 + (馬達編號 − 1)。"""
    return {int(v) - 32: int(k[5:-9]) for k, v in params.items() if k.startswith("SERVO") and k.endswith("_FUNCTION") and 33 <= int(v) < 33 + n}


def _geometry_corr(log: DataFlashLog, geom: V.FrameGeom, t0: float, t1: float) -> dict[str, float]:
    """corr(RATE.xOut, 以幾何加權的 RCOU 差動(扣除集體量)):俯仰力臂 = cos、橫滾力臂 = sin、偏航 = CCW 為 +1。"""
    ch = _channels(log.params()[0], geom.n_motors)
    rc = log.read("RCOU")
    rt = log.read("RATE", ("ROut", "POut", "YOut"))
    m = (rc["t"] >= t0) & (rc["t"] <= t1)
    t = rc["t"][m]
    M = np.column_stack([rc[f"C{ch[mm.number]}"][m].astype(float) for mm in geom.motors])
    M = M - M.mean(axis=1, keepdims=True)
    drive = {"pitch": M @ np.array([mm.front_arm for mm in geom.motors]), "roll": M @ np.array([mm.right_arm for mm in geom.motors]),
             "yaw": M @ np.array([float(mm.yaw_sign) for mm in geom.motors])}
    idx = np.searchsorted(t, rt["t"])
    ok = (idx > 0) & (idx < len(t))

    def on_rcou_stamps(x: np.ndarray) -> np.ndarray:
        s, c = np.zeros(len(t)), np.zeros(len(t))
        np.add.at(s, idx[ok] - 1, x[ok])
        np.add.at(c, idx[ok] - 1, 1)
        return s / np.maximum(c, 1)

    out = {"pitch": rt["POut"], "roll": rt["ROut"], "yaw": rt["YOut"]}
    return {k: float(np.corrcoef(on_rcou_stamps(out[k]), drive[k])[0, 1]) for k in drive}


#: 門檻(計畫 3.6):pitch > +0.7、roll < −0.7、yaw > +0.9;飛行區間取自調查時量測的視窗
def _passes_geometry_guard(c: dict[str, float]) -> bool:
    return c["pitch"] > 0.7 and c["roll"] < -0.7 and c["yaw"] > 0.9


def test_geometry_guard_hexa_x_on_log124_flight_1(c124):
    ix, log = c124
    assert log.profile.geometry is V.FRAMES[(2, 1)]
    c = _geometry_corr(log, log.profile.geometry, 350.0, 620.0)
    assert _passes_geometry_guard(c), c
    assert c["pitch"] == pytest.approx(0.88, abs=0.05) and c["roll"] == pytest.approx(-0.90, abs=0.05) and c["yaw"] == pytest.approx(0.99, abs=0.02)
    # 守門有牙齒:換成 hexa +、或把轉向全部反過來,就過不了門檻
    assert not _passes_geometry_guard(_geometry_corr(log, V.FRAMES[(2, 0)], 350.0, 620.0))
    flipped = dataclasses.replace(V.FRAMES[(2, 1)], motors=tuple(dataclasses.replace(m, direction="CW" if m.direction == "CCW" else "CCW") for m in V.FRAMES[(2, 1)].motors))
    assert _geometry_corr(log, flipped, 350.0, 620.0)["yaw"] < -0.9


def test_geometry_guard_quad_x_on_hero(hero):
    ix, log = hero
    assert log.profile.geometry is V.FRAMES[(1, 1)]
    c = _geometry_corr(log, log.profile.geometry, 270.0, 320.0)
    assert _passes_geometry_guard(c), c
    assert c["pitch"] == pytest.approx(0.92, abs=0.03) and c["roll"] == pytest.approx(-0.74, abs=0.03) and c["yaw"] == pytest.approx(0.996, abs=0.01)
    assert not _passes_geometry_guard(_geometry_corr(log, V.FRAMES[(1, 0)], 270.0, 320.0))


def test_geometry_is_not_claimed_when_unverified():
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 3.0, "FRAME_TYPE": 1.0})).geometry is None            # octa
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 1.0})).geometry is None                                # 沒有 FRAME_TYPE
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 2.0, "FRAME_TYPE": 1.0})).geometry.name == "hexa X"
    tilt = V.detect(F(ver_fws=FW_PLANE, params={"Q_ENABLE": 1.0, "Q_FRAME_CLASS": 1.0, "Q_FRAME_TYPE": 1.0, "Q_TILT_ENABLE": 1.0}))
    assert tilt.frame_text == "quad X" and tilt.geometry is None                                                         # 傾轉:不聲稱
    assert V.detect(F(ver_fws=FW_COPTER, params={"FRAME_CLASS": 6.0, "FRAME_TYPE": 1.0})).geometry is None            # 直升機


# ================================================================ 8. CRt 的單位陷阱

def test_crt_unit_trap_ctun_is_centimetres_per_second_qtun_is_metres_per_second(hero, c124):
    """Copter 的 ``CTUN.CRt`` 是 ``h``(int16)格式 + FMTU 倍率 0.01 ⇒ 原始值是 cm/s;QuadPlane 的 ``QTUN.CRt`` 是 ``c`` 格式(已 ×0.01)+ 倍率 1 ⇒ 已經是 m/s。
    欄位名稱與 FMTU 單位標籤都寫 m/s,所以直接用原始值會差 100 倍:把 Copter 的 CRt 當 m/s,steady_hover 在 log 124 上整段消失(原型實測)。"""
    _, log = c124
    f = log.info("CTUN").field("CRt")
    assert (f.fmt, f.unit) == ("h", "m/s") and f.mult == pytest.approx(0.01, rel=1e-6)
    raw = np.abs(log.read("CTUN", ("CRt",))["CRt"])
    phys = np.abs(log.read("CTUN", ("CRt",), physical=True)["CRt"])
    assert raw.dtype.kind == "i" and phys.dtype == np.float64
    assert np.allclose(phys, raw.astype(float) * 0.01, rtol=0, atol=1e-12)
    assert np.percentile(raw, 50) == 1.0 and np.percentile(raw, 95) == 107.0                       # 原始 cm/s:p50 / p95 = 1 / 107
    assert 1.0 < np.percentile(phys, 95) < 1.15 and np.percentile(phys, 50) < 0.02              # 物理單位:p95 ≈ 1.07 m/s
    assert (phys < 0.5).mean() > 0.8 and (raw < 0.5).mean() < 0.5                              # 當 m/s 用:只有約 36% 的樣本 < 0.5 m/s(物理單位是 87%)
    assert V.detect(F(ver_fws=FW_COPTER)).thr_msg == "CTUN"
    _, hlog = hero
    qf = hlog.info("QTUN").field("CRt")
    assert (qf.fmt, qf.unit, qf.mult) == ("c", "m/s", 1.0)
    a, b = hlog.read("QTUN", ("CRt",)), hlog.read("QTUN", ("CRt",), physical=True)
    assert np.array_equal(a["CRt"], b["CRt"]) and float(np.percentile(np.abs(a["CRt"]), 95)) == pytest.approx(0.6)       # QTUN.CRt 不變
    assert hlog.profile.thr_msg == "QTUN" and "CRt" not in hlog.info("CTUN").field_names                                 # Plane 的 CTUN 是固定翼表,沒有 CRt


# ================================================================ 9. 轉接器:profile 與 vehicle= 覆寫

def test_adapter_profile_is_lazy_cached_and_honours_the_override(tmp_path):
    flight = dfsynth.make_flight(tmp_path / "f.BIN")
    with DataFlashLog(flight) as log:
        assert log._profile is None                                                      # 惰性:沒用到就不偵測
        p = log.profile
        assert p is log.profile and p.kind == V.KIND_QUADPLANE and p.confidence == V.CONF_MEDIUM and not p.overridden
        assert log.reader_vehicle == "plane" and log.vehicle_override is None
    with DataFlashLog(flight, vehicle="copter") as log:
        p = log.profile
        assert (p.kind, p.overridden, p.att, p.confidence) == (V.KIND_COPTER, True, "ATC_", V.CONF_HIGH) and any("手動改判" in e for e in p.evidence)
    ix = LogIndex.open_dataflash(flight)
    assert DataFlashLog.from_index(ix, flight, vehicle="plane").profile.kind == V.KIND_PLANE
    for bad in ("quad", "Copter", ""):
        with pytest.raises(ValueError, match="未知的機型覆寫"):
            DataFlashLog(flight, vehicle=bad)
    log2 = DataFlashLog(flight)
    log2.close()
    with pytest.raises(ValueError, match="已關閉"):                                       # 還沒偵測就關閉:偵測要讀資料,大聲失敗
        log2.profile
    with DataFlashLog(flight) as log3:
        cached = log3.profile
    assert log3.profile is cached                                                         # 關閉前偵測過的 profile 仍可取用


def test_adapter_profile_is_thread_safe_and_computed_once(tmp_path, monkeypatch):
    import pid_advisor.dflog as adapter
    flight = dfsynth.make_flight(tmp_path / "f.BIN")
    calls = []
    orig = adapter.facts_from_reader

    def counting(log):
        calls.append(1)
        return orig(log)

    monkeypatch.setattr(adapter, "facts_from_reader", counting)
    with DataFlashLog(flight) as log:
        out = []
        ts = [threading.Thread(target=lambda: out.append(log.profile)) for _ in range(8)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        assert len(calls) == 1 and len(out) == 8 and all(p is out[0] for p in out)


# ================================================================ 10. 分層:只用標準庫、沒有第三方讀取函式庫、已登記進離線守衛的閉包

def test_vehicle_and_pid_types_are_stdlib_only_and_registered_in_the_offline_closure():
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    for rel in ("core/vehicle.py", "core/pid_types.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        top = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                top |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                assert n.level == 0, rel                                                  # 沒有相對匯入
                top.add((n.module or "").split(".")[0])
        assert top <= stdlib, (rel, sorted(top - stdlib))                                 # 連專案內的 core 也不匯入
        low = src.lower()
        for word in ("mavutil", "pymavlink", "mavlink"):
            assert word not in low, (rel, word)
        assert not ps.violations(src), rel                                                # 沒有任何連線 / 子行程入口
    closure = ps.import_closure(ps.PID_ENTRIES)
    assert {"core.vehicle", "core.pid_types"} <= set(closure) and {"core.vehicle", "core.pid_types"} <= set(ps.REQUIRED_ENTRIES)
    found = ps.scan_files([closure["core.vehicle"], closure["core.pid_types"]])
    assert found == {}, found                                                             # 閉包掃描:這兩個檔沒有任何禁用入口(也不需要登記)
    assert {m for m in closure if m.startswith("core.")} >= {"core.dflog", "core.vehicle", "core.pid_types"}
    # 適配器(pid_advisor.dflog)確實用了 core.vehicle,而 core.vehicle 沒有反過來依賴 pid_advisor / numpy
    assert "core.vehicle" in ps.import_closure(["pid_advisor.dflog"])
    assert not any(m.startswith("pid_advisor") for m in ps.import_closure(["core.vehicle", "core.pid_types"]))
