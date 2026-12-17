"""Writes STEP, STL and GLB files from a Model."""
import os
import re
import cadquery as cq

from .assembly import Model


def _safe(n):
    return re.sub(r"[^A-Za-z0-9_+\-]", "_", n)


Z_CARRIAGE = ("z_plate_", "z_vwheel_", "z_nut_block", "z_antibacklash_nut", "boom_", "mic")
R_CARRIAGE = ("r_carriage_plate", "r_vwheel_", "r_spacer_", "r_lower_strip_", "r_motor", "r_pinion", "r_idler_",
              "r_belt_omega", "tilt_sensor", "mast_", "brace", "z_lead_screw", "z_motor", "z_coupler", "z_top_bearing", "z_608",
              "z_cable_chain", "z_home_switch")


def sub_group(p):
    """Finer grouping of the moving parts, for the interactive preview."""
    if p.group != "moving":
        return p.group
    if p.name.startswith(Z_CARRIAGE):
        return "z_carriage"
    if p.name.startswith(R_CARRIAGE):
        return "r_carriage"
    return "phi_hub"


def to_preview_assembly(model: Model) -> cq.Assembly:
    """fixed / reference / phi_hub > r_carriage > z_carriage, nested so the
    preview can rotate PHI and slide R and Z."""
    top = cq.Assembly(name="spinscan_scanner")
    g = {k: cq.Assembly(name=k) for k in ("fixed", "reference", "phi_hub", "r_carriage", "z_carriage")}
    for p in model.parts:
        g[sub_group(p)].add(p.shape, name=_safe(p.name), loc=p.loc, color=cq.Color(*p.color))
    g["r_carriage"].add(g["z_carriage"], name="z_carriage")
    g["phi_hub"].add(g["r_carriage"], name="r_carriage")
    for k in ("fixed", "reference", "phi_hub"):
        top.add(g[k], name=k)
    return top


def to_assembly(model: Model, groups=("fixed", "moving", "reference")) -> cq.Assembly:
    top = cq.Assembly(name="spinscan_scanner")
    subs = {}
    for g in groups:
        subs[g] = cq.Assembly(name=g)
    for p in model.parts:
        if p.group not in groups:
            continue
        subs[p.group].add(p.shape, name=_safe(p.name), loc=p.loc, color=cq.Color(*p.color))
    for g in groups:
        top.add(subs[g], name=g)
    return top


def export_assembly(model: Model, out_dir, stem="scanner_assembly"):
    os.makedirs(out_dir, exist_ok=True)
    assy = to_assembly(model)
    step = os.path.join(out_dir, f"{stem}.step")
    assy.export(step)
    return step


def export_glb(model: Model, path, tolerance=0.4, angular=0.3):
    assy = to_preview_assembly(model)
    assy.export(path, tolerance=tolerance, angularTolerance=angular)
    return path


def export_parts(model: Model, step_dir, stl_dir):
    """One STEP per unique BOM part (own frame) and STL for printed parts."""
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    seen = {}
    written = []
    for p in model.parts:
        if p.kind == "reference":
            continue
        key = p.bom or _safe(p.name)
        if p.kind == "extrusion":
            key = f"{p.bom}_{int(round(p.length))}mm"
        if key in seen:
            continue
        seen[key] = p
        fn = os.path.join(step_dir, f"{_safe(key)}.step")
        cq.exporters.export(p.shape, fn)
        written.append(fn)
        if p.kind == "printed":
            stl = os.path.join(stl_dir, f"{_safe(key.replace('pr_', ''))}.stl")
            cq.exporters.export(p.shape, stl, tolerance=0.02, angularTolerance=0.1)
            written.append(stl)
    return written
