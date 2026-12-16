"""The measurement run on its own thread, so the window never freezes while the speaker turns.

Same rules as Display Cal's workers: the worker quits its own thread, and the UI thread never waits
on the worker. A step that needs the person (stand the speaker up, lay it down, place the mic) is
sent to the window as a signal; the worker then waits on an event that the window sets with `answer`.
"""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, QThread, Signal, Slot

from spinscan.measure.run import Runner, RunState, Step
from spinscan.ui.background import own_until_finished


class RunWorker(QObject):
    stepRequested = Signal(object)  # Step
    event = Signal(str, object)  # kind, data (from Runner.on_event)
    finished = Signal(object)  # RunState
    failed = Signal(str)

    def __init__(self, turntable, rew, state: RunState, folder: str) -> None:
        super().__init__()
        self._answered = threading.Event()
        self._go_on = False
        self.runner = Runner(turntable, rew, state, self, folder, self._on_event)

    # Operator, called on the worker thread
    def confirm(self, step: Step) -> bool:
        self._answered.clear()
        self.stepRequested.emit(step)
        self._answered.wait()
        return self._go_on

    # called on the UI thread
    def answer(self, go_on: bool) -> None:
        self._go_on = go_on
        self._answered.set()

    def stop(self) -> None:
        self.runner.stop()
        self.answer(False)

    def _on_event(self, kind: str, data: dict) -> None:
        self.event.emit(kind, data)

    @Slot()
    def run(self) -> None:
        try:
            state = self.runner.run()
        except Exception as exc:  # noqa: BLE001 (shown to the person, the run file is saved)
            self.failed.emit(str(exc))
        else:
            self.finished.emit(state)
        finally:
            thread = QThread.currentThread()
            if thread is not None:
                thread.quit()


def start_worker(worker: QObject, parent: QObject) -> QThread:
    thread = QThread(parent)
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    own_until_finished(thread, worker)
    thread.finished.connect(thread.deleteLater)
    thread.start()
    return thread
