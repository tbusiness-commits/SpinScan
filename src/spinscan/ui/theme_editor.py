"""Customize Colors: change the program's own colors and save them as a named theme.

Every color of the program can be changed. Curves keep their place in the palette: a
project stores the palette slot's standard shade, so a custom theme changes how curves look
on screen, never what is saved in a project file.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from spinscan import theme
from spinscan.ui.editing import status_line, unique_name
from spinscan.ui.panels import heading, muted_label

NEW = "New theme"
BASES = (("dark", "Dark"), ("light", "Light"))


def swatch(color: str, size: int = 16) -> QIcon:
    """A small square of the color with a thin outline, so pale colors still show."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setPen(QColor(theme.current().border))
    painter.setBrush(QColor(color))
    painter.drawRoundedRect(0, 0, size - 1, size - 1, 3, 3)
    painter.end()
    return QIcon(pixmap)


class ThemeEditor(QDialog):
    """Edit a copy of a saved theme (or a new one) with a live preview.

    save is called with the full set of saved themes whenever they change; use is the
    name of the theme to switch to when the dialog is accepted.
    """

    def __init__(
        self,
        saved: dict[str, theme.CustomTheme],
        save: Callable[[dict[str, theme.CustomTheme]], None],
        start: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Customize Colors")
        self.saved = dict(saved)
        self._save = save
        self.use: str | None = None
        self.base = "dark"
        self.colors: dict[str, str] = {}
        self._loading = False

        self.theme_box = QComboBox()
        self.base_box = QComboBox()
        for key, text in BASES:
            self.base_box.addItem(text, key)
        self.base_box.setToolTip("The built-in theme your colors start from")
        self.delete_button = QPushButton("Delete")
        self.delete_button.setAutoDefault(False)
        self.delete_button.clicked.connect(self.delete_theme)
        top = QHBoxLayout()
        top.addWidget(QLabel("Theme"))
        top.addWidget(self.theme_box, 1)
        top.addWidget(self.delete_button)
        top.addSpacing(12)
        top.addWidget(QLabel("Starts from"))
        top.addWidget(self.base_box)

        self.buttons: dict[str, QToolButton] = {}
        self.hex_boxes: dict[str, QLineEdit] = {}
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)
        row = 0
        for column, groups in enumerate((theme.EDITABLE[:2], theme.EDITABLE[2:5], theme.EDITABLE[5:])):
            row = 0
            for title, tokens in groups:
                sub = QLabel(title)
                sub.setProperty("role", "subheading")
                grid.addWidget(sub, row, column * 3, 1, 3)
                row += 1
                for token, label in tokens:
                    button = QToolButton()
                    button.setToolTip(f"Pick the {label.lower()} color")
                    button.clicked.connect(lambda _=False, k=token: self.pick(k))
                    box = QLineEdit()
                    box.setFixedWidth(84)
                    box.setToolTip("A color as #rrggbb")
                    box.editingFinished.connect(lambda k=token: self._typed(k))
                    grid.addWidget(button, row, column * 3)
                    grid.addWidget(QLabel(label), row, column * 3 + 1)
                    grid.addWidget(box, row, column * 3 + 2)
                    self.buttons[token] = button
                    self.hex_boxes[token] = box
                    row += 1
        for column in (1, 4, 7):
            grid.setColumnStretch(column, 1)
        for column in (3, 6):
            grid.setColumnMinimumWidth(column, 24)

        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.RichText)
        self.status.setWordWrap(True)

        self.reset_button = QPushButton("Reset to Defaults")
        self.reset_button.setAutoDefault(False)
        self.reset_button.setToolTip("Put every color back as the starting theme has it")
        self.reset_button.clicked.connect(self.reset)
        self.save_as_button = QPushButton("Save As...")
        self.save_as_button.setAutoDefault(False)
        self.save_as_button.clicked.connect(lambda: self.save_theme(ask=True))
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok_button = button_box.button(QDialogButtonBox.StandardButton.Ok)
        self.ok_button.setText("Save and Use")
        self.ok_button.setDefault(True)
        self.ok_button.setMinimumWidth(self.ok_button.sizeHint().width() + 16)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        bottom = QHBoxLayout()
        bottom.addWidget(self.reset_button)
        bottom.addWidget(self.save_as_button)
        bottom.addStretch()
        bottom.addWidget(button_box)

        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.addWidget(heading("Program colors"))
        layout.addWidget(muted_label(
            "Change any color of the program and save it as your own theme. Click a square to pick "
            "any color, or type its code. Your projects are not changed: curves keep their place "
            "in the palette and take the new shade on screen."))
        layout.addLayout(top)
        layout.addLayout(grid)
        layout.addWidget(self.status)
        layout.addLayout(bottom)

        self._fill_theme_box(start if start in self.saved else NEW)
        self.theme_box.currentIndexChanged.connect(lambda _: self._load(self.theme_box.currentText()))
        self.base_box.currentIndexChanged.connect(lambda _: self._base_changed())
        self._load(self.theme_box.currentText())

    # ----- state -----

    def current_theme(self) -> theme.Theme:
        return theme.CustomTheme(self.base, self.colors).build()

    def selected(self) -> str | None:
        name = self.theme_box.currentText()
        return name if name in self.saved else None

    def _fill_theme_box(self, select: str) -> None:
        self._loading = True
        self.theme_box.clear()
        self.theme_box.addItem(NEW)
        for name in sorted(self.saved, key=str.casefold):
            self.theme_box.addItem(name)
        self.theme_box.setCurrentText(select)
        self._loading = False

    def _load(self, name: str) -> None:
        if self._loading:
            return
        custom = self.saved.get(name)
        if custom is None:  # a new theme starts from the theme on screen now
            shown = theme.current()
            custom = theme.CustomTheme(shown.name if shown.name in theme.THEMES else "dark", {})
            if (n := theme.custom_name(theme.mode())) in self.saved:
                custom = theme.CustomTheme(self.saved[n].base, dict(self.saved[n].colors))
        self.base = custom.base
        self.colors = dict(custom.colors)
        self._loading = True
        self.base_box.setCurrentIndex(self.base_box.findData(self.base))
        self._loading = False
        self.delete_button.setEnabled(name in self.saved)
        self.refresh()

    def _base_changed(self) -> None:
        if self._loading:
            return
        self.base = str(self.base_box.currentData())
        self.refresh()

    def set_color(self, token: str, color: str) -> None:
        color = color.lower()
        if color == theme.token_value(theme.THEMES[self.base], token):
            self.colors.pop(token, None)
        else:
            self.colors[token] = color
        self.refresh()

    def pick(self, token: str) -> None:
        start = QColor(theme.token_value(self.current_theme(), token))
        color = QColorDialog.getColor(start, self, theme.TOKEN_LABELS[token])
        if color.isValid():
            self.set_color(token, color.name())

    def _typed(self, token: str) -> None:
        text = self.hex_boxes[token].text().strip().lower()
        if not text.startswith("#"):
            text = "#" + text
        if QColor.isValidColorName(text) and len(text) == 7:
            self.set_color(token, text)
        else:
            self.refresh()  # put the last good color back

    def reset(self) -> None:
        self.colors = {}
        self.refresh()

    def refresh(self) -> None:
        t = self.current_theme()
        theme.preview(t)
        for token, button in self.buttons.items():
            value = theme.token_value(t, token)
            button.setIcon(swatch(value))
            if not self.hex_boxes[token].hasFocus():
                self.hex_boxes[token].setText(value)
        problems = theme.readability_problems(t)
        if problems:
            self.status.setText(status_line(
                "warning", "Some colors may be hard to read: " + "; ".join(problems) + "."))
        else:
            self.status.setText(status_line("good", "All text is easy to read with these colors."))
        self.reset_button.setEnabled(bool(self.colors))

    # ----- saving -----

    def save_theme(self, ask: bool = False) -> str | None:
        """Save the colors under the chosen name (asking for one for a new theme). Returns
        the name, or None if the user cancelled."""
        name = self.selected()
        if name is None or ask:
            suggestion = unique_name(name or "My theme", set(self.saved))
            text, ok = QInputDialog.getText(self, "Save Theme", "Name for this theme:", text=suggestion)
            name = text.strip()
            if not ok or not name:
                return None
            if name in self.saved and QMessageBox.question(
                    self, "Replace Theme", f'Replace the saved theme "{name}"?') != QMessageBox.StandardButton.Yes:
                return None
        self.saved[name] = theme.CustomTheme(self.base, dict(self.colors))
        self._save(dict(self.saved))
        self._fill_theme_box(name)
        self.delete_button.setEnabled(True)
        return name

    def delete_theme(self) -> None:
        name = self.selected()
        if name is None:
            return
        if QMessageBox.question(self, "Delete Theme", f'Delete the saved theme "{name}"?') \
                != QMessageBox.StandardButton.Yes:
            return
        del self.saved[name]
        self._save(dict(self.saved))
        self._fill_theme_box(NEW)
        self._load(NEW)

    def accept(self) -> None:
        name = self.save_theme()
        if name is None:
            return
        self.use = name
        theme.preview(None)
        super().accept()

    def reject(self) -> None:
        theme.preview(None)
        super().reject()

    def done(self, result: int) -> None:
        theme.preview(None)
        super().done(result)
