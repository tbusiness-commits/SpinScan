# SpinScan Scanner hardware

Parametric 3D model of the compact near-field scanning rig (speaker still on a
slim pole, mic on a PHI / R / Z arm, for HALS Studio two-layer scans and the
near-field bass pass). Everything here is generated from one CadQuery model.

| Folder | What |
|---|---|
| `cad/scanner_cad/params.py` | Every dimension. Change it here and rebuild. |
| `cad/scanner_cad/catalog.py` | Bought parts modelled from catalog figures (extrusions, motors, wheels, belts, nuts). |
| `cad/scanner_cad/printed.py` | The printed parts (25 at the last build; `out/PRINTED.md` lists them). |
| `cad/scanner_cad/assembly.py` | Places every part for a given pose (PHI, R, Z). |
| `cad/build.py` | Writes everything in `out/` and the preview model. |
| `out/step/scanner_assembly.step` | Full assembly, named components, grouped fixed / moving / reference. |
| `out/step/parts/` | One STEP per unique part, in its own frame. |
| `out/stl/` | Printed parts. |
| `out/dxf/` | Plywood hub disc (2 x 2 ft panel), drive plate and all other metal plates. |
| `out/BOM.md`, `out/bom.csv` | Bill of materials from the model, with extrusion cut lists and filament. |
| `out/CHECKS.md` | Reach, clearances at scan and near-field poses, PHI sweep, resolution, stiffness. |
| `out/drawings/` | Four drawing sheets and a hero render. |
| `firmware/sway_sensor/` | MicroPython for the RP2040-Zero on the Z carriage: sway sensor stream and laser pass-through. |
| `preview/` | Interactive web viewer (`index.html` + `scanner.glb`). |

## Rebuild

```
python -m venv .venv && . .venv/bin/activate
pip install cadquery matplotlib ezdxf
cd hardware/scanner/cad
python build.py              # add --checks for the clearance report (about 10 min)
```

Drawings render with VTK and need an OpenGL context. On a headless Linux box use
`xvfb-run -a python build.py`.

## Open in Autodesk Fusion

1. In Fusion, Preferences > General > Design: set "Default modeling orientation" to **Z up**
   (the model is Z up, origin on the floor at the scanner axis, PHI 0 along +X).
2. Data panel > Upload > `out/step/scanner_assembly.step`. It opens as an assembly with
   `fixed`, `moving` and `reference` components and one named body per part.
3. Units are millimetres. Each extrusion has its real slot section, so T-nut joints can
   be drawn against it. Swap in vendor STEP files (OpenBuilds, Misumi, StepperOnline)
   where you want full detail.
4. For printed parts you want to edit, upload the single part from `out/step/parts/`
   (STEP keeps exact geometry; the STL files are for slicing only).

The CadQuery source is the master. If you change a dimension in Fusion, change it in
`params.py` too, or the next build will overwrite your edit.

## Coordinate system

Origin on the floor at the scanner axis. Z up. PHI = 0 puts the arm along +X, and the
speaker's front baffle faces +X. R is the mast centre's distance from the axis; the mic
tip sits `boom_reach` (516 mm) inside it. Z is the boom (mic) height above the floor.
