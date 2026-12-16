"""Keep Python's clean-up of unused objects on the UI thread.

Python frees objects that point at each other (windows, charts and their parts do) in a
garbage collection, and it starts that collection on whichever thread happens to be
busy. When a measuring thread is busy, the collection would delete old Qt windows and
chart items from that thread, and Qt crashes when a widget is deleted from the wrong
thread. It showed up as a rare crash while a long measurement ran.

So the automatic collection is switched off for the whole program, and a timer on the UI
thread collects instead. Call ``install()`` once after the QApplication exists; calling it
again does nothing.
"""

from __future__ import annotations

import gc

from PySide6.QtCore import QCoreApplication, QObject, QTimer

INTERVAL_MS = 1000


class UiThreadCollector(QObject):
    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        gc.disable()
        self.timer = QTimer(self)
        self.timer.setInterval(INTERVAL_MS)
        self.timer.timeout.connect(self.collect)
        self.timer.start()

    def collect(self) -> None:
        gc.collect()


def install() -> UiThreadCollector | None:
    """Start collecting on the UI thread. None when there is no QApplication yet."""
    app = QCoreApplication.instance()
    if app is None:
        return None
    found = app.findChild(UiThreadCollector)
    return found if found is not None else UiThreadCollector(app)
