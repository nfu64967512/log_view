"""故意做錯的讀取器(變異體),證明黃金母帶 / 對拍真的會失敗——一個不會失敗的比對什麼也證明不了(計畫 Stage 2 驗收 4)。

全部繼承共用讀取器上的 ``pid_advisor.dflog.DataFlashLog``,各做一個『整合時最容易犯』的錯:

  Noisy      read() 的 RATE.R 多加 1e-9                              (微小的數值漂移)
  CensusOff  census() 第一個訊息的 n 多 1                             (metadata 漂移 / 差一)
  Inst0      read() 改走 ``LogIndex.table(name)``                    (依時間排序且**只留最低 instance**:共用 LogIndex 最自然的錯)
  Sorted     read() 依時間排序、instance 全留                          (檔案順序丟了:時間戳倒退的 log 才抓得到)

各自被哪個合成 log 抓到記在 ``CAUGHT_BY``:Inst0 在 Hero 上**抓不到**(Hero 黃金不會發現 table() 的錯),只有 2 個 VIBE instance 的合成 log
(syn_vibe2)抓得到;Sorted 只有時間戳倒退的 syn_t_nonmono 抓得到。所以語料必須包含多 instance 與亂序時間戳的 log。
"""

from __future__ import annotations

import sys
from typing import Any

import numpy as np

sys.dont_write_bytecode = True

from pid_advisor.dflog import DataFlashLog  # noqa: E402


class Noisy(DataFlashLog):
    def read(self, name: str, fields: Any = None, *, physical: bool = False) -> dict[str, np.ndarray]:
        d = dict(super().read(name, fields, physical=physical))
        if name == "RATE" and "R" in d:
            d["R"] = d["R"] + 1e-9
        return d


class CensusOff(DataFlashLog):
    def census(self) -> dict[str, dict[str, Any]]:
        c = super().census()
        for v in c.values():
            v["n"] += 1
            break
        return c


class Inst0(DataFlashLog):
    def read(self, name: str, fields: Any = None, *, physical: bool = False) -> dict[str, np.ndarray]:
        info = self.require(name, tuple(fields or ()))
        tbl = self._ix().table(name)                 # 錯誤示範:依時間排序、只留最低 instance
        cols = list(fields) if fields else [c for c in info.field_names if c != "TimeUS"]
        out = {c: tbl[c].copy() for c in cols if c in tbl}
        out["t"] = tbl["t"].copy()
        return out


class Sorted(DataFlashLog):
    def read(self, name: str, fields: Any = None, *, physical: bool = False) -> dict[str, np.ndarray]:
        d = super().read(name, fields, physical=physical)
        if "t" not in d:
            return d
        o = np.argsort(d["t"], kind="stable")
        return {k: v[o] for k, v in d.items()}


MUTANTS = {"Noisy": Noisy, "CensusOff": CensusOff, "Inst0": Inst0, "Sorted": Sorted}
#: 變異體 → 一定要抓得到它的合成 case(管線層母帶比對)
CAUGHT_BY = {"Noisy": "syn_flight", "CensusOff": "syn_flight", "Inst0": "syn_vibe2", "Sorted": "syn_t_nonmono"}
