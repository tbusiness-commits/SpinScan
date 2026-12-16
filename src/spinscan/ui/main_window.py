"""SpinScan's main window: ribbon, dockable panels, devices, the run, and the results."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QThread, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence, QShowEvent
from PySide6.QtWidgets import QDockWidget, QFileDialog, QLabel, QMainWindow, QMenu, QMessageBox, QTabWidget, QWidget

from spinscan import APP_NAME, __version__, icons, theme
from spinscan.core.angles import Point
from spinscan.devices.rew import Rew
from spinscan.devices.simulators import UPRIGHT, SimRew, SimRig, SimTurntable
from spinscan.devices.turntable import SerialTransport, Turntable
from spinscan.measure import export
from spinscan.measure import process as proc
from spinscan.measure.run import LAY_STEP, RUN_FILE, UPRIGHT_STEP, RunState, Step
from spinscan.ui.background import run_in_background
from spinscan.ui.panels import DockTitleBar, LogPanel
from spinscan.ui.result_views import AnglesPlot, PolarMap, ResultsPanel, SpinoramaPlot
from spinscan.ui.ribbon import Ribbon
from spinscan.ui.run_panel import RunPanel
from spinscan.ui.scrolling import PanelScrollArea
from spinscan.ui.setup_panel import SetupPanel
from spinscan.ui.workers import RunWorker, start_worker

LAYOUT_VERSION = 1
THEME_MODES = (("system", "Same as Windows", "system_theme"), ("light", "Light", "light_theme"),
               ("dark", "Dark", "dark_theme"))


def default_runs_folder() -> Path:
    docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation) or str(Path.home())
    return Path(docs) / "SpinScan"


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self.turntable: Turntable | None = None
        self.rew: Rew | SimRew | None = None
        self.rig: SimRig | None = None  # set when the simulated rig is connected
        self.state: RunState | None = None
        self.run_folder: Path | None = None
        self.result: proc.Processed | None = None
        self.runs_folder = Path(str(settings.value("runs/folder", default_runs_folder())))
        self._worker: RunWorker | None = None
        self._thread: QThread | None = None
        self._busy = ""  # what a background call is doing, or ""
        self._sizes_pending = True

        self.setDockOptions(QMainWindow.DockOption.AnimatedDocks | QMainWindow.DockOption.AllowNestedDocks
                            | QMainWindow.DockOption.AllowTabbedDocks)
        central = QWidget()
        central.hide()
        self.setCentralWidget(central)
        self.setTabPosition(Qt.DockWidgetArea.AllDockWidgetAreas, QTabWidget.TabPosition.North)

        self.setup_panel = SetupPanel()
        self.run_panel = RunPanel()
        self.spin_plot = SpinoramaPlot()
        self.angles_plot = AnglesPlot()
        self.polar_map = PolarMap()
        self.results_panel = ResultsPanel()
        self.log_panel = LogPanel()
        self.docks = {
            "setup": self._make_dock("setup", "Setup", PanelScrollArea(self.setup_panel)),
            "run": self._make_dock("run", "Run", self.run_panel),
            "spinorama": self._make_dock("spinorama", "Spinorama", self.spin_plot),
            "angles": self._make_dock("angles", "Angles", self.angles_plot),
            "polar": self._make_dock("polar", "Polar Map", self.polar_map),
            "results": self._make_dock("results", "Score and Notes", PanelScrollArea(self.results_panel)),
            "log": self._make_dock("log", "Log", self.log_panel),
        }
        self.setup_panel.load(settings)
        self.setup_panel.changed.connect(self._on_setup_changed)
        self.run_panel.continueClicked.connect(lambda: self._answer(True))
        self.run_panel.stopClicked.connect(self.stop)

        self.commands: dict[str, QAction] = {}
        self._build_commands()
        self.ribbon = self._build_ribbon()
        self.setMenuWidget(self.ribbon)
        self._path_label = QLabel()
        self.statusBar().addWidget(self._path_label, 1)
        self.set_theme_mode(str(settings.value("appearance/theme", "dark")))
        self.resize(1400, 860)
        self.reset_layout()
        self._restore_window_state()
        self._update_commands()
        self._show_plan()
        self.setWindowTitle(APP_NAME)
        self.log(f"{APP_NAME} {__version__} started.")

    # ----- building -----

    def _make_dock(self, key: str, title: str, widget: QWidget) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setObjectName(f"dock_{key}")
        dock.setWidget(widget)
        dock.setTitleBarWidget(DockTitleBar(dock))
        for signal in (dock.dockLocationChanged, dock.topLevelChanged, dock.visibilityChanged):
            signal.connect(self._schedule_dock_titles)
        return dock

    def _schedule_dock_titles(self, *_args: object) -> None:
        QTimer.singleShot(0, self, self.update_dock_titles)

    def update_dock_titles(self) -> None:
        for dock in self.docks.values():
            bar = dock.titleBarWidget()
            if isinstance(bar, DockTitleBar):
                bar.set_in_tab_group(bool(self.tabifiedDockWidgets(dock)) and not dock.isFloating())

    def _command(self, key: str, text: str, slot: Callable[[], object], icon_name: str | None = None,
                 shortcut: str | QKeySequence.StandardKey | None = None, tooltip: str = "") -> QAction:
        action = QAction(text, self)
        if icon_name:
            icons.set_icon(action, icon_name)
        if shortcut is not None:
            if isinstance(shortcut, QKeySequence.StandardKey):
                action.setShortcuts(QKeySequence.keyBindings(shortcut))
            else:
                action.setShortcut(QKeySequence(shortcut))
        if tooltip:
            action.setToolTip(tooltip)
        action.triggered.connect(lambda _checked=False: slot())
        self.addAction(action)
        self.commands[key] = action
        return action

    def _build_commands(self) -> None:
        keys = QKeySequence.StandardKey
        c = self._command
        c("new_run", "New Run", self.new_run, "new", keys.New,
          "Start a new run with the angles and settings in the Setup panel. It is saved in its own folder.")
        c("open_run", "Open Run...", self.open_run_dialog, "open", keys.Open,
          "Open a run folder (run.json) to continue it or to process it again.")
        c("connect", "Connect", self.connect_devices, "connect", tooltip="Connect the turntable and REW.")
        c("simulate", "Simulated Rig", self.connect_simulated, "speaker",
          "A simulated turntable, REW and 2-way speaker, to try SpinScan with no hardware.")
        c("disconnect", "Disconnect", self.disconnect_devices, "exit")
        c("start", "Start", self.start, "measure", "F5", "Measure every angle still to do (continues a stopped run).")
        c("stop", "Stop", self.stop, "stop", "Esc", "Stop after the current move or sweep. The run can continue later.")
        c("home", "Turntable to 0", self.home_turntable, "home", tooltip="Turn the table back to its 0 degree mark.")
        c("process", "Process", self.process, "process", "F9",
          "Gate, join the near-field low end and work out the spinorama from the measurements in REW.")
        c("export_vituixcad", "Angle Files (VituixCAD names)", lambda: self.export("vituixcad"), "export",
          tooltip="One FRD file per angle with phase, named Name_hor_deg+010.frd. Speaker Design Suite reads them too.")
        c("export_rew", "Angle Files (REW names)", lambda: self.export("rew"), "export",
          tooltip="One FRD file per angle with phase, named NameH+10.frd.")
        c("reset_layout", "Reset Layout", self.reset_layout, "reset")
        c("about", "About", self.about, "about")
        c("exit", "Exit", self.close, "exit", keys.Quit)

    def _build_ribbon(self) -> Ribbon:
        c = self.commands
        ribbon = Ribbon(compact=True)
        file_menu = QMenu(ribbon)
        for key in ("new_run", "open_run", None, "export_vituixcad", "export_rew", None, "exit"):
            if key is None:
                file_menu.addSeparator()
            else:
                file_menu.addAction(c[key])
        ribbon.set_file_menu(file_menu)

        home = ribbon.add_page("Home")
        run = home.add_group("Run")
        run.add_large(c["new_run"], "New\nRun")
        run.add_large(c["open_run"], "Open\nRun")
        devices = home.add_group("Devices")
        devices.add_large(c["connect"], "Connect")
        devices.add_large(c["simulate"], "Simulated\nRig")
        devices.add_small(c["disconnect"], "Disconnect")

        measure = ribbon.add_page("Measure")
        go = measure.add_group("Measure")
        go.add_large(c["start"], "Start")
        go.add_large(c["stop"], "Stop")
        table = measure.add_group("Turntable")
        table.add_large(c["home"], "Turntable\nto 0")

        results = ribbon.add_page("Results")
        work = results.add_group("Work Out")
        work.add_large(c["process"], "Process")
        out = results.add_group("Export")
        out.add_large(c["export_vituixcad"], "VituixCAD\nFiles")
        out.add_large(c["export_rew"], "REW\nNames")

        view = ribbon.add_page("View")
        panels_menu = QMenu(ribbon)
        for dock in self.docks.values():
            panels_menu.addAction(dock.toggleViewAction())
        view.add_group("Panels").add_large(self._command("panels", "Panels", lambda: None, "layout"), "Panels",
                                           menu=panels_menu)
        view.add_group("Layout").add_large(c["reset_layout"], "Reset\nLayout")
        theme_menu = QMenu(ribbon)
        for mode, label, icon in THEME_MODES:
            action = theme_menu.addAction(label)
            icons.set_icon(action, icon)
            action.triggered.connect(lambda _c=False, m=mode: self.set_theme_mode(m))
        view.add_group("Theme").add_large(self._command("theme", "Theme", lambda: None, "dark_theme"), "Theme",
                                          menu=theme_menu)
        help_page = ribbon.add_page("Help")
        help_page.add_group("About").add_large(c["about"], "About")
        return ribbon

    def reset_layout(self) -> None:
        d = self.docks
        for dock in d.values():
            self.removeDockWidget(dock)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, d["setup"])
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, d["spinorama"])
        self.splitDockWidget(d["spinorama"], d["run"], Qt.Orientation.Horizontal)
        self.tabifyDockWidget(d["spinorama"], d["angles"])
        self.tabifyDockWidget(d["angles"], d["polar"])
        self.tabifyDockWidget(d["run"], d["results"])
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, d["log"])
        for dock in d.values():
            dock.setFloating(False)
            dock.show()
        d["spinorama"].raise_()
        d["run"].raise_()
        if self.isVisible():
            self._apply_default_sizes()
        else:
            self._sizes_pending = True

    def _apply_default_sizes(self) -> None:
        d = self.docks
        self.resizeDocks([d["setup"], d["spinorama"], d["run"]], [380, max(self.width() - 780, 400), 400],
                         Qt.Orientation.Horizontal)
        log_h = d["log"].sizeHint().height()
        self.resizeDocks([d["spinorama"], d["log"]], [max(self.height() - log_h, 300), log_h], Qt.Orientation.Vertical)
        self._sizes_pending = False

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt name)
        super().showEvent(event)
        if self._sizes_pending:
            QTimer.singleShot(0, self, self._apply_default_sizes)

    def _restore_window_state(self) -> None:
        if int(self._settings.value("window/layout_version", 0)) != LAYOUT_VERSION:
            return
        geometry = self._settings.value("window/geometry")
        state = self._settings.value("window/state")
        if geometry is not None:
            self.restoreGeometry(geometry)
        if state is not None and self.restoreState(state, LAYOUT_VERSION):
            self._sizes_pending = False

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt name)
        if self._worker is not None:
            if QMessageBox.question(self, "Stop the run?", "A run is going. Stop it and close SpinScan? "
                                    "It can continue from the next angle later.") != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.stop()
        self.setup_panel.save(self._settings)
        self._settings.setValue("window/layout_version", LAYOUT_VERSION)
        self._settings.setValue("window/geometry", self.saveGeometry())
        self._settings.setValue("window/state", self.saveState(LAYOUT_VERSION))
        self.disconnect_devices()
        super().closeEvent(event)

    # ----- small helpers -----

    def log(self, text: str, level: str = "info") -> None:
        self.log_panel.log(text, level)

    def set_theme_mode(self, mode: str) -> None:
        theme.set_mode(mode)
        self._settings.setValue("appearance/theme", mode)

    def is_running(self) -> bool:
        return self._worker is not None

    def _update_commands(self) -> None:
        running = self.is_running()
        connected = self.turntable is not None and self.rew is not None
        busy = bool(self._busy)
        c = self.commands
        c["start"].setEnabled(connected and not running and not busy)
        c["stop"].setEnabled(running)
        c["home"].setEnabled(connected and not running and not busy)
        c["connect"].setEnabled(not running and not busy)
        c["simulate"].setEnabled(not running and not busy)
        c["disconnect"].setEnabled(connected and not running and not busy)
        c["new_run"].setEnabled(not running)
        c["open_run"].setEnabled(not running)
        c["process"].setEnabled(self.rew is not None and self.state is not None and bool(self.state.records)
                                and not running and not busy)
        for key in ("export_vituixcad", "export_rew"):
            c[key].setEnabled(self.result is not None and not busy)
        self._path_label.setText(str(self.run_folder) if self.run_folder else "No run yet. Press Start or New Run.")

    def _show_plan(self) -> None:
        plan = self.state.plan if self.state else self.setup_panel.plan()
        done = set(self.state.records) if self.state else set()
        self.run_panel.show_plan(plan, done)

    def _on_setup_changed(self) -> None:
        if self.state is None or not self.state.records:
            self.state = None  # nothing measured yet: the next Start uses the new setup
        self._show_plan()

    def _background(self, what: str, fn: Callable[[], object], on_done: Callable[[object], None]) -> None:
        self._busy = what
        self._update_commands()
        self.log(what + "...")

        def done(result: object) -> None:
            self._busy = ""
            on_done(result)
            self._update_commands()

        def failed(message: str) -> None:
            self._busy = ""
            self.log(f"{what} failed: {message}", "error")
            self.run_panel.set_idle(f"{what} failed: {message}", "critical")
            self._update_commands()

        run_in_background(self, fn, done, failed)

    # ----- devices -----

    def connect_devices(self) -> None:
        port = self.setup_panel.port_name()
        url = self.setup_panel.rew_url.text().strip()
        if not port:
            self.log("Choose the turntable's serial port in the Setup panel first.", "warning")
            return
        self.disconnect_devices()

        def connect() -> tuple[Turntable, Rew, str]:
            rew = Rew(url)
            version = rew.version()  # raises with a plain message when REW is not there
            table = Turntable(SerialTransport(port), log=self._serial_log)
            table.hello()
            return table, rew, version

        self._background("Connecting", connect, self._on_connected)

    def _serial_log(self, direction: str, text: str) -> None:
        if direction == "error":
            QTimer.singleShot(0, self, lambda: self.log(text, "warning"))

    def _on_connected(self, result: object) -> None:
        table, rew, version = result  # type: ignore[misc]
        self.turntable, self.rew, self.rig = table, rew, None
        ident = table.identity
        name = " ".join(x for x in (ident.part_number, ident.firmware) if x) or "connected"
        self.setup_panel.set_device_status(f"Turntable {name}", f"REW {version}", True, True)
        self.log(f"Connected: turntable {name}, REW {version}.")
        self.run_panel.set_idle("Ready. Press Start to measure.", "good")

    def connect_simulated(self) -> None:
        self.disconnect_devices()
        self.rig = SimRig(distance=self.setup_panel.distance.value(), floor_height=self.setup_panel.floor.value())
        self.rig.move_speed = 0.002
        self.turntable = Turntable(SimTurntable(self.rig), heartbeat=False)
        self.turntable.hello()
        self.rew = SimRew(self.rig)
        self.setup_panel.set_device_status("Simulated turntable", "Simulated REW", True, True)
        self.log("Simulated rig connected: a 2-way speaker on a 200 x 340 mm baffle, nothing real moves.")
        self.run_panel.set_idle("Simulated rig ready. Press Start to measure.", "good")
        self._update_commands()

    def disconnect_devices(self) -> None:
        if self.turntable is not None:
            self.turntable.close()
        self.turntable = None
        self.rew = None
        self.rig = None
        self.setup_panel.set_device_status("Not connected", "Not connected")
        self._update_commands()

    def home_turntable(self) -> None:
        table = self.turntable
        if table is None:
            return
        self._background("Turning the table to 0", table.home, lambda _r: self.log("The turntable is at 0."))

    # ----- the run -----

    def new_run(self) -> None:
        self.state = None
        self.run_folder = None
        self.result = None
        self._set_result(None)
        self._show_plan()
        self._update_commands()
        self.log("New run: the next Start measures with the current setup.")

    def open_run_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Open Run Folder", str(self.runs_folder))
        if folder:
            self.open_run(folder)

    def open_run(self, folder: str | Path) -> None:
        folder = Path(folder)
        if not (folder / RUN_FILE).exists():
            self.log(f"There is no {RUN_FILE} in {folder}.", "warning")
            return
        try:
            self.state = RunState.load(folder)
        except (OSError, ValueError, KeyError) as exc:
            self.log(f"Could not open the run: {exc}", "error")
            return
        self.run_folder = folder
        left = len(self.state.remaining())
        self.log(f"Opened {folder.name}: {len(self.state.records)} measured, {left} to do.")
        self._show_plan()
        self._update_commands()

    def _new_state(self) -> None:
        plan = self.setup_panel.plan()
        self.state = RunState(plan, self.setup_panel.run_settings())
        stamp = datetime.now().strftime("%Y-%m-%d %H%M")
        self.run_folder = self.runs_folder / f"{plan.name} {stamp}"
        self.log(f"New run in {self.run_folder}.")

    def start(self) -> None:
        if self.turntable is None or self.rew is None or self.is_running():
            return
        if self.state is None or (not self.state.remaining() and self.state.finished):
            self._new_state()
        assert self.state is not None and self.run_folder is not None
        self.state.settings.settle = self.setup_panel.settle.value()
        if self.rig is not None:
            self.state.settings.settle = min(self.state.settings.settle, 0.05)  # nothing real sways
        self._worker = RunWorker(self.turntable, self.rew, self.state, str(self.run_folder))
        self._worker.stepRequested.connect(self._on_step)
        self._worker.event.connect(self._on_run_event)
        self._worker.finished.connect(self._on_run_finished)
        self._worker.failed.connect(self._on_run_failed)
        self._thread = start_worker(self._worker, self)
        self._thread.finished.connect(self._on_thread_finished)
        self._update_commands()

    def stop(self) -> None:
        if self._worker is not None:
            self._worker.stop()
            self.run_panel.close_prompt()
            self.log("Stopping...")

    def _answer(self, go_on: bool) -> None:
        if self._worker is not None:
            self._worker.answer(go_on)

    def _on_step(self, step: Step) -> None:
        if self.rig is not None:  # the simulated speaker does what the step asks at once
            if step.kind == UPRIGHT_STEP:
                self.rig.orientation = UPRIGHT
            elif step.kind == LAY_STEP:
                self.rig.orientation = step.lying_side
        self.run_panel.ask(step)
        self.docks["run"].raise_()

    def _on_run_event(self, kind: str, data: dict) -> None:
        if kind == "log":
            self.log(data["text"].split(" ", 1)[1] if " " in data["text"] else data["text"])
        elif kind == "point" and self.state is not None:
            point: Point = data["point"]
            self.run_panel.show_point(point, data["phase"], data.get("warnings"))
            self.run_panel.show_plan(self.state.plan, set(self.state.records), point)

    def _on_run_finished(self, state: RunState) -> None:
        if state.finished and not state.remaining():
            self.run_panel.set_idle("Run finished. Press Process to work out the spinorama.", "good")
        else:
            self.run_panel.set_idle(f"Stopped with {len(state.remaining())} angles to do. Start continues.", "warning")

    def _on_run_failed(self, message: str) -> None:
        self.run_panel.set_idle(f"The run stopped: {message}", "critical")
        self.log(f"The run stopped: {message}", "error")

    def _on_thread_finished(self) -> None:
        self._worker = None
        self._thread = None
        self.run_panel.close_prompt()
        self._show_plan()
        self._update_commands()

    def wait_for_run(self, timeout_ms: int = 60000) -> None:
        """For tests: wait until the run's thread has ended."""
        thread = self._thread
        if thread is not None:
            thread.wait(timeout_ms)

    # ----- results -----

    def process(self) -> None:
        rew, state = self.rew, self.state
        if rew is None or state is None:
            return
        settings = self.setup_panel.process_settings()

        def work() -> proc.Processed:
            irs, near, offset = proc.collect(rew, state)
            return proc.process(irs, settings, near, offset, mirror=state.plan.mirror_horizontal)

        self._background("Processing", work, self._on_processed)

    def _on_processed(self, result: object) -> None:
        assert isinstance(result, proc.Processed)
        self._set_result(result)
        s = result.score
        if s is not None:
            self.log(f"Processed: preference score {s.pref:.2f} ({s.pref_with_sub:.2f} with a subwoofer).")
        else:
            self.log("Processed. The score needs the full set of angles.")
        self.docks["spinorama"].raise_()
        self.docks["results"].raise_()

    def _set_result(self, result: proc.Processed | None) -> None:
        self.result = result
        for view in (self.spin_plot, self.angles_plot, self.polar_map, self.results_panel):
            view.set_result(result)
        self._update_commands()

    def export(self, preset: str) -> list[Path]:
        if self.result is None or self.state is None:
            return []
        folder = (self.run_folder or self.runs_folder) / "export"
        try:
            paths = export.export_all(self.result, folder, self.state.plan.name, preset)
        except OSError as exc:
            self.log(f"Export failed: {exc}", "error")
            return []
        self.log(f"Exported {len(paths)} files to {folder}.")
        return paths

    def about(self) -> None:
        QMessageBox.about(self, f"About {APP_NAME}",
                          f"{APP_NAME} {__version__}\n\nAutomatic loudspeaker polar measurements and "
                          "CTA-2034-A spinorama charts, with Room EQ Wizard and a programmable turntable.")
