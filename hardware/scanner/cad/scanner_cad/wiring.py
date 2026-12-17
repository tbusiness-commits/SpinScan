"""Electronics: block diagram (PNG) and connection table (markdown) for the
grblHAL build. Board: BIGTREETECH SKR 2 running grblHAL (STM32F4xx driver,
board map btt_skr_2.0_map.h): standard 3-axis firmware, no custom build.

Axis mapping (G-code letter -> machine axis):
  X = R    (mm, mast radius)   X driver socket, TMC2209, NEMA 17
  Y = PHI  (degrees, sent as Y "mm")  Y driver socket -> buffer -> CL57T -> NEMA 23 closed loop
  Z = Z    (mm, boom height)   Z driver socket, TMC2209, NEMA 17
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from .params import Design

BG, INK, BLUE, ORANGE, GREY, RED, GREEN = "#14171a", "#d8dde2", "#049AE5", "#E67A00", "#8a939b", "#e05555", "#5cb85c"

# (from, from pin, to, to pin, wire, note)
CONNECTIONS = [
    # mains
    ("Wall outlet", "L/N/PE", "IEC C14 inlet (fused 4 A, switched)", "", "3-core 18 AWG cord", "the cord set is bought"),
    ("IEC inlet", "PE", "Frame earth stud on the base plate", "M5 ring", "18 AWG green/yellow", "bond the whole aluminium frame: base plate, and through the post to the hub"),
    ("IEC inlet", "L", "E-stop contact 1 (NC)", "", "18 AWG", "E-stop opens mains to both supplies"),
    ("E-stop contact 1", "", "LRS-200-36 and LRS-150-24", "L", "18 AWG", "ferrules on all screw terminals"),
    ("IEC inlet", "N", "LRS-200-36 and LRS-150-24", "N", "18 AWG", ""),
    ("IEC inlet", "PE", "LRS-200-36 and LRS-150-24", "FG (earth)", "18 AWG", ""),
    # DC
    ("LRS-200-36", "+V / -V", "CL57T", "+Vdc / GND", "18 AWG pair", "36 V motor power, PHI only"),
    ("LRS-150-24", "+V / -V", "SKR 2", "POWER IN (DCIN)", "18 AWG pair", "24 V board and R/Z motor power"),
    # PC
    ("PC", "USB", "SKR 2", "USB-C", "USB 2.0, 5 m max (active cable if longer)", "grblHAL serial (USB CDC); SpinScan sends G-code"),
    ("PC", "USB", "CP2102 USB-TTL adapter", "USB", "USB extension", "adapter lives in the enclosure"),
    ("PC", "USB", "Audio interface (Behringer UMC202HD)", "USB", "USB cable", "at the PC, not on the rig"),
    ("Audio interface", "OUT 1", "Power amplifier", "IN", "balanced TRS-XLR", "drives the speaker under test"),
    ("Audio interface", "OUT 2", "Audio interface", "IN 2", "short TRS-TRS (or XLR) loopback", "REW timing reference: keeps phase coherent across scan points"),
    ("Measurement mic (iSEMcon EMX-7150)", "XLR", "Audio interface", "IN 1 (+48 V phantom)", "XLR, about 6 m", "runs through the Z chain, R tray and hub loop"),
    # motion
    ("SKR 2", "X driver socket (TMC2209)", "R motor NEMA 17", "A+ A- B+ B-", "4-core shielded 22 AWG, about 3 m", "TMC2209 in UART mode, run current about 1.0 A rms"),
    ("SKR 2", "Z driver socket (TMC2209)", "Z motor NEMA 17", "A+ A- B+ B-", "4-core shielded 22 AWG, about 4 m", "TMC2209 in UART mode, run current about 1.0 A rms"),
    ("SKR 2", "Y driver socket: STEP, DIR, EN, GND", "74AHCT125 buffer (5 V)", "A1, A2, A3, GND", "jumper leads, 10 cm", "socket left empty of a driver; buffer powered from the board's 5 V"),
    ("74AHCT125 buffer", "Y1, Y2, Y3", "CL57T", "PUL+, DIR+, ENA+", "4-core 24 AWG", "PUL-, DIR-, ENA- to board GND (common cathode, 5 V signals)"),
    ("CL57T", "A+ A- B+ B-, EA+ EA- EB+ EB- (encoder)", "PHI motor 23HS30-5004D-E1000", "kit cables", "kit cables", "set the CL57T to 4000 pulses/rev (matches Phi.microsteps_per_rev)"),
    ("CL57T", "ALM+ / ALM-", "SKR 2", "EXP2-6 (motor fault) / GND", "2-core 24 AWG", "optional: position-error alarm stops the job"),
    # homing and safety
    ("R home switch (KW12, NC)", "C / NC", "SKR 2", "X-STOP (signal, GND)", "2-core 24 AWG", "at the outer end of the arm; normally closed: a broken wire reads as triggered"),
    ("PHI hall sensor (bare A3144)", "VCC, GND, OUT", "SKR 2", "Y-STOP (5V, GND, signal)", "3-core 24 AWG", "home approaches always from the same side"),
    ("Z home switch (KW12, NC)", "C / NC", "SKR 2", "Z-STOP (signal, GND)", "2-core 24 AWG", "at the bottom of Z travel"),
    ("E-stop contact 2 (NC)", "", "SKR 2", "EXP2-4 (reset / E-stop) / GND", "2-core 24 AWG", "grblHAL raises an alarm; motors are already unpowered"),
    # laser
    ("CP2102 USB-TTL adapter", "5V, GND, TX, RX", "Laser module SEN0366", "VCC, GND, RX, TX", "4-core 24 AWG shielded, about 4 m", "9600 8N1; TX to RX crossed"),
]

GRBL_SETTINGS = [
    ("$100", "R steps per mm", "80", "20 T GT2 pulley, 1/16 microstep, 200 step motor: 3200 / 40 mm"),
    ("$101", "PHI steps per degree", "{phi_spd:.4f}", "4000 pulses/rev x {ratio:.2f} (634 / 20) / 360"),
    ("$102", "Z steps per mm", "1600", "TR8x2 lead screw, 1/16 microstep: 3200 / 2 mm"),
    ("$110 / $111 / $112", "max rate (per minute)", "6000 / 1800 / 600", "R mm/min, PHI deg/min, Z mm/min; start lower and raise"),
    ("$120 / $121 / $122", "acceleration (per s^2)", "300 / 60 / 100", "gentle, keeps arm sway small"),
    ("$130 / $131 / $132", "max travel", "{rtrav:.0f} / 185 / {ztrav:.0f}", "soft limits ($20 = 1) after homing"),
    ("$22", "homing enable", "1", "$44 = 1 (R first), $45 = 4 (then Z), $46 = 2 (then PHI)"),
    ("$23", "homing direction invert mask", "set on the machine", "R homes OUTWARD (to the outer switch), Z down, PHI to its start end; R outward first keeps the mic clear of the stand"),
    ("$5", "limit pins invert", "set on the machine", "NC switches read active when open"),
    ("$14", "control pins invert", "set on the machine", "E-stop NC contact"),
]


def table(d: Design):
    lines = ["| From | Pin | To | Pin | Wire | Note |", "|---|---|---|---|---|---|"]
    for f, fp, t, tp, w, n in CONNECTIONS:
        lines.append(f"| {f} | {fp} | {t} | {tp} | {w} | {n} |")
    ratio = d.phi.rim_teeth / d.phi.pulley_teeth
    ctx = dict(phi_spd=d.phi.microsteps_per_rev * ratio / 360.0, ratio=ratio,
               rtrav=d.r.r_max - d.r.r_min, ztrav=d.z.boom_max - d.z.boom_min)
    s = ["| Setting | Meaning | Value | Why |", "|---|---|---|---|"]
    for k, m, v, w in GRBL_SETTINGS:
        s.append(f"| {k} | {m} | {v.format(**ctx)} | {w.format(**ctx)} |")
    return "\n".join(lines), "\n".join(s)


def _box(ax, x, y, w, h, text, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.12",
                                fc="#1d2226", ec=col, lw=1.6))
    ax.text(x + w / 2, y + h / 2, text, color=INK, ha="center", va="center", fontsize=8.5)
    return (x, y, w, h)


def _wire(ax, p0, p1, col, text="", via=None, ls="-"):
    pts = [p0] + (via or []) + [p1]
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=1.6, ls=ls, solid_capstyle="round")
    if text:
        i = len(pts) // 2
        (xa, ya), (xb, yb) = pts[i - 1], pts[i]
        ax.text((xa + xb) / 2, (ya + yb) / 2 + 0.12, text, color=col, fontsize=7, ha="center", va="bottom")


def diagram(d: Design, path):
    fig = plt.figure(figsize=(17, 11), facecolor=BG)
    ax = fig.add_axes([0.01, 0.02, 0.98, 0.9])
    ax.set_facecolor(BG)
    ax.set_xlim(0, 34)
    ax.set_ylim(0, 15.6)
    ax.axis("off")
    fig.text(0.012, 0.975, "SpinScan Scanner", color=BLUE, fontsize=13, weight="bold", va="top")
    fig.text(0.012, 0.948, "Wiring block diagram (grblHAL on BTT SKR 2). Connection table: WIRING.md",
             color=INK, fontsize=11, va="top")
    # enclosure outline
    ax.add_patch(FancyBboxPatch((6.2, 1.0), 15.6, 13.6, boxstyle="round,pad=0.02", fc="none", ec=GREY, ls="--", lw=1))
    ax.text(6.4, 14.25, "Electronics enclosure on the -X base arm", color=GREY, fontsize=8)
    # mains and supplies
    _box(ax, 0.4, 11.5, 4.6, 1.4, "IEC inlet\nfuse 4 A, switch", RED)
    _box(ax, 6.8, 11.6, 3.2, 1.6, "E-stop\n2 x NC", RED)
    _box(ax, 11.0, 12.2, 4.2, 1.4, "LRS-200-36\n36 V", ORANGE)
    _box(ax, 11.0, 10.2, 4.2, 1.4, "LRS-150-24\n24 V", ORANGE)
    _wire(ax, (5.0, 12.2), (6.8, 12.4), RED, "L")
    _wire(ax, (10.0, 12.6), (11.0, 12.9), RED, "L")
    _wire(ax, (10.0, 12.0), (11.0, 10.9), RED, "", via=[(10.5, 12.0), (10.5, 10.9)])
    _box(ax, 0.4, 9.2, 4.6, 1.4, "Frame earth stud\n(base plate)", GREEN)
    _wire(ax, (2.7, 11.5), (2.7, 10.6), GREEN, "PE")
    # drivers and board
    _box(ax, 16.6, 12.0, 4.6, 1.8, "CL57T\nclosed-loop driver", ORANGE)
    _box(ax, 11.0, 4.0, 5.6, 4.8, "BTT SKR 2\ngrblHAL\n\nX socket: TMC2209 (R)\nZ socket: TMC2209 (Z)\nY socket: STEP/DIR/EN out (PHI)", BLUE)
    _box(ax, 17.2, 8.8, 4.0, 1.4, "74AHCT125\n3.3 V to 5 V", BLUE)
    _box(ax, 7.0, 1.6, 3.6, 1.4, "CP2102\nUSB-TTL", BLUE)
    _wire(ax, (15.2, 12.9), (16.6, 12.9), ORANGE, "36 V")
    _wire(ax, (13.1, 10.2), (13.1, 8.8), ORANGE, "24 V")
    _wire(ax, (16.6, 7.6), (17.2, 9.5), BLUE, "", via=[(16.9, 7.6), (16.9, 9.5)])
    ax.text(17.0, 8.0, "STEP DIR EN", color=BLUE, fontsize=7)
    _wire(ax, (19.2, 10.2), (19.2, 12.0), BLUE, "5 V signals")
    _wire(ax, (8.4, 11.6), (11.0, 5.0), RED, "E-stop 2", via=[(8.4, 5.0)], ls="--")
    # motors and sensors out on the machine
    _box(ax, 23.4, 12.0, 5.0, 1.8, "PHI motor NEMA 23\n+ 1000 line encoder", ORANGE)
    _box(ax, 23.4, 9.0, 5.0, 1.4, "R motor NEMA 17\n(on R carriage)", BLUE)
    _box(ax, 23.4, 6.8, 5.0, 1.4, "Z motor NEMA 17\n(mast foot)", BLUE)
    _box(ax, 23.4, 4.6, 5.0, 1.4, "Home: R switch, Z switch\nPHI hall + magnet", GREEN)
    _box(ax, 23.4, 1.6, 5.0, 1.6, "Laser SEN0366\n(under the boom)", BLUE)
    _wire(ax, (21.2, 12.9), (23.4, 12.9), ORANGE, "motor + encoder")
    _wire(ax, (16.6, 6.2), (23.4, 9.7), BLUE, "4-core", via=[(22.0, 6.2), (22.0, 9.7)])
    _wire(ax, (16.6, 5.8), (23.4, 7.5), BLUE, "4-core", via=[(22.4, 5.8), (22.4, 7.5)])
    _wire(ax, (16.6, 5.0), (23.4, 5.3), GREEN, "X/Y/Z-STOP")
    _wire(ax, (10.6, 2.3), (23.4, 2.4), BLUE, "TTL 9600")
    # PC side
    _box(ax, 29.2, 9.0, 4.4, 2.0, "PC\nSpinScan + REW", GREY)
    _box(ax, 29.2, 5.4, 4.4, 2.0, "Audio interface\nUMC202HD\nOUT2 -> IN2 loop", GREY)
    _box(ax, 29.2, 2.2, 4.4, 1.8, "Mic EMX-7150\non the boom", GREY)
    _box(ax, 29.2, 12.2, 4.4, 1.6, "Amplifier ->\nspeaker under test", GREY)
    _wire(ax, (31.4, 9.0), (31.4, 7.4), GREY, "USB")
    _wire(ax, (31.4, 4.0), (31.4, 5.4), GREY, "XLR, +48 V")
    _wire(ax, (33.6, 6.4), (33.6, 13.0), GREY, "", via=[(33.9, 6.4), (33.9, 13.0)], ls=":")
    _wire(ax, (29.2, 9.8), (13.8, 4.0), GREY, "", via=[(28.6, 9.8), (28.6, 0.7), (13.8, 0.7)], ls=":")
    ax.text(20.0, 0.78, "USB: grblHAL G-code", color=GREY, fontsize=7)
    _wire(ax, (29.2, 9.4), (8.8, 1.6), GREY, "", via=[(29.0, 9.4), (29.0, 0.3), (8.8, 0.3)], ls=":")
    ax.text(20.0, 0.36, "USB: laser", color=GREY, fontsize=7)
    fig.text(0.012, 0.02, "Mains wiring is 120 V: if you are not comfortable with it, buy a pre-wired fused IEC inlet "
             "module and have an electrician check the E-stop and earth bond.", color=GREY, fontsize=8)
    fig.savefig(path, dpi=150, facecolor=BG)
    plt.close(fig)
    return path


def write(d: Design, md_path, png_path):
    diagram(d, png_path)
    conn, grbl = table(d)
    txt = f"""# SpinScan Scanner: wiring

Generated by `cad/build.py` from `scanner_cad/wiring.py`. Diagram: `drawings/wiring_block_diagram.png`.

Motion board: **BIGTREETECH SKR 2** with grblHAL (driver STM32F4xx, board map `btt_skr_2.0_map.h`;
build env `btt_skr_2_tmc2209`, or `btt_skr_2_f429` for the newer F429 boards). Use the grblHAL
Web Builder or PlatformIO. Standard 3-axis firmware: **X = R (mm), Y = PHI (degrees), Z = Z (mm)**.
SpinScan sends G-code over the board's USB serial port.

Two TMC2209 drivers go in the X and Z sockets (UART mode). The Y socket stays empty: its
STEP, DIR and EN pins drive the CL57T through a 74AHCT125 buffer, because the board's 3.3 V
outputs are below the CL57T's 5 V input rating.

The E-stop is a latching mushroom with two NC contacts: contact 1 breaks mains to both supplies,
contact 2 tells grblHAL. Z cannot fall when power is cut (TR8x2 is self-locking); PHI and R simply stop.

## Connections

{conn}

## grblHAL settings to start from

{grbl}

## Cable routing

* Everything that rides the arm (R motor, Z motor, Z switch, laser, mic) leaves the enclosure as one
  bundle, climbs the post in a spiral wrap and makes a **service loop** around the post below the hub
  disc: PHI travel is 185 deg, so the loop needs about 0.7 m of slack. Tie it to the hub post so it
  winds, not drags.
* Along the arm the bundle runs in the R cable tray; at the carriage it enters the R drag chain, and
  the Z motor, Z switch, laser and mic continue up the Z drag chain beside the mast.
* Keep the mic XLR and the laser TTL lead apart from the motor cables where you can (other side of
  the tray); use shielded motor cable and earth the shields at the enclosure end only.
"""
    with open(md_path, "w") as f:
        f.write(txt)
    return md_path
