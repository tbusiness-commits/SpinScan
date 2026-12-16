"""Writing results: one FRD file per angle (with phase), the spinorama curves, and a summary.

Presets name the per-angle files the way the receiving program sorts them:
- "vituixcad": VituixCAD's documented pattern (Name_hor_deg+010.frd). Speaker Design Suite reads the same.
- "rew": SpinScan's REW names (NameH+10.frd), for people who load them back into REW.
Every file has frequency, SPL and phase. Phase is relative to one time zero for the whole set (the
direct sound on axis), so programs that sum drivers off axis get the right timing between angles.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from spinscan import __version__
from spinscan.core.angles import Point, rew_name, vituixcad_name
from spinscan.curve_files import write_curve_file
from spinscan.curves import SPL, Curve
from spinscan.measure.process import Processed

PRESETS = {
    "vituixcad": "VituixCAD and Speaker Design Suite (Name_hor_deg+010.frd)",
    "rew": "REW names (NameH+10.frd)",
}


def file_name(preset: str, base: str, point: Point) -> str:
    if preset == "vituixcad":
        return vituixcad_name(base, point, ".frd")
    if preset == "rew":
        return rew_name(base, point) + ".frd"
    raise ValueError(f"Unknown export preset {preset!r}.")


def export_angles(result: Processed, folder: str | Path, base: str, preset: str = "vituixcad") -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for point in sorted(result.responses, key=lambda p: (p.plane, p.angle)):
        curve = Curve(f"{base} {point.plane} {point.angle:+d}", SPL, result.freq, result.db(point),
                      result.phase_deg(point))
        path = folder / file_name(preset, base, point)
        write_curve_file(curve, path, note=f"{point.plane} {point.angle:+d} deg, time zero = direct sound on axis")
        paths.append(path)
    return paths


def export_spinorama(result: Processed, path: str | Path) -> Path:
    """The CTA-2034-A curves as one CSV table (frequency, then one column per curve)."""
    path = Path(path)
    curves = result.spin.curves() if result.spin else {}
    names = list(curves)
    lines = ["Frequency (Hz)," + ",".join(names)]
    for i, f in enumerate(result.freq):
        lines.append(f"{f:.6g}," + ",".join(f"{curves[n][i]:.4f}" for n in names))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def summary(result: Processed, base: str) -> dict:
    s = result.score
    return {
        "app": "SpinScan",
        "version": __version__,
        "name": base,
        "angles": sorted(p.key for p in result.responses),
        "time_zero_ms": round(result.arrival * 1000, 4),
        "gate_ms": round(result.gate.length * 1000, 3),
        "trusted_from_hz": round(result.gate.lowest_valid, 1),
        "level_offset_db": round(result.level_offset_db, 3),
        "merge": None if result.merge is None else {
            "transition_hz": round(result.merge.transition, 1),
            "level_db": round(result.merge.level_offset_db, 3),
            "delay_ms": round(result.merge.delay * 1000, 4),
            "fit_error_db": round(result.merge.overlap_error_db, 3),
        },
        "score": None if s is None else {
            "preference": round(s.pref, 2),
            "preference_with_sub": round(s.pref_with_sub, 2),
            "nbd_on": round(s.nbd_on, 3),
            "nbd_pir": round(s.nbd_pir, 3),
            "lfx_hz": round(float(s.lfx_hz), 1) if np.isfinite(s.lfx_hz) else None,
            "sm_pir": round(s.sm_pir, 3),
        },
        "notes": list(result.notes),
    }


def export_all(result: Processed, folder: str | Path, base: str, preset: str = "vituixcad") -> list[Path]:
    folder = Path(folder)
    paths = export_angles(result, folder / "angles", base, preset)
    if result.spin is not None:
        paths.append(export_spinorama(result, folder / f"{base}_spinorama.csv"))
    p = folder / f"{base}_summary.json"
    p.write_text(json.dumps(summary(result, base), indent=1), encoding="utf-8")
    paths.append(p)
    return paths
