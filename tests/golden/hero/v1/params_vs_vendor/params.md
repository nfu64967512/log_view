# 參數檔檢查：hero.param

- sha256：`a83fdc08ecabd6f28a69cfc1675252c34e3d7b23239172c1dbfa6e44dbb76639`
- 格式：mp；參數數：1264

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

## 與 Hero_VTOL_V4.6.3.param 的差異

| 參數 | 本檔 | 對照檔 | 相對變化 | 群組 |
|---|---|---|---|---|
| `ARMING_CHECK` | 0 | 1 | — |  |
| `Q_ANGLE_MAX` | 3000 | 2000 | -33.3 % | VTOL 姿態與命令整形（D） |
| `Q_ASSIST_SPEED` | 0 | 14 | — | 轉換與輔助（H） |
| `Q_A_ACCEL_P_MAX` | 40000 | 70000 | +75.0 % | VTOL 姿態與命令整形（D） |
| `Q_A_ACCEL_R_MAX` | 40000 | 70000 | +75.0 % | VTOL 姿態與命令整形（D） |
| `Q_A_ACCEL_Y_MAX` | 10000 | 20000 | +100.0 % | VTOL 姿態與命令整形（D） |
| `Q_A_ANG_PIT_P` | 4.5 | 5 | +11.1 % | VTOL 姿態與命令整形（D） |
| `Q_A_ANG_RLL_P` | 4.5 | 7 | +55.6 % | VTOL 姿態與命令整形（D） |
| `Q_A_ANG_YAW_P` | 4.5 | 3 | -33.3 % | VTOL 姿態與命令整形（D） |
| `Q_A_RAT_PIT_D` | 0.0036 | 0.0027 | -25.0 % | VTOL rate（C） |
| `Q_A_RAT_PIT_FLTD` | 10 | 15 | +50.0 % | VTOL rate（C） |
| `Q_A_RAT_PIT_FLTT` | 20 | 15 | -25.0 % | VTOL rate（C） |
| `Q_A_RAT_PIT_I` | 0.25 | 0.1 | -60.0 % | VTOL rate（C） |
| `Q_A_RAT_PIT_P` | 0.25 | 0.2 | -20.0 % | VTOL rate（C） |
| `Q_A_RAT_RLL_D` | 0.0036 | 0.004 | +11.1 % | VTOL rate（C） |
| `Q_A_RAT_RLL_FLTD` | 10 | 15 | +50.0 % | VTOL rate（C） |
| `Q_A_RAT_RLL_FLTT` | 20 | 15 | -25.0 % | VTOL rate（C） |
| `Q_A_RAT_RLL_I` | 0.25 | 0.27 | +8.0 % | VTOL rate（C） |
| `Q_A_RAT_RLL_P` | 0.25 | 0.27 | +8.0 % | VTOL rate（C） |
| `Q_A_RAT_YAW_D` | 0 | 0.001 | — | VTOL rate（C） |
| `Q_A_RAT_YAW_FLTD` | 20 | 10 | -50.0 % | VTOL rate（C） |
| `Q_A_RAT_YAW_FLTE` | 2.5 | 2 | -20.0 % | VTOL rate（C） |
| `Q_A_RAT_YAW_FLTT` | 20 | 15 | -25.0 % | VTOL rate（C） |
| `Q_A_RAT_YAW_I` | 0.018 | 0.02 | +11.1 % | VTOL rate（C） |
| `Q_A_RAT_YAW_P` | 0.18 | 0.5 | +177.8 % | VTOL rate（C） |
| `Q_A_SLEW_YAW` | 6000 | 500 | -91.7 % | VTOL 姿態與命令整形（D） |
| `Q_LAND_FINAL_ALT` | 6 | 10 | +66.7 % |  |
| `Q_LOIT_ACC_MAX` | 250 | 100 | -60.0 % | Loiter／WP（F） |
| `Q_LOIT_BRK_ACCEL` | 50 | 25 | -50.0 % | Loiter／WP（F） |
| `Q_LOIT_BRK_DELAY` | 1 | 0.5 | -50.0 % | Loiter／WP（F） |
| `Q_LOIT_BRK_JERK` | 250 | 500 | +100.0 % | Loiter／WP（F） |
| `Q_M_THST_EXPO` | 0.65 | 0.7 | +7.7 % | 馬達與推力（A／E） |
| `Q_M_YAW_HEADROOM` | 200 | 50 | -75.0 % | 馬達與推力（A／E） |
| `Q_PILOT_ACCEL_Z` | 2.5 | 2 | -20.0 % |  |
| `Q_PILOT_SPD_UP` | 2.5 | 1.5 | -40.0 % |  |
| `Q_RTL_MODE` | 0 | 1 | — |  |
| `Q_WP_ACCEL_Z` | 100 | 150 | +50.0 % | Loiter／WP（F） |
| `Q_WP_SPEED` | 500 | 300 | -40.0 % | Loiter／WP（F） |
| `Q_WP_SPEED_DN` | 150 | 120 | -20.0 % | Loiter／WP（F） |
| `Q_WP_SPEED_UP` | 250 | 150 | -40.0 % | Loiter／WP（F） |

- 只在本檔：1139 個；只在對照檔：1 個
