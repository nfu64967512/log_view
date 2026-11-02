# 資料盤點

| 檔案 | 類型 | 大小 | sha256（前 12） | 摘要 |
|---|---|---|---|---|
| `syn_yaw.BIN` | dataflash_bin | 1847990 | `efa95f64f7b7` | ArduPlane V4.6.3 (3fc7011a)；80 s；15 種 message；模式 1 次切換 |

## syn_yaw.BIN

- 韌體：ArduPlane V4.6.3 (3fc7011a)（來源 VER；**未查證版本**：模式編號、欄位單位與參數名都要另行確認）
- 時間：[10.0, 90.0]；Log 內參數 7 個；飛行中參數變更 0 筆
- 讀取前後 sha256 相同：True
- 模式序列：10.0s QHOVER（編號依 874611a，未驗證）

| 分析 | 可做 | 缺什麼 |
|---|---|---|
| 模式與事件切段 | 是 |  |
| VTOL rate 追蹤（C） | 是 |  |
| VTOL PID 各項與 LIMIT 旗標（C） | 否 | PIQR（有格式但 0 筆）；PIQP（有格式但 0 筆）；PIQY（有格式但 0 筆） |
| VTOL 姿態（D） | 否 | ATT（有格式但 0 筆） |
| VTOL 垂直（E） | 否 | PIQA（有格式但 0 筆） |
| VTOL 水平（F） | 否 | PSCN（沒有）；PSCE（沒有） |
| 振動（A） | 否 | VIBE（有格式但 0 筆） |
| 陀螺頻譜（B，需 batch sampler 或 raw IMU） | 否 | ISBH（沒有）；ISBD（沒有） |
| 馬達輸出與限制（A／E） | 否 | RCOU（有格式但 0 筆）；MOTB（沒有） |
| 電池與壓降（A） | 否 | BAT（有格式但 0 筆） |
| 轉換（H） | 否 | ARSP（沒有）；CTUN（沒有） |
| 估測（A） | 否 | XKF4（有格式但 0 筆） |

欄位單位注意：
- `RATE.ADes`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝−accel_target_ned_mss.z），但 LogStructure.h:202 的 FMTU mult 是 'B'（×0.01）⇒ 依 FMTU 換算會錯 100 倍；本工具不套 FMTU mult。）；本 Log 的版本未查證，單位未驗證。
- `RATE.A`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)），FMTU mult 同樣是 'B'。）；本 Log 的版本未查證，單位未驗證。
- `RATE.ROut`：此欄位的單位依韌體版本而定（874611a 的說明：＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41），馬達混控前的正規化 roll 輸入，無單位。）；本 Log 的版本未查證，單位未驗證。

<details><summary>message 普查（筆數、速率、欄位單位）</summary>

| message | 筆數 | 速率 Hz | 欄位（單位） |
|---|---|---|---|
| ANG | 16001 | 200.0 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), Dt |
| ARM | 2 | 0.0 | TimeUS(s×1e-06), ArmState, ArmChecks, Forced, Method |
| FMT | 24 |  | Type, Length, Name, Format, Columns |
| FMTU | 23 |  | TimeUS(s×1e-06), FmtType, UnitIds, MultIds |
| MODE | 1 |  | TimeUS(s×1e-06), Mode, ModeNum, Rsn |
| MSG | 1 |  | TimeUS(s×1e-06), ID, Seq, Message |
| MULT | 5 |  | TimeUS(s×1e-06), Id, Mult |
| PARM | 7 |  | TimeUS(s×1e-06), Name, Value, Default |
| POS | 801 | 10.0 | TimeUS(s×1e-06), Lat, Lng, Alt(m), RelHomeAlt(m), RelOriginAlt(m) |
| QTUN | 421 | 5.0 | TimeUS(s×1e-06), ThI, ABst, ThO, ThH, DAlt(m), Alt(m), BAlt(m), DCRt(m/s×0.01), CRt(m/s×0.01), TMix, Trn, Ast |
| RATE | 16001 | 200.0 | TimeUS(s×1e-06), RDes(deg/s), R(deg/s), ROut, PDes(deg/s), P(deg/s), POut, YDes(deg/s), Y(deg/s), YOut, ADes(m/s/s×0.01), A(m/s/s×0.01), AOut, AOutSlew |
| RCIN | 4001 | 50.0 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| STAT | 421 | 5.0 | TimeUS(s×1e-06), isFlying, isFlyProb, Armed, Safety, Crash, Still, Stage, Hit, Sup |
| UNIT | 13 |  | TimeUS(s×1e-06), Id, Label |
| VER | 1 |  | TimeUS(s×1e-06), BT, BST, Maj, Min, Pat, FWT, GH, FWS, APJ, BU, FV, IMI, ICI |

</details>
