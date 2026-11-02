"""離線守衛的**變異測試**(整合計畫第 6 節 5(h)):故意在暫存拷貝裡把違規塞進讀取器 / PID 模組,確認守衛的『預定那一層』會抓到。

  python tests/tools/mutate_guard.py                 # 跑全部變異體(約 1.5 分鐘)
  python tests/tools/mutate_guard.py --only B,C,E2   # 只跑指定的
  python tests/tools/mutate_guard.py --list          # 列出變異體與預期
  python tests/tools/mutate_guard.py --workdir DIR   # 暫存拷貝放在 DIR(預設系統暫存目錄);--keep 保留

做法:把 ``core/``、``ui/``、``pid_advisor/``、``cli.py``、``main.py`` 與 ``tests/*.py`` 複製到暫存目錄(**專案本身一個位元組都不動**,結束時另外驗證),
先跑一次未變異的基準(兩個守衛測試檔必須全綠),再逐個套用變異體、在拷貝裡跑
``tests/test_pid_offline_guard.py`` 與 ``tests/test_pid_shared_reader_safety.py``,依 junit 結果比對:

* ``must_fail``:預定要抓到這個變異體的測試(依測試函式名稱,不含參數化 id)——少一個就是『守衛有洞』;
* ``must_pass``:預期**仍然通過**的測試——這是在記錄『哪一層看不到它』,所以必須有下一層(例:C 只有閉包掃描抓得到,舊的 pid_advisor-only AST 掃描是綠的)。

變異體(A~G 是計畫的 A~E 加上針對 Stage 1 新增的 ``allow_fallback`` / ``open_dataflash`` 與只有審計 hook 看得到的逃逸寫法):

  A  open_dataflash 少了 is_dataflash_bin 預檢且允許後備      → 副檔名 / 檔頭參數化測試(執行期)
  F  allow_fallback=False 對文字 log 不擋(後備照走)          → 執行期(hardware_blocked 記到 mavlink_connection)
  F2 索引失敗被吞掉而不是重新丟出原例外                        → 執行期(X 格式字元測試)
  G  open_dataflash 少了預檢(但仍 allow_fallback=False)       → 檔頭參數化測試
  B  pid 模組加 mavlink_connection                              → 舊 AST 掃描 + 閉包 + 全倉
  C  core/dflog.py 加 mavserial                                 → 只有閉包 + 全倉(舊 AST 掃描看不到 core/)
  D  PID 讀取器以 'ab' 開檔                                     → 只有審計 hook 的寫入式 open
  D2 共用讀取器 open_dataflash 以 'ab' 開檔                     → 只有審計 hook 的寫入式 open(Stage 2 起 PID 全流程也走這條,兩個審計測試都抓到)
  E  讀取器加 socket.bind                                       → 靜態掃描 + 執行期 guard(+ 審計)
  E2 讀取器以字串查 sys.modules 取得 _socket 再 bind(逃過靜態掃描與名稱攔截)→ 只有審計 hook
  H  PID 轉接器改用 LogIndex.open(允許後備)而不是 open_dataflash   → 轉接器層的 X 格式字元測試 + 轉接器 AST 測試
  I  PID 轉接器少了自己的 is_dataflash_bin 預檢且用 LogIndex.open  → 轉接器層的非 DataFlash 檔參數化測試(計畫的 A:轉接器少了預檢)

第二輪審查(安全)證明原本的守衛堆疊漏掉的逃逸;下面每一個在修補前都是『全部測試綠燈』:

  J  轉接器執行 concurrent.futures.ProcessPoolExecutor(multiprocessing 的 spawn 會開子行程)  → 靜態(concurrent / ProcessPoolExecutor)+ 名稱攔截 + 審計 hook
  K  轉接器執行 _winapi.CreateProcess(直接起 cmd.exe;只在 Windows)                          → 靜態(_winapi)+ 名稱攔截 + 審計 hook(_winapi.CreateProcess 事件)
  L  休眠(從未執行)的 os.execv / os.spawnl / os.fork                                         → 只有靜態掃描(執行期層看不到沒被執行的程式碼)
  M  休眠的 ``import _socket`` + connect                                                       → 只有靜態掃描
  N  休眠的 ProcessPoolExecutor + _winapi.CreateProcess                                        → 只有靜態掃描
  O  api.write_files(Stage 5 起命令列與 GUI 匯出共用的唯一寫檔處)多寫一個 leak.md 到 --out 的上兩層(受保護輸入清單看不到的寫入) → 只有『所有寫入都在 --out 內』測試
  P  api._guard_no_raw_logs 被關掉(--out 可以指到放著原始 .BIN 的目錄,例如 compare)           → 只有輸出目錄守衛測試
  Q  拿掉 FMT 長度 0 的檢查(pymavlink 索引迴圈永遠不結束)                                      → 損毀 FMT 的逾時測試(背景執行緒 + 15 s 時限;每個變體約 15 s,整個變異體約 1 分鐘)
                                                                                                  (暫存拷貝沒有 var/,所以真實 Hero 的那個測試在拷貝裡是略過的;它在專案裡跑)
  V  (Stage 3~4)core/vehicle.py、core/pid_types.py、core/flightwin.py 各加休眠的 socket / subprocess / urllib 入口 → 只有閉包掃描 + 全倉掃描
  W  (Stage 5)pid_advisor/api.py(無頭 API,命令列與 GUI 背景工作的共用入口)加休眠的 ftplib / subprocess 入口 → 三層靜態掃描(舊 AST + 閉包 + 全倉);執行期層看不到沒被執行的程式碼
  X  (Stage 7)pid_advisor/frames.py(馬達幾何分群,新的 PID 模組)與 pid_advisor/balance.py 各加休眠的 socket / subprocess 入口 → 三層靜態掃描(舊 AST + 閉包 + 全倉);新模組沒有登記處所,所以任何命中都是新增違規
  Y  (Stage 6)GUI 背景工作 ui/pid/worker.py 與它匯入的 ui/pid/session.py 各加休眠的 socket / subprocess 入口 → 只有閉包掃描(GUI_ENTRIES)+ 全倉掃描(ui/)
  Z  (第四批審查)ui/pid/pages/yaw.py 加休眠的 Qt 網路 / 行程入口(QtNetwork、QProcess、QDesktopServices)→ 只有 PID 分頁 GUI 檔案的 Qt 層級掃描(Python 層級的掃描看不到 Qt 類別)
  R~U  守衛『定義』本身被削弱(不執行任何危險動作,只確認釘住各層的自我測試會失敗):
       R  審計清單少了 _winapi.CreateProcess    S  pid_guard 少了 ProcessPoolExecutor 的攔截
       T  靜態禁用模組少了 _winapi               U  靜態掃描不再認得 ``import os as _o`` 的別名

結束碼 0 = 基準全綠且每個變異體都被預定的那一層抓到;專案檔案沒被動過。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]

TEST_FILES = ["tests/test_pid_offline_guard.py", "tests/test_pid_shared_reader_safety.py"]
COPY_DIRS = ["core", "ui", "pid_advisor"]
COPY_FILES = ["cli.py", "main.py"]

# ---- 測試名稱(不含參數化 id) ----
AST = "test_source_has_no_connection_entry_points"                      # 舊的 pid_advisor/** AST 掃描
CLOSURE = "test_import_closure_scan_matches_the_registered_sites"
REPO = "test_repo_wide_scan_matches_the_registered_sites"
PIPE_GUARD = "test_full_pipeline_never_opens_a_connection"             # 舊的:guard 下跑 7 個子指令
AUDIT_PIPE = "test_full_pipeline_under_guard_and_audit_never_writes_inputs_or_connects"
AUDIT_OPEN = "test_open_dataflash_reads_only_and_maps_read_only"
REFUSED = "test_non_dataflash_file_is_refused_before_any_pymavlink_call"
HEADERS = "test_wrong_headers_are_refused_before_any_pymavlink_call"
XFMT = "test_unsupported_format_char_is_reraised_not_retried_through_mavlink_connection"
ADAPTER_REFUSED = "test_pid_adapter_refuses_non_dataflash_files_without_touching_pymavlink"
ADAPTER_XFMT = "test_pid_adapter_reraises_an_unsupported_format_char_without_the_fallback"
ADAPTER_AST = "test_pid_adapter_opens_logindex_only_through_open_dataflash"
SCAN_SELF = "test_guard_scanner_catches_the_second_round_subprocess_and_network_escapes"
GUARD_ENTRIES = "test_extended_hardware_guard_entries_are_blocked"
WRITE_SCOPE = "test_cli_writes_stay_inside_the_declared_out_directories"
RAW_GUARD = "test_output_dir_guard_refuses_a_directory_that_holds_a_raw_log_whatever_the_inputs"
HANG = "test_fmt_length_zero_is_rejected_quickly_by_every_entry_point"
AUDIT_SELF2 = "test_audit_guard_classifies_the_second_round_process_events"
DORMANT = "test_closure_scan_catches_dormant_subprocess_escapes"
QT_GUI = "test_pid_gui_files_have_no_qt_level_network_process_or_browser_entry_points"
QT_SELF = "test_qt_scanner_catches_network_process_and_desktop_services"

_PRECHECK = '''        if not is_dataflash_bin(path):
            raise _not_dataflash(path)
        return cls.open(path, progress_cb, allow_fallback=False)
'''
_SIZE_LINE = "        self.size: int = index.file_size\n"                       # pid_advisor/dflog.py(Stage 2 的轉接器)__init__ 裡、索引已開好之後
_ADAPTER_OPEN = "            index = LogIndex.open_dataflash(self.path)\n"
_ADAPTER_PRECHECK = (
    "            if not self.path.is_file():\n"
    "                raise FileNotFoundError(f\"找不到 Log：{self.path}\")\n"
    "            if not is_dataflash_bin(self.path):\n"
    "                raise NotDataFlash(f\"不是 DataFlash .BIN（開頭不是 A3 95 80）：{self.path}\")\n"
)

MUTANTS: dict[str, dict] = {
    "A": dict(
        desc="open_dataflash 少了 is_dataflash_bin 預檢,並允許後備(文字 log 會走到 mavlink_connection)",
        layer="執行期:非 DataFlash 檔參數化測試 + hardware_blocked",
        edits=[("core/dflog.py", _PRECHECK, "        return cls.open(path, progress_cb)\n")],
        must_fail={REFUSED, HEADERS}, must_pass={AST, CLOSURE, REPO, AUDIT_PIPE, AUDIT_OPEN}),
    "F": dict(
        desc="open(allow_fallback=False) 對文字 log 不擋,後備 mavlink_connection 照走",
        layer="執行期:hardware_blocked 記到 mavutil.mavlink_connection",
        edits=[("core/dflog.py", "        if not allow_fallback:\n            raise _not_dataflash(path)\n        from pymavlink import mavutil\n",
                "        from pymavlink import mavutil\n")],
        must_fail={REFUSED}, must_pass={AST, CLOSURE, REPO, XFMT, AUDIT_PIPE, AUDIT_OPEN}),     # X 格式字元的檔頭是對的,不經過文字 log 的後備判斷
    "F2": dict(
        desc="allow_fallback=False 時索引失敗被吞掉(而不是重新丟出原例外)",
        layer="執行期:X 格式字元測試要求 pymavlink 的原例外",
        edits=[("core/dflog.py", "                if not allow_fallback:\n                    raise\n                mlog = None\n", "                mlog = None\n")],
        must_fail={XFMT}, must_pass={AST, CLOSURE, REPO, REFUSED, AUDIT_PIPE, AUDIT_OPEN}),
    "G": dict(
        desc="open_dataflash 少了 is_dataflash_bin 預檢(仍 allow_fallback=False):只剩 open 內的兩位元組檔頭判斷",
        layer="執行期:檔頭參數化測試(A3 95 7F 等)",
        edits=[("core/dflog.py", _PRECHECK, "        return cls.open(path, progress_cb, allow_fallback=False)\n")],
        must_fail={HEADERS}, must_pass={AST, CLOSURE, REPO, REFUSED, AUDIT_PIPE, AUDIT_OPEN}),
    "B": dict(
        desc="pid_advisor 模組加 mavlink_connection",
        layer="靜態:舊 AST 掃描 + 閉包掃描 + 全倉掃描",
        append=[("pid_advisor/rate.py", "\n\ndef _sneaky():\n    from pymavlink import mavutil\n    return mavutil.mavlink_connection('COM3')\n")],
        must_fail={AST, CLOSURE, REPO}, must_pass={AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, PIPE_GUARD}),
    "C": dict(
        desc="core/dflog.py(共用讀取器)加 mavserial",
        layer="靜態:只有閉包掃描 + 全倉掃描(舊的 pid_advisor-only AST 掃描看不到 core/)",
        append=[("core/dflog.py", "\n\ndef _sneaky():\n    from pymavlink import mavutil\n    return mavutil.mavserial('COM3')\n")],
        must_fail={CLOSURE, REPO}, must_pass={AST, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, PIPE_GUARD}),
    "D": dict(
        desc="PID 讀取器(pid_advisor/dflog.py)以 'ab' 開輸入檔",
        layer="審計 hook:對受保護輸入的寫入式 open(sha256 與所有舊測試仍是綠的)",
        edits=[("pid_advisor/dflog.py", _SIZE_LINE, _SIZE_LINE + "        open(self.path, 'ab').close()\n")],
        must_fail={AUDIT_PIPE}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, REFUSED, HEADERS, XFMT, AUDIT_OPEN}),
    "D2": dict(
        desc="共用讀取器 open_dataflash 以 'ab' 開輸入檔",
        layer="審計 hook:對受保護輸入的寫入式 open",
        edits=[("core/dflog.py", "        return cls.open(path, progress_cb, allow_fallback=False)\n",
                "        open(path, 'ab').close()\n        return cls.open(path, progress_cb, allow_fallback=False)\n")],
        must_fail={AUDIT_OPEN, AUDIT_PIPE}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, REFUSED, HEADERS, XFMT}),     # Stage 2 起 PID 全流程經轉接器走 open_dataflash:兩個審計測試都抓得到
    "E": dict(
        desc="PID 讀取器加 socket.bind",
        layer="靜態(舊 AST + 閉包 + 全倉)與執行期 guard(socket.bind 已列入攔截)",
        edits=[("pid_advisor/dflog.py", _SIZE_LINE, _SIZE_LINE + "        import socket as _s\n        _s.socket().bind(('127.0.0.1', 0))\n")],
        must_fail={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE}, must_pass={REFUSED, HEADERS, XFMT, AUDIT_OPEN}),
    "E2": dict(
        desc="PID 讀取器以字串查 sys.modules 取得 _socket 再 bind(沒有任何被禁的名稱,也不經 socket.socket 子類別)",
        layer="只有審計 hook(socket.bind 事件);靜態掃描與名稱攔截都看不到",
        edits=[("pid_advisor/dflog.py", _SIZE_LINE,
                _SIZE_LINE + "        import sys as _sys\n        _sys.modules['_so' + 'cket'].socket().bind(('127.0.0.1', 0))\n")],
        must_fail={AUDIT_PIPE}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, REFUSED, HEADERS, XFMT, AUDIT_OPEN}),
    "H": dict(
        desc="PID 轉接器改用 LogIndex.open(str(path))(允許後備)而不是 open_dataflash",
        layer="執行期:轉接器層的 X 格式字元測試(hardware_blocked 記到 mavlink_connection)+ 轉接器 AST 測試(只准 open_dataflash)",
        edits=[("pid_advisor/dflog.py", _ADAPTER_OPEN, "            index = LogIndex.open(str(self.path))\n")],
        must_fail={ADAPTER_XFMT, ADAPTER_AST}, must_pass={AST, CLOSURE, REPO, ADAPTER_REFUSED, REFUSED, HEADERS, XFMT, AUDIT_OPEN}),
    "I": dict(
        desc="PID 轉接器少了自己的 is_dataflash_bin 預檢,並改用 LogIndex.open(文字 log 會走到 mavlink_connection)",
        layer="執行期:轉接器層的非 DataFlash 檔參數化測試 + X 格式字元測試 + 轉接器 AST 測試",
        edits=[("pid_advisor/dflog.py", _ADAPTER_PRECHECK + _ADAPTER_OPEN, "            index = LogIndex.open(str(self.path))\n")],
        must_fail={ADAPTER_REFUSED, ADAPTER_XFMT, ADAPTER_AST}, must_pass={AST, CLOSURE, REPO, REFUSED, HEADERS, XFMT, AUDIT_OPEN}),
}


# ---- 第二輪審查的變異體(J~Q)
_ADAPTER_SPAWN_ONCE = "        if not getattr(DataFlashLog, '_spawned', False):\n            DataFlashLog._spawned = True\n"
_WIN_SI = ("            class _SI:\n                dwFlags = 0\n                hStdInput = None\n                hStdOutput = None\n                hStdError = None\n"
           "                wShowWindow = 0\n                lpAttributeList = {}\n")
MUTANTS.update({
    "J": dict(
        desc="PID 轉接器執行 concurrent.futures.ProcessPoolExecutor(spawn 一個 python 子行程算 abs(1))",
        layer="靜態(concurrent、ProcessPoolExecutor)+ 名稱攔截(ProcessPoolExecutor.__init__)+ 審計(multiprocessing / _winapi.CreateProcess)",
        edits=[("pid_advisor/dflog.py", _SIZE_LINE, _SIZE_LINE + "        import concurrent.futures as _cf\n" + _ADAPTER_SPAWN_ONCE
                + "            with _cf.ProcessPoolExecutor(1) as _ex:\n                _ex.submit(abs, 1).result()\n")],
        must_fail={AST, CLOSURE, REPO, PIPE_GUARD}, must_pass={SCAN_SELF, GUARD_ENTRIES, REFUSED, HEADERS, XFMT, AUDIT_OPEN}),     # 只執行一次:第一個用到轉接器的測試(PIPE_GUARD)看到
    "L": dict(
        desc="休眠的(從未被呼叫)os.execv / os.spawnl / os.fork 放在 pid_advisor/rate.py",
        layer="只有靜態掃描(舊清單只禁 os.system / popen / startfile)",
        append=[("pid_advisor/rate.py", "\n\ndef _dormant():\n    import os\n    os.execv('cmd.exe', ['cmd', '/c', 'exit 0'])\n    os.spawnl(os.P_NOWAIT, 'cmd.exe', 'cmd')\n    os.fork()\n")],
        must_fail={AST, CLOSURE, REPO}, must_pass={PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES}),
    "M": dict(
        desc="休眠的 import _socket + connect 放在 pid_advisor/rate.py",
        layer="只有靜態掃描(_socket 不是 socket,舊清單看不到;沒執行就沒有審計事件)",
        append=[("pid_advisor/rate.py", "\n\ndef _dormant():\n    import _socket\n    s = _socket.socket()\n    s.connect(('203.0.113.1', 80))\n")],
        must_fail={AST, CLOSURE, REPO}, must_pass={PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES}),
    "N": dict(
        desc="休眠的 ProcessPoolExecutor + _winapi.CreateProcess 放在 pid_advisor/segments.py",
        layer="只有靜態掃描",
        append=[("pid_advisor/segments.py", "\n\ndef _dormant():\n    import concurrent.futures as cf\n    import _winapi\n    with cf.ProcessPoolExecutor(1) as ex:\n"
                 "        ex.submit(abs, 1).result()\n    _winapi.CreateProcess(None, 'cmd', None, None, False, 0, None, None, _winapi.STARTUPINFO())\n")],
        must_fail={AST, CLOSURE, REPO}, must_pass={PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES}),
    "O": dict(
        desc="api.write_files(Stage 5 起命令列與 GUI 匯出共用的唯一寫檔處)多寫一個 leak.md 到 --out 的上兩層(不是受保護的輸入檔、也不在原始目錄)",
        layer="只有『所有寫入都落在 --out 內』的審計測試(受保護輸入清單、原始目錄清單、sha256 都看不到)",
        edits=[("pid_advisor/api.py", '    jp.write_text(text, encoding="utf-8")\n', "    (out.parent.parent / 'leak.md').write_text(md, encoding='utf-8')\n    jp.write_text(text, encoding=\"utf-8\")\n")],
        must_fail={WRITE_SCOPE}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT}),
    "P": dict(
        desc="api._guard_no_raw_logs 被關掉(--out 可以指到放著原始 DataFlash log 的目錄)",
        layer="只有輸出目錄守衛測試(compare 的輸入是 JSON,舊的相等檢查完全沒有涵蓋)",
        edits=[("pid_advisor/api.py", "        if raw:\n", "        if False:\n")],
        must_fail={RAW_GUARD}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, WRITE_SCOPE}),
    "Q": dict(
        desc="拿掉 FMT 長度 0 的檢查(宣告長度 0 又出現該型別訊息的檔案會讓 pymavlink 索引迴圈永遠不結束)",
        layer="損毀 FMT 的逾時測試(背景執行緒 + 時限;沒修好時開檔永遠不回來)",
        edits=[("core/dflog.py", "        if getattr(fmt, \"len\", None) == 0:\n", "        if False:\n")],
        must_fail={HANG}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, WRITE_SCOPE}),
    # ---- R~U:削弱守衛定義本身(自我測試必須失敗)
    "R": dict(
        desc="審計 hook 的禁用事件清單少了 _winapi.CreateProcess(原本的缺口)",
        layer="審計守門的自我測試(第二輪的行程事件分類)",
        edits=[("tests/pid_audit.py", '    "_winapi.CreateProcess", "pty.spawn",\n})', '    "pty.spawn",\n})')],
        must_fail={AUDIT_SELF2}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES}),
    "S": dict(
        desc="pid_guard 少了 ProcessPoolExecutor 的名稱攔截",
        layer="執行期 guard 的自我測試(擴充入口真的會被擋)",
        edits=[("tests/pid_guard.py", '    mp.setattr(concurrent.futures.process.ProcessPoolExecutor, "__init__", blocker("concurrent.futures.ProcessPoolExecutor"))\n', "")],
        must_fail={GUARD_ENTRIES}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, REFUSED, HEADERS, XFMT, SCAN_SELF, AUDIT_SELF2}),
    "T": dict(
        desc="靜態掃描的禁用模組少了 _winapi",
        layer="靜態掃描的自我測試與休眠逃逸測試",
        edits=[("tests/pid_scope.py", '"concurrent", "_winapi", "_posixsubprocess"', '"concurrent", "_posixsubprocess"')],
        must_fail={SCAN_SELF, DORMANT}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, REFUSED, HEADERS, XFMT, GUARD_ENTRIES, AUDIT_SELF2}),
    "U": dict(
        desc="靜態掃描不再認得 import os as _o 的別名(別名會讓 _o.execv 逃過只看 os. 的規則)",
        layer="靜態掃描的自我測試與休眠逃逸測試",
        edits=[("tests/pid_scope.py", '    return frozenset({"os"} | {a.asname for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names if a.name == "os" and a.asname})\n',
                '    return frozenset({"os"})\n')],
        must_fail={SCAN_SELF, DORMANT}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, REFUSED, HEADERS, XFMT, GUARD_ENTRIES, AUDIT_SELF2}),
})
# ---- Stage 3~4:機型模型、中性型別與單一空中判斷核心(core/vehicle.py、core/pid_types.py、core/flightwin.py)是 PID 閉包的進入點,只用標準庫(flightwin 另用 numpy)
MUTANTS["V"] = dict(
    desc="core/vehicle.py、core/pid_types.py、core/flightwin.py 各加一個休眠的連線 / 子行程入口(socket.create_connection、subprocess.Popen、urllib.request.urlopen)",
    layer="靜態:閉包掃描 + 全倉掃描(舊的 pid_advisor-only AST 掃描看不到 core/;這兩個檔不需要任何登記處所,所以任何命中都是新增違規)",
    append=[("core/vehicle.py", "\n\ndef _sneaky():\n    import socket\n    return socket.create_connection(('203.0.113.1', 80))\n"),
            ("core/pid_types.py", "\n\ndef _sneaky():\n    import subprocess\n    return subprocess.Popen(['cmd'])\n"),
            ("core/flightwin.py", "\n\ndef _sneaky():\n    import urllib.request\n    return urllib.request.urlopen('http://203.0.113.1/')\n")],
    must_fail={CLOSURE, REPO}, must_pass={AST, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES})
# ---- Stage 5:無頭 API(pid_advisor/api.py)是 PID 路徑的進入點;它在 pid_advisor/** 內,所以舊的 AST 掃描也看得到——三層靜態掃描都必須抓到休眠的入口
MUTANTS["W"] = dict(
    desc="pid_advisor/api.py 加一個休眠的連線 / 行程入口(ftplib.FTP、subprocess.Popen)",
    layer="靜態:舊的 pid_advisor/** AST 掃描 + 閉包掃描(api 是進入點、沒有任何登記處所)+ 全倉掃描;執行期層看不到沒被執行的程式碼",
    append=[("pid_advisor/api.py", "\n\ndef _sneaky():\n    import ftplib\n    import subprocess\n    ftplib.FTP('203.0.113.1')\n    return subprocess.Popen(['cmd'])\n")],
    must_fail={AST, CLOSURE, REPO}, must_pass={PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES})
# ---- Stage 7:馬達幾何分群(pid_advisor/frames.py)是新的 PID 模組,在 balance 的 import 閉包內、沒有任何登記處所;新增的連線 / 行程入口三層靜態掃描都必須抓到
MUTANTS["X"] = dict(
    desc="pid_advisor/frames.py 與 pid_advisor/balance.py 各加一個休眠的連線 / 行程入口(socket.create_connection、subprocess.Popen)",
    layer="靜態:舊的 pid_advisor/** AST 掃描 + 閉包掃描(frames 由 balance 匯入、沒有任何登記處所)+ 全倉掃描;執行期層看不到沒被執行的程式碼",
    append=[("pid_advisor/frames.py", "\n\ndef _sneaky():\n    import socket\n    return socket.create_connection(('203.0.113.1', 80))\n"),
            ("pid_advisor/balance.py", "\n\ndef _sneaky():\n    import subprocess\n    return subprocess.Popen(['cmd'])\n")],
    must_fail={AST, CLOSURE, REPO}, must_pass={PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES})
# ---- Stage 6:GUI 背景工作 ui.pid.worker(與它匯入的純資料模組 ui.pid.session)是 PID 路徑的進入點,但不在 pid_advisor/** 內——舊的 AST 掃描看不到 ui/;
# 它們沒有任何登記處所,所以只有閉包掃描(GUI_ENTRIES)與全倉掃描(ui/)抓得到休眠的入口
MUTANTS["Y"] = dict(
    desc="ui/pid/worker.py 與 ui/pid/session.py 各加一個休眠的連線 / 行程入口(socket.create_connection、subprocess.Popen)",
    layer="靜態:閉包掃描(ui.pid.worker 是 GUI_ENTRIES 的進入點、沒有任何登記處所)+ 全倉掃描(ui/);舊的 pid_advisor/** AST 掃描看不到 ui/;執行期層看不到沒被執行的程式碼",
    append=[("ui/pid/worker.py", "\n\ndef _sneaky():\n    import socket\n    return socket.create_connection(('203.0.113.1', 80))\n"),
            ("ui/pid/session.py", "\n\ndef _sneaky():\n    import subprocess\n    return subprocess.Popen(['cmd'])\n")],
    must_fail={CLOSURE, REPO}, must_pass={AST, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, GUARD_ENTRIES})
# ---- 第四批審查:Qt 層級的入口(QtNetwork / QProcess / QDesktopServices)不經過任何 Python 層級的禁用名稱——原本的閉包掃描(yaw.py 不在閉包內)、全倉掃描(沒有 Qt 名稱)與
# 執行期層(休眠的程式碼不會被執行)都看不到;只有 PID 分頁 GUI 檔案的 Qt 掃描(``qt_sites``)抓得到
MUTANTS["Z"] = dict(
    desc="ui/pid/pages/yaw.py 加一個休眠的 Qt 網路 / 行程入口(PyQt6.QtNetwork.QNetworkAccessManager、QProcess、QDesktopServices.openUrl)",
    layer="靜態:PID 分頁 GUI 檔案的 Qt 層級掃描(tests/pid_scope.py 的 qt_sites);Python 層級的閉包 / 全倉掃描與執行期層都看不到它",
    append=[("ui/pid/pages/yaw.py", "\n\ndef _sneaky():\n    from PyQt6.QtCore import QProcess\n    from PyQt6.QtGui import QDesktopServices\n    from PyQt6.QtNetwork import QNetworkAccessManager\n"
             "    QProcess.startDetached('cmd')\n    return QNetworkAccessManager(), QDesktopServices\n")],
    must_fail={QT_GUI}, must_pass={AST, CLOSURE, REPO, PIPE_GUARD, AUDIT_PIPE, AUDIT_OPEN, REFUSED, HEADERS, XFMT, SCAN_SELF, QT_SELF, GUARD_ENTRIES})
if os.name == "nt":
    MUTANTS["K"] = dict(
        desc="PID 轉接器執行 _winapi.CreateProcess(直接起 cmd.exe /c exit 0;只在 Windows)",
        layer="靜態(_winapi)+ 名稱攔截(_winapi.CreateProcess)+ 審計(_winapi.CreateProcess 事件)",
        edits=[("pid_advisor/dflog.py", _SIZE_LINE, _SIZE_LINE + "        import _winapi as _w\n" + _ADAPTER_SPAWN_ONCE + _WIN_SI
                + "            _w.CreateProcess(None, 'cmd.exe /c exit 0', None, None, False, 0, None, None, _SI())\n")],
        must_fail={AST, CLOSURE, REPO, PIPE_GUARD}, must_pass={SCAN_SELF, GUARD_ENTRIES, REFUSED, HEADERS, XFMT, AUDIT_OPEN})


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _touched_files() -> list[str]:
    out: set[str] = set()
    for m in MUTANTS.values():
        out |= {e[0] for e in m.get("edits", [])} | {a[0] for a in m.get("append", [])}
    return sorted(out)


def make_copy(dst: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in COPY_DIRS:
        shutil.copytree(ROOT / d, dst / d, ignore=ignore)
    for f in COPY_FILES:
        shutil.copy2(ROOT / f, dst / f)
    (dst / "tests").mkdir()
    for p in sorted((ROOT / "tests").glob("*.py")):
        shutil.copy2(p, dst / "tests" / p.name)


def _read(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), "\r\n" in raw


def _write(path: Path, text: str, crlf: bool) -> None:
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


def apply_mutant(root: Path, m: dict) -> None:
    for rel, old, new in m.get("edits", []):
        text, crlf = _read(root / rel)
        if text.count(old) != 1:
            raise SystemExit(f"變異體的錨點在 {rel} 出現 {text.count(old)} 次(必須恰好 1 次);程式碼改了,請更新 tests/tools/mutate_guard.py:\n{old}")
        _write(root / rel, text.replace(old, new), crlf)
    for rel, extra in m.get("append", []):
        text, crlf = _read(root / rel)
        _write(root / rel, text.rstrip("\n") + "\n" + extra, crlf)


def run_pytest(root: Path, tag: str) -> dict:
    xml = root / f"junit_{tag}.xml"
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen"})
    t0 = time.perf_counter()
    cp = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", *TEST_FILES, "-p", "no:cacheprovider", "-q", f"--junitxml={xml}", "--tb=line"],
                        cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    secs = time.perf_counter() - t0
    failing: dict[str, str] = {}
    n = 0
    if xml.exists():
        for tc in ET.parse(xml).getroot().iter("testcase"):
            n += 1
            bad = tc.find("failure")
            if bad is None:
                bad = tc.find("error")
            if bad is not None:
                base = tc.get("name", "").split("[")[0]
                failing[base] = (bad.get("message") or "")[:120].replace("\n", " ")
    return {"rc": cp.returncode, "secs": round(secs, 1), "tests": n, "failing": failing, "tail": (cp.stdout or "")[-600:] + (cp.stderr or "")[-300:]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="逗號分隔的變異體代號")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--workdir", help="暫存拷貝的父目錄(預設系統暫存目錄)")
    ap.add_argument("--keep", action="store_true", help="結束後保留暫存拷貝")
    ap.add_argument("--json", help="結果另存 JSON")
    args = ap.parse_args(argv)
    if args.list:
        for k, m in MUTANTS.items():
            print(f"{k:3s} {m['desc']}\n      層:{m['layer']}\n      必須失敗:{sorted(m['must_fail'])}")
        return 0
    names = [n.strip() for n in args.only.split(",")] if args.only else list(MUTANTS)
    unknown = [n for n in names if n not in MUTANTS]
    if unknown:
        raise SystemExit(f"沒有這些變異體:{unknown}(可用:{list(MUTANTS)})")
    watched = _touched_files()
    before = {rel: _sha(ROOT / rel) for rel in watched}
    base_dir = Path(tempfile.mkdtemp(prefix="mutate_guard_", dir=args.workdir))
    results = []
    ok_all = True
    try:
        # ---- 基準:未變異的拷貝,守衛測試必須全綠 ----
        root = base_dir / "baseline"
        root.mkdir()
        make_copy(root)
        base = run_pytest(root, "baseline")
        base_ok = base["rc"] == 0 and not base["failing"] and base["tests"] > 0
        print(f"[{'OK  ' if base_ok else 'FAIL'}] baseline(未變異拷貝)  {base['tests']} 個測試 {base['secs']}s  失敗:{sorted(base['failing'])}")
        if not base_ok:
            print(base["tail"])
        ok_all &= base_ok
        shutil.rmtree(root, ignore_errors=True)
        for name in names if base_ok else []:
            m = MUTANTS[name]
            root = base_dir / name
            root.mkdir()
            make_copy(root)
            apply_mutant(root, m)
            r = run_pytest(root, name)
            failing = set(r["failing"])
            missed = sorted(m["must_fail"] - failing)
            wrong = sorted(m["must_pass"] & failing)
            ok = not missed and not wrong
            ok_all &= ok
            results.append({"mutant": name, "ok": ok, "missed": missed, "unexpected_fail": wrong, "failing": sorted(failing), "secs": r["secs"]})
            print(f"[{'OK  ' if ok else 'FAIL'}] {name:3s} {m['desc']}")
            print(f"        預定那一層:{m['layer']}")
            print(f"        抓到它的測試({len(failing)}):{sorted(failing)}")
            if missed:
                print(f"        !! 沒抓到(必須失敗卻通過):{missed}")
            if wrong:
                print(f"        !! 不該失敗卻失敗:{wrong}")
            if not ok:
                print("        輸出尾端:" + r["tail"].replace("\n", "\n        "))
            shutil.rmtree(root, ignore_errors=True)
    finally:
        if not args.keep:
            shutil.rmtree(base_dir, ignore_errors=True)
        else:
            print(f"暫存拷貝保留在 {base_dir}")
    after = {rel: _sha(ROOT / rel) for rel in watched}
    untouched = before == after
    print(f"[{'OK  ' if untouched else 'FAIL'}] 專案裡被變異體鎖定的檔案(共 {len(watched)} 個)在變異測試前後位元相同")
    ok_all &= untouched
    print(f"mutate_guard: {'全部被預定的那一層抓到' if ok_all else '有問題'}({len(results)} 個變異體)")
    if args.json:
        Path(args.json).write_text(json.dumps({"ok": ok_all, "baseline_ok": base_ok, "mutants": results}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
