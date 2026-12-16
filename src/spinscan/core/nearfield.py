"""Low-frequency completion: near-field measurements scaled, summed and merged with gated far-field data.

Keele (1974), "Low-Frequency Loudspeaker Assessment by Nearfield Sound-Pressure Measurement", JAES:
for a piston of radius a, the pressure measured very close to the centre of the cone has the shape of
the half-space far-field response at distance r, scaled by a / (2 r), while k a < 1:

    |p_far(r)| = |p_near| * a / (2 r),    valid below f = c / (pi D)

Several sources (woofer, ports, passive radiators) add as complex responses, each weighted by its own
radius (Keele's factor) so that their relative levels are right:

    p_sum = sum_i (a_i / a_ref) * p_near_i * exp(-j w delay_i)

The sum is a half-space (infinite baffle) response; `spinscan.core.diffraction` turns it into the
response of the real cabinet in free space at each angle. `merge` then splices it under the gated
far-field data, matching level (and delay, so the phase joins) over the overlap band.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

C = 343.0


@dataclass(frozen=True)
class Source:
    """One near-field measurement: its complex response on `freq`, and the radiator's size."""

    response: np.ndarray  # complex, on the shared grid
    diameter: float  # m, effective (cone: from Sd; port: inner diameter or equivalent)
    delay: float = 0.0  # s, extra path to the listening position (for example a rear port)
    count: int = 1  # identical sources measured once and counted


def keele_scale(diameter: float, distance: float) -> float:
    """Pressure factor from near-field to far-field at `distance`: a / (2 r)."""
    return (diameter / 2) / (2 * distance)


def upper_limit(diameter: float) -> float:
    """Highest frequency where the near-field rule holds, k a = 1, f = c / (pi D)."""
    return C / (np.pi * diameter)


def sum_sources(freq: np.ndarray, sources: list[Source], reference_diameter: float | None = None) -> np.ndarray:
    """Complex sum of near-field sources, each weighted by its radius against the reference's."""
    if not sources:
        raise ValueError("No near-field sources to sum.")
    ref = reference_diameter or sources[0].diameter
    w = 2 * np.pi * np.asarray(freq, dtype=float)
    total = np.zeros(len(freq), dtype=complex)
    for s in sources:
        total += s.count * (s.diameter / ref) * s.response * np.exp(-1j * w * s.delay)
    return total


@dataclass
class MergeResult:
    response: np.ndarray  # complex, merged
    level_offset_db: float  # applied to the near-field part
    delay: float  # s, applied to the near-field part so its phase joins the far-field's
    transition: float  # Hz
    overlap_error_db: float  # rms level difference over the overlap after the fit


def merge(freq: np.ndarray, far: np.ndarray, near: np.ndarray, f_low: float, f_high: float,
          transition: float | None = None, blend_octaves: float = 0.5, fit_delay: bool = True,
          level_offset_db: float | None = None, delay: float | None = None) -> MergeResult:
    """Splice `near` (low end) under `far` (gated) on the shared grid `freq`.

    - The far-field data is never moved. The near-field part gets a level offset by least squares on
      dB over the overlap f_low..f_high, and (optionally) a pure delay fitted to the phase difference
      there, so magnitude and phase both join.
    - The transition is the geometric middle of the overlap unless given; the blend is a raised
      cosine across `blend_octaves` centred on it, applied to the complex responses.
    - `level_offset_db` and `delay`, when given, are used as they are instead of fitted (a set of
      angles shares the fit made on axis, since the near-field measurement does not change with angle).
    """
    freq = np.asarray(freq, dtype=float)
    sel = (freq >= f_low) & (freq <= f_high)
    if sel.sum() < 3:
        raise ValueError("The overlap band holds too few points to fit the merge.")
    far_db = 20 * np.log10(np.maximum(np.abs(far), 1e-12))
    near_db = 20 * np.log10(np.maximum(np.abs(near), 1e-12))
    offset = float(np.mean(far_db[sel] - near_db[sel])) if level_offset_db is None else float(level_offset_db)
    near_adj = near * 10 ** (offset / 20)
    if delay is not None:
        near_adj = near_adj * np.exp(-1j * 2 * np.pi * freq * delay)
    elif fit_delay:
        dphi = np.unwrap(np.angle(far[sel] / near_adj[sel]))
        w = 2 * np.pi * freq[sel]
        # phase difference = -w * delay + const: least squares slope
        slope, _ = np.polyfit(w, dphi, 1)
        delay = float(-slope)
        near_adj = near_adj * np.exp(-1j * 2 * np.pi * freq * delay)
    ft = transition or float(np.sqrt(f_low * f_high))
    half = blend_octaves / 2
    x = np.log2(freq / ft) / half  # -1..1 across the blend
    blend = np.clip(0.5 + 0.5 * np.sin(np.clip(x, -1, 1) * np.pi / 2), 0, 1)  # 0 = near, 1 = far
    merged = (1 - blend) * near_adj + blend * far
    err = float(np.sqrt(np.mean((far_db[sel] - 20 * np.log10(np.maximum(np.abs(near_adj[sel]), 1e-12))) ** 2)))
    return MergeResult(merged, offset, float(delay or 0.0), ft, err)
