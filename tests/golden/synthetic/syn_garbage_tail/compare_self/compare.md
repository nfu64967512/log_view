# 修改前後比較

- 修改前：`syn_garbage_tail.BIN`
- 修改後：`syn_garbage_tail.BIN`
- 可比性門檻是提示值、沒有文獻依據；條件差異大時不宣稱改善完全來自參數修改。

## QHOVER（提示欄位都在門檻內；**未檢查（任一邊沒有資料）：roll_target_main_hz、yaw_target_main_hz、alt_median_m、alt_range_m**；重量、風、輸出裕度沒檢查）

| 條件 | 前 | 後 | 相對差 |
|---|---|---|---|
| bat_volt_mean | 50.00 | 50.00 | 0.0 % |
| qtun_thh_mean | 0.38 | 0.38 | 0.0 % |
| qtun_tho_mean | 0.40 | 0.40 | 0.0 % |
| roll_target_rms_dps | 0.00 | 0.00 | — % |
| pitch_target_rms_dps | 8.48 | 8.48 | 0.0 % |
| yaw_target_rms_dps | 0.00 | 0.00 | — % |
| roll_target_main_hz | — | — | — % |
| pitch_target_main_hz | 0.08 | 0.08 | 0.0 % |
| yaw_target_main_hz | — | — | — % |
| alt_median_m | — | — | — % |
| alt_range_m | — | — | — % |

| 軸 | RMSE 前→後 | MAE 前→後 | 峰值誤差 前→後 | 延遲 (s) 前→後 | LIMIT 比例 前→後 |
|---|---|---|---|---|---|
| roll | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.000→0.000 |
| pitch | 2.04→2.04 | 0.72→0.72 | 30.00→30.00 | 0.065→0.065 | 0.000→0.000 |
| yaw | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.000→0.000 |

## QSTABILIZE（提示欄位都在門檻內；**未檢查（任一邊沒有資料）：pitch_target_main_hz、yaw_target_main_hz、alt_median_m、alt_range_m**；重量、風、輸出裕度沒檢查）

| 條件 | 前 | 後 | 相對差 |
|---|---|---|---|
| bat_volt_mean | 49.93 | 49.93 | 0.0 % |
| qtun_thh_mean | 0.38 | 0.38 | 0.0 % |
| qtun_tho_mean | 0.40 | 0.40 | 0.0 % |
| roll_target_rms_dps | 17.89 | 17.89 | 0.0 % |
| pitch_target_rms_dps | 0.00 | 0.00 | — % |
| yaw_target_rms_dps | 0.00 | 0.00 | — % |
| roll_target_main_hz | 0.48 | 0.48 | 0.0 % |
| pitch_target_main_hz | — | — | — % |
| yaw_target_main_hz | — | — | — % |
| alt_median_m | — | — | — % |
| alt_range_m | — | — | — % |

| 軸 | RMSE 前→後 | MAE 前→後 | 峰值誤差 前→後 | 延遲 (s) 前→後 | LIMIT 比例 前→後 |
|---|---|---|---|---|---|
| roll | 2.31→2.31 | 1.66→1.66 | 5.02→5.02 | 0.040→0.040 | 0.041→0.041 |
| pitch | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.041→0.041 |
| yaw | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.041→0.041 |
