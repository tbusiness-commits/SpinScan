# SpinScan

SpinScan automates loudspeaker polar measurements for CTA-2034-A spinorama charts: it turns the
speaker on a programmable turntable, has Room EQ Wizard (REW) take a sweep at each angle, and
works out the spinorama.

This first commit keeps the original browser version as it was handed over:

- `reference/rew_connect_13.html`: the browser app (Chrome or Edge, Web Serial).
- `docs/legacy/`: its handoff notes, REW API notes and turntable protocol notes.
- `reference/rew-openapi.json`: REW's API description, as served by REW.

The new desktop version is built on its own branch.
