"""A small pop-up panel for typing a plot's frequency and level range.

Opened from a plot's Axes button or its right-click menu. Frequencies can be
typed as 20, 500 Hz, 1.5k or 20 kHz; levels as plain numbers (the unit is
optional). Enter applies, Esc closes.
"""

from __future__ import annotations

import html
from typing import Protocol

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from spinscan import theme
from spinscan.ui.panels import heading
from spinscan.units import format_frequency, format_level, parse_frequency, parse_level

AUDIO_BAND_HZ = (20.0, 20000.0)
LOWEST_HZ, HIGHEST_HZ = 1.0, 200000.0


class LimitsTarget(Protocol):
    """What the panel needs from a plot."""

    y_name: str
    y_unit: str

    def limits(self) -> tuple[float, float, float, float]: ...
    def set_limits(self, f_low: float, f_high: float, y_low: float, y_high: float) -> None: ...
    def fit(self) -> None: ...


class AxisLimitsPanel(QFrame):
    def __init__(self, plot: LimitsTarget, parent: QWidget | None = None) -> None:
        super().__init__(parent or plot, Qt.WindowType.Popup)
        self.plot = plot
        self.setObjectName("Popup")

        self.f_low, self.f_high, self.y_low, self.y_high = (QLineEdit() for _ in range(4))
        for edit in (self.f_low, self.f_high, self.y_low, self.y_high):
            edit.setFixedWidth(96)
            edit.returnPressed.connect(self.apply)
        self.message = QLabel()  # why the typed range cannot be used
        self.message.setTextFormat(Qt.TextFormat.RichText)
        self.message.setWordWrap(True)
        self.message.hide()

        # The vertical axis can change what it shows (the enclosure results plot), so load() relabels it.
        self.y_name_label, self.y_unit_label = QLabel(plot.y_name), QLabel(plot.y_unit)
        fields = QGridLayout()
        fields.setHorizontalSpacing(8)
        fields.setVerticalSpacing(6)
        for row, (name, low, high, unit) in enumerate(
            ((QLabel("Frequency"), self.f_low, self.f_high, QLabel("Hz")),
             (self.y_name_label, self.y_low, self.y_high, self.y_unit_label))
        ):
            fields.addWidget(name, row, 0)
            fields.addWidget(low, row, 1)
            fields.addWidget(QLabel("to"), row, 2)
            fields.addWidget(high, row, 3)
            fields.addWidget(unit, row, 4)

        self.audio_band_button = QPushButton("20 Hz to 20 kHz")
        self.fit_button = QPushButton("Fit to Curves")
        self.apply_button = QPushButton("Apply")
        self.apply_button.setDefault(True)
        buttons = QHBoxLayout()
        buttons.addWidget(self.audio_band_button)
        buttons.addWidget(self.fit_button)
        buttons.addStretch()
        buttons.addWidget(self.apply_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(heading("Axis Limits"))
        layout.addLayout(fields)
        layout.addWidget(self.message)
        layout.addLayout(buttons)

        self.audio_band_button.clicked.connect(self.use_audio_band)
        self.fit_button.clicked.connect(self.fit)
        self.apply_button.clicked.connect(self.apply)

    def load(self) -> None:
        """Fill the boxes with the range the plot shows now."""
        f_low, f_high, y_low, y_high = self.plot.limits()
        self.y_name_label.setText(self.plot.y_name)
        self.y_unit_label.setText(self.plot.y_unit)
        self.f_low.setText(format_frequency(f_low))
        self.f_high.setText(format_frequency(f_high))
        self.y_low.setText(format_level(y_low))
        self.y_high.setText(format_level(y_high))
        self.message.hide()

    def show_at(self, global_pos: QPoint) -> None:
        self.load()
        self.adjustSize()
        self.move(global_pos)
        self.show()
        self.f_low.setFocus()
        self.f_low.selectAll()

    def values(self) -> tuple[float, float, float, float]:
        """The typed range. Raises ValueError with a message for the user if it cannot be used."""
        f_low, f_high = parse_frequency(self.f_low.text()), parse_frequency(self.f_high.text())
        y_low, y_high = parse_level(self.y_low.text()), parse_level(self.y_high.text())
        if not (LOWEST_HZ <= f_low <= HIGHEST_HZ and LOWEST_HZ <= f_high <= HIGHEST_HZ):
            raise ValueError("Frequencies must be between 1 Hz and 200 kHz.")
        if f_low >= f_high:
            raise ValueError("The first frequency must be lower than the second.")
        if y_low >= y_high:
            raise ValueError(f"The first {self.plot.y_name.lower()} value must be lower than the second.")
        return f_low, f_high, y_low, y_high

    def apply(self) -> bool:
        try:
            limits = self.values()
        except ValueError as exc:
            # Red dot plus normal text color: readable in both themes, meaning not by color alone.
            dot = f'<span style="color:{theme.current().critical}">&#9679;</span>'
            self.message.setText(f"{dot}&nbsp;{html.escape(str(exc))}")
            self.message.show()
            self.adjustSize()
            return False
        self.plot.set_limits(*limits)
        self.close()
        return True

    def use_audio_band(self) -> None:
        """Set the frequency range to 20 Hz to 20 kHz, keeping the typed level range."""
        self.f_low.setText(format_frequency(AUDIO_BAND_HZ[0]))
        self.f_high.setText(format_frequency(AUDIO_BAND_HZ[1]))
        self.apply()

    def fit(self) -> None:
        self.plot.fit()
        self.close()
