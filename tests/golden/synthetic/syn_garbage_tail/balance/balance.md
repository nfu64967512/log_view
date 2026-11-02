# 懸停的持續補償：syn_garbage_tail.BIN

- sha256：`b8d9386e0b6f70196885d939aa2d0e5788f85600740a9bf2bdd322c154e0115c`
- 韌體：ArduPlane V4.8.0-dev (874611aa)
- 馬達通道（SERVOn_FUNCTION；874611a libraries/SRV_Channel/SRV_Channel.h:82-129（33–40＝Motor1–8、82–85＝Motor9–12））：Motor1＝RCOU.C9、Motor2＝RCOU.C10、Motor3＝RCOU.C11、Motor4＝RCOU.C12
- 幾何：{'Q_FRAME_CLASS': 1.0, 'Q_FRAME_TYPE': 1.0, 'quad_x': True}；874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:592-602
- **這份只量「有多不對稱」，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。


| 區段 | 時間 s | M1 | M2 | M3 | M4 | 前−後 µs | 右−左 µs | CCW−CW µs | 最大−最小 µs | roll I | pitch I | yaw I | YOut 均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| steady_hover | 15.0–24.8 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |
| steady_hover | 35.3–45.7 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |
| steady_hover | 48.4–65.0 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |
| VTOL 區段：QSTABILIZE | 15.0–40.0 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |
| VTOL 區段：QHOVER | 40.0–65.0 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |

steady_hover 合計（3 段，共 37 s，依長度加權）：前−後 -150 µs、右−左 100 µs、CCW−CW -50 µs、最大−最小 250 µs；roll／pitch／yaw I 平均 0.002／0.002／0.002；`RATE.YOut` 均值 0.000。

註：`RATE.YOut` 的官方判讀（無風、無桿量懸停時超過 0.1 要修機構）見 `pid_advisor/knowledge/official_docs_notes.md` §2 Step 8；只有「無風、無桿量」的懸停才適用，打桿或有風的區段只能當參考。
