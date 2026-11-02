"""yaw 串級（角度外環＋速率內環）的擺動診斷：機頭在懸停中來回轉時，量「擺多快、阻尼多少、內環有多快、串級模型說得通嗎」。

為什麼需要它——``rate`` 子指令的「目標→實際延遲」在 yaw 機頭鎖定時**不能當內迴圈延遲**：
``RATE.YDes`` 是角度外環從誤差算出來的（``YDes = f(DesYaw − Yaw)``），``RATE.Y`` 是機頭轉動的速率，
只要目標機頭不動（``DesYaw`` 近乎常數，飛手 yaw 桿在中位），兩者就受運動學恆等式約束：``d(YDes)/dt = −K·Y``（K 是外環的有效增益）。
所以在任何持續擺動裡 ``Y`` 必然落後 ``YDes`` 約 90°，互相關峰值落在擺動週期的 1/4，跟內迴圈快不快無關。
內迴圈的資訊要看兩處：``YOut→Y``（內環輸出到轉速），以及飛手 yaw 桿脈衝（目標由桿給，不是由機頭誤差算出，是天然的階躍）。這個模組做這些事。

模型（簡化，**不是驗證**）：
- 受控體：偏航角加速度 ``dY/dt = k·u``（``u`` ＝ ``RATE.YOut``，無單位的輸出），k 的單位 deg/s² 每單位輸出；
- 內環：P（``Q_A_RAT_YAW_P``，單位輸出每 rad/s）⇒ 內環頻寬 ``ω_r = P·k_rad``（1/s），即 ``dY/dt = ω_r·(YDes − Y)``；I 項在擺動頻率附近影響很小，忽略；
- 外環：有效增益 ``K``（1/s），目標機頭固定。
閉迴路特徵式 ``s² + ω_r·s + K·ω_r = 0`` ⇒ ``ω_n = √(K·ω_r)``、``ζ = ½·√(ω_r/K)``。
內環頻寬遠低於外環增益（``ω_r ≪ K``）時 ζ 很小：穩定但會被擾動激出長尾的振鈴，頻率落在 ``ω_n``。

量測方法與已知偏差（合成資料驗證過，``tests/test_pid_yawloop.py``）：
- 擺動頻率：誤差（帶通 0.08–1.5 Hz）的 Welch 功率譜主峰；窄帶程度＝主峰 ±30% 內的功率佔比。
- 阻尼：誤差自相關第一個負谷之後的第一個正峰 ρ(T_d)，``ζ ≈ δ/√(4π²+δ²)``，``δ = −ln ρ``（白雜訊激勵的二階系統）。單一區段週期數少、變異大；
  多區段合併（``pooled``）平均自相關後再估。
- 內環頻寬：(a) 飛手 yaw 桿脈衝，對每次脈衝擬合 ``dY/dt = ω_r·(YDes − Y)``（YDes 當輸入）；(b) 跨譜／回歸估 k 再乘 P。(b) 是閉迴路估計，合成測試**偏低 5–30%**。
- 桿在中位的區段裡，``YDes→Y`` 互相關延遲與擺動週期 1/4 比較（``quadrature``）。

機型（``VehicleProfile``，見 ``core.vehicle``）：QuadPlane 與多旋翼共用同一份數值，只有『參數名、油門表、視窗、桿脈衝的範圍』依機型——
- 參數名走 ``profile.p('att', …)``：QuadPlane ``Q_A_RAT_YAW_P`` / ``Q_A_ANG_YAW_P``、多旋翼 ``ATC_RAT_YAW_P`` / ``ATC_ANG_YAW_P``；
- 懸停配平用 ``profile.thr_msg``（QuadPlane ``QTUN``、多旋翼 ``CTUN``）；
- 預設視窗：QuadPlane＝飛行中、RATE 連續的 VTOL 段（``rate.vtol_windows``）；多旋翼＝解鎖 ∩ 空中 ∩ 非特殊模式（``rate.flight_windows``，標籤是模式名，附 ``window_source``）；
- **桿脈衝只認空中**（多旋翼）：解鎖／上鎖時的舵量（±420 µs）與落地翻覆的尾段不是 yaw 指令，不是『視窗內 R² 低就丟掉』，而是不在空中視窗內就不納入
  （空中視窗＝解鎖段內 EV 28→17／18 或油門＋高度，再用 ``CTUN`` 油門修掉落地尾段）；被排除的候選會列在 ``stick_pulses.excluded``；
- 需要 ``ANG``（全速率的姿態角；4.6.x 有，舊韌體與模擬 bin 沒有 → 『沒有 ANG』，沿用 ``DataFlashLog.require`` 的字句）；
- 多旋翼的結果標『初步』（``preliminary``）：串級模型只在 QuadPlane 實機與合成資料上驗證過，在多旋翼上的有效性未驗證；
- 不支援的機型（固定翼、直升機、未知）：資料齊全也明示 N/A 並附原因，不用錯誤的假設分析。

``sink``（選配）：給了就把每個分析視窗**實際用來算的**誤差（``("yaw", 視窗標籤)``：t／err／err_bp）與帶通誤差的自相關（``("yaw_acf", 視窗標籤)``：lag_s／acf）放進去；不改任何輸出。
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import optimize, signal

from core import flightwin
from core.vehicle import KIND_QUADPLANE
from pid_advisor import firmware as fwmod
from pid_advisor import metrics
from pid_advisor import windows as winmod
from pid_advisor.dflog import DataFlashLog, MissingData
from pid_advisor.rate import mode_filter_notes, rate_windows, tail_note
from pid_advisor.segments import segment

#: 重取樣間隔（s）；RATE／ANG 約 200 Hz
DT = 0.005
#: 區段至少這麼長才做頻譜與自相關（s）
MIN_WINDOW_S = 15.0
#: 擺動搜尋與阻尼估計用的帶通（Hz）：太低的是飄移（陣風、飛手修正），太高的不是這個串級的擺動
RING_BAND_HZ = metrics.RING_BAND_HZ
#: 單一區段自相關估阻尼至少要有這麼多個週期才採信；合併估計要這麼多個週期（報告提示值，沒有文獻依據）
MIN_CYCLES = 6.0
MIN_CYCLES_POOLED = 20.0
#: 窄帶程度低於此值就不說「單一頻率的擺動」（報告提示值）
MIN_BAND_FRAC = 0.35
#: 外環有效增益取這個頻段（Hz）內 ``err→YDes`` 增益的中位數
OUTER_GAIN_BAND_HZ = (0.05, 0.3)
#: 懸停油門判準：``QTUN.ThO`` ≥ 此比例 × ``QTUN.ThH`` 才算離地懸停；再各退幾秒避開起飛與降落的暫態
HOVER_THR_FRAC = 0.7
EDGE_MARGIN_S = (4.0, 2.0)
#: 桿活動前後各排除幾秒（算「桿在中位」的區段用）
STICK_GUARD_S = 1.5
#: 桿脈衝：偏離中位超過這麼多 µs 才算；脈衝窗口＝起點前 0.3 s 到起點後 3.0 s；擬合 R² 低於此值不採用
PULSE_MIN_DEV_US = 80.0
PULSE_WINDOW_S = (0.3, 3.0)
PULSE_MIN_R2 = 0.5
#: 離地高度（``POS.RelHomeAlt``）：區段內高度範圍超過 ``ALT_STEADY_RANGE_M`` 就標「不是定高」；桿脈衝依 ``ALT_SPLIT_M`` 分近地／高處（兩個都是報告提示值，沒有文獻依據）
ALT_SPLIT_M = 3.0
ALT_STEADY_RANGE_M = 2.0
#: 敏感度表的倍率
P_SCALES = (1.0, 1.5, 2.0, 3.0)
K_SCALES = (1.0, 2 / 3, 0.5)
SENSITIVITY_NOTE = "這是模型敏感度，不是建議值：k 只估到約 ±30%，且模型沒有馬達／ESC 遲滯、輸出飽和與雜訊放大"
#: 多旋翼的『初步』說明（``preliminary.notes``）。依據：串級模型的驗證資料只有 QuadPlane 實機 log 與合成 log；多旋翼的實機資料沒有 yaw 階躍／doublet 測試
COPTER_PRELIM_NOTES = (
    "串級模型（ω_r = P·k、f_n、ζ）只在 QuadPlane 實機 log 與合成資料上驗證；在多旋翼（含 hexa）上的有效性未驗證——模型比對只當線索，結論標『初步』",
    "沒有 yaw 桿脈衝的懸停資料裡，偏航權限 k 的估計（回歸／跨譜）相關性低、不可採信；內環頻寬 ω_r 只能由飛手的空中桿脈衝量到（沒有脈衝就沒有 ω_r）",
)
#: 被排除的桿量候選最多列出幾筆（總數另計）
EXCLUDED_LIST_MAX = 20
#: 多旋翼的指定區間有超過這麼多秒不在空中區間內就警告（報告提示值，沒有文獻依據；預設視窗的起降修剪邊界約 1~4 s，不算）
COVERAGE_WARN_S = 3.0


def wrap180(x: Any) -> np.ndarray:
    return (np.asarray(x, dtype=float) + 180.0) % 360.0 - 180.0


def acf_unbiased(x: np.ndarray, max_lag_s: float = 40.0, dt: float = DT) -> np.ndarray:
    """無偏自相關（除以重疊長度），正規化到 lag 0 ＝ 1，只回到 ``max_lag_s`` 或資料的一半。"""
    n = x.size
    ac = signal.correlate(x - x.mean(), x - x.mean(), mode="full", method="fft")[n - 1:]
    ac = ac / np.arange(n, 0, -1)
    ac = ac / ac[0]
    return np.asarray(ac[: max(2, min(n // 2, int(max_lag_s / dt)))])


def zeta_from_acf(a: np.ndarray, dt: float = DT) -> dict[str, Any]:
    """第一個負谷之後的第一個正峰 ρ ⇒ ζ（白雜訊激勵的二階系統）；找不到就回 ``zeta=None`` 與原因。"""
    valleys, _ = signal.find_peaks(-a, prominence=0.1)
    if not valleys.size:
        return {"zeta": None, "reason": "自相關沒有明顯的負谷（不是振盪型）"}
    v = int(valleys[0])
    peaks, _ = signal.find_peaks(a, prominence=0.05)
    peaks = peaks[peaks > v]
    if not peaks.size or a[int(peaks[0])] <= 0.02:
        return {"zeta": None, "valley": float(a[v]), "valley_lag_s": v * dt, "reason": "負谷之後沒有可用的正峰（衰減太快或資料太短）"}
    pk = int(peaks[0])
    rho = float(a[pk])
    delta = -math.log(rho)
    return {"zeta": delta / math.sqrt(4 * math.pi ** 2 + delta ** 2), "rho_at_period": rho, "period_from_acf_s": pk * dt,
            "valley": float(a[v]), "valley_lag_s": v * dt,
            "method": "第一個負谷之後的第一個正峰 ρ；ζ = δ/√(4π²+δ²)，δ = −ln ρ（白雜訊激勵的二階系統）"}


def ringing(e: np.ndarray, dt: float = DT) -> dict[str, Any]:
    """誤差的擺動：主頻、窄帶程度、自相關阻尼。``e`` 是等間隔的 yaw 誤差（deg）。"""
    mf = metrics.main_freq(e, dt)
    dur = e.size * dt
    out: dict[str, Any] = {**mf, "period_s": 1.0 / mf["f_hz"], "cycles_in_window": dur * mf["f_hz"],
                           "error_band_rms_deg": float(metrics.bandpass(e, *RING_BAND_HZ, dt=dt).std()),
                           "single_tone": mf["band_power_frac"] >= MIN_BAND_FRAC}
    acf = zeta_from_acf(acf_unbiased(metrics.bandpass(e, *RING_BAND_HZ, dt=dt), dt=dt), dt)
    acf["reliable"] = bool(out["cycles_in_window"] >= MIN_CYCLES)
    out["acf"] = acf
    return out


def pooled_ringing(errors: list[np.ndarray], dt: float = DT, max_lag_s: float = 20.0) -> dict[str, Any]:
    """多個區段的自相關依樣本數加權平均後再估 ζ（單一區段只有 4–9 個週期，變異大）。"""
    if not errors:
        return {"zeta": None, "reason": "沒有區段"}
    acs = []
    ws = []
    for e in errors:
        a = acf_unbiased(metrics.bandpass(e, *RING_BAND_HZ, dt=dt), max_lag_s=max_lag_s, dt=dt)
        acs.append(a)
        ws.append(e.size)
    m = min(len(a) for a in acs)
    avg = np.average(np.vstack([a[:m] for a in acs]), axis=0, weights=ws)
    avg = avg / avg[0]
    z = zeta_from_acf(avg, dt)
    total_s = sum(ws) * dt
    f = (1.0 / z["period_from_acf_s"]) if z.get("zeta") is not None else None
    z.update({"n_windows": len(errors), "total_s": total_s, "cycles_total": (total_s * f) if f else None,
              "reliable": bool(f and total_s * f >= MIN_CYCLES_POOLED)})
    return z


def _cross_at(u: np.ndarray, v: np.ndarray, f0: float, dt: float = DT) -> dict[str, float]:
    """u→v 的跨譜在 f0（取最近的頻格）：H = Puv/Puu 的增益、相位（度）與相干。"""
    sa = metrics.spec_args(u.size, dt)
    f, cuv = signal.csd(u - u.mean(), v - v.mean(), fs=1.0 / dt, **sa)
    _, puu = signal.welch(u - u.mean(), fs=1.0 / dt, **sa)
    _, pvv = signal.welch(v - v.mean(), fs=1.0 / dt, **sa)
    i = int(np.argmin(np.abs(f - f0)))
    h = cuv[i] / puu[i]
    return {"f_hz": float(f[i]), "gain": float(abs(h)), "phase_deg": float(np.degrees(np.angle(h))),
            "coherence": float(abs(cuv[i]) ** 2 / (puu[i] * pvv[i]))}


def outer_gain(e: np.ndarray, ydes: np.ndarray, dt: float = DT) -> dict[str, Any]:
    """角度外環的實測有效增益：``err→YDes`` 在低頻段的跨譜增益中位數（含 sqrt controller 的加速度限制造成的降低）。"""
    sa = metrics.spec_args(e.size, dt)
    f, c = signal.csd(e - e.mean(), ydes - ydes.mean(), fs=1.0 / dt, **sa)
    _, pee = signal.welch(e - e.mean(), fs=1.0 / dt, **sa)
    h = c / pee
    m = (f >= OUTER_GAIN_BAND_HZ[0]) & (f <= OUTER_GAIN_BAND_HZ[1])
    if m.sum() < 2:
        return {"gain": None, "reason": "頻段內頻格太少"}
    return {"gain": float(np.median(np.abs(h[m]))), "band_hz": list(OUTER_GAIN_BAND_HZ)}


def quadrature_check(t: np.ndarray, ydes: np.ndarray, y: np.ndarray, stick_free: np.ndarray, f_ring: float) -> dict[str, Any]:
    """桿在中位的樣本上，``YDes→Y`` 互相關延遲與擺動週期的 1/4 比較。接近 ⇒ 這個延遲是外環運動學造成的，不是內迴圈延遲。"""
    keep = stick_free
    if keep.sum() * DT < 6.0:
        return {"matches_quarter_period": None, "reason": "桿在中位的樣本不到 6 s"}
    lag = metrics.estimate_lag(t[keep], ydes[keep], y[keep], max_lag_s=3.0, min_chunk_s=3.0)
    q = 0.25 / f_ring
    lag_s = lag.get("lag_s")
    return {"stick_free_frac": float(keep.mean()), "lag_s": lag_s, "corr": lag.get("corr_at_lag"), "reliable": lag.get("reliable"),
            "quarter_period_s": q,
            "matches_quarter_period": (None if lag_s is None else bool(abs(lag_s - q) <= 0.3 * q)),
            "meaning": "matches＝True：YDes→Y 的延遲≈擺動週期 1/4，是外環運動學造成的，不含內迴圈資訊（容許 ±30%，提示用）"}


def altitude_stats(t_pos: np.ndarray, h: np.ndarray, t0: float, t1: float) -> dict[str, Any] | None:
    """區段內的離地高度統計（``POS.RelHomeAlt``，m）。沒有樣本回 None。``steady`` ＝ 區段內高度範圍 ≤ ``ALT_STEADY_RANGE_M``（不是爬升或下降）。"""
    m = (t_pos >= t0) & (t_pos <= t1) & np.isfinite(h)
    if not m.any():
        return None
    x = h[m]
    rng = float(x.max() - x.min())
    return {"median_m": float(np.median(x)), "p90_m": float(np.percentile(x, 90)), "min_m": float(x.min()), "max_m": float(x.max()),
            "range_m": rng, "frac_above_split": float(np.mean(x >= ALT_SPLIT_M)), "steady": bool(rng <= ALT_STEADY_RANGE_M),
            "source": "POS.RelHomeAlt"}


def stick_groups(t_rc: np.ndarray, rc: np.ndarray, centre: float, min_dev_us: float = PULSE_MIN_DEV_US,
                 windows: list[tuple[float, float]] | None = None) -> list[np.ndarray]:
    """桿量偏離中位超過 ``min_dev_us`` 的樣本，相隔 > 1 s 就分成不同次脈衝；回每次脈衝的樣本索引。``windows`` 給了（非空）就只看這些時間區間內的樣本。"""
    sel = np.abs(rc - centre) > min_dev_us
    if windows:
        wm = np.zeros(t_rc.size, bool)
        for a, b in windows:
            wm |= (t_rc >= a) & (t_rc <= b)
        sel &= wm
    idx = np.where(sel)[0]
    if not idx.size:
        return []
    return np.split(idx, np.where(np.diff(t_rc[idx]) > 1.0)[0] + 1)


def stick_pulses(t: np.ndarray, ydes: np.ndarray, y: np.ndarray, t_rc: np.ndarray, rc: np.ndarray, *, centre: float,
                 min_dev_us: float = PULSE_MIN_DEV_US, windows: list[tuple[float, float]] | None = None,
                 alt: tuple[np.ndarray, np.ndarray] | None = None) -> dict[str, Any]:
    """飛手 yaw 桿脈衝當天然階躍：對每次脈衝擬合 ``dY/dt = ω_r·(YDes − Y)``。

    YDes 當輸入（它含外環回授，脈衝期間桿給的速率目標佔主導）；沒建模擾動與 I 項。``windows`` 給了就只看這些時間區間內的脈衝。
    """
    dev = rc - centre
    groups = stick_groups(t_rc, rc, centre, min_dev_us, windows)
    if not groups:
        return {"n_events": 0, "events": [], "reason": f"沒有偏離中位超過 {min_dev_us:g} µs 的桿量"}
    events = []
    for gi in groups:
        t_on = float(t_rc[gi[0]])
        mm = (t >= t_on - PULSE_WINDOW_S[0]) & (t <= t_on + PULSE_WINDOW_S[1])
        if mm.sum() < 100:
            continue
        tr, yd, yy = t[mm], ydes[mm], y[mm]
        d = np.diff(tr, prepend=tr[0])

        def model(wr: float, yd: np.ndarray = yd, yy: np.ndarray = yy, d: np.ndarray = d) -> np.ndarray:
            ym = np.empty_like(yy)
            ym[0] = yy[0]
            for i in range(1, yy.size):
                ym[i] = ym[i - 1] + wr * (yd[i - 1] - ym[i - 1]) * d[i]
            return ym

        r = optimize.minimize_scalar(lambda w, model=model, yy=yy: float(np.sum((model(w) - yy) ** 2)), bounds=(0.05, 5.0), method="bounded")
        wr = float(r.x)
        ss_tot = float(np.sum((yy - yy.mean()) ** 2))
        r2 = 1.0 - float(np.sum((model(wr) - yy) ** 2)) / ss_tot if ss_tot > 0 else float("nan")
        ev: dict[str, Any] = {"t_on_s": t_on, "peak_dev_us": float(dev[gi][np.argmax(np.abs(dev[gi]))]), "omega_r_1ps": wr, "tau_s": 1.0 / wr,
                              "r2": r2, "ydes_swing_dps": float(yd.max() - yd.min())}
        if alt is not None:
            am = (alt[0] >= t_on - PULSE_WINDOW_S[0]) & (alt[0] <= t_on + PULSE_WINDOW_S[1]) & np.isfinite(alt[1])
            ev["alt_m"] = float(np.median(alt[1][am])) if am.any() else None
        events.append(ev)
    if not events:
        return {"n_events": 0, "n_used": 0, "events": [], "min_r2": PULSE_MIN_R2, "reason": "有偏離中位的桿量，但脈衝窗口內的樣本不足（< 100），無法擬合"}
    used = [ev for ev in events if ev["r2"] >= PULSE_MIN_R2]
    out: dict[str, Any] = {"n_events": len(events), "n_used": len(used), "events": events, "min_r2": PULSE_MIN_R2,
                           "method": "每次脈衝窗口（起點前 0.3 s～後 3.0 s）擬合 dY/dt = ω_r·(YDes − Y)，YDes 當輸入；R² 低於門檻的不採用（門檻是提示值）"}
    if used:
        w = np.array([ev["omega_r_1ps"] for ev in used])
        out.update({"omega_r_median_1ps": float(np.median(w)), "omega_r_q25_1ps": float(np.percentile(w, 25)),
                    "omega_r_q75_1ps": float(np.percentile(w, 75)), "tau_median_s": float(1.0 / np.median(w))})
        if alt is not None:
            by: dict[str, Any] = {"split_m": ALT_SPLIT_M, "note": "依脈衝時的離地高度分組；樣本數常常很少，只能當線索；爬升或下降中的脈衝也算在內",
                                  "unassigned": sum(1 for e in used if e.get("alt_m") is None)}
            for name, grp in (("below", [e for e in used if e.get("alt_m") is not None and e["alt_m"] < ALT_SPLIT_M]),
                              ("above", [e for e in used if e.get("alt_m") is not None and e["alt_m"] >= ALT_SPLIT_M])):
                by[name] = {"n": len(grp), "omega_r_median_1ps": float(np.median([e["omega_r_1ps"] for e in grp])) if grp else None}
            out["by_altitude"] = by
    return out


def authority(u: np.ndarray, y: np.ndarray, f0: float | None, dt: float = DT) -> dict[str, Any]:
    """偏航角加速度權限 k（deg/s² 每單位輸出）。兩種估法都是閉迴路，合成測試偏低 5–30%。"""
    out: dict[str, Any] = {"bias_note": "閉迴路估計，合成測試偏低 5–30%；真值可能更高"}
    sos = signal.butter(2, 1.5, fs=1.0 / dt, output="sos")
    yf = signal.sosfiltfilt(sos, y)
    uf = signal.sosfiltfilt(sos, u)
    ya = np.gradient(yf, dt)
    a = np.vstack([uf - uf.mean(), np.ones_like(uf)]).T
    out["regression"] = {"k_dps2": float(np.linalg.lstsq(a, ya - ya.mean(), rcond=None)[0][0]), "corr": float(np.corrcoef(uf, ya)[0, 1])}
    if f0 is not None:
        h = _cross_at(u, y, f0, dt)
        out["cross_spectral"] = {"k_dps2": h["gain"] * 2 * math.pi * f0, **h, "phase_ok": bool(abs(h["phase_deg"] + 90.0) <= 35.0),
                                 "note": "k = |Y/YOut|·ω；相位應接近 −90°（積分器）"}
    ests = [e for e in (out["regression"]["k_dps2"], out.get("cross_spectral", {}).get("k_dps2")) if e is not None and e > 0]
    out["k_used_dps2"] = float(np.mean(ests)) if ests else None
    return out


def cascade_model(p_gain: float, k_outer: float, k_dps2: float) -> dict[str, float]:
    """串級模型：內環頻寬 ω_r = P·k_rad；外環增益 K。回傳 ω_n、f_n、ζ。"""
    wr = p_gain * math.radians(k_dps2)
    wn = math.sqrt(k_outer * wr)
    return {"omega_r_1ps": wr, "wn_rad_s": wn, "fn_hz": wn / (2 * math.pi), "zeta": 0.5 * math.sqrt(wr / k_outer),
            "inner_over_outer": wr / k_outer}


def sensitivity(p_gain: float, k_outer: float, k_dps2: float) -> dict[str, Any]:
    rows = []
    for ks in K_SCALES:
        for ps in P_SCALES:
            m = cascade_model(p_gain * ps, k_outer * ks, k_dps2)
            rows.append({"P_scale": ps, "K_scale": ks, "P": p_gain * ps, "K": k_outer * ks, "fn_hz": m["fn_hz"], "zeta": m["zeta"]})
    return {"rows": rows, "note": SENSITIVITY_NOTE}


def analyze_arrays(t: np.ndarray, desyaw: np.ndarray, yaw: np.ndarray, ydes: np.ndarray, yrate: np.ndarray, yout: np.ndarray,
                   *, p_gain: float | None = None, k_param: float | None = None, stick_active: np.ndarray | None = None,
                   dt: float = DT) -> dict[str, Any]:
    """已重取樣到等間隔的陣列上做完整診斷（純函式，測試用）。``desyaw``／``yaw`` 單位 deg（已 unwrap），其餘 deg/s 與無單位輸出。

    ``stick_active``（布林陣列）給了才做 ``quadrature`` 檢查。
    """
    e = desyaw - yaw
    res: dict[str, Any] = {
        "duration_s": t.size * dt,
        "error": {"mean_deg": float(e.mean()), "std_deg": float(e.std()), "ptp_deg": float(np.ptp(e)),
                  "p1_deg": float(np.percentile(e, 1)), "p99_deg": float(np.percentile(e, 99))},
        "heading_target": {"desyaw_std_deg": float((desyaw - np.polyval(np.polyfit(t - t[0], desyaw, 1), t - t[0])).std())},
    }
    ring = ringing(e, dt)
    res["ringing"] = ring
    g = outer_gain(e, ydes, dt)
    res["outer_loop"] = {"effective_gain": g, "param_K": k_param}
    f0 = ring["f_hz"] if ring["single_tone"] else None
    if stick_active is not None:
        k = int(STICK_GUARD_S / dt)
        free = ~(np.convolve(stick_active.astype(float), np.ones(2 * k + 1), mode="same") > 0)
        res["quadrature"] = quadrature_check(t, ydes, yrate, free, ring["f_hz"])
    res["authority"] = authority(yout, yrate, f0, dt)
    k_used = res["authority"]["k_used_dps2"]
    k_outer = g.get("gain") or k_param
    if p_gain and k_outer and k_used:
        m = cascade_model(p_gain, k_outer, k_used)
        z_obs = (ring.get("acf") or {}).get("zeta")
        fr = m["fn_hz"] / ring["f_hz"] if ring["f_hz"] else None
        zr = (m["zeta"] / z_obs) if z_obs else None
        res["cascade"] = {
            "inputs": {"P": p_gain, "K_effective": k_outer, "K_source": "實測 err→YDes" if g.get("gain") else "參數", "k_dps2": k_used},
            **m, "observed_fn_hz": ring["f_hz"], "observed_zeta_acf": z_obs, "fn_ratio_model_over_observed": fr,
            "zeta_ratio_model_over_observed": zr,
            "consistent": bool(f0 is not None and fr is not None and abs(fr - 1.0) <= 0.3 and zr is not None and 0.5 <= zr <= 2.0),
            "criterion": "頻率差 ≤ 30% 且阻尼差在 2 倍內（提示用）；「說得通」只代表這個簡單模型沒被推翻，不代表原因已證實",
            "sensitivity": sensitivity(p_gain, k_outer, k_used),
        }
    else:
        res["cascade"] = {"error": "缺 P、外環增益或 k，不做模型比對"}
    return res


def _param(params: dict[str, float], *names: str) -> float | None:
    for n in names:
        if n in params:
            return float(params[n])
    return None


def _hover_trim(log: DataFlashLog, a: float, b: float, tm: str = "QTUN") -> tuple[float, float, str | None]:
    """把區段頭尾的地面怠速／降落尾段修掉：只留 ``ThO`` ≥ 0.7×``ThH`` 的第一個到最後一個時刻，再退 4 s／2 s 避開起飛與降落暫態。
    ``tm``：升力油門表（``profile.thr_msg``：QuadPlane ``QTUN``、多旋翼 ``CTUN``）。"""
    if not log.has(tm, ("ThO", "ThH")):
        return a, b, f"沒有 {tm}：沒修掉起飛前的地面怠速與降落尾段"
    q = log.read(tm, ("ThO", "ThH"))
    m = (q["t"] >= a) & (q["t"] <= b)
    if m.sum() < 5:
        return a, b, f"區段內 {tm} 樣本太少：沒修頭尾"
    t, tho, thh = q["t"][m], q["ThO"][m], q["ThH"][m]
    ok = tho >= HOVER_THR_FRAC * np.where(thh > 0, thh, np.inf)
    if not ok.any():
        return a, b, f"區段內油門沒有達到 {HOVER_THR_FRAC}×ThH：沒修頭尾"
    idx = np.where(ok)[0]
    lo, hi = float(t[idx[0]]), float(t[idx[-1]])
    if lo > a + 1.0:  # 區段開頭有起飛前的怠速：再退一段避開起飛暫態
        lo += EDGE_MARGIN_S[0]
    if hi < b - 1.0:  # 區段尾巴有降落：同理
        hi -= EDGE_MARGIN_S[1]
    return lo, hi, None


def _airborne_spans(log: DataFlashLog, prof: Any, seg: dict[str, Any]) -> list[tuple[float, float]]:
    """``segments`` 的空中區間，再用 ``thr_msg`` 的油門修掉起飛暫態與落地尾段（與預設視窗的修剪同一個規則）。"""
    air: list[tuple[float, float]] = []
    for s in seg["segments"]:
        if s["kind"] == "flying":
            lo, hi, _note = _hover_trim(log, s["start_s"], s["end_s"], prof.thr_msg)
            if hi > lo:
                air.append((lo, hi))
    return flightwin.merge(air)


def _airborne_pulse_windows(air: list[tuple[float, float]], kept: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """多旋翼的桿脈衝只認**空中**：分析視窗 ∩ 空中區間（``_airborne_spans``）。
    解鎖／上鎖時的舵量發生在地面（空中區間之外）；落地翻覆（FC 沒認出落地）發生在油門歸零之後（修掉的尾段）。"""
    return flightwin.intersect(sorted(kept), air)


def _coverage_note(a: float, b: float, air: list[tuple[float, float]]) -> str | None:
    """指定區間 ``[a, b]`` 有多少不在空中區間內（多旋翼；起降暫態與地面時段會主導 yaw 誤差的統計）；全在空中回 None。"""
    inside = flightwin.total(flightwin.intersect([(a, b)], air))
    out = (b - a) - inside
    if out <= COVERAGE_WARN_S:
        return None
    where = "；空中區間 " + "、".join(f"{x:.1f}–{y:.1f} s" for x, y in air) if air else "；這份 log 沒有空中區間"
    return (f"指定區間有 {out:.1f} s（{100.0 * out / (b - a):.1f}%）不在空中區間內{where}：yaw 誤差、擺動頻譜與串級模型的統計含地面或起降暫態，"
            f"不要當成懸停結果（改指定到空中區間內）")


def _excluded_candidates(t_rc: np.ndarray, rc: np.ndarray, centre: float, windows: list[tuple[float, float]]) -> dict[str, Any]:
    """整份 log 裡偏離中位超過 ``PULSE_MIN_DEV_US`` 的桿量候選，不在 ``windows`` 內的那些（地面解鎖／上鎖舵量、落地尾段、分析視窗以外）。"""
    out = []
    dev = rc - centre
    for g in stick_groups(t_rc, rc, centre):
        t_on = float(t_rc[g[0]])
        if not any(a <= t_on <= b for a, b in windows):
            out.append({"t_on_s": t_on, "peak_dev_us": float(dev[g][np.argmax(np.abs(dev[g]))])})
    return {"n": len(out), "events": out[:EXCLUDED_LIST_MAX],
            "reason": "地面解鎖／上鎖的舵量、落地尾段，或分析視窗以外：不是飛行中的 yaw 指令，不納入內環頻寬"}


def analyze(log: DataFlashLog, *, modes: set[str] | None = None, t0: float | None = None, t1: float | None = None,
            seg: dict[str, Any] | None = None, sink: Any = None) -> dict[str, Any]:
    """``seg``：已經算好的 ``segments.segment(log)`` 結果（只讀；不給就自己算）。``sink``：選配的圖表資料收集器（``put(key, arrays, **meta)``；不改輸出）。"""
    prof = log.profile
    try:
        log.require("RATE", ("YDes", "Y", "YOut"))
        log.require("ANG", ("DesYaw", "Yaw"))
    except MissingData as e:
        return {"file": str(log.path), "error": str(e), "windows": [], "vehicle": prof.to_dict()}
    if not prof.supported:                                 # 資料齊全但機型不支援（固定翼、直升機、未知）：明示 N/A 與原因，不用錯誤的假設分析
        return {"file": str(log.path), "vehicle": prof.to_dict(), "error": f"不支援的機型（{prof.label}）：{prof.reason}", "unsupported": True, "windows": []}
    if prof.lift_layout not in ("", "fixed_lift"):         # 傾轉／尾座 QuadPlane：姿態控制器相同，但 yaw 由傾轉機構／舵面產生，串級模型的受控體（馬達差動扭矩的積分器）不成立——不分析
        return {"file": str(log.path), "vehicle": prof.to_dict(), "unsupported": True, "windows": [],
                "error": f"不支援的構型（{prof.lift_layout} 型 QuadPlane）：yaw 由傾轉機構／舵面產生，串級模型（偏航角加速度正比於馬達差動輸出）不成立，不分析"}
    cop = prof.kind != KIND_QUADPLANE                      # 多旋翼才有 window_source／preliminary／stick_pulses.excluded（QuadPlane 輸出形狀不變：Hero 黃金）
    fw = fwmod.identify(log)
    rate = log.read("RATE", ("YDes", "Y", "YOut"))
    ang = log.read("ANG", ("DesYaw", "Yaw"))
    params, _changes = log.params()
    pn = {k: prof.p("att", sfx) for k, sfx in (("p", "RAT_YAW_P"), ("k", "ANG_YAW_P"), ("i", "RAT_YAW_I"), ("ff", "RAT_YAW_FF"))}     # 這個機型的真實參數名
    p_gain = _param(params, pn["p"])
    k_param = _param(params, pn["k"])
    seg = seg if seg is not None else segment(log)
    explicit = t0 is not None or t1 is not None
    if explicit:
        span = log.time_span() or (0.0, 0.0)
        windows = [(t0 if t0 is not None else span[0], t1 if t1 is not None else span[1], "指定區間", winmod.WINDOW_SRC_MANUAL)]
    else:
        windows = rate_windows(seg, rate["t"], modes, prof)
    rc_ch = int(_param(params, "RCMAP_YAW") or 4)
    rc_dz = _param(params, f"RC{rc_ch}_DZ") or 30.0
    rcin = log.read("RCIN", (f"C{rc_ch}",)) if log.has("RCIN", (f"C{rc_ch}",)) else None
    pos = log.read("POS", ("RelHomeAlt",)) if log.has("POS", ("RelHomeAlt",)) else None
    yaw_u = np.degrees(np.unwrap(np.radians(ang["Yaw"])))
    err_u = np.degrees(np.unwrap(np.radians(wrap180(ang["DesYaw"] - ang["Yaw"]))))
    out_windows: list[dict[str, Any]] = []
    errors: list[np.ndarray] = []
    kept: list[tuple[float, float]] = []
    rc_centre: float | None = None
    air = _airborne_spans(log, prof, seg) if cop else []
    for a, b, label, src in windows:
        a2, b2, trim_note = (a, b, None) if explicit else _hover_trim(log, a, b, prof.thr_msg)
        w: dict[str, Any] = {"label": label, "t0": a2, "t1": b2, "duration_s": b2 - a2, "trim_note": trim_note, "window_before_trim": [a, b]}
        if cop:
            w["window_source"] = src
            note = _coverage_note(a2, b2, air) if explicit else tail_note(a2, b2, seg)       # 指定區間：不在空中的比例；預設視窗：落地偵測缺失的尾端警告
            if note:
                w["window_note"] = note
        if b2 - a2 < MIN_WINDOW_S:
            w["skipped"] = f"長度 {b2 - a2:.1f} s < {MIN_WINDOW_S:g} s（頻譜與自相關不可靠）"
            out_windows.append(w)
            continue
        g = np.arange(a2, b2, DT)
        yaw_g = np.interp(g, ang["t"], yaw_u)
        err_g = np.interp(g, ang["t"], err_u)
        stick_active = None
        if rcin is not None:
            c = np.interp(g, rcin["t"], rcin[f"C{rc_ch}"].astype(float))
            centre = float(np.median(c))
            stick_active = np.abs(c - centre) > rc_dz
            rc_centre = centre if rc_centre is None else rc_centre
            w["yaw_stick"] = {"channel": f"RCIN.C{rc_ch}", "median_us": centre, "deadzone_us": rc_dz, "active_frac": float(stick_active.mean())}
        r = analyze_arrays(g, yaw_g + err_g, yaw_g, np.interp(g, rate["t"], rate["YDes"]), np.interp(g, rate["t"], rate["Y"]),
                           np.interp(g, rate["t"], rate["YOut"]), p_gain=p_gain, k_param=k_param, stick_active=stick_active)
        w.update(r)
        if cop:
            w["cascade"]["preliminary"] = True
            if not w["cascade"].get("error") and not w["ringing"]["single_tone"]:       # 沒有擺動就沒有東西可比對：『模型與實測不一致』會誤導
                w["cascade"]["applicable"] = False
                w["cascade"]["not_applicable_reason"] = "沒有單一頻率的擺動可比對（模型預測的擺動沒有出現，或 k 的估計不可採信）"
        w["altitude"] = altitude_stats(pos["t"], pos["RelHomeAlt"], a2, b2) if pos is not None else None
        if pos is not None and w["altitude"] is None:
            w["altitude_note"] = "Log 有 POS，但這個區段內沒有有效（非 NaN）的 RelHomeAlt 樣本"
        if sink is not None:
            e_bp = metrics.bandpass(err_g, *RING_BAND_HZ, dt=DT)
            sink.put(("yaw", label), {"t": g, "err": err_g, "err_bp": e_bp}, label=label, t0=a2, t1=b2, unit="deg")
            ac = acf_unbiased(e_bp, dt=DT)
            sink.put(("yaw_acf", label), {"lag_s": np.arange(ac.size) * DT, "acf": ac}, label=label, dt=DT, unit="1")
        errors.append(err_g)
        kept.append((a2, b2))
        out_windows.append(w)
    pooled = pooled_ringing(errors)
    pulses = None
    if rcin is not None and rc_centre is not None and kept:
        rc_arr = rcin[f"C{rc_ch}"].astype(float)
        alt_arg = (pos["t"], pos["RelHomeAlt"]) if pos is not None else None
        if cop:
            pwin = _airborne_pulse_windows(air, kept)
            if pwin:
                pulses = stick_pulses(rate["t"], rate["YDes"], rate["Y"], rcin["t"], rc_arr, centre=rc_centre, windows=pwin, alt=alt_arg)
            else:
                pulses = {"n_events": 0, "events": [], "reason": "分析視窗內沒有空中區間（沒有起降事件，油門＋高度也判斷不出在空中）：桿脈衝只認空中，不納入"}
            pulses["airborne_only"] = True
            pulses["airborne_windows"] = [list(x) for x in pwin]
            pulses["excluded"] = _excluded_candidates(rcin["t"], rc_arr, rc_centre, pwin)
        else:
            pulses = stick_pulses(rate["t"], rate["YDes"], rate["Y"], rcin["t"], rc_arr, centre=rc_centre, windows=kept, alt=alt_arg)
    res: dict[str, Any] = {
        "file": str(log.path), "sha256": log.sha256, "firmware": fw.label(), "firmware_verified": fw.verified, "vehicle": prof.to_dict(),
        "params_used": {pn["p"]: p_gain, pn["k"]: k_param, pn["i"]: _param(params, pn["i"]), pn["ff"]: _param(params, pn["ff"])},
        "constants": {"dt_s": DT, "min_window_s": MIN_WINDOW_S, "ring_band_hz": list(RING_BAND_HZ), "min_cycles": MIN_CYCLES,
                      "min_cycles_pooled": MIN_CYCLES_POOLED, "min_band_frac": MIN_BAND_FRAC, "hover_thr_frac": HOVER_THR_FRAC,
                      "edge_margin_s": list(EDGE_MARGIN_S), "pulse_min_dev_us": PULSE_MIN_DEV_US, "pulse_min_r2": PULSE_MIN_R2,
                      "note": "MIN_*、HOVER_THR_FRAC、EDGE_MARGIN_S、PULSE_* 是報告提示值或找區段用的設定，沒有文獻依據"},
        "windows": out_windows, "pooled": pooled, "stick_pulses": pulses, "segment_limitations": [*seg["limitations"], *mode_filter_notes(modes, prof)],
    }
    if cop:
        res["preliminary"] = {"level": "prelim", "notes": list(COPTER_PRELIM_NOTES)}
    return res


def to_report(res: dict[str, Any]) -> str:
    lines = [f"# yaw 串級擺動診斷：{res['file']}", ""]
    if res.get("error"):
        return "\n".join(lines + [f"**無法分析**：{res['error']}"]) + "\n"

    def f(x: Any, nd: int = 2) -> str:
        return "—" if x is None else f"{x:.{nd}f}"

    veh = res.get("vehicle") or {}
    cop = veh.get("kind") == "copter"                      # 多旋翼才有機型行、視窗來源與『初步』說明（QuadPlane 的 Markdown 逐位元沿用現行：Hero 黃金）
    att = (veh.get("prefix") or {}).get("att") or "Q_A_"    # 這份結果的姿態控制器參數前綴（舊格式沒有 vehicle 鍵 → Q_A_）
    chip = [f"- 機型：{veh.get('label', '')} {veh.get('frame_text', '')}".rstrip()] if cop else []
    lines += [f"- sha256：`{res['sha256']}`", f"- 韌體：{res['firmware']}", *chip, f"- 使用的參數（取自 Log 的 PARM）：{res['params_used']}",
              "- 方法與已知偏差：見 `pid_advisor/yawloop.py` 檔頭；**簡化模型，不是驗證**"]
    if res.get("preliminary"):
        lines += [f"- **初步**：{x}" for x in res["preliminary"]["notes"]]
    lines.append("")
    if not res["windows"]:
        lines.append("沒有可分析的區段。")
    for w in res["windows"]:
        lines += [f"## {w['label']}  {w['t0']:.1f}–{w['t1']:.1f} s（{w['duration_s']:.1f} s）", ""]
        if cop and w.get("window_source"):
            lines.append(f"- 視窗來源：{w['window_source']}")
        if w.get("window_note"):
            lines.append(f"- **注意**：{w['window_note']}")
        if w.get("trim_note"):
            lines.append(f"- 頭尾修剪：{w['trim_note']}")
        if w.get("skipped"):
            lines += [f"- **略過**：{w['skipped']}", ""]
            continue
        e, rg = w["error"], w["ringing"]
        al = w.get("altitude")
        if al:
            lines.append(f"- 離地高度（{al['source']}）：中位 {al['median_m']:.2f} m、p90 {al['p90_m']:.2f} m、範圍 {al['min_m']:.2f}～{al['max_m']:.2f} m、"
                         f"≥ {ALT_SPLIT_M:g} m 的時間比例 {al['frac_above_split'] * 100:.0f}%"
                         + ("" if al["steady"] else f"；**區段內高度變化 {al['range_m']:.1f} m（> {ALT_STEADY_RANGE_M:g} m），不是定高懸停（爬升或下降）**"))
        elif w.get("altitude_note"):
            lines.append(f"- 離地高度：{w['altitude_note']}")
        else:
            lines.append("- 離地高度：Log 沒有 `POS.RelHomeAlt`，不知道這個區段的高度")
        lines.append(f"- yaw 誤差（DesYaw−Yaw）：平均 {e['mean_deg']:+.2f}°、標準差 {e['std_deg']:.2f}°、峰峰 {e['ptp_deg']:.1f}°、p1/p99 {e['p1_deg']:+.1f}/{e['p99_deg']:+.1f}°；"
                     f"目標機頭 DesYaw 去趨勢後標準差 {w['heading_target']['desyaw_std_deg']:.2f}°")
        if w.get("yaw_stick"):
            s = w["yaw_stick"]
            lines.append(f"- yaw 桿（{s['channel']}，中位 {s['median_us']:.0f} µs，死區 {s['deadzone_us']:g} µs）：離開中位的時間比例 {s['active_frac'] * 100:.1f}%")
        lines.append(f"- 擺動：主頻 {rg['f_hz']:.3f} Hz（週期 {rg['period_s']:.1f} s，頻率解析 {rg['freq_resolution_hz']:.3f} Hz）、主峰 ±30% 佔帶內功率 {rg['band_power_frac'] * 100:.0f}%"
                     f"（{'單一頻率' if rg['single_tone'] else '不是單一頻率'}）、區段內約 {rg['cycles_in_window']:.1f} 個週期、帶內誤差 RMS {rg['error_band_rms_deg']:.2f}°")
        ac = rg["acf"]
        if ac.get("zeta") is not None:
            lines.append(f"- 自相關阻尼：ρ(週期) = {ac['rho_at_period']:.2f}（負谷 {ac['valley']:+.2f}@{ac['valley_lag_s']:.1f} s，峰@{ac['period_from_acf_s']:.1f} s）⇒ ζ ≈ {ac['zeta']:.2f}"
                         f"（{'' if ac['reliable'] else '週期數不足，單區段不可採信，看下面合併估計；'}粗估）")
        else:
            lines.append(f"- 自相關阻尼：量不到（{ac.get('reason')}）")
        og = w["outer_loop"]["effective_gain"].get("gain")
        lines.append(f"- 外環有效增益（err→YDes，{OUTER_GAIN_BAND_HZ[0]}–{OUTER_GAIN_BAND_HZ[1]} Hz 中位）：{f(og)} 1/s（參數 {att}ANG_YAW_P = {f(w['outer_loop']['param_K'])}；"
                     f"低於參數值＝sqrt controller 的加速度限制）")
        q = w.get("quadrature")
        if q:
            if q.get("matches_quarter_period") is None:
                lines.append(f"- 桿在中位時 YDes→Y 的延遲 vs 擺動週期 1/4：{q.get('reason') or '量不到'}")
            else:
                lines.append(f"- 桿在中位時（排除桿活動前後 {STICK_GUARD_S:g} s，保留 {q['stick_free_frac'] * 100:.0f}% 樣本）YDes→Y 延遲 {f(q['lag_s'])} s（相關 {f(q['corr'])}），"
                             f"擺動週期 1/4 ＝ {q['quarter_period_s']:.2f} s ⇒ **{'接近：這個延遲是外環運動學造成的，不是內迴圈延遲' if q['matches_quarter_period'] else '差距大'}**")
        au = w["authority"]
        cs = au.get("cross_spectral")
        rgr = au["regression"]
        lines.append(f"- 偏航權限 k（deg/s² 每單位輸出；閉迴路估計，偏低 5–30%）：回歸 {rgr['k_dps2']:.0f}（相關 {rgr['corr']:+.2f}）"
                     + (f"；跨譜 {cs['k_dps2']:.0f}（YOut→Y 在 {cs['f_hz']:.2f} Hz：增益 {cs['gain']:.0f}、相位 {cs['phase_deg']:+.0f}°、相干 {cs['coherence']:.2f}）" if cs else ""))
        c = w["cascade"]
        if c.get("error"):
            lines.append(f"- 串級模型：{c['error']}")
        elif c.get("applicable") is False:
            lines.append(f"- 串級模型（P = {c['inputs']['P']:g}、K = {c['inputs']['K_effective']:.2f}（{c['inputs']['K_source']}）、k = {c['inputs']['k_dps2']:.0f}）："
                         f"預測 f_n = {c['fn_hz']:.2f} Hz、ζ = {c['zeta']:.2f}；**{c['not_applicable_reason']}**（模型比對不適用）")
        else:
            lines.append(f"- 串級模型（P = {c['inputs']['P']:g}、K = {c['inputs']['K_effective']:.2f}（{c['inputs']['K_source']}）、k = {c['inputs']['k_dps2']:.0f}）："
                         f"內環頻寬 ω_r = {c['omega_r_1ps']:.2f} 1/s、內環／外環 = {c['inner_over_outer']:.2f} ⇒ 預測 f_n = {c['fn_hz']:.2f} Hz、ζ = {c['zeta']:.2f}；"
                         f"實測 f = {c['observed_fn_hz']:.2f} Hz、ζ(自相關) = {f(c['observed_zeta_acf'])} ⇒ **{'模型說得通' if c['consistent'] else '模型與實測不一致'}**（{c['criterion']}）")
        lines.append("")
    pz = res.get("pooled") or {}
    lines += ["## 合併估計（所有區段）", ""]
    if pz.get("zeta") is not None:
        lines.append(f"- 自相關平均後：ρ(週期) = {pz['rho_at_period']:.2f}、週期 {pz['period_from_acf_s']:.1f} s ⇒ ζ ≈ {pz['zeta']:.2f}"
                     f"（{pz['n_windows']} 個區段、共 {pz['total_s']:.0f} s、約 {f(pz.get('cycles_total'), 0)} 個週期；{'可採信' if pz['reliable'] else '週期數不足，不可採信'}；粗估）")
    else:
        lines.append(f"- 合併自相關：量不到（{pz.get('reason')}）")
    sp = res.get("stick_pulses")
    lines += ["", "## 飛手 yaw 桿脈衝（天然階躍）：內環頻寬", ""]
    if not sp or not sp.get("n_events"):
        lines.append(f"- {(sp or {}).get('reason', '沒有桿量資料')}")
    else:
        lines.append(f"- {sp['n_events']} 次脈衝，R² ≥ {sp['min_r2']:g} 的 {sp['n_used']} 次；方法：{sp['method']}")
        if sp.get("omega_r_median_1ps") is not None:
            lines.append(f"- **內環（YDes→Y）一階頻寬 ω_r：中位 {sp['omega_r_median_1ps']:.2f} 1/s（四分位 {sp['omega_r_q25_1ps']:.2f}–{sp['omega_r_q75_1ps']:.2f}），時間常數約 {sp['tau_median_s']:.1f} s**")
        ba = sp.get("by_altitude")
        if ba:
            lo, hi = ba["below"], ba["above"]
            lines.append(f"- 依離地高度分組（分界 {ba['split_m']:g} m；{ba['note']}）：< {ba['split_m']:g} m 共 {lo['n']} 次、中位 {f(lo['omega_r_median_1ps'])} 1/s；"
                         f"≥ {ba['split_m']:g} m 共 {hi['n']} 次、中位 {f(hi['omega_r_median_1ps'])} 1/s"
                         + (f"；{ba['unassigned']} 次沒有高度資料" if ba.get("unassigned") else ""))
        lines += ["", "| 起點 s | 高度 m | 桿偏移 µs | ω_r (1/s) | τ (s) | R² | YDes 擺幅 deg/s |", "|---|---|---|---|---|---|---|"]
        for ev in sp["events"]:
            lines.append(f"| {ev['t_on_s']:.1f} | {f(ev.get('alt_m'))} | {ev['peak_dev_us']:+.0f} | {ev['omega_r_1ps']:.2f} | {ev['tau_s']:.1f} | {ev['r2']:.2f} | {ev['ydes_swing_dps']:.0f} |")
    if sp and sp.get("airborne_only"):
        ex = sp["excluded"]
        if sp["airborne_windows"]:
            lines.append(f"- 桿脈衝只認空中：空中視窗 {'、'.join(f'{a:.1f}–{b:.1f} s' for a, b in sp['airborne_windows'])}")
        if ex["n"]:
            lines.append(f"- 排除 {ex['n']} 次不在空中視窗內的桿量（{ex['reason']}）：" + "；".join(f"{e['t_on_s']:.1f} s（{e['peak_dev_us']:+.0f} µs）" for e in ex["events"])
                         + (f"…（另 {ex['n'] - len(ex['events'])} 次）" if ex["n"] > len(ex["events"]) else ""))
    # 敏感度表只放一份（用最長區段的輸入）
    best = max((w for w in res["windows"] if w.get("cascade") and not w["cascade"].get("error")), key=lambda w: w["duration_s"], default=None)
    if best:
        c = best["cascade"]
        lines += ["", f"## 串級模型敏感度（輸入取自最長區段「{best['label']}」：P = {c['inputs']['P']:g}、K = {c['inputs']['K_effective']:.2f}、k = {c['inputs']['k_dps2']:.0f}）", "",
                  f"{c['sensitivity']['note']}。", "", "| P 倍率 | K 倍率 | P | K | 預測 f_n (Hz) | 預測 ζ |", "|---|---|---|---|---|---|"]
        for r in c["sensitivity"]["rows"]:
            lines.append(f"| {r['P_scale']:g} | {r['K_scale']:.2f} | {r['P']:.3g} | {r['K']:.2f} | {r['fn_hz']:.2f} | {r['zeta']:.2f} |")
    if res.get("segment_limitations"):
        lines += ["", "## 限制", ""] + [f"- {x}" for x in res["segment_limitations"]]
    return "\n".join(lines) + "\n"
