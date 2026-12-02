# 改版計畫 5：「光流校準」與「EKF 來源」頁（小工具板）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 光流校準頁的 5 個子分頁＋上方摘要 / 建議值表 / 回放參數列，和 EKF 來源頁的上下堆疊，都改成 `WidgetBoard`；兩頁頁頂各有一句白話結論（草稿 `App_Flow`；EKF 沒有草稿，照同一套卡片語言）。

**Architecture:**
- 純模型：`ui/flow_model.py`（`flow_summary(res)`）、`ui/ekf_model.py`（`ekf_summary(info, leak)`），只讀 `core.flowcal.FlowCalResult` / `core.ekfsrc` 既有欄位與 `ekfsrc.judge`。
- `FlowCalPanel` / `EkfSourcePanel` 的對外介面不變（`analyzeRequested`、`message`、`ref`、`set_logdata`、`set_busy`、`set_result`、`set_time`、`export_png`、`param_text`、`export_param`；`set_leak`）。內部 `QTabWidget` 與上下堆疊換成看板；圖表類別（`FlowTimePlot`、`FlowFitPlot`、`LeakPlot`）不改。
- `MainWindow` 不用改。

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（目標 3、4；「沒有草稿的 7 頁」：EKF 有結論句）

## Global Constraints

- 不改 core/ 的計算與判定；建議值、判讀、檢查都照 `res` / `ekfsrc.judge` 原文。
- 狀態不用綠色、不寫「正常 / 良好」：有改的建議值用注意色（草稿是琥珀），✓ 用藍（`theme.C_REF`），信心「高」用一般字色。圖表線色不動。
- 光流卡片 key / 寬度 / 預設收起：`sug` 建議值 6、`checks` 設定檢查 6、`replay` 試試看（回放參數＋時序圖）12、`fit` 擬合 6、`tips` 校準飛行怎麼飛 6、`ofca` 飛控內建校準 12（收起）、`report` 報告 12（收起）。拿掉「放大圖表」（改用「編排版面」收起其他卡）。
- EKF 卡片：`sets` 來源組設定 6、`segs` 每段判讀 6、`leak` GPS 洩漏係數 12。
- 播放頭只轉給畫面上看得到的圖，捲回 / 展開 / 放寬後補上（同計畫 3、4）。
- 匯出 PNG：光流頁存回放時序圖（卡片收起時改存擬合圖）；EKF 頁不變。

## Review Focus

1. **分析失敗 / 沒有建議值 / 擬合樣本不足**：結論句照實說，不留上一份結果。→ Task 1 `test_flow_summary_failed_and_no_suggestion`、Task 2 `test_flow_page_placeholder`
2. **鏡像警告**（`fit.mirrored`）與 `res.notes` 不能從畫面消失。→ Task 1 `test_flow_summary_keeps_warnings`
3. **EKF 純 VIO 卻跟著 GPS（judge 開頭 ⚠）**：結論句點名段數。→ Task 3 `test_ekf_summary_flags_leak`
4. **回放參數改值**：時序圖重畫、縮放保留（既有 test_flowcal_ui）。→ Task 2 更新 test_flowcal_ui
5. **播放游標**：主視窗 `_seek` 後時序圖游標可見（既有整合測試）。→ Task 2

---

### Task 1：`ui/flow_model.py`

`FlowSummary(verdict: str, heads: dict[str, str], check_n: int, check_level: str)`；`flow_summary(res) -> FlowSummary | None`。
- None → None；`not res.ok` → verdict「無法校準：{res.message}」。
- 有改的參數（安裝方向 / X 縮放 / Y 縮放 / 光流延遲）→「改 N 個參數：…。」；都一樣 →「建議值和目前一樣，不用改。」；`suggested is None` →「沒有建議值：{message 或 樣本不足}」。
- 有擬合加「擬合 R² 0.94，信心高。」；`fit.mirrored` 加「▲ {mirrored}」。
- heads：`sug` 改 N 個 / 不用改；`fit`「R² x.xx · 信心 x」；`replay`「改參數看效果：光流換算的速度越貼近參考越好」；`checks`「N 項注意」或「沒有需要注意的設定」；check_level = bad→crit、warn→warn、否則 none。
- 測試：`tests/test_flow_model.py`（用 `sim_flow.make_flow_sim` + `flowcal.analyze` 的真結果，再 `dataclasses.replace` 出失敗 / 無建議 / 鏡像版本）。

### Task 2：`FlowCalPanel` 改成看板

- 頁頂：`btn_edit`、`參考速度` 下拉、`btn_analyze`、`btn_copy_param`、`btn_save_param`、`lbl_status`；下一列 `lbl_verdict`（一句結論，RichText 不用）。原 `lbl_summary` 的詳細數字放進 `sug` 卡下方（小字）。
- 狀態色依 Global Constraints 換掉 `S_GOOD`；`FlowTimePlot` 的「圖太矮」提示改成「按「編排版面」收起其他卡」。
- `set_time` / `_catch_up` / `export_png` 依 Global Constraints。
- 測試：`tests/test_flow_page_ui.py`（預設卡片、佔位、結論、播放頭只給看得到的圖、export_png 選圖）；更新 `tests/test_flowcal_ui.py`（`tabs` → 看板、拿掉放大圖表測試改測提示字）。

### Task 3：`ui/ekf_model.py` 與 `EkfSourcePanel` 看板

`ekf_summary(info, leak) -> EkfSummary(verdict, heads)`：
- info None → None。
- 有 ⚠ 段 →「▲ 有 N 段設定是純 VIO，EKF 輸出卻明顯跟著 GPS。」
- 否則先講設定：「飛行中用了來源組 1、2，其中 1 會用 GPS。」/「…，都不用 GPS。」/ 沒有分段「log 裡看不出使用中的來源組。」；再講比對：沒有 leak →「還沒驗證實際融合（計算 ATE 後才有）。」，有 →「整段洩漏係數 α = 0.12（0 = 只跟 VIO、1 = 跟 GPS）。」（`overall` 非有限 →「α 不可判定」）。
- heads：`sets`「★ = 這一軸設定用 GPS」、`leak` 同比對句。
- 面板：頁頂 `btn_edit` + `lbl_verdict`；`set_time` 同樣只給看得到的圖。
- 測試：`tests/test_ekf_model.py`、`tests/test_ekf_page_ui.py`；test_gui 既有 EKF 檢查不用改。

### Task 4：關卡、截圖、審查

shell_pytest 加 4 個新檔、基準更新；`python tests/test_flowcal_ui.py` 綠；fast / gui 綠；光流模擬資料實機截圖；新審查者看整個計畫 5；修 Critical / Important；commit。
