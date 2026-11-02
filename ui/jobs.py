"""背景工作:把 main_window 的『世代編號 + QObject 訊號 + daemon 執行緒』模式(載入 .bin、失事分析、引擎 A 調參)一般化成一個可重用的類別。

  job = BackgroundJob("advisor-core")
  job.partial.connect(on_partial)        # (gen, name, stage, payload)  工作函式分階段送出的部分結果
  job.done.connect(on_done)              # (gen, name, result)          工作函式的回傳值
  job.failed.connect(on_failed)          # (gen, name, message)         例外(訊息第一行是 型別: 內容,其後是 traceback)
  job.progress.connect(on_progress)      # (gen, name, stage, done, total)
  job.start(key, fn)                     # fn(ctx) 在背景執行緒跑;ctx.check() / ctx.partial(stage, x) / ctx.progress(stage, done, total)

規則(測試固定):

* **世代**:每次 ``start`` / ``invalidate`` 都把世代加一並設定舊世代的取消旗標;過期世代送來的訊號在 GUI 執行緒的接收端被丟棄
  (公開訊號只會帶『目前世代』的結果,接收端不必再自己比對;``dropped`` 計數丟了幾個,給測試看)。
* **鍵**:``start(key, fn)`` 的 key 與目前相同(而且沒有被 ``invalidate``)就不重啟(``force=True`` 例外)——同一份 log 的同一個分析只做一次。
* **取消只在階段之間生效**:工作函式在階段交界呼叫 ``ctx.check()``,取消旗標被設就丟 ``JobCancelled``(``BaseException``:不會被分析途中的 ``except Exception`` 吞掉);
  已經開始的階段會跑完,結果因為世代過期而被丟棄。
* **單飛**:新世代的執行緒會先等舊執行緒結束才開始跑(舊的因取消旗標在下一個階段交界就會結束),不會同時對同一份 1 GB 的 log 跑兩套分析。
* **執行緒**:daemon(關閉視窗不必等分析結束);``stop()`` 取消並限時等待,給 ``closeEvent`` 用。不使用 multiprocessing。

從 Python 執行緒 emit 訊號會自動排進主執行緒的事件迴圈(接收端 QObject 活在 GUI 執行緒),所以這個類別要在 GUI 執行緒建立與操作。
"""
from __future__ import annotations

import threading
import traceback
from collections.abc import Callable, Hashable
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal


class JobCancelled(BaseException):
    """工作被取消(換 log、重新分析、關閉視窗)。繼承 BaseException:分析途中的 ``except Exception`` 不會把取消吞掉(先例 ``core.logio._Cancelled``)。"""


class JobContext:
    """工作函式拿到的環境(在背景執行緒使用)。"""

    def __init__(self, job: BackgroundJob, gen: int, cancel: threading.Event) -> None:
        self._job = job
        self.gen = gen
        self.name = job.name
        self.cancel_event = cancel

    def cancelled(self) -> bool:
        return self.cancel_event.is_set()

    def check(self) -> None:
        """階段交界的取消檢查點:被取消就丟 ``JobCancelled``。"""
        if self.cancel_event.is_set():
            raise JobCancelled(self.name)

    def progress(self, stage: str, done: int = 0, total: int = 0) -> None:
        self._job._raw_progress.emit(self.gen, self.name, stage, int(done), int(total))

    def partial(self, stage: str, payload: Any) -> None:
        """送出一個階段的結果(GUI 立刻就能畫,不必等整個工作結束)。"""
        self._job._raw_partial.emit(self.gen, self.name, stage, payload)


class BackgroundJob(QObject):
    """一個可取消、可重啟、結果依世代過濾的背景工作(同一時間最多一個『目前世代』)。"""

    progress = pyqtSignal(int, str, str, int, int)     # (世代, 工作名, 階段, 已完成階段數, 階段總數)
    partial = pyqtSignal(int, str, str, object)        # (世代, 工作名, 階段, 部分結果)
    done = pyqtSignal(int, str, object)                # (世代, 工作名, 回傳值)
    failed = pyqtSignal(int, str, str)                 # (世代, 工作名, 訊息)

    # 從工作執行緒 emit 的原始訊號;接收槽在 GUI 執行緒過濾過期世代後才轉成上面的公開訊號
    _raw_progress = pyqtSignal(int, str, str, int, int)
    _raw_partial = pyqtSignal(int, str, str, object)
    _raw_done = pyqtSignal(int, str, object)
    _raw_failed = pyqtSignal(int, str, str)

    def __init__(self, name: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.name = name
        self._gen = 0
        self._key: Hashable | None = None
        self._cancel: threading.Event | None = None
        self._thread: threading.Thread | None = None
        self._active = False                 # 目前世代的工作還沒結束(done / failed / invalidate 之前)
        self.dropped = 0                     # 被丟棄的過期世代訊號數(測試用)
        self.started = 0                     # 實際啟動過幾次(測試用:分頁沒開時必須是 0)
        self._raw_progress.connect(self._on_progress)
        self._raw_partial.connect(self._on_partial)
        self._raw_done.connect(self._on_done)
        self._raw_failed.connect(self._on_failed)

    # ---------------- 狀態 ----------------
    @property
    def generation(self) -> int:
        return self._gen

    @property
    def key(self) -> Hashable | None:
        return self._key

    @property
    def active(self) -> bool:
        """目前世代的工作還在進行(或結果還在事件佇列裡)。"""
        return self._active

    def is_alive(self) -> bool:
        t = self._thread
        return t is not None and t.is_alive()

    # ---------------- 控制 ----------------
    def invalidate(self) -> int:
        """世代加一並取消進行中的工作(換 log、關閉視窗);之後舊工作送來的訊號一律丟棄。回傳新的世代。"""
        if self._cancel is not None:
            self._cancel.set()
        self._cancel = None
        self._gen += 1
        self._key = None
        self._active = False
        return self._gen

    def cancel(self) -> None:
        self.invalidate()

    def start(self, key: Hashable, fn: Callable[[JobContext], Any], *, force: bool = False) -> bool:
        """在背景執行緒跑 ``fn(ctx)``。key 與目前相同(而且沒被 invalidate)且非 ``force`` → 不重啟,回傳 False。"""
        if not force and self._key is not None and key == self._key:
            return False
        self.invalidate()
        self._key = key
        gen = self._gen
        cancel = threading.Event()
        self._cancel = cancel
        self._active = True
        self.started += 1
        prev = self._thread
        ctx = JobContext(self, gen, cancel)

        def run() -> None:
            if prev is not None and prev.is_alive():
                prev.join()                  # 單飛:舊的因取消旗標會在下一個階段交界結束
            if cancel.is_set():
                return
            try:
                result = fn(ctx)
            except (KeyboardInterrupt, SystemExit):
                raise
            except BaseException as e:  # noqa: BLE001 — JobCancelled / api.Cancelled 是 BaseException;其餘是真的失敗
                if cancel.is_set() or isinstance(e, JobCancelled):
                    return
                self._raw_failed.emit(gen, self.name, f"{type(e).__name__}: {e}\n\n{traceback.format_exc()}")
                return
            if not cancel.is_set():
                self._raw_done.emit(gen, self.name, result)

        # daemon:關閉視窗時不必等分析結束
        t = threading.Thread(target=run, name=f"pid-job-{self.name}", daemon=True)
        self._thread = t
        t.start()
        return True

    def stop(self, timeout: float = 1.0) -> None:
        """取消並限時等待執行緒結束(``closeEvent`` 用;沒結束也是 daemon,不擋關閉)。"""
        self.invalidate()
        t = self._thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=timeout)

    # ---------------- GUI 執行緒:過濾過期世代再轉發 ----------------
    def _fresh(self, gen: int) -> bool:
        if gen != self._gen:
            self.dropped += 1
            return False
        return True

    def _on_progress(self, gen: int, name: str, stage: str, done: int, total: int) -> None:
        if self._fresh(gen):
            self.progress.emit(gen, name, stage, done, total)

    def _on_partial(self, gen: int, name: str, stage: str, payload: object) -> None:
        if self._fresh(gen):
            self.partial.emit(gen, name, stage, payload)

    def _on_done(self, gen: int, name: str, result: object) -> None:
        if self._fresh(gen):
            self._active = False
            self.done.emit(gen, name, result)

    def _on_failed(self, gen: int, name: str, msg: str) -> None:
        if self._fresh(gen):
            self._active = False
            self.failed.emit(gen, name, msg)
