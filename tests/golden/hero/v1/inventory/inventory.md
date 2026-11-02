# 資料盤點

| 檔案 | 類型 | 大小 | sha256（前 12） | 摘要 |
|---|---|---|---|---|
| `2026-10-26 15-32-54.bin` | dataflash_bin | 20755925 | `d1d9c093abce` | ArduPlane V4.6.3 (3fc7011a)；278 s；72 種 message；模式 3 次切換 |
| `hero.param` | param | 22580 | `a83fdc08ecab` | 1264 個參數（mp） |

## 2026-10-26 15-32-54.bin

- 韌體：ArduPlane V4.6.3 (3fc7011a)（來源 VER；**未查證版本**：模式編號、欄位單位與參數名都要另行確認）
- 時間：[62.180108, 339.929911]；Log 內參數 1264 個；飛行中參數變更 54 筆
- 讀取前後 sha256 相同：True
- 模式序列：62.9s QSTABILIZE（編號依 874611a，未驗證）、104.0s QHOVER（編號依 874611a，未驗證）、130.8s QLOITER（編號依 874611a，未驗證）

| 分析 | 可做 | 缺什麼 |
|---|---|---|
| 模式與事件切段 | 是 |  |
| VTOL rate 追蹤（C） | 是 |  |
| VTOL PID 各項與 LIMIT 旗標（C） | 是 |  |
| VTOL 姿態（D） | 是 |  |
| VTOL 垂直（E） | 是 |  |
| VTOL 水平（F） | 是 |  |
| 振動（A） | 是 |  |
| 陀螺頻譜（B，需 batch sampler 或 raw IMU） | 否 | ISBH（有格式但 0 筆）；ISBD（有格式但 0 筆）；只有一般 IMU（每個實例約 152 Hz，共 3 個實例），不足以評估完整陀螺頻譜 |
| 馬達輸出與限制（A／E） | 是 |  |
| 電池與壓降（A） | 否 | BAT（有格式但 0 筆） |
| 轉換（H） | 是 |  |
| 估測（A） | 是 |  |

欄位單位注意：
- `RATE.ADes`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝−accel_target_ned_mss.z），但 LogStructure.h:202 的 FMTU mult 是 'B'（×0.01）⇒ 依 FMTU 換算會錯 100 倍；本工具不套 FMTU mult。）；本 Log 的版本未查證，單位未驗證。
- `RATE.A`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)），FMTU mult 同樣是 'B'。）；本 Log 的版本未查證，單位未驗證。
- `RATE.ROut`：此欄位的單位依韌體版本而定（874611a 的說明：＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41），馬達混控前的正規化 roll 輸入，無單位。）；本 Log 的版本未查證，單位未驗證。
- `PIQR.Tar`：此欄位的單位依韌體版本而定（874611a 的說明：rate PID 的輸入是 rad/s（AC_AttitudeControl_Multi.cpp:473 update_all(ang_vel_body.x, gyro_rads.x, …)）；FMTU 沒標單位。）；本 Log 的版本未查證，單位未驗證。

<details><summary>message 普查（筆數、速率、欄位單位）</summary>

| message | 筆數 | 速率 Hz | 欄位（單位） |
|---|---|---|---|
| AETR | 5285 | 19.0 | TimeUS(s×1e-06), Ail, Elev, Thr, Rudd, Flap, Steer, SS |
| AHR2 | 5285 | 19.0 | TimeUS(s×1e-06), Roll(deg×0.01), Pitch(deg×0.01), Yaw(degheading×0.01), Alt(m), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Q1, Q2, Q3, Q4 |
| ANG | 36278 | 138.1 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), Dt(s) |
| AOA | 2114 | 7.6 | TimeUS(s×1e-06), AOA(deg), SSA(deg) |
| ARM | 3 | 0.0 | TimeUS(s×1e-06), ArmState, ArmChecks, Forced, Method |
| ARSP | 2114 | 7.6 | TimeUS(s×1e-06), I(instance), Airspeed(m/s), DiffPress(Pa), Temp(degC×0.01), RawPress(Pa), Offset(Pa), U, H, Hp, TR, Pri |
| ATT | 5285 | 19.0 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), AEKF |
| BARO | 4228 | 15.2（2 實例，每實例 7.6） | TimeUS(s×1e-06), I(instance), Alt(m), AltAMSL(m), Press(Pa), Temp(degC×0.01), CRt(m/s), SMS(s×0.001), Offset(m), GndTemp(degC), Health |
| CAND | 1 |  | TimeUS(s×1e-06), Driver, NodeId(instance), UID1, UID2, Name, Major, Minor, Version |
| CANS | 211 | 0.8 | TimeUS(s×1e-06), I(instance), T, Trq, Trej, Tov, Tto, Tab, R, Rov, Rer, Bo, Etx, Stx, Ftx |
| CTRL | 1734 | 6.6 | TimeUS(s×1e-06), RMSRollP(UNKNOWN), RMSRollD(UNKNOWN), RMSPitchP(UNKNOWN), RMSPitchD(UNKNOWN), RMSYaw(UNKNOWN) |
| CTUN | 5285 | 19.0 | TimeUS(s×1e-06), NavRoll(deg×0.01), Roll(deg×0.01), NavPitch(deg×0.01), Pitch(deg×0.01), ThO, RdO, ThD, As(m/s), AsT, SAs(m/s), E2T, GU(m/s×0.01) |
| DCM | 2113 | 7.6 | TimeUS(s×1e-06), Roll(deg), Pitch(deg), Yaw(deg), ErrRP(deg), ErrYaw(degheading), VWN(m/s), VWE(m/s), VWD(m/s) |
| DSF | 207 | 0.7 | TimeUS(s×1e-06), Dp, Blk, Bytes(B), FMn, FMx, FAv |
| EAHR | 2113 | 7.6 | TimeUS(s×1e-06), Roll(deg), Pitch(deg), Yaw(deg), VN(m/s), VE(m/s), VD(m/s), Lat(deglatitude×1e-07), Lon(deglongitude×1e-07), Alt(m), Flg |
| EV | 5 | 0.0 | TimeUS(s×1e-06), Id |
| FILE | 1390 |  | FileName, Offset, Length, Data |
| FMT | 185 |  | Type, Length(B), Name, Format, Columns |
| FMTU | 216 | 67.2 | TimeUS(s×1e-06), FmtType, UnitIds, MultIds |
| GPA | 1057 | 3.8 | TimeUS(s×1e-06), I(instance), VDop, HAcc(m×0.01), VAcc(m×0.01), SAcc(m/s×0.01), YAcc(deg), VV, SMS(s×0.001), Delta(s×0.001), AEl(m×0.01), RTCMFU, RTCMFD |
| GPS | 1057 | 3.8 | TimeUS(s×1e-06), I(instance), Status, GMS(s×0.001), GWk, NSats(satellites), HDop, Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m×0.01), Spd(m/s), GCrs(degheading), VZ(m/s), Yaw(degheading), U |
| IMU | 126834 | 456.6（3 實例，每實例 152.2） | TimeUS(s×1e-06), I(instance), GyrX(rad/s), GyrY(rad/s), GyrZ(rad/s), AccX(m/s/s), AccY(m/s/s), AccZ(m/s/s), EG, EA, T(degC), GH, AH, GHz(Hz), AHz(Hz) |
| IOMC | 201 | 0.7 | TimeUS(s×1e-06), RSErr(UNKNOWN), Mem(UNKNOWN), TS(UNKNOWN), NPkt(UNKNOWN), Nerr(UNKNOWN), Nerr2(UNKNOWN), NDel(UNKNOWN) |
| MAG | 6342 | 22.8（3 實例，每實例 7.6） | TimeUS(s×1e-06), I(instance), MagX(Gauss×0.001), MagY(Gauss×0.001), MagZ(Gauss×0.001), OfsX(Gauss×0.001), OfsY(Gauss×0.001), OfsZ(Gauss×0.001), MOX(Gauss×0.001), MOY(Gauss×0.001), MOZ(Gauss×0.001), Health, S(s×1e-06) |
| MAV | 630 | 2.3（3 實例，每實例 0.8） | TimeUS(s×1e-06), chan(instance), txp, rxp, rxdp, flags, ss(s×0.001), tf |
| MCU | 2114 | 7.6 | TimeUS(s×1e-06), MTemp(degC), MVolt(V), MVmin(V), MVmax(V) |
| MODE | 3 | 0.0 | TimeUS(s×1e-06), Mode, ModeNum, Rsn |
| MOTB | 1734 | 6.6 | TimeUS(s×1e-06), LiftMax, BatVolt, ThLimit, ThrAvMx, ThrOut, FailFlags |
| MSG | 15 | 0.1 | TimeUS(s×1e-06), Message |
| MULT | 15 | 274509.8 | TimeUS(s×1e-06), Id, Mult |
| NTUN | 5285 | 19.0 | TimeUS(s×1e-06), Dist(m), TBrg(deg×0.01), NavBrg(deg×0.01), AltE(m×0.01), XT(m), XTi(m×0.01), AsE(m/s), TLat(deglatitude×1e-07), TLng(deglongitude×1e-07), TAW(m), TAT(m), TAsp(m/s) |
| ORGN | 14 | 0.0（2 實例，每實例 0.0） | TimeUS(s×1e-06), Type(instance), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m×0.01) |
| PARM | 1319 | 3.7 | TimeUS(s×1e-06), Name, Value, Default |
| PIDE | 3571 | 17.1 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDN | 3571 | 17.1 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDP | 5285 | 19.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDR | 5285 | 19.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDY | 5285 | 19.0 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQA | 4540 | 17.3 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQP | 4540 | 17.3 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQR | 4540 | 17.3 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIQY | 4540 | 17.3 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PM | 42 | 0.1 | TimeUS(s×1e-06), LR(Hz), NLon, NL, MaxT, Mem(B), Load(%×0.1), ErrL, InE, ErC, SPIC, I2CC, I2CI, Ex(s×1e-06), R(s×1e-06) |
| POS | 5285 | 19.0 | TimeUS(s×1e-06), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m), RelHomeAlt(m), RelOriginAlt(m) |
| POWR | 2114 | 7.6 | TimeUS(s×1e-06), Vcc(V), VServo(V), Flags, AccFlags, Safety |
| PSCD | 3057 | 14.0 | TimeUS(s×1e-06), DPD(m), TPD(m), PD(m), DVD(m/s), TVD(m/s), VD(m/s), DAD(m/s/s), TAD(m/s/s), AD(m/s/s) |
| PSCE | 2542 | 13.1 | TimeUS(s×1e-06), DPE(m), TPE(m), PE(m), DVE(m/s), TVE(m/s), VE(m/s), DAE(m/s/s), TAE(m/s/s), AE(m/s/s) |
| PSCN | 2542 | 13.1 | TimeUS(s×1e-06), DPN(m), TPN(m), PN(m), DVN(m/s), TVN(m/s), VN(m/s), DAN(m/s/s), TAN(m/s/s), AN(m/s/s) |
| QTUN | 4110 | 15.6 | TimeUS(s×1e-06), ThI, ABst, ThO, ThH, DAlt(m), Alt(m), BAlt(m), DCRt(m/s), CRt(m/s), TMix, Trn, Ast |
| RATE | 36278 | 138.1 | TimeUS(s×1e-06), RDes(deg/s), R(deg/s), ROut, PDes(deg/s), P(deg/s), POut, YDes(deg/s), Y(deg/s), YOut, ADes(m/s/s×0.01), A(m/s/s×0.01), AOut, AOutSlew |
| RCI2 | 5285 | 19.0 | TimeUS(s×1e-06), C15(us), C16(us), OMask, Flags |
| RCIN | 5285 | 19.0 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| RCO2 | 5285 | 19.0 | TimeUS(s×1e-06), C15(us), C16(us), C17(us), C18(us) |
| RCOU | 5285 | 19.0 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| STAK | 2086 | 7.5（24 實例，每實例 0.3） | TimeUS(s×1e-06), Id(instance), Pri, Total, Free, Name |
| STAT | 1057 | 3.8 | TimeUS(s×1e-06), isFlying, isFlyProb, Armed, Safety, Crash, Still, Stage, Hit |
| UART | 630 | 2.3（3 實例，每實例 0.8） | TimeUS(s×1e-06), I(instance), Tx(B/s), Rx(B/s) |
| UNIT | 37 | 143426.3 | TimeUS(s×1e-06), Id, Label |
| VER | 1 |  | TimeUS(s×1e-06), BT, BST, Maj, Min, Pat, FWT, GH, FWS, APJ, BU, FV |
| VIBE | 15855 | 57.1（3 實例，每實例 19.0） | TimeUS(s×1e-06), IMU(instance), VibeX(m/s/s), VibeY(m/s/s), VibeZ(m/s/s), Clip |
| XKF1 | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), Roll(deg×0.01), Pitch(deg×0.01), Yaw(degheading×0.01), VN(m/s), VE(m/s), VD(m/s), dPD(m/s), PN(m), PE(m), PD(m), GX(deg/s×0.01), GY(deg/s×0.01), GZ(deg/s×0.01), OH(m×0.01) |
| XKF2 | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), AX, AY, AZ, VWN(m/s×0.01), VWE(m/s×0.01), MN(Gauss×0.001), ME(Gauss×0.001), MD(Gauss×0.001), MX(Gauss×0.001), MY(Gauss×0.001), MZ(Gauss×0.001), IDX(m/s/s), IDY(m/s/s), IS(rad) |
| XKF3 | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), IVN(m/s×0.01), IVE(m/s×0.01), IVD(m/s×0.01), IPN(m×0.01), IPE(m×0.01), IPD(m×0.01), IMX(Gauss×0.001), IMY(Gauss×0.001), IMZ(Gauss×0.001), IYAW(deg×0.01), IVT(UNKNOWN×0.01), RErr, ErSc |
| XKF4 | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), SV, SP, SH, SM, SVT, errRP, OFN(m), OFE(m), FS, TS, SS, GPS, PI |
| XKF5 | 5285 | 19.0 | TimeUS(s×1e-06), C(instance), NI, FIX, FIY, AFI, HAGL(m×0.01), offset(UNKNOWN×0.01), RI(UNKNOWN×0.01), rng(UNKNOWN×0.01), Herr(m×0.01), eAng(rad), eVel(m/s), ePos(m) |
| XKFS | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), MI, BI, GI, AI, SS, GPS_GTA, GPS_CHK_WAIT, MAG_FUSION |
| XKQ | 10570 | 38.1（2 實例，每實例 19.0） | TimeUS(s×1e-06), C(instance), Q1(UNKNOWN), Q2(UNKNOWN), Q3(UNKNOWN), Q4(UNKNOWN) |
| XKT | 84 | 0.3（2 實例，每實例 0.2） | TimeUS(s×1e-06), C(instance), Cnt(s), IMUMin(s), IMUMax(s), EKFMin(s), EKFMax(s), AngMin(s), AngMax(s), VMin(s), VMax(s) |
| XKV1 | 407 | 1.5 | TimeUS(s×1e-06), C(instance), V00, V01, V02, V03, V04, V05, V06, V07, V08, V09, V10, V11 |
| XKV2 | 407 | 1.5 | TimeUS(s×1e-06), C(instance), V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23 |
| XKY0 | 8436 | 32.9（2 實例，每實例 16.4） | TimeUS(s×1e-06), C(instance), YC(degheading), YCS(deg), Y0(degheading), Y1(degheading), Y2(degheading), Y3(degheading), Y4(degheading), W0, W1, W2, W3, W4 |
| XKY1 | 8436 | 32.9（2 實例，每實例 16.4） | TimeUS(s×1e-06), C(instance), IVN0(m/s), IVN1(m/s), IVN2(m/s), IVN3(m/s), IVN4(m/s), IVE0(m/s), IVE1(m/s), IVE2(m/s), IVE3(m/s), IVE4(m/s) |

</details>
