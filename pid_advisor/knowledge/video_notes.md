# 影片經驗筆記：Chris Rosser〈Complete ArduPilot Tuning Guide (ArduCopter)〉系列 → ArduPlane QuadPlane（4+1）

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../PORTING.md)。

| 項目 | 內容 |
|---|---|
| 用途 | QuadPlane PID 調參顧問的影片經驗庫。把 6 支 ArduCopter 調參影片的作者經驗逐條拆成：作者原意（轉述）→ 適用條件 → 對 4+1 QuadPlane 可移植／不應直接移植的部分 → 874611a 候選參數 → 官方交叉驗證 → 驗證方式。**只放方法與依據，不提供任何 PID 數字建議或初值**。數字一律照 §0〈數字政策〉處理：影片作者設定的 PID／濾波／限制數值不記，只記做法與比例關係；作者的判讀門檻標「作者經驗門檻」；官方文件的數值與公式標「官方文件原文」；874611a 的預設值標「韌體預設」。這些都不是本專案的建議值。 |
| 資料來源 | (1) YouTube 頻道 Chris Rosser 的 6 支影片（見 §1 總表），只用播放器載入的**英文自動字幕（ASR）**，沒有人工字幕、沒有看影片畫面。第一輪條目依擷取代理的繁中轉述筆記寫成（筆記已不保留，不當出處）；第二輪（2026-10-26）在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）。影片內容的出處一律是影片連結＋時間戳；(2) ArduPilot 官方 Plane 文件 5 頁：[VTOL Tuning Overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html)、[Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)、[QuadPlane Parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html)、[Transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html)、[Plane 全參數表（latest）](https://ardupilot.org/plane/docs/parameters.html)；(3) 874611a 唯讀原始碼（`//wsl.localhost/Ubuntu-22.04/home/windows-wsl/ardupilot-airframe`）與 A8 參數名清單 `pid_advisor/data/param_names_A8_874611a.txt`；原始碼研究資料已搬進 repo 的 [`data/`](./data/README.md)（S1／S2／S3、renames、pmap_final，見 §0）。 |
| 擷取日期 | 2026-10-26（字幕擷取、官方網頁抓取、原始碼核對、第二輪字幕核對都在這天）。 |
| 版本範圍 | 見下方〈版本範圍〉。一句話：影片是 ArduCopter（作者沒說版本，參數名是 4.6 以前的 Copter 命名）；本檔的 QuadPlane 參數名、單位、預設值一律以 **ArduPlane V4.8.0-dev 874611aa** 為準，和原廠參數檔的 4.6.3、Pioneer 出廠的 4.7.1 都有差異。實機韌體版本（候選 4.6.3／4.7.1／874611a）還沒經使用者確認。 |
| 狀態 | 共 261 條條目，做過兩輪對抗式核對。**第一輪**只對照擷取代理的轉述筆記（V1 另參考擷取當天瀏覽器分頁暫存的 ASR 精簡字幕；兩者都沒有存檔、已不保留）：191 條通過、70 條修正。**第二輪（2026-10-26）**在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔），六支全部核完：146 條通過、115 條修正、0 條剔除（V1 31／15／0、V2 45／22／0、V3 33／16／0、V4 8／27／0、V5 21／27／0、V6 8／8／0，依序是通過／修正／剔除；各條的判定與理由在該條「字幕核對」欄）。修正多半是時間戳（起點或終點和字幕差超過 15 秒）、作者原意的歸屬或語氣，以及依數字政策拿掉作者設定的數值。第二輪核對的是「條目和 ASR 字幕一致」；影片畫面上的數值、ASR 聽錯或作者沒拼出的參數名仍然無法核對（見 §2.4）。條目也對官方 5 頁與 874611a 原始碼做了交叉驗證。**沒有任何一條經過 SITL 或實機飛行驗證**；96 條含【待驗證假說】層級。未驗證與未決項目見 §2.4 與 §9。 |
| 著作權處理 | V1–V6 的字幕全文沒有進 repo，也沒有存成任何檔案（V7 的整份 ASR 曾經在第九輪原始紀錄 `nlm/pid_advisor_round9/raw/P5.json` 裡，2026-11-03 已遮蔽，推送前也改寫了本地 commit，遮蔽前的版本不在任何分支的歷史裡；見 §10）；本檔是整理者的繁中轉述＋時間戳（第二輪核對時以 15 秒為容許誤差，見 §0）。作者原話不做大段引用：第二輪「字幕核對」欄為了標出核對位置，引用少於 10 個英文字的短語（寫成「原話近似「…」」）；為了辨識參數，少數地方保留 ASR 誤聽的參數名片段與 Mission Planner 介面標籤。官方文件為 CC BY-SA 3.0（© ArduPilot Dev Team），本檔以轉述為主，少數英文短引都附頁面與章節。 |
| 補登（2026-11-03） | §10 另收 1 支**不屬 Rosser 系列**的 QuadPlane 短片：Han_Fpv〈Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot)〉（[`sqXzf9jb9SQ`](https://www.youtube.com/watch?v=sqXzf9jb9SQ)，2:17，英文 ASR），5 條條目 [V7-01](#v7-01)–[V7-05](#v7-05)。來源是 NotebookLM 第九輪（[`nlm/PID_ADVISOR_NLM_zh.md`](nlm/PID_ADVISOR_NLM_zh.md) §3.2 C-3），條目直接對原始 ASR 寫成並核對時間戳（這次抓的字幕未存檔；第九輪 [`nlm/pid_advisor_round9/raw/P5.json`](nlm/pid_advisor_round9/raw/P5.json) 裡原本的整份 ASR 已於 2026-11-03 遮蔽，見 §10）。機體、韌體、槳徑不明；對 D 的說法（V7-03）只當 A／B 層的待驗證線索，其餘條目只當旁證。本表「狀態」列與 §0、§2.4、§9 的條數統計都只算 V1–V6 的 261 條。 |
| 機型假設 | 一般 4+1 QuadPlane（四顆固定升力馬達＋一顆前推；非尾坐、非傾轉）。這是**工作假設，待使用者確認**；實機韌體版本也待確認。影片是 ArduCopter，這兩件事影片解決不了（第二輪核對時 V2、V4 確認字幕全片沒提韌體版本）。專案紀錄的兩型機：Pioneer（翼展 3.2 m、12S、22 吋升力槳）、Hero（翼展 2.18 m、6S、15 吋升力槳）；板上參數 `Q_FRAME_CLASS` 1、`Q_FRAME_TYPE` 1、`Q_TILT_ENABLE` 0、`Q_TAILSIT_ENABLE` 0。 |
| 相關檔 | 工作手冊 [`docs/pid_advisor.md`](../../docs/pid_advisor.md)（控制分層代碼 A–I 的定義在 §6）；同目錄的 `parameter_version_map.md`（參數改名與單位換算）、`official_docs_notes.md`（官方頁面與 wiki commit）、`quadplane_tuning_rules.md`、`experience_table.md`、`source_registry.md`；原始碼研究資料 [`data/README.md`](./data/README.md)。 |

### 版本範圍

- **影片**：ArduCopter，錄於 2025-02～2025-06。作者沒有說韌體版本（第二輪對原始 ASR 核對時，V2、V4 都確認字幕全片沒提）；條目裡「Copter 4.5／4.6、cm 或 centidegree 單位」是整理者依參數名推論。[V3-47](#v3-47) 作者明說他版本的 `ANGLE_MAX` 以 centidegree 計，整理者依此與參數名推定是 Copter 4.5／4.6，推不出確切版本。
- **本檔的參數名、單位、預設值**：ArduPlane V4.8.0-dev `874611aa`（上游基底 `85d417ee`＝2026-04-06 master，加 AeroPlan 機體 preset 補丁）。版本研究（[`data/renames.md`](./data/renames.md)、[`data/README.md`](./data/README.md)）比對過 AC_PosControl、AC_AttitudeControl、AC_PID、HarmonicNotchFilter、quadplane.cpp 等關鍵檔，和上游 `85d417ee` 逐位元相同，所以補丁沒有改到調參相關程式碼。
- **和 4.6.3（原廠參數檔）的差異**：4.6.3 → 4.7.x／874611a 有一大批 QuadPlane 參數改名，單位多半從 cm 改成 m、從 centidegree 改成 degree。例：`Q_P_ACCZ_P/I/D` → `Q_P_D_ACC_P/I/D`，數值 ×0.1（874611a `AC_PosControl.cpp:1880-1891` 的轉換表；同檔 :198-201 的參數說明寫明從 4.6 升級要 ×0.1），`IMAX` 另有換算；`Q_ANGLE_MAX`（cdeg）→ `Q_A_ANGLE_MAX`（deg）；`Q_LOIT_SPEED`（cm/s）→ `Q_LOIT_SPEED_MS`（m/s）；`Q_WP_SPEED` → `Q_WP_SPD`；`Q_P_VELXY_*` → `Q_P_NE_VEL_*`。韌體只在開機時把 EEPROM 裡的舊值自動換算一次；用名稱寫入（載入 .param、`PARAM_SET`、SITL `--defaults`）不會換算，舊名會被拒收或靜默略過。完整對照與倍率依據見 `parameter_version_map.md` 與 [`data/renames.md`](./data/renames.md)（每條附檔名:行號）。
- **和 4.7.1（Pioneer 出廠）的差異**：4.7.1（`dbe79216`，2026-08-31）的程式碼比 874611a 的上游基底新；兩者的改名換算表相同。本檔用到的範圍內，已知唯一的名稱差異是 jerk：4.7.1 與官方 latest 文件叫 `Q_P_NE_JERK`／`Q_P_D_JERK`，874611a 叫 `Q_P_JERK_NE`／`Q_P_JERK_D`（`AC_PosControl.cpp:129-145`，同儲存索引 10／11）。照官方文件的名字寫進 874611a 會失敗。
- **官方文件版本**：latest 參數頁比 874611a 新（例如多了 `INS_HNTCH_ESCMSK`、`INS_HNTC4_*`），而 Overview 頁的 Altitude Tuning 還寫舊名 `Q_P_POSZ_P`。參數存在與否、預設值與單位一律以 874611a 原始碼為準。

## 0. 讀法

每條條目的欄位：

| 欄位 | 意思 |
|---|---|
| 編號＋時間戳 | `Vn-mm`；時間戳連到影片該秒（`&t=秒數s`），範圍是作者講這件事的區間。第二輪（2026-10-26）以原始 ASR 字幕段落的開始時間核對：起點或終點和字幕差超過 15 秒的已更正，15 秒以內的不改，所以和字幕最多可能差 15 秒；字幕的實際起訖寫在各條「字幕核對」欄。第二輪唯一一個核對時沒有給更正值的結束點（[V3-47](#v3-47) 的 32:47），之後確認 32:31–32:47 有作者的總結、結束點有字幕依據，不改 |
| 領域 | 控制分層代碼（下表） |
| 類型 | 作者陳述（142 條）／作者意見（53）／作者示範（40）／作者講述的一般原理（25）／作者示範觀察（1，只有 [V4-16](#v4-16)）。條數是第二輪改類型後重算的：[V1-02](#v1-02)、[V1-03](#v1-03) 改為作者陳述，[V3-17](#v3-17)、[V3-48](#v3-48) 改為作者意見，[V4-16](#v4-16) 由作者示範改為作者示範觀察 |
| 證據層級 | 這條內容裡各部分的依據種類（下表）；一條可以有多種 |
| 字幕核對 | 兩輪核對的結果。第一輪只對照擷取代理的轉述筆記（V1 另參考擷取當天瀏覽器分頁暫存的 ASR 精簡字幕；兩者都已不保留），結果是通過或已依核對意見修正。第二輪（2026-10-26）在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔），寫成「第二輪（2026-10-26）：…——通過／已修正（改了什麼）」，後面附第一輪的結果。第二輪核對的是條目和 ASR 字幕一致，不含影片畫面；ASR 本身聽錯的參數名仍是推定（看「ASR 註記」） |
| 作者原意（轉述） | 作者說了什麼，用整理者自己的話寫；第二輪起以核對者對原始 ASR 的精簡轉述為準 |
| 適用條件 | 作者說的、或可以推出的前提（機型、槳徑、版本…） |
| 對 QuadPlane 可移植／不應直接移植 | 方法層次能借什麼、哪些數字或做法不能搬 |
| 4+1 轉譯 | 放到 4+1 QuadPlane（VTOL 段）時該怎麼做；只寫方法，不給數值 |
| 候選 QuadPlane 參數 | 874611a 對應參數、存在與否、單位、預設值與原始碼行號 |
| 官方交叉驗證 | 和官方 5 頁的比對狀態、說明與出處 |
| 驗證方式 | 要用哪些 Log 欄位、在 SITL 還是實機驗 |
| ASR 註記 | 參數名是作者唸的、ASR 誤聽後推定的，或代理對應的；第二輪起附出處（影片連結＋時間戳），不再以轉述筆記當出處 |

**領域代碼**（A–I 同工作手冊 §6；X 是本檔自加）：

| 代碼 | 層 | 本檔條目數 |
|---|---|---|
| A | 機械／動力／量測基礎 | 34 |
| B | 濾波 | 61 |
| C | VTOL rate 內迴圈 | 29 |
| D | VTOL 姿態與命令整形 | 10 |
| E | VTOL 垂直 | 40 |
| F | VTOL 水平（Loiter／航點） | 31 |
| G | 固定翼 | 0 |
| H | 轉換 | 0 |
| I | 外部控制 | 0 |
| X | 跨層：範圍、流程、工具、GCS 操作 | 56 |

G（固定翼）、H（轉換）、I（外部控制）沒有條目：這系列是 Copter 教學，完全沒有談固定翼、轉換或外部控制。這三層在 4+1 上一定要另外處理，不能從本檔推。

上表與〈類型〉欄的條數只算 V1–V6。2026-11-03 補登的 §10（V7，5 條）另計：A 2（[V7-01](#v7-01)、[V7-03](#v7-03)）、C 2（[V7-02](#v7-02)、[V7-04](#v7-04)）、X 1（[V7-05](#v7-05)）；類型是作者示範 3、作者意見 2。V7 雖然是 QuadPlane，也沒有談固定翼或轉換。

**證據層級**：

| 層級 | 意思 | 出現條數 |
|---|---|---|
| 作者明確說明 | 影片作者明說的（含作者意見）；2026-10-26 第二輪已對原始 ASR 字幕逐條核對 | 258 |
| 官方明確要求 | ArduPilot 官方文件明寫的要求、建議或行為說明；語氣（must／should／通常最好）在官方說明裡註明 | 153 |
| 一般控制原理 | 串級、頻寬、雜訊、延遲等通用控制知識，不依賴特定來源 | 70 |
| 本專案工程建議 | 整理者的建議（方法、流程、驗證方式），不是作者或官方說的；**不含任何數值建議**（見下方〈數字政策〉） | 123 |
| 待驗證假說 | 代理的推論，或還沒經 SITL／Log 實測的說法 | 96 |

**官方交叉驗證狀態**：

| 狀態 | 意思 | 條數 |
|---|---|---|
| 一致（consistent） | 官方明確支持同樣做法 | 47 |
| 部分涵蓋／條件不同（partial） | 官方只涵蓋一部分（例如只有參數定義），或條件不同 | 130 |
| 衝突（conflict） | 官方要求不同；兩邊的適用條件分開寫，不可混用 | 15 |
| 官方未涵蓋（not_covered） | 官方 QuadPlane 文件與參數說明沒有提（不代表錯，只是沒有官方依據） | 69 |

**條目裡引用的研究資料**：原始碼研究資料已搬進 repo 的 [`data/`](./data/README.md)，條目裡的引用都指這些檔（條目裡的行號一律是 874611a 原始碼行號，可以直接到唯讀樹查）：

| 引用 | 檔 | 內容 |
|---|---|---|
| `data/S1.md`／`data/S1.json` | [`data/S1.md`](./data/S1.md)、[`data/S1.json`](./data/S1.json) | 874611a 的 Q 姿態／角速度內迴圈、AC_PID、馬達（`Q_M_*`）、陀螺濾波與 harmonic notch、batch sampler |
| `data/S2.md`／`data/S2.json` | [`data/S2.md`](./data/S2.md)、[`data/S2.json`](./data/S2.json) | 位置控制器（`Q_P_*`）、Loiter、WP、轉換與 assist、`Q_OPTIONS`、固定翼 rate 控制器；「陷阱 Gn」是 `data/S2.md` §3 的編號 |
| `data/S3.md`／`data/S3.json` | [`data/S3.md`](./data/S3.md)、[`data/S3.json`](./data/S3.json) | DataFlash message 欄位／單位／寫入條件、PID Flags、Plane 模式編號、`LOG_BITMASK`；「陷阱 n」是 `data/S3.md` §6 的編號 |
| `data/renames.md`／`data/renames.json` | [`data/renames.md`](./data/renames.md)、[`data/renames.json`](./data/renames.json) | 4.6.3 → 4.7.1 → 874611a 的改名、單位與倍率（結論整理在同目錄 `parameter_version_map.md`） |
| `data/pmap_final.json` | [`data/pmap_final.json`](./data/pmap_final.json) | 機器可讀的參數／Log／模式對照（只放有原始碼依據的） |

「〔單位：`data/S1.json`〕」＝單位取自 S1 對 874611a `@Units` 的整理；「未列 @Units」＝原始碼裡該參數沒有 `@Units`。`data/` 檔內若出現 `…/scratchpad/…` 路徑，是產生當天的暫存位置，已不存在，要重驗請照「檔名:行號」回原始碼。官方 Tuning Process 頁在擷取當天的文字存檔（舊稿稱 tuning_process.txt）只放在當天的暫存目錄，沒有進 repo、已不保留；引用官方一律用頁面網址＋章節錨點，版本以 wiki commit 為準（Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`、Transitions `d5e84012e9`；見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。影片內容的出處一律是影片連結＋時間戳；擷取代理的轉述筆記已不保留，不當出處。

**數字政策**（2026-10-26 起全檔適用；§3–§8 各節的「條目」標題下另有一段該節的「數字標示」）：

- **官方文件**的數值、範圍、公式（例如 FLTD＝`INS_GYRO_FILTER`/2、`Q_P_D_ACC_I`＝0.2×`Q_M_THST_HOVER`、依槳徑的 `INS_GYRO_FILTER` 起點）可以記錄，一律標「官方文件原文（頁面＋wiki commit）」：這是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體。表格裡簡寫成〔官方原文〕。全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，以擷取日 2026-10-26 的 latest 頁為準。
- **影片作者**設定的 PID／濾波／限制數值（例如他 8 吋機的 P、D 值）**不記數字**，只記方法與比例關係的做法（例如「先定 P:D 比例，再等比放大」）。作者的步進或退回幅度（每次 ×1.1、退一到兩成）算方法，可以記，但標作者經驗（Copter 小機），未經驗證。作者用來判讀的經驗門檻（例如 -50 dB、CompassMot 30 %／60 %）可以記，但標「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」。
- **874611a 原始碼**的預設值、範圍、單位可以記（附檔名:行號），標「韌體預設，不是建議值」；表格裡簡寫成〔韌體預設〕。repo 的 SITL 疊層、board 層、HIL 內嵌預設檔裡的值是本專案現況的描述，也不是建議值。
- 知識庫任何地方都**不提出「本專案建議值」**；證據層級「本專案工程建議」只談方法、流程與驗證，不含數值。數值只能在有實機 Log 之後、經 change_proposal 由使用者批准。

**874611a 存在欄**：「存在」＝在 874611a 原始碼有定義；A8 清單（SITL、`Q_ENABLE=1` 讀回）沒列的子參數，多半是上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。「不存在」＝Copter 專用名、舊版名或官方 latest 才有的名字。「未確認」＝要看板子編譯設定（例如 `SERVO_BLH_*`），要讀板上全表才知道。

## 1. 影片總表

| # | 標題 | URL | 長度 | 發布日 | 字幕種類 | 取得狀態 | 條目數 | 第二輪核對（通過／修正／剔除） | 課程宣傳 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [Part 1 - Hardware and Setup: Complete ArduPilot Tuning Guide (ArduCopter)](#video-1) | <https://www.youtube.com/watch?v=4pkSnBqA_m4> | 35:46 | 2025-02-21 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（911 個事件，最後一筆 35:42）逐條核對 | 46 | 31／15／0；未收錄主題 0 | 否（片中有宣傳段，見各節） |
| 2 | [Part 2 - Gyro Filters: Complete ArduPilot Tuning Guide (ArduCopter)](#video-2) | <https://www.youtube.com/watch?v=qiA7bCsXBFg> | 51:48 | 2025-03-07 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（1310 段，最後一段 51:43）逐條核對 | 67 | 45／22／0；未收錄主題 0 | 否（片中有宣傳段，見各節） |
| 3 | [Part 3 - PIDs: Complete ArduPilot Tuning Guide (ArduCopter)](#video-3) | <https://www.youtube.com/watch?v=9laDDE3tv-g> | 34:09 | 2025-03-18 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（870 段，最後一段 34:04）逐條核對 | 49 | 33／16／0；未收錄主題 0 | 否（片中有宣傳段，見各節） |
| 4 | [Part 4 - Throttle Controller: Complete Ardupilot Tuning Guide (Arducopter)](#video-4) | <https://www.youtube.com/watch?v=PTUjHXT0M4Q> | 14:21 | 2025-04-07 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（405 段，最後一段 14:17）逐條核對 | 35 | 8／27／0；未收錄主題 0 | 否（片中有宣傳段，見各節） |
| 5 | [Part 5 - Autonomous Navigation: Complete Ardupilot Tuning Guide (Arducopter)](#video-5) | <https://www.youtube.com/watch?v=oG2sWS6ig0M> | 25:17 | 2025-04-25 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（682 段，最後一段 25:13）逐條核對 | 48 | 21／27／0；未收錄主題 1（[18:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1082s)，見 §9.2） | 否（片中有宣傳段，見各節） |
| 6 | [Ardupilot tuning course for Multicopters (ArduCopter)](#video-6) | <https://www.youtube.com/watch?v=nIgLfvyRhKk> | 9:58 | 2025-06-17 | ASR（英文自動字幕；無人工字幕） | 已取得並讀完；字幕未存檔。第二輪對原始 ASR（275 個事件，最後一個 09:53）逐條核對 | 16 | 8／8／0；未收錄主題 0 | 是（整支是付費課程的宣傳與課綱） |
| 7 | [Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot)](#video-7)（Han_Fpv，**不屬 Rosser 系列**；2026-11-03 補登） | <https://www.youtube.com/watch?v=sqXzf9jb9SQ> | 2:17 | 2026-04-15 | ASR（英文自動字幕；無人工字幕；畫面有燒錄的中英字幕） | 已取得並讀完；字幕未存檔。NotebookLM 文字層（2,362 字元）＋影片頁轉錄稿面板（70 段，最後一段 02:15），條目直接對原始 ASR 寫成 | 5 | —（沒有兩輪核對；2026-11-03 寫入時逐條對過時間戳） | 否 |

「取得狀態」的兩輪：第一輪條目依擷取代理的繁中轉述筆記寫成、也只對照轉述筆記核對（V1 另參考擷取當天瀏覽器分頁暫存的 ASR 精簡字幕；兩者都沒有存檔、已不保留）；第二輪（2026-10-26）在瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕，逐條比對；字幕只在頁內讀，核完就清掉頁內暫存、關閉分頁，沒有存成任何檔案。段數與最後一段的時刻取自各影片節首。

合計 261 條條目；第二輪通過 146、修正 115、剔除 0（見 §9.1），未收錄主題 1 個（見 §9.2）。6 支都是同一作者（Chris Rosser，AOS RC），對象都是 ArduCopter、約 8 吋槳以下的業餘多旋翼——作者自己劃的範圍。Pioneer（22 吋）與 Hero（15 吋）都在範圍外，而且是 QuadPlane。

第 7 支（§10）是另一位作者的 QuadPlane 短片，2026-11-03 補登，條目 5 條，不算進上面的 261 條與兩輪核對統計；機體與韌體不明，D 的說法只當 A／B 層的待驗證線索，其餘只當旁證。

## 2. 跨影片重點與索引

### 2.1 先讀這幾點

1. **範圍**：作者明說這套免費系列只適用約 8 吋槳以下的業餘機，大機請看付費課程（[V1-01](#v1-01)）。本檔所有作者數值都只能當「小機條件下的一個資料點」。
2. **調參順序**：作者是「濾波 → rate → angle → 垂直 → 水平 → 航點」（[V1-02](#v1-02)、[V6-14](#v6-14)）；官方 QuadPlane Tuning Process 把 QHOVER 懸停學習與垂直加速度環初設排在陷波與手調 rate 之前，兩者不同。對 4+1 以官方流程為主幹（見 [V1-02](#v1-02) 的官方說明）。
3. **垂直加速度環是最大的衝突點**：作者用「P:D 比例 → 等比放大到振盪邊界 → 必要時單獨加 I」（[V4-10](#v4-10)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V4-24](#v4-24)），官方則依懸停推力設 `Q_P_D_ACC_P` 與 I，並說這兩個值不要調高、流程裡沒有調 D。4+1 以官方為基準，作者流程只能當 SITL 探索實驗。
4. **rate 迴路**：作者順序 D → P → I → D_FF → FF；官方 Step 10 是先 D 後 P、I 跟著 P 設成相等（[V3-15](#v3-15)、[V3-33](#v3-33)）。yaw 誤差濾波作者說「可能」要減，官方對非向量偏航的 QuadPlane 給定值（[V3-36](#v3-36)）。
5. **單位與改名陷阱**：Copter 的 `ANGLE_MAX` 是 centidegree，874611a 的 `Q_A_ANGLE_MAX` 是 degree（[V3-47](#v3-47)）；`Q_P_*`、`Q_LOIT_*`、`Q_WP_*` 在 4.7 起改名改單位（§版本範圍）。照影片抄名字或數值會寫到不存在的參數或錯 100 倍。
6. **濾波**：油門型陷波（`INS_HNTCH_MODE` 1）在 Plane 只看升力馬達的推力輸出（874611a AP_Vehicle.cpp:801-838，讀 `AP::motors()`），固定翼巡航時追不到前推馬達的振動（[V6-06](#v6-06)）；ESC 遙測型（MODE 3）會平均所有有回報轉速的 ESC（AP_Vehicle.cpp:890、AP_ESC_Telem.cpp:60-80），前推 ESC 有遙測時也會算進去、懸停時拉低平均，開 multi-source 時前推也會變成一個來源（[V2-09](#v2-09)、[V2-43](#v2-43)）；874611a 沒有 `INS_HNTCH_ESCMSK`，無法用參數把前推排除；RPM 型（MODE 2）配 `RPM1_TYPE` 5 時，依 `RPM1_ESC_MASK` 只平均遮罩內的通道（[V2-11](#v2-11)）〔874611a 原始碼〕。4+1 的前推振動要另外處理；陷波基準資料依官方要無操縱懸停（[V2-28](#v2-28)）。
7. **本專案禁止的作者建議**：作者建議用 Mission Planner 的 Clear Logs 清 SD 卡（[V2-18](#v2-18)）——本專案永不送 `LOG_ERASE`、不刪 SD 卡日誌（CLAUDE#3），不採用。MP 下載 log／讀參數若走 MAVFTP，對 CubeBlack（Hero）違反 CLAUDE#2（[V1-11](#v1-11)、[V2-17](#v2-17)、[V4-14](#v4-14)）。
8. **HIL 不能拿來定濾波與振動相關數值**：HIL 板的 IMU 是模擬值、`AHRS_EKF_TYPE=10`，陷波、羅盤、振動相關的結論只能用真機資料（例如 [V2-07](#v2-07)、[V1-03](#v1-03)）；也不可用模擬專用增益去壓振盪（CLAUDE#15）。

### 2.2 官方衝突條目一覽

這些條目的作者做法和官方 QuadPlane 文件（或 874611a 實作）不同。對 4+1 一律先看官方那一邊；作者做法只能在 SITL 當流程外的實驗。

「作者說法」摘自各條目第二輪更正後的「作者原意」（2026-10-26 同步）；作者設定的 PID／濾波／限制數值依 §0〈數字政策〉不記，步進與退回幅度（×1.1、加一到兩成、退 10–20 %）是作者經驗（Copter 小機），未經官方或本專案驗證。

| 條目 | 領域 | 作者說法（摘自該條「作者原意」） |
|---|---|---|
| [V1-28](#v1-28) | A | 作者把 `SPIN_MAX` 設到可設範圍的上限，理由是 DShot 在油門頂端沒有死區（設定值不記）。 |
| [V1-32](#v1-32) | X | 遙控失效保護要啟用，動作設成一律 RTL；作者說他提到的那個失效 PWM 門檻值就可以用（作者數值依數字政策不記）。 |
| [V1-45](#v1-45) | X | 第一次懸停用 Stabilize，在空曠場地做（萬一異常不會撞到東西）：解鎖、起飛、懸停幾秒、降落，再看日誌、正式開始調參。 |
| [V2-28](#v2-28) | X | 設好轉速陷波（可能加 FFT）之後的收資料飛行，只要簡單懸停、或許再加些緩慢升降，不必激烈或快速飛行。 |
| [V3-06](#v3-06) | C | 作者的概念方塊圖裡，D 項是對實際角速率（量測值）微分，不是對誤差微分；圖沒有指明是哪一版韌體的實作。 |
| [V3-33](#v3-33) | C | 如果要調 I，每次加一到兩成，直到 log 出現 I 項振盪再退回；各軸分開調，不對稱的機體各軸上限可能不同。 |
| [V3-36](#v3-36) | C | 作者說可能也要減少 yaw 的誤差濾波，讓 yaw 反應快一些（沒有給數值）。 |
| [V3-47](#v3-47) | D | 在 Full Parameter List 設 `ANGLE_MAX`（作者的版本以 centidegree 計；設定值不記），並把 `PSC_ANGLE_MAX`（位置保持模式的傾角上限）設 0，讓它沿用 `ANGLE_MAX`。 |
| [V4-10](#v4-10) | E | 流程和 rate 控制器相同：先調 P:D 平衡，再一起放大 P／I／D 以減少 PID 誤差、讓響應更緊，必要時最後才單獨調 I。 |
| [V4-18](#v4-18) | E | 壓振盪的對策是降 P、加少量 D：作者第二趟把 P 降到約原值一半，D 從 0 加上一個很小的值（數字不記）。 |
| [V4-21](#v4-21) | E | P:D 定好後，P、I、D 同乘一個倍數（作者每步 ×1.1），維持 P/D、P/I 比例，等於控制器特性不變、只讓響應更緊。 |
| [V4-22](#v4-22) | E | 持續放大，直到 log 出現振盪或聽到抽動為止；作者認為這是 D 的絕對值過高造成自激，出現後三項一起退 10–20 %。 |
| [V4-24](#v4-24) | E | 若要最快修正長期誤差，可以只動 I，每次加 10 %，加到 log 出現振盪，再退 10–20 % 取穩定上限。 |
| [V5-25](#v5-25) | F | 作者在 [00:11:27](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=687s)（條目起點 00:11:26）把 `LOIT_ACC_MAX`（代理依走樣的 ASR 對應）講成 loiter 的最大加速度，決定多快加速到最高速；這和他 [02:36](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=156s) 說的「修正位置誤差的最大加速度」不是同一個定義。 |
| [V6-14](#v6-14) | X | 作者把課程排成由最底層控制器往上，上一層調好才進下一層；首次試飛之後的順序是陀螺濾波 → rate PID → angle → AltHold → Loiter → 自主航點導航，完成後涵蓋所有相關調參參數；作者沒給各步的驗收標準。 |
| [V7-03](#v7-03) | A | （2026-11-03 補登，Han_Fpv 的 QuadPlane 短片）大翼展、3D 列印的機體剛性不夠，D 太高會高頻抖；作者說很多大型機的 D 調成零，他自己用他說的很小的 D（數值不記；是否低於韌體預設字幕判斷不了）。官方 Step 10 是 D 加到振盪再退、notch 好後 D 常比預設大很多；【推論】差在有沒有先處理 notch 與結構共振。 |

### 2.3 領域索引

| 領域 | 條目 |
|---|---|
| A 機械／動力／量測基礎 | [V1-03](#v1-03)、[V1-04](#v1-04)、[V1-05](#v1-05)、[V1-06](#v1-06)、[V1-07](#v1-07)、[V1-08](#v1-08)、[V1-13](#v1-13)、[V1-16](#v1-16)、[V1-17](#v1-17)、[V1-18](#v1-18)、[V1-19](#v1-19)、[V1-20](#v1-20)、[V1-21](#v1-21)、[V1-22](#v1-22)、[V1-23](#v1-23)、[V1-24](#v1-24)、[V1-25](#v1-25)、[V1-26](#v1-26)、[V1-27](#v1-27)、[V1-28](#v1-28)、[V1-33](#v1-33)、[V1-34](#v1-34)、[V1-35](#v1-35)、[V1-36](#v1-36)、[V1-37](#v1-37)、[V1-38](#v1-38)、[V2-13](#v2-13)、[V2-31](#v2-31)、[V2-32](#v2-32)、[V2-38](#v2-38)、[V2-39](#v2-39)、[V2-64](#v2-64)、[V6-02](#v6-02)、[V6-03](#v6-03)、[V7-01](#v7-01)、[V7-03](#v7-03) |
| B 濾波 | [V1-39](#v1-39)、[V1-40](#v1-40)、[V1-41](#v1-41)、[V1-43](#v1-43)、[V1-44](#v1-44)、[V2-02](#v2-02)、[V2-03](#v2-03)、[V2-05](#v2-05)、[V2-06](#v2-06)、[V2-07](#v2-07)、[V2-08](#v2-08)、[V2-09](#v2-09)、[V2-10](#v2-10)、[V2-11](#v2-11)、[V2-12](#v2-12)、[V2-14](#v2-14)、[V2-15](#v2-15)、[V2-19](#v2-19)、[V2-20](#v2-20)、[V2-21](#v2-21)、[V2-22](#v2-22)、[V2-23](#v2-23)、[V2-24](#v2-24)、[V2-25](#v2-25)、[V2-26](#v2-26)、[V2-27](#v2-27)、[V2-29](#v2-29)、[V2-30](#v2-30)、[V2-33](#v2-33)、[V2-34](#v2-34)、[V2-35](#v2-35)、[V2-36](#v2-36)、[V2-37](#v2-37)、[V2-40](#v2-40)、[V2-41](#v2-41)、[V2-42](#v2-42)、[V2-43](#v2-43)、[V2-44](#v2-44)、[V2-46](#v2-46)、[V2-47](#v2-47)、[V2-48](#v2-48)、[V2-49](#v2-49)、[V2-50](#v2-50)、[V2-51](#v2-51)、[V2-52](#v2-52)、[V2-53](#v2-53)、[V2-54](#v2-54)、[V2-55](#v2-55)、[V2-56](#v2-56)、[V2-57](#v2-57)、[V2-58](#v2-58)、[V2-59](#v2-59)、[V2-60](#v2-60)、[V2-61](#v2-61)、[V2-62](#v2-62)、[V2-63](#v2-63)、[V2-65](#v2-65)、[V3-28](#v3-28)、[V3-37](#v3-37)、[V6-05](#v6-05)、[V6-06](#v6-06) |
| C VTOL rate 內迴圈 | [V1-14](#v1-14)、[V3-04](#v3-04)、[V3-05](#v3-05)、[V3-06](#v3-06)、[V3-07](#v3-07)、[V3-08](#v3-08)、[V3-09](#v3-09)、[V3-10](#v3-10)、[V3-11](#v3-11)、[V3-12](#v3-12)、[V3-13](#v3-13)、[V3-14](#v3-14)、[V3-22](#v3-22)、[V3-23](#v3-23)、[V3-24](#v3-24)、[V3-25](#v3-25)、[V3-26](#v3-26)、[V3-27](#v3-27)、[V3-29](#v3-29)、[V3-30](#v3-30)、[V3-31](#v3-31)、[V3-32](#v3-32)、[V3-33](#v3-33)、[V3-34](#v3-34)、[V3-35](#v3-35)、[V3-36](#v3-36)、[V3-39](#v3-39)、[V6-07](#v6-07)、[V6-08](#v6-08)、[V7-02](#v7-02)、[V7-04](#v7-04) |
| D VTOL 姿態與命令整形 | [V3-40](#v3-40)、[V3-41](#v3-41)、[V3-42](#v3-42)、[V3-43](#v3-43)、[V3-44](#v3-44)、[V3-45](#v3-45)、[V3-46](#v3-46)、[V3-47](#v3-47)、[V5-07](#v5-07)、[V6-09](#v6-09) |
| E VTOL 垂直 | [V3-49](#v3-49)、[V4-01](#v4-01)、[V4-05](#v4-05)、[V4-07](#v4-07)、[V4-08](#v4-08)、[V4-10](#v4-10)、[V4-11](#v4-11)、[V4-12](#v4-12)、[V4-15](#v4-15)、[V4-16](#v4-16)、[V4-17](#v4-17)、[V4-18](#v4-18)、[V4-19](#v4-19)、[V4-20](#v4-20)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V4-23](#v4-23)、[V4-24](#v4-24)、[V4-25](#v4-25)、[V4-26](#v4-26)、[V4-27](#v4-27)、[V4-28](#v4-28)、[V4-29](#v4-29)、[V4-30](#v4-30)、[V4-31](#v4-31)、[V4-32](#v4-32)、[V4-33](#v4-33)、[V4-34](#v4-34)、[V5-15](#v5-15)、[V5-31](#v5-31)、[V5-32](#v5-32)、[V5-33](#v5-33)、[V5-34](#v5-34)、[V5-35](#v5-35)、[V5-36](#v5-36)、[V5-44](#v5-44)、[V5-45](#v5-45)、[V5-46](#v5-46)、[V6-10](#v6-10)、[V6-11](#v6-11) |
| F VTOL 水平（Loiter／航點） | [V3-48](#v3-48)、[V5-03](#v5-03)、[V5-04](#v5-04)、[V5-06](#v5-06)、[V5-08](#v5-08)、[V5-09](#v5-09)、[V5-10](#v5-10)、[V5-11](#v5-11)、[V5-12](#v5-12)、[V5-16](#v5-16)、[V5-17](#v5-17)、[V5-18](#v5-18)、[V5-19](#v5-19)、[V5-20](#v5-20)、[V5-21](#v5-21)、[V5-22](#v5-22)、[V5-23](#v5-23)、[V5-24](#v5-24)、[V5-25](#v5-25)、[V5-26](#v5-26)、[V5-27](#v5-27)、[V5-28](#v5-28)、[V5-30](#v5-30)、[V5-37](#v5-37)、[V5-38](#v5-38)、[V5-39](#v5-39)、[V5-40](#v5-40)、[V5-41](#v5-41)、[V5-42](#v5-42)、[V6-12](#v6-12)、[V6-13](#v6-13) |
| X 跨層：範圍、流程、工具、GCS 操作 | [V1-01](#v1-01)、[V1-02](#v1-02)、[V1-09](#v1-09)、[V1-10](#v1-10)、[V1-11](#v1-11)、[V1-12](#v1-12)、[V1-15](#v1-15)、[V1-29](#v1-29)、[V1-30](#v1-30)、[V1-31](#v1-31)、[V1-32](#v1-32)、[V1-42](#v1-42)、[V1-45](#v1-45)、[V1-46](#v1-46)、[V2-01](#v2-01)、[V2-04](#v2-04)、[V2-16](#v2-16)、[V2-17](#v2-17)、[V2-18](#v2-18)、[V2-28](#v2-28)、[V2-45](#v2-45)、[V2-66](#v2-66)、[V2-67](#v2-67)、[V3-01](#v3-01)、[V3-02](#v3-02)、[V3-03](#v3-03)、[V3-15](#v3-15)、[V3-16](#v3-16)、[V3-17](#v3-17)、[V3-18](#v3-18)、[V3-19](#v3-19)、[V3-20](#v3-20)、[V3-21](#v3-21)、[V3-38](#v3-38)、[V4-02](#v4-02)、[V4-03](#v4-03)、[V4-04](#v4-04)、[V4-06](#v4-06)、[V4-09](#v4-09)、[V4-13](#v4-13)、[V4-14](#v4-14)、[V4-35](#v4-35)、[V5-01](#v5-01)、[V5-02](#v5-02)、[V5-05](#v5-05)、[V5-13](#v5-13)、[V5-14](#v5-14)、[V5-29](#v5-29)、[V5-43](#v5-43)、[V5-47](#v5-47)、[V5-48](#v5-48)、[V6-01](#v6-01)、[V6-04](#v6-04)、[V6-14](#v6-14)、[V6-15](#v6-15)、[V6-16](#v6-16)、[V7-05](#v7-05) |

### 2.4 未驗證的範圍（整體）

- 沒有任何條目經過 SITL、HIL 或實機飛行驗證；「驗證方式」欄是待做的驗證，不是已做的。
- **V7（§10，2026-11-03 補登）不在本節的兩輪統計裡**：條目直接對原始 ASR 寫成，沒有第一輪轉述筆記，也沒有獨立的第二輪核對；畫面只抽看一格；機體、韌體、槳徑、重量不明，ASR 疑似中文口述的直譯。D 的說法只當 A／B 層的待驗證線索，其餘只當旁證。
- **核對依據（兩輪）**：第一輪只對照擷取代理的轉述筆記（V1 另參考擷取當天瀏覽器分頁暫存的 ASR 精簡字幕；兩者都沒有存檔、已不保留）。第二輪（2026-10-26）在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔），六支 261 條全部核過：V1 通過 31／修正 15／剔除 0、V2 45／22／0、V3 33／16／0、V4 8／27／0、V5 21／27／0、V6 8／8／0。所以先前「V1 的核對依據已不存在、無法重驗」「V2–V6 只有轉述筆記、無法逐字核對原話」的限制已不成立：條目和 ASR 字幕的一致性已逐條核過。字幕仍然沒有存檔，之後要再重驗，得重新在瀏覽器讀播放器的字幕，或由使用者在 YouTube 開字幕面板（`source_registry.md` U-4）。
- **仍然無法核對的部分**（第二輪也解決不了）：
  - 影片畫面（Mission Planner 設定頁、log 曲線、頻譜圖、方塊圖）沒有看，畫面上的數值、勾選與曲線無法核對（`source_registry.md` U-3）。
  - ASR 聽錯或作者沒拼出的參數名：第二輪只能確認「推定和 ASR 文字對得上」，名字本身仍是推定（看各條「ASR 註記」）。例如影片 4 的 `PSC_ACCZ_P/I/D`、`PSC_VELZ_*`、`PSC_POSZ_P`、PIDA、CTUN.DCRt／CRt、DAlt／Alt（ASR 作 "PSC vezcore"、"psc_posz_p"、"PID A"、"DCRT and CRT"、"dout and out" 等）；影片 5 的 `LOIT_ACC_MAX`（ASR 作 "Lit Max"（02:35）、"Lloyd act max"（11:02）、"Litmax"（11:29），[V5-06](#v5-06)、[V5-25](#v5-25)）、`LOIT_BRK_*`（[V5-12](#v5-12)）、`WPNAV_ACCEL`（ASR 作 "WP Nav Excel"，[V5-40](#v5-40)）；影片 2 的 `INS_LOG_BAT_CNT`／`INS_LOG_BAT_MASK` 是從 MP FFT Setup 頁的欄位名推定（[V2-02](#v2-02)、[V2-03](#v2-03)；`INS_LOG_BAT_OPT` 則是作者在全參數表直接念的），HMNCS 的設定只依作者「開三個諧波」的說法記成「開前三個諧波（基頻＋2×＋3×）」（ASR 沒聽出數值；作者設定值依數字政策不記，[V2-08](#v2-08)），MP 版本 1.3.82（ASR 作 "1.3.8 to"，[V2-17](#v2-17)）、FFT 點數 512／1024（ASR 作 "500 2 or 1,24"，[V2-22](#v2-22)）都是推定。
  - 作者的口誤只能依上下文判定：[V4-32](#v4-32) 把位置控制器說成速度控制器（12:00）；[V5-44](#v5-44) 把 jerk 說成「達到最大垂直速度」（21:43），以 [V5-34](#v5-34)（15:39）為準。兩者第二輪都確認推定成立。
- **08:39–09:08 的爭議（已判定）**：第二輪對原始 ASR 字幕確認，08:39–09:08 只有廣告——作者介紹 Patreon 上整份 PDF 調參指南，一直講到 09:08「下載 PDF 版」；刷韌體內容從字幕 09:09 才開始。所以第一輪核對者的判定是對的；轉述筆記把刷韌體記在 08:39，可能是照章節標題記的。[V1-09](#v1-09) 的起點維持 09:08（字幕 09:09）。原本的【待使用者覆核】已解除，`source_registry.md` U-4 的待覆核清單不用再列這一項（本檔不改他檔）。
- **V1 的細時間戳（已重驗）**：第一輪依瀏覽器精簡字幕修正的 9 個起點，2026-10-26 已對原始 ASR 重驗（括號內是字幕實際起點）：[V1-03](#v1-03) 03:26（03:26）、[V1-09](#v1-09) 09:08（09:09）、[V1-18](#v1-18) 17:24（17:21）、[V1-25](#v1-25) 24:05（24:05）、[V1-26](#v1-26) 24:19（24:21）、[V1-27](#v1-27) 24:27（24:27）、[V1-28](#v1-28) 24:44（24:48）、[V1-31](#v1-31) 26:31（26:30）、[V1-32](#v1-32) 26:59（26:59）。九個都在 15 秒容許範圍內，沒有改。重驗時另外發現 6 條的結束點延伸到後面幾條的內容，已改：V1-03 → 03:40、V1-24 → 24:05、V1-25 → 24:21、V1-26 → 24:27、V1-27 → 24:48、V1-30 → 26:30；[V1-15](#v1-15) 的起點由 14:02 改成 14:24（連結 `&t=864s`）。
- **第二輪留下、沒有判定的點**（細節在各條「字幕核對」欄）：
  - [V3-37](#v3-37) 的起點 24:48 和字幕 25:00 差 12 秒（在容許範圍內，沒改），因此和 [V3-36](#v3-36) 的新結束點 25:00 重疊。V3-36 的「減少 yaw 誤差濾波＝提高截止頻率」仍是整理者推論。
  - [V2-28](#v2-28) 作者的收資料飛行（簡單懸停、或許加緩慢升降）和官方 Step 9「無桿量懸停」的差異確實存在，但官方那一側這輪沒有重查。
  - [V2-46](#v2-46) 的陷波更新率 200 Hz，作者自己有保留，只是他的印象；874611a 的實際更新率仍待驗證（§9.2(b)6）。
  - [V4-18](#v4-18)：官方概觀頁「should never be increased」是否也涵蓋 D，字幕無法裁決，維持【待驗證】。[V4-34](#v4-34)：字幕沒說示範機是不是 throttle 示範那台 8 吋機，維持整理者推定。影片 4 的韌體版本：字幕全片沒提，「4.6（含）以前的命名與尺度」只是整理者依參數名（ACCZ／VELZ／POSZ）與預設 P 的量級做的推論。
  - [V5-25](#v5-25)：`LOIT_ACC_MAX` 的兩個定義都出自作者（[02:36](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=156s) 說是修正位置誤差的最大加速度、[11:27](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=687s) 說是 loiter 加速到最高速的最大加速度）；條目以 874611a 原始碼與官方說明（修正加速度）為準，實際作用仍要 SITL 實測（§9.2(b)5）。
  - 影片 5 的 18:02 有一個未收錄主題，沒有另立條目（§9.2）。
- 作者的 Patreon PDF 指南與 AOS RC 付費課程沒有取得；作者明說留到付費課程的主題（大機作法、D_FF、PID 濾波器、FF、大機 Accel Max 算法）本檔沒有內容，也不補寫。
- 官方子頁 Notch Filtering、QuickTune、QAUTOTUNE、QLoiter、ESC calibration、log 診斷等沒有讀（例外：2026-11-03 經 NotebookLM 文字層讀了 VTOL QUICKTUNE 頁的指定段落，見 `official_docs_notes.md` §1.7；V1–V6 條目的官方對照沒有用到它）；判為「官方未涵蓋」的條目可能在那些子頁有涵蓋。
- 874611a 唯讀樹是 shallow clone，裡面沒有 4.6.3 原始碼（影片 1 節「未能取得」清單指的是這件事）。版本研究（[`data/renames.md`](./data/renames.md)）另外從 GitHub tag `Plane-4.6.3`、`Plane-4.7.1` 取了 AC_PosControl、AC_AttitudeControl、AC_Loiter、AC_WPNav、AC_PID、HarmonicNotchFilter、quadplane 等部分原始檔做改名對照（原始檔本身沒進 repo，sha256 前 16 碼在 [`data/raw_sha256.txt`](./data/raw_sha256.txt)）；這些檔以外的舊版行為仍只是推論。Pioneer 出廠 4.7.1 的 CubeOrangePlus hwdef 沒有查。
- 機型（一般 4+1）是工作假設，實機韌體版本（候選 4.6.3／4.7.1／874611a）也未確認，兩者都要使用者確認；影片是 ArduCopter，第二輪核對也確認影片解決不了這兩件事。升力槳與前推槳葉數、馬達極數、ESC 是否有雙向 DShot／遙測都未確認，濾波相關轉譯受影響。

<a id="video-1"></a>

## 3. 影片 1｜Hardware and Setup

- 標題：Part 1 - Hardware and Setup: Complete ArduPilot Tuning Guide (ArduCopter)
- URL：<https://www.youtube.com/watch?v=4pkSnBqA_m4>　頻道：Chris Rosser　發布：2025-02-21　長度：35:46（2146 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 46 條；官方對照：一致 6、部分 17、衝突 3、未涵蓋 20
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕（kind=asr，911 個事件，最後一筆在 35:42，接近片長 35:46），對 46 條逐條比對：通過 31、已修正 15、剔除 0；沒有發現漏收的主題。字幕只在頁內讀，沒有存檔，核完已清掉頁內暫存並關閉分頁。

### 影片摘要

Chris Rosser「Complete ArduPilot Tuning Guide (ArduCopter)」系列第 1 集，講硬體與設定，還沒進入 PID 調參。內容依序是：系列架構（由濾波、rate、角度、定高到 loiter／航點，一層一層往外）與適用範圍（業餘、約 8 吋槳以下）；測試機的硬體與接線（4in1 ESC 腳位核對與 JST 退針、GPS＋羅盤、ELRS 接收機、DJI O3 圖傳）；用 STM32CubeProgrammer 刷 ArduPilot；Mission Planner 設定（frame、Initial Tune Parameters、板子方向、加速度計／羅盤／遙控校正、servo 輸出、序列埠、DShot ESC 與 SPIN 參數、飛行模式、失效保護、電池監測）；馬達順序與轉向；羅盤干擾檢查（CompassMot）；陀螺設定（`INS_FAST_SAMPLE`、`INS_GYRO_RATE`）；為調參準備的日誌設定（批次取樣、`LOG_BITMASK`、`INS_LOG_BAT_OPT`）；最後是第一次 Stabilize 懸停取日誌。濾波調參留到下一集。01:57–02:49 是付費課程介紹；08:39–09:08 是作者介紹 Patreon 上整份 PDF 調參指南（一直講到 09:08「下載 PDF 版」），刷韌體內容從 09:09 才開始——2026-10-26 第二輪對原始 ASR 字幕確認，第一輪核對者的判定正確；轉述筆記把刷韌體記在 08:39，可能是照章節標題記的。原本這裡的【待使用者覆核】已解除。對本專案（4+1 QuadPlane、Pioneer 22 吋／Hero 15 吋）而言，多數是 Copter 專用或小機硬體內容；可移植的主要是方法層次（由內往外、先拿 Log 再調、拆槳逐顆測馬達、批次取樣的設定原則），數值一律要用官方 QuadPlane 文件與 874611a 原始碼重新判斷。

### 未能取得／付費課程內容（照實寫，不補寫）

- 只有英文自動字幕（ASR），沒有人工字幕；Mission Planner 畫面上的內容（勾選框、參數值、版本畫面）無法從字幕得知，條目裡多數參數名是代理依口述與 MP 欄位推定（各條「ASR 註記」有標）。
- 字幕全文依著作權規則沒有逐字存檔。第一輪核對用的是內建瀏覽器分頁暫存的精簡字幕（沒有寫成檔案，現已不存在）。2026-10-26 第二輪改在內建瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕（911 個事件，最後一筆 35:42），逐條比對 46 條；字幕只在頁內讀，核完已清掉頁內暫存並關閉分頁，仍然沒有存檔。第一輪依精簡字幕修正的 9 個細起點（V1-03、09、18、25、26、27、28、31、32）都已對原始 ASR 重驗，都在 15 秒容許範圍內；另有 6 條結束點（V1-03、24、25、26、27、30）與 1 條起點（V1-15）依第二輪修正，見各條「字幕核對」。ASR 有缺字或誤聽（例如 09:25 的韌體站網址沒辨識出來、06:24 的 SCL 辨識錯），不影響條目判讀。
- 影片說明欄的 Patreon PDF 指南與付費課程（aos-rc thinkific）沒有取得、沒有讀。
- 17:45 起的羅盤校正旋轉示範（17:45 那個章節）主要靠畫面，只能依口述轉述。
- 官方相關子頁本次沒有讀：Notch Filtering（common-imu-notch-filtering）、QuadPlane ESC calibration、Copter 的馬達測試頁、Radio Control Calibration、Diagnosing problems using Logs（羅盤干擾）、Mission Planner 的 Initial Tune Parameters 說明、韌體載入頁；Tuning Process 頁上的圖片沒有下載。
- 874611a 唯讀樹是 shallow clone，沒有 4.6.3 原始碼；舊版行為只能依轉換程式碼推論。Pioneer 出廠 4.7.1 的一般 CubeOrangePlus hwdef 也沒有查。
- 宣傳段：不是純宣傳片：主體是完整的設定教學。但 01:57–02:49 介紹付費專業課程（附一對一支援），08:39–09:08 是 Patreon PDF 指南的介紹（第二輪對原始 ASR 確認；原本的【待使用者覆核】已解除），片尾約 35:05 又提到課程；作者明說較大的機或商用／工業用途要看付費課程。

### 條目

數字標示（2026-10-26 起，本節一體適用）：候選參數表與各欄寫的 874611a「預設」「範圍」都是韌體預設（附檔名:行號；表中標〔韌體預設〕，沒有標的也一樣），不是建議值。「板上」「HIL 內嵌預設檔」「repo SITL 疊層」的值是本專案現況描述，也不是建議值。〔官方原文〕＝官方文件原文：頁面附在標示裡或同條「官方交叉驗證」的連結，wiki commit 是 Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`；全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，標〔官方原文，全參數表〕，以擷取日 2026-10-26 的 latest 頁為準（見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。官方數字（例如 [V1-28](#v1-28) Step 2 的 `Q_M_SPIN_MAX` 起點、[V1-41](#v1-41)／[V1-45](#v1-45) Step 9 的 `INS_LOG_BAT_MASK` 設 1 與無操縱懸停約 2 分鐘、[V1-45](#v1-45) Step 4／5 的首飛起點與約 1 m、約 5° 小輸入、[V1-42](#v1-42) 全參數表的 `LOG_BITMASK` 65535）都是官方給的起點、公式或說明，不是本專案的建議值，套用前要確認目標韌體版本與機體。作者設定的 PID／濾波／限制數值不記（例如 [V1-28](#v1-28) 的 `SPIN_MAX`、[V1-30](#v1-30) 的低電壓門檻、[V1-32](#v1-32) 的失效 PWM 門檻），只記做法；作者用來判讀的門檻（例如 [V1-38](#v1-38) 的 CompassMot 干擾百分比）標「作者經驗門檻（Copter 小機）」，未經官方或本專案驗證，不可當通過判準。本知識庫不提出本專案建議值；任何改動只能在有實機 Log 之後經 change_proposal 由使用者批准。單位欄的 `data/S1.json`／`data/S3.json` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v1-01"></a>

#### V1-01 · [00:01:57–00:02:49](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過。字幕 01:56–02:47 原話近似「not the right guide for you」；舊轉述最後一句「經驗值不保證適用於大機」是整理者以「換句話說」標出的推論，方向沒錯，已移出作者原意（同樣的意思見「4+1 轉譯」欄）。第一輪：通過。
- **作者原意（轉述）**：作者把這套免費系列限定給業餘、約 8 吋槳以下的多旋翼；更大的機或商用／工業用途他說「不是這份指南的對象」，改推薦付費課程。
- **適用條件**：ArduCopter；約 8 吋槳以下；業餘用途。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可移植的是做法本身：先確認每個經驗值是在多大的機上得到的，再決定能不能用。由內往外調、看 Log 判讀這類一般方法可以參考。
- **不應直接移植**：系列中所有數字（濾波頻率、SPIN 百分比、羅盤干擾門檻等）都出自 8 吋以下的機。Pioneer（22 吋、12S、翼展 3.2 m）與 Hero（15 吋、6S、翼展 2.18 m）都超出作者自己劃的範圍。QuadPlane 另外還有固定翼與轉換控制，本系列完全沒涉及。
- **4+1 轉譯（方法層次）**：把作者的每個經驗值都當成「小機條件下的一個資料點」。移植到 4+1 前先問三件事：這個值隨什麼物理量縮放（槳徑、機體慣量、馬達轉速與極數、電壓）；QuadPlane 有沒有同名或對應的 Q_ 參數；改它會不會影響固定翼段或轉換段。官方 QuadPlane 流程本身就依槳徑分級給起始值，這支持「數值不能跨機型照抄」。兩機槳徑對官方分級的位置【本專案工程判斷】：Hero（15 吋）在 10–20 吋之間（內插）；Pioneer（22 吋）在 `INS_GYRO_FILTER`（以及由它推出的 FLTT／FLTD）表外（只列到 20 吋，要外插），但在 `Q_A_ACC_*_MAX` 的 20–30 吋之間；`Q_M_THST_EXPO` 的 20 吋以上是同一級。內插或外插算出來的都不是官方數字，只能當起點，要靠 SITL（S1d preset）Log 與實機 Log 收斂。系列裡沒有給理由的數字，一律不直接寫進 Q_ 參數。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 QuadPlane 文件沒有評論作者的適用範圍；但官方流程本身依槳徑分級給起始值（Step 1、Step 3），QuadPlane 參數頁也說較重的機調高迴圈頻率沒有好處，這些都支持「小機數值不能直接搬到大機」。
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)：`Q_M_THST_EXPO` 依槳徑（5／10／20 吋以上）給值，沒有推力台資料不要超過上限
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)：`INS_GYRO_FILTER`、`Q_A_ACC_*_MAX` 依槳徑分級給起始值；初始調參在最靈活構型（最小起飛重、滿電）做
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)：`SCHED_LOOP_RATE`：較重的機因慣量大，調高沒有好處
- **驗證方式**：本系列的任何數字要移植到本專案，都先在 SITL（S1d preset）飛 Log 驗證，再逐項經同意上 HIL。比較基準用官方 QuadPlane Tuning Process 依槳徑分級的起始值（分級依參數不同：`Q_M_THST_EXPO` 與 `INS_GYRO_FILTER` 是 5／10／20 吋，`Q_A_ACC_R/P_MAX` 是 10／20／30 吋，`Q_A_ACC_Y_MAX` 是 6／10／20／30 吋），不用本系列的小機數字。
- **ASR 註記**：出處：影片 [00:01:57–00:02:49](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=117s)；2026-10-26 第二輪已對原始 ASR 字幕核對（字幕 01:56–02:47，和條目時間戳差 1–2 秒，在容許範圍內）。

<a id="v1-02"></a>

#### V1-02 · [00:00:34–00:01:57](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=34s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：類型由「作者講述的一般原理」改為「作者陳述」（字幕 00:33–01:56 講的是本系列的章節路線圖，step by step、from the lowest level，不是在陳述一般控制原理）；適用條件改寫，標明「每層先穩定才往外調」是作者沒有明說的隱含前提；候選表的官方數字補上統一標示。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者的系列由最低層往高層一步步調：先調濾波（陀螺／加速度計低通、RPM 與 FFT 諧波陷波、PID 的 error／derivative／target 濾波），再依序調 rate、angle、定高（垂直位置／速度／加速度）、loiter（水平位置／速度／加速度），最後是 loiter 行為與航點參數。
- **適用條件**：ArduCopter；這是作者對本系列章節的安排（由最低層往最高層）。「每層先穩定，才往外調下一層」是作者沒有明說的隱含前提。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：內迴圈先於外迴圈是一般控制原理，可以直接用在 QuadPlane 的 VTOL 部分，順序是：濾波 → `Q_A_RAT_*` → `Q_A_ANG_*` → `Q_P_D_*`（垂直）→ `Q_P_NE_*`／`Q_LOIT_*`／`Q_WP_*`。874611a 的位置控制參數已改名為 `Q_P_D_*`／`Q_P_NE_*`。官方 QuadPlane 流程的實際排列略有不同：QHOVER 懸停學習與 `Q_P_D_ACC` 起始值排在陷波與手調 rate 之前（見 「4+1 轉譯」欄）。
- **不應直接移植**：QuadPlane 4+1 還有固定翼控制（G）與轉換（H），作者的 Copter 順序沒有這兩層。轉換段要等 VTOL 與固定翼各自穩定之後才調。濾波與 PID 的實際教法在後續集數，本片沒有。
- **4+1 轉譯（方法層次）**：4+1 的 VTOL 部分沿用「內迴圈先、外迴圈後」，但依官方 QuadPlane 流程排列：先依槳徑設低通與 rate PID 濾波的起始值 → 首飛只求不振盪（必要時 roll／pitch 的 rate 增益整組同比例下調）→ 在 QHOVER 讓懸停推力學習收斂，再由它推出垂直加速度環的起始值 → 用 RATE.YOut 檢查偏航偏置 → 用無操縱懸停的批次取樣 Log 設陷波 → 手調 roll／pitch rate → 評估，必要時自動調參 → 最後調 input shaping。Loiter 與航點通常只需少量調整。固定翼控制與轉換不在官方 VTOL 調參流程內，要等 VTOL 穩定後另外處理。另外 874611a 在 VTOL 模式下讓固定翼舵面也跟隨 Q 角速度目標（Attitude.cpp:155-187），有空速時 `RLL_RATE_*`／`PTCH_RATE_*` 也會影響 VTOL 姿態響應，要同時看 PIDR／PIDP 與 PIQR／PIQP 的 Log 驗證。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz | Plane 預設 20 Hz〔韌體預設〕（AP_InertialSensor.cpp:70、341-347）；陀螺低通排在所有諧波陷波之後（`data/S1.json`：AP_InertialSensor_Backend.cpp:219-265）。官方 Step 3 依槳徑給起始值。HIL 的陀螺雜訊來自 SIM 模型。〔單位：`data/S1.json`〕 |
  | `INS_ACCEL_FILTER` | 存在 | Hz | Plane 預設 20 Hz〔韌體預設〕（AP_InertialSensor.cpp:71、349-355）。官方 Step 3 給的起點範圍：10–20 Hz〔官方原文〕。〔單位：`data/S1.json`〕 |
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units | `AP_PARAM_FLAG_ENABLE`：設 1 並重新整理後才看得到子參數；濾波器在 INS init 配置，啟用後要重開機才生效【推論】。874611a 有 HNTCH／HNTC2／HNTC3 三組。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_A_RAT_RLL_FLTE` | 存在 | Hz | 函式庫預設 0（不濾）；一階低通，0 為停用（`data/S1.json`）。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | Plane 預設表覆寫為 10〔韌體預設〕（ArduPlane/quadplane.cpp:584）；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文〕。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_RLL_FLTT` | 存在 | Hz | 函式庫預設 20；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文〕。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | Plane 預設表 0.25（quadplane.cpp:582）；HIL 內嵌 0.2（build/CubeBlack/processed_defaults.parm:76）；範圍 0.01–0.5。官方 Key Parameters 稱它是最關鍵的調參參數之一。〔單位：`data/S1.json`〕 |
  | `Q_A_ANG_RLL_P` | 存在 | 無 @Units | 預設 4.5；`var_info` 沒有 @Units（角度誤差→角速度目標，物理上約 1/s【推論】）。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_P_D_ACC_P` | 存在 | 無 @Units | Plane 預設 0.03；沒有 @Units：誤差 m/s²（D 軸向下為正）→正規化油門。由 4.6 的 `Q_P_ACCZ_P` ×0.1 轉來（AC_PosControl.cpp:1880-1891）；官方 Step 7 的起點公式：0.1 × `Q_M_THST_HOVER`〔官方原文〕。〔單位：`data/S2.json` 未列 @Units〕 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units | Plane 預設 5.0；沒有 @Units；由 `Q_P_VELZ_P` ×1 搬移。官方 Overview：通常不需要調。〔單位：`data/S2.json` 未列 @Units〕 |
  | `Q_P_D_POS_P` | 存在 | 無 @Units | 預設 1.0；沒有 @Units（約 1/s【推論】）；舊名 `Q_P_POSZ_P`（官方 Overview 的 Altitude Tuning 仍寫舊名）。〔單位：`data/S2.json` 未列 @Units〕 |
  | `Q_P_NE_VEL_P` | 存在 | 無 @Units | 預設 0.7；輸入 m/s、輸出水平加速度目標 m/s²；舊名 `Q_P_VELXY_P`。〔單位：`data/S2.json` 未列 @Units〕 |
  | `Q_P_NE_POS_P` | 存在 | 無 @Units | 預設 0.5；舊名 `Q_P_POSXY_P`（同 index 改名）。〔單位：`data/S2.json` 未列 @Units〕 |
  | `Q_LOIT_SPEED_MS` | 存在 | m/s | Plane 預設表 5.0（quadplane.cpp:599）；舊名 `Q_LOIT_SPEED`（cm/s）×0.01。〔單位：`data/S2.json`〕 |
  | `Q_WP_SPD` | 存在 | m/s | Plane 預設表 5.0（quadplane.cpp:600）；舊名 `Q_WP_SPEED`（cm/s）×0.01。〔單位：`data/S2.json`〕 |

  〔官方原文〕＝官方文件原文（[QuadPlane Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) 對應 Step，wiki commit `00305d7f49`）；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體。〔韌體預設〕＝874611a 原始碼的預設值（附檔名:行號），是韌體預設，不是建議值。表中其他「預設」也都是韌體預設，不是建議值。

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。概觀頁的建議順序（QSTABILIZE 調 rate → QHOVER 定高 → QLOITER → Auto）與作者由內而外一致。但官方詳細流程是：Step 3 首飛前設濾波起始值 → Step 5–6 只求無振盪 → Step 7 QHOVER 懸停學習並初設垂直加速度環 → Step 8 偏航偏置 → Step 9 陷波 → Step 10 細調 rate → Step 11–13 評估、自動調參、input shaping。也就是陷波與細調 rate 排在初設垂直之後；官方也說 QLOITER 常常不用調。固定翼與轉換不在官方 VTOL 調參流程內。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)：建議順序：QSTABILIZE 調 rate roll/pitch P → QHOVER 調定高 → QLOITER（常常不需要調）→ Auto 航點；原文是「Normally, it’s best」的建議語氣
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)：濾波先最佳化，D 項才能調到最好；很多情況只調 P 也有合理表現
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)：INS 低通與 rate PID 濾波（FLTD／FLTT／FLTE）在首飛前依槳徑設好
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)：QHOVER 懸停學習與 `Q_P_D_ACC` 起始值排在陷波與手調 rate 之前
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：諧波陷波在 QHOVER 飛得沒有振盪之後才做
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)：手調 roll／pitch（D 先、P 後）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)：input shaping 放在最後
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)：roll/pitch 調好、GPS／羅盤／振動正常時，Loiter 不太需要調
- **驗證方式**：每調完一層，先看該層 Log 再往外。濾波：ISBD 的濾波前／後頻譜。Rate：RATE.RDes 對 RATE.R，以及 PIQR／PIQP／PIQY 的 P、I、D 成分。姿態：ATT.DesRoll 對 ATT.Roll。垂直：PSCD（DVD 對 VD、DAD 對 AD）、QTUN.DAlt 對 Alt、QTUN.DCRt 對 CRt。水平：PSCN／PSCE（DVN 對 VN）。以上訊息名都已在 874611a 的 LogStructure 確認存在。
- **ASR 註記**：出處：影片 [00:00:34–00:01:57](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=34s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-03"></a>

#### V1-03 · [00:03:26–00:03:40](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=206s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 03:56 → 03:40（03:40 起已在講 ELRS 與圖傳）；類型由「作者意見」改為「作者陳述」（作者用的是明確陳述語氣）。起點 03:26 已於 2026-10-26 對原始 ASR 重驗（字幕 03:26 講 M10 GPS＋羅盤，03:30 講挑選時的重點）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：選 GPS 模組時要選內建羅盤的款式，因為作者認為 ArduPilot 確實需要羅盤。
- **適用條件**：這是作者對 ArduPilot（Copter）選 GPS 的一般建議，不限於他的測試機；他自己用的是 M10 GPS＋羅盤模組。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 在 VTOL 懸停時一樣需要可靠的航向來源。外置、遠離動力線的羅盤在大機上同樣重要。
- **不應直接移植**：Plane 的 EKF3 可以改用其他航向來源（`EK3_SRC1_YAW`，例如雙天線 GPS yaw）。本專案 HIL 用 `AHRS_EKF_TYPE`=10（模擬真值），不走羅盤路徑，所以羅盤品質無法用 HIL 驗證。
- **4+1 轉譯（方法層次）**：4+1 在 VTOL 懸停與 QLOITER／QRTL 時，航向估計品質直接影響水平位置控制；官方把「羅盤設定良好」列為 Loiter 少調參的前提。羅盤要遠離升力馬達、前推馬達與它們的電源線；升力電流在懸停時最大，所以干擾評估要在懸停狀態做，前飛時再看前推電流的影響。若改用雙天線 GPS 等航向來源，要另外確認 EKF 航向來源與後備設定。HIL（`AHRS_EKF_TYPE`=10）的控制用模擬真值，SITL 羅盤也是模擬的，羅盤品質只能用實機 Log 評估。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `COMPASS_ENABLE` | 存在 | 無 @Units | 值 0/1、需重開機（AP_Compass.cpp:580-586）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_USE` | 存在 | 無 @Units | 是否用羅盤（而非 GPS）決定航向（官方參數表）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_EXTERNAL` | 存在 | 無 @Units | 0 內置、1 外置、2 強制外置；多數板自動偵測；外置時 `COMPASS_ORIENT` 與 `AHRS_ORIENTATION` 互相獨立（官方參數表）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `EK3_SRC1_YAW` | 存在 | 無 @Units | 值 0 None、1 Compass、2 GPS、3 GPS with Compass Fallback、6 ExternalNav、8 GSF（AP_NavEKF_Source.cpp:55-60）。HIL 的 `AHRS_EKF_TYPE`=10 控制不用 EKF3 航向。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有談 GPS 模組怎麼選。概觀頁把「GPS 與羅盤設定良好、表現正常」列為 Loiter 少調參的前提，QuadPlane 參數頁說需要 GPS 鎖定；`EK3_SRC1_YAW` 另有 GPS 等航向來源，支持「不應直接移植」欄所說的替代方案。
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)：Loiter 不太需要調的前提包括 GPS 與羅盤設定良好、表現正常，以及振動可接受
  - [QuadPlane Parameters #q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)（`Q_OPTIONS` 之後的 Note）QuadPlane 程式需要 GPS 鎖定才能正常運作
  - [Plane 全參數表（latest） #ek3-src1-yaw](https://ardupilot.org/plane/docs/parameters.html#ek3-src1-yaw)：航向來源可選 Compass、GPS、GPS with Compass Fallback、ExternalNav、GSF
  - [Plane 全參數表（latest） #compass-use](https://ardupilot.org/plane/docs/parameters.html#compass-use)：是否用羅盤（而非 GPS）決定航向
- **驗證方式**：看實機 Log：MAG.MagX／Y／Z 合成的向量長度在不同油門與航向下是否穩定；XKF4.SM（磁量創新比）是否小；MAG.Health。
- **ASR 註記**：出處：影片 [00:03:26–00:03:40](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=206s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-04"></a>

#### V1-04 · [00:03:56–00:04:53](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=236s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 03:56–04:44；「自己遇過」是作者自述，Matek H7A3 配 iFlight 是舉例）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：飛控和 ESC 若不是同一套 stack，上電前必須逐腳核對腳位。腳位不合可能在第一次上電就把反極性或整個電池電壓送進訊號腳、燒毀飛控；作者說他自己和別人都遇過。
- **適用條件**：4in1 ESC 用 JST 線束直連飛控，兩者不是同一廠商、同一套。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：上電前逐腳核對、先量測再接，是任何機型都適用的安全作法，也包括 QuadPlane 的 ESC／伺服排線與電源模組。
- **不應直接移植**：4in1 線束的具體腳位是小機特有的問題。本專案實機的 ESC 與接線型式（獨立 ESC 或其他）還要向使用者確認。
- **4+1 轉譯（方法層次）**：屬一般電氣安全，與 PID 無關。4+1 大機多半是分散在機臂上的獨立 ESC，風險型態變成：高壓動力（Pioneer 12S）與訊號地、伺服電源、BEC 的共地與隔離，以及長線壓降。上電前逐點量測、第一次上電限流仍適用。HIL 板不接 ESC，這條只對實機。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。本次讀的官方頁面沒有涵蓋接線腳位。
  - （無）本次讀的四頁 QuadPlane 官方文件與 Plane 參數表都沒有談飛控／ESC 接線腳位
- **驗證方式**：這是硬體檢查，沒有對應的 Log。上電前用電表量每個訊號腳對地的電壓，不應該出現電池電壓；第一次上電用限流電源。
- **ASR 註記**：出處：影片 [00:03:56–00:04:53](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=236s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-05"></a>

#### V1-05 · [00:04:53–00:06:15](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=293s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 04:44 起講 JST 1.0 退針、示範到 06:13；起點和條目差 9 秒，在容許範圍內）。第一輪：通過。
- **作者原意（轉述）**：腳位不合時可以不重做線材：用尖鑷子輕挑 JST 1.0 插頭的塑膠卡榫，抽出端子換位後再把卡榫壓回；作者示範對調電源線與地線。
- **適用條件**：JST 1.0 mm 插頭。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：改線後要再逐腳確認一次（同 V1-04）。
- **不應直接移植**：本專案實機的接頭類型未知；Cube 載板用的是 JST-GH，結構不同。
- **4+1 轉譯（方法層次）**：Cube 載板是 JST-GH，退針工具與卡榫結構不同；改線後一樣用通斷檔核對兩端。與調參無關。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。本次讀的官方頁面沒有涵蓋接頭退針。
  - （無）官方 QuadPlane 文件沒有談接頭退針
- **驗證方式**：改完用電表通斷檔核對兩端的對應關係。
- **ASR 註記**：出處：影片 [00:04:53–00:06:15](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=293s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-06"></a>

#### V1-06 · [00:06:15–00:07:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=375s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 06:13–07:15；06:24 的 SCL 被 ASR 辨識錯，不影響判讀）。第一輪：通過。
- **作者原意（轉述）**：GPS＋羅盤模組接線：I2C 同名對接、UART 的 TX／RX 交叉，再接地與 5 V。5 V 最好接插 USB 就有電的腳，桌上設定時不必接動力電池；並記下用的序列埠編號。
- **適用條件**：Matek H7A3（板上標 4V5 的腳由 USB 供電）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：I2C 同名對接、UART 交叉、記下 SERIALn 編號，這三點通用。
- **不應直接移植**：Cube 載板的 GPS1 埠腳位固定，不需要自己配線；Matek 的 4V5 腳概念不適用。
- **4+1 轉譯（方法層次）**：Cube 載板的 GPS1 埠是整條線束，不需要自己配 I2C／UART。對 4+1 要確認的是：外置羅盤有沒有被辨識為外置、是否需要 `COMPASS_ORIENT`、GPS 對應哪個 SERIALn。本專案 HIL 板的序列埠與羅盤設定屬 aeroplan 基準，不改。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERIAL3_PROTOCOL` | 存在 | 無 @Units | 顯示名「Serial 3 (GPS) protocol selection」（AP_SerialManager.cpp:217-221）。實際埠對應依板子 hwdef。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL3_BAUD` | 存在 | 無 @Units | 列舉值（AP_SerialManager.cpp:223-227）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_EXTERNAL` | 存在 | 無 @Units | 0 內置、1 外置、2 強制外置；多數板自動偵測；外置時 `COMPASS_ORIENT` 與 `AHRS_ORIENTATION` 互相獨立（官方參數表）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。本次讀的官方頁面沒有涵蓋 GPS／羅盤接線；只有參數表的 `COMPASS_EXTERNAL` 說明與驗證步驟有關。
  - [Plane 全參數表（latest） #compass-external](https://ardupilot.org/plane/docs/parameters.html#compass-external)：外置羅盤多數板自動偵測；外置時 `COMPASS_ORIENT` 與 `AHRS_ORIENTATION` 互相獨立（只涉及驗證，不涉及接線）
- **驗證方式**：連線後確認 GPS 訊息（GPS.Status、GPS.NSats）與 MAG 訊息都有資料；確認 `COMPASS_EXTERNAL` 是否正確辨識為外置羅盤。
- **ASR 註記**：出處：影片 [00:06:15–00:07:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=375s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者說他用的序列埠編號是 3（SERIAL3 是作者的配線結果）；06:24 的 SCL 被 ASR 辨識錯。

<a id="v1-07"></a>

#### V1-07 · [00:07:18–00:08:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=438s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:15–08:00；作者用 rx2／tx2，5 V 用板上的 4V5 腳）。第一輪：通過。
- **作者原意（轉述）**：接收機接另一組 UART，TX／RX 交叉；5 V 同樣用 USB 就能供電的腳，並記下序列埠編號。
- **適用條件**：ExpressLRS 2.4 GHz 序列接收機。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：接收機接 UART 的方式與 RC 協定設定通用。
- **不應直接移植**：本專案 HIL／SITL 由 GUI 用 MAVLink RC 覆寫送值（sysid 255、20 Hz、ch8 送 `UINT16_MAX`），不經實體接收機；SITL 還有一個永遠健康的虛擬接收機。Cube 另有專用的 RCIN 埠。
- **4+1 轉譯（方法層次）**：實機接收機只需選對 RC 協定；本專案 HIL／SITL 由 GUI 送 MAVLink RC 覆寫，SITL 另有永遠健康的虛擬接收機，接收機接線不影響調參。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERIAL2_PROTOCOL` | 存在 | 無 @Units | 顯示名「Telemetry 2 protocol selection」（AP_SerialManager.cpp:203-207）。本專案 HIL 板不改。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `RC_PROTOCOLS` | 存在 | 無 @Units | 位元遮罩（0 All、1 PPM、3 SBUS、9 CRSF 等），預設 1＝All（RC_Channels_VarInfo.h:100-105）。HIL／SITL 走 MAVLink 覆寫，不經實體接收機。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。本次讀的官方頁面沒有涵蓋接收機接線。
  - [Plane 全參數表（latest） #rc-fs-timeout](https://ardupilot.org/plane/docs/parameters.html#rc-fs-timeout)：RC 失聯後多少秒觸發 RC 失效保護（只涉及驗證）
- **驗證方式**：RCIN.C1–C4 有沒有隨搖桿變化；關掉發射機後 RCIN 是否停止更新，以及失效旗標。
- **ASR 註記**：出處：影片 [00:07:18–00:08:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=438s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-08"></a>

#### V1-08 · [00:08:02–00:08:39](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=482s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 08:00–08:39；適用條件的 6S 不在這段，是作者在 14:09 提到的電池規格，保留）。第一輪：通過。
- **作者原意（轉述）**：圖傳接第三組 UART（TX／RX 交叉）。電源可以用飛控上的 BEC；圖傳支援寬輸入電壓時也能直接接電池，但要先確認電池滿電電壓低於圖傳的上限。
- **適用條件**：DJI O3 Air Unit；6S 電池（作者在 14:09 提到的電池規格）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先確認滿電電壓在設備輸入範圍內」這個供電檢查通用。
- **不應直接移植**：12S 滿電約 50.4 V，遠超一般圖傳的輸入範圍，Pioneer 不能直接接電池。SERIAL 編號依板子而定。
- **4+1 轉譯（方法層次）**：與調參無關。12S 機上所有周邊（圖傳、相機、雲台）都要從 BEC 取電，先確認 BEC 輸出與設備輸入範圍。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERIAL6_PROTOCOL` | 存在 | 無 @Units | 顯示名「Serial6 protocol selection」（AP_SerialManager.cpp:261-265）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL6_BAUD` | 存在 | 無 @Units | 列舉值（AP_SerialManager.cpp:267-271）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `OSD_TYPE` | 存在 | 無 @Units | 0 None … 5 `MSP_DISPLAYPORT`；需重開機；`AP_PARAM_FLAG_ENABLE`（AP_OSD.cpp:46-52）。與調參無關。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。本次讀的官方頁面沒有涵蓋圖傳。
  - （無）官方 QuadPlane 文件沒有談圖傳供電
- **驗證方式**：上電前量 BEC 的輸出電壓；上電後確認 OSD 有畫面。
- **ASR 註記**：出處：影片 [00:08:02–00:08:39](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=482s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-09"></a>

#### V1-09 · [00:09:08–00:10:08](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=548s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過。起點 09:08 已於 2026-10-26 對原始 ASR 重驗：08:39–09:08 是作者介紹 Patreon 上整份 PDF 指南的宣傳段，刷韌體內容從字幕 09:09 才開始，所以 09:08 正確；轉述筆記把刷韌體記在 08:39，可能是照章節標題記的。先前「兩個衍生來源矛盾」的【待使用者覆核】已解除。韌體站網址 ASR 沒辨識出來（09:25），「ArduPilot 韌體站」是合理推定。第一輪：已依核對意見修正。
- **作者原意（轉述）**：飛控有 ArduPilot target、但出廠刷的是 Betaflight 等其他韌體時，要自己刷：在韌體站選 Copter、latest、自己的 target，下載含 bootloader 的檔案；之後升級就不必整顆重刷。
- **適用條件**：飛控有 ArduPilot target，但出廠刷的是 Betaflight 或其他韌體的 STM32 飛控（作者用 Matek H7A3）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先確定板子已經有 ArduPilot bootloader」這個觀念可用。
- **不應直接移植**：Cube Orange+／CubeBlack 出廠就有 ArduPilot bootloader，刷寫是用 uploader 上傳 .apj。本專案 HIL 板與 SITL 跑的是自訂的 874611a（SimOnHW），不可以換成韌體站的 latest。latest 是開發版，不等於 stable。本專案刷寫沒有預設映像，必須驗 `board_id`（9／1063）＋sha256，刷完必定重開機，所以每次都要當次同意（CLAUDE#1、#5）。
- **4+1 轉譯（方法層次）**：對本專案只保留「先確認 bootloader 與映像身分」的觀念。三顆現役板跑 874611a SimOnHW，刷寫走 HANDOFF_zh.md §2.5 的流程（明確選映像、驗 `board_id`＋sha256、每次當次同意），不換成韌體站的版本。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。本次沒有讀官方韌體載入頁；QuadPlane 調參頁不談刷寫。
  - （無）本次沒有讀官方韌體載入頁；QuadPlane 調參頁不談刷寫
- **驗證方式**：刷寫當下記錄映像 sha256 與 uploader Verify 結果。git hash 不是映像身分（v1/v2/v3 都回報 85d417ee），之後經同意開埠讀 `AUTOPILOT_VERSION` 只能當作輔助確認。
- **ASR 註記**：出處：影片 [00:09:08–00:10:08](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=548s)；2026-10-26 第二輪已對原始 ASR 字幕核對。韌體站網址 ASR 沒辨識出來（09:25），「ArduPilot 韌體站」是整理者推定。

<a id="v1-10"></a>

#### V1-10 · [00:10:08–00:12:01](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=608s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 10:07–12:01）。作者說的是 bootloader mode，沒有說 DFU；舊轉述與適用條件寫成 DFU 是整理者的解讀，已改回，不影響技術內容。第一輪：通過。
- **作者原意（轉述）**：作者用 STM32CubeProgrammer 刷寫：按住 boot 鍵插 USB 進 bootloader 模式，選 USB、刷新埠後連線，先做 full chip erase，再選含 bootloader 的 hex、勾燒錄後驗證與燒完執行，燒完拔插 USB。
- **適用條件**：能按 boot 鍵進 bootloader 模式（作者沒說 DFU）、出廠非 ArduPilot 的 STM32 板。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「燒錄後要驗證」的原則可用。
- **不應直接移植**：full chip erase 會清掉板上所有參數，包括本專案板上的 `SIM_*` 疊層與 aeroplan 的期望值，三顆現役 Cube 絕對不可這樣做。本專案的刷寫流程另有規定（HANDOFF_zh.md §2.5）。
- **4+1 轉譯（方法層次）**：本專案不採用：full chip erase 會清掉板上所有參數（含 `SIM_*` 疊層與 aeroplan 期望值）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁面沒有談 STM32CubeProgrammer。
  - （無）官方 QuadPlane 文件沒有談 STM32CubeProgrammer
- **驗證方式**：本專案不採用這個流程，所以不需要驗證。
- **ASR 註記**：出處：影片 [00:10:08–00:12:01](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=608s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-11"></a>

#### V1-11 · [00:12:01–00:12:24](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=721s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 12:01–12:22）。第一輪：通過。
- **作者原意（轉述）**：刷完在 Mission Planner 把埠設成 AUTO 連線，看到 MAVLink 連上並開始讀參數，就代表刷寫成功。
- **適用條件**：USB 直連。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「能讀完整參數表才算連線可用」這個判斷可用。
- **不應直接移植**：本專案任何開埠動作（包括 MP 連線、讀參數）都要當次同意（CLAUDE#1）。若 MP 用 MAVFTP 讀參數（要依 MP 版本核對），對 CubeBlack（Hero）就違反 CLAUDE#2。本專案讀參數一律走 `PARAM_REQUEST_LIST`（vtol_hil.params）。
- **4+1 轉譯（方法層次）**：判斷「能讀完整參數表才算連線可用」可沿用；本專案讀參數一律走 `PARAM_REQUEST_LIST`（vtol_hil.params），HIL 每次開埠當次同意，CubeBlack 不送 MAVFTP。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁面沒有談 MP 連線。
  - （無）
- **驗證方式**：用 `vtol_hil.params --sitl <I> dump` 在 SITL 驗證全表讀取；HIL 則經同意後用同一工具，不用 MP。
- **ASR 註記**：出處：影片 [00:12:01–00:12:24](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=721s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-12"></a>

#### V1-12 · [00:12:24–00:13:06](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=744s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：拿掉「2025-02」。字幕 12:24–13:06 作者只說錄影當時，沒說日期；那個月份是依影片發布日期推定的。第一輪：通過。
- **作者原意（轉述）**：作者錄影當時最新的 MP 1.3.82 有個 bug，經 USB 下載日誌慢到不能用；他建議改用前一版 1.3.81，或套用 beta 更新修掉。
- **適用條件**：MP 1.3.82；USB 下載日誌。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：日誌下載異常慢時，先懷疑 GCS 版本，不要先懷疑飛控。
- **不應直接移植**：這是版本相依的問題，現在可能已修好。本專案的 DataFlash 下載只用唯讀的 `LOG_REQUEST_DATA`，絕不按「Clear Logs」、絕不送 `LOG_ERASE`（CLAUDE#3）；Hero 下載時也要確定不走 MAVFTP（CLAUDE#2）。
- **4+1 轉譯（方法層次）**：GCS 版本問題，與 PID 無關。本專案的 DataFlash 下載只用唯讀 `LOG_REQUEST_DATA`，不按 Clear Logs、不送 `LOG_ERASE`。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁面沒有談 MP 版本問題。
  - （無）
- **驗證方式**：下載後核對 .bin 大小與 `LOG_ENTRY` 回報的大小一致，並且能被 pymavlink 正常解析。
- **ASR 註記**：出處：影片 [00:12:24–00:13:06](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=744s)；版本號 1.3.82／1.3.81 已於 2026-10-26 第二輪對原始 ASR 字幕核對。

<a id="v1-13"></a>

#### V1-13 · [00:13:06–00:14:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=786s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 13:06–14:02）。第一輪：通過。
- **作者原意（轉述）**：在 MP 先選 frame class，再依馬達布局選 frame type（+、X、V 等）；作者的機是前臂短、後臂長的 V 型，所以選 V。
- **適用條件**：作者的 V 型 8 吋機架。
- **影片中的 Copter 參數**：`FRAME_CLASS`、`FRAME_TYPE`
- **對 QuadPlane 可移植**：frame type 決定混控矩陣，必須和實機的馬達位置一致。QuadPlane 用 `Q_FRAME_CLASS`／`Q_FRAME_TYPE`，本專案板上是 1／1（Quad X）。874611a 的 `Q_FRAME_TYPE` 值表在 ArduPlane/quadplane.cpp:154-159（含 12 BetaFlightX）。
- **不應直接移植**：作者的 V 型是他的機架；本專案假設是 Quad X 的 4+1。官方 QuadPlane 文件警告：frame type 選錯會造成極快的 yaw 旋轉或完全失控。
- **4+1 轉譯（方法層次）**：4+1 的四顆升力馬達依實機位置選 `Q_FRAME_CLASS`／`Q_FRAME_TYPE`；boom 固定在機翼上的構型，官方說通常設 X。若懸停時偏航輸出長期偏高，官方提到可以試 X 與 H 互換，這同時是機構與混控的實驗，要先在 SITL 確認機體模型的反應，再看實機 RATE.YOut。改過 frame 參數一定要重做 Q 馬達測試。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_FRAME_CLASS` | 存在 | 無 @Units | 預設 1 Quad（quadplane.cpp:147-152）；本專案板上 1。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `Q_FRAME_TYPE` | 存在 | 無 @Units | 預設 1 X；值表含 3 H、12 BetaFlightX 等（quadplane.cpp:154-159）。官方 Step 8：X 型馬達外傾、H 型內傾；裝在固定於機翼的 boom 上通常設 X。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `FRAME_CLASS` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_FRAME_CLASS`。 |
  | `FRAME_TYPE` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_FRAME_TYPE`。 |

- **官方交叉驗證**：一致（consistent）。官方 Step 4 要求確認 frame type 正確，並警告選錯會極快偏航或完全失控；Step 8 補充 X／H 的選擇與「boom 固定在機翼上通常設 X」。與作者「依馬達布局選 frame type」一致。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 1 點：做馬達編號與轉向檢查，確認 frame type 正確；frame type 錯會造成極快的偏航或完全失控
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)：Note：X（`Q_FRAME_TYPE` 1）馬達外傾、H（3）內傾；馬達裝在固定於機翼的 boom 上通常設成 X；持續偏航問題可考慮 X↔H 互換
- **驗證方式**：拆槳後做 Q 馬達測試（ArduPlane/motor_test.cpp，`MAV_CMD_DO_MOTOR_TEST`），依序轉各馬達並對照 Quad X 圖。第一次在 QSTABILIZE 離地時，看 RATE.YDes 對 RATE.Y 有沒有沒下指令的 yaw，以及 RCOU 四顆升力馬達的輸出是否大致對稱。
- **ASR 註記**：參數名 `FRAME_CLASS`／`FRAME_TYPE` 是整理者依 MP 欄位推定；作者口述的是 frame class、frame type（影片 [00:13:06–00:14:02](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=786s)，2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-14"></a>

#### V1-14 · [00:14:02–00:14:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=842s) · C VTOL rate 內迴圈 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:02–14:46；作者用 6S 填 6 是他自己的電池規格，不是調參數值）；另依數字政策把候選表與官方交叉驗證欄的 `INS_ACCEL_FILTER` 措辭改成「起點範圍」。第一輪：已依核對意見修正。
- **作者原意（轉述）**：用 MP 的 Initial Tune Parameters：輸入槳徑、電池串數、單節滿電與放電電壓（可以手填，也可以選電池化學自動帶入），按計算後寫入飛控；作者沒說工具會寫哪些參數。
- **適用條件**：ArduCopter；作者的機是 8 吋、6S。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「依槳徑與電池規格給起始值」的方法可以移植。官方 QuadPlane Tuning Process 的 Step 1–3 有 Q_ 前綴、依槳徑與電池分級的起始值表：`Q_M_BAT_VOLT_MAX`／MIN 依電芯數與電池化學；`Q_M_THST_EXPO` 依槳徑分級，最好用推力台實測，沒有推力台資料不要超過官方上限；`INS_GYRO_FILTER`、`Q_A_ACC_R/P/Y_MAX` 依槳徑分級；rate PID 的 FLTD／FLTT 由 `INS_GYRO_FILTER` 推算；`Q_A_RAT_YAW_FLTE` 依偏航構型。分級表與數值本檔不轉錄，只標錨點：[TP#step-1](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)、[TP#step-3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)。
- **不應直接移植**：還不知道 MP 這個工具會不會寫 Q_ 前綴參數，可能只對 Copter 有效，在驗證前不要對 QuadPlane 用。8 吋算出來的值不能用在 15／22 吋。兩機槳徑對官方分級的位置【本專案工程判斷，非官方數字】：`Q_A_ACC_R/P_MAX` 有 20／30 吋兩級，Pioneer 的 22 吋落在中間；`INS_GYRO_FILTER`（以及由它推出的 FLTD／FLTT）只列到 20 吋，22 吋在表外，是外插；`Q_M_THST_EXPO` 的 20 吋以上是同一級，22 吋直接落在最大級；Hero 的 15 吋在 10 與 20 吋之間（內插）。內插或外插出來的值都不是官方數字，只能當起點。HIL 板寫入前要全表備份並取得同意，而且不可用模擬專用的增益去壓振盪（CLAUDE#4、#15）。
- **4+1 轉譯（方法層次）**：「依槳徑與電池規格給起始值」對 4+1 可行，但要用官方 QuadPlane Step 1–3 的 Q_ 參數，而不是 MP 的 Copter 工具。順序：先讓 `Q_M_BAT_IDX` 指向升力電池並設電壓補償範圍（電芯數與化學要先向使用者確認）→ `Q_M_THST_EXPO` 依槳徑（最好有推力台）→ PWM 端點與 SPIN 範圍 → INS 低通與 rate PID 濾波依槳徑 → `Q_A_ACC_*_MAX` 依槳徑 → `Q_M_THST_HOVER` 先設低、由懸停學習收斂。兩機槳徑對官方分級的位置見「不應直接移植」欄（Hero 15 吋是內插；Pioneer 22 吋在 `INS_GYRO_FILTER` 是外插、在 `Q_A_ACC_*_MAX` 落在 20–30 吋之間），算出來的都不是官方數字，只是起點。先在 SITL 上看 RATE 追蹤、PIQx 的 D 成分、QTUN.ThO 隨電壓的漂移，再逐項經同意上 HIL。HIL 的陀螺來自 SIM 模型，濾波頻率在 HIL 上是在配合模擬雜訊，不代表實機最佳值。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_BAT_VOLT_MAX` | 存在 | V | 預設 0＝不做電壓補償；範圍 6–53 V（AP_MotorsMulticopter.cpp:62-68）。官方 Step 1 依電芯數與電池化學給值（見 TP#step-1）。〔單位：`data/S1.json`〕 |
  | `Q_M_BAT_VOLT_MIN` | 存在 | V | 預設 0；範圍 6–42 V；執行時強制 ≥ 0.6×MAX（不存檔）。官方 Step 1 依電芯數與電池化學給值（見 TP#step-1）。〔單位：`data/S1.json`〕 |
  | `Q_M_THST_EXPO` | 存在 | 無 @Units | 預設 0.65、HIL 內嵌 0.65；範圍 −1–1。官方 Step 1 依槳徑分級，並有「沒有推力台資料不要超過上限」的警語（見 TP#step-1）。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units | 預設 0.35、HIL 內嵌 0.34；範圍 0.125–0.6875。官方 Step 2／4 要初值偏低（低較安全）；Step 7 給學到的值的正常範圍（見 TP#step-2、#step-7）。〔單位：`data/S1.json` 未列 @Units〕 |
  | `INS_GYRO_FILTER` | 存在 | Hz | Plane 預設 20 Hz；陀螺低通排在所有諧波陷波之後（`data/S1.json`：AP_InertialSensor_Backend.cpp:219-265）。官方 Step 3 依槳徑分級給起始值（見 TP#step-3）。HIL 的陀螺雜訊來自 SIM 模型。〔單位：`data/S1.json`〕 |
  | `INS_ACCEL_FILTER` | 存在 | Hz | Plane 預設 20 Hz（韌體預設，不是建議值；AP_InertialSensor.cpp:71、349-355）。官方 Step 3 給的起點範圍（官方文件原文，不是本專案的建議值；見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | Plane 預設表 400（函式庫 1100）；4.7 起由 `Q_A_ACCEL_R_MAX`（cdeg/s/s）×0.01 而來，舊名 .param 直接寫不會換算。官方 Step 3 依槳徑分級給起始值（見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s | Plane 預設表 400（函式庫 1100）；同 `Q_A_ACC_R_MAX` 的改名與單位注意事項。官方 Step 3 依槳徑分級給起始值（見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_ACC_Y_MAX` | 存在 | deg/s/s | Plane 預設表 100（函式庫 270）；4.7 起由 `Q_A_ACCEL_Y_MAX` ×0.01 而來。官方 Step 3 依槳徑分級給起始值（見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | Plane 預設表覆寫為 10（ArduPlane/quadplane.cpp:584）；官方 Step 3 由 `INS_GYRO_FILTER` 推算（見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_RLL_FLTT` | 存在 | Hz | 函式庫預設 20；官方 Step 3 由 `INS_GYRO_FILTER` 推算（見 TP#step-3）。〔單位：`data/S1.json`〕 |
  | `Q_A_RAT_YAW_FLTE` | 存在 | Hz | 函式庫預設 2.5、範圍 0–20。官方 Step 3 依偏航構型（向量／非向量）給值（見 TP#step-3）。〔單位：`data/S1.json`〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 QuadPlane 沒有提 MP Initial Tune 工具，但 Step 1–3 提供同性質、Q_ 前綴、依槳徑與電池給起始值的表；分級表與數值本檔不轉錄（核對時與官方原文一致），只標錨點。官方另要求初始調參在最靈活構型（最小起飛重、滿電）做；Step 3 與 Step 13 的 `Q_A_RAT_YAW_P` 公式寫法不一致，查證前不要用。
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)：`Q_M_BAT_IDX` 指向 VTOL 電池；`Q_M_BAT_VOLT_MAX`／MIN 依電芯數與電池化學；`Q_M_THST_EXPO` 依槳徑分級（最大一級是「20 吋含以上」），沒有推力台資料不要超過官方上限（數值見原文，本檔不轉錄）
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：PWM 端點、`SPIN_*`、`Q_M_THST_HOVER` 初值（低較安全）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)：`INS_ACCEL_FILTER` 給起點範圍（官方文件原文，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體）；`INS_GYRO_FILTER`（只列到 20 吋）、`Q_A_ACC_R/P_MAX`（列到 30 吋）、`Q_A_ACC_Y_MAX`（列到 30 吋）依槳徑分級，各參數的分級點不同（見 [V1-01](#v1-01) 的驗證方式）；RLL／PIT 的 FLTD、FLTT 與 YAW 的 FLTT 由 `INS_GYRO_FILTER` 推算；`YAW_FLTE` 依偏航構型（數值見原文，本檔不轉錄）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)：注意：Step 3 與 Step 13 對 `Q_A_RAT_YAW_P` 的公式寫法不一致（/45 與 /4500），查證前不要用來設 `Q_A_RAT_YAW_P`
- **驗證方式**：先用 `vtol_hil.params --sitl <I> diff` 列出板上現值，再對照官方分級表看兩機各自的「所屬級別」（Pioneer 在 `INS_GYRO_FILTER` 是表外外插）；要不要改、改成多少由使用者決定，本檔不給目標值。SITL 試飛時看：RATE.RDes 對 RATE.R；PIQR／PIQP 的 D 成分有沒有高頻振盪；QTUN.ThO 隨 BAT.Volt 下垂的變化（檢查 `Q_M_BAT_VOLT_*` 補償是否合理）。
- **ASR 註記**：作者沒有說工具會寫哪些參數（影片 [00:14:02–00:14:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=842s)，2026-10-26 第二輪對原始 ASR 字幕確認），所以影片中的 Copter 參數清單留空。

<a id="v1-15"></a>

#### V1-15 · [00:14:24–00:14:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=864s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 14:02 → 14:24（這段從字幕 14:24 才開始，和原起點差 22 秒，超過 15 秒容許範圍）；內容一致。第一輪：已依核對意見修正。
- **作者原意（轉述）**：Initial Tune 工具的「4.0 以上建議設定」勾選項會連帶設電池失效保護與圍籬（作者形容像高度限制）；作者建議勾，但不想要這些設定的人就不要勾。
- **適用條件**：MP Initial Tune Parameters 工具；ArduCopter 4.0 以上。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：任何「一鍵建議值」工具，寫入前都要先看清楚它會改哪些參數（一般安全原則）。
- **不應直接移植**：本專案 policy 在 Q15／Q25 未決前一律拒寫 `THR_FAILSAFE`／`FS_*`。圍籬（`FENCE_*`）改了會影響 aeroplan 的期望值清單。寫入前必須全表備份、寫入後逐項讀回（CLAUDE#4、#14）。
- **4+1 轉譯（方法層次）**：QuadPlane 的失效保護、圍籬與 VTOL PID 調參分開處理；任何一鍵工具寫入前先用 vtol_hil.params diff 看清會改的參數名。本專案 policy 在 Q15／Q25 未決前拒寫 `THR_FAILSAFE`／`FS_*`，`FENCE_*` 動到 aeroplan 基準要先問使用者。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FENCE_ENABLE` | 存在 | 無 @Units | 0/1（AC_Fence.cpp:52-57）。改圍籬會動到 aeroplan 期望值，先問使用者。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `FENCE_ALT_MAX` | 存在 | m | 範圍 10–1000（AC_Fence.cpp:77-84）。〔單位：874611a 原始碼 libraries/AC_Fence/AC_Fence.cpp:77-84；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方調參頁沒有涵蓋 MP 工具的附帶設定（電池失效保護、圍籬）。
  - （無）官方 QuadPlane 調參頁沒有談 MP Initial Tune 工具的附帶設定；失效保護與圍籬不屬 VTOL 調參流程
- **驗證方式**：寫入前後各做一次全表備份，用 `vtol_hil.params diff` 列出所有被改的參數名，應該只有自己選定的那幾個。
- **ASR 註記**：出處：影片 [00:14:24–00:14:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=864s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-16"></a>

#### V1-16 · [00:14:46–00:16:00](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=886s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:47–16:00：擔心干擾、沿 roll 翻 180°、設成對應的值）。第一輪：通過。
- **作者原意（轉述）**：只有飛控安裝方向和廠商預期不同時才改 `AHRS_ORIENTATION`，標準安裝維持 0；作者擔心板上元件太靠近 ESC 受干擾，把板子沿 roll 翻 180° 安裝，所以設成對應的值。
- **適用條件**：作者的 stack 安裝方式。
- **影片中的 Copter 參數**：`AHRS_ORIENTATION`
- **對 QuadPlane 可移植**：參數名與值表 Plane 相同（共用 `AP_AHRS`），原則可以直接用。讓飛控遠離 ESC 等強干擾源的安裝考量也通用。
- **不應直接移植**：Roll180 是作者那台機的安裝結果，本專案實機的安裝方向未知。HIL 板的姿態來自 SimOnHW 模型，改 `AHRS_ORIENTATION` 可能讓 IMU 座標和模型不一致（推論，待驗證），HIL 板上不要動。
- **4+1 轉譯（方法層次）**：4+1 實機只有在飛控安裝方向與板型標準方向不同時才改；官方參數表另外要求改完重開機並重新 level（作者影片沒有講這一點）。外置羅盤方向由 `COMPASS_ORIENT` 另外處理。HIL 板不要改：姿態來自 SimOnHW 模型，改了可能讓 IMU 座標與模型不一致（推論）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `AHRS_ORIENTATION` | 存在 | 無 @Units | 值表與官方參數表一致（AP_AHRS.cpp:143-148）。官方：下次開機生效，改完要重新做 level。HIL 板不要改。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：一致（consistent）。官方參數表的 `AHRS_ORIENTATION` 說明與作者一致（板子以非標準方向安裝時使用），並另外寫明下次開機生效、改完要重新 level。
  - [Plane 全參數表（latest） #ahrs-orientation](https://ardupilot.org/plane/docs/parameters.html#ahrs-orientation)：板子相對該板型標準方向的整體旋轉，會旋轉 IMU 與羅盤讀值；下次開機生效，改完要重新做 level
  - [Plane 全參數表（latest） #compass-external](https://ardupilot.org/plane/docs/parameters.html#compass-external)：外置羅盤的 `COMPASS_ORIENT` 與 `AHRS_ORIENTATION` 互相獨立
- **驗證方式**：實機改完重開，把機體往一側傾斜，看 MP HUD 與 ATT.Roll／ATT.Pitch 的方向是否一致；靜置時 IMU.AccZ 約為 −9.8 m/s²。
- **ASR 註記**：作者口述 `AHRS_ORIENTATION`（影片 [00:14:46–00:16:00](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=886s)，2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-17"></a>

#### V1-17 · [00:16:00–00:17:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=960s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 16:01–17:21；作者的語氣是「做準會很有幫助」，舊轉述「一定要做準」略重，已改輕）。適用條件「可以手持翻面的小機」是整理者推定。第一輪：通過。
- **作者原意（轉述）**：先做六面加速度計校正、重開飛控，再把機體放在平整檯面做 Calibrate Level；作者強調 level 是 stabilize 模式的水平基準，要做得準。
- **適用條件**：可以手持翻面的小機（整理者推定，作者沒說）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：六面校正 → 重開 → level 的順序可以直接用在 QuadPlane；這些校正走的是共用 GCS／INS 程式碼。
- **不應直接移植**：QuadPlane 的水平基準同時影響 VTOL 懸停與固定翼。懸停姿態另有 `Q_TRIM_PITCH`、固定翼巡航另有 `PTCH_TRIM_DEG`；level 校正時機體該擺成什麼姿態，要依官方 Plane 文件確認（待核對）。翼展 3.2 m 的 Pioneer 實機很難做六面翻轉（見 V1-18）。
- **4+1 轉譯（方法層次）**：對 4+1，level 校正是固定翼與 VTOL 共用的基準；VTOL 懸停姿態相對這個基準的差用 `Q_TRIM_PITCH` 補，前飛配平由 `PTCH_TRIM_DEG` 或正確的地面 level 處理。所以 level 時機體要擺成巡航姿態還是其他姿態，要看 Plane 的 level 校正文件（本次未讀），不要照多旋翼「機體放平」的直覺。驗證：無風懸停時 ATT.Pitch 的平均與水平漂移、前飛時的俯仰配平。大機六面翻轉的困難見 V1-18；HIL 板不做加速度計校正。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_ACCOFFS_X` | 存在 | m/s/s | 範圍 −3.5–3.5。simple accel cal 會把它清零後只用單一姿態重求（AP_InertialSensor.cpp:2583-2584）。〔單位：874611a 原始碼 libraries/AP_InertialSensor/AP_InertialSensor.cpp:210-216；`data/S1–S3.json` 未收錄〕 |
  | `INS_ACCSCAL_X` | 存在 | 無 @Units | 沒有 @Units；範圍 0.8–1.2（AP_InertialSensor.cpp:188-194）。simple accel cal 會把它設回 1。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `AHRS_TRIM_X` | 存在 | rad | 範圍 ±0.1745 rad。〔單位：874611a 原始碼 libraries/AP_AHRS/AP_AHRS.cpp:118-124；`data/S1–S3.json` 未收錄〕 |
  | `AHRS_TRIM_Y` | 存在 | rad | 範圍 ±0.1745 rad；官方：正值使機體抬頭。〔單位：874611a 原始碼 libraries/AP_AHRS/AP_AHRS.cpp:126-132；`data/S1–S3.json` 未收錄〕 |
  | `Q_TRIM_PITCH` | 存在 | deg | 範圍 −10–10；需重開機。官方：是相對「已校正的 AHRS 水平」的垂直飛行俯仰補償，不是相對含 `PTCH_TRIM_DEG` 的前飛配平。〔單位：874611a 原始碼 ArduPlane/quadplane.cpp:312-320；`data/S1–S3.json` 未收錄〕 |
  | `PTCH_TRIM_DEG` | 存在 | deg | 範圍 −45–45。官方：正確的地面水平校正可以取代改這個參數。〔單位：874611a 原始碼 ArduPlane/Parameters.cpp:651-656；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方調參頁沒有加速度計校正步驟。參數表說 `Q_TRIM_PITCH` 是相對已校正 AHRS 水平的垂直飛行補償、`PTCH_TRIM_DEG` 可由正確的地面 level 取代，支持「level 是基準」；level 時機體該擺的姿態要看 Plane 的 level 校正文件（未讀）。
  - [Plane 全參數表（latest） #q-trim-pitch](https://ardupilot.org/plane/docs/parameters.html#q-trim-pitch)：`Q_TRIM_PITCH` 是相對「已校正的 AHRS 水平」的垂直飛行俯仰補償，不是相對含 `PTCH_TRIM_DEG` 的前飛配平；需重開機
  - [Plane 全參數表（latest） #ptch-trim-deg](https://ardupilot.org/plane/docs/parameters.html#ptch-trim-deg)：正確的地面水平校正可以取代改 `PTCH_TRIM_DEG`
  - [Plane 全參數表（latest） #ahrs-trim-y](https://ardupilot.org/plane/docs/parameters.html#ahrs-trim-y)：補償飛控與機架之間的俯仰角差
- **驗證方式**：校正後讀回 `INS_ACCOFFS_*` 與 `INS_ACCSCAL_*`（SCAL 應接近 1）。無風時 QLOITER 懸停，看 ATT.Roll／Pitch 的平均值與水平漂移（PSCN／PSCE 的 VN、VE）；ATT.DesRoll 的平均應接近 0。
- **ASR 註記**：level 對應的參數（`AHRS_TRIM_*`）是代理推定，作者沒唸。

<a id="v1-18"></a>

#### V1-18 · [00:17:24–00:17:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1044s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過。起點 17:24 已於 2026-10-26 對原始 ASR 重驗（字幕 17:21，差 3 秒，在容許範圍內）。第一輪：已依核對意見修正（起點與語氣）。
- **作者原意（轉述）**：做完加速度計與 level 校正就夠了，通常用不到 Simple Accel Cal；作者說那是給大到無法做一般校正的機體用的。
- **適用條件**：機體大到無法六面翻轉。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：大型 QuadPlane（Pioneer 翼展 3.2 m）可能正是這種情況。874611a 的 simple accel cal 在共用的 GCS_Common.cpp:4965-4967，Plane 也能用。原始碼顯示它會把比例因子重設為 1，只用單一姿態求偏移量（`simple_accel_cal`() 自 AP_InertialSensor.cpp:2536 起，2583-2584 行把 offset 清零、scale 設 1）。
- **不應直接移植**：作者沒有說明 simple cal 少了比例因子校正這件事。另一個做法是裝機前先對飛控本體做六面校正，裝回後再做 level（本專案工程建議，待驗證是否會受安裝應力或 `AHRS_ORIENTATION` 影響）。
- **4+1 轉譯（方法層次）**：Pioneer／Hero 實機翻面困難時，simple accel cal 是可選方案，但它只求偏移、把比例因子重設回 1。可以比較兩個做法：simple cal，或裝機前對飛控本體做完整六面校正、裝回後只做 level。哪個好要用懸停時 IMU.AccZ 平均與 EKF 垂直速度和氣壓計變化率的一致性來判斷。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_ACCOFFS_X` | 存在 | m/s/s | 範圍 −3.5–3.5。simple accel cal 會把它清零後只用單一姿態重求（AP_InertialSensor.cpp:2583-2584）。〔單位：874611a 原始碼 libraries/AP_InertialSensor/AP_InertialSensor.cpp:210-216；`data/S1–S3.json` 未收錄〕 |
  | `INS_ACCSCAL_X` | 存在 | 無 @Units | 沒有 @Units；範圍 0.8–1.2（AP_InertialSensor.cpp:188-194）。simple accel cal 會把它設回 1。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方頁面沒有談 Simple Accel Cal；只用 874611a 原始碼核對：它只求偏移，scale 重設為 1。
  - （無）本次讀的官方頁面沒有談 Simple Accel Cal；只用 874611a 原始碼核對（GCS_Common.cpp:4965-4967、AP_InertialSensor.cpp:2536 起）
- **驗證方式**：比較 simple cal 與完整 cal 之後的 `INS_ACCSCAL_*`；懸停時看 IMU.AccZ 平均值，以及 EKF 垂直速度（XKF1.VD）和氣壓計高度變化率是否一致。
- **ASR 註記**：出處：影片 [00:17:24–00:17:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1044s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-19"></a>

#### V1-19 · [00:17:35–00:19:36](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1055s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 17:35–19:44；MP 要求重開在 19:38–19:44，比條目結束點晚 8 秒，在容許範圍內）。第一輪：通過。
- **作者原意（轉述）**：機上羅盤校正建議用長 USB 線：在水平、左側、右側、機頭朝下、機頭朝上、倒置六個姿態下，各慢慢左轉、右轉 360°；完成後依 MP 提示重開飛控。
- **適用條件**：可以手持轉動的小機。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：onboard mag cal 是共用功能，Plane 也有，原理通用。
- **不應直接移植**：翼展 3.2 m／2.18 m 的實機很難這樣轉。874611a 的共用 GCS 程式碼有 `MAV_CMD_FIXED_MAG_CAL_YAW`（GCS_Common.cpp:4250、5791），是用已知航向加 GPS 位置的大型機快速校正；MP 上的名稱與適用性待核對。HIL 板的羅盤由 SimOnHW 模擬，不需要也不應該在 HIL 板上做（會改永久參數）。
- **4+1 轉譯（方法層次）**：大機手持轉動不可行時，考慮用已知航向加 GPS 位置的固定航向校正（MP 上的名稱與適用條件未核對）。校正要在最終裝機狀態（羅盤位置、線材走法都定案）下做。HIL 板的羅盤是模擬的，不做。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `COMPASS_CAL_FIT` | 存在 | 無 @Units | 沒有 @Units；範圍 4–32（4 很嚴、16 預設、32 寬鬆；AP_Compass.cpp:506-513）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_OFFS_MAX` | 存在 | 無 @Units | 沒有 @Units（數值與 OFS 同為 mGauss【推論】）；範圍 500–3000（AP_Compass.cpp:517-523）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_AUTO_ROT` | 存在 | 無 @Units | 0 停用、1 只檢查、2 檢查並修正、3 也自動處理 45° 旋轉（AP_Compass.cpp:548-552）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_ORIENT` | 存在 | 無 @Units | 值表同 `AHRS_ORIENTATION`（AP_Compass.cpp:182-187）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_OFS_X` | 存在 | mGauss | 範圍 −400–400。HIL 板的羅盤由模擬提供，不在 HIL 板上校正。〔單位：874611a 原始碼 libraries/AP_Compass/AP_Compass.cpp:84；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方頁面沒有談羅盤校正程序；874611a 原始碼另有固定航向羅盤校正指令（`MAV_CMD_FIXED_MAG_CAL_YAW`）。
  - （無）本次讀的官方頁面沒有談羅盤校正程序；874611a 原始碼有 `MAV_CMD_FIXED_MAG_CAL_YAW`（GCS_Common.cpp:4250、5791）
- **驗證方式**：校正後確認 `COMPASS_OFS_*` 在 `COMPASS_OFFS_MAX` 之內；飛行中看 MAG.OfsX／Y／Z、XKF4.SM，以及在不同航向懸停時 yaw 估測是否一致、有沒有跳動。
- **ASR 註記**：出處：影片 [00:17:35–00:19:36](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1055s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-20"></a>

#### V1-20 · [00:19:36–00:20:30](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1176s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 19:46–20:28；起點和條目差 10 秒，在容許範圍內）。第一輪：通過。
- **作者原意（轉述）**：羅盤校正沒過就從頭重做，可能要好幾次；怎麼做都過不了，就把羅盤移離電池線、馬達線等大電流線與馬達磁鐵等磁性物再試。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：通用。
- **不應直接移植**：4+1 QuadPlane 除了四顆升力馬達，前推馬達與它的電源線、伺服、機翼內的走線也都是干擾源（本專案工程建議）。
- **4+1 轉譯（方法層次）**：4+1 的干擾源除了升力馬達，還有前推馬達、它的電源線、伺服與機翼內走線。評估要分兩種狀態：懸停（升力大電流）與前飛（前推大電流），各看 MAG 向量是否隨電流變化。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `COMPASS_CAL_FIT` | 存在 | 無 @Units | 沒有 @Units；範圍 4–32（4 很嚴、16 預設、32 寬鬆；AP_Compass.cpp:506-513）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方頁面沒有談；概觀頁連到的羅盤干擾診斷頁本次未讀。
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)：連到 Diagnosing problems using Logs 的 compass interference 小節（該頁本次未讀）
- **驗證方式**：看校正結果的 fitness；PreArm 有沒有 compass 相關訊息；飛行中 MAG 向量長度是否隨 BAT.Curr 變化（見 V1-37）。
- **ASR 註記**：出處：影片 [00:19:36–00:20:30](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1176s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-21"></a>

#### V1-21 · [00:20:30–00:21:26](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1230s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 20:30–21:25）。作者遙控器的端點讀值是實測讀值、不是設定值，作者原意改成只寫判準。第一輪：已依核對意見修正。
- **作者原意（轉述）**：先綁定接收機（ELRS 是快速開關電三次進綁定模式、LED 雙閃，再用遙控器的 ELRS Lua script bind），再到 MP 檢查各通道：搖桿置中要正好 1500（用 trim 調），最低要低於 1000、最高要高於 2000。
- **適用條件**：ELRS；作者的遙控器。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：檢查中立與端點的方法通用，Plane 同樣使用 RCn_MIN／MAX／TRIM。
- **不應直接移植**：本專案 HIL／SITL 由 GUI 用 MAVLink RC 覆寫送值，不經實體遙控器。端點數字是作者遙控器的實測值。Plane 的油門通道 trim 不在中立點（細節待依 Plane 文件確認）。
- **4+1 轉譯（方法層次）**：實機遙控器照 Plane 的遙控校正流程做；QuadPlane 的油門桿在 Q 模式是推力／爬升命令、在固定翼模式是前推油門，中立與端點要分別確認。本專案 HIL／SITL 的 RC 覆寫值由 GUI 決定，但飛控仍用 RCn_MIN／MAX／TRIM 換算覆寫值，所以這些參數在 HIL 上也有影響、不要隨意改。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `RC1_MIN` | 存在 | PWM | 範圍 800–2200，預設 1100。RC 覆寫值也照 RCn_MIN／MAX／TRIM 換算。〔單位：874611a 原始碼 libraries/RC_Channel/RC_Channel.cpp:67-74；`data/S1–S3.json` 未收錄〕 |
  | `RC1_MAX` | 存在 | PWM | 範圍 800–2200，預設 1900。〔單位：874611a 原始碼 libraries/RC_Channel/RC_Channel.cpp:85-92；`data/S1–S3.json` 未收錄〕 |
  | `RC1_TRIM` | 存在 | PWM | 範圍 800–2200，預設 1500。〔單位：874611a 原始碼 libraries/RC_Channel/RC_Channel.cpp:76-83；`data/S1–S3.json` 未收錄〕 |
  | `RC3_MIN` | 存在 | PWM | Plane 的 RC3 是油門輸入；範圍 800–2200，預設 1100。`THR_FS_VALUE` 要遠低於這個正常最低值（官方參數表）。〔單位：874611a 原始碼 libraries/RC_Channel/RC_Channel.cpp:67-74；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 4 要求使用遙控器並正確校正（細節在 Radio Control Calibration 頁，未讀）；作者檢查中立與端點的做法方向一致，但官方流程細節沒有核對。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 5 點：使用遙控器並正確校正（連到 Radio Control Calibration 頁，該頁本次未讀）
- **驗證方式**：搖桿放中立與推到兩端時，RCIN.C1–C4 的值與 RCn_TRIM／MIN／MAX 一致；校正後的油門最低值要高於 `THR_FS_VALUE`。
- **ASR 註記**：出處：影片 [00:20:30–00:21:26](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1230s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-22"></a>

#### V1-22 · [00:21:26–00:22:20](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1286s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 21:25–22:20）。第一輪：通過。
- **作者原意（轉述）**：簡單的 ArduPilot 機只有馬達輸出，先把 SERVO1–4 設成 Motor1–4；作者提醒給 Betaflight 用的 4in1 ESC，輸出順序和 ArduPilot 的馬達編號不同，留到馬達測試時再修正。
- **適用條件**：BF 式 4in1 ESC。
- **影片中的 Copter 參數**：`SERVO1_FUNCTION`
- **對 QuadPlane 可移植**：「先設好，再用馬達測試確認」的流程可用。
- **不應直接移植**：QuadPlane 的升力馬達預設從 SERVO5 開始（ArduPlane/quadplane.cpp:667-672，以 `CH_5`+i 設定），SERVO1–4 是副翼、升降舵、油門（前推）、方向舵（ArduPlane/Parameters.cpp:1358-1361）。照抄 SERVO1–4＝Motor 會把前推油門與舵面通道當成升力馬達。
- **4+1 轉譯（方法層次）**：4+1 的升力馬達用 Motor1–4 這幾個 function，874611a 預設放在 SERVO5 起；SERVO1–4 預設是副翼、升降舵、前推油門、方向舵。實機實際配線依機體，要讀全表逐一確認 SERVOn_FUNCTION，不要照 Copter 的 SERVO1–4＝Motor 寫法；設好後一樣用 Q 馬達測試確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO5_FUNCTION` | 存在 | 無 @Units | QuadPlane 把 Motor1..n 的預設輸出放在 CH5 起（ArduPlane/quadplane.cpp:666-672）。實機實際配線要讀全表確認。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO1_FUNCTION` | 存在 | 無 @Units | Plane 預設 Aileron（ArduPlane/Parameters.cpp:1358）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方頁面沒有規定升力馬達用哪些 SERVO 輸出（只在 Step 8 的範例 Log 出現 motor 1–4 在 RCOUT.C5–C8）。與作者 SERVO1–4＝Motor1–4 的衝突在原始碼層：874611a Plane 預設 SERVO1–4 為副翼、升降舵、前推油門、方向舵，升力馬達從 SERVO5 起。
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)：VTOL 馬達（MOTORx）的 PWM 範圍由 `Q_M_PWM_MIN`／MAX 決定，驅動它們的輸出的 SERVOx_MIN／MAX 會被忽略（沒有規定在哪個 SERVO 輸出）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)：範例 Log 中範例機的 motor 1–4 在 RCOUT.C5–C8（只是範例，不是規定）
- **驗證方式**：讀全表確認每個 SERVOn_FUNCTION（33–36＝Motor1–4、70＝Throttle 等）。在 QSTABILIZE 推油門時 RCOU.C5–C8 應隨之變化；除非啟用 `Q_FWD_THR_USE`，否則 C3（前推）不應被升力控制帶動。
- **ASR 註記**：SERVOn_FUNCTION 是代理依 MP Servo Output 頁推定。

<a id="v1-23"></a>

#### V1-23 · [00:22:20–00:23:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1340s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 22:20–23:35；確實是作者說 SERIAL1 和 USB 連線有關）。鮑率是通訊設定，不是 PID／濾波數值。第一輪：已依核對意見修正。
- **作者原意（轉述）**：序列埠照先前記下的接線設定：SERIAL1 維持 MAVLink2 不要動（作者說和 USB 連線有關，與慣例不符，可能是口誤）；接收機埠設 RCIN（鮑率會自動偵測）；GPS 埠設 GPS 並用多數 GPS 的典型鮑率；圖傳埠設 DisplayPort 並用 DJI／Walksnail 圖傳的典型鮑率。
- **適用條件**：作者的 UART 配置：GPS 在 SERIAL3、接收機在 SERIAL2、圖傳在 SERIAL6。
- **影片中的 Copter 參數**：`SERIAL2_PROTOCOL`、`SERIAL3_PROTOCOL`、`SERIAL3_BAUD`、`SERIAL6_PROTOCOL`、`SERIAL6_BAUD`
- **對 QuadPlane 可移植**：序列埠參數名與協定值 Plane 與 Copter 共用（AP_SerialManager）。
- **不應直接移植**：Cube 的埠對應是固定的（例如 TELEM1、TELEM2、GPS1 各自對應某個 SERIALn，依 Cube 文件，待核對）。本專案 HIL 板的序列埠設定屬於 aeroplan 的基準，不可以隨意改。
- **4+1 轉譯（方法層次）**：與調參無關。Cube 載板的埠對應依 hwdef；本專案 HIL 板的序列埠屬 aeroplan 基準，不改。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERIAL1_PROTOCOL` | 存在 | 無 @Units | 874611a 的顯示名是「Telem1 protocol selection」、需重開機（AP_SerialManager.cpp:184-191）；USB 通常是 SERIAL0【依顯示名推論】。本專案 HIL 板序列埠屬 aeroplan 基準，不改。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL2_PROTOCOL` | 存在 | 無 @Units | 顯示名「Telemetry 2 protocol selection」（AP_SerialManager.cpp:203-207）。本專案 HIL 板不改。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL3_PROTOCOL` | 存在 | 無 @Units | 顯示名「Serial 3 (GPS) protocol selection」（AP_SerialManager.cpp:217-221）。實際埠對應依板子 hwdef。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL3_BAUD` | 存在 | 無 @Units | 列舉值（AP_SerialManager.cpp:223-227）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL6_PROTOCOL` | 存在 | 無 @Units | 顯示名「Serial6 protocol selection」（AP_SerialManager.cpp:261-265）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERIAL6_BAUD` | 存在 | 無 @Units | 列舉值（AP_SerialManager.cpp:267-271）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `RC_PROTOCOLS` | 存在 | 無 @Units | 位元遮罩（0 All、1 PPM、3 SBUS、9 CRSF 等），預設 1＝All（RC_Channels_VarInfo.h:100-105）。HIL／SITL 走 MAVLink 覆寫，不經實體接收機。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁面沒有談序列埠分配；874611a 原始碼 SERIAL1 的顯示名是 Telem1。
  - （無）官方 QuadPlane 文件沒有談序列埠分配；874611a 原始碼 `SERIAL1_PROTOCOL` 顯示名為 Telem1（AP_SerialManager.cpp:184-191）
- **驗證方式**：重開後確認：GPS 有定位（GPS.Status ≥ 3）、RCIN 有資料、OSD 有畫面；MP Messages 沒有協定衝突的訊息。
- **ASR 註記**：作者原話是 SERIAL1（serial port one）和 USB 連線有關（影片 [00:22:20–00:23:35](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1340s)，2026-10-26 第二輪對原始 ASR 字幕確認），但 ArduPilot 的 USB 通常是 SERIAL0。874611a 原始碼 `SERIAL1_PROTOCOL` 的顯示名是「Telem1 protocol selection」（AP_SerialManager.cpp:184-191），「SERIAL1 是 USB 連線」與 ArduPilot 慣例不符，作者口誤的可能性高；Matek H7A3 的實際埠對應本次沒有查。欄位名是整理者依 MP 畫面對應的。

<a id="v1-24"></a>

#### V1-24 · [00:23:35–00:24:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1415s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 24:58 → 24:05（主張在字幕 23:43–24:05；24:05 起已是 V1-25 的 DShot300）；作者原意補上「數位 ESC 本來就不需要校正」。第一輪：通過。
- **作者原意（轉述）**：用數位 DShot ESC 時不要按 MP 的 Calibrate ESCs：作者的飛控因此卡在每次開機都想校正 ESC 的循環；他也說數位 ESC 本來就不需要校正。
- **適用條件**：DShot ESC；ArduCopter。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：DShot 本來就不需要行程校正。官方 QuadPlane Tuning Process 也說用數位輸出時 `PWM_MIN` 保持預設 1000 即可（官方文件原文，Step 2，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值）。
- **不應直接移植**：Copter 的 ESC 校正機制和 QuadPlane 不同。QuadPlane 用 `Q_ESC_CAL`：只在 QSTABILIZE 有效、每次開機自動回 0、使用前要拆槳（ArduPlane/quadplane.cpp:202-207）。作者說的開機循環是 Copter 的行為，不能推論到 Plane。本專案 HIL 的馬達是模擬的，這條不適用。
- **4+1 轉譯（方法層次）**：4+1 實機若升力用 PWM ESC，照 QuadPlane ESC calibration 頁用 `Q_ESC_CAL` 做，並拆槳；若用 DShot，不需要行程校正（874611a 在全部數位輸出時會固定升力 PWM 端點）。前推馬達的 ESC 不歸 Q_M_ 管，要另外依固定翼油門通道處理。HIL 的馬達是模擬的。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_ESC_CAL` | 存在 | 無 @Units | 0 Disabled、1 ThrottleInput、2 FullInput；每次開機自動回 0、只在 QSTABILIZE 有效、使用前拆槳（quadplane.cpp:202-207；官方參數表同義，並要求先讀 QuadPlane ESC calibration 頁）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `Q_M_PWM_TYPE` | 存在 | 無 @Units | 值表含 DShot150／300／600／1200；需重開機。全部升力輸出為數位時，韌體強制 `Q_M_PWM_MIN`／MAX＝1000／2000（AP_MotorsMulticopter.cpp:534-544）。〔單位：`data/S1.json` 未列 @Units〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有討論 DShot 與 Calibrate ESCs 按鈕；但 Step 2 說數位輸出不必調 `PWM_MIN`，概觀頁說預設 PID 能懸停的前提含 ESC 已校準，QuadPlane 的 ESC 校正走 `Q_ESC_CAL`（參數表）。作者描述的開機循環是 Copter 行為，官方 Plane 文件沒有對應敘述。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)：預設 PID 能讓多數機架受控懸停的前提之一是 ESC 已校準
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：DShot 等數位輸出不必調 `Q_M_PWM_MIN`，用預設值
  - [Plane 全參數表（latest） #q-esc-cal](https://ardupilot.org/plane/docs/parameters.html#q-esc-cal)：QuadPlane 的 ESC 校正用 `Q_ESC_CAL`：使用前先讀 QuadPlane ESC calibration 頁（本次未讀）、每次開機自動回 0、只在 QSTABILIZE 有效、要拆槳
- **驗證方式**：開機後讀回 `Q_ESC_CAL`＝0；用 Q 馬達測試確認各馬達在相同百分比下起轉、轉速一致（有 ESC telemetry 時看 ESC.RPM）。
- **ASR 註記**：出處：影片 [00:23:35–00:24:05](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1415s)；主張本身在字幕 23:43–24:05（2026-10-26 第二輪對原始 ASR 確認），條目起點保留 23:35。

<a id="v1-25"></a>

#### V1-25 · [00:24:05–00:24:21](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1445s) · A 機械／動力／量測基礎 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 24:58 → 24:21（24:21 起已在講 PWM min／max）；內容一致。起點 24:05 已於 2026-10-26 對原始 ASR 重驗（字幕 24:05）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者把 ESC 協定設成 DShot300，理由是 ArduPilot 的 PID 迴圈跑得不夠快、用不到 DShot600 的速率；他沒有給數據。
- **適用條件**：作者的 4in1 ESC；ArduCopter。
- **影片中的 Copter 參數**：`MOT_PWM_TYPE`
- **對 QuadPlane 可移植**：可移植的是想法：選輸出協定時，參考控制迴圈實際的更新率。
- **不應直接移植**：作者的理由是個人意見，沒有給數據。874611a 啟用 QuadPlane 時 `SCHED_LOOP_RATE` 預設 300 Hz（ArduPlane/Parameters.cpp:1365-1369），Copter 是 400 Hz（AP_Scheduler.cpp:43-44）。DShot 實際送出的頻率還受 `SERVO_DSHOT_RATE` 影響。大機的 ESC 是否支援 DShot、長線路的訊號完整性，都要另外確認。
- **4+1 轉譯（方法層次）**：官方沒有比較 DShot300 與 DShot600。4+1 要先確認大機升力 ESC 是否支援 DShot、長線路的訊號完整性。若用 DShot，實際輸出率要用 `SERVO_DSHOT_RATE` 與實際迴圈頻率一起算，並符合官方的最低輸出率；本專案 HIL／SITL 的迴圈頻率低於 Plane 預設，照搬到實機要重算。大槳低頻機的控制頻寬主要受慣量限制（官方對重機迴圈頻率的說法支持這個方向），協定的影響應以 Log（PM.LR、ESC.Err、RCOU 對 ESC.RPM 的延遲）判斷。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_PWM_TYPE` | 存在 | 無 @Units | 值表含 DShot150／300／600／1200；需重開機。全部升力輸出為數位時，韌體強制 `Q_M_PWM_MIN`／MAX＝1000／2000（AP_MotorsMulticopter.cpp:534-544）。〔單位：`data/S1.json` 未列 @Units〕 |
  | `SERVO_DSHOT_RATE` | 存在 | 無 @Units | 0＝固定 1 kHz，1–4＝迴圈頻率的 1–4 倍（SRV_Channels.cpp:202-207）。官方參數表：不應低於 500 Hz。本專案 `SCHED_LOOP_RATE` 200 時選 1、2 倍只有 200／400 Hz，會低於這個下限【依官方描述換算】。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO_DSHOT_ESC` | 存在 | 無 @Units | ESC 類型（BLHeli32/Kiss/AM32、BLHeli_S/BlueJay 等；SRV_Channels.cpp:209-214）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SCHED_LOOP_RATE` | 存在 | Hz | Plane 函式庫預設 50，`Q_ENABLE`=1 時改成 300（ArduPlane/Parameters.cpp:1365-1369）；Copter 400（AP_Scheduler.cpp:43-44）；HIL 內嵌與本專案 SITL 都是 200；需重開機。官方 Key Parameters：較重的機調高到 300 以上沒有好處，只會讓日誌變大。〔單位：`data/S1.json`／`data/S3.json`〕 |
  | `MOT_PWM_TYPE` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_PWM_TYPE`。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有比較 DShot300／600。參數表規定 DShot 輸出率不應低於某個下限；QuadPlane 參數頁說重機調高迴圈頻率沒有好處。
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)：`SCHED_LOOP_RATE`：QuadPlane 預設 300；較重的機因慣量大、有效控制響應低，調高沒有好處，只會讓日誌變大
  - [Plane 全參數表（latest） #servo-dshot-rate](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-rate)：DShot 輸出率是迴圈頻率的倍數，0＝固定 1 kHz；不應低於 500 Hz
  - [Plane 全參數表（latest） #q-m-pwm-type](https://ardupilot.org/plane/docs/parameters.html#q-m-pwm-type)：升力輸出協定選擇（含 DShot150／300／600／1200）
- **驗證方式**：用 PM.LR 確認實際迴圈速率、PM.NLon 看長迴圈次數。若有 bidirectional DShot，看 ESC.Err 的錯誤率，並比較 RCOU 指令與 ESC.RPM 響應之間的延遲。
- **ASR 註記**：`MOT_PWM_TYPE` 是代理推定，作者唸的是 ESC 類型欄位。

<a id="v1-26"></a>

#### V1-26 · [00:24:19–00:24:27](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1459s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 24:58 → 24:27（24:27 起已是 SPIN_ARM）；依數字政策，作者原意拿掉作者設定的端點數字，改寫成「標準全範圍端點」，數字只留在官方欄（標官方原文）與候選表（標韌體預設）。起點 24:19 已於 2026-10-26 對原始 ASR 重驗（字幕 24:21，差 2 秒）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：用 DShot 時，作者把馬達輸出的 PWM 最小與最大設成標準的全範圍端點（和官方對數位輸出給的預設端點相同）。
- **適用條件**：DShot。
- **影片中的 Copter 參數**：`MOT_PWM_MIN`、`MOT_PWM_MAX`
- **對 QuadPlane 可移植**：這和官方 QuadPlane Tuning Process Step 2 一致：數位輸出不必調 `PWM_MIN`、用預設端點；`PWM_MAX` 查 ESC 手冊或用預設（官方數值見「官方交叉驗證」欄）。
- **不應直接移植**：傳統 PWM ESC 不適用。官方 Step 2 對 PWM ESC 的做法是：`Q_M_PWM_MIN` 設在比馬達剛起轉的 PWM 低約 20 µs，`Q_M_PWM_MAX` 設在推力不再增加的點（拆槳用馬達測試聽聲音或用轉速計找）——官方文件原文（[QuadPlane Tuning Process #step-2](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)，wiki commit `00305d7f49`）；是官方給的起點做法，不是本專案的建議值；套用前要確認目標韌體版本與機體。
- **4+1 轉譯（方法層次）**：4+1 升力 ESC：數位輸出時 874611a 會把 `Q_M_PWM_MIN`／MAX 固定成預設端點（AP_MotorsMulticopter.cpp:534-544），手動設定會被覆蓋；PWM ESC 時照官方用拆槳的馬達測試找起轉點與推力飽和點。前推 ESC 走固定翼油門通道的 SERVOn_MIN／MAX，與 `Q_M_PWM_*` 無關。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_PWM_MIN` | 存在 | PWM | 預設 1000〔韌體預設〕（AP_MotorsMulticopter.cpp:96-102）；舊名 `Q_THR_MIN_PWM`。全部升力輸出為數位時被強制 1000（AP_MotorsMulticopter.cpp:534-544）。〔單位：`data/S1.json`〕 |
  | `Q_M_PWM_MAX` | 存在 | PWM | 預設 2000〔韌體預設〕（AP_MotorsMulticopter.cpp:104-110）；舊名 `Q_THR_MAX_PWM`。全部升力輸出為數位時被強制 2000（AP_MotorsMulticopter.cpp:534-544）。〔單位：`data/S1.json`〕 |
  | `MOT_PWM_MIN` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_PWM_MIN`。 |
  | `MOT_PWM_MAX` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_PWM_MAX`。 |

  〔韌體預設〕＝874611a 原始碼的預設值（附檔名:行號），是韌體預設，不是建議值。

- **官方交叉驗證**：一致（consistent）。與官方 Step 2 一致（端點查 ESC 手冊或用預設；數位輸出不必調 `PWM_MIN`）；874611a 在數位輸出時還會強制端點。
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：`Q_M_PWM_MAX`：查 ESC 手冊或 2000 µs；`Q_M_PWM_MIN`：查 ESC 手冊或 1000 µs；數位輸出不必調 `PWM_MIN`（官方文件原文，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體）
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)：`Q_M_PWM_MIN`／MAX 要設成 ESC 預期的範圍
- **驗證方式**：用 Q 馬達測試從低到高記錄起轉點與最大轉速點（有 ESC telemetry 時看 ESC.RPM）；飛行中 RCOU.C5–C8 不應長時間貼在上限。
- **ASR 註記**：參數名是代理推定。

<a id="v1-27"></a>

#### V1-27 · [00:24:27–00:24:48](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1467s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 24:58 → 24:48（24:48 起已是 SPIN_MAX）；依數字政策，作者原意拿掉作者的 SPIN 設定百分比（作者設定的限制數值不記，只記「給了經驗範圍與起試值」）。起點 24:27 已於 2026-10-26 對原始 ASR 重驗（字幕 24:27）；內容與字幕一致。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者用經驗百分比設 `SPIN_ARM`（給了一個範圍和偏低的起試值）與 `SPIN_MIN`（他說是飛行中允許的最低油門），`SPIN_ARM` 比 `SPIN_MIN` 低；這些都是他 8 吋機的經驗。
- **適用條件**：8 吋機、DShot。
- **影片中的 Copter 參數**：`MOT_SPIN_ARM`、`MOT_SPIN_MIN`
- **對 QuadPlane 可移植**：`SPIN_ARM` 要小於 `SPIN_MIN`、兩者都用馬達測試決定，這和官方 QuadPlane 文件一致：`SPIN_ARM` 要讓馬達穩定轉動，`SPIN_MIN` 要能產生最小推力。
- **不應直接移植**：作者給的百分比是他 8 吋機的經驗值（本檔不記數字）。874611a 參數說明標示的預設是 `Q_M_SPIN_ARM` 0.1、`Q_M_SPIN_MIN` 0.15（AP_MotorsMulticopter.cpp:112-126；韌體預設，不是建議值）。大槳、大馬達的起轉點不同。官方 QuadPlane Tuning Process 把「`Q_M_SPIN_MIN` 設得非常低」列為 QAUTOTUNE 可能失敗的原因之一（Step 12），但沒有寫理由；「低油門時（例如快速下降）差動推力空間變小、控制權下降」是一般控制原理的推論，不是官方原文。
- **4+1 轉譯（方法層次）**：4+1 大槳的 `SPIN_ARM`／`SPIN_MIN` 用拆槳（或安全固定機體）的 Q 馬達測試量起轉點與最小推力點，不用小機的百分比。之後在下降、減速與低懸停推力段看 RCOU 升力通道是否貼近 `SPIN_MIN` 對應的輸出、RATE 追蹤是否變差。874611a 的 PreArm 會擋 `SPIN_ARM` 高於 `SPIN_MIN` 與 `SPIN_MIN` 過高。HIL 馬達模型的起轉點不代表實機。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_SPIN_ARM` | 存在 | 無 @Units | 預設 0.1、範圍 0–0.2；PreArm：`SPIN_ARM` > `SPIN_MIN` 拒絕解鎖（AP_MotorsMulticopter.cpp:120-126、967-970）。官方參數表：應低於 `SPIN_MIN`。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_M_SPIN_MIN` | 存在 | 無 @Units | 預設 0.15、範圍 0–0.25；PreArm：> 0.3 拒絕解鎖（AP_MotorsMulticopter.cpp:112-118、963-966）。官方 Step 12：設得非常低是 QAUTOTUNE 可能失敗的原因之一。〔單位：`data/S1.json` 未列 @Units〕 |
  | `MOT_SPIN_ARM` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_SPIN_ARM`。 |
  | `MOT_SPIN_MIN` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_SPIN_MIN`。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方要求用馬達測試決定 `SPIN_ARM`／`SPIN_MIN`（Step 2、Step 4），參數表要求 ARM 低於 MIN；作者的百分比是小機經驗，官方沒有給數字。官方把 `SPIN_MIN` 非常低列為 QAUTOTUNE 失敗原因之一但沒有寫理由（「不應直接移植」欄 原句已改正）。
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：`Q_M_SPIN_ARM`、`Q_M_SPIN_MIN` 用 GCS 馬達測試決定
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 1 點：`SPIN_ARM` 要足以讓馬達乾淨轉動，`SPIN_MIN` 要足以產生最小推力
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)：QAUTOTUNE 可能失敗的原因之一：`Q_M_SPIN_MIN` 設得非常低（沒有寫理由）
  - [Plane 全參數表（latest） #q-m-spin-arm](https://ardupilot.org/plane/docs/parameters.html#q-m-spin-arm)：`SPIN_ARM` 應低於 `SPIN_MIN`
  - [Plane 全參數表（latest） #q-m-spin-min](https://ardupilot.org/plane/docs/parameters.html#q-m-spin-min)：`SPIN_MIN` 應高於 `SPIN_ARM`
- **驗證方式**：用 Q 馬達測試找出馬達能乾淨起轉的百分比。看 Log 中下降與減速段：RCOU.C5–C8 是否貼近 `SPIN_MIN` 對應的 PWM、QTUN.ThO 的低點，以及此時 RATE.R 對 RDes 的追蹤是否變差。
- **ASR 註記**：參數名是整理者推定；出處：影片 [00:24:27–00:24:48](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1467s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-28"></a>

#### V1-28 · [00:24:44–00:24:58](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1484s) · A 機械／動力／量測基礎 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容與字幕 24:48–24:58 一致，但依數字政策，作者原意的設定值改寫成「設到可設範圍的上限」；「不應直接移植」、候選表、官方交叉驗證欄的官方數字補上統一標示，「4+1 轉譯」的「照官方建議」改成由使用者經 change_proposal 決定。起點 24:44 已於 2026-10-26 對原始 ASR 重驗（字幕 24:48，差 4 秒）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者把 `SPIN_MAX` 設到可設範圍的上限，理由是 DShot 在油門頂端沒有死區。
- **適用條件**：DShot。
- **影片中的 Copter 參數**：`MOT_SPIN_MAX`
- **對 QuadPlane 可移植**：可移植的是概念：`SPIN_MAX` 應該對應到推力真正飽和的那一點。
- **不應直接移植**：874611a 預設 0.95、範圍 0.9–1.0（AP_MotorsMulticopter.cpp:54-60；韌體預設，不是建議值）；官方 QuadPlane Tuning Process Step 2 給的起點也是 0.95（官方文件原文：[QuadPlane Tuning Process #step-2](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體）。「DShot 沒有死區」是作者的意見，頂端推力是否仍線性要靠推力台或 ESC 轉速資料判斷；大機在高油門時還有電壓下垂的問題。
- **4+1 轉譯（方法層次）**：衝突說明（不混用）：作者（ArduCopter、DShot、8 吋）把 `SPIN_MAX` 設到上限，理由只涉及 DShot 在頂端沒有死區；官方 QuadPlane 流程 Step 2 的起點是維持預設，並要求專業機用推力台資料決定線性範圍，考量的是推力曲線而不是協定。對 4+1，`SPIN_MAX` 應對應推力仍線性的上限：沒有推力台或 ESC 轉速資料時，以官方 Step 2 的起點為參考，實際值經 change_proposal 由使用者決定；有資料時連同 `Q_M_THST_EXPO` 一起評估，同樣經 change_proposal 由使用者決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_SPIN_MAX` | 存在 | 無 @Units | 預設 0.95〔韌體預設〕、範圍 0.9–1.0（AP_MotorsMulticopter.cpp:54-60）。官方 Step 2 給的起點 0.95〔官方原文〕。〔單位：`data/S1.json` 未列 @Units〕 |
  | `MOT_SPIN_MAX` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `Q_M_SPIN_MAX`。 |

  〔官方原文〕＝官方文件原文（[QuadPlane Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) 對應 Step，wiki commit `00305d7f49`）；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體。〔韌體預設〕＝874611a 原始碼的預設值（附檔名:行號），是韌體預設，不是建議值。

- **官方交叉驗證**：衝突（conflict）。衝突：作者把 `SPIN_MAX` 設上限；官方 Step 2 的起點是維持預設，專業機以推力台資料決定。各自的適用條件見 「4+1 轉譯」欄。
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：給的起點是 `Q_M_SPIN_MAX` 0.95（官方文件原文，wiki commit `00305d7f49`；不是本專案的建議值）；業餘機預設通常可用，專業機要用推力台資料決定套用 expo 後仍線性的輸出子區間
  - [Plane 全參數表（latest） #q-m-spin-max](https://ardupilot.org/plane/docs/parameters.html#q-m-spin-max)：推力飽和點，範圍 0.9–1.0，預設 0.95
- **驗證方式**：用推力台或 Q 馬達測試，在 90–100 % 之間量 ESC.RPM 是否還在增加；飛行中 RCOU 接近上限時，看 RATE 追蹤與 QTUN.ThO。
- **ASR 註記**：ASR 只作 "maximum spin"（[00:24:48](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1488s)），作者沒有拼出參數名；`MOT_SPIN_MAX` 是代理依這個說法與 MP 的 SPIN 參數對應的推定（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-29"></a>

#### V1-29 · [00:24:58–00:25:55](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1498s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 24:59–25:53；作者說預設是第 5 通道時確實是不確定的語氣）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：想用遙控器上別的通道切模式，就在 Full Parameter List 搜 `FLTMODE_CH` 改成想用的通道（作者不確定地說預設是第 5 通道）；他目前用三段開關分配 Stabilize、AltHold、Loiter，並說可依通道另外設定。
- **適用條件**：ArduCopter。
- **影片中的 Copter 參數**：`FLTMODE_CH`
- **對 QuadPlane 可移植**：調參時準備「純姿態／定高／定點」三種模式的想法可用，QuadPlane 對應 QSTABILIZE／QHOVER／QLOITER。官方 QuadPlane 文件要求：有重大調參變更後一律在 QSTABILIZE 飛；QHOVER 要先從 QSTABILIZE 切入測試過，才能直接用它起飛。
- **不應直接移植**：Plane 的 `FLTMODE_CH` 預設是 8（ArduPlane/config.h:42-43），不是 5。本專案 HIL 規則禁寫 FLTMODE\*；模式只經 `MAV_CMD_DO_SET_MODE` 切換，覆寫的 ch8 永遠送 `UINT16_MAX`（base 層 `FLTMODE_CH` 8，ch8 ≥ 1750 就是 MANUAL）。
- **4+1 轉譯（方法層次）**：4+1 調參期間準備 QSTABILIZE、QHOVER、QLOITER 三個模式，分別對應「純姿態／定高／定點」。實機的模式通道依遙控器配置；本專案 HIL／SITL 由 GUI 用 `MAV_CMD_DO_SET_MODE` 切換、不寫 FLTMODE\*，覆寫的 ch8 送「不動」，解鎖前讀回 HEARTBEAT.custom_mode 確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FLTMODE_CH` | 存在 | 無 @Units | Plane 預設 8（ArduPlane/config.h:42-43）。本專案 HIL 規則禁寫 FLTMODE\*；模式只經 `MAV_CMD_DO_SET_MODE`。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `FLTMODE1` | 存在 | 無 @Units | 值表含 Q 模式（17 QSTABILIZE、18 QHOVER、19 QLOITER…；ArduPlane/Parameters.cpp:475-479）。本專案禁寫。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 4 要求重大改動後在 QSTABILIZE 飛、QHOVER 先在空中測過才用來起飛；模式通道設定不在調參頁。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 2 點：重大調參改動後的飛行一律用 QSTABILIZE；第 3 點：高度控制器在空中測過前不要用 QHOVER 起飛
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)：QSTABILIZE → QHOVER → QLOITER 的調參順序
  - [Plane 全參數表（latest） #fltmode-ch](https://ardupilot.org/plane/docs/parameters.html#fltmode-ch)：模式切換通道（Plane 預設 8，ArduPlane/config.h:42-43）
- **驗證方式**：用 HEARTBEAT.custom_mode 與 Log 的 MODE 訊息（Mode、Rsn）確認目前模式與切換原因；不在 HIL 板上改 FLTMODE\*。
- **ASR 註記**：ASR 片段「FLT mode CH」已修正為 `FLTMODE_CH`；出處：影片 [00:24:58–00:25:55](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1498s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-30"></a>

#### V1-30 · [00:25:55–00:26:30](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1555s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 27:09 → 26:30（26:30 起已是保留 mAh，見 V1-31）；依數字政策，作者原意拿掉作者的低電壓門檻數值與換算出的每節電壓，改成「作者認為 MP 帶入的低電壓門檻對他的標準 LiPo 合適」；「不應直接移植」刪掉把作者數值換算成本專案兩機電壓的那句（那等於提出本專案建議值）。內容與字幕 25:53–26:30 一致。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者認為失效保護一般「大概」設 RTL 最安全（失聯或電壓過低時飛回起飛點降落）。預設值大多不錯，但值得檢查兩項：低電壓門檻是否適合所用電池（作者認為 MP 帶入的低電壓門檻對他的標準 LiPo 合適），以及電壓要持續低多久才觸發的計時。
- **適用條件**：6S LiPo；ArduCopter。
- **影片中的 Copter 參數**：`BATT_LOW_VOLT`、`BATT_LOW_TIMER`、`BATT_FS_LOW_ACT`
- **對 QuadPlane 可移植**：「每節電壓門檻＋持續時間」的檢查方法可移植。Plane 用的是同一個 AP_BattMonitor（`BATT_LOW_TIMER`、`BATT_LOW_VOLT` 定義在 AP_BattMonitor_Params.cpp:102、117）。
- **不應直接移植**：Plane 的 `BATT_FS_LOW_ACT` 值表不同（Plane：1 RTL、2 Land、4 QLand、6 Loiter to QLand、7 AUTOLAND or RTL 等，AP_BattMonitor_Params.cpp:143-159）。QuadPlane 的 RTL 是固定翼返航模式，從 VTOL 進入時的收尾由 `Q_RTL_MODE` 決定：874611a 值表 0 Disabled、1 Enabled、2 VTOL approach、3 QRTL Always（quadplane.cpp:182-187）；官方 QuadPlane Parameter setup §Setup 第 4 點說明各值行為。作者的門檻是他 6S LiPo 的設定，不換算到本專案機體；兩機的電芯數與電池化學還要向使用者確認，門檻要依實機電池與懸停壓降另外評估，經 change_proposal 由使用者決定。大機懸停電流大、電壓下垂深，計時值要另外評估。`BATT_*` 的細項不在 A8 全表清單裡（SITL 的 `BATT_MONITOR`=0 把它們藏起來了），HIL 的電池也是模擬的。本專案 policy 在 Q25 未決前拒寫 `FS_*`。
- **4+1 轉譯（方法層次）**：4+1 的「低電量時做什麼」要依當下飛行階段分開設計：懸停中電量低時還有沒有能力轉換成固定翼飛回，要用實際的懸停／巡航耗電剖面評估；官方說明 RTL 是固定翼返航，VTOL 收尾由 `Q_RTL_MODE` 決定，QRTL 一律 VTOL 降落。大機懸停電流大、壓降深，計時值要用懸停 Log 的電壓下陷評估，官方也提到低 C 電池長起飛時可能要調高。這是失效保護決策：本專案 policy 在 Q25 未決前不寫 `FS_*`，先在 SITL 電池層驗證，再由使用者決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_RTL_MODE` | 存在 | 無 @Units | 0 Disabled、1 Enabled、2 VTOL approach、3 QRTL Always（quadplane.cpp:182-187）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `BATT_MONITOR` | 存在 | 無 @Units | `AP_PARAM_FLAG_ENABLE`、需重開機（AP_BattMonitor_Params.cpp:21-58）；=0 時其他 `BATT_*` 參數被隱藏，所以不在 A8 清單。本專案板參數快照註記 `BATT_MONITOR`=0。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `BATT_LOW_VOLT` | 存在 | V | （影片的 Copter 參數名）A8 清單沒有（被 `BATT_MONITOR`=0 隱藏），但 874611a 原始碼有定義。定義在 AP_BattMonitor_Params.cpp:112-117。官方：持續低於此值超過 `BATT_LOW_TIMER` 就執行 `BATT_FS_LOW_ACT`；0 停用。〔單位：874611a 原始碼 libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:112-117；`data/S1–S3.json` 未收錄〕 |
  | `BATT_LOW_TIMER` | 存在 | s | （影片的 Copter 參數名）A8 清單沒有（被 `BATT_MONITOR`=0 隱藏），但 874611a 原始碼有定義。範圍 0–120、預設 10（AP_BattMonitor_Params.cpp:96-102）。官方：低 C 數電池長時間起飛可能要調高；0 停用。〔單位：874611a 原始碼 libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:96-102；`data/S1–S3.json` 未收錄〕 |
  | `BATT_FS_LOW_ACT` | 存在 | 無 @Units | （影片的 Copter 參數名）A8 清單沒有（被 `BATT_MONITOR`=0 隱藏），但 874611a 原始碼有定義。Plane 值表 0 Warn、1 RTL、2 Land、3 Terminate、4 QLand、5 Parachute、6 Loiter to QLand、7 AUTOLAND or RTL（AP_BattMonitor_Params.cpp:144-153），與 Copter 不同。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方調參頁沒有談低電量失效保護。參數表定義 `BATT_LOW_VOLT`／`BATT_LOW_TIMER`／`BATT_FS_LOW_ACT`（Plane 值表與 Copter 不同），QuadPlane 參數頁說明 RTL 是固定翼返航、`Q_RTL_MODE` 與 QRTL 的行為。作者「設成 RTL」在 QuadPlane 上要再分 VTOL 段討論。
  - [Plane 全參數表（latest） #batt-low-volt](https://ardupilot.org/plane/docs/parameters.html#batt-low-volt)：電壓持續低於門檻超過 `BATT_LOW_TIMER` 就執行 `BATT_FS_LOW_ACT`；0 停用
  - [Plane 全參數表（latest） #batt-low-timer](https://ardupilot.org/plane/docs/parameters.html#batt-low-timer)：低 C 數電池在長時間起飛時可能要調高；0 停用低電壓錯誤
  - [Plane 全參數表（latest） #batt-fs-low-act](https://ardupilot.org/plane/docs/parameters.html#batt-fs-low-act)：Plane 的低電量動作值表（含 QLand、Loiter to QLand）
  - [QuadPlane Parameters #rtl-mode](https://ardupilot.org/plane/docs/quadplane-parameters.html#rtl-mode)：RTL 是固定翼返航模式；從 VTOL 進入時由 `Q_RTL_MODE` 選擇其他行為
  - [QuadPlane Parameters #qrtl-mode](https://ardupilot.org/plane/docs/quadplane-parameters.html#qrtl-mode)：QRTL 一律以 VTOL 在 home 降落
  - [QuadPlane Parameters #setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#setup)：第 4 點：`Q_RTL_MODE` 各值的行為
- **驗證方式**：看懸停時 BAT.Volt 相對 BAT.VoltR 的下垂量，和門檻比較；觸發時有沒有 MSG／ERR 訊息與 MODE 轉換。先在 SITL 試（電池層是 SITL 限定疊層）。
- **ASR 註記**：參數名是整理者推定；出處：影片 [00:25:55–00:26:30](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1555s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-31"></a>

#### V1-31 · [00:26:31–00:27:09](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1591s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 26:30–26:59；作者原意補上「電池容量設對」這個前提）。起點 26:31 已於 2026-10-26 對原始 ASR 重驗（字幕 26:30）；結束點 27:09 和字幕差 10 秒，在容許範圍內。第一輪：已依核對意見修正。
- **作者原意（轉述）**：如果電池容量設對、電流計校準過、也知道起始容量，就可以另設保留 mAh 當觸發條件；設 0 就停用，只看電壓。
- **適用條件**：電流計已校準、電池容量已知。
- **影片中的 Copter 參數**：`BATT_LOW_MAH`、`BATT_CAPACITY`
- **對 QuadPlane 可移植**：Plane 共用同一組 AP_BattMonitor 參數（AP_BattMonitor_Params.cpp:76、125）。
- **不應直接移植**：這條取決於電流計的精度。4+1 QuadPlane 如果前推與升力共用電池，懸停和巡航的耗電差很多，保留 mAh 要用實際任務的耗電剖面來定。這些參數名不在 A8 全表清單裡（被 `BATT_MONITOR`=0 隱藏）。
- **4+1 轉譯（方法層次）**：4+1 若升力與前推共用電池，保留量要依任務的懸停段與巡航段耗電分配，並保留轉換與 VTOL 降落所需的量；電流計精度用回充量比對。HIL 的電池是模擬的，無法驗證電流計。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `BATT_MONITOR` | 存在 | 無 @Units | `AP_PARAM_FLAG_ENABLE`、需重開機（AP_BattMonitor_Params.cpp:21-58）；=0 時其他 `BATT_*` 參數被隱藏，所以不在 A8 清單。本專案板參數快照註記 `BATT_MONITOR`=0。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `BATT_LOW_MAH` | 存在 | mAh | （影片的 Copter 參數名）A8 清單沒有（被 `BATT_MONITOR`=0 隱藏），但 874611a 原始碼有定義。定義在 AP_BattMonitor_Params.cpp:120-125。官方：0 停用剩餘容量失效保護。〔單位：874611a 原始碼 libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:120-125；`data/S1–S3.json` 未收錄〕 |
  | `BATT_CAPACITY` | 存在 | mAh | （影片的 Copter 參數名）A8 清單沒有（被 `BATT_MONITOR`=0 隱藏），但 874611a 原始碼有定義。定義在 AP_BattMonitor_Params.cpp:71-76。〔單位：874611a 原始碼 libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp:71-76；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：一致（consistent）。官方參數表的 `BATT_LOW_MAH` 說明與作者一致（剩餘容量觸發、0 停用）；電流計要先校準的前提，官方參數表沒寫。
  - [Plane 全參數表（latest） #batt-low-mah](https://ardupilot.org/plane/docs/parameters.html#batt-low-mah)：剩餘容量低於此值就執行 `BATT_FS_LOW_ACT`；0 停用剩餘容量失效保護
- **驗證方式**：飛後比對 BAT.CurrTot 與充電器回充的 mAh，誤差應在數 % 以內；記錄觸發當下的 BAT.CurrTot。
- **ASR 註記**：參數名是代理推定。

<a id="v1-32"></a>

#### V1-32 · [00:26:59–00:27:09](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1619s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容與字幕 26:59–27:09 一致，但依數字政策，作者原意拿掉作者的失效 PWM 門檻數值，改成「作者說他提到的那個失效 PWM 門檻值就可以用」（作者是直接念出數值，沒有提畫面；先前寫的「畫面上的」是整理者加的、無法核對，2026-10-26 依審查意見拿掉）。起點 26:59 已於 2026-10-26 對原始 ASR 重驗（字幕 26:59）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：遙控失效保護要啟用，動作設成一律 RTL；作者說他提到的那個失效 PWM 門檻值就可以用（作者數值依數字政策不記）。
- **適用條件**：ArduCopter；作者的接收機。
- **影片中的 Copter 參數**：`FS_THR_ENABLE`、`FS_THR_VALUE`
- **對 QuadPlane 可移植**：可移植的原則：RC 失聯時要有明確的動作，失效門檻要低於正常的最低油門。
- **不應直接移植**：Plane 用 `THR_FAILSAFE`＋`THR_FS_VALUE`（預設 950、範圍 925–2200，ArduPlane/Parameters.cpp:406-420；韌體預設，不是建議值），再搭配短／長兩段動作 `FS_SHORT_ACTN`／`FS_LONG_ACTN`，和 Copter 的單一動作不同。官方 QuadPlane Parameter setup §Setup：VTOL 飛行中 RC 失聯超過 `FS_LONG_TIMEOUT` 會立即 QLAND，除非設 `Q_OPTIONS` bit 5（改 QRTL）或 bit 20（改 RTL，優先於 bit 5）。本專案板上 `THR_FAILSAFE` 是 0（HIL 斷流不是失效保護），policy 在 Q15／Q25 未決前拒寫 `THR_FAILSAFE`／`FS_*`。
- **4+1 轉譯（方法層次）**：衝突說明（不混用）：作者（ArduCopter）建議啟用 RC 失效保護、動作一律 RTL、門檻用他接收機合適的值；QuadPlane 官方行為是固定翼段依 `FS_LONG_ACTN`，VTOL 段預設立即 QLAND，要改成 QRTL 或 RTL 得設 `Q_OPTIONS` 對應位元，參數名也是 Plane 的 `THR_FAILSAFE`／`THR_FS_VALUE`。Copter 的「一律 RTL」不能直接搬到 QuadPlane。對 4+1 要分固定翼段與 VTOL 段各自設計動作；本專案板上 `THR_FAILSAFE` 為 0 且 policy 拒寫，屬使用者決定（Q25）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `THR_FAILSAFE` | 存在 | 無 @Units | 0/1/2（ArduPlane/Parameters.cpp:406-411）。本專案板上為 0；policy 在 Q15／Q25 未決前拒寫。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `THR_FS_VALUE` | 存在 | 無 @Units | 874611a 沒有 @Units（描述為油門通道 PWM）；範圍 925–2200、預設 950（Parameters.cpp:414-420）。官方：應遠低於油門通道的正常最低值。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `FS_SHORT_ACTN` | 存在 | 無 @Units | 值表 0–4（Parameters.cpp:438-442）。policy 拒寫 `FS_*`。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `FS_LONG_ACTN` | 存在 | 無 @Units | 值表 0 Continue、1 RTL、2 Glide、3 Parachute、4 Auto、5 AUTOLAND（Parameters.cpp:445-449；官方 QuadPlane Parameter setup 沒列 5）。policy 拒寫 `FS_*`。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `RC_FS_TIMEOUT` | 存在 | s | 範圍 0.1–10、預設 1.0（RC_Channels_VarInfo.h:107-113）。〔單位：874611a 原始碼 libraries/RC_Channel/RC_Channels_VarInfo.h:107-113；`data/S1–S3.json` 未收錄〕 |
  | `FS_THR_ENABLE` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `THR_FAILSAFE`。 |
  | `FS_THR_VALUE` | **不存在** | — | （Copter 參數名）874611a ArduPlane 沒有這個名字；QuadPlane 對應的是 `THR_FS_VALUE`。 |
  | `Q_OPTIONS` | 存在 | 無 @Units | 本代理補列。官方 QuadPlane Parameter setup：bit 5 讓 VTOL 模式的失效保護改 QRTL、bit 20 改 RTL（bit 20 優先）。〔單位：`data/S2.json` 未列 @Units〕 |
  | `FS_LONG_TIMEOUT` | 存在 | 無 @Units | 本代理補列。官方：RC 失聯超過這個時間，固定翼段依 `FS_LONG_ACTN`、VTOL 段預設立即 QLAND。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：衝突（conflict）。衝突：Copter 的「一律 RTL」對上 QuadPlane VTOL 段 RC 失聯預設立即 QLAND；Plane 的參數名與兩段動作也不同。
  - [QuadPlane Parameters #setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#setup)：第 1 點：固定翼飛行中 RC 失聯超過 `FS_LONG_TIMEOUT` 依 `FS_LONG_ACTN`；第 2 點：VTOL 飛行中 RC 失聯超過 `FS_LONG_TIMEOUT` 會立即 QLAND，除非設 `Q_OPTIONS` bit 5（改 QRTL）或 bit 20（改 RTL）
  - [Plane 全參數表（latest） #thr-failsafe](https://ardupilot.org/plane/docs/parameters.html#thr-failsafe)：Plane 的 RC 失效保護開關（偵測油門低於 `THR_FS_VALUE`、接收機失去有效訊號或 FS 位元）
  - [Plane 全參數表（latest） #thr-fs-value](https://ardupilot.org/plane/docs/parameters.html#thr-fs-value)：門檻應遠低於油門通道的正常最低值
  - [Plane 全參數表（latest） #rc-fs-timeout](https://ardupilot.org/plane/docs/parameters.html#rc-fs-timeout)：RC 失聯後多少秒觸發
- **驗證方式**：先在 SITL 用停送 RC 覆寫來測（SITL 停送覆寫的行為和板上不同，UI 要標明）。實機拆槳、關掉遙控器，看 MSG 的 failsafe 訊息、MODE 切換，以及 RCIN.C3 是否低於 `THR_FS_VALUE`。
- **ASR 註記**：ASR 作 "fail safe pwm"（[00:27:06](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1626s)），作者沒有拼出參數名；`FS_THR_ENABLE`／`FS_THR_VALUE` 是代理依這個說法與 Copter 參數表對應的推定（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-33"></a>

#### V1-33 · [00:27:09–00:27:31](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1629s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意與字幕 27:09–27:31 一致（只補上用途舉例）；依數字政策，候選表 `Q_M_BAT_VOLT_MAX`／MIN 的官方公式改成只標錨點，和 V1-14「分級表與數值本檔不轉錄」的做法一致。第一輪：通過。
- **作者原意（轉述）**：要用 mAh 追蹤電量（例如用保留 mAh 觸發失效保護），就必須填對電池容量，並確認電流感測器校準正確。
- **適用條件**：有電流感測器。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：準確的電池量測對 QuadPlane 特別重要。官方 QuadPlane 文件指出，油門提高或前推馬達啟動時的電壓下垂會讓升力推力非線性，`Q_M_BAT_VOLT_MAX`／MIN 的補償就靠電池電壓量測；`Q_M_BAT_IDX` 要指向升力馬達用的那顆電池。
- **不應直接移植**：本專案 HIL 的電池由模擬提供，無法驗證實際的感測器校準。
- **4+1 轉譯（方法層次）**：對 4+1，與 PID 直接相關的是電壓量測：VTOL 推力補償依賴 `Q_M_BAT_IDX` 所指電池的電壓，升力與前推分開電池時要選對。mAh 計量主要用在失效保護與任務規劃。HIL 的電池是模擬的，無法驗證電流計校準。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `BATT_MONITOR` | 存在 | 無 @Units | `AP_PARAM_FLAG_ENABLE`、需重開機（AP_BattMonitor_Params.cpp:21-58）；=0 時其他 `BATT_*` 參數被隱藏，所以不在 A8 清單。本專案板參數快照註記 `BATT_MONITOR`=0。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `Q_M_BAT_IDX` | 存在 | 無 @Units | 範圍 0–15；決定用哪個電池監測做推力電壓補償（官方 Step 1：要指向 VTOL 馬達用的電池）。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_M_BAT_VOLT_MAX` | 存在 | V | 預設 0＝不做電壓補償（韌體預設，不是建議值）；範圍 6–53 V（AP_MotorsMulticopter.cpp:62-68）。官方 Step 1 依電芯數與電池化學給公式（官方文件原文，數值見 [TP#step-1](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)，wiki commit `00305d7f49`；本檔不轉錄，也不是本專案的建議值）。〔單位：`data/S1.json`〕 |
  | `Q_M_BAT_VOLT_MIN` | 存在 | V | 預設 0（韌體預設，不是建議值）；範圍 6–42 V；執行時強制 ≥ 0.6×MAX（不存檔）。官方 Step 1 依電芯數與電池化學給公式（同上，見 TP#step-1，本檔不轉錄）。〔單位：`data/S1.json`〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 1 強調電壓量測與 `Q_M_BAT_IDX`（VTOL 推力的電壓補償），沒有談 mAh 計量與電流計校準。
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)：電壓下陷（油門升高或前推馬達啟動）在 QuadPlane 很常見；`Q_M_BAT_IDX` 要指向 VTOL 馬達的電池；`Q_M_OPTIONS` 決定用下陷補償後或原始電壓
  - [Plane 全參數表（latest） #q-m-bat-idx](https://ardupilot.org/plane/docs/parameters.html#q-m-bat-idx)：用哪個電池監測做補償
- **驗證方式**：BAT.Volt 和電表讀數比對、BAT.CurrTot 和回充量比對。懸停時看 QTUN.ThO 是否隨 BAT.Volt 下降而漂移；漂移越小，代表補償越有效。
- **ASR 註記**：出處：影片 [00:27:09–00:27:31](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1629s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-34"></a>

#### V1-34 · [00:27:31–00:28:11](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1651s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 27:31–28:19：拆槳、再三確認、Quad X 與 Quad V）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：做馬達測試前先拆槳。一般 4in1 ESC 照 SERVOn＝Motorn 設，馬達順序會錯，必須逐顆確認轉的是對的那顆、轉向也符合機架圖，並再三確認，否則起飛時可能大摔。
- **適用條件**：BF 式 4in1 ESC。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：拆槳、逐顆測試、對照機架圖是通用的安全步驟。官方 QuadPlane Tuning Process 也要求起飛前做馬達編號與轉向檢查。
- **不應直接移植**：BF 4in1 的錯位是小機特有的問題。QuadPlane 用 Q 馬達測試（ArduPlane/motor_test.cpp），升力馬達預設在 SERVO5–8。HIL 的馬達是模擬的，這項檢查只適用實機。
- **4+1 轉譯（方法層次）**：4+1 實機用 Q 馬達測試逐顆確認升力馬達的編號與轉向，並確認前推馬達沒有被當成升力馬達；改過 SERVOn_FUNCTION、frame 參數或 ESC 設定後都要重做。HIL 的馬達是模擬的，這項只對實機。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_FRAME_TYPE` | 存在 | 無 @Units | 預設 1 X；值表含 3 H、12 BetaFlightX 等（quadplane.cpp:154-159）。官方 Step 8：X 型馬達外傾、H 型內傾；裝在固定於機翼的 boom 上通常設 X。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO5_FUNCTION` | 存在 | 無 @Units | QuadPlane 把 Motor1..n 的預設輸出放在 CH5 起（ArduPlane/quadplane.cpp:666-672）。實機實際配線要讀全表確認。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：一致（consistent）。與官方 Step 4 一致（馬達編號與轉向檢查、frame type 正確）；拆槳的要求在 Step 2 與 `Q_ESC_CAL` 說明中都有。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 1 點：用 Mission Planner 馬達測試做馬達編號與轉向檢查，確認 frame type 正確
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)：用馬達測試找端點時要拆槳
  - [Plane 全參數表（latest） #q-esc-cal](https://ardupilot.org/plane/docs/parameters.html#q-esc-cal)：ESC 校正前要拆槳
- **驗證方式**：用 Q 馬達測試依 A、B、C… 的順序逐顆轉，對照 Quad X 圖（測試字母的順序依官方馬達測試文件，待核對），同時看 RCOU 哪個通道在變化。
- **ASR 註記**：出處：影片 [00:27:31–00:28:11](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1651s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-35"></a>

#### V1-35 · [00:28:11–00:29:59](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1691s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過；作者給的 SERVO→Motor 對應已在字幕 28:19 核對（見 ASR 註記）。字幕起點 28:19 和條目差 8 秒，在容許範圍內。第一輪：通過。
- **作者原意（轉述）**：作者給了常見 Betaflight 4in1、一般安裝方向下的 SERVO→Motor 對應，當起點但仍要自己確認。做法是先用 1:1 對應，逐顆測試並在紙上記下每個輸出實際轉的是哪顆，再依機架圖改 Motor 編號，有系統地慢慢做。
- **適用條件**：常見的 BF 4in1 ESC、一般安裝方向。
- **影片中的 Copter 參數**：`SERVO1_FUNCTION`、`SERVO2_FUNCTION`、`SERVO3_FUNCTION`、`SERVO4_FUNCTION`
- **對 QuadPlane 可移植**：「1:1 起手 → 實測 → 紙上記錄 → 改 function」的流程可移植。
- **不應直接移植**：那組具體對應只適用作者用的 BF 4in1，QuadPlane 的升力馬達通道從 SERVO5 開始。另一個選項是 `Q_FRAME_TYPE` 12（BetaFlightX，ArduPlane/quadplane.cpp:157），讓混控直接用 BF 的編號；這是代理從原始碼找到的，沒有在實機驗證過。
- **4+1 轉譯（方法層次）**：4+1 的升力馬達先用預設的 Motor1–4（SERVO5 起），實測後再改 function 或配線；BF 式腳位的具體對應只適用作者的 4in1。`Q_FRAME_TYPE` 的 BetaFlightX 選項只有在升力 ESC 真的照 BF 慣例排線時才考慮，而且要先在 SITL 確認混控方向。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO5_FUNCTION` | 存在 | 無 @Units | QuadPlane 把 Motor1..n 的預設輸出放在 CH5 起（ArduPlane/quadplane.cpp:666-672）。實機實際配線要讀全表確認。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `Q_FRAME_TYPE` | 存在 | 無 @Units | 預設 1 X；值表含 3 H、12 BetaFlightX 等（quadplane.cpp:154-159）。官方 Step 8：X 型馬達外傾、H 型內傾；裝在固定於機翼的 boom 上通常設 X。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO1_FUNCTION` | 存在 | 無 @Units | （影片的 Copter 參數名）Plane 預設 Aileron（ArduPlane/Parameters.cpp:1358）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO2_FUNCTION` | 存在 | 無 @Units | （影片的 Copter 參數名）Plane 預設 Elevator（ArduPlane/Parameters.cpp:1359）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO3_FUNCTION` | 存在 | 無 @Units | （影片的 Copter 參數名）Plane 預設 Throttle（前推；ArduPlane/Parameters.cpp:1360）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO4_FUNCTION` | 存在 | 無 @Units | （影片的 Copter 參數名）Plane 預設 Rudder（ArduPlane/Parameters.cpp:1361）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方要求做馬達編號檢查，但具體重新對應的程序在 Copter 的馬達測試頁（未讀）；作者的 BF 對應不在官方文件裡。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 1 點要求做馬達編號檢查（細節連到 Copter 的馬達測試頁，本次未讀）
- **驗證方式**：改完再做一次完整的 Q 馬達測試。第一次在 QSTABILIZE 離地時，觀察有沒有自旋或翻覆的傾向，有就立即降落。
- **ASR 註記**：已核對：作者給的對應是 SERVO1→Motor4、SERVO2→Motor1、SERVO3→Motor2、SERVO4→Motor3（影片 [00:28:19](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1699s)，2026-10-26 第二輪對原始 ASR 確認）。這是輸出通道對應，只適用作者的 BF 4in1，不是調參數值。

<a id="v1-36"></a>

#### V1-36 · [00:29:22–00:29:59](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1762s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 29:31–29:47；起點和條目差 9 秒，在容許範圍內）。第一輪：通過。
- **作者原意（轉述）**：轉向錯的馬達，作者是在 MP Servo Output 頁勾選該輸出的 reverse 來反轉。
- **適用條件**：DShot 4in1；作者的 MP 版本。
- **影片中的 Copter 參數**：`SERVO1_REVERSED`
- **對 QuadPlane 可移植**：每顆馬達的轉向都必須確認，這個要求通用。
- **不應直接移植**：在 874611a 原始碼裡，DShot 馬達轉向是由 `SERVO_BLH_RVMASK` 反轉（AP_BLHeli.cpp:153-159，第 1491 行設進 rcout 的 reversed mask）。我沒有找到 SERVOn_REVERSED 會改變 DShot 馬達轉向的程式路徑，所以不要照搬作者在 MP 勾 reverse 的做法。PWM ESC 要在 ESC 端改（對調任兩條相線，或改 ESC 設定）。`SERVO_BLH_RVMASK` 不在 A8 SITL 清單（SITL 沒編入 BLHeli），實機板上有沒有要另外確認。
- **4+1 轉譯（方法層次）**：4+1 實機：PWM ESC 用對調任兩條相線或改 ESC 設定來改轉向；DShot／BLHeli 類 ESC 依官方參數表用 `SERVO_BLH_RVMASK`（實機板是否編入要讀板上全表確認）。MP 的 reverse 勾選框實際寫哪個參數未知，不要依賴它改 DShot 轉向。改完用 Q 馬達測試確認轉向，飛行中看 RATE.Y 是否跟隨 RATE.YDes。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO5_REVERSED` | 存在 | 無 @Units | 對 PWM 輸出換算有效（SRV_Channel）；對 DShot 馬達轉向是否有效未證實：874611a 的 DShot 轉向走 `SERVO_BLH_RVMASK`（AP_BLHeli.cpp:153-159、1491）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO1_REVERSED` | 存在 | 無 @Units | （影片的 Copter 參數名）同 `SERVO5_REVERSED` 的說明；在 Plane 上 SERVO1 預設是副翼，反轉會改舵面方向。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `SERVO_BLH_RVMASK` | 未確認（依板子編譯設定） | 無 @Units | A8 清單沒有；874611a 原始碼有定義（AP_BLHeli.cpp:153-159），但只在編入 BLHeli 支援的板子出現。本代理補列。官方參數表：用來讓 ESC 反轉馬達轉向，需重開機。A8 SITL 清單沒有（SITL 沒編入 BLHeli）；實機板是否編入要讀板上全表確認。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數表把 `SERVO_BLH_RVMASK` 描述為讓 ESC 反轉馬達轉向，SERVOn_REVERSED 只描述為輸出反轉，和 874611a 原始碼查到的 DShot 轉向機制一致。作者在 MP 勾 reverse 的做法官方沒有談，勾選框寫的是哪個參數未知。
  - [Plane 全參數表（latest） #servo-blh-rvmask](https://ardupilot.org/plane/docs/parameters.html#servo-blh-rvmask)：用來設定 ESC 反轉馬達轉向；與 `SERVO_BLH_3DMASK` 合用時會改變正方向；需重開機
  - [Plane 全參數表（latest） #servo1-reversed](https://ardupilot.org/plane/docs/parameters.html#servo1-reversed)：反轉該輸出通道（官方只描述為輸出反轉）
- **驗證方式**：`SERVO5_REVERSED` 只是字面上的對應名，它對 DShot 馬達轉向是否有效未經證實，要先看實機板的韌體原始碼與參數表。改完用 Q 馬達測試搭配紙條或轉速計確認轉向；飛行中看 RATE.Y 是否跟隨 RATE.YDes、PIQY 有沒有異常飽和。
- **ASR 註記**：「reverse 勾選＝SERVOn_REVERSED」是代理推定；DShot 轉向的實際機制已由我對 874611a 原始碼查證。

<a id="v1-37"></a>

#### V1-37 · [00:30:05–00:30:40](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1805s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 30:05–30:40）。「約 5–10 秒」確實可以理解成推升時間或維持時間；油門百分比是測試程序，不是調參設定值。第一輪：已依核對意見修正。
- **作者原意（轉述）**：羅盤干擾檢查不是必要但值得做：要裝槳才有具代表性的電流，所以把槳反裝讓機體壓向地面並綁牢（不可用手或腳壓住），再慢慢把油門推到 50–75 % 約 5–10 秒（原話也可以理解成在該油門維持 5–10 秒），看羅盤讀值受影響多少。
- **適用條件**：ArduCopter 的 CompassMot 功能；8 吋機。
- **影片中的 Copter 參數**：`COMPASS_MOTCT`
- **對 QuadPlane 可移植**：「在真實電流下量羅盤干擾」以及「機體要綁牢、不可用身體壓住」這兩個原則可移植。
- **不應直接移植**：874611a 的 CompassMot 例程只存在於 ArduCopter（ArduCopter/compassmot.cpp；GCS_MAVLink_Copter.cpp:397-401 處理 compassmot 校正指令），ArduPlane 沒有覆寫這個分支；通用的 `GCS_MAVLINK`::\_handle_command_preflight_calibration 預設回 `MAV_RESULT_UNSUPPORTED`（GCS_Common.cpp:4921-4923、4990），所以 MP 的 CompassMot 按鈕對 QuadPlane 不適用（原始碼推得 Plane 回 UNSUPPORTED；MP 端如何顯示待實機確認）。Plane 仍有 `COMPASS_MOTCT` 與 `COMPASS_MOT_*`：用電流補償時會讀電池電流（AP_Compass_Backend.cpp:117-124），但我 grep 沒看到 ArduPlane 呼叫 compass.set_throttle（只有 ArduCopter/Copter.cpp:628 呼叫），所以油門型補償在 Plane 不會生效。22 吋、12S 反槳綁地推到 50–75 % 的推力與危險性，遠大於 8 吋機。
- **4+1 轉譯（方法層次）**：4+1 沒有可用的 CompassMot 例程，干擾評估改用飛行 Log：懸停（升力大電流）與前飛（前推大電流）分別看 MAG 向量長度與方向隨 BAT.Curr 的變化。Plane 只有電流型補償可能生效，而且要電流計可用；官方把 `COMPASS_MOTCT` 標成不要手動改，所以要不要啟用補償是使用者決定。大槳反裝綁地推升的推力與危險性遠高於小機，不建議照做。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `COMPASS_MOTCT` | 存在 | 無 @Units | 0 停用、1 Use Throttle、2 Use Current（AP_Compass.cpp:144-150）。官方參數表：不要手動改（屬校正參數）。Plane 不呼叫 compass.set_throttle（只有 ArduCopter/Copter.cpp:628 有），所以 1（油門）在 Plane 無效【原始碼推得】；2（電流）要電流計可用（AP_Compass_Backend.cpp:119-124）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |
  | `COMPASS_MOT_X` | 存在 | mGauss/A | 範圍 −1000–1000；官方：乘上目前油門或電流後加到羅盤 X 軸讀值；屬校正參數。〔單位：874611a 原始碼 libraries/AP_Compass/AP_Compass.cpp:156；`data/S1–S3.json` 未收錄〕 |
  | `COMPASS_MOT_Y` | 存在 | mGauss/A | 同 `COMPASS_MOT_X`（Y 軸）。〔單位：874611a 原始碼 libraries/AP_Compass/AP_Compass.cpp:165；`data/S1–S3.json` 未收錄〕 |
  | `COMPASS_MOT_Z` | 存在 | mGauss/A | 同 `COMPASS_MOT_X`（Z 軸）。〔單位：874611a 原始碼 libraries/AP_Compass/AP_Compass.cpp:174；`data/S1–S3.json` 未收錄〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁面沒有談 CompassMot；參數表把 `COMPASS_MOTCT` 標成「不要手動改」。874611a 原始碼：Plane 沒有 compassmot 處理（通用處理器回 UNSUPPORTED），也不呼叫 compass.set_throttle。
  - [Plane 全參數表（latest） #compass-motct](https://ardupilot.org/plane/docs/parameters.html#compass-motct)：Motor interference compensation type；官方標注「Do not change manually」，屬校正參數
  - [Plane 全參數表（latest） #compass-mot-x](https://ardupilot.org/plane/docs/parameters.html#compass-mot-x)：乘上目前油門（或電流）後加到羅盤 X 軸讀值，單位 mGauss/A；屬校正參數
  - （官方 QuadPlane 調參頁沒有談 CompassMot）
- **驗證方式**：改用飛行 Log 評估：懸停與爬升時，MAG.MagX／Y／Z 的向量長度與方向隨 BAT.Curr 怎麼變。需要的話離線擬合 `COMPASS_MOT_*`（單位 mGauss/A）；但官方參數表把 `COMPASS_MOTCT` 標成「不要手動改」、`COMPASS_MOT_*` 標成校正參數，手動擬合後寫入不是官方流程，屬待驗證的工程做法，要先由使用者決定，而且只寫在實機、經同意後寫入。電流型補償還要電流計可用（AP_Compass_Backend.cpp:119-124）。
- **ASR 註記**：出處：影片 [00:30:05–00:30:40](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1805s)；2026-10-26 第二輪已對原始 ASR 字幕核對。`COMPASS_MOTCT` 是整理者推定。

<a id="v1-38"></a>

#### V1-38 · [00:30:40–00:31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1840s) · A 機械／動力／量測基礎 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：門檻數字與字幕 30:40–31:02 一致、保留，但依數字政策補上統一標籤「作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準」（作者原意與「不應直接移植」欄）。第一輪：通過。
- **作者原意（轉述）**：作者判讀羅盤干擾的門檻：低於 30 % 沒問題，30–60 % 也許可以但應考慮移位，超過 60 % 一定要把羅盤移離電池線、馬達線與磁性物。這是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。
- **適用條件**：以 ArduCopter CompassMot 輸出的干擾百分比判讀。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「干擾占地磁場強度的比例」是有用的量化指標。
- **不應直接移植**：這個百分比的定義來自 Copter 的 CompassMot 結果，Plane 沒有同一個工具；門檻是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準，作者也沒有給來源。
- **4+1 轉譯（方法層次）**：Plane 沒有同一個百分比工具；用 Log 近似量（本專案工程建議）並和實際航向表現、EKF 磁量創新比一起判斷，不套作者的門檻。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `COMPASS_MOTCT` | 存在 | 無 @Units | 0 停用、1 Use Throttle、2 Use Current（AP_Compass.cpp:144-150）。官方參數表：不要手動改（屬校正參數）。Plane 不呼叫 compass.set_throttle（只有 ArduCopter/Copter.cpp:628 有），所以 1（油門）在 Plane 無效【原始碼推得】；2（電流）要電流計可用（AP_Compass_Backend.cpp:119-124）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有干擾百分比門檻。
  - （無）官方 QuadPlane 文件沒有干擾百分比門檻
- **驗證方式**：用 Log 自己算一個近似量：最大懸停電流時的 MAG 向量，減去電流約為 0 時的 MAG 向量，取長度後除以地磁場強度（本專案工程建議的近似，不是官方定義）。
- **ASR 註記**：出處：影片 [00:30:40–00:31:03](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1840s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-39"></a>

#### V1-39 · [00:31:03–00:31:50](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s) · B 濾波 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 31:04–31:50）。取樣率是取樣設定，等於 H7 的韌體預設，不算作者的濾波調參數值。第一輪：通過。
- **作者原意（轉述）**：F7／H7 飛控要確認快速取樣有開（`INS_FAST_SAMPLE`）、陀螺取樣率設成 2 kHz 那一檔（`INS_GYRO_RATE`）。作者的理由是避免 500 Hz 以上的馬達頻率混疊；小機的馬達頻率常超過 500 Hz，所以特別重要。新板通常已經是預設，但值得檢查。
- **適用條件**：F7／H7 飛控；小型多旋翼。
- **影片中的 Copter 參數**：`INS_FAST_SAMPLE`、`INS_GYRO_RATE`
- **對 QuadPlane 可移植**：參數名在 Plane 相同。`INS_FAST_SAMPLE` 是「要開快速取樣的 IMU」位元遮罩：874611a 通用預設 1（只有第一顆，AP_InertialSensor.cpp:53-55、546-551），但板子 hwdef 會覆寫——CubeBlack build 為 5（第一＋第三顆）、CubeOrangePlus-SimOnHardWare build 為 7（三顆，build/CubeBlack/hwdef.h:68、build/CubeOrangePlus-SimOnHardWare/hwdef.h:65；Pioneer 出廠 4.7.1 的一般 CubeOrangePlus hwdef 本次未查）；`INS_GYRO_RATE` 在 F7／H7 預設 1、其他平台預設 0，改了要重開機才生效（85-88、592-598）。
- **不應直接移植**：Pioneer 的 Cube Orange+ 是 H7，預設已是 2 kHz；Hero 的 CubeBlack 是 F4，預設 1 kHz，作者的 F7／H7 建議不直接涵蓋它。22／15 吋升力槳的馬達基頻遠低於 500 Hz（推論），混疊風險主要會來自前推馬達、結構共振或高次諧波，要看實測頻譜。HIL 的 IMU 資料由 SimOnHW 模擬，HIL 的頻譜不能代表實機。
- **4+1 轉譯（方法層次）**：官方的判準是「陀螺取樣率至少要是最高濾波頻率的兩倍」，作者的理由是避免馬達噪聲混疊；兩者方向一致。對 4+1，大槳升力馬達的基頻較低（推論），混疊風險主要來自前推馬達與結構共振的高頻成分，要用實機批次取樣頻譜確認。確認時要看「主 IMU 的位元有沒有開」，不是看參數是不是 1。HIL 的 IMU 來自 SIM 模型，這兩個參數在 HIL 上的效果未確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_FAST_SAMPLE` | 存在 | 無 @Units | 位元遮罩（0 第一顆、1 第二顆、2 第三顆 IMU）。通用預設 1，但 hwdef 覆寫：CubeBlack build 5、CubeOrangePlus-SimOnHardWare build 7（build/CubeBlack/hwdef.h:68、build/CubeOrangePlus-SimOnHardWare/hwdef.h:65）。HIL 用模擬 IMU 後端，效果未確認。〔單位：`data/S1.json` 未列 @Units〕 |
  | `INS_GYRO_RATE` | 存在 | 無 @Units | 0 1 kHz、1 2 kHz、2 4 kHz、3 8 kHz；F7／H7 預設 1、其他 0（CubeBlack F427＝0、Cube Orange+ H757＝1）；需重開機。官方：取樣率至少要是最高濾波頻率的兩倍；不支援快速取樣的 IMU 固定 1 kHz。〔單位：`data/S1.json` 未列 @Units〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數表：`INS_GYRO_RATE` 至少要是最高濾波頻率的兩倍，`INS_FAST_SAMPLE` 是 IMU 位元遮罩。方向與作者一致；作者的混疊理由與「小機尤其重要」官方沒寫。
  - [Plane 全參數表（latest） #ins-fast-sample](https://ardupilot.org/plane/docs/parameters.html#ins-fast-sample)：要啟用快速取樣的 IMU 位元遮罩
  - [Plane 全參數表（latest） #ins-gyro-rate](https://ardupilot.org/plane/docs/parameters.html#ins-gyro-rate)：快速取樣 IMU 的陀螺速率，也是 IMU 濾波器運作的取樣率，至少要是最高濾波頻率的兩倍；不支援快速取樣的 IMU 固定 1 kHz；需重開機
- **驗證方式**：用 ISBH.smp_rate 確認實際取樣率；在 ISBD 頻譜裡看 Nyquist 附近有沒有折回的峰；用 PM.LR、PM.Load 確認 CPU 負載。
- **ASR 註記**：ASR 片段「ins fast sample」與「in(s) gyro rate」已修正為參數名；出處：影片 [00:31:03–00:31:50](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1863s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-40"></a>

#### V1-40 · [00:31:50–00:32:49](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1910s) · B 濾波 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 31:51–32:46；32:43 作者口誤說成 kHz 解析度，前文是 1 Hz）。第一輪：通過。
- **作者原意（轉述）**：批次取樣的每批點數依陀螺取樣率選，目標是約 1 Hz 的頻率解析度（解析度＝取樣率 ÷ 每批點數）：1 kHz 時預設點數就夠，2 kHz 可以加倍。
- **適用條件**：做 FFT 頻譜分析、準備設定陷波濾波器。
- **影片中的 Copter 參數**：`INS_LOG_BAT_CNT`
- **對 QuadPlane 可移植**：「解析度＝取樣率 ÷ 點數」是一般 FFT 原理，可以直接用。874611a 的 `INS_LOG_BAT_CNT` 預設 1024，會向下取整為 32 的倍數，重開機後生效（BatchSampler.cpp:9-15）。
- **不應直接移植**：大機的主要振動峰頻率較低（推論），1 Hz 解析度相對於峰寬已經夠用；點數加大會增加日誌頻寬，大機的日誌較長，要確認 SD 卡寫入跟得上。
- **4+1 轉譯（方法層次）**：「解析度＝取樣率 ÷ 點數」可直接用。4+1 大槳主峰頻率低，解析度要相對於峰的位置與寬度來選；官方要求的懸停取樣時間長，SD 卡頻寬要用 DSF.Dp 確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_CNT` | 存在 | 無 @Units | 預設 1024；向下取整為 32 的倍數；需重開機；記憶體約 3×CNT×2 bytes（BatchSampler.cpp:9-15、63）。〔單位：`data/S1.json`／`data/S3.json` 未列 @Units〕 |
  | `INS_LOG_BAT_LGIN` | 存在 | ms | 預設 20 ms（BatchSampler.cpp:32-37）。〔單位：`data/S1.json`／`data/S3.json`〕 |
  | `INS_LOG_BAT_LGCT` | 存在 | 無 @Units | 預設 32（BatchSampler.cpp:39-43）。〔單位：`data/S1.json`／`data/S3.json` 未列 @Units〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。參數表定義 `INS_LOG_BAT_CNT`（32 的倍數、重開機生效）；官方 Step 9 指向 Notch Filtering 頁（未讀），本次沒有核對 1 Hz 的目標。
  - [Plane 全參數表（latest） #ins-log-bat-cnt](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-cnt)：每批樣本數，向下取整為 32 的倍數，下次開機生效
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：先無操縱懸停 2 分鐘、`INS_LOG_BAT_MASK`＝1，再照 Notch Filtering 頁設陷波（該頁本次未讀，沒有核對它對樣本數的建議）
- **驗證方式**：看 ISBH.smp_cnt（每批點數）與 ISBH.smp_rate，確認解析度約 1 Hz；DSF.Dp 應為 0（沒有掉資料）。
- **ASR 註記**：作者在 32:43 一度口誤說成 kHz 解析度，前文是 1 Hz（影片 [00:31:50–00:32:49](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1910s)，2026-10-26 第二輪對原始 ASR 字幕確認）。`INS_LOG_BAT_CNT` 是整理者由 MP 欄位對應的。

<a id="v1-41"></a>

#### V1-41 · [00:32:49–00:33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1969s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 32:47–33:01）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：批次取樣只記一顆 IMU（IMU1）就好；同時記多顆會大幅提高日誌掉資料與 CPU 過載的風險。
- **適用條件**：作者沒有限定板子或機型，是一般建議（他的示範機是 Matek H7A3）。
- **影片中的 Copter 參數**：`INS_LOG_BAT_MASK`
- **對 QuadPlane 可移植**：官方 QuadPlane Tuning Process 也要求 `INS_LOG_BAT_MASK`＝1，並在無操縱的情況下懸停約 2 分鐘，取得設定陷波所需的 FFT 資料（官方文件原文：[QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)，wiki commit `00305d7f49`；是官方給的做法與時長，不是本專案的建議值；套用前要確認目標韌體版本與機體）。
- **不應直接移植**：板子 CPU（F4 的 CubeBlack 比 H7 弱）與 SD 卡速度不同，能承受多少要實測。
- **4+1 轉譯（方法層次）**：4+1 照官方只記主 IMU，並做足夠長的無操縱懸停；Hero 的 CubeBlack（F4）負載用 PM.Load、PM.NLon 確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_MASK` | 存在 | 無 @Units | 預設 0〔韌體預設〕；位元 0 IMU1、1 IMU2、2 IMU3；需重開機。官方 Step 9：設 1、無操縱懸停 2 分鐘〔官方原文〕。〔單位：`data/S1.json`／`data/S3.json` 未列 @Units〕 |

  〔官方原文〕＝官方文件原文（[QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)，wiki commit `00305d7f49`）；是官方給的做法，不是本專案的建議值；套用前要確認目標韌體版本與機體。〔韌體預設〕＝874611a 原始碼的預設值，是韌體預設，不是建議值。

- **官方交叉驗證**：一致（consistent）。與官方 Step 9 一致（`INS_LOG_BAT_MASK` 設 1、無操縱懸停 2 分鐘〔官方原文〕）；作者「多顆會掉日誌、CPU 過載」的理由官方沒寫。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：`INS_LOG_BAT_MASK` 設 1，無操縱懸停 2 分鐘取得 FFT 資料
  - [Plane 全參數表（latest） #ins-log-bat-mask](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-mask)：要記批次資料的 IMU 位元遮罩，下次開機生效
- **驗證方式**：取樣期間 DSF.Dp＝0、PM.Load 與 PM.NLon 沒有明顯升高；ISBH.instance 只出現第一顆 IMU（以及開後濾波時的偏移實例）。
- **ASR 註記**：參數名是整理者推定（作者只記 IMU1，對應值 1）；出處：影片 [00:32:49–00:33:04](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1969s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-42"></a>

#### V1-42 · [00:33:04–00:33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意與字幕 33:01–33:24 一致，補上作者的理由（後續調參需要那些資料）；依數字政策，「不應直接移植」拿掉本專案的 `LOG_BITMASK` 設定值與「本專案工程建議」字樣，改成由使用者經 change_proposal 決定。第一輪：通過。
- **作者原意（轉述）**：`LOG_BITMASK` 除了任務指令、光流、相機、raw IMU、影像穩定之外全部打開，因為後續調參需要那些資料。
- **適用條件**：ArduCopter 的 `LOG_BITMASK` 位元表；調參期間。
- **影片中的 Copter 參數**：`LOG_BITMASK`
- **對 QuadPlane 可移植**：調參時把姿態、控制調校、IMU、RC 輸入輸出、電池等紀錄位元開齊的做法可移植。
- **不應直接移植**：Plane 的位元表不同（ArduPlane/Parameters.cpp:631）：8 Mission Commands、12 Camera、19 Raw IMU、20 Fullrate Attitude、21 Video Stabilization、22 Fullrate Notch，而且沒有光流位元。預設 0xffff（ArduPlane/config.h:179；韌體預設，不是建議值），也就是位元 0–15。對應作者意圖的 Plane 位元是 20、22（全速率紀錄，日誌量會大增）；作者關掉的項目對應 Plane 的 8、12、19、21。要不要開、日誌頻寬是否跟得上，由使用者經 change_proposal 決定。對應依據：作者在 Copter 位元表保留了 Fast Attitude（Copter 的 bit0 在主迴圈頻率記，ArduCopter/Copter.cpp:639）、Fast IMU（bit18）與 Fast harmonic notch（bit21）；Plane 的 bit0 只有 25 Hz，主迴圈頻率要 bit20（ArduPlane/Log.cpp:61-67），陷波全速是 bit22，Plane 沒有 Fast IMU 位元。官方參數表則說一般開 65535 的基本位元就好。
- **4+1 轉譯（方法層次）**：4+1 調參期間至少要有 RATE（不受 `LOG_BITMASK` 控制）、PIQx、QTUN、RCOU、BAT、VIBE；官方預設的基本位元已涵蓋大部分。要看 PID 的高頻行為時，才另開 Plane 的全速率姿態與陷波位元，並同時評估日誌頻寬（DSF.Dp）與 `LOG_FILE_BUFSIZE`。HIL 板內嵌的 `LOG_BITMASK` 只含基本位元。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | 無 @Units | Plane 預設 65535（bit0–15），不含 19 Raw IMU、20 Fullrate Attitude、22 Fullrate Notch；RATE、QTUN、PSCx 等不受它控制（`data/S3.json`）。官方參數表：一般開 65535 的基本位元就好。〔單位：`data/S3.json` 未列 @Units〕 |
  | `LOG_FILE_BUFSIZE` | 存在 | KiB | 範圍 4–200 KiB，預設依板子記憶體等級；開全速率位元時考慮加大，掉資料看 DSF.Dp（`data/S3.json`）。〔單位：`data/S3.json`〕 |
  | `LOG_DISARMED` | 存在 | 無 @Units | 0 停用、1 啟用、2 USB 連線時停用、3 從未解鎖就丟棄（`data/S3.json`）。〔單位：`data/S3.json` 未列 @Units〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數表說一般開 65535 的基本位元就好；作者要的是基本位元之外再加全速率紀錄。不算衝突（一個是一般建議、一個是調參期間加開），但 Plane 位元表與 Copter 不同，位元號不能照抄。
  - [Plane 全參數表（latest） #log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask)：官方參數表：一般最好就是開 65535 的基本位元（Plane 的位元表與 Copter 不同）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)：手調完要用 RATE、PIQR、PIQP 找隱藏振盪
- **驗證方式**：Log 裡要能看到 RATE、PIQR／PIQP／PIQY、QTUN、RCOU、BAT、VIBE；DSF.Dp 應為 0。
- **ASR 註記**：`LOG_BITMASK` 是代理推定，作者是在 MP 畫面上逐項勾選。

<a id="v1-43"></a>

#### V1-43 · [00:33:04–00:33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 33:10–33:16；作者確實沒有解釋原因；起點和條目差 6 秒，在容許範圍內）。第一輪：已依核對意見修正。
- **作者原意（轉述）**：作者說 raw IMU 紀錄一定要關掉，否則 FFT 不能用；他沒有說明原因，也沒說是哪一種 FFT。
- **適用條件**：要用 batch sampler 做 FFT。
- **影片中的 Copter 參數**：`LOG_BITMASK`
- **對 QuadPlane 可移植**：874611a 原始碼只部分支持這個說法：`log_gyro_raw`（AP_InertialSensor_Backend.cpp:470-512）在 raw 紀錄成立時寫 GYR，只有 else 分支才把樣本送進批次取樣器，而且 else 分支在「感測器速率取樣」開啟時也不送（:503-508）。開了 `INS_LOG_BAT_OPT` bit0（作者用的值 5 就含 bit0）時，批次樣本改由 \_notify_new_gyro_sensor_rate_sample／\_notify_new_accel_sensor_rate_sample（同檔 712-740 行）餵入，這條路徑不檢查 raw 紀錄。所以只有在沒開感測器速率取樣時兩者才互斥；開了時 raw 紀錄的主要代價是日誌量（推論），待 SITL Log 驗證。Plane 的 raw IMU 是 `LOG_BITMASK` 第 19 位（ArduPlane/defines.h:118、system.cpp:13）。
- **不應直接移植**：作者沒提的是：GYR 高速紀錄本身也能拿來做 FFT（另一種方法），但日誌量會大很多；本專案若想走 GYR 路線要另外評估。
- **4+1 轉譯（方法層次）**：4+1 調參照官方用批次取樣做 FFT；raw IMU 位元另外開會大增日誌量，除非要做 GYR 分析，否則調參期間關閉。是否真的會讓批次取樣失效，取決於有沒有開感測器速率取樣，要用 SITL Log 驗證（看 ISBD 是否仍有資料）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | 無 @Units | Plane 預設 65535（bit0–15），不含 19 Raw IMU、20 Fullrate Attitude、22 Fullrate Notch；RATE、QTUN、PSCx 等不受它控制（`data/S3.json`）。官方參數表：一般開 65535 的基本位元就好。〔單位：`data/S3.json` 未列 @Units〕 |
  | `INS_RAW_LOG_OPT` | 存在 | 無 @Units | 位元 0 只記主陀螺、1 全部陀螺、2 濾後、3 濾前與濾後。寫 GYR 的樣本不再送進批次取樣器——但只在沒開感測器速率取樣時（AP_InertialSensor_Backend.cpp:470-512）。〔單位：`data/S1.json`／`data/S3.json` 未列 @Units〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有說明 raw IMU 紀錄與批次取樣的關係；874611a 原始碼只在沒開感測器速率取樣時支持兩者互斥。
  - [Plane 全參數表（latest） #ins-raw-log-opt](https://ardupilot.org/plane/docs/parameters.html#ins-raw-log-opt)：只列位元，沒有說明與批次取樣的關係
  - （官方 QuadPlane 調參頁沒有談 raw IMU 紀錄與 FFT 的關係）
- **驗證方式**：設定後 Log 裡應該出現 ISBH／ISBD，而不是大量的 GYR。如果沒有 ISBD，先檢查 `LOG_BITMASK` 第 19 位與 `INS_RAW_LOG_OPT`。
- **ASR 註記**：出處：影片 [00:33:04–00:33:18](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1984s)；2026-10-26 第二輪已對原始 ASR 字幕核對（字幕 33:10–33:16）。兩者互斥的原因由整理者查 874611a 原始碼補上，不是作者說的。

<a id="v1-44"></a>

#### V1-44 · [00:33:18–00:33:54](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1998s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 33:24–33:53；起點和條目差 6 秒，在容許範圍內）。這是日誌位元設定，不是濾波數值。第一輪：通過。
- **作者原意（轉述）**：在 Full Parameter List 把 `INS_LOG_BAT_OPT` 勾選「感測器速率取樣」與「濾波前後都記」（合起來是值 5），再寫入飛控。
- **適用條件**：準備做濾波前後頻譜對照。
- **影片中的 Copter 參數**：`INS_LOG_BAT_OPT`
- **對 QuadPlane 可移植**：874611a 的位元定義相同：bit0 用感測器原始速率取樣、bit1 只記濾波後、bit2 濾波前後都記（BatchSampler.cpp:25-30），所以 5＝bit0＋bit2。用濾波前後對照來評估陷波效果是後續影片的內容。
- **不應直接移植**：濾波前後都記，批次資料量會加倍（推論），F4 板要確認負載。
- **4+1 轉譯（方法層次）**：濾前與濾後頻譜對照是評估陷波效果的方法，可用在 4+1。實機要確認板上 IMU 支援感測器速率取樣（bit0 才有效），並在 F4 的 CubeBlack 上確認負載。HIL 的 IMU 是模擬的，頻譜只反映模擬雜訊模型。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_OPT` | 存在 | 無 @Units | 位元 0 感測器速率、1 只記濾後、2 濾前與濾後（BatchSampler.cpp:25-30）。bit0 需該 IMU 支援感測器速率取樣才有效。〔單位：`data/S1.json`／`data/S3.json` 未列 @Units〕 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。參數表的位元定義與作者一致；官方調參頁只要求 `INS_LOG_BAT_MASK` 設 1，沒有指定 OPT。
  - [Plane 全參數表（latest） #ins-log-bat-opt](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-opt)：bit0 感測器速率取樣、bit1 只記濾後、bit2 濾前與濾後都記
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：只要求 `INS_LOG_BAT_MASK`＝1，沒有指定 OPT（Notch Filtering 頁本次未讀）
- **驗證方式**：ISBH 裡應該出現兩組 instance：實際的 IMU 編號，以及「編號＋gyro 數量」的後濾波實例（AP_InertialSensor_Logging.cpp:106-111）。ISBH.smp_rate 應等於感測器速率（例如 2000）。
- **ASR 註記**：ASR 片段「ins log bat (opt)」已修正為參數名；出處：影片 [00:33:18–00:33:54](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=1998s)（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v1-45"></a>

#### V1-45 · [00:33:54–00:34:13](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意與字幕 33:53–34:15 一致（補上「萬一異常不會撞到東西」的理由）；依數字政策，「不應直接移植」與候選表的官方數值補上統一標示。第一輪：通過。
- **作者原意（轉述）**：第一次懸停用 Stabilize，在空曠場地做（萬一異常不會撞到東西）：解鎖、起飛、懸停幾秒、降落，再看日誌、正式開始調參。
- **適用條件**：已完成上述所有設定的 8 吋機。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先短暫懸停取得日誌，再開始調參」的流程可移植，QuadPlane 用 QSTABILIZE。
- **不應直接移植**：官方 QuadPlane Tuning Process 的首飛步驟更保守：解鎖後立刻上鎖，確認上鎖程序可用；慢慢推油門觀察有無振盪，一離地就輕輕放回地面；之後再起飛到約 1 m，給約 5° 的小幅 roll／pitch 輸入，一看到振盪就立即降落。官方 Step 4 也給了首飛時 `Q_A_THR_MIX_MAN`＝0.1、`Q_M_THST_HOVER`＝0.25（或低於預期的懸停油門）的起點。陷波用的 FFT 資料，官方要求無操縱懸停約 2 分鐘，作者說的「幾秒」不夠。以上數字都是官方文件原文（[QuadPlane Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) Step 4／5／9，wiki commit `00305d7f49`）；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體。本專案的順序是 SITL 先、HIL 逐項同意；HIL 永遠正常解鎖，不 force arm。
- **4+1 轉譯（方法層次）**：衝突說明（不混用）：作者（ArduCopter、8 吋、已用 MP 工具設好起始值）首飛是 Stabilize 起飛、懸停幾秒、降落、看日誌；官方 QuadPlane（未調參機）首飛是先驗證上鎖程序、離地即放回、再做低高度小輸入，有振盪就降落並把 rate 增益減半；陷波資料另要長時間無操縱懸停。對 4+1 一律照官方程序；陷波資料等 QHOVER 穩定後另做一趟長懸停。本專案順序是 SITL 先、HIL 逐項當次同意，HIL 永遠正常解鎖。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_THR_MIX_MAN` | 存在 | 無 @Units | 預設 0.1〔韌體預設〕（AC_AttitudeControl.h:38；參數定義 AC_AttitudeControl_Multi.cpp:321-326）、範圍 0.1–0.9（程式允許到 4）。官方 Step 4 給的首飛起點 0.1〔官方原文〕。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units | 預設 0.35、HIL 內嵌 0.34〔韌體預設〕（AP_MotorsMulticopter.cpp:136-141；build/CubeBlack/processed_defaults.parm:103）；範圍 0.125–0.6875。官方 Step 2／4 給的首飛起點：0.25 或低於預期懸停推力；Step 7 給學到的值的正常範圍約 0.3–0.6〔官方原文〕。〔單位：`data/S1.json` 未列 @Units〕 |
  | `Q_M_HOVER_LEARN` | 存在 | 無 @Units | 0 停用、1 學習、2 學習並存檔；預設 2〔韌體預設〕（AP_MotorsMulticopter.cpp:143-150）；QuadPlane 只在懸停、低速、小角度、空速很低等條件全成立時學（quadplane.cpp:1918-1960）。官方 Step 7 要設 2〔官方原文〕。〔單位：`data/S1.json` 未列 @Units〕 |

  〔官方原文〕＝官方文件原文（[QuadPlane Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) 對應 Step，wiki commit `00305d7f49`）；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體。〔韌體預設〕＝874611a 原始碼的預設值（附檔名:行號），是韌體預設，不是建議值。

- **官方交叉驗證**：衝突（conflict）。衝突：官方首飛程序（先驗證上鎖、離地即放回、低高度小輸入、振盪即降落並減半增益）與陷波資料要求（無操縱懸停 2 分鐘）都比作者「懸停幾秒」嚴格。下列各點的數值都是官方文件原文（wiki commit `00305d7f49`）；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：首飛前：`Q_A_THR_MIX_MAN` 0.1、`Q_M_THST_HOVER` 0.25（或低於預期懸停油門）；重大改動後一律 QSTABILIZE
  - [QuadPlane Tuning Process #step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)：QSTABILIZE 解鎖 → 立即上鎖確認上鎖程序 → 再解鎖、慢推油門找振盪 → 一離地就輕輕放回 → 上鎖評估 → 再起飛約 1 m、給約 5° 小輸入 → 有振盪立即降落
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)：有振盪就把 roll／pitch 的 P、I、D 全部減半，重複到沒有振盪
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：陷波用資料要無操縱懸停 2 分鐘
- **驗證方式**：從 QTUN.ThO 與 QTUN.ThH 取得懸停油門；看 VIBE.VibeX／Y／Z 與 VIBE.Clip；看 ISBD 頻譜；看 RATE.RDes 對 RATE.R。
- **ASR 註記**：出處：影片 [00:33:54–00:34:13](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2034s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v1-46"></a>

#### V1-46 · [00:34:13–00:34:41](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2053s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 34:15–34:39）；作者原意補上作者說自己遇過（舊轉述的小遺漏）。第一輪：通過。
- **作者原意（轉述）**：首飛時若發現 pitch 方向和 Betaflight 習慣相反（作者說自己遇過），可以把 `RC2_REVERSED` 設成 1。
- **適用條件**：習慣 Betaflight 操控的飛手；ArduCopter。
- **影片中的 Copter 參數**：`RC2_REVERSED`
- **對 QuadPlane 可移植**：Plane 也有這個參數（RC_Channel 共用）。
- **不應直接移植**：Plane 的 RC2 是升降舵輸入，反轉會同時影響固定翼與 VTOL 的所有模式。應該先依 Plane 文件做 Radio Calibration、在 HUD 確認方向，而不是照 Betaflight 的習慣反轉。本專案 GUI 用 RC 覆寫送 ch2；874611a 原始碼中覆寫值與接收機值一樣先寫進 `radio_in`（RC_Channel.cpp:303-308），之後換算控制量時都套用 reversed（同檔 349、425、445、464 行等），所以 `RC2_REVERSED` 也會反轉覆寫的 ch2（原始碼推得，未在 SITL 實測）。HIL 板上不要改。
- **4+1 轉譯（方法層次）**：Plane 的 RC2 是升降舵／俯仰輸入，Q 模式與固定翼模式共用；方向要照 Plane 的遙控校正流程與 HUD 確認，不依其他飛控的操作習慣。本專案 GUI 送的 ch2 覆寫也會被 `RC2_REVERSED` 反轉（原始碼推得），HIL 板上不改。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `RC2_REVERSED` | 存在 | 無 @Units | 0/1（RC_Channel.cpp:94-99）。RC 覆寫值也會被反轉：覆寫先寫進 `radio_in`（RC_Channel.cpp:303-308），換算控制量時套用 reversed（349、425 行等）。〔`data/S1–S3.json` 未收錄；874611a 原始碼該參數沒有 @Units（列舉／位元遮罩）〕 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方調參頁沒有談 pitch 方向的操作習慣；參數表只描述反轉輸入，Step 4 要求正確校正遙控器。
  - [Plane 全參數表（latest） #rc2-reversed](https://ardupilot.org/plane/docs/parameters.html#rc2-reversed)：反轉該輸入通道
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)：第 5 點：正確校正遙控器（Radio Control Calibration 頁本次未讀）
- **驗證方式**：在 MP Radio Calibration 畫面與 HUD 上確認：在 QSTABILIZE 拉桿時 ATT.DesPitch 的正負號正確；並對照 RCIN.C2 與 ATT.DesPitch 的對應關係。
- **ASR 註記**：作者口述 `RC2_REVERSED`（影片 [00:34:13–00:34:41](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2053s)，2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="video-2"></a>

## 4. 影片 2｜Gyro Filters

- 標題：Part 2 - Gyro Filters: Complete ArduPilot Tuning Guide (ArduCopter)
- URL：<https://www.youtube.com/watch?v=qiA7bCsXBFg>　頻道：Chris Rosser　發布：2025-03-07　長度：51:48（3108 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 67 條；官方對照：一致 7、部分 37、衝突 1、未涵蓋 22
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內讀播放器自己載入的英文 ASR 字幕（kind=asr、v=qiA7bCsXBFg，1310 段，最後一段在 51:43（3103.6 s），涵蓋整支 51:48），對 67 條逐條比對：通過 45、已修正 22、剔除 0；沒有發現漏收的主題。字幕只在頁內讀，沒有存檔，核完已關閉分頁並刪除暫存的頁面變數。修正多半是時間戳偏差超過 15 秒（13 條改了時間戳），另有出處歸屬、作者原意裡的作者設定數值（依數字政策拿掉）、條件或門檻標示不完整。

### 影片摘要

Chris Rosser 的 ArduCopter 調參系列第 2 集，主題是陀螺濾波（約 51.8 分鐘，ASR 英文字幕）。內容依序是：記錄設定（`INS_LOG_BAT_*` 批次取樣、`LOG_BITMASK` 幾乎全開但 raw IMU 要關）；harmonic notch 的基本設定，以及用雙向 DShot 的 ESC 轉速當陷波來源（RPM1、`SERVO_BLH_*`、`SERVO_DSHOT_ESC`）；試飛、下載 log、檢查各馬達轉速；Dynamic FFT 的原理與設定；用 WebTools Filter Review 看頻譜與 spectrogram；gyro 低通與陷波的取捨（衰減與延遲）；RPM 陷波的諧波數、multi-source、FREQ 與 BW 的調法；FFT 用於機架共振、或在沒有轉速時處理馬達雜訊；不建議靜態與油門型陷波；最後小步推高 gyro 低通，銜接下一集的 rate PID。作者明說內容只適用約 8 吋槳以下的業餘多旋翼，本專案兩型機（22 吋、15 吋升力槳）都超出範圍，影片中的數值不直接套用。2026-10-26 第二輪對原始 ASR 字幕另確認了幾件事：RPM 陷波設定段（04:58–05:38）作者沒有提 `INS_HNTCH_REF`，REF 只在兩個 FFT 驅動段出現（理由是 FFT 輸出不需要縮放），所以「RPM 模式要設 REF」是原始碼與官方側的補充（[V2-09](#v2-09)）；「F7 最大 256、H7 512」是作者轉述 ArduPilot 的說法，他自己的經驗是 H7 用更大的視窗也可以（[V2-27](#v2-27)）；作者只舉了 FFT 視窗與解析度的例子，沒有說出「取樣率÷點數」的公式（[V2-26](#v2-26)）；作者對陷波更新率 200 Hz 的說法有保留（[V2-46](#v2-46)）；收資料那一趟是簡單懸停、或許加緩慢升降，用途是第一輪調參，和官方 Step 9 無桿量懸停的差異確實存在（[V2-28](#v2-28)；官方那一側這輪沒有重查）。機型（4+1）與實機韌體版本影片解決不了（影片是 ArduCopter，作者沒提韌體版本），仍待使用者確認。

### 未能取得／付費課程內容（照實寫，不補寫）

- 字幕只有 YouTube 自動產生的英文 ASR，沒有人工字幕；逐字字幕依著作權規則沒有存檔。第一輪只對照前一代理的繁中轉述筆記（約 10 秒粒度，筆記已不保留）。2026-10-26 第二輪改在內建瀏覽器頁內讀播放器自己載入的原始 ASR 字幕（1310 段，涵蓋整支影片），對 67 條逐條比對；字幕只在頁內讀，核完已關閉分頁並刪除暫存的頁面變數，仍然沒有存檔。ASR 有誤聽（例如 04:36 把 HMNCS 的數值聽成「equal to S」、MP 版本號聽成「1.3.8 to」、BlueJay 聽成「blue J」、13:10 一帶的 FFT 點數聽成「500 2 or 1,24」），條目已依上下文推定，並在各條「ASR 註記」標出。
- 影片畫面（Mission Planner 設定頁、Filter Review 的頻譜與 spectrogram、共振模態動畫）沒有看到，只有字幕轉述；圖上的實際曲線與數值無法核對。
- 作者提到的 Patreon 完整 PDF 指南與 AOS RC 付費課程（作者說大型與商用機的作法放在那裡）沒有取得。
- 官方 Notch Filtering 頁（common-imu-notch-filtering.html）、WebTools Filter Review 說明、QUICKTUNE 頁、Mission Planner log 下載頁，本工作流程都沒有抓取。官方對照狀態 只依 QuadPlane 調參概觀頁、調參流程頁、QuadPlane 參數頁、轉換頁與 Plane 全參數表判斷；判為 `not_covered` 的條目，有可能在 Notch Filtering 頁有涵蓋。
- 官方參數頁引用的是 latest 版，比 874611a 新（例如多了 `INS_HNTCH_ESCMSK`、`INS_HNTC4_*`）；參數存在與否、預設值與單位以 874611a 原始碼為準。
- 宣傳段：主體是免費教學。開頭 0:00–0:30 章節在推銷完整 PDF 指南，說明欄有 Patreon 與付費課程連結；作者也把大型或商用機的作法導向付費內容。

### 條目

數字標示（2026-10-26 起，本節一體適用）：候選參數表與各欄寫的 874611a「預設」「範圍」都是韌體預設（附檔名:行號），不是建議值；官方文件的數值與公式都是官方給的起點、公式或典型值，不是本專案的建議值，套用前要確認目標韌體版本與機體；作者設定的 PID／濾波／限制數值不記，只記做法與比例關係；作者用來判讀的門檻（例如 -50 dB）標「作者經驗門檻」，未經官方或本專案驗證，不可當通過判準。本知識庫不提出本專案建議值。單位欄的 `data/S1.json`／`data/S3.json` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v2-01"></a>

#### V2-01 · [00:00:26–00:01:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=26s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 00:29 起，原話近似「up to about an 8 in prop size」；大型／商用機導向付費課程也有講）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：本集只談 gyro 低通與 harmonic notch（作用、為何需要、怎麼設與調）；作者把適用範圍限定在約 8 吋槳以下的業餘多旋翼，大型或專業商用機請看他的付費課程。
- **適用條件**：作者自述：ArduCopter，約 8 吋槳以下的業餘機；較大或商用機請看其付費課程。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：整體流程可以當 QuadPlane 濾波工作的參考：設記錄 → 設轉速來源 → 陷波 → 最後才推高 gyro 低通 → 進 rate PID。`INS_*`／`FFT_*` 濾波函式庫是 Plane 與 Copter 共用的。
- **不應直接移植**：Pioneer（22 吋、12S）與 Hero（15 吋、6S）都超出作者聲明的範圍。影片裡的頻率、dB、比例等數值經驗都不能直接套用；大型機的作法作者放在付費內容，本知識庫沒有。
- **4+1 轉譯（方法層次）**：方法層次可以沿用「記錄 → 轉速來源 → 陷波 → 低通 → rate PID」，但要嵌進官方 QuadPlane 流程：Step 3 給初值，Step 5–7 先讓機體能在 QHOVER 穩定懸停，Step 9 才做陷波。4+1 要另外考慮：(1) INS 陷波與低通作用在同一份陀螺上，VTOL 與固定翼飛行都會受影響【推論】；(2) 升力槳大、轉速低，馬達基頻可能很靠近剛體頻段；(3) 轉成固定翼後升力馬達停轉，RPM 陷波會自動失效，前推馬達與氣動振動要另外看。先用 log 驗證懸停、轉換、巡航各段的 ISBH／ISBD 頻譜與 ESC 轉速；數值一律不從影片搬。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 QuadPlane 流程也把濾波放在 rate 手調之前：Step 3 首飛前依槳徑先給 `INS_GYRO_FILTER` 初值，Step 9 在 QHOVER 飛得沒有振盪之後設 harmonic notch，Step 10 開頭要求先確認 notch 已設好；概觀頁說 QuadPlane 常受振動影響，濾波先最佳化，D 項才調得到最好。不同處：官方在 notch 之前還有 Step 5–8（首飛、振盪時把 rate 增益減半直到不振盪、QHOVER 測試、偏航偏置），而且沒有「最後把 gyro 低通往上推」這一步。官方細部的 notch 作法在 Notch Filtering 頁，本工作流程沒有抓取。
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：每條移植前都要用真機 DataFlash 的 ISBH／ISBD 批次頻譜（Filter Review）與 ESC、FCN／FCNS 記錄重新確認。HIL（SimOnHW）與 SITL 的 gyro 是模擬值，只能驗證設定流程與記錄有沒有產生，不能驗證濾波數值。
- **ASR 註記**：出處：影片 [00:00:26–00:01:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=26s)；2026-10-26 第二輪已對原始 ASR 字幕核對（字幕 00:29 起）。

<a id="v2-02"></a>

#### V2-02 · [00:01:44–00:02:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=104s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:45 起講記錄設定、01:58 講 MP 頁面路徑、02:05 講點數）；另依數字政策把「不應直接移植」欄的 874611a 預設加註「韌體預設，不是建議值」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：批次取樣點數依 gyro 取樣率選：約 1 kHz 配 1024、約 2 kHz 配 2048；作者認為多數新板跑 2 kHz 快速取樣，不確定就取 2048；這組記錄設定可在 MP 的 SETUP → Optional Hardware → FFT Setup 頁設。
- **適用條件**：作者沒有說明板型，前提是「新板大多是 2 kHz fast sampling」。
- **影片中的 Copter 參數**：`INS_LOG_BAT_CNT`
- **對 QuadPlane 可移植**：依實際 gyro 取樣率挑批次點數的原則可以直接用：同一個 AP_InertialSensor 函式庫，參數同名。
- **不應直接移植**：「新板多為 2 kHz」不能當成事實，要讀 Pioneer（Cube Orange+，H7）與 Hero（CubeBlack，F4）實際的取樣率。874611a 預設 1024（韌體預設，不是建議值），會向下取整成 32 的倍數，並配置 3×CNT×2 bytes RAM（BatchSampler.cpp:15、49–66）；CubeBlack 記憶體較緊，加大前要看可用記憶體。此參數要重開機才生效，在 HIL 板上寫入受 CLAUDE#1／#4／#5／#14 約束。
- **4+1 轉譯（方法層次）**：先讀回 Pioneer、Hero 實際的 `INS_GYRO_RATE`、`INS_FAST_SAMPLE` 與 log 的 ISBH.smp_rate，再依作者的對應關係選點數，不要假設板子是 2 kHz。大槳基頻低，批次點數決定 Filter Review 的頻率解析度，低頻峰需要足夠解析度才分得開【代理推論】；Hero（F4）加大點數前先看 PM.Mem。HIL／SITL 的批次取樣率來自模擬 IMU，只能拿來確認流程。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_CNT` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 1024；@Increment 32，會向下取整成 32 的倍數；RebootRequired；配置 3×CNT×2 bytes（BatchSampler.cpp:9-15、59-63）。 |
  | `INS_GYRO_RATE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設依 `MPU_FIFO_FASTSAMPLE_DEFAULT`：H7／F7＝1（2 kHz），其他＝0（1 kHz），所以 Cube Orange+ 預設 2 kHz、CubeBlack（F427）預設 1 kHz；RebootRequired（AP_InertialSensor.cpp:592-598、85-89）。HIL／SITL 用模擬 IMU，實際效果未確認。 |
  | `INS_FAST_SAMPLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設取 hwdef 的 `HAL_DEFAULT_INS_FAST_SAMPLE`：CubeBlack＝5、CubeOrangePlus-SimOnHardWare＝7（AP_InertialSensor.cpp:546-551）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數說明只寫點數會向下取整成 32 的倍數、重開機生效，沒有「依取樣率選 1024／2048」的規則；QuadPlane Step 9 只要求 `INS_LOG_BAT_MASK`=1，沒提 CNT。`INS_GYRO_RATE` 說明寫陀螺速率至少要是最高濾波頻率的兩倍。另外，官方 `INS_HNTCH_FREQ` 說明把後端陀螺速率寫成「通常 1 kHz」，和作者「新板多半 2 kHz」不同；874611a 的預設是 H7／F7 為 2 kHz、其他（含 CubeBlack 的 F4）為 1 kHz。
  - [Plane 全參數表（latest） #ins-log-bat-cnt](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-cnt)
  - [Plane 全參數表（latest） #ins-gyro-rate](https://ardupilot.org/plane/docs/parameters.html#ins-gyro-rate)
  - [Plane 全參數表（latest） #ins-hntch-freq](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-freq)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：看 ISBH.smp_rate（實際批次取樣率）與 ISBH.smp_cnt；用開機訊息「INS: alloc … bytes for ISB (free=…)」與 PM.Mem 確認記憶體；讀回 `INS_GYRO_RATE`、`INS_FAST_SAMPLE` 對照。注意：「INS: alloc … for ISB」是 `MAV_SEVERITY_DEBUG` 等級（BatchSampler.cpp:64），GCS 不一定顯示，記憶體要另看 PM.Mem。
- **ASR 註記**：出處：影片 [00:01:44–00:02:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=104s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者口說的是 MP FFT Setup 頁的欄位（近似「fft sample count per batch」），對應到 `INS_LOG_BAT_CNT` 是整理者推定；MP 頁面路徑在字幕 01:58。

<a id="v2-03"></a>

#### V2-03 · [00:02:25–00:02:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=145s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 01:44–02:39 → 02:25–02:46（「只記一顆 IMU」在字幕 02:25 才出現，近似「best to only log one IMU」，原起點差 41 秒，超過 15 秒容許範圍）；理由（SD 卡／CPU、記錄斷點）與只勾 IMU1 都和字幕相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：做高速批次記錄時只對一顆 IMU 取樣，避免 SD 卡或 CPU 過載造成記錄斷點；調濾波只需要一顆 IMU 的資料。
- **適用條件**：做高速（sensor-rate）批次記錄時；板型作者沒有說明。
- **影片中的 Copter 參數**：`INS_LOG_BAT_MASK`
- **對 QuadPlane 可移植**：限制同時做批次記錄的 IMU 數量、避免記錄斷點，這個作法可以移植。
- **不應直接移植**：該選的是飛控實際使用的主 IMU。Cube 有多顆 IMU，隔振與安裝位置各不相同，IMU1 是不是主 IMU 要讀回確認；原始碼預設值依板子定義（`DEFAULT_IMU_LOG_BAT_MASK`）。
- **4+1 轉譯（方法層次）**：直接沿用「只對一顆 IMU 做批次」，但要確認那顆是主 IMU：874611a 的陷波預設只在主 IMU 上跑（AP_InertialSensor_Backend.cpp:231-243），對非主 IMU 取樣，看不到真正進控制器的濾後資料。QuadPlane 懸停時間長、log 大，Hero 的 CubeBlack 餘裕更小，加開其他記錄後要看 DSF.Dp。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_MASK` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0（`DEFAULT_IMU_LOG_BAT_MASK`，AP_InertialSensor_config.h:44），即不做批次記錄；RebootRequired（BatchSampler.cpp:17-23）。 |

- **官方交叉驗證**：一致（consistent）。官方 QuadPlane Step 9 要求為 notch 收資料時 `INS_LOG_BAT_MASK` 設 1（只記第一顆 IMU），和作者一致。官方沒有寫理由；「避免 SD 卡或 CPU 過載造成斷點」是作者自己的說明。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [Plane 全參數表（latest） #ins-log-bat-mask](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-mask)
- **驗證方式**：DSF.Dp（被拒寫入次數）應為 0 或極少；PM.NLon、PM.MaxT 不明顯上升；ISBH.instance 只出現預期的 IMU；Filter Review 時間軸沒有空白段。`INS_LOG_BAT_OPT` 開 bit2 時，濾波後那份批次的 ISBH.instance＝IMU 編號＋gyro 數量（AP_InertialSensor_Logging.cpp:104-111），檢查 instance 時要把這個偏移算進去。
- **ASR 註記**：出處：影片 [00:02:25–00:02:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=145s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者口說的是 MP FFT Setup 頁的欄位（近似「sensor bit mask」），對應到 `INS_LOG_BAT_MASK` 是整理者推定。

<a id="v2-04"></a>

#### V2-04 · [00:02:39–00:03:35](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 02:47 起，原話近似「I would enable everything here」；列出的例外與 raw IMU 的強調都相符）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：調參期間 `LOG_BITMASK` 幾乎全開，因為後面幾集都會用到；只有任務指令、光流、相機、raw IMU、影像穩定可以不開，其中 raw IMU 作者強調一定要關。
- **適用條件**：為後續調參集數預備的記錄設定；位元定義是 Copter 的。
- **影片中的 Copter 參數**：`LOG_BITMASK`
- **對 QuadPlane 可移植**：調參期間「寧可多記」的原則可以移植。
- **不應直接移植**：Plane 的 `LOG_BITMASK` 位元表和 Copter 不同（例如 Plane 的 raw IMU 在 bit19，ArduPlane/defines.h:118），不能照抄 Copter 的數值，要依 874611a Plane 的位元說明逐位勾選。
- **4+1 轉譯（方法層次）**：依 874611a Plane 的位元表逐位設，不抄 Copter 的數值。QuadPlane 調參要確保有：RATE、PIQR／PIQP／PIQY（Plane 沒有獨立的 PID 位元，跟 Fast／Medium／Fullrate Attitude 位元走）、QTUN、固定翼段的 CTUN、VIBE、ESC、FCN／FCNS（要全速記錄得開 bit22 Fullrate Notch）。開越多越要看 DSF.Dp 與 PM。HIL 內嵌值 65535 不含 bit19／20／22。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | 無 @Units（`data/S3.json` units 為空） | Plane 預設 65535（只含 bit0–15）；raw IMU＝bit19、Fullrate Attitude＝bit20、Fullrate Notch＝bit22（ArduPlane/defines.h:102-121、config.h:179）。Plane 沒有獨立的 PID 位元，PIQx 跟姿態位元走（`data/S3.md`）。HIL 內嵌值也是 65535，不含 bit19／20／22。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `LOG_BITMASK` 說明建議一般設 65535 開啟所有基本記錄類型。65535 只涵蓋 bit0–15，不含 Plane 的 raw IMU（bit19），所以和作者「raw IMU 要關」不衝突；差別是作者會關掉任務指令、相機等，65535 會開。QuadPlane Step 10 要求用 RATE、PIQR、PIQP 找看不出來的振盪，這些需要姿態類位元。
  - [Plane 全參數表（latest） #log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：下載的 log 要有 RATE、PIQR／PIQP／PIQY、QTUN、VIBE、ESC、RPM、FCN／FCNS、ISBH／ISBD；同時看 DSF.Dp，確認記錄量增加後沒有丟資料。
- **ASR 註記**：出處：影片 [00:02:39–00:03:35](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=159s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-05"></a>

#### V2-05 · [00:03:05–00:03:14](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=185s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:39–03:35 → 03:05–03:14（原話在字幕 03:05，近似「fft sampling won't work」，原起點差 26 秒）。作者說的是「FFT sampling」，條目寫成「批次取樣」是依 MP 頁面的合理解讀；作者沒有提韌體版本，「適用條件」與「不應直接移植」欄的 874611a 程式分支分析是代理補的，不是作者的話。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者說 raw IMU 記錄開著時 FFT 取樣不會運作，所以調濾波時一定要關掉 raw IMU 記錄。
- **適用條件**：作者沒有說明韌體版本。【代理核對 874611a】原始碼大致支持作者的說法：AP_InertialSensor_Backend::`log_gyro_raw`／`log_accel_raw`（AP_InertialSensor_Backend.cpp:485–510、750–758）在 raw IMU 記錄成立時（`LOG_BITMASK` 的 raw 位元，或 `INS_RAW_LOG_OPT` 的 all-gyros／primary-gyro 選項）只寫 GYR／ACC，不再把樣本交給批次取樣器。只有走 sensor-rate 路徑的驅動（\_notify_new_\*\_sensor_rate_sample，同檔 712–740；Invensense v1/v2 等有呼叫）不受影響。Cube Orange+ 的 ICM-42688／45686 用 Invensensev3 驅動，這個驅動沒有走 sensor-rate 路徑，推定在 Pioneer 上只要 raw IMU 開著，gyro 和 accel 的批次取樣都不會有資料。
- **影片中的 Copter 參數**：`LOG_BITMASK`
- **對 QuadPlane 可移植**：不要同時開 raw IMU 與批次取樣這兩種高速 IMU 記錄，以免互相干擾或負載過重，這個作法可以參考。
- **不應直接移植**：（依核對結論改寫，取代前一版「沒有看到互斥程式碼」的錯誤結論）874611a 上這不是頻寬或負載問題，而是程式分支互斥：raw IMU 記錄成立（`LOG_BITMASK` bit19，或 `INS_RAW_LOG_OPT` bit0／bit1）時，`log_gyro_raw`／`log_accel_raw` 只寫 GYR／ACC，不呼叫 batchsampler.sample（AP_InertialSensor_Backend.cpp:480-510、750-758）。例外：驅動有開 sensor-rate 取樣旗標（Invensense v1 在 fast sampling 時、Invensensev2；AP_InertialSensor_Invensense.cpp:921-922、AP_InertialSensor_Invensensev2.cpp:637-638），且 `INS_LOG_BAT_OPT` bit0 有設時，批次改走 \_notify_new_\*\_sensor_rate_sample（Backend.cpp:712-740），不受 raw 記錄影響（BatchSampler.cpp:95-115）。Pioneer 的 Invensensev3 推定受影響；Hero（CubeBlack）各顆 IMU 走哪條路徑【待驗證】。HIL／SITL 的模擬 IMU 後端只呼叫 \_notify_new_gyro_sensor_rate_sample、沒有設 sensor-rate 旗標（AP_InertialSensor_SITL.cpp:295、485），推定和 Invensensev3 走同一分支【代理依原始碼推論】。其他韌體版本的實作沒有查。
- **4+1 轉譯（方法層次）**：QuadPlane 調濾波期間，`LOG_BITMASK` bit19 與 `INS_RAW_LOG_OPT` bit0／bit1 都保持關閉，批次頻譜只靠 `INS_LOG_BAT_*`。需要 raw GYR 做別的分析時另飛一趟，不和批次記錄放在同一趟。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | 無 @Units（`data/S3.json` units 為空） | Plane 預設 65535（只含 bit0–15）；raw IMU＝bit19、Fullrate Attitude＝bit20、Fullrate Notch＝bit22（ArduPlane/defines.h:102-121、config.h:179）。Plane 沒有獨立的 PID 位元，PIQx 跟姿態位元走（`data/S3.md`）。HIL 內嵌值也是 65535，不含 bit19／20／22。 |
  | `INS_RAW_LOG_OPT` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；bit0 只記主陀螺、bit1 全部陀螺、bit2 濾後、bit3 濾前與濾後（AP_InertialSensor.cpp:692-697）。bit0／bit1 成立時寫 GYR，該樣本不再送進批次取樣器（AP_InertialSensor_Backend.cpp:480-510）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁與參數說明都沒有提到 raw IMU 記錄會讓批次取樣停止。874611a 原始碼支持作者：raw 記錄成立時樣本只寫 GYR／ACC、不進批次取樣器（AP_InertialSensor_Backend.cpp:480-510、750-758）。
  - [Plane 全參數表（latest） #ins-raw-log-opt](https://ardupilot.org/plane/docs/parameters.html#ins-raw-log-opt)
  - [Plane 全參數表（latest） #log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask)
- **驗證方式**：在 SITL 分別開、關 Plane `LOG_BITMASK` bit19（`IMU_RAW`）以及 `INS_RAW_LOG_OPT` bit0／bit1，比較 ISBH／ISBD 是否仍產生，以及 GYR 訊息量、DSF.Dp、PM.NLon（SITL 模擬 IMU 推定和 Pioneer 走同一分支，見 「不應直接移植」欄）。Hero 要用真機 log 另外確認。
- **ASR 註記**：出處：影片 [00:03:05–00:03:14](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=185s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者的原話是 FFT sampling 不會運作，條目寫「批次取樣」是依 MP FFT Setup 頁的解讀；作者沒有提韌體版本。874611a 的程式分支分析是代理補的，不是作者的話。

<a id="v2-06"></a>

#### V2-06 · [00:03:35–00:04:01](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=215s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 03:39 起，近似「sensor rate logging」「pre and post filter」「value of five」）；這是記錄選項，不是濾波調校值。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`INS_LOG_BAT_OPT` 要同時勾 sensor-rate logging 與濾前濾後都取樣兩項（合計 5）。
- **適用條件**：作者沒有說明版本；搭配 V2-02 的批次設定使用。
- **影片中的 Copter 參數**：`INS_LOG_BAT_OPT`
- **對 QuadPlane 可移植**：可以直接沿用。874611a BatchSampler.cpp:28 定義 bit0＝Sensor-Rate Logging、bit2＝Sample pre- and post-filter，1＋4＝5，和作者一致。
- **不應直接移植**：數值本身與機型無關；但濾波前後都記錄會讓批次資料量變大，CubeBlack 的 SD 卡與 CPU 餘裕要另外看。
- **4+1 轉譯（方法層次）**：數值可以直接沿用；要有濾前、濾後兩份，才能判斷陷波效果。注意 874611a 的 bit0 只在驅動開了 sensor-rate 取樣旗標時生效（BatchSampler.cpp:95-115）；Pioneer 的 Invensensev3 與 HIL／SITL 的模擬 IMU 推定不走 sensor-rate，批次取樣率就是後端速率【代理依原始碼推論】，以 ISBH.smp_rate 讀回確認。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_LOG_BAT_OPT` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；bit0 Sensor-Rate、bit1 濾後、bit2 濾前與濾後（BatchSampler.cpp:25-30）。bit0 只在驅動有開 sensor-rate 取樣旗標時生效（BatchSampler.cpp:95-115）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數說明的位元定義（bit0 Sensor-Rate、bit2 濾前與濾後）和作者的 5 一致；但 QuadPlane Step 9 只要求 `INS_LOG_BAT_MASK`=1，沒有提 OPT。
  - [Plane 全參數表（latest） #ins-log-bat-opt](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-opt)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：讀回 `INS_LOG_BAT_OPT`=5；log 中同一顆 IMU 要有濾波前、濾波後兩種 ISBH 批次，Filter Review 要能畫出 pre／post 兩組曲線。濾波後那份批次的 ISBH.instance＝IMU 編號＋gyro 數量（AP_InertialSensor_Logging.cpp:104-111）。
- **ASR 註記**：出處：影片 [00:03:35–00:04:01](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=215s)；2026-10-26 第二輪已對原始 ASR 字幕核對。`INS_LOG_BAT_OPT` 是作者在全參數表直接念出的參數名。

<a id="v2-07"></a>

#### V2-07 · [00:04:01–00:04:29](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=241s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 04:04 起，原話近似「write that parameter and then refresh」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：先把 `INS_HNTCH_ENABLE` 設為啟用，寫入後重新整理參數表，其他 harmonic notch 子參數才會出現。
- **適用條件**：作者沒有說明版本。
- **影片中的 Copter 參數**：`INS_HNTCH_ENABLE`
- **對 QuadPlane 可移植**：可以移植。874611a 的 ENABLE 帶 `AP_PARAM_FLAG_ENABLE`（HarmonicNotchFilter.cpp:66）。A8 清單是在 ENABLE=0 時讀回的，所以只看得到 `INS_HNTCH_ENABLE`、`INS_HNTC2_ENABLE`、`INS_HNTC3_ENABLE`，FREQ／BW／ATT／HMNCS／REF／MODE／OPTS／`FM_RAT` 都被隱藏。874611a 另外還有第三組 `INS_HNTC3_*`。
- **不應直接移植**：在 HIL 板寫參數必須照 CLAUDE#1（開埠當次同意）、#4（先全表備份）、#14（讀回）。HMNCS、REF、OPTS 標 RebootRequired，Hero 重開機要先取得同意（CLAUDE#5）。HIL 板的 IMU 是模擬值，在 HIL 上調陷波沒有物理意義，也違背 CLAUDE#15 不用模擬專用設定壓振盪的精神。
- **4+1 轉譯（方法層次）**：作法相同。874611a 的濾波器在 init 時配置，啟用後推定要重開機才真正生效（`data/S1.md` 的推論）。QuadPlane 有三組可用（HNTCH／HNTC2／HNTC3），先只開第一組。HIL 板寫入照 CLAUDE#1／#4／#5／#14；HIL 的 IMU 是模擬值，陷波數值只能在真機上定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTC2_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第二組陷波；欄位與預設和 `INS_HNTCH_*` 相同（同一張參數表，HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTC3_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第三組陷波（`HAL_INS_NUM_HARMONIC_NOTCH_FILTERS`＝3，AP_InertialSensor_config.h:64-71）。官方最新參數頁另有 `INS_HNTC4_*`，874611a（C8／O1／A8）沒有。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。QuadPlane Step 9 只要求依 Notch Filtering 頁設 harmonic notch（該頁本工作流程沒有抓取）。「啟用後要重抓參數表」的機制，官方 QuadPlane 參數頁對 `Q_ENABLE` 有同樣的說法（設 1 後重新整理參數表），對 `INS_HNTCH_ENABLE` 沒有明寫。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)
  - [Plane 全參數表（latest） #ins-hntch-enable](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-enable)
- **驗證方式**：寫入後用 `PARAM_REQUEST_LIST` 重抓全表，確認 `INS_HNTCH_FREQ` 等子參數出現；重開後 log 出現 FCN／FCNS。
- **ASR 註記**：出處：影片 [00:04:01–00:04:29](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=241s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-08"></a>

#### V2-08 · [00:04:29–00:04:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=269s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 04:36 起相符（近似「good starting point」），但 ASR 沒有聽出作者的設定數值；「開前三個諧波」是依作者緊接著說的「enable three harmonic notches」記的；原 ASR 註記寫「無」，已補上這點。依數字政策只記做法（開前三個諧波：基頻＋2×＋3×），作者的設定值不記（2026-10-26 依審查意見拿掉先前寫的 bitmask 數值）。時間戳差 7 秒，在容許範圍內。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：HMNCS 先開基頻、2 倍、3 倍三個諧波陷波，作者認為這是二葉或三葉槳的好起點，之後再依 log 調整陷波個數。
- **適用條件**：作者的業餘小機，二葉或三葉槳。
- **影片中的 Copter 參數**：`INS_HNTCH_HMNCS`
- **對 QuadPlane 可移植**：「先涵蓋前幾個倍頻，再用濾波後頻譜決定增減」的方法可以移植。874611a 原始碼預設 HMNCS=3（基頻＋2 倍，HarmonicNotchFilter.cpp:113），改了要重開機。`INS_HNTCH_HMNCS` 在 A8 清單中被隱藏（見 V2-07）。
- **不應直接移植**：Pioneer、Hero 的升力槳與前推槳各幾葉還待確認。大槳低轉速時 3 倍、4 倍頻可能仍落在低頻，不會被 gyro 低通壓掉，所以不能假設開前三個諧波（基頻＋2×＋3×）就夠，也不能假設該刪。位元定義見 874611a 的 `INS_HNTCH_HMNCS` @Bitmask（bit0＝1st harmonic〔基頻〕、bit1＝2nd、bit2＝3rd…，HarmonicNotchFilter.cpp:92-113）。
- **4+1 轉譯（方法層次）**：先用濾波前頻譜看升力槳 1×、2×、3×、4× 各倍頻的相對強度，再決定位元。升力槳與前推槳的葉數可能不同，前推的倍頻不在升力 RPM 陷波的追蹤範圍內。大槳低轉速時，高倍頻仍可能落在低通截止以下，要看濾波後頻譜決定。每多一個諧波就多一組濾波器：單一陷波物件的濾波器上限在 CubeBlack（F4）是 24、H7 是 54（AP_HAL_Boards.h:333-345），開 multi-source 或 double／triple 時更容易碰到。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 3（基頻＋2 倍）；RebootRequired（HarmonicNotchFilter.cpp:112-113）。開 multi-source 時預設改為 1（AP_InertialSensor.cpp:1057-1058，只改預設值）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有建議 HMNCS 的起始值。Step 9 只說多數機體的振動直接來自轉速的倍數，有些來自機架或飛控安裝座的共振；參數說明只有位元定義與重開機生效。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [Plane 全參數表（latest） #ins-hntch-hmncs](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-hmncs)
- **驗證方式**：看 Filter Review 濾波後頻譜在懸停基頻 1×、2×、3×、4× 處的殘留峰；FCN.NF（作用中的陷波數）要和預期一致。
- **ASR 註記**：出處：影片 [00:04:29–00:04:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=269s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ASR 沒有聽出 HMNCS 的設定數值（寫成「equal to S」）；「開前三個諧波（基頻＋2×＋3×）」是依作者緊接著說的 enable three harmonic notches 記的，作者設定值依數字政策不記。

<a id="v2-09"></a>

#### V2-09 · [00:04:58–00:05:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 05:07，原話近似「that's going to be the best」）。這一段（RPM 陷波設定，04:58–05:38）作者完全沒提 `INS_HNTCH_REF`，REF 只在後面兩個 FFT 驅動段出現（V2-56、V2-60）；「不應直接移植」欄的 REF 說明是原始碼與官方側的補充，不是作者的話。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：陷波中心頻率優先用 ESC 遙測回報的馬達轉速驅動，作者認為這是最好的方式；確定拿不到轉速遙測才改用 FFT 追蹤。
- **適用條件**：前提是 ESC 能回報轉速（後述的雙向 DShot）。
- **影片中的 Copter 參數**：`INS_HNTCH_MODE`
- **對 QuadPlane 可移植**：「有轉速資料就用轉速驅動陷波」可以移植。874611a 的 MODE 值：0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:127）；非 Heli 機型預設是 1（油門）。
- **不應直接移植**：(1) 874611a 中 `INS_HNTCH_REF`=0 會停用動態更新，陷波固定在 FREQ（AP_Vehicle.cpp:852–855；原始碼 REF 預設 0），所以用 MODE 3 時要設 REF=1。第二輪字幕確認作者在 RPM 陷波設定段（04:58–05:38）完全沒提 REF（REF 只在 V2-56、V2-60 的 FFT 驅動段出現），所以「用 MODE 3 時要設 REF」是原始碼與官方側的補充，不是作者的話；不能假設預設值就能用。(2) 非 multi-source 時，MODE 3 取所有回報轉速的 ESC 的平均（AP_Vehicle.cpp:890、AP_ESC_Telem.h:90）。4+1 若前推 ESC 也回報轉速，懸停時前推接近 0，會把平均拉低。【代理依原始碼推論，待驗證】(3) 專案原廠參數換算檔中 Pioneer 是 `Q_M_PWM_TYPE`=0（一般 PWM），推定目前沒有 ESC 轉速遙測，要先確認硬體。
- **4+1 轉譯（方法層次）**：有升力馬達的轉速遙測時，優先用轉速驅動陷波，REF 設 1。4+1 在 874611a 上要讓平均只含升力馬達，可行作法有三：只在升力馬達輸出開雙向 DShot（前推不回報轉速）；開 multi-source（每顆一組陷波）；或改用 MODE 2（RPM 感測器）配 `RPM1_TYPE` 5，`RPM1_ESC_MASK` 只勾升力馬達（RPM_ESC_Telem.cpp:27 只平均遮罩內的通道）【代理依原始碼推論，待驗證】。目前推定沒有轉速遙測（Pioneer 原廠 `Q_M_PWM_TYPE`=0），要先確認硬體。驗證看 FCNS.CF 對 ESC.RPM/60，以及 ESC.Instance 有哪些通道。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `Q_M_PWM_TYPE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0（Normal PWM）；4–7＝DShot150–1200；RebootRequired（AP_MotorsMulticopter.cpp:88-94）。專案原廠換算檔 Pioneer＝0。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |
  | `INS_HNTCH_REF` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 本步補充（和條目內容直接相關）。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0＝停用動態更新、陷波固定在 FREQ（AP_Vehicle.cpp:852-855）；RebootRequired（HarmonicNotchFilter.cpp:115-121）。 |
  | `INS_HNTCH_ESCMSK` | **不存在** | 不適用（874611a 沒有此參數；官方最新頁為 bitmask、無單位） | 本步補充（和條目內容直接相關）。只出現在官方最新參數頁（ESC 遙測模式要用哪些 ESC，0＝全部）；874611a 的 HarmonicNotchFilter.cpp 沒有這個參數，官方 V4.7.1、V4.6.3 參數頁也沒有。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數說明列出 ESC 遙測模式，並寫明用 RPM 或 ESC 遙測追蹤時 REF 要設 1；Step 9 說多數振動是轉速的倍數。官方沒有把 MODE 3 排成「最好」。官方最新參數頁有 `INS_HNTCH_ESCMSK`（ESC 遙測模式要用哪些 ESC），但 874611a 沒有這個參數，所以在 874611a 上無法用參數把前推 ESC 排除在平均之外。轉換頁說明 VTOL 模式下前推馬達會停（`Q_VFWD_GAIN` 不為 0 時例外），支持「前推 ESC 若回報轉速會拉低平均」的顧慮。
  - [Plane 全參數表（latest） #ins-hntch-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode)
  - [Plane 全參數表（latest） #ins-hntch-ref](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-ref)
  - [Plane 全參數表（latest） #ins-hntch-escmsk](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-escmsk)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Transitions #transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)
- **驗證方式**：FCNS.CF（multi-source 時看 FCN.CF1–CF4）要隨 ESC.RPM/60 變動，不能是固定值；讀回 `INS_HNTCH_REF`；看 ESC.Instance 有哪些通道有遙測。
- **ASR 註記**：出處：影片 [00:04:58–00:05:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=298s)；2026-10-26 第二輪已對原始 ASR 字幕核對。RPM 陷波設定段（04:58–05:38）作者沒有提 REF。

<a id="v2-10"></a>

#### V2-10 · [00:05:26–00:05:38](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=326s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 05:30，原話近似「just to begin with」、不需要 fancy options）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：harmonic notch 的進階選項一開始全部不開，之後再視需要啟用。
- **適用條件**：初始設定。
- **影片中的 Copter 參數**：`INS_HNTCH_OPTS`
- **對 QuadPlane 可移植**：從最簡單的設定開始、再逐項加選項的作法可以移植。874611a 的 OPTS 位元：0 double、1 multi-source、2 以 loop rate 更新、3 套用在所有 IMU、4 triple、5 RPM 來源失效時用最低頻率、6 quintuple（HarmonicNotchFilter.cpp:134），改了要重開機。
- **不應直接移植**：官方 OPTS 說明提到，double／triple notch 能以較低延遲在較寬頻帶提供較深衰減，適合較大的機體。大型 QuadPlane 可能需要評估這一項，作者沒有談。
- **4+1 轉譯（方法層次）**：先 0，再依濾波後頻譜決定。大型 QuadPlane 若單一陷波壓不住、或峰比較寬，可以評估 double／triple（每改一次要重開機）。Hero（F4）濾波器上限 24 個，multi-source×諧波數×複合數很快會到頂；Quintuple 在 874611a 推定等同 Triple。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0；RebootRequired；bit0 double、1 multi-source、2 loop rate 更新、3 所有 IMU、4 triple、5 RPM 失效用最低頻率、6 quintuple（HarmonicNotchFilter.cpp:131-136）。複合陷波數被夾成 MIN(n,3)，Quintuple 推定等同 Triple（:213）【推論】。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 OPTS 說明寫 double／triple notch 能以較低延遲、在較寬頻帶提供較深衰減，適合較大的機體；沒有「先設 0」的建議，也沒有反對。作者是小機觀點，官方這句是對大機的提示，兩者適用條件不同。
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
- **驗證方式**：FCN.NF 反映實際陷波數；比較開 double／triple 前後的濾波後頻譜，以及 RATE.RDes → RATE.R 的延遲。
- **ASR 註記**：出處：影片 [00:05:26–00:05:38](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=326s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-11"></a>

#### V2-11 · [00:05:38–00:06:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=338s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 05:40 起講轉速來源、06:04 講 TYPE、06:18 講 ESC mask，原話近似「tick on every motor」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：用雙向 DShot 當 RPM1 的轉速來源，`RPM1_ESC_MASK` 勾所有有雙向 DShot 轉速資料的馬達通道（四軸就是前四個）。
- **適用條件**：四軸，馬達接在輸出 1–4。
- **影片中的 Copter 參數**：`RPM1_TYPE`、`RPM1_ESC_MASK`
- **對 QuadPlane 可移植**：用 ESC 遙測當 RPM 來源的設定方式可以移植。874611a 的 `RPM1_TYPE` 5＝ESC Telemetry Motors Bitmask，`ESC_MASK` 是要取平均的通道遮罩（AP_RPM_Params.cpp:23、65–68）。
- **不應直接移植**：遮罩值 15 只對「馬達接在輸出 1–4」成立。專案原廠檔的升力馬達在 SERVO9–12（function 33–36），前推在 SERVO3（function 70），對應位元要重算（例如只取升力馬達是 bit8–11），是否含前推要依實際配線決定。另外依 874611a 原始碼，MODE 3 的陷波是直接讀 ESC 遙測，不經過 RPM1（AP_Vehicle.cpp:878–891），RPM1 主要用在轉速記錄等其他功能。【代理依原始碼】`RPM1_ESC_MASK` 在 A8 清單中因 `RPM1_TYPE`=0 被隱藏。
- **4+1 轉譯（方法層次）**：遮罩位元要對應實際的升力馬達輸出（原廠檔是 SERVO9–12，也就是 bit8–11），前推要不要納入依用途決定。MODE 3 陷波不經過 RPM1。RPM1 對 4+1 的用處：記錄升力馬達的平均轉速；或在 874611a 沒有 `INS_HNTCH_ESCMSK` 的情況下，改用 MODE 2 讓陷波只吃升力馬達的平均（見 V2-09）【代理依原始碼推論，待驗證】。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `RPM1_TYPE` | 存在 | 無 @Units（列舉；`data/S1.json` 未收錄，依原始碼 AP_RPM_Params.cpp:20-25） | 預設 0；`AP_PARAM_FLAG_ENABLE`；5＝ESC Telemetry Motors Bitmask，只平均 `RPM1_ESC_MASK` 內的通道（RPM_ESC_Telem.cpp:27）。 |
  | `RPM1_ESC_MASK` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（bitmask；`data/S1.json` 未收錄，依原始碼 AP_RPM_Params.cpp:65-70） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。要平均的 ESC 通道遮罩；A8 清單因 `RPM1_TYPE`=0 隱藏。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數說明定義 TYPE 5＝ESC Telemetry Motors Bitmask、`ESC_MASK` 選要平均的通道，和作者用法一致；QuadPlane 調參頁沒有提 RPM1。
  - [Plane 全參數表（latest） #rpm1-type](https://ardupilot.org/plane/docs/parameters.html#rpm1-type)
  - [Plane 全參數表（latest） #rpm1-esc-mask](https://ardupilot.org/plane/docs/parameters.html#rpm1-esc-mask)
- **驗證方式**：RPM.RPM（I=0）要和四顆升力馬達 ESC.RPM 的平均一致；RPM.H（健康旗標）為 1。
- **ASR 註記**：出處：影片 [00:05:38–00:06:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=338s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-12"></a>

#### V2-12 · [00:06:24–00:06:57](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=384s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 06:35；和條目起點差 11 秒，在容許範圍內）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`SERVO_BLH_BDMASK` 勾所有接馬達的輸出，讓這些輸出都啟用雙向 DShot。
- **適用條件**：四軸，ESC 支援雙向 DShot，馬達接在輸出 1–4。
- **影片中的 Copter 參數**：`SERVO_BLH_BDMASK`
- **對 QuadPlane 可移植**：「只在接 ESC 的輸出開雙向 DShot」的方法可以移植。官方說明 BDMASK 是讓支援雙向 DShot 的 ESC 回傳快速轉速給 harmonic notch 用的（AP_BLHeli.cpp:144–149）。
- **不應直接移植**：(1) 位元要對應實際輸出，專案升力馬達在 SERVO9–12。(2) Cube 的 MAIN（IOMCU）與 AUX 輸出對 DShot、雙向 DShot 的支援不同，要查板子文件與 hwdef。(3) QuadPlane 的 DShot 輸出協定由 `Q_M_PWM_TYPE` 設（4–7＝DShot150–1200，AP_MotorsMulticopter.cpp:91），專案 Pioneer 原廠為 0。(4) `SERVO_BLH_*` 不在 SITL A8 清單（可能 SITL 沒編 AP_BLHeli），要在 HIL 或真機全表確認名稱存在。【待驗證】(5) BDMASK 另需 hwdef 定義 `HAL_WITH_BIDIR_DSHOT` 或 `HAL_WITH_IO_MCU_BIDIR_DSHOT`（AP_BLHeli.cpp:142）；整組 `SERVO_BLH_*` 需 `HAL_SUPPORT_RCOUT_SERIAL`（SRV_Channels.cpp:184-188）。
- **4+1 轉譯（方法層次）**：只在升力馬達（以及確定要回報轉速的前推）輸出開雙向 DShot，位元依實際 SERVOn 對應；QuadPlane 的 DShot 協定由 `Q_M_PWM_TYPE` 設。`SERVO_DSHOT_RATE` 是 loop rate 的倍數：專案 `SCHED_LOOP_RATE` 若維持 200，設 1 或 2 會低於官方的 500 Hz 下限，0（固定 1 kHz）或更高倍數才符合【依官方說明推算】。BDMASK 有沒有編進 C8／O1 要讀全表確認。改 ESC 協定是硬體加參數的變更，照專案規則做。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_PWM_TYPE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0（Normal PWM）；4–7＝DShot150–1200；RebootRequired（AP_MotorsMulticopter.cpp:88-94）。專案原廠換算檔 Pioneer＝0。 |
  | `SERVO_DSHOT_RATE` | 存在 | 無 @Units（列舉；`data/S1.json` 未收錄，依原始碼 SRV_Channels.cpp:202-207） | 預設 0＝固定 1 kHz；1–4＝loop rate 的 1–4 倍；官方說明要求輸出率不得低於 500 Hz。 |
  | `SERVO_BLH_BDMASK` | 未確認（依板子編譯設定） | 無 @Units（bitmask；`data/S1.json` 未收錄，依原始碼 AP_BLHeli.cpp:142-149） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。是否存在依 hwdef 而定，C8／O1 未確認。只有 `HAL_SUPPORT_RCOUT_SERIAL`（SRV_Channels.cpp:184-188）且 hwdef 定義 `HAL_WITH_BIDIR_DSHOT` 或 `HAL_WITH_IO_MCU_BIDIR_DSHOT`（AP_BLHeli.cpp:142）時才編入；RebootRequired。A8 清單沒有任何 `SERVO_BLH_*`，C8／O1 有沒有要讀全表確認。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 BDMASK 說明和作者的用途一致（讓 ESC 回傳快速轉速給 harmonic notch）；QuadPlane Step 2 提到用 DShot 等數位輸出時 `Q_M_PWM_MIN` 用預設 1000。官方 `SERVO_DSHOT_RATE` 說明要求 DShot 輸出率不得低於 500 Hz。
  - [Plane 全參數表（latest） #servo-blh-bdmask](https://ardupilot.org/plane/docs/parameters.html#servo-blh-bdmask)
  - [Plane 全參數表（latest） #q-m-pwm-type](https://ardupilot.org/plane/docs/parameters.html#q-m-pwm-type)
  - [Plane 全參數表（latest） #servo-dshot-rate](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-rate)
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)
- **驗證方式**：ESC.RPM 各通道有連續的值；ESC.Err 錯誤率低；檢查開機訊息有沒有 DShot 相關錯誤。
- **ASR 註記**：出處：影片 [00:06:24–00:06:57](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=384s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-13"></a>

#### V2-13 · [00:06:57–00:07:53](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=417s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 06:51 起，原話近似「just count them」）；極數是硬體屬性，不是調校值。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`SERVO_BLH_POLES` 要填馬達轉子的磁鐵數：ESC 回報的是電氣轉速，ArduPilot 要用極數換回機械轉速。作者的經驗是 4–10 吋級多為 14 極、3 吋級多為 12 極、更大的馬達通常更多，不確定就實際數。
- **適用條件**：作者的業餘多旋翼經驗。
- **影片中的 Copter 參數**：`SERVO_BLH_POLES`
- **對 QuadPlane 可移植**：極數決定 eRPM → RPM 的換算、必須正確，這個原理可以移植。874611a 預設 14，改了要重開機（AP_BLHeli.cpp:127–133）。
- **不應直接移植**：「14 極」這類經驗不能套到 Pioneer（22 吋）、Hero（15 吋）的大馬達上，要查馬達規格或實際數。極數填錯，陷波中心頻率會按比例偏移。
- **4+1 轉譯（方法層次）**：大馬達的極數查規格或實際數，不用經驗值；以 ESC.RPM/60 對濾波前頻譜的基頻峰確認。極數錯，所有 RPM 陷波都會按同一比例偏移。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO_BLH_POLES` | 未確認（依板子編譯設定） | 無 @Units（`data/S1.json` 未收錄，依原始碼 AP_BLHeli.cpp:127-133） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。是否存在依 hwdef 而定，C8／O1 未確認。預設 14，範圍 1–127，RebootRequired；整組 `SERVO_BLH_*` 依 `HAL_SUPPORT_RCOUT_SERIAL` 編入（SRV_Channels.cpp:184-188），A8 清單沒有。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明寫 POLES 用來把 ESC 的 eRPM 換成真實轉速、預設 14，和作者的原理一致；各尺寸馬達的極數經驗官方沒有寫。
  - [Plane 全參數表（latest） #servo-blh-poles](https://ardupilot.org/plane/docs/parameters.html#servo-blh-poles)
- **驗證方式**：用 ESC.RPM/60 算出的懸停基頻，要和 ISBD 濾波前頻譜的基頻峰對齊；若一致地偏某個固定比例，多半是極數錯。
- **ASR 註記**：出處：影片 [00:06:57–00:07:53](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=417s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-14"></a>

#### V2-14 · [00:07:53–00:09:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=473s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:51 起；ASR 的「blue J」就是 BlueJay）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`SERVO_DSHOT_ESC` 依 ESC 韌體選（KISS／AM32／BLHeli32 一類、BlueJay 另一類），另有加上 extended DShot telemetry 的對應選項，可以多回傳電壓、電流、溫度。
- **適用條件**：使用 DShot ESC。
- **影片中的 Copter 參數**：`SERVO_DSHOT_ESC`
- **對 QuadPlane 可移植**：可以移植。874611a 的值：0 None、1 BLHeli32/Kiss/AM32、2 BLHeli_S/BlueJay、3 BLHeli32/AM32/Kiss+EDT、4 BLHeli_S/BlueJay+EDT（SRV_Channels.cpp:212），和作者一致。
- **不應直接移植**：本專案 ESC 的型號與韌體未知（Pioneer 原廠是一般 PWM）；大型 VTOL 常用的 ESC 不一定是這幾類韌體。
- **4+1 轉譯（方法層次）**：先確認升力 ESC 的型號與韌體。大型 VTOL 若用的不是這幾類 DShot 韌體，雙向 DShot 這條路不適用，轉速來源要另外找（RPM 感測器或 ESC 自己的遙測協定），由硬體決定【待驗證】。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO_DSHOT_ESC` | 存在 | 無 @Units（列舉；`data/S1.json` 未收錄，依原始碼 SRV_Channels.cpp:209-214） | 預設 0；0 None、1 BLHeli32/Kiss/AM32、2 BLHeli_S/BlueJay、3 BLHeli32/AM32/Kiss+EDT、4 BLHeli_S/BlueJay+EDT。 |

- **官方交叉驗證**：一致（consistent）。官方 `SERVO_DSHOT_ESC` 的選項就是依 ESC 韌體分類（BLHeli32/Kiss/AM32、BLHeli_S/BlueJay，以及各自加 EDT），並要求開 EDT 時必須裝支援 EDT 的韌體；和作者一致。
  - [Plane 全參數表（latest） #servo-dshot-esc](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-esc)
- **驗證方式**：讀回設定值；開 EDT 時 log 要出現 EDT2 訊息，ESC.Volt、ESC.Curr、ESC.Temp 有值。
- **ASR 註記**：出處：影片 [00:07:53–00:09:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=473s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ESC 韌體名 BlueJay 在 ASR 作「blue J」。

<a id="v2-15"></a>

#### V2-15 · [00:09:04–00:09:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=544s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 07:53–09:18 → 09:04–09:18（原話在字幕 09:04，近似「won't need this for just hobby flying」，原起點差 71 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：一般業餘飛行只需要轉速資料，電壓與電流另有來源，所以不一定要開 EDT；想試也可以試。
- **適用條件**：業餘用途。
- **影片中的 Copter 參數**：`SERVO_DSHOT_ESC`
- **對 QuadPlane 可移植**：「濾波本身只需要轉速」這點可以移植。
- **不應直接移植**：大型、高電壓（12S）的機體，電流與溫度監測可能有安全價值，不能用「業餘不需要」當理由省略。官方說明也指出，開 EDT 必須裝支援 EDT 的 ESC 韌體。
- **4+1 轉譯（方法層次）**：陷波只需要轉速。但 12S 大機的電流、溫度監測有安全價值；要不要開 EDT，依 ESC 能力與安全需求決定，不以「業餘不需要」為理由省略。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO_DSHOT_ESC` | 存在 | 無 @Units（列舉；`data/S1.json` 未收錄，依原始碼 SRV_Channels.cpp:209-214） | 預設 0；0 None、1 BLHeli32/Kiss/AM32、2 BLHeli_S/BlueJay、3 BLHeli32/AM32/Kiss+EDT、4 BLHeli_S/BlueJay+EDT。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有說 EDT 要不要開，只說開 EDT 必須裝支援 EDT 的 ESC 韌體。
  - [Plane 全參數表（latest） #servo-dshot-esc](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-esc)
- **驗證方式**：若開 EDT：看 ESC.Temp、ESC.Curr 與 EDT2 狀態位元是否正常。
- **ASR 註記**：出處：影片 [00:09:04–00:09:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=544s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-16"></a>

#### V2-16 · [00:09:18–00:09:43](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=558s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 09:22–09:40，原話近似「very quick test hover」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：設好轉速之後，先做幾秒的起飛、懸停、降落，只為確認 log 有記到轉速。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：正式調參飛行前先用最短的飛行確認記錄設定，這個作法可以移植；QuadPlane 用 QHOVER 或 QLOITER。（依官方 Step 4：高度控制器飛測過之前不要用 QHOVER 起飛，先用 QSTABILIZE 起飛。）
- **不應直接移植**：本專案 HIL（SimOnHW）沒有真的 ESC，不會有真實轉速。SITL 可以用 `SIM_ESC_TELEM` 模擬 ESC 遙測，但只能驗證記錄流程。真機試飛要依場地與專案的安全規則。
- **4+1 轉譯（方法層次）**：可以加一趟最短的確認飛行，但起飛方式依官方 Step 4：用 QSTABILIZE 起飛，QHOVER 驗證過後才用 QHOVER 起飛。檢查每顆升力馬達的 ESC.RPM 都有連續資料。HIL 沒有真的 ESC；SITL 的 `SIM_ESC_TELEM` 只能驗證流程。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有「先短飛確認轉速記錄」這一步。和起飛方式相關的官方要求：Step 4 說重大調參變更後的飛行都用 QSTABILIZE，高度控制器飛測過之前不要用 QHOVER 起飛；Step 5 是首飛程序。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
  - [QuadPlane Tuning Process #step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)
- **驗證方式**：log 中要有每顆升力馬達的 ESC.RPM，以及 RPM.RPM、ISBH／ISBD、FCN 或 FCNS。
- **ASR 註記**：出處：影片 [00:09:18–00:09:43](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=558s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-17"></a>

#### V2-17 · [00:09:43–00:10:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=583s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 09:42 起講下載、10:38 講錯誤）。ASR 的版本號是「1.3.8 to」，推定為 1.3.82；作者只說那是錄影當時的最新版、錯誤就在那一版，沒說自己用哪一版，適用條件已照這點改寫。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：用 Mission Planner 經 MAVLink 下載 DataFlash log；作者提到錄影當時最新版 MP 有 log 幾乎下載不了的錯誤，套用 beta 更新就能修好。
- **適用條件**：作者說錄影當時最新版的 Mission Planner（ASR 作「1.3.8 to」，推定 1.3.82）有 log 幾乎下載不了的錯誤，套用 beta 更新可以修好；作者沒說自己錄影時用哪一版（第二輪字幕確認）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：下載 DataFlash 後離線分析的流程可以移植。
- **不應直接移植**：版本錯誤的資訊有時效性。本專案 DataFlash 下載一律唯讀（`LOG_REQUEST_DATA`），CubeBlack（Hero）永遠不送 MAVFTP（CLAUDE#2、#3）；用 MP 下載前要確認該版本下載 log 不走 MAVFTP。開埠前要取得當次同意（CLAUDE#1）。
- **4+1 轉譯（方法層次）**：離線分析的流程相同。本專案下載 DataFlash 只用 `LOG_REQUEST_DATA` 唯讀、CubeBlack 永不送 MAVFTP、開埠要當次同意（CLAUDE#1–#3）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。QuadPlane 調參頁只連到 Mission Planner 下載與分析 log 的頁面（本工作流程沒有抓取），沒有寫下載工具的版本問題。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)
- **驗證方式**：下載的 .bin 要能完整解析、沒有截斷，時間軸連續。
- **ASR 註記**：出處：影片 [00:09:43–00:10:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=583s)；2026-10-26 第二輪已對原始 ASR 字幕核對。版本號 ASR 作「1.3.8 to」，推定為 1.3.82（錯誤在字幕 10:38）；作者沒說自己錄影用哪一版。

<a id="v2-18"></a>

#### V2-18 · [00:10:12–00:10:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=612s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 10:10 起，原話近似「periodically clean the logs」「erase all of the logs」）；適用條件依字幕寫得更精確（作者的前提是 SD 卡空間有限、log 已下載到電腦）。本專案依 CLAUDE#3 不採用。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：記錄空間有限，作者建議把 log 下載到電腦後，用 MP 的 Clear Logs 定期清空（會刪掉全部 log）。
- **適用條件**：記錄空間有限（除非 SD 卡很大），而且 log 已經下載到電腦之後；業餘機情境。本專案依 CLAUDE#3 不採用。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：無，本專案不採用。
- **不應直接移植**：本專案硬性禁止：永不送 `LOG_ERASE`、不刪 SD 卡上的日誌（CLAUDE#3），GUI 也沒有 Clear Logs。要清空間只能由使用者自己動手。知識庫不得把這條寫成建議。
- **4+1 轉譯（方法層次）**：不轉譯成建議。要騰 SD 卡空間時，由使用者自己處理。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁與參數頁沒有提清除 SD 卡日誌。這條和本專案硬性規則 CLAUDE#3（永不送 `LOG_ERASE`、不刪 SD 卡日誌）衝突，不採用。
- **驗證方式**：不適用。這條在本專案是禁令，只記錄作者說過這件事。
- **ASR 註記**：出處：影片 [00:10:12–00:10:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=612s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-19"></a>

#### V2-19 · [00:10:55–00:11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=655s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 10:58 起展開 ESC 群組、勾 RPM）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：在 MP 的 log 瀏覽器把 ESC 群組各通道的 RPM 畫出來，確認每顆馬達的轉速資料合理、和飛行動作一致。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可以移植，任何 log 工具都畫得出 ESC.RPM。
- **不應直接移植**：4+1 要同時看 4 顆升力馬達，前推若有遙測也要看；固定翼段的升力馬達應該停轉。
- **4+1 轉譯（方法層次）**：依 ESC.Instance 分開畫，對應到四顆升力馬達與前推。懸停段四顆升力馬達的轉速應相近，差異大時先查偏航偏置（官方 Step 8 的 RATE.YOut）與重心；轉換段看升力馬達降轉到停轉的過程。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有檢查 ESC 轉速資料的步驟。相關的是 Step 8：用懸停 log 的 RATE.YOut 看偏航占用多少推力。
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)
- **驗證方式**：依 ESC.Instance 分開畫 ESC.RPM 與 ESC.RawRPM；懸停時四顆升力馬達應在相近範圍。
- **ASR 註記**：出處：影片 [00:10:55–00:11:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=655s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-20"></a>

#### V2-20 · [00:11:39–00:12:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者說突波可能出現在「one ESC Channel or perhaps more」，原條目寫「只有某一個」把條件縮窄了；作者原意、適用條件與「對 QuadPlane 可移植」「4+1 轉譯」「驗證方式」欄都改成「個別（一個或幾個）通道」。內容自字幕 11:43 起，時間戳在容許範圍內。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：某個（或某幾個）ESC 通道的 RPM 出現尖銳的垂直突波、其他通道正常時，代表那個 servo 輸出腳位有衝突；作者的例子是 DMA 衝突。
- **適用條件**：作者的例子是 Matek H7A3 servo 輸出 1 的 DMA 衝突；作者說突波可能出現在一個或多個 ESC 通道。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「個別通道（一個或幾個）突波、其他通道正常＝該輸出或腳位有問題」的判讀方法可以移植。
- **不應直接移植**：DMA 衝突是特定板子的硬體配置問題，不代表 Cube Orange+ 或 CubeBlack 也有。
- **4+1 轉譯（方法層次）**：判讀法可以用。Cube Orange+／CubeBlack 的輸出與 DMA 配置和作者的板子不同，出現個別通道突波時才去查該板 hwdef，不預設有衝突。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有提。
- **驗證方式**：比較各 Instance 的 ESC.RPM 與 ESC.RawRPM，突波是否只出現在個別通道；ESC.Err 是否只在那些通道升高。
- **ASR 註記**：出處：影片 [00:11:39–00:12:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=699s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-21"></a>

#### V2-21 · [00:12:20–00:13:07](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=740s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 11:39–12:52 → 12:20–13:07（改線與替代方案的內容在字幕 12:20–13:07，原話近似「definitely wouldn't recommend」，原起點差 41 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：輸出腳位衝突的首選處理是把那顆 ESC 改接到別的輸出；從 BDMASK 拿掉那個通道會失去它的轉速，改用 FFT 效果又差很多，作者都不建議。
- **適用條件**：作者的飛控與配線。
- **影片中的 Copter 參數**：`SERVO_BLH_BDMASK`
- **對 QuadPlane 可移植**：優先保住每顆馬達轉速資料的原則可以移植。
- **不應直接移植**：QuadPlane 改接輸出時，要同步改 SERVOn_FUNCTION、BDMASK、RPM 遮罩與 Q 馬達對應，等於改線加寫參數，要照專案規則做（備份、讀回、當次同意）。
- **4+1 轉譯（方法層次）**：原則可以用。QuadPlane 改線要同步改 SERVOn_FUNCTION（Motor1–4 的對應）、BDMASK 與 RPM 遮罩，改完依官方 Step 4 重做馬達編號與轉向檢查；寫參數照專案規則。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO_BLH_BDMASK` | 未確認（依板子編譯設定） | 無 @Units（bitmask；`data/S1.json` 未收錄，依原始碼 AP_BLHeli.cpp:142-149） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。是否存在依 hwdef 而定，C8／O1 未確認。只有 `HAL_SUPPORT_RCOUT_SERIAL`（SRV_Channels.cpp:184-188）且 hwdef 定義 `HAL_WITH_BIDIR_DSHOT` 或 `HAL_WITH_IO_MCU_BIDIR_DSHOT`（AP_BLHeli.cpp:142）時才編入；RebootRequired。A8 清單沒有任何 `SERVO_BLH_*`，C8／O1 有沒有要讀全表確認。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有提。相關的是 Step 4 要求做馬達編號與轉向檢查。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
- **驗證方式**：改線後用同樣的動作再飛一次，該通道的突波應消失，FCN 對應的 CF 正常。
- **ASR 註記**：出處：影片 [00:12:20–00:13:07](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=740s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者改接到輸出 5 已在字幕確認。

<a id="v2-22"></a>

#### V2-22 · [00:13:07–00:14:32](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=787s) · B 濾波 · 作者講述的一般原理

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 13:10 起，原話近似「slower and less precise」「CPU intensive」）。ASR 的點數是「500 2 or 1,24」，推定為 512／1024。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：Dynamic FFT 取一段 gyro 樣本，在設定的最小、最大頻率之間找雜訊峰，再用峰值頻率驅動陷波。對付馬達雜訊時它比轉速資料慢、也比較不準，較適合頻率不確定的機架共振；它也耗 CPU，有需要才開。
- **適用條件**：作者沒有說明板型。
- **影片中的 Copter 參數**：`FFT_ENABLE`、`FFT_MINHZ`、`FFT_MAXHZ`
- **對 QuadPlane 可移植**：原理可以移植，874611a 的 AP_GyroFFT 和 Copter 共用。
- **不應直接移植**：CPU 餘裕依板子而定。Hero 的 CubeBlack 是 F4；官方 `FFT_WINDOW_SIZE` 說明把 256 定位為 F7 級、512 以上為 H7 級（AP_GyroFFT.cpp:98），F4 更要小心。GyroFFT 有沒有編進韌體取決於 `HAL_GYROFFT_ENABLED`（程式空間 > 1024 KB，AP_HAL_Boards.h:211），HIL 板要讀回 `FFT_ENABLE` 確認。
- **4+1 轉譯（方法層次）**：4+1 適用的情境是頻率不隨轉速變的結構共振（機翼、機臂、尾桁、酬載座）。Hero（F4）CPU 有限，開之前、開之後都看 PM；先讀回 `FFT_ENABLE` 確認韌體有編入 GyroFFT。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 50，範圍 20–400（AP_GyroFFT.cpp:72-78）。 |
  | `FFT_MAXHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 450，範圍 20–495（AP_GyroFFT.cpp:80-86）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FFT_WINDOW_SIZE` 說明寫視窗越大頻率解析度越好、時間解析度越差、越耗 CPU，並依 F7／H7 給不同建議；和作者「耗 CPU、比轉速慢」方向一致。官方沒有寫「有需要才開」或「適合機架共振」。注意 Step 9 說的 FFT logging 指批次記錄（`INS_LOG_BAT_MASK`），不是在飛控上跑 Dynamic FFT。
  - [Plane 全參數表（latest） #fft-enable](https://ardupilot.org/plane/docs/parameters.html#fft-enable)
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：開 FFT 前後比較 PM.Load、PM.NLon、PM.MaxT；看 FTN1.PkAvg 是否穩定鎖在預期的峰上。
- **ASR 註記**：出處：影片 [00:13:07–00:14:32](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=787s)；2026-10-26 第二輪已對原始 ASR 字幕核對。FFT 點數 ASR 作「500 2 or 1,24」，推定為 512／1024。

<a id="v2-23"></a>

#### V2-23 · [00:14:32–00:15:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=872s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:40–15:01）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：沒有轉速資料時，啟用 FFT（寫入後重新整理參數表才看得到其他 `FFT_*` 參數），並把陷波模式改成由 FFT 驅動。
- **適用條件**：沒有 RPM／ESC 遙測。
- **影片中的 Copter 參數**：`FFT_ENABLE`、`INS_HNTCH_MODE`
- **對 QuadPlane 可移植**：可以移植。`FFT_ENABLE` 在 A8 清單中存在，其他 `FFT_*` 被 ENABLE 旗標隱藏。
- **不應直接移植**：用 FFT 驅動時 REF 仍不能是 0，否則陷波固定不動（AP_Vehicle.cpp:852–855）；作者到後段（V2-56、V2-60）才設 REF=1。寫 HIL 參數的限制同 V2-07。`FFT_ENABLE` 標 RebootRequired（AP_GyroFFT.cpp:69）：寫入後重抓參數就看得到子參數，但要重開機 FFT 才會實際運作；Hero 重開機受 CLAUDE#5 約束。
- **4+1 轉譯（方法層次）**：本專案目前推定沒有轉速遙測，FFT 驅動是可選路線之一（和油門型陷波並列，見 V2-62）。REF 要設非 0；重開機要照規則。HIL／SITL 的 FFT 只會鎖到 `SIM_VIB_*` 模擬出來的振動，只能驗證流程。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明：`FFT_ENABLE` 重開機生效；`INS_HNTCH_MODE` 4＝Dynamic FFT；REF 為 0 時停用動態更新。作者的步驟和這些定義一致，但官方 QuadPlane 頁沒有寫「無轉速時改用 FFT 驅動」的程序。
  - [Plane 全參數表（latest） #fft-enable](https://ardupilot.org/plane/docs/parameters.html#fft-enable)
  - [Plane 全參數表（latest） #ins-hntch-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode)
  - [Plane 全參數表（latest） #ins-hntch-ref](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-ref)
- **驗證方式**：重抓參數後要出現 `FFT_MINHZ` 等參數；log 出現 FTN1／FTN2；FCNS.CF 隨 FTN1.PkAvg 變動。
- **ASR 註記**：出處：影片 [00:14:32–00:15:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=872s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-24"></a>

#### V2-24 · [00:15:07–00:15:31](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=907s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 14:32–15:41 → 15:07–15:31（原話在字幕 15:07，近似「0.8 time the fully charged battery」，原起點差 35 秒）；內容忠實。另依數字政策把「不應直接移植」欄的 874611a 範圍與預設加註「韌體預設，不是建議值」，適用條件標明是作者經驗式。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`FFT_MAXHZ` 設在略高於最高馬達頻率；作者給的估算是 0.8 × 滿電電壓 × KV ÷ 60（作者經驗（Copter 小機），未經官方或本專案驗證，不可當通過判準）。
- **適用條件**：作者經驗式（Copter 小機），不是官方公式，未經官方或本專案驗證，不可當通過判準；用在沒有轉速遙測、改用 FFT 追馬達雜訊時。
- **影片中的 Copter 參數**：`FFT_MAXHZ`
- **對 QuadPlane 可移植**：「上限要框住全油門的基頻」這個原則可以移植。
- **不應直接移植**：0.8 這個係數是作者經驗（Copter 小機），未經官方或本專案驗證，不可當通過判準。大型機 KV 低、槳負載重，實際轉速和電壓×KV 的比例不一樣。專案 Pioneer 是 12S、Hero 是 6S，但馬達 KV 未知，不要代入猜測值。874611a 的 `FFT_MAXHZ` 範圍 20–495 Hz、預設 450（AP_GyroFFT.cpp:82–86；韌體預設，不是建議值）。
- **4+1 轉譯（方法層次）**：上限要框住升力馬達最高轉速時的基頻。QuadPlane 升力馬達的最高油門常出現在爬升、強風與轉換初段，收資料要涵蓋這些段。有遙測就用實測 ESC.RPM，沒有就用濾波前頻譜，不用 KV 估算。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_MAXHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 450，範圍 20–495（AP_GyroFFT.cpp:80-86）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FFT_MAXHZ` 說明只寫小機的最高馬達頻率可能明顯高於大機，沒有估算式。
  - [Plane 全參數表（latest） #fft-maxhz](https://ardupilot.org/plane/docs/parameters.html#fft-maxhz)
- **驗證方式**：全油門段的 max(ESC.RPM)/60（有遙測時），或濾波前頻譜的最高基頻，都要低於 `FFT_MAXHZ`；FTN1.PkAvg 不應貼在上限。
- **ASR 註記**：出處：影片 [00:15:07–00:15:31](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=907s)；2026-10-26 第二輪已對原始 ASR 字幕核對。0.8 × 滿電電壓 × KV ÷ 60 是作者口述的估算式。

<a id="v2-25"></a>

#### V2-25 · [00:15:30–00:15:43](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=930s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 14:32–15:41 → 15:30–15:43（原話在字幕 15:30，近似「500 divided by your prop diameter」，原起點差 58 秒）；適用條件補上「沒有轉速遙測、改用 FFT 追馬達雜訊」這個情境。另依數字政策把 874611a 的下限與預設加註「韌體預設，不是建議值」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：沒有轉速遙測時，`FFT_MINHZ` 可以用 500 ÷ 槳徑（吋）粗估（作者經驗（Copter 小機），未經官方或本專案驗證，不可當通過判準）。
- **適用條件**：作者經驗式（Copter 小機），不是官方公式，未經官方或本專案驗證，不可當通過判準；出現在沒有轉速遙測、改用 FFT 追馬達雜訊的設定段；作者的範圍是約 8 吋以下的業餘機。
- **影片中的 Copter 參數**：`FFT_MINHZ`
- **對 QuadPlane 可移植**：「槳越大，最低馬達頻率越低」的方向可以移植；官方 MINHZ 說明也寫到，大型機的最低馬達頻率可能明顯較低（AP_GyroFFT.cpp:74）。
- **不應直接移植**：500 這個常數是作者經驗（Copter 小機），未經官方或本專案驗證，不可當通過判準；不代入本專案機型，`FFT_MINHZ` 依實測 ESC.RPM 或濾波前頻譜決定（和 [V2-24](#v2-24) 一致）。874611a 的下限是 20 Hz、預設 50（韌體預設，不是建議值）。設太低會靠近剛體運動的頻段，讓 FFT 誤抓操控訊號。【代理推論】
- **4+1 轉譯（方法層次）**：下限取懸停與低油門段實測的最低馬達基頻，再留一點裕度，但不要壓進剛體運動的頻段（大機的剛體頻寬本來就低）。兩者若重疊，FFT 驅動的陷波可能傷到控制訊號，應改用轉速來源【代理推論】。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 50，範圍 20–400（AP_GyroFFT.cpp:72-78）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FFT_MINHZ` 說明寫大型機的最低馬達頻率可能明顯較低，方向和作者一致；500÷槳徑的式子官方沒有。
  - [Plane 全參數表（latest） #fft-minhz](https://ardupilot.org/plane/docs/parameters.html#fft-minhz)
- **驗證方式**：對照低油門／懸停段的 ESC.RPM/60 與濾波前頻譜中最低的馬達峰；看 FTN1.PkAvg 有沒有掉進剛體頻段。
- **ASR 註記**：出處：影片 [00:15:30–00:15:43](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=930s)；2026-10-26 第二輪已對原始 ASR 字幕核對。500 ÷ 槳徑是作者口述的估算式。

<a id="v2-26"></a>

#### V2-26 · [00:16:05–00:16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=965s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 15:41–16:41 → 16:05–16:41（解析度的例子在字幕 16:05，作者說最小視窗的結果近似「just rubbish」，原起點差 24 秒）。作者只舉了視窗與解析度的例子，確實沒有說出「取樣率÷點數」這條公式；這個關係式出自官方 `FFT_WINDOW_SIZE` 說明。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者以 2 kHz 取樣舉例：FFT 視窗越大頻率解析度越細，最小視窗的約 8 Hz 解析度追不準峰，用最大視窗的約 2 Hz 才夠好，所以視窗要盡量大。
- **適用條件**：2 kHz 取樣率。
- **影片中的 Copter 參數**：`FFT_WINDOW_SIZE`
- **對 QuadPlane 可移植**：這個關係式可以移植，和官方說明一致（AP_GyroFFT.cpp:98）。
- **不應直接移植**：實際的 FFT 取樣率還受 `FFT_SAMPLE_MODE` 影響（0＝gyro 速率，1–3＝fast loop 或其分頻，AP_GyroFFT.cpp:90）。大機的雜訊峰頻率低，同樣幾 Hz 的解析度，相對誤差更大。【代理推論】
- **4+1 轉譯（方法層次）**：公式直接用。大機雜訊峰頻率低，需要更細的絕對解析度；但視窗變大時間解析度變差，轉換、爬升時的轉速變化更難跟上。取樣率要依 `FFT_SAMPLE_MODE` 與實際後端速率讀回。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_WINDOW_SIZE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 H7＝64、其他＝32（AP_GyroFFT.cpp:35-42）；@Range 32–1024，RebootRequired（:96-102）。 |

- **官方交叉驗證**：一致（consistent）。官方 `FFT_WINDOW_SIZE` 說明明寫時間與頻率解析度由取樣率÷視窗大小決定；作者的三組數字符合這個關係。
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
- **驗證方式**：看 FTN1.PkAvg 的跳動幅度與 FTN1.BwAvg；用 ISBH.smp_rate 確認取樣率。
- **ASR 註記**：出處：影片 [00:16:05–00:16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=965s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者沒有說出「取樣率÷點數」的公式；「對 QuadPlane 可移植」欄的關係式出自官方 `FFT_WINDOW_SIZE` 說明（AP_GyroFFT.cpp:98）。

<a id="v2-27"></a>

#### V2-27 · [00:15:41–00:16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=941s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：「F7 256、H7 512」是作者轉述 ArduPilot 的說法（近似「ArduPilot say 256 is the max」），不是他自己的主張，作者原意改寫歸屬；依數字政策拿掉作者自己的視窗設定值，改成「在 H7 上用比文件上限更大的視窗也跑得動」，256／512 標成 ArduPilot 文件的說法。內容自字幕 15:43 起，時間戳在容許範圍內。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`FFT_WINDOW_SIZE` 盡量開大；作者轉述 ArduPilot 的說法，把較小視窗定位給 F7、較大的給 H7，但他在 H7 上用比這更大的視窗也跑得順，認為多出的解析度很有價值。
- **適用條件**：作者的 H7 飛控與當時的負載。
- **影片中的 Copter 參數**：`FFT_WINDOW_SIZE`
- **對 QuadPlane 可移植**：在 CPU 允許下盡量開大的原則可以移植。
- **不應直接移植**：874611a 的說明文字寫 32–512，但 @Range 寫 32–1024（AP_GyroFFT.cpp:98–99；韌體的參數範圍，不是建議值），超過文字上限的大視窗是否穩定要看負載。Pioneer（Cube Orange+）是 H7，Hero（CubeBlack）是 F4，Hero 不能沿用 H7 的經驗。改了要重開機才生效。
- **4+1 轉譯（方法層次）**：Pioneer（H7）可依負載試較大的視窗；Hero（F4）官方沒有建議值，從小視窗開始，先看 PM。每次改都要重開機。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_WINDOW_SIZE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 H7＝64、其他＝32（AP_GyroFFT.cpp:35-42）；@Range 32–1024，RebootRequired（:96-102）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明本身前後不一：文字寫視窗必須是 2 的冪、介於 32 到 512，又寫 256 只建議 F7 級、512 以上給 H7 級；@Range 卻是 32–1024（874611a AP_GyroFFT.cpp:96-99 相同）。這些是官方文件原文（Plane 全參數表 latest 的 `FFT_WINDOW_SIZE` 說明；該頁由 latest 原始碼自動產生，沒有 wiki commit 可標）給的定位與範圍，不是本專案的建議值；作者在影片裡轉述的 F7／H7 上限就是這段說法。作者說他在 H7 上用比文件文字上限更大的視窗也跑得動：落在 @Range 內、也符合「512 以上給 H7」，但超出文字的 32–512。不混合兩種讀法：在 874611a 上大視窗穩不穩，以負載實測為準。
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
- **驗證方式**：看 PM.Load、PM.NLon、PM.MaxT；開機訊息有沒有記憶體配置失敗。
- **ASR 註記**：出處：影片 [00:15:41–00:16:41](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=941s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「F7 最大 256、H7 512」是作者轉述 ArduPilot 的說法；他自己的經驗是 H7 用更大的視窗也可以。

<a id="v2-28"></a>

#### V2-28 · [00:16:41–00:17:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1001s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 16:40–17:05）。緩慢升降作者說的是「maybe」；這趟目的是替「this first round of tuning」收資料，不只是檢視陷波效果，官方交叉驗證欄的作者側說明已照字幕調整。和官方 Step 9「無桿量懸停」的差異確實存在（官方那一側這輪沒有重查）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：設好轉速陷波（可能加 FFT）之後的收資料飛行，只要簡單懸停、或許再加些緩慢升降，不必激烈或快速飛行。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：用低風險的穩態懸停加緩變油門來收頻譜，這個作法可以移植（QHOVER 或 QLOITER）。（官方 QuadPlane Step 9 要求無桿量懸停 2 分鐘收 notch 資料，和這裡不同，見 官方交叉驗證說明。）
- **不應直接移植**：QuadPlane 還有轉換與固定翼段，前推馬達與氣動造成的振動和懸停不同，懸停資料不能代表全包線。【代理註】HIL 沒有真實振動。
- **4+1 轉譯（方法層次）**：依上面的分法。起飛方式另依官方 Step 4：高度控制器飛測過之前不要用 QHOVER 起飛。轉換與固定翼段的資料要另外收，懸停資料不能代表全包線。HIL 沒有真實振動。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：衝突（conflict）。官方 QuadPlane Step 9 為設定 notch 收資料的要求是：無桿量懸停 2 分鐘、`INS_LOG_BAT_MASK`=1。作者這一趟（Copter、RPM 陷波已先設好、可能再加 FFT；第二輪字幕確認用途是替第一輪調參收資料，不只是檢視陷波效果）是簡單懸停、或許加緩慢升降，可能含油門輸入。適用條件：官方＝QuadPlane 設定 notch 前的基準資料；作者＝Copter 設好陷波後、為第一輪調參收資料的飛行。不混合：QuadPlane 的 notch 基準資料依官方（無桿量 2 分鐘）收；若另外要看陷波隨轉速追蹤的情形，另飛一段並標明是油門掃描，分開分析。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
- **驗證方式**：QHOVER 段的 ISBH／ISBD；QTUN.ThO 要涵蓋懸停油門上下一段範圍；之後另外收轉換段與巡航段的資料比較。
- **ASR 註記**：出處：影片 [00:16:41–00:17:18](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1001s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-29"></a>

#### V2-29 · [00:17:18–00:18:25](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1038s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 17:19–18:20，原話近似「six lines」「three vertical gray lines」；工具與區段名稱也和字幕一致）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：用 WebTools 的 Filter Review 載入 log，先確認飛行資料沒有斷點；在 IMU Spectrum 勾濾前 XYZ、濾後 XYZ 與 Notch 1 tracking，看得到 6 條曲線和 3 條帶灰帶的垂直線，就表示記錄設定正確。
- **適用條件**：作者的 Copter log。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：用 Filter Review 檢查記錄設定是否完整的方法可以移植。
- **不應直接移植**：影片只示範 Copter log。Filter Review 怎麼處理 Plane／QuadPlane 的 log（例如只取 VTOL 段），作者沒有談。【待驗證】
- **4+1 轉譯（方法層次）**：用 Plane log 時先確認 Filter Review 讀得到 ISBH／ISBD 與 FCN／FCNS，並把分析範圍限定在 VTOL 懸停段（固定翼段升力馬達停轉，頻譜成分不同）【待驗證】。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。QuadPlane 調參頁沒有提到 WebTools Filter Review；官方 Notch Filtering 頁與 WebTools 說明本工作流程沒有抓取。
- **驗證方式**：用真機的 Plane log 載入，確認 pre／post 曲線與 FCN／FCNS 追蹤線都能顯示；DSF.Dp 沒有丟包。
- **ASR 註記**：出處：影片 [00:17:18–00:18:25](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1038s)；2026-10-26 第二輪已對原始 ASR 字幕核對。工具與區段名稱 Filter Review、IMU Spectrum 已在字幕確認。

<a id="v2-30"></a>

#### V2-30 · [00:18:25–00:18:47](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1105s) · B 濾波 · 作者示範

- **證據層級**：一般控制原理、作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 18:23 起）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：頻譜上濾後曲線的高頻振幅遠低於濾前，這段差距就是 gyro 低通的效果。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：讀圖方式可以移植。
- **不應直接移植**：與機型無關。
- **4+1 轉譯（方法層次）**：讀圖方式相同。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz（`data/S1.json`） | Plane 預設 20，範圍 0–256（AP_InertialSensor.cpp:69-71、341-347）；在所有陷波之後套用（AP_InertialSensor_Backend.cpp:250-251）。專案原廠換算檔 Hero＝30、Pioneer 未列。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有寫讀圖方式。`INS_GYRO_FILTER` 說明只寫可以調低來因應很高的振動、設 0 表示不濾波（不建議）。
  - [Plane 全參數表（latest） #ins-gyro-filter](https://ardupilot.org/plane/docs/parameters.html#ins-gyro-filter)
- **驗證方式**：在 Filter Review 中，截止頻率以上 pre 與 post 的差距要隨 `INS_GYRO_FILTER` 改變。
- **ASR 註記**：出處：影片 [00:18:25–00:18:47](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1105s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-31"></a>

#### V2-31 · [00:18:47–00:19:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1127s) · A 機械／動力／量測基礎 · 作者講述的一般原理

- **證據層級**：一般控制原理、作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 18:46–19:44，原話近似「resonant modes」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：gyro 同時量到剛體轉動和結構振動；振動來自旋轉的馬達與槳，也來自機架與酬載的共振（機架會彎曲、扭轉）。
- **適用條件**：一般原理。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：原理完全通用。
- **不應直接移植**：QuadPlane 有機翼、長機臂或尾桁，結構模態可能更多、頻率更低。【代理推論】
- **4+1 轉譯（方法層次）**：4+1 要多考慮機翼彎曲與扭轉、長機臂、尾桁、酬載座的模態，以及飛控避震座本身；在濾波前頻譜中找頻率不隨轉速變的峰。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：一致（consistent）。官方 Step 9 說多數機體的振動直接來自轉速的倍數，有些來自機架或飛控安裝座的共振，並要求理解共振來源；概觀頁說 QuadPlane 常受振動影響；QAUTOTUNE 的失敗原因列出可撓的機架或酬載座、太軟的避震座。和作者的說法一致。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)
- **驗證方式**：找濾波前頻譜中與轉速無關、頻率固定的峰（機架模態）；看 VIBE.VibeX／VibeY／VibeZ 與 VIBE.Clip。
- **ASR 註記**：出處：影片 [00:18:47–00:19:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1127s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-32"></a>

#### V2-32 · [00:19:49–00:20:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1189s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 19:45–20:45；30 Hz、50 Hz 是作者對「a drone like this」的說法，是觀察到的頻段，不是設定值）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：振動頻率高、能量通常遠大於剛體運動。作者說這類機的剛體轉動受轉動慣量限制，約在 30 Hz 以下；振動多在 50 Hz 以上（看槳徑與轉速），所以可以用低通濾掉高頻，而不太傷到剛體訊號。（30 Hz／50 Hz 是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。）
- **適用條件**：小型業餘多旋翼；30 Hz／50 Hz 是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「剛體頻段與振動頻段分得開，才適合用低通」的判斷框架可以移植。
- **不應直接移植**：30／50 Hz 是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。大槳低轉速的 QuadPlane，馬達基頻可能更低、剛體頻寬也更低，兩者的間距要用實機 log 判斷，不能直接用這兩個數字。
- **4+1 轉譯（方法層次）**：用實機 log 找兩個頻段：剛體（RATE.RDes → RATE.R 實際追得上的頻率範圍）與振動（濾波前頻譜的馬達基頻與結構峰）。大槳低轉速時兩者可能靠近，低通能用的空間小，更要靠陷波。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz（`data/S1.json`） | Plane 預設 20，範圍 0–256（AP_InertialSensor.cpp:69-71、341-347）；在所有陷波之後套用（AP_InertialSensor_Backend.cpp:250-251）。專案原廠換算檔 Hero＝30、Pioneer 未列。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有 30／50 Hz 這類界線。相關說法：Step 3 的 `INS_GYRO_FILTER` 初值隨槳徑變大而變低；QuadPlane 參數頁說較重的機體慣量大、有效控制響應率較低。兩者都支持「頻段界線依機體大小而變」，影片的數字不能套到大機。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)
- **驗證方式**：比較懸停時的 ESC.RPM/60（基頻）與 RATE.RDes → RATE.R 實際能追蹤的頻段；看濾波前頻譜低頻能量分布的範圍。
- **ASR 註記**：出處：影片 [00:19:49–00:20:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1189s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-33"></a>

#### V2-33 · [00:20:46–00:22:09](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1246s) · B 濾波 · 作者講述的一般原理

- **證據層級**：一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 20:46–22:09，原話近似「not due to the CPU」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：低通截止越低衰減越多，但對所有頻率都加延遲；延遲是濾波器的數學性質，不是 CPU 造成的。延遲會讓機體對擾流與操控反應變慢，太多會不穩，所以目標是衰減剛好壓住雜訊、延遲盡量小。
- **適用條件**：一般原理。
- **影片中的 Copter 參數**：`INS_GYRO_FILTER`
- **對 QuadPlane 可移植**：通用的控制原理，可以移植。
- **不應直接移植**：可接受的延遲量依機體剛體頻寬與 rate 迴路增益而定，大機和小機不同；作者沒有給數值。
- **4+1 轉譯（方法層次）**：原理相同。大機的剛體頻寬低，可接受的延遲和小機不同，要用 RATE 的追蹤落後與超調實測。INS 低通作用在同一份陀螺上，也會影響固定翼的角速度迴圈【推論】。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz（`data/S1.json`） | Plane 預設 20，範圍 0–256（AP_InertialSensor.cpp:69-71、341-347）；在所有陷波之後套用（AP_InertialSensor_Backend.cpp:250-251）。專案原廠換算檔 Hero＝30、Pioneer 未列。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有直接談低通的延遲。最接近的是概觀頁說濾波先最佳化，D 項才能調到最好；`FM_RAT` 說明提到低頻陷波的相位落後較大（講的是陷波，不是低通）。
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)
- **驗證方式**：調整 `INS_GYRO_FILTER` 前後，比較 RATE.RDes 與 RATE.R 的相位落後與超調，以及 PIQR／PIQP 的 D 項高頻成分。
- **ASR 註記**：出處：影片 [00:20:46–00:22:09](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1246s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-34"></a>

#### V2-34 · [00:22:09–00:23:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1329s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 22:10–22:40 相符（原話近似「below about -50 DB」），但適用條件原本只寫「以 Filter Review 頻譜為準」，少了「不可當通過判準」的標示，已補上；另依數字政策把官方交叉驗證欄的官方 Step 3 依槳徑起點加上官方原文標示，並把「本專案以…為起點」改成「官方流程以…為起點」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：為了減少延遲，gyro 低通最後要盡量往上推，但要先用陷波處理主要的大峰（馬達基頻或第一機架共振）；作者的目標是濾後峰值低於約 -50 dB（作者經驗門檻）。
- **適用條件**：-50 dB 是作者經驗門檻（Copter 小機、Filter Review 濾後頻譜），未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：`INS_GYRO_FILTER`
- **對 QuadPlane 可移植**：「先陷波、後低通」的順序可以移植。
- **不應直接移植**：-50 dB 是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準；dB 的基準依 Filter Review 的圖而定；大型機是否適用同一門檻未知。
- **4+1 轉譯（方法層次）**：Pioneer、Hero 的升力槳都落在官方表的大槳端，起點對應低截止；陷波做好之後再評估能不能往上推，推高的效益可能比小機小。每一步只在真機做，並同步檢查 `Q_A_RAT_*_FLTD`／FLTT。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz（`data/S1.json`） | Plane 預設 20，範圍 0–256（AP_InertialSensor.cpp:69-71、341-347）；在所有陷波之後套用（AP_InertialSensor_Backend.cpp:250-251）。專案原廠換算檔 Hero＝30、Pioneer 未列。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方「先 notch、再手調」和作者「先陷波」一致。但官方 Step 3 是在首飛前依槳徑給 `INS_GYRO_FILTER` 初值（5 吋 80 Hz、10 吋 40 Hz、20 吋 20 Hz），並把 `Q_A_RAT_*_FLTD`／FLTT 設成 `INS_GYRO_FILTER` 的一半〔官方文件原文（QuadPlane Tuning Process Step 3，wiki commit `00305d7f49`）；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體〕；官方沒有寫陷波後要把低通往上推，也沒有 -50 dB 門檻。適用條件不同：官方給的是大致範圍的起點，作者是小機在陷波完成後的最佳化。不混合：官方流程以 Step 3 依槳徑的值為起點；要不要往上推，依陷波完成後的濾波後頻譜與 RATE 回應決定，推高時同步檢查 FLTD／FLTT 的對應。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：看 Filter Review 濾波後頻譜在基頻與第一共振頻率的峰值。
- **ASR 註記**：出處：影片 [00:22:09–00:23:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1329s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「-50 dB」已在字幕確認，是作者經驗門檻。

<a id="v2-35"></a>

#### V2-35 · [00:22:40–00:23:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1360s) · B 濾波 · 作者講述的一般原理

- **證據層級**：一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 22:09–23:04 → 22:40–23:05（這段在字幕 22:40 起，原話近似「much more efficient and effective」，原起點差 31 秒）；內容忠實。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：對單一頻率的大峰（馬達基頻、機架共振），陷波比低通更有效，延遲也更小；低通比較適合處理更高頻的寬帶雜訊。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：通用。
- **不應直接移植**：無。
- **4+1 轉譯（方法層次）**：原理相同，對大機更重要：低頻的馬達基頻如果靠低通壓，延遲代價大，應優先用陷波。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有比較陷波與低通；OPTS 說明只比較 double／triple 與單一陷波。
- **驗證方式**：同一份 log 在 Filter Review 中預覽兩種設定（只降低通、加陷波）的濾波後頻譜做比較。
- **ASR 註記**：出處：影片 [00:22:40–00:23:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1360s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-36"></a>

#### V2-36 · [00:23:04–00:24:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1384s) · B 濾波 · 作者講述的一般原理

- **證據層級**：一般控制原理、作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 23:06–24:26，原話近似「not going to do anything at all」）；另依數字政策把官方交叉驗證欄的官方典型值加上官方原文標示，「不應直接移植」欄的 874611a 預設加註「韌體預設，不是建議值」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：陷波只在目標頻率附近給很深的衰減，同樣衰減下延遲比低通小。越窄延遲越小，但越要對準，偏一點就幾乎沒效；所以調陷波就是把盡量窄的陷波精準放在馬達或機架共振上。
- **適用條件**：一般原理。
- **影片中的 Copter 參數**：`INS_HNTCH_BW`
- **對 QuadPlane 可移植**：通用。
- **不應直接移植**：衰減深度 `INS_HNTCH_ATT` 作者沒有談（874611a 預設 40 dB，HarmonicNotchFilter.cpp:90；韌體預設，不是建議值）；中心頻率準不準取決於轉速來源的品質（極數、遙測更新率）。
- **4+1 轉譯（方法層次）**：中心頻率準不準取決於轉速來源（極數、遙測更新率、平均是否只含升力馬達）；對準度確認之前不要縮窄。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |
  | `INS_HNTCH_ATT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | dB（`data/S1.json`） | 本步補充（和條目內容直接相關）。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–50（HarmonicNotchFilter.cpp:84-90）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 BW 說明：頻寬通常設成基頻的一半，FREQ／BW 比決定 Q 值、各諧波相同；ATT 說明：大於 40 dB 通常是硬陷波。官方給的是典型值，作者強調在對得準的前提下盡量窄。兩者不衝突但起點不同：起點可取官方典型值〔官方文件原文（Plane 全參數表 latest 的 `INS_HNTCH_BW`／`INS_HNTCH_ATT` 說明；該頁由 latest 原始碼自動產生，沒有 wiki commit 可標）；是官方給的典型值，不是本專案的建議值；套用前確認韌體與機體〕，縮窄要以濾波後頻譜為依據。
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
  - [Plane 全參數表（latest） #ins-hntch-att](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-att)
- **驗證方式**：看 FCN.CF 與濾波前頻譜峰的偏差；縮窄 BW 後，濾波後頻譜是否出現兩側漏出的殘峰。
- **ASR 註記**：出處：影片 [00:23:04–00:24:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1384s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-37"></a>

#### V2-37 · [00:24:26–00:25:06](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1466s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 24:32–25:10）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：看 IMU spectrogram 時先關掉 notch tracking、放大到幾秒的懸停段；最低頻（作者說約 30 Hz 以下；作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準）的能量是剛體運動，是要保留的訊號。
- **適用條件**：作者的小機；30 Hz 的界線是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：讀圖步驟可以移植。
- **不應直接移植**：「30 Hz 以下」的界線是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準（見 V2-32），大機要另外判斷。
- **4+1 轉譯（方法層次）**：步驟相同；剛體頻段的界線依大機另外判斷，對照 RATE.R。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有提。
- **驗證方式**：看 spectrogram 的懸停段，對照 RATE.R 的低頻內容。
- **ASR 註記**：出處：影片 [00:24:26–00:25:06](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1466s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-38"></a>

#### V2-38 · [00:25:06–00:25:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1506s) · A 機械／動力／量測基礎 · 作者講述的一般原理

- **證據層級**：一般控制原理、作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 25:15–25:45）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：懸停時 spectrogram 應該有一條水平的馬達頻率線，頻率約等於懸停轉速 ÷ 60；不知道懸停轉速，可以用電池電壓 × KV × 懸停油門粗估轉速。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：基頻＝RPM/60 的關係可以移植。
- **不應直接移植**：電壓×KV×油門的估算忽略了負載下的轉速下降，大槳重載時誤差可能更大。QuadPlane 有 ESC 遙測就直接用 ESC.RPM；沒有時，懸停油門看 QTUN.ThH 或 `Q_M_THST_HOVER`。
- **4+1 轉譯（方法層次）**：有 ESC 遙測就直接用 ESC.RPM；沒有時，用 QTUN.ThH 或 `Q_M_THST_HOVER` 只能粗估，大槳重載的誤差大，以頻譜上的水平線為準。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0.35；HIL 內嵌 0.34（build/CubeBlack/processed_defaults.parm:103）；`Q_M_HOVER_LEARN`=2 時懸停學習並存檔（AP_MotorsMulticopter.cpp:136-141、547-553）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有寫基頻＝RPM/60 的換算；Step 7 說學到的 `Q_M_THST_HOVER` 應約在 0.3–0.6。
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：拿 ESC.RPM/60 和 spectrogram 上的水平線比對；參考 QTUN.ThH 與 QTUN.ThO。
- **ASR 註記**：出處：影片 [00:25:06–00:25:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1506s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-39"></a>

#### V2-39 · [00:25:45–00:26:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1545s) · A 機械／動力／量測基礎 · 作者講述的一般原理

- **證據層級**：一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 25:46–26:42，原話近似「blades passing over the arm」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：二葉槳的 2 倍頻通常強、3 倍頻可能很弱；三葉槳則是 3 倍頻強、2 倍頻弱，因為每轉一圈槳葉掠過機臂的次數不同。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：`INS_HNTCH_HMNCS`
- **對 QuadPlane 可移植**：「葉片通過頻率決定哪個倍頻最強」的原理可以移植。
- **不應直接移植**：4+1 的升力槳相對機臂或桁的位置、前推槳相對機身與尾桁的位置都和四軸不同，強弱分布要實測；升力槳與前推槳的葉數也可能不同。
- **4+1 轉譯（方法層次）**：升力槳掠過機臂、前推槳掠過機身或尾桁的次數與幾何都不同，強弱以實測頻譜判斷；兩種槳的葉數也可能不同。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 3（基頻＋2 倍）；RebootRequired（HarmonicNotchFilter.cpp:112-113）。開 multi-source 時預設改為 1（AP_InertialSensor.cpp:1057-1058，只改預設值）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方只說振動多半是轉速的倍數，沒有談葉數和倍頻強弱的關係。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：比較濾波前頻譜在 1×、2×、3×、4× 基頻處的相對峰值。
- **ASR 註記**：出處：影片 [00:25:45–00:26:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1545s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-40"></a>

#### V2-40 · [00:26:45–00:27:30](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1605s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 26:44–27:20，原話近似「sitting right on top」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：打開 notch tracking 後，RPM 陷波設定正確的話，追蹤線會正好疊在基頻、2 倍、3 倍的雜訊線上。
- **適用條件**：RPM 驅動的陷波。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可以移植。
- **不應直接移植**：無。
- **4+1 轉譯（方法層次）**：作法相同；4+1 只看升力馬達的追蹤線。固定翼段的追蹤線應該消失（陷波依低頻規則停用）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有提。
- **驗證方式**：FCN.CF1–CF4 或 FCNS.CF、FCNS.HF 要和 spectrogram 的雜訊線重合；有偏移就查極數與 REF。
- **ASR 註記**：出處：影片 [00:26:45–00:27:30](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1605s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-41"></a>

#### V2-41 · [00:27:30–00:28:51](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1650s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 27:23–28:50）；「約 500 Hz」是作者機子觀察到的頻率，不是設定值，適用條件已標明。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：濾前看到 4 倍頻線時要改看濾後資料：濾後已經被低通壓掉就不加第 4 個陷波，濾後仍明顯才加，因為每多一個陷波都多一點延遲。
- **適用條件**：作者的 8 吋機；4 倍頻約 500 Hz 是作者機子上觀察到的頻率，不是設定值。
- **影片中的 Copter 參數**：`INS_HNTCH_HMNCS`
- **對 QuadPlane 可移植**：「只為濾波後仍殘留的倍頻加陷波」的決策規則可以移植。
- **不應直接移植**：大槳低轉速時，4 倍頻可能只有一兩百 Hz，低通未必壓得掉，結論可能相反。【代理推論】
- **4+1 轉譯（方法層次）**：規則可以用，但大槳的 4 倍頻常常仍在低頻，結論可能和作者相反；以濾波後的殘峰決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 3（基頻＋2 倍）；RebootRequired（HarmonicNotchFilter.cpp:112-113）。開 multi-source 時預設改為 1（AP_InertialSensor.cpp:1057-1058，只改預設值）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有「何時加諧波」的決策規則。
- **驗證方式**：看濾波後頻譜在 4× 基頻處的殘留峰；比較增加諧波前後的 RATE 回應延遲。
- **ASR 註記**：出處：影片 [00:27:30–00:28:51](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1650s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-42"></a>

#### V2-42 · [00:28:51–00:30:10](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1731s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 28:49–30:15，原話近似「not uncommon」）。ASR 的「some your input」推定是 yaw input，條目寫「操控輸入」可以接受。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：即使有 RPM 陷波，濾後仍有基頻與 3 倍頻漏過並不少見：目前設定是用四顆馬達的平均轉速放陷波，重心不正或有操控輸入時各馬達轉速不同，雜訊落在窄陷波兩側就漏掉了。
- **適用條件**：非 multi-source、四軸。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：診斷方法（雜訊漏出 → 檢查各馬達轉速差）可以移植。874611a 非 multi-source 的 MODE 3 確實用平均轉速（AP_Vehicle.cpp:890）。
- **不應直接移植**：4+1 有特殊情況：平均是對所有有轉速遙測的 ESC 取（AP_ESC_Telem.h:90），若前推 ESC 也有遙測，懸停時會把平均拉低。【代理依原始碼推論，待驗證】QuadPlane 重心偏移、或 yaw 用差速時，各升力馬達的轉速差可能更大。
- **4+1 轉譯（方法層次）**：先看各升力馬達的轉速差。4+1 在 874611a 上，平均會含所有回報轉速的 ESC（前推若有回報、懸停時又停轉，會拉低平均），處理方式見 V2-09。偏航靠差速、重心偏、風中懸停，都會讓各馬達轉速差變大。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有這個診斷，但 OPTS 說明提供了解法（multi-source 對每顆馬達各掛陷波）；官方最新參數頁的 `INS_HNTCH_ESCMSK` 可選要用哪些 ESC，874611a 沒有。
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
  - [Plane 全參數表（latest） #ins-hntch-escmsk](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-escmsk)
- **驗證方式**：看懸停段各 Instance ESC.RPM 的離散度；比較 FCNS.CF 與各升力馬達 ESC.RPM/60 的差；看濾波後頻譜在基頻兩側的殘留。
- **ASR 註記**：出處：影片 [00:28:51–00:30:10](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1731s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ASR 的「some your input」推定是 yaw input。

<a id="v2-43"></a>

#### V2-43 · [00:30:10–00:31:02](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1810s) · B 濾波 · 作者講述的一般原理

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 30:17–30:55）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：multi-source 讓每顆馬達各有一組陷波、追蹤自己的轉速，不再只用平均值，所以馬達轉速有差異時也壓得住。
- **適用條件**：有每顆馬達的轉速遙測。
- **影片中的 Copter 參數**：`INS_HNTCH_OPTS`
- **對 QuadPlane 可移植**：可以移植。874611a OPTS bit1 的說明寫到：ESC 模式下會對每顆馬達的轉速各掛一組陷波（HarmonicNotchFilter.cpp:133）。
- **不應直接移植**：874611a 以 `INS_MAX_NOTCHES`=12 當作一組陷波可接的頻率來源上限（AP_InertialSensor_config.h:32、AP_Vehicle.cpp:816、883）；總陷波數（來源數×諧波數，開 double／triple 再加倍）與 CPU 負擔要另查。4+1 若 5 顆 ESC 都有遙測，來源可能是 5 個。【待驗證】補充：初始配置以 Q 馬達遮罩的顆數為準（AP_InertialSensor.cpp:1054），執行中來源變多會擴充，但單一陷波物件的濾波器總數上限 `HAL_HNF_MAX_FILTERS` 為：H7／SITL 54、F7 27、其他（含 CubeBlack 的 F4）24（AP_HAL_Boards.h:333-345；HarmonicNotchFilter.cpp:360-364）。濾波器依「各中心的第 1 諧波 → 各中心的第 2 諧波…」排序，超過上限時，較高諧波的濾波器不會啟用（HarmonicNotchFilter.cpp:369-391）【代理依原始碼推論，待驗證】。
- **4+1 轉譯（方法層次）**：4+1 若前推 ESC 也回報轉速，會多出一組（懸停時是 0 Hz，依低頻規則停用）。Hero（F4）在 4 或 5 個來源×諧波數×複合數下，很容易碰到 24 個濾波器的上限，開之前先算。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0；RebootRequired；bit0 double、1 multi-source、2 loop rate 更新、3 所有 IMU、4 triple、5 RPM 失效用最低頻率、6 quintuple（HarmonicNotchFilter.cpp:131-136）。複合陷波數被夾成 MIN(n,3)，Quintuple 推定等同 Triple（:213）【推論】。 |

- **官方交叉驗證**：一致（consistent）。官方 OPTS 說明：multi-source 在 ESC 模式會對每顆馬達的轉速各掛一組陷波（說明寫的是四顆馬達）。和作者一致。874611a 的實作會收所有曾回報轉速的 ESC，上限 12（AP_ESC_Telem.cpp:84-101），不限四顆。
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
- **驗證方式**：FCN.NF 是否等於預期陷波數；FCN.CF1–CF5 是否各自對應每顆馬達；看 PM.Load。
- **ASR 註記**：出處：影片 [00:30:10–00:31:02](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1810s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-44"></a>

#### V2-44 · [00:31:02–00:31:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1862s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 30:57–31:15）；四分之一是比例關係，依數字政策可以記。另依數字政策把官方交叉驗證欄的官方典型值加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：開 multi-source 之前先把陷波頻寬縮窄（作者四軸用 FREQ 的四分之一），因為陷波數變成四倍，必須變窄延遲才不會失控。
- **適用條件**：四軸，開 multi-source。
- **影片中的 Copter 參數**：`INS_HNTCH_BW`、`INS_HNTCH_FREQ`
- **對 QuadPlane 可移植**：「陷波數增加時要同步縮窄頻寬、控制總延遲」的原則可以移植。
- **不應直接移植**：1/4 這個比例是作者四軸的經驗；來源數不同時（4+1 可能是 4 或 5 個）要重新評估。874611a 說明 FREQ/BW 比決定 Q 值，而且各諧波的 Q 值相同（HarmonicNotchFilter.cpp:78）。
- **4+1 轉譯（方法層次）**：4+1 的來源數（4 或 5）與大機頻率都和作者不同；縮窄以中心頻率對得準為前提，並用 RATE 的延遲驗證。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |
  | `INS_HNTCH_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 80，範圍 10–495（HarmonicNotchFilter.cpp:68-74）；非靜態陷波時是中心頻率的下限。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 BW 說明的典型值是基頻的一半，沒有分是否 multi-source；作者在四軸開 multi-source 時改成四分之一。適用條件不同：官方是一般典型值，作者是 multi-source、四個來源的經驗。不混合：沒開 multi-source 時可以官方典型值起步〔官方文件原文（Plane 全參數表 latest 的 `INS_HNTCH_BW` 說明；該頁沒有 wiki commit 可標）；是官方典型值，不是本專案的建議值；套用前確認韌體與機體〕；開了 multi-source 才依濾波後頻譜與延遲決定要不要縮，縮多少不從影片搬。
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
- **驗證方式**：在 Filter Review 預覽縮窄前後的濾波後頻譜；實飛後比較 RATE.RDes → RATE.R 的延遲。
- **ASR 註記**：出處：影片 [00:31:02–00:31:55](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1862s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-45"></a>

#### V2-45 · [00:31:16–00:32:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1876s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 31:02–31:55 → 31:16–32:05（這段在字幕 31:16，作者稱之為「sneak peek」，recalculate 在 32:02；原起點差 14 秒、結束時刻偏早）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：Filter Review 可以直接改濾波參數，按 recalculate 預覽套用後的效果，不會動到飛機上的參數。
- **適用條件**：已有含濾波前批次資料的 log。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先離線預覽、再寫板子」很適合本專案「寫入前全表備份＋讀回」的流程。
- **不應直接移植**：預覽是用已記錄的濾波前資料重算，預測不了閉迴路行為的改變：濾波改了，PID 回應與振動也會跟著變。【代理註】
- **4+1 轉譯（方法層次）**：很適合本專案：先離線預覽，再走「全表備份 → 寫入 → 讀回」。預覽預測不了閉迴路的變化，寫入後要再飛驗證。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有提 Filter Review 的離線預覽。
- **驗證方式**：把預覽結果和實際改參數後再飛的濾波後頻譜做比對。
- **ASR 註記**：出處：影片 [00:31:16–00:32:05](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1876s)；2026-10-26 第二輪已對原始 ASR 字幕核對。按鈕名 recalculate 在字幕 32:02。

<a id="v2-46"></a>

#### V2-46 · [00:31:40–00:32:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1900s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 31:02–31:55 → 31:40–32:00（原話在字幕 31:40，近似「options equals 6」，原起點差 38 秒）；200 Hz 作者是說「which I think is only」，有保留，作者原意與官方交叉驗證欄都改成作者的印象，不是確定的陳述。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：開 multi-source 時同時開「陷波中心以 loop rate 更新」：追蹤個別馬達的窄陷波需要移動得夠快；作者印象中標準更新率只有約 200 Hz（他自己說不確定）。
- **適用條件**：Copter 的 loop rate。【代理核對 874611a】`update_dynamic_notch_at_specified_rate` 以 `LOOP_RATE` 排程（AP_Vehicle.cpp:639）；不開 bit2 時，要 now−last > 5 ms 才更新（:931）。以 `SCHED_LOOP_RATE`=200（每 5 ms 呼叫一次）推算，實際約每 10 ms 更新一次（約 100 Hz），開 bit2 後變成每次都更新（200 Hz）。【待驗證：millis 抖動】
- **影片中的 Copter 參數**：`INS_HNTCH_OPTS`
- **對 QuadPlane 可移植**：可以移植。874611a 的 bit1＝Multi-Source、bit2＝Update at loop rate，2＋4＝6；不開 loop rate 更新時，更新間隔約 5 ms（AP_Vehicle.cpp:922–936）。
- **不應直接移植**：Copter 的 loop 多為 400 Hz。專案原廠參數與 HIL／SITL 都是 `SCHED_LOOP_RATE`=200（Plane 在 `Q_ENABLE`=1 時預設 300）。依 874611a 原始碼，200 Hz 主迴圈下預設路徑因 >5 ms 的判斷只有約 100 Hz，開 bit2 會變成每圈更新（約 200 Hz），更新率約加倍；這和前一版「bit2 效益可能有限」的推論相反，已更正【代理依原始碼推論，待驗證】。改 OPTS 要重開機。
- **4+1 轉譯（方法層次）**：開 multi-source 並縮窄頻寬時，中心頻率的更新要跟得上轉速變化。大機轉速變化較慢，要不要開 bit2，用 FCN 中心頻率的時間序列判斷；改了要重開機。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SCHED_LOOP_RATE` | 存在 | Hz（`data/S1.json`） | Plane 在 `Q_ENABLE`=1 時預設 300；HIL 內嵌與 SITL t6 層都是 200；RebootRequired（AP_Scheduler.cpp:43-47；ArduPlane/Parameters.cpp:1365-1370）。 |
  | `INS_HNTCH_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0；RebootRequired；bit0 double、1 multi-source、2 loop rate 更新、3 所有 IMU、4 triple、5 RPM 失效用最低頻率、6 quintuple（HarmonicNotchFilter.cpp:131-136）。複合陷波數被夾成 MIN(n,3)，Quintuple 推定等同 Triple（:213）【推論】。 |

- **官方交叉驗證**：一致（consistent）。官方 OPTS 說明：bit2 讓陷波中心以 scheduler loop rate 更新，而不是預設的 200 Hz；和作者的印象一致（作者自己說不確定）。但 874611a 原始碼的預設路徑要 now−last > 5 ms 才更新（AP_Vehicle.cpp:931），在 200 Hz 主迴圈下實際約 100 Hz，和官方文字的 200 Hz 不同【代理依原始碼推論，待驗證：millis 抖動】。QuadPlane 參數頁：QuadPlane 預設 `SCHED_LOOP_RATE` 300，較重的機體提高 loop rate 沒有好處。
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)
- **驗證方式**：看 FCN 訊息裡中心頻率更新的時間間隔與平滑度；看 PM.LR（主迴圈率）。
- **ASR 註記**：出處：影片 [00:31:40–00:32:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1900s)；2026-10-26 第二輪已對原始 ASR 字幕核對。200 Hz 是作者的印象（他自己說不確定）。

<a id="v2-47"></a>

#### V2-47 · [00:31:55–00:33:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1915s) · B 濾波 · 作者示範

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 32:08–33:00，原話近似「further reduce the notch bandwidth」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：multi-source 生效後，每個諧波的追蹤線變成每顆馬達一條；六軸、八軸就是六條、八條，頻寬要再縮窄來壓住延遲。
- **適用條件**：四軸範例。
- **影片中的 Copter 參數**：`INS_HNTCH_BW`
- **對 QuadPlane 可移植**：可以移植。
- **不應直接移植**：4+1 會變成 4 條還是 5 條，取決於前推 ESC 有沒有轉速遙測，影片沒談。
- **4+1 轉譯（方法層次）**：4+1 會是 4 條還是 5 條，取決於前推 ESC 有沒有回報轉速；不要前推那條，就不要讓前推回報轉速（見 V2-09）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有談 Filter Review 上追蹤線的條數；OPTS 說明寫 ESC multi-source 掛在四顆馬達的轉速上。
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
- **驗證方式**：數 Filter Review 上追蹤線的數量；看 FCN.NF。
- **ASR 註記**：出處：影片 [00:31:55–00:33:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1915s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-48"></a>

#### V2-48 · [00:33:00–00:33:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1980s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 33:06–33:50 相符，但原作者原意寫了作者 8 吋機實際設定的 FREQ 值，依數字政策刪掉這個數字（作者原意與「不應直接移植」欄都改成「作者 8 吋機量到的值不適用大槳」）。時間戳差 6 秒，在容許範圍內。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`INS_HNTCH_FREQ` 設在「馬達雜訊開始成為問題」的頻率：錄一段從零油門慢推到懸停的 log，在 spectrogram 上找雜訊開始明顯的頻率；槳越小，這個頻率越高。
- **適用條件**：作者的 8 吋機，RPM 驅動的陷波。
- **影片中的 Copter 參數**：`INS_HNTCH_FREQ`
- **對 QuadPlane 可移植**：量測方法可以移植。874611a 的說明：對非靜態陷波，FREQ 是中心頻率變動的下限（HarmonicNotchFilter.cpp:70）；實際頻率低於 FREQ×`FM_RAT` 時衰減逐漸減弱，低於其 25% 時陷波停用（同檔 306–325）。
- **不應直接移植**：作者 8 吋機量到的值不適用大槳，大槳會低很多。QuadPlane 特有：轉成固定翼後升力馬達停轉、轉速歸零，RPM 陷波會依上述規則自動停用（除非開 OPTS bit5），前推的雜訊要另外處理。【代理依原始碼推論】
- **4+1 轉譯（方法層次）**：用升力馬達從怠速推到懸停的資料，找雜訊開始明顯的頻率；大槳這個頻率會低很多。轉成固定翼後升力馬達停轉，RPM 陷波依低頻規則自動停用（除非 OPTS bit5），前推與氣動振動要另外處理。慢推油門屬於桿量輸入，和官方 Step 9 的無桿量懸停是不同的資料段，要分開記錄。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 80，範圍 10–495（HarmonicNotchFilter.cpp:68-74）；非靜態陷波時是中心頻率的下限。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 FREQ 說明：對非靜態陷波，它是中心頻率變動的下限，而且一定要低於後端陀螺速率的一半；和作者把 FREQ 當「從這裡開始需要陷波」的用法一致。量測方法（從 0 慢推油門到懸停）官方沒有寫。
  - [Plane 全參數表（latest） #ins-hntch-freq](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-freq)
  - [Plane 全參數表（latest） #ins-hntch-fm-rat](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-fm-rat)
- **驗證方式**：對照慢推油門段的 ESC.RPM/60 與 spectrogram 上雜訊出現的位置；看轉換後 FCN.NF 是否降為 0。
- **ASR 註記**：出處：影片 [00:33:00–00:33:52](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=1980s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-49"></a>

#### V2-49 · [00:33:52–00:34:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2032s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 33:52–34:50，原話近似「maybe 10% or so」；10% 是比例做法）；另依數字政策把「不應直接移植」欄的 874611a 預設加註「韌體預設，不是建議值」，官方交叉驗證欄的官方典型值加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：陷波頻寬逐步縮小，直到濾後資料看到馬達雜訊從陷波兩側漏出，再加回一點（作者說約 10%），取仍能壓住雜訊的最小頻寬。
- **適用條件**：RPM 驅動的陷波。
- **影片中的 Copter 參數**：`INS_HNTCH_BW`
- **對 QuadPlane 可移植**：方法可以移植。
- **不應直接移植**：874611a 預設 BW 為 40、FREQ 為 80（韌體預設，不是建議值；BW 是 FREQ 的一半），說明寫典型值是 FREQ 的一半（HarmonicNotchFilter.cpp:78–82）。對大型機，官方建議可考慮 double／triple notch（見 V2-10），作者沒談。
- **4+1 轉譯（方法層次）**：大機可能要在「縮窄單一陷波」和「改用 double／triple」之間取捨，兩者都要用 RATE 的延遲驗證。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方的典型值是基頻的一半；作者是逐步縮窄到兩側漏出、再加回約 10%。不衝突，但起點與目標不同：起點可取官方典型值〔官方文件原文（Plane 全參數表 latest 的 `INS_HNTCH_BW` 說明；該頁沒有 wiki commit 可標）；是官方典型值，不是本專案的建議值；套用前確認韌體與機體〕，縮窄以濾波後頻譜為依據。官方另提 double／triple 適合大機（見 V2-10），作者沒談。
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
  - [Plane 全參數表（latest） #ins-hntch-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts)
- **驗證方式**：每次縮窄後，看 Filter Review 濾波後頻譜在各諧波兩側是否出現殘峰；可以先用 recalculate 預覽（V2-45）。
- **ASR 註記**：出處：影片 [00:33:52–00:34:58](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2032s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「約 10%」已在字幕確認。

<a id="v2-50"></a>

#### V2-50 · [00:34:58–00:36:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2098s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 35:00–36:50，原話近似「RPM data is always going to be better」「nasty tradeoff」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：FFT 把約半秒的 gyro 時間序列轉成頻譜，把高能量的峰交給陷波；解析度要越細就需要越長的資料（作者的例子是 2 Hz 要約半秒），所以陷波永遠落後、做不到 RPM 陷波那麼窄。對付馬達雜訊時，轉速資料一定比較好。
- **適用條件**：2 Hz 解析度的例子。
- **影片中的 Copter 參數**：`INS_HNTCH_MODE`
- **對 QuadPlane 可移植**：原理與取捨可以移植。
- **不應直接移植**：QuadPlane 在轉換與爬升時油門變化大，半秒的落後可能讓 FFT 陷波跟不上【代理推論】；大型機的轉速變化可能比較慢，影響多大要實測。
- **4+1 轉譯（方法層次）**：4+1 的轉換、爬升與陣風時油門變化大，FFT 落後的影響要用 FTN1.PkAvg 對 ESC.RPM/60（有遙測時）的落後量實測；大機轉速變化可能比較慢，影響多大未知。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `WINDOW_SIZE` 說明：視窗越大頻率解析度越好、時間解析度越差；`NUM_FRAMES` 說明：平均幀數降低雜訊與抖動，代價是延遲。這支持作者「用時間換解析度、會落後」的說法；「有轉速就一定用轉速」是作者的結論，官方沒寫。
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
  - [Plane 全參數表（latest） #fft-num-frames](https://ardupilot.org/plane/docs/parameters.html#fft-num-frames)
- **驗證方式**：油門快速變化時，看 FTN1.PkAvg 相對 ESC.RPM/60 落後多少；看加減油門段濾波後頻譜的殘留。
- **ASR 註記**：出處：影片 [00:34:58–00:36:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2098s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-51"></a>

#### V2-51 · [00:36:46–00:37:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2206s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 36:58–37:40，作者說「it's 2025」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：FFT 最適合在已有 RPM 陷波時，用來追蹤和轉速無關的機架共振；沒有轉速時也能用它對付馬達雜訊，但作者認為現在的機子都應該有轉速資料。FFT 參數多，比較難調。
- **適用條件**：作者的觀點。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：分工原則（RPM 管馬達雜訊、FFT 管機架共振）可以移植。
- **不應直接移植**：本專案現況推定沒有 ESC 轉速遙測（原廠為 PWM）。要不要改硬體由使用者決定，不能直接當成前提。
- **4+1 轉譯（方法層次）**：分工原則可以用。本專案推定沒有轉速遙測，要不要加硬體由使用者決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 9 指出有些機體的振動來自機架或飛控安裝座共振，要理解共振來源；沒有指定用 FFT 處理。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：開了 RPM 陷波之後，看濾波後頻譜是否仍有不隨轉速移動的固定峰。
- **ASR 註記**：出處：影片 [00:36:46–00:37:39](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2206s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-52"></a>

#### V2-52 · [00:37:39–00:38:34](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2259s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 37:45–38:35，原話近似「bracketing」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：處理機架共振時，第一組陷波維持 RPM 驅動，用 FFT 驅動第二組；FFT 的最小、最大頻率分別設在共振頻率稍下方與稍上方，把問題頻段框起來。
- **適用條件**：已有 RPM 陷波，log 中有固定的機架共振峰。
- **影片中的 Copter 參數**：`FFT_ENABLE`、`FFT_MAXHZ`、`FFT_MINHZ`、`INS_HNTC2_ENABLE`
- **對 QuadPlane 可移植**：可以移植。874611a 的 post-filter FFT 取樣點，放在「第一個由 FFT 驅動的陷波」之前（AP_InertialSensor.cpp:992–1015）。所以 RPM 陷波放第一組、FFT 陷波放第二組時，FFT 才看得到已經扣掉馬達雜訊的資料；作者的分組方式和程式邏輯一致。【代理依原始碼】
- **不應直接移植**：共振頻率要從本機 log 找；`FFT_MINHZ` 的下限是 20 Hz。
- **4+1 轉譯（方法層次）**：用來處理 4+1 的結構共振。共振頻率與框選範圍從本機的濾波前頻譜找；懸停、轉換、巡航三段都要看，結構模態可能隨空速與負載改變【代理推論】。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `INS_HNTC2_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第二組陷波；欄位與預設和 `INS_HNTCH_*` 相同（同一張參數表，HarmonicNotchFilter.cpp:61-66）。 |
  | `FFT_MAXHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 450，範圍 20–495（AP_GyroFFT.cpp:80-86）。 |
  | `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 50，範圍 20–400（AP_GyroFFT.cpp:72-78）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FFT_OPTIONS` bit0 說明是把 FFT 放在濾波器組之後，`INS_HNTC2_*` 的說明和第一組相同；官方 QuadPlane 頁沒有「RPM 第一組、FFT 第二組」的配置建議。874611a 原始碼支持這個分組順序。
  - [Plane 全參數表（latest） #fft-options](https://ardupilot.org/plane/docs/parameters.html#fft-options)
  - [Plane 全參數表（latest） #ins-hntc2-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-mode)
- **驗證方式**：FTN1.PkAvg 要鎖在共振頻率；第二組的 FCNS.CF 要跟著 FTN1；濾波後的共振峰要下降。
- **ASR 註記**：出處：影片 [00:37:39–00:38:34](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2259s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-53"></a>

#### V2-53 · [00:38:34–00:39:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2314s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 38:40–39:00 相符，這段確實沒提 H7；依數字政策拿掉作者的 FFT 設定數值（作者原意、適用條件、「不應直接移植」「4+1 轉譯」與官方交叉驗證欄都改成「不平均或只平均很少幀」「在 CPU 允許下開到韌體允許的最大視窗」）。作者在 39:41 說之後會講怎麼看 CPU 負載，但整支影片都沒講，所以不補條目。時間戳差 6 秒，在容許範圍內。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：處理機架共振時，作者通常不做 FFT 幀平均，視窗夠大時最多平均很少幾幀；視窗則在 CPU 負載允許下盡量開到最大。
- **適用條件**：用在機架共振（第一組 RPM 陷波、第二組 FFT 陷波）。「開到最大」的前提是作者說的「CPU 負載允許」；這段沒有提 H7（第二輪字幕確認）。作者說之後會講怎麼看 CPU 負載，但整支影片都沒講。
- **影片中的 Copter 參數**：`FFT_NUM_FRAMES`、`FFT_WINDOW_SIZE`
- **對 QuadPlane 可移植**：方法可以參考。
- **不應直接移植**：官方說明：平均幀數能降低雜訊與抖動，代價是延遲；轉速變化快的小機應少平均（AP_GyroFFT.cpp:164）。機架共振的頻率是固定的，平均幾幀可能更穩【代理推論】。作者在 H7 上的大視窗經驗不適用 Hero（F4）（見 V2-27）。`NUM_FRAMES` 與 `WINDOW_SIZE` 都標 RebootRequired（AP_GyroFFT.cpp:167、101）。
- **4+1 轉譯（方法層次）**：結構共振頻率比較固定，平均幀數可以依 FTN1.PkAvg 的抖動決定；Hero 不沿用 H7 的大視窗經驗。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_NUM_FRAMES` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0（不平均），範圍 0–8，RebootRequired（AP_GyroFFT.cpp:162-168）。 |
  | `FFT_WINDOW_SIZE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 H7＝64、其他＝32（AP_GyroFFT.cpp:35-42）；@Range 32–1024，RebootRequired（:96-102）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `NUM_FRAMES` 說明：預設不平均；平均能降低雜訊與抖動、但增加延遲；頻率變化快（例如小機）應少平均。照官方的邏輯，頻率固定的機架共振可以考慮多平均幾幀，和作者不平均或只平均很少幀的習慣不同（作者的前提是視窗夠大）。
  - [Plane 全參數表（latest） #fft-num-frames](https://ardupilot.org/plane/docs/parameters.html#fft-num-frames)
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
- **驗證方式**：看 FTN1.PkAvg 的抖動；看 PM.Load。
- **ASR 註記**：出處：影片 [00:38:34–00:39:46](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2314s)；2026-10-26 第二輪已對原始 ASR 字幕核對。這段沒有提 H7；作者在 39:41 說之後會講怎麼看 CPU 負載，但整支影片都沒講。

<a id="v2-54"></a>

#### V2-54 · [00:39:12–00:39:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2352s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 38:34–39:46 → 39:12–39:44（原話在字幕 39:12，近似「won't see the motor noise」，原起點差 38 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`FFT_OPTIONS` 開「先套 gyro 低通與 RPM 陷波再做 FFT」，讓 FFT 看不到馬達雜訊、高頻也先被壓低，比較容易鎖到低頻的機架共振峰。
- **適用條件**：第一組陷波由 RPM 驅動。
- **影片中的 Copter 參數**：`FFT_OPTIONS`
- **對 QuadPlane 可移植**：可以移植。874611a 的 bit0＝post-filter FFT、bit1＝用 ESC 資料檢查馬達頻率處的雜訊（AP_GyroFFT.cpp:172–173）；FFT 的取樣點另有自己的低通（AP_InertialSensor_Backend.cpp:200–204）。
- **不應直接移植**：取樣點的位置依陷波分組而定（見 V2-52），分組放錯會讓 post-filter 失去作用。
- **4+1 轉譯（方法層次）**：只有在第一組是 RPM 陷波、第二組是 FFT 陷波時才有意義，分組放錯 post-filter 就失效。改了要重開機。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_OPTIONS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0；bit0 post-filter FFT、bit1 用 ESC 資料檢查馬達頻率處的雜訊；RebootRequired（AP_GyroFFT.cpp:170-176）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FFT_OPTIONS` bit0 說明是把 FFT 放在濾波器組之後，和作者用法一致；官方沒有說這樣比較容易鎖到機架共振。874611a：post-filter 的取樣點有自己的低通，截止頻率和 `INS_GYRO_FILTER` 相同（AP_InertialSensor_Backend.cpp:200-204、844）。
  - [Plane 全參數表（latest） #fft-options](https://ardupilot.org/plane/docs/parameters.html#fft-options)
- **驗證方式**：FTN1.PkAvg 不再落在馬達基頻上；與 `FFT_OPTIONS`=0 時比較。
- **ASR 註記**：出處：影片 [00:39:12–00:39:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2352s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-55"></a>

#### V2-55 · [00:40:07–00:40:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2407s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 39:46–40:26 → 40:07–40:26（原話在字幕 40:07，近似「only want to do this if」，原起點差約 21 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：只有 log 裡看到「不是馬達轉速倍數」的強雜訊峰時，才開第二組陷波；沒有就不要開，因為多一組陷波只會多延遲。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：`INS_HNTC2_ENABLE`
- **對 QuadPlane 可移植**：決策規則可以移植。
- **不應直接移植**：沒有數值上的依賴；但 QuadPlane 要分別檢查懸停、轉換與固定翼段。
- **4+1 轉譯（方法層次）**：規則可以用。QuadPlane 要分別檢查懸停、轉換與固定翼段；只在固定翼段出現的峰，不一定該由 VTOL 用的陷波處理。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTC2_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第二組陷波；欄位與預設和 `INS_HNTCH_*` 相同（同一張參數表，HarmonicNotchFilter.cpp:61-66）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 Step 9 要求先判斷振動來源（轉速倍數或結構共振），沒有「沒看到就不開第二組」的規則。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：看濾波後頻譜中有沒有不隨 ESC.RPM 移動的固定峰，以及強度多少。
- **ASR 註記**：出處：影片 [00:40:07–00:40:26](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2407s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-56"></a>

#### V2-56 · [00:40:26–00:41:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2426s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 40:37–41:25，原話近似「no scaling is required」）。ASR 的「fft in hertz」就是 `FFT_MINHZ`；REF 只在兩個 FFT 驅動段出現（本條與 V2-60）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：用 FFT 驅動第二組陷波：模式設成 FFT 驅動；FREQ 設成 FFT 的搜尋下限，讓陷波不低於 FFT 範圍；頻寬先取 FREQ 的一半，之後再試著縮窄；REF 設成不縮放，因為 FFT 的輸出不需要縮放。
- **適用條件**：用於機架共振。
- **影片中的 Copter 參數**：`INS_HNTC2_ENABLE`、`INS_HNTC2_MODE`、`INS_HNTC2_FREQ`、`INS_HNTC2_BW`、`INS_HNTC2_REF`、`FFT_MINHZ`
- **對 QuadPlane 可移植**：可以移植。874611a 中 REF 不為 0 才會動態更新（AP_Vehicle.cpp:852–855）。
- **不應直接移植**：各數值都要以本機的共振頻率為基準。
- **4+1 轉譯（方法層次）**：數值以本機的共振頻率為基準；其餘同 V2-52。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTC2_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第二組陷波；欄位與預設和 `INS_HNTCH_*` 相同（同一張參數表，HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTC2_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_MODE`（同一張參數表）。 |
  | `INS_HNTC2_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_FREQ`（同一張參數表）。 |
  | `INS_HNTC2_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_BW`（同一張參數表）。 |
  | `INS_HNTC2_REF` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_REF`；FFT 分支不乘 REF（AP_Vehicle.cpp:908-909），但 REF=0 仍會停用動態更新（:852-855）。 |
  | `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 50，範圍 20–400（AP_GyroFFT.cpp:72-78）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明支持其中幾點：REF 為 0 停用動態更新、正值啟用；BW 典型值是基頻的一半；FREQ 對非靜態陷波是下限。用 FFT 驅動第二組處理機架共振的整套配置，官方 QuadPlane 頁沒有。
  - [Plane 全參數表（latest） #ins-hntc2-ref](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-ref)
  - [Plane 全參數表（latest） #ins-hntc2-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-mode)
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
  - [Plane 全參數表（latest） #ins-hntch-freq](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-freq)
- **驗證方式**：讀回各值；第二組的 FCNS.CF 不低於 FREQ；濾波後的共振峰降低。
- **ASR 註記**：出處：影片 [00:40:26–00:41:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2426s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ASR 的「fft in hertz」就是 `FFT_MINHZ`。

<a id="v2-57"></a>

#### V2-57 · [00:41:24–00:42:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2484s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 41:24–42:10）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：第二組陷波的 `FM_RAT` 設成讓陷波不會低於 FREQ；諧波只開一個，因為機架共振通常沒有明顯的倍頻，多開只會增加延遲。
- **適用條件**：單一機架共振。
- **影片中的 Copter 參數**：`INS_HNTC2_FM_RAT`、`INS_HNTC2_HMNCS`
- **對 QuadPlane 可移植**：可以移植。874611a 的最低頻率＝FREQ×`FM_RAT`（HarmonicNotchFilter.cpp:184）；官方說明雖然用油門型陷波來描述 `FM_RAT`，程式對所有模式都套用。【代理依原始碼】
- **不應直接移植**：本機的共振有沒有倍頻要看 log。
- **4+1 轉譯（方法層次）**：共振有沒有倍頻看 log 決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTC2_FM_RAT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_FM_RAT`（同一張參數表）。 |
  | `INS_HNTC2_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_HMNCS`（同一張參數表）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 `FM_RAT` 說明只用油門型陷波描述，預設 1.0 表示不低於 FREQ；874611a 程式對所有模式都套用。HMNCS 官方只有位元定義。
  - [Plane 全參數表（latest） #ins-hntc2-fm-rat](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-fm-rat)
  - [Plane 全參數表（latest） #ins-hntc2-hmncs](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-hmncs)
- **驗證方式**：看濾波前頻譜在共振峰的 2 倍頻處是否也有峰。
- **ASR 註記**：出處：影片 [00:41:24–00:42:04](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2484s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-58"></a>

#### V2-58 · [00:42:04–00:43:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2524s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 42:13–42:55，原話近似「three largest Peaks」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：只有一個機架共振時，第二組陷波不開任何選項；有最多三個不同共振時，可以開 multi-source，讓 FFT 對最大的三個峰各放一個陷波。只有一個共振就不要開，因為只會多延遲。
- **適用條件**：FFT 驅動的第二組陷波。
- **影片中的 Copter 參數**：`INS_HNTC2_OPTS`
- **對 QuadPlane 可移植**：可以移植。874611a 的 OPTS 說明寫到：FFT 模式下的 multi-source 會對偵測到的三個雜訊峰各掛一個陷波（HarmonicNotchFilter.cpp:133）。
- **不應直接移植**：本機有幾個共振要實測。
- **4+1 轉譯（方法層次）**：4+1 可能同時有機翼、尾桁等多個模態；先確認有幾個獨立的峰再開。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTC2_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_OPTS`；FFT 模式的 multi-source 追蹤 3 個峰（AP_InertialSensor.cpp:1045-1046）。 |

- **官方交叉驗證**：一致（consistent）。官方 OPTS 說明：FFT 模式的 multi-source 會對偵測到的三個雜訊峰各掛一個陷波；和作者一致。
  - [Plane 全參數表（latest） #ins-hntc2-opts](https://ardupilot.org/plane/docs/parameters.html#ins-hntc2-opts)
- **驗證方式**：看 FTN2（多峰輸出）與第二組 FCN 的各個 CF；濾波後三個共振峰是否都下降。
- **ASR 註記**：出處：影片 [00:42:04–00:43:00](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2524s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-59"></a>

#### V2-59 · [00:43:00–00:44:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2580s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 42:55–44:28 相符（原話近似「only ... if you don't have any RPM data」），依數字政策拿掉作者的 FFT 設定數值（改成「不做幀平均」「在 CPU 允許下開到最大」）；0.8×V×KV÷60 是作者的估算式，保留並在適用條件標為作者經驗式。時間戳差 5 秒，在容許範圍內。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：只有完全沒有轉速資料時，才用 FFT 對付馬達雜訊：MAXHZ 略高於全油門基頻（可用 0.8×電壓×KV÷60 估；作者經驗（Copter 小機），未經官方或本專案驗證，不可當通過判準）；MINHZ 取 log 中馬達雜訊開始出現的最低頻率；不做幀平均，才跟得上轉速變化；`FFT_OPTIONS` 先套低通再做 FFT；視窗在 CPU 允許下盡量大。
- **適用條件**：沒有 RPM 或 ESC 遙測。0.8×電壓×KV÷60 是作者經驗式（Copter 小機，見 V2-24），不是官方公式，未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：`FFT_ENABLE`、`FFT_MAXHZ`、`FFT_MINHZ`、`FFT_NUM_FRAMES`、`FFT_OPTIONS`、`FFT_WINDOW_SIZE`
- **對 QuadPlane 可移植**：參數的設定思路可以移植。
- **不應直接移植**：專案若維持一般 PWM、沒有轉速遙測，這可能是可走的路線，但 Hero（F4）的視窗大小與 CPU 負擔要另外評估。SITL 可以先用 `SIM_VIB_MOT_MAX` 等參數模擬振動來練流程，但得到的數值不能轉用到真機。原始碼補充：這個情境下第一組陷波就是 FFT 驅動的，FFT 視窗位置是 phase 0（排在所有陷波之前，AP_InertialSensor.cpp:1003-1014），沒有 RPM 陷波可以先套；`FFT_OPTIONS`=1 只會讓 FFT 取樣多經過自己那份低通（AP_InertialSensor_Backend.cpp:202-203）。
- **4+1 轉譯（方法層次）**：對本專案（推定沒有轉速遙測）是可行路線之一，和油門型陷波（V2-62）並列評估。QuadPlane 升力馬達的頻率在轉換、爬升時變化大，FFT 落後要實測；Hero（F4）的視窗與 CPU 另外評估。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `FFT_MAXHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 450，範圍 20–495（AP_GyroFFT.cpp:80-86）。 |
  | `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 50，範圍 20–400（AP_GyroFFT.cpp:72-78）。 |
  | `FFT_NUM_FRAMES` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0（不平均），範圍 0–8，RebootRequired（AP_GyroFFT.cpp:162-168）。 |
  | `FFT_OPTIONS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0；bit0 post-filter FFT、bit1 用 ESC 資料檢查馬達頻率處的雜訊；RebootRequired（AP_GyroFFT.cpp:170-176）。 |
  | `FFT_WINDOW_SIZE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 H7＝64、其他＝32（AP_GyroFFT.cpp:35-42）；@Range 32–1024，RebootRequired（:96-102）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 FFT 參數說明支持個別設定（頻率變化快時少平均、OPTIONS bit0、視窗大小與 CPU）；「無轉速時用 FFT 處理馬達雜訊」的程序，官方 QuadPlane 頁沒有。
  - [Plane 全參數表（latest） #fft-enable](https://ardupilot.org/plane/docs/parameters.html#fft-enable)
  - [Plane 全參數表（latest） #fft-num-frames](https://ardupilot.org/plane/docs/parameters.html#fft-num-frames)
  - [Plane 全參數表（latest） #fft-options](https://ardupilot.org/plane/docs/parameters.html#fft-options)
  - [Plane 全參數表（latest） #fft-window-size](https://ardupilot.org/plane/docs/parameters.html#fft-window-size)
- **驗證方式**：看 FTN1.PkAvg 跟隨油門（QTUN.ThO）變化的程度與落後量；看 PM.Load。
- **ASR 註記**：出處：影片 [00:43:00–00:44:24](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2580s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-60"></a>

#### V2-60 · [00:44:24–00:45:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2664s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 44:28–45:47）。「二葉槳 2 或 4」字幕是「two harmonics or ... four harmonics」，指諧波個數，不是 bitmask 值，原 ASR 註記的疑問結案；依數字政策作者原意以「前三個諧波」為主。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：搭配的第一組陷波：模式設成 FFT 驅動、FREQ 等於 `FFT_MINHZ`、頻寬先取 FREQ 的一半、REF 不縮放、`FM_RAT` 讓陷波不低於 FREQ；三葉槳開前三個諧波，二葉槳可能要兩個或四個諧波，看 log 決定。
- **適用條件**：沒有轉速遙測，以 FFT 驅動第一組陷波。
- **影片中的 Copter 參數**：`INS_HNTCH_ENABLE`、`INS_HNTCH_MODE`、`INS_HNTCH_FREQ`、`INS_HNTCH_BW`、`INS_HNTCH_REF`、`INS_HNTCH_FM_RAT`、`INS_HNTCH_HMNCS`
- **對 QuadPlane 可移植**：可以移植。
- **不應直接移植**：二葉槳最強的峰常在 2 倍頻（見 V2-39），FFT 可能把 2 倍頻當成基頻。874611a 有 `FFT_HMNC_FIT`、`FFT_HMNC_PEAK` 處理倍頻關係（AP_GyroFFT.cpp:147–158），作者沒談。【代理註】
- **4+1 轉譯（方法層次）**：升力槳葉數確認後再決定 HMNCS；`FFT_HMNC_FIT`／`HMNC_PEAK` 先用預設（自動），檢查 FCNS.CF 是否落在真正的基頻上。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |
  | `INS_HNTCH_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 80，範圍 10–495（HarmonicNotchFilter.cpp:68-74）；非靜態陷波時是中心頻率的下限。 |
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |
  | `INS_HNTCH_REF` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 0＝停用動態更新、陷波固定在 FREQ（AP_Vehicle.cpp:852-855）；RebootRequired（HarmonicNotchFilter.cpp:115-121）。 |
  | `INS_HNTCH_FM_RAT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 1.0，範圍 0.1–1.0；最低頻率＝FREQ×`FM_RAT`，程式對所有模式都套用（HarmonicNotchFilter.cpp:184）。 |
  | `INS_HNTCH_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 3（基頻＋2 倍）；RebootRequired（HarmonicNotchFilter.cpp:112-113）。開 multi-source 時預設改為 1（AP_InertialSensor.cpp:1057-1058，只改預設值）。 |
  | `FFT_HMNC_FIT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 本步補充（和條目內容直接相關）。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。諧波關係判定門檻；RebootRequired（AP_GyroFFT.cpp:147-153）。 |
  | `FFT_HMNC_PEAK` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 本步補充（和條目內容直接相關）。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。要回報的峰（0＝自動）（AP_GyroFFT.cpp:155-160）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明支持 REF 非 0、BW 典型值為一半；官方 `FFT_HMNC_FIT` 說明：找到諧波關係時一律以較低頻的那個當陷波基頻，可以處理二葉槳 2 倍頻較強的情況，作者沒談。
  - [Plane 全參數表（latest） #ins-hntch-ref](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-ref)
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
  - [Plane 全參數表（latest） #fft-hmnc-fit](https://ardupilot.org/plane/docs/parameters.html#fft-hmnc-fit)
  - [Plane 全參數表（latest） #fft-hmnc-peak](https://ardupilot.org/plane/docs/parameters.html#fft-hmnc-peak)
- **驗證方式**：FCNS.CF 是否對到真正的基頻（對照 ESC.RPM/60 或已知轉速）；看濾波後各倍頻的殘留。
- **ASR 註記**：出處：影片 [00:44:24–00:45:45](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2664s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「二葉槳 2 或 4」指諧波個數，不是 bitmask 值（第一輪留下的疑問已結案）。

<a id="v2-61"></a>

#### V2-61 · [00:45:45–00:46:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2745s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 45:50–46:50，原話近似「always going to end up being slightly wider」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：FFT 驅動陷波的頻寬調法和 RPM 陷波相同：逐步縮到雜訊從兩側漏出，再退一點。FFT 本質上不如轉速精準，所以最後頻寬一定比 RPM 陷波寬，但縮窄仍能明顯減少延遲。
- **適用條件**：FFT 驅動的陷波。
- **影片中的 Copter 參數**：`INS_HNTCH_BW`、`INS_HNTC2_BW`
- **對 QuadPlane 可移植**：可以移植。
- **不應直接移植**：沒有數值。
- **4+1 轉譯（方法層次）**：FFT 驅動的陷波中心本來就比較不準，縮窄的空間比 RPM 陷波小。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。預設 40，範圍 5–250；FREQ／BW 比決定 Q 值、各諧波相同（HarmonicNotchFilter.cpp:76-82）。 |
  | `INS_HNTC2_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | Hz（`data/S1.json`）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_BW`（同一張參數表）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。同 V2-49：官方典型值是基頻的一半，縮窄的程序是作者的。
  - [Plane 全參數表（latest） #ins-hntch-bw](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-bw)
- **驗證方式**：看 Filter Review 的濾波後頻譜與 RATE 的延遲。
- **ASR 註記**：出處：影片 [00:45:45–00:46:49](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2745s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-62"></a>

#### V2-62 · [00:46:49–00:47:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2809s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 46:52–47:35 相符（原話近似「very brittle」），但原作者原意在「飛行高度」後加的「（空氣密度）」是整理者自己的解釋，作者只說 operating altitude，已從作者原意刪掉。時間戳差 3 秒，在容許範圍內。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：固定頻率或依油門縮放的陷波是舊作法，作者不建議：換槳、換馬達、改變作業高度都會改變轉速與油門的關係；機架的製造公差和不同酬載也會讓共振頻率偏移，靜態陷波就會失準。
- **適用條件**：作者的觀點。
- **影片中的 Copter 參數**：`INS_HNTCH_MODE`
- **對 QuadPlane 可移植**：「用實際量到的來源驅動陷波，比用推估的更穩健」這個理由可以移植。
- **不應直接移植**：在 874611a 的 QuadPlane 上，油門型陷波只在 VTOL 模式可用，純固定翼不能用（HarmonicNotchFilter.cpp:125）。非 Heli 機型的 MODE 預設是 1（油門），只開 ENABLE 不改 MODE，就會是油門型。若本專案沒有轉速遙測，油門型可能是過渡選項，但作者不建議，需要權衡。【代理註】
- **4+1 轉譯（方法層次）**：QuadPlane 的油門型追蹤只看升力馬達的推力輸出（AP_Vehicle.cpp:801-837）；酬載、電壓、高度不同時會偏，要實測偏差。874611a 非 Heli 預設 MODE=1，只開 ENABLE 就是油門型，但 REF 預設 0 會讓它固定在 FREQ（`data/S1.md` §0 第 8 點）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0.35；HIL 內嵌 0.34（build/CubeBlack/processed_defaults.parm:103）；`Q_M_HOVER_LEARN`=2 時懸停學習並存檔（AP_MotorsMulticopter.cpp:136-141、547-553）。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說明仍把油門型陷波列為可用模式，並明寫 QuadPlane 在 VTOL 模式可以用、純固定翼不能用；`FM_RAT` 說明也是針對油門型。官方沒有說它過時或不建議，「不建議」是作者的意見。適用條件：官方描述功能可用性，作者是在有轉速遙測可選時的偏好。不混合：本專案若有轉速遙測，依作者偏好用轉速；若沒有，油門型是官方支援的選項，要在油門型與 FFT 之間權衡，由使用者決定。
  - [Plane 全參數表（latest） #ins-hntch-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode)
  - [Plane 全參數表（latest） #ins-hntch-fm-rat](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-fm-rat)
- **驗證方式**：若用油門型：比較 FCNS.CF 與實際 ESC.RPM/60（有遙測時）或頻譜峰，在不同油門、不同高度、不同酬載下的偏差。
- **ASR 註記**：出處：影片 [00:46:49–00:47:44](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2809s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-63"></a>

#### V2-63 · [00:47:44–00:48:28](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2864s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 47:35–48:05，原話近似「durable approach」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者建議第一組陷波由轉速驅動、處理馬達雜訊；log 看得到機架共振時，再用 FFT 驅動第二組。理由是轉速會隨換槳、換馬達、高度自動調整，FFT 會跟著共振頻率變化，這樣的組合比較耐用。
- **適用條件**：有轉速遙測。
- **影片中的 Copter 參數**：`INS_HNTCH_MODE`、`INS_HNTC2_MODE`
- **對 QuadPlane 可移植**：可以移植；分組順序的原始碼理由見 V2-52。
- **不應直接移植**：前提是要有轉速遙測。
- **4+1 轉譯（方法層次）**：前提是升力馬達有轉速遙測：第一組 RPM 陷波（只含升力馬達），第二組 FFT 處理結構共振。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`，ENABLE=0 時子參數隱藏（HarmonicNotchFilter.cpp:61-66）。 |
  | `INS_HNTC2_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 第二組陷波；欄位與預設和 `INS_HNTCH_*` 相同（同一張參數表，HarmonicNotchFilter.cpp:61-66）。 |
  | `FFT_ENABLE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0；`AP_PARAM_FLAG_ENABLE`、RebootRequired（AP_GyroFFT.cpp:64-70）；GyroFFT 只在 `HAL_GYROFFT_ENABLED`（程式空間 >1024 KB）時編入（AP_HAL_Boards.h:210-211）。 |
  | `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。非 Heli 預設 1（油門）；0 固定、1 油門、2 RPM 感測器、3 ESC 遙測、4 Dynamic FFT、5 第二 RPM 感測器（HarmonicNotchFilter.cpp:50-55、123-129）。 |
  | `INS_HNTC2_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | 無 @Units（`data/S1.json` units=null）（`data/S1.json` 只收 INS_HNTCH_ 同名欄位；同一張參數表） | 影片用的 Copter 參數名，Plane 同名（共用函式庫）；原候選參數清單沒列，這裡補查。A8 清單沒有，是因為上層 ENABLE／TYPE 為 0 時被隱藏，不代表韌體沒有。同 `INS_HNTCH_MODE`（同一張參數表）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 9 把振動來源分成轉速倍數與結構／飛控安裝座共振，沒有指定兩組陷波的組合。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：兩組陷波的 FCN／FCNS 要分別對應馬達頻率與共振頻率；看濾波後頻譜。
- **ASR 註記**：出處：影片 [00:47:44–00:48:28](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2864s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-64"></a>

#### V2-64 · [00:48:05–00:48:35](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2885s) · A 機械／動力／量測基礎 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 47:44–48:28 → 48:05–48:35（原話在字幕 48:05，近似「even with multisource」，原起點差 21 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：如果因為沒有轉速資料而用 FFT 處理馬達雜訊，機架共振可能只能用靜態陷波，因為即使開 multi-source，同一套 FFT 通常也無法同時處理兩者；所以設計機體時就要確保有轉速資料。
- **適用條件**：沒有轉速遙測。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「機體設計階段就把轉速遙測納入」的建議可以移植。
- **不應直接移植**：對本專案這是 ESC 與配線的硬體決定（要不要換成支援雙向 DShot 或遙測的 ESC），由使用者決定，知識庫只能列為建議。
- **4+1 轉譯（方法層次）**：列為給使用者的硬體建議；是否更換 ESC 由使用者決定。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_PWM_TYPE` | 存在 | 無 @Units（`data/S1.json` units=null） | 預設 0（Normal PWM）；4–7＝DShot150–1200；RebootRequired（AP_MotorsMulticopter.cpp:88-94）。專案原廠換算檔 Pioneer＝0。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有談設計階段要納入轉速遙測。
- **驗證方式**：硬體確認後，log 中要有 ESC.RPM。
- **ASR 註記**：出處：影片 [00:48:05–00:48:35](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2885s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-65"></a>

#### V2-65 · [00:48:28–00:49:53](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容和字幕 48:37–49:53 相符（原話近似「take it step by step」「minus 50 DB」），但適用條件的 -50 dB 標示不完整，已改成作者經驗門檻、不可當通過判準；另依數字政策把「4+1 轉譯」欄的官方 Step 3 起點與公式加上官方原文標示，「不應直接移植」欄的 874611a 預設加註「韌體預設，不是建議值」。時間戳差 9 秒，在容許範圍內。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：陷波調好後，log 上的馬達雜訊峰應該幾乎消失；接著回頭一小步一小步調高 `INS_GYRO_FILTER`，條件是濾後雜訊峰仍低於約 -50 dB（作者經驗門檻，越低越好）。
- **適用條件**：作者的 Copter 小機（他提到 UL8）；-50 dB 是作者經驗門檻（Copter 小機），未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：`INS_GYRO_FILTER`
- **對 QuadPlane 可移植**：「陷波完成後，再小步推高 gyro 低通」的流程可以移植。
- **不應直接移植**：專案原廠換算檔中 Hero 的 `INS_GYRO_FILTER`=30，Pioneer 沒有列（推定是 874611a 的預設 20，AP_InertialSensor.cpp:70；韌體預設，不是建議值）。大機剛體頻寬低，推高截止的效益可能較小【代理推論】。HIL 的 gyro 是模擬值，這一步只能在真機做。
- **4+1 轉譯（方法層次）**：官方流程以 Step 3 依槳徑的值為起點，並把 `Q_A_RAT_*_FLTD`／FLTT 設成 `INS_GYRO_FILTER` 的一半〔官方文件原文（QuadPlane Tuning Process Step 3，wiki commit `00305d7f49`）；是官方的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體〕。陷波完成後若要推高，每一小步都看濾波後頻譜與 RATE，並同步檢查 FLTD／FLTT 的對應。只在真機做。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz（`data/S1.json`） | Plane 預設 20，範圍 0–256（AP_InertialSensor.cpp:69-71、341-347）；在所有陷波之後套用（AP_InertialSensor_Backend.cpp:250-251）。專案原廠換算檔 Hero＝30、Pioneer 未列。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。同 V2-34。另外官方 Step 10 說 notch 設好之後，D 常可以比預設大很多（10 倍並不少見）；這是官方對「濾波做好之後」的效益描述，和推高低通是兩件事。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：每一步之後看 Filter Review 濾波後頻譜的峰值；比較 RATE.RDes 與 RATE.R；看 PIQR.D、PIQP.D 的高頻成分。
- **ASR 註記**：出處：影片 [00:48:28–00:49:53](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2908s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「-50 dB」已在字幕確認，是作者經驗門檻。

<a id="v2-66"></a>

#### V2-66 · [00:49:53–00:50:21](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2993s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 49:53–50:21，原話近似「motors come down hot」）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：每次調高低通後，懸停時聽聽有沒有振盪聲、降落後摸馬達溫度；有異音或馬達燙，可能是濾波不足，也可能是 PID 的問題，要看 log 找原因。
- **適用條件**：業餘小機的真機試飛。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「每次小步改動後都做安全檢查，並用 log 分辨是濾波還是 PID 的問題」這個流程可以移植。
- **不應直接移植**：摸馬達是業餘小機的作法；12S、22 吋的大機要在確實上鎖、斷電後才能接近，安全程序要另訂。HIL（SimOnHW）沒有真的馬達，這一步只適用於將來的真機。
- **4+1 轉譯（方法層次）**：聽聲音，再加上 log 檢查（RATE、PIQR、PIQP、VIBE、ESC 溫度）。12S 大機要確實上鎖、斷電後才接近，不採用「降落後立刻摸馬達」的作法。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 6 也以目視與聽覺判斷有沒有振盪；Step 10 提醒 QuadPlane 的結構可能讓振盪從外面看不出來，要用 RATE、PIQR、PIQP 檢查。摸馬達溫度官方沒寫。
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：看 ESC.Temp、ESC.MotTemp（有遙測時）；RATE.ROut／POut 有沒有高頻振盪；PIQR／PIQP 的 D 項；VIBE。
- **ASR 註記**：出處：影片 [00:49:53–00:50:21](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=2993s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v2-67"></a>

#### V2-67 · [00:50:21–00:51:48](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=3021s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 50:30–50:50，原話近似「strong foundation」；之後到片尾是宣傳）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：濾波調好是下一集 rate（acro）PID 調參的基礎：先完成濾波，再調 rate PID。
- **適用條件**：作者系列課程的順序。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先濾波、後 rate PID」的順序可以移植到 QuadPlane 的 `Q_A_RAT_*` 調參。
- **不應直接移植**：無。
- **4+1 轉譯（方法層次）**：依官方：先做 Step 6 讓機體能穩定懸停，再做濾波，最後依 Step 10 調 `Q_A_RAT_RLL`／PIT（D 先、P 後、I 跟著 P）。調 rate 時看 PIQR／PIQP／PIQY 與 RATE。874611a 的 QAUTOTUNE 只有 SITL 編入，HIL 板上沒有（`data/S1.md` §0 第 2 點）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad（`data/S1.json`） | 函式庫預設 0.135，Plane 覆寫 0.25（ArduPlane/quadplane.cpp:581-590）；HIL 內嵌 0.2（processed_defaults.parm:76）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad（`data/S1.json`） | 函式庫預設 0.135，Plane 覆寫 0.25；HIL 內嵌 0.3（processed_defaults.parm:73）。 |
  | `Q_A_RAT_YAW_P` | 存在 | s/rad（`data/S1.json`） | 函式庫預設 0.18（Plane 未覆寫）；HIL 內嵌 2.0（processed_defaults.parm:79）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 QuadPlane 流程也是 Step 9 notch → Step 10 rate 手調，Step 10 開頭要求確認 notch 已設好；概觀頁說濾波先最佳化，D 項才能調到最好，但很多情況下只調 P 也能有合理表現。差異：官方在 notch 之前已有 Step 6 的初步調整（振盪就把 rate P／I／D 減半，直到懸停不振盪）。
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)
- **驗證方式**：濾波設定定案（讀回、記錄）之後，才開始比較 PIQR／PIQP／PIQY 與 RATE.RDes 對 RATE.R。
- **ASR 註記**：出處：影片 [00:50:21–00:51:48](https://www.youtube.com/watch?v=qiA7bCsXBFg&t=3021s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="video-3"></a>

## 5. 影片 3｜PIDs

- 標題：Part 3 - PIDs: Complete ArduPilot Tuning Guide (ArduCopter)
- URL：<https://www.youtube.com/watch?v=9laDDE3tv-g>　頻道：Chris Rosser　發布：2025-03-18　長度：34:09（2049 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 49 條；官方對照：一致 12、部分 27、衝突 4、未涵蓋 6
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內讀播放器自己載入的英文 ASR 字幕（kind=asr、v=9laDDE3tv-g，870 段，最後一段在 34:04，涵蓋整支 34:09；播放時沒有插播廣告），對 49 條逐條比對原始 ASR（不是對轉述筆記）：通過 33、已修正 16、剔除 0；沒有發現漏收的主題。字幕只在頁內讀，沒有存檔，核完已刪除頁內變數並關閉分頁。修正包括 8 條時間戳（起點或結束點偏差超過 15 秒）、2 條類型（V3-17、V3-48 改為作者意見）、作者原意的語氣與出處（V3-02、V3-03），以及數字政策（作者的傾角上限設定值不記、作者的推力裕度 k＝0.8 標成作者取值、官方數字加上官方原文標示、候選表的韌體預設補上檔名:行號）。

### 影片摘要

Chris Rosser「Complete ArduPilot Tuning Guide」系列第 3 集，對象是 ArduCopter 多旋翼。內容依序是：ArduPilot 的串級 PID 架構與「由內而外」調參；作者對自動調參的看法（小機夠用、大機常不理想，主張有系統的手動調參）；rate PID 方塊圖與 FF、`D_FF`、P、I、D 各項的作用；P:D 平衡；作者建議的調參順序 D→P→I→`D_FF`→FF；調參飛行作法（Stabilize 懸停、三軸急促小幅擺動、回中握桿）；用 ArduPilot WebTools 的 PID Review 以時序圖與步階響應判讀 P:D；振盪排除（D 自激、濾波延遲）；P、I、D 等比放大找上限再退回；I 與 yaw 軸的作法；大機可用 `D_FF`（本片不教）；姿態 P、Accel Max、最大傾角的推力裕度算法與設定。對本專案的 4+1 QuadPlane：方法多半可移植，但參數單位（cdeg→deg）、預設值、Q 模式的固定翼舵面與角度限制、官方 QuadPlane 流程（先 notch、D 先 P 後、I 跟著 P、rate FF 為 0）都有差異，逐條見 entries。2026-10-26 第二輪對原始 ASR 字幕另確認了幾件事：作者對自動調參的說法泛指「幾種」自動調參腳本（複數，沒有指名 Lua QuickTune 或 AutoTune），而且是一般陳述，不是他的個人經驗（[V3-02](#v3-02)）；04:31 的原話證實作者的概念圖是對實際角速率微分，和 874611a 對誤差微分的衝突判定照舊（[V3-06](#v3-06)）；作者確實說重力造成的阻力和垂直速度成正比，「物理上不準」的批註成立（[V3-13](#v3-13)）；作者建議調 P:D 時只動 P（18:51，是口頭建議，不是可核對的實機示範），和字面上的 D→P 順序不完全一致（[V3-15](#v3-15)）；Stabilize／AltHold 沒有誤聽、Mission Planner 的操作是 unlock 不是 unlink（[V3-17](#v3-17)、[V3-26](#v3-26)）；yaw 誤差濾波是「可能」語氣，「減少濾波＝提高截止頻率」仍是整理者推論（[V3-36](#v3-36)）；Loiter 傾角上限要「和 `ANGLE_MAX` 相同」是作者自己說的，而且是用 centidegree 形式唸出來，和 Copter `LOIT_ANG_MAX` 的 deg、0–45 確實衝突，依數字政策不記這個數值（[V3-48](#v3-48)）。作者把「小機」界定為約 8 吋槳以下的出處在 26:36 與 29:48；「時序圖和步階響應是同一份資訊」的原話在 18:26–18:42。機型（4+1）與實機韌體版本影片解決不了（影片是 ArduCopter，作者沒提韌體版本），仍待使用者確認。

### 未能取得／付費課程內容（照實寫，不補寫）

- 逐字字幕依著作權規則沒有存檔。第一輪只對照前一代理的繁中轉述筆記（約 10 秒粒度，筆記已不保留）。2026-10-26 第二輪改在內建瀏覽器頁內讀播放器自己載入的原始 ASR 字幕（870 段，最後一段在 34:04，涵蓋整支影片），對 V3 全部 49 條逐條核對；字幕只在頁內讀，核完已刪除頁內變數並關閉分頁，仍然沒有存檔。
- 只有自動產生（ASR）字幕，沒有人工字幕。第一輪留下的 ASR 疑點都已在第二輪對原始 ASR 釐清：[V3-48](#v3-48) 的 Loiter 傾角上限是作者自己用 centidegree 形式唸的（不是轉述時混淆）、[V3-17](#v3-17) 的 Stabilize／AltHold 沒有誤聽、[V3-26](#v3-26) 是 unlock（不是 unlink），見各條 ASR 註記。
- 影片畫面沒有看：方塊圖、PID Review 圖表、Mission Planner 介面的實際內容只能依作者口述轉述。
- 作者的付費課程（AOS RC）與 Patreon PDF 指南無法取得；作者說放在課程的 `D_FF` 調法、PID 濾波器調法、FF 調參、Accel Max 計算方法，本知識庫都沒有內容。
- 系列第 2 集（陀螺濾波）與下一集（垂直控制器）不在本檔範圍；說明欄連結（含 WebTools PID Review）沒有開啟查證，PID Review 能否讀 ArduPlane 的 PIQx 未確認。
- 官方對照只用了本 workflow 已存檔的 5 個頁面（QuadPlane VTOL Tuning Overview、Tuning Process Instructions、QuadPlane Parameter setup、Transitions、Complete Parameter List）；quicktune、qautotune-mode、notch filtering 等子頁沒有讀。
- 宣傳段：不是純宣傳片：主體是完整的教學內容。但片頭（約 0:00–0:39）與片尾（約 33:13–34:09）在宣傳 Patreon PDF 與付費課程，且多個大機進階主題被明說留到付費課程。

### 條目

數字標示（2026-10-26 起，本節一體適用）：候選參數表與各欄寫的 874611a「預設」「範圍」「常數」都是韌體預設（附檔名:行號；表中標〔韌體預設〕，沒有標的也一樣），不是建議值。〔官方原文〕＝官方文件原文：頁面附在標示裡或同條「官方交叉驗證」的連結，wiki commit 是 Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`；全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，標〔官方原文，全參數表〕，以擷取日 2026-10-26 的 latest 頁為準（見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。官方數字都是官方給的起點、公式或典型值，不是本專案的建議值，套用前要確認目標韌體版本與機體。作者設定的 PID／濾波／限制數值不記，只記做法與比例關係（例如 ÷1.1、×1.1、退回一到兩成是作者的步進做法，不是設定值）；作者用來估算或判讀的取值（例如 [V3-45](#v3-45) 的推力裕度 k＝0.8）標「作者取值」，未經官方或本專案驗證，不可當通過判準。本知識庫不提出本專案建議值。單位欄的 `data/S1.json`／`data/S2.json` 與註記裡的 `data/S1.md`／`data/S2.md` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v3-01"></a>

#### V3-01 · [00:01:31–00:02:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=91s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:29–02:05；「最底層＝rate」對應作者在 03:04 說 rate 是第一個要調的控制器）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：ArduPilot 用串級 PID 依序控制位置、速度、加速度、角度、角速率；每層都調好，自主飛行才會好。調參要從最底層往上做，底層表現不好，上層就調不起來。
- **適用條件**：作者講的是 ArduCopter；沒有限定機型大小。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：由內而外的順序可以直接沿用。874611a 的 QuadPlane 在 Q 模式用同一套 AC_AttitudeControl_Multi／AC_PosControl，順序是：先 `Q_A_RAT_*`，再 `Q_A_ANG_*`，再垂直 `Q_P_D_*`，最後水平 `Q_P_NE_*`。
- **不應直接移植**：QuadPlane 另有固定翼迴路（`RLL_RATE_*`、`PTCH_RATE_*`）與轉換，不在 Copter 的串級裡，順序要另外排。QSTABILIZE 中固定翼舵面也在同時穩定（mode_qstabilize.cpp:66-67），所以 Q 模式的內迴圈不是純多旋翼。
- **4+1 轉譯（方法層次）**：4+1 在 Q 模式的最內層是 `Q_A_RAT_*`（四顆升力馬達的差速與反扭矩），但 874611a 在 QSTABILIZE／QHOVER 也讓固定翼舵面追同一個角速率目標（Attitude.cpp:155-187、218-241），所以內層響應是「升力馬達＋舵面」的合成：懸停空速近零時舵面貢獻小，有風或前推作用時會變大。建議主線：先依官方 Step 1–4 讓推力線性化、濾波與角加速度上限初值到位 → rate 迴圈無振盪 → QHOVER 讓 hover learn 收斂、初設垂直加速度 → notch → 細調 rate roll／pitch（再 yaw）→ angle → 垂直速度／位置 → 水平（QLOITER）。固定翼迴圈（`RLL_RATE_*`、`PTCH_RATE_*`、TECS）與轉換是另一條線，Q 模式評估通過（官方 Step 11）才排轉換飛行。要先用 Log 驗證：外層表現差時，同時段內層是否飽和（PIQx.Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，只在有啟用電流限制時當參考，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_ANG_RLL_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（AC_AttitudeControl.cpp:65）〔韌體預設〕；`ACC_MAX`≠0 時用 `sqrt_controller`；實際值乘 `angle_P_scale`（`THR_G_BOOST`、轉換 POSITION1）。 |
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（誤差 m/s² → 正規化油門） | Plane 預設 0.03（AC_PosControl.cpp:18）〔韌體預設〕；4.6 舊名 `Q_P_ACCZ_P`，×0.1（AC_PosControl.cpp:1879-1891）。 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（m/s → m/s²） | Plane 預設 5.0（AC_PosControl.cpp:14）〔韌體預設〕；舊名 `Q_P_VELZ_P`，×1。 |
  | `Q_P_NE_VEL_P` | 存在 | 無 @Units（m/s → m/s²） | Plane 預設 0.7（AC_PosControl.cpp:25）〔韌體預設〕；舊名 `Q_P_VELXY_P`，×1。 |
  | `RLL_RATE_P` | 存在 | 無 @Units | 補充（不在原 candidate）：固定翼滾轉角速率 PID；VTOL 模式中舵面以 Q 角速率目標驅動，固定翼積分慢慢衰減（Attitude.cpp:155-176）。 |
  | `PTCH_RATE_P` | 存在 | 無 @Units | 補充：固定翼俯仰角速率 PID；同上。874611a 預設 0.04，低於 @Range 下限 0.08（[`data/S2.md`](./data/S2.md) 陷阱 G7）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。概觀頁的建議順序與作者的「由內而外」一致。但官方詳細流程不是嚴格由內而外：rate 迴圈在 Step 6 只要求「無振盪」，接著 Step 7 就先測 QHOVER、讓懸停推力學習收斂並初設垂直加速度迴圈，Step 9 做 notch，Step 10 才細調 rate。也就是「先穩定 → 初設垂直 → 濾波 → 細調 rate」。官方沒有把 `Q_P_NE_*` 列成調參步驟（概觀頁說 QLOITER 常常不用調）。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（「Normally, it's best」語氣：先在 QSTABILIZE 調 Rate Roll/Pitch P → QHOVER 調高度 → QLOITER（常常不用調）→ Auto 航點）
  - [QuadPlane Tuning Process #tuning-process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#tuning-process)（Step 5–13 的實際順序：Step 6 先求 rate 無振盪 → Step 7 QHOVER＋hover learn＋依 `Q_M_THST_HOVER` 初設 `Q_P_D_ACC_P/I` → Step 9 notch → Step 10 手調 roll/pitch rate → Step 11 評估 → Step 12 自動調參 → Step 13 輸入整形）
- **驗證方式**：評估外層之前，先確認內層追蹤：RATE.RDes 對 RATE.R（P、Y 軸同理），以及 PIQR/PIQP/PIQY 的 Tar 對 Act。內層追蹤好之後才看 ANG.DesRoll 對 ANG.Roll，再看 PSCD（TVD/VD、TAD/AD）與 PIQA。外層表現差時，先查同一時段內層有沒有誤差或飽和（PIQx.Flags bit0＝LIMIT）。
- **ASR 註記**：出處：影片 [00:01:31–00:02:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=91s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-02"></a>

#### V3-02 · [00:02:12–00:02:35](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 03:02 → 02:35（02:35 起是下一條 V3-03 的內容，原結束點多 27 秒）；作者原意刪掉「（作者的個人經驗）」——原話是複數的 scripts、一般陳述語氣，沒有說是他的個人經驗；「可能」對應原話的 can be，保留。適用條件改成泛指多種自動調參工具，並把作者界定「小機」的出處時間更正為 26:36、29:48（原寫 25:57、29:34）；「不應直接移植」與官方交叉驗證欄同步改寫。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者認為 ArduPilot 的幾種自動調參工具對小型業餘機通常能找到可用的 rate／angle 增益；但對反應慢的大機常給出次佳結果，少數情況甚至危險到飛不了。
- **適用條件**：對象是多旋翼。作者說的是 ArduPilot 的『幾種』自動調參腳本（複數，沒有指名是哪一種）；他把「小機」界定為約 8 吋槳以下，是在 26:36 與 29:48。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「大機不要盲信自動調參、一定要看 log 驗收」的態度可以移植。QuadPlane 有 QAUTOTUNE 模式（mode_qautotune.cpp）。
- **不應直接移植**：這是作者的看法，不是官方要求，也不能據此推論 QAUTOTUNE 在 QuadPlane 上一定不好。本專案兩型機（22 吋、15 吋升力槳）都屬作者說的大機。在 HIL 跑 QAUTOTUNE 等於大量寫參數加上解鎖飛行，依 CLAUDE#1、#4 每次都要當次同意並先做全表備份。SITL／HIL 得到的是 S1d 機體模型的增益，不是真機增益。
- **4+1 轉譯（方法層次）**：大型 4+1 的作法：把自動調參當成 SITL 上的「候選增益產生器」與交叉檢查，不當驗收標準。先完成官方 Step 1–10 的手動部分；在 SITL 用同一疊層跑 QAUTOTUNE（只有 SITL 有）或 QUICKTUNE，記下全表差異；HIL 板只有 QUICKTUNE 可用，要用時每次寫參數與解鎖都當次同意並先全表備份。大槳升力馬達響應慢，自動調參的振盪判定（QUICKTUNE 看 SRate、QAUTOTUNE 看回彈）可能被馬達延遲或模擬雜訊誤導；結果一律用 PIQx 步階響應、Flags、RATE 殘振驗收。QAUTOTUNE 的 run() 也跑 `stabilize_roll`/pitch，量到的是升力馬達＋舵面的合成響應。S1d 模型上得到的增益只代表模型。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_AUTOTUNE_AXES` | 存在 | bitmask（無單位） | 預設 7（bit0 Roll、1 Pitch、2 Yaw、3 YawD）；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `Q_AUTOTUNE_AGGR` | 存在 | 無單位 | 預設 0.075；程式實際夾在 0.05–0.2；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `Q_AUTOTUNE_MIN_D` | 存在 | 無單位 | 預設 0.0005；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `Q_AUTOTUNE_GMBK` | 存在 | 無單位（比例） | 預設 0.25：調完把 P、D 打折；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `QWIK_ENABLE` | 存在 | 無單位（0/1） | 補充：C++ 內建 QUICKTUNE（`AP_QUICKTUNE_ENABLED`＝`HAL_QUADPLANE_ENABLED`，ArduPlane/mode.h:16-17），兩份 HIL 板映像都有；子參數 `QWIK_*` 因 ENABLE＝0 未出現在 A8 清單（`AP_PARAM_FLAG_ENABLE`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也對自動調參有保留：沒先手調就自動調參可能不穩到墜機。但官方的理由是前置條件（陀螺雜訊、`Q_M_THST_EXPO`、機架或減振太軟、ESC 非線性、`Q_M_SPIN_MIN` 太低、槳／馬達過載），不是以機體大小區分；官方也說自動調參通常能改善調參。874611a 事實：QAUTOTUNE 只有 SITL 編入（ArduPlane/qautotune.h:10-12），HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式；板上可用的是內建 C++ QUICKTUNE（AP_Quicktune，`QWIK_*`），874611a 只在 QHOVER、QLOITER、GUIDED 支援（ArduPlane/mode.h:396-397、785-786、820-821）。作者泛指多種自動調參工具（原話是複數，沒有指名）；其中 Lua QuickTune，官方說 4.6 起已整合進韌體。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（不建議直接跳到自動調參；多數 QuadPlane 要先手調 roll／pitch，直接自動調參可能不穩到墜機）
  - [QuadPlane Tuning Process #step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning)（前提：看起來夠穩、電池撐得完；兩種方法：QUICKTUNE；QAUTOTUNE「no longer the recommended method」且多數韌體沒編入）
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（一次一軸、單軸約 5–8 分鐘、垂直飛行電量不足 8 分鐘不建議〔官方原文，wiki commit `00305d7f49`〕；失敗原因清單）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（可改用 QUICKTUNE 自動調 rate 參數）
- **驗證方式**：在 SITL 用同一份疊層分別跑 QAUTOTUNE 與手動流程。比較兩者的增益（全表 diff）、PIQR/PIQP 的步階響應（過衝、上升時間）、激勵時段 RATE.R−RATE.RDes 的 RMS。另外看 QAUTOTUNE 的 log（ATUN 類訊息名稱待依 874611a AC_AutoTune 核對），確認有沒有撞到增益上下限。
- **ASR 註記**：出處：影片 [00:02:12–00:02:35](https://www.youtube.com/watch?v=9laDDE3tv-g&t=132s)；2026-10-26 第二輪已對原始 ASR 字幕核對：原話是「a couple of different autotuning scripts」（複數），泛指多種自動調參工具，沒有指名是 Lua QuickTune 還是內建 AutoTune。

<a id="v3-03"></a>

#### V3-03 · [00:02:35–00:03:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=155s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 02:12 → 02:35（這段從字幕 02:35 才開始，原起點早 23 秒，超過 15 秒容許範圍）；作者原意補上原話的 always 語氣（「一定」比自動調參好），方向和舊轉述相同。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者主張有系統的手動調參『一定』比自動調參好，理由是人能從 log 讀到更多資訊，也能調整自動調參不碰的參數（作者沒有列出是哪些）。
- **適用條件**：作者沒有說明適用條件，只拿來和 autotune 對比。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：以 log 為主的手動流程可以照搬到 QuadPlane。
- **不應直接移植**：autotune 會動哪些參數，要看 874611a 的 AC_AutoTune／QAUTOTUNE 實作，不能直接套用作者對 Copter 版的印象。
- **4+1 轉譯（方法層次）**：對 4+1 的分工建議：自動調參（若用）只負責 rate／angle 增益；手動流程負責它碰不到的部分——推力線性化（`Q_M_THST_EXPO`、`Q_M_BAT_VOLT_*`）、陀螺低通與陷波、垂直加速度／速度／位置迴路、輸入整形手感、yaw bias（官方 Step 8：看 RATE.YOut，屬機構問題，不是增益問題）。4+1 另有 Q 模式中的固定翼舵面參與、轉換 POSITION1 段依空速內插 angle P，這些都不在 Q 自動調參範圍，要靠 log 另外檢查。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_AUTOTUNE_AXES` | 存在 | bitmask（無單位） | 預設 7（bit0 Roll、1 Pitch、2 Yaw、3 YawD）；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `Q_AUTOTUNE_GMBK` | 存在 | 無單位（比例） | 預設 0.25：調完把 P、D 打折；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `QWIK_ENABLE` | 存在 | 無單位（0/1） | 補充：板上可用的自動調參是 QUICKTUNE（不是 QAUTOTUNE）。 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 補充：官方 Step 13：QAUTOTUNE 會改、QUICKTUNE 不改。 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:604）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_R_MAX`（cdeg/s²，×0.01）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方立場是「先手調，再視需要自動調參，自動調參通常能再改善」，不是「手調優於自動調參」；兩者都把手調放在前面。誰會動哪些參數：官方 Step 13 說 QAUTOTUNE 會設 `Q_A_ACC_*_MAX`，QUICKTUNE 不設；874611a 原始碼可見 QUICKTUNE 依序調三軸 rate 的 D 再 P（AP_Quicktune.cpp:428-437），I 依 `QWIK_RP_PI_RATIO`／`QWIK_Y_PI_RATIO` 跟著 P 設（:80-92、445-459），`QWIK_AUTO_FILTER` 依 `INS_GYRO_FILTER` 設 FLTT／FLTD（:94-99、362-363），並設 SMAX（:251-256）。QAUTOTUNE 的完整寫入清單本知識庫未逐行確認。兩者都不碰 `INS_GYRO_FILTER`、陷波、`Q_M_THST_*`、`Q_P_*`（垂直／水平位置控制）、`Q_A_INPUT_TC`。
  - [QuadPlane Tuning Process #step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning)（預設值或好的手調常常已足夠；「autotuning can usually improve the tune」——ArduPilot Wiki, Tuning Process Instructions, Step 12）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（QAUTOTUNE 會把 `Q_A_ACC_P/R/Y_MAX` 設成量測到的最大值；Quick VTOL Tune 不改它們）
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（成功跡象：`Q_A_ANG_PIT_P`／`RLL_P` 上升、`Q_A_RAT_PIT_D`／`RLL_D` 大於 `Q_AUTOTUNE_MIN_D`）
- **驗證方式**：讀 874611a 的 AC_AutoTune 原始碼，列出 QAUTOTUNE 會寫入的參數（rate P/I/D、angle P、`ACC_MAX`、濾波器等，待查），和手動流程能調的參數做差集。
- **ASR 註記**：出處：影片 [00:02:35–00:03:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=155s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-04"></a>

#### V3-04 · [00:03:17–00:03:58](https://www.youtube.com/watch?v=9laDDE3tv-g&t=197s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 04:54 → 03:58（兩個輸入與目標來源講在字幕 03:22–03:58；04:54 是整段方塊圖的結尾，對這一條多了 56 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：rate 控制器有兩個輸入：目標角速率，和 IMU 陀螺量到的實際角速率。目標在 Acro 模式來自搖桿，其他模式多半由 angle 控制器算出。
- **適用條件**：Copter 的一般架構，作者沒有另外加條件。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的 Q 模式同構：QACRO 的目標來自搖桿（`Q_ACRO_*_RATE`），QSTABILIZE/QHOVER/QLOITER 的目標來自 angle 控制器。
- **不應直接移植**：QuadPlane 在 Q 模式的姿態目標還受固定翼角度限制影響（見 V3-47）。【本專案工程建議】QACRO 在 4+1 大機上手飛風險高，不建議拿來做調參飛行。
- **4+1 轉譯（方法層次）**：4+1 的 Q 模式同構：QSTABILIZE／QHOVER／QLOITER 的角速率目標來自 angle 控制器（再經 `Q_A_INPUT_TC`、`Q_A_ACC_*_MAX` 輸入整形）。差別：(1) QSTABILIZE／QHOVER 的 roll／pitch 角度目標預設受固定翼角度限制（`Q_OPTIONS` bit14 例外）；(2) 舵面也追同一個角速率目標，RATE.R 是升力馬達與舵面合力的結果；(3) 「實際角速率」是陀螺經陷波再經低通後的值，HIL／SITL 的陀螺是模擬 IMU。調參飛行用 QSTABILIZE／QHOVER，不用 QACRO。要先用 Log 驗證：RATE（主迴圈速率、deg/s）與 PIQR（ATT 速率、rad/s）單位與速率不同，比對前先換算並以 TimeUS 內插。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_ACRO_RLL_RATE` | 存在 | deg/s | QACRO 滿桿角速率，預設 360（quadplane.cpp:358-365）。 |
  | `Q_ACRO_PIT_RATE` | 存在 | deg/s | QACRO 滿桿角速率，預設 180（quadplane.cpp:367-374）。 |
  | `Q_ACRO_YAW_RATE` | 存在 | deg/s | QACRO 滿桿角速率，預設 90（quadplane.cpp:376-383）。 |

- **官方交叉驗證**：一致（consistent）。官方描述的串級結構與作者一致。QACRO 的目標來源，官方 QuadPlane 調參頁沒有說明；874611a 有 `Q_ACRO_RLL/PIT/YAW_RATE`（滿桿角速率，quadplane.cpp:358-383）。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（Q_A_RAT_RLL_x／PIT_x 把期望角速率轉成馬達輸出；`Q_A_ANG_RLL_P`／`PIT_P` 把期望角度轉成期望角速率，再送 rate 控制器）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（`Q_A_ANG_YAW_P` 輸出角速率需求；`Q_A_RAT_YAW_P` 作用在需求與實際角速率之差）
  - [Plane 全參數表（latest） #q-a-rat-rll-p-roll-axis-rate-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-p-roll-axis-rate-controller-p-gain)
- **驗證方式**：對照 RATE.RDes/PDes/YDes 與 RATE.R/P/Y，以及 PIQR.Tar 與 PIQR.Act。兩組記的是同一個量，但記錄速率不同：874611a 在 VTOL 馬達運轉時以主迴圈速率記 RATE、ANG（quadplane.cpp:1815-1825），PIQR 的速率則由 `LOG_BITMASK` 決定（Plane.cpp:269-316）。
- **ASR 註記**：出處：影片 [00:03:17–00:03:58](https://www.youtube.com/watch?v=9laDDE3tv-g&t=197s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-05"></a>

#### V3-05 · [00:04:04–00:04:54](https://www.youtube.com/watch?v=9laDDE3tv-g&t=244s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 03:17 → 04:04（五項是在字幕 04:04–04:56 逐項列出，原話說各項相加後送進 motor mixer；原起點早 47 秒）；內容忠實。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者的 rate PID 方塊圖：FF（看目標）、`D_FF`（看目標的時間導數）、P（看誤差）、I（看誤差的積分）、D（看實際角速率的時間導數）各乘增益後相加，送進 motor mixer。
- **適用條件**：作者畫的是概念方塊圖。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_I`、`ATC_RAT_RLL_D`、`ATC_RAT_RLL_FF`、`ATC_RAT_RLL_D_FF`
- **對 QuadPlane 可移植**：874611a 的結構相同：`AC_PID`::`update_all` 回傳 P+I+D（AC_PID.cpp:310）；FF＋DFF 由 `get_ff`() 另外經 `set_roll_ff` 送進 mixer（AC_PID.cpp:368-371；AC_AttitudeControl_Multi.cpp:474）。
- **不應直接移植**：874611a 的 P、D 還會乘上 SMAX slew limiter 的 Dmod，並可能被 PDMX 限幅（AC_PID.cpp:273-295），作者的示意圖沒有這兩樣。QuadPlane 預設 `Q_A_RAT_*_SMAX`＝50（quadplane.cpp:585-590），所以振盪可能先表現成 Dmod 下降，而不是明顯的波形。
- **4+1 轉譯（方法層次）**：4+1（升力馬達不傾轉）：官方說 rate FF 在非 tailsitter、非傾轉時為 0，修正由 P/I/D 主導，所以實務上 rate 輸出主要是 P+I+D（再被 SMAX 的 Dmod、PDMX 修改），`D_FF` 屬選用實驗。輸出進四顆升力馬達的混控（roll／pitch 差速、yaw 反扭矩），再乘電壓與空氣密度補償。大槳升力馬達低頻、延遲大；SMAX 在大振幅時會先把 P、D 一起打折，所以振盪可能先表現成 Dmod 下降、SRate 升高，而不是明顯波形。要先用 Log 驗證：PIQR 各項加總對 RATE.ROut（兩者記錄速率不同，ROut 已含 FF 與限制）、Dmod、Flags bit1。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`；`ATC_RAT_RLL_FF`→`Q_A_RAT_RLL_FF`；`ATC_RAT_RLL_D_FF`→`Q_A_RAT_RLL_D_FF`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_FF` | 存在 | s/rad | 預設 0；經 set_\*\_ff 另路進混控器；官方：非傾轉、非 tailsitter 時 FF 為 0。 |
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_RLL_SMAX` | 存在 | 無 @Units（推論：歸一化輸出／秒） | QuadPlane 預設表 50（quadplane.cpp:585）〔韌體預設〕；0＝停用；超過時 P、D 乘 Dmod（最低約 10%）。 |
  | `Q_A_RAT_RLL_PDMX` | 存在 | 無 @Units（歸一化輸出，0–1） | 預設 0＝停用；\|P+D\| 上限；作用時 Flags bit1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數表逐項描述了這五個項（FF、`D_FF` 與目標有關；P、I 與「期望−實際」之差有關；D 寫成該差的短期變化），但官方調參頁沒有方塊圖。官方另外有作者圖中沒有的 SMAX（P+D 斜率限制）與 PDMX（P+D 和的上限）。874611a：`update_all` 回傳 P+I+D，FF＋DFF 另經 set_\*\_ff 進混控器，混控器再乘電壓補償增益（AP_MotorsMatrix.cpp:216-228）。D 到底對誤差還是量測微分，見 V3-06。
  - [Plane 全參數表（latest） #q-a-rat-rll-p-roll-axis-rate-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-p-roll-axis-rate-controller-p-gain)（依期望與實際角速率之差成比例修正）
  - [Plane 全參數表（latest） #q-a-rat-rll-i-roll-axis-rate-controller-i-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-i-roll-axis-rate-controller-i-gain)（修正長期的差）
  - [Plane 全參數表（latest） #q-a-rat-rll-d-roll-axis-rate-controller-d-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-roll-axis-rate-controller-d-gain)（補償期望與實際角速率差的短期變化）
  - [Plane 全參數表（latest） #q-a-rat-rll-ff-roll-axis-rate-controller-feed-forward](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-ff-roll-axis-rate-controller-feed-forward)
  - [Plane 全參數表（latest） #q-a-rat-rll-d-ff-roll-derivative-feedforward-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-ff-roll-derivative-feedforward-gain)（輸出與目標變化率成比例；advanced）
  - [Plane 全參數表（latest） #q-a-rat-rll-smax-roll-slew-rate-limit](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-smax-roll-slew-rate-limit)（P+D 斜率上限，增益不降到名目值 10% 以下〔官方原文，全參數表〕）
  - [Plane 全參數表（latest） #q-a-rat-rll-pdmx-roll-axis-rate-controller-pd-sum-maximum](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-pdmx-roll-axis-rate-controller-pd-sum-maximum)
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（非 tailsitter 時 `Q_A_RAT_PIT_FF` 為 0，修正由 P/I/D 主導）
- **驗證方式**：把 PIQR 的 P、I、D、FF、DFF 逐點加總，和 RATE.ROut 比對。標出 PIQR.Dmod<1 的時段（slew limiter 介入）與 Flags bit1（`PD_SUM_LIMIT`）。
- **ASR 註記**：出處：影片 [00:04:04–00:04:54](https://www.youtube.com/watch?v=9laDDE3tv-g&t=244s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者沒有唸出參數名；「影片中的 Copter 參數」清單是代理依 Copter 對應的名稱。

<a id="v3-06"></a>

#### V3-06 · [00:04:31–00:04:37](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 03:17–04:54 → 04:31–04:37（原話在字幕 04:31，近似「time derivative of the actual rate」，直接證實這條）；ASR 註記由「逐字原話已無法核對」改成已對 ASR 核對；另依數字政策把候選表 FLTD／FLTT 列的官方 Step 3 公式加上官方原文標示。和 874611a（對誤差微分）的衝突判定不變。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者的概念方塊圖裡，D 項是對實際角速率（量測值）微分，不是對誤差微分；圖沒有指明是哪一版韌體的實作。
- **適用條件**：這是概念圖，作者沒有說明是哪一版韌體的實作。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：「D 抵抗變化、提供阻尼」的概念可以移植。
- **不應直接移植**：874611a 的 `AC_PID` 不是這樣做：它先把目標經 FLTT、誤差經 FLTE 濾波，再對濾波後的「誤差」微分，最後經 FLTD 濾波（AC_PID.cpp:241-259）。所以目標變化也會進到 D 項。作者的圖和 874611a 不一致，不能用「D 只看量測」來推論 D 對搖桿輸入的反應。
- **4+1 轉譯（方法層次）**：對 4+1：快速搖桿或覆寫輸入讓目標角速率變化時，874611a 的 D 會直接反應（除非 FLTT／FLTE 濾掉，或 `Q_A_INPUT_TC`、`Q_A_ACC_*_MAX` 的輸入整形先把目標變平滑）。大機通常用較柔的輸入整形，目標變化慢，D 對目標的反應不大；但若做官方 Step 11 的穩定迴路測試（`Q_A_RATE_FF_ENAB`＝0，跳過整形），D 尖峰會變大。判讀時把 D 拆成兩部分看：激勵瞬間由目標變化造成的尖峰，與高頻頻譜裡由振盪或陀螺雜訊造成的成分。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | 函式庫 20（AC_AttitudeControl_Multi.h:23），QuadPlane 預設表 10（quadplane.cpp:584、588）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_RLL_FLTE` | 存在 | Hz | 預設 0＝不濾（AC_AttitudeControl_Multi.h:115）〔韌體預設〕。 |
  | `Q_A_RAT_RLL_FLTT` | 存在 | Hz | 預設 20（AC_AttitudeControl_Multi.h:23）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RATE_FF_ENAB` | 存在 | 無單位（0/1） | 補充：輸入整形開關；設 0 時目標直接跳到期望值，D 對目標變化的反應會更明顯。 |

- **官方交叉驗證**：衝突（conflict）。兩邊各自的適用條件：作者＝概念方塊圖，沒有指明韌體版本，D 對量測值微分（目標變化不會進 D）。874611a＝D 作用在「期望與實際之差」的變化：`AC_PID` 先以 FLTT 濾目標、FLTE 濾誤差，再對濾後誤差差分，最後經 FLTD（AC_PID.cpp:241-259）；官方參數說明的措辭也指向「差」的變化，但措辭本身不是實作證據，以原始碼為準。對 874611a 做判讀或推論時一律用後者；作者的圖只保留「D 提供阻尼」的直觀，不可用來推論 D 對搖桿輸入的反應。
  - [Plane 全參數表（latest） #q-a-rat-rll-d-roll-axis-rate-controller-d-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-roll-axis-rate-controller-d-gain)（官方參數說明：D「Compensates for short-term change in desired roll rate vs actual roll rate」——ArduPilot Wiki, Complete Parameter List, latest V4.8.0-dev）
- **驗證方式**：原始碼已確認 874611a 是對誤差微分。在 log 上可以再看一次：快速步階輸入的當下，PIQR.D 會出現由 Tar 變化造成的尖峰（對誤差微分才會有；對量測微分不會有）。
- **ASR 註記**：出處：影片 [00:04:31–00:04:37](https://www.youtube.com/watch?v=9laDDE3tv-g&t=271s)；2026-10-26 第二輪已對原始 ASR 字幕核對：04:31 的原話明說（概念圖上的）D 是對實際角速率的時間微分；和 874611a 對誤差微分的差異見〈官方交叉驗證〉。

<a id="v3-07"></a>

#### V3-07 · [00:04:54–00:05:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=294s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 04:57–05:30）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：各項增益平衡得好，實際角速率就會緊貼目標；PID 調參的目的就是讓實際值盡量貼合目標值。
- **適用條件**：作者沒有說明條件。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 可以用同樣的目標函數。
- **不應直接移植**：在 SITL／HIL 上貼得好，只代表貼合 S1d 模型；真機還有結構模態、ESC 延遲等，模擬裡未必有。
- **4+1 轉譯（方法層次）**：目標函數照用，但要分模式、分軸、分層：rate 層看 RATE（主迴圈速率）與 PIQx；angle 層看 ANG（VTOL 主迴圈速率）與 ATT。大機的「貼合」標準不能拿小機的延遲或上升時間比，只能做同機前後比較。貼不上時先看是否飽和（PIQx.Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）：飽和時是推力權限問題，不是增益問題。HIL 板 `AHRS_EKF_TYPE`＝10，控制用 SIM 真值，追蹤好壞不含估測器誤差；真機另有 EKF、振動與結構模態。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_YAW_P` | 存在 | s/rad | 函式庫預設 0.18（AC_AttitudeControl_Multi.h:26；Plane 未覆寫）〔韌體預設〕；HIL 內嵌預設檔值不同（[`data/S1.md`](./data/S1.md)），以全表備份為準；官方 Step 3／13 的 `YAW_P` 公式在 874611a 單位下待驗證。 |

- **官方交叉驗證**：一致（consistent）。官方以「實際緊跟期望」為評估標準：angle 層用 ATT，rate 層要求用 RATE、PIQR、PIQP 檢查隱藏振盪。與作者一致。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（客觀評估：畫 ATT 的 DesRoll 對 Roll；增穩模式下實際應緊跟期望）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（調完要用 RATE、PIQR、PIQP 找隱藏振盪；QuadPlane 結構可能讓振盪從外觀看不出來）
- **驗證方式**：用同一套激勵比較調參前後：激勵時段 RATE.R−RATE.RDes 的 RMS 與最大值、PIQR.Err。另外估計 RDes 到 R 的延遲（互相關的峰值位置）。
- **ASR 註記**：出處：影片 [00:04:54–00:05:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=294s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-08"></a>

#### V3-08 · [00:05:35–00:06:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=335s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 05:35–06:15）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P 項與誤差成正比，誤差越大推回去越用力；作者把它比喻成懸吊系統的彈簧。
- **適用條件**：一般控制原理。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`
- **對 QuadPlane 可移植**：原理通用。
- **不應直接移植**：沒有不可移植的部分；但 874611a 的 P 輸出會被 SMAX 的 Dmod 與 PDMX 修改（AC_PID.cpp:273-295）。
- **4+1 轉譯（方法層次）**：原理通用。4+1 的 rate P 單位是 s/rad（rad/s 誤差 → 歸一化致動量），實際產生的力矩還要看升力馬達權限與響應速度：大槳慢馬達在同樣 P 下力矩建立較慢，P 過高時振盪頻率偏低，看起來像「晃」而不是「抖」。要先用 Log 驗證：PIQR.P 約等於 Err×P×Dmod（Err 是濾後誤差；FLTE 為 0 時等於 Tar−Act），可順便確認 log 與板上參數一致。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_YAW_P` | 存在 | s/rad | 函式庫預設 0.18（AC_AttitudeControl_Multi.h:26；Plane 未覆寫）〔韌體預設〕；HIL 內嵌預設檔值不同（[`data/S1.md`](./data/S1.md)），以全表備份為準；官方 Step 3／13 的 `YAW_P` 公式在 874611a 單位下待驗證。 |

- **官方交叉驗證**：一致（consistent）。一般原理，官方說明一致。
  - [QuadPlane VTOL Tuning Overview #video-introduction-to-pids](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#video-introduction-to-pids)（Proportional＝立即修正：偏得越多、修正越大）
  - [Plane 全參數表（latest） #q-a-rat-rll-p-roll-axis-rate-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-p-roll-axis-rate-controller-p-gain)
- **驗證方式**：PIQR.P 應該大致等於 Err×`Q_A_RAT_RLL_P`×Dmod。可以用這條關係確認 log 讀到的增益和板上參數一致。
- **ASR 註記**：出處：影片 [00:05:35–00:06:17](https://www.youtube.com/watch?v=9laDDE3tv-g&t=335s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-09"></a>

#### V3-09 · [00:06:17–00:07:03](https://www.youtube.com/watch?v=9laDDE3tv-g&t=377s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 06:17–07:03）；另依數字政策把候選表 FLTD 列的官方 Step 3 公式加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：D 項抵抗實際角速率的任何變化，變化越快 D 越大；作者把它比喻成避震器，作用是放慢機體對輸入的反應。
- **適用條件**：一般控制原理（作者的圖是對量測值微分，見 V3-06）。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：阻尼的直觀可以移植。
- **不應直接移植**：874611a 是對誤差微分，D 也會回應目標的變化；D 的雜訊放大還受 FLTD 與陀螺濾波影響。
- **4+1 轉譯（方法層次）**：4+1 大槳低頻機：D 能加多少取決於陀螺雜訊與濾波延遲；官方說 notch 調好之後 D 常可比預設大很多。HIL／SITL 的陀螺雜訊來自模擬器（SIM_GYRn_RND、`SIM_VIB_*`），D 的上限會被模擬雜訊模型決定，不能直接當真機上限。要先用 Log 驗證：比較 PIQR.D 與 PIQR.P 的振幅與頻譜，D 高頻能量偏大時同時看 batch sampler 頻譜。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | 函式庫 20（AC_AttitudeControl_Multi.h:23），QuadPlane 預設表 10（quadplane.cpp:584、588）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |

- **官方交叉驗證**：一致（consistent）。「D 是阻尼、會讓修正放慢」與官方概觀頁一致。官方 Step 10 另外把「開始振盪」當成 D 的上限，作者在 19:31 也提到 D 自激（V3-27）。D 的微分對象見 V3-06。
  - [QuadPlane VTOL Tuning Overview #video-introduction-to-pids](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#video-introduction-to-pids)（Derivative＝放慢修正、提供阻尼、避免過衝）
  - [Plane 全參數表（latest） #q-a-rat-rll-d-roll-axis-rate-controller-d-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-roll-axis-rate-controller-d-gain)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（D 也是加到出現振盪才退回 ⇒ D 過大本身也會振盪）
- **驗證方式**：比較 PIQR.D 與 PIQR.P 的振幅與頻譜。D 的高頻成分偏大時，同時看 VIBE 與 ISBD（batch sampler）的頻譜。
- **ASR 註記**：出處：影片 [00:06:17–00:07:03](https://www.youtube.com/watch?v=9laDDE3tv-g&t=377s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-10"></a>

#### V3-10 · [00:07:03–00:07:39](https://www.youtube.com/watch?v=9laDDE3tv-g&t=423s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:04–07:35）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P 相對太多會彈跳、容易振盪，D 相對太多會反應遲鈍；P:D 平衡時是接近臨界阻尼的平順響應。
- **適用條件**：一般原理，作者沒有限定機型。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：判斷 P:D 比例的原則可以移植。
- **不應直接移植**：「對的比例」數值因機而異：大槳機的馬達與槳慣量大，最佳 P:D 和小機不同，不能沿用作者或 Copter 的數字。
- **4+1 轉譯（方法層次）**：判斷原則可移植，但大型 4+1 的「遲鈍」至少有三種來源要分開：D 偏大、升力馬達與大槳的轉速響應延遲、輸入整形（`Q_A_INPUT_TC`、`Q_A_ACC_*_MAX`）刻意造成的平滑。只有第一種該靠降 D 處理；後兩種降 D 反而可能讓高頻阻尼不足。D 過大在高頻表現成振盪（受濾波與陀螺雜訊影響），不一定看起來遲鈍。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有「P:D 比例／臨界阻尼」的說法。官方手調流程把 D 與 P 的上限都定義成「開始振盪」，所以在官方流程裡 D 過大也是振盪來源，不只是遲鈍。
  - [QuadPlane VTOL Tuning Overview #video-introduction-to-pids](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#video-introduction-to-pids)（D 避免過衝）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（angle P 太高會振盪、太低遲鈍）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（D、P 各自加到振盪再退）
- **驗證方式**：用 PIQR/PIQP 的 Tar→Act 步階響應判斷：過衝與振鈴代表偏 P，上升太慢代表偏 D。
- **ASR 註記**：出處：影片 [00:07:03–00:07:39](https://www.youtube.com/watch?v=9laDDE3tv-g&t=423s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-11"></a>

#### V3-11 · [00:07:39–00:08:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=459s) · C VTOL rate 內迴圈 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:35–08:06）；另依數字政策把官方交叉驗證欄的官方數字（Step 6 的減 50 %、Step 10 的 10x、Parameters 頁的預設 0.25）加上官方原文標示，「不應直接移植」欄的 874611a 預設加註「韌體預設，不是建議值」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者認為 ArduPilot 預設的 P:D 通常可以當起點，但常偏重 P、容易振盪；把 P:D 比例調對，是 PID 調參的第一步。
- **適用條件**：指 Copter 的預設值（作者沒有說是哪一版）。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`、`ATC_RAT_PIT_P`、`ATC_RAT_PIT_D`
- **對 QuadPlane 可移植**：「先定 P:D 比例」這個步驟可以移植。
- **不應直接移植**：QuadPlane 的預設和 Copter 不同。874611a 的 QuadPlane 預設表把 `Q_A_RAT_RLL/PIT_P`、\_I 都設 0.25（quadplane.cpp:582-588），D 沿用 AC 預設 0.0036（AC_AttitudeControl_Multi.h:17），P/D 比 Copter 的 0.135/0.0036 更偏 P——這是代理比對原始碼的結果，不是作者說的；以上都是韌體預設，不是建議值。何況本專案板上的值來自 AeroPlan 疊層，不是韌體預設，必須從當下的全表備份讀。
- **4+1 轉譯（方法層次）**：4+1 不要用韌體預設判斷 P:D 比：本專案板上值來自 AeroPlan 疊層，HIL 內嵌預設檔還有被靜默略過的舊名，一律以當下全表備份為準。方法：先在 SITL 用板上同一疊層做一趟激勵，看 PIQR／PIQP 步階有無過衝或振鈴，再決定比例往哪邊移；大機 D 的上限受濾波與陀螺雜訊限制，濾波調好之前不要急著加 D（官方 Step 9 在 Step 10 之前）。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`；`ATC_RAT_PIT_P`→`Q_A_RAT_PIT_P`；`ATC_RAT_PIT_D`→`Q_A_RAT_PIT_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方對預設值的說法：可當起點；P 可能需要更高；D 在濾波好之後可以大幅加大。後者等於暗示預設 D 相對保守，與作者「預設常偏 P」方向相容；但官方同時說 P 可能要更高，兩者不是同一個主張。官方也要求初次起飛一振盪就 P/I/D 一起減半〔官方原文，Step 6，wiki commit `00305d7f49`〕。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（預設 VTOL PID 應讓多數機體一開始就能受控懸停，前提是馬達機構對正、ESC 已校準）
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)（`Q_A_RAT_RLL_P`／`PIT_P` 是最關鍵的參數，預設 0.25，QuadPlane 可能需要明顯更高的值〔官方原文，wiki commit `c2c2d03123`〕）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（notch 設好後 D 常可比預設大很多，「10x」並不少見〔官方原文，wiki commit `00305d7f49`〕）
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)（一起飛就振盪：roll／pitch 的 P、I、D 全部減 50%，反覆到無振盪〔官方原文，wiki commit `00305d7f49`〕）
- **驗證方式**：先用 vtol_hil.params dump 取得板上（或 SITL）實際值，計算 P/D 比。再做一趟激勵飛行，看 PIQR/PIQP 的步階響應有沒有過衝或振鈴。
- **ASR 註記**：出處：影片 [00:07:39–00:08:06](https://www.youtube.com/watch?v=9laDDE3tv-g&t=459s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-12"></a>

#### V3-12 · [00:08:06–00:08:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=486s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 08:06–08:53）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：I 項把誤差隨時間累加，誤差持續越久推得越用力；誤差反號時 I 不會立刻歸零，而是開始反向累加、慢慢降回來。
- **適用條件**：一般原理。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_I`
- **對 QuadPlane 可移植**：原理通用。
- **不應直接移植**：874611a 有 IMAX 限幅，飽和時有 anti-windup（limit 時只允許 I 變小、不允許變大，AC_PID.cpp:265-267），作者沒提。QuadPlane 落地／地面時 I 的處理另有邏輯，沒有另查。
- **4+1 轉譯（方法層次）**：4+1 懸停時 I 會長期吸收重心偏移、馬達偏斜、機翼受推力扭轉造成的力矩偏差；yaw 軸還會吸收升力馬達反扭矩的不平衡（官方 Step 8 yaw bias）。偏差大到讓 I 長期接近 IMAX，或 RATE.YOut 在無風懸停時偏大，應先修機構或重心，不是加 I。要先用 Log 驗證：懸停段 PIQx.I 的穩態值、Flags bit0／bit3。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_RLL_IMAX` | 存在 | 無 @Units（歸一化輸出，0–1） | 函式庫預設 0.5（AC_AttitudeControl_Multi.h:20）〔韌體預設〕。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_PIT_IMAX` | 存在 | 無 @Units（歸一化輸出，0–1） | 函式庫預設 0.5（AC_AttitudeControl_Multi.h:20）〔韌體預設〕。 |

- **官方交叉驗證**：一致（consistent）。一般原理，官方說明一致。官方沒有談 anti-windup；874611a 在混控器回報飽和時只准 I 往零的方向變（AC_PID.cpp:340-351）。
  - [QuadPlane VTOL Tuning Overview #video-introduction-to-pids](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#video-introduction-to-pids)（Integral＝長時間／穩態修正：沒有進展就加更多修正）
  - [Plane 全參數表（latest） #q-a-rat-rll-i-roll-axis-rate-controller-i-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-i-roll-axis-rate-controller-i-gain)
  - [Plane 全參數表（latest） #q-a-rat-rll-imax-roll-axis-rate-controller-i-gain-maximum](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-imax-roll-axis-rate-controller-i-gain-maximum)
- **驗證方式**：看 PIQR.I 在誤差反號後的衰減，並配合 Flags bit0（LIMIT，anti-windup 作用中）與 bit3（`I_TERM_SET`）。懸停時 I 長期偏離 0，代表重心偏或推力不對稱（屬一般原理推論）。
- **ASR 註記**：出處：影片 [00:08:06–00:08:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=486s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-13"></a>

#### V3-13 · [00:08:59–00:09:49](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 08:53–09:49）；作者確實說重力造成的阻力和垂直速度成正比，「不應直接移植」欄對這個物理不準確的批註成立。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：ArduPilot 的 FF 是對目標值的比例項，用來克服隨目標值成比例增加的阻力。作者說需要它的情況不多，舉垂直速度控制器為例：FF 能減輕 P 的負擔，但不是每個控制器都需要。
- **適用條件**：作者泛指 ArduPilot 的控制器；例子是 Copter 的垂直速度迴圈。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_FF`、`PSC_VELZ_FF`
- **對 QuadPlane 可移植**：「FF 只有在阻力與目標成比例時才有用」的判斷可以移植；QuadPlane 有 `Q_A_RAT_*_FF` 與 `Q_P_D_VEL_FF`。
- **不應直接移植**：物理上重力是定值，和速度成正比的是氣動阻力，作者這段只是直觀說法，引用要小心。在固定翼控制（G 領域）FF 反而是主項（`RLL_RATE_FF`、`PTCH_RATE_FF`），不能套用「很少需要 FF」。本片沒有教怎麼調 FF。
- **4+1 轉譯（方法層次）**：4+1（升力馬達不傾轉）：rate 三軸的 FF 依官方保持為 0，修正交給 P/I/D；不要因為作者提到 FF 就去加 rate FF。垂直速度 FF（`Q_P_D_VEL_FF`）屬選用實驗，先確認穩定爬升或下降時 P 真的承擔了穩態誤差。真正以 FF 為主的是固定翼迴路（`RLL_RATE_FF`、`PTCH_RATE_FF`）與轉換後的固定翼飛行，那是另一條調參線。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_FF`→`Q_A_RAT_RLL_FF`；`PSC_VELZ_FF`→`Q_P_D_VEL_FF`（874611a Copter 版為 `PSC_D_VEL_FF`）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_FF` | 存在 | s/rad | 預設 0；經 set_\*\_ff 另路進混控器；官方：非傾轉、非 tailsitter 時 FF 為 0。 |
  | `Q_A_RAT_PIT_FF` | 存在 | s/rad | 預設 0；經 set_\*\_ff 另路進混控器；官方：非傾轉、非 tailsitter 時 FF 為 0。 |
  | `Q_A_RAT_YAW_FF` | 存在 | s/rad | 預設 0；官方：非 tailsitter 時 `YAW_FF` 為 0。 |
  | `Q_P_D_VEL_FF` | 存在 | 無 @Units | 預設 0；舊名 `Q_P_VELZ_FF`，×1。 |
  | `Q_A_RATE_FF_ENAB` | 存在 | 無單位（0/1） | 補充：不是 PID 的 FF，是輸入整形的機體角速率前饋開關；預設 1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「多數 rate 軸不需要 FF」與官方方向一致，但官方的分界是構型：非傾轉、非 tailsitter 的 rate FF 為 0；傾轉或 tailsitter 控制的軸由 FF 主導。作者舉的垂直速度 FF 例子，官方 QuadPlane 調參頁沒有提（參數表只描述功能）。注意：`Q_A_RATE_FF_ENAB` 是輸入整形的「機體角速率前饋」開關（官方 Step 11 用它測穩定迴路），和 `Q_A_RAT_*_FF` 不是同一件事。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（非 tailsitter：`Q_A_RAT_PIT_FF` 為 0，修正由 P/I/D 主導；tailsitter 的 pitch 才由 FF 主導）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（非 tailsitter：`Q_A_RAT_YAW_FF` 為 0）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（升力馬達不傾轉時 `PIT_FF`、`YAW_FF` 為 0；以傾轉馬達控制的軸 FF 主導）
  - [Plane 全參數表（latest） #q-p-d-vel-ff-velocity-vertical-controller-feed-forward-gain](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-ff-velocity-vertical-controller-feed-forward-gain)（輸出與目標大小成比例）
- **驗證方式**：看 PIQR.FF 的貢獻佔 RATE.ROut 多少。垂直方向看 PSCD 的 TVD/VD，比較穩定爬升時 P 項承擔的穩態誤差，判斷有沒有 FF 的需要。
- **ASR 註記**：出處：影片 [00:08:59–00:09:49](https://www.youtube.com/watch?v=9laDDE3tv-g&t=539s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者沒有唸出參數名；`PSC_VELZ_FF` 是代理對應的 Copter 4.5/4.6 名稱，874611a（4.8）同一個量是 `PSC_D_VEL_FF`，QuadPlane 版為 `Q_P_D_VEL_FF`。

<a id="v3-14"></a>

#### V3-14 · [00:09:51–00:10:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=591s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 09:51–10:27）；適用條件引用的大機說法實際在字幕 26:01–26:12，已更正時間。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`D_FF` 依目標的變化率、順著目標變化的方向推，讓控制器在誤差累積之前就反應；設得好可以縮短、甚至消除目標與實際之間的延遲。
- **適用條件**：作者在 26:01–26:12 說 `D_FF` 主要對反應慢的大機有用。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D_FF`
- **對 QuadPlane 可移植**：概念可以移植；874611a 有 `Q_A_RAT_*_D_FF`（DFF＝目標導數×kdff，AC_PID.cpp:261、308）。
- **不應直接移植**：本片沒有教 `D_FF` 的調法（放在課程），任何數值都要另找來源。
- **4+1 轉譯（方法層次）**：`D_FF` 是對目標角速率變化的前饋：目標一開始變化就先給馬達指令，可以補一部分大槳升力馬達的響應延遲。對 4+1：只在 P、I、D 與濾波都定好、而且量到 RDes→R 有明顯延遲之後才考慮；目標訊號已經過 `Q_A_INPUT_TC`／`ACC_MAX` 整形與 FLTT 濾波，`D_FF` 的效果與雜訊會和這些設定互相牽動。`D_FF` 補不到擾動響應。屬待驗證：先在 SITL 試，看延遲、PIQx.DFF 雜訊與過衝。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D_FF`→`Q_A_RAT_RLL_D_FF`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_PIT_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_YAW_D_FF` | 存在 | s^2/rad | 預設 0。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁（概觀、流程、參數設定、轉換）都沒有提 `D_FF`，只有參數表的功能說明。作者的「縮短延遲」屬作者說明＋一般控制原理。
  - [Plane 全參數表（latest） #q-a-rat-rll-d-ff-roll-derivative-feedforward-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-ff-roll-derivative-feedforward-gain)（只有參數表說明：輸出與目標變化率成比例；標為 advanced）
  - （已查無對應）OV、TP、QP、TR 四頁都沒有提 `D_FF`
- **驗證方式**：看 PIQR.DFF 的大小，並比較 RATE.RDes 到 RATE.R 的延遲（互相關的峰值位置）在加入 `D_FF` 前後是否縮短，同時注意 Act 有沒有過衝。
- **ASR 註記**：出處：影片 [00:09:51–00:10:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=591s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-15"></a>

#### V3-15 · [00:10:32–00:12:03](https://www.youtube.com/watch?v=9laDDE3tv-g&t=632s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：適用條件原寫「作者講的是 rate 控制器」，但作者稱這是 PID 調參方法的總覽，沒有限定 rate 控制器，已改寫；並註明作者建議（18:51）調 P:D 比例時只動 P，`D_FF` 與 FF 兩步本片沒有示範。內容（字幕 10:27–12:13）忠實。另依數字政策把官方交叉驗證欄 Step 10 的步階與裕度加上官方原文標示。2026-10-26 依審查意見再改：先前寫的「作者實際的操作／實際示範」字樣拿掉——字幕 18:51 是作者的建議（近似「I would suggest only changing the P term」），21:16–21:32 的「P、I、D 以同一倍數放大」也只是口頭步驟說明；影片畫面沒有看（U-3），作者有沒有實機示範無法核對，和 [V3-25](#v3-25)「作者建議只動 P」一致。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者的 PID 調參順序是 D→P→I→`D_FF`→FF：D 防止 P 振盪、P 防止 I 振盪，`D_FF` 主要依賴 P，FF 依賴其餘部分調得多緊。照這個順序是單向流程，不必回頭改前面；順序一亂就會互相牽動。
- **適用條件**：作者把它當成 ArduPilot PID 控制器的通用調參順序，本片先用在 rate 控制器；`D_FF` 與 FF 兩步本片沒有示範。作者建議（[18:51](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1131s)）調 P:D 比例時只動 P。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D`、`ATC_RAT_RLL_P`、`ATC_RAT_RLL_I`、`ATC_RAT_RLL_D_FF`、`ATC_RAT_RLL_FF`
- **對 QuadPlane 可移植**：「先定比例、再定整體增益、前饋最後」的單向流程可以移植到 `Q_A_RAT_*`。
- **不應直接移植**：作者後面建議（[18:51](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1131s)）調 P:D 比例時只動 P，[21:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1276s) 起說明把 P、I、D 以同一個倍數放大；這和字面上「先 D 再 P」的順序不完全一致。兩處都是口頭的建議與步驟說明，影片畫面沒有看，作者有沒有實機示範無法核對；`D_FF`、FF 兩步本片沒有示範。
- **4+1 轉譯（方法層次）**：4+1 的 rate roll／pitch 建議以官方 Step 10 為主幹（先 roll 後 pitch、D 先 P 後、I 跟著 P），作者的「先定比例、再等比放大」當成 SITL 上的交叉檢查或第二輪細調；FF 依官方保持為 0，`D_FF` 排最後且屬實驗；yaw 另排。每一步都用同一套腳本化激勵並記錄 PIQx 指標，才能判斷「單向流程」在大機上是否成立（例如加 I 後過衝是否變大）。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`；`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`；`ATC_RAT_RLL_D_FF`→`Q_A_RAT_RLL_D_FF`；`ATC_RAT_RLL_FF`→`Q_A_RAT_RLL_FF`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_RLL_FF` | 存在 | s/rad | 預設 0；經 set_\*\_ff 另路進混控器；官方：非傾轉、非 tailsitter 時 FF 為 0。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「先 D 後 P、I 跟著 P」與作者 D→P→I 的前半段一致。不同處：(1) 官方的 I 不是獨立一步，每次改 P 就令 I 等於 P；(2) 官方用「大步加到振盪、小步退、再多退一段」分別找 D、P 上限，作者用「只改 P 定比例、再三者等比放大」；(3) 官方對非傾轉機型 FF 為 0、沒提 `D_FF`，作者把 `D_FF`、FF 排最後。兩套流程的步長與裕度不要混用。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（先 roll 後 pitch；先 D：50% 步階加到振盪、10% 步階退到消失、再退 25%〔官方原文，wiki commit `00305d7f49`；官方起點，不是本專案建議值〕；再 P 同法；「set the corresponding I term equal to the P term」——ArduPilot Wiki, Tuning Process Instructions, Step 10）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)、<https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning>（非 tailsitter 的 FF 為 0）
- **驗證方式**：每一步都記錄參數變更（本專案寫入會自動全表備份＋讀回）與對應的 PIQR 步階響應指標。如果後面的步驟讓前面已達標的指標退化（例如加 I 後 P:D 的過衝變大），就代表單向假設在本機不成立。
- **ASR 註記**：出處：影片 [00:10:32–00:12:03](https://www.youtube.com/watch?v=9laDDE3tv-g&t=632s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-16"></a>

#### V3-16 · [00:12:17–00:12:56](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 12:15–12:48；「小幅」對應 13:24 的 small oscillations）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：調參飛行是三軸各做急促的擺動：快速推桿、再迅速回中。回中時要握住搖桿，不要放手讓彈簧自己回中，否則搖桿自晃會帶著機體晃，被誤判成 P 太大。
- **適用條件**：使用實體遙控器手飛。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「激勵要短、急、小、乾淨」的原則可以移植。
- **不應直接移植**：本專案 SITL／HIL 的手飛是經 20 Hz RC 覆寫（鍵盤／搖桿），沒有搖桿彈簧回彈的問題，但輸入會被 20 Hz 量化，目標也經 `Q_A_INPUT_TC`、`Q_A_ACC_*_MAX` 整形。大型 QuadPlane 的「急推」幅度要受傾角與安全限制約束。HIL 解鎖飛行每次都要當次同意，模式切換只經 `MAV_CMD_DO_SET_MODE`（CLAUDE.md）。
- **4+1 轉譯（方法層次）**：本專案經 MAVLink RC 覆寫激勵，沒有搖桿回彈問題；把激勵寫成固定的腳本序列（同幅度、同時長、單軸），每段後保持中位一段時間給殘振判讀。大型 4+1 的激勵幅度從官方首飛的小角度開始，並記得 QSTABILIZE／QHOVER 的傾角受固定翼角度限制。若要做官方 Step 11 的放手測試，在覆寫下就是把輸入瞬間歸中。輸入同時被 `Q_A_INPUT_TC`、`Q_A_ACC_*_MAX` 整形，分析時以 RATE.xDes 為實際激勵。HIL 解鎖飛行每次當次同意。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_INPUT_TC` | 存在 | s | Plane 編譯預設 0.15（AC_AttitudeControl.cpp:9-11）。 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:604）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_R_MAX`（cdeg/s²，×0.01）。 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:605）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_P_MAX`。 |
  | `Q_A_RATE_FF_ENAB` | 存在 | 無單位（0/1） | 補充：官方 Step 11 穩定迴路測試要暫設 0、測完設回 1（寫參數，HIL 要同意＋備份）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方 Step 10 也用小 twitch 激勵，與作者一致。差異：官方 Step 11 的評估測試明寫「放手讓搖桿彈回中位」，觀察放開後的過衝；作者說調參激勵要握住搖桿回中。目的不同：作者是為了給 PID Review 乾淨的激勵；官方 Step 11 是放手後的穩定性評估。兩種輸入不要放在同一段 log 判讀。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（每次改完用小「twitch」打桿誘發振盪；振盪時不要大或急的桿量）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（評估：先小角度輸入、逐步加到滿桿，最後滿桿瞬打後讓搖桿彈回中位；另以 `Q_A_RATE_FF_ENAB`＝0 測穩定迴路、測完設回 1）
  - [QuadPlane Tuning Process #step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)（約 1 m 懸停〔官方原文，wiki commit `00305d7f49`〕、roll／pitch 小輸入）
- **驗證方式**：檢查 RCIN（或本專案的覆寫錄製）有沒有乾淨的步階、沒有回彈。確認 RATE.RDes 在每次激勵後回到 0 附近，激勵結束後的 RATE.R 殘振才歸因給控制器。
- **ASR 註記**：出處：影片 [00:12:17–00:12:56](https://www.youtube.com/watch?v=9laDDE3tv-g&t=737s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-17"></a>

#### V3-17 · [00:12:56–00:13:22](https://www.youtube.com/watch?v=9laDDE3tv-g&t=776s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：類型由「作者陳述」改為「作者意見」（字幕 12:48 起是建議語氣，原話近似「I would suggest that that's the best」）；ASR 清楚寫的是 stabilized mode 與 altitude hold，舊 ASR 註記擔心的誤聽並不存在，已改。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者建議在 Stabilize 做調參飛行；AltHold 也行，但前提是高度控制器已經大致調好。看到振盪就改回 Stabilize，把高度控制器排除在外，只看 rate 與 angle 控制器。
- **適用條件**：Copter 的模式。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 對應的是 QSTABILIZE（油門手控）與 QHOVER（作者的 AltHold）；「先排除垂直控制器的影響」可以移植。
- **不應直接移植**：874611a 的 QSTABILIZE 同時跑固定翼舵面的 `stabilize_roll`/pitch（mode_qstabilize.cpp:66-67），Q 模式的傾角也受固定翼限制（mode_qstabilize.cpp:30-38、90-101），和 Copter 的 Stabilize 不完全一樣。SITL 與板上的初始模式機制不同，解鎖前要讀回 HEARTBEAT.custom_mode 確認。
- **4+1 轉譯（方法層次）**：QSTABILIZE＝作者的 Stabilize（油門手控、不跑垂直位置控制器），QHOVER＝AltHold。874611a 的 QSTABILIZE 與 QHOVER 都同時跑固定翼舵面穩定，傾角上限的計算也相同（QHOVER 的 update() 直接呼叫 QSTABILIZE 的，mode_qhover.cpp:18-21）。大型 4+1 在 QSTABILIZE 手控油門負擔大，官方允許改用 QHOVER，前提是高度控制器已測過；看到垂直振盪就回 QSTABILIZE 排除。模式只經 `MAV_CMD_DO_SET_MODE`，解鎖前讀回 HEARTBEAT.custom_mode。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_OPTIONS` | 存在 | bitmask（無單位） | bit14：Q 模式忽略固定翼角度限制、只用 `Q_A_ANGLE_MAX`（mode_qstabilize.cpp:30-38）。 |

- **官方交叉驗證**：一致（consistent）。官方與作者一致：調 rate 以 QSTABILIZE 為主，QHOVER 在高度控制器測過之後也可以用。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)（重大調參改動後的飛行都用 QSTABILIZE；高度控制器在空中測過之前不要用 QHOVER 起飛，先 QSTABILIZE 起飛再切 QHOVER）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（在 QSTABILIZE 或 QHOVER 懸停調）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（在 QSTABILIZE 調 Rate Roll/Pitch P）
- **驗證方式**：QSTABILIZE 段：QTUN.ThO 應只跟著油門輸入變。另外看 PIDR/PIDP（固定翼控制器）與副翼／升降舵的 RCOU，確認舵面在懸停時的貢獻夠小，不會污染 Q rate 的判讀（待驗證）。QHOVER 段：PSCD 的 TVD/VD 與 PIQA 若在振盪，就先回 QSTABILIZE 排除。
- **ASR 註記**：出處：影片 [00:12:56–00:13:22](https://www.youtube.com/watch?v=9laDDE3tv-g&t=776s)；2026-10-26 第二輪已對原始 ASR 字幕核對：ASR 清楚寫的是 stabilized mode 與 altitude hold，沒有誤聽。

<a id="v3-18"></a>

#### V3-18 · [00:13:22–00:13:49](https://www.youtube.com/watch?v=9laDDE3tv-g&t=802s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 13:18–13:49；每軸 10–20 秒是飛行程序的時間長度，不是 PID 設定值）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：典型的調參飛行：起飛後在 Stabilize 懸停，依序對 roll、pitch、yaw 做小幅擺動，每軸大約 10–20 秒，然後降落。
- **適用條件**：Copter 的 Stabilize 模式；作者沒有說明機體大小。第一輪依據的轉述筆記沒有記錄實際示範飛行；第二輪只對字幕，沒有看畫面。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「每軸分段、各 10–20 秒、單軸激勵」的結構可以移植，事後也方便在 log 上切出時段。
- **不應直接移植**：大型 QuadPlane 懸停耗電大，每趟要依電池裕度安排。HIL 依 CLAUDE#1、#5 逐次同意。SITL 上不同軸的激勵最好用腳本固定，才可以重現。
- **4+1 轉譯（方法層次）**：每段單軸、固定時長的結構適合 SITL 腳本與自動切段分析。大型 4+1 懸停耗電大，每趟的激勵段數依電池裕度安排，並保留 hover learn 收斂與降落的時間。對角輸入屬評估，不要和調參的單軸激勵混在同一段分析。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也分軸（先 roll 後 pitch），但沒有規定每軸幾秒；官方評估序列（Step 11）包含對角輸入，和作者的單軸分段不同。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（先 roll 後 pitch；每次改完 twitch）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（輸入序列：pitch、左右 roll、前後，再四個對角）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（QHOVER 至少懸停 30 秒〔官方原文，wiki commit `00305d7f49`〕讓 hover learn 收斂）
- **驗證方式**：在 log 上用 RATE.RDes/PDes/YDes 的激勵能量自動切出三段，確認每段只有單一軸被激勵（其他兩軸的 RDes 接近 0），再分軸分析。
- **ASR 註記**：出處：影片 [00:13:22–00:13:49](https://www.youtube.com/watch?v=9laDDE3tv-g&t=802s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-19"></a>

#### V3-19 · [00:13:51–00:14:30](https://www.youtube.com/watch?v=9laDDE3tv-g&t=831s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 13:49–14:30）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：用 Mission Planner 下載 log，載入 ArduPilot WebTools 的 PID Review；先確認飛行資料圖和實際飛行相符、沒有缺口或記錄中斷，再依 roll→pitch→yaw 的順序逐軸看。
- **適用條件**：Copter 的 log（PIDR/PIDP/PIDY）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先查 log 完整性、再分軸看」可以移植。
- **不應直接移植**：PID Review 能不能直接讀 ArduPlane Q 模式的 PIQR/PIQP/PIQY，本片沒說，屬待驗證；不行就用本專案自己的分析。874611a 的 PIQR 速率取決於 `LOG_BITMASK`：bit1＝10 Hz、bit0＝25 Hz、bit20＝主迴圈全速（Plane.cpp:269-316；Log.cpp:61-64），25 Hz 不夠做步階響應。在 HIL 改 `LOG_BITMASK` 是寫參數，要同意＋備份。本專案規則：DataFlash 一律唯讀下載、永不 `LOG_ERASE`。
- **4+1 轉譯（方法層次）**：4+1 的 log 檢查順序：完整性（DSF.Dp、TimeUS 間隔、MODE 時間線）→ 找 VTOL 段（RATE、MOTB 只在 VTOL 馬達作用時寫；STAT、QTUN 輔助）→ 分軸看 RATE（高速率，做頻譜與延遲）與 PIQx（低速率，看分量）。要做步階響應需要較高的 PIQx 速率：SITL 可開 `LOG_BITMASK` bit20；HIL 改 `LOG_BITMASK` 是寫參數（同意＋全表備份）。DataFlash 一律唯讀下載、不送 `LOG_ERASE`。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | bitmask（無單位） | Plane 預設 65535（ArduPlane/config.h:179；bit0–15，不含 bit19/20/22）〔韌體預設〕；PIQx 跟 ATT 速率（bit0 25 Hz／bit1 10 Hz／bit20 主迴圈）；RATE、ANG、QTUN 不受控制。HIL 改它要同意＋備份。 |
  | `LOG_FILE_RATEMAX` | 存在 | Hz | 預設 0＝不限；>0 會抽樣 RATE／PIQx／IMU。 |
  | `LOG_DISARMED` | 存在 | 無單位（列舉） | 預設 0。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方指定的訊息是 RATE、PIQR、PIQP（rate）與 ATT（angle），沒有提 WebTools PID Review；PID Review 能否讀 PIQx 本知識庫沒有查證。874611a：RATE 不受 `LOG_BITMASK` 控制，VTOL 馬達作用時每個主迴圈一筆；PIQx 跟 ATT（bit0 25 Hz、bit1 10 Hz、bit20 主迴圈）。官方說的 65535〔官方原文，全參數表〕只涵蓋 bit0–15，不含 bit20。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（調完要用 RATE、PIQR、PIQP 訊息找隱藏振盪）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（畫 ATT 的 DesRoll 對 Roll）
  - [Plane 全參數表（latest） #log-bitmask-log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask-log-bitmask)（通常設 65535 啟用所有基本記錄〔官方原文，全參數表〕）
- **驗證方式**：檢查 DSF.Dp（丟失區塊）是否為 0；算 PIQR.TimeUS 的取樣間隔分布（判斷實際記錄率、有沒有斷段）；確認 RATE 在 VTOL 段是主迴圈速率；對照 MODE 訊息與實際飛行的時間線。
- **ASR 註記**：出處：影片 [00:13:51–00:14:30](https://www.youtube.com/watch?v=9laDDE3tv-g&t=831s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-20"></a>

#### V3-20 · [00:14:30–00:15:09](https://www.youtube.com/watch?v=9laDDE3tv-g&t=870s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:30–15:13）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：PID Review 的時序圖在預設縮放下看不出東西，要放大到這一軸做擺動的時段。圖上目標是藍、實際是橙、誤差是綠，目標是讓實際線疊在目標線上。
- **適用條件**：PID Review 介面。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：只看激勵時段、目標與實際疊圖的作法可以移植。
- **不應直接移植**：顏色是工具介面的細節，和 QuadPlane 無關。
- **4+1 轉譯（方法層次）**：用 RATE.xDes 的激勵能量自動切段，再疊畫 PIQx.Tar／Act／Err 與 RATE.xDes／x；兩者速率與單位不同（rad/s 對 deg/s），疊圖前先換算並對齊 TimeUS。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。只看激勵時段、目標與實際疊圖的作法與官方一致；顏色是工具介面，官方頁面沒有對應。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（畫 DesRoll 對 Roll，實際應緊跟期望）
- **驗證方式**：在本專案分析中，自動截取激勵時段，疊畫 PIQR.Tar 與 Act、Err。
- **ASR 註記**：出處：影片 [00:14:30–00:15:09](https://www.youtube.com/watch?v=9laDDE3tv-g&t=870s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-21"></a>

#### V3-21 · [00:15:09–00:15:42](https://www.youtube.com/watch?v=9laDDE3tv-g&t=909s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 15:13–15:42，原話近似「only time series data」）；作者說「步階響應和時序圖是同一份資訊」的原話在字幕 18:26–18:42（舊轉述寫 17:24–18:34，已更正）。另依數字政策把官方交叉驗證欄 Step 7 的減 50 % 加上官方原文標示。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：只用時序資料就能調 P:D、甚至調全部 PID，值得練習，因為有些控制器（例如油門控制器）沒有現成的步階響應工具；作者也說步階響應和時序圖是同一份資訊的不同呈現。
- **適用條件**：作者說某些控制器（例如油門控制器）只有時序資料可用、沒有現成的步階響應工具；作者沒有明說 PID Review 對哪些控制器提供步階響應。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的垂直加速度控制器（PIQA）、速度與位置迴圈（PSCD、PSCN/PSCE）都只能靠時序判讀，這項能力可以直接移植。
- **不應直接移植**：沒有不可移植的部分；但 QuadPlane 垂直控制還受前推馬達、機翼升力影響，判讀時要排除轉換段。
- **4+1 轉譯（方法層次）**：4+1 的垂直迴路（PIQA、PSCD、QTUN）只能靠時序判讀。只用無前推、空速近零的懸停段，轉換段與 `Q_ASSIST` 段另外分析，以排除前推馬達與機翼升力。PIQA 是 NED 下為正、RATE.A 是上為正，符號別弄反。依官方，垂直加速度增益是由 `Q_M_THST_HOVER` 推得初值，不是靠「加到振盪」找上限。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（誤差 m/s² → 正規化油門） | Plane 預設 0.03（AC_PosControl.cpp:18）〔韌體預設〕；4.6 舊名 `Q_P_ACCZ_P`，×0.1（AC_PosControl.cpp:1879-1891）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（誤差 m/s² → 正規化油門） | Plane 預設 0.1（AC_PosControl.cpp:19）〔韌體預設〕；舊名 `Q_P_ACCZ_I`，×0.1。 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（m/s → m/s²） | Plane 預設 5.0（AC_PosControl.cpp:14）〔韌體預設〕；舊名 `Q_P_VELZ_P`，×1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方的評估本身就是時序圖（ATT、RATE、PIQx），沒有提步階響應工具。垂直控制器官方只給初值規則（Step 7 由 `Q_M_THST_HOVER` 推 `Q_P_D_ACC_P/I`）與「起伏就減半」的處置〔官方原文，Step 7，wiki commit `00305d7f49`〕，沒有時序判讀規則。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（以 ATT 時序評估）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（垂直控制器各參數的作用，只有方向性描述）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（QHOVER 上下起伏時 `Q_P_D_POS_P`、`Q_P_D_VEL_P` 可能要減 50%〔官方原文，wiki commit `00305d7f49`〕）
- **驗證方式**：QHOVER 段畫 PIQA.Tar/Act、PSCD 的 TAD/AD、TVD/VD，配合 QTUN.ThO、CRt/DCRt，用峰值比與殘振判讀。
- **ASR 註記**：出處：影片 [00:15:09–00:15:42](https://www.youtube.com/watch?v=9laDDE3tv-g&t=909s)；2026-10-26 第二輪已對原始 ASR 字幕核對。「throttle controller」依上下文指垂直／油門控制器。

<a id="v3-22"></a>

#### V3-22 · [00:15:42–00:16:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=942s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 15:45–16:11）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：沒有 `D_FF` 時，實際值稍微落後目標是正常的；判斷 P:D 看的是兩者峰值大小的關係，不是時間上的落後。
- **適用條件**：`D_FF`＝0 的情況。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D_FF`
- **對 QuadPlane 可移植**：可以移植。
- **不應直接移植**：大槳 QuadPlane 的落後可能比小機大很多，落後本身也可能來自濾波延遲或馬達響應；要分開診斷，不能都當成正常。
- **4+1 轉譯（方法層次）**：大型 4+1 的落後要拆來源：陀螺低通與陷波的群延遲、PID 的 FLTT／FLTE／FLTD、升力馬達＋大槳的轉速響應、ESC 延遲（HIL／SITL 只有模型裡有的部分）。`Q_A_INPUT_TC` 是對目標本身的整形，不算追蹤延遲。先量 RATE.RDes→R 延遲，再和濾波的理論延遲比較；只有超出濾波延遲的部分才指向馬達與槳的慣量。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D_FF`→`Q_A_RAT_RLL_D_FF`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_PIT_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁沒有這個判讀規則；屬作者說明與一般原理。
  - （已查無對應）OV、TP、QP、TR 四頁都沒有談落後是否正常
- **驗證方式**：量 RATE.RDes 到 RATE.R 的延遲，和陀螺濾波（`INS_GYRO_FILTER`、notch）的理論群延遲比較；延遲遠大於濾波延遲時，懷疑馬達／槳的慣量（屬一般原理推論）。
- **ASR 註記**：出處：影片 [00:15:42–00:16:02](https://www.youtube.com/watch?v=9laDDE3tv-g&t=942s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-23"></a>

#### V3-23 · [00:16:02–00:17:24](https://www.youtube.com/watch?v=9laDDE3tv-g&t=962s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 16:11–17:17）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：用時序峰值判讀 P:D：實際峰值大於目標峰值是太偏 P（降 P 或加 D）；實際峰值小於目標是太偏 D；峰值一樣大、只是稍微落後，就是 P:D 正確，可以進下一步。
- **適用條件**：rate 控制器、急促的小幅激勵、沒有 `D_FF`。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：判讀規則可以移植到 PIQR/PIQP。
- **不應直接移植**：這個規則假設沒有飽和。大型 4+1 的升力馬達容易飽和（PIQx.Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441），目標也經 `ACC_MAX` 整形；實際峰值偏小可能是飽和或馬達跟不上，而不是 D 太大。輸入如果很慢，峰值本來就會相等，看不出差別。
- **4+1 轉譯（方法層次）**：峰值比可以用在 4+1 的 PIQR／PIQP，但要先排除飽和（Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx；ThLimit 不當飽和指標，見上欄）與輸入整形限幅（RDes 被 `ACC_MAX` 限住斜率時，Act 本來就跟得上，峰值自然相等）。大槳機的激勵要夠急才看得出峰值差、又要夠小以免飽和，這兩個要求在大機上可能衝突，需要先在 SITL 找出可用的激勵範圍。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有峰值比判讀；官方的停止條件是明顯過衝或振盪。
  - （已查無對應）官方用「開始振盪」與「明顯過衝」判斷：<https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch>、<https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune>；沒有峰值比規則
- **驗證方式**：逐次激勵計算峰值比 max|PIQR.Act|/max|PIQR.Tar|，排除有 Flags bit0（LIMIT）、RATE.ROut 接近 ±1 或 MOTB.ThrAvMx 受限的時段。`MOTB.ThLimit` 只在有啟用電流限制時當參考（`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1；本專案 HIL／SITL base 層 `BATT_MONITOR 0` 下一直是 1）。
- **ASR 註記**：出處：影片 [00:16:02–00:17:24](https://www.youtube.com/watch?v=9laDDE3tv-g&t=962s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-24"></a>

#### V3-24 · [00:17:24–00:18:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1044s) · C VTOL rate 內迴圈 · 作者示範

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 17:17–18:42）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：PID Review 的步階響應由許多淡灰線和一條藍色平均線構成，理想是藍線快速升到 1.0 後保持平穩。大幅衝過 1.0 又久晃是 P 太多；很久才爬到 1.0 是 D 太多（加 P 或減 D）；快速到 1.0、沒有過衝就是 P:D 正確。
- **適用條件**：PID Review 對 rate 軸的步階響應；作者沒有說明計算方法。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：步階響應的判讀準則可以移植。
- **不應直接移植**：步階響應要高取樣率的 PID log，874611a 的 PIQR 速率取決於 `LOG_BITMASK`（見 V3-19）。PID Review 能不能讀 PIQ\* 屬待驗證。小機和大機的「快」標準不同，上升時間不能比數字。
- **4+1 轉譯（方法層次）**：步階響應需要較高的 PIQx 記錄速率（SITL 可開 bit20），或改用主迴圈速率的 RATE（RDes→R）做辨識。過衝、上升時間的「好」只能用同一台機、同一模式的前後比較，不能和小機比數字。HIL 要改 `LOG_BITMASK` 屬寫參數（同意＋備份）。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | bitmask（無單位） | Plane 預設 65535（ArduPlane/config.h:179；bit0–15，不含 bit19/20/22）〔韌體預設〕；PIQx 跟 ATT 速率（bit0 25 Hz／bit1 10 Hz／bit20 主迴圈）；RATE、ANG、QTUN 不受控制。HIL 改它要同意＋備份。 |
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有步階響應工具或判讀準則；Step 11 只以過衝與振盪做定性評估，沒有把過衝歸因到 P 或 D。
  - （已查無對應）官方頁面沒有步階響應圖的判讀；相關的只有 <https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune> 的「輸入後明顯過衝或振盪就停、回去手調」
- **驗證方式**：以 PIQR.Tar 為輸入、PIQR.Act 為輸出，用反卷積（或分段辨識）估計平均步階響應，報告過衝 %、上升時間、整定時間，並附上各段的散佈。
- **ASR 註記**：出處：影片 [00:17:24–00:18:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1044s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-25"></a>

#### V3-25 · [00:18:43–00:19:15](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1123s) · C VTOL rate 內迴圈 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 18:45–19:10）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P:D 重要的是比值，不是個別數值；調比例時作者建議只動 P，比較單純。他在 Mission Planner 的 Config → Extended Tuning 調。
- **適用條件**：Copter 的 Mission Planner 介面。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_PIT_P`
- **對 QuadPlane 可移植**：「調比例時只動 P」可以移植。
- **不應直接移植**：Mission Planner 對 QuadPlane 的 Q_ 參數介面不一定是同一頁（待確認）。本專案寫參數一律走 vtol_hil.params（先全表備份、驗名字、讀回；HIL 每次同意）。
- **4+1 轉譯（方法層次）**：「一次只改一個量」照用。照官方流程時 D、P 分開找上限；照作者時只用 P 調比例。不論哪種，寫入都走 vtol_hil.params（全表備份、驗名、讀回；HIL 每次同意），並先在 SITL 做。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_PIT_P`→`Q_A_RAT_PIT_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也是一次動一個項，但順序是先 D 再 P，且改 P 時連 I 一起設；作者「調比例只動 P」是另一種操作。Mission Planner 對 Q_ 參數的頁面本知識庫沒有查證。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（先調 D，再調 P，改 P 時 I 一起設；可在地面上鎖時改，熟練者可空中用 GCS 或遙控器調參）
  - [Plane 全參數表（latest） #q-a-rat-rll-p-roll-axis-rate-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-p-roll-axis-rate-controller-p-gain)
- **驗證方式**：每次只改 `Q_A_RAT_*_P`、D 不動，比較前後的步階響應過衝與峰值比，確認比例的效果是單調的。
- **ASR 註記**：出處：影片 [00:18:43–00:19:15](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1123s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-26"></a>

#### V3-26 · [00:19:15–00:19:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1155s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：ASR 註記原寫「unlink」，原始 ASR 是 unlock（解除 pitch／roll 數值的鎖定），對應 Mission Planner 的 Lock Pitch and Roll Values 勾選，已改；作者原意（字幕 19:12–19:30）忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：除非機體完全對稱，roll 與 pitch 的理想值會不同；可以在 Mission Planner 解除 roll／pitch 鎖定、分開調，機體越不對稱，兩軸差得越多。
- **適用條件**：作者沒有限定機型。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_PIT_P`
- **對 QuadPlane 可移植**：非常適用：4+1 QuadPlane 有翼展（Pioneer 3.2 m、Hero 2.18 m），roll 的轉動慣量通常和 pitch 差很多，馬達臂的幾何也未必是正方形。roll／pitch 應該分開調（一般原理推論）。
- **不應直接移植**：沒有不可移植的部分。
- **4+1 轉譯（方法層次）**：4+1 的 roll 轉動慣量含機翼，通常遠大於 pitch；升力馬達對 roll、pitch 的力臂也未必相同；懸停中 roll 運動還會受機翼對空氣的阻尼影響。所以 roll、pitch 一定分開調、分開驗收。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_PIT_P`→`Q_A_RAT_PIT_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |

- **官方交叉驗證**：一致（consistent）。官方 Step 10 逐軸分開調，與作者一致；官方沒有討論對稱性。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（先 roll 後 pitch，兩軸分開調）
- **驗證方式**：分軸做激勵；用同一組增益比較 PIQR 與 PIQP 的步階響應差異。差異顯著就分開調，最後確認兩軸指標各自達標。
- **ASR 註記**：出處：影片 [00:19:15–00:19:31](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1155s)；2026-10-26 第二輪已對原始 ASR 字幕核對：原話是「unlock the pitch and roll values」，對應 Mission Planner 的 Lock Pitch and Roll Values 勾選（舊註記寫成 unlink，不對）。

<a id="v3-27"></a>

#### V3-27 · [00:19:31–00:20:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1171s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 19:30–20:19，原話近似「D term can self oscillate」）；÷1.1 是作者的步進做法，不是設定值，保留。另依數字政策把官方交叉驗證欄 Step 6、Step 10 的百分比加上官方原文標示。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：降了 P、振盪仍在，可能是 D 太大造成的 D 項自激（與 P 無關）。處理方式是 P、D 一起除以 1.1 逐步遞減、保持比例，直到振盪消失。
- **適用條件**：有振盪，而且降 P 之後沒有改善時（作者列出的兩個可能原因之一，另一個見 V3-28）。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：「同比例一起降」的診斷手法可以移植。
- **不應直接移植**：在 SITL／HIL 上的振盪可能來自 SimOnHW 的時序（`SIM_RATE_HZ`）或模型，而不是真機特性；依 CLAUDE#15，不可以用模擬專用的增益去壓振盪，要當成發現回報。
- **4+1 轉譯（方法層次）**：4+1 判斷振盪來源先看頻率：D 自激通常偏高頻、與濾波截止及陀螺雜訊有關；P 過大通常較低頻；I 振盪更慢。大機的結構模態（機翼、馬達臂）也可能落在 D 的帶寬內。HIL／SITL 上出現振盪，先確認是不是模擬時序（`SIM_RATE_HZ` 對 `SCHED_LOOP_RATE`）或模型造成；依 CLAUDE#15 回報，不用模擬專用增益去壓。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方有兩種相近的處置：Step 6 是初始穩定階段 P/I/D 一起大幅減半；Step 10 是 D 單獨以小步遞減（兩步的百分比都是〔官方原文〕，是官方給的起點，不是本專案建議值）。作者「P、D 一起小幅遞減」介於兩者之間；官方沒有「D 自激、與 P 無關」的診斷說法。
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)（起飛就振盪：roll／pitch 的 P、I、D 一起減 50%，反覆到無振盪〔官方原文，wiki commit `00305d7f49`〕）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（D 以 10% 步階遞減到振盪消失，再多減 25%〔官方原文，wiki commit `00305d7f49`〕）
- **驗證方式**：對振盪時段的 PIQR.D、PIQR.P 做頻譜分析：D 振幅主導且頻率偏高，支持 D 自激的判斷。也看 PIQR.Dmod 是否因 SMAX 而下降。每次 ÷1.1 後重做同一套激勵比較。
- **ASR 註記**：出處：影片 [00:19:31–00:20:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1171s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-28"></a>

#### V3-28 · [00:20:19–00:20:50](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1219s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 19:31 → 20:19（「振盪可能有兩種原因」的框架在字幕 19:44，但濾波延遲的內容從 20:19 才開始，原起點早 48 秒）；內容忠實。另依數字政策把候選表與官方交叉驗證欄的官方 Step 3、Step 9 數值加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：振盪的另一個可能原因是陀螺濾波延遲太大；這時要回到第二集，把陀螺濾波調乾淨、把延遲壓到最低。
- **適用條件**：作者引用系列第二集的濾波流程（本片沒有細講）。
- **影片中的 Copter 參數**：`INS_GYRO_FILTER`、`INS_HNTCH_ENABLE`
- **對 QuadPlane 可移植**：「濾波延遲會吃掉相位裕度、限制增益」是一般原理，可以移植。
- **不應直接移植**：大槳機的旋翼頻率低，notch 與低通的取捨和小機不同。HIL（SimOnHW）的陀螺雜訊與振動來自模擬，CLAUDE.md 也明定 HIL 不寫雜訊參數，模擬中的濾波結論不能直接當真機結論。
- **4+1 轉譯（方法層次）**：大型 4+1 升力馬達轉速低、基頻低，陷波中心頻率低，低頻陷波的相位延遲較大；低通依官方槳徑規則也設得較低。濾波延遲會壓低 rate 增益上限，所以先做 notch 再細調 D。874611a 的油門型陷波只看升力馬達的推力輸出，固定翼段升力馬達停轉時陷波會關閉。HIL／SITL 的陀螺雜訊由模擬器產生，HIL 不寫雜訊參數，所以模擬中的濾波結論只代表模擬雜訊模型。`INS_LOG_BAT_MASK` 要重開機才生效；HIL 板（Hero、Pioneer）重開機與寫參數都要當次同意並先全表備份。
- **Copter → QuadPlane 名稱對照**：`INS_GYRO_FILTER`→`INS_GYRO_FILTER`（同名）；`INS_HNTCH_ENABLE`→`INS_HNTCH_ENABLE`（同名）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz | Plane 預設 20（AP_InertialSensor.cpp:69）〔韌體預設〕；在陷波之後套用（AP_InertialSensor_Backend.cpp:219-265）；官方 Step 3 依槳徑給起點值〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `INS_HNTCH_ENABLE` | 存在 | 無單位（0/1） | 預設 0；`AP_PARAM_FLAG_ENABLE`（子參數在清單中隱藏）；啟用後需重開機（推論）。 |
  | `INS_LOG_BAT_MASK` | 存在 | bitmask（無單位） | 預設 0〔韌體預設〕；重開機生效；產生 ISBH／ISBD；官方 Step 9 設 1〔官方原文：[Tuning Process Step 9](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)，wiki commit `00305d7f49`〕。 |
  | `INS_LOG_BAT_OPT` | 存在 | bitmask（無單位） | bit0 感測器速率、bit1 濾後、bit2 濾前與濾後。 |

- **官方交叉驗證**：一致（consistent）。官方把濾波放在 rate 手調之前（Step 3 初值、Step 9 notch），與作者「振盪可能來自濾波延遲，回去把濾波調好」一致；官方的說法是濾波好了 D 才能加大。
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)（QuadPlane 常受振動影響，調好濾波對整體調參很關鍵；先最佳化濾波，D 才能調到最佳）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（首飛前依槳徑設 `INS_GYRO_FILTER` 與 PID 的 FLTD／FLTT）
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（QHOVER 無振盪後：無桿量懸停 2 分鐘、`INS_LOG_BAT_MASK` 設 1〔官方原文，wiki commit `00305d7f49`〕，依 notch 文件設 harmonic notch；要找振動成因）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（手調前先確認 notch 已設好）
- **驗證方式**：用 batch sampler（`INS_LOG_BAT_MASK`）錄 ISBD／ISBH，做濾波前後的 FFT；同時看 VIBE（VibeX/Y/Z、Clip）。估計低通＋notch 的群延遲，和 RATE.RDes→R 的延遲比較。
- **ASR 註記**：出處：影片 [00:20:19–00:20:50](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1219s)；2026-10-26 第二輪已對原始 ASR 字幕核對。`INS_HNTCH_FREQ` 等子參數在 874611a 的清單中因 `INS_HNTCH_ENABLE`＝0 而隱藏，所以沒列。

<a id="v3-29"></a>

#### V3-29 · [00:20:50–00:21:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1250s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 20:50–21:51，原話近似「increase P, I and D by the same multiple」）；×1.1 是作者的等比步進做法，不是設定值，保留。另依數字政策把官方交叉驗證欄 Step 10 的 50 % 步階加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P:D 比例定好後，以同一倍率（每次 ×1.1）同時放大 P、I、D 來提高整體增益；P:D、P:I 比例不變，步階響應的形狀不該改變，只是更緊、誤差更小。
- **適用條件**：P:D 已經調好。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_I`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：等比放大的步驟可以移植。
- **不應直接移植**：大機的馬達飽和裕度較小，增益放大後更容易飽和，形狀可能因此改變（不再線性），步階的大小要固定才能比較。
- **4+1 轉譯（方法層次）**：等比放大可在 SITL 上當成「形狀不變」的檢查：放大後過衝比例若變大，代表已碰到飽和或非線性（大機升力馬達權限小時常見）。步階大小要固定、落在不飽和的範圍內才能比較。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有「定好比例後三者等比放大」這一步；官方是分別把 D、P 推到振盪再退。兩者都維持 P:I 關係（官方 I＝P；作者等比放大保持既有比例）。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（分別以 50% 步階〔官方原文，wiki commit `00305d7f49`〕把 D、P 推到振盪再退；I 跟著 P）
- **驗證方式**：每次 ×1.1 後，用同一套激勵比較步階響應：形狀（過衝 %）應大致不變，上升時間變短、RATE 追蹤 RMS 下降；同時監看 Flags bit0 與 RATE.ROut 的峰值。
- **ASR 註記**：出處：影片 [00:20:50–00:21:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1250s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-30"></a>

#### V3-30 · [00:21:47–00:22:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1307s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意（字幕 21:51–22:26，原話近似「trilling oscillations particularly after sharp moves」）忠實，要修的是數字政策——「對 QuadPlane 可移植」原寫「退幅依官方 Step 10（…）」，等於把官方數字當成本專案做法，改成官方原文標示（官方起點，不是本專案建議值）；「4+1 轉譯」的「留的裕度不要比官方小」改成裕度要等實機 Log 經 change_proposal 決定；官方交叉驗證欄的 25 % 也加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：一直等比放大，直到 log 出現振盪，或飛起來很「緊」、急動作後聽得到細小的高頻顫音；然後把增益退回一到兩成。目標是找出完全沒有振盪跡象的最大值。
- **適用條件**：實機飛行，可以聽聲音。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_RLL_D`
- **對 QuadPlane 可移植**：可移植的是「找到上限後退回留裕度」的概念。官方 Step 10 原文的退回程序（以 10 % 步階退到振盪消失，再多退 25 %；[Tuning Process Step 10](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)，wiki commit `00305d7f49`）是官方給的起點，不是本專案建議值，套用前要確認目標韌體版本與機體；作者的「退回一到兩成」是作者的做法。兩者的步長與裕度不要混用；本專案實際留多少裕度，要等實機 Log 經 change_proposal 由使用者批准。
- **不應直接移植**：SITL 與 HIL 沒有真實馬達聲，聽覺線索不存在，只能看 log。模擬找到的上限是 S1d 模型的上限，模型不一定有真機的高頻結構模態，不能直接當真機上限；CLAUDE#15 也禁止為了讓模擬好看而調增益。
- **4+1 轉譯（方法層次）**：SITL／HIL 沒有聲音線索，只能靠 log：自動偵測 PIQx 高頻能量、SRate 上升、Dmod 小於 1、急動作後 RATE 殘振時間。找到的上限是 S1d 模型的上限，真機可能因結構模態而更低；要留多少裕度不在知識庫決定，等實機 Log 經 change_proposal 由使用者批准。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_RLL_D`→`Q_A_RAT_RLL_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 函式庫預設 0.0036（AC_AttitudeControl_Multi.h:17）〔韌體預設〕；874611a 對濾後誤差微分再經 FLTD（AC_PID.cpp:241-259）。 |
  | `Q_A_RAT_RLL_SMAX` | 存在 | 無 @Units（推論：歸一化輸出／秒） | QuadPlane 預設表 50（quadplane.cpp:585）〔韌體預設〕；0＝停用；超過時 P、D 乘 Dmod（最低約 10%）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「找到上限再退回留裕度」與官方一致，但裕度不同：作者退一到兩成（作者的做法）；官方先退到振盪消失，再多退 25%〔官方原文，wiki commit `00305d7f49`；官方起點，不是本專案建議值〕。官方也提醒 QuadPlane 的振盪可能從外觀看不出來，要看 log。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（加到振盪 → 小步退到消失 → 再多退 25%〔官方原文，wiki commit `00305d7f49`〕；調完看 RATE、PIQR、PIQP 找隱藏振盪）
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)（以目視、聽覺都無振盪為準）
- **驗證方式**：在 log 上自動偵測振盪起點：PIQR.D/P 的高頻能量突然增加、急動作後 RATE.R 殘振的持續時間、PIQR.Dmod 開始小於 1（SMAX 介入）。真機另外看 ESC 遙測或 RPM。
- **ASR 註記**：出處：影片 [00:21:47–00:22:26](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1307s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-31"></a>

#### V3-31 · [00:22:26–00:22:57](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1346s) · C VTOL rate 內迴圈 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 22:28–22:52）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：roll、pitch 要各自找增益上限，不對稱的機體上限不同；作者說在 P:D 正確的前提下提高整體增益，多數情況光這一步就能大幅改善飛行表現。
- **適用條件**：多旋翼的經驗。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_P`、`ATC_RAT_PIT_P`
- **對 QuadPlane 可移植**：分軸找上限可以移植（見 V3-26）。
- **不應直接移植**：「大幅改善」是作者的經驗，在大型 QuadPlane 上的效果幅度待驗證。
- **4+1 轉譯（方法層次）**：分軸找上限可移植；改善幅度要用 QLOITER／QHOVER 的追蹤誤差量化。4+1 在風中 QLOITER 可能由前推（`Q_FWD_THR_USE`）承擔部分位置修正，比較前後時要固定這些設定。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_P`→`Q_A_RAT_RLL_P`；`ATC_RAT_PIT_P`→`Q_A_RAT_PIT_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:586）〔韌體預設〕；板上實值以全表備份為準。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。分軸找上限與官方一致；「光這一步就大幅改善」是作者經驗，官方沒有說。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（roll、pitch 分別做）
- **驗證方式**：分軸記錄上限增益與退回後的增益；比較調參前後 QLOITER／QHOVER 的 ANG 追蹤誤差與 PSCN/PSCE 位置誤差，量化改善幅度。
- **ASR 註記**：出處：影片 [00:22:26–00:22:57](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1346s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-32"></a>

#### V3-32 · [00:22:57–00:23:25](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1377s) · C VTOL rate 內迴圈 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 22:54–23:25）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：I 的可調範圍通常很寬，整體增益定好之後不一定要單獨調 I；理論上加大 I 能較快消除持續誤差、改善追蹤。
- **適用條件**：rate 控制器；多旋翼的經驗。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_I`
- **對 QuadPlane 可移植**：可以移植為「I 是次要調整」。
- **不應直接移植**：QuadPlane 的預設 P:I 是 1:1（`Q_A_RAT_RLL_P`、\_I 都是 0.25，quadplane.cpp:582-583），和 Copter 不同；4+1 的重心偏移、前推馬達的反扭矩可能需要 I 長期承擔偏差。
- **4+1 轉譯（方法層次）**：4+1 的 I 除了追蹤，還要長期承擔重心偏、機構偏斜、機翼扭轉的力矩偏差；所以 I 的大小不只看追蹤，還要看懸停穩態 I 佔 IMAX 的比例。I 長期偏大時先修機構（官方 Step 8），不是加 IMAX。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_YAW_I` | 存在 | 1/rad | 函式庫預設 0.018（AC_AttitudeControl_Multi.h:29）〔韌體預設〕。 |
  | `Q_A_RAT_RLL_IMAX` | 存在 | 無 @Units（歸一化輸出，0–1） | 函式庫預設 0.5（AC_AttitudeControl_Multi.h:20）〔韌體預設〕。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方不是「不調 I」：手調 Step 10 規定 roll／pitch 每次改 P 都把對應的 I 設成等於 P。官方沒有 yaw 的手調程序；只在 QAUTOTUNE 結果偏高時，給出把 yaw I 設成 yaw P 固定比例的下修參考（TP#using-the-qautotune-mode-to-automate-tuning）【官方描述／條件式】，不是一般性的要求。874611a 內建 QUICKTUNE 也用 `QWIK_RP_PI_RATIO`、`QWIK_Y_PI_RATIO` 讓 I 跟著 P（AP_Quicktune.cpp:80-92、445-459）。作者「I 範圍寬、不一定單獨調」與官方 roll／pitch「I 跟 P 設定」都不把 I 當獨立的調參步驟。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（每次改 P 都令對應的 I 等於 P）
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（條件式：只在 QAUTOTUNE 給出偏高值時，以「多數機體的參考」列出 `Q_A_RAT_YAW_I` 取 `Q_A_RAT_YAW_P` 的固定比例，並寫明只有那種情況才改）
- **驗證方式**：懸停段看 PIQR.I、PIQP.I、PIQY.I 的穩態值佔 IMAX 的比例；長時間接近 IMAX 時（Flags bit0），I 不夠用或有機械偏差。
- **ASR 註記**：出處：影片 [00:22:57–00:23:25](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1377s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-33"></a>

#### V3-33 · [00:23:25–00:23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1405s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 23:25–23:48；一到兩成的步進幅度是做法，不是設定值）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：如果要調 I，每次加一到兩成，直到 log 出現 I 項振盪再退回；各軸分開調，不對稱的機體各軸上限可能不同。
- **適用條件**：整體增益已經定好。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_I`、`ATC_RAT_PIT_I`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕4+1 正式流程照官方 Step 10：roll／pitch 的 I＝P。作者「步進加 I、再退回」只能在 SITL 當流程外實驗，可借的只有「I 是否過大要看 log 的 I 項振盪」這個判讀概念。
- **不應直接移植**：大機的 I 振盪週期較長，每步要有夠長的穩態段才看得出來。
- **4+1 轉譯（方法層次）**：若要做 I 實驗：大機 I 振盪週期長，每一步都要有夠長的穩態段；看 PIQx.I 的低頻振盪與 Err 的相位關係、停止激勵後的慢速殘振，同時看 I 是否長時間碰到 IMAX。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_I`→`Q_A_RAT_RLL_I`；`ATC_RAT_PIT_I`→`Q_A_RAT_PIT_I`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | QuadPlane 預設表 0.25（與 P 相同；quadplane.cpp:583、587）〔韌體預設〕；飽和時 I 只准往零變（AC_PID.cpp:340-351）。 |
  | `Q_A_RAT_YAW_I` | 存在 | 1/rad | 函式庫預設 0.018（AC_AttitudeControl_Multi.h:29）〔韌體預設〕。 |

- **官方交叉驗證**：衝突（conflict）。兩邊各自的適用條件：官方 QuadPlane Step 10（roll／pitch 手調）明確規定 I 跟著 P、設成相等，不另外單獨調。作者（ArduCopter、整體增益定好之後、選用步驟）是單獨把 I 以小步加到出現 I 振盪再退。照官方 QuadPlane 流程時，I 維持與 P 的規定關係；作者式的單獨加 I 只能當流程外的實驗，在 SITL 驗證，不要和官方步驟混在同一輪。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（「set the corresponding I term equal to the P term」——ArduPilot Wiki, Tuning Process Instructions, Step 10）
- **驗證方式**：看 PIQR.I 有沒有低頻、和 Err 相位落後的振盪（I 振盪的特徵屬一般原理），以及停止激勵後 RATE.R 的慢速殘振。
- **ASR 註記**：出處：影片 [00:23:25–00:23:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1405s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-34"></a>

#### V3-34 · [00:23:48–00:24:19](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 23:48–24:19）；另依數字政策把官方交叉驗證欄的官方數字（Step 8 的 0.1、Step 3／13 公式的分母）加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：多旋翼的 yaw 軸有明顯的物理阻尼、反應比 roll／pitch 慢很多，所以通常不需要 D，只調 P、I 的比例與整體增益。
- **適用條件**：多旋翼。
- **影片中的 Copter 參數**：`ATC_RAT_YAW_P`、`ATC_RAT_YAW_I`、`ATC_RAT_YAW_D`
- **對 QuadPlane 可移植**：874611a 的 yaw D 預設是 0（`AC_ATC_MULTI_RATE_YAW_D`，AC_AttitudeControl_Multi.h:32），QuadPlane 也從 P、I 開始調。
- **不應直接移植**：4+1 的 yaw 靠升力馬達的反扭矩，22 吋／15 吋大槳的轉速變化慢、yaw 權限小、容易飽和；yaw 在大槳 QuadPlane 上要不要 D 是待驗證假說。yaw 飽和時加增益沒有用。
- **4+1 轉譯（方法層次）**：4+1 的 yaw 靠四顆升力馬達的反扭矩差，大槳轉速變化慢、反扭矩權限小，yaw 很容易先飽和；yaw 要求太積極還會吃掉升力權限（官方 Step 8：可能失去 roll／pitch 穩定、轉換中失去航向）。所以先看無風懸停的 RATE.YOut、PIQY Flags bit0、MOTB.ThrAvMx（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441），排除權限與機構問題，再談 P、I。要不要加 yaw D 是待驗證假說，可在 SITL 用 QAUTOTUNE 的 YawD 軸或手動實驗比較。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_YAW_P`→`Q_A_RAT_YAW_P`；`ATC_RAT_YAW_I`→`Q_A_RAT_YAW_I`；`ATC_RAT_YAW_D`→`Q_A_RAT_YAW_D`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_YAW_P` | 存在 | s/rad | 函式庫預設 0.18（AC_AttitudeControl_Multi.h:26；Plane 未覆寫）〔韌體預設〕；HIL 內嵌預設檔值不同（[`data/S1.md`](./data/S1.md)），以全表備份為準；官方 Step 3／13 的 `YAW_P` 公式在 874611a 單位下待驗證。 |
  | `Q_A_RAT_YAW_I` | 存在 | 1/rad | 函式庫預設 0.018（AC_AttitudeControl_Multi.h:29）〔韌體預設〕。 |
  | `Q_A_RAT_YAW_D` | 存在 | s^2/rad | 預設 0（AC_AttitudeControl_Multi.h:32）〔韌體預設〕。 |
  | `Q_AUTOTUNE_AXES` | 存在 | bitmask（無單位） | 補充：bit3＝YawD，表示 ArduPilot 的 QAUTOTUNE 可選擇調 yaw D（只在 SITL 編入）。 預設 7（bit0 Roll、1 Pitch、2 Yaw、3 YawD）；只在 SITL 編入（ArduPlane/qautotune.h:10-12）；HIL 板 C8／O1 映像沒有 QAUTOTUNE 模式與這些參數；A8 SITL 清單有。 |
  | `Q_M_YAW_HEADROOM` | 存在 | PWM（程式 ×0.001 當比例） | 補充：偏航保底輸出；單位標 PWM，程式 ×0.001 當成 0–1 比例（AP_MotorsMatrix.cpp:300-308）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有說 yaw 不要 D，只說非 tailsitter 由 P/I/D 主導，並以 P 為主要調整對象。874611a 預設 yaw D 為 0；QAUTOTUNE 的 `Q_AUTOTUNE_AXES` 有 bit3 YawD（可選擇調 yaw D）。官方特別強調大型 QuadPlane 的 yaw 問題常是權限與機構（yaw bias），不是增益。另：官方 Step 3 與 Step 13 的 `Q_A_RAT_YAW_P` 公式分母不同（45 對 4500〔官方原文，wiki commit `00305d7f49`〕），在 874611a 的 deg/s² 單位下哪個正確待驗證，不可直接套用。
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（QuadPlane 構型差異大，yaw 常需要調；非 tailsitter 的 `Q_A_RAT_YAW_FF` 為 0、由 P/I/D 主導；`Q_A_RAT_YAW_P` 或 `Q_A_ANG_YAW_P` 太高航向振盪、太低守不住航向）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（看懸停 log 的 RATE.YOut，無風無桿量超過 0.1〔官方原文，wiki commit `00305d7f49`〕要修機構；大型 QuadPlane 常需刻意把馬達傾斜幾度增加航向權限；X 型向外傾）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（`Q_A_RAT_YAW_P` 初值以 `Q_A_ACC_Y_MAX` 推算）
- **驗證方式**：yaw 激勵段看 PIQY.Tar/Act、Flags bit0、RATE.YOut 有沒有頂到 ±1、MOTB.ThrAvMx（`MOTB.ThLimit` 只在有啟用電流限制時當參考）；比較 RATE.YDes→Y 的延遲。
- **ASR 註記**：出處：影片 [00:23:48–00:24:19](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1428s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ASR 可能把 yaw 寫成 "your"。

<a id="v3-35"></a>

#### V3-35 · [00:24:19–00:24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1459s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 24:19–24:51；一成步階與退回一到兩成是做法，不是設定值）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：yaw 的作法：P、I 以約一成的步階一起等比放大，到出現振盪再退回一到兩成；之後可以再單獨把 I 稍微加一點，一樣看 log 有沒有振盪。
- **適用條件**：多旋翼的 yaw，沒有 D。
- **影片中的 Copter 參數**：`ATC_RAT_YAW_P`、`ATC_RAT_YAW_I`
- **對 QuadPlane 可移植**：流程可以移植。
- **不應直接移植**：yaw 權限小的機體可能在振盪出現之前就先飽和，上限要用飽和而不是振盪來界定（待驗證）。
- **4+1 轉譯（方法層次）**：4+1 的 yaw 上限常先由飽和而不是振盪決定：每一步同時統計 PIQY Flags bit0 佔比、RATE.YOut 峰值、升力馬達輸出是否頂到上下限；一飽和就停止加增益，改由 `Q_A_ACC_Y_MAX`（輸入整形）與機構處理。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_YAW_P`→`Q_A_RAT_YAW_P`；`ATC_RAT_YAW_I`→`Q_A_RAT_YAW_I`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_YAW_P` | 存在 | s/rad | 函式庫預設 0.18（AC_AttitudeControl_Multi.h:26；Plane 未覆寫）〔韌體預設〕；HIL 內嵌預設檔值不同（[`data/S1.md`](./data/S1.md)），以全表備份為準；官方 Step 3／13 的 `YAW_P` 公式在 874611a 單位下待驗證。 |
  | `Q_A_RAT_YAW_I` | 存在 | 1/rad | 函式庫預設 0.018（AC_AttitudeControl_Multi.h:29）〔韌體預設〕。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有 yaw「P、I 等比步進到振盪」的流程，但「太高會振盪」的判準一致。官方沒有 yaw 的手調程序；只在 QAUTOTUNE 結果偏高時，給出把 yaw I 設成 yaw P 固定比例的下修參考（TP#using-the-qautotune-mode-to-automate-tuning）【官方描述／條件式】；Step 10 的「I 等於 P」只針對 roll／pitch，Overview #yaw-tuning 也沒有 P:I 比例。作者是等比放大後可再單獨微加 I。
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（P 太高航向振盪、太低守不住航向）
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（條件式：只在 QAUTOTUNE 給出偏高值時才下修；列的是「多數機體的參考」，其中 yaw I 取 yaw P 的固定比例）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_A_RAT_YAW_P` 也列為手感／輸入整形參數）
- **驗證方式**：每步看 PIQY 的步階響應與殘振；另外統計 Flags bit0 的佔比。
- **ASR 註記**：出處：影片 [00:24:19–00:24:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1459s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-36"></a>

#### V3-36 · [00:24:48–00:25:00](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 25:20 → 25:00（字幕 25:00 起是下一條 V3-37 的 PID 濾波器內容，原結束點多 20 秒）；作者原意補上「沒有給數值」；「減少濾波＝提高截止頻率」維持整理者推論標記。另依數字政策修正：「對 QuadPlane 可移植」原寫「正式流程照官方 Step 3 的初值」、官方交叉驗證欄寫「照官方初值」，等於把官方數字當成本專案做法，已改成官方原文標示；候選表的官方 Step 3 數值也加上標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者說可能也要減少 yaw 的誤差濾波，讓 yaw 反應快一些（沒有給數值）。
- **適用條件**：作者沒有給數值；PID 濾波器的細節放在課程。
- **影片中的 Copter 參數**：`ATC_RAT_YAW_FLTE`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕這裡只是名稱與機制對照：874611a 的 yaw 誤差濾波預設 2.5 Hz（AC_AttitudeControl_Multi.h:38、145；韌體預設，不是建議值）；「減少濾波＝提高 `Q_A_RAT_YAW_FLTE` 的截止頻率（或設 0 停用）」是整理者的推論【推論】。官方 Step 3 原文給非向量偏航 QuadPlane 的 `Q_A_RAT_YAW_FLTE` 起點值（[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`）是官方給的起點，不是本專案建議值，套用前要確認目標韌體版本與機體；作者「可能要減少」的說法不放進 4+1 的正式流程。
- **不應直接移植**：沒有給數值；大槳機的 yaw 誤差雜訊與反扭矩響應不同，要自己驗證。
- **4+1 轉譯（方法層次）**：4+1 的 yaw 誤差濾波主要在擋住進入反扭矩控制的雜訊；大槳升力馬達對 yaw 的反應本來就慢，濾波延遲佔總延遲的比例相對小，減少濾波換到的速度可能有限，雜訊卻會直接進升力馬達。若要實驗：比較 PIQY.P 的雜訊量、RATE.YDes→Y 延遲、RATE.YOut 波動與升力馬達輸出的抖動。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_YAW_FLTE`→`Q_A_RAT_YAW_FLTE`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_YAW_FLTE` | 存在 | Hz | 預設 2.5（AC_AttitudeControl_Multi.h:38）、Range 0–20〔韌體預設〕；官方 Step 3 給的起點值：非向量偏航 2.5、向量偏航 0〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_YAW_FLTT` | 存在 | Hz | 預設 20（AC_AttitudeControl_Multi.h:23）、Range 1–50〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_YAW_FLTD` | 存在 | Hz | 預設 20（AC_AttitudeControl_Multi.h:23）、Range 5–50〔韌體預設〕。 |

- **官方交叉驗證**：衝突（conflict）。兩邊各自的適用條件：官方 QuadPlane Step 3（首飛前的初始設定）對非向量偏航的 QuadPlane 明確給定 `Q_A_RAT_YAW_FLTE` 的值（與 874611a 預設相同），只有向量偏航（傾轉馬達）才設 0。作者（ArduCopter、「可能」、沒給數值）建議減少 yaw 誤差濾波讓 yaw 快一點。本專案 4+1 屬非向量偏航：官方 Step 3 的初值是官方給的起點〔官方原文〕，不是本專案建議值，套用前要確認目標韌體版本與機體；作者「可能減少」的建議只能當 SITL 實驗，並記錄雜訊與延遲的取捨。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（`Q_A_RAT_YAW_FLTE`：「0 for vectored yaw; 2.5 for other types of QuadPlanes」——ArduPilot Wiki, Tuning Process Instructions, Step 3〔官方原文，wiki commit `00305d7f49`；官方起點，不是本專案建議值〕）
  - [Plane 全參數表（latest） #q-a-rat-yaw-flte-yaw-axis-rate-controller-error-frequency-in-hz](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-yaw-flte-yaw-axis-rate-controller-error-frequency-in-hz)（範圍 0–20 Hz〔官方原文，全參數表〕）
- **驗證方式**：比較 FLTE 改動前後 PIQY.Err（濾波後）相對原始 Tar−Act 的相位延遲，以及 RATE.YDes→Y 的延遲與 PIQY.P 的雜訊量。
- **ASR 註記**：出處：影片 [00:24:48–00:25:00](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)；2026-10-26 第二輪已對原始 ASR 字幕核對：原話（24:51）近似「reduce the yaw error filtering」，前面帶 may（「可能」）的語氣，沒有給數值；「減少濾波＝提高截止頻率」是整理者的推論【推論】。

<a id="v3-37"></a>

#### V3-37 · [00:24:48–00:25:20](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意（字幕 25:00–25:20，原話近似「for small quads you won't need to adjust」）忠實，要修的是數字政策——「4+1 轉譯」的「照官方 Step 3」、官方交叉驗證欄的「具體作法以官方 Step 3 為準」與候選表各列的「官方 Step 3：`INS_GYRO_FILTER` 的一半」，等於把官方公式當成本專案做法，都改成官方原文標示（官方起點／公式，不是本專案建議值）。條目起點 24:48 和字幕 25:00 差 12 秒，在容許範圍內，沒有改。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：PID 濾波器（誤差、導數、目標濾波）是進階主題，作者放在付費課程；他說小機在這個階段通常不需要動它們。
- **適用條件**：小機（約 8 吋槳以下）。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_FLTE`、`ATC_RAT_RLL_FLTD`、`ATC_RAT_RLL_FLTT`
- **對 QuadPlane 可移植**：沒有可以直接移植的作法。
- **不應直接移植**：本專案兩型機都是作者口中的大機，「不需要動」不適用；874611a QuadPlane 的預設已把 `Q_A_RAT_RLL/PIT_FLTD` 設為 10 Hz（quadplane.cpp:584、588；韌體預設，不是建議值）。調法本片沒教，要另找官方文件或原始碼。
- **4+1 轉譯（方法層次）**：官方 Step 3 原文的做法是先依槳徑定 `INS_GYRO_FILTER`，再讓 PID 目標濾波與 D 濾波和它連動（[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`；是官方給的起點／公式，不是本專案建議值，套用前要確認目標韌體版本與機體）；Pioneer 與 Hero 槳徑不同要各自決定，Hero 的槳徑落在官方表列值之間，屬工程判斷。濾波截止和 `SCHED_LOOP_RATE`（本專案疊層的主迴圈頻率）有關，D 濾波不可接近 Nyquist。寫入前全表備份，HIL 逐次同意。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_FLTE`→`Q_A_RAT_RLL_FLTE`；`ATC_RAT_RLL_FLTD`→`Q_A_RAT_RLL_FLTD`；`ATC_RAT_RLL_FLTT`→`Q_A_RAT_RLL_FLTT`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_FLTE` | 存在 | Hz | 預設 0＝不濾（AC_AttitudeControl_Multi.h:115）〔韌體預設〕。 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | 函式庫 20（AC_AttitudeControl_Multi.h:23），QuadPlane 預設表 10（quadplane.cpp:584、588）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_RLL_FLTT` | 存在 | Hz | 預設 20（AC_AttitudeControl_Multi.h:23）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_PIT_FLTD` | 存在 | Hz | 函式庫 20（AC_AttitudeControl_Multi.h:23），QuadPlane 預設表 10（quadplane.cpp:584、588）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `INS_GYRO_FILTER` | 存在 | Hz | 補充：官方 Step 3 以它為 PID FLTT／FLTD 的基準。 Plane 預設 20（AP_InertialSensor.cpp:69）〔韌體預設〕；在陷波之後套用（AP_InertialSensor_Backend.cpp:219-265）；官方 Step 3 依槳徑給起點值〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_PIT_FLTT` | 存在 | Hz | 補充：官方 Step 3 列出的 PID 目標濾波之一。 預設 20（AC_AttitudeControl_Multi.h:23）〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |
  | `Q_A_RAT_YAW_FLTT` | 存在 | Hz | 補充：官方 Step 3 列出的 yaw 目標濾波。 預設 20（AC_AttitudeControl_Multi.h:23）、Range 1–50〔韌體預設〕；官方 Step 3 的起點公式：`INS_GYRO_FILTER` / 2〔官方原文：[Tuning Process Step 3](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)，wiki commit `00305d7f49`〕。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方要求所有 QuadPlane 在首飛前就依槳徑設好 PID 濾波器（Step 3），不分機體大小；作者說小機這階段不必動、大機屬進階。對本專案的大機，兩者都表示要處理，不衝突；官方 Step 3 原文給的是起點／公式〔官方原文〕，不是本專案建議值，套用前要確認目標韌體版本與機體。874611a 內建 QUICKTUNE 的 `QWIK_AUTO_FILTER` 預設也依 `INS_GYRO_FILTER` 自動設 FLTT／FLTD（AP_Quicktune.cpp:94-99、362-363）。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（依槳徑設 `INS_GYRO_FILTER`，並把 `Q_A_RAT_PIT/RLL_FLTD`、FLTT 與 `Q_A_RAT_YAW_FLTT` 設成 `INS_GYRO_FILTER` 的一半〔官方原文，wiki commit `00305d7f49`〕、`YAW_FLTE` 依構型；這些參數「critical to the tuning process」）
- **驗證方式**：在全表備份中確認 FLT\* 的實際值；用 PIQR 的 D、P 雜訊頻譜判斷 FLTD 是否太高或太低。
- **ASR 註記**：出處：影片 [00:24:48–00:25:20](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1488s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-38"></a>

#### V3-38 · [00:25:28–00:25:43](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1528s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 25:20–25:45；原話帶 hopefully 的保留語氣）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：rate PID 調好是所有上層控制器的基礎；作者預期不只 Acro，Stabilize、Loiter 等上層模式也會明顯變好。
- **適用條件**：多旋翼。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QSTABILIZE、QHOVER、QLOITER 都建立在 `Q_A_RAT_*` 上，可以移植。
- **不應直接移植**：作者只講 Stabilize、Loiter 等多旋翼模式會變好，沒有談轉換或固定翼；以下是整理者依 874611a 原始碼補的〔874611a 原始碼〕。純固定翼段（QTUN.Trn＝2 Done、VTOL 馬達停轉）不受 `Q_A_RAT_*` 影響，靠 `RLL_RATE_*`、`PTCH_RATE_*`；前轉換 AIRSPEED_WAIT／TIMER 段與 Q_ASSIST 段仍由 Q 姿態／角速度控制器穩定（AIRSPEED_WAIT 呼叫 `hold_hover()` 並把 throttle mix 給到滿權限，ArduPlane/quadplane.cpp:1598、1620；TIMER 段的註解寫明繼續穩定、並呼叫 `hold_stabilize()`，:1624-1627、1669；Q_ASSIST 觸發時轉換狀態設回 AIRSPEED_WAIT，:1493-1505），所以 Q rate 調參會影響轉換表現。
- **4+1 轉譯（方法層次）**：QSTABILIZE／QHOVER／QLOITER 都建立在 `Q_A_RAT_*` 上；4+1 的 QLOITER 還受前推（`Q_FWD_THR_USE`）、風標（`Q_WVANE_*`）與 `Q_LOIT_*` 影響。〔874611a 原始碼〕純固定翼段（QTUN.Trn＝2、VTOL 馬達停轉）不受 `Q_A_RAT_*` 影響，固定翼另有 `RLL_RATE_*`、`PTCH_RATE_*`；前轉換 AIRSPEED_WAIT／TIMER 段與 Q_ASSIST 段仍由 Q 姿態／角速度控制器穩定，Q rate 調參會影響轉換表現（quadplane.cpp:1598、1620、1624-1627、1669）；轉換 POSITION1 段的 Q angle P 依空速內插。這些是原始碼結論，不是作者的說法。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | 函式庫預設 0.135（AC_AttitudeControl_Multi.h:11），QuadPlane 預設表改 0.25（quadplane.cpp:582）〔韌體預設〕；板上實值以全表備份為準。 |

- **官方交叉驗證**：一致（consistent）。官方與作者一致：rate PID 是上層模式的基礎。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（穩定性最重要的參數是 Roll/Pitch/Yaw PID）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（roll／pitch 調好、GPS 與羅盤良好、振動可接受時，Loiter 不太需要調）
- **驗證方式**：調參前後比較 QLOITER 的 ANG 追蹤誤差、PSCN/PSCE 位置誤差。
- **ASR 註記**：出處：影片 [00:25:28–00:25:43](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1528s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-39"></a>

#### V3-39 · [00:25:57–00:26:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1557s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 25:52–26:52）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：小機提高 P、I、D 的整體增益通常就夠了；反應慢的大機可以靠 `D_FF` 減少延遲。但 `D_FF` 要和 PID 濾波器一起調、屬進階主題，作者說約 8 吋槳以下的業餘機不太需要，本片不教。
- **適用條件**：大小分界約 8 吋槳。
- **影片中的 Copter 參數**：`ATC_RAT_RLL_D_FF`、`ATC_RAT_PIT_D_FF`
- **對 QuadPlane 可移植**：「大機可以考慮 `D_FF`」的方向適用於本專案兩型機（22 吋、15 吋）。
- **不應直接移植**：作法與數值本片沒有給，不能補寫；要另找來源（官方文件、874611a 原始碼），並用待驗證的方式進行。
- **4+1 轉譯（方法層次）**：大機的延遲要先分清來源（濾波、馬達與槳、輸入整形），`D_FF` 只補「目標已知變化」的部分，補不到擾動響應，也不能修正推力權限不足。對 4+1，`D_FF` 排在 P、I、D、濾波與 notch 都定好之後，屬待驗證實驗；本片與官方都沒有作法，不能補寫步驟或數值。
- **Copter → QuadPlane 名稱對照**：`ATC_RAT_RLL_D_FF`→`Q_A_RAT_RLL_D_FF`；`ATC_RAT_PIT_D_FF`→`Q_A_RAT_PIT_D_FF`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_PIT_D_FF` | 存在 | s^2/rad | 預設 0；目標微分×`D_FF`，併入 FF 路徑；官方參數表標 advanced。 |
  | `Q_A_RAT_YAW_D_FF` | 存在 | s^2/rad | 預設 0。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁不提 `D_FF`；參數表標為 advanced。作者說的作法在付費課程，本知識庫無法取得。
  - [Plane 全參數表（latest） #q-a-rat-rll-d-ff-roll-derivative-feedforward-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-d-ff-roll-derivative-feedforward-gain)（只有參數表說明）
  - （已查無對應）OV、TP、QP、TR 四頁都沒有提 `D_FF` 或大機的延遲補償
- **驗證方式**：整體增益定好後，量 RATE.RDes→R 的延遲；延遲顯著時再實驗 `D_FF`，看延遲是否下降、PIQR.DFF 的雜訊是否可以接受。
- **ASR 註記**：出處：影片 [00:25:57–00:26:48](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1557s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-40"></a>

#### V3-40 · [00:26:48–00:27:29](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1608s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 26:52–27:35）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：姿態控制器是單純的比例控制器：roll／pitch 控相對地面的角度，yaw 控相對北的角度；（期望角−實際角）×P 得到目標角速率，再送進 rate 控制器。
- **適用條件**：概念說明。
- **影片中的 Copter 參數**：`ATC_ANG_RLL_P`、`ATC_ANG_PIT_P`、`ATC_ANG_YAW_P`
- **對 QuadPlane 可移植**：QuadPlane 用同一套 AC_AttitudeControl。
- **不應直接移植**：874611a 不是「單純 P」：`Q_A_ACC_*_MAX` 非 0 時改用 `sqrt_controller`（誤差小時近似 P、誤差大時被加速度上限的一半限制），只有 `ACC_MAX`＝0 時才是純比例（AC_AttitudeControl.cpp:1335-1361）。另外還有 `Q_A_INPUT_TC` 的輸入整形。
- **4+1 轉譯（方法層次）**：4+1 大機的 `ACC_MAX` 必須非 0（V3-44），所以 angle 層實際是 `sqrt_controller`：小誤差近似 P、大誤差受角加速度上限約束。QuadPlane 轉換 POSITION1 段還會依空速把 Q angle P 內插到固定翼的值，`THR_G_BOOST` 也會放大 angle P。判讀 angle P 時用小誤差、非轉換的懸停段。
- **Copter → QuadPlane 名稱對照**：`ATC_ANG_RLL_P`→`Q_A_ANG_RLL_P`；`ATC_ANG_PIT_P`→`Q_A_ANG_PIT_P`；`ATC_ANG_YAW_P`→`Q_A_ANG_YAW_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANG_RLL_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（AC_AttitudeControl.cpp:65）〔韌體預設〕；`ACC_MAX`≠0 時用 `sqrt_controller`；實際值乘 `angle_P_scale`（`THR_G_BOOST`、轉換 POSITION1）。 |
  | `Q_A_ANG_PIT_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12〔韌體預設〕；同 RLL。 |
  | `Q_A_ANG_YAW_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（Plane）〔韌體預設〕。 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:604）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_R_MAX`（cdeg/s²，×0.01）。 |
  | `Q_A_INPUT_TC` | 存在 | s | Plane 編譯預設 0.15（AC_AttitudeControl.cpp:9-11）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「角度誤差 → 角速率需求 → rate 控制器」與官方一致；官方沒說是「單純比例」。874611a 在 `ACC_MAX` 非 0 時用 `sqrt_controller`（大誤差時非線性，AC_AttitudeControl.cpp:1335-1361），另外還有輸入整形。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（`Q_A_ANG_RLL_P`／`PIT_P` 把期望角度轉成期望角速率，再送 rate 控制器）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（`Q_A_ANG_YAW_P` 是期望與實際航向誤差的增益）
  - [Plane 全參數表（latest） #q-a-ang-rll-p-roll-axis-angle-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-a-ang-rll-p-roll-axis-angle-controller-p-gain)（Range 3–12〔官方原文，全參數表〕）
- **驗證方式**：用 ANG（DesRoll−Roll）乘 `Q_A_ANG_RLL_P` 和 RATE.RDes 比較：小誤差時應接近，大誤差時 RDes 會低於線性值（`sqrt_controller` 生效）。
- **ASR 註記**：出處：影片 [00:26:48–00:27:29](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1608s)；2026-10-26 第二輪已對原始 ASR 字幕核對。ASR 可能把 ATT／attitude 寫成 "at"。

<a id="v3-41"></a>

#### V3-41 · [00:27:37–00:28:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1657s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 27:35–28:14；退回一到兩成是做法，不是設定值）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：在 Extended Tuning 調 Stabilize Roll／Pitch／Yaw 的 P：越大對角度誤差越積極，太大會在角度軸振盪；同樣加到出現振盪跡象，再退回一到兩成。
- **適用條件**：rate 控制器已經調好。
- **影片中的 Copter 參數**：`ATC_ANG_RLL_P`、`ATC_ANG_PIT_P`、`ATC_ANG_YAW_P`
- **對 QuadPlane 可移植**：可移植的只有「angle P 太高會在角度軸振盪、要看 log 判讀」的概念。官方沒有角度 P 推到振盪的程序；作者「加到振盪再退 10–20 %」只能當 SITL 流程外實驗，不當 4+1 做法。
- **不應直接移植**：在 SITL／HIL 找到的上限是模型的上限；在 HIL 每次寫入都要同意＋備份。
- **4+1 轉譯（方法層次）**：4+1 大機的 angle P 上限常由手感與推力權限決定，不一定要推到振盪。調 angle P 前確認 rate 層已定、且不飽和。angle P、`Q_A_INPUT_TC`、`ACC_MAX` 一起決定手感，三者分開調、一次只改一個。
- **Copter → QuadPlane 名稱對照**：`ATC_ANG_RLL_P`→`Q_A_ANG_RLL_P`；`ATC_ANG_PIT_P`→`Q_A_ANG_PIT_P`；`ATC_ANG_YAW_P`→`Q_A_ANG_YAW_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANG_RLL_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（AC_AttitudeControl.cpp:65）〔韌體預設〕；`ACC_MAX`≠0 時用 `sqrt_controller`；實際值乘 `angle_P_scale`（`THR_G_BOOST`、轉換 POSITION1）。 |
  | `Q_A_ANG_PIT_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12〔韌體預設〕；同 RLL。 |
  | `Q_A_ANG_YAW_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（Plane）〔韌體預設〕。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。ANG P 的效果描述與作者一致，但官方沒有「加到振盪再退」的程序；官方傾向不必調到最緊（QAUTOTUNE 段的下修建議）。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（ANG P 高＝反應更靈敏、低＝更平順；太高會振盪、太低會遲鈍）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)
  - [QuadPlane Tuning Process #using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)（QAUTOTUNE 若給出偏高的 ANG P，多數機可下修，以免過於靈敏）
- **驗證方式**：逐步加 `Q_A_ANG_*_P` 後，看 ANG／ATT 的 DesRoll 對 Roll 的過衝與殘振；確認同時段 rate 迴圈沒有飽和（PIQR.Flags）。
- **ASR 註記**：出處：影片 [00:27:37–00:28:12](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1657s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-42"></a>

#### V3-42 · [00:28:14–00:28:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1694s) · D VTOL 姿態與命令整形 · 作者示範

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 28:14–29:01）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：在 Mission Planner 的 Review a Log 看 ATT 的 DesRoll／DesPitch／DesYaw 對照 Roll／Pitch／Yaw，有振盪或過衝代表姿態 P 太高；各軸分開調，完全對稱的機體 roll、pitch 可能相同。
- **適用條件**：Copter 的 log。
- **影片中的 Copter 參數**：`ATC_ANG_RLL_P`、`ATC_ANG_PIT_P`、`ATC_ANG_YAW_P`
- **對 QuadPlane 可移植**：874611a 的 ArduPlane 也記 ATT（TimeUS,DesRoll,Roll,DesPitch,Pitch,DesYaw,Yaw,AEKF；`AP_AHRS`/LogStructure.h:170）；Q 模式下 ATT 的 Des 取自 QuadPlane 姿態目標（ArduPlane/Log.cpp:20-22），VTOL 段另有主迴圈速率的 ANG。
- **不應直接移植**：ATT 的記錄速率受 `LOG_BITMASK` 影響；QuadPlane 不對稱（翼展），roll、pitch 幾乎不可能相同。
- **4+1 轉譯（方法層次）**：VTOL 段優先用 ANG（主迴圈速率，需 VTOL 視角），ATT（預設 25 Hz）當交叉檢查。HIL 板 ATT.AEKF＝10，姿態是模擬真值；真機上 ATT 來自 EKF。4+1 不對稱，roll、pitch 分開報告過衝與整定時間。
- **Copter → QuadPlane 名稱對照**：`ATC_ANG_RLL_P`→`Q_A_ANG_RLL_P`；`ATC_ANG_PIT_P`→`Q_A_ANG_PIT_P`；`ATC_ANG_YAW_P`→`Q_A_ANG_YAW_P`。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANG_RLL_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（AC_AttitudeControl.cpp:65）〔韌體預設〕；`ACC_MAX`≠0 時用 `sqrt_controller`；實際值乘 `angle_P_scale`（`THR_G_BOOST`、轉換 POSITION1）。 |
  | `Q_A_ANG_PIT_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12〔韌體預設〕；同 RLL。 |
  | `Q_A_ANG_YAW_P` | 存在 | 無 @Units（角度誤差 rad → 期望角速率 rad/s） | 預設 4.5（AC_AttitudeControl.h:15）、Range 3–12（Plane）〔韌體預設〕。 |
  | `LOG_BITMASK` | 存在 | bitmask（無單位） | Plane 預設 65535（ArduPlane/config.h:179；bit0–15，不含 bit19/20/22）〔韌體預設〕；PIQx 跟 ATT 速率（bit0 25 Hz／bit1 10 Hz／bit20 主迴圈）；RATE、ANG、QTUN 不受控制。HIL 改它要同意＋備份。 |

- **官方交叉驗證**：一致（consistent）。官方建議的就是這個方法。官方頁面寫的欄位名是「DesPit」，874611a 的 ATT 欄位是 DesPitch（`AP_AHRS`/LogStructure.h:170），以 log 的 FMT 為準。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（畫 dataflash 的 ATT：DesRoll 對 Roll、DesPit 對 Pitch；增穩模式下實際應緊跟期望）
- **驗證方式**：VTOL 段優先用 ANG（速率較高）的 DesRoll 對 Roll；另外用 ATT 交叉檢查；分軸報告過衝 % 與整定時間。
- **ASR 註記**：出處：影片 [00:28:14–00:28:53](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1694s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-43"></a>

#### V3-43 · [00:28:53–00:29:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1733s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 29:01–29:45）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：姿態 P 下方的 roll／pitch／yaw Accel Max，限制姿態控制器能要求的最大角加速度；角度誤差大到 P 算出的值超過上限時就被限住。這個值要依機體能力設定，大機算對很關鍵（算法作者放在付費課程）。
- **適用條件**：Copter 的 Mission Planner 介面。
- **影片中的 Copter 參數**：`ATC_ACCEL_R_MAX`、`ATC_ACCEL_P_MAX`、`ATC_ACCEL_Y_MAX`
- **對 QuadPlane 可移植**：概念可以移植；874611a 是 `Q_A_ACC_R_MAX`／P／Y，單位 deg/s/s，0＝Disabled（AC_AttitudeControl.cpp:175-203）。QuadPlane 預設表為 400／400／100（quadplane.cpp:603-606）。
- **不應直接移植**：舊版 Copter 的 `ATC_ACCEL_*_MAX` 單位是 centideg/s/s，數字不能直接搬；計算方法本片沒教。
- **4+1 轉譯（方法層次）**：4+1 大機依官方槳徑規則初設，並考慮酬載重量比（官方 Step 13）。`ACC_MAX` 同時決定輸入整形與 angle 層 `sqrt_controller` 的加速度參數，會影響手感與大誤差時的回正速度。要先用 Log 驗證：對 RATE.R 微分得實際角加速度峰值，和設定值比較；實際跟不上（馬達飽和）就是設太高。單位是 deg/s²；4.6.3 的舊名 `Q_A_ACCEL_*_MAX` 是 cdeg/s²，差 100 倍，不可直接搬。
- **Copter → QuadPlane 名稱對照**：`ATC_ACCEL_R_MAX`→`Q_A_ACC_R_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）；`ATC_ACCEL_P_MAX`→`Q_A_ACC_P_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）；`ATC_ACCEL_Y_MAX`→`Q_A_ACC_Y_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:604）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_R_MAX`（cdeg/s²，×0.01）。 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:605）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_P_MAX`。 |
  | `Q_A_ACC_Y_MAX` | 存在 | deg/s/s | 函式庫 270（AC_AttitudeControl.h:23）、QuadPlane 預設表 100（quadplane.cpp:606）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_Y_MAX`。 |

- **官方交叉驗證**：一致（consistent）。官方也要求依機體設定（以槳徑表初設、再依手感與酬載調低），與作者一致；計算方法官方用槳徑表，作者的算法在付費課程，本知識庫無法取得。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（依槳徑給 `Q_A_ACC_P_MAX`／`R_MAX`／`Y_MAX` 初值；對調參「critical」）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（QAUTOTUNE 會設成量測到的最大值，多數飛手會想大幅降低；大型直掛酬載依最小／最大起飛重量比縮放；QUICKTUNE 不改）
  - [Plane 全參數表（latest） #q-a-acc-r-max-acceleration-max-for-roll](https://ardupilot.org/plane/docs/parameters.html#q-a-acc-r-max-acceleration-max-for-roll)（單位 deg/s²；0＝Disabled）
- **驗證方式**：對 RATE.R 微分估實際最大角加速度，和設定值比較；看大誤差時 RATE.RDes 是否被限住（斜率等於 `ACC_MAX`）以及 RATE.ROut 是否飽和。若實際加速度跟不上設定值，就代表設太高（一般原理推論）。
- **ASR 註記**：出處：影片 [00:28:53–00:29:34](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1733s)；2026-10-26 第二輪已對原始 ASR 字幕核對。作者用 MP 介面名稱「Accel Max」；874611a 的註解說 Copter 版已從 `ACCEL_R_MAX`（cdeg/s/s）改成 `ACC_R_MAX`（deg/s/s）。

<a id="v3-44"></a>

#### V3-44 · [00:29:34–00:30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1774s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 29:45–30:23）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：只有約 8 吋槳以下的小型業餘機可以把 Accel Max 設 0、停用限制：這類機反應夠快，正常飛行中 P 要求的角加速度不會超過機體能力。大機不要這樣做，要算出正確值。
- **適用條件**：大小以約 8 吋槳為界。
- **影片中的 Copter 參數**：`ATC_ACCEL_R_MAX`、`ATC_ACCEL_P_MAX`、`ATC_ACCEL_Y_MAX`
- **對 QuadPlane 可移植**：對本專案兩型機的結論是：不要設 0。
- **不應直接移植**：「小機可以設 0」的捷徑不適用；設 0 也會讓 874611a 的姿態控制器改成純 P（AC_AttitudeControl.cpp:1341-1345），並影響輸入整形。
- **4+1 轉譯（方法層次）**：兩型機都不要設 0：設 0 會關掉輸入整形的角加速度限制，並讓 874611a 的 angle 層退回純 P（AC_AttitudeControl.cpp:1341-1345），大槳機會被要求做出馬達給不了的角加速度、容易飽和。從全表備份確認三軸都非 0。
- **Copter → QuadPlane 名稱對照**：`ATC_ACCEL_R_MAX`→`Q_A_ACC_R_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）；`ATC_ACCEL_P_MAX`→`Q_A_ACC_P_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）；`ATC_ACCEL_Y_MAX`→`Q_A_ACC_Y_MAX`（舊 Copter 單位 cdeg/s²；874611a 為 deg/s²）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:604）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_R_MAX`（cdeg/s²，×0.01）。 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s | 函式庫 1100（AC_AttitudeControl.h:22）、QuadPlane 預設表 400（quadplane.cpp:605）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_P_MAX`。 |
  | `Q_A_ACC_Y_MAX` | 存在 | deg/s/s | 函式庫 270（AC_AttitudeControl.h:23）、QuadPlane 預設表 100（quadplane.cpp:606）〔韌體預設〕；0＝Disabled；4.6.3 舊名 `Q_A_ACCEL_Y_MAX`。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有討論設 0；但官方對所有表列槳徑都給非 0 初值，Step 13 也說多數情況要再降低，方向與作者「大機不要設 0」一致。
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（各槳徑都給非 0 初值）
  - [Plane 全參數表（latest） #q-a-acc-r-max-acceleration-max-for-roll](https://ardupilot.org/plane/docs/parameters.html#q-a-acc-r-max-acceleration-max-for-roll)（0＝Disabled）
- **驗證方式**：從全表備份確認三個值都不是 0；做大幅角度指令時看 RATE.RDes 的斜率是否受限，以及馬達有沒有飽和（PIQx.Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **ASR 註記**：出處：影片 [00:29:34–00:30:16](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1774s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-45"></a>

#### V3-45 · [00:30:16–00:30:58](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意與公式（字幕 30:23–31:04，原話近似「divided by 80% of the maximum thrust」）忠實，要修的是數字政策——(1) 作者原意與適用條件裡的 k＝0.8（八成定高、兩成留給控制）標成作者取值（Copter），未經官方或本專案驗證、不可當通過判準；原話稱這是一種好的算法，沒有說是經驗值，「經驗取值／經驗法則」是整理者的定性；(2)「不應直接移植」裡拿來比較的角度值改成對照 `Q_A_ANGLE_MAX` 的韌體預設（AC_AttitudeControl.cpp:26）；(3)「驗證方式」的「是否還留有約 20 % 裕度」把作者的裕度當判準，改成只記錄實際裕度、對照 874611a 常數 0.8。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：最大傾角要讓機體在該角度仍有足夠推力定高並保有控制力。作者的估法是：傾角上限＝arccos(重量÷(k×最大推力))，他取 k＝0.8，也就是只用八成推力定高、留兩成給控制；k 是作者取值，未經驗證。（依數字政策：k＝0.8 是作者取值（Copter），未經官方或本專案驗證，不可當通過判準。）
- **適用條件**：作者給的估算方法（原話稱為一種好的算法；「經驗法則」是整理者的定性），針對多旋翼；其中 k＝0.8 是作者取值（Copter），未經官方或本專案驗證，不可當通過判準。
- **影片中的 Copter 參數**：`ANGLE_MAX`
- **對 QuadPlane 可移植**：「保留推力裕度」的思路與公式可以拿來估 Q 模式的上限。【本專案工程推論】若推力線性化（`Q_M_THST_EXPO`）正確，懸停油門 `Q_M_THST_HOVER` ≈ W/Tmax，公式近似為 arccos(`Q_M_THST_HOVER` / k)。k 是推力裕度：作者取 0.8（作者取值，Copter；未經官方或本專案驗證，不可當通過判準）；4+1 的 k 由使用者依推力資料決定，不預設 0.8。（874611a 在定位類模式另有一個用固定常數 0.8（韌體常數，不是建議值；AC_AttitudeControl.h:35）的動態傾角上限，見〈官方交叉驗證〉；那是韌體行為，不是這個靜態估算該用的裕度。）
- **不應直接移植**：這不是官方要求。QuadPlane 的懸停推重比通常偏低，算出來可能遠小於 `Q_A_ANGLE_MAX` 的韌體預設（AC_AttitudeControl.cpp:26；韌體預設，不是建議值）；4+1 在位置模式可以用前推馬達取代低頭（`Q_FWD_THR_USE`、`Q_FWD_PIT_LIM`），pitch 的需求和 roll 不同。HIL／SITL 的推力來自模型，真機要用推力台資料。
- **4+1 轉譯（方法層次）**：4+1 的方法：(1) 用學到的懸停推力（`Q_M_THST_HOVER` 或 QTUN.ThH）估懸停推重比，前提是推力線性化（`Q_M_THST_EXPO`、電壓範圍）正確；(2) 依推力裕度思路估一個傾角上限，再和 `Q_A_ANGLE_MAX`、固定翼角度限制取較小者；(3) 4+1 在位置模式可用前推取代低頭（`Q_FWD_THR_USE`、`Q_FWD_PIT_LIM`），pitch 前傾需求因此和 roll 不同；(4) 懸停推力比若超出官方 Step 7 的正常範圍，算出的上限會很小，問題在動力系統或 yaw bias，不在參數。QLOITER 等定位模式韌體已動態限角，QSTABILIZE／QHOVER 沒有，需靠 `Q_A_ANGLE_MAX` 與固定翼限制。HIL／SITL 的推力來自 S1d 模型，真機要推力台資料。要先用 Log 驗證：傾斜飛行時 MOTB.ThrAvMx、ThrOut、QTUN.ThO 的裕度、PIQx.Flags bit0 與 RATE.xOut 是否接近 ±1，以及高度是否掉（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當推力裕度指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **Copter → QuadPlane 名稱對照**：`ANGLE_MAX`→`Q_A_ANGLE_MAX`（Copter 4.5/4.6 為 cdeg；874611a 為 deg）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANGLE_MAX` | 存在 | deg | 預設 30、Range 10–80（AC_AttitudeControl.cpp:26、157-164）〔韌體預設〕；4.6.3 舊名 `Q_ANGLE_MAX`（cdeg）；HIL 內嵌預設檔只有舊名，被靜默略過。 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（0–1，推力域） | 函式庫預設 0.35、Range 0.125–0.6875（AP_MotorsMulticopter.h:10、12-13）〔韌體預設〕；`Q_M_HOVER_LEARN` 為 2 時學習並在上鎖時存檔。 |
  | `Q_M_THST_EXPO` | 存在 | 無單位（曲線指數） | 函式庫預設 0.65（AP_MotorsMulticopter.h:9）〔韌體預設〕；官方 Step 1：沒有推力台資料不要設超過 0.75〔官方原文：[Tuning Process Step 1](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)，wiki commit `00305d7f49`〕。 |
  | `Q_FWD_THR_USE` | 存在 | 無單位（列舉） | 預設 0（Off；quadplane.cpp:527-532）〔韌體預設〕；1 位置控制 Q 模式、2 除 QAUTOTUNE／QACRO 外的 Q 模式。 |
  | `Q_FWD_PIT_LIM` | 存在 | deg | 預設 3、Range 0–5（quadplane.cpp:518-525）〔韌體預設〕。 |
  | `Q_A_ANG_LIM_TC` | 存在 | 無 @Units（依濾波公式為秒，推論） | 補充：874611a 定高傾角上限 acos(throttle÷(0.8×`thr_max`)) 的濾波時間常數（AC_AttitudeControl_Multi.cpp:350-363），與作者公式同一個 80% 規則。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方頁面沒有給 arccos 公式，但官方參數表有「為維持高度而限制傾角」的機制（`Q_A_ANG_LIM_TC`）。874611a 原始碼：AC_AttitudeControl_Multi::`update_althold_lean_angle_max`() 以 acos(`throttle_in` ÷ (0.8 × `throttle_thrust_max`)) 計算定高傾角上限，0.8 是韌體常數 `AC_ATTITUDE_CONTROL_ANGLE_LIMIT_THROTTLE_MAX`（不是建議值；AC_AttitudeControl.h:35；AC_AttitudeControl_Multi.cpp:350-363），再以 `Q_A_ANG_LIM_TC` 濾波。這個上限用在位置控制器（AC_PosControl.cpp:571、763、1570）與 QLOITER 的飛手傾角（mode_qloiter.cpp:116），QSTABILIZE／QHOVER 不用。也就是說韌體已在定位類模式依「當下油門」動態套用同一個 80% 規則；作者的公式等於用懸停推重比把它做成靜態上限。
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)（VTOL 模式 pitch／roll 上限取 `Q_A_ANGLE_MAX` 與固定翼限制 `PTCH_LIM_MAX_DEG`、`PTCH_LIM_MIN_DEG`、`ROLL_LIMIT_DEG` 的較小者；`Q_OPTIONS` bit14 可只用 `Q_A_ANGLE_MAX`；`Q_BCK_PIT_LIM` 另限後仰）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_A_ANGLE_MAX`、`Q_A_ANG_LIM_TC` 屬輸入整形參數）
  - [Plane 全參數表（latest） #q-a-ang-lim-tc-angle-limit-to-maintain-altitude-time-constant](https://ardupilot.org/plane/docs/parameters.html#q-a-ang-lim-tc-angle-limit-to-maintain-altitude-time-constant)（參數名稱就是「為維持高度的傾角限制」時間常數）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（學到的 `Q_M_THST_HOVER` 偏高表示推力不足）
- **驗證方式**：從 QTUN.ThH（學到的懸停油門）與 `Q_M_THST_HOVER` 代入公式估上限；在傾斜飛行時記錄 QTUN.ThO 與 MOTB.ThrAvMx、MOTB.ThrOut 的實際推力裕度（`MOTB.ThLimit` 只在有啟用電流限制時當參考；只記錄，不設通過門檻；可對照 874611a 常數 `AC_ATTITUDE_CONTROL_ANGLE_LIMIT_THROTTLE_MAX`＝0.8，AC_AttitudeControl.h:35，韌體常數，不是建議值），以及高度有沒有掉（QTUN.Alt 對 DAlt）。
- **ASR 註記**：出處：影片 [00:30:16–00:30:58](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1816s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-46"></a>

#### V3-46 · [00:30:58–00:31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1858s) · D VTOL 姿態與命令整形 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意（字幕 31:04–31:35，原話近似「for most applications I would recommend」）忠實，要修的是數字政策——作者的傾角上限設定值不記：作者原意改成「偏好比公式值保守的上限（數值不記）」，「不應直接移植」與官方交叉驗證欄裡作者的上限值改成對照韌體預設與「官方頁面沒有建議特定上限」；作者判斷「角度太大」的門檻也不記。`Q_A_ANGLE_MAX` 的韌體預設 30 附了行號，保留。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：推重比高的機體用公式可能算出很大的傾角；作者認為多數應用用不到那麼大，偏好較保守的上限（數值不記），理由是即使機體能定高，大傾角也會讓飛手看了不安。
- **適用條件**：多旋翼的應用經驗。
- **影片中的 Copter 參數**：`ANGLE_MAX`
- **對 QuadPlane 可移植**：「上限取公式值與實務需求的較小者」可以移植；874611a 的 `Q_A_ANGLE_MAX` 預設 30°（AC_AttitudeControl.cpp:26、157-164；韌體預設，不是建議值）。
- **不應直接移植**：QuadPlane 的實際上限可能由推力或固定翼限制決定，可能低於 `Q_A_ANGLE_MAX` 的韌體預設；作者偏好比公式值保守的上限（數值不記），那是作者的偏好，不是規範。
- **4+1 轉譯（方法層次）**：4+1 實際有效的傾角上限是多個限制的最小值：`Q_A_ANGLE_MAX`、固定翼 `ROLL_LIMIT_DEG`／`PTCH_LIM_*`（未設 `Q_OPTIONS` bit14 時）、`Q_P_ANGLE_MAX`（自駕）、`Q_LOIT_ANG_MAX`（QLOITER 飛手）、以及定位模式依推力裕度的動態上限（V3-45）。作業需求（抗風、定點）決定要多大，推力裕度決定能多大。
- **Copter → QuadPlane 名稱對照**：`ANGLE_MAX`→`Q_A_ANGLE_MAX`（Copter 4.5/4.6 為 cdeg；874611a 為 deg）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANGLE_MAX` | 存在 | deg | 預設 30、Range 10–80（AC_AttitudeControl.cpp:26、157-164）〔韌體預設〕；4.6.3 舊名 `Q_ANGLE_MAX`（cdeg）；HIL 內嵌預設檔只有舊名，被靜默略過。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方頁面沒有建議特定上限；874611a 的 `Q_A_ANGLE_MAX` 預設 30（AC_AttitudeControl.cpp:24-27、157-164），這是韌體預設，不是官方建議，也不是本專案建議值。
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)（上限取較小者，沒有建議值）
  - [Plane 全參數表（latest） #q-a-angle-max-angle-max](https://ardupilot.org/plane/docs/parameters.html#q-a-angle-max-angle-max)（單位 degrees、10–80〔官方原文，全參數表〕）
  - （已查無對應）官方頁面沒有建議特定上限
- **驗證方式**：比較 V3-45 的公式值與 `Q_A_ANGLE_MAX`；在 QLOITER 強風或急停時看 ATT.Roll／Pitch 的峰值是否接近上限，以及同時的推力裕度。
- **ASR 註記**：出處：影片 [00:30:58–00:31:33](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1858s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v3-47"></a>

#### V3-47 · [00:31:33–00:32:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意（字幕 31:35–32:06，以及 32:31–32:47 的總結（和 [V3-48](#v3-48) 重疊）；原話近似「it's in centidegrees」）忠實，要修的是數字政策——作者的 `ANGLE_MAX` 設定值不記：作者原意改成「作者版本的 `ANGLE_MAX` 以 centidegree 計」，「不應直接移植」改成「照影片以 centidegree 數值寫進 874611a 的 `Q_A_ANGLE_MAX` 會超出範圍」。表格裡 HIL 內嵌預設檔的 `Q_ANGLE_MAX` 3000 是本專案的檔案事實，不是作者數字，保留。條目結束點 32:47 不改：第二輪核對時沒有給更正值，之後確認 32:31–32:47 作者又總結一次（重講 `ANGLE_MAX` 以 centidegree 計、`PSC_ANGLE_MAX` 設 0 沿用 `ANGLE_MAX`），結束點有字幕依據；32:08 起的 Loiter 傾角上限屬 [V3-48](#v3-48)。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：在 Full Parameter List 設 `ANGLE_MAX`（作者的版本以 centidegree 計），並把 `PSC_ANGLE_MAX`（位置保持模式的傾角上限）設 0，讓它沿用 `ANGLE_MAX`。
- **適用條件**：作者當時的 Copter 版本（約 4.5／4.6），`ANGLE_MAX` 用 centidegree。
- **影片中的 Copter 參數**：`ANGLE_MAX`、`PSC_ANGLE_MAX`
- **對 QuadPlane 可移植**：「位置控制器的傾角上限沿用姿態上限」可以移植：`Q_P_ANGLE_MAX`＝0 代表用 `ANGLE_MAX`（AC_PosControl.cpp:118-125）。
- **不應直接移植**：單位不同：照影片以 centidegree 數值寫進 874611a 的 `Q_A_ANGLE_MAX`（deg、Range 10–80，AC_AttitudeControl.cpp:157-164；韌體範圍，不是建議值）會超出範圍。QSTABILIZE 的傾角預設還受 `ROLL_LIMIT_DEG`、`PTCH_LIM_MAX_DEG`／`PTCH_LIM_MIN_DEG` 限制，除非設 `Q_OPTIONS` bit14（mode_qstabilize.cpp:30-38、90-101）。
- **4+1 轉譯（方法層次）**：4+1 的作法：在 874611a 以度為單位設 `Q_A_ANGLE_MAX`，`Q_P_ANGLE_MAX` 用 0 讓自駕沿用它；再決定 Q 模式要不要受固定翼角度限制（`Q_OPTIONS` bit14），這會改變 QSTABILIZE／QHOVER 滿桿的實際上限。從 4.6.3 原廠參數檔搬值時，必須做名稱與單位換算，寫入不存在的名字要大聲失敗（CLAUDE#14）。
- **Copter → QuadPlane 名稱對照**：`ANGLE_MAX`→`Q_A_ANGLE_MAX`（Copter 4.5/4.6 為 cdeg；874611a 為 deg）；`PSC_ANGLE_MAX`→`Q_P_ANGLE_MAX`（deg；0＝沿用 `ANGLE_MAX`）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANGLE_MAX` | 存在 | deg | 預設 30、Range 10–80（AC_AttitudeControl.cpp:26、157-164）〔韌體預設〕；4.6.3 舊名 `Q_ANGLE_MAX`（cdeg）；HIL 內嵌預設檔只有舊名，被靜默略過。 |
  | `Q_P_ANGLE_MAX` | 存在 | deg | 預設 0＝用 `Q_A_ANGLE_MAX`；Range 0–45（AC_PosControl.cpp:118-125）。 |
  | `Q_OPTIONS` | 存在 | bitmask（無單位） | bit14：Q 模式忽略固定翼角度限制、只用 `Q_A_ANGLE_MAX`（mode_qstabilize.cpp:30-38）。 |
  | `ROLL_LIMIT_DEG` | 存在 | deg | 預設 45（ArduPlane/config.h:155）〔韌體預設〕；未設 `Q_OPTIONS` bit14 時 QSTABILIZE／QHOVER roll 上限取 min(此值, `Q_A_ANGLE_MAX`)。 |
  | `PTCH_LIM_MAX_DEG` | 存在 | deg | 預設 20（ArduPlane/config.h:158）〔韌體預設〕；抬頭上限同樣取較小者。 |
  | `PTCH_LIM_MIN_DEG` | 存在 | deg | 預設 −25（ArduPlane/config.h:161）〔韌體預設〕；低頭上限同樣取較小者。 |
  | `Q_ANGLE_MAX` | **不存在** | （874611a 不存在；4.6.3 為 centidegrees） | 補充（舊名）：ArduPlane 4.6.3 的名稱，單位 cdeg、範圍 1000–8000；874611a 不存在此名，只有 EEPROM 舊值在升級開機時 ×0.01 搬到 `Q_A_ANGLE_MAX`（AC_AttitudeControl.cpp:1156-1172）。HIL 內嵌預設檔仍有 `Q_ANGLE_MAX` 3000，被靜默略過（[`data/S1.md`](./data/S1.md)）。 |

- **官方交叉驗證**：衝突（conflict）。單位衝突，依版本分開寫：作者（ArduCopter 約 4.5／4.6）的 `ANGLE_MAX` 是 centidegree；原廠參數檔所在的 ArduPlane 4.6.3，`Q_ANGLE_MAX` 也是 centidegree；Pioneer 出廠 4.7.1、本專案 874611a 與 latest 文件的 `Q_A_ANGLE_MAX` 是 degree。對 874611a 只能用 `Q_A_ANGLE_MAX`＋度；舊名 `Q_ANGLE_MAX` 在 874611a 不存在（`PARAM_SET` 會被拒、defaults 檔會被靜默略過），只有 EEPROM 裡的舊值會在升級後開機時自動 ×0.01 轉換（AC_AttitudeControl.cpp:1156-1191）。「位置控制器上限設 0、沿用 `ANGLE_MAX`」與官方說明一致（`Q_P_ANGLE_MAX`＝0）。另外 QSTABILIZE／QHOVER 的 roll／pitch 上限還要取固定翼限制的較小者，除非設 `Q_OPTIONS` bit14。
  - [Plane 全參數表（latest） #q-a-angle-max-angle-max](https://ardupilot.org/plane/docs/parameters.html#q-a-angle-max-angle-max)（latest V4.8.0-dev：單位 degrees、範圍 10.0–80.0〔官方原文，全參數表〕）
  - [Plane 全參數表（latest） #q-p-angle-max-position-control-angle-max](https://ardupilot.org/plane/docs/parameters.html#q-p-angle-max-position-control-angle-max)（設 0＝用 `ANGLE_MAX`）
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)（VTOL 模式取 `Q_A_ANGLE_MAX` 與固定翼限制的較小者；`Q_OPTIONS` bit14）
  - [parameters-Plane-stable-V4.6.3.html](https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.6.3.html)（V4.6.3：`Q_ANGLE_MAX` 單位 centidegrees、範圍 1000–8000〔官方原文，全參數表 V4.6.3〕）
- **驗證方式**：參數寫入前用 vtol_hil.params 的名字與範圍檢查（寫入值以 deg 為單位）；QSTABILIZE 滿桿時看 ATT.DesRoll／DesPitch 的上限，是 min(`Q_A_ANGLE_MAX`, `ROLL_LIMIT_DEG`) 還是 `Q_A_ANGLE_MAX`，和 `Q_OPTIONS` 的設定是否一致。
- **ASR 註記**：出處：影片 [00:31:33–00:32:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1893s)；2026-10-26 第二輪已對原始 ASR 字幕核對：作者明說他版本的 `ANGLE_MAX` 以 centidegree 計（整理者依參數名推定是 Copter 4.5／4.6）；874611a（4.8）的 Copter 版已是 `ATC_ANGLE_MAX`（deg）。

<a id="v3-48"></a>

#### V3-48 · [00:32:08–00:32:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1928s) · F VTOL 水平（Loiter／航點） · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 31:33 → 32:08（Loiter 傾角上限從字幕 32:08 才開始，原起點早 35 秒）；類型由「作者陳述」改為「作者意見」（作者明說不建議設 0，主張設成與 `ANGLE_MAX` 相同）。先前「Loiter 上限的數值可能是轉述時和 `ANGLE_MAX` 混在一起」的疑點已釐清：ASR（約 32:31–32:47）證實是作者自己說的——他把 Loiter 傾角上限設成與 `ANGLE_MAX` 相同的值，而且是用 centidegree 形式唸出來的；字面值和 874611a 的單位（deg、0–45，AC_Loiter.cpp:29-37）確實衝突。依數字政策，作者原意、官方交叉驗證與 ASR 註記都不記這個數值，並刪掉舊註記裡依轉述筆記推定的數值，以及「逐字原話無法核對」等字句。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者不建議把 Loiter 的傾角上限設 0：設 0 只會用 `ANGLE_MAX` 的 2/3，Loiter 會比 Stabilize 遲鈍。他主張設成和 `ANGLE_MAX` 相同，讓各模式手感一致。但他唸的是 centidegree 形式的數字，而 Copter 的 `LOIT_ANG_MAX` 單位是 deg、範圍 0–45（AC_Loiter.cpp:29-37），字面值不能照抄。
- **適用條件**：Copter 的 Loiter。
- **影片中的 Copter 參數**：`LOIT_ANG_MAX`、`ANGLE_MAX`、`PSC_ANGLE_MAX`
- **對 QuadPlane 可移植**：「QLOITER 傾角上限和 QSTABILIZE 一致、手感才一致」的想法可以移植；874611a 的 `Q_LOIT_ANG_MAX` 設 0 時也是用 `Q_P_ANGLE_MAX`／`Q_A_ANGLE_MAX` 的 2/3（AC_Loiter.cpp:29-37、231-240）。
- **不應直接移植**：874611a 的 QuadPlane 預設表把 `Q_LOIT_ANG_MAX` 設成 15°（quadplane.cpp:595），預設不是 0。單位是 deg，不是 centideg。大型 QuadPlane 讓 QLOITER 用到上限傾角是否恰當，要依推力裕度與作業需求決定（工程判斷）。
- **4+1 轉譯（方法層次）**：4+1 可以追求 QLOITER 與 QSTABILIZE 手感一致，但要依推力裕度與作業需求決定；QLOITER 的實際上限是 `Q_LOIT_ANG_MAX` 有效值與定位推力裕度上限的較小者。先從全表備份讀現值，在 SITL 比較 QLOITER 與 QSTABILIZE 滿桿時的 ATT.DesRoll／DesPitch 上限。
- **Copter → QuadPlane 名稱對照**：`LOIT_ANG_MAX`→`Q_LOIT_ANG_MAX`（deg，0–45）；`ANGLE_MAX`→`Q_A_ANGLE_MAX`（Copter 4.5/4.6 為 cdeg；874611a 為 deg）；`PSC_ANGLE_MAX`→`Q_P_ANGLE_MAX`（deg；0＝沿用 `ANGLE_MAX`）。以上 Copter 名都有 QuadPlane 對應（依 874611a 參數名清單核對）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_ANG_MAX` | 存在 | deg | QuadPlane 預設表 15（quadplane.cpp:595）〔韌體預設〕；0＝取有效上限的 2/3（AC_Loiter.cpp:231-240）；Range 0–45（AC_Loiter.cpp:29-37）。 |
  | `Q_P_ANGLE_MAX` | 存在 | deg | 預設 0＝用 `Q_A_ANGLE_MAX`；Range 0–45（AC_PosControl.cpp:118-125）。 |
  | `Q_A_ANGLE_MAX` | 存在 | deg | 預設 30、Range 10–80（AC_AttitudeControl.cpp:26、157-164）〔韌體預設〕；4.6.3 舊名 `Q_ANGLE_MAX`（cdeg）；HIL 內嵌預設檔只有舊名，被靜默略過。 |
  | `Q_LOIT_ACC_MAX_M` | 存在 | m/s/s | QuadPlane 預設表 2.5（quadplane.cpp:596）〔韌體預設〕；執行時夾到 g·tan(`Q_A_ANGLE_MAX`)；舊名 `Q_LOIT_ACC_MAX`（cm/s²）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「設 0 會用 2/3」與官方參數說明一致；官方沒有建議 QLOITER 上限要等於 `Q_A_ANGLE_MAX`。作者把 Loiter 傾角上限設成與 `ANGLE_MAX` 相同的值，而且是用 centidegree 形式唸出來的（數值不記）；這個字面值與 874611a 的單位（deg、0–45，AC_Loiter.cpp:29-37）衝突；而且 `Q_LOIT_ANG_MAX` 上限只有 45，`Q_A_ANGLE_MAX` 若大於 45 就不可能一致。874611a 的 QuadPlane 預設表把 `Q_LOIT_ANG_MAX` 設成非 0（quadplane.cpp:595），預設並不走 2/3 規則。QLOITER 的飛手傾角另受定高推力裕度上限限制（mode_qloiter.cpp:116）。
  - [Plane 全參數表（latest） #q-loit-ang-max-loiter-pilot-angle-max](https://ardupilot.org/plane/docs/parameters.html#q-loit-ang-max-loiter-pilot-angle-max)（設 0＝取 `Q_P_ANGLE_MAX`／`Q_A_ANGLE_MAX` 的 2/3；實際傾角仍受它們限制；單位 degrees、範圍 0–45〔官方原文，全參數表〕）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_LOIT_ANG_MAX` 列在輸入整形參數清單）
- **驗證方式**：從全表備份讀 `Q_LOIT_ANG_MAX` 的實際值；QLOITER 滿桿時看 ATT.DesRoll／DesPitch 的上限與 PSCN/PSCE 的加速度，和 QSTABILIZE 的結果比較。
- **ASR 註記**：出處：影片 [00:32:08–00:32:47](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1928s)；2026-10-26 第二輪已對原始 ASR 字幕核對：作者說設 0 會用 `ANGLE_MAX` 的 2/3、他不建議這樣設，並建議設成「the same as angle max」；ASR（約 32:31–32:47）證實他把 Loiter 傾角上限設成與 `ANGLE_MAX` 相同的值，而且是用 centidegree 形式唸出來的。這是作者自己說的，不是轉述時和 `ANGLE_MAX` 混在一起；依數字政策不記這個數值。Copter 的參數名是 `LOIT_ANG_MAX`（deg、0–45、預設 0，AC_Loiter.cpp:29-37）；設 0 取 2/3 的程式在 AC_Loiter.cpp:231-240。

<a id="v3-49"></a>

#### V3-49 · [00:32:47–00:33:13](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1967s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 32:50–33:11）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：到這一步，rate（Acro）與 Stabilize 應該都已調好；下一步是油門（垂直）PID 控制器，讓 AltHold 反應快又準，作者放在下一集。
- **適用條件**：系列的順序。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：順序可以移植：`Q_A_RAT_*` → `Q_A_ANG_*` → 垂直（`Q_P_D_ACC_*`、`Q_P_D_VEL_*`、`Q_P_D_POS_P`、`Q_M_THST_HOVER`）。
- **不應直接移植**：本片沒有教垂直控制器的內容。
- **4+1 轉譯（方法層次）**：4+1 垂直控制的順序：升力馬達推力線性化（`Q_M_THST_EXPO`、電壓範圍）→ hover learn（874611a 要空速小於 `AIRSPEED_MIN` 的一定比例、前推油門接近 `THR_MIN`、姿態接近水平才學）→ 依官方 Step 7 由 `Q_M_THST_HOVER` 推 `Q_P_D_ACC_P/I` → 有上下起伏才降 `Q_P_D_POS_P`／`Q_P_D_VEL_P`。4.6.3 原廠檔的 `Q_P_ACCZ_*` 與 874611a 的 `Q_P_D_ACC_*` 尺度差 10 倍。前推與機翼升力會干擾垂直判讀，只用懸停段。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（誤差 m/s² → 正規化油門） | Plane 預設 0.03（AC_PosControl.cpp:18）〔韌體預設〕；4.6 舊名 `Q_P_ACCZ_P`，×0.1（AC_PosControl.cpp:1879-1891）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（誤差 m/s² → 正規化油門） | Plane 預設 0.1（AC_PosControl.cpp:19）〔韌體預設〕；舊名 `Q_P_ACCZ_I`，×0.1。 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（m/s → m/s²） | Plane 預設 5.0（AC_PosControl.cpp:14）〔韌體預設〕；舊名 `Q_P_VELZ_P`，×1。 |
  | `Q_P_D_POS_P` | 存在 | 無 @Units（m → m/s；物理上 1/s，推論） | Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕；舊名 `Q_P_POSZ_P`（同 index 改名）。 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（0–1，推力域） | 函式庫預設 0.35、Range 0.125–0.6875（AP_MotorsMulticopter.h:10、12-13）〔韌體預設〕；`Q_M_HOVER_LEARN` 為 2 時學習並在上鎖時存檔。 |
  | `Q_M_HOVER_LEARN` | 存在 | 無單位（列舉） | 補充：預設 2（學習並存檔）；學習條件見 quadplane.cpp:1918-1960。 |

- **官方交叉驗證**：一致（consistent）。「rate／angle 之後輪到垂直控制器」與官方概觀順序一致。官方 Step 7 則把 QHOVER 測試與垂直加速度初值放在 notch 與 rate 細調之前；兩者對本條都相容。概觀頁 Altitude Tuning 的比例與舉例數值是改名前（`Q_P_ACCZ_*`）的尺度，874611a 上不能照字面用（見 [`official_docs_notes.md`](./official_docs_notes.md) §4.1 C4）。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（QSTABILIZE 調 rate → QHOVER 調高度 → QLOITER → Auto）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（QHOVER 相關＝垂直位置控制器＋Motor Thrust Scaling；`Q_P_D_VEL_P` 通常不需調；`Q_P_D_ACC_*` 維持 P:I 比且不要調高——但其舉例數字與 874611a 尺度不符）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（`Q_M_HOVER_LEARN` 設 2、至少懸停 30 秒收斂〔官方原文，wiki commit `00305d7f49`〕、依 `Q_M_THST_HOVER` 設 `Q_P_D_ACC_P/I`）
- **驗證方式**：QHOVER 段看 PIQA.Tar/Act、PSCD 的 TAD/AD、TVD/VD、TPD/PD，以及 QTUN.ThO、ThH、CRt 對 DCRt。
- **ASR 註記**：出處：影片 [00:32:47–00:33:13](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1967s)；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="video-4"></a>

## 6. 影片 4｜Throttle Controller

- 標題：Part 4 - Throttle Controller: Complete Ardupilot Tuning Guide (Arducopter)
- URL：<https://www.youtube.com/watch?v=PTUjHXT0M4Q>　頻道：Chris Rosser　發布：2025-04-07　長度：14:21（861 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 35 條；官方對照：一致 6、部分 13、衝突 5、未涵蓋 11
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕（kind=asr、v=PTUjHXT0M4Q，405 段，最後一段在 14:17（857 s），涵蓋整支 14:21），對 35 條逐條比對原始 ASR（不是對轉述筆記）：通過 8、已修正 27、剔除 0；沒有發現漏收的主題。字幕只在頁內讀，沒有存檔，核完已刪除頁內變數並關閉分頁。修正包括 22 條時間戳（12 條起點、13 條結束點；先前多條共用章節區塊的時間戳，改成各自的起訖）、1 條類型（V4-16 改為作者示範觀察）、作者原意的語氣與出處（V4-02、V4-03、V4-04、V4-35），以及數字政策（刪掉 V4-16 作者示範用的 P 數值與會還原作者起點的對照、V4-08 的「FF／`D_FF` 留在 0」改成維持讀回值、官方數字加上官方原文標示、候選表的韌體預設補上檔名:行號與〔韌體預設〕、作者的步長與退幅加註作者經驗）。

### 影片摘要

Chris Rosser 的 ArduCopter 調參系列第 4 集（14:21）。主題是垂直方向的三層串級（throttle／加速度、速度、位置），以及由下往上（由內往外）的調參順序。throttle 控制器沿用第 3 集 rate 迴路的流程：先調 P:D 比例，再把 P、I、D 等比例放大到振盪邊界後退一點，必要時才單獨調 I；激發方式是在 AltHold／Loiter 急推急收油門，判讀看 log 的 PIDA target 對 actual。作者用自己的 8 吋機示範：預設值振盪，改成降 P、加少量 D 後不再振盪。速度控制器看 CTUN 的 DCRt 對 CRt，作者說可能只調 P 就夠（原話是 may be all you need）；位置控制器只有 P，看 DAlt 對 Alt。作者明說這套方法針對約 8 吋槳以下的業餘機；更大、更重的商用／工業／專業機，作者說幾乎一定能從他付費課程裡更進階的方法受益（本片沒有內容）。片頭與片尾是 Patreon PDF 與付費課程的宣傳；1:12 那段除了提付費課程，同時是作者的適用範圍聲明（收錄為 [V4-03](#v4-03)），不是純宣傳。對照官方 QuadPlane 文件：串級結構與外兩層的調整方向一致，但垂直加速度增益的調法和官方衝突（官方依懸停油門設定 P、I，並要求不要調高）。2026-10-26 第二輪對原始 ASR 字幕另確認了幾件事：字幕全片沒有提到韌體版本，「4.6（含）以前的命名與尺度」仍只是整理者依參數名（ACCZ／VELZ／POSZ）與預設 P 的量級做的推論；ASR 參數名的推定都和字幕一致（03:18 → `PSC_ACCZ_P`／I／D、09:28 與 11:06 → `PSC_VELZ_*`、10:17 的 DT term → D term、11:58 與 12:25 → `PSC_POSZ_P`、05:47 的 PID A → PIDA、10:00 與 12:11 → CTUN.DCRt／CRt、DAlt／Alt），但作者沒有拼出名稱，仍是推定；12:00 作者口頭說成 vertical velocity controller，但勾的是 DAlt／Alt、調的是 `PSC_POSZ_P`，推定是口誤（[V4-32](#v4-32)）；第二趟作者只說改了 P 和 D、完全沒提 I（[V4-18](#v4-18)）；位置控制器的示範機是不是 throttle 示範那台 8 吋機，字幕沒說（[V4-34](#v4-34)）；作者有說要先看第 3 集的理由（術語與方法比較好懂，[V4-02](#v4-02)）；手感參數原話是「之後」，不是「再下一集」（[V4-35](#v4-35)）。官方概觀頁「should never be increased」是否也涵蓋 D，是官方文件的解讀問題，字幕無法裁決，維持【待驗證】。機型（4+1）與實機韌體版本（4.6.3／4.7.1／874611a）仍待使用者確認，和本片字幕無關。

### 未能取得／付費課程內容（照實寫，不補寫）

- 只有 YouTube 英文自動字幕（ASR），沒有人工字幕；參數名有誤聽，推定的寫法沒有經作者確認（第二輪對原始 ASR 確認各推定和字幕一致，見各條 ASR 註記；作者沒有拼出名稱）。
- 本流程只讀了字幕，沒有檢視影片畫面：Mission Planner 畫面、log 曲線與畫面上可能出現的數值都無法確認。
- 作者提到的 Patreon PDF 調參指南與付費課程（大型、專業機的進階方法）是付費內容，沒有取得。
- 第 2 集（陀螺儀濾波與 logging 設定）、第 3 集（rate 迴路調法與時間序列判讀）、下一集（Loiter）的內容不在本片；本檔不轉述它們。
- 逐字稿全文依著作權規則沒有存檔。第一輪只對照前一代理的轉述摘要（當時放在 session 暫存目錄，已不保留）。2026-10-26 第二輪改在內建瀏覽器頁內讀播放器自己載入的原始 ASR 字幕（405 段，最後一段在 14:17，涵蓋整支影片），對 V4 全部 35 條逐條核對；字幕只在頁內讀，核完已刪除頁內變數並關閉分頁，仍然沒有存檔。
- 作者沒說韌體版本（第二輪確認字幕全片沒有提到）；「4.6（含）以前的命名與單位」是整理者依參數名（ACCZ／VELZ／POSZ）與預設 P 的量級推論，字幕無法裁決。
- 宣傳段：主體是免費教學；片頭（Patreon PDF）與片尾有付費課程宣傳，沒有技術內容可收錄。1:12 那段提到付費課程，但同時是作者的適用範圍聲明，已收錄為 [V4-03](#v4-03)。

### 條目

數字標示（2026-10-26 起，本節一體適用）：候選參數表與各欄寫的 874611a「預設」「範圍」「常數」都是韌體預設（附檔名:行號；表中標〔韌體預設〕，沒有標的也一樣），不是建議值。「板上」「board 層」「SITL base 層」「HIL 內嵌」的值是本專案現況描述，也不是建議值。〔官方原文〕＝官方文件原文：頁面附在標示裡或同條「官方交叉驗證」的連結，wiki commit 是 Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`；全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，標〔官方原文，全參數表〕，以擷取日 2026-10-26 的 latest 頁為準（見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。官方數字（例如 Step 7 依 `Q_M_THST_HOVER` 設 P、I 的倍數與 P:I＝1:2、`LOG_BITMASK` 65535、Step 1 的 expo 上限 0.75、概觀頁的範例 P 0.5／I 1.0）都是官方給的起點、公式或範例，不是本專案的建議值，套用前要確認目標韌體版本與機體。作者設定的 PID／濾波／限制數值不記，只記做法與比例關係；作者的流程步長與退幅（×1.1、每次 +10 %、退 10–20 %）與經驗值（每趟 20–30 s 資料）標「作者經驗（Copter 小機）」，未經官方或本專案驗證，不可當通過判準。本知識庫不提出本專案建議值；任何改動只能在有實機 Log 之後經 change_proposal 由使用者批准。單位欄的 `data/S1.json`／`data/S2.json`／`data/S3.json` 與註記裡的 `data/S1.md`／`data/S3.md`／`data/renames.md` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v4-01"></a>

#### V4-01 · [00:02:00–00:02:56](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s) · E VTOL 垂直 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（02:00 的 background 段與 02:29 的示意圖講的是位置→速度→加速度→throttle；「高度誤差轉爬升率」的細節在 11:25，速度層細節在 09:02 起，見 [V4-25](#v4-25)、[V4-31](#v4-31)）；另依數字政策在候選表補上〔韌體預設〕標示。第一輪只對照轉述筆記（已依核對意見修正：當時把早於起點的結束時間戳改成 00:02:56）。
- **作者原意（轉述）**：垂直控制是三層串級：位置控制器把高度誤差轉成目標爬升率，速度控制器把目標爬升率轉成目標垂直加速度，throttle 控制器把目標垂直加速度轉成馬達輸出。
- **適用條件**：ArduCopter；作者沒說用哪個韌體版本，從參數名 `PSC_ACCZ`／VELZ／POSZ 推斷是 4.6 以前的命名。
- **影片中的 Copter 參數**：`PSC_POSZ_P`、`PSC_VELZ_P`、`PSC_ACCZ_P`
- **對 QuadPlane 可移植**：QuadPlane 用的是同一個 AC_PosControl 函式庫。874611a 的 D_update_controller 同樣是位置 P → 速度 PID → 加速度 PID → `set_throttle_out`（libraries/AC_AttitudeControl/AC_PosControl.cpp:1072-1138），三層結構可以直接套用。
- **不應直接移植**：參數名 4.7 起改了：`Q_P_POSZ_P`→`Q_P_D_POS_P`、`Q_P_VELZ_*`→`Q_P_D_VEL_*`、`Q_P_ACCZ_*`→`Q_P_D_ACC_*`。內部改用 NED（下為正）與公尺單位。4+1 在 QHOVER／QLOITER 時機翼也會產生升力和阻力，垂直受力不全來自升力馬達（一般原理，作者未提）。
- **4+1 轉譯（方法層次）**：4+1 在 Q 模式的垂直通道和 Copter 同構，但有幾點不同。(1) 只有會跑 Z 控制器的情形才走這三層：QHOVER、QLOITER、QRTL／QLAND 與 AUTO、GUIDED 的 VTOL 段，加上前轉換的 `AIRSPEED_WAIT` 階段（quadplane.cpp:1598 呼叫 `hold_hover`）與回轉換煞車段（:2446）。QSTABILIZE、QACRO 是油門直通。所以垂直增益也會影響轉換，不只是懸停。(2) 加速度層的輸出是正規化油門，疊在 `Q_M_THST_HOVER` 上，再經過 angle boost 與推力線性化（`Q_M_THST_EXPO`）送到升力馬達；前推馬達不在這條路徑上。(3) 機翼在有風或前飛時分擔升力和阻力，等於給加速度層加了一個隨空速變化的擾動。(4) 大槳慣量大、馬達加減速慢，內層頻寬比小機低，外層要等內層頻寬確定後再定。(5) AHRS 掉回 DCM 時，外兩層的輸出會乘 0.25（AP_AHRS.cpp:2611-2620）；Plane 從不開 AC_PosControl 的高振動補償路徑（ArduPlane 內沒有 `set_vibe_comp` 呼叫），Copter 會開。要先用 log 確認的：PSCD 裡上一層 target 是否就是下一層 target，以及正負號（PSCD、PIQA 下為正；QTUN、RATE 上為正）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |

- **官方交叉驗證**：一致（consistent）。官方概觀頁〈Altitude Tuning〉把 QHOVER 的高度控制寫成同樣三段：高度誤差轉爬升率（頁面仍用舊名 `Q_P_POSZ_P`）、爬升率轉垂直加速度（`Q_P_D_VEL_P`）、加速度誤差轉馬達輸出（`Q_P_D_ACC_P/I/D`）。三個參數在官方參數表的說明也是同樣的串接。本代理重讀 874611a 的 AC_PosControl.cpp:1071-1138，結構相同。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [Plane 全參數表（latest） #q-p-d-pos-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-pos-p)
  - [Plane 全參數表（latest） #q-p-d-vel-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-p)
  - [Plane 全參數表（latest） #q-p-d-acc-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-p)
- **驗證方式**：在 QHOVER 的 log 裡對照 PSCD 的三組欄位：DPD/TPD/PD（位置，m）、DVD/TVD/VD（速度，m/s）、DAD/TAD/AD（加速度，m/s²），D 軸都是下為正。確認上一層的輸出就是下一層的目標，再用 QTUN.DAlt/Alt、QTUN.DCRt/CRt 交叉檢查。
- **ASR 註記**：ASR 參數名有誤聽，各條另註。Copter 4.7 起也改名為 `PSC_D_POS_P`／`PSC_D_VEL_*`／`PSC_D_ACC_*`（874611a AC_PosControl.cpp:1852-1906 的轉換表）。

<a id="v4-02"></a>

#### V4-02 · [00:00:45–00:01:04](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=45s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意刪掉「也沒說為什麼要照這個順序」——作者有說為什麼要先看第 3 集（原話近似 make a lot more sense：術語與方法比較好懂）；適用條件的出處時間更正為 00:00:47、00:01:33、00:13:12。起點 00:00:45 與字幕 00:00:47 差 2 秒，在容許範圍內。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：本集的術語與調法沿用第 3 集（rate／attitude PID），先看第 3 集比較好懂；logging 照第 2 集開頭設定；下一集調 Loiter 的水平 XY 控制器。
- **適用條件**：作者對系列編排的說明，散在 00:00:47、00:01:33、00:13:12；先看第 3 集的理由是術語與方法比較好懂。作者沒有說明「rate→垂直→水平」這個順序的其他理由。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先濾波與內迴圈姿態，再垂直，再水平」的順序在 QuadPlane VTOL 一樣適用：垂直加速度迴路要靠姿態穩定，angle boost 與傾角都會影響垂直推力。
- **不應直接移植**：QuadPlane 還有 Copter 沒有的階段：轉換、固定翼迴路、`Q_ASSIST`。系列順序只涵蓋 VTOL 懸停部分。
- **4+1 轉譯（方法層次）**：4+1 照官方 QuadPlane 流程排序，作者的系列順序只當參考：推力線性化、電壓範圍、濾波初值（Step 1–3）→ QSTABILIZE 首飛與粗調（Step 5–6）→ QHOVER 測試、懸停學習、依懸停值設加速度增益（Step 7）→ yaw bias → notch → rate 細調 → 評估 → 自動調參 → 輸入整形；之後還有作者系列沒有的轉換、固定翼迴路與 `Q_ASSIST`。垂直迴路依賴姿態穩定（angle boost、傾角改變升力的垂直分量），所以 rate 粗調一定要先過。每個階段都用 log 判斷是否完成：RATE 追蹤、VIBE、QTUN.ABst。HIL 板上的 IMU 是模擬的（[`data/S1.md`](./data/S1.md) §0 第 6 點），在 HIL／SITL 做 notch 是在配合模擬器的雜訊模型，不能代表實機。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方概觀頁建議（語氣是「通常最好」）的順序：先在 QSTABILIZE 調 rate roll/pitch P，再到 QHOVER 調高度保持，然後 QLOITER（常不需要調），最後 AUTO 航點。這和作者「rate／姿態 → 垂直 → 水平 → 手感」一致。濾波的位置只部分一致：官方流程首飛前（Step 3）依槳徑設低通濾波初值，harmonic notch 卻排在 QHOVER 飛得沒有振盪之後（Step 9）、roll/pitch 細調（Step 10）之前。官方也不是先把 rate 迴路調好才碰垂直：Step 6 先做「有振盪就減半」的粗調，Step 7 就用懸停值直接設垂直加速度增益。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：調垂直之前，先確認 rate 迴路的 RATE.RDes/R、PDes/P 跟得上，VIBE.VibeX/Y/Z 與 Clip 正常；調垂直時 QTUN.ABst（angle boost）沒有大幅變動。
- **ASR 註記**：（無）

<a id="v4-03"></a>

#### V4-03 · [00:01:04–00:01:34](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=64s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意的語氣「要用」進階方法改成「幾乎一定能受益於」（原話 will almost certainly benefit from，舊轉述語氣過強）；範圍限定（約 8 吋槳、hobbyists）忠實。起點 00:01:04 與字幕 01:12 差 8 秒，在容許範圍內；這段同時有付費課程介紹，但範圍聲明是技術內容，所以收錄。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者把本片方法限定在約 8 吋槳以下的業餘機；更大、更重的商用／工業／專業機，作者說幾乎一定能從他付費課程裡更進階的方法受益。
- **適用條件**：作者明確說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：這段範圍聲明本身要一併帶過去：知識庫引用本片任何內容時，都要標明「超出作者宣稱的適用範圍」。
- **不應直接移植**：Pioneer（22 吋升力槳、12S、翼展 3.2 m）和 Hero（15 吋、6S）都在作者宣稱的範圍外，機型也是 QuadPlane 不是 Copter。片中的數值、「聽聲音判斷」這類小機經驗不能直接套用；作者說的進階方法本片沒有內容。
- **4+1 轉譯（方法層次）**：Pioneer、Hero 都在作者宣稱的範圍外，引用本片時一律加註。大機的槳慣量、馬達時間常數與結構彈性會讓迴路頻寬低、相位延遲大，小機的步長、聽聲音判讀、增益比例都不能直接用。作法：以官方 QuadPlane 流程為主，本片方法只在 SITL 當探索；先用 log 量出本機加速度迴路的延遲與主頻，再決定任何步長。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 文件沒有對這套方法的適用範圍表態。不過官方流程本身的初值表涵蓋到 20–30 吋槳（Step 1 的 expo、Step 3 的濾波與角加速度上限），所以對 Pioneer、Hero 而言，官方 QuadPlane 流程才是在宣稱範圍內的主要依據，本片只能當輔助。
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)
- **驗證方式**：範圍聲明本身沒辦法用 log 驗證。從本片借來的每個步驟，都先在 SITL（S1d preset）用 PIQA／QTUN 驗證，再逐項取得當次同意後上 HIL；SITL／HIL 結果也不等於實機。
- **ASR 註記**：（無）

<a id="v4-04"></a>

#### V4-04 · [00:01:34–00:02:00](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=94s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：作者原意刪掉「不然 log 裡看不到後面要用的資料」——原話只說這套流程需要正確的 logging 設定（you will need to have the correct logging），那句因果是整理者自己加的；依數字政策，候選表與官方交叉驗證欄的 65535 改標官方原文，Plane 預設 65535 補〔韌體預設〕。起點 00:01:34 與字幕 01:33 差 1 秒。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：要走完這套調參流程，得先照第 2 集開頭的說明把 logging 設好。
- **適用條件**：作者沒在本片列出具體設定值（在第 2 集）。【整理者推論】需要正確 logging 的原因，是後面判讀要用的訊息（本片用 PIDA、CTUN）要有記錄；作者沒有明說。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：原則可以照搬：調參飛行前，先確認需要的訊息都有記錄、取樣率也夠。
- **不應直接移植**：Copter 的訊息與記錄條件不能照搬。874611a 的 QuadPlane：PIQA 由 Log_Write_Attitude 寫出，要 `LOG_BITMASK` bit0（`ATTITUDE_FAST`，25 Hz）、bit1（`ATTITUDE_MED`，10 Hz）或 bit20（`ATTITUDE_FULLRATE`，主迴圈速率）至少一個，而且 VTOL 姿態控制要在 100 ms 內跑過（ArduPlane/Log.cpp:30-35、Plane.cpp:271-310）。RATE（主迴圈速率）、QTUN（25 Hz）、PSCD 則是在升力馬達作用時就記錄，不受 `LOG_BITMASK` 控制（ArduPlane/quadplane.cpp 約 1812-1838 行）。
- **4+1 轉譯（方法層次）**：調垂直之前確認 log 裡有：PIQA（加速度 PID 各分量）、RATE（主迴圈速率的 ADes／A／AOut，做頻譜與延遲）、QTUN（爬升率、高度、ThH、ABst）、PSCD（三層 target 與實際值）、MODE，以及 bit7 控制的 VIBE。大機加速度迴路的振盪頻率低，25 Hz 的 PIQA 通常夠看分量，延遲與頻譜則用 RATE。改 `LOG_BITMASK`（例如開 bit20）在 HIL 就是寫參數，要當次同意、全表備份、寫完讀回；先在 SITL 確認效果和 log 大小。SITL base 層與 HIL 都是 `BATT_MONITOR` 0，log 裡沒有 BAT。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | 無 @Units（`data/S3.json` units=null）；位元遮罩，沒有單位 | Plane 預設 65535＝bit0–15，不含 bit19／20／22（ArduPlane/config.h:179）〔韌體預設，不是建議值〕；本專案 SITL base 層與 HIL 內嵌也是 65535（現況描述）。PIQA 跟 bit0（25 Hz）／bit1（10 Hz）／bit20（主迴圈）；RATE、QTUN、PSCD、MOTB 不受它控制（[`data/S3.md`](./data/S3.md)）。官方參數表說一般設 65535（#log-bitmask）〔官方原文，全參數表：Plane 參數表 #log-bitmask，該頁由原始碼自動產生、沒有 wiki commit 可標，以 2026-10-26 擷取的 latest 為準；是官方給的起點，不是本專案的建議值〕。Copter 也叫 `LOG_BITMASK`，但位元定義不同，Plane 沒有獨立的 PID 位元。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方參數表說 `LOG_BITMASK` 一般設 65535，啟用所有基本 log〔官方原文，全參數表 #log-bitmask（沒有 wiki commit，2026-10-26 擷取的 latest）；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體〕；官方流程在 notch 那一步另外要 `INS_LOG_BAT_MASK`＝1（FFT 用）〔官方原文，Tuning Process Step 9，wiki commit `00305d7f49`；不是本專案的建議值〕，Step 10 指定看 RATE、PIQR、PIQP 找隱藏振盪。官方沒有說調垂直需要哪些訊息。874611a 的 65535＝bit0–15，含 bit0 `ATTITUDE_FAST`，所以 PIQA 是 25 Hz；不含 bit20 FULLRATE。
  - [Plane 全參數表（latest） #log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：下載一份 QHOVER 的 log，確認 PIQA、QTUN、RATE、PSCD 四種訊息都在。看 PIQA 時間戳間隔是不是符合所設的 bit：只開 bit1（10 Hz）對看加速度振盪通常不夠，要用 RATE.ADes/A（主迴圈速率）補。
- **ASR 註記**：（無）

<a id="v4-05"></a>

#### V4-05 · [00:02:00–00:02:28](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=120s) · E VTOL 垂直 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 02:56 → 02:28（02:08–02:27 的字幕支持轉述，原話 tuned in exactly the same way；02:29 起是串級示意圖，屬 [V4-01](#v4-01)／[V4-06](#v4-06)）；依數字政策，候選表 `Q_M_THST_EXPO` 列的官方 Step 1 上限加註官方原文、874611a 預設補〔韌體預設〕，官方交叉驗證欄的 P:I＝1:2 與 +50 % 加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：throttle 控制器把上層迴路或駕駛要求的垂直加速度轉成馬達輸出，有 P、I、D、FF、`D_FF` 五項；作者說它的調法和 rate 控制器完全一樣。
- **適用條件**：ArduCopter；作者未說明版本。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_I`、`PSC_ACCZ_D`、`PSC_ACCZ_FF`、`PSC_ACCZ_D_FF`
- **對 QuadPlane 可移植**：874611a 的 Q_P_D_ACC_ 是完整的 `AC_PID`（和 `Q_A_RAT_*` 同一類），有 P/I/D/FF/D_FF/IMAX/FLTT/FLTE/FLTD/SMAX/PDMX/NTF/NEF（AC_PosControl.cpp:199-291，參數名清單已核對）。可以沿用 rate 迴路「先比例、後整體」的流程。
- **不應直接移植**：增益尺度不同。4.7 起 Q_P_D_ACC_ 是「m/s² 誤差 → 0–1 正規化油門」，P/I/D 是 4.6 數值的 0.1 倍（同檔第 201-226 行與第 1880-1891 行的轉換）。輸出直接加在 hover throttle 上，沒有用 hover throttle 正規化（第 1129-1133 行）。【整理者推論】實際迴路增益約和 P×g／`Q_M_THST_HOVER` 成正比，還跟推力曲線（`Q_M_THST_EXPO`）有關，所以 rate 迴路或小機的數值經驗不能類推。
- **4+1 轉譯（方法層次）**：把 Q_P_D_ACC_ 當成「以懸停油門為尺度」的控制器看。【整理者推論】官方 Step 7 的設法等於讓 P×g／`Q_M_THST_HOVER` 這個無因次迴路增益和機體無關，這正好解釋為什麼小機或 rate 迴路的數值不能類推。所以先讓懸停值學到收斂（`Q_M_HOVER_LEARN` 2＝官方 Step 7 的要求、也是韌體預設，見 [V4-23](#v4-23) 候選表；穩定懸停夠久、姿態小、沒有前推油門、低空速），並照官方 Step 1 先處理推力線性化（`Q_M_THST_EXPO`）與電壓範圍；否則同一組增益在不同油門點的實際迴路增益不同。【一般原理】大槳機馬達與槳的轉速響應就是這個迴路主要的延遲來源，D 能補的相位有限，還會放大加速度計雜訊。前推馬達不在這條路徑，但前飛或有風時機翼升力變化會被 I 吸收。Plane 預設 FF＝0。要先用 log 驗證：PIQA 各分量與 Tar／Act 正負號、QTUN.ThH 是否收斂、PIQA.Flags bit0 與 RATE.AOut 是否頂到上限、MOTB.ThrAvMx（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |
  | `Q_P_D_ACC_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標加速度 m/s² → 正規化油門【推論】 | 預設 0（建構子 AC_PosControl.cpp:361 傳 0）〔韌體預設〕、範圍 0–0.100。參數說明寫「從 4.6 升級 ×0.1」，韌體轉換表卻 ×1 搬移（AC_PosControl.cpp:1834）。 |
  | `Q_P_D_ACC_D_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標加速度變化率 → 正規化油門【推論】 | 預設 0（AC_PID.h:43 建構子預設 `initial_dff`＝0，:361 沒有傳）〔韌體預設〕、範圍 0–0.050。參數說明寫成 `_ACCZ_P` ×0.1（疑似抄錯），韌體 ×1 搬移（:1840）。 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（`data/S1.json` units=null）；0–1 推力比例 | 範圍 0.125–0.6875；函式庫預設 0.35（AP_MotorsMulticopter.h:10）〔韌體預設〕；懸停學習的時間常數 10 s（同檔 :11）〔韌體預設〕。它是加速度層輸出的基準（AC_PosControl.cpp:1133 減掉懸停值）。官方 Step 2、Step 4 要初值偏低，Step 7 用學到的值設 `Q_P_D_ACC_P`／I。 |
  | `Q_M_THST_EXPO` | 存在 | 無 @Units（`data/S1.json` units=null）；無因次指數 | 範圍 −1.0–1.0；函式庫預設 0.65（AP_MotorsMulticopter.h:9、.cpp:52）〔韌體預設〕；本專案 board 層現況 Pioneer 0.75、Hero 0.7（現況描述，不是建議值）。官方 Step 1 依槳徑給估值，並警告沒有推力台數據不要超過 0.75〔官方原文：[Tuning Process Step 1](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體〕。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。結構一致：官方參數表列出 Q_P_D_ACC_ 的 P/I/D/FF/D_FF 等參數，概觀頁也說 P/I/D 把加速度誤差轉成馬達輸出。「調法和 rate 控制器一樣」則和官方不同：官方調 roll/pitch rate 是 D、P 輪流 +50 % 找振盪再退（Step 10）；調垂直加速度是依 `Q_M_THST_HOVER` 直接設 P、I，並維持 P:I＝1:2（Step 7），概觀頁還要求不要調高（見 V4-10）〔以上數字都是官方原文：Tuning Process Step 7／10，wiki commit `00305d7f49`；VTOL Tuning Overview，wiki commit `f17043f60f`；是官方給的公式與步長，不是本專案的建議值；套用前要確認目標韌體版本與機體〕。兩者適用條件不同，不可混用。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
  - [Plane 全參數表（latest） #q-p-d-acc-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-p)
  - [Plane 全參數表（latest） #q-p-d-acc-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-ff)
  - [Plane 全參數表（latest） #q-p-d-acc-d-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-d-ff)
- **驗證方式**：PIQA.Tar/Act/Err 與 PIQA.P/I/D/FF/DFF。注意 874611a 的 PIQA 是 NED（下為正）m/s²，和 RATE.ADes/A（上為正）正負號相反；油門輸出看 RATE.AOut 或 QTUN.ThO，hover 估計看 QTUN.ThH。
- **ASR 註記**：FF 和 `D_FF` 是作者以控制項名稱提到的，參數名由整理者補成 `PSC_ACCZ_FF`／`PSC_ACCZ_D_FF`。

<a id="v4-06"></a>

#### V4-06 · [00:02:50–00:02:56](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=170s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 02:00 → 02:50（「由下往上調」那句 tune from the bottom up 在 02:50 才出現，原起點早 50 秒）；內容忠實；候選表補〔韌體預設〕，官方交叉驗證欄的「減半」加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：垂直三層要由下往上調：先 throttle（加速度），再速度，最後位置。
- **適用條件**：作者強調的順序；作者沒有給例外條件。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_VELZ_P`、`PSC_POSZ_P`
- **對 QuadPlane 可移植**：這是串級控制的一般原則，可以直接移植到 `Q_P_D_ACC` → `Q_P_D_VEL` → `Q_P_D_POS`。
- **不應直接移植**：沒有不能移植的部分。【整理者補充】4+1 有風時機翼氣動力會干擾垂直加速度，每層都應在相近、低風的條件下比較。
- **4+1 轉譯（方法層次）**：由內往外是串級的一般原則，4+1 照用；外層頻寬應明顯低於內層。大機內層頻寬低，外層也要相應保守，這和官方「起伏就減外層」的方向一致。每換一層，先在相同條件（低風、相同重量與電量、無前推、同一個 Q 模式）確認內層追蹤沒有退化。前轉換的 `AIRSPEED_WAIT` 階段也跑同一組三層，外層改動會影響轉換時的高度保持，要在 SITL 另外測轉換。Log 依序看 PIQA 或 PSCD.TAD／AD → PSCD.TVD／VD → PSCD.TPD／PD。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方沒有明寫「由內往外」的通則，但 Step 7 的順序與它相容：先學懸停值、依它設加速度層的 P/I；之後 QHOVER 若上下起伏，再把外兩層（`Q_P_D_POS_P`、`Q_P_D_VEL_P`）減半〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方的處置步驟，不是本專案的建議值〕。差別在於官方對垂直起伏的第一個處置是減外層，不是回頭重調加速度層。
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
- **驗證方式**：調外層時，確認內層追蹤沒有變差：PSCD.TAD 對 AD（或 PIQA.Tar 對 Act）的誤差 RMS 不應上升；外層看 PSCD.TVD/VD、TPD/PD。
- **ASR 註記**：（無）

<a id="v4-07"></a>

#### V4-07 · [00:02:56–00:03:20](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=176s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 03:44 → 03:20（02:55–03:20 的字幕支持轉述；03:18 之後講 FF／`D_FF`，屬 [V4-08](#v4-08)）；ASR 參數名推定成立；候選表補〔韌體預設〕。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：Mission Planner 的 Extended Tuning 頁上，throttle accel→motor 區只有 P、I、D；完整參數表裡的名稱是 `PSC_ACCZ_P`／I／D（依 ASR 推定）。
- **適用條件**：Mission Planner、ArduCopter 的畫面。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_I`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：「以完整參數表的名稱為準」的作法可以沿用。
- **不應直接移植**：Plane 版 MP 的調參頁版面本代理未查證。874611a 的名稱是 `Q_P_D_ACC_P/I/D`，不是 `PSC_ACCZ_*`，也不是 4.6 的 `Q_P_ACCZ_*`。原廠 4.6.3 參數檔用舊名，載入 874611a 時會轉換（P/I/D ×0.1、IMAX ×0.001，AC_PosControl.cpp:1877-1916），拿舊檔人工比對時要換算。另外本專案 SITL base 層 t6/a_sohw_vtol_defaults.parm 第 106-113 行仍寫 `Q_P_ACCZ_I`／`Q_P_ACCZ_P`／`Q_P_POSZ_P`／`Q_P_VELZ_P`，這些名字不在 874611a 參數名清單裡；數值換算後恰好等於 Plane 預設，目前看不出差異，但要在 base 層改垂直增益就得用新名（是否被 --defaults 靜默略過，待核對）。
- **4+1 轉譯（方法層次）**：一律以 874611a 全表讀回的完整參數名為準，不看 GCS 頁面怎麼分組。從 4.6.3 原廠檔或 Copter 經驗搬數值時，先換算尺度（P/I/D ×0.1）再判斷。HIL 讀全表要當次同意，而且不能用 MAVFTP（Hero 是 CubeBlack）。在 SITL 改垂直增益要寫在用新名的層（overlay 或 board）；寫在 base 層的舊名沒有效果。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 文件沒有描述 Mission Planner 的 Extended Tuning 頁。名稱與換算有官方依據：參數表用 `Q_P_D_ACC_P/I/D`，並寫明從 4.6 升級是 ×0.1；Step 7 的附註也說 4.6 以前叫 `Q_P_ACCZ_*`、數值大 10 倍，和本條的換算一致。本代理補核對「是否被靜默略過」：本專案預檢對 base 層不認識的名字只列成 `dead_in_base`、不擋（`vtol_hil`/sitl/layers.py:98-114），韌體對預設檔裡不認識的名字直接略過（[`data/S1.md`](./data/S1.md) §0 第 5 點，AP_Param.cpp:2563-2579），所以 base 層的 `Q_P_ACCZ_*`、`Q_P_POSZ_P`、`Q_P_VELZ_P` 推定被略過（原始碼與專案檔推定，沒有用 SITL 讀回逐項確認）。另外同一段 base 層的水平舊名（`Q_P_POSXY_P`、`Q_P_VELXY_*`）換算後不等於 Plane 預設；Pioneer board 層用新名覆蓋，Hero board 層沒有任何 `Q_P_*`（[`data/renames.md`](./data/renames.md) §10），屬下一集的水平控制器。
  - [Plane 全參數表（latest） #q-p-d-acc-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-p)
  - [Plane 全參數表（latest） #q-p-d-acc-i](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-i)
  - [Plane 全參數表（latest） #q-p-d-acc-d](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-d)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：SITL 用 `vtol_hil.params --sitl <I> --airframe <X> dump` 讀全表，確認 `Q_P_D_ACC_P/I/D` 讀回值（目前兩機都是 Plane 預設 0.03／0.1／0）；HIL 讀參數要當次同意。不要只看 GCS 頁面。
- **ASR 註記**：ASR 寫成 "PSC `ACCZ_PI` and D"（03:18），推定為 `PSC_ACCZ_P`／\_I／\_D；2026-10-26 第二輪已對原始 ASR 字幕核對，作者沒有拼出名稱。

<a id="v4-08"></a>

#### V4-08 · [00:03:18–00:03:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 02:56 → 03:18（You won't find the feed forward 從 03:18 開始，原起點早 22 秒）；轉述忠實，也正確寫出作者沒說要設 0；適用條件改寫；依數字政策，「對 QuadPlane 可移植」「適用條件」原本寫的「把 FF／`D_FF` 留在 0（本專案工程建議）」等於提出本專案建議值 0，改成「維持全表讀回值、不主動啟用；任何改動走 change_proposal」，和「4+1 轉譯」欄一致。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：FF、`D_FF` 不在 Extended Tuning 頁、只在完整參數表；作者把它們歸為進階用法，本片不講，留給付費課程。
- **適用條件**：作者明確說本片不涵蓋（付費課程才講）。「維持讀回值、不主動啟用」是本專案的工程作法，不是作者說的，也不是建議值。
- **影片中的 Copter 參數**：`PSC_ACCZ_FF`、`PSC_ACCZ_D_FF`
- **對 QuadPlane 可移植**：基本流程中 `Q_P_D_ACC_FF`、`Q_P_D_ACC_D_FF` 維持全表讀回值、不主動啟用；任何改動走 change_proposal。
- **不應直接移植**：本片沒有 FF／`D_FF` 的調法，不補寫。【原始碼核對】874611a 的轉換表把 `Q_P_ACCZ_FF`、`Q_P_ACCZ_D_FF` 原值搬到新名、不縮放（AC_PosControl.cpp:1834、1840），可是參數說明寫「從 4.6 升級要 ×0.1」（同檔 228-231、273-276 行），兩邊不一致。非零值從 4.6 帶過來時要人工核對；目前板上是 0（本專案備份檔註記 `ZERO_ONLY`），沒有影響。
- **4+1 轉譯（方法層次）**：【本專案工程作法，不是建議值】基本流程讓 `Q_P_D_ACC_FF`、`Q_P_D_ACC_D_FF` 維持全表讀回值（目前讀回是 0）；作者和官方都沒給方法，不主動啟用，任何改動走 change_proposal。日後若要考慮：FF 是「目標加速度直接換油門」的前饋，對 4+1 的效果會隨懸停油門、推力曲線、機翼分擔的升力而變，必須先在 SITL 驗證。從 4.6 帶非零值過來要人工換算（韌體 ×1、說明寫 ×0.1，兩者不一致）。Log 上 PIQA.FF、PIQA.DFF 應該和讀回值一致（讀回是 0 時就一直是 0）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標加速度 m/s² → 正規化油門【推論】 | 預設 0（建構子 AC_PosControl.cpp:361 傳 0）〔韌體預設〕、範圍 0–0.100。參數說明寫「從 4.6 升級 ×0.1」，韌體轉換表卻 ×1 搬移（AC_PosControl.cpp:1834）。 |
  | `Q_P_D_ACC_D_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標加速度變化率 → 正規化油門【推論】 | 預設 0（AC_PID.h:43 建構子預設 `initial_dff`＝0，:361 沒有傳）〔韌體預設〕、範圍 0–0.050。參數說明寫成 `_ACCZ_P` ×0.1（疑似抄錯），韌體 ×1 搬移（:1840）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參頁沒有提垂直加速度的 FF、`D_FF`；參數表只列參數與升級換算說明（`D_FF` 的說明疑似抄錯）。概觀頁說非尾坐機的 rate FF 為 0，但那是姿態角速度迴路，不是這個迴路。
  - [Plane 全參數表（latest） #q-p-d-acc-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-ff)
  - [Plane 全參數表（latest） #q-p-d-acc-d-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-d-ff)
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)
- **驗證方式**：讀回全表記下兩個參數的值（目前是 0）；飛行 log 的 PIQA.FF、PIQA.DFF 應該和讀回值一致（讀回是 0 時就一直是 0）。
- **ASR 註記**：（無）

<a id="v4-09"></a>

#### V4-09 · [00:03:44–00:04:31](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（03:51 起原話是 won't have access to step response plots，PID Review 不產生；時間序列判讀在第 3 集講過；起點偏差在容許範圍內）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：PID Review 工具不產生 throttle 控制器的 step response，只能用 Mission Planner 的時間序列判讀；比較麻煩，但做得到。
- **適用條件**：作者當時使用的 PID Review 工具版本未說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：用時間序列比對目標與實際值的方法可以移植。
- **不應直接移植**：時間序列的判讀細節不在本片。PID Review 能不能讀 Plane 的 PIQA，本代理未查證。
- **4+1 轉譯（方法層次）**：【本專案工程建議】自己做分析：延遲、過衝、主頻以 RATE.ADes／A（主迴圈速率）為主，PIQA 用來看各分量的貢獻。RATE.ADes 是速度層輸出的目標加速度；在 QHOVER 裡，駕駛的爬升率命令先經過 `Q_PILOT_ACCEL_Z` 與 jerk 整形才進來，不是乾淨的階躍，所以要用互相關或系統識別，而不是只套階躍指標。大機振盪頻率低，分析視窗要拉長。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 文件沒提 PID Review 工具，也沒有垂直加速度的階躍響應判讀；只在 Step 10 要求事後看 RATE、PIQR、PIQP 找隱藏振盪（姿態迴路）。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：【本專案工程建議】自己從 RATE.ADes 與 RATE.A（主迴圈速率、上為正 m/s²）或 PIQA.Tar/Act，對急升急降段估計階躍響應的延遲、過衝和振盪頻率，用 PIQA.Err 的頻譜找主頻。
- **ASR 註記**：（無）

<a id="v4-10"></a>

#### V4-10 · [00:03:44–00:04:31](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（數字標示）：轉述忠實（03:44 說流程和 rate 控制器相同，04:18–04:31 列出三步；「維持比例」是 07:42 才講的，放在這裡不算錯）；官方交叉驗證欄的官方數字（P:I＝1:2、概觀頁範例 P 0.5／I 1.0、Step 7 依 `Q_M_THST_HOVER` 的固定倍數）加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：流程和 rate 控制器相同：先調 P:D 平衡，再一起放大 P／I／D 以減少 PID 誤差、讓響應更緊，必要時最後才單獨調 I。
- **適用條件**：作者說這和第 3 集調 rate 控制器是同一套流程。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_I`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕可移植的只有概念：「用比例描述控制器特性」「先定形狀、再定整體強度」。4+1 正式流程照官方 Step 7（依懸停推力設 `Q_P_D_ACC_P`、I，不往上調、不調 D）；作者的三步流程只能在 SITL 用來探索增益裕度。
- **不應直接移植**：每一步的起點與步長來自 8 吋機（見 V4-18～V4-24）。大機在 HIL／實機上逼近振盪邊界的風險比較高。
- **4+1 轉譯（方法層次）**：4+1 的基準作法是官方 Step 7：懸停學習收斂後依懸停值設 P、I（等於固定無因次迴路增益）；QHOVER 起伏時先減外兩層。作者「找振盪邊界」的流程只能當 SITL 上的探索實驗（待驗證假說），用來估本機模型的增益裕度，不寫進 HIL，除非使用者另外決定。大槳機在振盪邊界附近的振盪週期長、振幅大，會變成明顯的高度起伏，對 3.2 m、12S 的 Pioneer 風險尤其高。HIL 每次寫入都照 CLAUDE#1、#4、#14，也不能用模擬專用增益壓振盪（CLAUDE#15）。Log 看 PIQA.Err RMS、PIQA.Act 過衝、RATE.A 主頻、QTUN.ThH 是否收斂。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |

- **官方交叉驗證**：衝突（conflict）。作者的流程是：先調 P:D、再等比例放大到振盪邊界、有必要再單獨調 I（適用：作者宣稱的約 8 吋以下業餘 Copter）。官方 QuadPlane 的作法是：懸停學習完成後，用 `Q_M_THST_HOVER` 的固定倍數設定 `Q_P_D_ACC_P` 與 I（P:I＝1:2）〔官方原文：[Tuning Process Step 7](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)，wiki commit `00305d7f49`；是官方給的公式，不是本專案的建議值；套用前要確認目標韌體版本與機體〕；概觀頁說這兩個值 “should never be increased”（ArduPilot Wiki〈QuadPlane VTOL Tuning Overview〉§Altitude Tuning，wiki commit `f17043f60f`，CC BY-SA 3.0），只提到動力很強的機可以兩者同減一半；官方流程沒有調 `Q_P_D_ACC_D`。Pioneer、Hero 是 QuadPlane、大槳，以官方為基準；兩邊不可混用，例如「維持 1:2 再往上放大」既不是官方作法，也不是作者作法。官方本身也有待驗證處：概觀頁的範例數字（P 0.5、I 1.0）〔官方原文：VTOL Tuning Overview §Altitude Tuning，wiki commit `f17043f60f`；是官方的範例，不是本專案的建議值〕是改名前的尺度，在 874611a 上找不到一致的解讀；【整理者推論】Step 7 公式在懸停值較高時算出的 P 會高於 874611a 的韌體預設（0.03，AC_PosControl.cpp:18；不是建議值），和「不要調高」字面上不一致。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：每一步都在同樣的急升急降動作下，比較 PIQA.Err 的 RMS、PIQA.Act 的過衝與振盪週期數；每次寫入都要讀回（CLAUDE#14）。
- **ASR 註記**：本條時間窗（[00:03:44–00:04:31](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=224s)）只說 P／D／I gain，沒有念參數名；`PSC_ACCZ_P`／`_I`／`_D` 是依 [V4-07](#v4-07)（ASR 作 "PSC `ACCZ_PI` and D"，[00:03:18](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s)）推定的（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v4-11"></a>

#### V4-11 · [00:04:31–00:04:40](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=271s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 05:22 → 04:40（04:33 原話是 have to be done in altitude hold or loiter，轉述忠實；04:40 之後是激發動作，屬 [V4-12](#v4-12)）。舊轉述最後一句「作者沒有列出其他哪些模式…」移到適用條件。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：調 throttle 控制器的飛行要在 AltHold 或 Loiter 進行，因為 throttle 控制器要在作用中才調得到。
- **適用條件**：ArduCopter 模式。作者沒有列出其他哪些模式有或沒有用到 throttle 控制器。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的對應是 QHOVER（約等於 AltHold）和 QLOITER（約等於 Loiter）。874611a 的 QSTABILIZE 油門直通（`hold_stabilize` 直接 `set_throttle_out`(`throttle_in`)，ArduPlane/quadplane.cpp 約 1035 行），不經過垂直加速度控制器，用它調是沒效果的。
- **不應直接移植**：Copter 的模式名不能照搬。【整理者建議】QLOITER 同時有水平位置控制在動，只看垂直時 QHOVER 比較乾淨。
- **4+1 轉譯（方法層次）**：調垂直優先用 QHOVER（沒有水平位置控制干擾），QLOITER 當第二道驗證；起降用 QSTABILIZE、在空中切換。注意 PIQA 只要 Q 姿態控制在跑就會寫，QSTABILIZE 中也有資料（數值可能停在舊值），所以判斷加速度迴路有沒有在作用要看 PSCD（要 D_is_active 才寫）和 MODE，不能只看 PIQA 有沒有資料。SITL 與 HIL 的初始模式與解鎖機制不同（HANDOFF §9A.4），切 QHOVER 前讀回 HEARTBEAT.custom_mode；模式只用 `MAV_CMD_DO_SET_MODE` 切。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方要在 QHOVER 調高度保持（QLOITER 官方說常不需要調），和作者的 AltHold 對應。官方另加條件：高度控制器在空中測過之前不要用 QHOVER 起飛，要先 QSTABILIZE 起飛再切；重大調參改動之後的飛行一律用 QSTABILIZE（Step 4 第 2、3 點）。兩者合起來的作法是 QSTABILIZE 起降、空中切 QHOVER 做測試。本代理重讀 874611a：跑 Z 控制器的有 QHOVER（mode_qhover.cpp:44）、QLOITER（mode_qloiter.cpp:177）、QRTL（mode_qrtl.cpp:120）等；QSTABILIZE（quadplane.cpp:1035）與 QACRO（mode_qacro.cpp:72）是油門直通。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：log 的 MODE 訊息確認在 QHOVER／QLOITER；PIQA 有連續資料（它只在 VTOL 姿態控制作用時寫），PSCD 的 TAD 有變化。
- **ASR 註記**：（無）

<a id="v4-12"></a>

#### V4-12 · [00:04:31–00:05:06](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=271s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 05:22 → 05:06（04:39–05:06 的字幕支持轉述，原話 just a few meters、a few seconds at a time；05:06 起是資料長度，屬 [V4-13](#v4-13)）。起點 04:31 與字幕 04:39 差 8 秒，在容許範圍內。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：激發方式是急推、急收油門，讓機體快速上下幾次；因為看的是加速度，高度變化幾公尺、每次幾秒就夠。
- **適用條件**：作者對觀眾的操作指示，適用範圍是作者宣稱的約 8 吋以下業餘多旋翼（ArduCopter），模式為 AltHold／Loiter。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：用快速改變垂直加速度命令來激發、而不是大幅改變高度，這個想法可以移植。
- **不應直接移植**：【整理者依參數推論】QHOVER 的搖桿要的是爬升率，會經過 `Q_PILOT_SPD_UP/DN` 與 `Q_PILOT_ACCEL_Z` 整形。板上值（現況描述，不是建議值）是 Pioneer 1.5 m/s／1.5 m/s²、Hero 1.5 m/s／2 m/s²（`Q_PILOT_SPD_DN` 0＝沿用 UP），所以急推給出的加速度階躍會被限制，激發幅度大概比 Copter 小。【一般原理，作者未提】大機急降要避開自身下洗區、留足夠高度；22 吋槳急升時電流峰值大。
- **4+1 轉譯（方法層次）**：在 QHOVER 用油門桿給爬升與下降命令來激發。但 874611a 的 QHOVER 油門桿是爬升率命令，還要經過 `Q_PILOT_SPD_UP`／DN、`Q_PILOT_ACCEL_Z`、`Q_P_JERK_D` 整形，實際的加速度階躍受這些上限限制；先從 log 看 Tar 的幅度夠不夠看出響應，不要為了激發去改這些手感參數（那是另一件事，HIL 上還要同意）。大機急降要避開自身下洗（渦環），用保守的下降率並留足高度；急升時電流大。若要更乾淨、可重複的激發，SITL 可考慮 GUIDED 高度變化或 874611a 的 SYSID 路徑（`AP_PLANE_SYSTEMID_ENABLED`，各映像有沒有編進去待查）【本專案工程建議，待驗證】。SITL base 層與 HIL 都是 `BATT_MONITOR` 0，log 沒有 BAT，電流與壓降只能在實機或另加的 SITL 電池層看。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_PILOT_SPD_UP` | 存在 | m/s（`data/S2.json`） | 範圍 0.5–5；函式庫預設 2.5（ArduPlane/quadplane.cpp:46）〔韌體預設〕；board 層現況兩機都是 1.5。QHOVER 油門桿滿量程對應的爬升率（quadplane.cpp:1384-1395）。舊名 `Q_VELZ_MAX`（cm/s）。 |
  | `Q_PILOT_SPD_DN` | 存在 | m/s（`data/S2.json`） | 預設 0（ArduPlane/quadplane.cpp:55）〔韌體預設〕＝沿用 `Q_PILOT_SPD_UP`（官方參數說明）；舊名 `Q_VELZ_MAX_DN`。 |
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s（`data/S2.json`） | 範圍 0.5–5；函式庫預設 2.5（ArduPlane/quadplane.cpp:64）〔韌體預設〕；board 層現況 Pioneer 1.5、Hero 2。QHOVER 垂直速度整形的加速度上限（mode_qhover.cpp:10-11 的 D_set_max_speed_accel_m）。舊名 `Q_ACCEL_Z`。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 文件沒有垂直加速度的激發動作：Step 7 只要求在 QHOVER 懸停至少 30 秒讓懸停值收斂〔官方原文，wiki commit `00305d7f49`；不是本專案的建議值〕；姿態迴路才用小幅的打桿（Step 10）。Step 4 列了低風、先練習 QSTABILIZE 等安全條件。
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：看 PIQA.Tar（或 RATE.ADes）有沒有清楚的上下階躍、幅度多大；RATE.AOut／QTUN.ThO 有沒有頂到 0 或 1（同時看 PIQA.Flags bit0 與 MOTB.ThrAvMx；`MOTB.ThLimit` 只在有啟用電流限制時當參考，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1）；BAT.Curr／BAT.Volt 的峰值與壓降。
- **ASR 註記**：（無）

<a id="v4-13"></a>

#### V4-13 · [00:05:06–00:05:21](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=306s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 04:31 → 05:06、結束點 05:22 → 05:21（won't need more than 20 to 30 seconds 在 05:06–05:08，原起點早 35 秒）；內容忠實；20–30 s 是作者的經驗，不是 PID 數值，依數字政策加註作者經驗；官方交叉驗證欄的官方秒數加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：一趟通常不超過 20–30 秒的資料就夠；用「短飛→看 log→調整」的快速循環，不必每次長時間飛。
- **適用條件**：作者的小型業餘機。20–30 s 是作者經驗（Copter 小機），未經官方或本專案驗證，不可當判準。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：短循環可以照做，在 SITL 尤其方便。
- **不應直接移植**：大機每次起降的成本和風險比較高。HIL 每次改參數都要當次同意、先做全表備份、寫完讀回（CLAUDE#1、#4、#14），沒辦法像小機那樣快速來回。
- **4+1 轉譯（方法層次）**：短循環可以用，但每趟前段要留一段穩定懸停，讓懸停值收斂或確認它已收斂（QTUN.ThH 平穩）；否則加速度層的 I 還在補懸停估計誤差，前後趟沒辦法比。大機的續航、電量與起降風險較高：先在 SITL 做批次短循環；HIL 每次改參數都要當次同意、全表備份、讀回，成本高，應先在 SITL 把候選縮到少數再上 HIL。每趟記下電量、重量與風（SITL 的 `SIM_WIND_*`）以便比較。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有談單趟要多少資料；但 Step 7 要求先在 QHOVER 懸停至少 30 秒讓懸停值收斂，才設加速度增益；notch（Step 9）則要無桿量懸停 2 分鐘〔兩個秒數都是官方原文：Tuning Process Step 7／9，wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值〕。874611a 懸停學習的時間常數是 10 s（AP_MotorsMulticopter.h:11）〔韌體預設，不是建議值〕，學習條件也很嚴。
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)
- **驗證方式**：每次修改後用同樣的動作序列，比較 PIQA.Err 的 RMS 與最大振幅，並記錄當時的 QTUN.ThH 與電池電壓，讓前後趟可以比。
- **ASR 註記**：（無）

<a id="v4-14"></a>

#### V4-14 · [00:05:22–00:05:40](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=322s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（05:21–05:40 的流程：download the log over USB、Review a Log、Data 頁，和轉述一致）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：log 經 USB 從 Mission Planner Data 頁的 DataFlash Logs 下載，再用 Review a Log 開啟。
- **適用條件**：Mission Planner；作者未說明版本。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：唯讀下載 DataFlash 再離線分析，這個流程可以移植。
- **不應直接移植**：本專案的安全規則優先：HIL 板開埠要當次同意；CubeBlack（Hero）禁止 MAVFTP；永不 `LOG_ERASE`。MP 下載 log 實際走 `LOG_REQUEST_DATA` 還是 MAVFTP，本代理未查證，所以本專案一律用 `LOG_REQUEST_DATA` 唯讀下載。SITL 的 log 直接從 run 目錄取。
- **4+1 轉譯（方法層次）**：SITL：DataFlash 從 run 目錄取（啟動紀錄在 var/sitl_runs/）。HIL：開埠要當次同意；Hero（CubeBlack）禁止 MAVFTP；只用 `LOG_REQUEST_DATA` 唯讀下載；永不送 `LOG_ERASE`。Hero 預設不重開機（開機時 Prep_MinSpace 會刪最舊的 log）。下載後確認動態訊息的 FMT 有補寫，並確認 PIQA、QTUN、RATE、PSCD 都在。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 調參相關頁面沒有寫 log 下載流程。
- **驗證方式**：下載後核對檔案大小與 FMT 完整性，確認有 PIQA／QTUN／RATE／PSCD。
- **ASR 註記**：（無）

<a id="v4-15"></a>

#### V4-15 · [00:05:40–00:05:59](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=340s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 06:28 → 05:59（05:47 的 ASR 是 PID A section，作者說它屬於 altitude／throttle 控制器、勾 target 與 actual，轉述忠實；05:59 起是首飛示範，屬 [V4-16](#v4-16)）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：判讀 throttle 控制器要看 log 的 PIDA，勾選 target 與 actual，比較目標與實際的垂直加速度。
- **適用條件**：ArduCopter 的 log；Mission Planner 的 log 檢視器。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：比較目標與實際加速度的方法可以移植。
- **不應直接移植**：QuadPlane 沒有 PIDA，對應的是 PIQA（ArduPlane/Log.cpp:35、447-470）。874611a 的 PIQA.Tar/Act 是 NED（下為正）m/s²，和舊版 Copter PIDA（上為正、cm/s²）正負號、單位都不同。也可以改看 RATE.ADes／RATE.A（上為正 m/s²、主迴圈速率）。
- **4+1 轉譯（方法層次）**：用 PIQA.Tar／Act（25 Hz、下為正）和 RATE.ADes／A（主迴圈速率、上為正）互相印證，畫圖前先統一正負號。PIQA 在 QSTABILIZE 也會寫，只取 QHOVER 段（看 MODE，且 PSCD 有資料）。RATE.ADes／A 的 FMTU 誤標成 cm/s²，實際是 m/s²（[`data/S3.md`](./data/S3.md)）。大機的加速度量測含機架振動與槳通過頻率，判讀 Act 曲線前先看 VIBE 與頻譜。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也用「目標對實際」的 log 比對：評估姿態看 ATT 的 DesRoll 對 Roll，找隱藏振盪看 RATE、PIQR、PIQP。但官方沒有點名垂直加速度的 PIQA。方法一致，訊息不同。
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)
- **驗證方式**：畫 PIQA.Tar 對 PIQA.Act（記得翻號），和 RATE.ADes 對 RATE.A 對照，兩組應該一致；再看 PIQA.P/I/D 各分量的大小。
- **ASR 註記**：ASR 寫成 "PID A"（05:47），推定為 PIDA（Copter 的垂直加速度 PID 訊息）；2026-10-26 第二輪已對原始 ASR 字幕核對，作者沒有拼出名稱。

<a id="v4-16"></a>

#### V4-16 · [00:05:59–00:06:28](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=359s) · E VTOL 垂直 · 作者示範觀察

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 05:40 → 05:59（first flight with the default settings 約在 05:59–06:03，原起點早約 20 秒）；類型「作者示範」→「作者示範觀察」；作者原意依原話（by default there's no D gain、absolutely as expected）改寫，歸因和舊轉述一致；依數字政策刪掉適用條件裡作者示範用的 P 數值，以及「不應直接移植」欄裡會間接還原作者起點的對照句，874611a 的 Plane／Copter 預設改標韌體預設。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者的 8 吋機用預設值首飛時，垂直加速度響應明顯振盪；他歸因於預設沒有 D，並說還沒調參時出現這種情形是正常、可預期的。
- **適用條件**：作者的 8 吋業餘機、ArduCopter 預設值（作者沒說韌體版本；預設值的數字不記）。【整理者推論】依參數命名推定是 4.6（含）以前的尺度。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：「先用預設值飛一趟，看加速度迴路有沒有振盪」這個診斷步驟可以移植。
- **不應直接移植**：874611a 的 Plane 預設和 Copter 不同〔韌體預設，不是建議值（AC_PosControl.cpp:13-22 是 Plane、:53-75 是 Copter）〕：Plane 的 `Q_P_D_ACC_P` 0.03（:18）、I 0.1（:19）、D 0（:20）、FLTE 10 Hz（:22）；Copter 的 `PSC_D_ACC_P` 0.05（:75）、FLTE 20 Hz（:61）。本專案兩機目前讀回的都是 Plane 預設（現況描述）；加上大槳慣量與 hover throttle 不同，不能預期 Pioneer／Hero 會出現同樣的振盪。
- **4+1 轉譯（方法層次）**：第一趟用讀回的預設值做 QHOVER 測試（QSTABILIZE 起飛、空中切換）。如果振盪，依序判斷：(a) 懸停值是否偏低或還沒學到（QTUN.ThH）；(b) 振盪頻率與 VIBE 是否指向振動或結構；(c) 是否飽和：PIQA.Flags bit0、RATE.AOut 是否頂到上限、MOTB.ThrAvMx（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。大槳機的懸停油門與迴路延遲都和 8 吋機不同，不要預設會出現同樣的現象。HIL 第一趟要當次同意。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也預期 QHOVER 可能出現馬達振盪，但歸因於懸停油門很低（Step 7 說懸停油門很低時可能聽到較快的馬達振盪；Step 4 說除非懸停油門很低，QHOVER 很少出問題），處置是學到懸停值後依它設 P、I。概觀頁說預設 VTOL PID 應能讓多數機體一開始就受控懸停，前提是馬達機構對正、ESC 已校準。作者則歸因於沒有 D。兩種解釋針對不同機型（8 吋 Copter 預設 vs QuadPlane），不可混用；對 4+1 先查官方那一條。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：在 SITL 用預設值做 V4-12 的動作，看 PIQA.Act 在 Tar 階躍後有沒有持續好幾個週期的振盪，用頻譜看 PIQA.Err 或 RATE.A 的主頻；同時看 VIBE.VibeZ，排除振動造成的假振盪。HIL 第一趟要當次同意。
- **ASR 註記**：（無）

<a id="v4-17"></a>

#### V4-17 · [00:06:16–00:06:28](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=376s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 05:40 → 06:16（you might be able to hear that 在 06:16，原起點早 36 秒）；舊轉述「可以當成現場的警訊」是轉述者的引申（沒有違反原意），已移出作者原意，同樣的意思見「對 QuadPlane 可移植」欄。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：throttle（加速度）迴路振盪時，飛行中可能聽得到一種持續的「vvv」聲。
- **適用條件**：作者的小型多旋翼。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：只能當輔助線索：現場覺得聲音或抖動異常，就要回去查 log。
- **不應直接移植**：大槳、低轉速的機體（22／15 吋）螺旋槳噪音大、振盪頻率低，靠聽聲音不可靠。HIL（SimOnHW）根本沒有實體聲音可聽。
- **4+1 轉譯（方法層次）**：實機上只能當輔助：大槳低轉速的振盪頻率低，用聽的不可靠，結構也可能把振盪藏起來。HIL、SITL 沒有聲音，完全靠 log：RATE.A 頻譜、PIQA.Err，以及 RATE.AOut、MOTB.ThrOut 的振幅。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也把聽得到的振盪當現場線索：Step 6 反覆減半直到看不到也聽不到振盪；Step 7 說懸停油門很低時可能聽到較快的馬達振盪。Step 10 另外要求事後看 log，因為 QuadPlane 的結構可能讓振盪從外觀看不出來。
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：一律以 log 為準：PIQA.Err／RATE.A 的頻譜峰值，加上 RATE.AOut 與 MOTB.ThrOut 的振盪幅度。
- **ASR 註記**：（無）

<a id="v4-18"></a>

#### V4-18 · [00:06:28–00:06:46](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=388s) · E VTOL 垂直 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 07:11 → 06:46（06:28 原話是 reduce the P gain a bit and add some D，06:37 起是第二趟的改法；06:46 起是判讀 P:D 平衡，屬 [V4-19](#v4-19)）；字幕確認作者只說改了 P 和 D、完全沒提 I。「約原值一半」是比例關係，可以保留；[V4-16](#v4-16) 刪掉作者的 P 數值後，這裡不會再還原出作者的數值；「不應直接移植」欄刪掉和作者改完後數值比較量級的那一句。官方概觀頁「should never be increased」是否也涵蓋 D，字幕無法裁決，維持【待驗證】。第一輪只對照轉述筆記（已依核對意見修正；整理者另把作者的 PID 示範數字改成文字描述）。
- **作者原意（轉述）**：壓振盪的對策是降 P、加少量 D：作者第二趟把 P 降到約原值一半，D 從 0 加上一個很小的值（數字不記）。
- **適用條件**：作者的 8 吋業餘機（ArduCopter）。【整理者推論】依參數命名推定這些數值是 4.6（含）以前的 `PSC_ACCZ` 尺度；作者沒說韌體版本。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕可移植的是「先確定振盪真的來自加速度迴路、不是振動或濾波問題，再動增益」與「振盪時往下調」的概念；官方的下調是 P、I 一起動、維持比例。「加少量 D」官方流程沒有（不調 D），只能在 SITL 當流程外實驗。
- **不應直接移植**：數值不能移植。作者的值是 Copter 的 `PSC_ACCZ_*`（推論為 4.6 以前的單位）；換到 874611a 的 `Q_P_D_ACC_*` 時，P、I、D 的單位倍率是 ×0.1（AC_PosControl.cpp:1880-1891），而且 Plane 和 Copter 的韌體預設起點本來就不同（見 [V4-16](#v4-16)）。`Q_P_D_ACC_D` 的範圍是 0–0.1、步進 0.001，很小的 D 要注意 GCS 顯示的小數位。另外 Plane 預設 `Q_P_D_ACC_FLTD` 是 0〔韌體預設，不是建議值〕，D 只經過 FLTE 10 Hz 的誤差濾波（AC_PID.cpp:254-259），垂直加速度計的雜訊會直接進 D。
- **4+1 轉譯（方法層次）**：先確認振盪真的來自加速度迴路（不是振動、結構、外層起伏或懸停值偏差），再以官方作法為主：依懸停值設 P、I，起伏時減外層。「加 D」列為 SITL 上的待驗證假說：大槳機的加速度量測雜訊與延遲大，D 主要是放大雜訊；加 D 前先確認 FLTE（Plane 預設 10 Hz）加上 FLTD（Plane 預設 0＝不另外濾）對雜訊夠不夠，並看 PIQA.D 和 VIBE.VibeZ 的相關性。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |
  | `Q_P_D_ACC_FLTD` | 存在 | Hz（`data/S2.json`） | Plane 建構子預設 0〔韌體預設〕＝不另外濾，D 只經過 FLTE 的誤差濾波（:361；AC_PID.cpp:254-259）；@Range 寫 1–100，與預設 0 不一致。舊名 ×1。 |
  | `Q_P_D_ACC_FLTE` | 存在 | Hz（`data/S2.json`） | Plane 預設 10 Hz（:22；Copter 20 Hz，:61）〔韌體預設〕；舊名 ×1。它也會壓低 `Q_P_JERK_D` 的有效值（AC_PosControl.cpp:813-819）。 |

- **官方交叉驗證**：衝突（conflict）。「把 P 降下來」的方向和官方相容（官方說動力很強的機可以 P、I 同減一半，且不要調高）。但官方要求改動時 P、I 一起動、維持 1:2〔「同減一半」與 1:2 都是官方原文：VTOL Tuning Overview §Altitude Tuning（wiki commit `f17043f60f`）、Tuning Process Step 7（wiki commit `00305d7f49`）；是官方的處置與公式，不是本專案的建議值〕，也沒有加 `Q_P_D_ACC_D`；作者只說改了 P 和 D、沒提 I——如果 I 沒動，P:I 比例就變了，與官方要求不同。概觀頁「這些值不要調高」那句接在 P、I、D 三個參數之後，字面上可能也涵蓋 D（從 0 加上去就是調高）；這一點的解讀【待驗證】。適用條件：作者＝8 吋 Copter；官方＝QuadPlane。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：改完後用同樣動作，看 PIQA.Act 是否不再振盪；PIQA.D 的高頻成分和 VIBE.VibeZ 有沒有相關；RATE.AOut／QTUN.ThO 和 MOTB.ThrOut 有沒有變得更抖。
- **ASR 註記**：本條時間窗（[00:06:28–00:06:46](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=388s)）只說 P gain／D gain，沒有念參數名；`PSC_ACCZ_P`／`_D` 是依 [V4-07](#v4-07)（[00:03:18](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s)）推定的（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v4-19"></a>

#### V4-19 · [00:06:45–00:07:11](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=405s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 06:28 → 06:45（06:45 起的字幕 reaching just about the same level、no longer oscillating 支持轉述；原起點早 17 秒）；內容忠實。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P:D 平衡大致正確的判準：actual 幅度大約達到 target 的水準，只跟著急升急降的指令走、沒有振盪。
- **適用條件**：作者以 PIDA 的 target／actual 曲線目視判讀。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：「峰值到位、沒有振盪」這個判讀準則可以移植到 PIQA。
- **不應直接移植**：這是定性準則。大機的馬達與槳慣量大，Act 追上 Tar 會有明顯延遲；4+1 有風時，機翼升力變化也會疊在 Act 上，要在低風時判讀。
- **4+1 轉譯（方法層次）**：準則可以用，但要量化，並考慮大機的延遲：峰值比、過衝、振盪週期數、延遲（互相關）。4+1 要在低風時判讀，避免機翼升力變化混進來；也要分清楚 Act 是被限幅（PIQA.Flags bit0、RATE.AOut 頂到上限、MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標）還是真的追不上。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有垂直加速度 P:D 的判讀準則；類似的「實際值應緊跟期望值」只寫在姿態評估（ATT 的 DesRoll 對 Roll）。
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)
- **驗證方式**：每個階躍算 PIQA.Act 峰值和 Tar 峰值的比（接近 1）、過衝百分比、階躍後的振盪週期數，再用 Tar→Act 互相關估延遲。
- **ASR 註記**：（無）

<a id="v4-20"></a>

#### V4-20 · [00:07:11–00:07:23](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=431s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（07:11 作者說這是 typical 8 in drone 的不錯起點，轉述與適用條件忠實；條目照規則沒有記比例數字）。第一輪只對照轉述筆記（通過；整理者另把作者的 PID 示範數字改成文字描述）。
- **作者原意（轉述）**：作者把這份 log 得到的 P:D 比例，當作典型 8 吋機避免振盪的起點參考（比例數字不記）。
- **適用條件**：作者明確限定為典型 8 吋機。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：「用 P:D 比例描述控制器特性」的觀念可以移植。4.7 的縮放 P 和 D 都是 ×0.1，比例本身不受單位換算影響。
- **不應直接移植**：作者的比例不能當 Pioneer／Hero 的起點。最佳 P:D 取決於迴路延遲與雜訊（槳尺寸、馬達、ESC、加速度計濾波），8 吋經驗只能當 SITL 掃描的其中一個測點。
- **4+1 轉譯（方法層次）**：最適 P:D 由迴路延遲與雜訊決定，大槳機要自己量。若在 SITL 掃描，D＝0（韌體預設、官方流程不調 D；不是建議值）一定要當對照組；SITL 機體模型的馬達動態像不像實機【待驗證】，掃描結果不能直接搬上 HIL。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有給加速度迴路的 P:D 比例，Step 7 只設 P、I，沒有用 D。
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：在 SITL 掃幾組 P:D 比例（一定含 D＝0 的對照組：韌體預設、官方流程不調 D），比較 PIQA.Err RMS、過衝與 PIQA.D 的雜訊幅度；有結論後才考慮 HIL（每次當次同意）。
- **ASR 註記**：（無）

<a id="v4-21"></a>

#### V4-21 · [00:07:23–00:07:58](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=443s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 08:25 → 07:58（07:23–07:58 的字幕支持轉述，包括 ×1.1 與「保持比例＝特性不變」；07:58 起是加到振盪為止，屬 [V4-22](#v4-22)）；依數字政策 ×1.1 加註作者經驗步長，「不應直接移植」欄的 `Q_P_D_ACC_IMAX` 預設補上檔名:行號與韌體預設標示，官方交叉驗證欄的 1:2 加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P:D 定好後，P、I、D 同乘一個倍數（作者每步 ×1.1），維持 P/D、P/I 比例，等於控制器特性不變、只讓響應更緊。
- **適用條件**：作者的流程；P:D 已先調好。×1.1 是作者經驗步長（Copter 小機），未經官方或本專案驗證；它是流程步長，不是 PID 設定值。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_I`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕可移植的是「等比例縮放時比例不變、控制器形狀不變」這個一般概念（官方往下調時也是 P、I 同比例動）。往上放大 `Q_P_D_ACC_P/I/D` 與官方「不要調高」衝突，只能在 SITL 用來探索增益裕度。
- **不應直接移植**：每步 10 % 對大機合不合適，要看安全裕度決定。I 的作用範圍還受 IMAX 限制：`Q_P_D_ACC_IMAX` 預設 0.8（AC_PosControl.cpp:21；韌體預設，不是建議值），而且程式會把 IMAX 自動拉到不低於 hover throttle（AC_PosControl.cpp:1120-1122）。
- **4+1 轉譯（方法層次）**：4+1 不把往上放大當正式流程。想了解增益裕度，只在 SITL 用等比例縮放做探索；HIL 不做，除非使用者另外決定。若照官方設定後追蹤太鬆，先查懸停值、推力線性化、電壓補償與外層，不是放大加速度增益。另外 IMAX 會被程式拉到不低於懸停油門，等比例放大時 I 的實際上限不一定跟著變。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |
  | `Q_P_D_ACC_IMAX` | 存在 | d%（`var_info` 標示；實際值是 0–1 正規化油門，見 notes）（`data/S2.json`）；@Units 標 d%，但數值是 0–1 正規化油門（標籤沿用舊版）【`data/S2.json`】 | Plane 預設 0.8（:21）〔韌體預設〕；`Q_M_THST_HOVER` 大於它時，程式在執行時把 IMAX 拉到懸停油門（不寫回參數，:1120-1122）。舊名 `Q_P_ACCZ_IMAX` ×0.001。 |

- **官方交叉驗證**：衝突（conflict）。「維持比例」這點和官方相容（官方要求 P:I 維持 1:2〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方給的公式，不是本專案的建議值〕）；但「整體往上放大」與概觀頁「這些值不要調高」直接衝突（見 V4-10）。適用條件：作者＝8 吋 Copter；官方＝QuadPlane。不可混用。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：每步讀回三個值、確認比例正確；同樣動作下 PIQA.Err RMS 應該下降、PIQA.Act 追 Tar 更緊，PIQA.Flags 不應頻繁出現 limit。
- **ASR 註記**：（無）

<a id="v4-22"></a>

#### V4-22 · [00:07:58–00:08:25](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=478s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 07:23 → 07:58（Keep increasing 在 07:58，原起點早 35 秒）；作者歸因於 absolute value of the D gain，轉述忠實；依數字政策 10–20 % 加註作者經驗退回步長。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：持續放大，直到 log 出現振盪或聽到抽動為止；作者認為這是 D 的絕對值過高造成自激，出現後三項一起退 10–20 %。
- **適用條件**：8 吋業餘機；作者的歸因是他自己的說明。10–20 % 是作者經驗的退回步長（Copter 小機），未經官方或本專案驗證，不可當判準。
- **影片中的 Copter 參數**：`PSC_ACCZ_P`、`PSC_ACCZ_I`、`PSC_ACCZ_D`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕「找出振盪邊界、再退 10–20 % 留裕度」只能當 SITL 上探索增益裕度的方法；垂直加速度環的正式流程照官方 Step 7。
- **不應直接移植**：在 HIL 或實機上故意推到振盪邊界有風險，Pioneer（3.2 m、12S）尤其如此。SITL 機體模型（S1d preset）的馬達動態不一定和實機一樣，SITL 量到的邊界不等於實機邊界。「聽到抽動」在大機不可靠。振盪也可能來自 P 過高或迴路延遲，不一定是 D。
- **4+1 轉譯（方法層次）**：不在 HIL 或實機上找垂直振盪邊界。若在 SITL 探索：用 PIQA.P 與 PIQA.D 的振幅和相位判斷主因；`Q_P_D_ACC_SMAX`（板上 0）啟用後能當保護，但也會把邊界藏起來（看 PIQA.Dmod）；SMAX 從 4.6 搬過來物理意義差約 1000 倍（[`data/renames.md`](./data/renames.md)，待驗證）。SITL 的邊界不等於實機的邊界。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | 無 @Units（`data/S2.json` units=null）；加速度誤差 m/s²（D 軸下為正）→ 0–1 正規化油門【`data/S2.json`，原始碼明確】 | `AC_PID`；Plane 預設 0.03（:18；Copter 是 0.05，:75）〔韌體預設〕、範圍 0.010–0.250、步進 0.001；舊名 `Q_P_ACCZ_P` ×0.1（:1879-1891），轉換後會把本參數強制存檔當旗標（:1893-1894）。官方 Step 7 用學到的 `Q_M_THST_HOVER` 設定它。Copter 對應 `PSC_ACCZ_P`（4.7 起 `PSC_D_ACC_P`，同樣 ×0.1）。 |
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_D` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0（:20）〔韌體預設〕、範圍 0.000–0.100、步進 0.001；舊名 `Q_P_ACCZ_D` ×0.1。官方 QuadPlane 調參頁沒有調這一項。 |
  | `Q_P_D_ACC_SMAX` | 存在 | 無 @Units（`data/S2.json` units=null）；沒有 @Units；依 SlewLimiter 推得約為「正規化輸出／秒」【`data/S1.json` 推論】 | 預設 0（AC_PID.h:43 建構子預設 `initial_srmax`＝0）〔韌體預設〕＝停用、範圍 0–100。舊名 ×1 搬移，但 4.6 的輸出還要再乘 0.001，物理意義約差 1000 倍（[`data/renames.md`](./data/renames.md)）【待驗證】。啟用後看 PIQA.Dmod。 |

- **官方交叉驗證**：衝突（conflict）。對垂直加速度迴路，這和官方「不要調高」衝突。官方確實在 Step 10 用「加到振盪再退」的方式調 roll/pitch 的 D 與 P（步長與退幅不同），但那是姿態角速度迴路，不能拿來支持垂直加速度迴路也這樣做。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：出現振盪時，比較 PIQA.D 和 PIQA.P 的振幅與相位，判斷主因是 D 還是 P；看 PIQA.Err 的頻譜主頻。若有啟用 `Q_P_D_ACC_SMAX`（板上是 0＝停用），看 PIQA.Dmod 有沒有掉到 1 以下。
- **ASR 註記**：（無）

<a id="v4-23"></a>

#### V4-23 · [00:08:25–00:08:34](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 09:03 → 08:34（08:28–08:34 原話是 very wide tuning window，轉述忠實；08:34 起是 [V4-24](#v4-24) 的內容）；官方交叉驗證欄的「I 是 P 的兩倍」加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：I 項的可用範圍很寬，所以不一定要單獨調。
- **適用條件**：作者的小型機經驗。
- **影片中的 Copter 參數**：`PSC_ACCZ_I`
- **對 QuadPlane 可移植**：「I 先維持和 P 的比例、不急著單獨調」的作法可以先照做。
- **不應直接移植**：874611a 的加速度迴路 I 項其實在補 hover throttle 估計誤差：初始化時 I 設為油門與 hover 的差（AC_PosControl.cpp:913），IMAX 不小於 hover throttle。所以 `Q_M_THST_HOVER` 學得準不準（`Q_M_HOVER_LEARN`，板上是 2）會影響 I 的工作量；轉換或前飛時機翼分擔升力，I 會大幅漂移，那時這條經驗不適用。
- **4+1 轉譯（方法層次）**：4+1 讓 I 依官方比例跟著 P 設定。I 的大小和懸停估計好不好有關：懸停學習沒收斂、或機翼分擔升力（前飛、轉換、強風）時，I 會大幅漂移，這不代表 I 增益要改。Log：穩定懸停時 PIQA.I 小、QTUN.ThH 平穩；轉換段 PIQA.I 的漂移另外看。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_IMAX` | 存在 | d%（`var_info` 標示；實際值是 0–1 正規化油門，見 notes）（`data/S2.json`）；@Units 標 d%，但數值是 0–1 正規化油門（標籤沿用舊版）【`data/S2.json`】 | Plane 預設 0.8（:21）〔韌體預設〕；`Q_M_THST_HOVER` 大於它時，程式在執行時把 IMAX 拉到懸停油門（不寫回參數，:1120-1122）。舊名 `Q_P_ACCZ_IMAX` ×0.001。 |
  | `Q_M_THST_HOVER` | 存在 | 無 @Units（`data/S1.json` units=null）；0–1 推力比例 | 範圍 0.125–0.6875；函式庫預設 0.35（AP_MotorsMulticopter.h:10）〔韌體預設〕；懸停學習的時間常數 10 s（同檔 :11）〔韌體預設〕。它是加速度層輸出的基準（AC_PosControl.cpp:1133 減掉懸停值）。官方 Step 2、Step 4 要初值偏低，Step 7 用學到的值設 `Q_P_D_ACC_P`／I。 |
  | `Q_M_HOVER_LEARN` | 存在 | 無 @Units（`data/S1.json` units=null）；列舉值 0／1／2 | 0 停用、1 學習、2 學習並存檔；預設 2（AP_MotorsMulticopter.cpp:143-150）〔韌體預設〕。QuadPlane 的學習條件很嚴（quadplane.cpp:1918-1960，見 [`data/S1.md`](./data/S1.md) §4）。官方 Step 7 要求設 2〔官方原文，wiki commit `00305d7f49`；不是本專案的建議值〕。 |

- **官方交叉驗證**：一致（consistent）。結論相同、理由不同：官方把 I 綁在 P 上（依懸停值設，I 是 P 的兩倍〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方給的公式，不是本專案的建議值〕），不單獨調；作者的理由是 I 的可用範圍寬。874611a 進入 Z 控制器時把積分器初始化成油門與懸停值之差相關的值，等於 I 在補懸停估計誤差。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：穩定懸停時 PIQA.I 應該在 0 附近小幅變動（代表 hover throttle 估得準）；同時比較 QTUN.ThH 和 QTUN.ThO 的穩態差。
- **ASR 註記**：（無）

<a id="v4-24"></a>

#### V4-24 · [00:08:25–00:09:03](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（08:34–09:02 的字幕 steps of 10%、stable maximum 支持轉述；起點 08:25 與字幕 08:34 差 9 秒，在容許範圍內）；依數字政策替 10 %、10–20 % 加註作者經驗步長，官方交叉驗證欄的 1:2 加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：若要最快修正長期誤差，可以只動 I，每次加 10 %，加到 log 出現振盪，再退 10–20 % 取穩定上限。
- **適用條件**：作者的流程；P、D 已先調好。10 %、10–20 % 是作者經驗的流程步長（Copter 小機），未經官方或本專案驗證，不可當判準。
- **影片中的 Copter 參數**：`PSC_ACCZ_I`
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕只能在 SITL 上照這個方式探索 I 的上限；正式流程照官方 Step 7（I 依懸停推力設、維持比例、不往上調）。
- **不應直接移植**：在 HIL／實機上推到振盪的風險同 V4-22。I 太高的振盪通常是低頻，大機上可能看起來像高度慢慢波動，不容易和外層迴路的問題分開。
- **4+1 轉譯（方法層次）**：不採用。懸停時若有長期的高度或加速度偏差，先查懸停學習與推力曲線（`Q_M_THST_HOVER`、`Q_M_THST_EXPO`、電壓補償），再查外層。若在 SITL 探索：看 PIQA.I 的低頻振盪，以及 QTUN.CRt、QTUN.Alt 有沒有同頻波動；改外層看波動是否跟著變，藉此和外層問題分開。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_I` | 存在 | 無 @Units（`data/S2.json` units=null）；輸出同為 0–1 正規化油門【`data/S2.json`】 | Plane 預設 0.1（:19）〔韌體預設〕、範圍 0.000–0.500；舊名 `Q_P_ACCZ_I` ×0.1。進入 Z 控制器時，積分器被初始化成「目前油門與懸停油門之差」減掉 P、FF 項的預期值（AC_PosControl.cpp:913-915）。 |
  | `Q_P_D_ACC_IMAX` | 存在 | d%（`var_info` 標示；實際值是 0–1 正規化油門，見 notes）（`data/S2.json`）；@Units 標 d%，但數值是 0–1 正規化油門（標籤沿用舊版）【`data/S2.json`】 | Plane 預設 0.8（:21）〔韌體預設〕；`Q_M_THST_HOVER` 大於它時，程式在執行時把 IMAX 拉到懸停油門（不寫回參數，:1120-1122）。舊名 `Q_P_ACCZ_IMAX` ×0.001。 |

- **官方交叉驗證**：衝突（conflict）。官方要求 P:I 維持 1:2〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方給的公式，不是本專案的建議值〕且不要調高（VTOL Tuning Overview，wiki commit `f17043f60f`）；單獨把 I 加到振盪，兩條都衝突。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：每加一次 I，看 PIQA.I 有沒有低頻振盪、PIQA.Err 低頻成分是否變大，以及 QTUN.CRt／QTUN.Alt 有沒有跟著出現同頻的波動。
- **ASR 註記**：本條時間窗（[00:08:25–00:09:03](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=505s)；字幕約 08:34–09:02）只說 I term，沒有念參數名；`PSC_ACCZ_I` 是依 [V4-07](#v4-07)（[00:03:18](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=198s)）推定的（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v4-25"></a>

#### V4-25 · [00:09:03–00:09:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=543s) · E VTOL 垂直 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（09:02–09:37 的字幕支持轉述，包括 no derivative feed forward or target filtering；ASR 註記的「PSC_P」（09:28）、「vezcore」（11:06）都對得上；起點偏差在容許範圍內）；候選表補〔韌體預設〕。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：垂直速度控制器在 throttle 控制器之上，把位置控制器給的目標速度轉成目標加速度；它是 PID，有 FF、誤差濾波、D 濾波，但沒有 `D_FF` 和 target 濾波。
- **適用條件**：ArduCopter；作者未說明版本。
- **影片中的 Copter 參數**：`PSC_VELZ_P`、`PSC_VELZ_I`、`PSC_VELZ_D`、`PSC_VELZ_FF`、`PSC_VELZ_FLTE`、`PSC_VELZ_FLTD`
- **對 QuadPlane 可移植**：874611a 的 Q_P_D_VEL_ 是 AC_PID_Basic，有 P/I/D/FF/IMAX/FLTE/FLTD，確實沒有 `D_FF` 和 FLTT（AC_PosControl.cpp:147-197，參數名清單已核對），和作者說的一致。
- **不應直接移植**：4.7 起改名。`Q_P_D_VEL_IMAX` 單位改成 m/s²，等於 4.6 值 ×0.01（同檔 161-166 行與 1896-1908 行）；P／I／D 的數值不需換算。
- **4+1 轉譯（方法層次）**：同構。速度層的 I 在油門頂到上下限時停止累積（AC_PosControl.cpp:1108），4+1 在轉換或高油門時常頂限，要分段看。速度層輸出還會乘 getControlScaleZ（只有 AHRS 掉回 DCM 才是 0.25；HIL 的 `AHRS_EKF_TYPE` 10 下為 1）。Log：PSCD.TVD／VD、QTUN.DCRt／CRt。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |
  | `Q_P_D_VEL_I` | 存在 | 無 @Units（`data/S2.json` units=null）；等效 1/s²【推論】 | 預設 0（建構子傳 0，AC_PosControl.cpp:360）〔韌體預設〕；範圍 0–10；舊名 `Q_P_VELZ_I` ×1。油門頂到上下限時不再累積（:1108 把 throttle limit 傳進 `update_all`）。 |
  | `Q_P_D_VEL_D` | 存在 | 無 @Units（`data/S2.json` units=null）；等效無因次【推論】 | 預設 0（建構子 AC_PosControl.cpp:360 傳 0）〔韌體預設〕；範圍 0–2.00；舊名 `Q_P_VELZ_D` ×1。 |
  | `Q_P_D_VEL_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標速度 m/s → 加速度 m/s²，等效 1/s【推論】 | 預設 0（建構子 AC_PosControl.cpp:360 傳 0）〔韌體預設〕；範圍 0–2.00；舊名 `Q_P_VELZ_FF` ×1。 |
  | `Q_P_D_VEL_FLTE` | 存在 | Hz（`data/S2.json`） | 預設 5 Hz（:16）〔韌體預設〕；舊名 `Q_P_VELZ_FLTE` ×1。 |
  | `Q_P_D_VEL_FLTD` | 存在 | Hz（`data/S2.json`） | 預設 5 Hz（:17）〔韌體預設〕；舊名 `Q_P_VELZ_FLTD` ×1。 |
  | `Q_P_D_VEL_IMAX` | 存在 | 無 @Units（`data/S2.json` units=null）；限制的是目標加速度 ⇒ m/s²【`data/S2.json` 推論】 | 預設 10（:15）〔韌體預設〕；範圍 1–10；舊名 `Q_P_VELZ_IMAX`（cm/s²）×0.01（:1896-1908）。 |

- **官方交叉驗證**：一致（consistent）。官方概觀頁說 `Q_P_D_VEL_P` 把期望爬升率轉成期望垂直加速度；參數表列出 P/I/D/FF/FLTE/FLTD/IMAX，沒有 `D_FF`、FLTT，與作者描述一致。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [Plane 全參數表（latest） #q-p-d-vel-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-p)
  - [Plane 全參數表（latest） #q-p-d-vel-i](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-i)
  - [Plane 全參數表（latest） #q-p-d-vel-imax](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-imax)
  - [Plane 全參數表（latest） #q-p-d-vel-flte](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-flte)
  - [Plane 全參數表（latest） #q-p-d-vel-fltd](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-fltd)
- **驗證方式**：PSCD.TVD 對 VD（下為正 m/s）、QTUN.DCRt 對 CRt（上為正 m/s）；速度迴路的輸出就是 PSCD.TAD／PIQA.Tar。
- **ASR 註記**：ASR 一處寫成 "`PSC_P`"（09:28）、另一處 "PSC vezcore"（11:06），推定為 PSC_VELZ_ 前綴（2026-10-26 第二輪已對原始 ASR 字幕核對，作者沒有拼出名稱）；FF、誤差濾波、D 濾波是作者以功能描述的，參數名由整理者補上。

<a id="v4-26"></a>

#### V4-26 · [00:09:37–00:09:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=577s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 09:03 → 09:37（second stage PID controller 那段在 09:37–09:48，原起點早 34 秒）；內容忠實；「對 QuadPlane 可移植」欄的 Plane 預設補韌體預設標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：速度控制器是控制另一個 PID 的第二層 PID，不必用到所有項也能調得很好。
- **適用條件**：前提是 throttle 控制器已調好。
- **影片中的 Copter 參數**：`PSC_VELZ_P`
- **對 QuadPlane 可移植**：串級外層通常可以用比較簡單的控制器，這一點可以移植，和 Plane 預設（`Q_P_D_VEL_I` 0、D 0、FF 0，只有 P 5；AC_PosControl.cpp:14、360，韌體預設，不是建議值）一致。
- **不應直接移植**：沒有不能移植的部分；但成立的前提是內層真的調好。
- **4+1 轉譯（方法層次）**：4+1 先維持預設的純 P；前提是內層已照官方設好、懸停值已收斂。大機若爬升率跟不上，先查內層頻寬與限幅（PIQA.Flags bit0、RATE.AOut、MOTB.ThrAvMx、`Q_PILOT_ACCEL_Z`、jerk 整形；`MOTB.ThLimit` 只在有啟用電流限制時當參考，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1），不要先加速度層以外的項。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |

- **官方交叉驗證**：一致（consistent）。官方說得更進一步：`Q_P_D_VEL_P` 通常不需要調。874611a 預設速度層只有 P（I、D、FF 都是 0）。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
- **驗證方式**：內層調好之後，只用 P 時 QTUN.DCRt 與 CRt 的穩態差與延遲是否夠小（見 V4-27）。
- **ASR 註記**：（無）

<a id="v4-27"></a>

#### V4-27 · [00:09:50–00:10:15](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=590s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 10:42 → 10:15（09:50–10:15 的字幕 DCRT／CRT、pretty much on top of each other 支持轉述；10:15 起是 [V4-28](#v4-28)）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：調速度控制器看 CTUN 的 DCRt（目標爬升率）與 CRt（實際爬升率）；throttle 控制器調得好的話，兩條線應該幾乎重疊。
- **適用條件**：ArduCopter 的 CTUN 訊息。
- **影片中的 Copter 參數**：`PSC_VELZ_P`
- **對 QuadPlane 可移植**：用目標與實際爬升率是否重疊來判斷，可以移植。
- **不應直接移植**：Plane 的 CTUN 是固定翼的控制訊息（NavRoll、Roll、NavPitch…），沒有 DCRt／CRt。QuadPlane 要看 QTUN.DCRt／QTUN.CRt（m/s，上為正，ArduPlane/Log.cpp:420-438），或 PSCD.TVD／VD（下為正）。
- **4+1 轉譯（方法層次）**：QTUN.DCRt 是位置層輸出的速度目標（含位置修正，上為正），等於 PSCD.TVD 取負號；QTUN.CRt 是慣導爬升率（quadplane.cpp:3708-3709、3756-3757）。QSTABILIZE 時 DCRt 記為 0。QTUN 約 25 Hz，大機垂直振盪頻率低，通常夠用。比對時要區分「速度層追不上」和「被 `Q_PILOT_SPD_UP`／DN 或加速度上限限住」（PSCD.TVD 貼在上限）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方 QuadPlane 頁沒有指定評估速度層用哪個 log 欄位；Step 7 只用目視判斷 QHOVER 有沒有上下起伏。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：在 QHOVER 急升急降段畫 QTUN.DCRt 對 QTUN.CRt，算延遲、過衝和穩態差。
- **ASR 註記**：ASR 寫成 "DCRT and CRT"（10:00），推定為 CTUN.DCRt／CTUN.CRt；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v4-28"></a>

#### V4-28 · [00:10:15–00:10:26](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=615s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 09:50 → 10:15、結束點 10:42 → 10:26（這段在 10:15–10:26，原起點早 25 秒）；轉述內容忠實；ASR 註記補上 ASR 把 D term 寫成 DT term 這一點。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：DCRt 與 CRt 對不齊時，可以加一點 D，或把 P 稍微調低或調高，讓兩條曲線對齊。
- **適用條件**：作者沒給數值。
- **影片中的 Copter 參數**：`PSC_VELZ_P`、`PSC_VELZ_D`
- **對 QuadPlane 可移植**：微調方向可以移植到 `Q_P_D_VEL_P`／`Q_P_D_VEL_D`。
- **不應直接移植**：沒有數值可以移植。加 D 時要注意 `Q_P_D_VEL_FLTD`（板上 5 Hz）對雜訊的影響。
- **4+1 轉譯（方法層次）**：先查內層、懸停值與限幅；P 的調整以官方「起伏就減」為主要方向。「加 D」列為 SITL 待驗證：`Q_P_D_VEL_FLTD` 預設 5 Hz，大機的速度量測雜訊會進 D。每次改完確認內層 PIQA.Err 沒有變差。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |
  | `Q_P_D_VEL_D` | 存在 | 無 @Units（`data/S2.json` units=null）；等效無因次【推論】 | 預設 0（建構子 AC_PosControl.cpp:360 傳 0）〔韌體預設〕；範圍 0–2.00；舊名 `Q_P_VELZ_D` ×1。 |
  | `Q_P_D_VEL_FLTD` | 存在 | Hz（`data/S2.json`） | 預設 5 Hz（:17）〔韌體預設〕；舊名 `Q_P_VELZ_FLTD` ×1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方說速度層通常不需調；QHOVER 起伏時把 `Q_P_D_VEL_P`（和 `Q_P_D_POS_P`）減半〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方的處置步驟，不是本專案的建議值〕。「把 P 調低」與官方一致；「加 D」「把 P 調高」官方沒提。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：每次改完比較 QTUN.DCRt−CRt 的 RMS 與過衝，同時確認內層 PIQA.Err 沒有變差。
- **ASR 註記**：ASR 寫成 "DT term"（10:17），推定為 D term；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v4-29"></a>

#### V4-29 · [00:10:25–00:10:42](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=625s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 09:50 → 10:25（shouldn't typically need any feed forward 在 10:25，原起點早 35 秒）；「值得看 log」對應 worth just checking in the log，轉述忠實；「對 QuadPlane 可移植」欄的 Plane 預設補韌體預設標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：速度控制器通常不需要 FF 或 I（因為是第二層），但仍值得看 log 確認；要調的話照 rate／throttle 控制器的方法。
- **適用條件**：作者的一般經驗。
- **影片中的 Copter 參數**：`PSC_VELZ_FF`、`PSC_VELZ_I`
- **對 QuadPlane 可移植**：先不用 FF／I、看 log 再決定，可以照做；Plane 預設 `Q_P_D_VEL_I`、`Q_P_D_VEL_FF` 本來就是 0（AC_PosControl.cpp:360；韌體預設，不是建議值）。
- **不應直接移植**：【整理者推論】4+1 在有風懸停時，機翼升力變化可能造成持續的爬升率誤差，大機可能需要重新判斷，作者的小機經驗沒涵蓋這種情況。
- **4+1 轉譯（方法層次）**：【整理者推論】4+1 在有風懸停或低速前飛時，機翼的升力和阻力可能造成持續的爬升率誤差。先確認這種偏差是否已被加速度層的 I 吸收（PIQA.I），再考慮速度層的 I；懸停（無前推）和轉換段要分開判斷。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_FF` | 存在 | 無 @Units（`data/S2.json` units=null）；目標速度 m/s → 加速度 m/s²，等效 1/s【推論】 | 預設 0（建構子 AC_PosControl.cpp:360 傳 0）〔韌體預設〕；範圍 0–2.00；舊名 `Q_P_VELZ_FF` ×1。 |
  | `Q_P_D_VEL_I` | 存在 | 無 @Units（`data/S2.json` units=null）；等效 1/s²【推論】 | 預設 0（建構子傳 0，AC_PosControl.cpp:360）〔韌體預設〕；範圍 0–10；舊名 `Q_P_VELZ_I` ×1。油門頂到上下限時不再累積（:1108 把 throttle limit 傳進 `update_all`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方只說 `Q_P_D_VEL_P` 通常不需調，沒有談 I、FF；874611a 預設 I、FF 都是 0，等於官方基準就是不用它們。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
- **驗證方式**：在等速爬升或下降段，看 QTUN.DCRt−CRt 的平均值是否明顯不為 0；有穩態差才考慮 I 或 FF。
- **ASR 註記**：（無）

<a id="v4-30"></a>

#### V4-30 · [00:10:42–00:11:23](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=642s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（10:40–11:20 原話是 that may be all you need，其他項在完整參數表，ASR 寫成 vezcore；「Throttle Rate 區只有 P」是從上下文推得的，合理）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：速度控制器的 P 在 Extended Tuning 的 Throttle Rate 區，可能只調 P 就夠；其他項要到完整參數表找 `PSC_VELZ_` 開頭的參數（依 ASR 推定）。
- **適用條件**：Mission Planner、ArduCopter 的畫面。
- **影片中的 Copter 參數**：`PSC_VELZ_P`、`PSC_VELZ_I`、`PSC_VELZ_D`
- **對 QuadPlane 可移植**：「速度迴路先只調 P」可以照做。
- **不應直接移植**：Plane 版 MP 的畫面本代理未查證；874611a 的名稱是 `Q_P_D_VEL_P` 等，要以完整參數名為準。
- **4+1 轉譯（方法層次）**：用完整參數名 `Q_P_D_VEL_P`；預設保持，有需要才照官方方向減半。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；垂直速度誤差 m/s → 目標加速度 m/s²，等效 1/s【推論】 | AC_PID_Basic；Plane 預設 5.0（:14）〔韌體預設〕、範圍 1.0–10.0；舊名 `Q_P_VELZ_P`，×1 搬移（:1828）。Copter 對應 `PSC_VELZ_P`（4.7 起 `PSC_D_VEL_P`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。「先只調 P」和官方相容，官方更保守（通常不需要調）。Mission Planner 的頁面配置，官方 QuadPlane 文件沒提。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [Plane 全參數表（latest） #q-p-d-vel-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-vel-p)
- **驗證方式**：讀回 `Q_P_D_VEL_P`（兩機目前都是韌體預設 5，現況描述）；改完照 V4-27 驗證。
- **ASR 註記**：ASR 寫成 "PSC vezcore"（11:06），推定為 `PSC_VELZ_` 前綴（同 [V4-25](#v4-25)）；2026-10-26 第二輪已對原始 ASR 字幕核對。

<a id="v4-31"></a>

#### V4-31 · [00:11:23–00:12:02](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=683s) · E VTOL 垂直 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（11:22–11:59 的字幕 only has a P term、psc_posz_p 和轉述一致）；候選表補〔韌體預設〕。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：垂直位置控制器在速度控制器之上，把高度誤差轉成目標爬升率；它只有 P、好調，參數在 Extended Tuning 的 Altitude Hold（Altitude to Climb Rate）區，完整參數表叫 `PSC_POSZ_P`。
- **適用條件**：ArduCopter、Mission Planner。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：874611a 的 `Q_P_D_POS_P` 是 `AC_P_1D`，只有 P、範圍 0.5–4（AC_PosControl.cpp:96-102），結構一樣。
- **不應直接移植**：名稱改了（4.6 是 `Q_P_POSZ_P`）。Plane 版 MP 頁面未查證。
- **4+1 轉譯（方法層次）**：同構，`AC_P_1D` 純 P。位置層輸出也會乘 getControlScaleZ（只有 AHRS 掉回 DCM 時是 0.25）。Log：PSCD.TPD／PD、QTUN.DAlt／Alt。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |

- **官方交叉驗證**：一致（consistent）。官方概觀頁：高度 P 把高度誤差轉成期望爬升或下降率（頁面仍用舊名 `Q_P_POSZ_P`；874611a 是 `Q_P_D_POS_P`，參數表說明寫 Previously `_POSZ_P`）。Mission Planner 頁面位置官方沒提。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [Plane 全參數表（latest） #q-p-d-pos-p](https://ardupilot.org/plane/docs/parameters.html#q-p-d-pos-p)
- **驗證方式**：PSCD.TPD 對 PD、QTUN.DAlt 對 Alt；位置迴路輸出的目標速度就是 PSCD.TVD。
- **ASR 註記**：ASR 寫成 "`psc_posz_p`"（11:58）／"`PSC_PZP`"（12:25），推定為 `PSC_POSZ_P`；2026-10-26 第二輪已對原始 ASR 字幕核對，作者沒有拼出名稱。

<a id="v4-32"></a>

#### V4-32 · [00:12:02–00:12:21](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=722s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 13:01 → 12:21（12:21 起是 [V4-33](#v4-33)）；12:00 作者口頭說成 vertical velocity controller，但同一段勾選的欄位是 dout／out（DAlt／Alt）、調的參數是 PSC_PZP（`PSC_POSZ_P`），口誤推定成立。起點 12:02 與字幕 12:00 差 2 秒。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：調位置控制器看 CTUN 的 DAlt（目標高度）與 Alt（實際高度）是否重疊。
- **適用條件**：ArduCopter 的 CTUN 訊息。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：用目標與實際高度是否重疊來判斷，可以移植。
- **不應直接移植**：Plane 的 CTUN 沒有 DAlt／Alt 這組 VTOL 欄位，要看 QTUN.DAlt／QTUN.Alt（m）或 PSCD.TPD／PD（下為正）。
- **4+1 轉譯（方法層次）**：QTUN.DAlt 是位置層的期望高度（上為正，m；QSTABILIZE 時記 0），QTUN.Alt 是慣導高度；PSCD.TPD／PD 是下為正（quadplane.cpp:3708、3753-3754）。大機慣量大、高度收斂慢；有風時機翼升力會擾動高度，要在低風時判讀。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）。官方沒有指定看高度追蹤的 log 欄位。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
- **驗證方式**：在 QHOVER 鬆開油門、讓機體定高的過程中，看 QTUN.DAlt 對 Alt 的過衝與收斂時間。
- **ASR 註記**：ASR 寫成 "dout and out"（12:11），推定為 DAlt／Alt。這段作者口頭說成「調垂直速度控制器」（12:00），但前後文、參數（12:25 的 PSC_PZP）和勾選的欄位都是位置控制器，推定是口誤；2026-10-26 第二輪已對原始 ASR 字幕核對，推定成立。

<a id="v4-33"></a>

#### V4-33 · [00:12:21–00:13:01](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=741s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 12:02 → 12:21（the only parameter 在 12:21，原起點早 19 秒）；加、減、慢就加三個方向都在 12:21–12:58，轉述忠實；候選表補〔韌體預設〕，官方交叉驗證欄的「減半」加註官方原文。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：只調 `PSC_POSZ_P`：想更積極追目標高度就加；DAlt 對 Alt 明顯過衝就減；整體反應慢、延遲大可以試著加。
- **適用條件**：前提是速度與 throttle 控制器已調好；作者沒給數值。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：調整方向可以移植到 `Q_P_D_POS_P`。
- **不應直接移植**：沒有數值可以移植。【整理者補充】QHOVER 定高時，目標爬升率還會受 `Q_PILOT_SPD_UP/DN` 與整形（`Q_P_JERK_D` 等）影響，大的高度誤差反應慢，不一定是 P 太小。
- **4+1 轉譯（方法層次）**：方向照用；過高的兩種徵兆都看（QTUN.ThO 或 RATE.AOut 抖動、DAlt 對 Alt 過衝）。大的高度誤差反應慢時，先看 PSCD.TVD 是否貼在 `Q_PILOT_SPD_UP`／DN 的上限、或被 `Q_PILOT_ACCEL_Z`、`Q_P_JERK_D` 限住，不一定是 P 太小。注意 jerk 參數名：874611a 是 `Q_P_JERK_D`，官方最新文件寫的 `Q_P_D_JERK` 在 874611a 不存在。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |
  | `Q_P_JERK_D` | 存在 | m/s/s/s（`data/S2.json`） | 預設 5（`POSCONTROL_JERK_D_MSSS`，AC_PosControl.h:30、.cpp:145）〔韌體預設〕；執行時還會被 `Q_P_D_ACC_FLTT`／FLTE 壓低（AC_PosControl.cpp:813-819）。⚠ 官方最新參數表與調參頁寫的是 `Q_P_D_JERK`，874611a 清單沒有這個名字，要用 `Q_P_JERK_D`。 |

- **官方交叉驗證**：一致（consistent）。官方：調高會更積極守高度，太高會讓油門反應抖動；QHOVER 起伏時與速度層一起減半〔官方原文，Tuning Process Step 7，wiki commit `00305d7f49`；是官方的處置步驟，不是本專案的建議值〕。方向和作者一致；官方用「油門抖動、上下起伏」當過高的徵兆，作者用「DAlt 對 Alt 過衝」。
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：比較 QTUN.DAlt−Alt 的過衝量與收斂時間，同時看 PSCD.TVD 有沒有被限幅（例如一直貼在上限）。
- **ASR 註記**：（無）

<a id="v4-34"></a>

#### V4-34 · [00:12:40–00:12:50](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=760s) · E VTOL 垂直 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 12:02 → 12:40、結束點 13:01 → 12:50（with the default P term、no need to adjust 在 12:40–12:50，原起點早 38 秒）；這段 ASR 語句不通順，但結論清楚；字幕沒說示範機是不是 throttle 示範那台 8 吋機，維持整理者推定；「不應直接移植」與「驗證方式」欄的 874611a 預設改標韌體預設。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者的示範機用預設的 `PSC_POSZ_P` 追高度已經很好，所以他沒有調。
- **適用條件**：作者自己的示範機、ArduCopter 預設值；作者沒說預設值是多少。【整理者推定】這段沒有另外說明機型，推定和 throttle 示範是同一台 8 吋機（字幕無法確認）。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：「外層用預設值、先看 log 再決定要不要動」可以照做。
- **不應直接移植**：874611a 的 Copter 預設（4.7 起叫 `PSC_D_POS_P`）1.0 和 Plane 的 `Q_P_D_POS_P` 預設 1.0 相同（AC_PosControl.cpp:53、13；韌體預設，不是建議值），但機體不同，作者的機用預設好，不代表 Pioneer／Hero 也好。
- **4+1 轉譯（方法層次）**：先用讀回的 `Q_P_D_POS_P`（目前是韌體預設）測；有起伏照官方減半。SITL 和 HIL 的結果分開記錄，SITL 好不代表 HIL 或實機好。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；高度誤差 m → 目標爬升率 m/s，等效 1/s【`data/S2.json` 推論】 | `AC_P_1D`，只有 P；Plane 預設 1.0（AC_PosControl.cpp:13）〔韌體預設〕、範圍 0.50–4.00。舊名 `Q_P_POSZ_P`，同索引改名、數值沿用。Copter 對應 `PSC_POSZ_P`（Copter 4.7 起改成 `PSC_D_POS_P`）。官方概觀頁仍寫舊名 `Q_P_POSZ_P`，874611a 清單沒有這個舊名。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。官方也預期預設 VTOL PID 能讓多數機體一開始受控懸停（前提：馬達機構對正、ESC 已校準），但 Step 7 也預期 QHOVER 可能上下起伏，需要把位置與速度層減半。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
- **驗證方式**：在 SITL 和 HIL（當次同意）各用讀回的 `Q_P_D_POS_P`（目前是韌體預設 1.0，AC_PosControl.cpp:13；不是建議值）做定高測試，看 QTUN.DAlt 對 Alt。
- **ASR 註記**：（無）

<a id="v4-35"></a>

#### V4-35 · [00:13:01–00:14:21](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=781s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：「再下一集調手感參數」改成「之後」（13:12 只說下一集是 Loiter 的 XY 控制器，手感參數原話是 later，沒說是第幾集）；適用條件補上作者宣稱的範圍。起點 13:01 與字幕 13:00 差 1 秒。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：照系列做到這裡，高度控制應該已經調好，機體在 Acro、Stabilize、AltHold 都應該飛得好；下一集調 Loiter 的 XY 位置與速度控制器，之後再調 Loiter 與航點導航的手感參數。
- **適用條件**：作者的系列流程，作者宣稱的約 8 吋以下業餘多旋翼；手感參數那集只說「之後」，沒說是第幾集。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可以當成調參完成度的檢查點：QACRO／QSTABILIZE／QHOVER 都穩了，再進 QLOITER 的水平控制器（`Q_P_NE_*`）。
- **不應直接移植**：QuadPlane 另有轉換、固定翼迴路、`Q_ASSIST` 等 Copter 沒有的階段，VTOL 懸停調好不代表整機調好。
- **4+1 轉譯（方法層次）**：當成檢查點：QSTABILIZE／QACRO（RATE、ATT）與 QHOVER（PIQA、QTUN、PSCD）都過了，才進 QLOITER（PSCN／PSCE、PIDN／PIDE）。官方前提成立時，QLOITER 先用預設、看 log 再決定。之後還有官方 Step 11 的評估、轉換、固定翼迴路與 `Q_ASSIST`；VTOL 懸停調好不代表整機調好。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無 @Units（`data/S2.json` units=null）；等效 1/s【`data/S2.json` 推論】 | `AC_P_2D`；Plane 預設 0.5（AC_PosControl.cpp:24）〔韌體預設〕；舊名 `Q_P_POSXY_P`，同索引改名。屬水平控制器（下一集範圍）。 |
  | `Q_P_NE_VEL_P` | 存在 | 無 @Units（`data/S2.json` units=null）；水平速度 m/s → 加速度 m/s²，等效 1/s【`data/S2.json`】 | `AC_PID_2D`；Plane 預設 0.7（AC_PosControl.cpp:25）〔韌體預設〕；舊名 `Q_P_VELXY_P` ×1。⚠ SITL base 層的 `Q_P_VELXY_*`／`Q_P_POSXY_P` 舊名會被略過，換算後也不等於 Plane 預設；Pioneer board 層用新名覆蓋，Hero board 層沒有任何 `Q_P_*`（[`data/renames.md`](./data/renames.md) §10）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）。順序一致：官方也是 QSTABILIZE → QHOVER → QLOITER → AUTO。但官方說 QLOITER 常常不需要調（前提：roll/pitch 調好、GPS 與羅盤良好、振動可接受），作者則用一整集來調；作者說的「手感參數」對應官方 Step 13 的輸入整形。官方 Step 11 另有「是否足以做轉換飛行」的評估，作者系列沒有。
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：分模式檢查：QSTABILIZE／QACRO 看 RATE 與 ATT，QHOVER 看 PIQA、QTUN、PSCD，都過了再進 QLOITER 看 PSCN／PSCE、PIDN／PIDE。
- **ASR 註記**：（無）

<a id="video-5"></a>

## 7. 影片 5｜Autonomous Navigation

- 標題：Part 5 - Autonomous Navigation: Complete Ardupilot Tuning Guide (Arducopter)
- URL：<https://www.youtube.com/watch?v=oG2sWS6ig0M>　頻道：Chris Rosser　發布：2025-04-25　長度：25:17（1517 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 48 條；官方對照：一致 13、部分 25、衝突 1、未涵蓋 9
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕（kind=asr、v=oG2sWS6ig0M，682 段，最後一段在 25:13（1512.9 s），涵蓋整支 25:17；沒有廣告、沒有登入牆），對 48 條逐條比對原始 ASR（不是對轉述筆記）：通過 21、已修正 27、剔除 0；另找到 1 個漏收主題，列在本節最後（沒有另立條目）。時間戳以字幕段落開始時間為準（約 1–2 s 精度）。字幕只在頁內讀，沒有存檔，核完已暫停播放器、刪除頁內變數並關閉分頁。修正包括 26 條時間戳（先前把 02:25–04:15、08:46–10:07、10:57–12:49、14:44–16:18、18:04–19:52、21:27–22:48 這幾個章節區塊整段套給區塊內每一條，排後面的參數起點偏差 26–88 s，改成各自的起訖）、V5-07 的語氣（作者說的是一般做法，不是個人習慣）、V5-15 的適用條件（作者有給振幅）、V5-25 的整理者判斷移出作者原意、V5-14 兩欄 weathervane 說法統一，以及數字政策（V5-09、V5-12 作者的煞車延遲設定值不記、V5-22 刪掉「FF 維持 0 當起點」、V5-47 措辭、V5-31 的官方公式加官方原文標示、本節候選表的韌體預設加總標示）。

### 影片摘要

Chris Rosser 的 ArduCopter 調參系列第 5 集，處理自主導航相關的上層：loiter 控制器（沒有 PID，只有速度、加速度、傾角、煞車延遲、煞車加速度與 jerk 等限制參數，並用速度–時間圖說明煞車過程）、共用的調參飛行（Loiter／PosHold 下沿南北、東西全速往返急反向，另做垂直全速往返，全程記 log）、水平速度 PID（看 PSCN／PSCE 目標對實際速度，先調 P:D 比例、再按比例一起放大，I 與 FF 多半不動）、水平位置 P、水平運動參數（`LOIT_SPEED`、`LOIT_ACC_MAX`、`PSC_JERK_XY`）、垂直位置 P 與垂直運動參數（`PILOT_SPEED_UP`／DN、`PILOT_ACCEL_Z`、`PSC_JERK_Z`，建議爬升上限高於下降上限），最後是航點導航參數（`WPNAV_JERK`、ACCEL、SPEED、RADIUS、`ACCEL_C`、`ACCEL_Z`、`SPEED_UP`／DN），並建議自主參數多半設成和駕駛操控相同。作者把適用範圍限定在約 8 吋槳以下的業餘多旋翼；本專案的 Pioneer、Hero 是 QuadPlane 且屬於大機，只能移植方法與順序，數值與參數名要依 874611a（Q_ 前綴、4.7 改名與 SI 單位）重新對應。2026-10-26 第二輪對原始 ASR 字幕另確認了幾件事：`LOIT_ACC_MAX` 的兩個定義都出自作者——02:36 說是修正位置誤差的最大加速度，11:27 說是 loiter 加速到最高速的最大加速度；本檔以 874611a 原始碼與官方說明（修正加速度）為準的處理不變（[V5-06](#v5-06)、[V5-25](#v5-25)）。`PSC_JERK_Z` 的定義以 15:39「達到最大垂直加速度」為準，21:43 說成「最大垂直速度」是口誤（先前記為 21:27，[V5-34](#v5-34)、[V5-44](#v5-44)）。07:12 的 ASR 原文是 P controller，但前後文列了多個增益項與 FLTE／FLTD，也說要調這些 PID，判定是 PID 的誤聽（[V5-16](#v5-16)）。水平速度迴路的 FF 字幕只在 10:08 提一次；07:43 講的是微分前饋（`D_FF`），是另一個參數，先前「10:07 重複提到」的註記不成立（[V5-22](#v5-22)）。`LOIT_ANG_MAX` 設成和 `ANGLE_MAX` 相同，作者說的是一般做法，不是個人習慣；原話把它說成 position hold mode 的最大傾角，依上下文推定指 Loiter（[V5-07](#v5-07)）。煞車延遲作者說多數情況不加（03:28 起、04:42 再提），先前「幾乎一律」講得太滿（[V5-09](#v5-09)）。垂直往返作者有給振幅（上下幾公尺），沒談的是離地安全高度（[V5-15](#v5-15)）。垂直位置段從 14:13 開始（[V5-30](#v5-30)、[V5-31](#v5-31)）。18:02 作者另說航點導航的水平運動學參數和駕駛操控那組是同一類參數，本節沒有對應條目，列在節末。機型（4+1）與實機韌體版本（4.6.3／4.7.1／874611a）仍待使用者確認，和本片字幕無關。

### 未能取得／付費課程內容（照實寫，不補寫）

- 只有英文自動產生（ASR）字幕，沒有人工字幕；參數名多處被 ASR 走樣，條目中的 Copter 參數名多為代理依發音對應。第二輪對原始 ASR 確認了幾處推定（例如 PSCXY_P、wpn nav_、P section E、PSC_P），但作者沒有拼出名稱，仍是推定，見各條 ASR 註記。
- 逐字字幕依著作權規則沒有存檔。第一輪只對照前一代理的繁中轉述筆記（約 10 秒粒度，筆記已不保留）。2026-10-26 第二輪改在內建瀏覽器頁內攔截播放器自己載入的原始 ASR 字幕（682 段，最後一段在 25:13，涵蓋整支影片），對 V5 全部 48 條逐條核對，時間戳改以字幕段落開始時間為準（約 1–2 s 精度）；字幕只在頁內讀，核完已暫停播放器、刪除頁內變數並關閉分頁，仍然沒有存檔。
- 影片畫面沒有取得：作者示範的 log 曲線、速度–時間示意圖、Mission Planner 參數畫面與其中的數值都無法取得（V5-30、V5-36 的示範結論只能轉述）。
- 說明欄提到的 Patreon PDF 調參指南與 AOS RC 付費課程（作者說大機專屬內容在那裡）沒有取得：付費內容，本次未存取。
- 官方 QLoiter Mode 頁（qloiter-mode.html）、QUICKTUNE、Notch Filtering 等子頁本次沒有讀，條目中凡指向那些頁的內容都沒有核對。
- 作者當時使用的 ArduCopter 版本原始碼本機沒有，Copter 端的單位與行為（例如 `LOIT_ACC_MAX` 在 Copter 的實作）未核對。
- 宣傳段：00:00:00 Patreon PDF 宣傳、00:01:06 大機付費課程（AOS RC）、00:24:31 片尾 PDF 宣傳；其餘為技術內容，所以整支不算課程宣傳片。

### 條目

數字標示（2026-10-26 起，本節一體適用）：候選參數表與各欄寫的 874611a「預設」「範圍」「常數」都是韌體預設（附檔名:行號；本節沒有逐條標〔韌體預設〕，一律照此讀），不是建議值。「repo 疊層」「SITL board 疊層」「HIL 內嵌預設檔」的值是本專案現況描述，也不是建議值。官方文件寫的數值、範圍、公式（例如 [V5-31](#v5-31) 的 Step 7 依 `Q_M_THST_HOVER` 設 `Q_P_D_ACC_P`／I、[V5-35](#v5-35) 的位置與速度 P 減半、[V5-42](#v5-42) 的 `Q_WP_ACC_CNR` 0＝2×`Q_WP_ACC`）是官方文件原文：頁面附在同條「官方交叉驗證」的連結，wiki commit 是 Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`；全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，以擷取日 2026-10-26 的 latest 頁為準（見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。官方數字都是官方給的起點、公式或說明，不是本專案的建議值，套用前要確認目標韌體版本與機體。作者設定的 PID／濾波／限制數值不記（例如 [V5-09](#v5-09)、[V5-12](#v5-12) 的煞車延遲只記「多數情況不加延遲」的做法），只記做法與比例關係；[V5-20](#v5-20) 每次乘 1.1 或 1.2 是作者方法的步幅，標「作者經驗（Copter 小機）」，未經官方或本專案驗證，不可當通過判準。本知識庫不提出本專案建議值；任何改動只能在有實機 Log 之後經 change_proposal 由使用者批准。單位欄的 `data/S1.json`／`data/S2.json` 與註記裡的 `data/S1.md`／`data/S2.md`／`data/renames.md` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v5-01"></a>

#### V5-01 · [00:00:25–00:01:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=25s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 00:30 起；條目起點 00:25 差 5 s，在容許內；「速度、加速度、jerk」是後文內容的歸納，方向正確）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：本集處理 loiter、水平與垂直位置控制器、航點導航這幾層；要調的不只決定迴路反應的 PID，還有決定飛行手感與整體表現的上層限制參數。
- **適用條件**：ArduCopter；系列第 5 集。作者在 00:08:50、00:14:13 指回前幾集的調法；「前幾集已調好內迴圈（rate／姿態）與垂直速度、加速度迴路」是代理依系列結構推定的前提，作者在本段沒有明說。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「內迴圈合格後才調外迴圈」以及「PID 增益和運動學限制分開處理」這兩個順序可以移植。874611a 的 QuadPlane 用的是同一套 AC_PosControl／AC_Loiter／AC_WPNav 程式庫，參數加 Q_ 前綴（`Q_P_*`、`Q_LOIT_*`、`Q_WP_*`）。
- **不應直接移植**：Copter 全程都是多旋翼飛行；QuadPlane 的 AUTO 固定翼航段走 L1／TECS，不用這些參數。本片的模式範圍（Loiter、PosHold、Auto）不能直接等同 QuadPlane 的整個任務。
- **4+1 轉譯（方法層次）**：4+1 的調參順序照官方 Overview：QSTABILIZE 先調 `Q_A_RAT_*`／`Q_A_ANG_*`，再到 QHOVER 調垂直（`Q_P_D_*`），然後 QLOITER（`Q_P_NE_*`、`Q_LOIT_*`），最後 AUTO 的 VTOL 段（`Q_WP_*`）；轉換與固定翼（L1、TECS、`RLL_RATE_*`／`PTCH_RATE_*`）是另一條線，本片沒有涵蓋。大慣量、大槳的升力系統頻寬低，外迴圈的響應要明顯慢於內迴圈，否則外迴圈修正會被內迴圈延遲放大成低頻擺盪。先用 Log 驗證：QSTABILIZE 與 QHOVER 下 PIQR／PIQP 的 Tar 對 Act、ATT 的 DesRoll／Roll 與 DesPitch／Pitch 追得上，PIQx.Flags 沒有長時間 LIMIT；HIL 板另外要先做全表備份確認生效值（內嵌預設檔裡的 4.6 舊名會被靜默略過）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：一致（consistent）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（官方建議語氣：先在 QSTABILIZE 調 Rate Roll/Pitch P，再 QHOVER 高度，再 QLOITER，最後 Auto 航點）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_LOIT_*`、jerk 屬 input shaping 手感參數，和 PID 分開）
- **驗證方式**：調外迴圈前，先確認內迴圈合格：PIQR／PIQP 的 Tar 對 Act，以及姿態目標對實際（ATT.DesRoll／Roll、DesPitch／Pitch）。內迴圈沒調好就調外迴圈，結果無法歸因。
- **ASR 註記**：無。

<a id="v5-02"></a>

#### V5-02 · [00:01:06–00:01:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=66s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:06 起；作者也說大機幾乎一定能從更進階的方法受益）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者明說本系列針對約 8 吋槳以下的業餘機；更大、更重或商用工業機體需要他另外課程裡更進階的方法。
- **適用條件**：作者自己界定的適用範圍。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可以當成適用範圍警示：本片裡「預設值通常就好」「往返幾公尺就夠」這類經驗都是小機的結論。
- **不應直接移植**：Pioneer（22 吋、12S）與 Hero（15 吋、6S）都超出作者的範圍。任何「預設值合適」的判斷都不能直接沿用；大機專屬的內容本片沒有提供。
- **4+1 轉譯（方法層次）**：把作者的經驗值一律視為「小機經驗」：每一條要沿用到 Pioneer／Hero 前，都要在本機重新量。官方 Tuning Process 的初值本來就依槳徑分級（Step 3），官方 `SCHED_LOOP_RATE` 說明也提到較重機體慣量大、有效響應低，兩者都支持「大機要另訂」。大槳推力建立慢、升力馬達有效頻寬低，再加上機翼與機身的氣動力，「預設值通常就好」的前提不成立。先用 SITL 的 Log 驗證預設值在本機的表現，HIL 再逐次同意。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（初值依槳徑分級，支持「大小機要分開訂」；但官方沒有作者那種 8 吋界線）
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)（`SCHED_LOOP_RATE` 段：較重機體慣量大、有效控制響應較低）
- **驗證方式**：每一條要沿用的經驗，都先在 SITL（S1d preset、實例 520–527）上用同一組動作跑一次，拿 PSCN／PSCE／PSCD 判斷預設值在本機是否真的合適，再決定要不要用。
- **ASR 註記**：無。

<a id="v5-03"></a>

#### V5-03 · [00:01:18–00:01:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=78s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:28 起；條目起點 01:18 差 10 s，在容許內；原意忠實）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：Loiter 控制器位在 roll／pitch 角度控制器之上，把水平速度控制器給的目標水平加速度換成角度控制器要追的目標傾角。
- **適用條件**：ArduCopter 的 Loiter 模式；作者口頭描述的分層。這個分工和 874611a 程式碼的分工不同（見 `not_portable`），「作者的說法是簡化版」是代理判讀。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「水平加速度命令→傾角命令」這個串接概念適用 QLOITER：874611a 的 mode_qloiter.cpp:117-123 呼叫的是同一套 AC_Loiter 與 AC_PosControl。
- **不應直接移植**：874611a 的分工和作者講的不一樣：加速度→傾角的換算在 AC_PosControl::`accel_NE_mss_to_lean_angles_rad`（AC_PosControl.cpp:1608）；AC_Loiter 做的反而是把駕駛桿量（傾角）換成期望加速度，並處理煞車（AC_Loiter.cpp:174-207、318-403）。4+1 若開了 `Q_FWD_THR_USE`，機頭方向的加速度改由前推馬達產生，俯仰被 `Q_FWD_PIT_LIM` 限住，就不再是單純的傾角幾何。
- **4+1 轉譯（方法層次）**：QLOITER 在 874611a 的鏈路是：AC_Loiter 把桿量（傾角）轉成期望加速度並處理 drag 與煞車 → AC_PosControl 的位置 P、速度 PID 產生目標加速度 → `accel_NE_mss_to_lean_angles_rad` 換成傾角 → transition->`set_VTOL_roll_pitch_limit` 夾角 → 姿態控制器（mode_qloiter.cpp:112-131）。4+1 的差異點有兩個：(1) `Q_FWD_THR_USE` 開啟時，機頭方向的加速度改由前推馬達產生（`assign_tilt_to_fwd_thr`，mode_qloiter.cpp:129），俯仰被 `Q_FWD_PIT_LIM` 限住；(2) 前飛時機翼升力與阻力會改變傾角與加速度的對應。先用 Log 驗證：讀回 `Q_FWD_THR_USE` 的實際值（repo 疊層沒寫，推定為預設 0），再比對 PSCN.TAN／PSCE.TAE 與 ATT.DesRoll／DesPitch；開了前推時另看 RCOU 前推通道。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_FWD_THR_USE` | 存在 | 無（列舉值；`data/S2.json` 無 @Units） | 0 Off／1 所有位置控制 Q 模式／2 除 QAUTOTUNE、QACRO 外所有 Q 模式；預設 0（quadplane.cpp:527-532）。repo SITL board 疊層沒有寫這個參數，推定為預設 0【推論】；HIL 板實際值以全表備份為準。官方（parameters.html#q-fwd-thr-use）：啟用時應把 `Q_VFWD_GAIN` 設 0，不可用於尾坐。 |
  | `Q_FWD_PIT_LIM` | 存在 | deg（取自 `data/S2.json`） | deg，範圍 0–5，預設 3（quadplane.cpp:518-525）；只在 `Q_FWD_THR_USE` 生效時限制低頭；位置控制器前向飽和時 10 s 內放寬到 `Q_A_ANGLE_MAX`（[`data/S2.json`](./data/S2.json) 註記，quadplane.cpp:2972-2998）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-p-ne-vel-p](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-p)（官方：速度誤差轉成目標加速度）
  - [Plane 全參數表（latest） #q-fwd-thr-use](https://ardupilot.org/plane/docs/parameters.html#q-fwd-thr-use)（官方：用前推油門取代前傾，前傾量由 `Q_FWD_PIT_LIM` 限制）
  - [Plane 全參數表（latest） #q-fwd-pit-lim](https://ardupilot.org/plane/docs/parameters.html#q-fwd-pit-lim)
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（只說導航／loiter 看 Loiter 控制器參數，沒有描述分層）
- **驗證方式**：QLOITER 往返時，拿 PSCN.TAN／PSCE.TAE（目標加速度）比對 ATT.DesRoll／DesPitch 換算出的 g·tan(角)。若 `Q_FWD_THR_USE`≠0，機頭方向的差異應出現在前推油門（RCOU 前推通道），而不是 DesPitch。
- **ASR 註記**：無。

<a id="v5-04"></a>

#### V5-04 · [00:01:45–00:02:13](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=105s) · F VTOL 水平（Loiter／航點） · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:45–02:21；「只是幾何關係、不依賴 PID 增益」相符；隱含前提已標成推定）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：Loiter 層沒有 PID 可調，因為傾角與水平加速度只是幾何關係；這層要調的是決定移動、加速、煞車手感的限制參數。
- **適用條件**：作者沒有明說。隱含前提：水平力只來自推力傾斜，沒有機翼氣動力。
- **影片中的 Copter 參數**：`LOIT_SPEED`、`LOIT_ACC_MAX`、`LOIT_ANG_MAX`、`LOIT_BRK_ACCEL`、`LOIT_BRK_DELAY`、`LOIT_BRK_JERK`
- **對 QuadPlane 可移植**：「不要在 loiter 層找 PID，要調的是限制值」可以移植：874611a 的 `Q_LOIT_*` 只有速度、加速度、角度、煞車、選項參數，沒有 PID（AC_Loiter.cpp `var_info`）。
- **不應直接移植**：QuadPlane 的傾角↔加速度關係會被機翼升力與阻力、側面積、風標效應（`Q_WVANE_*`）、前推馬達打亂，「純幾何」只是近似。
- **4+1 轉譯（方法層次）**：「QLOITER 層只調限制、不找 PID」可移植；官方也把 `Q_LOIT_*` 列在 Step 13 的手感參數裡。但大型 4+1 的傾角與加速度不是純幾何：前飛、側飛時機翼與機身產生升力、阻力與側力，大慣量也讓姿態跟不上加速度命令。⚠ 更正本條原驗證方法：PSCN.AN／PSCE.AE 本身就是用目前傾角換算的（AC_PosControl.cpp:1502-1508 的 `lean_angles_to_accel_NE_mss`），拿它和傾角換算值比是循環比較。要量化氣動偏離，應比較 PSCN.VN／PSCE.VE 的時間微分（實際加速度）和 AN／AE（幾何加速度）的差，分無風與有風（`SIM_WIND_*`，只限 SITL）兩組。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |
  | `Q_LOIT_ACC_MAX_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 1–9.81。函式庫預設 5.0、QuadPlane `defaults_table` 2.5（quadplane.cpp:596）。只進 NE_set_correction_speed_accel_m（AC_Loiter.cpp:118、141）；開機 sanity check 夾到 g·tan(`Q_A_ANGLE_MAX`)（AC_Loiter.cpp:306-307）。官方顯示名就是 Loiter maximum correction acceleration。舊名 `Q_LOIT_ACC_MAX`（cm/s/s）×0.01。repo 疊層兩機 1。 |
  | `Q_LOIT_ANG_MAX` | 存在 | deg（取自 `data/S2.json`） | deg，範圍 0–45。函式庫預設 0（＝2/3×min(`Q_A_ANGLE_MAX`, 位置控制器上限)），但 QuadPlane `defaults_table` 改成 15（quadplane.cpp:595）⇒ 沒寫過的 QuadPlane 實際是 15，不是條目寫的 0。非 0 時仍被位置控制器上限夾住（AC_Loiter.cpp:233-241）。駕駛推桿的最大加速度＝g·tan(本值)（AC_Loiter.cpp:331），放桿後的 drag 減速也和它成正比（:350）。未改名。repo 疊層 Pioneer 7、Hero 15。 |
  | `Q_LOIT_BRK_ACC_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.25–2.5。函式庫預設 2.5、QuadPlane `defaults_table` 0.5（quadplane.cpp:597）。舊名 `Q_LOIT_BRK_ACCEL`（cm/s/s）×0.01。repo 疊層兩機 0.25（下限）。 |
  | `Q_LOIT_BRK_JRK_M` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，@Range 5–50。函式庫預設 5、QuadPlane `defaults_table` 2.5（quadplane.cpp:598），低於 @Range 下限（[`data/S2.md`](./data/S2.md) 陷阱 G6）。同一個 jerk 同時限制煞車加速度的建立與撤除（AC_Loiter.cpp:365）。舊名 `Q_LOIT_BRK_JERK`（cm/s/s/s）×0.01。repo 疊層兩機 5。 |
  | `Q_LOIT_BRK_DELAY` | 存在 | s（取自 `data/S2.json`） | s，範圍 0–2；預設 1.0（AC_Loiter.cpp:21、51），QuadPlane 沒有覆寫；未改名。延遲只延後煞車項，drag 減速從放桿就作用（AC_Loiter.cpp:350-360）。repo 疊層 Pioneer 0、Hero 0.5。 |

- **官方交叉驗證**：一致（consistent）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_LOIT_*` 列為 input shaping 參數）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（Loiter 不太需要調）
  - [Plane 全參數表（latest） #q-loit-parameters](https://ardupilot.org/plane/docs/parameters.html#q-loit-parameters)（`Q_LOIT_*` 只有速度、加速度、角度、煞車、選項，沒有 PID）
- **驗證方式**：在 SITL 無風與有風（`SIM_WIND_*`，只限 SITL）各做一次 QLOITER 等速飛行，比較 PSCN.AN／PSCE.AE 與傾角換算值的差距，量化機翼氣動力造成的偏離。
- **ASR 註記**：參數名是前一位代理依發音對應的。

<a id="v5-05"></a>

#### V5-05 · [00:02:13–00:02:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=133s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 02:21 起；條目起點 02:13 差 8 s）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：本集參數都在 Mission Planner 的 Config → Full Parameter List，用搜尋框找。
- **適用條件**：Mission Planner。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：本專案可以在 GUI「設定調整」的 Full Parameter List 查，或用 `python -m vtol_hil.params --sitl <I> --airframe <X> diff` 查 Q_LOIT_ 前綴。
- **不應直接移植**：QuadPlane 的參數名要加 Q_，而且 874611a 改過名（例如 `Q_LOIT_SPEED`→`Q_LOIT_SPEED_MS`，2026 年 1 月的 4.7 轉換，AC_Loiter.cpp:261-296），用 Copter 名稱搜不到。HIL 讀參數要開埠，必須當次同意，而且只能走 `PARAM_REQUEST_LIST`（CLAUDE#1、#2）。
- **4+1 轉譯（方法層次）**：874611a 的名稱和 Copter 不同（Q_ 前綴、4.7 改名加 \_M／\_MS 後綴、jerk 是 `Q_P_JERK_NE`／`Q_P_JERK_D`），搜尋要用 874611a 的名字；官方文件與 4.7.1 的 `Q_P_NE_JERK`／`Q_P_D_JERK` 在 874611a 不存在。本專案用 GUI 的 Full Parameter List 或 vtol_hil.params diff 查。HIL 板讀參數要開埠，每次當次同意，只走 `PARAM_REQUEST_LIST`（CubeBlack 不送 MAVFTP）。先驗證：名稱對 param_names_A8_874611a.txt；生效值以 SITL 讀回或 HIL 全表備份為準，不以 .param 檔或內嵌預設為準。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Parameters #quadplane-parameter-setup](https://ardupilot.org/plane/docs/quadplane-parameters.html#quadplane-parameter-setup)（官方：QuadPlane 參數都以 Q_ 開頭，和 Copter 對應參數很像）
  - [Plane 全參數表（latest）](https://ardupilot.org/plane/docs/parameters.html)（latest 參數頁；Mission Planner 介面路徑不在本次讀過的 QuadPlane 頁面內）
- **驗證方式**：用 `vtol_hil`/sitl/data/param_names_A8_874611a.txt 或 SITL 讀回，確認名稱存在。
- **ASR 註記**：無。

<a id="v5-06"></a>

#### V5-06 · [00:02:25–00:02:51](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=145s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 04:15 → 02:51（原結束點把後面五個 loiter 參數都包進來；內容在字幕 02:36 起，原意相符）。作者在 11:27 對同一參數另給了「加速到最高速的最大加速度」的定義，見 [V5-25](#v5-25)；本條以 874611a 原始碼與官方說明（修正加速度）為準的處理是對的。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`LOIT_ACC_MAX` 是 loiter 修正位置誤差時用的最大加速度；值越大，修正越快、越積極。
- **適用條件**：Copter Loiter；作者沒有給數值，也沒有講單位與韌體版本（「Copter 4.5／4.6、cm/s/s」是代理依 2025-04 上傳日期推定）。
- **影片中的 Copter 參數**：`LOIT_ACC_MAX`
- **對 QuadPlane 可移植**：語意對應 874611a 的 `Q_LOIT_ACC_MAX_M`（官方說明是 loiter maximum correction acceleration）。原始碼裡它確實只拿來設定位置控制器的「修正」加速度上限（AC_Loiter.cpp:118、141），和作者這裡的說法一致。
- **不應直接移植**：874611a 的單位是 m/s/s（舊 cm 值乘 0.01），而且程式會把它夾在 g·tan(最大傾角) 以下（AC_Loiter.cpp:307）。大機可用傾角與推力餘裕較小，能用的修正加速度比小機低。repo 的 SITL board 疊層記載兩機都是 1 m/s/s。
- **4+1 轉譯（方法層次）**：`Q_LOIT_ACC_MAX_M` 管的是「修正位置誤差」的加速度上限，對大型 4+1 主要影響陣風或風中漂移被拉回的力道。大機可用傾角與升力餘裕較小，修正加速度要落在懸停推力餘裕之內；升力馬達已接近飽和時，值設高只會讓混控器更常受限（PIQx.Flags bit0、RATE.xOut 接近 ±1、MOTB.ThrAvMx 壓低）、吃掉姿態權限。側風時機翼與機身的側向力是持續擾動，修正加速度與速度迴路 I 一起決定能否守住位置。先用 Log 驗證：製造小位置誤差後放桿，看 PSCN.TAN／PSCE.TAE 的修正峰值是否頂到上限、PSCN.TPN−PN 的收斂、PIQx.Flags bit0、MOTB.ThrAvMx 與 QTUN.ThO（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_ACC_MAX_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 1–9.81。函式庫預設 5.0、QuadPlane `defaults_table` 2.5（quadplane.cpp:596）。只進 NE_set_correction_speed_accel_m（AC_Loiter.cpp:118、141）；開機 sanity check 夾到 g·tan(`Q_A_ANGLE_MAX`)（AC_Loiter.cpp:306-307）。官方顯示名就是 Loiter maximum correction acceleration。舊名 `Q_LOIT_ACC_MAX`（cm/s/s）×0.01。repo 疊層兩機 1。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-loit-acc-max-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-acc-max-m)（官方顯示名：Loiter maximum correction acceleration；值越高修正位置誤差越積極）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：QLOITER 中，用小幅推桿製造位置誤差後放桿，看 PSCN.TAN 的修正峰值是否頂到 `Q_LOIT_ACC_MAX_M`，以及 PSCN.TPN−PN 的收斂時間。同時看 QTUN.ThO、MOTB.ThrAvMx／ThrOut 與 PIQx.Flags bit0 有沒有接近飽和（`MOTB.ThLimit` 只在有啟用電流限制時當參考，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1）。
- **ASR 註記**：參數清單裡的 `LOIT_ACC_MAX` 是代理依發音對應的。本條 [00:02:35](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=155s) 的 ASR 作 "Lit Max"；同一個名稱在 [00:11:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=662s) 作 "Lloyd act max"、[00:11:29](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=689s) 作 "Litmax"（見 [V5-24](#v5-24)、[V5-25](#v5-25)）；代理都對應成 `LOIT_ACC_MAX`（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v5-07"></a>

#### V5-07 · [00:02:51–00:03:10](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=171s) · D VTOL 姿態與命令整形 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:25–04:15 → 02:51–03:10（原起點早 26 s）；作者原意與適用條件的語氣——原話是一般做法（近似 usually set equal），不是作者個人習慣，原先寫「作者習慣」「作者的個人偏好」把一般做法寫成了個人偏好；另註明 ASR 原話把它說成 position hold mode 的最大傾角。類型欄沒有收到更正，維持原標。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`LOIT_ANG_MAX` 通常設成和 `ANGLE_MAX` 相同，讓 Stabilize、AltHold、Loiter 的最大傾角一致，切模式時駕駛手感不變。
- **適用條件**：作者說這是一般做法（"usually set equal"），不是只講他自己的習慣；Copter 手飛；作者把 `LOIT_ANG_MAX` 說成 position hold 模式的最大傾角（ASR 原文如此，推測指 Loiter），沒有談機型限制。
- **影片中的 Copter 參數**：`LOIT_ANG_MAX`、`ANGLE_MAX`
- **對 QuadPlane 可移植**：「各模式傾角上限一致，切模式時手感不跳」這個想法可以參考，用在 QSTABILIZE／QHOVER／QLOITER 之間。
- **不應直接移植**：`Q_LOIT_ANG_MAX` 的函式庫預設 0（＝取 `Q_A_ANGLE_MAX` 與位置控制器上限（`Q_P_ANGLE_MAX`）較小者的 2/3），但 874611a QuadPlane `defaults_table` 改成 15（quadplane.cpp:595）〔韌體預設，不是建議值〕，所以沒寫過的 QuadPlane 不走 2/3 規則；設成非 0 時仍會被位置控制器上限夾住（AC_Loiter.cpp:233-241）。repo 的 SITL 疊層記載 Pioneer 是 `Q_LOIT_ANG_MAX` 7／`Q_A_ANGLE_MAX` 15，Hero 是 15／20（本專案現況描述，不是建議值）；兩機現況差距不同（Pioneer 的 QLOITER 上限比 `Q_A_ANGLE_MAX` 低得多，Hero 差距小得多）。要不要照作者說的一般做法把兩者拉成一致、拉成多少，由使用者經 change_proposal 決定。大傾角時 QuadPlane 機翼迎角與阻力變大、升力馬達餘裕變小，不能只為了手感一致就照搬。
- **4+1 轉譯（方法層次）**：「切模式時傾角上限一致」可以參考，但在 874611a 要先弄清實際上限：`Q_LOIT_ANG_MAX` 的有效值是 874611a QuadPlane `defaults_table` 的 15（quadplane.cpp:595；韌體預設，不是建議值）或疊層／板上寫入的值，非 0 時還被位置控制器上限夾住。官方另說明 VTOL 的俯仰／滾轉限制取 `Q_A_ANGLE_MAX` 與固定翼限制（`PTCH_LIM_MAX_DEG`、`PTCH_LIM_MIN_DEG`、`ROLL_LIMIT_DEG`）的較小者，除非設 `Q_OPTIONS` bit14，所以把 `Q_LOIT_ANG_MAX` 拉到等於 `Q_A_ANGLE_MAX` 不保證三種模式真的一樣。對大型 4+1，提高 QLOITER 傾角上限會同時提高推桿加速度與放桿後的 drag 減速（兩者都隨 g·tan(傾角上限) 變），大傾角也會加大機翼迎角變化與升力馬達負擔。兩機現況差距不同（見「不應直接移植」），要分機評估，調整幅度不在本知識庫提出；Pioneer 疊層檔名序號 1E0033 與備用 CubeBlack 相同，引用前先確認出處。先用 Log 驗證：各模式實際頂到的 ATT.DesRoll／DesPitch 上限，以及推力餘裕（`MOTB.ThrAvMx`、`QTUN.ThO`、`RATE.xOut` 是否接近 ±1、`PIQx.Flags` bit0；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0、未解鎖或沒有電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_ANG_MAX` | 存在 | deg（取自 `data/S2.json`） | deg，範圍 0–45。函式庫預設 0（＝2/3×min(`Q_A_ANGLE_MAX`, 位置控制器上限)），但 QuadPlane `defaults_table` 改成 15（quadplane.cpp:595）⇒ 沒寫過的 QuadPlane 實際是 15〔韌體預設，不是建議值〕。非 0 時仍被位置控制器上限夾住（AC_Loiter.cpp:233-241）。駕駛推桿的最大加速度＝g·tan(本值)（AC_Loiter.cpp:331），放桿後的 drag 減速也和它成正比（:350）。未改名。repo 疊層 Pioneer 7、Hero 15（本專案現況描述）。 |
  | `Q_A_ANGLE_MAX` | 存在 | deg（取自 `data/S1.json`） | deg，範圍 10–80，預設 30。4.7 由 `Q_ANGLE_MAX`（cdeg）×0.01 而來（AC_AttitudeControl.cpp:1156-1191）；HIL 內嵌預設檔的舊名 `Q_ANGLE_MAX` 3000 被靜默略過（[`data/S1.md`](./data/S1.md) §0 第 5 點）。官方（quadplane-parameters.html#attitude-limiting-parameters）：VTOL 俯仰／滾轉限制取它與固定翼限制的較小者，`Q_OPTIONS` bit14 可改成只用它。Copter 的 `ANGLE_MAX` 在 QuadPlane 對應的就是它。repo 疊層 Pioneer 15、Hero 20。 |
  | `Q_P_ANGLE_MAX` | 存在 | deg（取自 `data/S2.json`） | deg，範圍 0–45，預設 0＝沿用 `Q_A_ANGLE_MAX`（官方說明）；實際上限還會和 althold 傾角取小值（AC_PosControl.cpp:1163-1172）。repo Pioneer 疊層 0。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-loit-ang-max](https://ardupilot.org/plane/docs/parameters.html#q-loit-ang-max)（官方：設 0 取 `Q_P_ANGLE_MAX`／`Q_A_ANGLE_MAX` 的 2/3，最大傾角仍受它們限制；沒有建議設成相等）
  - [Plane 全參數表（latest） #q-p-angle-max](https://ardupilot.org/plane/docs/parameters.html#q-p-angle-max)
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)（VTOL 俯仰／滾轉取 `Q_A_ANGLE_MAX` 與固定翼限制的較小者，`Q_OPTIONS` bit14 例外）
- **驗證方式**：先查目前傾角上限下 QTUN.ThO 與 `MOTB.ThrAvMx` 的推力餘裕。在 SITL 加大 `Q_LOIT_ANG_MAX` 後做全桿往返，看 ATT.DesPitch／Pitch 是否頂到上限、`PIQx.Flags` bit0 與 `RATE.xOut` 是否接近 ±1（飽和）、PSCD.TPD−PD 有沒有掉高度。`MOTB.ThLimit` 只在有啟用電流限制時當參考（`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1；SITL base 層 `BATT_MONITOR 0` 下一直是 1）。
- **ASR 註記**：`LOIT_ANG_MAX` 是代理依發音對應的。第二輪核對：ASR 原話把它說成 position hold mode 的最大傾角，依上下文推定指 Loiter，本條沿用 Loiter。另外，874611a 的 AC_Loiter 說明裡，Copter 端已經寫成 `PSC_ANGLE_MAX`／`ATC_ANGLE_MAX`，代表新版 Copter 的 `ANGLE_MAX` 可能已改名。

<a id="v5-08"></a>

#### V5-08 · [00:03:10–00:03:28](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=190s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:25–04:15 → 03:10–03:28（原起點早 45 s）；內容（最大煞車減速度、搖桿回中時）相符，作者原意補上「決定煞車有多積極」。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`LOIT_BRK_ACCEL` 是搖桿回中後 loiter 煞車用的最大減速度，決定煞車有多積極。
- **適用條件**：Copter Loiter；作者沒有給單位與數值（「Copter 4.5／4.6、cm/s/s」是代理推定）。
- **影片中的 Copter 參數**：`LOIT_BRK_ACCEL`
- **對 QuadPlane 可移植**：對應 `Q_LOIT_BRK_ACC_M`（874611a 單位 m/s/s，範圍 0.25–2.5）。
- **不應直接移植**：874611a 的實際煞車減速度是 `sqrt_controller`(期望速度, 0.5×`Q_P_NE_VEL_P`, `Q_LOIT_BRK_JRK_M`) 的結果再夾到這個上限（AC_Loiter.cpp:353-357）。所以速度迴路的 P 增益也會改變煞車行為，調過 `Q_P_NE_VEL_P` 之後要重看煞車。repo 的 SITL 疊層兩機都記 0.25，已經是下限。
- **4+1 轉譯（方法層次）**：對大型 4+1 要注意 874611a 放桿後的減速有兩部分：(1) 立即作用、和速度成正比的 drag 減速（最大駕駛加速度×v÷`Q_LOIT_SPEED_MS`，AC_Loiter.cpp:350）；(2) 經過 `Q_LOIT_BRK_DELAY` 才出現、斜率受 `Q_LOIT_BRK_JRK_M` 限制、上限 `Q_LOIT_BRK_ACC_M`、增益 0.5×`Q_P_NE_VEL_P` 的煞車項（:353-357）。高速時 drag 項可能比煞車項大，只改 `Q_LOIT_BRK_ACC_M` 不一定看得出差別【原始碼閱讀推論，待 SITL 驗證】。煞車時機體抬頭，機翼迎角與升力改變，可能伴隨高度上竄。先用 Log 驗證：PSCN.DAN 只含煞車項（drag 只扣在速度上，:369、374），DVN 的斜率才是 drag＋煞車的總和；同時看 PSCD.TPD−PD 有沒有高度波動。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_BRK_ACC_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.25–2.5。函式庫預設 2.5、QuadPlane `defaults_table` 0.5（quadplane.cpp:597）。舊名 `Q_LOIT_BRK_ACCEL`（cm/s/s）×0.01。repo 疊層兩機 0.25（下限）。 |
  | `Q_P_NE_VEL_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（@Units 未標；輸入 m/s、輸出 m/s/s 的增益）。範圍 0.10–10，Plane 分支預設 0.7（AC_PosControl.cpp:25）。也被 AC_Loiter 當作煞車 `sqrt_controller` 的增益來源（0.5×P，AC_Loiter.cpp:356）。舊名 `Q_P_VELXY_P` ×1。repo Pioneer 疊層 0.7。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-loit-brk-acc-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-acc-m)（官方：值越高，搖桿回中時停得越快）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：全速飛行後回中：在 PSCN.DAN（或 PSCE.DAE）找煞車期間期望加速度的平台值，看它是否等於 `Q_LOIT_BRK_ACC_M`；並記錄 PSCN.DVN 降到 0 所需的時間。
- **ASR 註記**：代理依發音對應。

<a id="v5-09"></a>

#### V5-09 · [00:03:28–00:03:46](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=208s) · F VTOL 水平（Loiter／航點） · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:25–04:15 → 03:28–03:46（原起點早 63 s）；語氣——原話是多數情況（近似 In most cases，04:42 又說平常不加延遲），原先「幾乎一律」講得太滿；數字政策——作者的延遲設定值不記，作者原意、適用條件、「不應直接移植」與 4+1 轉譯改寫成「作者多數情況不加延遲、回中立即煞車」（repo 疊層的 Pioneer 0、Hero 0.5 是本專案現況值，保留）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`LOIT_BRK_DELAY` 是回中到開始煞車之間的延遲，作者認為多數情況都不該加，因為駕駛要求減速、機體卻沒馬上反應最可怕。
- **適用條件**：作者的偏好（多數情況不加延遲、回中立即煞車；03:28 起，04:42 再提一次），Copter 手飛 Loiter。
- **影片中的 Copter 參數**：`LOIT_BRK_DELAY`
- **對 QuadPlane 可移植**：QLOITER 手飛時，縮短延遲可以讓回中後立刻減速，屬於可以參考的安全偏好。
- **不應直接移植**：874611a 預設是 1.0 s（AC_Loiter.cpp:21、51）；repo 的 SITL 疊層記載 Pioneer 0、Hero 0.5，兩機已經不一致。大機慣性大，照作者做法回中立即煞車、再配上高煞車 jerk，回中瞬間的俯仰反向可能比較猛。
- **4+1 轉譯（方法層次）**：縮短延遲的安全理由可以參考，但 874611a 在延遲期間並不是「完全沒反應」：drag 減速從放桿就開始，延遲只影響煞車項何時加入（AC_Loiter.cpp:350-360）。大慣量 4+1 若照作者做法不加延遲、回中立即煞車，又配較高的煞車 jerk，回中瞬間 drag 與煞車疊加，俯仰反向較猛，升力馬達負載瞬間變化也大。兩機疊層已不一致（Pioneer 0、Hero 0.5），要分機決定並記錄理由。先用 Log 驗證：RCIN 回中時刻、PSCN.DAN 開始出現煞車加速度的時刻、ATT.DesPitch 回拉幅度、PIQP.Flags 是否 LIMIT。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_BRK_DELAY` | 存在 | s（取自 `data/S2.json`） | s，範圍 0–2；預設 1.0（AC_Loiter.cpp:21、51），QuadPlane 沒有覆寫；未改名。延遲只延後煞車項，drag 減速從放桿就作用（AC_Loiter.cpp:350-360）。repo 疊層 Pioneer 0、Hero 0.5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-loit-brk-delay](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-delay)（官方只定義為煞車開始延遲，範圍 0–2 s，沒有建議值）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（列為手感參數）
- **驗證方式**：量 RCIN 俯仰／滾轉通道回到中立的時刻，與 PSCN.DAN（或 DAE）開始出現煞車加速度的時刻，兩者差應約等於 `Q_LOIT_BRK_DELAY`。同時看 ATT.DesPitch 的回拉幅度，以及 PIQP 是否飽和（Flags）。
- **ASR 註記**：代理依發音對應。

<a id="v5-10"></a>

#### V5-10 · [00:03:46–00:03:53](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=226s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:25–04:15 → 03:46–03:53（原起點早 81 s）；內容（全桿量時的最高水平速度）相符。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`LOIT_SPEED` 是 loiter 模式全桿量時的最高水平速度。
- **適用條件**：Copter Loiter；作者沒有給單位與數值（「Copter 4.5／4.6、cm/s」是代理推定）。
- **影片中的 Copter 參數**：`LOIT_SPEED`
- **對 QuadPlane 可移植**：對應 `Q_LOIT_SPEED_MS`（874611a 單位 m/s，預設 12.5；repo SITL 疊層兩機都記 5）。
- **不應直接移植**：874611a 的 loiter 另有一項和速度成正比的「阻力」減速：最大駕駛加速度 × v ÷ `Q_LOIT_SPEED_MS`（AC_Loiter.cpp:350）。所以改 `Q_LOIT_SPEED_MS` 也會改變放桿後的自然減速感。QuadPlane 在 Q 模式高速飛時有機翼升力，油門與高度的行為也會跟著變。
- **4+1 轉譯（方法層次）**：⚠ 更正：874611a 的 QuadPlane 預設 `Q_LOIT_SPEED_MS` 是 5（`defaults_table` 覆寫，quadplane.cpp:599），不是條目寫的函式庫預設 12.5。它是 QLOITER 的地速上限，也決定 drag 減速的比例：同一傾角上限下，速度上限越高，同速度時的 drag 越小、放桿後滑行越久。大型 4+1 在 Q 模式高速前飛時機翼會分擔升力，油門與高度控制的工作點跟著變；速度太高也逼近轉換空速範圍，QLOITER 不是拿來高速移動的。先用 Log 驗證：全桿直飛時 PSCN.DVN 是否飽和在上限、VN 跟不跟得上、QTUN.ThO 隨速度的變化與 CTUN.As（空速）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-loit-speed-ms](https://ardupilot.org/plane/docs/parameters.html#q-loit-speed-ms)（官方：loiter 模式下水平最高速度）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（指向 QLoiter Mode 頁看水平速度等可調參數；該頁本次未取得）
- **驗證方式**：全桿直飛，看 PSCN.DVN／TVN 是否飽和在 `Q_LOIT_SPEED_MS`、VN 跟不跟得上；並看 QTUN.ThO 隨速度的變化（機翼分擔升力）。
- **ASR 註記**：代理依發音對應。

<a id="v5-11"></a>

#### V5-11 · [00:03:53–00:04:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=233s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 02:25–04:15 → 03:53–04:18（原起點早 88 s）；內容（jerk 是加速度的導數、jerk 會在別的控制器再出現）相符。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`LOIT_BRK_JERK` 是煞車時的最大 jerk（加速度的導數），決定多快達到最大煞車減速度；jerk 類參數在後面的控制器還會反覆出現。
- **適用條件**：Copter Loiter；作者沒有給單位與數值（「Copter 4.5／4.6、cm/s/s/s」是代理推定）。
- **影片中的 Copter 參數**：`LOIT_BRK_JERK`
- **對 QuadPlane 可移植**：對應 `Q_LOIT_BRK_JRK_M`（874611a 單位 m/s/s/s，範圍 5–50；repo SITL 疊層兩機都記 5）。
- **不應直接移植**：874611a 的官方說明強調另一面：值越高，煞車中駕駛又推桿時，煞車撤除得越快（AC_Loiter.cpp:88-94）。程式碼用同一個 jerk 同時限制煞車加速度的建立與撤除（AC_Loiter.cpp:365），作者只講了建立那一半。
- **4+1 轉譯（方法層次）**：煞車 jerk 在 874611a 同時限制煞車加速度的建立與撤除（AC_Loiter.cpp:365）；作者講的是建立，官方說明講的是撤除，兩者不衝突，兩面都要測。QuadPlane 的 `defaults_table` 預設低於官方 @Range 下限，代表 ArduPilot 自己替 QuadPlane 選了比 Copter 溫和的值；大慣量 4+1 的姿態迴路跟不上高 jerk，過高只會變成姿態誤差與俯仰抖動。先用 Log 驗證：PSCN.DAN 在煞車開始、以及煞車中重新推桿時的斜率，PIQP.Err 與 ATT.DesPitch／Pitch 的落差。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_BRK_JRK_M` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，@Range 5–50。函式庫預設 5、QuadPlane `defaults_table` 2.5（quadplane.cpp:598），低於 @Range 下限（[`data/S2.md`](./data/S2.md) 陷阱 G6）。同一個 jerk 同時限制煞車加速度的建立與撤除（AC_Loiter.cpp:365）。舊名 `Q_LOIT_BRK_JERK`（cm/s/s/s）×0.01。repo 疊層兩機 5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-loit-brk-jrk-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-jrk-m)（官方強調另一面：值越高，煞車中駕駛又推桿時越快撤除煞車）
- **驗證方式**：在 PSCN.DAN 量煞車開始時的斜率（Δ加速度÷Δt），應約等於 `Q_LOIT_BRK_JRK_M`。再測一次煞車途中重新推桿，看 DAN 撤除的斜率。
- **ASR 註記**：代理依發音對應。

<a id="v5-12"></a>

#### V5-12 · [00:04:15–00:05:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=255s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：內容（字幕 04:20 起的速度–時間示意圖到 05:27 的分段描述、殘餘漂移較少）相符，時間在容許內沒有改；要修的是數字政策——適用條件的「作者示意時延遲設 0」是作者的限制設定值，改寫成「作者示意時不加延遲」。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：煞車過程可以拆成：回中→延遲→依 jerk 增加減速度→以最大煞車減速度等減速→接近停止時再依 jerk 收尾；jerk 越大，收尾越乾脆，停下後的殘餘漂移越少。
- **適用條件**：Copter Loiter；作者用速度–時間示意圖說明，並說平常會讓煞車不加延遲、立即反應。
- **影片中的 Copter 參數**：`LOIT_BRK_DELAY`、`LOIT_BRK_JERK`、`LOIT_BRK_ACCEL`、`LOIT_SPEED`
- **對 QuadPlane 可移植**：梯形加速度剖面可以當成解讀 QLOITER log 的模板：把一段煞車切成延遲段、jerk 段、等減速段、收尾段。
- **不應直接移植**：874611a 的實作還疊加了 `sqrt_controller`（跟速度 P 有關）與速度比例阻力（AC_Loiter.cpp:350-369），實際曲線不是純梯形。大機能不能跟上，還受速度迴路頻寬限制；「殘餘漂移少」要實測才知道。
- **4+1 轉譯（方法層次）**：梯形加速度剖面可以當判讀模板，但在 874611a 要改成「drag（放桿立即開始、隨速度衰減）＋煞車（延遲後、jerk 限斜率、有上限）」兩項疊加，且煞車項用 `sqrt_controller`，接近停止時會自然縮小（AC_Loiter.cpp:350-374）。大型 4+1 的實際速度還受速度迴路與姿態迴路頻寬限制，VN 會落後 DVN；殘餘漂移要看位置過衝，不是看 DVN。先用 Log 驗證：把 PSCN.DVN、TVN、VN、DAN 畫在一起，切出延遲段、jerk 段、等減速段與收尾段，再比較不同 `Q_LOIT_BRK_JRK_M` 下 PN 相對最終停止點的過衝。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_BRK_DELAY` | 存在 | s（取自 `data/S2.json`） | s，範圍 0–2；預設 1.0（AC_Loiter.cpp:21、51），QuadPlane 沒有覆寫；未改名。延遲只延後煞車項，drag 減速從放桿就作用（AC_Loiter.cpp:350-360）。repo 疊層 Pioneer 0、Hero 0.5。 |
  | `Q_LOIT_BRK_JRK_M` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，@Range 5–50。函式庫預設 5、QuadPlane `defaults_table` 2.5（quadplane.cpp:598），低於 @Range 下限（[`data/S2.md`](./data/S2.md) 陷阱 G6）。同一個 jerk 同時限制煞車加速度的建立與撤除（AC_Loiter.cpp:365）。舊名 `Q_LOIT_BRK_JERK`（cm/s/s/s）×0.01。repo 疊層兩機 5。 |
  | `Q_LOIT_BRK_ACC_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.25–2.5。函式庫預設 2.5、QuadPlane `defaults_table` 0.5（quadplane.cpp:597）。舊名 `Q_LOIT_BRK_ACCEL`（cm/s/s）×0.01。repo 疊層兩機 0.25（下限）。 |
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-loit-brk-delay](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-delay)
  - [Plane 全參數表（latest） #q-loit-brk-jrk-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-jrk-m)
  - [Plane 全參數表（latest） #q-loit-brk-acc-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-brk-acc-m)
  - （官方 QuadPlane 文件沒有描述煞車剖面；以上只支持各參數的語意）
- **驗證方式**：把 PSCN.DVN、VN、DAN 畫在同一張圖，切出各段。比較不同 `Q_LOIT_BRK_JRK_M` 時，VN 過零之後的位置過衝（PSCN.PN 相對最終停止點的距離）。
- **ASR 註記**：煞車參數名在 ASR 裡都走樣：[00:04:34](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=274s) 作 "LOT break delay"、[00:04:46](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=286s) 作 "Liter jerk"、[00:04:59](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=299s) 作 "LO brake excel"、[00:05:09](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=309s) 作 "LOT brake jerk"；代理依發音對應成 `LOIT_BRK_DELAY`、`LOIT_BRK_JERK`、`LOIT_BRK_ACCEL`，名字本身是推定（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v5-13"></a>

#### V5-13 · [00:05:22–00:06:00](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=322s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 05:27 起；條目起點 05:22 差 5 s；「一架機沒有理想值」、毛躁、遲鈍都相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：Loiter 限制參數不算傳統意義的調參：一架機沒有理想值，看用途與駕駛手感決定；值高較靈敏，過高會毛躁，過低則遲鈍、煞停時漂很久。
- **適用條件**：作者沒有說明機型條件。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：把 `Q_LOIT_*` 當成「需求規格」而不是「穩定性調參」來看，這個觀念可以移植：先依用途（起降點附近定點、手動微調）訂需求，再設值。
- **不應直接移植**：大型 QuadPlane 的上限還受推力餘裕與結構負載限制，不只是手感問題；「調高更靈敏」可能碰到升力馬達飽和。
- **4+1 轉譯（方法層次）**：把 `Q_LOIT_*` 當需求規格的觀念直接適用，官方也把它們放在 Step 13 的手感參數。4+1 的需求來自用途：起降點附近定點、手動微調、在風中守住位置，而不是高速移動（高速段交給固定翼）。對大機，「調高更靈敏」的上限是升力馬達推力餘裕、姿態權限與結構負載，不只是手感。先用 Log 驗證：每次改值都用同一組往返動作，比較 PSCN／PSCE 的追蹤與受限時間比例（PIQx.Flags bit0 為 1、RATE.xOut 接近 ±1 的樣本比例，以及 MOTB.ThrAvMx；`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：一致（consistent）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（官方：這組參數決定手感，可讓激進的調參飛起來仍溫和）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（QLOITER 常常不需要調）
- **驗證方式**：每改一次值，就在 SITL 做同一組往返動作，比較 PSCN／PSCE 的速度追蹤，以及 PIQx.Flags bit0 為 1、RATE.xOut 接近 ±1 的時間比例（SITL base 層 `BATT_MONITOR 0`，`MOTB.ThLimit` 一直是 1，不能用來量受限比例）。
- **ASR 註記**：無。

<a id="v5-14"></a>

#### V5-14 · [00:06:00–00:07:08](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=360s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 06:03–07:12；盡快、不轉 yaw、幾公尺就夠都相符）。另外修了一處不是字幕的問題：「不應直接移植」原本仍寫 `Q_WVANE_ENABLE`=1 會讓機頭轉向迎風，和同條 4+1 轉譯的更正互相矛盾，已依原始碼統一。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：水平調參飛行：在 Loiter 或 PosHold 沿南北、東西方向盡快來回衝刺，末端急反向，全程不轉 yaw；每段幾公尺就夠，記 log。
- **適用條件**：作者的 8 吋以下小機。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「沿北、東兩軸，固定機頭，末端急反向」的激勵設計可以移植到 QLOITER（Plane 沒有 PosHold；874611a 的 Q 模式只有 QSTABILIZE、QHOVER、QLOITER、QLAND、QRTL、QACRO、QAUTOTUNE）。這樣 PSCN 與 PSCE 會各自得到乾淨的步階。
- **不應直接移植**：大機加減速慢（repo SITL 疊層的 `Q_LOIT_BRK_ACC_M` 只有 0.25 m/s/s），幾公尺可能根本到不了 `Q_LOIT_SPEED_MS`，距離要用 v²/(2a) 重算，並另訂安全空域。QuadPlane 側飛時機翼與機身側面阻力和縱向飛行差很多，兩軸對應到機體的前後、左右，要分開評估。weathervane 只有在 `Q_WVANE_GAIN` 為正值時才會讓機頭自己轉向迎風、違反「不轉 yaw」：874611a 在 gain≤0 時不動作（AC_WeatherVane.cpp:110），repo Pioneer 疊層是 `Q_WVANE_ENABLE` 1、`Q_WVANE_GAIN` 0，所以只看 ENABLE=1 不能推定會轉頭（見 4+1 轉譯第 (4) 點）；測試前讀回這兩個參數確認，要關也只在 SITL 暫時關。HIL 改參數要當次同意並先做全表備份；在 HIL 上做急反向是真板機動，要照 CLAUDE#12 先在 SITL 做完。
- **4+1 轉譯（方法層次）**：激勵設計可移植到 QLOITER（Plane 沒有 PosHold；QHOVER 只定高、不定點）。調整：(1) 大型 4+1 加速慢，往返距離要依速度上限與加減速上限重算，另訂安全空域；(2) 機頭朝北時 PSCN 是機體縱向、PSCE 是側向，側飛有機翼與機身側面阻力，兩軸要分開評估，機頭朝東再做一次讓兩個機體軸各自出現在兩個 Log 軸；(3) 照官方 Step 11 的精神，從小桿量逐步加到全桿，不要第一趟就全速急反向；(4) ⚠ 更正 weathervane：874611a 的 Plane 預設 `Q_WVANE_ENABLE`=1 但 `Q_WVANE_GAIN`=0，gain 為 0 時 `get_yaw_out`() 直接不動作（AC_WeatherVane.cpp:110），repo Pioneer 疊層也是 gain 0，所以先前寫的「疊層 ENABLE=1 會讓機頭轉向迎風」依原始碼不成立（「不應直接移植」欄已同步改正）；但只要 gain 被設成正值，QLOITER 就會轉頭，測試前仍要讀回確認。HIL 上做急反向是真板機動，照 CLAUDE#12 先 SITL。先用 Log 驗證：ATT.Yaw 全程固定、TVN 有一段真的到達並維持在速度上限。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WVANE_ENABLE` | 存在 | 無（列舉值 -1／0／1…；874611a 原始碼 AC_WeatherVane.cpp:24-29，`data/S1.json`／`data/S2.json` 未收錄） | Plane 預設 1（AC_WeatherVane.cpp:10、29），但 `Q_WVANE_GAIN` 的 Plane 預設是 0，而 `get_yaw_out`() 在 gain≤0 時直接不動作（AC_WeatherVane.cpp:110）⇒ 只看 ENABLE=1 不代表會轉頭。QSTABILIZE、QHOVER 本來就不做 weathervane（quadplane.cpp:3906-3920）。repo Pioneer 疊層 ENABLE 1、GAIN 0。 |
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |
  | `Q_WVANE_GAIN` | 存在 | 無（@Units 未標；874611a 原始碼 AC_WeatherVane.cpp:31-37，`data/S1.json`／`data/S2.json` 未收錄） | （補充，非原候選）無單位增益，@Range 0.5–4，Plane 預設 0（AC_WeatherVane.cpp:13、31-37）；repo Pioneer 疊層 0 ⇒ 依原始碼 weathervane 不會作用；Hero 疊層沒寫，推定為預設 0【推論】。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（官方的評估動作是姿態層：從小桿量逐步加到全桿，過衝或振盪就停；沒有 loiter 往返測試）
  - [Plane 全參數表（latest） #q-wvane-enable](https://ardupilot.org/plane/docs/parameters.html#q-wvane-enable)
- **驗證方式**：用 ATT.Yaw 確認全程航向固定。機頭朝北時，從 PSCN 取速度步階，PSCE 取另一軸。計算每段有沒有一段 TVN 真的達到並維持在 `Q_LOIT_SPEED_MS`；沒達到就加長距離。
- **ASR 註記**：無。

<a id="v5-15"></a>

#### V5-15 · [00:06:49–00:07:12](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=409s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 06:00–07:08 → 06:49–07:12（垂直往返在 06:49 才出現，原起點早 49 s）；適用條件——原先寫「作者沒有說明高度」不正確，作者給了振幅（上下幾公尺就夠，和水平往返同一句），沒給的是離地安全高度。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：另做垂直往返：盡快爬升再盡快下降，上下數次，頂端與底端急反向；振幅幾公尺就夠，記 log。
- **適用條件**：作者說上下幾公尺就夠（和水平往返同一句 "few meters back and forth or up and down"）；沒有談離地安全高度。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QLOITER 或 QHOVER 都用駕駛的垂直速度與加速度上限（mode_qloiter.cpp:14-15、mode_qhover.cpp:10-11），可以用油門全行程上下往返，激勵 PSCD 的位置與速度迴路。
- **不應直接移植**：大型 QuadPlane 全速下降要注意自己的下洗氣流與渦環；底部急反向要留足離地高度，作者只給了振幅（幾公尺），沒談離地安全高度；小機的「幾公尺」也不能直接套到大機。另外，874611a 的下降上限有截斷疑慮，見 V5-32。
- **4+1 轉譯（方法層次）**：可以用 QHOVER 或 QLOITER 的油門全行程上下往返激勵 PSCD；兩種模式的垂直限制都是 `Q_PILOT_SPD_UP`／`Q_PILOT_SPD_DN`／`Q_PILOT_ACCEL_Z`。大槳低轉速的升力系統快速下降時容易進入自己的下洗（渦環），底部急反向需要足夠高度餘裕；頂部急爬可能讓升力馬達飽和、壓縮姿態權限。照官方 Step 4、Step 7 的順序：先 QSTABILIZE 起飛、確認 QHOVER 穩定懸停且 hover learn 收斂，再從小油門步階開始逐步加大。874611a 的下降上限有 uint16 截斷（見 V5-32），測試前先確認實際下降上限。先用 Log 驗證：PSCD.TVD 對 VD、TPD 對 PD、QTUN.DCRt 對 CRt、QTUN.ThO、MOTB.ThrAvMx 與 PIQA.Flags bit0（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）、下降段 VIBE 與 ATT 抖動。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_PILOT_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 2.5（quadplane.cpp:39-46）。舊名 `Q_VELZ_MAX`（cm/s）在 4.5 用 centi 轉換（quadplane.cpp:822-826）。QHOVER／QLOITER 的爬升上限與油門桿映射都用它（quadplane.cpp:1394）。repo 疊層兩機 1.5。 |
  | `Q_PILOT_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 0＝沿用 `Q_PILOT_SPD_UP`（官方說明）。`get_pilot_velocity_z_max_dn_m`() 回傳 `uint16_t`（quadplane.h:152、quadplane.cpp:4302-4308），小數被截掉；油門桿下降映射也乘這個截斷值（quadplane.cpp:1394），D_set_max_speed_accel_m 收到 0 會沿用舊值（AC_PosControl.cpp:802-804）。repo Pioneer 疊層 0（⇒ 取 UP 1.5 再截成 1【原始碼推論】）；Hero 疊層沒寫。 |
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.5–5，預設 2.5（quadplane.cpp:57-64）；舊名 `Q_ACCEL_Z` ×0.01。874611a 的 QHOVER、QLOITER、`run_z_controller` 重設、`setup_target_position`（AUTO 的 VTOL 位置控制）與 VTOL 起飛都用它設 D 軸加速度上限（quadplane.cpp:1053、1108、3127-3128、3393-3394；mode_qloiter.cpp:14、112；mode_qhover.cpp:10）。repo 疊層 Pioneer 1.5、Hero 2。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)（高度控制器在空中測過之前不要用 QHOVER 起飛）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（先在 QSTABILIZE 起飛再切 QHOVER、懸停讓 hover learn 收斂；沒有全速上下往返測試）
- **驗證方式**：看 PSCD.TVD 對 VD、TPD 對 PD，以及 QTUN.DCRt 對 CRt。急爬時看 QTUN.ThO、MOTB.ThrAvMx 與 PIQA.Flags bit0 有沒有觸頂（`MOTB.ThLimit` 只在有啟用電流限制時當參考）；下降段看 VIBE 與 ATT 的抖動是否變大（下洗跡象）。
- **ASR 註記**：無。

<a id="v5-16"></a>

#### V5-16 · [00:07:08–00:07:37](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=428s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:12 起；ASR 原文是 another P controller，但前後文列了多個增益項與 FLTE／FLTD，也說要調這些 PID，判定是 PID 的誤聽，讀成 PID 是對的；IMAX 由代理補上，已標明）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：水平速度控制器是一個 PID，把目標水平速度轉成目標加速度往下傳；它的增益、誤差濾波與微分濾波都在 Full Parameter List 的 PSC 速度參數群裡。
- **適用條件**：ArduCopter；參數名是代理對應的，版本是代理推定的（Copter 4.5／4.6）。
- **影片中的 Copter 參數**：`PSC_VELXY_P`、`PSC_VELXY_I`、`PSC_VELXY_D`、`PSC_VELXY_FF`、`PSC_VELXY_IMAX`、`PSC_VELXY_FLTE`、`PSC_VELXY_FLTD`
- **對 QuadPlane 可移植**：874611a 有對應的 `Q_P_NE_VEL_P`、I、D、FF、IMAX、FLTE、FLTD，七個都存在。
- **不應直接移植**：874611a 把 VELXY 改名成 `NE_VEL`，IMAX 的單位也改了（repo 疊層註記舊值 1000 換算成 10，乘 0.01）。Copter 舊數值要換算，不能照抄。
- **4+1 轉譯（方法層次）**：參數結構完全對應：874611a 的 `Q_P_NE_VEL_*` 是 `AC_PID_2D`，把速度誤差轉成目標水平加速度（官方說明同此）。移植時注意 4.7 改名（VELXY→`NE_VEL`）、IMAX 改成 m/s/s（舊值×0.01）、FF 的官方 @Range 下限高於實際預設 0；Copter 的舊數值不能照抄。大型 4+1 的速度迴路還受前推（`Q_FWD_THR_USE`）與機翼氣動力影響。先用 Log 驗證：PIDN／PIDE（VTOL 模式且 NE 控制作用中才寫，ArduPlane/Log.cpp:40-43）的 Tar／Act 與 P、I、D、FF 各項貢獻，I 是否頂到 `Q_P_NE_VEL_IMAX`，Flags 是否 LIMIT。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（@Units 未標；輸入 m/s、輸出 m/s/s 的增益）。範圍 0.10–10，Plane 分支預設 0.7（AC_PosControl.cpp:25）。也被 AC_Loiter 當作煞車 `sqrt_controller` 的增益來源（0.5×P，AC_Loiter.cpp:356）。舊名 `Q_P_VELXY_P` ×1。repo Pioneer 疊層 0.7。 |
  | `Q_P_NE_VEL_I` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0.10–10，Plane 分支預設 0.35（AC_PosControl.cpp:26）。舊名 `Q_P_VELXY_I` ×1。repo Pioneer 疊層 0.35。 |
  | `Q_P_NE_VEL_D` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0–1，Plane 分支預設 0.17（AC_PosControl.cpp:27）。舊名 `Q_P_VELXY_D` ×1。repo Pioneer 疊層 0.17。 |
  | `Q_P_NE_VEL_FF` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；官方 @Range 0.10–10，但建構子預設 0（低於 @Range 下限，AC_PosControl.cpp:359）；官方說明句子語意不完整。舊名 `Q_P_VELXY_FF` ×1。repo Pioneer 疊層 0。 |
  | `Q_P_NE_VEL_IMAX` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0–10，Plane 分支預設 10（AC_PosControl.cpp:28）；舊名 `Q_P_VELXY_IMAX`（cm/s/s）×0.01（AC_PosControl.cpp:1896-1908；官方說明也寫 ×0.01）。repo Pioneer 疊層 10。 |
  | `Q_P_NE_VEL_FLTE` | 存在 | Hz（取自 `data/S2.json`） | Hz，範圍 0–100，預設 5；套在 P、I 的輸入（官方說明）。舊名 `Q_P_VELXY_FLTE` ×1。 |
  | `Q_P_NE_VEL_FLTD` | 存在 | Hz（取自 `data/S2.json`） | Hz，範圍 0–100，預設 5；套在 D 項。AC_PID_2D.cpp:39 的 @Units 寫成 Hzs 是筆誤；官方顯示名與 FLTE 相同（都叫 input filter），要看說明文字區分。舊名 `Q_P_VELXY_FLTD` ×1。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-p-ne-vel-p](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-p)
  - [Plane 全參數表（latest） #q-p-ne-vel-i](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-i)
  - [Plane 全參數表（latest） #q-p-ne-vel-d](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-d)
  - [Plane 全參數表（latest） #q-p-ne-vel-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-ff)
  - [Plane 全參數表（latest） #q-p-ne-vel-imax](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-imax)（官方：從 4.6 升級是 `_VELXY_IMAX`×0.01）
  - [Plane 全參數表（latest） #q-p-ne-vel-flte](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-flte)
  - [Plane 全參數表（latest） #q-p-ne-vel-fltd](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-fltd)
- **驗證方式**：VTOL 模式下水平位置控制啟用時，874611a 會把這個 PID 記成 PIDN／PIDE（ArduPlane/Log.cpp:40-43）。看 PIDN.Tar／Act 與 P、I、D、FF 各項的貢獻，以及 I 是否頂到 `Q_P_NE_VEL_IMAX`。
- **ASR 註記**：ASR 把參數群寫成 "`PSC_XY_PF`"，代理對應成 `PSC_VELXY_*`；IMAX 是代理補上的，作者沒有逐一唸出。第二輪核對：07:12 的 ASR 原文是 another P controller，依前後文（多個增益項、FLTE／FLTD、要調這些 PID）判定是 PID 的誤聽。

<a id="v5-17"></a>

#### V5-17 · [00:07:37–00:08:04](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=457s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 07:43 起；沒有微分前饋與目標濾波、反應俐落都相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：水平速度迴路沒有微分前饋（`D_FF`），也沒有目標濾波，不必去找；把這個迴路調好，機體反應會俐落、緊貼速度設定點。
- **適用條件**：Copter。
- **影片中的 Copter 參數**：`PSC_VELXY_D_FF`、`PSC_VELXY_FLTT`
- **對 QuadPlane 可移植**：和 874611a 一致：參數清單只有 Q_P_NE_VEL_{P,I,D,FF,IMAX,FLTE,FLTD}，沒有 `D_FF` 也沒有 FLTT。相對地，垂直加速度迴路 Q_P_D_ACC_ 有 `D_FF`、FLTT、NEF、NTF。
- **不應直接移植**：大機的「俐落」程度受姿態迴路頻寬限制，不能期待和小機一樣。
- **4+1 轉譯（方法層次）**：QuadPlane 與 Copter 同一套 `AC_PID_2D`：水平速度迴路沒有 `D_FF` 與目標濾波，Copter 名 `PSC_VELXY_D_FF`／`PSC_VELXY_FLTT` 在 874611a 也沒有對應。要讓速度命令平滑，874611a 的手段是運動學整形（`Q_P_JERK_NE`、`Q_LOIT_*`、`Q_WP_*`）與誤差、微分濾波（FLTE、FLTD）。大型 4+1 的「俐落」受姿態迴路與升力系統頻寬限制，不能拿小機的延遲當目標。先用 Log 驗證：PSCN.TVN 對 VN 的延遲與峰值比。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_D_FF` | **不存在** | — | （補充，非原候選）874611a 沒有這個名字（`AC_PID_2D` 沒有 `D_FF`）。Copter 的 `PSC_VELXY_D_FF` 在 QuadPlane 沒有對應。 |
  | `Q_P_NE_VEL_FLTT` | **不存在** | — | （補充，非原候選）874611a 沒有這個名字（水平速度 PID 沒有目標濾波）。Copter 的 `PSC_VELXY_FLTT` 在 QuadPlane 沒有對應。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-p-parameters](https://ardupilot.org/plane/docs/parameters.html#q-p-parameters)（Q_P_NE_VEL_ 只有 P、I、D、FF、IMAX、FLTE、FLTD；垂直加速度 Q_P_D_ACC_ 才有 FLTT、`D_FF` 等）
- **驗證方式**：param_names_A8_874611a.txt 已確認沒有這兩個參數。飛行時看 PSCN.TVN 對 VN 的延遲。
- **ASR 註記**：作者口述的是「沒有 `D_FF`、沒有目標濾波」；Copter 的參數名是代理補上的。

<a id="v5-18"></a>

#### V5-18 · [00:08:04–00:08:46](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=484s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 08:02–08:50；頂多稍有延遲、峰值相同、兩個方向都要飛都相符；ASR 的 P section E／PDN 也確認）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：判讀水平速度迴路時，在 PSCN／PSCE 比對目標速度和實際速度：實際應緊貼目標、頂多稍有延遲，而且峰值大小要和目標相同；所以南北、東西兩軸都要飛。
- **適用條件**：Copter；需要依 V5-14 的往返動作。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：874611a 的 QuadPlane 在 VTOL 馬達運轉時，以 25 Hz 記錄 PSCN／PSCE／PSCD（quadplane.cpp:1834-1837、3765），TVN／VN、TVE／VE 欄位都在，可以直接用同一個判準。
- **不應直接移植**：作者看的是小機的曲線。大機合理的延遲比較大，不能拿小機「幾乎重疊」當通過標準，要訂本機自己的延遲與峰值比門檻。
- **4+1 轉譯（方法層次）**：判準可直接用，門檻要依本機訂。874611a 的 PSCN／PSCE／PSCD 跟 QTUN 一起寫、約 25 Hz（quadplane.cpp:1834-1838），延遲解析度只有幾十毫秒；DVN 是運動學整形的輸出、TVN 是加上位置 P 修正後的速度目標，評估速度迴路要比 TVN 對 VN。官方沒有對 PSCN／PSCE 給判準，門檻屬本專案自訂。機頭朝北時北軸＝機體縱向、東軸＝機體側向，結果要對應回機體軸分開報。先用 Log 驗證：每個急反向段的 VN／TVN 峰值比與交叉相關延遲，北、東分開。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（官方對姿態用同一種「期望對實際」看法：ATT.DesRoll 對 Roll；沒有對 PSCN／PSCE 給判準）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（看 RATE、PIQR、PIQP 找隱藏振盪）
- **驗證方式**：每個急反向段計算 VN 峰值 ÷ TVN 峰值（過衝比），以及兩者的交叉相關延遲；北、東兩軸分開報。也可以看 DVN，那是運動學路徑的輸出。
- **ASR 註記**：ASR 把 PSCE／PSCN 寫成 "P section E"／"PDN"；欄位名 TVN／VN 是代理推測，已在 874611a 的 AC_AttitudeControl/LogStructure.h:187-192 確認存在。

<a id="v5-19"></a>

#### V5-19 · [00:08:46–00:09:35](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=526s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 10:07 → 09:35（原結束點把 [V5-20](#v5-20)、[V5-21](#v5-21) 也包進來）；內容（字幕 08:50 指回前幾集、09:10 起 P:D 平衡）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：水平速度迴路照前幾集用時間序列先調 P:D 比例：實際遠超過目標就降 P、可加 D；急反向時實際一直追不到目標就加 P、降 D。
- **適用條件**：作者說這和前幾集其他 PID 迴路的調法相同；小機。
- **影片中的 Copter 參數**：`PSC_VELXY_P`、`PSC_VELXY_D`
- **對 QuadPlane 可移植**：用峰值比判斷 P、D 該往哪個方向調的流程，可以用在 `Q_P_NE_VEL_P`／D。
- **不應直接移植**：作者沒有給數值。QuadPlane 風中的機翼側力或前推馬達都可能造成過衝，不一定是 P 太大；要先在無風 SITL 判定，再看有風。
- **4+1 轉譯（方法層次）**：官方 QuadPlane 文件沒有 `Q_P_NE_VEL_*` 的調法，只列 Loiter 不需要調的前提；所以動 `Q_P_NE_VEL_P`／D 之前，先逐項排除 Roll／Pitch 調參、GPS、羅盤、振動。大型 4+1 的速度迴路受風中機翼側力、前推馬達與大慣量影響，過衝不一定是 P 太大；D 會放大 GPS／EKF 速度雜訊（HIL 板的感測器是模擬的，雜訊特性和真機不同）。`Q_P_NE_VEL_P` 也是 loiter 煞車增益的來源，調了要重看煞車。先用 Log 驗證：無風 SITL 下 PIDN.P、PIDN.D 的貢獻比與 VN／TVN 峰值比，再到有風 SITL 重做。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（@Units 未標；輸入 m/s、輸出 m/s/s 的增益）。範圍 0.10–10，Plane 分支預設 0.7（AC_PosControl.cpp:25）。也被 AC_Loiter 當作煞車 `sqrt_controller` 的增益來源（0.5×P，AC_Loiter.cpp:356）。舊名 `Q_P_VELXY_P` ×1。repo Pioneer 疊層 0.7。 |
  | `Q_P_NE_VEL_D` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0–1，Plane 分支預設 0.17（AC_PosControl.cpp:27）。舊名 `Q_P_VELXY_D` ×1。repo Pioneer 疊層 0.17。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（官方只說 Roll／Pitch 調好、GPS、羅盤與振動正常時 Loiter 不太需要調；沒有 `Q_P_NE_VEL_*` 調法）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（D 先 P 後的程序只針對角速度迴路，不適用本條）
- **驗證方式**：急反向時看 PIDN.P 與 PIDN.D 的貢獻比例。改值前後比較 VN／TVN 峰值比與延遲。
- **ASR 註記**：無。

<a id="v5-20"></a>

#### V5-20 · [00:09:35–00:10:00](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=575s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 08:46–10:07 → 09:35–10:00（原起點早 49 s）；內容（P、I、D 一起放大、整體太緊就退）相符。每次乘 1.1 或 1.2 是方法的步幅，不是作者機上的增益值，不違反數字政策，移到適用條件並標作者經驗。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：P:D 比例對了（實際與目標峰值一致）之後，P、I、D 一起小幅等比例放大，直到出現振盪跡象或整體太緊，再退一點。
- **適用條件**：同 V5-19。作者的步幅是每次乘 1.1 或 1.2（作者經驗（Copter 小機），是方法的步幅，不是設定值；未經官方或本專案驗證，不可當通過判準）。
- **影片中的 Copter 參數**：`PSC_VELXY_P`、`PSC_VELXY_I`、`PSC_VELXY_D`
- **對 QuadPlane 可移植**：「固定比例、一起放大、找到振盪邊界再退一級」的掃描法可以移植。
- **不應直接移植**：在 HIL 上每一步都是一次參數寫入，要先全表備份並讀回確認（CLAUDE#4、#14），應優先在 SITL 掃。SITL 機體模型的頻寬和真機不同，SITL 找到的上限不能直接當真機上限。
- **4+1 轉譯（方法層次）**：「固定比例、一起放大、找到振盪邊界再退一級」可移植；官方對角速度迴路（Step 10）用類似但步階更大、找到邊界後退更多的程序，速度迴路沒有官方程序，掃描步階與退讓幅度屬本專案自訂。大型 4+1 的振盪頻率低、週期長，判斷是否振盪需要較長的穩定段，不能只看單次急反向。每一級在 HIL 都是一次參數寫入（全表備份、讀回、當次同意），應在 SITL 掃；SITL 機體模型的頻寬和真機不同，找到的上限只當參考。先用 Log 驗證：每一級的 PSCN.VN 過零次數或頻譜、PIDN.D 雜訊、ATT.DesPitch 抖動。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（@Units 未標；輸入 m/s、輸出 m/s/s 的增益）。範圍 0.10–10，Plane 分支預設 0.7（AC_PosControl.cpp:25）。也被 AC_Loiter 當作煞車 `sqrt_controller` 的增益來源（0.5×P，AC_Loiter.cpp:356）。舊名 `Q_P_VELXY_P` ×1。repo Pioneer 疊層 0.7。 |
  | `Q_P_NE_VEL_I` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0.10–10，Plane 分支預設 0.35（AC_PosControl.cpp:26）。舊名 `Q_P_VELXY_I` ×1。repo Pioneer 疊層 0.35。 |
  | `Q_P_NE_VEL_D` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0–1，Plane 分支預設 0.17（AC_PosControl.cpp:27）。舊名 `Q_P_VELXY_D` ×1。repo Pioneer 疊層 0.17。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（官方對角速度迴路用較大步階找振盪點、再明顯退讓；水平速度迴路沒有官方程序）
- **驗證方式**：每個增益倍率下，記錄 PSCN.VN 是否出現持續振盪（看頻譜或過零次數）、PIDN.D 的雜訊、ATT.DesPitch 的抖動。開始振盪的前一級視為上限，再退一級。
- **ASR 註記**：無。

<a id="v5-21"></a>

#### V5-21 · [00:10:00–00:10:07](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=600s) · F VTOL 水平（Loiter／航點） · 作者意見

- **證據層級**：作者明確說明、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 08:46–10:07 → 10:00–10:07（原起點早 74 s）；內容（很多情況下不必動 I）相符，ASR 把 I term 寫成 item。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：I 項在 P:D 調完之後，確有需要才調；作者說很多情況下不必動。
- **適用條件**：小型 Copter；作者沒有提到風。
- **影片中的 Copter 參數**：`PSC_VELXY_I`、`PSC_VELXY_IMAX`
- **對 QuadPlane 可移植**：先不動 I、以 P:D 為主的優先順序可以參考。
- **不應直接移植**：QuadPlane 有機翼，長時間在風中懸停會受持續側力，速度迴路的 I 與 IMAX 可能比 Copter 重要，「不必動」不一定成立。
- **4+1 轉譯（方法層次）**：先不動 I 的優先順序可以參考，但 4+1 有機翼與大側面積，風中懸停有持續的側力與阻力，水平速度迴路的 I 負責吃掉這個穩態擾動，可能比小型 Copter 重要。IMAX（m/s/s）決定 I 最多能補多少加速度，是可抵抗穩態風力的上限之一。先用 Log 驗證：有風 SITL 的 QLOITER 定點中，PIDN.I／PIDE.I 的穩態值是否接近 `Q_P_NE_VEL_IMAX`、Flags 是否 LIMIT、PSCN.TPN−PN 是否有穩態偏差。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_I` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 0.10–10，Plane 分支預設 0.35（AC_PosControl.cpp:26）。舊名 `Q_P_VELXY_I` ×1。repo Pioneer 疊層 0.35。 |
  | `Q_P_NE_VEL_IMAX` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0–10，Plane 分支預設 10（AC_PosControl.cpp:28）；舊名 `Q_P_VELXY_IMAX`（cm/s/s）×0.01（AC_PosControl.cpp:1896-1908；官方說明也寫 ×0.01）。repo Pioneer 疊層 10。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - [Plane 全參數表（latest） #q-p-ne-vel-i](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-i)（官方只定義 I：修正長期速度差）
  - [Plane 全參數表（latest） #q-p-ne-vel-imax](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-imax)
- **驗證方式**：在有風 SITL 做 QLOITER 定點，看 PIDN.I／PIDE.I 的穩態值是否接近 `Q_P_NE_VEL_IMAX`，以及 PSCN.TPN−PN 有沒有穩態偏差。
- **ASR 註記**：第二輪核對：ASR 把 I term 寫成 item，依上下文是 I 項。

<a id="v5-22"></a>

#### V5-22 · [00:10:07–00:10:16](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=607s) · F VTOL 水平（Loiter／航點） · 作者意見

- **證據層級**：作者明確說明、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 08:46–10:16 → 10:07–10:16（字幕只在 10:08 提一次 FF，原起點早 81 s）；適用條件——作者有給一句理由（這個迴路一般不需要前饋），原先寫「沒有說明理由」不正確；ASR 註記——原先「00:10:07 重複提到」不成立，07:43 講的是微分前饋（`D_FF`），是另一個參數；數字政策——刪掉「對 QuadPlane 可移植」與 4+1 轉譯裡「FF 維持 0 當起點」的說法（等於提出本專案起點值），改成只記韌體預設。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：水平速度迴路的 FF 一般不用碰，作者說這個迴路通常不需要前饋。
- **適用條件**：作者給了一句理由：這個迴路一般不需要前饋（"not a loop that typically requires"），但沒有進一步解釋；Copter。
- **影片中的 Copter 參數**：`PSC_VELXY_FF`
- **對 QuadPlane 可移植**：「FF 先不碰、以 P:D 為主」的優先順序可以參考。874611a 的 `Q_P_NE_VEL_FF` 建構子預設 0（AC_PosControl.cpp:359；韌體預設，不是建議值），repo Pioneer SITL 疊層記 0（本專案現況值）；要不要用 FF 只能在有實機 Log 後經 change_proposal 由使用者決定。
- **不應直接移植**：QuadPlane 若開了 `Q_FWD_THR_USE`，機頭方向的加速度路徑不同，FF 的效果可能也不同，未驗證。
- **4+1 轉譯（方法層次）**：874611a 建構子預設 0（AC_PosControl.cpp:359；韌體預設，不是建議值）；要不要用 FF 只能在有實機 Log 後經 change_proposal 由使用者決定。官方沒有建議值，官方 @Range 下限高於實際預設，代表文件範圍不能拿來判斷「該設多少」。4+1 若啟用 `Q_FWD_THR_USE`，機頭方向的加速度由前推產生，FF 的效果可能不同，未驗證。先用 Log 驗證：PIDN.FF 欄位對照讀回的 `Q_P_NE_VEL_FF`（讀回為 0 時應為 0）；若要研究 FF 的作用，只在 SITL 比較 VN 對 TVN 的延遲與過衝。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_VEL_FF` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；官方 @Range 0.10–10，但建構子預設 0（低於 @Range 下限，AC_PosControl.cpp:359）；官方說明句子語意不完整。舊名 `Q_P_VELXY_FF` ×1。repo Pioneer 疊層 0。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - [Plane 全參數表（latest） #q-p-ne-vel-ff](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-vel-ff)（官方只定義參數，沒有建議值；@Range 下限 0.10 高於 874611a 實際預設 0）
- **驗證方式**：PIDN.FF 欄位對照讀回的 `Q_P_NE_VEL_FF`（讀回為 0 時應為 0）。若要在 SITL 研究 FF，比較 VN 對 TVN 的延遲有沒有改善，以及有沒有引入過衝。
- **ASR 註記**：字幕裡 FF 只在 [00:10:08](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=608s) 提一次；[00:07:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=463s) 講的是微分前饋（`D_FF`，見 [V5-17](#v5-17)），是另一個參數。第一輪依轉述筆記寫的「00:10:07 重複提到」不成立。

<a id="v5-23"></a>

#### V5-23 · [00:10:07–00:10:57](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=607s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 10:10 起；純比例控制、限制水平運動學路徑的參數相符；ASR 的 PSC PSCXY_P 也確認）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：水平位置控制器在速度控制器之上，是只有一個 P 的純比例控制，速度迴路調好後就不難調；更值得弄懂的是限制水平運動學路徑的那群參數。
- **適用條件**：Copter。
- **影片中的 Copter 參數**：`PSC_POSXY_P`
- **對 QuadPlane 可移植**：對應 `Q_P_NE_POS_P`（repo Pioneer SITL 疊層 0.5）。「先速度、後位置」的順序可以移植。
- **不應直接移植**：數值不能移植。
- **4+1 轉譯（方法層次）**：結構對應：874611a 的 `Q_P_NE_POS_P` 是純比例，沒有 I、D；「先速度、後位置」可移植。大型 4+1 的位置 P 要和速度迴路頻寬保持分離，速度迴路慢時位置 P 不能跟著加。先用 Log 驗證：QLOITER 往返後 PSCN.TPN 對 PN、PSCE.TPE 對 PE，並先確認速度迴路（TVN 對 VN）已合格。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 0.5（AC_PosControl.cpp:24）；描述寫 Previously `_POSXY_P`，同索引改名、數值沿用。repo Pioneer 疊層 0.5。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-p-ne-pos-p](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-pos-p)（官方：位置誤差換成期望速度，交給速度迴路；Previously `_POSXY_P`）
- **驗證方式**：QLOITER 往返後看 PSCN.TPN 對 PN、PSCE.TPE 對 PE。
- **ASR 註記**：ASR 寫成 "PSC `PSCXY_P`"，代理對應成 `PSC_POSXY_P`。

<a id="v5-24"></a>

#### V5-24 · [00:10:57–00:11:26](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=657s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 12:49 → 11:26；內容（字幕 10:56 起三個參數影響最大、11:10 用最高速飛一次看夠不夠快）相符，作者原意補上三個參數的並列，影片中的 Copter 參數欄跟著補上另外兩個。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`LOIT_SPEED`、`LOIT_ACC_MAX`、`PSC_JERK_XY` 是影響水平運動最大的三個參數；`LOIT_SPEED` 的決定方式是用最高速飛一次，看夠不夠你的用途。
- **適用條件**：Copter Loiter。
- **影片中的 Copter 參數**：`LOIT_SPEED`、`LOIT_ACC_MAX`、`PSC_JERK_XY`（後兩個的細節見 [V5-25](#v5-25)、[V5-26](#v5-26)）
- **對 QuadPlane 可移植**：「依用途實飛一次再決定」的方法可以移植到 `Q_LOIT_SPEED_MS`。
- **不應直接移植**：QuadPlane 的高速移動由固定翼模式負責，QLOITER 的需求主要是起降點附近的定點與微調，速度需求和 Copter 不同，不必追求高速。
- **4+1 轉譯（方法層次）**：方法可移植，需求來源不同：4+1 的 QLOITER 用在起降點附近定點與微調，高速移動交給固定翼模式，所以 `Q_LOIT_SPEED_MS` 依起降作業需要與安全空域訂，不必追求高速；改它也會改放桿後的 drag 減速感。先用 Log 驗證：全桿直飛時 PSCN.DVN 飽和值、VN 是否到達、QTUN.ThO 與 ATT.Pitch 隨速度的變化、CTUN.As。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_SPEED_MS` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.20–35。函式庫預設 12.5，但 QuadPlane `defaults_table` 改成 5.0（quadplane.cpp:599）⇒ 沒寫過的 QuadPlane 實際是 5，不是條目寫的 12.5。舊名 `Q_LOIT_SPEED`（cm/s）×0.01（AC_Loiter.cpp:261-297）。同時決定 drag 減速的比例（AC_Loiter.cpp:350）。repo SITL board 疊層兩機 5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-loit-speed-ms](https://ardupilot.org/plane/docs/parameters.html#q-loit-speed-ms)
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（指向 QLoiter Mode 頁看水平速度；該頁本次未取得）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：全桿直飛，看 PSCN.DVN 飽和在多少、VN 是否達到，以及 QTUN.ThO 與 ATT.Pitch 隨速度的變化。
- **ASR 註記**：無。

<a id="v5-25"></a>

#### V5-25 · [00:11:26–00:11:41](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=686s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 10:57–12:49 → 11:26–11:41（原起點早 29 s）；字幕確認兩個定義都出自作者——02:36 說是修正位置誤差的最大加速度（[V5-06](#v5-06)），11:27 說是 loiter 加速到最高速的最大加速度；原作者原意裡「以哪一個為準要看程式碼與實測」是整理者的話，移到「不應直接移植」。本條以 874611a 原始碼與官方說明（修正加速度）為準的判定不變，各欄引用的作者時刻同步改成 02:36、11:27。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者在這裡把 `LOIT_ACC_MAX` 講成 loiter 的最大加速度，決定多快加速到最高速；這和他 02:36 說的「修正位置誤差的最大加速度」不是同一個定義。
- **適用條件**：Copter Loiter。
- **影片中的 Copter 參數**：`LOIT_ACC_MAX`
- **對 QuadPlane 可移植**：「速度上限與加速度上限要一起看，加速時間約等於 v÷a」這個一般運動學觀念可以移植。
- **不應直接移植**：兩個定義都出自作者（02:36 修正位置誤差、11:27 加速到最高速），以哪一個為準要看程式碼與實測（整理者判斷）。【和 874611a 原始碼有出入，待 SITL 驗證】874611a 裡 `Q_LOIT_ACC_MAX_M` 只用來設定位置控制器的「修正」加速度（AC_Loiter.cpp:118、141）；駕駛推桿時的加速度上限，是由 `Q_LOIT_ANG_MAX` 換算成加速度（AC_Loiter.cpp:331），再經姿態命令模型預測整形（AC_Loiter.cpp:186-198）。所以在 QLOITER，推桿加速快慢主要可能看 `Q_LOIT_ANG_MAX` 與 Q_A_ 輸入整形，而不是 `Q_LOIT_ACC_MAX_M`。作者在 00:02:36 對這個參數的定義（修正加速度）反而和原始碼一致。
- **4+1 轉譯（方法層次）**：【衝突，兩種說法不可混用】官方參數說明與 874611a 原始碼一致：`Q_LOIT_ACC_MAX_M` 只設位置控制器的修正加速度上限，適用於 874611a（與 4.7.1，同一套 AC_Loiter）。作者 00:11:27 把它講成「加速到最高速的加速度」，適用條件是作者當時的 Copter 版本（本機沒有該版原始碼，未核對），對 874611a 的 QLOITER 不成立。對 4+1 的 QLOITER，駕駛推桿時的加速快慢主要由 `Q_LOIT_ANG_MAX`（g·tan 換算）與姿態命令模型（`Q_A_INPUT_TC`、`Q_A_RATE_*_MAX`、`Q_A_ACC_*_MAX`）決定；作者 00:02:36 的定義與官方一致，以那個為準。先用 SITL 驗證：分別只改 `Q_LOIT_ACC_MAX_M`、只改 `Q_LOIT_ANG_MAX`，比較從懸停全桿起步時 PSCN.DVN 從 0 到速度上限的時間。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_ACC_MAX_M` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 1–9.81。函式庫預設 5.0、QuadPlane `defaults_table` 2.5（quadplane.cpp:596）。只進 NE_set_correction_speed_accel_m（AC_Loiter.cpp:118、141）；開機 sanity check 夾到 g·tan(`Q_A_ANGLE_MAX`)（AC_Loiter.cpp:306-307）。官方顯示名就是 Loiter maximum correction acceleration。舊名 `Q_LOIT_ACC_MAX`（cm/s/s）×0.01。repo 疊層兩機 1。 |
  | `Q_LOIT_ANG_MAX` | 存在 | deg（取自 `data/S2.json`） | deg，範圍 0–45。函式庫預設 0（＝2/3×min(`Q_A_ANGLE_MAX`, 位置控制器上限)），但 QuadPlane `defaults_table` 改成 15（quadplane.cpp:595）⇒ 沒寫過的 QuadPlane 實際是 15，不是條目寫的 0。非 0 時仍被位置控制器上限夾住（AC_Loiter.cpp:233-241）。駕駛推桿的最大加速度＝g·tan(本值)（AC_Loiter.cpp:331），放桿後的 drag 減速也和它成正比（:350）。未改名。repo 疊層 Pioneer 7、Hero 15。 |

- **官方交叉驗證**：衝突（conflict）
  - [Plane 全參數表（latest） #q-loit-acc-max-m](https://ardupilot.org/plane/docs/parameters.html#q-loit-acc-max-m)（官方：maximum correction acceleration，修正位置誤差用）
  - 874611a 原始碼 AC_Loiter.cpp:118、141（只設修正加速度）、:331（駕駛加速度上限由 `Q_LOIT_ANG_MAX` 換算）、:186-198（姿態命令模型整形）
- **驗證方式**：在 SITL 只改 `Q_LOIT_ACC_MAX_M`（例如減半），做同一組從懸停全桿起步的動作，比較 PSCN.DVN 從 0 到 `Q_LOIT_SPEED_MS` 的時間。再只改 `Q_LOIT_ANG_MAX` 重做一次。哪一個主導，以 log 為準。
- **ASR 註記**：本條 [00:11:29](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=689s) 的 ASR 作 "Litmax"；同一個名稱在 [00:11:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=662s)（[V5-24](#v5-24) 的時間窗）作 "Lloyd act max"、[00:02:35](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=155s)（[V5-06](#v5-06)）作 "Lit Max"；代理都對應成 `LOIT_ACC_MAX`（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v5-26"></a>

#### V5-26 · [00:11:41–00:12:49](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=701s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 10:57 → 11:41（原起點早 44 s）；內容（比較微妙的參數、過高太毛躁、屬於手感參數）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`PSC_JERK_XY` 決定多快達到最大加速度，影響從懸停起步，也影響接近最高速時加速度怎麼收尾；調高較俐落，過高會在推桿時突然大傾角、顯得毛躁，屬於手感參數。
- **適用條件**：Copter；作者把它放在 loiter 的水平運動參數一起講。
- **影片中的 Copter 參數**：`PSC_JERK_XY`
- **對 QuadPlane 可移植**：對應 `Q_P_JERK_NE`（874611a 單位 m/s/s/s，範圍 1–50；repo Pioneer SITL 疊層 2）。
- **不應直接移植**：874611a 的 `Q_P_JERK_NE` 主要用在位置控制器的 input_\* 整形函式（AC_PosControl.cpp:421、594、614、638、662），但 QLOITER 經 AC_Loiter 是直接 `set_pos_vel_accel_NE_m`（AC_Loiter.cpp:402），駕駛起步的加速度變化率由姿態命令模型決定。因此它對 QLOITER 手感的影響可能很小【待驗證】，對 QRTL、VTOL 降落接近、GUIDED 這類走 input_\* 的路徑才明顯。另外，在 body-frame 前饋開啟時（`Q_A_RATE_FF_ENAB`），jerk 還會被姿態角速度與角加速度上限夾住（AC_PosControl.cpp:463-478），設大可能沒有效果。
- **4+1 轉譯（方法層次）**：語意對應官方說明，但名稱要用 874611a 的 `Q_P_JERK_NE`（官方頁與 4.7.1 的 `Q_P_NE_JERK` 在 874611a 不存在）。影響範圍要先釐清：874611a 的 QLOITER 經 AC_Loiter 直接 `set_pos_vel_accel_NE_m`，駕駛起步的加速度變化率主要由姿態命令模型決定，`Q_P_JERK_NE` 主要影響走 input_\* 的路徑（QRTL、VTOL 降落接近、GUIDED）【待驗證】；而且 `Q_A_RATE_FF_ENAB`=1 時 jerk 會再被 g×角速度上限與角加速度上限夾住，大型機的角速度與角加速度上限低，設大可能無效。先用 SITL 驗證：QLOITER 起步段與 QRTL／降落接近段分別看 PSCN.DAN 斜率，是否等於 min(`Q_P_JERK_NE`, 姿態限制)。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_JERK_NE` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–50。函式庫預設 5、QuadPlane `defaults_table` 2（quadplane.cpp:602）。`Q_A_RATE_FF_ENAB`=1 時再夾到 g×min(`Q_A_RATE_R_MAX`, `Q_A_RATE_P_MAX`) 與 0.5·√(水平加速度上限×g×角加速度上限)（AC_PosControl.cpp:458-478）。⚠ 官方參數頁與 Tuning Process（commit 00305d7f49）寫的是 `Q_P_NE_JERK`（4.7.1 名），874611a 是 `Q_P_JERK_NE`，照官方名寫入會被拒。repo Pioneer 疊層 2。 |
  | `Q_A_RATE_FF_ENAB` | 存在 | 無（列舉值；`data/S1.json` 無 @Units） | 列舉值 0／1，預設 1（AC_AttitudeControl.h:32）；HIL 內嵌也是 1，repo Pioneer 疊層 1。官方 Step 11 只在測穩定迴路時暫設 0、測完設回 1。為 1 時水平 jerk 會被姿態角速度、角加速度上限夾住。 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s（取自 `data/S1.json`） | deg/s/s，範圍 0–1800。函式庫預設 1100、QuadPlane `defaults_table` 400（quadplane.cpp:604）；4.7 由 `Q_A_ACCEL_R_MAX`（cdeg/s/s）×0.01 改名。官方 Step 3 依槳徑給初值。repo 疊層 Pioneer 500、Hero 700。也進入水平 jerk 上限（AC_PosControl.cpp:464-465、477）。 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s（取自 `data/S1.json`） | deg/s/s，範圍 0–1800。函式庫預設 1100、QuadPlane `defaults_table` 400（quadplane.cpp:605）；4.7 由 `Q_A_ACCEL_P_MAX` ×0.01 改名。repo 疊層 Pioneer 500、Hero 700。也進入水平 jerk 上限。 |
  | `Q_A_RATE_R_MAX` | 存在 | deg/s（取自 `data/S1.json`） | （補充，非原候選）deg/s，範圍 0–1080；函式庫 0、QuadPlane `defaults_table` 75（quadplane.cpp:591）。g×（本值換成 rad/s）是水平 jerk（`Q_P_JERK_NE`、`Q_WP_JERK`）的上限之一（AC_PosControl.cpp:464、AC_WPNav.cpp:1020）。repo Pioneer 疊層 75。 |
  | `Q_A_RATE_P_MAX` | 存在 | deg/s（取自 `data/S1.json`） | （補充，非原候選）deg/s，範圍 0–1080；函式庫 0、QuadPlane `defaults_table` 75（quadplane.cpp:592）。同上，也是水平 jerk 上限之一。repo Pioneer 疊層 75。 |
  | `Q_P_NE_JERK` | **不存在** | — | （補充，非原候選）官方文件（latest 參數頁、Tuning Process Step 13）與 4.7.1 的名字；874611a 清單沒有，對應的是 `Q_P_JERK_NE`（同儲存索引 10，[`data/renames.md`](./data/renames.md)）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-p-ne-jerk](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-jerk)（官方名 `Q_P_NE_JERK`：水平運動學路徑產生的 jerk 上限；874611a 名稱是 `Q_P_JERK_NE`）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（列為 input shaping 參數）
- **驗證方式**：在 SITL 對 QLOITER 只改 `Q_P_JERK_NE`，比較起步段 PSCN.DAN 的斜率；若沒有差異，就證實 QLOITER 不受它主導。對 QRTL 或 VTOL 降落接近段，再看 DAN 斜率是否等於 min(`Q_P_JERK_NE`, 姿態限制)。
- **ASR 註記**：這個名稱是作者唸的，見 [00:11:41](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=701s) 起。

<a id="v5-27"></a>

#### V5-27 · [00:12:49–00:13:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=769s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 12:49 起；預設值通常可以、但值得檢查相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：運動學參數設好後 loiter 通常就飛得不錯，但還是要確認水平位置控制器沒有振盪或過衝；預設值通常可以，不過值得檢查。
- **適用條件**：小型 Copter。
- **影片中的 Copter 參數**：`PSC_POSXY_P`
- **對 QuadPlane 可移植**：「設完限制參數後，仍要回頭檢查位置 P」這個步驟可以移植。
- **不應直接移植**：「預設值通常可以」是小機的經驗，大型 QuadPlane 不能假設成立。
- **4+1 轉譯（方法層次）**：步驟可移植：設完運動學限制後，回頭檢查 `Q_P_NE_POS_P` 有沒有過衝或振盪。官方說 QLOITER 常不需要調，但那是有前提的；對大型 4+1，「預設值通常可以」不能假設。先用 Log 驗證：依 V5-28 看 PSCN／PSCE 的位置追蹤。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 0.5（AC_PosControl.cpp:24）；描述寫 Previously `_POSXY_P`，同索引改名、數值沿用。repo Pioneer 疊層 0.5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（QLOITER 常常不需要調）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（不需要調的前提：R/P 調好、GPS、羅盤、振動正常）
- **驗證方式**：依 V5-28 看 PSCN／PSCE 的位置追蹤。
- **ASR 註記**：無。

<a id="v5-28"></a>

#### V5-28 · [00:13:02–00:14:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=782s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 13:07–13:55；處置方向與「稍微」的幅度都相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：在 PSCN／PSCE 比對目標位置與實際位置：明顯過衝或振盪就稍降 `PSC_POSXY_P`；對目標位置變化幾乎沒反應就稍加，再看有沒有改善。
- **適用條件**：Copter；用 V5-14 的往返動作。
- **影片中的 Copter 參數**：`PSC_POSXY_P`
- **對 QuadPlane 可移植**：判準與調整方向可以移植到 `Q_P_NE_POS_P`。PSCN 的 TPN／PN、PSCE 的 TPE／PE 在 874611a 都存在。
- **不應直接移植**：QuadPlane 在風中的位置誤差有一部分來自機翼側力，那是速度迴路 I 的問題，不一定是位置 P；要先排除。
- **4+1 轉譯（方法層次）**：判準與方向可移植；官方只對垂直位置 P 給過類似規則，水平位置 P 沒有官方程序。4+1 在風中的位置誤差有一部分是機翼側力造成的穩態擾動，屬速度迴路 I 的問題，要先排除再動位置 P；`Q_LOIT_ACC_MAX_M` 太低也會讓位置修正看起來遲鈍。先用 Log 驗證：急反向後 PN−TPN 的最大過衝與振盪次數，以及 PIDN.I 是否飽和。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 0.5（AC_PosControl.cpp:24）；描述寫 Previously `_POSXY_P`，同索引改名、數值沿用。repo Pioneer 疊層 0.5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（官方只對垂直位置 P 給類似規則：太高油門會 jerky）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（QHOVER 起伏時把垂直位置與速度 P 減半；水平位置 P 沒有官方程序）
- **驗證方式**：計算 PN−TPN 在急反向後的最大過衝與振盪次數。改 `Q_P_NE_POS_P` 前後各飛同一組動作比較。
- **ASR 註記**：欄位名 TPE／PE、TPN／PN 是代理推測，已在 874611a 的 LogStructure 確認存在。

<a id="v5-29"></a>

#### V5-29 · [00:13:55–00:14:06](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=835s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 13:02 → 13:55（原起點早 53 s）；內容（預設值應該就很好、大改可能代表調參其他環節有問題）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：位置 P 的預設值一般就很好；如果必須大幅改動，可能代表機體和預設假設差很多，或調參的其他環節有問題。
- **適用條件**：作者的經驗法則，對象是小型 Copter。
- **影片中的 Copter 參數**：`PSC_POSXY_P`
- **對 QuadPlane 可移植**：可以做成顧問的診斷規則：要把 `Q_P_NE_POS_P` 或 `Q_P_D_POS_P` 改離預設很多時，先回頭檢查內迴圈、速度迴路、濾波與振動。
- **不應直接移植**：大型 QuadPlane 本來就可能「和預設假設差很多」，所以這條警示只能當提醒，不能當成「一定有錯」。
- **4+1 轉譯（方法層次）**：可做成顧問的診斷規則：要把 `Q_P_NE_POS_P`／`Q_P_D_POS_P` 改離預設很多時，先回頭查前提。官方 Loiter Tuning 列的前提是 Roll／Pitch 調好、GPS 無 glitch、羅盤無干擾、振動可接受；本專案再加速度迴路是否飽和、濾波設定。對大型 4+1，和預設假設差很多本來就可能，所以這條只是提醒，不是判定有錯。先用 Log 驗證：PIDN／PIDE 是否飽和、VIBE、PIQR／PIQP 追蹤品質，以及 GPS 與羅盤相關訊息。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 0.5（AC_PosControl.cpp:24）；描述寫 Previously `_POSXY_P`，同索引改名、數值沿用。repo Pioneer 疊層 0.5。 |
  | `Q_P_D_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 1.0（AC_PosControl.cpp:13）；描述寫 Previously `_POSZ_P`，同索引改名。官方 VTOL Tuning Overview 仍寫舊名 `Q_P_POSZ_P`。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（官方列出的前提：Roll／Pitch 調好、GPS 無 glitch、羅盤無干擾、振動可接受）
- **驗證方式**：出現大改需求時，回查 PIDN／PIDE 是否飽和、VIBE 是否過大，以及 PIQR／PIQP 的追蹤品質。
- **ASR 註記**：無。

<a id="v5-30"></a>

#### V5-30 · [00:14:06–00:14:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=846s) · F VTOL 水平（Loiter／航點） · 作者示範

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:06 起；原話說過衝不存在，條目寫「看不出過衝」，比原話保守，可接受；14:13 進入垂直段，ASR 註記確認）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者自己的 log 在預設水平位置 P 下追蹤良好、看不出過衝，所以他判斷 P 合適。
- **適用條件**：作者的 8 吋級機；畫面數值無法取得。
- **影片中的 Copter 參數**：`PSC_POSXY_P`
- **對 QuadPlane 可移植**：示範了判讀方式：只要過衝接近 0 而且追得上，就不必改。
- **不應直接移植**：作者機上的結論不能推到本機。
- **4+1 轉譯（方法層次）**：作者的示範只示範判讀方式（過衝接近 0 且追得上就不改），結論不能推到 4+1。本機在 SITL 用同一組動作自己取 PSCN／PSCE 判斷；HIL 上做要當次同意。先用 Log 驗證：PN−TPN 的過衝與延遲。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_NE_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 0.5（AC_PosControl.cpp:24）；描述寫 Previously `_POSXY_P`，同索引改名、數值沿用。repo Pioneer 疊層 0.5。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - （官方 QuadPlane 文件沒有對應示範；作者畫面數值無法取得）
- **驗證方式**：本機用同一組動作在 SITL 與（經同意的）HIL 各取一份 PSCN／PSCE，自己判斷。
- **ASR 註記**：第二輪字幕確認垂直位置段從 [00:14:13](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=853s) 開始，本條在那之前結束（第一輪依轉述筆記與章節 14:14 推得的結論相同）。

<a id="v5-31"></a>

#### V5-31 · [00:14:06–00:14:44](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=846s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 14:13 起；條目起點 14:06 差 7 s；前一集講過、運動學路徑相符）。數字政策另補：候選表的 Step 7 公式加上官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：垂直位置控制器在垂直速度控制器之上，調法前一集講過，本集只快速複習；重點是限制垂直速度、加速度目標的運動學參數，它們決定改變高度時的手感。
- **適用條件**：Copter；垂直速度與加速度迴路已在前一集調好。
- **影片中的 Copter 參數**：`PSC_POSZ_P`、`PSC_VELZ_P`、`PSC_ACCZ_P`
- **對 QuadPlane 可移植**：「先調垂直速度與加速度迴路，再看垂直位置與運動學」的順序可以移植。QuadPlane 對應 `Q_P_D_VEL_*`、`Q_P_D_ACC_*`、`Q_P_D_POS_P`。
- **不應直接移植**：本片沒有教垂直速度與加速度迴路怎麼調，那部分要看前一集或其他來源。
- **4+1 轉譯（方法層次）**：串級結構和官方 Altitude Tuning 一致：`Q_P_D_POS_P`（高度誤差→爬升率）→ `Q_P_D_VEL_P`（爬升率→垂直加速度，官方說通常不用調）→ `Q_P_D_ACC_*`（加速度誤差→油門）。垂直加速度迴路照官方 Tuning Process Step 7：先讓 hover learn 收斂，再依 `Q_M_THST_HOVER` 換算 `Q_P_D_ACC_P`／I；官方 Overview 頁的比例與數字是改名前尺度，與 874611a 不符，不可照抄。大槳推力響應慢，垂直加速度迴路的頻寬上限比小機低。先用 Log 驗證：PIQA 的 Tar 對 Act（下為正）、QTUN.ThH 是否收斂，再看 PSCD。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 1.0（AC_PosControl.cpp:13）；描述寫 Previously `_POSZ_P`，同索引改名。官方 VTOL Tuning Overview 仍寫舊名 `Q_P_POSZ_P`。repo Pioneer 疊層 1。 |
  | `Q_P_D_VEL_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示；範圍 1.0–10.0，Plane 分支預設 5（AC_PosControl.cpp:14）；舊名 `Q_P_VELZ_P` ×1。官方說通常不需要調。repo Pioneer 疊層 5。 |
  | `Q_P_D_ACC_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（輸出為正規化油門）；範圍 0.010–0.250，Plane 分支預設 0.03（AC_PosControl.cpp:18）；從 4.6 升級是 `_ACCZ_P`×0.1（官方說明與 AC_PosControl.cpp:1879-1891）。官方 Step 7：`Q_P_D_ACC_P`＝0.1×`Q_M_THST_HOVER`、`Q_P_D_ACC_I`＝0.2×`Q_M_THST_HOVER`〔官方文件原文：Tuning Process #step-7-test-qhover，wiki `00305d7f49`；是官方給的起點公式，不是本專案的建議值，套用前要確認目標韌體版本與機體〕；官方 Overview 頁的 1:2 與 P 0.5／I 1.0〔官方文件原文：VTOL Tuning Overview #altitude-tuning，wiki `f17043f60f`〕是改名前尺度的殘留，與 874611a 不符。預設 0.03 是〔韌體預設，不是建議值〕；repo Pioneer 疊層 0.03 是本專案現況值。 |

- **官方交叉驗證**：一致（consistent）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（串級：高度誤差→爬升率→垂直加速度→馬達輸出；該頁的 1:2 與 P 0.5／I 1.0 是改名前尺度）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（`Q_P_D_ACC_P`／I 依 `Q_M_THST_HOVER` 換算）
- **驗證方式**：先看 PIQA（垂直加速度 PID，ArduPlane/Log.cpp:35）的 Tar 對 Act，再看 PSCD。
- **ASR 註記**：`PSC_VELZ_P`／`PSC_ACCZ_P` 是代理依「前一集講垂直速度與加速度迴路」補上的名稱，本片沒有逐一唸出。

<a id="v5-32"></a>

#### V5-32 · [00:14:44–00:15:22](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=884s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 16:18 → 15:22；內容（字幕 14:53 起爬升上限一般設得比下降高、下降太快可能釀成墜機）相符，原話是一般做法（近似 Typically, you'll set），作者原意改成「一般讓…」。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`PILOT_SPEED_UP`／DN 是駕駛操控下的最大爬升／下降速度，分開設；一般讓爬升上限高於下降上限，因為下降太快可能釀成墜機。
- **適用條件**：Copter 手飛；原話是一般做法；作者沒有給數值。
- **影片中的 Copter 參數**：`PILOT_SPEED_UP`、`PILOT_SPEED_DN`
- **對 QuadPlane 可移植**：「下降上限小於爬升上限」這個安全偏好可以移植到 `Q_PILOT_SPD_UP`／`Q_PILOT_SPD_DN`。大機下降太快的下洗與渦環風險更高，理由甚至更充分。
- **不應直接移植**：874611a 的 `Q_PILOT_SPD_DN` 預設 0，代表直接沿用 `Q_PILOT_SPD_UP`（quadplane.cpp:48-55、4299-4308），所以預設是上下一樣快。另外【874611a 原始碼疑點，待 SITL 驗證】：`get_pilot_velocity_z_max_dn_m`() 的回傳型別是 `uint16_t`，但參數是 m/s 浮點，小數會被截掉（例如 1.5 變 1，小於 1 變 0；變 0 時 D_set_max_speed_accel_m 會忽略、沿用舊值）。repo 的 Pioneer SITL 疊層是 UP 1.5、DN 0，實際下降上限可能只剩 1 m/s。
- **4+1 轉譯（方法層次）**：「下降上限小於爬升上限」的安全偏好可以移植；大槳低轉速升力系統下降太快更容易進入自己的下洗。但 874611a 有原始碼疑點要先處理：`get_pilot_velocity_z_max_dn_m`() 回傳 `uint16_t`，小數被截掉；油門桿下降映射也乘這個截斷值，D_set_max_speed_accel_m 收到 0 會沿用舊值。依程式碼推論，`Q_PILOT_SPD_DN`（或 DN 為 0 時的 UP）設成小於 1 的值時，QHOVER／QLOITER 可能完全無法用油門桿下降；設成帶小數的值時，實際只取整數部分【原始碼閱讀推論，待 SITL 驗證】。確認前，下降上限只用整數的 m/s 值，並在 SITL 量實際上限。先用 Log 驗證：QHOVER／QLOITER 油門全下時 PSCD.TVD 的最大值與 QTUN.DCRt。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_PILOT_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 2.5（quadplane.cpp:39-46）。舊名 `Q_VELZ_MAX`（cm/s）在 4.5 用 centi 轉換（quadplane.cpp:822-826）。QHOVER／QLOITER 的爬升上限與油門桿映射都用它（quadplane.cpp:1394）。repo 疊層兩機 1.5。 |
  | `Q_PILOT_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 0＝沿用 `Q_PILOT_SPD_UP`（官方說明）。`get_pilot_velocity_z_max_dn_m`() 回傳 `uint16_t`（quadplane.h:152、quadplane.cpp:4302-4308），小數被截掉；油門桿下降映射也乘這個截斷值（quadplane.cpp:1394），D_set_max_speed_accel_m 收到 0 會沿用舊值（AC_PosControl.cpp:802-804）。repo Pioneer 疊層 0（⇒ 取 UP 1.5 再截成 1【原始碼推論】）；Hero 疊層沒寫。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-pilot-spd-up](https://ardupilot.org/plane/docs/parameters.html#q-pilot-spd-up)
  - [Plane 全參數表（latest） #q-pilot-spd-dn](https://ardupilot.org/plane/docs/parameters.html#q-pilot-spd-dn)（官方：設 0 就用 `Q_PILOT_SPD_UP`；沒有建議下降小於爬升）
  - 874611a 原始碼 quadplane.h:152、quadplane.cpp:4302-4308（`uint16_t` 回傳）、:1394（油門桿映射）、AC_PosControl.cpp:802-804（收到 0 沿用舊值）
- **驗證方式**：在 SITL 的 QLOITER／QHOVER 做油門全行程下降，看 PSCD.DVD／TVD 的最大值（下為正），是 `Q_PILOT_SPD_DN`（或 UP）原值，還是截成整數。再分別設 1.5 與 0.8 驗證截斷；爬升段看 TVD 最小值是否等於 −`Q_PILOT_SPD_UP`。
- **ASR 註記**：作者唸的名稱，見 [00:14:49](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=889s) 起。

<a id="v5-33"></a>

#### V5-33 · [00:15:22–00:15:39](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=922s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 14:44–16:18 → 15:22–15:39（原起點早 38 s）；內容（速度增加的最大斜率）相符。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：`PILOT_ACCEL_Z` 是駕駛操控下的最大垂直加速度，也就是速度–時間圖上速度增加的最大斜率。
- **適用條件**：Copter 手飛；作者沒有給單位與數值（「Copter 4.5／4.6、cm/s/s」是代理推定）。
- **影片中的 Copter 參數**：`PILOT_ACCEL_Z`
- **對 QuadPlane 可移植**：對應 `Q_PILOT_ACCEL_Z`（874611a 單位 m/s/s，預設 2.5；repo SITL 疊層 Pioneer 1.5、Hero 2）。QLOITER、QHOVER、QSTABILIZE 都用它設定 D 軸的加速度上限（mode_qloiter.cpp:14、mode_qhover.cpp:10、quadplane.cpp:1053／1108）。
- **不應直接移植**：874611a 從 2024 年起改成 m/s/s（quadplane.cpp:822-826 的 centi 轉換），Copter 舊的 cm 值不能直接抄。
- **4+1 轉譯（方法層次）**：語意一致。874611a 用到它的範圍比 Copter 廣：除了 QHOVER／QLOITER，`run_z_controller` 重設、`setup_target_position`（AUTO 的 VTOL 位置控制）與 VTOL 起飛也都用 `Q_PILOT_ACCEL_Z` 設 D 軸加速度上限，改它也會改 AUTO 起降的垂直剖面與 HARVEST／ARC 的起降計時假設。單位已是 m/s/s，Copter 的 cm 值不可抄。大槳升力系統油門響應慢，加速度上限過高時推力會跟不上。先用 Log 驗證：油門急推時 PSCD.DAD 的平台、QTUN.ThO 是否頂到上限；VTOL 起飛段同樣看 DAD。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.5–5，預設 2.5（quadplane.cpp:57-64）；舊名 `Q_ACCEL_Z` ×0.01。874611a 的 QHOVER、QLOITER、`run_z_controller` 重設、`setup_target_position`（AUTO 的 VTOL 位置控制）與 VTOL 起飛都用它設 D 軸加速度上限（quadplane.cpp:1053、1108、3127-3128、3393-3394；mode_qloiter.cpp:14、112；mode_qhover.cpp:10）。repo 疊層 Pioneer 1.5、Hero 2。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-pilot-accel-z](https://ardupilot.org/plane/docs/parameters.html#q-pilot-accel-z)（官方：駕駛控制高度時用的垂直加速度，m/s/s）
- **驗證方式**：油門從中立急推到底，看 PSCD.DAD 的平台值是否等於 `Q_PILOT_ACCEL_Z`，同時看 QTUN.ThO 有沒有頂到上限。
- **ASR 註記**：作者唸的名稱。

<a id="v5-34"></a>

#### V5-34 · [00:15:39–00:16:18](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=939s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：起點 14:44 → 15:39（原起點早 55 s）；內容（彈起、猛掉、讓駕駛緊張）相符；ASR 註記裡的口誤時刻 21:27 → 21:43。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`PSC_JERK_Z` 決定多快達到最大垂直加速度；調高較俐落，過高會一給爬升就彈起、一給下降就猛掉，要在靈敏與不讓駕駛緊張之間取平衡。
- **適用條件**：Copter。
- **影片中的 Copter 參數**：`PSC_JERK_Z`
- **對 QuadPlane 可移植**：對應 `Q_P_JERK_D`（874611a 單位 m/s/s/s，範圍 1–50；repo Pioneer SITL 疊層 5）。在 QLOITER／QHOVER 的爬升率整形中確實會用到（AC_PosControl.cpp:930-1053）。
- **不應直接移植**：874611a 會依垂直加速度 PID 的濾波器把 jerk 夾低：上限是 min(g, 加速度上限) × 2π × `Q_P_D_ACC_FLTT`（或 FLTE）÷ 5（AC_PosControl.cpp:812-819）。濾波頻率設得低時，加大 `Q_P_D_ACC` 對應的 jerk 也沒效果。大機的油門反應慢，「彈起來」可能還會伴隨推力飽和。
- **4+1 轉譯（方法層次）**：語意與官方一致，名稱用 874611a 的 `Q_P_JERK_D`。874611a 會依 `Q_P_D_ACC_FLTT`／FLTE 把 jerk 夾低，濾波頻率低時加大 jerk 沒有效果。大型 4+1 的升力馬達推力建立慢，jerk 太高時「彈起來」會伴隨推力飽和；急降時升力馬達接近怠速會降低姿態權限。先用 Log 驗證：油門急推、急收時 PSCD.DAD 的斜率是否等於 min(`Q_P_JERK_D`, 濾波器上限)，並看 QTUN.ThO 的最低值、MOTB.ThrAvMx 與 PIQA.Flags bit0（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_JERK_D` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–50，預設 5（AC_PosControl.h:30）。D_set_max_speed_accel_m 會依 `Q_P_D_ACC_FLTT`／FLTE 夾低（AC_PosControl.cpp:812-819）。⚠ 官方文件名 `Q_P_D_JERK`（4.7.1），874611a 是 `Q_P_JERK_D`。repo Pioneer 疊層 5。 |
  | `Q_P_D_ACC_FLTT` | 存在 | Hz（取自 `data/S2.json`） | Hz，官方 @Range 1–50，但建構子預設 0（＝關；低於 @Range，AC_PosControl.cpp:361）；>0 時夾住 `Q_P_JERK_D`。舊名 `Q_P_ACCZ_FLTT` ×1。repo Pioneer 疊層 0。 |
  | `Q_P_D_ACC_FLTE` | 存在 | Hz（取自 `data/S2.json`） | Hz，範圍 1–100，Plane 分支預設 10（AC_PosControl.cpp:22）；也夾住 `Q_P_JERK_D`（AC_PosControl.cpp:817-818）。舊名 `Q_P_ACCZ_FLTE` ×1。repo Pioneer 疊層 10。 |
  | `Q_P_D_JERK` | **不存在** | — | （補充，非原候選）官方文件（latest 參數頁、Tuning Process Step 13）與 4.7.1 的名字；874611a 清單沒有，對應的是 `Q_P_JERK_D`（同儲存索引 11，[`data/renames.md`](./data/renames.md)）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-p-d-jerk](https://ardupilot.org/plane/docs/parameters.html#q-p-d-jerk)（官方名 `Q_P_D_JERK`：垂直運動學路徑的 jerk 上限；874611a 名稱是 `Q_P_JERK_D`）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：油門急推時看 PSCD.DAD 的斜率，是否等於 min(`Q_P_JERK_D`, 濾波器上限)，並同時記下 `Q_P_D_ACC_FLTT`／FLTE 的值。急降時看 QTUN.ThO 是否瞬間掉到很低（升力馬達接近怠速會讓姿態權限下降）。
- **ASR 註記**：作者唸的名稱。[00:21:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1303s) 作者口誤說成「達到最大垂直速度」，以這裡（[00:15:39](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=939s)）「達到最大垂直加速度」的說法為準（先前記為 00:21:27，第二輪對字幕更正）。

<a id="v5-35"></a>

#### V5-35 · [00:16:18–00:17:11](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=978s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 16:18–17:10；ASR 的 PSC PSC_P 也確認）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：垂直位置控制器通常用預設即可，但要在 PSCD 比對目標與實際下向位置；只有一個 P（`PSC_POSZ_P`），明顯過衝或振盪就稍降，非常遲鈍、目標遠遠領先實際就試著加大。
- **適用條件**：Copter；用 V5-15 的垂直往返動作。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：判準與調整方向可以移植到 `Q_P_D_POS_P`（repo Pioneer SITL 疊層 1）。PSCD 的 TPD／PD 在 874611a 都存在。
- **不應直接移植**：QuadPlane 在 Q 模式有前進速度時，機翼升力會改變油門需求，高度誤差未必來自 P，要分開看懸停與移動中的情況。
- **4+1 轉譯（方法層次）**：方向和官方一致；但官方 Step 7 的處置幅度比作者的「稍微」大，而且速度 P 一起動。4+1 在 Q 模式有前進速度時機翼升力會改變油門需求，高度誤差未必來自 P，要分開評估懸停與移動中。先用 Log 驗證：頂端與底端反向後 PD−TPD 的過衝、目標領先實際的延遲、QTUN.DAlt 對 Alt；同時確認 PIQA 已合格。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 1.0（AC_PosControl.cpp:13）；描述寫 Previously `_POSZ_P`，同索引改名。官方 VTOL Tuning Overview 仍寫舊名 `Q_P_POSZ_P`。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（官方：`Q_P_POSZ_P`〔874611a 為 `Q_P_D_POS_P`〕越高越積極守高度，太高油門 jerky）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（QHOVER 起伏時 `Q_P_D_POS_P`、`Q_P_D_VEL_P` 都減 50%）
- **驗證方式**：計算 PD−TPD 在頂端與底端反向後的過衝，以及目標領先實際的延遲；也要對照 QTUN.DAlt 對 Alt。
- **ASR 註記**：ASR 寫成 "PSC `PSC_P`"，代理對應成 `PSC_POSZ_P`；欄位 TPD／PD 是代理推測，已在 874611a 確認。

<a id="v5-36"></a>

#### V5-36 · [00:17:11–00:17:25](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1031s) · E VTOL 垂直 · 作者示範

- **證據層級**：作者明確說明
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 17:10 起；過衝接近 0、典型 8 吋機相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者的 log 顯示預設垂直位置 P 下追蹤良好、過衝接近 0，所以他判斷預設值適合典型 8 吋機；大很多或小很多的機體可能要不同的值。
- **適用條件**：作者的 8 吋級機；畫面數值無法取得。
- **影片中的 Copter 參數**：`PSC_POSZ_P`
- **對 QuadPlane 可移植**：作者自己承認大小差異會影響這個預設值的適用性。
- **不應直接移植**：Pioneer 與 Hero 正是作者說的「大很多」的機體，不能假設預設值適用。
- **4+1 轉譯（方法層次）**：作者自己承認大小差異會影響預設值合不合適，Pioneer／Hero 屬於他說的大很多的機體，預設值不能假設適用。本機在 SITL 跑 V5-15 的動作，用 PSCD 自己判斷；HIL 上做同樣動作要當次同意。先用 Log 驗證：PD−TPD 的過衝與延遲。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_POS_P` | 存在 | 無（@Units 未標；`data/S2.json`） | 無單位標示（物理上 1/s【推論】）；範圍 0.50–4.00，Plane 分支預設 1.0（AC_PosControl.cpp:13）；描述寫 Previously `_POSZ_P`，同索引改名。官方 VTOL Tuning Overview 仍寫舊名 `Q_P_POSZ_P`。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - （官方 QuadPlane 文件沒有對應示範；作者畫面數值無法取得）
- **驗證方式**：本機在 SITL 跑 V5-15 的動作，用 PSCD 自己判斷；HIL 上做同樣動作要當次同意。
- **ASR 註記**：無。

<a id="v5-37"></a>

#### V5-37 · [00:17:25–00:18:04](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1045s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 17:29 起；在其他控制器之上、沒有 PID 相符；ASR 的 wpn nav_ 也確認）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：航點導航控制器在前面所有控制器之上，決定自主航行的行為；參數都以 WPNAV_ 開頭，這裡同樣沒有 PID，只有決定航點之間怎麼飛的參數。
- **適用條件**：Copter 的 Auto 模式。
- **影片中的 Copter 參數**：`WPNAV_SPEED`、`WPNAV_ACCEL`、`WPNAV_RADIUS`
- **對 QuadPlane 可移植**：874611a 的 AC_WPNav 以 Q_WP_ 前綴存在（quadplane.cpp:66-68），同樣沒有 PID。
- **不應直接移植**：QuadPlane 的 AUTO 固定翼航段不用 AC_WPNav。874611a 只有 QuadPlane::`waypoint_controller` 會呼叫 `update_wpnav`（quadplane.cpp:3258-3275），而且只在 AUTO 處於 VTOL 狀態、目前導航指令不是起飛、降落或盤旋類時才執行（`control_auto`，quadplane.cpp:3329-3358）。不過 `Q_WP_SPD`、`Q_WP_ACC` 也被 `run_xy_controller` 拿來當 QRTL、VTOL 降落接近、VTOL 起飛等的水平速度與加速度上限（quadplane.cpp:2204-2213）；`Q_WP_SPD_UP` 是 VTOL 起飛爬升率（quadplane.cpp:3233-3249），`Q_WP_SPD_DN` 是降落下降率插值的上端（quadplane.cpp:1282-1285）。所以 `Q_WP_*` 影響的主要是起降與 QRTL，不是一般的航點任務。
- **4+1 轉譯（方法層次）**：對 4+1，`Q_WP_*` 的作用範圍和 Copter 很不同：AC_WPNav 只在 AUTO 的 VTOL 狀態、導航指令不是起降或盤旋類時由 `waypoint_controller` 使用；但 `Q_WP_SPD`／`Q_WP_ACC` 也是 QRTL、VTOL 降落接近、VTOL 起飛水平控制（`run_xy_controller`）的速度與加速度上限，`Q_WP_SPD_UP` 是 VTOL 起飛爬升率，`Q_WP_SPD_DN` 是降落下降率的上端。所以 `Q_WP_*` 主要影響起降與 QRTL，也直接影響 HARVEST／ARC 的起降相位計時。先用 Log 驗證：用 MODE 與 QTUN.Trn 切出 VTOL 段，看 PSCN／PSCE 的 DVN／DVE 飽和值、起飛段 PSCD.DVD。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_SPD` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–20。函式庫預設 10、QuadPlane `defaults_table` 5（quadplane.cpp:600）。QuadPlane 拿它當 `run_xy_controller` 的水平速度上限（quadplane.cpp:2211）與多處參考速度。舊名 `Q_WP_SPEED`（cm/s）×0.01（AC_WPNav.cpp:116-163）。repo 疊層 Pioneer 5、Hero 3。 |
  | `Q_WP_ACC` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5.00。函式庫預設 2.5、QuadPlane `defaults_table` 1（quadplane.cpp:601）。`run_xy_controller` 的加速度上限，呼叫端傳入的 `accel_limit` 會以 MAX 放大（quadplane.cpp:2204-2213）。舊名 `Q_WP_ACCEL` ×0.01。repo Pioneer 疊層 1。 |
  | `Q_WP_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 2.5（AC_WPNav.cpp:12、67-74）。VTOL 起飛的爬升率命令（`takeoff_controller`，quadplane.cpp:3233-3249；`set_climb_rate_ms`→`input_vel_accel_D_m` 不夾速度上限，quadplane.cpp:1092-1095、AC_PosControl.cpp:941-957），也用於 QRTL 爬升與 assist（[`data/S2.json`](./data/S2.json) 註記）。舊名 `Q_WP_SPEED_UP` ×0.01。repo 疊層兩機 1.5。 |
  | `Q_WP_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 1.5（AC_WPNav.cpp:13、76-83）。VTOL 降落在 `Q_LAND_FINAL_ALT`+6 m 以上用它，往下線性內插到 `Q_LAND_FINAL_SPD`（quadplane.cpp:1282-1285）。舊名 `Q_WP_SPEED_DN` ×0.01。repo 疊層 Pioneer 1.5、Hero 1.2。 |
  | `Q_WP_RADIUS_M` | 存在 | m（取自 `data/S2.json`） | m，範圍 0.05–10，預設 2（AC_WPNav.cpp:10、58-65）。VTOL 模式下 Plane::`get_wp_radius`() 回傳它（commands_logic.cpp:1196-1203），但只在任務 param2＝0 且沒有 pass-by 時才進入到達判定，且被轉彎角縮放、被 L1 距離夾住（commands_logic.cpp:673-679、AP_L1_Control.cpp:124-145）。舊名 `Q_WP_RADIUS`（cm）×0.01。repo Pioneer 疊層 2。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（官方把 Auto 航點表現放在調參最後一步）
  - [Plane 全參數表（latest） #q-wp-parameters](https://ardupilot.org/plane/docs/parameters.html#q-wp-parameters)（`Q_WP_*` 沒有 PID）
  - （`Q_WP_*` 在 QuadPlane 的實際作用範圍官方沒寫，依 874611a 原始碼）
- **驗證方式**：用 MODE 與 QTUN.Trn 切出 VTOL 段。在 PSCN／PSCE 看 DVN／DVE 飽和值是否等於 `Q_WP_SPD`；起飛爬升段看 PSCD.DVD 是否約等於 −`Q_WP_SPD_UP`。
- **ASR 註記**：ASR 寫成 "wpn nav_"，代理對應成 WPNAV_。

<a id="v5-38"></a>

#### V5-38 · [00:18:19–00:18:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1099s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 18:04–19:52 → 18:19–18:43（18:02–18:18 是引言，原起點早約 15 s，結束點原本包進 [V5-39](#v5-39)、[V5-40](#v5-40)）；內容（航點很密時特別重要）相符。18:02 的引言另有一個本節沒有收錄的主題，列在節末。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_JERK` 決定多快達到最大加速度、從靜止起步多快；航點很密時特別重要，因為每段都要先加速再減速。
- **適用條件**：Copter Auto，密集航點。
- **影片中的 Copter 參數**：`WPNAV_JERK`
- **對 QuadPlane 可移植**：對應 `Q_WP_JERK`（874611a 單位 m/s/s/s，範圍 1–20，預設 1；repo Pioneer SITL 疊層 1）。
- **不應直接移植**：本專案 QuadPlane 任務的 VTOL 段通常只有起飛與降落，很少連續密集的 VTOL 航點，這條的重要性比 Copter 低。
- **4+1 轉譯（方法層次）**：語意一致。874611a 的實際 s-curve jerk 是 `Q_WP_JERK` 與 g×角速度上限的較小者，snap 還受 `Q_A_INPUT_TC` 與角加速度上限限制（AC_WPNav.cpp:1017-1032）；大型機的角速度與角加速度上限低，會進一步壓低。本專案 QuadPlane 任務的 VTOL 段多是起降，很少連續密集的 VTOL 航點，這條的重要性比 Copter 低。先用 Log 驗證：AUTO 的 VTOL 航點段（QTUN.Trn 顯示 VTOL）兩點之間 PSCN.DAN 的斜率。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_JERK` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–20，預設 1（AC_WPNav.cpp:31-37）；未改名。實際 s-curve jerk＝min(本值, g×min(`Q_A_RATE_R_MAX`, `Q_A_RATE_P_MAX`))（AC_WPNav.cpp:1017-1025）。官方說明文字單位寫成 m/s/s，@Units 是 m/s/s/s。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-wp-jerk](https://ardupilot.org/plane/docs/parameters.html#q-wp-jerk)（官方：任務中使用的水平 jerk；說明文字單位寫成 m/s/s，@Units 為 m/s/s/s）
- **驗證方式**：若任務有 VTOL 航點段（AUTO 且 QTUN.Trn 顯示 VTOL），看兩點之間 PSCN.DAN 的斜率是否不超過 `Q_WP_JERK`。
- **ASR 註記**：代理依發音對應。

<a id="v5-39"></a>

#### V5-39 · [00:18:43–00:19:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1123s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 18:04–19:52 → 18:43–19:14（原起點早 39 s）；內容（最大水平加速度、接近巡航速度時加速度收尾）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_ACCEL` 是自主航行的最大水平加速度；航點間距短到中等時，它大幅影響多久到達巡航速度與航點間耗時；jerk 則決定接近 `WPNAV_SPEED` 時加速度怎麼收尾。
- **適用條件**：Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_ACCEL`、`WPNAV_SPEED`、`WPNAV_JERK`
- **對 QuadPlane 可移植**：對應 `Q_WP_ACC`（m/s/s，範圍 0.5–5；repo Pioneer SITL 疊層 1）與 `Q_WP_SPD`（m/s；疊層 Pioneer 5、Hero 3）。874611a 的 `run_xy_controller` 也把 `Q_WP_ACC` 當成 QRTL 與 VTOL 降落接近的水平加速度上限（quadplane.cpp:2206-2213）。
- **不應直接移植**：QuadPlane 降落接近（`QPOS_APPROACH` 等）還有 `Q_TRANS_DECEL` 等自己的邏輯，`Q_WP_ACC` 不是唯一的限制。
- **4+1 轉譯（方法層次）**：語意一致，對 4+1 的影響面更廣：874611a 的 `run_xy_controller` 把 `Q_WP_ACC` 當 QRTL、VTOL 降落接近、VTOL 起飛水平控制的加速度上限（呼叫端可傳更大的 `accel_limit` 以 MAX 覆蓋），降落接近另有 `Q_TRANS_DECEL` 的停止距離與接近邏輯。改 `Q_WP_ACC` 會改起降段的時間剖面，規劃端的計時假設要同步更新。大型機的可用加速度受傾角與升力餘裕限制。先用 Log 驗證：QRTL 或 VTOL 降落定位段 PSCN.DAN 的平台，以及 PIQx.Flags bit0、RATE.xOut 是否接近 ±1、MOTB.ThrAvMx（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_ACC` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5.00。函式庫預設 2.5、QuadPlane `defaults_table` 1（quadplane.cpp:601）。`run_xy_controller` 的加速度上限，呼叫端傳入的 `accel_limit` 會以 MAX 放大（quadplane.cpp:2204-2213）。舊名 `Q_WP_ACCEL` ×0.01。repo Pioneer 疊層 1。 |
  | `Q_WP_SPD` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–20。函式庫預設 10、QuadPlane `defaults_table` 5（quadplane.cpp:600）。QuadPlane 拿它當 `run_xy_controller` 的水平速度上限（quadplane.cpp:2211）與多處參考速度。舊名 `Q_WP_SPEED`（cm/s）×0.01（AC_WPNav.cpp:116-163）。repo 疊層 Pioneer 5、Hero 3。 |
  | `Q_WP_JERK` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–20，預設 1（AC_WPNav.cpp:31-37）；未改名。實際 s-curve jerk＝min(本值, g×min(`Q_A_RATE_R_MAX`, `Q_A_RATE_P_MAX`))（AC_WPNav.cpp:1017-1025）。官方說明文字單位寫成 m/s/s，@Units 是 m/s/s/s。repo Pioneer 疊層 1。 |
  | `Q_TRANS_DECEL` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.2–5，預設 2（quadplane.cpp:297-304）。官方：固定翼→多旋翼轉換時計算停止距離用的減速度；874611a 也用在 POSITION1 停止速度與接近加速度（quadplane.cpp:2580、2613、2680、2745 等）。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：一致（consistent）
  - [Plane 全參數表（latest） #q-wp-acc](https://ardupilot.org/plane/docs/parameters.html#q-wp-acc)（官方：任務中使用的水平加速度）
  - [Plane 全參數表（latest） #q-wp-spd](https://ardupilot.org/plane/docs/parameters.html#q-wp-spd)
  - [Plane 全參數表（latest） #q-trans-decel](https://ardupilot.org/plane/docs/parameters.html#q-trans-decel)（官方：固定翼轉多旋翼時計算停止距離的減速度）
- **驗證方式**：QRTL 或 VTOL 降落的定位段，看 PSCN.DAN 的平台是否約等於 `Q_WP_ACC`。
- **ASR 註記**：代理依發音對應。

<a id="v5-40"></a>

#### V5-40 · [00:19:14–00:19:59](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1154s) · F VTOL 水平（Loiter／航點） · 作者講述的一般原理

- **證據層級**：一般控制原理、作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 18:04–19:52 → 19:14–19:59（原起點早 70 s）；內容（航點很遠時看速度、很近時看 jerk 與加速度）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：航點很遠時，航行時間主要由 `WPNAV_SPEED` 決定；航點近到可能達不到巡航速度時，jerk 與加速度才是關鍵。
- **適用條件**：一般運動學原理，作者用在 Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_SPEED`、`WPNAV_ACCEL`、`WPNAV_JERK`
- **對 QuadPlane 可移植**：可以移植到本專案的時間估算：HARVEST／ARC 相位計時裡若有 VTOL 水平移動段（例如降落接近的最後幾十公尺），短距離時要用 jerk 與加速度受限的剖面，不能只用距離 ÷ 速度。這是本專案的工程建議。
- **不應直接移植**：沒有不能移植的部分；但 QuadPlane 固定翼航段的時間由 TECS／空速決定，不適用這條。
- **4+1 轉譯（方法層次）**：一般運動學原理，可直接用在本專案的時間估算：VTOL 水平移動段（降落接近的最後一段、QRTL 定位）距離短時，要用加速度與 jerk 受限的剖面估時間，不能只用距離÷速度（本專案工程建議）。4+1 的固定翼航段時間由 TECS／空速決定，不適用。先用 SITL 驗證：量 VTOL 定位段從開始移動到停止的實際耗時，對照受限剖面的預測。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_SPD` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–20。函式庫預設 10、QuadPlane `defaults_table` 5（quadplane.cpp:600）。QuadPlane 拿它當 `run_xy_controller` 的水平速度上限（quadplane.cpp:2211）與多處參考速度。舊名 `Q_WP_SPEED`（cm/s）×0.01（AC_WPNav.cpp:116-163）。repo 疊層 Pioneer 5、Hero 3。 |
  | `Q_WP_ACC` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5.00。函式庫預設 2.5、QuadPlane `defaults_table` 1（quadplane.cpp:601）。`run_xy_controller` 的加速度上限，呼叫端傳入的 `accel_limit` 會以 MAX 放大（quadplane.cpp:2204-2213）。舊名 `Q_WP_ACCEL` ×0.01。repo Pioneer 疊層 1。 |
  | `Q_WP_JERK` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–20，預設 1（AC_WPNav.cpp:31-37）；未改名。實際 s-curve jerk＝min(本值, g×min(`Q_A_RATE_R_MAX`, `Q_A_RATE_P_MAX`))（AC_WPNav.cpp:1017-1025）。官方說明文字單位寫成 m/s/s，@Units 是 m/s/s/s。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - （一般運動學原理；官方 QuadPlane 文件沒有討論）
- **驗證方式**：在 SITL 量 VTOL 定位段的實際耗時（從 PSCN／PSCE 開始移動到停止），對照「梯形加上 jerk」的運動學預測。
- **ASR 註記**：ASR 作 "WP Nav Excel"（[00:19:19](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1159s)），代理依發音對應成 `WPNAV_ACCEL`；同欄的 `WPNAV_SPEED`、`WPNAV_JERK` 也是代理依發音與上下文對應的，名字本身是推定（2026-10-26 第二輪已對原始 ASR 字幕核對）。

<a id="v5-41"></a>

#### V5-41 · [00:19:52–00:20:20](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1192s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 21:03 → 20:20（原結束點包進 [V5-42](#v5-42)）；內容（字幕 19:59 起，到多近才算到達）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_RADIUS` 是離航點多近就算到達、轉往下一個航點；設太大，機體還沒很接近航點就轉走了。
- **適用條件**：Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_RADIUS`
- **對 QuadPlane 可移植**：對應 `Q_WP_RADIUS_M`（874611a 單位 m，範圍 0.05–10；repo Pioneer SITL 疊層 2）。
- **不應直接移植**：Plane::`get_wp_radius`() 只在 VTOL 模式用 `Q_WP_RADIUS_M`，固定翼用 `WP_RADIUS`（commands_logic.cpp:1196-1203）。本專案任務匯出另有 param2 接受半徑的規則（決定紀錄 §8.13，針對 NAV 間距），它和 `Q_WP_RADIUS_M` 在 VTOL 航點的優先關係還沒核對，不可混為一談。
- **4+1 轉譯（方法層次）**：語意一致，但 874611a 的 VTOL 航點到達判定比 Copter 複雜（原始碼明確）：AUTO 的 `NAV_WAYPOINT` 在 VTOL 狀態下仍走 Plane::`verify_nav_wp`：任務 param2（接受半徑，整數公尺、上限 255）大於 0 就直接用它；param2 為 0 且沒有 pass-by 時才用 L1 的 `turn_distance`(`Q_WP_RADIUS_M`)，而且依轉彎角縮小（直線航段趨近 0）並被 L1 距離夾住；越過終點線也算到達。這回答了條目 `not_portable` 的待查問題：本專案匯出的任務只要 param2 大於 0，VTOL 航點就不看 `Q_WP_RADIUS_M`；param2 帶小數會被截成整數，小於 1 會變 0 而退回 `Q_WP_RADIUS_M`【截斷依原始碼，實際行為待 SITL 驗證】。固定翼航段用 `WP_RADIUS`。先用 Log 驗證：MSG 的 Reached／Passed waypoint 訊息（含距離）與當下位置到航點的距離。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_RADIUS_M` | 存在 | m（取自 `data/S2.json`） | m，範圍 0.05–10，預設 2（AC_WPNav.cpp:10、58-65）。VTOL 模式下 Plane::`get_wp_radius`() 回傳它（commands_logic.cpp:1196-1203），但只在任務 param2＝0 且沒有 pass-by 時才進入到達判定，且被轉彎角縮放、被 L1 距離夾住（commands_logic.cpp:673-679、AP_L1_Control.cpp:124-145）。舊名 `Q_WP_RADIUS`（cm）×0.01。repo Pioneer 疊層 2。 |
  | `WP_RADIUS` | 存在 | m（874611a 原始碼 ArduPlane/Parameters.cpp:238-245，`data/S1.json`／`data/S2.json` 未收錄） | 固定翼航點半徑，範圍 1–32767；VTOL 模式下 `get_wp_radius`() 改用 `Q_WP_RADIUS_M`，不用它（commands_logic.cpp:1196-1203）。repo 兩機 board 疊層 100。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-wp-radius-m](https://ardupilot.org/plane/docs/parameters.html#q-wp-radius-m)（官方：越過這個距離就算到達）
  - [Plane 全參數表（latest） #wp-radius](https://ardupilot.org/plane/docs/parameters.html#wp-radius)（固定翼：另有終點線判定、依轉彎角提早轉）
  - 874611a 原始碼 commands_logic.cpp:233-234、636-695（`NAV_WAYPOINT` 在 VTOL 也走 `verify_nav_wp`）、AP_Mission.cpp:1092-1100（param2 存成整數）、AP_L1_Control.cpp:124-145
- **驗證方式**：VTOL 航點段，看 MSG 或 CMD 的「到達航點」時刻，當下 PSCN／PSCE 的位置到航點的距離是否約等於 `Q_WP_RADIUS_M`（或 param2）。
- **ASR 註記**：代理依發音對應。

<a id="v5-42"></a>

#### V5-42 · [00:20:20–00:21:05](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1220s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 19:52–21:03 → 20:20–21:05（原起點早 28 s）；內容（最大向心轉角加速度，ASR 拼成 centropedal；急彎減速過彎）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_ACCEL_C` 是轉角的最大向心加速度，同時決定轉彎半徑與過彎速度：急彎時機體會減速守住上限；調高能更快通過急彎，調低則過彎很慢，或要用大半徑才能維持速度。
- **適用條件**：Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_ACCEL_C`
- **對 QuadPlane 可移植**：對應 `Q_WP_ACC_CNR`（874611a 單位 m/s/s，範圍 0–5；設 0 時用 2 倍的 `Q_WP_ACC`，AC_WPNav.cpp:103-110；repo Pioneer SITL 疊層 0）。過彎速度 v ≈ √(`a_c`·R) 的關係可以移植。
- **不應直接移植**：QuadPlane 只有 AUTO 的 VTOL 航點段會用到，固定翼轉彎由 L1 與傾角限制決定。
- **4+1 轉譯（方法層次）**：語意一致，v≈√(a·R) 的關係可移植。但 874611a 的 ArduPlane 從不呼叫 AC_WPNav 的 `set_wp_destination_next`，s-curve 不會預載下一段做轉角融合，每個 VTOL 航點可能都減速到接近停止；`Q_WP_ACC_CNR` 對 QuadPlane 的實際影響可能很小【原始碼閱讀推論，待 SITL 驗證】。固定翼轉彎由 L1 與傾角限制決定。先用 SITL 驗證：VTOL 航點轉角時由 PSCN／PSCE 的 DVN、DVE、DAN、DAE 算向心加速度，並看轉角處 DVN／DVE 是否先降到接近 0。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_ACC_CNR` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0–5，預設 0＝用 2×`Q_WP_ACC`（官方說明、AC_WPNav.cpp:103-110）。舊名 `Q_WP_ACCEL_C` ×0.01。ArduPlane 不呼叫 `set_wp_destination_next`，轉角融合可能沒有啟用（見 V5-42）。repo Pioneer 疊層 0。 |
  | `Q_WP_ACC` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5.00。函式庫預設 2.5、QuadPlane `defaults_table` 1（quadplane.cpp:601）。`run_xy_controller` 的加速度上限，呼叫端傳入的 `accel_limit` 會以 MAX 放大（quadplane.cpp:2204-2213）。舊名 `Q_WP_ACCEL` ×0.01。repo Pioneer 疊層 1。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-wp-acc-cnr](https://ardupilot.org/plane/docs/parameters.html#q-wp-acc-cnr)（官方：任務中的最大轉角加速度，0＝2 倍加速度值）
  - 874611a 原始碼 quadplane.cpp:3266（只呼叫 `set_wp_destination_NED_m`）、AC_WPNav.cpp:457-478、968（`fast_waypoint` 只在 `set_wp_destination_next`／spline 的 next 設定；ArduPlane 全目錄都沒有呼叫）
- **驗證方式**：VTOL 航點轉角時，從 PSCN／PSCE 的 DVN、DVE、DAN、DAE 算出向心加速度，看它是否不超過有效的 `Q_WP_ACC_CNR`（若為 0 就是 2×`Q_WP_ACC`）。
- **ASR 註記**：ASR 寫成 "WP Nav XLC"，代理對應成 `WPNAV_ACCEL_C`。

<a id="v5-43"></a>

#### V5-43 · [00:21:03–00:21:27](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1263s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 21:05 起；只有對你應用的理想值相符）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：航點導航參數沒有通用理想值，只有對你應用的理想值，要靠增減試飛、看自主航行表現來定。
- **適用條件**：作者沒有說明。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「依任務需求定 `Q_WP_*`，用實飛表現驗證」的態度可以移植。
- **不應直接移植**：本專案任務的時間計畫（HARVEST）會用到這些值，改值會改變計畫時間，不能只憑手感調；要同步更新規劃端的假設。
- **4+1 轉譯（方法層次）**：態度可移植：`Q_WP_*` 依任務需求訂、用 SITL 實飛表現驗證。本專案的特殊點是 HARVEST／ARC 的起降相位計時會用到 `Q_WP_SPD_UP`、`Q_WP_SPD_DN`、`Q_WP_SPD`、`Q_WP_ACC` 等值，改值會改計畫時間，規劃端假設要同步更新；HIL 寫入照 CLAUDE#4、#14 逐次同意。先用 SITL 驗證：改值前後跑同一份任務，比較 VTOL 段耗時與 PSCN／PSCE 追蹤。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（只說最後調 Auto 航點表現，沒有談理想值）
- **驗證方式**：改值前後，在 SITL 跑同一份任務，比較 VTOL 段耗時與 PSCN／PSCE 的追蹤。
- **ASR 註記**：無。

<a id="v5-44"></a>

#### V5-44 · [00:21:27–00:21:55](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1287s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：結束點 22:48 → 21:55（原結束點包進 [V5-45](#v5-45)、[V5-46](#v5-46)）；內容（字幕 21:26 起共用與分組的說明）相符，21:43 確有把 jerk 說成「最大垂直速度」的口誤，條目已註明，口誤時刻同步標上。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：自主航行的垂直運動學參數，有些和垂直位置控制器共用，有些分航點導航與駕駛操控兩組；`PSC_JERK_Z` 是共用的，駕駛操控那邊設好就好。
- **適用條件**：Copter。
- **影片中的 Copter 參數**：`PSC_JERK_Z`
- **對 QuadPlane 可移植**：874611a 的 `Q_P_JERK_D` 屬於位置控制器，是共用的參數。
- **不應直接移植**：作者在這裡（00:21:43）口誤說成「達到最大垂直速度」，以 V5-34（00:15:39）的說法為準。
- **4+1 轉譯（方法層次）**：`Q_P_JERK_D` 屬位置控制器，所有 D 軸運動學整形共用（手動 Q 模式與 AUTO 的 VTOL 起降都用），和作者說法一致。874611a 另有一個更大的共用：VTOL 起飛、AUTO 的 VTOL 位置控制與 `run_z_controller` 重設時，D 軸速度與加速度上限用的是 `Q_PILOT_*` 而不是 `Q_WP_*`（見 V5-45），所以「駕駛那組設好」在 QuadPlane 影響的範圍比 Copter 還大。作者這段把 jerk 說成「達到最大垂直速度」是口誤，以 V5-34 為準。先用 Log 驗證：VTOL 起飛與降落段的 PSCD.DAD 斜率。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_JERK_D` | 存在 | m/s/s/s（取自 `data/S2.json`） | m/s/s/s，範圍 1–50，預設 5（AC_PosControl.h:30）。D_set_max_speed_accel_m 會依 `Q_P_D_ACC_FLTT`／FLTE 夾低（AC_PosControl.cpp:812-819）。⚠ 官方文件名 `Q_P_D_JERK`（4.7.1），874611a 是 `Q_P_JERK_D`。repo Pioneer 疊層 5。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-p-d-jerk](https://ardupilot.org/plane/docs/parameters.html#q-p-d-jerk)（官方名；874611a 是 `Q_P_JERK_D`，屬位置控制器、共用）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)
- **驗證方式**：同 V5-34；在 VTOL 起飛與降落段也看 PSCD.DAD 的斜率。
- **ASR 註記**：作者在 [00:21:43](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1303s) 把 jerk 說成「達到最大垂直速度」是口誤，以 [V5-34](#v5-34)（[00:15:39](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=939s)）為準。

<a id="v5-45"></a>

#### V5-45 · [00:21:55–00:22:09](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1315s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 21:27–22:48 → 21:55–22:09（原起點早 28 s）；內容（和駕駛操控相同、或依用途增減）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_ACCEL_Z` 是自主航行的最大垂直加速度，可以設成和駕駛操控相同，或依用途增減。
- **適用條件**：Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_ACCEL_Z`
- **對 QuadPlane 可移植**：對應 `Q_WP_ACC_Z`（874611a 單位 m/s/s，範圍 0.5–5，預設 1；repo SITL 疊層兩機都記 1.5）。
- **不應直接移植**：874611a 的 VTOL 起飛與降落段是否用 `Q_WP_ACC_Z` 當垂直加速度上限，本次沒有核對完整，待查。
- **4+1 轉譯（方法層次）**：官方說明是函式庫通用的「任務中使用的垂直加速度」，但 874611a 的 QuadPlane 實際用法以原始碼為準：VTOL 起飛、`setup_target_position`（AUTO 的 VTOL 位置控制每圈呼叫）與 `run_z_controller` 重設，都把 D 軸加速度上限設成 `Q_PILOT_ACCEL_Z`；`Q_WP_ACC_Z` 只出現在 AC_WPNav 的 `wp_and_spline_init_m`（QuadPlane 只在初始化時呼叫一次）與 s-curve 路徑計算。依此推論，4+1 的 VTOL 起降垂直加速度上限主要是 `Q_PILOT_ACCEL_Z`，`Q_WP_ACC_Z` 只影響 AUTO 的 VTOL 航點段路徑形狀【原始碼閱讀推論，待 SITL 驗證】；這回答了條目 `not_portable` 的待查問題。先用 SITL 驗證：VTOL 起飛段 PSCD.DAD 的平台，只改 `Q_WP_ACC_Z`、只改 `Q_PILOT_ACCEL_Z` 各飛一次。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_ACC_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5，預設 1（AC_WPNav.cpp:14、94-101）；舊名 `Q_WP_ACCEL_Z` ×0.01。874611a 的 QuadPlane 裡只進 AC_WPNav 的 `wp_and_spline_init_m`（AC_WPNav.cpp:234-235；QuadPlane 只在初始化呼叫一次，quadplane.cpp:856）與 s-curve 路徑計算（AC_WPNav.cpp:435、467）。repo 疊層兩機 1.5。 |
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.5–5，預設 2.5（quadplane.cpp:57-64）；舊名 `Q_ACCEL_Z` ×0.01。874611a 的 QHOVER、QLOITER、`run_z_controller` 重設、`setup_target_position`（AUTO 的 VTOL 位置控制）與 VTOL 起飛都用它設 D 軸加速度上限（quadplane.cpp:1053、1108、3127-3128、3393-3394；mode_qloiter.cpp:14、112；mode_qhover.cpp:10）。repo 疊層 Pioneer 1.5、Hero 2。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-wp-acc-z](https://ardupilot.org/plane/docs/parameters.html#q-wp-acc-z)（官方：任務中使用的垂直加速度；這是函式庫通用說明，沒有針對 QuadPlane）
  - 874611a 原始碼 quadplane.cpp:1053、3127-3128、3393-3394（D 軸上限設成 `Q_PILOT_ACCEL_Z`）、:856 與 AC_WPNav.cpp:234-235、435、467（`Q_WP_ACC_Z` 的使用處）
- **驗證方式**：VTOL 起飛段看 PSCD.DAD 的平台值，判斷它限在 `Q_WP_ACC_Z` 還是 `Q_PILOT_ACCEL_Z`。
- **ASR 註記**：代理依發音對應。

<a id="v5-46"></a>

#### V5-46 · [00:22:09–00:22:45](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1329s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正：時間戳 21:27–22:48 → 22:09–22:45（原起點早 42 s）；內容（是駕駛操控那組的精確對應、留時間讓駕駛接手）相符。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：`WPNAV_SPEED_UP`／DN 是 `PILOT_SPEED_UP`／DN 的自主航行版；作者同樣會讓爬升上限高於下降上限，因為下降太快可能墜機，而且自主航行出錯時要留時間讓駕駛接手。
- **適用條件**：Copter Auto。
- **影片中的 Copter 參數**：`WPNAV_SPEED_UP`、`WPNAV_SPEED_DN`
- **對 QuadPlane 可移植**：安全理由可以直接移植。對應 `Q_WP_SPD_UP`（VTOL 起飛爬升率，quadplane.cpp:3233）與 `Q_WP_SPD_DN`（降落下降率插值的上端，quadplane.cpp:1282-1285）。
- **不應直接移植**：repo 的 SITL 疊層記載 Pioneer 是 UP 1.5／DN 1.5，Hero 是 1.5／1.2；Pioneer 目前上下相等。要不要改，牽涉 HARVEST／ARC 的起降計時與板上參數（HIL 寫入要同意並全表備份），不可自行改。
- **4+1 轉譯（方法層次）**：安全理由（下降上限低於爬升、留時間給駕駛接手）可以直接移植；大槳低轉速升力系統的下洗風險更支持這點。874611a 的對應：VTOL 起飛的爬升率命令是 `Q_WP_SPD_UP`（命令本身不受 `Q_PILOT_SPD_UP` 夾住，加速度上限是 `Q_PILOT_ACCEL_Z`）；VTOL 降落在 `Q_LAND_FINAL_ALT` 上方一段距離以上用 `Q_WP_SPD_DN`，往下線性內插到 `Q_LAND_FINAL_SPD`。Pioneer 疊層目前上下相等；要不要改牽涉 HARVEST／ARC 起降計時與板上參數，由使用者決定，HIL 寫入要同意並全表備份。先用 Log 驗證：VTOL 降落時 PSCD.DVD 隨高度的剖面、起飛時 PSCD.DVD 的平台。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 2.5（AC_WPNav.cpp:12、67-74）。VTOL 起飛的爬升率命令（`takeoff_controller`，quadplane.cpp:3233-3249；`set_climb_rate_ms`→`input_vel_accel_D_m` 不夾速度上限，quadplane.cpp:1092-1095、AC_PosControl.cpp:941-957），也用於 QRTL 爬升與 assist（[`data/S2.json`](./data/S2.json) 註記）。舊名 `Q_WP_SPEED_UP` ×0.01。repo 疊層兩機 1.5。 |
  | `Q_WP_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 1.5（AC_WPNav.cpp:13、76-83）。VTOL 降落在 `Q_LAND_FINAL_ALT`+6 m 以上用它，往下線性內插到 `Q_LAND_FINAL_SPD`（quadplane.cpp:1282-1285）。舊名 `Q_WP_SPEED_DN` ×0.01。repo 疊層 Pioneer 1.5、Hero 1.2。 |
  | `Q_LAND_FINAL_SPD` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.3–2，預設 0.5（quadplane.cpp:116-123）；舊名 `Q_LAND_SPEED`（cm/s）×0.01（4.5 改名）；HIL 內嵌預設檔仍寫舊名，被靜默略過（[`data/S1.md`](./data/S1.md) §0 第 5 點）。repo 疊層兩機 0.5。 |
  | `Q_LAND_FINAL_ALT` | 存在 | m（874611a 原始碼 ArduPlane/quadplane.cpp:125-132，`data/S1.json`／`data/S2.json` 未收錄） | （補充，非原候選）m，範圍 0.5–50，預設 6（quadplane.cpp:125-132）；決定降落最後階段改用 `Q_LAND_FINAL_SPD` 的高度，也是 `Q_WP_SPD_DN` 內插區間的下端。repo 疊層 Pioneer 6、Hero 10。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #q-wp-spd-up](https://ardupilot.org/plane/docs/parameters.html#q-wp-spd-up)
  - [Plane 全參數表（latest） #q-wp-spd-dn](https://ardupilot.org/plane/docs/parameters.html#q-wp-spd-dn)
  - [Plane 全參數表（latest） #q-land-final-spd](https://ardupilot.org/plane/docs/parameters.html#q-land-final-spd)（官方只定義，沒有建議爬升高於下降）
- **驗證方式**：VTOL 降落時，從 PSCD.DVD 看高於 `Q_LAND_FINAL_ALT`+6 m 時的下降率是否等於 `Q_WP_SPD_DN`，以及接近地面時是否插值到 `Q_LAND_FINAL_SPD`。
- **ASR 註記**：代理依發音對應。

<a id="v5-47"></a>

#### V5-47 · [00:22:48–00:23:14](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1368s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 22:45 起；設成和對應參數相同、沒有自主任務可測的理由相符）。措辭另修：原作者原意開頭的「作者的建議值策略」容易和知識庫禁止的「本專案建議值」混淆，改成作者的設定策略（新的作者原意不再用這個詞）；沒有數字問題。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：很多情況下，可以把自主航點參數設成和駕駛操控的對應參數相同：調參通常在駕駛操控下做，不一定有自主任務可以驗證；兩邊相同，自主航行的行為就和手動一致。
- **適用條件**：Copter，在手動調參時無法另外驗證自主任務的情境。
- **影片中的 Copter 參數**：`WPNAV_ACCEL_Z`、`PILOT_ACCEL_Z`、`WPNAV_SPEED_UP`、`PILOT_SPEED_UP`、`WPNAV_SPEED_DN`、`PILOT_SPEED_DN`
- **對 QuadPlane 可移植**：「自主與手動的運動學限制一致，降低意外」的原則可以參考：例如 `Q_WP_ACC_Z` 對 `Q_PILOT_ACCEL_Z`、`Q_WP_SPD_UP` 對 `Q_PILOT_SPD_UP`。
- **不應直接移植**：本專案有 SITL 可以直接驗證自主任務，不受「沒有自主任務可驗證」的限制。HARVEST／ARC 的起降時間也依賴 `Q_WP_SPD_UP` 等值，不能為了一致就改，要先問使用者。
- **4+1 轉譯（方法層次）**：「自主與手動的運動學限制一致」可以參考，但 874611a 的 QuadPlane 已經部分把兩者綁在一起：VTOL 起飛與 AUTO 的 VTOL 位置控制本來就用 `Q_PILOT_SPD_*` 與 `Q_PILOT_ACCEL_Z` 設 D 軸限制，只有爬升率命令（`Q_WP_SPD_UP`）、降落下降率（`Q_WP_SPD_DN`）、水平速度與加速度（`Q_WP_SPD`、`Q_WP_ACC`）走 `Q_WP_*`。所以真正需要對齊的是這幾對，而不是 `Q_WP_ACC_Z` 對 `Q_PILOT_ACCEL_Z`。本專案有 SITL 可直接驗證自主任務，不受作者「沒有自主任務可驗證」的限制；改值會改 HARVEST／ARC 計時，要先問使用者。先用 SITL 驗證：同一段起降，比較手動 QLOITER 的 PSCD 剖面與 AUTO VTOL 段的剖面。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_ACC_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.50–5，預設 1（AC_WPNav.cpp:14、94-101）；舊名 `Q_WP_ACCEL_Z` ×0.01。874611a 的 QuadPlane 裡只進 AC_WPNav 的 `wp_and_spline_init_m`（AC_WPNav.cpp:234-235；QuadPlane 只在初始化呼叫一次，quadplane.cpp:856）與 s-curve 路徑計算（AC_WPNav.cpp:435、467）。repo 疊層兩機 1.5。 |
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s（取自 `data/S2.json`） | m/s/s，範圍 0.5–5，預設 2.5（quadplane.cpp:57-64）；舊名 `Q_ACCEL_Z` ×0.01。874611a 的 QHOVER、QLOITER、`run_z_controller` 重設、`setup_target_position`（AUTO 的 VTOL 位置控制）與 VTOL 起飛都用它設 D 軸加速度上限（quadplane.cpp:1053、1108、3127-3128、3393-3394；mode_qloiter.cpp:14、112；mode_qhover.cpp:10）。repo 疊層 Pioneer 1.5、Hero 2。 |
  | `Q_WP_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 2.5（AC_WPNav.cpp:12、67-74）。VTOL 起飛的爬升率命令（`takeoff_controller`，quadplane.cpp:3233-3249；`set_climb_rate_ms`→`input_vel_accel_D_m` 不夾速度上限，quadplane.cpp:1092-1095、AC_PosControl.cpp:941-957），也用於 QRTL 爬升與 assist（[`data/S2.json`](./data/S2.json) 註記）。舊名 `Q_WP_SPEED_UP` ×0.01。repo 疊層兩機 1.5。 |
  | `Q_PILOT_SPD_UP` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 2.5（quadplane.cpp:39-46）。舊名 `Q_VELZ_MAX`（cm/s）在 4.5 用 centi 轉換（quadplane.cpp:822-826）。QHOVER／QLOITER 的爬升上限與油門桿映射都用它（quadplane.cpp:1394）。repo 疊層兩機 1.5。 |
  | `Q_WP_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.10–10，預設 1.5（AC_WPNav.cpp:13、76-83）。VTOL 降落在 `Q_LAND_FINAL_ALT`+6 m 以上用它，往下線性內插到 `Q_LAND_FINAL_SPD`（quadplane.cpp:1282-1285）。舊名 `Q_WP_SPEED_DN` ×0.01。repo 疊層 Pioneer 1.5、Hero 1.2。 |
  | `Q_PILOT_SPD_DN` | 存在 | m/s（取自 `data/S2.json`） | m/s，範圍 0.5–5，預設 0＝沿用 `Q_PILOT_SPD_UP`（官方說明）。`get_pilot_velocity_z_max_dn_m`() 回傳 `uint16_t`（quadplane.h:152、quadplane.cpp:4302-4308），小數被截掉；油門桿下降映射也乘這個截斷值（quadplane.cpp:1394），D_set_max_speed_accel_m 收到 0 會沿用舊值（AC_PosControl.cpp:802-804）。repo Pioneer 疊層 0（⇒ 取 UP 1.5 再截成 1【原始碼推論】）；Hero 疊層沒寫。 |

- **官方交叉驗證**：官方未涵蓋（not_covered）
  - （官方 QuadPlane 文件沒有「自主參數設成和駕駛相同」的建議）
- **驗證方式**：在 SITL 跑同一段起降，比較手動 QLOITER 的 PSCD 剖面與 AUTO VTOL 段的剖面。
- **ASR 註記**：無。

<a id="v5-48"></a>

#### V5-48 · [00:23:14–00:24:31](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1394s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 23:20 起；條目起點 23:14 差 6 s；安全又靈敏、惡劣天候相符；之後是課程與 Patreon 宣傳）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：照本系列做完，業餘等級的 ArduCopter 在手動、Stabilize／Loiter 這類輔助模式與自主航行下都應該安全又靈敏；大型、專業用途、惡劣天候下要求精準的機體，還有本系列沒講的工具與參數。
- **適用條件**：業餘等級的小型 ArduCopter。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：可以當成本系列的完成標準與範圍聲明。
- **不應直接移植**：本專案屬於作者說的「大型、專業用途」，又是 QuadPlane（多了轉換、固定翼、前推），本系列的完成標準不足以代表本機調好了。大機的額外內容在付費課程，無法取得。
- **4+1 轉譯（方法層次）**：本片的完成標準對 4+1 不夠。官方 QuadPlane Tuning Process 還有本片沒有的步驟：電池電壓範圍與推力 expo（Step 1）、馬達設定（Step 2）、依槳徑設濾波與角加速度初值（Step 3）、hover learn 與垂直加速度 PI（Step 7）、yaw bias（Step 8）、陷波（Step 9）、評估是否足以做轉換飛行（Step 11）；轉換、固定翼與前推也都不在本片。本專案的完成標準要另訂：SITL 往返動作的 PSCN／PSCE／PSCD 門檻、MOTB 飽和比例、有風情境，HIL 逐次同意。大機專屬的付費課程內容無法取得。先用 Log 驗證：上述各步驟各自的 Log 判準。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)（Step 1–13：本片沒有涵蓋電池與 expo、馬達、依槳徑的濾波初值、hover learn、yaw bias、陷波、轉換前評估等 QuadPlane 步驟）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（評估是否足以做轉換飛行）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（yaw bias 會讓轉換中失去航向控制）
- **驗證方式**：本專案的完成標準要另外訂：SITL 往返動作的 PSCN／PSCE／PSCD 門檻、MOTB 飽和比例、有風情況，以及 HIL（逐次同意）。
- **ASR 註記**：無。

#### 第二輪核對指出的未收錄主題

- [00:18:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1082s)：作者說航點導航的水平運動學參數和駕駛操控那組（loiter／水平位置控制器）是同一類參數，只是換了名字給自主航行用；可推得 `WPNAV_JERK`／`WPNAV_ACCEL`／`WPNAV_SPEED` 對應 `PSC_JERK_XY`／`LOIT_ACC_MAX`／`LOIT_SPEED`（這個對應是核對者的推論）。目前只有 [V5-46](#v5-46)、[V5-47](#v5-47) 處理垂直那組的對應，水平這組沒有條目；核對者建議併進 [V5-38](#v5-38) 或 [V5-47](#v5-47)，本輪沒有另立條目。

<a id="video-6"></a>

## 8. 影片 6｜Tuning course for Multicopters（課程宣傳）

- 標題：Ardupilot tuning course for Multicopters (ArduCopter)
- URL：<https://www.youtube.com/watch?v=nIgLfvyRhKk>　頻道：Chris Rosser　發布：2025-06-17　長度：9:58（598 s）
- 字幕：英文 ASR（自動字幕），沒有人工字幕；擷取 2026-10-26
- 條目 16 條；官方對照：一致 3、部分 11、衝突 1、未涵蓋 1
- 第二輪字幕核對（2026-10-26）：在內建瀏覽器頁內攔截播放器自己載入的英文 ASR 字幕（kind=asr、v=nIgLfvyRhKk，275 個事件，最後一個在 09:53（593.67 s），接近片長 9:58），0–600 s 分 8 個 75 s 時間窗全部讀完，對 16 條逐條比對原始 ASR（不是對轉述筆記）：通過 8、已修正 8、剔除 0；沒有找到漏收的主題。字幕只在頁內讀，沒有存檔，核完已刪除頁內變數並關閉分頁。修正包括 3 處時間戳（[V6-06](#v6-06) 起點 02:07→02:23、[V6-10](#v6-10) 終點 04:07→03:38、[V6-11](#v6-11) 起點 03:15→03:36）、[V6-04](#v6-04) 的章名（這一章是首次試飛本身，不只是首飛前檢查）、[V6-05](#v6-05)／[V6-14](#v6-14) 的時序判讀（陀螺濾波排在首次試飛之後）、[V6-11](#v6-11) 與 [V6-14](#v6-14) 的「作者沒說順序」改正、[V6-15](#v6-15)／[V6-16](#v6-16) 可移植欄說過頭的措辭，以及數字政策（[V6-05](#v6-05)、[V6-07](#v6-07)、[V6-09](#v6-09)、[V6-10](#v6-10)、[V6-11](#v6-11)、[V6-12](#v6-12) 的官方公式與比例補上官方原文標示）。全片 ASR 把 ArduPilot 聽成 "RG Pilot"、ArduCopter 聽成 "RGopter"、PID 聽成 "pit"，和第一輪轉述時的更正一致；各條 ASR 註記不再重複這三個誤聽。

### 影片摘要

Chris Rosser（AOS RC）付費 ArduCopter 多旋翼調參課程的宣傳與課綱介紹。依章節列出：歡迎與總覽（含大型機調參安全、PDF 速查）、硬體設定、初始設定、首次試飛（含飛前檢查與 logging 設定）、陀螺濾波（低通、harmonic notch 與幾種驅動方式）、rate PID（含 FF、derivative FF、PID 內濾波）、angle、AltHold（油門控制器與垂直速度／位置控制器）、Loiter、自主航點導航，最後介紹範例課、測驗、討論區、定價與適合對象。片中沒有參數值、沒有步驟細節，也沒有 Log 判讀示範；對 4+1 QuadPlane 有用的只有「由內而外的章節架構」這一層，而這個架構的細節順序和官方 QuadPlane Tuning Process 不同（見 V6-14）。05:52 起的測驗、討論區、定價與結尾報名屬課程推銷，沒有建條目。

2026-10-26 第二輪對原始 ASR 字幕另確認了幾件事：(1) 全片沒有任何作者設定的 PID、濾波或限制數值，16 條的「影片中的 Copter 參數：（無）」正確；本節的數字問題只在官方公式或比例缺標示（V6-05、07、09、10、11、12），已補，沒有作者數值，也沒有「本專案建議值」。(2) 首次試飛那一章就是 maiden test flight 本身（飛前檢查加上真的飛一趟），作者只說要把 logging 設定正確，沒說 log 位元或速率；調參各章排在這次試飛之後（02:10，[V6-04](#v6-04)）。(3) 陀螺濾波調參排在首次試飛之後，不是首飛前（[V6-05](#v6-05)）；因此和官方「notch 要有懸停 log 才設」方向接近。[V6-14](#v6-14) 的官方衝突仍然成立，但只在 angle 單獨成一步、QHOVER 垂直設定排在 rate 細調之前、命令整形排最後這幾點。(4) notch 驅動方式只舉了 RPM 資料、ArduPilot FFT 引擎、依油門、靜態四種，用 "including" 帶出，是舉例、不是完整清單；原字幕沒有提 ESC telemetry（02:23–02:37，[V6-06](#v6-06)）。(5) 作者有逐章口述順序（每章用「上一層調好再進下一層」銜接，02:10–04:25，[V6-14](#v6-14)），也說了 AltHold 章內的順序（油門控制器的基本 PID → FF／D_FF／PID 濾波 → 垂直速度 → 垂直位置，[V6-11](#v6-11)）；但沒有給各步的驗收標準。(6) FF、derivative feed forward、PID filters 是作者口說的術語，不是參數名；`D_FF`、`Q_A_RAT_*`、`Q_P_D_ACC_*` 都是我們做的對應（[V6-08](#v6-08)、[V6-11](#v6-11)）。(7) 初始設定章沒有列具體周邊（GPS、羅盤、遙控）或校正項目，也沒說「地面站軟體」，只說要下載哪些軟體（[V6-03](#v6-03)）。(8) "RG Pilot Web Tools" 是 ArduPilot Web Tools 的 ASR 誤聽，作者沒提 filter review、PID review 等子工具（[V6-15](#v6-15)）；Loiter 章的試飛技巧只提到名稱，內容不在本片（[V6-12](#v6-12)）。(9) 原句核對過：濾波是 "foundation of a great tune"、rate PID 沒調好就 "isn't going to fly properly"，轉述用語正確（[V6-05](#v6-05)、[V6-07](#v6-07)）。機型（4+1）與實機韌體版本（4.6.3／4.7.1／874611a）仍待使用者確認，和本片字幕無關。

### 未能取得／付費課程內容（照實寫，不補寫）

- 影片畫面（投影片、範例課畫面、Mission Planner／Web Tools 畫面）沒有取得，畫面上的內容無法得知。
- 逐字字幕依著作權規則沒有存檔。第一輪只對照前一代理的繁中轉述筆記（筆記已不保留）。2026-10-26 第二輪改在內建瀏覽器頁內攔截播放器自己載入的原始 ASR 字幕（275 個事件，最後一個在 09:53，涵蓋整支影片），對 V6 全部 16 條逐條核對；字幕只在頁內讀，核完已刪除頁內變數並關閉分頁，仍然沒有存檔。
- 只有自動產生的英文字幕軌，沒有人工字幕；ASR 把 ArduPilot、ArduCopter、PID 聽錯（見節首），第二輪確認轉述時的更正正確。
- 付費課程的實際內容（安全章細節、各章步驟與數值、範例 log、測驗題目、討論區）不在本片，無法取得。
- 說明欄連結的 Patreon PDF 調參指南、Thinkific 課程頁、AOS RC 網站與免費 YouTube 入門系列都沒有讀。
- 官方 Tuning Process 頁連到的子頁（common-imu-notch-filtering、quicktune、qautotune-mode 等）與頁面圖片本次沒有讀，條目中凡涉及這些子頁內容的地方都沒有引用。
- 宣傳性質：整支是 AOS RC 付費 ArduCopter 課程的宣傳與課綱介紹，沒有參數值、步驟細節或 Log 判讀示範；05:52 起的測驗、討論區、定價與報名段沒有建條目。

### 條目

數字標示（2026-10-26 起，本節一體適用）：本片沒有任何作者設定的 PID、濾波或限制數值（第二輪對原始 ASR 確認），所以 16 條的「影片中的 Copter 參數」都是（無）。候選參數表與各欄寫的 874611a「預設」「範圍」「單位」「倍率」都是韌體預設或原始碼事實（附檔名:行號；本節沒有逐條標〔韌體預設〕，一律照此讀），不是建議值。官方文件寫的數值、範圍、公式或比例（例如 [V6-05](#v6-05)、[V6-07](#v6-07) 的 Step 6 有振盪時 PID 減半與 Step 10 改 P 時 I 設成等於 P、[V6-05](#v6-05) 的 Step 3 依槳徑給 `INS_GYRO_FILTER` 起點、[V6-09](#v6-09)／[V6-10](#v6-10) 的 Step 13 依起飛重縮小 `Q_A_ACC_*_MAX`、[V6-10](#v6-10) 的 Step 1 每芯電壓×串數與推力 expo 上限、[V6-11](#v6-11) 的 Step 7 依 `Q_M_THST_HOVER` 取 `Q_P_D_ACC_P`／I、[V6-12](#v6-12) 的 `Q_FWD_THR_GAIN` 依全重與前推推力比）是官方文件原文：頁面附在同條「官方交叉驗證」的連結，wiki commit 是 Tuning Process `00305d7f49`、VTOL Tuning Overview `f17043f60f`、QuadPlane Parameters `c2c2d03123`、Transitions `d5e84012e9`；全參數表（parameters.html）由原始碼自動產生、沒有 wiki commit，以擷取日 2026-10-26 的 latest 頁為準（見 [`official_docs_notes.md`](./official_docs_notes.md) §1）。官方數字都是官方給的起點、公式或說明，不是本專案的建議值，套用前要確認目標韌體版本與機體；本節也不轉錄官方表格的數字（例如依槳徑的濾波起點、expo 上限），要用時回官方原文查。本知識庫不提出本專案建議值；任何改動只能在有實機 Log 之後經 change_proposal 由使用者批准。註記裡的 `data/S1.md`／`data/S2.md`／`data/S3.md`（含「陷阱 Gn」編號）與 `data/S1.json`／`data/S2.json` 指 [`data/`](./data/README.md) 裡的原始碼研究資料。

<a id="v6-01"></a>

#### V6-01 · [00:00:53–00:01:17](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=53s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:04 起講歡迎與總覽、大型機調參的安全問題與 PDF 速查；課程對象在 00:08–00:23 講到大型機與較嚴苛條件；條目起點 00:53 落在 00:55 的課綱總覽前後，偏差不到 15 s，不改；轉述忠實，沒有加料）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者把「大型機調參的安全問題」放在課程第一章（歡迎與總覽），附 PDF 投影片速查，但本片沒說安全措施的內容與理由。課程定位：讓大型 ArduCopter 多旋翼在較嚴苛條件下發揮最大飛行性能。
- **適用條件**：作者講的是大型、可能帶重酬載、在嚴苛條件下飛的 ArduCopter 多旋翼；沒有限定韌體版本。具體安全內容在付費課程裡。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「大機調參前先建立安全程序」這個原則可以直接套用到 Pioneer（3.2 m、12S、22 吋升力槳）與 Hero：兩型都是大機、槳大、慣量大，調參試飛出事的後果比小機嚴重。
- **不應直接移植**：作者的安全細節沒有取得，不能代為補寫。本專案另有自己的硬性規則：HIL 開埠要當次同意、寫參數前全表備份、SITL 先於 HIL（CLAUDE#1、#4、#12），而且 HIL 板沒有接實體馬達，與作者講的實機調參安全情境不同。
- **4+1 轉譯（方法層次）**：【方法】官方 QuadPlane Tuning Process 同樣把安全放在調參之前：它把未調機的第一次起飛稱為機體最危險的幾秒，Step 4／5 列出首飛前準備與首飛程序（馬達編號與轉向檢查、確認 frame type、重大調參改動後一律用 QSTABILIZE、高度控制器在空中測過之前不用 QHOVER 起飛、初飛用保守的油門混合與懸停推力初值、遙控校正、ARM/DISARM 開關測試、低風與正常天候、先在模擬器練 QSTABILIZE、旁觀者距離、複習解除武裝方式）。4+1 比多旋翼多一段要納入安全程序的轉換：官方 Transitions 頁警告切 MANUAL 會立刻停掉 VTOL 馬達、空速不足就會失速，所以逃生模式選 QSTABILIZE／QLOITER 還是 MANUAL，是真機試飛前要由使用者決定的事（本專案 base 層 `FLTMODE_CH` 8、ch8 高位就是 MANUAL，HIL 依 CLAUDE#15 不寫 FLTMODE\*）。大槳、大慣量的機失控時能量大，首飛那幾秒要特別處理【一般原理】。【本專案落實】官方第 8 點的「模擬器」可以由本專案 SITL（S1d preset）承擔，但 SITL 的手感、RC、電池、初始模式都和真機不同；HIL 板沒有接馬達，在 HIL 上的「安全」指的是開埠、寫參數、重開機的規則（CLAUDE#1、#4、#5、#14），不是物理風險。官方建議的 `ARMING_RUDDER` 在 HIL 不寫（CLAUDE#15），ARM/DISARM 輔助開關只在真機由使用者決定。作者的安全章內容沒有取得，不代為補寫。【先要的證據】真機首飛前的板上全表備份（含 `Q_FRAME_*`、`Q_M_SPIN_*`、`Q_M_THST_HOVER`、`Q_A_THR_MIX_MAN` 的現值）與馬達測試紀錄。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：一致（consistent）
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)（未調機的第一次起飛是最危險的時候；首飛前降低風險的 8 點）
  - [QuadPlane Tuning Process #step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)（旁觀者與飛手距離、複習解除武裝方式、首飛程序）
  - [QuadPlane Transitions #transition-to-fixed-wing-mode-from-vtol](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-fixed-wing-mode-from-vtol)（切 MANUAL 會立刻停掉 VTOL 馬達，空速不足會立刻失速的警告；與逃生模式的選擇有關）
- **驗證方式**：這不是能用 Log 驗證的技術主張。落實方式是本專案的流程（FakeTransport→SITL→HIL 逐項同意→真機）加上真機試飛前的檢查清單。
- **ASR 註記**：第二輪已對原始 ASR 核對（字幕未存檔）；核對沒有指出本段有其他影響判讀的誤聽（全片共通的三個誤聽見節首）。

<a id="v6-02"></a>

#### V6-02 · [00:01:17–00:01:30](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=77s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:16–01:35 逐項對得上，含避免第一次上電就損壞元件、出廠可能沒有 ArduPilot；沒有多出的條件或數字）。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：硬體章涵蓋三件事：典型硬體組成、正確接線（避免第一次上電就損壞元件），以及在出廠沒有 ArduPilot 的飛控上刷入韌體。
- **適用條件**：作者未說明（只是章節介紹）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：真機第一次上電前逐項檢查接線，包括電源、ESC 訊號線、輸出通道與馬達對應，可以直接套用到 4+1 的四顆升力馬達與一顆前推馬達。
- **不應直接移植**：刷韌體的部分不能照 Copter 的做法：本專案的板子跑 SimOnHW 或自訂 ArduPlane 874611a，刷寫要明確選映像、驗 `board_id` 與 sha256，Hero／Pioneer 刷完會重開機，所以要當次同意（CLAUDE#1、#5、陷阱「刷寫沒有預設映像」）。另外 HIL 板沒有接實體馬達，所以「上電燒元件」的檢查只適用真機。
- **4+1 轉譯（方法層次）**：【方法】4+1 的輸出分兩類：四顆升力馬達由 SERVOn_FUNCTION 的 Motor1–Motor4 指定，編號要對上 Quad X 的馬達順序；前推馬達是 Throttle。官方明寫 VTOL 馬達的 PWM 範圍由 `Q_M_PWM_MIN`／MAX 決定、驅動這些馬達的 SERVOx_MIN/MAX 會被忽略，必須設成 ESC 預期的範圍；前推那一路沿用一般 SERVOn 設定【推論：官方只說 VTOL 馬達忽略 SERVOx_MIN/MAX】。官方 Step 2 要求 PWM 端點配合 ESC（找最大值時拆槳、用馬達測試），數位輸出不必調端點；Step 4 要求用馬達測試確認編號與轉向。Pioneer 的 22 吋槳能量大，接線與轉向測試先拆槳做是【本專案工程建議】。【HIL／SITL】HIL 板沒接馬達：RCOU 只能驗「通道對應是否符合 SERVOn_FUNCTION」，ESC 端點、轉向、上電燒元件都只能在真機驗；HIL 上改 `Q_M_PWM_TYPE` 要重開機，需當次同意，Hero 預設不重開（CLAUDE#5）。刷韌體不照 Copter 流程：明確選映像、驗 `board_id` 與 sha256（CLAUDE.md 陷阱「刷寫沒有預設映像」）。【先要的證據】板上全表備份裡的 SERVO1–16_FUNCTION 與 `Q_M_PWM_*`；一份 SITL log 的 RCOU，確認升力與前推通道。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `SERVO1_FUNCTION` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a libraries/SRV_Channel/SRV_Channel.cpp:64-118 為列舉值、沒有 @Units：Plane 的 33–36＝Motor1–Motor4（4+1 的四顆升力馬達）、70＝Throttle（前推馬達）。SERVO1 只是代表，實際要逐一核對 SERVO1–`SERVO16_FUNCTION`（16 個都在 874611a 清單）。 |
  | `Q_M_PWM_TYPE` | 存在 | — | 列舉值（Normal／OneShot／OneShot125／Brushed／DShot 等），沒有單位，@RebootRequired；用數位輸出時 `Q_M_PWM_MIN/MAX` 被強制成固定範圍（`data/S1.md`：AP_MotorsMulticopter.cpp:534-544）。HIL 上改它要重開機，依 CLAUDE#1、#5 當次同意。 |
  | `Q_M_PWM_MIN` | 存在 | PWM | 874611a 標 PWM（µs），舊名 `Q_THR_MIN_PWM`（2021 轉換）。官方 QuadPlane Parameter setup：VTOL 馬達的 PWM 範圍由 `Q_M_PWM_MIN/MAX` 決定，驅動這些馬達的 SERVOx_MIN/MAX 會被忽略。官方 Step 2：PWM ESC 要依起轉點調整，DShot 等數位輸出不必。 |
  | `Q_M_PWM_MAX` | 存在 | PWM | 874611a 標 PWM（µs），舊名 `Q_THR_MAX_PWM`。官方 Step 2：要拆槳、用馬達測試找出 ESC 不再增加推力的 PWM。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)（`Q_M_PWM_MIN`／MAX 要設成 ESC 預期的範圍；驅動 VTOL 馬達的 SERVOx_MIN/MAX 會被忽略）
  - [QuadPlane Tuning Process #step-2-motors-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-2-motors-setup)（PWM 端點；找最大值要拆槳、用馬達測試；DShot 不必調端點）
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)（第 1 點：馬達編號與轉向檢查）
  - [Plane 全參數表（latest） #q-m-pwm-type-output-pwm-type](https://ardupilot.org/plane/docs/parameters.html#q-m-pwm-type-output-pwm-type)（改了要重開機）
  - （官方已讀頁面沒有談接線本身與刷韌體流程）
- **驗證方式**：SITL／HIL：看 RCOU.C1–C14，確認升力馬達與前推馬達落在 SERVOn_FUNCTION 設定的通道上。真機：上電前目視檢查，再用 QuadPlane 馬達測試確認順序與轉向。
- **ASR 註記**：已對原始 ASR 核對：字幕沒有講具體接線方式；投影片畫面沒有取得，畫面上有沒有接線圖無法得知。

<a id="v6-03"></a>

#### V6-03 · [00:01:30–00:01:56](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=90s) · A 機械／動力／量測基礎 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 01:36–01:55 講要下載的軟體、frame type、number of motors、周邊、各項校正，和轉述一致；原字幕確實沒列 GPS、羅盤、遙控或地面站，先前括號裡標成我們的推定是對的，「字幕摘要沒有列」改成「原字幕也沒有列」，寫進 ASR 註記）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：初始設定章排在試飛與調參之前，內容是：需要下載的軟體、設定正確的機架類型與馬達數、讓周邊和飛控正常通訊、完成各項校正。作者沒列具體周邊或校正項目。
- **適用條件**：作者未說明具體機型；講的是 ArduCopter 的機架設定。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先確認機架與馬達幾何設對、再調參」這個順序可以照搬。QuadPlane 對應的是 `Q_ENABLE`、`Q_FRAME_CLASS`、`Q_FRAME_TYPE`，以及確認不是傾轉、不是尾坐。
- **不應直接移植**：Copter 的 `FRAME_CLASS`／`FRAME_TYPE` 在 QuadPlane 是 Q_ 前綴的版本，前推馬達另由 SERVOn_FUNCTION 指定，沒有 Copter 對應。HIL 板依 CLAUDE#15 維持 `AHRS_EKF_TYPE`=10（SIM 真值），所以在 HIL 上做的感測器校正不代表真機狀態，校正只能在真機確認。
- **4+1 轉譯（方法層次）**：【方法】先確認構型再調參，官方有明確要求：`Q_ENABLE` 設 1 後重新整理參數表；首飛前用馬達測試確認 frame type 正確；Overview 說預設 VTOL PID 能讓多數機一開始受控懸停，前提是馬達機構對正、ESC 已校準。4+1 的對應是 `Q_FRAME_CLASS`（Quad）、`Q_FRAME_TYPE`（X；官方說固定在機翼 boom 上的馬達通常設 X）、`Q_TILT_ENABLE` 與 `Q_TAILSIT_ENABLE` 都關。`Q_ENABLE`、`Q_TILT_ENABLE`、`Q_TAILSIT_ENABLE` 在 874611a 標了要重開機；`Q_FRAME_CLASS`／TYPE 原始碼沒有標，改了何時生效未查【待驗證】。周邊方面 QuadPlane 比 Copter 多了空速計：轉換、`Q_ASSIST`、hover learn 的條件都用到空速估計；官方也寫 QuadPlane 要有 GPS 鎖定才能正常運作。感測器校正的細節不在已讀的 QuadPlane 官方頁，屬一般 ArduPilot 設定。`Q_ESC_CAL` 只在 QSTABILIZE 生效、每次開機回 0，使用前要讀官方 ESC 校正頁。【HIL／SITL】HIL 用 `AHRS_EKF_TYPE`=10 與模擬 IMU，校正結果不代表真機；HIL 改構型參數要當次同意（需要重開機的另外取得重開機同意），並依 CLAUDE#15 不動 `Q_MAV_TYPE`。【先要的證據】從 PARM 或全表備份讀回這五個參數；log 不應出現 TSIT／TILT 訊息（出現代表不是 4+1）；真機馬達測試紀錄。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_ENABLE` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a ArduPlane/quadplane.cpp:9-15：0 Disable／1 Enable／2 Enable VTOL AUTO，`AP_PARAM_FLAG_ENABLE`、@RebootRequired，沒有單位。官方：設 1 後要重新整理參數表，Q_ 參數才會出現。 |
  | `Q_FRAME_CLASS` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a quadplane.cpp:147-152：列舉值（1＝Quad），沒有單位，程式預設即 Quad；原始碼沒有標 @RebootRequired，改了何時生效未查【待驗證】。 |
  | `Q_FRAME_TYPE` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a quadplane.cpp:154-159：列舉值（1＝X、3＝H），沒有單位，程式預設 X。官方 Step 8：馬達裝在固定於機翼的 boom 上通常設 X；X 型要加偏航權限時馬達向外傾。 |
  | `Q_TILT_ENABLE` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a ArduPlane/tiltrotor.cpp:7-13：0／1，`AP_PARAM_FLAG_ENABLE`、@RebootRequired；設 0 時 `Q_TILT_*` 子參數不顯示（874611a 清單只有本參數）。 |
  | `Q_TAILSIT_ENABLE` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a ArduPlane/tailsitter.cpp:27-33：0／1／2（Enable Always），`AP_PARAM_FLAG_ENABLE`、@RebootRequired。log 若出現 TSIT 或 TILT 訊息，代表構型參數不是 4+1（`data/S3.md` 陷阱 7）。 |
  | `Q_ESC_CAL` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a quadplane.cpp:202-207：0 Disabled／1 ThrottleInput／2 FullInput，沒有單位。官方參數頁：使用前先讀 QuadPlane ESC 校正頁、只在 QSTABILIZE 生效、每次開機回 0。HIL 板沒有實體 ESC，這項只對真機有意義。 |

- **官方交叉驗證**：一致（consistent）
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)（`Q_ENABLE` 設 1 後重新整理參數表）
  - [QuadPlane Tuning Process #step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)（確認 frame type；錯的 frame type 會極快偏航或失控；遙控校正）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（預設 VTOL PID 能受控懸停的前提：馬達機構安裝對正、ESC 已校準）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（馬達裝在固定於機翼的 boom 上通常設 X）
  - [QuadPlane Parameters #q-options](https://ardupilot.org/plane/docs/quadplane-parameters.html#q-options)（`Q_OPTIONS` 之後的 note：QuadPlane 需要 GPS 鎖定才能正常運作）
  - [Plane 全參數表（latest） #q-esc-cal-esc-calibration](https://ardupilot.org/plane/docs/parameters.html#q-esc-cal-esc-calibration)（先讀 ESC 校正頁；只在 QSTABILIZE 生效）
  - （加速度計、羅盤等感測器校正的細節不在已讀的 QuadPlane 官方頁）
- **驗證方式**：讀 log 開頭的 PARM，或用 vtol_hil.params dump 讀回，確認 `Q_ENABLE`=1、`Q_FRAME_CLASS`=1、`Q_FRAME_TYPE`=1、`Q_TILT_ENABLE`=0、`Q_TAILSIT_ENABLE`=0（目前工作假設的 4+1）。看 MSG 裡有沒有校正相關的 PreArm 訊息。真機另做馬達測試，確認順序與轉向符合 Quad X。
- **ASR 註記**：已對原始 ASR 核對：作者說的是 frame type 與 number of motors，沒有唸參數名；原字幕也沒有列具體周邊（GPS、羅盤、遙控）或校正項目，也沒說「地面站軟體」，只說要下載哪些軟體。Q_ 參數名是我們對應的。

<a id="v6-04"></a>

#### V6-04 · [00:01:56–00:02:07](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=116s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（章名：字幕 01:55 講的是 maiden test flight，這一章是首次試飛本身——先做飛前檢查、再真的飛一趟，02:10 才說試飛之後進陀螺濾波；先前寫成「首飛前檢查章」漏掉這兩件事，會影響 V6-05、V6-14 的判讀。飛前檢查的兩個目的轉述正確；作者沒說 log 位元或速率）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：這一章是首次試飛（maiden test flight），先做飛前檢查，目的有兩個：讓第一次試飛安全，以及確認 logging 設定正確、記得到開始調參需要的資料。課程把調參（從陀螺濾波開始）排在這次試飛之後；作者沒說要開哪些 log 位元或速率。
- **適用條件**：作者未說明要開哪些 log 位元或速率；這一章包含真的飛一趟，調參各章排在這次試飛之後（02:10）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：首飛前先確定 log 會記到調參需要的訊息，這個原則完全可移植。QuadPlane 要確認的是 Q 控制器的訊息有沒有記：RATE、PIQR/PIQP/PIQY/PIQA、QTUN、MOTB、PSCD/PSCN/PSCE，以及做濾波要用的 batch sampler。
- **不應直接移植**：Copter 的 `LOG_BITMASK` 位元定義和 Plane 不同（874611a 的 ArduPlane/Parameters.cpp:631：0 Fast Attitude、1 Medium Attitude、4 Control Tuning、7 IMU、19 Raw IMU、20 Fullrate Attitude、22 Fullrate Notch），所以不能直接抄 Copter 的數值。HIL 上改 `LOG_*` 也算寫參數，要當次同意加全表備份。
- **4+1 轉譯（方法層次）**：【方法】首飛前要確定 log 能支撐後面每一步的判讀。874611a 的 Plane：`LOG_BITMASK` 預設只開低 16 位，不含 Raw IMU、Fullrate Attitude、Fullrate Notch；PIQR／PIQP／PIQY／PIQA 沒有獨立位元，跟著姿態位元的頻率寫，而且只在 Q 姿態控制器最近有跑時才寫；RATE、QTUN、PSCN／PSCE／PSCD、MOTB 不受 `LOG_BITMASK` 控制。官方 Step 9 要求設 notch 前用 `INS_LOG_BAT_MASK` 開 batch log，Step 8 與 Step 10 要用 RATE、PIQR、PIQP 判讀偏航不對稱與隱藏振盪。4+1 要記兩種飛行段：懸停（升力馬達的頻譜）與轉換、固定翼巡航（前推馬達頻譜、轉換時的電壓下陷；官方 Transitions 頁建議看手動轉換時的電池電壓）。兩個互斥要注意：用 `INS_RAW_LOG_OPT` 走 GYR 原始記錄的樣本不會再送進 batch sampler；`LOG_FILE_RATEMAX` 大於 0 時 RATE／PIQ\* 會被抽樣。【HIL／SITL】改 `LOG_*`、`INS_LOG_*` 都是寫參數（當次同意、全表備份、讀回）；`INS_LOG_BAT_*` 要重開機，HIL 需另外取得重開機同意，Hero 預設不重開；HIL 的陀螺是模擬的，batch log 反映的是 SIM 雜訊模型。【先要的證據】一份 SITL log：確認上述訊息都在、PIQ\* 的實際頻率（用 TimeUS 算）、ISBH/ISBD 是否出現。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `LOG_BITMASK` | 存在 | — | `data/S3.md`：bitmask，沒有單位；程式預設只涵蓋 bit0–15（ArduPlane/config.h:179），不含 19 Raw IMU、20 Fullrate Attitude、22 Fullrate Notch。Plane 沒有獨立的 PID 位元：PIQ\* 跟著姿態位元（0／1／20）寫；RATE、QTUN、PSC\*、MOTB 不受本參數控制（ArduPlane/Parameters.cpp:628-633）。 |
  | `LOG_DISARMED` | 存在 | — | `data/S3.md`：列舉值（Disabled／Enabled／USB 連線時停用／從未解鎖則重開時丟棄），沒有單位。所有 log 都要「已解鎖或 `LOG_DISARMED`≠0」才寫（AP_Logger.cpp:111-117）。 |
  | `LOG_FILE_RATEMAX` | 存在 | Hz | `data/S3.md`：Hz；0＝不限流。>0 時 streaming 訊息（含 RATE、PIQ\*、IMU）會被抽樣，做頻譜或延遲分析要用 TimeUS 間隔算實際取樣率（AP_Logger_Backend.cpp:738-800）。 |
  | `LOG_BACKEND_TYPE` | 存在 | — | `data/S3.md`：bitmask（File／MAVLink／Block），沒有單位，@RebootRequired；預設依板子 hwdef，未逐板確認。 |
  | `INS_LOG_BAT_MASK` | 存在 | — | bitmask（選 IMU），沒有單位，@RebootRequired，預設 0（關）；開了才有 ISBH/ISBD。官方 Step 9：設 notch 前要用本參數開 batch／FFT log 懸停記錄。HIL 上改它要重開機，依 CLAUDE#1、#5 當次同意，Hero 預設不重開。 |
  | `INS_LOG_BAT_OPT` | 存在 | — | bitmask：bit0 感測器速率、bit1 濾後、bit2 濾前與濾後（`data/S1.md`：AP_InertialSensor.h:386-388），沒有單位；bit0 要該 IMU 有開 fast sampling 才有效。 |
  | `INS_LOG_BAT_CNT` | 存在 | — | 每批樣本數（程式取 32 的倍數），沒有單位，@RebootRequired；記憶體用量隨它增加（`data/S1.md`：BatchSampler.cpp:59-63）。 |
  | `INS_RAW_LOG_OPT` | 存在 | — | bitmask：bit0 只記主陀螺、bit1 全部、bit2 濾後、bit3 濾前與濾後，沒有單位。⚠ 走 GYR 原始記錄的樣本不會再送進 batch sampler（`data/S1.md`：AP_InertialSensor_Backend.cpp:503-510），兩者不能同時期待。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（設 notch 前要開 `INS_LOG_BAT_MASK`、無桿量懸停記 log）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（用懸停 log 的 RATE.YOut 判斷偏航不對稱）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（用 RATE、PIQR、PIQP 找隱藏振盪）
  - [Plane 全參數表（latest） #log-bitmask-log-bitmask](https://ardupilot.org/plane/docs/parameters.html#log-bitmask-log-bitmask)（官方說明：通常啟用全部基本 log 類型）
  - [Plane 全參數表（latest） #ins-log-bat-mask-sensor-bitmask](https://ardupilot.org/plane/docs/parameters.html#ins-log-bat-mask-sensor-bitmask)
  - [Plane 全參數表（latest） #ins-raw-log-opt-raw-logging-options](https://ardupilot.org/plane/docs/parameters.html#ins-raw-log-opt-raw-logging-options)
  - [Plane 全參數表（latest） #log-file-ratemax-maximum-logging-rate-for-file-backend](https://ardupilot.org/plane/docs/parameters.html#log-file-ratemax-maximum-logging-rate-for-file-backend)
  - [QuadPlane Transitions #transition-to-a-vtol-mode-from-fixed-wing](https://ardupilot.org/plane/docs/quadplane-transitions.html#transition-to-a-vtol-mode-from-fixed-wing)（建議看一次手動轉換時的電池電壓）
  - （官方的首飛準備 Step 4 沒有列 logging 檢查；logging 要求散在 Step 8–10）
- **驗證方式**：先在 SITL 試飛一趟，下載 log 檢查訊息是否存在、速率是否正確：PIQR/PIQP/PIQY/PIQA 只在 Q 姿態控制器最近 100 ms 有執行時才記（ArduPlane/Log.cpp:29-36）；QTUN 在馬達啟動時約 25 Hz、MOTB 約 10 Hz（quadplane.cpp:1828-1838）；RATE、VIBE、PSCD/PSCN/PSCE 都要在；開了 batch sampler 則要有 ISBH/ISBD。`LOG_FILE_RATEMAX` 不是 0 時要確認沒有把 RATE 或 PIQ\* 降頻。
- **ASR 註記**：已對原始 ASR 核對：作者只說要把 logging 設定正確，沒講具體位元或速率；章名是 maiden test flight（首次試飛）。

<a id="v6-05"></a>

#### V6-05 · [00:02:07–00:02:37](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=127s) · B 濾波 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（字幕 02:10–02:23 的 "the foundation of a great tune"、篇幅很大、含理論與為什麼需要濾波都對得上；但漏了同一句開頭的 "Once you've done your first test flight"：作者的濾波調參在首次試飛之後、要用到飛行資料，不是在任何試飛之前。作者原意補上這一點，「4+1 轉譯」和官方時序的比較跟著改；條目起點 02:07 和字幕 02:10 差 3 s，不改）。數字標示另修：「4+1 轉譯」(2) 的 Step 6「有振盪就把 roll/pitch PID 減半」與候選表 `INS_GYRO_FILTER` 的 Step 3 起點補官方原文標示。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者稱陀螺濾波調參是好調參的基礎，篇幅很大，包含濾波理論與為什麼需要濾波。課程順序上，它排在首次試飛（logging 已設好）之後、rate PID 之前。
- **適用條件**：作者未限定機型；課程對象是大型多旋翼。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「先把陀螺雜訊處理好，再調 rate PID」這個順序完全可移植。QuadPlane 的 VTOL rate 控制器吃的是同一組濾波後的陀螺資料（`INS_*` 參數由固定翼與 VTOL 共用）。
- **不應直接移植**：HIL（SimOnHW）與 SITL 的陀螺雜訊是合成的，不是 Pioneer／Hero 真正的機架振動。專案決定是 HIL 不寫雜訊參數、雜訊只在 SITL 做，所以濾波調參的結論只能從真機 log 得出，不能用 SITL／HIL 綠燈代替。另外 4+1 有前推馬達，固定翼巡航時的振動頻譜和懸停不同，Copter 的經驗沒有涵蓋這一點。
- **4+1 轉譯（方法層次）**：【方法】影片的濾波一章排在首次試飛（logging 已設好）之後、rate PID 之前，也就是要用到飛行資料；這和官方「notch 要有懸停 log 才設」方向接近，不是相反。差別在官方把濾波的時序拆成三段：(1) 首飛前（Step 3）依槳徑設 `INS_GYRO_FILTER`、`INS_ACCEL_FILTER` 的起點，並讓 `Q_A_RAT_*_FLTT`／FLTD 跟 `INS_GYRO_FILTER` 連動（官方給的起點與連動規則，數字不轉錄）；(2) harmonic notch 在 Step 9：先有能穩定懸停的初步調參（Step 6：有振盪時官方給的做法是把 roll/pitch PID 減半——官方文件原文（QuadPlane Tuning Process Step 6，wiki commit `00305d7f49`）；是官方給的起點，不是本專案的建議值；套用前要確認目標韌體版本與機體）、QHOVER 飛得沒有振盪（Step 7）之後，無桿量懸停記 batch log 再設定；(3) Step 10 細調 rate D／P 之前，官方要求回頭確認 notch 已設好。Overview 也說濾波先最佳化，D 項才能調到最好，但只調 P 往往也能有合理表現。所以 4+1 的轉譯是：低通在首飛前、notch 在初步能懸停之後、細調 rate（尤其 D）在 notch 之後。【一般控制原理】Pioneer 22 吋、Hero 15 吋都是大槳，槳葉通過頻率低，低通與 notch 離控制頻寬近，相位延遲對 rate 迴路的影響比小機大；官方參數頁也提醒低頻 notch 的相位延遲較大。兩機槳徑落在官方表格的級距之間，起始值要自己判斷，這裡不轉錄數字。4+1 還有前推馬達，巡航頻譜要另外量（見 V6-06）。【HIL／SITL】HIL 與 SITL 的陀螺都來自 SIM 模型，濾波結論只能從真機 log 得到；`INS_GYRO_RATE`、`INS_FAST_SAMPLE` 在 HIL 的實際效果未確認。【先要的證據】真機懸停與巡航兩段的 ISBH/ISBD 頻譜、VIBE 與 Clip。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_GYRO_FILTER` | 存在 | Hz | 874611a 標 Hz；Plane 有自己的預設（`data/S1.md`）。它是排在所有 harmonic notch 之後的低通，角速度迴圈讀的是「陷波→低通」後的值（AP_InertialSensor_Backend.cpp:219-265）。官方 Step 3 依槳徑給起始值，並讓 `Q_A_RAT_*_FLTT`／FLTD 跟它連動（官方文件原文，Tuning Process wiki commit `00305d7f49`；是官方給的起點，不是本專案的建議值，數字不轉錄）；官方參數頁說設 0（不濾）不建議。 |
  | `INS_ACCEL_FILTER` | 存在 | Hz | 874611a 標 Hz。官方 Step 3 給起始範圍；與陀螺低通是分開的參數。 |
  | `INS_HNTCH_ENABLE` | 存在 | — | `AP_PARAM_FLAG_ENABLE`，沒有單位：設 1 並重新整理後才看得到 FREQ／BW／ATT／HMNCS／REF／MODE／OPTS／`FM_RAT`；濾波器在 INS init 時配置，啟用後要重開機【`data/S1.md` 推論】。874611a 共 3 組（HNTCH／HNTC2／HNTC3），沒有 HNTC4。子參數預設 MODE 為油門、REF 為 0，REF 為 0 時程式直接用固定頻率（AP_Vehicle.cpp:850-855）。 |
  | `INS_GYRO_RATE` | 存在 | — | `data/S1.md` 沒有單位（列舉）；官方參數頁值為 1／2／4／8 kHz 四檔，@RebootRequired，預設依 MCU。HIL 板用模擬 IMU（`data/S1.md`：AP_InertialSensor_SITL.h:10-11），本參數在 HIL 的實際效果未確認。 |
  | `INS_FAST_SAMPLE` | 存在 | — | bitmask（要 fast sampling 的 IMU），沒有單位，預設依 hwdef。HIL 跳過硬體 IMU 探測，實際效果未確認（`data/S1.md`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)（QuadPlane 常受振動影響，濾波對整體調參很關鍵；濾波先最佳化，D 項才能調到最好；只調 P 也可能有合理表現）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（首飛前依槳徑設 `INS_GYRO_FILTER`、`INS_ACCEL_FILTER`，PID 濾波跟它連動）
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)（先求無振盪的穩定調參）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（QHOVER 飛得沒有振盪之後才做 notch；用無桿量懸停的 batch log）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（手調前回頭確認 notch 已設好；notch 好了 D 可大幅提高）
  - [Plane 全參數表（latest） #ins-gyro-filter-gyro-filter-cutoff-frequency](https://ardupilot.org/plane/docs/parameters.html#ins-gyro-filter-gyro-filter-cutoff-frequency)
  - [Plane 全參數表（latest） #ins-hntch-fm-rat-throttle-notch-min-frequency-ratio](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-fm-rat-throttle-notch-min-frequency-ratio)（低頻 notch 相位延遲較大）
- **驗證方式**：在真機懸停（QHOVER）與固定翼巡航各記一段：用 `INS_LOG_BAT_MASK` 開 batch sampler，`INS_LOG_BAT_OPT` 選濾波前／後，看 ISBH/ISBD 頻譜（例如用 Web Tools 的 filter review）找升力槳基頻與諧波。調整後比較 VIBE.VibeX/Y/Z、Clip，以及 RATE.R/P/Y 的高頻成分是否下降，同時確認 RATE.RDes 對 RATE.R 的延遲沒有明顯變大。
- **ASR 註記**：已對原始 ASR 核對：原句是 "the foundation of a great tune"，轉述用語正確；同一句開頭說首次試飛之後才進濾波（02:10）。

<a id="v6-06"></a>

#### V6-06 · [00:02:23–00:02:37](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=143s) · B 濾波 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（起點 00:02:07 → 00:02:23：工具清單從 02:23 才開始，比原條目晚 16 s；內容逐項對得上。原字幕確實沒提 ESC telemetry，notch 驅動方式用 "including" 帶出，是舉例、不是完整清單；ASR 註記改成「已核對：沒有提」）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者列出 ArduPilot 的陀螺濾波工具：陀螺低通濾波與 harmonic notch。notch 中心頻率可以用多種方式驅動，舉的例子有 RPM 資料、ArduPilot FFT 引擎、依油門、靜態 notch；作者用 "including" 帶出這幾種，不是完整清單。作者沒說各方式的適用條件，也沒提 ESC telemetry。
- **適用條件**：作者未說明各方式的適用條件（例如什麼時候該用 RPM、什麼時候用 FFT）；細節在付費課程。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：這些工具都在 AP_InertialSensor 與 AP_GyroFFT，Plane 和 Copter 共用，概念與選擇邏輯都可移植。874611a 的 AP_Vehicle.cpp:846-870 依 tracking mode 分別走油門、RPM 等分支。
- **不應直接移植**：油門驅動的 notch 在 Plane 是用 AP::motors() 的升力馬達油門推算（AP_Vehicle.cpp:801-838），不看前推馬達，所以固定翼巡航時升力馬達停轉、只有前推在轉的振動，它追不到。4+1 若要濾前推馬達，得另開第二組 notch（`INS_HNTC2_ENABLE`），用 RPM／ESC telemetry 或 FFT 驅動，這是【本專案工程建議，待驗證】。另外 `INS_HNTCH_MODE`／FREQ／REF 等子參數要 `INS_HNTCH_ENABLE`=1 才會出現，`FFT_*` 子參數要 `FFT_ENABLE`=1；874611a 參數清單是在 ENABLE=0 下讀回的，所以看不到它們，這裡不列。
- **4+1 轉譯（方法層次）**：【方法】先定噪聲源再選驅動方式。4+1 有兩類噪聲源：升力馬達（VTOL 模式、轉換）與前推馬達（巡航、轉換）。874611a 的行為：油門驅動用 AP::motors() 的升力馬達推力輸出、依平方根關係推頻率，不看前推；官方參數說明也寫油門型 notch 在 QuadPlane 只用於 VTOL 模式。子參數預設是油門模式但 REF 為 0，程式在 REF 為 0 時直接用固定頻率，要動態追蹤得另設 REF。ESC Telemetry 是獨立模式（另有第二組 RPM 感測器模式，874611a HarmonicNotchFilter.cpp:127），開 Multi-Source 時 ESC 沒資料會退回油門推算；FFT 模式找不到峰值時會停用 notch；RPM 模式要先設 `RPM1_TYPE`（第二組 RPM 對應 `RPM2_TYPE`）。874611a 有三組 notch。官方參數頁：double／triple notch 衰減更深、延遲較小，適合大機；`FFT_MINHZ` 提醒大機的最低馬達頻率可能明顯較低。【本專案工程建議，待驗證】第一組給升力馬達（ESC telemetry／RPM 或 FFT 驅動），第二組給前推馬達（RPM／ESC telemetry 或 FFT）；前推馬達的 ESC 轉速會不會被收進多源 notch、停轉的升力馬達會不會被算成 0 頻，都要在 SITL 與真機 log 上確認。候選裡的 `ESC_TLM_MAV_OFS` 只是 MAVLink 顯示用的 ESC 編號偏移，與 notch 無關，應移除。【HIL／SITL】在 HIL／SITL 上調 notch 只是在配合模擬器的雜訊模型；啟用 notch 與 FFT 都要重開機（HIL 需當次同意）。【先要的證據】真機懸停、轉換、巡航三段的 ISBD 頻譜，對照 FTN、FTN1／FTN2、ESC 記錄到的實際頻率。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `INS_HNTCH_ENABLE` | 存在 | — | `AP_PARAM_FLAG_ENABLE`，沒有單位：設 1 並重新整理後才看得到 FREQ／BW／ATT／HMNCS／REF／MODE／OPTS／`FM_RAT`；濾波器在 INS init 時配置，啟用後要重開機【`data/S1.md` 推論】。874611a 共 3 組（HNTCH／HNTC2／HNTC3），沒有 HNTC4。子參數預設 MODE 為油門、REF 為 0，REF 為 0 時程式直接用固定頻率（AP_Vehicle.cpp:850-855）。 |
  | `INS_HNTC2_ENABLE` | 存在 | — | `data/S1.json` 沒有逐項收錄；`data/S1.md`：HNTC2／HNTC3 的欄位與預設和第一組同一張表（HarmonicNotchFilter.cpp:61-144），沒有單位，同樣是 ENABLE 旗標。第二組是給前推馬達或其他噪聲源的候選。 |
  | `INS_HNTC3_ENABLE` | 存在 | — | 第三組，與第一組同一張表；874611a 的陷波組數上限是 3（`data/S1.md`：AP_InertialSensor_config.h:64-71），沒有第四組。 |
  | `FFT_ENABLE` | 存在 | — | `AP_PARAM_FLAG_ENABLE`、@RebootRequired，沒有單位，預設 0；設 1 後 `FFT_MINHZ`／MAXHZ／`WINDOW_*` 等才出現。`data/S3.md`：兩份 HIL 板 build（C8、O1 目錄）都有 AP_GyroFFT 符號，但 build 目錄與現役 O1 映像是否同一份 sha256 未核對。官方參數頁：大機最低馬達頻率可能明顯較低（`FFT_MINHZ`）。 |
  | `RPM1_TYPE` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a libraries/AP_RPM/AP_RPM_Params.cpp:20-25：列舉值（None／GPIO／EFI／Harmonic Notch／ESC Telemetry Motors Bitmask／Generator／DroneCAN），沒有單位，`AP_PARAM_FLAG_ENABLE`（設非 0 後其他 `RPM1_*` 才出現）。對應 `INS_HNTCH_MODE` 的 RPM Sensor；874611a 清單另有 `RPM2_TYPE`（對應 Second RPM Sensor）。 |
  | `ESC_TLM_MAV_OFS` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a libraries/AP_ESC_Telem/AP_ESC_Telem.cpp:37-43：只是把 ESC 編號加一個偏移量送進 MAVLink `ESC_TELEMETRY` 封包（地面站顯示用），沒有單位，\*\*與 notch 的頻率來源無關\*\*，建議從 notch 候選移除。ESC telemetry 驅動 notch 要看的是 `INS_HNTCH_MODE` 的 ESC Telemetry 模式，以及 ESC 是否回傳轉速（例如雙向 DShot；官方 `SERVO_BLH_BDMASK` 說明，該參數不在 874611a SITL 清單）。 |
  | `SERVO_DSHOT_ESC` | 存在 | — | `data/S1.json`／`data/S2.json` 未收錄。874611a libraries/SRV_Channel/SRV_Channels.cpp:209-214：列舉值（None、BLHeli32/Kiss/AM32、BLHeli_S/BlueJay，以及兩種 +EDT），沒有單位；只在使用 DShot ESC 時有意義。官方說明：開 EDT 就必須裝支援 EDT 的 ESC 韌體。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [Plane 全參數表（latest） #ins-hntch-mode-harmonic-notch-filter-dynamic-frequency-tracking-mode](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-mode-harmonic-notch-filter-dynamic-frequency-tracking-mode)（模式值；油門型 notch 不能用於純固定翼，QuadPlane 只在 VTOL 模式可用）
  - [Plane 全參數表（latest） #ins-hntch-ref-harmonic-notch-filter-reference-value](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-ref-harmonic-notch-filter-reference-value)（REF 為 0 時不做動態更新）
  - [Plane 全參數表（latest） #ins-hntch-opts-harmonic-notch-filter-options](https://ardupilot.org/plane/docs/parameters.html#ins-hntch-opts-harmonic-notch-filter-options)（double／triple notch 適合大機）
  - [Plane 全參數表（latest） #fft-minhz-minimum-frequency](https://ardupilot.org/plane/docs/parameters.html#fft-minhz-minimum-frequency)（大機最低馬達頻率可能明顯較低）
  - [Plane 全參數表（latest） #rpm1-type-rpm-type](https://ardupilot.org/plane/docs/parameters.html#rpm1-type-rpm-type)
  - [Plane 全參數表（latest） #servo-blh-bdmask-blheli-bitmask-of-bi-directional-dshot-channels](https://ardupilot.org/plane/docs/parameters.html#servo-blh-bdmask-blheli-bitmask-of-bi-directional-dshot-channels)（雙向 DShot 回傳轉速給 harmonic notch）
  - [Plane 全參數表（latest） #servo-dshot-esc-servo-dshot-esc-type](https://ardupilot.org/plane/docs/parameters.html#servo-dshot-esc-servo-dshot-esc-type)
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（指向 common-imu-notch-filtering.html；該頁本次沒有讀）
- **驗證方式**：真機：用 FFT 時看 FTN1/FTN2 的峰值頻率；用 ESC telemetry 時看 ESC.RPM；開 Fullrate Notch（`LOG_BITMASK` bit 22）時看 FTN 的 NF1..，確認 notch 中心頻率在懸停與轉換、巡航各階段都跟得上 ISBD 頻譜裡的峰值。油門驅動時，對照 QTUN.ThO 與實測峰值的平方根關係。HIL 板的 FFT 是否編進韌體需另外確認。
- **ASR 註記**：已核對：原字幕沒有提 ESC telemetry。四種驅動方式（RPM 資料、ArduPilot FFT 引擎、依油門、靜態）用 "including" 帶出，是舉例（02:23–02:37）。

<a id="v6-07"></a>

#### V6-07 · [00:02:37–00:03:03](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=157s) · C VTOL rate 內迴圈 · 作者講述的一般原理

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 02:45–02:51：rate PID 是 foundational 的控制器、不調好就飛不好，轉述正確；舊作者原意括號裡的「00:04:46 另說」實際在 00:04:52–00:05:00 那句 lowest level controllers，偏差 6 s，可接受）。數字標示另修：「4+1 轉譯」的「有振盪就減半」「改 P 時 I 跟著設成等於 P」，以及候選表 `Q_A_RAT_RLL_I`、`Q_A_RAT_YAW_I` 的官方比例補官方原文標示，「比例建議」改成「官方給的比例起點」。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者把 rate PID 視為 ArduPilot 最基礎的控制器：這層沒調好，機體就飛不好。
- **適用條件**：語境是 ArduCopter 多旋翼調參課程；作者在這段沒有限定韌體版本，也沒給數值。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的 VTOL 姿態用的是同一套 AC_AttitudeControl／`AC_PID`，所以「rate 層是地基」的串級觀念完全可移植。對應的是 `Q_A_RAT_*` 三軸（不是固定翼的 `RLL_RATE_*`／`PTCH_RATE_*`）。
- **不應直接移植**：數值不能移植：Pioneer 翼展 3.2 m、22 吋槳，Hero 2.18 m、15 吋槳，慣量與馬達反應時間都和一般多旋翼差很多；機翼在懸停時還會提供氣動阻尼，並受風標效應影響。大槳的差動扭力偏航權限弱，偏航軸行為也不同於小機。
- **4+1 轉譯（方法層次）**：【方法】rate 層是 VTOL 姿態控制的地基，官方明講：穩定性最重要的是 Roll/Pitch/Yaw PID，`Q_A_RAT_RLL_P`／`PIT_P` 是最關鍵的調參參數，建議從 QSTABILIZE 調 rate roll/pitch P 開始。官方的手調程序：Step 6 在最靈活構型、低風下先求無振盪的穩定調參（有振盪時官方給的做法是減半）；Step 10 在 notch 設好後先 roll 後 pitch，各軸先 D 後 P，改 P 時官方給的做法是 I 跟著設成等於 P，完成後用 RATE、PIQR、PIQP 找外觀看不出的隱藏振盪（「減半」與「I＝P」都是官方文件原文：QuadPlane Tuning Process Step 6、Step 10，wiki commit `00305d7f49`；是官方給的起點／比例，不是本專案的建議值；套用前要確認目標韌體版本與機體）。【4+1 要注意】(1) VTOL 模式下只要有空速，固定翼舵面也由 `RLL_RATE_*`／`PTCH_RATE_*` 追 Q 的角速度目標（874611a Attitude.cpp:155-187），有風或低速前飛時 VTOL 的姿態響應混了固定翼控制器，所以 rate 調參先在無風懸停做【本專案工程建議】。(2) 偏航：大槳的差動扭力權限弱【一般控制原理】；官方 Step 8 要先看懸停 log 的 RATE.YOut，偏航輸出過高代表機構不對稱，要修機構（大型 QuadPlane 常需刻意傾斜馬達），不是靠調 PID 解決。(3) 慣量大，可達到的頻寬較低，數值不能從多旋翼搬。(4) 874611a 的 QAUTOTUNE 只編進 SITL，板上只有 QWIK（Quick VTOL Tune）；SITL 調出的增益搬到 HIL，照樣要全表備份、當次同意、讀回。【先要的證據】懸停 log 的 RATE（Des 對實際、YOut）、PIQ\* 各分量與 Flags（bit0＝LIMIT）、MOTB.ThrAvMx（`MOTB.ThLimit` 是電流限制的油門比例，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1，不當飽和指標，AP_MotorsMulticopter.cpp:365-419、:428-441）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_P` | 存在 | s/rad | Plane 預設表改寫了 RLL／PIT 的 P、I（quadplane.cpp:581-607）；HIL 內嵌預設又不同（`data/S1.md`），實際值一律以板上全表備份為準。官方 QuadPlane Parameter setup：`RLL_P`、`PIT_P` 是最關鍵的調參參數。 |
  | `Q_A_RAT_RLL_I` | 存在 | 1/rad | 官方 Step 10 給的起點：每次改 P 時把對應的 I 設成等於 P（官方文件原文，Tuning Process wiki commit `00305d7f49`；是官方給的比例起點，不是本專案的建議值；套用前要確認韌體與機體）。Plane 預設表改寫了預設值（`data/S1.md`）。 |
  | `Q_A_RAT_RLL_D` | 存在 | s^2/rad | D 是對「濾後誤差」微分，不是對量測值（AC_PID.cpp:256-259）。官方 Step 10：先調 D 再調 P；notch 設好後 D 常可比預設大很多。 |
  | `Q_A_RAT_PIT_P` | 存在 | s/rad | 同 `Q_A_RAT_RLL_P`（Plane 預設表改寫；以板上全表備份為準）。官方 Step 10：先 roll 後 pitch。 |
  | `Q_A_RAT_PIT_I` | 存在 | 1/rad | 同 `Q_A_RAT_RLL_I`。 |
  | `Q_A_RAT_PIT_D` | 存在 | s^2/rad | 同 `Q_A_RAT_RLL_D`。 |
  | `Q_A_RAT_YAW_P` | 存在 | s/rad | HIL 內嵌預設與函式庫預設差很多（`data/S1.md`），以板上值為準。⚠ 官方 Tuning Process 頁 Step 3 與 Step 13 給的 `YAW_P` 公式不一致，查證前不要當設定依據。 |
  | `Q_A_RAT_YAW_I` | 存在 | 1/rad | 函式庫預設（`data/S1.md`：AC_AttitudeControl_Multi.h:25-39）；官方 QAUTOTUNE 段落給過 `YAW_I` 與 `YAW_P` 的比例起點（官方文件原文：Tuning Process #using-the-qautotune-mode-to-automate-tuning，wiki commit `00305d7f49`；是官方給的比例起點，不是本專案的建議值，數字不轉錄），只在 QAUTOTUNE 結果偏高時才用。 |
  | `Q_A_RAT_YAW_D` | 存在 | s^2/rad | 函式庫預設為 0（`data/S1.md`）；官方 QuadPlane 調參頁沒有談偏航 D。 |
  | `Q_A_RAT_RLL_IMAX` | 存在 | — | 沒有單位（0–1 正規化輸出）。混控器回報飽和時，I 只准往零的方向變（AC_PID.cpp:340-351）；PIQR.Flags 的 LIMIT 位元可看（`data/S3.md`）。 |
  | `Q_M_YAW_HEADROOM` | 存在 | PWM | @Units 標 PWM，但程式乘 0.001 當成 0–1 輸出範圍的比例，作為偏航保底（`data/S1.md`：AP_MotorsMatrix.cpp:300-308）；thrust boost 時改用固定值。 |

- **官方交叉驗證**：一致（consistent）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（穩定性最重要的是 Roll/Pitch/Yaw PID；從 QSTABILIZE 調 Rate Roll/Pitch P 開始）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（Q_A_RAT_RLL_x、Q_A_RAT_PIT_x 是最重要的）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)
  - [QuadPlane Parameters #key-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#key-parameters)（`Q_A_RAT_RLL_P`、`Q_A_RAT_PIT_P` 是最關鍵的調參參數）
  - [QuadPlane Tuning Process #step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（偏航輸出過高要修機構，大型 QuadPlane 常需傾斜馬達）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)
- **驗證方式**：QSTABILIZE／QHOVER 小幅輸入測試：看 RATE.RDes 對 RATE.R、PDes 對 P、YDes 對 Y 的追隨（延遲、過衝、振盪）；看 PIQR/PIQP/PIQY 的 P、I、D 各分量與 Flags（飽和或限制）；看 RATE.ROut/POut/YOut 是否接近 ±1 與 MOTB.ThrAvMx，確認輸出沒有長時間撞到限制（`MOTB.ThLimit` 只在有啟用電流限制時當參考，`Q_M_BAT_CURR_MAX`≤0 或無電流量測時恆為 1）。
- **ASR 註記**：已對原始 ASR 核對：原句是 rate PID 沒調好就 "isn't going to fly properly"，轉述用語正確。

<a id="v6-08"></a>

#### V6-08 · [00:02:37–00:03:03](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=157s) · C VTOL rate 內迴圈 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 02:51–03:10：從理論到實作、各項的作用，進階題目用 "like" 帶出 FF、derivative FF 與 PID filters，「進階題目不只這些」的寫法有依據；內容從 02:51 開始，和條目起點 02:37 差 14 s，不改）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：rate PID 章從 PID 理論講到實作，包括各項的作用與調法；進階題目舉了 feed forward、derivative feed forward 與 PID 內的濾波器。作者沒說何時該用，也沒給數值。
- **適用條件**：作者未說明什麼時候該用 FF／`D_FF`，也沒給數值。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的 `Q_A_RAT_*` 同樣有 FF、`D_FF`、FLTT／FLTE／FLTD、NTF／NEF（PID 內的 notch 索引）、SMAX、PDMX，項目結構和 Copter 一一對應，調法概念可以移植。
- **不應直接移植**：影片沒給 FF／`D_FF` 的適用條件與數值，不能補。`D_FF` 與 FF 的大小取決於機體慣量與馬達反應，大翼展 4+1 的值不能從多旋翼經驗推。偏航軸在 874611a 清單有 `Q_A_RAT_YAW_D_FF`、FLTD、FLTE、FLTT，但懸停時大機的偏航主要靠差動扭力，效果需要另外驗證。
- **4+1 轉譯（方法層次）**：【方法】`AC_PID` 的欄位在 `Q_A_RAT_*` 完全相同，但官方對 4+1 的用法有明確差異：Step 10 說升力馬達不傾轉時，`Q_A_RAT_PIT_FF` 與 `Q_A_RAT_YAW_FF` 為 0、修正由 P/I/D 主導；FF 主導只出現在靠傾轉馬達控制的軸（尾坐、傾轉的向量偏航），Step 12 也把「對需要 FF 的軸做 autotune」列為失敗原因。所以 Copter 課程裡的 rate FF 內容，對 4+1 不是官方路線；沒有 SITL 與 log 證據前，不要把加 FF 當成調參方向（`RLL_FF` 官方沒提，推論同理）。要分清楚兩種前饋：`Q_A_RAT_*_FF` 是 PID 的 FF 項（目標×FF，另走混控器通道），`Q_A_RATE_FF_ENAB` 是輸入整形的 body-frame rate feedforward，兩者不同。濾波器部分官方有具體規則：Step 3 讓 RLL／PIT 的 FLTT、FLTD 與 `YAW_FLTT` 跟著 `INS_GYRO_FILTER` 連動，`YAW_FLTE` 依是否為向量偏航取值（4+1 屬一般 QuadPlane）。`D_FF`、NTF／NEF、PDMX 在已讀的官方 QuadPlane 頁沒有提，屬【待驗證】；SMAX 的官方參數說明是把 P+D 的 slew 限在致動器能力以內，Plane 預設表已設成非 0。【先要的證據】PIQ\* 的 FF、DFF 欄（4+1 應接近 0）、Dmod 與 SRate（SMAX 是否在壓 P／D）、Flags 的 `PD_SUM_LIMIT`。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_RAT_RLL_FF` | 存在 | s/rad | FF＝目標×FF，經 motors.set_\*\_ff() 另走混控器通道，不在 PID 的 `update_all`() 回傳值裡（`data/S1.md`：AC_AttitudeControl_Multi.cpp:473-480）。官方只明寫 `PIT_FF`、`YAW_FF` 在升力馬達不傾轉時為 0；`RLL_FF` 官方沒提【推論同理為 0，待驗證】。 |
  | `Q_A_RAT_RLL_D_FF` | 存在 | s^2/rad | 目標微分×`D_FF`，併入 FF 通道（`data/S1.md`）。已讀的官方 QuadPlane 調參頁沒有提 `D_FF`。 |
  | `Q_A_RAT_RLL_FLTT` | 存在 | Hz | 目標低通。官方 Step 3：RLL／PIT／YAW 的 FLTT 跟著 `INS_GYRO_FILTER` 連動設定。 |
  | `Q_A_RAT_RLL_FLTE` | 存在 | Hz | 誤差低通；RLL 的函式庫預設為 0（不濾）。官方 Step 3 只對 `YAW_FLTE` 給規則，沒提 RLL／`PIT_FLTE`。 |
  | `Q_A_RAT_RLL_FLTD` | 存在 | Hz | D 項低通；Plane 預設表改寫了 RLL／`PIT_FLTD`（`data/S1.md`）。官方 Step 3：跟著 `INS_GYRO_FILTER` 連動。 |
  | `Q_A_RAT_RLL_NTF` | 存在 | — | 索引到 FILTn_ 陷波器（目標先陷波再 FLTT），沒有單位；874611a 的 Range 1–8（官方 latest 頁 0–8）。填 8 時 `get_filter`() 可能回 nullptr【`data/S1.md` 推論，待驗證】。Plane 每秒依實際迴圈頻率重設這些陷波（ArduPlane/Plane.cpp:407-411）。 |
  | `Q_A_RAT_RLL_NEF` | 存在 | — | 索引到 FILTn_ 陷波器（誤差先陷波再 FLTE），注意事項同 NTF。 |
  | `Q_A_RAT_RLL_SMAX` | 存在 | — | 沒有 @Units（`data/S1.md` 推論為正規化輸出／秒）；Plane 預設表三軸都設成非 0。官方參數說明：不要超過致動器最大 slew rate 的一定比例。觸發時 Dmod 同時乘在 P 與 D（`data/S3.md`：AC_PID.cpp:278-279）。 |
  | `Q_A_RAT_RLL_PDMX` | 存在 | — | \|P+D\| 上限，沒有單位，0＝停用（AC_PID.cpp:285-295）；觸發時 PIQR.Flags 的 `PD_SUM_LIMIT` 位元會亮（`data/S3.md`）。 |
  | `Q_A_RAT_PIT_FF` | 存在 | s/rad | 官方 Step 10 與 Overview：升力馬達不傾轉（非尾坐）時 `Q_A_RAT_PIT_FF` 為 0、修正由 P/I/D 主導。FF 另走混控器通道（`data/S1.md`）。 |
  | `Q_A_RAT_PIT_D_FF` | 存在 | s^2/rad | 同 `RLL_D_FF`；官方 QuadPlane 調參頁沒有提。 |
  | `Q_A_RAT_PIT_FLTT` | 存在 | Hz | 同 `RLL_FLTT`（官方 Step 3 連動 `INS_GYRO_FILTER`）。 |
  | `Q_A_RAT_PIT_FLTE` | 存在 | Hz | 同 `RLL_FLTE`（官方沒有給規則）。 |
  | `Q_A_RAT_PIT_FLTD` | 存在 | Hz | 同 `RLL_FLTD`（Plane 預設表改寫；官方 Step 3 連動 `INS_GYRO_FILTER`）。 |
  | `Q_A_RAT_YAW_FF` | 存在 | s/rad | 官方 Step 10 與 Yaw Tuning：非尾坐、升力馬達不傾轉時 `Q_A_RAT_YAW_FF` 為 0。偏航 FF 送混控器時另乘 \_feedforward_scalar（`data/S1.md`）。 |
  | `Q_A_RAT_YAW_D_FF` | 存在 | s^2/rad | 同 `RLL_D_FF`；官方 QuadPlane 調參頁沒有提。 |
  | `Q_A_RAT_YAW_FLTT` | 存在 | Hz | YAW 的 Range 與 RLL／PIT 不同（`data/S1.md`）。官方 Step 3：跟著 `INS_GYRO_FILTER` 連動。 |
  | `Q_A_RAT_YAW_FLTE` | 存在 | Hz | 函式庫預設非 0（`data/S1.md`）。官方 Step 3：向量偏航與其他 QuadPlane 取不同值；4+1 屬「其他 QuadPlane」。 |
  | `Q_A_RAT_YAW_FLTD` | 存在 | Hz | YAW 的 Range 與 RLL／PIT 不同（`data/S1.md`）；官方 Step 3 沒有給 `YAW_FLTD` 的規則。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（RLL／PIT 的 FLTT、FLTD 與 `YAW_FLTT` 跟 `INS_GYRO_FILTER` 連動；`YAW_FLTE` 依構型取值）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（note：升力馬達不傾轉時 `PIT_FF`、`YAW_FF` 為 0，修正由 P/I/D 主導）
  - [QuadPlane Tuning Process #step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning)（對需要 FF 的軸做 autotune 是失敗原因之一）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（非尾坐時 `Q_A_RAT_PIT_FF` 為 0）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（非尾坐時 `Q_A_RAT_YAW_FF` 為 0）
  - [Plane 全參數表（latest） #q-a-rat-rll-smax-roll-slew-rate-limit](https://ardupilot.org/plane/docs/parameters.html#q-a-rat-rll-smax-roll-slew-rate-limit)
  - （`D_FF`、NTF／NEF、PDMX 不在已讀的官方 QuadPlane 調參頁）
- **驗證方式**：看 PIQR/PIQP/PIQY 的 FF、DFF 欄占總輸出的比例與 P 欄的關係（FF 夠時，P 只補誤差）；Dmod 欄看 SMAX 有沒有在壓 D 項；改 FLTT／FLTE／FLTD 前後比較 RATE.R 的高頻雜訊與 RATE.RDes→R 的延遲。
- **ASR 註記**：已對原始 ASR 核對：FF、derivative feed forward、PID filters 是作者口說的術語，不是參數名；`D_FF`、`Q_A_RAT_*` 的對應，以及 P／I／D 分項、濾波器分成目標、誤差、D 項三種，都是我們依 ArduPilot `AC_PID` 結構做的對應。

<a id="v6-09"></a>

#### V6-09 · [00:03:03–00:03:15](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=183s) · D VTOL 姿態與命令整形 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 03:10–03:22：用完全相同的方法調 angle，目標是精準維持姿態角；作者把 angle PID 和 stabilization mode 當同一件事；條目起點 03:03 差 7 s，不改）。數字標示另修：候選表 `Q_A_ACC_R_MAX` 與「4+1 轉譯」(3) 的「依起飛重比例縮小」補官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：rate 層調好之後，用同樣的方法調 angle（stabilize）控制器，目標是讓機體精準維持姿態角。
- **適用條件**：作者未說明，只說方法相同。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane VTOL 模式的姿態外迴圈是 `Q_A_ANG_*`，加上命令整形（`Q_A_INPUT_TC`、`Q_A_ACC_*_MAX`、`Q_A_RATE_FF_ENAB`）。「先 rate、後 angle」的順序與方法可以移植。
- **不應直接移植**：QuadPlane 在 VTOL 與固定翼之間有轉換，姿態目標也可能來自固定翼導航（轉換時 `Q_ASSIST` 等會介入），這是 Copter 沒有的情境，Copter 課程沒涵蓋。
- **4+1 轉譯（方法層次）**：【方法】官方對 angle 層的描述：`Q_A_ANG_RLL_P`／`PIT_P` 把期望角度轉成期望角速度交給 rate 控制器，調高更靈敏、太高會振盪、太低會遲鈍；評估方法是畫 ATT 的 DesRoll 對 Roll、DesPitch 對 Pitch（874611a 欄位名是 DesPitch）。但官方手調程序（Step 10）只調 rate 的 D／P／I，沒有「用同樣方法再調 angle P」這一步；angle P 的改變在官方流程裡來自 QAUTOTUNE（Step 12；874611a 的 QAUTOTUNE 只在 SITL）或最後的輸入整形（Step 13）。官方 Step 11 的評估：先小幅打桿再逐步加到滿桿；另外把 `Q_A_RATE_FF_ENAB` 設 0 單獨測穩定迴路，測完設回。【4+1 要注意】(1) 轉換 POSITION1 段，Q 的 angle P 會依空速內插到固定翼的時間常數（quadplane.cpp:4791-4823），懸停時調好的 angle P 在轉換中不是同一個值；(2) 轉換中的 roll 與低頭 pitch 一律夾在 `Q_A_ANGLE_MAX` 以內；(3) 大型直掛酬載的機，官方給的做法是依起飛重比例縮小 `Q_A_ACC_*_MAX`（官方文件原文：QuadPlane Tuning Process Step 13，wiki commit `00305d7f49`；是官方給的起點／公式，不是本專案的建議值；套用前要確認目標韌體版本與機體）；(4) `Q_A_ANG_LIM_TC` 在 874611a 是「為保高度而限制傾角」的時間常數，和官方 Step 13 的「手感平滑」描述不完全一致，動它之前先查證。【HIL】ATT.AEKF 為 10，姿態是 SIM 真值，真機的估測雜訊沒有反映。【先要的證據】ATT 目標對實際、RATE.\*Des 是否被 `Q_A_RATE_*_MAX` 或加速度限制截斷、ATSC（angle P 縮放）。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_A_ANG_RLL_P` | 存在 | — | 沒有 @Units（角度誤差→角速度目標）。實際使用值會乘 \_angle_P_scale（`THR_G_BOOST`、轉換 POSITION1 段的 `setup_rp_fw_angle_gains`）（`data/S1.md`）。官方：太高會振盪、太低會遲鈍；QAUTOTUNE 會把它調高，但 874611a 的 QAUTOTUNE 只編進 SITL。 |
  | `Q_A_ANG_PIT_P` | 存在 | — | 同 `Q_A_ANG_RLL_P`。 |
  | `Q_A_ANG_YAW_P` | 存在 | — | 沒有 @Units；Plane 的 Range 與 Sub 不同（`data/S1.md`）。官方 Yaw Tuning：太高航向振盪、太低可能守不住航向。 |
  | `Q_A_INPUT_TC` | 存在 | s | 874611a 標 s；Plane 的編譯預設與 Copter 不同（`data/S1.md`）。官方參數頁：數值小反應銳利、大則柔和。 |
  | `Q_A_ACC_R_MAX` | 存在 | deg/s/s | 874611a 標 deg/s/s；4.7 起由 `Q_A_ACCEL_R_MAX`（cdeg/s/s）×0.01 改名而來，4.6.3 參數檔的舊名在 874611a 不存在、依名字寫入也不會換算。角度層 `sqrt_controller` 會用到；Plane 預設表改寫（`data/S1.md`）。官方 Step 13 給的公式：大型直掛酬載的機依最小／最大起飛重比例縮小（官方文件原文，Tuning Process wiki commit `00305d7f49`；是官方給的起點／公式，不是本專案的建議值）。 |
  | `Q_A_ACC_P_MAX` | 存在 | deg/s/s | 同 `Q_A_ACC_R_MAX`。 |
  | `Q_A_ACC_Y_MAX` | 存在 | deg/s/s | 874611a 標 deg/s/s；舊名 `Q_A_ACCEL_Y_MAX` ×0.01。其餘同 `Q_A_ACC_R_MAX`。 |
  | `Q_A_RATE_FF_ENAB` | 存在 | — | 列舉 0／1，沒有單位。這是輸入整形的 body-frame rate feedforward，和 `Q_A_RAT_*_FF`（PID 的 FF 項）不是同一件事。官方 Step 11：設 0 單獨測穩定迴路，測完設回。 |
  | `Q_A_RATE_R_MAX` | 存在 | deg/s | 874611a 標 deg/s；Plane 預設表三軸都設了上限（`data/S1.md`）；roll／pitch 同時受限時以 2D 向量等比縮放。 |
  | `Q_A_RATE_P_MAX` | 存在 | deg/s | 同 `Q_A_RATE_R_MAX`。 |
  | `Q_A_RATE_Y_MAX` | 存在 | deg/s | 同 `Q_A_RATE_R_MAX`。 |
  | `Q_A_ANG_LIM_TC` | 存在 | — | 沒有 @Units。874611a 的 DisplayName 是「Angle Limit (to maintain altitude) Time Constant」（AC_AttitudeControl.cpp:89-93），是為了保住高度而限制傾角的時間常數。官方 Step 13 把它寫成手感平滑參數，兩者語意不完全一致【待驗證】。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（`Q_A_ANG_RLL_P`／`PIT_P` 的作用；用 ATT 的 DesRoll 對 Roll 評估）
  - [QuadPlane VTOL Tuning Overview #yaw-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#yaw-tuning)（`Q_A_ANG_YAW_P` 太高或太低的症狀）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（打桿評估；`Q_A_RATE_FF_ENAB` 設 0 單獨測穩定迴路，測完設回）
  - [QuadPlane Tuning Process #step-12-autotuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-12-autotuning)（QAUTOTUNE 成功會提高 angle P）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（輸入整形；酬載機依起飛重縮小 `ACC_MAX`）
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)
  - [Plane 全參數表（latest） #q-a-ang-lim-tc-angle-limit-to-maintain-altitude-time-constant](https://ardupilot.org/plane/docs/parameters.html#q-a-ang-lim-tc-angle-limit-to-maintain-altitude-time-constant)
- **驗證方式**：QSTABILIZE／QHOVER 階躍輸入：看 ATT.DesRoll 對 ATT.Roll、DesPitch 對 Pitch（QuadPlane 在 VTOL 檢視時記的是 Q 姿態控制器目標，ArduPlane/Log.cpp:14-22），再對照 RATE.RDes 確認外迴圈產生的 rate 指令有沒有被 `Q_A_RATE_*_MAX` 或加速度限制截斷。
- **ASR 註記**：已對原始 ASR 核對：作者用 angle PID 和 stabilization mode 指同一個控制器，沒有唸參數名；`Q_A_ANG_*` 等對應是我們做的。

<a id="v6-10"></a>

#### V6-10 · [00:03:15–00:03:38](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=195s) · E VTOL 垂直 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（結束時間 00:04:07 → 00:03:38：這句話在 03:36 就講完，04:07 已經到 Loiter 段（03:58 起）；作者意見（03:25–03:36：對較重的機、會換裝不同酬載的機特別重要）轉述忠實）。數字標示另修：「4+1 轉譯」(1)(3)，以及候選表 `Q_M_BAT_VOLT_MAX`／MIN 的「每芯電壓×串數」、`Q_M_THST_EXPO` 的官方上限，補官方原文標示。第一輪只對照轉述筆記（通過）。
- **作者原意（轉述）**：作者認為，定高模式的油門控制器與垂直運動調參，對較重的機、或會換裝不同酬載的機特別重要。
- **適用條件**：較重的機或酬載會變的機（作者自己的限定）；沒給數值。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的對應模式是 QHOVER（以及 QLOITER、VTOL 起降的垂直部分）。Pioneer 12S／22 吋屬於重機，若酬載（例如雲台相機）會換，hover thrust 與垂直迴圈的設定就更關鍵，這個判斷可以移植。
- **不應直接移植**：4+1 的高度只靠四顆升力馬達，前推馬達不參與垂直控制；而且轉換過程中機翼升力會逐漸接手，懸停時學到的 hover thrust 在轉換時不再適用，這是 Copter 沒有的情況。
- **4+1 轉譯（方法層次）**：【方法】酬載與重量變化對 4+1 垂直控制的影響，官方是用三個機制處理，而不是另立一章：(1) Step 7 開 hover learn，在 QHOVER 穩定懸停讓 `Q_M_THST_HOVER` 收斂，再依官方給的起點公式用它推 `Q_P_D_ACC_P`／I（見 V6-11）；(2) Step 3 要求初始調參在最靈活的構型（最輕起飛重、滿電）做；(3) Step 13 給的做法是大型直掛酬載的機依起飛重比例縮小 `Q_A_ACC_*_MAX`。電壓方面，Step 1 要求設 `Q_M_BAT_VOLT_MAX`／MIN 讓推力線性化（官方給的是每芯電壓×串數），並選對 VTOL 馬達的電池（`Q_M_BAT_IDX`）；`Q_M_THST_EXPO` 在專業機要用推力台量，沒有推力台數據時官方給了上限。（(1)(3) 的公式、Step 1 的每芯電壓×串數與 expo 上限都是官方文件原文：QuadPlane Tuning Process Step 1／7／13，wiki commit `00305d7f49`；是官方給的起點／公式／範圍，不是本專案的建議值；套用前要確認目標韌體版本與機體；數字不轉錄。）【4+1 要注意】hover learn 只在真正懸停時學（874611a 的條件包含空速遠低於 `AIRSPEED_MIN`、前推油門很低、姿態接近水平），轉換與前飛中學不到；`Q_M_THST_HOVER` 同時是高度前饋、油門混合、油門型 notch 的參考，換酬載（例如雲台）後要重新學，並重算依它推導的參數。轉換時機翼升力接手，懸停推力不再代表實際需求。【HIL】板參數快照記 `BATT_MONITOR`=0，HIL 很可能沒有電壓補償與 BAT log【推論，依 `data/S1.md` 的補償關閉條件】；電芯數與化學（LiPo、LiHV）待使用者確認。【先要的證據】不同酬載、不同電量的 QHOVER log：QTUN.ThH 與 ThO、MOTB.BatVolt／LiftMax、QTUN.DAlt 對 Alt。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_M_THST_HOVER` | 存在 | — | 沒有單位（0–1 推力）。`Q_P` 高度前饋、油門混合、油門型 notch 的參考都以它為基準（`data/S1.md`）。官方 Step 7：hover learn 收斂後，官方給的起點公式用它推 `Q_P_D_ACC_P`／I（官方原文標示見 V6-11）；學到的值偏高代表推力不足或偏航不對稱。 |
  | `Q_M_HOVER_LEARN` | 存在 | — | 列舉 0 Disabled／1 Learn／2 Learn and Save，沒有單位。QuadPlane 只在下列條件都成立時學（`data/S1.md`：quadplane.cpp:1918-1960）：已解鎖且 VTOL 飛行中、垂直速度目標為 0、前推油門很低、垂直速度小、姿態接近水平、有空速估計且遠低於 `AIRSPEED_MIN`。官方 note：姿態命令持續偏離中立太多時不學。 |
  | `Q_M_THST_EXPO` | 存在 | — | 沒有單位。官方 Step 1：專業機要用推力台量測；沒有自己的推力台數據時，官方給了一個不要超過的上限（官方文件原文，Tuning Process Step 1，wiki commit `00305d7f49`；是官方給的範圍，不是本專案的建議值；數字不轉錄）。 |
  | `Q_M_BAT_VOLT_MAX` | 存在 | V | 874611a 標 V；≤0 時補償關閉（`data/S1.md`）。官方給的公式：每芯滿電電壓×串數（LiPo；官方文件原文，Tuning Process Step 1，wiki commit `00305d7f49`；是官方給的公式，不是本專案的建議值）。電芯化學與串數待使用者確認。 |
  | `Q_M_BAT_VOLT_MIN` | 存在 | V | 874611a 標 V；執行時強制不低於 MAX 的一定比例，只改記憶體不存檔（`data/S1.md`）。官方給的公式：每芯最低電壓×串數（LiPo；官方原文標示同 `Q_M_BAT_VOLT_MAX`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane Tuning Process #step-1-battery-and-expo-settings](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-1-battery-and-expo-settings)（電壓補償範圍、`Q_M_BAT_IDX`、推力 expo；專業機用推力台）
  - [QuadPlane Tuning Process #step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)（初始調參在最靈活構型：最輕起飛重、滿電）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（`Q_M_HOVER_LEARN` 要開、懸停讓 `Q_M_THST_HOVER` 收斂，再依它設 `Q_P_D_ACC_P`／I）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（大型直掛酬載的機依起飛重比例縮小 `Q_A_ACC_*_MAX`）
  - [Plane 全參數表（latest） #q-m-hover-learn-hover-value-learning](https://ardupilot.org/plane/docs/parameters.html#q-m-hover-learn-hover-value-learning)
  - [Plane 全參數表（latest） #q-m-thst-hover-thrust-hover-value](https://ardupilot.org/plane/docs/parameters.html#q-m-thst-hover-thrust-hover-value)
  - [Plane 全參數表（latest） #q-m-bat-idx-battery-compensation-index](https://ardupilot.org/plane/docs/parameters.html#q-m-bat-idx-battery-compensation-index)
  - （官方沒有寫「對重機或酬載會變的機特別重要」這句，但用上述三個機制處理酬載與重量變化）
- **驗證方式**：同一機分別在不同酬載與不同電池電壓下懸停：看 QTUN.ThH（學到或設定的 hover throttle）與 QTUN.ThO 的差異、MOTB.BatVolt 與 MOTB.LiftMax（電壓補償），以及 QTUN.DAlt 對 Alt、DCRt 對 CRt 的追隨是否隨酬載變差。
- **ASR 註記**：已對原始 ASR 核對：作者說的是較重、可配置不同酬載的機（03:25–03:36）；「油門控制器」「垂直運動」是作者的說法，Q_ 參數名是我們對應的。

<a id="v6-11"></a>

#### V6-11 · [00:03:36–00:04:07](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=216s) · E VTOL 垂直 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（起點 00:03:15 → 00:03:36：這段內容從 03:36 開始，晚 21 s；「作者在這段沒有說教學順序」寫反了：字幕 03:36–03:58 先講把油門控制器設好、再接進階題目，然後明說之後才是垂直速度與垂直位置控制器，有明確順序；作者說的 "perfect altitude hold tune" 是推銷語，不當技術主張；適用條件改寫）。數字標示另修：「4+1 轉譯」與候選表 `Q_P_D_ACC_P`／I 的 Step 7 依 `Q_M_THST_HOVER` 取值，改寫成「官方給的起點公式是……」並補官方原文標示。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：AltHold 章先把油門控制器的基本 PID 調好，再進到 D_FF、FF 與 PID 濾波等進階題目，之後才調垂直速度與垂直位置控制器，也就是由內往外調。「油門控制器對應垂直加速度 PID」是我們依 AC_PosControl 做的對應。
- **適用條件**：作者只給章內順序（油門控制器的基本 PID → FF／D_FF／PID 濾波 → 垂直速度控制器 → 垂直位置控制器），沒有數值、具體步驟或驗收方法。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 用同一套 AC_PosControl，所以垂直串級的層次與「由內到外」調的方法可以移植。在 874611a 對應的是 `Q_P_D_ACC_*`（加速度）、`Q_P_D_VEL_*`（速度）、`Q_P_D_POS_P`（位置）。
- **不應直接移植**：名稱已改：874611a（4.8-dev）參數清單裡沒有舊的 `Q_P_ACCZ_*`、`Q_P_VELZ_*`、`Q_P_POSZ_*`，對應的是 `Q_P_D_ACC_*`、`Q_P_D_VEL_*`、`Q_P_D_POS_P`，所以照 4.6 時代的教學抄參數名會寫到不存在的名字（違反生效值契約 CLAUDE#14）。數值不能從多旋翼移植。
- **4+1 轉譯（方法層次）**：【方法】串級結構（垂直加速度 PID → 速度 → 位置）和 Copter 一樣，作者的章內順序也是由內往外（03:36–03:58）；但官方對 QuadPlane 垂直迴路的做法是「依懸停推力設定、只往下調」，不是逐項往上調：Step 7 在 hover learn 收斂後，官方給的起點公式是把 `Q_P_D_ACC_P`、`Q_P_D_ACC_I` 取成 `Q_M_THST_HOVER` 的固定比例（官方文件原文：QuadPlane Tuning Process Step 7，wiki commit `00305d7f49`；是官方給的起點公式，不是本專案的建議值；套用前要確認韌體與機體）；QHOVER 上下起伏時把 `Q_P_D_POS_P`、`Q_P_D_VEL_P` 降低；Overview 說 `Q_P_D_VEL_P` 通常不需要調、`Q_P_D_ACC_*` 不應調高、動力很強的機可以兩者同比例降低。⚠ Overview 頁給的 P:I 比例與範例數字是改名前（ACCZ 尺度）留下的，和 874611a 的尺度與預設對不上，只能保留「同比例往下調」這個方向；Step 7 的公式才是新尺度。FF、`D_FF`、PID 濾波在已讀的官方 QuadPlane 頁沒有提，屬【待驗證】。【版本】874611a 用 `Q_P_D_ACC_*`、`Q_P_D_VEL_*`、`Q_P_D_POS_P`、`Q_P_JERK_D`（官方 latest 與 4.7.1 頁的 jerk 名是 `Q_P_D_JERK`，在 874611a 不存在）；原廠 4.6.3 參數檔的 `Q_P_ACCZ_P/I/D` 要換算才對得到新名（韌體只在升級時轉換 EEPROM 舊值，GCS 依名字寫入不會代為換算）；FF、`D_FF`、PDMX 的官方說明寫要換算、程式卻是原值搬移，文件與程式不一致。【4+1】高度只靠升力馬達；轉換與固定翼段的高度控制歸 TECS 與 `Q_ASSIST`。【先要的證據】QHOVER 上下桿階躍：PIQA（D 軸向下為正）與 PSCD 逐層、QTUN.DCRt 對 CRt；改值前先有板上全表備份的現值。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_P_D_ACC_P` | 存在 | — | 874611a 沒有 @Units：誤差單位 m/s²（D 軸向下為正），輸出直接是正規化油門（`data/S2.md`）。舊名 `Q_P_ACCZ_P`，韌體升級轉換 ×0.1（AC_PosControl.cpp:1879-1891），但用 GCS 依名字寫 4.6.3 參數檔時不會換算。官方 Step 7 給的起點公式是依 `Q_M_THST_HOVER` 的比例取值（官方文件原文，Tuning Process wiki commit `00305d7f49`；是官方給的起點公式，不是本專案的建議值；套用前要確認韌體與機體）。 |
  | `Q_P_D_ACC_I` | 存在 | — | 同 `Q_P_D_ACC_P`（舊名 `ACCZ_I`，×0.1）；官方 Step 7 的起點公式同樣依 `Q_M_THST_HOVER` 的比例取值（官方原文標示同 `Q_P_D_ACC_P`）。 |
  | `Q_P_D_ACC_D` | 存在 | — | 舊名 `ACCZ_D`，×0.1；Plane 預設為 0（`data/S2.md`）。 |
  | `Q_P_D_ACC_FF` | 存在 | — | ⚠ 官方說明寫從 4.6 升級要 ×0.1，但 874611a 的轉換碼是原值搬移（`data/S2.md` 陷阱 G1）；目前兩機為 0，不受影響。 |
  | `Q_P_D_ACC_D_FF` | 存在 | — | ⚠ 同 G1：說明寫 ×0.1，程式原值搬移（AC_PosControl.cpp:1840）。官方 QuadPlane 調參頁沒有提垂直 `D_FF`。 |
  | `Q_P_D_ACC_IMAX` | 存在 | d%（`var_info` 標示；實際值是 0–1 正規化油門，見 notes） | @Units 標 d%，實際數值是 0–1 的正規化油門（`data/S2.md` 陷阱 G2）；舊名 `ACCZ_IMAX` ×0.001；懸停油門高於它時執行期會自動提高（不寫回參數）。 |
  | `Q_P_D_ACC_FLTT` | 存在 | Hz | 874611a 標 Hz；0＝關。>0 時會連帶夾住 `Q_P_JERK_D`（`data/S2.md`）。 |
  | `Q_P_D_ACC_FLTE` | 存在 | Hz | 874611a 標 Hz；Plane 分支有預設值；也會夾住 `Q_P_JERK_D`（AC_PosControl.cpp:817-818）。 |
  | `Q_P_D_ACC_FLTD` | 存在 | Hz | 874611a 標 Hz；預設 0（關）。 |
  | `Q_P_D_ACC_SMAX` | 存在 | — | 沒有 @Units；舊名 `ACCZ_SMAX` 原值搬移，舊版輸出縮放不同時物理意義可能改變【`data/S2.md` 推論】。 |
  | `Q_P_D_VEL_P` | 存在 | — | 沒有 @Units；舊名 `Q_P_VELZ_P`（原值搬移）。官方 Overview：通常不需要調；Step 7：QHOVER 上下起伏時和 `Q_P_D_POS_P` 一起降低。 |
  | `Q_P_D_VEL_I` | 存在 | — | 沒有 @Units；舊名 `VELZ_I`（原值搬移）。官方調參頁沒有提。 |
  | `Q_P_D_VEL_D` | 存在 | — | 沒有 @Units；舊名 `VELZ_D`（原值搬移）。官方調參頁沒有提。 |
  | `Q_P_D_VEL_FF` | 存在 | — | 沒有 @Units；舊名 `VELZ_FF`（原值搬移）。官方調參頁沒有提。 |
  | `Q_P_D_POS_P` | 存在 | — | 沒有 @Units（物理意義 1/s【`data/S2.md` 推論】）；說明寫 Previously `_POSZ_P`，同 index 改名、數值沿用。官方 Overview 頁仍寫舊名 `Q_P_POSZ_P`，在 874611a 要用本名。 |
  | `Q_P_JERK_D` | 存在 | m/s/s/s | 874611a 標 m/s/s/s。⚠ 官方 latest 與 4.7.1 參數頁叫 `Q_P_D_JERK`，874611a 叫 `Q_P_JERK_D`（AC_PosControl.cpp:145）；用官方名字寫入會失敗（CLAUDE#14）。執行時還會被 `Q_P_D_ACC` 的濾波器夾住（`data/S2.md`）。 |
  | `Q_PILOT_ACCEL_Z` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `Q_ACCEL_Z` ×0.01（4.5 改名，`data/S2.md`）。飛手控制高度時用的垂直加速度。 |
  | `Q_PILOT_SPD_UP` | 存在 | m/s | 874611a 標 m/s；舊名 `Q_VELZ_MAX` ×0.01（`data/S2.md`）。 |
  | `Q_PILOT_SPD_DN` | 存在 | m/s | 874611a 標 m/s；舊名 `Q_VELZ_MAX_DN` ×0.01（`data/S2.md`）。官方參數頁：0 時沿用 `Q_PILOT_SPD_UP`。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #altitude-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#altitude-tuning)（`Q_P_POSZ_P` 的作用；`Q_P_D_VEL_P` 通常不需要調；`Q_P_D_ACC_*` 不應調高）
  - [QuadPlane Tuning Process #step-7-test-qhover](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-7-test-qhover)（依 `Q_M_THST_HOVER` 設 `Q_P_D_ACC_P`／I；上下起伏時降低 `Q_P_D_POS_P`、`Q_P_D_VEL_P`；4.6 以前的舊名與 10 倍尺度）
  - [Plane 全參數表（latest） #q-p-d-acc-p-acceleration-vertical-controller-p-gain](https://ardupilot.org/plane/docs/parameters.html#q-p-d-acc-p-acceleration-vertical-controller-p-gain)（從 4.6 升級的換算說明）
  - [Plane 全參數表（latest） #q-p-d-jerk-jerk-limit-for-the-vertical-kinematic-input-shaping](https://ardupilot.org/plane/docs/parameters.html#q-p-d-jerk-jerk-limit-for-the-vertical-kinematic-input-shaping)（官方名稱與 874611a 不同）
- **驗證方式**：QHOVER 上下桿階躍：PIQA（垂直加速度 PID）的 Tar 對 Act 與 P/I/D/FF/DFF 分量；PSCD 的 TAD 對 AD（加速度）、TVD 對 VD（速度）、TPD 對 PD（位置）逐層看；QTUN.DCRt 對 CRt。注意 PSCD 是 NED 的 Down 軸，符號和 QTUN 的 climb rate 相反。
- **ASR 註記**：已對原始 ASR 核對：FF、derivative feed forward、PID filters 是作者口說的術語，不是參數名；「油門控制器」對應垂直加速度 PID、Copter 的 `PSC_ACCZ_*` 對應 874611a 的 `Q_P_D_ACC_*`，都是我們核對參數清單後做的對應。作者說的 "perfect altitude hold tune" 是推銷語，不當技術主張。

<a id="v6-12"></a>

#### V6-12 · [00:04:07–00:04:19](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=247s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 03:58–04:22：飛手操控下的定點、loiter 參數、試飛技巧、水平速度與位置控制器，轉述忠實；條目起點 04:07 比字幕晚 9 s，不改；試飛技巧只提到名稱，內容不在本片；手感／速度／煞車是我們的分類，條目已照實標明）。數字標示另修：「4+1 轉譯」與候選表 `Q_FWD_THR_GAIN` 的官方公式補官方原文標示。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：Loiter 章談飛手操控下定點（position hold）時機體怎麼移動，內容有：怎麼調各項 loiter 參數讓行為符合需求、試飛技巧，以及水平速度與位置控制器的正確調法。具體內容不在本片。
- **適用條件**：作者未說明具體試飛動作或數值。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：QuadPlane 的 QLOITER 同樣是 AC_Loiter 加 AC_PosControl 的水平串級，參數分 `Q_LOIT_*`（手感與煞車）與 `Q_P_NE_*`（速度、位置）兩組。「先分清楚是手感參數還是控制器增益」的調法可以移植。
- **不應直接移植**：874611a 的 Loiter 參數已改名、改單位：`Q_LOIT_SPEED_MS`、`Q_LOIT_ACC_MAX_M`、`Q_LOIT_BRK_ACC_M`、`Q_LOIT_BRK_JRK_M`（帶 \_MS／\_M 後綴，不是 cm），`Q_P_NE_*` 取代 `Q_P_VELXY_*`／`POSXY_*`。4+1 還可以用 `Q_FWD_THR_USE`／`Q_FWD_THR_GAIN` 讓前推馬達分擔前向位置控制、`Q_LOIT_ANG_MAX` 限傾角，這些 Copter 沒有。大翼展機在懸停時的側風阻力也遠大於多旋翼。
- **4+1 轉譯（方法層次）**：【方法】官方對 QLOITER 的立場是「通常不需要調」：Overview 寫 QLOITER 常常不需要調；Loiter Tuning 一節說只要 roll/pitch 調好、GPS 與羅盤設定良好、振動可接受，Loiter 就不太需要調。所以 4+1 的轉譯是先用 log 確認這三個前提，前提都成立還有問題才動控制器增益（`Q_P_NE_*`）；`Q_LOIT_*` 與 `Q_P_JERK_NE` 在官方 Step 13 列為決定手感的輸入整形參數，改它們只該改變目標軌跡。【4+1 特有】`Q_FWD_THR_USE` 讓前推馬達取代前傾產生前向力（官方：啟用時 `Q_VFWD_GAIN` 設 0、尾坐不可用），`Q_FWD_THR_GAIN` 官方給的公式是依全重與前推推力的比設定（官方文件原文：Plane 全參數表 latest 參數頁，由原始碼自動產生、沒有 wiki commit，以 2026-10-26 擷取的頁為準；是官方給的公式，不是本專案的建議值；兩機的前推推力數據目前沒有）；`Q_BCK_PIT_LIM` 只在 `Q_FWD_THR_USE` 開啟時限制後仰；機翼面積大，有風懸停時的阻力與風標效應遠大於多旋翼（874611a 另有 `Q_WVANE_*` 群組）。【版本】`Q_LOIT_*` 已改成 m、m/s 單位並加後綴，`Q_P_NE_*` 取代 `Q_P_VELXY_*`／`POSXY_*`，jerk 名在 874611a 是 `Q_P_JERK_NE`；Plane 預設表的 `Q_LOIT_BRK_JRK_M` 低於 @Range 下限。【HIL】EKF 用 SIM 真值，HIL 上的 loiter 表現沒有 GPS 雜訊與羅盤干擾，不能代表真機。【先要的證據】QLOITER 打桿放桿 log：PSCN／PSCE、PIDN／PIDE、VIBE、GPS 品質；啟用 `Q_FWD_THR_USE` 前後的 RCOU 前推通道。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_LOIT_SPEED_MS` | 存在 | m/s | 874611a 標 m/s；舊名 `Q_LOIT_SPEED`（cm/s）×0.01；Plane 預設表改寫（`data/S2.md`）。官方 Step 13 列為輸入整形（手感）參數。 |
  | `Q_LOIT_ACC_MAX_M` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 ×0.01；執行時夾在 `Q_A_ANGLE_MAX` 對應的加速度以內（`data/S2.md`）。 |
  | `Q_LOIT_BRK_ACC_M` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `Q_LOIT_BRK_ACCEL` ×0.01；Plane 預設表改寫。 |
  | `Q_LOIT_BRK_DELAY` | 存在 | s | 874611a 標 s；index 未改名。 |
  | `Q_LOIT_BRK_JRK_M` | 存在 | m/s/s/s | 874611a 標 m/s/s/s；舊名 `Q_LOIT_BRK_JERK` ×0.01。⚠ Plane 預設表的值低於 @Range 下限（`data/S2.md` 陷阱 G6）。 |
  | `Q_LOIT_ANG_MAX` | 存在 | deg | 874611a 標 deg；0＝取 `Q_P_ANGLE_MAX`／`Q_A_ANGLE_MAX` 的一個比例（官方參數頁）。Plane 預設表改寫（`data/S2.md`）。 |
  | `Q_LOIT_OPTIONS` | 存在 | — | 沒有單位；bit0 協調轉彎（預設開）；874611a 有、4.6.3 沒有（`data/S2.md`）。 |
  | `Q_P_NE_VEL_P` | 存在 | — | 沒有 @Units；`AC_PID_2D`：輸入 m/s、輸出水平加速度 m/s²，再轉成傾角；舊名 `Q_P_VELXY_P`（原值搬移）（`data/S2.md`）。 |
  | `Q_P_NE_VEL_I` | 存在 | — | 沒有 @Units；舊名 `VELXY_I`（原值搬移）。 |
  | `Q_P_NE_VEL_D` | 存在 | — | 沒有 @Units；舊名 `VELXY_D`（原值搬移）。 |
  | `Q_P_NE_VEL_FF` | 存在 | — | 沒有 @Units；舊名 `VELXY_FF`；建構子預設為 0，低於 @Range 下限（`data/S2.md`）。 |
  | `Q_P_NE_VEL_IMAX` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `VELXY_IMAX` ×0.01（AC_PosControl.cpp:1900、1908）。 |
  | `Q_P_NE_POS_P` | 存在 | — | 沒有 @Units（1/s【`data/S2.md` 推論】）；舊名 `Q_P_POSXY_P`，同 index 改名。 |
  | `Q_P_JERK_NE` | 存在 | m/s/s/s | 874611a 標 m/s/s/s。⚠ 官方 latest 與 4.7.1 參數頁叫 `Q_P_NE_JERK`，874611a 是 `Q_P_JERK_NE`（AC_PosControl.cpp:136）；Plane 預設表改寫（`data/S2.md`）。 |
  | `Q_FWD_THR_USE` | 存在 | — | 列舉 0 Off／1 所有位置控制 Q 模式／2 除 QAUTOTUNE、QACRO 外所有 Q 模式，沒有單位。官方：啟用時把 `Q_VFWD_GAIN` 設 0、尾坐不可用；`Q_BCK_PIT_LIM` 只在本參數為 1 或 2 時套用。 |
  | `Q_FWD_THR_GAIN` | 存在 | — | 沒有單位；前推油門＝GAIN×tan(前傾角) 再夾上限（`data/S2.md`）。官方給的公式：有獨立前推馬達的機依全重與前推最大合推力的比設定（官方文件原文：Plane 全參數表 latest 參數頁，沒有 wiki commit，以 2026-10-26 擷取的頁為準；是官方給的公式，不是本專案的建議值）；兩機前推推力數據目前沒有。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（QLOITER 常常不需要調）
  - [QuadPlane VTOL Tuning Overview #loiter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#loiter-tuning)（roll/pitch 調好、GPS 與羅盤良好、振動可接受時，Loiter 不太需要調）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（`Q_LOIT_*`、`Q_P_NE_JERK` 列為輸入整形參數）
  - [QuadPlane Parameters #attitude-limiting-parameters](https://ardupilot.org/plane/docs/quadplane-parameters.html#attitude-limiting-parameters)（`Q_BCK_PIT_LIM` 只在 `Q_FWD_THR_USE` 為 1 或 2 時套用）
  - [Plane 全參數表（latest） #q-fwd-thr-use-q-mode-forward-throttle-use](https://ardupilot.org/plane/docs/parameters.html#q-fwd-thr-use-q-mode-forward-throttle-use)
  - [Plane 全參數表（latest） #q-fwd-thr-gain-q-mode-fwd-throttle-gain](https://ardupilot.org/plane/docs/parameters.html#q-fwd-thr-gain-q-mode-fwd-throttle-gain)（獨立前推馬達的設定方式）
  - [Plane 全參數表（latest） #q-vfwd-gain-forward-velocity-hold-gain](https://ardupilot.org/plane/docs/parameters.html#q-vfwd-gain-forward-velocity-hold-gain)（已不建議使用）
  - [Plane 全參數表（latest） #q-p-ne-jerk-jerk-limit-for-the-horizontal-kinematic-input-shaping](https://ardupilot.org/plane/docs/parameters.html#q-p-ne-jerk-jerk-limit-for-the-horizontal-kinematic-input-shaping)（官方名稱與 874611a 不同）
- **驗證方式**：QLOITER 打桿後放桿：看 PSCN/PSCE 的 TVN 對 VN、TPN 對 PN（煞車距離與過衝）；PIDN/PIDE（水平速度 PID，ArduPlane/Log.cpp:40-43）的各分量；有風時看 RCOU 的前推通道與 `Q_FWD_THR_USE` 是否介入。換掉 `Q_LOIT_*` 只該改變手感（目標軌跡），不該改變追隨誤差。
- **ASR 註記**：已對原始 ASR 核對：試飛技巧只提到名稱，內容不在本片；手感／速度／煞車的分類是我們做的。

<a id="v6-13"></a>

#### V6-13 · [00:04:19–00:04:46](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=259s) · F VTOL 水平（Loiter／航點） · 作者陳述

- **證據層級**：作者明確說明、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——通過（字幕 04:22–04:50：把 loiter 學到的套到航點導航、kinematic settings、水平與垂直運動學，轉述正確；先前漏了作者強調的「依應用需求」調運動學，已放進作者原意，不影響原轉述的忠實度；條目起點 04:19 差 3 s，不改）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：Loiter 調好之後，把結果延伸到自主航點導航：介紹航點導航控制器與運動學（kinematic）設定，並依應用需求調整水平與垂直運動學。作者沒說是哪些量，也沒給數值。
- **適用條件**：作者未說明數值。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「控制器增益先在 loiter 調好，航點階段只動運動學限制」這個分工可以移植到 QuadPlane 用 `Q_WP_*` 的場合。
- **不應直接移植**：QuadPlane 的一般 AUTO 航點是用固定翼導航飛的（G 領域），Copter 式的 `wp_nav`（`Q_WP_*`）只在 AUTO 處於 VTOL 狀態的 `NAV_WAYPOINT` 時才接手（874611a quadplane.cpp:3329-3358 的 default 分支走 `waypoint_controller`）。VTOL 起飛、降落接近與 QRTL 也會用 `Q_WP_SPD_UP`／DN 等預設速度（quadplane.cpp:1282-1283、3233）。所以 Copter 航點章的大部分內容只適用 4+1 的 VTOL 段，不適用巡航航段。
- **4+1 轉譯（方法層次）**：【方法】官方 Overview 把 Auto 模式的航點導航放在最後調，但沒有 QuadPlane 的細節。4+1 要先分清楚哪一段會用到 `Q_WP_*`：874611a 的 AUTO 只有在 VTOL 狀態下的一般航點（`NAV_WAYPOINT` 等走 default 分支）才用 Copter 式的 `waypoint_controller`；VTOL 起飛、降落用自己的控制器，但爬升與下降速度會參考 `Q_WP_SPD_UP`／DN；VTOL 模式下的航點到達半徑改用 `Q_WP_RADIUS_M`。固定翼巡航航段完全不用 `Q_WP_*`，歸固定翼導航與 TECS。所以 Copter 航點章的內容只對 VTOL 段有參考價值。「控制器增益先在 loiter 調好、航點段只動運動學限制」是合理的分工，但作者並沒有說航點段不再動增益。【版本】`Q_WP_*` 已改成 m、m/s 單位與新名（`Q_WP_SPD`、`Q_WP_ACC`、`Q_WP_RADIUS_M` 等），jerk 名在 874611a 是 `Q_P_JERK_NE`、`Q_P_JERK_D`；Plane 預設表改寫了 `Q_WP_SPD` 與 `Q_WP_ACC`。【先要的證據】SITL 任務中 VTOL 段的 PSCN／PSCE／PSCD 與 QTUN 爬升率是否被 `Q_WP_*` 限住；固定翼段的 NTUN、CTUN 不受影響。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_WP_SPD` | 存在 | m/s | 874611a 標 m/s；舊名 `Q_WP_SPEED` ×0.01；Plane 預設表改寫；QuadPlane 多處拿它當參考速度（`data/S2.md`）。 |
  | `Q_WP_SPD_UP` | 存在 | m/s | 874611a 標 m/s；舊名 ×0.01。QuadPlane 也拿它當轉換、QRTL 的爬升速度與 assist 爬升率上限（`data/S2.md`）。 |
  | `Q_WP_SPD_DN` | 存在 | m/s | 874611a 標 m/s；舊名 ×0.01。VTOL 降落在 `Q_LAND_FINAL_ALT` 以上時，下降率從它內插到 `Q_LAND_FINAL_SPD`（quadplane.cpp:1282-1285）。 |
  | `Q_WP_ACC` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `Q_WP_ACCEL` ×0.01；Plane 預設表改寫。 |
  | `Q_WP_ACC_Z` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `Q_WP_ACCEL_Z` ×0.01。 |
  | `Q_WP_ACC_CNR` | 存在 | m/s/s | 874611a 標 m/s/s；舊名 `Q_WP_ACCEL_C` ×0.01；0 時依 `Q_WP_ACC` 推算（官方參數頁）。 |
  | `Q_WP_JERK` | 存在 | m/s/s/s | 874611a 標 m/s/s/s；index 未改名。 |
  | `Q_WP_RADIUS_M` | 存在 | m | 874611a 標 m；舊名 `Q_WP_RADIUS`（cm）×0.01。VTOL 模式下 Plane::`get_wp_radius`() 改回傳本值，固定翼時用 `WP_RADIUS`（`data/S2.md` 陷阱 G16）。 |
  | `Q_P_JERK_NE` | 存在 | m/s/s/s | 874611a 標 m/s/s/s。⚠ 官方 latest 與 4.7.1 參數頁叫 `Q_P_NE_JERK`，874611a 是 `Q_P_JERK_NE`（AC_PosControl.cpp:136）；Plane 預設表改寫（`data/S2.md`）。 |
  | `Q_P_JERK_D` | 存在 | m/s/s/s | 874611a 標 m/s/s/s。⚠ 官方 latest 與 4.7.1 參數頁叫 `Q_P_D_JERK`，874611a 叫 `Q_P_JERK_D`（AC_PosControl.cpp:145）；用官方名字寫入會失敗（CLAUDE#14）。執行時還會被 `Q_P_D_ACC` 的濾波器夾住（`data/S2.md`）。 |

- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（最後調 Auto 模式的航點導航表現；建議語氣，沒有細節）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（列出 `Q_P_NE_JERK`、`Q_P_D_JERK`；874611a 名稱不同）
  - [Plane 全參數表（latest） #q-wp-spd-waypoint-horizontal-speed-target](https://ardupilot.org/plane/docs/parameters.html#q-wp-spd-waypoint-horizontal-speed-target)
  - [Plane 全參數表（latest） #q-wp-radius-m-waypoint-radius](https://ardupilot.org/plane/docs/parameters.html#q-wp-radius-m-waypoint-radius)
  - （官方已讀頁面沒有 QuadPlane 航點運動學調參的步驟）
- **驗證方式**：SITL 任務：`DO_VTOL_TRANSITION` 切到 VTOL 後飛 `NAV_WAYPOINT`，再接 VTOL 降落。看 PSCN/PSCE/PSCD 目標對實際，以及 QTUN.DCRt 對 CRt 是否被 `Q_WP_SPD_UP`／DN 限住；另外確認固定翼航段的 CTUN／NTUN 不受 `Q_WP_*` 改動影響。
- **ASR 註記**：已對原始 ASR 核對：原字幕是 kinematic settings（運動學設定）；作者沒說是哪些量，「速度、加速度、jerk 上限」是我們依 ArduPilot `wp_nav` 參數推定的。

<a id="v6-14"></a>

#### V6-14 · [00:04:46–00:05:00](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=286s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（04:48–05:00 的總結句轉述正確；但「作者口述沒有逐項唸出」不對：02:10–04:25 每章開頭都用 "Once ... is tuned, we move on to" 這類話明確口述順序，而且第一步排在首次試飛之後，順序依據的時間範圍其實是 00:02:10–00:04:25；適用條件改寫；官方對照仍是衝突，但撤掉「影片把濾波排在任何試飛之前」的讀法；條目起點 04:46 和字幕 04:48 差 2 s，不改）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者把課程排成由最底層控制器往上，並口述各章怎麼銜接：上一層調好才進下一層。首次試飛之後的順序是陀螺濾波 → rate PID → angle → AltHold → Loiter → 自主航點導航，完成後涵蓋所有相關調參參數；作者沒給各步的驗收標準。
- **適用條件**：ArduCopter 多旋翼課程；各章用「上一層調好再進下一層」銜接，但作者沒給各步的驗收標準，也沒說改了內層後要不要重測外層。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕可移植的只有「內層先穩定、再往外層」原則；實際排列照官方 Step 1–13（QHOVER 懸停學習與垂直加速度環初設排在 notch 與 rate 細調之前，命令整形放最後，見「4+1 轉譯」欄）。影片的順序（首次試飛之後：濾波 → rate → angle → 垂直 → 水平 → 航點，作者逐章口述）只當課程架構，不當 4+1 的執行順序。
- **不應直接移植**：這個順序只到多旋翼為止。4+1 還有固定翼控制（G：`RLL_RATE_*`／`PTCH_RATE_*`、TECS 等）與轉換（H：`Q_TRANSITION_MS`、`Q_ASSIST_*` 等），這些在 Copter 課程完全沒有，要另外排進順序。依 CLAUDE#12，每一步都是 SITL 先、HIL 逐項當次同意；而濾波那一步只能用真機資料（見 V6-05）。
- **4+1 轉譯（方法層次）**：【兩種順序，適用條件不同，不能混成一個】(a) 影片：ArduCopter 課程的順序，作者在 02:10–04:25 逐章口述（每章用「上一層調好再進下一層」銜接），04:48–05:00 總結為由最底層控制器往上：首次試飛（logging 設好）之後，濾波 → rate → angle → 垂直 → 水平 → 航點；作者沒給各步的驗收標準，也沒說改了內層後要不要重測外層。(b) 官方 QuadPlane Tuning Process：準備（Step 1–4：電池與推力 expo、馬達端點、依槳徑設 INS 低通、PID 濾波與角加速度上限、首飛準備）→ 首飛與初步穩定調參（Step 5–6）→ QHOVER 測試、hover learn、依懸停推力設 `Q_P_D_ACC`（Step 7）→ 偏航不對稱檢查（Step 8）→ harmonic notch（Step 9，要先能無振盪懸停）→ roll/pitch 手調（Step 10，官方要求先確認前面步驟與 notch 都完成）→ 評估是否可以轉換飛行或 autotune（Step 11）→ autotune（Step 12）→ 輸入整形（Step 13：角加速度上限、角度限制、`Q_LOIT_*`、jerk）。兩者的粗略分層一致（官方 Overview 也是 rate → QHOVER → QLOITER → Auto），細節順序不同：官方沒有把 angle 單獨列成一步（angle P 的改變來自 QAUTOTUNE 或最後的輸入整形，見 V6-09）、把 QHOVER 垂直設定放在 rate 細調之前、命令整形放到最後。濾波的時序反而接近：作者的濾波排在首次試飛之後、要用飛行資料，官方的 notch 也要先有懸停 log 才設（官方另把低通起點放在首飛前，見 V6-05）；所以「影片把濾波排在任何試飛之前」的讀法不成立。影片式的排列「濾波 → `Q_A_RAT` → `Q_A_ANG`／命令整形 → QHOVER 垂直 …」與官方步驟衝突（「對 QuadPlane 可移植」欄因此只留「內層先穩定」原則）。【4+1 的作法】以官方 Step 1–13 為準，影片順序只當成課程架構。官方 Step 11 的目的之一就是判斷是否夠穩可以做轉換飛行；轉換（`Q_TRANSITION_MS`、`Q_ASSIST_*`、`AIRSPEED_MIN`）與固定翼控制（`RLL_RATE_*`、`PTCH_RATE_*`、TECS）要排在 VTOL 調參通過之後另外排進順序，Copter 課程沒有這兩段。【本專案】每一步 SITL 先、HIL 逐項當次同意（CLAUDE#12）；濾波結論只能用真機資料（見 V6-05）。【先要的證據】每一步留一份同樣動作的 log；改了內層要重測外層。
- **候選 QuadPlane 參數（874611a）**：

  | 參數 | 874611a | 單位（874611a） | 依據與註記 |
  |---|---|---|---|
  | `Q_TRANSITION_MS` | 存在 | ms | 874611a 標 ms；達 `AIRSPEED_MIN` 後 VTOL 油門在這段時間內線性降到接近 0，程式另有上下限夾值（`data/S2.md`：quadplane.cpp:1629、1647-1659）。官方 Transitions 頁有說明。 |
  | `Q_ASSIST_SPEED` | 存在 | m/s | 874611a 標 m/s；設 0 會 PreArm 失敗、設負值關掉 speed／angle／alt 三種輔助（`data/S2.md`）。只要在 assist，前轉換就停在 `AIRSPEED_WAIT`；`Q_ASSIST_SPEED` 高於 `AIRSPEED_MIN` 時實際轉換空速會變成 `Q_ASSIST_SPEED`【`data/S2.md` 陷阱 G11 推論，待 SITL 驗證；Hero 板層正是這種設定】。 |
  | `Q_ASSIST_ANGLE` | 存在 | deg | 874611a 標 deg；只在 `Q_ASSIST_SPEED`>0 時有效（`data/S2.md`）。 |
  | `Q_ASSIST_ALT` | 存在 | m | 874611a 標 m；VTOL 馬達沒轉時掉到此高度以下觸發；AGL 來源依官方參數頁的順序（`data/S2.md`）。 |

- **官方交叉驗證**：衝突（conflict）
  - [QuadPlane VTOL Tuning Overview #overview](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#overview)（粗略順序：QSTABILIZE 調 rate P → QHOVER 高度 → QLOITER → Auto 航點；建議語氣）
  - [QuadPlane Tuning Process #setting-the-aircraft-up-to-be-ready-for-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#setting-the-aircraft-up-to-be-ready-for-tuning)（Step 1–4 準備）
  - [QuadPlane Tuning Process #tuning-process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#tuning-process)（Step 5–13）
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（QHOVER 無振盪之後才做 notch）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（手調前要先完成前面所有步驟與 notch）
  - [QuadPlane Tuning Process #step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)（判斷是否夠穩可以做轉換飛行或 autotune）
  - [QuadPlane Tuning Process #step-13-setting-the-input-shaping-parameters](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-13-setting-the-input-shaping-parameters)（輸入整形放在最後）
  - [QuadPlane Transitions #transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html#transitions)
- **驗證方式**：每完成一層，用同一套試飛動作各留一份 log，確認下一層開始前這一層的指標已經穩定：濾波看 VIBE／ISBD、rate 看 RATE.\*Des 對實際與 PIQ\*、angle 看 ATT、垂直看 PIQA／PSCD／QTUN、水平看 PSCN／PSCE／PIDN／PIDE。之後如果改了內層，外層要重測。
- **ASR 註記**：已對原始 ASR 核對：順序是作者在 02:10–04:25 逐章口述的（每章用 "Once ... is tuned, we move on to" 這類話銜接），04:48–05:00 再總結為從最底層控制器往上；作者沒給各步的驗收標準。

<a id="v6-15"></a>

#### V6-15 · [00:05:00–00:05:52](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=300s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者陳述

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（字幕 05:03–05:54 和作者原意一致；"RG Pilot Web Tools" 是 ArduPilot Web Tools 的 ASR 誤聽，作者沒講是哪個子工具。問題在「對 QuadPlane 可移植」欄把作者沒說的「以 log 判讀為主」算到作者頭上，和作者原意欄自己的否認矛盾，改成「用 log 對照學習內容、用 Mission Planner／Web Tools 開 log」；「4+1 轉譯」的「官方同樣以 log 判讀為核心」也拿掉「同樣」；條目起點 05:00 差 3 s，不改）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：每堂課是 2–5 分鐘影片加文字摘要；部分課附可下載的 log，可以用 Mission Planner 或 ArduPilot Web Tools 打開對照，也可以用自己的 log。本片沒有 log 判讀示範。
- **適用條件**：作者未說明用哪些 Web Tools 工具或看哪些訊息（影片畫面無法取得）。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「用 log 對照學習內容、用 Mission Planner／ArduPilot Web Tools 開 log」這個做法可以移植。這兩個工具都能讀 ArduPlane 的 .bin log，QuadPlane 的 PIQ\*、QTUN、PSC\*、ISBD 也看得到。
- **不應直接移植**：課程附的範例 log 是多旋翼的，訊息名稱與 QuadPlane 不同（Copter 是 PIDR/PIDP/PIDY，QuadPlane VTOL 是 PIQR/PIQP/PIQY/PIQA；Plane 的 PIDR/PIDP 是固定翼控制器），不能直接拿來對照。本專案是離線顧問，Web Tools 在瀏覽器上的離線可用性待驗證。
- **4+1 轉譯（方法層次）**：【方法】官方 QuadPlane 調參以 DataFlash log 判讀為核心（這是官方的做法，作者沒說他的課以 log 判讀為主）：Overview 頁建議畫 ATT 的 DesRoll 對 Roll、DesPitch 對 Pitch；Step 8 用 RATE.YOut 判斷偏航不對稱；Step 9 用 batch log 決定 notch；Step 10 要求用 RATE、PIQR、PIQP 找隱藏振盪。官方已讀頁面沒有指定看 log 的工具。轉譯到 4+1 時要對好訊息名與單位：VTOL 角速度 PID 是 PIQR／PIQP／PIQY、垂直加速度 PID 是 PIQA；Plane 的 PIDR／PIDP 是固定翼控制器，在 Q 模式中可能是停住的值；PIQ\* 的欄位沒有單位標記（Tar／Act 是 rad/s），RATE 是 deg/s 且頻率不同；PIQA 與 RATE.A 正負號相反；874611a 的 RATE.ADes／A 的 FMTU 單位標錯（`data/S3.md`）。Copter 範例 log 的訊息名和 QuadPlane 不同，不能直接對照。【本專案】離線顧問要能在無網路時讀 .bin；Web Tools 的離線可用性待驗證。【先要的證據】一份 SITL QuadPlane log 在選定工具中能正確讀出 PIQ\*、RATE、QTUN、PSC\*、ISBH/ISBD，而且單位與正負號標註正確。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：部分涵蓋／條件不同（partial）
  - [QuadPlane VTOL Tuning Overview #roll-pitch-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#roll-pitch-tuning)（畫 dataflash log 的 ATT DesRoll 對 Roll 客觀評估）
  - [QuadPlane Tuning Process #step-8-yaw-bias](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-8-yaw-bias)（看 RATE.YOut）
  - [QuadPlane Tuning Process #step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)（batch／FFT log）
  - [QuadPlane Tuning Process #step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)（用 RATE、PIQR、PIQP 找隱藏振盪）
  - （官方已讀頁面沒有指定看 log 的工具；Mission Planner 只出現在馬達測試）
- **驗證方式**：拿一份 SITL 的 QuadPlane log，分別在 Mission Planner 與 ArduPilot Web Tools 打開，確認 PIQR/PIQP/PIQY/PIQA、QTUN、RATE、PSCD/PSCN/PSCE、ISBH/ISBD 都能讀出與畫圖；另外確認工具不會把 Plane 的 PIDR／PIDP 誤當成 VTOL rate 迴路。
- **ASR 註記**：已對原始 ASR 核對："RG Pilot Web Tools" 是 ArduPilot Web Tools 的 ASR 誤聽；作者沒提 filter review、PID review 等子工具。

<a id="v6-16"></a>

#### V6-16 · [00:07:42–00:09:17](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=462s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、本專案工程建議
- **字幕核對**：第二輪（2026-10-26）：在瀏覽器頁內對原始 ASR 字幕逐條比對（字幕未存檔）——已修正（字幕 07:39–09:12 的作者原意轉述忠實；但「對 QuadPlane 可移植」欄說兩機「屬於作者說需要深入調參的那一類」說過頭——作者只說這門課適合他們，沒說他們需要深入調參，改成「屬於作者課程鎖定的對象」；作者原意補上 09:01–09:12 說基本通用建議可能不夠處理特別難調的機或特殊應用；條目起點 07:42 和字幕 07:39 差 3 s，不改）。第一輪只對照轉述筆記（已依核對意見修正）。
- **作者原意（轉述）**：作者認為純休閒玩家可能用不到這麼深的課程（他另有免費入門系列）；課程鎖定把 ArduPilot 用在工作上、要讓各種尺寸的機（含重酬載、嚴苛條件）飛好的進階使用者與專業人員，並說基本的通用建議可能不夠處理特別難調的機或特殊應用。這是課程定位的意見。
- **適用條件**：作者自己對課程對象的劃分（課程宣傳段落）；沒有給具體門檻，也沒有技術依據。
- **影片中的 Copter 參數**：（無）
- **對 QuadPlane 可移植**：「調參深度依任務需求決定」可以移植。Pioneer／Hero 要做測繪、群飛驗證，還有重酬載（雲台相機）與有風環境，屬於作者課程鎖定的對象（作者只說這門課適合這類使用者，沒說他們一定需要深入調參）。
- **不應直接移植**：這是作者的意見，不是技術依據；不能用來決定哪些參數可以不調。哪些項目要調，還是要看 log 證據與本專案的安全規則。
- **4+1 轉譯（方法層次）**：官方 QuadPlane 文件沒有討論「調參要做多深」或課程對象，這條只是作者的課程定位，不是技術依據。轉成本專案的做法：調參深度由任務需求與驗收指標決定（Pioneer／Hero 的測繪與群飛任務、雲台酬載、有風環境），每個需求寫成可以用 log 檢查的指標（例如懸停定點誤差、轉換高度損失、巡航循跡誤差），而不是依作者的分類決定哪些參數可以不調。官方唯一相近的提示是 Step 3「初始調參在最靈活構型做」與 Step 13「酬載機依起飛重縮小角加速度上限」，兩者都和調參深度無關。【先要的證據】本專案自己的任務需求清單（由使用者確認）。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：官方未涵蓋（not_covered）
  - （無：已查 quadplane-vtol-tuning-process、quadplane-vtol-tuning、quadplane-parameters、quadplane-transitions 與 Plane 全參數表五頁，都沒有討論調參深度或課程對象）
- **驗證方式**：不是可用 Log 驗證的技術主張；應該寫成本專案自己的任務需求（風況、酬載、航高）與對應的驗收指標。
- **ASR 註記**：已對原始 ASR 核對（07:39–09:12）；這段同時有課程推銷內容（個人化支援等），已排除。

## 9. 剔除與未決

### 9.1 被剔除的條目

**第二輪（2026-10-26，在瀏覽器頁內對原始 ASR 字幕逐條比對，字幕未存檔）的剔除清單：空，0 條。** 六支 261 條都保留：

| 影片 | 條目數 | 通過 | 修正 | 剔除 | 剔除的條目 | 各條判定與理由 |
|---|---|---|---|---|---|---|
| 1 | 46 | 31 | 15 | 0 | （無） | [§3](#video-1) 節首與各條「字幕核對」欄 |
| 2 | 67 | 45 | 22 | 0 | （無） | [§4](#video-2) 節首與各條「字幕核對」欄 |
| 3 | 49 | 33 | 16 | 0 | （無） | [§5](#video-3) 節首與各條「字幕核對」欄 |
| 4 | 35 | 8 | 27 | 0 | （無） | [§6](#video-4) 節首與各條「字幕核對」欄 |
| 5 | 48 | 21 | 27 | 0 | （無） | [§7](#video-5) 節首與各條「字幕核對」欄 |
| 6 | 16 | 8 | 8 | 0 | （無） | [§8](#video-6) 節首與各條「字幕核對」欄 |
| 合計 | 261 | 146 | 115 | 0 | （無） | |

沒有剔除，所以沒有剔除理由可列；每條為什麼通過、改了什麼，到該條「字幕核對」欄讀。第二輪的判定規則（V3 核對者寫明，其他影片照同樣原則）：作者原意失真、時間戳偏差超過 15 秒、作者的 PID／濾波／限制設定數字入檔、或把官方數字當成本專案做法時判「修正」；只是官方數字缺標準標示時判「通過」，標示另外補上。

第一輪（只對照轉述筆記）的剔除清單也是空的：191 條通過、70 條依核對意見修正後保留。

整理者在寫這份知識庫時另外做了兩處改寫（不是剔除）：[V4-18](#v4-18)、[V4-20](#v4-20) 原本轉錄了作者 8 吋 Copter 垂直加速度環的具體增益與 P:D 比例，依本知識庫「不提供 PID 數字建議或初值」的規則改成文字描述，並把 V4-20 驗證方式裡的掃描比例數字拿掉；方法與結論沒有改。影片 1「未能取得」清單中的一個章節名改寫成時間戳描述，避免逐字引用。

之後依知識庫審查意見（2026-10-26）再做的修改（作者原意都沒有改）：
- §2.1 第 6 點與 §9.2(b)1：陷波的說法改成分模式（油門型只看升力馬達；ESC 遙測型平均所有回報轉速的 ESC、前推會被算進去；874611a 沒有 `INS_HNTCH_ESCMSK`），依 874611a AP_Vehicle.cpp:801-891、AP_ESC_Telem.cpp:60-101。
- [V3-32](#v3-32)、[V3-35](#v3-35)：「官方把 yaw P、I 綁成固定比例」改成條件式（只在 QAUTOTUNE 結果偏高時的下修參考）。
- [V3-30](#v3-30)、[V3-41](#v3-41)：可移植欄不再寫作者的 10–20 % 退幅可移植；退幅照官方 Step 10，angle P 推到振盪只當 SITL 流程外實驗。
- 官方對照為「衝突」、且可移植欄描述做法的 8 條（[V3-33](#v3-33)、[V3-36](#v3-36)、[V4-10](#v4-10)、[V4-18](#v4-18)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V4-24](#v4-24)、[V6-14](#v6-14)），可移植欄首加「〔衝突：正式流程照官方；本做法僅限 SITL 流程外實驗，HIL／實機不做〕」，欄內只留可移植的概念。另外 7 條衝突條目（V1-28、V1-32、V1-45、V2-28、V3-06、V3-47、V5-25）的可移植欄本來就只寫概念，沒有加。
- [V3-38](#v3-38)：「轉換不受 Q rate 影響」改正為只有純固定翼段不受影響；前轉換與 Q_ASSIST 段仍由 Q 控制器穩定（quadplane.cpp:1493-1505、1598、1620、1624-1627、1669），並註明這是原始碼結論、不是作者的話。
- [V3-45](#v3-45)：公式改成 arccos(`Q_M_THST_HOVER` / k)，k 由使用者依推力資料決定，不預設作者的 0.8。
- [V1-14](#v1-14)：刪掉轉錄的官方分級數值（expo、`INS_GYRO_FILTER`、`Q_A_ACC_*_MAX`、電壓、懸停推力範圍等），只留 TP#step-1／#step-3 錨點；驗證方式改成對照「所屬級別」、數值由使用者決定。[V1-01](#v1-01)、[V1-14](#v1-14) 的槳徑分級位置改正（Pioneer 22 吋在 `INS_GYRO_FILTER` 是外插）。
- 檔頭〈狀態〉、§0、§2.4、影片 1 摘要與 V1 九條的「字幕核對」：註明 V1 與 V2–V6 的核對依據不同、V1 的細時間戳現已無法重驗、08:39–09:08 段落性質【待使用者覆核】。（這三點在第二輪之後都已改寫，見下。）
- §9.2(b)9：口誤的出處改成 [V4-32](#v4-32)。

第二輪字幕核對之後的修改（2026-10-26）：
- §3–§8 各條：「作者原意」換成核對者對原始 ASR 的精簡轉述；「字幕核對」欄改成第二輪格式並附第一輪結果；「ASR 註記」的出處改成影片連結＋時間戳，不再引用轉述筆記；79 條改了時間戳（V1 7、V2 13、V3 8、V4 22、V5 26、V6 3；起點、終點或兩者），連結的 `&t=` 一起改；5 條改了類型（見 §0）；依數字政策拿掉作者設定的數值、官方數字補「官方文件原文」標示、韌體預設補檔名:行號與「韌體預設，不是建議值」；研究代號改指 repo 內的 [`data/`](./data/README.md)。
- 各影片節首加「第二輪字幕核對」總結，影片摘要與「未能取得」清單照第二輪的判定改寫；§7 末加「第二輪核對指出的未收錄主題」。
- 檔頭、§0、§1、§2.4、§9（本次）：改成兩輪核對的實情與各影片統計；§0 加〈數字政策〉與研究資料對照表；08:39–09:08 爭議與 V1 細時間戳改成已判定；研究資料與官方文字存檔的出處改指 `data/` 與官方頁面＋wiki commit；檔尾「產生方式」不再指向暫存檔。
- **本檔內同步（已完成，2026-10-26 審查意見）**：§2.2 衝突表的摘句改成各條第二輪更正後的作者原意，拿掉了作者的設定數值與舊時刻（V1-28、V1-32、V3-47 的作者數值；V5-25 改成 00:11:27；V2-28 改成收資料飛行）；§4 節首的統計改成通過 45、修正 22；V3-01 等 18 條的飽和判讀不再用 `MOTB.ThLimit`（見下一點）；[V2-25](#v2-25) 刪掉把作者經驗式代入本專案機型的算術結果；[V5-07](#v5-07) 的 `Q_LOIT_ANG_MAX` 預設改正為 874611a QuadPlane `defaults_table` 的 15（quadplane.cpp:595），並刪掉「約要提高一倍」；[V2-08](#v2-08) 與 §2.4 拿掉作者的 HMNCS 設定值，位元定義改引 874611a（HarmonicNotchFilter.cpp:92-113）；§3 補上本節的數字標示段，[V1-41](#v1-41) 的官方「約 2 分鐘」補〔官方原文〕；[V2-24](#v2-24)、[V2-25](#v2-25)、[V2-59](#v2-59) 的作者經驗式常數（0.8、500）與 [V2-32](#v2-32)、[V2-37](#v2-37) 的 30 Hz／50 Hz 界線統一套上「作者經驗（門檻）（Copter 小機），未經官方或本專案驗證，不可當通過判準」；[V3-15](#v3-15) 三欄與 V3 摘要的「作者實際的操作／實際示範」改成「作者建議」（18:51）；[V1-32](#v1-32) 拿掉無法核對的「畫面上的」；[V3-47](#v3-47) 的結束點 32:47 確認有字幕依據（32:31–32:47 的總結），§2.4 的對應未決點刪除；[V1-28](#v1-28)、[V1-32](#v1-32)、[V4-10](#v4-10)、[V4-18](#v4-18)、[V4-24](#v4-24)、[V5-06](#v5-06)、[V5-12](#v5-12)、[V5-25](#v5-25)、[V5-40](#v5-40) 的「ASR 註記」補上 ASR 原寫法與時刻（附 `&t=` 連結），標明參數名是代理推定。這些都是依審查意見附的原始 ASR 證據判斷，這次沒有重開字幕。
- **飽和指標更正**（2026-10-26 審查意見）：874611a 的 `MOTB.ThLimit` 是**電流限制**的油門空間比例（`Q_M_BAT_CURR_MAX`≤0、未解鎖或沒有電流量測時恆為 1；AP_MotorsMulticopter.cpp:365-419、:428-441），不是姿態飽和指標；本專案 HIL／SITL base 層 `BATT_MONITOR 0`，`ThLimit` 一直是 1。[V3-01](#v3-01)、[V3-07](#v3-07)、[V3-23](#v3-23)、[V3-34](#v3-34)、[V3-44](#v3-44)、[V3-45](#v3-45)、[V4-05](#v4-05)、[V4-12](#v4-12)、[V4-16](#v4-16)、[V4-19](#v4-19)、[V4-26](#v4-26)、[V5-06](#v5-06)、[V5-07](#v5-07)、[V5-13](#v5-13)、[V5-15](#v5-15)、[V5-34](#v5-34)、[V5-39](#v5-39)、[V6-07](#v6-07) 的「4+1 轉譯」與「驗證方式」改用 `PIQx.Flags` bit0、`RATE.xOut` 接近 ±1、`MOTB.ThrAvMx` 判斷飽和，`ThLimit` 只在有啟用電流限制時當參考（和 `quadplane_tuning_rules.md` R6 第 8 點、`experience_table.md`〈一個重要修正〉一致）。

### 9.2 第二輪核對指出的未收錄主題、時間覆蓋與未決問題

**第二輪核對（2026-10-26）各影片回報的未收錄主題**（核對者對原始 ASR 字幕讀完整支影片後回報；字幕未存檔）：

| 影片 | 未收錄主題 | 處理與連結 |
|---|---|---|
| 1 | 無 | — |
| 2 | 無 | — |
| 3 | 無 | — |
| 4 | 無 | — |
| 5 | 1 個：[00:18:02](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1082s)——作者說航點導航的水平運動學參數和駕駛操控那組（loiter／水平位置控制器）是同一類參數、只是換了名字給自主航行用；`WPNAV_JERK`／`WPNAV_ACCEL`／`WPNAV_SPEED` 對應 `PSC_JERK_XY`／`LOIT_ACC_MAX`／`LOIT_SPEED` 是核對者的推論 | 列在 [§7](#video-5) 節末的「[第二輪核對指出的未收錄主題](#第二輪核對指出的未收錄主題)」，沒有另立條目；目前只有 [V5-46](#v5-46)、[V5-47](#v5-47) 處理垂直那組的對應，核對者建議併進 [V5-38](#v5-38) 或 [V5-47](#v5-47)【未決】 |
| 6 | 無 | — |

**(a) 時間覆蓋檢查**（把每條條目的時間區間攤到時間軸上，列出 30 s 以上沒有任何條目的區段）。2026-10-26 第二輪改了 79 條時間戳之後重算：30 s 以上的空白區段和下表相同（起訖差 1 秒內）；影片 2 的覆蓋率因條目區間收窄，由約 99 % 變成約 98 %，仍沒有 30 s 以上的空白。下表各段第二輪核對都沒有回報漏收主題：

| 影片 | 沒有條目的區段 | 章節 | 判斷 |
|---|---|---|---|
| 1 | [0:00–0:33](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=0s)（34 s） | 0:00 | 片頭；無技術內容（推定） |
| 1 | [2:50–3:25](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=170s)（36 s） | 2:49 | 測試機硬體清單；沒有可移植主張（第二輪核對沒有回報漏收主題） |
| 1 | [34:42–35:46](https://www.youtube.com/watch?v=4pkSnBqA_m4&t=2082s)（65 s） | 34:41 | 片尾預告下一集與課程宣傳（影片摘要的宣傳說明） |
| 3 | [0:00–1:30](https://www.youtube.com/watch?v=9laDDE3tv-g&t=0s)（91 s） | 0:00、0:42、1:30 | 片頭 PDF／課程宣傳與 Intro；1:30 章節開頭幾秒也落在這段（第二輪核對沒有回報漏收主題） |
| 3 | [33:14–34:09](https://www.youtube.com/watch?v=9laDDE3tv-g&t=1994s)（56 s） | 32:48 | 片尾宣傳（影片摘要的宣傳說明） |
| 4 | [0:00–0:44](https://www.youtube.com/watch?v=PTUjHXT0M4Q&t=0s)（45 s） | 0:00、0:30 | 片頭 PDF 宣傳與 Intro |
| 5 | [24:32–25:17](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=1472s)（46 s） | 22:48 | 片尾 PDF 宣傳（00:24:31 起） |
| 6 | [0:00–0:52](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=0s)（53 s） | 0:00、0:42 | 片頭與說明欄連結介紹 |
| 6 | [5:53–7:41](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=353s)（109 s） | 5:03、5:55、6:18、6:50、7:40 | 範例課後段、測驗、討論區、定價：課程推銷，刻意不建條目 |
| 6 | [9:18–9:58](https://www.youtube.com/watch?v=nIgLfvyRhKk&t=558s)（41 s） | 7:40 | 適合對象與結尾報名：課程推銷 |

影片 2 的時間覆蓋約 98 %（第二輪重算），沒有 30 s 以上的空白。各影片的章節都至少有一條條目落在裡面，例外只有片頭與宣傳章節。

**(b) 擷取與兩輪核對留下、但條目沒有解決的問題**（依擷取紀錄、第二輪核對結果與條目內容整理；都是**未決**；第二輪留下的時間戳與判讀細節另見 §2.4）：

1. **4+1 的前推馬達要不要進陷波**：影片沒談。條目只推到「油門型陷波（MODE 1）在 Plane 只跟升力馬達推力，固定翼巡航時追不到前推；ESC 轉速型（MODE 3）會平均所有有回報轉速的 ESC，前推有遙測時會拉低懸停平均，multi-source 也會把前推收進來；874611a 沒有 `INS_HNTCH_ESCMSK`，無法用參數排除前推；要濾前推可另開一組陷波」（[V6-06](#v6-06)、[V2-09](#v2-09)、[V2-43](#v2-43)），升力／前推的 `SERVOn_FUNCTION` 對應與 `RPM1_ESC_MASK` 位元要依實際配線重算（[V2-11](#v2-11)），前推馬達與巡航段頻譜要用真機 log 另外量。
2. **Hero 的 CubeBlack（F4）跑 FFT 的 CPU 與記憶體餘裕**：官方沒有建議值（[V2-27](#v2-27)）；批次取樣加大前也要看可用記憶體（[V2-02](#v2-02)）。
3. **`SERVO_BLH_*` 是否編進 C8／O1 板韌體**：A8 SITL 清單沒有，原始碼依 `HAL_SUPPORT_RCOUT_SERIAL` 編入（[V2-12](#v2-12)、[V2-13](#v2-13)、[V1-36](#v1-36)）；要讀板上全表確認（開埠要當次同意）。
4. **WebTools PID Review 能不能讀 ArduPlane 的 `PIQR`／`PIQP`／`PIQY`**：未確認（影片 3 的未取得清單；[V3-19](#v3-19)、[V3-24](#v3-24)）。
5. **`LOIT_ACC_MAX` 的語意**：第二輪對原始 ASR 確認兩種定義都出自作者（[02:36](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=156s) 說是修正位置誤差的最大加速度，見 [V5-06](#v5-06)；[11:27](https://www.youtube.com/watch?v=oG2sWS6ig0M&t=687s) 說是 loiter 加速到最高速的最大加速度，見 [V5-25](#v5-25)）。條目以 874611a 原始碼與官方說明（修正加速度）為準；874611a `Q_LOIT_ACC_MAX_M` 的實際作用仍要 SITL 實測。
6. **`INS_HNTCH_OPTS` bit2 的實際更新率**：作者說的 200 Hz 他自己有保留，只是印象（[V2-46](#v2-46)，第二輪確認）；依原始碼推算 200 Hz 主迴圈下預設約 100 Hz、開 bit2 約 200 Hz，受 millis 抖動影響【待驗證】。
7. **官方 Overview 範例值與 874611a 尺度不一致**：Altitude Tuning 的範例數字是改名前的尺度，Step 7 公式與「不要調高」字面上也有張力（[V4-10](#v4-10)），要等官方或原始碼進一步釐清。
8. **HIL 內嵌預設檔仍含 874611a 不存在的舊名 `Q_ANGLE_MAX`**（[V3-47](#v3-47) 的參數註記）：舊名會被靜默略過，影響「生效值契約」（CLAUDE#14），要在參數層面另外追。
9. **ASR 參數名推定**：第二輪確認多數推定和 ASR 文字對得上（例如影片 4 的 `PSC_ACCZ_*`／`PSC_VELZ_*`／`PSC_POSZ_P`、影片 2 的 MP FFT Setup 欄位對應），但作者沒有拼出名稱，名字本身仍是推定；影片 5 參數名走樣最嚴重（例如 [V5-25](#v5-25)）。兩處口誤已依上下文判定：[V4-32](#v4-32)（位置控制器講成速度控制器）、[V5-44](#v5-44)（jerk 講成最大垂直速度，以 [V5-34](#v5-34) 為準）。所有標「代理依發音對應」的名字，最後仍要靠影片畫面（`source_registry.md` U-3）或使用者開 YouTube 字幕面板（U-4）確認。
10. **作者付費內容**：大機作法、D_FF、PID 內濾波、FF、大機 Accel Max 計算（[V3-39](#v3-39)、[V3-44](#v3-44)、[V6-08](#v6-08)）——無法取得，不補寫；要補只能由使用者決定是否取得該內容。
11. **機型確認**：一般 4+1、非尾坐、非傾轉仍是工作假設；兩機的實際韌體版本（候選 4.6.3／4.7.1／874611a）也要在分析前問清楚（見 `pid_advisor/README.md`）。影片是 ArduCopter，第二輪核對也確認影片解決不了這兩件事。

<a id="video-7"></a>

## 10. 影片 7｜Quad VTOL Fixed Wing PID Tuning Tutorial（Han_Fpv；2026-11-03 補登，不屬 Rosser 系列）

- 標題：Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot) | Step-by-Step Setup for Stable Flight
- URL：<https://www.youtube.com/watch?v=sqXzf9jb9SQ>　頻道：Han_Fpv（`@Han_Fpv-UAV`）　發布：2026-04-15（YouTube metadata，美西時間；台灣時間 04-16）　長度：2:17（播放器顯示；metadata `lengthSeconds` 136）
- 字幕：只有英文 ASR（kind=asr），沒有人工字幕；畫面另有燒錄的簡體中文＋英文字幕（只抽看 01:02 一格）。
- 取得與核對（2026-11-03）：(1) 使用者 NotebookLM 筆記本「VTOL群飛編隊規劃」裡的 youtube 型來源 `b760692d…`，文字層 2,362 字元、sha256 `84760b37…`，用 `nlm source content` 唯讀重抓，和第九輪（2026-10-27）記在 [`nlm/pid_advisor_round9/text_layers.json`](nlm/pid_advisor_round9/text_layers.json) 的逐位元相同；(2) 在 Claude 內建瀏覽器開影片頁的「轉錄稿」面板（70 段，最後一段 02:15），條目的時間戳取自這裡的段落起點。這次抓的字幕全文只在頁內與 session scratchpad 讀，用完刪除。第九輪原始紀錄 [`nlm/pid_advisor_round9/raw/P5.json`](nlm/pid_advisor_round9/raw/P5.json) 原本存有這支影片的整份 ASR 文字層（NotebookLM 的引文欄位）、逐字引文與作者設的 P、D 數值，和 §0 的著作權處理與數字政策衝突；2026-11-03 經使用者同意已遮蔽，原文的 sha256 留在檔內（`source_registry.md` §1.5）。條目直接對原始 ASR 寫成，沒有轉述筆記這一層。
- 條目 5 條；官方對照：一致 1、部分 3、衝突 1。
- 為什麼收：NotebookLM 第九輪（[`nlm/PID_ADVISOR_NLM_zh.md`](nlm/PID_ADVISOR_NLM_zh.md) §3.2 C-3）找出它對 D 的說法和官方 TP 方向相反；使用者 2026-11-03 同意登錄並處理。

### 影片摘要

作者用自己約 2 m 長、3D 列印的大翼展垂起固定翼示範：首飛前先確認他說的「回饋」（【推論】飛控的修正方向），再依懸停時的聲音與反應把 roll、pitch 的 P 調小、把 D 設成他說的很小的值，最後說數值只能參考。片長只有 2 分多：沒有 Log、頻譜、notch、yaw 或轉換，也沒說韌體版本、重量、槳徑。說明欄列了 yaw、轉換（hover↔前飛）調參，片中都沒有出現。01:58 以後是成果展示（跟隨性好、沒有高頻抖動）與片尾，沒有建條目。

這支是 QuadPlane（4+1 垂起固定翼），比 Rosser 系列更接近本專案機型；但機體、韌體、槳徑、重量都不明，只有聲音與目視、沒有 log 證據，所以它對 D 的說法（[V7-03](#v7-03)）**只當 A 層（剛性、結構共振）與 B 層（notch）的待驗證線索**，不當 D 的調法；其餘條目只當旁證，不改 TP 流程。作者設的 P、D 數值依 §0〈數字政策〉不記。

### 未能取得（照實寫，不補寫）

- 畫面只抽看 01:02 一格：中文介面的地面站調參頁，下方有靜態／動態陷波欄位，但解析度不夠，數值與是否啟用都讀不出來；其餘畫面沒看。
- 作者說的「回饋」（ASR："intelligent feedback"、"self feedback"、"guy feedback"）具體指什麼要看畫面，字幕無法確認。
- ASR 用語像是中文術語直譯：例如 "hammering fix"（【推論】垂起固定翼）、"passing machine"（【推論】穿越機，即 FPV 競速機）、"flying 743"（【推論】某款 H743 等級飛控）。這些對應都只是整理者推測。
- 機名（ASR "J1 Long Cobra"）、重量、槳徑、馬達、電池、韌體版本（ASR 00:13 那句聽不出版本）都沒有；作者只說 roll、pitch 的 P、D，沒唸參數名。片中是懸停中調，所以【推論】調的是 VTOL 的 `Q_A_RAT_RLL_*`／`Q_A_RAT_PIT_*`，不是固定翼的 rate 參數。

### 條目

數字標示（2026-11-03 起，本節一體適用）：作者設定的 P、D 數值依 §0 不記；候選參數的 874611a 預設、單位與行號不重抄，請看括號內連結的既有條目（〔韌體預設〕，不是建議值）；官方文件的數值標〔官方原文〕。

<a id="v7-01"></a>

#### V7-01 · [00:00:20–00:00:42](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=20s) · A 機械／動力／量測基礎 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議、待驗證假說
- **字幕核對**：2026-11-03 直接對原始 ASR（轉錄稿面板 00:20–00:40 各段，另參考片頭 00:00–00:20）寫成；起點是段落起點（這次抓的字幕未存檔）。
- **作者原意（轉述）**：作者在片頭（00:00–00:20）把首飛一起飛就炸機的主要原因歸給「回饋」錯誤或 P 完全沒調；條目範圍內（00:20 起）只講「回饋」：首飛解鎖後先小推油門，左右、俯仰各打一次，看機體傾斜、機尾上下的方向是不是跟著桿向，方向對了才放心起飛。
- **適用條件**：作者自己的大翼展 3D 列印垂起固定翼；基本參數已先設好（片頭 00:13–00:17 說的，沒列哪些）。
- **影片中的參數**：（無；只說「回饋」）
- **對 QuadPlane 可移植**：「起飛前先確認控制方向」是一般安全做法，可以移植。
- **不應直接移植**：帶槳在地面小油門打桿，看機體反應——大槳機（Pioneer 22 吋）有翻覆、打槳的風險；「回饋」具體檢查什麼，字幕看不出來。
- **4+1 轉譯（方法層次）**：照官方 Step 4：拆槳做 Q 馬達測試，確認馬達編號、轉向與 frame type；首飛照 Step 5：解鎖後立刻上鎖驗證、離地即放回、低高度小輸入。地面帶槳打桿這一步不採用〔工程〕。
- **候選 QuadPlane 參數（874611a）**：`Q_FRAME_CLASS`、`Q_FRAME_TYPE`（見 [V1-13](#v1-13)）、`SERVOn_FUNCTION`（見 [V1-22](#v1-22)、[V1-34](#v1-34)）。
- **官方交叉驗證**：部分。官方要求首飛前做馬達編號與轉向檢查、frame type 要對（[TP#step-4-pilot-s-preparation-for-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-4-pilot-s-preparation-for-first-flight)），首飛是解鎖 → 上鎖 → 離地即放回 → 小輸入（[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)）；官方沒有「地面小油門打桿看機體傾向」這一步。
- **驗證方式**：Q 馬達測試對照 frame 圖與 `RCOU` 通道；第一次 QSTABILIZE 離地時看 `RATE.RDes`／`R`、`PDes`／`P` 同號、四顆升力 `RCOU` 大致對稱。
- **ASR 註記**：出處 [00:00:20](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=20s)；「回饋」＝飛控修正方向，是整理者依 00:30–00:38 的打桿描述推定【待驗證】，沒看畫面確認。

<a id="v7-02"></a>

#### V7-02 · [00:00:42–00:01:05](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=42s) · C VTOL rate 內迴圈 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、本專案工程建議
- **字幕核對**：2026-11-03 直接對原始 ASR（00:42–01:03 各段）寫成（字幕未存檔）；作者設的 P 值在 01:03，依數字政策不記。
- **作者原意（轉述）**：用預設 P 飛，懸停時可以從聲音聽到明顯的高頻抖動；他接上地面站，把 roll、pitch 的 P 調小。
- **適用條件**：同 [V7-01](#v7-01)；只靠聲音與目視，沒有 log。
- **影片中的參數**：roll、pitch 的 P（沒唸參數名）
- **對 QuadPlane 可移植**：「有振盪先往下壓到穩定」和官方 Step 6 同方向。
- **不應直接移植**：只降 P——官方 Step 6 是 P、I、D 一起大幅下調。看、聽本身是官方 Step 6 也用的判準（看不到、聽不到振盪），但只靠它不夠：官方另提醒 QuadPlane 的結構會藏振盪，要看 log（[`experience_table.md`](experience_table.md) C-18）〔工程〕。高頻抖也可能來自濾波或結構（A、B 層），不一定是 P。
- **4+1 轉譯（方法層次）**：照 Step 6；先用 `PIQx` 的 P、D 項與濾前頻譜分清是增益還是振動（規則檔 R4、A 層），再決定動哪一項〔工程〕。
- **候選 QuadPlane 參數（874611a）**：`Q_A_RAT_RLL_P`（見 [V3-05](#v3-05)）、`Q_A_RAT_PIT_P`（見 [V3-07](#v3-07)）。
- **官方交叉驗證**：部分。官方一振盪就把 roll／pitch 的 P、I、D 一起大幅下調（[TP#step-6-initial-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-6-initial-aircraft-tune)），首飛有振盪就降落（[TP#step-5-first-flight](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-5-first-flight)）。
- **驗證方式**：懸停段 `RATE.R`／`RDes` 殘振、`PIQR`／`PIQP` 的 P、D 項頻譜；改前改後同條件比。
- **ASR 註記**：00:52 那句（ASR "this PD is obviously…"）不完整，只取「聲音帶高頻抖動」這一層。

<a id="v7-03"></a>

#### V7-03 · [00:01:05–00:01:28](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=65s) · A 機械／動力／量測基礎 · 作者意見

- **證據層級**：作者明確說明、官方明確要求、一般控制原理、待驗證假說
- **字幕核對**：2026-11-03 直接對原始 ASR（01:05–01:26 各段）寫成（字幕未存檔）；作者設的 D 值（01:05、01:23）依數字政策不記。
- **作者原意（轉述）**：像這架 3D 列印的大翼展機體剛性不夠，D 太高就會高頻抖；作者說很多大型機的 D 調成零，他自己則用他說的很小的 D（相對於「很多大機設零」而言；ASR 兩處數值對不上、之前的值沒說，所以是不是低於〔韌體預設〕字幕判斷不了）。P、D 是同一次在地面站一起改的，重飛後的改善見 [V7-04](#v7-04)，分不出是 P 還是 D 的效果。
- **適用條件**：剛性差的大翼展機體；片中沒提 notch，沒有頻譜或 log；重量、槳徑、韌體不明。
- **影片中的參數**：roll、pitch 的 D（沒唸參數名）
- **對 QuadPlane 可移植**：「機體剛性差時，D 會把結構振動放大成高頻抖」這個機制（D 對高頻的增益大）可以當 A 層線索。
- **不應直接移植**：「大機 D 設零或很小」不能當 D 的調法——官方 Step 10 是 D 先加到振盪再退，notch 設好後 D 常可以比預設大很多。
- **4+1 轉譯（方法層次）**：看到高頻抖先分層：(1) A 層：機翼、機臂、尾桁、飛控座的模態（頻率固定、不隨轉速移動的峰）；(2) B 層：notch 做好沒有、Step 3 的 FLTD 有沒有依槳徑設；(3) 都排除後才在 C 層照 Step 10 調 D。【推論】作者和官方可能都對：沒做 notch、結構共振沒處理時 D 只能壓低；notch 與剛性處理好之後 D 才放得開。
- **候選 QuadPlane 參數（874611a）**：`Q_A_RAT_RLL_D`（見 [V3-05](#v3-05)）、`Q_A_RAT_PIT_D`（見 [V3-09](#v3-09)）、`Q_A_RAT_RLL_FLTD`／`Q_A_RAT_PIT_FLTD`（官方 Step 3 依 `INS_GYRO_FILTER` 設）、`INS_HNTCH_*`（見 [V3-28](#v3-28)）。
- **官方交叉驗證**：衝突（方向相反，適用條件不同；衝突多大取決於作者的「很小」是多少，字幕判斷不了【待驗證】）。
  - [TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)：D 每次加大到振盪再退；notch 設好之後 D 常可以比預設大很多（頁面說 10 倍並不少見〔官方原文〕）。
  - [TP#step-9-notch-filtering](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-9-notch-filtering)：振動可能來自機架或安裝座共振；[TP#using-the-qautotune-mode-to-automate-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#using-the-qautotune-mode-to-automate-tuning)：機架或酬載座太軟是自動調參失敗的原因之一。
  - [OV#filter-tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning.html#filter-tuning)：濾波先最佳化，D 才調得到最好。
- **驗證方式**：濾前頻譜（`ISBH`）找頻率固定的結構峰；`PIQR`／`PIQP` 的 D 項高頻能量；同條件下 notch 前後各做一次 Step 10 的 D 步進，比較出現振盪的 D 上限（SITL 只能驗流程，結構模態要實機）。
- **ASR 註記**：出處 [00:01:09](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=69s)–[00:01:21](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=81s)；「很多大機 D 設零」是作者的概括，沒有給例子。

<a id="v7-04"></a>

#### V7-04 · [00:01:28–00:01:44](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=88s) · C VTOL rate 內迴圈 · 作者示範

- **證據層級**：作者明確說明、官方明確要求、本專案工程建議
- **字幕核對**：2026-11-03 直接對原始 ASR（01:28–01:42 各段）寫成（字幕未存檔）；作者再設的 P 值依數字政策不記。
- **作者原意（轉述）**：改完好很多，但還有一點過衝、反應偏硬；他再把 roll、pitch 的 P 調小一些。
- **適用條件**：同 [V7-01](#v7-01)；目視判斷。
- **影片中的參數**：roll、pitch 的 P
- **對 QuadPlane 可移植**：「過衝就停下來、往回調」和官方 Step 11 同方向。
- **不應直接移植**：作者只往下調、沒有找振盪上限；官方 Step 10 的 P 是加到振盪再退。過衝也可能來自角度 P 或輸入整形，不一定是 rate P。
- **4+1 轉譯（方法層次）**：照 Step 10／11 判斷；過衝先分清 rate P、角度 P 還是輸入整形（D 層）造成〔工程〕。
- **候選 QuadPlane 參數（874611a）**：同 [V7-02](#v7-02)。
- **官方交叉驗證**：部分。[TP#step-11-evaluating-the-aircraft-tune](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-11-evaluating-the-aircraft-tune)：明顯過衝或振盪就停、回 Step 10；[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)：P 加到振盪再退。
- **驗證方式**：Step 11 的小輸入 → 對角 → 滿桿；`RATE.RDes→R` 的過衝與上升時間、`ATT` 期望對實際。
- **ASR 註記**：01:38 ASR "set the pole and pitch" ＝ roll and pitch（整理者推定）。

<a id="v7-05"></a>

#### V7-05 · [00:01:44–00:01:58](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=104s) · X 跨層：範圍、流程、工具、GCS 操作 · 作者意見

- **證據層級**：作者明確說明、官方明確要求
- **字幕核對**：2026-11-03 直接對原始 ASR（01:44–01:56 各段）寫成（字幕未存檔）。
- **作者原意（轉述）**：每架機的馬達、電池不同，P、I 也不同；他的數值只能當參考，照他的思路做就好。
- **適用條件**：一般陳述。
- **影片中的參數**：（無）
- **對 QuadPlane 可移植**：「只移植方法，不複製數字」可以直接移植（規則檔 R12）。
- **不應直接移植**：（無）
- **4+1 轉譯（方法層次）**：同 R12、[`experience_table.md`](experience_table.md) X-02。
- **候選 QuadPlane 參數（874611a）**：（無）
- **官方交叉驗證**：一致。官方依槳徑給起點（[TP#step-3-pid-controller-initial-setup](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-3-pid-controller-initial-setup)），增益由本機的振盪邊界決定（[TP#step-10-manual-tuning-of-roll-and-pitch](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html#step-10-manual-tuning-of-roll-and-pitch)）。
- **驗證方式**：方法層，無單一 Log。
- **ASR 註記**：出處 [00:01:44](https://www.youtube.com/watch?v=sqXzf9jb9SQ&t=104s)。

## 附錄 A：參數索引（874611a）

條目裡出現過的候選參數，依字母排序（只涵蓋 V1–V6；§10 的 V7 條目只指向既有條目的候選表，沒有另列）；「存在」的定義同 §0。點條目編號回到該條。

| 參數 | 874611a | 條目 |
|---|---|---|
| `AHRS_ORIENTATION` | 存在 | [V1-16](#v1-16) |
| `AHRS_TRIM_X` | 存在 | [V1-17](#v1-17) |
| `AHRS_TRIM_Y` | 存在 | [V1-17](#v1-17) |
| `BATT_CAPACITY` | 存在 | [V1-31](#v1-31) |
| `BATT_FS_LOW_ACT` | 存在 | [V1-30](#v1-30) |
| `BATT_LOW_MAH` | 存在 | [V1-31](#v1-31) |
| `BATT_LOW_TIMER` | 存在 | [V1-30](#v1-30) |
| `BATT_LOW_VOLT` | 存在 | [V1-30](#v1-30) |
| `BATT_MONITOR` | 存在 | [V1-30](#v1-30)、[V1-31](#v1-31)、[V1-33](#v1-33) |
| `COMPASS_AUTO_ROT` | 存在 | [V1-19](#v1-19) |
| `COMPASS_CAL_FIT` | 存在 | [V1-19](#v1-19)、[V1-20](#v1-20) |
| `COMPASS_ENABLE` | 存在 | [V1-03](#v1-03) |
| `COMPASS_EXTERNAL` | 存在 | [V1-03](#v1-03)、[V1-06](#v1-06) |
| `COMPASS_MOTCT` | 存在 | [V1-37](#v1-37)、[V1-38](#v1-38) |
| `COMPASS_MOT_X` | 存在 | [V1-37](#v1-37) |
| `COMPASS_MOT_Y` | 存在 | [V1-37](#v1-37) |
| `COMPASS_MOT_Z` | 存在 | [V1-37](#v1-37) |
| `COMPASS_OFFS_MAX` | 存在 | [V1-19](#v1-19) |
| `COMPASS_OFS_X` | 存在 | [V1-19](#v1-19) |
| `COMPASS_ORIENT` | 存在 | [V1-19](#v1-19) |
| `COMPASS_USE` | 存在 | [V1-03](#v1-03) |
| `EK3_SRC1_YAW` | 存在 | [V1-03](#v1-03) |
| `ESC_TLM_MAV_OFS` | 存在 | [V6-06](#v6-06) |
| `FENCE_ALT_MAX` | 存在 | [V1-15](#v1-15) |
| `FENCE_ENABLE` | 存在 | [V1-15](#v1-15) |
| `FFT_ENABLE` | 存在 | [V2-22](#v2-22)、[V2-23](#v2-23)、[V2-50](#v2-50)、[V2-51](#v2-51)、[V2-52](#v2-52)、[V2-59](#v2-59)、[V2-63](#v2-63)、[V6-06](#v6-06) |
| `FFT_HMNC_FIT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-60](#v2-60) |
| `FFT_HMNC_PEAK` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-60](#v2-60) |
| `FFT_MAXHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-22](#v2-22)、[V2-24](#v2-24)、[V2-52](#v2-52)、[V2-59](#v2-59) |
| `FFT_MINHZ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-22](#v2-22)、[V2-25](#v2-25)、[V2-52](#v2-52)、[V2-56](#v2-56)、[V2-59](#v2-59) |
| `FFT_NUM_FRAMES` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-53](#v2-53)、[V2-59](#v2-59) |
| `FFT_OPTIONS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-54](#v2-54)、[V2-59](#v2-59) |
| `FFT_WINDOW_SIZE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-26](#v2-26)、[V2-27](#v2-27)、[V2-53](#v2-53)、[V2-59](#v2-59) |
| `FLTMODE1` | 存在 | [V1-29](#v1-29) |
| `FLTMODE_CH` | 存在 | [V1-29](#v1-29) |
| `FRAME_CLASS` | **不存在** | [V1-13](#v1-13) |
| `FRAME_TYPE` | **不存在** | [V1-13](#v1-13) |
| `FS_LONG_ACTN` | 存在 | [V1-32](#v1-32) |
| `FS_LONG_TIMEOUT` | 存在 | [V1-32](#v1-32) |
| `FS_SHORT_ACTN` | 存在 | [V1-32](#v1-32) |
| `FS_THR_ENABLE` | **不存在** | [V1-32](#v1-32) |
| `FS_THR_VALUE` | **不存在** | [V1-32](#v1-32) |
| `INS_ACCEL_FILTER` | 存在 | [V1-02](#v1-02)、[V1-14](#v1-14)、[V6-05](#v6-05) |
| `INS_ACCOFFS_X` | 存在 | [V1-17](#v1-17)、[V1-18](#v1-18) |
| `INS_ACCSCAL_X` | 存在 | [V1-17](#v1-17)、[V1-18](#v1-18) |
| `INS_FAST_SAMPLE` | 存在 | [V1-39](#v1-39)、[V2-02](#v2-02)、[V6-05](#v6-05) |
| `INS_GYRO_FILTER` | 存在 | [V1-02](#v1-02)、[V1-14](#v1-14)、[V2-30](#v2-30)、[V2-32](#v2-32)、[V2-33](#v2-33)、[V2-34](#v2-34)、[V2-65](#v2-65)、[V3-28](#v3-28)、[V3-37](#v3-37)、[V6-05](#v6-05) |
| `INS_GYRO_RATE` | 存在 | [V1-39](#v1-39)、[V2-02](#v2-02)、[V6-05](#v6-05) |
| `INS_HNTC2_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-56](#v2-56)、[V2-61](#v2-61) |
| `INS_HNTC2_ENABLE` | 存在 | [V2-07](#v2-07)、[V2-52](#v2-52)、[V2-55](#v2-55)、[V2-56](#v2-56)、[V2-63](#v2-63)、[V6-06](#v6-06) |
| `INS_HNTC2_FM_RAT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-57](#v2-57) |
| `INS_HNTC2_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-56](#v2-56) |
| `INS_HNTC2_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-57](#v2-57) |
| `INS_HNTC2_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-56](#v2-56)、[V2-63](#v2-63) |
| `INS_HNTC2_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-58](#v2-58) |
| `INS_HNTC2_REF` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-56](#v2-56) |
| `INS_HNTC3_ENABLE` | 存在 | [V2-07](#v2-07)、[V6-06](#v6-06) |
| `INS_HNTCH_ATT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-36](#v2-36) |
| `INS_HNTCH_BW` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-36](#v2-36)、[V2-44](#v2-44)、[V2-47](#v2-47)、[V2-49](#v2-49)、[V2-60](#v2-60)、[V2-61](#v2-61) |
| `INS_HNTCH_ENABLE` | 存在 | [V1-02](#v1-02)、[V2-07](#v2-07)、[V2-09](#v2-09)、[V2-23](#v2-23)、[V2-60](#v2-60)、[V2-62](#v2-62)、[V2-63](#v2-63)、[V3-28](#v3-28)、[V6-05](#v6-05)、[V6-06](#v6-06) |
| `INS_HNTCH_ESCMSK` | **不存在** | [V2-09](#v2-09) |
| `INS_HNTCH_FM_RAT` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-60](#v2-60) |
| `INS_HNTCH_FREQ` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-44](#v2-44)、[V2-48](#v2-48)、[V2-60](#v2-60) |
| `INS_HNTCH_HMNCS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-08](#v2-08)、[V2-39](#v2-39)、[V2-41](#v2-41)、[V2-60](#v2-60) |
| `INS_HNTCH_MODE` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-09](#v2-09)、[V2-23](#v2-23)、[V2-50](#v2-50)、[V2-60](#v2-60)、[V2-62](#v2-62)、[V2-63](#v2-63) |
| `INS_HNTCH_OPTS` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-10](#v2-10)、[V2-43](#v2-43)、[V2-46](#v2-46) |
| `INS_HNTCH_REF` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-09](#v2-09)、[V2-60](#v2-60) |
| `INS_LOG_BAT_CNT` | 存在 | [V1-40](#v1-40)、[V2-02](#v2-02)、[V6-04](#v6-04) |
| `INS_LOG_BAT_LGCT` | 存在 | [V1-40](#v1-40) |
| `INS_LOG_BAT_LGIN` | 存在 | [V1-40](#v1-40) |
| `INS_LOG_BAT_MASK` | 存在 | [V1-41](#v1-41)、[V2-03](#v2-03)、[V3-28](#v3-28)、[V6-04](#v6-04) |
| `INS_LOG_BAT_OPT` | 存在 | [V1-44](#v1-44)、[V2-06](#v2-06)、[V3-28](#v3-28)、[V6-04](#v6-04) |
| `INS_RAW_LOG_OPT` | 存在 | [V1-43](#v1-43)、[V2-05](#v2-05)、[V6-04](#v6-04) |
| `LOG_BACKEND_TYPE` | 存在 | [V6-04](#v6-04) |
| `LOG_BITMASK` | 存在 | [V1-42](#v1-42)、[V1-43](#v1-43)、[V2-04](#v2-04)、[V2-05](#v2-05)、[V3-19](#v3-19)、[V3-24](#v3-24)、[V3-42](#v3-42)、[V4-04](#v4-04)、[V6-04](#v6-04) |
| `LOG_DISARMED` | 存在 | [V1-42](#v1-42)、[V3-19](#v3-19)、[V6-04](#v6-04) |
| `LOG_FILE_BUFSIZE` | 存在 | [V1-42](#v1-42) |
| `LOG_FILE_RATEMAX` | 存在 | [V3-19](#v3-19)、[V6-04](#v6-04) |
| `MOT_PWM_MAX` | **不存在** | [V1-26](#v1-26) |
| `MOT_PWM_MIN` | **不存在** | [V1-26](#v1-26) |
| `MOT_PWM_TYPE` | **不存在** | [V1-25](#v1-25) |
| `MOT_SPIN_ARM` | **不存在** | [V1-27](#v1-27) |
| `MOT_SPIN_MAX` | **不存在** | [V1-28](#v1-28) |
| `MOT_SPIN_MIN` | **不存在** | [V1-27](#v1-27) |
| `OSD_TYPE` | 存在 | [V1-08](#v1-08) |
| `PTCH_LIM_MAX_DEG` | 存在 | [V3-47](#v3-47) |
| `PTCH_LIM_MIN_DEG` | 存在 | [V3-47](#v3-47) |
| `PTCH_RATE_P` | 存在 | [V3-01](#v3-01) |
| `PTCH_TRIM_DEG` | 存在 | [V1-17](#v1-17) |
| `QWIK_ENABLE` | 存在 | [V3-02](#v3-02)、[V3-03](#v3-03) |
| `Q_ACRO_PIT_RATE` | 存在 | [V3-04](#v3-04) |
| `Q_ACRO_RLL_RATE` | 存在 | [V3-04](#v3-04) |
| `Q_ACRO_YAW_RATE` | 存在 | [V3-04](#v3-04) |
| `Q_ANGLE_MAX` | **不存在** | [V3-47](#v3-47) |
| `Q_ASSIST_ALT` | 存在 | [V6-14](#v6-14) |
| `Q_ASSIST_ANGLE` | 存在 | [V6-14](#v6-14) |
| `Q_ASSIST_SPEED` | 存在 | [V6-14](#v6-14) |
| `Q_AUTOTUNE_AGGR` | 存在 | [V3-02](#v3-02) |
| `Q_AUTOTUNE_AXES` | 存在 | [V3-02](#v3-02)、[V3-03](#v3-03)、[V3-34](#v3-34) |
| `Q_AUTOTUNE_GMBK` | 存在 | [V3-02](#v3-02)、[V3-03](#v3-03) |
| `Q_AUTOTUNE_MIN_D` | 存在 | [V3-02](#v3-02) |
| `Q_A_ACC_P_MAX` | 存在 | [V1-14](#v1-14)、[V3-16](#v3-16)、[V3-43](#v3-43)、[V3-44](#v3-44)、[V5-26](#v5-26)、[V6-09](#v6-09) |
| `Q_A_ACC_R_MAX` | 存在 | [V1-14](#v1-14)、[V3-03](#v3-03)、[V3-16](#v3-16)、[V3-40](#v3-40)、[V3-43](#v3-43)、[V3-44](#v3-44)、[V5-26](#v5-26)、[V6-09](#v6-09) |
| `Q_A_ACC_Y_MAX` | 存在 | [V1-14](#v1-14)、[V3-43](#v3-43)、[V3-44](#v3-44)、[V6-09](#v6-09) |
| `Q_A_ANGLE_MAX` | 存在 | [V3-45](#v3-45)、[V3-46](#v3-46)、[V3-47](#v3-47)、[V3-48](#v3-48)、[V5-07](#v5-07) |
| `Q_A_ANG_LIM_TC` | 存在 | [V3-45](#v3-45)、[V6-09](#v6-09) |
| `Q_A_ANG_PIT_P` | 存在 | [V3-40](#v3-40)、[V3-41](#v3-41)、[V3-42](#v3-42)、[V6-09](#v6-09) |
| `Q_A_ANG_RLL_P` | 存在 | [V1-02](#v1-02)、[V3-01](#v3-01)、[V3-40](#v3-40)、[V3-41](#v3-41)、[V3-42](#v3-42)、[V6-09](#v6-09) |
| `Q_A_ANG_YAW_P` | 存在 | [V3-40](#v3-40)、[V3-41](#v3-41)、[V3-42](#v3-42)、[V6-09](#v6-09) |
| `Q_A_INPUT_TC` | 存在 | [V3-16](#v3-16)、[V3-40](#v3-40)、[V6-09](#v6-09) |
| `Q_A_RATE_FF_ENAB` | 存在 | [V3-06](#v3-06)、[V3-13](#v3-13)、[V3-16](#v3-16)、[V5-26](#v5-26)、[V6-09](#v6-09) |
| `Q_A_RATE_P_MAX` | 存在 | [V5-26](#v5-26)、[V6-09](#v6-09) |
| `Q_A_RATE_R_MAX` | 存在 | [V5-26](#v5-26)、[V6-09](#v6-09) |
| `Q_A_RATE_Y_MAX` | 存在 | [V6-09](#v6-09) |
| `Q_A_RAT_PIT_D` | 存在 | [V3-09](#v3-09)、[V3-10](#v3-10)、[V3-11](#v3-11)、[V3-23](#v3-23)、[V3-26](#v3-26)、[V3-27](#v3-27)、[V3-29](#v3-29)、[V3-30](#v3-30)、[V6-07](#v6-07) |
| `Q_A_RAT_PIT_D_FF` | 存在 | [V3-14](#v3-14)、[V3-22](#v3-22)、[V3-39](#v3-39)、[V6-08](#v6-08) |
| `Q_A_RAT_PIT_FF` | 存在 | [V3-13](#v3-13)、[V6-08](#v6-08) |
| `Q_A_RAT_PIT_FLTD` | 存在 | [V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_PIT_FLTE` | 存在 | [V6-08](#v6-08) |
| `Q_A_RAT_PIT_FLTT` | 存在 | [V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_PIT_I` | 存在 | [V3-12](#v3-12)、[V3-26](#v3-26)、[V3-29](#v3-29)、[V3-32](#v3-32)、[V3-33](#v3-33)、[V6-07](#v6-07) |
| `Q_A_RAT_PIT_IMAX` | 存在 | [V3-12](#v3-12) |
| `Q_A_RAT_PIT_P` | 存在 | [V2-67](#v2-67)、[V3-07](#v3-07)、[V3-08](#v3-08)、[V3-10](#v3-10)、[V3-11](#v3-11)、[V3-23](#v3-23)、[V3-25](#v3-25)、[V3-26](#v3-26)、[V3-27](#v3-27)、[V3-29](#v3-29)、[V3-30](#v3-30)、[V3-31](#v3-31)、[V6-07](#v6-07) |
| `Q_A_RAT_RLL_D` | 存在 | [V3-05](#v3-05)、[V3-06](#v3-06)、[V3-09](#v3-09)、[V3-10](#v3-10)、[V3-11](#v3-11)、[V3-15](#v3-15)、[V3-23](#v3-23)、[V3-24](#v3-24)、[V3-26](#v3-26)、[V3-27](#v3-27)、[V3-29](#v3-29)、[V3-30](#v3-30)、[V6-07](#v6-07) |
| `Q_A_RAT_RLL_D_FF` | 存在 | [V3-05](#v3-05)、[V3-14](#v3-14)、[V3-15](#v3-15)、[V3-22](#v3-22)、[V3-39](#v3-39)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_FF` | 存在 | [V3-05](#v3-05)、[V3-13](#v3-13)、[V3-15](#v3-15)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_FLTD` | 存在 | [V1-02](#v1-02)、[V1-14](#v1-14)、[V3-06](#v3-06)、[V3-09](#v3-09)、[V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_FLTE` | 存在 | [V1-02](#v1-02)、[V3-06](#v3-06)、[V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_FLTT` | 存在 | [V1-02](#v1-02)、[V1-14](#v1-14)、[V3-06](#v3-06)、[V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_I` | 存在 | [V3-05](#v3-05)、[V3-12](#v3-12)、[V3-15](#v3-15)、[V3-26](#v3-26)、[V3-29](#v3-29)、[V3-32](#v3-32)、[V3-33](#v3-33)、[V6-07](#v6-07) |
| `Q_A_RAT_RLL_IMAX` | 存在 | [V3-12](#v3-12)、[V3-32](#v3-32)、[V6-07](#v6-07) |
| `Q_A_RAT_RLL_NEF` | 存在 | [V6-08](#v6-08) |
| `Q_A_RAT_RLL_NTF` | 存在 | [V6-08](#v6-08) |
| `Q_A_RAT_RLL_P` | 存在 | [V1-02](#v1-02)、[V2-67](#v2-67)、[V3-01](#v3-01)、[V3-04](#v3-04)、[V3-05](#v3-05)、[V3-07](#v3-07)、[V3-08](#v3-08)、[V3-10](#v3-10)、[V3-11](#v3-11)、[V3-15](#v3-15)、[V3-23](#v3-23)、[V3-24](#v3-24)、[V3-25](#v3-25)、[V3-26](#v3-26)、[V3-27](#v3-27)、[V3-29](#v3-29)、[V3-30](#v3-30)、[V3-31](#v3-31)、[V3-38](#v3-38)、[V6-07](#v6-07) |
| `Q_A_RAT_RLL_PDMX` | 存在 | [V3-05](#v3-05)、[V6-08](#v6-08) |
| `Q_A_RAT_RLL_SMAX` | 存在 | [V3-05](#v3-05)、[V3-30](#v3-30)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_D` | 存在 | [V3-34](#v3-34)、[V6-07](#v6-07) |
| `Q_A_RAT_YAW_D_FF` | 存在 | [V3-14](#v3-14)、[V3-39](#v3-39)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_FF` | 存在 | [V3-13](#v3-13)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_FLTD` | 存在 | [V3-36](#v3-36)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_FLTE` | 存在 | [V1-14](#v1-14)、[V3-36](#v3-36)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_FLTT` | 存在 | [V3-36](#v3-36)、[V3-37](#v3-37)、[V6-08](#v6-08) |
| `Q_A_RAT_YAW_I` | 存在 | [V3-32](#v3-32)、[V3-33](#v3-33)、[V3-34](#v3-34)、[V3-35](#v3-35)、[V6-07](#v6-07) |
| `Q_A_RAT_YAW_P` | 存在 | [V2-67](#v2-67)、[V3-07](#v3-07)、[V3-08](#v3-08)、[V3-34](#v3-34)、[V3-35](#v3-35)、[V6-07](#v6-07) |
| `Q_A_THR_MIX_MAN` | 存在 | [V1-45](#v1-45) |
| `Q_ENABLE` | 存在 | [V6-03](#v6-03) |
| `Q_ESC_CAL` | 存在 | [V1-24](#v1-24)、[V6-03](#v6-03) |
| `Q_FRAME_CLASS` | 存在 | [V1-13](#v1-13)、[V6-03](#v6-03) |
| `Q_FRAME_TYPE` | 存在 | [V1-13](#v1-13)、[V1-34](#v1-34)、[V1-35](#v1-35)、[V6-03](#v6-03) |
| `Q_FWD_PIT_LIM` | 存在 | [V3-45](#v3-45)、[V5-03](#v5-03) |
| `Q_FWD_THR_GAIN` | 存在 | [V6-12](#v6-12) |
| `Q_FWD_THR_USE` | 存在 | [V3-45](#v3-45)、[V5-03](#v5-03)、[V6-12](#v6-12) |
| `Q_LAND_FINAL_ALT` | 存在 | [V5-46](#v5-46) |
| `Q_LAND_FINAL_SPD` | 存在 | [V5-46](#v5-46) |
| `Q_LOIT_ACC_MAX_M` | 存在 | [V3-48](#v3-48)、[V5-04](#v5-04)、[V5-06](#v5-06)、[V5-25](#v5-25)、[V6-12](#v6-12) |
| `Q_LOIT_ANG_MAX` | 存在 | [V3-48](#v3-48)、[V5-04](#v5-04)、[V5-07](#v5-07)、[V5-25](#v5-25)、[V6-12](#v6-12) |
| `Q_LOIT_BRK_ACC_M` | 存在 | [V5-04](#v5-04)、[V5-08](#v5-08)、[V5-12](#v5-12)、[V6-12](#v6-12) |
| `Q_LOIT_BRK_DELAY` | 存在 | [V5-04](#v5-04)、[V5-09](#v5-09)、[V5-12](#v5-12)、[V6-12](#v6-12) |
| `Q_LOIT_BRK_JRK_M` | 存在 | [V5-04](#v5-04)、[V5-11](#v5-11)、[V5-12](#v5-12)、[V6-12](#v6-12) |
| `Q_LOIT_OPTIONS` | 存在 | [V6-12](#v6-12) |
| `Q_LOIT_SPEED_MS` | 存在 | [V1-02](#v1-02)、[V5-04](#v5-04)、[V5-05](#v5-05)、[V5-10](#v5-10)、[V5-12](#v5-12)、[V5-14](#v5-14)、[V5-24](#v5-24)、[V6-12](#v6-12) |
| `Q_M_BAT_IDX` | 存在 | [V1-33](#v1-33) |
| `Q_M_BAT_VOLT_MAX` | 存在 | [V1-14](#v1-14)、[V1-33](#v1-33)、[V6-10](#v6-10) |
| `Q_M_BAT_VOLT_MIN` | 存在 | [V1-14](#v1-14)、[V1-33](#v1-33)、[V6-10](#v6-10) |
| `Q_M_HOVER_LEARN` | 存在 | [V1-45](#v1-45)、[V3-49](#v3-49)、[V4-23](#v4-23)、[V6-10](#v6-10) |
| `Q_M_PWM_MAX` | 存在 | [V1-26](#v1-26)、[V6-02](#v6-02) |
| `Q_M_PWM_MIN` | 存在 | [V1-26](#v1-26)、[V6-02](#v6-02) |
| `Q_M_PWM_TYPE` | 存在 | [V1-24](#v1-24)、[V1-25](#v1-25)、[V2-09](#v2-09)、[V2-12](#v2-12)、[V2-64](#v2-64)、[V6-02](#v6-02) |
| `Q_M_SPIN_ARM` | 存在 | [V1-27](#v1-27) |
| `Q_M_SPIN_MAX` | 存在 | [V1-28](#v1-28) |
| `Q_M_SPIN_MIN` | 存在 | [V1-27](#v1-27) |
| `Q_M_THST_EXPO` | 存在 | [V1-14](#v1-14)、[V3-45](#v3-45)、[V4-05](#v4-05)、[V6-10](#v6-10) |
| `Q_M_THST_HOVER` | 存在 | [V1-14](#v1-14)、[V1-45](#v1-45)、[V2-38](#v2-38)、[V2-62](#v2-62)、[V3-45](#v3-45)、[V3-49](#v3-49)、[V4-05](#v4-05)、[V4-23](#v4-23)、[V6-10](#v6-10) |
| `Q_M_YAW_HEADROOM` | 存在 | [V3-34](#v3-34)、[V6-07](#v6-07) |
| `Q_OPTIONS` | 存在 | [V1-32](#v1-32)、[V3-17](#v3-17)、[V3-47](#v3-47) |
| `Q_PILOT_ACCEL_Z` | 存在 | [V4-12](#v4-12)、[V5-15](#v5-15)、[V5-33](#v5-33)、[V5-45](#v5-45)、[V5-47](#v5-47)、[V6-11](#v6-11) |
| `Q_PILOT_SPD_DN` | 存在 | [V4-12](#v4-12)、[V5-15](#v5-15)、[V5-32](#v5-32)、[V5-47](#v5-47)、[V6-11](#v6-11) |
| `Q_PILOT_SPD_UP` | 存在 | [V4-12](#v4-12)、[V5-15](#v5-15)、[V5-32](#v5-32)、[V5-47](#v5-47)、[V6-11](#v6-11) |
| `Q_P_ANGLE_MAX` | 存在 | [V3-47](#v3-47)、[V3-48](#v3-48)、[V5-07](#v5-07) |
| `Q_P_D_ACC_D` | 存在 | [V4-05](#v4-05)、[V4-07](#v4-07)、[V4-10](#v4-10)、[V4-16](#v4-16)、[V4-18](#v4-18)、[V4-19](#v4-19)、[V4-20](#v4-20)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V6-11](#v6-11) |
| `Q_P_D_ACC_D_FF` | 存在 | [V4-05](#v4-05)、[V4-08](#v4-08)、[V6-11](#v6-11) |
| `Q_P_D_ACC_FF` | 存在 | [V4-05](#v4-05)、[V4-08](#v4-08)、[V6-11](#v6-11) |
| `Q_P_D_ACC_FLTD` | 存在 | [V4-18](#v4-18)、[V6-11](#v6-11) |
| `Q_P_D_ACC_FLTE` | 存在 | [V4-18](#v4-18)、[V5-34](#v5-34)、[V6-11](#v6-11) |
| `Q_P_D_ACC_FLTT` | 存在 | [V5-34](#v5-34)、[V6-11](#v6-11) |
| `Q_P_D_ACC_I` | 存在 | [V3-21](#v3-21)、[V3-49](#v3-49)、[V4-05](#v4-05)、[V4-07](#v4-07)、[V4-10](#v4-10)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V4-23](#v4-23)、[V4-24](#v4-24)、[V6-11](#v6-11) |
| `Q_P_D_ACC_IMAX` | 存在 | [V4-21](#v4-21)、[V4-23](#v4-23)、[V4-24](#v4-24)、[V6-11](#v6-11) |
| `Q_P_D_ACC_P` | 存在 | [V1-02](#v1-02)、[V3-01](#v3-01)、[V3-21](#v3-21)、[V3-49](#v3-49)、[V4-01](#v4-01)、[V4-05](#v4-05)、[V4-06](#v4-06)、[V4-07](#v4-07)、[V4-10](#v4-10)、[V4-16](#v4-16)、[V4-18](#v4-18)、[V4-19](#v4-19)、[V4-20](#v4-20)、[V4-21](#v4-21)、[V4-22](#v4-22)、[V5-31](#v5-31)、[V6-11](#v6-11) |
| `Q_P_D_ACC_SMAX` | 存在 | [V4-22](#v4-22)、[V6-11](#v6-11) |
| `Q_P_D_JERK` | **不存在** | [V5-34](#v5-34) |
| `Q_P_D_POS_P` | 存在 | [V1-02](#v1-02)、[V3-49](#v3-49)、[V4-01](#v4-01)、[V4-06](#v4-06)、[V4-31](#v4-31)、[V4-32](#v4-32)、[V4-33](#v4-33)、[V4-34](#v4-34)、[V5-29](#v5-29)、[V5-31](#v5-31)、[V5-35](#v5-35)、[V5-36](#v5-36)、[V6-11](#v6-11) |
| `Q_P_D_VEL_D` | 存在 | [V4-25](#v4-25)、[V4-28](#v4-28)、[V6-11](#v6-11) |
| `Q_P_D_VEL_FF` | 存在 | [V3-13](#v3-13)、[V4-25](#v4-25)、[V4-29](#v4-29)、[V6-11](#v6-11) |
| `Q_P_D_VEL_FLTD` | 存在 | [V4-25](#v4-25)、[V4-28](#v4-28) |
| `Q_P_D_VEL_FLTE` | 存在 | [V4-25](#v4-25) |
| `Q_P_D_VEL_I` | 存在 | [V4-25](#v4-25)、[V4-29](#v4-29)、[V6-11](#v6-11) |
| `Q_P_D_VEL_IMAX` | 存在 | [V4-25](#v4-25) |
| `Q_P_D_VEL_P` | 存在 | [V1-02](#v1-02)、[V3-01](#v3-01)、[V3-21](#v3-21)、[V3-49](#v3-49)、[V4-01](#v4-01)、[V4-06](#v4-06)、[V4-25](#v4-25)、[V4-26](#v4-26)、[V4-27](#v4-27)、[V4-28](#v4-28)、[V4-30](#v4-30)、[V5-31](#v5-31)、[V6-11](#v6-11) |
| `Q_P_JERK_D` | 存在 | [V4-33](#v4-33)、[V5-34](#v5-34)、[V5-44](#v5-44)、[V6-11](#v6-11)、[V6-13](#v6-13) |
| `Q_P_JERK_NE` | 存在 | [V5-26](#v5-26)、[V6-12](#v6-12)、[V6-13](#v6-13) |
| `Q_P_NE_JERK` | **不存在** | [V5-26](#v5-26) |
| `Q_P_NE_POS_P` | 存在 | [V1-02](#v1-02)、[V4-35](#v4-35)、[V5-23](#v5-23)、[V5-27](#v5-27)、[V5-28](#v5-28)、[V5-29](#v5-29)、[V5-30](#v5-30)、[V6-12](#v6-12) |
| `Q_P_NE_VEL_D` | 存在 | [V5-16](#v5-16)、[V5-19](#v5-19)、[V5-20](#v5-20)、[V6-12](#v6-12) |
| `Q_P_NE_VEL_D_FF` | **不存在** | [V5-17](#v5-17) |
| `Q_P_NE_VEL_FF` | 存在 | [V5-16](#v5-16)、[V5-22](#v5-22)、[V6-12](#v6-12) |
| `Q_P_NE_VEL_FLTD` | 存在 | [V5-16](#v5-16) |
| `Q_P_NE_VEL_FLTE` | 存在 | [V5-16](#v5-16) |
| `Q_P_NE_VEL_FLTT` | **不存在** | [V5-17](#v5-17) |
| `Q_P_NE_VEL_I` | 存在 | [V5-16](#v5-16)、[V5-20](#v5-20)、[V5-21](#v5-21)、[V6-12](#v6-12) |
| `Q_P_NE_VEL_IMAX` | 存在 | [V5-16](#v5-16)、[V5-21](#v5-21)、[V6-12](#v6-12) |
| `Q_P_NE_VEL_P` | 存在 | [V1-02](#v1-02)、[V3-01](#v3-01)、[V4-35](#v4-35)、[V5-08](#v5-08)、[V5-16](#v5-16)、[V5-19](#v5-19)、[V5-20](#v5-20)、[V6-12](#v6-12) |
| `Q_RTL_MODE` | 存在 | [V1-30](#v1-30) |
| `Q_TAILSIT_ENABLE` | 存在 | [V6-03](#v6-03) |
| `Q_TILT_ENABLE` | 存在 | [V6-03](#v6-03) |
| `Q_TRANSITION_MS` | 存在 | [V6-14](#v6-14) |
| `Q_TRANS_DECEL` | 存在 | [V5-39](#v5-39) |
| `Q_TRIM_PITCH` | 存在 | [V1-17](#v1-17) |
| `Q_WP_ACC` | 存在 | [V5-37](#v5-37)、[V5-39](#v5-39)、[V5-40](#v5-40)、[V5-42](#v5-42)、[V6-13](#v6-13) |
| `Q_WP_ACC_CNR` | 存在 | [V5-42](#v5-42)、[V6-13](#v6-13) |
| `Q_WP_ACC_Z` | 存在 | [V5-45](#v5-45)、[V5-47](#v5-47)、[V6-13](#v6-13) |
| `Q_WP_JERK` | 存在 | [V5-38](#v5-38)、[V5-39](#v5-39)、[V5-40](#v5-40)、[V6-13](#v6-13) |
| `Q_WP_RADIUS_M` | 存在 | [V5-37](#v5-37)、[V5-41](#v5-41)、[V6-13](#v6-13) |
| `Q_WP_SPD` | 存在 | [V1-02](#v1-02)、[V5-37](#v5-37)、[V5-39](#v5-39)、[V5-40](#v5-40)、[V6-13](#v6-13) |
| `Q_WP_SPD_DN` | 存在 | [V5-37](#v5-37)、[V5-46](#v5-46)、[V5-47](#v5-47)、[V6-13](#v6-13) |
| `Q_WP_SPD_UP` | 存在 | [V5-37](#v5-37)、[V5-46](#v5-46)、[V5-47](#v5-47)、[V6-13](#v6-13) |
| `Q_WVANE_ENABLE` | 存在 | [V5-14](#v5-14) |
| `Q_WVANE_GAIN` | 存在 | [V5-14](#v5-14) |
| `RC1_MAX` | 存在 | [V1-21](#v1-21) |
| `RC1_MIN` | 存在 | [V1-21](#v1-21) |
| `RC1_TRIM` | 存在 | [V1-21](#v1-21) |
| `RC2_REVERSED` | 存在 | [V1-46](#v1-46) |
| `RC3_MIN` | 存在 | [V1-21](#v1-21) |
| `RC_FS_TIMEOUT` | 存在 | [V1-32](#v1-32) |
| `RC_PROTOCOLS` | 存在 | [V1-07](#v1-07)、[V1-23](#v1-23) |
| `RLL_RATE_P` | 存在 | [V3-01](#v3-01) |
| `ROLL_LIMIT_DEG` | 存在 | [V3-47](#v3-47) |
| `RPM1_ESC_MASK` | 存在（A8 清單未列：被上層 ENABLE／TYPE 隱藏） | [V2-11](#v2-11) |
| `RPM1_TYPE` | 存在 | [V2-11](#v2-11)、[V6-06](#v6-06) |
| `SCHED_LOOP_RATE` | 存在 | [V1-25](#v1-25)、[V2-46](#v2-46) |
| `SERIAL1_PROTOCOL` | 存在 | [V1-23](#v1-23) |
| `SERIAL2_PROTOCOL` | 存在 | [V1-07](#v1-07)、[V1-23](#v1-23) |
| `SERIAL3_BAUD` | 存在 | [V1-06](#v1-06)、[V1-23](#v1-23) |
| `SERIAL3_PROTOCOL` | 存在 | [V1-06](#v1-06)、[V1-23](#v1-23) |
| `SERIAL6_BAUD` | 存在 | [V1-08](#v1-08)、[V1-23](#v1-23) |
| `SERIAL6_PROTOCOL` | 存在 | [V1-08](#v1-08)、[V1-23](#v1-23) |
| `SERVO1_FUNCTION` | 存在 | [V1-22](#v1-22)、[V1-35](#v1-35)、[V6-02](#v6-02) |
| `SERVO1_REVERSED` | 存在 | [V1-36](#v1-36) |
| `SERVO2_FUNCTION` | 存在 | [V1-35](#v1-35) |
| `SERVO3_FUNCTION` | 存在 | [V1-35](#v1-35) |
| `SERVO4_FUNCTION` | 存在 | [V1-35](#v1-35) |
| `SERVO5_FUNCTION` | 存在 | [V1-22](#v1-22)、[V1-34](#v1-34)、[V1-35](#v1-35) |
| `SERVO5_REVERSED` | 存在 | [V1-36](#v1-36) |
| `SERVO_BLH_BDMASK` | 未確認（依板子編譯設定） | [V2-12](#v2-12)、[V2-21](#v2-21) |
| `SERVO_BLH_POLES` | 未確認（依板子編譯設定） | [V2-13](#v2-13) |
| `SERVO_BLH_RVMASK` | 未確認（依板子編譯設定） | [V1-36](#v1-36) |
| `SERVO_DSHOT_ESC` | 存在 | [V1-25](#v1-25)、[V2-14](#v2-14)、[V2-15](#v2-15)、[V6-06](#v6-06) |
| `SERVO_DSHOT_RATE` | 存在 | [V1-25](#v1-25)、[V2-12](#v2-12) |
| `THR_FAILSAFE` | 存在 | [V1-32](#v1-32) |
| `THR_FS_VALUE` | 存在 | [V1-32](#v1-32) |
| `WP_RADIUS` | 存在 | [V5-41](#v5-41) |

---

產生方式：由六支影片的第一輪最終條目（產生當天 workflow 暫存目錄裡的 JSON，已不保留，不當出處）以腳本轉成本檔，再做 §9.1 所列的改寫（含 2026-10-26 依審查意見的修改與第二輪字幕核對後的逐節修改）與 Markdown 排版（參數名加 code 標記、網址加角括號）。條目內容的出處是影片連結＋時間戳、官方頁面＋wiki commit、874611a 檔名:行號與 [`data/`](./data/README.md)。
