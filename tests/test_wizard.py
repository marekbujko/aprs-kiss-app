"""The first start's assistant: what it reads from the fields and the config it makes."""

import pathlib
import sys
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

try:
    from aprs_kiss_app import i18n, wizard  # noqa: E402
except ImportError:
    raise unittest.SkipTest("flet is not installed")
from aprs_kiss_core.config import Config  # noqa: E402


class HelpersTest(unittest.TestCase):
    def test_callsign(self):
        self.assertEqual(wizard.parse_callsign(" n0call-7 "), "N0CALL-7")
        self.assertEqual(wizard.parse_callsign("N0CALL"), "N0CALL")
        for bad in ("", "HELLO", "N0CALL-99", "TOOLONGCALL1"):
            self.assertIsNone(wizard.parse_callsign(bad), bad)

    def test_position(self):
        self.assertEqual(wizard.parse_position("49.7475, 13.3776"), (49.7475, 13.3776))
        lat, lon = wizard.parse_position("jo60uf")
        self.assertAlmostEqual(lat, 50.23, places=1)
        self.assertAlmostEqual(lon, 13.71, places=1)
        self.assertIsNone(wizard.parse_position("somewhere"))
        self.assertIsNone(wizard.parse_position(""))

    def test_server_by_country(self):
        self.assertEqual(wizard.suggested_server("BR"), "soam.aprs2.net")
        self.assertEqual(wizard.suggested_server("us"), "noam.aprs2.net")
        self.assertEqual(wizard.suggested_server("CZ"), "euro.aprs2.net")
        self.assertEqual(wizard.suggested_server(None), "euro.aprs2.net")


def fake_app(mobile=False):
    t = i18n.Translator("en") if hasattr(i18n, "Translator") else None
    return types.SimpleNamespace(t=t or (lambda key, **kw: key), mobile=mobile, compact=mobile, dialog_fit_width=290.0,
                                 engine=types.SimpleNamespace(config=Config().validate()))


class PhoneFitTest(unittest.TestCase):
    """On a phone every step fits the screen, not only the first one that is shown when the dialog opens:
    step 3's checkbox texts ran off the right edge."""

    def test_later_steps_fit(self):
        w = wizard.Wizard(fake_app(mobile=True))
        for step in (1, 2, 3, 2, 3):  # back and forth: a step fitted once keeps its wrapped labels
            w.step = step
            w._render()
        page = w.body.controls[0]
        rows = [c for c in page.controls if isinstance(c, wizard.ft.Row)
                and any(x is w.use_is or x is w.use_tnc for x in c.controls)]
        self.assertEqual(len(rows), 2)  # both boxes now sit in a row with a text that wraps
        self.assertIsNone(w.use_is.label)
        self.assertLessEqual(w.licence.width, 290.0)


class ConfigTest(unittest.TestCase):
    def test_internet_only(self):
        w = wizard.Wizard(fake_app())
        w.call.value, w.pos.value, w.server.value = "n0call-9", "JO60UF", "euro.aprs2.net"
        conf = w.new_config()
        self.assertEqual(conf.callsign, "N0CALL-9")
        self.assertTrue(conf.has_position)
        self.assertTrue(conf.aprsis_enabled and conf.licence_confirmed and conf.beacon_is)
        self.assertFalse(conf.tnc_enabled)
        self.assertEqual(conf.gps_source, "manual")

    def test_radio_only_with_phone_gps(self):
        w = wizard.Wizard(fake_app(mobile=True))
        w.call.value, w.use_is.value, w.use_tnc.value = "N0CALL-7", False, True
        self.assertEqual(w.source.value, "phone")  # a phone: its GPS offered first
        conf = w.new_config()
        self.assertTrue(conf.tnc_enabled)
        self.assertFalse(conf.aprsis_enabled)
        self.assertFalse(conf.has_position)
        self.assertEqual(conf.gps_source, "phone")


class UsbGpsTest(unittest.TestCase):
    def test_usb_gps_on_a_computer(self):
        w = wizard.Wizard(fake_app())
        self.assertEqual(w.source.value, "manual")
        w.call.value, w.use_is.value = "N0CALL", False
        w.source.value, w.gps_port.value = "usb", "/dev/ttyACM0"
        conf = w.new_config()
        self.assertEqual((conf.gps_source, conf.gps_device), ("usb", "/dev/ttyACM0"))


class ClosingTest(unittest.TestCase):
    """Done and Skip close the assistant itself, not the newest open dialog: the update notice comes ten seconds
    after the start and stayed open behind it, so Done closed that notice and the assistant stayed up."""

    def setUp(self):
        from aprs_kiss_app.app import App  # noqa: PLC0415

        self.dialogs = []
        page = types.SimpleNamespace(
            update=lambda: None, run_task=lambda f, *a: None,
            show_dialog=lambda d: (setattr(d, "open", True), self.dialogs.append(d)),
            # Flet's pop_dialog: the newest dialog that is still open
            pop_dialog=lambda: next((setattr(d, "open", False) for d in reversed(self.dialogs) if d.open), None))
        self.app = fake_app(mobile=True)
        self.app.page = page
        self.app.close_dialog = lambda d: App.close_dialog(self.app, d)
        self.app.show_dialog = page.show_dialog
        # the first start: the screens hidden behind the assistant until it is done or skipped
        self.app.covered = True
        self.app.screens = types.SimpleNamespace(visible=False)
        self.app.splash = types.SimpleNamespace(visible=True)
        self.app.uncover = lambda: App.uncover(self.app)
        self.wiz = wizard.Wizard(self.app)
        self.wiz.dialog.update = lambda: None  # not on a page here
        self.wiz.open()
        self.notice = wizard.ft.SnackBar(wizard.ft.Text("update"))
        page.show_dialog(self.notice)  # the update notice, over the assistant

    def test_done(self):
        import asyncio  # noqa: PLC0415

        async def nothing(*_a):
            return None

        self.app.apply_config, self.app.build = nothing, lambda: None
        self.app.select, self.app.has_view = lambda *a, **k: None, lambda _name: True
        self.wiz.call.value, self.wiz.use_is.value = "N0CALL-7", False
        asyncio.run(self.wiz._finish())
        self.assertFalse(self.wiz.dialog.open)
        self.assertTrue(self.notice.open)  # left alone: it closes by itself
        self.assertFalse(self.app.covered)  # built again, uncovered

    def test_skip(self):
        self.wiz._skip(None)
        self.assertFalse(self.wiz.dialog.open)
        self.assertFalse(self.app.covered)
        self.assertTrue(self.app.screens.visible)  # the app shows once the assistant is skipped
        self.assertFalse(self.app.splash.visible)

    def test_dismissed_another_way(self):
        # e.g. Android's back gesture: never the splash alone with no way on
        self.wiz.dialog.on_dismiss(None)
        self.assertFalse(self.app.covered)
        self.assertTrue(self.app.screens.visible)


if __name__ == "__main__":
    unittest.main()
