# 事件切段

- 檔案：`output\00000124.BIN`（sha256 `23817f07b8df…`）
- 韌體：ArduCopter V4.6.1 (57591cb8)
- 切段門檻（找區段用，不是判準）：{'hover_min_s': 5.0, 'hover_rate_rms_dps': 10.0, 'hover_climb_mps': 0.5, 'hover_min_thr_frac': 0.7, 'maneuver_des_dps': 15.0, 'maneuver_merge_s': 1.0, 'maneuver_min_s': 0.3, 'volt_sag_v': 1.0, 'ekf_test_ratio': 1.0, 'limit_min_s': 0.2}

| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |
|---|---|---|---|---|---|
| mode | 8.24 | 8.30 | 0.06 | {'num': 0, 'name': 'MANUAL?（非 ArduPlane，編號對照不適用）', 'reason': 26, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| mode | 8.30 | 343.40 | 335.10 | {'num': 5, 'name': 'FBWA?（非 ArduPlane，編號對照不適用）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| armed | 343.40 | 627.30 | 283.90 | {} | ARM.ArmState |
| mode | 343.40 | 881.30 | 537.90 | {'num': 5, 'name': 'FBWA?（非 ArduPlane，編號對照不適用）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_yaw | 343.48 | 345.40 | 1.92 | {'peak_des_dps': 119.99772644042969} | RATE.YDes |
| voltage_sag | 348.50 | 349.00 | 0.50 | {'instance': 0, 'max_sag_v': 3.6446151733398438, 'min_v': 46.745277404785156, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 349.20 | 351.00 | 1.80 | {'instance': 0, 'max_sag_v': 2.107107162475586, 'min_v': 48.20207977294922, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| maneuver_pitch | 616.98 | 618.54 | 1.56 | {'peak_des_dps': 26.026201248168945} | RATE.PDes |
| maneuver_roll | 623.74 | 624.29 | 0.55 | {'peak_des_dps': 35.02389144897461} | RATE.RDes |
| maneuver_yaw | 624.92 | 625.85 | 0.93 | {'peak_des_dps': 119.9949722290039} | RATE.YDes |
| ekf_test_ratio_high | 760.74 | 761.30 | 0.56 | {'core': 0, 'max_ratio': 2.33, 'in_flight': '未知（沒有 STAT.isFlying）'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| ekf_test_ratio_high | 761.74 | 782.10 | 20.36 | {'core': 0, 'max_ratio': 3.27, 'in_flight': '未知（沒有 STAT.isFlying）'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| armed | 881.30 | 1270.28 | 388.98 | {} | ARM.ArmState |
| mode | 881.30 | 1297.98 | 416.68 | {'num': 5, 'name': 'FBWA?（非 ArduPlane，編號對照不適用）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_yaw | 881.38 | 883.30 | 1.92 | {'peak_des_dps': 119.99568176269531} | RATE.YDes |
| voltage_sag | 886.90 | 887.40 | 0.50 | {'instance': 0, 'max_sag_v': 3.8140392303466797, 'min_v': 45.360252380371094, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 887.60 | 889.30 | 1.70 | {'instance': 0, 'max_sag_v': 2.2325820922851562, 'min_v': 46.805519104003906, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| maneuver_pitch | 898.44 | 899.21 | 0.77 | {'peak_des_dps': 36.89472579956055} | RATE.PDes |
| maneuver_roll | 1056.26 | 1057.18 | 0.93 | {'peak_des_dps': 21.02383804321289} | RATE.RDes |
| maneuver_yaw | 1060.61 | 1062.70 | 2.08 | {'peak_des_dps': 80.3482666015625} | RATE.YDes |
| maneuver_yaw | 1065.50 | 1068.85 | 3.36 | {'peak_des_dps': 58.88772964477539} | RATE.YDes |
| maneuver_pitch | 1129.63 | 1130.49 | 0.86 | {'peak_des_dps': 31.47637176513672} | RATE.PDes |
| maneuver_pitch | 1138.81 | 1139.13 | 0.31 | {'peak_des_dps': 20.117374420166016} | RATE.PDes |
| maneuver_roll | 1160.62 | 1160.95 | 0.33 | {'peak_des_dps': 24.06886863708496} | RATE.RDes |
| maneuver_roll | 1263.39 | 1297.98 | 34.59 | {'peak_des_dps': 270.698974609375} | RATE.RDes |
| maneuver_pitch | 1264.03 | 1297.98 | 33.95 | {'peak_des_dps': 251.50146484375} | RATE.PDes |
| maneuver_yaw | 1265.87 | 1270.41 | 4.54 | {'peak_des_dps': 186.4887237548828} | RATE.YDes |
| voltage_sag | 1267.50 | 1267.70 | 0.20 | {'instance': 0, 'max_sag_v': 3.6405410766601562, 'min_v': 42.37725067138672, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| ekf_test_ratio_high | 1267.86 | 1267.94 | 0.08 | {'core': 0, 'max_ratio': 1.1300000000000001, 'in_flight': '未知（沒有 STAT.isFlying）'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 0, 'clip_total': 12, 'in_flight': '未知（沒有 STAT.isFlying）'} | VIBE.Clip |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 1, 'clip_total': 12, 'in_flight': '未知（沒有 STAT.isFlying）'} | VIBE.Clip |
| vibe_clip_increase | 1267.90 | 1267.90 | 0.00 | {'imu': 2, 'clip_total': 1, 'in_flight': '未知（沒有 STAT.isFlying）'} | VIBE.Clip |
| ekf_test_ratio_high | 1268.06 | 1270.34 | 2.28 | {'core': 0, 'max_ratio': 3.4, 'in_flight': '未知（沒有 STAT.isFlying）'} | XKF4.SV, XKF4.SP, XKF4.SH, XKF4.SM |
| voltage_sag | 1268.10 | 1268.10 | 0.00 | {'instance': 0, 'max_sag_v': 1.3271598815917969, 'min_v': 44.69063186645508, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 1268.50 | 1268.50 | 0.00 | {'instance': 0, 'max_sag_v': 1.3584747314453125, 'min_v': 44.65931701660156, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 1269.00 | 1269.50 | 0.50 | {'instance': 0, 'max_sag_v': 1.6243400573730469, 'min_v': 44.16191101074219, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 1270.30 | 1270.30 | 0.00 | {'instance': 0, 'max_sag_v': 1.1607170104980469, 'min_v': 44.27543258666992, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |
| voltage_sag | 1297.60 | 1297.90 | 0.30 | {'instance': 0, 'max_sag_v': 26.376789093017578, 'min_v': 21.149349212646484, 'in_flight': '未知（沒有 STAT.isFlying）'} | BAT.Volt |

## 限制

- 沒有 STAT.isFlying：離地／落地只能從高度推估，本版未做
- 沒有 QTUN.CRt：懸停判斷沒有用爬升率
- 沒有 QTUN.ThO／ThH：懸停判斷沒有用油門，地面怠速可能被當成懸停
