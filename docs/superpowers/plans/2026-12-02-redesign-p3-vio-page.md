# 改版計畫 3：「誤差分析」頁（合併 7 個 VIO 分頁）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 平面軌跡、誤差熱點、3D 軌跡、誤差時序、軸向誤差、誤差分佈、統計表 7 個分頁合成一頁「誤差分析」（WidgetBoard），加一張「重點數字」卡與一句白話結論。原本的 ATE 設定面板變成這一頁右側可收起的抽屜。開檔、模擬資料與進度條搬進左上的 log 卡。導覽拿掉臨時的「ATE 設定」項。

**Architecture:**
- `ui/vio_model.py`（純函式）：從 `AteResult` 算出結論句與各卡 headline。
- `ui/vio_page.py`（`VioPage`）：把既有的 7 個 plot 物件與統計表放進 `WidgetBoard("vio")` 的卡片；右側抽屜放既有的 ATE 面板（QScrollArea）。
- `MainWindow`：7 個 VIO 分頁與 ATE 分頁換成一個 `p_vio` 分頁。plot 物件保留同名屬性（`p_top`…），只是父元件換成卡片；計算、繪圖與播放頭的程式碼不動。

**Tech Stack:** PyQt6、matplotlib（既有 `ui.plots`）、pytest（offscreen）、script 式 `tests/test_gui.py`

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（「審稿後補上的決定」第 1 點；草稿 `mockups/App_VIO.dc.html`）

## Global Constraints

- 不改 core/ 的計算。結論句只取 `res.stats` 既有的數字（`3d.rmse`、`3d.p95`、`3d.max`、`axes[E|N|U].p95`）和 `res.t`、`res.e3`。
- 沒有判定門檻就不寫好壞，只寫量測（例如「最大 1.31 m，在 01:58」），不寫「良好 / 正常 / 偏大」。
- 數字一律寫到小數點後 2 位，單位 m；時間用 `mm:ss`，相對於 `logdata.t_base`。
- 卡片 key 與預設寬度依序為：`kpi` 12、`top` 6、`err` 6、`axis` 4、`dist` 4、`heat` 4、`stats` 6、`p3d` 6。`stats` 和 `p3d` 預設收起。
- 每張圖保留自己的 matplotlib 工具列（單張存圖、縮放）。
- 不動 3D 地圖頁與上方欄位圖。
- 測試與 commit 規則同計畫 1、2；直接跑 pytest 時設 `OPENBLAS_CORETYPE=Haswell QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1`。

## Review Focus

1. **沒有結果（剛載入、計算失敗、區間無效）**：結論列與重點數字顯示佔位，不顯示上一份 log 的數字。→ Task 1 `test_summary_none`；Task 3 `test_vio_page_placeholder`
2. **播放頭**：在誤差分析頁播放時，看得到的每張圖都跟著游標走；收起的卡不畫。→ Task 4 的 test_gui 檢查「切到誤差分析後平面軌跡與誤差時序都有游標」
3. **抽屜收起後**：ATE 設定（參考 / 估測、對齊、區間）仍能從「檢視」選單叫出來，空白鍵仍控制播放。→ Task 4 test_gui
4. **極端結果**：`e3` 全是 NaN，或只有 1 個樣本，或三軸 P95 相同：結論句不當機，也不亂點名一個方向。→ Task 1 `test_summary_degenerate`
5. **舊版面設定**：計畫 1 的 WidgetBoard 容錯已涵蓋；這裡只確認 `VioPage` 建構時會呼叫 `restore()`。→ Task 3 `test_vio_page_restores_layout`

---

### Task 1：結論模型 `ui/vio_model.py`

**Files:**
- Create: `ui/vio_model.py`
- Test: `tests/test_vio_model.py`

**Interfaces:**
- Produces：
  - `@dataclass(frozen=True) class VioSummary`：`verdict: str`、`headlines: dict[str, str]`（key 是卡片 key）、`worst_axis: str | None`
  - `vio_summary(res, t_base: float) -> VioSummary | None`：`res` 是 None 時回傳 None
  - `AXIS_ZH = {"E": "東西", "N": "南北", "U": "高度"}`

規則：
- `s = res.stats`。
- **worst_axis**：取 `s["axes"][k]["p95"]` 最大的軸。最大值必須比第二大至少高 10%，否則為 None（不亂點名）。
- **verdict**：`"平均偏差 {s['3d']['rmse']:.2f} m，95% 在 {s['3d']['p95']:.2f} m 以內。"`；有 worst_axis 時再接 `"偏差最大的方向：{AXIS_ZH[k]}。"`。
- **headlines**：
  - `kpi`：同 verdict
  - `err`：`"最大 {max:.2f} m，在 {mm:ss}"`，時間取 `res.t[nanargmax(res.e3)] - t_base`；`e3` 全是 NaN 時寫 `"最大 {max:.2f} m"`
  - `axis`：有 worst_axis 時寫 `"{AXIS_ZH[k]}偏最多（95% 在 {p95:.2f} m 內）"`，否則寫 `"三個方向差不多"`
  - `dist`：`"95% 在 {p95:.2f} m 以內"`
  - `top`、`heat`、`stats`、`p3d`：空字串

- [ ] **Step 1：寫失敗的測試**

```python
def fake_res(e3, axes_p95=(0.31, 0.38, 0.71), t0=100.0):
    e3 = np.asarray(e3, float)
    s = {"n": len(e3), "3d": {"rmse": 0.42, "p95": 0.88, "max": float(np.nanmax(e3)) if np.isfinite(e3).any() else 0.0},
         "2d": {"rmse": 0.29}, "axes": {k: {"p95": v} for k, v in zip("ENU", axes_p95)}}
    return SimpleNamespace(stats=s, t=t0 + np.arange(len(e3)) * 0.5, e3=e3)

def test_summary_text_and_worst_axis():
    e3 = np.full(400, 0.3)
    e3[236] = 1.31                                          # 236 × 0.5 s = 118 s = 01:58
    v = vio_summary(fake_res(e3), 100.0)
    assert v.verdict == "平均偏差 0.42 m，95% 在 0.88 m 以內。偏差最大的方向：高度。"
    assert v.headlines["err"] == "最大 1.31 m，在 01:58" and v.headlines["axis"] == "高度偏最多（95% 在 0.71 m 內）"
    assert v.headlines["dist"] == "95% 在 0.88 m 以內" and v.headlines["top"] == "" and v.worst_axis == "U"

def test_summary_degenerate():
    v = vio_summary(fake_res([np.nan, np.nan], axes_p95=(0.5, 0.5, 0.52)), 0.0)
    assert v.worst_axis is None and v.headlines["axis"] == "三個方向差不多" and "方向" not in v.verdict
    assert v.headlines["err"].startswith("最大 ") and "在" not in v.headlines["err"]
    assert vio_summary(fake_res([0.2], t0=0.0), 0.0).headlines["err"] == "最大 0.20 m，在 00:00"

def test_summary_none():
    assert vio_summary(None, 0.0) is None

def test_no_judgement_words():
    v = vio_summary(fake_res(np.full(10, 0.3)), 0.0)
    assert not any(w in v.verdict + "".join(v.headlines.values()) for w in ("良好", "正常", "偏大", "太差"))
```

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_vio_model.py -q -p no:cacheprovider`
Expected: FAIL（`ui.vio_model` 不存在）

- [ ] **Step 3：實作 `ui/vio_model.py`**

- [ ] **Step 4：跑測試確認通過**

Run: 同 Step 2
Expected: PASS

- [ ] **Step 5：提交**

```bash
git add ui/vio_model.py tests/test_vio_model.py
git commit -m "Add plain-language VIO error summary model (誤差分析結論模型)"
```

### Task 2：log 卡加進度條

**Files:**
- Modify: `ui/shell.py`
- Test: `tests/test_shell_ui.py`

**Interfaces:**
- Produces：`LogCard.progress: QProgressBar`，預設隱藏、範圍 0–100、`textVisible=False`、高 6 px，放在檔名列下方。主視窗 Task 4 會把 `self.progress` 指向它。

- [ ] **Step 1：寫失敗的測試**

```python
def test_log_card_progress_hidden_by_default(qapp):
    from ui.shell import LogCard
    c = LogCard()
    assert not c.progress.isVisibleTo(c) and (c.progress.minimum(), c.progress.maximum()) == (0, 100)
```

- [ ] **Step 2：跑測試確認失敗**
- [ ] **Step 3：實作**
- [ ] **Step 4：跑測試確認通過**
- [ ] **Step 5：提交**

```bash
git add ui/shell.py tests/test_shell_ui.py
git commit -m "Add a progress bar to the log card (log 卡進度條)"
```

### Task 3：誤差分析頁 `ui/vio_page.py`

**Files:**
- Create: `ui/vio_page.py`
- Test: `tests/test_vio_page_ui.py`

**Interfaces:**
- Consumes：Task 1 的 `VioSummary`；`ui.board.WidgetBoard`、`BoardCard`
- Produces：
  - `class VioPage(QWidget)`：
    - 建構：`__init__(cards: Sequence[tuple[str, str, QWidget, int, bool]], drawer: QWidget, *, settings: QSettings | None = None, parent=None)`，`cards` 的每一項是 `(key, 標題, 內容元件, 預設寬, 預設收起)`
    - 屬性：
      - `board: WidgetBoard`（page_key `"vio"`；建構時加完卡片就呼叫 `restore()`）
      - `btn_edit`（checkable「編排版面」）
      - `btn_settings`（checkable「ATE 設定」，預設勾選，切抽屜顯示）
      - `drawer`（固定寬 340 px）
      - `lbl_verdict`（結論句；沒有結果時寫 `MSG_NO_RESULT = "選好參考與估測軌跡、按「計算 ATE」後，這裡顯示誤差分析"`）
    - 方法：
      - `set_summary(summary: VioSummary | None) -> None`：設 `lbl_verdict` 與各卡 headline；None 時全部清空並顯示 `MSG_NO_RESULT`
      - `show_settings(on: bool) -> None`
      - `set_time(t) -> None`：轉給每張可見卡片內容裡有 `set_time` 的元件
      - `export_png(path: str) -> bool`：`grab().save`
  - 版面：
    - 頂列：`btn_edit`、`btn_settings`、`lbl_verdict`（粗體 13pt，自動換行）
    - 下方：水平排列，左邊 `board`（伸展），右邊 `drawer`

- [ ] **Step 1：寫失敗的測試**

```python
def make(tmp_path):
    plots = {k: QLabel(k) for k in ("kpi", "top", "err", "axis", "dist", "heat", "stats", "p3d")}
    spec = [("kpi", "重點數字", plots["kpi"], 12, False), ("top", "平面軌跡", plots["top"], 6, False), ("err", "偏差隨時間", plots["err"], 6, False),
            ("axis", "哪個方向偏最多", plots["axis"], 4, False), ("dist", "偏差分佈", plots["dist"], 4, False), ("heat", "哪裡偏差大", plots["heat"], 4, False),
            ("stats", "統計表", plots["stats"], 6, True), ("p3d", "3D 軌跡", plots["p3d"], 6, True)]
    p = VioPage(spec, QLabel("drawer"), settings=QSettings(str(tmp_path / "v.ini"), QSettings.Format.IniFormat))
    p.resize(1500, 1000); p.show(); QApplication.processEvents()
    return p

def test_vio_page_cards_and_defaults(qapp, tmp_path):
    p = make(tmp_path)
    assert p.board.visible_keys() == ["kpi", "top", "err", "axis", "dist", "heat"] and p.drawer.isVisibleTo(p)
    p.btn_settings.click()
    assert not p.drawer.isVisibleTo(p)

def test_vio_page_placeholder(qapp, tmp_path):
    p = make(tmp_path)
    assert p.lbl_verdict.text() == MSG_NO_RESULT
    p.set_summary(VioSummary("平均偏差 0.42 m。", {"kpi": "平均偏差 0.42 m。", "err": "最大 1.31 m，在 01:58"}, "U"))
    assert p.lbl_verdict.text() == "平均偏差 0.42 m。" and p.board.card("err").lbl_headline.text() == "最大 1.31 m，在 01:58"
    p.set_summary(None)
    assert p.lbl_verdict.text() == MSG_NO_RESULT and not p.board.card("err").lbl_headline.isVisibleTo(p)

def test_vio_page_forwards_time_to_visible_cards(qapp, tmp_path):
    got = []
    class Spy(QLabel):
        def set_time(self, t): got.append((self.text(), t))
    spec = [("a", "A", Spy("a"), 6, False), ("b", "B", Spy("b"), 6, True)]
    p = VioPage(spec, QLabel("d"), settings=QSettings(str(tmp_path / "w.ini"), QSettings.Format.IniFormat))
    p.set_time(5.0)
    assert got == [("a", 5.0)]

def test_vio_page_restores_layout(qapp, tmp_path):
    s = QSettings(str(tmp_path / "r.ini"), QSettings.Format.IniFormat)
    s.setValue("board/vio", json.dumps({"v": 1, "order": ["err", "kpi"], "span": {}, "hidden": []}))
    p = VioPage([("kpi", "K", QLabel("k"), 12, False), ("err", "E", QLabel("e"), 6, False)], QLabel("d"), settings=s)
    assert p.board.visible_keys() == ["err", "kpi"]
```

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_vio_page_ui.py -q -p no:cacheprovider`
Expected: FAIL（`ui.vio_page` 不存在）

- [ ] **Step 3：實作 `ui/vio_page.py`**
- [ ] **Step 4：跑測試確認通過**
- [ ] **Step 5：提交**

```bash
git add ui/vio_page.py tests/test_vio_page_ui.py
git commit -m "Add VIO error analysis page with board and settings drawer (誤差分析頁)"
```

### Task 4：主視窗換成「誤差分析」頁

**Files:**
- Modify: `ui/main_window.py`：`NAV`、`_build_left`、`_build_ate_panel`、`_build_right`、`_show_result`、清空結果的地方、`on_export_png`、`_build_view_menu`
- Modify: `tests/test_gui.py`；`tests/test_pid_tab_ui.py:1148`、`tests/test_pid_pages_ui.py:1056`（分頁數 19 → 12）
- Modify: `tests/tools/run_gate.py`：`test_gui` 的 checks 數；`shell_pytest` 加上 `tests/test_vio_model.py`、`tests/test_vio_page_ui.py`
- Modify: `tests/tools/gate_baseline.json`：`shell_pytest.min_passed`

**Interfaces:**
- Consumes：Task 1–3
- Produces：
  - `MainWindow.p_vio: VioPage`
  - `NAV` 的 VIO 群組只剩 `("vio", "p_vio", "誤差分析", "M2 13l4-5 3 3 5-7")` 與 `ekf`
  - 主分頁依序是：3D 地圖、PID 調參、失事分析、資料總覽、軌跡播放、誤差分析、EKF 來源、光流校準、報告、欄位瀏覽、參數、訊息，共 12 個

改法：
- **`_build_left`**：先建 `log_card`，再建 ATE 面板。`self.progress = self.log_card.progress`。
- **`_build_ate_panel`**：
  - 拿掉「1. 資料來源」卡的〔開啟 .bin…〕〔模擬資料〕兩鈕與進度條（改由 log 卡負責）。`lbl_file` 留在這張卡。
  - 拿掉「結果」卡。它的 6 個 `StatTile` 與 `lbl_align_info` 改由 `_build_right` 放進 `kpi` 卡的內容：兩列網格，每列 3 個磚，下面是對齊說明。
- **`_build_right`**：
  - 7 個 plot 與統計表頁不再 `addTab`，改組成 `VioPage(cards, drawer=self._ate_page)`。cards 依序：
    - `kpi` 重點數字
    - `top` 平面軌跡 ← `p_top`
    - `err` 偏差隨時間 ← `p_err`
    - `axis` 哪個方向偏最多 ← `p_axis`
    - `dist` 偏差分佈 ← `p_dist`
    - `heat` 哪裡偏差大 ← `p_heat`
    - `stats` 統計表 ← `_stats_page`
    - `p3d` 3D 軌跡 ← `p_3d`
  - `addTab(self.p_vio, "誤差分析")` 放在「軌跡播放」之後。
  - 每張圖卡的最小高度 280 px，`kpi` 不限。
- **`_show_result`**：`self.p_vio.set_summary(vio_summary(res, self.logdata.t_base))`；原本「在資料總覽就切到 `p_top`」改成切到 `p_vio`。
- **清空結果**：凡是清空結果、把 `self.result` 設為 None 的地方，同時呼叫 `p_vio.set_summary(None)`。
- **`on_export_png`**：拿掉計畫 1 的 `_ate_page` 特例與 `_last_chart_page`（ATE 面板已不是分頁）。`VioPage` 有 `export_png`，存的是整頁看板；單張圖用卡片裡的 matplotlib 工具列。
- **檢視選單**：「切到「ATE 設定」」改成 `show_page("vio")` 加 `p_vio.show_settings(True)`。

- [ ] **Step 1：改 `tests/test_gui.py`（先讓它失敗）**

分頁與導覽：
- 分頁數斷言改成 12：`check("分頁數 = 12(VIO 7 頁合併成誤差分析)", w.tabs.count() == 12, ...)`。
- 導覽群組不變；導覽項加一條：`check("VIO 群組只有誤差分析與 EKF 來源", [k for k in w.nav.keys() if k in ("vio", "ekf", "ate", "top")] == ["vio", "ekf"])`。

切頁：
- 每處 `w.tabs.setCurrentWidget(w.p_top)` 或 `w.tabs.setCurrentWidget(w.p_err)` 改成 `w.show_page("vio")`。`_visible_cursors(w.p_top)`、`_visible_cursors(w.p_err)` 的斷言照留：兩張圖在同一頁都可見，正好驗證 Review Focus 2。
- 「程式切分頁時導覽跟著變」改用 `w.tabs.setCurrentWidget(w.p_vio)`，預期 `nav.current() == "vio"`。

「每張圖都畫得出來」改成檢查兩組：
- 仍是分頁的 PlotWidget（資料總覽、軌跡播放）。
- `w._result_plots()` 在 `show_page("vio")` 之後的每一張。`p_3d` 預設收起，先 `w.p_vio.board.set_hidden("p3d", False)` 再檢查。

其他：
- 存圖段（原第 316–326 行）的 `w.tabs.currentWidget().save_png` 改成 `w.p_top.save_png`。
- 計畫 1 的「在 ATE 設定頁按存圖 → 存出最後看過的圖表」改成「在誤差分析頁按存圖 → 存出整頁看板」：`show_page("vio")` 後呼叫 `on_export_png()`，檔案存在且大於 20000 bytes。
- 原第 537 行的 `show_page("ate")` 改成 `show_page("vio")` 加 `w.p_vio.show_settings(True)`。
- 結果段新增：

```python
check("誤差分析結論", w.p_vio.lbl_verdict.text().startswith("平均偏差 "), f"({w.p_vio.lbl_verdict.text()[:40]})")
check("重點數字卡含統計磚", w.p_vio.board.card("kpi").isAncestorOf(w.tile_3d))
check("log 卡有進度條", w.progress is w.log_card.progress)
```

- 收起抽屜後，從檢視選單叫回：用選單動作的文字「切到「ATE 設定」」找到並 `trigger()`，然後 `check(w.p_vio.drawer.isVisible())`。

- [ ] **Step 2：跑測試確認失敗**

Run: `python tests/test_gui.py`
Expected: 新的檢查 FAIL

- [ ] **Step 3：照上面的改法改 `ui/main_window.py`**

- [ ] **Step 4：跑 test_gui 與 PID 的主視窗測試，更新分頁數**

Run: `python tests/test_gui.py` 與 `python -m pytest tests/test_pid_tab_ui.py tests/test_pid_pages_ui.py -k main_window -q -p no:cacheprovider`
Expected: 全部 OK；`test_pid_tab_ui.py:1148` 與 `test_pid_pages_ui.py:1056` 的 19 改成 12

- [ ] **Step 5：更新 gate，跑 gui 與 fast gate**

Run: `python tests/tools/run_gate.py gui` 與 `python tests/tools/run_gate.py fast`
Expected: 全綠

- [ ] **Step 6：實機截圖**

Windows 原生平台，載入 `output/00000121.BIN`，切到誤差分析頁。截一張抽屜打開的、一張收起的，交給使用者。

- [ ] **Step 7：提交**

```bash
git add ui/main_window.py tests/ tests/tools/
git commit -m "Merge the seven VIO tabs into one error analysis page (誤差分析頁取代 7 個 VIO 分頁)"
```
