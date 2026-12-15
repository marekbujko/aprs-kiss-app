"""The log says what the tracker does: each position sent (and where), each one refused (and why), and what it
waits for – once per change, not every tick. A drive with no beacons can then be explained from the log."""

import pathlib
import tempfile
import types
import unittest
from unittest import mock

from aprs_kiss_core.config import Config
from aprs_kiss_core.engine import Engine

LOGGER = "aprs_kiss_core.engine"


class TrackerLogTest(unittest.IsolatedAsyncioTestCase):
    def engine(self, **conf) -> Engine:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        eng = Engine(Config(callsign="OK1SIM-7", gps_source="phone", tracker_minutes=2, **conf).validate(),
                     pathlib.Path(tmp.name))
        eng.station.send_position = mock.AsyncMock()
        return eng

    def internet(self, eng: Engine, connected=True, verified=True) -> types.SimpleNamespace:
        """APRS-IS without a network: connected or not, the login verified or not."""
        eng.aprsis = types.SimpleNamespace(connected=connected, verified=verified, last_error=None,
                                           last_heard=None, send=mock.AsyncMock(return_value=True),
                                           set_filter=lambda _f: None)
        eng.station.send_is = eng._send_own_to_is
        del eng.station.send_position  # the real one: the packet goes to the fake APRS-IS above
        return eng.aprsis

    async def test_waits_are_logged_once_each_then_the_beacon_by_radio(self):
        eng = self.engine()
        eng.set_tracking(True)
        with self.assertLogs(LOGGER, "INFO") as logs:
            await eng.tracker_tick(1000)
            await eng.tracker_tick(1002)  # still no GPS: nothing new in the log
            eng.gps.push(49.75, 13.38, speed_ms=15.0, course=88.0)
            await eng.tracker_tick(1004)
            await eng.tracker_tick(1006)  # still nothing to send with
            eng.station.tx_enabled = True
            self.assertEqual(await eng.tracker_tick(1008), "start")
        lines = [r.getMessage() for r in logs.records]
        self.assertEqual(len(lines), 4, lines)
        self.assertTrue(lines[0].startswith("Tracker waiting: a GPS fix"), lines[0])
        self.assertIn("a way to send: transmitting off; APRS-IS", lines[1])
        self.assertTrue(lines[2].startswith("Tracker ready"), lines[2])
        self.assertTrue(lines[3].startswith("Position sent (tracker: start) by radio: GPS fix"), lines[3])

    async def test_over_aprsis_and_a_refusal_with_its_reason(self):
        eng = self.engine(beacon_is=True)
        net = self.internet(eng, verified=False)  # connected, but the server did not accept the login
        eng.set_tracking(True)
        eng.gps.push(49.75, 13.38, speed_ms=15.0, course=88.0)
        with self.assertLogs(LOGGER, "INFO") as logs:
            self.assertIsNone(await eng.tracker_tick(1000))
            self.assertIsNone(await eng.tracker_tick(1002))  # the same refusal: not again within a minute
        refused = [r.getMessage() for r in logs.records if r.getMessage().startswith("Position not sent")]
        self.assertEqual(len(refused), 1, refused)
        self.assertIn("login NOT verified", refused[0])
        net.verified = True
        with self.assertLogs(LOGGER, "INFO") as logs:
            self.assertEqual(await eng.tracker_tick(1004), "start")
        self.assertIn("over APRS-IS", logs.records[-1].getMessage())
        net.send.assert_awaited()

    async def test_transmitting_on_without_a_tnc_still_goes_over_aprsis(self):
        """TX on, but no TNC connected: the APRS-IS copy goes out, so the position counts as sent (the tracker
        keeps its pace) and the log says the radio did not get it – not "Position not sent"."""
        eng = self.engine(beacon_is=True)
        net = self.internet(eng)
        eng.station.tx_enabled = True  # no TNC: the radio part fails with "KISS TNC is not connected"
        eng.set_tracking(True)
        eng.gps.push(49.75, 13.38, speed_ms=15.0, course=88.0)
        with self.assertLogs(LOGGER, "INFO") as logs:
            self.assertEqual(await eng.tracker_tick(1000), "start")
        sent = logs.records[-1].getMessage()
        self.assertTrue(sent.startswith("Position sent (tracker: start) over APRS-IS, not by radio ("), sent)
        self.assertIn("not connected", sent)
        net.send.assert_awaited_once()
        self.assertEqual(eng.station.stats["refused"], 0)
        self.assertEqual(eng.station.stats["sent"], 0)

    async def test_transmitting_on_without_a_tnc_or_aprsis_is_refused(self):
        eng = self.engine(beacon_is=True)
        self.internet(eng, connected=False)
        eng.aprsis.send = mock.AsyncMock(return_value=False)
        eng.station.tx_enabled = True
        eng.set_tracking(True)
        eng.gps.push(49.75, 13.38, speed_ms=15.0, course=88.0)
        with self.assertLogs(LOGGER, "INFO") as logs:
            self.assertIsNone(await eng.tracker_tick(1000))
        refused = [r.getMessage() for r in logs.records if r.getMessage().startswith("Position not sent")]
        self.assertEqual(len(refused), 1, [r.getMessage() for r in logs.records])
        self.assertIn("not connected", refused[0])

    async def test_aprsis_state_in_words(self):
        eng = self.engine(beacon_is=False)
        self.assertEqual(eng.is_state(), "APRS-IS beaconing off")
        eng = self.engine(beacon_is=True)
        net = self.internet(eng, connected=False)
        net.last_error = "TimeoutError"
        self.assertIn("not connected (last error: TimeoutError)", eng.is_state())


if __name__ == "__main__":
    unittest.main()
