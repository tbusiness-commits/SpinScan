"""Rig geometry checks: what the room allows, far-field error and rotation axis offset error.

All lengths in metres. Formulas from the SpinScan research (geometry explainer, 2026-12-16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

C = 343.0


def max_mic_distance(ceiling: float, gate: float, axis_height: float | None = None) -> float:
    """Farthest mic distance with a clean gate of `gate` seconds.

    With the acoustic axis halfway up (axis_height None): d_max = (H^2 - (cT)^2) / (2 cT).
    Otherwise the nearer of floor and ceiling sets it: d_max = ((2h)^2 - (cT)^2) / (2 cT).
    """
    ct = C * gate
    h = ceiling / 2 if axis_height is None else min(axis_height, ceiling - axis_height)
    return max(0.0, ((2 * h) ** 2 - ct**2) / (2 * ct))


def clean_gate(distance: float, floor: float, ceiling: float) -> float:
    """Longest gate (s) before the floor or ceiling bounce arrives, both heights from the acoustic axis."""
    h = min(floor, ceiling)
    return (math.hypot(distance, 2 * h) - distance) / C


@dataclass(frozen=True)
class OffsetError:
    level_db: float  # how much quieter the angle reads than it should
    delay: float  # s, later arrival than on axis
    true_angle: float  # degrees, angle actually seen by the mic


def axis_offset_error(offset: float, distance: float, angle_deg: float) -> OffsetError:
    """The acoustic reference sits `offset` in front of the rotation axis; mic `distance` from the axis."""
    th = math.radians(angle_deg)
    d0 = distance - offset
    d = math.sqrt(distance**2 + offset**2 - 2 * distance * offset * math.cos(th))
    # angle between the speaker's axis and the line from its reference point to the mic
    sx, sy = offset * math.cos(th), offset * math.sin(th)
    to_mic = (distance - sx, -sy)
    axis = (math.cos(th), math.sin(th))
    cosang = (to_mic[0] * axis[0] + to_mic[1] * axis[1]) / d
    true = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
    return OffsetError(20 * math.log10(d / d0), (d - d0) / C, true)


def far_field_phase_error(spacing: float, distance: float, freq: float) -> float:
    """Phase error (degrees) between two drivers `spacing` apart, mic on one driver's axis at `distance`."""
    extra = math.hypot(distance, spacing) - distance
    return 360.0 * freq * extra / C


def symmetry_mismatch(left_db, right_db, freq, f_high: float = 10000.0) -> float:
    """Largest level difference (dB) between mirror angles up to f_high: under about 0.5 dB, mirroring is safe."""
    import numpy as np

    sel = np.asarray(freq) <= f_high
    return float(np.max(np.abs(np.asarray(left_db)[sel] - np.asarray(right_db)[sel])))
