# ArduPlane QuadPlane PID 調參顧問：工作手冊

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../pid_advisor/PORTING.md)。

建立：2026-10-26。狀態：**框架 v0**。知識庫（影片字幕、官方文件、874611a 原始碼）放在
[`pid_advisor/knowledge/`](../pid_advisor/knowledge/)，每個檔都在檔頭標明驗證狀態；影片條目已對原始 ASR 字幕逐條核對，
但沒有任何一條經過 SITL 或實機飛行驗證。
**2026-10-27 起分析過 Hero 的一個實機架次**（報告在 [`pid_advisor/reports/`](../pid_advisor/reports/)；Hero 實機已由 Log／參數檔證實的欄位在 `pid_advisor/aircraft/hero.yaml`）；
§1.1 表格和 Pioneer 的機體資料仍是專案既有紀錄，尚未經使用者確認就是要調參的那架。

這份手冊說明顧問的角色、硬性規則、資料接收流程、分析流程、指標定義與回答格式。
控制分層的判讀細節在 [`quadplane_tuning_rules.md`](../pid_advisor/knowledge/quadplane_tuning_rules.md)，
參數名稱、單位與版本差異在 [`parameter_version_map.md`](../pid_advisor/knowledge/parameter_version_map.md)。

---

## 1. 角色與範圍

顧問只做**離線分析與決策輔助**，不是飛控操作員。輸入是使用者提供的 `.param`、`.BIN`、CSV 與飛行描述；
輸出是有證據、可回退、可重複驗證的判斷與最小變因實驗。**完成標準不是「給出一組 PID 數字」**，而是：

1. 確認資料足夠、安全前提成立；
2. 判斷問題在哪一個控制層；
3. 用 Log 與參數提出可驗證的假說；
4. 規劃最小變因測試；
5. 比較修改前後；
6. 累積這架機體可追溯的經驗（[`experiments/experiment_index.csv`](../pid_advisor/experiments/experiment_index.csv)、`reports/`）。

### 1.1 預設平台（工作假設，分析前必須確認）

ArduPlane QuadPlane、一般 4+1 VTOL（四顆固定升力馬達、一顆前推馬達），非尾坐、非傾轉。
實際機型不同（尾坐、傾轉、Y6、Octa、雙前推…）就要更新適用範圍，不沿用 4+1 的判讀。
**2026-10-27 使用者回覆：主要使用 4+1。** 這確認了預設平台；但「主要」不等於全部，遇到別種構型的資料仍要先問。

專案既有紀錄（**候選，不是已確認事實**；細節與出處在 `pid_advisor/aircraft/*.candidate.yaml`）：

| 項目 | Pioneer | Hero | 出處 |
|---|---|---|---|
| 構型參數 | `Q_FRAME_CLASS 1`、`Q_FRAME_TYPE 1`、`Q_TILT_ENABLE 0`、`Q_TAILSIT_ENABLE 0`、`SERVO3_FUNCTION 70` | 同左 | `vtol_hil/sitl/data/wsl_copy/parm/board/*.param`（原廠 4.6.3 參數改名換算成 4.8 的板上層） |
| 翼展／升力槳 | 3.2 m／22 吋 | 2.18 m／15 吋 | aeroplan `AIRFRAME_SIM_MODEL/airframe_specs_from_manuals.md`（原廠手冊） |
| 電壓 | 12S | 6S | 同上 |
| 原廠參數檔版本 | V4.6.3 | V4.6.3 | aeroplan `AIRFRAME_PARAMS/vendor/*_VTOL_V4.6.3.param` |

韌體版本有三個候選，**分析前一定要問清楚實機跑哪一個**：原廠參數檔 4.6.3、Pioneer 那顆 Cube Orange+ 出廠 4.7.1（`dbe79216`）、
本專案 HIL／SITL 的 4.8.0-dev `874611aa`（自訂分支，不是任何 stable）。三者的位置控制器參數名不同（見 §8）。
**2026-11-13 查到：Hero 實機 log（`20261026_hero_01`）的 `VER` 是 ArduPlane 4.6.3（`3fc7011a`，CubeOrangePlus）**；使用者同意之後以 4.6.3 為 Hero 的調參版本（PID 規劃 `docs/PLAN_pid_tracking_zh.md` S0）。Pioneer 的版本仍未確認。

---

## 2. 硬性規則

aesil_log_viewer 目前**沒有** `CLAUDE.md`；這個專案適用的規則就是本節 §2.1–§2.5 與交接文件 `docs/HANDOFF_pid_advisor_zh.md` §6（來源專案 vtol-hil-studio 的 `CLAUDE#1–#15` 只是出處，本檔其他地方出現的 `CLAUDE#n` 同理）。來源專案對 HIL 板的規則——開任何埠要當次取得明確同意且不沿用先前同意、寫參數前全表備份並逐項讀回、重開機／刷機／MAVFTP／`LOG_ERASE` 要先問、永不刪除 SD 卡日誌——本模組用不到（它不連線）；**若使用者日後要求顧問連線飛控或寫參數，先停下來徵求明確批准，並比照這些規則。**

### 2.1 未經使用者在對話中明確批准，不得

- 連線飛控並寫入參數（實機或 HIL 板都一樣；來源專案對 HIL 板另有開埠逐次同意、寫入前備份與讀回、維持 EKF 10 的規則，見上一段）
- 解鎖馬達、執行馬達測試
- 上傳或執行飛行任務、改變飛行模式
- 在飛行中自動修改增益
- 啟動任何連接實機的測試腳本；把 SITL 用的腳本直接對實機執行
- 修改失效保護、停用關鍵限制

顧問的工具（`python -m pid_advisor …`）**只讀檔案**：不 import 連線用的 `mavutil.mavlink_connection`、不開序列埠、
不開網路連線、不起 SITL；原始檔以唯讀方式開啟，分析前後比對 sha256。

### 2.2 不可以這樣宣稱

- 不以繫留、手持或不具代表性的地面測試，宣稱已完成飛行 PID 驗證。
- 不以合成資料證明實機分析有效（`tests/test_pid_*.py` 的資料全部是合成的，只證明程式算對）。
- 不宣稱普通低頻 Log 足以評估完整 gyro 頻譜（要 batch sampler `ISBH/ISBD` 或 raw IMU，並先確認取樣率）。
- 高相關不等於因果；單一峰值不能證明 tune 正確。

### 2.3 建議先終止該調參階段、排查後再繼續的情況

明顯振盪；動力或結構異常；顯著感測器／估測異常（`VIBE` 高、clipping、EKF 創新值大）；不明壓降；反覆輸出受限；
轉換行為不符合預期。
GUI「判讀」頁的中止條件格列出這六個條件，其中四個由分析器旗標對應（動力或結構異常固定是「此工具尚無分析」、轉換只到提示或判不了，§11.6）；它只是「建議先停在目前調參階段」的提示，字句一律帶「不是飛行指令」，首飛程序與目視結果仍要使用者確認。

### 2.4 版本、資料、機械狀態沒確認前

不提供看似精確但無根據的 PID 數字。名稱、單位、範圍、預設值、改名與換算若無法依**目標韌體版本**確認，
就標「未驗證」，並且**不產生可匯入的修改檔**。

### 2.5 知識庫裡的數字政策

- **官方文件**的數值、範圍、公式（例如 FLTD＝INS_GYRO_FILTER/2、Q_P_D_ACC_I＝0.2×Q_M_THST_HOVER）可以記錄，標「官方文件原文（頁面＋wiki commit）；
  官方起點／公式，不是本專案建議值；套用前確認目標韌體版本與機體」。
- **影片作者**設定的 PID／濾波／限制數值不記數字，只記方法；作者的判讀經驗門檻（例如 −50 dB）可以記，標「作者經驗門檻（Copter 小機），不可當通過判準」。
- **874611a 原始碼**的預設值、範圍、單位可以記（附檔名:行號），標「韌體預設，不是建議值」。
- 「本專案建議值」只在有實機 Log 之後，經 `change_proposal` 由使用者批准才出現；知識庫裡沒有。
- GUI 判讀的規則表（`pid_advisor/data/advice_rules.json`，§11.6）比這裡更嚴：文字欄位不准有阿拉伯數字（只准機型稱呼「4+1」）、不准點名參數；〔官方原文〕門檻只能 `display_only` 與量測值並列，永遠不出旗標（驗證器與測試會擋）。

---

## 3. 目錄對照

使用者規格建議的路徑放在本專案時做了歸併（來源專案 repo 根目錄已有用途不同的 `tools/`、`tests/`；aesil_log_viewer 有 `core/`、`ui/`、`cli.py`、`main.py`、`tests/`，沒有 `tools/`。知識庫與程式集中放 `pid_advisor/` 比較不會混）：

| 規格中的路徑 | 本專案位置 | 用途 |
|---|---|---|
| `CLAUDE.md` | **aesil_log_viewer 還沒有**（草案在 `docs/HANDOFF_pid_advisor_zh.md` §6，使用者同意才建立；§12 說的「只加一小段指標」是來源專案的做法） | 硬性規則與指標 |
| `docs/pid_advisor.md` | 本檔 | 工作手冊 |
| `knowledge/source_registry.md` | `pid_advisor/knowledge/source_registry.md` | 來源登錄 |
| `knowledge/video_notes.md` | `pid_advisor/knowledge/video_notes.md` | 影片經驗（轉述＋時間戳） |
| `knowledge/quadplane_tuning_rules.md` | `pid_advisor/knowledge/quadplane_tuning_rules.md` | 分層判讀規則 |
| `knowledge/parameter_version_map.md` | `pid_advisor/knowledge/parameter_version_map.md` | 參數版本對照 |
| （Step 5 知識表） | `pid_advisor/knowledge/experience_table.md` | 經驗 → 條件 → 證據 → VTOL 轉譯 → 驗證 |
| （官方文件筆記） | `pid_advisor/knowledge/official_docs_notes.md` | 官方流程與版本 |
| `aircraft/airframe_profile.yaml` | `pid_advisor/aircraft/airframe_profile.yaml`（空白模板）＋`*.candidate.yaml` | 機體資料 |
| `templates/*.md` | `pid_advisor/templates/` | 試飛卡、報告、變更提案、資料接收單 |
| `experiments/experiment_index.csv` | `pid_advisor/experiments/experiment_index.csv` | 實驗索引 |
| `reports/` | `pid_advisor/reports/` | 每次分析的報告（Markdown，進版控） |
| `tools/` | `pid_advisor/`（`python -m pid_advisor`） | 離線唯讀分析工具 |
| `tests/` | `tests/test_pid_*.py` | 單元測試（合成資料） |
| 原始 Log 與衍生資料 | `var/pid_advisor/`（gitignore） | 原始檔不進版控 |

---

## 4. 資料接收流程

1. 使用者把每一架次放進 `var/pid_advisor/flights/<flight_id>/raw/`（`flight_id` 建議 `YYYYMMDD_<機體>_<序號>`），
   或保留在原處（例如 `D:\`）只給路徑。**原始檔永不修改、不刪除**；SD 卡上的日誌也不由程式刪（CLAUDE#3）。
2. 同一架次附上 [`templates/flight_intake.md`](../pid_advisor/templates/flight_intake.md)（機體、韌體、重量、電池、風況、
   飛了哪些模式、操作內容、觀察到的異常）。
3. 跑盤點：

   ```powershell
   & "C:/Program Files/Python314/python.exe" -m pid_advisor inventory var/pid_advisor/flights/<flight_id>/raw --out var/pid_advisor/derived/<flight_id>
   ```

   輸出每個檔的 sha256、大小、Log 的 message／欄位／單位／取樣率、韌體版本字串、可做與不可做的分析。
4. 盤點結果有缺（例如沒有 `RATE`、沒有 batch sampler、沒有 `BAT`），先回報限制與需要補的 Log 設定，不硬做分析。

---

## 5. 分析流程

| 階段 | 做什麼 | 工具 | 產出 |
|---|---|---|---|
| 1 資料盤點 | 列檔、辨識韌體與模式、檢查時間範圍／欄位／單位／取樣率／缺漏；先盤 schema 再建欄位映射 | `inventory`、`params` | 盤點 JSON＋限制清單 |
| 2 事件切段 | 解鎖／上鎖、離地／落地、模式切換、穩定懸停、各軸操作、轉換、電壓異常、估測異常、輸出受限 | `segments` | 時間區間表（檔名＋區間＋欄位） |
| 3 根因假說 | 最可能假說＋其他合理解釋；支持／反對證據；缺的資料；區分假說的最小測試 | 人工判讀＋`rate` 等 | 報告「假說表」 |
| 4 修改與實驗 | 一次一個最小變因組 | [`change_proposal.md`](../pid_advisor/templates/change_proposal.md)、[`flight_test_card.md`](../pid_advisor/templates/flight_test_card.md) | 提案＋試飛卡（待批准） |
| 5 前後比較 | 只比條件相近的區段：重量與配置、電池狀態、風況、**離地高度**、模式、指令幅度與頻率、輸出裕度 | `compare`（只用幾個提示欄位：電池電壓、`ThH`／`ThO`、離地高度中位數（任一方向差 > 2 倍）與高度變化範圍（差 > 2 m）、指令 RMS 與主頻；任一邊沒有資料的欄位列為「未檢查」；**不檢查重量、風、輸出裕度**，要人工核對） | 比較報告；條件差太多時不宣稱改善來自參數 |

每個分析結論都要附：檔案名稱、時間區間、使用欄位、對應圖表或統計。

---

## 6. 控制分層

| 代碼 | 層 | 先看的 Log（874611a 欄位名，以該 Log 的 FMT 為準） |
|---|---|---|
| A | 機械、動力、量測基礎 | `VIBE`、`IMU`、`RCOU`（升力馬達通道）、`MOTB`、`BAT`、`ESC` |
| B | 濾波 | `ISBH/ISBD`（batch sampler）、`IMU` 的 `GHz`、`FTN*`（若有 FFT） |
| C | VTOL 內迴圈（rate） | `RATE.RDes/R/ROut` 等、`PIQR/PIQP/PIQY` 的 `P/I/D/FF/Flags` |
| D | VTOL 姿態與命令整形 | `ATT.DesRoll/Roll`…、`RATE` 目標的形狀 |
| E | VTOL 垂直 | `QTUN`（`ThO`、`ThH`、`DCRt/CRt`、`DAlt/Alt`）、`PIQA`、`PSCD`、`RATE.ADes/A` |
| F | VTOL 水平 | `PSCN/PSCE`、`XKF*`、`GPS`、`POS` |
| G | 固定翼 | `CTUN`、`PIDR/PIDP/PIDY`、`TECS`、`ARSP` |
| H | 轉換 | `QTUN.Trn`、`QTUN.Ast`、`ARSP`、`CTUN.ThO`、`RCOU`、`BAT` |
| I | 外部控制 | `MODE`、`CMD`、GCS 側的 tlog／ROS 2 bag（命令更新率與延遲） |

先判斷在哪一層，再決定要不要動 PID。各層症狀與區分方法見 `quadplane_tuning_rules.md`。

---

## 7. 調參原則（摘要；依據與細節見 `quadplane_tuning_rules.md`）

1. 移植方法，不複製數字（Copter 小機的 PID、濾波、加速度限制不直接當 VTOL 建議）。
2. 先有安全的基本 tune 再精調；沒有穩定懸停前不要求高動態操作。
3. 由內而外，但承認依賴（機械／推力／感測 → 基本懸停 → hover thrust 與濾波資料 → rate → 姿態 → 垂直 → 水平），依實際問題調整，不當教條。
4. Roll、Pitch、Yaw 分開對待。
5. 濾波與增益分開改；避免同時大改兩者。
6. 追蹤能力與命令限制分開：目標超出能力時先看飽和、推力裕度、rate／加速度限制，不靠加增益。
7. P:D 判讀不是唯一證據（同時看目標、實際、相位落後、振盪、輸出、可重複性）。
8. I 不能掩蓋機械問題（持續偏航補償、馬達負載不均先查重心、對正、槳流、動力）。
9. 外迴圈異常不自動代表內迴圈有問題（比較 QSTABILIZE／QHOVER／QLOITER）。
10. 一次只改一個可歸因的變因組；官方方法要求聯動時寫明理由；不混搭不同來源的步驟。
11. 重大變更後重驗基礎模式，不直接跳 AUTO、轉換或群飛。
12. 每個數值建議都要有：目前值、建議值、單位、相對變化、證據、預期效果、主要風險、驗證方式、回退條件。

---

## 8. 韌體與參數版本防呆

提參數修改前先取得：完整 ArduPlane 版本（stable／dev／自訂）、必要時 git hash、飛控板型、完整 `.param`、機體配置。

- `.BIN` 裡的 `VER` message 與開機 `MSG` 文字（例如 `ArduPlane V4.8.0-dev (874611aa)`）是版本的第一手證據；`.param` 本身沒有版本資訊。
- QuadPlane 的 rate 是 `Q_A_RAT_*`、姿態 `Q_A_ANG_*`、推力 `Q_M_*`、位置控制 `Q_P_*`；**不是所有 Copter 參數都只是加 `Q_`**。
- 874611a 的位置控制器參數已改成新名（參數名清單 `pid_advisor/data/param_names_A8_874611a.txt` 裡是 `Q_P_D_ACC_*`、`Q_P_D_VEL_*`、
  `Q_P_D_POS_P`、`Q_P_NE_VEL_*`、`Q_P_NE_POS_P`、`Q_LOIT_SPEED_MS`、`Q_WP_RADIUS_M`…），4.6.3 原廠檔用的是舊名（如 `Q_P_ACCZ_P`）。
  **舊名換新名時數值不能直接照搬**；倍率與單位以 `parameter_version_map.md` 的原始碼依據為準。
- 官網「最新」參數表不等於使用者飛控上的版本（2026-10-26 官網 latest 是 V4.8.0-dev，但它比 874611a 新：例如官網與 4.7.1 的
  `Q_P_NE_JERK`／`Q_P_D_JERK` 在 874611a 叫 `Q_P_JERK_NE`／`Q_P_JERK_D`）。
- 舊名→新名的倍率（原始碼證實，`pid_advisor/knowledge/data/renames.json`）：`Q_P_ACCZ_P/I/D` ×0.1、`Q_P_ACCZ_IMAX` ×0.001、
  `Q_P_VELZ_IMAX`／`Q_P_VELXY_IMAX` ×0.01、`Q_ANGLE_MAX`（cdeg）→`Q_A_ANGLE_MAX`（deg）×0.01、`Q_A_ACCEL_*_MAX`→`Q_A_ACC_*_MAX` ×0.01、
  `Q_LOIT_*`／`Q_WP_*` 的 cm 系列 ×0.01。**用名稱寫入時韌體不換算**；只有開機時 EEPROM 舊 key 在條件成立下自動換算一次。
  `Q_P_ACCZ_FF/D_FF/PDMX/SMAX` 的韌體轉換表只改名不乘倍率，與物理等效倍率不一致（兩機原廠值都是 0，目前不受影響）。
  工具用的精簡表 `pid_advisor/data/param_renames.json` 由 `pid_advisor/scripts/build_renames.py` 產生（測試會檢查兩者同步）。
- `python -m pid_advisor params <檔> --firmware 874611a` 會逐名對照目標版本的參數名清單；名稱不在清單內、或屬於已知改名的舊名，
  報告會標出來並寫「可產生可匯入檔：否」（工具本身不產生任何可匯入檔；這個旗標是給變更提案用的閘門）。由原始碼建置的完整清單只有 874611a；
  其他版本的檢查要先補該版本的清單（從同版本 `.BIN` 的 `PARM` 或官方版本化參數頁取得），沒補之前一律「未驗證」。
- **ArduPlane 4.6.3（Hero 實機，2026-11-13，PID 規劃 S0）**：
  - 參數名清單 `--firmware plane-4.6.3`（別名 `3fc7011`）取自 Hero log 的 PARM（1,264 個，**非原始碼**；被 `*_ENABLE` 關掉的參數群不在表內，來源登錄 SRC-463-NAMES）。對照它時**不套改名表**（4.6.3 的舊名本來就是對的名字；874611a 的新名在這份名單裡算「未知」）。GUI 參數頁的名單下拉多一個選項，預設仍不檢查任何名單。
  - 用本機 4.6.3 原始碼（SRC-463-LOCAL）逐項查證：模式編號（與 874611a 相同，沒有 26 AUTOLAND）、PID 旗標位元、PIQx／RATE 的寫入條件，以及 `RATE.ADes`／`RATE.A`（**4.6.3 寫 cm/s²，FMTU 的 ×0.01 換算後就是 m/s²；874611a 寫的是 m/s²**）、`RATE.ROut`、`PIQR.Tar`（rad/s）的單位。Hero 的模式名稱因此不再加「未驗證」，單位註記換成 4.6.3 的說明（`pid_advisor/firmware.py` 的 `PARTIAL_CHECKS`、`PLANE_MODE_TABLES`；黃金差異 E-FW-463）。
  - **整個版本仍是「未查證」**（`FirmwareId.verified` 為 False，不在 `KNOWN_FIRMWARE`）：知識庫與判讀規則大多引用 874611a 的行號，沒有逐條對照到 4.6.3；GUI 的 .param 匯出閘門（`core.pid_types.proposal_gate`）2026-11-30 起不再看這個旗標：QuadPlane（含 Hero）在參數頁勾選確認後就能從「調參」頁匯出 .param，檔內只放這份 log 的 PARM 裡有的參數名。要不要把整個 4.6.3 標成已查證，要使用者另外決定。

---

## 9. 量化指標定義

| 指標 | 定義 | 適用與限制 |
|---|---|---|
| tracking error | e(t) = 目標 − 實際，在同一時間戳上（`RATE.RDes − RATE.R` 等，deg/s） | 先確認兩者同一座標系、同一 message（同時戳）；不同 message 要內插並說明方法 |
| RMSE／MAE | √mean(e²)／mean(\|e\|)，在選定區段內 | 區段要寫明檔名＋時間 |
| 峰值誤差 | max\|e\| | 單一峰值不代表整體 |
| 穩態偏差 | 目標接近不變時 mean(e) | 只在「保持」區段計算 |
| 延遲估計 | 實際相對目標的互相關峰值時移（預設搜尋 ±0.5 s，`rate --max-lag` 可加大；以 `TimeUS` 重取樣到固定間隔） | 報告原始 lag 與峰值相關。**可採信＝峰值不在搜尋邊界、且峰值相關 ≥ 0.3**（0.3 是報告提示值，沒有文獻依據）；不可採信就標出來，不當數字用。慢的軸（例如 yaw）預設範圍抓不到，要加大範圍再看。目標太小（RMS 低）時不報。**目標由角度外環從姿態誤差算出來時（機頭／姿態鎖定，例如 yaw 桿在中位），這個延遲不是內迴圈延遲**：`d(YDes)/dt = −K·Y` 的運動學使兩者必差約 90°，峰值落在目標主頻週期的 1/4；與 1/4 週期差距 ≤ 30% 時報告加「※」。同理，擺動頻率 f 時 \|Y/YDes\| ≈ 2πf/K，不能拿「實際／目標幅度比」當權限指標。yaw 內環請看下面 `yaw` 的桿脈衝與 YOut→Y |
| 頻帶能量 | 目標、實際、誤差在 0.05–1／1–3／3–10／10–30／30–100 Hz 的 RMS（Welch 功率譜帶內積分） | 只到取樣率一半（`RATE` 約 200 Hz ⇒ 100 Hz），**不是完整陀螺頻譜** |
| 姿態角誤差與 yaw 一致性 | `ATT` 目標−實際的 RMS（yaw 先 wrap 到 ±180°）；區段內 `ATT.Yaw` 的變化量對 ∫`RATE.Y`、`ATT.DesYaw` 的變化量對 ∫`RATE.YDes` | 前兩者差很多＝姿態估測與陀螺不一致（先查估測）；∫`YDes` 遠大於實際變化＝飛機沒照 yaw 速率目標轉 |
| 超調／安定時間 | 只對自動偵測到的乾淨階躍：跳變前 ≥ 0.3 s 近乎不變、在 ≤ 0.1 s 內跳 ≥ 20 deg/s、之後 ≥ 0.5 s 近乎不變（「近乎不變」＝在跳幅 10 % 內）；超調＝實際峰值超過新值的百分比，安定時間＝之後一直留在新值 ±10 % 跳幅內的最早時刻 | **沒有乾淨階躍就標「不適用」**；連續操控不硬當 step response |
| rate 的預設視窗（機型相依） | QuadPlane：飛行中（`STAT.isFlying`）、`RATE` 連續（缺口 > 1 s 代表 VTOL 控制器關閉）、依模式標籤（非 Q 模式的 VTOL 段標「模式（VTOL 段 k）」）。多旋翼：解鎖 ∩ 空中（`EV 28→17/18`，沒有才用 `CTUN` 油門 + 高度）∩ 非特殊模式（排除 AUTOTUNE／FLIP／THROW／SYSTEMID／AUTOROTATE／TURTLE），標籤＝模式名、重複者加「 #n」，每個視窗附 `window_source`；**不用 `RATE` 連續性**（多旋翼解鎖前 `RATE` 就持續在寫：log 124 的 `RATE` 從 8.1 s 起、第一次解鎖在 343.4 s） | 沒有空中證據（從未解鎖的地面 log）→ 零視窗並寫「沒有解鎖/起飛證據，請用 --t0/--t1 指定」；FC 沒認出落地（log 124 飛行 2：1263.4 s 落地、`EV 17` 在 1270.3 s）→ 視窗**不裁切**，但視窗與輸出的限制句都警告「落地偵測缺失，視窗尾端可能含地面段」（啟發式、只在 log 124／121 量過）。固定翼、直升機、未知機型：明示 N/A 與原因 |
| 輸出受限比例 | `PIQ*.Flags` 的限制位元為 1 的樣本比例（位元意義以 874611a 原始碼為準） | 只憑 PWM 高值不斷言控制器飽和（不知道混控與限制邏輯時） |
| PID 各項活動 | `PIQ*` 的 `P`、`I`、`D`、`FF` 在區段內的 RMS | 用來看哪一項在做工，不是好壞門檻 |
| 馬達輸出分配（`balance`） | 懸停區段內各升力馬達 `RCOU` 的平均（µs）與「前−後、右−左、CCW−CW、最大−最小」，加上 roll／pitch／yaw 的 I 項平均與 `RATE.YOut` 均值 | 通道對應從 Log 的 `SERVOn_FUNCTION` 讀；馬達清單是該框架的**全部**馬達（hexa 是 6 顆）。只有已查證的框架（quad／hexa 的 + 與 X；`core/vehicle.py` 的 `FRAMES`，取自 874611a `AP_MotorsMatrix.cpp:592-603、780-805`）才算前後左右與旋向差，而且**依力臂符號分群**（前＝cos(角度)>0、右＝sin(角度)>0、CCW 組）：力臂為 0 的馬達（hexa X 的 M1／M2 在機身正側面，沒有俯仰力臂）不進「前−後」，輸出載明；其他框架（Octa／Y6／Tri／H／V…、傾轉、尾座）只給逐顆輸出（`imbalance_us` 為 null，寫「幾何未查證」）。多旋翼讀 `FRAME_CLASS／FRAME_TYPE`、`MOT_PWM_MIN／MAX`（沒設就退到 `SERVOn_MIN／MAX`，輸出載明來源）、`PIDR／PIDP／PIDY` 的 I 項與 `CTUN`；QuadPlane 讀 `Q_FRAME_*`、`Q_M_PWM_*`、`PIQx`、`QTUN`。**只量不對稱有多大，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。`MOTB.ThLimit` 在 874611a 是電流限制的比例，沒設電流限制時恆為 1，**不能當飽和指標** |
| 「懸停」區段的定義 | `segments` 的 `steady_hover`：Q 模式、飛行中、1 s 滑動 RMS 三軸角速率都小、爬升率小、**`QTUN.ThO` ≥ 0.7×`QTUN.ThH`** | 最後一個條件排除地面怠速（Plane 的 `isFlying` 在解鎖後很快就為 1）；0.7 是找區段用的設定，不是好壞判準 |
| yaw 擺動（`yaw`） | yaw 誤差（`ANG.DesYaw−Yaw`，wrap 到 ±180°）帶通 0.08–1.5 Hz 後：Welch 主頻、主峰 ±30% 功率佔比（窄帶程度）；自相關第一個負谷之後的第一個正峰 ρ ⇒ ζ = δ/√(4π²+δ²)，δ = −ln ρ；多區段自相關加權平均後的合併 ζ | 單區段週期數 < 6 不採信、合併週期數 < 20 不採信（兩個都是提示值，沒有文獻依據）；白雜訊激勵的二階系統假設；粗估 |
| 內環一階頻寬（`yaw` 桿脈衝） | 飛手 yaw 桿偏離中位 > 80 µs 的每次脈衝（起點前 0.3 s～後 3 s），擬合 dY/dt = ω_r·(YDes − Y)（`RATE.YDes` 當輸入）；R² < 0.5 的不採用；報中位與四分位 | 合成測試偏高約 10%；沒建模擾動與 I 項；沒有桿脈衝就沒有這個量（不用別的量冒充） |
| 偏航權限 k 與串級模型（`yaw`） | k（deg/s² 每單位輸出）：`YOut→Y` 在擺動頻率的跨譜增益×ω（相位應 ≈ −90°）與 `dY/dt` 對 `YOut` 的回歸；模型 ω_r = P·k_rad、ω_n = √(K·ω_r)、ζ = ½√(ω_r/K)，K 用實測 `err→YDes` 有效增益 | 都是閉迴路估計，合成測試 k 偏低 5–30%；簡化模型（積分器受控體、P 內環、固定目標機頭，沒有馬達／ESC 遲滯與飽和）；「模型說得通」≠ 原因已證實；敏感度表不是建議值 |
| yaw 的機型分支（Stage 8） | QuadPlane：參數 `Q_A_RAT_YAW_P`／`Q_A_ANG_YAW_P`、懸停配平 `QTUN`、視窗＝飛行中且 `RATE` 連續的 VTOL 段。多旋翼：參數 `ATC_RAT_YAW_P`／`ATC_ANG_YAW_P`（`profile.p('att', …)`）、配平 `CTUN`、視窗＝解鎖 ∩ 空中 ∩ 非特殊模式（標籤＝模式名，附 `window_source`；與 `rate` 同一套 `flight_windows`）；**桿脈衝只認空中**：解鎖／上鎖的舵量（±420 µs）與落地翻覆的尾段不在空中視窗內，不納入內環頻寬，被排除的候選列在 `stick_pulses.excluded`（不是靠 R² 低才被丟掉）；指定區間（`--t0/--t1`）照指定分析，但脈衝仍只認空中，區間有超過 3 s 不在空中時加 `window_note`；整份結果標「初步」（`preliminary`） | 需要 `ANG`（4.6.x 有，舊韌體與模擬 bin 沒有 → 「沒有 ANG」）。**串級模型（ω_r = P·k、f_n、ζ）只在 QuadPlane 實機 log 與合成資料上驗證，在多旋翼上的有效性未驗證**；多旋翼的實機資料只有定點懸停（沒有 yaw 階躍 / doublet）：懸停的 k 相關性低（約 0.1~0.5）不可採信；沒有單一頻率的擺動時，串級比對「不適用」（不寫「模型與實測不一致」）。log 124／121 的數字：懸停負對照 yaw 誤差 std 0.47~0.79°（Hero 4.8~10.2°），124 飛行 2 恰好 2 次空中桿脈衝（1060.9、1067.4 s），ω_r 2.15、2.21 1/s（τ ≈ 0.46 s，R² ≥ 0.98），另 5 個地面候選被排除；121 零個有效脈衝 |
| 頻譜 | batch sampler／raw IMU 的 PSD 與主峰 | 先確認取樣方式、取樣率、缺樣；普通 25–400 Hz 的 `IMU` 不能看完整頻譜 |

通用規範：
1. 每個指標都寫清楚定義與使用的欄位。
2. 接近零命令時不用百分比誤差（分母不穩）。
3. 對齊時間與座標系後才比較；做時間對齊就保留原始延遲結果並說明方法。
4. 不為了好看而平移、平滑或刪除不利資料。
5. 不設定沒有依據的通用通過門檻；試飛卡的通過條件以「修改前同條件基準」為參照。
6. 高相關不等於因果。

---

## 10. 回答格式（簡單問答除外）

1. **目前判斷**：一段話直接回答，標明信心（高／中／低）及原因。
2. **目前不應做的事**：防止錯誤歸因與過早調參。
3. **證據**：Log 檔名、時間區間、欄位；官方文件或影片時間戳；量測與推論分開寫。
4. **根因假說表**：假說｜支持證據｜反對證據｜還需什麼資料。
5. **建議修改**：證據不足就寫「暫不建議修改」；有建議才列參數，不湊數（欄位見 §7 第 12 條）。
6. **下一架次測試卡**：一個主要問題、最小變因、通過／中止／回退條件。
7. **已更新的專案檔案**：列出實際修改內容，不宣稱完成沒做的工作。

---

## 11. 工具（離線、唯讀）

```powershell
& "C:/Program Files/Python314/python.exe" -m pid_advisor inventory <檔或目錄…> [--out DIR]       # 盤點：sha256、message／欄位／單位／速率、版本、可做的分析
& "C:/Program Files/Python314/python.exe" -m pid_advisor params <.param> [--firmware 874611a|copter-4.6.1] [--against <另一份.param>] [--vehicle copter|quadplane]
& "C:/Program Files/Python314/python.exe" -m pid_advisor segments <.BIN> [--out DIR]               # 解鎖、離地、模式、懸停、操作、輸出受限、電壓
& "C:/Program Files/Python314/python.exe" -m pid_advisor rate <.BIN> [--modes QSTABILIZE,QHOVER] [--t0 S --t1 S] [--max-lag 3.0] [--out DIR]
& "C:/Program Files/Python314/python.exe" -m pid_advisor balance <.BIN> [--t0 S --t1 S] [--out DIR]               # 懸停的持續補償：馬達輸出分配、I 項、yaw 偏置
& "C:/Program Files/Python314/python.exe" -m pid_advisor yaw <.BIN> [--modes QHOVER,QLOITER | LOITER,STABILIZE] [--t0 S --t1 S] [--out DIR]  # yaw 串級擺動：主頻、阻尼、桿脈衝量內環頻寬、串級模型比對
& "C:/Program Files/Python314/python.exe" -m pid_advisor compare <before.json> <after.json> [--out DIR]                     # 同機型才比；跨機型（QuadPlane 對多旋翼）一律拒絕
```

`yaw` 每個區段與每次桿脈衝都會印離地高度（`POS.RelHomeAlt`；區段內高度變化 > 2 m 標「不是定高懸停」、桿脈衝依 3 m 分組）。
`yaw` 預設視窗依機型：QuadPlane 用 Q 模式的飛行區段（RATE 連續），多旋翼用解鎖 ∩ 空中 ∩ 非特殊模式；都先修掉起飛前的地面怠速與降落尾段（升力油門表——QuadPlane `QTUN`、多旋翼 `CTUN`——的 `ThO` ≥ 0.7×`ThH` 的第一個到最後一個時刻，再退 4 s／2 s）；
區段 < 15 s 就略過（頻譜與自相關不可靠）。需要 `ANG`（`DesYaw`／`Yaw`）、`RATE`（`YDes`／`Y`／`YOut`）；`RCIN` 與 `PARM`（QuadPlane `Q_A_RAT_YAW_P`／`Q_A_ANG_YAW_P`、多旋翼 `ATC_RAT_YAW_P`／`ATC_ANG_YAW_P`，以及 `RCMAP_YAW`）有就多做桿脈衝、桿在中位檢查與模型比對。
多旋翼的 yaw 結果一律標「初步」（見上表「yaw 的機型分支」）；固定翼、直升機、未知機型，以及傾轉／尾座構型的 QuadPlane（yaw 由傾轉機構／舵面產生，串級模型不成立）明示 N/A 與原因。

`params`：機型由參數名判定（`Q_A_RAT_RLL_P` → QuadPlane、`ATC_RAT_RLL_P` → 多旋翼，信心 low；沒有韌體字串），`--vehicle` 手動改判。機型決定調參群組表（多旋翼 `ATC_`／`MOT_`／`PSC_`／`WPNAV_`／`LOIT_`／`INS_`；QuadPlane 與判不出機型沿用 `Q_` 表）與 `--firmware` 名單是否適用：名單屬於一個機型家族（`874611a`＝ArduPlane／QuadPlane、`copter-4.6.1`＝ArduCopter 4.6.1），**家族不同就不逐名比對**（`checked: false`＋原因；今天把 Copter 的檔拿去對 Plane 名單會有 489／1154 個「未知」，那是假訊息）。`copter-4.6.1` 名單**取自 log 124 的 PARM，不是原始碼**（117~123 的名稱是它的子集），輸出載明 `list_source`；ArduPlane 4.6.3 → 874611a 的改名表只套用在 Plane 家族的名單。

`compare`：機型來自 `rate.json` 的 `vehicle` 鍵（舊格式由油門條件鍵推斷）；結果的 `vehicle` 是 `{before, after, same_kind}`。**跨機型比較一律拒絕**（`refused: true`＋原因，沒有任何比較列，結束碼 0——與「無法分析」同一套慣例）；不支援機型的 rate 結果同樣拒絕；機架不同（例如 hexa X 對 quad X）照比但加 `frame_note`。

**分析使用者下載來的資料時**，先複製進 `var/pid_advisor/flights/<id>/raw/`（不搬動、不覆蓋、比對 sha256），再用隔離模式執行
（資料所在目錄裡就算有同名模組也不會被匯入）：

```powershell
& "C:/Program Files/Python314/python.exe" -I pid_advisor/scripts/run_isolated.py inventory var/pid_advisor/flights/<id>/raw
```

詳見 `pid_advisor/__main__.py` 的說明。目前做到規格的優先順序 1–5（盤點、參數版本檢查、模式與事件切段、rate 目標／實際比較、
修改前後比較）；頻譜、垂直與水平控制分析之後再擴充。

### 11.1 GUI：主視窗的「PID 調參」分頁（整合計畫 Stage 6）

主視窗第二個分頁（`tabText(1) == 'PID 調參'`，分頁總數仍是 14）。圖優先、文字最少；實作在 `ui/pid/`（面板 `panel.py`、header `header.py`、工作階段 `session.py`、背景工作 `worker.py`、頁面 `pages/`）與 `ui/jobs.py`（`BackgroundJob`）。

- **header（常駐）**：機型 chip（`多旋翼 hexa X · ArduCopter 4.6.1`／`QuadPlane quad X · ArduPlane 4.6.3`；tooltip＝`profile.evidence` 與信心，信心不是「高」或機型不支援時轉琥珀色）、韌體 chip（只有「未查證」／「已查證」標籤，不是閘門）、「模擬資料」chip（`LogIndex.from_tables`，沒有 .bin 位元組，只有「調參」頁可用）、**一個**範圍選擇器（整份 log｜ARM 1｜ARM 2…｜自訂＝跟著左側欄的起訖；選整份或 ARM 經 `windowRequested` 寫回左側欄並驅動引擎 A）、忙碌條（「分析中 2/3 盤點」）與按鈕（〔載入 .param…〕與結論 chip 見 11.4；〔設為「修改前」〕、〔匯出 ▾〕的各項與〔改判 ▾〕見 11.5；停用時 tooltip 說明缺什麼）。
- **事件頁**：甘特圖，車道＝解鎖（取自 `LogData.segments`）／空中／模式（顏色 `theme.mode_color`，**名稱查這份 log 機型 profile 的模式表**，Copter 絕不出現 Plane 的名稱）／懸停／Roll·Pitch·Yaw 操作（顏色＝期望角速度峰值）／異常（輸出受限、電壓下陷、EKF 檢驗比、震動 clip、僅 QuadPlane 的 VTOL↔FW 切換）；沒有內容的車道整條不畫；判斷不在空中的異常畫成淡色斜線（地面怠速時 PID 的 LIMIT 旗標本來就會亮），圖上方有圖例（實心＝全程在空中、斜線＝地面或部分在空中）；空中車道尾端若是「落地偵測缺失」（油門已歸零卻仍算空中，例：log 124 飛行 2 約 6 s 的地面翻覆）畫成琥珀色斜線短柱並進圖例。單擊 → 播放頭（`seekRequested`，絕對 log 秒）；雙擊區塊 → 分析區間（`windowRequested(t0, t1)`）。
- **盤點頁**：12 個能力磚（✓ 訊息齊全／▲ 缺哪些訊息／— 此機型不適用，id 即 `api.ANALYSIS_ID`；磚只說「這份 log 的訊息夠不夠」，不說「這個工具會做這個分析」：振動、垂直、水平、轉換、電池、EKF 估測這個工具沒有對應分析，寫「此工具尚無分析」（○）；訊息齊全但追蹤／馬達頁判定沒有可分析的飛行時，那幾塊改寫「訊息齊全，但沒有可分析的飛行」）、訊息速率長條圖（Hz，對數軸；取樣率低於分析所需者轉琥珀色並畫出所需速率線，門檻與引擎 A 相同）與 log 自己的 FMTU 單位 chip（單位依韌體而定的欄位標琥珀色）。
- **調參頁**＝內嵌既有的 `TuningPanel`（引擎 A，數學不動）。**QuadPlane** 的建議是啟發式草案：頁頂出現橫幅「草案（啟發式，未經證據驗證）」並在參數頁勾選確認之前**停用 .param 匯出**（勾選後可匯出，檔頭註明是草案）；Stage 6 是過渡，數值仍可見（比今天更嚴格，不是更寬鬆）；Stage 10 起「參數」頁的草案區預設隱藏數值、勾選確認才顯示（見 11.4），「調參」頁本身到 Stage 13 前維持原樣。多旋翼與以前完全相同。
- **執行緒與離線**：J1（機型 → 盤點 → 事件切段）在分頁**第一次顯示時**才在背景執行緒啟動（藏著不啟動），逐階段送出部分結果，換 log 取消並作廢舊結果，關閉視窗停止執行緒；一份 log 只有一個 `LogIndex`（`PidSession` 重用 GUI 載入的 `ld.index`，`DataFlashLog.from_index` 包它，不再 `LogIndex.open`）。`ui.pid.worker` 不含 Qt、是離線守衛（`tests/pid_scope.py` 的 `GUI_ENTRIES`）的進入點，`pid_advisor` 只在它的函式內才匯入。
- **時間基準**：所有分析產物與訊號都是**絕對 log 秒**；只有顯示文字減 `t_base`（Hero 62.19 s、log 124 為 8.159 s），換算只發生在 `PidSession.rel/abs/clock`。例如 Hero 的甘特圖在相對 3:31.2（211.2 s）點擊，`seekRequested` 發出絕對 273.4 s。
- **分頁標籤的狀態符號**：●「已分析」（中性灰，沒有缺陷旗標）／▲「注意」（分析器旗標了發現、這頁有限制、指定區間未驗證在空中；原因放 tooltip）／—「不適用」／✗「失敗」。**沒有綠色的「正常」**：一頁沒有旗標不等於飛機沒問題（追蹤頁沒有判定門檻、馬達頁只量不對稱不判定原因）。事件頁：有限制（例如落地偵測缺失）→ ▲；盤點頁：缺訊息或取樣率低於所需 → ▲；Yaw 頁：分析器旗標「擺動」（單一頻率）→ ▲。Yaw 頁啞鈴圖的「● 說得通」只表示模型與實測相符，不是健康，所以是中性色。（判讀頁中止條件格與分層樹的形狀符號刻意不用 ●／—／✗：▲ 判讀起點、○ 未見旗標、◇ 參考值、※ 提示、？ 判不了；判讀頁頂琥珀 chip 的 ▲ 仍是「注意」，見 11.6。）
- **限制**：heli／固定翼／未知機型只偵測並標「不適用」與原因；傾轉／尾座的 QuadPlane 標琥珀色「未驗證」；多旋翼的資料只有一種機體（hexa X），不是調參方向的證據。

### 11.2 GUI：追蹤／馬達／Yaw 證據頁（整合計畫 Stage 9）

內層分頁順序固定：（Stage 10 起最前面多了預設頁「摘要」、最後多了「參數」，見 11.4；之後摘要後面又多了「判讀」，見 11.6）事件｜盤點｜調參｜**追蹤｜馬達｜Yaw**。三個證據頁是 `rate`／`balance`／`yaw` 分析的圖（`ui/pid/pages/{tracking,motors,yaw}.py`，圖在 `ui/pid/charts.py`），**圖上的每個數字都來自分析器的產物或 `SeriesSink`（分析器實際用來算的降採樣陣列），UI 不重算任何指標**；測試逐項斷言圖上的數字等於 JSON 的數字（`rtol=1e-9`）。

- **追蹤頁**：沿用引擎 A 的追蹤圖（目標藍／實際橘／誤差洋紅），上方〔Roll｜Pitch｜Yaw〕與視窗下拉；右欄是頻帶 RMS 分組長條、PID 各項長條（P／I／D／FF RMS、I 均值標記、LIMIT %）與四個指標磚（RMSE、延遲、LIMIT、I 均值）。延遲只有 `lag.reliable` 才給數字（約 1/4 週期加「※運動學」徽章），不可採信寫原因不給數字。sink 沒有 ATT，所以沒有角度層子圖。誤差子圖角落的數字是分析器的 `tracking.rmse`，不是降採樣陣列算的 RMS。
- **馬達頁**：俯視機架圖（圓盤顏色＝`mean_frac` 偏離全部馬達平均、箭頭＝前後／左右／旋向不平衡 µs、指向輸出較高的一側、附 100 µs 比例尺；quad X、hexa X 與 + 框架的幾何取自 `core.vehicle.FRAMES`）、各馬達輸出範圍（最小–最大與平均）、I 項均值、ThO vs ThH。**未知框架**（Octa／Y6／傾轉…）不畫機架圖，只有逐顆長條與「▲ 幾何未查證」chip。預設視窗是最長的 steady_hover。
- **Yaw 頁**：三張疊圖——yaw 誤差與週期標記、誤差自相關（第一谷／峰、本窗與合併 ζ）、串級模型 vs 實測（f_n、ζ 啞鈴、桿脈衝 ω_r 點、模型敏感度格）。證據不足的子圖畫斜線並寫原因：週期數 < 6、沒有 ANG（整頁佔位，原因取自分析器）、桿脈衝 0 次、視窗太短被略過。
- **誠實性（不改分析器輸出）**：(1) 視窗含落地／地面段（log 124 飛行 2 約 6 s 的翻覆，roll／pitch RMSE 因此膨脹約 6 倍）→ 警告 chip（tooltip＝分析器的 `window_note`／`rate.tail_note` 原文）與圖上落地段斜線；(2) 多旋翼整頁標「初步」；視窗內有桿脈衝又偵測到單一頻率時警告「擺動可能來自 N 次桿脈衝」（脈衝激出的暫態與持續振鈴在這份分析裡分不開）；多旋翼串級比對不適用時（沒有單一頻率或 k 不可採信，log 121：k＝105、相關 0.43）f_n／ζ 啞鈴與**敏感度格**灰階＋斜線＋分析器的原因，不是結果；(3) 沒有視窗時顯示分析器真正的原因（`error`／`segment_limitations`，例如地面 log 的「沒有 ARM 也沒有 EV 10／11 解鎖事件」），不是通用句；分析器的字句是為命令列寫的（「請用 --t0/--t1 指定」），頁面層換成 GUI 的操作（「請在左側欄設好起訖…再按〔重新分析〕」，`style.gui_text`，分析器輸出不改）；(4) 使用者指定了區間卻沒有視窗時，原因是「指定區間內沒有解鎖且在空中的區段」，整份 log 的限制（例如沒有 BAT）另起一行「這份 log 的限制」；(5) 指定區間沒有被事件切段的「空中」區間完全涵蓋 → 琥珀色「指定區間（未驗證在空中）」chip 與分頁 ▲（三個證據頁、兩種機型一致；停在地上的區間會畫出怠速 1000 µs 與 +0 µs 的箭頭，看起來像完美平衡）。
- **執行緒**：J2／J3／J4（`advisor-rate`／`advisor-balance`／`advisor-yaw`）在**該頁第一次顯示時**才啟動（藏著、或 J1 的事件切段還沒回來都不啟動），重用 J1 的 `seg`（`segment()` 全程只算一次）與同一個 `LogIndex`；忙碌條顯示「分析中 追蹤」。換 log 作廢，關閉視窗停止。
- **用語與符號**：全頁用「期望」（＝分析器的 target／des）、「實際」、誤差＝**實際 − 期望**，與「調參」頁（引擎 A）同一套；Yaw 頁的誤差曲線顯示時反號（分析器的 yaw 誤差是 DesYaw − Yaw，幅度逐點相同，測試固定）。週期標記只在窗內週期數 ≤ 12 時畫（長窗不畫，週期寫在標題上）；多旋翼視窗內有桿脈衝又偵測到單一頻率時，標題寫「▲ 可能為脈衝暫態」。
- **範圍選擇器**：J1 事件切段到了之後，header 的選單多出 advisor 的預設視窗（QuadPlane 的 `QSTABILIZE 0:01–0:42`、多旋翼的模式名 `LOITER 5:41–10:16`；與 `rate.json` 的視窗同一個函式 `rate.rate_windows`，時間是**相對 log 起點**的 m:ss，與 ARM 項一致）。選到的視窗等於某個證據頁的分析視窗時，該頁的視窗下拉跟著切換。範圍是「自訂」時按〔重新分析〕，證據頁以那個區間重算（手動，不從拖曳去 debounce）。
- **限制**：只有一種多旋翼機體（hexa X）與一份 QuadPlane（Hero）的實飛資料；多旋翼的 yaw 串級模型有效性未驗證，所以頁面標初步。

### 11.3 記憶體、關閉視窗與寫入範圍（第四批審查）

- **換 log 一定釋放舊索引**：證據頁與甘特圖回到佔位時放掉上一份的 `PidSession`（帶整份 `LogIndex`）、profile、事件切段與檢視物件；實測 121 → Hero 之後，沒有重新看每一頁 RSS 曾停在 3.7 GB、N/A 的 log 永遠不釋放。測試：換 log（含三個證據頁都不適用的 log）、`gc.collect()` 之後舊 `LogIndex` 的 `weakref` 必須是 `None`。
- **記憶體預算的範圍**：`G-BUDGET` 的「log 121 全流程 ≤ 4.0 GB」量的是**無頭**流程（`analyze_all`，`tests/tools/reader_budget.py`）。**GUI 行程**另外還有 Qt／matplotlib 基準（約 0.3 GB）與引擎 A（GUI 載入時就會跑，121 上約 0.78 GB），第四批審查實測 log 121 的 GUI 行程峰值 4013 MiB（3.92 GiB；無頭流程 3216 MB），log 124 為 1749 MiB。一份 1 GB 的 log 整檔放在記憶體（`LogIndex` 3.15 GB），所以 4 GB 左右的 RAM 是這個分頁開 1 GB log 的下限；目前沒有針對 GUI 行程的記憶體閘門（已知缺口，不是承諾）。
- **關閉視窗**：`PidPanel.shutdown` 先對所有背景工作發出取消旗標，再用**共用的** 1 s 期限等它們收尾（取消只在階段交界生效；原本各等 1 s，有幾個工作在跑就卡好幾秒）；沒收尾的是 daemon 執行緒，不擋關閉。腳本或測試建立 `MainWindow` 後要 `close()` 再 `deleteLater()` 才結束直譯器（否則 QtWebEngine 偶發 exit 139，`run()` 的正常路徑不受影響）。
- **寫入範圍的測試**：`tests/test_pid_pages_ui.py` 把一次 GUI 流程（載入、J1、所有頁、`set_time`、自訂區間重新分析、匯出 PNG）放進 `audit_guard`（`protect` ＋ `track_writes`），斷言所有寫入都落在宣告的輸出目錄、原始 log 旁邊沒有多任何檔案，合成 log 與真實 Hero 各一個。離線守衛另掃 PID 分頁的 GUI 檔案（`ui/pid/**`、`ui/jobs.py`、`ui/tuning.py`）的 Qt 層級入口：`QtNetwork`／`QtSerialPort`／`QtWebEngine*` 模組與 `QProcess`／`QDesktopServices`／`QNetworkAccessManager`／`QTcpSocket` 等類別（`tests/pid_scope.py` 的 `qt_violations`，變異測試 Z）。


### 11.4 GUI：摘要卡、參數頁與 `pid card`（整合計畫 Stage 10）

內層分頁：**摘要（預設頁）**｜事件｜盤點｜調參｜追蹤｜馬達｜Yaw｜**參數**（`ui/pid/pages/summary.py`、`ui/pid/pages/params.py`；卡片繪圖 `ui/pid_card.py` 與繪圖原語 `ui/card_base.py`，模型 `core/pid_summary.py` 的 `build_summary`）。之後在摘要後面多了判讀頁，見 11.6。

- **摘要卡＝一張 16:9 圖卡**（設計 1600×900；字級隨卡片縮放，改變大小 150 ms 後重畫；**沒有播放游標**）：頁首（結論色條＋形狀、機型圖示、大標 ≤ 30 字、機型／韌體／結論／範圍 chip）、左欄三軸追蹤（RMSE 長條、延遲軌＝0 → `rate.params.max_lag_s`）、中欄主圖（最差的軸、最差視窗中間約 20 s：期望／實際／誤差帶，取自 rate 的 `SeriesSink`）與迷你事件條（解鎖／模式／懸停，白框＝主圖那一段）、右欄檢查清單（≤ 6 列，每列一個量測＋形狀符號＋證據連結：點一列 → 切到那個分析的頁並把播放頭移過去，不重跑引擎 A）、下一步（≤ 3 項量測動作）。文字預算約 350 個非空白字。範圍文字用相對 m:ss（與 `PidSession.span_text` 逐字相同；GUI 與 CLI 一樣）。
- **卡片上的數字一律來自分析器 JSON**：每個數字是一個 `TracedNumber`（JSON 路徑＋重算規則，測試從產物重算比對）；檢查列、大標、下一步裡的數字只能來自它們宣告的數字鍵，其他字句一律不含數字。**卡片上沒有任何參數名稱或參數值**（模型沒有這種欄位；yaw 的 `params_used`、串級模型的輸入與敏感度格都不讀）。N/A 與失敗的列**不搬分析器的原文**（原文可能帶未追溯的數字，例如「請用 --t0/--t1 指定」），只寫「缺 BAT」這種缺哪些訊息或固定字句，原因留在證據頁。
- **檢查清單的判定規則**（Stage 10 新整理的，全部抄自既有頁面或分析器欄位，不發明新門檻；與頁面的對拍有測試）：
  1. **Yaw 擺動**＝沒有被略過的 yaw 視窗中 `ringing.single_tone` 為真的，**扣掉**多旋翼視窗內有桿脈衝的（Yaw 頁的 `pulse_transient`：脈衝激出的暫態與持續振鈴分不開）；有旗標 → ▲，ζ 只在 `pooled.reliable` 時寫（Hero：「ζ≈0.18 · 4/4 窗」；log 124：「0/2 窗」＋「1 窗單頻但有桿脈衝」，**不旗標擺動**）。
  2. **馬達輸出差**＝balance 的 `steady_hover_weighted.imbalance_us.spread_max_minus_min`（沒有就用最長懸停視窗的同一欄）；分析器**沒有判定門檻**，所以畫中性的 ●、不進結論（Hero 273 µs、log 124 55 µs）；幾何未查證時加註。
  3. **空中 LIMIT**＝事件切段的 `pid_limit` 只算姿態三軸的 PID 訊息（高度的 PIQA／PIDA 不算）、`in_flight == 是`、而且不在「落地偵測缺失」的空中尾段內（Hero 唯一的空中 LIMIT 是 PIQA → 0 段；log 124 的 PIDR/P/Y 都在 6 s 翻覆尾段 → 0 段）。
  4. **電池壓降**＝`voltage_sag` 在空中、不在尾段（log 124 有 2 段；Hero 缺 BAT → N/A「缺 BAT」）。
  5. **落地偵測缺失**＝有 `ground_tail_s` 的空中區間 → ▲（log 124「6 s」），註明「落地段內的事件不計」。
  6. **陀螺頻譜**＝只在盤點說缺批次取樣時列 N/A（Hero「缺 ISBH、ISBD」）。
  延遲的「※運動學」徽章與追蹤頁同一條規則（`lag.reliable and near_quarter_period`；Hero 沒有任何一軸觸發，yaw 延遲寫「—」與「不可採信：在搜尋邊界」）。**EKF 檢驗比與震動不在 Stage 10 的卡片上**（仍在事件頁的異常車道）。
  **資料不足時不判 ok**（審查後補的）：事件切段把區段標成「未知（沒有空中證據）」時，空中 LIMIT／電池壓降寫 N/A「無法判斷是否在空中」，不當成 0 段；盤點階段失敗 → 這兩列與頻譜列寫「分析失敗」、結論 fail「分析失敗:盤點」（GUI 與 CLI 一樣）；沒有盤點產物 → N/A「盤點未完成」；有懸停視窗但分析器算不出不平衡 → 「算不出不平衡」（不是「沒有懸停視窗」）。
  **自訂範圍**（header 選「自訂」→〔重新分析〕，rate／balance／yaw 在範圍內重跑，事件切段仍是整份 log）：卡片的範圍字句是「指定區間 · m:ss–m:ss」，所以空中 LIMIT、電池壓降、落地偵測缺失**只算與那個範圍重疊的區段**；馬達列寫「指定區間:見馬達頁」（分析器不判那個區間是不是懸停、也可能停在地上，數字與「未驗證在空中」的警告在馬達頁）。迷你事件條仍畫整份 log（標題寫明）。
- **結論與大標**：只看有判定門檻的列（● 的量測不算）：失敗 ✗ ＞ 有問題 ■ ＞ 注意 ▲ ＞ 未見旗標 ●；**沒有旗標寫「分析器未旗標問題」、chip 是中性的「● 未見旗標」，從不寫「正常」、從不用綠色**；還有分析在跑時寫「分析中」。下一步只放量測動作（「查重心／馬達不對稱 273 µs」「開批次取樣記錄」「同條件再飛一次」…），沒有任何參數名或參數值。header 多一個結論 chip（tooltip＝大標）：如果卡片還缺的證據分析**沒有在跑**（例如一直停在追蹤頁，balance／yaw 只有摘要／報告頁顯示時才啟動；之後判讀頁顯示時也會啟動，見 11.6），chip 不寫「分析中」——沒有旗標時寫中性的「— 未執行」（tooltip 列出哪幾個），已經旗標的結論（失敗／有問題／注意）照常顯示、tooltip 另外列出還沒跑的分析。
- **執行（D1）**：摘要頁是預設頁；它**顯示出來**也會啟動證據分析，而且用證據頁**同一組工作鍵**（之後再看追蹤／馬達／Yaw 頁不重跑）；先跑 rate（第一張卡要它），rate 結束才跑 balance 與 yaw（三個同時跑會互相拖慢），卡片隨結果到達逐步重畫（最多 3 次，藏著時延後）。PID 分頁（外層）藏著時什麼都不啟動。log 124 的第一張卡在分頁顯示後約 3.4 s 出現（測試門檻 6 s）。**模擬資料**（記憶體表格，只有引擎 A）→ 內層頁自動切到「調參」，摘要頁寫出原因；之後載入真的 log 而使用者沒有換頁 → 回到摘要；只有位置來源、沒有 log 欄位的資料，摘要頁寫「沒有 log 欄位」。
- **參數頁**：log 內的調參參數（PARM 最後值，依機型的調參群組分組，標出飛行中變更「改 n 次（首次 m:ss）」）、〔載入 .param…〕（header 或頁內；產物與 CLI `pid params <檔> [--firmware X] [--against B]` 逐位元相同）、〔對照 .param（--against）…〕、檔案 → log 的差異（**方向：相對變化＝(log − 檔案)／|檔案|**，分析器 `paramfile.diff`；橫條圖＋計數 chip）。參數名清單**預設不檢查**（D7：不替 4.6.3 的 log 默默套 874611a 的名單）；選了不同機型家族的名單，照分析器的回報顯示「▲ 名單不適用」與原因。機型還沒偵測完就要求載入的參數檔會排隊；換 log 時參數工作一律作廢。
- **草案區與 D6 的範圍**：參數頁下方是引擎 A 的草案（`ProposalGate`）。**數值隱藏只套用在草案區**（引擎 A 的建議值、變動方向與百分比、時間連結）——QuadPlane 在勾選「我了解這是未查證草案」之前，草案區**沒有任何參數名、數值、百分比、原因或時間**；log 內的參數值與 .param 的差異是事實，照常顯示（頁面上寫明這個範圍）。勾選只對目前這份 log（**每換一份 log 就重設，不存檔**，D5）。閘門取「機型 profile 的閘門」與「引擎 A 自己看出是 QuadPlane（`param_prefix == Q_A_`）的閘門」中比較嚴的（比的是**勾選之後**各自會放寬到哪裡，所以勾選不會讓適用的閘門換成另一個），所以把 Hero 改判成多旋翼仍要勾選、**勾選後才匯出 .param**；改判成固定翼／直升機則一律不提供數值、也不出現勾選框。多旋翼照舊顯示數值（`p_high` 的 `ATC_RAT_RLL_P` 下調）。「調參」頁本身在 Stage 13 之前維持 Stage 6 的行為（橫幅下照常顯示數值）。
- **命令列 `pid card`**：

```powershell
& "C:/Program Files/Python314/python.exe" main.py --cli pid card <log.bin> --png <out.png> [--vehicle copter|quadplane]
```

  寫出恰好 1600×900 的摘要卡 PNG（純 matplotlib Agg，不需要 Qt；`pid_advisor.__main__` 的匯入閉包不變）。模型與 GUI 摘要頁**相同**：`LogIndex.open_dataflash`（只收 DataFlash 檔頭；檔頭不對 → 「不是 DataFlash」，**在任何 pymavlink 呼叫之前**就拒絕，不會走到 `mavlink_connection`）→ `logio.logdata_from_index`（與 GUI 載入同一個 `LogData`，`t_base` 一樣）→ `DataFlashLog.from_index` → `api.analyze_all` → `build_summary`。
  `--png` 先正規化：結尾是 `/`、`\` 或指到既有目錄 → 拒絕（結束碼 2）；不是 `.png` 結尾就補上 `.png`（`card` → `card.png`、`card.jpg` → `card.jpg.png`；一律寫 PNG 位元組），印出的是實際寫出的路徑。正規化後的目錄與其他子指令同一套安全檢查：不可以是 log 所在的目錄、不可以放著原始 DataFlash log（結束碼 2，什麼都不寫）；讀不了 log（含不是 DataFlash、內容損毀）→ 結束碼 2；畫圖失敗 → 1。分析之後的繪圖約 0.1–0.4 s。

### 11.5 GUI：比較、報告、匯出與拖放（整合計畫 Stage 11）

內層分頁最後多了**比較**與**報告**（共 10 頁：摘要｜事件｜盤點｜調參｜追蹤｜馬達｜Yaw｜參數｜比較｜報告；之後在摘要後面多了「判讀」，共 11 頁，見 11.6；`ui/pid/pages/compare.py`、`ui/pid/pages/report.py`，比較的資料模型 `ui/pid/compare_model.py`，匯出的純函式 `ui/pid/exporting.py`）。全部離線、唯讀：不連線、不開子行程、不開外部程式（沒有「開啟資料夾」），也**不輸出任何 .param**。

- **修改前基準（比較頁上方的基準列，D12）**：三種來源——〔設為「修改前」〕（header 或比較頁；目前 log 的追蹤分析結果）、〔載入 rate.json…〕（命令列 `pid rate` 的輸出或之前匯出的）、〔vs 另一份 .bin…〕（在背景工作分析**另一份** log 的追蹤：它自己開索引、跑完就釋放，**不取代目前的 log**；同一個檔再載入一次會重跑）。基準只存 JSON 往返過的純資料（不留 log 的索引），**換 log 之後仍在**，所以流程是：開修改前的 log →〔設為「修改前」〕→ 開修改後的 log → 比較頁按〔比較〕。已經有基準時換基準會先問；換基準、換 log、〔重新分析〕都會清掉舊的比較（頁面、匯出產物、報告那一節）。rate.json 會先驗證：別的分析的 JSON（yaw／balance／segments／compare／inventory／params）、缺鍵的舊格式、壞掉的 JSON、讀不到的檔案，都只顯示一句可讀的原因（檔名開頭），不是 traceback，基準不變。
- **比較本身＝不變的分析器 `compare`**（背景工作，手動按〔比較〕）：依視窗標籤配對、同機型才比，**跨機型（例如 Hero 對 log 124）一律拒絕**並原樣顯示分析器的原因（分頁「—」）。比較頁顯示出來也會啟動目前 log 的追蹤分析（與摘要頁同一組工作鍵，只要 rate）。
- **啞鈴格**：列＝配對的視窗，欄＝Roll／Pitch／Yaw × RMSE／延遲／LIMIT；每格是修改前（灰點）→ 修改後（淺灰點與連線）＋分析器的數字。**箭頭 ↑／↓／→ 是中性符號**（只說變大／變小／相同），沒有顏色語意：絕不從兩個裸數字畫綠色的「改善」。RMSE 的相對差是分析器的值；延遲與 LIMIT 分析器沒有給相對差，GUI 也不算。啞鈴的位置只是各欄除以最大值的畫圖比例，不是指標。
- **條件 chip（每列一行）**：▲ 超過提示門檻的欄位（琥珀，附相對差）、— 未檢查的欄位（任一邊沒有資料，灰；Hero 沒有 BAT，所以「電壓 未檢查」一定出現）、其餘彙成「門檻內 n 項」；有 ▲ 的列另寫「▲ 條件可能不可比」。**「提示欄位以外的重量、風、輸出裕度沒檢查」永遠顯示**（分析器只在報告文字裡寫這句，資料裡沒有，所以比較頁自己補上）。分頁標籤：有 ▲ 條件、手動配對、配不上／排除的視窗、或延遲整欄變灰 → ▲；只有「未檢查」不算 ▲；否則中性的 ●「已分析」。
- **延遲的兩條誠實規則**：(1)「※運動學」徽章沿用追蹤頁的規則（`lag.reliable and near_quarter_period`；分析器的比較結果沒有這個欄位，所以從兩份 rate 結果裡同標籤的視窗讀）；(2) 兩份 rate 的延遲設定（`params.max_lag_s`／`min_target_rms_dps`）不同時，「延遲」與「可採信」的意義不同 → **整欄延遲變灰、不並排**，並以 ▲ chip 寫出原因。例：命令列的 `rate --max-lag 3.0`（`rate_lag3`）當基準、對 GUI 預設 0.5 s 的 rate。GUI 這一階段不提供「用基準的 max_lag 重跑目前的 rate」。
- **配對**：分析器只配同名的視窗。兩邊標籤配不上（例如另一趟飛行的模式名不同）時，結果區不是空頁，而是**自動打開配對編輯器**：每個修改後視窗選要配到哪個修改前視窗或「排除」，〔套用配對〕在 GUI 端把修改後視窗的**副本**改名再交給不變的分析器（兩個修改後視窗配到同一個修改前視窗會被拒絕）；這些列標「手動配對」，產物叫 `compare_manual`（GUI 才有；自動配對的產物 `compare` 與 CLI `pid compare` 相同）。已經自動配對的視窗也能用〔編輯配對〕重配或排除（例如 B1 的近地 `QLOITER` 被自動配到第一趟的近地 `QLOITER`）；〔還原自動配對〕回到同名配對。合併報告的開頭寫出用了哪些手動配對。
- **報告頁（D13）**：長文字唯一的家＝各分析的 Markdown 原文依固定順序串接（盤點、事件切段、追蹤、馬達、Yaw、參數檔、參數檔對 log、比較；每一節與 CLI 的 `<分析>.md` 逐字相同），開頭寫 log、範圍（相對 m:ss）與「尚未包含」的分析；唯讀、等寬的**純文字**（不用 `setMarkdown` 渲染），〔複製〕放進剪貼簿。報告頁顯示出來會啟動全部證據分析。（之後章節最前面多了 GUI 才有的「判讀」一節，見 11.6。）
- **匯出（header 的〔匯出 ▾〕）**：目前頁 PNG（摘要頁＝恰好 1600×900 的摘要卡）、摘要圖 PNG 1600×900（與 `pid card --png` 同一套繪圖）、各分析 JSON／Markdown（一個目錄）、合併報告 .md（＝報告頁的全文）、變更提案草案 .md（`pid_advisor/templates/change_proposal.md`；引擎 A 的建議值受閘門管制——QuadPlane 沒有在參數頁勾選確認時只寫「數值隱藏」的佔位列，勾選後每列附「引擎 A 啟發式、未經證據驗證（發現 @ 時間）」；「基準資料」的範圍寫**引擎 A 實際分析的區間**（「引擎 A 分析區間 m:ss–m:ss」，跟著左側欄／header 的 ARM 選擇），顧問分析範圍另外標明；**沒有 .param**）。每一項都走同一套流程：
  1. 預設目錄＝**專案根目錄**的 `var/pid_advisor/derived/gui_<飛行標籤>_<檔名主幹>/`（沿用命令列 `default_out_dir` 的命名，不看目前工作目錄；通過檢查才建立）；
  2. 對話框選完之後**重新檢查**目標目錄（`check_output_dir`）：不可以是目前 log、載入的參數檔或修改前基準來源所在的目錄，也不可以放著原始 DataFlash log——違反就顯示原因、什麼都不寫；
  3. 存檔名一律補上該類的副檔名（打 `x.param` 會存成 `x.param.md`），所以不可能產生 .param 檔；
  4. 一個確認對話框列出還沒有結果的分析（「下列分析還沒有結果，不會包含：追蹤（分析中）…」——摘要圖、各分析、合併報告這三種會順便啟動還沒跑的證據分析）與**會被覆寫的檔案**，選否就什麼都不寫；
  5. 各分析經 `api.write_files` 寫出，**與 CLI 的 `<分析>.json`／`<分析>.md` 逐位元相同**（`param_vs_log`、`compare_manual` 是 GUI 才有的產物；之後多了 `advice`，見 11.6）；選檔期間換了 log 就放棄並請使用者再匯出一次。
- **拖放（D15）**：把 `.param`／`.parm` 拖到 PID 分頁 → 參數頁載入；`.json` → 比較頁的修改前基準（同樣先驗證、換基準先問）；其他檔案只顯示一行說明（另一份 .bin 請用比較頁的〔vs 另一份 .bin…〕）。分頁裡所有子元件都不收拖放，拖放一律交給面板。
- **主視窗的「存 PNG」（D8）**：PID 分頁存目前那一頁（摘要頁＝1600×900 卡片），目標在原始 log／參數檔的目錄時拒絕並說明；失事分頁存它的 1600×900 摘要圖（`ui/crash.py` 不改）；只有摘要圖、而且還沒有內容的分頁顯示錯誤，不會讓程式中止。
- **header**：〔設為「修改前」〕在目前 log 有追蹤結果（而且有視窗）時才可用；匯出項目依狀態啟用（目前頁 PNG／草案：有 log；摘要圖：有摘要卡；各分析／合併報告：有產物），停用時 tooltip 說明缺什麼——而且是**真正的原因**：模擬資料、沒有 log 欄位、事件切段不適用／失敗、追蹤分析失敗時直接寫原因，不叫使用者去開一個永遠不會有結果的頁（比較頁的結果區同樣顯示「不適用」／「失敗」，報告與匯出確認寫「不適用:…」而不是「未執行」）。〔改判 ▾〕手動改判機型（重跑盤點與事件）；草案閘門另看引擎 A 自己的 QuadPlane 判斷，所以改判不會繞過勾選確認，Hero 仍然不匯出 .param。

### 11.6 GUI：知識庫判讀（判讀頁、規則表、報告的「判讀」一節）

內層分頁在「摘要」之後多了**判讀**（共 11 頁：摘要｜判讀｜事件｜盤點｜調參｜追蹤｜馬達｜Yaw｜參數｜比較｜報告）。它把人工維護的規則表 `pid_advisor/data/advice_rules.json` 套在顧問分析器的產物與摘要卡上，回答「問題落在哪一層、先查哪些 Log 欄位、現在不該做什麼、有沒有命中中止條件、哪些事這個工具判不了」，每條都附出處（知識庫錨點或分析器出處）。評估器 `core/pid_advice.py`（純函式、只用標準庫，不在 `ui.pid.worker` 的匯入閉包裡）、頁面 `ui/pid/pages/advice.py`、接線 `ui/pid/panel.py`。全部離線唯讀；**沒有命令列子指令、沒有黃金母帶**（`advice` 是 GUI 才有的產物，同 `param_vs_log`）。下面的「待決 n」是使用者對實作規劃的決定編號（程式與測試的註解用同一套）。

- **判定在 Python，文字在 JSON**：規則表每條只寫謂詞名稱與參數（`trigger.pred`／`trigger.args`），謂詞是 `PREDICATES` 白名單（`check_status`、`seg_in_flight`、`inventory_missing`、`path_reference`、`steps_absent`、`maneuver_absent`、`kinematic_lag`、`firmware_unverified`、`vehicle_gate`、`always`），**不 eval 任何字串**。觸發優先用摘要卡的 `Check` 狀態（`check_status`），區段判定重用卡片同一組 helper（`core/pid_summary.py` 的 `in_landing_tail`、`_overlaps`），所以判讀與卡片不會互相矛盾。**範圍只有一個來源**：卡片（範圍是「指定區間」時的 `scope_span`）；`evaluate(scope=…)` 只用來核對，和卡片不同就丟 `ValueError`。規則依 `after` 的拓撲順序評估；`when` 看別條規則的結果或卡片結論（`verdict`），依賴的規則還在跑或失敗時改給同樣的判不了（不默默消失）；`trigger.requires` 不符時改成判不了，但謂詞已找到的旗標照樣保留。
- **五種結果**（`OUTCOMES`；畫面上的字是 `OUTCOME_TEXT`）：`flagged`「判讀起點」、`no_flag`「未見旗標」、`reference`「參考值」（並列量測值，不下判定）、`info`「提示」、`cannot_judge`「判不了（原因）」。原因碼 `REASONS`／`REASON_TEXT`：`missing_data` 缺資料、`not_analyzed` 此工具尚無分析、`needs_user` 需你確認、`needs_test` 需要專門的測試飛行、`not_applicable_vehicle` 機型不適用、`pending` 分析中、`stage_failed` 分析失敗。
- **誠實性**：沒跑的分析、盤點缺的訊息、`in_flight` 未知，**一律不給 `no_flag`**（與 11.4「資料不足時不判 ok」同一條規則）；分析失敗優先於產物（失敗的產物也不拿來當參考值）；`cannot_judge` 的判讀字句只用規則表的 `text.cannot`（沒有就不印「判讀」那一行）；只會判不了的規則（固定判不了、`steps_absent`、`maneuver_absent` 的 `present` 是判不了，`_only_cannot`）的 `judgment` 本身就是判不了時的字句，驗證器不准再給 `text.cannot`；**絕不搬觸發時的字句**（`_make_result`；Hero 缺 BAT：不說「空中有電池壓降」）。報告裡判不了的條目照樣列出註、先查、現在不要、需你確認、缺、逐軸、Log 欄位、證據與出處（`_result_md`）；判讀起點附 `user_facts` 時加註「旗標成立，前提需你確認」。
- **機型閘門**（`VehicleGate`）：QuadPlane＋固定升力＋四旋翼框架 →「完整適用（未經飛行驗證）」；缺 PARM（框架推不出來）→ 琥珀色「初步（缺參數，框架未確認）」；傾轉、尾坐、非四旋翼框架 → 只有一句「4+1 判讀不沿用」；**多旋翼 → 整份「判不了（機型不適用）」，寫明「摘要卡的量測仍有效，知識庫判讀不適用」**（待決 5）；固定翼、直升機、未知 → 不提供判讀（「不適用」佔位）。
- **韌體未查證**：`firmware_verified` 與摘要卡同一個取法（rate／segments／yaw／balance，再來是盤點）；未查證時 `ADV:fw-unverified` 是提示（全域加註，不是分析器旗標，所以不是判讀起點），頁頂多一個琥珀色「▲ 韌體未查證」chip，層級含〔874611a〕的每條結果加註「韌體未查證，僅供參考」；已查證時這條不出結果。
- **第一批 20 條＋後加的航向輸出受限，共 21 條**（id 帶 `ADV:` 命名空間，和知識庫 ID 分開）：gate＝`ADV:vehicle-gate` 機型適用範圍、`ADV:fw-unverified` 韌體版本未查證；abort＝`ADV:ABORT-limit` 反覆輸出受限、`ADV:ABORT-sag` 不明壓降、`ADV:ABORT-osc` 明顯振盪（疑似）、`ADV:ABORT-sensor` 感測器或估測異常、`ADV:ABORT-power` 動力或結構異常、`ADV:ABORT-transition` 轉換行為（未解讀）；diagnosis＝`ADV:yaw-limit` 航向輸出受限、`ADV:A-hover-ref` 懸停推力（參考值）、`ADV:R3-kinematic` 外環運動學，不是內迴圈延遲；next_check＝`ADV:R2-excl` 機構造成的航向偏差（排除項）、`ADV:R1-needs-step` 過衝判讀需要階躍、`ADV:C-08-maneuver` 逐軸追蹤需要專門激勵、`ADV:B-spectrum` 濾波判讀需要批次取樣；process＝`ADV:yaw-gain-hold` 航向增益判讀暫緩、`ADV:analyzer-heuristic` 落地段內的事件不計、`ADV:R10` 只和條件相近的架次比、`ADV:not-analyzed` 振動大小、估測品質與其餘各層（此工具尚無分析）、`ADV:headline` 中止規則、`ADV:disclaimer` 免責。
  **中止對應（待決 4）**：卡片的空中 LIMIT → 反覆輸出受限；電池壓降 → 不明壓降；Yaw 單頻擺動 → 明顯振盪（疑似；前提「目視或聽覺有振盪」需你確認）；空中的 EKF 檢驗比偏高／`VIBE.Clip` 增加區段 → 感測器或估測異常；動力或結構固定「此工具尚無分析」；轉換只有 `Trn` 變化 → 提示，有切到固定翼的模式切換 → 判不了。每條中止類的字句都帶「不是飛行指令」。
  **航向輸出受限（2026-11-04 判讀頁待決事項後加）**：`seg_in_flight` 加參數 `pid_axes`（只配 `pid_limit`），只數 Yaw 的 PID 訊息（`detail.message`；訊息名稱與摘要卡同一個取法，`_pid_msgs`）的空中受限區段 → 提示。它不是判讀起點（中止格的「反覆輸出受限」已經是三軸合計的旗標），也不擋下游各層；成立時和 Yaw 擺動旗標一樣經 `ADV:yaw-gain-hold` 灰化 C 層 Yaw（知識庫 R15：先處理 yaw bias 與 yaw 飽和，再談 yaw 增益）。沒有命中而 PID 盤點缺訊息 → 缺資料（不說「未見」）；不知道這個機型的 PID 訊息名稱 → 此工具尚無分析。
  **C-08（使用者 2026-11-04 決定維持）**：三軸都有操作段時是「判不了（需你確認）」——分析器分不出操作段是不是單軸、回中握桿的專門激勵，你飛過就不必再飛；有軸沒有操作段才是「需要專門的測試飛行」。
  **不在第一批**：官方與影片的張力（規則表的 `tensions` 掛點必須是空清單，待決 7）；症狀下拉、勾選清單、提案前提清單（延後，待決 8）。
- **判讀頁只有圖形化元素**（D13 照舊，待決 1：判讀全文、出處與證據數字只在報告頁的「判讀」一節）：頁頂是機型 chip（不是「完整適用」時琥珀色）、韌體 chip、「▲ 免責」chip 與一行看得到的短免責句（待決 6）、結論（`AdviceModel.headline`：有中止類旗標 → 琥珀色橫幅「▲ 建議先停在目前調參階段（不是飛行指令）」；否則「未見中止旗標；首飛程序與目視結果需你確認」，有中止條件判不了時寫出個數，例「未見中止旗標；兩個中止條件判不了，首飛程序與目視結果需你確認」（判不了＝那一列有判不了的規則或沒有規則被評估，只有參考值／提示的不算；個數寫國字，因為模型的文字不准有阿拉伯數字；動力或結構異常固定判不了，所以 QuadPlane 上這一句一定帶個數）；分析還在跑或失敗時各有一句）。
  **中止條件格**＝知識庫 §4 的六個條件（`ABORT_CONDITIONS`）× 硬觸發｜軟證據｜需你判斷｜判不了｜未見旗標，格子只放形狀符號（`OUTCOME_SYMBOL`，報告的「判讀」一節同一套：▲ 判讀起點（不分中止類）、○ 未見旗標、◇ 參考值、※ 提示、？ 判不了；不用分頁標籤的 ●「已分析」、—「不適用」、✗「失敗」，而且全是 Big5 字元、中文字型裡都有，不會印成方塊），分層樹下面一行圖例（`LEGEND`，開頭是「格與樹：」——頁頂琥珀 chip 與「▲ 未驗證條目」的 ▲ 仍是分頁標籤的「注意」，不是判讀起點），「需你判斷」有規則的條件名後面加「（疑似）」。
  **分層樹**（知識庫 R14 的依賴順序，`TREE_STEPS`）：A → 基本懸停 → {懸停工作點、B} → C → D → E → F，H、G 另成「Step 11 後」區塊，**沒有 I 層**；有旗標的上游擋住的節點灰化並寫「暫緩：先處理 X 層」、規則灰化的軸寫「Yaw 暫緩」（`grey_nodes`）、規則表 `not_analyzed_layers`（E、F、G、H）沒有規則的節點寫「尚無分析」（虛線框）。流程與資料品質的結果中，不是判不了的排成一列 chip（`_extras`；第一批是 `ADV:R10`）；琥珀層級的只在它是判讀起點時排成 chip、帶層級標記（例：資料品質規則 `ADV:analyzer-heuristic` 是〔工程〕，成立時是「▲ 〔工程〕落地段內的事件不計」），其餘留在收合裡。「判不了 n 條」（琥珀層級的條目帶層級標記）與琥珀色「▲ 未驗證條目 n 條」**預設收合**；未驗證條目只收別處沒有顯示的〔待驗證〕〔工程〕【推論】結果（頁頂 chip、判不了清單、chip 已經有的不重複；Hero 只剩 `ADV:analyzer-heuristic`）。
- **文字預算、tooltip、點擊**：看得到的文字（收合內容與 tooltip 不算）Hero ≤ 320 個非空白字、多旋翼 ≤ 420，數字只有條數、「Step 11」、「R14」、「4+1」；tooltip **只放短字**（規則標題、結果、層級標記、固定加註、缺的訊息、指向報告頁「判讀」一節的一句），不放 `judgment`／`do_not`。點有證據的中止格列或分層樹節點 → `evidenceRequested`，面板沿用摘要卡的跳轉（`_on_card_evidence`：切到證據頁、跟著視窗、移播放頭，不重跑引擎 A；出處旗標優先、其次參考值／提示）。沒有綠色、不寫結論字；分頁標籤：有判讀起點 → ▲，否則中性的 ●「已分析」，機型不適用 → —。
- **面板接線**：`_build_summary_now` 在 `page_summary.set_model` 之後**同步**呼叫 `_build_advice` → `pid_advice.evaluate(load_registry(), …)`（同一份產物、同一張卡片、同樣的 pending／failed／notes），**在自己的 try/except 裡**：規則表讀不到、驗證失敗或評估丟例外，只讓判讀頁顯示失敗佔位，摘要卡與 header 不受影響。**沒有新的背景工作**；判讀頁顯示出來時用摘要頁同一組工作鍵啟動證據分析（`_chain_kinds`）。摘要卡的每一種佔位（沒有 log、只有位置、模擬資料、J1 失敗、事件切段不適用或失敗、等事件切段、等追蹤）經 `_summary_placeholder` 讓判讀頁換成同一個佔位並放掉舊模型（`_drop_advice`）；摘要卡重建本身失敗時兩頁顯示同一個失敗。`report_missing()`＝`missing_kinds()`，有 log 而沒有判讀時另加「判讀（失敗:…／不適用:…／分析中／未執行）」——判讀全文只在報告裡，缺了一定要說。`advice_model()` 給目前的模型（佔位與失敗時是 None）。
- **報告與匯出**：`PRODUCT_ORDER` 以 `advice` 開頭，所以報告頁與合併報告的第一節就是「判讀」（`to_markdown`：機型、韌體、中止規則、免責、結論；中止條件表；依頁頂、中止條件、分層樹、流程、資料品質分組的判讀全文——判讀、註、先查、現在不要、需你確認、缺、逐軸、Log 欄位、〔官方原文〕、證據數字與 JSON 路徑、出處；「判不了（n 條）」；版本：規則表內容雜湊、規則表檔案 sha256（`registry_file_sha256`）、產生報告時算的知識檔 sha256（`kb_digests`，只讀位元組、不解析；`products(advice=True)`——報告頁、合併報告、各分析匯出——每次重算，和產物裡記的不同就重建「判讀」一節與 `provenance`，判讀模型本身不變；知識檔讀不到（別的程式鎖住、存檔途中被換掉）時保留上一份產物，重建判讀時不印知識檔雜湊，下一次產生報告再讀——版本標記讀失敗不拖垮判讀、報告頁或任何匯出））。`advice.json`＝`AdviceModel` 的 JSON 加 `provenance`（`registry_sha256`、`kb_sha256`）。`GUI_ONLY_STEMS = ('advice', 'param_vs_log', 'compare_manual')`，合併報告開頭與〔匯出 ▾〕的 tooltip 都寫明；「各分析 JSON／Markdown」最前面是 `advice.json`／`advice.md`。`products()` 不含 `advice`（摘要卡的輸入、「有沒有產物」只看分析產物），`products(advice=True)` 才含（報告頁、合併報告、各分析匯出）。摘要圖 PNG（`card_png`）的確認不把「判讀」列為尚未包含（卡片本來就不含判讀）。
- **規則表政策**（`validate_registry`／`registry_problems`；`load_registry` 讀檔時就驗證，不合法丟 `ValueError`，不默默畫出壞判讀）：文字欄位（title／judgment／check_first／do_not／cannot／user_facts／kb_note）**不准有阿拉伯數字**（唯一例外是機型稱呼「4+1」）、**不准點名參數**（`PARAM_NAME_RE`，待決 2；看起來像參數名的 Log 名稱另有白名單）、不准出現來源專案字樣與「正常／通過／健康／安全／可以繼續」（`text_problems`）；Log 欄位只寫在 `log_fields`（`MSG` 或 `MSG.Field`）；`kb_refs` 只存檔名＋錨點（`heading`／`table_first_cell`／`bold_id`／`list_substring`，`find_anchor`），**不存行號**；`external_refs` 只存錨點代號（例 `TP#step-8-yaw-bias`）或影片條目＋時間戳，不抄段落文字與數值；門檻只准 `tag` 官方原文＋`policy` `display_only`，只能配 `path_reference`（與量測值並列、標「條件未確認，不是本專案判準」，**永遠不出旗標**，待決 3）；`kind` 是 abort 的規則要指明 §4 的一個條件並帶「不是飛行指令」；每條至少要有 `kb_refs` 或 `analyzer_refs`；id 唯一、`after` 無環。
- **維護責任（待決 9）**：改知識庫標題或條目 ID 的人，要在**同一個變更**裡同步更新 `advice_rules.json` 的錨點；`tests/test_pid_advice_rules.py` 的錨點一致性測試讀**目前的**知識檔逐條比對 `kb_refs`、外部代號與時間戳、門檻原文、分析器出處，對不上就紅（刻意的）。執行期不解析知識庫 .md。規則表同一個路徑讀成功一次之後就不再讀檔（`_load_cached` 的 `lru_cache`，`load_registry` 與 `registry_file_sha256` 共用）：改了 `advice_rules.json`（包括為了修錨點測試）要重開程式才生效，報告與 `advice.json` 的規則表檔案 sha256 是那時讀到的檔；知識檔雜湊則每次產生報告時重算。
- **Hero 與 log 124**（`tests/test_pid_advice.py`）：Hero 完整適用、韌體未查證；判讀起點只有 `ADV:ABORT-osc`（中止格在「需你判斷」欄；證據 ζ≈0.18 · 4/4 窗在報告的「判讀」一節與摘要卡），連帶 `ADV:yaw-gain-hold` 灰化 C 層 Yaw、`ADV:R2-excl` 只並列參考值；外環運動學 3/4 窗與轉換的 `Trn` 變化是提示；空中 LIMIT、航向輸出受限、感測器區段未見旗標；判不了 6 條（壓降缺 BAT、動力、過衝要階躍、C-08、頻譜缺 ISBH／ISBD、「振動大小、估測品質與其餘各層」）；結論是琥珀色橫幅。log 124（多旋翼）只有機型一條「判不了（機型不適用）」，摘要卡的電池壓降與落地偵測缺失照常是 ▲。
- **測試與閘門**：四個測試檔共 77 項（`test_pid_advice.py` 25、`test_pid_advice_policy.py` 29、`test_pid_advice_rules.py` 12、`test_pid_advice_ui.py` 11）；`tests/tools/gate_baseline.json` 的 `min_passed` 956 → 1029 → 1033（判讀頁待決事項）；`tests/test_pid_integration.py` 把 `core/pid_advice.py` 列進「只准標準庫」的分層清單。

---

## 12. 待使用者確認

- 一次列出的缺漏資訊見 `pid_advisor/README.md`「開始分析前要先拿到的資料」。
- `CLAUDE.md` 的修改提案（只加一段指標）尚未套用，等使用者同意。
- 判讀頁（§11.6）：規劃 S2 驗收第 ⑥ 項（使用者在 GUI 上逐條核對判讀與知識庫原文）尚未進行。其餘九項（C-08 的原因、只有 Yaw 受限的灰化、符號、未驗證條目去重、
  標題與原因同字、圖例、知識檔雜湊的時機、琥珀層級旗標的顯示、有中止條件判不了時的結論字句）已依使用者 2026-11-04 的決定處理，見 §11.6。
