"""「PID 調參」分頁(整合計畫第 5 節):常駐 header + 內層分頁(事件 / 調參 / 盤點…),骨架仿 ``ui.crash.CrashPanel``。

* ``panel.PidPanel``      分頁本體(``main_window.p_tune`` 是它的別名,代理 ``TuningPanel`` 的公開 API)
* ``header.PidHeader``    機型 / 韌體 / 模擬資料 chip、範圍選擇器、忙碌條、按鈕
* ``session.PidSession``  一份 log 的工作階段:重用 ``LogData.index``(不開第二份),**唯一**的相對 / 絕對時間轉換處
* ``worker``              背景工作的函式(J1 advisor-core:機型 → 盤點 → 事件切段);不含 Qt,**只在函式內**才匯入 ``pid_advisor``(匯入它要 1.65 s)
* ``pages.events`` / ``pages.inventory``  事件甘特圖、盤點磚與訊息速率
* ``pages.tracking`` / ``pages.motors`` / ``pages.yaw``  證據頁(Stage 9):rate 追蹤、馬達補償與機架圖、yaw 串級擺動;共同骨架 ``pages.evidence``;圖在 ``charts``
  (數字只取自分析器產物與 ``SeriesSink``,UI 不重算)；各頁第一次顯示才啟動自己的背景工作(``worker.run_evidence``)

時間基準:所有分析產物與訊號都是**絕對 log 秒**(``TimeUS × 1e-6``),等同 ``seekRequested`` / ``set_time`` / ``windowRequested`` 的單位;
只有顯示用的字串才減 ``t_base``(Hero 62.19 s、log 124 8.159 s)。

這個套件刻意不在 ``__init__`` 匯入任何子模組:``ui.pid.worker`` 是離線守衛的進入點(``tests/pid_scope.py``),它的 import 閉包不可以帶進 Qt。
"""
