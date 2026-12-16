"""Reading and writing curve text files: FRD (SPL), ZMA (impedance) and mic calibration files.

These are plain text formats with one frequency point per line:

    frequency   magnitude   [phase]

Magnitude is dB for FRD and calibration files and ohms for ZMA files; phase is
in degrees and optional. Different programs add their own header and comment
lines, use tabs, spaces, commas or semicolons between columns, and some use a
decimal comma. The reader accepts all of these. Calibration files from
miniDSP UMIK mics start with a line like

    "Sens Factor =-1.378dB, SERNO: 7000001"

which is kept as the mic's sensitivity.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from spinscan import __version__
from spinscan.curves import IMPEDANCE, KIND_LABELS, MIC_CAL, SPL, Curve

CURVE_FILE_FILTER = "Curve files (*.frd *.zma *.txt *.cal *.csv);;All files (*)"
_SENSITIVITY = re.compile(r"sens\s*factor\s*=\s*([-+]?\d+(?:[.,]\d+)?)\s*db", re.IGNORECASE)
_SERIAL = re.compile(r"serno\s*:\s*([\w-]+)", re.IGNORECASE)
_DECIMAL_COMMA = re.compile(r"\d,\d")


class CurveFileError(Exception):
    """A curve file could not be read or written. The message is meant for the user."""


def _split_fields(line: str) -> list[str]:
    """Split one data line into its fields, handling the separators different programs use."""
    if ";" in line:  # semicolons separate columns, so any comma is a decimal comma
        return [p.strip().replace(",", ".") for p in line.split(";") if p.strip()]
    tokens = line.split()
    if len(tokens) >= 2:
        if any(_DECIMAL_COMMA.search(t) for t in tokens) and not any("." in t for t in tokens):
            return [t.replace(",", ".") for t in tokens]  # "20,5  85,3" style
        return [p for t in tokens for p in t.split(",") if p]  # "20, 85.3, -12" style
    return [p.strip() for p in line.split(",") if p.strip()]  # "20,85.3,-12" style


def _leading_numbers(line: str) -> list[float]:
    """The numbers at the start of a line. Stops at the first field that is not a number."""
    numbers = []
    for text in _split_fields(line):
        try:
            numbers.append(float(text))
        except ValueError:
            break
    return numbers


def decode_text(data: bytes) -> str:
    """Text from a file written by any Windows program: UTF-16, UTF-8, or an older 8-bit encoding."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")  # older Windows programs; never fails


def parse_curve_text(text: str, kind: str | None = None, name: str = "Curve", source: str = "") -> Curve:
    """Turn the text of a curve file into a Curve.

    kind is SPL, IMPEDANCE or MIC_CAL. If None, a file with a mic sensitivity
    header is treated as a mic calibration and anything else as SPL.
    """
    rows: list[list[float]] = []
    meta: dict = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if (match := _SENSITIVITY.search(line)) is not None:
            meta["sensitivity_db"] = float(match.group(1).replace(",", "."))
            if (serial := _SERIAL.search(line)) is not None:
                meta["serial"] = serial.group(1)
            continue
        numbers = _leading_numbers(line)
        if len(numbers) >= 2:  # anything else is a header or comment line
            rows.append(numbers[:3])

    if kind is None:
        kind = MIC_CAL if "sensitivity_db" in meta else SPL
    if len(rows) < 2:
        raise CurveFileError(f"No {KIND_LABELS[kind]} data found in {source or name}.")

    has_phase = all(len(r) == 3 for r in rows)
    data = np.array([r[:3] if has_phase else r[:2] for r in rows])
    data = data[np.all(np.isfinite(data), axis=1) & (data[:, 0] > 0)]
    data = data[np.argsort(data[:, 0], kind="stable")]
    _, first = np.unique(data[:, 0], return_index=True)  # drop repeated frequencies
    data = data[first]
    if len(data) < 2:
        raise CurveFileError(f"{source or name} has fewer than 2 usable data points.")

    return Curve(
        name=name,
        kind=kind,
        freq=data[:, 0],
        mag=data[:, 1],
        phase=data[:, 2] if has_phase else None,
        source=source,
        meta=meta,
    )


def guess_kind(path: Path) -> str | None:
    """SPL for .frd, impedance for .zma, otherwise decide from the file contents."""
    suffix = path.suffix.lower()
    if suffix == ".frd":
        return SPL
    if suffix == ".zma":
        return IMPEDANCE
    return None


def read_curve_file(path: str | Path, kind: str | None = None) -> Curve:
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise CurveFileError(f"Could not open {path}: {exc.strerror or exc}") from exc
    return parse_curve_text(decode_text(data), kind or guess_kind(path), name=path.stem, source=str(path))


def format_curve_text(curve: Curve, note: str = "") -> str:
    """The curve as text in the usual FRD / ZMA layout, readable by other programs."""
    lines = []
    if curve.kind == MIC_CAL and "sensitivity_db" in curve.meta:
        header = f"Sens Factor ={curve.meta['sensitivity_db']:g}dB"
        if "serial" in curve.meta:
            header += f", SERNO: {curve.meta['serial']}"
        lines.append(f'"{header}"')
    lines.append(f"* Exported by SpinScan {__version__}")
    lines.append(f"* Name: {curve.name}")
    if note:
        lines.append(f"* {note}")
    unit = "Impedance(ohm)" if curve.kind == IMPEDANCE else "SPL(dB)"
    lines.append(f"* Freq(Hz) {unit}" + (" Phase(deg)" if curve.phase is not None else ""))
    for i in range(curve.freq.size):
        row = f"{curve.freq[i]:.10g} {curve.mag[i]:.10g}"
        if curve.phase is not None:
            row += f" {curve.phase[i]:.10g}"
        lines.append(row)
    return "\n".join(lines) + "\n"


def write_curve_file(curve: Curve, path: str | Path, note: str = "") -> None:
    path = Path(path)
    try:
        path.write_text(format_curve_text(curve, note), encoding="utf-8")
    except OSError as exc:
        raise CurveFileError(f"Could not save {path}: {exc.strerror or exc}") from exc


def default_extension(curve: Curve) -> str:
    return {SPL: ".frd", IMPEDANCE: ".zma", MIC_CAL: ".txt"}[curve.kind]
