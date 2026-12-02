"""一次性搬遷:程式 2026-12-01 由 vio_ate_studio 改名為 aesil_log_viewer。

舊的 QSettings(連接埠、鮑率、下載資料夾、Cesium token…)複製到新名字;
~/Documents/vio_ate_studio_logs 與地圖快取資料夾改名。舊設定不刪,舊版仍可開。
"""
from __future__ import annotations

import os

from PyQt6.QtCore import QSettings

OLD = "vio_ate_studio"
NEW = "aesil_log_viewer"


def _rename_dir(src: str, dst: str) -> bool:
    if not os.path.isdir(src) or os.path.exists(dst):
        return False
    try:
        os.rename(src, dst)
        return True
    except OSError:  # 被其他程式占用(例如舊版還開著):留在原處,設定照舊指向它
        return False


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def migrate(old: QSettings, new: QSettings, docs_dir: str, cache_root: str) -> list[str]:
    """回傳做了哪些事(給 log / 測試看)。新設定已有內容就不覆蓋。"""
    done = []
    old_logs, new_logs = os.path.join(docs_dir, OLD + "_logs"), os.path.join(docs_dir, NEW + "_logs")
    logs_moved = _rename_dir(old_logs, new_logs)
    if logs_moved:
        done.append(f"logs: {old_logs} -> {new_logs}")
    if _rename_dir(os.path.join(cache_root, OLD), os.path.join(cache_root, NEW)):
        done.append("cache")
    keys = old.allKeys()
    if keys and not new.allKeys():
        for k in keys:
            v = old.value(k)
            if logs_moved and isinstance(v, str) and v and _same(v, old_logs):
                v = new_logs
            new.setValue(k, v)
        new.sync()
        done.append(f"settings: {len(keys)} keys")
    return done


def migrate_default() -> list[str]:
    from PyQt6.QtCore import QStandardPaths
    cache = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericCacheLocation)
    home = os.path.expanduser("~")
    return migrate(QSettings(OLD, OLD), QSettings(NEW, NEW), os.path.join(home, "Documents"), cache or home)
