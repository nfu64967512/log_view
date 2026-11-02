"""ArduPlane QuadPlane PID 調參顧問的**離線唯讀**分析工具（工作手冊 ``docs/pid_advisor.md``）。

只讀檔案：不 import 連線用的 ``mavutil.mavlink_connection``、不開序列埠、不開網路、不起 SITL；原始檔以唯讀方式開啟，
分析前後比對 sha256（``dflog.DataFlashLog.verify_unchanged``）。輸出寫到呼叫者指定的目錄（預設 ``var/pid_advisor/derived/``），
永遠不寫在原始檔旁邊。

模組：``dflog``（DataFlash 讀取：共用讀取器 ``core.dflog.LogIndex`` 上的薄轉接器）、``firmware``（版本辨識、模式名、已知欄位單位例外）、``paramfile``（.param 解析、版本檢查、差異）、
``inventory``（盤點）、``windows``（解鎖與空中區間，機型感知）、``segments``（事件切段）、``metrics``（純函式指標）、``rate``（rate 目標／實際比較）、``balance``（懸停的持續補償）、``compare``（修改前後）、
``api``（無頭 API：``run_*``、``analyze_all``、能力表 ``CAPS``、``write_files`` / ``check_output_dir``；命令列與 GUI 共用）、``__main__``（CLI：argparse + ``api``）。
"""

from __future__ import annotations

#: 預設輸出根目錄（相對 repo 根；var/ 在 .gitignore）
DEFAULT_OUT_ROOT = "var/pid_advisor/derived"
