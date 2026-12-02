# 改版計畫 2：PID 調參頁改成小工具板 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** PID 分頁的預設頁換成「看板」：Roll / Pitch / Yaw Rate PID、油門 / 高度 PID、追蹤圖、馬達出力、調參順序、濾波，各是一張可移動、換寬、收起的卡片，用白話寫「現在 → 建議」。原本 11 個內層頁全部保留，收進「頁面 ▾」選單。

**Architecture:** 拆成三層：
- `ui/pid/board_model.py`：純函式，把引擎 A 的 `TuningReport`、`ProposalGate`、整份 PARM（`ld.index.param_values()`）與 balance 證據轉成凍結的卡片模型。不含 Qt，所有判斷都在這裡測。
- `ui/pid/pages/board.py`：`BoardPage`，用計畫 1 的 `WidgetBoard` 把模型畫出來。追蹤圖是 matplotlib，目標實線、實際虛線，線尾直接標名稱，滑鼠可讀數。
- `PidPanel`：把看板設為第 0 頁與預設頁，藏起內層分頁列，在 header 加「頁面 ▾」選單；在既有的草案刷新點與 balance 完成點刷新看板。

**Tech Stack:** Python 3.14、PyQt6、matplotlib（沿用 `ui.plots.PlotWidget`）、pytest（offscreen，PID 測試守門 `tests/pid_guard.py`）

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（目標 3、4、5；草稿 `docs/superpowers/specs/mockups/App_PID.dc.html`）

## Global Constraints

- 不改 core/、pid_advisor/ 的計算與判定。看板只讀 `TuningReport`、`ProposalGate`、PARM 值與 balance 產物。
- **D6 草案隱藏**：`gate.show_values` 為 False 時，看板上不得出現任何建議值、變動百分比、建議原因，也不得標記哪個參數有建議（每一格建議欄都寫「—」）。現在值是事實，照常顯示。
- 不用綠色、不寫「正常」或「良好」：沒有旗標寫「未見旗標」，沒有建議寫「沒有建議」。
- 狀態 = 符號 + 文字（`ui.board.LEVEL_GLYPH`）；只用 level `none` / `warn` / `crit`。`ok` 不用，以免 ✓ 被讀成「健康」。
- 白話詞（固定）：P 反應力、I 補偏差、D 抑制晃動、FF 預先推。tooltip 依序為「打桿後多快跟上。太大會抖，太小會鈍」「長時間偏一邊時慢慢拉回」「抑制衝過頭和晃動。太大馬達會燙」「依打桿量直接先推一把」。
- 數值格式一律用 `ui.tuning.fmt_param`（與調參頁相同）。
- 時間：所有陣列與 `t_base` 都是絕對 log 秒，顯示時才減 `t_base`。
- 新的 `tests/test_pid_*.py` 開頭要匯入 `tests.pid_guard` 的 `block_hardware, block_hardware_module` 與 `tests.pid_audit` 的 `audit_guard, audit_module`（同 `tests/test_pid_tab_ui.py` 第 47–48 行）。
- 直接跑 pytest 時設 `OPENBLAS_CORETYPE=Haswell QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1`。
- commit 格式同計畫 1。

## Review Focus

1. **QuadPlane 還沒勾選確認**：看板上任何地方都不能出現建議值或「哪一格有建議」。→ Task 1 `test_draft_gate_hides_every_suggestion`；Task 3 `test_board_hides_values_until_acknowledged`
2. **沒有引擎 A 報告，或範圍內沒有飛行（地面 log）**：看板顯示佔位與原因，分頁狀態是「不適用」，不是一片空白卡片。→ Task 2 `test_board_placeholders`；Task 3 `test_board_na_for_ground_report`
3. **報告缺某一軸（例如沒有 yaw）**：那張卡寫「這一軸沒有可分析的資料」，其他卡照常，不當機。→ Task 1 `test_missing_axis_card`
4. **balance 不適用、失敗或幾何未查證**：馬達卡寫原因，其他卡不受影響。→ Task 1 `test_motors_card_none_and_values`；Task 2 `test_motors_card_placeholder`
5. **看板顯示中換 log**：舊 log 的數字立刻消失，不殘留。→ Task 3 `test_board_clears_on_new_log`

---

### Task 1: 看板模型 `ui/pid/board_model.py`

**Files:**
- Create: `ui/pid/board_model.py`
- Test: `tests/test_pid_board_model.py`

**Interfaces:**
- Consumes：
  - `core.tuning_model`：`TuningReport`、`Suggestion`、`Finding`、`AxisAnalysis`、`SEV_*`、`DIR_*`
  - `core.pid_types.ProposalGate`：欄位 `show_values`、`requires_ack`、`draft`、`reason`
  - `ui.tuning.fmt_param`
  - `ui.pid.pages.motors`：`default_window_index`、`motor_basis`
- Produces：
  - 常數：
    - `AXES = ("roll", "pitch", "yaw")`
    - `TERMS = (("P", "反應力", tip), ("I", "補偏差", tip), ("D", "抑制晃動", tip), ("FF", "預先推", tip))`
    - `NO_FLAG = "未見旗標"`
    - `NO_SUGGESTION = "沒有建議"`
    - `HIDDEN_HEADLINE = "建議值要勾選「我了解這是未查證草案」才顯示"`
  - 凍結 dataclass：
    - `Row(label: str, param: str, current: str, suggested: str, changed: bool, tip: str = "")`
    - `Card(key: str, title: str, level: str, status: str, headline: str, line: str, rows: tuple[Row, ...] = (), bars: tuple[tuple[str, float, float], ...] = (), unit: str = "")`
    - `Step(n: int, title: str, state: str)`，`state` 是 `"now"` 或 `"next"`
    - `Track(axis: str, t: np.ndarray, des: np.ndarray, act: np.ndarray, lag_ms: float | None, rms_err: float | None, overshoot_pct: float | None)`
  - 函式：
    - `rate_card(report, axis: str, gate, params: Mapping[str, float] | None = None) -> Card`
    - `throttle_card(report, gate, params=None) -> Card`
    - `filter_card(report, gate, params=None) -> Card`
    - `steps(report) -> tuple[Step, ...]`
    - `motors_card(balance: dict | None) -> Card | None`
    - `track_series(report, axis: str, max_points: int = 1500) -> Track | None`

規則（實作照這裡；名稱與字串照抄）：
- **參數名**：
  - `pre = report.param_prefix`（`"ATC_"` 或 `"Q_A_"`）。Rate：`pre + "RAT_" + {"roll": "RLL", "pitch": "PIT", "yaw": "YAW"}[axis] + "_" + term`。
  - QuadPlane（`pre == "Q_A_"`）的馬達前綴 `mp = "Q_M_"`、位置前綴 `pp = "Q_P_"`；其他機型 `mp = "MOT_"`、`pp = "PSC_"`。
- **現在值**：先查 `report.params`，再查 `params`（整份 PARM）；都沒有寫「—」。
- **建議**：
  - 來源是 `{s.param: s for s in report.suggestions() if s.direction in (DIR_UP, DIR_DOWN, DIR_SET) and s.proposed is not None}`。
  - `gate.show_values` 為 True：有建議的列 `suggested = "→ " + fmt_param(proposed)`、`changed = True`；其餘列 `suggested = "維持"`。
  - `gate.show_values` 為 False：每一列都是 `"—"`、`changed = False`。
- **狀態**（`report.axes[axis].verdict`，或該卡相關 findings 最嚴重的那個）：
  - `SEV_OK` → (`none`, `NO_FLAG`)
  - `SEV_INFO` → (`none`, "可改善")
  - `SEV_WARN` → (`warn`, "建議調整")
  - `SEV_BAD` → (`crit`, "需要處理")
- **Rate 卡**：
  - title：`"Roll Rate PID"` / `"Pitch Rate PID"` / `"Yaw Rate PID"`；四列照 `TERMS`。
  - headline：
    - `not show_values and gate.requires_ack` → `HIDDEN_HEADLINE`
    - `not show_values and not requires_ack` → `gate.reason`
    - 有建議的列 → 最多兩列，寫成 `"{term} {current} → {proposed}"`，兩項之間用「、」分隔
    - 都沒有 → `NO_SUGGESTION`
  - line：先找該軸第一個 finding 的 `title`；沒有就用指標拼成 `"延遲 {lag_ms:.0f} ms、追蹤誤差 {rms_err:.1f} °/s"`（缺的項省略）；都沒有就空字串。
  - 報告沒有這一軸：level `none`、status「沒有資料」、headline「這一軸沒有可分析的資料」，各列建議欄「—」。
- **油門卡**（key `thr`，title「油門 / 高度 PID」）：
  - 列：懸停油門 `mp+THST_HOVER`、油門 P（垂直加速度）`pp+ACCZ_P`、油門 I `pp+ACCZ_I`、油門 D `pp+ACCZ_D`、爬升速度 P `pp+VELZ_P`、高度 P `pp+POSZ_P`、推力曲線 `mp+THST_EXPO`。
  - 相關 findings 的 code 是 `hover_high`、`hover_low`、`hover_param`。
  - headline：有 `metrics["hover_thr"]` 就寫 `"懸停實際用到 {hover_thr*100:.0f}% 油門"`；沒有就寫「懸停油門未旗標」。
  - line：第一個相關 finding 的 title。
- **濾波卡**（key `filter`，title「濾波」）：
  - 列：陀螺儀濾波 `INS_GYRO_FILTER`、D 項濾波 `pre+RAT_RLL_FLTD`、目標濾波 `pre+RAT_RLL_FLTT`、陷波濾波 `INS_HNTCH_ENABLE`。陷波列的現在值寫「開」（值 ≥ 1）或「關」。
  - 相關 findings：code 為 `vibration` 或 `gyro_noise`，或任一建議參數以 `INS_` 開頭。
  - headline：show_values 時有 `INS_` 建議 → 第一項 `"{param} → {proposed}"`；否則同 Rate 卡的規則。
- **調參順序**：五步依序為「推力 / 懸停油門」「濾波 / 振動」「Rate PID」「姿態角」「定點 / 位置控制」。
  - 一個 finding 屬於某一步的條件：它任一建議的參數符合，或 code 符合。
    - 推力：參數含 `THST_` 或 `HOVER`，或 code ∈ {thrust_loss, motor_saturation, motor_sat_low}。
    - 濾波：參數以 `INS_` 開頭，或 code ∈ {vibration, gyro_noise}。
    - Rate：參數以 `pre+"RAT_"` 開頭。
    - 姿態角：參數以 `pre+"ANG_"` 或 `pre+"ACCEL_"` 開頭，或等於 `pre+"INPUT_TC"`。
    - 定點：永遠沒有 finding。
  - 「now」= 第一個含 WARN／BAD finding 的步驟；沒有就取第一個含 INFO 的步驟；都沒有就全部是 `next`。
- **馬達卡**：`balance` 是 None，或沒有 `windows` → 回傳 None。否則：
  - 視窗 `i = default_window_index(windows)`，`motors = {int(k): v for k, v in windows[i]["motors"].items()}`。
  - `unit, basis = motor_basis(motors, sorted(motors))`。
  - `bars = ((f"M{m}", basis[m], basis[m] - mean), …)`，`mean` 是 basis 的平均。
  - headline：取偏差絕對值最大的那顆，寫 `"M{m} 比平均{高|低} {abs(dev):.1f} {unit}"`。
  - line 固定：「只量出力差，不判原因：先查重心、機構與馬達」。
  - level `none`、status「已量測」。
- **追蹤序列**：
  - 報告沒有這一軸，或 `len(ax.t) == 0` → None。
  - `stride = max(1, len(ax.t) // max_points)`，`t`、`des`、`act` 各取 `[::stride]`；保留 NaN，讓斷開的飛行段在圖上照樣斷開。
  - 指標取自 `ax.metrics` 的 `lag_ms`、`rms_err`、`overshoot_pct`。

- [ ] **Step 1：寫失敗的測試**

用 `core.tuning_model` 直接組報告，不跑引擎。輔助函式 `rep(prefix="ATC_", axes=..., findings=..., params=...)`：
- 建立 `TuningReport(0.0, 10.0, 10.0, "copter", "quad X", prefix, {}, axes, findings, params)`。
- 軸用 `AxisAnalysis(axis, "rate", 400.0, t, des, act, metrics={...}, verdict=...)`。

閘門用 `core.pid_types.ProposalGate`：
- `OPEN = ProposalGate(True, True, "", "")`
- `DRAFT = ProposalGate(False, False, "草案（啟發式，未經證據驗證）", "要勾選", draft=True, requires_ack=True)`
- `NONE = ProposalGate(False, False, "不提供", "這個機型不提供調參建議")`

```python
def test_rate_card_rows_current_and_suggestion():
    r = rep(params={"ATC_RAT_RLL_P": 0.27, "ATC_RAT_RLL_I": 0.27, "ATC_RAT_RLL_D": 0.004, "ATC_RAT_RLL_FF": 0.0},
            findings=[Finding("rate_soft", SEV_WARN, "roll", "Roll 反應偏慢", "", [Suggestion("ATC_RAT_RLL_P", DIR_UP, "", 0.27, 0.3)])])
    c = rate_card(r, "roll", OPEN)
    assert c.title == "Roll Rate PID" and [x.label for x in c.rows] == ["P 反應力", "I 補偏差", "D 抑制晃動", "FF 預先推"]
    assert (c.rows[0].current, c.rows[0].suggested, c.rows[0].changed) == ("0.27", "→ 0.3", True)
    assert c.rows[1].suggested == "維持" and c.headline == "P 0.27 → 0.3" and (c.level, c.status) == ("warn", "建議調整")
    assert c.line == "Roll 反應偏慢"

def test_draft_gate_hides_every_suggestion():
    r = rep(prefix="Q_A_", params={"Q_A_RAT_RLL_P": 0.27}, findings=[Finding("x", SEV_WARN, "roll", "t", "", [Suggestion("Q_A_RAT_RLL_P", DIR_UP, "因為", 0.27, 0.3, 11.0)])])
    cards = [rate_card(r, a, DRAFT) for a in AXES] + [throttle_card(r, DRAFT), filter_card(r, DRAFT)]
    text = repr(cards)
    assert "0.3" not in text and "11" not in text and "因為" not in text and "→" not in text
    assert all(x.suggested == "—" and not x.changed for c in cards for x in c.rows)
    assert cards[0].headline == HIDDEN_HEADLINE and cards[0].rows[0].current == "0.27"           # 現在值是事實,照常顯示
    assert rate_card(r, "roll", NONE).headline == "這個機型不提供調參建議"

def test_no_flag_wording_and_levels():
    c = rate_card(rep(), "pitch", OPEN)
    assert (c.level, c.status, c.headline) == ("none", "未見旗標", "沒有建議")
    assert "正常" not in repr(c) and "良好" not in repr(c)

def test_missing_axis_card():
    c = rate_card(rep(axes_only=("roll",)), "yaw", OPEN)
    assert (c.status, c.headline) == ("沒有資料", "這一軸沒有可分析的資料") and all(x.suggested == "—" for x in c.rows)
    assert track_series(rep(axes_only=("roll",)), "yaw") is None

def test_throttle_card_names_by_vehicle_and_hover():
    qp = rep(prefix="Q_A_", findings=[Finding("hover_param", SEV_INFO, None, "Q_M_THST_HOVER 與實際懸停油門不符", "",
             [Suggestion("Q_M_THST_HOVER", DIR_SET, "", 0.35, 0.41)], metrics={"hover_thr": 0.41})])
    c = throttle_card(qp, OPEN, {"Q_M_THST_HOVER": 0.35, "Q_P_ACCZ_P": 0.3, "Q_P_ACCZ_I": 0.6})
    assert [x.param for x in c.rows] == ["Q_M_THST_HOVER", "Q_P_ACCZ_P", "Q_P_ACCZ_I", "Q_P_ACCZ_D", "Q_P_VELZ_P", "Q_P_POSZ_P", "Q_M_THST_EXPO"]
    assert c.rows[0].suggested == "→ 0.41" and c.rows[1].current == "0.3" and c.rows[3].current == "—"
    assert c.headline == "懸停實際用到 41% 油門" and c.line.startswith("Q_M_THST_HOVER")
    assert [x.param for x in throttle_card(rep(), OPEN).rows][:2] == ["MOT_THST_HOVER", "PSC_ACCZ_P"]
    assert throttle_card(rep(), OPEN).headline == "懸停油門未旗標"

def test_filter_card_notch_on_off():
    c = filter_card(rep(params={"INS_GYRO_FILTER": 30, "INS_HNTCH_ENABLE": 0}), OPEN)
    assert [x.current for x in c.rows][0] == "30" and c.rows[3].current == "關"

def test_steps_pick_first_warning_group():
    r = rep(findings=[Finding("rate_soft", SEV_INFO, "roll", "t", "", [Suggestion("ATC_RAT_RLL_P", DIR_UP, "", 0.2, 0.25)]),
                      Finding("vibration", SEV_WARN, None, "振動", "", [])])
    s = steps(r)
    assert [x.title for x in s] == ["推力 / 懸停油門", "濾波 / 振動", "Rate PID", "姿態角", "定點 / 位置控制"]
    assert [x.state for x in s] == ["next", "now", "next", "next", "next"]
    assert all(x.state == "next" for x in steps(rep()))

def test_motors_card_none_and_values():
    assert motors_card(None) is None and motors_card({"windows": []}) is None
    bal = {"windows": [{"label": "steady_hover", "duration_s": 5.0, "motors": {"1": {"mean_us": 1550, "min_us": 1500, "max_us": 1600, "mean_frac": 0.55},
                                                                             "2": {"mean_us": 1470, "min_us": 1400, "max_us": 1500, "mean_frac": 0.47}}}]}
    c = motors_card(bal)
    assert c.unit == "%" and [b[0] for b in c.bars] == ["M1", "M2"] and abs(c.bars[0][2] - 4.0) < 1e-9
    assert c.headline == "M1 比平均高 4.0 %" and "不判原因" in c.line and c.level == "none"

def test_track_series_decimates_and_keeps_gaps():
    t = np.arange(10000) * 0.0025
    des = np.sin(t)
    des[5000] = np.nan
    tr = track_series(rep(axes_t=t, axes_des=des), "roll", max_points=1000)
    assert len(tr.t) <= 1000 + 1 and np.isnan(tr.des).any() and tr.lag_ms == 40.0
```

（`rep()` 的預設軸 `roll`、`pitch`、`yaw` 都有 `metrics={"lag_ms": 40.0, "rms_err": 6.2}` 與 `verdict=SEV_OK`。`axes_only` 只建列出的軸；`axes_t` / `axes_des` 換掉 roll 的陣列。）

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_pid_board_model.py -q -p no:cacheprovider`
Expected: FAIL（`ui.pid.board_model` 不存在）

- [ ] **Step 3：照上面的規則實作 `ui/pid/board_model.py`**

- [ ] **Step 4：跑測試確認通過**

Run: 同 Step 2
Expected: PASS

- [ ] **Step 5：提交**

```bash
git add ui/pid/board_model.py tests/test_pid_board_model.py
git commit -m "Add PID board view model from engine A report (PID 看板模型)"
```

### Task 2: 看板頁 `ui/pid/pages/board.py`

**Files:**
- Create: `ui/pid/pages/board.py`
- Test: `tests/test_pid_board_ui.py`（offscreen pytest，含 PID 守門匯入）

**Interfaces:**
- Consumes：Task 1 全部；`ui.board.WidgetBoard`、`BoardCard`；`ui.plots.PlotWidget`；`ui.theme`
- Produces：
  - `class TrackChart(PlotWidget)`：
    - `show_track(track: Track | None, t_base: float) -> None`
    - `readout(x_rel: float) -> str`：回傳 `"{x:.2f} s  目標 {d:.0f} °/s  實際 {a:.0f} °/s"`，取最接近的取樣；沒有資料時回空字串
    - 屬性 `line_target`（實線、`theme.C_REF`）、`line_actual`（`linestyle="--"`、`theme.C_EST`）
    - 線尾用 `ax.annotate` 標「目標」「實際」；滑鼠移動時用 `readout` 更新一個文字框與一條垂直線
  - `class BoardPage(QWidget)`：
    - 頁面契約：`shown` 訊號；`state`、`state_tip`、`placeholder_text`；`clear(text="")`、`show_pending(text="分析中…")`、`show_na(note)`、`show_failure(msg)`；`set_time(t)`（空操作）；`export_png(path) -> bool`（`grab().save`）；`texts() -> list[str]`
    - 訊號 `ackChanged = pyqtSignal(bool)`
    - 方法：
      - `set_data(report, gate, params: Mapping[str, float] | None, t_base: float) -> None`
      - `set_balance(balance: dict | None, note: str = "") -> None`
    - 屬性：
      - `board: WidgetBoard`，`page_key` 為 `"pid"`
      - `cards: dict[str, BoardCard]`，key 依序 `roll`、`pitch`、`yaw`、`track`、`thr`、`motors`、`steps`、`filter`；預設寬度 4、4、4、8、4、4、4、4
      - `btn_edit`（checkable「編排版面」，切 `board.set_edit`）
      - `chk_ack`（`ACK_TEXT` 同參數頁；只在 `gate.requires_ack` 時顯示，勾選時發出 `ackChanged`）
      - `chart: TrackChart`、`axis_buttons: dict[str, QPushButton]`
    - 建構子參數 `settings: QSettings | None = None`，原樣交給 `WidgetBoard`

畫面：
- 頂端一列：`btn_edit`、`chk_ack`，一行範圍文字（`"範圍 {t0-t_base:.1f} – {t1-t_base:.1f} s"`）。
- 下面是 `QStackedWidget`：第 0 頁佔位 QLabel，第 1 頁 `board`。
- 每張卡用 `BoardCard.set_status(card.status, card.level)`、`set_headline(card.headline)`。
- Rate、油門、濾波卡的內容是一個表格：四欄「項目 / 現在 / 建議」+ 一行 `line`。建議欄有 `changed` 時字色 `S_WARN`、粗體；參數名放每列 tooltip（格式 `"{param}：{tip}"`）。
- 追蹤卡：三個軸按鈕，加 `chart`，下面三個數字磚「慢了 / 平均誤差 / 衝過頭」，值為「—」或 `"{lag:.0f} ms"`、`"{rms:.1f} °/s"`、`"{os:.0f} %"`。
- 馬達卡：每顆一列：標籤、QProgressBar 長條、數值。佔位時顯示 `note` 或「等馬達分析…」。
- 調參順序卡：五列；`now` 那列底色 `#2A220C`、字 `S_WARN`、右側寫「現在」。

狀態：
- `set_data(None, …)` → `clear()`。
- `report.flight_s <= 0` 或 `not report.axes` → `show_na("範圍內沒有可分析的飛行資料")`。
- 否則 `state` 取各卡 level 最嚴重的：crit → `STATUS_BAD`，warn → `STATUS_WARN`，其餘 → `STATUS_DONE`；`state_tip` 是那張卡的 status。草案時（`gate.draft`）`state` 至少是 `STATUS_WARN`，tip 為「草案（啟發式，未經證據驗證）」。

- [ ] **Step 1：寫失敗的測試**

```python
def test_board_cards_and_default_layout(qapp, tmp_path):
    p = make_page(tmp_path)          # BoardPage(settings=暫存 ini),resize(1400, 1000)
    assert list(p.cards) == ["roll", "pitch", "yaw", "track", "thr", "motors", "steps", "filter"]
    assert [p.board.span(k) for k in p.cards] == [4, 4, 4, 8, 4, 4, 4, 4]

def test_board_shows_model_text(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, {"ATC_RAT_RLL_P": 0.27}, 0.0)
    t = "\n".join(p.texts())
    assert "Roll Rate PID" in t and "P 反應力" in t and "→ 0.3" in t and "建議調整" in t and "正常" not in t
    assert p.cards["roll"].chip.text() == "▲ 建議調整" and p.state == STATUS_WARN

def test_board_placeholders(qapp, tmp_path):
    p = make_page(tmp_path)
    p.clear()
    assert p.placeholder_text and p.state is None
    p.set_data(sample_report(flight_s=0.0), OPEN, None, 0.0)
    assert p.state == STATUS_NA and "飛行" in p.placeholder_text

def test_ack_checkbox_only_for_draft_and_emits(qapp, tmp_path):
    p = make_page(tmp_path)
    got = []
    p.ackChanged.connect(got.append)
    p.set_data(sample_report(prefix="Q_A_"), DRAFT, None, 0.0)
    assert p.chk_ack.isVisibleTo(p)
    p.chk_ack.setChecked(True)
    assert got == [True]
    p.set_data(sample_report(), OPEN, None, 0.0)
    assert not p.chk_ack.isVisibleTo(p)

def test_track_chart_styles_and_readout(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 100.0)                         # t_base = 100:顯示用相對秒
    c = p.chart
    assert c.line_target.get_linestyle() == "-" and c.line_actual.get_linestyle() == "--"
    assert c.readout(0.5).startswith("0.50 s") and "目標" in c.readout(0.5) and "實際" in c.readout(0.5)
    p.axis_buttons["pitch"].click()
    assert p.chart.axis == "pitch"

def test_motors_card_placeholder(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    p.set_balance(None, "這個機型不適用")
    assert "不適用" in "\n".join(p.texts())
    p.set_balance(sample_balance())
    assert "M1 比平均高" in "\n".join(p.texts())

def test_edit_toggle_drives_board(qapp, tmp_path):
    p = make_page(tmp_path)
    p.btn_edit.click()
    assert p.board.is_edit() and p.board.tray.isVisibleTo(p)

def test_export_png(qapp, tmp_path):
    p = make_page(tmp_path)
    p.set_data(sample_report(), OPEN, None, 0.0)
    assert p.export_png(str(tmp_path / "b.png")) and (tmp_path / "b.png").stat().st_size > 1000
```

`sample_report` 和 `sample_balance` 用 Task 1 測試同一套組法（放在測試檔內）。`sample_report()` 的 roll 有一條 WARN finding，建議 `ATC_RAT_RLL_P` 0.27 → 0.3；`t` 是 0–2 s、每 0.0025 s 一點。

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_pid_board_ui.py -q -p no:cacheprovider`
Expected: FAIL（`ui.pid.pages.board` 不存在）

- [ ] **Step 3：實作 `ui/pid/pages/board.py`**

- [ ] **Step 4：跑測試確認通過，並跑 PID 守門測試**

Run: 同 Step 2，以及 `python -m pytest tests/test_pid_offline_guard.py tests/test_pid_integration.py -q -p no:cacheprovider`
Expected: PASS（新檔不得有 `print`，也不得有網路、行程或瀏覽器入口；守門掃描 `ui/pid` 全部檔案）

- [ ] **Step 5：提交**

```bash
git add ui/pid/pages/board.py tests/test_pid_board_ui.py
git commit -m "Add PID board page with rate, throttle, tracking, motor, step and filter cards (PID 看板頁)"
```

### Task 3: PidPanel 換成看板為預設頁

**Files:**
- Modify: `ui/pid/panel.py`：`__init__` 的 `_pages`、預設頁、`_chain_kinds`、glyph、`set_logdata`、`set_acknowledged`、`_refresh_draft`、`_on_ev_done`、`_on_ev_failed`、`_status_pages`、`_on_inner_tab`，以及第 443 行回到預設頁的地方
- Modify: `ui/pid/header.py`：新增 `btn_pages`
- Modify（改斷言，意義不變）：
  - `tests/test_pid_tab_ui.py:432`：內層頁 11 → 12，預設頁改為 `page_board`
  - `tests/test_pid_pages_ui.py:836-837`：頁名清單最前面加「看板」，預設頁改為 `page_board`
  - `tests/test_pid_card.py:727, 914, 987`：需要摘要頁顯示的測試，先 `p.tabs.setCurrentWidget(p.page_summary)`；第 987 行「回到預設頁」改成斷言 `page_board`
  - 執行時遇到的其他「預設頁是摘要」斷言，同樣改法
- Test: `tests/test_pid_board_ui.py`（加整合測試）

**Interfaces:**
- Consumes：Task 2 的 `BoardPage`
- Produces：
  - `PidPanel.page_board: BoardPage`
  - `PidHeader.btn_pages: QToolButton`：InstantPopup，選單裡是每一頁，文字為 `"{頁名} {狀態符號}"`
  - `PidPanel._refresh_board() -> None`

接線：
- `self.page_board = BoardPage()` 排進 `_pages` 第 0 個，名稱「看板」。
- `self.tabs.tabBar().hide()`；預設頁 `self.tabs.setCurrentWidget(self.page_board)`；第 443 行模擬資料回預設頁時也改回 `page_board`。
- `_chain_kinds[self.page_board] = EVIDENCE_KINDS`；`page_board.shown` 接到 `_ensure_evidence`。
- `page_board.ackChanged` 接到 `self.set_acknowledged`。
- `_status_pages()` 排除 `page_board`（看板由引擎 A 驅動，不吃 J1 的佔位），glyph 改由 `_sync_board_glyph()` 依 `page_board.state` 設定。
- `_refresh_board()`：

```python
rep = self.tuning.report()
params = self._all_params                      # set_logdata 時算一次:ld.index.param_values()(沒有索引 → {})
s = self._session
t_base = s.t_base if s is not None else self._tune_t_base
self.page_board.set_data(rep, self.gate(), params, t_base)
ev = self._evidence.get("balance")
self.page_board.set_balance(ev.data if ev is not None else None,
                            ev.note if ev is not None and ev.data is None else self._ev_failed.get("balance", ""))
self._sync_board_glyph()
```

  包在與 `_refresh_draft` 相同的 try/except 裡。
- 呼叫 `_refresh_board()` 的地方：`_refresh_draft()` 結尾；`_on_ev_done` 與 `_on_ev_failed` 的 kind 為 `balance` 時；`set_logdata` 結尾（此時報告已清掉 → 看板佔位）。
- header 的 `btn_pages` 選單：選一項 → `tabs.setCurrentWidget(對應頁)`；`_set_glyph` 同時更新那一項的文字；按鈕文字為 `"{目前頁名} ▾"`。

- [ ] **Step 1：寫失敗的整合測試（加在 `tests/test_pid_board_ui.py`）**

```python
def test_board_is_default_page_and_more_menu(make_panel):
    p = make_panel()
    assert p.tabs.widget(0) is p.page_board and p.tabs.currentWidget() is p.page_board
    assert not p.tabs.tabBar().isVisible()
    names = [a.text().split(" ")[0] for a in p.header.btn_pages.menu().actions()]
    assert names[:3] == ["看板", "摘要", "判讀"] and len(names) == 12
    p.header.btn_pages.menu().actions()[1].trigger()
    assert p.tabs.currentWidget() is p.page_summary and p.header.btn_pages.text().startswith("摘要")

def test_board_follows_engine_a_report(make_panel, sim_report):
    p = make_panel()
    p.set_report(sim_report, 0.0)                  # 多旋翼模擬 p_high(同 test_pid_tab_ui 用的引擎 A 模擬報告)
    assert p.page_board.state in (STATUS_WARN, STATUS_BAD, STATUS_DONE) and "Roll Rate PID" in "\n".join(p.page_board.texts())

def test_board_hides_values_until_acknowledged(make_panel, qp_report):
    p = make_panel()
    p.set_report(qp_report, 0.0)                   # 引擎 A 看出 QuadPlane(param_prefix = Q_A_)
    assert "→" not in "\n".join(p.page_board.texts()) and p.page_board.chk_ack.isVisibleTo(p.page_board)
    p.page_board.chk_ack.setChecked(True)
    assert p.acknowledged() and p.page_params.chk_ack.isChecked()

def test_board_na_for_ground_report(make_panel, ground_report):
    p = make_panel()
    p.set_report(ground_report, 0.0)
    assert p.page_board.state == STATUS_NA and p._glyphs[p.page_board].state == STATUS_NA

def test_board_clears_on_new_log(make_panel, sim_report):
    p = make_panel()
    p.set_report(sim_report, 0.0)
    p.set_logdata(None)
    assert "Roll Rate PID" not in "\n".join(p.page_board.texts()) and p.page_board.placeholder_text
```

（`make_panel`、`sim_report`、`qp_report`、`ground_report` 照 `tests/test_pid_tab_ui.py` 現有 fixture 的作法建：
- `sim_report` 用 `core.sim_tuning` 的多旋翼模擬 + `core.tuning.analyze`
- `qp_report` 用同一份模擬，但 `param_prefix="Q_A_"`（`dataclasses.replace`）
- `ground_report` 是 `flight_s=0`、`axes={}`）

- [ ] **Step 2：跑測試確認失敗**

Run: `python -m pytest tests/test_pid_board_ui.py -q -p no:cacheprovider`
Expected: 新的 5 個 FAIL

- [ ] **Step 3：照上面的接線改 `ui/pid/panel.py` 與 `ui/pid/header.py`**

- [ ] **Step 4：跑全部 PID 測試，照上面的清單更新舊斷言**

Run: `python -m pytest tests/test_pid_*.py -q -p no:cacheprovider`（約 9 分鐘，背景執行）
Expected: 全部 PASS。只改「預設頁 / 頁數 / 頁名清單」相關的斷言，不刪測試。

- [ ] **Step 5：更新 gate 基準，跑 fast 與 gui gate**

- `gate_baseline.json` 的 `pid_pytest.min_passed` 改成新的通過數，`history` 加一筆 `redesign_p2_pid_board`。
- 若 `test_gui` 的檢查數有變，同步更新 `run_gate.py` 的 `checks`。

Run: `python tests/tools/run_gate.py gui` 與 `python tests/tools/run_gate.py fast`
Expected: 兩者全綠

- [ ] **Step 6：實機截圖**

用 Windows 原生平台載入 `output/00000124.BIN`（多旋翼）與 Hero log（`tests.real_logs` 的 hero 路徑，QuadPlane）各截一張 PID 看板，交給使用者。

- [ ] **Step 7：提交**

```bash
git add ui/pid/panel.py ui/pid/header.py tests/ tests/tools/gate_baseline.json tests/tools/run_gate.py
git commit -m "Make the widget board the PID tab's default page with a page menu (PID 看板為預設頁)"
```
