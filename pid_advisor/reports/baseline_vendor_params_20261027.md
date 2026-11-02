# 基準參數檢查：Pioneer、Hero 的原廠參數檔（2026-10-27）

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

> **這不是飛行資料分析。** 輸入只有原廠參數檔（aeroplan-studio 裡的唯讀複本），沒有任何 `.BIN`，也沒有讀過任何一架實機或 HIL 板。
> 檔案只列「原廠改過的值」（差異檔），所以沒列出的參數是「沿用韌體預設」，不是「未知」；但**實機現在的值可能已被改過**，要以從那架讀出的完整 `.param` 為準。
> 下面的數值是**原廠檔裡的值（目前值的候選）**，不是建議值。

| 項目 | Pioneer | Hero |
|---|---|---|
| 原廠檔（4.6.3） | `AIRFRAME_PARAMS/vendor/Pioneer_VTOL_V4.6.3.param`，sha256 `f3098af9…`，242 個參數 | `…/Hero_VTOL_V4.6.3.param`，sha256 `ff346bca…`，126 個參數 |
| aeroplan 換成 4.8 名稱的版本 | `apply/pioneer_full_4.8.param`，sha256 `5adb90a0…`，236 個 | `apply/hero_full_4.8.param`，sha256 `0dc9745c…`，127 個 |
| 目標韌體 | ArduPlane V4.8.0-dev `874611aa`（HIL／SITL）；**實機韌體版本使用者還沒給** | 同左 |

工具：`python -m pid_advisor params <檔> --firmware 874611a`（輸出在 `var/pid_advisor/derived/`，不進版控）。

## 1. 版本與名稱檢查

- **4.6.3 原廠檔不能直接給 874611a 用**：Pioneer 有 44 個、Hero 有 14 個參數是舊名（`Q_P_ACCZ_*`、`Q_ANGLE_MAX`、`Q_LOIT_*`、`Q_WP_*`…，
  其中各含 `ARMING_CHECK`，改成 `ARMING_SKIPCHK`，語意反相）。工具判定「可產生可匯入檔：否」。
- **aeroplan 換好的 4.8 檔對 874611a 全部通過**：Pioneer 236 個、Hero 127 個，都沒有不認識的名字。
- **倍率交叉驗證（獨立來源）**：把改名表的倍率套到原廠檔的值，和 aeroplan 先前自己換算的 4.8 檔逐項比對：
  Pioneer 41 項、Hero 13 項**全部一致，0 項不同**；`ARMING_CHECK 1` ⇒ `ARMING_SKIPCHK 0` 也和原始碼公式一致。
  Pioneer 另有 2 項（`Q_P_ACCZ_FF`、`Q_P_ACCZ_SMAX`）是韌體轉換表與物理等效倍率不一致的項目，原廠值都是 0，結果不受影響
  （44＝41＋2＋`ARMING_CHECK`；Hero 14＝13＋`ARMING_CHECK`）。
- **這次順便補了改名表的缺口**：`ARMING_CHECK` → `ARMING_SKIPCHK` 原本沒收進工具（改名表範圍是 `Q_`／`INS_`）。
  已對 874611a `AP_Arming.cpp:160、195-201、228-257` 讀過後補進（工具現在 50 筆）。
- `BATT_CAPACITY` 不在參數名清單：它屬於被 `BATT_MONITOR` 旗標隱藏的群組（`AP_BattMonitor_Params.cpp:58`），
  清單是在 `BATT_MONITOR 0` 的板上讀回的，所以不是名稱錯。工具現在會標出這類情況。

## 2. 兩機原廠值（874611a 名稱；單位照 874611a）

只列和調參直接相關的群組；固定翼群組與其餘參數在 `var/pid_advisor/derived/full48_*/params.json`。

| 群組 | 參數 | Pioneer | Hero |
|---|---|---|---|
| rate（C） | `Q_A_RAT_RLL_P／I／D` | 0.12／0.1／0.001 | 0.27／0.27／0.004 |
| | `Q_A_RAT_PIT_P／I／D` | 0.18／0.06／0.001 | 0.2／0.1／0.0027 |
| | `Q_A_RAT_YAW_P／I／D` | 0.5／0.2／0.006 | 0.5／0.02／0.001 |
| | `…_FLTT／FLTD`（roll、pitch） | 10／10 | 15／15 |
| | `Q_A_RAT_YAW_FLTE` | 2.5 | 2 |
| 姿態（D） | `Q_A_ANG_RLL／PIT／YAW_P` | 3／6／3 | 7／5／3 |
| | `Q_A_ANGLE_MAX`（deg） | 15 | 20 |
| | `Q_A_INPUT_TC`、`Q_A_THR_MIX_*` | 0.2；MIN 0.1／MAX 0.5／MAN 0.5 | 未列（沿用韌體預設） |
| 濾波（B） | `INS_GYRO_FILTER`（Hz） | 未列（韌體預設，Plane 20，`data/S1.md`） | 30 |
| | notch／FFT／batch sampler／RPM／DShot | **全部未列** | **全部未列** |
| 馬達與推力（A／E） | `Q_M_THST_EXPO` | 0.75 | 0.7 |
| | `Q_M_THST_HOVER`、`Q_M_HOVER_LEARN` | 0.373395、2 | 未列、2 |
| | `Q_M_SPIN_ARM／MIN／MAX` | 0.1／0.15／0.95 | 0.1／0.15／0.95 |
| | `Q_M_BAT_VOLT_MAX／MIN` | 0／0 | 未列 |
| | `Q_M_YAW_HEADROOM` | 30 | 50 |
| 垂直（E） | `Q_P_D_ACC_P／I／IMAX` | 0.03／0.1／0.8 | 未列 |
| | `Q_P_D_VEL_P`、`Q_P_D_POS_P` | 5、1 | 未列 |
| 水平（F） | `Q_P_NE_VEL_P／I／D`、`Q_P_NE_POS_P` | 0.7／0.35／0.17、0.5 | 未列 |
| | `Q_LOIT_SPEED_MS`、`Q_LOIT_ANG_MAX`（deg） | 5、7 | 5、15 |
| 轉換（H） | `AIRSPEED_MIN`／`Q_ASSIST_SPEED`（m/s） | 16／14 | 12／14 |
| | `Q_TRANSITION_MS` | 2000 | 未列 |

## 3. 從原廠檔看得到的事（事實與推論分開）

**事實（檔內看得到）**
1. **Hero 的檔裡沒有任何 `Q_P_*`**：位置控制（垂直與水平）沿用韌體預設，沒被原廠調過。
2. **Pioneer 的 `Q_P_D_ACC_P` 0.03、`_I` 0.1 等於 874611a 的 Plane 預設**（`AC_PosControl.cpp:18-20`）：垂直加速度迴路沒被特別調過。
3. 兩份檔都**沒有任何 harmonic notch、FFT、batch sampler、RPM、DShot 的設定**。
4. Pioneer 的 `Q_M_BAT_VOLT_MAX／MIN` 是 0；官方流程 Step 1 要設推力的電壓補償（見 [`official_docs_notes.md`](../knowledge/official_docs_notes.md) §2 Step 1）。
5. Hero 的 `Q_ASSIST_SPEED` 14 大於 `AIRSPEED_MIN` 12。
6. 兩機 rate 的 P、I、D 差很多（Hero 的 roll 是 Pioneer 的兩倍多），符合機體大小不同；yaw 的 I 差十倍（0.2 對 0.02）。

**推論（沒驗證）**
- 兩機的 `…_FLTT／FLTD` 剛好是 `INS_GYRO_FILTER` 的一半（Hero 30→15；Pioneer 預設 20→10），和官方 Step 3 的做法一致，看起來原廠照官方流程設過。
- 第 3 點代表官方流程 Step 9（無桿量懸停收 notch 資料）還沒做過；**但實機可能已被使用者改過**，要讀實機的完整 `.param` 才知道。
- 第 5 點在 874611a 上，實際離開輔助的空速可能變成 `Q_ASSIST_SPEED`；這是讀程式碼的推論，待 SITL 用 `QTUN.Trn／Ast` 驗證（`knowledge/data/S2.json` 已列為未決）。

## 4. 這份檢查沒有回答的事

- 實機現在的值、韌體版本、是否改過槳或電池：要從那架讀出完整 `.param` 與 `.BIN`。
- 任何「該不該改、改多少」：沒有飛行資料就沒有依據；這份報告不提出任何修改。
- 兩機各自的重量、槳、馬達細節：手冊有互相矛盾的地方（Hero 升力馬達型號、前推槳尺寸），見 `aircraft/*.candidate.yaml`。

## 5. 已更新的專案檔案

- `pid_advisor/scripts/build_renames.py`（補 `ARMING_CHECK`）、`pid_advisor/data/param_renames.json`（50 筆）、`pid_advisor/paramfile.py`（標出被 ENABLE 旗標隱藏的群組）、
  `tests/test_pid_paramfile.py`（兩個新測試）。
