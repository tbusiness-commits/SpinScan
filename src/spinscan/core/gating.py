"""Time gating of impulse responses (quasi-anechoic measurement).

A gate of length T keeps the direct sound and cuts the impulse response off before the first
reflection. It resolves frequency in steps of 1/T and is only trustworthy above about 2/T
(6 ms: ignore below 167 Hz, approximate up to 333 Hz).

One gate is used for every angle of a set, placed by one reference time (the on-axis arrival with a
loopback timing reference), never by each measurement's own peak: far off axis the peak may not be
the direct sound.

Window shape: a Hann rise on the left (before the reference time), flat, then a cosine (Tukey) fall
on the right that reaches zero just before the first reflection.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

C = 343.0  # speed of sound, m/s at 20 C


@dataclass(frozen=True)
class Gate:
    ref_time: float  # s, the direct sound's arrival (time zero of the set)
    left: float = 1.0e-3  # s before ref_time, Hann rise
    length: float = 6.0e-3  # s after ref_time, where the window reaches zero
    taper: float = 0.3  # share of `length` used for the cosine fall on the right

    @property
    def lowest_valid(self) -> float:
        """Practical lowest frequency of gated data, 2 / T (Hz)."""
        return 2.0 / self.length

    @property
    def resolution(self) -> float:
        return 1.0 / self.length


def window(t: np.ndarray, gate: Gate) -> np.ndarray:
    """The gate's weight at each time t (seconds, same time base as gate.ref_time)."""
    t = np.asarray(t, dtype=float)
    w = np.zeros_like(t)
    start = gate.ref_time - gate.left
    end = gate.ref_time + gate.length
    fall_start = end - gate.taper * gate.length
    rise = (t >= start) & (t < gate.ref_time)
    if gate.left > 0:
        w[rise] = 0.5 - 0.5 * np.cos(np.pi * (t[rise] - start) / gate.left)
    flat = (t >= gate.ref_time) & (t < fall_start)
    w[flat] = 1.0
    fall = (t >= fall_start) & (t < end)
    span = end - fall_start
    if span > 0:
        w[fall] = 0.5 + 0.5 * np.cos(np.pi * (t[fall] - fall_start) / span)
    return w


def frequency_response(ir: np.ndarray, fs: float, t0: float = 0.0, gate: Gate | None = None, n_fft: int | None = None):
    """Complex frequency response of an impulse response (optionally gated).

    `ir[i]` is the sample at time t0 + i / fs. Returns (freq, H) with H complex, freq from 0 to fs/2.
    The phase is relative to time zero of that time base, so responses with a shared timing
    reference keep their relative phase.
    """
    ir = np.asarray(ir, dtype=float)
    t = t0 + np.arange(ir.size) / fs
    x = ir * window(t, gate) if gate is not None else ir
    n = n_fft or max(ir.size, int(2 ** np.ceil(np.log2(max(ir.size, 2)))))
    spectrum = np.fft.rfft(x, n)
    freq = np.fft.rfftfreq(n, 1.0 / fs)
    # account for the time offset of the first sample, so phase is referenced to t = 0
    spectrum = spectrum * np.exp(-2j * np.pi * freq * t0)
    return freq, spectrum


def log_grid(f_low: float = 20.0, f_high: float = 20000.0, ppo: int = 96) -> np.ndarray:
    """Log-spaced frequencies, `ppo` points per octave."""
    n = int(np.floor(np.log2(f_high / f_low) * ppo)) + 1
    return f_low * 2.0 ** (np.arange(n) / ppo)


def resample(freq: np.ndarray, h: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Complex response onto another grid (interpolating level in dB and unwrapped phase)."""
    mag = 20 * np.log10(np.maximum(np.abs(h), 1e-12))
    ph = np.unwrap(np.angle(h))
    m = np.interp(grid, freq, mag)
    p = np.interp(grid, freq, ph)
    return 10 ** (m / 20) * np.exp(1j * p)


def reflection_delay(distance: float, height: float) -> float:
    """Extra arrival time of a floor or ceiling bounce, speaker and mic both `height` from that surface."""
    return (np.hypot(distance, 2 * height) - distance) / C


def first_reflection(distance: float, floor: float, ceiling: float, wall_behind_mic: float | None = None,
                     wall_behind_speaker: float | None = None, side_wall: float | None = None) -> float:
    """Earliest reflection delay (s) at the mic for the given distances (m).

    floor / ceiling: height of the acoustic axis above the floor and below the ceiling.
    wall_behind_mic: distance from the mic to the wall behind it (the main lobe hits it at 0 degrees).
    wall_behind_speaker: distance from the rotation axis to the wall behind the speaker (hit at 180).
    side_wall: distance from the speaker-mic line to the nearest side wall.
    """
    delays = [reflection_delay(distance, floor), reflection_delay(distance, ceiling)]
    if wall_behind_mic is not None:
        delays.append(2 * wall_behind_mic / C)
    if wall_behind_speaker is not None:
        delays.append(2 * wall_behind_speaker / C)
    if side_wall is not None:
        delays.append(reflection_delay(distance, side_wall))
    return float(min(delays))


def find_arrival(ir: np.ndarray, fs: float, t0: float = 0.0, threshold: float = 0.15) -> float:
    """Time of the direct sound: the first sample reaching `threshold` of the peak, refined to the start
    of that rise. Use on the on-axis measurement only."""
    a = np.abs(np.asarray(ir, dtype=float))
    peak = a.max()
    if peak == 0:
        return t0
    idx = int(np.argmax(a >= threshold * peak))
    return t0 + idx / fs
