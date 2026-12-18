"""Bought parts, modelled from catalog dimensions.

Each function returns a cadquery Workplane in the part's own frame.
Geometry is simplified where it doesn't matter for fit (no bearing balls,
no thread forms), but every outside dimension, bore and mounting hole that
another part mates to is to the catalog figure quoted in the docstring.
Swap in vendor STEP files in Fusion if you want full detail.
"""
import math
import cadquery as cq


# --------------------------------------------------------------------------
# Aluminium extrusion
# --------------------------------------------------------------------------
def _profile_sketch(series, nx, ny):
    """Cross-section of a T-slot / V-slot profile, centred on the origin.

    series 20: OpenBuilds V-Slot (slot opening 6.2, V lips, 4.2 centre bores).
    series 40: 40-series slot 8 (opening 8.2, cavity 20 wide, 6.8 bores for M8).
    nx, ny = modules across (X) and up (Y): 2080 = (4, 1) at series 20.
    """
    p = series
    W, H = nx * p, ny * p
    if series == 20:
        open_w, lip, cav_w, cav_d, v_top, bore = 6.2, 1.8, 11.0, 4.3, 9.16, 4.2
    else:
        open_w, lip, cav_w, cav_d, v_top, bore = 8.2, 4.3, 20.0, 7.9, 8.2, 6.8

    outer = cq.Workplane("XY").rect(W, H).extrude(1)
    cuts = None

    def slot_at(cx, cy, ang):
        # build a slot pointing into the profile from +Y face, then rotate
        s = (cq.Workplane("XY")
             .polyline([(-v_top / 2, 0.01), (-open_w / 2, -1.2 if series == 20 else 0),
                        (-open_w / 2, -lip), (-cav_w / 2, -lip - 1.0),
                        (-cav_w / 2, -lip - cav_d + 2), (-open_w / 2, -lip - cav_d),
                        (open_w / 2, -lip - cav_d), (cav_w / 2, -lip - cav_d + 2),
                        (cav_w / 2, -lip - 1.0), (open_w / 2, -lip),
                        (open_w / 2, -1.2 if series == 20 else 0), (v_top / 2, 0.01)])
             .close().extrude(1))
        return s.rotate((0, 0, 0), (0, 0, 1), ang).translate((cx, cy, 0))

    for i in range(nx):
        x = -W / 2 + p / 2 + i * p
        for c in (slot_at(x, H / 2, 0), slot_at(x, -H / 2, 180)):
            cuts = c if cuts is None else cuts.union(c)
    for j in range(ny):
        y = -H / 2 + p / 2 + j * p
        for c in (slot_at(W / 2, y, -90), slot_at(-W / 2, y, 90)):
            cuts = cuts.union(c)
    for i in range(nx):
        for j in range(ny):
            x = -W / 2 + p / 2 + i * p
            y = -H / 2 + p / 2 + j * p
            cuts = cuts.union(cq.Workplane("XY").center(x, y).circle(bore / 2).extrude(1))
    return outer.cut(cuts).faces("<Z").wires()


def extrusion(series, nx, ny, length):
    """Profile along +Z from 0 to length. Real section, so slots line up for
    T-nuts in Fusion."""
    sec = _profile_sketch(series, nx, ny)
    face = cq.Workplane("XY").add(sec.vals()).toPending()
    # rebuild from wires: outer wire plus inner wires (bores)
    wires = sec.vals()
    outer = max(wires, key=lambda w: w.BoundingBox().DiagonalLength)
    inner = [w for w in wires if w is not outer]
    f = cq.Face.makeFromWires(outer, inner)
    return cq.Workplane("XY").add(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, length)))


# --------------------------------------------------------------------------
# Motors
# --------------------------------------------------------------------------
def nema17(body=48.0):
    """NEMA 17, 42.3 square, 31.0 hole pitch M3, 22 x 2 boss, 5 x 24 shaft.
    Face on Z=0, body down to -body, shaft up."""
    m = (cq.Workplane("XY").rect(42.3, 42.3).extrude(-body)
         .edges("|Z").chamfer(4.0))
    m = m.faces(">Z").workplane().rect(31.0, 31.0, forConstruction=True) \
        .vertices().hole(2.5, 4.5)              # M3 tapped 4.5 deep
    m = m.union(cq.Workplane("XY").circle(11.0).extrude(2.0))
    m = m.union(cq.Workplane("XY").circle(2.5).extrude(24.0))
    return m


def nema23_closed_loop():
    """StepperOnline 23HS30-5004D-E1000 (1-CLTS20 kit): 57 x 57, 2.0 N.m,
    body plus encoder 101 mm, 47.14 hole pitch (5.2 holes), 38.1 x 1.6 boss,
    8 x 21 shaft. Face on Z=0."""
    m = (cq.Workplane("XY").rect(57.0, 57.0).extrude(-7.0)
         .edges("|Z").chamfer(5.0))
    m = m.faces(">Z").workplane().rect(47.14, 47.14, forConstruction=True) \
        .vertices().hole(5.2, 7.0)
    # body behind the 7 mm flange: corners relieved so nuts fit on the screws
    m = m.union(cq.Workplane("XY").workplane(offset=-80.0).rect(57.0, 57.0).extrude(73.0)
                .edges("|Z").chamfer(18.0))
    enc = cq.Workplane("XY").workplane(offset=-101.0).rect(54, 54).extrude(21.0)
    m = m.union(enc)
    m = m.union(cq.Workplane("XY").circle(19.05).extrude(1.6))
    m = m.union(cq.Workplane("XY").circle(4.0).extrude(21.0))
    return m


# --------------------------------------------------------------------------
# Wheels, bearings, pulleys, screws
# --------------------------------------------------------------------------
def v_wheel():
    """OpenBuilds Solid V-Wheel: OD 23.89, width 10.23, 5 mm bore
    (2 x 625-2RS). Axis Z, centred on Z=0."""
    w = 10.23
    prof = (cq.Workplane("XZ")
            .polyline([(2.5, -w / 2), (11.95 - 2.9, -w / 2), (11.95, -1.2),
                       (11.95, 1.2), (11.95 - 2.9, w / 2), (2.5, w / 2)])
            .close())
    return prof.revolve(360, (0, 0, 0), (0, 1, 0))


def bearing(od, idia, w):
    return (cq.Workplane("XY").circle(od / 2).circle(idia / 2).extrude(w)
            .translate((0, 0, -w / 2)))


def gt2_pulley_20t_10mm():
    """GT2 20T for 10 mm belt, 8 mm bore: pitch dia 12.73, flanges 18,
    hub 16 x 7, overall 18. Z=0 at hub end."""
    p = cq.Workplane("XY").circle(8.0).extrude(7.0)
    p = p.union(cq.Workplane("XY").workplane(offset=7.0).circle(9.0).extrude(1.0))
    p = p.union(cq.Workplane("XY").workplane(offset=8.0).circle(6.1).extrude(10.0))
    p = p.union(cq.Workplane("XY").workplane(offset=17.0).circle(9.0).extrude(1.0))
    return p.faces(">Z").workplane().hole(8.0)


def gt2_pulley_20t_6mm():
    """GT2 20T for 6 mm belt, 5 mm bore: pitch dia 12.73, OD 16, length 16."""
    p = cq.Workplane("XY").circle(8.0).extrude(7.0)
    p = p.union(cq.Workplane("XY").workplane(offset=7.0).circle(6.1).extrude(8.0))
    p = p.union(cq.Workplane("XY").workplane(offset=15.0).circle(8.0).extrude(1.0))
    return p.faces(">Z").workplane().hole(5.0)


def idler_smooth_6mm():
    """GT2 smooth idler, 5 mm bore, 18 OD flanges, 12 belt surface, 8.5 wide."""
    p = cq.Workplane("XY").circle(9.0).extrude(1.0)
    p = p.union(cq.Workplane("XY").workplane(offset=1.0).circle(6.0).extrude(6.5))
    p = p.union(cq.Workplane("XY").workplane(offset=7.5).circle(9.0).extrude(1.0))
    return p.faces(">Z").workplane().hole(5.0)


def lead_screw(length):
    """TR8 stainless lead screw (8 mm OD; TR8x2 single start by default). Along +Z."""
    return cq.Workplane("XY").circle(4.0).extrude(length)


def anti_backlash_nut():
    """TR8 POM anti-backlash nut (match the screw lead): flange 22 dia x 3.5, 16 mm hole circle
    (4 x 3.5), body 10.2 dia, spring section, total 26 long. Flange at Z=0."""
    n = cq.Workplane("XY").circle(11.0).extrude(3.5)
    n = n.faces(">Z").workplane().polarArray(8.0, 45, 360, 4).hole(3.5)
    n = n.union(cq.Workplane("XY").circle(5.1).extrude(-11.0))
    n = n.union(cq.Workplane("XY").workplane(offset=-15).circle(7.0).extrude(4.0))
    n = n.union(cq.Workplane("XY").workplane(offset=-26).circle(5.1).extrude(11.0))
    return n.faces(">Z").workplane().hole(8.0)


def coupler_5_8():
    """Flexible jaw-less beam coupler 5 to 8 mm, D19 x L25."""
    return cq.Workplane("XY").circle(9.5).circle(2.5).extrude(25.0)


def lazy_susan(od, idia, t):
    """12 in square-race steel lazy susan, simplified as an annulus."""
    return cq.Workplane("XY").circle(od / 2).circle(idia / 2).extrude(t)


def leveling_foot():
    """M8 x 60 levelling foot, 40 mm swivel base. Base on Z=0, stud up."""
    f = cq.Workplane("XY").circle(20).extrude(8)
    f = f.union(cq.Workplane("XY").workplane(offset=8).polygon(6, 19).extrude(6))
    f = f.union(cq.Workplane("XY").workplane(offset=14).circle(4).extrude(40))
    return f


def corner_bracket_40():
    """Cast 4040 corner bracket, 40 x 40 x 35 legs, 8 mm walls, 9 mm slots.
    Inside corner on the origin, legs along +X and +Z, width along Y."""
    t, L, W = 8.0, 40.0, 35.0
    b = (cq.Workplane("XZ").polyline([(0, 0), (L, 0), (L, t), (t, L), (0, L)])
         .close().extrude(-W).translate((0, -W / 2, 0)))
    return b.cut(cq.Workplane("XY").box(L, W - 2 * 4, L).translate((L / 2 + t, 0, L / 2 + t)))


def corner_bracket_20():
    """2020 cast corner bracket, 20 x 20 x 20, 4 mm wall."""
    t, L, W = 4.0, 20.0, 20.0
    return (cq.Workplane("XZ").polyline([(0, 0), (L, 0), (L, t), (t, L), (0, L)])
            .close().extrude(-W).translate((0, -W / 2, 0)))


def kw12():
    """KW12 / SS-5GL class roller lever micro switch: body 20 x 6.4 x 10,
    two 2.3 mm holes 9.5 apart, 2.9 above the terminal edge, roller top
    18 above it. Frame: body bottom (terminal edge) centre on the origin,
    length along X, mounting face at Y=0 with the body toward +Y, roller
    up (+Z) near the +X end."""
    b = cq.Workplane("XY").box(20, 6.4, 10).translate((0, 3.2, 5))
    for x in (-4.75, 4.75):
        b = b.cut(cq.Workplane("XZ").center(x, 2.9).circle(1.15).extrude(-6.4))
    b = b.union(cq.Workplane("XY").box(14, 2.0, 1.0).translate((-1, 3.2, 10.5)))
    b = b.union(cq.Workplane("XZ").center(6, 15.5).circle(2.5).extrude(-3).translate((0, 1.7, 0)))
    b = b.union(cq.Workplane("XY").box(2.0, 3.0, 5.0).translate((6, 3.2, 12.5)))
    for x in (-8, 0, 8):
        b = b.union(cq.Workplane("XY").box(0.6, 3.0, 4.0).translate((x, 3.2, -2)))
    return b


def u_channel(length, w=25.4, h=25.4, t=1.6):
    """Aluminium U channel along +X, open on top, bottom on Z=0, centred on Y."""
    c = cq.Workplane("XY").box(length, w, h).translate((length / 2, 0, h / 2))
    return c.cut(cq.Workplane("XY").box(length, w - 2 * t, h).translate((length / 2, 0, h / 2 + t)))


def barbell_plate(dia, t, hole):
    return cq.Workplane("XY").circle(dia / 2).circle(hole / 2).extrude(t)


def carbon_tube(od, idia, length):
    """Pultruded carbon tube along +Z."""
    return cq.Workplane("XY").circle(od / 2).circle(idia / 2).extrude(length)


def measurement_mic(length, body_dia, tip_dia):
    """Generic measurement mic (EMM-6 / ECM8000 class) along +Z, tip at
    Z = length. The rear XLR is inside the printed holder. Measure your mic
    and change Boom.mic_* in params.py."""
    m = cq.Workplane("XY").circle(body_dia / 2).extrude(length * 0.45)
    m = m.union(cq.Workplane("XY").workplane(offset=length * 0.45)
                .circle(body_dia / 2).workplane(offset=length * 0.35)
                .circle(tip_dia / 2).loft())
    m = m.union(cq.Workplane("XY").workplane(offset=length * 0.8)
                .circle(tip_dia / 2).extrude(length * 0.2))
    return m


def box(x, y, z):
    """Electronics boxes etc.: base on Z=0, centred in X/Y."""
    return cq.Workplane("XY").box(x, y, z).translate((0, 0, z / 2))


def linear_shaft(dia, length, bore=0.0, slot=None):
    """Hardened linear shaft, solid or hollow (McMaster 5964K54: 40 OD,
    26 ID, -0.025/0). Z=0 at the bottom end. slot = (z centre, width,
    height): a cable window ground through the wall on the +X side."""
    s = cq.Workplane("XY").circle(dia / 2)
    if bore:
        s = s.circle(bore / 2)
    s = s.extrude(length)
    if slot:
        zc, w, h = slot
        s = s.cut(cq.Workplane("XY").box(dia / 2 + 2, w, h).translate((dia / 4 + 1, 0, zc)))
    return s


def accel_board(l=21.0, w=16.0, pitch=15.24, off=5.5):
    """MPU-6050 breakout (GY-521): about 21 x 16 x 1.6 with two 3 mm holes
    15.24 apart near one long edge. Frame: board back on Y=0, thickness
    toward +Y, long side along X, centred; hole line at Z = off."""
    b = cq.Workplane("XY").box(l, 1.6, w).translate((0, 0.8, 0))
    for x in (-pitch / 2, pitch / 2):
        b = b.cut(cq.Workplane("XZ").center(x, off).circle(1.6).extrude(-1.6))
    return b.union(cq.Workplane("XY").box(4, 1.0, 4).translate((0, 2.1, -2)))


def mcu_board():
    """RP2040-Zero class board (23.5 x 18 x 1.6, USB-C at one short end).
    Frame: back on X=0, thickness toward -X, long side along Y, centred."""
    b = cq.Workplane("XY").box(1.6, 23.5, 18.0).translate((-0.8, 0, 0))
    return b.union(cq.Workplane("XY").box(3.2, 7.5, 9.0).translate((-3.2, 8.0, 0)))


def webcam():
    """USB webcam of the common 1080p class with a 1/4-20 tripod thread in
    its foot (about 94 wide, 30 tall, 30 deep on a 12 mm foot). Frame: foot
    underside on Z=0 centred on the tripod thread, lens toward -X."""
    foot = cq.Workplane("XY").box(30.0, 34.0, 12.0).translate((0, 0, 6.0))
    body = cq.Workplane("XY").box(30.0, 94.0, 30.0).translate((0, 0, 12.0 + 15.0))
    lens = cq.Workplane("YZ").circle(11.0).extrude(-4.0).translate((-15.0, 0, 27.0))
    return foot.union(body).union(lens)


def shf40():
    """SHF40 flange-type shaft support (aluminium): flange 102 x 67 x 16
    with rounded ends, boss 56 dia, 40 overall, 40 bore, 2 x M10 at 80,
    one clamp screw across a slit. Approximate outline from a seller's
    table; check your supplier's drawing. Frame: flange face on Z=0,
    boss along +Z."""
    f = cq.Workplane("XY").slot2D(102.0, 67.0).extrude(16.0)
    f = f.union(cq.Workplane("XY").circle(28.0).extrude(40.0))
    f = f.cut(cq.Workplane("XY").circle(20.0).extrude(40.0))
    f = f.cut(cq.Workplane("XY").pushPoints([(-40, 0), (40, 0)]).circle(5.5).extrude(16.0))
    f = f.cut(cq.Workplane("XY").workplane(offset=16.0).center(0, 24.0).rect(2.0, 10.0).extrude(24.0))
    return f


def shaft_collar_40():
    """Two-piece clamp collar, 40 bore, 64 OD, 17 wide. Z=0 at one face."""
    return cq.Workplane("XY").circle(32.0).circle(20.0).extrude(17.0)


def turnbuckle_m6():
    """M6 hook-and-eye turnbuckle body, about 110 long closed. Along +Z."""
    b = cq.Workplane("XY").circle(6.0).extrude(70.0).translate((0, 0, 20))
    b = b.union(cq.Workplane("XY").circle(3.0).extrude(110.0))
    return b


def eye_bolt_m6():
    """M6 eye bolt with nut, eye 25 OD. Z=0 at the plate face, eye up."""
    e = cq.Workplane("XY").circle(3.0).extrude(10.0)
    e = e.union(cq.Workplane("XZ").center(0, 22.0).circle(12.5).circle(7.0).extrude(3.0, both=True))
    return e



def laser_module():
    """Serial laser distance module, DFRobot SEN0366 class (48 x 42 x 18,
    about 60 g). Beam along -X from the face at X=0; base on Z=0,
    centred in Y. Lens positions are approximate: check the real module."""
    b = cq.Workplane("XY").box(48, 42, 18).translate((24, 0, 9))
    for y in (-9, 9):
        b = b.cut(cq.Workplane("YZ").center(y, 9).circle(4.0).extrude(1.0))
    return b


def hall_module():
    """Bare A3144 hall switch (TO-92 UA, 4.1 x 3.0 x 1.5) lying flat face
    up, leads along -X. Frame: body underside on Z=0, centred."""
    b = cq.Workplane("XY").box(4.1, 3.0, 1.5).translate((0, 0, 0.75))
    for y in (-1.27, 0, 1.27):
        b = b.union(cq.Workplane("XY").box(6.0, 0.4, 0.4).translate((-5.05, y, 0.75)))
    return b


def hgr15_rail(length):
    """HIWIN-type HGR15 profile rail (Amazon/clone sizes): 15 wide, 15
    tall, M4 counterbored holes at 60 pitch, 20 from the first end. Along
    +X from 0 to length, bottom on Z=0, centred on Y=0."""
    r = cq.Workplane("XY").box(length, 15.0, 15.0).translate((length / 2, 0, 7.5))
    r = r.cut(cq.Workplane("YZ").center(7.5, 10.0).rect(3.0, 3.0).extrude(length))
    r = r.cut(cq.Workplane("YZ").center(-7.5, 10.0).rect(3.0, 3.0).extrude(length))
    n = int((length - 20) // 60) + 1
    pts = [(20 + 60 * i, 0) for i in range(n) if 20 + 60 * i < length - 5]
    r = r.cut(cq.Workplane("XY").pushPoints(pts).circle(2.25).extrude(15.0))
    r = r.cut(cq.Workplane("XY").workplane(offset=9.7).pushPoints(pts).circle(3.75).extrude(5.3))
    return r


def hgh15ca_block():
    """HGH15CA carriage: 61.4 long, 34 wide, top 28 above the rail bottom,
    underside 4.3 above it, 4 x M4 at 26 x 26 on top. Frame: rail bottom on
    Z=0, block centred on X=0, Y=0."""
    b = cq.Workplane("XY").box(61.4, 34.0, 28.0 - 4.3).translate((0, 0, 4.3 + (28.0 - 4.3) / 2))
    b = b.cut(cq.Workplane("XY").box(62, 15.6, 15.2).translate((0, 0, 7.6)))
    return b.faces(">Z").workplane().rect(26, 26, forConstruction=True).vertices().hole(3.3, 6)
