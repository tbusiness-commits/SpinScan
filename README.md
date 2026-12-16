# SpinScan

SpinScan automates loudspeaker polar measurements for CTA-2034-A spinorama charts: it turns the
speaker on a programmable turntable, has Room EQ Wizard (REW) take a sweep at each angle, and
works out the spinorama, the directivity, a polar map and the preference score. Results export
as one FRD file per angle with phase (VituixCAD and Speaker Design Suite names) plus the
spinorama curves.

![SpinScan](docs/images/spinorama_dark.png)

## Try it

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m spinscan
```

Press **Simulated Rig**, then **Start** on the Measure tab, and **Process** on the Results tab.
The simulated rig is a 2-way speaker on a turntable, so nothing real moves.

For the real rig: start REW with its API on (`REW -api`), plug in the turntable, choose its
port in Setup and press **Connect**.

## What is new compared with the browser version

- Desktop app (no Web Serial, no browser), in the style of Display Cal and Speaker Design Suite.
- Full CTA-2034-A grid (-170 to +180 degrees, both planes, 70 measurements) or the listening
  window only; 5 or 10 degree steps; one side only for symmetric speakers.
- Absolute turntable moves from one origin, every angle approached from the same side.
- The wait is after each move, before the sweep. REW warnings are checked after every sweep.
- A guided plane change that names the side to lay the speaker on, so vertical angles are
  never mirrored.
- Resumable runs (run.json).
- In-app processing: one time zero and gate for the whole set, a near-field low end joined
  with built-in baffle diffraction, spinorama, polar map and score.

The original browser version is kept in `reference/rew_connect_13.html` with its notes in
`docs/legacy/`.
