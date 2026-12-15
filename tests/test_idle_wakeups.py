"""Tests for event-driven engine loops and dirty-checked heard saves."""

import asyncio
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core import engine as engine_mod  # noqa: E402
from aprs_kiss_core.config import Config  # noqa: E402


class IdleWakeupsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = pathlib.Path(self._tmp.name)
        conf = Config(callsign="OK1SIM-7", latitude=50.0, longitude=14.0, disclaimer_accepted=True).validate()
        self.engine = engine_mod.Engine(conf, self.folder)

    def tearDown(self):
        self._tmp.cleanup()

    async def test_heard_save_loop_skips_when_clean(self):
        calls = []

        async def fake_save():
            self.engine._heard_dirty = False
            calls.append("saved")

        self.engine.save_heard = fake_save  # type: ignore[method-assign]
        sleeps = 0

        async def fake_sleep(_s):
            nonlocal sleeps
            sleeps += 1
            if sleeps == 2:
                self.engine._station_heard({"call": "N3CALL"}, "rf", None)
            elif sleeps >= 3:
                raise asyncio.CancelledError

        with mock.patch("aprs_kiss_core.engine.asyncio.sleep", side_effect=fake_sleep):
            with self.assertRaises(asyncio.CancelledError):
                await self.engine._heard_save_loop()
        self.assertEqual(calls, ["saved"])

    async def test_tracker_loop_waits_until_enabled(self):
        ticks = []

        async def fake_tick():
            ticks.append(1)

        self.engine.tracker_tick = fake_tick  # type: ignore[method-assign]
        with mock.patch.object(self.engine, "TRACKER_TICK", 0.01):
            task = asyncio.create_task(self.engine._tracker_loop())
            await asyncio.sleep(0.05)
            self.assertEqual(ticks, [])
            self.assertIsNotNone(self.engine._tracker_wake)
            self.engine.set_tracking(True)
            await asyncio.sleep(0.05)
            self.assertGreaterEqual(len(ticks), 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

    async def test_bulletin_loop_waits_when_empty_and_wakes_on_activity(self):
        ticks = []

        async def fake_bln():
            ticks.append("bln")
            return 0

        async def fake_obj():
            ticks.append("obj")
            return 0

        self.engine.bulletin_tick = fake_bln  # type: ignore[method-assign]
        self.engine.object_tick = fake_obj  # type: ignore[method-assign]
        with mock.patch.object(self.engine, "BULLETIN_TICK", 0.01):
            task = asyncio.create_task(self.engine._bulletin_loop())
            await asyncio.sleep(0.05)
            self.assertEqual(ticks, [])
            self.assertIsNotNone(self.engine._bulletin_wake)
            self.engine.board.start("BLN1", "Net tonight", "both", 1.0, 1000.0)
            self.engine._wake_bulletin()
            await asyncio.sleep(0.05)
            self.assertIn("bln", ticks)
            self.assertIn("obj", ticks)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task


if __name__ == "__main__":
    unittest.main()
