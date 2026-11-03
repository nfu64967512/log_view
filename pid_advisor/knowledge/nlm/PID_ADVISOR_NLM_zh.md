# PID 調參顧問知識庫：NotebookLM 第九輪諮詢（官方流程、notch、垂直加速度尺度、P:D 判讀、Copter→大槳 4+1、yaw 與自動調參）

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../../PORTING.md)。

- 日期：2026-10-27。依據：CLAUDE#13（階段性結論主動問 NotebookLM；引文逐字核對；回答只當線索）。
- 受檢的階段性結論：`pid_advisor/knowledge/quadplane_tuning_rules.md`（§2 流程、§3 R1–R16、§5 移植清單）、`experience_table.md`、`official_docs_notes.md`
  （§4.1 C1–C4 等）。**本輪沒有改 `pid_advisor/knowledge/*.md`**；和知識庫有衝突的地方只列在 §3.2。
- 筆記本：「VTOL群飛編隊規劃」`66502048-873d-4890-abba-e36dab184d12`，2026-10-27 共 **203 個來源**。**排除 9 個、用 194 個**
  （排除 2 份 AI 生成的整理報告、2 份本專案自編的非文獻、5 個空來源；比照第五輪；清單在 `pid_advisor_round9/source_scope.json`）。
  跟調參直接相關的來源：《Tuning Process Instructions》（下稱 TP）與它的 wiki rst、《QuadPlane VTOL Tuning Overview》（OV）、《VTOL QUICKTUNE》（QT）、
  《Tips for Improving QuadPlane Safe Operation》（Tips）、《Building a QuadPlane》（BQ）、《QuadPlane Parameter setup》（QP）、《Tailsitter VTOL Tuning》、
  YouTube《Quad VTOL Fixed Wing PID Tuning Tutorial (ArduPilot) | Step-by-Step Setup for Stable Flight》（下稱 YT；文字層只有約 2,360 字的英文 ASR 字幕）。
  **Chris Rosser 的 6 支 ArduCopter 影片不在筆記本裡**。
- 做法：6 題（P1–P6），**開一段新對話**依序追問（`conversation_id 722074e9-5f23-4ba8-a3b8-eccb13663242`，6 輪，沒有超過 10 輪的視窗）。
  題目用中文、技術名詞保留英文；每題後面接 `docs/nlm/ask.py` 的 RULES 字串（工具啟動時逐字比對，相同才送出），另加一句「【逐字】原文保留英文、不要翻譯」。
  題目的「背景」段都標明是本專案自己的整理、不是文獻。
- **使用者自己的對話沒有被動到**：筆記本原本只有一段對話 `251c0cb6…`（turn_count 10，已滿視窗；更早的輪次 NotebookLM 已經不回傳，本輪也拿不到）。
  提問前先用 `nlm chats get --json` 整段備份（`raw/user_thread_before_round9.json`），問完再抓一次（`raw/user_thread_after_round9.json`）：
  turn_count 都是 10，transcript 逐位元相同，`is_active` 仍是它。本輪的新對話在 `chats list` 裡看不到，`chats get` 也回 0 輪（`raw/round9_thread.json`）；
  回答全文以 `raw/P1.json`–`P6.json` 為準（`P5.json` 的 YT 逐字引文與作者數值 2026-11-03 已遮蔽，推送前也改寫了本地 commit，遮蔽前的版本不在任何分支的歷史裡；見 §3.2 表後）。
- 工具：提問 `nlm notebook query --json --new-conversation／--conversation-id --source-ids …`（nlm CLI 0.11.7），取原文 `nlm source content --json`。
  腳本 `pid_advisor_round9/tools/ask.py`；核對 `tools/verify.py`（與第六輪 `r4d_prototype_round6/tools/verify.py` 逐位元相同，sha256 `a193dd44…`）＋
  `tools/verify_backtick.py`（verify.py 不抽反引號，P6 的換算式放在反引號裡，另外核對）。**沒有加入或刪除來源、沒有改筆記本設定、沒有建立筆記或 studio 產物。**
- **引文逐字核對**：回答中引號內的文字逐條比對 18 個來源的原始文字層（sha256 與字數在 `pid_advisor_round9/text_layers.json`；核對用的文字層原文只放在 session scratchpad，不進 repo。但 `raw/P*.json` 的 `references` 是 NotebookLM 回傳的引文欄位，本身就含各來源的大段文字；其中 YT 的整份字幕在 `P5.json`，2026-11-03 已遮蔽，見 §3.2 表後）。
  不計：來源標題 19 則、步驟名 5 則、少於 30 個英數字的片語 26 則。**內容引文 108 則：自動通過 107**（完全逐字 85、格式不敏感 17、以 … 分段依序出現 5），
  **1 則 near**：P1#31 把原文的 "A optimum tune" 改成 "An optimum tune"，只差一個字母；同一句在 P2#4 逐字正確 ⇒ 人工判定內容相同。**歸屬不符 0**。
- 開工前讀過、本輪**沒有重問**的：`docs/nlm/` 第一至第八輪結果（都不是調參題）、HANDOFF_zh.md §9B.4 與 `NLM_SIMULATOR_REQUIREMENTS_zh.md` §4「筆記本沒有的主題」
  （`SIM_*`、`.apj`、WSL 等一概沒問）。
- 不開序列埠、不起 SITL；本輪也沒有讀 874611a 原始碼，報告裡的 874611a 行號一律直接引自 KB（KB 寫的是讀碼結論，沒有飛行驗證）。
- 著作權：本報告引用外部來源只取 15 字以內的短句，其餘改寫並標 `[Pn#k]`；NotebookLM 回答全文在原始紀錄 JSON（`P5.json` 例外：YT 部分 2026-11-03 已遮蔽）。

## 0. 讀法

| 標示 | 意思 |
|---|---|
| 【NLM】 | NotebookLM 的說法（錯誤集中在 §4） |
| 【判斷】 | 整理者讀過原文之後的判斷 |
| 【推論】 | 原文沒寫，是推出來的 |
| "…" [Pn#k] | 核對過的原文短句；`pid_advisor_round9/raw/Pn.verify.json` 的 `quote_checks` 第 k 條（`i` 欄） |
| [Pn·bt] | `raw/Pn.verify_backtick.json` 的反引號引文 |
| KB | 本專案知識庫 `pid_advisor/knowledge/`；R 編號＝`quadplane_tuning_rules.md` 的判讀規則 |

---

## 1. 一眼看懂

1. **知識庫的主幹沒有被推翻**。官方 13 步的名稱與順序、notch 放在 QHOVER 穩定之後與 Step 10 之前、`Q_P_ACCZ_*`→`Q_P_D_ACC_*` 的尺度差 10 倍、
   Step 7 的 P:I＝1:2、Step 10 的步幅與「I 跟著 P」、Step 11 的停止條件、yaw bias 門檻與修機構、Step 3／Step 13 的 yaw P 換算式分母差 100 倍——
   筆記本都有逐字原文，和 KB 一致（§3.1，32 項）。
2. **有三處官方說法 KB 沒收、和 KB 的流程有張力**（§3.2）：
   - Tips 頁說 Step 10 用 QuickTune 比用遙控器手調好（"QuickTune LUA script is preferable to manual TX tuning" [P1#23]）；KB 照 TP 寫「手調在前、自動調參在 Step 12」。
   - QT 頁說可以**先不做 notch** 就跑 QUICKTUNE 得到初步調參，之後再設濾波、重調（[P1#24]，NLM 把這句讀錯了，見 §4 E2）；KB 寫「Step 10 前 notch 要先設好」。
   - YT 影片說大翼展、剛性不足的機體 D 太高會高頻抖、很多大機 D 調成 0 [P5#19]；TP 是 D 先加到振盪再退，notch 做好後 D 常比預設大很多 [P5#21]。
   三處都是官方或影片之間的說法差異，**不是 KB 讀錯官方**；要不要改 KB，留給維護者決定（§5）。
   **2026-11-03：使用者同意，三處都已併進 KB**（處理方式見 §3.2 表後與 §5）。
3. **「Copter 小機經驗不可直接移植到大槳 4+1」筆記本沒有直接原文**（Rosser 影片不在筆記本裡）。只有旁證：BQ 說多數 QuadPlane 的 yaw 權限不如小四軸 [P5#9]；
   QP 說重機調高迴圈頻率沒有好處 [P5#10]；TP 的表只列到 20 吋（`INS_GYRO_FILTER`）／30 吋（角加速度），22 吋怎麼處理沒說；YT 作者自己說數值只能參考 [P5#20]。
4. **P:D 比值判讀法筆記本沒有**（NLM 照實說「來源中沒有」）；官方的停止條件是振盪與明顯過衝 [P4#4][P4#5]，和 KB R1 一致。
5. **NotebookLM 這輪的錯誤不多但要記**：把 QAUTOTUNE 的「8 分鐘電量」講成所有自動調參的前提、把 QT 的 "without this step" 讀成手調、
   把 tailsitter 頁的油門型 notch 講成「沒有 ESC 遙測時的建議」、把 `Q_A_RAT_YAW_P` 叫成輸入整形參數（§4，共 8 條）。

---

## 2. 每題回答摘要與核對

### P1 官方 13 步的順序與前提（內容引文 17：通過 16、near 1；另有步驟名 5）

- 【NLM】13 步名稱與順序和 KB 列的完全一致，沒有漏。TP 的步驟名逐字對得上（`text` 裡 Step 1–13 的標題）。
- 前提：初始調參在最靈活構型（最小起飛重、滿電）[P1#13]；Step 10 開頭要回頭確認前面步驟都完成、notch 已設好 [P1#14]；
  notch 在 QHOVER 無振盪之後 [P1#16]；Step 11 判斷是否足以做轉換飛行或自動調參 [P1#17]。
- (a) 重大變更後一律 QSTABILIZE [P1#19]、空中測過高度控制器前不用 QHOVER 起飛 [P1#15]：有原文。
- (b) 不建議直接跳自動調參、多數要先手調 [P1#22]：有原文。NLM 另外找出 Tips 頁的 "In step 10, using the QuickTune LUA script is preferable…" [P1#23]
  與 QT 頁 "You may run QUICKTUNE without this step…" [P1#24] ——見 §3.2 C-1、C-2，以及 §4 E2。
- (c) 轉換另排：TP 說 Step 11 是看夠不夠做轉換飛行 [P1#17]；Tips 頁說第一次固定翼飛行要校空速、照固定翼調參頁 [P1#26]。沒有矛盾。
- OV 與 TP：OV 自己說一般 QuadPlane 照 TP [P1#27]；OV 的粗順序是 rate P → QHOVER → QLOITER → Auto [P1#28]，和 TP 不同（＝KB C1）。
- 【判斷】NLM 在 (2) 說 Step 12 前提是「電池至少 8 分鐘」——原文的 8 分鐘只對 QAUTOTUNE [P6#10]（§4 E1）。

### P2 notch 的位置、收資料、模式（內容引文 8：全通過）

- 位置與前提：QHOVER 無振盪之後 [P2#0]、Step 10 之前且要先設好 [P2#1]。
- 收資料：無桿量懸停 2 分鐘、`INS_LOG_BAT_MASK` 設 1 以開 FFT 記錄 [P2#2]。（KB `official_docs_notes.md` Step 9 已有同樣內容；
  KB 規則檔寫「只記主 IMU」＝遮罩 1，一致。）
- 理由：OV "A optimum tune will be obtained on the D terms" 要先最佳化濾波 [P2#4]；TP 說 notch 設好後 D 常可比預設大很多、10 倍不罕見 [P2#5]；
  QT 也要求先做 notch [P2#6]。
- notch 後調高 `INS_GYRO_FILTER`：【NLM】來源中沒有。【判斷】在 18 個本機文字層裡搜 `INS_GYRO_FILTER` 與 increase／raise／higher 同時出現的段落：0 段。和 KB B-18「官方沒有這一步」一致。
- 沒有轉速遙測時的模式：NLM 只找到 tailsitter 頁一句提到油門型 notch [P2#7]，原文沒有「沒有 ESC 遙測」這個條件（§4 E3）。前推 ESC 拉低平均、VTOL 與固定翼模式的陷波差別：來源中沒有。
- 看不出來的振盪：TP 原文說 QuadPlane 的結構可能讓振盪從外觀看不出來，要看 `RATE`、`PIQR`、`PIQP` [P2#8]。

### P3 垂直加速度改名與尺度、Step 7（內容引文 7：全通過）

- 改名與尺度：TP 的 note "In Plane 4.6 and earlier … scaled 10x larger" [P3#0]。【判斷】原文只說「4.6 以前」，沒說「4.7 起」；4.7 起是推出來的。
- Step 7 公式：地面設定、最好上鎖 [P3#1]；本機文字層逐字有 "Q_P_D_ACC_I to 0.2 x Q_M_THST_HOVER"、"Q_P_D_ACC_P to 0.1 x Q_M_THST_HOVER"（中間夾連結，verify.py 計為短片語，整理者另外查過）⇒ P:I＝1:2。
- QHOVER 起伏：`Q_P_D_POS_P`、`Q_P_D_VEL_P` 可能要減 50% [P3#4]。
- OV「不要調高」："These values should never be increased" [P3#5]；那一段用新名稱。【NLM，標推論】範例數字是舊尺度——和 KB C4 的判斷一致（KB 依 wiki commit diff）。
- `.param`／GCS 寫舊名會不會換算：【NLM】來源中沒有（KB 的依據是 874611a `AP_Param.cpp`）。
- 懸停學習：`Q_M_HOVER_LEARN` 設 2（本機文字層有 "Check Q_M_HOVER_LEARN is set to 2"）；只在姿態沒被命令超過 5° 達 2 秒時才學 [P3#7]；至少懸停 30 秒 [P3#8]；
  正常 0.3–0.6，偏高代表推力不足、槳流被擋或 yaw bias [P3#9]。

### P4 P:D 判讀、Step 10／11（內容引文 22：全通過；另有來源標題 19 則不計）

- P:D 比值、峰值比：【NLM】來源中沒有。官方是以「明顯過衝或振盪就停」判斷 [P4#4][P4#5]；看不出來的振盪要看 log [P4#7]。
- Step 10：先 roll 後 pitch [P4#9]；D 每次 +50% 到振盪 [P4#11] → 每次 −10% 到振盪消失 [P4#13] → 再減 25%；P 同樣三步 [P4#16][P4#18]；
  每次改 P，"set the corresponding I term equal to the P term" [P4#21]；低風、GPS 好、小幅 twitch [P4#23]；振盪時平順收油門降落 [P4#24]。
- Step 11：小輸入→對角→滿桿；明顯過衝或振盪就停 [P4#26]；`Q_A_RATE_FF_ENAB` 設 0 單獨測穩定迴路 [P4#28]，測完設回 1 [P4#32]。
- FF：升力馬達不傾轉時 pitch 與 yaw 的 rate FF 為 0、P/I/D 主導 [P4#34][P4#36][P4#37]；yaw 因構型差異大常需調 [P4#41]。
- Log：`RATE`／`PIQR`／`PIQP` [P4#44]；OV 的 `ATT` DesRoll 對 Roll、DesPit 對 Pitch [P4#46]。
- 【判斷】這題的內容 KB `official_docs_notes.md` Step 10、11 全都有，逐項一致。

### P5 Copter 小機 → 大槳 4+1（內容引文 24：全通過，其中 5 則是以 … 拼接的分段引文）

- 依槳徑的表：`INS_GYRO_FILTER` 列 5／10／20 吋 [P5#0]；`Q_A_ACC_P_MAX`／`R_MAX` 列 10／20／30 吋 [P5#1][P5#2]；`Q_A_ACC_Y_MAX` 列 6–30 吋 [P5#3]；
  推力 expo 列 5／10／20 吋（業餘機）[P5#5]。22 吋這種不在表上的槳徑：【NLM】來源中沒有；它補的「內插或取較保守值」是推論。
- 差異的旁證：BQ "most QuadPlanes do not have as robust YAW authority" [P5#9]；QP 迴圈頻率 300、重機不受益 [P5#10]；SPIN 選線性子區間 [P5#11]；
  油門升高或前推啟動的電壓下陷在 QuadPlane 很常見 [P5#13]；懸停學習條件 [P5#15]。
- YT 影片：先確認飛控修正方向正確再起飛 [P5#17]；聽聲音判斷高頻抖動、調小 P [P5#18]；大翼展、3D 列印機剛性差，D 太高會高頻抖、很多大機 D 調成 0 [P5#19]；
  作者說數值只能參考 [P5#20]。【NLM】與 TP 有衝突：TP 說 notch 做好後 D 可以大很多 [P5#21]、Step 10 是 D 先加到振盪。
  【判斷】YT 的字幕像是中文口述再轉成英文的 ASR（"intelligent feedback"、"hammering fix" 等用詞），飛控型號只聽得出「743」，機體與韌體版本都不明；只能當線索。
- 大型 QuadPlane 的 yaw 權限：刻意把馬達傾 1–2°（H 向內、X 與 + 向外）[P5#22]；TP 也說大型 QuadPlane 常要這樣做 [P5#23]、X 外 H 內 [P5#24]；
  機架抗扭 [P5#26]。`Q_M_YAW_HEADROOM`：筆記本只有 master 版 `AP_MotorsMatrix.cpp` 的程式碼片段 [P5#27]，沒有官方說明。

### P6 yaw bias、自動調參、換算式、PID 濾波（內容引文 21＋反引號 9：全通過）

- Step 8：看懸停 log 的 `RATE.YOut` [P6#0]；無風無桿量時超過 0.1 就是 yaw 不對稱要修 [P6#1]；馬達傾角 X 外 H 內 [P6#2]、機構改善 [P6#3]、有些機改 H 型比較好 [P6#4]。
- 自動調參：QAUTOTUNE 已非建議、多數韌體沒編 [P6#5]；QT 說 QUICKTUNE 比較安全、QAUTOTUNE 只給專家用 [P6#6]；QT 要先做 TP Step 1–11、在 Step 12 用 [P6#9]；
  QAUTOTUNE 一次一軸 [P6#11]、電量不到 8 分鐘垂直飛行就不建議 [P6#10]；QUICKTUNE 用 `QWIK_AXES` 選軸 [P6#13]。
- QT 頁重點：QLOITER 起飛到約 3 m [P6#14]；用開關存、或等 `QWIK_AUTO_SAVE` [P6#16][P6#17]；**預設會依 `INS_GYRO_FILTER` 一起調部分 PID 濾波** [P6#18]；
  開關打 low 停止並還原 [P6#20]、搖桿重新定位會暫停 [P6#21]、晃動超過 `QWIK_ANGLE_MAX` 自動中止 [P6#22]。
- 換算式：Step 3 是 `0.5 x Q_A_ACC_Y_MAX / 45` [P6·bt]；Step 13 是 `/ 4500`，並把 `Q_A_RAT_YAW_P` 寫成 "yaw rate x 45 degrees/s" [P6·bt] ⇒ **分母差 100 倍**，和 KB C3 一致。
  NLM 的「Step 13 是 centidegree 殘留」是推論（KB 也只列為推論）。
- PID 濾波：RLL／PIT 的 FLTD、FLTT 與 `Q_A_RAT_YAW_FLTT` 都是 `INS_GYRO_FILTER / 2`；`Q_A_RAT_YAW_FLTE` 依向量偏航或其他 QuadPlane 二選一 [P6·bt]；
  Step 3 沒有列 `Q_A_RAT_YAW_FLTD`（本機文字層搜尋 0 次）。

---

## 3. 與知識庫對照

### 3.1 一致（筆記本有逐字原文支撐 KB 的結論）

| # | KB 的結論 | KB 位置 | 筆記本原文 |
|---|---|---|---|
| K1 | 官方 13 步的名稱與順序 | 規則檔 §2 #1–#13 | TP 標題（P1） |
| K2 | 初始調參在最靈活構型（最小起飛重、滿電） | §2 #3 | [P1#13] |
| K3 | Step 10 前要完成前面步驟，且 notch 已設好 | R4、R13、§2 #9／#10 | [P1#14][P2#1] |
| K4 | 重大變更後 QSTABILIZE；高度控制器測過前不用 QHOVER 起飛 | R11、§2 #4／#16 | [P1#19][P1#15] |
| K5 | 不建議直接跳自動調參，多數要先手調 | R13、§5 #10 | [P1#22][P6#7] |
| K6 | 轉換不在 13 步內，Step 11 評估通過後另排 | §2 #15 | [P1#17] |
| K7 | OV 的粗順序與 TP 不同，OV 指向 TP | `official_docs_notes.md` C1 | [P1#27][P1#28] |
| K8 | notch 在 QHOVER 無振盪後；無桿量懸停 2 分鐘、`INS_LOG_BAT_MASK`＝1 | §2 #9、B-02 | [P1#16][P2#2] |
| K9 | 濾波先最佳化 D 才調得好；notch 好後 D 可比預設大很多 | R4、B-01、B-19 | [P2#4][P2#5] |
| K10 | notch 後調高低通是影片作者的步驟，官方沒有 | §2 #9c、B-18 | 來源中沒有（本機文字層也 0 段） |
| K11 | QuadPlane 振盪可能外觀看不出，看 `RATE`／`PIQR`／`PIQP` | §2 #10、§4 | [P2#8] |
| K12 | `Q_P_ACCZ_*` 舊名尺度大 10 倍 | §0.3、§5 #2 | [P3#0] |
| K13 | Step 7 依懸停值設 P、I（P:I＝1:2）、在地面設 | §0.3、R9 | [P3#1]＋文字層 0.1×／0.2× |
| K14 | QHOVER 起伏先下調 `Q_P_D_POS_P`、`Q_P_D_VEL_P` | R3、§5 #3 | [P3#4] |
| K15 | OV「never be increased」；範例數字是舊尺度 | §0.3、C4 | [P3#5]（尺度部分是 NLM 推論，與 KB 同） |
| K16 | 懸停學習的條件、收斂時間、0.3–0.6、偏高的意義 | R2、§5 #13 | [P3#7][P3#8][P3#9] |
| K17 | 官方停止條件是振盪與明顯過衝，不是 P:D 比值 | R1 | [P4#4][P4#5]；P:D 法來源中沒有 |
| K18 | Step 10：先 roll 後 pitch、D 先 P 後、+50%／−10%／再 −25%、I＝P | §2 #10、R9、R15 | [P4#9]–[P4#21] |
| K19 | Step 11 兩種測試、`Q_A_RATE_FF_ENAB` 測完設回 | §2 #11 | [P4#26][P4#28][P4#32] |
| K20 | 升力馬達不傾轉 ⇒ rate FF 為 0、P/I/D 主導；yaw 另外對待 | §5 #4、R15 | [P4#34][P4#36][P4#37][P4#41] |
| K21 | Log 判讀：`RATE`、`PIQR`／`PIQP`、`ATT` DesRoll 對 Roll | R1、§2 #10 | [P4#44][P4#46] |
| K22 | 依槳徑的表；`INS_GYRO_FILTER` 只列到 20 吋，22 吋內插不是官方數字 | §0.2、§2 #3 | [P5#0]–[P5#3]；不在表上的槳徑：來源中沒有 |
| K23 | 啟用 QuadPlane 預設迴圈 300 Hz，重機調高沒有好處 | §5 #16 | [P5#10] |
| K24 | yaw bias：`RATE.YOut` 無風超過 0.1 ⇒ 修機構；大機刻意傾馬達、X 外 H 內；機架抗扭 | R2、R15、A-07 | [P6#0]–[P6#4][P5#23][P5#24][P5#26] |
| K25 | QUICKTUNE 是建議方法；QAUTOTUNE 已非建議、多數韌體沒編 | §5 #10、§0.3 | [P6#5][P6#6] |
| K26 | QAUTOTUNE 一次一軸、電量 8 分鐘 | `official_docs_notes.md` Step 12 | [P6#10][P6#11] |
| K27 | QUICKTUNE 預設會連 PID 濾波一起設（KB 依 874611a `QWIK_AUTO_FILTER`） | R4、R14 | [P6#18]（**現在多了官方原文**） |
| K28 | Step 3 與 Step 13 的 yaw P 換算式分母差 100 倍 | `official_docs_notes.md` C3 | [P6·bt] |
| K29 | FLTD／FLTT＝`INS_GYRO_FILTER`/2；`YAW_FLTE` 依構型二選一（4+1 走「其他」） | §2 #3 | [P6·bt] |
| K30 | 推力曲線要線性；電壓下陷在 QuadPlane 很常見 | §2 #1、§4 | [P5#13] |
| K31 | 多數 QuadPlane 的 yaw 權限比小四軸弱 | R15、§5 | [P5#9]（BQ；KB 沒引這頁） |
| K32 | 影片數字不當建議值，只移植方法 | R12 | YT 作者自己也說只能參考 [P5#20]（旁證） |

另兩點小差異，**不算衝突**：
- KB `official_docs_notes.md` Step 1 說推力 expo 要看頁面的槳徑**圖**、「本檔不轉錄數值」；文字層其實也有文字列出的數值 [P5#5]。依 KB §0.4 數字政策可以記成〔官方原文〕，要不要補由維護者決定。
- TP Step 2 的表列了 `Q_M_SPIN_MAX` 的值；KB 寫「業餘機用預設通常就可以、專業機依推力台」。這個值和 874611a 預設是否相同，本輪沒有核對。

### 3.2 衝突或張力（第九輪只列出、不改 KB；2026-11-03 已處理，見表後）

| # | 筆記本的說法 | KB 的說法 | 判斷 |
|---|---|---|---|
| C-1 | Tips 頁：Step 10 用 QuickTune 比遙控器手調或 AUTOTUNE 好 [P1#23] | 規則檔 §2 #10／#12、R13、§5 #10：照 TP，先手調（Step 10）、自動調參在 Step 12 | 官方頁之間說法不同：TP Step 10 要手調 [P1#22]、QT 頁要先做 Step 1–11 再在 Step 12 用 [P6#9]，Tips 頁卻把 QuickTune 放進 Step 10。KB 只照 TP，**沒有記 Tips 頁的說法**。 |
| C-2 | QT 頁：可以先不做 notch 就跑 QUICKTUNE 得到初步調參；機體連穩定懸停都做不到時，去看手調那一節；之後設濾波、重調 [P1#24] | R4、§2 #9／#10：notch 在 Step 10 前要先設好 | 官方提供了「先 QUICKTUNE → 再 notch → 再重調」的替代路徑；KB 沒收（KB §6 #4 已註明 QT 頁沒讀）。和 TP 的 Step 10 前提並存，不是 KB 讀錯 TP。 |
| C-3 | YT：大翼展、剛性差的機體 D 太高會高頻抖，很多大機 D 調成 0 [P5#19] | KB 沒有這支影片；KB 照 TP：D 先 +50% 到振盪再退 [P4#11]，notch 好後 D 常比預設大很多 [P5#21] | 影片與 TP 方向相反。影片沒提 notch、機體與韌體不明、字幕品質差。【推論】兩者可能都對：沒做 notch、結構共振沒處理時 D 被壓低；做好 notch 後 D 才放得開。若要收進 KB，適合放在 A 層（剛性、結構共振）與 B 層（notch）的「待驗證」條目，不能當 D 的調法。 |

**處理狀態（2026-11-03，使用者同意「登錄並處理」）**：KB 主流程仍照 TP，三處都記成有出處的差異，不是改寫流程。

| # | 處理 | KB 落點 |
|---|---|---|
| C-1 | 收 Tips 頁的說法，記成官方頁之間的差異；Step 10 仍先手調、自動調參在 Step 12，Tips 的路徑是官方替代做法、要用由使用者決定 | `official_docs_notes.md` §1.7（TIPS 頁）、§2 Step 10 附註、§4.1 **C15**；規則檔 §0.2、§2 #10、R13、§5 #10；`experience_table.md` X-04；`source_registry.md` DOC-TIPS、§3.7 N-13 |
| C-2 | 收 QT 頁「可以先不做 notch 跑 QUICKTUNE，之後設濾波再重調」，記成官方替代路徑；同時把 KB §6 #4「QT 頁沒讀」改成「讀了指定段落」；順手做 §5 #2（K27：QT 頁 `QWIK_AUTO_FILTER` 的官方原文） | `official_docs_notes.md` §1.7、§2 Step 12、§4.1 **C16**；規則檔 §2 #10／#12、R4、R13、R14、§6 #4；`source_registry.md` DOC-QT、§3.7 N-14 |
| C-3 | 影片登錄為 **VID-7**（Han_Fpv，`sqXzf9jb9SQ`，2026-04-15，2:17）：字幕品質差、疑似中文口述轉英文 ASR、機體與韌體不明，只當 A 層（剛性、結構共振）／B 層（notch）的待驗證線索，不記 PID 數字；「兩者可能都對」寫成【推論】，不當 D 的調法 | `video_notes.md` §10（V7-01–V7-05）；`source_registry.md` §1.1 VID-7、§3.8；`official_docs_notes.md` §4.2 **V16**；規則檔 §0.2、A／B 層、§6 #10；`experience_table.md` **A-14**、**B-22** |

核對：2026-11-03 用 `nlm source content` 唯讀重抓 YT、QT、TIPS、BQ、TP 五個文字層，sha256 都和 `pid_advisor_round9/text_layers.json` 逐位元相同；YT 的時間戳另從 YouTube 影片頁的轉錄稿面板取。這次抓的原文只在 session scratchpad，用完刪除。沒有加刪筆記本來源、沒有改筆記本設定。**另外發現並已遮蔽**（2026-11-03，使用者同意）：本輪（2026-10-27）留下的 `pid_advisor_round9/raw/P5.json` 的 `references` 原本含 YT 的整份 ASR 文字層、`answer` 有 4 則 YT 逐字引文與作者設的 P、D 數值，`P5.verify.json` 的 quote_checks[17]–[20] 是長段字幕引文；這和 KB 的著作權處理與數字政策不一致，現在都換成遮蔽標記，原文 sha256 留在檔內（`redaction` 欄、`quote_sha256`）。[P5#17]–[P5#20] 的判定（逐字通過）是遮蔽前做的，仍然成立。`P1.json`、`P6.json` 含 QT、Tips 頁的大段文字（官方文件，CC BY-SA），沒有遮蔽。推送前（2026-11-03，使用者同意）也改寫了本地尚未推送的 commit，把這兩個檔換成遮蔽後的版本，遮蔽前的版本不在任何分支的歷史裡。

### 3.3 筆記本沒有（KB 的依據是 874611a 原始碼、Rosser 影片或官方參數頁，筆記本裡找不到）

| # | KB 的內容 | 本輪結果 | KB 的依據 |
|---|---|---|---|
| N-1 | `.param`、`PARAM_SET`、SITL `--defaults` 寫舊名**不會**換算，只有開機從舊 EEPROM 鍵轉一次 | 來源中沒有（P3(5)） | 874611a `AP_Param.cpp`、`GCS_Param.cpp`（KB §0.3） |
| N-2 | 前推 ESC 的轉速會拉低平均；874611a 沒有 `INS_HNTCH_ESCMSK`；VTOL 與固定翼模式的陷波差別 | 來源中沒有（P2(4)） | 874611a `AP_Vehicle.cpp`、官方參數頁（B-07、§5 #14） |
| N-3 | 油門型 notch 仍是官方支援的模式，QuadPlane 在 VTOL 模式可用 | 只有 tailsitter 頁一句旁證 [P2#7]；官方參數頁不在筆記本 | 官方參數頁 `INS_HNTCH_MODE`（B-16、§5 #15） |
| N-4 | 用 P:D 比值、峰值比、步階響應形狀判讀 | 來源中沒有（P4(1)） | Rosser V3（R1） |
| N-5 | 22 吋等不在表上的槳徑怎麼取初值 | 來源中沒有（P5(1)） | KB 也只寫【待驗證】 |
| N-6 | `Q_M_YAW_HEADROOM` 的作用 | 只有 master 版程式碼片段 [P5#27]，沒有官方說明 | 874611a `AP_MotorsMatrix.cpp:274-331`（R6、R15） |
| N-7 | Copter 小機（約 8 吋以下）經驗不可直接移植的整份清單（KB §5 的 25 項） | 沒有直接原文，只有 K22、K23、K31、K32 的旁證 | Rosser V1–V6、874611a、官方頁 |
| N-8 | Q 模式中固定翼舵面也追同一個角速率目標 | 筆記本只有 `Q_OPTIONS` bit 8 說 QAssist 會不會用舵面 [P5#6]，不是一般 Q 模式 | 874611a `ArduPlane/Attitude.cpp:155-187`（§5 #12） |

---

## 4. NotebookLM 的錯誤與過度推論

| # | 位置 | NLM 的說法 | 核對後 |
|---|---|---|---|
| E1 | P1(2) | Step 12 的前提是電池至少撐 8 分鐘垂直飛行 | 原文的 8 分鐘只對 QAUTOTUNE [P6#10]；Step 12 本身只說「電量撐得過一次自動調參」[P1#18]。P6 時 NLM 自己改正了。 |
| E2 | P1(3)(b) | QT 的 "You may run QUICKTUNE without this step…" 代表「無法穩定懸停就必須手調」 | 本機文字層的上下文裡，"this step" 指前一句的 notch 設定；原句的意思是「可以不做 notch 先跑 QUICKTUNE，懸停不穩時去看手調那一節，之後設濾波再重調」。NLM 漏掉了「可以先不做 notch」這一層（＝§3.2 C-2）。 |
| E3 | P2(4) | 沒有 ESC 遙測時，來源建議油門型 notch | 引的是 tailsitter 頁 [P2#7]，原文沒有提 ESC 遙測，也不是 4+1 的頁面。 |
| E4 | P4(4) 第 3 點 | `Q_A_RAT_YAW_P` 是輸入整形參數 | 它是 yaw 角速率 PID 的 P；OV 原文說的是 Angle Yaw 與 Rate Yaw 參數 [P4#41]。 |
| E5 | P5(2) 第 1 點 | 用 `Q_OPTIONS` bit 8 說明「Q 模式下固定翼舵面參與」 | 那一位元講的是 QAssist [P5#6]，不是一般 Q 模式（＝§3.3 N-8）。 |
| E6 | P5(3) 推論 | YT 示範的是「尚未設定陷波時的應急調參」 | 影片沒提陷波；這是 NLM 自己的推論（標了【推論】，但不要當成影片內容）。 |
| E7 | P5(4) 第 3 點 | 引 `MOT_YAW_HEADROOM`／Copter 馬達庫 | 引文是 master 版 `AP_MotorsMatrix.cpp`，不是 874611a；Plane 的參數名是 `Q_M_YAW_HEADROOM`。 |
| E8 | P3(4) 推論 | 新尺度的「預設值」是 0.1×`Q_M_THST_HOVER`（約 0.03–0.06） | 0.1×懸停值是 Step 7 的**設定公式**，不是韌體預設；874611a 的 Plane 預設是 P 0.03、I 0.1（KB C4，`AC_PosControl.cpp:18-19`）。 |

另：P1#31 改了一個字母（A→An，見檔頭）；P3(1) 說「自 Plane 4.7 起改名」，原文只寫「4.6 以前」。

---

## 5. 給知識庫維護者的待辦（本輪不動 KB；1–3 已於 2026-11-03 處理）

1. **C-1、C-2**：決定 KB 要不要收 Tips 頁與 QT 頁的說法。最小改法是在規則檔 §2 #10／#12 的附註與 `official_docs_notes.md` §4.1 加一條「官方頁之間的差異」，
   並把 KB §6 #4「QT 頁沒讀」改成已讀（QT、Tips、BQ 三頁現在都在筆記本裡，文字層 sha256 在 `pid_advisor_round9/text_layers.json`）。
   → **2026-11-03 已處理**（C15、C16；§6 #4 改成「讀了指定段落」，見 §3.2 表後）。
2. **K27**：R4、R14 引 874611a `QWIK_AUTO_FILTER` 的地方，可以補 QT 頁的官方原文 [P6#18]。→ **2026-11-03 已處理**（R4、R14、`official_docs_notes.md` §2 Step 12）。
3. **C-3**：YT 影片若要登錄，進 `source_registry.md` 時標明字幕品質、機體與韌體不明，只當 A／B 層的待驗證線索，不記它的 PID 數字（KB §0.4）。→ **2026-11-03 已處理**（VID-7、`video_notes.md` §10、A-14、B-22）。
4. **N-1–N-8**：筆記本補不了，維持 874611a 原始碼為依據；要補得先由使用者決定往筆記本加來源（例如官方參數頁、Notch Filtering 頁），本輪沒有加。

---

## 6. 檔案

表內的 `docs/nlm/…` 是來源專案的路徑；本專案的實際位置是 `pid_advisor/knowledge/nlm/pid_advisor_round9/…`（例如 `raw/P5.json` 在 `pid_advisor/knowledge/nlm/pid_advisor_round9/raw/P5.json`）。

| 路徑 | 內容 |
|---|---|
| `docs/nlm/pid_advisor_round9/questions/P1–P6.txt` | 送出的題目（不含 RULES；RULES 由 `tools/ask.py` 接上，全文在 raw JSON 的 `question`） |
| `docs/nlm/pid_advisor_round9/raw/P1–P6.json` | NotebookLM 原始回傳（answer、references、conversation_id、耗時）；`P5.json` 的 YT 字幕、逐字引文與作者數值 2026-11-03 已遮蔽（檔內 `redaction` 欄） |
| `docs/nlm/pid_advisor_round9/raw/P*.verify.json`、`P*.verify_backtick.json` | 逐條引文核對結果；`P5.verify.json` 的 [17]–[20]（YT）2026-11-03 只留前 5 個字與 sha256 |
| `docs/nlm/pid_advisor_round9/raw/user_thread_before_round9.json`、`user_thread_after_round9.json`、`chats_list_after_round9.json` | 使用者對話 `251c0cb6…` 的前後備份（10 輪，逐位元相同） |
| `docs/nlm/pid_advisor_round9/raw/conversation.json`、`round9_thread.json` | 本輪新對話的 id；`chats get` 對它回 0 輪 |
| `docs/nlm/pid_advisor_round9/raw/notebook_sources_20261027.json`、`source_scope.json` | 2026-10-27 的 203 個來源清單與本輪範圍（194） |
| `docs/nlm/pid_advisor_round9/text_layers.json` | 核對用的 18 個來源文字層 sha256 與字數（不存原文） |
| `docs/nlm/pid_advisor_round9/tools/` | `ask.py`、`verify.py`（＝第六輪）、`verify_backtick.py`、`text_layers.py` |
