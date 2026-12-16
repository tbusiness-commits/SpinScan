"""Minimum phase from a magnitude response (for FRD files without phase, SPEC C1).

A driver on a baffle is close to a minimum-phase system: its phase follows from its magnitude. Bode's
gain-phase relation gives it directly on a log frequency axis:

    phase(w0) = (1 / pi) * integral of  dA/du * ln(coth(|u| / 2))  du,   u = ln(w / w0),  A = ln|H|

The magnitude is taken as straight lines between the points (in dB against log frequency, as everywhere
else in the program) and as a constant slope beyond the measured range. Then the integral is exact,
segment by segment, with the antiderivative of the kernel (a dilogarithm, Li2):

    G(v) = pi^2 / 4 - Li2(e^-v) + Li2(-e^-v)  for v >= 0,   G(-v) = -G(v),   G(infinity) = pi^2 / 4

so a constant slope of n x 6 dB per octave gives n x 90 degrees, as it must.

The slopes beyond the ends ("tails") matter near the ends of the data. By default they are fitted to
the last half octave at each end, then limited: below the data the response may only fall (by up to
48 dB per octave), above it only fall or stay flat. They can also be given.

Not covered, by definition: a delay, and any other excess phase. Put the acoustic center offsets in
the summing (spinscan.summing) instead.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.special import spence

DB_PER_OCTAVE_AT_SLOPE_1 = 20 * math.log10(2)  # |H| rising in proportion to f: 6.02 dB per octave
NEPER_PER_DB = math.log(10) / 20  # ln|H| from dB
MAX_TAIL_SLOPE = 48.0  # dB per octave
TAIL_FIT_OCTAVES = 0.5
GRID_PER_OCTAVE = 96  # the data is resampled to this when it is finer, to keep the work bounded
_QUARTER_PI2 = math.pi**2 / 4


def _li2(x: np.ndarray) -> np.ndarray:
    return spence(1 - x)


def _kernel_integral(v: np.ndarray) -> np.ndarray:
    """G(v): the integral of ln(coth(|t| / 2)) from 0 to v."""
    e = np.exp(-np.abs(v))
    g = _QUARTER_PI2 - _li2(e) + _li2(-e)
    return np.sign(v) * g


def tail_slopes(freq: np.ndarray, mag_db: np.ndarray, low_range: tuple[float, float] = (0.0, MAX_TAIL_SLOPE),
                high_range: tuple[float, float] = (-MAX_TAIL_SLOPE, 0.0)) -> tuple[float, float]:
    """Slopes (dB per octave) fitted to the last half octave at each end, limited to these ranges (by
    default as described above, for a driver's response)."""
    f = np.asarray(freq, dtype=float)
    m = np.asarray(mag_db, dtype=float)
    x = np.log2(f)

    def fit(mask: np.ndarray) -> float:
        if mask.sum() < 2:
            return 0.0
        return float(np.polyfit(x[mask], m[mask], 1)[0])

    low_mask = x <= x[0] + TAIL_FIT_OCTAVES
    high_mask = x >= x[-1] - TAIL_FIT_OCTAVES
    if low_mask.sum() < 3:
        low_mask[: min(3, f.size)] = True
    if high_mask.sum() < 3:
        high_mask[-min(3, f.size):] = True
    low = min(max(fit(low_mask), low_range[0]), low_range[1])
    high = min(max(fit(high_mask), high_range[0]), high_range[1])
    return low, high


def _prepare(freq: np.ndarray, mag_db: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(frequencies, dB) sorted and cleaned, possibly thinned to GRID_PER_OCTAVE; and the cleaned
    frequencies before thinning."""
    f = np.asarray(freq, dtype=float)
    m = np.asarray(mag_db, dtype=float)
    keep = np.isfinite(f) & np.isfinite(m) & (f > 0)
    f, m = f[keep], m[keep]
    order = np.argsort(f, kind="stable")
    f, m = f[order], m[order]
    f, first = np.unique(f, return_index=True)
    m = m[first]
    if f.size < 2:
        raise ValueError("Minimum phase needs a magnitude at two or more frequencies.")
    cleaned = f
    octaves = math.log2(f[-1] / f[0])
    if f.size > GRID_PER_OCTAVE * octaves + 1:
        grid = np.geomspace(f[0], f[-1], int(math.ceil(GRID_PER_OCTAVE * octaves)) + 1)
        m = np.interp(np.log(grid), np.log(f), m)
        f = grid
    return f, m, cleaned


def minimum_phase(freq: np.ndarray, mag_db: np.ndarray, low_slope: float | None = None,
                  high_slope: float | None = None, out_freq: np.ndarray | None = None) -> np.ndarray:
    """Minimum phase in degrees (unwrapped) at out_freq (default: the given frequencies, sorted, with
    any duplicates, zeros and NaN left out).

    low_slope and high_slope are the slopes beyond the data in dB per octave (positive when the
    response rises with frequency); None fits them (see tail_slopes)."""
    f, m, cleaned = _prepare(freq, mag_db)
    fit_low, fit_high = tail_slopes(f, m)
    low = fit_low if low_slope is None else float(low_slope)
    high = fit_high if high_slope is None else float(high_slope)
    u = np.log(f)
    seg_slopes = np.diff(m * NEPER_PER_DB) / np.diff(u)  # d ln|H| / d ln f on each segment
    tails = (low / DB_PER_OCTAVE_AT_SLOPE_1, high / DB_PER_OCTAVE_AT_SLOPE_1)

    def phase_at(u0: np.ndarray) -> np.ndarray:
        g = _kernel_integral(u[None, :] - u0[:, None])  # rows: evaluation points, columns: data points
        total = (g[:, 1:] - g[:, :-1]) @ seg_slopes
        total += tails[0] * (g[:, 0] + _QUARTER_PI2) + tails[1] * (_QUARTER_PI2 - g[:, -1])
        return np.degrees(total / math.pi)

    on_grid = phase_at(u)
    if out_freq is None and cleaned is f:
        return on_grid
    out = np.log(cleaned if out_freq is None else np.asarray(out_freq, dtype=float))
    result = np.interp(out, u, on_grid)
    outside = (out < u[0]) | (out > u[-1])
    if outside.any():
        result[outside] = phase_at(out[outside])  # beyond the data the same formula still holds
    return result
