"""3D-printed parts (PETG, 4 walls, 40 % infill unless noted).

Each function returns the part in its own frame. The docstring says where
that frame sits in the machine; assembly.py places it. STL files are
exported in this frame, so lay them flat in the slicer as noted.
"""
import math
import cadquery as cq
from .params import Design

M3, M5, M8 = 3.4, 5.5, 8.5


def phi_tension_bar(d: Design):
    """Belt tension slider for the PHI motor. Sits on the drive plate top
    under the heads of the two outboard motor screws. Frame: local X =
    radial (outward), Y = tangential, Z=0 on the plate top, centred on the
    outboard motor hole line. An M5 nut sits in a pocket in the inner face; the
    tension screw from the fixed block pulls the bar (and the motor) outward.
    Print flat."""
    p = 47.14 / 2
    bar = cq.Workplane("XY").box(12.0, 70.0, 8.0).translate((0, 0, 4.0))
    for sy in (-1, 1):
        bar = bar.cut(cq.Workplane("XY").center(0, sy * p).circle(M5 / 2).extrude(8.0))
    bar = bar.cut(cq.Workplane("YZ").workplane(offset=-6.0).center(0, 4.0)
                  .circle(M5 / 2).extrude(12.0))                                     # screw bore
    bar = bar.cut(cq.Workplane("YZ").workplane(offset=-6.0).center(0, 4.0)
                  .polygon(6, 9.4).extrude(4.2))      # M5 nut pocket, open on the inner face so the pull seats it
    return bar


def phi_tension_block(d: Design):
    """Fixed block at the outer end of the drive plate lobe. Frame: local X
    radial, inner face at X=0, Z=0 on the plate top. Two M5 into the plate,
    one radial M5 x 40 tension screw through it. Print flat."""
    blk = cq.Workplane("XY").box(16.0, 34.0, 14.0).translate((8.0, 0, 7.0))
    for sy in (-1, 1):
        blk = blk.cut(cq.Workplane("XY").center(8.0, sy * 11.0).circle(M5 / 2).extrude(14.0))
        blk = blk.cut(cq.Workplane("XY").workplane(offset=9.0).center(8.0, sy * 11.0).circle(4.6).extrude(5.0))
    blk = blk.cut(cq.Workplane("YZ").center(0, 4.0).circle(M5 / 2).extrude(16.0))
    return blk


def belt_clamp_r(d: Design):
    """GT2 6 mm belt end clamp, one at each end of the arm. Frame: sits on
    the arm top (Z=0) centred over the arm's -Y top slot (y = -20 in the
    machine), belt along X at the R pinion's belt line. Two M5 x 30 into
    slot-8 T-nuts."""
    h = d.r.plate_gap - 4.0
    by = d.r.belt_y + 20.0
    c = cq.Workplane("XY").box(30, 32, h).translate((0, -2, h / 2))
    c = c.cut(cq.Workplane("XY").box(32, 1.6, 7).translate((0, by, 8 + 3.5)))      # belt slot
    c = c.cut(cq.Workplane("XY").box(10, 1.2, 7).translate((-6, by + 1.6, 8 + 3.5)))  # tooth lock
    for x in (-9, 9):
        c = c.cut(cq.Workplane("XY").center(x, 0).circle(M5 / 2).extrude(h))
        c = c.cut(cq.Workplane("XY").workplane(offset=h - 5).center(x, 0).circle(4.8).extrude(5))
    return c


def r_idler_block(d: Design):
    """Not separate: the R pinion idlers bolt straight to the carriage plate
    on M5 x 30 with spacers. Kept as a function so the BOM stays explicit."""
    return None


def brace_end(d: Design):
    """Brace end for the 2020 mast braces: a hinge block that takes the
    angle. Frame: base on Z=0 bolts to plate or mast (2 x M5), 2020 brace
    socket on top. Print flat."""
    b = cq.Workplane("XY").box(40, 24, 8).translate((0, 0, 4))
    b = b.union(cq.Workplane("XY").box(24, 24, 20).translate((0, 0, 18)))
    b = b.cut(cq.Workplane("XZ").circle(2.75).extrude(20, both=True).translate((0, 0, 20)))
    for x in (-13, 13):
        b = b.cut(cq.Workplane("XY").center(x, 0).circle(M5 / 2).extrude(8))
    return b


def z_motor_mount(d: Design):
    """NEMA 17 shaft-up under the Z lead screw, bolted to the mast's back
    face. Frame: motor axis on Z at X=0, deck top at Z=0, mast back face at
    X = -(screw_offset - mast_d/2). Print on its back."""
    off = d.z.screw_offset - d.z.mast_d / 2
    deck = cq.Workplane("XY").box(off + 26, 50, 6).translate(((26 - off) / 2, 0, -3))
    deck = deck.cut(cq.Workplane("XY").circle(11.5).extrude(-6))
    deck = (deck.faces(">Z").workplane().rect(31, 31, forConstruction=True)
            .vertices().hole(M3))
    leg = cq.Workplane("XY").box(6, 40, 60).translate((-off + 3, 0, -30))
    leg = leg.cut(cq.Workplane("YZ").pushPoints([(0, -15), (0, -45)])
                  .circle(M5 / 2).extrude(-100, both=True).translate((-off, 0, 0)))
    gus = (cq.Workplane("XZ").polyline([(-off + 6, -6), (-off + 30, -6), (-off + 6, -50)])
           .close().extrude(4).translate((0, 2, 0)))
    gus2 = gus.translate((0, -24, 0))
    return deck.union(leg).union(gus).union(gus2)


def z_top_bearing(d: Design):
    """608 bearing holder at the top of the lead screw, clamps the mast top.
    Frame: mast top face at Z=0, mast centre at X=0 (back face +X)."""
    off = d.z.screw_offset
    b = cq.Workplane("XY").box(off + 32, 44, 12).translate(((off + 32) / 2 - 16, 0, 6))
    b = b.cut(cq.Workplane("XY").center(off, 0).circle(11.1).extrude(7))      # 608 pocket
    b = b.cut(cq.Workplane("XY").center(off, 0).circle(5.0).extrude(12))
    md = d.z.mast_d
    skirt = cq.Workplane("XY").box(md + 8, 44, 30).translate((0, 0, -15))
    skirt = skirt.cut(cq.Workplane("XY").box(md + 0.4, 40.4, 30).translate((0, 0, -15)))
    b = b.union(skirt)
    b = b.cut(cq.Workplane("XY").center(0, 0).circle(M5 / 2).extrude(12))
    return b


def z_nut_block(d: Design):
    """Holds the anti-backlash nut on the Z back plate. Frame: back plate
    outer face at X=0, screw axis at X = screw_offset - (mast_d/2 + rail_h +
    plate_t), nut flange seat at Z=0."""
    sx = d.z.screw_offset - (d.z.mast_d / 2 + d.z.rail_h + d.z.plate_t)
    b = cq.Workplane("XY").box(sx + 16, 34, 20).translate(((sx + 16) / 2, 0, -10))
    b = b.cut(cq.Workplane("XY").center(sx, 0).circle(5.6).extrude(-20))
    b = (b.faces(">Z").workplane().center(sx - (sx + 16) / 2, 0)
         .polarArray(8.0, 45, 360, 4).hole(3.0, 12))
    b = b.cut(cq.Workplane("YZ").pushPoints([(-10, -10), (10, -10)]).circle(M3 / 2)
              .extrude(8))
    return b


def boom_socket(d: Design):
    """Clamps the carbon boom square to the Z front plate. Frame: plate
    face at X=0, boom axis along -X at Y=Z=0. Print on its side."""
    L = d.boom.socket_len
    s = cq.Workplane("YZ").rect(30, 30).extrude(-L)
    s = s.union(cq.Workplane("YZ").rect(60, 40).extrude(-5))           # flange
    s = s.cut(cq.Workplane("YZ").circle(d.boom.tube_od / 2 + 0.15).extrude(-L))
    s = s.cut(cq.Workplane("XY").box(L, 1.5, 15).translate((-L / 2 - 5, 0, 7.5 + 4)))  # clamp slit
    s = s.cut(cq.Workplane("YZ").pushPoints([(-22, -12), (22, -12), (-22, 12), (22, 12)])
              .circle(M3 / 2).extrude(-5))
    return s


def mic_holder(d: Design):
    """Joins the boom tip to the mic, coaxial. Rear sleeve over the tube,
    middle cavity for a right-angle XLR plug (cable exits the slot
    downward), front bore with a TPU sleeve for the mic body.
    Frame: rear face at X=0, axis along -X."""
    b = d.boom
    L, D = b.holder_len, b.holder_dia
    h = cq.Workplane("YZ").circle(D / 2).extrude(-L)
    h = h.cut(cq.Workplane("YZ").circle(b.tube_od / 2 + 0.15).extrude(-b.holder_overlap))
    h = h.cut(cq.Workplane("YZ").workplane(offset=-b.holder_overlap - 2)
              .circle(D / 2 - 2.5).extrude(-(L - b.holder_overlap - 22)))
    h = h.cut(cq.Workplane("XY").box(L - b.holder_overlap - 24, 10, D)
              .translate((-(b.holder_overlap + 2 + (L - b.holder_overlap - 24) / 2), 0, -D / 2)))
    h = h.cut(cq.Workplane("YZ").workplane(offset=-L + 20)
              .circle(b.mic_body_dia / 2 + 1.0).extrude(-20))
    return h


def lip_free_top_pad(d: Design):
    """Printed centring gauge, one of two identical bars that cross with a
    half-lap joint (print 2, each diagonally on a 256 mm bed). The hooked
    ends drop over the seat plate edge, so the 3 mm centre hole marks the
    axis on the cabinet bottom, and the pins at r = 90 give the
    calibration pointer a target. Frame: plate top at Z=0, bar along X.
    Second bar: flip it so the half-laps nest."""
    c = d.column
    R = c.top_plate_dia / 2
    L, w, t = 2 * R + 8, 16.0, 6.0
    g = cq.Workplane("XY").box(L, w, t).translate((0, 0, t / 2))
    for sx in (-1, 1):
        g = g.union(cq.Workplane("XY").box(4, w, 14).translate((sx * (R + 2), 0, t - 7)))
    g = g.cut(cq.Workplane("XY").box(w + 0.3, w + 1, t / 2).translate((0, 0, t * 3 / 4)))   # half lap
    g = g.cut(cq.Workplane("XY").circle(1.5).extrude(t))
    for sx in (-1, 1):
        g = g.union(cq.Workplane("XY").center(sx * 90, 0).circle(3).extrude(t + 15))
    return g


def calibration_pointer(d: Design):
    """Replaces the mic in the holder: same body diameter, fine cone tip at
    the mic's acoustic centre. Frame: axis along +Z, tip at Z = length."""
    b = d.boom
    p = cq.Workplane("XY").circle(b.mic_body_dia / 2).extrude(b.mic_len_exposed - 25)
    p = p.union(cq.Workplane("XY").workplane(offset=b.mic_len_exposed - 25)
                .circle(b.mic_body_dia / 2).workplane(offset=25).circle(0.4).loft())
    return p


def home_switch_mount(d: Design):
    """Adjustable mount for a KW12 micro switch: slotted foot for an M5
    T-nut, two M2.5 holes at 9.5 mm. Frame: foot on Z=0."""
    m = cq.Workplane("XY").box(40, 20, 5).translate((0, 0, 2.5))
    m = m.cut(cq.Workplane("XY").slot2D(24, M5).extrude(5))
    m = m.union(cq.Workplane("XY").box(30, 4, 22).translate((0, 8, 16)))
    m = m.cut(cq.Workplane("XZ").pushPoints([(-4.75, 18), (4.75, 18)]).circle(1.3)
              .extrude(-20).translate((0, 0, 0)))
    return m


def hall_holder(d: Design):
    """Holds the PHI home hall sensor board on the drive plate under the
    disc's magnet track. Frame: drive plate top at Z=0, sensor centre at
    the origin, X radial. 2 x M3 x 8 into tapped holes 24 mm apart
    (tangential). Max height 4 mm so 4 mm air gap to the disc remains.
    Print flat."""
    h = cq.Workplane("XY").box(22, 34, 2.0).translate((0, 0, 1.0))
    h = h.union(cq.Workplane("XY").box(22, 2, 4).translate((0, 8.6, 2)))
    h = h.union(cq.Workplane("XY").box(22, 2, 4).translate((0, -8.6, 2)))
    for y in (-12, 12):
        h = h.cut(cq.Workplane("XY").center(0, y).circle(M3 / 2).extrude(4))
    return h


def bearing_fit_coupon(d: Design):
    """Test print before the hub housings: five 12 mm tall rings with
    pockets 67.9, 68.0, 68.1, 68.2, 68.3 (engraved by notch count). Press
    a 6008 into each; use the size that needs firm hand pressure or a
    soft mallet, then set Hub.pocket_dia to it. Print flat, same
    settings as the housings."""
    c = None
    for i, dia in enumerate((67.9, 68.0, 68.1, 68.2, 68.3)):
        r = (cq.Workplane("XY").circle(dia / 2 + 4).circle(dia / 2).extrude(8)
             .translate((0, i * 0, 0)))
        for k in range(i + 1):
            r = r.cut(cq.Workplane("XY").box(2, 3, 1.2).translate((dia / 2 + 4, 0, 8 - 0.6))
                      .rotate((0, 0, 0), (0, 0, 1), 8 * k))
        r = r.translate(((i % 3) * 80 - 80, (i // 3) * 80 - 40, 0))
        c = r if c is None else c.union(r)
    return c


def hub_bearing_housing(d: Design):
    """Holds a 6008-2RS (40 x 68 x 15) in the rotating hub. Two used: one
    in the hub disc (carries the hub's weight) and one in the upper hub
    plate (radial only). Frame: flange underside on Z=0 (top of the disc
    or plate); the body hangs below into a 100 mm hole, the bearing pocket
    is open at the bottom and the lip above it takes the axial load.
    6 x M4 through the flange. Print flange-down, 100 % infill; ream or
    tune the 68 mm pocket for a light press fit."""
    h = d.hub
    body = cq.Workplane("XY").circle(h.housing_body / 2).extrude(-h.housing_body_h)
    fl = cq.Workplane("XY").circle(h.housing_flange / 2).extrude(h.housing_flange_t)
    m = body.union(fl)
    m = m.cut(cq.Workplane("XY").workplane(offset=-h.housing_body_h).circle(h.pocket_dia / 2).extrude(h.bearing_w))
    m = m.cut(cq.Workplane("XY").workplane(offset=-h.housing_body_h).circle(26.0).extrude(h.housing_body_h + h.housing_flange_t))
    m = m.cut(cq.Workplane("XY").polarArray(57.5, 30, 360, 6).circle(2.2).extrude(h.housing_flange_t))
    return m


def hub_bearing_spacer(d: Design):
    """Ring between the drive plate and the lower bearing's inner ring, so
    the hub's weight goes into the fixed drive plate. Frame: Z=0 on the
    drive plate top. Print flat, 100 % infill."""
    g = d.disc_bottom - d.collar_top
    return cq.Workplane("XY").circle(23.5).circle(20.3).extrude(g)


def laser_bracket(d: Design):
    """Cradle for the laser distance module under the boom socket on the Z
    front plate. Frame: plate face at X=0, cradle floor top at Z=0, module
    reaching along -X. Two M3 into tapped holes in the Z plate, module held
    by two zip ties through the slots. Print on its back."""
    back = cq.Workplane("XY").box(4, 46, 29).translate((-2, 0, 5.5))   # clears the wheel bolt heads
    floor = cq.Workplane("XY").box(46, 50, 3).translate((-4 - 23, 0, -1.5))
    lip = cq.Workplane("XY").box(3, 50, 6).translate((-4 - 46 + 1.5, 0, 1.5))
    b = back.union(floor).union(lip)
    b = b.cut(cq.Workplane("YZ").pushPoints([(-15, 10), (15, 10)]).circle(M3 / 2).extrude(-10))
    for x in (-15, -38):
        b = b.cut(cq.Workplane("XY").box(4, 54, 3).translate((x, 0, -1.5)).cut(
            cq.Workplane("XY").box(4, 44, 3).translate((x, 0, -1.5))))
    return b


def tray_bracket(d: Design):
    """Clips the R cable tray (20 x 50 mm U channel, 1 m) to the arm side
    slot. Frame: arm side face at Y=0 (tray to -Y), arm centre height Z=0."""
    b = cq.Workplane("XY").box(20, 8, 20).translate((0, -4, 0))
    b = b.union(cq.Workplane("XY").box(20, 36, 4).translate((0, -25, -12)))
    b = b.union(cq.Workplane("XY").box(20, 4, 54).translate((0, -40, 13)))
    b = b.cut(cq.Workplane("XZ").circle(M5 / 2).extrude(-10))
    return b


def rim_belt_gluing_clamp(d: Design):
    """Holds the two ends of the rim belt tooth-to-tooth while the glue
    cures. Frame: inner face on the rim at Y=0 (curved to the rim radius)."""
    R = d.phi.disc_rim_dia / 2
    c = cq.Workplane("XY").circle(R + 12).circle(R).extrude(d.phi.disc_t)
    wedge = (cq.Workplane("XY").polyline([(0, 0), (R + 30, -25), (R + 30, 25)]).close()
             .extrude(d.phi.disc_t))
    return c.intersect(wedge).translate((-R, 0, 0))


PRINTED = [
    # (function, qty, filename, print note)
    (phi_tension_bar, 1, "phi_tension_bar", "flat, 100 % infill"),
    (phi_tension_block, 1, "phi_tension_block", "flat, 100 % infill"),
    (belt_clamp_r, 2, "r_belt_clamp", "flat"),
    (brace_end, 6, "brace_end", "flat"),
    (z_motor_mount, 1, "z_motor_mount", "on its back"),
    (z_top_bearing, 1, "z_top_bearing", "upside down"),
    (z_nut_block, 1, "z_nut_block", "flange seat up"),
    (boom_socket, 1, "boom_socket", "on its side"),
    (laser_bracket, 1, "laser_bracket", "on its back"),
    (mic_holder, 1, "mic_holder", "upright, front sleeve in TPU optional"),
    (home_switch_mount, 2, "home_switch_mount", "flat"),
    (hall_holder, 1, "phi_hall_holder", "flat"),
    (bearing_fit_coupon, 1, "TEST_bearing_fit_coupon", "flat, same settings as the hub housings; print first"),
    (hub_bearing_housing, 2, "hub_bearing_housing", "flange down, 100 % infill, pocket size from the fit coupon"),
    (hub_bearing_spacer, 1, "hub_bearing_spacer", "flat, 100 % infill"),
    (tray_bracket, 6, "tray_bracket", "on its side"),
    (lip_free_top_pad, 2, "centring_gauge_bar", "on its side, diagonally on the bed (238 mm diagonal span)"),
    (calibration_pointer, 1, "calibration_pointer", "upright, 0.12 mm layers"),
    (rim_belt_gluing_clamp, 1, "rim_belt_gluing_clamp", "flat"),
]
