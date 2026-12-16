# SpinScan Handoff (claude.ai Project to Claude Code)

Handed off 2026-12-16. Built over several claude.ai chats in the "Automated Spinorama" Project between March and June 2026.

## Goal

Capture every measurement a speaker spinorama needs, automatically, using REW for the acoustic side and a computer-controlled turntable for positioning. Tyler sets up the speaker once, presses Start, and gets a full set of correctly named polar measurements in REW.

## Physical setup

- **Speaker rotates, mic is fixed.** In a real room this beats rotating the mic: with a fixed mic, gate timing and reflection geometry stay identical at every angle. (Reciprocity makes them equal in theory, not in practice.)
- **Vertical polars** are taken by laying the speaker 90 degrees on its side, so the mic always stays at acoustic center height and the turntable only ever rotates in one plane.
- Achievable room gate at the mic position: about **6 ms**.
- Turntable platform sticks out about **6.5 in** in front of the baffle. Plan is to raise the speaker **4 to 6 in**, measured from the **bottom edge of the baffle** (the worst case point for platform interference, not the tweeter or acoustic center). That puts the platform edge roughly 30 to 45 degrees below the measurement axis; foam on the platform helps further.
- **Mount concept (not yet built): trunnion mount.** Stub axles through the speaker sides at its center of gravity, riding in pillow block bearings on posts bolted to the turntable. Solves tipping and weight support, and lets the speaker tip 90 degrees for vertical polars without remounting. Blocked on: speaker depth and weight distribution (CG location sets axle placement).

## What the app does today (`app/rew_connect.html`)

### REW connection card
Connect to the REW API, show status badge, REW version and audio device info.

### Measurement configuration
- Sweep settings, level, measurement mode, repetitions, measurement type (for example `SPL`), all pushed to REW by "Save Config" before a run.
- **Naming & Notes**: Base Name, Plane (H or V), Start Angle and End Angle (-90 to +90 in 5 degree steps), Resolution (degrees per step, 5 minimum), Notes. A live preview shows the generated names and the measurement count. Start can be greater than End; the sequence then counts down.
- Name format: `{Base}{Plane}{sign}{abs(angle)}`, e.g. `SpeakerH-90 ... SpeakerH+0 ... SpeakerH+90`.

### Modes
- **Automatic**: runs every measurement back to back.
- **Semi-Automatic**: pauses after each measurement and asks Tyler to continue.

### Measurement loop (per angle)
1. Set the next name via `POST /measure/naming` (check in the code whether the Notes field is also sent, via `POST /measure/notes`)
2. Snapshot `GET /application/last-error` and `GET /application/warnings`
3. `POST /application/blocking` with raw `true`
4. `POST /measure/command` with `{"command":"SPL"}` (or chosen type); this call blocks until the sweep is done
5. `POST /application/blocking` with raw `false` (in `finally`)
6. Re-read errors and warnings; if anything new appeared, show a warning dialog (Continue or Stop)
7. Turntable step (see `turntable-protocol.md`)

### Feedback
Status banner with elapsed time, overall progress bar (X / Y count, last measurement name, ETA), warning dialog, Stop button, and a color coded serial monitor (sent vs received).

### Turntable card
Serial connect, manual rotate buttons, direction, speed, set zero, go to zero, stop. Heartbeat `#` every second while connected.

## Full run sequence

```
Start
  nudge 1 deg  ->  wait TB_END
  CT+TOZERO();  ->  wait TB_END  ->  1 s
  rotate to start angle (neg = CCW, pos = CW)  ->  wait TB_END
  for each angle:
      measure (blocking)
      10 s settle
      rotate by resolution  ->  wait TB_END  ->  1 s
  after last measurement: 10 s  ->  CT+TOZERO();
Done
```

## Known gaps and ideas for what's next

These are not decided. Confirm with Tyler before building any of them.

1. **Angle range.** The UI caps angles at -90 to +90. A full CTA-2034 spinorama uses the full circle (0 to +/-180 degrees, typically 10 degree steps) in both planes. Widening the range is probably the first real feature gap.
2. **Data export.** Nothing pulls the measurements back out yet. `GET /measurements` plus `GET /measurements/{id}/frequency-response` (and `impulse-response`) can export every curve for offline processing.
3. **IR windowing.** `/measurements/{id}/ir-windows` can apply the same gate (around 6 ms) to every polar automatically.
4. **Spinorama math.** Computing listening window, early reflections, sound power and DI from the polar set is not built. Could live in the app or in a separate script working on exported data.
5. **H then V workflow.** Vertical polars need Tyler to physically tip the speaker. A guided "now rotate the speaker onto its side" step between the two passes would fit Semi-Automatic mode.
6. **Mount hardware**: trunnion design is waiting on speaker CG.

## Open questions for Tyler

- Which turntable model is it? (Only the CT command set is documented here.)
- Target angle range and step for the final spinorama: 10 degrees over the full 360, or something finer?
- Should data export and spinorama processing live inside SpinScan, or in a separate tool?

## Source material

- claude.ai chats in the "Automated Spinorama" Project: "Custom GUI for REW API integration" (March 2026, original GUI), "REW API measurement script with free tier" (March to May 2026, nearly all app features), "Spinorma device microphone-speaker rotation optimization" (May 2026, rig geometry and mount), "Downloading and re-uploading project files" (June 2026, PDF rebuild).
- `reference/rew-openapi.json` was rebuilt from the Project's `REW API commands.pdf` and validated as JSON (316 paths, 86 definitions).
