# 參數版本對照：Copter 名稱 ↔ QuadPlane（874611a）↔ 4.6.3／4.7.1

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

| 項目 | 內容 |
|---|---|
| 用途 | 給 QuadPlane PID 調參顧問查「這個參數在我們的韌體上叫什麼、單位是什麼、舊值能不能直接搬」。三件事：(1) 影片與網路教學用的 **ArduCopter 參數名**對到 874611a 的 **QuadPlane 參數名**；(2) 原廠參數檔 **4.6.3**、Pioneer 出廠 **4.7.1** 與 **874611a** 之間的改名與單位換算；(3) 調參會用到的 **DataFlash Log 欄位單位**與 **Plane 模式編號**。**本檔只放名稱、單位、換算與依據，不提供任何 PID 數字建議或初值**；表內的數字都是韌體原始碼裡的預設值或範圍，不是建議值。 |
| 資料來源 | SRC-874（874611a 唯讀原始碼，`//wsl.localhost/Ubuntu-22.04/home/windows-wsl/ardupilot-airframe`）；SRC-874-NAMES（A8 SITL 全表參數名清單 `pid_advisor/data/param_names_A8_874611a.txt`）；SRC-GH-463／SRC-GH-471（GitHub tag `Plane-4.6.3`＝`3fc7011a`、`Plane-4.7.1`＝`dbe79216` 的指定原始檔各 25 個；原始檔沒進 repo，下載當天的 session scratchpad 已不保留，sha256 前 16 碼在 [`data/raw_sha256.txt`](data/raw_sha256.txt)）；原始碼研究資料 S1／S2／S3、renames、pmap_final（原本在 scratchpad，已搬進 repo 的 [`data/`](data/README.md)；檔內殘留的 `…/scratchpad/…` 路徑已失效，要重驗請照「檔名:行號」回原始碼）；DOC-PL（官方 Plane 參數表 latest「V4.8.0 dev」）、DOC-PL463、DOC-PL471（版本化參數頁）；VID-1～VID-6（Chris Rosser 的 ArduCopter 調參影片，只用英文自動字幕，Copter 參數名的出處；條目以同目錄 [`video_notes.md`](video_notes.md) 為準，2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對，字幕未存檔）；PRJ-BASE／PRJ-BOARD-P／PRJ-BOARD-H（本專案 SITL 疊層檔）。來源 ID 的定義在同目錄 [`source_registry.md`](source_registry.md)。 |
| 擷取日期 | **2026-10-26**（原始碼核對、官方網頁抓取、字幕擷取、影片條目的第二輪字幕核對都在這天；官方參數頁 HTTP Last-Modified 為 2026-10-25）。 |
| 版本範圍 | 名稱、單位、預設值一律以 **ArduPlane V4.8.0-dev `874611aa`** 為準（上游基底 `85d417ee`＝2026-04-06 master，加 AeroPlan 機體 preset 補丁；補丁只動 `libraries/SITL`、`AP_HAL/SIMState`、`AP_HAL_SITL`、`AP_Arming`、`Tools/scripts/aeroplan`，調參相關檔與上游逐位元相同）。**與 4.6.3 的差異**：4.7 起 `Q_P_*`、`Q_ANGLE_MAX`、`Q_A_SLEW_YAW`、`Q_A_ACCEL_*`、`Q_LOIT_*`、`Q_WP_*` 一大批改名，單位多半 cm→m、cdeg→deg，部分數值要乘倍率（§3）。**與 4.7.1 的差異**：4.7.1（2026-08-31）比 874611a 的基底**新**；兩者的改名換算表相同，名稱差異只有 jerk 兩個（4.7.1 `Q_P_NE_JERK`／`Q_P_D_JERK`，874611a `Q_P_JERK_NE`／`Q_P_JERK_D`）。**官方 latest 參數頁**比 4.7.1 還新，有 874611a 沒有的參數（§6）。 |
| 狀態 | 名稱、單位、預設、換算倍率：**原始碼證實**（行號在表內）。以下是**未驗證**：所有「實際飛行效果」類敘述（沒有任何一項經過 SITL 或實機讀回）；`Q_P_D_ACC_FF/D_FF/SMAX/PDMX` 的「物理上應乘的倍率」（工程分析）；`INS_HNTCH_OPTS` Quintuple 被夾成 Triple、`*_NTF/NEF`＝8 會落空、`Q_PILOT_SPD_DN` 小數截斷的實際影響（讀碼推論）；HIL 板 O1／C8 映像實際內嵌參數、是否編入 `INS_HNTC3_*`（只看了 build 目錄字串，沒有讀板）；影片 Copter 參數名（ASR 字幕。條目 2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對，見 [`video_notes.md`](video_notes.md) 各條「字幕核對」「ASR 註記」欄；但 ASR 聽錯或作者沒拼出的名稱仍是推定。**多數不是作者唸的，是代理對應的**：V5 作者唸的只有 `PSC_JERK_XY`、`PSC_JERK_Z`、`PILOT_SPEED_UP/DN`、`PILOT_ACCEL_Z`，`LOIT_*`、`PSC_VELXY_*`、`PSC_POSXY_P`、`WPNAV_*` 全是代理對應；V1 作者唸的只有 `INS_FAST_SAMPLE`、`INS_GYRO_RATE`、`INS_LOG_BAT_OPT`，`FRAME_*`、`MOT_*`、`INS_LOG_BAT_CNT/MASK`、`LOG_BITMASK` 是代理對應；V3 的 `ATC_*` 全是代理依 MP 欄位對應，`LOIT_ANG_MAX` 本輪改標代理對應；V4 的 `PSC_VELZ_*`、`PSC_ACCZ_FF/D_FF` 是代理對應；V2 只有 V2-02、V2-03、V2-06 的 ASR 註記逐名寫明，其餘沿用第一輪的整段判定。逐名標記與判定規則見 §1.3）；874611a 樹裡 Copter 的新名只核對了本檔列出的幾組轉換表。 |
| 證據標記 | 〔原〕874611a 原始碼行號直接可見｜〔原463〕〔原471〕該版 GitHub 原始檔｜〔build〕874611a 樹 `build/` 下的生成檔或二進位字串｜〔官〕官方文件｜〔影〕影片內容（ASR 字幕的整理者轉述，以 `video_notes.md` 的條目為準，寫成〔V2-65 48:28〕這種「條目編號＋時間戳」；指作者明確說明的做法或主張）｜〔影：作者唸〕Copter 參數名是作者口頭唸出的（ASR 拼法走樣時由代理還原正式拼寫）｜〔影：代理對應〕作者只講功能或 Mission Planner 畫面欄位，或 ASR 走樣到要靠代理推定，參數名是代理對應的，**不是作者說的**｜〔專〕本專案檔案｜〔推〕讀碼推論或工程分析，未實測｜〔待驗〕待驗證假說。驗證狀態欄只用三種：**原始碼證實**／**僅官方文件**／**未驗證**。 |
| 著作權 | 字幕全文不在 repo，也沒有存成任何檔案；影片部分只寫參數名＋時間戳＋整理者轉述，少數地方為了辨識參數保留 ASR 誤聽的片段或少於 10 個英文字的短語。官方文件（CC BY-SA 3.0，© ArduPilot Dev Team）只轉述並附 `URL#anchor`。 |
| 數字政策 | 本檔的數字只有三種，都**不是本專案的建議值**：(1)〔韌體預設〕874611a（或 4.6.3／4.7.1 原始檔）的預設值、範圍、單位與換算倍率，附「檔名:行號」——是韌體預設，不是建議值；主表的「韌體預設」欄、§4 的舊預設都屬這類。(2)〔官方文件原文〕官方頁面寫的範圍、單位或說明，附頁面錨點；調參頁另附 wiki commit（見 [`official_docs_notes.md`](official_docs_notes.md) §1），全參數表由原始碼自動產生、沒有 wiki commit，標「官方原文，全參數表」——是官方給的範圍／起點／公式，不是本專案的建議值，套用前要確認目標韌體版本與機體。(3)〔專〕本專案檔案的現況值（原廠參數檔、HIL 內嵌預設、SITL 疊層檔），只用來說明舊名殘留與換算，不是建議值。**影片作者設定的 PID／濾波／限制數值不記**，只記做法（例如作者版本的 `ANGLE_MAX` 以 centidegree 計）；作者的判讀經驗門檻本檔沒有用到，要查請看 `video_notes.md`（那裡標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」）。本專案的建議值只能在有實機 Log 之後、經 change_proposal 由使用者批准，本檔不提出。 |
| 機型假設 | 一般 4+1 QuadPlane（四顆固定升力馬達＋一顆前推；非尾坐、非傾轉），**工作假設，待使用者確認**。專案紀錄：Pioneer（翼展 3.2 m、12S、22 吋升力槳）、Hero（翼展 2.18 m、6S、15 吋升力槳）；板上 `Q_FRAME_CLASS` 1、`Q_FRAME_TYPE` 1、`Q_TILT_ENABLE` 0、`Q_TAILSIT_ENABLE` 0。 |
| 機器可讀版 | [`data/pmap_final.json`](data/pmap_final.json)（同一批資料，只收有原始碼依據的項目；原本在產生當天的 session scratchpad，已搬進 repo，見 [`data/README.md`](data/README.md)；產生腳本沒有進 repo）。欄位定義見 §10。工具用的精簡改名表是另一份（`pid_advisor/data/param_renames.json`，49 筆），見 §10.1。 |
| 相關檔 | 工作手冊 [`docs/pid_advisor.md`](../../docs/pid_advisor.md)（§6 控制分層 A–I、§8 版本防呆）；同目錄 [`video_notes.md`](video_notes.md)（影片條目全文）、[`official_docs_notes.md`](official_docs_notes.md)、[`quadplane_tuning_rules.md`](quadplane_tuning_rules.md)。 |

---

## 0. 先講結論（最常踩的 12 件事）

1. **不是所有 Copter 參數都只是加 `Q_`。** 姿態是 `ATC_`→`Q_A_`、馬達 `MOT_`→`Q_M_`、位置控制 `PSC_`→`Q_P_`、loiter `LOIT_`→`Q_LOIT_`、航點 `WPNAV_`（874611a 樹的 Copter 已改 `WP_`）→`Q_WP_`；`ANGLE_MAX`→`Q_A_ANGLE_MAX`；`PILOT_ACCEL_Z`（Copter 874611a 是 `PILOT_ACC_Z`）→`Q_PILOT_ACCEL_Z`。§1、§3。〔原〕
2. **4.6.3 → 874611a 的垂直加速度增益要 ×0.1、IMAX ×0.001**：`Q_P_ACCZ_P/I/D`→`Q_P_D_ACC_P/I/D`（舊版輸入 cm/s²、輸出再乘 0.001；新版輸入 m/s²、輸出直接是油門）。照抄＝增益 10 倍。〔原：`PSC:1880-1891`、`PSC:1910-1917`；〔原463〕`PSC:1043-1044`〕
3. **cm→m、cdeg→deg 一律 ×0.01**：`Q_ANGLE_MAX`、`Q_A_SLEW_YAW`、`Q_A_ACCEL_*_MAX`、`Q_LOIT_*`、`Q_WP_*`、`Q_P_VELZ/VELXY_IMAX`。照抄 `Q_A_ANGLE_MAX 1500` 會被 PreArm 擋（10–80）。〔原〕
4. **韌體只在開機時、從 EEPROM 舊鍵自動換算一次**；用名稱寫入（載入 .param、`PARAM_SET`、SITL `--defaults`、內嵌 defaults）完全不換算。874611a 收到舊名 `PARAM_SET` 回 `MAV_PARAM_ERROR_DOES_NOT_EXIST`（`libraries/GCS_MAVLink/GCS_Param.cpp:279-282`），defaults 檔裡的舊名被靜默略過（`libraries/AP_Param/AP_Param.cpp:2366-2380` 是 defaults 檔／SITL `--defaults`，`:2566-2579` 是內嵌區；兩處都只在 ENABLE_DEBUG 版才印訊息）。〔原〕
5. **韌體自己的轉換表有瑕疵**：`Q_P_ACCZ_FF/D_FF/SMAX/PDMX` 只改名不縮放（×1），但參數說明寫 FF 要 ×0.1。兩機原廠值都是 0，目前無影響；非 0 時要人工核對。〔原＋推〕
6. **jerk 三版三種名字**：4.6.3 `Q_P_JERK_XY/Z`、4.7.1 與官網 latest `Q_P_NE_JERK`／`Q_P_D_JERK`、874611a `Q_P_JERK_NE`／`Q_P_JERK_D`。照官網或 4.7.1 .param 的名字寫進 874611a 會失敗。〔原＋原471＋官〕
7. **Plane 改了一批預設**（`QP:581-607`）：`Q_A_RAT_RLL/PIT_P`、`_I` 0.135→0.25、`_FLTD` 20→10、三軸 `_SMAX` 0→50、`Q_A_RATE_*_MAX` 0→75、`Q_A_ACC_R/P/Y_MAX` 1100/1100/270→400/400/100、`Q_M_SPOOL_TIME` 0.5→0.25 等。網路教學與 Copter 文件的「預設值」多半是函式庫（Copter）預設。這裡的數字都是韌體預設，不是建議值。〔原〕
8. **同名但預設改了**：`Q_A_INPUT_TC` 的 Plane 預設 4.6.3 是 0.2、874611a／4.7.1 是 0.15；板上若從沒存過這個參數，刷韌體後就會變。〔原＋原463〕
9. **LOG_BITMASK 的位元表 Plane 與 Copter 不同**（例如 Copter bit12 是 PID、Plane bit12 是 Camera；Plane 沒有獨立 PID 位元）。影片給的 Copter 勾選法不能照數值抄。〔原：`ArduPlane/defines.h:102-121`、`ArduCopter/defines.h:94-115`〕
10. **QAUTOTUNE（模式 22）只有 SITL 編入**；HIL 板 C8／O1 映像沒有，板上能用的是 `QWIK_*`（AP_Quicktune）。`Q_A_LAND_*_MULT` 在 Plane 存在但沒有作用（只有 Copter 呼叫 `landed_gain_reduction`）。〔原＋build〕
11. **Log 單位陷阱**：`RATE` 是 deg/s、主迴圈頻率、不受 LOG_BITMASK 控制；`PIQR/PIQP/PIQY` 是 rad/s、跟 ATT 頻率；`RATE.ADes/A` 的 FMTU 標 cm/s²，實際寫 m/s²（上為正）；`PIQA` 是 NED 下為正。§7。〔原〕
12. **官網 latest 參數表不是 874611a**：表上有 `Q_YAW_RATE_MAX`（874611a 只剩註解、參數早已搬到 `Q_PLT_Y_RATE`）、`RLL2SRV_ACCEL`／`PTCH2SRV_ACCEL`、`INS_HNTCH_ESCMSK`（874611a 都沒有），NTF／NEF 範圍寫 0–8（874611a 是 1–8）。§6。〔原＋官〕

---

## 1. 讀法

### 1.1 原始碼路徑縮寫（路徑相對於 SRC-874 樹；前綴 `463:`／`471:` 表示該版 GitHub 檔）

| 縮寫 | 檔案 |
|---|---|
| `ATT` | `libraries/AC_AttitudeControl/AC_AttitudeControl.cpp`（`ATT.h`＝同名 .h） |
| `ATTM` | `libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp`（`ATTM.h`＝同名 .h） |
| `PSC` | `libraries/AC_AttitudeControl/AC_PosControl.cpp` |
| `QP` | `ArduPlane/quadplane.cpp`（`QP.h`＝`ArduPlane/quadplane.h`） |
| `PLP` | `ArduPlane/Parameters.cpp` |
| `COP` | `ArduCopter/Parameters.cpp` |
| `MOT` | `libraries/AP_Motors/AP_MotorsMulticopter.cpp` |
| `INS` | `libraries/AP_InertialSensor/AP_InertialSensor.cpp`（`INSB`＝`AP_InertialSensor_Backend.cpp`） |
| `BS` | `libraries/AP_InertialSensor/BatchSampler.cpp` |
| `HN` | `libraries/Filter/HarmonicNotchFilter.cpp` |
| `FFT` | `libraries/AP_GyroFFT/AP_GyroFFT.cpp` |
| `PID` | `libraries/AC_PID/AC_PID.cpp` |
| `LOI`／`WPN` | `libraries/AC_WPNav/AC_Loiter.cpp`／`AC_WPNav.cpp` |
| `RC`／`PC`／`YC` | `libraries/APM_Control/AP_RollController.cpp`／`AP_PitchController.cpp`／`AP_YawController.cpp` |
| `SCH` | `libraries/AP_Scheduler/AP_Scheduler.cpp` |
| `TECS` | `libraries/AP_TECS/AP_TECS.cpp` |

### 1.2 影片代號與時間戳

影片引用寫成〔V3-05 04:04〕：前半是同目錄 [`video_notes.md`](video_notes.md) 的條目編號，後半是該條目的起點，並連到影片該秒。條目時間戳 2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對：起點或終點和字幕段落差超過 15 秒的已更正，所以和字幕最多可能差約 15 秒（字幕未存檔）。Copter 名稱欄引用的是**該名稱被唸出**（作者唸）或**該功能／MP 欄位被講到**（代理對應）的條目；條目的 ASR 註記另記了名稱被聽到的時刻時，寫成「ASR 在 mm:ss 作 …」；同一功能另有原理段時以「原理在…」「煞停過程…」等註明。第二輪沒有剔除任何條目（`video_notes.md` 狀態列：0 條剔除），本檔引用的條目都還在；第二輪改了時間戳的條目，本檔已同步。影片是 ArduCopter，作者沒說韌體版本（第二輪核對時 V2、V4 確認字幕全片沒提），參數名是 4.6 以前的 Copter 命名（整理者依參數名推論）。

| 代號 | 影片 |
|---|---|
| V1 | [Part 1 - Hardware and Setup](https://www.youtube.com/watch?v=4pkSnBqA_m4) |
| V2 | [Part 2 - Gyro Filters](https://www.youtube.com/watch?v=qiA7bCsXBFg) |
| V3 | [Part 3 - PIDs](https://www.youtube.com/watch?v=9laDDE3tv-g) |
| V4 | [Part 4 - Throttle Controller](https://www.youtube.com/watch?v=PTUjHXT0M4Q) |
| V5 | [Part 5 - Autonomous Navigation](https://www.youtube.com/watch?v=oG2sWS6ig0M) |
| V6 | [Ardupilot tuning course for Multicopters](https://www.youtube.com/watch?v=nIgLfvyRhKk)（課程總覽，沒有唸參數名，本檔沒有引用） |

### 1.3 主表欄位

- **Copter 名稱**：影片時代的名稱，逐名標〔影：作者唸〕或〔影：代理對應〕＋條目編號與時間戳；若 874611a 樹裡同一函式庫有 Copter 新名，寫「→ 新名〔原〕」。「—」表示影片沒提。判定依 [`video_notes.md`](video_notes.md) 各條的「影片中的 Copter 參數」「ASR 註記」欄；這兩欄 2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對（字幕未存檔，本檔沒有再逐字回查）。第一輪依據的擷取代理轉述筆記已不保留，不再當出處。各支影片的規則：
  - **V1、V5**：照 ASR 註記逐名判定。寫「ASR 片段…已修正為參數名」或「作者唸的名稱」的標作者唸（V1 `INS_FAST_SAMPLE`、`INS_GYRO_RATE`、`INS_LOG_BAT_OPT`；V5 `PSC_JERK_XY`、`PSC_JERK_Z`、`PILOT_SPEED_UP/DN`、`PILOT_ACCEL_Z`）；寫「代理推定」「整理者推定」「代理依發音對應」的標代理對應。V5 作者唸的參數名多經 ASR 嚴重走樣（例如 "Lit max"、"PSC_XY_PF"、"wpn nav_"），走樣後由代理推定的一律算代理對應。
  - **V3**：`ANGLE_MAX`、`PSC_ANGLE_MAX` 算作者唸（[V3-47](video_notes.md#v3-47)：作者在 Full Parameter List 設這兩個，並明說他版本的 `ANGLE_MAX` 以 centidegree 計）。`ATC_RAT_*`、`ATC_ANG_*`、`ATC_ACCEL_*` 算代理對應：作者講的是 Mission Planner Extended Tuning 的欄位（Rate Roll P、Stabilize Roll P、Accel Max），第二輪 ASR 註記也寫明作者沒有唸出參數名（[V3-05](video_notes.md#v3-05)、[V3-13](video_notes.md#v3-13)）或用的是 MP 介面名稱（[V3-43](video_notes.md#v3-43)）。Loiter 傾角上限（[V3-48](video_notes.md#v3-48)）第一輪依轉述筆記標作者唸；第二輪 ASR 註記只確認作者講的是這個功能、名稱 `LOIT_ANG_MAX` 由整理者給出，本檔改標代理對應。
  - **V4**：ASR 聽得出名稱的（[V4-31](video_notes.md#v4-31) "psc_posz_p"、[V4-07](video_notes.md#v4-07) "PSC ACCZ_PI and D"）算作者唸；前綴走樣（[V4-25](video_notes.md#v4-25) "PSC_P"／"PSC vezcore"）或作者只講項目名（FF、D_FF、誤差濾波、D 濾波；[V4-05](video_notes.md#v4-05)、[V4-25](video_notes.md#v4-25)）而由整理者補全名的，算代理對應。第二輪 ASR 註記確認這些推定成立（作者都沒有逐字拼出名稱）。
  - **V2**：`video_notes.md` 的 V2 條目沒有逐名寫「作者唸／代理對應」。第二輪 ASR 註記明寫的只有三處：[V2-02](video_notes.md#v2-02) `INS_LOG_BAT_CNT`、[V2-03](video_notes.md#v2-03) `INS_LOG_BAT_MASK` 是整理者由 MP FFT Setup 頁的欄位推定（標代理對應）；[V2-06](video_notes.md#v2-06) `INS_LOG_BAT_OPT` 是作者在全參數表直接念出（標作者唸）。其餘沿用第一輪的整段規則（ASR 裡的參數名是口語拼法、正式拼寫由代理依 874611a 還原 ⇒ 條目直接寫出的名稱標作者唸），**沒有逐名核對**，可靠度低於 V1／V5。
- **4.6.3 名稱**：只在和 874611a 不同時填；「—」＝同名。
- **韌體版本**：「三版同名」＝4.6.3、4.7.1、874611a 同名；「4.7 起」＝4.7.1 與 874611a 用此名、4.6.3 用舊名。
- **尺度／換算**：舊值→新值要乘的數；「×1」＝數值照搬。
- **韌體預設**：`lib`＝函式庫預設（Copter 也用這個）；`Plane`＝Plane 的覆寫。範圍寫在單位欄括號裡（`@Range`）。兩者都是韌體預設與韌體範圍（附檔名:行號），**不是建議值**。

### 1.4 參數名清單（SRC-874-NAMES）的限制

`pid_advisor/data/param_names_A8_874611a.txt`（1545 個名稱）是在 **A8 SITL、`Q_ENABLE=1`** 下用 `PARAM_REQUEST_LIST` 讀回的全表（Pioneer／Hero 兩趟聯集，來源與 sha256 寫在檔頭），只含**讀回當下看得到**的參數：

- **ENABLE 旗標關閉時隱藏的群組不在清單裡**。例：清單只有 `BATT_MONITOR`、`BATT2_MONITOR`…`BATT9_MONITOR`，沒有其他 `BATT_*` 子參數（`BATT_MONITOR` 帶 `AP_PARAM_FLAG_ENABLE`，`libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:58`；讀回當時推定是 0，因為清單沒有任何子參數）；`INS_HNTCH_*`／`INS_HNTC2_*`／`INS_HNTC3_*` 只有 `_ENABLE`（`libraries/Filter/HarmonicNotchFilter.cpp:66`）；`FFT_*` 只有 `FFT_ENABLE`（`libraries/AP_GyroFFT/AP_GyroFFT.cpp:70`）。〔原〕
- ⇒ **「不在清單」不等於「不存在」**。判斷一個名字在 874611a 有沒有，要回原始碼的 `var_info`（`AP_GROUPINFO*`／`AP_SUBGROUP*`）確認。本檔標「874611a 沒有」的項目（§3.1 `INS_HNTCH_ESCMSK`、§3.8 `RLL2SRV_ACCEL`、§6）都是查 var_info 的結果，不是只查清單。
- 反過來，「在清單」也不等於「HIL 板上有」：清單來自 SITL 映像，例如 `Q_AUTOTUNE_*` 在清單裡，但 QAUTOTUNE 只在 SITL 編入（§3.9）。
- 本專案的 SITL 疊層預檢用這份清單逐名比對，被旗標藏起來的名字只放行 `vtol_hil/sitl/gated.py` 列出的群組（`MNTn_*`、`TERRAIN_*`、`SIM_GPS2–4_*`、`SIM_IMUTn_*` 等）；`INS_HNTCH_*`、`FFT_*`、`BATT_*` 的子參數不在那份名單，寫進 overlay 層推定會被當成不認識的名字擋下〔專＋推：讀 `gated.py`，沒有實際跑預檢〕。

---

## 2. 群組前綴與編譯差異（Copter ↔ QuadPlane）

| 功能 | Copter 群組（874611a 樹） | QuadPlane 群組（874611a） | 依據 |
|---|---|---|---|
| 姿態／角速度 | `ATC_`（`COP:383`） | `Q_A_`（頂層獨立群組 `k_param_q_attitude_control`=108，**不在** `Q_` 底下） | `PLP:816-822`〔原〕 |
| 位置控制器 | `PSC`（`COP:387`；子名稱自帶底線，例 `_D_POS_`） | `Q_P`（`QP:37` `AP_SUBGROUPPTR(pos_control, "P", 17…)`） | 〔原〕 |
| Loiter | `LOIT_`（`COP:373`） | `Q_LOIT_`（`QP:308`） | 〔原〕 |
| 航點 | `WP_`（`COP:369`；影片時代是 `WPNAV_`） | `Q_WP_`（`QP:68`） | 〔原〕 |
| 馬達 | `MOT_`（`COP:459`） | `Q_M_`（`QP:17-19`） | 〔原〕 |
| 機架 | `FRAME_CLASS`／`FRAME_TYPE` | `Q_FRAME_CLASS`（預設 1，`QP:152`）／`Q_FRAME_TYPE`（預設 1，`QP:159`） | 〔原〕 |
| 陀螺濾波、陷波、FFT、批次記錄、通用濾波器 | `INS_`、`INS_HNTCH_`/`HNTC2_`/`HNTC3_`、`FFT_`、`INS_LOG_BAT_`、`FILTn_` | **同名**（函式庫共用） | `PLP:858`；`INS:555-590`；`AP_Vehicle.cpp:44、256`〔原〕 |

編譯期就不同的函式庫預設（同一份程式碼，依載具分支）：

| 項目 | Copter／Sub | Plane | 依據 |
|---|---|---|---|
| `*_INPUT_TC` 預設 | 0.10（Crisp） | 0.15（Medium） | `ATT:9-19`〔原〕 |
| 最小限制傾角 | 10° | 5° | `ATT:12、17`〔原〕 |
| 角速度迴圈在姿態之後跑（`AFTER_RATE_CONTROL`） | 1 | 0（Plane 先跑姿態再跑角速度，角速度迴圈讀 AHRS 最新陀螺） | `ATT:13、18`；`ATT:229-243`〔原〕 |
| `SCHED_LOOP_RATE` 預設 | 400 | 50；`Q_ENABLE=1` 時改 300 | `SCH:43-47`；`PLP:1365-1370`〔原〕 |
| `INS_GYRO_FILTER`／`INS_ACCEL_FILTER` 預設 | 20／20 | 20／20 | `INS:61-71`〔原〕 |

> 更正：[`data/S3.json`](data/S3.json) 的 `SCHED_LOOP_RATE` 條目把預設寫成 400（`default_lib` 400、`default_plane_override` 無）。重讀 `SCH:43-47`，400 只給 Copter／Heli／Sub，其他載具是 50；QuadPlane 由 `PLP:1365-1370` 改成 300。HIL 內嵌預設與本專案 t6 層都設 200（`build/CubeBlack/processed_defaults.parm`、`vtol_hil/sitl/data/wsl_copy/parm/t6/d_board_rates.parm:1`）〔build＋專〕。

---

## 3. 主表（依控制分層）

### 3.1 濾波（手冊代碼 B）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 陀螺低通 | `INS_GYRO_FILTER`〔影：作者唸 [V2-65 48:28](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s)；低通原理在 [V2-33 20:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1246s)〕 | `INS_GYRO_FILTER` | — | 三版同名 | Hz（0–256） | ×1 | 20 | `INS:341-347`；處理鏈 `INSB:219-265`（陷波 #1→#2→#3→低通） | 原始碼證實 |
| 加速度計低通 | — | `INS_ACCEL_FILTER` | — | 三版同名 | Hz（0–256） | ×1 | 20 | `INS:349-355` | 原始碼證實 |
| 快速取樣 IMU | `INS_FAST_SAMPLE`〔影：作者唸 [V1-39 31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s)，ASR 作 "ins fast sample"〕 | `INS_FAST_SAMPLE` | — | 三版同名 | bitmask | ×1 | 依 hwdef：CubeBlack 5、CubeOrangePlus-SimOnHardWare 7（未定義時 1） | `INS:53-55、546-551`；`build/*/hwdef.h` | 原始碼證實（HIL 模擬 IMU 上的實效未驗證） |
| 陀螺取樣率 | `INS_GYRO_RATE`〔影：作者唸 [V1-39 31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s)，ASR 作 "in(s) gyro rate"〕 | `INS_GYRO_RATE` | — | 三版同名 | 列舉（0＝1 kHz、1＝2 kHz…）；要重開機 | ×1 | H7／F7＝1，其他＝0（CubeBlack F427＝0、Orange+ H757＝1） | `INS:85-89、592-598` | 原始碼證實（HIL 上實效未驗證） |
| 諧波陷波器組 | `INS_HNTCH_ENABLE`〔影：作者唸 [V2-07 04:01](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=241s)〕、`INS_HNTC2_ENABLE`〔影：作者唸 [V2-56 40:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2426s)〕 | `INS_HNTCH_*`、`INS_HNTC2_*`、`INS_HNTC3_*` | 4.6.3 官方表只有 HNTCH／HNTC2 | HNTC3：4.7.1／latest 官方表與 874611a A8 清單有；HNTC4 預設不編入 | 旗標（AP_PARAM_FLAG_ENABLE） | ×1 | 0；設 1 後子參數才出現，濾波器在 init 配置（啟用後要重開機，〔推〕） | `HN:61-66`；`INS:579-589`；`AP_InertialSensor_config.h:65-69` | 原始碼證實（C8／O1 有 HNTC3 是 build 字串推定） |
| 陷波中心頻率 | `INS_HNTCH_FREQ`〔影：作者唸 [V2-44 31:02](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1862s)〕 | `INS_HNTCH_FREQ`（HNTC2／3 同） | — | 三版同名 | Hz（10–495） | ×1 | 80 | `HN:68-74` | 原始碼證實 |
| 陷波頻寬 | `INS_HNTCH_BW`〔影：作者唸 [V2-44 31:02](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1862s)〕 | `INS_HNTCH_BW` | — | 三版同名 | Hz（5–250） | ×1 | 40 | `HN:76-82、176-197` | 原始碼證實 |
| 陷波深度 | — | `INS_HNTCH_ATT` | — | 三版同名 | dB（5–50） | ×1 | 40 | `HN:84-90` | 原始碼證實 |
| 要陷的諧波 | `INS_HNTCH_HMNCS`〔影：作者唸 [V2-08 04:29](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=269s)〕 | `INS_HNTCH_HMNCS` | — | 三版同名（儲存寬度 INT8→INT32，韌體自動轉，`HN:531-534`） | bitmask（bit0＝基頻）；要重開機 | ×1 | 3 | `HN:92-113` | 原始碼證實 |
| 動態追蹤參考 | `INS_HNTCH_REF`〔影：作者唸 [V2-60 44:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2664s)〕 | `INS_HNTCH_REF` | — | 三版同名 | 0–1；要重開機 | ×1 | 0 ⇒ **不動態更新**，固定在 FREQ | `HN:115-121`；`libraries/AP_Vehicle/AP_Vehicle.cpp:850-855` | 原始碼證實 |
| 追蹤來源 | `INS_HNTCH_MODE`〔影：作者唸 [V2-09 04:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s)〕 | `INS_HNTCH_MODE` | — | 三版同名 | 列舉 0–5 | ×1 | 1（油門）；QuadPlane 的油門追蹤只看升力馬達推力輸出 | `HN:50-55、123-129`；`AP_Vehicle.cpp:813-837` | 原始碼證實 |
| 陷波選項 | `INS_HNTCH_OPTS`〔影：作者唸 [V2-10 05:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=326s)〕 | `INS_HNTCH_OPTS` | — | bit6 Quintuple：874611a 與 latest 有，4.6.3 官方表沒有 | bitmask；要重開機 | ×1 | 0 | `HN:131-137`；`Filter/HarmonicNotchFilter.h:110-118` | 原始碼證實（Quintuple 被 `HN:213` 夾成 Triple 屬〔推〕未驗證） |
| 低頻下限比例 | `INS_HNTCH_FM_RAT`〔影：作者唸 [V2-60 44:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2664s)〕 | `INS_HNTCH_FM_RAT` | — | 三版同名 | 0.1–1.0 | ×1 | 1.0 | `HN:139-144、285-325` | 原始碼證實 |
| 陷波 ESC 遮罩 | — | **874611a 沒有** | 4.6.3 也沒有 | 只在官網 latest | — | — | — | `HN` 的 var_info 沒有 `ESCMSK`（本次 grep）；[DOC-PL#ins-hntch-escmsk](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-escmsk) | 僅官方文件 |
| 機上 FFT | `FFT_ENABLE`〔影：作者唸 [V2-23 14:32](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=872s)；Dynamic FFT 原理在 [V2-22 13:07](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=787s)〕、`FFT_MAXHZ`〔影：作者唸 [V2-24 15:07](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=907s)〕、`FFT_MINHZ`〔影：作者唸 [V2-25 15:30](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=930s)〕、`FFT_WINDOW_SIZE`〔影：作者唸 [V2-27 15:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=941s)〕、`FFT_NUM_FRAMES`〔影：作者唸 [V2-53 38:34](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2314s)〕、`FFT_OPTIONS`〔影：作者唸 [V2-54 39:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2352s)〕 | `FFT_*`（同名） | — | 三版同名 | MINHZ 20–400 Hz、MAXHZ 20–495 Hz | ×1 | ENABLE 0；MINHZ 50；MAXHZ 450；WINDOW_SIZE H7 64／其他 32；WINDOW_OLAP H7 0.75／其他 0.5；SNR_REF 25；ATT_REF 15；HMNC_FIT 10；HMNC_PEAK 0；NUM_FRAMES 0；OPTIONS 0 | `FFT:35-49、64-176` | 原始碼證實（`FFT_ENABLE=0` 時子參數不在 A8 清單） |
| 通用濾波器（供 PID 的 NTF／NEF） | — | `FILTn_TYPE`、`FILTn_NOTCH_FREQ`／`_Q`／`_ATT`（n＝1..8） | — | 三版同名 | —／Hz（10–495）／—（1–10）／dB（5–50） | ×1 | TYPE 0、FREQ 0、Q 2、ATT 40 | `libraries/Filter/AP_Filter_params.cpp:9-17`；`AP_NotchFilter_params.cpp:10-31` | 原始碼證實 |
| rate PID 目標濾波 | `ATC_RAT_RLL_FLTT`〔影：代理對應 [V3-37 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)〕 | `Q_A_RAT_{RLL,PIT,YAW}_FLTT` | — | 三版同名 | Hz（RP 5–100；Y 1–50） | ×1 | 20 | `ATTM:51-57、149-155、247-253` | 原始碼證實 |
| rate PID 誤差濾波 | `ATC_RAT_RLL_FLTE`〔影：代理對應 [V3-37 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)〕、`ATC_RAT_YAW_FLTE`〔影：代理對應 [V3-36 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)，作者講的是 yaw error filtering〕 | `Q_A_RAT_*_FLTE` | — | 三版同名 | Hz（RP 0–100；Y 0–20） | ×1 | RP 0（不濾）；Y 2.5 | `ATTM:59-65、157-163、255-261` | 原始碼證實 |
| rate PID D 項濾波 | `ATC_RAT_RLL_FLTD`〔影：代理對應 [V3-37 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)〕 | `Q_A_RAT_*_FLTD` | — | 三版同名 | Hz（RP 5–100；Y 5–50） | ×1 | lib 20；**Plane RLL／PIT 10**（`QP:584、588`）；YAW 20 | `ATTM:67-73、165-171、263-269` | 原始碼證實 |
| PID 內陷波索引 | — | `Q_A_RAT_*_NTF`／`_NEF` | — | 三版同名 | 索引（874611a `@Range` 1–8） | ×1 | 0＝不用；先陷波再低通 | `ATTM:96-106、194-204、292-303`；`PID:89、96、233-254` | 原始碼證實（`YAW_NTF` 的 `@Units Hz` 是註解筆誤，`ATTM:296`；填 8 是否落空〔待驗〕） |
| 批次取樣：IMU 遮罩 | `INS_LOG_BAT_MASK`〔影：代理對應 [V1-41 32:49](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1969s)〕〔影：代理對應 [V2-03 02:25](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=145s)，作者講的是 MP FFT Setup 頁的欄位〕 | `INS_LOG_BAT_MASK` | — | 三版同名 | bitmask；要重開機 | ×1 | 0（關） | `BS:17-23`；`AP_InertialSensor_config.h:44` | 原始碼證實 |
| 批次取樣：每批樣本 | `INS_LOG_BAT_CNT`〔影：代理對應 [V1-40 31:50](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1910s)〕〔影：代理對應 [V2-02 01:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=104s)，作者講的是 MP FFT Setup 頁的欄位〕 | `INS_LOG_BAT_CNT` | — | 三版同名 | 樣本數（向下取 32 倍數）；要重開機 | ×1 | 1024 | `BS:9-15、59` | 原始碼證實 |
| 批次取樣：選項 | `INS_LOG_BAT_OPT`〔影：作者唸 [V1-44 33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1998s)，ASR 作 "ins log bat (opt)"〕〔影：作者唸 [V2-06 03:35](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=215s)〕 | `INS_LOG_BAT_OPT` | — | 三版同名 | bitmask（bit0 感測器速率、bit1 濾後、bit2 濾前＋濾後） | ×1 | 0 | `BS:25-30`；`AP_InertialSensor.h:386-388` | 原始碼證實 |
| 批次取樣：推送間隔／筆數 | — | `INS_LOG_BAT_LGIN`、`INS_LOG_BAT_LGCT` | — | 三版同名 | ms／樣本 | ×1 | 20／32 | `BS:32-43` | 原始碼證實 |
| 原始陀螺記錄 | —（影片沒提 `INS_RAW_LOG_OPT`；作者談的是 `LOG_BITMASK` 的 raw IMU 位元〔影 [V2-04 02:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s)〕） | `INS_RAW_LOG_OPT` | — | 874611a 有；4.6.3／4.7.1 未核對 | bitmask（bit0 主陀螺、1 全部、2 濾後、3 濾前＋濾後） | ×1 | 0 | `INS:692-697`；`AP_InertialSensor.h:798-803`；`INSB:470-512` | 原始碼證實（寫 GYR 的樣本就不進批次取樣器，`INSB:485-510`） |

### 3.2 VTOL rate（手冊代碼 C）

Copter 在 874611a 樹仍叫 `ATC_RAT_*`（`COP:383`，同一個 `AC_AttitudeControl_Multi::var_info`）。

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 滾轉／俯仰 rate P | `ATC_RAT_RLL_P`〔影：代理對應 [V3-05 04:04](https://www.youtube.com/watch?v=9laDDE3tv-g&t=244s)，rate PID 方塊圖，作者沒有唸出參數名；P 項的作用在 [V3-08 05:35](https://www.youtube.com/watch?v=9laDDE3tv-g&t=335s)〕、`ATC_RAT_PIT_P`〔影：代理對應 [V3-26 19:15](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1155s)，roll／pitch 分開調〕 | `Q_A_RAT_RLL_P`、`Q_A_RAT_PIT_P` | — | 三版同名 | s/rad（0.01–0.5）；4.6.3 官方表沒標單位 | ×1 | lib 0.135；**Plane 0.25**（`QP:582、586`） | `ATTM:12-18、108、110-116、206`；`PID:13`；`ATTM.h:10-24` | 原始碼證實 |
| 偏航 rate P | `ATC_RAT_YAW_P`〔影：代理對應 [V3-34 23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s)〕 | `Q_A_RAT_YAW_P` | — | 三版同名 | s/rad（0.10–2.50） | ×1 | 0.18（Plane 沒覆寫） | `ATTM:208-214、305` | 原始碼證實 |
| rate I | `ATC_RAT_RLL_I`〔影：代理對應 [V3-12 08:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=486s)〕、`ATC_RAT_YAW_I`〔影：代理對應 [V3-34 23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s)〕 | `Q_A_RAT_*_I` | — | 三版同名 | 1/rad（RP 0.01–2；Y 0.01–1） | ×1 | RP lib 0.135、**Plane 0.25**（`QP:583、587`）；Y 0.018 | `ATTM:20-26、118-124、216-222` | 原始碼證實 |
| rate D | `ATC_RAT_RLL_D`〔影：代理對應 [V3-09 06:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=377s)〕 | `Q_A_RAT_*_D` | — | 三版同名 | s²/rad（RP 0–0.05；Y 0–0.02） | ×1 | RP 0.0036；Y 0 | `ATTM:35-41、133-139、231-237` | 原始碼證實 |
| rate FF | `ATC_RAT_RLL_FF`〔影：代理對應 [V3-13 08:59](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s)〕 | `Q_A_RAT_*_FF` | — | 三版同名 | s/rad（0–0.5） | ×1 | 0 | `ATTM:43-49` 等；`PID:30`；FF 不在 PID 回傳值，經 `set_*_ff` 另路進混控器（`ATTM:473-480`） | 原始碼證實 |
| rate I 上限 | — | `Q_A_RAT_*_IMAX` | — | 三版同名 | 正規化輸出（0–1） | ×1 | 0.5 | `ATTM:28-33` 等；`PID:35、340-351` | 原始碼證實 |
| P+D 斜率限制 | — | `Q_A_RAT_*_SMAX` | — | 三版同名 | 無 `@Units`（〔推〕正規化輸出／秒） | ×1 | lib 0；**Plane 50（三軸）**（`QP:585、589、590`） | `ATTM:75-80` 等；`PID:67`；`libraries/Filter/SlewLimiter.cpp:45-138` | 原始碼證實（單位為推論） |
| P+D 上限 | — | `Q_A_RAT_*_PDMX` | — | 三版同名 | 0–1 | ×1 | 0（停用） | `ATTM:82-86` 等；`PID:73、285-295` | 原始碼證實 |
| 目標微分前饋 | `ATC_RAT_RLL_D_FF`〔影：代理對應 [V3-14 09:51](https://www.youtube.com/watch?v=9laDDE3tv-g&t=591s)〕 | `Q_A_RAT_*_D_FF` | — | 三版同名 | s²/rad（0–0.02） | ×1 | 0 | `ATTM:88-94` 等；`PID:81` | 原始碼證實 |
| 主迴圈頻率（角速度迴圈就跑在這裡） | （影片未唸名） | `SCHED_LOOP_RATE` | — | 三版同名 | Hz（50–400；執行時夾 50–2000）；要重開機 | ×1 | Plane 50；**Q_ENABLE=1 時 300**；Copter 400 | `SCH:43-47、61-68、110-113`；`PLP:1365-1370`；`QP:2005-2023` | 原始碼證實 |

### 3.3 VTOL 姿態與命令整形（手冊代碼 D）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 角度 P | `ATC_ANG_{RLL,PIT,YAW}_P`〔影：代理對應 [V3-40 26:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1608s)〕 | `Q_A_ANG_{RLL,PIT,YAW}_P` | — | 三版同名 | 無 `@Units`（rad→rad/s，〔推〕1/s）（3–12） | ×1 | 4.5 | `ATT:62-87`；`libraries/AC_PID/AC_P.cpp:7-13`；`ATT.h:15、51-53` | 原始碼證實 |
| VTOL 最大傾角 | `ANGLE_MAX`〔影：作者唸 [V3-47 31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)，作者明說他版本的 `ANGLE_MAX` 以 centidegree 計（他的設定值依數字政策不記）；傾角算法在 [V3-45 30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s)〕→ `ATC_ANGLE_MAX`（`ATT:1182-1190`） | `Q_A_ANGLE_MAX` | `Q_ANGLE_MAX`（在 `Q_` 群組、AP_Int16） | 4.7 起 | deg（10–80；PreArm 也擋 10–80） | **×0.01**（cdeg→deg） | 30 | `ATT:157-164、1156-1191`；`QP:23`；`ATT:1522-1524` | 原始碼證實 |
| 自動模式航向目標斜率 | `ATC_SLEW_YAW`（影片未提）→ `ATC_RATE_WPY_MAX`（`ATT:1184`） | `Q_A_RATE_WPY_MAX` | `Q_A_SLEW_YAW` | 4.7 起 | deg/s（5–180） | **×0.01**（cdeg/s→deg/s） | 60 | `ATT:36、166-173、1168` | 原始碼證實 |
| 角加速度上限（輸入整形） | `ATC_ACCEL_{R,P,Y}_MAX`〔影：代理對應 [V3-43 28:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1733s)，作者講的是 MP 的「Accel Max」欄位〕→ `ATC_ACC_{R,P,Y}_MAX`（`ATT:1185-1187`） | `Q_A_ACC_{R,P,Y}_MAX` | `Q_A_ACCEL_{R,P,Y}_MAX` | 4.7 起 | deg/s²（R／P 0–1800；Y 0–720） | **×0.01**（cdeg/s²→deg/s²） | lib 1100／1100／270；**Plane 400／400／100**（`QP:604-606`） | `ATT:175-203、1169-1171` | 原始碼證實 |
| 角速度上限 | — | `Q_A_RATE_{R,P,Y}_MAX` | — | 三版同名 | deg/s（0–1080） | ×1 | lib 0（不限）；**Plane 75**（`QP:591-593`） | `ATT:96-124` | 原始碼證實 |
| 輸入時間常數 | `ATC_INPUT_TC`（影片未提） | `Q_A_INPUT_TC` | 同名 | 三版同名，**Plane 預設改過** | s（0–1） | ×1 | Plane 0.15（874611a、4.7.1）；4.6.3 Plane 0.2；Copter 0.10 | `ATT:9-19、126-134`；`463:ATT:8-10`；`471:ATT:11` | 原始碼證實 |
| 體座標角速度前饋 | — | `Q_A_RATE_FF_ENAB` | — | 三版同名 | 0／1 | ×1 | 1 | `ATT:42-47` | 原始碼證實 |
| 傾角限制濾波 | — | `Q_A_ANG_LIM_TC` | — | 三版同名 | 無 `@Units`（0.5–10） | ×1 | 1.0 | `ATT:89-94`；`ATTM:350-363` | 原始碼證實 |
| 傾斜油門補償 | — | `Q_A_ANGLE_BOOST` | — | 三版同名 | 0／1 | ×1 | 1 | `ATT:55-60`；`ATTM:389-406` | 原始碼證實 |
| 油門／姿態優先權 | — | `Q_A_THR_MIX_MIN`／`_MAX`／`_MAN` | — | 三版同名 | 比例（MIN 0.1–0.25、MAX 0.5–0.9、MAN 0.1–0.9；開機夾值另見 `ATTM:505-525`） | ×1 | 0.1／0.5／0.1；Plane 自駕狀態由程式選 MAX 或 MIN（`QP:4142-4200`） | `ATTM:307-326` | 原始碼證實 |
| 油門急變時增益放大 | — | `Q_A_THR_G_BOOST` | — | 三版同名 | 0–1 | ×1 | 0 | `ATTM:328-333、417-427` | 原始碼證實 |
| 著地增益倍率 | `ATC_LAND_*_MULT`（影片未提） | `Q_A_LAND_{R,P,Y}_MULT` | — | 三版同名 | 0.25–1 | ×1 | 1.0 | `ATT:136-155、289-305` | 原始碼證實：**Plane 不呼叫**（全樹 `.cpp` 只有 `ArduCopter/mode.cpp:502` 呼叫 `landed_gain_reduction`） |
| 位置控制器傾角上限 | `PSC_ANGLE_MAX`〔影：作者唸 [V3-47 31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)〕 | `Q_P_ANGLE_MAX` | — | 三版同名（「0＝沿用」的對象 4.6.3 是 `Q_ANGLE_MAX`，874611a 是 `Q_A_ANGLE_MAX`） | deg（0–45） | ×1 | 0（沿用 `Q_A_ANGLE_MAX`） | `PSC:118-125、1163-1172` | 原始碼證實 |
| QLOITER 飛手傾角上限 | `LOIT_ANG_MAX`〔影：代理對應 [V3-48 32:08](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1928s)，作者講的是 Loiter 傾角上限、主張設成和 `ANGLE_MAX` 相同；第一輪依轉述筆記標作者唸，第二輪 ASR 註記沒有記錄作者念出這個參數名，改標代理對應〕〔影：代理對應 [V5-07 02:51](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=171s)，ASR 原話說成 position hold mode 的最大傾角〕 | `Q_LOIT_ANG_MAX` | — | 三版同名 | deg（0–45） | ×1 | lib 0（＝2/3 有效上限）；**Plane 15**（`QP:595`） | `LOI:29-37、233-241` | 原始碼證實 |
| 飛手偏航速率 | （Copter 名未核對） | `Q_PLT_Y_RATE`（另有 `Q_PLT_Y_RATE_TC`、`Q_PLT_Y_EXPO`） | 同名（`Q_YAW_RATE_MAX` 在 2022-07 已轉過來） | 三版同名 | deg/s | ×1 | 本次沒整理 | `QP:477-499、644` | 原始碼證實（名稱）；預設未驗證 |

### 3.4 馬達與推力（手冊代碼 A／E）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 機架類別／型 | `FRAME_CLASS`、`FRAME_TYPE`〔影：代理對應 [V1-13 13:06](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=786s)，作者口述的是 frame class、frame type〕 | `Q_FRAME_CLASS`、`Q_FRAME_TYPE` | — | 三版同名 | 列舉 | ×1 | 1／1 | `QP:152、159` | 原始碼證實 |
| 輸出協定 | `MOT_PWM_TYPE`〔影：代理對應 [V1-25 24:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1445s)，作者講的是 ESC 類型欄位〕 | `Q_M_PWM_TYPE` | — | 三版同名 | 列舉；要重開機 | ×1 | 0 | `MOT:88-94` | 原始碼證實 |
| PWM 範圍 | `MOT_PWM_MIN`／`MAX`〔影：代理對應 [V1-26 24:19](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1459s)〕 | `Q_M_PWM_MIN`／`Q_M_PWM_MAX` | 同名（更早的 `Q_THR_MIN/MAX_PWM` 在 2021-10 已轉） | 三版同名 | PWM µs（0–2000） | ×1 | 1000／2000 | `MOT:96-110`；`QP:647-651、802-806` | 原始碼證實 |
| 推力起點／解鎖怠速 | `MOT_SPIN_MIN`、`MOT_SPIN_ARM`〔影：代理對應 [V1-27 24:27](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1467s)〕 | `Q_M_SPIN_MIN`、`Q_M_SPIN_ARM` | — | 三版同名 | 輸出比例（MIN 0–0.25；ARM 0–0.2） | ×1 | 0.15／0.10；PreArm：MIN>0.3 或 ARM>MIN 拒絕解鎖 | `MOT:112-126、962-975` | 原始碼證實 |
| 推力飽和點 | `MOT_SPIN_MAX`〔影：代理對應 [V1-28 24:44](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s)〕 | `Q_M_SPIN_MAX` | — | 三版同名 | 比例（0.9–1.0） | ×1 | 0.95 | `MOT:54-60` | 原始碼證實 |
| 推力曲線 | — | `Q_M_THST_EXPO` | — | 三版同名 | −1–1 | ×1 | 0.65 | `MOT:47-52`；`libraries/AP_Motors/AP_Motors_Thrust_Linearization.cpp:119-133` | 原始碼證實 |
| 懸停推力 | （影片未唸名） | `Q_M_THST_HOVER` | — | 三版同名 | 推力域 0–1（0.125–0.6875），不是 PWM | ×1 | 0.35 | `MOT:136-141`；學習條件 `QP:1918-1960` | 原始碼證實 |
| 懸停推力學習 | — | `Q_M_HOVER_LEARN` | — | 三版同名 | 列舉 | ×1 | 2（學並存檔） | `MOT:143-150、924-930` | 原始碼證實 |
| 起轉時間 | — | `Q_M_SPOOL_TIME`、`Q_M_SPOOL_TIM_DN` | — | 三版同名（TIM_DN 的說明文字 4.7 起改寫） | s（0.05–2／0–2） | ×1 | lib 0.5、**Plane 0.25**（`QP:594`）；TIM_DN 0＝沿用 SPOOL_TIME | `MOT:168-175、229-236、613-617` | 原始碼證實 |
| 偏航保底 | — | `Q_M_YAW_HEADROOM` | — | 三版同名 | 標 PWM，程式乘 0.001 當 0–1 比例用（0–500） | ×1 | 200 | `MOT:37-43`；`libraries/AP_Motors/AP_MotorsMatrix.cpp:300-308` | 原始碼證實 |
| 電壓補償 | — | `Q_M_BAT_VOLT_MAX`／`_MIN`、`Q_M_BAT_IDX`、`Q_M_OPTIONS` bit0 | — | 三版同名 | V（MAX 6–53、MIN 6–42） | ×1 | 0（停用）；執行時 MIN 被抬到 ≥0.6×MAX（只改記憶體） | `MOT:62-76、187-193、222-227`；`AP_Motors_Thrust_Linearization.cpp:156-206` | 原始碼證實 |
| 電流限制 | — | `Q_M_BAT_CURR_MAX`、`Q_M_BAT_CURR_TC` | — | 三版同名 | A（0–200）／s（0–10） | ×1 | 0／5 | `MOT:78-84、128-134` | 原始碼證實 |
| 輸出斜率限制 | — | `Q_M_SLEW_UP_TIME`／`_DN_TIME` | — | 三版同名 | s（0–0.5） | ×1 | 0 | `MOT:195-211` | 原始碼證實 |
| 上鎖時輸出 | — | `Q_M_SAFE_DISARM`、`Q_M_SAFE_TIME` | — | 三版同名（SAFE_TIME 的說明 4.7 起改寫） | —／s（0–5） | ×1 | 0／1.0 | `MOT:152-157、213-220` | 原始碼證實 |
| ESC 啟動延遲 | — | `Q_M_IDLE_SEC` | 4.6.3 沒有 | 4.7 新增 | s（0–5） | — | 0 | `MOT:238-245` | 原始碼證實 |
| 前推 boost 輸出 | — | `Q_M_BOOST_SCALE` | — | 三版同名 | 0–5 | ×1 | 0 | `MOT:177-183` | 原始碼證實 |

### 3.5 VTOL 垂直（手冊代碼 E）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 高度誤差→爬升率 | `PSC_POSZ_P`〔影：作者唸 [V4-31 11:23](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=683s)，ASR 在 11:58 作 "psc_posz_p"〕→ `PSC_D_POS_P` | `Q_P_D_POS_P` | `Q_P_POSZ_P` | 4.7 起 | 無 `@Units`（m→m/s，〔推〕1/s）（0.5–4） | ×1（同儲存索引 2，只改名） | 1.0 | `PSC:13、96-102`；`463:PSC:93-98` | 原始碼證實 |
| 垂直速度 P／I／D／FF | `PSC_VELZ_P/I/D/FF`〔影：代理對應 [V4-25 09:03](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=543s)，ASR 把前綴聽成 "PSC_P"（09:28）／"PSC vezcore"（11:06）〕→ `PSC_D_VEL_*`（`PSC:1851-1857`） | `Q_P_D_VEL_P`／`_I`／`_D`／`_FF` | `Q_P_VELZ_*` | 4.7 起 | 無 `@Units`（m/s→m/s²） | ×1（轉換表搬移） | P 5.0（1–10）、I 0、D 0、FF 0 | `PSC:14、147-180、360、1828-1833` | 原始碼證實 |
| 垂直速度濾波 | `PSC_VELZ_FLTE`／`FLTD`〔影：代理對應 [V4-25 09:03](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=543s)，作者只說「誤差濾波、D 濾波」〕 | `Q_P_D_VEL_FLTE`／`_FLTD` | `Q_P_VELZ_FLTE`／`_FLTD` | 4.7 起 | Hz（0–100） | ×1 | 5／5 | `PSC:16-17、182-196、1831-1832` | 原始碼證實 |
| 垂直速度 I 上限 | — | `Q_P_D_VEL_IMAX` | `Q_P_VELZ_IMAX` | 4.7 起 | 無 `@Units`（限制的是加速度目標，〔推〕m/s²）（1–10） | **×0.01**（cm/s²→m/s²） | 10（4.6.3 為 1000） | `PSC:15、161-166、1899、1908` | 原始碼證實 |
| 垂直加速度 P／I／D | `PSC_ACCZ_P/I/D`〔影：作者唸 [V4-07 02:56](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=176s)，ASR 在 03:18 作 "PSC ACCZ_PI and D"；P／I／D／FF／D_FF 五項的結構在 [V4-05 02:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s)〕→ `PSC_D_ACC_P/I/D`（×0.1，`PSC:1885-1891`） | `Q_P_D_ACC_P`／`_I`／`_D` | `Q_P_ACCZ_P`／`_I`／`_D` | 4.7 起 | 無 `@Units`（誤差 m/s²，D 軸下為正 → 正規化油門） | **×0.1** | P 0.03（0.01–0.25）、I 0.1（0–0.5）、D 0（0–0.1）；4.6.3 Plane 0.3／1.0／0 | `PSC:18-20、199-226、1129-1138、1880-1891`；`463:PSC:18-20、1043-1044` | 原始碼證實 |
| 垂直加速度 I 上限 | — | `Q_P_D_ACC_IMAX` | `Q_P_ACCZ_IMAX` | 4.7 起 | 標 `d%`，實際是 0–1 正規化油門（0–1） | **×0.001** | 0.8（4.6.3 為 800）；執行時抬到 ≥ 懸停油門（不寫回） | `PSC:21、213-219、1119-1122、1910-1917` | 原始碼證實 |
| 垂直加速度 FF／D_FF | `PSC_ACCZ_FF`、`PSC_ACCZ_D_FF`〔影：代理對應 [V4-08 03:18](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s)，作者只說 FF、D_FF 兩項，全名由整理者補〕 | `Q_P_D_ACC_FF`／`_D_FF` | `Q_P_ACCZ_FF`／`_D_FF` | 4.7 起 | 無 `@Units`（0–0.1／0–0.05） | 韌體 ×1；參數說明寫 FF ×0.1；〔推〕物理上兩者都應 ×0.1 | 0 | `PSC:228-233、273-278、1834、1840` | 原始碼證實（不一致是事實；應乘多少是工程分析） |
| 垂直加速度 SMAX／PDMX | — | `Q_P_D_ACC_SMAX`／`_PDMX` | `Q_P_ACCZ_SMAX`／`_PDMX` | 4.7 起 | SMAX 無 `@Units`（0–100）；PDMX 標 `d%`（0–1） | 韌體 ×1；〔推〕物理上應 ×0.001 | 0 | `PSC:259-271、1838-1839` | 原始碼證實（應乘多少是工程分析） |
| 垂直加速度濾波 | — | `Q_P_D_ACC_FLTT`／`_FLTE`／`_FLTD` | `Q_P_ACCZ_FLT*` | 4.7 起 | Hz | ×1 | 0／10／0；FLTT 或 FLTE 會夾住 `Q_P_JERK_D`（`PSC:812-819`） | `PSC:22、235-257、361、1835-1837` | 原始碼證實 |
| 垂直加速度陷波索引 | — | `Q_P_D_ACC_NTF`／`_NEF` | `Q_P_ACCZ_NTF`／`_NEF` | 4.7 起 | 索引（1–8） | ×1 | 0 | `PSC:280-291、1841-1842` | 原始碼證實 |
| 垂直 jerk | `PSC_JERK_Z`〔影：作者唸 [V5-34 15:39](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=939s)〕→ `PSC_JERK_D` | `Q_P_JERK_D` | `Q_P_JERK_Z` | **4.7.1 與官網 latest 叫 `Q_P_D_JERK`** | m/s³（1–50） | ×1（同儲存索引 11） | 5.0 | `PSC:138-145、800-820`；`471:PSC:138-145`；`463:PSC:317-324` | 原始碼證實 |
| 飛手爬升／下降速度 | `PILOT_SPEED_UP`／`DN`〔影：作者唸 [V5-32 14:44](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=884s)〕→ `PILOT_SPD_UP`／`DN`（`COP:1323-1332`） | `Q_PILOT_SPD_UP`、`Q_PILOT_SPD_DN` | 同名（`Q_VELZ_MAX`／`_DN` 在 4.5 已轉） | 三版同名 | m/s（0.5–5） | ×1（更舊的 cm/s 值 ×0.01，`QP:824-825`） | UP 2.5；DN 0＝沿用 UP | `QP:39-55、4302-4308`；`QP.h:152` | 原始碼證實（DN 的取值函式回傳 `uint16_t`，小數會截斷；實際影響〔待驗〕） |
| 飛手垂直加速度 | `PILOT_ACCEL_Z`〔影：作者唸 [V5-33 15:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=922s)〕→ `PILOT_ACC_Z`（注意：和 QuadPlane 的名字不對稱） | `Q_PILOT_ACCEL_Z` | 同名（`Q_ACCEL_Z` 在 4.5 已轉） | 三版同名 | m/s²（0.5–5） | ×1 | 2.5 | `QP:57-64、826` | 原始碼證實 |
| 最終降落速度 | — | `Q_LAND_FINAL_SPD` | 同名（`Q_LAND_SPEED` 在 4.5 已轉） | 三版同名 | m/s（0.3–2） | ×1 | 0.5 | `QP:116-123、823` | 原始碼證實 |
| 任務爬升／下降速度 | `WPNAV_SPEED_UP`／`DN`〔影：代理對應 [V5-46 22:09](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1329s)〕→ `WP_SPD_UP`／`DN` | `Q_WP_SPD_UP`、`Q_WP_SPD_DN` | `Q_WP_SPEED_UP`／`_DN` | 4.7 起 | m/s（0.1–10） | **×0.01**（cm/s→m/s） | 2.5／1.5 | `WPN:12-13、67-83、132-133、162` | 原始碼證實 |
| 任務垂直加速度 | `WPNAV_ACCEL_Z`〔影：代理對應 [V5-45 21:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1315s)〕→ `WP_ACC_Z` | `Q_WP_ACC_Z` | `Q_WP_ACCEL_Z` | 4.7 起 | m/s²（0.5–5） | **×0.01** | 1.0 | `WPN:14、94-101、135` | 原始碼證實 |

### 3.6 VTOL 水平（手冊代碼 F）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（lib／Plane；不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 位置誤差→速度 | `PSC_POSXY_P`〔影：代理對應 [V5-23 10:07](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=607s)，ASR 作 "PSC PSCXY_P"〕→ `PSC_NE_POS_P` | `Q_P_NE_POS_P` | `Q_P_POSXY_P` | 4.7 起 | 無 `@Units`（〔推〕1/s）（0.5–4） | ×1（同儲存索引 5） | 0.5 | `PSC:24、108-114` | 原始碼證實 |
| 水平速度 PID | `PSC_VELXY_P/I/D/FF`〔影：代理對應 [V5-16 07:08](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=428s)，ASR 作 "PSC_XY_PF"〕→ `PSC_NE_VEL_*`（`PSC:1867-1872`） | `Q_P_NE_VEL_P`／`_I`／`_D`／`_FF` | `Q_P_VELXY_*` | 4.7 起 | 無 `@Units`（m/s→m/s²） | ×1 | P 0.7、I 0.35、D 0.17、FF 0（FF 預設低於 `@Range` 下限 0.1） | `PSC:25-27、293-343、359、1843-1848` | 原始碼證實 |
| 水平速度濾波 | `PSC_VELXY_FLTE`／`FLTD`〔影：代理對應 [V5-16 07:08](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=428s)〕 | `Q_P_NE_VEL_FLTE`／`_FLTD` | `Q_P_VELXY_FLTE`／`_FLTD` | 4.7 起 | Hz（0–100） | ×1 | 5／5 | `PSC:29-30、322-336` | 原始碼證實 |
| 水平速度 I 上限 | `PSC_VELXY_IMAX`〔影：代理對應 [V5-16 07:08](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=428s)，作者沒提 IMAX，是代理補的〕 | `Q_P_NE_VEL_IMAX` | `Q_P_VELXY_IMAX` | 4.7 起 | m/s²（0–10） | **×0.01** | 10（4.6.3 為 1000） | `PSC:28、314-320、1900、1908` | 原始碼證實 |
| 水平加速度濾波（舊） | — | **874611a 沒有** | `Q_P_ACC_XY_FILT` | 4.7 起移除，沒有轉換 | Hz | — | — | `PSC:94`（`POS_ACC_XY_FILT was here`）；[DOC-PL463](https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.6.3.html#q-p-acc-xy-filt-plane-stable-v4-6-3) | 原始碼證實 |
| 水平 jerk | `PSC_JERK_XY`〔影：作者唸 [V5-26 11:41](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=701s)〕→ `PSC_JERK_NE` | `Q_P_JERK_NE` | `Q_P_JERK_XY` | **4.7.1 與官網 latest 叫 `Q_P_NE_JERK`** | m/s³（874611a 1–50；4.6.3 官方表 1–20，官方原文，全參數表 V4.6.3） | ×1（同儲存索引 10） | lib 5；**Plane 2**（`QP:602`） | `PSC:129-136、458-475`；`471:PSC:129-136`；`463:PSC:308-315` | 原始碼證實 |
| QLOITER 最高速度 | `LOIT_SPEED`〔影：代理對應 [V5-10 03:46](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=226s)〕→ `LOIT_SPEED_MS`（`LOI:287-296`） | `Q_LOIT_SPEED_MS` | `Q_LOIT_SPEED` | 4.7 起 | m/s（0.2–35） | **×0.01**（cm/s→m/s） | lib 12.5；**Plane 5.0**（`QP:599`） | `LOI:13、60-67、273` | 原始碼證實 |
| QLOITER 最大加速度 | `LOIT_ACC_MAX`〔影：代理對應 [V5-06 02:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=145s)；[V5-24 10:57](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=657s)、[V5-25 11:26](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s) 的 ASR 作 "Lloyd act max"／"Lit max"〕→ `LOIT_ACC_MAX_M` | `Q_LOIT_ACC_MAX_M` | `Q_LOIT_ACC_MAX` | 4.7 起 | m/s²（1–9.81） | **×0.01** | lib 5.0；**Plane 2.5**（`QP:596`）；執行時夾到 g·tan(`Q_A_ANGLE_MAX`) | `LOI:20、69-76、274、301-308` | 原始碼證實 |
| QLOITER 煞停加速度 | `LOIT_BRK_ACCEL`〔影：代理對應 [V5-08 03:10](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=190s)；煞停過程 [V5-12 04:15](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=255s)〕→ `LOIT_BRK_ACC_M` | `Q_LOIT_BRK_ACC_M` | `Q_LOIT_BRK_ACCEL` | 4.7 起 | m/s²（0.25–2.5） | **×0.01** | lib 2.5；**Plane 0.5**（`QP:597`） | `LOI:14、78-85、275` | 原始碼證實 |
| QLOITER 煞停 jerk | `LOIT_BRK_JERK`〔影：代理對應 [V5-11 03:53](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=233s)；煞停過程 [V5-12 04:15](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=255s)〕→ `LOIT_BRK_JRK_M` | `Q_LOIT_BRK_JRK_M` | `Q_LOIT_BRK_JERK` | 4.7 起 | m/s³（5–50） | **×0.01** | lib 5.0；**Plane 2.5**（低於 `@Range` 下限 5，`QP:598`） | `LOI:15、87-94、276` | 原始碼證實 |
| QLOITER 煞停延遲 | `LOIT_BRK_DELAY`〔影：代理對應 [V5-09 03:28](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=208s)；煞停過程 [V5-12 04:15](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=255s)〕 | `Q_LOIT_BRK_DELAY` | — | 三版同名（4.7.1 的煞停計時邏輯與 874611a 不同，§9.2） | s（0–2） | ×1 | 1.0 | `LOI:21、44-51` | 原始碼證實 |
| QLOITER 選項 | — | `Q_LOIT_OPTIONS` | 4.6.3 沒有 | 4.7 新增 | bitmask（bit0 協調轉彎） | — | 1 | `LOI:25、53-58、200-206` | 原始碼證實 |
| 任務水平速度 | `WPNAV_SPEED`〔影：代理對應 [V5-39 18:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1123s)、[V5-40 19:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1154s)；[V5-37 17:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1045s) 只有前綴，ASR 作 "wpn nav_"〕→ `WP_SPD`（`WPN:150-162`） | `Q_WP_SPD` | `Q_WP_SPEED` | 4.7 起 | m/s（0.1–20） | **×0.01** | lib 10；**Plane 5**（`QP:600`） | `WPN:8、49-56、130` | 原始碼證實 |
| 任務水平加速度 | `WPNAV_ACCEL`〔影：代理對應 [V5-39 18:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1123s)〕→ `WP_ACC` | `Q_WP_ACC` | `Q_WP_ACCEL` | 4.7 起 | m/s²（0.5–5） | **×0.01** | lib 2.5；**Plane 1.0**（`QP:601`） | `libraries/AC_WPNav/AC_WPNav.h:15`；`WPN:85-92、134` | 原始碼證實 |
| 轉角加速度 | `WPNAV_ACCEL_C`〔影：代理對應 [V5-42 20:20](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1220s)，ASR 作 "WP Nav XLC"〕→ `WP_ACC_CNR` | `Q_WP_ACC_CNR` | `Q_WP_ACCEL_C` | 4.7 起 | m/s²（0–5） | **×0.01** | 0（＝2×`Q_WP_ACC`） | `WPN:103-110、136` | 原始碼證實 |
| 航點到達半徑 | `WPNAV_RADIUS`〔影：代理對應 [V5-41 19:52](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1192s)〕→ `WP_RADIUS_M` | `Q_WP_RADIUS_M` | `Q_WP_RADIUS` | 4.7 起 | m（0.05–10） | **×0.01**（cm→m） | 2.0；只在 VTOL 模式取代 `WP_RADIUS`（`ArduPlane/commands_logic.cpp:1196-1203`） | `WPN:10、58-65、131` | 原始碼證實 |
| 任務 jerk | `WPNAV_JERK`〔影：代理對應 [V5-38 18:19](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1099s)〕（874611a 樹 Copter 新名未核對） | `Q_WP_JERK` | — | 三版同名 | m/s³（1–20） | ×1 | 1.0 | `WPN:31-37` | 原始碼證實（Copter 新名未驗證） |
| 前推取代前傾 | — | `Q_FWD_THR_USE`、`Q_FWD_THR_GAIN`、`Q_FWD_PIT_LIM`、`Q_BCK_PIT_LIM`；舊法 `Q_VFWD_GAIN`、`Q_VFWD_ALT` | — | 三版同名 | —／—／deg（0–5）／deg（0–15）／—（0–0.5）／m（0–10） | ×1 | 0／2.0／3.0／10.0／0／0 | `QP:161-167、209-216、509-541`；`QP:2921-3019` | 原始碼證實 |

### 3.7 轉換（手冊代碼 H；Copter 沒有對應）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 前轉換 VTOL 油門遞減時間 | — | `Q_TRANSITION_MS` | — | 三版同名 | ms（執行時夾 500–30000） | ×1 | 5000 | `QP:25-31、1624-1676` | 原始碼證實 |
| 轉換失敗逾時／動作 | — | `Q_TRANS_FAIL`、`Q_TRANS_FAIL_ACT` | — | 三版同名 | s（0–20）／列舉（−1 只警告、0 QLAND、1 QRTL） | ×1 | 0／0 | `QP:339-346、450-454、1548-1579` | 原始碼證實（只在 AIRSPEED_WAIT 期間計時） |
| 減速度 | — | `Q_TRANS_DECEL` | — | 三版同名 | m/s²（0.2–5） | ×1 | 2.0 | `QP:297-304` | 原始碼證實 |
| 前轉換俯仰上限 | — | `Q_TRAN_PIT_MAX` | — | 三版同名 | deg（0–30） | ×1 | 3 | `QP:136-143` | 原始碼證實 |
| 後轉換俯仰漸增 | — | `Q_BACKTRANS_MS` | — | 三版同名 | ms（0–10000） | ×1 | 3000 | `QP:443-448` | 原始碼證實 |
| VTOL 輔助門檻 | — | `Q_ASSIST_SPEED`、`Q_ASSIST_ANGLE`、`Q_ASSIST_ALT`、`Q_ASSIST_DELAY`、`Q_ASSIST_OPTIONS` | — | 三版同名 | m/s（0–100）／deg（0–90）／m（0–120）／s（0–2）／bitmask | ×1 | 0（＝PreArm 失敗）／30／0／0.5／0 | `QP:97-104、225-240、402-421`；`ArduPlane/VTOL_Assist.cpp:84-200`；`ArduPlane/AP_Arming_Plane.cpp:206-213` | 原始碼證實 |
| QuadPlane 選項 | — | `Q_OPTIONS` | — | 三版同名（部分 bit 說明有更新） | bitmask | ×1 | 0 | `QP:259-284`；`QP.h:584-608` | 原始碼證實（bit19 對非傾轉構型無效、bit22 不控制 POSITION1 角度 P 縮放：讀碼結論，未 SITL 驗證） |
| 最低空速（轉換門檻） | — | `AIRSPEED_MIN` | 同名（`ARSPD_FBW_MIN` 在 4.5.0-beta1 改名） | 三版同名 | m/s，**整數**（AP_Int16；5–100） | ×1 | 9 | `PLP:288-295`；`libraries/AP_Vehicle/AP_FixedWing.h:17`；`ArduPlane/config.h:123-124` | 原始碼證實 |
| 最高／巡航／失速空速 | — | `AIRSPEED_MAX`、`AIRSPEED_CRUISE`、`AIRSPEED_STALL` | 同名（`TRIM_ARSPD_CM`→`AIRSPEED_CRUISE` 在 4.5 ×0.01） | 三版同名 | m/s | ×1 | 22／12／0 | `PLP:281-312、1517-1520` | 原始碼證實 |

### 3.8 固定翼（手冊代碼 G；Copter 沒有對應）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 滾轉 rate PID | — | `RLL_RATE_P/I/D/FF/IMAX/FLTT/FLTE/FLTD/SMAX/PDMX/D_FF/NTF/NEF` | — | 三版同名 | 無 `@Units`（弧度域運算、乘 speed_scaler²，輸出夾 ±4500 cdeg） | ×1 | P 0.08、I 0.15、IMAX 0.666、D 0、FF 0.345、FLTT 3、FLTE 0（低於 `@Range` 下限 2）、FLTD 12、SMAX 150、PDMX 0、D_FF 0 | `RC:50-161`；`libraries/APM_Control/AP_FW_Controller.cpp:36-105` | 原始碼證實 |
| 俯仰 rate PID | — | `PTCH_RATE_*` | — | 三版同名 | 同上 | ×1 | P 0.04（低於 `@Range` 下限 0.08），其餘同滾轉 | `PC:67-176` | 原始碼證實 |
| 偏航 rate PID | — | `YAW_RATE_*`（`YAW_RATE_ENABLE`=1 才看得到） | — | 三版同名 | 同上 | ×1 | ENABLE 0；P 0.04、FF 0.15、FLTD 12、SMAX 150 | `YC:75-173`；`libraries/APM_Control/AP_YawController.h:64` | 原始碼證實 |
| 角度→角速度時間常數 | — | `RLL2SRV_TCONST`、`PTCH2SRV_TCONST` | — | 三版同名 | s（0.4–1.0） | ×1 | 0.5／0.5 | `RC:28-35`；`PC:28-35` | 原始碼證實 |
| 角速度上限 | — | `RLL2SRV_RMAX`、`PTCH2SRV_RMAX_UP`／`_DN` | — | 三版同名 | deg/s | ×1 | 0（不限） | `RC:39-46`；`PC:39-55` | 原始碼證實 |
| 角加速度整形 | — | **874611a 沒有** `RLL2SRV_ACCEL`／`PTCH2SRV_ACCEL` | 4.6.3、4.7.1 官方表也沒有 | 只在官網 latest | 官網 latest：deg/s²（0–2500）（官方原文，全參數表；不是建議值） | — | — | `RC` var_info 只有 `2SRV_TCONST`、`2SRV_RMAX`、`_RATE_*`（本次 grep）；[DOC-PL#rll2srv-accel](https://ardupilot.org/plane/docs/parameters.html#rll2srv-accel) | 僅官方文件 |
| 舵面速度縮放基準 | — | `SCALING_SPEED` | — | 三版同名 | m/s（0–50） | ×1 | 15 | `PLP:634-642`；`ArduPlane/Attitude.cpp:8-38` | 原始碼證實 |
| 固定翼姿態限制 | — | `ROLL_LIMIT_DEG`、`PTCH_LIM_MAX_DEG`、`PTCH_LIM_MIN_DEG` | 同名（`LIM_ROLL_CD` 等在 4.5 ×0.01 改名） | 三版同名 | deg | ×1 | 45／20／−25 | `PLP:518-543、1524-1531` | 原始碼證實 |
| TECS | — | `TECS_TIME_CONST`、`TECS_THR_DAMP`、`TECS_INTEG_GAIN`、`TECS_PTCH_DAMP`、`TECS_SPDWEIGHT`、`TECS_CLMB_MAX`、`TECS_SINK_MIN`、`TECS_SINK_MAX` 等 | — | 三版同名；`TECS_THR_ERATE` 是 4.7.1／latest 官方表與 874611a 有、4.6.3 表沒有 | 多數無 `@Units`（單位只寫在 DisplayName） | ×1 | 5／0.5／0.3／0.3／1.0／5／2／5 | `TECS:21-115` | 原始碼證實 |
| 固定翼 AutoTune | （Copter 的 AutoTune 是多旋翼） | `AUTOTUNE_AXES`、`AUTOTUNE_LEVEL`（固定翼用，**不是** QAUTOTUNE） | — | 三版同名 | bitmask／0–10 | ×1 | AXES 7 | `PLP:1227-1232` | 原始碼證實 |

### 3.9 Log 與調參工具（跨層）

| 功能 | Copter 名稱 | QuadPlane 名稱（874611a） | 4.6.3 名稱 | 韌體版本 | 單位 | 尺度／換算 | 韌體預設（不是建議值） | 來源 | 驗證狀態 |
|---|---|---|---|---|---|---|---|---|---|
| 記錄內容選擇 | `LOG_BITMASK`〔影：代理對應 [V1-42 33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s)，作者在 MP 畫面逐項勾選〕〔影：作者唸 [V2-04 02:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s)，依 V2 的整段規則判定（§1.3），第二輪 ASR 註記沒有逐名寫明〕 | `LOG_BITMASK`（**位元表和 Copter 不同**，§5、§7.1） | — | 三版同名 | bitmask | 數值不可照搬 | 65535（＝bit0–15，不含 19／20／22） | `PLP:628-633`；`ArduPlane/defines.h:102-121`；`ArduPlane/config.h:179` | 原始碼證實 |
| 上鎖時也記錄 | — | `LOG_DISARMED` | — | 三版同名 | — | ×1 | 0 | `libraries/AP_Logger/AP_Logger.cpp:111-117` | 原始碼證實 |
| 記錄限流 | — | `LOG_FILE_RATEMAX`、`LOG_BLK_RATEMAX`、`LOG_MAV_RATEMAX`、`LOG_DARM_RATEMAX` | — | 874611a 有；4.6.3 未核對 | Hz（0–1000） | ×1 | 0（不限） | `AP_Logger.cpp:157-195`；`AP_Logger_Backend.cpp:738-800` | 原始碼證實 |
| QAUTOTUNE | 多旋翼 AutoTune（[V3-02 02:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s)：作者泛指多種自動調參工具，原話近似「a couple of different autotuning scripts」，沒有指名、未唸參數名） | `Q_AUTOTUNE_AXES`、`_AGGR`、`_MIN_D`、`_GMBK` | `_GMBK`：4.6.3 官方表沒有（4.7.1 表有） | **只在 SITL 編入**（`ArduPlane/qautotune.h:10-12`）；HIL C8／O1 沒有 | —（AGGR 文件 0.05–0.10，程式夾 0.05–0.2） | ×1 | 7／0.075／0.0005／0.25 | `libraries/AC_AutoTune/AC_AutoTune_Multi.cpp:97-123、308、911-952` | 原始碼證實＋build（O1 映像與 build 目錄同一份的 sha256 未核對） |
| 板上可用的快速調參 | — | `QWIK_*`（`QWIK_ENABLE`） | — | 874611a 有（C8／O1 Linker.map 有 AP_Quicktune 符號） | — | — | 0 | `libraries/AP_Quicktune/AP_Quicktune.cpp:29-34`；`PLP:979-981` | 原始碼證實＋build |
| PID 即時回傳遮罩 | — | `GCS_PID_MASK` | 同名；4.6.3 官方表沒有 bit5 | 874611a 與 latest 有 bit5 AccZ | bitmask（0 Roll、1 Pitch、2 Yaw、3 Steering、4 Landing、5 AccZ） | ×1 | 0 | `PLP:41-46` | 原始碼證實 |
| 解鎖檢查 | — | `ARMING_SKIPCHK` | `ARMING_CHECK` | 4.7 起 | bitmask（**語意反相**：列的是「跳過」的檢查） | 不是倍率，見 §4 | 0 | `libraries/AP_Arming/AP_Arming.cpp:195-201、226-257、317-322` | 原始碼證實（`AP_Arming` 是 AeroPlan 補丁有改動的檔，這段與上游是否相同未比對） |

---

## 4. 「不可只改名照搬數值」清單

### 4.1 要乘倍率（舊值 → 新值）

| 舊名（版本） | 新名（874611a） | 倍率 | 原因 | 照抄的後果（工程分析） | 依據 |
|---|---|---|---|---|---|
| `Q_P_ACCZ_P`／`_I`／`_D`（4.6.3）；Copter `PSC_ACCZ_P/I/D` | `Q_P_D_ACC_P`／`_I`／`_D`；Copter `PSC_D_ACC_P/I/D` | **×0.1** | 舊版誤差用 cm/s²、PID 輸出再乘 0.001 才是油門；新版誤差用 m/s²、輸出直接是油門：0.001·K·(100·e) = 0.1·K·e。I 與 D 同理。NED 改號時目標與量測同時反號、輸出端補回，增益正負號不用改 | 垂直加速度迴路增益變 10 倍 | 〔原〕`PSC:1129-1138、1880-1891`；〔原463〕`PSC:1043-1044`；參數說明 `PSC:201、208、223` |
| `Q_P_ACCZ_IMAX`（4.6.3）；Copter `PSC_ACCZ_IMAX` | `Q_P_D_ACC_IMAX`；`PSC_D_ACC_IMAX` | **×0.001** | 積分器單位跟著輸出由「油門×1000」變成「油門 0..1」 | 800 照抄＝積分不限幅（範圍 0–1） | 〔原〕`PSC:213-219、1910-1917` |
| `Q_P_VELZ_IMAX`、`Q_P_VELXY_IMAX`；Copter `PSC_VELZ_IMAX`、`PSC_VELXY_IMAX` | `Q_P_D_VEL_IMAX`、`Q_P_NE_VEL_IMAX`；`PSC_D_VEL_IMAX`、`PSC_NE_VEL_IMAX` | **×0.01** | 限制的是加速度目標，cm/s²→m/s²（P／I／D／FF 輸入輸出同時換單位，×1） | 1000 照抄＝1000 m/s²，等於不限幅 | 〔原〕`PSC:1896-1908` |
| `Q_P_ACCZ_FF`、`_D_FF` | `Q_P_D_ACC_FF`、`_D_FF` | 韌體 **×1**；物理上應 ×0.1 | 韌體轉換表把它們放在「只搬移」表；參數說明卻寫 FF 要 ×0.1（`D_FF` 的說明寫成 `_ACCZ_P * 0.1`，是複製貼上錯誤） | 舊值非 0 時，自動轉換後前饋是原本的 10 倍；兩機原廠值為 0，目前無影響〔專〕 | 〔原〕`PSC:228-233、273-278、1834、1840` |
| `Q_P_ACCZ_SMAX`、`_PDMX` | `Q_P_D_ACC_SMAX`、`_PDMX` | 韌體 **×1**；物理上應 ×0.001 | 限制的是 P+D 輸出（尺度縮小 1000 倍）；`PDMX` 的說明也寫成 `_ACCZ_P * 0.1`（複製貼上錯誤） | 舊值 500（＝50% 油門）照搬＝不設限 | 〔原〕`PSC:259-271、1838-1839`；`PID:274、286-296`〔推：應乘多少〕 |
| `Q_ANGLE_MAX`（4.6.3，cdeg）；Copter `ANGLE_MAX` | `Q_A_ANGLE_MAX`（deg）；Copter `ATC_ANGLE_MAX` | **×0.01** | cdeg→deg；也從 `Q_` 群組搬到 `Q_A_` 群組 | 1500 照抄＞80，PreArm「ANGLE_MAX must be >= 10 and <= 80」擋解鎖 | 〔原〕`ATT:1156-1191、1522-1524` |
| `Q_A_SLEW_YAW`；Copter `ATC_SLEW_YAW` | `Q_A_RATE_WPY_MAX`；`ATC_RATE_WPY_MAX` | **×0.01** | cdeg/s→deg/s | 自動模式航向斜率快 100 倍（仍受 `Q_A_RATE_Y_MAX` 限制） | 〔原〕`ATT:1168、1184` |
| `Q_A_ACCEL_{R,P,Y}_MAX`；Copter `ATC_ACCEL_*_MAX` | `Q_A_ACC_{R,P,Y}_MAX`；`ATC_ACC_*_MAX` | **×0.01** | cdeg/s²→deg/s² | 角加速度幾乎不受限，姿態響應比原廠激進很多 | 〔原〕`ATT:1169-1171、1185-1187` |
| `Q_LOIT_SPEED`、`_ACC_MAX`、`_BRK_ACCEL`、`_BRK_JERK`；Copter `LOIT_*` 同組 | `Q_LOIT_SPEED_MS`、`_ACC_MAX_M`、`_BRK_ACC_M`、`_BRK_JRK_M`；Copter `LOIT_*_MS/_M` | **×0.01** | cm→m | 500 m/s 之類的上限，形同不限 | 〔原〕`LOI:261-296` |
| `Q_WP_SPEED`、`_RADIUS`、`_SPEED_UP`、`_SPEED_DN`、`_ACCEL`、`_ACCEL_Z`、`_ACCEL_C`；Copter `WPNAV_*` 同組 | `Q_WP_SPD`、`_RADIUS_M`、`_SPD_UP`、`_SPD_DN`、`_ACC`、`_ACC_Z`、`_ACC_CNR`；Copter `WP_*` | **×0.01** | cm→m | 例：`Q_WP_RADIUS_M` 200 ＝ 200 m 航點半徑 | 〔原〕`WPN:116-162` |
| Copter `PILOT_SPEED_UP`／`DN`、`PILOT_ACCEL_Z`（影片時代，cm） | Copter `PILOT_SPD_UP`／`DN`、`PILOT_ACC_Z`；QuadPlane `Q_PILOT_SPD_UP`／`DN`、`Q_PILOT_ACCEL_Z`（m） | **×0.01** | cm→m（QuadPlane 早在 4.5 就換成 m；影片的 Copter 舊值是 cm） | 數值大 100 倍 | 〔原〕`COP:1323-1332`；`QP:822-826` |
| 更舊（4.5 以前）：`Q_VELZ_MAX`、`Q_VELZ_MAX_DN`、`Q_ACCEL_Z`、`Q_LAND_SPEED`、`TRIM_ARSPD_CM`、`LIM_ROLL_CD`、`LIM_PITCH_MAX/MIN` | `Q_PILOT_SPD_UP/DN`、`Q_PILOT_ACCEL_Z`、`Q_LAND_FINAL_SPD`、`AIRSPEED_CRUISE`、`ROLL_LIMIT_DEG`、`PTCH_LIM_MAX/MIN_DEG` | **×0.01** | cm→m、cdeg→deg（4.6.3 原廠檔已是新名；只有很舊的檔才會遇到） | — | 〔原〕`QP:822-826`；`PLP:1517-1531`；`ArduPlane/ReleaseNotes.txt:1880-1898` |

### 4.2 名稱改了、數值照搬，但**用名字寫入會失敗**

| 舊名 | 新名（874611a） | 備註 | 依據 |
|---|---|---|---|
| `Q_P_POSZ_P`、`Q_P_POSXY_P` | `Q_P_D_POS_P`、`Q_P_NE_POS_P` | 同儲存索引（2、5），刷機時 EEPROM 值保留；用名字寫舊名被拒 | 〔原〕`PSC:96-114`；〔原463〕`PSC:93-98、239-244` |
| `Q_P_VELZ_{P,I,D,FF,FLTE,FLTD}`、`Q_P_VELXY_{…}`、`Q_P_ACCZ_{FLTT,FLTE,FLTD,NTF,NEF}` | `Q_P_D_VEL_*`、`Q_P_NE_VEL_*`、`Q_P_D_ACC_*` | 轉換表 ×1 | 〔原〕`PSC:1827-1875` |
| `Q_P_JERK_XY`、`Q_P_JERK_Z`（4.6.3）；`Q_P_NE_JERK`、`Q_P_D_JERK`（4.7.1、官網 latest） | `Q_P_JERK_NE`、`Q_P_JERK_D` | 同儲存索引 10、11；**4.7.1 的 .param 寫進 874611a 會被拒，反之亦然** | 〔原〕`PSC:129-145`；〔原471〕`PSC:129-145` |
| `ARSPD_FBW_MIN`／`MAX` | `AIRSPEED_MIN`／`MAX` | 4.5 改名，同 key 120 | 〔原〕`ArduPlane/Parameters.h:179-180` |
| `Q_THR_MIN_PWM`／`MAX_PWM`、`Q_YAW_RATE_MAX`、`Q_WVANE_MINROLL` | `Q_M_PWM_MIN`／`MAX`、`Q_PLT_Y_RATE`、`Q_WVANE_ANG_MIN` | 2021–2022 的轉換，4.6.3 已是新名 | 〔原〕`QP:639-651` |
| `ARMING_CHECK` | `ARMING_SKIPCHK` | **不是倍率而是語意反相**：CHECK＝0 ⇒ SKIPCHK＝−1（全跳過）；CHECK bit0（ALL）＝0 ⇒ SKIPCHK＝(~CHECK)&0x1FFFFE；bit0＝1 ⇒ 0 | 〔原〕`AP_Arming.cpp:226-257` |

### 4.3 同名，但換韌體後值會悄悄變（板上沒存過時）

| 參數 | 4.6.3（韌體預設） | 874611a／4.7.1（韌體預設） | 依據 | 專案觀察（〔專〕檔案現況值，不是建議值） |
|---|---|---|---|---|
| `Q_A_INPUT_TC`（Plane 預設） | 0.2 | 0.15 | 〔原463〕`ATT:8-10`；〔原〕`ATT:9-11` | Hero 原廠檔沒寫這一行 ⇒ Hero 真機（4.6.3）跑 0.2、874611a 上跑 0.15；Pioneer 原廠檔明寫 0.2〔專：PRJ-VENDOR-P／H〕 |
| `Q_A_ANGLE_MAX`、`Q_A_SLEW_YAW` 等 | 用舊名載入 874611a | 舊名被拒或略過 ⇒ 用新韌體預設 | 〔原〕`GCS_Param.cpp:279-282`；`AP_Param.cpp:2366-2380、2566-2579` | 以 Pioneer 原廠檔為例：`Q_ANGLE_MAX 1500` 被丟掉，實際跑預設 30°；`Q_A_SLEW_YAW 500` 被丟掉，實際跑 60 deg/s〔專＋推〕 |

### 4.4 數值與單位都不能從 Copter 教學直接搬的

- **LOG_BITMASK**：位元表不同（§5），只能逐位對照 874611a Plane 的定義勾選。〔原〕
- **Copter 預設 ≠ Plane 預設**：例如 `Q_A_RAT_RLL_P` 函式庫 0.135、Plane 0.25；`Q_A_RAT_*_SMAX` 函式庫 0、Plane 50。教學裡「預設是多少」多半指函式庫預設。〔原：`QP:581-607`〕
- **影片時代 Copter 的 cm、cdeg 單位**：`ANGLE_MAX`（作者明說他版本以 centidegree 計〔[V3-47 31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)〕）、`ATC_ACCEL_*_MAX`（cdeg/s²）、`LOIT_*`、`WPNAV_*`、`PILOT_*`（cm），換到 874611a 都要 ×0.01；`PSC_ACCZ_*` 要 ×0.1。〔原〕

### 4.5 韌體什麼時候會自動換算〔原〕

自動換算在 `QuadPlane::setup()` 執行（`QP:818-838`：先 `setup_defaults()`，再轉 q_conversion_table、centi 參數、姿態、位置、航點、loiter），四個條件都要成立：

1. **`Q_ENABLE=1` 且開機時沒有解鎖**（setup 開頭就檢查）；之後才打開 `Q_ENABLE` 的，要重開機才轉。
2. **舊名在 EEPROM 有存值**（`AP_Param.cpp:1991-1996`）；沒存過＝當時是舊預設，直接用新預設（新舊預設換算後相等，§4.3 例外）。
3. **該組的「旗標參數」還沒 `configured()`**。`configured()` 包含 defaults 檔（`AP_Param.cpp:1426-1430`）。各組旗標：位置控制只看 `Q_P_D_ACC_P`（`PSC:1820`，第一次轉完會強制存它當「已轉過」，`PSC:1893-1894`）；姿態看 `Q_A_ANGLE_MAX`（`ATT:1161`）；Loiter 看四個新名任一（`LOI:266`）；WPNav 看七個新名任一（`WPN:121-125`）。⇒ **SITL `--defaults` 或內嵌 defaults 只要含任一新名旗標，整組轉換都會被跳過**。
4. **新名本身在 storage 沒有值**（`AP_Param.cpp:2007`）。另有邊界情況：比較的是「未縮放的舊值」與「新參數目前值」，兩個數字剛好相等就不轉（`AP_Param.cpp:2029`）。

4.7.1 → 874611a 不需要轉換：名稱（除 jerk）與索引相同；4.7.1 開機時已存了 `Q_P_D_ACC_P` 旗標，874611a 直接跳過。〔原＋原471〕

---

## 5. Copter 有、QuadPlane 沒有（或語意不同）的參數

| Copter 參數／概念 | 在 874611a QuadPlane 的狀況 | 依據 |
|---|---|---|
| `ATC_LAND_{R,P,Y}_MULT`（著地降增益） | `Q_A_LAND_*_MULT` **存在但沒有作用**：ArduPlane 不呼叫 `landed_gain_reduction()` | 〔原〕全樹 `.cpp` 只有 `ArduCopter/mode.cpp:502` 呼叫；定義在 `ATT:289-305` |
| 多旋翼 AutoTune 模式與 `AUTOTUNE_*` | QuadPlane 用 `Q_AUTOTUNE_*`／模式 22，**只在 SITL 編入**；HIL 板沒有。Plane 的 `AUTOTUNE_AXES`／`AUTOTUNE_LEVEL` 是**固定翼** AutoTune（`PLP:1227-1232`），名稱像但不是同一個 | 〔原〕`ArduPlane/qautotune.h:10-12`；〔build〕C8／O1 `mode_qautotune.cpp` 目的檔大小 0 |
| `ANGLE_MAX`（Copter 874611a 為 `ATC_ANGLE_MAX`） | `Q_A_ANGLE_MAX`；而且 QSTABILIZE／QHOVER 的 roll／pitch 上限還要取固定翼 `ROLL_LIMIT_DEG`、`PTCH_LIM_*_DEG` 的較小者，除非設 `Q_OPTIONS` bit14 | 〔原〕`ATT:157-164`；`ArduPlane/mode_qstabilize.cpp:30-38、90-101`（出自 [`video_notes.md` V3-47](video_notes.md#v3-47) 的核對） |
| `PILOT_ACC_Z`（Copter 874611a） | QuadPlane 叫 `Q_PILOT_ACCEL_Z`（不是加 `Q_` 那麼簡單） | 〔原〕`COP:1136-1143`；`QP:57-64` |
| `FS_THR_ENABLE`／`FS_THR_VALUE`（Copter 油門失效保護） | Plane 沒有這兩個名字，用 `THR_FAILSAFE`／`THR_FS_VALUE`，語意不同；**本專案 policy 在 Q15／Q25 未決前拒寫 `THR_FAILSAFE`、`FS_*`**（CLAUDE.md） | 〔原：SRC-874-NAMES 有 `THR_FAILSAFE`、`THR_FS_VALUE`，沒有 `FS_THR_*`〕；語意差異細節未在本次核對 |
| `BATT_FS_LOW_ACT` 等電池失效保護 | 函式庫同名，但動作代碼依載具定義（**未核對**）；A8 清單沒有這些子參數（`BATT_MONITOR` 是 ENABLE 旗標，0 時隱藏子參數；不在清單不等於不存在，§1.4） | 〔原：清單〕；動作代碼未驗證 |
| `LOG_BITMASK` 位元 | 位元表不同。Copter：6 RCIN、10 RCOUT、11 OPTFLOW、12 PID、13 COMPASS、14 INAV、15 CAMERA、17 MOTBATT、18 IMU_FAST、19 IMU_RAW、20 VIDEO_STAB、21 FTN_FAST。Plane：6 停用、10 COMPASS、11 TECS、12 CAMERA、13 RC（RCIN＋RCOU）、14 SONAR、15 停用、19 IMU_RAW、20 ATTITUDE_FULLRATE、21 VIDEO_STAB、22 NOTCH_FULLRATE；**Plane 沒有獨立 PID 位元**，PIQx 跟著 bit0／1／20 寫 | 〔原〕`ArduCopter/defines.h:94-115`；`ArduPlane/defines.h:102-121` |
| 油門型陷波 `INS_HNTCH_MODE`=1 | 函式庫同名；QuadPlane 只用**升力馬達**推力輸出追蹤，固定翼飛行時升力馬達停轉，陷波會被關掉 | 〔原〕`AP_Vehicle.cpp:813-837`；`HN:285-325` |
| ESC 轉速型陷波（MODE 3） | 非 multi-source 時取所有回報轉速的 ESC 平均；4+1 若前推 ESC 也回報，懸停時會把平均拉低（〔推〕待驗證） | 〔原〕`AP_Vehicle.cpp:878-891`（出自 [`video_notes.md` V2-09](video_notes.md#v2-09) 的核對） |
| `MOT_THST_HOVER` 學習 | QuadPlane 另加條件：VTOL 飛行中、垂直速度目標 0、前推油門 ≤ THR_MIN+10、\|vz\|<0.6 m/s、\|roll\|、\|pitch\|<5°、**有空速估計且 < 0.3×`AIRSPEED_MIN`** | 〔原〕`QP:1918-1960` |
| 角速度迴圈時序、`INPUT_TC`、主迴圈頻率 | 見 §2 編譯差異表 | 〔原〕 |
| 姿態控制只靠馬達 | VTOL 模式中**固定翼舵面也由 `RLL_RATE_*`／`PTCH_RATE_*` 以 Q 的角速度目標驅動**，固定翼積分會衰減；有空速時 Q 增益的效果混入舵面效應 | 〔原〕`ArduPlane/Attitude.cpp:155-187、218-241` |
| `WPNAV_*` 管整段自動飛行 | `Q_WP_*` 只管 AUTO 的 VTOL 航段，另被 QRTL、VTOL 降落接近、VTOL 起飛拿來當速度與加速度上限；固定翼航段走 L1／TECS，到達半徑用 `WP_RADIUS` | 〔原〕`QP:2204-2213、3233-3275、3329-3358`；`commands_logic.cpp:1196-1203`（出自 [`video_notes.md` V5-37、V5-41](video_notes.md#v5-37) 的核對） |
| 馬達失效補償（thrust boost） | 函式庫相同，但「失衡」判定只對 6 顆以上馬達成立；四旋翼升力組的 boost 比例不會上升（〔推〕） | 〔原〕`AP_MotorsMatrix.cpp:446-455`；`MOT:813-817`；`QP:4904-4973` |
| 馬達輸出通道 | `SERVOn_FUNCTION` 33–36（Motor1–4）同義，但 4+1 原廠檔的升力馬達在 SERVO9–12、前推在 SERVO3（function 70）；影片的遮罩值（例如 `RPM1_ESC_MASK`）要依實際配線重算 | 〔專〕原廠參數換算檔（出自 [`video_notes.md` V2-11](video_notes.md#v2-11)）；〔影〕[V2-11 05:38](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=338s) |
| **只有 QuadPlane 有、Copter 沒有** | `Q_TRANSITION_MS`、`Q_TRANS_*`、`Q_TRAN_PIT_MAX`、`Q_BACKTRANS_MS`、`Q_ASSIST_*`、`Q_OPTIONS`、`Q_FWD_*`、`Q_VFWD_*`、`Q_BCK_PIT_LIM`、`Q_WVANE_*`、`Q_TRIM_PITCH`、`Q_THROTTLE_EXPO`、`Q_TKOFF_*`、`Q_THRST_LOSS_OPT`、`AIRSPEED_*`、`RLL_RATE_*`、`PTCH_RATE_*`、`YAW_RATE_*`、`*2SRV_*`、`TECS_*`、`SCALING_SPEED` | 〔原：SRC-874-NAMES 與 §3.6–3.8 的行號〕 |

---

## 6. 官網最新參數表（及官方調參頁）與 874611a 不一致之處

官方 latest 參數頁標題是「Full Parameter List of Plane latest V4.8.0 dev」，頁面自己說明是從最新原始碼自動產生、可能含尚未進穩定版的參數；**頁面沒有 Default 欄**（預設值要看原始碼或板上讀回）〔官〕。DOC-PL 選出的 384 個參數中 292 個與 874611a A8 清單重疊；不重疊的多數是被 `*_ENABLE`／`*_TYPE` 隱藏的子參數（例如 `FFT_ENABLE=0` 時其他 `FFT_*`），**不在清單不等於韌體沒有**（§1.4）。表中「官網 latest 寫的」範圍、單位都是官方文件原文（全參數表由原始碼自動產生、沒有 wiki commit），不是本專案的建議值；套用前要確認目標韌體版本與機體。以下是確認過原始碼的真差異：

| # | 官網 latest 寫的 | 874611a 原始碼 | 影響 | 依據 | 狀態 |
|---|---|---|---|---|---|
| 1 | [`Q_P_NE_JERK`](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-jerk)、[`Q_P_D_JERK`](https://ardupilot.org/plane/docs/parameters.html#q-p-d-jerk)（與 4.7.1 官方表相同） | `Q_P_JERK_NE`、`Q_P_JERK_D`；官網表**沒有**這兩個名字 | 照官網名寫入 874611a 會回 `DOES_NOT_EXIST` | `PSC:129-145` | 原始碼證實 |
| 2 | [`Q_YAW_RATE_MAX`](https://ardupilot.org/plane/docs/parameters.html#q-yaw-rate-max)（官方原文，全參數表：deg/s，50–500；4.6.3、4.7.1 表也有） | 只剩 `@Param` 註解，**沒有 `AP_GROUPINFO`**（「YAW_RATE_MAX index 25」）；值在 2022-07 搬到 `Q_PLT_Y_RATE` | 這個名字在 874611a 不存在（A8 清單也沒有）；文件產生器把孤兒註解也列了出來〔推：成因〕 | `QP:106-114、644` | 原始碼證實 |
| 3 | [`RLL2SRV_ACCEL`](https://ardupilot.org/plane/docs/parameters.html#rll2srv-accel)、[`PTCH2SRV_ACCEL`](https://ardupilot.org/plane/docs/parameters.html#ptch2srv-accel)（官方原文，全參數表：deg/s²，0–2500；4.6.3、4.7.1 表沒有） | 沒有 | 固定翼角加速度整形是比 874611a 新的功能 | `RC` var_info（`RC:28-139`）只有 `2SRV_TCONST`、`2SRV_RMAX`、`_RATE_*` | 原始碼證實（不存在）；功能內容僅官方文件 |
| 4 | [`INS_HNTCH_ESCMSK`](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-escmsk)、`INS_HNTC2_ESCMSK`（及 HNTC3／4；4.6.3、4.7.1 表沒有） | 沒有 | ESC 轉速陷波不能選 ESC；874611a 的 MODE 3 取全部回報 ESC 的平均 | `HN:61-144`（var_info 無 ESCMSK）；`AP_Vehicle.cpp:878-891` | 原始碼證實 |
| 5 | `Q_A_RAT_*_NTF/NEF`、`RLL/PTCH/YAW_RATE_NTF/NEF` 範圍 **0–8**（官方原文，全參數表），說明加「zero disables」 | `@Range 1 8`（0 仍代表不用，見 PID 預設 0） | 只是文件範圍不同；填值前以 874611a 為準 | `ATTM:99、105、197、203、295、302` | 原始碼證實 |
| 6 | `Q_A_RAT_YAW_NTF` 沒有單位（4.6.3 官方表寫 hertz） | 原始碼仍有 `@Units: Hz`（註解筆誤；它是索引） | 不要把 YAW_NTF 當頻率填 | `ATTM:295-296` | 原始碼證實 |
| 7 | `INS_HNTC4_*` 整組 | 預設不編入（只有陷波器數量設 >3 才有）；A8 清單沒有 `INS_HNTC4_ENABLE`，C8／O1 二進位沒有 `_HNTC4_` 字串 | 874611a 最多 3 組 | `AP_InertialSensor_config.h:65-69`；〔build〕 | 原始碼證實＋build |
| 8 | [`ARSPD_ENABLE`](https://ardupilot.org/plane/docs/parameters.html#arspd-enable) | Plane 編譯時不產生這個參數（`ENABLE_PARAMETER` 對 ArduPlane 為假） | 空速計啟用不靠它 | `libraries/AP_Airspeed/AP_Airspeed.cpp:95-106` | 原始碼證實 |
| 9 | [`Q_P_D_ACC_FF`](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-ff) 說從 4.6 升級要 ×0.1；[`Q_P_D_ACC_PDMX`](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-pdmx) 說 `_ACCZ_P * 0.1` | 轉換表兩者都 ×1；PDMX 的說明是複製貼上錯誤（874611a 原始碼與官網同錯） | §4.1 | `PSC:228-233、266-271、1834、1839` | 原始碼證實 |
| 10 | [`Q_P_D_ACC_IMAX`](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-imax)、`_PDMX` 單位「decipercent」 | 原始碼同樣標 `d%`，但範圍 0–1、實際是正規化油門 | 不要把 0.8 讀成 0.08% | `PSC:213-219、266-271` | 原始碼證實 |
| 11 | 官方 [VTOL Tuning Overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（wiki commit `f17043f60f`）的 Altitude Tuning 段仍寫舊名 `Q_P_POSZ_P`；加速度增益已改寫成新名 `Q_P_D_ACC_*`，但那次 commit 只改名，舉例的比例與數值仍是改名前（`Q_P_ACCZ_*`）的尺度；[Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)（wiki commit `00305d7f49`）Step 7 則有附註說 4.6 以前叫 `Q_P_ACCZ_*`、數值大 10 倍。這些是官方文件原文，不是本專案的建議值；數字本檔不轉錄（見 [`official_docs_notes.md`](official_docs_notes.md) §4.1 C4） | 874611a 是 `Q_P_D_POS_P`、`Q_P_D_ACC_*`（×0.1） | Overview 的數字不能照字面用在 874611a | `PSC:96-102、1880-1891`；官方頁內容出自 [`video_notes.md`](video_notes.md) [V3-49](video_notes.md#v3-49)、[V4-01](video_notes.md#v4-01)、[V4-07](video_notes.md#v4-07)、[V4-31](video_notes.md#v4-31) 的核對與 [`official_docs_notes.md`](official_docs_notes.md) §0、§1.2 | 僅官方文件（頁面敘述）＋原始碼證實（新名） |

4.6.3 官方表 → 874611a 的「說明文字改寫但參數同名」：`Q_M_SAFE_TIME`（改成「解鎖後允許 spool 轉換前的延遲」）、`Q_M_SPOOL_TIM_DN`（改成「油門上限往零下降的時間」），874611a 原始碼與 latest 官網一致（`MOT:213-236`）〔原〕。

---

## 7. Log message 欄位與單位（874611a）

### 7.1 讀法與共通規則〔原〕

- **縮放規則照 pymavlink**：數值只依格式字元縮放（`c`／`C`／`e`／`E` ×0.01、`L` ×1e-7）；FMTU 的倍率字元不改數值，只在該欄沒有格式縮放時改單位字首（例 `ESC.CTot`：`a`＋`C` → mAh）。倍率 `-` 在 MULT 表的值是 0，意思是「無倍率」，**不是乘 0**。依據：`modules/mavlink/pymavlink/DFReader.py:36-58、161-176、240-255`；`libraries/AP_NavEKF3/AP_NavEKF3_Logging.cpp:38`。`LogStructure.h:86-91` 的註解寫法與實際用法不一致，兩種規則不可同時套。
- **下表「單位」欄是讀出後的實際單位**（必要時已依原始碼覆寫錯誤的 FMTU）。`TimeUS` 一律是 µs（×1e-6 成 s）。
- **動態訊息**（TECS、FTN*、FCN*、ESCX、QWIK、ATUN…）的 ID 在執行時分配，FMT＋FMTU 第一次使用時才補寫，可能出現在 log 中間；**不要寫死 ID**。固定 ID 只有 Plane enum（CTUN 0、NTUN 1、STAT 2、QTUN 3、PIQR 4、PIQP 5、PIQY 6、PIQA 7、PIDG 8、AETR 9、OFG 10、TSIT 11、TILT 12、RFNS 13）與 FMT 128、PARM 32（`ArduPlane/defines.h:84-100`、`libraries/AP_Logger/LogStructure.h:1312-1409`）。
- **全域門檻**：已解鎖或 `LOG_DISARMED`≠0（`AP_Logger.cpp:643-660`、`AP_Logger_Backend.cpp:471-511`）；`LOG_*_RATEMAX`>0 時 streaming 訊息（RATE、PIQx、IMU…）會被抽樣（`AP_Logger_Backend.cpp:738-800`）——頻譜分析的取樣率用實際 `TimeUS` 差估，不要假設 `SCHED_LOOP_RATE`。
- **LOG_BITMASK（Plane）**：0 ATTITUDE_FAST（ATT＋PIQx＋PIDx 25 Hz）、1 ATTITUDE_MED（10 Hz）、2 GPS、3 PM、4 CTUN（含陷波 FTN／FCN 25 Hz、FFT FTN1／FTN2）、5 NTUN、7 IMU（IMU、VIBE、BARO、ARSP）、8 CMD、9 CURRENT（BAT）、10 COMPASS、11 TECS、12 CAMERA、13 RC（RCIN、RCI2、RCOU、AETR）、14 SONAR、19 IMU_RAW（GYR／ACC）、20 ATTITUDE_FULLRATE（ATT／PIQx 改主迴圈頻率）、21 VIDEO_STAB、22 NOTCH_FULLRATE。預設 65535＝bit0–15。**RATE、ANG、QTUN、PSCx、MOTB、ATSC、MODE、ARM、EV、ERR、MSG、ESC、STAT 不受 LOG_BITMASK 控制**。〔原：`ArduPlane/defines.h:102-121`、`PLP:628-633`、`ArduPlane/Plane.cpp:271-339`〕

### 7.2 各訊息

**RATE**（`Qfffffffffffff`）— 已解鎖、（`in_vtol_mode()` 或輔助飛行）、VTOL 馬達非 SHUT_DOWN、非 systemid 時，**每個主迴圈**寫一筆；不受 LOG_BITMASK。〔原：`QP:1810-1842`；`libraries/AC_AttitudeControl/LogStructure.h:122-154`；`libraries/AC_AttitudeControl/AC_AttitudeControl_Logging.cpp:31-79`〕

| 欄位 | 單位 | 意義 |
|---|---|---|
| `RDes`／`R`、`PDes`／`P`、`YDes`／`Y` | deg/s | 機體角速度目標／陀螺量測（`P` 是俯仰角速度，不是 P 項） |
| `ROut`、`POut`、`YOut` | 正規化 | 混控輸出（含 FF） |
| `ADes`、`A` | **m/s²，上為正**（FMTU 標 cm/s²，是錯的） | 垂直加速度目標／量測 |
| `AOut` | 0..1 | `motors->get_throttle()` |
| `AOutSlew` | 未標 | 油門輸出斜率 |

**PIQR／PIQP／PIQY／PIQA**（`QffffffffffB`，欄位 `TimeUS,Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags`；單位字元全是 `-`，工具要自己標）— VTOL 角速度控制器 100 ms 內有跑時，跟 ATT 一起寫（bit0 25 Hz／bit1 10 Hz／bit20 主迴圈）。〔原：`ArduPlane/Log.cpp:29-39`；`libraries/AP_Logger/LogStructure.h:681-684`；`libraries/AP_Logger/LogFile.cpp:503-543`；`PID:196-311`〕

| 欄位 | PIQR／PIQP／PIQY（`Q_A_RAT_*`） | PIQA（`Q_P_D_ACC_*`） |
|---|---|---|
| `Tar`、`Act`、`Err` | **rad/s**（`Err` 是濾後誤差，不一定等於 Tar−Act） | **m/s²，NED 下為正** |
| `P`、`I`、`D`、`FF`、`DFF` | 正規化混控輸出（−1..1 量級） | 正規化推力，下為正（實際送 `set_throttle_out(−…)`，爬升時 P／I 多為負） |
| `Dmod` | SMAX 斜率限制器的縮放（≤1；**同時乘在 P 與 D**，最低約 0.1） | 同左（對應 `Q_P_D_ACC_SMAX`） |
| `SRate` | (P+D)×scale 的峰值斜率（Q 控制器 scale＝1） | 同左 |
| `Flags` | bit0 LIMIT（輸出飽和、I 只准縮）、bit1 PD_SUM_LIMIT（PDMX 截斷）、bit2 RESET、bit3 I_TERM_SET | 同左 |

**QTUN**（`QffffffeccfBB`）— 已解鎖且 VTOL 馬達 250 ms 內作用過，約 25 Hz；不受 LOG_BITMASK。〔原：`ArduPlane/Log.cpp:420-439`；`QP:1834-1838、3703-3769`〕

| `ThI` | `ABst` | `ThO` | `ThH` | `DAlt`／`Alt`／`BAlt` | `DCRt`／`CRt` | `TMix` | `Trn` | `Ast` |
|---|---|---|---|---|---|---|---|---|
| 油門輸入 0..1 | angle boost | 油門輸出 0..1 | 懸停油門估計 | m（`BAlt` 格式 `e`，讀出已是 m） | m/s（格式 `c`，讀出已是 m/s） | throttle mix | SLT 轉換：0 AIRSPEED_WAIT、1 TIMER、2 DONE | 輔助旗標：bit0 in_assisted_flight、1 forced、2 speed、3 alt、4 angle、5 fw_force、6 spin_recovery |

**PSCN／PSCE／PSCD**（`Qfffffffff`；874611a 全公尺制、NED，PSCD 下為正；舊版 `PSCZ` 在 874611a 不存在）— 跟 QTUN 同時寫（約 25 Hz），N／E 需水平控制器作用中、D 需垂直控制器作用中；不受限流。欄位：`DPx`（desired 位置 m）、`TPx`（target 位置 m）、`Px`（估計位置 m）、`DVx`／`TVx`／`Vx`（m/s）、`DAx`／`TAx`／`Ax`（m/s²）。〔原：`libraries/AC_AttitudeControl/AC_PosControl_Logging.cpp:13-50`；`libraries/AC_AttitudeControl/LogStructure.h:15-68`〕

**VIBE**（`QBfffI`）— bit7 IMU，25 Hz，每顆使用中的加速度計一筆：`IMU`（序號）、`VibeX/Y/Z`（m/s²）、`Clip`（累計截波次數，看增量）。〔原：`libraries/AP_InertialSensor/AP_InertialSensor_Logging.cpp:81-101`〕

**ISBH**（`QHBBHHQf`）／**ISBD**（`QHHaaa`）— `INS_LOG_BAT_MASK`≠0，且 LOG_BITMASK bit0–15 任一為 1。ISBH：`N`（批次序號）、`type`（0 加速度計、1 陀螺）、`instance`、`mul`、`smp_cnt`、`SampleUS`（µs）、`smp_rate`（Hz）。ISBD：`N`、`seqno`、`x/y/z`（int16[32]，**÷ISBH.mul** 才是物理值：type0 m/s²、type1 rad/s；FMTU 一律標 m/s²，陀螺批次是錯的）。〔原：`libraries/AP_InertialSensor/LogStructure.h:74-113`；`AP_InertialSensor_Logging.cpp:105-141`；`BS:245-290`〕

**FTN／FTNS**（陷波目標頻率）與 **FCN／FCNS**（主陀螺陷波實際中心頻率）— 每個已啟用的陷波器實例；bit22 ⇒ 主迴圈頻率，否則 bit4 ⇒ 25 Hz。FTN（`QBBffffffffffff`）：`I`（0＝HNTCH、1＝HNTC2…）、`NDn`（作用中的頻率數）、`NF1`–`NF12`（Hz）；只有單一頻率時改寫 FTNS（`QBf`：`I`、`NF`）。FCN（`QBHffffffffffff`）：`I`、`NF`（濾波器總數）、`CF1`–`CF6`（一次諧波 Hz）、`HF1`–`HF6`（二次諧波 Hz）；單一來源時寫 FCNS（`QBff`）。機上 FFT 另有 FTN1（`PkAvg`、`BwAvg` Hz，`SnX/Y/Z` dB，`FtX/Y/Z` %，`Tc` µs）與 FTN2（各峰逐軸 Hz）。〔原：`AP_InertialSensor_Logging.cpp:145-201`；`HN:446-520`；`FFT:976-1074`〕

**MODE**（`QMBB`）— 每次換模式、開新 log 時補寫一次：`Mode`＝`ModeNum`（同值，Plane 模式編號，§8）、`Rsn`（ModeReason，§8）。不受 LOG_BITMASK。〔原：`LogFile.cpp:472-483`；`libraries/AP_Logger/LogStructure.h:451-457`〕

**ARM**（`QBIBB`）— 解鎖／上鎖成功時，同時寫 EV ARMED(10)／DISARMED(11)：`ArmState`（1＝已解鎖）、`ArmChecks`（＝(~`ARMING_SKIPCHK`)&0x1FFFFE，bit1–20 為啟用中的檢查：1 BARO、2 COMPASS、3 GPS、4 INS、5 PARAMETERS、6 RC、7 VOLTAGE、8 BATTERY、9 AIRSPEED、10 LOGGING、11 SWITCH、12 GPS_CONFIG、13 SYSTEM、14 MISSION、15 RANGEFINDER、16 CAMERA、17 AUX_AUTH、18 VISION、19 FFT、20 OSD）、`Forced`（1＝強制）、`Method`（0 RUDDER、1 MAVLINK、2 AUXSWITCH、3 MOTORTEST、4 SCRIPTING…13 LANDED、16 RADIOFAILSAFE、17 DISARMDELAY、28 AUTOLANDED、32 LANDING、100 UNKNOWN；全表在 [`data/S3.json`](data/S3.json)）。〔原：`AP_Arming.cpp:317-322、2121-2146`；`libraries/AP_Arming/AP_Arming.h:26-93`〕舊版 log 的 `ArmChecks` 定義未在本樹確認，不可跨版本直接比較。

**RCOU**（`QHHHHHHHHHHHHHH`）— bit13 RC，**25 Hz**：`C1`–`C14`（PWM µs；15–18 另寫 RCO2、19–32 寫 RCO3）。哪個通道是哪顆升力馬達要對 `SERVOn_FUNCTION`（33–36＝Motor1–4）。只有 25 Hz，看馬達飽和／不平衡可以，看高頻振盪要用 RATE。〔原：`LogFile.cpp:193-259`；`ArduPlane/Log.cpp:294-304`〕

**MOTB**（`QfffffB`）— 已解鎖、VTOL 馬達作用中且非 SHUT_DOWN，10 Hz；不受 LOG_BITMASK：`LiftMax`（電壓補償的最大升力增益）、`BatVolt`（濾波電壓 ÷ `Q_M_BAT_VOLT_MAX` 的比值）、`ThLimit`（電流限制造成的油門上限）、`ThrAvMx`（保姿態可用的平均油門上限）、`ThrOut`、`FailFlags`（bit0 thrust_boost、bit1 thrust_balanced；正常為 2）。全部無因次。〔原：`MOT:428-441`；`QP:1828-1832`〕

**ESC**（`QBffffcfcf`）— 需 ESC 遙測；有新資料時寫（不固定頻率），不受 LOG_BITMASK：`Instance`、`RPM`、`RawRPM`（rpm；是 eRPM 還是機械轉速依後端與 `SERVO_BLH_POLES`，**未確認**）、`Volt`（V）、`Curr`（A）、`Temp`（degC，格式 `c`）、`CTot`（mAh）、`MotTemp`（degC）、`Err`（%）。〔原：`libraries/AP_ESC_Telem/LogStructure.h:10-34`；`AP_ESC_Telem.cpp:671-717`〕

**BAT**（`QBfffffcfBBB`）— bit9 CURRENT，10 Hz；**`BATT_MONITOR=0` 時沒有電池實例、不寫**（本專案 HIL 板快照註記 `BATT_MONITOR=0`，HIL log 可能沒有 BAT〔專〕）：`Inst`、`Volt`（V）、`VoltR`（估計靜置電壓 V）、`Curr`（A）、`CurrTot`（mAh）、`EnrgTot`（Wh）、`Temp`（degC）、`Res`（估計內阻 Ω）、`RemPct`（%）、`H`（健康）、`SH`（健康狀態 %）。〔原：`libraries/AP_BattMonitor/AP_BattMonitor.cpp:749-781`；`libraries/AP_BattMonitor/LogStructure.h:9-37`〕

### 7.3 Log 陷阱（摘要）〔原〕

1. RATE（deg/s、主迴圈）與 PIQx（rad/s、ATT 頻率）單位與頻率都不同：頻譜／延遲用 RATE，P／I／D 分量用 PIQx。
2. 正負號：PIQA 下為正，RATE.ADes／A 上為正。
3. 固定翼 PIDR／PIDP 的 `Err` 是 AC_PID 內部 rad/s×scaler²，**不是** Tar−Act（`libraries/APM_Control/AP_FW_Controller.cpp:74-86`）。
4. Q 模式中 PIDR／PIDP 照寫、但可能是停住的值；Q_ASSIST 輔助時固定翼模式也會出現 RATE／PIQx。
5. TSIT／TILT 只在尾坐／傾轉啟用才寫；log 裡若出現，代表構型參數不是 4+1（`ArduPlane/tailsitter.cpp:801-806`、`tiltrotor.cpp:400-405`）。
6. HIL 板 `AHRS_EKF_TYPE=10`：ATT 與控制用的是 SIM 真值（`ATT.AEKF`＝10）；XKF* 仍在記，但不是控制用的估計（`libraries/AP_AHRS/AP_AHRS.cpp:498-514`）。
7. ArduPlane 不寫 EV 17／18（LAND_COMPLETE*，那是 Copter 用的）；QuadPlane 落地看 MSG「Land complete」（`QP:3569`）、STAT、ARM.Method。
8. 874611a 沒有 `CTRL` 訊息。

---

## 8. Plane 模式編號（874611a，`ArduPlane/mode.h:38-75`）〔原〕

| 編號 | 模式 | 編號 | 模式 | 編號 | 模式 |
|---|---|---|---|---|---|
| 0 | MANUAL | 10 | AUTO | 19 | **QLOITER** |
| 1 | CIRCLE | 11 | RTL | 20 | **QLAND** |
| 2 | STABILIZE | 12 | LOITER | 21 | **QRTL** |
| 3 | TRAINING | 13 | TAKEOFF | 22 | **QAUTOTUNE**（只有 SITL 編入） |
| 4 | ACRO | 14 | AVOID_ADSB（板上映像未見其符號） | 23 | **QACRO** |
| 5 | FLY_BY_WIRE_A（FBWA） | 15 | GUIDED | 24 | THERMAL |
| 6 | FLY_BY_WIRE_B（FBWB） | 16 | INITIALISING | 25 | LOITER_ALT_QLAND（VTOL） |
| 7 | CRUISE | 17 | **QSTABILIZE** | 26 | AUTOLAND |
| 8 | AUTOTUNE（固定翼） | 18 | **QHOVER** | （9 不用；30 保留給 offboard） | |

`MODE.Mode`＝`MODE.ModeNum`＝`HEARTBEAT.custom_mode` 同一編號。粗體＝VTOL 模式。

**ModeReason**（`MODE.Rsn`，`libraries/AP_Vehicle/ModeReason.h:19-76`）：0 UNKNOWN、1 RC_COMMAND、2 GCS_COMMAND、3 RADIO_FAILSAFE、4 BATTERY_FAILSAFE、5 GCS_FAILSAFE、6 EKF_FAILSAFE、7 GPS_GLITCH、8 MISSION_END、9 THROTTLE_LAND_ESCAPE、10 FENCE_BREACHED、11 TERRAIN_FAILSAFE、12 BRAKE_TIMEOUT、13 FLIP_COMPLETE、14 AVOIDANCE、15 AVOIDANCE_RECOVERY、16 THROW_COMPLETE、17 TERMINATE、18 TOY_MODE、19 CRASH_FAILSAFE、20 SOARING_FBW_B_WITH_MOTOR_RUNNING、21 SOARING_THERMAL_DETECTED、22 SOARING_THERMAL_ESTIMATE_DETERIORATED、**23 VTOL_FAILED_TRANSITION**、**24 VTOL_FAILED_TAKEOFF**、25 FAILSAFE、26 INITIALISED、27 SURFACE_COMPLETE、28 BAD_DEPTH、29 LEAK_FAILSAFE、30 SERVOTEST、31 STARTUP、32 SCRIPTING、33 UNAVAILABLE、34 AUTOROTATION_START、35 AUTOROTATION_BAILOUT、36 SOARING_ALT_TOO_HIGH、37 SOARING_ALT_TOO_LOW、38 SOARING_DRIFT_EXCEEDED、39 RTL_COMPLETE_SWITCHING_TO_VTOL_LAND_RTL、40 RTL_COMPLETE_SWITCHING_TO_FIXEDWING_AUTOLAND、41 MISSION_CMD、42 FRSKY_COMMAND、43 FENCE_RETURN_PREVIOUS_MODE、**44 QRTL_INSTEAD_OF_RTL**、45 AUTO_RTL_EXIT、**46 LOITER_ALT_REACHED_QLAND**、47 LOITER_ALT_IN_VTOL、48 RADIO_FAILSAFE_RECOVERY、**49 QLAND_INSTEAD_OF_RTL**、50 DEADRECKON_FAILSAFE、51 MODE_TAKEOFF_FAILSAFE、52 DDS_COMMAND、53 AUX_FUNCTION、54 FIXED_WING_AUTOLAND、55 FENCE_REENABLE。

---

## 9. 本專案 HIL／SITL 層的舊名殘留與版本差異

### 9.1 舊名被靜默略過的地方〔build＋專〕

- **HIL 內嵌預設**（`build/CubeBlack/processed_defaults.parm`，與 `build/CubeOrangePlus-SimOnHardWare/processed_defaults.parm` 逐行相同，209 行）有一批 874611a 不認識的舊名：`Q_ANGLE_MAX`、`Q_A_SLEW_YAW`、`Q_ACCEL_Z`、`Q_LAND_SPEED`、`Q_VELZ_MAX`、`Q_VELZ_MAX_DN`、`Q_LOIT_ACC_MAX`、`Q_LOIT_BRK_ACCEL`、`Q_LOIT_BRK_JERK`、`Q_LOIT_SPEED`、`Q_P_ACCZ_I`、`Q_P_ACCZ_P`、`Q_P_POSXY_P`、`Q_P_POSZ_P`、`Q_P_VELXY_D/I/P`、`Q_P_VELZ_P`、`Q_WP_ACCEL`、`Q_WP_ACCEL_Z`、`Q_WP_RADIUS`、`Q_WP_SPEED`、`Q_WP_SPEED_DN`、`Q_WP_SPEED_UP`。這些值全部沒有生效，改用函式庫／Plane 預設（內嵌區解析 `AP_Param.cpp:2566-2579` 對不認識的名字直接 `continue`，只有 ENABLE_DEBUG 版才印）。`processed_defaults.parm` 與 apj 內嵌區是否逐位元相同**未驗證**；內嵌預設只在參數沒存過時生效，現役板子的實際值以全表備份為準。
- **SITL base 層**（PRJ-BASE：`vtol_hil/sitl/data/wsl_copy/parm/t6/a_sohw_vtol_defaults.parm`）同樣用舊名（例：第 62 行 `Q_ANGLE_MAX`、第 94 行 `Q_LOIT_SPEED`、第 106–107 行 `Q_P_ACCZ_I/P`、第 109 行 `Q_P_POSZ_P`、第 112 行 `Q_P_VELXY_P`、第 125 行 `Q_WP_SPEED`），874611a 會靜默略過。本專案預檢對 base 層的不認識名字**只列成 `dead_in_base`、不擋**；overlay／recipe／inline 層才會拒跑（`vtol_hil/sitl/layers.py:97-116`）。
- **Pioneer board 層**（PRJ-BOARD-P）用新名覆蓋並在註解寫了換算（以下數字是疊層檔現況值〔專〕，只用來核對倍率，不是建議值），例：`Q_A_ANGLE_MAX,15   # Q_ANGLE_MAX 1500 → renamed x0.01`（第 109 行）、`Q_P_D_ACC_P,0.03   # Q_P_ACCZ_P 0.3 → renamed x0.1`（第 162 行）、`Q_P_NE_VEL_P,0.7`（第 175 行）——×0.1 與 ×0.01 的倍率與原始碼一致（§4.1）。**Hero board 層**（PRJ-BOARD-H）有 `Q_A_ANGLE_MAX`（第 86 行），但**沒有任何 `Q_P_*`**，所以 Hero SITL 的 `Q_P_*` 推定跑韌體預設，而不是 base 層原本寫的舊值〔推；沒有讀回 Hero SITL 的實際值〕。

### 9.2 4.7.1 與 874611a 的非參數行為差異（調參時要知道）〔原＋原471；出處 [`data/renames.md`](data/renames.md) §9。那裡沒有逐條行號，`data/renames.json` 也沒有收這三項；4.7.1 原始檔沒進 repo（只有 sha256 前 16 碼在 [`data/raw_sha256.txt`](data/raw_sha256.txt)），要重驗得重新取 tag `Plane-4.7.1` 的檔〕

- `AP_MotorsMulticopter` 的 spool-up 流程：4.7.1 多一個 `_spin_up_complete` 階段，並在 ground idle 設 spool-up block（4.7.1 的 `quadplane.cpp` 每圈清掉）。
- `AC_Loiter` 的煞停計時：4.7.1 有桿量就重設計時器、且至少延一個迴圈；874611a 只在放桿時判斷。
- `quadplane.cpp` 設 TECS 最小油門的條件：4.7.1 只在 `does_auto_throttle()` 時才設。
- 意義：Pioneer 從 4.7.1 刷成 874611a，在程式碼上是退回到較舊的開發版；同名同值的參數在兩版的手感可能不同。

### 9.3 HIL 的量測與功能前提〔原＋build〕

- SimOnHW 映像 `hw.dat` 有 `env SIM_ENABLED 1` ⇒ 只加 `AP_InertialSensor_SITL` 後端（`INS:1211-1216`），HIL 板上的陀螺、振動、FFT 全來自模擬器模型（`SIM_GYRn_RND`、`SIM_VIB_*`）。在 HIL／SITL 調陷波、看頻譜，是在配合模擬器的雜訊模型，不代表真機。
- HIL 內嵌 `LOG_BITMASK 65535` 只涵蓋 bit0–15，不含 IMU_RAW（19）、ATTITUDE_FULLRATE（20）、NOTCH_FULLRATE（22）。
- 模擬 IMU 取樣：A 1000 Hz、B 760／800 Hz（`libraries/AP_InertialSensor/AP_InertialSensor_SITL.h:10-11`）；`INS_FAST_SAMPLE`、`INS_GYRO_RATE` 在 HIL 上的實際效果未確認。

---

## 10. 機器可讀檔 `data/pmap_final.json`

路徑：[`data/pmap_final.json`](data/pmap_final.json)（2026-10-26 從產生當天的 session scratchpad 搬進 repo，見 [`data/README.md`](data/README.md)）。產生腳本 `build_pmap.py` **沒有進 repo**（原本在同一個 scratchpad，已不保留），所以這份 JSON 是靜態快照：要更新得重寫產生程序，或照下表欄位手改，並以 `data/S1.json`／`S2.json`／`S3.json`、`data/renames.json` 的「檔名:行號」回原始碼核對。只收有原始碼依據的項目；`default` 都是韌體預設，不是建議值。

| 鍵 | 內容 |
|---|---|
| `firmware` | `"ArduPlane V4.8.0-dev 874611aa"` |
| `renames[]` | 114 筆（Plane 63、Copter 51）：`old`、`new`、`scale`（**韌體轉換表**的倍率；不適用時 null）、`unit_old`、`unit_new`、`auto_converted`（`index_preserved`＝同儲存索引只改名、`boot_conversion_if_conditions`＝開機時依 §4.5 條件轉換、`removed_no_conversion`）、`evidence`（`874611a:`／`4.6.3:`／`4.7.1:` 前綴的 檔:行）。另有 `vehicle`（Plane／Copter）、`name_471`、`scale_physical`＋`note`（FF／D_FF／SMAX／PDMX 的物理倍率，工程分析）、`since`。 |
| `params{}` | 301 個參數：`units`（原始碼 `@Units`；沒有就 null）、`range`、`default`（`lib`、`plane_override`，有內嵌預設時另附 `hil_embedded_C8_O1` 與出處）、`group`、`source_ref`、`status`。 |
| `modes{}` | 編號 → 模式名（§8）。 |
| `log_messages{}` | 24 個訊息：`fields[]`（`name`、`unit`、`mult`）、`condition`、`source_ref`，另附 `format`。**`mult` 的定義**：把 pymavlink 解出來的值換成 `unit` 要乘的數（`TimeUS` 1e-6 → s；其餘 1；ISBD 的 `x/y/z` 要 ÷ISBH.mul，記為 null）。`unit` 已依原始碼覆寫 FMTU 的錯誤（RATE.ADes/A、ISBD）。 |

### 10.1 工具用的精簡改名表 `param_renames.json`

工具 `pid_advisor` 讀的是 [`pid_advisor/data/param_renames.json`](../data/param_renames.json)，由 [`pid_advisor/scripts/build_renames.py`](../../pid_advisor/scripts/build_renames.py) 從 [`data/renames.json`](data/renames.json)（60 條）產生（加 `--check` 只比對、不寫檔）。共 **49 筆**：4.6.3 舊名 47 筆，加上 4.7.1 的 `Q_P_NE_JERK`→`Q_P_JERK_NE`、`Q_P_D_JERK`→`Q_P_JERK_D` 2 筆（4.7.1→874611a 只改名，倍率 1.0）。腳本只收「單一具體參數名、舊名≠874611a 新名」的條目；`data/renames.json` 裡被跳過的是群組寫法（`{…}`、`*`、頓號列舉）而且名稱「同左」的條目，以及 4.7 新增、沒有舊名的參數（`Q_LOIT_OPTIONS`、`Q_M_IDLE_SEC`、`INS_HNTC3_*`）。`data/renames.json` 範圍外的改名，這張表也沒有：`ARMING_CHECK`→`ARMING_SKIPCHK`、`ARSPD_FBW_*`→`AIRSPEED_*`、4.5 以前的 `Q_VELZ_MAX` 等（§4.1 最後一列、§4.2），以及 Copter 名稱——查不到時要回本檔 §4 或 `pmap_final.json`。它和 `pmap_final.json` 的 `renames[]`（114 筆，Plane 63、Copter 51）不是同一份，筆數不同是正常的。

---

## 11. 未驗證與待確認

1. **舊版原始碼只取得部分檔**（SRC-GH-463／471，25 個指定檔）：其他函式庫在 4.6.3→874611a 的改名（例如 TECS、ARMING 之外的失效保護）沒有逐一比對；4.7.1 的 `GCS_Param.cpp`（舊名 PARAM_SET 會不會被拒）沒下載核對。
2. **HIL 板實際內容**：O1／C8 映像實際內嵌的 defaults、是否有 `INS_HNTC3_*`、`HAL_INS_NUM_HARMONIC_NOTCH_FILTERS`、QAUTOTUNE 不在板上（只核對了 build 目錄；O1 映像與 build 目錄同一份的 sha256 未核對）——要讀板確認就要開埠，依 CLAUDE#1 需當次同意。
3. **讀碼推論、待 SITL 驗證**：`INS_HNTCH_OPTS` Quintuple 被夾成 Triple；`*_NTF/NEF`＝8 落空；`Q_PILOT_SPD_DN` 的 `uint16_t` 截斷對下降速度上限的影響；`Q_OPTIONS` bit19／bit22 的實際範圍；Hero `Q_ASSIST_SPEED`>`AIRSPEED_MIN` 時實際轉換空速。
4. **單位沒寫在原始碼的**：`*_SMAX`（推定正規化輸出／秒）、`Q_P_D_POS_P`／`Q_P_NE_POS_P`（推定 1/s）、`Q_A_ANG_*_P`、TECS 多數參數、`RATE.AOutSlew`、`NTUN.XTi`、`ESC.RPM` 是 eRPM 還是機械轉速。
5. **`Q_P_D_ACC_FF/D_FF/SMAX/PDMX` 的換算政策**：韌體 ×1、說明 ×0.1、物理推導 ×0.1／×0.001；兩機原廠值為 0 時無影響，若日後遇到非 0 舊值，要人工照物理推導換算還是照韌體行為，**需使用者決定**。
6. **Copter 對照**：影片參數名來自 ASR，**多數是代理對應、不是作者唸的**（V5 除 `PSC_JERK_XY`／`PSC_JERK_Z`／`PILOT_*` 外全部、V1 除 `INS_FAST_SAMPLE`／`INS_GYRO_RATE`／`INS_LOG_BAT_OPT` 外全部、V3 的 `ATC_*` 全部與 `LOIT_ANG_MAX`；逐名見主表〔影：作者唸〕／〔影：代理對應〕與 §1.3）。條目 2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對，本檔的判定依 `video_notes.md` 的「字幕核對」「ASR 註記」欄；但字幕未存檔，本檔沒有逐字回查，ASR 聽錯或作者沒拼出的名稱仍是推定，影片畫面（MP 介面的實際欄位）也沒有看；V2 除 V2-02／V2-03／V2-06 外沒有逐名註記，仍是整段判定；874611a 樹裡 Copter 的新名只核對了本檔列出的轉換表（姿態、位置、loiter、航點、PILOT），`WPNAV_JERK`、`FS_THR_*`、`BATT_FS_*` 的 Copter／Plane 語意差異未核對。
7. **專案層**：Hero SITL 的 `Q_P_*` 實際值沒讀回；SITL base 層舊名「只列不擋」與 CLAUDE#14（不認識的名字要大聲失敗）之間是否要調整，需主 session／使用者判斷。
8. **機型**：一般 4+1（非尾坐、非傾轉）仍是工作假設。
9. **`AP_Arming` 有 AeroPlan 補丁**（`git diff --stat 85d417e 874611a` 列出的 22 檔之一）：本檔 `ARMING_SKIPCHK` 轉換與 `ARM.ArmChecks` 的敘述讀的是 874611a 本身，和上游 85d417ee 是否相同沒有比對。
10. **`pmap_final.json` 已搬進 repo**（`data/pmap_final.json`），但產生腳本 `build_pmap.py` 沒有進 repo（§10）；要不要在 `scripts/` 重寫一支有 `--check` 的產生腳本（比照 `pid_advisor/scripts/build_renames.py`），由主 session 決定。
11. **參數名清單只含讀回當下看得到的參數**（§1.4）：ENABLE 關閉時隱藏的子參數（`BATT_*`、`INS_HNTCH_*`、`FFT_*` 等）不在 A8 清單；SITL 疊層預檢對這些名字的實際行為沒有跑過驗證。
