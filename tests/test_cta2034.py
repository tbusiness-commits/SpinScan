"""CTA-2034-A curves and the Olive score, checked against hand-worked values."""

import math

import numpy as np
import pytest

from spinscan.core import cta2034
from spinscan.core.angles import H, Point, V


def axisymmetric(levels_by_abs_angle):
    """One frequency bin, the same level at the same absolute angle in both planes."""
    data = {}
    for a in range(-170, 181, 10):
        for plane in (H, V):
            data[Point(plane, a)] = np.array([levels_by_abs_angle(abs(a))])
    return data


def worked_example_level(a):
    # A 6.5 inch piston at 2 kHz (ka = 2.38), 85 dB on axis, the rear falling linearly to 67.87 dB.
    front = {0: 85.00, 10: 84.81, 20: 84.27, 30: 83.41, 40: 82.32,
             50: 81.09, 60: 79.88, 70: 78.84, 80: 78.13, 90: 77.87}
    if a <= 90:
        return front[a]
    return 77.87 - (a - 90) / 90 * 10.0


def test_power_average_is_not_a_db_average():
    out = cta2034.power_average([np.array([80.0]), np.array([60.0])])
    assert out[0] == pytest.approx(10 * math.log10((1e8 + 1e6) / 2), abs=1e-9)
    assert out[0] == pytest.approx(77.03, abs=0.01)


def test_omni_source_gives_flat_curves_and_zero_di():
    spin = cta2034.compute(np.array([1000.0]), axisymmetric(lambda a: 80.0))
    for name, curve in spin.curves().items():
        expected = 0.0 if "DI" in name else 80.0
        assert curve[0] == pytest.approx(expected, abs=1e-9), name
    assert not spin.missing


def test_worked_example_at_2khz():
    spin = cta2034.compute(np.array([2000.0]), axisymmetric(worked_example_level))
    assert spin.listening_window[0] == pytest.approx(84.44, abs=0.01)
    assert spin.bounces["Floor bounce"][0] == pytest.approx(83.41, abs=0.01)
    assert spin.bounces["Ceiling bounce"][0] == pytest.approx(81.21, abs=0.01)
    assert spin.bounces["Front wall bounce"][0] == pytest.approx(84.33, abs=0.01)
    assert spin.bounces["Side wall bounce"][0] == pytest.approx(80.32, abs=0.01)
    assert spin.bounces["Rear wall bounce"][0] == pytest.approx(76.32, abs=0.01)
    assert spin.early_reflections[0] == pytest.approx(81.89, abs=0.01)
    assert spin.sound_power[0] == pytest.approx(79.06, abs=0.01)
    assert spin.pir[0] == pytest.approx(81.36, abs=0.01)
    assert spin.erdi[0] == pytest.approx(2.55, abs=0.01)
    assert spin.spdi[0] == pytest.approx(5.38, abs=0.01)


def test_sound_power_uses_70_points_and_table_7_weights():
    pts = cta2034.sound_power_points()
    assert len(pts) == 70
    assert sum(cta2034.sp_weight(p.angle) for p in pts) == pytest.approx(0.99637, abs=1e-5)


def test_v0_and_v180_come_from_the_horizontal_orbit():
    data = axisymmetric(lambda a: 80.0)
    del data[Point(V, 0)]
    del data[Point(V, 180)]
    spin = cta2034.compute(np.array([1000.0]), data)
    assert spin.sound_power is not None and not spin.missing


def test_missing_angles_are_reported_not_filled():
    data = {Point(H, a): np.array([80.0]) for a in range(-90, 91, 10)}
    spin = cta2034.compute(np.array([1000.0]), data)
    assert spin.listening_window is None
    assert "V-10" in spin.missing["Listening window"]
    assert spin.sound_power is None
    assert "Sound power" in spin.missing


def test_mirroring_fills_the_other_side():
    data = {Point(H, a): np.array([float(a)]) for a in range(0, 181, 10)}
    full = cta2034.mirror_horizontal(data)
    assert full[Point(H, -30)][0] == 30.0


def test_score_terms_on_simple_curves():
    f = np.geomspace(20, 20000, 400)
    flat = np.full_like(f, 85.0)
    assert cta2034.nbd(f, flat) == pytest.approx(0.0)
    tilted = 85.0 - 2.0 * np.log2(f / 1000)
    assert cta2034.smoothness(f, tilted) == pytest.approx(1.0)
    # Sound power 6 dB down below 50 Hz: LFX is the first bin above the run starting at 20 Hz.
    sp = np.where(f < 50, 70.0, 85.0)
    lf = cta2034.lfx(f, flat, sp)
    assert 10**lf == pytest.approx(f[f >= 50][0])


def test_full_score_for_a_flat_omni_speaker():
    f = np.geomspace(20, 20000, 400)
    data = {}
    for a in range(-170, 181, 10):
        for plane in (H, V):
            data[Point(plane, a)] = np.full_like(f, 85.0)
    spin = cta2034.compute(f, data)
    score = cta2034.olive_score(spin)
    # NBD 0, SM is undefined for a perfectly flat line (zero variance): nan, so the score is nan
    assert score.nbd_on == pytest.approx(0.0)
    assert score.lfx == pytest.approx(math.log10(f[0]))
