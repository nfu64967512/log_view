# 事件切段

- 檔案：`syn_vibe2.BIN`（sha256 `68f31b46ccc7…`）
- 韌體：ArduPlane V4.8.0-dev (874611aa)
- 切段門檻（找區段用，不是判準）：{'hover_min_s': 5.0, 'hover_rate_rms_dps': 10.0, 'hover_climb_mps': 0.5, 'hover_min_thr_frac': 0.7, 'maneuver_des_dps': 15.0, 'maneuver_merge_s': 1.0, 'maneuver_min_s': 0.3, 'volt_sag_v': 1.0, 'ekf_test_ratio': 1.0, 'limit_min_s': 0.2}

| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |
|---|---|---|---|---|---|
| armed | 10.00 | 69.00 | 59.00 | {} | ARM.ArmState |
| mode | 10.00 | 40.00 | 30.00 | {'num': 17, 'name': 'QSTABILIZE', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| pid_limit | 10.00 | 14.90 | 4.90 | {'message': 'PIQR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQR.Flags |
| pid_limit | 10.00 | 14.90 | 4.90 | {'message': 'PIQP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQP.Flags |
| pid_limit | 10.00 | 14.90 | 4.90 | {'message': 'PIQY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQY.Flags |
| pid_limit | 10.00 | 14.90 | 4.90 | {'message': 'PIQA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQA.Flags |
| flying | 15.00 | 65.00 | 50.00 | {'source': 'Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）'} | STAT.isFlying |
| steady_hover | 15.00 | 24.81 | 9.81 | {'max_rate_rms_dps': 9.816286433629527} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_roll | 25.12 | 34.88 | 9.75 | {'peak_des_dps': 40.0} | RATE.RDes |
| voltage_sag | 28.00 | 29.00 | 1.00 | {'instance': 0, 'max_sag_v': 1.5, 'min_v': 48.5, 'in_flight': '是'} | BAT.Volt |
| pid_limit | 30.00 | 31.00 | 1.00 | {'message': 'PIQR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIQR.Flags |
| pid_limit | 30.00 | 31.00 | 1.00 | {'message': 'PIQP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIQP.Flags |
| pid_limit | 30.00 | 31.00 | 1.00 | {'message': 'PIQY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIQY.Flags |
| pid_limit | 30.00 | 31.00 | 1.00 | {'message': 'PIQA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIQA.Flags |
| vibe_clip_increase | 33.00 | 33.00 | 0.00 | {'imu': 0, 'clip_total': 1, 'in_flight': '是'} | VIBE.Clip |
| vibe_clip_increase | 33.00 | 33.00 | 0.00 | {'imu': 1, 'clip_total': 1, 'in_flight': '是'} | VIBE.Clip |
| steady_hover | 35.27 | 45.67 | 10.41 | {'max_rate_rms_dps': 9.857201617078891} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| mode | 40.00 | 69.00 | 29.00 | {'num': 18, 'name': 'QHOVER', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_pitch | 46.00 | 47.99 | 1.99 | {'peak_des_dps': 30.0} | RATE.PDes |
| steady_hover | 48.45 | 65.00 | 16.55 | {'max_rate_rms_dps': 9.811659857459894} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| ekf_test_ratio_high | 55.00 | 56.00 | 1.00 | {'core': 0, 'max_ratio': 1.5, 'in_flight': '是'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
