"""Measurement angles, planes, run plans and measurement names.

Conventions (stored with every run so data can never be read the wrong way round):

- Horizontal plane, "H": a positive angle means the turntable turned clockwise seen from above
  (SpinScan's original rule: negative = CCW from origin, positive = CW). The rule is written into
  run.json, and exporters keep the sign. It only matters for speakers that are not mirror symmetric.
- Vertical plane, "V": the speaker is laid on its side for this pass. CTA-2034 needs to know which
  vertical angles look at the floor (negative) and which at the ceiling (positive). Which way the
  turntable's + goes depends on which side the speaker lies on, so the run stores the lying side and
  `vertical_sign` turns a turntable angle into a CTA vertical angle. Getting this wrong swaps the
  floor and ceiling bounce curves without any visible error, which is why it is never left implicit.

Angles are whole degrees from -170 to +180 (CTA-2034-A style: 180 appears once, as +180).
H0 and V0 are the same physical direction, as are H180 and V180, so a full CTA-2034 set is 70 unique
directions (36 horizontal, 34 more vertical).
"""

from __future__ import annotations

from dataclasses import dataclass, field

H, V = "H", "V"
PLANES = (H, V)
PLANE_LABELS = {H: "Horizontal", V: "Vertical"}

# Which side the speaker lies on for the vertical pass, seen from the front.
LYING_LEFT = "left"  # the speaker's left side panel is on the platform
LYING_RIGHT = "right"
LYING_SIDES = (LYING_LEFT, LYING_RIGHT)


def normalize_angle(angle: float) -> int:
    """Any angle in degrees to the range -170..+180 (whole degrees)."""
    a = round(angle) % 360
    if a > 180:
        a -= 360
    return int(a)


def vertical_sign(lying_side: str) -> int:
    """+1 when a positive (CW seen from above) turntable angle aims the speaker's front toward its top.

    Laid on its LEFT side panel, the speaker's top ends up pointing the way its own left side pointed.
    Turning the turntable CW (seen from above) swings the front toward the speaker's own right, away
    from the top: that is "down" (negative CTA vertical angles, the floor side). On its RIGHT side panel
    the top points to its own right, so CW is "up". The guided step names the side and asks for a
    check, so the rule always matches the hardware.
    """
    if lying_side == LYING_LEFT:
        return -1
    if lying_side == LYING_RIGHT:
        return 1
    raise ValueError(f"Unknown lying side: {lying_side!r}")


def turntable_to_cta(plane: str, turntable_angle: float, lying_side: str = LYING_LEFT) -> int:
    """The CTA-2034 angle measured when the turntable sits at `turntable_angle` in `plane`."""
    a = normalize_angle(turntable_angle)
    if plane == V:
        a = normalize_angle(a * vertical_sign(lying_side))
    return a


def cta_to_turntable(plane: str, cta_angle: float, lying_side: str = LYING_LEFT) -> int:
    """The turntable angle that measures CTA angle `cta_angle` in `plane` (the inverse of turntable_to_cta)."""
    a = normalize_angle(cta_angle)
    if plane == V:
        a = normalize_angle(a * vertical_sign(lying_side))
    return a


def angle_range(start: int, end: int, step: int) -> list[int]:
    """Angles from start to end inclusive in steps of `step` (counts down when start > end)."""
    if step <= 0:
        raise ValueError("The step must be greater than zero.")
    if start <= end:
        values = list(range(start, end + 1, step))
    else:
        values = list(range(start, end - 1, -step))
    return values


@dataclass(frozen=True)
class Point:
    plane: str
    angle: int  # CTA angle, -170..+180

    @property
    def key(self) -> str:
        return f"{self.plane}{self.angle:+d}"


def same_direction(a: Point, b: Point) -> bool:
    """H0 = V0 and H180 = V180."""
    if a.angle == b.angle and a.angle in (0, 180):
        return True
    return a == b


@dataclass
class Pass:
    """One plane's run: the CTA angles in the order they are measured."""

    plane: str
    angles: list[int]
    lying_side: str = LYING_LEFT  # vertical pass only


@dataclass
class Plan:
    name: str  # base name, for example "SUr08"
    passes: list[Pass] = field(default_factory=list)
    mirror_horizontal: bool = False  # only 0..180 measured; negative horizontal angles copied
    reuse_shared: bool = True  # V0 and V180 taken from H0 and H180, not measured again

    def points(self) -> list[Point]:
        """Every point to measure, in order, without the shared ones when reuse_shared is set."""
        out: list[Point] = []
        for p in self.passes:
            for a in p.angles:
                pt = Point(p.plane, normalize_angle(a))
                if self.reuse_shared and pt.plane == V and pt.angle in (0, 180):
                    if any(same_direction(pt, q) for q in out):
                        continue
                if pt not in out:
                    out.append(pt)
        return out

    def count(self) -> int:
        return len(self.points())


def cta2034_plan(name: str, step: int = 10, mirror: bool = False, lying_side: str = LYING_LEFT) -> Plan:
    """The full CTA-2034-A orbits: -170..+180 in both planes (or 0..180 horizontal when mirrored).

    Each pass starts at the most negative angle and runs up, so every point is approached from the
    same direction (the turntable's backlash then never changes sign inside a pass).
    """
    if 180 % step:
        raise ValueError("The step must divide 180 (for example 5 or 10 degrees).")
    h_angles = angle_range(0, 180, step) if mirror else angle_range(-180 + step, 180, step)
    v_angles = angle_range(-180 + step, 180, step)
    return Plan(
        name=name,
        passes=[Pass(H, h_angles), Pass(V, v_angles, lying_side)],
        mirror_horizontal=mirror,
    )


def listening_window_plan(name: str) -> Plan:
    """On axis plus the window's four edges (30 left and right, 10 up and down)."""
    return Plan(name, [Pass(H, [-30, 0, 30]), Pass(V, [-10, 10])])


def custom_plan(name: str, plane: str, start: int, end: int, step: int, lying_side: str = LYING_LEFT) -> Plan:
    return Plan(name, [Pass(plane, angle_range(start, end, step), lying_side)])


# Names ------------------------------------------------------------------------------------------


def rew_name(base: str, point: Point) -> str:
    """The name given to the measurement in REW (SpinScan's original convention): SpeakerH-90, SpeakerV+0.

    No spaces, underscores or degree signs, so REW's own file export keeps it intact.
    """
    return f"{base}{point.plane}{point.angle:+d}"


def parse_rew_name(name: str) -> tuple[str, Point] | None:
    """Undo rew_name: ("Speaker", Point("H", -90)) from "SpeakerH-90", or None."""
    for i in range(len(name) - 1, 0, -1):
        if name[i] in PLANES and i + 1 < len(name) and name[i + 1] in "+-":
            try:
                angle = int(name[i + 2 :])
            except ValueError:
                return None
            sign = -1 if name[i + 1] == "-" else 1
            return name[:i], Point(name[i], normalize_angle(sign * angle))
    return None


def vituixcad_name(base: str, point: Point, extension: str = ".frd") -> str:
    """VituixCAD's documented pattern: plane keyword, then 'deg' and a signed 3-digit angle."""
    plane = "hor" if point.plane == H else "ver"
    return f"{base}_{plane}_deg{point.angle:+04d}{extension}"


def arta_name(base: str, point: Point) -> str:
    """ARTA's pattern (sorted by angle only when followed exactly), with VituixCAD's plane keyword."""
    plane = "hor" if point.plane == H else "ver"
    return f"{base}_{plane}_deg{point.angle:+04d}.pir"


def ads_name(base: str, point: Point) -> str:
    """Speaker Design Suite import: FRD text with phase, named like VituixCAD's so both tools read it."""
    return vituixcad_name(base, point, ".frd")
