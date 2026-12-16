"""Showing and reading numbers with speaker-design units (SPEC Section 3: SI inside, common units on screen)."""

from __future__ import annotations

import re

_NUMBER = r"[-+]?(?:\d+(?:[.,]\d*)?|[.,]\d+)"
_FREQUENCY = re.compile(rf"^\s*({_NUMBER})\s*(k)?\s*(?:hz)?\s*$", re.IGNORECASE)
_LEVEL = re.compile(rf"^\s*({_NUMBER})\s*(?:db|ohms?|Ω)?\s*$", re.IGNORECASE)


def parse_frequency(text: str) -> float:
    """A typed frequency in Hz: "20", "500 Hz", "1.5k", "1,5 kHz" or "20000". Raises ValueError."""
    match = _FREQUENCY.match(text)
    if match is None:
        raise ValueError(f'"{text}" is not a frequency. Type for example 20, 500 Hz or 1.5k.')
    value = float(match.group(1).replace(",", "."))
    return value * 1000 if match.group(2) else value


def parse_level(text: str) -> float:
    """A typed level: "95", "-10 dB" or "40 ohm" (the unit is optional). Raises ValueError."""
    match = _LEVEL.match(text)
    if match is None:
        raise ValueError(f'"{text}" is not a number. Type for example 95 or -10.')
    return float(match.group(1).replace(",", "."))


_LENGTH = re.compile(rf"^\s*({_NUMBER})\s*(m|cm|mm|ft|feet|foot|'|in|inch|inches|\")?\s*$", re.IGNORECASE)
_METERS_PER = {"m": 1.0, "cm": 0.01, "mm": 0.001, "ft": 0.3048, "feet": 0.3048, "foot": 0.3048, "'": 0.3048,
               "in": 0.0254, "inch": 0.0254, "inches": 0.0254, '"': 0.0254}


def parse_length(text: str, default_unit: str = "m") -> float:
    """A typed length in meters: "4.2" (in default_unit), "13 ft", "13'", "8 in", '8"', "20 cm". Raises ValueError."""
    match = _LENGTH.match(text)
    if match is None:
        raise ValueError(f'"{text}" is not a length. Type for example 4.2, 13 ft or 8 in.')
    unit = (match.group(2) or default_unit).lower()
    return float(match.group(1).replace(",", ".")) * _METERS_PER[unit]


def format_level(value: float) -> str:
    """A level for an input box: whole numbers without decimals, otherwise one decimal."""
    rounded = round(value, 1)
    return f"{rounded:g}" if rounded != int(rounded) else str(int(rounded))


def format_frequency(hz: float, short: bool = False) -> str:
    """Frequency to 3 significant figures: 1250 -> "1.25 kHz", 85 -> "85 Hz".

    short=True drops the unit for axis labels: "1.25k", "85".
    """
    rounded = float(f"{hz:.3g}")
    if rounded >= 1000:
        text = f"{rounded / 1000:g}"
        return f"{text}k" if short else f"{text} kHz"
    text = f"{rounded:g}"
    return text if short else f"{text} Hz"


# ----- crossover part values -----

PART_DEFAULT_UNIT = {"R": (1.0, "Ω"), "L": (1e-3, "mH"), "C": (1e-6, "µF")}  # what a plain number means
_PREFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3}
_PART_UNIT_WORDS = {"R": r"(?:ohms?|Ω|r)", "L": r"h", "C": r"f"}
_PART_EXAMPLES = {"R": "4.7, 4.7 ohm or 0.33", "L": "1.8 (mH), 1.8 mH or 820 uH", "C": "22 (µF), 22 uF or 470 nF"}


def parse_part_value(text: str, kind: str) -> float:
    """A typed part value in ohm, H or F. A plain number is in ohm, mH or µF (as crossover parts are
    usually quoted); a prefix (p, n, u or µ, m, k) and the unit are optional. Raises ValueError."""
    pattern = rf"^\s*({_NUMBER})\s*([pnuµμmk])?\s*{_PART_UNIT_WORDS[kind]}?\s*$"
    match = re.match(pattern, text, re.IGNORECASE)
    if match is None:
        raise ValueError(f'"{text}" is not a value. Type for example {_PART_EXAMPLES[kind]}.')
    number = float(match.group(1).replace(",", "."))
    prefix = match.group(2)
    if prefix is None:
        unit_word = re.search(_PART_UNIT_WORDS[kind] + r"\s*$", text, re.IGNORECASE)
        scale = 1.0 if unit_word and kind != "R" else PART_DEFAULT_UNIT[kind][0]
    else:
        scale = _PREFIX[prefix if prefix in _PREFIX else prefix.lower()]
    return float(f"{number * scale:.12g}")  # 1.8 mH is 0.0018, not 0.0018000000000000002


_SHOWN_PREFIX = {  # the first prefix whose threshold the value reaches
    "R": ((1e3, "k"), (0.0, "")),
    "L": ((1.0, ""), (1e-4, "m"), (0.0, "µ")),  # mH down to 0.1 mH, as crossover coils are quoted
    "C": ((1e-7, "µ"), (0.0, "n")),  # µF down to 0.1 µF
}
_SCALE = {"": 1.0, "k": 1e3, "m": 1e-3, "µ": 1e-6, "n": 1e-9}


def format_part_value(value: float, kind: str, digits: int = 3) -> str:
    """A part value with a sensible prefix: "4.7 Ω", "1.8 mH", "82 µH", "22 µF", "47 nF"."""
    unit = {"R": "Ω", "L": "H", "C": "F"}[kind]
    for threshold, prefix in _SHOWN_PREFIX[kind]:
        if abs(value) >= threshold:
            number = float(f"{value / _SCALE[prefix]:.{digits}g}")
            return f"{number:g} {prefix}{unit}"
    raise AssertionError("unreachable")  # the last threshold is zero
