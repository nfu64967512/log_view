"""『比較』頁的資料模型(**不含 Qt、只用標準庫**):修改前基準的驗證與載入、手動配對(重新命名修改後視窗的**副本**)、比較結果的檢視模型。

比較本身一律交給分析器 ``pid_advisor.compare.compare``(原封不動);這裡只做三件事:

1. **基準**:``validate_rate`` 檢查一份 rate 結果的鍵與型別——``compare.compare`` 直接索引 ``w["label"]``、``b["conditions"]``、
   ``b["axes"][axis]["tracking"]``/``["lag"]``、``b["duration_s"]``,缺鍵會變成 ``KeyError`` 的 traceback;這裡先擋下並給一句可讀的繁中訊息
   (``CompareInputError``,GUI 直接顯示)。別的產物(yaw / balance / segments / compare / inventory / params 的 JSON)會被認出來並說明。
   ``Baseline`` 只存 JSON 往返過的純 dict(``roundtrip``,與命令列寫出的檔案同值),絕不存 ``PidSession`` / ``LogIndex``(D10、D12)。
2. **手動配對**(D12):視窗標籤不同時,在 GUI 端把修改後視窗的**副本**改名成選定的修改前標籤(``relabel``;``EXCLUDE`` = 這個修改後視窗不比),
   再呼叫不變的分析器;頁面把這些列標成『手動配對』(``manual_labels``)。原本的 dict 不會被改。
3. **檢視模型**(``compare_view``):每列 × 軸 × (RMSE、延遲、LIMIT) 一格。數字全部取自分析器的比較結果,**不重算任何指標**——
   RMSE 的相對差 ``rel`` 是分析器的值;延遲與 LIMIT 分析器沒有給相對差,這裡也不算(``rel=None``)。箭頭 ↑ / ↓ / → 是**中性符號**,
   沒有任何顏色語意(絕不從兩個裸數字畫綠色的『改善』);條件 chip 的狀態是 ``within`` / ``flagged`` / ``unchecked``(沒有 ``ok``、沒有 ✓)。

延遲的兩條誠實規則:

* 『※運動學』徽章沿用追蹤頁的規則(``ui/pid/pages/tracking.py``:``lag.reliable and lag.near_quarter_period``,D2)。分析器的比較結果沒有
  ``near_quarter_period``,所以從兩份 rate 結果裡**同標籤**的視窗讀(修改後那份用改名後的副本)。
* 兩份 rate 結果的延遲設定(``params.max_lag_s`` / ``min_target_rms_dps``)不同時,『延遲』與『可採信』的意義就不同(例:命令列的
  ``rate_lag3`` 用 ``max_lag_s=3``、GUI 用預設 0.5)⇒ 整欄延遲變灰、不並排,並寫出原因(``lag_settings_mismatch``)。
"""
from __future__ import annotations

import copy
import json
import math
import os
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePath
from typing import Any

__all__ = [
    "CompareInputError", "METRICS", "AXES", "AXIS_NAME", "EXCLUDE", "LAG_SETTINGS", "CAVEAT", "KINEMATIC", "FIELD_TEXT", "field_text",
    "CELL_METRICS", "CELL_METRIC_TEXT", "ORIGINS", "ORIGIN_TEXT", "COND_STATES",
    "validate_rate", "load_rate_json", "roundtrip", "labels_of", "Baseline", "make_baseline", "default_mapping", "relabel", "manual_labels",
    "needs_pairing", "lag_settings_mismatch", "classify_drop", "Cell", "CondChip", "RowView", "CompareView", "compare_view",
]


class CompareInputError(ValueError):
    """可讀的一句話(繁中),不含 traceback;GUI 直接顯示。"""


#: 分析器比較的追蹤指標(== ``pid_advisor.compare.METRICS``;測試釘住相等——這裡不能匯入 pid_advisor)
METRICS = ("rmse", "mae", "peak_abs_err", "bias", "rel_rmse", "corr")
#: 三個軸(== ``core.pid_types.AXES``;測試釘住相等)與顯示名稱(== 追蹤頁的 ``AXIS_NAME``)
AXES = ("roll", "pitch", "yaw")
AXIS_NAME = {"roll": "Roll", "pitch": "Pitch", "yaw": "Yaw"}
#: 配對表的值:這個修改後視窗不比(從比較用的副本移除)。含 NUL 字元,不可能是真的視窗標籤(``validate_rate`` 也拒絕它當標籤)
EXCLUDE = "\x00排除"
#: 改變『延遲』與『可採信』意義的 rate 設定(``rate.json`` 的 ``params``)
LAG_SETTINGS = ("max_lag_s", "min_target_rms_dps")
#: 分析器只在報告文字裡寫的提醒(``compare.to_report`` 的可比列;資料裡沒有);測試釘住它真的出現在報告裡
CAVEAT = "重量、風、輸出裕度沒檢查"
#: 延遲約等於期望主頻 1/4 週期的徽章(== 追蹤頁的 ``KINEMATIC``;測試釘住相等)
KINEMATIC = "※運動學"
#: 條件欄位 → 短名稱(chip 用)。油門鍵依機型是 ``qtun_*``(QuadPlane)或 ``ctun_*``(多旋翼),兩族都列;其他前綴由 ``field_text`` 依字尾處理
FIELD_TEXT: dict[str, str] = {
    "bat_volt_mean": "電壓",
    **{f"{fam}_thh_mean": "懸停油門" for fam in ("qtun", "ctun")},
    **{f"{fam}_tho_mean": "油門" for fam in ("qtun", "ctun")},
    **{f"{ax}_target_rms_dps": f"{AXIS_NAME[ax]} 指令量" for ax in AXES},
    **{f"{ax}_target_main_hz": f"{AXIS_NAME[ax]} 指令頻率" for ax in AXES},
    "alt_median_m": "高度",
    "alt_range_m": "高度範圍",
}
#: 檢視模型每軸的三格(分析器比較結果的鍵)與欄名
CELL_METRICS = ("rmse", "lag_s", "limit_frac")
CELL_METRIC_TEXT = {"rmse": "RMSE", "lag_s": "延遲", "limit_frac": "LIMIT"}
#: 基準的來源:目前的 log(〔設為「修改前」〕)、載入的 rate.json、另一份 .bin(在背景工作裡分析)
ORIGINS = ("current", "file", "bin")
ORIGIN_TEXT = {"current": "目前的 log", "file": "rate.json", "bin": "另一份 .bin"}
#: 條件 chip 的狀態(刻意沒有 'ok':門檻內不等於『正常』,也不畫綠色)
COND_STATES = ("within", "flagged", "unchecked")

_NOT_RATE = "不是 rate.json(修改前基準要用『追蹤』分析的 rate.json)"
_NO_RATES = "沒有提供兩份 rate 結果:無法確認兩邊的延遲設定相同"


def field_text(name: str) -> str:
    """條件欄位的短名稱;不認得的欄位回傳原名(不猜)。"""
    if name in FIELD_TEXT:
        return FIELD_TEXT[name]
    for suffix, text in (("_thh_mean", "懸停油門"), ("_tho_mean", "油門")):
        if name.endswith(suffix):
            return text
    return name


# ---------------------------------------------------------------- 小工具


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _num(v: Any) -> float | None:
    """有限的數字 → float;None、NaN、inf、布林、字串都當『沒有值』(顯示 —)。只是型別轉換,不是計算。"""
    return float(v) if _is_num(v) and math.isfinite(v) else None


def _kind_text(v: Any) -> str:
    """JSON 值的型別說明(錯誤訊息用)。"""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "布林值"
    if isinstance(v, (int, float)):
        return "數字"
    if isinstance(v, str):
        return "字串"
    if isinstance(v, list):
        return "清單"
    if isinstance(v, dict):
        return "物件"
    return type(v).__name__


def _get(d: Any, *keys: str) -> Any:
    """沿著鍵往下取;任一層不是 dict 或沒有這個鍵就回 None(檢視模型只讀,不讓奇怪的資料在 GUI 執行緒丟例外)。"""
    for k in keys:
        if not isinstance(d, Mapping):
            return None
        d = d.get(k)
    return d


def _g(v: Any) -> str:
    """設定值的顯示(取自 JSON,``:g``)。"""
    if v is None:
        return "沒有記錄"
    return f"{v:g}" if _is_num(v) else str(v)


# ---------------------------------------------------------------- 驗證與載入


def _sniff(obj: dict) -> str:
    """認出別的產物(訊息);是 rate 結果或認不出來回空字串。"""
    w = obj.get("windows")
    first = w[0] if isinstance(w, list) and w else None
    if "pooled" in obj:
        return f"這是 yaw.json(Yaw 擺動診斷的結果),{_NOT_RATE}"
    if "segments" in obj and "windows" not in obj:
        return f"這是 segments.json(事件切段的結果),{_NOT_RATE}"
    if "motor_channels" in obj or (isinstance(first, dict) and "motors" in first):
        return f"這是 balance.json(馬達平衡的結果),{_NOT_RATE}"
    if "rows" in obj and "unmatched_before" in obj:
        return f"這是 compare.json(修改前後比較的結果),{_NOT_RATE}"
    if "files" in obj:
        return f"這是 inventory.json(盤點的結果),{_NOT_RATE}"
    if "grouped" in obj:
        return f"這是 params.json(參數檔分析的結果),{_NOT_RATE}"
    return ""


def _check_window(i: int, w: Any, seen: set[str]) -> str:
    """第 ``i`` 個視窗的問題(訊息);沒問題回空字串。只檢查 ``compare.compare`` 會直接索引或拿來比較的鍵。"""
    where = f"第 {i + 1} 個視窗"
    if not isinstance(w, dict):
        return f"{where}不是物件(是{_kind_text(w)})"
    label = w.get("label")
    if not isinstance(label, str) or not label.strip():
        return f"{where}缺 label(視窗標籤)" if "label" not in w else f"{where}的 label 不是非空字串"
    if label == EXCLUDE:
        return f"{where}的標籤是內部保留字,不能當視窗標籤"
    if label in seen:
        return f"視窗標籤重複:{label}"
    where = f"第 {i + 1} 個視窗({label})"
    if "duration_s" not in w:
        return f"{where}缺 duration_s"
    if not _is_num(w["duration_s"]):
        return f"{where}的 duration_s 不是數字(是{_kind_text(w['duration_s'])})"
    for key in ("conditions", "axes"):
        if key not in w:
            return f"{where}缺 {key}"
        if not isinstance(w[key], dict):
            return f"{where}的 {key} 不是物件(是{_kind_text(w[key])})"
    for ax in AXES:
        a = w["axes"].get(ax)
        if a is None:
            return f"{where}缺 axes.{ax}"
        if not isinstance(a, dict):
            return f"{where}的 axes.{ax} 不是物件(是{_kind_text(a)})"
        for key in ("tracking", "lag"):
            if key not in a:
                return f"{where}缺 axes.{ax}.{key}"
            if not isinstance(a[key], dict):
                return f"{where}的 axes.{ax}.{key} 不是物件(是{_kind_text(a[key])})"
        for m in METRICS:
            v = a["tracking"].get(m)
            if v is not None and not _is_num(v):
                return f"{where}的 axes.{ax}.tracking.{m} 不是數字(是{_kind_text(v)})"
        v = a["lag"].get("lag_s")
        if v is not None and not _is_num(v):
            return f"{where}的 axes.{ax}.lag.lag_s 不是數字(是{_kind_text(v)})"
        pid = a.get("pid")
        if pid is not None:
            if not isinstance(pid, dict):
                return f"{where}的 axes.{ax}.pid 不是物件(是{_kind_text(pid)})"
            v = pid.get("limit_frac")
            if v is not None and not _is_num(v):
                return f"{where}的 axes.{ax}.pid.limit_frac 不是數字(是{_kind_text(v)})"
    return ""


def validate_rate(obj: Any, *, source: str = "") -> dict:
    """``obj`` 是可以拿來比較的 rate 結果就原樣回傳(**同一個物件**,不複製、不修改);否則擲 ``CompareInputError``,
    訊息以 ``source``(檔名;沒給就是『rate 結果』)開頭。先認別的產物,再查共通的鍵,最後逐視窗查型別。"""
    who = source or "rate 結果"

    def bad(msg: str) -> CompareInputError:
        return CompareInputError(f"{who}:{msg}")

    if not isinstance(obj, dict):
        raise bad(f"最外層必須是物件(JSON 的 {{…}}),這份是{_kind_text(obj)}")
    sniff = _sniff(obj)
    if sniff:
        raise bad(sniff)
    windows = obj.get("windows")
    if not isinstance(windows, list):
        raise bad("沒有 windows 清單(舊格式或不是 rate.json)")
    if not windows:
        err = obj.get("error")
        if err:
            raise bad(f"這份 rate 結果是分析失敗/不適用:{err}")
        lims = obj.get("segment_limitations")
        first = lims[0] if isinstance(lims, list) and lims and isinstance(lims[0], str) else ""
        raise bad("沒有任何分析視窗" + (f"({first})" if first else ""))
    seen: set[str] = set()
    for i, w in enumerate(windows):
        msg = _check_window(i, w, seen)
        if msg:
            raise bad(msg)
        seen.add(w["label"])
    return obj


def load_rate_json(path: str | os.PathLike[str]) -> dict:
    """讀一份 rate.json(UTF-8;容許 BOM)並驗證。讀不到、不是 UTF-8、JSON 壞掉、不是 rate 結果都擲 ``CompareInputError``(訊息以檔名開頭)。"""
    p = Path(path)
    name = p.name or str(path)
    try:
        text = p.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise CompareInputError(f"{name}:不是 UTF-8 文字檔(rate.json 是 UTF-8 的 JSON)") from None
    except FileNotFoundError:
        raise CompareInputError(f"{name}:讀不到檔案:找不到這個檔案") from None
    except OSError as e:
        raise CompareInputError(f"{name}:讀不到檔案:{e.strerror or type(e).__name__}") from None
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as e:
        raise CompareInputError(f"{name}:JSON 格式錯誤(第 {e.lineno} 行)") from None
    except RecursionError:
        raise CompareInputError(f"{name}:JSON 巢狀太深,不是 rate.json") from None
    return validate_rate(obj, source=name)


def roundtrip(d: Mapping[str, Any]) -> dict:
    """JSON 往返的純 dict 副本:序列化方式與命令列寫檔相同(``api.write_files``:``ensure_ascii=False, indent=1, default=str``),所以值與 CLI 的檔案相同。"""
    return json.loads(json.dumps(d, ensure_ascii=False, indent=1, default=str))


def labels_of(rate: Mapping[str, Any]) -> tuple[str, ...]:
    """視窗標籤(依視窗順序);不是 rate 結果的形狀就回空 tuple。"""
    windows = rate.get("windows") if isinstance(rate, Mapping) else None
    if not isinstance(windows, list):
        return ()
    return tuple(w["label"] for w in windows if isinstance(w, Mapping) and isinstance(w.get("label"), str))


# ---------------------------------------------------------------- 基準


@dataclass(frozen=True)
class Baseline:
    """修改前基準:驗證過、JSON 往返過的純 dict(絕不是 session / index;換 log 後仍在,D12a)。"""
    rate: dict = field(repr=False)
    origin: str                     # 'current' | 'file' | 'bin'
    name: str                       # 顯示名稱(log 檔名 / json 檔名)
    path: str = ""                  # 來源檔(``current`` 是 log 的路徑);匯出時當成輸入,目錄檢查要避開它
    labels: tuple[str, ...] = ()


def make_baseline(rate: Mapping[str, Any], origin: str, name: str, path: str = "") -> Baseline:
    """``rate`` → ``Baseline``:先做 JSON 往返(之後跟原本的物件完全無關),再驗證往返後的副本(訊息以 ``name`` 開頭)。``origin`` 不在 ``ORIGINS`` → ``ValueError``。"""
    if origin not in ORIGINS:
        raise ValueError(f"基準來源必須是 {ORIGINS} 之一,不是 {origin!r}")
    rt = roundtrip(rate)
    validate_rate(rt, source=name or ORIGIN_TEXT[origin])
    return Baseline(rate=rt, origin=origin, name=str(name), path=str(path or ""), labels=labels_of(rt))


# ---------------------------------------------------------------- 配對


def default_mapping(after_labels: Sequence[str], before_labels: Collection[str]) -> dict[str, str]:
    """配對編輯器的預設:修改前也有同名視窗就配同名,否則 ``EXCLUDE``。"""
    before = set(before_labels)
    return {lab: (lab if lab in before else EXCLUDE) for lab in after_labels}


def relabel(after: Mapping[str, Any], mapping: Mapping[str, str] | None, before_labels: Collection[str]) -> tuple[dict, tuple[str, ...]]:
    """手動配對:回傳 ``(副本, 被排除的修改後標籤)``。``after`` 本身不會被改。

    ``mapping``:修改後標籤 → 修改前標籤或 ``EXCLUDE``;鍵必須是 ``after`` 的視窗標籤、值必須在 ``before_labels`` 裡(或是 ``EXCLUDE``),否則
    ``CompareInputError``。配到 ``EXCLUDE`` 的視窗從副本**移除**(依修改後視窗的順序列在第二個值);配到 ``L`` 的視窗標籤改成 ``L``;
    不在配對表的視窗保留原標籤。改名後的標籤必須不重複。``mapping`` 是 None 或空 → ``(深拷貝, ())``。"""
    out = copy.deepcopy(dict(after))
    if not mapping:
        return out, ()
    labels = set(labels_of(after))
    allowed = set(before_labels)
    for k, v in mapping.items():
        if k not in labels:
            raise CompareInputError(f"配對表有修改後沒有的視窗:{k}")
        if v != EXCLUDE and v not in allowed:
            raise CompareInputError(f"配對表把『{k}』配到修改前沒有的視窗:{v}")
    kept: list[Any] = []
    excluded: list[str] = []
    seen: set[str] = set()
    for w in out.get("windows") or []:
        lab = w.get("label") if isinstance(w, dict) else None
        if not isinstance(lab, str):                                   # 只有沒驗證過的輸入才會這樣:原樣留著,不在這裡猜
            kept.append(w)
            continue
        target = mapping.get(lab, lab)
        if target == EXCLUDE:
            excluded.append(lab)
            continue
        if target in seen:
            raise CompareInputError(f"兩個修改後視窗配到同一個修改前視窗:{target}")
        seen.add(target)
        w["label"] = target
        kept.append(w)
    out["windows"] = kept
    return out, tuple(excluded)


def manual_labels(mapping: Mapping[str, str] | None) -> tuple[str, ...]:
    """被『不同名』的修改後視窗配到的修改前標籤(排序):比較結果裡這些列是手動配對的。"""
    return tuple(sorted({v for k, v in (mapping or {}).items() if v != EXCLUDE and v != k}))


def needs_pairing(c: Mapping[str, Any]) -> bool:
    """沒有被拒絕,而且修改前、修改後都有配不上的視窗 ⇒ 該打開配對編輯器(標籤不同的兩份,不是空頁)。"""
    return not c.get("refused") and bool(c.get("unmatched_before")) and bool(c.get("unmatched_after"))


def lag_settings_mismatch(before: Mapping[str, Any], after: Mapping[str, Any]) -> str:
    """兩份 rate 結果的延遲設定(``LAG_SETTINGS``,讀 JSON 的 ``params``)相同回空字串;否則回傳可讀的原因。"""
    pb, pa = _get(before, "params"), _get(after, "params")
    if not isinstance(pb, Mapping) or not isinstance(pa, Mapping):
        return "其中一份沒有記錄延遲設定(舊格式)"
    diffs = [f"修改前 {k} {_g(pb.get(k))}、修改後 {_g(pa.get(k))}" for k in LAG_SETTINGS if pb.get(k) != pa.get(k)]
    return f"延遲設定不同({';'.join(diffs)})" if diffs else ""


def classify_drop(path: str) -> str:
    """拖放進來的檔案:``.param`` / ``.parm`` → ``'param'``;``.json`` → ``'json'``;其他 → ``''``(大小寫不拘)。"""
    suffix = PurePath(str(path)).suffix.lower()
    if suffix in (".param", ".parm"):
        return "param"
    if suffix == ".json":
        return "json"
    return ""


# ---------------------------------------------------------------- 檢視模型


@dataclass(frozen=True)
class Cell:
    """一格(軸 × 指標)。``text`` / ``arrow`` 是畫出來的字;``arrow`` 是中性符號(↑ 變大、↓ 變小、→ 相同、'' 有一邊沒有值),沒有好壞的意思。
    ``rel`` 只有 RMSE 有(分析器的值);``greyed`` = 這格不並排(延遲設定不同)。"""
    axis: str
    metric: str
    before: float | None
    after: float | None
    rel: float | None
    text: str
    arrow: str
    badge: str = ""
    greyed: bool = False


@dataclass(frozen=True)
class CondChip:
    """一個條件欄位。``state``:``within``(在提示門檻內)/ ``flagged``(超過門檻,▲)/ ``unchecked``(任一邊沒有資料,—);沒有 'ok'。"""
    field: str
    state: str
    text: str
    rel: float | None


@dataclass(frozen=True)
class RowView:
    """一個配對的視窗。``manual`` = 手動配對;``flagged_text`` 非空 = 條件可能不可比。"""
    label: str
    manual: bool
    comparable: bool
    cells: tuple[Cell, ...]
    conditions: tuple[CondChip, ...]
    flagged_text: str

    def cell(self, axis: str, metric: str) -> Cell | None:
        return next((c for c in self.cells if c.axis == axis and c.metric == metric), None)


@dataclass(frozen=True)
class CompareView:
    """整頁。``caveat`` 永遠顯示;``lag_note`` 非空 = 延遲整欄變灰的原因;``needs_pairing`` = 該打開配對編輯器。"""
    refused: bool
    error: str
    rows: tuple[RowView, ...]
    unmatched_before: tuple[str, ...]
    unmatched_after: tuple[str, ...]
    excluded: tuple[str, ...]
    notes: tuple[str, ...]
    caveat: str
    lag_note: str
    n_flagged: int
    needs_pairing: bool
    vehicle_text: str


def _arrow(b: float | None, a: float | None) -> str:
    if b is None or a is None:
        return ""
    return "↑" if a > b else "↓" if a < b else "→"


def _kinematic(rate: Any, label: str, axis: str) -> bool:
    """``rate`` 裡標籤為 ``label`` 的視窗、``axis`` 軸的延遲是否『可採信且約 1/4 週期』(追蹤頁的規則,D2)。"""
    for w in _get(rate, "windows") or ():
        if isinstance(w, Mapping) and w.get("label") == label:
            lag = _get(w, "axes", axis, "lag")
            return isinstance(lag, Mapping) and bool(lag.get("reliable") and lag.get("near_quarter_period"))
    return False


def _cells(label: str, axes: Any, before_rate: Any, after_rate: Any, lag_reason: str) -> list[Cell]:
    out: list[Cell] = []
    for axis in AXES:
        d = _get(axes, axis, "rmse")
        b, a = _num(_get(d, "before")), _num(_get(d, "after"))
        text = "—" if b is None or a is None else f"{b:.2f} → {a:.2f}"
        out.append(Cell(axis, "rmse", b, a, _num(_get(d, "rel")), text, _arrow(b, a)))
        d = _get(axes, axis, "lag_s")                                  # 分析器只放『可採信』的延遲(其餘是 None)
        b, a = _num(_get(d, "before")), _num(_get(d, "after"))
        if lag_reason:
            out.append(Cell(axis, "lag_s", b, a, None, "—", "", "", True))
        else:
            text = "—" if b is None or a is None else f"{b * 1000:.0f} → {a * 1000:.0f} ms"
            kin = _kinematic(before_rate, label, axis) or _kinematic(after_rate, label, axis)
            out.append(Cell(axis, "lag_s", b, a, None, text, _arrow(b, a), KINEMATIC if kin else ""))
        d = _get(axes, axis, "limit_frac")
        b, a = _num(_get(d, "before")), _num(_get(d, "after"))
        text = "—" if b is None or a is None else f"{b * 100:.1f} → {a * 100:.1f}%"
        out.append(Cell(axis, "limit_frac", b, a, None, text, _arrow(b, a)))
    return out


def _chips(row: Mapping[str, Any]) -> list[CondChip]:
    flagged = set(row.get("flagged") or ())
    unchecked = set(row.get("unchecked") or ())
    out: list[CondChip] = []
    for cond in row.get("conditions") or ():
        if not isinstance(cond, Mapping):
            continue
        name = str(cond.get("field"))
        rel = _num(cond.get("rel"))
        ft = field_text(name)
        if name in flagged:
            out.append(CondChip(name, "flagged", f"▲ {ft} {rel * 100:+.0f}%" if rel is not None else f"▲ {ft}", rel))
        elif name in unchecked:
            out.append(CondChip(name, "unchecked", f"— {ft} 未檢查", rel))
        else:
            out.append(CondChip(name, "within", f"{ft} {rel * 100:+.0f}%" if rel is not None else ft, rel))
    return out


def compare_view(c: Mapping[str, Any], before_rate: Mapping[str, Any] | None = None, after_rate: Mapping[str, Any] | None = None, *,
                 mapping: Mapping[str, str] | None = None, excluded: Sequence[str] = ()) -> CompareView:
    """分析器的比較結果 ``c``(``compare.compare(before_rate, after_rate)``)→ 檢視模型。``after_rate`` 是**實際拿去比較的**那份(手動配對時是改名後的副本);
    ``mapping`` / ``excluded`` 是 ``relabel`` 用的配對表與它回傳的排除清單。只重排與格式化,不算任何指標。"""
    veh = _get(c, "vehicle", "before")
    vehicle_text = " ".join(str(x) for x in (_get(veh, "label"), _get(veh, "frame_text")) if x)
    if c.get("refused"):
        return CompareView(refused=True, error=str(c.get("error") or ""), rows=(), unmatched_before=(), unmatched_after=(), excluded=tuple(excluded),
                           notes=(), caveat=str(c.get("note") or ""), lag_note="", n_flagged=0, needs_pairing=False, vehicle_text=vehicle_text)
    if isinstance(before_rate, Mapping) and isinstance(after_rate, Mapping):
        lag_reason = lag_settings_mismatch(before_rate, after_rate)
    else:
        lag_reason = _NO_RATES
    manual = set(manual_labels(mapping))
    rows: list[RowView] = []
    n_flagged = 0
    for r in c.get("rows") or ():
        if not isinstance(r, Mapping):
            continue
        label = str(r.get("label"))
        flagged = [str(f) for f in r.get("flagged") or ()]
        n_flagged += bool(flagged)
        comparable = bool(r.get("comparable", not flagged))
        flagged_text = "" if comparable else "▲ 條件可能不可比:" + "、".join(field_text(f) for f in flagged)
        rows.append(RowView(label, label in manual, comparable, tuple(_cells(label, r.get("axes"), before_rate, after_rate, lag_reason)),
                            tuple(_chips(r)), flagged_text))
    notes = tuple(str(n) for n in (c.get("frame_note"), c.get("firmware_note")) if n)
    caveat = " ".join(x for x in (str(c.get("note") or ""), "提示欄位以外的" + CAVEAT) if x)
    return CompareView(refused=False, error="", rows=tuple(rows), unmatched_before=tuple(str(x) for x in c.get("unmatched_before") or ()),
                       unmatched_after=tuple(str(x) for x in c.get("unmatched_after") or ()), excluded=tuple(excluded), notes=notes, caveat=caveat,
                       lag_note=lag_reason, n_flagged=n_flagged, needs_pairing=needs_pairing(c), vehicle_text=vehicle_text)
