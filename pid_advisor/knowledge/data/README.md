# knowledge/data：原始碼研究的結構化資料（2026-10-26）

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../../PORTING.md)。

這些檔由研究代理在 2026-10-26 產生，是知識檔（`../parameter_version_map.md` 等）引用的 **S1／S2／S3／renames／pmap** 的實體。
只含從 ArduPilot 原始碼（GPLv3）讀出的事實與行號，不含影片字幕或文件全文。

| 檔 | 內容 | 來源 |
|---|---|---|
| `S1.json`／`S1.md` | 姿態／rate 內迴圈、AC_PID、馬達（Q_M_*）、陀螺濾波與 harmonic notch、batch sampler 的參數定義（單位、範圍、預設、Plane 覆寫預設） | 874611a 唯讀樹 |
| `S2.json`／`S2.md` | 位置控制器（Q_P_*）、Loiter、WP、轉換與 assist、Q_OPTIONS、固定翼 rate 控制器 | 874611a 唯讀樹 |
| `S3.json`／`S3.md` | DataFlash message 欄位／單位／寫入條件、PID Flags、Plane 模式編號、LOG_BITMASK | 874611a 唯讀樹 |
| `renames.json`／`renames.md` | 4.6.3 → 4.7.1 → 874611a 的參數改名、單位與倍率（60 條，每條附檔名:行號） | GitHub tag `Plane-4.6.3`（3fc7011a）、`Plane-4.7.1`（dbe79216）的 raw 檔＋874611a |
| `pmap_final.json` | 機器可讀的參數／Log／模式對照（只放有原始碼依據的） | 以上整合 |
| `raw_sha256.txt` | 下載的 4.6.3／4.7.1 原始檔 sha256 前 16 碼（原始檔本身沒進 repo，只在當天的 session scratchpad） | GitHub raw |

- 874611a 唯讀樹：WSL `~/ardupilot-airframe`（分支 `airframe_base`，HEAD `874611aa3ba3…`，上游基底 85d417ee＝2026-04-06 master；樹內 `git status` 乾淨）。
- 檔內出現的 `…/scratchpad/…` 路徑是產生當天的暫存位置，已不存在；要重驗請照檔內的「檔名:行號」回到原始碼。
- 工具 `pid_advisor` 用的精簡改名表 `pid_advisor/data/param_renames.json` 由
  `pid_advisor/scripts/build_renames.py` 從本目錄的 `renames.json` 產生。
