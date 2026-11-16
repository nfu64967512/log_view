# QuadPlane 4+1 調參規則：顧問的工作守則與判讀規則

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

| 項目 | 內容 |
|---|---|
| 用途 | 離線 PID 調參顧問判斷「問題在哪一層、能不能動 PID、先查什麼、什麼時候停」的依據。每條規則都附出處；**不放任何 PID 數值建議或初值**，只放方法、判讀與停損條件。數值與名稱換算看同目錄的 `parameter_version_map.md`，逐條經驗看 [`experience_table.md`](experience_table.md)，工作流程看 [`docs/pid_advisor.md`](../../docs/pid_advisor.md)。 |
| 資料來源與擷取日期 | 全部擷取於 **2026-10-26**：(1) Chris Rosser〈Complete ArduPilot Tuning Guide (ArduCopter)〉系列 6 支影片的英文**自動字幕**（ASR）：本檔引用的是 [`video_notes.md`](video_notes.md) 的條目與時間戳（第一輪依擷取代理的轉述筆記寫成；**第二輪 2026-10-26 已在瀏覽器頁內對原始 ASR 字幕逐條核對**，字幕未存檔；轉述筆記已不保留、不當出處）；(2) ArduPilot Plane 官方文件 5 頁（見 §0.2，CC BY-SA 3.0）；(3) 874611a 唯讀原始碼樹（本檔直接引 `檔:行`）與改名對照（4.6.3、4.7.1 → 874611a，見 `parameter_version_map.md`）。原始碼研究資料已搬進 repo 的 [`data/`](data/README.md)：S1 內迴圈／馬達／濾波（[`data/S1.md`](data/S1.md)、`data/S1.json`）、S2 位置控制／轉換（[`data/S2.md`](data/S2.md)、`data/S2.json`）、S3 Log 結構（[`data/S3.md`](data/S3.md)、`data/S3.json`）、改名紀錄（[`data/renames.md`](data/renames.md)、`data/renames.json`；舊稿稱 `ver/renames.json`）與 `data/pmap_final.json`。這些檔內若出現 `…/scratchpad/…` 路徑，是產生當天的暫存位置、已不存在；要重驗請照「檔名:行號」回原始碼。本檔的行號一律直接指 874611a 原始碼。**2026-11-03 補登**：V7（Han_Fpv 的 QuadPlane 短片，`video_notes.md` §10，沒有兩輪核對）與官方 QT、TIPS、BQ 三頁的指定段落（NotebookLM 文字層，`official_docs_notes.md` §1.7），見 §0.2。 |
| 版本範圍 | 判讀以 **ArduPlane V4.8.0-dev `874611aa`** 為準（上游基底 `85d417ee`＝2026-04-06 master，加 AeroPlan 機體 preset 補丁；補丁只動 SITL／SIMState／Arming／腳本，沒有動控制器檔案）。與 4.6.3、4.7.1 的差異見 §0.3。 |
| 狀態 | **框架 v0，未用任何實機或 HIL 飛行資料驗證**。機型「一般 4+1、非尾坐、非傾轉」是工作假設，待使用者確認。標【推論】【待驗證】的條目是讀原始碼或依原理推得、沒有飛行證據；影片內容只來自 ASR 字幕、沒有看畫面，條目和字幕的一致性第二輪（2026-10-26）已在瀏覽器頁內對原始 ASR 字幕逐條核對（261 條：通過 146、修正 115、剔除 0；`video_notes.md` §2.4），本檔引用的時間戳已同步到核對後的條目起點；官方子頁（Notch Filtering、QAUTOTUNE、QLoiter、Assisted Fixed-Wing Flight）沒有讀，QUICKTUNE 只讀了指定段落（2026-11-03，§6 #4）。V7 的條目沒有兩輪核對（§6 #10）。 |
| 著作權 | 影片內容一律是整理者的轉述＋時間戳，**沒有影片原文引句**。字幕全文**沒有存成任何檔案**（第一輪擷取與第二輪核對都只在瀏覽器頁內讀，核完即清掉頁內暫存；例外：V7 的整份 ASR 曾經在第九輪原始紀錄 `nlm/pid_advisor_round9/raw/P5.json` 裡，2026-11-03 已遮蔽，推送前也改寫了本地 commit，遮蔽前的版本不在任何分支的歷史裡）；擷取代理的繁中轉述筆記已不保留，影片內容的出處一律是影片連結＋時間戳（對應 `video_notes.md` 的條目）。之後要再重驗，得重新在瀏覽器讀播放器字幕，或由使用者在 YouTube 開字幕面板自己看（`source_registry.md` U-4）。官方文件以轉述為主，極少數英文短引註明頁面與章節（CC BY-SA 3.0，© ArduPilot Dev Team）。 |
| 相關檔 | 同目錄：[`source_registry.md`](source_registry.md)（來源登錄）、[`video_notes.md`](video_notes.md)（逐條影片筆記）、[`official_docs_notes.md`](official_docs_notes.md)（官方文件筆記）、[`experience_table.md`](experience_table.md)（經驗知識表）、`parameter_version_map.md`（參數版本對照）。 |

---

## 0. 讀這份檔之前

### 0.1 出處標記與證據層級

- 影片：`V<集>-<條>` 加時間戳連結（`&t=秒數s`）。條目編號對應各影片筆記的條目 id。
- 官方：`TP`、`OV`、`QP`、`TR`、`PL` 加錨點連結（見 §0.2）；2026-11-03 起另有 `QT`、`TIPS`、`BQ`（只有 NotebookLM 文字層，沒有 wiki commit）。
- 原始碼：`檔名:行號`，路徑相對 874611a 樹根（`//wsl.localhost/Ubuntu-22.04/home/windows-wsl/ardupilot-airframe`）。
- 影片時間戳一律是 `video_notes.md` 該條目第二輪核對後的起點（第二輪以 15 秒為容許誤差，見 `video_notes.md` §0）。例外：V7（2026-11-03 補登）沒有兩輪核對，時間戳取自 YouTube 轉錄稿面板的段落起點，引用它的〔作者〕也沒有經過第二輪核對。
- 每條主張標證據層級：**〔作者〕**＝影片作者明確說明（含意見；2026-10-26 第二輪已對原始 ASR 字幕逐條核對）；**〔官方〕**＝官方文件明確寫的要求或建議；**〔原理〕**＝一般控制原理；**〔工程〕**＝本專案工程建議（不是作者也不是官方說的）；**〔待驗證〕**＝推論或尚無飛行證據。原始碼讀到的事實標 **〔874611a〕**。

### 0.2 來源一覽

| 代號 | 來源 | 版本／取得 |
|---|---|---|
| V1 | [Part 1 – Hardware and Setup](https://www.youtube.com/watch?v=4pkSnBqA_m4)（2025-02-21，35:46） | ASR 字幕 |
| V2 | [Part 2 – Gyro Filters](https://www.youtube.com/watch?v=qiA7bCsXBFg)（2025-03-07，51:48） | ASR 字幕 |
| V3 | [Part 3 – PIDs](https://www.youtube.com/watch?v=9laDDE3tv-g)（2025-03-18，34:09） | ASR 字幕 |
| V4 | [Part 4 – Throttle Controller](https://www.youtube.com/watch?v=PTUjHXT0M4Q)（2025-04-07，14:21） | ASR 字幕 |
| V5 | [Part 5 – Autonomous Navigation](https://www.youtube.com/watch?v=oG2sWS6ig0M)（2025-04-25，25:17） | ASR 字幕 |
| V6 | [Ardupilot tuning course for Multicopters](https://www.youtube.com/watch?v=nIgLfvyRhKk)（2025-06-17，課程宣傳片） | ASR 字幕；只有課綱、沒有步驟或數值 |
| TP | [Tuning Process Instructions](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) | rst commit `00305d7f49`（2026-09-11） |
| OV | [QuadPlane VTOL Tuning Overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html) | rst commit `f17043f60f` |
| QP | [QuadPlane Parameter setup](https://ardupilot.org/plane/docs/quadplane-parameters.html) | rst commit `c2c2d03123` |
| TR | [Transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html) | rst commit `d5e84012e9` |
| PL | [Complete Parameter List](https://ardupilot.org/plane/docs/parameters.html) | latest V4.8.0-dev（與 874611a 不完全同版） |
| V7 | [Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot)](https://www.youtube.com/watch?v=sqXzf9jb9SQ)（Han_Fpv，2026-04-15，2:17；**不屬 Rosser 系列**，2026-11-03 補登） | ASR 字幕；QuadPlane，但機體、韌體、槳徑不明；D 的說法只當 A／B 層的待驗證線索，其餘只當旁證（`video_notes.md` §10） |
| QT | [VTOL QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html) | 2026-11-03 補登：只有 NotebookLM 文字層的指定段落，沒有 wiki commit（`official_docs_notes.md` §1.7） |
| TIPS | [Tips for Improving QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html) | 同 QT |
| BQ | [Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html) | 同 QT |

影片作者自己把整個系列限定在**約 8 吋槳以下的業餘多旋翼**，大機與商用機的作法放在付費課程（本知識庫沒有取得）[V1-01 1:57](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s) [V4-03 1:04](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s) [V5-02 1:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s)。Pioneer（22 吋升力槳）與 Hero（15 吋）都在這個範圍外，所以影片只當方法參考；QuadPlane 的主幹一律以官方 TP 為準（TP 的初值表本身依槳徑分級到 20–30 吋，但 `INS_GYRO_FILTER` 那一行最大只列到 20 吋，見 §2 #3）[TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)。

V7 是另一位作者的 QuadPlane 短片（2026-11-03 補登）：比 Rosser 系列更接近本專案機型，但只有 2 分多鐘、沒有 log，機體與韌體不明，所以它對 D 的說法只當 A 層（剛性、結構共振）與 B 層（notch）的待驗證線索，其餘只當旁證；它對 D 的說法和 TP Step 10 方向相反（§1 A、B 層，`official_docs_notes.md` §4.2 V16）。QT、TIPS 兩頁和 TP 有兩處說法不同（`official_docs_notes.md` §4.1 C15、C16），本檔主流程仍照 TP，見 §2 #10、#12 與 R13。

### 0.3 版本差異（會改變判讀的部分）

| 項目 | 4.6.3（原廠參數檔） | 4.7.1（Pioneer 出廠，`dbe79216`） | 874611a（本專案 HIL／SITL） |
|---|---|---|---|
| 位置控制器參數名 | 舊名：`Q_P_POSZ_P`、`Q_P_VELZ_*`、`Q_P_ACCZ_*`、`Q_P_VELXY_*`、`Q_P_POSXY_P`、`Q_P_JERK_Z/_XY` | 新名 `Q_P_D_*`、`Q_P_NE_*`；jerk 是 `Q_P_D_JERK`／`Q_P_NE_JERK` | 新名同 4.7.1，但 jerk 是 **`Q_P_JERK_D`／`Q_P_JERK_NE`**（`libraries/AC_AttitudeControl/AC_PosControl.cpp:136`、`:145`） |
| 垂直加速度增益尺度 | `Q_P_ACCZ_P/I/D` | `Q_P_D_ACC_P/I/D`＝舊值 ×0.1（IMAX ×0.001） | 同 4.7.1（`AC_PosControl.cpp:1879-1891`、`:1913-1917`） |
| 角度與角加速度單位 | `Q_ANGLE_MAX` cdeg；`Q_A_ACCEL_*_MAX` cdeg/s²；`Q_A_SLEW_YAW` cdeg/s | `Q_A_ANGLE_MAX` deg；`Q_A_ACC_*_MAX` deg/s²；`Q_A_RATE_WPY_MAX` deg/s | 同 4.7.1（`AC_AttitudeControl.cpp:1156-1191` 轉換） |
| Loiter／WP 單位 | cm、cm/s、cm/s² | `_M`／`_MS` 後綴，m 系 | 同 4.7.1 |
| 自動換算 | — | 只在**開機時從 EEPROM 舊 key** 轉一次；用 `.param` 依名字寫入、`PARAM_SET`、SITL `--defaults` 都**不換算**，舊名被拒或靜默略過 | 同 4.7.1（`parameter_version_map.md` §4.2、§4.5；`libraries/AP_Param/AP_Param.cpp:1991-1996`、`libraries/GCS_MAVLink/GCS_Param.cpp:279-283`） |
| `Q_A_INPUT_TC` 的 Plane 預設 | 較大 | 改小 | 同 4.7.1；Hero 原廠檔沒寫這行 ⇒ 真機與 874611a 板上手感預設不同 |
| QAUTOTUNE | 依編譯 | 依編譯 | **只有 SITL 編入**（`ArduPlane/qautotune.h:10-12`）；HIL 板映像只有內建 QUICKTUNE（`QWIK_*`）——依據是唯讀樹 `build/` 目錄的目的檔，現役映像是否同一份沒核對，板上能不能用要讀板確認（`official_docs_notes.md` §4.1 C7） |
| HIL 板 IMU | — | — | SimOnHW 用模擬 IMU（`libraries/AP_InertialSensor/AP_InertialSensor.cpp:1211-1216`）：HIL 上的頻譜、陷波、振動結論只代表模擬雜訊模型 |
| 程式碼新舊 | 最舊 | 2026-08 stable，**比 874611a 新** | 2026-04 master 基底；另有 spool-up、Loiter 煞停計時、TECS 最小油門的行為差異（`parameter_version_map.md` §9.2） |

官方文件和 874611a 對不上的地方（依 `official_docs_notes.md` §0、§4.1 C4、C5；名稱存在與否以 874611a 原始碼為準）〔874611a〕：

- latest 參數頁或 TP 才有的名字：`Q_P_NE_JERK`／`Q_P_D_JERK`（TP Step 13；874611a 是 `Q_P_JERK_NE`／`Q_P_JERK_D`，`AC_PosControl.cpp:136`、`:145`）、`INS_HNTCH_ESCMSK`、`RLL2SRV_ACCEL`、`PTCH2SRV_ACCEL`。參數頁本身也說它可能列出還沒進 stable 的參數。
- OV 頁的舊名：`Q_P_POSZ_P`（874611a 是 `Q_P_D_POS_P`）；`Q_YAW_RATE_MAX` 則是 **4.6.3、4.7.1、874611a 三版都沒有**的參數——2022-07 的參數轉換就把它的 index 25 搬到 `Q_PLT_Y_RATE`，原始碼只剩孤兒的 `@Param` 註解（874611a：註解 `ArduPlane/quadplane.cpp:106-114`、`Q_PLT_Y_*` 子群組 `:477-499`、轉換 `:643-644`；4.6.3／4.7.1 的對應行號見 `official_docs_notes.md` §0）。V4.6.3、V4.7.1、latest 參數頁都照註解列出這個名字，所以「參數頁有」不等於「韌體有」。
- OV §Altitude Tuning 的垂直加速度段：wiki commit `f17043f60f` 只把 `Q_P_ACCZ_*` 改名成 `Q_P_D_ACC_*`，**舉例數字沒有跟著換尺度**，仍是改名前的尺度，套到 874611a 會比韌體預設大一個數量級、直接違反同段「不要調高」，所以不用（依該 commit 的 diff，`official_docs_notes.md` §4.1 C4）。但 **P:I＝1:2 這個比例和尺度無關**：升級換算的 ×0.1 同時乘在 P 與 I 上（`libraries/AC_AttitudeControl/AC_PosControl.cpp:1877-1891`），OV 與 TP Step 7 都是 1:2〔官方原文〕。874611a 的 Plane 預設 P:I 本身不是 1:2、約 0.3:1（`AC_PosControl.cpp:18-19`）〔韌體預設，不是建議值〕，所以第一次照 Step 7 設定後比例會改變；OV 的「should never be increased」是相對韌體預設、還是相對 Step 7 設定後的值，頁面沒說【待驗證】[OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)。

### 0.4 數字政策（2026-10-26 起；與 `video_notes.md` §0 同一套）

- **官方文件**的數值、範圍、公式（例如 PID 的 FLTD＝`INS_GYRO_FILTER`/2、依懸停值設 `Q_P_D_ACC_*` 的公式、依槳徑的 `INS_GYRO_FILTER` 起點）可以記錄，一律標「官方文件原文」，頁面與 wiki commit 見 §0.2（全參數表沒有 wiki commit，以 2026-10-26 的 latest 頁為準）：這是**官方給的起點／公式，不是本專案的建議值**；套用前要確認目標韌體版本與機體。本檔簡寫成〔官方原文〕。
- **影片作者**設定的 PID／濾波／限制數值**不記數字**，只記方法與比例關係的做法；作者判讀用的經驗門檻（例如 -50 dB、CompassMot 30 %／60 %）可以記，但要標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」。本檔沒有引用作者的數值或門檻；要用請回 `video_notes.md` 看該條的標示。
- **874611a 原始碼**的預設值、範圍、單位可以記（附檔名:行號），標「韌體預設，不是建議值」，簡寫〔韌體預設〕。SITL 疊層、board 層、HIL 內嵌預設檔、原廠參數檔裡的值是本專案現況的描述，也不是建議值。
- 本檔任何地方都**不提出「本專案建議值」**；〔工程〕只談方法、流程與驗證，不含數值。數值只能在有實機 Log 之後、經 change_proposal 由使用者批准（R16）。

---

## 1. 控制分層 A–I

先判斷問題在哪一層，再決定要不要動 PID。每層的格式：管什麼／典型症狀／要看的 Log／相關參數（874611a 名）／和相鄰層怎麼區分／依據。
Log 欄位以 874611a 的定義為準（欄位、單位、寫入條件與行號見 `parameter_version_map.md` §7）；實際 log 一律以檔內 FMT 為準。

### A. 機械、動力、量測基礎

- **管什麼**：升力馬達、槳、ESC、電池與推力線性度；馬達編號、轉向、frame；重心與馬達對正；機架與機翼剛性；飛控安裝與振動；羅盤、GPS 與加速度計校正。不是控制器，但所有控制層都建在它上面。官方說預設 VTOL PID 應該能讓多數機架一開始受控懸停，**前提**是馬達機構安裝、對正正確且 ESC 已校準〔官方〕[OV#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)。
- **典型症狀**：
  - 學到的懸停推力明顯高於官方給的正常範圍（約 0.3–0.6〔官方原文，TP Step 7；是官方的參考範圍，不是本專案的判準〕）⇒ 推力不足、機身或機翼擋槳流、或 yaw bias 過大〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)。
  - 無風、無桿量懸停時 `RATE.YOut` 長期大於 0.1（官方門檻〔官方原文，TP Step 8〕）⇒ 航向不對稱，要修機構（馬達偏斜、推力下機翼扭轉），不是增益問題；後果包括轉換中失去航向或 roll／pitch 穩定〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)。
  - 某顆升力馬達長期貼上限或下限、各馬達 `ESC.RPM` 差異大、I 長期接近 IMAX。
  - `VIBE` 高、`VIBE.Clip` 持續增加；個別（一個或幾個）ESC 通道的轉速出現尖銳突波、其他通道正常（作者說代表那個輸出腳位有衝突，例子是 DMA 衝突）[V2-20 11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s)。
  - 大翼展、剛性不足（例如 3D 列印）的機體，D 太高就高頻抖；V7 的作者說很多大型機因此把 D 調成零〔作者〕[V7-03 1:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)。這是 A 層（結構模態被 D 放大）的線索，不是 D 的調法：官方 Step 10 的 D 是加到振盪再退，notch 好後常比預設大很多（見 B 層、§2 #10）【待驗證】。
  - 離地瞬間快速偏航或翻覆 ⇒ frame type、馬達編號或轉向錯〔官方〕[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight) [V1-34 27:31](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1651s)。
  - 電壓下陷時 `QTUN.ThO` 隨電壓漂移 ⇒ 推力曲線或電壓補償不對；官方說電壓下陷在 QuadPlane 很常見，推力曲線不線性就調不好〔官方〕[TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)。
- **Log**：`VIBE`（VibeX/Y/Z、Clip）、`IMU`（EG、EA、GHz）、`RCOU`（升力馬達通道要從 `SERVOn_FUNCTION` 33–36 確認。874611a Plane 預設 SERVO1–4 是副翼、升降舵、前推、方向舵（`ArduPlane/Parameters.cpp:1358-1361`），QuadPlane 的 Motor1–n 預設從 SERVO5 起（`ArduPlane/quadplane.cpp:666-672`）〔韌體預設〕，**實機以讀回的全表為準**；專案紀錄的原廠 4.6.3 參數檔：Pioneer SERVO1／5 副翼（4）、SERVO2／6 升降舵（19）、SERVO3 前推（70）、SERVO4 方向舵（21）；Hero SERVO1／5 副翼、**SERVO2 V 尾左（79）**、SERVO3 前推、**SERVO4 V 尾右（80）**；兩機升力馬達都在 SERVO9–12（33–36）〔專案紀錄，未經使用者確認；aeroplan `runs/artifacts/AIRFRAME_PARAMS/vendor/Pioneer_VTOL_V4.6.3.param:249-258`、`Hero_VTOL_V4.6.3.param:130-141`，唯讀〕）、`MOTB`（LiftMax、BatVolt、ThLimit、ThrAvMx、ThrOut、FailFlags）、`BAT`（Volt、VoltR、Curr、Res）、`ESC`（RPM、Err、Temp）、`QTUN.ThH`／`ThO`、`RATE.YOut`、`MAG`、`XKF4.SM`、`ERR`（Subsys 25 `THRUST_LOSS_CHECK`）、`MSG`（「Potential VTOL Thrust Loss」，`ArduPlane/quadplane.cpp:4955-4970`）。
- **參數**：`Q_FRAME_CLASS`、`Q_FRAME_TYPE`、`SERVOn_FUNCTION`、`Q_M_PWM_TYPE`、`Q_M_PWM_MIN`／`MAX`、`Q_M_SPIN_ARM`／`MIN`／`MAX`、`Q_M_THST_EXPO`、`Q_M_THST_HOVER`、`Q_M_HOVER_LEARN`、`Q_M_BAT_IDX`、`Q_M_BAT_VOLT_MAX`／`MIN`、`Q_M_BAT_CURR_MAX`、`Q_M_OPTIONS`、`Q_M_YAW_HEADROOM`、`Q_ESC_CAL`、`AHRS_ORIENTATION`、`INS_ACCOFFS_*`、`Q_TRIM_PITCH`。
- **和相鄰層怎麼區分**：A 層問題**換增益還在**，而且和油門、電壓、轉速、航向或重量有關，常表現成穩態偏差、不對稱或固定頻率的峰；控制層問題通常隨增益改變。動任何增益前，先看懸停段的穩態 I、`RATE.YOut`、各升力馬達 `RCOU` 分配與 `ESC.RPM` 一致性（見 §3 R2）。與 B 層的分界：頻率固定、不隨轉速移動的峰是結構共振（A 的根因），濾波只能壓、不能修；減振座太軟也屬 A [V2-31 18:47](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1127s) [TP#using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)。
- **HIL／SITL 注意**：HIL 沒有真的 ESC、馬達與振動；馬達順序、ESC、羅盤、加速度計校正只對實機有意義〔工程〕。
- **依據**：預設 PID 能受控懸停的前提〔官方〕[OV#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)；電池、推力曲線與電壓補償〔官方〕[TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)；馬達編號、轉向與 frame〔官方〕[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)；懸停推力正常範圍〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)；yaw bias 是機構問題〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)；推力損失偵測〔874611a〕`ArduPlane/quadplane.cpp:4955-4970`；個別 ESC 通道突波與 DMA 衝突的例子〔作者〕[V2-20 11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s)；剛性差的大翼展機 D 高就高頻抖〔作者，V7，待驗證〕[V7-03 1:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)，機架或酬載座太軟是自動調參失敗原因之一〔官方〕[TP#using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)。

### B. 濾波

- **管什麼**：陀螺低通 `INS_GYRO_FILTER`、harmonic notch（`INS_HNTCH_*`、`INS_HNTC2_*`、`INS_HNTC3_*`）、機上 FFT（`FFT_*`）、PID 內的目標／誤差／D 濾波（`Q_A_RAT_*_FLTT`／`FLTE`／`FLTD`）與陷波（`*_NTF`／`*_NEF`）。目的是把振動從控制訊號拿掉，代價是相位延遲。
  - 874611a 的處理鏈：原始陀螺 → 陷波 #1 → #2 → #3 → `INS_GYRO_FILTER` 低通 → 角速度迴圈；陷波預設只在主 IMU（`libraries/AP_InertialSensor/AP_InertialSensor_Backend.cpp:219-265`）〔874611a〕。
- **典型症狀**：D 項高頻雜訊大、升力馬達輸出高頻抖、馬達發燙、振盪頻率高且跟著轉速走（濾波不足）；反過來，濾波過重會讓延遲增加、rate 增益上限變低、出現較低頻的晃動。作者也把「濾波延遲太大」列為 rate 振盪的可能原因之一 [V3-28 20:19](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1219s)。
- **Log**：`ISBH`／`ISBD`（批次取樣；濾前、濾後要兩份）、`FTN`／`FTNS`、`FCN`／`FCNS`（NF＝作用中的陷波數、CF＝中心頻率）、`FTN1`／`FTN2`（機上 FFT）、`IMU.GHz`、`ESC.RPM`、`PIQx.D`、`RATE`。原始 `GYR` 要另飛一趟，不和批次取樣放同一趟（見 R4 附註）。
- **參數**：`INS_GYRO_FILTER`、`INS_ACCEL_FILTER`、`INS_HNTCH_ENABLE`、`INS_HNTC2_ENABLE`、`INS_HNTC3_ENABLE`、`INS_LOG_BAT_MASK`、`INS_LOG_BAT_CNT`、`INS_LOG_BAT_OPT`、`INS_RAW_LOG_OPT`、`LOG_BITMASK`、`FFT_ENABLE`、`RPM1_TYPE`、`SERVO_BLH_BDMASK`、`SERVO_BLH_POLES`、`INS_FAST_SAMPLE`、`INS_GYRO_RATE`、`Q_A_RAT_*_FLTT`／`FLTE`／`FLTD`／`NTF`／`NEF`。A8 參數名清單是 `Q_ENABLE=1`、各 ENABLE 為 0 時讀回的：`INS_HNTCH_*`／`INS_HNTC2_*` 的子參數（如 `INS_HNTCH_MODE`）、`FFT_*`（除 `FFT_ENABLE`）、`RPM1_*`（除 `RPM1_TYPE`）、`SERVO_BLH_*`、`QWIK_*`（除 `QWIK_ENABLE`）不在清單裡，**不在清單不等於韌體沒有**；是否編進 HIL 板映像要讀板上全表確認。
- **874611a 特有**：
  - 油門型陷波只看 **VTOL 升力馬達**的推力輸出（`libraries/AP_Vehicle/AP_Vehicle.cpp:813-837`）；`INS_HNTCH_MODE` 預設 1（油門）但 `REF` 預設 0，實際效果是**固定頻率**陷波（`AP_Vehicle.cpp:850-855`）〔874611a〕。
  - **沒有 `INS_HNTCH_ESCMSK`**（官方 latest 參數頁有）：ESC 遙測模式的平均會含所有回報轉速的 ESC，前推若也回報、懸停時又停轉，會拉低平均〔874611a〕【讀碼推論，待驗證；作者只說優先用 ESC 轉速驅動陷波、四顆平均有漏峰的情形，前推的部分是整理者依原始碼補的】[V2-09 4:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s) [V2-42 28:51](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1731s)。
  - 轉成固定翼後升力馬達停轉，轉速型陷波會依低頻規則停用（除非開 OPTS bit5），前推與氣動振動要另外看〔874611a〕【讀碼推論，待驗證；這是整理者在 V2-48 條目補的，不是作者的話——作者那段只講 `INS_HNTCH_FREQ` 怎麼找】[V2-48 33:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1980s)。
- **和相鄰層怎麼區分**：與 C 層：濾波問題看**頻譜與 D 項雜訊**，跟轉速、油門走；增益問題看**步階形狀與振盪頻率**，振盪落在剛體頻段。改了濾波就等於改了閉迴路延遲，rate 必須重驗（R4）。與 A 層：見 A。
- **依據**：濾波先最佳化，D 項才調得到最好；只調 P 也可能有合理表現〔官方〕[OV#filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)。低通與 PID 濾波在首飛前依槳徑給初值，harmonic notch 在 QHOVER 無振盪之後、roll／pitch 手調之前做〔官方〕[TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup) [TP#step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering) [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)。
- **notch 與 D 的依賴**（2026-11-03 補登）：官方說 notch 設好後 D 常可比預設大很多（頁面說 10 倍並不少見〔官方原文〕）[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；V7 的作者則說大翼展、剛性差的機體 D 高就高頻抖、很多大機 D 調成零 [V7-03 1:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)。【推論】兩邊可能都對：沒做 notch、結構共振（A 層）沒處理時，D 只能壓低；notch 與剛性處理好之後，D 才放得開。所以看到 D 調不上去，先查濾前頻譜的結構峰與 notch，再談 D【待驗證】。

### C. VTOL 內迴圈（rate）

- **管什麼**：`Q_A_RAT_RLL/PIT/YAW` 的 P、I、D、FF、D_FF、IMAX、SMAX、PDMX，把目標角速率轉成混控輸入（四顆升力馬達的差速與反扭矩）。官方說 `Q_A_RAT_RLL_*`、`Q_A_RAT_PIT_*` 是最重要的穩定參數〔官方〕[OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning) [QP#key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)。
  - 874611a：D 是對**濾後誤差**微分再經 FLTD，不是對量測值微分（`libraries/AC_PID/AC_PID.cpp:241-259`）；作者的概念圖畫成對量測微分，判讀 874611a 時以原始碼為準 [V3-06 4:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s)。
  - FF 與 D_FF 不在 PID 回傳值裡，另經 `set_*_ff()` 進混控器，與 PID 輸出相加後再一起乘電壓補償（`libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:473-480`、`libraries/AP_Motors/AP_MotorsMatrix.cpp:216-231`）〔874611a〕。
  - SMAX 的 Dmod 同時乘在 P 與 D（`AC_PID.cpp:273-279`），振幅大時兩者一起打折〔874611a〕。
  - **Q 模式中固定翼舵面也追同一個角速率目標**，並衰減自己的 I（`ArduPlane/Attitude.cpp:155-187`、`:218-241`）：有空速時 rate 響應是「升力馬達＋舵面」的合成〔874611a〕。
  - **Hero 是 V 尾**（原廠檔 SERVO2＝79、SERVO4＝80，見 A 層 Log）：升降舵與方向舵輸出經 V 尾混控寫到同兩片舵面，每片＝(升降舵 ± 方向舵)×`MIXING_GAIN`、再夾在 ±4500（`ArduPlane/servos.cpp:1028`、`:176-196`）〔874611a〕。所以有空速的 Q 模式段，Hero 的 pitch 舵面貢獻與方向舵輸出會互相耦合，一邊貼到上限時另一軸也被截；判讀 `PIQP`／`PIQY`、`PIDP`／`PIDY` 與舵面 `RCOU` 時要分辨是哪一軸造成的〔原理〕【工作假設：V 尾配置待使用者確認；耦合程度沒有飛行證據】。Pioneer 原廠檔是傳統尾翼（升降舵與方向舵分開）。
- **典型症狀**：急打桿後殘振、過衝與振鈴、高頻抖、反應遲鈍、yaw 追不上；以及**外觀看不出的隱藏振盪**——官方要求手調後用 `RATE`、`PIQR`、`PIQP` 找〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)。
- **Log**：`RATE`（RDes/R/ROut、PDes/P/POut、YDes/Y/YOut；主迴圈頻率、deg/s；不受 `LOG_BITMASK` 控制）、`PIQR`／`PIQP`／`PIQY`（Tar/Act/Err 是 rad/s；P/I/D/FF/DFF/Dmod/SRate/Flags；跟 ATT 頻率，預設 25 Hz）、`RCOU` 升力通道、`MOTB`、`ATSC`（任一縮放≠1 時才寫）、`PIDR`／`PIDP`（舵面）。
- **參數**：`Q_A_RAT_{RLL,PIT,YAW}_{P,I,D,FF,D_FF,IMAX,FLTT,FLTE,FLTD,SMAX,PDMX,NTF,NEF}`、`Q_A_THR_G_BOOST`、`Q_A_THR_MIX_MIN`／`MAX`／`MAN`；舵面側 `RLL_RATE_*`、`PTCH_RATE_*`。注意 `Q_A_RATE_FF_ENAB` 是輸入整形的機體角速率前饋開關（官方 Step 11 用它測穩定迴路），**不是** `Q_A_RAT_*_FF` [V3-13 8:59](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s)。
- **和相鄰層怎麼區分**：與 D 層：`RATE.R` 緊跟 `RATE.RDes` 但姿態有誤差 ⇒ 問題在 D 層或命令限制；`RATE.R` 跟不上 `RDes` ⇒ 才是 C 層（或飽和）。與 A 層：跟不上時先看 `PIQx.Flags` bit0 與 `RATE.xOut`，飽和就是權限問題（R6）。與 B 層：見 B。與 G 層：有空速的 Q 模式段同時看 `PIDR`／`PIDP` 與舵面 `RCOU`（`PIDR` 在 Q 模式可能停在舊值，要搭配 `RCOU` 看）；**Hero 看 V 尾兩個通道（SERVO2、SERVO4）的 `RCOU`**，pitch／yaw 舵面混控會耦合（見上，工作假設待使用者確認）。
- **依據**：rate 參數是最重要的穩定參數〔官方〕[OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning) [QP#key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)；手調步驟與隱藏振盪〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；D、FF、SMAX 的實作〔874611a〕`libraries/AC_PID/AC_PID.cpp:241-259`、`:273-279`，`libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:473-480`，`libraries/AP_Motors/AP_MotorsMatrix.cpp:216-231`；Q 模式舵面追 Q 角速率目標〔874611a〕`ArduPlane/Attitude.cpp:155-187`、`:218-241`；V 尾混控〔874611a〕`ArduPlane/servos.cpp:176-196`、`:1028`。

### D. VTOL 姿態與命令整形

- **管什麼**：角度 P（角度誤差 → 期望角速率）、輸入整形（命令的時間常數、角加速度與角速率上限、機體角速率前饋）、角度上限（VTOL 與固定翼兩組限制取較小者）、飛手偏航率、angle boost。
  - 874611a：`ACC_*_MAX` 非 0 時角度層是 `sqrt_controller`（小誤差近似 P、大誤差受角加速度約束），設 0 退回純 P（`libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:1335-1364`）〔874611a〕[V3-40 26:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1608s) [V3-44 29:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1774s)。
  - Q 模式的俯仰／滾轉上限取 `Q_A_ANGLE_MAX` 與固定翼限制的**較小者**，設 `Q_OPTIONS` bit14 才只看 `Q_A_ANGLE_MAX`〔官方〕[QP#attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)。
  - 轉換 POSITION1 段，Q 角度 P 依空速內插到固定翼值（`ArduPlane/quadplane.cpp:4791-4823`）〔874611a〕。
- **典型症狀**：姿態過衝或角度振盪（角度 P 太高）、遲鈍（太低或整形太柔）〔官方〕[OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)；滿桿角度比預期小（被固定翼限制或 `Q_A_ANGLE_MAX` 夾住）；大傾角時掉高（推力裕度不夠，見 E 與 R5）。
- **Log**：`ANG`（VTOL 主迴圈頻率）、`ATT`（預設 25 Hz；`AEKF` 欄位：HIL 板 AHRS_EKF_TYPE＝10 時是模擬真值）、`RATE.xDes` 的形狀（斜率被 `ACC_MAX` 限住時就是命令限制）、`QTUN.ABst`、`ATSC`。官方的客觀評估是畫 `ATT` 的 DesRoll 對 Roll、DesPitch 對 Pitch，增穩模式下實際要緊跟期望（官方頁寫「DesPit」，874611a 欄位名是 `DesPitch`）〔官方〕[OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning) [V3-42 28:14](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1694s)。
- **參數**：角度 P `Q_A_ANG_RLL_P`／`Q_A_ANG_PIT_P`／`Q_A_ANG_YAW_P`；輸入整形 `Q_A_INPUT_TC`、`Q_A_ACC_R_MAX`／`P_MAX`／`Y_MAX`、`Q_A_RATE_R_MAX`／`P_MAX`／`Y_MAX`、`Q_A_RATE_FF_ENAB`、`Q_A_ANG_LIM_TC`；角度上限 `Q_A_ANGLE_MAX`、固定翼 `ROLL_LIMIT_DEG`／`PTCH_LIM_MAX_DEG`／`PTCH_LIM_MIN_DEG`、`Q_OPTIONS` bit14、`Q_P_ANGLE_MAX`、`Q_LOIT_ANG_MAX`；飛手偏航率 `Q_PLT_Y_RATE`；`Q_A_ANGLE_BOOST`。
- **和相鄰層怎麼區分**：與 C 層見上。與 I 層：先確認 `RATE.xDes`／`ANG.Des*` 的形狀與發出的命令一致，不一致時是命令或整形的問題，不是追蹤。與 E 層：大傾角掉高先看推力裕度與 angle boost，不先動垂直增益。
- **依據**：輸入整形決定手感，可以讓很激進的調參飛起來仍溫和；QAUTOTUNE 會把 `Q_A_ACC_*_MAX` 設成量到的最大值，多數飛手會想大幅降低〔官方〕[TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)。

### E. VTOL 垂直

- **管什麼**：三層串級 `Q_P_D_POS_P`（高度誤差 → 爬升率）→ `Q_P_D_VEL_*`（爬升率 → 垂直加速度）→ `Q_P_D_ACC_*`（加速度誤差 → 正規化油門，疊在懸停油門上）〔官方〕[OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) [V4-01 2:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s)；加上懸停推力學習、推力線性化、angle boost，以及飛手限制 `Q_PILOT_SPD_UP`／`DN`、`Q_PILOT_ACCEL_Z`、`Q_P_JERK_D`。
  - 跑 Z 控制器的情形：QHOVER、QLOITER、QRTL、QLAND、AUTO／GUIDED 的 VTOL 段，**以及前轉換的 AIRSPEED_WAIT**（`ArduPlane/quadplane.cpp:1575-1602`）與回轉換煞車段（`:2436-2450`）；QSTABILIZE、QACRO 是油門直通 ⇒ 垂直增益也影響轉換〔874611a〕[V4-01 2:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s)。
  - 874611a 的 PIQA 是 NED（下為正），`RATE.ADes`／`A` 是上為正（且 FMTU 誤標 cm/s²，實為 m/s²）〔874611a〕。
  - 懸停學習的條件（`ArduPlane/quadplane.cpp:1918-1960`）：Z 控制器有在跑、垂直速度目標為 0、前推油門不高、|vz| 小、roll／pitch 小，**而且有空速估計且低於 `AIRSPEED_MIN` 的一定比例**〔874611a〕；官方另寫「姿態命令連續兩秒不超過中立 5° 才學」〔官方原文〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)。
- **典型症狀**：QHOVER 上下起伏；油門抖；定高慢；懸停值不收斂；急降時抖（自身下洗）；急爬時頂到上限。
- **Log**：`QTUN`（ThI、ABst、ThO、ThH、DAlt、Alt、DCRt、CRt、TMix）、`PIQA`（Tar/Act 下為正 m/s²）、`PSCD`（DPD/TPD/PD、DVD/TVD/VD、DAD/TAD/AD；需 D 控制作用中才寫）、`RATE.ADes/A/AOut`、`MOTB`。PIQA 在 QSTABILIZE 也會寫（數值可能停在舊值），判斷垂直迴路有沒有在作用要看 `MODE` 與 `PSCD` [V4-11 4:31](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=271s)。
- **參數**：`Q_P_D_POS_P`、`Q_P_D_VEL_P`／`I`／`D`／`FF`／`IMAX`／`FLTE`／`FLTD`、`Q_P_D_ACC_P`／`I`／`D`／`FF`／`D_FF`／`IMAX`／`FLTT`／`FLTE`／`FLTD`／`SMAX`、`Q_M_THST_HOVER`、`Q_M_HOVER_LEARN`、`Q_M_THST_EXPO`、`Q_PILOT_SPD_UP`、`Q_PILOT_SPD_DN`、`Q_PILOT_ACCEL_Z`、`Q_P_JERK_D`、`Q_A_ANGLE_BOOST`。
- **和相鄰層怎麼區分**：由內往外查：先看 `PIQA`／`PSCD.TAD` 對 `AD`；加速度跟得上而速度跟不上，再看速度層，或 `PSCD.TVD` 是否貼在 `Q_PILOT_SPD_*` 上限（命令限制，R5）〔工程〕[V4-33 12:21](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=741s)。與 A 層：懸停值偏、推力曲線或電壓補償不對，會讓同一組增益在不同油門點的實際迴路增益不同〔原理〕（V4-05 條目「4+1 轉譯」的整理者推論，不是作者的話）[V4-05 2:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s)。與 D 層：傾角造成的升力垂直分量損失看 `QTUN.ABst`。與 H 層：只用無前推、空速近零的懸停段判讀；轉換段與 Q_ASSIST 段另外分析 [V3-21 15:09](https://www.youtube.com/watch?v=9laDDE3tv-g&t=909s)。
- **官方方法（重要）**：垂直加速度增益**不是靠「加到振盪」找上限**，而是懸停學習收斂後依 `Q_M_THST_HOVER` 的固定倍數設 P、I（倍數見 TP Step 7；4.6 以前的舊名尺度大 10 倍）；QHOVER 若上下起伏，先下調外兩層 `Q_P_D_POS_P`、`Q_P_D_VEL_P`；`Q_P_D_VEL_P` 通常不需要調；OV 並寫明垂直加速度增益 “should never be increased”（OV §Altitude Tuning）〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)。影片第 4 集的作法與此衝突，見 R9。
- **依據**：三層串級與調法〔官方〕[OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)；Z 控制器在轉換段也在跑〔874611a〕`ArduPlane/quadplane.cpp:1575-1602`、`:2436-2450`；懸停學習條件〔874611a〕`ArduPlane/quadplane.cpp:1918-1960`；垂直加速度增益的改名尺度 ×0.1〔874611a〕`libraries/AC_AttitudeControl/AC_PosControl.cpp:1879-1891`（換算表見 `parameter_version_map.md` §4.1）；作者的串級說明〔作者〕[V4-01 2:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s)。

### F. VTOL 水平

- **管什麼**：水平位置串級——位置 P（純 P）→ 速度 PID（AC_PID_2D，沒有 D_FF 與目標濾波）[V5-17 7:37](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=457s)；QLOITER 的運動學限制與煞停；AUTO／QRTL／起降水平段的航點運動學；前推參與位置控制；風標；以及 EKF／GPS／羅盤的位置品質。
  - QLOITER 這一層沒有 PID，只有限制參數〔作者〕[V5-04 1:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=105s)；官方也把 `Q_LOIT_*` 列在 Step 13 的手感參數〔官方〕[TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)。
  - `Q_LOIT_ACC_MAX_M` 是**修正位置誤差**的加速度上限，不是推桿加速到最高速的加速度（874611a 推桿加速主要由 `Q_LOIT_ANG_MAX` 換算與姿態命令模型決定，`libraries/AC_WPNav/AC_Loiter.cpp:118`、`:141`、`:331`）〔官方〕〔874611a〕。作者對它有兩種說法：修正位置誤差的最大加速度 [V5-06 2:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=145s)，以及加速到最高速的最大加速度 [V5-25 11:26](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s)；以官方與 874611a 原始碼為準。
- **典型症狀**：QLOITER 漂移、急停過衝、位置來回、煞停慢、風中守不住。
- **Log**：`PSCN`／`PSCE`（DPN/TPN/PN、DVN/TVN/VN、DAN/TAN/AN，約 25 Hz）、`PIDN`／`PIDE`（VTOL 且 NE 控制作用中才寫）、`XKF1`／`XKF4`、`GPS`、`POS`、`ATT`。注意 `PSCN.AN` 是由**目前傾角**換算的加速度，拿它和傾角比是循環比較 [V5-04 1:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=105s)。
- **參數**：`Q_P_NE_POS_P`、`Q_P_NE_VEL_P`／`I`／`D`／`FF`／`IMAX`／`FLTE`／`FLTD`、`Q_P_JERK_NE`；`Q_LOIT_SPEED_MS`、`Q_LOIT_ACC_MAX_M`、`Q_LOIT_ANG_MAX`、`Q_LOIT_BRK_ACC_M`、`Q_LOIT_BRK_DELAY`、`Q_LOIT_BRK_JRK_M`；`Q_WP_SPD`、`Q_WP_ACC`、`Q_WP_RADIUS_M` 等 `Q_WP_*`；`Q_FWD_THR_USE`、`Q_FWD_PIT_LIM`、`Q_FWD_THR_GAIN`；`Q_WVANE_*`。
- **和相鄰層怎麼區分**：官方說 roll／pitch 調好、GPS 與羅盤設定良好、振動可接受時，Loiter 不太需要調〔官方〕[OV#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)。所以 F 層異常先檢查 C／D 層追蹤與估測品質（R3）；位置 P 要大改，多半代表其他環節有問題 [V5-29 13:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=835s)。風中穩態位置誤差有一部分是機翼側力造成的持續擾動，屬速度迴路 I 的範圍，要先排除再動位置 P〔工程〕[V5-28 13:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=782s)。
- **4+1 特有**：`Q_FWD_THR_USE` 非 0 時，機頭方向的加速度改由前推產生，俯仰被 `Q_FWD_PIT_LIM` 限住（`ArduPlane/mode_qloiter.cpp:112-131`）[V5-03 1:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=78s)；`Q_WP_SPD`／`Q_WP_ACC` 也是 QRTL、VTOL 降落接近、VTOL 起飛水平段的上限，改它會改起降時間剖面（本專案 HARVEST／ARC 計時會受影響，要先問使用者）[V5-37 17:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1045s) [V5-39 18:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1123s)。
- **依據**：Loiter 少需要調的前提〔官方〕[OV#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)；`Q_LOIT_*` 屬手感參數〔官方〕[TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)；Loiter 的修正加速度與推桿加速〔874611a〕`libraries/AC_WPNav/AC_Loiter.cpp:118`、`:141`、`:331`；前推取代低頭〔874611a〕`ArduPlane/mode_qloiter.cpp:112-131`；作者對 QLOITER 層與位置 P 的說明〔作者〕[V5-04 1:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=105s) [V5-29 13:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=835s)。

### G. 固定翼

- **管什麼**：固定翼的舵面角速率與姿態迴路（roll、pitch、yaw 阻尼／協調轉彎）、TECS 的高度／空速能量控制、空速限制與巡航油門；Q 模式有空速時也經舵面參與 VTOL 姿態（見 C）。
- **本知識庫的範圍**：影片是 Copter 系列，沒有固定翼內容；本次讀的官方 QuadPlane 頁也不含固定翼調參步驟（只有參數表說明）。所以 G 層只放**辨識與分界**，不放調法〔誠實註記〕。
- **典型症狀（只供分層辨識；調法不在本知識庫範圍）**：
  - 固定翼段 roll／pitch 振盪或擺動，而同一架次的 QHOVER 無風懸停沒有〔原理〕。
  - TECS 高度與空速互相拉扯：爬高時掉速、加速時掉高、兩者來回交換〔原理〕。
  - 高空速回轉換時振盪——官方給的 `Q_OPTIONS` bit22 正是針對這個情況〔官方〕[QP#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)。
  - Q 模式有空速時姿態響應和無風懸停不同（舵面貢獻混入，見 C；Hero 另有 V 尾 pitch／yaw 耦合）〔工程〕。
- **和 VTOL 的交界**：Q 模式中舵面追 Q 的角速率目標（見 C）；`Q_OPTIONS` bit22 依 VTOL／固定翼角度 P 比例縮放固定翼 FF，官方說只在高空速回轉換出現振盪時才用〔官方〕[QP#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)；874611a 的參數說明與 wiki 對 bit22 的措辭不一致，以原始碼行為為準【待驗證】。
- **Log**：`CTUN`（NavRoll/Roll/NavPitch/Pitch/ThO/As）、`PIDR`／`PIDP`／`PIDY`（Err 是內部值，不等於 Tar−Act）、`TECS`、`ARSP`、`AETR`、舵面 `RCOU`（**Hero 看 V 尾兩個通道 SERVO2、SERVO4**：pitch 與 yaw 經 V 尾混控寫到同兩片舵面，`ArduPlane/servos.cpp:1028`、`:176-196`；V 尾配置是專案紀錄，待使用者確認）。
- **參數**：`RLL_RATE_*`、`PTCH_RATE_*`、`YAW_RATE_*`（`YAW_RATE_ENABLE`＝1 才看得到）、`RLL2SRV_TCONST`、`PTCH2SRV_TCONST`、`YAW2SRV_*`、`KFF_RDDRMIX`、`TECS_*`、`AIRSPEED_MIN`／`MAX`／`CRUISE`、`TRIM_THROTTLE`、`ROLL_LIMIT_DEG`、`PTCH_LIM_MAX_DEG`／`PTCH_LIM_MIN_DEG`；V 尾混控 `MIXING_GAIN`、`MIXING_OFFSET`（Hero）。
- **和相鄰層怎麼區分**：純固定翼段（`QTUN.Trn`＝2 DONE）VTOL 馬達設成 SHUT_DOWN，並在走到 `quadplane.motors_output()` 之前就 return（`ArduPlane/quadplane.cpp:1679-1687`），所以固定翼段的問題不會因為 Q rate（`Q_A_RAT_*`）調參而改善，要看 `RLL_RATE_*`、`PTCH_RATE_*`〔874611a〕。反過來，前轉換與 Q_ASSIST 段仍由 Q 姿態／角速率控制器穩定，Q rate 調參**會**影響轉換表現：AIRSPEED_WAIT 呼叫 `hold_hover()` 並把 throttle mix 給到滿權限（`:1598`、`:1620`）；TIMER 段照註解繼續穩定、呼叫 `hold_stabilize()`（`:1624-1627`、`:1669`）；Q_ASSIST 觸發時轉換狀態設回 AIRSPEED_WAIT（`:1493-1506`）〔874611a〕。這兩點是讀碼結論，不是作者的話：作者在 [V3-38 25:28](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1528s) 只說 rate PID 調好後 Stabilize、Loiter 等多旋翼模式也會變好，沒有談轉換或固定翼。Q 模式有空速時的姿態問題要同時排除舵面貢獻（C 層）。
- **依據**：bit22 與高空速回轉換振盪〔官方〕[QP#q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)；Q 模式舵面追 Q 角速率目標〔874611a〕`ArduPlane/Attitude.cpp:155-187`、`:218-241`；V 尾混控〔874611a〕`ArduPlane/servos.cpp:176-196`、`:1028`；純固定翼段不受 Q rate 影響、前轉換／Q_ASSIST 段仍由 Q 控制器穩定〔874611a，讀碼結論〕`ArduPlane/quadplane.cpp:1493-1506`、`:1598`、`:1620`、`:1624-1627`、`:1669`、`:1679-1687`（V3-38 條目「不應直接移植」欄同一結論；作者本人沒談固定翼）。症狀中標〔原理〕的兩條是一般控制原理，沒有本次來源的明文。

### H. 轉換

- **管什麼**：前轉換（`QTUN.Trn`：0 AIRSPEED_WAIT → 1 TIMER → 2 DONE）、回轉換、Q_ASSIST，以及轉換時的電源。
  - 4+1（非傾轉）前轉換：VTOL 馬達撐住升力與穩定直到 `AIRSPEED_MIN`（沒有空速計用估計值）；之後在 `Q_TRANSITION_MS` 內漸降；`Q_TRANS_FAIL` 非 0 時，在 AIRSPEED_WAIT 逾時就取消轉換、執行 `Q_TRANS_FAIL_ACT`〔官方〕[TR#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol)。`Q_OPTIONS` bit19 只對傾轉有效〔874611a〕。
  - 回轉換：前推立即停；切定點模式時俯仰一開始限制在 0°、在 `Q_BACKTRANS_MS` 內放寬；高速下仍可能爬高〔官方〕[TR#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)。
  - 只要 assist 條件成立，轉換就停在 AIRSPEED_WAIT：`should_assist()` 為真就把狀態設回 AIRSPEED_WAIT（`ArduPlane/quadplane.cpp:1493-1506`），離開 AIRSPEED_WAIT 要求空速 > `AIRSPEED_MIN` **而且**這一圈沒有 assist（`:1582`）；speed assist 的條件是空速 < `Q_ASSIST_SPEED`（`ArduPlane/VTOL_Assist.cpp:94-95`）〔874611a〕。⇒ `Q_ASSIST_SPEED` 高於 `AIRSPEED_MIN` 時，實際轉換空速會變成 `Q_ASSIST_SPEED`【讀碼推論，待 SITL 驗證】。Hero 正是這種設定：SITL board 層 PRJ-BOARD-H（`vtol_hil/sitl/data/wsl_copy/parm/board/board_COM38_37004A_hero.param`，sha256 `d14d2d95…`）第 37 行 `AIRSPEED_MIN,12`、第 90 行 `Q_ASSIST_SPEED,14`，原廠 4.6.3 檔同值（aeroplan `Hero_VTOL_V4.6.3.param:43`、`:103`，唯讀）；Pioneer board 層是 16 對 14（`board_COM36_1E0033_pioneer.param:40`、`:113`），不受影響。這些數字是本專案疊層檔與原廠檔的現值（現況描述，不是建議值）；兩者是否等於實機現況未確認。
- **典型症狀**：轉換停在 AIRSPEED_WAIT 太久或逾時；轉換中掉高、失速；轉換中失去航向（yaw bias，見 A）〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)；轉換時電壓掉到最低值以下〔官方〕[TR#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)；回轉換抬頭爬高；高速回轉換振盪。
- **Log**：`QTUN.Trn`、`QTUN.Ast`（bit0 in_assisted_flight、2 speed、3 alt、4 angle…）、`CTUN.As`（官方指定看轉換用空速）、`CTUN.ThO`（前推）、`RCOU`、`BAT`、`MODE.Rsn`（23 VTOL_FAILED_TRANSITION）、`STAT.Stage`、`RATE`（assist 時固定翼模式也會寫）。
- **參數**：`AIRSPEED_MIN`、`Q_TRANSITION_MS`、`Q_TRANS_FAIL`、`Q_TRANS_FAIL_ACT`、`Q_ASSIST_SPEED`／`ANGLE`／`ALT`／`DELAY`／`OPTIONS`、`Q_TRANS_DECEL`、`Q_BACKTRANS_MS`、`Q_TRAN_PIT_MAX`、`Q_OPTIONS`（bit0、bit7、bit12）、`TKOFF_THR_MIN`、`TRIM_THROTTLE`、`TKOFF_THR_MAX`、`TECS_THR_ERATE`、`Q_FWD_THR_USE`、`Q_VFWD_GAIN`（官方：不再建議）。874611a 沒有 `ARSPD_FBW_MIN`（4.5 起改名為 `AIRSPEED_MIN`）。
- **和相鄰層怎麼區分**：同樣的問題在 QHOVER 也有 ⇒ 不是轉換問題，回 C／D／E。轉換是 VTOL 馬達與前推同時高出力的時段，電壓問題先查 A。**轉換參數與 `Q_TRANS_FAIL` 是否採用是使用者尚未決定的事（CLAUDE.md Q26），顧問不建議寫入**〔工程〕。
- **進入轉換的前提**：官方 Step 11 的評估目的就是判斷「是否足以做轉換飛行或 autotune」〔官方〕[TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)。
- **依據**：前轉換與回轉換的行為〔官方〕[TR#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol) [TR#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)；轉換中失去航向〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)；轉換狀態機與 assist〔874611a〕`ArduPlane/quadplane.cpp:1478-1690`、`ArduPlane/VTOL_Assist.cpp:59-143`；`Q_TRANS_FAIL` 未決〔工程〕CLAUDE.md Q26。

### I. 外部控制

- **管什麼**：命令從哪裡來、多快、多乾淨：實機遙控、本專案 GUI 的 MAVLink RC 覆寫（20 Hz 連續送）、GCS 模式指令（只經 `MAV_CMD_DO_SET_MODE`）、GUIDED／AUTO 任務，以及將來的機載電腦。包含命令更新率與延遲、斷流行為、激勵的可重複性。
- **典型症狀**：激勵有回彈或雜訊，被誤判成 P 太大（作者要求回中時握住搖桿）[V3-16 12:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s)；命令延遲或斷續被當成控制器延遲；斷流後的行為被誤當成失效保護。
  - 874611a：RC 失效（`rc_failsafe_active()`）時 roll／pitch／yaw 設回中立，Q 模式油門半桿、其他模式 0（`ArduPlane/radio.cpp:188-226`）。本專案板上 `THR_FAILSAFE 0` ⇒ **HIL 斷流不是失效保護**，固定翼模式油門 0、不換模式（CLAUDE.md 陷阱）〔874611a〕〔工程〕。
- **Log**：`MODE`（Mode、Rsn）、`RCIN`、`RCI2`（`OMask`＝被覆寫的通道；`Flags`）、`CMD`、`MSG`、GCS 側 tlog；以及控制器實際收到的目標 `RATE.xDes`、`ANG.Des*`、`PSCx.D*`。
- **參數**（只供判讀；**這一層的參數顧問不建議寫入**）：`RC_OVERRIDE_TIME`（覆寫逾時：874611a 預設 3 s、0 停用覆寫、−1 不逾時，`libraries/RC_Channel/RC_Channels_VarInfo.h:84-90`〔韌體預設，不是建議值〕；本專案 SITL 另有 `rc_override_hold.parm` 層設 −1（疊層現值，不是建議值），實際值以全表與疊層為準）、`MAV_GCS_SYSID`（只接受這個 sysid 的覆寫，`libraries/GCS_MAVLink/GCS_Common.cpp:4186-4188`、`libraries/GCS_MAVLink/GCS.cpp:699-705`；本專案 GUI 送 sysid 255）、`FLTMODE_CH`（base 層 8；本專案**不寫 `FLTMODE*`**，CLAUDE#15）、`RC_OPTIONS`、`RCn_OPTION`、`THR_FAILSAFE`／`THR_FS_VALUE`、`FS_SHORT_ACTN`／`FS_LONG_ACTN`／`FS_LONG_TIMEOUT`／`FS_GCS_ENABL`（Q15／Q25 未決前 policy 一律拒寫 `THR_FAILSAFE`／`FS_*`，CLAUDE.md）、`Q_OPTIONS`（VTOL 段 RC 失聯的動作位元，見 §5 #8）。
- **和相鄰層怎麼區分**：先確認控制器收到的目標形狀（`RATE.xDes`）就是預期的激勵；不是的話問題在 I 層或 D 層整形。調參激勵（握桿回中、單軸）與官方 Step 11 的放手評估是兩種輸入，不放在同一段判讀 [V3-16 12:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s) [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)。
- **本專案規則**：模式只經 `MAV_CMD_DO_SET_MODE`、覆寫 ch8 永遠送「不動」、解鎖前讀回 `HEARTBEAT.custom_mode`（CLAUDE.md）；SITL 停送覆寫的行為與板上不同，判讀時要標明。
- **依據**：RC 失效時的中立與油門處理〔874611a〕`ArduPlane/radio.cpp:188-226`；覆寫的 sysid 檢查與逾時〔874611a〕`libraries/GCS_MAVLink/GCS_Common.cpp:4186-4188`、`libraries/RC_Channel/RC_Channels_VarInfo.h:84-90`；HIL 斷流、模式指令、ch8 與失效保護參數的專案規則〔工程〕CLAUDE.md（「動手前必知的陷阱」、CLAUDE#15、Q15／Q25）；激勵握桿回中〔作者〕[V3-16 12:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s)；放手評估的輸入程序〔官方〕[TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)。

---

## 2. 官方流程與影片方法的整合順序

主幹是官方 TP Step 1–13；影片只補「怎麼判讀、怎麼設濾波」的細節，**步長、裕度、垂直加速度調法不混用**（R9）。「出自」欄：官方＝TP／OV 明寫；影片＝影片作者的方法；工程＝本專案建議。

| # | 階段 | 做什麼（摘要） | 出自 | 依據 | 本專案附註 |
|---|---|---|---|---|---|
| 0 | 前提確認 | 完整版本（`VER`）、構型、完整 `.param`、機械狀態；名稱與單位依目標韌體確認，否則不產生可匯入檔 | 工程 | `docs/pid_advisor.md` §2.4、§8；§0.3 | 4.6.3 舊名在 874611a 不存在或要換算 |
| 0a | Log 設定 | 調參期間記足姿態、RATE、PIQx、QTUN、VIBE；raw IMU 關掉；看 PID 高頻行為時才加開全速率位元並看 DSF.Dp | 影片＋官方 | [V1-42 33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s) [V2-04 2:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s) [V4-04 1:34](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=94s) [PL#log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask) | Plane 位元表與 Copter 不同；`RATE` 不受 `LOG_BITMASK` 控制；65535 只含 bit0–15 |
| 1 | 電池與 expo | 選對 `Q_M_BAT_IDX`、設電壓補償範圍、推力 expo 讓推力線性 | 官方 | [TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings) | 影片沒有這一步；電芯數與化學要問使用者 |
| 2 | 馬達設定 | PWM 端點、SPIN 範圍（拆槳 motor test）、`Q_M_THST_HOVER` 先設低 | 官方 | [TP#step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup) | 影片的小機百分比與 SPIN_MAX 設法不採用 [V1-27 24:27](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1467s) [V1-28 24:44](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s) |
| 3 | 濾波與角加速度初值 | 依槳徑查表設 `INS_GYRO_FILTER`、`Q_A_ACC_P_MAX`／`_R_MAX`／`_Y_MAX`；`INS_ACCEL_FILTER` 官方給的是**不分槳徑的固定範圍**，不是查槳徑表；`Q_A_RAT_RLL_FLTD`／`_FLTT`、`Q_A_RAT_PIT_FLTD`／`_FLTT`、`Q_A_RAT_YAW_FLTT` 取 `INS_GYRO_FILTER` 的一半；`Q_A_RAT_YAW_FLTE` 依「向量偏航」或「其他 QuadPlane」二選一（4+1 走「其他」）；初始調參在最靈活的構型（最小起飛重、滿電）做 | 官方 | [TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)；`official_docs_notes.md` §2 Step 3 | 表值與「一半」公式都是〔官方原文〕（TP，wiki commit `00305d7f49`）：官方給的起點／公式，不是本專案的建議值，套用前確認目標韌體版本與機體；兩型機的流程以官方 Step 3 為起點。表的 `INS_GYRO_FILTER` 一行最大只列到 20 吋：Pioneer（22 吋）、Hero（15 吋）都不在表列槳徑上，內插或外插出來的值不是官方數字【待驗證】。874611a 的 QuadPlane 預設表把 `Q_A_ACC_*_MAX` 設得比 library 預設低（`ArduPlane/quadplane.cpp:603-606`）〔韌體預設，不是建議值〕，實際值以板上全表為準。作者說 PID 濾波屬進階主題（付費課程），小機這階段通常不必動 [V3-37 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)。`Q_A_RAT_YAW_P` 由 `Q_A_ACC_Y_MAX` 換算的式子，Step 3 與 Step 13 兩條分母差 100 倍（`official_docs_notes.md` §4.1 C3），查證前不用 |
| 4 | 首飛準備 | 馬達編號／轉向、frame type、重大變更後一律 QSTABILIZE、高度控制器測過前不用 QHOVER 起飛、初飛的 throttle mix 與懸停值 | 官方 | [TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight) | 影片的逐顆拆槳測試與官方一致 [V1-34 27:31](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1651s) |
| 5 | 首飛 | 解鎖 → 立刻上鎖驗證 → 離地即放回 → 低高度小輸入 → 有振盪立即降落 | 官方 | [TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight) | 作者「Stabilize 懸停幾秒看 log」比官方鬆，不採用 [V1-45 33:54](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s)；HIL 每次解鎖當次同意、永遠正常解鎖 |
| 6 | 初始穩定 | 一振盪就把 roll／pitch 的 P、I、D 一起大幅下調，反覆到看不到、聽不到振盪 | 官方 | [TP#step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune) | 長或軟的起落架可能離地才停振 |
| 7 | QHOVER 與懸停學習 | `Q_M_HOVER_LEARN` 學習並存檔、懸停夠久讓懸停值收斂 → 依懸停值設垂直加速度 P、I → 起伏就下調外兩層 | 官方 | [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) | 影片第 4 集「P:D → 等比放大到振盪」不採用為正式流程（R9）[V4-10 3:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) |
| 8 | Yaw bias | 無風懸停看 `RATE.YOut`；超過官方門檻就修機構 | 官方 | [TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias) | 影片沒有；可輔以各升力馬達 `ESC.RPM` 一致性 [V2-19 10:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=655s) |
| 9 | Notch 資料 | QHOVER 無振盪後，無桿量懸停一段時間、`INS_LOG_BAT_MASK` 只記主 IMU | 官方 | [TP#step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering) | 作者這一趟（懸停、或許加緩慢升降）是設好轉速陷波後、為第一輪調參收資料的飛行，和官方 Step 9 的無桿量基準資料分開記錄 [V2-28 16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1001s) |
| 9a | 轉速來源 | 先確認轉速記錄正常（每顆升力馬達 RPM、極數、腳位突波） | 影片 | [V2-16 9:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=558s) [V2-13 6:57](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=417s) [V2-19 10:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=655s) | 目前推定兩機沒有轉速遙測；硬體由使用者決定 |
| 9b | 陷波設定與檢視 | 濾前／濾後頻譜、追蹤線、頻寬縮窄、諧波數、multi-source、FFT 第二組處理結構共振 | 影片（參數定義見官方 PL） | [V2-29 17:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1038s) [V2-36 23:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1384s) [V2-49 33:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2032s) [V2-52 37:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2259s) | 數值只在真機定；HIL／SITL 只驗流程（模擬 IMU）；874611a 沒有 `INS_HNTCH_ESCMSK` |
| 9c | 低通往上推 | 陷波完成後小步調高低通，看濾後頻譜與 RATE | 影片 | [V2-34 22:09](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1329s) [V2-65 48:28](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s) | **官方沒有這一步**：以 Step 3 依槳徑的值為起點，推不推依頻譜與 RATE 證據，屬【待驗證】 |
| 10 | Roll／Pitch 手調 | 先 roll 後 pitch；D 先 P 後；大步加到振盪 → 小步退 → 再多退；改 P 時 I 跟著設；完成後找隱藏振盪 | 官方 | [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch) | 升力馬達不傾轉時 rate FF 為 0 [OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)。**官方頁之間的差異**（2026-11-03 補登）：TIPS 頁說這一步用 QuickTune Lua 腳本比遙控器手調或 AUTOTUNE 好 [TIPS#tips-for-improving-quadplane-safe-operation](https://ardupilot.org/plane/docs/quadplane-reliability.html#tips-for-improving-quadplane-safe-operation)（`official_docs_notes.md` §4.1 C15）；QT 頁說可以先不做 notch 跑 QUICKTUNE 取得初步調參、之後設濾波再重調 [QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)（C16）。本檔主流程照 TP：先 notch、再手調；兩條替代路徑要用由使用者決定（R13）。V7 作者說很多大機 D 設零、自己用很小的 D，只當 A／B 層線索，不改這一步的 D 調法 [V7-03 1:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s) |
| 10a | 判讀輔助 | 峰值比、步階響應形狀判 P:D；時序疊圖 | 影片 | [V3-23 16:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=962s) [V3-24 17:24](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1044s) [V3-20 14:30](https://www.youtube.com/watch?v=9laDDE3tv-g&t=870s) | 只當判讀輔助，不取代官方停止條件（R1） |
| 10b | Yaw | 非尾坐由 P/I/D 主導；先排除權限與機構（yaw bias、飽和）再談增益 | 官方＋影片 | [OV#yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning) [V3-34 23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s) | 作者「減少 yaw 誤差濾波」與官方 Step 3 衝突，不採用 [V3-36 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s) |
| 10c | 角度 P | 越大越靈敏、太大振盪；看 ATT／ANG 的期望對實際 | 官方＋影片 | [OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning) [V3-41 27:37](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1657s) [V3-42 28:14](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1694s) | 官方傾向不必調到最緊（QAUTOTUNE 段的下修說明） |
| 11 | 評估 | 小輸入 → 對角 → 滿桿瞬打；再關 `Q_A_RATE_FF_ENAB` 做穩定迴路測試，測完設回 | 官方 | [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune) | 過衝或振盪就停、回 Step 10 |
| 12 | 自動調參 | QUICKTUNE（建議）或 QAUTOTUNE；夠穩、電量夠、一次一軸 | 官方 | [TP#step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning) | 874611a：QAUTOTUNE 只在 SITL；HIL 板只有 QUICKTUNE（依 build 目錄證據，板上未讀確認，見 §0.3）。作者對大機自動調參有保留 [V3-02 2:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s)；結果一律用 log 驗收。QT 頁（2026-11-03 補登）：先做 Step 1–11 再在這一步用；比 QAUTOTUNE 安全；預設也會依 `INS_GYRO_FILTER` 調部分 PID 濾波 [QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)（R4、R14） |
| 13 | 輸入整形與手感 | `Q_A_ACC_*_MAX`、`Q_A_ANGLE_MAX`、`Q_A_ANG_LIM_TC`、`Q_LOIT_*`、`Q_P_JERK_*` 等 | 官方 | [TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters) | 影片第 5 集的 Loiter／航點運動學參數屬這一步 [V5-13 5:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=322s) |
| 14 | 外迴圈（需要時） | 垂直速度／位置、QLOITER（官方：常不用調）、AUTO 的 VTOL 段 | 官方＋影片 | [OV#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview) [OV#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning) [V5-01 0:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=25s) | `Q_WP_*`、`Q_PILOT_*` 會改起降計時（HARVEST／ARC），要先問使用者 |
| 15 | 轉換與固定翼 | 不在官方 VTOL 調參流程內；Step 11 通過後另排 | 工程 | [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune) [TR#transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html#transitions) | 影片完全沒有；轉換失效保護參數未決（Q26） |
| 16 | 回歸驗證 | 每次重大變更後回 QSTABILIZE 重驗，不直接跳 AUTO、轉換或群飛 | 官方＋工程 | [TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight) | `docs/pid_advisor.md` §7 #11 |

開發順序另依專案規則：FakeTransport／fixture → SITL → HIL（逐項當次同意）；SITL 綠燈不等於 HIL 或實機綠燈（CLAUDE#12）。

---

## 3. 判讀規則

每條規則的格式：規則／為什麼／依據／怎麼檢查。

⚠ **編號對照**：工作手冊 [`docs/pid_advisor.md`](../../docs/pid_advisor.md) §7 的 12 條原則和本檔 R 編號**不同**。引用時一律寫「手冊 §7 第 n 條」或「本檔 Rn」，不要只寫號碼。

| 手冊 §7 | 原則（摘要） | 本檔 |
|---|---|---|
| 第 1 條 | 移植方法，不複製數字 | R12（相關：R9、§5） |
| 第 2 條 | 先有安全的基本 tune 再精調 | R13（相關：§4） |
| 第 3 條 | 由內而外，但承認依賴 | R14（相關：R3、R4） |
| 第 4 條 | Roll、Pitch、Yaw 分開對待 | R15 |
| 第 5 條 | 濾波與增益分開改 | R4 |
| 第 6 條 | 追蹤能力與命令限制分開 | R5（飽和判讀見 R6） |
| 第 7 條 | P:D 判讀不是唯一證據 | R1 |
| 第 8 條 | I 不能掩蓋機械問題 | R2 |
| 第 9 條 | 外迴圈異常不自動代表內迴圈有問題 | R3 |
| 第 10 條 | 一次一個可歸因的變因組；不混搭不同來源的步驟 | R10（不混搭見 R9） |
| 第 11 條 | 重大變更後重驗基礎模式 | R11 |
| 第 12 條 | 每個數值建議的 9 個必填欄位 | R16 |
| —（手冊沒有獨立條目） | 飽和判讀、Log 陷阱、模擬只代表模型、官方與影片流程不混用 | R6、R7、R8、R9 |

### R1. P:D 不是唯一證據

- **規則**：峰值比、步階響應形狀只是判讀 P:D 的一種證據；下結論前，同時看目標與實際、相位落後、振盪頻率、各項輸出（P、I、D、FF）、飽和旗標、可重複性（多次激勵的散佈）。
- **為什麼**：
  - 峰值相等不代表 P:D 對：目標被 `Q_A_ACC_*_MAX` 限住斜率時，實際本來就跟得上〔工程〕[V3-23 16:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=962s)；飽和時峰值被截〔原理〕。
  - 「遲鈍」至少有三種來源：D 偏大、升力馬達與大槳的轉速延遲、輸入整形刻意的平滑；只有第一種該靠降 D 處理〔工程〕[V3-10 7:03](https://www.youtube.com/watch?v=9laDDE3tv-g&t=423s)。
  - 落後的來源要拆：陀螺低通與陷波群延遲、PID 濾波、馬達與槳；只有超出濾波理論延遲的部分才指向馬達與槳的慣量〔原理〕[V3-22 15:42](https://www.youtube.com/watch?v=9laDDE3tv-g&t=942s)。
  - 874611a 的 D 對誤差微分，急打桿瞬間 `PIQx.D` 會出現由目標變化造成的尖峰，不能當成振盪〔874611a〕[V3-06 4:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s)。
  - SMAX 介入時 Dmod 同時打折 P 與 D，有效 P:D 比與參數值不同〔874611a〕[V3-05 4:04](https://www.youtube.com/watch?v=9laDDE3tv-g&t=244s)。
  - 官方的停止條件本身不是 P:D 比，而是「開始振盪」與「明顯過衝」〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch) [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)。
- **怎麼檢查**：每次激勵算 max|Act|／max|Tar|、過衝、整定時間、互相關延遲；排除 `PIQx.Flags` bit0、`PIQx.Dmod`＜1、`RATE.xOut` 接近 ±1 的時段；同一組增益至少重複數次激勵，報散佈；只在乾淨階躍上算超調（定義見 `docs/pid_advisor.md` §9）。

### R2. I 不能掩蓋機械問題

- **規則**：懸停段 I 長期偏離 0、長期接近 IMAX、或 `RATE.YOut` 在無風懸停時長期偏大，先查機構（重心、馬達對正、機翼扭轉、槳流被擋、動力）與推力曲線，不是加 I 或加 IMAX。
- **為什麼**：
  - 官方把 yaw bias 定義成機構問題，要修馬達傾角或機架抗扭，不是改增益；大型 QuadPlane 常需要刻意傾斜馬達〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)。
  - 學到的懸停推力偏高代表推力不足、擋流或 yaw bias〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)。
  - 4+1 懸停時 I 會長期吸收重心偏、馬達偏斜、機翼受推力扭轉的力矩偏差〔工程〕[V3-12 8:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=486s) [V3-32 22:57](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1377s)。
  - 垂直方向：懸停值沒收斂或機翼分擔升力時，`PIQA.I` 會漂移，這不代表 I 增益要改〔工程〕[V4-23 8:25](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s)。
  - 874611a 在混控器回報該軸受限時，I 只准往零的方向變（`libraries/AC_PID/AC_PID.cpp:340-351`）：機構偏差加上飽和時，I 根本補不上〔874611a〕。
- **怎麼檢查**：無風、無桿量懸停段的 `PIQR/PIQP/PIQY.I` 穩態值佔 IMAX 的比例；`RATE.YOut` 平均；各升力馬達 `RCOU` 平均與差異；`ESC.RPM` 離散度；`QTUN.ThH` 對官方正常範圍。

### R3. 外迴圈異常不等於內迴圈有問題

- **規則**：位置、高度、Loiter 的異常，先確認同一時段內迴圈（rate、姿態）有沒有追蹤誤差或飽和、估測與命令有沒有問題，再決定改哪一層；比較同一架次的 QSTABILIZE、QHOVER、QLOITER。
- **為什麼**：
  - 串級要由內往外，內層沒好外層調不起來；但反過來，外層表現差不一定是內層造成的〔作者〕[V3-01 1:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=91s) [V4-06 2:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=170s)。
  - 官方對 QHOVER 上下起伏的第一個處置是**下調外兩層**，不是回頭改加速度層〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)。
  - 官方說 roll／pitch 調好、GPS 與羅盤良好、振動可接受時 Loiter 不太需要調 ⇒ Loiter 異常先查這三個前提〔官方〕[OV#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)。
  - 位置 P 必須大改時，多半是其他環節出問題〔作者〕[V5-29 13:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=835s)。
  - 外層的「慢」常是命令限制（`PSCD.TVD` 貼在 `Q_PILOT_SPD_*`、`PSCN.DVN` 貼在 `Q_LOIT_SPEED_MS`），不是內層頻寬（R5）[V4-33 12:21](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=741s)。
- **怎麼檢查**：同一時段疊看 `RATE.RDes`／`R`、`PIQx.Flags`、`ANG`，再看 `PSCN`／`PSCE`／`PSCD`、`PIDN`／`PIDE`、`PIQA`；估測看 `XKF4`（SV/SP/SH/SM）、`GPS`、`EV`（62 EKF_YAW_RESET）、`ERR`（16 EKFCHECK、17 FAILSAFE_EKFINAV）。HIL 板控制用模擬真值（`ATT.AEKF`＝10），估測誤差不會出現在 HIL 的控制表現裡。

### R4. 濾波與增益分開改

- **規則**：同一輪只改濾波或只改增益，不同時大改兩者；濾波改完必須重驗 rate（追蹤、延遲、隱藏振盪）。
- **為什麼**：
  - 官方順序把濾波放在 rate 細調之前（Step 3 初值、Step 9 notch），Step 10 開頭要求先確認 notch 已設好；濾波先最佳化，D 才調得到最好〔官方〕[TP#step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering) [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch) [OV#filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)。
  - 濾波延遲會壓低 rate 增益上限；振盪也可能來自濾波延遲而不是增益〔作者〕[V3-28 20:19](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1219s)。
  - 低通截止越低衰減越多，但對所有頻率都加延遲；陷波對單一大峰更有效、延遲較小〔原理〕[V2-33 20:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1246s) [V2-35 22:40](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1360s)。
  - 內建 QUICKTUNE 的 `QWIK_AUTO_FILTER`（預設啟用）會依 `INS_GYRO_FILTER` 自動設 PID 濾波（`libraries/AP_Quicktune/AP_Quicktune.cpp:94-99`、`:352` 起），跑 QUICKTUNE 時濾波與增益可能一起變〔874611a〕[V3-37 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)；QT 頁也明寫 QUICKTUNE 預設會依 `INS_GYRO_FILTER` 一起調部分 PID 濾波〔官方〕[QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)（2026-11-03 補登；以前只有原始碼依據）。
  - QT 頁容許先不做 notch 跑 QUICKTUNE 取得初步調參，並建議之後設好濾波再重調、以取得最佳結果〔官方〕；本規則把重調當成必須〔工程〕[QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)（`official_docs_notes.md` §4.1 C16）——和本規則一致：濾波一改，增益就要重來，前後兩輪的增益不能直接比。
- **怎麼檢查**：每次濾波變更前後各一份濾前／濾後頻譜（`ISBH`／`ISBD`）、`RATE.RDes→R` 延遲、`PIQx.D` 高頻成分；`INS_HNTCH_*` 等多數濾波參數重開機才生效（HIL 板重開機與寫參數都要當次同意並先全表備份）。
- **附註**：raw IMU 記錄（`LOG_BITMASK` bit19、`INS_RAW_LOG_OPT`）成立時，樣本只寫 `GYR` 不進批次取樣器（`libraries/AP_InertialSensor/AP_InertialSensor_Backend.cpp:480-510`）〔874611a〕[V2-05 3:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=185s)，所以收濾波資料時關掉 raw 記錄。

### R5. 追蹤能力 vs 命令限制

- **規則**：分清楚「實際跟不上目標」（追蹤能力）和「目標本身被整形或限制」（命令限制）。目標超出能力時，先看飽和、推力裕度、rate／加速度限制，不靠加增益。
- **為什麼**：
  - 輸入整形與限制參數決定的是手感與命令上限；官方說它們可以讓激進的調參飛起來仍溫和，是需求取捨，不是追蹤品質〔官方〕[TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)；作者也說這些限制沒有針對某架機的理想值〔作者〕[V5-13 5:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=322s)。
  - 最大傾角受推力裕度限制：傾角越大，垂直分量越小，剩給控制的推力越少〔作者〕[V3-45 30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s)；874611a 的定高傾角上限也用固定比例的推力上限算（`libraries/AC_AttitudeControl/AC_AttitudeControl_Multi.cpp:350-361` 的 `update_althold_lean_angle_max()`，比例常數 0.8 在 `AC_AttitudeControl.h:35`〔韌體常數，不是建議值〕）〔874611a〕；作者估傾角上限時用的推力比例是他自己的取值（Copter），未經官方或本專案驗證，不可當通過判準（`video_notes.md` V3-45）。
  - 大機的 `Q_A_ACC_*_MAX` 不能設 0：設 0 會關掉角加速度限制並讓角度層退回純 P，機體會被要求做出馬達給不了的角加速度〔工程〕[V3-44 29:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1774s)。
  - `Q_LOIT_ACC_MAX_M` 管修正位置誤差，不是推桿加速（作者兩段說法不一致，以官方與原始碼為準）[V5-06 2:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=145s) [V5-25 11:26](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s)。
- **怎麼檢查**：`RATE.RDes` 的斜率是否等於角加速度上限；`ATT.DesRoll`／`DesPitch` 的上限是否等於 min(`Q_A_ANGLE_MAX`, 固定翼限制)（看 `Q_OPTIONS` bit14）；`PSCD.TVD` 是否貼在 `Q_PILOT_SPD_UP`／`DN`；`PSCN.DVN` 是否貼在 `Q_LOIT_SPEED_MS`；同時看 R6 的飽和證據。限制住的段落不拿來評估追蹤增益。

### R6. 飽和判讀要知道混控與限制邏輯

- **規則**：「輸出受限」只用 874611a 混控器實際設定的限制旗標判斷，並知道每個旗標是怎麼來的；不知道混控與限制邏輯時，**不能只憑 PWM 高值斷言控制器飽和**（`docs/pid_advisor.md` §9）。
- **874611a 的混控與限制邏輯**（`libraries/AP_Motors/AP_MotorsMatrix.cpp:213-396`）〔874611a〕：
  1. roll／pitch／yaw／throttle 先一起乘電壓與空氣密度補償增益（`:216-231`）。
  2. 油門超過上限（含電流限制）設 `limit.throttle_upper`，≤0 設 `limit.throttle_lower`（`:236-244`）。
  3. **yaw 先讓步**：依各馬達剩餘空間算可用的 yaw，超過就截斷並設 `limit.yaw`；`Q_M_YAW_HEADROOM`（程式乘 0.001 當比例）保證最少 yaw 空間（`:274-331`）。這與官方「yaw 會吃掉升力權限、轉換中可能失去航向」的說法一致 [TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)。
  4. roll＋pitch＋yaw 的總跨度超過輸出範圍時整體縮放（`rpy_scale`＜1），**三軸同時**設限制旗標，想加油門時也設 `throttle_upper`（`:359-379`）。
  5. 油門給姿態讓路：想降油門降不下去時**不設旗標**（程式註解標 todo；機體可能因此爬升，`:380-383`）；想升升不上去時設 `throttle_upper`（`:384-388`）。
  6. 限制旗標傳進 rate PID（`AC_AttitudeControl_Multi.cpp:473-479`），I 只准往零變（`AC_PID.cpp:340-351`），並記成 `PIQx.Flags` bit0（LIMIT）。bit1 是 PDMX 截斷，與混控飽和不同。
  7. 地面 SHUT_DOWN／GROUND_IDLE 時 `limit.set_all(true)`（`libraries/AP_Motors/AP_MotorsMulticopter.cpp:620-633`）⇒ **地面段的 LIMIT 是正常的**，統計受限比例要排除未離地段。
  8. `MOTB.ThLimit` 是**電流限制**的油門空間比例（`Q_M_BAT_CURR_MAX`≤0、未解鎖或沒有電流量測時恆為 1；`AP_MotorsMulticopter.cpp:365-419`、`:428-441`），不是姿態飽和指標；本專案 HIL／SITL base 層 `BATT_MONITOR 0`，`ThLimit` 會一直是 1。影片條目把 `ThLimit` 下降當飽和指標的寫法要依此修正〔874611a〕。
  9. 數位輸出（DShot）時 874611a 會固定升力 PWM 端點（`AP_MotorsMulticopter.cpp:534-544`）[V1-26 24:19](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1459s)；PWM 對推力的對應還經 SPIN_MIN／MAX 與推力曲線，所以「RCOU 接近 2000」不等於推力飽和。
- **怎麼檢查**：已離地段 `PIQR/PIQP/PIQY.Flags` bit0 為 1 的樣本比例（分軸；yaw 通常最先受限）；`RATE.ROut/POut/YOut` 接近 ±1、`RATE.AOut` 接近上限；`MOTB.ThrAvMx` 與 `ThrOut`；各升力馬達 `RCOU` 是否同時貼 SPIN_MIN 或 SPIN_MAX 對應值；`MOTB.FailFlags`（＝thrust_boost｜thrust_balanced≪1，**正常為 2**；4 顆升力馬達時 balanced 不會被清成 0，bit0 thrust_boost 只在「Potential VTOL Thrust Loss」偵測觸發後才設，所以四旋翼升力組看到 3 就代表推力損失處理已啟動〔874611a〕`libraries/AP_Motors/AP_MotorsMulticopter.cpp:428-441`、`libraries/AP_Motors/AP_MotorsMatrix.cpp:446-455`、`ArduPlane/quadplane.cpp:4955-4971`；欄位表見 `parameter_version_map.md` §7.2）。

### R7. 先排除 Log 本身的陷阱

- **規則**：比對任何兩條曲線之前，先確認單位、正負號、座標系、記錄頻率與寫入條件。
- **要點**（完整欄位表與 874611a 行號見 `parameter_version_map.md` §7.1–§7.3）〔874611a〕：
  - `RATE` 是 deg/s、主迴圈頻率、不受 `LOG_BITMASK`；`PIQx` 是 rad/s、跟 ATT 頻率（預設 25 Hz）⇒ 頻譜與延遲用 `RATE`，分量用 `PIQx` [V3-04 3:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=197s)。
  - `PIQA` 下為正、`RATE.A` 上為正；`RATE.ADes/A` 的 FMTU 誤標 cm/s²，實為 m/s² [V4-15 5:40](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=340s)。
  - `PIDR`／`PIDP` 的 Err 不是 Tar−Act；Q 模式中 `PIDR`／`PIDP` 可能停在舊值。
  - `PIQA` 在 QSTABILIZE 也會寫；判斷 Z 控制器有沒有在作用看 `PSCD`（要 D 控制作用中才寫）與 `MODE`。
  - `LOG_FILE_RATEMAX`＞0 時會抽樣 `RATE`／`PIQx`／`IMU`，有效頻率用 `TimeUS` 差估。
  - HIL 板 `ATT.AEKF`＝10（模擬真值）；HIL／SITL 可能沒有 `BAT`。
  - 動態訊息（TECS、FTN*、FCN*、QWIK…）的 FMT 可能在 log 中間才出現，ID 不可寫死。

### R8. 模擬上的結論只代表模型

- **規則**：HIL（SimOnHW）與 SITL 上得到的濾波、增益上限、振盪邊界，只代表 S1d 機體模型與模擬雜訊；不能當實機上限，也**不能用模擬專用增益去壓振盪**（CLAUDE#15）。
- **為什麼**：HIL 板的陀螺雜訊與振動完全來自 `SIM_*` 模型（`libraries/AP_InertialSensor/AP_InertialSensor.cpp:1211-1216`）〔874611a〕；SITL 與板上有已知行為差異（時鐘、解鎖、RC、電池、初始模式；CLAUDE#12）〔工程〕；作者也提醒大機有本系列沒講到的差異〔作者〕[V5-02 1:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s)。
- **怎麼用**：模擬只用來驗證流程、Log 是否產生、指標程式是否算對，以及「方向」是否合理；真機數值以實機 log 為準。

### R9. 官方與影片流程不混用（尤其垂直加速度迴路）

- **規則**：QuadPlane 以官方 TP 為主幹；影片方法只當 SITL 上的交叉檢查或第二輪細調，**不把兩套流程的步長、裕度、順序拼在同一輪**。
- **已知衝突與處理**：
  - 垂直加速度：作者「P:D → 等比放大到振盪邊界 → 必要時單獨加 I」[V4-10 3:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) [V4-21 7:23](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=443s) [V4-22 7:58](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=478s) [V4-24 8:25](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s)，官方是依懸停值設 P、I、維持比例、不要調高 [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) ⇒ 不在 HIL 或實機上找垂直振盪邊界；只能在 SITL 當探索【待驗證】。
  - 作者把預設值振盪歸因於「沒有 D」並加 D [V4-16 5:59](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=359s) [V4-18 6:28](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=388s)；官方 Step 4 說 QHOVER 很少出問題，除非懸停油門非常低；Step 7 說懸停油門很低時可能聽到較快的馬達振盪，處置是學到懸停值後依它設 P、I [TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight) [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) ⇒ 對 4+1 先查官方那一條。
  - rate 的 I：作者單獨把 I 加到振盪 [V3-33 23:25](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1405s)；官方 Step 10 改 P 時 I 跟著設 ⇒ 照官方。
  - rate 的裕度：作者找到上限退一小段 [V3-30 21:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1307s)；官方退到振盪消失後再多退一段 ⇒ 流程照官方（官方的退幅是〔官方原文〕，不是本專案的建議值）；實際留多少裕度，等有實機 Log 後經 change_proposal 由使用者決定。
  - yaw 誤差濾波：作者「可能要減少」（沒給數值）[V3-36 24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)；官方 Step 3 對非向量偏航的 QuadPlane 給定初值 ⇒ 流程以官方 Step 3 的初值為起點（〔官方原文〕，不是本專案的建議值）；減少濾波只能當 SITL 實驗。
  - 首飛：作者懸停幾秒看 log [V1-45 33:54](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s)；官方有上鎖驗證、離地即放回、小輸入的程序 ⇒ 照官方。
  - `Q_M_SPIN_MAX`：作者設上限 [V1-28 24:44](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s)；官方建議維持、專業機用推力台 ⇒ 照官方。

### R10. 一次一個可歸因的變因，只和條件相近的基準比

- **規則**：每次只改一個可歸因的變因組（官方要求聯動的寫明理由，例如改 P 時 I 跟著設）；前後比較只比重量、配置、電池、風、模式、指令幅度相近的段落。
- **依據**：官方逐項調整、先 roll 後 pitch〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；作者調 P:D 比例時建議只動 P、比較單純（作者意見）[V3-25 18:43](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1123s)；roll、pitch 分開調、分開驗收 [V3-26 19:15](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1155s)；短循環的每一趟都要先有穩定懸停，懸停值收斂後前後趟才能比 [V4-13 5:06](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=306s)〔工程〕；`docs/pid_advisor.md` §5、§7。

### R11. 重大變更後回到基礎模式重驗

- **規則**：任何重大調參變更後，先在 QSTABILIZE 飛、確認無振盪，再進 QHOVER、QLOITER；不直接跳 AUTO、轉換或群飛。
- **依據**：官方要求重大變更後的飛行一律用 QSTABILIZE，高度控制器在空中測過之前不要用 QHOVER 起飛〔官方〕[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)；作者也建議（作者意見）看到振盪就改回 Stabilize、把高度控制器排除在外 [V3-17 12:56](https://www.youtube.com/watch?v=9laDDE3tv-g&t=776s)。

### R12. 移植方法，不複製數字（手冊 §7 第 1 條）

- **規則**：從影片（ArduCopter、約 8 吋槳以下）只拿**判讀方法與流程結構**；作者示範的 PID、濾波頻率、角加速度限制、SPIN 百分比、迴圈頻率等數字，不當 Pioneer／Hero 的建議值或初值。初值與步長以官方 TP（依槳徑分級）和讀回的全表為起點；名稱與單位一律依 874611a。
- **為什麼**：
  - 作者自己把系列限定在約 8 吋以下的業餘多旋翼，大機另有付費內容（本知識庫沒有取得）〔作者〕[V1-01 1:57](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s) [V4-03 1:04](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s) [V5-02 1:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s)；兩機的升力槳是 22 吋與 15 吋。
  - 官方 QuadPlane 初值表本身依槳徑分級到 20–30 吋〔官方〕[TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)。
  - 作者也說整形與限制參數沒有針對某架機的理想值〔作者〕[V5-13 5:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=322s)。
  - QuadPlane 影片的作者也說他的 P、I 只能參考，馬達、電池不同就不同〔作者〕[V7-05 1:44](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=104s)（2026-11-03 補登）。
  - Copter 參數名與單位不能照搬，部分要乘倍率〔874611a〕§5 #1、#2，`parameter_version_map.md` §4。
  - 官方與影片流程在步長、裕度、垂直加速度調法上有已知衝突（R9）。
- **怎麼檢查**：每份數值建議的「證據」欄（R16）若只有影片或其他機體的數字、沒有本機 log 或官方依據，就不出建議；參數名對 `pid_advisor/data/param_names_A8_874611a.txt`（ENABLE＝0 隱藏的子參數讀板上全表），單位依 `parameter_version_map.md` §4。

### R13. 先有安全的基本 tune，再精調（手冊 §7 第 2 條）

- **規則**：QSTABILIZE 首飛程序走完（TP Step 5）、看不到也聽不到振盪（Step 6）、QHOVER 懸停值收斂（Step 7）之前，不做高動態激勵、滿桿瞬打、自動調參、轉換或外迴圈細調。§4 任一中止條件成立，就停在目前階段、排查完再往下。
- **為什麼**：
  - 官方首飛：解鎖後立刻上鎖驗證、離地即放回、低高度小輸入、一振盪就降落〔官方〕[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)；初始穩定是一振盪就把 roll／pitch 的 P、I、D 一起大幅下調〔官方〕[TP#step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)。
  - 高度控制器在空中測過之前不要用 QHOVER 起飛〔官方〕[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)。
  - Step 10 開頭要求先完成前面所有步驟；不建議直接跳自動調參，多數 QuadPlane 要先手調才撐得住 autotune〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；評估由小輸入逐步加大，過衝或振盪就停〔官方〕[TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)。
  - 官方頁之間另有兩條替代路徑（2026-11-03 補登）：TIPS 頁把 QuickTune 放進 Step 10 取代遙控器手調〔官方〕[TIPS#tips-for-improving-quadplane-safe-operation](https://ardupilot.org/plane/docs/quadplane-reliability.html#tips-for-improving-quadplane-safe-operation)；QT 頁容許先不做 notch 跑 QUICKTUNE 再補濾波重調〔官方〕[QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)（`official_docs_notes.md` §4.1 C15、C16）。本檔主流程照 TP；要走替代路徑由使用者決定，前提仍是本規則的「先有安全的基本 tune」（Step 5–7）〔工程〕。
  - 作者用「飛→看 log→改→再飛」的短循環〔作者〕[V4-13 5:06](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=306s)；套到 4+1 時，每趟前段先留一段穩定懸停讓懸停值收斂，前後趟才能比〔工程〕。
- **怎麼檢查**：試飛卡（`templates/flight_test_card.md`）上一階段的通過條件都有 log 證據：`RATE.R` 對 `RDes` 沒有持續殘振、`PIQx` 沒有高頻能量突增、`QTUN.ThH` 已收斂且在官方正常範圍；`ERR`、`VIBE.Clip`、`BAT` 沒有 §4 的觸發徵兆。HIL 每次解鎖仍要當次同意（CLAUDE#1）。

### R14. 由內而外，但承認依賴（手冊 §7 第 3 條）

- **規則**：預設順序是 A（機械／推力／量測）→ 基本懸停（TP Step 5–6）→ 懸停推力（E 的工作點，Step 7）與濾波資料（B，Step 9）→ C（rate，Step 10）→ D（姿態與命令整形，Step 10–13）→ E（垂直外兩層）→ F（水平）；H、G 在 Step 11 評估通過後另排（§2 #15）。這是依賴關係的順序，不是教條：下層一變，就要回頭重驗依賴它的上層；上層出問題，先確認下層（R3）。
- **依賴與要回頭重驗的情況**：

  | 改了／發現什麼 | 要重驗的層 | 依據 |
  |---|---|---|
  | A：換槳、馬達、ESC、電池、重量、重心、機構對正 | 懸停推力（E）、頻譜與陷波（B）、rate（C）以上全部 | 〔官方〕[OV#overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview) [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias) |
  | E 的懸停工作點（`Q_M_THST_HOVER` 收斂值、推力曲線、電壓補償） | C：推力曲線或電壓補償不對時，同一組 rate 增益在不同油門點的實際迴路增益不同；E：垂直加速度 P、I 依懸停值設 | 〔官方〕TP 把 Step 7 排在 Step 10 rate 手調**之前**，Step 10 開頭要求先完成前面所有步驟 [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；推力曲線不線性就調不好 [TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)；〔874611a〕姿態與油門輸出一起乘電壓補償增益（`libraries/AP_Motors/AP_MotorsMatrix.cpp:216-231`）；〔原理〕推力曲線非線性時，同一輸出增量在不同油門點的推力增量不同 |
  | B：低通、陷波、PID 濾波 | C（延遲、追蹤、隱藏振盪） | R4；〔官方〕[OV#filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning) |
  | C：rate 增益 | D（角度 P、整形手感）；E、F 的外迴圈表現 | 〔作者〕[V3-01 1:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=91s) [V4-06 2:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=170s) |
  | 自動調參（QUICKTUNE 的 `QWIK_AUTO_FILTER` 會連 PID 濾波一起動；QAUTOTUNE 會設 `Q_A_ACC_*_MAX`） | B、C、D 一起重驗 | R4；〔874611a〕`libraries/AP_Quicktune/AP_Quicktune.cpp:94-99`；〔官方〕QT 頁明寫 QUICKTUNE 預設會調部分 PID 濾波 [QT#vtol-quicktune](https://ardupilot.org/plane/docs/quicktune.html#vtol-quicktune)；QAUTOTUNE 會設 `Q_A_ACC_*_MAX` 見 [TP#step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters) |
  | 外迴圈（E 垂直、F 水平）異常 | 先查 C／D 追蹤與飽和、估測與命令，再動外層 | R3、R5 |

- **怎麼檢查**：每份提案寫明動的是哪一層、這次變更之後哪些下游項目要重驗（照上表），並在試飛卡列出重驗項；上一層的結論引用的 log 若早於下層的變更，視為過期。

### R15. Roll、Pitch、Yaw 分開對待（手冊 §7 第 4 條）

- **規則**：三軸分開調、分開驗收、分開統計。roll 與 pitch 照官方「先 roll 後 pitch」；yaw 不套用 roll／pitch 的步驟：非尾坐 QuadPlane 的 yaw 由 P/I/D 主導、靠升力馬達的反扭矩差產生，混控時最先讓步，所以先處理 yaw bias 與 yaw 飽和，再談 yaw 增益。
- **為什麼**：
  - 官方 Step 10 只調 roll 與 pitch，順序是先 roll 後 pitch〔官方〕[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)；作者說除非機體完全對稱，roll 與 pitch 的理想值會不同，可以解除連動分開調〔作者〕[V3-26 19:15](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1155s)。
  - yaw：官方說 QuadPlane 的構型差異大、yaw 常需要調；非尾坐時 yaw FF 為 0、由 P/I/D 主導〔官方〕[OV#yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)；yaw 吃掉太多升力權限時，轉換中可能失去航向或 roll／pitch 穩定，要修機構〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)。
  - 官方也說多數 QuadPlane 因為質量與面積大，yaw 權限不如小四軸（用傾轉向量推力的除外）〔官方〕[BQ#general-rules](https://ardupilot.org/plane/docs/quadplane-building.html#general-rules)（2026-11-03 補登，只讀 NotebookLM 文字層）。
  - 874611a 混控 yaw 先讓步、`Q_M_YAW_HEADROOM` 保底（R6 第 3 點，`libraries/AP_Motors/AP_MotorsMatrix.cpp:274-331`）〔874611a〕。
  - yaw 的濾波初值官方另依構型給（Step 3），作者「減少 yaw 誤差濾波」不採用（R9）。
  - 4+1 有長機翼，roll 與 pitch 的轉動慣量一般不同，正是作者說的「不對稱」情況，兩軸可用的增益與響應不會一樣〔原理〕【待驗證：兩機的慣量與馬達臂幾何沒有資料】。
  - Hero 的 V 尾讓有空速時 pitch 與 yaw 的舵面輸出耦合（C 層）【工作假設，待使用者確認】。
- **怎麼檢查**：R1 的指標（追蹤誤差、延遲、過衝）分 R／P／Y 報；`PIQR`／`PIQP`／`PIQY.Flags` bit0 比例分軸統計（yaw 通常最先受限）；無風懸停 `RATE.YOut` 平均對官方門檻；一份提案只動一軸，例外要寫聯動理由（R10、R16）。

### R16. 數值建議的 9 個必填欄位（手冊 §7 第 12 條）

- **規則**：每一個數值建議都要有：**目前值、建議值、單位、相對變化、證據、預期效果、主要風險、驗證方式、回退條件**。任何一欄填不出來，就不出數值建議，改寫「暫不建議修改」並列出還缺的資料。
- **各欄要求**〔工程〕：
  1. **目前值**：取自這架機讀回的全表或 `.param`（記檔名＋sha256），不用韌體預設或別台機的值。
  2. **建議值**與 3. **單位**：用目標韌體的確切參數名與單位（874611a 的 deg、m 系；舊名要換算，`parameter_version_map.md` §4）；名稱或單位沒驗證就不准產生可匯入檔。
  4. **相對變化**：建議值／目前值（或差值，目前值為 0 時）；依官方方法聯動的參數一起列、寫明聯動理由（R10）。
  5. **證據**：log 檔名＋時間區間＋欄位＋統計，以及官方錨點或影片時間戳；量測與推論分開寫（R12：只有影片數字不算證據）。
  6. **預期效果**：寫成下一架次可以驗證的預測（哪個指標往哪個方向變），不是形容詞。
  7. **主要風險**：包括 R6 的飽和、R8 的模擬限制，以及會不會改到 HARVEST／ARC 起降計時（`Q_WP_*`、`Q_PILOT_*`）。
  8. **驗證方式**：指標定義照 `docs/pid_advisor.md` §9，只和條件相近的基準比（R10）。
  9. **回退條件**：至少涵蓋 §4 的中止條件；回退值＝目前值。
- **為什麼**：寫入前一定先全表備份、寫入後讀回確認（CLAUDE#4、#14）——「目前值」與「回退條件」就是回退的依據；一次一個可歸因的變因組（R10）要靠「相對變化」與「證據」才看得出歸因；模擬結論只代表模型（R8），「主要風險」要寫出來。
- **怎麼檢查**：用 [`templates/change_proposal.md`](../templates/change_proposal.md)：§1 變更表的 6 欄（目前值、建議值、單位、相對變化、預期效果、主要風險）＋§2 證據＋§4 驗證方式＋§5 回退條件，合起來就是這 9 欄；調參報告 [`templates/tuning_report.md`](../templates/tuning_report.md) 第 50 行要求有建議時引用 change_proposal 並列出同樣 9 欄；試飛卡的參數表另記版本確認。使用者批准前不寫入任何飛控。

---

## 4. 中止條件（先停止該調參階段、排查後再繼續）

這裡的「中止」是**停止該調參階段的變更**，不是飛行操作指令；當下的飛行安全處置（降落、切模式）由飛手依現場判斷。所有條件對應 `docs/pid_advisor.md` §2.3。

| 條件 | 觸發徵兆（Log／現場） | 為什麼停 | 依據 | 停下後先查 |
|---|---|---|---|---|
| 明顯振盪 | 目視或聽覺振盪；`RATE.R` 對 `RDes` 持續殘振；`PIQx` 高頻能量突增、`Dmod` 掉到 1 以下、`SRate` 升高；垂直 `PIQA.Err`、`QTUN.CRt`／`Alt` 持續起伏 | 官方首飛與手調都要求一振盪就停、平順降落；QuadPlane 的振盪可能外觀看不出 | 〔官方〕[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight) [TP#step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune) [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch) [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)；〔作者〕[V3-30 21:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1307s) [V4-17 6:16](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=376s) | 振盪頻率（剛體頻段或高頻）、`PIQx.D`／`P` 誰主導、濾波延遲、是否有結構共振；HIL／SITL 先排除模擬時序 |
| 動力或結構異常 | `ERR` Subsys 25（THRUST_LOSS_CHECK）、`MSG`「Potential VTOL Thrust Loss」；單顆馬達長期貼上限／下限；`ESC.RPM` 差異大、`ESC.Err` 升高、`ESC.Temp` 異常；懸停推力高於官方正常範圍；`RATE.YOut` 長期大；固定頻率的新峰 | 推力或結構不足時，任何增益都補不了，還會吃掉控制權限 | 〔874611a〕`ArduPlane/quadplane.cpp:4955-4970`；〔官方〕[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)；〔作者〕[V2-20 11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s) [V2-66 49:53](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2993s) | 槳、馬達、ESC、機架與機翼剛性、重心、馬達對正、電源線路；12S 機要確實上鎖斷電後才接近 |
| 顯著感測器／估測異常 | `VIBE` 高、`VIBE.Clip` 增加；`IMU.EG`／`EA`；`XKF4` 的 SV/SP/SH/SM 偏高、`EV` 62（EKF_YAW_RESET）、`ERR` 16／17；GPS glitch、羅盤干擾 | 控制器追的是錯的量測，增益判讀失去意義；官方把 GPS、羅盤、振動列為 Loiter 少調參的前提 | 〔官方〕[OV#loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning) [TP#using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（陀螺雜訊高是自動調參失敗原因）；〔作者〕[V1-20 19:36](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1176s) [V2-31 18:47](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1127s) | 減振、飛控安裝、羅盤位置與走線、GPS；HIL 控制用模擬真值，估測異常不會影響 HIL 控制，但會出現在 `XKF*` |
| 不明壓降 | `BAT.Volt` 相對 `VoltR` 大幅下垂、`BAT.Res` 偏高；懸停或轉換時電壓掉到最低值附近；`QTUN.ThO` 隨電壓漂移 | 電壓下陷讓推力曲線變形，調不好甚至墜機；轉換時所有馬達高出力最容易壓降 | 〔官方〕[TP#step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings) [TR#transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing) | 電池容量與 C 數、線材與接頭、`Q_M_BAT_IDX` 是否指對、電壓補償範圍；官方建議看手動轉換的電壓 |
| 反覆輸出受限 | 已離地段 `PIQx.Flags` bit0 比例偏高（yaw 最先）；`RATE.xOut` 反覆接近 ±1；`RATE.AOut` 頂上限；`MOTB.ThrAvMx` 壓低；若有啟用電流限制則 `MOTB.ThLimit`＜1 | 受限時 I 不能長、追蹤誤差不是增益造成；繼續加增益只會更飽和 | 〔874611a〕§3 R6；〔官方〕[TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias) | 推力裕度、yaw bias、命令限制（R5）、重量；先不改增益 |
| 轉換行為不符預期 | `QTUN.Trn` 長時間停在 0（AIRSPEED_WAIT）、`MODE.Rsn` 23、`CTUN.As` 達不到 `AIRSPEED_MIN`、`QTUN.Ast` 意外觸發、轉換中掉高、失去航向、壓降 | 轉換牽涉 VTOL、前推、舵面與電源，不是單一 PID 能修；而且轉換參數是使用者尚未決定的事 | 〔官方〕[TR#transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol) [TP#step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias) [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)；〔874611a〕`ArduPlane/quadplane.cpp:1478-1690` | 同樣問題在 QHOVER 是否也有；yaw bias；電源；`Q_ASSIST_SPEED` 與 `AIRSPEED_MIN` 的關係【待驗證】 |

---

## 5. Copter → QuadPlane 不可直接移植清單

影片全部針對 ArduCopter、約 8 吋以下；下面是**不能照搬**到 874611a 4+1 的項目。「874611a 作法」欄的名稱都對過 `pid_advisor/data/param_names_A8_874611a.txt`（ENABLE＝0 時隱藏的子參數另註）。

| # | Copter 作法或參數 | 為什麼不能直接移植 | 874611a 4+1 的對應 | 出處 |
|---|---|---|---|---|
| 1 | 參數「加 `Q_` 就好」 | 多數有對應但不是全部：位置控制器 4.7 改名、jerk 名在 4.7.1 與 874611a 不同、`YAW_RATE_MAX` 已移除 | `ATC_RAT_*`→`Q_A_RAT_*`、`ATC_ANG_*`→`Q_A_ANG_*`、`MOT_*`→`Q_M_*`、`PSC_POSZ/VELZ/ACCZ`→`Q_P_D_POS/D_VEL/D_ACC`、`PSC_POSXY/VELXY`→`Q_P_NE_POS/NE_VEL`、`PSC_JERK_XY/Z`→`Q_P_JERK_NE/_D`、`LOIT_*`→`Q_LOIT_*`（加 `_M`／`_MS`）、`WPNAV_*`→`Q_WP_*`、`PILOT_*`→`Q_PILOT_*`、`FRAME_CLASS/TYPE`→`Q_FRAME_CLASS/TYPE`、`MOT_PWM_TYPE`→`Q_M_PWM_TYPE`、飛手偏航率→`Q_PLT_Y_RATE` | [QP#quadplane-parameter-setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#quadplane-parameter-setup)；`parameter_version_map.md` §3–§4；[V5-05 2:13](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=133s) |
| 2 | 角度 cdeg、速度 cm/s 的數值 | 874611a 是 deg、m 系；`Q_P_D_ACC_*` 另差 ×0.1 | `Q_A_ANGLE_MAX`（deg）、`Q_A_ACC_*_MAX`（deg/s²）、`Q_LOIT_*_M`／`_MS`、`Q_WP_*`（m） | [V3-47 31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s) [PL#q-p-d-acc-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-p)；`AC_PosControl.cpp:1879-1891` |
| 3 | 垂直加速度（throttle）控制器用「P:D → 等比放大到振盪」調 | 官方依懸停值設、不要調高；大機在振盪邊界附近會變成大幅高度起伏 | 依 TP Step 7；起伏先下調 `Q_P_D_POS_P`、`Q_P_D_VEL_P` | [V4-10 3:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) [TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) [OV#altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning) |
| 4 | rate FF、D_FF 當成調參步驟 | 升力馬達不傾轉的 QuadPlane，rate FF 為 0、修正由 P/I/D 主導；D_FF 官方 QuadPlane 頁沒提 | `Q_A_RAT_*_FF` 維持讀回值；D_FF 只當 SITL 實驗【待驗證】 | [OV#roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning) [OV#yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning) [V3-13 8:59](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s) [V3-39 25:57](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1557s) |
| 5 | SERVO1–4＝Motor1–4 | Plane 的 SERVO1–4 預設是副翼、升降舵、前推、方向舵（`ArduPlane/Parameters.cpp:1358-1361`），QuadPlane 升力馬達 Motor1–n 的預設輸出從 SERVO5 起（`ArduPlane/quadplane.cpp:666-672`）〔韌體預設〕 | 讀全表確認 `SERVOn_FUNCTION`（33–36＝Motor1–4、70＝Throttle）後做 Q 馬達測試；**原廠升力馬達為 SERVO9–12**（專案紀錄的兩機原廠 4.6.3 參數檔，function 33–36；不是韌體預設的 SERVO5 起），**以讀回全表為準**；Hero 的 SERVO2／4 是 V 尾（79／80，見 §1 A 層 Log）；兩者都未經使用者確認 | [V1-22 21:26](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1286s) [V1-35 28:11](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1691s) |
| 6 | Mission Planner 的 Initial Tune Parameters、Extended Tuning 頁 | 工具是 Copter 導向，沒說會寫哪些參數；頁面分組不等於完整參數 | 直接用官方 Step 1–3 的 `Q_` 參數；一律以全表讀回的名字為準 | [V1-14 14:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=842s) [V4-07 2:56](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=176s) |
| 7 | CompassMot 羅盤干擾校正 | 874611a Plane 沒有 compassmot 處理，官方把 `COMPASS_MOTCT` 標成不要手動改 | 用飛行 log 看 `MAG` 向量隨 `BAT.Curr` 的變化（懸停與前飛分開）；要不要補償由使用者決定 | [V1-37 30:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1805s) [PL#compass-motct](https://ardupilot.org/plane/docs/parameters.html#compass-motct) |
| 8 | RC 失效保護「一律 RTL」 | QuadPlane 的 RTL 是固定翼返航；VTOL 飛行中 RC 失聯預設立即 QLAND，改 QRTL／RTL 要設 `Q_OPTIONS` 位元；參數名是 Plane 的 `THR_FAILSAFE`／`THR_FS_VALUE` | 固定翼段與 VTOL 段分開設計；本專案 Q15／Q25 未決前不寫 `THR_FAILSAFE`／`FS_*` | [V1-32 26:59](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1619s) [QP#setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#setup) [QP#rtl-mode](https://ardupilot.org/plane/docs/quadplane-parameters.html#rtl-mode) |
| 9 | 低電量失效保護「RTL」 | 同上；還要評估懸停中低電量時能不能轉換飛回 | 依飛行階段分開設計，先在 SITL 電池層驗證，由使用者決定 | [V1-30 25:55](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1555s) [QP#qrtl-mode](https://ardupilot.org/plane/docs/quadplane-parameters.html#qrtl-mode) |
| 10 | AUTOTUNE 當主要方法 | 官方 QuadPlane：不建議直接跳自動調參；QUICKTUNE 是建議方法、QAUTOTUNE 已非建議且多數韌體沒編。TIPS 頁另把 QuickTune 放進 Step 10、QT 頁容許先不做 notch 跑（2026-11-03 補登；`official_docs_notes.md` §4.1 C15、C16），都是 QUICKTUNE，不是 Copter 的 AUTOTUNE | 874611a：QAUTOTUNE 只在 SITL（`ArduPlane/qautotune.h:10-12`），HIL 板只有 QUICKTUNE（依 build 目錄證據，板上未讀確認，見 §0.3）；手調在前、自動調參結果用 log 驗收 | [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch) [TP#step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning) [V3-02 2:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s) |
| 11 | PosHold、AltHold、Loiter 模式 | Plane 沒有 PosHold；QHOVER 只定高不定點 | QSTABILIZE（油門直通）、QHOVER（定高）、QLOITER（定點） | [V5-14 6:00](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=360s) [V3-17 12:56](https://www.youtube.com/watch?v=9laDDE3tv-g&t=776s) |
| 12 | 多旋翼的 rate 響應只看馬達 | Q 模式中固定翼舵面也追同一個角速率目標，有空速時是合成響應 | 有空速段同時看 `PIDR`／`PIDP` 與舵面 `RCOU` | `ArduPlane/Attitude.cpp:155-187`；[V3-01 1:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=91s) |
| 13 | 懸停油門學習「懸停就會學」 | QuadPlane 要求空速低、前推油門低、姿態近水平等條件才學 | 學習條件見 E；轉換、前飛、強風段不會學 | `ArduPlane/quadplane.cpp:1918-1960`；[TP#step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover) |
| 14 | ESC 轉速平均驅動陷波 | 874611a 沒有 `INS_HNTCH_ESCMSK`；前推 ESC 若回報轉速會拉低平均；油門型陷波只看升力馬達 | 只讓升力馬達回報轉速、或 multi-source、或 RPM 感測器模式配遮罩【待驗證】 | [V2-09 4:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s) [PL#ins-hntch-escmsk](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-escmsk)；`AP_Vehicle.cpp:813-837` |
| 15 | 油門型／靜態陷波「過時、不要用」 | 官方仍列為可用，並明寫 QuadPlane 在 VTOL 模式可用油門型；沒有轉速遙測時是官方支援的選項 | 有轉速就優先轉速；沒有就在油門型與 FFT 之間權衡，由使用者決定 | [V2-62 46:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2809s) [PL#ins-hntch-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode) |
| 16 | 迴圈頻率與 DShot 速率照抄 | 啟用 QuadPlane 時韌體把 `SCHED_LOOP_RATE` 預設改成 300（`ArduPlane/Parameters.cpp:1365-1369`〔韌體預設，不是建議值〕；本專案疊層的 200 是現況，不是建議值），官方說重機調高沒有好處；`SERVO_DSHOT_RATE` 是迴圈頻率倍數，有官方下限 | 依實際迴圈頻率重算；用 `PM.LR` 確認 | [QP#key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters) [PL#servo-dshot-rate](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-rate) [V1-25 24:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1445s) [V2-12 6:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=384s) |
| 17 | 傾角上限只看 `ANGLE_MAX` | Q 模式取 `Q_A_ANGLE_MAX` 與固定翼限制的較小者（除非 `Q_OPTIONS` bit14） | 判讀滿桿角度時兩者都要讀 | [QP#attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters) [V3-47 31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s) |
| 18 | `LOG_BITMASK` 位元、`PIDR/PIDP/PIDA`、`CTUN.DCRt` | Plane 位元表不同（bit19 raw IMU、bit20 全速率姿態、沒有獨立 PID 位元）；Plane 的 `PIDR`／`PIDP` 是固定翼，VTOL 是 `PIQR`／`PIQP`／`PIQY`／`PIQA`；垂直調參訊息是 `QTUN` 不是 `CTUN` | 依 874611a 位元表與訊息名 | [V2-04 2:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s) [V4-15 5:40](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=340s) [V4-27 9:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=590s) [PL#log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask) |
| 19 | 「Calibrate ESCs」按鈕 | QuadPlane 用 `Q_ESC_CAL`（只在 QSTABILIZE 生效）；DShot 不需要行程校正 | PWM ESC 照官方 ESC 校正頁並拆槳 | [V1-24 23:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1415s) [PL#q-esc-cal](https://ardupilot.org/plane/docs/parameters.html#q-esc-cal) |
| 20 | 加速度計 level「機體放平」 | Plane 的 level 是固定翼與 VTOL 共用基準，VTOL 懸停姿態差用 `Q_TRIM_PITCH` 補；level 該擺什麼姿態要看 Plane 文件（本次未讀） | 依 Plane level 校正文件【待驗證】 | [V1-17 16:00](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=960s) [PL#q-trim-pitch](https://ardupilot.org/plane/docs/parameters.html#q-trim-pitch) |
| 21 | `Q_A_LAND_*_MULT`（Copter 落地降增益） | **讀碼結論**〔874611a〕：`landed_gain_reduction()` 依著地狀態把 `_land_roll_mult`／`_land_pitch_mult`／`_land_yaw_mult` 混進 `set_PD_scale_mult()` 與 `set_angle_P_scale_mult()`（`libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:288-305`），三個倍率只在這個函式裡被讀。2026-10-26 Grep：全樹 `.cpp`／`.h`／`.c`／`.lua` 只有 `ArduCopter/mode.cpp:502` 呼叫它；`ArduPlane/` 沒有呼叫點，`libraries/AC_AttitudeControl/` 裡只有宣告（`AC_AttitudeControl.h:158`）與定義。`ArduPlane/ReleaseNotes.txt:1232` 提到 `ATC_LAND_R/P/Y_MULT` 的那一行在〈Copter specific〉段，不是 Plane 的功能。沒有飛行驗證 | 參數有定義（`AC_AttitudeControl.cpp:136-155`；範圍 0.25–1、預設 1.0〔韌體預設，不是建議值〕），A8 清單也有 `Q_A_LAND_P/R/Y_MULT`（`pid_advisor/data/param_names_A8_874611a.txt:623-625`）——但「參數存在」不等於 Plane 會用：在 874611a Plane 上改它不會改變任何增益，不拿來處理地面振盪；地面振盪先回 A 層（起落架、機構），官方 TP Step 5／6 也提到長或軟的起落架可能要離地才停振 | `ArduCopter/mode.cpp:502`；`libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:136-155`、`:288-305`；[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)；`parameter_version_map.md` §5 |
| 22 | 推力裕度只算靜態懸停 | 4+1 有前推可以取代低頭（`Q_FWD_THR_USE`），機翼在有風或前飛時分擔升力與阻力 | pitch 與 roll 的需求分開評估；懸停段與移動段分開 | [V3-45 30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s) [V5-03 1:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=78s) |
| 23 | 調完 rate／angle／高度／loiter 就算完成 | QuadPlane 還有 yaw bias、推力線性化、轉換、固定翼迴路與 Q_ASSIST | 照 TP Step 1–13，Step 11 評估過才排轉換飛行 | [V5-48 23:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1394s) [TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune) |
| 24 | 下載完 log 用「Clear Logs」清 SD 卡 | 本專案硬性規則禁止送 `LOG_ERASE`、禁止刪 SD 卡日誌（CLAUDE#3） | 由使用者自己處理 SD 卡空間 | [V2-18 10:12](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=612s) |
| 25 | 自主參數與手動參數「設成一樣」 | 874611a 的 VTOL 起飛與 AUTO 的 VTOL 位置控制本來就用 `Q_PILOT_*` 設垂直限制，真正分開的只有幾對；改值會改 HARVEST／ARC 起降計時 | 先在 SITL 比較手動與 AUTO 的 `PSCD` 剖面，改值前問使用者 | [V5-47 22:48](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1368s) [V5-45 21:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1315s) |

---

## 6. 未驗證與待確認

1. **全部規則都還沒用 Pioneer 或 Hero 的實機或 HIL 飛行 log 驗證**；本檔的「已依原始碼確認」只代表 874611a 程式行為，不代表飛行表現。
2. 機型「一般 4+1、非尾坐、非傾轉」與實際跑的韌體版本，待使用者確認（`pid_advisor/README.md` 資料清單）。
3. 影片只有 ASR 字幕、沒有看畫面（Mission Planner 畫面、PID Review／Filter Review 圖表的數值都無法取得）；作者付費課程與 Patreon PDF 沒有取得。條目和 ASR 字幕的一致性，第二輪（2026-10-26）已在瀏覽器頁內對原始 ASR 字幕逐條核對（字幕未存檔；261 條通過 146、修正 115、剔除 0），本檔引用的條目沒有被剔除的；仍然核對不了的是畫面上的數值，以及 ASR 聽錯或作者沒拼出的參數名（`video_notes.md` §2.4）。
4. 官方子頁沒有讀：Notch Filtering（`common-imu-notch-filtering.html`）、QUICKTUNE（2026-11-03 例外：經 NotebookLM 文字層讀了 QT 頁的指定段落，另讀了 TIPS、BQ 兩頁的指定段落，見 `official_docs_notes.md` §1.7；其餘段落與 rst 仍沒讀）、QAUTOTUNE、QLoiter Mode、Assisted Fixed-Wing Flight、Tailsitter Tuning、Motor Thrust Scaling、Parameter Name Changes；TP 頁上的圖沒有下載。被判為「官方沒提」的條目可能在這些子頁有涵蓋。
5. 原始碼推論待 SITL 驗證：`Q_ASSIST_SPEED` 高於 `AIRSPEED_MIN` 時的實際轉換空速；`Q_PILOT_SPD_DN` 的整數截斷（[V5-32 14:44](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=884s)）；Quintuple 陷波被夾成 Triple；`Q_P_JERK_NE` 對 QLOITER 起步的影響（[V5-26 11:41](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=701s)）；`Q_WP_ACC_CNR` 對 QuadPlane 的實際作用（[V5-42 20:20](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1220s)）；`Q_OPTIONS` bit22 的 wiki 與原始碼說明不一致。
6. HIL 板映像（C8／O1）實際內嵌的預設參數、QUICKTUNE 在板上的可用性沒有讀板確認（開埠要當次同意，CLAUDE#1）。
7. WebTools PID Review／Filter Review 能否讀 Plane 的 `PIQx`、`ISBH`／`ISBD`，未確認。
8. `MOTB.FailFlags` 在四旋翼的正常值（2，見 R6；`libraries/AP_Motors/AP_MotorsMulticopter.cpp:428-441`、`libraries/AP_Motors/AP_MotorsMatrix.cpp:446-455`、`ArduPlane/quadplane.cpp:4955-4971`）與 `Q_A_LAND_*_MULT` 在 Plane 沒有作用（§5 #21：只有 `ArduCopter/mode.cpp:502` 呼叫 `landed_gain_reduction()`），都是 874611a 的**讀碼結論**（2026-10-26 在唯讀樹重新 Grep／Read 過），還沒有用 SITL 或飛行 log 驗證。`official_docs_notes.md`（官方 5 頁的筆記）裡沒有這兩項的條目，所以目前沒有官方說法可以對照；參數存在、出現在 A8 清單，不代表 Plane 會用（另一種「看得到名字但不代表有作用」的例子是 §0.3 的 `Q_YAW_RATE_MAX`：參數頁有、韌體沒有）。
9. Hero 的 V 尾（SERVO2＝79、SERVO4＝80）與 Pioneer 的傳統尾翼，來自專案紀錄的原廠 4.6.3 參數檔，實機現況待使用者確認；V 尾 pitch／yaw 舵面耦合對 Q 模式判讀的影響沒有飛行證據（§1 C、G 層）。
10. V7（2026-11-03 補登的 QuadPlane 短片）只有 ASR、畫面一格；機體、韌體、槳徑、重量不明，沒有 log。本檔引用它的地方（A、B 層、§2 #10、R12）都只當線索；「很多大機 D 設零、自己用很小的 D」和 TP Step 10 的衝突（衝突多大取決於作者的「很小」是多少，字幕判斷不了）要等實機 log（濾前頻譜、notch 前後的 D 上限）才能判斷 [V7-03 1:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s)。
