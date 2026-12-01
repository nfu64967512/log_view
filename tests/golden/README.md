# 黃金母帶(tests/golden)

PID 整合(一個讀取器、一個機型模型、一個分頁)的**行為不變**基準。母帶 = 整合之前(Stage 0)用舊的程式碼(舊 PID 讀取器)對真實 log 與合成 log 跑出的輸出;之後每個階段重跑同樣的指令,輸出必須位元相同,或落在被**明確宣告**的差異內。母帶只證明重構安全,不證明分析正確。

| 位置 | 內容 | 進版控 |
|---|---|---|
| `hero/v1/` | Hero(QuadPlane)10 個產品 × (json + md) = 20 個檔,加 `hero.param`、`hero_bin.sha256`、`MANIFEST.json`(檔案 sha256 與指令) | 是 |
| `engine_a/` | 引擎 A(`core.tuning`,`main.py --cli tune`)文字母帶:Hero 預設範圍、log 124 的 segment 1、segment 2、預設範圍、`--t0 335 --t1 619`;每個 `.report.txt` + `.param`,`MANIFEST.json` 記完整指令與 sha256 | 是 |
| `copter_pre/MANIFEST.json` | Copter 母帶(117~124)的 sha256 清單、區間、產生環境 | 是 |
| `copter124_f1/` | log 124(區間 340~600 s)**舊讀取器**母帶的進版控副本(與 `var/` 那份位元相同;機型感知之前的輸出,不再是現行行為的基準) | 是 |
| `copter124_reviewed/` | log 124 同一個明確區間 [340,600] 的 5 個產品(inventory、segments、rate_window、balance_window、yaw_window,json + md = 10 個檔)的**現行、人工審閱過**的輸出,進版控的可讀副本(好 diff)。每個檔的 sha256 恰等於 `EXPECTED_DIFFS.json` 的釘住值(`test_pid_copter_real.py::test_reviewed_masters_of_124_are_exactly_the_pinned_outputs`,不需要真實 log),有真實 log 時另由 `test_reviewed_masters_are_reproduced_from_the_real_log` 重跑逐位元比對。釘住與副本不能各改各的 | 是 |
| `synthetic/` | 12 個合成 / 竄改 log(`syn_flight`、`syn_vibe2`(2 個 VIBE instance)、`syn_yaw`、`syn_trunc_tail`、`syn_trunc_mid`、`syn_garbage_tail`、`syn_dup_last`、`syn_fmt_len_bad`、`syn_fmt_char_x`、`syn_t_nonmono`、`syn_no_fmtu`、`syn_tzero`)× 七個子命令的輸出(共 1.3 MB),加 `MANIFEST.json`(每份 .BIN 的大小與 sha256、每個步驟的 rc / 錯誤 / stderr / stdout 雜湊、輸出檔 sha256)。**.BIN 不存**:`tests/pid_dfsynth.py` 是確定性的(同樣參數 → 同樣位元組,sha256 在清單裡),`tests/pid_logmutate.py` 從 `syn_flight` 衍生竄改版。母帶是 Stage 2b 換轉接器**之前**用凍結的舊讀取器(`tests/legacy/pid_dflog_v0.py`)錄的,並已驗證與整合前真正的 `pid_advisor/dflog.py` 輸出位元相同 | 是 |
| `var/pid_advisor/golden_pre/<log>/` | Copter 母帶本體(每個 log 22 個檔,合計約 2 MB) | **否**(`var/` 被忽略;從備份還原,不要重錄) |
| `EXPECTED_DIFFS.json` | 宣告的差異。`active_ids` = E-TRUNC-N、E-SCALE-124(Stage 2b)、E-ARM-FIRST(Stage 4f)、E-GEOM-SRC(Stage 7)、E-FW-463(PID 規劃 S0):manifest 模式要求差異集合恰等於這些條目(沒有條目的 case 等於 exact)。另有 `superseded`(Stage 4 的 S4-COPTER-VEHICLE、Stage 7 的 S7-COPTER-RATE-BALANCE、Stage 8 的 S8-COPTER-YAW-COMPARE):整個檔案被機型感知刻意改寫的 Copter 產品,逐檔釘住新輸出的 sha256(見下) | 是 |
| `additive_keys.json` | `EXPECTED_ADDED_KEYS`:允許新增的 JSON 路徑。Stage 4 起是 `segments/segments.json::$.vehicle` 與 `inventory/inventory.json::$.files[*].vehicle`(`VehicleProfile.to_dict()`;inventory 一次可盤點多個檔,所以在每個 .bin 項目裡);Stage 7 起再加 `rate/rate.json`、`rate_lag3/rate.json`、`balance/balance.json` 的 `$.vehicle`(Hero 的 rate / balance 除此之外位元不變);Stage 8 起再加 `yaw/yaw.json`、`yaw_ge3m/yaw.json`、`compare_self/compare.json`、`params_874611a/params.json`、`params_vs_vendor/params.json` 的 `$.vehicle`(Hero 因此是 9/20 個檔位元相同:9 個 Markdown——除了 E-ARM-FIRST 的 `segments.md`;其餘 11 個檔是 10 個 JSON(各只多頂層 `vehicle` 鍵,`segments.json` 另有 E-ARM-FIRST 的 armed 列)加 `segments.md`) | 是 |
| `expected_reader_diffs.json` | 共用讀取器相對舊讀取器的**讀取層**已宣告差異(兩條規則:縮放欄位除法、census 截斷),給 `tests/tools/reader_parity.py` 的 `compare_readers` 用 | 是 |
| `.gitattributes` | `* -text`:母帶是位元組層級比對,不能讓 git 轉換換行(母帶是 Windows 的 CRLF) | 是 |

## 比對模式(`tests/pid_golden.py`)
- `exact`:Markdown 位元相同;JSON 逐葉相等(浮點必須完全相等、NaN 視為相等,鍵順序與型別也算)。要證明『完全沒有差異』(例如 Hero 的三種讀取器模式)明確用這個。
- `ulp4`:Markdown 位元相同;JSON 只允許浮點葉節點差 ≤ 4 ulp。
- `manifest`(預設,Stage 2 起):差異集合必須**恰等於** `EXPECTED_DIFFS.json` 裡 `active_ids` 啟用的條目——多一條或少一條都失敗。沒有條目的 case 就等於 exact。
  `superseded` 的檔案(只有 `manifest`):新輸出的 sha256 必須恰等於釘住的值(多動一個位元就失敗),而且必須真的和母帶不同(宣告了卻沒改也失敗);該檔原本的逐項宣告(E-TRUNC-N / E-SCALE-124)已併入釘住的新輸出。
- 陣列長度不同時,差異引擎先把元素對齊(`SequenceMatcher`)再比:中間或最前面插入一列只算一條『新增』(索引比對會讓其後每一列都「改了」:E-ARM-FIRST 在 Hero 的 segments 最前面插一列,索引比對會產生 433 條假差異)。
  `where` 的索引:remove 用舊陣列、add 與對齊後改動的元素用新陣列;長度相同的陣列仍照索引逐葉比,所以 E-TRUNC-N / E-SCALE-124 的路徑不變。
- 永遠忽略 JSON 的 `renames_table` 鍵(`params.json` 裡舊資料夾的絕對路徑)。`compare_self` 以 `--max-lag 3.0` 的 `rate_lag3/rate.json` 自比。
- 黃金指令用**相對輸入路徑**與**絕對 `--out`**;工具在行程內呼叫 `pid_advisor.__main__.main`,先 chdir 到專案根、跑完還原。
  Stage 5 起有第二個入口 `--entry api`:不經命令列,直接呼叫 `pid_advisor.api.check_output_dir` → `run_*` → `write_files`(命令列做的事)。兩個入口的輸出都必須對上同一份母帶;
  共用索引的讀取器模式(`--reader index|gui`)改接 `pid_advisor.api.DataFlashLog`(命令列與 API 開檔的唯一處,`api.open_log`)與 `pid_advisor.inventory.DataFlashLog`。

## 規則
1. **不為了讓測試通過而重錄母帶。** `pid_golden.py record` 遇到既有母帶一律拒絕;要改變行為,先在 `EXPECTED_DIFFS.json` 寫條目(id、階段、理由、逐項 old/new)並把 id 加進 `active_ids`,再實作。
2. 宣告差異的條目欄位:`case`(`tests/tools/corpus.json` 的名稱)、`file`、`kind`(json|md)、`op`(change|add|remove|reorder)、`where`(JSON 路徑或 Markdown 行號,1 起算;md 的 old/new 是位元組層級的整行,行尾含 `\r`)、`old`、`new`。
3. 目前啟用的逐項條目(Stage 2b 起的兩條;由調查階段的新 adapter 原型輸出與這份母帶逐項導出,`raw_count` / `truncated_tail` 與合成 log 的條目由 Stage 2b 補):
   - **E-TRUNC-N**:inventory 的 census `n` = 實際可讀筆數,8 個 SD 卡 Copter log(117~124)各有一個訊息的 `n` 少 1,並新增 `raw_count`(= 舊 n,含不完整的最後一筆)與 `truncated_tail: true`(每個 log:`inventory.json` 三個葉節點 + `inventory.md` 一列,共 32 條;另有 `syn_trunc_tail`、`syn_trunc_mid` 各 4 條,共 40 條)。
   - **E-SCALE-124**:log 124 的 `segments.json` `$.segments[28].detail.max_ratio` 1.1300000000000001 → 1.13(共用讀取器採 pymavlink 一致的除法算術),及 `segments.md` 第 37 列。
   - **E-ARM-FIRST**(Stage 4f):Hero 的 ARM 事件是 `[(182.01, 上鎖), (263.37, 解鎖), (324.93, 上鎖)]`——第一筆就是上鎖(解鎖發生在 log 開始之前;`STAT.Armed` 也顯示 62.3~181.9 s 是解鎖狀態),舊的 `segments` 只取『值為 1 的區間』所以漏掉這一段(已知缺陷 KD-1;引擎 A 的 `arm_segments` 對第一筆是上鎖本來就補 `open_start`)。
     修法:第一筆事件是上鎖,就補一段 `[log 起點, 該筆]`。Hero 的 `segments.json` 在 `$.segments[0]` 多一個 armed 元素(62.18~182.01 s)、`segments.md` 多一行;其餘檔案位元不變(armed 只餵 armed 那一列)。
     (計畫原文提到另錄 `hero/v2/` 母帶;我們改用逐項宣告,`hero/v1` 保持不動——宣告 + v1 就等於新輸出,少一份要維護的拷貝。)
   - **S4-COPTER-VEHICLE**(`superseded`,Stage 4):舊程式把 Copter 當 Plane 分析——模式名套 Plane 表(`MANUAL?` / `FBWA?`)、地面時段被當成 VTOL 視窗(121 的視窗一路到 3585 s)、`QTUN` / `PIQx` 的需求表。
     機型感知之後 inventory(分析需求表與 `vehicle` 鍵)、segments(Copter 模式表、EV 28→17/18 空中判斷、`PIDx`)與依賴它們的 rate / balance / yaw / compare 輸出全部合理地不同,逐項宣告不可行(124 有上千條),所以逐檔釘住新輸出的 sha256。
     人工審閱的依據(`EXPECTED_DIFFS.json` 的 `reviewed`)是獨立的實測數字,由 `tests/test_pid_windows.py` 對真實 log 逐項斷言:124 模式只有 STABILIZE / LOITER、armed 343.4~627.3 與 881.3~1270.3、flying 348.8~624.6 與 887.2~1270.3、steady_hover 6 段;六個地面 log 零視窗並說明;121 的視窗止於解鎖結束。
     Stage 7 起 rate / balance / compare、Stage 8 起 yaw / compare 的釘住分別移到 S7 / S8(要再改時更新釘住的值,同一個 id 或新 id 都行,但要寫明理由)。
   - **E-GEOM-SRC**(Stage 7):`balance.json` 的 `geometry_source`——舊程式不論 log 有沒有框架資訊一律寫 Quad X 的出處(`AP_MotorsMatrix.cpp:592-602`);Stage 7 起跟著實際用到的幾何走,Quad X 仍是那個字串(Hero 與所有 `Q_FRAME_CLASS/TYPE = 1/1` 的合成 log 位元不變),hexa 等其他已查證框架寫各自的出處,log 沒有框架參數就不聲稱 → `null`。受影響的黃金只有 `syn_yaw` 一條(它的合成 QuadPlane 沒有 PARM、RCOU 只有格式定義,balance 在那裡就回傳了錯誤結果)。
   - **S7-COPTER-RATE-BALANCE**(`superseded`,Stage 7):rate / rate_lag3 / rate_window / balance / balance_window / compare_self / compare_self_rate 的 Copter 輸出又被機型感知改寫——視窗＝解鎖 ∩ 空中 ∩ 非特殊模式(標籤是模式名、不再有『（VTOL 段）』,不用 RATE 連續性)、`window_source` / `window_note`、PID 活動讀 PIDR/PIDP/PIDY(舊程式讀 PIQx,所以 I 平均全是 —)、油門條件鍵 `ctun_*`、balance 列出 hexa 的全部 6 顆馬達並依力臂符號分群(舊程式只看 Motor1–4 且把 hexa 當『不是 Quad／X』)、`geometry` / `pwm_range` 區塊。這些檔從 S4 的釘住移到 S7(S4 只剩 inventory / segments / yaw 與沒變的檔);人工審閱的依據(`reviewed`)是獨立重算的真實數字,由 `tests/test_pid_vehicle_matrix.py`、`tests/test_pid_frames.py` 對真實 log 逐項斷言。yaw 的 Copter 輸出在 Stage 8 又被改寫,釘住移到 S8。
   - **S8-COPTER-YAW-COMPARE**(`superseded`,Stage 8):yaw / yaw_window / compare_self / compare_self_rate 的 Copter 輸出又被機型感知改寫——yaw 的參數名走 `profile.p`(ATC_RAT_YAW_P 0.24 / ATC_ANG_YAW_P 4.5;舊程式讀 Q_A_ 讀不到,params_used 全是 None、串級模型不跑)、懸停配平讀 CTUN、預設視窗與 rate 同一套(解鎖 ∩ 空中 ∩ 非特殊模式,標籤是模式名、附 `window_source`)、**桿脈衝只認空中**(空中區間再用 CTUN 油門修掉落地尾段;被排除的候選列在 `stick_pulses.excluded`)、指定區間有超過 3 s 不在空中就加 `window_note`、整份結果標初步(`preliminary`)、沒有單一頻率的擺動時串級比對標不適用;compare 多頂層 `vehicle`(`{before, after, same_kind}`)與多旋翼的機型行。
     這些檔從 S4(yaw)與 S7(compare)的釘住移過來(S4 只剩 inventory / segments、S7 只剩 rate / balance;每個檔只被一個 id 釘住)。人工審閱的依據(`reviewed`)是獨立重算的真實數字(只用 `LogIndex` + numpy / scipy,不經 `pid_advisor`),由 `tests/test_pid_copter_real.py` 對真實 log 逐項斷言:124 懸停 [420,600] yaw 誤差 std 0.47°(單頻比例 27%、無 ω_r)、124 飛行 2 恰好 2 個空中脈衝(1060.9 / 1067.4 s,ω_r 2.15 / 2.21 1/s)與 5 個被排除的地面候選、121 零個有效脈衝與 3 個被排除的候選、六個從未解鎖的地面 log 零視窗零脈衝。
   - **E-FW-463**(PID 規劃 S0,2026-11-13):Hero 是 ArduPlane 4.6.3(`3fc7011a`)。模式表與幾個欄位的單位用本機 4.6.3 原始碼逐項查證後(`pid_advisor/firmware.py` 的 `PARTIAL_CHECKS`;整個版本仍是未查證),inventory / segments 的模式名稱不再加『(編號依 874611a,未驗證)』、segments 的 `names_source` 改寫 4.6.3 的出處,inventory 的 `field_unit_notes` 與 rate / rate_lag3 的 roll `output.note` 換成 4.6.3 的說明(`RATE.ADes`/`A` 在 4.6.3 是 cm/s²)。Hero 29 條、syn_yaw 13 條(這份合成 log 也標成 4.6.3),數值、視窗、旗標都不變;Hero 位元相同的檔從 9 個變 8 個(多了 inventory.md)。
   - **數值雜訊**(2026-11-30):同一份程式碼在這台機器上,`metrics.estimate_lag` 的 `corr_at_lag` 和母帶差 1~4 ulp(原因未查明;系統、BIOS、numpy 都沒變)。manifest 模式把**沒宣告的** JSON 浮點差 <= 4 ulp 當數值雜訊(`check_case` / `check_synthetic` 另報 `ulp_noise`,不算進 `n_diffs`)。母帶要在 `OPENBLAS_CORETYPE=Haswell` 下才重現(閘門會設;直接跑 pytest 要自己設):OpenBLAS 自動選的 AVX-512 核心讓 yaw 的結果差上千 ulp。copter120 的 `rate_window/rate.json` 因此重釘(S7-COPTER-RATE-BALANCE 的 reviewed 記了證明:三個值換回母帶值後 sha256 恰等於舊釘選);117~124 的慢測試沒有重跑。
   其餘任何差異都是缺陷。合成 log 的 E-TRUNC-N 條目由 `LogIndex.schema()`(`raw_count != count`)加舊母帶導出,`test_pid_reader_parity.py` 逐項核對。
4. Hero 與 Copter 的 `file` 欄位內嵌相對路徑(`var\pid_advisor\flights\…`、`output\0000012x.BIN`),所以一定要從專案根、用相對輸入路徑重跑。
5. 母帶檔本身由 `python tests/pid_golden.py masters`(與 `test_pid_golden.py::test_master_files_are_intact`)以 sha256 守住。

## 指令(專案根;`PYTHONDONTWRITEBYTECODE=1`)
```powershell
python -X utf8 tests/pid_golden.py check                 # Hero(manifest:9/20 位元相同 + 宣告差異)+ 引擎 A 5 組 + copter120(manifest:整檔釘住 sha256)
python -X utf8 tests/pid_golden.py check --case hero --reader gui   # Hero 在 GUI 載入的索引上跑(path / index / gui 三種讀取器模式的輸出都必須相同:9/20 位元相同 + 宣告的差異)
python -X utf8 tests/pid_golden.py check --case hero --entry api   # Hero 十個產品改走 pid_advisor.api(不經命令列):結果必須和命令列入口相同
python -X utf8 tests/tools/reader_parity.py check-synthetic   # 12 個合成 / 竄改 log 對母帶(manifest 模式)
python -X utf8 tests/tools/reader_parity.py fieldwise "<某.bin>"   # 舊讀取器 vs 新轉接器逐欄位比對
python -X utf8 tests/pid_golden.py check --all           # 再加 117~119、122~124
python -X utf8 tests/pid_golden.py check --case copter121   # 1 GB,約 3 分鐘
python -X utf8 tests/pid_golden.py masters
$env:PID_GOLDEN_SLOW='1'; python -X utf8 -m pytest tests/test_pid_golden.py -p no:cacheprovider -q   # 慢的 Copter 重跑(='all' 含 121)
```
資料、備份與 sha256 見 `docs/DATA_MANIFEST.md`。
