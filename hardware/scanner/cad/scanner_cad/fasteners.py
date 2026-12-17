"""Fastener schedule: every screw, nut, T-nut and washer, where it goes and
why that length. Writes FASTENERS.md with the per-joint list and a
shopping summary by size.

Screw types: SHCS = socket head cap screw (ISO 4762), BHCS = button head
(ISO 7380), FHCS = flat head countersunk (ISO 10642), SSS = set screw
(ISO 4026). All metric coarse, class 8.8 or A2 stainless. T-nuts: drop-in
(spring-ball) T-nuts for the slot named.
"""
from collections import Counter

from .params import Design
from .holes import arm_root_holes


def schedule(d: Design):
    c, a, r, z, h = d.column, d.arm, d.r, d.z, d.hub
    zr_len = d.mast_top - 32 - z.rail_bottom
    n_rail_r = int((r.rail_len - 20) // 60) + 1
    n_rail_z = int((zr_len - 20) // 60) + 1
    S = []   # (group, where, qty, screw, extras, stack-up / note)

    def add(g, where, qty, screw, extras="", note=""):
        S.append((g, where, qty, screw, extras, note))

    # ---------------- stand
    add("Stand", "Base plate to the 4080 cross", 8, "M8 x 16 BHCS", "M8 washer, slot-8 M8 T-nut", "6 plate + 10 into the T-nut")
    add("Stand", "Standoff studs, base plate into the cross", 4, "M8 x 30 SSS (stud)", "slot-8 M8 T-nut",
        "threads 10 into the T-nut, 6 through the plate, 14 into the standoff")
    add("Stand", "Drive plate onto the standoffs", 4, "M8 x 16 FHCS", "", "flush: the disc runs 8 mm above")
    add("Stand", "SHF40 base flange to base plate (tapped M10)", 2, "M10 x 20 SHCS", "M10 washer", "16 flange + 4 thread (plate is 6)")
    add("Stand", "SHF40 drive flange, from below into the tapped drive plate", 2, "M10 x 20 SHCS", "M10 washer", "16 flange + 4; tip stays below the plate top")
    add("Stand", "SHF40 seat flange, from below into tee nuts in the plywood seat", 2, "M10 x 30 SHCS", "M10 washer, M10 tee nut", "16 flange + 14 into the tee nut; tip stays below the seat top")
    add("Stand", "Levelling feet into the cross bottom slots", 4, "M8 levelling foot (stud 30+, bought)", "slot-8 M8 T-nut, M8 jam nut", "stud threads 10 into the T-nut")
    add("Stand", "Ballast plates on the cross arms", 3, "M8 x 50 SHCS", "2 x M8 fender washer 32 OD, slot-8 M8 T-nut", "28 plate + washers + T-nut")
    add("Stand", "Electronics enclosure to the -X cross arm", 4, "M5 x 12 BHCS", "M5 washer, slot-8 M5 T-nut", "")
    add("Stand", "Frame earth stud on the base plate", 1, "M5 x 16 SHCS", "2 x M5 nut, star washer, ring lug", "drill and tap M5 near a corner")
    # ---------------- hub
    add("Hub", "Lower bearing housing flange through the disc", 6, "M4 x 25 SHCS", "M4 tee nut (pressed into the disc underside)", "5 flange + 18 disc")
    add("Hub", "Upper bearing housing to the upper hub plate", 6, "M4 x 12 SHCS", "M4 washer, M4 nyloc", "5 flange + 6 plate")
    add("Hub", "Hub posts, from under the disc through the root plate", 4, "M5 x 40 BHCS", "",
        f"18 disc (3.5 cbore) + {a.root_plate_t:.0f} root + 12 into the tapped 2020 end")
    add("Hub", "Hub posts to the upper hub plate", 4, "M5 x 16 BHCS", "M5 washer", "6 plate + 10 into the tapped 2020 end")
    add("Hub", "Arm onto the root plate and disc", len(arm_root_holes(d)), "M6 x 35 BHCS", "slot-8 M6 T-nut",
        f"18 disc (4 cbore) + {a.root_plate_t:.0f} root + T-nut")
    add("Hub", "Root plate tie to the disc", 2, "M5 x 35 BHCS", "M5 washer, M5 nyloc", "18 + 10 + nut")
    add("Hub", "Stay eye bolts in the upper hub plate", 2, "M6 eye bolt", "M6 washer, M6 nyloc", "")
    add("Hub", "Tip outrigger (2020) under the arm", 2, "M5 x 30 SHCS", "slot-8 M5 T-nut", "drill 5.5 through the 2020 at y = +/-20")
    add("Hub", "Turnbuckle hooks at the outrigger ends", 2, "M5 eye bolt", "(threads into the tapped 2020 end)", "tap both outrigger ends M5")
    add("Hub", "Wire rope ends", 4, "wire rope clip 5/32 in (2 per end)", "thimble 5/32 in", "4 ends x 2 clips = 8 clips, 4 thimbles")
    # ---------------- PHI drive
    add("PHI", "NEMA 23 under the drive plate, through the tension bar", 4, "M5 x 25 SHCS", "M5 washer, M5 nyloc",
        "8 bar + 6 plate + motor flange + nut")
    add("PHI", "Tension block to the drive plate", 2, "M5 x 25 SHCS", "M5 washer, M5 nyloc", "14 block + 6 plate + nut")
    add("PHI", "Belt tension screw", 1, "M5 x 40 SHCS", "M5 nut in the bar pocket", "")
    add("PHI", "Hall sensor holder to the drive plate (tapped M3)", 2, "M3 x 8 SHCS", "", "")
    add("PHI", "Hall sensor board to its holder", 1, "M3 x 8 SHCS", "M3 nut", "")
    # ---------------- R axis
    add("R axis", "R rail to the arm top slot", n_rail_r, "M4 x 12 SHCS", "slot-8 M4 T-nut", f"holes at 60 pitch on a {r.rail_len:.0f} rail")
    add("R axis", "R blocks to the carriage plate", 8, "M4 x 10 FHCS", "", "flush; blocks have M4 threads 6 deep")
    add("R axis", "R motor to the carriage plate", 4, "M3 x 10 SHCS", "", "6 plate + 4 into the motor")
    add("R axis", "R idlers", 2, "M5 x 30 SHCS", "2 x M5 washer, M5 nyloc", "idler hangs below the plate")
    add("R axis", "R belt end clamps to the arm", 4, "M5 x 30 SHCS", "slot-8 M5 T-nut", "head sits in the clamp counterbore")
    add("R axis", "Mast foot brackets, plate side (tapped M6)", 4, "M6 x 12 SHCS", "M6 washer", "")
    add("R axis", "Mast foot brackets, mast side", 4, "M6 x 12 SHCS", "M6 washer, slot-8 M6 T-nut", "")
    add("R axis", "Brace ends to the carriage plate (tapped M5)", 6, "M5 x 12 SHCS", "", "")
    add("R axis", "Brace ends to the mast", 6, "M5 x 12 SHCS", "slot-8 M5 T-nut", "")
    add("R axis", "Brace pivot pins through the 2020 ends", 6, "M5 x 30 SHCS", "M5 nyloc", "")
    add("R axis", "Cable tray brackets to the arm side slot", 6, "M5 x 10 BHCS", "slot-8 M5 T-nut", "")
    add("R axis", "Home switch mounts (R and Z) to slots", 2, "M5 x 10 BHCS", "slot-8 M5 T-nut", "")
    add("R axis", "KW12 switches to their mounts", 4, "M2.5 x 12 SHCS", "M2.5 nut", "")
    # ---------------- Z axis
    add("Z axis", "Z rail to the mast's outer slot", n_rail_z, "M4 x 12 SHCS", "slot-8 M4 T-nut", f"rail {zr_len:.0f} long, 60 pitch")
    add("Z axis", "Z blocks to the back plate", 8, "M4 x 10 FHCS", "", "flush on the outer face")
    add("Z axis", "Tie rods, front plate to back plate", 4, "M5 x 90 SHCS", "2 x M5 washer, M5 nyloc, 71 mm spacer",
        "6 + 71 + 6 + washers + nut")
    add("Z axis", "Nut block to the back plate", 2, "M3 x 25 SHCS", "M3 nut", "")
    add("Z axis", "Anti-backlash nut flange to the nut block", 4, "M3 x 12 SHCS", "", "thread-forms into the 3.0 printed holes")
    add("Z axis", "Z motor to its printed mount", 4, "M3 x 10 SHCS", "", "")
    add("Z axis", "Z motor mount to the mast", 2, "M5 x 10 BHCS", "slot-8 M5 T-nut", "")
    add("Z axis", "Top bearing block into the mast top", 1, "M8 x 20 SHCS", "M8 washer", "mast top end tapped M8")
    add("Z axis", "Boom socket to the front plate (tapped M3)", 4, "M3 x 10 SHCS", "", "")
    add("Z axis", "Boom clamp screw across the socket slit", 1, "M3 x 20 SHCS", "M3 nut", "")
    add("Z axis", "Laser bracket to the front plate (tapped M3)", 2, "M3 x 8 SHCS", "", "")
    add("Z axis", "Drag chain end brackets", 4, "M4 x 10 BHCS", "slot-8 M4 T-nut", "")
    return S


def summary(S):
    screws, extras = Counter(), Counter()
    for g, where, q, screw, ex, note in S:
        screws[screw] += q
        for part in [p.strip() for p in ex.split(",") if p.strip() and not p.strip().startswith("(")]:
            n = 1
            if part[:2].isdigit() or part[0].isdigit():
                k, _, rest = part.partition(" x ")
                if k.isdigit():
                    n, part = int(k), rest
            extras[part] += q * n
    return screws, extras


def write(d: Design, path):
    S = schedule(d)
    screws, extras = summary(S)
    L = ["# SpinScan Scanner: fastener schedule", "",
         "Generated by `cad/build.py` from `scanner_cad/fasteners.py`. Metric coarse thread, class 8.8 black oxide or A2 "
         "stainless. SHCS socket head cap, BHCS button head, FHCS flat head countersunk, SSS set screw. Buy about 10 % "
         "spare of the small sizes; T-nuts are drop-in (spring-ball) types for an 8 mm slot unless noted.", "",
         "## Shopping summary", "", "| Item | Qty |", "|---|---|"]
    for k in sorted(screws, key=lambda s: (s.split()[0], s)):
        L.append(f"| {k} | {screws[k]} |")
    for k in sorted(extras):
        L.append(f"| {k} | {extras[k]} |")
    L += ["", "## By joint", "", "| Group | Where | Qty | Screw | With | Length check |", "|---|---|---|---|---|---|"]
    for g, where, q, screw, ex, note in S:
        L.append(f"| {g} | {where} | {q} | {screw} | {ex} | {note} |")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    return sum(screws.values())
