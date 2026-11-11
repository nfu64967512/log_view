r"""「光流校準」分頁(ui/flowcal.py)與主視窗整合測試:離線、不需人工點擊。

  python tests\test_flowcal_ui.py [截圖輸出資料夾]

主視窗載入光流校準模擬資料 → 切到分頁 → 背景分析完成 → 建議值表、回放參數、圖表、設定檢查、
OFCA 表、報告、.param 匯出、播放游標、換參考速度重算、換 log 作廢舊結果。
"""
from __future__ import annotations

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32" and os.path.isdir(r"C:\Windows\Fonts"):
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from core import flowcal, sim_flow  # noqa: E402
from ui import theme  # noqa: E402
from ui.flowcal import FlowCalPanel  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402


def _pump(ms: int = 80):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def _wait_until(pred, timeout_ms: int = 30000) -> bool:
    waited = 0
    while waited < timeout_ms:
        if pred():
            return True
        _pump(100)
        waited += 100
    return False


_APP = None


def _app():
    """QApplication 要一直留著參照:被回收後再建 QWidget,Qt 會直接中止程式(沒有 traceback)。"""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
        _APP.setStyleSheet(theme.QSS)
    return _APP


def test_panel_standalone():
    _app()
    ld, truth = sim_flow.make_flow_sim()
    res = flowcal.analyze(ld)
    p = FlowCalPanel()
    p.resize(1200, 900)
    p.show()
    p.set_result(res, ld)
    _pump(200)
    assert p.tbl.item(0, 0).text() == "FLOW_ORIENT_YAW"
    assert p.tbl.item(0, 2).text().startswith("9300")
    assert p.tbl.item(1, 2).text() == f"{res.suggested.fx:.0f}"
    assert abs(p.spn_yaw.value() - 93.0) < 1e-6 and p.spn_fx.value() == int(res.suggested.fx)
    assert "→" in p.lbl_replay.text()
    assert p.tbl_chk.rowCount() == len(res.checks) > 5
    assert "OFCA" in p.lbl_ofca.text() and p.tbl_ofca.rowCount() == 0
    # 回放:改回 log 目前值 → 回放光流 = log 原值
    p.btn_use_cur.click()
    _pump(50)
    assert p.spn_fx.value() == 0 and abs(p.spn_yaw.value() - 90.0) < 1e-6
    import numpy as np
    assert np.allclose(p._rep_new.flow, res.data.flow_log, atol=1e-5)
    p.btn_use_sug.click()
    _pump(50)
    assert abs(p.spn_yaw.value() - 93.0) < 1e-6
    # 圖:時序 4 列(有參考速度)、擬合 3 張
    p.tabs.setCurrentWidget(p.p_time)
    _pump(150)
    p.p_time.flush_draw()
    assert len(p.p_time.fig.axes) == 4, len(p.p_time.fig.axes)
    labels = [ln.get_label() for ln in p.p_time.fig.axes[0].get_lines()]
    for want in ("IMU.GyrX(飛控陀螺儀)", "OF.bodyX", "OF.flowX(log)", "flowX 回放"):
        assert want in labels, labels
    p.set_time(res.data.t[len(res.data.t) // 2])
    assert any(a.get_visible() for a in p.p_time._anim)
    p.tabs.setCurrentWidget(p.p_fit)
    _pump(150)
    p.p_fit.flush_draw()
    assert len(p.p_fit.fig.axes) == 3
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "x.param")
        assert p.export_param(fp) == 4
        assert "FLOW_ORIENT_YAW,9300" in open(fp, encoding="utf-8").read()
        png = os.path.join(td, "fit.png")
        assert p.export_png(png) and os.path.getsize(png) > 10000
    # 失敗結果 / 沒有結果
    p.set_result(flowcal.analyze(ld, ld.t_base, ld.t_base + 5.0), ld)
    assert "⚠" in p.lbl_summary.text() and not p.btn_save_param.isEnabled()
    p.set_result(None, ld, message="測試訊息")
    assert "測試訊息" in p.lbl_summary.text()
    p.close()


def test_panel_ofca_table():
    _app()
    ld, truth = sim_flow.make_flow_sim(ofca=True)
    res = flowcal.analyze(ld)
    p = FlowCalPanel()
    p.set_result(res, ld)
    assert p.tbl_ofca.rowCount() == 2
    assert p.tbl_ofca.item(0, 6).text().endswith(f"→ {truth['ofca_new'][0]}")
    assert p.tbl_ofca.item(0, 7).text() == f"FLOW_FXSCALER={truth['ofca_new'][0]}"
    p.close()


def test_main_window_integration(shots: str | None = None):
    _app()
    w = MainWindow()
    w.resize(1500, 980)
    w.show()
    _pump(300)
    w.on_load_sim_flow()
    assert w.tabs.currentWidget() is w.p_flow
    ok = _wait_until(lambda: w.p_flow._res is not None and w.p_flow._res.ok, 30000)
    assert ok, "背景分析沒有完成"
    res = w.p_flow._res
    assert res.suggested.yaw_cd == 9300
    assert "光流校準" in w.statusBar().currentMessage()
    if shots:
        os.makedirs(shots, exist_ok=True)
        _pump(300)
        w.grab().save(os.path.join(shots, "flowcal_main.png"))
        w.p_flow.tabs.setCurrentWidget(w.p_flow.p_fit)
        _pump(300)
        w.grab().save(os.path.join(shots, "flowcal_fit.png"))
        w.p_flow.tabs.setCurrentIndex(2)
        _pump(200)
        w.grab().save(os.path.join(shots, "flowcal_checks.png"))
        w.p_flow.tabs.setCurrentWidget(w.p_flow.p_time)
        _pump(100)
    # 時間軸播放頭帶動游標
    t_mid = (res.t0 + res.t1) / 2
    w._seek(t_mid)
    _pump(100)
    assert any(a.get_visible() for a in w.p_flow.p_time._anim)
    # 換參考速度 → 重算(EKF 參考)
    i = w.p_flow.cmb_ref.findData("XKF1")
    w.p_flow.cmb_ref.setCurrentIndex(i)
    ok = _wait_until(lambda: w.p_flow._res is not None and w.p_flow._res.ref == "XKF1", 30000)
    assert ok, "換參考速度沒有重算"
    # 換 log:舊結果作廢
    w.on_load_sim_flow(ofca=True)
    assert w.p_flow._res is None or w.p_flow._res.ofca
    ok = _wait_until(lambda: w.p_flow._res is not None and w.p_flow._res.ok and w.p_flow._res.ofca, 30000)
    assert ok
    if shots:
        w.p_flow.tabs.setCurrentIndex(3)
        _pump(200)
        w.grab().save(os.path.join(shots, "flowcal_ofca.png"))
    w.close()
    _pump(100)


def main() -> int:
    shots = sys.argv[1] if len(sys.argv) > 1 else None
    tests = [("test_panel_standalone", test_panel_standalone), ("test_panel_ofca_table", test_panel_ofca_table),
             ("test_main_window_integration", lambda: test_main_window_integration(shots))]
    ok = 0
    for n, f in tests:
        try:
            f()
            ok += 1
            print(f"  [OK]   {n}")
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"  [FAIL] {n}: {type(e).__name__}: {e}")
    print(f"{ok}/{len(tests)} 通過" if ok < len(tests) else f"全部通過({ok}/{len(tests)})")
    return 0 if ok == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
