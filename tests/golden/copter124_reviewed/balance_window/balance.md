# 懸停的持續補償：output\00000124.BIN

- sha256：`23817f07b8dfe28e359d31efa581af415b6d055b4bc6d2557441b41eaca012f9`
- 韌體：ArduCopter V4.6.1 (57591cb8)
- 機型：多旋翼 hexa X
- 馬達通道（SERVOn_FUNCTION；874611a libraries/SRV_Channel/SRV_Channel.h:82-129（33–40＝Motor1–8、82–85＝Motor9–12））：Motor1＝RCOU.C1、Motor2＝RCOU.C2、Motor3＝RCOU.C3、Motor4＝RCOU.C4、Motor5＝RCOU.C5、Motor6＝RCOU.C6
- 幾何：hexa X（FRAME_CLASS=2、FRAME_TYPE=1）；874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:581-603(quad +/X)、780-805(hexa +/X);馬達編號 = MotorDef 陣列索引 + 1
- **這份只量「有多不對稱」，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。

- 分群（依力臂符號）：前 M3、M5｜後 M4、M6｜右 M1、M4、M5｜左 M2、M3、M6｜CCW M2、M4、M5｜CW M1、M3、M6；M1、M2 在機身正側面，沒有俯仰力臂，不進「前−後」


| 區段 | 時間 s | M1 | M2 | M3 | M4 | M5 | M6 | 前−後 µs | 右−左 µs | CCW−CW µs | 最大−最小 µs | roll I | pitch I | yaw I | YOut 均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 指定區間 | 340.0–600.0 | 1451 | 1428 | 1473 | 1403 | 1446 | 1432 | 42 | -11 | -26 | 70 | 0.003 | 0.039 | -0.023 | -0.022 |

註：`RATE.YOut` 的官方判讀（無風、無桿量懸停時超過 0.1 要修機構）見 `pid_advisor/knowledge/official_docs_notes.md` §2 Step 8；只有「無風、無桿量」的懸停才適用，打桿或有風的區段只能當參考。
