"""Single source of truth for the flat parts: outline, thickness, material
and every hole with its shop callout.

assembly.py builds the 3D plates from these specs, cut.py writes the DXF
cut files from them and fab.py draws the dimensioned hole tables, so a hole
moved here moves everywhere.

Coordinates are in each part's own frame: origin at the part centre
(round parts: the scanner axis), X and Y as the part lies in the machine at
PHI = 0, looking down from above. A tapped hole is modelled at its tap
drill size.
"""
from dataclasses import dataclass, field
import math

from .params import Design

# ISO metric coarse: tap drill and normal clearance (ISO 273 medium)
TAP = {"M3": 2.5, "M4": 3.3, "M5": 4.2, "M6": 5.0, "M8": 6.8, "M10": 8.5}
CLR = {"M3": 3.4, "M4": 4.5, "M5": 5.5, "M6": 6.6, "M8": 9.0, "M10": 11.0}
CSK_HEAD = {"M4": 8.96, "M5": 11.2, "M6": 13.4, "M8": 17.9, "M10": 22.4}   # ISO 10642 head dia


@dataclass
class Hole:
    x: float
    y: float
    kind: str            # "tap", "thru", "csk", "cbore", "bore", "pocket"
    size: str = ""       # thread size for tap/thru/csk/cbore, e.g. "M8"
    dia: float = 0.0     # for bore/pocket, else derived
    depth: float = 0.0   # pocket / counterbore depth (0 = through)
    cb_dia: float = 0.0  # counterbore diameter
    side: str = "top"    # face the csk/cbore/pocket is on
    note: str = ""       # what fixes here

    @property
    def drill(self):
        if self.kind == "tap":
            return TAP[self.size]
        if self.kind in ("thru", "csk", "cbore"):
            return CLR[self.size]
        return self.dia

    def callout(self, t):
        if self.kind == "tap":
            return f"{self.size} tap thru (drill {TAP[self.size]})"
        if self.kind == "thru":
            return f"{CLR[self.size]} thru ({self.size} clearance)"
        if self.kind == "csk":
            return f"{CLR[self.size]} thru, 90 deg csk to {CSK_HEAD[self.size]:.1f} on {self.side} ({self.size} flat head)"
        if self.kind == "cbore":
            return f"{CLR[self.size]} thru, cbore {self.cb_dia:g} x {self.depth:g} deep on {self.side}"
        if self.kind == "pocket":
            return f"{self.dia:g} dia x {self.depth:g} deep pocket on {self.side}"
        return f"{self.dia:g} thru"


@dataclass
class Slot:
    x0: float
    y0: float
    x1: float
    y1: float
    width: float
    note: str = ""


@dataclass
class Groove:
    """Blind, square-ended channel routed into one face (plywood parts)."""
    x0: float
    y0: float
    x1: float
    y1: float
    width: float
    depth: float
    side: str = "top"
    note: str = ""


@dataclass
class FlatPart:
    key: str             # BOM key
    name: str
    material: str
    t: float
    outline: tuple       # ("rect", w, h) | ("circle", dia) | ("model",) for the drive plate
    holes: list = field(default_factory=list)
    slots: list = field(default_factory=list)
    grooves: list = field(default_factory=list)
    qty: int = 1
    process: str = "laser or waterjet cut, then drill/tap as listed"
    notes: str = ""


def _ring(n, r, a0, **k):
    return [Hole(r * math.cos(math.radians(a0 + 360 * i / n)), r * math.sin(math.radians(a0 + 360 * i / n)), **k)
            for i in range(n)]


MCU_TRAY_Y, MCU_TRAY_Z = 16.5, 36.0     # sensor board tray screws on the Z front plate (above the boom socket)
# camera bracket: two M3 taps near the top edge of the Z front plate (tangential offset, height above the boom)
CAM_Y, CAM_Z = 12.0, 58.0


def standoff_xy(d: Design):
    """Drive plate standoffs, a pinwheel on the base cross slot lines so the
    M8 studs below them land in T-nuts (40-series slots are 20 mm off each
    member's centre line)."""
    r = d.column.standoff_r
    return [(r, 20.0), (-20.0, r), (-r, -20.0), (20.0, -r)]


def phi_home_angle(d: Design):
    """Fixed angle (deg, machine frame) of the PHI home hall sensor."""
    return -90.0


def base_plate(d: Design):
    b = d.base
    hs = [Hole(x, 0, "tap", "M10", note="SHF40 base flange, M10 x 20 from above") for x in (-40, 40)]
    hs += [Hole(x, y, "thru", "M8", note="M8 x 16 + washer into slot-8 T-nut in the cross")
           for x, y in ((100, 20), (100, -20), (-100, 20), (-100, -20), (20, 100), (-20, 100), (20, -100), (-20, -100))]
    hs += [Hole(x, y, "thru", "M8", note="standoff stud M8 x 30 set screw into slot-8 T-nut") for x, y in standoff_xy(d)]
    hs += [Hole(0, 0, "bore", dia=d.column.base_hole + 2.0,
                note="cable way into the hollow post (step drill or 1-1/16 in hole saw); the printed bushing lines it")]
    return FlatPart("plate_base", "Base plate", "mild steel (A36), painted", b.plate_t,
                    ("rect", b.plate_size, b.plate_size), hs,
                    notes="Holes at 20 mm off the centre lines sit over the 4080 slots. Break all edges. "
                          f"With the plate bolted on, drill {d.column.base_hole:g} mm down through the long 4080 under the centre hole.")


def drive_plate_holes(d: Design):
    """Holes of the drive plate disc part (the motor lobe holes and slots
    are generated with the outline in assembly.drive_plate)."""
    hs = [Hole(x, 0, "tap", "M10", note="SHF40 drive flange, M10 x 20 from below") for x in (-40, 40)]
    hs += [Hole(x, y, "csk", "M8", side="top", note="M8 x 16 flat head into the standoff (flush: disc runs 8 mm above)")
           for x, y in standoff_xy(d)]
    a = math.radians(phi_home_angle(d))
    r = d.phi.home_r
    for s in (-1, 1):
        t = a + s * 12.0 / r
        hs.append(Hole(r * math.cos(t), r * math.sin(t), "tap", "M3", note="PHI home hall sensor holder"))
    return hs


def _seat(d: Design, dia, key, name, straps):
    c = d.column
    R = dia / 2
    hs = [Hole(x, 0, "bore", dia=14.0, note="M10 tee nut pressed in from the top; SHF40 seat flange M10 x 30 from below")
          for x in (-40, 40)]
    hs += [Hole(0, 0, "bore", dia=c.seat_hole, note="speaker cable up from the hollow post")]
    gr = [Groove(0, 0, 0, -(R + 1), c.seat_groove_w, c.seat_groove_d, "top",
                 "speaker cable lies here, under the cabinet, and leaves at the rim (router, or two saw cuts and a chisel)")]
    if straps:
        gr += [Groove(sx * c.strap_x, -(R + 1), sx * c.strap_x, R + 1, c.strap_w, c.strap_d, "bottom",
                      "hold-down strap (1 in webbing) runs here, flush with the underside so the mic can pass below")
               for sx in (-1, 1)]
    note = "Seal with poly. Tee nut flanges sit under the rubber pad. Pencil the centre cross for the centring gauge."
    if not straps:
        note += (" Use this seat for cabinets narrower than the big seat, so the seat never sticks out past the cabinet "
                 "(anything inside the scan surface is measured as part of the speaker).")
    return FlatPart(key, name, "18 mm (3/4 in) Baltic birch plywood", c.top_plate_t,
                    ("circle", dia), hs, grooves=gr, process="cut on the same 2 x 2 ft panel as the hub disc with the "
                    "router circle jig (or jigsaw and sand to the line); drill on a drill press", notes=note)


def top_plate(d: Design):
    return _seat(d, d.column.top_plate_dia, "plate_top", "Speaker seat", True)


def small_seat(d: Design):
    return _seat(d, d.column.small_seat_dia, "plate_top_small", "Small speaker seat", False)


def hub_upper_plate(d: Design):
    h = d.hub
    hs = [Hole(sx * h.post_xy, sy * h.post_xy, "thru", "M5", note="M5 x 16 into the tapped 2020 hub post end")
          for sx in (-1, 1) for sy in (-1, 1)]
    hs += [Hole(h.stay_anchor_x, sy * h.stay_anchor_y, "thru", "M6", note="stay eye bolt M6, nut + washer below") for sy in (-1, 1)]
    hs += [Hole(0, 0, "bore", dia=100.0, note="upper bearing housing body")]
    hs += _ring(6, 57.5, 30, kind="thru", size="M4", note="housing flange M4 x 12, nyloc below")
    return FlatPart("plate_hub_upper", "Upper hub plate", "6061 aluminium", h.upper_plate_t,
                    ("rect", h.upper_plate_x, h.upper_plate_y), hs)


def hub_disc(d: Design, arm_holes):
    ph, h = d.phi, d.hub
    hs = [Hole(0, 0, "bore", dia=ph.disc_hole, note="lower bearing housing body")]
    hs += _ring(6, 57.5, 30, kind="thru", size="M4", note="housing flange M4 x 25 into an M4 tee nut pressed in from below")
    hs += [Hole(sx * h.post_xy, sy * h.post_xy, "cbore", "M5", cb_dia=10.0, depth=3.5, side="bottom",
                note="M5 x 40 button head from below, through the root plate, into the tapped 2020 post end")
           for sx in (-1, 1) for sy in (-1, 1)]
    hs += [Hole(x, y, "cbore", "M6", cb_dia=12.0, depth=4.0, side="bottom",
                note="M6 x 35 button head from below, through the root plate, into a T-nut in the arm") for x, y in arm_holes]
    hs += [Hole(-73, sy * 30, "cbore", "M5", cb_dia=10.0, depth=3.5, side="bottom",
                note="root plate tie, M5 x 35 button head from below") for sy in (-1, 1)]
    a = math.radians(-15.5)
    hs.append(Hole(ph.home_r * math.cos(a), ph.home_r * math.sin(a), "pocket", dia=6.5, depth=3.5, side="bottom",
                   note="PHI home magnet 6 x 3 N52, south face down, epoxy"))
    return FlatPart("ply_hub_disc", "Hub disc", "18 mm Baltic birch plywood", ph.disc_t, ("circle", ph.disc_rim_dia), hs,
                    process="router circle jig or jigsaw + sanding disc to the line; drill on a drill press",
                    notes=f"Rim diameter {ph.disc_rim_dia:.2f} is set for {ph.rim_teeth} GT2 teeth: sand to the line, "
                          "check with a tape (circumference "
                          f"{math.pi * ph.disc_rim_dia:.0f}), seal with shellac before gluing the belt.")


def arm_root_holes(d: Design):
    """Arm bolts (machine frame at PHI 0): 3 pairs on the 40x80's two
    bottom slots (y = +/-20), through disc and root plate into T-nuts."""
    return [(x, y) for x in (90.0, 125.0, 160.0) for y in (-20.0, 20.0)]


def root_plate(d: Design):
    a, h = d.arm, d.hub
    hs = [Hole(0, 0, "bore", dia=a.root_hole, note="clears the lower bearing housing flange")]
    hs += [Hole(sx * h.post_xy, sy * h.post_xy, "thru", "M5", note="hub post: M5 x 40 from below the disc into the tapped 2020 end")
           for sx in (-1, 1) for sy in (-1, 1)]
    hs += [Hole(x, y, "thru", "M6", note="arm: M6 x 35 from below the disc into a slot-8 M6 T-nut") for x, y in arm_root_holes(d)]
    hs += [Hole(-73, sy * 30, "thru", "M5", note="M5 x 35 from below the disc, nyloc on top") for sy in (-1, 1)]
    return FlatPart("plate_arm_root", "Arm root plate", "6061 bar, 3/8 x 6 in", a.root_plate_t,
                    ("box", a.root_x0, -a.root_w / 2, a.root_x1, a.root_w / 2), hs,
                    process="saw the bar to 260; drill the holes; cut the 132 bore with a 5-1/4 in (133 mm) hole saw "
                            "in a drill press at low speed with cutting fluid",
                    notes="Ties the arm, the 4 hub posts and the disc together so the arm's twist goes straight "
                          "into the posts and both bearings, not through the plywood alone.")


def r_carriage_plate(d: Design):
    r = d.r
    hs = []
    for bx in (-r.block_pitch / 2, r.block_pitch / 2):
        hs += [Hole(bx + dx, r.rail_y + dy, "csk", "M4", side="top", note="HGH15CA block, M4 x 10 flat head (flush)")
               for dx in (-13, 13) for dy in (-13, 13)]
    mx = r.motor_offset
    hs += [Hole(mx, r.motor_y, "bore", dia=23.0, note="NEMA 17 boss and pinion")]
    hs += [Hole(mx + dx, r.motor_y + dy, "thru", "M3", note="NEMA 17, M3 x 8 from below")
           for dx in (-15.5, 15.5) for dy in (-15.5, 15.5)]
    hs += [Hole(mx + dx, r.belt_y + 9.7, "thru", "M5", note="smooth idler on M5 x 30, nyloc on top") for dx in (-18, 18)]
    px = r.mast_offset
    hs += [Hole(px + sx * 45, 0, "tap", "M6", note="mast foot bracket (+R / -R face), M6 x 12") for sx in (1, -1)]
    hs += [Hole(px, sy * 45, "tap", "M6", note="mast foot bracket (side face), M6 x 12") for sy in (-1, 1)]
    return FlatPart("plate_r_carriage", "R carriage plate", "6061 aluminium", r.plate_t,
                    ("rect", r.plate_len, r.plate_w), hs, process="recommended: laser or waterjet cut from the DXF with the holes cut in (rail-block screws have only about 0.25 mm of play); by hand, print the sheet 1:1, centre punch and use a drill press",
                    notes="X = radial (outward), Y = tangential. Block holes are countersunk on top: the mast and "
                          "motor sit on them. Fit the block screws before the mast: block hole 1 is under the mast foot.")


def z_front_plate(d: Design):
    z = d.z
    hs = [Hole(sy * z.tie_y, sz * z.tie_z, "thru", "M5", note="tie rod M5 x 90 through a 71 mm spacer to the back plate")
          for sy in (-1, 1) for sz in (-1, 1)]
    hs += [Hole(dy, dz, "tap", "M3", note="boom socket, M3 x 10") for dy in (-22, 22) for dz in (-12, 12)]
    hs += [Hole(dy, -31, "tap", "M3", note="laser bracket, M3 x 8") for dy in (-27, 27)]
    hs += [Hole(dy, MCU_TRAY_Z, "tap", "M3", note="sensor board tray, M3 x 8") for dy in (-MCU_TRAY_Y, MCU_TRAY_Y)]
    hs += [Hole(dy, CAM_Z, "tap", "M3", note="camera bracket, M3 x 10") for dy in (-CAM_Y, CAM_Y)]
    return FlatPart("plate_z_front", "Z front plate (boom side)", "6061 aluminium", z.plate_t,
                    ("rect", z.plate_w, z.plate_h), hs, process="cut with the Z back plate (same service or same bar); drill and tap",
                    notes="Drawn looking at its outer face (from the axis): X here = tangential, Y = up.")


def z_back_plate(d: Design):
    z = d.z
    hs = [Hole(sy * z.tie_y, sz * z.tie_z, "thru", "M5", note="tie rod, nyloc") for sy in (-1, 1) for sz in (-1, 1)]
    for bz in (-z.block_pitch / 2, z.block_pitch / 2):
        hs += [Hole(dy, bz + dz, "csk", "M4", side="outer face", note="HGH15CA block, M4 x 10 flat head")
               for dy in (-13, 13) for dz in (-13, 13)]
    hs += [Hole(dy, -11, "tap", "M4", note="Z nut block, M4 x 12 from the block side") for dy in (-14, 14)]
    return FlatPart("plate_z_back", "Z back plate (rail side)", "6061 aluminium", z.plate_t,
                    ("rect", z.plate_w, z.plate_h), hs, process="recommended: laser or waterjet cut from the DXF with the holes cut in (rail-block screws have only about 0.25 mm of play); by hand, print the sheet 1:1, centre punch and use a drill press",
                    notes="Drawn looking at its outer face (+R side): X here = tangential, Y = up.")


def all_parts(d: Design, arm_holes=None):
    arm_holes = arm_holes or arm_root_holes(d)
    return [base_plate(d), top_plate(d), small_seat(d), hub_disc(d, arm_holes), root_plate(d), hub_upper_plate(d),
            r_carriage_plate(d), z_front_plate(d), z_back_plate(d)]


def drive_plate_part(d: Design):
    """Drive plate in its own frame (x toward the PHI motor): a plain
    rectangle of 6 mm aluminium, with the motor slots and tension holes."""
    c = d.column
    Cd, ang = d.phi_motor_centre_dist, math.radians(d.phi.motor_angle_deg)
    p23 = 47.14 / 2
    ca, sa = math.cos(-ang), math.sin(-ang)
    hs = []
    for h in drive_plate_holes(d):          # world frame -> plate frame
        hs.append(Hole(h.x * ca - h.y * sa, h.x * sa + h.y * ca, h.kind, h.size, h.dia, h.depth, h.cb_dia, h.side, h.note))
    hs.append(Hole(0, 0, "bore", dia=41.0, note="shaft clearance: 1-5/8 in (41 mm) hole saw"))
    bx = Cd + p23 + 6 + 6 + 2 + 8
    hs += [Hole(bx, sy * 11.0, "thru", "M5", note="tension block, M5 x 25 + nyloc") for sy in (-1, 1)]
    sl = [Slot(Cd + sx * p23 - 6, sy * p23, Cd + sx * p23 + 6, sy * p23, 5.5,
               "NEMA 23 screw slot, +/-6 mm belt adjust: drill 5.5 at each end, chain drill and file")
          for sx in (-1, 1) for sy in (-1, 1)]
    sl.append(Slot(Cd - 6, 0, Cd + 6, 0, 40.0, "motor boss and pulley: two 40 mm hole-saw cuts 12 apart, file the flats"))
    reach = Cd + p23 + 6 + 6 + 2 + 16 + 8
    return FlatPart("plate_drive", "Drive plate", "6 mm 6061 plate (or 1/4 in)", c.collar_t,
                    ("box", -c.drive_plate_back, -c.drive_plate_w / 2, round(reach), c.drive_plate_w / 2), hs, sl,
                    process="McMaster cut-to-size rectangle; drill and tap per the table; slots as noted",
                    notes=f"Drawn in the plate's own frame: +X points at the PHI motor, {d.phi.motor_angle_deg:g} deg "
                          "from the scanner's +X, between two cross arms.")


# --------------------------------------------------------------------------
def make_plate(part: FlatPart):
    """CadQuery solid of a flat part, Z=0 on its underside, centred."""
    import cadquery as cq
    o = part.outline
    if o[0] == "rect":
        w = cq.Workplane("XY").rect(o[1], o[2]).extrude(part.t)
    elif o[0] == "box":
        w = cq.Workplane("XY").center((o[1] + o[3]) / 2, (o[2] + o[4]) / 2).rect(o[3] - o[1], o[4] - o[2]).extrude(part.t)
    else:
        w = cq.Workplane("XY").circle(o[1] / 2).extrude(part.t)
    for h in part.holes:
        if h.kind == "pocket":
            z0 = 0.0 if h.side == "bottom" else part.t - h.depth
            w = w.cut(cq.Workplane("XY").workplane(offset=z0).center(h.x, h.y).circle(h.dia / 2).extrude(h.depth))
            continue
        w = w.cut(cq.Workplane("XY").center(h.x, h.y).circle(h.drill / 2).extrude(part.t))
        if h.kind == "cbore":
            z0 = 0.0 if h.side == "bottom" else part.t - h.depth
            w = w.cut(cq.Workplane("XY").workplane(offset=z0).center(h.x, h.y).circle(h.cb_dia / 2).extrude(h.depth))
        if h.kind == "csk":
            r1, r0 = CSK_HEAD[h.size] / 2, h.drill / 2
            dep = r1 - r0
            if h.side == "top":
                cone = cq.Solid.makeCone(r0, r1, dep, cq.Vector(h.x, h.y, part.t - dep))
            else:
                cone = cq.Solid.makeCone(r1, r0, dep, cq.Vector(h.x, h.y, 0))
            w = w.cut(cq.Workplane("XY").add(cone))
    for s in part.slots:
        ln = math.hypot(s.x1 - s.x0, s.y1 - s.y0)
        ang = math.degrees(math.atan2(s.y1 - s.y0, s.x1 - s.x0))
        w = w.cut(cq.Workplane("XY").center((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2)
                  .slot2D(ln + s.width, s.width, ang).extrude(part.t))
    for g in part.grooves:
        ln = math.hypot(g.x1 - g.x0, g.y1 - g.y0)
        ang = math.degrees(math.atan2(g.y1 - g.y0, g.x1 - g.x0))
        z0 = 0.0 if g.side == "bottom" else part.t - g.depth
        w = w.cut(cq.Workplane("XY").workplane(offset=z0).rect(ln, g.width).extrude(g.depth)
                  .rotate((0, 0, 0), (0, 0, 1), ang).translate(((g.x0 + g.x1) / 2, (g.y0 + g.y1) / 2, 0)))
    return w


def fab_check(d: Design, min_gap=1.5, min_edge=3.0):
    """Hole-to-hole and hole-to-edge spacing on every flat part, and R plate
    screws that would poke into a rail block. Returns a list of problems."""
    def rad(h):
        if h.kind == "csk":
            return CSK_HEAD[h.size] / 2
        if h.kind == "cbore":
            return (h.cb_dia or h.drill * 1.8) / 2
        return h.drill / 2
    out = []
    for p in all_parts(d) + [drive_plate_part(d)]:
        hs = p.holes
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                a, b = hs[i], hs[j]
                same = not (a.kind in ("csk", "cbore", "pocket") and b.kind in ("csk", "cbore", "pocket") and a.side != b.side)
                ra = rad(a) if same else a.drill / 2
                rb = rad(b) if same else b.drill / 2
                gap = math.hypot(a.x - b.x, a.y - b.y) - ra - rb
                if gap < min_gap:
                    out.append(f"{p.key}: holes {i + 1} and {j + 1} only {gap:.1f} mm apart")
        o = p.outline
        for i, h in enumerate(hs):
            r = rad(h)
            if o[0] == "rect":
                e = min(o[1] / 2 - abs(h.x), o[2] / 2 - abs(h.y)) - r
            elif o[0] == "circle":
                e = o[1] / 2 - math.hypot(h.x, h.y) - r
            elif o[0] == "box":
                e = min(h.x - o[1], o[3] - h.x, h.y - o[2], o[4] - h.y) - r
            else:
                continue
            if e < min_edge:
                out.append(f"{p.key}: hole {i + 1} only {e:.1f} mm from the edge")
    r = d.r
    for i, h in enumerate(r_carriage_plate(d).holes):
        if h.kind in ("tap", "thru") and "block" not in h.note:
            for bx in (-r.block_pitch / 2, r.block_pitch / 2):
                if abs(h.x - bx) < 30.7 + h.drill / 2 + 1 and abs(h.y - r.rail_y) < 17 + h.drill / 2 + 1:
                    out.append(f"plate_r_carriage: hole {i + 1} ({h.note}) exits over a rail block")
    return out
