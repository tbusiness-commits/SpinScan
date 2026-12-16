"""The listening window: the directions a listener near the reference axis hears the speaker from, each
driver's level toward them, and the average over them (SPEC C1, C4; owner's request 2026-11-11).

The window is the one of ANSI/CTA-2034-A: on axis, 10 degrees up and down, and 10, 20 and 30 degrees to
each side, nine directions, averaged as energy (the rms of the sound pressures).

Directions: `h` degrees to the right of the reference axis and `v` degrees above it, as seen from the
listening position looking at the speaker. That is the same "right" and "up" as the drivers' offsets
(spinscan.summing), so a driver to the right of the reference point is nearer to a listener on the right.

A driver's level off axis comes from response files measured off axis (level only: the path differences
between the drivers come from where the drivers are, spinscan.summing). A file belongs to a side (left, right,
up, down) or counts all around (a maker's curve "at 45 degrees" of a round driver), at an angle from the
axis. Toward a direction without a file of its own, the level is read between the files the driver has
on that side, as a straight line in dB against sin^2 of the angle, from 0 dB on axis. That is how a
piston's level falls to first order: 2 J1(x) / x with x = k a sin(angle) is 1 - x^2 / 8 + ..., so its
dB fall is proportional to sin^2(angle) until it gets large (textbook, for example Beranek, Acoustics).
Beyond the widest file on a side the level of that file is kept (nothing is extended past the data).

A file with phase, measured with the same timing as the driver's file on axis, also gives the phase of its
sound there over its phase on axis (`Sample.ratio`, complex). Near a crossover that phase changes how two
drivers add off axis: on VituixCAD's EPe-3W sample the level alone left the sums toward the window's
edges up to 1.3 dB off VituixCAD's, the phase too brought them within 0.5 dB (owner's choice,
2026-12-15). When every file of a driver has it, `factor` reads the complex ratio between the files with
the same sin^2 weights (so a level-only driver gets exactly `level_db`'s level).

A driver whose files all count all around (round, with no file for one side) is read at the whole angle
between its axis and the direction (acos(cos h cos v)), as a round driver's sound depends on nothing else.
Files for one side keep the rule of adding the falls toward the side and up or down.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

LEFT, RIGHT, UP, DOWN, AROUND = "left", "right", "up", "down", "around"
SIDES = (LEFT, RIGHT, UP, DOWN, AROUND)
SIDE_LABELS = {LEFT: "left", RIGHT: "right", UP: "up", DOWN: "down", AROUND: "all around"}
# How a direction's level is known for one driver.
MEASURED, BETWEEN, BEYOND, UNKNOWN = "measured", "between", "beyond", "unknown"


@dataclass(frozen=True)
class Direction:
    h: float = 0.0  # degrees to the right of the axis (negative: to the left)
    v: float = 0.0  # degrees above it (negative: below)

    @property
    def on_axis(self) -> bool:
        return self.h == 0 and self.v == 0

    @property
    def label(self) -> str:
        parts = []
        if self.h:
            parts.append(f"{abs(self.h):g}° {RIGHT if self.h > 0 else LEFT}")
        if self.v:
            parts.append(f"{abs(self.v):g}° {UP if self.v > 0 else DOWN}")
        return ", ".join(parts) or "on axis"

    @property
    def key(self) -> tuple[float, float]:
        return (float(self.h), float(self.v))


def direction(side: str, angle: float) -> Direction:
    """The direction `angle` degrees from the axis on a side (not for AROUND, which is no single direction)."""
    if side == LEFT:
        return Direction(h=-angle)
    if side == RIGHT:
        return Direction(h=angle)
    if side == UP:
        return Direction(v=angle)
    if side == DOWN:
        return Direction(v=-angle)
    raise ValueError(f"{side!r} is not one direction")


ON_AXIS = Direction()
# ANSI/CTA-2034-A's listening window.
WINDOW = (ON_AXIS, Direction(v=10), Direction(v=-10), Direction(h=-10), Direction(h=10), Direction(h=-20),
          Direction(h=20), Direction(h=-30), Direction(h=30))
# Its edges: what to measure for each driver besides on axis (workflow step 4).
EDGES = ((LEFT, 30.0), (RIGHT, 30.0), (UP, 10.0), (DOWN, 10.0))
EDGE_DIRECTIONS = tuple(direction(side, angle) for side, angle in EDGES)


@dataclass(frozen=True)
class Sample:
    """One off-axis file of a driver: its level there over its level on axis."""
    side: str
    angle: float  # degrees from the axis, above 0
    level_db: np.ndarray  # at each frequency
    ratio: np.ndarray | None = None  # its complex sound over the sound on axis, when its phase is known


def _sin2(angle: float) -> float:
    return math.sin(math.radians(angle)) ** 2


def _one_side(samples: Sequence[Sample], side: str, angle: float, complex_: bool = False
              ) -> tuple[np.ndarray | None, str]:
    """The level `angle` degrees off axis on one side (None: as on axis), and how it is known. complex_:
    the complex ratio instead (every sample has one)."""
    def value(s):
        return s.ratio if complex_ else s.level_db

    if angle == 0:
        return None, MEASURED
    by_angle: dict[float, Sample] = {}
    for s in samples:  # a file for this side counts before one that counts all around
        if s.side in (side, AROUND) and s.angle > 0 and (s.angle not in by_angle or s.side == side):
            by_angle[s.angle] = s
    if not by_angle:
        return None, UNKNOWN
    if angle in by_angle:
        return value(by_angle[angle]), MEASURED
    angles = sorted(by_angle)
    if angle > angles[-1]:
        return value(by_angle[angles[-1]]), BEYOND
    k = next(i for i, a in enumerate(angles) if a > angle)
    below_angle = angles[k - 1] if k > 0 else 0.0
    below = value(by_angle[below_angle]) if k > 0 else (1.0 if complex_ else 0.0)
    above = value(by_angle[angles[k]])
    t = (_sin2(angle) - _sin2(below_angle)) / (_sin2(angles[k]) - _sin2(below_angle))
    return below + t * (above - below), BETWEEN


def level_db(samples: Sequence[Sample], toward: Direction) -> tuple[np.ndarray | None, str]:
    """A driver's level toward a direction over its level on axis, in dB at each frequency (None: the same
    as on axis), and how it is known: MEASURED (a file at that angle), BETWEEN (read between files),
    BEYOND (wider than the widest file: that file's level is kept) or UNKNOWN (no file on that side: taken as
    on axis). A direction that is both to a side and up or down gets the two falls added, which is the
    same first-order rule (sin^2 of the whole angle is close to the sum of the two)."""
    parts = _parts(samples, toward, False)
    if not parts:
        return None, MEASURED
    levels = [level for level, _ in parts if level is not None]
    return (np.sum(levels, axis=0) if levels else None), _worst(parts)


def factor(samples: Sequence[Sample], toward: Direction) -> tuple[np.ndarray | None, str]:
    """A driver's sound toward a direction over its sound on axis, at each frequency (None: the same as on
    axis), and how it is known: complex when every sample has its ratio, else the level of `level_db`."""
    if not samples or any(s.ratio is None for s in samples):
        level, how = level_db(samples, toward)
        return (None if level is None else 10 ** (level / 20)), how
    parts = _parts(samples, toward, True)
    if not parts:
        return None, MEASURED
    values = [v for v, _ in parts if v is not None]
    return (np.prod(values, axis=0) if values else None), _worst(parts)


def _parts(samples: Sequence[Sample], toward: Direction, complex_: bool) -> list[tuple[np.ndarray | None, str]]:
    if toward.h and toward.v and all(s.side == AROUND for s in samples):  # a round driver: the whole angle
        cone = math.degrees(math.acos(math.cos(math.radians(toward.h)) * math.cos(math.radians(toward.v))))
        return [_one_side(samples, AROUND, cone, complex_)]
    parts = []
    if toward.h:
        parts.append(_one_side(samples, RIGHT if toward.h > 0 else LEFT, abs(toward.h), complex_))
    if toward.v:
        parts.append(_one_side(samples, UP if toward.v > 0 else DOWN, abs(toward.v), complex_))
    return parts


def _worst(parts: Sequence[tuple[np.ndarray | None, str]]) -> str:
    return max((how for _, how in parts), key=(MEASURED, BETWEEN, BEYOND, UNKNOWN).index)


def average(responses: Sequence[np.ndarray]) -> np.ndarray:
    """The energy average of the sound pressures toward several directions (their rms), as CTA-2034-A
    averages the listening window."""
    return np.sqrt(np.mean([np.abs(r) ** 2 for r in responses], axis=0))
