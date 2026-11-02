# 懸停的持續補償：syn_trunc_mid.BIN

- sha256：`d754e2a0f07c664464258479e0068e076dbcf4382d9cd3dc6612f250c37677ef`
- 韌體：ArduPlane V4.8.0-dev (874611aa)
- 馬達通道（SERVOn_FUNCTION；874611a libraries/SRV_Channel/SRV_Channel.h:82-129（33–40＝Motor1–8、82–85＝Motor9–12））：Motor1＝RCOU.C9、Motor2＝RCOU.C10、Motor3＝RCOU.C11、Motor4＝RCOU.C12
- 幾何：{'Q_FRAME_CLASS': 1.0, 'Q_FRAME_TYPE': 1.0, 'quad_x': True}；874611a libraries/AP_Motors/AP_MotorsMatrix.cpp:592-602
- **這份只量「有多不對稱」，不判定原因**（重心、馬達／槳／ESC 效率、安裝角都會造成同樣的圖樣）。


| 區段 | 時間 s | M1 | M2 | M3 | M4 | 前−後 µs | 右−左 µs | CCW−CW µs | 最大−最小 µs | roll I | pitch I | yaw I | YOut 均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| steady_hover | 15.0–24.8 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |
| VTOL 區段：QSTABILIZE | 15.0–39.4 | 1450 | 1500 | 1400 | 1650 | -150 | 100 | -50 | 250 | 0.002 | 0.002 | 0.002 | 0.000 |

steady_hover 合計（1 段，共 10 s，依長度加權）：前−後 -150 µs、右−左 100 µs、CCW−CW -50 µs、最大−最小 250 µs；roll／pitch／yaw I 平均 0.002／0.002／0.002；`RATE.YOut` 均值 0.000。

註：`RATE.YOut` 的官方判讀（無風、無桿量懸停時超過 0.1 要修機構）見 `pid_advisor/knowledge/official_docs_notes.md` §2 Step 8；只有「無風、無桿量」的懸停才適用，打桿或有風的區段只能當參考。
