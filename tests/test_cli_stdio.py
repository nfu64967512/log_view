"""CLI 輸出編碼:python -m tests.test_cli_stdio 或 pytest tests/test_cli_stdio.py

輸出導向檔案 / 管線時 Python 用系統編碼(繁中 Windows = cp950),報告裡的 ≤ ≥ ² µ − ✓ ⚠ 編不了,以前 print 會丟
UnicodeEncodeError 中斷整個指令(`python main.py --cli crash x.BIN > report.txt`)。cli._safe_stdio() 把編不了的字換成
cp950 有的相近字(≤→≦、²→^2…),中文與其他內容原樣;UTF-8 的串流不動。
"""
from __future__ import annotations

import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cli  # noqa: E402


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


@contextlib.contextmanager
def _stdout(encoding: str):
    buf = io.BytesIO()
    w = io.TextIOWrapper(buf, encoding=encoding, newline="\n")
    old = sys.stdout
    sys.stdout = w
    try:
        yield w, buf
    finally:
        sys.stdout = old
        w.flush()


def test_cp950_substitutes_unencodable_symbols():
    text = "油門 ≥0.9、門檻 ≤3 m/s²、PWM 全距 174 µs、−525 cm/s、≈ 1、✓ 正常 ⚠ 注意、‖x‖"
    with _stdout("cp950") as (w, buf):
        cli._safe_stdio()
        print(text)
        w.flush()
        out = buf.getvalue().decode("cp950")
    check(out == "油門 ≧0.9、門檻 ≦3 m/s^2、PWM 全距 174 μs、-525 cm/s、≒ 1、√ 正常 ! 注意、||x||\n", out)
    print("  cp950:≤≥²µ−≈✓⚠‖ → ≦≧^2μ-≒√!||,中文原樣")


def test_unknown_symbol_falls_back_to_question_mark():
    with _stdout("cp950") as (w, buf):
        cli._safe_stdio()
        print("a ⟂ b")                  # 沒有對應、NFKC 也編不了
        w.flush()
        out = buf.getvalue().decode("cp950")
    check(out == "a ? b\n", out)
    print("  沒有替代字的符號 → '?'(不中斷)")


def test_utf8_stream_untouched():
    with _stdout("utf-8") as (w, buf):
        cli._safe_stdio()
        check(w.errors == "strict", w.errors)
        print("≤ ² µ")
        w.flush()
        out = buf.getvalue().decode("utf-8")
    check(out == "≤ ² µ\n", out)
    print("  UTF-8 串流不改")


def test_cli_crash_report_under_cp950():
    with _stdout("cp950") as (w, buf):
        rc = cli.main(["crash", "--sim"])
        w.flush()
        out = buf.getvalue().decode("cp950")
    check(rc == 0 and "aesil_log_viewer" in out, (rc, out[:200]))
    print(f"  cli crash --sim 在 cp950 stdout 下正常結束({len(out.splitlines())} 行)")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in tests:
        print(f"\n[{fn.__name__}]")
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  !! 失敗:{type(e).__name__}: {e}")
    print(f"\n{'=' * 60}\n{len(tests) - failed}/{len(tests)} 通過")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
