"""The Run panel: what the rig is doing, the step the person must do now, and which angles are done."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from spinscan import icons, theme
from spinscan.core.angles import PLANE_LABELS, H, Plan, Point, V, normalize_angle
from spinscan.measure.run import Step
from spinscan.ui.editing import rich, status_line
from spinscan.ui.panels import PANEL_MARGINS, Panel, heading, muted_label

PHASE_WORDS = {"moving": "Turning to", "settling": "Waiting for the speaker to settle at", "measuring": "Measuring",
               "done": "Measured"}


def _pen(color: str, width: float) -> QPen:
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    return pen


class AngleDial(QWidget):
    """One plane seen from above: a tick per angle to measure, filled once it is done, and a pointer
    to where the speaker faces now. 0 degrees (the microphone) is at the top."""

    def __init__(self, plane: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.plane = plane
        self.planned: list[int] = []
        self.done: set[int] = set()
        self.current: int | None = None
        self.setMinimumSize(150, 150)
        theme.notifier.changed.connect(self.update)

    def set_state(self, planned: list[int], done: set[int], current: int | None) -> None:
        self.planned, self.done, self.current = planned, done, current
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt name)
        t = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height() - 24)
        r = side / 2 - 8
        c = QPointF(self.width() / 2, 20 + side / 2)
        p.setPen(QPen(QColor(t.border), 1))
        p.setBrush(QColor(t.sunken))
        p.drawEllipse(c, r, r)
        for a in self.planned:
            rad = math.radians(a)
            outer = QPointF(c.x() + r * math.sin(rad), c.y() - r * math.cos(rad))
            inner_r = r - (10 if a in self.done else 5)
            inner = QPointF(c.x() + inner_r * math.sin(rad), c.y() - inner_r * math.cos(rad))
            color = t.good if a in self.done else t.text_disabled
            p.setPen(_pen(color, 3 if a in self.done else 1))
            p.drawLine(inner, outer)
        if self.current is not None:
            rad = math.radians(self.current)
            tip = QPointF(c.x() + (r - 14) * math.sin(rad), c.y() - (r - 14) * math.cos(rad))
            p.setPen(_pen(t.accent, 2.5))
            p.drawLine(c, tip)
        p.setPen(QColor(t.text_secondary))
        f = QFont(self.font())
        f.setPointSizeF(max(7.0, f.pointSizeF() - 1))
        p.setFont(f)
        p.drawText(QRectF(c.x() - 40, c.y() - r - 19, 80, 16), Qt.AlignmentFlag.AlignCenter, "Microphone")
        p.end()


class RunPanel(Panel):
    continueClicked = Signal()
    stopClicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*PANEL_MARGINS)
        layout.setSpacing(8)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        self.progress.setFormat("%v of %m angles")
        layout.addWidget(self.progress)

        # The step the person must do (hidden until one is asked)
        self.prompt = QFrame()
        self.prompt.setProperty("role", "card")
        self.prompt.setFrameShape(QFrame.Shape.StyledPanel)
        pl = QVBoxLayout(self.prompt)
        self.prompt_title = heading("")
        self.prompt_text = QLabel()
        self.prompt_text.setWordWrap(True)
        pl.addWidget(self.prompt_title)
        pl.addWidget(self.prompt_text)
        buttons = QHBoxLayout()
        self.continue_button = QPushButton("Continue")
        icons.set_icon(self.continue_button, "measure")
        self.continue_button.setDefault(True)
        self.continue_button.setMinimumWidth(120)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setMinimumWidth(90)
        icons.set_icon(self.stop_button, "stop")
        buttons.addWidget(self.continue_button)
        buttons.addWidget(self.stop_button)
        buttons.addStretch()
        pl.addLayout(buttons)
        layout.addWidget(self.prompt)
        self.prompt.hide()
        self.continue_button.clicked.connect(self._on_continue)
        self.stop_button.clicked.connect(self._on_stop)

        dials = QHBoxLayout()
        self.dials = {}
        self.dial_labels = {}
        for plane in (H, V):
            col = QVBoxLayout()
            col.addWidget(QLabel(PLANE_LABELS[plane]), alignment=Qt.AlignmentFlag.AlignHCenter)
            dial = AngleDial(plane)
            col.addWidget(dial, 1)
            label = muted_label()
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            col.addWidget(label)
            self.dials[plane] = dial
            self.dial_labels[plane] = label
            dials.addLayout(col)
        layout.addLayout(dials, 1)
        self.last = muted_label()
        layout.addWidget(self.last)
        self.set_idle("Connect the devices (or the simulated rig), then press Start.")

    # ----- state -----

    def set_idle(self, text: str, status: str = "warning") -> None:
        self.status.setText(status_line(status, text))

    def show_plan(self, plan: Plan, done_keys: set[str], current: Point | None = None) -> None:
        total = plan.count()
        done = sum(1 for p in plan.points() if p.key in done_keys)
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(done)
        for plane in (H, V):
            planned = sorted({normalize_angle(a) for ps in plan.passes if ps.plane == plane for a in ps.angles})
            other = V if plane == H else H
            got = {a for a in planned if f"{plane}{a:+d}" in done_keys
                   or (a in (0, 180) and f"{other}{a:+d}" in done_keys)}
            cur = current.angle if current is not None and current.plane == plane else None
            self.dials[plane].set_state(planned, got, cur)
            self.dial_labels[plane].setText(f"{len(got)} of {len(planned)} done" if planned else "Not in this plan")

    def show_point(self, point: Point, phase: str, warnings: list[str] | None = None) -> None:
        words = PHASE_WORDS.get(phase, phase)
        text = f"{words} {PLANE_LABELS[point.plane].lower()} {point.angle:+d} degrees."
        self.status.setText(status_line("good", text))
        if phase == "done":
            self.last.setText(rich(f"Last: {point.plane} {point.angle:+d}"
                                   + (f" (REW warned: {'; '.join(warnings)})" if warnings else "")))

    def ask(self, step: Step) -> None:
        self.prompt_title.setText(step.title)
        self.prompt_text.setText(step.text)
        self.prompt.show()
        self.status.setText(status_line("warning", "Waiting for you: " + step.title + "."))
        self.continue_button.setFocus()

    def close_prompt(self) -> None:
        self.prompt.hide()

    def _on_continue(self) -> None:
        self.prompt.hide()
        self.continueClicked.emit()

    def _on_stop(self) -> None:
        self.prompt.hide()
        self.stopClicked.emit()
