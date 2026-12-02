# 改版計畫 6：其餘頁（資料總覽、軌跡播放、報告、欄位瀏覽、參數、訊息）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 規格「沒有草稿的 7 頁」的最後 6 頁：資料總覽、軌跡播放、報告改成小工具板（寫得出結論才寫：只有資料總覽有）；欄位瀏覽、參數、訊息是工具型頁面，只加卡片外框，不加結論句。

**Architecture:**
- `ui/page_board.py`：`BoardPage(key, cards, *, verdict=False, settings=None)` = 頁頂（「編排版面」＋可選的一句結論）＋ `WidgetBoard(key)`；`set_verdict(text)`、`set_time(t)`（只轉給 `board.on_screen` 的卡，捲動 / 版面變動後補上）、`export_png(path)`（第一張看得到的 PlotWidget 存圖，沒有就整頁 grab）。`framed(title, body)` = 只有外框的單張卡（工具型頁面用）。
- `ui/overview_model.py`：`overview_summary(logdata) -> str`，只讀 `sources` / `duration` / `segments`。
- `MainWindow`：導覽改指向 `pg_overview` / `pg_play` / `pg_report` / `pg_fields` / `pg_params` / `pg_msgs`；原本的 `p_overview` / `p_play` / `txt_report` / `browser` / `params` / `messages` 屬性不變（放進卡片）。`tabs.currentWidget() is self.p_overview` 這類判斷改成頁物件。

**Spec:** `docs/superpowers/specs/2026-12-02-app-redesign-design.md`（「沒有草稿的 7 頁」）

## Global Constraints
- 不改圖表與面板本身的行為；不寫「正常 / 良好」，不用綠色表示狀態。
- 卡片 key：`overview` 頁 `sources` 12；`play` 頁 `play` 12；`report` 頁 `report` 12。
- 資料總覽結論：「{n} 個位置來源（A、B…），log 長 mm:ss，解鎖飛行 k 段（共 mm:ss）。」沒有解鎖段 →「…，log 裡沒有解鎖飛行段。」沒有來源 →「log 裡沒有位置來源。」

## Review Focus
1. 載入新 log：總覽結論換掉；ATE 算完自動從總覽跳到誤差分析的行為不變 → test_gui。
2. 播放頭：軌跡播放圖游標可見（test_gui 既有檢查改用 `show_page("play")`）。
3. 匯出 PNG：資料總覽 / 軌跡播放頁仍存那張圖。→ `test_board_page_ui`
4. 訊息頁點一列跳播放頭、欄位瀏覽勾欄位展開上方欄位圖：屬性不變 → test_gui / test_fieldplot_ui。

### Task 1：`ui/overview_model.py` + `ui/page_board.py`（`tests/test_overview_model.py`、`tests/test_board_page_ui.py`）
### Task 2：MainWindow 接上 6 頁、更新 test_gui；關卡、截圖、審查
