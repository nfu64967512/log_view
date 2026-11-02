# reports

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

每次分析一份 Markdown 報告，檔名 `<flight_id>_<主題>.md`（`<flight_id>` 是 `var/pid_advisor/flights/` 底下的資料夾名；既有的 `20261027_hero_02_yaw_hunting.md` 是歷史例外——它分析的是 `20261026_hero_01`，`02` 是報告序號），格式照 [`../templates/tuning_report.md`](../templates/tuning_report.md)。
工具產生的 JSON／CSV／圖放 `var/pid_advisor/derived/<flight_id>/`（不進版控）；報告裡引用時寫檔名與 sha256。

目前的報告：

- [`baseline_vendor_params_20261027.md`](baseline_vendor_params_20261027.md)：Pioneer、Hero 原廠參數檔的版本與名稱檢查、原廠值（目前值候選）。**不是飛行資料分析**。
- [`20261026_hero_01_first_look.md`](20261026_hero_01_first_look.md)：Hero 實機第一次分析（使用者還沒說明異常時的客觀觀察）。**yaw 延遲三點已撤回**，且**高度寫錯（飛行 2 爬升到約 10.5 m）已於 2026-10-28 更正**，見下一份 §3.0。
- [`20261027_hero_02_yaw_hunting.md`](20261027_hero_02_yaw_hunting.md)：Hero 懸停 yaw 擺動（使用者回報的主要異常）：內外環不匹配的證據、更正第一次報告、測試卡 HERO-B1 草案。
- [`20261027_hero_CP01_draft.md`](20261027_hero_CP01_draft.md)：變更提案草案（`Q_A_RAT_YAW_P` 兩個台階）。**未批准**。

Pioneer 還沒有飛行資料。
