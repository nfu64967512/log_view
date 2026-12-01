"""ui/rename_migration.py:vio_ate_studio → aesil_log_viewer 的設定 / 資料夾搬遷(全用暫存資料夾與 .ini,不碰真的登錄檔)。

  python tests\\test_rename_migration.py
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QSettings  # noqa: E402

from ui.rename_migration import migrate  # noqa: E402


def _ini(d: str, name: str) -> QSettings:
    return QSettings(os.path.join(d, name + ".ini"), QSettings.Format.IniFormat)


def test_moves_logs_cache_and_settings():
    with tempfile.TemporaryDirectory() as d:
        docs, cache = os.path.join(d, "Documents"), os.path.join(d, "cache")
        old_logs = os.path.join(docs, "vio_ate_studio_logs")
        os.makedirs(old_logs)
        open(os.path.join(old_logs, "log1.bin"), "wb").write(b"x")
        os.makedirs(os.path.join(cache, "vio_ate_studio", "webengine"))
        old, new = _ini(d, "old"), _ini(d, "new")
        old.setValue("mavlog/dir", old_logs)
        old.setValue("mavlog/baud", "57600")
        old.sync()
        done = migrate(old, new, docs, cache)
        assert len(done) == 3, done
        assert os.path.isfile(os.path.join(docs, "aesil_log_viewer_logs", "log1.bin"))
        assert not os.path.exists(old_logs)
        assert os.path.isdir(os.path.join(cache, "aesil_log_viewer", "webengine"))
        assert new.value("mavlog/dir") == os.path.join(docs, "aesil_log_viewer_logs")
        assert new.value("mavlog/baud") == "57600"
        assert old.value("mavlog/baud") == "57600"  # 舊設定保留


def test_second_run_and_existing_new_are_untouched():
    with tempfile.TemporaryDirectory() as d:
        docs = os.path.join(d, "Documents")
        os.makedirs(os.path.join(docs, "vio_ate_studio_logs"))
        os.makedirs(os.path.join(docs, "aesil_log_viewer_logs"))
        old, new = _ini(d, "old"), _ini(d, "new")
        old.setValue("mavlog/baud", "57600")
        new.setValue("mavlog/baud", "115200")
        assert migrate(old, new, docs, os.path.join(d, "cache")) == []
        assert new.value("mavlog/baud") == "115200"
        assert os.path.isdir(os.path.join(docs, "vio_ate_studio_logs"))  # 新的已存在就不合併、不刪


if __name__ == "__main__":
    test_moves_logs_cache_and_settings()
    test_second_run_and_existing_new_are_untouched()
    print("全部通過(2/2)")
