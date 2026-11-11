"""模擬 ArduPilot 飛控的 MAVLink log 傳輸端:給 core/mavlog.py 的測試,與連接埠輸入「sim://」時試用介面。

照 ArduPilot master 的 AP_Logger_MAVLinkLogTransfer.cpp / AP_Logger_File.cpp 行為寫:

- 解鎖中收到 LOG_* 請求一律不理,第一次回 STATUSTEXT「Disarm for log download」。
- LOG_REQUEST_LIST:每個排程週期送一筆 LOG_ENTRY(id 1..num_logs);沒有 log 送 id = 0。
  清單 / 傳輸進行中再要清單 → STATUSTEXT「Log download in progress」。
- LOG_REQUEST_DATA:傳輸進行中(清單或資料)收到 → **默默丟掉**;id 不存在 → 結束傳輸;
  否則從 ofs 起送 min(count, size − ofs) bytes,每筆 90 bytes,讀到的不足 90(含讀檔錯誤回 0)或送完就自己結束。
- LOG_REQUEST_END:結束傳輸。開始讀 log 時「停止記錄」(這裡只記一個旗標)。
- 每週期最多送 num_sends 筆(USB 250、有流量控制的數傳 10),再受連線頻寬(送出緩衝空間)限制;
  飛控自己的心跳超過 3 s 沒送出去就先不送 log。另外照常送 ATTITUDE 等遙測佔用頻寬。

可注入:送出封包遺失 / 位元錯誤、收到的請求遺失、回報大小比實際長(短讀)、某些位置第一次讀檔失敗;
也可以只送 MAVLink1(SERIALx_PROTOCOL = 1)。
時間用真實時鐘:每次 read() 依經過時間跑排程週期(TICK_HZ)。
"""
from __future__ import annotations

import os
import random
import tempfile
import time
from dataclasses import dataclass

from pymavlink.dialects.v20 import ardupilotmega as mav2

TICK_HZ = 200
MAX_FRAME = 128                   # 送任何訊息前要求的緩衝空間(近似 HAVE_PAYLOAD_SPACE)

LINKS = {
    # num_sends:AP_Logger::handle_log_sending 每週期最多送幾筆;bytes_per_s:線路頻寬;buf:送出緩衝
    "usb": dict(num_sends=250, bytes_per_s=1_200_000, buf=16384),
    "radio": dict(num_sends=10, bytes_per_s=5_700, buf=1024),       # 57600 baud 數傳(有流量控制)
    "slow": dict(num_sends=1, bytes_per_s=11_000, buf=512),         # 115200 baud、無流量控制
}


@dataclass
class SimLog:
    data: bytes
    mtime: int = 0                       # LOG_ENTRY.time_utc
    reported_size: int | None = None     # LOG_ENTRY.size(None = len(data))
    read_errors: tuple = ()              # 第一次讀到這些位置時讀檔失敗(回報 count = 0)

    @property
    def size(self) -> int:
        return len(self.data) if self.reported_size is None else int(self.reported_size)


class _Frame:
    def __init__(self):
        self.b = bytearray()

    def write(self, x) -> None:
        self.b += x


class FakeArduPilot:
    """當 MavLogClient 的 link 用:``read()`` / ``write()`` / ``close()``。"""

    def __init__(self, logs, *, sysid: int = 1, compid: int = 1, mav_type: int = 2, armed: bool = False,
                 link: str = "usb", bytes_per_s: float | None = None, loss: float = 0.0, corrupt: float = 0.0,
                 rx_loss: float = 0.0, chatter: bool = True, seed: int = 0, mavlink1: bool = False,
                 clock=time.monotonic):
        self.logs: list[SimLog] = list(logs)
        cfg = dict(LINKS[link])
        if bytes_per_s is not None:
            cfg["bytes_per_s"] = bytes_per_s
        self.num_sends = cfg["num_sends"]
        self.bw = float(cfg["bytes_per_s"])
        self.bufcap = float(cfg["buf"])
        self.name = f"sim://({link})"
        self.sysid, self.compid, self.mav_type = sysid, compid, mav_type
        self.armed = armed
        self.loss, self.corrupt, self.rx_loss = loss, corrupt, rx_loss
        self.chatter = chatter
        self.mavlink1 = mavlink1          # SERIALx_PROTOCOL = 1:飛控只送 MAVLink1
        self.rng = random.Random(seed)
        self.clock = clock
        self._frame = _Frame()
        self.tx = mav2.MAVLink(self._frame, srcSystem=sysid, srcComponent=compid)
        self.rx = mav2.MAVLink(None, srcSystem=sysid, srcComponent=compid)
        self.rx.robust_parsing = True
        self.wire = bytearray()
        self._t_tick = clock()
        self._now = self._t_tick
        self._budget = self.bufcap
        self._hb_t = -1e9
        self._last_hb = -1e9
        self._att_t = -1e9
        self.closed = False
        # AP_Logger 狀態
        self.activity = "IDLE"            # IDLE / LISTING / SENDING
        self.sending = False              # _log_sending_link != nullptr
        self.next_list = self.last_list = self.num_logs = 0
        self.data_id = self.data_ofs = self.data_remaining = self.data_size = 0
        self.warned_disarm = False
        self.logging_stopped = False
        self._errors_used: set = set()
        self.stats = dict(list_requests=0, data_requests=0, dropped_busy=0, ends=0, sent_data=0,
                          lost=0, corrupted=0, dropped_rx=0, gcs_heartbeats=0)

    # ---- 試用資料 ----

    @classmethod
    def demo(cls, **kw) -> "FakeArduPilot":
        """sim://:幾份由本程式模擬資料寫成的 .bin(可以直接載入分析),加一份空 log。"""
        kw.setdefault("mav_type", 22)
        return cls(_demo_logs(), **kw)

    # ---- link 介面 ----

    def read(self) -> bytes:
        if self.closed:
            return b""
        self._advance()
        if not self.wire:
            time.sleep(0.002)
            self._advance()
        out = bytes(self.wire)
        self.wire.clear()
        return out

    def write(self, data: bytes) -> None:
        if self.closed:
            return
        for m in self.rx.parse_buffer(bytes(data)) or ():
            if m.get_type() == "BAD_DATA":
                continue
            if self.rx_loss and self.rng.random() < self.rx_loss:
                self.stats["dropped_rx"] += 1
                continue
            self._handle(m)

    def close(self) -> None:
        self.closed = True

    # ---- 排程 ----

    def _advance(self) -> None:
        now = self.clock()
        n = int((now - self._t_tick) * TICK_HZ)
        if n <= 0:
            return
        run = min(n, 40)
        for i in range(run):
            self._now = self._t_tick + (i + 1) / TICK_HZ
            self._budget = min(self.bufcap, self._budget + self.bw / TICK_HZ)
            self._tick()
        self._t_tick = now if n > run else self._t_tick + n / TICK_HZ

    def _tick(self) -> None:
        now = self._now
        if now - self._hb_t >= 1.0:
            base = 128 if self.armed else 0
            if self._emit(self.tx.heartbeat_send, self.mav_type, 3, base | 1, 0, 4 if self.armed else 3):
                self._hb_t = now
                self._last_hb = now
        if self.chatter and now - self._att_t >= 0.1:
            if self._emit(self.tx.attitude_send, int(now * 1000) & 0xFFFFFFFF, 0.01, -0.02, 1.5, 0.0, 0.0, 0.0):
                self._att_t = now
        self._handle_log_send()

    def _emit(self, fn, *args, force: bool = False) -> bool:
        if not force and self._budget < MAX_FRAME:
            return False
        self._frame.b.clear()
        fn(*args, force_mavlink1=self.mavlink1)
        frame = bytearray(self._frame.b)
        self._budget -= len(frame)
        if self.loss and self.rng.random() < self.loss:
            self.stats["lost"] += 1
            return True
        if self.corrupt and self.rng.random() < self.corrupt:
            k = self.rng.randrange(len(frame))
            frame[k] ^= 1 << self.rng.randrange(8)
            self.stats["corrupted"] += 1
        self.wire += frame
        return True

    def _text(self, severity: int, text: str) -> None:
        self._emit(self.tx.statustext_send, severity, text.encode("ascii"), force=True)

    # ---- AP_Logger(對照 AP_Logger_MAVLinkLogTransfer.cpp)----

    def _info(self, list_entry: int) -> tuple[int, int]:
        lg = self.logs[list_entry - 1]
        return lg.size, lg.mtime

    def _handle(self, m) -> None:
        t = m.get_type()
        if t == "HEARTBEAT":
            self.stats["gcs_heartbeats"] += 1
            return
        if t not in ("LOG_REQUEST_LIST", "LOG_REQUEST_DATA", "LOG_ERASE", "LOG_REQUEST_END"):
            return
        if m.target_system != self.sysid:
            return
        if self.armed:
            if not self.warned_disarm:
                self._text(3, "Disarm for log download")
                self.warned_disarm = True
            return
        self.warned_disarm = False
        if t == "LOG_REQUEST_LIST":
            self._request_list(m)
        elif t == "LOG_REQUEST_DATA":
            self._request_data(m)
        elif t == "LOG_REQUEST_END":
            self.stats["ends"] += 1
            self._end_transfer()

    def _request_list(self, m) -> None:
        self.stats["list_requests"] += 1
        if self.sending:
            self._text(6, "Log download in progress")
            return
        self.num_logs = len(self.logs)
        if self.num_logs == 0:
            self.next_list = self.last_list = 0
        else:
            self.next_list = max(1, int(m.start))
            self.last_list = min(int(m.end), self.num_logs)
        self.activity = "LISTING"
        self.sending = True
        self._send_listing()

    def _request_data(self, m) -> None:
        self.stats["data_requests"] += 1
        if self.sending:
            self.stats["dropped_busy"] += 1     # 同一條連線:默默丟掉
            return
        if self.activity != "SENDING" or self.data_id != m.id:
            if m.id > len(self.logs) or m.id < 1:
                self._end_transfer()
                return
            self.data_id = int(m.id)
            self.data_size = self._info(self.data_id)[0]
        self.data_ofs = int(m.ofs)
        self.data_remaining = 0 if self.data_ofs >= self.data_size else self.data_size - self.data_ofs
        self.data_remaining = min(self.data_remaining, int(m.count))
        self.activity = "SENDING"
        self.sending = True
        self._handle_log_send()

    def _end_transfer(self) -> None:
        self.activity = "IDLE"
        self.sending = False

    def _handle_log_send(self) -> None:
        if not self.sending or self.armed:
            return
        if self.activity == "LISTING":
            self._send_listing()
        elif self.activity == "SENDING":
            for _ in range(self.num_sends):
                if self.activity != "SENDING" or not self._send_data():
                    break

    def _send_listing(self) -> None:
        if self._budget < MAX_FRAME or self._now - self._last_hb > 3.0:
            return
        size, t = (0, 0) if self.next_list == 0 else self._info(self.next_list)
        self._emit(self.tx.log_entry_send, self.next_list, self.num_logs, self.last_list, t, size)
        if self.next_list == self.last_list:
            self._end_transfer()
        else:
            self.next_list += 1

    def _read(self, ofs: int, n: int):
        lg = self.logs[self.data_id - 1]
        self.logging_stopped = True
        key = (self.data_id, ofs)
        if ofs in lg.read_errors and key not in self._errors_used:
            self._errors_used.add(key)
            return None
        return lg.data[ofs:ofs + n]

    def _send_data(self) -> bool:
        if self._budget < MAX_FRAME or self._now - self._last_hb > 3.0:
            return False
        n = min(self.data_remaining, 90)
        chunk = self._read(self.data_ofs, n)
        if chunk is None:
            chunk = b""
        nbytes = len(chunk)
        self._emit(self.tx.log_data_send, self.data_id, self.data_ofs, nbytes, chunk.ljust(90, b"\x00"))
        self.stats["sent_data"] += 1
        self.data_ofs += nbytes
        self.data_remaining -= nbytes
        if nbytes < 90 or self.data_remaining == 0:
            self._end_transfer()
        return True


_DEMO: list | None = None


def _bin_bytes(logdata) -> bytes:
    from .fakebin import write_logdata_to_bin
    fd, path = tempfile.mkstemp(suffix=".bin")
    os.close(fd)
    try:
        write_logdata_to_bin(logdata, path)
        with open(path, "rb") as fh:
            return fh.read()
    finally:
        os.remove(path)


def _demo_logs() -> list[SimLog]:
    global _DEMO
    if _DEMO is None:
        from . import sim, sim_flow
        now = int(time.time()) // 3600 * 3600       # 取整點:同一小時內檔名不變(「已存在就略過」才有效)
        _DEMO = [
            SimLog(_bin_bytes(sim.make_sim_logdata()), mtime=now - 3 * 86400),
            SimLog(b"", mtime=now - 2 * 86400),                       # 空 log(開機沒飛就關機)
            SimLog(_bin_bytes(sim.make_multi_flight_sim()[0]), mtime=now - 86400),
            SimLog(_bin_bytes(sim_flow.make_flow_sim()[0]), mtime=now - 3600),
        ]
    return _DEMO
