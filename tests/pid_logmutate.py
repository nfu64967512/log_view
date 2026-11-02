"""由合成 DataFlash log 衍生「竄改 / 邊界」log 的位元組(只給 PID 讀取器的測試與黃金母帶用;不代表任何實機)。

``variants(data)`` 吃 ``tests.pid_dfsynth.make_flight`` 產生的 .BIN 位元組,回傳 {名稱: 竄改後的位元組}:

  trunc_tail    最後 5 個位元組被截掉(SD 卡拔出 / 寫到一半:檔尾那一筆不完整)
  trunc_mid     從某筆 RATE 的中間切斷(檔案在中段結束)
  garbage_tail  檔尾多 300 個 0xFF
  dup_last      最後一整筆封包重複一次
  fmt_len_bad   RATE 的 FMT.Length 多 2(格式字元加起來對不上 → 必須大聲失敗,不能默默消失)
  fmt_char_x    RATE 的格式字元 'f' 換成 pymavlink 不支援的 'X'(開檔就失敗)
  t_nonmono     兩筆相鄰的 RATE 對調(TimeUS 倒退一次:讀取器不可排序)
  no_fmtu       FMTU / UNIT / MULT 全部拿掉(舊韌體:沒有單位資訊)
  tzero         第一筆 RATE 前多一筆 TimeUS=0 的 RATE(time_span 要忽略 t=0,LogIndex.t_range 不會)

全部是確定性的(同樣輸入 → 同樣位元組)。
"""

from __future__ import annotations

import struct

HEAD = b"\xa3\x95"
_FMT_LEN = 89     # 一筆 FMT 封包的長度(3 位元組 header + 86)


def parse_packets(data: bytes) -> tuple[list[tuple[int, int, int]], dict[int, int]]:
    """依檔頭的 FMT 表把整份 log 切成封包:回傳 ([(位移, 型別 id, 長度)], {型別 id: 長度})。同步丟失就丟 ValueError。"""
    lengths = {0x80: _FMT_LEN}
    pos = 0
    pkts: list[tuple[int, int, int]] = []
    while pos + 3 <= len(data):
        if data[pos:pos + 2] != HEAD:
            raise ValueError(f"lost sync at {pos}")
        tid = data[pos + 2]
        if tid == 0x80 and pos + _FMT_LEN <= len(data):
            t, ln, _name, _fmt, _cols = struct.unpack_from("<BB4s16s64s", data, pos + 3)
            lengths[t] = ln
        ln = lengths[tid]
        pkts.append((pos, tid, ln))
        pos += ln
    return pkts, lengths


def _names(data: bytes, pkts: list[tuple[int, int, int]]) -> tuple[dict[int, str], dict[str, int]]:
    by_id: dict[int, str] = {}
    fmt_pos: dict[str, int] = {}
    for pos, tid, _ln in pkts:
        if tid == 0x80:
            t, _l, name, _f, _c = struct.unpack_from("<BB4s16s64s", data, pos + 3)
            nm = name.split(b"\0")[0].decode()
            by_id[t] = nm
            fmt_pos[nm] = pos
    return by_id, fmt_pos


def variants(data: bytes) -> dict[str, bytes]:
    pkts, _lengths = parse_packets(data)
    names, fmt_pos = _names(data, pkts)
    id_of = {v: k for k, v in names.items()}
    rate_id = id_of["RATE"]
    out: dict[str, bytes] = {}

    out["trunc_tail"] = data[:-5]
    rate_pkts = [p for p in pkts if p[1] == rate_id]
    mid = rate_pkts[len(rate_pkts) // 2]
    out["trunc_mid"] = data[: mid[0] + 20]
    out["garbage_tail"] = data + b"\xff" * 300
    last = pkts[-1]
    out["dup_last"] = data + data[last[0]: last[0] + last[2]]

    b = bytearray(data)
    b[fmt_pos["RATE"] + 4] = b[fmt_pos["RATE"] + 4] + 2          # FMT.Length(3 位元組 header + 1 位元組型別之後)
    out["fmt_len_bad"] = bytes(b)

    b = bytearray(data)
    fo = fmt_pos["RATE"] + 3 + 1 + 1 + 4                         # Format 欄(16 位元組)的起點
    fmtstr = bytes(b[fo: fo + 16]).split(b"\0")[0]
    new = fmtstr.replace(b"f", b"X", 1)
    b[fo: fo + len(new)] = new
    out["fmt_char_x"] = bytes(b)

    i = len(rate_pkts) // 3                                       # 對調中段相鄰的兩筆 RATE
    a_, b_ = rate_pkts[i], rate_pkts[i + 1]
    if a_[0] + a_[2] != b_[0]:
        raise ValueError("RATE 封包不相鄰,無法做 t_nonmono")
    bb = bytearray(data)
    bb[a_[0]: b_[0] + b_[2]] = data[b_[0]: b_[0] + b_[2]] + data[a_[0]: a_[0] + a_[2]]
    out["t_nonmono"] = bytes(bb)

    drop = {id_of["UNIT"], id_of["MULT"], id_of["FMTU"]}
    keep = bytearray()
    for pos, tid, ln in pkts:
        if tid not in drop:
            keep += data[pos: pos + ln]
    out["no_fmtu"] = bytes(keep)

    first = rate_pkts[0]
    rec = bytearray(data[first[0]: first[0] + first[2]])
    rec[3:11] = struct.pack("<Q", 0)
    out["tzero"] = data[: first[0]] + bytes(rec) + data[first[0]:]
    return out
