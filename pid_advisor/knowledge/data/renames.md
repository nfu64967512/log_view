# 舊版（4.6.3、4.7.1）→ 874611a：QuadPlane 參數改名與單位換算對照

> **移植說明（2026-10-28）**：本檔寫於 vtol-hil-studio，隨 PID 顧問模組移植到 vio_ate_studio。內文中指向 `vtol_hil.*` 工具、`CLAUDE#n`、HANDOFF／aeroplan 檔案、SITL／HIL 的敘述是**來源專案的脈絡（provenance）**，在本專案不存在或不適用；對照見 [`PORTING.md`](../../PORTING.md)。

產出日期 2026-10-26。只做唯讀研究：沒開序列埠、沒起 SITL，也沒有在 874611a 樹裡執行任何指令（只用 Read／Grep，另外直接讀 `.git/HEAD`）。
逐條資料在同目錄的 `renames.json`，共 60 條，每條都附「檔名:行號」。

標記說明：
- **〔原始碼〕**：程式碼明確寫的。
- **〔工程分析〕**：本專案從程式碼推導出來的，ArduPilot 沒有明講。
- **〔待驗證〕**：沒有核對過。

## 0. 來源與版本

| 版本 | 來源 | commit | 日期 |
|---|---|---|---|
| ArduPlane 4.6.3 | GitHub tag `Plane-4.6.3`（tag 名稱不是 `ArduPlane-4.6.3`） | 3fc7011a | 2025-11-03 |
| ArduPlane 4.7.1 | tag `Plane-4.7.1` | dbe79216（與 Pioneer 出廠回報的 git 一致） | 2026-08-31 |
| 4.8.0-dev 874611a | 唯讀樹 `~/ardupilot-airframe`，`.git/HEAD` → `airframe_base` = 874611aa | 基底 85d417ee | 2026-04-06 |

- 下載的 4.6.3／4.7.1 原始檔沒有進 repo（產生當天的暫存目錄已不保留）；sha256 前 16 碼見同目錄 `raw_sha256.txt`。
- 下載的檔：AC_PosControl、AC_AttitudeControl(_Multi)、AC_Loiter、AC_WPNav、AP_MotorsMulticopter、AC_PID 系列、AP_InertialSensor、HarmonicNotchFilter、quadplane、Parameters、AP_Param。
- 874611a 樹裡這 10 個關鍵檔，和上游 85d417ee 逐位元相同（另外下載 85d417ee 原檔 diff，0 行差異）。所以 AeroPlan 的機體 preset 補丁沒有動到它們。
- ⚠ **時間順序**：874611a 的上游基底是 2026-04 的 master，4.7.1 是 2026-08 的穩定版。所以 4.7.1 的程式碼比 874611a **新**。Pioneer 板從 4.7.1 刷成 874611a，在程式碼上是退回到較舊的開發版。

## 1. 結論

1. **4.6.3 → 4.7.x／874611a 有一大批參數改名**，單位多半從 cm 改成 m、從 cdeg 改成 deg。涵蓋：
   - `Q_P_*` 的速度、加速度兩組
   - `Q_ANGLE_MAX`、`Q_A_SLEW_YAW`、`Q_A_ACCEL_*`
   - `Q_LOIT_SPEED`、`ACC_MAX`、`BRK_*`
   - `Q_WP_SPEED`、`RADIUS`、`ACCEL*`

   4.7.1 和 874611a 的轉換表完全相同（PosControl 寫 "Nov-2025 for 4.7"，Att／Loiter 寫 "Jan-2026"，WPNav 寫 "Feb-2026"）。所以「4.6.3 → 4.7.1」和「4.6.3 → 874611a」的換算是同一套。
2. **4.7.1 → 874611a 幾乎沒有參數差異。** 唯一的名稱差異：
   - 4.7.1：`Q_P_NE_JERK`／`Q_P_D_JERK`
   - 874611a：`Q_P_JERK_NE`／`Q_P_JERK_D`

   這兩組儲存索引相同（idx 10／11），刷機時 EEPROM 裡的值會保留。但 4.7.1 的 .param 檔照名稱寫進 874611a 會被拒收。
3. **〔原始碼〕韌體只在開機時，從 EEPROM 的舊 key 自動轉一次。**
   - 用名稱寫入完全不轉：GCS 載入 .param、`PARAM_SET`、SITL `--defaults`、內嵌 defaults.parm 都算。
   - 874611a 收到舊名的 `PARAM_SET` 會回 `MAV_PARAM_ERROR_DOES_NOT_EXIST`（GCS_Param.cpp:279-282）。
   - defaults 檔裡的舊名會被靜默略過。
4. **Q_P_ACCZ_* → Q_P_D_ACC_*：P／I／D 是 ×0.1，IMAX 是 ×0.001。** 已由原始碼證實，專案板上參數層註解的 ×0.1 是對的（推導見 §2）。
   - 另外有 4 個子參數，韌體的轉換表只改名、不乘倍率（×1）。但照物理意義應該換算：FF、D_FF 要 ×0.1；PDMX、SMAX 要 ×0.001。
   - 這 4 個子參數的預設值和兩機廠商檔都是 0，所以目前沒有影響。

## 2. 為什麼 ACCZ → D_ACC 是 ×0.1（P／I／D）、×0.001（IMAX）

4.6.3（`AC_PosControl.cpp:1043-1044`）：PID 的輸入是 cm/s²，輸出要乘 0.001 才是油門。
```
thr_out = _pid_accel_z.update_all(_accel_target.z, z_accel_meas, ...) * 0.001f;
thr_out += _pid_accel_z.get_ff() * 0.001f;
```
874611a（`AC_PosControl.cpp:1129-1138`）：輸入改成 m/s²，NED 方向。輸出直接就是正規化油門，不再乘 0.001。
```
thrust_d_norm = _pid_accel_d_m.update_all(_accel_target_ned_mss.z, estimated_accel_d_mss, ...);
thrust_d_norm += _pid_accel_d_m.get_ff();
... set_throttle_out(-thrust_d_norm, ...)
```

〔工程分析〕推導如下：
- 油門 = 0.001·K_old·e[cm/s²] = 0.001·K_old·(100·e[m/s²]) = 0.1·K_old·e[m/s²]，所以 **K_new = 0.1·K_old**。
- I 項同理：積分器每步加 e·Ki·dt（AC_PID.cpp:345），所以也是 ×0.1。
- D 項同理：誤差的導數也是 cm → m，所以也是 ×0.1。
- **IMAX** 限制的是積分器本身的大小。積分器的單位和 PID 輸出一樣，從「油門×1000」變成「油門 0..1」，所以 ×0.001。例如 800 → 0.8。
- 4.6.3 標的 `d%`，意思就是「油門×1000」。874611a 的 IMAX、PDMX 仍標 `d%`，但範圍已經是 0–1，這個單位標籤是沿用舊的。
- NED 改號：目標值和量測值同時反號，輸出端用 `-thrust_d_norm` 再補回來。所以增益的正負號不用改。

〔原始碼〕韌體的轉換表和這個推導一致：
- `conversion_info_01` 收 `Q_P_ACCZ_P/I/D`，以 ×0.1 轉換（:1880-1891）。
- `Q_P_ACCZ_IMAX` 以 ×0.001 轉換（:1913、:1917）。
- 參數說明也寫了 "If upgrading from 4.6 this is _ACCZ_P * 0.1"（:201、:208、:223），IMAX 寫 ×0.001（:215）。

速度與位置迴路的情況：
- 輸入和輸出同時從 cm 改成 m，比值不變。所以 P、I、D、FF 都是 ×1。
- 只有 IMAX 例外，因為它限制的是「加速度」本身，所以 cm/s² → m/s²，×0.01。例如 1000 → 10。

## 3. 對照表（摘要；完整欄位、預設值、行號見 JSON）

| 4.6.3 | 4.7.1 | 874611a | 舊值 → 新值 | 韌體自動轉 |
|---|---|---|---|---|
| Q_P_POSZ_P | Q_P_D_POS_P | 同 4.7.1 | ×1 | 同索引，自動保留 |
| Q_P_POSXY_P | Q_P_NE_POS_P | 同 4.7.1 | ×1 | 同索引，自動保留 |
| Q_P_VELZ_P/I/D/FF/FLTE/FLTD | Q_P_D_VEL_* | 同 4.7.1 | ×1 | 會（轉換表） |
| Q_P_VELZ_IMAX | Q_P_D_VEL_IMAX | 同 4.7.1 | ×0.01（cm/s² → m/s²） | 會 |
| Q_P_VELXY_P/I/D/FF/FLTE/FLTD | Q_P_NE_VEL_* | 同 4.7.1 | ×1 | 會 |
| Q_P_VELXY_IMAX | Q_P_NE_VEL_IMAX | 同 4.7.1 | ×0.01 | 會 |
| **Q_P_ACCZ_P/I/D** | **Q_P_D_ACC_P/I/D** | 同 4.7.1 | **×0.1** | 會 |
| **Q_P_ACCZ_IMAX** | **Q_P_D_ACC_IMAX** | 同 4.7.1 | **×0.001** | 會 |
| Q_P_ACCZ_FLTT/FLTE/FLTD/NTF/NEF | Q_P_D_ACC_* | 同 4.7.1 | ×1 | 會 |
| Q_P_ACCZ_FF、D_FF | Q_P_D_ACC_FF、D_FF | 同 4.7.1 | 物理 ×0.1；**韌體 ×1** | 會，但倍率不對 |
| Q_P_ACCZ_PDMX、SMAX | Q_P_D_ACC_PDMX、SMAX | 同 4.7.1 | 物理 ×0.001；**韌體 ×1** | 會，但倍率不對 |
| Q_P_JERK_XY | **Q_P_NE_JERK** | **Q_P_JERK_NE** | ×1（m/s³） | 同索引，自動保留 |
| Q_P_JERK_Z | **Q_P_D_JERK** | **Q_P_JERK_D** | ×1 | 同索引，自動保留 |
| Q_ANGLE_MAX（QuadPlane 群組） | Q_A_ANGLE_MAX | 同 4.7.1 | ×0.01（cdeg → deg） | 會 |
| Q_A_SLEW_YAW | Q_A_RATE_WPY_MAX | 同 4.7.1 | ×0.01（cdeg/s → deg/s） | 會 |
| Q_A_ACCEL_R/P/Y_MAX | Q_A_ACC_R/P/Y_MAX | 同 4.7.1 | ×0.01（cdeg/s² → deg/s²） | 會 |
| Q_LOIT_SPEED | Q_LOIT_SPEED_MS | 同 4.7.1 | ×0.01 | 會 |
| Q_LOIT_ACC_MAX、BRK_ACCEL、BRK_JERK | Q_LOIT_ACC_MAX_M、BRK_ACC_M、BRK_JRK_M | 同 4.7.1 | ×0.01 | 會 |
| Q_WP_SPEED/RADIUS/SPEED_UP/SPEED_DN | Q_WP_SPD/RADIUS_M/SPD_UP/SPD_DN | 同 4.7.1 | ×0.01 | 會 |
| Q_WP_ACCEL/ACCEL_Z/ACCEL_C | Q_WP_ACC/ACC_Z/ACC_CNR | 同 4.7.1 | ×0.01 | 會 |
| Q_A_RAT_*、Q_A_ANG_*、Q_A_RATE_*_MAX、Q_A_THR_MIX_*、Q_M_*、Q_LOIT_ANG_MAX、Q_LOIT_BRK_DELAY、Q_WP_JERK、INS_GYRO/ACCEL_FILTER、INS_HNTCH_*、INS_HNTC2_* | 同名 | 同名 | ×1 | 不需要 |

## 4. 韌體會自動換算的情況與條件〔原始碼〕

自動換算在 `QuadPlane::setup()` 裡執行（874611a quadplane.cpp:818-838），順序是先 `setup_defaults()`，再依序轉 att → pos → wp_nav → loiter。要同時滿足下面四個條件才會轉：

1. **`Q_ENABLE=1`，而且開機時沒有解鎖**（setup 開頭：`if (!enable || soft_armed) return false`）。
   - Q_ENABLE=0 時不會轉。
   - 之後才打開 Q_ENABLE 並重開機，那時才會轉。
2. **舊名在 EEPROM 有存值**（AP_Param.cpp:1991-1996）。
   - 舊參數如果從來沒存過，也就是一直停在舊預設值，韌體就不轉，直接用新預設。
   - 新舊預設值換算後都相等（除了 §6 列的例外），所以這樣沒有問題。
3. **該組的「旗標參數」還沒有 `configured()`**。`configured()` 的意思是 storage 有存值，或 defaults 檔有寫（AP_Param.cpp:1426-1430）。各組的旗標：
   - PosControl：只看 `Q_P_D_ACC_P`（:1820）。第一次轉完會強制存它，當作「已轉過」的旗標（:1894）。
   - AttitudeControl：看 `Q_A_ANGLE_MAX`（:1161）。
   - Loiter：四個 `_MS`／`_M` 新名任一個（:266）。
   - WPNav：七個新名任一個（:121-125）。
   - ⇒ 如果 SITL 的 `--defaults`，或板子內嵌的 defaults.parm，含有**任何一個新名**旗標參數，**整組轉換都會被跳過**，舊的調校值就靜默丟失。
   - 〔待驗證〕我讀到的 hwdef `CubeOrangePlus-SimOnHardWare`、`CubeBlack` 的 defaults.parm 都沒有 Q_ 參數；但 O1／C8 實際映像內嵌的預設沒有讀板確認。
4. **新名本身在 storage 沒有值**（AP_Param.cpp:2007）。

另外兩點：
- 縮放的換算會先比較「舊的原始值」和「新參數目前的值」，相等就跳過（:2029）。
  - 例：舊的 `Q_A_ACCEL_Y_MAX` 剛好存成 100（cdeg/s²），而 Plane 開機預設表的 `Q_A_ACC_Y_MAX` 也是 100（deg/s²），這一筆就不會被轉成 1。屬於很少見的邊界情況。
- **4.7.1 → 874611a 不需要轉換**：新名、新索引都相同；4.7.1 開機時已經存了 `Q_P_D_ACC_P` 旗標，874611a 會直接跳過轉換。

## 5. 手動抄 .param 會出錯的地方（照抄數字、只改名字的後果）

〔工程分析〕舊值用 Pioneer 4.6.3 廠商檔或 4.6.3 預設：

| 只改名字、數字照抄 | 實際效果 |
|---|---|
| Q_P_D_ACC_P = 0.3（應為 0.03）、I = 1.0（應為 0.1） | 垂直加速度增益變成 **10 倍**，高度／油門容易振盪 |
| Q_P_D_ACC_IMAX = 800（應為 0.8） | 積分不再限幅（範圍是 0–1） |
| Q_P_D_VEL_IMAX、Q_P_NE_VEL_IMAX = 1000（應為 10） | 1000 m/s²，等於不限幅 |
| Q_A_ANGLE_MAX = 1500（應為 15） | PreArm「ANGLE_MAX must be >= 10 and <= 80」，不能解鎖（AC_AttitudeControl.cpp:1523-1524） |
| Q_A_ACC_R/P_MAX = 50000（應為 500） | 50000 deg/s²，角加速度幾乎不受限，姿態響應比原廠激進很多 |
| Q_A_RATE_WPY_MAX = 500（應為 5） | 自動模式的航向斜率變快 100 倍（仍受 Q_A_RATE_Y_MAX 限制） |
| Q_WP_SPD = 500（應為 5）、Q_LOIT_SPEED_MS = 500 | 500 m/s，速度限制形同虛設 |
| Q_WP_RADIUS_M = 200（應為 2） | 200 m 的 VTOL 航點半徑 |

反方向的錯誤（直接載入 4.6.3 舊名）：舊名被拒收或略過，這些參數維持新韌體預設，調校值靜默丟失。以 Pioneer 廠商檔為例：
- Q_ANGLE_MAX 1500 被丟掉，實際跑預設 30°。
- Q_A_SLEW_YAW 500 被丟掉，實際跑 60 deg/s。

## 6. 韌體轉換表本身的瑕疵〔原始碼＋工程分析〕

- **FF、D_FF、PDMX、SMAX 被當成「只改名」搬過去（×1）**（:1834、:1838-1840）。
  - 但 874611a 自己的參數說明寫 `_D_ACC_FF` 要 ×0.1（:230）。
  - D_FF 的物理意義同 FF，也該 ×0.1；PDMX 和 SMAX 是 P+D 輸出的上限和斜率，該 ×0.001。
  - 舊值若不是 0，轉完要手動修正。
  - 兩機廠商檔和預設值都是 0，所以目前沒有影響。
- **參數說明有複製貼上錯誤**：`_D_ACC_PDMX`（:268）和 `_D_ACC_D_FF`（:275）都寫 "this is _ACCZ_P * 0.1"，不能當成換算依據。
- **`Q_P_D_ACC_IMAX`、`Q_P_D_ACC_PDMX` 的 `@Units` 仍標 `d%`**，但範圍已經是 0–1，實際單位是油門比例。

## 7. 預設值有變、名稱沒變（板上沒存過的參數，換韌體後會悄悄改變）

- **`Q_A_INPUT_TC`：Plane 預設從 0.2 改成 0.15**。4.6.3 是 AC_AttitudeControl.cpp:10；4.7.1 和 874611a 都是 :11。
  - Hero 廠商檔沒有這一行，所以 Hero 真機（4.6.3）跑 0.2，874611a 板上跑 0.15。
  - Pioneer 廠商檔有明寫 0.2。
- 其他換算過的預設值，新舊相等：
  - Plane 開機預設表：`Q_A_ACC_R/P/Y_MAX` 400/400/100 ↔ 40000/40000/10000；`Q_LOIT_*` 5／2.5／0.5／2.5 ↔ 500／250／50／250；`Q_WP_SPD` 5、`Q_WP_ACC` 1。
  - 函式庫預設：`Q_P_D_ACC_P/I/IMAX` 0.03/0.1/0.8；`Q_P_*_VEL_IMAX` 10。
- `Q_M_*`、`Q_A_RAT_*`、INS 濾波的預設值在三個版本之間沒有變。

## 8. 新增參數（沒有舊值可轉）

- `Q_LOIT_OPTIONS`：idx 7，預設 1（協調轉彎）。
- `Q_M_IDLE_SEC`：idx 45，預設 0。
- `INS_HNTC3_*`：快閃記憶體 > 1 MB 的板子才編譯；A8 SITL 的參數名清單裡有 `INS_HNTC3_ENABLE`。
- `INS_HNTC4_*`：只有陷波器數量設 > 3 時才編譯，預設不編譯。
- quadplane 新增 `Q_TKOFF_RPM_MIN/MAX`、`Q_THRST_LOSS_OPT`。

以上 4.7.1 也都有。

## 9. 4.7.1 ↔ 874611a 的非參數行為差異（調參時要知道）

- **`AP_MotorsMulticopter` 的 spool-up 流程不同**：
  - 4.7.1 多一個 `_spin_up_complete` 階段，並在 ground idle 設 spoolup block。
  - 4.7.1 的 `quadplane.cpp` 會每圈清掉這個 block。
- **`AC_Loiter` 的煞停計時不同**：
  - 4.7.1：有桿量就重設計時器，而且至少延遲一個迴圈。
  - 874611a：只在放桿時判斷。
- **`quadplane.cpp` 設 TECS 最小油門的條件不同**：4.7.1 只在 `does_auto_throttle()` 時才設。

## 10. 專案層發現（交叉比對時看到，不在本題範圍，但會影響調參）

- SITL 的 base 層 `vtol_hil/sitl/data/wsl_copy/parm/t6/a_sohw_vtol_defaults.parm` 仍用**舊名**，對 874611a 參數名清單比對，**不存在**的有：
  - Q_P 組：`Q_P_ACCZ_P/I`、`Q_P_POSXY_P 1.0`、`Q_P_POSZ_P`、`Q_P_VELXY_P 1.4/I 0.7/D 0.35`、`Q_P_VELZ_P`
  - Q_A／角度：`Q_A_SLEW_YAW 1500`、`Q_ANGLE_MAX 3000`
  - Q_LOIT 組：`Q_LOIT_SPEED/ACC_MAX/BRK_ACCEL/BRK_JERK`
  - Q_WP 組：`Q_WP_SPEED*/ACCEL*/RADIUS`
  - 更舊的名字：`Q_VELZ_MAX`、`Q_ACCEL_Z`、`Q_LAND_SPEED`，這幾個 4.6.3 就已經沒有了。

  874611a 會靜默略過這些名字。
- Pioneer 的 board 層（`board_COM36_1E0033_pioneer.param`）用新名覆蓋了這些值；但 **Hero 的 board 層沒有任何 `Q_P_*`**。
  - 所以 Hero SITL 實際跑韌體預設 `Q_P_NE_VEL_P/I/D` 0.7/0.35/0.17、`Q_P_NE_POS_P` 0.5，不是 base 層原本寫的 1.4/0.7/0.35/1.0。
  - 〔待驗證〕沒有讀回 Hero SITL 的實際值；專案預檢對 base 層舊名的處理方式也沒有確認。

## 11. 與 aeroplan-studio 先前對照的交叉檢查

讀了這些 aeroplan 檔（唯讀）：`report_synth_zh.md`、`map_poscontrol.csv`、`verify_poscontrol.csv`、`map_att_misc/mapping.csv`、`map_wpnav_loiter/*`、`vendor/*.param`。

- **結論一致**：所有 Q_P、Q_A、Q_LOIT、Q_WP 的改名與倍率都相同，包括：
  - ACCZ P/I/D ×0.1、IMAX ×0.001
  - FF 物理 ×0.1、韌體 ×1
  - SMAX 物理 ×0.001、韌體 ×1（aeroplan 記為 UNRESOLVED）
  - `Q_A_INPUT_TC` Hero 0.2 → 0.15

  aeroplan 用的樹是 `~/ardupilot-sohw`（85d417ee），它引的行號和 874611a 相同（本次已確認這些檔逐位元相同）。
- **本次新增、aeroplan 沒有的部分**：
  1. 4.7.1 這一欄，特別是 JERK 的名稱和 874611a 不同。
  2. PDMX（物理 ×0.001）、D_FF（物理 ×0.1）、NTF／NEF（×1）。
  3. 自動轉換的四個條件，特別是「defaults 檔裡有新名旗標參數就整組跳過」與 Q_ENABLE 條件。
  4. 參數說明的複製貼上錯誤、`d%` 單位標籤沿用舊的。
  5. 新增參數：`Q_LOIT_OPTIONS`、`Q_M_IDLE_SEC`、`INS_HNTC3_*`。
- **沒有發現 aeroplan 與原始碼矛盾的地方。**

## 12. 限制

- 沒有讀 ArduPilot 官網文件或 4.7 的 release notes。以上「官方說法」全部取自原始碼內的 `@Description`，官網參數頁也是從這些註解產生的。
- 4.7.1 的 `GCS_Param.cpp`（舊名 PARAM_SET 會不會被拒收）沒有下載核對；只核對了 874611a。
- 板上 O1／C8 映像實際內嵌的 defaults、`HAL_INS_NUM_HARMONIC_NOTCH_FILTERS` 沒有讀板確認（依 CLAUDE#1，要開埠必須當次同意）。
- 只比對了題目列的檔案，以及 AC_PID 系列、INS、HarmonicNotch、AP_Param。其他函式庫的改名不在範圍內，例如 TECS、ARMING、`Q_PILOT_*` 在 4.6.3 之前的 cm → m 改名。
