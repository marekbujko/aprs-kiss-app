"""App.exit_soon: the desktop app's process ends a little after its window closed (#67), never on a phone or
for the station server. Quit on a phone (iOS, Android): everything stopped, then the process ends at once."""

import asyncio
import pathlib
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

try:
    import flet as ft  # noqa: E402

    from aprs_kiss_app import app as app_mod  # noqa: E402
except ImportError:
    raise unittest.SkipTest("flet is not installed")


class ExitSoonTest(unittest.TestCase):
    def timers(self, platform, web=False, station=None):
        fake = types.SimpleNamespace(page=types.SimpleNamespace(platform=platform, web=web),
                                     ios=platform == ft.PagePlatform.IOS, android=platform == ft.PagePlatform.ANDROID,
                                     exit_now=lambda: None)
        fake.can_quit = lambda: app_mod.App.can_quit(fake)  # the same rule as for the Quit button
        with mock.patch.object(app_mod.threading, "Timer") as timer, \
                mock.patch.object(app_mod.shared, "engine", return_value=station):
            app_mod.App.exit_soon(fake)
        return timer

    def test_desktop_exits_after_the_grace(self):
        for platform in (ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS):
            timer = self.timers(platform)
            timer.assert_called_once()
            self.assertEqual(timer.call_args[0][0], app_mod.EXIT_GRACE_SECONDS)
            self.assertTrue(timer.return_value.daemon)
            timer.return_value.start.assert_called_once()

    def test_not_on_phones_web_or_the_station_server(self):
        self.timers(ft.PagePlatform.ANDROID).assert_not_called()
        self.timers(ft.PagePlatform.IOS).assert_not_called()
        self.timers(ft.PagePlatform.WINDOWS, web=True).assert_not_called()
        self.timers(ft.PagePlatform.LINUX, station=object()).assert_not_called()


class CanQuitTest(unittest.TestCase):
    def can(self, platform, web=False, station=None):
        fake = types.SimpleNamespace(page=types.SimpleNamespace(platform=platform, web=web))
        with mock.patch.object(app_mod.shared, "engine", return_value=station):
            return app_mod.App.can_quit(fake)

    def test_computers_and_phones(self):
        for platform in (ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS, ft.PagePlatform.IOS,
                         ft.PagePlatform.ANDROID):
            self.assertTrue(self.can(platform), platform)

    def test_not_web_or_the_station_server(self):
        self.assertFalse(self.can(ft.PagePlatform.ANDROID, web=True))
        self.assertFalse(self.can(ft.PagePlatform.IOS, web=True))
        self.assertFalse(self.can(ft.PagePlatform.IOS, station=object()))


class QuitTest(unittest.TestCase):
    def run_quit(self, platform):
        order = []

        async def shutdown():
            order.append("shutdown")

        async def destroy():
            order.append("destroy")

        fake = types.SimpleNamespace(ios=platform == ft.PagePlatform.IOS, android=platform == ft.PagePlatform.ANDROID,
                                     shutdown=shutdown,
                                     exit_now=lambda: order.append("exit"), exit_soon=lambda: order.append("exit_soon"),
                                     page=types.SimpleNamespace(window=types.SimpleNamespace(destroy=destroy)))
        with mock.patch.object(app_mod.threading, "Timer") as timer, \
                mock.patch.object(app_mod.android_notify, "finish_app", lambda: order.append("finish")):
            asyncio.run(app_mod.App.quit(fake))
        return order, timer

    def test_ios_stops_everything_then_ends(self):
        order, timer = self.run_quit(ft.PagePlatform.IOS)
        self.assertEqual(order, ["shutdown", "exit"])  # no window to destroy
        timer.assert_called_once()  # a backstop in case closing a link hangs
        self.assertEqual(timer.call_args[0][0], app_mod.IOS_QUIT_BACKSTOP_SECONDS)
        self.assertTrue(timer.return_value.daemon)
        timer.return_value.start.assert_called_once()

    def test_android_stops_everything_closes_the_screen_then_ends(self):
        order, timer = self.run_quit(ft.PagePlatform.ANDROID)
        self.assertEqual(order, ["shutdown", "finish", "exit"])  # off the recent apps before the process ends
        timer.assert_called_once()
        self.assertEqual(timer.call_args[0][0], app_mod.IOS_QUIT_BACKSTOP_SECONDS)
        timer.return_value.start.assert_called_once()

    def test_desktop_unchanged(self):
        order, timer = self.run_quit(ft.PagePlatform.MACOS)
        self.assertEqual(order, ["shutdown", "exit_soon", "destroy"])
        timer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
