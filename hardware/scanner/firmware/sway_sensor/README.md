# Sway sensor firmware

MicroPython for the RP2040-Zero on the Z carriage. It reads the MPU-6050 on the mic
holder and tells the PC when the arm has stopped swaying, so SpinScan can start each
sweep as soon as the mic is still instead of waiting a fixed time. It also passes the
laser module's serial link through, so one cable and one USB adapter carry both.

**Status: not yet run on hardware.** The command handling and the settle logic were run
on a PC against a simulated sensor (a 1 mm, 3.2 Hz sway decaying at 2 % damping: the
wait returned 3.5 s after the move, as the arithmetic says it should). The pins, the
sensor registers and the laser link are from the data sheets and are untested.

## Install

1. Hold BOOT on the RP2040-Zero, plug it into USB, and copy the MicroPython UF2 for the
   Raspberry Pi Pico onto the drive that appears.
2. Copy `main.py` to the board with Thonny or `mpremote cp main.py :main.py`.
3. Wire it as in `out/WIRING.md` and power it from the CP2102 adapter's 5 V.

## Commands

115200 8N1, one ASCII line per command and per reply.

| Send | Reply | What it does |
|---|---|---|
| `?` | `OK,sway_sensor 1,mpu=1` | Identify. `mpu=0` means the sensor did not answer. |
| `W,<mg>,<hold ms>,<timeout ms>` | `W,OK,<elapsed ms>,<peak mg>` or `W,TIMEOUT,<elapsed ms>,<last mg>` | Wait until the sway stays under `<mg>` for `<hold ms>`. Send it right after grblHAL reports the move is done. |
| `S,<hz>` | `A,<ms>,<x>,<y>,<z>,<sway>` lines | Stream raw acceleration (mg) and the filtered sway (mg), 1 to 100 lines a second. For the sway test and for choosing the threshold. |
| `X` | `X,OK` | Stop the stream and cancel a wait. |
| `L,<hex bytes>,<timeout ms>` | `L,<hex bytes>` | Send bytes to the laser and return its answer. |

Errors come back as `E,no_mpu`, `E,bad_args` or `E,unknown`.

## Choosing the numbers

Sway is measured as acceleration. For a sway of x mm at f Hz the peak is

    mg = x * (2 * pi * f)^2 / 9.81

so 0.25 mm at the predicted 3.2 Hz is about 10 mg. Measure the real frequency first
(`S,50`, nudge the mic, count the cycles), then set the threshold from the formula.

- **Threshold:** 10 mg to start. The sensor's own noise in this band is about 1 mg, so
  there is room to go lower if the scans ask for it.
- **Hold:** longer than half a sway period, because the reading passes through zero
  twice per cycle. 300 ms covers anything from 2 Hz up; use 400 ms if the rig turns
  out slower than 2 Hz.
- **Timeout:** 10 s. On a timeout SpinScan should measure anyway and flag the point.
- **Fallback:** if `?` gets no answer, SpinScan waits a fixed 3.6 s per point.

The filter passes 0.5 to 10 Hz. Gravity and slow tilt are removed below that, motor
buzz above it. The speaker must be silent while waiting: a loud bass sweep shakes the
mic holder and would read as sway.
