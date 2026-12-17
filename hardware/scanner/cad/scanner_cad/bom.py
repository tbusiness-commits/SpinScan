"""Bill of materials generated from the placed parts in the model."""
import csv
import math
from collections import OrderedDict, defaultdict

from .assembly import Model

# key: (section, description, unit, unit price USD, notes)
CATALOG = OrderedDict([
    ("ext_4080", ("Frame", "4080 aluminium extrusion, 40 series slot 8", "m", 28.0, "budget T-slot; 80/20 brand about 2x")),
        ("ext_2080", ("Motion", "V-Slot 2080 linear rail (arm)", "m", 20.0, "OpenBuilds profile")),
    ("ext_4040v", ("Motion", "V-Slot 40x40 linear rail (mast)", "m", 22.0, "OpenBuilds profile")),
    ("ext_2020", ("Motion", "V-Slot 2020 (hub posts, braces, tip outrigger)", "m", 7.0, "")),
    ("leveling_foot", ("Frame", "Levelling foot M8 x 60, 40 mm swivel base", "ea", 5.0, "")),
    ("ballast", ("Frame", "Barbell plate 10 lb, 1 in hole (used)", "ea", 9.0, "on the cross arms, M8 stud + T-nut")),
    ("plate_base", ("Plates", "Base centre plate 300 x 300 x 6 steel", "ea", 45.0, "laser cut, DXF in out/dxf")),
    ("plate_arm_root", ("Plates", "Arm root plate 125 x 80 x 8 aluminium (6 x M5 through the disc)", "ea", 10.0, "")),
    ("plate_drive", ("Plates", "Drive plate 6 aluminium: 320 dia collar with PHI motor lobe, 81 square hole, slotted motor holes", "ea", 40.0, "laser cut, DXF in out/dxf/drive_plate.dxf")),
    ("plate_top", ("Plates", "Speaker top plate 200 dia x 8 aluminium", "ea", 20.0, "")),
    ("plate_r_carriage", ("Plates", "R carriage plate 220 x 180 x 6 aluminium", "ea", 20.0, "")),
    ("plate_r_strip", ("Plates", "R carriage lower strip 120 x 20 x 6 aluminium", "ea", 4.0, "")),
    ("plate_z", ("Plates", "Z carriage plate 80 x 100 x 6 aluminium (front, back)", "ea", 6.0, "")),
    ("bracket_40", ("Frame", "Cast corner bracket 40 series, with T-nuts", "ea", 2.5, "")),
    ("bracket_20", ("Motion", "Cast corner bracket 20 series, with T-nuts", "ea", 1.0, "")),
    ("shaft40", ("Frame", "Hardened chrome linear shaft 40 mm (h6), cut to length", "ea", 55.0, "buy cut to length; hardened shaft is hard to saw")),
    ("laser_module", ("Sensing", "Laser distance module, serial, +/-1 mm, 0.05 m min range (DFRobot SEN0366 class)", "ea", 45.0, "under the boom; locates the speaker before each scan")),
    ("collar40", ("Frame", "40 mm two-piece shaft collar", "ea", 12.0, "under the seat flange: positive stop for the speaker load")),
    ("shf40", ("Frame", "SHF40 flange shaft support (clamp flange)", "ea", 15.0, "base, drive plate, speaker seat")),
    ("standoff", ("Frame", "M8 threaded rod in a 20 mm aluminium tube spacer, 102 long", "ea", 3.0, "drive plate to base plate")),
    ("b6008", ("PHI", "6008-2RS bearing 40 x 68 x 15", "ea", 6.0, "hub, lower and upper")),
    ("plate_hub_upper", ("Plates", "Upper hub plate 160 x 200 x 6 aluminium", "ea", 15.0, "laser cut, DXF in out/dxf")),
    ("eye_bolt", ("PHI", "M6 eye bolt with nut", "ea", 2.0, "stay anchors")),
    ("stay_rope", ("PHI", "4 mm stainless wire rope with thimbles and clamps", "m", 3.0, "two stays, about 1.1 m each")),
    ("turnbuckle", ("PHI", "M6 hook-and-eye turnbuckle, stainless", "ea", 5.0, "squares the arm to the post")),
    ("rubber_pad", ("Frame", "Rubber pad 200 dia x 3", "ea", 5.0, "")),
    ("nema23_kit", ("PHI", "StepperOnline 1-CLTS20: NEMA 23 closed loop 2.0 N.m, CL57T, 36 V supply", "ea", 79.0, "23HS30-5004D-E1000")),
    ("psu36", ("Electronics", "36 V 200 W supply (Mean Well LRS-200-36)", "ea", 0.0, "included in the NEMA 23 kit")),
    ("gt2_pulley_10", ("PHI", "GT2 20 T pulley, 10 mm belt, 8 mm bore", "ea", 6.0, "")),
    ("gt2_loop_10", ("PHI", "GT2 closed loop belt 10 mm wide, 1300 mm (650 T)", "ea", 12.0, "sets the motor centre distance")),
    ("gt2_belt_10_open", ("PHI", "GT2 10 mm open belt, 1.27 m (634 T) glued teeth-out on the disc rim", "ea", 8.0, "buy 2 m")),
    ("cable_tray", ("Electronics", "Aluminium U channel 22 x 52, 1 m (R cable tray)", "ea", 15.0, "")),
    ("vwheel", ("Motion", "OpenBuilds Solid V-Wheel kit (2 x 625, spacer, M5)", "ea", 2.5, "4 eccentric + 4 plain spacers")),
    ("spacer_r", ("Motion", "Aluminium spacer 10 OD, 5.2 ID, cut to 29 mm", "ea", 1.0, "or stack 6 mm spacers")),
    ("nema17", ("Motion", "NEMA 17, 48 mm, 0.45 N.m, 5 mm shaft", "ea", 14.0, "R and Z")),
    ("gt2_pulley_6", ("Motion", "GT2 20 T pulley, 6 mm belt, 5 mm bore", "ea", 3.0, "")),
    ("gt2_idler_6", ("Motion", "GT2 smooth idler 6 mm belt, 5 mm bore", "ea", 3.0, "")),
    ("gt2_belt_6_open", ("Motion", "GT2 6 mm open belt", "m", 3.0, "about 0.9 m needed, buy 2 m")),
    ("tr8_screw", ("Motion", "TR8x2 lead screw 1500 mm, single start", "ea", 26.0, "cut to 1310; self-locking; TR8x8 is not")),
    ("tr8_nut", ("Motion", "TR8x2 POM anti-backlash nut", "ea", 6.0, "")),
    ("coupler", ("Motion", "Flexible coupler 5 to 8 mm, D19 x L25", "ea", 3.0, "")),
    ("b608", ("Motion", "608-2RS bearing", "ea", 1.0, "")),
    ("drag_chain", ("Electronics", "Mini drag chain 7 x 7, 2 m (R and Z)", "ea", 12.0, "")),
    ("cf_tube", ("Boom", "Carbon fibre tube 12 OD x 10 ID x 500 (cut to 280)", "ea", 12.0, "")),
    ("switch", ("Electronics", "KW12 roller micro switch", "ea", 2.0, "PHI, R, Z home")),
    ("enclosure", ("Electronics", "ABS enclosure 400 x 250 x 90", "ea", 30.0, "on the -X cross arm, under the arm sweep; supplies and CL57T inside")),
    ("estop", ("Electronics", "E-stop mushroom switch, latching", "ea", 12.0, "")),
    ("psu24", ("Electronics", "24 V 150 W supply (Mean Well LRS-150-24)", "ea", 25.0, "")),
    ("ply_hub_disc", ("Plywood", "Hub disc 400.35 dia, 18 mm birch ply", "ea", 0.0, "from the panel below")),
])

EXTRAS = [
    ("Sensing", "USB to TTL serial adapter (CP2102 or CH340), 3.3 V", "ea", 1, 6.0, "laser module to the PC; cable runs in the R tray and Z drag chain"),
    ("Plywood", "18 mm birch plywood, 2 x 2 ft project panel", "ea", 1, 20.0, "hub disc only, DXF in out/dxf"),
    ("Electronics", "grblHAL motion board with 2+ TMC2209 drivers (e.g. BTT SKR Pro class)", "ea", 1, 60.0, "or custom Arduino, still open"),
    ("Electronics", "Wiring, connectors, cable glands", "lot", 1, 25.0, ""),
    ("Fasteners", "M5 and M8 button heads, T-nuts (slot 6 and slot 8), washers, M3 for motors", "kit", 1, 45.0, "about 40 M8 and 90 M5 with T-nuts, plus M3 for motors"),
    ("Boom", "Foam collar and TPU sleeve for the mic", "lot", 1, 5.0, ""),
    ("Printed", "PETG filament", "kg", 1, 20.0, "printed parts list below"),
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
