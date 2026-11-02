# 修改前後比較

- 修改前：`syn_trunc_mid.BIN`
- 修改後：`syn_trunc_mid.BIN`
- 可比性門檻是提示值、沒有文獻依據；條件差異大時不宣稱改善完全來自參數修改。

## QSTABILIZE（提示欄位都在門檻內；**未檢查（任一邊沒有資料）：pitch_target_main_hz、yaw_target_main_hz、alt_median_m、alt_range_m**；重量、風、輸出裕度沒檢查）

| 條件 | 前 | 後 | 相對差 |
|---|---|---|---|
| bat_volt_mean | 49.93 | 49.93 | 0.0 % |
| qtun_thh_mean | 0.38 | 0.38 | 0.0 % |
| qtun_tho_mean | 0.40 | 0.40 | 0.0 % |
| roll_target_rms_dps | 18.11 | 18.11 | 0.0 % |
| pitch_target_rms_dps | 0.00 | 0.00 | — % |
| yaw_target_rms_dps | 0.00 | 0.00 | — % |
| roll_target_main_hz | 0.49 | 0.49 | 0.0 % |
| pitch_target_main_hz | — | — | — % |
| yaw_target_main_hz | — | — | — % |
| alt_median_m | — | — | — % |
| alt_range_m | — | — | — % |

| 軸 | RMSE 前→後 | MAE 前→後 | 峰值誤差 前→後 | 延遲 (s) 前→後 | LIMIT 比例 前→後 |
|---|---|---|---|---|---|
| roll | 2.34→2.34 | 1.69→1.69 | 5.02→5.02 | 0.040→0.040 | 0.042→0.042 |
| pitch | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.042→0.042 |
| yaw | 0.71→0.71 | 0.64→0.64 | 1.00→1.00 | —→— | 0.042→0.042 |
