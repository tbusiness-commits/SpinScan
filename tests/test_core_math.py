"""Gating, near-field merge, diffraction, geometry and angle conventions, against textbook results."""

import math

import numpy as np
import pytest

from spinscan.core import angles, diffraction, gating, geometry, nearfield
from spinscan.core.angles import H, Point, V

# Angles and names -------------------------------------------------------------------------------


def test_cta_plan_has_70_unique_points_and_mirrored_has_53():
    assert angles.cta2034_plan("X").count() == 70
    assert angles.cta2034_plan("X", mirror=True).count() == 53


def test_each_pass_runs_one_way_so_backlash_never_changes_sign():
    plan = angles.cta2034_plan("X")
    for p in plan.passes:
        assert p.angles == sorted(p.angles)


def test_rew_names_round_trip():
    pt = Point(H, -90)
    assert angles.rew_name("Speaker", pt) == "SpeakerH-90"
    assert angles.parse_rew_name("SpeakerH-90") == ("Speaker", pt)
    assert angles.parse_rew_name("SpeakerV+0") == ("Speaker", Point(V, 0))


def test_export_names():
    assert angles.vituixcad_name("SUr08", Point(H, 10)) == "SUr08_hor_deg+010.frd"
    assert angles.vituixcad_name("SUr08", Point(V, -90)) == "SUr08_ver_deg-090.frd"


def test_vertical_sign_depends_on_lying_side_and_round_trips():
    for side in angles.LYING_SIDES:
        for a in range(-170, 181, 10):
            tt = angles.cta_to_turntable(V, a, side)
            assert angles.turntable_to_cta(V, tt, side) == a
    assert angles.turntable_to_cta(V, 30, angles.LYING_LEFT) == -30
    assert angles.turntable_to_cta(V, 30, angles.LYING_RIGHT) == 30
    assert angles.turntable_to_cta(H, 30) == 30


def test_normalize_angle():
    assert angles.normalize_angle(-180) == 180
    assert angles.normalize_angle(190) == -170


# Gating -----------------------------------------------------------------------------------------


def test_gate_limits():
    g = gating.Gate(ref_time=0.003, length=0.006)
    assert g.resolution == pytest.approx(166.7, abs=0.1)
    assert g.lowest_valid == pytest.approx(333.3, abs=0.1)


def test_window_shape():
    g = gating.Gate(ref_time=0.002, left=0.001, length=0.006, taper=0.25)
    t = np.array([0.0005, 0.0015, 0.002, 0.004, 0.0072, 0.00799, 0.009])
    w = gating.window(t, g)
    assert w[0] == 0 and w[1] == pytest.approx(0.5) and w[2] == 1 and w[3] == 1
    assert 0 < w[4] < 1 and w[5] < 0.01 and w[6] == 0


def test_gating_removes_a_reflection():
    fs = 48000
    n = 4096
    ir = np.zeros(n)
    ir[96] = 1.0  # direct sound at 2 ms
    ir[96 + 480] = 0.5  # reflection 10 ms later
    g = gating.Gate(ref_time=96 / fs, left=0.001, length=0.006)
    f, h = gating.frequency_response(ir, fs, gate=g)
    sel = (f > 500) & (f < 20000)
    assert np.max(np.abs(20 * np.log10(np.abs(h[sel])))) < 0.01


def test_floor_bounce_delay_and_room_limits():
    # speaker and mic 1.5 m up, 1 m apart: about 6.3 ms (SPEC B8 example)
    assert gating.reflection_delay(1.0, 1.5) == pytest.approx(6.3e-3, abs=0.1e-3)
    assert geometry.max_mic_distance(2.44, 0.006) == pytest.approx(0.42, abs=0.01)
    assert geometry.max_mic_distance(3.66, 0.006) == pytest.approx(2.22, abs=0.01)


# Near-field -------------------------------------------------------------------------------------


def test_keele_rules():
    assert nearfield.keele_scale(0.13, 1.0) == pytest.approx(0.0325)
    assert nearfield.upper_limit(0.13) == pytest.approx(840, abs=1)


def test_port_weighting_matches_area_ratio():
    f = np.array([50.0])
    woofer = nearfield.Source(np.array([1.0 + 0j]), 0.13)
    port = nearfield.Source(np.array([1.0 + 0j]), 0.05)
    s = nearfield.sum_sources(f, [port], reference_diameter=0.13)
    assert 20 * math.log10(abs(s[0])) == pytest.approx(10 * math.log10((0.05 / 0.13) ** 2), abs=1e-9)
    total = nearfield.sum_sources(f, [woofer, port])
    assert abs(total[0]) == pytest.approx(1 + 0.05 / 0.13)


def test_merge_recovers_level_and_delay():
    f = gating.log_grid(20, 20000, 48)
    true = 1 / (1 + 1j * 60 / f)  # a high-pass shape, full range
    delay = 0.0028
    far = true * np.exp(-2j * np.pi * f * delay)
    far = np.where(f < 200, far * (1 + 0.5 * np.sin(f / 7)), far)  # gated far field is wrong in the bass
    near = true * 0.05  # right shape, wrong level, no delay
    m = nearfield.merge(f, far, near, 300, 800)
    assert m.level_offset_db == pytest.approx(26.02, abs=0.05)
    assert m.delay == pytest.approx(delay, abs=1e-6)
    err = np.abs(20 * np.log10(np.abs(m.response) / np.abs(true)))
    assert err.max() < 0.05
    ph = np.angle(m.response / far)
    assert np.max(np.abs(ph[f > 1000])) < 1e-6


# Diffraction ------------------------------------------------------------------------------------


def test_low_frequency_limit_is_minus_6_db_in_every_direction():
    b = diffraction.Baffle(0.25, 0.4)
    for h in (0, 30, 60, 90, 120, 180):
        r = diffraction.response(np.array([5.0]), b, (0.125, 0.3), diffraction.direction(h, 0))
        assert 20 * math.log10(abs(r[0])) == pytest.approx(-6.02, abs=0.05), h


def test_on_axis_high_frequencies_average_to_zero_db():
    b = diffraction.Baffle(0.25, 0.4)
    f = np.geomspace(3000, 20000, 400)
    r = diffraction.response(f, b, (0.11, 0.31), diffraction.direction(0, 0))
    assert np.mean(20 * np.log10(np.abs(r))) == pytest.approx(0.0, abs=0.5)


def test_centred_source_on_a_square_shows_the_classic_edge_peak():
    # Centred on a square, every edge point is 0.1 to 0.14 m away: the first peak sits near c / (2 r)
    b = diffraction.Baffle(0.2, 0.2)
    f = np.geomspace(200, 3000, 600)
    r = 20 * np.log10(np.abs(diffraction.response(f, b, (0.1, 0.1), diffraction.direction(0, 0))))
    peak_f = f[np.argmax(r)]
    assert 1200 < peak_f < 1800
    assert r.max() > 2.0


def test_baffle_step_rule_of_thumb():
    assert diffraction.baffle_step_frequency(0.23) == pytest.approx(500, abs=1)


# Geometry ---------------------------------------------------------------------------------------


def test_axis_offset_error_matches_the_geometry_tables():
    e90 = geometry.axis_offset_error(0.10, 1.0, 90)
    e180 = geometry.axis_offset_error(0.10, 1.0, 180)
    assert e90.level_db == pytest.approx(0.96, abs=0.02)
    assert e90.true_angle == pytest.approx(95.7, abs=0.1)
    assert e180.level_db == pytest.approx(1.74, abs=0.02)
    assert e180.delay == pytest.approx(0.58e-3, abs=0.01e-3)


def test_far_field_phase_error():
    assert geometry.far_field_phase_error(0.15, 1.0, 2000) == pytest.approx(23.5, abs=0.5)
