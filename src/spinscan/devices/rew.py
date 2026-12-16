"""Room EQ Wizard through its local REST API (REW started with -api, default http://127.0.0.1:4735).

Rules learned the hard way (docs/legacy/rew-api-notes.md):
- Endpoints whose body is a bare boolean, number or string take the raw value, not {"value": ...}.
  POST /application/blocking takes `true` / `false`; repetitions need Content-Type text/plain.
- Blocking mode makes /measure/command hold the response until the sweep is done. Always turn it off
  again (finally), so REW is never left stuck.
- REW's dialogs show up as warnings, not errors: snapshot both before a sweep and compare after.
- Frequency response with smoothing "None" at 96 points per octave returned sporadic 180 degree phase
  errors on the AV Nirvana forum; ask for 1/48 smoothing when phase matters.

Arrays (impulse and frequency response) arrive as Base64 strings of 32-bit floats. They are read as
big-endian (Java's order); `decode_floats` checks the values are sane and says so if not.

Only the standard library is used (urllib), so no extra dependency.
"""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

import numpy as np

DEFAULT_URL = "http://127.0.0.1:4735"


class RewError(RuntimeError):
    pass


def decode_floats(text: str) -> np.ndarray:
    raw = base64.b64decode(text)
    values = np.frombuffer(raw, dtype=">f4").astype(float)
    if values.size and not np.all(np.isfinite(values)):
        raise RewError("REW sent numbers that could not be read (byte order?).")
    return values


@dataclass
class ImpulseResponse:
    data: np.ndarray
    sample_rate: float
    start_time: float  # s, time of the first sample relative to the timing reference
    timing_reference: str = ""


@dataclass
class FrequencyResponse:
    freq: np.ndarray
    db: np.ndarray
    phase: np.ndarray | None


class Rew:
    def __init__(self, base_url: str = DEFAULT_URL, timeout: float = 10.0) -> None:
        self.base = base_url.rstrip("/")
        self.timeout = timeout

    # HTTP --------------------------------------------------------------------------------------

    def _request(self, method: str, path: str, body: Any = None, raw: bool = False, timeout: float | None = None,
                 text_plain: bool = False) -> Any:
        data = None
        headers = {}
        if body is not None:
            if raw:
                data = (json.dumps(body) if not isinstance(body, str) else body).encode()
            else:
                data = json.dumps(body).encode()
            headers["Content-Type"] = "text/plain" if text_plain else "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                content = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            raise RewError(f"REW refused {method} {path} (HTTP {exc.code}): {detail}") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise RewError(f"Could not reach REW at {self.base}. Is REW running with the API enabled? ({exc})") from exc
        if not content:
            return None
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return content.decode(errors="replace")

    def get(self, path: str) -> Any:
        return self._request("GET", path)

    def post(self, path: str, body: Any = None, **kw: Any) -> Any:
        return self._request("POST", path, body, **kw)

    # Application -------------------------------------------------------------------------------

    def version(self) -> str:
        v = self.get("/version")
        return v.get("message", str(v)) if isinstance(v, dict) else str(v)

    def set_blocking(self, on: bool) -> None:
        self.post("/application/blocking", on, raw=True)

    def errors(self) -> list:
        return self.get("/application/errors") or []

    def warnings(self) -> list:
        return self.get("/application/warnings") or []

    # Measuring ---------------------------------------------------------------------------------

    def put(self, path: str, body: Any = None, **kw: Any) -> Any:
        return self._request("PUT", path, body, **kw)

    def _post_value(self, path: str, value: Any, text_plain: bool = False) -> None:
        """A bare value first (what REW wants), {"value": ...} if REW refuses it (as the old app did)."""
        try:
            self.post(path, value, raw=True, text_plain=text_plain)
        except RewError:
            self.post(path, {"value": value})

    def set_name(self, title: str) -> None:
        """Read REW's naming settings, change only the title, send them back (the old app's proven way)."""
        try:
            body = dict(self.get("/measure/naming") or {})
        except RewError:
            body = {}
        body["title"] = title
        try:
            self.post("/measure/naming", body)
        except RewError:
            self.put("/measure/naming", body)

    def set_notes(self, notes: str) -> None:
        self._post_value("/measure/notes", notes)

    def sweep_configuration(self) -> dict:
        return dict(self.get("/measure/sweep/configuration") or {})

    def set_sweep(self, start_hz: int | None = None, end_hz: int | None = None, length: str | None = None) -> None:
        """Change the sweep range or length (length as REW names it, for example "256k")."""
        body = self.sweep_configuration()
        if start_hz is not None:
            body["startFrequency"] = int(start_hz)
        if end_hz is not None:
            body["endFrequency"] = int(end_hz)
        if length is not None:
            body["length"] = length
        try:
            self.put("/measure/sweep/configuration", body)
        except RewError:
            self.post("/measure/sweep/configuration", body)

    def set_level(self, level: float) -> None:
        self._post_value("/measure/level", level)

    def set_repetitions(self, count: int) -> None:
        self.post("/measure/sweep/repetitions", str(int(count)), raw=True, text_plain=True)

    def set_measurement_mode(self, mode: str) -> None:
        self._post_value("/measure/measurement-mode", mode)

    def measure(self, command: str = "SPL", timeout: float = 600.0) -> None:
        """One sweep, blocking until done. Blocking mode is always switched off again."""
        self.set_blocking(True)
        try:
            self._request("POST", "/measure/command", {"command": command}, timeout=timeout)
        finally:
            try:
                self.set_blocking(False)
            except RewError:
                pass

    def timing_reference(self) -> str:
        return str(self.get("/measure/timing/reference") or "")

    def timing_reference_choices(self) -> list[str]:
        return list(self.get("/measure/timing/reference/choices") or [])

    def set_timing_reference(self, choice: str) -> None:
        self._post_value("/measure/timing/reference", choice)

    # Measurements ------------------------------------------------------------------------------

    def measurements(self) -> dict[str, dict]:
        """Index (as text, starting at 1) to summary (title, uuid, notes, ...)."""
        return self.get("/measurements") or {}

    def find(self, title: str) -> str | None:
        """The uuid of the newest measurement with this title."""
        found = None
        for _idx, m in sorted(self.measurements().items(), key=lambda kv: int(kv[0])):
            if m.get("title") == title:
                found = m.get("uuid")
        return found

    def impulse_response(self, ident: str) -> ImpulseResponse:
        r = self.get(f"/measurements/{ident}/impulse-response?normalised=false")
        return ImpulseResponse(decode_floats(r["data"]), float(r["sampleRate"]), float(r.get("startTime", 0.0)),
                               str(r.get("timingReference", "")))

    def frequency_response(self, ident: str, ppo: int = 96, smoothing: str = "1/48") -> FrequencyResponse:
        r = self.get(f"/measurements/{ident}/frequency-response?ppo={ppo}&smoothing={smoothing}")
        mag = decode_floats(r["magnitude"])
        phase = decode_floats(r["phase"]) if r.get("phase") else None
        start = float(r["startFreq"])
        if r.get("ppo"):
            freq = start * 2.0 ** (np.arange(mag.size) / float(r["ppo"]))
        else:
            freq = start + np.arange(mag.size) * float(r["freqStep"])
        return FrequencyResponse(freq, mag, phase)

    def ir_windows(self, ident: str) -> dict:
        return self.get(f"/measurements/{ident}/ir-windows")

    def set_ir_windows(self, ident: str, windows: dict) -> None:
        self.post(f"/measurements/{ident}/ir-windows", windows)
