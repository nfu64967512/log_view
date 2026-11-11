r"""經 MAVLink 從飛控下載 log(core/mavlog.py)測試:對手是照 ArduPilot 原始碼行為寫的模擬飛控(core/sim_mavlog.py)。

  python tests\test_mavlog.py        (或 python -m pytest tests/test_mavlog.py -q)

涵蓋:清單 / 下載逐位元組一致、只請求一次;掉包 + 位元錯誤 + 請求遺失仍完整;數傳低頻寬;MAVLink1 飛控;
飛控傳輸中不會收到新請求(不被默默丟掉);回報大小比實際長(短讀)→ 截斷;偶發讀檔錯誤不誤判截斷;
解鎖拒絕 / 上鎖後恢復;空清單;取消;斷線逾時;收不到心跳的錯誤訊息;略過已存在 / 改名;
tcp: 連線;COM 口開不了的錯誤訊息;CLI(sim://)下載後能載入分析。
"""
from __future__ import annotations

import contextlib
import io
import os
import random
import socket
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from core import mavlog, sim_mavlog  # noqa: E402
from core.mavlog import MavLogCancelled, MavLogClient, MavLogError  # noqa: E402
from core.sim_mavlog import FakeArduPilot, SimLog  # noqa: E402

FAST = dict(idle_timeout=0.3, min_idle=0.05, list_timeout=0.4)


def _data(n: int, seed: int = 1) -> bytes:
    return np.random.default_rng(seed).integers(0, 256, n, dtype=np.uint8).tobytes()


def _client(fake, **kw) -> MavLogClient:
    opts = dict(FAST)
    opts.update(kw)
    c = MavLogClient(fake, **opts)
    c.wait_vehicle(timeout=3.0)
    return c


def _tmp() -> str:
    return tempfile.mkdtemp(prefix="mavlog_test_")


def _read(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def test_list_and_download_exact():
    logs = [SimLog(_data(150_000, 1), mtime=1_731_300_000), SimLog(b"", mtime=1_731_310_000),
            SimLog(_data(70_001, 2), mtime=0), SimLog(_data(90 * 500, 3), mtime=1_731_320_000)]
    fake = FakeArduPilot(logs, mav_type=22)
    c = _client(fake)
    assert c.vehicle.sysid == 1 and not c.vehicle.armed and "VTOL" in c.vehicle.describe()
    es = c.list_logs()
    assert [e.id for e in es] == [1, 2, 3, 4]
    assert [e.size for e in es] == [150_000, 0, 70_001, 45_000]
    assert es[0].when is not None and es[2].when is None          # time_utc = 0 → 沒有時間
    assert es[2].filename() == "log003.bin" and es[0].filename().startswith("log001_20")
    d = _tmp()
    for e in es:
        if e.size == 0:
            try:
                c.download(e, os.path.join(d, "x.bin"))
                raise AssertionError("空 log 應該報錯")
            except MavLogError as err:
                assert "空的" in str(err)
            continue
        r = c.download_to_dir(e, d)
        assert _read(r.path) == logs[e.id - 1].data, e.id
        assert r.requests == 1 and r.stalls == 0 and not r.truncated
        assert not r.dataflash                                     # 隨機資料不是 DataFlash
        assert not os.path.exists(r.path + ".part")
    assert fake.stats["dropped_busy"] == 0
    assert fake.logging_stopped                                     # 飛控讀 log 時停止記錄
    assert fake.stats["gcs_heartbeats"] >= 1
    ends = fake.stats["ends"]
    c.close()
    assert fake.stats["ends"] == ends + 1                           # 結束時送 LOG_REQUEST_END
    assert fake.closed


def test_lossy_link_recovers_exactly():
    data = _data(250_000, 7)
    for seed in (1, 2, 3):
        fake = FakeArduPilot([SimLog(data)], loss=0.05, corrupt=0.02, rx_loss=0.05, seed=seed)
        c = _client(fake)
        es = c.list_logs()
        r = c.download(es[0], os.path.join(_tmp(), "x.bin"))
        assert _read(r.path) == data, seed
        assert fake.stats["lost"] > 0 and fake.stats["corrupted"] > 0
        assert r.requests > 1
        assert c.bad > 0                                            # 位元錯誤的封包被 CRC 擋掉
        c.close()


def test_tx_loss_never_requests_while_busy():
    """只有飛控 → 地面站方向掉包時,補洞請求一定在飛控閒下來後才送(不會被默默丟掉)。"""
    data = _data(200_000, 9)
    fake = FakeArduPilot([SimLog(data)], loss=0.04, seed=4)
    c = _client(fake)
    r = c.download(c.list_logs()[0], os.path.join(_tmp(), "x.bin"))
    assert _read(r.path) == data
    assert fake.stats["dropped_busy"] == 0, fake.stats
    c.close()


def test_radio_bandwidth_and_mavlink1():
    data = _data(60_000, 11)
    fake = FakeArduPilot([SimLog(data, mtime=1_731_300_000)], link="radio", bytes_per_s=40_000,
                         loss=0.02, seed=5, mavlink1=True)
    c = _client(fake)
    es = c.list_logs()
    r = c.download(es[0], os.path.join(_tmp(), "x.bin"))
    assert _read(r.path) == data
    assert r.rate < 40_000                                          # 不可能比線路頻寬快
    c.close()


def test_short_read_means_truncated():
    data = _data(100_000, 12)
    fake = FakeArduPilot([SimLog(data, reported_size=130_000)])
    c = _client(fake)
    es = c.list_logs()
    assert es[0].size == 130_000
    r = c.download(es[0], os.path.join(_tmp(), "x.bin"))
    assert r.truncated and r.size == 100_000
    assert _read(r.path) == data
    assert "實際只讀得到" in r.summary()
    c.close()


def test_transient_read_errors_are_retried():
    data = _data(120_000, 13)
    fake = FakeArduPilot([SimLog(data, read_errors=(90 * 100, 90 * 900))])
    c = _client(fake)
    r = c.download(c.list_logs()[0], os.path.join(_tmp(), "x.bin"))
    assert not r.truncated and _read(r.path) == data
    assert r.requests >= 3
    c.close()


def test_armed_refused_then_disarm():
    fake = FakeArduPilot([SimLog(_data(9000))], armed=True)
    c = _client(fake)
    assert c.vehicle.armed and "解鎖中" in c.vehicle.describe()
    try:
        c.list_logs()
        raise AssertionError("解鎖中應該拒絕")
    except MavLogError as e:
        assert "上鎖" in str(e)
    # 地面站以為已上鎖、飛控其實還解鎖:飛控回 STATUSTEXT 拒絕
    c.vehicle.armed = False
    try:
        c.list_logs()
        raise AssertionError("飛控應該拒絕")
    except MavLogError as e:
        assert "上鎖" in str(e)
    assert any("Disarm for log download" in t for t in c.texts)
    # 上鎖後(下一個心跳)就能列清單
    fake.armed = False
    c.vehicle.armed = True
    es = c.list_logs()
    assert len(es) == 1 and es[0].size == 9000
    c.close()


def test_empty_log_list():
    c = _client(FakeArduPilot([]))
    assert c.list_logs() == []
    c.close()


def test_cancel_sends_end_and_leaves_no_file():
    data = _data(400_000, 14)
    fake = FakeArduPilot([SimLog(data)], link="slow")
    c = _client(fake)
    e = c.list_logs()[0]
    cancel = threading.Event()
    threading.Timer(0.3, cancel.set).start()
    path = os.path.join(_tmp(), "x.bin")
    t = time.monotonic()
    try:
        c.download(e, path, cancel=cancel)
        raise AssertionError("應該被取消")
    except MavLogCancelled:
        pass
    assert time.monotonic() - t < 2.0
    assert not os.path.exists(path) and not os.path.exists(path + ".part")
    assert fake.stats["ends"] >= 1 and not fake.sending
    c.close()


def test_dead_link_gives_up():
    data = _data(300_000, 15)
    fake = FakeArduPilot([SimLog(data)], link="slow")
    c = _client(fake, retries=2)
    e = c.list_logs()[0]
    threading.Timer(0.3, lambda: setattr(fake, "loss", 1.0)).start()
    t = time.monotonic()
    try:
        c.download(e, os.path.join(_tmp(), "x.bin"))
        raise AssertionError("斷線應該報錯")
    except MavLogError as err:
        assert "沒有收到新資料" in str(err)
    assert time.monotonic() - t < 15.0
    c.close()


class _NullLink:
    name = "null"

    def __init__(self, junk: bool = False):
        self.junk = junk

    def read(self) -> bytes:
        time.sleep(0.01)
        return bytes(random.getrandbits(8) for _ in range(40)).replace(b"\xfd", b"").replace(b"\xfe", b"") \
            if self.junk else b""

    def write(self, data: bytes) -> None:
        pass

    def close(self) -> None:
        pass


def test_no_heartbeat_messages():
    for junk, words in ((False, "沒收到任何資料"), (True, "鮑率")):
        c = MavLogClient(_NullLink(junk))
        try:
            c.wait_vehicle(timeout=0.4)
            raise AssertionError("應該逾時")
        except MavLogError as e:
            assert words in str(e), str(e)


def test_download_to_dir_skip_and_rename():
    data = _data(30_000, 16)
    fake = FakeArduPilot([SimLog(data, mtime=1_731_300_000)])
    c = _client(fake)
    e = c.list_logs()[0]
    d = _tmp()
    r1 = c.download_to_dir(e, d)
    r2 = c.download_to_dir(e, d)
    assert r2.skipped and r2.path == r1.path and "略過" in r2.summary()
    with open(r1.path, "ab") as fh:
        fh.write(b"x")
    r3 = c.download_to_dir(e, d)
    assert not r3.skipped and r3.path.endswith("_2.bin") and _read(r3.path) == data
    r4 = c.download_to_dir(e, d, skip_existing=False)
    assert r4.path.endswith("_3.bin")
    c.close()


def test_tcp_link():
    data = _data(80_000, 17)
    fake = FakeArduPilot([SimLog(data, mtime=1_731_300_000)])
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    stop = threading.Event()

    def bridge():
        conn, _ = srv.accept()
        conn.settimeout(0.005)
        while not stop.is_set():
            try:
                b = conn.recv(65536)
                if not b:
                    break
                fake.write(b)
            except socket.timeout:
                pass
            except OSError:
                break
            out = fake.read()
            if out:
                try:
                    conn.sendall(out)
                except OSError:
                    break
        conn.close()

    th = threading.Thread(target=bridge, daemon=True)
    th.start()
    try:
        c = MavLogClient.open(f"tcp:127.0.0.1:{port}", **FAST)
        assert c.name.startswith("tcp:")
        c.wait_vehicle(timeout=3)
        r = c.download(c.list_logs()[0], os.path.join(_tmp(), "x.bin"))
        assert _read(r.path) == data
        c.close()
    finally:
        stop.set()
        srv.close()


def test_open_errors():
    for url, words in (("", "請選擇連接埠"), ("COM99", "找不到"), ("tcp:127.0.0.1:1", "連不上")):
        try:
            mavlog.open_link(url)
            raise AssertionError(url)
        except MavLogError as e:
            assert words in str(e), (url, str(e))
    assert "佔用" in mavlog._open_error_text("COM5", PermissionError(13, "Access is denied."))
    assert isinstance(mavlog.list_ports(), list)


def test_helpers():
    have = np.array([1, 1, 0, 0, 1, 0, 1, 1, 0], dtype=bool)
    assert mavlog.missing_runs(have) == [(2, 4), (5, 6), (8, 9)]
    assert mavlog.missing_runs(np.ones(4, dtype=bool)) == []
    assert mavlog.pick_span([(2, 4), (5, 6), (8, 9)], 0) == (2, 4)
    assert mavlog.pick_span([(2, 4), (5, 6), (8, 9)], 1) == (2, 6)
    assert mavlog.pick_span([(2, 4), (5, 6), (8, 9)], 2) == (2, 9)
    es = [mavlog.LogEntry(1, 10, 0), mavlog.LogEntry(2, 0, 0), mavlog.LogEntry(3, 20, 0), mavlog.LogEntry(4, 0, 0)]
    assert [e.id for e in mavlog.pick_entries(es, ["latest"])] == [3]
    assert [e.id for e in mavlog.pick_entries(es, ["all", "1"])] == [1, 3]
    for bad in (["9"], ["x"]):
        try:
            mavlog.pick_entries(es, bad)
            raise AssertionError(bad)
        except MavLogError:
            pass
    assert mavlog.human_size(512) == "512 B" and mavlog.human_size(1536) == "1.5 KB"
    assert mavlog.human_size(5 * 1024 ** 2) == "5.0 MB"
    assert mavlog.LogEntry(7, 1, 315_532_800).when is None          # 1980 年 = 沒有時間


def test_cli_sim_download_and_load():
    import cli
    from core import logio
    d = _tmp()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(["mavlog", "--port", mavlog.SIM_URL])
    out = buf.getvalue()
    assert rc == 0 and "(空)" in out and "已連線" in out, out
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(["mavlog", "--port", mavlog.SIM_URL, "--get", "latest", "--out", d])
    assert rc == 0, buf.getvalue()
    files = [f for f in os.listdir(d) if f.endswith(".bin")]
    assert len(files) == 1 and files[0].startswith("log004_")
    path = os.path.join(d, files[0])
    assert _read(path) == sim_mavlog._demo_logs()[3].data
    ld = logio.load_bin(path)                                        # 下載回來的是能分析的 .bin
    assert ld.duration > 10 and "GPS" in ld.sources
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(["mavlog", "--port", mavlog.SIM_URL, "--get", "latest", "--out", d])
    assert rc == 0 and "略過" in buf.getvalue()
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        assert cli.main(["mavlog"]) == 2
        assert cli.main(["mavlog", "--port", "COM99"]) == 2
        assert cli.main(["mavlog", "--port", mavlog.SIM_URL, "--get", "99"]) == 2
    with contextlib.redirect_stdout(io.StringIO()):
        assert cli.main(["mavlog", "--ports"]) == 0


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    ok = 0
    for n, f in tests:
        t = time.perf_counter()
        try:
            f()
            ok += 1
            print(f"  [OK]   {n}({time.perf_counter() - t:.1f} s)")
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"  [FAIL] {n}: {type(e).__name__}: {e}")
    print(f"{ok}/{len(tests)} 通過" if ok < len(tests) else f"全部通過({ok}/{len(tests)})")
    return 0 if ok == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
