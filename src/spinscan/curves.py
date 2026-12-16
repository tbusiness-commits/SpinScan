"""Frequency-domain curves: SPL responses, impedance, and mic calibration data.

All curves share the same shape: frequency points in Hz (strictly increasing),
a magnitude value per point, and an optional phase in degrees.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

# Kinds of curve and what their magnitude means.
SPL = "spl"  # sound pressure level, dB
IMPEDANCE = "impedance"  # electrical impedance magnitude, ohms
MIC_CAL = "mic_cal"  # microphone calibration deviation, dB
CURVE_KINDS = (SPL, IMPEDANCE, MIC_CAL)
KIND_LABELS = {SPL: "SPL", IMPEDANCE: "Impedance", MIC_CAL: "Mic calibration"}
KIND_UNITS = {SPL: "dB", IMPEDANCE: "ohm", MIC_CAL: "dB"}


def wrap_phase(degrees: np.ndarray) -> np.ndarray:
    """Wrap phase angles into the range -180 to +180 degrees."""
    return (np.asarray(degrees, dtype=float) + 180.0) % 360.0 - 180.0


@dataclass(eq=False)
class Curve:
    name: str
    kind: str
    freq: np.ndarray  # Hz, strictly increasing, all > 0
    mag: np.ndarray  # dB for SPL and mic calibration, ohms for impedance
    phase: np.ndarray | None = None  # degrees
    color: str = ""
    visible: bool = True
    source: str = ""  # file the data came from, for reference
    meta: dict[str, Any] = field(default_factory=dict)  # for example {"sensitivity_db": -1.378}
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def __post_init__(self) -> None:
        if self.kind not in CURVE_KINDS:
            raise ValueError(f"Unknown curve kind: {self.kind!r}")
        self.freq = np.asarray(self.freq, dtype=float)
        self.mag = np.asarray(self.mag, dtype=float)
        if self.phase is not None:
            self.phase = np.asarray(self.phase, dtype=float)
        arrays = [self.freq, self.mag] + ([self.phase] if self.phase is not None else [])
        if any(a.ndim != 1 or a.shape != self.freq.shape for a in arrays):
            raise ValueError("Frequency, magnitude and phase must be 1-D arrays of the same length.")
        if self.freq.size < 2:
            raise ValueError("A curve needs at least 2 points.")
        if not all(np.all(np.isfinite(a)) for a in arrays):
            raise ValueError("A curve cannot contain missing or infinite values.")
        if self.freq[0] <= 0 or np.any(np.diff(self.freq) <= 0):
            raise ValueError("Frequencies must be above 0 Hz and strictly increasing.")

    @property
    def is_db(self) -> bool:
        return self.kind in (SPL, MIC_CAL)

    def copy(self, **changes: Any) -> Curve:
        """An independent copy with a new id, optionally with some fields changed."""
        fields = {
            "freq": self.freq.copy(),
            "mag": self.mag.copy(),
            "phase": None if self.phase is None else self.phase.copy(),
            "meta": dict(self.meta),
            "id": uuid.uuid4().hex,
        }
        fields.update(changes)
        return replace(self, **fields)


def interpolate(curve: Curve, freqs: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    """Magnitude and phase of a curve at other frequencies.

    Interpolates linearly against log frequency, which is how the data is
    usually spaced and viewed. Phase is unwrapped first so that a jump from
    +179 to -179 degrees is treated as a 2 degree step, not a 358 degree one.
    Frequencies outside the curve's range give NaN (no data) rather than a guess.
    """
    x = np.log(curve.freq)
    xi = np.log(np.asarray(freqs, dtype=float))
    mag = np.interp(xi, x, curve.mag, left=np.nan, right=np.nan)
    if curve.phase is None:
        return mag, None
    unwrapped = np.rad2deg(np.unwrap(np.deg2rad(curve.phase)))
    phase = wrap_phase(np.interp(xi, x, unwrapped, left=np.nan, right=np.nan))
    return mag, phase


def difference(a: Curve, b: Curve) -> Curve:
    """Curve A minus curve B in dB, over the frequency range both curves cover."""
    if not (a.is_db and b.is_db):
        raise ValueError("Differences can only be taken between dB curves (SPL or mic calibration).")
    inside = (a.freq >= b.freq[0]) & (a.freq <= b.freq[-1])
    if np.count_nonzero(inside) < 2:
        raise ValueError(f'"{a.name}" and "{b.name}" do not share a frequency range.')
    freq = a.freq[inside]
    b_mag, b_phase = interpolate(b, freq)
    phase = None
    if a.phase is not None and b_phase is not None:
        phase = wrap_phase(a.phase[inside] - b_phase)
    return Curve(name=f"{a.name} minus {b.name}", kind=SPL, freq=freq, mag=a.mag[inside] - b_mag, phase=phase)
