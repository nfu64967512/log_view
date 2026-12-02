"""政策閘門 ``proposal_gate`` 與中性結果型別 ``core/pid_types.py``(``EvidenceRef`` / ``Check`` / ``AxisRow`` / ``SummaryModel`` / ``ProposalGate``)的測試。

政策(整合計畫第 0、5 節;風險 R1):引擎 A 給調參**數值**與可匯入的 ``.param``,pid_advisor 規定「無證據不建議」。解法是閘門——
多旋翼照舊(使用者的需求:多旋翼 PID 調參行為保留);QuadPlane 的建議是未查證的草案,數值預設隱藏、勾選才顯示,勾選後也才匯出 ``.param``(不看韌體是否查證);
直升機 / 固定翼 / 未知機型都不給。閘門的矩陣(機型 × 韌體已查證 × 已勾選)窮舉在這裡。
"""

from __future__ import annotations

import dataclasses
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from core import pid_types as PT  # noqa: E402
from core import vehicle as V  # noqa: E402
from pid_advisor import firmware  # noqa: E402
from pid_advisor.dflog import DataFlashLog  # noqa: E402
from tests import real_logs  # noqa: E402
from tests.pid_audit import audit_module  # noqa: F401,E402
from tests.pid_guard import block_hardware, block_hardware_module  # noqa: F401,E402

FACTS = {
    V.KIND_COPTER: V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 2.0}),
    V.KIND_QUADPLANE: V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 1.0}),
    V.KIND_PLANE: V.LogFacts(ver_fws="ArduPlane V4.6.3 (3fc7011a)", params={"Q_ENABLE": 0.0}),
    V.KIND_HELI: V.LogFacts(ver_fws="ArduCopter V4.6.1 (57591cb8)", params={"FRAME_CLASS": 6.0}),
    V.KIND_UNKNOWN: V.LogFacts(),
}
PROFILES = {k: V.detect(f) for k, f in FACTS.items()}


def _expected(kind: str, fw_verified: bool, ack: bool) -> tuple[bool, bool]:
    """(show_values, allow_param_export)——計畫第 5 節的政策表,獨立於實作寫一次。"""
    if kind == "copter":
        return True, True
    if kind == "quadplane":
        return ack, ack                     # 2026-11-30 使用者決定:勾選確認就能匯出,不看韌體是否查證
    return False, False


# ================================================================ 閘門矩陣

@pytest.mark.parametrize("kind", V.KINDS)
@pytest.mark.parametrize("fw_verified", [False, True])
@pytest.mark.parametrize("ack", [False, True])
def test_proposal_gate_matrix(kind, fw_verified, ack):
    assert PROFILES[kind].kind == kind                                       # 先確認這個機型真的是被偵測出來的
    g = PT.proposal_gate(PROFILES[kind], fw_verified, ack)
    assert (g.show_values, g.allow_param_export) == _expected(kind, fw_verified, ack)
    assert g.allow_param_export <= g.show_values                             # 不變式:能匯出就一定能顯示
    assert isinstance(g.label, str) and isinstance(g.reason, str) and g.reason


def test_copter_is_ungated_exactly_as_today():
    for fw_verified in (False, True):
        for ack in (False, True):
            g = PT.proposal_gate(PROFILES[V.KIND_COPTER], fw_verified, ack)
            assert g == PT.ProposalGate(True, True, "", g.reason) and not g.draft and not g.requires_ack and g.label == ""     # 沒有橫幅、沒有勾選
    assert PT.proposal_gate(PROFILES[V.KIND_COPTER], False).show_values                                                   # acknowledged 預設 False 也一樣


def test_quadplane_values_and_export_open_only_after_acknowledgment():
    qp = PROFILES[V.KIND_QUADPLANE]
    g = PT.proposal_gate(qp, fw_verified=False)
    assert (g.show_values, g.allow_param_export, g.draft, g.requires_ack) == (False, False, True, True) and "草案" in g.label and "了解這是未查證草案" in g.reason
    assert "不匯出 .param" in g.reason
    g = PT.proposal_gate(qp, False, True)
    assert (g.show_values, g.allow_param_export) == (True, True) and "不匯出" not in g.reason              # 勾選了:韌體未查證也能匯出
    g = PT.proposal_gate(qp, True, False)
    assert (g.show_values, g.allow_param_export) == (False, False)                                         # 韌體已查證但沒勾選:什麼都不給
    g = PT.proposal_gate(qp, True, True)
    assert (g.show_values, g.allow_param_export) == (True, True) and "不匯出" not in g.reason
    assert PT.proposal_gate(qp, 1, 1).allow_param_export is True and PT.proposal_gate(qp, None, None).show_values is False      # 真假值被正規化成 bool


@pytest.mark.parametrize("kind", [V.KIND_PLANE, V.KIND_HELI, V.KIND_UNKNOWN])
def test_unsupported_vehicles_get_nothing_and_the_reason_comes_from_the_profile(kind):
    for fw_verified in (False, True):
        for ack in (False, True):
            g = PT.proposal_gate(PROFILES[kind], fw_verified, ack)
            assert (g.show_values, g.allow_param_export, g.draft, g.requires_ack) == (False, False, False, False)
            assert g.label == "不提供調參建議" and g.reason == PROFILES[kind].reason


def test_override_changes_the_gate_with_the_profile():
    facts = FACTS[V.KIND_QUADPLANE]
    assert PT.proposal_gate(V.detect(facts), True, True).allow_param_export is True
    forced = V.detect(facts, override=V.KIND_COPTER)                                                       # 使用者改判為多旋翼 → 多旋翼的政策
    assert PT.proposal_gate(forced, False, False) == PT.proposal_gate(PROFILES[V.KIND_COPTER], False, False)
    assert PT.proposal_gate(V.detect(facts, override=V.KIND_PLANE), True, True).show_values is False


def test_gate_only_looks_at_the_kind_string_and_survives_odd_objects():
    """pid_types 不匯入 core.vehicle:它比的是 kind 字串——這裡用假物件確認字串與 core.vehicle.KIND_* 一致,而且不認得的東西一律『不提供』。"""
    shape = lambda g: (g.show_values, g.allow_param_export, g.label, g.draft, g.requires_ack)      # noqa: E731  (reason 依物件的 reason 欄位而不同,其餘一定相同)
    for kind in V.KINDS:
        fake = SimpleNamespace(kind=kind, reason="r", label="L")
        for fw_verified in (False, True):
            for ack in (False, True):
                assert shape(PT.proposal_gate(fake, fw_verified, ack)) == shape(PT.proposal_gate(PROFILES[kind], fw_verified, ack)), (kind, fw_verified, ack)
    assert PT.proposal_gate(SimpleNamespace(kind="copter"), False, False).allow_param_export is True
    assert PT.proposal_gate(SimpleNamespace(kind="quadplane"), True, True).allow_param_export is True
    for odd in (object(), SimpleNamespace(), SimpleNamespace(kind="Copter"), SimpleNamespace(kind="multirotor"), SimpleNamespace(kind=None), None):
        g = PT.proposal_gate(odd, True, True)
        assert (g.show_values, g.allow_param_export) == (False, False)
    assert PT.proposal_gate(SimpleNamespace(kind="rover", label="X"), True, True).reason == "X不提供調參建議"
    assert PT.proposal_gate(SimpleNamespace(kind="rover"), True, True).reason == "這個機型不提供調參建議"


def test_the_gate_cannot_export_values_it_hides():
    with pytest.raises(ValueError, match="show_values"):
        PT.ProposalGate(show_values=False, allow_param_export=True)
    assert PT.ProposalGate(False, False) and PT.ProposalGate(True, False) and PT.ProposalGate(True, True)
    with pytest.raises(dataclasses.FrozenInstanceError):
        PT.proposal_gate(PROFILES[V.KIND_COPTER], True).show_values = False          # type: ignore[misc]


def test_hero_firmware_is_unverified_but_exports_after_acknowledgment():
    """Hero 的韌體(ArduPlane 4.6.3,3fc7011a)不在已查證清單;勾了『我了解這是未查證草案』就能匯出 .param,沒勾什麼都不給。"""
    path = real_logs.require("hero")
    with DataFlashLog(path) as log:
        fw = firmware.identify(log)
        assert fw.verified is False and log.profile.kind == V.KIND_QUADPLANE
        g = PT.proposal_gate(log.profile, fw.verified, acknowledged=True)
    assert (g.show_values, g.allow_param_export) == (True, True)
    g = PT.proposal_gate(log.profile, fw.verified, False)
    assert (g.show_values, g.allow_param_export) == (False, False)


def test_firmware_verification_does_not_change_quadplane_export():
    verified = firmware.FirmwareId("ArduPlane", "4.8.0-dev", "874611aa", None, "VER", {})
    unverified = firmware.FirmwareId("ArduPlane", "4.6.3", "3fc7011a", None, "VER", {})
    qp = PROFILES[V.KIND_QUADPLANE]
    assert verified.verified and not unverified.verified
    for fw in (verified, unverified):
        assert PT.proposal_gate(qp, fw.verified, True).allow_param_export is True
        assert PT.proposal_gate(qp, fw.verified, False).allow_param_export is False


# ================================================================ 型別驗證

def test_status_constants():
    assert PT.STATUSES == ("ok", "warn", "bad", "na", "fail") and PT.AXES == ("roll", "pitch", "yaw")
    assert (PT.HEADLINE_MAX_CHARS, PT.NEXT_STEPS_MAX) == (30, 3)


def test_evidence_ref():
    e = PT.EvidenceRef("rate", "$.windows[0].axes.roll.rmse_dps", 348.8, 624.6)
    assert (e.product, e.t0, e.t1) == ("rate", 348.8, 624.6) and hash(e) == hash(PT.EvidenceRef("rate", "$.windows[0].axes.roll.rmse_dps", 348.8, 624.6))
    assert PT.EvidenceRef("segments").json_path == "" and PT.EvidenceRef("segments").t0 is None
    assert PT.EvidenceRef("x", t0=1, t1=1).t0 == 1                                      # t0 == t1(單點)可以
    for bad in (dict(product=""), dict(product="r", t0=1.0), dict(product="r", t1=1.0), dict(product="r", t0=2.0, t1=1.0),
                dict(product="r", t0=float("nan"), t1=1.0), dict(product="r", t0="a", t1=1.0), dict(product="r", t0=0.0, t1=float("inf"))):
        with pytest.raises(ValueError):
            PT.EvidenceRef(**bad)


def test_check_validation_and_coercion():
    ev = PT.EvidenceRef("yaw", "$.x")
    c = PT.Check("yaw_hunting", "warn", "Yaw 振盪", 0.21, ev)
    assert (c.key, c.status, c.value, c.evidence, c.missing) == ("yaw_hunting", "warn", 0.21, ev, ())
    for status in PT.STATUSES:
        assert PT.Check("k", status, "l").status == status
    for value in (None, 3, 3.5, "3.4 deg/s", np.float32(2.5), np.int64(4)):
        assert PT.Check("k", "ok", "l", value).value == value
    na = PT.Check("transition", "na", "轉換", None, None, "QTUN")                      # 單一字串不可被拆成字元
    assert na.missing == ("QTUN",)
    assert PT.Check("k", "na", "l", missing=["RATE", "PIQR"]).missing == ("RATE", "PIQR")            # list → tuple
    for bad in (dict(status="info"), dict(status=""), dict(key=""), dict(value=float("nan")), dict(value=float("inf")), dict(value=True), dict(value=[1]),
                dict(evidence="rate"), dict(missing=[1, 2]), dict(missing=("RATE", None))):
        kw = dict(key="k", status="ok", label="l")
        kw.update(bad)
        with pytest.raises(ValueError):
            PT.Check(**kw)
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.status = "ok"                                                                  # type: ignore[misc]


def test_axis_row():
    r = PT.AxisRow("roll", 3.38, 42.0, True, False, 0.4, 0.0011, None)
    assert (r.axis, r.rmse_dps, r.lag_reliable, r.bias) == ("roll", 3.38, True, None)
    d = PT.AxisRow("yaw")
    assert (d.rmse_dps, d.lag_ms, d.lag_reliable, d.kinematic, d.limit_pct, d.i_mean, d.bias) == (None, None, False, False, None, None, None)
    assert PT.AxisRow("pitch", kinematic=True).kinematic
    for bad in (dict(axis="alt"), dict(axis="Roll"), dict(axis="roll", rmse_dps=float("nan")), dict(axis="roll", lag_ms="3"), dict(axis="roll", i_mean=float("inf"))):
        with pytest.raises(ValueError):
            PT.AxisRow(**bad)


def _summary(**kw) -> PT.SummaryModel:
    base = dict(vehicle="多旋翼 hexa X · ArduCopter 4.6.1", firmware="未查證", scope="ARM 1 · 348.8–624.6 s", axes=(PT.AxisRow("roll", 3.4),),
                checks=(PT.Check("rmse", "ok", "Roll RMSE", 3.4),), headline="追蹤良好", verdict="ok")
    base.update(kw)
    return PT.SummaryModel(**base)


def test_summary_model_limits_and_coercion():
    s = _summary(axes=[PT.AxisRow("roll", 3.4), PT.AxisRow("yaw")], checks=[PT.Check("a", "ok", "A")], next_steps=["查重心", "同條件再飛一次"], key_window=[348.8, 360])
    assert isinstance(s.axes, tuple) and isinstance(s.checks, tuple) and s.next_steps == ("查重心", "同條件再飛一次") and s.key_window == (348.8, 360.0)
    assert _summary(headline="字" * 30).headline == "字" * 30                                  # 30 字(CJK 一個字元算 1)剛好可以
    with pytest.raises(ValueError, match="headline"):
        _summary(headline="字" * 31)
    assert len(_summary(next_steps=("a", "b", "c")).next_steps) == 3
    with pytest.raises(ValueError, match="next_steps"):
        _summary(next_steps=("a", "b", "c", "d"))
    assert _summary(next_steps="只有一項").next_steps == ("只有一項",)
    for v in PT.STATUSES:
        assert _summary(verdict=v).verdict == v
    for bad in (dict(verdict="info"), dict(verdict="良好"), dict(key_window=(5.0, 1.0)), dict(key_window=(1.0,)), dict(key_window=(0.0, float("nan"))),
                dict(axes=("roll",)), dict(checks=(PT.AxisRow("roll"),)), dict(next_steps=(1, 2))):
        with pytest.raises(ValueError):
            _summary(**bad)
    assert _summary(key_window=None).key_window is None and _summary().next_steps == ()
    with pytest.raises(dataclasses.FrozenInstanceError):
        s.headline = "x"                                                                     # type: ignore[misc]


def test_everything_serialises_to_json():
    s = _summary(checks=(PT.Check("k", "na", "轉換", None, PT.EvidenceRef("inventory", "$.x", 1.0, 2.0), ("QTUN",)),), next_steps=("a",), key_window=(1.0, 2.0))
    d = json.loads(json.dumps(dataclasses.asdict(s), ensure_ascii=False))
    assert d["checks"][0]["missing"] == ["QTUN"] and d["checks"][0]["evidence"]["t1"] == 2.0 and d["key_window"] == [1.0, 2.0]
    g = dataclasses.asdict(PT.proposal_gate(PROFILES[V.KIND_QUADPLANE], False, False))
    assert json.loads(json.dumps(g, ensure_ascii=False)) == g and set(g) == {"show_values", "allow_param_export", "label", "reason", "draft", "requires_ack"}
    assert s == dataclasses.replace(s) and isinstance(hash(PT.EvidenceRef("a", "b", 1.0, 2.0)), int)      # 值相等、可雜湊(證據連結可當 dict 鍵)
