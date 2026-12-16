"""Pieces shared by the editing panels: typed numbers with units, field descriptions by attribute
path and status lines (the generic part of Speaker Design Suite's editing.py)."""

from __future__ import annotations

import html
import math
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget

from spinscan import icons, theme
from spinscan.units import parse_length

NUMBER_WIDTH = 80
FEET_HINT = " You can also type feet or inches, for example 13 ft or 8 in."

# How a typed number is checked.
POSITIVE = "positive"  # greater than zero
ZERO_OR_MORE = "zero or more"
COUNT = "count"  # a whole number, 1 or more
OPTIONAL = "optional"  # empty means not set (None), otherwise greater than zero
OPTIONAL_DISTANCE = "optional distance"  # empty means not set (None), otherwise zero or more
ANY = "any"  # any number, for example an offset that can go either way
OPTIONAL_ANY = "optional any"  # empty means not set (None), otherwise any number
_NEEDS = {
    POSITIVE: "a number greater than zero",
    ZERO_OR_MORE: "zero or a positive number",
    COUNT: "a whole number, 1 or more",
    OPTIONAL: "a number greater than zero, or empty",
    OPTIONAL_DISTANCE: "zero or a positive distance, or empty",
    ANY: "a number",
    OPTIONAL_ANY: "a number, or empty",
}


@dataclass(frozen=True)
class NumberSpec:
    path: str  # where the value lives, for example "box.port.diameter"
    label: str
    unit: str
    scale: float = 1.0  # stored (SI) value = shown value * scale
    rule: str = POSITIVE
    tooltip: str = ""
    length: bool = False  # also accepts typed feet, inches, m, cm or mm ("13 ft", '8"')
    placeholder: str = ""  # shown in grey when empty (optional values)


@dataclass(frozen=True)
class ChoiceSpec:
    path: str
    label: str
    options: tuple[tuple[str, object], ...]  # (shown text, stored value)
    tooltip: str = ""


def format_number(value: float) -> str:
    """A value for an input box: up to 4 significant figures, never as an exponent."""
    if value == 0:
        return "0"
    if abs(value) >= 1000:
        return f"{value:.0f}"
    text = f"{value:.4g}"
    if "e" in text:
        text = f"{value:.8f}".rstrip("0").rstrip(".")
    return text


def parse_number(text: str) -> float | None:
    """A typed number ("," also works as the decimal mark). Empty gives None. Raises ValueError."""
    text = text.strip().replace(",", ".")
    if not text:
        return None
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text)
    return value


def read_spec_value(spec: NumberSpec, text: str) -> float | int | None:
    """The value to store for what was typed into a NumberSpec's box (SI, or an int for counts).
    Raises ValueError with a message for the user."""
    try:
        if spec.length and text.strip():
            value = parse_length(text, spec.unit) / spec.scale  # in the shown unit, like a plain number
        else:
            value = parse_number(text)
    except ValueError:
        value = math.nan
    if value is None:
        if spec.rule not in (OPTIONAL, OPTIONAL_DISTANCE, OPTIONAL_ANY):
            raise ValueError(f"{spec.label} needs a value.")
        return None
    ok = {
        POSITIVE: value > 0,
        ZERO_OR_MORE: value >= 0,
        COUNT: value >= 1 and value == int(value),
        OPTIONAL: value > 0,
        OPTIONAL_DISTANCE: value >= 0,
        ANY: math.isfinite(value),
        OPTIONAL_ANY: math.isfinite(value),
    }[spec.rule]
    if not ok:
        raise ValueError(f"{spec.label} must be {_NEEDS[spec.rule]}." + (FEET_HINT if spec.length else ""))
    return int(value) if spec.rule == COUNT else value * spec.scale


def spec_text(spec: NumberSpec, value: float | None) -> str:
    """A stored value as shown in its box."""
    if value is None:
        return ""
    if spec.rule == COUNT:
        return str(int(value))
    return format_number(value / spec.scale)


def get_path(obj: object, path: str) -> object:
    for name in path.split("."):
        obj = getattr(obj, name)
    return obj


def set_path(obj: object, path: str, value: object) -> None:
    *parents, last = path.split(".")
    for name in parents:
        obj = getattr(obj, name)
    setattr(obj, last, value)


def tool_button(text: str, icon_name: str, tooltip: str) -> QToolButton:
    button = QToolButton()
    button.setText(" " + text)  # Qt leaves almost no gap between a small icon and its text
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    button.setToolTip(tooltip)
    icons.set_icon(button, icon_name)
    return button


def with_unit(widget: QWidget, unit: str) -> QWidget:
    """An input box with its unit after it."""
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    layout.addWidget(widget)
    if unit:
        layout.addWidget(QLabel(unit))
    layout.addStretch()
    return row


def rich(text: str) -> str:
    """Text for a rich-text label: < > & escaped (apostrophes and quotes need no escaping there)."""
    return html.escape(text, quote=False)


def status_line(status: str, text: str, prefix: str = "") -> str:
    """One line with a colored dot and a word, so the meaning never depends on color alone."""
    color = getattr(theme.current(), status)
    return f'<span style="color:{color}">&#9679;</span>&nbsp;{rich(prefix + text)}'


def unique_name(base: str, taken: set[str]) -> str:
    """base, or base followed by the first free number: "Design copy 2"."""
    if base not in taken:
        return base
    number = 2
    while f"{base} {number}" in taken:
        number += 1
    return f"{base} {number}"
