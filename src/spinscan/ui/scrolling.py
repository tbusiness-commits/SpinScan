"""A scroll area for dock panels whose contents can be taller than the dock.

Without it a short dock squeezes the panel below its natural height, and Qt shrinks
lists and buttons until their text is cut off. Inside this area the panel keeps its
natural height for the dock's width, and a vertical scroll bar appears when needed.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QWidget


class PanelScrollArea(QScrollArea):
    """Holds one panel; scrolls up and down only, never sideways."""

    def __init__(self, panel: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{panel.objectName() or type(panel).__name__}_scroll")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setProperty("role", "panel")  # same background as the panel inside
        self.setWidget(panel)
        self.panel = panel
