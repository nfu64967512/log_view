"""舊資料夾刪除前稽核(唯讀)——計畫第 10 節的機器可查項目。

舊資料夾(預設 ``C:\\Users\\joy46\\Documents\\Projects\\vio_ate_studio``)只會被**讀取**:只用 ``os.scandir`` 列目錄、``open(path, 'rb')`` 讀位元組算 sha256;
不寫入、不改時間戳、不匯入裡面的程式、不執行裡面的任何東西、不呼叫 git(只檢查 ``.git`` 目錄存在與否)。報告寫在 ``--out``(預設
``var/pid_advisor/audit/``,git 忽略)——絕不寫進舊資料夾。agent 不刪除舊資料夾;刪除由使用者做(計畫第 10 節第 11、12 項)。

檢查項目
 1. 無獨有檔案:舊資料夾有、專案沒有的**非快取**檔案必須是 0(快取 = ``.mypy_cache/.pytest_cache/.ruff_cache/__pycache__`` 與 ``*.pyc``;
    只在專案才有的檔案不是問題,列出供參考)。
 2. 基準時的位元相同:``pid_advisor/**``、``tests/test_pid_*``、``tests/pid_*``、``var/**``、``docs/**`` 兩邊 sha256 相同;已知的例外只有
    ``docs/HANDOFF_pid_advisor_zh.md`` 與 ``pid_advisor/PORTING.md``(專案副本帶「搬遷註記」)。這項只在專案尚未被整合改動時有意義。
 3. 舊資料夾是否為 git 倉庫(只看 ``.git`` 在不在;在的話提醒使用者自己檢查未提交變更 / stash,本工具不執行 git)。
 4. Hero 原始 log 與其 .param:專案內的路徑、大小、sha256 與 ``tests/real_logs.py`` 釘選相符;舊資料夾和 ``--extra-copy`` 指定位置的複本是否存在且 sha256 相同。
 5. 8 個 Copter log:大小與 sha256 與釘選相符(它們只在專案的 git 忽略 ``output/``,舊資料夾沒有)。
 6. 專案內對舊路徑的引用:``Projects\\vio_ate_studio`` 出現在哪些行、該行有沒有「搬遷註記」標記(資訊用;Stage 14 前要處理完)。
結束碼 0 = 沒有阻擋項(第 1、2、4、5 項無問題);報告列出每一項的數字。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

DEFAULT_OLD = Path(r"C:\Users\joy46\Documents\Projects\vio_ate_studio")
CACHE_DIRS = {".mypy_cache", ".pytest_cache", ".ruff_cache", "__pycache__"}
#: 兩邊都不比較的內容:專案的 .git(舊資料夾沒有)與專案的衍生/備份目錄
PROJECT_ONLY_DIRS = frozenset({".git"})
EXPECTED_DIFFERENT = {"docs/HANDOFF_pid_advisor_zh.md", "pid_advisor/PORTING.md"}
IDENTITY_PREFIXES = ("pid_advisor/", "var/", "docs/")
IDENTITY_TEST_PREFIXES = ("tests/test_pid_", "tests/pid_")
OLD_PATH_NEEDLES = ("Projects\\vio_ate_studio", "Projects/vio_ate_studio")
TEXT_SUFFIXES = {".md", ".py", ".json", ".txt", ".yaml", ".yml", ".ps1", ".toml", ".cfg", ".ini", ".param", ".sh"}
SKIP_SCAN_PREFIXES = ("var/", "output/", "tests/golden/")   # 衍生輸出與母帶(母帶 params.json 的舊路徑是已知、被忽略的鍵)
SKIP_SCAN_FILES = {"tests/tools/old_folder_audit.py", "tests/test_pid_docs_hygiene.py"}   # 本身就必須寫出舊路徑的檔案


def is_cache(rel_parts: tuple[str, ...], name: str) -> bool:
    return any(p in CACHE_DIRS for p in rel_parts) or name.endswith(".pyc")


def walk(root: Path, *, skip_dirs: frozenset[str] = frozenset()) -> dict[str, int]:
    """相對路徑(正斜線) -> 大小;只讀(scandir)。快取與 skip_dirs 底下的不列入,另外計數。"""
    files: dict[str, int] = {}
    stack = [root]
    while stack:
        d = stack.pop()
        with os.scandir(d) as it:
            for e in it:
                rel = Path(e.path).relative_to(root).as_posix()
                if e.is_dir(follow_symlinks=False):
                    if e.name in CACHE_DIRS or e.name in skip_dirs:
                        continue
                    stack.append(Path(e.path))
                elif e.is_file(follow_symlinks=False):
                    if e.name.endswith(".pyc"):
                        continue
                    files[rel] = e.stat().st_size
    return files


def sha256_ro(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:        # 只讀
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def in_identity_scope(rel: str) -> bool:
    return rel.startswith(IDENTITY_PREFIXES) or rel.startswith(IDENTITY_TEST_PREFIXES)


def audit(old: Path, project: Path, extra_copies: list[Path], *, full_sha: bool = True) -> dict:
    t0 = time.perf_counter()
    rep: dict = {"old": str(old), "project": str(project), "when": time.strftime("%Y-%m-%d %H:%M:%S"), "blocking": [], "info": []}
    if not old.is_dir():
        rep["blocking"].append(f"舊資料夾不存在:{old}(已刪除?之後的檢查只能用備份)")
        rep["ok"] = False
        return rep
    of = walk(old)
    pf = walk(project, skip_dirs=PROJECT_ONLY_DIRS)
    # 1. 獨有檔案
    old_only = sorted(set(of) - set(pf))
    proj_only = sorted(set(pf) - set(of))
    rep["files"] = {"old": len(of), "project": len(pf), "both": len(set(of) & set(pf)), "old_only": old_only, "project_only_count": len(proj_only), "project_only": proj_only}
    if old_only:
        rep["blocking"].append(f"舊資料夾有、專案沒有的非快取檔案:{len(old_only)} 個")
    # 2. 位元相同(身分範圍)
    ident_scope = sorted(r for r in set(of) & set(pf) if in_identity_scope(r))
    same, diff = [], []
    for r in ident_scope:
        (same if sha256_ro(old / r) == sha256_ro(project / r) else diff).append(r)
    unexpected = [r for r in diff if r not in EXPECTED_DIFFERENT]
    not_diff_but_expected = sorted(r for r in EXPECTED_DIFFERENT if r in same)
    rep["identity"] = {"compared": len(ident_scope), "identical": len(same), "different": diff, "unexpected_different": unexpected,
                       "expected_different_but_identical": not_diff_but_expected, "scope": [*IDENTITY_PREFIXES, *IDENTITY_TEST_PREFIXES]}
    if unexpected:
        rep["blocking"].append(f"身分範圍內 sha256 不同且不在例外清單:{unexpected}")
    # 其餘共有檔案:資訊(整合開始後本來就會不同)
    other_both = [r for r in sorted(set(of) & set(pf)) if not in_identity_scope(r)]
    other_diff = [r for r in other_both if sha256_ro(old / r) != sha256_ro(project / r)]
    rep["other_shared_files"] = {"count": len(other_both), "different_count": len(other_diff), "different": other_diff}
    # 3. git
    rep["old_is_git_repo"] = (old / ".git").exists()
    if rep["old_is_git_repo"]:
        rep["info"].append("舊資料夾有 .git:請自己檢查未提交變更 / stash / 專案沒有的 commit(本工具不執行 git,以保持唯讀)")
    # 4. Hero
    from tests import real_logs
    hero = {"project": _pin_status(real_logs.HERO, full_sha), "param": _pin_status(real_logs.HERO_PARAM, full_sha), "copies": []}
    for label, base in [("舊資料夾", old)] + [(f"--extra-copy {c}", c) for c in extra_copies]:
        for lg in (real_logs.HERO, real_logs.HERO_PARAM):
            cand = base / lg.rel if label == "舊資料夾" else _find(base, Path(lg.rel).name)
            if cand is not None and cand.is_file():
                sha = sha256_ro(cand)
                hero["copies"].append({"where": label, "file": str(cand), "size": cand.stat().st_size, "sha256": sha, "matches_pin": sha == lg.sha256})
            else:
                hero["copies"].append({"where": label, "file": str(lg.rel), "missing": True})
    rep["hero"] = hero
    if hero["project"]["problems"] or hero["param"]["problems"]:
        rep["blocking"].append(f"專案內的 Hero 檔案與釘選不符:{hero['project']['problems']} {hero['param']['problems']}")
    bad_copy = [c for c in hero["copies"] if not c.get("missing") and not c["matches_pin"]]
    if bad_copy:
        rep["blocking"].append(f"Hero 複本 sha256 與釘選不符:{[c['file'] for c in bad_copy]}")
    independent = [c for c in hero["copies"] if c["where"].startswith("--extra-copy") and not c.get("missing") and c["matches_pin"]]
    if not independent:
        rep["info"].append("沒有『舊資料夾與專案以外』的 Hero 原始 log 複本(未指定 --extra-copy 或找不到):刪除舊資料夾後 Hero 只剩 git 忽略的 var/ 與 SD 卡——請使用者指定備份位置(計畫第 10 節第 4 項)")
    # 5. Copter
    cop = {k: _pin_status(real_logs.COPTER[k], full_sha) for k in real_logs.COPTER_KEYS}
    rep["copter_logs"] = cop
    bad = {k: v["problems"] for k, v in cop.items() if v["problems"]}
    if bad:
        rep["blocking"].append(f"Copter log 與釘選不符 / 缺檔:{bad}")
    rep["info"].append("8 個 Copter log 只存在專案的 git 忽略 output/(舊資料夾沒有):尚無獨立備份複本,sha256 只記在基準備份的 SHA256_MANIFEST.txt")
    # 6. 舊路徑引用
    refs = []
    for rel in sorted(pf):
        if rel in SKIP_SCAN_FILES or rel.startswith(SKIP_SCAN_PREFIXES) or Path(rel).suffix.lower() not in TEXT_SUFFIXES or pf[rel] > 4_000_000:
            continue
        try:
            text = (project / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for i, ln in enumerate(text.splitlines(), 1):
            if any(n in ln for n in OLD_PATH_NEEDLES):
                refs.append({"file": rel, "line": i, "has_migration_marker": "搬遷註記" in ln, "text": ln.strip()[:160]})
    rep["old_path_references"] = refs
    rep["info"].append(f"專案內引用舊路徑的行:{len(refs)}(其中 {sum(r['has_migration_marker'] for r in refs)} 行帶『搬遷註記』標記);Stage 14 前要全部處理")
    rep["ok"] = not rep["blocking"]
    rep["elapsed_s"] = round(time.perf_counter() - t0, 1)
    return rep


def _find(base: Path, name: str) -> Path | None:
    """--extra-copy 指定的位置底下找同名檔(只讀走訪)。"""
    if base.is_file():
        return base if base.name == name else None
    if not base.is_dir():
        return None
    for root, _dirs, files in os.walk(base):
        if name in files:
            return Path(root) / name
    return None


def _pin_status(lg, full: bool) -> dict:
    from tests import real_logs
    pr = real_logs.problems(lg.key, full=full) if lg.key in real_logs.LOGS else _param_problems(lg, full)
    return {"path": lg.rel, "size": lg.size, "sha256": lg.sha256, "problems": pr, "sha_verified": full}


def _param_problems(lg, full: bool) -> list[str]:
    p = lg.path
    if not p.is_file():
        return ["缺檔"]
    out = []
    if p.stat().st_size != lg.size:
        out.append(f"大小 {p.stat().st_size} != {lg.size}")
    if full and sha256_ro(p) != lg.sha256:
        out.append("sha256 不符")
    return out


def to_markdown(rep: dict) -> str:
    L = ["# 舊資料夾稽核報告(唯讀)", "", f"- 時間:{rep['when']};耗時 {rep.get('elapsed_s', '?')} s", f"- 舊資料夾:`{rep['old']}`", f"- 專案:`{rep['project']}`",
         f"- 結果:**{'沒有阻擋項' if rep['ok'] else '有阻擋項'}**", ""]
    if rep["blocking"]:
        L += ["## 阻擋項", ""] + [f"- {b}" for b in rep["blocking"]] + [""]
    if "files" in rep:
        f = rep["files"]
        L += ["## 1. 檔案清單 comm(排除快取)", "", f"- 舊資料夾 {f['old']} 個檔案;專案 {f['project']} 個檔案(不含 .git);共有 {f['both']} 個",
              f"- 舊資料夾獨有的非快取檔案:**{len(f['old_only'])}**" + (":" + ", ".join(f"`{x}`" for x in f["old_only"][:30]) if f["old_only"] else ""),
              f"- 專案獨有:{f['project_only_count']} 個(整合與新增的檔案,不是問題)", ""]
        i = rep["identity"]
        L += ["## 2. 基準位元相同(身分範圍:" + "、".join(i["scope"]) + ")", "",
              f"- 比對 {i['compared']} 個共有檔案:{i['identical']} 個 sha256 相同;不同 {len(i['different'])} 個:{', '.join('`%s`' % x for x in i['different']) or '無'}",
              f"- 不在例外清單的差異:**{len(i['unexpected_different'])}**(例外只有 {', '.join('`%s`' % x for x in sorted(EXPECTED_DIFFERENT))})",
              f"- 其餘共有檔案 {rep['other_shared_files']['count']} 個,sha256 不同 {rep['other_shared_files']['different_count']} 個(整合開始後本來就會不同,資訊用)", ""]
        L += ["## 3. git", "", f"- 舊資料夾有 `.git`:{rep['old_is_git_repo']}", ""]
        h = rep["hero"]
        L += ["## 4. Hero 原始 log", "", f"- 專案:`{h['project']['path']}` {h['project']['size']:,} B;釘選問題:{h['project']['problems'] or '無'}(sha256 已驗證:{h['project']['sha_verified']})",
              f"- .param:`{h['param']['path']}`;釘選問題:{h['param']['problems'] or '無'}"]
        for c in h["copies"]:
            L.append(f"- 複本 [{c['where']}] `{c['file']}`:" + ("不存在" if c.get("missing") else f"{c['size']:,} B,sha256 {'相同' if c['matches_pin'] else '**不同**'}"))
        L += ["", "## 5. Copter log(釘選)", "", "| log | 大小 | 問題 |", "|---|---|---|"]
        L += [f"| {k} | {v['size']:,} | {v['problems'] or '無'} |" for k, v in rep["copter_logs"].items()]
        L += ["", f"## 6. 專案內的舊路徑引用({len(rep['old_path_references'])} 行)", ""]
        L += [f"- `{r['file']}:{r['line']}` {'(帶搬遷註記)' if r['has_migration_marker'] else ''} {r['text']}" for r in rep["old_path_references"]]
    if rep["info"]:
        L += ["", "## 附註", ""] + [f"- {x}" for x in rep["info"]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", default=str(DEFAULT_OLD))
    ap.add_argument("--project", default=str(ROOT))
    ap.add_argument("--out", default=str(ROOT / "var" / "pid_advisor" / "audit"), help="報告目錄(不可在舊資料夾裡)")
    ap.add_argument("--tag", default="audit", help="報告檔名前綴(例 stage0)")
    ap.add_argument("--extra-copy", action="append", default=[], help="Hero 原始 log 的獨立備份位置(檔案或資料夾,可重複)")
    ap.add_argument("--no-full-sha", action="store_true", help="不重算 8 個 Copter log 的 sha256(只比大小)")
    args = ap.parse_args(argv)
    old, out = Path(args.old).resolve(), Path(args.out).resolve()
    if out == old or old in out.parents:
        raise SystemExit(f"--out 不可在舊資料夾裡面(舊資料夾只讀):{out}")
    rep = audit(old, Path(args.project).resolve(), [Path(x) for x in args.extra_copy], full_sha=not args.no_full_sha)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.tag}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    md = to_markdown(rep) if "files" in rep else "# 舊資料夾稽核報告\n\n" + "\n".join(rep["blocking"]) + "\n"
    (out / f"{args.tag}.md").write_text(md, encoding="utf-8", newline="\n")
    print(md)
    print(f"[報告] {out / (args.tag + '.json')}、{out / (args.tag + '.md')}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
