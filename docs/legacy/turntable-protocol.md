# Turntable serial protocol (CT commands)

Connection through the Web Serial API (Chrome/Edge only).

| Setting | Value |
|---|---|
| Baud | 115200 |
| Data bits | 8 |
| Stop bits | 1 |
| Parity | none |
| Flow control | none |

## Commands

| Action | Command |
|---|---|
| Startup test (sent on connect) | `CT();` |
| Heartbeat (every 1 s while connected) | `#` |
| Stop | `CT+SETSTOP();` |
| Direction CW ("Left") | `CT+SETDIR(0)` |
| Direction CCW ("Right") | `CT+SETDIR(1)` |
| Speed | `CT+CHANGESPEED(0)` / `CT+CHANGESPEED(1)` |
| Set current position as origin | `CT+SETZERO();` |
| Return to origin | `CT+TOZERO();` |
| Rotate N degrees | `CT+TURNSINGLE(dir, N.0);` where dir 0 = CW, 1 = CCW, e.g. `CT+TURNSINGLE(1, 5.0);` |

## Events from the turntable

| Event | Meaning |
|---|---|
| `CR+EVENT=TB_END;` | Movement finished. The app waits on this before measuring. |

## Conventions and gotchas

- Angles: **negative = CCW from origin, positive = CW**.
- `CT+TOZERO();` sends no `TB_END` when the table is already at origin. The app avoids the hang by rotating 1 degree first, then homing.
- Homing uses a 60 s timeout; a missed `TB_END` aborts the run with an error banner.

## Timing per run

1. 1 degree nudge, wait `TB_END`
2. `CT+TOZERO();`, wait `TB_END`, then 1 s
3. Rotate to start angle, wait `TB_END`
4. For each angle: measure (REW blocking call), wait 10 s, rotate by resolution, wait `TB_END`, wait 1 s
5. After the last measurement: wait 10 s, `CT+TOZERO();`
