# 來源登錄（source registry）：QuadPlane PID 調參顧問知識庫

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

| 項目 | 內容 |
|---|---|
| 用途 | 登錄知識庫用到的每一個來源：是什麼、在哪裡、怎麼取得、取得到什麼程度、對應哪個韌體版本。其他知識檔用本檔的**來源 ID** 引用；審查者可以從這裡回頭追原始出處。本檔只登錄來源與取得狀態，**不含任何 PID 數值建議或初值**。 |
| 資料來源 | 6 支 YouTube 影片（Chris Rosser，ArduCopter 調參系列）、ArduPilot 官方 Plane 文件 5 頁（另含 2 個版本化參數頁）、ArduPilot 原始碼（874611a 唯讀樹＋GitHub 上 4.6.3／4.7.1／85d417ee 的指定檔）、本專案與 aeroplan-studio 的既有紀錄（唯讀）。**2026-11-03 補登**：1 支 QuadPlane 短片（VID-7，Han_Fpv，不屬 Rosser 系列）與 3 頁官方文件的指定段落（DOC-QT、DOC-TIPS、DOC-BQ），都經由 NotebookLM 第九輪（[`nlm/PID_ADVISOR_NLM_zh.md`](nlm/PID_ADVISOR_NLM_zh.md)）找到，見 §1.1、§1.2。 |
| 擷取／查閱日 | **2026-10-26**（字幕擷取、第二輪字幕核對、官方網頁抓取、原始碼核對都在這一天；官方頁面的 HTTP 抓取時間約 10:11 GMT）。補登的 VID-7、DOC-QT／TIPS／BQ：NotebookLM 文字層 2026-10-27 第一次記錄雜湊、**2026-11-03** 重抓核對並讀入。 |
| 版本範圍 | 參數名、單位、預設值以 **ArduPlane V4.8.0-dev 874611aa** 為準（`ArduPlane/version.h:9`）。原廠參數檔是 4.6.3、Pioneer 的 Cube Orange+ 出廠是 4.7.1，官方網頁是 latest（master），三者都和 874611a 有差異，見 §0.2。 |
| 狀態 | 來源本身都已取得（例外與部分取得見 §1 的「取得程度」與「存取狀態」欄）。**沒有任何內容經過 SITL 或實機飛行驗證**。影片內容只來自英文自動字幕（ASR，未校正），沒有看畫面；第二輪（2026-10-26）已在瀏覽器頁內對原始 ASR 字幕逐條核對（261 條：通過 146、修正 115、剔除 0；字幕未存檔），但畫面上的數值與 ASR 聽錯的參數名仍無法核對（§4 U-3、U-8）；官方網頁是 latest 版，不是 874611a 同版文件；874611a 的行為只讀原始碼、沒有在板上或 SITL 讀回。影片主張中官方未涵蓋、與官方衝突、或含待驗證假說的 147 條列在 §3.1–§3.6（2026-11-03 補登的 VID-7 另有 2 條，列在 §3.8）；官方文件與原始碼推論的未驗證主張另列 §3.7。兩型機是「一般 4+1 QuadPlane（非尾坐、非傾轉）」是**工作假設，待使用者確認**。 |
| 著作權處理 | VID-1–6 的字幕全文**沒有**存進任何檔案，也沒有進 repo（兩輪都一樣）。VID-7 的整份 ASR 曾經在第九輪 NotebookLM 原始紀錄 `nlm/pid_advisor_round9/raw/P5.json` 裡，2026-11-03 已遮蔽，推送前也改寫了本地 commit，遮蔽前的版本不在任何分支的歷史裡，見 §1.5；知識庫用的是整理者的繁中轉述＋時間戳（`video_notes.md` 第二輪「字幕核對」欄為了標出核對位置，引用少於 10 個英文字的短語）。本檔不逐字引用影片。ArduPilot 官方文件授權 CC BY-SA 3.0（頁尾標示 © 2024 ArduPilot Dev Team），本檔對官方內容只做轉述並註明頁面。 |
| 編寫方式 | 依同日研究代理的擷取紀錄與核對筆記整理；原始碼研究資料已搬進 repo 的 `pid_advisor/knowledge/data/`（§1.3 SRC-DATA），其餘中間產物不保留（§1.5）。§1.1、§3 的時間戳與措辭已於 2026-10-26 依 `video_notes.md` 第二輪字幕核對的現況同步。本檔引用的 874611a 行號，凡寫在本檔正文（§0–§2、§5）者，寫作時都在唯讀樹抽查過；§3.1–§3.6 表內的行號取自 `video_notes.md` 的條目（原出自研究筆記），其中多數也抽查過，未抽查的照原樣轉錄；§3.7 與 V2-12、V3-48 列的行號寫入前都抽查過。全程唯讀：沒開序列埠、沒起 SITL、沒寫 aeroplan-studio、沒在 874611a 樹執行任何會改動的指令。 |

相關知識檔：影片條目的完整內容（作者原意、適用條件、可移植與不可移植部分、官方交叉驗證、驗證方式、第二輪字幕核對結果）在同目錄 [`video_notes.md`](video_notes.md)，條目 ID 與本檔 §3 相同；原始碼研究資料在 [`data/`](data/README.md)（§1.3 SRC-DATA）。

---

## 0. 讀這份之前

### 0.1 標記與引用格式

- **證據等級**（同 `video_notes.md` §0）：作者明確說明／官方明確要求／一般控制原理／本專案工程建議／待驗證假說（代理推論或還沒實測）。
- **官方對照狀態**：一致（官方明確支持同樣做法）／部分（官方只涵蓋一部分，或條件不同）／未涵蓋（官方 QuadPlane 文件與參數說明都沒提）／衝突（官方要求不同；兩邊適用條件不同，不可混用）。
- **引用格式**：影片寫成 `https://www.youtube.com/watch?v=<id>&t=<秒>s`；官方寫成 `URL#anchor`；原始碼寫成 `<相對路徑>:<行>`，路徑相對於 SRC-874 樹（§1.3）。
- **時間戳精度**：第一輪擷取時字幕在頁內整理成約 10 秒一行。第二輪（2026-10-26）以原始 ASR 字幕段落的開始時間逐條核對：起點或終點和字幕差超過 15 秒的已更正，15 秒以內的不改，所以時間戳和字幕最多可能差 15 秒；各條字幕的實際起訖寫在 `video_notes.md` 該條「字幕核對」欄。
- **數字政策**（2026-10-26 起，知識庫各檔一致；`video_notes.md` §0 有同一份全文）：
  - **官方文件**的數值、範圍、公式（例如 FLTD＝`INS_GYRO_FILTER`/2、`Q_P_D_ACC_I`＝0.2×`Q_M_THST_HOVER`、依槳徑的 `INS_GYRO_FILTER` 起點）可以記錄，一律標「官方文件原文（頁面＋wiki commit）」：這是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體。本檔表格裡簡寫成〔官方原文〕，頁面與 wiki commit 見 §1.2（全參數表沒有 wiki commit，以 2026-10-26 的 latest 頁為準）。
  - **影片作者**設定的 PID／濾波／限制數值（例如他 8 吋機的 P、D 值）**不記數字**，只記方法與比例關係的做法。作者的步進或退回幅度（例如每次 ×1.1）算方法，可以記，但標作者經驗（Copter 小機），未經驗證。作者用來判讀的經驗門檻（例如 -50 dB、CompassMot 30 %／60 %）可以記，但標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」。
  - **874611a 原始碼**的預設值、範圍、單位可以記（附檔名:行號），標「韌體預設，不是建議值」；本檔表格裡簡寫成〔韌體預設〕。repo 的 SITL 疊層、board 層、HIL 內嵌預設檔裡的值是本專案現況的描述，也不是建議值。
  - 知識庫任何地方都**不提出「本專案建議值」**；那只能在有實機 Log 之後、經 change_proposal 由使用者批准。

### 0.2 版本範圍與差異

| 版本 | 在本專案的角色 | 識別 | 日期 |
|---|---|---|---|
| ArduPlane 4.6.3 | 原廠參數檔（PRJ-VENDOR-P／H）所屬版本 | tag `Plane-4.6.3` → `3fc7011a` | 2025-11-03 |
| ArduPlane 4.7.1 | Pioneer 那顆 Cube Orange+ 出廠韌體 | tag `Plane-4.7.1` → `dbe79216` | 2026-08-31 |
| **ArduPlane V4.8.0-dev 874611aa** | 本專案 HIL 板（SimOnHW 韌體 C8／O1）與 SITL A8 的韌體 | 分支 `airframe_base` → `874611aa3ba3bef4ac36170057b7f9a741f0a292`；上游基底 `85d417ee`（2026-04-06 master）＋AeroPlan 機體 preset 補丁 | 基底 2026-04-06 |
| 官方 wiki 與全參數表 | 方法與參數說明的主要依據 | latest＝V4.8.0-dev（master，2026-10 建置），**不是** 874611a 的同一份程式碼 | 2026-10-26 查閱 |
| 影片 | 方法經驗（ArduCopter） | 影片沒有明說韌體版本；Part 1 作者下載的是 Copter「latest」（[09:23](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=563s)；影片 2025-02-21 發布，作者沒說錄影日期），實際版本未驗證 | 2025-02～06 發布 |
| 影片 VID-7 | 待驗證線索（ArduPlane QuadPlane，2026-11-03 補登） | 標題寫 ArduPilot；ASR 那句（[00:13](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=13s)）聽不出版本，實際版本未知 | 2026-04-15 發布 |

差異重點（完整對照表另見本目錄的 `parameter_version_map.md`；依據是 [`data/renames.md`](data/renames.md)／`data/renames.json`，原為研究中間產物、已搬進 repo，見 §1.3 SRC-DATA）：

1. **時間順序**：874611a 的上游基底是 2026-04 的 master，4.7.1 是 2026-08 的穩定版，所以 **4.7.1 的程式碼比 874611a 新**。Pioneer 板從 4.7.1 刷成 874611a，在程式碼上是退回較舊的開發版。
2. **4.6.3 → 4.7.x／874611a 有一大批 Q_ 參數改名，單位多半 cm → m、cdeg → deg**：`Q_ANGLE_MAX` → `Q_A_ANGLE_MAX`（`libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:157-164` 單位 deg）、`Q_P_ACCZ_*` → `Q_P_D_ACC_*`（P／I／D 以 ×0.1 轉換，`libraries/AC_AttitudeControl/AC_PosControl.cpp:1879-1891`）、`Q_P_VELXY_*`／`Q_P_VELZ_*`、`Q_LOIT_*`、`Q_WP_*`、`Q_A_ACCEL_*_MAX`、`Q_A_SLEW_YAW`。
3. **韌體只在開機時把 EEPROM 裡的舊值轉成新名**。用名稱寫入不轉換：874611a 收到舊名的 `PARAM_SET` 回 `MAV_PARAM_ERROR_DOES_NOT_EXIST`（`libraries/GCS_MAVLink/GCS_Param.cpp:279-282`）；內嵌預設區裡不認識的名字直接跳過，只有除錯版才印訊息（`libraries/AP_Param/AP_Param.cpp:2563-2579`）。所以 4.6.3 的 .param 不能直接載入 874611a，也不能只改名、數字照抄。
4. **4.7.1 → 874611a 幾乎沒有參數差異**，唯一的名稱差異是 jerk：4.7.1 與 latest 官方文件叫 `Q_P_NE_JERK`／`Q_P_D_JERK`，874611a 叫 `Q_P_JERK_NE`／`Q_P_JERK_D`（`libraries/AC_AttitudeControl/AC_PosControl.cpp:136`、`:145`；A8 清單有後者、沒有前者）。
5. **名稱沒變、預設值變了**：`Q_A_INPUT_TC` 的 Plane 預設在 4.7 起變小（`data/renames.md` §7：4.6.3 `AC_AttitudeControl.cpp:10` → 4.7.1／874611a `:11`）；板上沒存過這個參數的話，換韌體後實際值會悄悄改變。
6. **4.7.1 與 874611a 的非參數行為差異**（`data/renames.md` §9，未逐行重核）：升力馬達 spool-up 流程、`AC_Loiter` 的煞停計時、`quadplane.cpp` 設 TECS 最小油門的條件不同。
7. **874611a 專屬的事實，會影響影片方法能不能在本專案驗證**：
   - QAUTOTUNE 只在 SITL 編譯（`ArduPlane/qautotune.h:11`），HIL 板沒有這個模式。
   - `AP_SIM_INS_ENABLED` 成立時只加 SITL 的 IMU 後端就返回（`libraries/AP_InertialSensor/AP_InertialSensor.cpp:1211-1216`）；`data/S1.md` §0 第 6 點從 build 產物（SimOnHW 的 `hw.dat` 有 `env SIM_ENABLED 1`）確認 SimOnHW 映像啟用了它。所以 HIL 板的陀螺雜訊與振動是模擬的，影片的濾波方法在 HIL 板上無法用真實雜訊驗證。
   - 874611a 沒有 `INS_HNTCH_ESCMSK`（latest 官方參數頁有）：`libraries/Filter/HarmonicNotchFilter.cpp:74-144` 用 `AP_GROUPINFO` 定義的子參數只有 FREQ、BW、ATT、HMNCS、REF、MODE、OPTS、FM_RAT（另有 ENABLE），沒有 ESCMSK。所以無法用參數把前推 ESC 排除在陷波平均之外。

---

## 1. 來源總表

各表欄位：「存取狀態」寫取得的細節與沒取得的部分；「取得程度」只寫讀到哪個層級——**全文**（整份讀過）、**指定段落**／**指定檔**（只讀列出的章節或檔案）、**摘要**（只讀別人的整理）、**只有 metadata**（只有標題、日期、大小等）。「全文已存；只整理…」表示整份檔案在手，但研究只整理了列出的部分。

### 1.1 影片（VID-1–6：YouTube 頻道 Chris Rosser，ArduCopter；VID-7：Han_Fpv，QuadPlane，2026-11-03 補登）

VID-7 的取得方式不同，寫在該列「取得方式」欄；下面這段只講 VID-1–6。

六支的共同取得方式：在 Claude 內建瀏覽器開影片頁（靜音），攔截播放器自己（帶它自己的 token）載入英文字幕時發出的 timedtext json3 回應，在頁內讀取。沒有偽造 token、沒有登入、沒有繞過驗證。六支都**只有英文自動字幕（ASR）**，沒有人工字幕。分兩輪：**第一輪**（擷取）在頁內整理成約 10 秒一行後讀入，由擷取代理寫成繁中轉述筆記，條目依這些筆記寫成（筆記在 session 暫存目錄，不隨 repo 保留、不當出處）；**第二輪**（2026-10-26，核對）重新在頁內攔截原始 ASR 字幕，對 261 條條目逐條比對時間戳與內容（結果見 §4 U-4 與 `video_notes.md` 各條「字幕核對」欄），核完清掉頁內暫存、關閉分頁。兩輪的字幕全文都依著作權規則**沒有存檔**；知識條目是轉述＋時間戳。

| 來源 ID | URL／路徑 | 類型 | 存取狀態 | 取得程度 | 取得方式 | 日期（發布日／最後修改／查閱日） | 版本 | 備註 |
|---|---|---|---|---|---|---|---|---|
| VID-1 | https://www.youtube.com/watch?v=4pkSnBqA_m4 〈Part 1 - Hardware and Setup: Complete ArduPilot Tuning Guide (ArduCopter)〉 | 影片 | **字幕：已取得全文並讀完；畫面：未取得**；逐字稿未存檔（著作權）。第二輪（2026-10-26）已在瀏覽器頁內對原始 ASR 字幕逐條核對：通過 31／修正 15／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：json3 693,517 B → 159 行、36,063 字元（ASR 未校正）；第二輪核對：911 個事件，最後一筆 35:42 | 2025-02-21／YouTube 不提供／2026-10-26 | ArduCopter，影片未明說版本 | 35:46，38 章節。主題是新機接線、刷韌體、初始設定到第一次懸停，不是 PID 調參本身。第一輪轉述筆記 `4pkSnBqA_m4.notes.txt`（10,145 B）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-2 | https://www.youtube.com/watch?v=qiA7bCsXBFg 〈Part 2 - Gyro Filters〉 | 影片 | 同上。第二輪：通過 45／修正 22／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：52,089 字元、226 行；第一次攔截時播放器在播前置廣告、結果為空，等廣告播完重抓。第二輪核對：1310 段，最後一段 51:43 | 2025-03-07／YouTube 不提供／2026-10-26 | 同上 | 51:48，37 章節。第一輪轉述筆記 `qiA7bCsXBFg.notes.md`（約 17.7 KB）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-3 | https://www.youtube.com/watch?v=9laDDE3tv-g 〈Part 3 - PIDs〉 | 影片 | 同上。第二輪：通過 33／修正 16／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：json3 662,180 B → 151 行、34,815 字元；第一次攔到前置廣告的字幕（另一支影片），略過廣告後重抓。第二輪核對：870 段，最後一段 34:04 | 2025-03-18／YouTube 不提供／2026-10-26 | 同上 | 34:09，33 章節。第一輪轉述筆記 `9laDDE3tv-g.notes.md`（16.9 KB）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-4 | https://www.youtube.com/watch?v=PTUjHXT0M4Q 〈Part 4 - Throttle Controller〉 | 影片 | 同上。第二輪：通過 8／修正 27／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：json3 296,504 字元 → 64 行、15,854 字元（最後一個字幕事件 857.26 s，涵蓋到片尾）；第一次攔到插播廣告 `DtN9ltCBuHQ` 的字幕，略過後確認 URL 的 `v` 參數再重抓。第二輪核對：405 段，最後一段 14:17 | 2025-04-07／YouTube 不提供／2026-10-26 | 同上 | 14:21，21 章節。第一輪轉述摘要 `PTUjHXT0M4Q.digest.txt`（7,734 B，約 25 段）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-5 | https://www.youtube.com/watch?v=oG2sWS6ig0M 〈Part 5 - Autonomous Navigation〉 | 影片 | 同上。第二輪：通過 21／修正 27／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：json3 493,351 B → 113 行、27,091 字元；第一次攔到前置廣告 `P1DYo16X6aw` 的字幕，略過後重抓。第二輪核對：682 段，最後一段 25:13 | 2025-04-25／YouTube 不提供／2026-10-26 | 同上 | 25:17，21 章節。作者的設定數值依數字政策不記；可記的只有做法與步長，例如多數情況不加煞車延遲、增益每步 ×1.1～1.2（作者經驗步長，Copter 小機，未經驗證）；參數名經 ASR 嚴重走樣。第一輪轉述筆記 `oG2sWS6ig0M.notes.md`（16,860 B）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-6 | https://www.youtube.com/watch?v=nIgLfvyRhKk 〈Ardupilot tuning course for Multicopters (ArduCopter)〉 | 影片 | 同上。第二輪：通過 8／修正 8／剔除 0 | 字幕全文（ASR）；畫面無 | 英文 ASR 自動字幕，在瀏覽器頁內攔截播放器自己載入的 timedtext 讀取；字幕全文依著作權規則未存檔；知識條目是轉述＋時間戳。第一輪擷取：439 個字幕事件 → 45 行、10,899 字元；開頁有兩段廣告，第一次攔到廣告 `uAUiMTxqARg` 的字幕，已丟棄。第二輪核對：275 個事件，最後一個 09:53 | 2025-06-17／YouTube 不提供／2026-10-26 | 同上 | 9:58，17 章節。付費課程的宣傳與課綱，沒有參數值、步驟細節或 Log 判讀示範。第一輪轉述摘要 `nIgLfvyRhKk.txt`（3,964 B，21 段）（在 session 暫存目錄，不隨 repo 保留、不當出處） |
| VID-7 | https://www.youtube.com/watch?v=sqXzf9jb9SQ 〈Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot) \| Step-by-Step Setup for Stable Flight〉，頻道 Han_Fpv（`@Han_Fpv-UAV`）；**不屬 Rosser 系列，2026-11-03 補登** | 影片 | **字幕：已取得全文並讀完；畫面：只抽看 01:02 一格**（中文介面的地面站調參頁，數值讀不出來）；這次抓的逐字稿未存檔（著作權）；第九輪原始紀錄 `nlm/pid_advisor_round9/raw/P5.json` 裡原本存有整份 ASR 文字層，2026-11-03 已遮蔽（§1.5）。條目 5 條（`video_notes.md` §10，V7-01–V7-05），直接對原始 ASR 寫成，沒有轉述筆記、沒有兩輪核對 | 字幕全文（ASR）；畫面一格 | (1) 使用者 NotebookLM 筆記本「VTOL群飛編隊規劃」的 youtube 型來源 `b760692d-e7e0-444f-9990-02144fbaed7f`：用 `nlm source content`（nlm CLI 0.11.7）唯讀抓文字層，2,362 字元、sha256 `84760b37…`，和第九輪（2026-10-27）記在 [`nlm/pid_advisor_round9/text_layers.json`](nlm/pid_advisor_round9/text_layers.json) 的逐位元相同；沒加刪來源、沒改筆記本。(2) 在 Claude 內建瀏覽器開影片頁（靜音），讀頁面 metadata 與「轉錄稿」面板（70 段，最後一段 02:15）取時間戳；頁內直接抓 timedtext 回應是空的（需要播放器自己的 token），沒有繞過。這次抓的字幕全文只在頁內與 session scratchpad 讀，核完刪除 | 2026-04-15（YouTube metadata，美西時間；台灣時間 04-16）／YouTube 不提供／2026-11-03 | 標題寫 ArduPilot；韌體版本、機體（ASR "J1 Long Cobra"，約 2 m 長、3D 列印）、重量、槳徑都不明；飛控只聽得出「743」 | 2:17（播放器顯示；metadata `lengthSeconds` 136），沒有章節。只有英文 ASR，畫面另有燒錄的簡體中文＋英文字幕；ASR 用語像中文口述的直譯（"hammering fix"、"passing machine"），品質差。說明欄列了 yaw、轉換調參，片中都沒有。**對 D 的說法（V7-03）只當 A 層（剛性、結構共振）與 B 層（notch）的待驗證線索**，其餘條目只當旁證、不改 TP 流程；不記作者的 P、D 數值（§0.1 數字政策）；和官方 TP Step 10 對 D 的說法方向相反（§3.8 V7-03） |

### 1.2 官方文件（ArduPilot Wiki，CC BY-SA 3.0）

五頁的共同取得方式：`curl` 抓 HTML（HTTP 200），另從 GitHub 抓 wiki 原始 rst 與該檔的 commits（GitHub API），HTML 用只靠標準庫 `html.parser` 的自寫轉換器轉成文字，再和 rst 逐段比對。**HTTP `Last-Modified` 是網站整批重建的時間，不是內容修改時間**；內容版本以 rst 最新 commit 為準。五頁都**沒有**寫「適用韌體版本」。表末的 DOC-QT、DOC-TIPS、DOC-BQ（2026-11-03 補登）不是這樣取得的：只有 NotebookLM 的文字層、沒有 HTML／rst 與 wiki commit，取得程度只到指定段落，見各列。

| 來源 ID | URL／路徑 | 類型 | 存取狀態 | 取得程度 | 取得方式 | 日期（發布日／最後修改／查閱日） | 版本 | 備註 |
|---|---|---|---|---|---|---|---|---|
| DOC-OV | https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html 〈QuadPlane VTOL Tuning Overview〉 | 官方文件 | **已取得全文**；頁內嵌的兩支 YouTube 影片（`l03SioQ9ySg`、`sDd4VOpOnnA`）**沒看**，內容無法取得 | 全文（不含內嵌影片） | HTML（26,448 B，sha256 `4f3e1601…`）＋rst（sha256 `31d7ea20…`），逐詞一致；頁尾授權行在 articleBody 外，從 HTML 原檔讀 | 頁面無發布日／rst 最新 commit `f17043f60f`（author 2026-01-02、committer 2026-03-07，「4.7:31513/NEU_to_NED」）；HTTP Last-Modified 2026-10-25 19:18:10 GMT／2026-10-26 10:11:20 UTC | 頁面未寫；commit 前綴「4.7:」⇒ 推定為 4.7 以後的命名（推論） | 概觀頁，不是逐步流程。改名沒做完：`Q_P_POSZ_P` 是舊名（874611a 為 `Q_P_D_POS_P`）、`Q_YAW_RATE_MAX` 在 874611a 已不存在（改為 `Q_PLT_Y_RATE`），兩者都以 A8 清單確認；垂直加速度增益的數值尺度與 874611a 預設差一個數量級（研究代理判讀，未拿 4.6.3／4.7.1 核對） |
| DOC-TP | https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html 〈Tuning Process Instructions〉 | 官方文件 | **已取得全文**；頁上 5 張圖（推力 expo 對槳徑圖、Step 3 三張圖、yaw 不對稱 log 圖）**沒下載**，圖中數值未讀；連出的子頁沒讀 | 全文（不含 5 張圖、子頁） | HTML（sha256 `6756d14f…`）＋rst（28,890 B，sha256 `6aaf7f76…`），逐段一致；36 則英文短引用腳本逐字比對過 | 頁面無發布日／rst 最新 commit `00305d7f49`（author 2026-09-10、commit 2026-09-11，修正過時的 jerk 參數名，訊息稱 PR 33843 也在 4.7 分支）；HTTP Last-Modified 2026-10-25 19:18:11 GMT／2026-10-26 10:11:16 GMT | 頁面只有兩句帶版本：[Step 7](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) 的 note（4.6 以前叫 `Q_P_ACCZ_*`、數值大 10 倍）與 [Step 12](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning) 的 note（4.6 起 Quick VTOL Tune 整合進韌體）；其餘參數名是 4.7 以後的命名 | 頁上的 `Q_P_NE_JERK`／`Q_P_D_JERK` 在 874611a 叫 `Q_P_JERK_NE`／`Q_P_JERK_D`；`Q_P_ACCZ_*` 是舊名；其他參數名都在 A8 清單。Step 3 與 Step 13 的 `Q_A_RAT_YAW_P` 公式寫法不一致，查證前不要用 |
| DOC-QP | https://ardupilot.org/plane/docs/quadplane-parameters.html 〈QuadPlane Parameter setup〉 | 官方文件 | **已取得全文**；導覽列的 First Flight and VTOL Tuning 入口頁沒抓 | 全文 | HTML（33,095 B，sha256 `ef55fcda…`）＋rst（12,577 B），逐段一致；24 則短引逐字比對過 | 頁面無發布日／rst 最新 commit `c2c2d03123`（author 2026-10-10、commit 2026-10-15，標記 Q_OPTIONS bit 9 不再使用）；HTTP Last-Modified 2026-10-25 19:18:10 GMT／2026-10-26 10:11:19 GMT | 頁面完全沒有版本說明 | 原始 rst 在 Attitude Limiting 段的 `ROLL_LIMIT_DEG` 交叉參照標記多了一個空格，線上頁直接顯示原始標記。**Q_OPTIONS bit 22 的說明與 874611a 不一致**：頁面說它縮放 FF、而不是依空速降低 VTOL 角度 P；874611a 降低角度 P 是無條件執行（`ArduPlane/quadplane.cpp:2706` 呼叫 `setup_rp_fw_angle_gains()`），bit 22 只是另外縮放 FF（`ArduPlane/Attitude.cpp:163-170`）。只讀原始碼，未在 SITL 驗證 |
| DOC-TR | https://ardupilot.org/plane/docs/quadplane-transitions.html 〈Transitions〉 | 官方文件 | **已取得全文**；連出的 Assisted Fixed-Wing Flight 頁沒讀 | 全文 | HTML（28,659 B，sha256 `8fa710be…`）＋rst（9,958 B，sha256 `77347808…`），逐段一致 | 頁面無發布日／rst 最新 commit `d5e84012e9`（author 2025-05-28、committer 2026-03-07，「4.7:TECS Thr slew rate on transitions」）；HTTP Last-Modified 2026-10-25 19:18:10 GMT／2026-10-26 10:11:27 GMT | 頁面未寫；用新名 `AIRSPEED_MIN`、`Q_A_ANGLE_MAX`、`PTCH_LIM_MAX_DEG`（都在 A8 清單；舊名 `ARSPD_FBW_MIN`、`Q_ANGLE_MAX` 不在） | 本頁沒有任何調參步驟。內容問題：兩則講 VTOL → 固定翼的 note／warning 放在固定翼 → VTOL 的章節下；tilt-rotor 與 non-tilt 的油門桿描述字面不一致（待核對）；`Q_BACKTRANS_MS` 的適用範圍與 874611a 的 DisplayName 不一致（待驗證）；874611a `ArduPlane/quadplane.cpp:1556` 的註解寫「non-tiltrotors」，但 `:1558` 的條件只對 tiltrotor 成立（本檔抽查屬實）；`BATT_WATT_MAX`、`Q_TILT_MAX` 不在 A8 清單（推論：父參數未啟用時被隱藏，未驗證） |
| DOC-PL | https://ardupilot.org/plane/docs/parameters.html 〈Complete Parameter List〉 | 官方文件 | **已取得全文**（6,360,142 B，sha256 `b3438f0a…5355a1`） | 全文已存；只整理指定群組（latest 384 筆） | `curl`；版本選單由 JS 載入，另抓 `_static/parameters-Plane.json`（60 個版本） | 頁面無發布日／頁面不標產生它的 ardupilot commit；HTTP Last-Modified 2026-10-25 19:07:27 GMT／2026-10-26 10:11:29 GMT | 頁首自述是 Plane latest V4.8.0 dev 的自動產生表，可能含尚未進 stable 的參數；和 874611a 差多少天無法判定 | **頁面沒有 Default 欄**，知識庫的預設值另取自 874611a 原始碼。文件疑點：`Q_P_D_ACC_PDMX`、`Q_P_D_ACC_D_FF` 的說明寫成「升級時乘 0.1」，但 874611a 的轉換表對這兩個是不縮放直接搬（`libraries/AC_AttitudeControl/AC_PosControl.cpp:1839-1840`）；`FFT_WINDOW_SIZE` 說明文字寫 32–512、Range 欄寫 32–1024；`TECS_HDEM_TCONST` 的 bit 在 V4.6.3 頁與 latest 頁寫法不同，程式實際判斷哪個 bit 沒追 |
| DOC-PL463 | https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.6.3.html | 官方文件 | 已取得全文（4,470,564 B，sha256 `bc81ae7a…99c7a9`） | 全文已存；只整理同群組 354 筆 | `curl`，連結取自版本選單資料 | —／HTTP Last-Modified 2026-10-25 19:17:12 GMT／2026-10-26 | Plane stable V4.6.3（4.6 系列最新 stable） | 用來比對原廠參數檔的舊名與說明 |
| DOC-PL471 | https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html | 官方文件 | 已取得全文（5,375,975 B，sha256 `1bd17e80…`） | 全文已存；只整理同群組 378 筆，只做命名比對 | 同上 | —／HTTP Last-Modified 2026-10-25 19:17:49 GMT／2026-10-26 | Plane stable V4.7.1 | 只做命名比對；V4.7.2 stable／beta 頁沒看 |
| DOC-QT | https://ardupilot.org/plane/docs/quicktune.html 〈VTOL QUICKTUNE〉（2026-11-03 補登） | 官方文件 | **文字層已取得**（NotebookLM 來源 `6853b8e6…`，12,621 字元，sha256 `99e207ce…`）；沒抓 HTML／rst、沒查 wiki commit | 指定段落：頁首 note（先做 TP Step 1–11、在 Step 12 用；可以先不做 notch 跑 QUICKTUNE，之後設濾波再重調）、預設會依 `INS_GYRO_FILTER` 調部分 PID 濾波、與 QAUTOTUNE 的比較、Advanced Configuration 的參數清單 | `nlm source content` 唯讀抓文字層；雜湊和第九輪（2026-10-27）`text_layers.json` 逐位元相同；原文只在 session scratchpad，核完刪除 | 頁面無發布日／wiki commit 未查／2026-11-03 | 頁面沒寫版本；開頭說 ArduPlane 提供、內文只稱 script，沒寫 Lua（DOC-TIPS 才稱 LUA 腳本）；DOC-TP Step 12 的 note 說 4.6 起已整合進韌體 | 頁首 note 的「手調」連結指向 **Copter** 的 Manual tuning of Roll and Pitch 頁（`copter/docs/ac_rollpitchtuning.html`），不是 Plane 頁。和 DOC-TP 的差異見 `official_docs_notes.md` §4.1 C16 |
| DOC-TIPS | https://ardupilot.org/plane/docs/quadplane-reliability.html 〈Tips for Improving QuadPlane Safe Operation〉（2026-11-03 補登） | 官方文件 | **文字層已取得**（NotebookLM 來源 `b6b92e57…`，11,437 字元，sha256 `5536586c…`）；沒抓 HTML／rst、沒查 wiki commit | 指定段落：首飛前照 TP、Step 10 改用 QuickTune、第一次固定翼飛行要校空速 | 同 DOC-QT | 頁面無發布日／wiki commit 未查／2026-11-03 | 頁面沒寫版本 | 「Step 10 用 QuickTune Lua 腳本比遙控器手調或 AUTOTUNE 好」和 DOC-TP Step 10「先手調」不同，見 `official_docs_notes.md` §4.1 C15 |
| DOC-BQ | https://ardupilot.org/plane/docs/quadplane-building.html 〈Building a QuadPlane〉（2026-11-03 補登） | 官方文件 | **文字層已取得**（NotebookLM 來源 `28df78d4…`，11,781 字元，sha256 `5371ae90…`） | 指定段落：只用到「多數 QuadPlane 的 yaw 權限不如小四軸」的 Tip | 同 DOC-QT | 頁面無發布日／wiki commit 未查／2026-11-03 | 頁面沒寫版本 | 第九輪 K31 的出處；2026-11-03 起規則檔 R15 引這頁（多數 QuadPlane 的 yaw 權限不如小四軸） |

### 1.3 原始碼

| 來源 ID | URL／路徑 | 類型 | 存取狀態 | 取得程度 | 取得方式 | 日期（發布日／最後修改／查閱日） | 版本 | 備註 |
|---|---|---|---|---|---|---|---|---|
| SRC-874 | `//wsl.localhost/Ubuntu-22.04/home/windows-wsl/ardupilot-airframe` | 原始碼 | 已取得（本機唯讀樹，讀需要的檔） | 指定檔（樹內其餘檔未讀） | 只用 Read／Grep 讀檔；研究代理另用唯讀的 `git log`、`git diff --stat`。沒有跑 waf、沒有 checkout | 基底 2026-04-06／—／2026-10-26 | `ArduPlane V4.8.0-dev`（`ArduPlane/version.h:9`），`airframe_base` = `874611aa3ba3bef4ac36170057b7f9a741f0a292` | `data/S1.md` §0 第 1 點：AeroPlan 補丁（22 檔）都在 SITL、HAL_SITL、SIMState、AP_Arming、`Tools/scripts/aeroplan`，沒有動到控制、濾波、位置控制等檔；`data/renames.md` §0：10 個關鍵檔與上游 `85d417ee` 逐位元相同（SRC-GH-85D）。主要讀過：`ArduPlane/{quadplane,Log,Attitude,mode_qloiter,mode_qhover,commands_logic}.cpp`、`qautotune.h`，`libraries/{AC_AttitudeControl,AC_PID,AC_WPNav,AP_InertialSensor,Filter,AP_GyroFFT,AP_Motors,AP_ESC_Telem,AP_Vehicle,AP_Param,AP_RPM,AP_BLHeli}`、`GCS_MAVLink/GCS_Param.cpp` |
| SRC-874-NAMES | `pid_advisor/data/param_names_A8_874611a.txt` | 原始碼（衍生清單，專案檔） | 已取得全文（1,550 行，sha256 `a2eaf35f…cffcb7`） | 全文 | 專案既有檔：A8 SITL 在 `Q_ENABLE=1` 下讀回的全表參數名（Pioneer／Hero 兩趟聯集，2026-09-25） | —／—／2026-10-26 | 874611a（SITL A8） | 被 `*_ENABLE`／`*_TYPE` 隱藏的子參數不在清單（例如 `INS_HNTCH_FREQ`、`SERVO_BLH_BDMASK` 都不在）⇒「不在清單」不等於「韌體沒有」。HIL 板 C8／O1 的實際參數集沒有讀板確認 |
| SRC-DATA | `pid_advisor/knowledge/data/`（說明見 [`data/README.md`](data/README.md)） | 原始碼研究資料（衍生，專案檔） | 已取得：repo 內檔案（2026-10-26 由研究代理產生，原在 session 暫存目錄，已搬進 repo） | 全文 | 研究代理讀 SRC-874（只用 Read／Grep）與 SRC-GH-463／471／85D 的 raw 檔後整理。`S1.json`／`S1.md`：姿態／rate 內迴圈、AC_PID、馬達 `Q_M_*`、陀螺濾波與 harmonic notch、batch sampler；`S2.json`／`S2.md`：位置控制 `Q_P_*`、Loiter、WP、轉換與 assist、`Q_OPTIONS`、固定翼 rate 控制器（陷阱 G 編號在 `S2.md` §3）；`S3.json`／`S3.md`：DataFlash 訊息欄位／單位／寫入條件、PID Flags、Plane 模式編號、`LOG_BITMASK`；`renames.json`／`renames.md`：4.6.3 → 4.7.1 → 874611a 的改名、單位與倍率（60 條，每條附檔名:行號）；`pmap_final.json`：機器可讀的參數／Log／模式對照（只放有原始碼依據的）；`raw_sha256.txt`：下載的舊版原始檔 sha256 前 16 碼 | 2026-10-26 產生／—／2026-10-26 | 874611a 唯讀樹（SRC-874，`airframe_base` = 874611aa…，上游基底 85d417ee）；GitHub tag `Plane-4.6.3`（3fc7011a）、`Plane-4.7.1`（dbe79216） | **不是一手來源**：是研究代理對原始碼的整理，每條附檔名:行號，要重驗請回 SRC-874 或對應 tag 的原始碼。檔內出現的 `…/scratchpad/…` 路徑是產生當天的暫存位置，已失效（`data/README.md`）。4.6.3／4.7.1 的原始檔本身沒進 repo。工具 `pid_advisor` 的精簡改名表 `pid_advisor/data/param_renames.json` 由 `pid_advisor/scripts/build_renames.py` 從 `renames.json` 產生 |
| SRC-GH-463 | https://github.com/ArduPilot/ardupilot/tree/Plane-4.6.3 （指定檔） | 原始碼 | **僅部分**：只下載 25 個指定檔（AC_PosControl、AC_AttitudeControl(_Multi／_TS)、AC_Loiter、AC_WPNav、AP_MotorsMulticopter、AP_Motors_Class、AC_PID 系列、AP_InertialSensor、HarmonicNotchFilter、quadplane、Parameters） | 指定檔（25 檔） | GitHub raw，依 tag 取檔；每檔 sha256 前 16 碼記在 [`data/raw_sha256.txt`](data/raw_sha256.txt)（4.6.3、4.7.1 各 25 檔、85d417ee 10 檔；下載的原始檔本身沒進 repo） | 2025-11-03／—／2026-10-26 | ArduPlane 4.6.3（`3fc7011a`） | 用於舊名、舊單位、舊預設的比對。`GCS_Param.cpp`、release notes 沒抓 |
| SRC-463-LOCAL | `C:\Users\joy46\Downloads\ardupilot`（使用者本機 clone） | 原始碼 | 已取得（本機唯讀樹，讀需要的檔） | 指定檔（樹內其餘檔未讀） | 只用 grep／sed 讀檔與 `git log -1`；沒有建置、沒有 checkout、沒有執行樹內任何腳本 | —／—／2026-11-13 | ArduPlane 4.6.3：HEAD `3fc7011a7d`「Plane: version to 4.6.3」＝Hero 實機 log 的 `VER` | PID 規劃 S0 用它逐項查證 4.6.3（`pid_advisor/firmware.py` 的 `PARTIAL_CHECKS`）：模式編號 `ArduPlane/mode.h:33-65`、PID 旗標 `libraries/AP_Logger/LogFile.cpp:481-518`、PIQx 寫入條件 `ArduPlane/Log.cpp:29-35`、RATE 寫入 `ArduPlane/quadplane.cpp:1795-1806` 與 `libraries/AC_AttitudeControl/AC_AttitudeControl_Logging.cpp:31-52`（`RATE.ADes`／`A` 在 4.6.3 是 cm/s²，與 874611a 不同）、rate PID 輸入 `libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:458`、QuickTune 支援的模式 `ArduPlane/mode.h:343、693、728`（GUIDED／QHOVER／QLOITER）。整個版本仍標「未查證」：知識庫其他引用 874611a 行號的條目沒有逐條對照到這棵樹 |
| SRC-463-NAMES | `pid_advisor/data/param_names_plane_4.6.3.txt` | Log 衍生清單（專案檔） | 已取得全文（1,264 個名稱） | 全文 | 從 Hero 2026-10-26 log 的 PARM 取出（與同目錄 `hero.param` 的名稱完全相同；檔頭記 .bin 的 sha256） | —／—／2026-11-13 | ArduPlane 4.6.3（3fc7011a，CubeOrangePlus） | **不是由原始碼建置**：只含這塊板子當時設定下存在的參數，被 `*_ENABLE`／`*_MONITOR` 關掉的參數群不在表內（例如 `BATT_MONITOR 0` 時其餘 `BATT_*`、`QWIK_ENABLE 0` 時其餘 `QWIK_*`）⇒「不在清單」不等於「韌體沒有」。`--firmware plane-4.6.3`（別名 `3fc7011`） |
| SRC-GH-471 | https://github.com/ArduPilot/ardupilot/tree/Plane-4.7.1 （指定檔） | 原始碼 | **僅部分**：同上 25 檔 | 指定檔（25 檔） | 同上 | 2026-08-31／—／2026-10-26 | ArduPlane 4.7.1（`dbe79216`） | 4.7.1 的 `GCS_Param.cpp`（舊名 `PARAM_SET` 會不會被拒收）沒有核對 |
| SRC-GH-85D | https://github.com/ArduPilot/ardupilot/tree/85d417ee （10 檔） | 原始碼 | **僅部分**：10 檔 | 指定檔（10 檔） | 同上 | 2026-04-06／—／2026-10-26 | 上游 master `85d417ee` | 只用來確認 874611a 的同名檔與上游逐位元相同（diff 0 行） |

### 1.4 專案紀錄（唯讀交叉參考）

| 來源 ID | URL／路徑 | 類型 | 存取狀態 | 取得程度 | 取得方式 | 日期（發布日／最後修改／查閱日） | 版本 | 備註 |
|---|---|---|---|---|---|---|---|---|
| PRJ-VENDOR-P | `C:/Users/joy46/Documents/Projects/aeroplan-studio/runs/artifacts/AIRFRAME_PARAMS/vendor/Pioneer_VTOL_V4.6.3.param` | 專案紀錄（原廠參數檔） | 已取得全文，但檔案本身**只是差異檔** | 全文（差異檔） | 唯讀讀檔 | —／—／2026-10-26 | 4.6.3 舊名 | 只列廠商改過的參數，不是全表；舊名照抄進 874611a 會被拒收或略過 |
| PRJ-VENDOR-H | `…/AIRFRAME_PARAMS/vendor/Hero_VTOL_V4.6.3.param` | 專案紀錄（原廠參數檔） | 同上 | 全文（差異檔） | 同上 | 同上 | 4.6.3 舊名 | 檔頭註記電池監控、空速、相機快門要使用者自行設定（PRJ-CAND 轉錄） |
| PRJ-AERO-MAP | `aeroplan-studio/runs/artifacts/AIRFRAME_PARAMS/analysis/` 的 `report_synth_zh.md`、`map_poscontrol/map_poscontrol.csv`、`verify_map_poscontrol/verify_poscontrol.csv`、`map_att_misc/mapping.csv`、`map_wpnav_loiter/*` | 專案紀錄（aeroplan 先前的改名分析） | 已取得（研究代理讀過列出的檔） | 指定檔（列出的檔；是否逐行讀完未記錄） | 唯讀讀檔 | —／—／2026-10-26 | 4.6.3 → 4.8（aeroplan 用 `~/ardupilot-sohw`＝85d417ee） | 交叉檢查結論一致，沒有發現與原始碼矛盾；aeroplan 沒有 4.7.1 這一欄，也沒有分析 PDMX、D_FF、自動轉換的四個條件 |
| PRJ-BASE | `vtol_hil/sitl/data/wsl_copy/parm/t6/a_sohw_vtol_defaults.parm` | 專案紀錄（SITL base 層） | 已取得全文（sha256 `bcb9d953…`） | 全文 | 讀檔 | —／—／2026-10-26 | 檔內是**舊名** | 對 A8 清單比對，`Q_P_ACCZ_*`、`Q_P_VELXY_*`、`Q_ANGLE_MAX`、`Q_A_SLEW_YAW`、`Q_LOIT_*` 舊名、`Q_WP_*` 舊名等都不存在，874611a 會靜默略過（[`data/renames.md`](data/renames.md) §10） |
| PRJ-BOARD-P | `vtol_hil/sitl/data/wsl_copy/parm/board/board_COM36_1E0033_pioneer.param` | 專案紀錄（SITL board 層） | 已取得全文（sha256 `70367476…`） | 全文 | 讀檔 | —／—／2026-10-26 | 新名 | Pioneer 的 board 層用新名覆蓋了 base 層被略過的那些值。**出處**：依檔頭第 1–3 行，內容由 Pioneer 原廠 4.6.3 參數檔（PRJ-VENDOR-P）換算成 4.8.0-dev 名稱與單位而來（另有少數補值行，例如 SERVO7／8_FUNCTION 補 4.6.3 預設 0），**不是任何板子的讀回**；檔名序號 1E0033 是 `vtol_hil/boards/catalog.py:64-65` 登記的備用 CubeBlack（SPARE_CUBEBLACK），不是 Pioneer 的 Cube Orange+（2D0031…），不代表來源板。其他條目引用這裡的值只能稱為「SITL 疊層值」，不能當成板上或實機的值 |
| PRJ-BOARD-H | `vtol_hil/sitl/data/wsl_copy/parm/board/board_COM38_37004A_hero.param` | 專案紀錄（SITL board 層） | 已取得全文（sha256 `d14d2d95…`） | 全文 | 讀檔 | —／—／2026-10-26 | 新名 | **沒有任何 `Q_P_*`** ⇒ Hero SITL 實際跑韌體預設，不是 base 層原本想寫的值（推論，沒有讀回 Hero SITL 的實際值）。**出處**：依檔頭第 1–3 行，內容同樣由 Hero 原廠 4.6.3 參數檔（PRJ-VENDOR-H）換算而來，不是板子的讀回（檔名序號 37004A 是 Hero A）；引用這裡的值同樣只能稱為「SITL 疊層值」 |
| PRJ-HANDOFF | `HANDOFF_zh.md` §3.1 | 專案紀錄 | 已取得 | 僅 §3.1（其餘章節與 §3.1 指到的備份檔未讀） | 讀檔 | —／—／2026-10-26 | — | §3.1 記載 Pioneer 這顆 Cube Orange+ 在原廠 4.7.1（`dbe79216`）下的完整參數備份位置（aeroplan `runs/artifacts/AIRFRAME_SIM_MODEL/s2/backup/2D0031000351333233343437_sys0/20260921T063305Z_fea63621d14bca18.parm`，1,254 項）；**這份備份本次研究沒有讀**，也不能代表實機現況 |
| PRJ-CAND | `pid_advisor/aircraft/pioneer.candidate.yaml`、`hero.candidate.yaml` | 專案紀錄（候選機體資料） | 已取得 | 全文（兩個 yaml） | 讀檔 | 2026-10-26 建立／—／2026-10-26 | — | 全部是專案既有紀錄的整理（出處含 aeroplan 的 `AIRFRAME_SIM_MODEL/airframe_specs_from_manuals.md` 與 PRJ-VENDOR），**未經使用者確認**；重量、馬達型號等有互相矛盾的紀錄 |

### 1.5 中間產物（不是來源）

原始碼研究的結構化結果（S1／S2／S3、renames、pmap_final、raw_sha256）已搬進 repo 的 `pid_advisor/knowledge/data/`，登錄為 §1.3 的 **SRC-DATA**；知識檔引用一律指那裡。其餘中間產物只在擷取當天的 session 暫存目錄，**不隨 repo 保留、不當出處**（例外：第九輪 NotebookLM 原始紀錄已在 repo，見表末）；先前寫在本檔的暫存目錄路徑（`…/scratchpad/pidadv/…`，含 `transcripts/`、`notes/`、`docs/`、`src/`、`ver/`）都已失效，不要再引用。

| 中間產物 | 內容 | 現況 |
|---|---|---|
| 各影片 metadata | 發布日、長度、章節、字幕軌、擷取方法 | 不保留；發布日、長度、章節數已轉錄在 §1.1 與 `video_notes.md` §1 |
| 各影片的第一輪繁中轉述筆記＋時間戳（**不是逐字稿**） | 第一輪條目的依據 | 不保留、不當出處；第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對（§4 U-4），條目以 `video_notes.md` 為準 |
| 影片條目 JSON（261 條）＋第一輪對抗式核對＋官方對照＋874611a 參數名核對 | §3 最初由此產生 | 不保留；內容已整理進 `video_notes.md`，§3 依 `video_notes.md` 的現況同步 |
| 官方頁面原檔、轉出文字、筆記（含 sha256 全長與 commit 紀錄） | §1.2 的 sha256 與 commit | 不保留；sha256 前綴與 wiki commit 已轉錄在 §1.2 與 `official_docs_notes.md` §1，引用一律用頁面網址＋章節錨點 |
| 874611a 原始碼研究 S1／S2／S3 | S1 姿態／角速度內迴路、馬達、陀螺濾波；S2 位置控制、Loiter、WP、轉換與固定翼；S3 DataFlash Log 結構與模式編號 | **已搬進 repo**：`data/S1.*`、`data/S2.*`、`data/S3.*`（SRC-DATA） |
| 改名與單位換算、參數對照、舊版原始檔 | 4.6.3／4.7.1 → 874611a 的改名與單位換算（60 條，附行號）、機器可讀對照、下載的舊版原始檔 | **已搬進 repo**：`data/renames.*`、`data/pmap_final.json`、`data/raw_sha256.txt`（SRC-DATA）；下載的 4.6.3／4.7.1／85d417ee 原始檔本身沒進 repo |
| 第九輪原始紀錄 `nlm/pid_advisor_round9/raw/P*.json`、`P*.verify.json`（**已在 repo**，2026-10-27 留下，隨移植 commit） | NotebookLM 回傳的 `answer` 與 `references`（含各來源的引文片段）、引文核對結果 | **已進 repo；VID-7 部分 2026-11-03 已遮蔽**（使用者同意）：`P5.json` 的 `references` 原本有 VID-7 整份 ASR 文字層（2,361 字元）、`answer` 有 4 則逐字字幕引文與作者設的 P、D 數值，`P5.verify.json` 的 quote_checks[17]–[20] 是長段字幕引文。現在都換成遮蔽標記；原文的 sha256 與字元數留在檔內 `redaction` 物件（`original_sha256`、`original_chars`），各則引文的字數與 sha256 在 `quote_words`、`quote_sha256`，要重驗請重抓 NotebookLM 文字層比對；引文核對的判定與統計沒動（是遮蔽前做的）。推送前（2026-11-03，使用者同意）也改寫了本地尚未推送的 commit，把這兩個檔換成遮蔽後的版本，遮蔽前的版本不在任何分支的歷史裡。其他來源的引文都沒有遮蔽：`P1.json`、`P6.json` 含 DOC-QT、DOC-TIPS 頁的大段文字，`P5.json` 含 DOC-BQ、DOC-TP 等官方頁（CC BY-SA）、GitHub 原始碼摘錄與一篇論文（Zhang et al. ICAS 2018）約 500 字元的摘錄 |
| NotebookLM 文字層（2026-11-03 補登用） | VID-7、DOC-QT、DOC-TIPS、DOC-BQ、DOC-TP 五個來源的 `nlm source content --json` 輸出 | 不保留：只在 session scratchpad，核對雜湊（和 `nlm/pid_advisor_round9/text_layers.json` 逐位元相同）與讀完指定段落後刪除；雜湊與字數轉錄在 §1.1、§1.2 |

---

## 2. 各來源的涵蓋範圍與限制

### 2.1 影片

共同限制：
- **適用範圍**：作者自己把這套免費系列限定在約 8 吋槳以下的業餘 ArduCopter，更大或商用的機體要看他的付費課程（[VID-1 01:57](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s)、[VID-2 00:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=52s)、[VID-3 26:36](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1596s)、[29:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1788s)、[VID-4 01:04](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s)、[VID-5 01:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s)）。Pioneer（22 吋）與 Hero（15 吋）都超出範圍，而且是 QuadPlane；影片只能當方法參考，官方 QuadPlane 流程（DOC-TP）才是主要依據。
- **只有 ASR 字幕**：參數名常被聽錯（例如把 ArduPilot 聽成別的字、`PSC_VELZ` 走樣），研究代理依 874611a 原始碼推回正式名稱，標在 `video_notes.md` 各條「ASR 註記」；推回的名稱都屬「代理對應」，不是作者原話。第二輪對原始 ASR 只能確認推定和 ASR 文字對得上，名字本身仍是推定（§4 U-8）。
- **沒看畫面**：Mission Planner 畫面、作者 log 圖、Filter Review／PID Review 截圖中的數值都沒取得。
- **說明欄**：每支都連到 Patreon PDF 指南與 AOS RC 付費課程（見 §4）；研究只取章節清單與連結，沒存宣傳文字。

各支重點：
- **VID-1**：調參相關段落只有幾段：DShot 與馬達端點（[23:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1415s)）、CompassMot 判讀（[30:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1805s)；874611a 的 Plane 不支援 CompassMot）、陀螺取樣設定（[31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s)）、批次取樣與 log 設定（[31:50](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1910s)、[33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s)、[33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1998s)）。接線與刷寫段落和本專案的 Cube 板流程不同，刷寫受 CLAUDE#1、#5 管制。
- **VID-2**：記錄設定（[01:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=106s)）、雙向 DShot 取轉速（[05:38](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=338s)）、Dynamic FFT（[13:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=792s)）、Filter Review（[17:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1032s)）、multi-source（[30:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1818s)）、靜態與油門陷波（[46:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2812s)）、最後調低通（[48:34](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2914s)）。⚠ 作者在 [10:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=612s) 建議用 Clear Logs 清 SD 卡，與 CLAUDE#3 衝突，知識庫不轉述成建議。影片沒談 4+1 的前推馬達要不要算進轉速遮罩；Hero 的 CubeBlack 是 F4 級，FFT 視窗與 CPU 餘裕要另查。
- **VID-3**：調參順序（[10:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=626s)）、加速度上限（[29:00](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1740s)）、最大傾角（[30:23](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1823s)、[31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)）。D_FF、PID 濾波器、大機的加速度上限算法作者明說放在付費課程（[25:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1553s)）。⚠ 傾角上限的單位：影片的 Copter 參數是 centidegree，874611a 的 `Q_A_ANGLE_MAX` 是 deg（§0.2 第 2 點）。⚠ 作者在 [08:59](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s) 把重力說成與垂直速度成正比的阻力，物理上不正確，引用時要小心。
- **VID-4**：垂直三層串級由內而外調（[05:40](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=340s) 看加速度 log、[09:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=590s) 速度層）。作者在 [12:02](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=722s) 把位置控制器口誤說成速度控制器。作者說的 Copter 訊息（CTUN）在 Plane 是固定翼的訊息，QuadPlane 的對應欄位要另外對照（[`data/S3.md`](data/S3.md)）。官方 QuadPlane 的垂直加速度迴路做法與作者的「等比往上放大」直接衝突（§3.4）。
- **VID-5**：Loiter（[01:30](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=90s)）、水平速度（[07:13](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=433s)）、航點導航（[17:30](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1050s)、[22:48](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1368s)）。作者的設定數值依數字政策不記；可記的只有做法與步長，例如多數情況不加煞車延遲、增益每步 ×1.1～1.2（作者經驗步長，Copter 小機，未經驗證）。Copter 的 `WPNAV_*`、`LOIT_*`、`PSC_*` 對應到 874611a 的 `Q_WP_*`、`Q_LOIT_*`、`Q_P_*` 時，名稱以 A8 清單確認存在，但對應關係與單位是研究代理的推論；`Q_WP_*` 在 QuadPlane 上的作用範圍和 Copter 不同（§3.5 V5-37）。
- **VID-6**：付費課程的宣傳與課綱（[04:46](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=286s) 起說明涵蓋範圍）。能用的只有課程的章節順序，且這個順序與官方 QuadPlane 流程不同（§3.6 V6-14）。
- **VID-7**（2026-11-03 補登；上面的「共同限制」講的是 Rosser 系列，不適用這支）：是 QuadPlane，不是 Copter，但只有 2 分多鐘，沒有 Log、頻譜、notch、yaw 或轉換。首飛前確認「回饋」（【推論】修正方向；[00:20](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=20s)）、聽聲音判斷高頻抖並調小 P（[00:42](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=42s)）、大翼展機剛性差時 D 太高會高頻抖、很多大機 D 調成零（[01:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)）、過衝再降 P（[01:28](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=88s)）、數值只能參考（[01:44](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=104s)）。⚠ D 的說法和官方 TP Step 10 方向相反（§3.8 V7-03），知識庫只把它當 A 層（剛性、結構共振）與 B 層（notch）的待驗證線索，不當 D 的調法。機體、韌體、槳徑、重量都不明；ASR 品質差，像中文口述的直譯。

### 2.2 官方文件

- **主要依據是 DOC-TP**（逐步流程）：準備（Step 1–4）→ 首飛與初步穩定（Step 5–6）→ QHOVER 與懸停學習（Step 7）→ 偏航偏置（Step 8）→ 陷波（Step 9）→ 手調 roll／pitch（Step 10）→ 評估、自動調參、input shaping（Step 11–13）。DOC-OV 是概觀，DOC-QP、DOC-TR 是設定與轉換說明，DOC-PL 是參數定義。
- **官方頁面是 latest（master）版**，參數名大多是 4.7 以後的命名；套到 874611a 時要先對 A8 清單，jerk 兩個名字不同（§0.2 第 4 點）。DOC-OV 還有沒改完的舊名。
- **頁面之間、頁面內部有不一致**：見 §1.2 各列「備註」。知識庫遇到這類地方，以 874611a 原始碼為準，並在 SITL 驗證後才當依據。
- **沒取得的部分**：頁上的圖、內嵌影片、連出的子頁（§5）。
- **2026-11-03 補登的 DOC-QT、DOC-TIPS、DOC-BQ** 只讀了指定段落（NotebookLM 文字層），沒有 HTML／rst 與 wiki commit。它們和 DOC-TP 有兩處說法不同（`official_docs_notes.md` §4.1 C15、C16）：DOC-TIPS 說 Step 10 用 QuickTune 比手調好；DOC-QT 說可以先不做 notch 跑 QUICKTUNE 取得初步調參、之後設濾波再重調。知識庫的主流程仍照 DOC-TP，這兩條記成官方的替代路徑。

### 2.3 原始碼與專案紀錄

- 874611a 的行為只讀原始碼得到，沒有在 HIL 板或 SITL 讀回；知識庫標「原始碼明確」的是程式碼直接可見的事實，標「推論」的是讀程式推得、沒有實測。
- 原廠參數檔只是 4.6.3 的差異檔，不是實機全表；SITL 的 base 層用舊名，有一部分值實際沒有生效（PRJ-BASE、PRJ-BOARD-H）。這些會影響「SITL 上的預設值」和「真機上的值」是否相同，比對前要先讀回。

---

## 3. 尚未驗證的主張

列入條件（照工作流程的規定；2026-11-03 補登的 V7 用同一條件，列在 §3.8）：§3.1–§3.6 收影片條目中，官方對照狀態為**未涵蓋**或**衝突**，或證據等級含**待驗證假說**者；§3.7 另收官方文件與 874611a 原始碼推論的未驗證主張（不計入下表的 147 條）。條目內容是整理者的轉述（2026-10-26 第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對），不是作者原話；「一句話」寫的是主張本身與它為什麼還不能當依據。**這些都不是本專案的建議**：要用，必須先依 `video_notes.md` 該條的驗證方式，在 SITL 驗證（HIL 上做則每次當次同意，CLAUDE#1、#4）。

時間連結指向條目的起點，已依 `video_notes.md` 第二輪核對後的時間戳同步（和字幕起點最多差 15 秒，見 §0.1）。條目的完整欄位與第二輪「字幕核對」結果在 `video_notes.md`（第一輪的研究原檔不保留，見 §1.5）。第二輪沒有剔除任何條目，147 條全部保留；官方對照狀態與「待驗證假說」標記和 `video_notes.md` 現況一致。數值標示照 §0.1 的數字政策。

| 影片 | 標題 | 條目總數 | 列入本節 | 其中未涵蓋 | 其中衝突 | 含待驗證假說 |
|---|---|---|---|---|---|---|
| V1 | Part 1 Hardware and Setup | 46 | 33 | 20 | 3 | 17 |
| V2 | Part 2 Gyro Filters | 67 | 39 | 22 | 1 | 22 |
| V3 | Part 3 PIDs | 49 | 23 | 6 | 4 | 20 |
| V4 | Part 4 Throttle Controller | 35 | 20 | 11 | 5 | 12 |
| V5 | Part 5 Autonomous Navigation | 48 | 25 | 9 | 1 | 20 |
| V6 | Ardupilot tuning course for Multicopters | 16 | 7 | 1 | 1 | 5 |
| 合計 | | 261 | 147 | | | |
| V7（2026-11-03 補登，§3.8） | Quad VTOL Fixed Wing PID Tuning Tutorial（Han_Fpv） | 5 | 2 | 0 | 1 | 2 |

V7 不算進上面的「合計」（那是 V1–V6 兩輪核對的範圍）；連 V7 一起是 266 條、列入本節 149 條。

### 3.1 V1｜Part 1 Hardware and Setup（`4pkSnBqA_m4`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V1-02 | [00:34](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=34s) | 部分 | 是 | 作者的系列由內而外：濾波 → rate → angle → 垂直 → 水平 → 航點；官方 QuadPlane 流程在首飛前就設濾波初值、陷波排在懸停學習之後，兩者順序不同。 |
| V1-04 | [03:56](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=236s) | 未涵蓋 | — | 飛控與 ESC 不是原廠配套時要逐腳核對 pinout，否則可能一上電就燒板；官方 QuadPlane 頁沒有談接線。 |
| V1-05 | [04:53](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=293s) | 未涵蓋 | — | JST-1.0 插頭可以用鑷子退針換位來修正腳位（作者示範）；官方未涵蓋。 |
| V1-06 | [06:15](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=375s) | 未涵蓋 | — | GPS＋羅盤的 I2C 同名對接、UART 交叉，5 V 接 USB 就有電的腳（小機接線示範）；官方 QuadPlane 頁未涵蓋。 |
| V1-07 | [07:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=438s) | 未涵蓋 | — | 接收機接另一組 UART、TX／RX 交叉（接線示範）；官方未涵蓋。 |
| V1-08 | [08:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=482s) | 未涵蓋 | — | 數位圖傳接第三組 UART，供電依圖傳輸入電壓範圍決定（接線示範）；官方未涵蓋。 |
| V1-09 | [09:08](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=548s) | 未涵蓋 | — | 非 ArduPilot 出廠的板子要下載含 bootloader 的 .hex 自行刷寫；本次沒讀官方韌體載入頁。本專案刷寫另受 CLAUDE#1、#5 管制，不採這個流程。 |
| V1-10 | [10:08](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=608s) | 未涵蓋 | — | 用 STM32CubeProgrammer 進 DFU、整顆抹除後燒錄；官方 QuadPlane 頁未涵蓋。本專案的 Cube 板刷寫走專案工具並需當次同意，不採這個流程。 |
| V1-11 | [12:01](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=721s) | 未涵蓋 | — | Mission Planner 連上並開始下載參數就表示刷寫成功；官方未涵蓋。 |
| V1-12 | [12:24](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=744s) | 未涵蓋 | — | 錄影當時 Mission Planner 1.3.82 經 USB 下載日誌很慢，作者建議退版或用 beta；版本相依，現況未查。 |
| V1-14 | [14:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=842s) | 部分 | 是 | Mission Planner 的 Initial Tune Parameters 依槳徑與電池算初值；作者沒說它寫哪些參數，它對 Q_ 參數的作用未驗證，官方 QuadPlane 改用 Step 1–3 的初值表。 |
| V1-15 | [14:24](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=864s) | 未涵蓋 | — | Initial Tune 的「4.0 以上建議設定」勾選項會連帶設電池失效保護與圍籬；官方未涵蓋，實際寫入哪些參數未驗證。 |
| V1-16 | [14:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=886s) | 一致 | 是 | 只有飛控以非標準方向安裝時才改 AHRS_ORIENTATION；官方參數說明一致（另寫明下次開機生效、要重做 level），條目中對本專案的轉譯屬待驗證假說。 |
| V1-17 | [16:00](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=960s) | 部分 | 是 | 六面加速度校正後再做 level，level 是 stabilize 的水平基準；Plane 做 level 時機體該擺的姿態要看未讀的 Plane 校正文件。 |
| V1-18 | [17:24](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1044s) | 未涵蓋 | 是 | 作者認為一般用不到 Simple Accel Cal；官方未談，研究代理讀 874611a 原始碼推得它只求偏移、scale 重設為 1，未實測。 |
| V1-19 | [17:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1055s) | 未涵蓋 | 是 | 機上羅盤校正在六個姿態下各左右轉 360°；官方 QuadPlane 頁沒有校正程序，對大機的可行性未驗證。 |
| V1-20 | [19:36](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1176s) | 未涵蓋 | — | 羅盤校不過就重做，仍不過就移離大電流線與磁性物；官方未涵蓋（干擾診斷頁未讀）。 |
| V1-22 | [21:26](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1286s) | 未涵蓋 | — | 作者把 SERVO1–4 設成 Motor1–4；874611a Plane 預設 SERVO1–4 是舵面與前推、升力馬達從 SERVO5 起，不可照搬。 |
| V1-23 | [22:20](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1340s) | 未涵蓋 | — | 序列埠依接線設定 RCIN、GPS、DisplayPort；作者說 SERIAL1 是 USB，可能是口誤（874611a 的 SERIAL1 顯示名是 Telem1），官方未涵蓋。 |
| V1-24 | [23:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1415s) | 部分 | 是 | 用 DShot 時不要按 Calibrate ESCs，否則可能卡在開機校正循環；這是 Copter 的經驗，QuadPlane 的 ESC 校正走 Q_ESC_CAL，Plane 上會不會同樣卡住未驗證。 |
| V1-25 | [24:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1445s) | 未涵蓋 | 是 | 作者認為迴圈速率不夠快、DShot600 沒有好處；官方沒有比較，只規定 DShot 輸出率的下限。 |
| V1-28 | [24:44](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s) | 衝突 | 是 | 作者把 MOT_SPIN_MAX 設到上限，理由是 DShot 頂端沒有死區；官方 Step 2 建議維持預設、專業機以推力台資料決定，兩者適用條件不同、不可混用。 |
| V1-30 | [25:55](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1555s) | 部分 | 是 | 失效保護大致設 RTL 並檢查低電壓門檻與計時；QuadPlane 的 RTL 是固定翼返航，VTOL 段要另看 Q_RTL_MODE／QRTL，作者的低電壓門檻只對他的 6S LiPo 成立（作者數值依數字政策不記）。 |
| V1-32 | [26:59](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1619s) | 衝突 | — | 遙控失效一律 RTL；QuadPlane 在 VTOL 段 RC 失聯預設是 QLAND，Plane 的參數名與兩段動作也不同，不可照搬。 |
| V1-35 | [28:11](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1691s) | 部分 | 是 | 作者給 BF 4in1 的馬達對應經驗起點，要先 1:1 逐顆測再改編號；官方要求做馬達順序檢查，但具體重新對應的程序在未讀的 Copter 馬達測試頁。 |
| V1-36 | [29:22](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1762s) | 部分 | 是 | 轉向錯的馬達在 Mission Planner 勾 reverse 修正；官方把 DShot 反轉寫在 SERVO_BLH_RVMASK，該勾選框實際改哪個參數未確認。 |
| V1-37 | [30:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1805s) | 未涵蓋 | 是 | CompassMot 干擾檢查要反裝槳、固定機體再推油門；874611a 的 Plane 沒有 compassmot 處理（通用處理器回 UNSUPPORTED），官方也把 COMPASS_MOTCT 標成不要手動改。 |
| V1-38 | [30:40](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1840s) | 未涵蓋 | — | 羅盤干擾百分比的判讀門檻（作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準）；官方沒有，且 Plane 不支援 CompassMot，門檻無從套用。 |
| V1-39 | [31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s) | 部分 | 是 | F7／H7 要開 INS_FAST_SAMPLE、INS_GYRO_RATE 2 kHz 以免混疊；官方只要求取樣率至少是最高濾波頻率兩倍，混疊理由未驗證，且 HIL 板 IMU 是模擬的、無法在板上驗證。 |
| V1-43 | [33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s) | 未涵蓋 | 是 | raw IMU 紀錄一定要關，否則 FFT 不能用；作者沒說是指批次取樣還是機上 FFT，874611a 原始碼只在沒開感測器速率取樣時支持兩者互斥（見 V2-05）。 |
| V1-44 | [33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1998s) | 部分 | 是 | INS_LOG_BAT_OPT 勾選感測器速率記錄與濾波前後取樣；位元定義與官方一致，但官方調參頁只要求設 INS_LOG_BAT_MASK、沒有指定 OPT。 |
| V1-45 | [33:54](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s) | 衝突 | — | 第一次懸停在 Stabilize 飛幾秒就看日誌；官方首飛程序與陷波資料要求（無操縱懸停約 2 分鐘〔官方原文〕）都比這嚴格。 |
| V1-46 | [34:13](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2053s) | 未涵蓋 | 是 | 不習慣 pitch 方向時可反轉 RC2；官方只描述反轉輸入並要求正確校正遙控器，對 QuadPlane 固定翼段的影響未驗證。 |

### 3.2 V2｜Part 2 Gyro Filters（`qiA7bCsXBFg`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V2-05 | [03:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=185s) | 未涵蓋 | 是 | raw IMU 紀錄開著時批次取樣不運作（作者說的是 FFT sampling，解讀成批次取樣是依 MP 頁面）；官方沒寫，874611a 原始碼支持（AP_InertialSensor_Backend.cpp:480-510、750-758），未實測。 |
| V2-08 | [04:29](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=269s) | 未涵蓋 | 是 | INS_HNTCH_HMNCS 先開基頻與 2、3 倍頻，再依 log 增減；官方沒有 HMNCS 的起始建議。 |
| V2-09 | [04:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s) | 部分 | 是 | INS_HNTCH_MODE 用 ESC 遙測是最好的方式、拿不到遙測才用 FFT；官方沒有排序，且 874611a 沒有 INS_HNTCH_ESCMSK，4+1 的前推 ESC 會不會混進平均未驗證。 |
| V2-12 | [06:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=384s) | 部分 | 是 | 用 SERVO_BLH_BDMASK 讓前四個輸出啟用雙向 DShot；用途與官方一致，但 874611a 韌體預設的 Q 馬達從 SERVO5 起（QUAD 時 `ArduPlane/quadplane.cpp:696` 呼叫 `setup_default_channels(4)`，`:667-671` 從 CH_5 起排），兩機原廠檔／疊層的升力馬達卻在 SERVO9–12、前推在 SERVO3、SERVO5 是副翼（function 4）（PRJ-VENDOR-P／H、PRJ-BOARD-P／H），位元要依讀回全表的 SERVOn_FUNCTION（33–36）另算；且 SERVO_BLH_* 不在 A8 清單（原因未確認）。 |
| V2-15 | [09:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=544s) | 未涵蓋 | — | 一般業餘飛行只需要轉速資料，不一定要開 EDT；官方只說 EDT 需要支援的 ESC 韌體。 |
| V2-16 | [09:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=558s) | 未涵蓋 | — | 設好 RPM 後先短飛一次確認轉速有寫進 log；官方沒有這一步，並要求重大變更後的飛行用 QSTABILIZE 起飛。 |
| V2-17 | [09:43](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=583s) | 未涵蓋 | — | 用 Mission Planner 經 MAVLink 下載 DataFlash log，1.3.82 下載很慢；官方調參頁未涵蓋，版本問題現況未查。 |
| V2-18 | [10:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=612s) | 未涵蓋 | — | 作者建議下載後用 Mission Planner 的 Clear Logs 清 SD 卡；這和 CLAUDE#3（永不刪 SD 卡日誌）衝突，本知識庫不採用。 |
| V2-19 | [10:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=655s) | 未涵蓋 | — | 在 log 瀏覽器畫 ESC 各通道轉速檢查資料是否正常；官方 QuadPlane 頁沒有這一步。 |
| V2-20 | [11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s) | 未涵蓋 | 是 | 個別（一個或幾個）ESC 通道的轉速出現尖銳突波、其他通道正常時，代表那個輸出腳有衝突（作者以某 H7 板的 DMA 衝突為例）；Cube 板是否有同類問題未驗證。 |
| V2-21 | [12:20](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=740s) | 未涵蓋 | — | 有腳位衝突時改接其他輸出，不建議從 BDMASK 拿掉或改用 FFT；官方未提，屬接線層經驗。 |
| V2-25 | [15:30](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=930s) | 部分 | 是 | 沒有轉速遙測、改用 FFT 時，FFT_MINHZ 可依槳徑用作者的經驗式粗估；官方只說大機的最低馬達頻率可能明顯較低，經驗式沒有官方來源，也沒在 15／22 吋驗證。 |
| V2-27 | [15:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=941s) | 部分 | 是 | FFT_WINDOW_SIZE 在 CPU 允許下盡量開大；官方說明文字（32–512）與 @Range（32–1024）〔官方原文〕不一致，Hero 的 CubeBlack 是 F4 級，CPU 餘裕未查。 |
| V2-28 | [16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1001s) | 衝突 | — | 設好陷波後的第二趟只要簡單懸停加緩慢升降；官方為 notch 收基準資料要無桿量懸停兩分鐘，兩者目的不同、不可混用。 |
| V2-29 | [17:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1038s) | 未涵蓋 | 是 | 用 WebTools Filter Review 看到濾波前後六條頻譜與三條追蹤線，就代表記錄設定正確；QuadPlane 調參頁沒提這個工具，官方 notch 頁與工具說明未讀。 |
| V2-30 | [18:25](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1105s) | 未涵蓋 | — | 頻譜上濾波後高頻明顯低於濾波前，差距就是低通的作用；官方 QuadPlane 頁沒有讀圖說明。 |
| V2-32 | [19:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1189s) | 部分 | 是 | 剛體轉動多在約 30 Hz 以下、振動多在 50 Hz 以上；官方沒有這類界線，官方的低通初值隨槳徑變大而變低，影片的頻率界線不能套到大機。 |
| V2-33 | [20:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1246s) | 未涵蓋 | — | 低通截止頻率越低衰減越多、延遲也越大，目標是壓住雜訊且延遲最小；屬一般濾波原理，官方 QuadPlane 頁沒有直接談。 |
| V2-34 | [22:09](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1329s) | 部分 | 是 | 陷波完成後把 INS_GYRO_FILTER 往上推，以濾波後峰值低於約 -50 dB 為目標（作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準）；官方只在首飛前依槳徑給初值，沒有往上推的步驟或 dB 門檻。 |
| V2-35 | [22:40](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1360s) | 未涵蓋 | — | 對單一頻率的大峰，陷波比低通更有效、延遲更小；屬一般濾波原理，官方 QuadPlane 頁沒有比較。 |
| V2-37 | [24:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1466s) | 未涵蓋 | — | 看 spectrogram 時先關 tracking、放大懸停段，最低頻段是剛體運動；官方未提，頻率界線的問題同 V2-32。 |
| V2-38 | [25:06](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1506s) | 未涵蓋 | — | 懸停時的馬達基頻＝轉速÷60，可用電壓、KV 與懸停油門粗估；官方沒有這個換算，粗估式未在本機驗證。 |
| V2-39 | [25:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1545s) | 未涵蓋 | 是 | 二葉槳 2 倍頻強、三葉槳 3 倍頻強，原因是槳葉掠過機臂的次數不同；官方只說振動多為轉速倍數，4+1 的機臂與槳葉組合未驗證。 |
| V2-40 | [26:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1605s) | 未涵蓋 | — | RPM 陷波設定正確時，追蹤線會疊在各倍頻的雜訊線上；官方 QuadPlane 頁未提。 |
| V2-41 | [27:30](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1650s) | 未涵蓋 | 是 | 高倍頻若已被低通壓掉就不再加陷波，因為每多一個就多一點延遲；官方沒有「何時加諧波」的決策規則。 |
| V2-42 | [28:51](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1731s) | 部分 | 是 | 只用平均轉速放一組陷波時，各馬達轉速不同會讓雜訊從窄陷波兩側漏過；官方提供 multi-source 解法，但沒有這個診斷。 |
| V2-43 | [30:10](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1810s) | 一致 | 是 | multi-source 讓每顆馬達各有一組陷波；官方一致，874611a 會收所有曾回報轉速的 ESC（上限 12，AP_ESC_Telem.cpp:84-101），4+1 是否把前推算進去未驗證。 |
| V2-44 | [31:02](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1862s) | 部分 | 是 | 開 multi-source 前先把 INS_HNTCH_BW 大幅縮窄；官方典型值不分是否 multi-source，作者用的比例沒有官方依據，要依濾波後頻譜在本機決定。 |
| V2-45 | [31:16](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1876s) | 未涵蓋 | — | Filter Review 可以離線改濾波參數、按 recalculate 預覽；官方 QuadPlane 頁未提（工具說明頁未讀）。 |
| V2-46 | [31:40](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1900s) | 一致 | 是 | INS_HNTCH_OPTS 開 multi-source 並以 loop rate 更新陷波中心；官方一致，但 874611a 預設路徑要相隔 5 ms 以上才更新（AP_Vehicle.cpp:931），實際更新率可能和官方寫的不同（待驗證）。 |
| V2-47 | [31:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1915s) | 未涵蓋 | — | multi-source 設定成功時每個諧波的追蹤線條數等於馬達數；官方沒有談 Filter Review 的顯示。 |
| V2-49 | [33:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2032s) | 部分 | 是 | INS_HNTCH_BW 逐步縮到雜訊從兩側漏出，再加回一點；官方只有典型值，縮窄依據要以濾波後頻譜在本機驗證。 |
| V2-53 | [38:34](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2314s) | 部分 | 是 | FFT_NUM_FRAMES 作者習慣不平均或少平均、視窗開大；照官方說明，頻率固定的機架共振可以多平均，和作者習慣不同。 |
| V2-55 | [40:07](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2407s) | 未涵蓋 | — | 只有在 log 看到不是轉速倍數的強峰時才開第二組陷波；官方要求先判斷振動來源，沒有「沒看到就不開」的規則。 |
| V2-57 | [41:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2484s) | 部分 | 是 | 機架共振用第二組陷波、FM_RAT 讓陷波不低於 FREQ、只開基頻；官方 FM_RAT 只以油門模式描述，874611a 程式對所有模式都套用。 |
| V2-59 | [43:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2580s) | 部分 | 是 | 沒有轉速資料時才用 FFT 對付馬達雜訊，並給出一整套 FFT_* 設定；個別參數有官方說明，但整套程序官方 QuadPlane 頁沒有。 |
| V2-60 | [44:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2664s) | 部分 | 是 | FFT 驅動的第一組陷波設定（MODE、FREQ、BW、REF、FM_RAT、HMNCS）；官方支持 REF 非 0 與 BW 典型值，另有 FFT_HMNC_FIT 處理二葉槳情況，作者沒談。 |
| V2-64 | [48:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2885s) | 未涵蓋 | — | 用 FFT 處理馬達雜訊時，機架共振可能只能用靜態陷波，所以設計時就應確保有轉速資料；官方未談。 |
| V2-65 | [48:28](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s) | 部分 | 是 | 陷波調好後一小步一小步調高 INS_GYRO_FILTER，濾波後峰值仍要低於約 -50 dB（作者經驗門檻，同 V2-34，不可當通過判準）；同 V2-34，官方沒有這個步驟。 |

### 3.3 V3｜Part 3 PIDs（`9laDDE3tv-g`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V3-02 | [02:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s) | 部分 | 是 | 自動調參對小機夠用、對大型反應慢的機體常不理想；官方的保留理由是前置條件而不是機體大小，且 874611a 的 QAUTOTUNE 只編進 SITL（ArduPlane/qautotune.h:11），HIL 板沒有。 |
| V3-03 | [02:35](https://www.youtube.com/watch?v=9laDDE3tv-g&t=155s) | 部分 | 是 | 有系統的手調比自動調參好，因為能讀 log、能調 autotune 不碰的參數；官方立場是先手調、再視需要自動調參，作者沒列是哪些參數。 |
| V3-06 | [04:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s) | 衝突 | — | 作者方塊圖的 D 項對量測值微分；874611a 的 AC_PID 是對濾波後的誤差差分（AC_PID.cpp:241-259），判讀一律以原始碼為準。 |
| V3-11 | [07:39](https://www.youtube.com/watch?v=9laDDE3tv-g&t=459s) | 部分 | 是 | 預設 P:D 常偏重 P、容易振盪，調好比例是第一步；官方說預設可當起點、濾波好之後 D 可大幅加大，兩者不是同一個主張。 |
| V3-14 | [09:51](https://www.youtube.com/watch?v=9laDDE3tv-g&t=591s) | 未涵蓋 | 是 | D_FF 順著目標變化率推，可縮短目標與實際之間的延遲；官方 QuadPlane 調參頁沒提 D_FF，只有參數表的功能說明。 |
| V3-15 | [10:32](https://www.youtube.com/watch?v=9laDDE3tv-g&t=632s) | 部分 | 是 | 調參順序 D → P → I → D_FF → FF、單向不回頭；官方前段一致，但 I 跟 P 綁定、非傾轉機的 FF 為 0、沒提 D_FF，兩套步長與裕度不可混用。 |
| V3-19 | [13:51](https://www.youtube.com/watch?v=9laDDE3tv-g&t=831s) | 部分 | 是 | 用 WebTools PID Review 讀 log，依 roll → pitch → yaw 檢查；官方指定看 RATE、PIQR、PIQP、ATT，PID Review 能不能讀 PIQx 未查證。 |
| V3-22 | [15:42](https://www.youtube.com/watch?v=9laDDE3tv-g&t=942s) | 未涵蓋 | 是 | 沒有 D_FF 時實際值稍落後是正常的，判 P:D 看峰值大小、不看時間落後；官方沒有這條判讀規則。 |
| V3-23 | [16:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=962s) | 未涵蓋 | 是 | 實際峰值大於目標表示偏 P、小於表示偏 D、相等表示比例對；官方只以明顯過衝或振盪當停止條件。 |
| V3-24 | [17:24](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1044s) | 未涵蓋 | — | 依 PID Review 步階響應的過衝或爬升慢判斷是 P 還是 D 太多；官方沒有步階響應工具，也沒有把過衝歸因到 P 或 D。 |
| V3-29 | [20:50](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1250s) | 部分 | 是 | 比例定好後 P、I、D 一起等比放大；官方是分別把 D、P 推到振盪再退，沒有等比放大這一步。 |
| V3-30 | [21:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1307s) | 部分 | 是 | 等比放大到 log 出現振盪或聽到顫音再退回一段；官方的退幅不同（退到振盪消失再多退一段），且提醒 QuadPlane 的振盪可能看不出來、要看 log。 |
| V3-31 | [22:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1346s) | 部分 | 是 | roll、pitch 各自找上限，作者說光這一步就大幅改善；分軸找上限與官方一致，「大幅改善」是作者經驗。 |
| V3-33 | [23:25](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1405s) | 衝突 | 是 | 單獨把 I 小步加到出現 I 振盪再退；官方 QuadPlane Step 10 規定 I 跟著 P，作者的做法只能當 SITL 上的流程外實驗。 |
| V3-34 | [23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s) | 部分 | 是 | 多旋翼 yaw 有物理阻尼、一般不需要 D，只調 P、I；官方沒這樣說，並強調大型 QuadPlane 的 yaw 問題常是權限與機構（yaw bias），不是增益。 |
| V3-35 | [24:19](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1459s) | 部分 | 是 | yaw 的 P、I 一起等比步進到振盪再退，之後可再單獨微加 I；官方沒有 yaw 的手調程序，只在 QAUTOTUNE 結果偏高時，才給出把 yaw I 設成 yaw P 固定比例的下修參考（條件式；比例見官方原文，本檔不轉錄）；Step 10 的「I 等於 P」只針對 roll／pitch，所以不能說官方一律把 yaw P、I 綁成固定比例。 |
| V3-36 | [24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s) | 衝突 | 是 | yaw 可能要減少誤差濾波讓反應快一些；官方 Step 3 對非向量偏航機給定 Q_A_RAT_YAW_FLTE 的起點〔官方原文；是官方起點，不是本專案的建議值〕，4+1 屬非向量偏航；作者的建議只當 SITL 實驗。 |
| V3-39 | [25:57](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1557s) | 未涵蓋 | 是 | 大機反應慢可以靠 D_FF 減少延遲，但本片不教；官方 QuadPlane 頁不提 D_FF，作者的做法在付費課程裡、本知識庫無法取得。 |
| V3-41 | [27:37](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1657s) | 部分 | 是 | Stabilize（角度）P 加到出現振盪跡象再退；官方沒有這個程序，且傾向不必調到最緊。 |
| V3-45 | [30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s) | 部分 | 是 | 最大傾角以「部分推力即可定高」的力平衡估算；官方頁沒有公式，874611a 的定高傾角上限用同型式並含常數裕度（AC_AttitudeControl_Multi.cpp:350-361、AC_AttitudeControl.h:35），作者取的裕度（Copter）未經官方或本專案驗證，不可當通過判準。 |
| V3-46 | [30:58](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1858s) | 未涵蓋 | 是 | 推重比高的機體算得出大傾角，但作者建議多數應用用較保守的上限；官方沒有建議值，874611a 的 Q_A_ANGLE_MAX 預設只是韌體預設（AC_AttitudeControl.cpp:24-27、157-164）。 |
| V3-47 | [31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s) | 衝突 | — | ANGLE_MAX 以 centidegree 填寫；874611a 的 Q_A_ANGLE_MAX 單位是 deg（AC_AttitudeControl.cpp:157-164），4.6.3 的 Q_ANGLE_MAX 才是 centidegree，照影片的寫法會超出範圍。 |
| V3-48 | [32:08](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1928s) | 部分 | 是 | Loiter 傾角上限要和 ANGLE_MAX 一致；官方沒這樣建議，Q_LOIT_ANG_MAX 單位 deg、@Range 0–45（AC_Loiter.cpp:29-37），且 874611a 的 QuadPlane 預設表另給非 0 值（quadplane.cpp:595；〔韌體預設〕）。 |

### 3.4 V4｜Part 4 Throttle Controller（`PTUjHXT0M4Q`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V4-03 | [01:04](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s) | 未涵蓋 | — | 作者把方法限定在約 8 吋以下的業餘多旋翼；官方 QuadPlane 初值表涵蓋到更大的槳徑，對 Pioneer／Hero 而言官方流程才是主要依據，本片只能當輔助。 |
| V4-05 | [02:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s) | 部分 | 是 | throttle 控制器和 rate 控制器一樣有 P、I、D、FF、D_FF，調法也一樣；結構與官方一致，但官方的垂直加速度迴路依 Q_M_THST_HOVER 設定，不用 rate 的調法。 |
| V4-07 | [02:56](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=176s) | 未涵蓋 | 是 | Mission Planner Extended Tuning 的 throttle accel 區對應 PSC_ACCZ_P／I／D；QuadPlane 對應的是 Q_P_D_ACC_*，從 4.6 升級有換算（AC_PosControl.cpp:1879-1891），Mission Planner 畫面欄位的對應未驗證。 |
| V4-08 | [03:18](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s) | 未涵蓋 | — | FF、D_FF 只在完整參數表、屬進階用法；官方 QuadPlane 頁沒提垂直加速度迴路的 FF／D_FF。 |
| V4-09 | [03:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) | 未涵蓋 | — | PID Review 不畫 throttle 控制器的步階響應，只能看時間序列；官方 QuadPlane 文件沒提這個工具。 |
| V4-10 | [03:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) | 衝突 | 是 | throttle 控制器分三步：調 P:D、等比放大、必要時單獨調 I；官方 QuadPlane 依懸停推力設 P、I 並寫明不要調高，兩者不可混用。 |
| V4-12 | [04:31](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=271s) | 未涵蓋 | 是 | 在 AltHold／Loiter 急推急收油門、上下幾公尺來激發垂直加速度；官方沒有這個激發動作，只要求在 QHOVER 懸停讓懸停值收斂。 |
| V4-13 | [05:06](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=306s) | 未涵蓋 | — | 每趟只要短短幾十秒的資料（作者經驗），用「飛 → 看 log → 改 → 再飛」的短循環；官方沒談單趟長度，但懸停學習與 notch 資料各有較長的最低時間要求。 |
| V4-14 | [05:22](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=322s) | 未涵蓋 | — | Mission Planner 下載 DataFlash log 的操作流程；官方調參頁沒寫。 |
| V4-16 | [05:59](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=359s) | 部分 | 是 | 8 吋機用預設值時垂直加速度振盪，作者歸因於預設沒有 D；官方（Step 4、Step 7）把 QHOVER 的問題與懸停油門非常低連在一起，兩種解釋針對不同機型。 |
| V4-18 | [06:28](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=388s) | 衝突 | 是 | 作者用降 P、加少量 D 壓住垂直加速度振盪；官方要求 P:I 維持 1:2〔官方原文〕、不要調高；官方流程（Step 7）只設 P、I、沒有調 D（OV 的「不要調高」是否涵蓋 D 待驗證），兩者不可混用。 |
| V4-19 | [06:45](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=405s) | 未涵蓋 | — | actual 峰值到得了 target、沒有振盪，P:D 就算對；官方沒有垂直加速度迴路的 P:D 判讀準則。 |
| V4-20 | [07:11](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=431s) | 未涵蓋 | 是 | 作者認為他那份 log 的 P:D 比例是典型 8 吋機的好起點；官方流程沒有給加速度迴路的 P:D 比例，也沒有調 D，這個比例不可移植。 |
| V4-21 | [07:23](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=443s) | 衝突 | 是 | P:D 定好後 P、I、D 一起乘同一倍數放大；「維持比例」與官方相容，但「整體往上放大」和官方「不要調高」直接衝突。 |
| V4-22 | [07:58](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=478s) | 衝突 | 是 | 放大到 log 出現振盪或抽動後三個增益一起退回；對垂直加速度迴路與官方「不要調高」衝突，官方「加到振盪再退」只用在姿態角速度迴路。 |
| V4-24 | [08:25](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s) | 衝突 | 是 | 想讓長期誤差修正最快就單獨把 I 加到振盪再退；與官方 P:I 固定比例、不要調高兩條都衝突。 |
| V4-27 | [09:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=590s) | 未涵蓋 | — | 速度層看目標與實際爬升率兩條線是否重疊；官方沒有指定欄位。作者說的 CTUN 是 Copter 的訊息，874611a QuadPlane 的對應欄位推定是 QTUN.DCRt／CRt（ArduPlane/Log.cpp:430-438），對應關係未驗證。 |
| V4-28 | [10:15](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=615s) | 部分 | 是 | 目標與實際爬升率沒對齊時可以加一點 D 或微調 P；官方說速度層通常不需調、起伏時減半 P，「加 D」「調高 P」官方沒提。 |
| V4-29 | [10:25](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=625s) | 部分 | 是 | 速度控制器一般不需要 FF 或 I，但仍要看 log 確認；官方只說 Q_P_D_VEL_P 通常不需調，874611a 預設 I、FF 都是 0〔韌體預設〕。 |
| V4-32 | [12:02](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=722s) | 未涵蓋 | — | 位置層看目標高度與實際高度是否重疊；官方沒有指定欄位，874611a QuadPlane 的對應欄位推定是 QTUN.DAlt／Alt（ArduPlane/Log.cpp:430-438），未驗證。 |

### 3.5 V5｜Part 5 Autonomous Navigation（`oG2sWS6ig0M`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V5-03 | [01:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=78s) | 部分 | 是 | loiter 層把水平速度控制器輸出的目標加速度換成目標傾角；874611a 的 QLOITER 鏈路相同，但 4+1 開 Q_FWD_THR_USE 時機頭方向的加速度改由前推產生（mode_qloiter.cpp:112-131）。 |
| V5-04 | [01:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=105s) | 一致 | 是 | loiter 層沒有 PID、只有限制參數；官方一致，但大型 4+1 的傾角與加速度受機翼與機身氣動影響，不是純幾何關係（待驗證）。 |
| V5-07 | [02:51](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=171s) | 部分 | 是 | 把 loiter 傾角上限設成和 ANGLE_MAX 相同，讓各模式手感一致；官方沒這樣建議，874611a 的 Q_LOIT_ANG_MAX 另有非 0 預設，VTOL 傾角還會和固定翼限制取較小者。 |
| V5-08 | [03:10](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=190s) | 一致 | 是 | LOIT_BRK_ACCEL 是回中後煞車的最大減速度；官方一致，但 874611a 放桿後還有與速度成正比的 drag 減速（AC_Loiter.cpp:350），只改煞車上限可能看不出差別。 |
| V5-09 | [03:28](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=208s) | 部分 | 是 | 作者認為多數情況都不該加煞車延遲（作者的設定值不記）；官方只有定義與範圍、沒有建議值，874611a 在延遲期間 drag 減速已在作用（AC_Loiter.cpp:350-357），兩機疊層現值也不同，要分機決定。 |
| V5-12 | [04:15](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=255s) | 部分 | 是 | 煞車過程是延遲 → jerk 斜升 → 等減速 → jerk 收尾；874611a 實際是 drag 與煞車兩項疊加、煞車項用 sqrt_controller（AC_Loiter.cpp:350-374），判讀模板要改。 |
| V5-14 | [06:00](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=360s) | 部分 | 是 | 南北、東西全速往返衝刺、全程不轉 yaw 作為水平調參飛行；Plane 沒有 PosHold，大型 4+1 要重算往返距離，並照官方 Step 11 從小桿量逐步加大。 |
| V5-15 | [06:49](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=409s) | 部分 | 是 | 全速上下往返激發垂直迴路；官方要求先 QSTABILIZE 起飛、確認 QHOVER 穩定，大槳低轉速快速下降可能進入自身下洗（一般原理，未驗證）。 |
| V5-19 | [08:46](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=526s) | 未涵蓋 | 是 | 水平速度迴路先調 P:D 比例；官方 QuadPlane 沒有 Q_P_NE_VEL_* 的調法，只說前提都正常時 Loiter 不太需要調。 |
| V5-20 | [09:35](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=575s) | 未涵蓋 | — | P:D 對了之後 P、I、D 等比放大到振盪再退；速度迴路沒有官方程序，掃描步階屬本專案自訂、應在 SITL 做。 |
| V5-21 | [10:00](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=600s) | 未涵蓋 | 是 | 很多情況下不必動 I；4+1 有機翼與大側面積，風中的穩態側力可能讓 I 比小型 Copter 重要（待有風 SITL 驗證）。 |
| V5-22 | [10:07](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=607s) | 未涵蓋 | 是 | 水平速度迴路的 FF 一般不用碰；官方沒有建議值，參數頁 @Range 下限高於 874611a 實際預設，Q_FWD_THR_USE 開啟時的效果未驗證。 |
| V5-25 | [11:26](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s) | 衝突 | 是 | 作者在兩處（02:36、11:27）對 LOIT_ACC_MAX 給了不同定義；官方與 874611a 原始碼都指它只限位置修正加速度（AC_Loiter.cpp:118、141），駕駛推桿的加速主要由 Q_LOIT_ANG_MAX 決定。 |
| V5-26 | [11:41](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=701s) | 部分 | 是 | PSC_JERK_XY 決定多快達到最大加速度、影響起步俐落度；874611a 的名稱是 Q_P_JERK_NE（AC_PosControl.cpp:136），QLOITER 起步主要受姿態命令模型影響，作用範圍待驗證。 |
| V5-30 | [14:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=846s) | 未涵蓋 | — | 作者的 log 顯示預設水平位置 P 追蹤良好；畫面數值無法取得，結論不能推到 4+1。 |
| V5-32 | [14:44](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=884s) | 部分 | 是 | 駕駛爬升上限設得比下降上限高；安全偏好可移植，但 874611a 的下降上限回傳 uint16_t、小數會被截掉（quadplane.cpp:4302-4308），設成小於 1 時油門桿可能無法下降（原始碼推論，未實測）。 |
| V5-34 | [15:39](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=939s) | 部分 | 是 | PSC_JERK_Z 決定多快達到最大垂直加速度；874611a 的名稱是 Q_P_JERK_D（AC_PosControl.cpp:145），而且會被 Q_P_D_ACC 的濾波頻率夾低，加大不一定有效。 |
| V5-36 | [17:11](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1031s) | 未涵蓋 | — | 作者的 log 顯示預設垂直位置 P 適合 8 吋機；作者自己說大小差很多的機體可能不同，畫面數值無法取得。 |
| V5-37 | [17:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1045s) | 部分 | 是 | 航點導航層沒有 PID、參數都是 WPNAV_*；QuadPlane 的 Q_WP_* 只在 AUTO 的 VTOL 狀態、起降與 QRTL 起作用，範圍依原始碼推論。 |
| V5-40 | [19:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1154s) | 未涵蓋 | — | 航點遠時航行時間由速度決定、近時由 jerk 與加速度決定；屬一般運動學原理，可用在 VTOL 定位段的時間估算，未在 SITL 驗證。 |
| V5-41 | [19:52](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1192s) | 部分 | 是 | WPNAV_RADIUS 是到達判定距離；874611a 的 VTOL 航點到達先看任務 param2，為 0 時才用 L1 轉彎距離（commands_logic.cpp:636-695），比 Copter 複雜。 |
| V5-42 | [20:20](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1220s) | 部分 | 是 | WPNAV_ACCEL_C 決定轉角向心加速度與過彎速度；874611a 的 ArduPlane 不呼叫 set_wp_destination_next，Q_WP_ACC_CNR 的實際影響可能很小（原始碼推論，待 SITL 驗證）。 |
| V5-43 | [21:03](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1263s) | 未涵蓋 | — | 航點參數沒有通用的理想值，要依應用試飛；在本專案改 Q_WP_* 也會改 HARVEST／ARC 的起降相位計時，規劃端假設要同步更新。 |
| V5-45 | [21:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1315s) | 部分 | 是 | WPNAV_ACCEL_Z 是自主航行的最大垂直加速度；874611a 的 QuadPlane VTOL 段 D 軸上限其實設成 Q_PILOT_ACCEL_Z（quadplane.cpp:1053 等），Q_WP_ACC_Z 作用有限（原始碼推論）。 |
| V5-47 | [22:48](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1368s) | 未涵蓋 | 是 | 自主參數設成和駕駛操控相同；874611a 已部分把兩者綁在一起，真正要對齊的是 Q_WP_SPD_UP／DN、Q_WP_SPD、Q_WP_ACC 這幾對（原始碼推論）。 |

### 3.6 V6｜Ardupilot tuning course for Multicopters（`nIgLfvyRhKk`）

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V6-06 | [02:23](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=143s) | 部分 | 是 | 課綱列出低通、harmonic notch 與 RPM／FFT／油門／靜態幾種驅動；874611a 另有獨立的 ESC 遙測與第二 RPM 模式（HarmonicNotchFilter.cpp:127），作者沒說這是完整清單。 |
| V6-08 | [02:37](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=157s) | 部分 | 是 | rate PID 章含 FF、D_FF 與 PID 內濾波等進階題；官方對非傾轉 4+1 的 rate FF 為 0，課程的 FF 內容不是官方路線，課程本身也無法取得。 |
| V6-11 | [03:36](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=216s) | 部分 | 是 | AltHold 章含油門控制器 PID 與垂直速度、位置控制器；官方 QuadPlane 的垂直迴路是依懸停推力設定、只往下調，不是逐項往上調。 |
| V6-13 | [04:19](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=259s) | 部分 | 是 | 航點章是把 Loiter 調好的結果延伸到運動學設定；作者沒說是哪些量，Q_WP_* 在 4+1 上的作用範圍見 V5-37。 |
| V6-14 | [04:46](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=286s) | 衝突 | — | 課程的章節順序是濾波 → rate → angle → 垂直 → 水平 → 航點；官方 QuadPlane Tuning Process 的步驟順序不同，兩者適用條件不同、不可混成一個。 |
| V6-15 | [05:00](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=300s) | 部分 | 是 | 部分課附可下載的 log，可以用 Mission Planner 或 WebTools 對照；官方 QuadPlane 調參以 DataFlash log 判讀為核心（作者沒說課程以 log 判讀為主），但課程內容本身無法取得。 |
| V6-16 | [07:42](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=462s) | 未涵蓋 | — | 課程對象是專業與大機使用者，純休閒玩家可能用不到；這是課程定位，不是技術依據，官方也沒談調參深度。 |

### 3.7 非影片來源的未驗證主張

這一節收官方文件（DOC-*）彼此不一致、官方與 874611a 不一致，以及研究代理讀 874611a 原始碼推得、沒有在 SITL 或板上驗證的主張。完整討論在 `official_docs_notes.md` §4.1（C 編號）、`parameter_version_map.md` §11（# 編號）與 `quadplane_tuning_rules.md` §6；行號是 SRC-874，寫進本表前都在唯讀樹抽查過。和 §3.1–§3.6 一樣，**這些都不是本專案的建議**。驗證方式裡凡要在 HIL 板上做的，每次都要當次同意並先做全表備份（CLAUDE#1、#4）；SITL 只用主 session 指派的實例。

| ID | 主張 | 出處 | 為什麼還沒驗證 | 驗證方式 |
|---|---|---|---|---|
| N-01 | 官方用 `Q_A_ACC_Y_MAX` 換算 `Q_A_RAT_YAW_P` | official_docs_notes C3；DOC-TP [Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)、[Step 13](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters) | 兩處的式子分母差 100 倍；Step 13 還把它寫成「yaw rate × 45 deg/s」，但 874611a 的 `Q_A_RAT_YAW_P` 是偏航角速率 PID 的 P（s/rad，`libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:208-214`），`Q_A_ACC_Y_MAX` 單位是 deg/s/s（`AC_AttitudeControl.cpp:175-183`）。「其中一式是 centidegree 殘留」只是推論，沒查 wiki rst 歷史或 4.7 前後原始碼 | 查 wiki rst 的 commit 歷史／PR，並用 SRC-GH-463 的 `AC_AttitudeControl.cpp` 對照舊單位；查清楚前兩式都不用 |
| N-02 | `Q_OPTIONS` bit 22：DOC-QP 說它縮放 FF、「而不是」依空速降低 VTOL 角度 P；874611a 是兩件事都做 | official_docs_notes C8；DOC-QP [#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)；`ArduPlane/quadplane.cpp:283`（說明寫「as well as」）、`:2706`（轉入 VTOL 時呼叫 `setup_rp_fw_angle_gains()`）、`ArduPlane/Attitude.cpp:164-168`（bit 22 另外縮放 FF） | 只讀原始碼，沒有在 SITL 開／關 bit 22 比較 | SITL 開／關 bit 22 各做一次高空速回轉換（轉入 VTOL 的 POSITION1 階段），比較姿態響應與 log；有結論前不在任何機上啟用 |
| N-03 | `Q_BACKTRANS_MS` 的適用範圍：DOC-TR 說套用在所有固定翼→VTOL 轉換（QACRO 除外） | official_docs_notes C10；DOC-TR [#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)；`ArduPlane/quadplane.cpp:443-448`（DisplayName 是 SLT and Tiltrotor，說明限「position control mode」）；使用處 `:4563` | 「SLT 涵蓋 4+1」是推論；「只在位置控制模式」與「所有轉換」哪個對，沒有追 `:4563` 所在函式的呼叫端，也沒在 SITL 試 | 讀呼叫端，確認哪些模式會走到；再在 SITL 從固定翼分別切到位置控制與非位置控制的 VTOL 模式，比較俯仰限制隨時間的變化 |
| N-04 | 轉 FBWB／CRUISE 時油門桿的作用：DOC-TR 的 non-tilt 條目說油門桿照該模式控制前推，tilt-rotor 條目卻寫「任何構型」轉換完成前油門桿無效 | official_docs_notes C11；DOC-TR [#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol) | 頁內兩句對 4+1 的意思不一致，頁面沒說哪句為準；沒有用 874611a 原始碼核對 | 讀 874611a 轉換期間的前推油門處理；SITL 4+1 從 VTOL 轉 FBWB 時改變油門桿，看前推輸出有沒有跟著變 |
| N-05 | `Q_OPTIONS` bit 19 對 4+1 無效（874611a 只對 tiltrotor 成立） | official_docs_notes C12；DOC-QP [#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)（寫空速、沒限 tiltrotor）、DOC-TR [#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol)（寫地速、限 tiltrotor）；`ArduPlane/quadplane.cpp:1556-1559` | 三個來源三種說法；874611a 的條件（`:1558`）只對 tiltrotor 成立，但同處註解（`:1556`）寫「non-tiltrotors」，註解和程式不符。結論只讀程式得到，沒有觸發轉換逾時實測 | SITL 4+1 設 bit 19 與 `Q_TRANS_FAIL`，製造轉換逾時且地速大於 `AIRSPEED_MIN` 一半的情況，看是完成轉換還是執行 `Q_TRANS_FAIL_ACT`。只在 SITL 做：HIL 的 `Q_TRANS_FAIL` 是使用者未決事項（HANDOFF §11 Q26） |
| N-06 | `Q_PILOT_SPD_DN` 帶小數時被截斷，設成小於 1 時油門桿可能無法下降 | parameter_version_map §11 #3 與表列「飛手爬升／下降速度」；`ArduPlane/quadplane.cpp:4302-4308`（取值函式回傳 `uint16_t`）；相關影片條目 V5-32 | 回傳型別是原始碼明確；對下降速度上限的實際影響是讀碼推論，呼叫端沒全部追，也沒實測 | SITL 設幾個帶小數與小於 1 的值，在 QHOVER 拉低油門桿，看目標與實際下降率（QTUN.DCRt／CRt；欄位對應是推定，見 V4-27） |
| N-07 | `INS_HNTCH_OPTS` 選 Quintuple 時實際被夾成 Triple | parameter_version_map §11 #3 與表列「陷波選項」；`libraries/Filter/HarmonicNotchFilter.cpp:213`（`MIN(composite_notches, 3)`） | 讀碼推論；沒追 Quintuple 時呼叫端傳入的值，也沒看實際配置了幾個陷波 | 先讀呼叫端確認 Quintuple 傳入多少；再在 SITL 比較 Triple 與 Quintuple 的濾波後頻譜是否相同 |
| N-08 | `*_NTF`／`*_NEF` 填 8 時可能落空：`@Range` 是 1–8，但 `AP_Filters::get_filter()` 在索引不小於 `AP_FILTER_NUM_FILTERS` 時回 nullptr | parameter_version_map §11 #3 與表列「PID 內陷波索引」；`libraries/Filter/AP_Filter.cpp:136-143`；`AP_Filter_config.h:9-17`（程式空間大於 1024 KB 時 `AP_FILTER_NUM_FILTERS` 是 8）；`libraries/AC_PID/AC_PID.cpp:170-174`（拿到 nullptr 時不設定、也不把參數歸 0） | 讀碼推論；拿到 nullptr 之後 PID 的實際行為沒有實測 | SITL 設 `FILT8_*` 與某個 `*_NTF`＝8，和 `FILT1`＋索引 1 對照，看陷波有沒有作用（濾波後頻譜或 PID log） |
| N-09 | `Q_ASSIST_SPEED` 高於 `AIRSPEED_MIN` 時，實際轉換空速會變成 `Q_ASSIST_SPEED`（assist 條件成立時轉換停在 AIRSPEED_WAIT） | parameter_version_map §11 #3；quadplane_tuning_rules §6 #5；experience_table H-05；[`data/S2.md`](data/S2.md) §3 G11 | 讀碼推論，沒在 SITL 轉換驗證。Hero 的 board 層（PRJ-BOARD-H，SITL 疊層值）就是這種設定，是不是刻意的要問使用者 | SITL 轉換時看 `QTUN.Ast` 與 `QTUN.Trn` 切換當下的 `CTUN.As`（照 experience_table H-05） |
| N-10 | 垂直加速度增益的官方尺度：(a) DOC-OV 的範例數字是改名前的尺度；(b) 照 Step 7 公式算出的值與「不要調高」字面上有張力；(c) 874611a 的 Plane 預設本身不是 1:2 | official_docs_notes C4；DOC-OV [#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)；DOC-TP [Step 7](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)；`libraries/AC_AttitudeControl/AC_PosControl.cpp:18-19` | (c) 是原始碼明確；(a) 依 commit `f17043f60f` 的 diff 判讀，沒拿 4.6.3／4.7.1 時期的文件核對；(b) 是推論 | (a) 對照 DOC-PL463／DOC-PL471 與 wiki rst 歷史；(b) 用 4.7／master 原始碼或上游討論核對；數值一律依目標韌體的名稱與尺度換算，並以板上全表備份為基準 |
| N-11 | `Q_P_D_ACC_PDMX`、`Q_P_D_ACC_D_FF` 的升級換算：參數說明寫乘 0.1，874611a 轉換表不縮放直接搬 | official_docs_notes C14；parameter_version_map §11 #5；`libraries/AC_AttitudeControl/AC_PosControl.cpp:1839-1840`（直接搬）、`:1879-1891`（只有 P／I／D 乘 0.1） | 韌體行為是原始碼明確；「舊值原封不動搬是否合理」與物理上應乘的倍率是工程分析。兩機原廠值為 0 時沒有影響 | 遇到非 0 舊值時，照物理推導還是照韌體行為換算，**需使用者決定**（parameter_version_map §11 #5）；決定前不換算 |
| N-12 | HIL 映像 C8／O1 沒有 QAUTOTUNE（§0.2 第 7 點、V3-02） | parameter_version_map §11 #2；official_docs_notes C7；quadplane_tuning_rules §6 #6；`ArduPlane/qautotune.h:11` | 依據是編譯條件與 build 目錄；O1 映像與 build 目錄是否同一份（sha256）沒核對；板上內嵌 defaults、QUICKTUNE 在板上能不能用，都沒讀板確認 | 先離線比對 O1／C8 映像與 build 目錄的 sha256；要讀板就要開埠，依 CLAUDE#1 每次當次同意（見 §4 U-6） |
| N-13 | DOC-TIPS 說 Step 10 用 QuickTune（Lua 腳本）比遙控器手調或 AUTOTUNE 好；DOC-TP Step 10 是先手調、自動調參放 Step 12 | official_docs_notes C15；[DOC-TIPS](https://ardupilot.org/plane/docs/quadplane-reliability.html#tips-for-improving-quadplane-safe-operation)、[DOC-TP Step 10](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；NotebookLM 第九輪 [P1#23]、[P1#22] | 官方頁之間的說法不同，沒有飛行證據說哪條路對 4+1 比較好；本專案 HIL 板只有內建 QUICKTUNE（N-12），實機能不能跑、何時跑由使用者決定 | 同一機體在 SITL 比較「Step 10 手調後再 QUICKTUNE」與「Step 10 直接 QUICKTUNE」的全表差異與 `PIQR`／`PIQP` 步階；上 HIL／實機前問使用者 |
| N-14 | DOC-QT 說可以先不做 notch 就跑 QUICKTUNE 取得初步調參（懸停不穩時去看手調那一節），之後設濾波再重調；DOC-TP Step 10 的前提是 notch 已設好 | official_docs_notes C16；[DOC-QT](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)、[DOC-TP Step 10](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；[P1#24]、[P6#9]；第九輪 §4 E2（NotebookLM 把這句讀錯） | 官方提供的替代路徑，沒有說適用哪類機體；先不做 notch 時 QUICKTUNE 會依 `INS_GYRO_FILTER` 一起動 PID 濾波（[P6#18]），濾波與增益會一起變（規則檔 R4） | SITL 只能驗流程：notch 前後各跑一次 QUICKTUNE，比較增益與 `Q_A_RAT_*_FLT*` 的差、濾後頻譜與 `RATE` 追蹤；結構模態要實機 |

### 3.8 V7｜Quad VTOL Fixed Wing PID Tuning Tutorial（`sqXzf9jb9SQ`，2026-11-03 補登）

條目內容在 `video_notes.md` §10；這支沒有兩輪核對，條目是 2026-11-03 直接對原始 ASR 寫成（字幕未存檔）。

| ID | 時間 | 官方對照 | 待驗證假說 | 一句話（主張；為何未驗證） |
|---|---|---|---|---|
| V7-01 | [00:20](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=20s) | 部分 | 是 | 首飛解鎖後先小推油門、左右與俯仰各打一次，看機體傾向是否跟著桿向，對了才起飛；作者說的「回饋」具體檢查什麼要看畫面，字幕無法確認。官方的對應是 Step 4 的馬達編號／轉向／frame 檢查與 Step 5 的首飛程序，沒有帶槳在地面打桿這一步。 |
| V7-03 | [01:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s) | 衝突 | 是 | 大翼展、剛性差（3D 列印）的機體 D 太高會高頻抖，很多大型機 D 調成零；官方 Step 10 是 D 加到振盪再退、notch 設好後 D 常可比預設大很多，方向相反。【推論】兩者可能都對（沒做 notch、結構共振沒處理時 D 只能壓低）；影片沒提 notch，機體與韌體不明，沒有 log。 |

---

## 4. 待使用者補的來源

下列來源代理**不自行取得**（付費、需要登入或會員、需要開埠讀板，或要使用者自己判斷），需要時請使用者決定是否提供。U-4 已於 2026-10-26 完成，留在表內作紀錄；第二輪仍核不到的部分另列 U-8。

| # | 來源 | 為什麼有用 | 為什麼代理不取得／目前狀態 |
|---|---|---|---|
| U-1 | Chris Rosser 的 Patreon「Complete ArduPilot PDF Tuning Guide」（https://www.patreon.com/posts/ardupilot-tuning-122779873；六支影片的說明欄都連到） | 影片系列的書面版，可能有影片沒唸出來的數值與步驟 | Patreon 貼文，可能需要會員或付費；**沒有開啟**，內容無法取得 |
| U-2 | AOS RC 付費課程〈ArduPilot Tuning for Multicopters〉（https://aos-rc.thinkific.com/products/courses/ardupilot-tuning-for-multicopters；介紹頁 https://www.aos-rc.com/course/ardupilot-tuning） | 作者明說大機方法、D_FF、PID 濾波器、大機的加速度上限算法在課程裡（[VID-3 25:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1553s)、[VID-5 01:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s)） | 付費內容，不取得；即使取得也仍是 ArduCopter 的方法 |
| U-3 | 影片畫面（Mission Planner 畫面、作者的 log 圖、Filter Review／PID Review 截圖） | 字幕沒唸出來的數值與判讀圖 | 本次只取字幕；要不要用畫面、怎麼用，請使用者決定 |
| U-4 | 字幕的逐字核對 | 六支都只有 ASR，參數名多處走樣 | **已完成（2026-10-26 第二輪）**：在瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕，對 261 條條目逐條核對（字幕全文依著作權規則未存檔，核完已清掉頁內暫存、關閉分頁）。結果（通過／修正／剔除）：V1 31／15／0、V2 45／22／0、V3 33／16／0、V4 8／27／0、V5 21／27／0、V6 8／8／0，合計 146／115／0。修正多半是時間戳（起點或終點和字幕差超過 15 秒）、作者原意的歸屬或語氣，以及依數字政策拿掉作者設定的數值；各條判定與理由在 `video_notes.md` 該條「字幕核對」欄。V1 08:39–09:08 的爭議已判定（那段只有 Patreon PDF 宣傳，V1-09 起點 09:08 正確），不用再覆核。之後要重驗，得重新在瀏覽器讀播放器字幕，或由使用者在 YouTube 開字幕面板自己看。仍無法核對的部分見 U-8 |
| U-5 | 要調的那架實機的資料：完整韌體版本、全表 `.param`、含 QSTABILIZE 與 QHOVER 的 `.BIN`、構型確認（是否非傾轉、非尾坐的 4+1）、起飛重量與槳 | 沒有這些，顧問不產生分析結論、不給參數修改（見 `pid_advisor/README.md`） | 只有使用者手上有；目前只有未確認的候選資料（PRJ-CAND） |
| U-6 | HIL 板 C8／O1 映像實際內嵌的 defaults、陷波器數量（`HAL_INS_NUM_HARMONIC_NOTCH_FILTERS`）、實際參數集 | 確認 HIL 板上哪些參數存在、預設是什麼 | 要開序列埠讀板，依 CLAUDE#1 必須當次取得使用者同意；本次沒做 |
| U-7 | 機體廠商（Pioneer／Hero）的調參或交機文件，如果有的話 | 原廠調參的依據與限制 | 不知道是否存在；原廠參數檔只是差異檔（PRJ-VENDOR-P／H） |
| U-8 | 第二輪字幕核對仍無法核對的部分：影片畫面上的數值、ASR 聽錯或作者沒拼出的參數名、作者口誤、第二輪沒判定的點 | 這些是條目裡剩下的推定；核對後才能把推定改成確認 | 字幕本身解決不了：(1) 影片畫面（Mission Planner 設定頁、log 曲線、頻譜圖、方塊圖）沒有看，畫面上的數值、勾選與曲線無法核對（同 U-3，要不要用畫面由使用者決定）；(2) ASR 聽錯或作者沒拼出的參數名，第二輪只能確認推定和 ASR 文字對得上，名字本身仍是推定（各條「ASR 註記」），例如 V4 的 `PSC_ACCZ_*`、`PSC_VELZ_*`、`PSC_POSZ_P`、PIDA、CTUN.DCRt／CRt、DAlt／Alt，V5 的 `LOIT_ACC_MAX`（V5-25），V2 的 `INS_LOG_BAT_CNT`／`INS_LOG_BAT_MASK`（從 MP FFT Setup 頁欄位名推定，V2-02、V2-03）、HMNCS「開前三個諧波」（V2-08）、MP 版本 1.3.82（V2-17）、FFT 點數（V2-22）；(3) 作者口誤只能依上下文判定（V4-32、V5-44，第二輪確認推定成立）；(4) 第二輪留下、沒有判定的點：V3-47 的結束點、V3-36／V3-37 的時間重疊、V2-28 官方那一側沒重查、V2-46 的陷波更新率、V4-18 官方「不要調高」是否涵蓋 D、V4-34 的示範機、V5-25 的實際作用。細節見 `video_notes.md` §2.4；(2)–(4) 要靠 874611a 原始碼對照或 SITL 實測，不能靠再聽一次字幕 |

---

## 5. 可以之後再擷取的公開來源（本次沒讀）

這些是公開資料，下一輪研究可以抓，不需要使用者提供；在讀到之前，知識庫不推論它們的內容。

- DOC-OV 內嵌的兩支 YouTube 影片（`l03SioQ9ySg`、`sDd4VOpOnnA`）。
- DOC-TP 頁上的 5 張圖。
- DOC-TP、DOC-OV、DOC-QP、DOC-TR 連出的官方子頁：陷波濾波（Notch filtering）、QuickTune 與 VTOL QuickTune 腳本說明（VTOL QUICKTUNE 頁 2026-11-03 已經由 NotebookLM 文字層讀了指定段落，登錄為 DOC-QT；HTML／rst、wiki commit 與 GitHub 上的 VTOL-quicktune.md 仍沒讀）、QAUTOTUNE 模式、馬達推力縮放、First Flight and VTOL Tuning 入口頁、Assisted Fixed-Wing Flight、參數改名總表（common-param-name-changes）、Mission Planner 的 log 下載與分析頁、Plane 的 level 與羅盤校正、羅盤干擾診斷、Copter 馬達測試頁、ArduPilot WebTools（PID Review、Filter Review）說明。
- ArduPlane 4.7 的 release notes（改名的官方說明），以及 V4.7.2 stable／beta 參數頁。
- 4.7.1 的 `GCS_Param.cpp`（舊名 `PARAM_SET` 是否被拒收），以及 latest master 的參數預設值。
- 作者的免費播放清單 https://www.youtube.com/playlist?list=PLFPBjpbd5xKSGFJfuQJBPWOm-sGv0VxD1 ：本次只擷取 6 支，播放清單有沒有其他集數**沒有列舉**。
- PRJ-HANDOFF 記載的 Pioneer 4.7.1 出廠全表備份（aeroplan 唯讀）：存在但本次沒讀；只能代表那顆 Cube Orange+ 的出廠狀態，不代表實機現況。
