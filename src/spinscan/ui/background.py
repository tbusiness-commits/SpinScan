"""Run one blocking call (a network fetch, starting a program) off the UI thread.

Same rule as ui/workers.py: the worker quits its own thread, so the UI never waits on
a queued signal.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal, Slot


class CallWorker(QObject):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable[[], object]) -> None:
        super().__init__()
        self.fn = fn

    @Slot()
    def run(self) -> None:
        try:
            result = self.fn()
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.done.emit(result)
        finally:
            thread = QThread.currentThread()
            if thread is not None:
                thread.quit()


# Workers whose threads are still running, so Python keeps them alive.
_ALIVE: dict[int, QObject] = {}


class _Reaper(QObject):
    """Lets go of a worker on the UI thread once its thread has ended."""

    def __init__(self, thread: QThread) -> None:
        super().__init__(thread)  # lives on the UI thread, like the QThread object itself
        self._thread = thread

    @Slot()
    def reap(self) -> None:
        self._thread.wait(5000)  # "finished" is sent a moment before the thread is really gone
        _ALIVE.pop(id(self._thread), None)


def own_until_finished(thread: QThread, worker: QObject) -> None:
    """Keep ``worker`` alive while ``thread`` runs, then free it on the UI thread.

    Do not connect ``thread.finished`` to ``worker.deleteLater``: that deletes the worker on
    its own thread while Python may be freeing the same worker on the UI thread, and the
    two now and then collide (a rare crash, seen in the meter profiling tests). Here only
    Python frees the worker, and only after the thread has ended."""
    _ALIVE[id(thread)] = worker
    thread.finished.connect(_Reaper(thread).reap)


class _Relay(QObject):
    """Lives on the UI thread and passes a worker's result on there.

    A plain function or closure connected straight to a worker's signal has no receiver object,
    so Qt calls it on the worker's thread. Calls through this object's slots are queued to the
    UI thread instead.
    """

    def __init__(self, parent: QObject, on_done: Callable[[object], None], on_failed: Callable[[str], None]) -> None:
        super().__init__(parent)
        self._on_done = on_done
        self._on_failed = on_failed

    @Slot(object)
    def done(self, result: object) -> None:
        self.deleteLater()
        self._on_done(result)

    @Slot(str)
    def failed(self, message: str) -> None:
        self.deleteLater()
        self._on_failed(message)


def run_in_background(
    parent: QObject,
    fn: Callable[[], object],
    on_done: Callable[[object], None],
    on_failed: Callable[[str], None],
) -> QThread:
    """Call ``fn`` on a new thread; ``on_done`` or ``on_failed`` then runs on the UI thread."""
    thread = QThread(parent)
    worker = CallWorker(fn)
    worker.moveToThread(thread)
    relay = _Relay(parent, on_done, on_failed)
    worker.done.connect(relay.done)
    worker.failed.connect(relay.failed)
    thread.started.connect(worker.run)
    own_until_finished(thread, worker)
    thread.finished.connect(thread.deleteLater)
    thread.start()
    return thread
