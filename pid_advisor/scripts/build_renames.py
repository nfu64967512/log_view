"""從 ``pid_advisor/knowledge/data/renames.json``（研究代理整理、每條附原始碼行號）產生工具用的精簡改名表
``pid_advisor/data/param_renames.json``。

只收「單一具體參數名、舊名 ≠ 874611a 新名」的條目；含萬用字元、群組寫法（``{…}``、``、``、``*``）或「（不存在）」的條目跳過。
4.6.3 舊名與 4.7.1 名稱只要和 874611a 不同，都各收一筆（``from_version`` 標明）。
用法：``& "C:/Program Files/Python314/python.exe" pid_advisor/scripts/build_renames.py [--check]``（--check：只比對、不寫檔，不同就回 1）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "pid_advisor" / "knowledge" / "data" / "renames.json"
DST = REPO / "pid_advisor" / "data" / "param_renames.json"
_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,15}$")


def _clean(name: str) -> str | None:
    s = re.split(r"[（(]", str(name), maxsplit=1)[0].strip()
    return s if _NAME.match(s) else None


#: renames.json（Q_／INS_ 範圍）沒收、但原廠參數檔會碰到的改名；每筆都已對 874611a 原始碼讀過（2026-10-27）。
SUPPLEMENT: list[dict] = [{
    "old": "ARMING_CHECK",
    "new": "ARMING_SKIPCHK",
    "from_version": "4.6.3",
    "scale": "不是倍率，是語意反相：CHECK＝0 ⇒ SKIPCHK＝−1（全跳過）；CHECK bit0（ALL）＝0 ⇒ SKIPCHK＝(~CHECK)&0x1FFFFE；bit0＝1 ⇒ SKIPCHK＝0",
    "unit_old": "bitmask（列出要做的檢查）",
    "unit_new": "bitmask（列出要跳過的檢查）",
    "auto_converted": "會：開機時 AP_Arming::init() 把舊 key 轉一次（新參數未 configured 時）；用名稱寫入不會換算",
    "status": "原始碼證實",
    "evidence": "874611a:libraries/AP_Arming/AP_Arming.cpp:160（index 8 was CHECK stored as AP_Int32, became SKIPCHK）；"
                "874611a:libraries/AP_Arming/AP_Arming.cpp:195-201（SKIPCHK idx 13）；"
                "874611a:libraries/AP_Arming/AP_Arming.cpp:228-257（PARAM_CONVERSION 4.7 CHECK -> SKIPCHK）；"
                "原廠 Pioneer／Hero 檔 ARMING_CHECK 1 ⇒ aeroplan 4.8 檔 ARMING_SKIPCHK 0，與公式一致",
    "function": "解鎖檢查遮罩",
}]


def build() -> dict:
    rows = json.loads(SRC.read_text(encoding="utf-8"))
    out = []
    for r in rows:
        new = _clean(r.get("new_name_874611a", ""))
        if not new:
            continue
        for ver, key in (("4.6.3", "old_name_463"), ("4.7.1", "name_471")):
            old = _clean(r.get(key, ""))
            if not old or old == new:
                continue
            scale = r.get("scale_old_to_new")
            out.append({
                "old": old,
                "new": new,
                "from_version": ver,
                "scale": scale if ver == "4.6.3" else 1.0,  # 4.7.1→874611a 只有改名（索引相同）
                "unit_old": r.get("unit_old") if ver == "4.6.3" else r.get("unit_new"),
                "unit_new": r.get("unit_new"),
                "auto_converted": r.get("auto_converted_by_firmware"),
                "status": "原始碼證實" if r.get("evidence") else "未驗證",
                "evidence": "；".join(r.get("evidence") or []),
                "function": r.get("function_zh"),
            })
    return {
        "generated_by": "pid_advisor/scripts/build_renames.py",
        "source": "pid_advisor/knowledge/data/renames.json",
        "target_firmware": "ArduPlane V4.8.0-dev 874611aa",
        "note": "用名稱寫入（GCS 載入 .param、PARAM_SET、SITL --defaults）時韌體完全不換算；只有開機時 EEPROM 舊 key 在條件成立下自動換算一次。不可只改名照搬數值。",
        "renames": sorted(out + SUPPLEMENT, key=lambda x: (x["old"], x["from_version"])),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    data = build()
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if a.check:
        same = DST.is_file() and DST.read_text(encoding="utf-8") == text
        print("一致" if same else f"不一致：{DST}")
        return 0 if same else 1
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(text, encoding="utf-8")
    print(f"寫入 {DST}：{len(data['renames'])} 筆")
    return 0


if __name__ == "__main__":
    sys.exit(main())
