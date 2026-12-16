import asyncio
import unittest

from aprs_kiss_core import ble, connection
from aprs_kiss_core.ax25 import kiss_frame
from aprs_kiss_core.connection import KissConnection, TncSettings


class FakeBackend:
    """A BLE KISS TNC that sends in 20-byte pieces, as over a link with the smallest MTU."""

    def __init__(self, ready=True):
        self._ready = ready
        self.written = bytearray()
        self.connected_to = None
        self.disconnects = 0
        self.on_data = self.on_lost = None

    async def ready(self):
        return self._ready

    async def scan(self, seconds):
        return [{"id": "11:22", "name": "Phone", "rssi": -40, "kiss": False},
                {"id": "AA:BB", "name": "LoRa Tracker", "rssi": -70, "kiss": True}]

    async def connect(self, device_id, on_data, on_lost):
        self.connected_to, self.on_data, self.on_lost = device_id, on_data, on_lost
        return {"mtu": 23}

    async def write(self, data):
        self.written += data

    async def disconnect(self):
        self.disconnects += 1

    def send(self, data: bytes):
        for i in range(0, len(data), 20):
            self.on_data(data[i:i + 20])


class BleTest(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        ble._backend = None
        ble.found.clear()

    def test_device_id(self):
        self.assertEqual(ble.device_id("LoRa Tracker (AA:BB:CC:DD:EE:FF)"), "AA:BB:CC:DD:EE:FF")
        self.assertEqual(ble.device_id("3F2504E0-4F89-11D3-9A0C-0305E82C3301"), "3F2504E0-4F89-11D3-9A0C-0305E82C3301")
        self.assertEqual(ble.device_id(""), "")

    async def test_scan_lists_likely_tncs_and_the_rest_on_request(self):
        ble.set_backend(FakeBackend())
        self.addCleanup(ble.set_show_all, False)
        self.assertEqual(await ble.scan(1), ["LoRa Tracker (AA:BB)"])  # the phone looks like no TNC
        self.assertEqual(ble.hidden(), 1)
        self.assertEqual(ble.set_show_all(True), ["LoRa Tracker (AA:BB)", "Phone (11:22)"])  # no new scan
        self.assertEqual(ble.hidden(), 0)

    async def test_the_backends_verdict_counts(self):
        class Backend(FakeBackend):
            async def scan(self, seconds):
                return [{"id": "W", "name": "Apple Watch", "rssi": -30, "kiss": False, "likely": False},
                        {"id": "R", "name": "UV-PRO", "rssi": -60, "kiss": False, "likely": True, "services": []},
                        {"id": "T", "name": "TNC4", "rssi": -70, "kiss": True, "likely": True,
                         "services": [ble.KISS_SERVICE]}]

        ble.set_backend(Backend())
        with self.assertLogs("aprs_kiss_core.ble", "INFO") as logs:
            self.assertEqual(await ble.scan(1), ["UV-PRO (R)", "TNC4 (T)"])
        self.assertIn("3 devices, 2 look like a TNC", logs.output[0])
        self.assertIn("UV-PRO (R) advertises no services", logs.output[0])
        self.assertNotIn("Apple Watch", logs.output[0])  # other people's devices stay out of the log

    async def test_not_available_without_backend_or_extension(self):
        self.assertFalse(await ble.available())
        ble.set_backend(FakeBackend(ready=False))
        self.assertFalse(await ble.available())
        with self.assertRaises(OSError):
            await ble.open_ble(TncSettings(kind="ble", device="X (AA:BB)"))

    async def test_frames_in_pieces_both_ways(self):
        backend = FakeBackend()
        ble.set_backend(backend)
        frames = []
        conn = KissConnection(TncSettings(kind="ble", device="LoRa Tracker (AA:BB)"), frames.append)
        await conn.start()
        for _ in range(50):
            if conn.connected:
                break
            await asyncio.sleep(0.01)
        self.assertTrue(conn.connected)
        self.assertEqual(backend.connected_to, "AA:BB")
        long_frame = bytes(range(1, 120))  # several pieces, and one more frame in the same stream
        backend.send(kiss_frame(long_frame) + kiss_frame(b"short"))
        await asyncio.sleep(0.05)
        self.assertEqual(frames, [long_frame, b"short"])
        await conn.send(b"to the radio")
        self.assertEqual(bytes(backend.written), kiss_frame(b"to the radio"))
        await conn.stop()

    async def test_a_lost_link_is_reconnected(self):
        backend = FakeBackend()
        ble.set_backend(backend)
        conn = KissConnection(TncSettings(kind="ble", device="AA:BB"), lambda f: None)
        old = connection.RECONNECT_MIN
        connection.RECONNECT_MIN = 0.05
        try:
            await conn.start()
            await asyncio.sleep(0.05)
            first = backend.on_lost
            first("Bluetooth LE link lost")
            await asyncio.sleep(0.3)
            self.assertTrue(conn.connected)
            self.assertIsNot(backend.on_lost, first)  # connected again
            self.assertGreaterEqual(backend.disconnects, 1)
        finally:
            connection.RECONNECT_MIN = old
            await conn.stop()

    async def test_reconnect_waits_for_slow_disconnect_and_ignores_stale_writer(self):
        events = []

        class SlowDisconnectBackend(FakeBackend):
            async def connect(self, device_id, on_data, on_lost):
                events.append("connect_start")
                res = await super().connect(device_id, on_data, on_lost)
                events.append("connect_done")
                return res

            async def disconnect(self):
                events.append("disconnect_start")
                await asyncio.sleep(0.05)
                await super().disconnect()
                events.append("disconnect_done")

        backend = SlowDisconnectBackend()
        ble.set_backend(backend)
        _, w1 = await ble.open_ble(TncSettings(kind="ble", device="AA:BB"))
        w1.close()
        _, w2 = await ble.open_ble(TncSettings(kind="ble", device="AA:BB"))
        self.assertEqual(
            events,
            ["connect_start", "connect_done", "disconnect_start", "disconnect_done", "connect_start", "connect_done"],
        )
        # Closing the already-closed older writer must not touch the new connection
        w1.close()
        await asyncio.sleep(0.02)
        self.assertEqual(backend.disconnects, 1)
        w2.close()
        await asyncio.sleep(0.08)
        self.assertEqual(backend.disconnects, 2)


if __name__ == "__main__":
    unittest.main()


class BleErrorLogTest(unittest.IsolatedAsyncioTestCase):
    """Why a Bluetooth LE TNC failed goes to the log once (the connection retries quietly), e.g. pairing."""

    def tearDown(self):
        ble._backend = None

    async def test_connect_failure_logged_once(self):
        class Failing(FakeBackend):
            async def connect(self, device_id, on_data, on_lost):
                raise OSError("The Bluetooth LE TNC hung up while connecting: it may remember an old pairing")

        ble.set_backend(Failing())
        settings = TncSettings(kind="ble", device="UV-PRO (AA:BB)")
        with self.assertLogs("aprs_kiss_core.ble", "WARNING") as logs:
            for _ in range(3):
                with self.assertRaises(OSError):
                    await ble.open_ble(settings)
        self.assertEqual(len(logs.output), 1)
        self.assertIn("UV-PRO (AA:BB) not connected: The Bluetooth LE TNC hung up", logs.output[0])

    async def test_write_failure_logged_and_raised(self):
        class Unpaired(FakeBackend):
            async def write(self, data):
                raise OSError("The Bluetooth LE TNC wants to be paired, and pairing did not happen")

        ble.set_backend(Unpaired())
        _reader, writer = await ble.open_ble(TncSettings(kind="ble", device="UV-PRO (AA:BB)"))
        writer.write(kiss_frame(b"x"))
        with self.assertLogs("aprs_kiss_core.ble", "WARNING") as logs, self.assertRaises(OSError):
            await writer.drain()
        self.assertIn("wants to be paired", logs.output[0])

    async def test_a_new_failure_after_success_is_logged_again(self):
        class Flaky(FakeBackend):
            fail = True

            async def connect(self, device_id, on_data, on_lost):
                if self.fail:
                    raise OSError("hung up")
                return await super().connect(device_id, on_data, on_lost)

        backend = Flaky()
        ble.set_backend(backend)
        settings = TncSettings(kind="ble", device="UV-PRO (AA:BB)")
        with self.assertLogs("aprs_kiss_core.ble", "WARNING") as logs:
            with self.assertRaises(OSError):
                await ble.open_ble(settings)
            backend.fail = False
            await ble.open_ble(settings)
            backend.fail = True
            with self.assertRaises(OSError):
                await ble.open_ble(settings)
        self.assertEqual(len(logs.output), 2)


class FletEventTypesTest(unittest.TestCase):
    """Flet finds an event's type from the handler's annotation when it fires; postponed annotations
    (from __future__ import annotations) left it a plain string and every BLE event crashed the app."""

    def test_events_resolve(self):
        try:
            from flet.controls.control_event import get_event_field_type
            from aprs_kiss_app.ble_flet import BleKiss
        except ImportError:
            self.skipTest("flet not installed")
        control = BleKiss()
        for name in ("on_data", "on_lost"):
            self.assertIsNotNone(get_event_field_type(control, name))
