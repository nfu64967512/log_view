# 懸停的持續補償：output\00000124.BIN

- sha256：`23817f07b8dfe28e359d31efa581af415b6d055b4bc6d2557441b41eaca012f9`
- 韌體：ArduCopter V4.6.1 (57591cb8)
- 馬達通道（SERVOn_FUNCTION；874611a libraries/SRV_Channel/SRV_Channel.h:82-129（33–40＝Motor1–8、82–85＝Motor9–12））：Motor1＝RCOU.C1、Motor2＝RCOU.C2、Motor3＝RCOU.C3、Motor4＝RCOU.C4、Motor5＝RCOU.C5、Motor6＝RCOU.C6
- 幾何：{'Q_FRAME_CLASS': None, 'Q_FRAME_TYPE': None, 'quad_x': False}；874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:592-602
- **這份只量「有多不對稱」，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。

- 限制：不是 Quad／X（Q_FRAME_CLASS／Q_FRAME_TYPE 不是 1／1）：只給逐顆輸出，不算前後左右與旋向差異

| 區段 | 時間 s | M1 | M2 | M3 | M4 | 前−後 µs | 右−左 µs | CCW−CW µs | 最大−最小 µs | roll I | pitch I | yaw I | YOut 均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VTOL 區段：FBWA（VTOL 段 1） | 8.3–343.4 | 1100 | 1100 | 1100 | 1100 | — | — | — | — | — | — | — | 0.000 |
| VTOL 區段：FBWA（VTOL 段 1） #2 | 343.4–881.3 | 1287 | 1274 | 1299 | 1261 | — | — | — | — | — | — | — | -0.012 |
| VTOL 區段：FBWA（VTOL 段 1） #3 | 881.3–1298.0 | 1450 | 1411 | 1442 | 1419 | — | — | — | — | — | — | — | -0.011 |

註：`RATE.YOut` 的官方判讀（無風、無桿量懸停時超過 0.1 要修機構）見 `pid_advisor/knowledge/official_docs_notes.md` §2 Step 8；只有「無風、無桿量」的懸停才適用，打桿或有風的區段只能當參考。
