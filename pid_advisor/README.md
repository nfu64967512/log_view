# pid_advisor：ArduPlane QuadPlane PID 調參顧問的知識庫與紀錄

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](PORTING.md)。

工作手冊（角色、硬性規則、流程、指標定義、回答格式）在 [`docs/pid_advisor.md`](../docs/pid_advisor.md)。
分析工具是 `pid_advisor/`（`python -m pid_advisor`，離線唯讀）。

```
pid_advisor/
├── knowledge/      # 研究結果：來源登錄、影片筆記、官方文件筆記、分層規則、知識表、參數版本對照
├── data/           # 工具執行期資料：param_renames.json（舊名→新名＋倍率）、param_names_A8_874611a.txt／param_names_copter_4.6.1.txt（參數名清單）、
│                   #   advice_rules.json（GUI 知識庫判讀的規則表，見下方）
├── aircraft/       # airframe_profile.yaml（空白模板）＋ *.candidate.yaml（專案既有紀錄，未確認）
├── templates/      # flight_intake（資料接收單）、flight_test_card、change_proposal、tuning_report
├── experiments/    # experiment_index.csv（每個實驗一列）
└── reports/        # 每次分析的報告（Markdown，進版控）；原始 Log 與衍生資料放 var/pid_advisor/（不進版控）
```

## 狀態（2026-10-28 更新）

- 框架、模板、工具已建立；**2026-10-27 起分析過 Hero 的一個實機架次**（`reports/20261026_hero_01_first_look.md`、`reports/20261027_hero_02_yaw_hunting.md`；後者更正前者關於 yaw 延遲的三點）。
  使用者回報的主要異常：懸停時機頭一直轉來轉去（yaw 擺動）。目前有一份**未批准**的變更提案草案（`reports/20261027_hero_CP01_draft.md`）和一份測試卡草案（HERO-B1）。Pioneer 還沒有資料。
- 知識庫（`knowledge/`）：
  - 影片：Chris Rosser 6 支（ArduCopter，作者明說針對約 8 吋槳以下的小機），只有英文**自動**字幕（ASR）。261 條條目是轉述＋時間戳；
    **第二輪已在瀏覽器頁內對原始 ASR 字幕逐條核對**（通過 146、修正 115、剔除 0），字幕全文依著作權規則沒有存檔。影片畫面上的數值沒看到；第 6 支是付費課程宣傳，只有課綱。
  - 官方：7 份文件——Plane wiki 4 頁（OV、TP、QP、TR）＋參數表 latest、V4.6.3、V4.7.1（以擷取當天網頁＋wiki 原始檔 commit 為準）。
  - **2026-11-03 補登**（NotebookLM 第九輪找到、使用者同意後併入）：1 支 QuadPlane 短片（Han_Fpv，`video_notes.md` §10 的 V7，5 條；只有英文 ASR、機體與韌體不明；D 的說法只當 A／B 層的待驗證線索，其餘只當旁證），
    以及官方 VTOL QUICKTUNE、Tips for Improving QuadPlane Safe Operation、Building a QuadPlane 三頁的指定段落（只有 NotebookLM 文字層，`official_docs_notes.md` §1.7）。
  - 原始碼：874611a 唯讀樹＋GitHub tag `Plane-4.6.3`／`Plane-4.7.1`；結構化結果在 `knowledge/data/`。
  - **沒有任何一條經過 SITL 或實機飛行驗證**；各檔檔頭寫明驗證狀態與未決事項。
- 讀法：先看 `knowledge/quadplane_tuning_rules.md`（分層判讀與流程）與 `knowledge/experience_table.md`（經驗→條件→證據→VTOL 轉譯→驗證）；
  要追原始依據再用條目 ID 查 `knowledge/video_notes.md`（約 1.1 MB，用錨點 `#v3-48` 之類跳）、`official_docs_notes.md`、`parameter_version_map.md`。
- 數字政策見 `docs/pid_advisor.md` §2.5：知識庫裡沒有「本專案建議值」。

## 判讀規則表（`data/advice_rules.json`）

人工維護的知識庫判讀規則表（第一批 20 條加後來的航向輸出受限，共 21 條；id 帶 `ADV:` 命名空間，和知識庫 ID 分開）。GUI「PID 調參」分頁的面板在摘要卡建好之後讀它
（`ui/pid/panel.py` 的 `_build_advice`），交給評估器 `core/pid_advice.py`，結果畫在「判讀」頁、全文寫進報告頁開頭的「判讀」一節（頁面本身不讀規則表）；
只在 GUI，命令列沒有對應子指令。每條規則只寫謂詞名稱與參數（白名單，不 eval）、出處錨點與文字，判定在 Python。
政策由 `load_registry` 的驗證器擋（不合法就丟例外）：文字欄位不准有阿拉伯數字（唯一例外是「4+1」）、不准點名參數（Log 欄位只寫在 `log_fields`）、
不准用正常／通過／健康／安全／可以繼續這類結論字；`kb_refs` 只存檔名＋標題／表格首格／粗體 ID／條列子字串，**不存行號**；門檻只准〔官方原文〕、
`display_only`，永遠不出旗標。細節見手冊 §11.6。

**維護責任**：改 `knowledge/` 裡的標題或條目 ID 的人，要在**同一個變更**裡同步更新這個檔的錨點；`tests/test_pid_advice_rules.py` 的錨點一致性測試讀目前的知識檔逐條比對，對不上就紅（刻意的）。執行中的 GUI 只讀一次規則表（`lru_cache`），改了這個檔要重開程式才生效。

## 開始分析前要先拿到的資料（一次列出）

| # | 項目 | 為什麼需要 | 專案已有的線索（未確認） |
|---|---|---|---|
| 1 | 實機的**完整 ArduPlane 版本**（stable／dev／自訂、git hash；`.BIN` 的 `VER`／開機訊息就有） | 參數名與單位依版本不同（4.6.3 與 874611a 的 `Q_P_*` 名稱不同），不確認就不能給可匯入的修改 | 原廠參數檔 4.6.3；Pioneer 那顆 Orange+ 出廠 4.7.1 `dbe79216`；HIL 板 4.8.0-dev `874611aa` |
| 2 | ~~是否確定是非傾轉、非尾坐的 4+1~~ **已答（2026-10-27）：使用者主要使用 4+1**（4 升力＋1 前推的構型本身就是非傾轉、非尾坐）；「主要」是否表示另有別種構型的機體，還沒問 | 決定控制分層與可移植的方法 | 板上參數 `Q_FRAME_CLASS 1`、`Q_FRAME_TYPE 1`、`Q_TILT_ENABLE 0`、`Q_TAILSIT_ENABLE 0`、`SERVO3_FUNCTION 70` |
| 3 | **起飛重量**、**升力槳尺寸**（與馬達、電池） | 慣量與推力裕度，判斷限制是能力問題還是增益問題 | 手冊：Pioneer 22 吋、Hero 15 吋；重量有兩組數字（24.6／6.65 kg 與 24.9／7.0 kg），都未確認是實機 |
| 4 | 完整 **`.param`**（從要調的那架讀出的全表，不是原廠差異檔） | 目前值、濾波、限制、Log 設定 | 原廠差異檔只列部分參數 |
| 5 | 一份含 **QSTABILIZE 與 QHOVER** 的 **`.BIN`**（最好有穩定懸停＋各軸小幅操作） | rate 追蹤、輸出裕度、hover thrust、振動 | 無 |
| 6 | **最主要的異常現象**（什麼模式、什麼動作、什麼時候發生、多嚴重） | 決定先查哪一層 | 無 |

有了 1、2、4、6 就能先做參數與版本盤點；5 到手才能做 Log 分析。沒有飛行資料前，顧問不產生分析結論、不給 PID 初值。

**Hero 目前的答覆（2026-10-27）**：1 ✔（4.6.3，`3fc7011a`，Log 證實）、2 ✔（4+1）、3 部分（重量只有「小於約 7 kg」；槳 1550 全碳纖 15 吋；馬達 M4112 KV460；後馬達外偏約 2°，細節未確認）、
4 ✔（`hero.param`）、5 ✔（`2026-10-26 15-32-54.bin`：飛行 1 約 1 m 懸停、飛行 2 爬升到約 10.5 m）、6 ✔（懸停 yaw 擺動）。詳見 `aircraft/hero.yaml`。**Pioneer 只有 3 部分**（2026-11-04 馬達規格：升力 6518 KV200、前推 6525 KV180，見 `aircraft/pioneer.yaml`），其他五項都還沒有。

## 使用流程

1. 把資料放進 `var/pid_advisor/flights/<flight_id>/raw/`，填 [`templates/flight_intake.md`](templates/flight_intake.md)。
2. `inventory` → `params` → `segments` → `rate`（見手冊 §11）。
3. 依 [`templates/tuning_report.md`](templates/tuning_report.md) 寫報告到 `reports/<flight_id>_<主題>.md`。
4. 要改參數時寫 [`templates/change_proposal.md`](templates/change_proposal.md)＋[`templates/flight_test_card.md`](templates/flight_test_card.md)，**等使用者批准**；
   實驗登記在 `experiments/experiment_index.csv`。
5. 下一架次回來後 `compare`，在報告與索引記錄結果與決定。
