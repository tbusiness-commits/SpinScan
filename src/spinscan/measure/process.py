"""From REW's impulse responses to finished curves: gate, low-frequency merge, spinorama, score.

Qt-free. The steps, in order:
1. One time zero for the whole set: the direct sound's arrival on axis (H0). Every angle is gated
   from that same point, so the relative phase between angles is kept (the old way, one window per
   measurement, threw it away).
2. Gate: Hann rise before, flat, cosine fall to zero at `gate_length` (default 6 ms). Gated data is
   trusted from about 2 / gate_length upward (333 Hz at 6 ms).
3. Level: REW's impulse response is in its own units, so the on-axis measurement is compared once
   with REW's calibrated frequency response (`level_offset`) and that offset is used for every angle.
4. Low end (when near-field measurements exist): each near-field response is scaled to the
   measuring distance (Keele), placed on the baffle (`core.diffraction`, toward each angle) and
   timed from its position against the rotation axis, then spliced under the gated data. Level and
   delay are fitted once on axis and shared by every angle.
5. Spinorama and score from the merged set (`core.cta2034`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from spinscan.core import cta2034, diffraction, gating, nearfield
from spinscan.core.angles import H, Point, V
from spinscan.devices.rew import ImpulseResponse

P_REF = 20e-6
C = 343.0


@dataclass
class NearSource:
    label: str
    ir: ImpulseResponse
    diameter: float  # m
    x: float  # m on the baffle, from the left edge
    y: float  # m on the baffle, from the bottom edge


@dataclass
class ProcessSettings:
    gate_left: float = 1.0e-3
    gate_length: float = 6.0e-3
    gate_taper: float = 0.3
    f_low: float = 20.0
    f_high: float = 20000.0
    ppo: int = 48
    n_fft: int = 65536
    distance: float = 1.5  # m, rotation axis to mic
    baffle: diffraction.Baffle = field(default_factory=lambda: diffraction.Baffle(0.20, 0.34))
    axis: tuple[float, float, float] = (0.10, 0.27, 0.0)  # rotation axis: x, y on the baffle, depth behind it
    overlap: tuple[float, float] = (350.0, 700.0)  # Hz, where near and far are fitted and joined
    near_gate: float = 0.04  # s, window on near-field measurements (room is far below them)


@dataclass
class Processed:
    freq: np.ndarray
    responses: dict[Point, np.ndarray]  # complex, Pa at the mic distance (phase from the shared time zero)
    arrival: float
    gate: gating.Gate
    level_offset_db: float
    merge: nearfield.MergeResult | None = None
    spin: cta2034.Spinorama | None = None
    score: cta2034.Score | None = None
    notes: list[str] = field(default_factory=list)

    def db(self, point: Point) -> np.ndarray:
        return 20 * np.log10(np.maximum(np.abs(self.responses[point]), 1e-12) / P_REF)

    def phase_deg(self, point: Point) -> np.ndarray:
        return np.degrees(np.angle(self.responses[point]))


def reference_point(irs: dict[Point, ImpulseResponse]) -> Point:
    for p in (Point(H, 0), Point(V, 0)):
        if p in irs:
            return p
    raise ValueError("The set has no on-axis measurement (H 0 or V 0), so there is no time zero.")


def level_offset(ir: ImpulseResponse, rew_freq: np.ndarray, rew_db: np.ndarray,
                 band: tuple[float, float] = (500, 5000)) -> float:
    """dB to add to 20 log10 |FFT of REW's impulse response| / 20 uPa to get REW's calibrated SPL."""
    f, h = gating.frequency_response(ir.data, ir.sample_rate, ir.start_time)
    mine = 20 * np.log10(np.maximum(np.abs(h), 1e-20) / P_REF)
    sel = (rew_freq >= band[0]) & (rew_freq <= band[1])
    if sel.sum() < 3:
        return 0.0
    return float(np.mean(rew_db[sel] - np.interp(rew_freq[sel], f, mine)))


def gated(ir: ImpulseResponse, gate: gating.Gate, grid: np.ndarray, n_fft: int, t_zero: float) -> np.ndarray:
    f, h = gating.frequency_response(ir.data, ir.sample_rate, ir.start_time, gate, n_fft)
    h = h * np.exp(2j * np.pi * f * t_zero)  # phase relative to the shared time zero
    f = f.copy()
    f[0] = f[1] / 2
    return gating.resample(f[1:], h[1:], grid)


def near_model(s: ProcessSettings, grid: np.ndarray, sources: list[NearSource], near_h: list[np.ndarray],
               point: Point) -> np.ndarray:
    """The near-field sources' sum as heard toward `point` at the mic distance, cabinet edges included."""
    u = diffraction.point_direction(point)
    total = np.zeros(grid.size, dtype=complex)
    k = 2 * np.pi * grid / C
    for src, h in zip(sources, near_h, strict=True):
        half_space = h * nearfield.keele_scale(src.diameter, s.distance)
        d = diffraction.response(grid, s.baffle, (src.x, src.y), u, spacing=0.01)
        pos = np.array([src.x - s.axis[0], src.y - s.axis[1], s.axis[2]])
        total += half_space * d * np.exp(1j * k * float(pos @ u))
    return total


def process(irs: dict[Point, ImpulseResponse], settings: ProcessSettings | None = None,
            near: list[NearSource] | None = None, offset_db: float = 0.0,
            mirror: bool = False) -> Processed:
    s = settings or ProcessSettings()
    ref = reference_point(irs)
    ir0 = irs[ref]
    arrival = gating.find_arrival(ir0.data, ir0.sample_rate, ir0.start_time)
    gate = gating.Gate(arrival, s.gate_left, s.gate_length, s.gate_taper)
    grid = gating.log_grid(s.f_low, s.f_high, s.ppo)
    scale = 10 ** (offset_db / 20)
    responses = {p: gated(ir, gate, grid, s.n_fft, arrival) * scale for p, ir in irs.items()}
    out = Processed(grid, responses, arrival, gate, offset_db)
    out.notes.append(f"Time zero {arrival * 1000:.2f} ms (direct sound on axis). Gate {s.gate_length * 1000:.1f} ms: "
                     f"gated data trusted from about {gate.lowest_valid:.0f} Hz.")
    if near:
        near_h = []
        for src in near:
            ng = gating.Gate(gating.find_arrival(src.ir.data, src.ir.sample_rate, src.ir.start_time), 0.5e-3,
                             s.near_gate, 0.5)
            near_h.append(gated(src.ir, ng, grid, s.n_fft, arrival) * scale)
        lo, hi = s.overlap
        limit = min(nearfield.upper_limit(src.diameter) for src in near)
        if hi > limit:
            out.notes.append(f"The overlap reaches {hi:.0f} Hz, above where the near-field rule holds "
                             f"({limit:.0f} Hz for the largest radiator).")
        if lo < gate.lowest_valid:
            out.notes.append(f"The overlap starts at {lo:.0f} Hz, below what the gate resolves "
                             f"({gate.lowest_valid:.0f} Hz).")
        m0 = nearfield.merge(grid, responses[ref], near_model(s, grid, near, near_h, ref), lo, hi)
        out.merge = m0
        out.notes.append(f"Low end joined at {m0.transition:.0f} Hz: near-field moved {m0.level_offset_db:+.2f} dB, "
                         f"{m0.delay * 1000:+.3f} ms; fit error {m0.overlap_error_db:.2f} dB rms.")
        for p in list(responses):
            responses[p] = nearfield.merge(grid, responses[p], near_model(s, grid, near, near_h, p), lo, hi,
                                           level_offset_db=m0.level_offset_db, delay=m0.delay).response
    else:
        out.notes.append("No near-field measurements: the curves below the gate's limit are not trustworthy.")
    levels = {p: out.db(p) for p in responses}
    if mirror:
        levels = cta2034.mirror_horizontal(levels)
    out.spin = cta2034.compute(grid, levels)
    out.score = cta2034.olive_score(out.spin)
    for name, missing in out.spin.missing.items():
        out.notes.append(f"{name} not worked out: missing {', '.join(missing[:6])}{'...' if len(missing) > 6 else ''}.")
    return out


def collect(rew, state) -> tuple[dict[Point, ImpulseResponse], list[NearSource], float]:
    """Read a run's measurements back from REW: impulse responses, near-field sources, level offset."""
    irs = {r.point: rew.impulse_response(r.uuid) for r in state.records.values()}
    near = []
    for spec in state.settings.near_field:
        rec = state.near.get(spec.label)
        if rec:
            near.append(NearSource(spec.label, rew.impulse_response(rec.uuid), spec.diameter, spec.x, spec.y))
    offset = 0.0
    if irs:
        ref = reference_point(irs)
        rec = next(r for r in state.records.values() if r.point == ref)
        fr = rew.frequency_response(rec.uuid)
        offset = level_offset(irs[ref], fr.freq, fr.db)
    return irs, near, offset
