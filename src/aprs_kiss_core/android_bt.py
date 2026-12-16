"""A TNC over classic Bluetooth (the serial port profile, SPP), for the Android app.

Bluetooth TNCs and radios with a KISS TNC inside (Mobilinkd TNC3, BTECH UV-Pro, Vero VR-N76, …) pair
with the phone in Android's Bluetooth settings; the app then lists the paired devices and opens an
RFCOMM socket to the chosen one, reached from Python with pyjnius like the USB driver.

Bluetooth Low Energy-only TNCs are not covered: they need GATT, not a serial socket.

Registered as the "bt" transport, so the KISS logic in connection.py stays the same.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
import time

from . import android_usb
from .connection import BluetoothOff, Streams, TncSettings, register_transport

_LOGGER = logging.getLogger(__name__)

SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"  # the serial port profile
CONNECT_PERMISSION = "android.permission.BLUETOOTH_CONNECT"  # Android 12 and later ask the user for it
PERMISSION_WAIT = 60.0
READ_SIZE = 1024
FALLBACK_CHANNEL = 1  # RFCOMM channel tried directly when neither SPP socket connects (a missing or wrong SDP record)
SCAN_CHANNELS = range(1, 31)  # every RFCOMM channel there is
SCAN_CONNECT_WAIT = 8.0  # per channel; a socket still connecting after this is closed
SCAN_LISTEN = 3.0  # per open channel: how long to listen for bytes (nothing is ever sent)
BOND_STATES = {10: "not bonded", 11: "bonding", 12: "bonded"}
DEVICE_TYPES = {0: "unknown", 1: "classic", 2: "LE", 3: "dual (classic and LE)"}


def available() -> bool:
    return android_usb.available()


def _jnius():
    return android_usb._jnius()


def _sdk() -> int:
    return int(_jnius().autoclass("android.os.Build$VERSION").SDK_INT)


def _adapter():
    jnius = _jnius()
    manager = jnius.cast("android.bluetooth.BluetoothManager", android_usb._activity().getSystemService("bluetooth"))
    adapter = manager.getAdapter() if manager else None
    if adapter is None:
        raise OSError("This phone has no Bluetooth")
    return adapter


def _allowed() -> bool:
    if _sdk() < 31:
        return True  # before Android 12 the install-time BLUETOOTH permission is enough
    return android_usb._activity().checkSelfPermission(CONNECT_PERMISSION) == 0


async def _permission() -> None:
    """Android 12+: ask the user once ("Nearby devices") and wait for the answer."""
    if _allowed():
        return
    android_usb._activity().requestPermissions([CONNECT_PERMISSION], 4711)
    deadline = time.monotonic() + PERMISSION_WAIT
    while time.monotonic() < deadline:
        await asyncio.sleep(0.5)
        if _allowed():
            return
    raise OSError("Not allowed to use Bluetooth: allow \"Nearby devices\" for the app")


def _describe(device) -> str:
    return f"{device.getName() or '?'} ({device.getAddress()})"


def _paired(adapter) -> list:
    jnius = _jnius()
    return [jnius.cast("android.bluetooth.BluetoothDevice", d) for d in adapter.getBondedDevices().toArray()]


def list_devices() -> list[str]:
    """The paired Bluetooth devices, "name (address)", for the settings (empty without the permission)."""
    if not available():
        return []
    with contextlib.suppress(Exception):
        if not _allowed():
            android_usb._activity().requestPermissions([CONNECT_PERMISSION], 4711)  # asked; listed next time
            return []
        adapter = _adapter()
        return [_describe(d) for d in _paired(adapter)]
    return []


def address_of(text: str) -> str:
    """'TNC3 (00:11:22:33:44:55)' -> '00:11:22:33:44:55'; an address on its own stays."""
    text = (text or "").strip()
    if text.endswith(")") and "(" in text:
        return text[text.rindex("(") + 1:-1].strip()
    return text


class BtSerial:
    """One RFCOMM socket; blocking calls, run from threads."""

    def __init__(self, adapter, device) -> None:
        jnius = _jnius()
        uuid = jnius.autoclass("java.util.UUID").fromString(SPP_UUID)
        with contextlib.suppress(Exception):
            adapter.cancelDiscovery()  # a running discovery slows a connection down a lot
        last = None
        self.socket = None
        self.how = ""  # which of the ways below connected, for the log
        # the secure socket first; some TNCs (no PIN, older modules) only take the insecure one; last, RFCOMM
        # channel 1 directly, for a radio whose service record (SDP) is missing or wrong
        ways = (("SPP", lambda: device.createRfcommSocketToServiceRecord(uuid)),
                ("SPP, insecure", lambda: device.createInsecureRfcommSocketToServiceRecord(uuid)),
                (f"RFCOMM channel {FALLBACK_CHANNEL}", lambda: _channel_socket(device, FALLBACK_CHANNEL)))
        for how, make in ways:
            sock = None
            try:
                sock = make()
                sock.connect()
                self.socket, self.how = sock, how
                break
            except Exception as err:  # noqa: BLE001 - JavaException: try the next way
                if last is None or sock is not None:  # the first reason, or one from a socket that was made
                    last = err
                if sock is not None:
                    with contextlib.suppress(Exception):
                        sock.close()
        if self.socket is None:
            raise OSError(f"Could not connect to {_describe(device)}: {last}")
        try:
            self.input = self.socket.getInputStream()
            self.output = self.socket.getOutputStream()
        except Exception:
            self.close()
            raise

    def read(self) -> bytes | None:
        """Bytes received (blocks until some come); None when the stream ended. A dropped link raises
        ConnectionError with Android's own words ("Software caused connection abort", "bt socket closed …")."""
        buf = bytearray(READ_SIZE)
        try:
            n = self.input.read(buf, 0, READ_SIZE)
        except Exception as err:  # noqa: BLE001 - JavaException (IOException): the link dropped
            raise ConnectionError(f"Bluetooth TNC gone: {err}") from err
        return bytes(buf[:n]) if n and n > 0 else None

    def write(self, data: bytes) -> None:
        self.output.write(bytearray(data), 0, len(data))
        self.output.flush()

    def close(self) -> None:
        sock, self.socket = self.socket, None
        if sock is not None:
            with contextlib.suppress(Exception):
                sock.close()


def _find(settings_device: str):
    """The paired device the settings name, or None."""
    want = address_of(settings_device)
    return next((d for d in _paired(_adapter()) if want and want.upper() in (d.getAddress().upper(),
                                                                         (d.getName() or "").upper())), None)


def device_info(settings_device: str) -> list[str]:
    """What Android knows about the chosen device, for the link details: name, bond state, type, the services its
    last SDP query showed. Plain English lines, like app.log."""
    if not available():
        return []
    lines = []
    try:
        device = _find(settings_device)
        if device is None:
            return [f"Bluetooth device: {settings_device or '?'} is not paired"]
        lines.append(f"Bluetooth device: {_describe(device)}")
        with contextlib.suppress(Exception):
            lines.append(f"Bond: {BOND_STATES.get(int(device.getBondState()), device.getBondState())}")
        with contextlib.suppress(Exception):
            lines.append(f"Type: {DEVICE_TYPES.get(int(device.getType()), device.getType())}")
        with contextlib.suppress(Exception):
            uuids = device.getUuids()
            lines.append("Services (SDP): " + (", ".join(str(u.toString()) for u in uuids) if uuids else "none known"))
    except Exception as err:  # noqa: BLE001 - details, never worth an error of their own
        lines.append(f"Bluetooth device: not readable ({err})")
    return lines


def _probe_channel(device, channel: int, stop: threading.Event) -> str:
    """Connect to one RFCOMM channel and listen for SCAN_LISTEN seconds. Receive only: nothing is written, so a
    radio's TNC never gets a frame to transmit."""
    try:
        sock = _channel_socket(device, channel)
    except Exception as err:  # noqa: BLE001
        return f"ch {channel}: no socket ({err})"
    done = threading.Event()
    failure: list[BaseException] = []

    def connect() -> None:
        try:
            sock.connect()
        except Exception as err:  # noqa: BLE001
            failure.append(err)
        finally:
            done.set()

    threading.Thread(target=connect, daemon=True).start()
    try:
        if not done.wait(SCAN_CONNECT_WAIT):
            return f"ch {channel}: no answer in {SCAN_CONNECT_WAIT:.0f} s"
        if failure:
            return f"ch {channel}: closed"
        stream, got = sock.getInputStream(), 0
        deadline = time.monotonic() + SCAN_LISTEN
        while time.monotonic() < deadline and not stop.is_set():
            n = int(stream.available() or 0)
            if n > 0:
                got += len(bytes(_read(stream, n)))
            time.sleep(0.1)
        return f"ch {channel}: OPEN, {got} bytes in {SCAN_LISTEN:.0f} s"
    finally:
        with contextlib.suppress(Exception):
            sock.close()  # also ends a connect still waiting


def _read(stream, n: int) -> bytes:
    buf = bytearray(min(n, READ_SIZE))
    got = stream.read(buf, 0, len(buf))
    return bytes(buf[:got]) if got and got > 0 else b""


def scan_channels(settings_device: str, progress, stop: threading.Event) -> list[str]:
    """Try every RFCOMM channel of the chosen device, receive only: which ones open, and which bring bytes (the KISS
    TNC's channel). Blocking – run it in a thread, with the TNC connection stopped (one link at a time)."""
    device = _find(settings_device)
    if device is None:
        raise OSError(f"The Bluetooth device {settings_device or '?'} is not paired")
    with contextlib.suppress(Exception):
        _adapter().cancelDiscovery()
    results = []
    for channel in SCAN_CHANNELS:
        if stop.is_set():
            results.append("stopped")
            break
        progress(channel)
        results.append(_probe_channel(device, channel, stop))
        _LOGGER.info("Bluetooth channel scan %s: %s", _describe(device), results[-1])
    with contextlib.suppress(Exception):
        _jnius().detach()
    return results


def _channel_socket(device, channel: int):
    """BluetoothDevice.createRfcommSocket(channel): not public API, reached by reflection as other APRS apps do."""
    jnius = _jnius()
    integer = jnius.autoclass("java.lang.Integer")
    method = device.getClass().getMethod("createRfcommSocket", [integer.TYPE])
    return jnius.cast("android.bluetooth.BluetoothSocket", method.invoke(device, [integer(channel)]))


class _Writer:
    """Just enough of asyncio.StreamWriter for KissConnection: write, drain, close."""

    def __init__(self, port: BtSerial, stop: threading.Event) -> None:
        self._port, self._stop = port, stop
        self._pending = bytearray()

    def write(self, data: bytes) -> None:
        self._pending += data

    async def drain(self) -> None:
        if self._pending:
            data, self._pending = bytes(self._pending), bytearray()
            await asyncio.to_thread(self._port.write, data)

    def close(self) -> None:
        self._stop.set()
        self._port.close()  # unblocks the reading thread


async def open_bt(settings: TncSettings) -> Streams:
    await _permission()
    adapter = _adapter()
    if not adapter.isEnabled():
        raise BluetoothOff("Bluetooth is off: switch it on")
    devices = _paired(adapter)
    if not devices:
        raise OSError("No paired Bluetooth device: pair the TNC in Android's Bluetooth settings first")
    want = address_of(settings.device)
    device = next((d for d in devices if want and want.upper() in (d.getAddress().upper(), (d.getName() or "").upper())),
                  None)
    if device is None:
        raise OSError(f"The Bluetooth device {settings.device or '?'} is not paired")
    port = await asyncio.to_thread(BtSerial, adapter, device)
    _LOGGER.info("Bluetooth TNC connected: %s (%s)", _describe(device), getattr(port, "how", "SPP"))

    loop = asyncio.get_running_loop()
    reader = asyncio.StreamReader()
    stop = threading.Event()

    def pump() -> None:
        def post(fn, *args) -> None:
            if not loop.is_closed():
                with contextlib.suppress(RuntimeError):
                    loop.call_soon_threadsafe(fn, *args)

        try:
            while not stop.is_set():
                chunk = port.read()
                if chunk is None:
                    if not stop.is_set():
                        post(reader.set_exception, ConnectionResetError("Bluetooth TNC gone: the stream ended"))
                    return
                post(reader.feed_data, chunk)
        except Exception as err:  # noqa: BLE001 - reported to the connection, which reconnects
            if not stop.is_set():
                post(reader.set_exception, ConnectionError(str(err) or type(err).__name__))
        finally:
            port.close()
            with contextlib.suppress(Exception):
                _jnius().detach()

    threading.Thread(target=pump, name="aprs_kiss_bt", daemon=True).start()
    return reader, _Writer(port, stop)


def register() -> bool:
    """Offer the "bt" connection when running on Android."""
    if available():
        register_transport("bt", open_bt)
        return True
    return False
