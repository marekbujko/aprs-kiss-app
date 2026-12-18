"""Issue #6 follow-ups: Bluetooth serial ports back off, links that drop at once back off, the log says what was
connected and what came, a port with bytes but no KISS gets a hint, and serial ports open exclusively and in time."""

import asyncio
import sys
import threading
import time
import types
import unittest
from unittest import mock

from aprs_kiss_core import connection
from aprs_kiss_core.connection import KissConnection, TncSettings, describe_link, link_hint

ICOM = "/dev/cu.ICOMBTID-5200"


class DescribeTest(unittest.TestCase):
    def test_what_the_log_says(self):
        self.assertEqual(describe_link(TncSettings(kind="serial", device=ICOM, baudrate=9600), "darwin"),
                         f"serial {ICOM}, 9600 Bd, Bluetooth")
        self.assertEqual(describe_link(TncSettings(kind="serial", device="/dev/ttyUSB0", baudrate=38400), "linux"),
                         "serial /dev/ttyUSB0, 38400 Bd")
        self.assertEqual(describe_link(TncSettings(kind="tcp", host="localhost", port=8001)), "TCP localhost:8001")
        self.assertEqual(describe_link(TncSettings(kind="ble", device="UV-PRO (AA)")), "Bluetooth LE UV-PRO (AA)")
        self.assertEqual(describe_link(TncSettings(kind="bt", device="TNC3 (AA)")), "Bluetooth TNC3 (AA)")


class HintTest(unittest.TestCase):
    def conn(self, kind, device, bytes_in, frames_in, up=40.0):
        c = KissConnection(TncSettings(kind=kind, device=device), lambda _f: None)
        c.connected_since = time.time() - up
        c.bytes_in, c.frames_in = bytes_in, frames_in
        return c

    def hint(self, c, platform="darwin"):
        return link_hint(c, c._settings.kind, c._settings.device, platform, time.time())

    def test_silent_bluetooth_port(self):
        self.assertEqual(self.hint(self.conn("serial", ICOM, 0, 0)), "silent")
        self.assertIsNone(self.hint(self.conn("serial", "/dev/cu.usbserial-1", 0, 0)))  # a cable: nothing to say
        self.assertIsNone(self.hint(self.conn("serial", ICOM, 0, 0, up=5)))  # too early

    def test_bytes_but_no_kiss(self):
        for device, platform in ((ICOM, "darwin"), ("/dev/ttyUSB0", "linux"), ("COM3", "win32")):
            self.assertEqual(self.hint(self.conn("serial", device, 500, 0), platform), "no_kiss", device)
        self.assertIsNone(self.hint(self.conn("serial", ICOM, 500, 3)))  # frames come: fine
        self.assertIsNone(self.hint(self.conn("serial", ICOM, 50, 0)))  # a little noise only
        self.assertIsNone(self.hint(self.conn("ble", "UV-PRO", 500, 0)))  # no speed to set there
        self.assertIsNone(self.hint(self.conn("serial", ICOM, 500, 0, up=5)))


class BackoffTest(unittest.IsolatedAsyncioTestCase):
    async def tries_in(self, settings, seconds, platform="darwin"):
        tries = []

        async def missing(_settings):
            tries.append(time.monotonic())
            raise OSError("The serial port is not there")

        conn = KissConnection(settings, lambda _f: None)
        with mock.patch.dict(connection.TRANSPORTS, {"serial": missing}), \
                mock.patch.object(connection.sys, "platform", platform), \
                mock.patch.object(connection, "RECONNECT_MIN", 0.05), \
                mock.patch.object(connection, "RECONNECT_MAX", 0.4), \
                mock.patch.object(connection, "RECONNECT_LOCAL", 0.05):
            await conn.start()
            await asyncio.sleep(seconds)
            await conn.stop()
        return len(tries)

    async def test_mac_bluetooth_serial_port_backs_off(self):
        bluetooth = await self.tries_in(TncSettings(kind="serial", device=ICOM), 0.4)
        cable = await self.tries_in(TncSettings(kind="serial", device="/dev/cu.usbserial-1420"), 0.4)
        self.assertLessEqual(bluetooth, 4)  # 0.05, 0.1, 0.2 …
        self.assertGreaterEqual(cable, 6)  # a cable is still looked for often

    async def test_a_link_that_drops_at_once_backs_off(self):
        opens = []

        class Reader:
            async def read(self, _n):
                await asyncio.sleep(0.005)
                raise ConnectionResetError("radio hung up")

        class Writer:
            def write(self, _d):
                pass

            async def drain(self):
                pass

            def close(self):
                pass

        async def flapping(_settings):
            opens.append(time.monotonic())
            return Reader(), Writer()

        conn = KissConnection(TncSettings(kind="flap"), lambda _f: None)
        with mock.patch.dict(connection.TRANSPORTS, {"flap": flapping}), \
                mock.patch.object(connection, "RECONNECT_MIN", 0.05), \
                mock.patch.object(connection, "RECONNECT_MAX", 0.4), \
                self.assertLogs("aprs_kiss_core.connection", "INFO") as logs:
            await conn.start()
            await asyncio.sleep(0.45)
            await conn.stop()
        self.assertLessEqual(len(opens), 4)  # not every 0.05 s
        self.assertTrue(any("Connected to KISS TNC (flap)" in line for line in logs.output))
        self.assertTrue(any("connection lost after 0 s, 0 bytes, 0 frames: radio hung up" in line
                            for line in logs.output))

    async def test_a_link_that_brought_frames_reconnects_soon(self):
        opens = []

        class Reader:
            def __init__(self):
                self.sent = False

            async def read(self, _n):
                if not self.sent:
                    self.sent = True
                    return bytes([0xC0, 0x00]) + b"x" * 16 + bytes([0xC0])
                await asyncio.sleep(0.005)
                raise ConnectionResetError("gone")

        class Writer:
            def write(self, _d):
                pass

            async def drain(self):
                pass

            def close(self):
                pass

        async def working(_settings):
            opens.append(time.monotonic())
            return Reader(), Writer()

        conn = KissConnection(TncSettings(kind="ok"), lambda _f: None)
        with mock.patch.dict(connection.TRANSPORTS, {"ok": working}), \
                mock.patch.object(connection, "RECONNECT_MIN", 0.05), \
                mock.patch.object(connection, "RECONNECT_MAX", 0.4):
            await conn.start()
            await asyncio.sleep(0.45)
            await conn.stop()
        self.assertGreaterEqual(len(opens), 6)  # each one counted as a real link: short waits


class FakeSerialModule(types.ModuleType):
    def __init__(self, behaviour):
        super().__init__("serial")
        self.behaviour = behaviour
        self.calls = []

    def serial_for_url(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.behaviour(len(self.calls))


class SerialOpenTest(unittest.IsolatedAsyncioTestCase):
    async def open_with(self, behaviour, device="/dev/ttyUSB9"):
        try:
            import serial_asyncio_fast  # noqa: F401, PLC0415 - loaded with the real pyserial before it is faked
        except ImportError:
            self.skipTest("pyserial-asyncio-fast is not installed")
        fake = FakeSerialModule(behaviour)
        with mock.patch.dict(sys.modules, {"serial": fake}), \
                mock.patch.object(connection, "find_serial", lambda d: d), \
                mock.patch.object(connection, "SERIAL_LOCK_PAUSE", 0.01):
            try:
                await connection._open_serial(TncSettings(kind="serial", device=device, baudrate=9600))
            except OSError as err:
                return fake, str(err)
        return fake, None

    async def test_opened_exclusively(self):
        def locked(_n):
            raise OSError(35, "Could not exclusively lock port /dev/ttyUSB9: [Errno 35] Resource temporarily unavailable")

        fake, error = await self.open_with(locked)
        self.assertEqual(error, "The serial port /dev/ttyUSB9 is in use by another program")
        self.assertTrue(all(kw.get("exclusive") is True for _url, kw in fake.calls))
        self.assertEqual(len(fake.calls), connection.SERIAL_LOCK_TRIES)  # our own last port may still be closing

    async def test_a_port_that_never_opens_is_given_up_and_closed_later(self):
        release = threading.Event()
        closed = threading.Event()

        class Port:
            def close(self):
                closed.set()

        def slow(_n):
            release.wait(2)
            return Port()

        with mock.patch.object(connection, "SERIAL_OPEN_TIMEOUT", 0.05):
            _fake, error = await self.open_with(slow)
        self.assertIn("did not open within", error)
        release.set()
        for _ in range(100):
            if closed.is_set():
                break
            await asyncio.sleep(0.01)
        self.assertTrue(closed.is_set())  # it doesn't hold the radio (or its lock) after we gave up

    async def test_missing_port_said_plainly(self):
        def missing(_n):
            raise FileNotFoundError(2, "No such file or directory")

        _fake, error = await self.open_with(missing)
        self.assertEqual(error, "The serial port /dev/ttyUSB9 is not there")


class BluetoothOffTest(unittest.IsolatedAsyncioTestCase):
    async def test_waits_without_backing_off_and_counts_down(self):
        tries = []

        async def off(_settings):
            tries.append(time.monotonic())
            raise connection.BluetoothOff("Bluetooth is off: switch it on")

        conn = KissConnection(TncSettings(kind="bt", device="TNC3"), lambda _f: None)
        with mock.patch.dict(connection.TRANSPORTS, {"bt": off}), \
                mock.patch.object(connection, "RECONNECT_MIN", 0.05), \
                mock.patch.object(connection, "BLUETOOTH_OFF_POLL", 0.05):
            await conn.start()
            await asyncio.sleep(0.4)
            self.assertIsNotNone(conn.retry_in())
            await conn.stop()
        self.assertGreaterEqual(len(tries), 6)  # every 0.05 s, not 0.05, 0.1, 0.2 …
        self.assertIsNone(conn.retry_in())

    def test_the_ble_backends_words_count(self):
        self.assertTrue(connection.bluetooth_off(OSError("Exception: Bluetooth is off: switch it on")))
        self.assertFalse(connection.bluetooth_off(OSError("Could not connect")))

    def test_retry_in(self):
        conn = KissConnection(TncSettings(kind="tcp"), lambda _f: None)
        self.assertIsNone(conn.retry_in())
        conn.next_try_at = 100.0
        self.assertEqual(conn.retry_in(now=84.4), 16)
        self.assertEqual(conn.retry_in(now=200.0), 0)


class DiagnosticsTest(unittest.TestCase):
    def test_connected(self):
        conn = KissConnection(TncSettings(kind="serial", device=ICOM, baudrate=9600), lambda _f: None)
        conn.connected, conn.connected_since = True, 1000.0
        conn.bytes_in, conn.frames_in, conn.last_byte_at, conn.last_frame_at = 500, 0, 1095.0, None
        text = "\n".join(conn.diagnostics("darwin", now=1100.0))
        self.assertIn(f"Connection: serial {ICOM}, 9600 Bd, Bluetooth", text)
        self.assertIn("State: connected for 100 s", text)
        self.assertIn("500 bytes, 0 KISS frames", text)
        self.assertIn("Last byte: 5 s ago, last frame: never", text)
        self.assertIn("macOS Bluetooth serial port: yes", text)
        self.assertIn("Port lock: exclusive", text)

    def test_not_connected(self):
        conn = KissConnection(TncSettings(kind="tcp", host="localhost", port=8001), lambda _f: None)
        conn.last_error, conn.next_try_at = "Connection refused", 1016.0
        text = "\n".join(conn.diagnostics("linux", now=1000.0))
        self.assertIn("State: not connected (Connection refused), next try in 16 s", text)
        self.assertNotIn("Port lock", text)


if __name__ == "__main__":
    unittest.main()
