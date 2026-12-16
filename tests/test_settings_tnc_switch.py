"""Settings › TNC Connect / Disconnect: when the form cannot be saved, the switch goes back and the reason is
shown where the user is (it was written only at the bottom of the settings, and the TNC stayed as it was)."""

import types
import unittest

try:
    from aprs_kiss_app.views.settings import SettingsView
except ImportError:  # the CI's core-only install has no Flet
    SettingsView = None


def view(saves: bool, error: str = ""):
    calls = {"toast": [], "shown": 0, "show_tnc": 0}
    v = types.SimpleNamespace(
        tnc_enabled=types.SimpleNamespace(value=True),
        error=types.SimpleNamespace(value=""),
        t=lambda key: key,
        _tnc_enabled_changed=lambda *_a, **_k: None,
        _show_tnc=lambda: calls.__setitem__("show_tnc", calls["show_tnc"] + 1),
        app=types.SimpleNamespace(
            toast=lambda text, error=False, seconds=4: calls["toast"].append((text, error)),
            update_shown=lambda: calls.__setitem__("shown", calls["shown"] + 1)),
    )

    async def save(_e):
        v.error.value = error
        return saves
    v._save = save
    return v, calls


@unittest.skipIf(SettingsView is None, "flet is not installed")
class TncSwitchTest(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_saved(self):
        v, calls = view(saves=True)
        await SettingsView._tnc_switch(v, False)
        self.assertFalse(v.tnc_enabled.value)
        self.assertEqual((calls["show_tnc"], calls["toast"]), (1, []))

    async def test_disconnect_not_saved_puts_the_switch_back(self):
        v, calls = view(saves=False, error="Invalid setting: Latitude")
        await SettingsView._tnc_switch(v, False)
        self.assertTrue(v.tnc_enabled.value)  # still connected, and the switch says so
        self.assertEqual(calls["toast"], [("Invalid setting: Latitude", True)])
        self.assertEqual(calls["show_tnc"], 0)

    async def test_connect_not_saved(self):
        v, calls = view(saves=False)
        v.tnc_enabled.value = False
        await SettingsView._tnc_switch(v, True)
        self.assertFalse(v.tnc_enabled.value)
        self.assertEqual(calls["toast"], [("invalid", True)])  # no text left by the form: the general one


    def test_off_disconnects_at_once_on_waits_for_save(self):
        v, calls = view(saves=True)
        ran = []
        v.app.page = types.SimpleNamespace(run_task=lambda fn, *args: ran.append((fn, args)))
        v._tnc_switch = "switch"
        v.tnc_connect_btn = types.SimpleNamespace(visible=False)
        v.tnc_enabled.value = False
        SettingsView._tnc_toggled(v)
        self.assertEqual(ran, [("switch", (False,))])  # saved and disconnected, no extra button needed
        v.tnc_enabled.value = True
        SettingsView._tnc_toggled(v)
        self.assertEqual(len(ran), 1)  # nothing saved or connected yet
        self.assertTrue(v.tnc_connect_btn.visible)  # Save and connect offered
        self.assertEqual(calls["shown"], 1)


if __name__ == "__main__":
    unittest.main()
