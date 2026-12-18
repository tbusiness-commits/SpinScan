"""3D-printed parts (PETG, 4 walls, 40 % infill unless noted).

Each function returns the part in its own frame. The docstring says where
that frame sits in the machine; assembly.py places it. STL files are
exported in this frame, so lay them flat in the slicer as noted.
"""
import math
import cadquery as cq
from .params import Design
from .screws import Screw

M3, M5, M8 = 3.4, 5.5, 8.5


PHI_TB_H = 11.0      # tension bar height
PHI_TS_Z = 5.5       # tension screw axis above the drive plate (M5 head clears the plate)


PHI_TB_HALF = 38.0   # tension bar half length (carries the pulley guard legs outboard of the motor screws)
GUARD_Y = 33.5       # pulley guard screws
GUARD_TOP = 28.5     # guard top above the drive plate (arm underside is at 35.5)


def phi_pulley_guard(d: Design):
    """Cap over the PHI pulley and its belt nip. Two legs stand on the ends
    of the tension bar, so the guard moves with the motor when the belt is
    tensioned. Frame: the tension bar's frame (X radial outward, Z=0 on the
    drive plate top, origin on the outboard motor screw line); the pulley
    is at X = -23.57. 2 x M3 x 22 through the legs thread-form into the
    bar. Print upside down (cap on the bed)."""
    p = 47.14 / 2
    cap = box(-p - 16, 6, -PHI_TB_HALF, PHI_TB_HALF, GUARD_TOP - 2.5, GUARD_TOP)
    g = cap
    for sy in (-1, 1):
        g = g.union(box(-6, 6, sy * 29.0, sy * PHI_TB_HALF, PHI_TB_H, GUARD_TOP) if sy > 0
                    else box(-6, 6, -PHI_TB_HALF, -29.0, PHI_TB_H, GUARD_TOP))
        g = g.cut(cyl(M3 / 2, (0, sy * GUARD_Y, PHI_TB_H), (0, 0, 1), GUARD_TOP - PHI_TB_H))
        g = g.cut(cyl(3.1, (0, sy * GUARD_Y, GUARD_TOP - 3.2), (0, 0, 1), 3.2))
    # skirt on the two open sides keeps fingers and cables out of the nip from the side
    for sy in (-1, 1):
        y0, y1 = (PHI_TB_HALF - 2.0, PHI_TB_HALF) if sy > 0 else (-PHI_TB_HALF, -PHI_TB_HALF + 2.0)
        g = g.union(box(-p - 16, -6, y0, y1, 14.0, GUARD_TOP))
    return g


def post_cable_saddle(d: Design):
    """Liner for the cable slot ground in the hollow post: snaps round the
    post, its collar reaches into the slot and covers the ground edges.
    Frame: post axis on Z, slot centre at the origin, slot facing +X. Two
    zip ties in the grooves hold it. Print standing up."""
    c = d.column
    ro = c.post_dia / 2
    hh = c.cable_slot_h / 2 + 9.0
    ring = cq.Workplane("XY").circle(ro + 3.5).circle(ro + 0.15).extrude(2 * hh).translate((0, 0, -hh))
    ring = ring.cut(box(-ro - 6, -ro * 0.55, -ro * 0.75, ro * 0.75, -hh, hh))          # open at the back: snaps on
    w, h = c.cable_slot_w - 0.5, c.cable_slot_h - 0.5
    col = box(ro - 7.5, ro + 3.5, -w / 2, w / 2, -h / 2, h / 2)
    win = box(ro - 8, ro + 4, -w / 2 + 1.6, w / 2 - 1.6, -h / 2 + 1.6, h / 2 - 1.6)
    s = ring.union(col).cut(win)
    for zz in (-hh + 4.5, hh - 4.5):                                                    # zip-tie grooves
        s = s.cut(cq.Workplane("XY").circle(ro + 4).circle(ro + 2.3).extrude(3.2).translate((0, 0, zz - 1.6)))
    return s


def base_cable_bushing(d: Design):
    """Sleeve through the cable way under the post (base plate and long
    4080), so no cable touches a drilled edge. Frame: axis on Z, Z=0 at
    the underside of the cross; flange below. Push in from below while the
    base is upside down. Print flange down."""
    c, b = d.column, d.base
    L = b.prof_h + b.plate_t
    s = cq.Workplane("XY").circle(c.base_hole / 2 - 0.2).extrude(L)
    s = s.union(cq.Workplane("XY").circle(c.base_hole / 2 + 5).extrude(-3.0))
    return s.cut(cq.Workplane("XY").circle(c.base_hole / 2 - 2.0).extrude(L + 3.0).translate((0, 0, -3.0)))


def arm_cable_clamp(d: Design):
    """Rotating end of the cable twist section: holds the bundle on the arm
    top where it comes down from the post slot. Frame: arm top at Z=0,
    cable channel centred on the arm's centre line (Y=0), X along the arm;
    the fixing screw is over the -Y top slot (Y=-20). One M5 x 14
    (counterbored) into a slot-8 T-nut; two zip ties through the wall slots
    close the channel. Print as it stands."""
    b = box(-12, 12, -30, 15, 0, 9.5)
    for y0, y1 in ((-15, -11), (11, 15)):
        b = b.union(box(-12, 12, y0, y1, 9.5, 30))
    b = b.cut(cyl(M5 / 2, (0, -20, 0), (0, 0, 1), 9.5))
    b = b.cut(cyl(M5_CB / 2, (0, -20, 4.5), (0, 0, 1), 5.0))
    for x in (-7, 7):
        b = b.cut(box(x - 2, x + 2, -16, 16, 22.0, 24.2))                               # zip-tie slots
    return b


MCU_TRAY_T = 4.0
CAM_FOOT_T = 5.0        # camera bracket foot on the plate
CAM_SHELF_Z = 8.0       # shelf underside above the screw line (the plate's top edge is 7 above it)
CAM_SHELF_T = 5.0
CAM_SHELF_L = 48.0      # shelf reach toward the axis
CAM_SCREW_X = -28.0     # 1/4-20 camera screw


def camera_bracket(d: Design):
    """Shelf for a USB webcam on the Z front plate, above the sensor tray:
    the camera rides with the mic and looks along the boom. Frame: plate
    face at X=0, part toward -X (the axis), Y tangential, Z up, origin on
    the line of its two screws. 2 x M3 x 10 into the tapped plate; the
    camera sits on the shelf on a 1/4-20 x 3/8 in screw from below (its
    tripod thread). Two ribs carry the shelf. Print on its back."""
    b = box(-CAM_FOOT_T, 0, -20, 20, -6.5, CAM_SHELF_Z + CAM_SHELF_T)
    b = b.union(box(-CAM_SHELF_L, 0, -20, 20, CAM_SHELF_Z, CAM_SHELF_Z + CAM_SHELF_T))
    for y0 in (-20.0, 16.0):                                                              # ribs
        rib = (cq.Workplane("XZ").polyline([(-CAM_FOOT_T, -6.5), (-CAM_FOOT_T, CAM_SHELF_Z), (-CAM_SHELF_L + 6, CAM_SHELF_Z)]).close()
               .extrude(-4.0).translate((0, y0, 0)))
        b = b.union(rib)
    from .holes import CAM_Y
    for sy in (-1, 1):
        b = b.cut(cyl(M3 / 2, (-CAM_FOOT_T, sy * CAM_Y, 0), (1, 0, 0), CAM_FOOT_T))
    b = b.cut(cyl(6.6 / 2, (CAM_SCREW_X, 0, CAM_SHELF_Z), (0, 0, 1), CAM_SHELF_T))        # 1/4-20 clearance
    b = b.cut(box(CAM_SCREW_X - 12, CAM_SCREW_X - 9, -20, 20, CAM_SHELF_Z + CAM_SHELF_T - 1.5, CAM_SHELF_Z + CAM_SHELF_T))  # cable tie groove
    return b


def mcu_tray(d: Design):
    """Tray for the sway sensor's RP2040-Zero board on the Z front plate,
    above the boom socket. Frame: plate face at X=0, tray toward -X, Y
    tangential, Z up, centred on the two screws. 2 x M3 x 8 into the tapped
    plate; the board lies in the pocket on foam tape or a dab of hot glue,
    USB-C toward +Y. Print on its back."""
    from .holes import MCU_TRAY_Y
    t = box(-MCU_TRAY_T, 0, -MCU_TRAY_Y - 5, MCU_TRAY_Y + 5, -12.5, 12.5)
    t = t.cut(box(-MCU_TRAY_T, -MCU_TRAY_T + 1.2, -12.0, 12.0, -9.3, 9.3))               # board pocket
    for sy in (-1, 1):
        t = t.cut(cyl(M3 / 2, (-MCU_TRAY_T, sy * MCU_TRAY_Y, 0), (1, 0, 0), MCU_TRAY_T))
    for zz in (-12.5, 12.5):                                                             # tie-down notches for the two leads
        t = t.cut(box(-MCU_TRAY_T, 0, -2.0, 2.0, zz - 1.2, zz + 1.2))
    return t


def phi_tension_bar(d: Design):
    """Belt tension slider for the PHI motor. Sits on the drive plate top
    under the heads of the two outboard motor screws. Frame: local X =
    radial (outward), Y = tangential, Z=0 on the plate top, centred on the
    outboard motor hole line. An M5 nut sits in a pocket in the inner face; the
    tension screw from the fixed block pulls the bar (and the motor) outward.
    Print flat."""
    p = 47.14 / 2
    bar = box(-6, 6, -PHI_TB_HALF, PHI_TB_HALF, 0, PHI_TB_H)
    for sy in (-1, 1):
        bar = bar.cut(cyl(M5 / 2, (0, sy * p, 0), (0, 0, 1), PHI_TB_H))
        bar = bar.cut(cyl(1.4, (0, sy * GUARD_Y, 2.0), (0, 0, 1), PHI_TB_H - 2.0))       # pulley guard, M3 thread-forming
    bar = bar.cut(cyl(M5 / 2, (-6, 0, PHI_TS_Z), (1, 0, 0), 12))                      # screw bore
    bar = bar.cut(hexprism(8.2, (-6, 0, PHI_TS_Z), (1, 0, 0), 4.2))   # M5 nut pocket, open on the inner face
    return bar


def phi_tension_block(d: Design):
    """Fixed block at the outer end of the drive plate lobe. Frame: local X
    radial, inner face at X=0, Z=0 on the plate top. Two M5 into the plate,
    one radial M5 x 40 tension screw through it. Print flat."""
    blk = cq.Workplane("XY").box(16.0, 34.0, 14.0).translate((8.0, 0, 7.0))
    for sy in (-1, 1):
        blk = blk.cut(cq.Workplane("XY").center(8.0, sy * 11.0).circle(M5 / 2).extrude(14.0))
        blk = blk.cut(cq.Workplane("XY").workplane(offset=9.0).center(8.0, sy * 11.0).circle(4.6).extrude(5.0))
    blk = blk.cut(cyl(M5 / 2, (0, 0, PHI_TS_Z), (1, 0, 0), 16.0))
    return blk


def r_idler_block(d: Design):
    """Not separate: the R pinion idlers bolt straight to the carriage plate
    on M5 x 30 with spacers. Kept as a function so the BOM stays explicit."""
    return None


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
           .close().extrude(4).translate((0, 18, 0)))          # XZ extrudes toward -Y: y 14..18
    gus2 = gus.translate((0, -32, 0))                          # y -18..-14; the M5 heads sit between
    return deck.union(leg).union(gus).union(gus2)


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


LASER_SCREW_Y = (-27.0, 27.0)


def laser_bracket(d: Design):
    """Cradle for the laser distance module under the boom socket on the Z
    front plate. Frame: plate face at X=0, cradle floor top at Z=0, module
    reaching along -X. Two M3 into tapped holes in the Z plate, module held
    by two zip ties through the slots. Print on its back."""
    back = box(-4, 0, -31, 31, -9, 20)          # 62 wide: the screws sit beside the module
    floor = box(-4 - 49, -4, -25, 25, -3, 0)            # module 48 long, 1 mm play
    lip = box(-4 - 52, -4 - 49, -25, 25, -3, 3)          # low lip: stays below the lenses
    b = back.union(floor).union(lip)
    for y in LASER_SCREW_Y:
        b = b.cut(cyl(M3 / 2, (-4, y, 10), (1, 0, 0), 4))
    for x in (-15, -38):
        b = b.cut(cq.Workplane("XY").box(4, 54, 3).translate((x, 0, -1.5)).cut(
            cq.Workplane("XY").box(4, 44, 3).translate((x, 0, -1.5))))
    return b


# ---------------------------------------------------------------------------
def cyl(r, p, dirn, length):
    """Cylinder of radius r from point p along dirn (explicit, no plane
    conventions)."""
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r, length, cq.Vector(*p), cq.Vector(*dirn)))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def hexprism(af, p, dirn, length):
    """Nut trap: hexagon across flats af, from p along dirn for length."""
    n = cq.Vector(*dirn).normalized()
    xd = cq.Vector(0, 0, 1).cross(n) if abs(n.z) < 0.9 else cq.Vector(1, 0, 0).cross(n)
    pl = cq.Plane(origin=cq.Vector(*p), xDir=xd.normalized(), normal=n)
    return cq.Workplane(pl).polygon(6, af / math.cos(math.radians(30))).extrude(length)


GT2_P = 2.0


def belt_clamp_r(d: Design):
    """GT2 6 mm belt end clamp, one at each end of the arm. Frame: sits on
    the arm top (Z=0) centred over the arm's -Y top slot (machine y = -20),
    belt along X at the R belt line and height. The belt end goes into a
    slot whose wall carries GT2 tooth pockets, so it locks tooth in tooth;
    a zip tie in the top channel stops it backing out. Two M5 x 30
    (counterbored) into slot-8 T-nuts. Print on its back."""
    h = d.r.plate_gap - 4.0
    by = d.r.belt_y + 20.0
    bz = (d.rplate_bottom - 16.0) - d.arm_top            # belt bottom above the arm top
    c = box(-15, 15, -18, 14, 0, h)
    sw, sh = 1.5, d.r.belt_w + 1.0
    c = c.cut(box(-16, 16, by - sw / 2, by + sw / 2, bz - 0.5, bz - 0.5 + sh))
    for k in range(-7, 8):
        c = c.cut(box(k * GT2_P - 0.55, k * GT2_P + 0.55, by + sw / 2, by + sw / 2 + 0.8, bz - 0.5, bz - 0.5 + sh))
    c = c.cut(box(9.5, 12.5, -18, 14, h - 2.2, h))                                    # zip-tie channel
    for x in (-9, 9):
        c = c.cut(cyl(M5 / 2, (x, 0, 0), (0, 0, 1), h))
        c = c.cut(cyl(4.8, (x, 0, h - 5), (0, 0, 1), 5))
    return c


def z_top_bearing(d: Design):
    """608 bearing cap at the top of the lead screw, on the mast top.
    Frame: mast top face at Z=0, mast centre at X=0 (lead screw at +X).
    One M8 x 20 (counterbored) into the tapped mast end; a skirt locates
    it square on the mast. Print upside down."""
    off = d.z.screw_offset
    md = d.z.mast_d
    b = box(-md / 2 - 4, off + 16, -24, 24, 0, 14)
    b = b.cut(cyl(11.1, (off, 0, 0), (0, 0, 1), 7.2))          # 608 pocket from below
    b = b.cut(cyl(6.0, (off, 0, 0), (0, 0, 1), 14))
    sk = box(-md / 2 - 4, md / 2 + 4, -24, 24, -28, 0).cut(box(-md / 2 - 0.2, md / 2 + 0.2, -md / 2 - 0.2, md / 2 + 0.2, -28, 0))
    b = b.union(sk)
    b = b.cut(cyl(4.25, (0, 0, 0), (0, 0, 1), 14))
    b = b.cut(cyl(7.0, (0, 0, 8), (0, 0, 1), 6))
    return b


def z_nut_block(d: Design):
    """Holds the TR8 anti-backlash nut on the Z back plate's outer face.
    Frame: back plate outer face at X=0, +X away from the mast, screw axis
    at X = sx, nut flange seat at Z=0 (the block hangs below). Two M4 x 12
    run along X through counterbores into tapped holes in the back plate;
    the nut flange takes 4 x M3 x 12 that thread-form into 2.8 mm holes.
    Print flange seat down."""
    z = d.z
    sx = z.screw_offset - (z.mast_d / 2 + z.rail_h + z.plate_t)
    xe = sx + 14.0
    b = box(0, xe, -21, 21, -22, 0)
    b = b.cut(cyl(5.6, (sx, 0, -10), (0, 0, 1), 10))           # nut body
    b = b.cut(cyl(7.6, (sx, 0, -22), (0, 0, 1), 12))           # spring section relief
    for k in range(4):
        a = math.radians(45 + 90 * k)
        b = b.cut(cyl(1.4, (sx + 8 * math.cos(a), 8 * math.sin(a), -10), (0, 0, 1), 10))
    for y in (-14, 14):
        b = b.cut(cyl(2.25, (0, y, -11), (1, 0, 0), xe))
        b = b.cut(cyl(4.3, (8, y, -11), (1, 0, 0), xe - 8))
    return b


def boom_socket(d: Design):
    """Clamps the carbon boom square to the Z front plate. Frame: plate
    face at X=0, boom axis along -X at Y=Z=0. Slit on top, closed by an
    M3 x 25 across it (counterbore +Y, nut trap -Y). 4 x M3 x 10 through
    the flange into the tapped plate. Print on its side (+Y down)."""
    L = d.boom.socket_len
    s = box(-L, 0, -15, 15, -15, 15).union(box(-5, 0, -30, 30, -20, 20))
    s = s.cut(cyl(d.boom.tube_od / 2 + 0.15, (0, 0, 0), (-1, 0, 0), L))
    s = s.cut(box(-L - 1, -7, -0.75, 0.75, 4, 19))                                     # clamp slit
    for y in (-22, 22):
        for zz in (-12, 12):
            s = s.cut(cyl(M3 / 2, (0, y, zz), (-1, 0, 0), 5))
    xc = -(L + 7) / 2
    s = s.cut(cyl(M3 / 2, (xc, -15, 10.5), (0, 1, 0), 30))
    s = s.cut(cyl(3.1, (xc, 10, 10.5), (0, 1, 0), 5))
    s = s.cut(hexprism(5.6, (xc, -15, 10.5), (0, 1, 0), 3))
    return s


def mic_holder(d: Design):
    """Joins the boom tip to the mic, coaxial. A flat pad on the +Y side
    carries the sway sensor board (2 x M3 x 6 thread-forming). Rear: boom sleeve (epoxy the
    tube in). Middle: cavity for a straight XLR female plug (up to 24 mm
    over the body, 70 mm with its boot); the cable leaves through the slot
    underneath. Front: 19.3 mm grip for the mic body, slit on top, closed
    by an M3 x 16 through a clamp boss (nut trap -Y).
    Frame: rear face at X=0, axis along -X. Print standing on its rear face."""
    b = d.boom
    L, D = b.holder_len, b.holder_dia
    ov, cav, grip = b.holder_overlap, b.holder_cavity, b.holder_grip
    h = cyl(D / 2, (0, 0, 0), (-1, 0, 0), L)
    xg = ov + 2 + cav
    # flat pad on the +Y side for the sway sensor board (45 degree lead-in on the bed side, so it prints without support)
    xm, yp, hw = accel_x(d), ACCEL_PAD_Y, b.accel_w / 2 + 1.5
    pad = (cq.Workplane("XY").polyline([(xm + b.accel_l / 2 + 8.5, yp - 6.5), (xm + b.accel_l / 2 + 2, yp),
                                        (xm - b.accel_l / 2 - 2, yp), (xm - b.accel_l / 2 - 2, yp - 6.5)])
           .close().extrude(2 * hw).translate((0, 0, -hw)))
    h = h.union(pad)
    h = h.union(box(-(xg + grip) + 2, -xg - 2, -8, 8, 0, D / 2 + 6))                  # clamp boss
    h = h.cut(cyl(b.tube_od / 2 + 0.15, (0, 0, 0), (-1, 0, 0), ov))
    h = h.cut(cyl(b.holder_cavity_dia / 2, (-(ov + 2), 0, 0), (-1, 0, 0), cav))
    h = h.cut(box(-(ov + 2 + 30), -(ov + 2), -5.5, 5.5, -D / 2 - 1, 0))                 # cable exit underneath
    h = h.cut(cyl(b.mic_body_dia / 2 + 0.15, (-xg, 0, 0), (-1, 0, 0), L - xg))
    h = h.cut(box(-L - 1, -xg + 1, -0.75, 0.75, 0, D / 2 + 7))                          # grip slit
    xc, zc = -(xg + grip / 2), D / 2 + 2.5
    h = h.cut(cyl(M3 / 2, (xc, -8, zc), (0, 1, 0), 16))
    h = h.cut(cyl(3.1, (xc, 5, zc), (0, 1, 0), 3))
    h = h.cut(hexprism(5.6, (xc, -8, zc), (0, 1, 0), 3))
    for sx in (-1, 1):                                                                   # sensor board, M3 thread-forming
        h = h.cut(cyl(1.4, (xm + sx * b.accel_hole_pitch / 2, yp - 6.0, b.accel_hole_off), (0, 1, 0), 6.0))
    return h


ACCEL_PAD_Y = 18.0    # pad face, from the holder axis


def accel_x(d: Design):
    """Sensor board centre along the holder (holder frame X): mid cavity."""
    b = d.boom
    return -(b.holder_overlap + 2 + b.holder_cavity / 2)


def hall_holder(d: Design):
    """Holds a bare A3144 hall switch (TO-92) flat face up on the drive
    plate under the disc's magnet track. Frame: drive plate top at Z=0,
    sensor centre at the origin, X radial. 2 x M3 x 8 (counterbored) into
    the tapped drive plate, 24 mm apart tangentially; leads run radially
    inward in a channel. 3.5 mm tall: about 4.5 mm air gap to the magnet.
    Print flat."""
    t = 3.5
    h = box(-8, 8, -17, 17, 0, t)
    h = h.cut(box(-2.4, 2.4, -2.6, 2.6, t - 1.8, t))
    h = h.cut(box(-8, -2.4, -1.5, 1.5, t - 1.2, t))
    for y in (-12, 12):
        h = h.cut(cyl(M3 / 2, (0, y, 0), (0, 0, 1), t))
        h = h.cut(cyl(3.0, (0, y, t - 1.8), (0, 0, 1), 1.8))
    return h


TRAY = 25.4          # 1 x 1 in aluminium U channel (Home Depot / Lowe's)


def tray_bracket(d: Design):
    """Carries the R cable tray (1 x 1 in aluminium U channel) beside the
    arm. Frame: arm side face at Y=0 (tray to -Y), arm centre height Z=0.
    Web against the arm, one M5 x 10 (counterbored from the tray side)
    into a slot-8 T-nut; the tray sits on the shelf against the web and
    takes one M4 x 8 down into a 3.5 mm hole (thread-forming; drill the
    tray 4.5 there). Print on its side."""
    a = d.arm
    zs = -a.height / 2                                     # shelf top = arm underside
    b = box(-10, 10, -10, 0, zs, a.height / 2 - 2)
    b = b.union(box(-10, 10, -(10 + TRAY + 3), 0, zs - 6, zs))
    b = b.union(box(-10, 10, -(10 + TRAY + 3), -(10 + TRAY), zs, zs + 10))
    b = b.cut(cyl(M5 / 2, (0, -10, 0), (0, 1, 0), 10))
    b = b.cut(cyl(4.8, (0, -10, 0), (0, 1, 0), 5.5))
    b = b.cut(cyl(1.75, (0, -(10 + TRAY / 2), zs - 6), (0, 0, 1), 6))
    return b


KW12 = dict(l=20.0, h=10.0, t=6.4, pitch=9.5, hole_z=2.9, roller_x=6.0, roller=18.0)
M2, M2_NUT, M5_CB = 2.4, 4.0, 9.6


def _switch_holes(part, holes, axis, slot_dir, nut_face, nut_dir, depth):
    """M2 clearance holes for the switch, slotted +/-1.5 mm along slot_dir
    (switch hole height varies by maker), with slotted nut traps."""
    for p in holes:
        for k in (-1.5, -0.75, 0, 0.75, 1.5):
            q = tuple(p[i] + k * slot_dir[i] for i in range(3))
            part = part.cut(cyl(M2 / 2, q, axis, depth))
            n = list(q)
            n[nut_face[0]] = nut_face[1]
            part = part.cut(hexprism(M2_NUT + 0.3, tuple(n), nut_dir, 1.8))
    return part


def r_home_switch_frame(d: Design):
    """KW12 pose in the R home mount frame: origin, xdir, zdir. Roller
    points -X (toward the hub); body bottom (terminal edge) faces +X."""
    zt = (d.rplate_bottom + d.r.plate_t / 2) - (d.arm_bottom + d.arm.height / 2)
    return (8.0, 8.0, zt - KW12["roller_x"]), (0, 0, 1), (-1, 0, 0)


def r_home_mount(d: Design):
    """R home switch mount at the OUTER end of the arm's +Y side slot (R
    homes outward, so homing never swings the mic into the stand). Frame:
    machine axes, origin on the arm's +Y face at the arm's centre height,
    at the T-nut. The KW12 stands on the riser's +Y face, roller pointing
    -X at the R carriage plate's mid thickness; the plate's outer end
    strikes it at home. One M5 x 14 (counterbored) into a slot-8 T-nut, so
    the whole mount slides along the arm to set home. 2 x M2 x 16 + nuts
    hold the switch (slotted 3 mm for switch tolerance). Print on its back
    (-Y down)."""
    (xs, ys, zc), _, _ = r_home_switch_frame(d)
    b = box(-12, 12, 0, 8, -14, 14)
    b = b.union(box(-2, 14, 0, 8, -14, zc + 12))
    b = b.cut(cyl(M5 / 2, (0, 0, 0), (0, 1, 0), 8))
    b = b.cut(cyl(M5_CB / 2, (0, 4.5, 0), (0, 1, 0), 3.5))
    hx = xs - KW12["hole_z"]
    holes = [(hx, 0, zc - KW12["pitch"] / 2), (hx, 0, zc + KW12["pitch"] / 2)]
    return _switch_holes(b, holes, (0, 1, 0), (1, 0, 0), (1, 0.0), (0, 1, 0), 8)


def z_home_switch_frame(d: Design):
    """KW12 pose in the Z home mount frame: origin, xdir, zdir."""
    return (2.0, 18.5, -KW12["roller"]), (0, -1, 0), (0, 0, 1)


def z_home_roller_z(d: Design):
    """Height of the Z switch roller top: the lower +Y tie spacer (radius 5)
    reaches it 6 mm below the lowest boom height."""
    return d.z.boom_min - 6.0 - d.z.tie_z - 5.0


def z_home_mount(d: Design):
    """Z home switch mount on the mast's +Y face slot, under the lower +Y
    tie spacer of the Z carriage (the spacer strikes the roller). Frame:
    machine axes, origin on the mast's +Y face at the slot centre, at the
    roller top height. The KW12 sits on the +X face of a flange standing
    out from the mast, roller up. One M5 x 14 (counterbored) into a slot-8
    T-nut, so the mount slides up and down the mast to set home. 2 x M2 x 12
    + nuts hold the switch. Print on its back (-Y down)."""
    (x0, y0, z0), _, _ = z_home_switch_frame(d)
    b = box(-14, 14, 0, 8, -46, -8)
    b = b.union(box(-3, x0, 0, 31, -24, -8))
    b = b.cut(cyl(M5 / 2, (0, 0, -36), (0, 1, 0), 8))
    b = b.cut(cyl(M5_CB / 2, (0, 4.5, -36), (0, 1, 0), 3.5))
    hz = z0 + KW12["hole_z"]
    holes = [(-3, y0 - KW12["pitch"] / 2, hz), (-3, y0 + KW12["pitch"] / 2, hz)]
    return _switch_holes(b, holes, (1, 0, 0), (0, 0, 1), (0, -3.0), (1, 0, 0), 3 + x0)


def rim_belt_gluing_clamp(d: Design):
    """Holds the two ends of the rim belt tooth to tooth while the glue
    cures: a 50 degree band over the belt with a flange on the disc top,
    fixed by 2 x #6 x 5/8 in wood screws (remove after curing).
    Frame: disc top at Z=0, rim at X=0 (disc centre at X = -R)."""
    R = d.phi.disc_rim_dia / 2
    t = d.phi.disc_t
    c = cq.Workplane("XY").circle(R + 1.6 + 3).circle(R + 1.6).extrude(-t)
    c = c.union(cq.Workplane("XY").circle(R + 1.6 + 3).circle(R - 16).extrude(4))
    a = math.radians(25)
    wedge = (cq.Workplane("XY").polyline([(0, 0), (2 * R * math.cos(a), -2 * R * math.sin(a)),
                                         (2 * R * math.cos(a), 2 * R * math.sin(a))]).close()
             .extrude(30).translate((0, 0, -25)))
    c = c.intersect(wedge)
    for deg in (-15, 15):
        c = c.cut(cyl(2.0, ((R - 8) * math.cos(math.radians(deg)), (R - 8) * math.sin(math.radians(deg)), 0), (0, 0, 1), 4))
    return c.translate((-R, 0, 0))


PRINTED = [
    # (function, qty, filename, how it lies on the bed, rotations applied to the STL, settings beyond the defaults)
    (phi_tension_bar, 1, "phi_tension_bar", "flat, as modelled", [], "100 % infill"),
    (phi_pulley_guard, 1, "phi_pulley_guard", "upside down: cap on the bed, legs up", [("x", 180)], ""),
    (post_cable_saddle, 1, "post_cable_saddle", "standing up (post axis vertical)", [], "0.12 mm layers"),
    (base_cable_bushing, 1, "base_cable_bushing", "flange down", [], ""),
    (arm_cable_clamp, 1, "arm_cable_clamp", "as it stands (arm side down)", [], ""),
    (mcu_tray, 1, "sensor_board_tray", "on its back (plate side down)", [("y", 90)], ""),
    (camera_bracket, 1, "camera_bracket", "on its back (plate side down), shelf standing up", [("y", 90)], ""),
    (phi_tension_block, 1, "phi_tension_block", "flat, as modelled", [], "100 % infill"),
    (belt_clamp_r, 2, "r_belt_clamp", "flat, arm side down", [], "6 walls"),
    (z_motor_mount, 1, "z_motor_mount", "upside down: deck on the bed, leg up", [("x", 180)], "6 walls"),
    (z_top_bearing, 1, "z_top_bearing", "upside down: top on the bed, skirt up", [("x", 180)], ""),
    (z_nut_block, 1, "z_nut_block", "nut seat on the bed", [("x", 180)], "100 % infill"),
    (boom_socket, 1, "boom_socket", "standing on its flange (bore vertical)", [("y", 90)], "6 walls"),
    (laser_bracket, 1, "laser_bracket", "on its back (plate side down)", [("y", 90)], ""),
    (mic_holder, 1, "mic_holder", "standing on its rear face (bores vertical)", [("y", 90)], "6 walls"),
    (r_home_mount, 1, "r_home_switch_mount", "on its back (arm side down)", [("x", 90)], ""),
    (z_home_mount, 1, "z_home_switch_mount", "on its back (mast side down)", [("x", 90)], ""),
    (hall_holder, 1, "phi_hall_holder", "flat, as modelled", [], "0.12 mm layers"),
    (bearing_fit_coupon, 1, "TEST_bearing_fit_coupon", "flat; print first, same settings as the housings", [], "100 % infill"),
    (hub_bearing_housing, 2, "hub_bearing_housing", "flange down", [("x", 180)], "100 % infill; pocket size from the coupon"),
    (hub_bearing_spacer, 1, "hub_bearing_spacer", "flat", [], "100 % infill"),
    (tray_bracket, 6, "tray_bracket", "on its side (L profile on the bed)", [("y", 90)], ""),
    (lip_free_top_pad, 2, "centring_gauge_bar", "on its side, diagonal on the bed", [("x", 90), ("z", 45)], ""),
    (calibration_pointer, 1, "calibration_pointer", "upright, tip up", [], "0.12 mm layers"),
    (rim_belt_gluing_clamp, 1, "rim_belt_gluing_clamp", "flange down", [("x", 180)], ""),
]

BED = 256.0          # Bambu P2S build plate


def print_pose(fn, rots, d: Design):
    """The part as it lies on the bed: rotated, centred, bottom on Z=0."""
    w = fn(d)
    for ax, deg in rots:
        w = w.rotate((0, 0, 0), {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[ax], deg)
    bb = w.val().BoundingBox()
    return w.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


# ---------------------------------------------------------------------------
# Screws of each printed part, in the part's own frame (checked by screws.py)
# ---------------------------------------------------------------------------
def _ring_pts(n, r, a0):
    return [(r * math.cos(math.radians(a0 + k * 360 / n)), r * math.sin(math.radians(a0 + k * 360 / n))) for k in range(n)]


def screws_phi_tension_bar(d):
    p = 47.14 / 2
    return [Screw("PHI", "NEMA 23, outboard pair, through the tension bar and drive plate", "M5", 35, "SHCS",
                  (0, sy * p, PHI_TB_H), (0, 0, -1), "nyloc", extras="M5 washer, M5 nyloc") for sy in (-1, 1)]


def screws_pulley_guard(d):
    return [Screw("PHI", "Pulley guard legs into the tension bar", "M3", 22, "SHCS", (0, sy * GUARD_Y, GUARD_TOP - 3.2), (0, 0, -1),
                  "form", "phi_tension_bar", note="thread-forms into the 2.8 printed holes") for sy in (-1, 1)]


def screws_arm_cable_clamp(d):
    return [Screw("Hub", "Arm cable clamp to the arm top slot", "M5", 14, "SHCS", (0, -20, 4.5), (0, 0, -1), "tnut",
                  "arm_4080", "slot-8 M5 T-nut")]


def screws_mcu_tray(d):
    from .holes import MCU_TRAY_Y
    return [Screw("Z axis", "Sensor board tray to the tapped front plate", "M3", 8, "SHCS", (-MCU_TRAY_T, sy * MCU_TRAY_Y, 0), (1, 0, 0),
                  "tap", "z_plate_front") for sy in (-1, 1)]


def screws_camera_bracket(d):
    from .holes import CAM_Y
    return [Screw("Z axis", "Camera bracket to the tapped front plate", "M3", 10, "SHCS", (-CAM_FOOT_T, sy * CAM_Y, 0), (1, 0, 0),
                  "tap", "z_plate_front") for sy in (-1, 1)]


def screws_phi_tension_block(d):
    s = [Screw("PHI", "Tension block to the drive plate", "M5", 25, "SHCS", (8, sy * 11, 9), (0, 0, -1), "nyloc",
               extras="M5 washer, M5 nyloc") for sy in (-1, 1)]
    s.append(Screw("PHI", "Belt tension screw, block to the nut in the bar", "M5", 40, "SHCS", (16, 0, PHI_TS_Z), (-1, 0, 0),
                   "nut", extras="M5 nut (in the bar pocket)", note="turn to pull the motor outward"))
    return s


def screws_belt_clamp_r(d):
    h = d.r.plate_gap - 4.0
    return [Screw("R axis", "R belt end clamp to the arm top slot", "M5", 30, "SHCS", (x, 0, h - 5), (0, 0, -1), "tnut",
                  "arm_4080", "slot-8 M5 T-nut") for x in (-9, 9)]


def screws_z_motor_mount(d):
    off = d.z.screw_offset - d.z.mast_d / 2
    s = [Screw("Z axis", "Z motor to its printed mount", "M3", 10, "SHCS", (x, y, 0), (0, 0, -1), "tap", "z_motor_NEMA17")
         for x in (-15.5, 15.5) for y in (-15.5, 15.5)]
    s += [Screw("Z axis", "Z motor mount to the mast's outer slot", "M5", 16, "BHCS", (-off + 6, 0, z), (-1, 0, 0), "tnut",
                "mast_4040", "slot-8 M5 T-nut") for z in (-15, -45)]
    return s


def screws_z_top_bearing(d):
    return [Screw("Z axis", "Top bearing cap into the tapped mast end", "M8", 20, "SHCS", (0, 0, 8), (0, 0, -1), "tap",
                  "mast_4040", "M8 washer", "tap the mast's centre bore M8, 20 deep")]


def screws_z_nut_block(d):
    z = d.z
    sx = z.screw_offset - (z.mast_d / 2 + z.rail_h + z.plate_t)
    s = [Screw("Z axis", "Nut block to the tapped back plate", "M4", 12, "SHCS", (8, y, -11), (-1, 0, 0), "tap", "z_plate_back")
         for y in (-14, 14)]
    s += [Screw("Z axis", "Anti-backlash nut flange into the nut block", "M3", 12, "SHCS",
                (sx + x, y, 3.5), (0, 0, -1), "form", "z_nut_block", note="thread-forms into the 2.8 printed holes")
          for x, y in _ring_pts(4, 8.0, 45)]
    return s


def screws_boom_socket(d):
    L = d.boom.socket_len
    s = [Screw("Z axis", "Boom socket to the tapped front plate", "M3", 10, "SHCS", (-5, y, z), (1, 0, 0), "tap", "z_plate_front")
         for y in (-22, 22) for z in (-12, 12)]
    s.append(Screw("Z axis", "Boom clamp across the socket slit", "M3", 25, "SHCS", (-(L + 7) / 2, 10, 10.5), (0, -1, 0), "nut",
                   extras="M3 nut (in the trap)"))
    return s


def screws_mic_holder(d):
    b = d.boom
    xg = b.holder_overlap + 2 + b.holder_cavity
    return [Screw("Z axis", "Mic clamp across the holder slit", "M3", 14, "SHCS", (-(xg + b.holder_grip / 2), 5, b.holder_dia / 2 + 2.5),
                  (0, -1, 0), "nut", extras="M3 nut (in the trap)", note="snug only: the mic body is aluminium"),
            *[Screw("Z axis", "Sway sensor board to the mic holder pad", "M3", 6, "SHCS",
                    (accel_x(d) + sx * b.accel_hole_pitch / 2, ACCEL_PAD_Y + 1.6, b.accel_hole_off), (0, -1, 0), "form", "mic_holder",
                    note="thread-forms into the 2.8 printed holes; snug only") for sx in (-1, 1)]]


def screws_hall_holder(d):
    return [Screw("PHI", "Hall holder to the tapped drive plate", "M3", 6, "SHCS", (0, y, 1.7), (0, 0, -1), "tap", "drive_plate")
            for y in (-12, 12)]


def screws_tray_bracket(d):
    zs = -d.arm.height / 2
    return [Screw("R axis", "Cable tray bracket to the arm side slot", "M5", 14, "SHCS", (0, -4.5, 0), (0, 1, 0), "tnut",
                  "arm_4080", "slot-8 M5 T-nut"),
            Screw("R axis", "Cable tray down into the bracket shelf", "M4", 8, "BHCS", (0, -(10 + TRAY / 2), zs + 1.6), (0, 0, -1),
                  "form", "tray_bracket", note="drill the tray 4.5 at each bracket")]


def screws_r_home_mount(d):
    (xs, ys, zc), _, _ = r_home_switch_frame(d)
    hz = xs - KW12["hole_z"]
    return [Screw("R axis", "R home mount to the arm side slot", "M5", 14, "SHCS", (0, 4.5, 0), (0, -1, 0), "tnut",
                  "arm_4080", "slot-8 M5 T-nut", "slide along the arm to set home, then tighten"),
            *[Screw("R axis", "KW12 switch to the R home mount", "M2", 16, "SHCS", (hz, ys + KW12["t"], zc + dz), (0, -1, 0), "nut",
                    extras="M2 nut (in the trap)") for dz in (-KW12["pitch"] / 2, KW12["pitch"] / 2)]]


def screws_z_home_mount(d):
    (x0, y0, z0), _, _ = z_home_switch_frame(d)
    hz = z0 + KW12["hole_z"]
    return [Screw("Z axis", "Z home mount to the mast side slot", "M5", 14, "SHCS", (0, 4.5, -36), (0, -1, 0), "tnut",
                  "mast_4040", "slot-8 M5 T-nut", "slide up or down the mast to set home, then tighten"),
            *[Screw("Z axis", "KW12 switch to the Z home mount", "M2", 12, "SHCS", (x0 + KW12["t"], y0 + dy, hz), (-1, 0, 0), "nut",
                    extras="M2 nut (in the trap)") for dy in (-KW12["pitch"] / 2, KW12["pitch"] / 2)]]


def screws_laser_bracket(d):
    return [Screw("Z axis", "Laser cradle to the tapped front plate", "M3", 8, "SHCS", (-4, y, 10), (1, 0, 0), "tap", "z_plate_front")
            for y in LASER_SCREW_Y]


def screws_hub_housing(d, lower):
    h = d.hub
    if lower:
        return [Screw("Hub", "Lower bearing housing through the disc", "M4", 20, "SHCS", (x, y, h.housing_flange_t), (0, 0, -1),
                      "teenut", "hub_disc", "M4 tee nut (pressed into the disc from below)") for x, y in _ring_pts(6, 57.5, 30)]
    return [Screw("Hub", "Upper bearing housing to the upper hub plate", "M4", 20, "SHCS", (x, y, h.housing_flange_t), (0, 0, -1),
                  "nyloc", extras="M4 washer, M4 nyloc") for x, y in _ring_pts(6, 57.5, 30)]
