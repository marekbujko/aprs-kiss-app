"""gpsd as the source of our position: its JSON reports, a TCP connection to it and the engine's own position."""

import asyncio
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core import gps  # noqa: E402
from aprs_kiss_core.config import Config  # noqa: E402
from aprs_kiss_core.engine import Engine  # noqa: E402

VERSION = {"class": "VERSION", "release": "3.25", "proto_major": 3, "proto_minor": 15}
DEVICES = {"class": "DEVICES", "devices": [{"class": "DEVICE", "path": "/dev/ttyACM0", "driver": "u-blox"}]}
TPV_3D = {"class": "TPV", "device": "/dev/ttyACM0", "mode": 3, "lat": 35.9606, "lon": -83.9207,
          "altHAE": 280.1, "altMSL": 300.5, "speed": 12.5, "track": 271.3, "eph": 4.2}
SKY = {"class": "SKY", "satellites": [{"PRN": 1, "used": True}, {"PRN": 4, "used": False}, {"PRN": 9, "used": True}]}


class ParseTest(unittest.TestCase):
    def test_3d_fix(self):
        fix = gps.GpsFix()
        self.assertTrue(gps.parse_gpsd(TPV_3D, fix, now=100.0))
        self.assertEqual((fix.latitude, fix.longitude), (35.9606, -83.9207))
        self.assertEqual(fix.altitude_m, 300.5)  # above the sea, not the ellipsoid
        self.assertEqual(fix.speed_kmh, 45.0)  # 12.5 m/s
        self.assertEqual(fix.course, 271.3)
        self.assertEqual(fix.accuracy_m, 4.2)
        self.assertTrue(fix.usable(now=105.0))
        self.assertFalse(fix.usable(now=200.0))

    def test_2d_fix_has_no_altitude_and_old_gpsd_alt(self):
        fix = gps.GpsFix()
        gps.parse_gpsd({"class": "TPV", "mode": 2, "lat": 1.0, "lon": 2.0, "alt": 50.0, "epx": 3.0, "epy": 7.0}, fix)
        self.assertTrue(fix.valid)
        self.assertIsNone(fix.altitude_m)
        self.assertEqual(fix.accuracy_m, 7.0)
        gps.parse_gpsd({"class": "TPV", "mode": 3, "lat": 1.0, "lon": 2.0, "alt": 50.0}, fix)
        self.assertEqual(fix.altitude_m, 50.0)  # gpsd before 3.20 has only "alt"

    def test_standing_still_has_no_course(self):
        fix = gps.GpsFix()
        gps.parse_gpsd({**TPV_3D, "speed": 0.0}, fix)
        self.assertIsNone(fix.course)

    def test_no_fix(self):
        fix = gps.GpsFix()
        gps.parse_gpsd(TPV_3D, fix, now=100.0)
        self.assertTrue(gps.parse_gpsd({"class": "TPV", "mode": 1}, fix, now=101.0))
        self.assertFalse(fix.usable(now=101.0))

    def test_satellites(self):
        fix = gps.GpsFix()
        self.assertFalse(gps.parse_gpsd(SKY, fix))
        self.assertEqual(fix.satellites, 2)
        gps.parse_gpsd({"class": "SKY", "uSat": 11, "satellites": []}, fix)
        self.assertEqual(fix.satellites, 11)

    def test_other_reports(self):
        fix = gps.GpsFix()
        for report in (VERSION, DEVICES, {"class": "WATCH"}, {}):
            self.assertFalse(gps.parse_gpsd(report, fix))


class FakeGpsd:
    """A gpsd on a free local port: sends VERSION, waits for ?WATCH, then the given reports."""

    def __init__(self, reports):
        self.reports, self.watch = reports, b""

    async def __aenter__(self):
        self.server = await asyncio.start_server(self._client, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *_exc):
        self.server.close()
        await self.server.wait_closed()

    async def _client(self, reader, writer):
        writer.write((json.dumps(VERSION) + "\r\n").encode())
        self.watch = await reader.readline()
        for report in self.reports:
            writer.write((report if isinstance(report, str) else json.dumps(report)).encode() + b"\r\n")
        await writer.drain()
        await reader.read()  # until the app closes it
        writer.close()


class ReaderTest(unittest.IsolatedAsyncioTestCase):
    async def test_watches_and_reads_fixes(self):
        async with FakeGpsd([DEVICES, SKY, "not json", TPV_3D]) as server:
            fixes, states = [], []
            reader = gps.GpsdReader("127.0.0.1", server.port, lambda f: fixes.append((f.latitude, f.satellites)),
                                    lambda: states.append(1))
            await reader.start()
            for _ in range(100):
                if fixes:
                    break
                await asyncio.sleep(0.02)
            self.assertTrue(reader.connected)
            self.assertEqual(reader.last_error, "")
            await reader.stop()
        self.assertIn(b"?WATCH=", server.watch)
        self.assertEqual(json.loads(server.watch.split(b"=", 1)[1].rstrip(b";\r\n")), {"enable": True, "json": True})
        self.assertEqual(fixes, [(35.9606, 2)])
        self.assertFalse(reader.connected)
        self.assertTrue(states)

    async def test_no_device(self):
        async with FakeGpsd([{"class": "DEVICES", "devices": []}]) as server:
            reader = gps.GpsdReader("127.0.0.1", server.port, lambda f: None)
            await reader.start()
            for _ in range(100):
                if reader.last_error:
                    break
                await asyncio.sleep(0.02)
            await reader.stop()
        self.assertIn("no GPS device", reader.last_error)

    async def test_nobody_listening(self):
        async def refuse(_host, _port):
            raise ConnectionRefusedError("Connection refused")

        reader = gps.GpsdReader("localhost", 2947, lambda f: None, opener=refuse)
        await reader.start()
        await asyncio.sleep(0.05)
        await reader.stop()
        self.assertFalse(reader.connected)
        self.assertIn("gpsd localhost:2947", reader.last_error)
        self.assertIn("refused", reader.last_error)


class ConnectingTest(unittest.IsolatedAsyncioTestCase):
    async def test_connecting_shows_until_gpsd_answers(self):
        gate = asyncio.Event()
        states = []

        async def slow(_host, _port):
            await gate.wait()
            raise ConnectionRefusedError("Connection refused")

        reader = gps.GpsdReader("pi.local", 2947, lambda f: None, lambda: states.append(
            (reader.connecting, reader.connected, reader.last_error)), opener=slow)
        await reader.start()
        await asyncio.sleep(0.02)
        self.assertTrue(reader.connecting)
        self.assertFalse(reader.connected)
        gate.set()
        await asyncio.sleep(0.02)
        self.assertFalse(reader.connecting)
        self.assertIn("refused", reader.last_error)
        await reader.stop()
        self.assertFalse(reader.connecting)
        self.assertEqual(states[0], (True, False, ""))
        self.assertEqual(states[1], (False, False, "gpsd pi.local:2947: connection refused – is gpsd running?"))

    def test_reasons_in_words(self):
        import errno
        import socket
        refused = errno.ECONNREFUSED  # 61 on macOS, 111 on Linux
        self.assertEqual(gps._why(OSError(f"Multiple exceptions: [Errno {refused}] Connect call failed ('::1', 2947), "
                                          f"[Errno {refused}] Connect call failed ('127.0.0.1', 2947)")),
                         "connection refused – is gpsd running?")
        self.assertEqual(gps._why(socket.gaierror(8, "nodename nor servname provided")), "unknown host")
        self.assertEqual(gps._why(asyncio.TimeoutError()), "no answer")


class EngineGpsdTest(unittest.TestCase):
    def engine(self, **kw):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Engine(Config(callsign="KI4HDU-9", latitude=50.0, longitude=14.0, **kw).validate(), pathlib.Path(tmp.name))

    def test_defaults(self):
        conf = Config().validate()
        self.assertEqual((conf.gpsd_host, conf.gpsd_port), ("localhost", 2947))
        self.assertEqual(Config(gps_source="nonsense").validate().gps_source, "manual")
        with self.assertRaises(ValueError):
            Config(gpsd_port=70000).validate()

    def test_gpsd_position(self):
        eng = self.engine(gps_source="gpsd", gpsd_host=" pi.local ", gpsd_port=2948)
        self.assertIsInstance(eng.gps, gps.GpsdReader)
        self.assertEqual(eng.gps.where, "pi.local:2948")
        self.assertEqual(eng.my_position(), (50.0, 14.0))  # no fix yet: the typed one
        gps.parse_gpsd(TPV_3D, eng.gps.fix)
        self.assertEqual(eng.my_position(), (35.9606, -83.9207))
        self.assertEqual(eng._position_comment("x"), "271/024/A=000986 x")  # 45 km/h = 24 kn, 300.5 m
        st = eng.status()["gps"]
        self.assertTrue(st["fix"])
        self.assertEqual(st["gpsd"], "pi.local:2948")
        self.assertFalse(st["phone"])
        self.assertFalse(st["connecting"])  # not started


if __name__ == "__main__":
    unittest.main()
