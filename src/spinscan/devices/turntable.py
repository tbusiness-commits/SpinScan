"""ComXim programmable turntable over USB serial (the "CT" command set).

Proven behaviour kept from the browser SpinScan (rew_connect_13.html):
- 115200 baud, 8N1, no flow control. Commands end with ';'. Replies end with ';'.
- `CT();` on connect, a `#` heartbeat every second while connected.
- `CT+TURNSINGLE(dir,deg);` dir 0 = CW, 1 = CCW. `CR+EVENT=TB_END;` when a move has finished.
- `CT+TOZERO();` sends no TB_END when the table is already at its origin, so homing nudges 1 degree first.
- Angles: negative = CCW from origin, positive = CW.

Changes from the research (2026-12-16):
- Absolute targets: the driver keeps the software position and moves to absolute angles, so step
  errors do not stack up through a run, and the angle text is formatted properly (the old app sent
  "2.5.0" for a 2.5 degree step).
- Same-side approach: every target is reached moving in one direction (CW by default). A move that
  would arrive the other way first overshoots by `overshoot` degrees, then comes back, so gear
  backlash is the same at every angle (the old app's first point was the only one after a reversal).
- The table has no home sensor: "origin" is only where SETZERO was last sent.

Blocking calls: run them on a worker thread.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

BAUD_RATES = (115200, 57600, 9600)
CW, CCW = 0, 1
STEP_TIMEOUT = 30.0
HOME_TIMEOUT = 60.0


class Transport(Protocol):
    def write(self, data: bytes) -> None: ...
    def read(self) -> bytes: ...  # whatever has arrived, possibly b""
    def close(self) -> None: ...


class SerialTransport:
    """A real serial port through pyserial."""

    def __init__(self, port: str, baud: int = 115200) -> None:
        import serial  # pyserial, imported here so the rest of the app runs without it

        self._port = serial.Serial(port, baud, bytesize=8, parity="N", stopbits=1, timeout=0.05)

    def write(self, data: bytes) -> None:
        self._port.write(data)

    def read(self) -> bytes:
        return self._port.read(self._port.in_waiting or 1)

    def close(self) -> None:
        self._port.close()


def list_ports() -> list[tuple[str, str]]:
    """(device, description) of every serial port, for the Connect menu."""
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        return []
    return [(p.device, p.description or p.device) for p in lp.comports()]


class TurntableError(RuntimeError):
    pass


def format_degrees(value: float) -> str:
    """Degrees for TURNSINGLE: one decimal, never two dots."""
    return f"{abs(value):.1f}"


def _value(reply: str) -> str:
    """The part after '=' in a reply such as CR+PN=MT360RUL, or the whole reply."""
    return reply.split("=", 1)[1].strip() if "=" in reply else reply.strip()


@dataclass
class Identity:
    part_number: str = ""
    firmware: str = ""


class Turntable:
    def __init__(self, transport: Transport, log: Callable[[str, str], None] | None = None,
                 heartbeat: bool = True) -> None:
        self._t = transport
        self._log = log or (lambda direction, text: None)
        self._lock = threading.Lock()
        self._buffer = ""
        self._end = threading.Event()
        self._replies: list[str] = []
        self._stop_flag = threading.Event()
        self.position = 0.0  # degrees from the software origin, CW positive
        self.approach = CW  # every target is reached moving this way
        self.overshoot = 5.0  # degrees
        self.identity = Identity()
        self._alive = True
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        self._beat = threading.Thread(target=self._heartbeat_loop, daemon=True) if heartbeat else None
        if self._beat:
            self._beat.start()

    # Low level ----------------------------------------------------------------------------------

    def send(self, command: str) -> None:
        with self._lock:
            self._t.write(command.encode("ascii"))
        if command != "#":
            self._log("sent", command)

    def _read_loop(self) -> None:
        while self._alive:
            try:
                data = self._t.read()
            except Exception as exc:  # noqa: BLE001 (a dropped port must not kill the thread silently)
                self._log("error", f"Serial read failed: {exc}")
                time.sleep(0.2)
                continue
            if not data:
                time.sleep(0.01)
                continue
            self._buffer += data.decode("ascii", errors="replace")
            while ";" in self._buffer:
                token, self._buffer = self._buffer.split(";", 1)
                token = token.strip().strip("#").strip()
                if not token:
                    continue  # heartbeat echoes
                self._log("received", token + ";")
                self._replies.append(token)
                if "TB_END" in token:
                    self._end.set()

    def _heartbeat_loop(self) -> None:
        while self._alive:
            time.sleep(1.0)
            if self._alive:
                try:
                    self.send("#")
                except Exception:  # noqa: BLE001
                    pass

    def close(self) -> None:
        self._alive = False
        try:
            self._t.close()
        except Exception:  # noqa: BLE001
            pass

    def _wait_end(self, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while not self._end.wait(0.05):
            if self._stop_flag.is_set():
                raise TurntableError("Stopped.")
            if time.monotonic() > deadline:
                raise TurntableError(f"The turntable did not report the end of its move within {timeout:.0f} s.")

    def _reply_after(self, command: str, timeout: float = 1.0) -> str:
        n = len(self._replies)
        self.send(command)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if len(self._replies) > n:
                return self._replies[n]
            time.sleep(0.02)
        return ""

    # Commands -----------------------------------------------------------------------------------

    def hello(self) -> None:
        """Startup test and identification (logged with the run)."""
        self.send("CT();")
        self.identity = Identity(_value(self._reply_after("CT+GETPN();")), _value(self._reply_after("CT+GETFWV();")))

    def stop(self) -> None:
        self._stop_flag.set()
        self.send("CT+SETSTOP();")

    def clear_stop(self) -> None:
        self._stop_flag.clear()

    def set_zero(self) -> None:
        self.send("CT+SETZERO();")
        self.position = 0.0

    def turn(self, degrees: float, timeout: float = STEP_TIMEOUT) -> None:
        """Relative move: positive CW, negative CCW. Waits for TB_END."""
        if abs(degrees) < 0.05:
            return
        direction = CW if degrees > 0 else CCW
        self._end.clear()
        self.send(f"CT+TURNSINGLE({direction},{format_degrees(degrees)});")
        self._wait_end(timeout)
        self.position += degrees

    def home(self) -> None:
        """Back to the software origin: nudge 1 degree (so TOZERO always ends with TB_END), then TOZERO."""
        self.turn(1.0)
        self._end.clear()
        self.send("CT+TOZERO();")
        self._wait_end(HOME_TIMEOUT)
        self.position = 0.0

    def move_to(self, target: float) -> None:
        """Absolute move to `target` degrees from origin, always arriving in the approach direction."""
        delta = target - self.position
        sign = 1 if self.approach == CW else -1
        if delta * sign < -0.05:
            # would arrive the wrong way: overshoot past the target, then come back the right way
            self.turn(delta - sign * self.overshoot)
            self.turn(sign * self.overshoot)
        else:
            self.turn(delta)
