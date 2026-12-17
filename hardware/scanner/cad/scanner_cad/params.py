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
    width: float = 350.0
    depth: float = 450.0
    height: float = 600.0
    mass_kg: float = 40.0
    centre_z: float = 1140.0   # cabinet centre at room mid-height
    # near-field bass pass targets on the reference box (baffle coords:
    # y across the baffle, z from cabinet bottom)
    woofer_z_from_bottom: float = 150.0
    woofer_dia: float = 180.0
    rear_port_z_from_bottom: float = 120.0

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
    length: float = 500.0              # two 4080 face to face = 80 x 80 post
    collar_bottom: float = 173.0       # underside of the 6 mm collar plate (sets PHI belt height)
    collar_t: float = 6.0
    collar_dia: float = 320.0
    adapter_t: float = 8.0             # plate between column top and neck
    adapter_size: float = 120.0
    neck_len: float = 250.0            # 4040; 250 for 0.6 m boxes, 400 for 0.3 m
    top_plate_dia: float = 200.0
    top_plate_t: float = 8.0
    rubber_t: float = 3.0


@dataclass
class Phi:
    lazy_susan_od: float = 305.0       # 12 in steel ball-bearing ring
    lazy_susan_id: float = 160.0
    lazy_susan_t: float = 8.0
    disc_rim_dia: float = 400.35       # sized for a whole number of rim teeth
    disc_t: float = 18.0               # birch plywood
    disc_hole: float = 150.0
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
    r_inner: float = 70.0              # inner end of the 2080 (clears column)
    root_plate_t: float = 8.0          # aluminium plate under the arm root (clears the PHI pulley)
    root_plate_len: float = 125.0       # stays inside the disc rim, over the PHI belt
    length: float = 1000.0             # 2080 V-slot, flat (80 wide, 20 tall)
    width: float = 80.0
    height: float = 20.0
    tip_wheel_r: float = 1040.0        # skate wheel radius on the track ring
    ring_width: float = 120.0
    ring_t: float = 18.0
    ring_segments: int = 8
    skate_wheel_dia: float = 54.0
    skate_wheel_w: float = 32.0

    @property
    def r_outer(self):
        return self.r_inner + self.length


@dataclass
class RAxis:
    plate_len: float = 220.0           # radial
    plate_w: float = 180.0             # tangential
    plate_t: float = 6.0
    plate_gap: float = 24.0            # arm top to plate underside (belt runs here)
    mast_offset: float = -55.0         # mast centre relative to plate centre (radial)
    motor_offset: float = 55.0         # R motor centre relative to plate centre
    wheel_pitch: float = 80.0          # along the arm
    belt_w: float = 6.0
    belt_end_clamp: float = 20.0
    r_min: float = 400.0               # mast centre radius limits
    r_max: float = 875.0
    pulley_teeth: int = 20
    microsteps: int = 16


@dataclass
class ZAxis:
    mast_len: float = 1400.0           # 2040 V-slot, 40 tangential x 20 radial
    plate_w: float = 80.0              # tangential
    plate_h: float = 100.0
    plate_t: float = 6.0
    plate_gap: float = 3.0             # mast face to plate
    wheel_pitch: float = 60.0          # vertical
    screw_len: float = 1000.0          # TR8x8 lead screw
    screw_bottom: float = 640.0
    screw_offset: float = 39.0         # screw axis behind mast centre (radial)
    boom_min: float = 710.0            # boom/mic height limits
    boom_max: float = 1560.0
    brace_top: float = 250.0           # brace meets mast this far above plate
    screw_lead: float = 2.0           # TR8x2 single start: self-locking (TR8x8 is not)
    microsteps: int = 16


@dataclass
class Boom:
    socket_len: float = 30.0           # printed clamp on the Z front plate
    tube_od: float = 12.0
    tube_id: float = 10.0
    tube_len: float = 250.0            # exposed length
    holder_len: float = 70.0
    holder_overlap: float = 25.0
    holder_dia: float = 26.0
    # generic measurement mic (EMM-6 / ECM8000 class). Measure yours.
    mic_len_exposed: float = 130.0
    mic_body_dia: float = 20.0
    mic_tip_dia: float = 9.0


@dataclass
class Design:
    room: Room = field(default_factory=Room)
    speaker: Speaker = field(default_factory=Speaker)
    base: Base = field(default_factory=Base)
    column: Column = field(default_factory=Column)
    phi: Phi = field(default_factory=Phi)
    arm: Arm = field(default_factory=Arm)
    r: RAxis = field(default_factory=RAxis)
    z: ZAxis = field(default_factory=ZAxis)
    boom: Boom = field(default_factory=Boom)

    # ---- derived heights -------------------------------------------------
    @property
    def column_bottom(self):
        return self.base.plate_top

    @property
    def column_top(self):
        return self.column_bottom + self.column.length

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
    def neck_bottom(self):
        return self.column_top + self.column.adapter_t

    @property
    def neck_top(self):
        return self.neck_bottom + self.column.neck_len

    @property
    def speaker_seat(self):
        c = self.column
        return self.neck_top + c.top_plate_t + c.rubber_t

    # ---- derived reach ----------------------------------------------------
    @property
    def boom_reach(self):
        """Mast centre to mic tip, along the boom (radial, inward)."""
        b, z = self.boom, self.z
        front_face = 10 + z.plate_gap + z.plate_t    # mast half depth = 10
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
