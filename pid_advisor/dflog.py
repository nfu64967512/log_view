"""DataFlash（.BIN）唯讀讀取的 PID 顧問介面——**薄轉接器**:不解析任何位元組,資料全部來自共用讀取器 ``core.dflog.LogIndex``。

為什麼是轉接器:整個專案只有一個 .bin 解析器(``core/dflog.py``)。GUI 載入一次的 ``LogData.index`` 就能直接給 PID 分析用(檔案在記憶體只有一份),
分析器(segments / rate / balance / yawloop …)仍然只認這裡的 ``DataFlashLog`` 介面,所以名稱、公開型別、錯誤訊息都沒變。

轉接器規則(計畫第 2 節;每一條都有測試鎖住,見 ``tests/test_pid_reader_parity.py``):

- **R1 只走 ``LogIndex.raw_table(name)``**(與單欄的 ``column``):檔案順序、所有 instance 交錯、不排序。**絕不**用 ``table()`` / ``series()``——
  它們依時間排序且只留最低的 instance(Hero 的 XKF4 5285 vs 10570 列、IMU 42278 vs 126834 列),會悄悄改掉 segments / balance / rate 的結果。
- **R2 單位與倍率取自 log 自己的 FMTU / UNIT / MULT**(``raw_table('FMTU'/'UNIT'/'MULT')``),**絕不**用 ``LogIndex.unit()``:
  pymavlink 會把乘數併進 SI 前綴(RATE.ADes 變 'cm/s/s'),Hero 有 53 個欄位的單位與 log 自己寫的不同、15 個欄位的單位消失。
  語意同舊讀取器:同型別最後一筆 FMTU 勝出;沒有 FMTU → None;'-' → '';未知 id → '?x';單位為 'instance' 的欄是 instance 欄。
- **R3 ``read(name, fields, physical=False)``**:先 ``require()``(``MissingData`` 字句不變),再對不可解碼的格式丟 ``ValueError``(FMT 長度與格式字元對不上
  必須大聲失敗,不能默默消失);只回傳要求的欄位 + ``TimeUS``(uint64)+ ``t``(= TimeUS×1e-6 的絕對 log 秒,不歸零);訊息沒有 TimeUS 就沒有 ``t``。
- **R4 ``census`` / ``time_span`` / ``text_messages`` / ``params``** 以 ``read`` / ``column`` 重做:census 的 ``n`` = **可讀筆數**(檔尾被截斷時另附
  ``raw_count`` 與 ``truncated_tail``);``time_span`` 只掃 ATT,RATE,IMU,BARO,GPS,CTUN,MODE 且 ``t>0``(不可用 ``LogIndex.t_range()``,它含 t=0 的列)。
- **R5 建構錯誤不變**:``FileNotFoundError('找不到 Log：…')``、``ValueError('不是 DataFlash .BIN…')``(``NotDataFlash``)都在任何 LogIndex 呼叫之前。
  ``DataFlashLog.from_index(index)`` 吃 GUI 已經開好的索引;不是由 .bin 位元組建立的索引(``from_tables`` 模擬資料)丟 ``NotDataFlash``。
- **R6 零拷貝唯讀陣列**:``read()`` 直接回傳 ``raw_table`` 的唯讀 view(要改請自己 ``.copy()``);分析器若在原地修改輸入會立刻 ``ValueError``。
- **R7 ``sha256`` 是「被分析的位元組」**(``LogIndex.sha256()``,記憶體緩衝區的雜湊);``verify_unchanged()`` 重新對**磁碟檔**雜湊並比對。
  不持有檔案 handle(Windows 上可改名 / 刪除)。``close()`` 對借來的索引不釋放。
- **R8 ``physical=True``**:套 pymavlink 的規則——僅當格式字元不在 ``cCeEL``(它們本身已縮放)時才乘 FMTU 的倍率,回 float64。
  Copter 的 ``CTUN.CRt`` 是 ``h`` + FMTU m/s×0.01(原始 cm/s),QuadPlane 的 ``QTUN.CRt`` 是 ``c``(已經是 m/s)。

- **R9 機型 profile**:``log.profile`` 是惰性、快取的 ``core.vehicle.VehicleProfile``(一份 log 只偵測一次;事實來自 ``VER`` / ``MSG`` / 參數 / 有資料的訊息,
  見 ``core.vehicle.facts_from_reader``);``vehicle=``(CLI 的 ``--vehicle``)是手動改判,優先於偵測。``reader_vehicle`` 是共用讀取器自己判的 vehicle 字串(模擬資料靠它)。
  這一層只提供事實與 profile,不依機型改任何讀取行為。

數值慣例:``c/C/e/E/L`` 欄位是 ``int / 100.0``、``int / 1e7``(與 pymavlink 的 ``DFMessage.__getattr__`` 及 GUI 的 LogIndex 完全一致),
不是舊讀取器的 ``int * 0.01``。FMTU 的 mult 預設**不自動套用**,只隨欄位回報(``FieldInfo.mult``),因為已知有韌體的 FMTU 與實際寫入值不一致
(例:874611a 的 ``RATE.ADes/A``,見 ``firmware.FIELD_UNIT_NOTES``)。
"""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from core.dflog import LogIndex, NotDataFlash, is_dataflash_bin
from core.vehicle import KINDS, VehicleProfile, detect, facts_from_reader

__all__ = ["DataFlashLog", "FieldInfo", "MessageInfo", "MissingData", "NotDataFlash", "is_dataflash_bin", "sha256_file"]

_STRING_FORMATS = frozenset("nNZ")
#: 格式字元本身已縮放(cCeEL):physical 時不再乘 FMTU 的倍率(pymavlink 規則)
_FORMAT_SCALED = frozenset("cCeEL")
_TIME_SPAN_MESSAGES = ("ATT", "RATE", "IMU", "BARO", "GPS", "CTUN", "MODE")


class MissingData(LookupError):
    """Log 裡缺分析需要的 message 或欄位（訊息寫明缺哪個）。"""


@dataclass(frozen=True)
class FieldInfo:
    name: str
    fmt: str  # 格式字元
    unit: str | None  # FMTU 的單位標籤（例 "deg/s"）；Log 沒有 FMTU 時為 None
    mult: float | None  # FMTU 的倍率（未自動套用）；"-"＝0（不適用）、"?"＝未知
    mult_id: str | None


@dataclass(frozen=True)
class MessageInfo:
    name: str
    type_id: int
    fmt: str
    length: int
    fields: tuple[FieldInfo, ...]
    count: int  # 可讀筆數(檔尾被截斷的那一筆不算);格式不可解碼時是索引到的筆數(> 0 才會大聲失敗)

    def field(self, name: str) -> FieldInfo:
        for f in self.fields:
            if f.name == name:
                return f
        raise MissingData(f"{self.name} 沒有欄位 {name}（有：{', '.join(x.name for x in self.fields)}）")

    @property
    def field_names(self) -> tuple[str, ...]:
        return tuple(f.name for f in self.fields)


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _decode(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("utf-8", errors="replace")


def _as_str_array(v: np.ndarray) -> np.ndarray:
    """字串欄 → object 陣列的 str(LogIndex 給 <U;FILE.Data 給 bytes,依舊 PID 讀取器解成 str)。"""
    if v.dtype.kind == "S":
        return np.array([_decode(bytes(x)) for x in v], dtype=object)
    return np.array(v.tolist(), dtype=object)


def _snap_mult(m: float) -> float:
    """FMTU 的 MULT 在韌體裡是 float 表(0.01f)寫成 double,所以 log 裡是 0.009999999776482582 而不是 0.01;
    吸附到 7 位有效數字(float32 的精度)才得到使用者想要的 0.01 / 3.6 / 1e-6,之後的除法才會是乾淨的 ``v / 100.0``。"""
    return float(f"{m:.7g}")


def _readonly(a: np.ndarray) -> np.ndarray:
    try:
        a.flags.writeable = False
    except ValueError:
        pass
    return a


class DataFlashLog:
    """唯讀的 .BIN 視圖。用 ``with DataFlashLog(path) as log:``；``verify_unchanged()`` 重算磁碟檔的 sha256 確認沒被改動。

    ``DataFlashLog(path)`` 自己開檔(``LogIndex.open_dataflash``,只走二進位快路徑,永不呼叫 ``mavlink_connection``)；
    ``DataFlashLog.from_index(index, path)`` 共用已經開好的索引(例如 GUI 的 ``LogData.index``,檔案在記憶體只有一份)。
    ``vehicle``:機型覆寫(``--vehicle``;``core.vehicle.KINDS`` 之一),只影響 ``profile``。
    """

    def __init__(self, path: Path | str = "", *, index: LogIndex | None = None, vehicle: str | None = None) -> None:
        if vehicle is not None and vehicle not in KINDS:
            raise ValueError(f"未知的機型覆寫 {vehicle!r}(可用:{', '.join(KINDS)})")
        self.vehicle_override = vehicle
        self._profile: VehicleProfile | None = None
        self._profile_lock = threading.Lock()
        self._lock = threading.Lock()
        self._tus: dict[str, np.ndarray] = {}
        self._owns_index = index is None
        if index is None:
            self.path = Path(path)
            # R5:錯誤型別與訊息不變,而且都在任何 LogIndex / pymavlink 呼叫之前
            if not self.path.is_file():
                raise FileNotFoundError(f"找不到 Log：{self.path}")
            if not is_dataflash_bin(self.path):
                raise NotDataFlash(f"不是 DataFlash .BIN（開頭不是 A3 95 80）：{self.path}")
            index = LogIndex.open_dataflash(self.path)
        else:
            self.path = Path(path) if str(path) else Path(index.path)
            if not index.is_bin_backed:
                raise NotDataFlash(f"不是 DataFlash .BIN：這個索引不是由 .bin 的位元組建立的（記憶體表格 / 模擬資料），沒有 FMT 與 sha256：{self.path}")
        self._li: LogIndex | None = index
        #: 共用讀取器自己判的 vehicle('copter' / 'plane' / …);'unknown' 與沒有都是 None(``core.vehicle.facts_from_reader`` 吃它)
        self.reader_vehicle: str | None = None if getattr(index, "vehicle", None) in (None, "unknown") else index.vehicle
        self.size: int = index.file_size
        self.sha256: str = index.sha256() or ""
        self._infos: dict[str, MessageInfo] = {}
        self._raw_counts: dict[str, int] = {}
        self._problems: dict[str, str] = {}
        self._build_infos(index)

    @classmethod
    def from_index(cls, index: LogIndex, path: Path | str = "", *, vehicle: str | None = None) -> DataFlashLog:
        """共用已經開好的 ``LogIndex``(必須由 .bin 位元組建立)；``close()`` 不會釋放它。"""
        return cls(path, index=index, vehicle=vehicle)

    def __repr__(self) -> str:
        return f"DataFlashLog({str(self.path)!r}, {self.size} B, {len(self._infos)} 種 message)"

    # ---- context ----
    def __enter__(self) -> DataFlashLog:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """放掉對索引的參照(自己開的就隨之釋放記憶體;借來的不動它)。schema 資訊(messages / info / has)仍可查,讀資料會丟 ValueError。"""
        with self._lock:
            self._li = None
            self._tus.clear()

    def verify_unchanged(self) -> bool:
        """重新對**磁碟檔**雜湊,和被分析的位元組(``sha256``)比對。找不到檔案 / 讀不到 → False(無法證明沒被改)。"""
        try:
            return sha256_file(self.path) == self.sha256
        except OSError:
            return False

    @property
    def profile(self) -> VehicleProfile:
        """這份 log 的機型 profile(惰性、快取:一份 log 只偵測一次)。``vehicle=`` 覆寫優先於偵測。"""
        prof = self._profile
        if prof is None:
            with self._profile_lock:
                prof = self._profile
                if prof is None:
                    prof = self._profile = detect(facts_from_reader(self), override=self.vehicle_override)
        return prof

    def _ix(self) -> LogIndex:
        li = self._li
        if li is None:
            raise ValueError("DataFlashLog 已關閉")
        return li

    # ---- schema(單位 / 倍率取自 log 自己的 FMTU / UNIT / MULT;R2) ----
    def _build_infos(self, li: LogIndex) -> None:
        units: dict[str, str] = {}
        mults: dict[str, float] = {}
        d = li.raw_table("UNIT")
        if d is not None:
            for i, lab in zip(d["Id"], d["Label"], strict=True):
                units[chr(int(i) & 0xFF)] = _decode_label(lab)
        d = li.raw_table("MULT")
        if d is not None:
            for i, m in zip(d["Id"], d["Mult"], strict=True):
                mults[chr(int(i) & 0xFF)] = float(m)
        fmtu: dict[int, tuple[str, str]] = {}
        d = li.raw_table("FMTU")
        if d is not None:
            for t, u, m in zip(d["FmtType"], d["UnitIds"], d["MultIds"], strict=True):
                fmtu[int(t)] = (_decode_label(u), _decode_label(m))    # 同型別最後一筆勝出
        for name, s in li.schema().items():
            uids, mids = fmtu.get(s.type_id, ("", ""))
            infos = []
            for i, col in enumerate(s.columns):
                fc = s.fmt[i] if i < len(s.fmt) else "?"
                uid = uids[i] if i < len(uids) else None
                mid = mids[i] if i < len(mids) else None
                if uid is None:
                    unit = None
                elif uid == "-":
                    unit = ""
                else:
                    unit = units.get(uid, f"?{uid}")
                infos.append(FieldInfo(name=col, fmt=fc, unit=unit, mult=(mults.get(mid) if mid is not None else None), mult_id=mid))
            if not s.ok:
                # FMT 長度與格式字元推得的不符:LogIndex 把它的位移歸零(messages() 看不到),但 count 要維持 > 0,
                # has()/require()/census() 才會走到下面那個大聲的 ValueError,而不是悄悄當成沒有這個訊息
                self._problems[name] = s.problem
            self._raw_counts[name] = s.raw_count
            self._infos[name] = MessageInfo(name, s.type_id, s.fmt, s.length, tuple(infos), s.count if s.ok else s.raw_count)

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
    def _time_us(self, name: str) -> np.ndarray:
        """該訊息的 TimeUS(uint64,唯讀,快取);LogIndex.column 不快取,所以轉接器自己留一份。"""
        v = self._tus.get(name)
        if v is None:
            li = self._ix()
            with self._lock:
                v = self._tus.get(name)
                if v is None:
                    v = self._tus[name] = li.column(name, "TimeUS")
        return v

    def read(self, name: str, fields: tuple[str, ...] | list[str] | None = None, *, physical: bool = False) -> dict[str, np.ndarray]:
        """取整個 message 型別：{欄位: 唯讀陣列}，另附 ``TimeUS``(uint64)與 ``t``（秒，= TimeUS×1e-6，絕對 log 時間）。

        字串欄位是 str 的 object 陣列；格式層級倍率(c/C/e/E/L)已套用。``physical=True`` 另外把 FMTU 的倍率套到格式本身沒縮放的數值欄位(float64)。
        """
        info = self.require(name, tuple(fields or ()))
        if name in self._problems:       # require() 先過:之後的 MissingData 優先;不可解碼的格式才丟這個
            raise ValueError(self._problems[name])
        li = self._ix()
        cols = list(fields) if fields else list(info.field_names)
        has_time = "TimeUS" in info.field_names
        if has_time and "TimeUS" not in cols:
            cols = ["TimeUS", *cols]
        tbl = li.raw_table(name) if any(c != "TimeUS" for c in cols) else None
        out: dict[str, np.ndarray] = {}
        for c in cols:
            if c == "TimeUS":
                out[c] = self._time_us(name)
                continue
            fi = info.field(c)
            v = tbl[c]                                    # type: ignore[index]  唯讀 view,不複製
            if fi.fmt in _STRING_FORMATS:
                v = _readonly(_as_str_array(v))
            elif physical and fi.fmt not in _FORMAT_SCALED and fi.mult not in (None, 0.0, 1.0) and v.dtype.kind in "iuf" and v.ndim == 1:
                m = _snap_mult(fi.mult)                   # type: ignore[arg-type]
                v = _readonly(v.astype(np.float64) / (1.0 / m) if 0.0 < m < 1.0 else v.astype(np.float64) * m)
            out[c] = v
        if has_time:
            out["t"] = tbl["t"] if tbl is not None else _readonly(self._time_us(name).astype(np.float64) * 1e-6)
        return out

    # ---- convenience ----
    def census(self) -> dict[str, dict[str, Any]]:
        """{message: {n, t0, t1, rate_hz, fields: {name: {unit, mult, fmt}}}}；只列有資料的型別。

        ``n`` = 可讀筆數；檔尾被截斷(SD 卡拔出)時另有 ``raw_count``(含不完整的那一筆)與 ``truncated_tail: true``。
        """
        li = self._ix()
        out: dict[str, dict[str, Any]] = {}
        for name, info in sorted(self._infos.items()):
            if info.count == 0:
                continue
            if name in self._problems:
                raise ValueError(self._problems[name])
            entry: dict[str, Any] = {"n": info.count}
            if self._raw_counts[name] != info.count:
                entry["raw_count"] = self._raw_counts[name]
                entry["truncated_tail"] = True
            entry["fields"] = {f.name: {"fmt": f.fmt, "unit": f.unit, "mult": f.mult} for f in info.fields}
            if "TimeUS" in info.field_names:
                us = li.column(name, "TimeUS")           # 單欄解碼、用完即丟(不進快取:census 掃全部訊息)
                keep = us > 0
                t = us[keep]
                if t.size:
                    t0, t1 = float(t.min()) * 1e-6, float(t.max()) * 1e-6
                    rate = ((t.size - 1) / (t1 - t0)) if t1 > t0 else None
                    entry.update(t0=t0, t1=t1, rate_hz=rate)
                    # 有「instance」欄的 message（IMU、VIBE、BARO、GPS、XKF*…）：rate_hz 是所有實例加總，另給每實例速率
                    inst_fields = [f.name for f in info.fields if f.unit == "instance"]
                    if inst_fields and rate is not None:
                        n_inst = int(np.unique(li.column(name, inst_fields[0])[keep]).size)
                        entry.update(n_instances=n_inst, rate_hz_per_instance=rate / max(n_inst, 1))
            out[name] = entry
        return out

    def time_span(self) -> tuple[float, float] | None:
        lo, hi = None, None
        for name in _TIME_SPAN_MESSAGES:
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


def _decode_label(x: Any) -> str:
    """UNIT.Label / FMTU.UnitIds / FMTU.MultIds → str(LogIndex 已解成 str;保險起見也吃 bytes)。"""
    return _decode(bytes(x)) if isinstance(x, (bytes, np.bytes_)) else str(x)
