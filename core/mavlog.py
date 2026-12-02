"""以 MAVLink 從飛控下載 DataFlash log:COM 口(USB 直連 / 數傳),也接受 ``tcp:host:port``(SITL)與 ``sim://``(模擬飛控)。

協定與飛控端行為(ArduPilot master,AP_Logger_MAVLinkLogTransfer.cpp / AP_Logger_File.cpp):

- ``LOG_REQUEST_LIST(start, end)`` → 飛控每個排程週期送一筆 ``LOG_ENTRY``:id 1..num_logs,
  ``last_log_num = min(end, num_logs)``;沒有 log 時只送一筆 id = 0、num_logs = 0。
  清單編號 1 = 最舊、num_logs = 最新;``time_utc`` 是檔案修改時間(UTC 秒;沒有 GPS 時間時常是 0 或 1980 年)。
- ``LOG_REQUEST_DATA(id, ofs, count)`` → 從 ofs 起連續送 ``LOG_DATA``(每筆最多 90 bytes),送完 count 或讀到檔尾
  (count < 90,包含 0)就自己結束。**傳輸進行中再送 LOG_REQUEST_DATA 會被默默丟掉**(為了容忍 MAVProxy 補洞時
  連續送請求),所以補洞要等上一段送完,或先送 ``LOG_REQUEST_END`` 打斷。
- ``LOG_REQUEST_END`` → 結束傳輸、關閉讀檔。飛控開始讀某份 log 時會先**停止記錄**。
- **解鎖中一律拒絕**,並送一次 STATUSTEXT「Disarm for log download」。
- 每週期最多送:USB 250 筆、有流量控制的數傳 10 筆、其他 1 筆;飛控自己的心跳超過 3 s 沒送出去就先暫停送 log。
  所以 USB 直連最快(數百 KB/s),57600 baud 數傳約 5 KB/s(10 MB 的 log 要半小時以上)。

下載策略:第一次請求整份 log;封包遺失留下的洞,等這段送完(收到這段的最後一筆)再依序補;
一段送到一半斷掉(超過 idle_timeout 沒收到東西)就先送 LOG_REQUEST_END 打斷再重送。
補洞時相鄰的洞若中間只隔少量已收到的區塊就合併成一個請求(重收一點資料比多一次往返便宜;
門檻依實測的往返時間 / 每筆封包間隔自動調整)。飛控回報的大小比實際讀得到的長時(短讀),
同一位置連續短讀 3 次才認定檔案就到那裡(避免把 SD 卡偶發讀取錯誤當成檔尾)。
"""
from __future__ import annotations

import os
import socket
import time
from dataclasses import dataclass
from datetime import datetime

import numpy as np

LOG_DATA_LEN = 90                 # MAVLINK_MSG_LOG_DATA_FIELD_DATA_LEN
GCS_SYSID = 255                   # SYSID_MYGCS 預設值
GCS_COMPID = 190                  # MAV_COMP_ID_MISSIONPLANNER
MAV_TYPE_GCS = 6
MAV_AUTOPILOT_INVALID = 8
MAV_STATE_ACTIVE = 4
MAV_MODE_FLAG_SAFETY_ARMED = 128
DF_HEAD = b"\xa3\x95\x80"         # DataFlash .bin 開頭(第一筆 FMT)
BAUD_CHOICES = (115200, 57600, 921600, 460800, 230400, 500000, 1500000, 38400)
DEFAULT_BAUD = 115200
SIM_URL = "sim://"
MIN_VALID_UTC = 1262304000        # 2010-01-01:更早的時間 = 飛控沒有 GPS / RTC 時間
EOF_VOTES = 3                     # 同一位置短讀幾次才認定檔案就到那裡

URL_HELP = ("COM 口(例:COM5;USB 直連時鮑率不影響,數傳通常 57600)、"
            "tcp:127.0.0.1:5760(SITL)、sim://(模擬飛控,試用介面)")

# 常見飛控 / 數傳晶片的 USB VID:只拿來排序與標示,連線不依賴它
_USB_HINTS = {
    0x1209: "ArduPilot 飛控",
    0x2DAE: "CubePilot 飛控",
    0x26AC: "Pixhawk 飛控",
    0x3162: "Holybro 飛控",
    0x0483: "STM32 飛控",
    0x1FC9: "NXP 飛控",
    0x0403: "FTDI(數傳 / USB 轉 UART)",
    0x10C4: "CP210x(數傳 / USB 轉 UART)",
    0x1A86: "CH34x(USB 轉 UART)",
    0x067B: "PL2303(USB 轉 UART)",
}
_FC_VIDS = {0x1209, 0x2DAE, 0x26AC, 0x3162, 0x0483, 0x1FC9}

_MAV_TYPE_NAMES = {
    1: "固定翼", 2: "四旋翼", 3: "同軸直升機", 4: "直升機", 10: "地面車", 11: "水面船", 12: "潛水器",
    13: "六旋翼", 14: "八旋翼", 15: "三旋翼", 19: "VTOL(雙旋翼尾座)", 20: "VTOL(四旋翼尾座)",
    21: "VTOL(傾轉旋翼)", 22: "VTOL(固定翼 + 旋翼)", 23: "VTOL", 24: "VTOL", 25: "VTOL",
    29: "十二旋翼", 35: "十字直升機",
}
_AUTOPILOT_NAMES = {3: "ArduPilot", 12: "PX4"}


class MavLogError(RuntimeError):
    """連線 / 下載失敗(訊息直接給使用者看)。"""


class MavLogCancelled(MavLogError):
    """使用者取消。"""


# ---------------- 連接埠 ----------------

@dataclass
class PortInfo:
    device: str
    description: str = ""
    hint: str = ""
    likely_fc: bool = False

    def label(self) -> str:
        extra = self.hint or self.description
        return f"{self.device} — {extra}" if extra and extra != self.device else self.device


def _port_sort_key(dev: str):
    head = dev.rstrip("0123456789")
    tail = dev[len(head):]
    return (head, int(tail) if tail else -1)


def list_ports() -> list[PortInfo]:
    """列出 COM 口;可能是飛控的排前面。沒有 pyserial 時回空串列。"""
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        return []
    out = []
    for p in lp.comports():
        vid = getattr(p, "vid", None)
        out.append(PortInfo(p.device, (p.description or "").strip(),
                            _USB_HINTS.get(vid, "") if vid is not None else "", vid in _FC_VIDS))
    out.sort(key=lambda q: (not q.likely_fc, _port_sort_key(q.device)))
    return out


def _open_error_text(url: str, e: Exception) -> str:
    s = str(e)
    low = s.lower()
    if isinstance(e, PermissionError) or "access is denied" in low or "permissionerror" in low or "拒絕存取" in s:
        return (f"{url} 被其他程式佔用:先關掉 Mission Planner / QGroundControl / MAVProxy 對這個 COM 口的連線"
                f"(原始錯誤:{s})")
    if "filenotfound" in low or "cannot find" in low or "could not open port" in low or "找不到" in s:
        return f"打不開 {url}:找不到這個連接埠(飛控拔掉了?按「重新整理」看目前有哪些 COM 口)(原始錯誤:{s})"
    return f"打不開 {url}:{s}"


class SerialLink:
    """pyserial 包一層:``read()`` 最多等約 20 ms、有資料就回;``write()`` 全部寫出。"""

    def __init__(self, port: str, baud: int = DEFAULT_BAUD):
        try:
            import serial
        except ImportError as e:  # pragma: no cover - 依環境
            raise MavLogError("需要 pyserial 才能開 COM 口:pip install pyserial") from e
        self._serial_mod = serial
        self.name = port
        try:
            self._s = serial.Serial(port, int(baud), timeout=0.02, write_timeout=2)
        except (serial.SerialException, ValueError, OSError) as e:
            raise MavLogError(_open_error_text(port, e)) from e
        try:
            # Windows 預設接收緩衝只有 4 KB:USB 直連時飛控一次送很多,放大比較不會溢出(溢出也只是多補洞)
            self._s.set_buffer_size(rx_size=1 << 20, tx_size=1 << 14)
        except (AttributeError, ValueError, OSError, serial.SerialException):
            pass

    def read(self) -> bytes:
        s = self._s
        try:
            n = s.in_waiting
            b = s.read(n if n else 1)
            if b and not n:
                m = s.in_waiting
                if m:
                    b += s.read(m)
            return b
        except (self._serial_mod.SerialException, OSError) as e:
            raise MavLogError(f"連線中斷({self.name}):{e}") from e

    def write(self, data: bytes) -> None:
        try:
            self._s.write(data)
        except (self._serial_mod.SerialException, OSError) as e:
            raise MavLogError(f"寫入失敗({self.name}):{e}") from e

    def close(self) -> None:
        try:
            self._s.close()
        except Exception:  # noqa: BLE001
            pass


class TcpLink:
    """``tcp:host:port``(SITL 預設 tcp:127.0.0.1:5760)。"""

    def __init__(self, url: str):
        rest = url.split(":", 1)[1] if ":" in url else url
        rest = rest.lstrip("/")
        host, _, port = rest.rpartition(":")
        self.name = url
        try:
            self._s = socket.create_connection((host or "127.0.0.1", int(port)), timeout=3)
        except (OSError, ValueError) as e:
            raise MavLogError(f"連不上 {url}:{e}") from e
        self._s.settimeout(0.02)

    def read(self) -> bytes:
        try:
            b = self._s.recv(65536)
        except socket.timeout:
            return b""
        except OSError as e:
            raise MavLogError(f"連線中斷({self.name}):{e}") from e
        if not b:
            raise MavLogError(f"對方關閉了連線({self.name})")
        return b

    def write(self, data: bytes) -> None:
        try:
            self._s.sendall(data)
        except OSError as e:
            raise MavLogError(f"寫入失敗({self.name}):{e}") from e

    def close(self) -> None:
        try:
            self._s.close()
        except OSError:
            pass


def open_link(url: str, baud: int = DEFAULT_BAUD):
    url = (url or "").strip()
    if not url:
        raise MavLogError("請選擇連接埠(" + URL_HELP + ")")
    low = url.lower()
    if low.startswith("sim"):
        from . import sim_mavlog
        return sim_mavlog.FakeArduPilot.demo()
    if low.startswith("tcp:"):
        return TcpLink(url)
    return SerialLink(url, baud)


class _LinkFile:
    """pymavlink 的 MAVLink 物件要一個有 write() 的 file。"""

    def __init__(self, link):
        self.link = link

    def write(self, data) -> None:
        self.link.write(bytes(data))


# ---------------- 資料 ----------------

@dataclass
class Vehicle:
    sysid: int
    compid: int
    mav_type: int
    autopilot: int
    armed: bool

    def describe(self) -> str:
        kind = _MAV_TYPE_NAMES.get(self.mav_type, f"MAV_TYPE {self.mav_type}")
        ap = _AUTOPILOT_NAMES.get(self.autopilot, f"autopilot {self.autopilot}")
        state = "解鎖中(要先上鎖才能下載)" if self.armed else "已上鎖"
        return f"{ap} · {kind} · 系統 ID {self.sysid}/{self.compid} · {state}"


def human_size(n: float) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"  # pragma: no cover


@dataclass
class LogEntry:
    id: int
    size: int
    time_utc: int
    num_logs: int = 0
    last_log_num: int = 0

    @property
    def when(self) -> datetime | None:
        if self.time_utc < MIN_VALID_UTC:
            return None
        try:
            return datetime.fromtimestamp(self.time_utc)
        except (OSError, OverflowError, ValueError):
            return None

    def when_text(self) -> str:
        w = self.when
        return w.strftime("%Y-%m-%d %H:%M:%S") if w is not None else "—(飛控沒有時間)"

    def size_text(self) -> str:
        return human_size(self.size)

    def filename(self) -> str:
        w = self.when
        return f"log{self.id:03d}_{w:%Y-%m-%d_%H-%M-%S}.bin" if w is not None else f"log{self.id:03d}.bin"


@dataclass
class DownloadResult:
    entry: LogEntry
    path: str
    size: int                     # 實際寫出的 bytes
    seconds: float = 0.0
    requests: int = 0             # 送出的 LOG_REQUEST_DATA 次數(1 = 一次就收齊)
    stalls: int = 0               # 送到一半斷掉、打斷重送的次數
    skipped: bool = False         # 已有同名、同大小的檔案,沒有重新下載
    truncated: bool = False       # 飛控回報的大小比實際讀得到的長
    dataflash: bool = True        # 開頭是 DataFlash 封包(A3 95 80)

    @property
    def rate(self) -> float:
        return self.size / self.seconds if self.seconds > 0 else 0.0

    def summary(self) -> str:
        if self.skipped:
            return f"已存在,略過:{os.path.basename(self.path)}"
        s = (f"{os.path.basename(self.path)}:{human_size(self.size)},{self.seconds:.1f} s"
             f"({human_size(self.rate)}/s,請求 {self.requests} 次")
        s += f",中斷重送 {self.stalls} 次)" if self.stalls else ")"
        if self.truncated:
            s += f";⚠ 飛控回報 {human_size(self.entry.size)},實際只讀得到 {human_size(self.size)}"
        if not self.dataflash:
            s += ";⚠ 開頭不是 DataFlash 封包,可能不是 .bin"
        return s


def missing_runs(have: np.ndarray) -> list[tuple[int, int]]:
    """``have``(bool)中 False 的連續區段 [a, b)。"""
    miss = ~have
    if not miss.any():
        return []
    d = np.diff(np.concatenate(([0], miss.view(np.int8), [0])))
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def pick_span(runs: list[tuple[int, int]], merge_gap: int) -> tuple[int, int]:
    """從第一個洞開始,後面的洞與目前範圍只隔 ≤ merge_gap 個已收到的區塊就併進來。"""
    a, b = runs[0]
    for c, d in runs[1:]:
        if c - b > merge_gap:
            break
        b = d
    return a, b


# ---------------- 用戶端 ----------------

class _Xfer:
    """一份 log 下載中的狀態與時間估計(往返時間、封包間隔 → 逾時門檻與補洞合併門檻)。"""

    def __init__(self, size: int):
        self.eof = size                 # 飛控實際讀得到的長度(短讀確認後變小)
        self.need = (size + LOG_DATA_LEN - 1) // LOG_DATA_LEN
        self.n_have = 0
        self.last_have = -1
        self.no_progress = 0
        self.votes: dict[int, int] = {}
        self.requests = 0
        self.stalls = 0
        self.active = False
        self.req_last = -1              # 目前請求的最後一個區塊:收到它 = 這段送完
        self.t_req = 0.0
        self.t_rx = 0.0
        self.t_first = None
        self.n_stream = 0
        self.rtt = None                 # 請求 → 第一筆(EWMA)
        self.pkt_dt = None              # 串流中每筆的平均間隔

    def start(self, a: int, b: int, now: float) -> None:
        self.requests += 1
        self.active = True
        self.req_last = b - 1
        self.t_req = self.t_rx = now
        self.t_first = None
        self.n_stream = 0

    def packet(self, now: float) -> None:
        self.n_stream += 1
        if self.t_first is None:
            self.t_first = now
            d = now - self.t_req
            self.rtt = d if self.rtt is None else 0.7 * self.rtt + 0.3 * d
        elif self.n_stream >= 20:
            self.pkt_dt = (now - self.t_first) / (self.n_stream - 1)
        self.t_rx = now

    def _esc(self) -> float:
        # 連續沒進展就放寬逾時(飛控開檔慢、數傳延遲大)
        return 2.0 ** min(max(self.no_progress - 1, 0), 3)

    def first_limit(self, idle: float, floor: float) -> float:
        """請求送出後等第一筆的上限(超過 = 請求遺失或飛控太忙)。"""
        base = 2.0 * idle if self.rtt is None else min(5.0, max(2.0 * floor, 4.0 * self.rtt + 0.3))
        return base * self._esc()

    def idle_limit(self, idle: float, floor: float) -> float:
        if self.t_first is None:
            return self.first_limit(idle, floor)
        if self.rtt is None:
            base = idle
        else:
            base = min(5.0, max(floor, 3.0 * self.rtt + 20.0 * (self.pkt_dt or 0.0) + 0.1))
        return base * self._esc()

    def merge_gap(self, idle: float, floor: float) -> int:
        """兩個洞之間只隔這麼多個已收到的區塊就合併成一個請求:
        多一次請求的期望成本(往返 + 遺失時的等待)÷ 每筆封包時間。"""
        if self.rtt is None or not self.pkt_dt:
            return 8
        p_stall = (self.stalls + 0.5) / (self.requests + 10.0)
        cost = self.rtt + p_stall * self.first_limit(idle, floor)
        return int(min(4096, max(4, cost / self.pkt_dt)))


class MavLogClient:
    """一條 MAVLink 連線上的 log 清單 / 下載。所有方法都會阻塞;同一時間只能由一個執行緒呼叫。"""

    def __init__(self, link, *, idle_timeout: float = 1.0, min_idle: float = 0.25, list_timeout: float = 1.5,
                 retries: int = 8, hb_period: float = 1.0, clock=time.monotonic, on_text=None):
        from pymavlink.dialects.v20 import ardupilotmega as mav2
        self.link = link
        self.mav = mav2.MAVLink(_LinkFile(link), srcSystem=GCS_SYSID, srcComponent=GCS_COMPID)
        self.mav.robust_parsing = True
        self.idle_timeout = idle_timeout      # 還沒量到往返時間前的逾時
        self.min_idle = min_idle              # 量到往返時間後的逾時下限
        self.list_timeout = list_timeout
        self.retries = retries
        self.hb_period = hb_period
        self.clock = clock
        self.on_text = on_text
        self.vehicle: Vehicle | None = None
        self.texts: list[str] = []
        self.rx_bytes = 0
        self.rx_msgs = 0
        self.bad = 0
        self._hb_t = -1e9
        self._hb_seen = 0             # 收到的飛控心跳數(判斷解鎖狀態是不是最新的)
        self._busy_log = False        # 送過 LOG_REQUEST_DATA、還沒送 LOG_REQUEST_END

    @classmethod
    def open(cls, url: str, baud: int = DEFAULT_BAUD, **kw) -> "MavLogClient":
        return cls(open_link(url, baud), **kw)

    @property
    def name(self) -> str:
        return getattr(self.link, "name", "")

    # ---- 低階 ----

    def _heartbeat(self, force: bool = False) -> None:
        now = self.clock()
        if force or now - self._hb_t >= self.hb_period:
            self._hb_t = now
            self.mav.heartbeat_send(MAV_TYPE_GCS, MAV_AUTOPILOT_INVALID, 0, 0, MAV_STATE_ACTIVE)

    def _pump(self) -> list:
        """收一批 bytes、解出訊息;回傳 LOG_ENTRY / LOG_DATA(其餘在這裡處理掉)。"""
        self._heartbeat()
        data = self.link.read()
        if not data:
            return []
        self.rx_bytes += len(data)
        out = []
        for m in self.mav.parse_buffer(data) or ():
            t = m.get_type()
            if t == "BAD_DATA":
                self.bad += 1
                continue
            self.rx_msgs += 1
            if t == "HEARTBEAT":
                self._on_heartbeat(m)
                continue
            v = self.vehicle
            if v is not None and m.get_srcSystem() != v.sysid:
                continue
            if t == "STATUSTEXT":
                text = m.text if isinstance(m.text, str) else bytes(m.text).decode("ascii", "replace")
                text = text.rstrip("\x00").strip()
                self.texts.append(text)
                if self.on_text is not None:
                    self.on_text(text)
            elif t in ("LOG_ENTRY", "LOG_DATA"):
                out.append(m)
        return out

    def _on_heartbeat(self, m) -> None:
        if m.type == MAV_TYPE_GCS or m.autopilot == MAV_AUTOPILOT_INVALID:
            return
        sysid, compid = m.get_srcSystem(), m.get_srcComponent()
        armed = bool(m.base_mode & MAV_MODE_FLAG_SAFETY_ARMED)
        v = self.vehicle
        if v is None or (v.sysid, v.compid) == (sysid, compid) or (v.sysid == sysid and compid == 1):
            self.vehicle = Vehicle(sysid, compid, m.type, m.autopilot, armed)
            self._hb_seen += 1

    @staticmethod
    def _check(cancel) -> None:
        if cancel is not None and cancel.is_set():
            raise MavLogCancelled("已取消")

    def _armed_error(self) -> MavLogError:
        return MavLogError("飛機解鎖中:ArduPilot 只在上鎖(disarm)後才允許下載 log —— 先上鎖再試")

    def _need_vehicle(self, cancel=None) -> Vehicle:
        if self.vehicle is None:
            raise MavLogError("還沒連上飛控(沒收到心跳)")
        if self.vehicle.armed:
            # 心跳可能是舊的(剛上鎖):等下一個心跳再判斷
            self._hb_seen = 0
            t_end = self.clock() + 1.5 * self.hb_period + 0.5
            while self._hb_seen == 0 and self.clock() < t_end:
                self._check(cancel)
                self._pump()
            if self.vehicle.armed:
                raise self._armed_error()
        return self.vehicle

    def _refusal(self, since: int) -> None:
        for t in self.texts[since:]:
            if "disarm for log download" in t.lower():
                raise self._armed_error()

    # ---- 公開 ----

    def wait_vehicle(self, timeout: float = 6.0, cancel=None) -> Vehicle:
        """等飛控心跳(ArduPilot 每秒一次)。"""
        self._heartbeat(force=True)
        t_end = self.clock() + timeout
        while self.vehicle is None:
            self._check(cancel)
            if self.clock() > t_end:
                if self.rx_bytes and not self.rx_msgs:
                    raise MavLogError(f"{timeout:.0f} 秒內收到 {self.rx_bytes} bytes 但解不出 MAVLink:鮑率可能不對"
                                      "(數傳通常 57600、TELEM 口看 SERIALx_BAUD),或這個口不是 MAVLink(SERIALx_PROTOCOL = 2)")
                if self.rx_msgs:
                    raise MavLogError(f"{timeout:.0f} 秒內只收到地面站 / 其他元件的訊息,沒有飛控心跳")
                raise MavLogError(f"{timeout:.0f} 秒內沒收到任何資料:確認選對 COM 口、飛控已上電;"
                                  "數傳要確認兩端配對、鮑率(通常 57600)")
            self._pump()
        return self.vehicle

    def list_logs(self, cancel=None, progress=None) -> list[LogEntry]:
        """取得飛控上的 log 清單(編號小 = 舊)。progress(收到筆數, 總筆數)。"""
        v = self._need_vehicle(cancel)
        since = len(self.texts)
        entries: dict[int, LogEntry] = {}
        last = None
        tries = 0
        self.mav.log_request_list_send(v.sysid, v.compid, 0, 0xFFFF)
        t_rx = self.clock()
        while True:
            self._check(cancel)
            for m in self._pump():
                if m.get_type() != "LOG_ENTRY":
                    continue
                t_rx = self.clock()
                if m.num_logs == 0 or m.id == 0:
                    return []
                last = int(m.last_log_num)
                entries[int(m.id)] = LogEntry(int(m.id), int(m.size), int(m.time_utc), int(m.num_logs), last)
                if progress is not None:
                    progress(len(entries), last)
            self._refusal(since)
            if self.vehicle is not None and self.vehicle.armed:
                raise self._armed_error()
            missing = None
            if last is not None:
                missing = [i for i in range(1, last + 1) if i not in entries]
                if not missing:
                    break
            if self.clock() - t_rx > self.list_timeout:
                tries += 1
                if tries > self.retries:
                    if entries:
                        break                       # 部分清單:能下載的先給
                    raise MavLogError("飛控沒有回應 log 清單請求:確認是 ArduPilot、有插 SD 卡(或內建 log 空間)、"
                                      "沒有其他地面站正在下載")
                if missing:
                    self.mav.log_request_list_send(v.sysid, v.compid, missing[0], missing[-1])
                else:
                    self.mav.log_request_list_send(v.sysid, v.compid, 0, 0xFFFF)
                t_rx = self.clock()
        return [entries[k] for k in sorted(entries)]

    def download(self, entry: LogEntry, path: str, progress=None, cancel=None) -> DownloadResult:
        """把一份 log 存到 path(先寫 .part,收齊才改名)。progress(已收 bytes, 總 bytes, bytes/s)。"""
        v = self._need_vehicle(cancel)
        size = int(entry.size)
        if size <= 0:
            raise MavLogError(f"log {entry.id} 是空的(0 bytes)")
        L = LOG_DATA_LEN
        nb = (size + L - 1) // L
        buf = bytearray(size)
        have = np.zeros(nb, dtype=bool)
        st = _Xfer(size)
        since = len(self.texts)
        t0 = self.clock()
        t_prog = -1.0

        try:
            while True:
                self._check(cancel)
                if not st.active:
                    runs = missing_runs(have[:st.need])
                    if not runs:
                        break
                    if st.n_have == st.last_have:
                        st.no_progress += 1
                        if st.no_progress > self.retries:
                            raise MavLogError(f"連續 {st.no_progress} 次請求都沒有收到新資料,下載中止"
                                              f"(已收 {human_size(min(st.n_have * L, st.eof))} / "
                                              f"{human_size(st.eof)})")
                    else:
                        st.no_progress = 0
                        st.last_have = st.n_have
                    a, b = pick_span(runs, st.merge_gap(self.idle_timeout, self.min_idle))
                    ofs = a * L
                    self.mav.log_request_data_send(v.sysid, v.compid, entry.id, ofs, min(b * L, st.eof) - ofs)
                    self._busy_log = True
                    st.start(a, b, self.clock())
                now = self.clock()
                for m in self._pump():
                    if m.get_type() != "LOG_DATA" or m.id != entry.id:
                        continue
                    now = self.clock()
                    st.packet(now)
                    ofs, cnt = int(m.ofs), int(m.count)
                    if ofs % L or ofs >= size:
                        if ofs >= size:
                            st.active = False
                        continue
                    k = ofs // L
                    full = min(L, st.eof - ofs) if ofs < st.eof else 0
                    cnt = min(cnt, size - ofs)
                    if cnt > 0 and not have[k]:
                        buf[ofs:ofs + cnt] = bytes(m.data[:cnt])
                    if full > 0 and cnt >= full:
                        if not have[k]:
                            have[k] = True
                            st.n_have += 1
                    elif ofs < st.eof:
                        # 短讀:飛控在 ofs + cnt 讀不到資料、自己結束了這段
                        p = ofs + cnt
                        st.votes[p] = st.votes.get(p, 0) + 1
                        st.active = False
                        if st.votes[p] >= EOF_VOTES:
                            st.eof = p
                            st.need = (p + L - 1) // L
                            if cnt > 0:
                                have[k] = True
                            st.n_have = int(have[:st.need].sum())
                    if k == st.req_last:
                        st.active = False
                if st.active and now - st.t_rx > st.idle_limit(self.idle_timeout, self.min_idle):
                    # 請求遺失、這段的最後一筆遺失,或送到一半斷訊:先打斷,下一輪從第一個洞重要
                    self._refusal(since)
                    if self.vehicle is not None and self.vehicle.armed:
                        raise self._armed_error()
                    self.mav.log_request_end_send(v.sysid, v.compid)
                    st.stalls += 1
                    st.active = False
                if progress is not None and now - t_prog >= 0.15:
                    t_prog = now
                    done = min(st.n_have * L, st.eof)
                    el = now - t0
                    progress(done, st.eof, done / el if el > 0 else 0.0)
        except BaseException:
            self.end_transfer()
            raise
        seconds = self.clock() - t0
        data = bytes(buf[:st.eof])
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        if progress is not None:
            progress(st.eof, st.eof, st.eof / seconds if seconds > 0 else 0.0)
        return DownloadResult(entry, path, st.eof, seconds, st.requests, st.stalls,
                              truncated=st.eof < size, dataflash=data[:3] == DF_HEAD)

    def download_to_dir(self, entry: LogEntry, out_dir: str, *, skip_existing: bool = True,
                        progress=None, cancel=None) -> DownloadResult:
        """存到 out_dir/<檔名>;已有同名同大小的檔案就略過,同名不同大小就加 _2、_3…"""
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, entry.filename())
        if os.path.exists(path):
            if skip_existing and os.path.getsize(path) == entry.size:
                return DownloadResult(entry, path, entry.size, skipped=True)
            stem, ext = os.path.splitext(path)
            k = 2
            while os.path.exists(f"{stem}_{k}{ext}"):
                k += 1
            path = f"{stem}_{k}{ext}"
        return self.download(entry, path, progress=progress, cancel=cancel)

    def end_transfer(self) -> None:
        """LOG_REQUEST_END:結束傳輸(飛控讀 log 時停止的記錄恢復正常)。"""
        if self.vehicle is None or not self._busy_log:
            return
        try:
            self.mav.log_request_end_send(self.vehicle.sysid, self.vehicle.compid)
        except MavLogError:
            pass
        self._busy_log = False

    def close(self) -> None:
        try:
            self.end_transfer()
        finally:
            self.link.close()


def pick_entries(entries: list[LogEntry], spec: list[str]) -> list[LogEntry]:
    """CLI 用:``latest`` / ``all`` / 編號。"""
    by_id = {e.id: e for e in entries}
    nonempty = [e for e in entries if e.size > 0]
    out: list[LogEntry] = []
    for s in spec:
        s = s.strip().lower()
        if s == "latest":
            if not nonempty:
                raise MavLogError("飛控上沒有非空的 log")
            out.append(nonempty[-1])
        elif s == "all":
            out.extend(nonempty)
        else:
            try:
                k = int(s)
            except ValueError:
                raise MavLogError(f"看不懂 {s!r}:用 latest、all 或 log 編號") from None
            if k not in by_id:
                raise MavLogError(f"沒有編號 {k} 的 log(可用 {entries[0].id}~{entries[-1].id})" if entries
                                  else "飛控上沒有 log")
            out.append(by_id[k])
    seen, uniq = set(), []
    for e in out:
        if e.id not in seen:
            seen.add(e.id)
            uniq.append(e)
    return uniq


def default_download_dir() -> str:
    return os.path.join(os.path.expanduser("~"), "Documents", "aesil_log_viewer_logs")


__all__ = [
    "BAUD_CHOICES", "DEFAULT_BAUD", "SIM_URL", "URL_HELP", "LOG_DATA_LEN",
    "MavLogError", "MavLogCancelled", "PortInfo", "list_ports", "open_link", "SerialLink", "TcpLink",
    "Vehicle", "LogEntry", "DownloadResult", "MavLogClient", "human_size", "missing_runs", "pick_span",
    "pick_entries", "default_download_dir",
]
