"""Builds the full scanner as a list of placed parts.

build(d, pose) returns a Model: every part with its shape (own frame),
placement, colour, group ("fixed", "moving", "reference") and BOM key.
assembly.py knows nothing about files; export.py writes STEP/STL/GLB.
"""
import math
from dataclasses import dataclass, field
import cadquery as cq

from .params import Design
from . import catalog as cat
from . import printed as pr
from . import holes as hl


# --------------------------------------------------------------------------
@dataclass
class Pose:
    phi: float = 30.0        # degrees
    r: float = 700.0         # mast centre radius, mm
    z: float = 1140.0        # boom (mic) height, mm

    @classmethod
    def for_mic(cls, d: Design, phi, mic_r, mic_z):
        return cls(phi, d.mast_r_for_mic(mic_r), mic_z)


@dataclass
class Placed:
    name: str
    shape: cq.Workplane
    loc: cq.Location
    color: tuple
    group: str
    bom: str            # BOM key (see bom.py); "" = not a BOM line
    kind: str           # extrusion | bought | printed | plate | plywood | reference
    length: float = 0.0  # for extrusions and cut stock
    screws: list = None  # screws.Screw in this part's frame

    def world(self):
        return self.shape.val().moved(self.loc)


@dataclass
class Model:
    design: Design
    pose: Pose
    parts: list = field(default_factory=list)

    def add(self, *a, **k):
        p = Placed(*a, **k)
        self.parts.append(p)
        return p

    def group(self, g):
        return [p for p in self.parts if p.group == g]


# colours (RGBA 0..1)
ALU = (0.78, 0.80, 0.83, 1)
ALU_DK = (0.55, 0.57, 0.60, 1)
STEEL = (0.35, 0.36, 0.38, 1)
BLACK = (0.12, 0.12, 0.13, 1)
PLY = (0.86, 0.72, 0.50, 1)
PETG_B = (0.016, 0.60, 0.90, 1)     # #049AE5
PETG_O = (0.90, 0.48, 0.0, 1)       # #E67A00
RUBBER = (0.18, 0.18, 0.18, 1)
CF = (0.10, 0.10, 0.10, 1)
BRASS = (0.80, 0.65, 0.30, 1)
GHOST = (0.45, 0.30, 0.20, 0.25)
GREEN = (0.20, 0.55, 0.30, 1)


def L(origin=(0, 0, 0), xdir=(1, 0, 0), zdir=(0, 0, 1)):
    return cq.Location(cq.Plane(cq.Vector(*origin), cq.Vector(*xdir), cq.Vector(*zdir)))


def rotz(deg):
    return cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), deg)


def rotx(deg):
    return cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), deg)


def _perp(u):
    """Any unit vector perpendicular to u (for L())."""
    import numpy as _np
    u = _np.array(u, float)
    a = _np.array([0, 0, 1.0]) if abs(u[2]) < 0.9 else _np.array([1.0, 0, 0])
    p = _np.cross(u, a)
    return tuple(p / _np.linalg.norm(p))


def T(x, y, z):
    return cq.Location(cq.Vector(x, y, z))


def plate(w, h, t):
    return cq.Workplane("XY").rect(w, h).extrude(t)


def disc(dia, t, hole=0.0):
    w = cq.Workplane("XY").circle(dia / 2)
    if hole:
        w = w.circle(hole / 2)
    return w.extrude(t)


def hull_band(r1, r2, c, t, h, n=180):
    """Closed belt around two pulleys (pitch radii r1 at origin, r2 at
    (c, 0)), thickness t, width h along Z, bottom at Z=0."""
    def hull(a, b):
        beta = math.asin((a - b) / c)
        pts = []
        # tangent points sit at +-(90 - beta) on both pulleys; the big pulley
        # wraps the long way round the far side, the small one the short way
        a0, a1 = math.pi / 2 - beta, 3 * math.pi / 2 + beta
        for i in range(n + 1):
            th = a0 + (a1 - a0) * i / n
            pts.append((a * math.cos(th), a * math.sin(th)))
        b0, b1 = -math.pi / 2 + beta, math.pi / 2 - beta
        for i in range(n // 6 + 1):
            th = b0 + (b1 - b0) * i / (n // 6)
            pts.append((c + b * math.cos(th), b * math.sin(th)))
        return pts
    outer = cq.Workplane("XY").polyline(hull(r1 + t / 2, r2 + t / 2)).close().extrude(h)
    inner = cq.Workplane("XY").polyline(hull(r1 - t / 2, r2 - t / 2)).close().extrude(h)
    return outer.cut(inner)


def segment_band(points, w, h):
    """Flat belt along a 2D polyline (list of (x, y)), w thick, h tall."""
    s = None
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        b = (cq.Workplane("XY").box(ln, w, h).translate((ln / 2, 0, h / 2))
             .rotate((0, 0, 0), (0, 0, 1), ang).translate((x0, y0, 0)))
        s = b if s is None else s.union(b)
    return s


# --------------------------------------------------------------------------

def drive_plate(d):
    """Drive plate: a plain 6 mm aluminium rectangle along the PHI motor
    direction (hand-cuttable). Z=0 on its underside. The motor hangs below on
    4 radial slots (+/-6 mm belt adjustment), its boss and pulley pass
    through a slot."""
    return hl.make_plate(hl.drive_plate_part(d)).rotate((0, 0, 0), (0, 0, 1), d.phi.motor_angle_deg)

def build(d: Design, pose: Pose = None, with_reference=True) -> Model:
    pose = pose or Pose()
    m = Model(d, pose)
    b, c, ph, a, r, z, bm = d.base, d.column, d.phi, d.arm, d.r, d.z, d.boom

    # ======================= FIXED: base ===================================
    zc = b.cross_bottom + b.prof_h / 2
    half = (b.cross_len - b.prof_w) / 2
    # long member: cable way drilled down through its middle, under the hollow post
    long_ = cat.extrusion(40, 2, 1, b.cross_len).cut(
        pr.cyl(c.base_hole / 2, (0, -b.prof_h / 2 - 1, b.cross_len / 2), (0, 1, 0), b.prof_h + 2))
    m.add("base_long_4080", long_,
          L((-b.cross_len / 2, 0, zc), (0, 1, 0), (1, 0, 0)), ALU, "fixed",
          "ext_4080", "extrusion", b.cross_len)
    m.add("base_cable_bushing", pr.base_cable_bushing(d), T(0, 0, b.cross_bottom), PETG_O, "fixed",
          "pr_base_cable_bushing", "printed")
    m.add("base_short_4080_+Y", cat.extrusion(40, 2, 1, half),
          L((0, b.prof_w / 2, zc), (-1, 0, 0), (0, 1, 0)), ALU, "fixed",
          "ext_4080", "extrusion", half)
    m.add("base_short_4080_-Y", cat.extrusion(40, 2, 1, half),
          L((0, -b.prof_w / 2, zc), (1, 0, 0), (0, -1, 0)), ALU, "fixed",
          "ext_4080", "extrusion", half)
    foot_r = b.cross_len / 2 - 40
    for i, (x, y) in enumerate([(foot_r, 0), (-foot_r, 0), (0, foot_r), (0, -foot_r)]):
        m.add(f"leveling_foot_{i}", cat.leveling_foot(), T(x, y, 0), STEEL, "fixed",
              "leveling_foot", "bought")
        if x < 0:
            continue                               # -X arm carries the electronics enclosure
        m.add(f"ballast_{i}", cat.barbell_plate(b.ballast_dia, b.ballast_t, b.ballast_hole),
              T(x * b.ballast_r / foot_r, y * b.ballast_r / foot_r, b.cross_top), BLACK,
              "fixed", "ballast", "bought")
    m.add("base_plate", hl.make_plate(hl.base_plate(d)), T(0, 0, b.cross_top), STEEL, "fixed", "plate_base", "plate")

    # ======================= FIXED: centre post ============================
    z0 = d.column_bottom
    m.add("post_40mm_shaft", cat.linear_shaft(c.post_dia, d.post_len, c.post_bore,
                                             (d.cable_slot_z - z0, c.cable_slot_w, c.cable_slot_h)),
          T(0, 0, z0), STEEL, "fixed", "shaft40", "bought")
    m.add("post_cable_saddle", pr.post_cable_saddle(d), T(0, 0, d.cable_slot_z), PETG_O, "fixed",
          "pr_post_cable_saddle", "printed")
    m.add("post_base_flange_SHF40", cat.shf40(), T(0, 0, z0), ALU_DK, "fixed", "shf40", "bought")
    m.add("drive_flange_SHF40", cat.shf40(), T(0, 0, c.collar_bottom) * rotx(180), ALU_DK, "fixed",
          "shf40", "bought")
    m.add("drive_plate", drive_plate(d), T(0, 0, c.collar_bottom), ALU, "fixed", "plate_drive", "plate")
    for k, (x, y) in enumerate(hl.standoff_xy(d)):
        m.add(f"drive_standoff_{k}", cq.Workplane("XY").circle(10).circle(3.4).extrude(c.collar_bottom - z0),
              T(x, y, z0), ALU_DK, "fixed", "standoff", "made")
    m.add("hub_bearing_spacer", pr.hub_bearing_spacer(d), T(0, 0, d.collar_top), PETG_O, "fixed",
          "pr_hub_bearing_spacer", "printed")
    m.add("seat_stop_collar_40", cat.shaft_collar_40(), T(0, 0, d.neck_top - c.shf_height - 17.0), STEEL, "fixed",
          "collar40", "bought")
    m.add("seat_flange_SHF40", cat.shf40(), T(0, 0, d.neck_top) * rotx(180), ALU_DK, "fixed",
          "shf40", "bought")
    m.add("top_plate", hl.make_plate(hl.top_plate(d)), T(0, 0, d.neck_top), ALU, "fixed", "plate_top", "plate")
    pad = disc(c.top_plate_dia, c.rubber_t, c.seat_hole).cut(
        pr.box(-c.seat_groove_w / 2, c.seat_groove_w / 2, -c.top_plate_dia / 2 - 1, 0, 0, c.rubber_t))
    m.add("top_rubber", pad, T(0, 0, d.neck_top + c.top_plate_t),
          RUBBER, "fixed", "rubber_pad", "bought")

    # electronics: one enclosure (supplies and drivers inside) on the -X cross arm, under the arm sweep
    # (one enclosed 24 V desktop supply sits on the floor: no mains wiring inside the box)
    m.add("electronics_enclosure", cat.box(300, 200, 90), T(-400, 0, b.cross_top), (0.2, 0.22, 0.25, 1),
          "fixed", "enclosure", "bought")
    m.add("estop", cq.Workplane("XY").circle(20).extrude(25), T(-300, 0, b.cross_top + 90),
          (0.8, 0.1, 0.1, 1), "fixed", "estop", "bought")
    m.add("driver_CL57T", cat.box(118, 75.5, 33), T(-330, 50, b.cross_top + 5), BLACK,
          "fixed", "", "bought")   # in the NEMA 23 kit

    # ======================= FIXED: PHI drive ==============================
    Cd = d.phi_motor_centre_dist
    ma = ph.motor_angle_deg
    zf = d.collar_top - 2.5
    # motor hangs under the drive plate lobe, face on the plate underside,
    # slotted holes let it slide radially; the printed bar and block tension the belt
    m.add("phi_motor_NEMA23_CL", cat.nema23_closed_loop(), rotz(ma) * T(Cd, 0, d.column.collar_bottom),
          BLACK, "fixed", "nema23_kit", "bought")
    p23 = 47.14 / 2
    m.add("phi_tension_bar", pr.phi_tension_bar(d), rotz(ma) * T(Cd + p23, 0, d.collar_top),
          PETG_O, "fixed", "pr_phi_tension_bar", "printed", screws=pr.screws_phi_tension_bar(d))
    m.add("phi_pulley_guard", pr.phi_pulley_guard(d), rotz(ma) * T(Cd + p23, 0, d.collar_top),
          PETG_B, "fixed", "pr_phi_pulley_guard", "printed", screws=pr.screws_pulley_guard(d))
    m.add("phi_tension_block", pr.phi_tension_block(d), rotz(ma) * T(Cd + p23 + 6 + 6 + 2, 0, d.collar_top),
          PETG_O, "fixed", "pr_phi_tension_block", "printed", screws=pr.screws_phi_tension_block(d))
    m.add("phi_tension_screw_M5x40", cq.Workplane("YZ").circle(2.5).extrude(36.0)
          .union(cq.Workplane("YZ").workplane(offset=36.0).circle(4.25).extrude(5.0)),
          rotz(ma) * T(Cd + p23 - 6, 0, d.collar_top + pr.PHI_TS_Z), STEEL, "fixed", "", "bought")
    m.add("phi_pulley_20T", cat.gt2_pulley_20t_10mm(), rotz(ma) * T(Cd, 0, zf + 7), ALU,
          "fixed", "gt2_pulley_10", "bought")
    belt_z = d.disc_bottom + ph.disc_t / 2 - ph.belt_w / 2
    m.add("phi_loop_belt", hull_band(d.rim_pitch_dia / 2 + 0.5, d.pulley_pitch_dia / 2 + 0.5, Cd,
                                     1.4, ph.belt_w),
          rotz(ma) * T(0, 0, belt_z), BLACK, "fixed", "gt2_loop_10", "bought")
    m.add("phi_home_hall_holder", pr.hall_holder(d), rotz(hl.phi_home_angle(d)) * T(ph.home_r, 0, d.collar_top),
          PETG_O, "fixed", "pr_hall_holder", "printed", screws=pr.screws_hall_holder(d))
    m.add("phi_home_hall_sensor", cat.hall_module(), rotz(hl.phi_home_angle(d)) * T(ph.home_r, 0, d.collar_top + 1.7),
          GREEN, "fixed", "hall", "bought")

    # ======================= MOVING (arm frame, then rotate) ===============
    P = rotz(pose.phi)

    def mv(name, shape, loc, color, bom, kind, length=0.0, screws=None):
        return m.add(name, shape, P * loc, color, "moving", bom, kind, length, screws)

    m.add("hub_disc", hl.make_plate(hl.hub_disc(d, hl.arm_root_holes(d))), P * T(0, 0, d.disc_bottom),
          PLY, "moving", "ply_hub_disc", "plywood")
    m.add("hub_rim_belt", cq.Workplane("XY").circle(ph.disc_rim_dia / 2 + ph.belt_t)
          .circle(ph.disc_rim_dia / 2).extrude(ph.belt_w), P * T(0, 0, belt_z), BLACK,
          "moving", "gt2_belt_10_open", "bought")
    mv("phi_home_magnet", cq.Workplane("XY").circle(3).extrude(3), rotz(-15.5) * T(ph.home_r, 0, d.disc_bottom + 0.5),
       (0.6, 0.6, 0.65, 1), "magnet", "bought")

    mv("arm_root_plate", hl.make_plate(hl.root_plate(d)), T(0, 0, d.disc_top), ALU, "plate_arm_root", "plate")
    arm_zc = d.arm_bottom + a.height / 2
    mv("arm_4080", cat.extrusion(40, 2, 1, a.length), L((a.r_inner, 0, arm_zc), (0, 1, 0), (1, 0, 0)),
       ALU, "ext_4080_arm", "extrusion", a.length)
    mv("r_rail_HGR15", cat.hgr15_rail(r.rail_len), T(r.rail_x0, r.rail_y, d.arm_top), STEEL, "rail_r", "bought", r.rail_len)
    # rotating end of the cable twist section: the bundle comes down from the post slot to this clamp
    mv("arm_cable_clamp", pr.arm_cable_clamp(d), T(d.hub.cable_anchor_x, 0, d.arm_top), PETG_O,
       "pr_arm_cable_clamp", "printed", screws=pr.screws_arm_cable_clamp(d))
    # ---- rotating hub: lower bearing in the disc, 4 posts, upper plate and bearing
    h = d.hub
    mv("hub_bearing_housing_lower", pr.hub_bearing_housing(d), T(0, 0, d.disc_top), PETG_B,
       "pr_hub_bearing_housing", "printed", screws=pr.screws_hub_housing(d, True))
    mv("hub_bearing_6008_lower", cat.bearing(h.bearing_od, c.post_dia, h.bearing_w),
       T(0, 0, d.disc_bottom + h.bearing_w / 2), STEEL, "b6008", "bought")
    up_b = h.upper_plate_bottom
    up_t = up_b + h.upper_plate_t
    post_b = d.disc_top + a.root_plate_t
    post_len = up_b - post_b
    for sx in (-1, 1):
        for sy in (-1, 1):
            mv(f"hub_post_{sx:+d}{sy:+d}", cat.extrusion(20, 1, 1, post_len),
               T(sx * h.post_xy, sy * h.post_xy, post_b), ALU, "ext_2020", "extrusion", post_len)
    mv("hub_upper_plate", hl.make_plate(hl.hub_upper_plate(d)), T(0, 0, up_b), ALU, "plate_hub_upper", "plate")
    mv("hub_bearing_housing_upper", pr.hub_bearing_housing(d), T(0, 0, up_t), PETG_B,
       "pr_hub_bearing_housing", "printed", screws=pr.screws_hub_housing(d, False))
    mv("hub_bearing_6008_upper", cat.bearing(h.bearing_od, c.post_dia, h.bearing_w),
       T(0, 0, up_t - d.hub.housing_body_h + h.bearing_w / 2), STEEL, "b6008", "bought")
    # ---- stays: eye bolts on the upper plate, turnbuckles at a 2020 outrigger under the arm tip
    xo = a.r_outer - 20
    zo = d.arm_bottom - 10
    mv("tip_outrigger_2020", cat.extrusion(20, 1, 1, h.outrigger_len),
       L((xo, -h.outrigger_len / 2, zo), (1, 0, 0), (0, 1, 0)), ALU, "ext_2020", "extrusion", h.outrigger_len)
    import numpy as _np
    for sy in (-1, 1):
        sg = '+' if sy > 0 else '-'
        p0, p1 = (_np.array(p) for p in d.stay_points(sy))
        mv(f"stay_eye_bolt_{sg}", cat.eye_bolt_m6(), T(h.stay_anchor_x, sy * h.stay_anchor_y, up_t), STEEL,
           "eye_bolt", "bought")
        # second eye bolt stands on the outrigger (6.5 mm hole drilled down through the 2020, nut below)
        mv(f"stay_tip_eye_bolt_{sg}", cat.eye_bolt_m6(), T(xo, sy * h.stay_tip_y, zo + 10), STEEL,
           "eye_bolt", "bought")
        u = (p1 - p0) / _np.linalg.norm(p1 - p0)
        q0, q1 = p0 + u * 9.0, p1 - u * 9.0           # rope and turnbuckle hooks end inside the eyes
        Lst = float(_np.linalg.norm(q1 - q0))
        tb = 110.0
        rope = cq.Workplane("XY").circle(h.stay_dia / 2).extrude(Lst - tb)
        mv(f"stay_rope_{sg}", rope, L(tuple(q0), _perp(u), tuple(u)), STEEL,
           "stay_rope", "bought", Lst + 300)
        mv(f"stay_turnbuckle_{sg}", cat.turnbuckle_m6(),
           L(tuple(q0 + u * (Lst - tb)), _perp(u), tuple(u)), STEEL, "turnbuckle", "bought")
    # R belt (fixed to the arm) and its clamps
    x_in, x_out = r.rail_x0 - 35.0, a.r_outer - 20.0
    for nm, x in (("inner", x_in), ("outer", x_out)):
        mv(f"r_belt_clamp_{nm}", pr.belt_clamp_r(d), T(x, -20.0, d.arm_top), PETG_O,
           "pr_r_belt_clamp", "printed", screws=pr.screws_belt_clamp_r(d))
    # R cable tray beside the arm (trailing side, -Y): 1 x 1 in U channel on 6 printed brackets
    tray_x0 = 300.0
    tray_xs = [330 + k * (a.r_outer - 400) / 5 for k in range(6)]
    tray = cat.u_channel(a.r_outer - tray_x0 - 50, pr.TRAY, pr.TRAY)
    for x in tray_xs:
        tray = tray.cut(cq.Workplane("XY").center(x - tray_x0, 0).circle(2.25).extrude(3))
    mv("r_cable_tray", tray,
       T(tray_x0, -(a.width / 2 + 10 + pr.TRAY / 2), d.arm_bottom), ALU_DK, "cable_tray", "bought", a.r_outer - tray_x0 - 50)
    for k, x in enumerate(tray_xs):
        mv(f"tray_bracket_{k}", pr.tray_bracket(d), T(x, -a.width / 2, arm_zc), PETG_O,
           "pr_tray_bracket", "printed", screws=pr.screws_tray_bracket(d))
    # R home: switch at the outer end of the arm's +Y side, struck by the carriage plate's outer end 5 mm past R max
    rh_x = (r.r_max + 5.0) - r.mast_offset + r.plate_len / 2 - (pr.r_home_switch_frame(d)[0][0] - pr.KW12["roller"])
    rh = T(rh_x, a.width / 2, arm_zc)
    mv("r_home_mount", pr.r_home_mount(d), rh, PETG_O, "pr_r_home_mount", "printed", screws=pr.screws_r_home_mount(d))
    o, xd, zd = pr.r_home_switch_frame(d)
    mv("r_home_switch", cat.kw12(), rh * L(o, xd, zd), BLACK, "switch", "bought")

    # ---- R carriage -------------------------------------------------------
    R = pose.r
    xp = R - r.mast_offset
    mv("r_carriage_plate", hl.make_plate(hl.r_carriage_plate(d)), T(xp, 0, d.rplate_bottom), ALU, "plate_r_carriage", "plate")
    for sx in (-1, 1):
        mv(f"r_block_{sx:+d}", cat.hgh15ca_block(), T(xp + sx * r.block_pitch / 2, r.rail_y, d.arm_top), STEEL,
           "block_hgh15", "bought")
    mv("r_motor_NEMA17", cat.nema17(), T(xp + r.motor_offset, r.motor_y, d.rplate_top) * rotx(180), BLACK, "nema17", "bought")
    # pinion under the plate, and the omega belt
    pin_top = d.rplate_bottom - 1
    xm, ym = xp + r.motor_offset, r.motor_y
    mv("r_pinion_20T", cat.gt2_pulley_20t_6mm(), T(xm, ym, pin_top) * rotx(180), ALU, "gt2_pulley_6", "bought")
    bz = pin_top - 15
    yl = r.belt_y
    for sx in (-1, 1):
        mv(f"r_idler_{sx}", cat.idler_smooth_6mm(), T(xm + sx * 18, yl + 9 + 0.7, bz - 1.5),
           ALU, "gt2_idler_6", "bought")
    # straight run of the fixed belt (stays with the arm) ...
    mv("r_belt_gt2_6", segment_band([(x_in, yl), (x_out, yl)], 1.4, r.belt_w), T(0, 0, bz), BLACK,
       "gt2_belt_6_open", "bought", x_out - x_in + 60)
    # ... and the omega loop it makes round the pinion (travels with the carriage)
    pts = [(xm - 27, yl), (xm - 18, yl), (xm - 9, yl + 12), (xm - 6.4, ym + 7.4), (xm, ym + 7.8),
           (xm + 6.4, ym + 7.4), (xm + 9, yl + 12), (xm + 18, yl), (xm + 27, yl)]
    mv("r_belt_omega", segment_band(pts, 1.4, r.belt_w), T(0, 0, bz), BLACK, "", "bought")

    # ---- mast and braces ----------------------------------------------
    mb = d.mast_bottom
    hd = z.mast_d / 2
    mv("mast_4040", cat.extrusion(40, 1, 1, z.mast_len), L((R, 0, mb), (0, 1, 0), (0, 0, 1)), ALU,
       "ext_4040_mast", "extrusion", z.mast_len)
    zr_len = d.mast_top - 32 - z.rail_bottom
    mv("mast_rail_HGR15", cat.hgr15_rail(zr_len), L((R + hd, 0, z.rail_bottom), (0, 0, 1), (1, 0, 0)), STEEL,
       "rail_z", "bought", zr_len)
    for k, (dx, dy, rot) in enumerate(((hd, 0, 0), (0, hd, 90), (0, -hd, -90), (-hd, 0, 180))):
        mv(f"mast_foot_bracket_{k}", cat.corner_bracket_40(), T(R + dx, dy, mb) * rotz(rot), ALU_DK, "bracket_40", "bought")
    # no braces: the frame model shows they add only 2 to 6 % (the arm and boom set the sway)

    # ---- Z axis ----------------------------------------------------------
    zb = pose.z
    sxw = R + z.screw_offset
    mv("z_lead_screw_TR8", cat.lead_screw(z.screw_len), T(sxw, 0, z.screw_bottom), (0.75, 0.75, 0.78, 1),
       "tr8_screw", "bought")
    motor_face = z.screw_bottom - 25.0
    mv("z_motor_NEMA17", cat.nema17(), T(sxw, 0, motor_face), BLACK, "nema17", "bought")
    mv("z_motor_mount", pr.z_motor_mount(d), T(sxw, 0, motor_face + 6), PETG_B, "pr_z_motor_mount", "printed", screws=pr.screws_z_motor_mount(d))
    mv("z_coupler", cat.coupler_5_8(), T(sxw, 0, motor_face + 12), ALU, "coupler", "bought")
    mv("z_top_bearing", pr.z_top_bearing(d), T(R, 0, d.mast_top), PETG_B, "pr_z_top_bearing", "printed", screws=pr.screws_z_top_bearing(d))
    mv("z_608_bearing", cat.bearing(22, 8, 7), T(sxw, 0, d.mast_top + 3.5), STEEL, "b608", "bought")
    xb = R + hd + z.rail_h                       # back plate inner face
    xfr = R - hd - z.plate_gap                    # front plate inner face
    for nm, x0, part in (("front", xfr - z.plate_t, hl.z_front_plate(d)), ("back", xb, hl.z_back_plate(d))):
        # plate frame: X tangential, Y up, Z through -> machine: X radial, Y tangential, Z up
        zp = hl.make_plate(part)
        mv(f"z_plate_{nm}", zp, L((x0, 0, zb), (0, 1, 0), (1, 0, 0)) if nm == "back" else
           L((x0 + z.plate_t, 0, zb), (0, -1, 0), (-1, 0, 0)), ALU, f"plate_z_{nm}", "plate")
    for sz in (-1, 1):
        mv(f"z_block_{sz:+d}", cat.hgh15ca_block(), L((R + hd, 0, zb + sz * z.block_pitch / 2), (0, 0, 1), (1, 0, 0)),
           STEEL, "block_hgh15", "bought")
    for sy in (-1, 1):
        for sz in (-1, 1):
            mv(f"z_tie_spacer_{sy:+d}{sz:+d}", cq.Workplane("YZ").circle(5).circle(2.75).extrude(xb - xfr),
               T(xfr, sy * z.tie_y, zb + sz * z.tie_z), ALU_DK, "spacer_z", "made")
    mv("z_nut_block", pr.z_nut_block(d), T(xb + z.plate_t, 0, zb), PETG_B,
       "pr_z_nut_block", "printed", screws=pr.screws_z_nut_block(d))
    mv("z_antibacklash_nut", cat.anti_backlash_nut(), T(sxw, 0, zb), BRASS, "tr8_nut", "bought")
    # Z cable chain envelope beside the mast (-Y side)
    mv("z_cable_chain_envelope", cat.box(20, 20, d.mast_top - 560 - 10),
       T(R, -(20 + 12 + 10 + 14), 560), (0.25, 0.25, 0.25, 0.5), "drag_chain", "bought")
    # Z home: switch on the mast's +Y face, struck by the lower +Y tie spacer 6 mm below Z min
    zh = T(R, hd, pr.z_home_roller_z(d))
    mv("z_home_mount", pr.z_home_mount(d), zh, PETG_B, "pr_z_home_mount", "printed", screws=pr.screws_z_home_mount(d))
    o, xd, zd = pr.z_home_switch_frame(d)
    mv("z_home_switch", cat.kw12(), zh * L(o, xd, zd), BLACK, "switch", "bought")

    # ---- boom and mic -----------------------------------------------------
    xf = R - hd - z.plate_gap - z.plate_t
    mv("boom_socket", pr.boom_socket(d), T(xf, 0, zb), PETG_O, "pr_boom_socket", "printed", screws=pr.screws_boom_socket(d))
    # laser distance module under the boom (locates the speaker before a scan)
    lz = zb - 41.0
    mv("laser_bracket", pr.laser_bracket(d), T(xf, 0, lz), PETG_O, "pr_laser_bracket", "printed", screws=pr.screws_laser_bracket(d))
    mv("laser_distance_module", cat.laser_module(), T(xf - 4 - 48, 0, lz), BLACK, "laser_module", "bought")
    # sway sensor: RP2040 board in a tray above the boom socket, accelerometer on the mic holder
    tz = zb + hl.MCU_TRAY_Z
    mv("sensor_board_tray", pr.mcu_tray(d), T(xf, 0, tz), PETG_B, "pr_mcu_tray", "printed", screws=pr.screws_mcu_tray(d))
    mv("sensor_mcu_board", cat.mcu_board(), T(xf - pr.MCU_TRAY_T + 1.2, 0, tz), GREEN, "mcu_board", "bought")
    # camera: webcam on a printed shelf above the sensor tray, looking along the boom at the mic
    cz = zb + hl.CAM_Z
    mv("camera_bracket", pr.camera_bracket(d), T(xf, 0, cz), PETG_O, "pr_camera_bracket", "printed", screws=pr.screws_camera_bracket(d))
    mv("camera_webcam", cat.webcam(), T(xf + pr.CAM_SCREW_X, 0, cz + pr.CAM_SHELF_Z + pr.CAM_SHELF_T), BLACK, "webcam", "bought")
    t0 = xf - bm.socket_len
    mv("boom_carbon_12mm", cat.carbon_tube(bm.tube_od, bm.tube_id, bm.tube_len + bm.socket_len),
       L((xf, 0, zb), (0, 1, 0), (-1, 0, 0)), CF, "cf_tube", "bought")
    th = t0 - bm.tube_len + bm.holder_overlap
    mv("mic_holder", pr.mic_holder(d), T(th, 0, zb), PETG_O, "pr_mic_holder", "printed", screws=pr.screws_mic_holder(d))
    mv("sway_sensor_board", cat.accel_board(bm.accel_l, bm.accel_w, bm.accel_hole_pitch, bm.accel_hole_off),
       T(th + pr.accel_x(d), pr.ACCEL_PAD_Y, zb), GREEN, "accel_board", "bought")
    mic0 = th - bm.holder_len
    mv("mic", cat.measurement_mic(bm.mic_len_exposed + 25, bm.mic_body_dia, bm.mic_tip_dia),
       L((mic0 + 25, 0, zb), (0, 1, 0), (-1, 0, 0)), (0.6, 0.6, 0.62, 1), "", "reference")
    m.mic_tip = (P * T(R - d.boom_reach, 0, zb)).toTuple()[0]

    # ======================= REFERENCE =====================================
    if with_reference:
        sp = d.speaker
        box = cq.Workplane("XY").box(sp.depth, sp.width, sp.height).translate((0, 0, sp.height / 2))
        box = box.cut(cq.Workplane("YZ").circle(sp.woofer_dia / 2).extrude(-8)
                      .translate((sp.depth / 2, 0, sp.woofer_z_from_bottom)))
        box = box.cut(cq.Workplane("YZ").circle(25).extrude(-8)
                      .translate((sp.depth / 2, 0, sp.height - 110)))
        m.add(f"reference_speaker_{sp.width:.0f}x{sp.depth:.0f}x{sp.height:.0f}", box, T(0, 0, sp.bottom_z), GHOST, "reference", "",
              "reference")
    return m
