"""A simulated rig: turntable, REW and a test speaker, so the whole app runs and is tested with no hardware.

The test speaker is a plain 2-way on a rectangular baffle, built from published physics only:
- each driver is a rigid piston (directivity 2 J1(x) / x, x = k a sin(angle)),
- the cabinet's edges come from `spinscan.core.diffraction` (the same model the app uses),
- simple textbook filters stand in for the box and the crossover (2nd order box high-pass, LR4 crossover),
- the room adds one floor bounce, so gating has something to remove.

`SimTurntable` speaks the CT command set byte for byte, so the real `Turntable` driver is exercised.
`SimRew` offers the same methods as `spinscan.devices.rew.Rew` that the measurement engine uses.
"""

from __future__ import annotations

import math
import threading
import time
import uuid
from dataclasses import dataclass, field

import numpy as np

from spinscan.core import diffraction
from spinscan.core.angles import H, Point, V, turntable_to_cta
from spinscan.devices.rew import FrequencyResponse, ImpulseResponse, RewError

C = 343.0
UPRIGHT = "upright"


def _j1(x: np.ndarray) -> np.ndarray:
    """Bessel J1 by its power series and asymptotic form (no SciPy needed for the simulator)."""
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    small = np.abs(x) < 8
    xs = x[small]
    term = xs / 2
    total = term.copy()
    for m in range(1, 30):
        term = -term * (xs / 2) ** 2 / (m * (m + 1))
        total += term
    out[small] = total
    xl = x[~small]
    out[~small] = np.sqrt(2 / (np.pi * np.abs(xl))) * np.cos(np.abs(xl) - 3 * np.pi / 4) * np.sign(xl)
    return out


def piston(freq: np.ndarray, diameter: float, off_axis_rad: float) -> np.ndarray:
    """Far-field directivity of a rigid piston in a baffle, 1 on axis."""
    s = math.sin(min(abs(off_axis_rad), math.pi / 2))
    x = 2 * np.pi * np.asarray(freq, dtype=float) / C * (diameter / 2) * s
    out = np.ones_like(x)
    nz = x > 1e-9
    out[nz] = 2 * _j1(x[nz]) / x[nz]
    return out


def _biquad_s(freq: np.ndarray, f0: float, q: float, kind: str) -> np.ndarray:
    s = 1j * np.asarray(freq, dtype=float) / f0
    den = s * s + s / q + 1
    return (s * s / den) if kind == "hp" else (1 / den)


@dataclass
class SimDriver:
    name: str
    diameter: float  # m
    x: float  # m, from the baffle's left edge
    y: float  # m, from the baffle's bottom edge
    level_db: float  # SPL at 1 m in its pass band

    def electrical(self, freq: np.ndarray) -> np.ndarray:
        if self.name == "woofer":
            box = _biquad_s(freq, 50.0, 0.71, "hp")
            xo = _biquad_s(freq, 2000.0, 0.5, "lp") ** 2 * 1.0  # LR4 = two 2nd order Q 0.5
            return box * xo
        res = _biquad_s(freq, 900.0, 0.8, "hp")
        xo = _biquad_s(freq, 2000.0, 0.5, "hp") ** 2
        return res * xo


@dataclass
class SimSpeaker:
    baffle: diffraction.Baffle = field(default_factory=lambda: diffraction.Baffle(0.20, 0.34))
    drivers: list[SimDriver] = field(default_factory=lambda: [
        SimDriver("woofer", 0.13, 0.10, 0.11, 86.0),
        SimDriver("tweeter", 0.025, 0.10, 0.27, 86.0),
    ])
    axis: tuple[float, float, float] = (0.10, 0.27, 0.0)  # rotation axis: x, y on the baffle, and how far behind it

    def free_field(self, freq: np.ndarray, u: np.ndarray, distance: float) -> np.ndarray:
        """Complex pressure (Pa per 2.83 V) at `distance` from the rotation axis toward unit vector u."""
        freq = np.asarray(freq, dtype=float)
        total = np.zeros(freq.size, dtype=complex)
        k = 2 * np.pi * freq / C
        ax = np.asarray(self.axis, dtype=float)
        for d in self.drivers:
            pos = np.array([d.x - ax[0], d.y - ax[1], ax[2]])  # driver relative to the axis (x right, y up, z forward)
            off = math.acos(max(-1.0, min(1.0, float(u[2]))))
            amp = 10 ** (d.level_db / 20) * 20e-6 / distance
            path = distance - float(pos @ u)
            h = amp * piston(freq, d.diameter, off) * d.electrical(freq)
            h = h * diffraction.response(freq, self.baffle, (d.x, d.y), u, spacing=0.01)  # half-space to free space
            total += h * np.exp(-1j * k * path)
        return total

    def near_field(self, freq: np.ndarray, driver: str = "woofer") -> np.ndarray:
        """What a mic almost touching the cone hears (Keele): half-space shape, scaled up by 2 r / a at 1 m."""
        d = next(x for x in self.drivers if x.name == driver)
        amp = 10 ** (d.level_db / 20) * 20e-6 * (2 * 1.0 / (d.diameter / 2))
        return amp * d.electrical(np.asarray(freq, dtype=float)) * np.ones(len(freq), dtype=complex)


@dataclass
class SimRig:
    """Shared state: where the table points and how the speaker sits on it."""

    speaker: SimSpeaker = field(default_factory=SimSpeaker)
    orientation: str = UPRIGHT  # or LYING_LEFT / LYING_RIGHT
    angle: float = 0.0  # turntable degrees, CW positive
    distance: float = 1.5  # m, rotation axis to mic
    floor_height: float = 1.6  # m, acoustic axis above the floor (and mic height)
    floor_gain: float = 0.5
    noise: float = 1e-6
    sample_rate: float = 48000.0
    pre_time: float = 0.005  # s of IR before the timing reference
    length: int = 16384
    move_speed: float = 0.0  # s per degree the simulated table takes (0 = instant, for tests)
    seed: int = 1

    def point(self) -> Point:
        if self.orientation == UPRIGHT:
            return Point(H, turntable_to_cta(H, self.angle))
        return Point(V, turntable_to_cta(V, self.angle, self.orientation))

    def direction(self) -> np.ndarray:
        return diffraction.point_direction(self.point())

    def impulse(self, near: str | None = None) -> np.ndarray:
        fs = self.sample_rate
        n = self.length
        freq = np.fft.rfftfreq(n, 1 / fs)
        freq[0] = 1e-3
        if near:
            h = self.speaker.near_field(freq, near)
            delay = 0.0005
        else:
            h = self.speaker.free_field(freq, self.direction(), self.distance)
            h_floor = self.floor_gain * self.speaker.free_field(freq, self.direction(), self.distance)
            extra = (math.hypot(self.distance, 2 * self.floor_height) - self.distance) / C
            h = h + h_floor * np.exp(-2j * np.pi * freq * extra) * self.distance / (self.distance + extra * C)
            delay = 0.0
        h = h * np.exp(-2j * np.pi * freq * (self.pre_time + delay))  # the IR starts pre_time early
        h[0] = 0
        ir = np.fft.irfft(h, n)
        rng = np.random.default_rng(self.seed + int(self.angle * 10) % 100000)
        return ir + rng.normal(0, self.noise, n)


class SimTurntable:
    """The turntable's side of the serial line (a `Transport`), driving `rig.angle`."""

    def __init__(self, rig: SimRig, part_number: str = "MT360RUL", firmware: str = "V2.1") -> None:
        self.rig = rig
        self.part_number = part_number
        self.firmware = firmware
        self._out = bytearray()
        self._in = ""
        self._lock = threading.Lock()
        self.zero = 0.0  # rig angle at the origin
        self.sent: list[str] = []

    def _reply(self, text: str) -> None:
        with self._lock:
            self._out += text.encode()

    def _move(self, degrees: float) -> None:
        def run() -> None:
            if self.rig.move_speed:
                time.sleep(abs(degrees) * self.rig.move_speed)
            self.rig.angle += degrees
            self._reply("CR+EVENT=TB_END;")
        threading.Thread(target=run, daemon=True).start()

    def write(self, data: bytes) -> None:
        self._in += data.decode()
        while True:
            self._in = self._in.lstrip("#")
            if ";" not in self._in:
                return
            cmd, self._in = self._in.split(";", 1)
            cmd = cmd.strip()
            self.sent.append(cmd + ";")
            if cmd == "CT+GETPN()":
                self._reply(f"CR+PN={self.part_number};")
            elif cmd == "CT+GETFWV()":
                self._reply(f"CR+FWV={self.firmware};")
            elif cmd == "CT+SETZERO()":
                self.zero = self.rig.angle
            elif cmd.startswith("CT+TURNSINGLE("):
                d, deg = cmd[len("CT+TURNSINGLE("):-1].split(",")
                self._move(float(deg) * (1 if d == "0" else -1))
            elif cmd == "CT+TOZERO()":
                if abs(self.rig.angle - self.zero) > 1e-6:
                    self._move(self.zero - self.rig.angle)

    def read(self) -> bytes:
        with self._lock:
            out = bytes(self._out)
            self._out.clear()
        return out

    def close(self) -> None:
        pass


@dataclass
class _Measurement:
    title: str
    uuid: str
    notes: str
    ir: np.ndarray


class SimRew:
    """Stands in for REW's API: each sweep records the rig's impulse response under the current name."""

    def __init__(self, rig: SimRig) -> None:
        self.rig = rig
        self.title = "Measurement"
        self.notes = ""
        self.items: list[_Measurement] = []
        self.warning_list: list[dict] = []
        self.fail_next = 0  # number of sweeps that fail, for tests
        self.near_field: str | None = None  # set by the engine's near-field step through `title`

    def version(self) -> str:
        return "Simulated REW"

    def errors(self) -> list:
        return []

    def warnings(self) -> list:
        return list(self.warning_list)

    def set_name(self, title: str) -> None:
        self.title = title

    def set_notes(self, notes: str) -> None:
        self.notes = notes

    def timing_reference(self) -> str:
        return "Loopback"

    def measure(self, command: str = "SPL", timeout: float = 600.0) -> None:
        if self.fail_next:
            self.fail_next -= 1
            raise RewError("Simulated sweep failure.")
        near = None
        low = self.title.lower()
        if "nf-" in low:
            near = "woofer"
        self.items.append(_Measurement(self.title, str(uuid.uuid4()), self.notes, self.rig.impulse(near)))

    def measurements(self) -> dict[str, dict]:
        return {str(i + 1): {"title": m.title, "uuid": m.uuid, "notes": m.notes} for i, m in enumerate(self.items)}

    def find(self, title: str) -> str | None:
        found = None
        for m in self.items:
            if m.title == title:
                found = m.uuid
        return found

    def _get(self, ident: str) -> _Measurement:
        for i, m in enumerate(self.items):
            if m.uuid == ident or str(i + 1) == ident:
                return m
        raise RewError(f"No measurement {ident}.")

    def impulse_response(self, ident: str) -> ImpulseResponse:
        m = self._get(ident)
        return ImpulseResponse(m.ir.copy(), self.rig.sample_rate, -self.rig.pre_time, "Loopback")

    def frequency_response(self, ident: str, ppo: int = 96, smoothing: str = "1/48") -> FrequencyResponse:
        m = self._get(ident)
        spec = np.fft.rfft(m.ir)
        freq = np.fft.rfftfreq(m.ir.size, 1 / self.rig.sample_rate)
        return FrequencyResponse(freq[1:], 20 * np.log10(np.abs(spec[1:]) / 20e-6 + 1e-12),
                                 np.degrees(np.angle(spec[1:])))
