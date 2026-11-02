# 資料盤點

| 檔案 | 類型 | 大小 | sha256（前 12） | 摘要 |
|---|---|---|---|---|
| `00000124.BIN` | dataflash_bin | 382394368 | `23817f07b8df` | ArduCopter V4.6.1 (57591cb8)；1290 s；83 種 message；模式 4 次切換 |

## 00000124.BIN

- 韌體：ArduCopter V4.6.1 (57591cb8)（來源 VER；**未查證版本**：模式編號、欄位單位與參數名都要另行確認）
- 時間：[8.124047, 1297.979041]；Log 內參數 1154 個；飛行中參數變更 70 筆
- 讀取前後 sha256 相同：True
- 模式序列：8.2s MANUAL?（非 ArduPlane，編號對照不適用）、8.3s FBWA?（非 ArduPlane，編號對照不適用）、343.4s FBWA?（非 ArduPlane，編號對照不適用）、881.3s FBWA?（非 ArduPlane，編號對照不適用）

| 分析 | 可做 | 缺什麼 |
|---|---|---|
| 模式與事件切段 | 否 | STAT（沒有） |
| VTOL rate 追蹤（C） | 是 |  |
| VTOL PID 各項與 LIMIT 旗標（C） | 否 | PIQR（沒有）；PIQP（沒有）；PIQY（沒有） |
| VTOL 姿態（D） | 是 |  |
| VTOL 垂直（E） | 否 | QTUN（沒有）；PIQA（沒有） |
| VTOL 水平（F） | 是 |  |
| 振動（A） | 是 |  |
| 陀螺頻譜（B，需 batch sampler 或 raw IMU） | 是 |  |
| 馬達輸出與限制（A／E） | 是 |  |
| 電池與壓降（A） | 是 |  |
| 轉換（H） | 否 | QTUN（沒有）；ARSP（有格式但 0 筆） |
| 估測（A） | 是 |  |

欄位單位注意：
- `RATE.ADes`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:48 control_accel＝−accel_target_ned_mss.z），但 LogStructure.h:202 的 FMTU mult 是 'B'（×0.01）⇒ 依 FMTU 換算會錯 100 倍；本工具不套 FMTU mult。）；本 Log 的版本未查證，單位未驗證。
- `RATE.A`：此欄位的單位依韌體版本而定（874611a 的說明：實際寫入 m/s²（AC_AttitudeControl_Logging.cpp:49 accel＝−(accel_ef.z＋GRAVITY_MSS)），FMTU mult 同樣是 'B'。）；本 Log 的版本未查證，單位未驗證。
- `RATE.ROut`：此欄位的單位依韌體版本而定（874611a 的說明：＝_motors.get_roll()＋get_roll_ff()（AC_AttitudeControl_Logging.cpp:41），馬達混控前的正規化 roll 輸入，無單位。）；本 Log 的版本未查證，單位未驗證。

<details><summary>message 普查（筆數、速率、欄位單位）</summary>

| message | 筆數 | 速率 Hz | 欄位（單位） |
|---|---|---|---|
| AHR2 | 31927 | 24.8 | TimeUS(s×1e-06), Roll(deg×0.01), Pitch(deg×0.01), Yaw(degheading×0.01), Alt(m), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Q1, Q2, Q3, Q4 |
| ANG | 511578 | 396.6 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), Dt(s) |
| ARM | 4 | 0.0 | TimeUS(s×1e-06), ArmState, ArmChecks, Forced, Method |
| ATT | 12783 | 9.9 | TimeUS(s×1e-06), DesRoll(deg), Roll(deg), DesPitch(deg), Pitch(deg), DesYaw(degheading), Yaw(degheading), AEKF |
| AUXF | 12 | 0.0（2 實例，每實例 0.0） | TimeUS(s×1e-06), function(instance), pos, source, result |
| BARO | 25576 | 19.8（2 實例，每實例 9.9） | TimeUS(s×1e-06), I(instance), Alt(m), AltAMSL(m), Press(Pa), Temp(degC×0.01), CRt(m/s), SMS(s×0.001), Offset(m), GndTemp(degC), Health |
| BAT | 12788 | 9.9 | TimeUS(s×1e-06), Inst(instance), Volt(V), VoltR(V), Curr(A), CurrTot(Ah×0.001), EnrgTot(W.h), Temp(degC), Res(Ohm), RemPct(%), H, SH(%) |
| CAND | 1 |  | TimeUS(s×1e-06), Driver, NodeId(instance), UID1, UID2, Name, Major, Minor, Version |
| CANS | 1283 | 1.0 | TimeUS(s×1e-06), I(instance), T, Trq, Trej, Tov, Tto, Tab, R, Rov, Rer, Bo, Etx, Stx, Ftx |
| CMD | 36 | 12787.7 | TimeUS(s×1e-06), CTot, CNum, CId, Prm1, Prm2, Prm3, Prm4, Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m), Frame |
| CTRL | 12783 | 9.9 | TimeUS(s×1e-06), RMSRollP(UNKNOWN), RMSRollD(UNKNOWN), RMSPitchP(UNKNOWN), RMSPitchD(UNKNOWN), RMSYaw(UNKNOWN) |
| CTUN | 12788 | 9.9 | TimeUS(s×1e-06), ThI, ABst, ThO, ThH, DAlt(m), Alt(m), BAlt(m×0.01), DSAlt(m), SAlt(m), TAlt(m), DCRt(m/s×0.01), CRt(m/s×0.01) |
| D32 | 2 | 0.0 | TimeUS(s×1e-06), Id, Value |
| DCM | 12786 | 9.9 | TimeUS(s×1e-06), Roll(deg), Pitch(deg), Yaw(deg), ErrRP(deg), ErrYaw(degheading), VWN(m/s), VWE(m/s), VWD(m/s) |
| DSF | 1273 | 1.0 | TimeUS(s×1e-06), Dp, Blk, Bytes(B), FMn, FMx, FAv |
| DU32 | 1289 | 1.0 | TimeUS(s×1e-06), Id, Value |
| EAHR | 12786 | 9.9 | TimeUS(s×1e-06), Roll(deg), Pitch(deg), Yaw(deg), VN(m/s), VE(m/s), VD(m/s), Lat(deglatitude×1e-07), Lon(deglongitude×1e-07), Alt(m), Flg |
| ERR | 14 | 0.0 | TimeUS(s×1e-06), Subsys, ECode |
| EV | 26 | 0.0 | TimeUS(s×1e-06), Id |
| FILE | 3181 |  | FileName, Offset, Length, Data |
| FMT | 188 |  | Type, Length(B), Name, Format, Columns |
| FMTU | 198 | 0.5 | TimeUS(s×1e-06), FmtType, UnitIds, MultIds |
| FNCE | 7 | 2594.0 | TimeUS(s×1e-06), Tot, Seq, Type, Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Count, Radius(m) |
| GPA | 6393 | 5.0 | TimeUS(s×1e-06), I(instance), VDop, HAcc(m×0.01), VAcc(m×0.01), SAcc(m/s×0.01), YAcc(deg), VV, SMS(s×0.001), Delta(s×0.001), AEl(m×0.01), RTCMFU, RTCMFD |
| GPS | 6393 | 5.0 | TimeUS(s×1e-06), I(instance), Status, GMS(s×0.001), GWk, NSats(satellites), HDop, Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m×0.01), Spd(m/s), GCrs(degheading), VZ(m/s), Yaw(degheading), U |
| HEAT | 1277 | 1.0 | TimeUS(s×1e-06), Temp(UNKNOWN), Targ(UNKNOWN), P(UNKNOWN), I(UNKNOWN), Out(UNKNOWN) |
| IMU | 1534568 | 1189.7（3 實例，每實例 396.6） | TimeUS(s×1e-06), I(instance), GyrX(rad/s), GyrY(rad/s), GyrZ(rad/s), AccX(m/s/s), AccY(m/s/s), AccZ(m/s/s), EG, EA, T(degC), GH, AH, GHz(Hz), AHz(Hz) |
| IOMC | 1220 | 0.9 | TimeUS(s×1e-06), RSErr(UNKNOWN), Mem(UNKNOWN), TS(UNKNOWN), NPkt(UNKNOWN), Nerr(UNKNOWN), Nerr2(UNKNOWN), NDel(UNKNOWN) |
| ISBD | 63966 | 49.6 | TimeUS(s×1e-06), N, seqno, x(m/s/s), y(m/s/s), z(m/s/s) |
| ISBH | 1999 | 1.5 | TimeUS(s×1e-06), N, type, instance, mul, smp_cnt, SampleUS(s×1e-06), smp_rate(Hz) |
| LDET | 312 | 0.3 | TimeUS(s×1e-06), Flags, Count |
| MAG | 25578 | 19.8（2 實例，每實例 9.9） | TimeUS(s×1e-06), I(instance), MagX(Gauss×0.001), MagY(Gauss×0.001), MagZ(Gauss×0.001), OfsX(Gauss×0.001), OfsY(Gauss×0.001), OfsZ(Gauss×0.001), MOX(Gauss×0.001), MOY(Gauss×0.001), MOZ(Gauss×0.001), Health, S(s×1e-06) |
| MAV | 3727 | 2.9（3 實例，每實例 1.0） | TimeUS(s×1e-06), chan(instance), txp, rxp, rxdp, flags, ss(s×0.001), tf |
| MAVC | 616 | 0.5 | TimeUS(s×1e-06), TS, TC, SS, SC, Fr, Cmd, P1, P2, P3, P4, X, Y, Z, Res, WL |
| MCU | 12788 | 9.9 | TimeUS(s×1e-06), MTemp(degC), MVolt(V), MVmin(V), MVmax(V) |
| MODE | 4 | 0.0 | TimeUS(s×1e-06), Mode, ModeNum, Rsn |
| MOTB | 12783 | 9.9 | TimeUS(s×1e-06), LiftMax, BatVolt, ThLimit, ThrAvMx, ThrOut, FailFlags |
| MSG | 356 | 0.3 | TimeUS(s×1e-06), Message |
| MULT | 15 | 164705.9 | TimeUS(s×1e-06), Id, Mult |
| ORGN | 6 | 0.0（2 實例，每實例 0.0） | TimeUS(s×1e-06), Type(instance), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m×0.01) |
| PARM | 1231 | 1.0 | TimeUS(s×1e-06), Name, Value, Default |
| PIDA | 511547 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDE | 511461 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDN | 511465 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDP | 511557 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDR | 511563 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PIDY | 511553 | 396.6 | TimeUS(s×1e-06), Tar, Act, Err, P, I, D, FF, DFF, Dmod, SRate, Flags |
| PM | 128 | 0.1 | TimeUS(s×1e-06), LR(Hz), NLon, NL, MaxT, Mem(B), Load(%×0.1), ErrL, InE, ErC, SPIC, I2CC, I2CI, Ex(s×1e-06), R(s×1e-06) |
| POS | 30665 | 24.2 | TimeUS(s×1e-06), Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Alt(m), RelHomeAlt(m), RelOriginAlt(m) |
| POWR | 12788 | 9.9 | TimeUS(s×1e-06), Vcc(V), VServo(V), Flags, AccFlags, Safety |
| PSCD | 12781 | 9.9 | TimeUS(s×1e-06), DPD(m), TPD(m), PD(m), DVD(m/s), TVD(m/s), VD(m/s), DAD(m/s/s), TAD(m/s/s), AD(m/s/s) |
| PSCE | 12781 | 9.9 | TimeUS(s×1e-06), DPE(m), TPE(m), PE(m), DVE(m/s), TVE(m/s), VE(m/s), DAE(m/s/s), TAE(m/s/s), AE(m/s/s) |
| PSCN | 12781 | 9.9 | TimeUS(s×1e-06), DPN(m), TPN(m), PN(m), DVN(m/s), TVN(m/s), VN(m/s), DAN(m/s/s), TAN(m/s/s), AN(m/s/s) |
| RATE | 511569 | 396.6 | TimeUS(s×1e-06), RDes(deg/s), R(deg/s), ROut, PDes(deg/s), P(deg/s), POut, YDes(deg/s), Y(deg/s), YOut, ADes(m/s/s×0.01), A(m/s/s×0.01), AOut, AOutSlew |
| RCI2 | 12794 | 9.9 | TimeUS(s×1e-06), C15(us), C16(us), OMask, Flags |
| RCIN | 12794 | 9.9 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| RCO2 | 12783 | 9.9 | TimeUS(s×1e-06), C15(us), C16(us), C17(us), C18(us) |
| RCOU | 12783 | 9.9 | TimeUS(s×1e-06), C1(us), C2(us), C3(us), C4(us), C5(us), C6(us), C7(us), C8(us), C9(us), C10(us), C11(us), C12(us), C13(us), C14(us) |
| RELY | 5 | 0.0 | TimeUS(s×1e-06), Instance(instance), State |
| SRTL | 295 | 0.2 | TimeUS(s×1e-06), Active, NumPts, MaxPts, Action, N(m), E(m), D(m) |
| STAK | 12265 | 9.5（26 實例，每實例 0.4） | TimeUS(s×1e-06), Id(instance), Pri, Total, Free, Name |
| SURF | 51163 | 39.7（2 實例，每實例 19.8） | TimeUS(s×1e-06), I(instance), St, D(m), FD(m), TO(m) |
| TERR | 1227 | 1.0 | TimeUS(s×1e-06), Status, Lat(deglatitude×1e-07), Lng(deglongitude×1e-07), Spacing, TerrH(m), CHeight(m), Pending, Loaded, ROfs(m) |
| TSYN | 94 | 0.1 | TimeUS(s×1e-06), SysID, RTT(s×1e-06) |
| UART | 6395 | 5.0（5 實例，每實例 1.0） | TimeUS(s×1e-06), I(instance), Tx(B/s), Rx(B/s) |
| UNIT | 37 | 20905.9 | TimeUS(s×1e-06), Id, Label |
| VER | 1 |  | TimeUS(s×1e-06), BT, BST, Maj, Min, Pat, FWT, GH, FWS, APJ, BU, FV |
| VIBE | 38349 | 29.7（3 實例，每實例 9.9） | TimeUS(s×1e-06), IMU(instance), VibeX(m/s/s), VibeY(m/s/s), VibeZ(m/s/s), Clip |
| VISP | 33846 | 28.8 | TimeUS(s×1e-06), RTimeUS(s×1e-06), CTimeMS(s×0.001), PX(m), PY(m), PZ(m), R(deg), P(deg), Y(degheading), PErr(m), AErr(deg), Rst, Ign, Q(%) |
| VISV | 33845 | 28.8 | TimeUS(s×1e-06), RTimeUS(s×1e-06), CTimeMS(s×0.001), VX(m/s), VY(m/s), VZ(m/s), VErr(m/s), Rst, Ign, Q(%) |
| VSTB | 511593 | 396.6 | TimeUS(s×1e-06), GyrX(rad/s), GyrY(rad/s), GyrZ(rad/s), AccX(m/s/s), AccY(m/s/s), AccZ(m/s/s), Q1, Q2, Q3, Q4 |
| XKF1 | 95874 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), Roll(deg×0.01), Pitch(deg×0.01), Yaw(degheading×0.01), VN(m/s), VE(m/s), VD(m/s), dPD(m/s), PN(m), PE(m), PD(m), GX(deg/s×0.01), GY(deg/s×0.01), GZ(deg/s×0.01), OH(m×0.01) |
| XKF2 | 95874 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), AX, AY, AZ, VWN(m/s×0.01), VWE(m/s×0.01), MN(Gauss×0.001), ME(Gauss×0.001), MD(Gauss×0.001), MX(Gauss×0.001), MY(Gauss×0.001), MZ(Gauss×0.001), IDX(m/s/s), IDY(m/s/s), IS(rad) |
| XKF3 | 95870 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), IVN(m/s×0.01), IVE(m/s×0.01), IVD(m/s×0.01), IPN(m×0.01), IPE(m×0.01), IPD(m×0.01), IMX(Gauss×0.001), IMY(Gauss×0.001), IMZ(Gauss×0.001), IYAW(deg×0.01), IVT(UNKNOWN×0.01), RErr, ErSc |
| XKF4 | 95879 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), SV, SP, SH, SM, SVT, errRP, OFN(m), OFE(m), FS, TS, SS, GPS, PI |
| XKF5 | 31960 | 24.8 | TimeUS(s×1e-06), C(instance), NI, FIX, FIY, AFI, HAGL(m×0.01), offset(UNKNOWN×0.01), RI(UNKNOWN×0.01), rng(UNKNOWN×0.01), Herr(m×0.01), eAng(rad), eVel(m/s), ePos(m) |
| XKFS | 95869 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), MI, BI, GI, AI, SS, GPS_GTA, GPS_CHK_WAIT, MAG_FUSION |
| XKQ | 95869 | 74.4（3 實例，每實例 24.8） | TimeUS(s×1e-06), C(instance), Q1(UNKNOWN), Q2(UNKNOWN), Q3(UNKNOWN), Q4(UNKNOWN) |
| XKT | 756 | 0.6（3 實例，每實例 0.2） | TimeUS(s×1e-06), C(instance), Cnt(s), IMUMin(s), IMUMax(s), EKFMin(s), EKFMax(s), AngMin(s), AngMax(s), VMin(s), VMax(s) |
| XKV1 | 2459 | 1.9 | TimeUS(s×1e-06), C(instance), V00, V01, V02, V03, V04, V05, V06, V07, V08, V09, V10, V11 |
| XKV2 | 2459 | 1.9 | TimeUS(s×1e-06), C(instance), V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23 |
| XKY0 | 39750 | 43.0（2 實例，每實例 21.5） | TimeUS(s×1e-06), C(instance), YC(degheading), YCS(deg), Y0(degheading), Y1(degheading), Y2(degheading), Y3(degheading), Y4(degheading), W0, W1, W2, W3, W4 |
| XKY1 | 39749 | 43.0（2 實例，每實例 21.5） | TimeUS(s×1e-06), C(instance), IVN0(m/s), IVN1(m/s), IVN2(m/s), IVN3(m/s), IVN4(m/s), IVE0(m/s), IVE1(m/s), IVE2(m/s), IVE3(m/s), IVE4(m/s) |

</details>
