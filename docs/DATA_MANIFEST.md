# 資料清單:真實 log、備份、黃金母帶

> 建立於 PID 整合 Stage 0(2026-10-28),在**未改動任何產品程式**的基準上。原始 log 不進 git(`var/` 與 `output/*.BIN` 被忽略,單檔 20 MB~1 GB);只提交小的黃金 JSON / Markdown。
> `tests/real_logs.py` 以大小 + sha256 釘住下表的檔案;`tests/test_pid_golden.py` 會核對本文件和釘選值一致。

## 1. 真實飛行 log(sha256 以 `tests/real_logs.py` 為準)

| 代號 | 路徑(相對專案根) | 位元組 | sha256 | 機型 | 說明 |
|---|---|---:|---|---|---|
| hero | `var/pid_advisor/flights/20261026_hero_01/raw/2026-10-26 15-32-54.bin` | 20755925 | `d1d9c093abce994671012560a474f4dd9b5021d359320c3c34c3892d2458da52` | quadplane | Hero VTOL V4.6.3(ArduPlane QuadPlane),唯一的 QuadPlane 實機 log |
| 117 | `output/00000117.BIN` | 173858816 | `5a31087719203997dbfa4b88b0fded66993c2ba896829692f2f3bbabd89aa999` | multicopter | ArduCopter 地面(從未解鎖)測試 log |
| 118 | `output/00000118.BIN` | 120074240 | `7d0fbd665dc956d53d884c9893d1b1f488ef00ffd51f0d447d40d2a8c6ed0e54` | multicopter | ArduCopter 地面(從未解鎖)測試 log |
| 119 | `output/00000119.BIN` | 130494464 | `c558c557b939dafc5bb95cbff1eb53a45a20caad05933b5e07236be154cbd548` | multicopter | ArduCopter 地面(從未解鎖)測試 log |
| 120 | `output/00000120.BIN` | 15519744 | `a77c2e6b99bcbbedebbdcf44fab574c77a12ed09ea46cd067c3005fa13cb5d56` | multicopter | ArduCopter 短 log(約 61 s,從未解鎖) |
| 121 | `output/00000121.BIN` | 1055481856 | `702807f791dd4ac93c633b87cd5caee8ab9eb647a10e476b986b1c7ff7b92a72` | multicopter | hexa X 飛行 log(解鎖 243.9~633.1 s);1 GB,載入約 3 GB RAM |
| 122 | `output/00000122.BIN` | 195448832 | `4f344d0d831e172972b0c1510bfb6c8f053926172233bea7dfa72999f765f37f` | multicopter | ArduCopter 地面(從未解鎖)測試 log |
| 123 | `output/00000123.BIN` | 96686080 | `751eca0bd84ce3d75ed2ae8de61a9f8cf3496818483709db9092feebf7b92661` | multicopter | ArduCopter 地面(從未解鎖)測試 log |
| 124 | `output/00000124.BIN` | 382394368 | `23817f07b8dfe28e359d31efa581af415b6d055b4bc6d2557441b41eaca012f9` | multicopter | hexa X 飛行 log(兩次解鎖:343.4~627.3 s、881.3~1270.3 s) |
| hero_param | `var/pid_advisor/flights/20261026_hero_01/raw/hero.param` | 22580 | `a83fdc08ecabd6f28a69cfc1675252c34e3d7b23239172c1dbfa6e44dbb76639` | quadplane | Hero 的參數檔 |

8 個 Copter log 合計 2169958400 B(約 2.17 GB)。Hero 的資料範圍(log 秒)約 62.2~339.9;`output/00000124.BIN` 有兩次解鎖(343.4~627.3 s、881.3~1270.3 s),`00000121.BIN` 一次(243.9~633.1 s);117、118、119、120、122、123 從未解鎖(地面測試)。

## 2. 備份位置

| 內容 | 位置 | 說明 |
|---|---|---|
| 專案原始碼的檔案層級基準備份(取代基準 commit) | `C:\Users\joy46\Documents\vio_ate_studio_baseline_20261028\` | 203 個來源檔的原樣複本 + `SHA256_MANIFEST.txt` + 備份當下的 git 狀態;**不含** `.git`、`__pycache__`、`var/`、`output/*.BIN` |
| 上表所有 log 的雜湊 | 同上資料夾的 `SHA256_MANIFEST.txt` 區段 [2] | 只有雜湊,沒有檔案 |
| Hero 原始 log 與 `hero.param` 的複本 | 搬遷註記:目前只有舊資料夾 `C:\Users\joy46\Documents\Projects\vio_ate_studio\var\pid_advisor\flights\20261026_hero_01\raw\`(sha256 相同) | **刪除舊資料夾後只剩專案的 git 忽略 `var/` 與 SD 卡**——請在刪除前指定一個獨立備份位置(計畫第 10 節第 4 項) |
| 8 個 Copter log | 只有專案的 git 忽略 `output/` 與 SD 卡 | 尚無獨立複本;約 2.17 GB,請指定備份位置(計畫第 10 節第 5 項) |

## 3. 黃金母帶(整合之前的行為,之後每個階段必須位元相同或落在被宣告的差異內)

### 3.1 Hero:`tests/golden/hero/v1/`(進版控,20 個檔 + `hero.param` + `hero_bin.sha256` + `MANIFEST.json`)

十個產品(`inventory`、`params_874611a`、`params_vs_vendor`、`segments`、`rate`、`rate_lag3`、`balance`、`yaw`、`yaw_ge3m`、`compare_self`)各一個 `.json` 與 `.md`;指令與忽略規則見 `tests/golden/hero/v1/MANIFEST.json` 與 `tests/pid_golden.py`。

| 檔案 | 位元組 | sha256 |
|---|---:|---|
| `balance/balance.json` | 13768 | `4f8766f2813a0977c2a0a0cc80563473e1c6ec5cc951eeacfa3f35ad3f225ef6` |
| `balance/balance.md` | 2307 | `aa717bde166c37c25d2a7a440282b4623a34e364dab68354e01fbc26694f002c` |
| `compare_self/compare.json` | 19933 | `f3166daa090a8897f9edae67f23ce9f0f4eae9b1e34aeb10a091a22d9205f696` |
| `compare_self/compare.md` | 4686 | `c4b7e9474e0da8657b553c00bb97231480305feea445d03755d278ee993cc3df` |
| `inventory/inventory.json` | 87584 | `42b0ee07b0be3c09a57b5e919f5c5c048e0ac018f535d4b53d80b94d4ad73fd0` |
| `inventory/inventory.md` | 12198 | `17b826454cb5bfcdc96871601924625f20eefa11f7b1b5d86e981e920765a531` |
| `params_874611a/params.json` | 43830 | `a9ad60a771ef377ca90db10164beb09ba73457b1b2cb79746d0147cd832eb5ea` |
| `params_874611a/params.md` | 24148 | `e6e240bc695b90710aff394c4548c050b73ab09d99f9200d092bc0996b3093be` |
| `params_vs_vendor/params.json` | 38133 | `e704866c0c817a8d08ae006e3466a7b5be2b36e552125249af4b278020b0f453` |
| `params_vs_vendor/params.md` | 11712 | `a1604a0a6bfa6a86ba456951632039278114bb95ae65f3e2b007527ed4a398d8` |
| `rate/rate.json` | 38767 | `e383ad4d12f555f10990829092bbdcb0a0558b4f4cccfb8ebc9968d1c434335a` |
| `rate/rate.md` | 8830 | `665f4dfc3547b16b539b0819c6f13aeba9e7292aa8b5fae4e22e5e1d1e596f65` |
| `rate_lag3/rate.json` | 38761 | `bdda84260abc065292e5e440e29050decb25687982218246ff83994a23a111c7` |
| `rate_lag3/rate.md` | 9466 | `54fb8a452c2b6149fac8006a045c3c6331b34a197934059feba55046ba2ee2a8` |
| `segments/segments.json` | 17581 | `11ead7b13a04ccada48adba69368654c46f715944d9309d188900bf0cd299659` |
| `segments/segments.md` | 8537 | `eaf2545135dfd77f4e30d5e4eff5cff2c5652c9cf81e5555e393856d5dd025a2` |
| `yaw/yaw.json` | 30725 | `52762e5b4faef63e04e5ec01a699b9e318e2dc3858aedbd89cff91a1c7cbb569` |
| `yaw/yaw.md` | 9904 | `13c644144e3978c05484a3d7f5fafa6e12428d88d06606aea957f50165551552` |
| `yaw_ge3m/yaw.json` | 9093 | `a17d65b92b87ffaf19fd25e1e017689c0099e75101a16a1d4eb255649c75ac3e` |
| `yaw_ge3m/yaw.md` | 4283 | `200e08a7d3b6bfabe847a4528d424fae5694ce8eac84e91eebca90bdea551441` |

### 3.2 引擎 A(`core.tuning`,`python main.py --cli tune …`)文字母帶:`tests/golden/engine_a/`(進版控)

| 母帶 | 指令(從專案根) | report 位元組 | report sha256 | .param 位元組 |
|---|---|---:|---|---:|
| 124_seg1 | `python main.py --cli tune output/00000124.BIN --segment 1 --report <R> --param <P>` | 5478 | `637d75360ef3cf7be163118eb4bb7e01ebed91319dbd8038a5e5fb4cf12e2eda` | 317 |
| 124_seg2 | `python main.py --cli tune output/00000124.BIN --segment 2 --report <R> --param <P>` | 5154 | `56951b3b96d44f8636a2e8deff2656d60ed5e5409e7056040c41739c0ed3a483` | 317 |
| 124_default | `python main.py --cli tune output/00000124.BIN --report <R> --param <P>` | 5154 | `2623de73d65b966958d9ec0cd0720eab225f177e4cbc0a504599bfb16b587241` | 317 |
| 124_t335_619 | `python main.py --cli tune output/00000124.BIN --t0 335 --t1 619 --report <R> --param <P>` | 5478 | `91d6594cfb441fac2224fb4420a1b3db0e1be40787dd24e14ae0b8aafd326034` | 317 |
| hero_default | `python main.py --cli tune "var/pid_advisor/flights/20261026_hero_01/raw/2026-10-26 15-32-54.bin" --report <R> --param <P>` | 5268 | `aafc8baa22335832b02a81b165bcf471efb8bc005dec51567a3fda071a6deb12` | 193 |

### 3.3 Copter 母帶:`var/pid_advisor/golden_pre/<log>/`(git 忽略;清單 `tests/golden/copter_pre/MANIFEST.json` 進版控)

用整合之前的舊 `DataFlashLog` 對真實 Copter log 跑 `inventory / segments / rate / rate --max-lag 3.0 / balance / yaw / 區間版 rate、balance、yaw / compare`,每個 log 22 個檔。區間(絕對 log 秒)寫在 `tests/tools/corpus.json`;`output/00000124.BIN` 的母帶另有進版控的副本 `tests/golden/copter124_f1/`(舊讀取器的輸出);Stage 8 另存人工審閱過的現行輸出 `tests/golden/copter124_reviewed/`(同一個明確區間的 5 個產品,sha256 與 `EXPECTED_DIFFS.json` 的釘住值互相鎖住)。

| case | log | 區間 s | 檔案數 | 母帶總位元組 | 產生秒數 |
|---|---|---|---:|---:|---:|
| copter117 | output/00000117.BIN | 60~400 | 22 | 303150 | 26.3 |
| copter118 | output/00000118.BIN | 60~300 | 22 | 158540 | 19.5 |
| copter119 | output/00000119.BIN | 60~300 | 22 | 173694 | 27.1 |
| copter120 | output/00000120.BIN | 20~60 | 22 | 238156 | 3.3 |
| copter121 | output/00000121.BIN | 243.9~633.1 | 22 | 488177 | 160.0 |
| copter122 | output/00000122.BIN | 60~500 | 22 | 200990 | 34.8 |
| copter123 | output/00000123.BIN | 60~300 | 22 | 312636 | 17.9 |
| copter124 | output/00000124.BIN | 340~600 | 22 | 269109 | 63.6 |

已宣告的差異(`tests/golden/EXPECTED_DIFFS.json`,Stage 2b 起啟用):**E-TRUNC-N**(census `n` = 可讀筆數:8 個 SD 卡 Copter log 的某個訊息 n 少 1,並新增 `raw_count` / `truncated_tail`)與 **E-SCALE-124**(log 124 `segments.json` 一個葉節點 1.1300000000000001 → 1.13)。其餘任何差異都是缺陷。
Stage 4 起另有 Copter 的機型感知改寫(`superseded` 的 S4-COPTER-VEHICLE:inventory / segments / yaw 等整檔釘住 sha256)、E-ARM-FIRST(Hero segments 多一列 armed);Stage 7 起 rate / balance / compare 的 Copter 輸出又被機型感知改寫(S7-COPTER-RATE-BALANCE,從 S4 的釘住移過去)、E-GEOM-SRC(syn_yaw 的 balance `geometry_source` → null),Hero 的 rate / rate_lag3 / balance 只多頂層 `vehicle` 鍵;Stage 8 起 yaw / compare 的 Copter 輸出再次被改寫(S8-COPTER-YAW-COMPARE,從 S4 / S7 的釘住移過去),Hero 的 yaw、yaw_ge3m、compare_self 與兩個 params 也只多頂層 `vehicle` 鍵(PID 規劃 S0(2026-11-13)起再有 E-FW-463:Hero 的韌體 4.6.3 模式表與欄位單位逐項查證後,模式名稱不再加『未驗證』、單位註記換成 4.6.3 的說明;Hero 現在是 8/20 個檔位元相同:8 個 Markdown;其餘 12 個檔是宣告的差異)。細節與審閱依據見 `tests/golden/README.md`。
合成 / 竄改 log 的母帶(12 個 case × 七個子命令,1.3 MB,進版控)在 `tests/golden/synthetic/`:.BIN 由 `tests/pid_dfsynth.py` 確定性產生(不存檔,sha256 在該目錄的 `MANIFEST.json`)。

## 4. 驗證指令(從專案根;`PYTHONDONTWRITEBYTECODE=1`)

```powershell
python -X utf8 tests/real_logs.py --full          # 大小 + sha256 與釘選相符
python -X utf8 tests/pid_golden.py masters       # 母帶檔本身沒被改動(不需要 log)
python -X utf8 tests/pid_golden.py check         # Hero 9/20 逐位元相同 + 12 檔已宣告差異 + 引擎 A 文字母帶 5/5 + 各 Copter case(manifest:只有已宣告的差異)
python -X utf8 tests/pid_golden.py check --all   # 再加 117~119、122~124(約 4 分鐘);121 要 --case copter121
python -X utf8 tests/tools/old_folder_audit.py --tag stage0   # 舊資料夾唯讀稽核
```

基準備份驗證:`SHA256_MANIFEST.txt` 區段 [1] 對備份資料夾與專案各 203/203 相同;區段 [2][3] 對專案相同(Stage 0 完成當下)。
