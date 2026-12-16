"""Plots against a log frequency axis, drawn with pyqtgraph.

FrequencyPlot is the shared base: a main plot with an optional phase plot underneath that shares the
frequency axis, a line above the plot that names the lines (the legend) and, while the mouse is over
the plot, shows every line's value at that frequency, typed axis limits, Fit, a themed right-click
menu and image export. Keeping the legend outside the plot means it can never cover a line.

CurvePlot shows the project's measured or imported curves of certain kinds, with display smoothing.
The enclosure results plot (simulation_plot.py) is another FrequencyPlot.
"""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyqtgraph as pg
import pyqtgraph.exporters  # noqa: F401 (makes pg.exporters available)
import shiboken6
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QPainter
from PySide6.QtSvg import QSvgGenerator
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from spinscan import icons, theme
from spinscan.curves import wrap_phase
from spinscan.ui.axis_limits import AxisLimitsPanel
from spinscan.ui.panels import PANEL_MARGINS, Panel
from spinscan.units import format_frequency

pg.setConfigOptions(antialias=True)

DEFAULT_RANGE_HZ = (10.0, 40000.0)
IMAGE_FILTER = "PNG image (*.png);;SVG image (*.svg)"
MAX_READOUT_CURVES = 8
SPL_WINDOW_DB = 60  # "Fit" shows at most this many dB below the highest point


@dataclass
class Series:
    """One line to draw: values (and optionally phase) against frequency."""

    name: str
    color: str
    freq: np.ndarray
    values: np.ndarray
    unit: str
    phase: np.ndarray | None = None
    wrapped: bool = False  # values are an angle wrapped to +-180 degrees: draw no line across the jumps
    dashed: bool = False  # a second line of the same color, for example a rear port


@dataclass
class ReferenceLine:
    """A horizontal dashed line, for example a driver's Xmax on an excursion plot."""

    value: float
    color: str
    label: str


class FrequencyAxis(pg.AxisItem):
    """Log frequency axis labelled 20, 50, 100, 200, 500, 1k, 2k, 5k, 10k, 20k."""

    def __init__(self, orientation: str = "bottom", **kwargs) -> None:
        super().__init__(orientation, **kwargs)
        self._label_minor_ticks = False

    def tickValues(self, minVal, maxVal, size):  # noqa: N802 (pyqtgraph name)
        if not self.logMode:
            return super().tickValues(minVal, maxVal, size)
        lo, hi = sorted((minVal, maxVal))
        major, minor = [], []
        for decade in range(math.floor(lo) - 1, math.ceil(hi) + 1):
            for multiple in range(1, 10):
                value = decade + math.log10(multiple)
                if lo <= value <= hi:
                    (major if multiple in (1, 2, 5) else minor).append(value)
        # When zoomed in far enough that few labels remain, label every tick.
        self._label_minor_ticks = len(major) < 3
        return [(1.0, major), (0.1, minor)]

    def tickStrings(self, values, scale, spacing):  # noqa: N802 (pyqtgraph name)
        if not self.logMode:
            return super().tickStrings(values, scale, spacing)
        if spacing < 1.0 and not self._label_minor_ticks:
            return [""] * len(values)
        return [format_frequency(10.0**v, short=True) for v in values]


def break_phase_wraps(freq: np.ndarray, phase: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Insert gaps where wrapped phase jumps past +-180 degrees, so no vertical lines are drawn there."""
    jumps = np.flatnonzero(np.abs(np.diff(phase)) > 180) + 1
    return np.insert(freq, jumps, np.nan), np.insert(phase, jumps, np.nan)


def _interp_angle(x: np.ndarray, xi: float, degrees: np.ndarray) -> float:
    """Interpolate an angle, unwrapped first so +179 to -179 counts as a 2 degree step."""
    unwrapped = np.rad2deg(np.unwrap(np.deg2rad(degrees)))
    return float(wrap_phase(np.interp(xi, x, unwrapped, left=np.nan, right=np.nan)))


def value_at(s: Series, freq: float) -> tuple[float, float | None]:
    """A line's value (and phase, if it has one) at one frequency, interpolated on the log frequency
    axis like spinscan.curves.interpolate. NaN outside the line's range."""
    x, xi = np.log(s.freq), math.log(freq)
    value = _interp_angle(x, xi, s.values) if s.wrapped else float(np.interp(xi, x, s.values, left=np.nan, right=np.nan))
    return value, None if s.phase is None else _interp_angle(x, xi, s.phase)


def _delete_if_detached(plot: pg.PlotItem) -> None:
    """Delete a plot that is not in any view (a view deletes its own plots)."""
    if shiboken6.isValid(plot) and plot.scene() is None:
        shiboken6.delete(plot)


def _style_plot(plot: pg.PlotItem, t: theme.Theme) -> None:
    """Colors and fonts of one plot for a theme."""
    plot.getViewBox().setBackgroundColor(t.plot_bg)
    tick_font = theme.ui_font(9)
    for name in ("left", "bottom", "top", "right"):
        axis = plot.getAxis(name)
        axis.setPen(pg.mkPen(t.plot_grid))
        axis.setTextPen(pg.mkPen(t.text_secondary))
        axis.setStyle(tickFont=tick_font)


def _axis_label(plot: pg.PlotItem, side: str, text: str, t: theme.Theme) -> None:
    family = theme.first_available(theme.UI_FAMILIES)
    plot.setLabel(side, text, color=t.text_secondary, **{"font-family": family, "font-size": "9pt"})


def _tool_button(text: str, icon_name: str, tooltip: str) -> QToolButton:
    button = QToolButton()
    button.setText(" " + text)  # Qt leaves almost no gap between a small icon and its text
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    button.setToolTip(tooltip)
    icons.set_icon(button, icon_name)
    return button


class FrequencyPlot(Panel):
    """Shared base for plots against frequency. Subclasses provide series() and call apply_theme()
    at the end of their __init__; they can put their own controls at the start of self.toolbar."""

    phase_available = True
    fit_range_hz: tuple[float, float] | None = None  # Fit shows at most this frequency range

    def __init__(
        self, y_label: str, y_name: str, y_unit: str, y_from_zero: bool = False, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.y_name, self.y_unit, self.y_from_zero = y_name, y_unit, y_from_zero
        self.fixed_limits = False  # True after the user typed limits: new data then does not re-zoom
        self._items: list[tuple[pg.PlotItem, pg.GraphicsObject]] = []
        self._had_data = False

        self.fit_button = _tool_button("Fit", "fit", "Zoom to show all visible curves")
        self.axes_button = _tool_button("Axes", "axes", "Type the frequency and level range (also in the right-click menu)")
        self.limits_panel = AxisLimitsPanel(self)
        self.readout = QLabel()  # legend, or values under the mouse
        self.readout.setTextFormat(Qt.TextFormat.RichText)
        self.readout.setWordWrap(True)  # many lines wrap instead of widening the panel
        self.readout.setMinimumHeight(20)

        self.toolbar = QHBoxLayout()
        self.toolbar.addWidget(self.fit_button)
        self.toolbar.addWidget(self.axes_button)
        self.toolbar.addStretch()

        self.view = pg.GraphicsLayoutWidget()
        self.view.setAcceptDrops(False)  # let dropped files reach the main window
        # pyqtgraph's own right-click menus are replaced by a themed one (see _show_context_menu).
        self.mag_plot = self.view.addPlot(row=0, col=0, axisItems={"bottom": FrequencyAxis()}, enableMenu=False)
        self.phase_plot = pg.PlotItem(axisItems={"bottom": FrequencyAxis()}, enableMenu=False)  # added with Phase
        for plot in (self.mag_plot, self.phase_plot):
            plot.setLogMode(x=True, y=False)
            plot.showGrid(x=True, y=True, alpha=0.8)
            self._adopt_pyqtgraph_widgets(plot)
        # While phase is hidden the phase plot is outside the view, so nothing would delete it.
        self.destroyed.connect(lambda _obj=None, phase=self.phase_plot: _delete_if_detached(phase))
        self._y_label = y_label
        self.phase_plot.setXLink(self.mag_plot)
        # Always the full -180 to +180, with a margin so the +-180 labels still fit when the
        # phase plot is only about 100 pixels tall.
        self.phase_plot.setYRange(-210, 210, padding=0)
        self.phase_plot.enableAutoRange(axis="y", enable=False)
        self.phase_plot.getAxis("left").setTicks([[(v, str(v)) for v in (-180, -90, 0, 90, 180)]])
        self.phase_plot.setMouseEnabled(x=True, y=False)
        self.mag_plot.setXRange(*np.log10(DEFAULT_RANGE_HZ), padding=0)

        self._cursor_lines = []
        for plot in (self.mag_plot, self.phase_plot):
            line = pg.InfiniteLine(angle=90, movable=False)
            line.hide()
            plot.addItem(line, ignoreBounds=True)
            self._cursor_lines.append(line)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(*PANEL_MARGINS)
        layout.setSpacing(6)
        layout.addLayout(self.toolbar)
        layout.addWidget(self.readout)
        layout.addWidget(self.view, stretch=1)

        self._mouse_proxy = pg.SignalProxy(self.view.scene().sigMouseMoved, rateLimit=60, slot=self._on_mouse_moved)
        self.view.scene().sigMouseClicked.connect(self._on_mouse_clicked)
        self.view.viewport().installEventFilter(self)
        self.fit_button.clicked.connect(self.fit)
        self.axes_button.clicked.connect(
            lambda: self.show_limits_panel(self.axes_button.mapToGlobal(self.axes_button.rect().bottomLeft()))
        )
        theme.notifier.changed.connect(self.apply_theme)

    # ----- for subclasses -----

    def series(self) -> list[Series]:
        """The lines to draw now."""
        raise NotImplementedError

    def reference_lines(self) -> list[ReferenceLine]:
        return []

    def empty_text(self) -> str:
        """Shown in the legend line when there is nothing to draw."""
        return ""

    # ----- setup helpers -----

    def _adopt_pyqtgraph_widgets(self, plot: pg.PlotItem) -> None:
        """pyqtgraph makes an options menu and form for every plot with no parent widget, so they
        would outlive the plot. Parent them to this panel so they are deleted with it."""
        plot.ctrlMenu.setParent(self, plot.ctrlMenu.windowFlags())
        form = plot.ctrl.transformGroup.window()
        form.setParent(self)
        form.hide()

    def set_y_label(self, text: str) -> None:
        self._y_label = text
        _axis_label(self.mag_plot, "left", text, theme.current())

    def apply_theme(self) -> None:
        """Restyle the plots in the current theme's colors and redraw."""
        t = theme.current()
        self.view.setBackground(t.surface)
        for plot in (self.mag_plot, self.phase_plot):
            _style_plot(plot, t)
        for plot, side, text in ((self.mag_plot, "left", self._y_label), (self.mag_plot, "bottom", "Frequency (Hz)"),
                                 (self.phase_plot, "left", "Phase (deg)"), (self.phase_plot, "bottom", "Frequency (Hz)")):
            _axis_label(plot, side, text, t)
        self.mag_plot.getAxis("bottom").showLabel(not self.phase_visible)
        cursor_pen = pg.mkPen(t.text_secondary, width=1, style=Qt.PenStyle.DashLine)
        for line in self._cursor_lines:
            line.setPen(cursor_pen)
        self.refresh()

    # ----- drawing -----

    def refresh(self) -> None:
        """Redraw all lines."""
        for plot, item in self._items:
            plot.removeItem(item)
        self._items.clear()
        shown = self.series()
        for s in shown:
            style = Qt.PenStyle.DashLine if s.dashed else Qt.PenStyle.SolidLine
            pen = pg.mkPen(s.color, width=theme.PLOT_LINE_WIDTH, style=style)
            if s.wrapped:
                x, y = break_phase_wraps(s.freq, s.values)
                self._add_item(self.mag_plot, pg.PlotDataItem(x, y, pen=pen, connect="finite"))
            else:
                self._add_item(self.mag_plot, pg.PlotDataItem(s.freq, s.values, pen=pen))
            if s.phase is not None:
                x, y = break_phase_wraps(s.freq, s.phase)
                self._add_item(self.phase_plot, pg.PlotDataItem(x, y, pen=pen, connect="finite"))
        for ref in self.reference_lines():
            line = pg.InfiniteLine(pos=ref.value, angle=0, movable=False,
                                   pen=pg.mkPen(ref.color, width=1, style=Qt.PenStyle.DashLine),
                                   label=ref.label, labelOpts={"position": 0.02, "color": ref.color, "anchors": [(0, 1), (0, 1)]})
            self.mag_plot.addItem(line, ignoreBounds=True)
            self._items.append((self.mag_plot, line))
        self.hide_cursor()  # also refreshes the legend line
        if shown and not self._had_data and not self.fixed_limits:
            self.fit()
        self._had_data = bool(shown)

    def _add_item(self, plot: pg.PlotItem, item: pg.PlotDataItem) -> None:
        plot.addItem(item)
        # Draw only the visible part, thinned to the screen resolution, so long
        # measurements stay fast. pyqtgraph needs the item on a plot first.
        item.setClipToView(True)
        item.setDownsampling(auto=True, method="peak")
        self._items.append((plot, item))

    @property
    def phase_visible(self) -> bool:
        return self.phase_plot.scene() is not None

    def set_phase_visible(self, visible: bool) -> None:
        if visible and not self.phase_visible:
            self.view.addItem(self.phase_plot, row=1, col=0)
            self.view.ci.layout.setRowStretchFactor(0, 3)
            self.view.ci.layout.setRowStretchFactor(1, 2)
        elif not visible and self.phase_visible:
            self.view.removeItem(self.phase_plot)
        # "Frequency (Hz)" only under the bottom plot.
        self.mag_plot.getAxis("bottom").showLabel(not visible)

    # ----- zoom and axis limits -----

    def limits(self) -> tuple[float, float, float, float]:
        """The range now shown: (lowest Hz, highest Hz, bottom value, top value)."""
        (x0, x1), (y0, y1) = self.mag_plot.viewRange()
        return 10.0**x0, 10.0**x1, y0, y1

    def set_limits(self, f_low: float, f_high: float, y_low: float, y_high: float) -> None:
        """Show exactly this range. It stays while lines are added, until Fit is used."""
        if not (0 < f_low < f_high and y_low < y_high):
            raise ValueError("Each range must run from a lower to a higher value, with frequencies above 0 Hz.")
        self.mag_plot.setXRange(math.log10(f_low), math.log10(f_high), padding=0)
        self.mag_plot.setYRange(y_low, y_high, padding=0)
        self.fixed_limits = True

    def show_limits_panel(self, global_pos: QPoint) -> None:
        self.limits_panel.show_at(global_pos)

    def fit(self) -> None:
        """Zoom to show all lines. Also ends any limits the user typed."""
        self.fixed_limits = False
        shown = self.series()
        if not shown:
            self.mag_plot.setXRange(*np.log10(DEFAULT_RANGE_HZ), padding=0)
            return
        f_low = min(float(s.freq[0]) for s in shown)
        f_high = max(float(s.freq[-1]) for s in shown)
        if self.fit_range_hz is not None:
            f_low, f_high = max(f_low, self.fit_range_hz[0]), min(f_high, self.fit_range_hz[1])
        self.mag_plot.setXRange(math.log10(f_low), math.log10(f_high), padding=0.02)
        # The level range of the part that is shown.
        finite = [s.values[np.isfinite(s.values) & (s.freq >= f_low) & (s.freq <= f_high)] for s in shown]
        finite = [v for v in finite if v.size]
        if not finite:
            return
        top = max(float(v.max()) for v in finite)
        bottom = min(float(v.min()) for v in finite)
        for ref in self.reference_lines():
            top = max(top, ref.value)
        if self.y_from_zero:
            self.mag_plot.setYRange(0, top * 1.1 if top > 0 else 1, padding=0)
        elif self.y_unit == "dB":
            bottom = max(bottom, top - SPL_WINDOW_DB)
            self.mag_plot.setYRange(bottom - 3, top + 5, padding=0)
        else:
            margin = 0.05 * (top - bottom) or 1.0
            self.mag_plot.setYRange(bottom - margin, top + margin, padding=0)

    # ----- legend and cursor readout -----

    @staticmethod
    def _swatch(name: str, color: str) -> str:
        # The colored square identifies the line; the text stays in the normal text color.
        return f'<span style="color:{color}">&#9632;</span> {html.escape(name)}'

    def legend_text(self) -> str:
        """Line names with their colors. Empty for a single line, which needs no legend."""
        shown = self.series()
        if not shown:
            return html.escape(self.empty_text())
        if len(shown) < 2:
            return ""
        return "&nbsp;&nbsp;&nbsp;".join(self._swatch(s.name, s.color) for s in shown)

    def readout_text(self, freq: float) -> str:
        parts = [f"<b>{format_frequency(freq)}</b>"]
        for s in self.series()[:MAX_READOUT_CURVES]:
            value, phase = value_at(s, freq)
            if math.isnan(value):
                continue  # no data at this frequency
            text = f"{value:.{0 if s.unit == 'deg' else 1}f} {s.unit}"
            if phase is not None and self.phase_visible:
                text += f", {phase:.0f} deg"
            parts.append(f"{self._swatch(s.name, s.color)}: {text}")
        return "&nbsp;&nbsp;&nbsp;".join(parts)

    def show_cursor(self, freq: float) -> None:
        for line in self._cursor_lines:
            line.setPos(math.log10(freq))
            line.show()
        self.readout.setText(self.readout_text(freq))

    def hide_cursor(self) -> None:
        for line in self._cursor_lines:
            line.hide()
        self.readout.setText(self.legend_text())

    def _on_mouse_moved(self, event: tuple) -> None:
        pos = event[0]
        for plot in (self.mag_plot, self.phase_plot):
            if plot.scene() is not None and plot.getViewBox().sceneBoundingRect().contains(pos):
                self.show_cursor(10.0 ** plot.getViewBox().mapSceneToView(pos).x())
                return
        self.hide_cursor()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt name)
        if event.type() == QEvent.Type.Leave:
            self.hide_cursor()
        return super().eventFilter(watched, event)

    # ----- right-click menu and image export -----

    def _on_mouse_clicked(self, event) -> None:
        if event.button() == Qt.MouseButton.RightButton and not event.isAccepted():
            event.accept()
            self._show_context_menu(event.screenPos().toPoint())

    def _show_context_menu(self, global_pos) -> None:
        menu = QMenu(self)
        menu.addAction(icons.icon("fit"), "Fit to Curves").triggered.connect(self.fit)
        menu.addAction(icons.icon("axes"), "Axis Limits...").triggered.connect(lambda: self.show_limits_panel(global_pos))
        if self.phase_available:
            phase = menu.addAction(icons.icon("phase"), "Show Phase")
            phase.setCheckable(True)
            phase.setChecked(self.phase_visible)
            phase.toggled.connect(self.set_phase_visible)
        menu.addSeparator()
        menu.addAction(icons.icon("image"), "Save Image...").triggered.connect(self.save_image_dialog)
        menu.exec(global_pos)

    def save_image_dialog(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(self, "Save Plot Image", "plot.png", IMAGE_FILTER)
        if filename:
            self.save_image(filename)

    def save_image(self, path: str | Path) -> None:
        """Save the plots (main and, if shown, phase) as PNG or SVG, chosen by the file extension."""
        path = Path(path)
        if path.suffix.lower() == ".svg":
            # Qt's own SVG writer: pyqtgraph's SVG exporter cannot read the SVG this Qt version writes.
            generator = QSvgGenerator()
            generator.setFileName(str(path))
            generator.setSize(self.view.size())
            generator.setViewBox(self.view.rect())
            generator.setTitle("SpinScan plot")
            painter = QPainter(generator)
            self.view.render(painter)
            painter.end()
        else:
            exporter = pg.exporters.ImageExporter(self.view.ci)
            exporter.parameters()["width"] = max(1600, int(self.view.width() * 2))  # sharp enough for print
            exporter.export(str(path))

    # ----- remembered between runs -----

    def view_state(self) -> dict:
        return {"limits": list(self.limits()) if self.fixed_limits else None}

    def apply_view_state(self, state: dict) -> None:
        limits = state.get("limits")
        if isinstance(limits, list) and len(limits) == 4:
            try:
                self.set_limits(*(float(v) for v in limits))
            except (TypeError, ValueError):
                pass  # unreadable saved limits: keep the automatic range
