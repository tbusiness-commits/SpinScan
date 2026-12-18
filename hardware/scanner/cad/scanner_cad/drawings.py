"""Drawing sheets: shaded orthographic views with dimensions, from the model."""
import math
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

from .params import Design
from .assembly import build, Pose
from . import render as R

W, H = 17.0, 11.0   # inches, ANSI B landscape


def _sheet(title, number, d: Design):
    fig = R.figure(W, H)
    fig.text(0.012, 0.975, "SpinScan Scanner", color=R.NOTE, fontsize=13, weight="bold", va="top")
    fig.text(0.012, 0.948, title, color=R.INK, fontsize=11, va="top")
    fig.text(0.988, 0.975, f"Sheet {number}", color=R.INK, fontsize=10, ha="right", va="top")
    fig.text(0.988, 0.952, "Dimensions in mm. Generated from the parametric model (hardware/scanner/cad).",
             color="#8a939b", fontsize=8, ha="right", va="top")
    return fig


def _ax(fig, rect, title=None):
    ax = fig.add_axes(rect)
    R.style(ax, title)
    return ax


def sheet_general(d: Design, out):
    m = build(d, Pose(0, 700, d.speaker.centre_z))
    mesh = R.tessellate(m, tol=1.0)
    fig = _sheet("General arrangement (mic on the front baffle, mid-height)", 1, d)
    # side view: looking along +Y, X to the right
    ax = _ax(fig, [0.01, 0.05, 0.47, 0.86], "Side view")
    v = "side"
    R.draw(ax, mesh, v, (420, 0, 860), 920, (1500, 1500))
    sp, a = d.speaker, d.arm
    xr = 1150
    for z0, z1, lab in [(0, d.arm_bottom, None), (0, d.speaker_seat, None), (0, sp.centre_z, None),
                        (0, sp.top_z, None), (0, d.mast_top + 12, None)]:
        pass
    R.dim(ax, v, (xr, 0, 0), (xr, 0, d.arm_bottom), 0, f"{d.arm_bottom:.0f}")
    R.dim(ax, v, (xr + 80, 0, 0), (xr + 80, 0, sp.centre_z), 0, f"{sp.centre_z:.0f} cabinet centre")
    R.dim(ax, v, (xr + 160, 0, 0), (xr + 160, 0, d.mast_top + 12), 0, f"{d.mast_top + 12:.0f} overall")
    R.dim(ax, v, (-560, 0, sp.bottom_z), (-560, 0, sp.top_z), 30, f"{sp.height:.0f} box")
    R.dim(ax, v, (-560, 0, 0), (-560, 0, d.speaker_seat), 30, f"{d.speaker_seat:.0f} seat")
    R.dim(ax, v, (0, 0, 120), (a.r_outer, 0, 120), -40, f"{a.r_outer:.0f} arm tip radius")
    R.dim(ax, v, (0, 0, 1650), (700, 0, 1650), 20, "700 mast radius (R)")
    R.dim(ax, v, (700 - d.boom_reach, 0, sp.centre_z + 40), (700, 0, sp.centre_z + 40), 30, f"{d.boom_reach:.0f} boom reach")
    R.label(ax, v, (700 - d.boom_reach, 0, sp.centre_z), "mic tip", 30, -120)
    R.label(ax, v, (0, 0, d.disc_bottom + 9), "PHI hub: 2 x 6008 on a 40 mm post,\n400 ply disc, 634 T rim", -330, -160)
    R.label(ax, v, (700, 0, d.z.boom_min + 300), f"Z: {d.z.mast_d:.0f}40 mast, TR8x2 screw,\n{d.z.boom_max - d.z.boom_min:.0f} travel", 120, 120)
    R.label(ax, v, (900, 0, d.arm_top), "R: 40x80 T-slot arm, HGR15 rail,\nfixed GT2 belt, motor on the carriage", -260, 260)
    # top view
    ax2 = _ax(fig, [0.50, 0.30, 0.49, 0.62], "Plan view")
    v2 = "top"
    m2 = build(d, Pose(30, 700, d.speaker.centre_z))
    mesh2 = R.tessellate(m2, tol=1.5)
    R.draw(ax2, mesh2, v2, (0, 0, 0), 1200, (1500, 1500))
    R.dim(ax2, v2, (-a.r_outer, -1170, 0), (a.r_outer, -1170, 0), 0,
          f"{2 * a.r_outer:.0f} arm sweep")
    R.dim(ax2, v2, (-d.base.cross_len / 2, 640, 0), (d.base.cross_len / 2, 640, 0), 0, f"{d.base.cross_len:.0f} base cross")
    R.label(ax2, v2, (d.phi_motor_centre_dist * math.cos(math.radians(45)), d.phi_motor_centre_dist * math.sin(math.radians(45)), 200),
            f"PHI motor under the drive\nplate lobe, {d.phi_motor_centre_dist:.0f} from axis", 250, 120)
    R.label(ax2, v2, (-300, 0, 155), "electronics box on the\n-X cross arm", -600, -350)
    # notes
    axn = _ax(fig, [0.50, 0.04, 0.49, 0.24])
    notes = [
        f"Largest speaker: {sp.width:.0f} W x {sp.depth:.0f} D x {sp.height:.0f} H, {sp.mass_kg:.0f} kg, cabinet centre on the axis at room mid-height ({sp.centre_z:.0f}).",
        f"Mic reach: radius {d.mic_radius(d.r.r_min):.0f} to {d.mic_radius(d.r.r_max):.0f}, height {d.z.boom_min:.0f} to {d.z.boom_max:.0f}. PHI plus or minus {d.phi.travel_deg:.0f} degrees.",
        f"PHI {d.phi_ratio:.1f}:1 closed GT2 loop, {d.phi.microsteps_per_rev * d.phi_ratio / 360:.0f} steps/degree. R 80 steps/mm. Z 1600 steps/mm (TR8x2, self-locking).",
        "Arm support: two 6008 bearings about 410 mm apart on a 40 mm steel post carry the rotating hub; two stays with turnbuckles hold the arm tip. Nothing touches the floor and nothing is levelled.",
        "Colours: blue and orange are printed PETG; tan is plywood; grey is aluminium; dark grey is steel.",
    ]
    for i, t in enumerate(notes):
        axn.text(0.0, 0.92 - i * 0.2, "- " + t, color=R.INK, fontsize=8.5, transform=axn.transAxes, va="top")
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def sheet_stand(d: Design, out):
    m = build(d, Pose(0, 700, d.speaker.centre_z))
    stand = [x for x in R.tessellate(m, tol=0.6, groups=("fixed", "moving"))
             if x[0].name.startswith(("hub", "phi", "base", "post", "drive", "seat", "top_", "leveling", "stay",
                                      "ballast", "electronics", "psu", "driver", "estop", "arm_4080", "arm_root", "r_rail"))]
    fig = _sheet("Stand, bearing hub and PHI drive", 2, d)
    ax = _ax(fig, [0.01, 0.05, 0.50, 0.86], "Side view (looking +Y)")
    R.draw(ax, stand, "side", (0, 0, 470), 520, (1200, 1450))
    v = "side"
    zz = [(d.base.cross_bottom, "cross underside"), (d.base.cross_top, "cross top"), (d.base.plate_top, "base plate top"),
          (d.column.collar_bottom, "drive plate"), (d.collar_top, "bearing spacer"), (d.disc_bottom, "hub disc, lower bearing"),
          (d.disc_top, "hub disc top"), (d.arm_bottom, "arm underside"), (d.hub.upper_plate_bottom, "upper hub plate"),
          (d.column_top, "post top"), (d.neck_top, "top plate"), (d.speaker_seat, "cabinet bottom")]
    last = -1e9
    for i, (z, lab) in enumerate(zz):
        ty = max(z, last + 16)          # spread labels that would overlap
        last = ty
        x0 = R.project(v, (-300, 0, z))[0]
        ax.plot([x0 - 40, R.project(v, (-210, 0, z))[0]], [z, z], color=R.DIM, lw=0.4)
        ax.plot([x0 - 60, x0 - 40], [ty, z], color=R.DIM, lw=0.4)
        ax.text(x0 - 65, ty, f"{z:.0f}  {lab}", color=R.DIM, fontsize=7, ha="right", va="center",
                bbox=dict(fc=R.BG, ec="none", pad=0.4))
    R.dim(ax, v, (-20, 0, d.column_bottom), (-20, 0, d.column_top), 0, f"{d.post_len:.0f} post, 40 mm shaft")
    R.dim(ax, v, (80, 0, d.disc_bottom), (80, 0, d.hub.upper_plate_bottom + d.hub.upper_plate_t), -120,
          f"{d.hub.upper_plate_bottom + d.hub.upper_plate_t - d.disc_bottom:.0f} hub")
    R.dim(ax, v, (-d.phi.disc_rim_dia / 2, 0, d.disc_top + 30), (d.phi.disc_rim_dia / 2, 0, d.disc_top + 30), 0, "400.35 hub disc")
    R.dim(ax, v, (-d.column.top_plate_dia / 2, 0, d.speaker_seat + 20), (d.column.top_plate_dia / 2, 0, d.speaker_seat + 20), 0, f"{d.column.top_plate_dia:.0f} seat")
    ax2 = _ax(fig, [0.52, 0.42, 0.47, 0.50], "PHI drive, plan")
    mesh2 = [x for x in stand if not x[0].name.startswith(("arm_4080", "arm_root", "r_rail", "top_", "seat", "electronics", "psu", "driver", "estop", "hub_post", "hub_upper", "hub_bearing_housing_upper", "hub_bearing_6008_upper", "stay"))]
    R.draw(ax2, mesh2, "top", (120, 120, 0), 330, (1300, 1000))
    c = d.phi_motor_centre_dist
    ang = math.radians(d.phi.motor_angle_deg)
    R.dim(ax2, "top", (0, 0, 300), (c * math.cos(ang), c * math.sin(ang), 300), 40, f"{c:.1f} belt centre distance")
    R.label(ax2, "top", (0, d.phi.disc_rim_dia / 2, 200), "GT2 10 mm belt glued teeth-out\non the rim (634 T), closed\n1300 mm loop to the 20 T pulley", -260, 60)
    axn = _ax(fig, [0.52, 0.05, 0.47, 0.33])
    notes = [
        f"Base: one 1200 and two 560 lengths of 4080 lying flat, tied by the {d.base.plate_size:.0f} square 6 mm steel plate (8 x M8 T-nuts).",
        f"Post: 40 mm hollow hardened shaft ({d.column.post_bore:.0f} bore), {d.post_len:.0f} long, in three SHF40 clamp flanges. Every cable runs up its bore: the speaker cable out of the seat, the arm bundle out of a window inside the hub.",
        "Drive plate: on its SHF40 and 4 standoffs to the base plate, so belt pull can't twist it.",
        "Hub: lower 6008 in a printed housing in the hub disc, resting on a spacer on the drive plate (carries the weight); upper 6008 in the upper hub plate (radial only, floats). 4 x 2020 posts join them.",
        "Stays: eye bolts on the upper hub plate, M6 turnbuckles at a 2020 outrigger under the arm tip. Square the arm to the post once at build.",
        "PHI: NEMA 23 hangs under the drive plate lobe on 4 radial slots; an M5 screw pulls it out to tension the belt. A printed guard covers the pulley.",
        "Rim belt: cut to 634 teeth and glue teeth-out with the ends butted tooth to tooth (printed clamp).",
        "Arm: 40x80 T-slot lying flat, on a 3/8 in aluminium root plate over the hub disc, 6 x M6 from below into T-nuts. Hub posts stand on the root plate.",
        "Electronics: one enclosure with the board and CL57T on the -X cross arm, fed by one 24 V desktop supply through a DC jack (no mains wiring).",
    ]
    for i, t in enumerate(notes):
        axn.text(0.0, 0.96 - i * 0.12, "- " + t, color=R.INK, fontsize=8.2, transform=axn.transAxes, va="top", wrap=True)
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def sheet_carriages(d: Design, out):
    pz = 1000
    m = build(d, Pose(0, 700, pz))
    mov = [x for x in R.tessellate(m, tol=0.4, groups=("moving",))
           if not x[0].name.startswith(("hub", "phi"))]
    fig = _sheet("Arm, R carriage, mast, Z carriage and boom", 3, d)
    ax = _ax(fig, [0.0, 0.04, 0.36, 0.85], "Side view, R = 700, mic at 1000")
    v = "side"
    R.draw(ax, mov, v, (560, 0, 760), 760, (900, 1500))
    R.dim(ax, v, (700, 0, d.mast_bottom), (700, 0, d.mast_top), -150, f"{d.z.mast_len:.0f} mast {d.z.mast_d:.0f}40")
    R.dim(ax, v, (700 + d.z.screw_offset, 0, d.z.screw_bottom), (700 + d.z.screw_offset, 0, d.z.screw_bottom + d.z.screw_len), 60,
          f"{d.z.screw_len:.0f} TR8x2")
    R.dim(ax, v, (700 - d.boom_reach, 0, pz + 60), (700, 0, pz + 60), 0, f"{d.boom_reach:.0f} reach")
    R.dim(ax, v, (700, 0, d.mast_bottom), (700, 0, d.mast_bottom + d.z.brace_top), 90, f"{d.z.brace_top:.0f}")
    ax2 = _ax(fig, [0.36, 0.50, 0.32, 0.43], "R carriage, iso")
    R.draw(ax2, mov, ((-0.8, -1, -0.7), (0, 0, 1)), (760, 0, 260), 170, (1100, 900))
    ax3 = _ax(fig, [0.68, 0.50, 0.32, 0.43], "Z carriage and boom root, iso")
    R.draw(ax3, mov, ((-0.7, -1, -0.5), (0, 0, 1)), (690, 0, pz), 120, (1100, 900))
    ax4 = _ax(fig, [0.36, 0.05, 0.32, 0.43], "Arm tip: outrigger and stay turnbuckles")
    R.draw(ax4, mov, ((-0.6, 1, -0.45), (0, 0, 1)), (d.arm.r_outer - 40, 0, 230), 140, (1100, 900))
    axn = _ax(fig, [0.69, 0.04, 0.30, 0.44])
    notes = [
        "R carriage: 6 mm aluminium plate on 2 HGH15CA blocks riding an HGR15 rail bolted to the arm top (M4 into T-nuts, "
        "60 pitch). The NEMA 17 rides on the plate; its pinion and two idlers wrap a GT2 6 mm belt clamped at both arm ends (omega drive).",
        "Mast: 40x40 T-slot on 4 cast corner brackets (no braces needed: the frame model shows the arm and boom set the sway). HGR15 rail on its outer face.",
        "Laser: serial distance module in a printed cradle under the boom socket (2 x M3 into the Z front plate), beam along the boom, 32 mm below it. Locates the speaker before each scan.",
        "Z carriage: back plate on 2 HGH15CA blocks, front plate tied to it by 4 M5 rods through 71 mm spacers around the mast. Back plate carries the anti-backlash nut; "
        "screw driven from below by a NEMA 17 on a printed mount, 608 at the top.",
        "Boom: 12 mm carbon tube in a printed socket square to the front plate; printed holder takes the mic coaxially "
        "with its XLR plug inside.",
        "Cables: out of the post inside the hub to a clamp on the arm, R in a U-channel tray on the trailing side of the arm, Z in a mini drag chain on the mast's -Y face. "
        "Sway sensor on the mic holder, its board above the boom socket. Webcam on a shelf at the top of the Z front plate, looking along the boom.",
    ]
    for i, t in enumerate(notes):
        axn.text(0.0, 0.98 - i * 0.165, "- " + t, color=R.INK, fontsize=7.8, transform=axn.transAxes, va="top", wrap=True)
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def sheet_coverage(d: Design, out):
    """Scan shell, near-field targets and mic reach, in the side plane."""
    sp = d.speaker
    fig = _sheet("Scan coverage, near-field targets and room", 4, d)
    ax = _ax(fig, [0.04, 0.07, 0.55, 0.84], "Reach in a vertical plane through the axis (PHI covers the full circle)")
    ax.set_xlim(-450, 1500); ax.set_ylim(-50, d.room.ceiling + 50)
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-450, d.room.ceiling), 1950, 30, color="#3a4048"))
    ax.text(1450, d.room.ceiling + 40, f"ceiling {d.room.ceiling:.0f} (7.5 ft)", color=R.INK, fontsize=8, ha="right")
    ax.add_patch(Rectangle((-450, -30), 1950, 30, color="#3a4048"))
    # mic reach envelope
    rmin, rmax = d.mic_radius(d.r.r_min), d.mic_radius(d.r.r_max)
    ax.add_patch(Rectangle((rmin, d.z.boom_min), rmax - rmin, d.z.boom_max - d.z.boom_min,
                           fc=(0.016, 0.6, 0.9, 0.12), ec=R.NOTE, lw=1))
    ax.add_patch(Rectangle((-rmax, d.z.boom_min), rmax - rmin, d.z.boom_max - d.z.boom_min,
                           fc=(0.016, 0.6, 0.9, 0.06), ec=R.NOTE, lw=0.6, ls=":"))
    ax.text(rmax - 10, d.z.boom_max + 15, "mic reach (dotted: same reach at PHI + 180)", color=R.NOTE, fontsize=8, ha="right")
    # cabinet half-sections: front (depth/2) and corner
    for half, lab, ls in ((sp.depth / 2, "front/back face", "-"), (sp.corner_radius, "corner", ":")):
        ax.add_patch(Rectangle((-half, sp.bottom_z), 2 * half, sp.height, fc="none", ec="#a07050", ls=ls, lw=1))
    # shells
    for off, col in ((30, "#E67A00"), (80, "#E67A00")):
        rr = sp.corner_radius + off
        ax.add_patch(Rectangle((-rr, sp.bottom_z - off), 2 * rr, sp.height + 2 * off, fc="none", ec=col, lw=0.8, ls="--"))
    ax.text(sp.corner_radius + 85, sp.top_z + 85, "scan shell: cabinet + 30 and + 80", color=R.DIM, fontsize=8)
    # stand outline
    ax.add_patch(Rectangle((-20, d.column_bottom), 40, d.post_len, fc="#55595f"))
    ax.add_patch(Rectangle((-51, d.neck_top - 40), 102, 40, fc="#55595f"))
    ax.add_patch(Rectangle((-100, d.neck_top), 200, 11, fc="#55595f"))
    ax.add_patch(Rectangle((-63 - 30, sp.bottom_z - 80), 2 * (63 + 30), 80, fc=(0.8, 0.1, 0.1, 0.15), ec="#c03030", lw=0.8))
    ax.text(0, sp.bottom_z - 100, "no-go: seat flange + 30", color="#e06060", fontsize=7, ha="center", va="top")
    # near-field points
    for (x, z, lab) in [(sp.depth / 2 + 8, sp.bottom_z + sp.woofer_z_from_bottom, "woofer (front, 8 mm)"),
                        (-(sp.depth / 2 + 8), sp.bottom_z + sp.rear_port_z_from_bottom, "rear port (PHI 180)")]:
        ax.add_patch(Circle((x, z), 12, color=R.DIM))
        ax.text(x + (25 if x > 0 else -25), z, lab, color=R.DIM, fontsize=8, ha="left" if x > 0 else "right", va="center")
    ax.axvline(0, color="#666", lw=0.5, ls="-.")
    ax.text(5, 30, "axis", color="#888", fontsize=7)
    ax.tick_params(colors="#8a939b", labelsize=7)
    for s in ax.spines.values():
        s.set_color("#444")
    ax.axis("on")
    ax.grid(color="#2a2f35", lw=0.5)
    ax.set_xlabel("radius from the axis (mm)", color="#8a939b", fontsize=8)
    ax.set_ylabel("height (mm)", color="#8a939b", fontsize=8)
    # room plan
    ax2 = _ax(fig, [0.63, 0.30, 0.35, 0.62], "Room plan, 10 x 15 ft")
    rm = d.room
    ax2.set_xlim(-100, rm.width + 100); ax2.set_ylim(-100, rm.length + 100); ax2.set_aspect("equal")
    ax2.add_patch(Rectangle((0, 0), rm.width, rm.length, fc="none", ec=R.INK, lw=1.2))
    cx, cy = rm.width / 2, rm.axis_from_end_wall
    ro = d.arm.r_outer + 10
    ax2.add_patch(Circle((cx, cy), ro, fc=(0.86, 0.72, 0.5, 0.25), ec="#d8b880"))
    ax2.add_patch(Circle((cx, cy), ro + 500, fc="none", ec="#666", ls=":"))
    ax2.add_patch(Rectangle((cx - sp.width / 2, cy - sp.depth / 2), sp.width, sp.depth, fc="#6b4a32"))
    my = cy + sp.depth / 2 + 1000
    ax2.plot([cx, cx], [cy + sp.depth / 2, my], color=R.NOTE, lw=0.8, ls="--")
    ax2.add_patch(Circle((cx, my), 25, color=R.NOTE))
    ax2.text(cx + 40, my, "stand check mic, 1 m from the baffle", color=R.NOTE, fontsize=8, va="center")
    ax2.text(cx + 120, cy - ro - 140, f"arm sweep {2 * ro:.0f}; dotted = keep clear 0.5 m", color=R.INK, fontsize=7.5, ha="left", va="top")
    for (x0, y0, x1, y1, t) in [(0, cy, cx - ro, cy, f"{cx - ro:.0f}"), (cx, 0, cx, cy - ro, f"{cy - ro:.0f}")]:
        ax2.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="<->", color=R.DIM, lw=0.6))
        ax2.text((x0 + x1) / 2, (y0 + y1) / 2 + 30, t, color=R.DIM, fontsize=7.5, ha="center")
    ax2.text(rm.width / 2, rm.length + 40, "front of speaker faces the long open side", color="#8a939b", fontsize=7.5, ha="center")
    axn = _ax(fig, [0.63, 0.04, 0.35, 0.22])
    notes = [
        f"Top of rig {d.mast_top + 12:.0f}, {d.room.ceiling - d.mast_top - 12:.0f} below the ceiling.",
        f"Only {cx - ro:.0f} between the arm tip and each side wall: load and work from the open end (see design review).",
        "Bottom cap stops at the seat flange no-go circle; HALS fills the gap from the outer layers.",
        "Near-field pass: radial mic reaches front, rear and side drivers and ports. Down- or up-firing ports need the 90 degree mic holder (open item).",
    ]
    for i, t in enumerate(notes):
        axn.text(0.0, 0.95 - i * 0.24, "- " + t, color=R.INK, fontsize=8, transform=axn.transAxes, va="top", wrap=True)
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def hero(d: Design, out, pose=None, view=((-1, -0.9, -0.55), (0, 0, 1)), centre=(0, 0, 820), half=980, px=(1800, 1300)):
    m = build(d, pose or Pose(25, 700, d.speaker.centre_z))
    mesh = R.tessellate(m, tol=0.8)
    fig = R.figure(px[0] / 150, px[1] / 150)
    ax = fig.add_axes([0, 0, 1, 1]); R.style(ax)
    R.draw(ax, mesh, view, centre, half, px)
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def detail_phi_drive(d: Design, out):
    """Close-up of the PHI motor on the drive plate lobe (arm turned away)."""
    import math as _m
    c = d.phi_motor_centre_dist / _m.sqrt(2)
    m = build(d, Pose(225, 700, d.speaker.centre_z), with_reference=False)
    mesh = R.tessellate(m, tol=0.3, skip=("ballast",))
    fig = R.figure(12, 8)
    ax = fig.add_axes([0, 0, 1, 1]); R.style(ax)
    view = ((-0.9, -0.35, -0.55), (0, 0, 1))
    R.draw(ax, mesh, view, (c - 10, c - 10, 150), 150, (1800, 1200))
    p23 = 47.14 / 2
    a = _m.radians(d.phi.motor_angle_deg)
    def at(r, z):
        return (r * _m.cos(a), r * _m.sin(a), z)
    Cd = d.phi_motor_centre_dist
    R.label(ax, view, at(Cd + 60, d.column.collar_bottom + 3), "drive plate lobe (6 mm Al,\none piece with the collar)", 70, -60, fs=10)
    R.label(ax, view, at(Cd, 120), "NEMA 23 on 4 radial slots\n(+/-6 mm)", -150, -40, fs=10)
    R.label(ax, view, at(Cd + p23, d.collar_top + 8), "tension bar under the outer\nmotor screws (M5 nut inside)", -170, 40, fs=10)
    R.label(ax, view, at(Cd + p23 + 22, d.collar_top + 14), "fixed block, M5 x 40\ntension screw", 60, 70, fs=10)
    R.label(ax, view, at(Cd, d.collar_top + 15), "20 T pulley in the\n10 mm loop belt", -110, 95, fs=10)
    fig.savefig(out, dpi=150, facecolor=R.BG)
    plt.close(fig)


def all_sheets(d: Design, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for i, f in enumerate((sheet_general, sheet_stand, sheet_carriages, sheet_coverage), 1):
        p = os.path.join(out_dir, f"sheet{i}_{f.__name__.replace('sheet_', '')}.png")
        f(d, p)
        files.append(p)
    p = os.path.join(out_dir, "hero_iso.png"); hero(d, p); files.append(p)
    p = os.path.join(out_dir, "detail_phi_drive.png"); detail_phi_drive(d, p); files.append(p)
    return files
