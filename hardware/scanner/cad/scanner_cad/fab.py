"""Fabrication drawings for the flat parts: one sheet per part with the
outline, every hole numbered, ordinate dimensions from the part centre and
a hole table with the shop callout. Also writes FAB.md (the same tables)
and DXF cut files. All from holes.py, the same specs the 3D model uses."""
import math
import os
import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

from .holes import FlatPart, CSK_HEAD

BG, INK, BLUE, ORANGE, GREY = "#14171a", "#d8dde2", "#049AE5", "#E67A00", "#8a939b"
KIND_COL = {"tap": ORANGE, "thru": BLUE, "csk": "#5cb85c", "cbore": "#c678dd", "bore": INK, "pocket": "#e0c050"}


def _groups(part):
    """Group identical holes so the table says '4 x M8 clearance'."""
    g = {}
    for i, h in enumerate(part.holes):
        key = (h.callout(part.t), h.note)
        g.setdefault(key, []).append((i + 1, h))
    return g


def sheet(part: FlatPart, path, outline_xy=None):
    fig = plt.figure(figsize=(17, 11), facecolor=BG)
    fig.text(0.012, 0.975, "SpinScan Scanner", color=BLUE, fontsize=13, weight="bold", va="top")
    fig.text(0.012, 0.948, f"{part.name}  ({part.key})", color=INK, fontsize=12, va="top")
    fig.text(0.988, 0.975, f"{part.material}, {part.t:g} mm thick, qty {part.qty}", color=INK, fontsize=10, ha="right", va="top")
    fig.text(0.988, 0.952, "mm. Origin at the part centre (scanner axis for round parts). View from above as installed.",
             color=GREY, fontsize=8, ha="right", va="top")
    ax = fig.add_axes([0.02, 0.06, 0.56, 0.84])
    ax.set_facecolor(BG)
    ax.set_aspect("equal")
    ax.axis("off")
    o = part.outline
    if o[0] == "rect":
        w, h = o[1], o[2]
        ax.add_patch(Rectangle((-w / 2, -h / 2), w, h, fc="#1d2226", ec=INK, lw=1.4))
        ext = max(w, h) / 2
    elif o[0] == "circle":
        ax.add_patch(Circle((0, 0), o[1] / 2, fc="#1d2226", ec=INK, lw=1.4))
        ext = o[1] / 2
        w = h = o[1]
    elif o[0] == "box":
        x0, y0, x1, y1 = o[1:5]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#1d2226", ec=INK, lw=1.4))
        ext = max(abs(x0), abs(x1), abs(y0), abs(y1))
        w, h = x1 - x0, y1 - y0
    else:
        xs, ys = outline_xy
        ax.fill(xs, ys, fc="#1d2226", ec=INK, lw=1.4)
        ext = max(max(map(abs, xs)), max(map(abs, ys)))
        w = max(xs) - min(xs); h = max(ys) - min(ys)
    for s in part.slots:
        ln = math.hypot(s.x1 - s.x0, s.y1 - s.y0) or 1.0
        a = math.atan2(s.y1 - s.y0, s.x1 - s.x0)
        pts = [(s.x1 + s.width / 2 * math.cos(a + t), s.y1 + s.width / 2 * math.sin(a + t))
               for t in [math.radians(v) for v in range(-90, 91, 10)]]
        pts += [(s.x0 + s.width / 2 * math.cos(a + t), s.y0 + s.width / 2 * math.sin(a + t))
                for t in [math.radians(v) for v in range(90, 271, 10)]]
        ax.fill(*zip(*pts), fc=BG, ec=BLUE, lw=1.2)
    for g in part.grooves:
        ln = math.hypot(g.x1 - g.x0, g.y1 - g.y0) or 1.0
        ux, uy = (g.x1 - g.x0) / ln, (g.y1 - g.y0) / ln
        nx, ny = -uy * g.width / 2, ux * g.width / 2
        pts = [(g.x0 + nx, g.y0 + ny), (g.x1 + nx, g.y1 + ny), (g.x1 - nx, g.y1 - ny), (g.x0 - nx, g.y0 - ny)]
        poly = ax.fill(*zip(*pts), fc="none", ec=ORANGE, lw=1.0, ls="--" if g.side == "bottom" else "-",
                       hatch="//" if g.side == "top" else None)[0]
        if o[0] == "circle":
            poly.set_clip_path(Circle((0, 0), o[1] / 2, transform=ax.transData))
    ax.axhline(0, color=GREY, lw=0.5, ls="-.")
    ax.axvline(0, color=GREY, lw=0.5, ls="-.")
    for i, hl in enumerate(part.holes):
        col = KIND_COL.get(hl.kind, INK)
        ax.add_patch(Circle((hl.x, hl.y), hl.drill / 2, fc=BG, ec=col, lw=1.2))
        if hl.kind == "csk":
            ax.add_patch(Circle((hl.x, hl.y), CSK_HEAD[hl.size] / 2, fc="none", ec=col, lw=0.8, ls="--"))
        if hl.kind == "cbore" or hl.kind == "pocket":
            ax.add_patch(Circle((hl.x, hl.y), (hl.cb_dia or hl.dia) / 2, fc="none", ec=col, lw=0.8, ls="--"))
        r = max(hl.drill, hl.cb_dia, hl.dia) / 2
        ax.text(hl.x + r + 2, hl.y + r + 2, str(i + 1), color=col, fontsize=8, weight="bold")
    # ordinate dimensions: distinct x along the bottom edge, distinct y along the left edge
    xs = sorted({round(hl.x, 1) for hl in part.holes})
    ys = sorted({round(hl.y, 1) for hl in part.holes})
    yb, xl = -ext - 0.08 * ext, -ext - 0.08 * ext
    for k, x in enumerate(xs):
        ax.plot([x, x], [yb, yb + 0.03 * ext], color=ORANGE, lw=0.8)
        ax.text(x, yb - 0.02 * ext - (0.045 * ext if k % 2 else 0), f"{x:g}", color=ORANGE, fontsize=7, ha="center", va="top")
    for k, y in enumerate(ys):
        ax.plot([xl, xl + 0.03 * ext], [y, y], color=ORANGE, lw=0.8)
        ax.text(xl - 0.02 * ext - (0.09 * ext if k % 2 else 0), y, f"{y:g}", color=ORANGE, fontsize=7, ha="right", va="center")
    ax.text(0, ext + 0.06 * ext, (f"{w:.0f} x {h:.0f}" if o[0] != "circle" else f"{o[1]:g} dia") + f"  x  {part.t:g} thick",
            color=INK, fontsize=10, ha="center")
    ax.set_xlim(-ext * 1.35, ext * 1.15)
    ax.set_ylim(-ext * 1.3, ext * 1.2)
    # hole table
    tx = fig.add_axes([0.60, 0.06, 0.39, 0.84])
    tx.axis("off")
    yy = 0.98
    tx.text(0, yy, "Hole table", color=BLUE, fontsize=11, weight="bold", va="top")
    yy -= 0.04
    for (call, note), items in _groups(part).items():
        nums = ", ".join(str(n) for n, _ in items)
        tx.text(0, yy, f"{len(items)} x  {call}", color=KIND_COL.get(items[0][1].kind, INK), fontsize=9, va="top")
        yy -= 0.028
        tx.text(0.03, yy, f"holes {nums}", color=GREY, fontsize=8, va="top")
        yy -= 0.024
        if note:
            tx.text(0.03, yy, note, color=INK, fontsize=8, va="top", wrap=True)
            yy -= 0.03
        yy -= 0.012
    for g in part.grooves:
        tx.text(0, yy, f"groove {g.width:g} wide x {g.depth:g} deep on the {g.side} face", color=ORANGE, fontsize=9, va="top")
        yy -= 0.026
        tx.text(0.03, yy, f"centre line ({g.x0:g}, {g.y0:g}) to ({g.x1:g}, {g.y1:g}), run out past the rim. " + g.note,
                color=INK, fontsize=8, va="top", wrap=True)
        yy -= 0.05
    yy -= 0.02
    tx.text(0, yy, "Make:", color=BLUE, fontsize=10, weight="bold", va="top"); yy -= 0.03
    tx.text(0, yy, part.process, color=INK, fontsize=8.5, va="top", wrap=True); yy -= 0.05
    if part.notes:
        tx.text(0, yy, part.notes, color=INK, fontsize=8.5, va="top", wrap=True)
    tx.text(0, 0.0, "Tolerance: hole positions +/-0.2, outline +/-0.5. Deburr, break edges 0.5.",
            color=GREY, fontsize=8, va="bottom")
    fig.savefig(path, dpi=130, facecolor=BG)
    plt.close(fig)
    return path


def table_md(part: FlatPart):
    o = part.outline
    size = f"{o[1]:g} x {o[2]:g}" if o[0] == "rect" else (f"{o[1]:g} dia" if o[0] == "circle" else "see DXF")
    lines = [f"### {part.name} (`{part.key}`)", "",
             f"{part.material}, {size} x {part.t:g} mm, qty {part.qty}. {part.process}.", ""]
    if part.notes:
        lines += [part.notes, ""]
    lines += ["| # | X | Y | Callout | What fixes here |", "|---|---|---|---|---|"]
    for i, h in enumerate(part.holes):
        lines.append(f"| {i + 1} | {h.x:.1f} | {h.y:.1f} | {h.callout(part.t)} | {h.note} |")
    for s in part.slots:
        lines.append(f"| slot | {s.x0:.1f} to {s.x1:.1f} | {s.y0:.1f} to {s.y1:.1f} | {s.width:g} wide slot | {s.note} |")
    for g in part.grooves:
        lines.append(f"| groove | {g.x0:.1f} to {g.x1:.1f} | {g.y0:.1f} to {g.y1:.1f} | {g.width:g} wide x {g.depth:g} deep, "
                     f"{g.side} face | {g.note} |")
    return "\n".join(lines) + "\n"


def dxf(part: FlatPart, path, outline_xy=None):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, col in (("CUT", 1), ("DRILL_TAP", 6), ("DRILL_THRU", 5), ("ENGRAVE", 2)):
        doc.layers.add(name, color=col)
    msp = doc.modelspace()
    o = part.outline
    if o[0] == "rect":
        w, h = o[1], o[2]
        msp.add_lwpolyline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], close=True,
                           dxfattribs={"layer": "CUT"})
    elif o[0] == "circle":
        msp.add_circle((0, 0), o[1] / 2, dxfattribs={"layer": "CUT"})
    elif o[0] == "box":
        x0, y0, x1, y1 = o[1:5]
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "CUT"})
    elif outline_xy:
        msp.add_lwpolyline(list(zip(*outline_xy)), close=True, dxfattribs={"layer": "CUT"})
    for h in part.holes:
        if h.kind == "pocket":
            msp.add_circle((h.x, h.y), h.dia / 2, dxfattribs={"layer": "ENGRAVE"})
            continue
        # tapped holes: cut at tap drill size, on their own layer so the shop can drill/tap instead
        lay = "DRILL_TAP" if h.kind == "tap" else ("CUT" if h.drill >= 20 else "DRILL_THRU")
        msp.add_circle((h.x, h.y), h.drill / 2, dxfattribs={"layer": lay})
    for s in part.slots:
        ln = math.hypot(s.x1 - s.x0, s.y1 - s.y0)
        ux, uy = (s.x1 - s.x0) / ln, (s.y1 - s.y0) / ln
        nx, ny = -uy * s.width / 2, ux * s.width / 2
        msp.add_line((s.x0 + nx, s.y0 + ny), (s.x1 + nx, s.y1 + ny), dxfattribs={"layer": "CUT"})
        msp.add_line((s.x0 - nx, s.y0 - ny), (s.x1 - nx, s.y1 - ny), dxfattribs={"layer": "CUT"})
        a = math.degrees(math.atan2(uy, ux))
        msp.add_arc((s.x1, s.y1), s.width / 2, a - 90, a + 90, dxfattribs={"layer": "CUT"})
        msp.add_arc((s.x0, s.y0), s.width / 2, a + 90, a + 270, dxfattribs={"layer": "CUT"})
    for g in part.grooves:
        ln = math.hypot(g.x1 - g.x0, g.y1 - g.y0)
        ux, uy = (g.x1 - g.x0) / ln, (g.y1 - g.y0) / ln
        nx, ny = -uy * g.width / 2, ux * g.width / 2
        for sgn in (1, -1):
            msp.add_line((g.x0 + sgn * nx, g.y0 + sgn * ny), (g.x1 + sgn * nx, g.y1 + sgn * ny), dxfattribs={"layer": "ENGRAVE"})
    msp.add_text(f"{part.name} {part.t:g} {part.material}", dxfattribs={"layer": "ENGRAVE", "height": 5}).set_placement((0, 0))
    doc.saveas(path)
    return path


def write_all(parts, out_dir, md_path, outlines=None):
    outlines = outlines or {}
    os.makedirs(out_dir, exist_ok=True)
    md = ["# SpinScan Scanner: flat parts, holes and taps", "",
          "Generated by `cad/build.py` from `scanner_cad/holes.py` (the same specs the 3D model is built from). "
          "Each part has a drawing in `drawings/fab/` and a DXF in `dxf/fab/`. In the DXFs, tapped holes are on layer "
          "DRILL_TAP at tap-drill size and clearance holes on DRILL_THRU, so a laser/waterjet shop can cut them or "
          "you can drill them from a centre punch.", "",
          "Tap drills (ISO coarse): M3 2.5, M4 3.3, M5 4.2, M6 5.0, M8 6.8, M10 8.5. Clearance: M3 3.4, M4 4.5, "
          "M5 5.5, M6 6.6, M8 9.0, M10 11.0.", ""]
    files = []
    for p in parts:
        files.append(sheet(p, os.path.join(out_dir, f"{p.key}.png"), outlines.get(p.key)))
        md.append(table_md(p))
    with open(md_path, "w") as f:
        f.write("\n".join(md))
    return files


def model_outline(shape, z, n=720):
    """Outer boundary of a CadQuery solid cut at height z, as (xs, ys)."""
    import cadquery as cq
    sec = shape.section(z) if hasattr(shape, "section") else cq.Workplane().add(shape).section(z)
    faces = sec.faces().vals()
    wire = max(faces, key=lambda f: f.Area()).outerWire()
    pts = wire.discretize(n) if hasattr(wire, "discretize") else [wire.positionAt(i / n) for i in range(n)]
    return [p.x for p in pts], [p.y for p in pts]
