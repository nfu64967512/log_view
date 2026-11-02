"""純函式指標（定義見 ``docs/pid_advisor.md`` §9）。輸入都是同一時間戳上的目標與實際；不平滑、不刪資料。

- ``tracking``：RMSE、MAE、峰值誤差、平均偏差、目標／實際 RMS、相關係數。
- ``estimate_lag``：互相關估延遲。先依 ``TimeUS`` 切成連續段（間隔 > 3 倍中位數就斷開），每段線性內插到固定間隔，
  在 ±max_lag 內找正規化互相關峰值；正值＝實際落後目標。報告原始 lag、相關係數、使用的段數與取樣間隔。
- ``detect_steps``／``step_response``：只對乾淨階躍算超調與安定時間；偵測不到就回空清單，呼叫端要標「不適用」。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

GAP_FACTOR = 3.0
#: numpy 2.0 才有 ``np.trapezoid``；舊版用 ``np.trapz``
_trapezoid = getattr(np, "trapezoid", None) or np.trapz  # type: ignore[attr-defined]


def tracking(target: np.ndarray, actual: np.ndarray, *, min_target_rms: float = 0.0) -> dict[str, Any]:
    t = np.asarray(target, dtype=float)
    a = np.asarray(actual, dtype=float)
    ok = np.isfinite(t) & np.isfinite(a)
    t, a = t[ok], a[ok]
    n = int(t.size)
    if n == 0:
        return {"n": 0}
    e = t - a
    trms = float(np.sqrt(np.mean(t * t)))
    out: dict[str, Any] = {
        "n": n,
        "rmse": float(np.sqrt(np.mean(e * e))),
        "mae": float(np.mean(np.abs(e))),
        "peak_abs_err": float(np.max(np.abs(e))),
        "bias": float(np.mean(e)),
        "target_rms": trms,
        "actual_rms": float(np.sqrt(np.mean(a * a))),
        "corr": None,
        "rel_rmse": None,
    }
    if n > 2 and np.std(t) > 0 and np.std(a) > 0:
        out["corr"] = float(np.corrcoef(t, a)[0, 1])
    # 接近零命令時百分比誤差不穩定：目標 RMS 低於門檻就不給相對誤差
    if trms > 0 and trms >= min_target_rms:
        out["rel_rmse"] = out["rmse"] / trms
    return out


def contiguous_chunks(t: np.ndarray, gap_factor: float = GAP_FACTOR) -> list[slice]:
    t = np.asarray(t, dtype=float)
    if t.size < 2:
        return [slice(0, t.size)] if t.size else []
    dt = np.diff(t)
    pos = dt[dt > 0]
    if pos.size == 0:
        return [slice(0, t.size)]
    med = float(np.median(pos))
    breaks = np.where((dt <= 0) | (dt > gap_factor * med))[0]
    out, start = [], 0
    for b in breaks:
        out.append(slice(start, int(b) + 1))
        start = int(b) + 1
    out.append(slice(start, t.size))
    return [s for s in out if s.stop - s.start >= 2]


def sampling(t: np.ndarray) -> dict[str, Any]:
    t = np.asarray(t, dtype=float)
    if t.size < 2:
        return {"n": int(t.size)}
    dt = np.diff(t)
    pos = dt[dt > 0]
    med = float(np.median(pos)) if pos.size else math.nan
    return {
        "n": int(t.size),
        "dt_median_s": med,
        "rate_hz": (1.0 / med) if med and med > 0 else None,
        "dt_p99_s": float(np.percentile(pos, 99)) if pos.size else None,
        "gaps": int(np.sum(dt > GAP_FACTOR * med)) if pos.size else 0,
        "non_monotonic": int(np.sum(dt <= 0)),
    }


def estimate_lag(t: np.ndarray, target: np.ndarray, actual: np.ndarray, *, max_lag_s: float = 0.5,
                 min_chunk_s: float = 2.0) -> dict[str, Any]:
    t = np.asarray(t, dtype=float)
    x = np.asarray(target, dtype=float)
    y = np.asarray(actual, dtype=float)
    chunks = [c for c in contiguous_chunks(t) if t[c.stop - 1] - t[c.start] >= min_chunk_s]
    if not chunks:
        return {"lag_s": None, "reason": f"沒有長度 ≥ {min_chunk_s} s 的連續段"}
    dts = [float(np.median(np.diff(t[c]))) for c in chunks]
    dt = float(np.median(dts))
    nlag = max(1, int(round(max_lag_s / dt)))
    acc = np.zeros(2 * nlag + 1)
    ex = ey = 0.0
    used = 0
    for c in chunks:
        tc = t[c]
        grid = np.arange(tc[0], tc[-1], dt)
        if grid.size <= 2 * nlag + 2:
            continue
        xi = np.interp(grid, tc, x[c])
        yi = np.interp(grid, tc, y[c])
        xi = xi - xi.mean()
        yi = yi - yi.mean()
        m = grid.size
        for k in range(-nlag, nlag + 1):
            # k > 0：y 落後 x k 個樣本 ⇒ x[i] 對 y[i+k]
            if k >= 0:
                acc[k + nlag] += float(np.dot(xi[: m - k], yi[k:]))
            else:
                acc[k + nlag] += float(np.dot(xi[-k:], yi[: m + k]))
        ex += float(np.dot(xi, xi))
        ey += float(np.dot(yi, yi))
        used += 1
    if used == 0 or ex <= 0 or ey <= 0:
        return {"lag_s": None, "reason": "連續段太短或訊號沒有變化（目標或實際為常數）"}
    r = acc / math.sqrt(ex * ey)
    k = int(np.argmax(r))
    at_edge = k in (0, 2 * nlag)
    corr = float(r[k])
    return {
        "lag_s": (k - nlag) * dt,
        "corr_at_lag": corr,
        "dt_s": dt,
        "chunks_used": used,
        "max_lag_s": max_lag_s,
        "at_search_edge": at_edge,  # 峰值落在搜尋邊界 ⇒ 真正的延遲可能更大
        # 可採信＝峰值不在搜尋邊界、且峰值相關 ≥ MIN_LAG_CORR。MIN_LAG_CORR 是報告提示值（沒有文獻依據）：相關太低時，互相關峰值
        # 主要反映雜訊與擾動，不代表目標到實際的延遲。
        "reliable": (not at_edge) and corr >= MIN_LAG_CORR,
        "min_corr_for_reliable": MIN_LAG_CORR,
        "method": "連續段線性內插到固定間隔、去平均、正規化互相關取峰值；正值＝實際落後目標",
    }


MIN_LAG_CORR = 0.3


def band_rms(t: np.ndarray, x: np.ndarray, edges_hz: tuple[float, ...], *, nperseg: int = 1024) -> list[float | None]:
    """各頻帶的 RMS（Welch 功率譜在帶內積分再開根號；單位同 x）。用最長的連續段內插到固定間隔；樣本太少的頻帶回 None。

    只反映「取樣率一半以下」的內容；edges 超過 Nyquist 的頻帶回 None。這不是完整的陀螺頻譜（那需要 batch sampler 或 raw IMU）。
    """
    from scipy import signal

    t = np.asarray(t, dtype=float)
    chunks = contiguous_chunks(t)
    if not chunks:
        return [None] * (len(edges_hz) - 1)
    c = max(chunks, key=lambda s: s.stop - s.start)
    tc = t[c]
    if tc.size < 16:
        return [None] * (len(edges_hz) - 1)
    dt = float(np.median(np.diff(tc)))
    grid = np.arange(tc[0], tc[-1], dt)
    xi = np.interp(grid, tc, np.asarray(x, dtype=float)[c])
    xi = xi - xi.mean()
    fs = 1.0 / dt
    f, p = signal.welch(xi, fs=fs, nperseg=min(xi.size, nperseg))
    out: list[float | None] = []
    for lo, hi in zip(edges_hz[:-1], edges_hz[1:], strict=True):
        if lo >= fs / 2:
            out.append(None)
            continue
        m = (f >= lo) & (f < hi)
        out.append(float(np.sqrt(_trapezoid(p[m], f[m]))) if m.sum() >= 2 else None)
    return out


@dataclass(frozen=True)
class Step:
    i0: int  # 階躍開始（前一個穩定值的最後一點）
    i1: int  # 到達新值的第一點
    i_end: int  # 保持段最後一點
    t_step: float
    before: float
    after: float

    @property
    def jump(self) -> float:
        return self.after - self.before


def detect_steps(t: np.ndarray, target: np.ndarray, *, min_jump: float, rise_max_s: float = 0.1,
                 hold_min_s: float = 0.5, pre_min_s: float = 0.3, hold_tol_frac: float = 0.1) -> list[Step]:
    """乾淨階躍：之前 ≥ pre_min_s 近乎不變、在 ≤ rise_max_s 內跳 ≥ min_jump、之後 ≥ hold_min_s 近乎不變（容差＝hold_tol_frac×跳幅）。"""
    t = np.asarray(t, dtype=float)
    x = np.asarray(target, dtype=float)
    n = t.size
    if n < 3:
        return []
    # 每個起點 s 在 rise_max_s 內能到的最後一點 j(s)；跳幅夠大的 s 才是候選（向量化，避免逐點掃視窗）
    jidx = np.searchsorted(t, t[:-1] + rise_max_s, side="right") - 1
    cand = np.where(np.abs(x[jidx] - x[:-1]) >= min_jump)[0]
    steps: list[Step] = []
    next_allowed = 0
    for s in cand:
        s = int(s)
        j = int(jidx[s])
        if s < next_allowed or j <= s:
            continue
        before, after = float(x[s]), float(x[j])
        tol = hold_tol_frac * abs(after - before)
        p0 = int(np.searchsorted(t, t[s] - pre_min_s, side="left"))
        if t[s] - t[p0] < pre_min_s * 0.999 or np.any(np.abs(x[p0 : s + 1] - before) > tol):
            continue
        if t[-1] - t[j] < hold_min_s:
            continue
        h1 = int(np.searchsorted(t, t[j] + hold_min_s, side="right"))
        if np.any(np.abs(x[j:h1] - after) > tol):
            continue
        out_after = np.where(np.abs(x[j:] - after) > tol)[0]
        k1 = j + int(out_after[0]) - 1 if out_after.size else n - 1
        leave = np.where(np.abs(x[s : j + 1] - before) > tol)[0]
        k = s + int(leave[0]) if leave.size else j  # 第一個離開舊值的點＝指令改變時刻
        steps.append(Step(k - 1, j, k1, float(t[k]), before, after))
        next_allowed = j + 1  # 同一個階躍的其他起點都 < j；下一個階躍的起點可以落在本階躍的保持段裡
    return steps


def step_response(t: np.ndarray, actual: np.ndarray, step: Step, *, settle_band_frac: float = 0.1) -> dict[str, Any]:
    """超調（％，相對跳幅）、10–90 % 上升時間、安定時間（之後一直留在 ±band×跳幅 內的最早時刻，相對 t_step）。"""
    t = np.asarray(t, dtype=float)
    y = np.asarray(actual, dtype=float)
    seg = slice(step.i0, step.i_end + 1)
    ts, ys = t[seg], y[seg]
    jump = step.jump
    if jump == 0 or ts.size < 3:
        return {"applicable": False}
    rel = (ys - step.before) / jump  # 舊值→新值正規化成 0→1（兩個方向都適用）
    overshoot = max(0.0, (float(np.max(rel)) - 1.0) * 100.0)
    rise = None
    try:
        i10 = int(np.argmax(rel >= 0.1))
        i90 = int(np.argmax(rel >= 0.9))
        if rel[i10] >= 0.1 and rel[i90] >= 0.9:
            rise = float(ts[i90] - ts[i10])
    except ValueError:
        pass
    inside = np.abs(rel - 1.0) <= settle_band_frac
    settle = None
    if inside[-1]:
        last_out = np.where(~inside)[0]
        k = int(last_out[-1]) + 1 if last_out.size else 0
        settle = float(ts[k] - step.t_step) if k < ts.size else None
    return {
        "applicable": True,
        "t_step": step.t_step,
        "jump": jump,
        "overshoot_pct": overshoot,
        "rise_10_90_s": rise,
        "settling_s": settle,
        "settle_band_frac": settle_band_frac,
        "settled_within_hold": settle is not None,
    }


def rms(x: np.ndarray) -> float | None:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(np.sqrt(np.mean(x * x))) if x.size else None


def percentiles(x: np.ndarray, qs: tuple[float, ...] = (1, 50, 99)) -> dict[str, float] | None:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if not x.size:
        return None
    return {f"p{int(q)}": float(np.percentile(x, q)) for q in qs}


#: 控制迴路擺動（振鈴）的搜尋頻帶（Hz）：太低的是飄移（陣風、飛手修正），太高的不是姿態串級的擺動
RING_BAND_HZ = (0.08, 1.5)


def bandpass(x: np.ndarray, lo: float, hi: float, dt: float) -> np.ndarray:
    """二階 Butterworth 帶通（零相位），先去平均。``x`` 要是等間隔取樣、間隔 ``dt`` 秒。"""
    from scipy import signal

    sos = signal.butter(2, [lo, hi], btype="band", fs=1.0 / dt, output="sos")
    return np.asarray(signal.sosfiltfilt(sos, x - x.mean()))


def spec_args(n: int, dt: float) -> dict[str, int]:
    """Welch／跨譜的參數：區段長＝資料的一半（上限 20 s、下限 6 s）、75% 重疊、補零到 8192 點（只讓峰值位置更準，不增加頻率解析度）。"""
    nper = int(min(max(n * dt / 2.0, 6.0), 20.0) / dt)
    return {"nperseg": nper, "noverlap": int(0.75 * nper), "nfft": max(8192, nper)}


def main_freq(x: np.ndarray, dt: float, band: tuple[float, float] = RING_BAND_HZ) -> dict[str, float]:
    """等間隔訊號在 ``band`` 內的主頻（Hz）、窄帶程度（主峰 ±30% 內的功率佔帶內總功率的比例）與頻率解析度。"""
    from scipy import signal

    xb = bandpass(x, band[0], band[1], dt)
    sa = spec_args(x.size, dt)
    f, p = signal.welch(xb, fs=1.0 / dt, **sa)
    m = (f >= band[0]) & (f <= band[1])
    fp = float(f[m][int(np.argmax(p[m]))])
    nb = (f >= fp * 0.7) & (f <= fp * 1.3)
    return {"f_hz": fp, "band_power_frac": float(p[nb].sum() / max(p[m].sum(), 1e-30)), "freq_resolution_hz": 1.0 / (sa["nperseg"] * dt)}


def dominant_freq(t: np.ndarray, x: np.ndarray, *, fmin: float = 0.05) -> float | None:
    """目標訊號的主頻（Hz）：最長連續段內插後 FFT 峰值。用來比較前後架次的指令頻率是否相近，不是頻譜分析。"""
    t = np.asarray(t, dtype=float)
    chunks = contiguous_chunks(t)
    if not chunks:
        return None
    c = max(chunks, key=lambda s: s.stop - s.start)
    tc = t[c]
    if tc.size < 16:
        return None
    dt = float(np.median(np.diff(tc)))
    grid = np.arange(tc[0], tc[-1], dt)
    xi = np.interp(grid, tc, np.asarray(x, dtype=float)[c])
    xi = xi - xi.mean()
    if not np.any(xi):
        return None
    spec = np.abs(np.fft.rfft(xi))
    f = np.fft.rfftfreq(xi.size, dt)
    m = f >= fmin
    if not np.any(m):
        return None
    return float(f[m][int(np.argmax(spec[m]))])
