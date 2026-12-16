"""Baffle diffraction: how a rectangular front baffle turns half-space radiation into free-space radiation.

First-order edge-source model (the method behind the classic diffraction calculators, from published
physics; no program's code is copied):

- A point source sits on a flat rectangular baffle. Toward a far-field direction u, the response is the
  direct sound (as if the baffle were infinite) plus a secondary source at every point of the baffle's
  edge, excited by the sound arriving there.
- Each edge element carries the share of the source's sound it intercepts, dphi / 2 pi, where dphi is
  the angle it subtends as seen from the source. The shares add to 1 around the closed edge.
- In front of the baffle (the direct sound visible) each edge element re-radiates with coefficient -1/2;
  behind it (direct sound hidden) the direct term is gone and the edge re-radiates with +1/2; exactly at
  90 degrees the direct sound counts half and the edge nothing. In every direction the low-frequency
  limit is 1/2 of the half-space pressure (-6 dB): the baffle step.

    H(f, u) = w(u) + (1/2 - w(u)) * sum_i (dphi_i / 2 pi) * exp(-j k (r_i - u . (e_i - s)))

with w = 1 in front, 1/2 at 90 degrees, 0 behind; r_i the distance from the source s to edge point e_i.

H is the ratio of the free-space response to the half-space (infinite baffle) response at the same
direction. Multiply a near-field sum (Keele-scaled, a half-space response) by H for each measured angle.

Limits, stated plainly: the baffle is thin (cabinet depth and the sides' second edges are ignored),
edges are sharp (no roundover), and the source is a point. Below the gate's lowest frequency, where
this is used, wavelengths are long against the driver, so a point source is a good model; the
cabinet depth mostly matters for the rear angles' fine detail.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from spinscan.core.angles import H, Point

C = 343.0


@dataclass(frozen=True)
class Baffle:
    width: float  # m
    height: float  # m


def direction(h_deg: float, v_deg: float) -> np.ndarray:
    """Unit vector toward a far-field direction: h to the side, v up, baffle normal +z, x right, y up."""
    h = math.radians(h_deg)
    v = math.radians(v_deg)
    return np.array([math.sin(h) * math.cos(v), math.sin(v), math.cos(h) * math.cos(v)])


def point_direction(point: Point) -> np.ndarray:
    """A measurement point as a direction: horizontal orbit = h, vertical orbit = v (180 is behind)."""
    if point.plane == H:
        return direction(point.angle, 0.0)
    a = math.radians(point.angle)
    return np.array([0.0, math.sin(a), math.cos(a)])


def edge_points(baffle: Baffle, spacing: float = 0.005) -> np.ndarray:
    """Points along the baffle's edge (closed loop), about `spacing` apart, as (n, 2) x, y."""
    w, h = baffle.width, baffle.height
    pts = []
    for (x0, y0), (x1, y1) in (((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0))):
        n = max(2, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / spacing)))
        t = (np.arange(n) + 0.5) / n
        pts.append(np.column_stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t]))
    return np.vstack(pts)


def _shares(source: tuple[float, float], edge: np.ndarray) -> np.ndarray:
    """Angle each edge point stands for as seen from the source, as a share of the full circle.

    The points run once around the source (it sits on the baffle), so the wrapped angle steps
    between neighbours add up to 2 pi.
    """
    rel = edge - np.asarray(source, dtype=float)
    ang = np.arctan2(rel[:, 1], rel[:, 0])
    step = np.angle(np.exp(1j * (np.roll(ang, -1) - ang)))  # to the next point, wrapped
    share = 0.5 * (np.abs(step) + np.abs(np.roll(step, 1)))
    return share / share.sum()


def response(freq: np.ndarray, baffle: Baffle, source: tuple[float, float], u: np.ndarray,
             spacing: float = 0.005) -> np.ndarray:
    """Complex ratio of free-space to half-space response toward direction u, at each frequency."""
    freq = np.asarray(freq, dtype=float)
    edge = edge_points(baffle, spacing)
    s = np.asarray(source, dtype=float)
    share = _shares(source, edge)
    r = np.hypot(edge[:, 0] - s[0], edge[:, 1] - s[1])
    proj = (edge[:, 0] - s[0]) * u[0] + (edge[:, 1] - s[1]) * u[1]
    path = r - proj  # extra path of the edge wave over the direct sound, toward u
    uz = float(u[2])
    w = 1.0 if uz > 1e-9 else (0.0 if uz < -1e-9 else 0.5)
    k = 2 * np.pi * freq[:, None] / C
    edge_sum = (share[None, :] * np.exp(-1j * k * path[None, :])).sum(axis=1)
    return w + (0.5 - w) * edge_sum


def baffle_step_frequency(width: float) -> float:
    """Rule-of-thumb centre of the baffle step, f = 115 / W (W in m)."""
    return 115.0 / width
