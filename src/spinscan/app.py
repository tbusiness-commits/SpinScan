"""Application startup (after the Speaker Design Suite and Display Cal starter file)."""

from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path
from types import TracebackType

from PySide6.QtCore import QEvent, QSettings
from PySide6.QtWidgets import QApplication, QMessageBox

from spinscan import APP_NAME, ORG_NAME, __version__, theme


def make_settings() -> QSettings:
    """User settings in an INI file in the platform's standard place (%APPDATA% on Windows)."""
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, ORG_NAME, APP_NAME)


def _install_crash_handler(log_dir: Path) -> None:
    """Show unexpected errors in a message box and keep a copy in crash.log (there is no console)."""
    log_file = log_dir / "crash.log"

    def handle(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(f"\n=== {datetime.now().isoformat(timespec='seconds')} ===\n{text}")
        except OSError:
            pass
        if sys.stderr is not None:
            sys.__excepthook__(exc_type, exc, tb)
        if QApplication.instance() is not None:
            QMessageBox.critical(None, "Unexpected error",
                                 f"Something went wrong. A copy of this report is in\n{log_file}\n\n{text}")

    sys.excepthook = handle


def run(argv: list[str]) -> int:
    from spinscan.ui import gc_guard
    from spinscan.ui.main_window import MainWindow

    QApplication.setOrganizationName(ORG_NAME)
    QApplication.setApplicationName(APP_NAME)
    QApplication.setApplicationVersion(__version__)
    app = QApplication(argv)
    gc_guard.install()  # Python's clean-up stays on the UI thread
    settings = make_settings()
    _install_crash_handler(Path(settings.fileName()).parent)
    theme.setup(app, str(settings.value("appearance/theme", "dark")))
    window = MainWindow(settings)
    window.show()
    exit_code = app.exec()
    window.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return exit_code
