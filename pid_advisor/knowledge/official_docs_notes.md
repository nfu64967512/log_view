# 官方文件筆記：ArduPlane QuadPlane VTOL 調參

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

| 項目 | 內容 |
|---|---|
| 用途 | 給 PID 調參顧問查三件事：官方 QuadPlane 調參流程（依官方順序）、官方明示的警告與前提，以及官方各頁之間、官方與 874611a 原始碼、官方與影片做法對不上的地方。**本檔只放方法與依據，不提出任何本專案建議值**。官方文件的數值、公式與 874611a 的韌體預設，照下方〈數字政策〉標示後可以記；官方頁上的槳徑對照表、建議初值、懸停推力係數目前只標出位置（錨點），沒有轉錄（原始 HTML 已不保留，無法重新逐字核對）。 |
| 資料來源 | 5 頁 ArduPilot Plane wiki（§1），另含 V4.6.3、V4.7.1 版本化參數頁，只用來比對命名。2026-11-03 補登 VTOL QUICKTUNE、Tips for Improving QuadPlane Safe Operation、Building a QuadPlane 三頁的指定段落（只有 NotebookLM 文字層，沒有 rst 與 wiki commit；§1.7）。874611a 原始碼唯讀樹 `~/ardupilot-airframe`（只用 Read／Grep 讀，沒有跑 git／waf）；§2 Step 12 另外讀了同一棵樹 `build/` 底下兩個目的檔的區段表（只讀檔，不建置）。§0「飛手偏航速率」一列另外用到 4.6.3／4.7.1 的 `ArduPlane/quadplane.cpp`（SRC-GH-463／SRC-GH-471＝GitHub tag `Plane-4.6.3`（3fc7011a）／`Plane-4.7.1`（dbe79216）的原始檔。原始檔沒進 repo，當天的 scratchpad 已不保留；sha256 前 16 碼在 [`data/raw_sha256.txt`](./data/raw_sha256.txt)（`v463__ArduPlane_quadplane.cpp`、`v471__ArduPlane_quadplane.cpp`），874611a 端的改名依據在 [`data/pmap_final.json`](./data/pmap_final.json)、[`data/S1.md`](./data/S1.md) §8）與原廠 Pioneer 4.6.3 參數檔（PRJ-VENDOR-P，aeroplan 唯讀）。874611a 全表參數名清單 `pid_advisor/data/param_names_A8_874611a.txt`（SITL A8，`Q_ENABLE=1` 讀回）。原始碼研究資料（S1／S2／S3、renames、pmap_final）已搬進 repo 的 [`data/`](./data/README.md)。§4.2 的影片內容依同目錄 [`video_notes.md`](./video_notes.md)：來源是 YouTube 英文**自動**字幕（ASR），第二輪（2026-10-26）已在瀏覽器頁內對原始 ASR 字幕逐條核對（字幕全文未存檔）；本檔作者沒有另外看影片或讀字幕。 |
| 擷取日期 | §1.7 三頁另計：NotebookLM 文字層，2026-10-27 第一次記錄雜湊、**2026-11-03** 重抓並讀。§1.1–§1.5：**2026-10-26**（各頁 HTTP `Date` 在 10:11:16–10:11:29 GMT 之間）。原始 HTML、rst 與轉檔文字當時只放在 session scratchpad，沒進 repo（`data/` 也沒有），現已不保留；sha256 見 §1.6，要重驗請照 §1 的 URL 與 wiki commit 重新抓。 |
| 版本範圍 | 本專案 HIL 板與 SITL 的韌體是 **ArduPlane V4.8.0-dev `874611aa`**：上游基底 `85d417ee`（2026-04-06 master）加上 AeroPlan 機體 preset 補丁，**不是任何 stable 版**。官方 wiki 由 master 分支建出，各頁多半沒寫適用版本。參數頁標的是「latest V4.8.0 dev」，也不等於 874611a。原廠參數檔是 **4.6.3**，Pioneer 那顆 Cube Orange+ 出廠是 **4.7.1**（`dbe79216`），三者的命名、單位差異見 §0。 |
| 狀態 | §1.1–§1.5 各頁的 HTML 和 wiki rst 已逐段比對一致（各頁筆記代理做的；§1.7 三頁只有 NotebookLM 文字層，沒有比對）。本檔的英文短引都用腳本比對過轉檔文字。§2–§4 引用的 874611a 行號，本檔作者都重新讀過原始碼。§4.2 引用的影片條目以 `video_notes.md` 第二輪（2026-10-26）對原始 ASR 字幕的逐條核對為準（V16 引的 V7-03 例外：2026-11-03 補登，沒有兩輪核對）：第二輪改過時間戳的條目，本檔的連結已同步；第二輪沒有剔除任何條目（`video_notes.md` §9.1）。以下都**沒有**做：在板上讀回、SITL 實飛、通讀 4.7.1 原始碼（唯一例外：§0「飛手偏航速率」一列核對了 4.7.1 `quadplane.cpp` 的那幾行）。標【待驗證】的項目尚未查證。頁面上的圖、內嵌影片、連出去的子頁都沒讀（§5.2）。工作假設「一般 4+1、非尾坐、非傾轉」**還沒經使用者確認**。 |
| 授權 | 官方文件授權為 CC BY-SA 3.0（© 2024 ArduPilot Dev Team）。英文短引都出自官方頁，標了章節錨點，其餘是轉述。另有少量 874611a 原始碼註解與 wiki commit 訊息的原文字串，各自標了檔名:行號或 commit。影片只寫轉述加時間戳（附 `video_notes.md` 條目編號），**沒有逐字引文**；字幕全文依著作權規則不存檔。 |

標記：【官方】頁面明確的要求或建議；【官方描述】頁面只描述行為；【874611a】原始碼或 A8 參數名清單的核對結果（頁面沒寫）；
【一般原理】；【工程建議】本專案的建議，不是官方要求（只談方法、流程與驗證，**不含數值**）；【推論】；【待驗證】。
數字標示：〔官方原文〕、〔韌體預設〕、〔作者經驗〕，定義見下方〈數字政策〉。

**數字政策**（2026-10-26 起，知識庫各檔統一）：

- **官方文件**的數值、範圍、公式（例如 Step 3 的 FLTD＝`INS_GYRO_FILTER`/2、Step 7 依 `Q_M_THST_HOVER` 設 `Q_P_D_ACC_P/I` 的公式、Step 3 依槳徑的 `INS_GYRO_FILTER` 起點）可以記錄，一律標〔官方原文〕＝「官方文件原文（頁面＋wiki commit）；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體」。官方給的判讀門檻（例如 Step 8 的 `RATE.YOut` 0.1）同樣是〔官方原文〕，不是本專案驗證過的通過判準。頁面與 wiki commit：Tuning Process（`TP#`）`00305d7f49`、VTOL Tuning Overview `f17043f60f`、Parameter setup `c2c2d03123`、Transitions `d5e84012e9`（§1）；全參數表由原始碼自動產生、沒有 wiki commit，以 2026-10-26 擷取的 latest 頁（及 V4.6.3／V4.7.1 頁）為準。
  §2 各 Step「官方要求／官方描述／官方警告」與 §3 表裡出現的百分比、秒數、高度、角度、倍數、門檻與公式**全部是〔官方原文〕**，沒有逐處加註的也一樣；下文只在最容易被誤當成建議值的地方（公式、門檻、步階）逐處加註。
- **影片作者**設定的 PID／濾波／限制數值（例如他 8 吋機的 P、D 值）**不記數字**，只記方法與比例關係的做法。作者的步進或退回幅度算方法，可以記，標〔作者經驗（Copter 小機），未經驗證〕。作者用來判讀的經驗門檻（例如 -50 dB、CompassMot 30 %／60 %）可以記，但標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」。
- **874611a 原始碼**的預設值、範圍、單位、升級倍率可以記（附檔名:行號），標〔韌體預設〕＝「韌體預設（或範圍、單位），不是建議值」。
- 知識庫任何地方都**不提出「本專案建議值」**；那只能在有實機 Log 之後、經 change_proposal 由使用者批准。

---

## 0. 版本範圍：4.6.3／4.7.1／874611a 的差異（只列本檔用到的）

| 主題 | 4.6.3（原廠參數檔；V4.6.3 參數頁） | 4.7.1（Pioneer 出廠；V4.7.1 參數頁，**沒讀韌體原始碼**；「飛手偏航速率」一列例外） | 874611a（本專案；原始碼＋A8 清單） | 官方調參頁的寫法 |
|---|---|---|---|---|
| 垂直加速度 PID | `Q_P_ACCZ_P/I/D`（舊尺度） | `Q_P_D_ACC_P/I/D` | `Q_P_D_ACC_P/I/D`。韌體升級時舊值 ×0.1 轉換（`libraries/AC_AttitudeControl/AC_PosControl.cpp:1876-1891`；參數說明 `:199-226`） | Process Step 7 用新名；它的 note 說 4.6 以前用舊名，係數大 10 倍。Overview 用新名，但範例數字仍是舊尺度（§4.1 C4） |
| 垂直位置／速度 P | `Q_P_POSZ_P`、`Q_P_VELZ_P` | `Q_P_D_POS_P`、`Q_P_D_VEL_P` | 同 4.7.1（`AC_PosControl.cpp:96-102` 寫「Previously _POSZ_P」） | Process 用新名；Overview 新舊混用：`Q_P_POSZ_P`（舊）＋`Q_P_D_VEL_P`（新） |
| jerk | `Q_P_JERK_XY`、`Q_P_JERK_Z` | `Q_P_NE_JERK`、`Q_P_D_JERK` | **`Q_P_JERK_NE`、`Q_P_JERK_D`**（`AC_PosControl.cpp:136`、`:145`）；A8 清單沒有 4.7.1 的那兩個名字 | Process Step 13 寫 `Q_P_NE_JERK`、`Q_P_D_JERK`，這兩個名字在 874611a 不存在 |
| 最大傾角 | `Q_ANGLE_MAX`（centidegree） | `Q_A_ANGLE_MAX`（degree） | `Q_A_ANGLE_MAX`（degree）。舊 EEPROM 值升級時 ×0.01（`libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:1156` 起的 `convert_parameters()`） | 新名 |
| 角加速度上限 | `Q_A_ACCEL_R/P/Y_MAX`（cdeg/s²） | `Q_A_ACC_R/P/Y_MAX`（deg/s²） | 同 4.7.1（`AC_AttitudeControl.cpp:175-203`，單位 deg/s/s；升級時 ×0.01） | 新名 |
| 飛手偏航速率 | `Q_PLT_Y_RATE`。原始碼的 `YAW_RATE_MAX` 只剩 `@Param` 註解與「YAW_RATE_MAX index 25」（SRC-GH-463 `ArduPlane/quadplane.cpp:113-121`），轉換表 `:650-651`（「Added: July-2022」）把 index 25 搬到 `Q_PLT_Y_RATE`；原廠 Pioneer 4.6.3 參數檔用的也是 `Q_PLT_Y_RATE`（PRJ-VENDOR-P 第 196 行）。V4.6.3 參數頁兩個名字都列 | `Q_PLT_Y_RATE`。原始碼同 4.6.3：註解在 SRC-GH-471 `ArduPlane/quadplane.cpp:106-114`，轉換在 `:643-644`。V4.7.1 參數頁也兩個名字都列 | `Q_PLT_Y_RATE`。**沒有** `Q_YAW_RATE_MAX`：同樣只剩註解（`ArduPlane/quadplane.cpp:106-114`），轉換在 `:643-644` | Overview 寫 `Q_YAW_RATE_MAX`，三版韌體都沒有這個參數（下方說明） |
| Loiter 等 | `Q_LOIT_SPEED`（cm/s）等 | `Q_LOIT_SPEED_MS`（m/s）等 | 同 4.7.1 | Process Step 13 用新名 |
| 最低空速 | `AIRSPEED_MIN`（V4.6.3 頁已經沒有 `ARSPD_FBW_MIN`） | `AIRSPEED_MIN` | `AIRSPEED_MIN`；A8 清單沒有 `ARSPD_FBW_MIN` | Transitions、Parameter setup 都用 `AIRSPEED_MIN` |
| 自動調參 | 有 `Q_AUTOTUNE_*`，沒有 `_GMBK` | 有 `Q_AUTOTUNE_GMBK` | QAUTOTUNE **預設只在 SITL 編入**（`ArduPlane/qautotune.h:10-12`）。內建 QUICKTUNE（`QWIK_*`）跟著 QuadPlane 一起編入（`ArduPlane/mode.h:16-17`），只在 GUIDED、QHOVER、QLOITER 可用（`mode.h:396-397`、`:785-786`、`:820-821`） | Process Step 12：建議用 QUICKTUNE；QAUTOTUNE 已不建議，多數韌體也沒編進去 |

- 換算只在「EEPROM 裡存的是舊參數、刷新韌體後第一次開機」時自動發生（`AC_PosControl.cpp:1824` 起標「Added: Nov-2025 for 4.7」，
  `AC_AttitudeControl.cpp:1158` 標「Added: Jan-2026 for 4.7」）。【推論，依 AP_Param 機制】如果用 GCS 依名字把 4.6.3 的 `.param` 檔寫進 874611a，
  韌體不會換算：舊名寫不進去（照 CLAUDE#14 要大聲失敗），單位也不會換。所以**原廠 4.6.3 參數檔的數值不能直接當 874611a 的值用**。
  完整對照在 `parameter_version_map.md`；逐條的原始碼行號在 [`data/renames.md`](./data/renames.md)／[`data/renames.json`](./data/renames.json)
  （研究代理讀了 GitHub tag `Plane-4.6.3`、`Plane-4.7.1` 的原始檔；本檔作者只重讀了「飛手偏航速率」那一列）。
  本節表中的單位與升級倍率（×0.1、×0.01 等）都是原始碼事實〔韌體預設〕，不是建議值。
- 4.7.1 那一欄除了「飛手偏航速率」一列，都只根據官方 V4.7.1 參數頁。參數頁是文件產生器的輸出，只剩註解的參數也會被列出來，
  所以「頁上有」不等於「韌體有」。例子是 `Q_YAW_RATE_MAX`：V4.6.3、V4.7.1、latest 三個參數頁都有它，但 4.6.3、4.7.1、874611a 的原始碼
  都只剩孤兒的 `@Param` 註解，2022-07 的轉換就已經把 index 25 搬到 `Q_PLT_Y_RATE`（行號見上表）。所以 4.6.3 已經是新名，
  `Q_YAW_RATE_MAX` 只是文件產生器從註解列出來的名字。對照見 `parameter_version_map.md` §3.3、§4.2、§6 #2。
- 參數頁本身也提醒，它可能列出還沒進 stable 的參數：「may contain parameters which are not yet in the stable released versions」
  （[parameters.html#complete-parameter-list](https://ardupilot.org/plane/docs/parameters.html#complete-parameter-list)）。
  latest 頁有、但 874611a 沒有的例子：`RLL2SRV_ACCEL`、`PTCH2SRV_ACCEL`、`INS_HNTCH_ESCMSK`、`Q_P_NE_JERK`、`Q_P_D_JERK`（依參數頁筆記與原始碼核對）。

---

## 1. 來源頁（每頁一節）

### 1.1 Tuning Process Instructions（本檔流程的主依據）

| 項目 | 值 |
|---|---|
| URL | https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html （麵包屑：QuadPlanes › QuadPlane VTOL Tuning › Tuning Process Instructions） |
| wiki 原始檔 | `plane/source/docs/quadplane-vtol-tuning-process.rst`（master） |
| 最後 commit | `00305d7f49`（author 2026-09-10T13:15:36Z，commit 2026-09-11T11:35:42Z，Henry Wurzburg）「plane: quadplane tuning: fix stale jerk parameter names」：把 `Q_P_JERK_XY`／`Q_P_JERK_Z` 改成 `Q_P_NE_JERK`／`Q_P_D_JERK`（commit 訊息說是 PR 33843，也在 4.7 分支）。前兩筆是 `d1f40723ab`（2026-08-28／09-01，修正推力 expo 對槳徑圖）和 `08d3bc39b2`（2026-06-17／06-30）。commits API 只取了最新 3 筆 |
| HTTP Last-Modified | Sun, 25 Oct 2026 19:18:11 GMT（這是網站建置時間，不是內容修改時間；內容新舊以 rst commit 為準） |
| 頁面明示的版本 | **沒有**適用版本聲明。帶版本的只有兩句：Step 7 的 note（Plane 4.6 以前參數叫 `Q_P_ACCZ_*`，係數大 10 倍）和 Step 12 的 note（ArduPlane 4.6 起 Quick VTOL Tune 已整合進韌體）。【推論】從參數名判斷，頁面用的是 4.7+／master 的命名 |
| 適用範圍 | 寫給一般 QuadPlane。tailsitter、傾轉／向量偏航只在個別分支提到：Step 3 `Q_A_RAT_YAW_FLTE`、Step 8 TVBS、Step 10 FF note、Step 12 失敗原因。4+1 一律走「非傾轉」那一邊 |
| 查閱 | 2026-10-26 10:11:16 GMT |

### 1.2 QuadPlane VTOL Tuning Overview

| 項目 | 值 |
|---|---|
| URL | https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html |
| wiki 原始檔 | `plane/source/docs/quadplane-vtol-tuning.rst`（master） |
| 最後 commit | `f17043f60f`（author 2026-01-02，committer 2026-03-07，訊息「4.7:31513/NEU_to_NED」）。對本頁**只**把 `Q_P_ACCZ_P/I/D` 改名成 `Q_P_D_ACC_P/I/D`，數字沒動。前一筆 `1dbb9da58d`（同日、同訊息，`Q_P_VELZ_P`→`Q_P_D_VEL_P`），再前一筆 `815518818c`（2025-12-25） |
| HTTP Last-Modified | Sun, 25 Oct 2026 19:18:10 GMT（wiki 重建時間） |
| 頁面明示的版本 | **沒有**。唯一線索是 commit 訊息的「4.7:」前綴 ⇒ 4.7 以後的命名【推論】。改名沒做完（`Q_P_POSZ_P`、`Q_YAW_RATE_MAX`，見 §4.1 C5） |
| 適用範圍 | 頁首分三條路：一般 QuadPlane 照 Tuning Process Instructions 做——「For normal Quadplanes follow Tuning Process Instructions」（[#quadplane-vtol-tuning-overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#quadplane-vtol-tuning-overview)）；tailsitter 看 Tailsitter VTOL Tuning；非尾坐、但用傾轉做向量偏航的，另外看 Tilt Vectored Yaw 頁 |
| 查閱 | 2026-10-26 10:11:20 UTC |

### 1.3 QuadPlane Parameter setup

| 項目 | 值 |
|---|---|
| URL | https://ardupilot.org/plane/docs/quadplane-parameters.html （QuadPlanes › QuadPlane Setup › Parameter Setup） |
| wiki 原始檔 | `plane/source/docs/quadplane-parameters.rst`（master） |
| 最後 commit | `c2c2d03123`（author 2026-10-10T12:58:08Z，commit 2026-10-15T11:44:06Z，Henry Wurzburg）「mark Q_OPTIONS bit 9 unused」。前兩筆 `1ec7abc4bc`、`1d082d60ad`（都是 2026-08-24）。部署的 HTML 已經有 bit 9「no longer used」 |
| HTTP Last-Modified | Sun, 25 Oct 2026 19:18:10 GMT |
| 頁面明示的版本 | **沒有** |
| 適用範圍 | 通用的 QuadPlane 設定頁，**不是調參頁**（調參只有一句：RLL_P／PIT_P 最關鍵）。4+1 可以直接對照，但 `Q_OPTIONS` bit 8（874611a 只在 tailsitter 有效）、bit 10 與 21（傾轉用）不適用 |
| 查閱 | 2026-10-26 10:11:19 GMT |

### 1.4 Transitions

| 項目 | 值 |
|---|---|
| URL | https://ardupilot.org/plane/docs/quadplane-transitions.html |
| wiki 原始檔 | `plane/source/docs/quadplane-transitions.rst`（master） |
| 最後 commit | `d5e84012e9`（author 2025-05-28，committer 2026-03-07，Henry Wurzburg）「4.7:TECS Thr slew rate on transitions」。前兩筆 `df6d579d57`「4.7:31285/Rover WATT_MAX」、`5afce171e2`「4.7:31978/ANGLE_MAX rename」 |
| HTTP Last-Modified | Sun, 25 Oct 2026 19:18:10 GMT |
| 頁面明示的版本 | **沒有**，只有 commit 訊息帶「4.7:」前綴（【推論】是為 4.7 的變更更新文件） |
| 適用範圍 | 非 tailsitter（tailsitter 指向 Tailsitter Section）。頁面把 tilt-rotor 和 non-tilt rotor 分開寫：4+1 適用 non-tilt 與兩者共通的條目。**這頁只描述轉換行為，不是調參頁** |
| 查閱 | 2026-10-26 10:11:27 GMT |

### 1.5 Complete Parameter List（另含 V4.6.3、V4.7.1 版本化頁）

| 項目 | 值 |
|---|---|
| URL | https://ardupilot.org/plane/docs/parameters.html ；V4.6.3：`parameters-Plane-stable-V4.6.3.html`；V4.7.1：`parameters-Plane-stable-V4.7.1.html` |
| wiki 原始檔 | 沒有 rst：頁面由 latest ardupilot 原始碼自動產生，也**沒有標是哪個 ardupilot commit**，所以算不出和 874611a 差多少天 |
| HTTP Last-Modified | latest：Sun, 25 Oct 2026 19:07:27 GMT；V4.6.3：19:17:12；V4.7.1：19:17:49 |
| 頁面明示的版本 | 頁首寫「Full Parameter List of Plane latest V4.8.0 dev」。版本選單共 60 個版本（latest V4.8.0-dev、beta V4.7.2、stable V4.7.2／4.7.1／4.7.0／4.6.3…）。4.6 系列最新的 stable 是 V4.6.3 |
| 適用範圍 | 逐參數說明，**沒有調參流程、順序或前提**。表格**沒有 Default 欄**，預設值只能看原始碼或板上讀回 |
| 查閱 | 2026-10-26 10:11:29 GMT |

### 1.6 檔案雜湊（原檔當時只在 session scratchpad，現已不保留；`data/` 沒有這些檔）

| 檔 | sha256 |
|---|---|
| tuning_process.html | `6756d14f902bc5c754a11ca317447d38713ebd82491d948de3a679f88a3f50db` |
| tuning_process.rst | `6aaf7f76a8a2d0b799c218f7f6fc99b92c46c9166c5f4369d23e0c05a9edfec8` |
| vtol_tuning.html | `4f3e1601aeb1e00c8d95ffed2ca1ceb29ccd43c5481caf956701856d6a16a3e5` |
| vtol_tuning.rst | `31d7ea202d390b4b8198c08d0a82e4279f46ae92ed417600d39c8fd2e3c5300a` |
| qp_parameters.html | `ef55fcda48c4b4be5bba6af46660ea005e6a4bbaad464cc31c3d12829fce13ca` |
| qp_parameters.rst | `854bcf6779280adc573254126f13a40e133ad85f1123dfd6397cc7e855418aa3` |
| qp_transitions.html | `8fa710be559cd89a5149d94280d60c7bc4de89d5a1e42c4f98d143dc099df1fd` |
| qp_transitions.rst | `77347808394d4b7c8e62c432640f9edd847f484a42c0043c662997d036e3b26f` |
| parameters.html（latest） | `b3438f0ad78e8858ad920d7e4a55766d26124690bc25e59f26a748e28f5355a1` |
| parameters-Plane-stable-V4.6.3.html | `bc81ae7a9592403b754d5b8fb1454b657d7b2bc212101c407023f75a1099c7a9` |
| parameters-Plane-stable-V4.7.1.html | `1bd17e80b4f86d1a9c9b5c7c863ef4a4fd64edc214938db83869e8d987bf7627` |

### 1.7 2026-11-03 補登的三頁（只讀 NotebookLM 文字層的指定段落）

NotebookLM 第九輪（[`nlm/PID_ADVISOR_NLM_zh.md`](nlm/PID_ADVISOR_NLM_zh.md)）用到三頁本檔原本沒讀的官方頁，其中兩頁和 Tuning Process 的說法不同（§4.1 C15、C16）。2026-11-03 用 `nlm source content`（nlm CLI 0.11.7）從使用者筆記本「VTOL群飛編隊規劃」唯讀抓回文字層，雜湊和第九輪（2026-10-27）記在 `nlm/pid_advisor_round9/text_layers.json` 的逐位元相同，讀了下表「讀了什麼」欄的段落。**沒有**抓 HTML、wiki rst 或 commit，所以這三頁沒有 wiki commit 可標；這次抓的文字層只在 session scratchpad，讀完刪除（第九輪已 commit 的原始紀錄裡，`nlm/pid_advisor_round9/raw/P1.json`、`P6.json` 的 `references` 含 QT、TIPS 頁的大段文字，`P5.json` 含 BQ 頁的一段，都沒有遮蔽；見 `source_registry.md` §1.5）。來源登錄見 `source_registry.md` §1.2（DOC-QT、DOC-TIPS、DOC-BQ）。

| 代號 | 頁面 | NotebookLM 來源 | 文字層 | 讀了什麼 |
|---|---|---|---|---|
| QT | [VTOL QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune) | `6853b8e6-a1c7-4918-a990-e2e93c14029a` | 12,621 字元；sha256 `99e207cefdacedd6cc78e6f3aaee9caebdf9b8251ef6835ae65e2c52e84df15e` | 頁首 note（前提與「可以先不做 notch」）、自動調哪些增益、預設也調部分 PID 濾波、與 QAUTOTUNE 的比較、Advanced Configuration 的參數清單 |
| TIPS | [Tips for Improving QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html#tips-for-improving-quadplane-safe-operation) | `b6b92e57-137e-4770-917f-c490126477f4` | 11,437 字元；sha256 `5536586ced6ac7c3fd9cb1789538aa417ba0fd173857d62013f8a2fd910f5b09` | 「首飛前照 Tuning Process；Step 10 用 QuickTune」與第一次固定翼飛行那一段 |
| BQ | [Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html) | `28df78d4-d1e7-4d7c-9549-4b58e255eda3` | 11,781 字元；sha256 `5371ae90d10ce8b1864dbaefc0162713455eedbe9a4d49766ab534bf010063c3` | 只有「多數 QuadPlane 的 yaw 權限不如小四軸」那則 Tip |

- 三頁都沒寫適用韌體版本。TIPS 頁稱 QuickTune 為 LUA 腳本；QT 頁開頭說 ArduPlane 提供、內文只稱 script，沒寫 Lua；Tuning Process Step 12 的標題稱 Lua Applet、note 說 4.6 起已整合進韌體（874611a 的內建 QUICKTUNE 見 §2 Step 12）。
- QT 頁首 note 的「手調」連結指向 **Copter** 的 Manual tuning of Roll and Pitch 頁（`copter/docs/ac_rollpitchtuning.html`），不是 Plane 的 Tuning Process。

---

## 2. 官方 QuadPlane 調參流程（依官方順序）

### 2.0 以哪一頁為準、粗順序

- 【官方】Overview 頁首把一般 QuadPlane 指向 Tuning Process Instructions 做詳細步驟，所以 4+1 以 **Process 頁的 Step 1–13** 為準
  （[vtol-tuning#quadplane-vtol-tuning-overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#quadplane-vtol-tuning-overview)）。
- 【官方，建議語氣】Overview 的粗順序：先在 QSTABILIZE 調 rate roll/pitch P → 在 QHOVER 調定高 → QLOITER（常常不用調）→ 最後調 Auto 航點導航。
  原文是「Normally, it's best to start by tuning the Rate Roll/Pitch P in QSTABILIZE mode」（[#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)）。
  它和 Process 細步驟的關係見 §4.1 C1。
- 【官方】Process 分兩段：準備（Step 1–4，[#setting-the-aircraft-up-to-be-ready-for-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#setting-the-aircraft-up-to-be-ready-for-tuning)）
  與調參流程（Step 5–13，[#tuning-process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#tuning-process)）。

下文用 `TP#` 代表 `https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#`。

數字標示：本節「官方要求／官方描述／官方警告」裡的數字都是〔官方原文〕（Tuning Process，wiki commit `00305d7f49`；§2.14 是 Transitions `d5e84012e9`）——
官方給的起點、公式、步階或判讀門檻，**不是本專案的建議值或通過判準**，套用前要確認目標韌體版本與機體。「874611a」段落裡的預設、範圍、單位都是〔韌體預設〕。

| Step | 一句話 | 模式 | 官方指定要看的 Log |
|---|---|---|---|
| 1 | 電壓範圍與推力 expo，讓推力曲線線性 | 地面 | 無 |
| 2 | ESC PWM 端點、SPIN_*、懸停推力初值 | 地面（拆槳） | 無 |
| 3 | 依槳徑設陀螺低通與角加速度上限；加速度計低通給固定範圍（不分槳徑）；PID 濾波由陀螺低通推導 | 地面 | 無 |
| 4 | 首飛前飛手準備（馬達順序、模式、天候） | 地面 | 無 |
| 5 | 首飛：確認上鎖程序、離地即放回、1 m 小輸入 | QSTABILIZE | 無（目視） |
| 6 | 有振盪就把 roll/pitch 的 P/I/D 減半，重複到沒有振盪 | QSTABILIZE | 無（目視、聽覺） |
| 7 | QHOVER 測試、hover learn、依懸停值設垂直加速度 P/I | QSTABILIZE 起飛→QHOVER | 無（看學到的參數值） |
| 8 | 檢查 yaw bias | 懸停 | `RATE.YOut`（＋各升力馬達輸出） |
| 9 | 收 FFT 資料、設 harmonic notch | 無桿量懸停 | FFT／批次取樣 log |
| 10 | roll／pitch 手調：先 D 後 P、I 跟 P | QSTABILIZE 或 QHOVER | `RATE`、`PIQR`、`PIQP` |
| 11 | 評估能不能做轉換飛行或 autotune | QHOVER 或 QSTABILIZE | 無（Overview 另有 `ATT` 比對法） |
| 12 | 自動調參：QUICKTUNE（建議）或 QAUTOTUNE | — | 無 |
| 13 | 輸入整形（手感） | — | 無 |

### Step 1：電池與 expo（[TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)）

- **官方要求**：VTOL 馬達的推力曲線要盡量線性。曲線嚴重非線性時「you will never produce a good tune」，甚至可能不穩到墜機。
  非線性的三個常見原因：油門升高或前推馬達啟動造成的電壓下陷（頁面說 QuadPlane 很常見）、ESC 的 PWM 端點設錯、槳／ESC／馬達組合本身非線性。
  - 先處理電壓下陷：`Q_M_BAT_IDX` 要指向 VTOL 動力用的電池，前推與 VTOL 分開供電時一定要選對；`Q_M_BAT_VOLT_MAX`／`_MIN` 依電芯數計算
    （頁面給的是 LiPo 每芯值，數值見原文）；`Q_M_OPTIONS` 預設用下陷補償後的電壓，輕機可以改用原始電壓。
  - 再設 `Q_M_THST_EXPO`：專業機要用推力台量測，配合 Step 2 的端點把推力調到線性；廠商資料不要信——「Do not trust manufacturer data for the thrust curve」。
    業餘機可以照頁面的槳徑圖估。
- **官方警告**（warning 框）：沒有自己這組馬達／ESC／槳的推力台資料，就不要把 expo 設得比頁面給的上限高。猜高了反而更難調。
- **相關參數（874611a）**：`Q_M_BAT_IDX`、`Q_M_BAT_VOLT_MAX`、`Q_M_BAT_VOLT_MIN`、`Q_M_OPTIONS`、`Q_M_THST_EXPO`，A8 清單都有。
- **Log**：官方沒有指定。【工程建議】看 `BAT.Volt`／`VoltR`（格式見 `libraries/AP_BattMonitor/LogStructure.h:66`），比對懸停與前推啟動時的壓降。
  推力線性度要靠推力台，Log 只能間接看。
- **4+1／本專案**：頁面的 expo 圖本檔沒下載，也不轉錄數值。電池化學（LiPo／LiHV／Li-ion）要先經使用者確認，才能套用每芯電壓【待驗證】。

### Step 2：馬達設定（[TP#step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)）

- **官方要求**：馬達參數決定送給 ESC 的 PWM 範圍，飛行中用到的油門要整段落在推進系統的線性區內。
  - 一般 PWM ESC：把 `Q_M_PWM_MIN` 調到比「馬達剛好開始轉」的值再低約 20 µs〔官方原文〕。DShot 等數位輸出不需要，用預設值。
  - `Q_M_PWM_MAX`：調到 ESC 不再增加推力的值。要**拆槳**，用 GCS 的 motor test 找出達到最高轉速的最低 PWM（聽聲音或用轉速計）——「you should test with propellers removed」。
  - `Q_M_SPIN_MIN`／`_MAX` 用來選出線性的輸出子區間。業餘機用預設通常就可以；專業機依推力台資料決定。`Q_M_SPIN_ARM`、`Q_M_SPIN_MIN` 用 motor test 決定。
  - `Q_M_THST_HOVER` 首飛前要設成**低於預期懸停推力**，頁面註明低的比較安全。具體值見原文。
- **Log**：官方沒有指定。
- **本專案**：馬達測試、解鎖都要使用者批准（`docs/pid_advisor.md` §2.1）。HIL 沒有真實推進系統，Step 1–2 的推力線性化只能在實機上做【工程建議】。

### Step 3：PID 控制器初始設定（[TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)）

- **官方要求**：首飛前就要把角加速度上限與濾波放到大致正確的範圍——「These parameters are critical to the tuning process」。
  - 依槳徑查表：`INS_GYRO_FILTER`、`Q_A_ACC_P_MAX`、`Q_A_ACC_R_MAX`、`Q_A_ACC_Y_MAX`（表的數值見原文，本檔不轉錄）。
  - `INS_ACCEL_FILTER`：官方給的是**不分槳徑**的固定範圍（數值見原文），不是依槳徑查表。
  - 由上面推導：`Q_A_RAT_PIT_FLTD`、`_PIT_FLTT`、`_RLL_FLTD`、`_RLL_FLTT`、`Q_A_RAT_YAW_FLTT` 都取 `INS_GYRO_FILTER` 的一半〔官方原文：公式，不是本專案建議值〕；
    `Q_A_RAT_YAW_FLTE` 依「向量偏航」或「其他 QuadPlane」二選一；`Q_A_RAT_YAW_P` 由 `Q_A_ACC_Y_MAX` 換算。但這條換算式和 Step 13 那條不一致（§4.1 C3），**查證前不要用**。
  - 初始調參要在機體**最靈活的構型**做：通常是最小起飛重量、滿電。
- **874611a**：`Q_A_ACC_*_MAX` 的單位是 deg/s/s（`AC_AttitudeControl.cpp:175-203`）。QuadPlane 預設表另外把這三個值設得比 library 預設低
  （`ArduPlane/quadplane.cpp:603-606`，註解寫「lower rotational accel limits」；〔韌體預設〕，不是建議值）。實際值以板上全表備份讀回為準。
- **Log**：官方沒有指定（這一步在首飛前）。
- **4+1**：非向量偏航，所以 `Q_A_RAT_YAW_FLTE` 走「其他 QuadPlane」那一支。頁面三張圖沒下載。
  表是依幾個槳徑分列的（`INS_GYRO_FILTER` 那一行最大只列到 20 吋）。Pioneer（22 吋）、Hero（15 吋）都不在表列的槳徑上，
  內插或外插出來的值都不是官方數字【待驗證】。

### Step 4：首飛前飛手準備（[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)）

- **官方要求**：頁面說未調參 VTOL 機的第一次起飛是整架機最危險的幾秒。降低風險的 8 點：
  1. 用 Motor test 檢查馬達編號與轉向，確認 frame type 選對——「Incorrect frame type can result in a very fast yaw rotation」（也可能完全失控）。
     同時確認 `Q_M_SPIN_ARM` 夠讓馬達乾淨地轉、`Q_M_SPIN_MIN` 夠產生最小推力。
  2. 重大調參改動之後，飛行一律用 QSTABILIZE。
  3. 高度控制器在空中測過之前，不要用 QHOVER 起飛。頁面原文：「should not take off in QHOVER until the altitude controller has been tested」。做法是先用 QSTABILIZE 起飛再切 QHOVER。
  4. 初飛時把 `Q_A_THR_MIX_MAN`、`Q_M_THST_HOVER` 設成頁面指定的值（後者原則同 Step 2：低於預期懸停值）。
  5. 正確校正遙控器。6. 設好 ARM／DISARM 開關並實測。7. 低風、正常天候（無雨，頁面另給了溫度範圍）。8. 先在模擬器或便宜的機上練 QSTABILIZE。
- **Log**：無。
- **本專案**：板上是 `Q_FRAME_CLASS 1`、`Q_FRAME_TYPE 1`（候選紀錄，未確認是實機）。HIL 沒有真馬達，第 1 點只對實機有意義；HIL 永遠正常解鎖。
  在 HIL 寫 `Q_A_THR_MIX_MAN` 等參數要當次同意＋全表備份＋讀回（CLAUDE#1、#4、#14）。

### Step 5：首飛（[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)）

- **官方要求**：觀眾與飛手都在安全距離外；飛手先複習解除武裝的方法（Motor Interlock 或 Arm/Disarm 輔助功能）。接著照 11 步做：
  QSTABILIZE → 解鎖 → **立刻上鎖，確認上鎖程序正確**（「Immediately disarm the aircraft to ensure your disarm procedure is correct」）→ 再解鎖 → 慢推油門找振盪
  （長或軟的起落架可能有離地才消失的振盪）→ 一離地就盡量輕地放回 → 上鎖 → 評估要不要調參數 → 再起飛 → 約 1 m 高懸停，roll/pitch 給小輸入（5°）→ 只要看到振盪就立刻降落。
- **Log**：官方沒有指定，靠目視判斷。【工程建議】看 `RATE` 的 `RDes`/`R`、`PDes`/`P`、`ROut`/`POut`（欄位見 `libraries/AC_AttitudeControl/LogStructure.h:202`），
  以及 `VIBE`（`libraries/AP_InertialSensor/LogStructure.h:140`）。
- **本專案**：這是實機項目。顧問不能下令解鎖或飛行（`docs/pid_advisor.md` §2.1）。

### Step 6：初始調參（[TP#step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)）

- **官方要求**：第一優先是「establish a stable tune, free of oscillations」，讓後續測試有基礎。
  QSTABILIZE 解鎖、慢推油門直到離地；一開始振盪就中止起飛或降落，把 `Q_A_RAT_PIT_P/I/D`、`Q_A_RAT_RLL_P/I/D` **全部減 50%**〔官方原文〕；
  重複到目視和聽覺都察覺不到振盪為止。起落架很長或很軟的機，可能要離地之後地面共振才會停。
- **官方警告**：這個狀態下，機體對大輸入與擾動可能反應很慢；飛手的桿量要極小，避免墜機。
- **Log**：官方只用目視、聽覺。【工程建議】同 Step 5，另外看 `RATE.ROut`／`POut` 有沒有長時間飽和。
- **注意**：這一步只動 roll/pitch，yaw 沒有列。

### Step 7：QHOVER 測試、hover learn、垂直加速度增益（[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)）

- **官方要求**：
  1. 確認 `Q_M_HOVER_LEARN` 設成 Learn and Save（值 2），讓控制器在飛行中自己學懸停值。
     note：只有在姿態命令（飛手或自駕，例如 QLOITER）連續兩秒都沒有超過中立 5° 時才會學。
  2. QSTABILIZE 起飛升到 5 m → 切 QHOVER，隨時準備切回 QSTABILIZE。懸停油門很低時，可能聽到相當快的馬達振盪。
     要讓懸停值收斂：「Ensure the aircraft has spent at least 30 seconds in hover」。之後降落、上鎖。
  3. 在地面、最好是上鎖狀態下（熟練的飛手可以在空中用 GCS），**用學到的 `Q_M_THST_HOVER` 乘固定係數**設定 `Q_P_D_ACC_I` 與 `Q_P_D_ACC_P`。
     I 的係數是 P 的兩倍〔官方原文：公式，不是本專案建議值〕；係數本身見原文，本檔沒有轉錄。
  - note：Plane 4.6 以前這兩個參數叫 `Q_P_ACCZ_I`、`Q_P_ACCZ_P`，同一公式的係數大 10 倍。
  - note：QHOVER 中機體上下起伏時，可能要把垂直位置與速度控制器（`Q_P_D_POS_P`、`Q_P_D_VEL_P`）減 50%。
  - note：學到的 `Q_M_THST_HOVER` 應該約在 0.3–0.6〔官方原文：判讀範圍，不是本專案的通過判準〕。更高表示推力不足，原因可能是動力系統設計、機身或機翼擋住槳流，或 yaw bias 過大（見 Step 8）。
- **874611a**：`Q_M_HOVER_LEARN` 的值域是 0／1／2，預設就是 Learn and Save（`libraries/AP_Motors/AP_MotorsMulticopter.cpp:143-150`；〔韌體預設〕）；
  `Q_M_THST_HOVER` 的範圍是 0.125–0.6875（同檔 `:136-141`；〔韌體預設〕：參數範圍，不是建議值）。`Q_P_ACCZ_*`→`Q_P_D_ACC_*` 在升級時 ×0.1（`AC_PosControl.cpp:1876-1891`）。
- **Log**：官方沒有點名 Log 訊息，只看學到的參數值。【工程建議】看 874611a 的 `QTUN`（`ArduPlane/Log.cpp:438`：`ThH` 懸停推力、`ThO`、`DAlt`/`Alt`、`DCRt`/`CRt`）
  和 `PIQA`（`ArduPlane/Log.cpp:470`；欄位 `Tar,Act,Err,P,I,D,FF,DFF,Dmod,SRate,Flags`，見 `libraries/AP_Logger/LogStructure.h:681`）。
- **本專案**：寫 `Q_P_D_ACC_*` 前一定要先確認目標韌體（舊名＋係數差 10 倍）。HIL 寫入照 CLAUDE#1、#4、#14、#15。
  HIL 學到的懸停值反映的是 SimOnHW 機體模型，不是實機推力【工程建議】。

### Step 8：Yaw Bias（[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)）

- **官方描述**：QuadPlane 常見的問題是 VTOL 功率大量拿去維持航向，而不是產生升力。成因：VTOL 馬達有微小偏斜、加推力時機架扭轉（常是機翼扭轉造成）、
  TVBS tailsitter 的機翼擋住槳流。後果：轉換中失去航向控制，或失去 roll/pitch 穩定。最常見的症狀是懸停油門偏高，甚至油門推高了也升不起來。
  大型 QuadPlane 常常要刻意把馬達傾斜幾度來增加航向權限；X 型（`Q_FRAME_TYPE`＝1）向外傾，H 型（＝3）向內傾。
- **官方要求**：看懸停 log 的 `RATE.YOut`。無風、無桿量懸停時「If it is over 10% (a value of 0.1)」〔官方原文：判讀門檻，不是本專案驗證過的通過判準〕，就是要修的航向不對稱問題。
  光看懸停可能看起來沒事，要看 log 才發現。修正方式：加強機架抗扭、TVBS 避免擋流、修正或調整馬達傾角。
  持續有航向問題可以試 X↔H 互換，但馬達裝在固定於機翼的 boom 上時，通常設 X。
- **Log**：官方指定 `RATE.YOut`。頁面範例圖同時看各升力馬達輸出（寫成 `RCOUT.C5`–`C8`，那是範例機的通道對應）。
  874611a 的訊息名是 `RCOU`（`libraries/AP_Logger/LogStructure.h:1204`）。
- **本專案**：馬達傾角是機構上的決定，不是參數。HIL 機體模型有沒有反映馬達偏斜與機架扭轉【待驗證】，所以 HIL 的 `YOut` 不能代表實機。

### Step 9：Notch 濾波（[TP#step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)）

- **官方要求**：QHOVER 能沒有振盪地飛之後，下一步就是把 notch 設好；頁面說好的 notch 參數對好的調參很關鍵。
  做法：「hover your QuadPlane for 2 minutes with no pilot input」，同時把 `INS_LOG_BAT_MASK` 設 1 以啟用 FFT 紀錄。
  接著仔細讀〈Managing Gyro Noise with the Dynamic Harmonic Notch Filters〉（`common-imu-notch-filtering.html`，**本檔沒讀**），設好 harmonic notch。
  設濾波時要找出振盪的成因：多數機的振動直接來自轉速的倍數，有些是機架或飛控安裝座的共振。
- **時序整理**（官方各步合起來）：低通 `INS_GYRO_FILTER` 和 PID 濾波在 **Step 3**（首飛前，依槳徑）；harmonic notch 在 **Step 9**（QHOVER 穩定之後）；
  **Step 10** 開頭再要求確認 notch 已經設好。
- **874611a**：`INS_HNTCH_ENABLE`、`INS_HNTC2_ENABLE`、`INS_LOG_BAT_MASK` 都在 A8 清單（子參數因為 ENABLE＝0 沒展開）。
  參數頁說：油門型 notch 不能用在純固定翼，QuadPlane 只在 VTOL 模式可以用（[parameters.html#ins-hntch-mode-harmonic-notch-filter-dynamic-frequency-tracking-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode-harmonic-notch-filter-dynamic-frequency-tracking-mode)）；
  `INS_LOG_BAT_CNT`／`_MASK` 改了要重開機才生效（[parameters.html#ins-log-parameters](https://ardupilot.org/plane/docs/parameters.html#ins-log-parameters)）。
- **Log**：官方只說 FFT 紀錄，沒有點名訊息。【工程建議】874611a 的批次取樣訊息是 `ISBH`／`ISBD`（`libraries/AP_InertialSensor/LogStructure.h:142-144`），振動另看 `VIBE`（`:140`）。
- **本專案**：HIL 的陀螺資料是模擬的，沒有真實振動，notch 只能用實機資料決定【工程建議】。Hero（CubeBlack）重開機要先徵得使用者同意（CLAUDE#5）。

### Step 10：Roll／Pitch 手調（[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)）

- **官方要求**：
  - 不要直接跳去 autotune——「While you may be tempted to jump straight to autotuning, this is not recommended」。多數 QuadPlane 要先手調 roll 和 pitch；
    直接 autotune 可能不穩到墜機。好的手調也會縮短 autotune 的時間，而很多 QuadPlane 的 VTOL 滯空時間本來就短。
  - 開始前回頭確認前面的步驟全部完成，而且 notch 已經設好。
  - 用 QSTABILIZE 或 QHOVER 懸停，挑低風、天空視野好、GPS 鎖定好的時候。每改一次參數，就用搖桿小幅「twitch」去誘發振盪。
    振盪出現時不要大或急的桿量：平順地收油門降落，roll/pitch 只用很慢、很小的輸入控制位置。
  - 調的參數：`Q_A_RAT_RLL_D`、`Q_A_RAT_RLL_P`＋`_I`、`Q_A_RAT_PIT_D`、`Q_A_RAT_PIT_P`＋`_I`。**先 roll，後 pitch**。
  - 程序：D 每次 +50% 直到出現振盪 → 每次 −10% 直到振盪消失 → 再減 25%；P 照同樣三步〔官方原文：步階與裕度，不是本專案建議值〕。
    每次改 P，都要「set the corresponding I term equal to the P term」。可以在地面、最好上鎖時改；熟練的飛手可以在空中用 GCS 改，或用遙控器調參（Transmitter Based Tuning）。
  - notch 設好之後，D 常常可以比預設大很多（頁面說 10 倍並不少見〔官方原文〕），這是好的 notch 的主要好處之一。
  - 做完要仔細看 log，找有沒有隱藏的振盪：QuadPlane 的結構可能讓振盪從外觀看不出來。
  - note：VTOL 馬達不傾轉時，`Q_A_RAT_PIT_FF`、`Q_A_RAT_YAW_FF` 為 0，修正由 P/I/D 主導；pitch 或 yaw 主要靠傾轉馬達控制時，則由 FF 主導（另見 tailsitter 調參頁）。
- **Log**：官方指定 `RATE`、`PIQR`、`PIQP`。874611a 的定義位置：`PIQR`／`PIQP` 在 `ArduPlane/Log.cpp:464-466`，`RATE` 在 `libraries/AC_AttitudeControl/LogStructure.h:202`。
- **4+1**：屬「不傾轉」分支（FF＝0、P/I/D 主導）。**這一步沒有 yaw 的手調程序**（§5.1）。
- **其他官方頁的不同說法**（2026-11-03 補登，§1.7）：Tips 頁說這一步用 QuickTune Lua 腳本比遙控器手調或 AUTOTUNE 好（§4.1 C15）；QUICKTUNE 頁說可以先不做 notch 就跑 QUICKTUNE 取得初步調參、之後設濾波再重調，和本步「notch 已設好」的前提不同（§4.1 C16）。本檔的流程仍照 Tuning Process。
- **影片的不同說法**（2026-11-03 補登）：Han_Fpv 的 QuadPlane 短片說大翼展、剛性差的機體 D 太高會高頻抖、很多大型機 D 調成零（[V7-03](./video_notes.md#v7-03)），方向和本步的 D 步進與「notch 好後 D 可以大很多」相反，見 §4.2 V16。

### Step 11：評估調參（[TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)）

- **官方要求**：判斷目前的調參是否「good enough for a transition flight or for autotuning」。
  - 測試 A：QHOVER 或 QSTABILIZE 起飛 → 從 5° 的小輸入開始，每次放桿回中（pitch、左右 roll、前後，再加四個對角）→ 逐步加到滿桿 →
    滿桿快速瞬打，放手讓搖桿自己彈回中位。之後明顯過衝或振盪就停止測試；可能要再手調才能跑 autotune。
  - 測試 B（只測穩定迴路，不含 input shaping）：`Q_A_RATE_FF_ENAB` 設 0 → 起飛 → 保持一個 roll 或 pitch 輸入 → 放桿，觀察機體自己回平時的過衝 →
    逐步把桿量加到 100%。明顯過衝或振盪就停止，回去手調。測完一定要還原：「Set Q_A_RATE_FF_ENAB to 1 after the tests are complete.」
- **Log**：Process 頁沒有指定。Overview 給了客觀評估法：畫 `ATT` 的 `DesRoll` 對 `Roll`、`DesPit` 對 `Pitch`，增穩模式下實際值應緊跟期望值
  （[vtol-tuning#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)）。874611a 的欄位名是 `DesRoll`、`Roll`、`DesPitch`、`Pitch`（`libraries/AP_AHRS/LogStructure.h:170`）。
- **本專案**：測試 B 會關掉 input shaping。在 HIL 改 `Q_A_RATE_FF_ENAB` 要當次同意＋全表備份＋讀回，測完一定要還原【工程建議，依 CLAUDE#1、#4、#14】。

### Step 12：自動調參（[TP#step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning)）

- **官方描述**：預設值或好的手調常常就夠了，autotune 通常還能再改善。
- **官方前提**：機體看起來夠穩，而且電池撐得過一整個 autotune。方法有兩種：QUICKTUNE（`quicktune.html`），以及 QAUTOTUNE 模式——
  後者「no longer the recommended method, and is not compiled into most firmware」。
- **Quick VTOL Tune**（[TP#using-the-quick-vtol-tune-lua-applet-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-quick-vtol-tune-lua-applet-to-automate-tuning)）：
  note 說 ArduPlane 4.6 起已直接整合進韌體。Lua 版要用記憶體夠跑 Lua 的飛控（例如 F7、H7），先設好 scripting 並配足記憶體（GitHub 上的 VTOL-quicktune.md，**本檔沒讀**）。
  Step 13 補充說它**不會**改 `Q_A_ACC_*_MAX`。
- **QAUTOTUNE**（[TP#using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)）：
  - 照 qautotune-mode 頁操作（**本檔沒讀**）；一次只調一軸（用 `Q_AUTOTUNE_AXES` 選）。單軸通常要 5–8 分鐘，手調不夠好會更久；
    電量撐不到 8 分鐘的垂直飛行就不建議做〔官方原文〕。
  - 可能失敗的原因：陀螺雜訊高、`Q_M_THST_EXPO` 錯、機架或酬載座太軟、減振座太軟、ESC 非線性、`Q_M_SPIN_MIN` 太低、槳或馬達過載、
    對 tailsitter 的 pitch/yaw 或 tiltrotor 的向量偏航軸做 autotune（這些軸需要 FF）。失敗就要重新手調。
  - 成功的跡象：`Q_A_ANG_PIT_P`、`Q_A_ANG_RLL_P` 上升；`Q_A_RAT_PIT_D`、`Q_A_RAT_RLL_D` 大於 `Q_AUTOTUNE_MIN_D`。
  - QAUTOTUNE 會把每一軸調到機體能忍受的最緊，有些機會因此過於靈敏。頁面給了多數機下調 angle P 與 yaw rate P／I 的參考，
    但註明**只有 QAUTOTUNE 給出更高值時才改**（數值見原文，本檔不轉錄）。
- **874611a**：
  - `QAUTOTUNE_ENABLED` 預設只在 SITL 編入（`ArduPlane/qautotune.h:10-12`）。hwdef 目錄裡只有 `JHEMCUF405WING` 另外定義了這個巨集，
    所以 CubeBlack／CubeOrangePlus 的 hwdef 沒有打開它。build 證據：唯讀樹 `build/CubeBlack/`（C8）與 `build/CubeOrangePlus-SimOnHardWare/`（O1）的
    `ArduPlane/mode_qautotune.cpp.53.o` 都沒有程式碼（檔案 752 B，只有 ELF 檔頭；`.text`／`.data`／`.bss` 都是 0 B，沒有任何函式區段）。
    `build/sitl/` 的同一檔有 `ModeQAutotune` 的函式（12,176 B）。現役映像是否和 build 目錄同一份**沒核對** ⇒ 板上能不能用 QAUTOTUNE，
    要讀板確認（要開埠，需當次同意，CLAUDE#1）。A8 SITL 清單有 `Q_AUTOTUNE_AXES`／`_AGGR`／`_GMBK`／`_MIN_D`。
  - 內建 QUICKTUNE：`AP_QUICKTUNE_ENABLED` 預設等於 `HAL_QUADPLANE_ENABLED`（`ArduPlane/mode.h:16-17`），支援的模式是 GUIDED（`mode.h:396-397`）、
    QHOVER（`:785-786`）、QLOITER（`:820-821`）；A8 清單有 `QWIK_ENABLE`（子參數沒展開）。
- **QUICKTUNE 頁**（2026-11-03 補登，只讀指定段落，§1.7）：
  - 前提：先照 Tuning Process 做完 Step 1–11，再在 Step 12 用；要調到最好也要先設好 notch [QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)。
  - 但同一個 note 接著說可以**先不做 notch** 就跑 QUICKTUNE 取得初步調參（懸停都不穩時改看手調那一節），之後設好濾波再重調——和 Step 10「notch 已設好」的前提不同，見 §4.1 C16。
  - 預設會依 `INS_GYRO_FILTER` 一起調部分 PID 濾波；這是 874611a `QWIK_AUTO_FILTER`（預設啟用）的官方說法，以前知識庫只有原始碼依據。
  - 優點是比 QAUTOTUNE 安全（機體不必晃動），所以 QAUTOTUNE 只建議專家用；缺點是找不出最大角加速度、也不調姿態角外環。
  - 【工程建議】跑 QUICKTUNE 時增益與 PID 濾波可能一起變，事後要依 R4／R14（`quadplane_tuning_rules.md`）重驗濾波與 rate。
- **Log**：官方沒有指定。
- **本專案**：在 HIL 跑任何自動調參都會寫參數，所以要使用者當次同意，並事先做全表備份（CLAUDE#1、#4）。HIL 的調參結果反映的是模擬機體，
  不能拿來當實機增益，也不能用模擬專用增益去壓振盪（CLAUDE#15）【工程建議】。

### Step 13：輸入整形（[TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)）

- **官方描述**：這組參數決定飛起來的手感；調參很激進的機，靠它仍可以飛得溫和。
  頁面列最重要的幾個：`Q_A_RAT_YAW_P`（頁面描述成「yaw rate x 45 degrees/s」，見 §4.1 C3）、`Q_A_ANGLE_MAX`、`Q_A_ACC_P_MAX`／`_R_MAX`／`_Y_MAX`、`Q_A_ANG_LIM_TC`。
- **官方要求**：
  - QAUTOTUNE 會把 `Q_A_ACC_*_MAX` 設成測試量到的最大值。沒有仔細測試，不要超過 QAUTOTUNE 的建議；而且「In most cases pilots will want to reduce these values significantly.」
    Quick VTOL Tune 不會動這三個值。
  - 直接掛大型酬載的機：三個 `Q_A_ACC_*_MAX` 都乘上（最小起飛重／最大起飛重）〔官方原文：公式，不是本專案建議值〕。
  - `Q_A_ANG_LIM_TC` 加大會比較平順，代價是反應變慢。特技機保留 QAUTOTUNE 給的 ACC_MAX，靠減小 `Q_A_ANG_LIM_TC` 調手感。
  - 完整清單：`Q_A_RAT_YAW_P`、`Q_A_ANGLE_MAX`、`Q_A_ACC_P_MAX`、`Q_A_ACC_R_MAX`、`Q_A_ACC_Y_MAX`、`Q_A_ANG_LIM_TC`、`Q_A_RATE_P_MAX`、`Q_A_RATE_R_MAX`、
    `Q_A_RATE_Y_MAX`、`Q_A_RATE_WPY_MAX`、`Q_P_NE_JERK`、`Q_P_D_JERK`、`Q_LOIT_ACC_MAX_M`、`Q_LOIT_ANG_MAX`、`Q_LOIT_BRK_ACC_M`、`Q_LOIT_BRK_DELAY`、`Q_LOIT_BRK_JRK_M`、`Q_LOIT_SPEED_MS`。
- **874611a**：清單裡的 `Q_P_NE_JERK`、`Q_P_D_JERK`，在 874611a 叫 **`Q_P_JERK_NE`、`Q_P_JERK_D`**（`AC_PosControl.cpp:136`、`:145`），其餘名字 A8 清單都有。
  頁面沒提 `Q_A_INPUT_TC`，874611a 有這個參數（`AC_AttitudeControl.cpp:128-134`）。
- **Log**：無。

### 2.14 Step 11 之後：轉換（Transitions 頁只描述行為，沒有調參步驟）

Process 頁沒有轉換的調參步驟，Step 11 只負責判斷能不能做轉換飛行。Transitions 頁描述的官方行為（4+1 適用的部分）：

- **VTOL→固定翼**（[transitions#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol)）：
  - 切 MANUAL／ACRO：VTOL 馬達**立刻停**。【官方警告】「If you do not have sufficient airspeed, an immediate stall will occur!」
    有些使用者因此改用 QSTABILIZE 或 QLOITER 當逃生模式。
  - 切其他固定翼模式：VTOL 馬達持續提供升力與穩定，直到達到 `AIRSPEED_MIN`（沒有空速計時用估計值），這段叫「Transition airspeed wait」。
    non-tilt 構型下：FBWB／CRUISE 的油門桿照該模式控制前推，轉換中套用最低前推油門（`TKOFF_THR_MIN` 非零就用它，否則用 `TRIM_THROTTLE`）；
    FBWA／STABILIZE 的油門桿直接控制前推。除非設了 `Q_OPTIONS` bit 0，轉換中升降舵輸入是對 VTOL 馬達的爬升／下降需求。
  - 達到 `AIRSPEED_MIN` 之後，VTOL 出力在 `Q_TRANSITION_MS` 內逐漸降到 0。`Q_TRANS_FAIL` 非零時，在達到 `AIRSPEED_MIN` 前逾時就取消轉換，改執行 `Q_TRANS_FAIL_ACT`。
  - 轉換用的空速可以在 `CTUN.As` 看到。
  - TECS 接手油門的那一瞬間可能出現 `THR_SLEWRATE` 平滑不到的跳動，要用 `TECS_THR_ERATE` 平滑。
  - 【官方警告】轉換時所有馬達可能都在高出力，電壓可能掉到最低值以下、傷電池，極端時 VTOL 出力不足而墜機。AUTO 模式的 VTOL→固定翼轉換目前用 `TKOFF_THR_MAX` 推前推馬達。
    判斷方法是看一次**手動**轉換的日誌裡的電池電壓；解法有較高 C 數的電池、前推與 VTOL 分開供電、或用 `BATT_WATT_MAX` 等參數限制電流。
- **固定翼→VTOL**（[transitions#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)）：
  前推馬達立刻停，舵面在減速期間繼續提供穩定；切到定高模式會管 VTOL 出力以維持高度；切到定點模式會推算停止點。
  俯仰限制一開始是 0°，在 `Q_BACKTRANS_MS` 內逐步放寬到 `Q_A_ANGLE_MAX` 與 `PTCH_LIM_MAX_DEG` 的較小者（QACRO 除外），即使有限制仍可能爬高。
  `Q_VFWD_GAIN` 非零時，VTOL 模式下會用前推馬達在風中保持位置（參數頁說這個參數已不建議使用，改用 `Q_FWD_THR_USE`）。
- **Log**：官方指定 `CTUN.As`（874611a 在 `ArduPlane/Log.cpp:365`）和手動轉換時的電池電壓（`BAT.Volt`，`libraries/AP_BattMonitor/LogStructure.h:66`）。
- **874611a 補充**：`Q_TRANSITION_MS` 單位是 ms（`quadplane.cpp:25-31`）；`Q_TRANS_FAIL` 單位是 s，只在 AIRSPEED_WAIT 狀態計時（`:339-346`、`:1548-1551`）；
  `Q_TRANS_FAIL_ACT` 的選項是 −1 只警告、0 QLand、1 QRTL（`:450-454`）；`Q_BACKTRANS_MS` 在 `:443-448`；`TECS_THR_ERATE` 在 `libraries/AP_TECS/AP_TECS.cpp:269-275`。
  A8 清單沒有 `BATT_WATT_MAX`、`Q_TILT_MAX`【推論：父參數 `BATT_MONITOR`／`Q_TILT_ENABLE` 沒啟用，子參數被隱藏】。
- **本專案**：`Q_TRANS_FAIL` 採不採用還沒決定（Q26）；`THR_FAILSAFE`／`FS_*` 在 Q15／Q25 未決前 policy 一律拒寫。顧問只說明官方行為，不建議寫入這些參數。

---

## 3. 官方明示的警告與前提

表中「內容」欄的數字（A15 的 8 分鐘、A17 的 P:I＝1:2、A27 的 25 %、一半等）都是〔官方原文〕（頁面見「出處」欄、wiki commit 見 §1），不是本專案的建議值或通過判準。

| # | 類型 | 內容（轉述） | 出處 | 對 4+1 |
|---|---|---|---|---|
| A1 | 前提 | 預設 VTOL PID 應能讓多數機架一開始就受控懸停——前提是馬達機構安裝、對正正確，而且 ESC 已校準 | [vtol-tuning#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview) | 適用 |
| A2 | 警告 | 推力曲線非線性就調不好，甚至可能完全不穩而墜機 | TP#step-1 | 適用 |
| A3 | 警告 | 沒有自己的推力台資料，expo 不要超過頁面給的上限 | TP#step-1（warning 框） | 適用 |
| A4 | 前提 | `Q_M_BAT_IDX` 要指向 VTOL 馬達的電池 | TP#step-1 | 前推與 VTOL 分開供電時尤其重要 |
| A5 | 前提 | 初始調參在最靈活的構型（最小起飛重、滿電）做 | TP#step-3 | 適用 |
| A6 | 警告 | 未調參機的第一次起飛最危險；frame type 錯會極快偏航或完全失控 | TP#step-4 | 適用 |
| A7 | 前提 | 重大改動後一律 QSTABILIZE；高度控制器空中測過之前不用 QHOVER 起飛；低風、無雨、溫度範圍內；先練 QSTABILIZE | TP#step-4 | 適用 |
| A8 | 警告 | 觀眾、飛手保持安全距離；先複習解除武裝的方法 | TP#step-5 | 適用 |
| A9 | 警告 | 增益減半之後，對大輸入與擾動反應可能很慢，桿量要極小 | TP#step-6 | 適用 |
| A10 | 警告 | 懸停油門很低時可能出現快速馬達振盪；學到的懸停值偏高代表推力不足 | TP#step-7 | 適用 |
| A11 | 警告 | yaw bias 可能讓轉換中失去航向控制；光看懸停看不出來 | TP#step-8 | 適用 |
| A12 | 前提 | notch 要在 QHOVER 能沒有振盪地飛之後才做；資料是無桿量懸停 2 分鐘 | TP#step-9 | 適用 |
| A13 | 警告／前提 | 直接 autotune 可能不穩到墜機；手調前要完成前面所有步驟並設好 notch；振盪時不要大或急的桿量；QuadPlane 的振盪可能從外觀看不出來 | TP#step-10 | 適用 |
| A14 | 警告 | 評估測試中出現明顯過衝或振盪就停止 | TP#step-11 | 適用 |
| A15 | 前提 | autotune 要夠穩、電量夠（QAUTOTUNE 至少要撐 8 分鐘垂直飛行）、一次一軸 | TP#step-12 | 適用（QAUTOTUNE 的可用性見 §4.1 C7） |
| A16 | 警告 | 沒仔細測試，不要把 `Q_A_ACC_*_MAX` 設得比 QAUTOTUNE 建議的高 | TP#step-13 | 適用 |
| A17 | 要求 | `Q_P_D_ACC_P/I` 修改時要維持 P:I＝1:2（「I is twice the size of P」），而且「These values should never be increased」 | [vtol-tuning#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) | 適用，但和其他官方內容有衝突（§4.1 C4） |
| A18 | 前提 | Loiter 不太需要調，前提是 roll/pitch 調好、GPS 與羅盤良好、振動可接受 | [vtol-tuning#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning) | 適用 |
| A19 | 要求 | VTOL 馬達的 PWM 範圍由 `Q_M_PWM_MIN/MAX` 決定（那些輸出的 `SERVOx_MIN/MAX` 會被忽略），要設成 ESC 預期的範圍 | [qp-parameters#key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters) | 適用 |
| A20 | 描述 | 「The most critical tuning parameters are Q_A_RAT_RLL_P and Q_A_RAT_PIT_P.」頁面寫的預設值與 874611a 的 QuadPlane 預設表一致（`quadplane.cpp:581-589`，〔韌體預設〕），並說 QuadPlane 可能需要明顯更高的值 | qp-parameters#key-parameters | 適用（數值不轉錄） |
| A21 | 建議＋警告 | 建議用 `ARMING_RUDDER` 允許方向舵上鎖；飛行中不要打滿左舵＋零油門，否則可能把馬達上鎖 | qp-parameters#key-parameters | **本專案 HIL 禁止寫 `ARMING_RUDDER`（CLAUDE#15）**；顧問不可建議寫入 |
| A22 | 描述 | 較重的機因為慣量大，把 `SCHED_LOOP_RATE` 調高沒有好處，只會讓日誌變大；參數頁另說它只該由開發者改 | qp-parameters#key-parameters；[parameters.html#sched-parameters](https://ardupilot.org/plane/docs/parameters.html#sched-parameters) | 兩型機都屬「較重」；改了要重開機 |
| A23 | 要求 | QuadPlane 需要 GPS 鎖定才能正常運作；不要在室內飛 | [qp-parameters#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)（Note） | 適用 |
| A24 | 警告 | `INITIAL_MODE` 設成 VTOL 模式、解鎖前又切到固定翼模式（MANUAL／ACRO／TRAINING 除外），等於處在轉換中，解鎖後馬達會轉起來 | qp-parameters#q-options（Warning） | 適用 |
| A25 | 描述 | VTOL 飛行中 RC 失聯超過 `FS_LONG_TIMEOUT` 會立即 QLAND，除非設 `Q_OPTIONS` bit 5（改 QRTL）或 bit 20（改 RTL） | [qp-parameters#setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#setup) | 適用；本專案 policy 拒寫 `FS_*`／`THR_FAILSAFE` |
| A26 | 警告 | 切 MANUAL／ACRO 時空速不足會立刻失速；轉換時電池可能壓降過大 | §2.14 | 適用；本專案 base 層 `FLTMODE_CH 8`、ch8 ≥ 1750＝MANUAL，HIL 禁寫 `FLTMODE*`，改逃生模式是使用者自己的決定 |
| A27 | 要求 | `*_SMAX` 不要超過致動器最大轉速率的 25%；`INS_GYRO_FILTER`＝0 表示不濾波，不建議；`INS_HNTCH_FREQ` 要低於後端陀螺速率的一半；`Q_FWD_THR_USE` 不要用在 tailsitter；`Q_ASSIST_SPEED` 為 0 會造成 pre-arm 失敗（用意是逼使用者明確設定） | [parameters.html](https://ardupilot.org/plane/docs/parameters.html) 各參數說明 | 適用 |

---

## 4. 衝突（依適用條件分開列，不混合）

### 4.1 官方各頁之間，以及官方頁與 874611a

**C1 調參順序：Overview 粗順序 vs Process Step 1–13**
- Overview（[#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)，建議語氣）：先在 QSTABILIZE 調 rate roll/pitch **P** → QHOVER 定高 → QLOITER → Auto。
- Process：先準備（Step 1–4）→ 首飛與「有振盪就減半」的粗調（Step 5–6）→ **在 rate 細調之前**就做 QHOVER 測試、hover learn、設垂直加速度增益（Step 7）→ yaw bias（Step 8）→ notch（Step 9）
  → rate 手調，而且**先 D 後 P**（Step 10）→ 評估（11）→ autotune（12）→ 輸入整形（13）。
- 適用條件：Overview 自己就把一般 QuadPlane 指向 Process 頁做詳細步驟，它的順序只是粗分層。
  【工程建議】4+1 以 Process 為準；Overview 的粗順序（rate → QHOVER → QLOITER → Auto）只當成分層方向。

**C2 濾波時機：Overview vs Process**
- Overview（[#filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)）：QuadPlane 常受振動影響，濾波「critical」。濾波先最佳化，D 項才能調到最好；但很多情況下只調 P 也能有合理表現。沒有點名任何參數。
- Process：陀螺低通與 PID 濾波在 Step 3（首飛前，依槳徑；加速度計低通也在 Step 3，但給的是固定範圍）；harmonic notch 在 Step 9（Step 5–8 之後）；Step 10 開頭要求確認 notch 已設好。
- 這兩頁不算互相矛盾，只是詳細程度不同。【工程建議】照 Process 的時序。Overview「只調 P 也可能夠」那句，不能拿來跳過 Step 9。

**C3 `Q_A_RAT_YAW_P` 的換算式（Process 頁內部不一致）**
- Step 3 與 Step 13 都用 `Q_A_ACC_Y_MAX` 換算 `Q_A_RAT_YAW_P`，但兩條式子的分母**差 100 倍**（TP#step-3、TP#step-13）。
- Step 13 還把 `Q_A_RAT_YAW_P` 描述成「yaw rate x 45 degrees/s」。但在 874611a，`Q_A_RAT_YAW_P` 是偏航**角速率 PID 的 P 增益**，單位 s/rad
  （`libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:208-214`），不是飛手的偏航速率比例。874611a 的 `Q_A_ACC_Y_MAX` 單位是 deg/s/s（`AC_AttitudeControl.cpp:175-183`）。
- 【推論】其中一條可能是舊的 centidegree 單位殘留，也可能兩條都是把「飛手偏航速率」參數和 rate P 搞混。
  【工程建議】兩條都不採用，等查過 4.7 前後的原始碼或上游文件 PR 再說【待驗證】。

**C4 垂直加速度增益 `Q_P_D_ACC_*`：Overview vs Process Step 7 vs 874611a**
- Overview（[#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)）：P:I 維持 1:2、「never be increased」；動力很強的機可以兩者同減 50%，頁面另附一組範例數字。
  依 commit `f17043f60f` 的 diff，那段只把 `Q_P_ACCZ_*` 改名成 `Q_P_D_ACC_*`，**範例數字沒有跟著換尺度**。
- Process Step 7：依學到的 `Q_M_THST_HOVER` 乘固定係數**設定** P、I（I 的係數是 P 的兩倍）；note 說 4.6 以前的舊名係數大 10 倍。
- 874611a：Plane 預設的 `Q_P_D_ACC_P`、`_I` 本身**不是** 1:2，而是約 0.3:1（〔韌體預設〕P 0.03、I 0.1，`AC_PosControl.cpp:18-19`，`APM_BUILD_ArduPlane` 分支；不是建議值）；參數說明寫從 4.6 升級時 ×0.1（`:199-212`）。
- 衝突點有三個：
  (a) Overview 的範例數字是改名前的尺度（4.6.3 的 Plane 預設也是舊尺度，見 `parameter_version_map.md` §3.5），套到 874611a 尺度會比韌體預設大一個數量級，直接違反同一段的「不要調高」；
  (b) 用 Step 7 的係數（見原文）、官方預期的懸停值範圍 0.3–0.6 和 874611a 預設直接換算：算出的 **P 不低於**預設；懸停值低於 0.5 時，算出的 **I 反而低於**預設。
  【推論】所以和「不要調高」字面上有張力的**只有 P**；
  (c) 韌體預設本身不是 1:2，第一次照 Step 7 設定後，P:I 會從預設的約 0.3:1 變成 1:2。
- 【工程建議，方法層次】方法參考 Process Step 7（依懸停值推導，P:I＝1:2〔官方原文：公式，不是本專案建議值〕）。1:2 這個比例和尺度無關：×0.1 同時乘在 P 和 I 上，Overview 與 Step 7 都是 1:2。
  Overview 的範例數字不用。任何數值都要依**目標韌體的名稱與尺度**換算、以板上全表備份為基準，而且只能在有實機 Log 之後經 change_proposal 由使用者批准。
  (b) 的「不要調高」是相對什麼（韌體預設，還是 Step 7 設定後的值），頁面沒說，要用上游文件 PR 或討論核對【待驗證】。

**C5 參數名與 Log 欄位名（頁面 vs 874611a）**
- Overview：`Q_P_POSZ_P`（874611a 叫 `Q_P_D_POS_P`）、`Q_YAW_RATE_MAX`（2022-07 轉換之後韌體就只剩註解，4.6.3、4.7.1、874611a 都沒有這個參數，改用 `Q_PLT_Y_RATE`），見 §0。
- Process Step 13：`Q_P_NE_JERK`／`Q_P_D_JERK`（874611a 叫 `Q_P_JERK_NE`／`Q_P_JERK_D`）。
- Overview 的 Log 欄位寫 `DesPit`，874611a 的 `ATT` 欄位是 `DesPitch`（`libraries/AP_AHRS/LogStructure.h:170`）。
  Process Step 8 寫 `RCOUT`，874611a 的訊息名是 `RCOU`（`libraries/AP_Logger/LogStructure.h:1204`）。
- 【工程建議】對 874611a 一律用 874611a 的名字；寫入不存在的名字要大聲失敗（CLAUDE#14）。

**C6 QUICKTUNE 的定位：Overview vs Process**
- Overview（[#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)）：「Alternatively」可以用 QUICKTUNE 自動調 rate 參數，沒寫任何前提。
- Process：Step 10 說不要直接跳去 autotune，要先手調；Step 12 要求夠穩、電量夠。
- 適用條件：Overview 是概觀頁，Process 是一般 QuadPlane 的詳細步驟。【工程建議】照 Process：先完成 Step 1–11 再用 QUICKTUNE。

**C7 QAUTOTUNE 可不可用：Process vs 874611a**
- Process Step 12：QAUTOTUNE 已不建議，多數韌體也沒編進去。參數頁照樣列出 `Q_AUTOTUNE_*`（產生器從原始碼抓，不代表你的映像有）。
- 874611a：預設只有 SITL 編入（`qautotune.h:10-12`），A8 SITL 清單有 `Q_AUTOTUNE_*`。HIL 的 C8／O1：build 目錄裡的 `mode_qautotune` 目的檔沒有程式碼（build 證據，見 §2 Step 12）；
  現役映像是否和 build 同一份沒核對 ⇒ 板上能不能用要讀板確認（需當次同意）。內建 QUICKTUNE 只在 GUIDED／QHOVER／QLOITER 可用（§2 Step 12）。
- 【工程建議】SITL 上能跑 QAUTOTUNE，不代表 HIL 或實機也能跑。要先依目標映像確認有沒有這個模式。

**C8 `Q_OPTIONS` bit 22 的說法：Parameter setup 頁 vs 874611a**
- Parameter setup 頁（[#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)）：依 VTOL／固定翼角度 P 的比例縮放固定翼 FF，「rather than reducing VTOL angle P based on airspeed」；只在高空速回轉換出現振盪時才用。
- 874611a 參數說明寫的是「as well as」（`ArduPlane/quadplane.cpp:283`）。程式在轉入 VTOL 的 POSITION1 階段**無條件**呼叫 `setup_rp_fw_angle_gains()`（`quadplane.cpp:2705-2706`），
  bit 22 只**另外**做 FF 縮放（`ArduPlane/Attitude.cpp:163-170`）⇒ 874611a 是兩件事都做。
- 【工程建議】以 874611a 原始碼為準；要用 bit 22 的話先在 SITL 驗證【待驗證：沒有 SITL／實飛驗證】。

**C9 `Q_OPTIONS` bit 8 的適用範圍**
- Parameter setup 頁說 bit 8 讓 QASSIST 只用 VTOL 馬達，沒說只限 tailsitter。參數頁與 874611a 程式都只在 tailsitter 才有作用（`quadplane.cpp:4761`）。
- 【工程建議】對 4+1，bit 8 無效。

**C10 `Q_BACKTRANS_MS` 的範圍：Transitions 頁 vs 874611a**
- Transitions 頁（[#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)，note）：套用在所有固定翼→VTOL 轉換，QACRO 除外。
- 874611a：DisplayName 是「SLT and Tiltrotor back transition pitch limit duration」，描述說的是「切進**位置控制**模式」時（`quadplane.cpp:443-448`）。
- 【推論】SLT 應該就是升力與推力分開的 4+1，所以 4+1 在範圍內。但「只在位置控制模式」和「所有轉換」哪個對【待驗證】。

**C11 Transitions 頁內部：轉 FBWB／CRUISE 時的油門桿**
- non-tilt 條目：油門桿照該模式控制前推，轉換中套用最低前推油門。
- tilt-rotor 條目裡卻寫「Transitioning to FBWB/CRUISE in any configuration, throttle stick has no effect」，直到轉換完成。
- 兩句對 4+1 的意思不一致，頁面也沒說哪句為準【待用 874611a 原始碼核對】。

**C12 `Q_OPTIONS` bit 19：三個來源三種說法**
- Parameter setup 頁：`Q_TRANS_FAIL` 逾時、而且**空速**大於 `AIRSPEED_MIN` 的一半時直接完成轉換；沒說只限 tiltrotor。
- Transitions 頁：note 開頭寫「for tiltrotors only」，條件是**地速**大於 `AIRSPEED_MIN` 的一半。
- 874611a 程式：條件是 `tiltrotor.enabled()` 而且**地速**大於 `AIRSPEED_MIN` 的一半（`quadplane.cpp:1558-1559`），和 Transitions 頁一致；
  但同處 `:1556` 的註解寫「for non-tiltrotors」，註解和程式不符。
- 【工程建議】對 4+1，bit 19 在 874611a 無效，以程式行為為準。

**C13 Transitions 頁章節擺放**
- 「TECS 接手油門」note 和「電池壓降」warning 講的都是 VTOL→固定翼，卻放在〈Transition to a VTOL mode from Fixed Wing〉章節下。引用時以內容為準，錨點照實標。

**C14 參數頁說明 vs 874611a 的升級換算**
- 參數頁的 `Q_P_D_ACC_PDMX`、`Q_P_D_ACC_D_FF` 說明寫「_ACCZ_P * 0.1」（874611a 的 `@Description` 也一樣），但 874611a 的 `convert_parameters()` 對這兩個是**不縮放直接搬**
  （`AC_PosControl.cpp:1839-1840`）。只有 `ACCZ_P/I/D` 乘 0.1（`:1879-1891`）。【待驗證】PDMX 的範圍已經改了，舊值原封不動搬過來是否合理。
- 參數頁 `FFT_WINDOW_SIZE` 的說明文字寫 32–512，Range 欄卻寫 32–1024（兩個都是〔官方原文〕；[parameters.html#fft-parameters](https://ardupilot.org/plane/docs/parameters.html#fft-parameters)）。

**C15 Step 10 用手調還是 QuickTune：Tips 頁 vs Process**（2026-11-03 補登；NotebookLM 第九輪 §3.2 C-1）
- Tips 頁（[#tips-for-improving-quadplane-safe-operation](https://ardupilot.org/plane/docs/quadplane-reliability.html#tips-for-improving-quadplane-safe-operation)）：首飛前照 Tuning Process；在 Step 10 用 QuickTune Lua 腳本，比遙控器手調或 AUTOTUNE 模式好（第九輪引文 [P1#23]）。
- Process Step 10：不要直接跳去 autotune，多數 QuadPlane 要先手調 roll／pitch 才撐得住 autotune（[P1#22]）；自動調參放在 Step 12。QUICKTUNE 頁自己也說先做 Step 1–11、在 Step 12 用（[P6#9]）。
- 適用條件：三頁都沒寫適用哪類機體。Tips 頁講的是 Step 10 的**工具**（QuickTune 取代遙控器手調），Process 講的是**先後**（手調在前、自動調參在後）；QuickTune 本身不會讓機體大幅晃動（QUICKTUNE 頁），這可能是 Tips 頁偏好它的理由【推論】。
- 【工程建議】知識庫主流程照 Process（Step 10 手調、Step 12 自動調參）；Tips 頁的路徑記成官方的替代做法，要用時由使用者決定，並照 R4／R14 重驗（QUICKTUNE 會一起動 PID 濾波）。874611a 的 HIL 板只有內建 QUICKTUNE（C7）；不論哪條路，結果都要用 log 驗收【待驗證：沒有 4+1 的飛行比較】。

**C16 notch 要不要先做：QUICKTUNE 頁 vs Process Step 10**（2026-11-03 補登；NotebookLM 第九輪 §3.2 C-2、§4 E2）
- QUICKTUNE 頁（[#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)）頁首 note：先做 Step 1–11、在 Step 12 用，要調到最好也要先設好 notch；但接著說可以不做這一步（指 notch）先跑 QUICKTUNE 取得初步調參，懸停都不穩時去看手調那一節，之後設好濾波再重調（[P1#24]）。NotebookLM 把這句讀成「無法穩定懸停就必須手調」，漏了「可以先不做 notch」這一層（第九輪 §4 E2）。
- Process Step 10：開始前要確認前面步驟都完成、notch 已設好（第九輪 K3）。
- 適用條件：QUICKTUNE 頁給的是**替代路徑**（先求初步調參、再補濾波、再重調），沒說適用哪類機體；Process 給的是一般 QuadPlane 的主流程。兩者不是互相否定。手調連結指向 Copter 頁（§1.7）。
- 【工程建議】主流程照 Process；若走「先 QUICKTUNE、後 notch」，notch 設好後一定要重調、重驗（R4：濾波與增益分開改；QUICKTUNE 預設也會動 PID 濾波），而且前後兩輪的增益不能直接比【待驗證】。

### 4.2 官方 vs 影片（Chris Rosser〈Complete ArduPilot Tuning Guide〉ArduCopter 系列；V16 是 Han_Fpv 的 QuadPlane 短片）

先講清楚這一節的來源：

- 影片內容依同目錄 [`video_notes.md`](./video_notes.md)（第二輪 2026-10-26 已在瀏覽器頁內對原始 ASR 字幕逐條核對；字幕是 YouTube 英文**自動字幕（ASR）**，全文依著作權規則未存檔）。
  每個影片連結前面標了對應的條目編號（`Vn-mm`，連到 `video_notes.md` 的錨點），連結秒數是該條目的起點；第二輪改過時間戳的條目已照 `video_notes.md` 同步
  （本表受影響的是：「由下往上調」改指 V4-06（起點 02:50）、「退 10–20 %」改指 V4-22（07:58）、「手調一定比自動調好」改指 V3-03（02:35）、D 對量測值微分改指 V3-06（04:31）、
  `LOIT_ACC_MAX` 第二種說法改指 V5-25（11:26））。第二輪沒有剔除任何條目（`video_notes.md` §9.1）。條目和 ASR 一致性的核對紀錄在各條「字幕核對」欄；**本檔作者沒有另外看影片或讀字幕**。
  逐條細節（含 Copter→QuadPlane 參數對應）見 `video_notes.md`、`experience_table.md`。
- 表的 `#` 欄（V1–V16）是本表的列編號，不是影片編號；影片條目一律寫成 `Vn-mm`。V16 是 2026-11-03 補登的另一支影片（Han_Fpv 的 QuadPlane 短片，`video_notes.md` §10），不屬下一點說的 ArduCopter 系列；它沒有兩輪核對，條目直接對原始 ASR 寫成。
- 這些影片講的是 **ArduCopter 多旋翼**，作者自己把適用範圍限定在**約 8 吋以下的業餘機**
  （[V1-01](./video_notes.md#v1-01)：[4pkSnBqA_m4&t=117s](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s)、[V2-01](./video_notes.md#v2-01)：[qiA7bCsXBFg&t=26s](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=26s)、[V4-03](./video_notes.md#v4-03)：[PTUjHXT0M4Q&t=64s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s)）。
  官方 Process 頁的初值表則涵蓋到 20–30 吋槳（Step 1、Step 3）。對 Pioneer（22 吋）、Hero（15 吋）而言，官方 QuadPlane 流程才在宣稱範圍內，影片只能當輔助。
- 數字：「影片做法」欄**不記作者設定的 PID／濾波／限制數值**；作者的步進或退回幅度標〔作者經驗（Copter 小機），未經驗證〕，作者的判讀門檻標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」。
  「官方做法」欄的數字都是〔官方原文〕（Tuning Process `00305d7f49`、Overview `f17043f60f`、Parameter setup `c2c2d03123`；全參數表以 2026-10-26 latest 頁為準），不是本專案建議值。
- 下表「4+1 採用」欄是【工程建議】，只談方法層次、不含數值。影片做法若要試，只能當流程外的 SITL 實驗，不和官方步驟混在同一輪。

| # | 主題 | 影片做法（適用條件） | 官方做法（適用條件） | 4+1 採用【工程建議；方法層次，不含數值】 |
|---|---|---|---|---|
| V1 | 整體順序 | 作者口述課程順序：首次試飛之後依序是陀螺濾波 → rate PID → angle → AltHold → Loiter → 自主航點導航，各章用「上一層調好才進下一層」銜接；作者沒給各步的驗收標準，也沒說改了內層後要不要重測外層（ArduCopter）（[V6-14](./video_notes.md#v6-14)：[nIgLfvyRhKk&t=286s](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=286s)；順序依據的字幕段是 [00:02:10](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=130s)–00:04:25，見該條「字幕核對」欄）；垂直三層由下往上調：throttle（加速度）→ 速度 → 位置（[V4-06](./video_notes.md#v4-06)：[PTUjHXT0M4Q&t=170s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=170s)）；先把濾波調好再調 rate（[V2-67](./video_notes.md#v2-67)：[qiA7bCsXBFg&t=3021s](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=3021s)） | Process Step 1–13（QuadPlane）：QHOVER 與垂直加速度初設（Step 7）排在 rate 細調（Step 10）之前；notch（Step 9）排在首飛、粗調、QHOVER、yaw bias 之後；輸入整形排最後 | 照官方 Step 1–13 的順序；影片只當課程架構看 |
| V2 | 首次懸停 | 在空曠場地用 Stabilize：解鎖、起飛、懸停幾秒、降落，再看日誌、正式開始調參（已完成前面各項設定的 8 吋 Copter）（[V1-45](./video_notes.md#v1-45)：[4pkSnBqA_m4&t=2034s](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s)） | Step 5 的 11 步首飛程序（先驗證上鎖、離地即放回、1 m 小輸入、振盪就降落）、Step 6 減半；notch 資料另外要無桿量懸停 2 分鐘（Step 9） | 照官方程序 |
| V3 | rate 調參程序 | 作者的順序是 D → P → I → D_FF → FF，說照這順序是單向流程、不必回頭（[V3-15](./video_notes.md#v3-15)：[9laDDE3tv-g&t=632s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=632s)）；實際示範是先只動 P 定 P:D 比例（[V3-25](./video_notes.md#v3-25)：[9laDDE3tv-g&t=1123s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1123s)），再以同一倍率等比放大 P、I、D（[V3-29](./video_notes.md#v3-29)：[9laDDE3tv-g&t=1250s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1250s)）；D_FF 與 FF 兩步本片沒有示範（ArduCopter） | Step 10：D 與 P 各自用「+50% 到振盪、−10% 到消失、再 −25%」〔官方原文〕找；每次改 P 就令 I＝P；不傾轉機 FF＝0；沒提 D_FF | 方法照官方 Step 10（步階與裕度是官方給的，不是本專案建議值）；步長與裕度不要和影片混用 |
| V4 | I 項 | 如果要調 I：每次加一到兩成〔作者經驗（Copter 小機），未經驗證〕，加到 log 出現 I 項振盪再退回；各軸分開調（[V3-33](./video_notes.md#v3-33)：[9laDDE3tv-g&t=1405s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1405s)） | Step 10：I 跟著 P、設成相等，不單獨調 | 照官方方法；單獨調 I 只能當 SITL 實驗 |
| V5 | 激勵方式 | 三軸各做急促擺動：快速推桿、再迅速回中，回中時**握住**搖桿、不要放手讓彈簧回中——否則搖桿自晃會帶著機體晃，被誤判成 P 太大（[V3-16](./video_notes.md#v3-16)：[9laDDE3tv-g&t=737s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s)） | Step 10 用小 twitch；Step 11 的評估測試是**放手**讓搖桿彈回中位、看過衝 | 兩種輸入目的不同，分開飛、分開判讀 |
| V6 | yaw 誤差濾波 | 可能要減少 yaw 誤差濾波讓 yaw 快一點（沒給數值）（[V3-36](./video_notes.md#v3-36)：[9laDDE3tv-g&t=1488s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)） | Step 3：非向量偏航的 QuadPlane 給定 `Q_A_RAT_YAW_FLTE` 的值〔官方原文：起點，不是本專案建議值〕，只有向量偏航才不同 | 不跟著影片減濾波；官方值只當起點參考，實際值以板上全表備份為基準；減濾波只能當 SITL 實驗 |
| V7 | 垂直加速度（throttle）控制器 | 流程和 rate 控制器相同：先調 P:D 平衡（[V4-10](./video_notes.md#v4-10)：[PTUjHXT0M4Q&t=224s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s)；作者首飛振盪後的示範是降 P、加少量 D，數字不記，[V4-18](./video_notes.md#v4-18)：[&t=388s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=388s)），再把 P/I/D 等比放大（[V4-21](./video_notes.md#v4-21)：[&t=443s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=443s)）到 log 出現振盪或聽到抽動，三項一起退 10–20 %〔作者經驗（Copter 小機），未經驗證〕（[V4-22](./video_notes.md#v4-22)：[&t=478s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=478s)）；要最快修正長期誤差才單獨動 I（[V4-24](./video_notes.md#v4-24)：[&t=505s](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s)）（8 吋 Copter） | Step 7：依懸停值設 P、I（P:I 1:2〔官方原文：公式〕）；QHOVER 起伏時先減外兩層；Overview：「never be increased」；官方流程沒調 `Q_P_D_ACC_D` | **不在 HIL 或實機上找垂直振盪邊界**；方法參考官方 Step 7（官方公式不是本專案建議值；官方自身的衝突見 C4） |
| V8 | D 項的微分對象 | 作者的概念方塊圖裡 D 項對實際角速率（**量測值**）微分，不是對誤差；圖沒指明是哪一版韌體（[V3-05](./video_notes.md#v3-05)：[9laDDE3tv-g&t=244s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=244s)、[V3-06](./video_notes.md#v3-06)：[9laDDE3tv-g&t=271s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s)） | 參數頁說明：D 補償「期望與實際角速率差」的短期變化；874611a 的 `AC_PID` 是對濾後的**誤差**差分（`libraries/AC_PID/AC_PID.cpp:241-259`） | 判讀 874611a 的 Log 時用原始碼的定義：快速打桿時目標變化也會進 D |
| V9 | 傾角上限單位 | 作者版本的 `ANGLE_MAX` 以 centidegree 計（作者的設定值不記）（[V3-47](./video_notes.md#v3-47)：[9laDDE3tv-g&t=1893s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)） | 4.6.3 的 `Q_ANGLE_MAX` 是 centidegree；4.7.1、874611a 的 `Q_A_ANGLE_MAX` 是 degree（§0；874611a 的單位是〔韌體預設〕） | 依目標韌體版本；874611a 用度 |
| V10 | `LOIT_ACC_MAX` 的意義 | 作者前後兩種說法：02:36 說是修正位置誤差的最大加速度（[V5-06](./video_notes.md#v5-06)：[oG2sWS6ig0M&t=145s](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=145s)）；11:27 說是 loiter 加速到最高速的最大加速度（[V5-25](./video_notes.md#v5-25)：[oG2sWS6ig0M&t=686s](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s)） | 參數頁：`Q_LOIT_ACC_MAX_M` 是修正加速度上限；874611a 只把它設成修正加速度（`libraries/AC_WPNav/AC_Loiter.cpp:118`、`:141`） | 以官方與 874611a 為準 |
| V11 | 失效保護 | 啟用遙控失效保護，動作一律 RTL（作者的失效 PWM 門檻值不記）（ArduCopter）（[V1-32](./video_notes.md#v1-32)：[4pkSnBqA_m4&t=1619s](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1619s)） | QuadPlane 固定翼段依 `FS_LONG_ACTN`；VTOL 段預設立即 QLAND，改 QRTL／RTL 要設 `Q_OPTIONS` bit 5／20（[qp-parameters#setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#setup)） | Copter 的做法不能直接搬；本專案 `FS_*`／`THR_FAILSAFE` policy 拒寫，屬使用者決定（Q25） |
| V12 | `SPIN_MAX` | 作者把 `SPIN_MAX` 設到可設範圍的上限，理由是 DShot 在油門頂端沒有死區（作者的 DShot 機）（[V1-28](./video_notes.md#v1-28)：[4pkSnBqA_m4&t=1484s](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s)） | Step 2：業餘機用預設通常就可以；專業機依推力台資料決定線性範圍（考量的是推力曲線，不是協定） | 照官方方法；實際值由使用者經 change_proposal 決定 |
| V13 | notch 之後的飛行 | 設好轉速陷波（可能加 FFT）之後的收資料飛行：簡單懸停，或許再加些緩慢升降，不必激烈或快速飛行；目的是替第一輪調參收資料（[V2-28](./video_notes.md#v2-28)：[qiA7bCsXBFg&t=1001s](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1001s)） | Step 9：設 notch 用的基準資料是無桿量懸停 2 分鐘 | 基準資料照官方收；升降或油門掃描另外飛一段、標明、分開分析 |
| V14 | notch 之後調高低通 | 陷波調好後，回頭一小步一小步調高 `INS_GYRO_FILTER`，條件是濾後雜訊峰仍低於約 -50 dB——作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準（[V2-65](./video_notes.md#v2-65)：[qiA7bCsXBFg&t=2908s](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s)） | **官方沒有這一步**：Step 3 依槳徑給陀螺低通，之後沒說要再調；Step 10 只說 notch 好了 D 可以加大 | 官方沒涵蓋（§5.1）；要做只能當 SITL／實機實驗，而且只能用真機陀螺資料判斷 |
| V15 | 手調 vs 自動調 | 作者認為 ArduPilot 的幾種自動調參工具對小型業餘機通常能找到可用的增益，但對反應慢的大機常給出次佳結果、少數情況甚至危險（[V3-02](./video_notes.md#v3-02)：[9laDDE3tv-g&t=132s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s)）；他主張有系統的手調一定比自動調好（[V3-03](./video_notes.md#v3-03)：[9laDDE3tv-g&t=155s](https://www.youtube.com/watch?v=9laDDE3tv-g&t=155s)） | Step 10／12：先手調，再視需要 autotune，autotune 通常能改善；QUICKTUNE 是建議方法 | 照官方順序；兩邊都把手調放在前面 |
| V16 | D 與機體剛性（2026-11-03 補登；**Han_Fpv 的 QuadPlane 短片，不是 Rosser 系列**） | 大翼展、3D 列印、剛性不夠的機體，D 太高會高頻抖；作者說很多大型機 D 調成零，自己用他說的很小的 D（數值不記；是否低於韌體預設字幕判斷不了；機體、韌體不明，沒提 notch，沒有 log）（[V7-03](./video_notes.md#v7-03)：[sqXzf9jb9SQ&t=65s](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)） | Step 10：D 每次加大到振盪再退；notch 設好後 D 常可比預設大很多（頁面說 10 倍並不少見〔官方原文〕）；Step 9：振動可能來自機架或安裝座共振；Overview：濾波先最佳化，D 才調得到最好 | 照官方 Step 10 調 D。影片的現象只當 A 層（剛性、結構共振）與 B 層（notch）的線索：看到高頻抖先查結構峰與 notch，再談 D。【推論】兩邊可能都對——沒做 notch、結構共振沒處理時 D 只能壓低，處理好之後 D 才放得開【待驗證】 |

---

## 5. 官方沒有涵蓋的主題

### 5.1 本檔讀過的 5 頁都沒有寫（不能據這些頁推論官方作法）

- **yaw 的手調程序**：Step 10 只有 roll/pitch。Overview 的 yaw 只描述 P 過高或過低的症狀；Step 13 只給輸入整形；Step 12 只提 QAUTOTUNE 的 yaw 參考值。
- **`Q_A_ANGLE_BOOST`**：所有調參頁都沒提，只有參數說明（874611a 預設啟用，`AC_AttitudeControl.cpp:55-60`；〔韌體預設〕，不是建議值）。`Q_A_THR_G_BOOST`、`Q_A_THR_MIX_MIN/MAX` 也一樣（調參頁只在 Step 4 提到 `Q_A_THR_MIX_MAN`）。
- **`Q_A_INPUT_TC`**：Step 13 用的是 `Q_A_ANG_LIM_TC`；`Q_A_INPUT_TC` 只有參數說明。
- **`Q_P_D_ACC_D`、`Q_P_D_ACC_FF`／`D_FF`、各 `*_SMAX`、`*_FLTE`**：沒有調法（Overview 只把 D 和 P、I 並列）。
- **水平位置／速度控制器 `Q_P_NE_*`**：沒有調參步驟（Overview 只說 QLOITER 常常不用調）。
- **轉換的調參**：Transitions 頁只描述行為。`Q_ASSIST_SPEED`／`_ANGLE`／`_ALT`／`_DELAY`／`_OPTIONS`、`Q_TRANS_DECEL`、`Q_FWD_THR_GAIN`／`_PIT_LIM` 只有參數說明
  （例如 `Q_ASSIST_SPEED` 的說明給了相對最低飛行空速的設定原則，見 [parameters.html#q-assist-speed-quadplane-assistance-speed](https://ardupilot.org/plane/docs/parameters.html#q-assist-speed-quadplane-assistance-speed)）。
  任務列的 `ARSPD_FBW_MIN` 在這些版本已改名為 `AIRSPEED_MIN`。
- **固定翼段的調參**（`RLL_RATE_*`、`PTCH_RATE_*`、TECS）在 QuadPlane 上怎麼排進順序：本檔讀的頁沒寫（參數頁只有逐參數說明）。
- **量化判準**：官方只給兩個門檻：`RATE.YOut` 0.1（Step 8）、學到的懸停值約 0.3–0.6（Step 7）——都是〔官方原文〕的判讀門檻，不是本專案驗證過的通過判準。過衝量、追蹤誤差、振盪振幅、輸出裕度、`VIBE` 門檻都沒有數字；
  Overview 的振動前提指向〈Diagnosing problems using Logs〉，本檔沒讀。
- **Log 設定**：Process 只要求 Step 9 的 `INS_LOG_BAT_MASK`＝1。`LOG_BITMASK` 要開哪些位元、`PIQx` 的記錄率，調參頁都沒寫（參數頁只有 `LOG_BITMASK` 的一般說明）。
- **step response／PID Review 之類的分析工具**：官方 QuadPlane 頁完全沒提。
- **大型重機的特別處理**：只有 Step 3 的槳徑表（到 30 吋）、Step 13 依起飛重縮放 ACC_MAX、A22 的迴圈率說明；沒有慣量、結構模態、長週期振盪的專門指引。
- **風、陣風下的測試**：只有「低風」這個前提。
- **notch 之後再調高低通**（見 V14）。
- **HIL／SITL 調參**：完全沒提。模擬器頂多出現在 Step 4 第 8 點「先在模擬器練飛」。

### 5.2 沒有取得、沒有讀的官方內容（誠實列出）

- Process 頁的 5 張圖（expo 對槳徑圖、Step 3 三張圖、yaw 不對稱 log 圖）：**沒下載**，圖中數值沒讀。
- 連結出去的子頁都**沒讀**（例外：`quicktune.html` 2026-11-03 經 NotebookLM 文字層讀了指定段落，另讀了 Tips、Building a QuadPlane 兩頁的指定段落，見 §1.7）：`common-imu-notch-filtering.html`、`quicktune.html` 的其餘段落、`qautotune-mode.html`、`motor-thrust-scaling.html`、`tailsitter-tuning-guide.html#pitch-yaw-tuning`、
  `tilt-vectored-yaw-tuning.html`、`common-transmitter-tuning.html`、`common-lua-scripts.html`、GitHub `VTOL-quicktune.md`、`quadplane-tuning-landingpage.html`、
  `assisted_fixed_wing_flight.html`、`qloiter-mode.html`、`common-diagnosing-problems-using-logs.html`、`common-batt-watt-max.html`、
  `common-param-name-changes.html`（所以 §0 除了 Q_P 群組，其餘改名對應是依名字與單位推論的）、`guide-tailsitter.html`。
- Overview 內嵌的兩支 YouTube 影片（`l03SioQ9ySg`、`sDd4VOpOnnA`）：**沒看**，內容無法取得。
- 參數頁的 V4.7.2 stable／beta 頁沒看；latest master 的預設值沒查（參數頁本來就沒有 Default 欄）。
- 4.7.1 韌體原始碼沒有通讀：4.7.1 那一欄除了「飛手偏航速率」一列（核對了 SRC-GH-471 `ArduPlane/quadplane.cpp` 的註解與轉換表），都來自 V4.7.1 參數頁。
- rst 的 commit 歷史每頁只取了最新 3 筆。

### 5.3 本專案對官方建議的限制（不是官方內容）

- HIL 板：不寫 `ARMING_RUDDER`、`FLTMODE*`，維持 `AHRS_EKF_TYPE 10`、`Q_MAV_TYPE 20`，也不用模擬專用增益壓振盪（CLAUDE#15）。
- 任何寫入都要先做全表備份、事後讀回（CLAUDE#4、#14）；開埠要當次同意（CLAUDE#1）；Hero 重開機要先同意（CLAUDE#5，`INS_LOG_BAT_*`、`SCHED_LOOP_RATE`、`INS_HNTCH_HMNCS` 這類參數改了都要重開機）。
- Q15／Q25 未決前，policy 拒寫 `BRD_OPTIONS`、`THR_FAILSAFE`／`FS_*`；`Q_TRANS_FAIL` 採不採用待確認（Q26）。
- SITL 先、HIL 後，SITL 通過不代表 HIL 可以免問（CLAUDE#12）。顧問不提供 PID 初值，也不產生可匯入的修改檔，除非版本、資料、機械狀態都已確認（`docs/pid_advisor.md` §2.4）。
  知識庫不提出「本專案建議值」：本檔記的官方數字是〔官方原文〕、874611a 數字是〔韌體預設〕；任何要寫入的值，只能在有實機 Log 之後經 change_proposal 由使用者批准。
