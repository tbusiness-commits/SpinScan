"""Bill of materials generated from the placed parts in the model."""
import csv
import math
from collections import OrderedDict, defaultdict

from .assembly import Model

# key: (section, description, unit, unit price USD, notes)
CATALOG = OrderedDict([
    ("ext_4080", ("Frame", "40x80 T-slot, 8 mm slot (40 series), base cross", "m", 30.0, "Amazon European 4080 slot 8, or McMaster cut to length")),
    ("ext_4080_arm", ("Motion", "40x80 T-slot, 8 mm slot, arm (cut to length, both ends tapped M8)", "m", 30.0, "Amazon European 4080 slot 8, the same profile as the base: buy 1220, cut, tap M8 in the end bores yourself")),
    ("ext_4040_mast", ("Motion", "40x40 T-slot, 8 mm slot, mast (cut to length, top end tapped M8)", "m", 36.0, "McMaster metric T-slotted rail, 40 x 40; Amazon stops at 1.5 m")),
    ("ext_2020", ("Motion", "2020 T-slot, 6 mm slot (hub posts, tip outrigger; ends tapped M5)", "m", 8.0, "Amazon 2020 European")),
    ("rail_r", ("Motion", "HGR15 linear rail with 2 x HGH15CA blocks, R axis", "ea", 45.0, "Amazon; buy 800 mm, cut to length shown")),
    ("rail_z", ("Motion", "HGR15 linear rail with 2 x HGH15CA blocks, Z axis", "ea", 55.0, "Amazon; buy 1400 mm, cut to length shown")),
    ("block_hgh15", ("Motion", "HGH15CA carriage block", "ea", 0.0, "Amazon, included with the rails")),
    ("leveling_foot", ("Frame", "Levelling foot M8 x 60, 40 mm swivel base", "ea", 5.0, "Amazon")),
    ("ballast", ("Frame", "Barbell plate 10 lb, 1 in hole", "ea", 9.0, "used, or Amazon; on the cross arms on an M8 stud + T-nut")),
    ("plate_base", ("Plates", "Base plate 300 x 300 x 6 steel, holes per FAB.md", "ea", 45.0, "laser-cut service from DXF, or McMaster cut-to-size steel and drill")),
    ("plate_arm_root", ("Plates", "Arm root plate: 6061 bar 3/8 x 6 in, 260 long, 132 bore", "ea", 25.0, "McMaster 6061 bar, saw and drill; 5-1/4 in hole saw")),
    ("plate_drive", ("Plates", "Drive plate: 6 mm (1/4 in) 6061, 432 x 250 rectangle", "ea", 35.0, "McMaster cut-to-size plate, drill, tap, file slots")),
    ("plate_top", ("Plates", "Speaker seat 290 dia, 18 mm Baltic birch, 2 x M10 tee nuts, cable groove, strap dados", "ea", 2.0, "Home Depot / Lowe's: same 2 x 2 ft panel as the hub disc")),
    ("plate_r_carriage", ("Plates", "R carriage plate 240 x 200 x 6 aluminium", "ea", 20.0, "McMaster 6061 cut to size, drill per drawing")),
    ("plate_z_front", ("Plates", "Z front plate 80 x 130 x 6 aluminium", "ea", 8.0, "McMaster 6061 bar 80 x 6, cut and drill")),
    ("plate_z_back", ("Plates", "Z back plate 80 x 130 x 6 aluminium", "ea", 8.0, "McMaster: same bar as the front plate")),
    ("plate_hub_upper", ("Plates", "Upper hub plate 160 x 200 x 6 aluminium", "ea", 15.0, "McMaster 6061 cut to size, drill per drawing")),
    ("bracket_40", ("Frame", "Cast corner bracket 40 series, with M6 T-nuts", "ea", 4.0, "Amazon")),
    ("bracket_20", ("Motion", "Cast corner bracket 20 series, with T-nuts", "ea", 1.0, "Amazon")),
    ("shaft40", ("Frame", "40 mm HOLLOW hardened linear shaft, 26 mm bore, 1000 long (McMaster 5964K54, -0.025/0), cut to length, cable slot ground in", "ea", 180.0, "McMaster; abrasive cut-off, chamfer; price NOT confirmed (the page shows none to a script)")),
    ("laser_module", ("Sensing", "Laser distance module, serial, +/-1 mm (DFRobot SEN0366)", "ea", 45.0, "DFRobot or Amazon")),
    ("collar40", ("Frame", "40 mm two-piece clamp collar", "ea", 15.0, "McMaster")),
    ("shf40", ("Frame", "SHF40 flange shaft support (clamp type)", "ea", 15.0, "Amazon (SHF40); check bolt spacing 80, M10")),
    ("standoff", ("Frame", "Standoff: 20 mm aluminium round bar x 102, both ends tapped M8 x 16", "ea", 3.0, "cut from a 20 mm (or 3/4 in) rod, McMaster or Home Depot")),
    ("spacer_z", ("Motion", "Spacer: 10 mm OD aluminium tube, 5.2 ID, 71 long", "ea", 1.5, "cut from tube (McMaster) or stack spacers")),
    ("b6008", ("PHI", "6008-2RS bearing 40 x 68 x 15", "ea", 8.0, "McMaster or Amazon")),
    ("eye_bolt", ("PHI", "M6 eye bolt with nut", "ea", 2.0, "Home Depot / McMaster")),
    ("stay_rope", ("PHI", "4 mm (5/32 in) 7x19 stainless wire rope, thimbles, 2 clamps per end", "m", 3.0, "Home Depot / Lowe's by the foot")),
    ("turnbuckle", ("PHI", "M6 (1/4 in) hook-and-eye turnbuckle, stainless", "ea", 6.0, "Home Depot / Lowe's")),
    ("rubber_pad", ("Frame", "Rubber pad 300 dia x 3 (cut from sheet)", "ea", 8.0, "Home Depot / McMaster neoprene sheet")),
    ("nema23_kit", ("PHI", "StepperOnline TS series kit: NEMA 23 closed loop 2.0 N.m motor + CL57T driver + cables, no power supply", "ea", 65.0, "StepperOnline or Amazon; motor 23HS30-5004D-E1000; the kit with a 36 V supply also works (leave the supply out)")),
    ("gt2_pulley_10", ("PHI", "GT2 20 T pulley, 10 mm belt, 8 mm bore", "ea", 6.0, "Amazon")),
    ("gt2_loop_10", ("PHI", "GT2 closed loop belt 10 mm wide, 1300 mm (650 T)", "ea", 12.0, "Amazon; sets the motor centre distance")),
    ("gt2_belt_10_open", ("PHI", "GT2 10 mm open belt, 1.27 m (634 T) glued teeth-out on the disc rim", "ea", 8.0, "Amazon; buy 2 m")),
    ("cable_tray", ("Electronics", "Aluminium U channel 1 x 1 x 1/16 in, 8 ft (R cable tray, cut to 820)", "ea", 22.0, "Home Depot / Lowe's")),
    ("nema17", ("Motion", "NEMA 17, 48 mm, 0.45 N.m, 5 mm shaft", "ea", 14.0, "Amazon (StepperOnline 17HS19 class)")),
    ("gt2_pulley_6", ("Motion", "GT2 20 T pulley, 6 mm belt, 5 mm bore", "ea", 3.0, "Amazon")),
    ("gt2_idler_6", ("Motion", "GT2 smooth idler 6 mm belt, 5 mm bore", "ea", 3.0, "Amazon")),
    ("gt2_belt_6_open", ("Motion", "GT2 6 mm open belt", "m", 3.0, "Amazon; about 0.9 m needed, buy 2 m")),
    ("tr8_screw", ("Motion", "TR8x2 lead screw 1500 mm, single start", "ea", 26.0, "Amazon; cut to length; self-locking; TR8x8 is not")),
    ("tr8_nut", ("Motion", "TR8x2 POM anti-backlash nut", "ea", 6.0, "Amazon")),
    ("coupler", ("Motion", "Flexible coupler 5 to 8 mm, D19 x L25", "ea", 3.0, "Amazon")),
    ("b608", ("Motion", "608-2RS bearing", "ea", 1.0, "Amazon")),
    ("drag_chain", ("Electronics", "Drag chain 10 x 15 inner, 2 m (R and Z)", "ea", 14.0, "Amazon")),
    ("cf_tube", ("Boom", "Carbon fibre tube 12 OD x 10 ID x 500 (cut to length)", "ea", 12.0, "Amazon")),
    ("switch", ("Electronics", "KW12 / SS-5GL roller lever micro switch, 20 x 10 x 6.4 (R and Z home, wired NC), pack", "ea", 2.0, "Amazon")),
    ("hall", ("Electronics", "A3144 hall switch, bare TO-92 (PHI home; 10 k pull-up on the board input), pack", "ea", 2.0, "Amazon")),
    ("magnet", ("PHI", "Neodymium disc magnet 6 x 3 mm N52", "ea", 1.0, "Amazon / McMaster")),
    ("enclosure", ("Electronics", "ABS enclosure about 300 x 200 x 90", "ea", 22.0, "Amazon; on the -X cross arm; low voltage only inside")),
    ("estop", ("Electronics", "E-stop mushroom, latching, 2 x NC contacts", "ea", 15.0, "Amazon")),
    ("accel_board", ("Sensing", "MPU-6050 accelerometer breakout (GY-521), sway sensor on the mic holder", "ea", 4.0, "Amazon (sold in packs of 3)")),
    ("mcu_board", ("Sensing", "RP2040-Zero board (or any Raspberry Pi Pico class board), reads the sway sensor and the laser", "ea", 8.0, "Amazon")),
    ("webcam", ("Camera", "USB webcam, 1080p, with a 1/4-20 tripod thread and fixed or lockable focus (Logitech C920 class)", "ea", 60.0, "Amazon; any webcam you own with a tripod thread will do")),
    ("ply_hub_disc", ("Plywood", "Hub disc 400.35 dia, 18 mm birch ply", "ea", 0.0, "Home Depot / Lowe's: from the plywood panel")),
])

EXTRAS = [
    ("Plywood", "18 mm (3/4 in) Baltic birch plywood, 2 x 2 ft panel", "ea", 1, 20.0, "Home Depot / Lowe's; hub disc and both speaker seats"),
    ("Plates", "Small speaker seat 150 dia, 18 mm Baltic birch, 2 x M10 tee nuts, cable groove", "ea", 1, 1.0, "Home Depot / Lowe's: offcut of the same panel; for cabinets narrower than 290"),
    ("Frame", "Cam-buckle strap 1 in x 12 ft, pack (2 used to hold the speaker on the seat)", "ea", 1, 12.0, "Home Depot / Lowe's"),
    ("Frame", "Adhesive felt or closed-cell foam tape (under ballast plates, cable tray, drag chains, turnbuckle hooks)", "ea", 1, 8.0, "Home Depot / Lowe's"),
    ("Electronics", "BIGTREETECH SKR 2 board (grblHAL)", "ea", 1, 55.0, "Amazon"),
    ("Electronics", "TMC2209 stepper drivers, pack of 2+ (R and Z)", "ea", 1, 20.0, "Amazon"),
    ("Electronics", "74AHCT125 quad buffer + small perfboard (PHI step/dir to 5 V)", "ea", 1, 8.0, "Amazon"),
    ("Electronics", "24 V 10 A enclosed desktop power supply, safety listed (Mean Well GST220A24 class)", "ea", 1, 35.0, "Amazon; the only mains part, and it stays outside the box"),
    ("Electronics", "Panel DC jack to match the supply, inline 10 A blade fuse holder, rocker switch", "lot", 1, 8.0, "Amazon"),
    ("Electronics", "Relay, 24 V coil, 30 A contact (automotive type) + 1N4007 diode: E-stop drops all motor power", "ea", 1, 8.0, "Amazon"),
    ("Sensing", "USB to TTL serial adapter (CP2102), 3.3 V logic", "ea", 1, 6.0, "Amazon; sensor board (sway + laser) to the PC"),
    ("Camera", "USB 2.0 extension cable 3 m, type A plug to socket (camera lead through the post)", "ea", 1, 7.0, "Amazon; slim moulded plug, see CHECKS.md"),
    ("Camera", "Powered USB hub, 4 port, with a 5 V power input", "ea", 1, 15.0, "Amazon; in the enclosure: board, sensor adapter and camera on one cable to the PC"),
    ("Camera", "24 V to 5 V 3 A step-down converter (USB or barrel output to suit the hub)", "ea", 1, 8.0, "Amazon"),
    ("Electronics", "Wire (18/22/24 AWG, shielded 4-core), ferrules, connectors, cable glands, spiral wrap", "lot", 1, 45.0, "Amazon / Home Depot"),
    ("Fasteners", "Screws, nuts, T-nuts and washers per FASTENERS.md", "kit", 1, 70.0, "McMaster (metric) or Amazon assortments"),
    ("Boom", "Foam collar and TPU sleeve for the mic", "lot", 1, 5.0, "Amazon"),
    ("Printed", "PETG filament", "kg", 1, 20.0, "Amazon; printed parts list in BOM.md"),
    ("Measurement", "Dayton Audio EMM-6 measurement mic (XLR, calibration file by serial number): already owned, not priced", "ea", 1, 0.0, "about $70 new (Amazon or Parts Express, price estimated). Upgrade path: iSEMcon EMX-7150 (about $340), holder size is a parameter"),
    ("Measurement", "Behringer UMC202HD audio interface (2 in, +48 V, loopback for REW timing)", "ea", 1, 90.0, "Amazon"),
    ("Measurement", "Mic cable 8 m with one XLR end left off (solder it on after threading the post) + short TRS loopback cable", "ea", 1, 25.0, "Amazon: bulk mic cable and two Neutrik-style XLR plugs"),
    ("Measurement", "Not priced, assumed owned: power amplifier, speaker cable (2-conductor, up to 14 AWG zip cord fits the post and the seat groove), stand for the 1 to 2 m check mic", "lot", 1, 0.0, "-"),
]

PRICE_EXTRUSION_MARGIN = 1.05   # 5 % for saw kerf and squaring


def collect(model: Model):
    counts = defaultdict(int)
    cuts = defaultdict(list)
    printed = defaultdict(int)
    for p in model.parts:
        if not p.bom:
            continue
        if p.kind == "extrusion":
            cuts[p.bom].append(round(p.length))
        elif p.kind == "printed":
            printed[p.bom] += 1
        else:
            counts[p.bom] += 1
    return counts, cuts, printed


def rows(model: Model):
    counts, cuts, printed = collect(model)
    out = []
    for key, (sec, desc, unit, price, note) in CATALOG.items():
        if key in cuts:
            metres = sum(cuts[key]) / 1000 * PRICE_EXTRUSION_MARGIN
            cl = ", ".join(f"{n} x {l}" for l, n in sorted(_tally(cuts[key]).items(), reverse=True))
            out.append((sec, desc, unit, round(metres, 2), price, round(metres * price, 2),
                        f"cut list: {cl} mm" + (f"; {note}" if note else "")))
        elif key in counts:
            q = counts[key]
            if key == "gt2_belt_6_open":
                q = 2
            out.append((sec, desc, unit, q, price, round(q * price, 2), note))
    for sec, desc, unit, q, price, note in EXTRAS:
        out.append((sec, desc, unit, q, price, round(q * price, 2), note))
    return out, printed


def _tally(lst):
    t = defaultdict(int)
    for x in lst:
        t[x] += 1
    return t


def write(model: Model, csv_path, md_path, printed_info):
    rs, printed = rows(model)
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Section", "Item", "Unit", "Qty", "Unit price USD", "Total USD", "Notes"])
        for r in rs:
            w.writerow(r)
        w.writerow([])
        w.writerow(["Printed", "Part", "Qty", "Grams each (est.)", "Print orientation"])
        for name, qty, grams, note in printed_info:
            w.writerow(["Printed", name, qty, grams, note])
    total = sum(r[5] for r in rs)
    lines = ["# SpinScan Scanner: bill of materials\n",
             "Generated from the 3D model (`build.py`). Prices are approximate 2026 US budget-vendor prices before shipping and tax.\n",
             "| Section | Item | Qty | Unit | Each | Total | Notes |", "|---|---|---|---|---|---|---|"]
    for sec, desc, unit, q, price, tot, note in rs:
        lines.append(f"| {sec} | {desc} | {q} | {unit} | ${price:.2f} | ${tot:.2f} | {note} |")
    lines.append(f"| | **Total** | | | | **${total:.0f}** | |")
    lines += ["", "## Printed parts (PETG, 4 walls, 40 % infill unless noted)", "",
              "| Part | Qty | Grams each (est.) | Print |", "|---|---|---|---|"]
    gsum = 0
    for name, qty, grams, note in printed_info:
        lines.append(f"| {name} | {qty} | {grams} | {note} |")
        gsum += qty * grams
    lines.append(f"| **Total filament** | | **{gsum:.0f} g** | |")
    with open(md_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return total, gsum
