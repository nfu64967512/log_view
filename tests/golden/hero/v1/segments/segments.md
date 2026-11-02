# 事件切段

- 檔案：`var\pid_advisor\flights\20261026_hero_01\raw\2026-10-26 15-32-54.bin`（sha256 `d1d9c093abce…`）
- 韌體：ArduPlane V4.6.3 (3fc7011a)
- 切段門檻（找區段用，不是判準）：{'hover_min_s': 5.0, 'hover_rate_rms_dps': 10.0, 'hover_climb_mps': 0.5, 'hover_min_thr_frac': 0.7, 'maneuver_des_dps': 15.0, 'maneuver_merge_s': 1.0, 'maneuver_min_s': 0.3, 'volt_sag_v': 1.0, 'ekf_test_ratio': 1.0, 'limit_min_s': 0.2}

| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |
|---|---|---|---|---|---|
| pid_limit | 62.19 | 63.19 | 1.00 | {'message': 'PIQR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQR.Flags |
| pid_limit | 62.19 | 63.19 | 1.00 | {'message': 'PIQP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQP.Flags |
| pid_limit | 62.19 | 63.19 | 1.00 | {'message': 'PIQY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '否'} | PIQY.Flags |
| mode | 62.89 | 104.01 | 41.12 | {'num': 17, 'name': 'QSTABILIZE（編號依 874611a，未驗證）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| qtun_trn_change | 63.14 | 63.14 | 0.00 | {'from': 2.0, 'to': 0.0, 'note': 'Trn 數值意義依韌體而定，未在此解讀'} | QTUN.Trn |
| flying | 63.31 | 180.91 | 117.60 | {'source': 'Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）'} | STAT.isFlying |
| maneuver_pitch | 70.52 | 70.84 | 0.31 | {'peak_des_dps': 16.109907150268555} | RATE.PDes |
| maneuver_yaw | 70.55 | 81.51 | 10.96 | {'peak_des_dps': 56.991817474365234} | RATE.YDes |
| maneuver_pitch | 72.58 | 73.04 | 0.46 | {'peak_des_dps': 26.196935653686523} | RATE.PDes |
| maneuver_yaw | 82.75 | 84.38 | 1.63 | {'peak_des_dps': 20.247983932495117} | RATE.YDes |
| maneuver_pitch | 84.22 | 86.50 | 2.28 | {'peak_des_dps': 29.627897262573242} | RATE.PDes |
| maneuver_yaw | 86.91 | 88.47 | 1.56 | {'peak_des_dps': 23.0925350189209} | RATE.YDes |
| maneuver_roll | 89.02 | 89.77 | 0.75 | {'peak_des_dps': 26.410959243774414} | RATE.RDes |
| maneuver_pitch | 92.62 | 94.47 | 1.84 | {'peak_des_dps': 24.055618286132812} | RATE.PDes |
| maneuver_yaw | 93.49 | 95.44 | 1.95 | {'peak_des_dps': 26.2796573638916} | RATE.YDes |
| maneuver_roll | 94.86 | 96.99 | 2.13 | {'peak_des_dps': 30.157386779785156} | RATE.RDes |
| maneuver_pitch | 97.44 | 97.97 | 0.53 | {'peak_des_dps': 21.469161987304688} | RATE.PDes |
| maneuver_roll | 99.37 | 100.25 | 0.88 | {'peak_des_dps': 34.836402893066406} | RATE.RDes |
| maneuver_yaw | 100.87 | 102.96 | 2.09 | {'peak_des_dps': 24.42649269104004} | RATE.YDes |
| mode | 104.01 | 130.75 | 26.74 | {'num': 18, 'name': 'QHOVER（編號依 874611a，未驗證）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_pitch | 104.48 | 105.35 | 0.88 | {'peak_des_dps': 27.542287826538086} | RATE.PDes |
| maneuver_yaw | 105.07 | 118.65 | 13.58 | {'peak_des_dps': 57.149391174316406} | RATE.YDes |
| maneuver_pitch | 109.14 | 110.17 | 1.04 | {'peak_des_dps': 21.323904037475586} | RATE.PDes |
| maneuver_pitch | 112.92 | 115.58 | 2.65 | {'peak_des_dps': 40.6032600402832} | RATE.PDes |
| maneuver_roll | 115.67 | 117.47 | 1.81 | {'peak_des_dps': 23.0496883392334} | RATE.RDes |
| maneuver_pitch | 118.39 | 119.81 | 1.42 | {'peak_des_dps': 22.965164184570312} | RATE.PDes |
| maneuver_pitch | 122.46 | 123.75 | 1.29 | {'peak_des_dps': 21.151363372802734} | RATE.PDes |
| maneuver_roll | 125.72 | 126.40 | 0.68 | {'peak_des_dps': 23.95647430419922} | RATE.RDes |
| maneuver_yaw | 125.72 | 128.30 | 2.58 | {'peak_des_dps': 24.991134643554688} | RATE.YDes |
| maneuver_yaw | 129.66 | 150.81 | 21.14 | {'peak_des_dps': 48.172489166259766} | RATE.YDes |
| mode | 130.75 | 339.93 | 209.18 | {'num': 19, 'name': 'QLOITER（編號依 874611a，未驗證）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_pitch | 131.26 | 132.14 | 0.88 | {'peak_des_dps': 23.150514602661133} | RATE.PDes |
| steady_hover | 135.81 | 143.94 | 8.13 | {'max_rate_rms_dps': 9.98643638270053} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| steady_hover | 148.70 | 155.43 | 6.72 | {'max_rate_rms_dps': 9.982153423920478} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_yaw | 152.52 | 157.94 | 5.42 | {'peak_des_dps': 46.00770950317383} | RATE.YDes |
| maneuver_yaw | 160.22 | 161.95 | 1.73 | {'peak_des_dps': 22.531843185424805} | RATE.YDes |
| maneuver_pitch | 161.62 | 162.18 | 0.56 | {'peak_des_dps': 19.401443481445312} | RATE.PDes |
| maneuver_yaw | 163.69 | 164.68 | 0.99 | {'peak_des_dps': 21.07999038696289} | RATE.YDes |
| maneuver_yaw | 166.12 | 177.09 | 10.97 | {'peak_des_dps': 57.32548141479492} | RATE.YDes |
| pid_limit | 177.99 | 264.91 | 86.92 | {'message': 'PIQR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQR.Flags |
| pid_limit | 177.99 | 264.91 | 86.92 | {'message': 'PIQP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQP.Flags |
| pid_limit | 177.99 | 264.91 | 86.92 | {'message': 'PIQY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQY.Flags |
| pid_limit | 178.15 | 264.91 | 86.76 | {'message': 'PIQA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQA.Flags |
| armed | 263.37 | 324.93 | 61.56 | {} | ARM.ArmState |
| qtun_trn_change | 263.38 | 263.38 | 0.00 | {'from': 0.0, 'to': 2.0, 'note': 'Trn 數值意義依韌體而定，未在此解讀'} | QTUN.Trn |
| maneuver_roll | 263.65 | 264.14 | 0.49 | {'peak_des_dps': 18.893512725830078} | RATE.RDes |
| qtun_trn_change | 264.67 | 264.67 | 0.00 | {'from': 2.0, 'to': 0.0, 'note': 'Trn 數值意義依韌體而定，未在此解讀'} | QTUN.Trn |
| flying | 264.71 | 323.51 | 58.80 | {'source': 'Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）'} | STAT.isFlying |
| pid_limit | 264.99 | 266.23 | 1.24 | {'message': 'PIQA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '是'} | PIQA.Flags |
| maneuver_roll | 267.51 | 268.67 | 1.16 | {'peak_des_dps': 36.42406463623047} | RATE.RDes |
| maneuver_pitch | 267.67 | 268.73 | 1.06 | {'peak_des_dps': 47.39865493774414} | RATE.PDes |
| maneuver_yaw | 267.93 | 271.36 | 3.44 | {'peak_des_dps': 49.71345901489258} | RATE.YDes |
| maneuver_yaw | 273.46 | 286.11 | 12.65 | {'peak_des_dps': 49.871826171875} | RATE.YDes |
| maneuver_pitch | 278.89 | 279.45 | 0.56 | {'peak_des_dps': 26.479040145874023} | RATE.PDes |
| steady_hover | 283.63 | 294.98 | 11.35 | {'max_rate_rms_dps': 9.956684170599878} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_yaw | 288.00 | 289.60 | 1.59 | {'peak_des_dps': 22.854106903076172} | RATE.YDes |
| maneuver_yaw | 291.18 | 294.11 | 2.93 | {'peak_des_dps': 22.915925979614258} | RATE.YDes |
| maneuver_yaw | 297.91 | 324.93 | 27.02 | {'peak_des_dps': 60.89143371582031} | RATE.YDes |
| pid_limit | 320.59 | 325.03 | 4.44 | {'message': 'PIQR', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQR.Flags |
| pid_limit | 320.59 | 325.03 | 4.44 | {'message': 'PIQP', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQP.Flags |
| pid_limit | 320.59 | 325.03 | 4.44 | {'message': 'PIQY', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQY.Flags |
| pid_limit | 320.83 | 325.03 | 4.20 | {'message': 'PIQA', 'flag_source': '874611a libraries/AP_Logger/LogFile.cpp:504-525（LIMIT＝輸出飽和／I 抗積分飽和啟動）', 'in_flight': '部分'} | PIQA.Flags |

## 限制

- 沒有 BAT：無法看壓降（也就無法判斷推力的電壓補償是否起作用）
