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
    # power: one enclosed 24 V supply, low voltage only inside the box
    ("Wall outlet", "", "24 V 10 A desktop supply", "", "its own cord", "safety-listed, enclosed; sits on the floor by the -X foot. No mains wiring to build"),
    ("24 V supply", "DC plug", "Panel DC jack on the enclosure", "", "", "match the jack to the supply's plug"),
    ("DC jack", "+", "Rocker switch, then 10 A blade fuse", "", "16 AWG", "everything after the fuse is the +24 V feed"),
    ("+24 V feed", "", "E-stop contact 1 (NC), then relay coil", "coil +", "22 AWG", "coil - to 0 V; 1N4007 across the coil, stripe to +"),
    ("+24 V feed", "", "Relay contact", "COM", "16 AWG", "30 A contact; relay drops out when the E-stop is pressed or the supply is unplugged"),
    ("Relay contact", "NO", "SKR 2 POWER IN (DCIN +) and CL57T +Vdc", "", "16 AWG, one lead each", "24 V runs the board, R and Z motors and the PHI driver (CL57T takes 24 to 48 V; PHI never turns faster than about 160 rpm)"),
    ("DC jack", "-", "0 V bar: SKR 2 DCIN -, CL57T GND, relay coil -", "", "16 AWG", "ferrules on all screw terminals"),
    ("0 V bar", "", "Frame bond stud on the base plate", "M5 ring", "18 AWG green/yellow", "ties the aluminium frame to 0 V so it cannot float or pick up hum"),
    # PC
    ("PC", "USB", "USB hub in the enclosure", "upstream port", "one USB 2.0 cable, 5 m max", "the only USB cable between the PC and the rig"),
    ("+24 V after the fuse (before the relay)", "", "24 V to 5 V 3 A converter", "IN+ / IN- to 0 V", "20 AWG", "its 5 V output powers the hub; ahead of the relay, so the camera and sensor stay on when the E-stop is pressed"),
    ("USB hub", "port 1", "SKR 2", "USB-C", "short USB cable", "grblHAL serial (USB CDC); SpinScan sends G-code"),
    ("USB hub", "port 2", "CP2102 USB-TTL adapter", "USB", "plugs straight in", "carries the sway sensor and the laser"),
    ("USB hub", "port 3", "Webcam on the Z carriage", "its own lead", "USB 2.0 extension 3 m, type A plug to socket", "extension: enclosure, post, arm clamp, R tray to the R carriage, where it meets the camera's lead coming down the Z chain; 5 m in all at most"),
    ("PC", "USB", "Audio interface (Behringer UMC202HD)", "USB", "USB cable", "at the PC, not on the rig"),
    ("Audio interface", "OUT 1", "Power amplifier", "IN", "balanced TRS-XLR", "drives the speaker under test"),
    ("Power amplifier", "OUT", "Speaker under test", "terminals", "speaker cable, twisted pair", "under the base cross, up inside the hollow post, through the seat centre, along the seat groove to the rim"),
    ("Audio interface", "OUT 2", "Audio interface", "IN 2", "short TRS-TRS (or XLR) loopback", "REW timing reference: keeps phase coherent across scan points"),
    ("Measurement mic (Dayton EMM-6)", "XLR", "Audio interface", "IN 1 (+48 V phantom)", "balanced mic cable, about 8 m", "Z chain, R tray, arm clamp, post slot, down the post; solder the second plug after threading"),
    # motion
    ("SKR 2", "X driver socket (TMC2209)", "R motor NEMA 17", "A+ A- B+ B-", "4-core shielded 22 AWG, about 3.5 m", "TMC2209 in UART mode, run current about 1.0 A rms"),
    ("SKR 2", "Z driver socket (TMC2209)", "Z motor NEMA 17", "A+ A- B+ B-", "4-core shielded 22 AWG, about 4.5 m", "TMC2209 in UART mode, run current about 1.0 A rms"),
    ("SKR 2", "Y driver socket: STEP, DIR, EN, GND", "74AHCT125 buffer (5 V)", "A1, A2, A3, GND", "jumper leads, 10 cm", "socket left empty of a driver; buffer powered from the board's 5 V"),
    ("74AHCT125 buffer", "Y1, Y2, Y3", "CL57T", "PUL+, DIR+, ENA+", "4-core 24 AWG", "PUL-, DIR-, ENA- to board GND (common cathode, 5 V signals)"),
    ("CL57T", "A+ A- B+ B-, EA+ EA- EB+ EB- (encoder)", "PHI motor 23HS30-5004D-E1000", "kit cables", "kit cables", "set the CL57T to 4000 pulses/rev (matches Phi.microsteps_per_rev); the PHI motor does not ride the arm, so its cables stay outside the post"),
    ("CL57T", "ALM+ / ALM-", "SKR 2", "EXP2-6 (motor fault) / GND", "2-core 24 AWG", "wire it: the position-error alarm is what stops the arm if it meets something"),
    # homing and safety
    ("R home switch (KW12, NC)", "C / NC", "SKR 2", "X-STOP (signal, GND)", "2-core 24 AWG", "at the outer end of the arm; normally closed: a broken wire reads as triggered"),
    ("PHI hall sensor (bare A3144)", "VCC, GND, OUT", "SKR 2", "Y-STOP (5V, GND, signal)", "3-core 24 AWG", "on the drive plate (fixed); home approaches always from the same side"),
    ("Z home switch (KW12, NC)", "C / NC", "SKR 2", "Z-STOP (signal, GND)", "2-core 24 AWG", "at the bottom of Z travel"),
    ("E-stop contact 2 (NC)", "", "SKR 2", "EXP2-4 (reset / E-stop) / GND", "2-core 24 AWG", "grblHAL raises an alarm; motors are already unpowered"),
    # sway sensor and laser: one small board on the Z carriage
    ("CP2102 USB-TTL adapter", "5V, GND, TX, RX", "RP2040-Zero on the Z carriage", "5V, GND, GP1 (RX), GP0 (TX)", "4-core 24 AWG shielded, about 4.5 m", "115200 8N1; TX to RX crossed; 3.3 V logic both ends"),
    ("RP2040-Zero", "3V3, GND, GP4 (SDA), GP5 (SCL)", "MPU-6050 board on the mic holder", "VCC, GND, SDA, SCL", "4-core 28 AWG, 0.6 m, along the boom", "I2C at 100 kHz; keep it this short"),
    ("RP2040-Zero", "5V, GND, GP8 (TX)", "Laser module SEN0366", "VCC, GND, RX", "3-core 24 AWG, 0.2 m", "9600 8N1"),
    ("Laser module SEN0366", "TX", "RP2040-Zero", "GP9 (RX) through a 10 k / 20 k divider", "1-core 24 AWG", "the laser's TX can be 5 V; the board's pins are 3.3 V only"),
]

GRBL_SETTINGS = [
    ("$100", "R steps per mm", "80", "20 T GT2 pulley, 1/16 microstep, 200 step motor: 3200 / 40 mm"),
    ("$101", "PHI steps per degree", "{phi_spd:.4f}", "4000 pulses/rev x {ratio:.2f} (634 / 20) / 360"),
    ("$102", "Z steps per mm", "1600", "TR8x2 lead screw, 1/16 microstep: 3200 / 2 mm"),
    ("$110 / $111 / $112", "max rate (per minute)", "6000 / 1800 / 400", "R mm/min, PHI deg/min, Z mm/min; start lower and raise. Z stays at 400 (200 rpm): the 1.31 m, 8 mm screw starts to whip somewhere above 350 rpm"),
    ("$120 / $121 / $122", "acceleration (per s^2)", "300 / 60 / 100", "gentle, keeps arm sway small"),
    ("$130 / $131 / $132", "max travel", "{rtrav:.0f} / 185 / {ztrav:.0f}", "soft limits ($20 = 1) after homing"),
    ("$22", "homing enable", "1", "$44 = 1 (R first), $45 = 4 (then Z), $46 = 2 (then PHI)"),
    ("$23", "homing direction invert mask", "set on the machine", "R homes OUTWARD (to the outer switch), Z down, PHI to its start end; R outward first keeps the mic clear of the stand"),
    ("$5", "limit pins invert", "set on the machine", "NC switches read active when open"),
    ("$14", "control pins invert", "set on the machine", "E-stop NC contact"),
    ("$1", "step idle delay", "255", "motors stay energised between moves, so R and PHI hold position while the mic records"),
    ("Trinamic group", "R and Z drivers: StealthChop on, hold current about 40 %", "set on the machine", "quiet at standstill; in current grblHAL builds the hold current is $210 (R) and $212 (Z), check the names with `$help`"),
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
    fig.text(0.012, 0.948, "Wiring block diagram (grblHAL on BTT SKR 2, one 24 V supply). Connection table: WIRING.md",
             color=INK, fontsize=11, va="top")
    # enclosure outline
    ax.add_patch(FancyBboxPatch((6.2, 1.0), 15.6, 13.6, boxstyle="round,pad=0.02", fc="none", ec=GREY, ls="--", lw=1))
    ax.text(6.4, 14.25, "Electronics enclosure on the -X base arm (24 V and below)", color=GREY, fontsize=8)
    # power
    _box(ax, 0.4, 11.5, 4.6, 1.4, "24 V 10 A desktop\nsupply (on the floor)", RED)
    _box(ax, 6.8, 11.6, 3.2, 1.6, "DC jack, switch,\n10 A fuse", ORANGE)
    _box(ax, 11.0, 12.2, 4.2, 1.4, "Relay 30 A\n24 V coil", ORANGE)
    _box(ax, 11.0, 10.0, 4.2, 1.4, "E-stop\n2 x NC", RED)
    _wire(ax, (5.0, 12.2), (6.8, 12.4), ORANGE, "24 V")
    _wire(ax, (10.0, 12.9), (11.0, 12.9), ORANGE, "feed")
    _wire(ax, (10.0, 12.0), (11.0, 10.7), RED, "coil", via=[(10.5, 12.0), (10.5, 10.7)])
    _wire(ax, (13.1, 11.4), (13.1, 12.2), RED, "")
    _box(ax, 0.4, 9.2, 4.6, 1.4, "Frame bond stud\n(base plate, to 0 V)", GREEN)
    _wire(ax, (2.7, 11.5), (2.7, 10.6), GREEN, "0 V")
    # drivers and board
    _box(ax, 16.6, 12.0, 4.6, 1.8, "CL57T\nclosed-loop driver", ORANGE)
    _box(ax, 11.0, 4.0, 5.6, 4.8, "BTT SKR 2\ngrblHAL\n\nX socket: TMC2209 (R)\nZ socket: TMC2209 (Z)\nY socket: STEP/DIR/EN out (PHI)", BLUE)
    _box(ax, 17.2, 8.8, 4.0, 1.4, "74AHCT125\n3.3 V to 5 V", BLUE)
    _box(ax, 7.0, 1.6, 3.6, 1.4, "CP2102\nUSB-TTL", BLUE)
    _box(ax, 7.0, 4.2, 3.2, 1.8, "USB hub\n+ 24 V to 5 V\nconverter", BLUE)
    _box(ax, 0.4, 4.3, 4.6, 1.6, "Webcam\n(Z carriage, looks\nalong the boom)", BLUE)
    _wire(ax, (5.0, 5.3), (7.0, 5.3), BLUE, "USB")
    _wire(ax, (10.2, 5.4), (11.0, 5.4), BLUE, "")
    _wire(ax, (8.6, 4.2), (8.6, 3.0), BLUE, "")
    _wire(ax, (8.0, 11.6), (8.0, 6.0), ORANGE, "24 V")
    _wire(ax, (15.2, 12.9), (16.6, 12.9), ORANGE, "24 V")
    _wire(ax, (15.2, 12.5), (13.8, 8.8), ORANGE, "24 V", via=[(15.9, 12.5), (15.9, 9.4), (13.8, 9.4)])
    _wire(ax, (16.6, 7.6), (17.2, 9.5), BLUE, "", via=[(16.9, 7.6), (16.9, 9.5)])
    ax.text(17.0, 8.0, "STEP DIR EN", color=BLUE, fontsize=7)
    _wire(ax, (19.2, 10.2), (19.2, 12.0), BLUE, "5 V signals")
    _wire(ax, (11.6, 10.0), (11.6, 8.8), RED, "E-stop 2", ls="--")
    # motors and sensors out on the machine
    _box(ax, 23.4, 12.0, 5.0, 1.8, "PHI motor NEMA 23\n+ 1000 line encoder", ORANGE)
    _box(ax, 23.4, 9.6, 5.0, 1.4, "R motor NEMA 17\n(on R carriage)", BLUE)
    _box(ax, 23.4, 7.6, 5.0, 1.4, "Z motor NEMA 17\n(mast foot)", BLUE)
    _box(ax, 23.4, 5.6, 5.0, 1.4, "Home: R switch, Z switch\nPHI hall + magnet", GREEN)
    _box(ax, 23.4, 3.2, 5.0, 1.6, "RP2040-Zero\n(Z carriage)", BLUE)
    _box(ax, 21.6, 1.1, 3.6, 1.3, "MPU-6050\n(mic holder)", GREEN)
    _box(ax, 25.6, 1.1, 3.2, 1.3, "Laser\nSEN0366", BLUE)
    _wire(ax, (21.2, 12.9), (23.4, 12.9), ORANGE, "motor + encoder")
    _wire(ax, (16.6, 6.2), (23.4, 10.3), BLUE, "4-core", via=[(22.0, 6.2), (22.0, 10.3)])
    _wire(ax, (16.6, 5.8), (23.4, 8.3), BLUE, "4-core", via=[(22.4, 5.8), (22.4, 8.3)])
    _wire(ax, (16.6, 5.0), (23.4, 6.3), GREEN, "X/Y/Z-STOP", via=[(22.8, 5.0), (22.8, 6.3)])
    _wire(ax, (10.6, 2.3), (23.4, 3.6), BLUE, "TTL 115200", via=[(20.8, 2.3), (20.8, 3.6)])
    _wire(ax, (24.6, 3.2), (23.4, 2.4), GREEN, "I2C")
    _wire(ax, (27.2, 3.2), (27.2, 2.4), BLUE, "TTL 9600")
    # PC side
    _box(ax, 29.2, 9.0, 4.4, 2.0, "PC\nSpinScan + REW", GREY)
    _box(ax, 29.2, 5.4, 4.4, 2.0, "Audio interface\nUMC202HD\nOUT2 -> IN2 loop", GREY)
    _box(ax, 29.2, 2.2, 4.4, 1.8, "Mic EMM-6\non the boom", GREY)
    _box(ax, 29.2, 12.2, 4.4, 1.6, "Amplifier -> speaker\n(cable inside the post)", GREY)
    _wire(ax, (31.4, 9.0), (31.4, 7.4), GREY, "USB")
    _wire(ax, (31.4, 4.0), (31.4, 5.4), GREY, "XLR, +48 V")
    _wire(ax, (33.6, 6.4), (33.6, 13.0), GREY, "", via=[(33.9, 6.4), (33.9, 13.0)], ls=":")
    _wire(ax, (29.2, 9.6), (7.0, 4.7), GREY, "", via=[(28.9, 9.6), (28.9, 0.5), (6.6, 0.5), (6.6, 4.7)], ls=":")
    ax.text(16.0, 0.58, "USB: one cable to the hub (grblHAL, sway sensor + laser, camera)", color=GREY, fontsize=7)
    fig.text(0.012, 0.02, "No mains wiring: the only mains part is the enclosed, safety-listed 24 V supply. Fuse the 24 V feed at 10 A "
             "and bond the frame to 0 V.", color=GREY, fontsize=8)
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

**Power.** One enclosed 24 V 10 A desktop supply feeds everything, so there is no mains wiring to
build. The CL57T accepts 24 to 48 V and PHI is slow (about 160 rpm at the motor at top speed), so
24 V is enough. If the CL57T ever reports under-voltage, check the lead size and the supply first;
its 36 V kit supply is the fallback.

**E-stop.** A latching mushroom with two NC contacts: contact 1 releases a 30 A relay that feeds
24 V to the board and the PHI driver, contact 2 tells grblHAL. Z cannot fall when power is cut
(TR8x2 is self-locking); PHI and R simply stop.

**Sway sensor.** An MPU-6050 on the mic holder is read by an RP2040-Zero on the Z carriage, which
also passes the laser's serial data through. One 4-core lead joins it to the CP2102 adapter in the
enclosure, so SpinScan sees one serial port for both. Firmware: `hardware/scanner/firmware/sway_sensor/`.

**Camera.** A USB webcam rides on a printed shelf on the Z carriage and looks along the boom, so the
mic tip and the surface it is approaching stay in view at every angle. Its lead is the seventh cable
in the arm bundle. USB allows 5 m per cable run, which the path through the post nearly uses up, so a
small powered hub sits in the enclosure and one USB cable goes from there to the PC. The hub also
carries the board and the sensor adapter; if the board ever drops its connection, give it its own
cable to the PC instead. A second webcam on a stand outside the sweep circle needs no wiring here:
plug it into the PC.

## Connections

{conn}

## grblHAL settings to start from

{grbl}

## Cable routing

The arm, the mast and the stays sweep a full circle round the speaker, so no fixed cable can cross
that surface. Everything goes up **inside the hollow post** instead.

* **Into the post.** All cables leave the enclosure downward, run under the base cross (25 mm of
  room) and come up through the printed bushing under the post.
* **Speaker cable.** Straight up the post, out through the 22 mm hole in the seat centre, then in
  the seat's top groove to the rim, under the cabinet. Tape it flat to the cabinet bottom and take
  it up the back to the terminals. Twist the pair.
* **Arm bundle** (R motor, Z motor, R switch, Z switch, sensor lead, mic: six cables). Out of the
  post through the lined slot inside the hub cage, then a free hanging length down to the clamp on
  the arm top. That hanging length is the whole rotary joint: over the PHI travel it twists and
  wraps part-way round the post. Cut its free length to the figure in `CHECKS.md` ("Cables through
  the post"), put it in a loose spiral wrap with no tape, and check by hand that it neither pulls
  tight at both PHI limits nor catches a hub post at PHI 0.
* The slot faces PHI 0. Set that when you clamp the post.
* An XLR plug passes the bushing and the bore but not the slot, so thread the mic cable from the
  arm end and solder its second plug afterwards.
* From the clamp the bundle runs along the arm top to the R cable tray; at the carriage it enters
  the R drag chain, and the Z motor, Z switch, sensor lead and mic continue up the Z drag chain
  beside the mast.
* Keep the mic and sensor leads on the other side of the tray from the motor cables; use shielded
  motor cable and tie the shields to 0 V at the enclosure end only.
* **Rattles.** Put felt or foam tape under the ballast plates, between the cable tray and its
  brackets, under both drag chains and round the turnbuckle hooks. A loud woofer will find any
  loose metal next to it.
"""
    with open(md_path, "w") as f:
        f.write(txt)
    return md_path
