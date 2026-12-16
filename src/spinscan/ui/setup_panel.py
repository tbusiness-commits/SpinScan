"""The Setup panel: devices, the speaker, what to measure, and the room check."""

from __future__ import annotations

from PySide6.QtCore import QSettings, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from spinscan.core import diffraction, gating, geometry, nearfield
from spinscan.core.angles import LYING_LEFT, LYING_RIGHT, Plan, cta2034_plan, listening_window_plan
from spinscan.devices import turntable as tt
from spinscan.devices.rew import DEFAULT_URL
from spinscan.measure.process import ProcessSettings
from spinscan.measure.run import NearSourceSpec, RunSettings
from spinscan.ui.editing import status_line
from spinscan.ui.panels import PANEL_MARGINS, Panel, heading, muted_label

FULL, WINDOW = "full", "window"


def _number(value: float, low: float, high: float, decimals: int = 0, step: float = 1.0,
            unit: str = "") -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(low, high)
    box.setDecimals(decimals)
    box.setSingleStep(step)
    box.setValue(value)
    if unit:
        box.setSuffix(" " + unit)
    box.setMinimumWidth(110)
    return box


class SetupPanel(Panel):
    changed = Signal()
    connectRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*PANEL_MARGINS)
        layout.setSpacing(8)

        # Devices
        layout.addWidget(heading("Devices"))
        devices = QFormLayout()
        self.port = QComboBox()
        self.port.setEditable(True)
        self.port.setToolTip("The turntable's serial port (a CH340 USB adapter on the ComXim tables).")
        refresh = QPushButton("Find")
        refresh.setToolTip("Look for serial ports again")
        refresh.clicked.connect(self.refresh_ports)
        port_row = QWidget()
        pr = QHBoxLayout(port_row)
        pr.setContentsMargins(0, 0, 0, 0)
        pr.addWidget(self.port, 1)
        pr.addWidget(refresh)
        devices.addRow("Turntable port", port_row)
        self.rew_url = QLineEdit(DEFAULT_URL)
        self.rew_url.setToolTip("REW must be started with its API switched on (REW -api, or Preferences, API).")
        devices.addRow("REW address", self.rew_url)
        self.turntable_status = QLabel()
        self.rew_status = QLabel()
        devices.addRow("Turntable", self.turntable_status)
        devices.addRow("REW", self.rew_status)
        layout.addLayout(devices)
        self.set_device_status("Not connected", "Not connected")

        # Speaker
        layout.addWidget(heading("Speaker"))
        speaker = QFormLayout()
        self.name = QLineEdit("Speaker")
        self.name.setToolTip("Used in REW's measurement names and the exported file names.")
        speaker.addRow("Name", self.name)
        self.baffle_w = _number(200, 50, 2000, unit="mm")
        self.baffle_h = _number(340, 50, 3000, unit="mm")
        speaker.addRow("Baffle width", self.baffle_w)
        speaker.addRow("Baffle height", self.baffle_h)
        self.axis_x = _number(100, 0, 2000, unit="mm")
        self.axis_y = _number(270, 0, 3000, unit="mm")
        self.axis_depth = _number(0, 0, 500, unit="mm")
        self.axis_x.setToolTip("Where the rotation axis meets the baffle, from its left edge (seen from the front). "
                               "Put it under the tweeter.")
        self.axis_y.setToolTip("Height of the rotation axis point above the baffle's bottom edge "
                               "(the tweeter's centre).")
        self.axis_depth.setToolTip("How far the rotation axis is behind the baffle. Keep it within 1 to 2 cm.")
        speaker.addRow("Axis from left", self.axis_x)
        speaker.addRow("Axis from bottom", self.axis_y)
        speaker.addRow("Axis behind baffle", self.axis_depth)
        layout.addLayout(speaker)

        # Low end
        layout.addWidget(heading("Low end"))
        low = QFormLayout()
        self.near_on = QCheckBox("Measure the woofer up close (near-field)")
        self.near_on.setChecked(True)
        self.near_on.setToolTip("Needed for correct curves below about 300 Hz. One extra measurement at the end.")
        low.addRow(self.near_on)
        self.woofer_d = _number(130, 10, 600, unit="mm")
        self.woofer_d.setToolTip("Effective cone diameter (from Sd: 2 x square root of Sd / pi).")
        self.woofer_x = _number(100, 0, 2000, unit="mm")
        self.woofer_y = _number(110, 0, 3000, unit="mm")
        low.addRow("Woofer diameter", self.woofer_d)
        low.addRow("Woofer from left", self.woofer_x)
        low.addRow("Woofer from bottom", self.woofer_y)
        self.overlap_low = _number(350, 100, 2000, unit="Hz")
        self.overlap_high = _number(700, 150, 4000, unit="Hz")
        low.addRow("Join from", self.overlap_low)
        low.addRow("Join to", self.overlap_high)
        layout.addLayout(low)

        # Plan
        layout.addWidget(heading("Angles"))
        plan = QFormLayout()
        self.plan_kind = QComboBox()
        self.plan_kind.addItem("Full spinorama (CTA-2034-A)", FULL)
        self.plan_kind.addItem("Listening window only (5 angles)", WINDOW)
        plan.addRow("Measure", self.plan_kind)
        self.step = QComboBox()
        self.step.addItem("10 degrees", 10)
        self.step.addItem("5 degrees", 5)
        plan.addRow("Step", self.step)
        self.mirror = QCheckBox("One side only (left and right are the same)")
        self.mirror.setToolTip("Measures 0 to 180 degrees horizontally and copies them to the other side.")
        plan.addRow(self.mirror)
        self.lying = QComboBox()
        self.lying.addItem("Lying on its left side", LYING_LEFT)
        self.lying.addItem("Lying on its right side", LYING_RIGHT)
        self.lying.setToolTip("For the vertical angles the speaker lies on one side panel. This sets which way "
                              "is up, so floor and ceiling angles are never swapped.")
        plan.addRow("Vertical angles", self.lying)
        self.settle = _number(3, 0, 30, 1, 0.5, "s")
        self.settle.setToolTip("Wait after each move before the sweep, so the speaker has stopped swaying.")
        plan.addRow("Wait after moving", self.settle)
        self.count = muted_label()
        plan.addRow(self.count)
        layout.addLayout(plan)

        # Room check
        layout.addWidget(heading("Room check"))
        room = QFormLayout()
        self.distance = _number(1.5, 0.3, 10, 2, 0.05, "m")
        self.distance.setToolTip("From the rotation axis to the microphone.")
        self.floor = _number(1.6, 0.2, 5, 2, 0.05, "m")
        self.floor.setToolTip("Height of the tweeter (and microphone) above the floor.")
        self.ceiling = _number(1.0, 0.2, 5, 2, 0.05, "m")
        self.ceiling.setToolTip("Distance from the tweeter up to the ceiling.")
        room.addRow("Mic distance", self.distance)
        room.addRow("Above the floor", self.floor)
        room.addRow("Below the ceiling", self.ceiling)
        self.gate = _number(6.0, 1.0, 50, 1, 0.1, "ms")
        self.gate.setToolTip("How long after the direct sound each measurement is kept.")
        room.addRow("Gate", self.gate)
        self.room_text = QLabel()
        self.room_text.setWordWrap(True)
        room.addRow(self.room_text)
        layout.addLayout(room)
        layout.addStretch()

        for box in (self.baffle_w, self.baffle_h, self.axis_x, self.axis_y, self.axis_depth, self.woofer_d,
                    self.woofer_x, self.woofer_y, self.overlap_low, self.overlap_high, self.settle,
                    self.distance, self.floor, self.ceiling, self.gate):
            box.valueChanged.connect(self._on_changed)
        for combo in (self.plan_kind, self.step, self.lying):
            combo.currentIndexChanged.connect(self._on_changed)
        self.mirror.toggled.connect(self._on_changed)
        self.near_on.toggled.connect(self._on_changed)
        self.name.editingFinished.connect(self._on_changed)
        self.refresh_ports()
        self._update_checks()

    # ----- values -----

    def refresh_ports(self) -> None:
        current = self.port.currentText()
        self.port.clear()
        for device, description in tt.list_ports():
            self.port.addItem(f"{device}  ({description})" if description != device else device, device)
        if current:
            self.port.setEditText(current)

    def port_name(self) -> str:
        data = self.port.currentData()
        text = self.port.currentText().strip()
        if data and self.port.itemText(self.port.currentIndex()) == text:
            return str(data)
        return text.split("  (")[0]

    def speaker_name(self) -> str:
        cleaned = "".join(ch for ch in self.name.text().strip() if ch.isalnum() or ch in "-_")
        return cleaned or "Speaker"

    def plan(self) -> Plan:
        name = self.speaker_name()
        if self.plan_kind.currentData() == WINDOW:
            plan = listening_window_plan(name)
            plan.passes[1].lying_side = str(self.lying.currentData())
            return plan
        return cta2034_plan(name, int(self.step.currentData()), self.mirror.isChecked(), str(self.lying.currentData()))

    def run_settings(self) -> RunSettings:
        near = []
        if self.near_on.isChecked():
            near.append(NearSourceSpec("woofer", self.woofer_d.value() / 1000, self.woofer_x.value() / 1000,
                                       self.woofer_y.value() / 1000))
        return RunSettings(settle=self.settle.value(), near_field=near)

    def process_settings(self) -> ProcessSettings:
        return ProcessSettings(
            gate_length=self.gate.value() / 1000,
            distance=self.distance.value(),
            baffle=diffraction.Baffle(self.baffle_w.value() / 1000, self.baffle_h.value() / 1000),
            axis=(self.axis_x.value() / 1000, self.axis_y.value() / 1000, self.axis_depth.value() / 1000),
            overlap=(self.overlap_low.value(), self.overlap_high.value()),
        )

    def set_device_status(self, turntable: str, rew: str, turntable_ok: bool = False, rew_ok: bool = False) -> None:
        self.turntable_status.setText(status_line("good" if turntable_ok else "warning", turntable))
        self.rew_status.setText(status_line("good" if rew_ok else "warning", rew))

    # ----- checks -----

    def _on_changed(self, *_args: object) -> None:
        self._update_checks()
        self.changed.emit()

    def _update_checks(self) -> None:
        plan = self.plan()
        self.count.setText(f"{plan.count()} measurements"
                           + (" plus 1 near-field" if self.near_on.isChecked() else "") + ".")
        d = self.distance.value()
        first = gating.first_reflection(d, self.floor.value(), self.ceiling.value())
        gate_s = self.gate.value() / 1000
        lines = [f"First reflection {first * 1000:.1f} ms after the direct sound."]
        status = "good"
        if gate_s > first - 0.0002:
            lines.append(f"The gate is longer than that: shorten it to {max(first * 1000 - 0.3, 1):.1f} ms or less.")
            status = "critical"
        lines.append(f"Gated curves are trusted from about {2 / gate_s:.0f} Hz.")
        baffle_step = diffraction.baffle_step_frequency(self.baffle_w.value() / 1000)
        lines.append(f"Baffle step around {baffle_step:.0f} Hz.")
        if self.near_on.isChecked():
            limit = nearfield.upper_limit(self.woofer_d.value() / 1000)
            lo, hi = self.overlap_low.value(), self.overlap_high.value()
            if lo < 2 / gate_s or hi > limit or lo >= hi:
                lines.append(f"The join should sit between {2 / gate_s:.0f} Hz (gate) and {limit:.0f} Hz "
                             "(near-field limit for this woofer).")
                status = "warning" if status == "good" else status
        else:
            lines.append("Without the near-field step, curves below that are not trustworthy.")
            status = "warning" if status == "good" else status
        err = geometry.axis_offset_error(self.axis_depth.value() / 1000, d, 90)
        if abs(err.level_db) > 0.5:
            lines.append(f"The axis is far behind the baffle: about {abs(err.level_db):.1f} dB error "
                         "at 90 degrees.")
            status = "warning" if status == "good" else status
        word = {"good": "Room check passed. ", "warning": "Room check: please look. ",
                "critical": "Room check failed. "}
        self.room_text.setText(status_line(status, " ".join(lines), word[status]))

    # ----- remembered between runs -----

    def save(self, settings: QSettings) -> None:
        settings.beginGroup("setup")
        settings.setValue("port", self.port_name())
        settings.setValue("rew_url", self.rew_url.text())
        settings.setValue("name", self.name.text())
        for key, box in self._boxes().items():
            settings.setValue(key, box.value())
        settings.setValue("plan", self.plan_kind.currentData())
        settings.setValue("step", self.step.currentData())
        settings.setValue("lying", self.lying.currentData())
        settings.setValue("mirror", self.mirror.isChecked())
        settings.setValue("near", self.near_on.isChecked())
        settings.endGroup()

    def load(self, settings: QSettings) -> None:
        settings.beginGroup("setup")
        try:
            if settings.contains("port"):
                self.port.setEditText(str(settings.value("port")))
            self.rew_url.setText(str(settings.value("rew_url", DEFAULT_URL)))
            self.name.setText(str(settings.value("name", "Speaker")))
            for key, box in self._boxes().items():
                if settings.contains(key):
                    box.setValue(float(settings.value(key)))
            for combo, key in ((self.plan_kind, "plan"), (self.step, "step"), (self.lying, "lying")):
                if settings.contains(key):
                    i = combo.findData(type(combo.currentData())(settings.value(key)))
                    if i >= 0:
                        combo.setCurrentIndex(i)
            self.mirror.setChecked(str(settings.value("mirror", "false")).lower() == "true")
            self.near_on.setChecked(str(settings.value("near", "true")).lower() == "true")
        finally:
            settings.endGroup()
        self._update_checks()

    def _boxes(self) -> dict[str, QDoubleSpinBox]:
        return {"baffle_w": self.baffle_w, "baffle_h": self.baffle_h, "axis_x": self.axis_x, "axis_y": self.axis_y,
                "axis_depth": self.axis_depth, "woofer_d": self.woofer_d, "woofer_x": self.woofer_x,
                "woofer_y": self.woofer_y, "overlap_low": self.overlap_low, "overlap_high": self.overlap_high,
                "settle": self.settle, "distance": self.distance, "floor": self.floor, "ceiling": self.ceiling,
                "gate": self.gate}
