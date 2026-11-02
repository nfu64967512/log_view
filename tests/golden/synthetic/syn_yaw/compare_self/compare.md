# 修改前後比較

- 修改前：`syn_yaw.BIN`
- 修改後：`syn_yaw.BIN`
- 可比性門檻是提示值、沒有文獻依據；條件差異大時不宣稱改善完全來自參數修改。

## QHOVER（提示欄位都在門檻內；**未檢查（任一邊沒有資料）：bat_volt_mean、roll_target_main_hz、pitch_target_main_hz**；重量、風、輸出裕度沒檢查）

| 條件 | 前 | 後 | 相對差 |
|---|---|---|---|
| bat_volt_mean | — | — | — % |
| qtun_thh_mean | 0.38 | 0.38 | 0.0 % |
| qtun_tho_mean | 0.40 | 0.40 | 0.0 % |
| roll_target_rms_dps | 0.00 | 0.00 | — % |
| pitch_target_rms_dps | 0.00 | 0.00 | — % |
| yaw_target_rms_dps | 28.71 | 28.71 | 0.0 % |
| roll_target_main_hz | — | — | — % |
| pitch_target_main_hz | — | — | — % |
| yaw_target_main_hz | 0.23 | 0.23 | 0.0 % |
| alt_median_m | 2.62 | 2.62 | 0.0 % |
| alt_range_m | 3.50 | 3.50 | 0.0 % |

| 軸 | RMSE 前→後 | MAE 前→後 | 峰值誤差 前→後 | 延遲 (s) 前→後 | LIMIT 比例 前→後 |
|---|---|---|---|---|---|
| roll | 0.00→0.00 | 0.00→0.00 | 0.00→0.00 | —→— | —→— |
| pitch | 0.00→0.00 | 0.00→0.00 | 0.00→0.00 | —→— | —→— |
| yaw | 28.23→28.23 | 21.56→21.56 | 90.72→90.72 | 0.880→0.880 | —→— |
