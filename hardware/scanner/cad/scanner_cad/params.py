"""All design dimensions for the SpinScan Scanner, in millimetres.

Coordinate system (matches the build guide):
  origin on the floor at the scanner axis, Z up.
  PHI = 0 points the arm along +X. The speaker's front baffle faces +X.
  "radial" = distance from the axis along the arm, "tangential" = across it.

Change a value here and rerun build.py: every part, the assembly, the
drawings, the BOM and the checks follow.
"""
from dataclasses import dataclass, field
import math


@dataclass
class Room:
    width: float = 3048.0      # 10 ft
    length: float = 4572.0     # 15 ft
    ceiling: float = 2286.0    # 7.5 ft
    axis_from_end_wall: float = 1520.0

    @property
    def mid_height(self):
        return self.ceiling / 2.0


@dataclass
class Speaker:
    """Largest speaker the rig is designed for (a reference box)."""
    width: float = 500.0
    depth: float = 500.0
    height: float = 1000.0
    mass_kg: float = 45.4      # 100 lb
    centre_z: float = 1290.0   # bottom at 790, so the bottom cap outer layer sits at the Z low limit
    # near-field bass pass targets on the reference box (baffle coords:
    # y across the baffle, z from cabinet bottom)
    woofer_z_from_bottom: float = 250.0
    woofer_dia: float = 210.0
    rear_port_z_from_bottom: float = 150.0

    @property
    def bottom_z(self):
        return self.centre_z - self.height / 2

    @property
    def top_z(self):
        return self.centre_z + self.height / 2

    @property
    def corner_radius(self):
        return math.hypot(self.width / 2, self.depth / 2)


@dataclass
class Base:
    foot_height: float = 25.0          # floor to underside of the cross
    cross_len: float = 1200.0          # long 4080 member
    prof_w: float = 80.0               # 4080 lying flat: 80 wide
    prof_h: float = 40.0               # 40 tall
    plate_size: float = 300.0          # steel centre plate (kept clear of the PHI motor, which hangs from the drive plate)
    plate_t: float = 6.0
    ballast_dia: float = 255.0         # 10 lb iron plate
    ballast_t: float = 28.0
    ballast_hole: float = 51.0
    ballast_r: float = 420.0           # radial position on each cross arm

    @property
    def cross_bottom(self):
        return self.foot_height

    @property
    def cross_top(self):
        return self.foot_height + self.prof_h

    @property
    def plate_top(self):
        return self.cross_top + self.plate_t


@dataclass
class Column:
    """Centre post: a 40 mm HOLLOW hardened linear shaft (26 mm bore) held by
    SHF40 clamp flanges (base plate, under the drive plate, under the
    speaker seat). The speaker cable and the arm's cable bundle run inside
    it, so nothing fixed has to cross the arm's sweep."""
    post_dia: float = 40.0             # McMaster 5964K54: 40 OD, 26 ID, -0.025/0, 1000 long, cut to length
    post_bore: float = 26.0
    base_hole: float = 25.0            # cable way drilled through the base plate and the long 4080 under the post
    cable_slot_w: float = 14.0         # slot ground in the post inside the hub cage: the arm bundle leaves here
    cable_slot_h: float = 40.0
    cable_slot_below_upper: float = 45.0   # slot centre below the upper bearing housing
    seat_hole: float = 22.0            # speaker cable comes up through the seat centre
    seat_groove_w: float = 12.0        # ... and lies in a groove to the rim, under the cabinet
    seat_groove_d: float = 9.0
    strap_x: float = 70.0              # two hold-down straps pass under the seat in shallow dados at x = +/-70
    strap_w: float = 28.0
    strap_d: float = 3.0
    small_seat_dia: float = 150.0      # second seat for cabinets narrower than the big one
    collar_bottom: float = 173.0       # underside of the 6 mm drive plate (sets PHI belt height)
    collar_t: float = 6.0
    collar_dia: float = 320.0          # (old round drive plate, unused)
    drive_plate_w: float = 250.0       # drive plate: plain rectangle along the PHI motor direction
    drive_plate_back: float = 125.0    # from the axis away from the motor
    standoff_r: float = 125.0          # 4 standoffs tie the drive plate to the base plate
    top_plate_bottom: float = 769.0    # speaker seat plate, on an SHF40 under it
    top_plate_dia: float = 290.0       # 18 mm birch: nests with the hub disc on one 2 x 2 ft panel
    top_plate_t: float = 18.0
    rubber_t: float = 3.0
    shf_flange_t: float = 16.0         # SHF40: flange 102 x 67 x 16, boss 56 dia, 40 overall
    shf_height: float = 40.0


@dataclass
class Hub:
    """Rotating hub: two 6008-2RS bearings (40 x 68 x 15) about 420 mm apart
    on the post, printed housings, 4 x 2020 posts, two stays to the arm tip."""
    bearing_od: float = 68.0
    bearing_w: float = 15.0
    pocket_dia: float = 68.1           # printed pocket for the 68 mm outer ring; set from the fit coupon
    housing_body: float = 99.5         # sits in a 100 mm hole
    housing_flange: float = 130.0
    housing_body_h: float = 18.0
    housing_flange_t: float = 5.0
    post_xy: float = 60.0              # 2020 posts at (+/-60, +/-60)
    cable_anchor_x: float = 86.0       # arm cable clamp (rotating end of the twist section), on the arm top
    upper_plate_bottom: float = 610.0
    upper_plate_t: float = 6.0
    upper_plate_x: float = 160.0
    upper_plate_y: float = 200.0
    stay_anchor_x: float = 66.0        # eye bolts near the upper plate's +X edge (rope clears the plate)
    stay_anchor_y: float = 88.0        # eye bolts on the upper plate
    stay_tip_y: float = 115.0          # outrigger ends under the arm tip
    outrigger_len: float = 250.0
    stay_dia: float = 4.0              # 4 mm stainless wire rope or M4 rod


@dataclass
class Phi:
    lazy_susan_t: float = 8.0          # gap drive plate to hub disc (bearing spacer height)
    home_r: float = 147.5              # PHI home switch radius
    disc_rim_dia: float = 400.35       # sized for a whole number of rim teeth
    disc_t: float = 18.0               # birch plywood
    disc_hole: float = 100.0           # lower bearing housing
    rim_teeth: int = 634               # GT2 belt glued teeth-out on the rim
    pulley_teeth: int = 20
    loop_belt_len: float = 1300.0      # closed GT2 10 mm loop, 650 T
    belt_w: float = 10.0
    belt_t: float = 1.38
    motor_angle_deg: float = 45.0      # between the cross arms
    travel_deg: float = 185.0
    microsteps_per_rev: float = 4000.0 # CL57T default with 1000 line encoder


@dataclass
class Arm:
    r_inner: float = 70.0              # inner end of the arm (clears the hub housing)
    root_plate_t: float = 9.525        # aluminium root plate on the disc: carries the arm and the 4 hub posts
    root_x0: float = -80.0             # root plate extent (machine frame at PHI 0), inside the disc rim
    root_x1: float = 180.0
    root_w: float = 152.4              # 6061 bar 3/8 x 6 in
    root_hole: float = 132.0           # clears the lower bearing housing flange (130)
    length: float = 1080.0             # 40 x 80 T-slot (8 mm slot, 40 series), lying flat (80 wide, 40 tall)
    width: float = 80.0
    height: float = 40.0

    @property
    def r_outer(self):
        return self.r_inner + self.length


@dataclass
class RAxis:
    plate_len: float = 240.0           # radial
    plate_w: float = 200.0             # tangential
    plate_t: float = 6.0
    plate_gap: float = 28.0            # arm top to plate underside = HGR15 rail + HGH15CA block height
    rail_y: float = 20.0               # HGR15 rail over the arm's +Y top slot
    rail_x0: float = 350.0             # rail start (radius) and length
    rail_len: float = 760.0
    block_pitch: float = 90.0          # two HGH15CA blocks, centre to centre
    belt_y: float = -30.0              # fixed GT2 belt line (over the -Y slot side)
    motor_y: float = -18.0             # R motor/pinion, tangential offset on the plate
    mast_offset: float = -55.0         # mast centre relative to plate centre (radial)
    motor_offset: float = 55.0         # R motor centre relative to plate centre
    wheel_pitch: float = 80.0          # along the arm
    belt_w: float = 6.0
    belt_end_clamp: float = 20.0
    r_min: float = 440.0               # mast centre radius limits
    r_max: float = 955.0
    pulley_teeth: int = 20
    microsteps: int = 16


@dataclass
class ZAxis:
    mast_len: float = 1690.0           # 40 x 40 T-slot (8 mm slot), HGR15 rail on its outer (+R) face
    mast_d: float = 40.0               # radial depth of the mast (tangential width is always 40)
    rail_h: float = 28.0               # rail + block height on the mast's outer face
    rail_bottom: float = 630.0         # Z rail start height (above the Z motor mount)
    block_pitch: float = 66.0          # two blocks on the back plate
    tie_y: float = 30.0                # 4 M5 tie rods join the front and back plates beside the mast
    tie_z: float = 50.0
    plate_w: float = 80.0              # tangential
    plate_h: float = 130.0
    plate_t: float = 6.0
    plate_gap: float = 3.0             # mast face to plate
    wheel_pitch: float = 60.0          # vertical
    screw_len: float = 1310.0          # TR8x2 lead screw (buy 1500, cut)
    screw_bottom: float = 640.0
    screw_offset: float = 75.0         # screw axis behind mast centre (radial), outside the rail and back plate
    boom_min: float = 710.0            # boom/mic height limits
    boom_max: float = 1870.0
    brace_top: float = 250.0           # (no braces: FEM shows they add only 2-6 %; kept for the FEM node height)
    screw_lead: float = 2.0           # TR8x2 single start: self-locking (TR8x8 is not)
    microsteps: int = 16


@dataclass
class Boom:
    socket_len: float = 30.0           # printed clamp on the Z front plate
    tube_od: float = 12.0
    tube_id: float = 10.0
    tube_len: float = 210.0            # exposed length (set so the reach stays 516 with the mic below)
    holder_overlap: float = 25.0       # boom inside the holder (epoxied)
    holder_cavity: float = 70.0        # straight XLR female plug with its boot
    holder_cavity_dia: float = 24.0
    holder_grip: float = 25.0          # mic body clamp
    holder_dia: float = 32.0
    holder_len: float = 122.0          # overlap + 2 + cavity + grip
    # Dayton EMM-6 class mic (21 dia x 190, 7 mm tip): 25 in the grip, about 15 in the plug.
    # For an iSEMcon EMX-7150 (19 dia x 152) set 112 / 19 and tube_len 248. Measure your mic.
    mic_len_exposed: float = 150.0
    mic_body_dia: float = 21.0
    mic_tip_dia: float = 7.0
    # sway sensor: MPU-6050 breakout (GY-521, about 21 x 16, two M3 holes 15.24 apart) on the holder's +Y side
    accel_l: float = 21.0
    accel_w: float = 16.0
    accel_hole_pitch: float = 15.24
    accel_hole_off: float = 5.5        # hole line above the board centre


@dataclass
class Design:
    room: Room = field(default_factory=Room)
    speaker: Speaker = field(default_factory=Speaker)
    base: Base = field(default_factory=Base)
    column: Column = field(default_factory=Column)
    hub: Hub = field(default_factory=Hub)
    phi: Phi = field(default_factory=Phi)
    arm: Arm = field(default_factory=Arm)
    r: RAxis = field(default_factory=RAxis)
    z: ZAxis = field(default_factory=ZAxis)
    boom: Boom = field(default_factory=Boom)

    # ---- derived heights -------------------------------------------------
    def stay_points(self, sy):
        """Stay rope ends (eye centres): upper plate eye bolt, outrigger eye bolt."""
        h, a = self.hub, self.arm
        p0 = (h.stay_anchor_x, sy * h.stay_anchor_y, h.upper_plate_bottom + h.upper_plate_t + 22.0)
        p1 = (a.r_outer - 20.0, sy * h.stay_tip_y, self.arm_bottom + 22.0)
        return p0, p1

    @property
    def cable_slot_z(self):
        """Centre height of the cable slot in the post (inside the hub cage)."""
        h = self.hub
        return h.upper_plate_bottom + h.upper_plate_t - h.housing_body_h - self.column.cable_slot_below_upper

    @property
    def cable_anchor(self):
        """Arm cable clamp, cable centre (arm frame)."""
        return (self.hub.cable_anchor_x, 0.0, self.arm_top + 20.0)

    @property
    def column_bottom(self):
        return self.base.plate_top

    @property
    def column_top(self):
        """Top of the 40 mm post (inside the seat flange boss)."""
        return self.column.top_plate_bottom - 4.0

    @property
    def post_len(self):
        return self.column_top - self.column_bottom

    @property
    def collar_top(self):
        return self.column.collar_bottom + self.column.collar_t

    @property
    def disc_bottom(self):
        return self.collar_top + self.phi.lazy_susan_t

    @property
    def disc_top(self):
        return self.disc_bottom + self.phi.disc_t

    @property
    def arm_bottom(self):
        return self.disc_top + self.arm.root_plate_t

    @property
    def arm_top(self):
        return self.arm_bottom + self.arm.height

    @property
    def rplate_bottom(self):
        return self.arm_top + self.r.plate_gap

    @property
    def rplate_top(self):
        return self.rplate_bottom + self.r.plate_t

    @property
    def mast_bottom(self):
        return self.rplate_top

    @property
    def mast_top(self):
        return self.mast_bottom + self.z.mast_len

    @property
    def neck_top(self):
        return self.column.top_plate_bottom

    @property
    def speaker_seat(self):
        c = self.column
        return self.neck_top + c.top_plate_t + c.rubber_t

    # ---- derived reach ----------------------------------------------------
    @property
    def boom_reach(self):
        """Mast centre to mic tip, along the boom (radial, inward)."""
        b, z = self.boom, self.z
        front_face = z.mast_d / 2 + z.plate_gap + z.plate_t
        return (front_face + b.socket_len + b.tube_len
                + b.holder_len - b.holder_overlap + b.mic_len_exposed)

    def mic_radius(self, mast_r):
        return mast_r - self.boom_reach

    def mast_r_for_mic(self, mic_r):
        return mic_r + self.boom_reach

    # ---- PHI drive --------------------------------------------------------
    @property
    def phi_ratio(self):
        return self.phi.rim_teeth / self.phi.pulley_teeth

    @property
    def rim_pitch_dia(self):
        return self.phi.rim_teeth * 2.0 / math.pi

    @property
    def pulley_pitch_dia(self):
        return self.phi.pulley_teeth * 2.0 / math.pi

    @property
    def phi_motor_centre_dist(self):
        """Solve belt length for centre distance (open belt formula)."""
        D, d, L = self.rim_pitch_dia, self.pulley_pitch_dia, self.phi.loop_belt_len
        lo, hi = (D + d) / 2, 2000.0
        for _ in range(80):
            C = (lo + hi) / 2
            Lc = 2 * C + math.pi * (D + d) / 2 + (D - d) ** 2 / (4 * C)
            lo, hi = (C, hi) if Lc < L else (lo, C)
        return C


DEFAULT = Design()
