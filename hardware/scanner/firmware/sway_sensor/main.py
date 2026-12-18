# SpinScan scanner: sway sensor and laser pass-through.
#
# MicroPython for an RP2040-Zero (or any Pico-class board) on the Z carriage.
# NOT YET RUN ON HARDWARE. Written from the data sheets; expect to fix small
# things on the first power-up.
#
# Wiring (see out/WIRING.md):
#   GP0 TX, GP1 RX   UART0, 115200 8N1, to the CP2102 adapter in the enclosure
#   GP4 SDA, GP5 SCL I2C0, MPU-6050 (GY-521) on the mic holder, address 0x68
#   GP8 TX, GP9 RX   UART1, 9600 8N1, laser module (its TX through a divider)
#
# Protocol: one ASCII line per command, one line per reply, "\n" ended.
#   ?                       -> OK,sway_sensor 1,mpu=1
#   W,<mg>,<hold>,<timeout> -> wait until the sway stays under <mg> (milli-g,
#                              peak) for <hold> ms; give up after <timeout> ms.
#                              W,OK,<elapsed ms>,<peak mg while quiet>
#                              W,TIMEOUT,<elapsed ms>,<last mg>
#   S,<hz>                  -> stream A,<ms>,<x>,<y>,<z>,<sway> in mg at <hz>
#                              (1 to 100). x y z are raw, sway is filtered.
#   X                       -> stop the stream, cancel a wait.   X,OK
#   L,<hex>,<timeout>       -> send the bytes to the laser, reply with what it
#                              answers within <timeout> ms.       L,<hex>
#   Errors                  -> E,<reason>
#
# "Sway" is the size of the acceleration vector after a 0.5 Hz high pass (takes
# out gravity and slow tilt) and a 10 Hz low pass (takes out motor buzz). The
# arm's sideways mode is 2 to 5 Hz, so it passes almost untouched.
# For a sway of x mm at f Hz the peak acceleration is
#   mg = x * (2 * pi * f)^2 / 9.81        (0.25 mm at 3.2 Hz = 10 mg)

from machine import Pin, I2C, UART
import math
import time

VERSION = "sway_sensor 1"
RATE_HZ = 200
HP_HZ = 0.5
LP_HZ = 10.0
MPU = 0x68

host = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1), timeout=0, rxbuf=256)
laser = UART(1, baudrate=9600, tx=Pin(8), rx=Pin(9), timeout=0, rxbuf=256)
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)

DT = 1.0 / RATE_HZ
A_HP = (1.0 / (2 * math.pi * HP_HZ)) / (1.0 / (2 * math.pi * HP_HZ) + DT)
A_LP = DT / (1.0 / (2 * math.pi * LP_HZ) + DT)
PERIOD_US = 1_000_000 // RATE_HZ


def send(text):
    host.write(text + "\n")


def mpu_init():
    try:
        i2c.writeto_mem(MPU, 0x6B, b"\x01")   # wake, clock from the X gyro
        i2c.writeto_mem(MPU, 0x1A, b"\x04")   # digital low pass 21 Hz
        i2c.writeto_mem(MPU, 0x19, b"\x04")   # 1 kHz / 5 = 200 Hz output
        i2c.writeto_mem(MPU, 0x1C, b"\x00")   # +/-2 g, 16384 counts per g
        return True
    except OSError:
        return False


def s16(hi, lo):
    v = (hi << 8) | lo
    return v - 65536 if v & 0x8000 else v


def mpu_read():
    """Acceleration in mg, or None on a bus error."""
    try:
        b = i2c.readfrom_mem(MPU, 0x3B, 6)
    except OSError:
        return None
    k = 1000.0 / 16384.0
    return (s16(b[0], b[1]) * k, s16(b[2], b[3]) * k, s16(b[4], b[5]) * k)


def main():
    mpu_ok = mpu_init()
    last_init = time.ticks_ms()
    prev = [0.0, 0.0, 0.0]      # last raw sample
    hp = [0.0, 0.0, 0.0]        # high-passed
    lp = [0.0, 0.0, 0.0]        # then low-passed
    raw = (0.0, 0.0, 0.0)
    sway = 0.0
    primed = False

    line = b""
    stream_every = 0            # samples between stream lines, 0 = off
    stream_n = 0
    wait = None                 # [threshold, hold, timeout, t0, last_over, peak]
    las = None                  # [deadline, last_rx, bytes]
    next_us = time.ticks_us()

    while True:
        now_us = time.ticks_us()
        if time.ticks_diff(now_us, next_us) >= 0:
            next_us = time.ticks_add(next_us, PERIOD_US)
            if time.ticks_diff(now_us, next_us) > 10 * PERIOD_US:
                next_us = now_us            # fell behind, start again from now
            now = time.ticks_ms()
            a = mpu_read() if mpu_ok else None
            if a is None:
                if mpu_ok:
                    mpu_ok = False
                if time.ticks_diff(now, last_init) > 2000:
                    last_init = now
                    mpu_ok = mpu_init()
                    primed = False
            else:
                raw = a
                if not primed:              # start the filters without a step
                    prev = list(a)
                    hp = [0.0, 0.0, 0.0]
                    lp = [0.0, 0.0, 0.0]
                    primed = True
                s = 0.0
                for i in range(3):
                    hp[i] = A_HP * (hp[i] + a[i] - prev[i])
                    prev[i] = a[i]
                    lp[i] += A_LP * (hp[i] - lp[i])
                    s += lp[i] * lp[i]
                sway = math.sqrt(s)

            if wait is not None:
                thr, hold, timeout, t0, last_over, peak = wait
                if not mpu_ok:
                    send("E,no_mpu")
                    wait = None
                else:
                    if sway >= thr:
                        wait[4] = last_over = now
                        wait[5] = peak = 0.0
                    elif sway > peak:
                        wait[5] = peak = sway
                    if time.ticks_diff(now, last_over) >= hold:
                        send("W,OK,%d,%.1f" % (time.ticks_diff(now, t0), peak))
                        wait = None
                    elif time.ticks_diff(now, t0) >= timeout:
                        send("W,TIMEOUT,%d,%.1f" % (time.ticks_diff(now, t0), sway))
                        wait = None

            if stream_every and mpu_ok:
                stream_n += 1
                if stream_n >= stream_every:
                    stream_n = 0
                    send("A,%d,%.1f,%.1f,%.1f,%.1f" % (now, raw[0], raw[1], raw[2], sway))

        # laser reply being collected
        if las is not None:
            now = time.ticks_ms()
            n = laser.any()
            if n:
                las[2] += laser.read(n)
                las[1] = now
            done = time.ticks_diff(now, las[0]) >= 0
            if las[2] and time.ticks_diff(now, las[1]) > 60:
                done = True                 # reply ended (60 ms of silence)
            if done:
                send("L," + "".join("%02X" % c for c in las[2]))
                las = None

        # commands from the PC
        n = host.any()
        if n:
            for c in host.read(n):
                if c == 10:                 # "\n"
                    cmd = line.decode().strip() if line else ""
                    line = b""
                    if not cmd:
                        continue
                    p = cmd.split(",")
                    try:
                        if p[0] == "?":
                            send("OK,%s,mpu=%d" % (VERSION, 1 if mpu_ok else 0))
                        elif p[0] == "W":
                            if not mpu_ok:
                                send("E,no_mpu")
                            else:
                                now = time.ticks_ms()
                                wait = [float(p[1]), int(p[2]), int(p[3]), now, now, 0.0]
                        elif p[0] == "S":
                            hz = max(1, min(100, int(p[1])))
                            stream_every = RATE_HZ // hz
                            stream_n = 0
                            if not mpu_ok:
                                send("E,no_mpu")
                        elif p[0] == "X":
                            stream_every = 0
                            wait = None
                            send("X,OK")
                        elif p[0] == "L":
                            while laser.any():
                                laser.read(laser.any())
                            laser.write(bytes(int(p[1][i:i + 2], 16) for i in range(0, len(p[1]), 2)))
                            now = time.ticks_ms()
                            las = [time.ticks_add(now, int(p[2]) if len(p) > 2 else 1500), now, b""]
                        else:
                            send("E,unknown")
                    except (ValueError, IndexError):
                        send("E,bad_args")
                elif c != 13 and len(line) < 120:
                    line += bytes((c,))


main()
