"""The window end to end on the simulated rig: connect, run with the guided steps, process, export."""

import pytest
from PySide6.QtCore import QSettings

from spinscan.ui.main_window import MainWindow


@pytest.fixture
def window(qapp, tmp_path, qtbot):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings)
    w.runs_folder = tmp_path / "runs"
    qtbot.addWidget(w)
    w.show()
    yield w
    w.stop()
    w.wait_for_run()


def answer_steps(window, qtbot, until):
    """Press Continue on every guided step until `until()` is true."""
    def check():
        if window.run_panel.prompt.isVisible():
            window.run_panel.continue_button.click()
        assert until()
    qtbot.waitUntil(check, timeout=60000)


def test_simulated_run_process_and_export(window, qtbot):
    w = window
    w.setup_panel.plan_kind.setCurrentIndex(1)  # listening window only: quick
    w.connect_simulated()
    assert w.commands["start"].isEnabled()
    w.start()
    answer_steps(w, qtbot, lambda: w._worker is None)
    assert w.state is not None and not w.state.remaining()
    assert "woofer" in w.state.near
    assert (w.run_folder / "run.json").exists()
    w.process()
    qtbot.waitUntil(lambda: w.result is not None, timeout=60000)
    assert w.spin_plot.series()  # the listening window and on axis at least
    assert w.polar_map.matrix() is not None
    paths = w.export("vituixcad")
    assert any(p.name == "Speaker_hor_deg+030.frd" for p in paths)


def test_stop_at_a_step_keeps_the_run(window, qtbot):
    w = window
    w.setup_panel.plan_kind.setCurrentIndex(1)
    w.connect_simulated()
    w.start()
    qtbot.waitUntil(lambda: w.run_panel.prompt.isVisible(), timeout=10000)
    w.run_panel.stop_button.click()
    qtbot.waitUntil(lambda: w._worker is None, timeout=10000)
    assert w.state is not None and w.state.remaining()
    assert w.commands["start"].isEnabled()
