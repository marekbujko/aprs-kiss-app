"""Settings › TNC, Bluetooth LE: the device list is locked while a scan runs (a list opened meanwhile was closed under
the finger when the devices came in), no toast covers it, and a second scan doesn't start on top of the first."""

import asyncio
import types
import unittest
from unittest import mock

try:
    from aprs_kiss_app.views.settings import SettingsView
except ImportError:  # the CI's core-only install has no Flet
    SettingsView = None


def view():
    calls = {"toast": [], "states": []}
    v = types.SimpleNamespace(
        device=types.SimpleNamespace(value="", disabled=False, label="ble_device", options=[]),
        refresh_btn=types.SimpleNamespace(visible=True),
        scan_ring=types.SimpleNamespace(visible=False),
        _ble_scanning=False,
        t=lambda key, **_k: key,
        _port_options=lambda current: ["TNC4 (T)"],
    )
    v.app = types.SimpleNamespace(
        toast=lambda text, error=False, seconds=4: calls["toast"].append(text),
        update_shown=lambda: calls["states"].append((v.device.disabled, v.scan_ring.visible, v.device.label)))
    v._ble_scan_shown = lambda scanning: SettingsView._ble_scan_shown(v, scanning)
    return v, calls


@unittest.skipIf(SettingsView is None, "flet is not installed")
class BleScanTest(unittest.IsolatedAsyncioTestCase):
    async def test_list_locked_while_scanning(self):
        v, calls = view()
        release = asyncio.Event()
        scans = []

        async def scan():
            scans.append(1)
            await release.wait()
            return ["TNC4 (T)"]

        with mock.patch("aprs_kiss_app.views.settings.ble.scan", scan), \
                mock.patch("aprs_kiss_app.views.settings.ble.hidden", lambda: 0):
            first = asyncio.ensure_future(SettingsView._scan_ble(v))
            await asyncio.sleep(0)
            self.assertEqual(calls["states"], [(True, True, "ble_scanning")])  # locked, ring, "Looking for…"
            await SettingsView._scan_ble(v)  # switching to Bluetooth LE while the refresh scan runs
            release.set()
            await first
        self.assertEqual(len(scans), 1)
        self.assertEqual(calls["states"][-1], (False, False, "ble_device"))
        self.assertEqual((v.device.value, v.refresh_btn.visible), ("TNC4 (T)", True))
        self.assertEqual(calls["toast"], [])  # nothing pops up over the list

    async def test_error_unlocks(self):
        v, calls = view()

        async def scan():
            raise OSError("Bluetooth is off: switch it on")

        with mock.patch("aprs_kiss_app.views.settings.ble.scan", scan):
            await SettingsView._scan_ble(v)
        self.assertEqual((v.device.disabled, v._ble_scanning), (False, False))
        self.assertEqual(calls["toast"], ["Bluetooth is off: switch it on"])


@unittest.skipIf(SettingsView is None, "flet is not installed")
class DeviceEditableTest(unittest.TestCase):
    def test_only_a_serial_port_can_be_typed(self):
        for kind, editable in (("serial", True), ("bt", False), ("ble", False), ("usb", False)):
            box = lambda: types.SimpleNamespace(visible=None)  # noqa: E731
            v = types.SimpleNamespace(
                connection=types.SimpleNamespace(value=kind), t=lambda key, **_k: key,
                device=types.SimpleNamespace(value="", editable=True, label=""),
                dw_box=box(), tcp_row=box(), serial_row=box(), baudrate=box(), ble_show_all=box(), baud_note=box(),
                init_box=box(), pi_box=box(), radio_freq_row=box())
            SettingsView._connection_changed(v, update=False)
            self.assertIs(v.device.editable, editable, kind)


if __name__ == "__main__":
    unittest.main()
