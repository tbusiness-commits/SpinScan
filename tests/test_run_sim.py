"""The whole chain on the simulated rig: guided run, read back, gate, low-end merge, spinorama."""

import numpy as np
import pytest

from spinscan.core import diffraction
from spinscan.core.angles import LYING_LEFT, LYING_RIGHT, H, Point, V, cta2034_plan, listening_window_plan
from spinscan.devices.simulators import UPRIGHT, SimRew, SimRig, SimTurntable
from spinscan.devices.turntable import Turntable
from spinscan.measure import process as proc
from spinscan.measure.run import LAY_STEP, UPRIGHT_STEP, Runner, RunSettings, RunState

P_REF = 20e-6


class SimOperator:
    """Does what a person would: stands or lays the simulated speaker as asked."""

    def __init__(self, rig, stop_after=None):
        self.rig = rig
        self.steps = []
        self.stop_after = stop_after

    def confirm(self, step):
        self.steps.append(step)
        if self.stop_after is not None and len(self.steps) > self.stop_after:
            return False
        if step.kind == UPRIGHT_STEP:
            self.rig.orientation = UPRIGHT
        elif step.kind == LAY_STEP:
            self.rig.orientation = step.lying_side
        return True


def make(plan, rig=None, **settings):
    rig = rig or SimRig()
    tt = Turntable(SimTurntable(rig), heartbeat=False)
    rew = SimRew(rig)
    state = RunState(plan, RunSettings(settle=0.0, **settings))
    return rig, tt, rew, state


def test_listening_window_run_records_every_point(tmp_path):
    rig, tt, rew, state = make(listening_window_plan("Test"))
    op = SimOperator(rig)
    Runner(tt, rew, state, op, tmp_path).run()
    assert sorted(state.records) == sorted(p.key for p in state.plan.points())
    assert [s.kind for s in op.steps] == [UPRIGHT_STEP, LAY_STEP, "near"]
    assert state.records["V-10"].title == "TestV-10"
    assert state.turntable["part_number"] == "MT360RUL"
    assert (tmp_path / "run.json").exists()
    assert rig.angle == pytest.approx(0.0)  # homed at the end


@pytest.mark.parametrize("side", [LYING_LEFT, LYING_RIGHT])
def test_vertical_angles_are_not_mirrored(tmp_path, side):
    """A tweeter above the woofer: at +30 (up) the two arrive in a different order than at -30."""
    plan = listening_window_plan("T")
    plan.passes[1].lying_side = side
    rig, tt, rew, state = make(plan, near_field=[])
    Runner(tt, rew, state, SimOperator(rig), tmp_path).run()
    irs, _near, _off = proc.collect(rew, state)
    out = proc.process(irs)
    for angle in (10, -10):
        truth = rig.speaker.free_field(out.freq, diffraction.point_direction(Point(V, angle)), rig.distance)
        sel = (out.freq > 1500) & (out.freq < 4000)
        err = np.abs(20 * np.log10(np.abs(out.responses[Point(V, angle)][sel]) / np.abs(truth[sel])))
        assert np.median(err) < 1.0


def test_stopped_run_continues_where_it_stopped(tmp_path):
    rig, tt, rew, state = make(listening_window_plan("T"), near_field=[])
    op = SimOperator(rig, stop_after=1)  # agrees to stand upright, refuses to lay it down
    Runner(tt, rew, state, op, tmp_path).run()
    assert sorted(state.records) == ["H+0", "H+30", "H-30"]
    again = RunState.load(tmp_path)
    Runner(tt, rew, again, SimOperator(rig), tmp_path).run()
    assert sorted(again.records) == sorted(p.key for p in again.plan.points())
    assert len(rew.items) == 5  # nothing measured twice


def test_failed_sweep_is_retried(tmp_path):
    rig, tt, rew, state = make(listening_window_plan("T"), near_field=[])
    rew.fail_next = 1
    Runner(tt, rew, state, SimOperator(rig), tmp_path).run()
    assert len(state.records) == 5
    assert any("sweep failed" in line for line in state.log)


def test_full_spin_on_the_simulated_speaker_matches_the_model(tmp_path):
    rig, tt, rew, state = make(cta2034_plan("Sim", step=10))
    Runner(tt, rew, state, SimOperator(rig), tmp_path).run()
    assert len(state.records) == 70
    irs, near, offset = proc.collect(rew, state)
    assert offset == pytest.approx(0.0, abs=0.5)  # the simulated IR is already in pascals
    out = proc.process(irs, near=near, offset_db=offset)
    for pt in (Point(H, 0), Point(H, 60), Point(V, -30)):
        truth = rig.speaker.free_field(out.freq, diffraction.point_direction(pt), rig.distance)
        db = out.db(pt)
        tdb = 20 * np.log10(np.abs(truth) / P_REF)
        for lo, hi in ((60, 250), (400, 1500), (2500, 12000)):
            sel = (out.freq > lo) & (out.freq < hi)
            assert np.median(np.abs(db[sel] - tdb[sel])) < 1.0, (pt, lo, hi)
    assert out.spin.sound_power is not None and out.spin.pir is not None
    assert out.score is not None
    assert out.merge.overlap_error_db < 1.0


def test_exports_round_trip(tmp_path):
    from spinscan.curve_files import read_curve_file
    from spinscan.measure import export

    rig, tt, rew, state = make(listening_window_plan("Ex"))
    Runner(tt, rew, state, SimOperator(rig), tmp_path / "run").run()
    irs, near, offset = proc.collect(rew, state)
    out = proc.process(irs, near=near, offset_db=offset)
    paths = export.export_all(out, tmp_path / "out", "Ex")
    names = sorted(p.name for p in paths)
    assert "Ex_hor_deg+030.frd" in names and "Ex_ver_deg-010.frd" in names and "Ex_summary.json" in names
    c = read_curve_file(tmp_path / "out" / "angles" / "Ex_hor_deg+000.frd")
    assert c.phase is not None
    assert np.allclose(c.mag, out.db(Point(H, 0)), atol=1e-4)
