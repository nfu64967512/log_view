"""``python -m pid_advisor``：PID 調參顧問的離線唯讀分析工具（工作手冊 ``docs/pid_advisor.md`` §11）。

子指令：
  inventory <檔或目錄…> [--firmware 874611a]     盤點：sha256、message／欄位／單位／速率、韌體、模式、可做與不可做的分析
  params <.param> [--firmware 874611a|plane-4.6.3|copter-4.6.1] [--against <另一份>] [--vehicle copter|quadplane]   參數檔：格式、壞行與重複、目標版本名稱檢查、調參相關參數、差異
  segments <.BIN>                                  事件切段：解鎖、離地、模式、懸停、各軸操作、輸出受限、壓降、EKF、clipping
  rate <.BIN> [--modes QHOVER,QSTABILIZE] [--t0 S --t1 S] [--max-lag S]     rate 目標／實際比較＋PID 各項活動＋頻帶能量
  balance <.BIN> [--t0 S --t1 S]                   懸停的持續補償：各升力馬達輸出分配、I 項平均、yaw 偏置（只量不對稱，不判定原因）
  yaw <.BIN> [--modes …] [--t0 S --t1 S]           yaw 串級（角度外環＋速率內環）的擺動診斷：主頻、阻尼、內環權限、串級模型比對（簡化模型，不是驗證）
  compare <before.json> <after.json>               兩份 rate 結果的修改前後比較（先用幾個提示欄位檢查條件；不檢查重量與風；跨機型一律拒絕）

每個子指令都寫 JSON＋Markdown 到 --out（預設 var/pid_advisor/derived/<名稱>/），並印出 Markdown。
讀 .BIN 的子指令（inventory／segments／rate／balance／yaw）都可加 ``--vehicle copter|quadplane`` 手動改判機型（預設自動偵測：多旋翼與 QuadPlane 的
模式表、PID／油門訊息、參數名、解鎖與空中判斷都依機型；結果檔的 ``vehicle`` 鍵記錄偵測結果與證據）。``params`` 沒有 log 可判，機型由參數名推（``Q_A_RAT_RLL_P`` → QuadPlane、
``ATC_RAT_RLL_P`` → 多旋翼，信心 low），也可用 ``--vehicle`` 改判；``compare`` 的機型來自 rate 結果的 ``vehicle`` 鍵，跨機型的兩份結果一律拒絕（輸出檔寫明原因，結束碼 0，與『無法分析』同一套慣例）。
只讀輸入檔；不開序列埠、不連網、不起 SITL。

這個模組只是 argparse + ``pid_advisor.api``（``run_*`` 產生結果、``check_output_dir`` / ``write_files`` 管輸出）+ 印出文字；stdout／stderr 的文字與結束碼就是
整合之前 CLI 的那一組（``tests/golden`` 的黃金母帶逐位元對得上）。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pid_advisor import api
from pid_advisor.api import VEHICLE_CHOICES

# Windows 主控台預設 cp950，印中文與「⚠」會出錯：stdout／stderr 改成 UTF-8（來源專案由 ``import vtol_hil`` 的副作用處理）
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):  # 非 TextIOWrapper（被測試替換）時略過
        pass

__all__ = ["VEHICLE_CHOICES", "main"]


def _out_dir(args: argparse.Namespace, stem: str, *inputs: Path) -> Path:
    """輸出目錄（只決定路徑，**不建立**：目錄在通過 ``api.check_output_dir`` 之後由 ``api.write_files`` 才建）。預設在 ``DEFAULT_OUT_ROOT`` 底下，相對於目前工作目錄。"""
    return Path(args.out) if args.out else api.default_out_dir(stem, *inputs)


def _guard(inputs: list[Path], out: Path) -> None:
    """分析**之前**確認輸出目錄可用（``api.check_output_dir``）；違反就用訊息結束（結束碼 1）。"""
    try:
        api.check_output_dir(inputs, out)
    except ValueError as e:
        raise SystemExit(str(e)) from e


def _write(out: Path, prod: api.Product) -> None:
    jp, mp = api.write_files(out, prod.stem, prod.data, prod.md)
    print(prod.md)
    print(f"[已寫入] {jp}、{mp}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pid_advisor", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("inventory")
    p.add_argument("paths", nargs="+")
    p.add_argument("--firmware", default=None, help="檢查 .param 名稱用的目標韌體名單：874611a、plane-4.6.3 或 copter-4.6.1（後兩份取自 log 的 PARM，非原始碼）")
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設自動偵測）")
    p.add_argument("--out")

    p = sub.add_parser("params")
    p.add_argument("file")
    p.add_argument("--firmware", default=None, help="檢查參數名用的目標韌體名單：874611a（ArduPlane／QuadPlane）、plane-4.6.3（ArduPlane 4.6.3，取自 Hero log 的 PARM，非原始碼）或 copter-4.6.1（多旋翼，取自 log 124 的 PARM，非原始碼）；"
                                                  "名單的機型與這份參數的機型不同時不檢查")
    p.add_argument("--against", default=None)
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設由參數名判定）")
    p.add_argument("--out")

    p = sub.add_parser("segments")
    p.add_argument("bin")
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設自動偵測）")
    p.add_argument("--out")

    p = sub.add_parser("rate")
    p.add_argument("bin")
    p.add_argument("--modes", default=None, help="逗號分隔的模式名，依這份 log 機型的模式表（QuadPlane 例 QHOVER,QSTABILIZE；多旋翼例 LOITER,STABILIZE）；"
                                                 "預設：QuadPlane 的所有 Q 模式（RATE 連續的 VTOL 段）、多旋翼的所有姿態模式（空中且排除 AUTOTUNE／FLIP／THROW／SYSTEMID／AUTOROTATE／TURTLE）")
    p.add_argument("--t0", type=float, default=None, help="區間起點，**絕對 log 秒**（和 tune 的相對 t_base 不同）")
    p.add_argument("--t1", type=float, default=None, help="區間終點，**絕對 log 秒**")
    p.add_argument("--max-lag", type=float, default=0.5, help="目標對實際的延遲搜尋範圍（秒）；峰值落在邊界時加大它再看（慢的軸，例如 yaw）")
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設自動偵測）")
    p.add_argument("--out")

    p = sub.add_parser("balance")
    p.add_argument("bin")
    p.add_argument("--t0", type=float, default=None, help="區間起點，**絕對 log 秒**（和 tune 的相對 t_base 不同）")
    p.add_argument("--t1", type=float, default=None, help="區間終點，**絕對 log 秒**")
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設自動偵測）")
    p.add_argument("--out")

    p = sub.add_parser("yaw")
    p.add_argument("bin")
    p.add_argument("--modes", default=None, help="逗號分隔的模式名，依這份 log 機型的模式表（QuadPlane 例 QHOVER,QLOITER；多旋翼例 LOITER,STABILIZE）；"
                                                 "預設：QuadPlane 的所有 Q 模式（RATE 連續的 VTOL 段）、多旋翼的所有姿態模式（空中且排除 AUTOTUNE／FLIP／THROW／SYSTEMID／AUTOROTATE／TURTLE）")
    p.add_argument("--t0", type=float, default=None, help="區間起點，**絕對 log 秒**（和 tune 的相對 t_base 不同）")
    p.add_argument("--t1", type=float, default=None, help="區間終點，**絕對 log 秒**")
    p.add_argument("--vehicle", choices=VEHICLE_CHOICES, default=None, help="手動改判機型（預設自動偵測）")
    p.add_argument("--out")

    p = sub.add_parser("compare")
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--out")

    args = ap.parse_args(argv)

    if args.cmd == "inventory":
        ins = [Path(x) for x in args.paths]
        out = _out_dir(args, "inventory", ins[0])
        _guard(ins, out)
        _write(out, api.run_inventory(ins, firmware=args.firmware, vehicle=args.vehicle))
    elif args.cmd == "params":
        f = Path(args.file)
        out = _out_dir(args, "params", f)
        _guard([f, *([Path(args.against)] if args.against else [])], out)
        _write(out, api.run_params(f, firmware=args.firmware, against=args.against, vehicle=args.vehicle))
    elif args.cmd == "segments":
        f = Path(args.bin)
        out = _out_dir(args, "segments", f)
        _guard([f], out)
        _write(out, api.run_segments(f, vehicle=args.vehicle))
    elif args.cmd == "rate":
        f = Path(args.bin)
        out = _out_dir(args, "rate", f)
        _guard([f], out)
        _write(out, api.run_rate(f, modes=api.parse_modes(args.modes), t0=args.t0, t1=args.t1, max_lag_s=args.max_lag, vehicle=args.vehicle))
    elif args.cmd == "balance":
        f = Path(args.bin)
        out = _out_dir(args, "balance", f)
        _guard([f], out)
        _write(out, api.run_balance(f, t0=args.t0, t1=args.t1, vehicle=args.vehicle))
    elif args.cmd == "yaw":
        f = Path(args.bin)
        out = _out_dir(args, "yaw", f)
        _guard([f], out)
        _write(out, api.run_yaw(f, modes=api.parse_modes(args.modes), t0=args.t0, t1=args.t1, vehicle=args.vehicle))
    elif args.cmd == "compare":
        b, a = Path(args.before), Path(args.after)
        out = _out_dir(args, "compare", b, a)
        _guard([], out)
        _write(out, api.run_compare(b, a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
