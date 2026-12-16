# SpinScan

Automatic loudspeaker polar measurements and CTA-2034-A spinorama charts: a programmable
turntable turns the speaker, Room EQ Wizard (REW) takes a sweep at each angle through its REST
API, and SpinScan works out the curves. Windows first, code kept cross-platform. Built as a
standalone app now; it is meant to become an add-on module of Speaker Design Suite
(github.com/tbusiness-commits/AudioDesignSuite, package `sds`) later, or Speaker Design Suite
takes in `core`, `devices` and `measure` as they are. The original browser version is in
`reference/rew_connect_13.html` with its notes in `docs/legacy/`.

The owner (Tyler) is an engineer, not a programmer. Explain decisions in plain language. When his
input is needed, ask one clear question. The research behind the design (math, gating, geometry,
mechanics, prior art) is in his project's research docs.

## Stack
Python 3.12+, PySide6 (Qt 6, LGPL, dynamically linked), pyqtgraph, NumPy, pyserial.
pytest + pytest-qt, ruff. Dependencies and licences: docs/DEPENDENCIES.md.

## Commands
- Install: `python -m venv .venv`, then `pip install -e ".[dev]"`
- Run: `python -m spinscan` (Home > Simulated Rig tries everything with no hardware)
- Tests: `pytest` (off-screen Qt; no hardware needed). Lint: `ruff check .`
- Icons: `python tools/make_icons.py` (never edit the SVGs by hand)
- Screenshots (dark and light, on the simulated rig): `python tools/screenshots.py docs/images`

## Layout
- `src/spinscan/core` (Qt-free math): `angles` (CTA-2034 points, plans, the vertical sign rule
  for a speaker lying on its side, file names), `cta2034` (spinorama curves, Olive score),
  `gating`, `nearfield` (Keele scaling, merge), `diffraction` (baffle edge sources), `geometry`.
- `src/spinscan/devices` (Qt-free): `turntable` (ComXim CT command set, absolute moves, same-side
  approach), `rew` (REST client), `simulators` (turntable, REW and a 2-way speaker).
- `src/spinscan/measure` (Qt-free): `run` (guided, resumable run, run.json), `process`
  (shared time zero, one gate, low-end merge fitted on axis, spinorama), `export`.
- `src/spinscan/ui`: main window, Setup, Run, result views, workers. theme.py, icons.py,
  units.py, curves.py, curve_files.py, smoothing.py and ui/ribbon.py, ui/panels.py,
  ui/editing.py, ui/plots.py are Speaker Design Suite starter files: keep them close to the
  source so fixes can flow both ways.

## Rules
- GUI follows docs/GUI_STYLE.md. Colours only from theme tokens. Plot lines 1 px. Status is
  always a dot plus words. Dark theme is the default. Show Tyler every new window or panel
  with screenshots in both themes.
- Never an em dash anywhere (tests/test_no_em_dashes.py). Plain language in all UI text.
- Keep core, devices and measure free of Qt (tests/test_architecture.py).
- Clean-room: never copy code from REW, VituixCAD or other closed programs. Published physics,
  standards and open file formats only. No VituixCAD in the workflow: diffraction is built in.
- Every new device needs a simulator before its real driver. Device calls block: run them on a
  worker thread. A worker quits its own thread; never wait on a thread from the UI.
- Before adding a dependency, tell Tyler what it is, why, and its licence; record it in
  docs/DEPENDENCIES.md.
- Not yet checked on real hardware: REW's impulse response byte order (read as big-endian
  floats), the CT+GETPN/GETFWV reply format, and the vertical sign rule on the real table.
