# 改版計畫 1：收拾工作樹＋新外殼基礎 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 收拾工作樹、合併改名分支，然後做出新外殼：石板藍配色、左側分組導覽＋log 卡、可調小工具板元件（WidgetBoard）。各頁內容這一份先不改。

**Architecture:** `self.tabs`（QTabWidget）保留，藏起分頁列，改由左側 `NavRail` 切換。左側舊的 `self.side`（ATE 分析 / 欄位 / 參數 / 訊息）拆掉，四頁搬進 `self.tabs`。`WidgetBoard` 是獨立元件：12 格網格、卡片可移動、換寬、收起，版面存在 QSettings。這一份只做好元件並測試，計畫 2 起由各頁套用。

**Tech Stack:** Python 3.14、PyQt6（QtWidgets / QtSvg 外掛）、pytest（offscreen）、既有 script 式 GUI 測試與 `tests/tools/run_gate.py`

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（草稿：`docs/superpowers/specs/mockups/`）

## 整體分期（每期一份計畫，本檔是計畫 1）

1. **本檔**：收拾工作樹、合併改名、配色、導覽外殼、WidgetBoard 元件
2. PID 調參頁改成 WidgetBoard（Rate / 油門 / 追蹤圖 / 馬達 / 順序 / 濾波＋「更多」）
3. 誤差分析頁：合併 7 個 VIO 分頁，ATE 設定列搬進頁頂（拿掉臨時的「ATE 設定」導覽項）
4. 失事分析頁
5. 光流校準＋EKF 來源
6. 資料總覽、軌跡播放、報告（卡片化）；欄位 / 參數 / 訊息（只換外觀）

## Global Constraints

- 不動 3D 地圖頁，也不改上方欄位圖 `fplot` 的現有行為（可收起，位於所有頁上方）。
- 不改 core/、pid_advisor/ 的計算與判定。
- 離線：不可加任何網路載入的資源。字型只用系統字：中文 `Microsoft JhengHei UI`，英數 `Segoe UI`，數字 `Consolas`（不引入 Fira）。
- 不用綠色表示「正常」：`S_GOOD` 不得出現在狀態 chip。
- 配色 token（照 spec）：底 `#0F172A`、卡片 `#1B2336`、內嵌 `#141C2E`、導覽 `#0B1120`、互動 `#60A5FA`、主要按鈕 `#2563EB`、注意 `#FBBF24`、實際線 `#FB923C`、次要字 `#94A3B8`、框線 `#334155`。
- 狀態 = 圖示＋文字：▲ 注意（warn）、✓ 跟得上（ok）、✕ 嚴重（crit）、— 排除（out）。
- 每個 commit 訊息格式同專案：英文摘要＋（中文），結尾加 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
- 每個 task 結束時 `python tests/tools/run_gate.py gui` 要綠；動到共用模組的 task 也要跑 `fast`。

## Review Focus

1. **舊版或損壞的版面設定**：QSettings 裡存的是舊版本的卡片清單（有卡片被移除或新增），或 JSON 壞掉。預期：不當機；未知的卡忽略，新卡用預設位置，壞掉就整個用預設。→ Task 5 `test_restore_tolerates_stale_and_corrupt`
2. **窄視窗（< 900 px）**：預期每張卡都變成整列寬，不會被裁掉。→ Task 5 `test_narrow_board_stacks_full_width`
3. **全部卡片都被收起**：預期顯示空白提示，提示怎麼勾回來，不是一片空白。→ Task 5 `test_all_hidden_shows_hint`
4. **用導覽切頁**：預期 PID / 失事 / 光流的延遲分析照舊觸發，當前頁拿得到播放頭時間；程式碼切分頁（例如摘要卡跳轉）時，導覽的選取要跟著變。→ Task 6 的 test_gui 檢查
5. **按過導覽按鈕後，空白鍵和方向鍵仍控制播放**：預期導覽按鈕不搶焦點。→ Task 4 `test_nav_buttons_do_not_take_focus`

---

### Task 1: 階段 0-A——盤點並收拾未提交的修改（需要使用者決定）

**Files:**
- Inspect only：`git status` 列出的 16 個已修改檔案、3 個 output/ 未追蹤檔

工作樹的修改分兩批（由修改時間判斷）：
- **A 批（11-13，光流）**：`ui/flowcal.py`、`ui/plots.py`、`tests/test_flowcal_ui.py`、`README.md`
- **B 批（11-30，PID .param 匯出等）**：`core/pid_types.py`、`core/tuning_model.py`、`docs/pid_advisor.md`、`ui/pid/panel.py`、`ui/pid/pages/params.py`、`ui/tuning.py`，以及 `tests/test_pid_export_ui.py`、`test_pid_firmware_463.py`、`test_pid_params_ui.py`、`test_pid_policy.py`、`test_pid_tab_ui.py`、`test_tuning.py`
- `output/crash_0000012{1,4}.json`、`output/vio_accuracy_00000121.md`：分析產物，不提交

- [ ] **Step 1：讀兩批的 diff，各寫三行摘要（做了什麼、看起來完成了沒、有沒有半成品）**

Run: `git diff -- ui/flowcal.py ui/plots.py tests/test_flowcal_ui.py README.md` 與 B 批的同類指令

- [ ] **Step 2：分批跑測試**

Run: `python tests/test_flowcal_ui.py`（A 批）、`python -m pytest tests/test_pid_*.py -q -p no:cacheprovider`、`TUNING_MATRIX=0 python tests/test_tuning.py`（B 批）
所有直接跑的 pytest 都要先設 `OPENBLAS_CORETYPE=Haswell` 與 `QT_QPA_PLATFORM=offscreen`（gate 的 `child_env` 會自動設；沒設時 Hero 黃金檔會因 OpenBLAS 核心不同差 5–12 ulp 而假紅）。
Expected: 記下每批的通過數與失敗項

- [ ] **Step 3：把摘要和測試結果交給使用者，問每批要「提交」還是「另存成 patch 後丟棄」**

停在這裡等回答，不得自行決定。

- [ ] **Step 4：照使用者的決定處理**

- 提交：每批一個 commit，訊息依內容寫，例如 `Add optical-flow replay plot polish (光流回放圖修整)`。
- 丟棄：先 `git diff -- <files> > docs/superpowers/plans/stash/<批名>.patch` 留底，再 `git checkout -- <files>`。

- [ ] **Step 5：確認工作樹乾淨**

Run: `git status --short | grep -v __pycache__ | grep -v "^?? output/"`
Expected: 只剩 `docs/superpowers/`（本計畫與 spec）

- [ ] **Step 6：提交 spec、草稿與本計畫**

```bash
git add docs/superpowers
git commit -m "Add app redesign spec, mockups and foundation plan (全 app 改版設計與計畫 1)"
```

### Task 2: 階段 0-B——合併改名分支，開改版分支

**Files:**
- Merge：`rename-aesil-log-viewer`（8d1aeeb，base d7208c4）；worktree 在 `../aesil_rename_wt`

- [ ] **Step 1：合併**

Run: `git merge --no-ff rename-aesil-log-viewer`
Expected: 自動合併成功；有衝突就停下，回報衝突檔案給使用者

- [ ] **Step 2：跑 fast 與 gui gate**

Run: `python tests/tools/run_gate.py fast` 然後 `python tests/tools/run_gate.py gui`
Expected: 兩者 PASS（`test_dflog` 18/19 是 KNOWN_RED 白名單內的已知紅燈）

- [ ] **Step 3：清掉改名 worktree，開改版分支**

```bash
git worktree remove ../aesil_rename_wt
git branch -d rename-aesil-log-viewer
git switch -c ui-redesign
```

推送不在本計畫內。要推送時先問使用者。

### Task 3: 新配色 token 與 QSS

**Files:**
- Modify: `ui/theme.py`（色碼常數、`QSS` 字串）
- Test: `tests/test_shell_ui.py`（新檔；本 task 只放配色測試）

**Interfaces:**
- Produces：`theme` 保留所有既有常數名稱（`PLANE`、`SURFACE`、`PANEL`、`INK`、`INK_2`、`MUTED`、`GRID`、`BASELINE`、`BORDER`、`C_REF`、`C_EST`、`S_WARN`、`S_CRIT`…），只換值；新增 `CARD`、`INSET`、`NAV`、`ACCENT`、`PRIMARY`。QSS 新增選擇器：`QWidget#NavColumn`、`QPushButton#NavItem`（`:checked` 為選中）、`QLabel#NavGroup`、`QFrame#LogCard`、`QFrame#BoardCard`、`QLabel#CardTitle`、`QLabel#CardHeadline`、`QLabel#StatusChip[level="warn"|"ok"|"crit"|"out"]`、`QWidget#BoardTray`、`QToolButton#CardTool`、`QPushButton#Primary`（改用 `PRIMARY`）。

新值：`PLANE="#0F172A"`、`SURFACE="#141C2E"`（圖表底）、`PANEL="#1B2336"`、`CARD="#1B2336"`、`INSET="#141C2E"`、`NAV="#0B1120"`、`INK="#F8FAFC"`、`INK_2="#CBD5E1"`、`MUTED="#94A3B8"`、`GRID="#1E293B"`、`BASELINE="#273248"`、`BORDER="#334155"`、`C_REF="#60A5FA"`、`C_EST="#FB923C"`、`ACCENT="#60A5FA"`、`PRIMARY="#2563EB"`、`S_WARN="#FBBF24"`、`S_CRIT="#F87171"`。`C_ERR`、`C_ERR2`、`C_MISSION`、`SEQ_RAMP`、`MODE_COLORS`、`S_GOOD`、`S_SERIOUS` 不改。BoardCard 不畫框線（`border: 1px solid transparent; border-radius: 12px`）；`CardTitle` 13px、600、`MUTED`；`CardHeadline` 20px、700、`INK`；StatusChip 圓角 999px：warn 字 `S_WARN`、底 `#2A220C`，crit 字 `S_CRIT`、底 `#2A1414`，ok／out 字 `INK_2`、底 `INSET`。

- [ ] **Step 1：寫失敗的測試**

```python
def test_tokens_match_spec():
    assert (theme.PLANE, theme.CARD, theme.INSET, theme.NAV) == ("#0F172A", "#1B2336", "#141C2E", "#0B1120")
    assert (theme.ACCENT, theme.PRIMARY, theme.S_WARN, theme.C_EST) == ("#60A5FA", "#2563EB", "#FBBF24", "#FB923C")

def test_text_contrast_on_card_passes_aa():
    assert contrast(theme.MUTED, theme.CARD) >= 4.5 and contrast(theme.INK_2, theme.CARD) >= 4.5
    assert contrast(theme.S_WARN, "#2A220C") >= 4.5

def test_qss_has_shell_selectors():
    for sel in ("QPushButton#NavItem", "QFrame#BoardCard", "QLabel#CardHeadline", 'QLabel#StatusChip[level="warn"]', "QFrame#LogCard"):
        assert sel in theme.QSS
```

`contrast(a, b)` 寫在測試檔裡：WCAG 相對亮度比 `(L1+0.05)/(L2+0.05)`。

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_shell_ui.py -q -p no:cacheprovider`
Expected: FAIL（`theme` 沒有 `CARD`）

- [ ] **Step 3：改 `ui/theme.py`**

- [ ] **Step 4：跑測試確認通過，再跑 gui gate**

Run: `python -m pytest tests/test_shell_ui.py -q -p no:cacheprovider` 與 `python tests/tools/run_gate.py gui`
Expected: PASS。若 `test_timeline_ui` 的像素探針因新底色偏差而失敗，它們都以 `theme.*` 常數比對：只調整探針的容差，不改斷言對象。

- [ ] **Step 5：提交**

```bash
git add ui/theme.py tests/test_shell_ui.py
git commit -m "Switch app palette to slate tokens and add shell/board styles (改用石板藍配色)"
```

### Task 4: 導覽與 log 卡元件

**Files:**
- Create: `ui/shell.py`
- Test: `tests/test_shell_ui.py`

**Interfaces:**
- Produces（`ui/shell.py`）：
  - `NavEntry = tuple[str, str, str]`，內容是 `(key, label, icon_d)`，`icon_d` 是 16×16 viewBox 的 SVG path 字串（照 `mockups/App_PID.dc.html` 的 `NAV` 表）
  - `svg_icon(path_d: str, color: str, size: int = 16) -> QIcon`：組成 stroke SVG 後用 `QImage.fromData(..., "SVG")` 轉成圖示；沒有 SVG 外掛時回傳空的 `QIcon()`，不丟例外
  - `class NavRail(QWidget)`：objectName `NavColumn`
    - 建構：`__init__(groups: Sequence[tuple[str, Sequence[NavEntry]]], parent=None)`
    - 訊號：`pageRequested = pyqtSignal(str)`
    - 方法：`set_current(key) -> None`（只改選取狀態，不發訊號）、`current() -> str`、`button(key) -> QPushButton`、`keys() -> list[str]`
    - 按鈕：objectName `NavItem`，checkable，同一時間只有一個被選，`setFocusPolicy(Qt.FocusPolicy.NoFocus)`，高 40 px；群組標題是 objectName 為 `NavGroup` 的 QLabel
  - `class LogCard(QFrame)`：objectName `LogCard`
    - 訊號：`openRequested`、`simRequested`
    - 方法：`set_log(name: str, detail: str = "") -> None`、`set_window(text: str) -> None`
    - 屬性：`lbl_name`、`lbl_detail`、`lbl_window`、`btn_open`（「開啟 .bin…」）、`btn_sim`（「模擬資料」）；兩個按鈕都設 NoFocus
    - 空狀態：name 顯示「尚未載入」、detail 顯示「開啟 .bin 或用模擬資料」、window 顯示空字串

- [ ] **Step 1：寫失敗的測試（offscreen，module 級 `qapp` fixture，同 `tests/test_pid_pages_ui.py` 的寫法）**

```python
GROUPS = [("回放", [("map", "3D 地圖", "M2 4l4-1.5"), ("play", "軌跡播放", "M4 3l9 5-9 5z")]),
          ("飛控", [("pid", "PID 調參", "M2 11c2 0 2-6 4-6")])]

def test_nav_click_emits_and_checks(qapp):
    nav = NavRail(GROUPS); got = []
    nav.pageRequested.connect(got.append)
    nav.button("pid").click()
    assert got == ["pid"] and nav.current() == "pid"
    assert nav.button("pid").isChecked() and not nav.button("map").isChecked()

def test_set_current_is_silent(qapp):
    nav = NavRail(GROUPS); got = []
    nav.pageRequested.connect(got.append)
    nav.set_current("play")
    assert got == [] and nav.current() == "play"

def test_nav_groups_and_order(qapp):
    nav = NavRail(GROUPS)
    assert nav.keys() == ["map", "play", "pid"]
    assert [l.text() for l in nav.findChildren(QLabel, "NavGroup")] == ["回放", "飛控"]

def test_nav_buttons_do_not_take_focus(qapp):
    nav = NavRail(GROUPS)
    assert all(nav.button(k).focusPolicy() == Qt.FocusPolicy.NoFocus for k in nav.keys())

def test_svg_icon_renders(qapp):
    assert not svg_icon("M4 3l9 5-9 5z", "#CBD5E1").isNull()

def test_log_card_states(qapp):
    c = LogCard()
    assert (c.lbl_name.text(), c.lbl_window.text()) == ("尚未載入", "")
    c.set_log("00000124.BIN", "Hero · QuadPlane · 飛行 03:05"); c.set_window("12.0 – 184.5 s")
    assert c.lbl_name.text() == "00000124.BIN" and "12.0" in c.lbl_window.text()
    hits = []; c.openRequested.connect(lambda: hits.append("o")); c.simRequested.connect(lambda: hits.append("s"))
    c.btn_open.click(); c.btn_sim.click()
    assert hits == ["o", "s"]
```

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_shell_ui.py -q -p no:cacheprovider`
Expected: FAIL（`ui.shell` 不存在）

- [ ] **Step 3：實作 `ui/shell.py`**

選取互斥用 `QButtonGroup(exclusive=True)`；按鈕 `clicked` 時先 `set_current`，再 emit。

- [ ] **Step 4：跑測試確認通過**

Run: `python -m pytest tests/test_shell_ui.py -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 5：提交**

```bash
git add ui/shell.py tests/test_shell_ui.py
git commit -m "Add grouped navigation rail and log card widgets (左側導覽與 log 卡元件)"
```

### Task 5: 小工具板元件 WidgetBoard

**Files:**
- Create: `ui/board.py`
- Test: `tests/test_board_ui.py`

**Interfaces:**
- Produces（`ui/board.py`）：
  - 常數：`COLUMNS = 12`、`SPANS = (4, 6, 8, 12)`、`NARROW_PX = 900`、`SETTINGS = ("aesil_log_viewer", "aesil_log_viewer")`（必須等於 `ui.mavlog.SETTINGS`，由測試把關）、`LEVEL_GLYPH = {"ok": "✓", "warn": "▲", "crit": "✕", "out": "—"}`
  - `class BoardCard(QFrame)`：objectName `BoardCard`
    - 建構：`__init__(key: str, title: str, body: QWidget, *, span: int = 4, hidden: bool = False, parent=None)`
    - 屬性：`key`、`default_span`、`default_hidden`、`body`、`lbl_title`、`lbl_headline`、`chip`、`btn_left`、`btn_right`、`btn_width`、`btn_hide`
    - 方法：`set_headline(text: str) -> None`（空字串時藏起來）、`set_status(text: str, level: str = "none") -> None`（chip 文字 = `LEVEL_GLYPH[level] + " " + text`，同時設 Qt property `level`；空字串時藏起）、`set_edit(on: bool) -> None`（顯示或藏起四個編排按鈕）
    - 訊號：`moveRequested = pyqtSignal(int)`、`widthRequested = pyqtSignal()`、`hideRequested = pyqtSignal()`
    - 四個按鈕：objectName `CardTool`、32×32 px、`accessibleName` 依序為「往前移」「往後移」「換寬度」「收起」
  - `class WidgetBoard(QWidget)`
    - 建構：`__init__(page_key: str, *, settings: QSettings | None = None, parent=None)`；`settings` 是 None 時用 `QSettings(*SETTINGS)`
    - 訊號：`layoutChanged = pyqtSignal()`
    - 方法：
      - `add_card(card) -> BoardCard`
      - `restore() -> None`：讀 `board/<page_key>`
      - `set_edit(on) -> None`、`is_edit() -> bool`
      - `move(key, delta: int) -> None`：在「看得見的卡」之間換位
      - `cycle_width(key) -> None`：依序 4 → 6 → 8 → 12 → 4
      - `set_hidden(key, hidden: bool) -> None`
      - `reset() -> None`：回預設，並寫入設定
      - `visible_keys() -> list[str]`
      - `span(key) -> int`：實際使用的寬度，窄版一律 12
      - `state() -> dict`：內容 `{"v": 1, "order": [...], "span": {...}, "hidden": [...]}`
      - `card(key) -> BoardCard`
    - 子元件：`tray`（objectName `BoardTray`，只在編排模式顯示）、`tray_checks: dict[str, QCheckBox]`、`btn_reset`（「還原預設」）、`empty_hint`（QLabel）

排版：依可見順序逐張放進 `QGridLayout`。`col + span > 12` 時換行。外層包 `QScrollArea`（`widgetResizable=True`）。`resizeEvent` 寬度小於 `NARROW_PX` 時，每張卡都佔 12 格。任何變更都寫入 `settings.setValue(f"board/{page_key}", json.dumps(state()))`，並發出 `layoutChanged`。

`restore()` 讀到的值要容錯：
- JSON 壞掉或 `v != 1`：整個用預設。
- `order` 裡的未知 key：忽略。
- 預設有、`order` 裡沒有的卡：照預設順序插回它在預設中的前一張卡之後；預設隱藏的照樣隱藏。
- `span` 不在 `SPANS` 裡：用該卡的 `default_span`。

全部卡片都收起時，顯示 `empty_hint`，文字固定為「全部小工具都收起了。按「編排版面」把要看的勾回來。」

- [ ] **Step 1：寫失敗的測試**

測試檔開頭 `import ui.board as board_mod`。輔助函式和 fixture：
- `make_board(s) -> WidgetBoard`：
  - 建 `WidgetBoard("t", settings=s)`
  - 加入五張卡：`a`（span 4）、`b`（4）、`c`（4）、`d`（8）、`e`（4，`hidden=True`），內容都是 `QLabel`
  - `resize(1400, 900)`，再 `QApplication.processEvents()`
- `fixture board(qapp, tmp_path)`：
  - 設定檔 `s = QSettings(str(tmp_path / "b.ini"), QSettings.Format.IniFormat)`
  - 回傳 `(make_board(s), s)`

下面的 `qapp_process()` 就是 `QApplication.processEvents()`。

```python
def test_default_order_and_hidden(board):
    b, _ = board
    assert b.visible_keys() == ["a", "b", "c", "d"] and b.span("d") == 8

def test_move_swaps_among_visible(board):
    b, _ = board
    b.move("c", -1); assert b.visible_keys() == ["a", "c", "b", "d"]
    b.move("a", -1); assert b.visible_keys() == ["a", "c", "b", "d"]          # 第一張再往前不動

def test_cycle_width_wraps(board):
    b, _ = board
    for want in (6, 8, 12, 4): b.cycle_width("a"); assert b.span("a") == want

def test_hide_and_tray_restore(board):
    b, _ = board
    b.set_edit(True); b.set_hidden("b", True)
    assert "b" not in b.visible_keys() and not b.tray_checks["b"].isChecked()
    b.tray_checks["e"].setChecked(True)
    assert b.visible_keys()[-1] == "e"

def test_state_persists_across_instances(board, qapp):
    b, s = board
    b.move("d", -3); b.cycle_width("a")
    b2 = make_board(s)                     # 同一份 settings、同樣五張卡
    b2.restore()
    assert b2.visible_keys() == ["d", "a", "b", "c"] and b2.span("a") == 6

def test_restore_tolerates_stale_and_corrupt(board, qapp):
    _, s = board
    s.setValue("board/t", json.dumps({"v": 1, "order": ["zz", "c", "a"], "span": {"a": 5}, "hidden": []}))
    b = make_board(s); b.restore()
    assert b.visible_keys() == ["c", "a", "b", "d"] and b.span("a") == 4     # zz 忽略、b/d 依預設插回、5 不合法
    s.setValue("board/t", "{not json"); b3 = make_board(s); b3.restore()
    assert b3.visible_keys() == ["a", "b", "c", "d"]

def test_narrow_board_stacks_full_width(board):
    b, _ = board
    b.resize(800, 900); qapp_process()
    assert all(b.span(k) == 12 for k in b.visible_keys())

def test_all_hidden_shows_hint(board):
    b, _ = board
    for k in b.visible_keys(): b.set_hidden(k, True)
    assert b.empty_hint.isVisibleTo(b) and "編排版面" in b.empty_hint.text()

def test_card_status_chip_has_glyph_and_level(qapp):
    c = BoardCard("x", "ROLL RATE PID", QLabel("body"))
    c.set_status("反應偏慢", "warn")
    assert c.chip.text() == "▲ 反應偏慢" and c.chip.property("level") == "warn"
    c.set_headline(""); assert not c.lbl_headline.isVisibleTo(c)

def test_edit_buttons_only_in_edit_mode(board):
    b, _ = board
    assert not b.card("a").btn_hide.isVisibleTo(b.card("a"))
    b.set_edit(True)
    assert b.card("a").btn_hide.isVisibleTo(b.card("a")) and b.tray.isVisibleTo(b)
    b.card("a").btn_hide.click(); assert "a" not in b.visible_keys()

def test_settings_name_matches_app():
    from ui import mavlog
    assert board_mod.SETTINGS == mavlog.SETTINGS
```

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_board_ui.py -q -p no:cacheprovider`
Expected: FAIL（`ui.board` 不存在）

- [ ] **Step 3：實作 `ui/board.py`**

- [ ] **Step 4：跑測試確認通過**

Run: `python -m pytest tests/test_board_ui.py -q -p no:cacheprovider`
Expected: PASS

- [ ] **Step 5：提交**

```bash
git add ui/board.py tests/test_board_ui.py
git commit -m "Add adjustable widget board with persisted layout (可調小工具板元件)"
```

### Task 6: 主視窗換成導覽外殼

**Files:**
- Modify: `ui/main_window.py`：`_build_ui`、`_build_left`、`_build_view_menu`、`_on_tab_changed`，以及設定 `lbl_file` 與分析區間的地方
- Modify: `tests/test_gui.py`：第 65–71 行的分頁斷言、第 496 行的 `w.side`
- Modify: `tests/tools/run_gate.py`：`test_gui` 的 checks 數；新增 suite `shell_pytest`
- Test: `tests/test_gui.py`

**Interfaces:**
- Consumes：Task 4 的 `NavRail`、`LogCard`、`svg_icon`
- Produces（給計畫 2 起使用）：
  - `MainWindow.nav: NavRail`
  - `MainWindow.log_card: LogCard`
  - `MainWindow.NAV`：類別常數，內容是 `[(群組, [(key, 屬性名, 標籤, icon_d), ...]), ...]`
  - `MainWindow.show_page(key: str) -> None`
  - `MainWindow.page_key(w: QWidget) -> str | None`

導覽表：key → 屬性 → 標籤

| 群組 | 項目 |
|---|---|
| 回放 | `map`→`p_map` 3D 地圖、`overview`→`p_overview` 資料總覽、`play`→`p_play` 軌跡播放 |
| 飛控 | `pid`→`p_pid` PID 調參、`crash`→`p_crash` 失事分析 |
| VIO 精度 | `ate`→`_ate_page` ATE 設定、`top`→`p_top` 平面軌跡、`heat`→`p_heat` 誤差熱點、`p3d`→`p_3d` 3D 軌跡、`err`→`p_err` 誤差時序、`axis`→`p_axis` 軸向誤差、`dist`→`p_dist` 誤差分佈、`stats`→`_stats_page` 統計表、`ekf`→`p_ekf` EKF 來源 |
| 感測器 | `flow`→`p_flow` 光流校準 |
| 資料 | `fields`→`browser` 欄位瀏覽、`params`→`params` 參數、`msgs`→`messages` 訊息、`report`→`txt_report` 報告 |

（VIO 的 7 項在計畫 3 合併成「誤差分析」；`ate` 是臨時項，計畫 3 拿掉。）

外殼的改法：
- `self.side` 拿掉。`_ate_page`、`browser`、`params`、`messages` 照上表的標籤，依序 `addTab` 到 `self.tabs` 的最後面，分頁數變成 19。
- 統計表那頁存成 `self._stats_page`。
- `self.tabs.tabBar().hide()`。
- 中央版面改成：左邊是導覽欄（`log_card` 在上、`nav` 在下，固定寬 240 px），右邊是原本的 `_build_right()` 外框。
- `nav.pageRequested` 接到 `show_page`。`tabs.currentChanged` 接到 `nav.set_current(page_key(w))`，程式碼切分頁時導覽要跟著變。
- `log_card.openRequested` 接 `on_open`；`simRequested` 接 `on_load_sim`。
- 每處更新 `lbl_file` 的地方，都同時呼叫 `log_card.set_log(...)`。
- 分析區間同步時，呼叫 `log_card.set_window(f"{t0:.1f} – {t1:.1f} s")`，時間相對 `t_base`。
- 「檢視」選單的四個「切到…」改成呼叫 `show_page(key)`。

- [ ] **Step 1：改 `tests/test_gui.py` 的斷言（先讓它失敗）**

```python
check("分頁數 = 19(VIO 尚未合併;含 ATE 設定、欄位、參數、訊息)", w.tabs.count() == 19, f"(實得 {w.tabs.count()})")
check("分頁列藏起來", not w.tabs.tabBar().isVisible())
check("第一個分頁是 3D 地圖、第二個是 PID 調參", w.tabs.tabText(0) == "3D 地圖" and w.tabs.tabText(1) == "PID 調參")
check("導覽群組", [l.text() for l in w.nav.findChildren(QLabel, "NavGroup")] == ["回放", "飛控", "VIO 精度", "感測器", "資料"])
check("沒有左側舊分頁", not hasattr(w, "side"))
w.nav.button("pid").click(); _pump(50)
check("點導覽切到 PID", w.tabs.currentWidget() is w.p_pid and w.nav.current() == "pid")
w.tabs.setCurrentWidget(w.p_top); _pump(50)
check("程式切分頁時導覽跟著變", w.nav.current() == "top")
check("log 卡空狀態", w.log_card.lbl_name.text() == "尚未載入")
```

載入 .bin 之後加上：

```python
check("log 卡顯示檔名", w.log_card.lbl_name.text() == "gui_sim.bin")
check("log 卡顯示分析區間", "s" in w.log_card.lbl_window.text())
```

第 496 行改成 `w.show_page("ate")`。

- [ ] **Step 2：跑測試確認失敗**

Run: `python tests/test_gui.py`
Expected: 新加的檢查 FAIL

- [ ] **Step 3：照上面的說明改 `ui/main_window.py`**

- [ ] **Step 4：跑測試確認通過，更新 gate 數量**

Run: `python tests/test_gui.py`
Expected: 全部 `[OK]`。把最後印出的檢查總數，寫回 `run_gate.py` 裡 `test_gui` 的 `checks`。

在 `run_gate.py` 的 `suites()` 新增下面這項，並把 `"shell_pytest"` 放進 `GATES["gui"]`：

```python
"shell_pytest": {"kind": "pytest", "argv": ["-m", "pytest", "tests/test_shell_ui.py", "tests/test_board_ui.py", "-p", "no:cacheprovider", "-q"]},
```

- [ ] **Step 5：跑 gate**

Run: `python tests/tools/run_gate.py gui` 和 `python tests/tools/run_gate.py fast`
Expected: 兩者 PASS

- [ ] **Step 6：開 app 實際看一次**

用 `run` skill 或 `python main.py` 啟動，載入 `output/00000124.BIN`，然後：
- 截圖確認：左側導覽、log 卡、隱藏的分頁列。
- 點每個導覽項都能切頁。
- 空白鍵能播放。
- 「3D 地圖」頁跟以前一樣。

截圖交給使用者。

- [ ] **Step 7：提交**

```bash
git add ui/main_window.py tests/test_gui.py tests/tools/run_gate.py
git commit -m "Replace tab strip and side tabs with grouped navigation shell (左側分組導覽外殼)"
```
