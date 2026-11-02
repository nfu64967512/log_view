# 資料盤點

| 檔案 | 類型 | 大小 | sha256（前 12） | 摘要 |
|---|---|---|---|---|
| `syn_trunc_mid.BIN` | dataflash_bin | 799148 | `d754e2a0f07c` | ArduPlane V4.8.0-dev (874611aa)；29 s；21 種 message；模式 1 次切換 |

## syn_trunc_mid.BIN

- 韌體：ArduPlane V4.8.0-dev (874611aa)（來源 VER；已查證版本）
- 時間：[10.0, 39.495]；Log 內參數 10 個；飛行中參數變更 0 筆
- 讀取前後 sha256 相同：True
- 模式序列：10.0s QSTABILIZE

| 分析 | 可做 | 缺什麼 |
|---|---|---|
| 模式與事件切段 | 是 |  |
| VTOL rate 追蹤（C） | 是 |  |
| VTOL PID 各項與 LIMIT 旗標（C） | 是 |  |
| VTOL 姿態（D） | 是 |  |
| VTOL 垂直（E） | 是 |  |
| VTOL 水平（F） | 否 | PSCN（沒有）；PSCE（沒有） |
| 振動（A） | 是 |  |
| 陀螺頻譜（B，需 batch sampler 或 raw IMU） | 否 | ISBH（沒有）；ISBD（沒有） |
| 馬達輸出與限制（A／E） | 否 | MOTB（沒有） |
| 電池與壓降（A） | 是 |  |
| 轉換（H） | 否 | ARSP（沒有）；CTUN（沒有） |
| 估測（A） | 是 |  |

欄位單位注意：
- `RATE.ADes`：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝−accel_target_ned_mss.z），但 LogStructure.h:202 的 FMTU mult 是 'B'（×0.01）⇒ 依 FMTU 換算會錯 100 倍；本工具不套 FMTU mult。
- `RATE.A`：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)），FMTU mult 同樣是 'B'。
- `RATE.ROut`：＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41），馬達混控前的正規化 roll 輸入，無單位。
- `PIQR.Tar`：rate PID 的輸入是 rad/s（AC_AttitudeControl_Multi.cpp:473 update_all(ang_vel_body.x, gyro_rads.x, …)）；FMTU 沒標單位。

<details><summary>message 普查（筆數、速率、欄位單位）</summary>

| message | 筆數 | 速率 Hz | 欄位（單位） |
|---|---|---|---|
| ARM | 1 |  | TimeUS(s×1e-06), ArmState, ArmChecks, Forced, Method |
| ATT | 590 | 20.0 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), AEKF |
| BAT | 295 | 10.0 | TimeUS(s×1e-06), Inst(instance), Volt(V), VoltR(V), Curr(A), CurrTot, EnrgTot, Temp, Res, RemPct, H, SH |
| FMT | 24 |  | Type, Length, Name, Format, Columns |
| FMTU | 23 |  | TimeUS(s×1e-06), FmtType, UnitIds, MultIds |
| MODE | 1 |  | TimeUS(s×1e-06), Mode, ModeNum, Rsn |
| MSG | 1 |  | TimeUS(s×1e-06), ID, Seq, Message |
| MULT | 5 |  | TimeUS(s×1e-06), Id, Mult |
| PARM | 10 |  | TimeUS(s×1e-06), Name, Value, Default |
| PIQA | 1475 | 50.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQP | 1475 | 50.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQR | 1475 | 50.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQY | 1475 | 50.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| QTUN | 295 | 10.0 | TimeUS(s×1e-06), ThI, ABst, ThO, ThH, DAlt(m), Alt(m), BAlt(m), DCRt(m/s×0.01), CRt(m/s×0.01), TMix, Trn, Ast |
| RATE | 5901 | 200.0 | TimeUS(s×1e-06), RDes(deg/s), R(deg/s), ROut, PDes(deg/s), P(deg/s), POut, YDes(deg/s), Y(deg/s), YOut, ADes(m/s/s×0.01), A(m/s/s×0.01), AOut, AOutSlew |
| RCOU | 295 | 10.0 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| STAT | 148 | 5.0 | TimeUS(s×1e-06), isFlying, isFlyProb, Armed, Safety, Crash, Still, Stage, Hit, Sup |
| UNIT | 13 |  | TimeUS(s×1e-06), Id, Label |
| VER | 1 |  | TimeUS(s×1e-06), BT, BST, Maj, Min, Pat, FWT, GH, FWS, APJ, BU, FV, IMI, ICI |
| VIBE | 738 | 25.0 | TimeUS(s×1e-06), IMU(instance), VibeX(m/s/s), VibeY(m/s/s), VibeZ(m/s/s), Clip |
| XKF4 | 738 | 25.0 | TimeUS(s×1e-06), C(instance), SV, SP, SH, SM, SVT, errRP(m), OFN(m), OFE, FS, TS, SS, GPS, PI |

</details>
