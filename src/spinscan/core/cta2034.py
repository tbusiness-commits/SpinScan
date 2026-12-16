"""ANSI/CTA-2034-A spinorama curves and the Olive preference score, from a measured polar set.

Input: magnitude responses (dB SPL) on one shared frequency grid, keyed by `Point` (plane and CTA angle).
Every composite curve is a power average (mean of squared pressure, back to dB), never a dB average
and never a complex average.

Angle groups and weights:
- Listening window: H0, H+-10, H+-20, H+-30, V+-10.
- Early reflections: the power average, with equal weight, of five bounce curves (spinorama.org's
  reading of the standard, used so results compare with published data):
  floor V-20, -30, -40; ceiling V+40, +50, +60; front wall H0, +-10, +-20, +-30;
  side wall H+-40 to +-80; rear wall H+-90, H180.
- Sound power: all 70 unique directions, each weighted by the area of the sphere it stands for
  (CTA-2034-A Appendix C, Table 7, 10 degree steps), divided by the sum of the weights used.
- Predicted in-room: 0.12 LW + 0.44 ER + 0.44 SP, in squared pressure.
- ERDI = LW - ER, SPDI = LW - SP (both referenced to the listening window, not on axis).

Olive preference score (Olive 2004, AES convention papers 6113 and 6190; US patent 8,311,232), as
spinorama.org computes it:
    score = 12.69 - 2.49 NBD_ON - 2.99 NBD_PIR - 4.31 LFX + 2.32 SM_PIR
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np

from spinscan.core.angles import H, Point, V

# CTA-2034-A Table 7: area weights for 10 degree steps, by absolute angle from the reference axis.
SP_WEIGHTS_10 = {
    0: 0.000604486,
    10: 0.004730189,
    20: 0.008955027,
    30: 0.012387354,
    40: 0.014989611,
    50: 0.016868154,
    60: 0.018165962,
    70: 0.019006744,
    80: 0.019477787,
    90: 0.019629373,
}

LISTENING_WINDOW = [Point(H, a) for a in (0, 10, -10, 20, -20, 30, -30)] + [Point(V, 10), Point(V, -10)]
FLOOR = [Point(V, a) for a in (-20, -30, -40)]
CEILING = [Point(V, a) for a in (40, 50, 60)]
FRONT_WALL = [Point(H, a) for a in (0, 10, -10, 20, -20, 30, -30)]
SIDE_WALL = [Point(H, s * a) for a in (40, 50, 60, 70, 80) for s in (1, -1)]
REAR_WALL = [Point(H, 90), Point(H, -90), Point(H, 180)]
BOUNCES = {
    "Floor bounce": FLOOR,
    "Ceiling bounce": CEILING,
    "Front wall bounce": FRONT_WALL,
    "Side wall bounce": SIDE_WALL,
    "Rear wall bounce": REAR_WALL,
}
PIR_WEIGHTS = (0.12, 0.44, 0.44)  # listening window, early reflections, sound power


def sound_power_points(step: int = 10) -> list[Point]:
    """The 70 unique directions of two 10 degree orbits (V0 and V180 are H0 and H180)."""
    pts = [Point(H, a) for a in range(-180 + step, 181, step)]
    pts += [Point(V, a) for a in range(-180 + step, 181, step) if a not in (0, 180)]
    return pts


def sp_weight(angle: int) -> float:
    a = abs(angle)
    if a > 90:
        a = 180 - a
    return SP_WEIGHTS_10[a]


def _resolve(point: Point, data: Mapping[Point, np.ndarray]) -> np.ndarray | None:
    """The response for a point, using H0 for V0 and H180 for V180 (and the other way round)."""
    if point in data:
        return data[point]
    if point.angle in (0, 180):
        other = Point(V if point.plane == H else H, point.angle)
        return data.get(other)
    return None


def power_average(levels_db: list[np.ndarray], weights: list[float] | None = None) -> np.ndarray:
    """Mean of squared pressure, back to dB. Weighted when weights are given (divided by their sum)."""
    stack = np.vstack([np.asarray(x, dtype=float) for x in levels_db])
    p2 = 10.0 ** (stack / 10.0)
    if weights is None:
        mean = p2.mean(axis=0)
    else:
        w = np.asarray(weights, dtype=float)[:, None]
        mean = (p2 * w).sum(axis=0) / w.sum()
    return 10.0 * np.log10(mean)


@dataclass
class Spinorama:
    freq: np.ndarray
    on_axis: np.ndarray | None = None
    listening_window: np.ndarray | None = None
    early_reflections: np.ndarray | None = None
    sound_power: np.ndarray | None = None
    pir: np.ndarray | None = None
    erdi: np.ndarray | None = None
    spdi: np.ndarray | None = None
    bounces: dict[str, np.ndarray] = field(default_factory=dict)
    missing: dict[str, list[str]] = field(default_factory=dict)  # curve name -> missing point keys

    def curves(self) -> dict[str, np.ndarray]:
        """Every computed curve by its display name, in the standard chart order."""
        out = {
            "On axis": self.on_axis,
            "Listening window": self.listening_window,
            "Early reflections": self.early_reflections,
            "Sound power": self.sound_power,
            "Predicted in-room": self.pir,
            "Early reflections DI": self.erdi,
            "Sound power DI": self.spdi,
        }
        return {k: v for k, v in out.items() if v is not None}


def _group(name: str, points: list[Point], data: Mapping[Point, np.ndarray], missing: dict) -> list[np.ndarray] | None:
    found, absent = [], []
    for p in points:
        r = _resolve(p, data)
        if r is None:
            absent.append(p.key)
        else:
            found.append(r)
    if absent:
        missing[name] = absent
        return None
    return found


def compute(freq: np.ndarray, data: Mapping[Point, np.ndarray]) -> Spinorama:
    """All CTA-2034-A curves that the data allows. Curves whose angles are missing are left out and
    listed in `missing` (never filled in silently)."""
    spin = Spinorama(freq=np.asarray(freq, dtype=float))
    missing = spin.missing
    spin.on_axis = _resolve(Point(H, 0), data)
    if spin.on_axis is None:
        missing["On axis"] = ["H+0"]
    lw = _group("Listening window", LISTENING_WINDOW, data, missing)
    if lw is not None:
        spin.listening_window = power_average(lw)
    bounce_ok = True
    for name, pts in BOUNCES.items():
        g = _group(name, pts, data, missing)
        if g is None:
            bounce_ok = False
            continue
        spin.bounces[name] = power_average(g)
    if bounce_ok:
        spin.early_reflections = power_average(list(spin.bounces.values()))
    sp_pts = sound_power_points()
    g = _group("Sound power", sp_pts, data, missing)
    if g is not None:
        spin.sound_power = power_average(g, [sp_weight(p.angle) for p in sp_pts])
    if spin.listening_window is not None and spin.early_reflections is not None and spin.sound_power is not None:
        spin.pir = power_average(
            [spin.listening_window, spin.early_reflections, spin.sound_power], list(PIR_WEIGHTS)
        )
    if spin.listening_window is not None:
        if spin.early_reflections is not None:
            spin.erdi = spin.listening_window - spin.early_reflections
        if spin.sound_power is not None:
            spin.spdi = spin.listening_window - spin.sound_power
    return spin


# Olive preference score -----------------------------------------------------------------------


def nbd(freq: np.ndarray, spl: np.ndarray) -> float:
    """Narrow band deviation: in each 1/2 octave band (centers stepped from 1290 Hz, 100 Hz to 12 kHz),
    the mean absolute deviation from the band's mean level, averaged over the bands."""
    freq = np.asarray(freq, dtype=float)
    spl = np.asarray(spl, dtype=float)
    centers = []
    n_low = math.floor(2 * math.log2(100 / 1290))
    n_high = math.ceil(2 * math.log2(12000 / 1290))
    for n in range(n_low, n_high + 1):
        c = 1290 * 2 ** (n / 2)
        if 100 <= c <= 12000:
            centers.append(c)
    devs = []
    for c in centers:
        sel = (freq >= c / 2**0.25) & (freq <= c * 2**0.25)
        if sel.sum() == 0:
            continue
        band = spl[sel]
        devs.append(float(np.mean(np.abs(band - band.mean()))))
    return float(np.mean(devs)) if devs else math.nan


def lfx(freq: np.ndarray, lw: np.ndarray, sp: np.ndarray) -> float:
    """log10 of the low frequency extension: where sound power first falls 6 dB below the listening
    window's mean level from 300 Hz to 10 kHz, searched below 300 Hz."""
    freq = np.asarray(freq, dtype=float)
    ref = float(np.mean(lw[(freq >= 300) & (freq <= 10000)])) - 6.0
    low = np.where((freq <= 300) & (sp <= ref))[0]
    if low.size == 0:
        return math.log10(float(freq[0]))
    # the first run of qualifying bins starting at the lowest frequency; LFX is the bin just above it
    if low[0] != 0:
        return math.log10(float(freq[0]))
    end = low[0]
    for i in low[1:]:
        if i != end + 1:
            break
        end = i
    return math.log10(float(freq[min(end + 1, freq.size - 1)]))


def smoothness(freq: np.ndarray, spl: np.ndarray) -> float:
    """r^2 of a straight line fit of level against log frequency, 100 Hz to 16 kHz."""
    freq = np.asarray(freq, dtype=float)
    sel = (freq >= 100) & (freq <= 16000)
    x = np.log10(freq[sel])
    y = np.asarray(spl, dtype=float)[sel]
    if x.size < 3:
        return math.nan
    r = np.corrcoef(x, y)[0, 1]
    return float(r * r)


@dataclass
class Score:
    nbd_on: float
    nbd_pir: float
    lfx: float
    sm_pir: float
    pref: float
    pref_with_sub: float

    @property
    def lfx_hz(self) -> float:
        return 10**self.lfx


def olive_score(spin: Spinorama) -> Score | None:
    if spin.on_axis is None or spin.pir is None or spin.listening_window is None or spin.sound_power is None:
        return None
    f = spin.freq
    n_on = nbd(f, spin.on_axis)
    n_pir = nbd(f, spin.pir)
    lf = lfx(f, spin.listening_window, spin.sound_power)
    sm = smoothness(f, spin.pir)
    base = 12.69 - 2.49 * n_on - 2.99 * n_pir + 2.32 * sm
    return Score(n_on, n_pir, lf, sm, base - 4.31 * lf, base - 4.31 * math.log10(14.5))


def mirror_horizontal(data: Mapping[Point, np.ndarray]) -> dict[Point, np.ndarray]:
    """Copy H+a to H-a for a speaker measured on one side only (0..180)."""
    out = dict(data)
    for p, r in data.items():
        if p.plane == H and 0 < p.angle < 180:
            out.setdefault(Point(H, -p.angle), r)
    return out
