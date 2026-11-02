# 凍結的舊 PID 讀取器(整合之前的 pid_advisor/dflog.py,逐位元保留,只多這段說明)。
# 只給對拍用:tests/test_pid_reader_parity.py 與 tests/tools/reader_parity.py 拿它和共用讀取器(LogIndex)上的新轉接器逐欄比對;
# 產品程式碼絕不可 import 它,也不可複製它的解析方式(單一 .bin 解析器 = core/dflog.py,見 test_single_bin_reader)。
# 它自己用 pymavlink DFReader_binary 的 mmap(ACCESS_READ)讀檔,與新轉接器的差異就是整合要證明的東西。
# 與原檔唯一的差別:MissingData / FieldInfo / MessageInfo 三個值型別改從 pid_advisor.dflog 匯入(見下方說明);其餘逐字相同。
"""DataFlash（.BIN）唯讀讀取：欄位、型別、單位一律取自**該 Log 自己的** FMT／FMTU／UNIT／MULT，不假設每份 Log 都一樣。

- 索引用 pymavlink ``DFReader_binary``（它以 ``mmap.ACCESS_READ`` 開檔，只讀）；取值時依索引的位移**向量化**切出整個 message 型別，
  不逐筆建立物件（190 MB 的 SITL Log 幾秒內讀完）。
- 數值換算只套「格式字元層級」的倍率（``c``/``C``/``e``/``E`` ×0.01、``L`` ×1e-7，與 pymavlink 相同）；FMTU 的 mult **不自動套用**，
  只隨欄位回報（``FieldInfo.mult``），因為已知有韌體的 FMTU 與實際寫入值不一致（例：874611a 的 ``RATE.ADes/A``，見 ``firmware.FIELD_UNIT_NOTES``）。
- 缺 message／欄位時丟 ``MissingData``，訊息直接指出缺哪個 message 或欄位。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

#: 格式字元 → (numpy dtype, 格式層級倍率)。對照 pymavlink DFReader.FORMAT_TO_STRUCT；``a`` 是 int16[32]（batch sampler 的 ISBD）。
FORMAT_DTYPES: dict[str, tuple[Any, float | None]] = {
    "a": (("<i2", (32,)), None),
    "b": ("i1", None),
    "B": ("u1", None),
    "g": ("<f2", None),
    "h": ("<i2", None),
    "H": ("<u2", None),
    "i": ("<i4", None),
    "I": ("<u4", None),
    "f": ("<f4", None),
    "n": ("S4", None),
    "N": ("S16", None),
    "Z": ("S64", None),
    "c": ("<i2", 0.01),
    "C": ("<u2", 0.01),
    "e": ("<i4", 0.01),
    "E": ("<u4", 0.01),
    "L": ("<i4", 1.0e-7),
    "d": ("<f8", None),
    "M": ("i1", None),
    "q": ("<i8", None),
    "Q": ("<u8", None),
}
_STRING_FORMATS = frozenset("nNZ")
_HEADER_LEN = 3


# 共用值型別:分析器 ``except MissingData`` 抓的是 pid_advisor.dflog 的那個類別,所以對拍用的舊讀取器必須丟同一個類別
# (定義逐字相同;若各自定義,舊讀取器丟的例外會穿過分析器的 except,管線層的行為就變了——不是讀取器的差異)。
from pid_advisor.dflog import FieldInfo, MessageInfo, MissingData  # noqa: E402,F401


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def is_dataflash_bin(path: Path | str) -> bool:
    """看開頭是不是 DataFlash 封包（0xA3 0x95 後接 FMT 的型別 0x80）。"""
    try:
        with open(path, "rb") as fh:
            head = fh.read(3)
    except OSError:
        return False
    return len(head) == 3 and head[0] == 0xA3 and head[1] == 0x95 and head[2] == 0x80


def _decode(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("utf-8", errors="replace")


@dataclass
class DataFlashLog:
    """唯讀開啟一份 .BIN。用 ``with DataFlashLog(path) as log:``；``verify_unchanged()`` 重算 sha256 確認沒被改動。"""

    path: Path
    sha256: str = ""
    size: int = 0
    _r: Any = field(default=None, repr=False)
    _data: np.ndarray | None = field(default=None, repr=False)
    _infos: dict[str, MessageInfo] = field(default_factory=dict, repr=False)

    def __init__(self, path: Path | str) -> None:
        from pymavlink import DFReader  # 只用檔案讀取器；不 import mavutil 的連線函式

        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(f"找不到 Log：{self.path}")
        if not is_dataflash_bin(self.path):
            raise ValueError(f"不是 DataFlash .BIN（開頭不是 A3 95 80）：{self.path}")
        self.size = self.path.stat().st_size
        self.sha256 = sha256_file(self.path)
        self._r = DFReader.DFReader_binary(str(self.path), zero_time_base=False)
        self._data = np.frombuffer(self._r.data_map, dtype=np.uint8)
        self._infos = {}
        self._build_infos()

    # ---- context ----
    def __enter__(self) -> DataFlashLog:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._data = None
        if self._r is not None:
            try:
                self._r.close()
            except Exception:  # noqa: BLE001  mmap 已關或檔案已不在時不影響
                pass
            self._r = None

    def verify_unchanged(self) -> bool:
        return sha256_file(self.path) == self.sha256

    # ---- schema ----
    def _units_tables(self) -> tuple[dict[str, str], dict[str, float]]:
        units: dict[str, str] = {}
        mults: dict[str, float] = {}
        if "UNIT" in self._r.name_to_id:
            d = self._read_raw("UNIT")
            for i, lab in zip(d["Id"], d["Label"], strict=True):
                units[chr(int(i) & 0xFF)] = _decode(lab)
        if "MULT" in self._r.name_to_id:
            d = self._read_raw("MULT")
            for i, m in zip(d["Id"], d["Mult"], strict=True):
                mults[chr(int(i) & 0xFF)] = float(m)
        return units, mults

    def _build_infos(self) -> None:
        r = self._r
        units, mults = self._units_tables()
        fmtu: dict[int, tuple[str, str]] = {}
        if "FMTU" in r.name_to_id:
            d = self._read_raw("FMTU")
            for t, u, m in zip(d["FmtType"], d["UnitIds"], d["MultIds"], strict=True):
                fmtu[int(t)] = (_decode(u), _decode(m))
        for tid, name in r.id_to_name.items():
            f = r.formats.get(tid)
            if f is None:
                continue
            uids, mids = fmtu.get(tid, ("", ""))
            infos = []
            for i, col in enumerate(f.columns):
                fc = f.format[i] if i < len(f.format) else "?"
                uid = uids[i] if i < len(uids) else None
                mid = mids[i] if i < len(mids) else None
                if uid is None:
                    unit = None
                elif uid == "-":
                    unit = ""
                else:
                    unit = units.get(uid, f"?{uid}")
                infos.append(FieldInfo(name=col, fmt=fc, unit=unit, mult=(mults.get(mid) if mid is not None else None), mult_id=mid))
            count = int(r.counts[tid]) if tid < len(r.counts) and r.counts[tid] > 0 else 0
            self._infos[name] = MessageInfo(name, tid, f.format, int(f.len), tuple(infos), count)

    @property
    def messages(self) -> dict[str, MessageInfo]:
        return dict(self._infos)

    def has(self, name: str, fields: tuple[str, ...] | list[str] = ()) -> bool:
        info = self._infos.get(name)
        if info is None or info.count == 0:
            return False
        return all(f in info.field_names for f in fields)

    def info(self, name: str) -> MessageInfo:
        info = self._infos.get(name)
        if info is None:
            raise MissingData(f"Log 沒有 {name} message 的格式定義（FMT）")
        return info

    def require(self, name: str, fields: tuple[str, ...] | list[str] = ()) -> MessageInfo:
        info = self.info(name)
        if info.count == 0:
            raise MissingData(f"Log 有 {name} 的格式定義但 0 筆資料（可能 LOG_BITMASK 沒開或該模式沒跑到）")
        missing = [f for f in fields if f not in info.field_names]
        if missing:
            raise MissingData(f"{name} 缺欄位 {', '.join(missing)}（有：{', '.join(info.field_names)}）")
        return info

    # ---- data ----
    def _dtype(self, name: str) -> tuple[np.dtype, dict[str, float]]:
        f = self._r.formats[self._r.name_to_id[name]]
        parts: list[tuple[Any, ...]] = []
        scale: dict[str, float] = {}
        for i, col in enumerate(f.columns):
            fc = f.format[i]
            if fc not in FORMAT_DTYPES:
                raise ValueError(f"{name}.{col} 的格式字元 {fc!r} 不支援")
            dt, mult = FORMAT_DTYPES[fc]
            parts.append((col, dt[0], dt[1]) if isinstance(dt, tuple) else (col, dt))
            if mult is not None:
                scale[col] = mult
        return np.dtype(parts), scale

    def _read_raw(self, name: str) -> np.ndarray:
        r = self._r
        tid = r.name_to_id[name]
        offs = r.offsets[tid] if tid < len(r.offsets) else []
        dtype, _ = self._dtype(name)
        if len(offs) == 0:
            return np.zeros(0, dtype=dtype)
        f = r.formats[tid]
        body = int(f.len) - _HEADER_LEN
        if dtype.itemsize != body:
            raise ValueError(f"{name}：FMT 長度 {f.len} 與格式 {f.format!r} 推得的 {dtype.itemsize + _HEADER_LEN} 不符")
        o = np.asarray(offs, dtype=np.int64)
        assert self._data is not None
        o = o[o + _HEADER_LEN + body <= self._data.size]  # 截斷在檔尾的最後一筆不取
        idx = o[:, None] + _HEADER_LEN + np.arange(body, dtype=np.int64)[None, :]
        raw = np.ascontiguousarray(self._data[idx])
        return raw.view(dtype).reshape(-1)

    def read(self, name: str, fields: tuple[str, ...] | list[str] | None = None) -> dict[str, np.ndarray]:
        """取整個 message 型別：{欄位: 陣列}，另附 ``t``（秒，= TimeUS×1e-6）。字串欄位解成 str 陣列；格式層級倍率已套用。"""
        info = self.require(name, tuple(fields or ()))
        raw = self._read_raw(name)
        _, scale = self._dtype(name)
        cols = list(fields) if fields else list(info.field_names)
        if "TimeUS" in info.field_names and "TimeUS" not in cols:
            cols = ["TimeUS", *cols]
        out: dict[str, np.ndarray] = {}
        for c in cols:
            fc = info.field(c).fmt
            v = raw[c]
            if fc in _STRING_FORMATS:
                out[c] = np.array([_decode(bytes(x)) for x in v], dtype=object)
            elif c in scale:
                out[c] = v.astype(np.float64) * scale[c]
            elif v.dtype.kind == "f":
                out[c] = v.astype(np.float64)
            else:
                out[c] = v.copy()
        if "TimeUS" in out:
            out["t"] = out["TimeUS"].astype(np.float64) * 1e-6
        return out

    # ---- convenience ----
    def census(self) -> dict[str, dict[str, Any]]:
        """{message: {n, t0, t1, rate_hz, fields: {name: {unit, mult, fmt}}}}；只列有資料的型別。"""
        out: dict[str, dict[str, Any]] = {}
        for name, info in sorted(self._infos.items()):
            if info.count == 0:
                continue
            entry: dict[str, Any] = {"n": info.count, "fields": {
                f.name: {"fmt": f.fmt, "unit": f.unit, "mult": f.mult} for f in info.fields}}
            if "TimeUS" in info.field_names:
                raw = self._read_raw(name)
                t = raw["TimeUS"]
                keep = t > 0
                t = t[keep]
                if t.size:
                    t0, t1 = float(t.min()) * 1e-6, float(t.max()) * 1e-6
                    rate = ((t.size - 1) / (t1 - t0)) if t1 > t0 else None
                    entry.update(t0=t0, t1=t1, rate_hz=rate)
                    # 有「instance」欄的 message（IMU、VIBE、BARO、GPS、XKF*…）：rate_hz 是所有實例加總，另給每實例速率
                    inst_fields = [f.name for f in info.fields if f.unit == "instance"]
                    if inst_fields and rate is not None:
                        n_inst = int(np.unique(raw[inst_fields[0]][keep]).size)
                        entry.update(n_instances=n_inst, rate_hz_per_instance=rate / max(n_inst, 1))
            out[name] = entry
        return out

    def time_span(self) -> tuple[float, float] | None:
        lo, hi = None, None
        for name in ("ATT", "RATE", "IMU", "BARO", "GPS", "CTUN", "MODE"):
            if self.has(name, ("TimeUS",)):
                t = self.read(name, ("TimeUS",))["t"]
                t = t[t > 0]
                if t.size:
                    lo = float(t.min()) if lo is None else min(lo, float(t.min()))
                    hi = float(t.max()) if hi is None else max(hi, float(t.max()))
        return None if lo is None or hi is None else (lo, hi)

    def text_messages(self) -> list[tuple[float, str]]:
        if not self.has("MSG", ("Message",)):
            return []
        d = self.read("MSG", ("Message",))
        return [(float(t), str(m)) for t, m in zip(d["t"], d["Message"], strict=True)]

    def params(self) -> tuple[dict[str, float], list[dict[str, Any]]]:
        """(最後值, 變更紀錄)。同名參數在 Log 中出現多次且值不同時記成變更（飛行中改參數會留在這裡）。"""
        if not self.has("PARM", ("Name", "Value")):
            return {}, []
        d = self.read("PARM", ("Name", "Value"))
        last: dict[str, float] = {}
        changes: list[dict[str, Any]] = []
        for t, n, v in zip(d["t"], d["Name"], d["Value"], strict=True):
            n = str(n)
            v = float(v)
            if n in last and last[n] != v:
                changes.append({"t": float(t), "name": n, "old": last[n], "new": v})
            last[n] = v
        return last, changes
