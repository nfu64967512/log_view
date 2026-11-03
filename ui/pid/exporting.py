"""PID 分頁的『匯出』純函式(Stage 11;**不含 Qt**):預設目錄、目標目錄檢查、副檔名規則、預定寫出的檔案、產物寫檔、合併報告、
參數檔對 log 的差異 Markdown、變更提案草案。對話框、覆寫確認與訊息由 ``ui.pid.panel`` 負責(design_v2 §6.3),這裡只算與寫。

* **預設目錄**(D11):沿用命令列 ``pid_advisor.api.default_out_dir`` 的命名(``gui_<飛行標籤>_<檔名主幹>``,在 ``DEFAULT_OUT_ROOT`` 底下),
  但錨定在**專案根目錄** ``ROOT``(不是目前工作目錄);``default_dir`` / ``default_target`` 只算路徑,**不建立**任何東西。
* **目標檢查**:``check_target`` = ``api.check_output_dir``(輸出目錄不可以是任何輸入檔所在的目錄、不可以放著原始 DataFlash log、要真的寫得進去),
  在對話框**之後**再跑一次;違反丟 ``ValueError``(訊息原樣給使用者看)。
* **副檔名**:``ensure_suffix`` 一律補上該類匯出的副檔名(``x.param`` → ``x.param.md``),所以不論使用者在對話框打什麼,都不會產生 ``.param`` 檔。
* **產物**:``write_products`` 逐一交給 ``api.write_files``(``json.dumps(ensure_ascii=False, indent=1, default=str)``),與命令列 ``<stem>.json`` /
  ``<stem>.md`` 逐位元相同;``advice``(知識庫判讀,``core.pid_advice``)、``param_vs_log``、``compare_manual`` 是 GUI 才有的產物(``GUI_ONLY_STEMS``),
  合併報告的開頭會說。
* **合併報告**(D13):``merged_report`` = 固定開頭 + 各產物的 Markdown 依 ``PRODUCT_ORDER`` 串接;『報告』頁顯示的與『合併報告 .md』寫出的是同一段文字。
  ``advice`` 排在最前面:報告開頭就是『判讀』一節(``core.pid_advice.to_markdown``;判讀全文與出處只在這裡,判讀頁本身只有圖形化元素),
  其後各分析的章節與 CLI 的 ``<stem>.md`` 逐字相同。
* **變更提案草案**(D14):``proposal_draft`` 讀 ``pid_advisor/templates/change_proposal.md``,表頭列以**第一格**比對、整列替換;引擎 A 的建議數值只在
  ``gate.show_values``(QuadPlane 要先勾選『我了解這是未查證草案』)時才填,否則只寫『數值隱藏』的佔位列。**永遠不產生 ``.param`` 內容**:不呼叫
  ``report.param_file()``,也不搬 ``Finding.detail`` / ``Suggestion.reason``(它們可能帶數值)。
* ``fmt_param`` / ``fmt_pct`` 與 ``ui/tuning.py`` 的同名函式逐字相同(那個檔匯入 PyQt6,這裡不能匯入它;測試固定兩邊一致)。

``pid_advisor`` 只在函式裡匯入(匯入它要 1.65 s,因為 scipy;``tests/test_pid_integration.py`` 的白名單允許 ``ui/pid/**`` 在函式內匯入)。
"""
from __future__ import annotations

import math
import os
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from core.pid_summary import KIND_TEXT, clock_text, span_text

from .session import EVIDENCE_KINDS

__all__ = ["CARD_FILE", "EXPORT_KINDS", "GUI_ONLY_STEMS", "PRODUCT_ORDER", "PROPOSAL_FILE", "REPORT_FILE", "RISK_TEXT", "ROOT", "SUFFIX", "TEMPLATE",
           "TEMPLATE_EMPTY_S1", "TEMPLATE_LOG_BULLET", "TEMPLATE_ROWS", "check_target", "default_dir", "default_target", "ensure_suffix", "existing",
           "fmt_param", "fmt_pct", "merged_report", "missing_text", "ordered", "param_vs_log_md", "planned_files", "proposal_draft", "write_products",
           "write_text"]

ROOT = Path(__file__).resolve().parents[2]                         # 專案根目錄(預設匯出目錄錨定在這裡,不看目前工作目錄)
#: 產物的固定順序(報告的章節順序、``products()`` 的順序);不在這裡的產物名排在後面(依名稱排序)。``advice``(判讀)在最前面:報告開頭的『判讀』一節
PRODUCT_ORDER = ("advice", "inventory", "segments", "rate", "balance", "yaw", "params", "param_vs_log", "compare", "compare_manual")
#: 沒有命令列對應的產物(合併報告的開頭會說明):知識庫判讀、參數檔對 log 的差異、手動配對後的比較
GUI_ONLY_STEMS = ("advice", "param_vs_log", "compare_manual")
CARD_FILE, REPORT_FILE, PROPOSAL_FILE = "pid_card.png", "pid_report.md", "change_proposal_draft.md"
TEMPLATE = ROOT / "pid_advisor" / "templates" / "change_proposal.md"
#: 匯出種類:目前頁 PNG、摘要圖 PNG、各分析 JSON／Markdown(一個目錄)、合併報告 .md、變更提案草案 .md(沒有 .param)
EXPORT_KINDS = ("page_png", "card_png", "products", "report_md", "proposal_md")
SUFFIX = {"page_png": ".png", "card_png": ".png", "report_md": ".md", "proposal_md": ".md"}
#: 範本表頭以第一格比對、整列替換的欄位(``| 基準資料 |`` 那列原本就帶著說明文字,不是空格)
TEMPLATE_ROWS = ("機體", "韌體（完整版本＋hash）", "基準資料")
TEMPLATE_EMPTY_S1 = "| | | | | | | |"
TEMPLATE_LOG_BULLET = "- Log（檔名、時間區間、欄位、統計或圖）："
RISK_TEXT = "引擎 A 啟發式、未經證據驗證"

MINUS = "-"            # == ui/tuning.py 的 MINUS(U+2212 在多數中文字型缺字形)
_DIRS_WITH_VALUE = ("increase", "decrease", "set")                 # == core.tuning_model 的 DIR_UP / DIR_DOWN / DIR_SET(DIR_CHECK 沒有數值)
#: 『尚未包含』用的產物名稱(log 階段沿用摘要卡的 ``KIND_TEXT``)
_KIND_NAME = {**KIND_TEXT, "advice": "判讀", "params": "參數", "param_vs_log": "參數檔與 log", "compare": "比較", "compare_manual": "比較(手動配對)"}
_BAD_NAME_CHARS = '<>"|?*:/\\'


# ================================================================ 目錄、目標與副檔名

def default_dir(log_path: str, *, root: Path = ROOT) -> Path:
    """``root / api.default_out_dir('gui', log_path)`` → ``<root>/var/pid_advisor/derived/gui_<飛行標籤>_<檔名主幹>``。只算路徑,**不建立**。"""
    from pid_advisor import api
    return Path(root) / api.default_out_dir("gui", log_path)


def default_target(kind: str, log_path: str, *, root: Path = ROOT, page_name: str = "") -> Path:
    """某一類匯出的預設目標:``products`` → 預設目錄本身;``page_png`` → 目錄 / ``pid_<頁名>.png``;``card_png`` / ``report_md`` / ``proposal_md`` →
    目錄 / ``CARD_FILE`` / ``REPORT_FILE`` / ``PROPOSAL_FILE``。只算路徑,不建立。未知的種類丟 ``ValueError``。"""
    d = default_dir(log_path, root=root)
    if kind == "products":
        return d
    if kind == "page_png":
        name = "".join("_" if c in _BAD_NAME_CHARS else c for c in (page_name or "page"))
        return d / f"pid_{name}.png"
    files = {"card_png": CARD_FILE, "report_md": REPORT_FILE, "proposal_md": PROPOSAL_FILE}
    if kind not in files:
        raise ValueError(f"未知的匯出種類 {kind!r}(可用:{', '.join(EXPORT_KINDS)})")
    return d / files[kind]


def ensure_suffix(kind: str, path: str) -> str:
    """檔案類的匯出一律以該類的副檔名結尾(不分大小寫比對):``x`` → ``x.md``、``x.param`` → ``x.param.md``、``c.PNG`` 不變。
    ``products`` 是目錄,原樣回傳;未知的種類丟 ``ValueError``。"""
    if kind not in EXPORT_KINDS:
        raise ValueError(f"未知的匯出種類 {kind!r}(可用:{', '.join(EXPORT_KINDS)})")
    if kind == "products":
        return str(path)
    suf = SUFFIX[kind]
    s = str(path)
    return s if s.lower().endswith(suf) else s + suf


def check_target(inputs: Iterable[str], out_dir: str | Path) -> None:
    """``api.check_output_dir(list(inputs), out_dir, label="匯出目錄")``:輸出目錄不可以是輸入檔(log、參數檔、修改前基準)所在的目錄、
    不可以放著原始 DataFlash log、要真的寫得進去;違反的 ``ValueError`` 原樣丟出。只檢查,不建立目錄。
    單一路徑字串也接受(不會被當成字元的序列而讓比對靜默失效)。"""
    from pid_advisor import api
    ins = [inputs] if isinstance(inputs, (str, os.PathLike)) else list(inputs)
    api.check_output_dir(ins, out_dir, label="匯出目錄")


# ================================================================ 預定寫出的檔案與寫檔

def ordered(products: Mapping[str, tuple[dict, str]]) -> list[tuple[str, dict, str]]:
    """``[(stem, data, md)]``:先依 ``PRODUCT_ORDER``,其餘產物名排在後面(依名稱排序)。"""
    known = [s for s in PRODUCT_ORDER if s in products]
    rest = sorted(s for s in products if s not in PRODUCT_ORDER)
    return [(s, products[s][0], products[s][1]) for s in (*known, *rest)]


def planned_files(kind: str, target: str | Path, products: Mapping[str, tuple[dict, str]] | None = None) -> list[Path]:
    """這次匯出會寫的檔案(覆寫確認用):``products`` → 目錄底下每個產物的 ``<stem>.json`` 與 ``<stem>.md``(``ordered`` 的順序);其他種類 → ``[target]``。"""
    if kind == "products":
        d = Path(target)
        return [d / f"{stem}{ext}" for stem, _data, _md in ordered(products or {}) for ext in (".json", ".md")]
    return [Path(target)]


def existing(paths: Iterable[Path]) -> list[Path]:
    """已經存在的那些(覆寫前要列給使用者確認)。"""
    return [Path(p) for p in paths if Path(p).exists()]


def write_products(out_dir: str | Path, products: Mapping[str, tuple[dict, str]]) -> list[Path]:
    """每個產物交給 ``api.write_files``(目錄不存在就建;JSON 先序列化完才動磁碟)⇒ 與命令列寫出的 ``<stem>.json`` / ``<stem>.md`` 逐位元相同。
    回傳寫出的檔案(``ordered`` 的順序,每個產物 json 在前)。呼叫前要先 ``check_target``(這裡不檢查)。"""
    from pid_advisor import api
    paths: list[Path] = []
    for stem, data, md in ordered(products):
        paths += list(api.write_files(out_dir, stem, data, md))
    return paths


def write_text(path: str | Path, text: str) -> Path:
    """寫一個文字檔(UTF-8;上層目錄不存在就建)。合併報告與變更提案草案用;呼叫前要先 ``check_target``。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


# ================================================================ 合併報告

def missing_text(missing: Mapping[str, str]) -> str:
    """還沒有結果的分析:``追蹤(分析中)、Yaw(失敗:ValueError: …)``。順序:證據分析(rate / balance / yaw)在前,其餘依 ``PRODUCT_ORDER``、再依名稱;
    原因只取第一行(工作失敗的訊息後面帶著 traceback)。空的 → ``""``。"""
    keys = [k for k in EVIDENCE_KINDS if k in missing]
    keys += [k for k in PRODUCT_ORDER if k in missing and k not in keys]
    keys += sorted(k for k in missing if k not in keys)
    out = []
    for k in keys:
        why = str(missing[k] or "").strip().splitlines()
        name = _KIND_NAME.get(k, k)
        out.append(f"{name}({why[0].strip()})" if why else name)
    return "、".join(out)


def merged_report(products: Mapping[str, tuple[dict, str]], *, log_name: str, scope: str, notes: Sequence[str] = (),
                  missing: Mapping[str, str] | None = None) -> str:
    """『報告』頁與『合併報告 .md』的全文:固定開頭(log 名、範圍、說明、尚未包含的分析、附註)+ 各產物的 Markdown(``ordered`` 的順序,每節前空一行)。
    每一節就是該分析的 ``Product.md``(與命令列的 ``<stem>.md`` 相同);有 ``advice`` 時它排第一(『判讀』一節);不重寫、不重算任何數字。"""
    gui_only = "、".join(f"`{x}`" for x in GUI_ONLY_STEMS)
    head = (f"# PID 調參顧問報告\n\n- log:`{log_name}`\n- 範圍:{scope}\n"
            f"- 每一節是對應分析的 Markdown(與 CLI 的 <stem>.md 相同;{gui_only} 是 GUI 才有的產物)\n")
    if missing:
        head += f"- 尚未包含:{missing_text(missing)}\n"
    head += "".join(f"- {n}\n" for n in notes)
    parts = [head]
    for stem, _data, md in ordered(products):
        if not md.strip():
            md = f"# {stem}\n\n- (這個產物沒有 Markdown 內容)\n"
        parts.append("\n" + md + ("" if md.endswith("\n") else "\n"))
    return "".join(parts)


def param_vs_log_md(diff: Mapping[str, Any], *, file_name: str, log_name: str) -> str:
    """GUI 才有的產物 ``param_vs_log``:參數檔與 log 內參數(PARM 最後值)的差異。``diff`` = ``paramfile.diff(檔案, log)``(a = 檔案、b = log),
    這裡**只排版**:值是分析器已格式化的字串(``c["a"]`` / ``c["b"]``),相對變化的格式與 ``paramfile.to_report`` 相同(``+x.x %``,沒有就 ``—``)。"""
    lines = ["# 參數檔與 log 內參數的差異(GUI)", "", f"- 參數檔:`{file_name}`", f"- log:`{log_name}`(PARM 最後值)",
             "- 方向:檔案 → log(相對變化 = (log − 檔案)／|檔案|,分析器 paramfile.diff)"]
    if diff.get("vehicle_note"):
        lines.append(f"- ⚠ {diff['vehicle_note']}")
    lines += ["", "| 參數 | 檔案 | log | 相對變化 | 群組 |", "|---|---|---|---|---|"]
    for c in diff.get("changed") or ():
        rel = f"{c['rel'] * 100:+.1f} %" if c.get("rel") is not None else "—"
        lines.append(f"| `{c['name']}` | {c['a']} | {c['b']} | {rel} | {c.get('group') or ''} |")
    lines += ["", f"- 只在檔案:{len(diff.get('only_a') or ())} 個;只在 log:{len(diff.get('only_b') or ())} 個"]
    return "\n".join(lines) + "\n"


# ================================================================ 變更提案草案

def _num(v: Any) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def fmt_param(v: Any) -> str:
    """參數值顯示:整數不帶小數(LOG_BITMASK 180223),其餘最多 4 位有效數字。(== ``ui/tuning.py`` 的 ``fmt_param``)"""
    v = _num(v)
    if v is None:
        return "—"
    if float(v).is_integer() and abs(v) < 1e9:
        return str(int(v))
    if abs(v) >= 100:
        return f"{v:.1f}"
    return f"{v:.4g}"


def fmt_pct(v: Any) -> str:
    """建議變動百分比:``+20 %`` / ``-25 %``(ASCII 減號),沒有 → ``—``。(== ``ui/tuning.py`` 的 ``fmt_pct``)"""
    v = _num(v)
    if v is None:
        return "—"
    return f"{'+' if v > 0 else MINUS if v < 0 else ''}{abs(v):.0f} %"


def _cell(text: Any) -> str:
    """表格格子的文字:換行變空白、``|`` 跳脫(檔名或機型字串裡的 ``|`` 不能把 Markdown 表格切壞)。"""
    return str(text).replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _finding_span(f: Any, t_base: float) -> str | None:
    """發現的時間:有 ``window`` → ``m:ss–m:ss``;否則有 ``t_focus`` → ``m:ss``;都沒有 → None。"""
    w = getattr(f, "window", None)
    if w is not None:
        return span_text(w[0], w[1], t_base)
    t = getattr(f, "t_focus", None)
    return clock_text(t, t_base) if t is not None else None


def _empty_row(text: str) -> str:
    return f"| {text} | | | | | | |"


def proposal_draft(*, gate: Any, report: Any, vehicle_text: str, fw_label: str, fw_verified: bool, log_name: str, sha256: str, scope: str,
                   t_base: float, param_file: tuple[str, str] | None = None, template: str | None = None) -> str:
    """變更提案草案(``.md``,**不是** ``.param``)。``template``:範本全文(預設讀 ``TEMPLATE``)。

    * 表頭:``| 機體 |``、``| 韌體（完整版本＋hash） |``、``| 基準資料 |`` 三列以第一格比對、整列換成 ``| 欄位 | 值 |``(原本的說明文字整個拿掉)。
    * §1 變更內容(換掉範本的空白列 ``TEMPLATE_EMPTY_S1``):``gate.show_values`` 且有 ``report`` → 每個有建議值的參數一列(目前值、建議值、相對變化、
      主要風險 = ``RISK_TEXT(發現代碼 @ 時間)``);數值隱藏 → 一列佔位(閘門的標籤與原因);沒有 ``report`` → 一列『沒有引擎 A 的建議』。
    * §2 證據的 Log 項目(``TEMPLATE_LOG_BULLET``):補上 log 名與引擎 A 的發現代碼與時間(數值隱藏時只說已隱藏)。
    * 範本缺任何一列 → ``ValueError("變更提案範本格式變了:缺 …")``。不呼叫 ``report.param_file()``、不搬 ``Finding.detail`` / ``Suggestion.reason``。
    """
    text = TEMPLATE.read_text(encoding="utf-8") if template is None else template
    lines = text.splitlines()
    fw = (fw_label or "未知") + ("" if fw_verified else "(未查證)")
    base = f"`{_cell(log_name)}`(sha256 `{sha256[:12]}…`)、範圍 {_cell(scope)}" if sha256 else f"`{_cell(log_name)}`(sha256 未知)、範圍 {_cell(scope)}"
    if param_file is not None:
        pname, psha = param_file
        base += f"、`.param` `{_cell(pname)}`(sha256 `{psha[:12]}…`)" if psha else f"、`.param` `{_cell(pname)}`"
    values = {"機體": _cell(vehicle_text or "未知"), "韌體（完整版本＋hash）": _cell(fw), "基準資料": base}

    rows: list[str]
    if report is None:
        rows = [_empty_row("（沒有引擎 A 的建議）")]
        bullet = f" `{_cell(log_name)}`;引擎 A 沒有結果"
    elif not getattr(gate, "show_values", False):
        rows = [_empty_row(f"（數值隱藏：{_cell(getattr(gate, 'label', ''))}；{_cell(getattr(gate, 'reason', ''))}）")]
        bullet = f" `{_cell(log_name)}`;引擎 A 草案數值已隱藏(未勾選『我了解這是未查證草案』或此機型不提供)"
    else:
        owner = {id(s): f for f in report.findings for s in f.suggestions}
        rows = []
        used: list[Any] = []
        for s in report.suggestions():
            if s.direction not in _DIRS_WITH_VALUE or s.proposed is None:
                continue
            f = owner.get(id(s))
            if f is None:
                risk = RISK_TEXT
            else:
                span = _finding_span(f, t_base)
                risk = f"{RISK_TEXT}({f.code} @ {span})" if span else f"{RISK_TEXT}({f.code})"
                if not any(u is f for u in used):
                    used.append(f)
            rows.append(f"| `{_cell(s.param)}` | {fmt_param(s.current)} | {fmt_param(s.proposed)} | | {fmt_pct(s.change_pct)} | | {_cell(risk)} |")
        if not rows:
            rows = [_empty_row("（引擎 A 沒有數值建議）")]
            bullet = f" `{_cell(log_name)}`;引擎 A 沒有數值建議"
        else:
            found = []
            for f in used:
                span = _finding_span(f, t_base)
                found.append(f"{f.code}({span})" if span else f.code)
            bullet = f" `{_cell(log_name)}`;引擎 A 的發現:" + "、".join(found) + "(" + RISK_TEXT + ")"

    missing: list[str] = []
    for field_name, value in values.items():
        idx = next((i for i, ln in enumerate(lines) if ln.startswith(f"| {field_name} |")), None)
        if idx is None:
            missing.append(f"「| {field_name} |」列")
        else:
            lines[idx] = f"| {field_name} | {value} |"
    i_s1 = next((i for i, ln in enumerate(lines) if ln.rstrip() == TEMPLATE_EMPTY_S1), None)
    i_log = next((i for i, ln in enumerate(lines) if ln.rstrip() == TEMPLATE_LOG_BULLET), None)
    if i_s1 is None:
        missing.append("§1 的空白列「" + TEMPLATE_EMPTY_S1 + "」")
    if i_log is None:
        missing.append("§2 的「" + TEMPLATE_LOG_BULLET + "」")
    if missing or i_s1 is None or i_log is None:
        raise ValueError("變更提案範本格式變了:缺 " + "、".join(missing))
    lines[i_log] = TEMPLATE_LOG_BULLET + bullet                   # §2 在 §1 之後:先換這一列,再展開 §1 的列(索引才不會位移)
    lines[i_s1:i_s1 + 1] = rows
    return "\n".join(lines) + ("\n" if text.endswith(("\n", "\r")) else "")
