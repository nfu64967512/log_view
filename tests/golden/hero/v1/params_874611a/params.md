# 參數檔檢查：hero.param

- sha256：`a83fdc08ecabd6f28a69cfc1675252c34e3d7b23239172c1dbfa6e44dbb76639`
- 格式：mp；參數數：1264

## 對照目標韌體 874611a

- 不在目標版本參數名清單的名字：164 個：ARMING_CRSDP_IGN、BRD_ALT_CONFIG、BRD_HEAT_I、BRD_HEAT_IMAX、BRD_HEAT_LOWMGN、BRD_HEAT_P、BRD_HEAT_TARG、BRD_IO_DSHOT、BRD_IO_ENABLE、BRD_PWM_VOLT_SEL、BRD_SBUS_OUT、BRD_SD_SLOWDOWN、BRD_SER1_RTSCTS、BRD_SER2_RTSCTS、BRD_TYPE、CAM_RC_TYPE、CAN_D1_UC_ESC_BM、CAN_D1_UC_ESC_OF、CAN_D1_UC_ESC_RV、CAN_D1_UC_NODE、CAN_D1_UC_NTF_RT、CAN_D1_UC_OPTION、CAN_D1_UC_POOL、CAN_D1_UC_RLY_RT、CAN_D1_UC_SER_EN、CAN_D1_UC_SRV_BM、CAN_D1_UC_SRV_RT、CAN_P1_BITRATE、CAN_P1_FDBITRATE、CAN_P1_OPTIONS、CAN_P2_BITRATE、CAN_P2_FDBITRATE、CAN_P2_OPTIONS、CAN_SLCAN_CPORT、CAN_SLCAN_SDELAY、CAN_SLCAN_SERNUM、CAN_SLCAN_TIMOUT、EK3_MAX_FLOW、FS_SHORT_TIMEOUT、GLIDE_SLOPE_MIN
  - 「不在清單」不等於「不存在」：清單是 SITL 讀回的全表，ENABLE 關閉時隱藏的群組（例如 BATT_MONITOR=0 時的 BATT_*、INS_HNTCH_ENABLE=0 時的子參數）不會出現；也可能是改名表沒收的改名。要以原始碼 var_info 確認，確認前一律未驗證。

| 舊名＝值 | 874611a 名 | 舊版 | 換算 | 舊單位 → 新單位 | 依據 |
|---|---|---|---|---|---|
| `ARMING_CHECK`=0 | `ARMING_SKIPCHK` | 4.6.3 | 不是倍率，是語意反相：CHECK＝0 ⇒ SKIPCHK＝−1（全跳過）；CHECK bit0（ALL）＝0 ⇒ SKIPCHK＝(~CHECK)&0x1FFFFE；bit0＝1 ⇒ SKIPCHK＝0 | bitmask（列出要做的檢查） → bitmask（列出要跳過的檢查） | 原始碼證實：874611a:libraries/AP_Arming/AP_Arming.cpp:160（index 8 was CHECK stored as AP_Int32, became SKIPCHK）；874611a:libraries/AP_Arming/AP_Arming.cpp:195-201（SKIPCHK idx 13）…（共 4 筆，見改名表） |
| `Q_ANGLE_MAX`=3000 | `Q_A_ANGLE_MAX` | 4.6.3 | 0.01 | cdeg → deg | 原始碼證實：4.6.3:ArduPlane/quadplane.cpp:30（ANGLE_MAX idx 10，預設 3000）；874611a:ArduPlane/quadplane.cpp:23（10 was ANGLE_MAX）…（共 6 筆，見改名表） |
| `Q_A_ACCEL_P_MAX`=40000 | `Q_A_ACC_P_MAX` | 4.6.3 | 0.01 | cdeg/s² → deg/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:73；4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.h:23-24…（共 8 筆，見改名表） |
| `Q_A_ACCEL_R_MAX`=40000 | `Q_A_ACC_R_MAX` | 4.6.3 | 0.01 | cdeg/s² → deg/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:63；4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.h:23-24…（共 8 筆，見改名表） |
| `Q_A_ACCEL_Y_MAX`=10000 | `Q_A_ACC_Y_MAX` | 4.6.3 | 0.01 | cdeg/s² → deg/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:46；4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.h:23-24…（共 8 筆，見改名表） |
| `Q_A_SLEW_YAW`=6000 | `Q_A_RATE_WPY_MAX` | 4.6.3 | 0.01 | cdeg/s → deg/s | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.cpp:27-34（SLEW_YAW idx 2，Range 500-18000）；4.6.3:libraries/AC_AttitudeControl/AC_AttitudeControl.h:22（6000）…（共 7 筆，見改名表） |
| `Q_LOIT_ACC_MAX`=250 | `Q_LOIT_ACC_MAX_M` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:46；4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:8-12…（共 8 筆，見改名表） |
| `Q_LOIT_BRK_ACCEL`=50 | `Q_LOIT_BRK_ACC_M` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:55；4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:8-12…（共 8 筆，見改名表） |
| `Q_LOIT_BRK_JERK`=250 | `Q_LOIT_BRK_JRK_M` | 4.6.3 | 0.01 | cm/s³ → m/s³ | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:64；4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:8-12…（共 8 筆，見改名表） |
| `Q_LOIT_SPEED`=500 | `Q_LOIT_SPEED_MS` | 4.6.3 | 0.01 | cm/s → m/s | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:37；4.6.3:libraries/AC_WPNav/AC_Loiter.cpp:8-12…（共 8 筆，見改名表） |
| `Q_P_ACCZ_D`=0 | `Q_P_D_ACC_D` | 4.6.3 | 0.1 | (油門×1000)/(cm/s³) → 油門/(m/s³) | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:18-20（Plane 預設 0.3/1.0/0）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:1043-1044（×0.001）…（共 8 筆，見改名表） |
| `Q_P_ACCZ_D_FF`=0 | `Q_P_D_ACC_D_FF` | 4.6.3 | 物理等效 ×0.1；韌體轉換表 ×1（不一致） | (油門×1000)/(cm/s³) → 油門/(m/s³) | 原始碼證實：874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:1840（×1 搬移）；874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:275（@Description 寫 _ACCZ_P * 0.1，應是 D_FF 的筆誤）…（共 4 筆，見改名表） |
| `Q_P_ACCZ_FF`=0 | `Q_P_D_ACC_FF` | 4.6.3 | 物理等效 ×0.1；韌體轉換表 ×1（不一致） | (油門×1000)/(cm/s²) → 油門/(m/s²) | 原始碼證實：874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:1834（放在 conversion_info，×1 搬移）；874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:230（@Description 寫 If upgrading from 4.6 this is _ACCZ_FF * 0.1）…（共 5 筆，見改名表） |
| `Q_P_ACCZ_FLTD`=0 | `Q_P_D_ACC_FLTD` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:181-202；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:22（FILT 10 Hz→FLTE）…（共 5 筆，見改名表） |
| `Q_P_ACCZ_FLTE`=10 | `Q_P_D_ACC_FLTE` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:181-202；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:22（FILT 10 Hz→FLTE）…（共 5 筆，見改名表） |
| `Q_P_ACCZ_FLTT`=0 | `Q_P_D_ACC_FLTT` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:181-202；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:22（FILT 10 Hz→FLTE）…（共 5 筆，見改名表） |
| `Q_P_ACCZ_I`=1 | `Q_P_D_ACC_I` | 4.6.3 | 0.1 | (油門×1000)/(cm/s²·s) → 油門/(m/s²·s) | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:18-20（Plane 預設 0.3/1.0/0）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:1043-1044（×0.001）…（共 8 筆，見改名表） |
| `Q_P_ACCZ_IMAX`=800 | `Q_P_D_ACC_IMAX` | 4.6.3 | 0.001 | d%（0..1000，油門×1000） → 油門比例 0..1（@Units 仍標 d%，是沿用舊標籤） | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:161-165（@Units d%，Range 0-1000）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:21（預設 800）…（共 7 筆，見改名表） |
| `Q_P_ACCZ_NEF`=0 | `Q_P_D_ACC_NEF` | 4.6.3 | 1.0 | 索引（FILT_ 表） → 索引 | 原始碼證實：874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:1841（INT8，×1）；874611a:libraries/AC_PID/AC_PID.cpp:89,96（預設 0） |
| `Q_P_ACCZ_NTF`=0 | `Q_P_D_ACC_NTF` | 4.6.3 | 1.0 | 索引（FILT_ 表） → 索引 | 原始碼證實：874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:1842（INT8，×1）；874611a:libraries/AC_PID/AC_PID.cpp:89,96（預設 0） |
| `Q_P_ACCZ_P`=0.3 | `Q_P_D_ACC_P` | 4.6.3 | 0.1 | (油門×1000)/(cm/s²) → 油門(0..1)/(m/s²) | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:18-20（Plane 預設 0.3/1.0/0）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:1043-1044（×0.001）…（共 8 筆，見改名表） |
| `Q_P_ACCZ_PDMX`=0 | `Q_P_D_ACC_PDMX` | 4.6.3 | 物理等效 ×0.001；韌體轉換表 ×1（不一致） | d%（油門×1000，Range 0-1000） → 油門比例 0..1（@Units 仍標 d%） | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:212-216；874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:266-271（Range 0.00-1.00）…（共 6 筆，見改名表） |
| `Q_P_ACCZ_SMAX`=0 | `Q_P_D_ACC_SMAX` | 4.6.3 | 物理等效 ×0.001；韌體轉換表 ×1（不一致） | (P+D 輸出，油門×1000)/s → (P+D 輸出，油門 0..1)/s | 原始碼證實：874611a:libraries/AC_AttitudeControl/AC_PosControl.cpp:1838（×1 搬移）；874611a:libraries/AC_PID/AC_PID.cpp:274（slew limiter 量的是 P+D 輸出的變化率）…（共 5 筆，見改名表） |
| `Q_P_JERK_XY`=2 | `Q_P_JERK_NE` | 4.6.3 | 1.0 | m/s³ → m/s³ | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:308-315（_JERK_XY idx 10）；4.7.1:libraries/AC_AttitudeControl/AC_PosControl.cpp:129-136（_NE_JERK idx 10）…（共 7 筆，見改名表） |
| `Q_P_JERK_Z`=5 | `Q_P_JERK_D` | 4.6.3 | 1.0 | m/s³ → m/s³ | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:317-324（idx 11）；4.7.1:libraries/AC_AttitudeControl/AC_PosControl.cpp:138-145（_D_JERK）…（共 3 筆，見改名表） |
| `Q_P_POSXY_P`=0.5 | `Q_P_NE_POS_P` | 4.6.3 | 1.0 | 1/s → 1/s | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:239-244（_POSXY_ idx 5）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:24…（共 4 筆，見改名表） |
| `Q_P_POSZ_P`=1 | `Q_P_D_POS_P` | 4.6.3 | 1.0 | 1/s（cm→cm/s） → 1/s（m→m/s） | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:93-98（AP_SUBGROUPINFO _POSZ_ idx 2）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:13…（共 5 筆，見改名表） |
| `Q_P_VELXY_D`=0.17 | `Q_P_NE_VEL_D` | 4.6.3 | 1.0 | 無因次 → 無因次 | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELXY_FF`=0 | `Q_P_NE_VEL_FF` | 4.6.3 | 1.0 | 1/s → 1/s | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELXY_FLTD`=5 | `Q_P_NE_VEL_FLTD` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELXY_FLTE`=5 | `Q_P_NE_VEL_FLTE` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELXY_I`=0.35 | `Q_P_NE_VEL_I` | 4.6.3 | 1.0 | 1/s² → 1/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELXY_IMAX`=1000 | `Q_P_NE_VEL_IMAX` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:267-272（@Units cm/s/s）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:28…（共 6 筆，見改名表） |
| `Q_P_VELXY_P`=0.7 | `Q_P_NE_VEL_P` | 4.6.3 | 1.0 | 1/s → 1/s | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:246-295（_VELXY_ idx 6，AC_PID_2D）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:25-30…（共 5 筆，見改名表） |
| `Q_P_VELZ_D`=0 | `Q_P_D_VEL_D` | 4.6.3 | 1.0 | 無因次（s·1/s） → 無因次 | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_P_VELZ_FF`=0 | `Q_P_D_VEL_FF` | 4.6.3 | 1.0 | 1/s → 1/s | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_P_VELZ_FLTD`=5 | `Q_P_D_VEL_FLTD` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_P_VELZ_FLTE`=5 | `Q_P_D_VEL_FLTE` | 4.6.3 | 1.0 | Hz → Hz | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_P_VELZ_I`=0 | `Q_P_D_VEL_I` | 4.6.3 | 1.0 | 1/s² → 1/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_P_VELZ_IMAX`=1000 | `Q_P_D_VEL_IMAX` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:113-117；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:15（預設 1000）…（共 6 筆，見改名表） |
| `Q_P_VELZ_P`=5 | `Q_P_D_VEL_P` | 4.6.3 | 1.0 | 1/s（cm/s→cm/s²） → 1/s（m/s→m/s²） | 原始碼證實：4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:100-146（_VELZ_ idx 3，AC_PID_Basic）；4.6.3:libraries/AC_AttitudeControl/AC_PosControl.cpp:342（建構子預設）…（共 6 筆，見改名表） |
| `Q_WP_ACCEL`=100 | `Q_WP_ACC` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:61；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_ACCEL_C`=0 | `Q_WP_ACC_CNR` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:102；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_ACCEL_Z`=100 | `Q_WP_ACC_Z` | 4.6.3 | 0.01 | cm/s² → m/s² | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:70；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_RADIUS`=200 | `Q_WP_RADIUS_M` | 4.6.3 | 0.01 | cm → m | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:34；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_SPEED`=500 | `Q_WP_SPD` | 4.6.3 | 0.01 | cm/s → m/s | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:25；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_SPEED_DN`=150 | `Q_WP_SPD_DN` | 4.6.3 | 0.01 | cm/s → m/s | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:52；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |
| `Q_WP_SPEED_UP`=250 | `Q_WP_SPD_UP` | 4.6.3 | 0.01 | cm/s → m/s | 原始碼證實：4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:43；4.6.3:libraries/AC_WPNav/AC_WPNav.cpp:7-13、AC_WPNav.h:16…（共 6 筆，見改名表） |

**舊名不可只改名照搬數值**：用名稱寫入（GCS 載入 .param、PARAM_SET、SITL --defaults）時韌體完全不換算；只有開機時 EEPROM 裡的舊 key 在條件成立下會自動換算一次（見 `pid_advisor/knowledge/parameter_version_map.md`）。
- 可產生可匯入檔：否

## 調參相關參數（只列出，不代表要改）

### 轉換與輔助（H）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `AIRSPEED_CRUISE` | 18 |  |
| `AIRSPEED_MAX` | 25 |  |
| `AIRSPEED_MIN` | 12 |  |
| `AIRSPEED_STALL` | 0 |  |
| `ARSPD_AUTOCAL` | 0 |  |
| `ARSPD_BUS` | 1 |  |
| `ARSPD_DEVID` | 141313 |  |
| `ARSPD_OFFSET` | 91.85509 |  |
| `ARSPD_OFF_PCNT` | 0 |  |
| `ARSPD_OPTIONS` | 11 |  |
| `ARSPD_PIN` | 14 |  |
| `ARSPD_PRIMARY` | 0 |  |
| `ARSPD_PSI_RANGE` | 1 |  |
| `ARSPD_RATIO` | 2 |  |
| `ARSPD_SKIP_CAL` | 0 |  |
| `ARSPD_TUBE_ORDR` | 2 |  |
| `ARSPD_TYPE` | 1 |  |
| `ARSPD_USE` | 1 |  |
| `ARSPD_WIND_GATE` | 5 |  |
| `ARSPD_WIND_MAX` | 0 |  |
| `ARSPD_WIND_WARN` | 0 |  |
| `Q_ASSIST_ALT` | 0 |  |
| `Q_ASSIST_ANGLE` | 30 |  |
| `Q_ASSIST_DELAY` | 0.5 |  |
| `Q_ASSIST_OPTIONS` | 0 |  |
| `Q_ASSIST_SPEED` | 0 |  |
| `Q_FWD_MANTHR_MAX` | 0 |  |
| `Q_FWD_PIT_LIM` | 3 |  |
| `Q_FWD_THR_GAIN` | 2 |  |
| `Q_FWD_THR_USE` | 0 |  |
| `Q_TRANSITION_MS` | 5000 |  |
| `Q_TRANS_DECEL` | 2 |  |
| `Q_TRANS_FAIL` | 0 |  |
| `Q_TRANS_FAIL_ACT` | 0 |  |
| `Q_VFWD_ALT` | 0 |  |
| `Q_VFWD_GAIN` | 0 |  |

### 濾波（B）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `FFT_ENABLE` | 0 |  |
| `INS_ACCEL_FILTER` | 20 |  |
| `INS_FAST_SAMPLE` | 5 |  |
| `INS_GYRO_FILTER` | 30 |  |
| `INS_HNTC2_ENABLE` | 0 |  |
| `INS_HNTCH_ENABLE` | 0 |  |
| `INS_LOG_BAT_CNT` | 1024 |  |
| `INS_LOG_BAT_LGCT` | 32 |  |
| `INS_LOG_BAT_LGIN` | 20 |  |
| `INS_LOG_BAT_MASK` | 0 |  |
| `INS_LOG_BAT_OPT` | 0 |  |
| `INS_RAW_LOG_OPT` | 0 |  |

### 記錄設定

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `LOG_BITMASK` | 65535 |  |
| `LOG_DISARMED` | 0 |  |
| `SCHED_LOOP_RATE` | 200 |  |

### 固定翼（G）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `PTCH2SRV_RLL` | 1 |  |
| `PTCH2SRV_RMAX_DN` | 0 |  |
| `PTCH2SRV_RMAX_UP` | 0 |  |
| `PTCH2SRV_TCONST` | 0.5 |  |
| `PTCH_RATE_D` | 0 |  |
| `PTCH_RATE_D_FF` | 0 |  |
| `PTCH_RATE_FF` | 0.395 |  |
| `PTCH_RATE_FLTD` | 12 |  |
| `PTCH_RATE_FLTE` | 0 |  |
| `PTCH_RATE_FLTT` | 3 |  |
| `PTCH_RATE_I` | 0.15 |  |
| `PTCH_RATE_IMAX` | 0.6666667 |  |
| `PTCH_RATE_NEF` | 0 |  |
| `PTCH_RATE_NTF` | 0 |  |
| `PTCH_RATE_P` | 0.08 |  |
| `PTCH_RATE_PDMX` | 0 |  |
| `PTCH_RATE_SMAX` | 150 |  |
| `RLL2SRV_RMAX` | 0 |  |
| `RLL2SRV_TCONST` | 0.5 |  |
| `RLL_RATE_D` | 0 |  |
| `RLL_RATE_D_FF` | 0 |  |
| `RLL_RATE_FF` | 0.325 |  |
| `RLL_RATE_FLTD` | 12 |  |
| `RLL_RATE_FLTE` | 0 |  |
| `RLL_RATE_FLTT` | 3 |  |
| `RLL_RATE_I` | 0.15 |  |
| `RLL_RATE_IMAX` | 0.6666667 |  |
| `RLL_RATE_NEF` | 0 |  |
| `RLL_RATE_NTF` | 0 |  |
| `RLL_RATE_P` | 0.1 |  |
| `RLL_RATE_PDMX` | 0 |  |
| `RLL_RATE_SMAX` | 150 |  |
| `TECS_APPR_SMAX` | 0 |  |
| `TECS_CLMB_MAX` | 3 |  |
| `TECS_FLARE_HGT` | 1 |  |
| `TECS_HDEM_TCONST` | 3 |  |
| `TECS_HGT_OMEGA` | 3 |  |
| `TECS_INTEG_GAIN` | 0.3 |  |
| `TECS_LAND_ARSPD` | -1 |  |
| `TECS_LAND_DAMP` | 0.5 |  |
| `TECS_LAND_IGAIN` | 0 |  |
| `TECS_LAND_PDAMP` | 0 |  |
| `TECS_LAND_PMAX` | 10 |  |
| `TECS_LAND_SINK` | 0.25 |  |
| `TECS_LAND_SPDWGT` | -1 |  |
| `TECS_LAND_SRC` | 0 |  |
| `TECS_LAND_TCONST` | 2 |  |
| `TECS_LAND_TDAMP` | 0 |  |
| `TECS_LAND_THR` | -1 |  |
| `TECS_OPTIONS` | 0 |  |
| `TECS_PITCH_MAX` | 15 |  |
| `TECS_PITCH_MIN` | 0 |  |
| `TECS_PTCH_DAMP` | 0.3 |  |
| `TECS_PTCH_FF_K` | 0 |  |
| `TECS_PTCH_FF_V0` | 12 |  |
| `TECS_RLL2THR` | 10 |  |
| `TECS_SINK_MAX` | 5 |  |
| `TECS_SINK_MIN` | 2 |  |
| `TECS_SPDWEIGHT` | 0.8 |  |
| `TECS_SPD_OMEGA` | 2 |  |
| `TECS_SYNAIRSPEED` | 0 |  |
| `TECS_THR_DAMP` | 0.5 |  |
| `TECS_TIME_CONST` | 5 |  |
| `TECS_TKOFF_IGAIN` | 0 |  |
| `TECS_VERT_ACC` | 7 |  |
| `YAW2SRV_DAMP` | 0.1 |  |
| `YAW2SRV_IMAX` | 1500 |  |
| `YAW2SRV_INT` | 0 |  |
| `YAW2SRV_RLL` | 1 |  |
| `YAW2SRV_SLIP` | 0 |  |
| `YAW_RATE_ENABLE` | 0 |  |

### VTOL 姿態與命令整形（D）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_ANGLE_MAX` | 3000 |  |
| `Q_A_ACCEL_P_MAX` | 40000 |  |
| `Q_A_ACCEL_R_MAX` | 40000 |  |
| `Q_A_ACCEL_Y_MAX` | 10000 |  |
| `Q_A_ANGLE_BOOST` | 1 |  |
| `Q_A_ANG_LIM_TC` | 1 |  |
| `Q_A_ANG_PIT_P` | 4.5 |  |
| `Q_A_ANG_RLL_P` | 4.5 |  |
| `Q_A_ANG_YAW_P` | 4.5 |  |
| `Q_A_INPUT_TC` | 0.2 |  |
| `Q_A_RATE_FF_ENAB` | 1 |  |
| `Q_A_RATE_P_MAX` | 75 |  |
| `Q_A_RATE_R_MAX` | 75 |  |
| `Q_A_RATE_Y_MAX` | 75 |  |
| `Q_A_SLEW_YAW` | 6000 |  |
| `Q_A_THR_G_BOOST` | 0 |  |
| `Q_A_THR_MIX_MAN` | 0.1 |  |
| `Q_A_THR_MIX_MAX` | 0.5 |  |
| `Q_A_THR_MIX_MIN` | 0.1 |  |

### VTOL rate（C）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_A_RAT_PIT_D` | 0.0036 |  |
| `Q_A_RAT_PIT_D_FF` | 0 |  |
| `Q_A_RAT_PIT_FF` | 0 |  |
| `Q_A_RAT_PIT_FLTD` | 10 |  |
| `Q_A_RAT_PIT_FLTE` | 0 |  |
| `Q_A_RAT_PIT_FLTT` | 20 |  |
| `Q_A_RAT_PIT_I` | 0.25 |  |
| `Q_A_RAT_PIT_IMAX` | 0.5 |  |
| `Q_A_RAT_PIT_NEF` | 0 |  |
| `Q_A_RAT_PIT_NTF` | 0 |  |
| `Q_A_RAT_PIT_P` | 0.25 |  |
| `Q_A_RAT_PIT_PDMX` | 0 |  |
| `Q_A_RAT_PIT_SMAX` | 50 |  |
| `Q_A_RAT_RLL_D` | 0.0036 |  |
| `Q_A_RAT_RLL_D_FF` | 0 |  |
| `Q_A_RAT_RLL_FF` | 0 |  |
| `Q_A_RAT_RLL_FLTD` | 10 |  |
| `Q_A_RAT_RLL_FLTE` | 0 |  |
| `Q_A_RAT_RLL_FLTT` | 20 |  |
| `Q_A_RAT_RLL_I` | 0.25 |  |
| `Q_A_RAT_RLL_IMAX` | 0.5 |  |
| `Q_A_RAT_RLL_NEF` | 0 |  |
| `Q_A_RAT_RLL_NTF` | 0 |  |
| `Q_A_RAT_RLL_P` | 0.25 |  |
| `Q_A_RAT_RLL_PDMX` | 0 |  |
| `Q_A_RAT_RLL_SMAX` | 50 |  |
| `Q_A_RAT_YAW_D` | 0 |  |
| `Q_A_RAT_YAW_D_FF` | 0 |  |
| `Q_A_RAT_YAW_FF` | 0 |  |
| `Q_A_RAT_YAW_FLTD` | 20 |  |
| `Q_A_RAT_YAW_FLTE` | 2.5 |  |
| `Q_A_RAT_YAW_FLTT` | 20 |  |
| `Q_A_RAT_YAW_I` | 0.018 |  |
| `Q_A_RAT_YAW_IMAX` | 0.5 |  |
| `Q_A_RAT_YAW_NEF` | 0 |  |
| `Q_A_RAT_YAW_NTF` | 0 |  |
| `Q_A_RAT_YAW_P` | 0.18 |  |
| `Q_A_RAT_YAW_PDMX` | 0 |  |
| `Q_A_RAT_YAW_SMAX` | 50 |  |

### 構型（A）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_ENABLE` | 1 |  |
| `Q_FRAME_CLASS` | 1 |  |
| `Q_FRAME_TYPE` | 1 |  |
| `Q_TAILSIT_ENABLE` | 0 |  |
| `Q_TILT_ENABLE` | 0 |  |
| `SERVO_BLH_3DMASK` | 0 |  |
| `SERVO_BLH_AUTO` | 0 |  |
| `SERVO_BLH_DEBUG` | 0 |  |
| `SERVO_BLH_MASK` | 0 |  |
| `SERVO_BLH_OTYPE` | 0 |  |
| `SERVO_BLH_POLES` | 14 |  |
| `SERVO_BLH_PORT` | 0 |  |
| `SERVO_BLH_RVMASK` | 0 |  |
| `SERVO_BLH_TEST` | 0 |  |
| `SERVO_BLH_TMOUT` | 0 |  |
| `SERVO_BLH_TRATE` | 10 |  |
| `SERVO_DSHOT_ESC` | 0 |  |
| `SERVO_DSHOT_RATE` | 0 |  |

### Loiter／WP（F）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_LOIT_ACC_MAX` | 250 |  |
| `Q_LOIT_ANG_MAX` | 15 |  |
| `Q_LOIT_BRK_ACCEL` | 50 |  |
| `Q_LOIT_BRK_DELAY` | 1 |  |
| `Q_LOIT_BRK_JERK` | 250 |  |
| `Q_LOIT_SPEED` | 500 |  |
| `Q_WP_ACCEL` | 100 |  |
| `Q_WP_ACCEL_C` | 0 |  |
| `Q_WP_ACCEL_Z` | 100 |  |
| `Q_WP_JERK` | 1 |  |
| `Q_WP_RADIUS` | 200 |  |
| `Q_WP_RFND_USE` | 1 |  |
| `Q_WP_SPEED` | 500 |  |
| `Q_WP_SPEED_DN` | 150 |  |
| `Q_WP_SPEED_UP` | 250 |  |
| `Q_WP_TER_MARGIN` | 10 |  |

### 馬達與推力（A／E）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_M_BAT_CURR_MAX` | 0 |  |
| `Q_M_BAT_CURR_TC` | 5 |  |
| `Q_M_BAT_IDX` | 0 |  |
| `Q_M_BAT_VOLT_MAX` | 0 |  |
| `Q_M_BAT_VOLT_MIN` | 0 |  |
| `Q_M_BOOST_SCALE` | 0 |  |
| `Q_M_HOVER_LEARN` | 2 |  |
| `Q_M_OPTIONS` | 0 |  |
| `Q_M_PWM_MAX` | 2000 |  |
| `Q_M_PWM_MIN` | 1000 |  |
| `Q_M_PWM_TYPE` | 0 |  |
| `Q_M_SAFE_DISARM` | 0 |  |
| `Q_M_SAFE_TIME` | 1 |  |
| `Q_M_SLEW_DN_TIME` | 0 |  |
| `Q_M_SLEW_UP_TIME` | 0 |  |
| `Q_M_SPIN_ARM` | 0.1 |  |
| `Q_M_SPIN_MAX` | 0.95 |  |
| `Q_M_SPIN_MIN` | 0.15 |  |
| `Q_M_SPOOL_TIME` | 0.25 |  |
| `Q_M_SPOOL_TIM_DN` | 0 |  |
| `Q_M_THST_EXPO` | 0.65 |  |
| `Q_M_THST_HOVER` | 0.3439087 |  |
| `Q_M_YAW_HEADROOM` | 200 |  |

### VTOL 垂直與水平位置控制（E／F）

| 參數 | 值 | 檔內註解 |
|---|---|---|
| `Q_P_ACCZ_D` | 0 |  |
| `Q_P_ACCZ_D_FF` | 0 |  |
| `Q_P_ACCZ_FF` | 0 |  |
| `Q_P_ACCZ_FLTD` | 0 |  |
| `Q_P_ACCZ_FLTE` | 10 |  |
| `Q_P_ACCZ_FLTT` | 0 |  |
| `Q_P_ACCZ_I` | 1 |  |
| `Q_P_ACCZ_IMAX` | 800 |  |
| `Q_P_ACCZ_NEF` | 0 |  |
| `Q_P_ACCZ_NTF` | 0 |  |
| `Q_P_ACCZ_P` | 0.3 |  |
| `Q_P_ACCZ_PDMX` | 0 |  |
| `Q_P_ACCZ_SMAX` | 0 |  |
| `Q_P_ANGLE_MAX` | 0 |  |
| `Q_P_JERK_XY` | 2 |  |
| `Q_P_JERK_Z` | 5 |  |
| `Q_P_POSXY_P` | 0.5 |  |
| `Q_P_POSZ_P` | 1 |  |
| `Q_P_VELXY_D` | 0.17 |  |
| `Q_P_VELXY_FF` | 0 |  |
| `Q_P_VELXY_FLTD` | 5 |  |
| `Q_P_VELXY_FLTE` | 5 |  |
| `Q_P_VELXY_I` | 0.35 |  |
| `Q_P_VELXY_IMAX` | 1000 |  |
| `Q_P_VELXY_P` | 0.7 |  |
| `Q_P_VELZ_D` | 0 |  |
| `Q_P_VELZ_FF` | 0 |  |
| `Q_P_VELZ_FLTD` | 5 |  |
| `Q_P_VELZ_FLTE` | 5 |  |
| `Q_P_VELZ_I` | 0 |  |
| `Q_P_VELZ_IMAX` | 1000 |  |
| `Q_P_VELZ_P` | 5 |  |

