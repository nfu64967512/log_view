"""以 ``python -I``（隔離模式）執行 PID 顧問 CLI，用來分析**使用者下載來的資料**。

-I 不把 cwd 或腳本目錄放進 sys.path，也不載入 user site，所以資料所在目錄裡就算放了同名模組（例如 ``json.py``）也不會被匯入；
這裡明確加入 repo 根目錄與 user site（pymavlink、numpy、scipy 在那裡）。

  & "C:/Program Files/Python314/python.exe" -I pid_advisor/scripts/run_isolated.py inventory var/pid_advisor/flights/<id>/raw

資料先複製進 ``var/pid_advisor/flights/<flight_id>/raw/``（不搬動、不覆蓋，複製後比對 sha256；PowerShell 做法見 docs/HANDOFF_pid_advisor_zh.md §2），cwd 用 repo 根目錄，輸出預設在 ``var/pid_advisor/derived/``。
"""

import site
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.append(site.getusersitepackages())

from pid_advisor.__main__ import main  # noqa: E402

raise SystemExit(main(sys.argv[1:]))
