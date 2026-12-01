# 交接文件：PID 調參顧問（ArduPlane QuadPlane）— 移植到 vio_ate_studio

> **搬遷註記(2026-10-28)**:本模組已從 `C:\Users\joy46\Documents\Projects\vio_ate_studio`(非 git 的獨立資料夾,留作備份、不再維護)
> **複製**進 `C:\Users\joy46\Documents\vio_ate_studio`(有 git 的主專案),**之後只改主專案這份**。
> 以下內文裡的路徑、「不是 git repo」「沒有 commit」「尚未整合」都是搬遷前的狀況;現況:
> `pid_advisor/`、`docs/`、`tests/test_pid_*.py` 已納入 git;`var/` 不進版控;`python main.py --cli pid …` 已接上;
> `requirements.txt` 已加 `scipy`、`pytest`;整合測試見 `tests/test_pid_integration.py`。GUI 分頁與共用讀取器**仍未整合**(§9 的其餘項目照舊)。
>
> **現況註記(2026-11-03,整合計畫 Stage 10–11 與知識庫判讀之後)**:上面「GUI 分頁與共用讀取器仍未整合」已經過時。主視窗第二個分頁「PID 調參」已接上
> (Stage 6–11;共用讀取器 `core/dflog.py` 的 `LogIndex`、無頭 API `pid_advisor/api.py`),全部**離線唯讀**:不連飛控、不開序列埠、QuadPlane 不輸出 .param。
> 內層 11 頁:**摘要(預設)**｜**判讀**｜事件｜盤點｜調參｜追蹤｜馬達｜Yaw｜參數｜比較｜報告;另有 `& $py main.py --cli pid card <log.bin> --png <out.png>`(1600×900 摘要圖)。
> 「判讀」緊接在摘要之後:人工維護的規則表 `pid_advisor/data/advice_rules.json`(評估器 `core/pid_advice.py`)套在分析產物與摘要卡上,頁面以圖形為主(機型／韌體／免責 chip、短免責句、結論橫幅、中止條件格、R14 分層樹、形狀符號圖例;長文字不放),
> 判讀全文與出處在報告頁開頭的「判讀」一節;**只在 GUI**(沒有命令列子指令、沒有黃金母帶);多旋翼 log 整份不適用(摘要卡的量測仍有效)。
> 用法與誠實性規則見 [`docs/pid_advisor.md`](pid_advisor.md) §11.1–§11.6(判讀是 §11.6)。**B1 飛完可以直接在 GUI 做 §5.1 的比對**(第 4 步的「GUI 做法」);命令列做法照舊有效、輸出逐位元相同。
> 測試改用閘門執行器(從專案根目錄):`& $py -X utf8 tests/tools/run_gate.py fast`(約 9 分鐘;`all` 約 20 分鐘,環境變數與判定見檔頭)。
> Stage 12–15(引擎 A 的去留、`tune --param` 的閘門、退役 TuningPanel…)**沒有做**,要不要做由使用者決定。

寫於 2026-10-28，給接手這個專案的下一個 Claude session。**你沒有看過之前的對話，這份文件就是你的全部背景**；
讀完它加上 [`docs/pid_advisor.md`](pid_advisor.md)（工作手冊）就能接著做。路徑都相對於專案根目錄
`C:\Users\joy46\Documents\Projects\vio_ate_studio`。

---

## 0. 三句話版

1. **這是什麼**：一個**離線唯讀**的 ArduPlane QuadPlane（4+1 VTOL）PID 調參顧問——讀使用者給的 `.bin`／`.param`／飛行描述，做盤點、事件切段、rate／yaw 診斷、修改前後比較，附知識庫、報告模板與實驗紀錄；
   目標是產出**有證據、可回退、可重複驗證**的調參建議，**不是**「直接給一組 PID 數字」。
2. **現在做到哪**：模組已從 vtol-hil-studio 完整搬進 `pid_advisor/`（程式、83 個測試、知識庫、報告、機體資料、原始 Hero Log）；
   使用者的第一個案例是 **Hero 實機懸停時機頭一直轉來轉去（yaw 擺動）**，已分析兩輪並有一份**未批准**的變更提案草案；使用者決定**先飛 HERO-B1（只量測、不改參數）**取基準。
3. **你下一步**：等使用者飛完 B1 把新的 `.bin`／兩份 `.param`／風況／實測重量交來，照 §5 的配方分析並和基準比；在使用者明確批准之前**不改任何參數、不連飛控**。

### 你的第一則回覆（建議）

使用者還不知道這份文件裡的幾件事，**先告訴他**（不要等他問）：

1. **高度的更正**：先前說「兩次飛行都約 1 m」是錯的，飛行 2 爬升到約 10.5 m；所以 B1 不再是「第一次看高處」，而是取一份受控的定高基準（§3.2）。
2. **HERO-B1 的決定狀態**：使用者決定的是「先飛一趟只量測、不改參數的 B1」；桿量、次數、高度、時間等細節是顧問起草的草案、**沒有逐項批准**——把報告 `20261027_hero_02_yaw_hunting.md` §6 整張測試卡（含中止條件）交給他，問他要不要照飛、要不要改。
3. **CP01 的前提**：在他看過 B1 結果、回答「這些 yaw 參數為什麼等於預設」並**明確批准**之前，CP01 不動；顧問不連飛控、不寫參數。
4. 還在等他的資料：實測起飛重量、後馬達傾角細節（方向、前馬達、左右角度、是否 10-26 就有、離重心距離）、這架 CubeOrangePlus 是不是 Hero（§3.2）。

---

## 1. 背景與使用者

- 使用者全程用**繁體中文**溝通；回覆、報告、文件都用繁體中文，參數名與 Log 欄位保留英文。使用者在 **PowerShell** 下指令：
  給他貼的指令，引號包住的直譯器路徑前面要加 `&`（`& "C:/Program Files/Python314/python.exe" -m pid_advisor …`），否則 PowerShell 把整行當字串、報 ParserError。
- 直譯器：`C:/Program Files/Python314/python.exe`（3.14.3；numpy 2.3.5、scipy 1.17.0、pymavlink 2.4.49、pytest 9）。**不要 `pip install`**（使用者的既定規則）；缺套件先問。
- 使用者主要用 **4+1 VTOL**（4 顆固定升力馬達＋1 顆前推，非傾轉、非尾坐），**Pioneer 與 Hero 兩台都要調，先從 Hero 開始**。「主要」不等於全部：遇到別種構型的資料要先問，不要沿用 4+1 的判讀。
- 這個模組原本在 `C:\Users\joy46\Documents\Projects\vtol-hil-studio`（使用者的 HIL／SITL 驗證專案）裡做的；使用者後來說明它應該放在 vio_ate_studio，所以 2026-10-28 整個搬過來。
  細節與來源對照見 [`pid_advisor/PORTING.md`](../pid_advisor/PORTING.md)。**之後只改這裡**；那邊的副本沒有刪（見 PORTING §6）。
- vio_ate_studio 原本是「VIO／GPS ATE 絕對軌跡誤差分析」工具（`core/`、`ui/`、`cli.py`、`main.py`、PyQt6）。PID 顧問是**獨立加進來的模組**，目前**沒有**和既有程式碼或 GUI 整合（見 §9）。
- vio_ate_studio **不是 git repo**、**沒有 `CLAUDE.md`**。移植過程**沒有 commit 任何東西**（也沒有 repo 可 commit）。

### 使用者原本要求的角色與完成標準（重點摘要）

顧問**不是**飛控操作員，只做離線分析與決策輔助；每次要能回答：資料夠不夠、安全前提成立嗎 → 問題在哪個控制層（機械／濾波／rate／姿態／垂直／水平／固定翼／轉換／外部控制）→ 用 Log 與參數提出可驗證的假說 → 規劃**最小變因**測試 → 比較修改前後 → 累積這架機體可追溯的經驗。
完整版在 `docs/pid_advisor.md` §1、§5、§6、§7；**十二條調參原則**在 §7，**版本與參數名防呆**在 §8，**量化指標定義**在 §9。

**回答格式（非簡單問答都要用，順序固定）**：① 目前判斷（含信心 高／中／低 與原因）② 目前不應做的事 ③ 證據（檔名＋時間區間＋欄位；量測與推論分開寫）④ 根因假說表（假說｜支持｜反對｜還需要什麼資料）
⑤ 建議修改（證據不足就寫「暫不建議修改」，不湊數）⑥ 下一架次測試卡（一個主要問題、最小變因、通過／中止／回退條件）⑦ 已更新的專案檔案（只列真的改了什麼）。

---

## 2. 專案結構與指令

```
vio_ate_studio/
├── pid_advisor/                    # 整個模組（程式＋知識庫＋紀錄，自成一格）
│   ├── __init__.py __main__.py     #   python -m pid_advisor
│   ├── dflog.py                    #   DataFlash .bin 唯讀讀取器（mmap＋numpy 向量化；FMTU 單位／倍率只回報、不自動套用）
│   ├── firmware.py                 #   版本辨識、模式名、已知欄位單位例外、參數名清單
│   ├── paramfile.py                #   .param 解析（大聲回報壞行與重複）、版本名稱檢查、差異
│   ├── inventory.py segments.py    #   盤點；事件切段（解鎖、離地、模式、懸停、操作、受限、壓降…）
│   ├── metrics.py rate.py          #   純函式指標；rate 目標／實際比較、PID 各項活動、頻帶能量
│   ├── balance.py yawloop.py       #   懸停的持續補償（馬達輸出分配、I 項）；yaw 串級擺動診斷（新的，§4）
│   ├── compare.py f32.py           #   修改前後比較（先檢查條件可比性）；float32 小工具
│   ├── data/                       #   param_renames.json（舊名→新名＋倍率）、param_names_A8_874611a.txt（1545 個參數名）
│   ├── scripts/                    #   run_isolated.py（python -I 啟動器）、build_renames.py（從研究資料重建改名表）
│   ├── knowledge/                  #   研究結果：source_registry、video_notes、official_docs_notes、quadplane_tuning_rules、
│   │                               #   experience_table、parameter_version_map、data/（原始碼研究 JSON）、nlm/（NotebookLM 諮詢紀錄）
│   ├── aircraft/                   #   hero.yaml（Log／參數檔證實或使用者提供規格圖的欄位；`confirmed` 的意思見 §3.2）、*.candidate.yaml（專案紀錄、未確認）、airframe_profile.yaml（空白模板）、vendor/（原廠參數檔）
│   ├── templates/                  #   flight_intake、flight_test_card、change_proposal、tuning_report
│   ├── experiments/experiment_index.csv   # 每個實驗一列
│   ├── reports/                    #   每次分析的 Markdown 報告（目前 3 份 Hero＋原廠基準檢查）
│   ├── README.md PORTING.md PORT_MANIFEST.json
├── docs/pid_advisor.md             # 工作手冊（角色、硬性規則、流程、指標定義、回答格式、工具）
├── docs/HANDOFF_pid_advisor_zh.md  # 本檔
├── tests/test_pid_*.py, pid_dfsynth.py, pid_guard.py   # 83 個 PID 測試＋合成 DataFlash 產生器＋共用硬體攔截（每個 PID 測試檔都要匯入）
└── var/pid_advisor/                # 本機資料（已 .gitignore）：flights/<id>/raw/ 原始檔、derived/<id>/ 衍生輸出
```

常用指令（**在專案根目錄、PowerShell**）：

```powershell
$py = "C:/Program Files/Python314/python.exe"
& $py -m pytest tests --ignore=tests/test_gui.py -q                    # 94 個（83 個 PID＋11 個原有的 test_core；需要 scipy）
& $py -m pid_advisor inventory var/pid_advisor/flights/<id>/raw --out var/pid_advisor/derived/<id>/inventory
& $py -m pid_advisor params <.param> [--firmware 874611a] [--against <另一份.param>] --out …
& $py -m pid_advisor segments <.bin> --out …
& $py -m pid_advisor rate <.bin> [--modes QHOVER,QLOITER] [--max-lag 3.0] --out …
& $py -m pid_advisor yaw <.bin> [--modes …] [--t0 S --t1 S] --out …
& $py -m pid_advisor balance <.bin> --out …
& $py -m pid_advisor compare <before_rate.json> <after_rate.json> --out …
```

（PowerShell 不會展開 `tests/test_pid_*.py` 這種萬用字元，pytest 也不會，所以上面用目錄加 `--ignore`；只跑 PID 測試用 `& $py -m pytest tests --ignore=tests/test_gui.py -k pid -q`（不 ignore 的話 pytest 會 import `tests/test_gui.py`，沒裝 PyQt6 就報錯）。PowerShell 每次呼叫都是新的 shell，**每次都要先設 `$py`**。）

- **分析使用者下載來的資料時**，先複製進 `var/pid_advisor/flights/<id>/raw/`（不搬動、不覆蓋，複製後核對 sha256），再用隔離模式跑，資料目錄裡就算有同名模組也不會被匯入：
  `& $py -I pid_advisor/scripts/run_isolated.py <子指令> …`。**B1 的資料請用隔離模式。** 檔名常含空白（`YYYY-MM-DD HH-MM-SS.bin`），路徑一律加引號。
  PowerShell 接收新資料（先列出要複製的檔、檢查同名、不覆蓋、複製後逐檔核對雜湊）。**`<下載資料夾>` 請指到那一次飛行的資料夾，不要指到整個 Downloads**：

  ```powershell
  $id = "<YYYYMMDD_hero_NN>"; $raw = "var/pid_advisor/flights/$id/raw"
  $src = @(Get-ChildItem "<下載資料夾>" -Recurse -Include *.bin,*.param)
  if ($src.Count -eq 0) { throw "找不到 .bin／.param，檢查 <下載資料夾> 路徑" }
  $src | Select-Object Name, Length, FullName | Format-Table -AutoSize -Wrap          # 先看清楚要複製哪些檔
  $dup = $src | Group-Object Name | Where-Object Count -gt 1
  if ($dup) { throw "不同資料夾有同名檔（例如飛前／飛後都叫 hero.param），請先改名或分開複製：$($dup.Name -join ', ')" }
  New-Item -ItemType Directory -Force $raw | Out-Null
  foreach ($f in $src) {
      $d = Join-Path $raw $f.Name
      if (Test-Path -LiteralPath $d) { throw "已存在，不覆蓋：$d" }
      Copy-Item -LiteralPath $f.FullName -Destination $d
      $a = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash.ToLower()
      $b = (Get-FileHash -Algorithm SHA256 -LiteralPath $d).Hash.ToLower()
      if ($a -ne $b) { throw "雜湊不符：$($f.Name)" }
      "$b  $($f.Name)"                                                                 # 把這個雜湊記進報告
  }
  ```
- 每個子指令把 JSON＋Markdown 寫到 `--out`（預設 `var/pid_advisor/derived/<子指令>_<飛行資料夾名>[_<檔名>]/`——飛行資料夾名取輸入所在的資料夾，在 `raw` 裡就取它的上一層，所以不同飛行不會互相覆蓋；**相對於目前工作目錄**，所以請在專案根目錄跑），並印出 Markdown。**輸出目錄不可以剛好是任一輸入檔（含 `params --against` 的第二個檔）所在的目錄**（工具會拒絕；只比對相等，子目錄不擋；`compare` 只檢查 `--out` 可用——不是檔案、上層是目錄且能寫）；**已存在的輸出檔會被直接覆蓋**，要保留的基準輸出請用不同的 `--out`。
- 工具**只讀檔案**：不連飛控、不開序列埠、不連網。原始檔以唯讀方式開啟，分析前後比對 sha256（輸出 JSON 的 `unchanged_after_read`）。

---

## 3. 目前狀態

### 3.1 知識庫（`pid_advisor/knowledge/`）

- 來源：Chris Rosser 6 支 ArduCopter 影片（作者明說針對約 8 吋槳以下的小機；只有英文自動字幕，**字幕全文依著作權規則沒有存檔**，只存轉述＋時間戳；261 條條目第二輪已對原始字幕逐條核對）、ArduPilot Plane 官方文件 7 份（wiki 4 頁：Overview、Tuning Process、Parameter setup、Transitions；參數表 latest、V4.6.3、V4.7.1）、
  使用者自訂分支 `874611a`（ArduPlane 4.8.0-dev，在使用者 WSL 的唯讀原始碼樹）的讀碼結論。**沒有任何一條經過 SITL 或實機飛行驗證**，各檔檔頭寫明驗證狀態。
- **數字政策**（`docs/pid_advisor.md` §2.5）：官方文件的數值可記錄並標版本與「不是本專案建議值」；影片作者的 PID／濾波數值**不記**，只記方法；`874611a` 預設值記檔名:行號並標「韌體預設」；
  知識庫裡**沒有「本專案建議值」**，那只能在有實機 Log、經 `change_proposal` 由使用者批准後才出現。
- 版本差異（原始碼證實）：Hero 實機跑 **4.6.3**，位置控制器參數是舊名（`Q_P_ACCZ_*`、`Q_P_VELZ_*`…），`874611a` 是新名（`Q_P_D_ACC_*`、`Q_P_D_VEL_*`…），倍率與單位不同（`Q_P_ACCZ_P/I/D` ×0.1 等）；
  **用名稱寫入時韌體不換算**。改名表在 `pid_advisor/data/param_renames.json`（50 條，來源 `knowledge/data/renames.json` 每條附行號）。對 Hero 實機**不要**用 `874611a` 的參數名清單去判斷「名稱不存在」。
- NotebookLM 諮詢（`knowledge/nlm/`）：側 session 對使用者的筆記本「VTOL群飛編隊規劃」問過 6 題，引文逐字核對；有 3 項和知識庫「緊張」的地方原本只列在報告裡；**2026-11-03 使用者同意後已併進知識庫**（C-1、C-2 → `official_docs_notes.md` §4.1 C15、C16 與規則檔 §2 #10／#12、R4、R13；C-3 → 影片登錄為 VID-7／`video_notes.md` §10、經驗表 A-14、B-22；細節見該報告 §3.2 的處理欄與 §5）。
  那份報告與工具裡的 `docs/nlm/ask.py`、`CLAUDE#13` 等是來源專案的脈絡，這裡不能直接重跑。

### 3.2 Hero 案例（使用者提供的第一個資料）

**資料**：`var/pid_advisor/flights/20261026_hero_01/raw/` — `2026-10-26 15-32-54.bin`（20,755,925 B，sha256 `d1d9c093abce994671012560a474f4dd9b5021d359320c3c34c3892d2458da52`）與 `hero.param`（1264 個參數，sha256 `a83fdc08…b76639`）。
實機是 **ArduPlane V4.6.3（3fc7011a）跑在 CubeOrangePlus**（注意：來源專案紀錄裡 Hero 的 HIL 板是 CubeBlack，不同；使用者**還沒確認**這架 CubeOrangePlus 就是要調的 Hero）。
Log 62–340 s，兩次飛行（模式依序 QSTABILIZE → QHOVER → QLOITER）。**兩次高度不一樣**（`POS.RelHomeAlt`）：飛行 1（約 72–177 s）在離地約 0.5–2 m 懸停（中位 0.88 m、最高 2.11 m）；**飛行 2（約 267–319 s）不是定高懸停，而是爬升到約 10.5 m（293.6 s）再下降**，≥ 3 m 約 38 s（273.4–311.8 s）、≥ 8 m 約 19 s。（第一份報告曾把兩次都寫成約 1 m，已更正；這個錯是 2026-10-28 的獨立審查抓到的。）沒有電池資料（`BATT_MONITOR 0`）、EKF 風估測全程 0.00 m/s、沒有 batch sampler（看不了頻譜）。

**使用者回覆過的機體資訊（2026-10-27）**：主要異常＝**懸停時機頭一直轉來轉去**；起飛重量「大概小於 7 公斤」（概略，沒實測）；升力槳 **1550 全碳纖維 15 吋**正反槳；升力馬達 **M4112 KV460**（2026-11-04 另貼完整規格與台架測試表；同日貼了後推 **X3520 KV500** 規格與 1512 槳台架表，實裝前推槳尺寸仍未確認）；10-26 那次風況平穩（定性）；**後面兩顆馬達往外偏約 2°**（方向、前馬達有沒有傾、左右是否同角度、10-26 時就有還是之後才加，**都未確認**）。這些都記在 `pid_advisor/aircraft/hero.yaml`（`confirmed: true` 只表示「Log／參數檔證實」或「使用者提供了規格圖」，**不等於使用者逐欄確認過、也不是實測**；整份的 `confirmed_by_user` 是 false；`confirmed: false` 表示未確認或只有概略說明）。

**分析結果**（`pid_advisor/reports/20261027_hero_02_yaw_hunting.md`，**以它為準**）：
- yaw 擺動是 **0.195–0.244 Hz（週期 4.1–5.1 s）的輕阻尼振鈴**，窄帶功率佔 67–76%，QSTABILIZE／QHOVER／QLOITER、兩次飛行都有；合併自相關阻尼比 ζ≈0.18（粗估）。
- **飛手 yaw 桿脈衝（15 次）量到速率內環一階頻寬 ω_r 中位 0.45 1/s（四分位 0.37–0.58），時間常數約 2.2 s**；角度外環實測有效增益 2.8–3.8 1/s（參數 `Q_A_ANG_YAW_P` 4.5）；內環／外環約 0.13–0.16。
- 最佳解釋（假說 H1，信心「中」）：**內外環不匹配**——內環太慢、外環相對太硬 ⇒ 穩定但阻尼低，被擾動持續激出 0.2 Hz 振鈴。簡化串級模型預測的頻率（0.16–0.22 Hz）與阻尼（0.18–0.20）和實測一致，**但這不是證實**。**飛行 2 的 ≥ 3 m 段（爬升到約 10.5 m）也有同頻率的窄帶振盪**（0.195 Hz、功率 70%、yaw 誤差標準差 10.9°，比近地的 4.8–6.4° 大，但那段是爬升下降、yaw 桿約 7% 的時間離開中位、風未知，不能直接比振幅；**阻尼在那段沒量準**：自相關 ζ 0.50、串級模型判「不一致」，且隨區間邊緣大幅翻動）⇒ **地面效應不是必要條件**（不排除它對近地振幅有貢獻）。
- 另外觀察到（原因都未判定）：roll／pitch／yaw I 項長期偏離零（約 −0.15／−0.19／−0.09）、四顆升力馬達懸停輸出最大差約 270 µs（後右 M4 最高）、`RATE.YOut` 懸停均值 −0.03～−0.13（官方 yaw bias 門檻 0.1：近地在邊緣；飛行 2 最高的那一次通過（約 10 m、單次）只有 −0.03，同機 3–8.5 m 仍約 −0.12；roll／pitch 方向的馬達輸出不對稱在 10 m 處仍在）；
  `hero.param` 的調參參數**幾乎全是 4.6.3 韌體預設值**，與原廠檔 `Hero_VTOL_V4.6.3.param` 有 40 項不同（yaw 相關 10 項：`Q_A_RAT_YAW_P` 0.18 對 0.5、`Q_A_ANG_YAW_P` 4.5 對 3、`Q_A_SLEW_YAW` 6000 對 500…）。
- 使用者的**安全相關設定**（ARMING_CHECK 0、Q_ASSIST_SPEED 0、BATT_MONITOR 0、THR_FAILSAFE／FS_GCS_ENABL／FS_SHORT_ACTN／FS_LONG_ACTN／FENCE_ENABLE 皆 0；`FS_EKF_THRESH` 是 0.8，EKF 失效保護有開）是使用者的決定，已在報告列出；**顧問不代為更動**。
- 第一份報告 `20261026_hero_01_first_look.md` 有三點 yaw 結論已**撤回**（見 §4 陷阱 1），檔頭有更正橫幅，內文保留當紀錄。

**草案（都未批准）**
- 變更提案 `reports/20261027_hero_CP01_draft.md`：只改 `Q_A_RAT_YAW_P`，兩個台階 0.18→0.30→0.50（0.50 是原廠檔的值，0.30 只是中間台階，**都不是文獻值**）；含模型敏感度、風險、回退條件。**要等使用者看過 B1 結果、回答「這些 yaw 參數為什麼等於預設」後，由使用者明確批准才動**。
- 測試卡 **HERO-B1**（報告 §6，**我起草的草案**；目的已更正：10-26 飛行 2 已經有一段 ≥ 3 m 的爬升下降資料，B1 不再是「第一次看高處」，而是取一份**受控、可重複的定高基準**）：離地 ≥ 3 m 定高、QHOVER 雙手放開 ≥ 30 s、6 次 yaw 桿脈衝（左右交替、約 100–150 µs、約 1 s、之間手離桿 ≥ 8 s）、再切 QLOITER 重複；單趟 ≤ 3 分鐘；**不改任何參數**；飛前飛後各存完整 `.param`；中止條件（機頭持續轉動超過 ±45°、振盪越來越大、馬達聲音或溫度異常、失控 ⇒ 切 QSTABILIZE 降落）在報告 §6。
  **使用者的決定**：先飛一趟「只量測、不改參數」的 B1（2026-10-27；當時的理由是想看離開地面效應後擺動還在不在）。上面的具體細節（桿量、次數、高度、時間）是我起草的，使用者**沒有逐項批准**；**把報告 §6 整張卡（含中止條件）交給使用者**，並告知「10-26 已有一段高處資料」這個更正，由使用者決定要不要照飛、要不要改。

**使用者尚未回答的問題**（不擋 B1，但擋 CP01）：① 這些 yaw 參數為什麼等於韌體預設——調過、重設過，還是從沒套過原廠檔？② 那些 yaw 桿脈衝是在修正機頭，還是別的原因？③ 這架 CubeOrangePlus 是不是 Hero 實機？
④ 實測起飛重量（B1 前請他稱重，含電池）；⑤ 後馬達傾角的細節（見上）與後馬達離重心的前後距離（估算傾角對 yaw 權限的貢獻要用）。

**Pioneer**：只有兩顆馬達的規格（2026-11-04 使用者貼升力 6518 KV200、前推 6525 KV180 規格圖與台架測試表，記在 `pid_advisor/aircraft/pioneer.yaml`）；Log、參數檔、重量、韌體都還沒有（六項「開始分析前要拿到的資料」只有 3 部分，見 `pid_advisor/README.md`）。

---

## 4. 方法陷阱與教訓（**請先讀**，這些是真的踩過的）

1. **機頭／姿態鎖定時，`RATE.xDes`→`RATE.x` 的延遲與幅度比不是內迴圈特性。** `RATE.YDes` 是角度外環從誤差算出來的，`RATE.Y` 是機頭轉速，目標機頭不動時兩者受 `d(YDes)/dt = −K·Y` 約束，**必然差約 90°**：
   互相關峰值落在擺動週期的 1/4；擺動頻率 f 時 |Y/YDes|≈2πf/K。第一份 Hero 報告因此誤判「yaw 慢 1 s、只轉出三到四成、自激擺盪」，已撤回。**證明**：合成資料裡內環完全沒有延遲，同樣量到約 0.85 s。
   `rate` 現在會在延遲≈目標主頻週期 1/4（差距 ≤30%）時加「※」註記。**內環要看 `yaw` 子指令的飛手桿脈衝與 `YOut→Y`**。roll／pitch 的 0.09–0.2 s 延遲同理**不是乾淨的內環延遲**（沒有乾淨階躍可驗證），不要拿來說 roll／pitch 內環快。
2. **閉迴路估計有已知偏差**（合成資料驗證過）：偏航角加速度權限 k 的兩種估法（跨譜、回歸）**偏低 5–30%**；桿脈衝擬合的 ω_r **偏高約 10%**；自相關阻尼是白雜訊激勵二階系統的粗估，單區段 < 6 個週期不採信（看合併值）。報告要寫明。
3. **「模型說得通」≠「原因已證實」。** `yaw` 的 `consistent` 旗標只代表簡單串級模型沒被推翻；模型沒有馬達／ESC 遲滯、飽和、雜訊放大，k 也可能隨油門變化。敏感度表**不是建議值**。
4. **EKF 風估測全程 0.00 m/s 時不要算「yaw 誤差對風向」的相關**——風向被固定、機頭又大多朝南，相關是幾何假象（這次差點採用）。
5. **切段：`isFlying` 在解鎖後很快就為 1**，地面怠速會被當成飛行。懸停區段另外要求 `QTUN.ThO ≥ 0.7×ThH`；`yaw` 還會再退 4 s／2 s 避開起飛與降落暫態。
6. **高度要分飛行看**：飛行 1 在約 0.5–2 m（可能有地面效應）；飛行 2 爬升到約 10.5 m，**不是定高懸停**。**第一份 Hero 報告曾把兩次飛行都寫成約 1 m**——這個錯在移植後才被審查抓到，是「只看了一部分資料就對全部下結論」的例子：每個結論都要標它用的是哪個區段、哪個高度。`yaw` 現在每個區段都印離地高度與「不是定高」旗標、每次桿脈衝標高度；`rate` 的條件欄位有 `alt_median_m`／`alt_max_m`／`alt_range_m`，`compare` 的提示欄位用其中的 `alt_median_m`（任一方向差 > 2 倍）與 `alt_range_m`（差 > 2 m）。`Q_M_THST_HOVER` 0.344 是在飛行中學到的（`Q_M_HOVER_LEARN 2`），不要當自由懸停基準；`QTUN.ThO` 低於 `ThH` 在約 10 m 處也有（約 6%，近地 7–13%），**不要歸給地面效應**。
7. **不要把 `874611a` 的結論直接套到 4.6.3 實機**：模式編號、欄位單位（例如 `RATE.ADes/A`：874611a 寫 m/s²、FMTU 倍率不符；4.6.3 寫 cm/s²、FMTU 換算正確）、參數名都可能不同（2026-11-13 已用本機 4.6.3 原始碼逐項查證模式編號、PID 旗標、PIQx／RATE 寫入條件與這幾個單位，見 `pid_advisor/firmware.py` 的 `PARTIAL_CHECKS`；其餘仍未查證）；弱證據標【推論】、未讀 4.6.3 原始碼的地方要明講（例：風標已排除是依 `874611a`，4.6.3 的 `AC_WeatherVane` 沒讀）。
8. **隔離模式（`python -I`）會忽略 `PYTHONIOENCODING`**；`__main__` 自己把 stdout 改 UTF-8，在 Git Bash 或 PowerShell 5.1 的 cp950 主控台顯示仍可能亂碼，但寫到檔案的內容是對的。**用 PowerShell 讀輸出檔、報告時加 `-Encoding UTF8`**（`Get-Content -Encoding UTF8 …`，或直接用 Read 工具）；顯示亂碼時先 `chcp 65001` 或 `[Console]::OutputEncoding = [Text.UTF8Encoding]::new()`。

---

## 5. 下一步

### 5.1 B1 資料到手後的分析配方

1. **接收**：確認使用者給了 `.bin`、飛前與飛後兩份 `.param`、風況、**實測起飛重量**、脈衝做了幾次與方向、**後馬達傾角量測值（以及和 10-26 是否相同）**。缺的先問；填 `pid_advisor/templates/flight_intake.md`。
2. **複製並核對**：`var/pid_advisor/flights/<id>/raw/`（`<id>` 建議 `YYYYMMDD_hero_NN`；複製不覆蓋、核對 sha256；**原始檔永不修改、不刪除**；SD 卡上的日誌也不由程式刪）。
3. **跑工具**（用隔離模式 `-I pid_advisor/scripts/run_isolated.py`，`--out var/pid_advisor/derived/<id>/<子指令>`；**路徑含空白要加引號**）：`inventory` → `segments` → `rate --max-lag 3.0` → `yaw` → `balance` → `params <飛前.param> --against <飛後.param>`（相對變化是**從第一個檔到 `--against` 的檔**；確認**這一趟沒改參數**；飛控自己會改的參數不算：`STAT_*`、`BARO1／2_GND_PRESS`、學到的 `Q_M_THST_HOVER`（`Q_M_HOVER_LEARN 2`），另外可能有 `AHRS_TRIM`、羅盤／INS 偏移；`Q_A_*`、`Q_P_*`、`INS_*FILTER`、`FS_*` 有任何差異都要逐項說明）。`yaw` 的輸出要看每個區段的高度與「不是定高」旗標。
4. **和基準比**：基準＝`var/pid_advisor/derived/20261026_hero_01/{yaw,yaw_ge3m,balance,rate_lag3}`（和報告 §3 的數字）；`yaw_ge3m` ＝ `yaw <bin> --t0 273.4 --t1 311.8`（飛行 2 的 ≥ 3 m 那段：窄帶功率 70%、誤差標準差 10.9°；`yaw/` 裡的 `QLOITER #2` 含爬升下降，是 67%、10.2°）。若 B1 的區段被標「不是定高」，用 `--t0/--t1` 對定高的 ≥ 3 m 那段重跑 `yaw` 再比。比：合併 ζ、主頻、桿脈衝 ω_r 中位、yaw 誤差標準差、`balance` 的馬達分配與 I 項、`yaw` 量到的 k。
   `compare` 吃兩份 `rate.json`，**只用幾個提示欄位**檢查條件：`bat_volt_mean`（沒有 BAT 的 Log，例如 10-26 這份，會列入該列的 `unchecked`，不會被當成通過）、`qtun_thh_mean`／`qtun_tho_mean`（懸停推力與油門，只能間接反映重量）、`alt_median_m`（離地高度中位數，任一方向差 > 2 倍；較小者至少當 0.5 m）、`alt_range_m`（區段內高度變化範圍差 > 2 m，抓定高對爬升下降）、三軸指令 RMS 與主頻——任一邊沒有資料（含 NaN）的欄位會列在 JSON 的 `unchecked`、表格顯示「—」，報告標題（可比與不可比的列都一樣）也會寫「未檢查：…」；**區段只配對「標籤完全相同」的**：B1 的 `QLOITER` 只會和基準的飛行 1 `QLOITER` 配對，飛行 2 高處那段（標籤 `QLOITER #2`）出現在「無法配對的區段」；要和高處段比請用 `yaw`／`yaw_ge3m`，不要用 `compare`；B1 若同一模式出現兩次會得到 `#2` 標籤，可能配到錯的基準區段。**重量、風、輸出裕度、實際脈衝的次數與方向它都不看**——報告標「提示欄位都在門檻內」不代表兩趟條件相同，這些要用 `flight_intake.md` 人工核對並寫進報告。
   **GUI 做法（2026-11-03 起，與上面的命令列等價；全部離線）**：`& $py main.py` → 載入 **B1 的 .bin**（先照第 2 步複製進 `raw/`）→ 切到「PID 調參」分頁，「摘要」頁會先出一張卡（結論、三軸 RMSE、檢查清單）→
   「比較」頁〔vs 另一份 .bin…〕選 10-26 的 `2026-10-26 15-32-54.bin` 當修改前基準（背景分析另一份 log、跑完就釋放，不取代目前的 log）→〔比較〕。
   （也可以反過來：先開 10-26 →〔設為「修改前」〕→ 再開 B1；基準換 log 後仍在。）**不要拿 `rate_lag3/rate.json` 當 GUI 的基準去比延遲**：它是 `--max-lag 3.0`，GUI 預設 0.5 s，延遲欄會整欄變灰（這是刻意的）。
   B1 的 `QLOITER` 會被自動配到 10-26 飛行 1 的近地 `QLOITER`；要和飛行 2 的高處段（`QLOITER #2`）比，用〔編輯配對〕手動配（列會標「手動配對」、產物叫 `compare_manual`）。
   把飛前 `.param` 拖到分頁 → 「參數」頁；〔對照 .param(--against)…〕選飛後那份 → 看「這一趟沒改參數」（相對變化方向與命令列 `--against` 相同）。參數名清單預設**不檢查**（Hero 是 4.6.3，不要套 874611a 的名單）。
   「報告」頁＝各分析 Markdown 原文串接（開頭是 GUI 才有的「判讀」一節，見手冊 §11.6；可〔複製〕）；〔匯出 ▾〕寫到專案根目錄的 `var/pid_advisor/derived/gui_<飛行資料夾>_<檔名>/`（各分析的 JSON／MD 與命令列逐位元相同；`advice`、`param_vs_log`、`compare_manual` 是 GUI 才有的產物）。
   比較頁永遠標「重量、風、輸出裕度沒檢查」——這幾項仍要用 `flight_intake.md` 人工核對並寫進報告；參數頁的引擎 A 草案對 Hero 要勾選才顯示、永遠不匯出 .param，**不是建議值**。
   另外 `compare` 的「延遲 (s)」欄**沒有 `※` 標記**：yaw 的延遲是擺動週期約 1/4 的運動學相位差（roll／pitch 也不是乾淨的內環延遲），**CP01 改變擺動週期後這欄會跟著動，不要讀成內環速度的變化**；內環看 `yaw` 的桿脈衝 ω_r。**條件差太多就不宣稱改善來自參數。** B1（定高 ≥ 3 m）和 10-26 飛行 1（約 1 m）的差異包含高度；和飛行 2 的高處段比較時，那段是爬升下降、不是定高。
5. **判讀**：B1 的主要問題改成「定高 ≥ 3 m、標準協定下，擺動與內環時間常數是多少，和 10-26 飛行 2 的高處段（0.195 Hz、窄帶功率 70%）與飛行 1 的近地段是否一致」（區分 H1 與 H2「擾動激發」）。若傾角是 10-26 之後才加，B1 就多了一個機構變因，要在報告明寫、k 的變化不能單獨歸給傾角。
6. **寫報告**：`pid_advisor/reports/<flight_id>_<主題>.md`（七段格式；`<flight_id>` 是 `var/pid_advisor/flights/` 的資料夾名，同一架次的後續報告用不同 `<主題>` 區分；既有的 `20261027_hero_02_yaw_hunting.md` 是歷史例外——它分析的是 `20261026_hero_01`，`02` 是報告序號）；更新 `experiments/experiment_index.csv`（`HERO-B1` 一列）與 `aircraft/hero.yaml`；**回答前先說明做了什麼、沒做什麼**。

### 5.2 之後

- 使用者批准 CP01 之後，才進 B2（台階 1：`Q_A_RAT_YAW_P` 0.30）；每個台階用**同一份協定**，停止條件與回退寫在 CP01 §5。**修改參數由使用者自己用地面站做**；顧問不連飛控。
- ~~把 NotebookLM 的 3 項「緊張」處理掉（`knowledge/nlm/PID_ADVISOR_NLM_zh.md` §3.2），要不要併進知識庫由使用者決定。~~ → 2026-11-03 使用者同意，已處理（見該報告 §3.2、§5）；§5 第 4 項（N-1–N-8）仍待使用者決定要不要往筆記本加來源。
- Pioneer：等使用者給 Log 與參數檔（`pid_advisor/aircraft/pioneer.yaml` 目前只有使用者給的馬達規格；`pioneer.candidate.yaml` 是專案既有紀錄，未確認；Pioneer 的 HIL 韌體與 Hero 實機不同，注意版本）。
- 新專案的 `CLAUDE.md`（§6 有草案，**要使用者同意才建立**）。
- 整合（§9）：~~是否在 GUI 加一個 PID 顧問分頁、或在 `main.py --cli` 掛 `pid` 子指令——使用者還沒要求~~ → 使用者已要求並完成到 Stage 11（2026-11-03，見檔頭現況註記）；Stage 12–15 仍要先問。

---

## 6. 硬性規則（逐條轉過來；不因使用者在對話中重申而放寬）

來源是使用者最初的需求與來源專案 `CLAUDE.md` 的安全規則。**規則的實質內容在 `docs/pid_advisor.md` §2.1–§2.5 與這一節**（vio_ate_studio 沒有 `CLAUDE.md`，所以 §2 開頭已改成「適用的就是這些」，來源專案的 `CLAUDE#n` 只是出處）。
**如果使用者日後要求顧問連線飛控或寫參數，先停下來徵求明確批准，並比照來源專案對 HIL 板的做法**：開任何埠都要當次取得明確同意且不沿用先前同意、寫參數前先做全表備份並逐項讀回、重開機／刷機／MAVFTP／`LOG_ERASE` 要先問、永不刪除 SD 卡日誌。本模組沒有這些功能。

**未經使用者在對話中明確批准，不得**：連線飛控並寫入參數（實機或 HIL 板）；解鎖馬達、執行馬達測試；上傳或執行飛行任務、改變飛行模式；在飛行中自動修改增益；啟動任何連接實機的測試腳本、把 SITL 用的腳本對實機執行；修改失效保護、停用關鍵限制。

**不可以這樣宣稱**：繫留／手持／不具代表性的地面測試已完成飛行 PID 驗證；合成資料證明實機分析有效（`tests/pid_dfsynth.py` 的資料全是合成的，只證明程式算對）；普通低頻 Log 足以評估完整 gyro 頻譜（要 batch sampler `ISBH/ISBD`）；高相關等於因果；單一峰值證明 tune 正確。

**建議先終止該調參階段、排查後再繼續**：明顯振盪；動力或結構異常；顯著感測器／估測異常（`VIBE` 高、clipping、EKF 創新值大）；不明壓降；反覆輸出受限；轉換行為不符預期。

**版本、資料、機械狀態沒確認前**，不提供看似精確但無根據的 PID 數字；名稱、單位、範圍、預設值、改名與換算若無法依目標韌體版本確認就標「未驗證」，**並且不產生可匯入的修改檔**。

**來源處理**：沒取得的內容不宣稱讀過；分開標示作者主張／官方文件／一般原理／專案建議／假設；記錄時間戳、URL、版本；來源衝突時列出條件而不是混成一個答案；不繞過付費牆或登入；不重製受著作權保護的字幕全文（只存轉述＋時間戳）。

**工具與資料**：測試**絕對不能碰真的硬體**（不開序列埠、不 `mavutil.mavlink_connection`、不呼叫會刷機／解鎖／寫參數的函式）——`tests/test_pid_offline_guard.py` 與 `tests/pid_guard.py` 證明了顧問工具在測試下沒有碰任何 `mavutil` 連線、`serial.Serial`、`subprocess`、`os.system`、`socket` 入口（清單見 `pid_guard.py`；**範圍是這些入口，不是證明一切**）；**新增的 `tests/test_pid_*.py` 一定要匯入 `block_hardware`**（vio_ate_studio 沒有全域 conftest，刻意不加，免得影響既有的 `test_core.py`、`test_gui.py`）；**不要讓任何新程式破壞它**。
下載來的資料與解壓檔是不受信任的資料：放進自己的新目錄、腳本放在別的目錄、用 `-I` 跑；SD 卡日誌永不刪除。

### 建議加進 vio_ate_studio `CLAUDE.md` 的段落（**草案，使用者同意才建立**）

> ## PID 調參顧問（`pid_advisor/`）
> - 離線唯讀：只分析使用者給的 `.bin`／`.param`；**不連飛控、不開序列埠、不寫參數、不解鎖、不改模式、不改失效保護**，除非使用者在對話中逐次明確批准。
> - 工作手冊 `docs/pid_advisor.md`；交接與現況 `docs/HANDOFF_pid_advisor_zh.md`；回答格式七段（判斷／不該做／證據／假說表／建議修改／測試卡／已更新檔案）。
> - 不給沒有證據的 PID 數字；知識庫裡沒有「專案建議值」；機體資料以 `pid_advisor/aircraft/*.yaml` 的 `confirmed` 為準。
> - 測試用 `python -m pytest tests --ignore=tests/test_gui.py -k pid -q`；原始 Log 放 `var/pid_advisor/flights/<id>/raw/`，永不修改、不刪除。

---

## 7. 移植差異與已知問題

完整清單在 [`pid_advisor/PORTING.md`](../pid_advisor/PORTING.md)（位置對照、改了什麼、哪些敘述只是來源專案脈絡、沒搬的東西、驗證、來源副本）。你需要記住的：

- 知識庫與報告裡的 `vtol_hil.*`、`CLAUDE#n`、`HANDOFF_zh.md`、aeroplan 路徑、SITL／HIL 敘述是**來源專案的脈絡**，這裡不存在，**不要去找或去跑**；每個 `.md` 標題下有橫幅提醒。
- `874611a` 原始碼行號指使用者 WSL 內的唯讀樹（`~/ardupilot-airframe`），**不在這個專案裡**；**那棵樹和同機的 `~/ardupilot` 都不要動**（`~/ardupilot` 是別的 session 的活樹）。
- 4.6.3 原始碼：研究時只下載過 25 個指定檔（SRC-GH-463）；2026-11-13 起另有使用者本機的完整 clone `C:\Users\joy46\Downloads\ardupilot`（HEAD `3fc7011a7d`，SRC-463-LOCAL），**只讀、不建置、不執行樹內任何腳本**。
- 來源專案的 `tests/conftest.py`（全域攔截）沒搬；改成 `tests/pid_guard.py` 的 autouse fixture，每個 PID 測試檔匯入（PORTING §2）。
- `pid_advisor/knowledge/nlm/pid_advisor_round9/tools/*.py.txt` 是 NotebookLM 歷史工具，**已封存成 `.py.txt` 並在第一行加 `raise SystemExit(1)`（仿來源專案 `legacy/` 的做法）：它們會用 `nlm` CLI 呼叫使用者的 NotebookLM 帳號、筆記本 ID 寫死在裡面，不要執行、不要改回 `.py`**。
- 要重建改名表：`& $py pid_advisor/scripts/build_renames.py [--check]`（測試會檢查它與 `knowledge/data/renames.json` 同步）。

---

## 8. 驗證紀錄（2026-10-28，移植 session 實際跑過的）

| 項目 | 結果 |
|---|---|
| `python -m pytest tests --ignore=tests/test_gui.py -k pid` | 83 passed（來源專案 64＋移植時 1 個證明攔截有效＋審查後 18 個：yaw 高度與桿脈衝 7、compare／rate 高度條件 6、輸出路徑與預設名稱 3、守門強制匯入與掃描 2） |
| `python -m pytest tests --ignore=tests/test_gui.py` | 94 passed（83 個 PID＋vio_ate_studio 原有 `tests/test_core.py` 11 個） |
| `tests/test_gui.py` | 它是**獨立腳本、不是 pytest 測試**（`python tests/test_gui.py`，可用 `QT_QPA_PLATFORM=offscreen` 無視窗跑）。審查後在專案**複本**（不含 `var/`、`pid_advisor/`）跑過，「全部通過」；移植沒有動 `core/`、`ui/`、`cli.py`、`main.py`，GUI 也沒有 import `pid_advisor`。**沒有在專案原地跑**（它只寫暫存目錄，原地跑只是會在專案裡留下 `__pycache__`；用管線讀它的輸出時要設 `PYTHONIOENCODING=utf-8`） |
| 移植等價性 | 用移植後的 CLI 對搬過來的 Hero 原始 Log 重跑 7 項分析，與來源專案輸出逐欄比對（浮點相對誤差 1e-9）：數值差異 0，只有 2 處路徑字串不同（另有 `yaw.md` 一行說明文字的路徑）。比對對象是**用來源程式重新產生**的輸出（來源專案裡存的 `rate/rate.json` 比較舊，缺 `--max-lag` 與 `※` 欄位，不能拿來比）；審查後新增的離地高度欄位（`altitude`、`alt_median_m`、`alt_max_m`、`alt_range_m`、`by_altitude`、`alt_m`）不在比對範圍，重跑後其餘仍相同 |
| ruff（預設規則）對 `pid_advisor/`、`tests/test_pid_*` | 通過 |
| mypy 對 `pid_advisor`（15 個程式檔；預設設定、`--ignore-missing-imports`） | 通過（NotebookLM 歷史工具已封存成 `.py.txt`，不再被掃到） |
| 原始 Log sha256 | 搬過來的檔與來源相同（`d1d9c093…`）；分析前後不變 |
| 獨立審查（2026-10-28） | 5 個審查者（冷啟動、準確性、安全、移植完整性、數字一致性）＋13 個查證者；12 個確認的問題與多數低嚴重度項目已處理：**第二次飛行的高度（最重要）**、PowerShell 萬用字元、`compare` 的說明與離地高度欄位、失效保護清單（`FS_EKF_THRESH` 0.8）、離線守門的強度與範圍、輸出目錄防護、懸空的 `CLAUDE#n`、NotebookLM 工具封存 |
| **沒驗證的** | Python < 3.14 與 numpy < 2.0（已加 `np.trapezoid` 相容寫法與 f-string token 相容，但只在 3.14.3＋numpy 2.3.5 跑過）；在別的機器上從乾淨環境安裝（`requirements.txt` 加了 `scipy>=1.10`，沒實測最低版本） |

---

## 9. 還沒做、也不要擅自做的事

- 和 vio_ate_studio 既有程式整合：兩邊各有 `.bin` 讀取器（`core/logio.py` 用 pymavlink 逐訊息讀位置來源；`pid_advisor/dflog.py` 用 mmap＋numpy 整型別讀取，欄位單位與倍率只回報）——**目前互不相干**。要整合（共用讀取器、GUI 分頁、`--cli pid`）請先問使用者。
- 給 Pioneer 的任何結論（沒資料）。
- 把來源專案（vtol-hil-studio）裡的副本刪掉（使用者決定）。
- `git init`／commit（vio_ate_studio 不是 repo；使用者沒要求）。
- 寫入 `CLAUDE.md`（§6 草案要使用者同意）。
- **改了知識庫標題或條目 ID 卻不同步規則表**：要在同一個變更裡同步更新 `pid_advisor/data/advice_rules.json` 的錨點（使用者定的維護責任；`tests/test_pid_advice_rules.py` 的錨點一致性測試會紅，這是刻意的閘門，不要為了讓它綠而放寬測試）。
- 給判讀（`advice`）加命令列子指令或黃金母帶：使用者決定先當 GUI 才有的產物（同 `param_vs_log`），要做先問。
- 擴充判讀規則表時：讓規則文字點名參數、寫阿拉伯數字（「4+1」除外）、讓〔官方原文〕門檻出旗標、把官方與影片的張力放進來（`tensions` 目前必須是空清單）、加症狀下拉／勾選清單／提案前提清單——都是使用者已經否決或延後的（前四項規則表驗證器也會擋）；判讀頁的符號、結論字句、C-08 的原因、只有 Yaw 受限的灰化是使用者 2026-11-04 決定的（手冊 §11.6），要改先問。

---

## 10. 檔案索引（先看這幾個）

| 要做什麼 | 讀這個 |
|---|---|
| 了解規則與流程 | `docs/pid_advisor.md`（§2 硬性規則、§7 十二條原則、§8 版本防呆、§9 指標定義、§10 回答格式、§11 工具） |
| 看 Hero 最新結論 | `pid_advisor/reports/20261027_hero_02_yaw_hunting.md`（第一份 `…01_first_look.md` 有撤回，先看更正橫幅） |
| 看變更提案草案與測試卡 | `pid_advisor/reports/20261027_hero_CP01_draft.md`；測試卡 HERO-B1 在第二份報告 §6 |
| 機體資料 | `pid_advisor/aircraft/hero.yaml`（`confirmed` 欄位）、`pioneer.candidate.yaml` |
| 實驗紀錄 | `pid_advisor/experiments/experiment_index.csv` |
| 分層判讀規則 | `pid_advisor/knowledge/quadplane_tuning_rules.md`（R1–R16）、`experience_table.md` |
| 參數改名與單位 | `pid_advisor/knowledge/parameter_version_map.md`、`pid_advisor/data/param_renames.json` |
| 官方流程筆記 | `pid_advisor/knowledge/official_docs_notes.md`（Step 8 yaw bias：官方說大型 QuadPlane 常需刻意傾斜馬達增加航向權限，X 型向外傾） |
| 來源登錄 | `pid_advisor/knowledge/source_registry.md` |
| 新的 yaw 診斷怎麼算 | `pid_advisor/yawloop.py` 檔頭（模型、方法、已知偏差）；`tests/test_pid_yawloop.py` |
| GUI 的知識庫判讀（判讀頁） | `docs/pid_advisor.md` §11.6；評估器 `core/pid_advice.py` 檔頭（結果語意、機型閘門、文字政策、維護責任）；規則表 `pid_advisor/data/advice_rules.json`；頁面 `ui/pid/pages/advice.py`；測試 `tests/test_pid_advice.py`、`test_pid_advice_policy.py`、`test_pid_advice_rules.py`（錨點一致性）、`test_pid_advice_ui.py`。只在 GUI，沒有命令列子指令 |
| 報告／提案／測試卡模板 | `pid_advisor/templates/` |
| 移植細節 | `pid_advisor/PORTING.md`、`pid_advisor/PORT_MANIFEST.json` |
