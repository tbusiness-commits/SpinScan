"""The guided measurement run: turn, settle, sweep, check, record, and pick up again after a stop.

Qt-free. The window runs `Runner.run` on a worker thread and answers the operator steps (`Step`)
through the `Operator` it passes in; events come back through `on_event`.

What changed from the browser SpinScan (research of 2026-12-16):
- Absolute moves from one origin, every point approached from the same side (see devices/turntable.py).
- The wait is after the move, before the sweep (the old app waited after the sweep, so the speaker
  could still swing while REW measured). Default 3 s.
- REW's warnings are compared before and after every sweep, so a clipped or failed sweep is caught
  and retried instead of silently saved.
- The run is a file (run.json, next to the exports): what was planned, what was measured, the REW
  names and ids, the turntable's identity. A stopped run continues where it stopped.
- Plane change is a guided step that names the side to lay the speaker on, so the vertical angles
  are never mirrored by mistake.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol

from spinscan.core.angles import (
    LYING_SIDES,
    PLANE_LABELS,
    H,
    Pass,
    Plan,
    Point,
    V,
    cta_to_turntable,
    normalize_angle,
    rew_name,
    same_direction,
)
from spinscan.devices.rew import RewError

RUN_FILE = "run.json"
RUN_FORMAT = 1


class RunStopped(Exception):
    pass


# Operator steps --------------------------------------------------------------------------------

UPRIGHT_STEP = "upright"
LAY_STEP = "lay"
NEAR_STEP = "near"


@dataclass
class Step:
    kind: str  # UPRIGHT_STEP, LAY_STEP or NEAR_STEP
    title: str
    text: str
    lying_side: str = ""
    source: str = ""  # near-field step: which radiator


class Operator(Protocol):
    def confirm(self, step: Step) -> bool:
        """Show the step and wait for the person. False stops the run."""
        ...


def upright_step() -> Step:
    return Step(UPRIGHT_STEP, "Stand the speaker upright",
                "Stand the speaker upright on the turntable, front toward the microphone. Line the "
                "rotation axis up under the tweeter, at the front baffle. Point the speaker straight at "
                "the microphone, then press Continue. This position becomes 0 degrees.")


def lay_step(lying_side: str) -> Step:
    side = "left" if lying_side == "left" else "right"
    return Step(LAY_STEP, f"Lay the speaker on its {side} side",
                f"Lay the speaker on its {side} side panel (seen from the front), front toward the "
                "microphone, with the tweeter's centre over the rotation axis again. The turntable has "
                "gone back to 0. Point the speaker straight at the microphone, then press Continue.",
                lying_side=lying_side)


def near_step(source: str) -> Step:
    return Step(NEAR_STEP, f"Near-field: {source}",
                f"Turn the speaker back to 0 degrees and put the microphone almost touching the centre "
                f"of the {source} (about 5 mm away; for a port, in the middle of its opening). "
                "Keep the same level settings in REW, then press Continue.", source=source)


# The run file ----------------------------------------------------------------------------------


@dataclass
class Record:
    plane: str
    angle: int
    title: str
    uuid: str
    turntable_angle: float
    time: str
    warnings: list[str] = field(default_factory=list)
    lying_side: str = ""

    @property
    def point(self) -> Point:
        return Point(self.plane, self.angle)


@dataclass
class NearRecord:
    source: str
    title: str
    uuid: str
    time: str


@dataclass
class NearSourceSpec:
    """A radiator to measure in the near field: where it is on the baffle and how big."""

    label: str = "woofer"
    diameter: float = 0.13  # m, effective
    x: float = 0.10  # m from the baffle's left edge
    y: float = 0.11  # m from the baffle's bottom edge


@dataclass
class RunSettings:
    settle: float = 3.0  # s after each move
    retries: int = 1  # extra sweeps when one fails or REW warns
    home_at_end: bool = True
    near_field: list[NearSourceSpec] = field(default_factory=lambda: [NearSourceSpec()])


@dataclass
class RunState:
    plan: Plan
    settings: RunSettings = field(default_factory=RunSettings)
    records: dict[str, Record] = field(default_factory=dict)  # Point.key -> record
    near: dict[str, NearRecord] = field(default_factory=dict)
    turntable: dict[str, str] = field(default_factory=dict)
    rew_version: str = ""
    started: str = ""
    finished: str = ""
    log: list[str] = field(default_factory=list)

    def done(self, point: Point) -> bool:
        if point.key in self.records:
            return True
        return any(same_direction(point, r.point) for r in self.records.values()) and self.plan.reuse_shared

    def remaining(self) -> list[Point]:
        return [p for p in self.plan.points() if not self.done(p)]

    def to_json(self) -> dict:
        return {
            "format": RUN_FORMAT,
            "app": "SpinScan",
            "plan": {
                "name": self.plan.name,
                "mirror_horizontal": self.plan.mirror_horizontal,
                "reuse_shared": self.plan.reuse_shared,
                "passes": [asdict(p) for p in self.plan.passes],
            },
            "settings": {
                "settle": self.settings.settle,
                "retries": self.settings.retries,
                "home_at_end": self.settings.home_at_end,
                "near_field": [asdict(s) for s in self.settings.near_field],
            },
            "records": [asdict(r) for r in self.records.values()],
            "near": [asdict(n) for n in self.near.values()],
            "turntable": self.turntable,
            "rew_version": self.rew_version,
            "started": self.started,
            "finished": self.finished,
            "log": self.log[-500:],
        }

    @classmethod
    def from_json(cls, data: dict) -> RunState:
        if data.get("format", 0) > RUN_FORMAT:
            raise ValueError("This run file was made by a newer SpinScan.")
        p = data["plan"]
        plan = Plan(p["name"], [Pass(**x) for x in p["passes"]], p.get("mirror_horizontal", False),
                    p.get("reuse_shared", True))
        s = data.get("settings", {})
        settings = RunSettings(s.get("settle", 3.0), s.get("retries", 1), s.get("home_at_end", True),
                               [NearSourceSpec(**x) for x in s.get("near_field", [])])
        state = cls(plan, settings)
        for r in data.get("records", []):
            rec = Record(**r)
            state.records[rec.point.key] = rec
        for n in data.get("near", []):
            nr = NearRecord(**n)
            state.near[nr.source] = nr
        state.turntable = dict(data.get("turntable", {}))
        state.rew_version = data.get("rew_version", "")
        state.started = data.get("started", "")
        state.finished = data.get("finished", "")
        state.log = list(data.get("log", []))
        return state

    def save(self, folder: str | Path) -> Path:
        path = Path(folder) / RUN_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.to_json(), indent=1), encoding="utf-8")
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, folder: str | Path) -> RunState:
        return cls.from_json(json.loads((Path(folder) / RUN_FILE).read_text(encoding="utf-8")))


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _warning_text(w: object) -> str:
    if isinstance(w, dict):
        return str(w.get("message") or w.get("title") or w)
    return str(w)


# The runner -------------------------------------------------------------------------------------


class Runner:
    def __init__(self, turntable, rew, state: RunState, operator: Operator, folder: str | Path | None = None,
                 on_event: Callable[[str, dict], None] | None = None) -> None:
        self.tt = turntable
        self.rew = rew
        self.state = state
        self.operator = operator
        self.folder = Path(folder) if folder else None
        self._emit = on_event or (lambda kind, data: None)
        self._stop = False

    # helpers

    def stop(self) -> None:
        self._stop = True
        try:
            self.tt.stop()
        except Exception:  # noqa: BLE001 (stopping must never raise)
            pass

    def _check(self) -> None:
        if self._stop:
            raise RunStopped()

    def log(self, text: str) -> None:
        line = f"{datetime.now():%H:%M:%S} {text}"
        self.state.log.append(line)
        self._emit("log", {"text": line})

    def _save(self) -> None:
        if self.folder:
            self.state.save(self.folder)

    def _ask(self, step: Step) -> None:
        self._emit("step", {"step": step})
        if not self.operator.confirm(step):
            raise RunStopped()
        self._check()

    def _settle(self) -> None:
        end = time.monotonic() + self.state.settings.settle
        while time.monotonic() < end:
            self._check()
            time.sleep(min(0.05, max(0.0, end - time.monotonic())))

    def _sweep(self, title: str, notes: str) -> tuple[str, list[str]]:
        """One sweep with retries. Returns (REW id, warnings that came up and were accepted)."""
        attempts = 1 + max(0, self.state.settings.retries)
        last = ""
        for attempt in range(attempts):
            self._check()
            self.rew.set_name(title)
            self.rew.set_notes(notes)
            before = len(self.rew.warnings())
            try:
                self.rew.measure()
            except RewError as exc:
                last = str(exc)
                self.log(f"{title}: sweep failed ({exc}), try {attempt + 1} of {attempts}.")
                continue
            new = [_warning_text(w) for w in self.rew.warnings()[before:]]
            ident = self.rew.find(title)
            if not ident:
                last = "REW did not save a measurement with that name."
                self.log(f"{title}: {last} Try {attempt + 1} of {attempts}.")
                continue
            if new and attempt + 1 < attempts:
                self.log(f"{title}: REW warned ({'; '.join(new)}), measuring again.")
                continue
            if new:
                self.log(f"{title}: kept with REW's warning: {'; '.join(new)}")
            return ident, new
        raise RewError(f"{title}: no good sweep after {attempts} tries. {last}")

    # the run

    def run(self) -> RunState:
        st = self.state
        self._stop = False
        if not st.started:
            st.started = _now()
        self.tt.clear_stop()
        try:
            self.tt.hello()
            ident = self.tt.identity
            st.turntable = {"part_number": ident.part_number, "firmware": ident.firmware}
        except Exception as exc:  # noqa: BLE001 (identification is a nice-to-have)
            self.log(f"Turntable did not identify itself ({exc}).")
        try:
            st.rew_version = self.rew.version()
        except RewError as exc:
            raise RewError(f"REW is not answering: {exc}") from exc
        todo = st.remaining()
        total = st.plan.count()
        self._emit("progress", {"done": total - len(todo), "total": total})
        try:
            for p in st.plan.passes:
                points = [pt for pt in todo if pt.plane == p.plane and normalize_angle(pt.angle) in
                          [normalize_angle(a) for a in p.angles]]
                if not points:
                    continue
                if p.plane == H:
                    self._ask(upright_step())
                else:
                    if p.lying_side not in LYING_SIDES:
                        raise ValueError(f"Unknown lying side {p.lying_side!r}.")
                    self.tt.home()
                    self._ask(lay_step(p.lying_side))
                self.tt.set_zero()
                self.log(f"{PLANE_LABELS[p.plane]} pass: {len(points)} angles.")
                for pt in points:
                    self._point(p, pt)
                    done = total - len(st.remaining())
                    self._emit("progress", {"done": done, "total": total})
            self._near_field()
            if st.settings.home_at_end:
                self.tt.home()
            st.finished = _now()
            self.log("Run finished.")
            self._save()
            self._emit("finished", {})
        except RunStopped:
            self.log("Stopped. Start again to continue from the next angle.")
            self._save()
            self._emit("stopped", {})
        except Exception as exc:
            self.log(f"Run stopped by a problem: {exc}")
            self._save()
            self._emit("failed", {"error": str(exc)})
            raise
        return st

    def _point(self, p: Pass, pt: Point) -> None:
        st = self.state
        target = cta_to_turntable(pt.plane, pt.angle, p.lying_side)
        self._emit("point", {"point": pt, "phase": "moving"})
        self.tt.move_to(target)
        self._emit("point", {"point": pt, "phase": "settling"})
        self._settle()
        title = rew_name(st.plan.name, pt)
        notes = f"SpinScan {pt.plane} {pt.angle:+d} deg, turntable {target:+d} deg"
        if pt.plane == V:
            notes += f", lying on {p.lying_side} side"
        self._emit("point", {"point": pt, "phase": "measuring"})
        ident, warns = self._sweep(title, notes)
        st.records[pt.key] = Record(pt.plane, pt.angle, title, ident, float(target), _now(), warns,
                                    p.lying_side if pt.plane == V else "")
        self.log(f"{title} measured.")
        self._save()
        self._emit("point", {"point": pt, "phase": "done", "warnings": warns})

    def _near_field(self) -> None:
        st = self.state
        for spec in st.settings.near_field:
            if spec.label in st.near:
                continue
            if any(r.plane == V for r in st.records.values()):
                self.tt.home()
            self._ask(near_step(spec.label))
            title = f"{st.plan.name}NF-{spec.label}"
            ident, _w = self._sweep(title, f"SpinScan near-field, {spec.label}, {spec.diameter * 1000:.0f} mm")
            st.near[spec.label] = NearRecord(spec.label, title, ident, _now())
            self.log(f"{title} measured.")
            self._save()
