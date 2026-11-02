# 移植說明：vtol-hil-studio → vio_ate_studio（2026-10-28）

> **搬遷註記(2026-10-28)**:本模組已從 `C:\Users\joy46\Documents\Projects\vio_ate_studio`(非 git 的獨立資料夾,留作備份、不再維護)
> **複製**進 `C:\Users\joy46\Documents\vio_ate_studio`(有 git 的主專案),**之後只改主專案這份**。
> 以下內文裡的路徑、「不是 git repo」「沒有 commit」「尚未整合」都是搬遷前的狀況;現況:
> `pid_advisor/`、`docs/`、`tests/test_pid_*.py` 已納入 git;`var/` 不進版控;`python main.py --cli pid …` 已接上;
> `requirements.txt` 已加 `scipy`、`pytest`;整合測試見 `tests/test_pid_integration.py`。GUI 分頁與共用讀取器**仍未整合**(§9 的其餘項目照舊)。

PID 調參顧問原本是在 `C:\Users\joy46\Documents\Projects\vtol-hil-studio` 裡做出來的；使用者 2026-10-28 說明它應該放在 vio_ate_studio，
所以整個功能模組（程式、測試、知識庫、報告、機體資料、原始 Hero Log）搬進這裡。**這裡是之後的主要位置**；交接文件在
[`docs/HANDOFF_pid_advisor_zh.md`](../docs/HANDOFF_pid_advisor_zh.md)，這份只說「什麼從哪來、改了什麼、哪些敘述只是來源專案的脈絡」。
每個檔案的來源、來源 sha256、移植後 sha256 與轉換方式（`copy`／`rewrite`／`new`）都在 [`PORT_MANIFEST.json`](PORT_MANIFEST.json)（`src_sha256` 是移植當時的值；來源專案的副本之後有些被改過，所以不一定還相等；`post_port_edit: true` 的檔在移植後又改過）。

## 1. 位置對照

| 內容 | 來源（vtol-hil-studio） | 這裡 |
|---|---|---|
| 程式（12 個檔，含 `__init__`、`__main__`） | `vtol_hil/pid_advisor/*.py` | `pid_advisor/*.py`（`python -m pid_advisor`） |
| 改名對照表與參數名清單 | `vtol_hil/pid_advisor/data/param_renames.json`、`vtol_hil/sitl/data/param_names_A8_874611a.txt` | `pid_advisor/data/` |
| float32 小工具 | `vtol_hil/params/values.py` 的 `as_f32`、`fmt_param` | `pid_advisor/f32.py`（最小子集，新檔） |
| 腳本 | `scripts/pid_advisor_run.py`、`scripts/pid_advisor_build_renames.py` | `pid_advisor/scripts/run_isolated.py`、`pid_advisor/scripts/build_renames.py` |
| 測試 | `tests/pid_advisor/*.py` | `tests/test_pid_*.py`、`tests/pid_dfsynth.py`（合成 DataFlash 產生器） |
| 工作手冊 | `docs/pid_advisor.md` | `docs/pid_advisor.md` |
| 知識庫、機體資料、模板、實驗索引、報告 | `pid_advisor/{knowledge,aircraft,templates,experiments,reports,README.md}` | `pid_advisor/` 底下同名同結構（相對連結不變） |
| NotebookLM 諮詢紀錄（側 session 產生） | `docs/nlm/PID_ADVISOR_NLM_zh.md`、`docs/nlm/pid_advisor_round9/` | `pid_advisor/knowledge/nlm/` |
| 原始 Hero Log 與 `.param`（20 MB，sha256 已核對） | `var/pid_advisor/flights/20261026_hero_01/raw/` | 同路徑（`var/` 已加入 `.gitignore`） |
| 原廠參數檔（唯讀複製，sha256 與報告記載相同） | `aeroplan-studio/runs/artifacts/AIRFRAME_PARAMS/vendor/{Hero,Pioneer}_VTOL_V4.6.3.param` | `pid_advisor/aircraft/vendor/` |

## 2. 移植時改了什麼

**程式**
- 匯入 `vtol_hil.pid_advisor.*` → `pid_advisor.*`（8 個檔：`__main__`、`balance`、`firmware`、`inventory`、`paramfile`、`rate`、`segments`、`yawloop`；`__init__`、`dflog` 與來源逐位元相同；`compare` 移植當時相同、審查後加了離地高度提示欄位與標籤，見下面「審查後又改了」）。
- `paramfile.py`：`from vtol_hil.params.values import as_f32, fmt_param` → `from pid_advisor.f32 import …`（`f32.py` 的兩個函式與原版逐字相同）。
- `firmware.py`：參數名清單路徑從 `<repo>/vtol_hil/sitl/data/…` 改成套件自己的 `data/`。
- `__main__.py`：來源專案靠 `import vtol_hil` 的副作用把 stdout／stderr 改成 UTF-8；這裡改成 `__main__` 自己在模組層級做——**只要匯入 `pid_advisor.__main__`（測試、之後的整合）就會改宿主行程的 stdout／stderr 編碼**，和來源專案匯入 `vtol_hil` 時的行為相同。**沒有**複製來源的 `MAVLINK20=1` 設定（讀 `.bin` 用 `DFReader`，不走 MAVLink 連線，且不想對 vio_ate_studio 的行程環境產生副作用）。
- `metrics.py`：`np.trapezoid`（numpy ≥ 2.0 才有）→ 相容寫法 `getattr(np, "trapezoid", None) or np.trapz`。
- `scripts/build_renames.py`、`run_isolated.py`：repo 根目錄從 `parents[1]` 改 `parents[2]`；`param_renames.json` 的 `generated_by` 欄位隨之改成新路徑，所以**用新腳本重新產生**了該檔（與來源版本只差這一行）。

**測試**
- 匯入改成 `from pid_advisor import …`；`tests.pid_advisor.dfsynth` → `tests.pid_dfsynth`；比照 `tests/test_core.py` 在檔頭插入專案根目錄到 `sys.path`。
  **扁平放在 `tests/` 而不是 `tests/pid_advisor/` 是刻意的**：用 pytest 預設的 prepend 匯入模式，`tests/pid_advisor/` 會讓測試的子目錄變成頂層名稱 `pid_advisor`，蓋掉真正的程式套件。
- `test_pid_offline_guard.py` 重寫：來源版靠來源專案的 `tests/conftest.py` 在來源攔截 `serial`／`mavlink_connection`／`subprocess`／`socket.connect`；本專案沒有 conftest，改成檔內的 `hardware_blocked` fixture（monkeypatch 三個入口），
  並**新增一個測試證明攔截本身有效**，所以測試數從 64 變 65（審查後又增加，現在見 §5）。原始碼掃描另外相容 Python < 3.12（f-string 的 token 型別 3.12 才有）。
- `test_pid_paramfile.py`：改名對照表同步檢查指向新腳本路徑。

**文件與知識庫**
- 只改「自己的檔案路徑」：`python -m vtol_hil.pid_advisor` → `python -m pid_advisor`；`vtol_hil/pid_advisor/…` → `pid_advisor/…`；`scripts/pid_advisor_*.py` → `pid_advisor/scripts/…`；
  `tests/pid_advisor/…` → `tests/test_pid_*.py`；`vtol_hil/sitl/data/param_names_A8_874611a.txt` → `pid_advisor/data/…`；一個相對連結 `../../vtol_hil/pid_advisor/data/…` → `../data/…`。
- 每個 `.md`（模板除外）標題下加一行「移植說明」橫幅指向這份文件。
- JSON、YAML、CSV 與 NotebookLM 工具腳本**原樣複製**（內容是紀錄，不改路徑文字）。

**審查後又改了（2026-10-28，5 個獨立審查者＋13 個查證者；細節與數字見交接文件 §8）**
- **最重要的更正**：第一份 Hero 報告把兩次飛行都寫成「離地約 1 m」；實際飛行 2 爬升到約 10.5 m（審查者讀 `POS.RelHomeAlt` 發現，我獨立重算確認）。報告、`hero.yaml`、實驗索引、README、CP01 草案、交接文件都已更正；新增 `yaw_ge3m` 衍生輸出（≥ 3 m 那段）。
- 程式：`yaw` 每個區段與每次桿脈衝印離地高度（`POS.RelHomeAlt`）、標「不是定高」；`rate` 的條件欄位加 `alt_median_m`／`alt_max_m`／`alt_range_m`（NaN 不算、全是 NaN 就不寫）；`compare` 的提示規則：高度中位數**任一方向**差 > 2 倍（較小者至少當 0.5 m）、高度變化範圍差 > 2 m；任一邊沒有資料（含 NaN）的欄位列入每列的 `unchecked`，標題兩種分支都寫「未檢查：…」；標籤改成「提示欄位都在門檻內（重量、風、輸出裕度沒檢查）」，不再寫「條件可比」；
  CLI 的輸出目錄防護：`params --against` 的第二個檔也要擋、而且輸出目錄通過防護後才建立。
- 測試：新增 `tests/pid_guard.py`（比照來源 `conftest.py` 的攔截清單，autouse，所有 PID 測試檔匯入）；離線守門測試改成用 `ast` 掃描原始碼（含 `import os, socket` 這類寫法）、強制每個 PID 測試檔匯入守門（也用 `ast` 檢查）、跑全部 7 個子指令、掃描清單加 `mavutil`／`os.system`／`urllib`／`ctypes` 等；新增離地高度與輸出目錄防護的測試。PID 測試 65 → 83（第二、三輪審查後再補：`compare` 高度規則雙向、未檢查清單、`--out` 預先檢查與預設名稱帶飛行標籤、NaN 高度、`ast` 掃描與強制匯入守門等）。
- `knowledge/nlm/pid_advisor_round9/tools/*.py` 封存成 `.py.txt`（第一行 `raise SystemExit(1)`）：它們會呼叫使用者的 NotebookLM 帳號。
- 文件：`docs/pid_advisor.md` §2 不再說「CLAUDE.md 全部適用」（這裡沒有 CLAUDE.md）；失效保護清單更正（`FS_EKF_THRESH` 0.8 不是 0）；PowerShell 的萬用字元問題；`compare` 的說明；報告命名規則；官方文件數（7 份）；幾個數字範圍與四捨五入。
- **來源專案的副本沒有跟著更新**這些審查後的修正（只有先前的外環增益數字同步過）：**只以這裡為準**。

**既有檔案（只加不改）**：`requirements.txt` 加 `scipy>=1.10`、`.gitignore` 加 `var/`、`README.md` 末尾加一節 PID 顧問的簡介。修改前的備份在移植 session 的暫存目錄（不持久，不必找）：三個檔都只在**末尾追加**，追加的內容就是 `requirements.txt` 最後一行、`.gitignore` 最後一行、`README.md` 的最後一節。

## 3. 哪些敘述只是來源專案的脈絡（provenance），在這裡不存在或不適用

知識庫與報告是在 vtol-hil-studio 的脈絡下寫的，以下類型的文字**刻意沒改**，讀的時候當「出處紀錄」，不要去找或去跑：

- `vtol_hil.params …`、`vtol_hil.sitl …`、`vtol_hil/sitl/data/wsl_copy/parm/…` 等來源專案的工具與疊層檔（例：影片筆記裡「驗證方式：用 `vtol_hil.params --sitl <I> dump`」）。
- `CLAUDE#n`（來源專案 `CLAUDE.md` 的安全規則編號）、`HANDOFF_zh.md`、`docs/nlm/ask.py`、`NLM_SIMULATOR_REQUIREMENTS_zh.md`。
  這些規則的**實質內容**已寫在 `docs/pid_advisor.md` §2 與交接文件 §6，不依賴來源專案的檔案。
- aeroplan-studio 的檔案路徑（原廠參數檔所在、機體規格手冊摘要 `airframe_specs_from_manuals.md`）。原廠參數檔已複製到 `pid_advisor/aircraft/vendor/`；手冊摘要沒有複製。
- SITL／HIL／Pioneer 板上 CubeBlack 等專案脈絡，以及 874611a 原始碼樹（使用者 WSL 內的 `~/ardupilot-airframe`，唯讀）。**行號引用（`AC_WeatherVane.cpp:110` 之類）指的是那棵樹，不在這個專案裡**。
- 「本專案」一詞在知識庫條目裡指 vtol-hil-studio。

## 4. 沒有搬的東西

- 來源專案的整個測試基礎設施：`tests/conftest.py`（全域硬體攔截；這裡改成 `tests/pid_guard.py` 的 autouse fixture，每個 PID 測試檔匯入）、`pyproject.toml` 的 ruff／mypy 設定。這裡沒有設定檔，ruff（預設規則）與 mypy（`--ignore-missing-imports`）對模組程式碼和 PID 測試都乾淨。
- `var/pid_advisor/derived/` 裡的衍生資料：Hero 的那幾份已在這裡用移植後的工具重新產生（見 §5）；`sitl_smoke*`（來源是 D: 上的 SITL Log）、`full48_*`、`vendor_*` 沒搬。
- 機體手冊摘要、SITL Log、原廠手冊 PDF 等廠商或其他專案的資料。
- 來源專案的 `CLAUDE.md` 指標段落（那份提案本來就還沒被使用者同意）。

## 5. 驗證

- PID 測試現在是 **83 個全過**（來源專案 64 個＋移植時 1 個證明攔截有效＋審查後 18 個）；`tests/test_core.py`（vio_ate_studio 原有）11 個仍全過（合計 94）；`tests/test_gui.py` 是獨立腳本（`python tests/test_gui.py`，可 `QT_QPA_PLATFORM=offscreen`），在專案複本跑過、全部通過，沒有在專案原地跑。
- **移植等價性**：用移植後的 CLI（走隔離模式啟動器）對搬過來的原始 Hero Log 重跑 `inventory`、`segments`、`rate --max-lag 3.0`、`balance`、`yaw`、`params`（兩種）,
  與來源專案同一份資料的輸出逐項比對（JSON 逐欄，浮點相對誤差 1e-9）：**數值差異 0**，只有兩處路徑字串不同（改名表路徑、原廠檔路徑）與 `yaw.md` 一行說明文字的路徑。

## 6. 來源專案裡的副本

vtol-hil-studio 裡的原檔（`vtol_hil/pid_advisor/`、`pid_advisor/`、`tests/pid_advisor/`、`docs/pid_advisor.md`、`scripts/pid_advisor_*.py`、`docs/nlm/PID_ADVISOR_NLM_zh.md`、`docs/nlm/pid_advisor_round9/`）**都還在**，
而且都是未 commit 的新檔。移植 session **沒有刪除它們**（刪掉就沒有 git 紀錄可救）。**之後只改這裡**；那邊的副本要不要清掉由使用者決定。
