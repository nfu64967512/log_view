# 改版計畫 4：「失事分析」頁（小工具板）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 失事分析頁的 4 個子分頁（摘要圖、總覽、證據圖、完整報告）改成一張 `WidgetBoard("crash")`，卡片照草稿 `App_Crash`：結論、可能原因、事情經過、證據圖、下次怎麼做；舊的 16:9 摘要圖與完整報告變成預設收起的卡。

**Architecture:**
- `ui/crash_model.py`（純函式）：從 `CrashReport` 組出各卡要顯示的文字與數字，只重用 `ui.crash_card` 已有的 `headline` / `action_items` / `HYP_HEAD` / `SCEN_SHORT`，不算新東西。
- `ui/crash.py` 的 `CrashPanel`：外部介面（`seekRequested`、`analyzeRequested`、`set_logdata`、`set_busy`、`set_time`、`set_report`、`save_card_png`、`_rep`）不變；內部 `QTabWidget` 換成 `WidgetBoard`。`EvidencePlot`、`CrashCardPlot` 不改。
- `MainWindow` 不用改（同一個 `p_crash`、同樣的訊號）。

**Tech Stack:** PyQt6、matplotlib（既有）、pytest（offscreen）、script 式 `tests/test_crash_card.py`

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（目標 3、4；草稿 `mockups/App_Crash.dc.html`）

## Global Constraints

- 不改 core/crash 的判定；畫面上的每個數字與句子都來自 `rep`（或 `crash_card` 既有的縮寫表）。
- 不用綠色、不寫「良好」；狀態一律「符號＋文字」：`✕ 最可能`、`△ 貢獻`、`△ 候選`、`· 次要`、`— 已排除`、`— 不適用`、`— 無證據`。
- 原因占比旁要寫「分數占比，非機率」；`gate_ok` 為假時寫「缺必要證據：{gate_note}」；`confidence_note` 有值時附在信心後。這些誠實標示一個都不能少。
- 卡片 key / 標題 / 預設寬度 / 預設收起：`verdict` 結論 4、`causes` 可能原因 4、`events` 事情經過 4、`evidence` 證據圖 8、`actions` 下次怎麼做 4、`card` 摘要圖 12（收起）、`report` 完整報告 12（收起）。
- 時間沿用報告的相對秒 `"{t:.1f} s"`；事情經過點一下就跳播放頭（`seekRequested(t + t_base)`）。
- 「存 PNG」仍輸出 1600×900 摘要圖（`crash_card.save_card_png`），不受卡片是否收起影響。
- 播放頭只轉給畫面上看得到的證據圖；捲回或展開後補上（同計畫 3 的閃退教訓）。

## Review Focus

1. **沒有報告 / 未解鎖 / 正常結束 / 證據不足**：每張卡都有佔位或一句說明，不殘留上一份報告。→ Task 1 `test_summary_kinds`；Task 2 `test_crash_page_placeholder`
2. **誠實標示**：缺必要證據、信心封頂、非機率註明都出現在畫面上。→ Task 1 `test_cause_rows_keep_honesty_notes`
3. **點事件跳播放頭**：單擊一列送出 `t + t_base`。→ Task 2 `test_event_click_seeks`
4. **收起的證據圖不吃播放頭**，展開後補上。→ Task 2 `test_set_time_only_visible`
5. **「完整報告」按鈕**：展開 / 收起報告卡並捲到它。→ Task 2 `test_report_button_toggles_card`

---

### Task 1：顯示模型 `ui/crash_model.py`

**Files:** Create `ui/crash_model.py`；Test `tests/test_crash_model.py`（加進 `shell_pytest`）

**Interfaces — Produces:**
```python
@dataclass(frozen=True)
class CauseRow: title: str; share: str; status: str; level: str; note: str   # level: crit/warn/info/none(給 StatusChip)
@dataclass(frozen=True)
class EventRow: t: float; time: str; tag: str; label: str; level: str
@dataclass(frozen=True)
class CrashSummary:
    headline: str; detail: str
    kpis: list[tuple[str, str]]          # (標籤, 數值),最多 3 個:信心 / 觸地時刻 / 最大撞擊
    causes: list[CauseRow]; ruled_out: str; share_note: str
    events: list[EventRow]
    actions: list[tuple[str, str]]       # (短句, 建議原文)
    chart_head: str                      # 證據圖卡的一句:例「誤差 >10° 到 >30° 花了 2.2 s」;算不出來就 ""
def crash_summary(rep) -> CrashSummary | None
```
- headline = `crash_card.headline(rep)`；detail = `rep.summary_zh`。
- kpis：ranked 時「信心」= top.confidence（附 confidence_note 則加「（封頂）」）；`anchors.t_touch` →「觸地時刻」；`anchors.impacts` 最大 `peak` →「最大撞擊」`x.x g`（G0 = 9.80665）。缺的就不放。
- causes：status ∈ ranked / contributing / candidate / minor，依分數由大到小；title 用 `HYP_HEAD.get(id, title_zh)`；share `"{share*100:.0f}%"`。ruled_out =「已排除：A、B」（用 HYP_HEAD），沒有就 ""。
- events：`rep.timeline`，tag→level：precursor/development/standing → warn、consequence → crit、其他 → none；tag 中文用 `crash_card.TAG_ZH`。
- actions：`[(s, rec) for s, _c, rec in crash_card.action_items(rep)]`。

- [ ] 寫 `test_summary_none`（None → None）、`test_summary_kinds`（未解鎖 / 正常結束 / 證據不足 / ranked 的 headline 與 kpis）、`test_cause_rows_keep_honesty_notes`（gate_ok False → note 含「缺必要證據」；share_note 含「非機率」；狀態文字有符號、沒有「正常」「良好」）、`test_events_and_actions`（時間格式、level、actions 對到 recommendations）、`test_chart_head`。用 `CrashReport` / `HypScore` / `TimelineEvent` / `Anchors` 直接組假報告，不讀真實 log。
- [ ] 跑，看它失敗（ModuleNotFoundError）。
- [ ] 實作，跑到全綠，commit。

### Task 2：`CrashPanel` 改成小工具板

**Files:** Modify `ui/crash.py`；Test `tests/test_crash_page_ui.py`（加進 `shell_pytest`）、改 `tests/test_crash_card.py::test_qt_panel_card_tab`

- 頁頂一列：`btn_edit`「編排版面」（checkable）、`btn_analyze`「重新分析」、`btn_png`「存 PNG」、`btn_report`「完整報告」（checkable，切換 `report` 卡收起並捲到它）、`btn_copy`「複製報告」、`btn_save`「匯出…」，右側 `lbl_status`。每個按鈕有 tooltip，NoFocus。
- 卡片內容：
  - verdict：headline 放卡片 headline；body = detail（自動換行）＋ kpis 一排（小灰標籤、大字數值）。
  - causes：`tbl_h`（原因 / 占比 / 狀態）＋卡片下方 share_note、ruled_out；選一列在 `txt_detail` 顯示證據（沿用現有 `_on_hyp_selected` 的內容）。
  - events：`tbl_t`（時間 / 分類 / 事件），`cellClicked` → seek；卡片 headline「點一列 → 播放頭跳過去」。
  - evidence：`plot`（EvidencePlot），headline = chart_head。
  - actions：每項一行 `▸ 短句`，tooltip = 建議原文；沒有就「報告沒有建議項目」。
  - card：`card`（CrashCardPlot）；report：`txt_report`。
- `set_time` 只轉給看得見的 `plot`，`board.scroll` 捲動與 `layoutChanged` 時補上（同 VioPage）。
- 拿掉 `tabs`、`lbl_summary`；`test_crash_card.py` 的 UI 段改檢查：預設可見卡片順序、card / report 預設收起、存 PNG 1600×900、展開摘要圖卡後改大小會重畫、清掉報告。

- [ ] 寫 `test_crash_page_placeholder`、`test_default_cards`、`test_event_click_seeks`、`test_set_time_only_visible`、`test_report_button_toggles_card`、`test_png_export_with_card_hidden`（用 Task 1 的假報告 + monkeypatch `crash_card.save_card_png`/`render_card`，不讀真實 log）。
- [ ] 跑，看它失敗。
- [ ] 實作；更新 `test_crash_card.py` UI 段；跑新測試、`test_crash_card.py`、gui gate；commit。

### Task 3：關卡基準、實機截圖、收尾

- [ ] `gate_baseline.json` 的 shell_pytest `min_passed` 加上新測試數，note 更新。
- [ ] fast、gui、crash 三道關卡全綠。
- [ ] 用 00000124 實機截圖（1560×1000）確認版面，給使用者看。
- [ ] 最後審查（新的審查者，最強模型），修 Critical / Important，commit。
