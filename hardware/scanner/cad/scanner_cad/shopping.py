"""Shopping list split by store, from the BOM rows (bom.rows)."""
from .bom import rows

STORES = [("McMaster", "McMaster-Carr"), ("Amazon", "Amazon"), ("Home Depot", "Home Depot / Lowe's"),
          ("Lowe", "Home Depot / Lowe's"), ("StepperOnline", "StepperOnline (or Amazon)"),
          ("DFRobot", "DFRobot (or Amazon)"), ("Rational", "Measurement mic dealer")]

ORDER_NOTES = {
    "McMaster-Carr": "Metric T-slotted framing: choose 40 mm series, 8 mm slot, single or double profile as listed. "
                     "In the cart choose cut to length and add end tapping (M8 in the centre bore at the ends listed). "
                     "Plates: 6061 aluminium and A36 steel, cut to size; ask for +/-0.5 mm on length and width.",
    "Amazon": "Search the item text. Rails: buy the HGR15 pair-or-single listings that include HGH15CA blocks, in the "
              "next length up, and cut. Fasteners: metric assortments plus drop-in T-nuts for 8 mm slot.",
    "Home Depot / Lowe's": "Baltic birch is sold as 2 x 2 ft or 2 x 4 ft project panels. Pick a flat one.",
}


def store_of(note: str):
    n = note or ""
    hits = [(n.find(k), s) for k, s in STORES if k in n]
    return min(hits)[1] if hits else "Make or other"


def write(model, path):
    rs, _ = rows(model)
    by = {}
    for sec, desc, unit, q, price, tot, note in rs:
        by.setdefault(store_of(note), []).append((sec, desc, unit, q, price, tot, note))
    order = ["McMaster-Carr", "Amazon", "Home Depot / Lowe's", "StepperOnline (or Amazon)", "DFRobot (or Amazon)",
             "Measurement mic dealer", "Make or other"]
    L = ["# SpinScan Scanner: shopping list by store", "",
         "Generated from the BOM by `build.py`. Prices are estimates (the store pages can't be read automatically); "
         "check each one when you order. Quantities are what the model uses; extrusion lengths include cut lists.", ""]
    grand = 0.0
    for st in order + sorted(k for k in by if k not in order):
        if st not in by:
            continue
        sub = sum(r[5] for r in by[st])
        grand += sub
        L += [f"## {st} (about ${sub:.0f})", ""]
        if st in ORDER_NOTES:
            L += [ORDER_NOTES[st], ""]
        L += ["| Item | Qty | Unit | Each | Notes |", "|---|---|---|---|---|"]
        for sec, desc, unit, q, price, tot, note in by[st]:
            L.append(f"| {desc} | {q} | {unit} | ${price:.2f} | {note} |")
        L.append("")
    L.append(f"**Everything: about ${grand:.0f}.** Screw sizes and counts are in `FASTENERS.md`.")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    return {k: round(sum(r[5] for r in v)) for k, v in by.items()}
