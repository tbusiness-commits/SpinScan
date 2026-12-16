# SpinScan: Automated Spinorama Measurement System

Project memory for Claude Code. Read this first, then `docs/HANDOFF.md` for history and status.

## What this is

SpinScan is a browser app that automates loudspeaker polar measurements for spinorama (CTA-2034 style) data. It drives two things at once:

1. **REW (Room EQ Wizard)** through its local REST API (`http://127.0.0.1:4735`, REW launched with `-api`)
2. **A motorized turntable** over USB serial through the Web Serial API

The speaker sits on the turntable and rotates; the microphone stays fixed. The app sets the measurement name, fires a sweep in REW, waits for it to finish, rotates the turntable by the resolution angle, and repeats.

Owner: Tyler (Simple Home Cinema). Tyler works hands-on on both the software and the mechanical rig. Branding in the UI is "Simple Home Cinema".

## Repo layout

```
CLAUDE.md                      this file
docs/HANDOFF.md                project history, current state, roadmap, open questions
docs/rew-api-notes.md          the REW endpoints the app uses, and the quirks that cost time
docs/turntable-protocol.md     CT serial command set and the measurement timing sequence
reference/rew-openapi.json     full REW REST API spec (Swagger 2.0, v0.5.3), 316 paths
reference/REW_API_commands.pdf original PDF of the same spec
app/rew_connect.html           THE APP (single file). Tyler must drop his latest copy here.
```

If `app/rew_connect.html` is missing, stop and ask Tyler for it. Do not rebuild the app from these notes; the real file has months of UI refinements in it.

## Architecture

- **Single self-contained HTML file**: markup, CSS and JS all inline. No build step, no framework, no dependencies besides Google Fonts. Keep it that way unless Tyler asks to restructure.
- **Runs in Chrome or Edge only** (Web Serial API requirement). Open the file directly or serve it locally.
- REW calls use small `GET()` / `POST()` fetch helpers. A `rewStr()` helper flattens REW response objects into display strings.
- Turntable I/O uses a `ttWriter` / `ttSend()` pair plus a reader loop that feeds a serial monitor panel and resolves `waitForTurntableStop()` when `CR+EVENT=TB_END;` arrives.

## How to work on it

- Find things with `grep -n` before editing; the file is long (well over 1,000 lines).
- Make targeted edits, not rewrites.
- After every JS change, syntax check the inline script with node:
  ```bash
  python3 -c "import re;s=open('app/rew_connect.html',encoding='utf-8').read();open('/tmp/t.js','w').write(re.search(r'<script>(.*?)</script>',s,re.S).group(1))" && node --check /tmp/t.js
  ```
- Real testing needs REW running with the API enabled and the turntable plugged in, which only Tyler has. Describe what to verify on hardware when you hand back a change.
- Use `reference/rew-openapi.json` as the source of truth for endpoints and schemas (for example `jq '.paths["/measure/command"]' reference/rew-openapi.json`).

## Hard rules (learned the hard way)

- REW endpoints whose schema is a bare primitive want a **raw body**, not a JSON object:
  - `POST /application/blocking` body is literally `true` or `false` (sending `{"value":true}` returns HTTP 400 "Expected a boolean but was BEGIN_OBJECT")
  - `POST /measure/sweep/repetitions` needs `Content-Type: text/plain` and a raw integer body
- Always turn blocking mode back off in a `finally` block so REW is never left stuck.
- Before homing, nudge the turntable 1 degree first. `CT+TOZERO();` never emits `TB_END` if the table is already at origin, so the sequence would hang.
- Angle sign: **negative = CCW from origin, positive = CW**.
- Measurement names have **no spaces, underscores or degree symbols**: `{Base}{H|V}{+|-}{abs(angle)}`, for example `SpeakerH-90`, `SpeakerH+0`, `SpeakerV+45`.

## UI and style conventions

- Dark industrial / technical look, set by Tyler as the standard for this project. Keep new UI consistent with what is already in the file.
- Button colors: muted blue `#049AE5` for rotation buttons and Automatic mode; muted orange `#E67A00` for turntable control buttons and Semi-Automatic mode. All buttons share a white hover/active state.
- Header reads "SpinScan" with subtitle "Automated Polar Measurement System", and "Simple Home Cinema" top right.

## Writing style for anything Tyler reads

- Never use em dashes in UI text, docs, comments or messages to Tyler. Use commas, colons, parentheses or separate sentences.
