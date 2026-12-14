"""Settings › Keep the screen on, with the new choice: while plugged in."""

import asyncio
import json
import pathlib
import sys
import tempfile
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_app import keep_screen  # noqa: E402
from aprs_kiss_core.config import Config, load_config, save_config  # noqa: E402

try:
    from aprs_kiss_app.app import App  # noqa: E402
except ImportError:
    App = None


class LogicTest(unittest.TestCase):
    def test_power_states(self):
        for state in ("charging", "connectedNotCharging", "full"):
            self.assertIs(keep_screen.plugged_in(state), True, state)
        self.assertIs(keep_screen.plugged_in("discharging"), False)
        self.assertIsNone(keep_screen.plugged_in("unknown"))
        self.assertIsNone(keep_screen.plugged_in(None))

    def test_wanted(self):
        w = keep_screen.wanted
        self.assertFalse(w("never", True, True))
        self.assertTrue(w("always", False, False))
        self.assertTrue(w("tak", True, False))
        self.assertFalse(w("tak", False, True))
        self.assertTrue(w("power", False, True))
        self.assertFalse(w("power", True, False))
        self.assertTrue(w("power", False, None))  # cannot tell (no battery): on mains
        self.assertFalse(w("nonsense", True, True))

    def test_modes_in_order(self):
        self.assertEqual(keep_screen.MODES, ("never", "tak", "power", "always"))


class ConfigTest(unittest.TestCase):
    def test_default_and_round_trip(self):
        self.assertEqual(Config().keep_screen_on, "never")
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            save_config(Config(keep_screen_on="power"), folder)
            self.assertEqual(json.loads((folder / "config.json").read_text())["keep_screen_on"], "power")
            self.assertEqual(load_config(folder).keep_screen_on, "power")


class FakeWakelock:
    def __init__(self, log):
        self.log = log

    async def enable(self):
        self.log.append("on")

    async def disable(self):
        self.log.append("off")


class FakeBattery:
    def __init__(self, state):
        self.state = state

    async def get_battery_state(self):
        return types.SimpleNamespace(value=self.state)


@unittest.skipIf(App is None, "flet is not installed")
class SwitchingTest(unittest.TestCase):
    def app(self, mode, state):
        app = App.__new__(App)
        log = []
        app.engine = types.SimpleNamespace(config=types.SimpleNamespace(keep_screen_on=mode), tak_mode=False)
        app._wakelock = FakeWakelock(log)
        app._battery = FakeBattery(state)
        app._screen_kept = None
        app._power = None
        return app, log

    def event(self, state):
        return types.SimpleNamespace(state=types.SimpleNamespace(value=state))

    def test_plugging_in_and_out_switches_the_screen(self):
        app, log = self.app("power", "discharging")

        async def run():
            await app._read_power()
            await app.apply_screen()
            await app._power_changed(self.event("charging"))
            await app._power_changed(self.event("full"))  # still plugged in: nothing new
            await app._power_changed(self.event("discharging"))
        asyncio.run(run())
        self.assertEqual(log, ["off", "on", "off"])

    def test_other_modes_ignore_the_cable(self):
        app, log = self.app("never", "discharging")

        async def run():
            await app.apply_screen()
            await app._power_changed(self.event("charging"))
        asyncio.run(run())
        self.assertEqual(log, ["off"])

    def test_resume_reads_the_power_again(self):
        app, log = self.app("power", "discharging")

        async def run():
            await app._read_power()
            await app.apply_screen()
            app._battery.state = "charging"  # plugged in while in the background, no event came
            await app._resume_screen()
        asyncio.run(run())
        self.assertEqual(log, ["off", "on"])

    def test_no_battery_service_counts_as_mains(self):
        app, log = self.app("power", None)
        app._battery = False  # the service could not be made

        async def run():
            await app._read_power()
            await app.apply_screen()
        asyncio.run(run())
        self.assertEqual(log, ["on"])


if __name__ == "__main__":
    unittest.main()
