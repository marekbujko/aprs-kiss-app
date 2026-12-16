"""A TNC over Bluetooth Low Energy: "KISS over BLE" (github.com/hessu/aprs-specs, BLE-KISS-API.md).

TNCs and radios that offer it: Mobilinkd TNC3/TNC4, PicoAPRS, the CA2RXU LoRa APRS Tracker (Bluetooth set to
KISS), B.B. Link, Vero VR-N76, BTECH UV-Pro, Radioddity GA-5WB … The only Bluetooth an iPhone has for a TNC.
Also a "BLE UART" module (service FFE0, characteristic FFE1), as the Radtel RT-950 Pro with the Ferrite firmware
has: the Dart side finds which one the device offers and paces its writes for it.

The radio work is done by a *backend* (in the app: a Flet extension over universal_ble, aprs_kiss_app/ble_flet.py),
which scans, connects, writes the KISS bytes in pieces the link takes, and hands over what the TNC sends: in
pieces too, which the KISS decoder puts back together as from a serial line. Registered as the "ble" transport,
so the KISS logic in connection.py stays the same.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable
from typing import Protocol

from .ax25 import FEND, Frame, KissDecoder, kiss_frame
from .connection import Streams, TncSettings, register_transport

_LOGGER = logging.getLogger(__name__)

KISS_SERVICE = "00000001-ba2a-46c9-ae49-01b0961f68bb"


class Backend(Protocol):
    async def ready(self) -> bool: ...  # this build can do Bluetooth LE

    async def scan(self, seconds: float) -> list[dict]: ...  # [{"id", "name", "rssi", "kiss"}]

    async def connect(self, device_id: str, on_data: Callable[[bytes], None],
                      on_lost: Callable[[str], None]) -> dict: ...

    async def write(self, data: bytes) -> None: ...

    async def disconnect(self) -> None: ...


_backend: Backend | None = None
_active: _Writer | None = None
_closing: asyncio.Task | None = None
found: list[str] = []  # the devices of the last scan shown in the settings, "name (id)"
_scanned: list[dict] = []  # every device of the last scan, as the backend gave them
show_all = False  # also the devices that look like no TNC (a watch, earbuds, a phone): the settings' switch
_last_error = ""  # the last Bluetooth LE error put in the log, so the connection's retries do not repeat it


def _log_error(what: str, err: BaseException) -> None:
    """A Bluetooth LE failure in the log (app.log) once, not at every retry: the reason is the backend's own
    words, e.g. that the radio wants to be paired."""
    global _last_error
    text = f"{what}: {err}"
    if text != _last_error:
        _last_error = text
        _LOGGER.warning("%s", text)


def set_backend(backend: Backend) -> None:
    global _backend, _active, _closing, _last_error
    _backend = backend
    _active = None
    _closing = None
    _last_error = ""
    _scanned.clear()
    register_transport("ble", open_ble)


async def available() -> bool:
    if _backend is None:
        return False
    try:
        return await _backend.ready()
    except Exception:  # noqa: BLE001 - no extension in this build
        return False


def describe(device: dict) -> str:
    name = (device.get("name") or "").strip() or "?"
    return f"{name} ({device['id']})"


def device_id(text: str) -> str:
    """'ESP32 LoRa (AA:BB:CC:DD:EE:FF)' -> 'AA:BB:CC:DD:EE:FF'; an id on its own stays."""
    text = (text or "").strip()
    if text.endswith(")") and "(" in text:
        return text[text.rindex("(") + 1:-1].strip()
    return text


def _likely(device: dict) -> bool:
    """A TNC by what it advertises (the backend decides; one without that verdict: offering KISS)."""
    return bool(device.get("likely", device.get("kiss")))


def shown() -> list[str]:
    """The last scan's devices for the settings: the likely TNCs (KISS first, then by signal), and with `show_all`
    the others after them. Remembered in `found`."""
    likely = [describe(d) for d in _scanned if _likely(d)]
    others = [describe(d) for d in _scanned if not _likely(d)] if show_all else []
    found[:] = likely + others
    return list(found)


def set_show_all(on: bool) -> list[str]:
    global show_all
    show_all = bool(on)
    return shown()


def hidden() -> int:
    """How many devices of the last scan the list leaves out."""
    return 0 if show_all else sum(1 for d in _scanned if not _likely(d))


async def scan(seconds: float = 6) -> list[str]:
    """The devices around as "name (id)": the likely TNCs, or all of them with `show_all`; remembered in `found`."""
    if _backend is None:
        raise OSError("Bluetooth LE is not available here")
    devices = await _backend.scan(seconds)
    _scanned[:] = devices
    likely = [d for d in devices if _likely(d)]
    # the TNCs with what they advertise (a radio that leaves its KISS service out is listed by its name); the other
    # devices only counted, their names are nobody's business in a log sent with a bug report
    _LOGGER.info("Bluetooth LE scan: %d devices, %d look like a TNC%s", len(devices), len(likely),
                 "".join(f"; {describe(d)} advertises {', '.join(d.get('services') or []) or 'no services'}"
                         for d in likely))
    return shown()


class TextBridge:
    """Some LoRa APRS trackers (CA2RXU firmware, the Nordic UART service) send and take TNC2 text lines instead of
    KISS. The first bytes tell: a KISS frame starts with FEND. Text lines are turned into KISS frames for the engine,
    and our KISS frames into text lines for the tracker."""

    def __init__(self) -> None:
        self.text: bool | None = None  # not known until the device sends something
        self._buf = b""

    def incoming(self, data: bytes) -> bytes:
        if self.text is None and data.strip():
            self.text = not data.lstrip().startswith(bytes([FEND]))
            _LOGGER.info("Bluetooth LE TNC talks %s", "TNC2 text (LoRa)" if self.text else "KISS")
        if not self.text:
            return data
        self._buf += data
        out = b""
        while b"\n" in self._buf or b"\r" in self._buf:
            cut = min(i for i in (self._buf.find(b"\n"), self._buf.find(b"\r")) if i >= 0)
            line, self._buf = self._buf[:cut], self._buf[cut + 1:]
            text = line.decode("utf-8", "replace").strip()
            if text.startswith("<\xff\x01"):  # some LoRa firmwares prefix the radio's own header
                text = text[3:]
            if not text:
                continue
            try:
                out += kiss_frame(Frame.from_tnc2(text).encode())
            except ValueError as err:
                _LOGGER.debug("LoRa text line not understood (%s): %s", err, text)
        if len(self._buf) > 4096:
            self._buf = b""
        return out

    def outgoing(self, data: bytes) -> bytes:
        if not self.text:
            return data
        decoder = KissDecoder()
        lines = b""
        for payload in decoder.feed(data):
            try:
                lines += (Frame.decode(payload).tnc2() + "\n").encode("utf-8", "replace")
            except ValueError:
                continue
        return lines


class _Writer:
    """Just enough of asyncio.StreamWriter for KissConnection: write, drain, close."""

    def __init__(self, backend: Backend, bridge: TextBridge | None = None) -> None:
        self._backend = backend
        self._bridge = bridge
        self._pending = bytearray()
        self._closed = False

    def write(self, data: bytes) -> None:
        self._pending += data

    async def drain(self) -> None:
        if self._pending and not self._closed:
            data, self._pending = bytes(self._pending), bytearray()
            if self._bridge is not None:
                data = self._bridge.outgoing(data)
            if data:
                try:
                    await self._backend.write(data)
                except Exception as err:
                    _log_error("Writing to the Bluetooth LE TNC failed", err)
                    raise

    def close(self) -> None:
        global _active, _closing
        if not self._closed:
            self._closed = True
            if _active is self:
                _active = None
                task = asyncio.ensure_future(self._backend.disconnect())
                task.add_done_callback(lambda t: t.cancelled() or t.exception())
                _closing = task


async def open_ble(settings: TncSettings) -> Streams:
    global _active, _last_error
    if _backend is None or not await available():
        raise OSError("Bluetooth LE is not available in this version of the app")
    wanted = device_id(settings.device)
    if not wanted:
        raise OSError("No Bluetooth LE device chosen: pick one in Settings › Connection")
    if _active is not None:
        _active.close()
    if _closing is not None and not _closing.done():
        with contextlib.suppress(Exception):
            await _closing
    reader = asyncio.StreamReader()
    bridge = TextBridge()

    def on_data(data: bytes) -> None:
        if not reader.at_eof():
            reader.feed_data(bridge.incoming(data))

    def on_lost(reason: str) -> None:
        with contextlib.suppress(Exception):
            reader.set_exception(ConnectionResetError(reason or "Bluetooth LE TNC gone"))

    try:
        info = await _backend.connect(wanted, on_data, on_lost)
    except Exception as err:
        _log_error(f"Bluetooth LE TNC {settings.device} not connected", err)
        raise
    _last_error = ""
    _LOGGER.info("Bluetooth LE TNC connected: %s (MTU %s)", settings.device, (info or {}).get("mtu"))
    writer = _Writer(_backend, bridge)
    _active = writer
    return reader, writer
