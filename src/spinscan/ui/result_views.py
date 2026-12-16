"""Result views: the spinorama chart, every angle's curve, the polar map and the score."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from spinscan import smoothing, theme
from spinscan.core.angles import PLANE_LABELS, H, Point, V
from spinscan.measure.process import Processed
from spinscan.ui.editing import rich, status_line
from spinscan.ui.panels import PANEL_MARGINS, Panel, heading, muted_label
from spinscan.ui.plots import FrequencyAxis, FrequencyPlot, Series, _axis_label, _style_plot

SPIN_CURVES = ("On axis", "Listening window", "Early reflections", "Sound power", "Predicted in-room")
DI_CURVES = ("Early reflections DI", "Sound power DI")
SPIN, DI, BOUNCES = "spin", "di", "bounces"


def _colors() -> tuple[str, ...]:
    return theme.current().curve_colors


class SpinoramaPlot(FrequencyPlot):
    phase_available = False
    fit_range_hz = (20.0, 20000.0)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Level (dB SPL)", "Level", "dB")
        self.result: Processed | None = None
        self.show_combo = QComboBox()
        self.show_combo.addItem("Spinorama", SPIN)
        self.show_combo.addItem("Directivity index", DI)
        self.show_combo.addItem("Early reflection parts", BOUNCES)
        self.show_combo.currentIndexChanged.connect(self.refresh)
        self.toolbar.insertWidget(0, self.show_combo)
        self.apply_theme()

    def set_result(self, result: Processed | None) -> None:
        self.result = result
        self._had_data = False
        self.refresh()

    def empty_text(self) -> str:
        return "No results yet. Measure, or open a run, then press Process."

    def series(self) -> list[Series]:
        r = self.result
        if r is None or r.spin is None:
            return []
        colors = _colors()
        kind = self.show_combo.currentData()
        curves = r.spin.curves()
        if kind == BOUNCES:
            items = list(r.spin.bounces.items())
        else:
            names = SPIN_CURVES if kind == SPIN else DI_CURVES
            items = [(n, curves[n]) for n in names if n in curves]
        return [Series(name, colors[i % len(colors)], r.freq, values, "dB") for i, (name, values) in enumerate(items)]


class AnglesPlot(FrequencyPlot):
    fit_range_hz = (20.0, 20000.0)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Level (dB SPL)", "Level", "dB")
        self.result: Processed | None = None
        self.plane = QComboBox()
        self.plane.addItem(PLANE_LABELS[H], H)
        self.plane.addItem(PLANE_LABELS[V], V)
        self.side = QComboBox()
        self.side.addItem("Front, 0 to 90 degrees", "front")
        self.side.addItem("Back, 90 to 180 degrees", "back")
        self.side.addItem("All angles", "all")
        self.normalize = QCheckBox("Against on axis")
        self.normalize.setToolTip("Show each angle as the difference from the on-axis curve.")
        for w in (self.plane, self.side):
            w.currentIndexChanged.connect(self.refresh)
        self.normalize.toggled.connect(self._on_normalize)
        self.toolbar.insertWidget(0, self.normalize)
        self.toolbar.insertWidget(0, self.side)
        self.toolbar.insertWidget(0, self.plane)
        self.apply_theme()

    def set_result(self, result: Processed | None) -> None:
        self.result = result
        self._had_data = False
        self.refresh()

    def _on_normalize(self) -> None:
        self._had_data = False
        self.refresh()

    def empty_text(self) -> str:
        return "No results yet."

    def points(self) -> list[Point]:
        if self.result is None:
            return []
        plane = self.plane.currentData()
        side = self.side.currentData()
        pts = [p for p in self.result.responses if p.plane == plane]
        if plane == V:
            pts += [Point(H, a) for a in (0, 180) if Point(H, a) in self.result.responses
                    and Point(V, a) not in self.result.responses]
        if side == "front":
            pts = [p for p in pts if abs(p.angle) <= 90]
        elif side == "back":
            pts = [p for p in pts if abs(p.angle) >= 90]
        return sorted(pts, key=lambda p: (abs(p.angle), p.angle))

    def series(self) -> list[Series]:
        r = self.result
        if r is None:
            return []
        colors = _colors()
        ref = r.db(Point(H, 0)) if Point(H, 0) in r.responses else None
        out = []
        for i, p in enumerate(self.points()):
            db = r.db(p)
            if self.normalize.isChecked() and ref is not None:
                db = db - ref
            label = f"{self.plane.currentData()} {p.angle:+d}"
            out.append(Series(label, colors[i % len(colors)], r.freq, db, "dB", r.phase_deg(p)))
        return out


def polar_colormap() -> pg.ColorMap:
    """Quiet to loud: the plot background, then the theme's blue, green, amber and orange curve colors."""
    t = theme.current()
    c = t.curve_colors
    return pg.ColorMap([0.0, 0.3, 0.55, 0.8, 1.0], [t.plot_bg, c[0], c[2], c[3], c[1]])


class PolarMap(Panel):
    """Level against frequency (across) and angle (up), relative to on axis: the directivity at a glance."""

    RANGE_DB = (-30.0, 3.0)
    BAND_DB = 3.0  # filled contours, one color per 3 dB, as in published polar maps
    SMOOTHING = 12  # 1/12 octave across frequency, so single wiggles do not break the bands up
    ANGLE_STEP = 0.5  # degrees between interpolated rows

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.result: Processed | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*PANEL_MARGINS)
        bar = QHBoxLayout()
        self.plane = QComboBox()
        self.plane.addItem(PLANE_LABELS[H], H)
        self.plane.addItem(PLANE_LABELS[V], V)
        self.plane.currentIndexChanged.connect(self.refresh)
        bar.addWidget(self.plane)
        self.legend = muted_label()
        bar.addWidget(self.legend, 1)
        layout.addLayout(bar)
        self.view = pg.GraphicsLayoutWidget()
        self.plot = self.view.addPlot(axisItems={"bottom": FrequencyAxis()}, enableMenu=False)
        self.plot.setLogMode(x=True, y=False)
        self.plot.setMouseEnabled(x=True, y=False)
        self.image = pg.ImageItem()
        self.plot.addItem(self.image)
        self.bar = pg.ColorBarItem(values=self.RANGE_DB, colorMap=polar_colormap(), interactive=False, width=12)
        self.bar.setImageItem(self.image, insert_in=self.plot)
        self.plot.getAxis("left").setTicks([[(a, f"{a:+d}") for a in range(-180, 181, 30)]])
        layout.addWidget(self.view, 1)
        self.plot.ctrlMenu.setParent(self, self.plot.ctrlMenu.windowFlags())
        theme.notifier.changed.connect(self.apply_theme)
        self.apply_theme()

    def apply_theme(self) -> None:
        t = theme.current()
        self.view.setBackground(t.surface)
        _style_plot(self.plot, t)
        _axis_label(self.plot, "left", "Angle (deg)", t)
        _axis_label(self.plot, "bottom", "Frequency (Hz)", t)
        self.bar.setColorMap(polar_colormap())
        self.bar.axis.setTextPen(pg.mkPen(t.text_secondary))
        self.bar.axis.setPen(pg.mkPen(t.plot_grid))
        self.refresh()

    def set_result(self, result: Processed | None) -> None:
        self.result = result
        self.refresh()

    def matrix(self) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
        """(freq, angles, dB against on axis) for the chosen plane, or None."""
        r = self.result
        if r is None or Point(H, 0) not in r.responses:
            return None
        plane = self.plane.currentData()
        levels = {}
        for p in r.responses:
            if p.plane == plane or (p.plane == H and p.angle in (0, 180)):
                levels.setdefault(p.angle, r.db(p))
        if plane == H:
            for a in list(levels):  # a mirrored set: show both sides
                if 0 < a < 180 and -a not in levels:
                    levels[-a] = levels[a]
        if len(levels) < 2:
            return None
        angles = np.array(sorted(levels))
        ref = r.db(Point(H, 0))
        data = np.array([levels[a] - ref for a in angles])
        return r.freq, angles, data

    def smooth_matrix(self) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
        """The map as drawn: smoothed across frequency, interpolated across angle, put into 3 dB bands."""
        m = self.matrix()
        if m is None:
            return None
        freq, angles, data = m
        data = np.array([smoothing.smooth(freq, row, self.SMOOTHING) for row in data])
        fine = np.arange(angles[0], angles[-1] + self.ANGLE_STEP / 2, self.ANGLE_STEP)
        smooth = np.empty((fine.size, freq.size))
        for j in range(freq.size):
            smooth[:, j] = np.interp(fine, angles, data[:, j])
        smooth = np.clip(smooth, *self.RANGE_DB)
        banded = (np.floor(smooth / self.BAND_DB) + 0.5) * self.BAND_DB
        return freq, fine, np.clip(banded, *self.RANGE_DB)

    def refresh(self) -> None:
        m = self.smooth_matrix()
        if m is None:
            self.image.clear()
            self.legend.setText("No results yet.")
            return
        freq, angles, data = m
        x = np.log10(freq)
        dx = float(x[1] - x[0])
        step = self.ANGLE_STEP
        # one image row per angle, columns on the log frequency grid, each pixel centred on its value
        self.image.setImage(data.T, autoLevels=False, levels=self.RANGE_DB)
        self.image.setRect(float(x[0] - dx / 2), float(angles[0] - step / 2), float(x[-1] - x[0] + dx),
                           float(angles[-1] - angles[0] + step))
        self.plot.setXRange(float(x[0]), float(x[-1]), padding=0)
        self.plot.setYRange(float(angles[0]), float(angles[-1]), padding=0)
        self.legend.setText(f"Level against on axis in {self.BAND_DB:.0f} dB steps, {self.RANGE_DB[0]:.0f} to "
                            f"{self.RANGE_DB[1]:+.0f} dB, smoothed 1/{self.SMOOTHING} octave. "
                            "0 degrees is straight at the speaker.")


class ResultsPanel(Panel):
    """The score, the processing notes and what was joined where."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*PANEL_MARGINS)
        layout.setSpacing(8)
        layout.addWidget(heading("Preference score"))
        form = QFormLayout()
        self.values = {}
        for key, label, tip in (
            ("pref", "Score", "Olive's predicted preference rating (about 0 to 10), speaker on its own."),
            ("pref_sub", "With a subwoofer", "The same rating with ideal bass extension (14.5 Hz)."),
            ("nbd_on", "NBD on axis", "Narrow band deviation of the on-axis curve (lower is smoother)."),
            ("nbd_pir", "NBD in-room", "Narrow band deviation of the predicted in-room curve."),
            ("lfx", "Bass extension", "Where the sound power falls 6 dB below the listening window's average."),
            ("sm_pir", "Smoothness in-room", "How well the in-room curve follows a straight line (0 to 1)."),
        ):
            value = QLabel("-")
            value.setToolTip(tip)
            name = QLabel(label)
            name.setToolTip(tip)
            form.addRow(name, value)
            self.values[key] = value
        layout.addLayout(form)
        layout.addWidget(heading("Notes"))
        self.notes = QLabel()
        self.notes.setWordWrap(True)
        self.notes.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(self.notes)
        layout.addStretch()
        self.set_result(None)

    def set_result(self, result: Processed | None) -> None:
        for v in self.values.values():
            v.setText("-")
        if result is None:
            self.notes.setText(rich("Nothing processed yet."))
            return
        s = result.score
        if s is not None:
            self.values["pref"].setText(f"{s.pref:.2f}")
            self.values["pref_sub"].setText(f"{s.pref_with_sub:.2f}")
            self.values["nbd_on"].setText(f"{s.nbd_on:.3f}")
            self.values["nbd_pir"].setText(f"{s.nbd_pir:.3f}")
            lfx = s.lfx_hz
            self.values["lfx"].setText(f"{lfx:.0f} Hz" if np.isfinite(lfx) else "-")
            self.values["sm_pir"].setText(f"{s.sm_pir:.2f}" if np.isfinite(s.sm_pir) else "-")
        lines = []
        for n in result.notes:
            status = "warning" if any(w in n for w in ("not ", "above", "below", "missing")) else "good"
            lines.append(status_line(status, n))
        self.notes.setText("<br>".join(lines))
