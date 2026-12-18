"""DXF files for the CNC/laser/router parts: plywood hub disc and plates."""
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
    """Hub disc and speaker seat nested on one 610 x 610 (2 x 2 ft) 18 mm
    birch panel. Outlines only: the holes are in dxf/fab/ply_hub_disc.dxf and
    dxf/fab/plate_top.dxf (same origins as the circle centres here)."""
    import math as _m
    doc = _new(); msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (610, 0), (610, 610), (0, 610)], close=True, dxfattribs={"layer": "SHEET"})
    hub_r, seat_r = d.phi.disc_rim_dia / 2, d.column.top_plate_dia / 2
    h = (6 + hub_r, 6 + hub_r)
    s_ = (610 - 6 - seat_r, 610 - 6 - seat_r)
    sm_r = d.column.small_seat_dia / 2
    sm = (610 - 6 - sm_r, 6 + sm_r)
    for (cx, cy), r in ((h, hub_r), (s_, seat_r), (sm, sm_r)):
        msp.add_circle((cx, cy), r, dxfattribs={"layer": "CUT"})
        msp.add_circle((cx, cy), 2.0, dxfattribs={"layer": "ENGRAVE"})      # centre mark for the circle jig
    msp.add_text("HUB DISC (634 GT2 teeth on the rim)", dxfattribs={"layer": "ENGRAVE", "height": 10}).set_placement((h[0] - 120, h[1] - 40))
    msp.add_text("SPEAKER SEAT", dxfattribs={"layer": "ENGRAVE", "height": 10}).set_placement((s_[0] - 50, s_[1] - 40))
    msp.add_text("SMALL SEAT", dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((sm[0] - 35, sm[1] - 30))
    gap = min(_m.hypot(s_[0] - h[0], s_[1] - h[1]) - hub_r - seat_r,
              _m.hypot(sm[0] - h[0], sm[1] - h[1]) - hub_r - sm_r,
              _m.hypot(sm[0] - s_[0], sm[1] - s_[1]) - seat_r - sm_r)
    doc.saveas(path)
    return {"panel": "610 x 610", "hub_disc": 2 * hub_r, "seat": 2 * seat_r, "small_seat": 2 * sm_r,
            "gap_between": round(gap, 1), "fits": gap >= 6}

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
    holes = [(s / 2 + dx, s / 2, 10.5) for dx in (-40, 40)]                          # SHF40, M10
    holes += [(s / 2 + d.column.standoff_r * math.cos(math.radians(90 * k)),
               s / 2 + d.column.standoff_r * math.sin(math.radians(90 * k)), 8.5) for k in range(4)]   # standoffs
    holes += [(s / 2 + dx, s / 2 + dy, 8.5) for dx in (-70, 70) for dy in (-70, 70)]  # T-nuts into the cross
    rect(s, s, x, 0, holes, f"BASE PLATE {s:.0f} x {s:.0f} x 6 STEEL"); x += s + 40
    c = d.column
    msp.add_text("DRIVE PLATE (collar + PHI motor lobe): see drive_plate.dxf", dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((x, -14))
    x += 40
    Rt = c.top_plate_dia / 2
    msp.add_circle((x + Rt, Rt), Rt, dxfattribs={"layer": "CUT"})
    for dx in (-40, 40):
        msp.add_circle((x + Rt + dx, Rt), 10.5 / 2, dxfattribs={"layer": "HOLES"})
    msp.add_text("TOP PLATE 200 DIA x 8 AL, 2 x CSK M10 into the SHF40", dxfattribs={"layer": "ENGRAVE", "height": 8}).set_placement((x, -14))
    x += 2 * Rt + 40
    a = d.arm
    rect(a.root_plate_len, a.width, x, 0, [(a.root_plate_len / 2 + dx, a.width / 2 + dy, 5.5) for dx in (-35, 0, 35) for dy in (-25, 25)],
         f"ARM ROOT PLATE {a.root_plate_len:.0f} x 80 x 8 AL"); x += a.root_plate_len + 40
    h = d.hub
    hp = [(h.upper_plate_x / 2 + sx * h.post_xy, h.upper_plate_y / 2 + sy * h.post_xy, 5.5) for sx in (-1, 1) for sy in (-1, 1)]
    hp += [(h.upper_plate_x / 2, h.upper_plate_y / 2 + sy * h.stay_anchor_y, 6.5) for sy in (-1, 1)]
    hp += [(h.upper_plate_x / 2, h.upper_plate_y / 2, 100.0)]
    hp += [(h.upper_plate_x / 2 + 57.5 * math.cos(math.radians(k * 60 + 30)), h.upper_plate_y / 2 + 57.5 * math.sin(math.radians(k * 60 + 30)), 4.4) for k in range(6)]
    rect(h.upper_plate_x, h.upper_plate_y, x, 0, hp, f"UPPER HUB PLATE {h.upper_plate_x:.0f} x {h.upper_plate_y:.0f} x 6 AL"); x += h.upper_plate_x + 40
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
    for k, lab in enumerate(("Z FRONT PLATE (boom socket M3 x4, laser bracket tap M3 x2)", "Z BACK PLATE (nut block M3 x2)")):
        hs = [(z.plate_w / 2 + sy * 59.7 / 2, z.plate_h / 2 + sz * z.wheel_pitch / 2, 5.2) for sy in (-1, 1) for sz in (-1, 1)]
        if k == 0:
            hs += [(z.plate_w / 2 + dy, z.plate_h / 2 + dz, 3.4) for dy in (-22, 22) for dz in (-12, 12)]
            hs += [(z.plate_w / 2 + dy, z.plate_h / 2 - 31, 2.5) for dy in (-15, 15)]   # laser bracket, tap M3
        else:
            hs += [(z.plate_w / 2 + dy, z.plate_h / 2 - 10, 3.4) for dy in (-10, 10)]
        rect(z.plate_w, z.plate_h, x, 0, hs, lab); x += z.plate_w + 40
    doc.saveas(path)


def drive_plate_dxf(d: Design, path):
    """Exact outline and holes of the drive plate, from the model."""
    import cadquery as cq
    from .assembly import drive_plate
    shape = drive_plate(d)
    cq.exporters.export(shape.section(d.column.collar_t / 2), str(path), "DXF")
