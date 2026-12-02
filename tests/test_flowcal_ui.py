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

import numpy as np  # noqa: E402
from PyQt6.QtCore import QEventLoop, QPoint, QPointF, Qt, QTimer  # noqa: E402
from PyQt6.QtGui import QWheelEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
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


def _canvas_pt(plot, ax, x_data: float, y_frac: float = 0.5) -> QPoint:
    """軸內某個 x(資料座標)、高度比例 → 畫布上的 Qt 邏輯座標。"""
    y0, y1 = ax.get_ylim()
    xd, yd = ax.transData.transform((x_data, y0 + (y1 - y0) * y_frac))
    dpr = plot.canvas.device_pixel_ratio or 1.0
    return QPoint(int(round(xd / dpr)), int(round(plot.canvas.height() - yd / dpr)))


def _wheel(widget, pos: QPoint, delta: int, mods=Qt.KeyboardModifier.NoModifier):
    ev = QWheelEvent(QPointF(pos), QPointF(widget.mapToGlobal(pos)), QPoint(0, 0), QPoint(0, delta),
                     Qt.MouseButton.NoButton, mods, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(widget, ev)


def _make_panel(**sim_kw):
    _app()
    ld, _ = sim_flow.make_flow_sim(**sim_kw)
    res = flowcal.analyze(ld)
    p = FlowCalPanel()
    p.resize(1300, 950)
    p.show()
    p.set_result(res, ld)
    p.tabs.setCurrentWidget(p.p_time)
    _pump(300)
    p.p_time.flush_draw()
    _pump(100)
    return p, ld, res


def test_time_plot_zoom(shots: str | None = None):
    p, ld, res = _make_panel()
    pl = p.p_time
    axs = pl._axs
    assert len(axs) == 4
    lo, hi = pl._zfull
    assert tuple(axs[-1].get_xlim()) == (lo, hi) and pl._zx is None
    y_full = [tuple(a.get_ylim()) for a in axs]

    # 滾輪:以游標為中心放大,四列共用時間軸
    xc = lo + 0.5 * (hi - lo)
    _wheel(pl.canvas, _canvas_pt(pl, axs[0], xc), 240)
    _pump(150)
    a, b = axs[-1].get_xlim()
    assert (b - a) < 0.7 * (hi - lo) and a < xc < b, (a, b)
    assert abs((xc - a) / (b - a) - 0.5) < 0.02                      # 游標位置在視野中的比例不變
    assert all(tuple(ax.get_xlim()) == (a, b) for ax in axs)
    assert pl._zx == (a, b)

    # 縮到很小 → 縱軸貼合可見資料(上下各留 8 %),不是畫圖時的全範圍
    x_quiet = lo + 2.0
    for _ in range(12):
        _wheel(pl.canvas, _canvas_pt(pl, axs[0], x_quiet if lo + 2 > axs[-1].get_xlim()[0] else
                                     sum(axs[-1].get_xlim()) / 2), 120)
        _pump(30)
    _pump(150)
    a, b = axs[-1].get_xlim()
    assert b - a >= pl._zmin * 0.999                                   # 不會小於最小跨度
    i0, i1 = np.searchsorted(pl._zt, a), np.searchsorted(pl._zt, b, "right")
    for k, ax in enumerate(axs):
        v = np.concatenate([y[i0:i1] for y in pl._zys[k]])
        v = v[np.isfinite(v)]
        ly, hy = ax.get_ylim()
        assert ly <= v.min() + 1e-9 and hy >= v.max() - 1e-9, (k, ly, hy, v.min(), v.max())
        assert hy - ly <= (v.max() - v.min()) * 1.25 + 0.2, (k, ly, hy)
    assert (axs[0].get_ylim()[1] - axs[0].get_ylim()[0]) < (y_full[0][1] - y_full[0][0])
    assert pl._bg is not None                                          # 縮放後游標底圖已重抓

    # Shift+滾輪:平移,跨度不變
    a0, b0 = axs[-1].get_xlim()
    _wheel(pl.canvas, _canvas_pt(pl, axs[0], (a0 + b0) / 2), 120, Qt.KeyboardModifier.ShiftModifier)
    _pump(150)
    a1, b1 = axs[-1].get_xlim()
    assert abs((b1 - a1) - (b0 - a0)) < 1e-9 and a1 != a0

    # 左鍵拖曳:平移
    a0, b0 = axs[-1].get_xlim()
    start = _canvas_pt(pl, axs[1], (a0 + b0) / 2)
    QTest.mousePress(pl.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for dx in (20, 60, 120):
        QTest.mouseMove(pl.canvas, QPoint(start.x() + dx, start.y()))
        _pump(20)
    QTest.mouseRelease(pl.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                       QPoint(start.x() + 120, start.y()))
    _pump(150)
    a2, b2 = axs[-1].get_xlim()
    assert abs((b2 - a2) - (b0 - a0)) < 1e-9 and a2 < a0, (a0, a2)  # 往右拖 = 資料往右 = 視野往左

    # 縮小到超過全範圍 → 夾在全範圍
    for _ in range(40):
        _wheel(pl.canvas, _canvas_pt(pl, axs[0], sum(axs[-1].get_xlim()) / 2), -120)
    _pump(150)
    assert tuple(axs[-1].get_xlim()) == (lo, hi) and pl._zx is None
    assert [tuple(a.get_ylim()) for a in axs] == y_full                # 回到全範圍 = 畫圖時的縱軸

    # Ctrl+滾輪:只縮放游標那一列的縱軸;之後的時間縮放不再動那一列
    pt = _canvas_pt(pl, axs[2], xc)
    before = [tuple(a.get_ylim()) for a in axs]
    _wheel(pl.canvas, pt, 120, Qt.KeyboardModifier.ControlModifier)
    _pump(150)
    after = [tuple(a.get_ylim()) for a in axs]
    assert (after[2][1] - after[2][0]) < (before[2][1] - before[2][0])
    assert after[0] == before[0] and after[1] == before[1] and after[3] == before[3]
    assert set(pl._ym) == {2}
    _wheel(pl.canvas, _canvas_pt(pl, axs[0], xc), 240)
    _pump(150)
    assert tuple(axs[2].get_ylim()) == after[2]                         # 手動調過的列不被貼合蓋掉
    assert tuple(axs[0].get_ylim()) != before[0]

    # 雙擊 → 全部還原
    pt = _canvas_pt(pl, axs[1], sum(axs[-1].get_xlim()) / 2)
    QTest.mouseDClick(pl.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt)
    _pump(150)
    assert tuple(axs[-1].get_xlim()) == (lo, hi) and not pl._ym and pl._zx is None
    assert [tuple(a.get_ylim()) for a in axs] == y_full
    if shots:
        os.makedirs(shots, exist_ok=True)
        x1 = lo + 0.55 * (hi - lo)
        for _ in range(6):
            _wheel(pl.canvas, _canvas_pt(pl, axs[0], x1), 120)
            _pump(30)
        _pump(200)
        p.grab().save(os.path.join(shots, "flowcal_zoom.png"))
        p.btn_focus.click()
        _pump(300)
        p.grab().save(os.path.join(shots, "flowcal_zoom_focus.png"))
        p.btn_focus.click()
    p.close()


def test_zoom_survives_replay_and_resets_on_new_result():
    p, ld, res = _make_panel()
    pl = p.p_time
    axs = pl._axs
    lo, hi = pl._zfull
    xc = lo + 0.6 * (hi - lo)
    for _ in range(3):
        _wheel(pl.canvas, _canvas_pt(pl, axs[0], xc), 120)
        _pump(30)
    _pump(150)
    _wheel(pl.canvas, _canvas_pt(pl, axs[3], xc), 120, Qt.KeyboardModifier.ControlModifier)
    _pump(100)
    view = tuple(axs[-1].get_xlim())
    ym = dict(pl._ym)
    assert view != (lo, hi) and ym
    old_axs = pl._axs
    # 改回放參數 → 整張圖重畫,但視野保留
    p.spn_fx.setValue(p.spn_fx.value() + 15)
    assert _wait_until(lambda: pl._axs is not old_axs, 5000)
    _pump(150)
    assert pl._axs and tuple(pl._axs[-1].get_xlim()) == view, (pl._axs[-1].get_xlim(), view)
    assert pl._ym == ym and tuple(pl._axs[3].get_ylim()) == ym[3]
    # 回放線有更新(回放 flow 與 log 的 flow 不同)
    assert any(ln.get_label() == "flowX 回放" for ln in pl._axs[0].get_lines())
    # 播放游標在放大後仍在
    p.set_time(ld.t_base + (view[0] + view[1]) / 2)
    _pump(100)
    assert any(a.get_visible() for a in pl._anim)
    # 工具列「首頁」→ 還原
    pl.toolbar._actions["home"].trigger()
    _pump(100)
    assert tuple(pl._axs[-1].get_xlim()) == pl._zfull and not pl._ym
    # 再縮放後換分析區間(新的分析結果)→ 視野還原到新範圍
    _wheel(pl.canvas, _canvas_pt(pl, pl._axs[0], xc), 240)
    _pump(100)
    assert pl._zx is not None
    res2 = flowcal.analyze(ld, ld.t_base + 20.0, ld.t_base + 90.0)
    p.set_result(res2, ld)
    _pump(200)
    pl.flush_draw()
    assert pl._zx is None and tuple(pl._axs[-1].get_xlim()) == pl._zfull
    assert pl._zfull[0] >= 19.9 and pl._zfull[1] <= 90.1
    # 沒有結果時(佔位圖)滾輪不出錯
    p.set_result(None, ld, message="測試")
    _pump(100)
    _wheel(pl.canvas, QPoint(100, 100), 120)
    _wheel(pl.canvas, QPoint(100, 100), 120, Qt.KeyboardModifier.ControlModifier)
    QTest.mouseDClick(pl.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(100, 100))
    pl.reset_view()
    p.close()


def test_fit_plot_zoom():
    p, ld, res = _make_panel()
    pf = p.p_fit
    p.tabs.setCurrentWidget(pf)
    _pump(300)
    pf.flush_draw()
    _pump(100)
    axs = [a for a in pf.fig.axes if a.axison]
    assert len(axs) == 3
    ax = axs[0]
    home = (tuple(ax.get_xlim()), tuple(ax.get_ylim()))
    other = [(tuple(a.get_xlim()), tuple(a.get_ylim())) for a in axs[1:]]
    x0, x1 = home[0]
    y0, y1 = home[1]
    xc = x0 + 0.25 * (x1 - x0)
    pt = _canvas_pt(pf, ax, xc, 0.5)
    _wheel(pf.canvas, pt, 240)
    _pump(150)
    nx, ny = ax.get_xlim(), ax.get_ylim()
    assert (nx[1] - nx[0]) < 0.7 * (x1 - x0) and (ny[1] - ny[0]) < 0.7 * (y1 - y0)
    assert nx[0] < xc < nx[1]
    assert [(tuple(a.get_xlim()), tuple(a.get_ylim())) for a in axs[1:]] == other    # 只動游標下那張圖
    # 拖曳平移
    start = _canvas_pt(pf, ax, sum(nx) / 2, 0.5)
    QTest.mousePress(pf.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for dx in (20, 60):
        QTest.mouseMove(pf.canvas, QPoint(start.x() + dx, start.y() + dx // 2))
        _pump(20)
    QTest.mouseRelease(pf.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                       QPoint(start.x() + 60, start.y() + 30))
    _pump(100)
    mx = ax.get_xlim()
    assert abs((mx[1] - mx[0]) - (nx[1] - nx[0])) < 1e-9 and mx[0] < nx[0]
    # 雙擊 → 還原那一張
    QTest.mouseDClick(pf.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                      _canvas_pt(pf, ax, sum(mx) / 2, 0.5))
    _pump(100)
    assert (tuple(ax.get_xlim()), tuple(ax.get_ylim())) == home
    # 工具列「首頁」:全部還原
    _wheel(pf.canvas, _canvas_pt(pf, axs[1], 0.0, 0.5), 240)
    _pump(100)
    pf.toolbar._actions["home"].trigger()
    _pump(100)
    assert [(tuple(a.get_xlim()), tuple(a.get_ylim())) for a in axs[1:]] == other
    p.close()


def test_focus_mode_gives_plot_the_space():
    p, ld, res = _make_panel()
    h0 = p.p_time.height()
    assert "放大圖表" not in p.p_time.lbl_zoom_hint.text()                # 圖夠高:不提醒
    p.resize(1300, 640)                                                  # 偏矮的視窗:提示按「放大圖表」
    _pump(300)
    assert p.p_time.height() < 340 and "放大圖表" in p.p_time.lbl_zoom_hint.text()
    p.resize(1300, 950)
    _pump(300)
    assert "放大圖表" not in p.p_time.lbl_zoom_hint.text()
    h0 = p.p_time.height()
    assert p.lbl_summary.isVisible() and p.tbl.isVisible() and p.btn_focus.text() == "放大圖表"
    p.btn_focus.click()
    _pump(300)
    assert not p.lbl_summary.isVisible() and not p.tbl.isVisible() and not p.lbl_tips.isVisible()
    assert p.spn_fx.isVisible() and p.btn_use_sug.isVisible()           # 回放參數還在
    assert p.p_time.height() > h0 + 150, (h0, p.p_time.height())
    assert p.btn_focus.text() == "還原版面"
    p.btn_focus.click()
    _pump(300)
    assert p.lbl_summary.isVisible() and p.tbl.isVisible() and p.lbl_tips.isVisible()
    assert abs(p.p_time.height() - h0) <= 2
    p.close()


def main() -> int:
    shots = sys.argv[1] if len(sys.argv) > 1 else None
    tests = [("test_panel_standalone", test_panel_standalone), ("test_panel_ofca_table", test_panel_ofca_table),
             ("test_time_plot_zoom", lambda: test_time_plot_zoom(shots)),
             ("test_zoom_survives_replay_and_resets_on_new_result", test_zoom_survives_replay_and_resets_on_new_result),
             ("test_fit_plot_zoom", test_fit_plot_zoom),
             ("test_focus_mode_gives_plot_the_space", test_focus_mode_gives_plot_the_space),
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
