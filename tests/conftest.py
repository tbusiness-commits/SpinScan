"""Shared test setup.

Qt windows are drawn off-screen during tests, so nothing pops up and the
tests can run without anyone watching. The off-screen mode does not see the
Windows fonts on its own, so it is pointed at the Windows font folder; text
then has the same widths as in the real app.
"""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_WINDOWS_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
if _WINDOWS_FONTS.is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", str(_WINDOWS_FONTS))

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from spinscan import theme  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    theme.setup(app)
    yield app
