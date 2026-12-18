"""A computer's window comes back where it was (window.json): what is saved, what is restored, a lost screen."""

import asyncio
import importlib.util
import json
import pathlib
import sys
import tempfile
import types
import unittest
import unittest.mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_app import window_place as wp  # noqa: E402

LAPTOP = (0, 0, 1800, 1169)
ABOVE = (-925, -2160, 3840, 2160)  # a big monitor above the laptop


class SnapshotTest(unittest.TestCase):
    def test_normal_window(self):
        self.assertEqual(wp.snapshot(None, left=100.4, top=50, width=1000, height=700.6, maximized=False),
                         {"left": 100, "top": 50, "width": 1000, "height": 701, "maximized": False})

    def test_minimized_or_full_screen_not_saved(self):
        kw = {"left": 1, "top": 2, "width": 800, "height": 600, "maximized": False}
        self.assertIsNone(wp.snapshot(None, **kw, minimized=True))
        self.assertIsNone(wp.snapshot(None, **kw, full_screen=True))

    def test_maximized_keeps_the_normal_size(self):
        before = {"left": 100, "top": 50, "width": 1000, "height": 700, "maximized": False}
        self.assertEqual(wp.snapshot(before, left=0, top=39, width=1800, height=1130, maximized=True),
                         {**before, "maximized": True})
        self.assertEqual(wp.snapshot(None, left=0, top=39, width=1800, height=1130, maximized=True),
                         {"maximized": True})

    def test_values_not_known(self):
        for bad in (None, "100", float("nan"), True):
            self.assertIsNone(wp.snapshot(None, left=bad, top=0, width=800, height=600, maximized=False), bad)
        self.assertIsNone(wp.snapshot(None, left=0, top=0, width=0, height=600, maximized=False))


class RestoreTest(unittest.TestCase):
    saved = {"left": 300, "top": 200, "width": 1000, "height": 700, "maximized": False}

    def test_nothing_saved(self):
        for saved in (None, {}, [], "x"):
            self.assertEqual(wp.restore(saved, [LAPTOP]), {})

    def test_on_a_screen(self):
        self.assertEqual(wp.restore(self.saved, [LAPTOP]), {"left": 300, "top": 200, "width": 1000, "height": 700})

    def test_on_the_second_screen(self):
        saved = {**self.saved, "left": 200, "top": -1500}
        self.assertEqual(wp.restore(saved, [LAPTOP, ABOVE])["top"], -1500)

    def test_second_screen_gone(self):
        saved = {**self.saved, "left": 200, "top": -1500}
        out = wp.restore(saved, [LAPTOP])
        self.assertNotIn("left", out)
        self.assertNotIn("top", out)
        self.assertEqual((out["width"], out["height"]), (1000, 700))

    def test_title_bar_must_be_reachable(self):
        # mostly off to the right: only 50 points of the title bar left on the screen
        self.assertNotIn("left", wp.restore({**self.saved, "left": 1750}, [LAPTOP]))
        self.assertIn("left", wp.restore({**self.saved, "left": 1600}, [LAPTOP]))
        # the title bar above the top of the only screen
        self.assertNotIn("top", wp.restore({**self.saved, "top": -40}, [LAPTOP]))
        # hanging off the bottom, the title bar still on the screen: fine
        self.assertIn("top", wp.restore({**self.saved, "top": 1100}, [LAPTOP]))

    def test_size_clamped(self):
        out = wp.restore({**self.saved, "left": 0, "top": 0, "width": 5000, "height": 3000}, [LAPTOP])
        self.assertEqual((out["width"], out["height"]), (1800, 1169))
        out = wp.restore({**self.saved, "width": 200, "height": 100}, [LAPTOP])
        self.assertEqual((out["width"], out["height"]), (wp.MIN_WIDTH, wp.MIN_HEIGHT))

    def test_no_screen_list(self):
        self.assertIn("left", wp.restore(self.saved, None))
        self.assertNotIn("top", wp.restore({**self.saved, "top": -500}, None))
        self.assertNotIn("left", wp.restore({**self.saved, "left": -2000}, None))
        self.assertNotIn("left", wp.restore({**self.saved, "left": 99999}, None))

    def test_maximized(self):
        out = wp.restore({**self.saved, "maximized": True}, [LAPTOP])
        self.assertTrue(out["maximized"])
        self.assertEqual(out["width"], 1000)  # the size to go back to when un-maximized
        self.assertEqual(wp.restore({"maximized": True}, [LAPTOP]), {"maximized": True})


class FileTest(unittest.TestCase):
    def test_round_trip_and_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            self.assertIsNone(wp.load(folder))
            wp.save(folder, {"left": 1, "maximized": False})
            self.assertEqual(wp.load(folder), {"left": 1, "maximized": False})
            (folder / wp.FILE_NAME).write_text("not json")
            self.assertIsNone(wp.load(folder))
            (folder / wp.FILE_NAME).write_text("[1]")
            self.assertIsNone(wp.load(folder))

    def test_xrandr(self):
        text = "Monitors: 2\n 0: +*eDP-1 1920/344x1080/194+0+0  eDP-1\n 1: +HDMI-1 2560/597x1440/336+1920+-200  HDMI-1\n"
        self.assertEqual(wp.parse_xrandr(text), [(0, 0, 1920, 1080), (1920, -200, 2560, 1440)])
        self.assertIsNone(wp.parse_xrandr(""))

    def test_not_in_backups(self):
        from aprs_kiss_core import backup  # noqa: PLC0415

        self.assertTrue(backup._skipped(pathlib.PurePosixPath(wp.FILE_NAME), maps=False))


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class AppTest(unittest.TestCase):
    """The app's side: put back at the start, written a moment after a move, nothing on a phone."""

    def _app(self, folder, platform):
        import flet as ft  # noqa: PLC0415

        from aprs_kiss_app import app as app_mod  # noqa: PLC0415

        app_mod._WINDOW_RESTORED.clear()
        window = types.SimpleNamespace(left=None, top=None, width=None, height=None, maximized=False,
                                       minimized=False, full_screen=False)
        page = types.SimpleNamespace(web=False, platform=getattr(ft.PagePlatform, platform), window=window,
                                     update=lambda: None)
        app = app_mod.App.__new__(app_mod.App)
        app.page, app.folder = page, folder
        return app, window, ft

    def test_restore_then_save(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            wp.save(folder, {"left": 300, "top": 200, "width": 1000, "height": 700, "maximized": False})
            app, window, ft = self._app(folder, "MACOS")
            with unittest.mock.patch.object(wp, "screens", return_value=[LAPTOP]):
                app._restore_window()
            self.assertEqual((window.left, window.top, window.width, window.height), (300, 200, 1000, 700))

            async def move():
                window.left, window.top = 400, 250
                app._window_changed(ft.WindowEventType.MOVED)
                self.assertIsNotNone(app._win_save_handle)
                await asyncio.sleep(wp.SAVE_DELAY + 0.2)

            asyncio.run(move())
            self.assertEqual(json.loads((folder / wp.FILE_NAME).read_text())["left"], 400)

            # maximized: saved as maximized, the normal place kept
            window.left, window.top, window.width, window.height = 0, 39, 1800, 1130
            app._win_max = True
            app._save_window()
            self.assertEqual(wp.load(folder), {"left": 400, "top": 250, "width": 1000, "height": 700,
                                               "maximized": True})

    def test_phone_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            wp.save(folder, {"left": 300, "top": 200, "width": 1000, "height": 700, "maximized": False})
            app, window, ft = self._app(folder, "IOS")
            app._restore_window()
            self.assertIsNone(window.left)
            app._window_changed(ft.WindowEventType.MOVED)
            self.assertIsNone(app._win_save_handle)


if __name__ == "__main__":
    unittest.main()
