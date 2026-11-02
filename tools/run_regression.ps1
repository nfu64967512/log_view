<#
.SYNOPSIS
  PID 整合的回歸閘門(G-FAST / G-ENGINE / G-GUI / G-CRASH / G-COPTER / G-GUARD / G-BUDGET / all)。

.DESCRIPTION
  從專案根目錄跑 tests/tools/run_gate.py,環境固定為 PYTHONIOENCODING=utf-8、PYTHONDONTWRITEBYTECODE=1(專案追蹤了 42 個 __pycache__ 檔,不關 bytecode 會弄髒工作樹)、
  QT_QPA_PLATFORM=offscreen;python 一律 -X utf8。閘門前後會比對 git status 與其中每個檔案的 sha256,工作樹有任何變化就失敗。
  判定規則見 tests/tools/run_gate.py 的說明;已知紅燈(tests/KNOWN_RED.txt)以名稱列入白名單,清單外多一個紅燈、或清單內的已經好了都算失敗。

  Gate  fast    約 1.5 分鐘  pid pytest(含黃金測試)+ test_dflog(18/19 的已知紅燈)+ TUNING_MATRIX=0 test_tuning + test_core + test_expr + pid_golden check
        engine  約 2 分鐘    test_sim_tuning、完整矩陣 test_tuning、test_tuning_ui
        gui     約 1 分鐘    test_gui、test_plots_ui、test_timeline_ui、test_fieldplot_ui、test_map3d
        crash   約 4 分鐘    十個 test_crash_* + test_crash_card(凡是 core/dflog.py、core/logio.py 有改就必跑;需要 output/*.BIN)
        copter  約 4 分鐘    pid_golden check --all(117~119、122~124 的 Copter 母帶重跑;121 另用 -Slow121)
        guard   約 1.5 分鐘  離線守衛的變異測試(tests/tools/mutate_guard.py)
        budget  約 1 分鐘    共用讀取器的時間 / 記憶體預算(tests/tools/reader_budget.py;Hero 開檔、log 124 一個子命令、log 121 開檔)
        all     約 12 分鐘   fast + engine + gui + crash + guard + budget

.EXAMPLE
  .\tools\run_regression.ps1 fast
  .\tools\run_regression.ps1 all -Json C:\temp\gate_all.json
#>
param(
    [Parameter(Position = 0)][ValidateSet('fast', 'engine', 'gui', 'crash', 'copter', 'guard', 'budget', 'all')][string]$Gate = 'fast',
    [string]$Json = '',
    [string[]]$Only = @(),
    [switch]$Slow121
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
Remove-Item Env:\TUNING_MATRIX -ErrorAction SilentlyContinue

$argv = @('-X', 'utf8', 'tests/tools/run_gate.py', $Gate)
if ($Json) { $argv += @('--json', $Json) }
foreach ($o in $Only) { $argv += @('--only', $o) }
& python @argv
$rc = $LASTEXITCODE

if ($Slow121) {
    & python -X utf8 tests/pid_golden.py check --case copter121
    if ($LASTEXITCODE -ne 0) { $rc = $LASTEXITCODE }
}
exit $rc
