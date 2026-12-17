"""DXF files for the CNC/laser/router parts: plywood sheet nest and plates."""
import math
import ezdxf

from .params import Design


def _new():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, col in (("CUT", 1), ("HOLES", 5), ("POCKET_6MM", 3), ("ENGRAVE", 2), ("SHEET", 8)):
        doc.layers.add(name, color=col)
    return doc


def _arc_poly(msp, ri, ro, a0, a1, ox, oy, rot):
    """Ring segment outline (two arcs and two radial lines), placed with
    the arc centre at (ox, oy) and rotated by rot degrees."""
    def P(r, a):
        a = math.radians(a + rot)
        return (ox + r * math.cos(a), oy + r * math.sin(a))
    msp.add_arc((ox, oy), ro, a0 + rot, a1 + rot, dxfattribs={"layer": "CUT"})
    msp.add_arc((ox, oy), ri, a0 + rot, a1 + rot, dxfattribs={"layer": "CUT"})
    msp.add_line(P(ri, a0), P(ro, a0), dxfattribs={"layer": "CUT"})
    msp.add_line(P(ri, a1), P(ro, a1), dxfattribs={"layer": "CUT"})
    return P


def plywood_sheet(d: Design, path):
    """One 1220 x 2440 sheet: 8 ring segments nested in pairs plus the hub
    disc. Butterfly key pockets (6 mm deep) at each segment end."""
    a = d.arm
    ri, ro = a.tip_wheel_r - a.ring_width / 2, a.tip_wheel_r + a.ring_width / 2
    seg = 360 / a.ring_segments
    doc = _new(); msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (2440, 0), (2440, 1220), (0, 1220)], close=True, dxfattribs={"layer": "SHEET"})
    # segments laid as arcs bulging up, nested by stepping the arc centre
    sag = ro - ri * math.cos(math.radians(seg / 2))
    chord = 2 * ro * math.sin(math.radians(seg / 2))
    pitch_y = (ro - ri) + 25
    placed = 0
    for row in range(4):
        for col in range(2):
            cx = 20 + chord / 2 + col * (chord + 20)
            cy = -ri + 20 + row * pitch_y + (ro - ri * math.cos(math.radians(seg / 2)) - (ro - ri)) * 0
            cy = 20 - ri * math.cos(math.radians(seg / 2)) + row * pitch_y
            P = _arc_poly(msp, ri, ro, 90 - seg / 2, 90 + seg / 2, cx, cy, 0)
            for aa in (90 - seg / 2, 90 + seg / 2):
                # butterfly key half-pocket centred on the joint line
                r0 = a.tip_wheel_r
                x0, y0 = P(r0, aa)
                msp.add_circle((x0, y0), 3, dxfattribs={"layer": "POCKET_6MM"})
            msp.add_text(f"RING {placed + 1}", dxfattribs={"layer": "ENGRAVE", "height": 20}).set_placement((cx - 50, cy + a.tip_wheel_r))
            placed += 1
    # check the nest fits
    top = 20 - ri * math.cos(math.radians(seg / 2)) + 3 * pitch_y + ro
    hub_r = d.phi.disc_rim_dia / 2
    hx, hy = 2440 - 20 - hub_r, 1220 - 20 - hub_r
    msp.add_circle((hx, hy), hub_r, dxfattribs={"layer": "CUT"})
    msp.add_circle((hx, hy), d.phi.disc_hole / 2, dxfattribs={"layer": "CUT"})
    for k in range(6):   # arm bolts, M5, along the arm footprint
        msp.add_circle((hx + 90 + (k // 2) * 35, hy + (-25 if k % 2 else 25)), 2.75, dxfattribs={"layer": "HOLES"})
    for k in range(8):   # lazy susan top ring screws
        an = math.radians(k * 45 + 22.5)
        msp.add_circle((hx + 140 * math.cos(an), hy + 140 * math.sin(an)), 2.2, dxfattribs={"layer": "HOLES"})
    msp.add_text("HUB DISC 400.35 (634 GT2 teeth on the rim)", dxfattribs={"layer": "ENGRAVE", "height": 12}).set_placement((hx - 150, hy - 60))
    doc.saveas(path)
    return {"segments": placed, "nest_height": top, "chord": chord, "sagitta": sag,
            "fits": top < 1220 - 10 and 2 * (chord + 20) + 20 < 2440 - (2 * hub_r + 40)}


def plates(d: Design, path):
    """All metal plates on one drawing, each with its outline and holes."""
    doc = _new(); msp = doc.modelspace()
    x = 0

    def rect(w, h, ox, oy, holes=(), label=""):
        msp.add_lwpolyline([(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)], close=True, dxfattribs={"layer": "CUT"})
        for hx, hy, dia in holes:
            msp.add_circle((ox + hx, oy + hy), dia / 2, dxfattribs={"layer": "HOLES"})
        msp.add_text(label, dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((ox, oy - 14))

    b = d.base
    s = b.plate_size
    holes = [(s / 2 + dx, s / 2 + dy, 8.5) for dx in (-30, 30) for dy in (-30, 30)]
    holes += [(20, 20, 8.5), (s - 20, 20, 8.5), (20, s - 20, 8.5), (s - 20, s - 20, 8.5)]
    rect(s, s, x, 0, holes, f"BASE PLATE {s:.0f} x {s:.0f} x 6 STEEL"); x += s + 40
    c = d.column
    R = c.collar_dia / 2
    msp.add_circle((x + R, R), R, dxfattribs={"layer": "CUT"})
    msp.add_lwpolyline([(x + R - 40.5, R - 40.5), (x + R + 40.5, R - 40.5), (x + R + 40.5, R + 40.5), (x + R - 40.5, R + 40.5)], close=True, dxfattribs={"layer": "CUT"})
    for k in range(8):
        an = math.radians(k * 45)
        msp.add_circle((x + R + 140 * math.cos(an), R + 140 * math.sin(an)), 2.75, dxfattribs={"layer": "HOLES"})
    msp.add_text("COLLAR PLATE 320 DIA x 6 AL", dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((x, -14))
    x += 2 * R + 40
    A = c.adapter_size
    rect(A, A, x, 0, [(A / 2 + dx, A / 2 + dy, 8.5) for dx in (-20, 20) for dy in (-20, 20)]
         + [(A / 2 + dx, A / 2 + dy, 8.5) for dx in (-45, 45) for dy in (0,)], "ADAPTER 120 x 120 x 8 AL"); x += A + 40
    Rt = c.top_plate_dia / 2
    msp.add_circle((x + Rt, Rt), Rt, dxfattribs={"layer": "CUT"})
    for k in range(4):
        an = math.radians(k * 90 + 45)
        msp.add_circle((x + Rt + 30 * math.cos(an), Rt + 30 * math.sin(an)), 8.5 / 2, dxfattribs={"layer": "HOLES"})
    msp.add_text("TOP PLATE 200 DIA x 8 AL, CSK M8", dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((x, -14))
    x += 2 * Rt + 40
    a = d.arm
    rect(a.root_plate_len, a.width, x, 0, [(a.root_plate_len / 2 + dx, a.width / 2 + dy, 5.5) for dx in (-35, 0, 35) for dy in (-25, 25)],
         f"ARM ROOT PLATE {a.root_plate_len:.0f} x 80 x 8 AL"); x += a.root_plate_len + 40
    r = d.r
    holes = [(r.plate_len / 2 + sx * r.wheel_pitch / 2, r.plate_w / 2 + sy * (d.arm.width + 19.7) / 2, 5.2) for sx in (-1, 1) for sy in (-1, 1)]
    mx = r.plate_len / 2 + r.motor_offset
    holes += [(mx, r.plate_w / 2, 23.0)] + [(mx + dx, r.plate_w / 2 + dy, 3.4) for dx in (-15.5, 15.5) for dy in (-15.5, 15.5)]
    px = r.plate_len / 2 + r.mast_offset
    holes += [(px + dx, r.plate_w / 2 + dy, 5.5) for dx in (-25, 25) for dy in (-10, 10)]
    holes += [(px, r.plate_w / 2 + dy, 5.5) for dy in (-70, 70)] + [(r.plate_len - 30, r.plate_w / 2, 5.5)]
    holes += [(r.plate_len - 30 + dx, r.plate_w / 2, 5.5) for dx in (-13, 13)]
    holes += [(mx + dx, r.plate_w / 2 - 12 + 9.7, 5.2) for dx in (-18, 18)]
    rect(r.plate_len, r.plate_w, x, 0, holes, "R CARRIAGE 220 x 180 x 6 AL"); x += r.plate_len + 40
    for k in range(2):
        rect(120, 20, x, k * 40, [(60 + sx * 40, 10, 5.2) for sx in (-1, 1)], "R LOWER STRIP x2" if k == 0 else "")
    x += 160
    z = d.z
    for k, lab in enumerate(("Z FRONT PLATE (boom socket M3 x4)", "Z BACK PLATE (nut block M3 x2)")):
        hs = [(z.plate_w / 2 + sy * 59.7 / 2, z.plate_h / 2 + sz * z.wheel_pitch / 2, 5.2) for sy in (-1, 1) for sz in (-1, 1)]
        if k == 0:
            hs += [(z.plate_w / 2 + dy, z.plate_h / 2 + dz, 3.4) for dy in (-22, 22) for dz in (-12, 12)]
        else:
            hs += [(z.plate_w / 2 + dy, z.plate_h / 2 - 10, 3.4) for dy in (-10, 10)]
        rect(z.plate_w, z.plate_h, x, 0, hs, lab); x += z.plate_w + 40
    doc.saveas(path)
