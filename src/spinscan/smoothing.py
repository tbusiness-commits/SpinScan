"""Fractional-octave smoothing (SPEC B2: 1/n octave, n = 1 to 48, and variable smoothing).

The aim is to match REW's smoothing, from REW's published help (Graph menu,
Smoothing) and statements by its author, so that native results can be
compared with REW measurements (SPEC B7). No REW code is used.

Definition used here: the smoothed value at frequency f is a weighted average
of the response around f on a log frequency axis, with bell-shaped (Gaussian)
weights, as REW's help describes. For "1/n octave" the bell has the same
spread (standard deviation) as a Gaussian that is 1/n octave wide at half its
height. The bell is built from four passes of a moving average over log
frequency, a standard way to approximate a Gaussian (REW uses repeated passes
of first order filters for the same purpose); it is about 6% wider at half
height than a true Gaussian with the same spread, with slightly shorter tails.
Working over log frequency means every octave counts equally no matter how
densely the data is sampled, which matters for measured data with far more
points per octave at high frequencies.

What is averaged depends on the data:
  - dB curves (SPL, mic calibration): energy, 10^(dB/10), then back to dB.
    REW's author describes smoothing as averaging energy; see also
    Hatziantoniou and Mourjopoulos, "Generalized Fractional-Octave Smoothing
    of Audio and Acoustic Responses", JAES 48(4), 2000.
  - impedance: the magnitude in ohms.
  - phase: the unwrapped phase in degrees.

Variable smoothing is REW's definition: 1/48 octave below 100 Hz, 1/6 octave
at 1 kHz, 1/3 octave above 10 kHz, changing steadily in between.

Two details are not published by REW and are assumptions, each kept in one
constant so they can be tuned against REW exports of the same measurement:
  - which width of the bell "1/n octave" means (GAUSSIAN_SIGMA_PER_WIDTH),
  - how the variable width changes between its anchor points
    (here linearly against log frequency, see window_widths).

Near the ends of the data each pass shrinks symmetrically, so the average
stays centred on f (a straight line on a log frequency axis is left unchanged).
"""

from __future__ import annotations

import math

import numpy as np

from spinscan.curves import Curve, wrap_phase

VARIABLE = "var"
# (frequency Hz, window width in octaves) anchor points for variable smoothing, as published by REW.
VARIABLE_ANCHORS = ((100.0, 1 / 48), (1000.0, 1 / 6), (10000.0, 1 / 3))
# Gaussian standard deviation per octave of smoothing width. 1 / (2 sqrt(2 ln 2)) = 0.4247
# makes the bell's full width at half height equal the octave fraction. Assumed; see module notes.
GAUSSIAN_SIGMA_PER_WIDTH = 1 / (2 * math.sqrt(2 * math.log(2)))
# Moving-average passes that make up the Gaussian. Four is already very close to a true Gaussian.
PASSES = 4

# Settings offered in the user interface: (label, setting).
CHOICES = (
    ("None", None),
    ("1/1 octave", 1),
    ("1/2 octave", 2),
    ("1/3 octave", 3),
    ("1/6 octave", 6),
    ("1/12 octave", 12),
    ("1/24 octave", 24),
    ("1/48 octave", 48),
    ("Variable", VARIABLE),
)

Setting = int | str | None


def label(setting: Setting) -> str:
    if setting is None:
        return "None"
    if setting == VARIABLE:
        return "Variable"
    return f"1/{setting} octave"


def window_widths(freq: np.ndarray, setting: Setting) -> np.ndarray:
    """Smoothing width, in octaves, at each frequency."""
    freq = np.asarray(freq, dtype=float)
    if setting is None:
        return np.zeros_like(freq)
    if setting == VARIABLE:
        anchor_f, anchor_w = zip(*VARIABLE_ANCHORS)
        return np.interp(np.log10(freq), np.log10(anchor_f), anchor_w)
    if isinstance(setting, int) and not isinstance(setting, bool) and 1 <= setting <= 48:
        return np.full_like(freq, 1.0 / setting)
    raise ValueError(f"Unknown smoothing setting: {setting!r}. Use 1 to 48, {VARIABLE!r} or None.")


def pass_width(width_octaves: np.ndarray | float) -> np.ndarray | float:
    """Width of each moving-average pass, in octaves.

    One moving average of width w has variance w^2 / 12; PASSES of them add up
    to the variance of the target Gaussian, sigma^2.
    """
    sigma = np.asarray(width_octaves) * GAUSSIAN_SIGMA_PER_WIDTH
    return sigma * math.sqrt(12 / PASSES)


def _box_average(x: np.ndarray, y: np.ndarray, half_widths: np.ndarray) -> np.ndarray:
    """Average of y (linearly interpolated between points) over [x - h, x + h] at each point.

    Uses the running integral of y, so the cost is the same for any window width.
    """
    # Shrink the window near the ends so it stays centred on each point.
    half = np.minimum(half_widths, np.minimum(x - x[0], x[-1] - x))
    lo, hi = x - half, x + half

    steps = np.diff(x)
    running = np.concatenate(([0.0], np.cumsum(steps * (y[1:] + y[:-1]) / 2)))
    slopes = np.diff(y) / steps

    def integral_up_to(xq: np.ndarray) -> np.ndarray:
        k = np.clip(np.searchsorted(x, xq, side="right") - 1, 0, x.size - 2)
        dx = xq - x[k]
        y_at = y[k] + slopes[k] * dx
        return running[k] + dx * (y[k] + y_at) / 2

    out = y.copy()
    wide = half > 0
    out[wide] = (integral_up_to(hi[wide]) - integral_up_to(lo[wide])) / (hi[wide] - lo[wide])
    return out


def _gaussian_average(x: np.ndarray, y: np.ndarray, widths: np.ndarray) -> np.ndarray:
    half = pass_width(widths) / 2
    for _ in range(PASSES):
        y = _box_average(x, y, half)
    return y


def smooth(freq: np.ndarray, values: np.ndarray, setting: Setting, domain: str = "db") -> np.ndarray:
    """Smooth one set of values. domain is "db" (energy average), "linear" or "phase" (degrees)."""
    freq = np.asarray(freq, dtype=float)
    values = np.asarray(values, dtype=float)
    widths = window_widths(freq, setting)
    if setting is None or freq.size < 2:
        return values.copy()
    x = np.log2(freq)
    if domain == "db":
        peak = values.max()  # work relative to the peak to keep the numbers well scaled
        power = 10.0 ** ((values - peak) / 10.0)
        return 10.0 * np.log10(_gaussian_average(x, power, widths)) + peak
    if domain == "linear":
        return _gaussian_average(x, values, widths)
    if domain == "phase":
        unwrapped = np.rad2deg(np.unwrap(np.deg2rad(values)))
        return wrap_phase(_gaussian_average(x, unwrapped, widths))
    raise ValueError(f"Unknown smoothing domain: {domain!r}")


def smooth_curve(curve: Curve, setting: Setting) -> Curve:
    """A smoothed copy of a curve (the original is not changed)."""
    if setting is None:
        return curve.copy()
    mag = smooth(curve.freq, curve.mag, setting, "db" if curve.is_db else "linear")
    phase = None if curve.phase is None else smooth(curve.freq, curve.phase, setting, "phase")
    return curve.copy(mag=mag, phase=phase)
