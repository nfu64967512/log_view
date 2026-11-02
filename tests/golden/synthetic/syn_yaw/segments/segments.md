# 事件切段

- 檔案：`syn_yaw.BIN`（sha256 `efa95f64f7b7…`）
- 韌體：ArduPlane V4.6.3 (3fc7011a)
- 切段門檻（找區段用，不是判準）：{'hover_min_s': 5.0, 'hover_rate_rms_dps': 10.0, 'hover_climb_mps': 0.5, 'hover_min_thr_frac': 0.7, 'maneuver_des_dps': 15.0, 'maneuver_merge_s': 1.0, 'maneuver_min_s': 0.3, 'volt_sag_v': 1.0, 'ekf_test_ratio': 1.0, 'limit_min_s': 0.2}

| 種類 | 開始 s | 結束 s | 長度 s | 細節 | 欄位 |
|---|---|---|---|---|---|
| armed | 10.00 | 94.00 | 84.00 | {} | ARM.ArmState |
| mode | 10.00 | 90.00 | 80.00 | {'num': 18, 'name': 'QHOVER（編號依 874611a，未驗證）', 'reason': 1, 'names_source': '874611a ArduPlane/mode.h:38-73'} | MODE.ModeNum, MODE.Rsn |
| maneuver_yaw | 10.70 | 18.20 | 7.50 | {'peak_des_dps': 76.04417419433594} | RATE.YDes |
| flying | 15.00 | 90.00 | 75.00 | {'source': 'Plane 自己的 isFlying 判斷（STAT 約 5 Hz 取樣）'} | STAT.isFlying |
| maneuver_yaw | 19.47 | 24.73 | 5.26 | {'peak_des_dps': 43.40400314331055} | RATE.YDes |
| steady_hover | 23.21 | 30.45 | 7.23 | {'max_rate_rms_dps': 9.975281137856499} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_yaw | 28.20 | 55.40 | 27.20 | {'peak_des_dps': 104.24312591552734} | RATE.YDes |
| steady_hover | 37.82 | 43.93 | 6.11 | {'max_rate_rms_dps': 9.97532862136707} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_yaw | 56.59 | 62.88 | 6.28 | {'peak_des_dps': 43.588592529296875} | RATE.YDes |
| steady_hover | 61.06 | 81.59 | 20.53 | {'max_rate_rms_dps': 9.966118429256358} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |
| maneuver_yaw | 64.49 | 65.27 | 0.78 | {'peak_des_dps': 18.870738983154297} | RATE.YDes |
| maneuver_yaw | 66.62 | 66.95 | 0.33 | {'peak_des_dps': 15.599862098693848} | RATE.YDes |
| maneuver_yaw | 76.48 | 87.58 | 11.11 | {'peak_des_dps': 31.47793197631836} | RATE.YDes |
| steady_hover | 82.22 | 89.99 | 7.77 | {'max_rate_rms_dps': 9.993812899593472} | RATE.R, RATE.P, RATE.Y, QTUN.CRt, QTUN.ThO／ThH |

## 限制

- 沒有 BAT：無法看壓降（也就無法判斷推力的電壓補償是否起作用）
- 沒有 XKF4：無法看 EKF 創新值檢驗比
