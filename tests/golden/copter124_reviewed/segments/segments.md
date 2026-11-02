# 事件切段

- 檔案：`output\00000124.BIN`（sha256 `23817f07b8df…`）
- 韌體：ArduCopter V4.6.1 (57591cb8)
- 切段門檻（找區段用，不是判準）：{'hover_min_s': 5.0, 'hover_rate_rms_dps': 10.0, 'hover_climb_mps': 0.5, 'hover_min_thr_frac': 0.7, 'maneuver_des_dps': 15.0, 'maneuver_merge_s': 1.0, 'maneuver_min_s': 0.3, 'volt_sag_v': 1.0, 'ekf_test_ratio': 1.0, 'limit_min_s': 0.2}

| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |
|---|---|---|---|---|---|
| pid_limit | 8.12 | 346.65 | 338.53 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIDR.Flags |
| pid_limit | 8.12 | 346.65 | 338.53 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIDP.Flags |
| pid_limit | 8.12 | 346.65 | 338.53 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIDY.Flags |
| mode | 8.24 | 8.30 | 0.06 | {'num': 0, 'name': 'STABILIZE', 'reason': 26, 'names_source': '874611a ArduCopter/mode.h:77-103(enum class Number);4.6.x 實際原始碼本機沒有,未驗證'} | MODE.ModeNum, MODE.Rsn |
| mode | 8.30 | 343.40 | 335.10 | {'num': 5, 'name': 'LOITER', 'reason': 1, 'names_source': '874611a ArduCopter/mode.h:77-103(enum class Number);4.6.x 實際原始碼本機沒有,未驗證'} | MODE.ModeNum, MODE.Rsn |
| pid_limit | 8.30 | 346.65 | 338.35 | {'message': 'PIDA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIDA.Flags |
| armed | 343.40 | 627.30 | 283.90 | {} | ARM.ArmState |
| mode | 343.40 | 881.30 | 537.90 | {'num': 5, 'name': 'LOITER', 'reason': 1, 'names_source': '874611a ArduCopter/mode.h:77-103(enum class Number);4.6.x 實際原始碼本機沒有,未驗證'} | MODE.ModeNum, MODE.Rsn |
| maneuver_yaw | 343.48 | 345.40 | 1.92 | {'peak_des_dps': 119.99772644042969} | RATE.YDes |
| voltage_sag | 348.50 | 349.00 | 0.50 | {'instance': 0, 'max_sag_v': 3.6446151733398438, 'min_v': 46.745277404785156, 'in_flight': '部分'} | BAT.Volt |
| flying | 348.78 | 624.55 | 275.77 | {'source': 'EV 28→17/18'} | EV.Id |
| voltage_sag | 349.20 | 351.00 | 1.80 | {'instance': 0, 'max_sag_v': 2.107107162475586, 'min_v': 48.20207977294922, 'in_flight': '是'} | BAT.Volt |
| steady_hover | 385.12 | 574.47 | 189.34 | {'max_rate_rms_dps': 8.385189803318182} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| maneuver_pitch | 616.98 | 618.54 | 1.56 | {'peak_des_dps': 26.026201248168945} | RATE.PDes |
| maneuver_roll | 623.74 | 624.29 | 0.55 | {'peak_des_dps': 35.02389144897461} | RATE.RDes |
| pid_limit | 624.26 | 885.24 | 260.98 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDR.Flags |
| pid_limit | 624.26 | 885.24 | 260.98 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDP.Flags |
| pid_limit | 624.26 | 885.24 | 260.98 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDY.Flags |
| pid_limit | 624.35 | 885.23 | 260.88 | {'message': 'PIDA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDA.Flags |
| maneuver_yaw | 624.92 | 625.85 | 0.93 | {'peak_des_dps': 119.9949722290039} | RATE.YDes |
| ekf_test_ratio_high | 760.74 | 761.30 | 0.56 | {'core': 0, 'max_ratio': 2.33, 'in_flight': '否'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| ekf_test_ratio_high | 761.74 | 782.10 | 20.36 | {'core': 0, 'max_ratio': 3.27, 'in_flight': '否'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| armed | 881.30 | 1270.28 | 388.98 | {} | ARM.ArmState |
| mode | 881.30 | 1297.98 | 416.68 | {'num': 5, 'name': 'LOITER', 'reason': 1, 'names_source': '874611a ArduCopter/mode.h:77-103(enum class Number);4.6.x 實際原始碼本機沒有,未驗證'} | MODE.ModeNum, MODE.Rsn |
| maneuver_yaw | 881.38 | 883.30 | 1.92 | {'peak_des_dps': 119.99568176269531} | RATE.YDes |
| pid_limit | 885.33 | 885.58 | 0.25 | {'message': 'PIDA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIDA.Flags |
| voltage_sag | 886.90 | 887.40 | 0.50 | {'instance': 0, 'max_sag_v': 3.8140392303466797, 'min_v': 45.360252380371094, 'in_flight': '部分'} | BAT.Volt |
| flying | 887.17 | 1270.28 | 383.12 | {'source': 'EV 28→17/18', 'throttle_zero_from_s': 1264.1, 'ground_tail_s': 6.2} | EV.Id |
| voltage_sag | 887.60 | 889.30 | 1.70 | {'instance': 0, 'max_sag_v': 2.2325820922851562, 'min_v': 46.805519104003906, 'in_flight': '是'} | BAT.Volt |
| maneuver_pitch | 898.44 | 899.21 | 0.77 | {'peak_des_dps': 36.89472579956055} | RATE.PDes |
| steady_hover | 916.90 | 1056.77 | 139.87 | {'max_rate_rms_dps': 9.993508963966637} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| maneuver_roll | 1056.26 | 1057.18 | 0.93 | {'peak_des_dps': 21.02383804321289} | RATE.RDes |
| maneuver_yaw | 1060.61 | 1062.70 | 2.08 | {'peak_des_dps': 80.3482666015625} | RATE.YDes |
| maneuver_yaw | 1065.50 | 1068.85 | 3.36 | {'peak_des_dps': 58.88772964477539} | RATE.YDes |
| steady_hover | 1068.66 | 1127.73 | 59.07 | {'max_rate_rms_dps': 9.960989404371515} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| maneuver_pitch | 1129.63 | 1130.49 | 0.86 | {'peak_des_dps': 31.47637176513672} | RATE.PDes |
| steady_hover | 1132.16 | 1137.51 | 5.35 | {'max_rate_rms_dps': 7.930213117159261} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| maneuver_pitch | 1138.81 | 1139.13 | 0.31 | {'peak_des_dps': 20.117374420166016} | RATE.PDes |
| maneuver_roll | 1160.62 | 1160.95 | 0.33 | {'peak_des_dps': 24.06886863708496} | RATE.RDes |
| steady_hover | 1162.95 | 1233.90 | 70.95 | {'max_rate_rms_dps': 9.473983540320093} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| steady_hover | 1238.40 | 1262.95 | 24.55 | {'max_rate_rms_dps': 9.827583747469966} | RATE.R, RATE.P, RATE.Y, CTUN.CRt, CTUN.ThO／ThH |
| maneuver_roll | 1263.39 | 1297.98 | 34.59 | {'peak_des_dps': 270.698974609375} | RATE.RDes |
| maneuver_pitch | 1264.03 | 1297.98 | 33.95 | {'peak_des_dps': 251.50146484375} | RATE.PDes |
| pid_limit | 1264.13 | 1265.44 | 1.31 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDR.Flags |
| pid_limit | 1264.13 | 1265.44 | 1.31 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDP.Flags |
| pid_limit | 1264.13 | 1265.44 | 1.31 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDY.Flags |
| pid_limit | 1264.32 | 1266.23 | 1.90 | {'message': 'PIDA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDA.Flags |
| pid_limit | 1265.87 | 1266.60 | 0.73 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDR.Flags |
| pid_limit | 1265.87 | 1266.60 | 0.73 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDP.Flags |
| pid_limit | 1265.87 | 1266.60 | 0.73 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDY.Flags |
| maneuver_yaw | 1265.87 | 1270.41 | 4.54 | {'peak_des_dps': 186.4887237548828} | RATE.YDes |
| pid_limit | 1266.70 | 1266.93 | 0.23 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDR.Flags |
| pid_limit | 1266.70 | 1266.93 | 0.23 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDP.Flags |
| pid_limit | 1266.70 | 1266.93 | 0.23 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDY.Flags |
| pid_limit | 1266.94 | 1267.68 | 0.74 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDR.Flags |
| pid_limit | 1266.94 | 1267.68 | 0.74 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDP.Flags |
| pid_limit | 1266.94 | 1267.68 | 0.74 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDY.Flags |
| pid_limit | 1266.95 | 1297.98 | 31.02 | {'message': 'PIDA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDA.Flags |
| voltage_sag | 1267.50 | 1267.70 | 0.20 | {'instance': 0, 'max_sag_v': 3.6405410766601562, 'min_v': 42.37725067138672, 'in_flight': '是'} | BAT.Volt |
| pid_limit | 1267.76 | 1268.06 | 0.30 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDR.Flags |
| pid_limit | 1267.76 | 1268.06 | 0.30 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDP.Flags |
| pid_limit | 1267.76 | 1268.06 | 0.30 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIDY.Flags |
| ekf_test_ratio_high | 1267.86 | 1267.94 | 0.08 | {'core': 0, 'max_ratio': 1.13, 'in_flight': '是'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 0, 'clip_total': 12, 'in_flight': '是'} | VIBE.Clip |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 1, 'clip_total': 12, 'in_flight': '是'} | VIBE.Clip |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 2, 'clip_total': 1, 'in_flight': '是'} | VIBE.Clip |
| ekf_test_ratio_high | 1268.06 | 1270.34 | 2.28 | {'core': 0, 'max_ratio': 3.4, 'in_flight': '是'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| pid_limit | 1268.07 | 1297.98 | 29.90 | {'message': 'PIDR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDR.Flags |
| pid_limit | 1268.07 | 1297.98 | 29.90 | {'message': 'PIDP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDP.Flags |
| pid_limit | 1268.07 | 1297.98 | 29.90 | {'message': 'PIDY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIDY.Flags |
| voltage_sag | 1268.10 | 1268.10 | 0.00 | {'instance': 0, 'max_sag_v': 1.3271598815917969, 'min_v': 44.69063186645508, 'in_flight': '是'} | BAT.Volt |
| voltage_sag | 1268.50 | 1268.50 | 0.00 | {'instance': 0, 'max_sag_v': 1.3584747314453125, 'min_v': 44.65931701660156, 'in_flight': '是'} | BAT.Volt |
| voltage_sag | 1269.00 | 1269.50 | 0.50 | {'instance': 0, 'max_sag_v': 1.6243400573730469, 'min_v': 44.16191101074219, 'in_flight': '是'} | BAT.Volt |
| voltage_sag | 1270.30 | 1270.30 | 0.00 | {'instance': 0, 'max_sag_v': 1.1607170104980469, 'min_v': 44.27543258666992, 'in_flight': '否'} | BAT.Volt |
| voltage_sag | 1297.60 | 1297.90 | 0.30 | {'instance': 0, 'max_sag_v': 26.376789093017578, 'min_v': 21.149349212646484, 'in_flight': '否'} | BAT.Volt |

## 限制

- 落地偵測缺失,視窗尾端可能含地面段（887.2–1270.3 s：CTUN 油門從 1264.1 s 起歸零，比視窗終點早 6.2 s；EV 17／18 缺失或太晚）
