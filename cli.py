"""命令列介面(headless):批次算 ATE、匯出 CSV / 報告。

  python main.py --cli info <log.bin>
  python main.py --cli ate <log.bin> --ref GPS --est VISP --align se3
  python main.py --cli ate <log.bin> --ref GPS --est VISP --csv out.csv --report out.txt
  python main.py --cli ate <log.bin> --segment 2          # 只算第 2 個 ARM 飛行段
  python main.py --cli ate --sim --align sim3
  python main.py --cli info --sim-multi                   # 多航段模擬(開機到關機一份 log)
  python main.py --cli ekfsrc <log.bin>                   # EKF 來源檢查:有沒有偷參考 GPS
  python main.py --cli crash <log.bin>                    # 失事 / 失效原因分析
  python main.py --cli pid yaw <log.bin>                  # PID 調參顧問(ArduPlane QuadPlane,離線唯讀;見 pid_advisor/)
  python main.py --cli pid card <log.bin> --png card.png  # PID 摘要圖 1600×900(與 GUI『PID 調參』分頁的摘要卡同一個模型)
  python main.py --cli crash <log.bin> --png card.png     # 另存一張 1600×900 摘要圖(結論 + 關鍵訊號 + 原因檢查)
  python main.py --cli tune <log.bin> --segment 1         # PID 調參建議
  python main.py --cli tune --scenario p_high --slow      # PID 調參模擬情境(10 Hz 記錄)
  python main.py --cli flowcal <log.bin> --segment 1      # 光流校準回放:FLOW_ORIENT_YAW / FLOW_FXSCALER / FLOW_FYSCALER
  python main.py --cli flowcal --sim-flow ofca --param flow.param   # 光流校準模擬資料(含飛控內建校準)
  python main.py --cli mavlog --ports                     # 列出 COM 口
  python main.py --cli mavlog --port COM5                 # 列出飛控上的 log(MAVLink;飛機要上鎖)
  python main.py --cli mavlog --port COM5 --get latest --out logs   # 下載最新一份(也可 --get 3 7 / all)
  python main.py --cli mavlog --port COM7 --baud 57600 --get latest # 經數傳下載;tcp:127.0.0.1:5760 = SITL
"""
from __future__ import annotations

import argparse
import codecs
import sys
import unicodedata
from typing import Any

from core import align as align_mod
from core import clock, ekfsrc, logio, pipeline, sim, sim_tuning, sync, timeline
from core.types import EV_RESET, KIND_LABEL

_MAX_MODE_LINES = 40

# ---- 輸出編碼:輸出導向檔案 / 管線時 Python 用系統編碼(繁中 Windows = cp950),報告裡的 ≤ ≥ ² µ − ⚠ 編不了,
# print 會丟 UnicodeEncodeError 中斷整個指令(真正的主控台視窗走 Unicode API,不受影響)。
# 編不了的字依序試:相近字 → NFKC 正規化 → '?'(每個候選都先確認目標編碼編得出來)。
_STDIO_ERRORS = "vio_ate_stdio_subst"
_STDIO_SUBST = {"≤": "≦", "≥": "≧", "−": "-", "µ": "μ", "²": "^2", "³": "^3", "¹": "^1", "≈": "≒", "⇒": "=>",
                "↔": "<->", "⚠": "!", "✓": "√", "✗": "╳", "∧": " and ", "∨": " or ", "∈": " in ", "‖": "||",
                "≪": "<<", "・": "·", "⁻": "-", "₊": "+", "ᵀ": "^T", "∝": "~", "½": "1/2"}
_UTF_ENCODINGS = ("utf-8", "utf8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "utf-32")


def _stdio_subst(err: UnicodeError):
    if not isinstance(err, UnicodeEncodeError):
        raise err
    out = []
    for ch in err.object[err.start:err.end]:
        for cand in (_STDIO_SUBST.get(ch), unicodedata.normalize("NFKC", ch), "?"):
            if not cand or cand == ch:
                continue
            try:
                cand.encode(err.encoding)
            except UnicodeEncodeError:
                continue
            out.append(cand)
            break
    return "".join(out), err.end


def _safe_stdio() -> None:
    """stdout / stderr 不是 UTF 編碼時,改用 _stdio_subst 處理編不了的字(其餘內容與編碼不變)。"""
    try:
        codecs.lookup_error(_STDIO_ERRORS)
    except LookupError:
        codecs.register_error(_STDIO_ERRORS, _stdio_subst)
    for s in (sys.stdout, sys.stderr):
        enc = str(getattr(s, "encoding", "") or "").lower().replace("_", "-")
        if not enc or enc in _UTF_ENCODINGS or not hasattr(s, "reconfigure"):
            continue
        try:
            s.reconfigure(errors=_STDIO_ERRORS)
        except (AttributeError, ValueError, OSError):
            pass


def _load(args):
    sim_flow_kind = getattr(args, "sim_flow", None)
    if sim_flow_kind:
        from core import sim_flow
        return sim_flow.make_flow_sim(ofca=sim_flow_kind == "ofca")[0]
    scenario = getattr(args, "scenario", None)
    if scenario:
        slow = getattr(args, "slow", False)
        return sim_tuning.make_tuning_sim(scenario, fast_log=not slow, pid_log=not slow)[0]
    if args.sim_multi:
        return sim.make_multi_flight_sim()[0]
    if args.sim:
        return sim.make_sim_logdata()
    if not args.log:
        raise SystemExit("請指定 .bin 檔,或用 --sim / --sim-multi 跑模擬資料")
    return logio.load_bin(args.log)


def _print_sources(logdata):
    print(f"資料來源:{logdata.path or '(模擬)'}")
    wc = clock.wall_clock(logdata)
    if wc is not None:
        a, b = wc.local_at(logdata.t_base), wc.local_at(logdata.t_last)
        print(f"記錄時間:{clock.format_local(a)} ~ {clock.format_local(b, a.date() != b.date())}"
              f"(本機時區 {a.strftime('%Z') or a.strftime('%z')})")
    print(f"時長 {logdata.duration:.1f} s"
          + (f",ENU 原點 {logdata.origin_desc}" if logdata.origin_desc else ""))
    print(f"{'名稱':<18}{'座標框':<12}{'樣本':>8}{'速率':>9}")
    for name, s in logdata.sources.items():
        print(f"{name:<18}{KIND_LABEL[s.kind]:<12}{s.n:>8}{s.rate_hz:>7.1f} Hz")
    for n in logdata.notes:
        print(f"  註:{n}")


def _seg_text(seg, tb: float) -> str:
    flags = [f for f, on in (("ARM 事件遺失、起點推定", seg.open_start), ("未 DISARM", seg.open_end)) if on]
    return (f"{seg.label:<7}{seg.t0 - tb:>9.1f} ~ {seg.t1 - tb:>8.1f} s"
            f"(時長 {seg.duration:.1f} s)" + (f" [{'、'.join(flags)}]" if flags else ""))


def _print_timeline(logdata):
    """ARM 飛行段、模式切換、VIO 重置(時間皆相對 log 起點)。"""
    tb = logdata.t_base
    segs = logdata.segments
    print()
    if segs:
        print(f"ARM 飛行段:{len(segs)} 段(秒,相對 log 起點)")
        for sg in segs:
            print("  " + _seg_text(sg, tb))
    else:
        print("ARM 飛行段:無(log 中沒有 ARM / DISARM 事件)")

    modes = timeline.mode_changes(logdata.events)
    print(f"飛行模式切換:{len(modes)} 筆" if modes else "飛行模式切換:無")
    for e in modes[:_MAX_MODE_LINES]:
        print(f"  {e.t - tb:>9.1f} s  {e.label}")
    if len(modes) > _MAX_MODE_LINES:
        print(f"  …還有 {len(modes) - _MAX_MODE_LINES} 筆")

    resets = [e for e in logdata.events if e.kind == EV_RESET]
    print(f"VIO 重置:{len(resets)} 次" if resets else "VIO 重置:無")
    for e in resets:
        print(f"  {e.t - tb:>9.1f} s  {e.label}")


def _add_source_args(p):
    p.add_argument("log", nargs="?")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--sim", action="store_true", help="改用模擬資料(單次 ARM)")
    g.add_argument("--sim-multi", action="store_true",
                   help="改用多航段模擬資料(開機到關機一份 log,兩次起降 + VIO 重置)")


def _pid(rest: list[str]) -> int:
    """`--cli pid <子指令> …`:原樣交給 pid_advisor(離線唯讀;不載入位置 log)。
    唯一的例外是 ``pid card``(摘要圖):要畫圖(matplotlib),在這裡攔下來,``pid_advisor.__main__`` 的匯入閉包維持不含 Qt / matplotlib。"""
    if rest[:1] == ["card"]:
        return _pid_card(rest[1:])
    from pid_advisor.__main__ import main as pid_main
    return int(pid_main(rest) or 0)


def _pid_card_load(log_path: str):
    """``LogData``:``LogIndex.open_dataflash(log_path)``(先看檔頭、``allow_fallback=False``,**永不**呼叫 ``mavutil.mavlink_connection``)→
    ``logio.logdata_from_index(index, log_path)``。``logio.load_bin`` 就是 ``LogIndex.open`` + 這一步,所以 ``t_base`` 與 GUI 相同(D4);
    不用 ``load_bin``:它的 ``LogIndex.open`` 預設允許後備,不是 DataFlash 的檔會被交給 ``mavlink_connection``(依字串派送 UDP / 執行檔案)。
    開檔失敗一律是 ``OSError`` / ``ValueError``:``FileNotFoundError``、``NotDataFlash``、``CorruptDataFlash`` 原樣;``allow_fallback=False`` 原樣
    重新丟出的索引器例外(``AttributeError`` / ``TypeError`` / ``KeyError`` / ``IndexError``、pymavlink 的 ``Exception``『Unsupported format char』…)
    包成 ``ValueError``——``_pid_card`` 印『無法讀取 log』、結束碼 2,不印 traceback。"""
    from core.dflog import LogIndex
    try:
        index = LogIndex.open_dataflash(log_path)
    except (OSError, ValueError):
        raise
    except Exception as e:  # noqa: BLE001 — 二進位專用開檔只讀這個檔:任何失敗都是『這個檔讀不了』
        raise ValueError(f"{type(e).__name__}: {e}") from e
    return logio.logdata_from_index(index, log_path)


def _pid_card_analyze(log_path: str, vehicle: str | None = None):
    """``(SummaryModel, SeriesSink, 各階段的錯誤)``:``_pid_card_load(log_path)``(``LogIndex.open_dataflash`` → ``logio.logdata_from_index``,
    與 GUI 載入的 ``LogData`` 相同,所以 ``t_base`` 相同)→ ``DataFlashLog.from_index``(共用索引)→ ``api.analyze_all``(rate 的 ``SeriesSink`` 給主圖)→
    ``build_summary``。"""
    from core.pid_summary import build_summary
    from pid_advisor import api
    from pid_advisor.dflog import DataFlashLog
    ld = _pid_card_load(log_path)
    index: Any = ld.index                      # 二進位專用開檔建的 LogIndex(只讀;共用,不開第二份)
    dlog = DataFlashLog.from_index(index, ld.path, vehicle=vehicle)
    sink = api.SeriesSink()
    try:
        run = api.analyze_all(dlog, ctx=api.RunContext(sink=sink))
        prof = dlog.profile
    finally:
        dlog.close()
    model = build_summary({k: p.data for k, p in run.products.items()}, (), prof, ld.t_base, failed=dict(run.errors))
    return model, sink, dict(run.errors)


def _pid_card_model(log_path: str, vehicle: str | None = None):
    """``(SummaryModel, SeriesSink)``:LogIndex.open_dataflash(log_path) → logio.logdata_from_index(index, log_path) →
    DataFlashLog.from_index(ld.index, ld.path, vehicle=vehicle) → api.analyze_all(dlog, ctx=api.RunContext(sink=sink)) →
    build_summary({k: p.data}, (), dlog.profile, ld.t_base, failed=run.errors)。
    t_base 與 GUI 相同(LogData.t_base,core/types.py;``logio.load_bin`` = ``LogIndex.open`` + ``logdata_from_index``),所以 CLI 與 GUI 的卡片是同一個 SummaryModel。"""
    model, sink, _errors = _pid_card_analyze(log_path, vehicle)
    return model, sink


def _pid_card(rest: list[str]) -> int:
    """``--cli pid card <log> --png <檔>``:PID 摘要圖(16:9 圖卡,恰好 1600×900)。輸出目錄與其他 PID 子指令同一套安全檢查(不寫在原始 log 旁邊)。
    ``--png`` 不是 ``.png`` 結尾就補上(``card`` → ``card.png``、``card.jpg`` → ``card.jpg.png``),目錄(含結尾分隔符號)拒絕;印出的是實際寫出的路徑。"""
    from pathlib import Path
    p = argparse.ArgumentParser(prog="aesil_log_viewer --cli pid card",
                                description="PID 調參顧問的摘要圖(1600×900 PNG;離線唯讀,不寫在原始 log 旁邊;與 GUI『PID 調參』分頁的摘要卡同一個模型)")
    p.add_argument("log", help="DataFlash .BIN")
    p.add_argument("--png", required=True, help="摘要圖存成這個 PNG(不是 .png 結尾會補上 .png;所在目錄不可以是 log 所在的目錄或放著原始 log 的目錄)")
    p.add_argument("--vehicle", choices=("copter", "quadplane"), help="手動改判機型(預設依 log 自動偵測)")
    args = p.parse_args(rest)                  # 參數錯誤 → SystemExit(2)
    # --png 先正規化一次,之後的目錄檢查、存檔、印出的路徑都用它:
    # 結尾是分隔符號 / 本身是目錄 → 拒絕(否則 Path 去掉結尾分隔符號後 .parent 變成上一層、檢查的不是實際寫入的目錄,matplotlib 卻寫出 <目錄>\.png);
    # 不是 .png 結尾(不分大小寫)就補上 .png(與 GUI 匯出的 ``exporting.ensure_suffix("card_png", …)`` 同一條規則;不匯入 ui.pid,CLI 的匯入閉包不變)
    raw_png = str(args.png)
    png = raw_png if raw_png.lower().endswith(".png") else raw_png + ".png"
    if raw_png.endswith(("/", "\\")) or Path(raw_png).is_dir() or Path(png).is_dir():
        print(f"--png 必須是 PNG 檔名,不是目錄:{raw_png}", file=sys.stderr)
        return 2
    from pid_advisor import api
    out = Path(png).parent
    try:
        api.check_output_dir([args.log], out, label="--png")
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    try:
        model, sink, errors = _pid_card_analyze(args.log, args.vehicle)
    except (OSError, ValueError) as e:
        print(f"無法讀取 log:{e}", file=sys.stderr)
        return 2
    for stage, msg in errors.items():
        print(f"{stage} 分析失敗:{str(msg).splitlines()[0] if msg else ''}", file=sys.stderr)
    from ui import pid_card                    # 純 matplotlib(Agg),不需要 Qt
    try:
        written = pid_card.save_card_png(model, png, sinks={"rate": sink})
    except Exception as e:  # noqa: BLE001 — 摘要圖失敗只回報(同 _crash 的 --png)
        print(f"無法輸出摘要圖:{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"已寫出 {written}")
    return 0


def main(argv=None) -> int:
    _safe_stdio()
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] == "pid":        # pid_advisor 有自己的子指令與參數:不經過這裡的 argparse
        return _pid(raw[1:])
    p = argparse.ArgumentParser(prog="aesil_log_viewer --cli", description="VIO/GPS ATE 分析")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pid", help="PID 調參顧問(ArduPlane QuadPlane,離線唯讀):inventory / params / segments / rate / "
                               "balance / yaw / compare;用法見 `--cli pid --help`;摘要圖 `pid card <log> --png <file>`")

    pi = sub.add_parser("info", help="列出 log 中的位置來源、ARM 飛行段與事件")
    _add_source_args(pi)

    pa = sub.add_parser("ate", help="計算 ATE")
    _add_source_args(pa)
    pa.add_argument("--ref", default="GPS", help="參考來源名稱(預設 GPS)")
    pa.add_argument("--est", default="VISP", help="估測來源名稱(預設 VISP)")
    pa.add_argument("--align", default="se3",
                    choices=[k for k, _ in align_mod.ALIGN_METHODS], help="空間對齊方式")
    pa.add_argument("--offset", type=float, default=0.0, help="時間偏移(秒)")
    pa.add_argument("--auto-offset", action="store_true", help="自動估測時間偏移")
    pa.add_argument("--t0", type=float, help="分析起點(秒,相對 log 起點)")
    pa.add_argument("--t1", type=float, help="分析終點(秒,相對 log 起點)")
    pa.add_argument("--segment", type=int, metavar="N",
                    help="只分析第 N 個 ARM 飛行段(1 起算;不可與 --t0/--t1 併用)")
    pa.add_argument("--max-gap", type=float, default=0.5, help="內插間隙上限(秒)")
    pa.add_argument("--csv", help="匯出逐點誤差 CSV")
    pa.add_argument("--report", help="匯出文字報告")

    pe = sub.add_parser("ekfsrc", help="EKF 來源檢查:來源組設定、使用中的來源組、GPS 洩漏係數")
    _add_source_args(pe)
    pe.add_argument("--vio", default="VISP", help="VIO 位置來源名稱(預設 VISP)")
    pe.add_argument("--gps", default="GPS", help="GPS 來源名稱(預設 GPS)")
    pe.add_argument("--ekf", help="EKF 輸出來源名稱(預設 POS,其次 XKF1)")
    pe.add_argument("--report", help="把文字報告寫到檔案")

    pc = sub.add_parser("crash", help="失事 / 失效原因分析:終點判定、假說排名、時間軸、建議")
    _add_source_args(pc)
    pc.add_argument("--report", help="把文字報告寫到檔案")
    pc.add_argument("--json", help="把完整結果(含全部偵測結果)寫成 JSON")
    pc.add_argument("--png", help="把摘要圖(16:9 圖卡,1600×900)存成 PNG")

    pt = sub.add_parser("tune", help="PID 調參建議(追蹤誤差、震盪 → 參數調整方向)")
    _add_source_args(pt)
    pt.add_argument("--scenario", choices=list(sim_tuning.SCENARIOS),
                    help="改用 PID 調參模擬情境:" + "、".join(sim_tuning.SCENARIOS))
    pt.add_argument("--slow", action="store_true", help="模擬情境用一般 log 的 10 Hz 記錄(無 PID 記錄)")
    pt.add_argument("--t0", type=float, help="分析起點(秒,相對 log 起點)")
    pt.add_argument("--t1", type=float, help="分析終點(秒,相對 log 起點)")
    pt.add_argument("--segment", type=int, metavar="N", help="只分析第 N 個 ARM 飛行段(1 起算)")
    pt.add_argument("--param", help="把有建議值的參數寫成 .param 檔")
    pt.add_argument("--report", help="把文字報告寫到檔案")

    pf = sub.add_parser("flowcal", help="光流校準回放(HereFlow 等):由 log 重算 FLOW_ORIENT_YAW / FLOW_FXSCALER / "
                                         "FLOW_FYSCALER(+ EK3_FLOW_DELAY),回放飛控內建校準(OFCA),檢查 EK3_SRC 設定")
    _add_source_args(pf)
    pf.add_argument("--sim-flow", nargs="?", const="basic", choices=["basic", "ofca"],
                    help="改用光流校準模擬資料(basic:安裝角差 3°、尺度 +7 %% / −5 %%;ofca:含飛控內建校準)")
    pf.add_argument("--ref", default="auto", choices=[k for k, _ in __import__("core.flowcal", fromlist=["x"]).REF_CHOICES],
                    help="參考速度(預設 auto:GPS → VISV → VISP → XKF1;none = 只看旋轉)")
    pf.add_argument("--t0", type=float, help="分析起點(秒,相對 log 起點)")
    pf.add_argument("--t1", type=float, help="分析終點(秒,相對 log 起點)")
    pf.add_argument("--segment", type=int, metavar="N", help="只分析第 N 個 ARM 飛行段(1 起算)")
    pf.add_argument("--param", help="把建議值寫成 .param 檔")
    pf.add_argument("--report", help="把文字報告寫到檔案")

    pm = sub.add_parser("mavlog", help="經 MAVLink(COM 口 / USB / 數傳;tcp: = SITL;sim:// = 模擬飛控)"
                                       "列出或下載飛控上的 log")
    pm.add_argument("--ports", action="store_true", help="只列出電腦上的 COM 口")
    pm.add_argument("--port", help="連接埠:COM5、tcp:127.0.0.1:5760、sim://")
    pm.add_argument("--baud", type=int, default=__import__("core.mavlog", fromlist=["x"]).DEFAULT_BAUD,
                    help="鮑率(預設 115200;USB 直連不影響,數傳通常 57600)")
    pm.add_argument("--get", nargs="+", metavar="ID", help="要下載的 log:latest / all / 編號(可多個)")
    pm.add_argument("--out", help="下載到哪個資料夾(預設 ~/Documents/aesil_log_viewer_logs)")
    pm.add_argument("--overwrite", action="store_true", help="已有同名同大小的檔案也重新下載")

    args = p.parse_args(argv)
    if args.cmd == "mavlog":
        return _mavlog(args)
    if args.cmd in ("ate", "tune", "flowcal") and args.segment is not None and (args.t0 is not None or args.t1 is not None):
        print("--segment 不能與 --t0 / --t1 同時使用", file=sys.stderr)
        return 2
    try:
        logdata = _load(args)
    except (OSError, ValueError) as e:
        print(f"無法讀取 log:{e}", file=sys.stderr)
        return 2

    if args.cmd == "info":
        _print_sources(logdata)
        _print_timeline(logdata)
        return 0
    if args.cmd == "tune":
        return _tune(args, logdata)
    if args.cmd == "ekfsrc":
        return _ekfsrc(args, logdata)
    if args.cmd == "crash":
        return _crash(args, logdata)
    if args.cmd == "flowcal":
        return _flowcal(args, logdata)

    for which, name in (("--ref", args.ref), ("--est", args.est)):
        if name not in logdata.sources:
            print(f"找不到來源 {name}({which});可用:{', '.join(logdata.sources)}", file=sys.stderr)
            return 2

    tb = logdata.t_base
    t0 = tb + args.t0 if args.t0 is not None else None
    t1 = tb + args.t1 if args.t1 is not None else None
    if args.segment is not None:
        segs = logdata.segments
        if not 1 <= args.segment <= len(segs):
            if segs:
                avail = "\n".join("  " + _seg_text(sg, tb) for sg in segs)
                print(f"沒有第 {args.segment} 個 ARM 飛行段;可用(1~{len(segs)}):\n{avail}",
                      file=sys.stderr)
            else:
                print(f"沒有第 {args.segment} 個 ARM 飛行段:這份 log 沒有 ARM / DISARM 事件",
                      file=sys.stderr)
            return 2
        seg = segs[args.segment - 1]
        t0, t1 = seg.t0, seg.t1
        print(f"分析 {_seg_text(seg, tb)}")

    where = f"第 {args.segment} 個 ARM 飛行段" if args.segment is not None else "所選區間"
    offset = args.offset
    try:
        if args.auto_offset:
            rt, rp, et, ep = pipeline.get_enu_pair(logdata, args.ref, args.est, t0, t1)
            offset, corr = sync.find_time_offset(rt, rp, et, ep, search_s=5.0)
            print(f"自動時間偏移:{offset * 1000:+.0f} ms(相關係數 {corr:.3f})")
        res = pipeline.compute(
            logdata, args.ref, args.est, t0=t0, t1=t1,
            offset_s=offset, method=args.align, max_gap_s=args.max_gap)
    except ValueError as e:
        print(f"無法計算 ATE({where}):{e}", file=sys.stderr)
        return 2

    print()
    print(pipeline.format_report(res, logdata))

    if args.csv:
        pipeline.save_csv(res, logdata, args.csv)
        print(f"\n已寫出 {args.csv}")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(pipeline.format_report(res, logdata))
        print(f"已寫出 {args.report}")
    return 0


def _crash(args, logdata) -> int:
    from core.crash import engine
    rep = engine.analyze(logdata)
    text = rep.format_text()
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\n已寫出 {args.report}")
    if args.json:
        import json
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rep.to_dict(), f, ensure_ascii=False, indent=1, default=float)
        print(f"已寫出 {args.json}")
    if getattr(args, "png", None):
        from ui import crash_card          # 純 matplotlib(Agg),不需要 Qt
        try:
            crash_card.save_card_png(rep, logdata, args.png)
        except Exception as e:  # noqa: BLE001 — 文字報告已經印出 / 寫出,摘要圖失敗只回報
            print(f"無法輸出摘要圖:{type(e).__name__}: {e}", file=sys.stderr)
            return 1
        print(f"已寫出 {args.png}")
    return 0


def _ekfsrc(args, logdata) -> int:
    info = ekfsrc.inspect(logdata)
    res, why = None, ""
    try:
        res = ekfsrc.leak_analysis(logdata, args.vio, args.gps, args.ekf)
    except ValueError as e:
        why = str(e)
    ekfsrc.apply_leak(info, res)
    text = ekfsrc.format_report(logdata, info, res)
    if res is None:
        text += f"\n註:沒有算洩漏係數({why})"
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\n已寫出 {args.report}")
    return 0


def _mavlog(args) -> int:
    """列出 / 下載飛控上的 log(MAVLink LOG_REQUEST_LIST / LOG_REQUEST_DATA)。"""
    from core import mavlog
    if args.ports:
        ports = mavlog.list_ports()
        if not ports:
            print("沒有找到 COM 口(或沒有安裝 pyserial)")
        for q in ports:
            print(("* " if q.likely_fc else "  ") + q.label())
        return 0
    if not args.port:
        print("請用 --port 指定連接埠(" + mavlog.URL_HELP + ");--ports 列出 COM 口", file=sys.stderr)
        return 2
    last_line = [0.0]

    def on_text(t):
        print(f"  飛控:{t}")

    def prog(done, total, rate):
        import time as _t
        now = _t.monotonic()
        if now - last_line[0] < 1.0 and done < total:
            return
        last_line[0] = now
        pct = 100.0 * done / total if total else 100.0
        left = (total - done) / rate if rate > 0 and done < total else 0.0
        eta = f",剩約 {left:.0f} s" if left >= 1 else ""
        print(f"  {pct:5.1f} %  {mavlog.human_size(done)} / {mavlog.human_size(total)}"
              f"({mavlog.human_size(rate)}/s{eta})", flush=True)

    try:
        client = mavlog.MavLogClient.open(args.port, args.baud, on_text=on_text)
    except mavlog.MavLogError as e:
        print(e, file=sys.stderr)
        return 2
    try:
        v = client.wait_vehicle()
        print(f"已連線 {client.name}:{v.describe()}")
        entries = client.list_logs()
        if not entries:
            print("飛控上沒有 log")
            return 0
        if not args.get:
            print(f"{'編號':>6}  {'時間':<20}{'大小':>10}")
            for e in entries:
                print(f"{e.id:>6}  {e.when_text():<20}{e.size_text():>10}" + ("  (空)" if e.size == 0 else ""))
            print("\n下載:加 --get latest / all / 編號")
            return 0
        out_dir = args.out or mavlog.default_download_dir()
        todo = mavlog.pick_entries(entries, args.get)
        for e in todo:
            print(f"下載 log {e.id}({e.when_text()},{e.size_text()})→ {out_dir}")
            res = client.download_to_dir(e, out_dir, skip_existing=not args.overwrite, progress=prog)
            print("  " + res.summary())
            print(f"  {res.path}")
        return 0
    except KeyboardInterrupt:
        print("已中斷", file=sys.stderr)
        return 130
    except mavlog.MavLogError as e:
        print(e, file=sys.stderr)
        return 2
    finally:
        client.close()


def _flowcal(args, logdata) -> int:
    """光流校準回放:分析範圍 = --segment / --t0 --t1 / 整份 log(只用離地、品質 > 0 的樣本)。"""
    from core import flowcal
    tb = logdata.t_base
    t0 = tb + args.t0 if args.t0 is not None else None
    t1 = tb + args.t1 if args.t1 is not None else None
    if args.segment is not None:
        segs = logdata.segments
        if not 1 <= args.segment <= len(segs):
            print(f"沒有第 {args.segment} 個 ARM 飛行段(共 {len(segs)} 段)", file=sys.stderr)
            return 2
        seg = segs[args.segment - 1]
        t0, t1 = seg.t0, seg.t1
        print(f"分析 {_seg_text(seg, tb)}")
    res = flowcal.analyze(logdata, t0, t1, ref=args.ref)
    text = flowcal.format_report(logdata, res)
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\n已寫出 {args.report}")
    if args.param:
        if not res.ok or res.suggested is None:
            print("沒有建議值,未寫出 .param", file=sys.stderr)
            return 2
        with open(args.param, "w", encoding="utf-8", newline="\n") as f:
            f.write(flowcal.param_file(res))
        print(f"已寫出 {args.param}")
    return 0 if res.ok else 2


def _tune(args, logdata) -> int:
    """PID 調參建議:分析範圍 = --segment / --t0 --t1 / 整份 log 的飛行部分。"""
    from core import tuning
    tb = logdata.t_base
    t0 = tb + args.t0 if args.t0 is not None else None
    t1 = tb + args.t1 if args.t1 is not None else None
    if args.segment is not None:
        segs = logdata.segments
        if not 1 <= args.segment <= len(segs):
            print(f"沒有第 {args.segment} 個 ARM 飛行段(共 {len(segs)} 段)", file=sys.stderr)
            return 2
        seg = segs[args.segment - 1]
        t0, t1 = seg.t0, seg.t1
        print(f"分析 {_seg_text(seg, tb)}")
    try:
        rep = tuning.analyze(logdata, t0, t1)
    except ValueError as e:
        print(f"無法分析:{e}", file=sys.stderr)
        return 2
    text = tuning.format_report_text(rep, tb)
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\n已寫出 {args.report}")
    if args.param:
        with open(args.param, "w", encoding="utf-8") as f:
            f.write(rep.param_file())
        print(f"已寫出 {args.param}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
