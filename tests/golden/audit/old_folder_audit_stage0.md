# 舊資料夾稽核報告(唯讀)

- 時間:2026-10-28 15:42:30;耗時 3.1 s
- 舊資料夾:`C:\Users\joy46\Documents\Projects\vio_ate_studio`
- 專案:`C:\Users\joy46\Documents\vio_ate_studio`
- 結果:**沒有阻擋項**

## 1. 檔案清單 comm(排除快取)

- 舊資料夾 153 個檔案;專案 482 個檔案(不含 .git);共有 153 個
- 舊資料夾獨有的非快取檔案:**0**
- 專案獨有:329 個(整合與新增的檔案,不是問題)

## 2. 基準位元相同(身分範圍:pid_advisor/、var/、docs/、tests/test_pid_、tests/pid_)

- 比對 122 個共有檔案:120 個 sha256 相同;不同 2 個:`docs/HANDOFF_pid_advisor_zh.md`, `pid_advisor/PORTING.md`
- 不在例外清單的差異:**0**(例外只有 `docs/HANDOFF_pid_advisor_zh.md`, `pid_advisor/PORTING.md`)
- 其餘共有檔案 31 個,sha256 不同 25 個(整合開始後本來就會不同,資訊用)

## 3. git

- 舊資料夾有 `.git`:False

## 4. Hero 原始 log

- 專案:`var/pid_advisor/flights/20261026_hero_01/raw/2026-10-26 15-32-54.bin` 20,755,925 B;釘選問題:無(sha256 已驗證:True)
- .param:`var/pid_advisor/flights/20261026_hero_01/raw/hero.param`;釘選問題:無
- 複本 [舊資料夾] `C:\Users\joy46\Documents\Projects\vio_ate_studio\var\pid_advisor\flights\20261026_hero_01\raw\2026-10-26 15-32-54.bin`:20,755,925 B,sha256 相同
- 複本 [舊資料夾] `C:\Users\joy46\Documents\Projects\vio_ate_studio\var\pid_advisor\flights\20261026_hero_01\raw\hero.param`:22,580 B,sha256 相同

## 5. Copter log(釘選)

| log | 大小 | 問題 |
|---|---|---|
| 117 | 173,858,816 | 無 |
| 118 | 120,074,240 | 無 |
| 119 | 130,494,464 | 無 |
| 120 | 15,519,744 | 無 |
| 121 | 1,055,481,856 | 無 |
| 122 | 195,448,832 | 無 |
| 123 | 96,686,080 | 無 |
| 124 | 382,394,368 | 無 |

## 6. 專案內的舊路徑引用(5 行)

- `README.md:17`  cd C:\Users\joy46\Documents\Projects\vio_ate_studio
- `docs/DATA_MANIFEST.md:29` (帶搬遷註記) | Hero 原始 log 與 `hero.param` 的複本 | 搬遷註記:目前只有舊資料夾 `C:\Users\joy46\Documents\Projects\vio_ate_studio\var\pid_advisor\flights\20261026_hero_01\raw\`(sha256 相同) | *
- `docs/HANDOFF_pid_advisor_zh.md:3` (帶搬遷註記) > **搬遷註記(2026-10-28)**:本模組已從 `C:\Users\joy46\Documents\Projects\vio_ate_studio`(非 git 的獨立資料夾,留作備份、不再維護)
- `docs/HANDOFF_pid_advisor_zh.md:11`  `C:\Users\joy46\Documents\Projects\vio_ate_studio`。
- `pid_advisor/PORTING.md:3` (帶搬遷註記) > **搬遷註記(2026-10-28)**:本模組已從 `C:\Users\joy46\Documents\Projects\vio_ate_studio`(非 git 的獨立資料夾,留作備份、不再維護)

## 附註

- 沒有『舊資料夾與專案以外』的 Hero 原始 log 複本(未指定 --extra-copy 或找不到):刪除舊資料夾後 Hero 只剩 git 忽略的 var/ 與 SD 卡——請使用者指定備份位置(計畫第 10 節第 4 項)
- 8 個 Copter log 只存在專案的 git 忽略 output/(舊資料夾沒有):尚無獨立備份複本,sha256 只記在基準備份的 SHA256_MANIFEST.txt
- 專案內引用舊路徑的行:5(其中 3 行帶『搬遷註記』標記);Stage 14 前要全部處理
