"""The ribbon: File menu, tabs and grouped command buttons, as in modern Windows programs.

Every button is driven by a QAction, so one command has one icon, one keyboard
shortcut and one enabled or checked state, wherever it appears. Large buttons
show the icon above the label; small buttons stack three to a column. A compact
ribbon (Display Cal's choice) puts every button in one row to save screen space. The
ribbon can be collapsed to the tab row (double-click a tab or use the chevron)
to give the panels more room.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QEasingCurve, QEvent, QPropertyAnimation, QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QStackedWidget,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from spinscan import icons

LARGE_ICON = 32
SMALL_ICON = 16
COMPACT_ICON = 20  # compact ribbon (Display Cal): one row of buttons, label beside the icon
SMALL_PER_COLUMN = 3
SLIDE_MS = 150  # how long the ribbon takes to slide open or shut
QWIDGETSIZE_MAX = (1 << 24) - 1  # Qt's "no maximum size"


class RibbonButton(QToolButton):
    """A button for one action, with an optional short label of its own.

    Qt copies the action's text onto the button whenever the action changes (Undo's
    text changes after every edit), so a fixed label is put back each time.
    """

    def __init__(
        self, action: QAction, size: str, label: str | None = None, menu: QMenu | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._label = label
        self._size = size
        self.setDefaultAction(action)
        self.setProperty("ribbon", size)
        self.setAutoRaise(True)
        if size == "large":
            self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            self.setIconSize(QSize(LARGE_ICON, LARGE_ICON))
        elif size == "small":
            self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.setIconSize(QSize(SMALL_ICON, SMALL_ICON))
        elif size == "compact":
            self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.setIconSize(QSize(COMPACT_ICON, COMPACT_ICON))
        elif size == "tool":  # icon only, as large as a compact button's: drawing tools in a compact ribbon
            self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.setIconSize(QSize(COMPACT_ICON, COMPACT_ICON))
        else:  # "icon": icon only, for the quick access buttons
            self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.setIconSize(QSize(SMALL_ICON, SMALL_ICON))
        if menu is not None:
            self.setMenu(menu)
            self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            self.setProperty("withMenu", True)
        self._apply_label()

    def actionEvent(self, event: QEvent) -> None:  # noqa: N802 (Qt name)
        super().actionEvent(event)
        self._apply_label()

    def _apply_label(self) -> None:
        action = self.defaultAction()
        if action is None:  # the action is being removed, for example while the window closes
            return
        text = self._label if self._label is not None else action.text()
        if self._size == "tool":
            self.setText(text)
            self.setToolTip(action.toolTip() or text)  # the name shows under the mouse
            return
        if self._size == "compact":
            text = text.replace("\n", " ")  # two-line large labels sit on one line
        if self._size in ("small", "compact"):
            text = " " + text.lstrip()  # Qt leaves almost no gap between a small icon and its text
        self.setText(text)
        name = action.property("iconName")
        if self._size == "icon" and name in icons.GLYPHS:
            self.setIcon(icons.glyph(name))  # quick access buttons stay monochrome, as in Fusion's top bar


class RibbonGroup(QWidget):
    """A titled group of buttons, for example "Project" with New, Open and Save."""

    def __init__(self, title: str, parent: QWidget | None = None, compact: bool = False) -> None:
        super().__init__(parent)
        self._compact = compact
        self._buttons = QHBoxLayout()
        self._buttons.setContentsMargins(0, 0, 0, 0)
        self._buttons.setSpacing(2)
        self._column: QVBoxLayout | None = None
        self._column_count = 0
        title_label = QLabel(title)
        title_label.setObjectName("RibbonGroupTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 0)
        layout.setSpacing(2)
        layout.addLayout(self._buttons, stretch=1)
        layout.addWidget(title_label)
        if compact:
            # One row of buttons and no title line: about half the height of the full ribbon.
            # The group's name becomes its tooltip.
            title_label.hide()
            layout.setContentsMargins(4, 0, 4, 0)
            self.setToolTip(title)

    def add_large(self, action: QAction, label: str | None = None, menu: QMenu | None = None) -> RibbonButton:
        self._column = None
        button = RibbonButton(action, "compact" if self._compact else "large", label, menu)
        self._buttons.addWidget(button)
        return button

    def add_tool(self, action: QAction, label: str | None = None) -> RibbonButton:
        """A button that shows only its icon in a compact ribbon (its name is the tooltip), for a
        row of tools that are known by their pictures, such as schematic parts. In a full
        ribbon it is a small button."""
        if self._compact:
            button = RibbonButton(action, "tool", label)
            self._buttons.addWidget(button)
            return button
        return self.add_small(action, label)

    def add_small(self, action: QAction, label: str | None = None, menu: QMenu | None = None) -> RibbonButton:
        if self._compact:
            button = RibbonButton(action, "compact", label, menu)
            self._buttons.addWidget(button)
            return button
        if self._column is None or self._column_count >= SMALL_PER_COLUMN:
            self._column = QVBoxLayout()
            self._column.setSpacing(1)
            self._column.addStretch()  # keeps a short column aligned to the top
            self._column_count = 0
            self._buttons.addLayout(self._column)
        button = RibbonButton(action, "small", label, menu)
        self._column.insertWidget(self._column_count, button, 0, Qt.AlignmentFlag.AlignLeft)
        self._column_count += 1
        return button


class RibbonPage(QWidget):
    """The contents of one ribbon tab: groups separated by thin lines."""

    def __init__(self, parent: QWidget | None = None, compact: bool = False) -> None:
        super().__init__(parent)
        self._compact = compact
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(4, 2 if compact else 4, 4, 2 if compact else 4)
        self._layout.setSpacing(4)
        self._layout.addStretch()
        self.groups: list[RibbonGroup] = []

    def add_group(self, title: str) -> RibbonGroup:
        if self.groups:
            separator = QFrame()
            separator.setObjectName("RibbonSeparator")
            separator.setFixedWidth(1)
            self._layout.insertWidget(self._layout.count() - 1, separator)
        group = RibbonGroup(title, compact=self._compact)
        self._layout.insertWidget(self._layout.count() - 1, group)
        self.groups.append(group)
        return group


class Ribbon(QWidget):
    collapsedChanged = Signal(bool)

    def __init__(self, parent: QWidget | None = None, compact: bool = False) -> None:
        """``compact`` puts every button in one row with its label beside a 20 px icon and
        hides the group titles, so the ribbon takes about half the height."""
        super().__init__(parent)
        self.compact = compact
        self.setObjectName("Ribbon")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.file_button = QToolButton()
        self.file_button.setObjectName("FileButton")
        self.file_button.setText("File")
        self.file_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        self.tabs = QTabBar()
        self.tabs.setObjectName("RibbonTabs")
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)  # never shorten tab names to "H..."

        self.collapse_button = QToolButton()
        self.collapse_button.setAutoRaise(True)
        self.collapse_button.clicked.connect(lambda: self.set_collapsed(not self.is_collapsed))

        self._quick = QHBoxLayout()
        self._quick.setSpacing(0)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(2)
        top.addWidget(self.file_button)
        top.addWidget(self.tabs)
        top.addStretch()
        top.addLayout(self._quick)
        top.addSpacing(8)
        top.addWidget(self.collapse_button)

        self.body = QWidget()
        self.body.setObjectName("RibbonBody")
        self.body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.stack = QStackedWidget()
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(2, 2, 2, 2)
        body_layout.addWidget(self.stack)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4 if compact else 6, 8, 2 if compact else 4)
        layout.setSpacing(2 if compact else 4)
        layout.addLayout(top)
        layout.addWidget(self.body)

        self._collapsed = False
        self._slide = QPropertyAnimation(self.body, b"maximumHeight", self)
        self._slide.setDuration(SLIDE_MS)
        self._slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._slide.finished.connect(self._on_slide_finished)
        self._expanded_at = 0.0  # when a single click last expanded the ribbon
        self.tabs.currentChanged.connect(self.stack.setCurrentIndex)
        self.tabs.tabBarClicked.connect(self._on_tab_clicked)
        self.tabs.tabBarDoubleClicked.connect(self._on_tab_double_clicked)
        self._update_collapse_button()

    def _on_tab_clicked(self, _index: int) -> None:
        if self.is_collapsed:  # clicking a tab of a collapsed ribbon opens it
            self.set_collapsed(False)
            self._expanded_at = time.monotonic()

    def _on_tab_double_clicked(self, _index: int) -> None:
        # A double-click starts with a click. If that click just opened the ribbon,
        # leave it open; otherwise the double-click toggles it.
        if time.monotonic() - self._expanded_at > QApplication.doubleClickInterval() / 1000:
            self.set_collapsed(not self.is_collapsed)

    def set_file_menu(self, menu: QMenu) -> None:
        self.file_button.setMenu(menu)

    def add_page(self, title: str) -> RibbonPage:
        page = RibbonPage(compact=self.compact)
        self.stack.addWidget(page)
        self.tabs.addTab(title)
        return page

    def add_quick_action(self, action: QAction) -> RibbonButton:
        """An icon-only button in the tab row, always visible (Save, Undo, Redo)."""
        button = RibbonButton(action, "icon")
        self._quick.addWidget(button)
        return button

    @property
    def is_collapsed(self) -> bool:
        return self._collapsed

    def set_collapsed(self, collapsed: bool, animate: bool = True) -> None:
        """Show or hide the buttons, sliding them open or shut when animate is True."""
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        self._update_collapse_button()
        self.collapsedChanged.emit(collapsed)
        self._slide.stop()
        if not animate or not self.isVisible():
            self.body.setMaximumHeight(QWIDGETSIZE_MAX)
            self.body.setHidden(collapsed)
            return
        full = self.body.sizeHint().height()
        if collapsed:
            self._slide.setStartValue(self.body.height())
            self._slide.setEndValue(0)
        else:
            self.body.setMaximumHeight(0)
            self.body.show()
            self._slide.setStartValue(0)
            self._slide.setEndValue(full)
        self._slide.start()

    def _on_slide_finished(self) -> None:
        self.body.setHidden(self._collapsed)
        self.body.setMaximumHeight(QWIDGETSIZE_MAX)

    def _update_collapse_button(self) -> None:
        icons.set_icon(self.collapse_button, "expand" if self.is_collapsed else "collapse")
        self.collapse_button.setToolTip("Show the ribbon" if self.is_collapsed else "Hide the ribbon (double-click a tab)")
