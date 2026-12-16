# REW REST API: what SpinScan uses

Base URL `http://127.0.0.1:4735`. Start REW with the `-api` flag (or enable the API in REW preferences). Full spec: `../reference/rew-openapi.json` (Swagger 2.0, REW API v0.5.3).

## Endpoints in use

| Purpose | Call | Body |
|---|---|---|
| Version / connect check | `GET /version` | |
| Audio device info | `GET /audio/...` (driver, devices) | |
| Measurement types | `GET /measure/commands` | |
| Fire a measurement | `POST /measure/command` | `{"command":"SPL"}` |
| Name next measurement | `POST /measure/naming` | `MeasurementNaming` object (`title`, `namingOption`, ...) |
| Notes for next measurement | `POST /measure/notes` | raw string |
| Sweep config | `POST`/`PUT /measure/sweep/configuration` | `{startFrequency, endFrequency, length, fillSilenceWithDither}` |
| Sweep repetitions | `POST /measure/sweep/repetitions` | raw integer, `Content-Type: text/plain` |
| Level | `POST /measure/level` | `{"value":-12,"unit":"dBFS"}` |
| Blocking mode | `POST /application/blocking` | raw `true` / `false` |
| Error check | `GET /application/last-error`, `GET /application/errors` | |
| Warning check | `GET /application/warnings`, `GET /application/last-warning` | |
| Count measurements | `GET /measurements` | |

## Quirks

- **Primitive bodies are sent raw.** Wherever the spec schema is `boolean`, `integer` or `string` (not an object), send the bare value. Wrapping it in `{"value": ...}` fails with HTTP 400.
- **Repetitions** specifically needed `Content-Type: text/plain` with a raw integer to avoid HTTP 400.
- **Blocking mode** makes long actions hold the HTTP response open until done. Without it, `/measure/command` returns 202 Accepted immediately and you have to poll. The app uses blocking and keeps a local timer running only to update the elapsed time display.
- **REW dialogs are warnings, not errors.** Things like level or clipping prompts show up in `/application/warnings`, not `/application/errors`. Check both, snapshot before the measurement and compare after.
- Measurement ids in `/measurements/{id}` accept either a 1-based index or a UUID.

## Useful endpoints for upcoming work

- `GET /measurements/{id}/frequency-response?ppo=48&smoothing=...` returns magnitude and phase as Base64 encoded float arrays
- `GET /measurements/{id}/impulse-response?windowed=true`
- `GET`/`POST /measurements/{id}/ir-windows` to set gating on each polar
- `PUT /measurements/{id}` to rename or change notes after the fact
- `POST /measurements/process-measurements` for REW side batch processing
- `/measure/subscribe` and `/application/warnings/subscribe` take a callback URL (only useful if a local server is added)
