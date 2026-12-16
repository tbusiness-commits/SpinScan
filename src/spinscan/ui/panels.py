"""Panels shown inside the main window's docks."""

from __future__ import annotations

import html
import math
from datetime import datetime

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontMetricsF
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from spinscan import icons, theme


def heading(text: str) -> QLabel:
    """A section heading (the display font, a little larger and bolder)."""
    label = QLabel(text)
    label.setProperty("role", "heading")
    return label


def muted_label(text: str = "") -> QLabel:
    """Secondary text in grey."""
    label = QLabel(text)
    label.setProperty("role", "muted")
    label.setWordWrap(True)
    return label


def _local_time(iso_text: str) -> str:
    """Show a stored UTC timestamp in local time, for example 2026-10-22 14:05."""
    try:
        return datetime.fromisoformat(iso_text).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return iso_text


class Panel(QWidget):
    """Base for dock contents: panel background. Lay out contents with PANEL_MARGINS."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "panel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)


PANEL_MARGINS = (12, 10, 12, 12)  # left, top, right, bottom


class DockTitleBar(QWidget):
    """A panel's title bar: its name, plus buttons to float it as its own window and to close it.

    Drag it to move the panel, or double-click it to float or dock the panel
    (mouse presses not used by the buttons pass through to the panel).
    """

    def __init__(self, dock: QDockWidget) -> None:
        super().__init__(dock)
        self.setObjectName("DockTitleBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.title = QLabel(dock.windowTitle())
        self.title.setObjectName("DockTitle")
        self.float_button = self._button("pop_out", "Float as its own window, or put back")
        self.close_button = self._button("close", "Close (reopen from View > Panels)")
        self.float_button.clicked.connect(lambda: dock.setFloating(not dock.isFloating()))
        self.close_button.clicked.connect(dock.close)
        dock.windowTitleChanged.connect(self.title.setText)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 3, 4, 3)
        layout.setSpacing(2)
        layout.addWidget(self.title)
        layout.addStretch()
        layout.addWidget(self.float_button)
        layout.addWidget(self.close_button)

    def set_in_tab_group(self, in_group: bool) -> None:
        """In a group of tabbed panels the tab already shows the name, so only the buttons stay."""
        self.title.setVisible(not in_group)

    @staticmethod
    def _button(icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("DockButton")
        button.setIconSize(QSize(12, 12))
        button.setToolTip(tooltip)
        icons.set_icon(button, icon_name)
        return button


class LogPanel(QPlainTextEdit):
    """Timestamped app messages: saves, errors, and later measurement and serial events.

    Warnings and errors carry a word and a colored dot, so their meaning never
    depends on color alone. Messages are kept so they can be redrawn in new
    colors when the theme changes.
    """

    LEVELS = {"info": ("", None), "success": ("", "good"), "warning": ("Warning: ", "warning"), "error": ("Error: ", "critical")}
    MAX_ENTRIES = 5000

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(self.MAX_ENTRIES)
        # Stay about DEFAULT_LINES tall when the window grows (or opens maximised), so the
        # charts and tables above get the room. Qt's default gave the Log a third of the window.
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._entries: list[tuple[str, str, str]] = []  # (time, level, message)
        theme.notifier.changed.connect(self._on_theme_changed)
        self._on_theme_changed()

    MIN_LINES = 3  # the Log can be made as short as three lines (Tyler, 2026-12-14)

    DEFAULT_LINES = 3  # and opens three lines tall, so the greyscale table shows all its rows

    def _height_for(self, lines: int) -> int:
        margins = self.contentsMargins()
        doc = self.document().documentMargin()
        # One pixel more than the lines need: Qt only counts a line as shown if it fits with room to spare.
        # Each line takes its height rounded up to whole pixels. fontMetrics() rounds down instead, which
        # matters on a Mac, where the scaled font sizes give fractional line heights.
        spacing = math.ceil(QFontMetricsF(self.font()).lineSpacing())
        return (lines * spacing + round(2 * doc) + 1
                + margins.top() + margins.bottom())

    def minimumSizeHint(self) -> QSize:
        """Short enough to show only MIN_LINES lines. Qt's own minimum showed about five."""
        return QSize(super().minimumSizeHint().width(), self._height_for(self.MIN_LINES))

    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), self._height_for(self.DEFAULT_LINES))

    def log(self, message: str, level: str = "info") -> None:
        entry = (datetime.now().strftime("%H:%M:%S"), level, message)
        self._entries = self._entries[-(self.MAX_ENTRIES - 1):] + [entry]
        self.appendHtml(self._format(*entry))

    def _format(self, stamp: str, level: str, message: str) -> str:
        t = theme.current()
        prefix, status = self.LEVELS.get(level, ("", None))
        dot = f'<span style="color:{getattr(t, status)}">&#9679;</span>&nbsp;' if status else "&nbsp;&nbsp;&nbsp;"
        return (
            f'<span style="color:{t.text_secondary}">{stamp}</span>&nbsp;&nbsp;{dot}'
            f'<span style="color:{t.text}">{html.escape(prefix + message)}</span>'
        )

    def _on_theme_changed(self) -> None:
        self.setFont(theme.mono_font())
        self.clear()
        for entry in self._entries:
            self.appendHtml(self._format(*entry))
