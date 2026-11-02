"""真實飛行 log 的釘選:以大小 + sha256 固定「測試/黃金母帶用的是哪一份檔案」。

Hero(ArduPlane QuadPlane,20 MB)放在 git 忽略的 ``var/``,8 個 ArduCopter log(117~124,合計約 2.17 GB)放在 git 忽略的 ``output/*.BIN``。
這些檔案**不進版控**(R16/R18),所以:

* 檔案**不存在** → 測試乾淨地略過(``require()`` 呼叫 ``pytest.skip``;``present()`` 回 False);
* 檔案存在但**大小或 sha256 不符** → 不略過,視為錯誤(``require()`` 呼叫 ``pytest.fail``;``problems()`` 列出原因)——
  被悄悄換掉的 log 比缺檔更危險,黃金母帶會對錯的資料比對。

大小檢查很便宜(``stat``),每次 ``require()`` 都做;sha256 要讀完整檔(2.2 GB 約數秒),預設只在 ``full=True`` 或環境變數
``REAL_LOGS_FULL_SHA=1`` 時做,同一個行程內每個檔案只算一次。

命令列:``python tests/real_logs.py``(列出狀態與大小檢查)、``python tests/real_logs.py --full``(含 sha256 驗證;有任何不符就回傳 1)。
備份與清單見 ``docs/DATA_MANIFEST.md``;基準備份資料夾的 SHA256_MANIFEST.txt 記錄同一組雜湊。
"""

from __future__ import annotations

import functools
import hashlib
import os
import sys
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class RealLog:
    key: str          # 'hero' 或 '117'…'124'
    rel: str          # 相對專案根的路徑(正斜線)
    size: int         # 位元組
    sha256: str
    vehicle: str      # 'quadplane' / 'multicopter'
    note: str

    @property
    def path(self) -> Path:
        return ROOT / self.rel


HERO_RAW_DIR = "var/pid_advisor/flights/20261026_hero_01/raw"

LOGS: dict[str, RealLog] = {
    "hero": RealLog("hero", f"{HERO_RAW_DIR}/2026-10-26 15-32-54.bin", 20_755_925,
                    "d1d9c093abce994671012560a474f4dd9b5021d359320c3c34c3892d2458da52", "quadplane",
                    "Hero VTOL V4.6.3(ArduPlane QuadPlane),唯一的 QuadPlane 實機 log"),
    "117": RealLog("117", "output/00000117.BIN", 173_858_816, "5a31087719203997dbfa4b88b0fded66993c2ba896829692f2f3bbabd89aa999", "multicopter", "ArduCopter 地面(從未解鎖)測試 log"),
    "118": RealLog("118", "output/00000118.BIN", 120_074_240, "7d0fbd665dc956d53d884c9893d1b1f488ef00ffd51f0d447d40d2a8c6ed0e54", "multicopter", "ArduCopter 地面(從未解鎖)測試 log"),
    "119": RealLog("119", "output/00000119.BIN", 130_494_464, "c558c557b939dafc5bb95cbff1eb53a45a20caad05933b5e07236be154cbd548", "multicopter", "ArduCopter 地面(從未解鎖)測試 log"),
    "120": RealLog("120", "output/00000120.BIN", 15_519_744, "a77c2e6b99bcbbedebbdcf44fab574c77a12ed09ea46cd067c3005fa13cb5d56", "multicopter", "ArduCopter 短 log(約 61 s,從未解鎖)"),
    "121": RealLog("121", "output/00000121.BIN", 1_055_481_856, "702807f791dd4ac93c633b87cd5caee8ab9eb647a10e476b986b1c7ff7b92a72", "multicopter", "hexa X 飛行 log(解鎖 243.9~633.1 s);1 GB,載入約 3 GB RAM"),
    "122": RealLog("122", "output/00000122.BIN", 195_448_832, "4f344d0d831e172972b0c1510bfb6c8f053926172233bea7dfa72999f765f37f", "multicopter", "ArduCopter 地面(從未解鎖)測試 log"),
    "123": RealLog("123", "output/00000123.BIN", 96_686_080, "751eca0bd84ce3d75ed2ae8de61a9f8cf3496818483709db9092feebf7b92661", "multicopter", "ArduCopter 地面(從未解鎖)測試 log"),
    "124": RealLog("124", "output/00000124.BIN", 382_394_368, "23817f07b8dfe28e359d31efa581af415b6d055b4bc6d2557441b41eaca012f9", "multicopter", "hexa X 飛行 log(兩次解鎖:343.4~627.3 s、881.3~1270.3 s)"),
}
HERO = LOGS["hero"]
COPTER_KEYS = ("117", "118", "119", "120", "121", "122", "123", "124")
COPTER = {k: LOGS[k] for k in COPTER_KEYS}
#: Hero 旁邊的 .param(黃金母帶 params 子指令的輸入)
HERO_PARAM = RealLog("hero_param", f"{HERO_RAW_DIR}/hero.param", 22_580, "a83fdc08ecabd6f28a69cfc1675252c34e3d7b23239172c1dbfa6e44dbb76639", "quadplane", "Hero 的參數檔")


def get(key: str) -> RealLog:
    try:
        return LOGS[str(key)]
    except KeyError:
        raise KeyError(f"未知的真實 log:{key!r}(可用:{', '.join(LOGS)})") from None


def present(key: str) -> bool:
    """檔案是否存在(不檢查內容)。"""
    return get(key).path.is_file()


@functools.lru_cache(maxsize=None)
def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def problems(key: str, *, full: bool = False) -> list[str]:
    """檔案存在時,大小(以及 full=True 時 sha256)和釘選值的差異;不存在回 ['缺檔']。空 list = 完全相符。"""
    lg = get(key)
    p = lg.path
    if not p.is_file():
        return ["缺檔"]
    out = []
    size = p.stat().st_size
    if size != lg.size:
        out.append(f"大小 {size} != 釘選 {lg.size}")
    if full or os.environ.get("REAL_LOGS_FULL_SHA") == "1":
        sha = sha256_of(str(p))
        if sha != lg.sha256:
            out.append(f"sha256 {sha} != 釘選 {lg.sha256}")
    return out


def require(key: str, *, full: bool = False) -> Path:
    """測試用:缺檔 → ``pytest.skip``;大小/sha256 不符 → ``pytest.fail``;否則回傳絕對路徑。"""
    import pytest

    pr = problems(key, full=full)
    if pr == ["缺檔"]:
        pytest.skip(f"真實 log {key} 不在這台機器上({get(key).rel};不進版控)")
    if pr:
        pytest.fail(f"真實 log {key} 與釘選值不符(被換掉了?):{'; '.join(pr)}")
    return get(key).path


def skip_reason(key: str) -> str:
    """給 ``@pytest.mark.skipif(not real_logs.present(k), reason=real_logs.skip_reason(k))`` 用。"""
    return f"真實 log {key} 不在這台機器上({get(key).rel};不進版控)"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    full = "--full" in args
    bad = 0
    for k in LOGS:
        pr = problems(k, full=full)
        lg = LOGS[k]
        status = "OK" if not pr else ("MISSING" if pr == ["缺檔"] else "MISMATCH")
        if status == "MISMATCH":
            bad += 1
        print(f"{status:8s} {k:5s} {lg.size:>13,d} B  {lg.rel}" + (f"  <- {'; '.join(pr)}" if pr and status == "MISMATCH" else ""))
    print(f"(sha256 {'已驗證' if full else '未驗證,加 --full'};缺檔不算錯誤,不符才算)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
