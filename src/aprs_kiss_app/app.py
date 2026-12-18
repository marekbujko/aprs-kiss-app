"""The APRS & Packet app: one window, a navigation rail, a status bar and the screens."""

from __future__ import annotations

import asyncio
from pathlib import Path
import contextlib
import logging
import logging.handlers
import os
import re
from urllib.parse import quote
import sys
import threading
import time
import traceback
import weakref
import zlib
from collections.abc import Awaitable
from datetime import date
from typing import Any

import flet as ft

from aprs_kiss_core import android_bt, backup, android_usb, ble, deviceid, drivedetect, history, monitorsearch, ota, profiles, roadalert, units, winlink
from aprs_kiss_core.aprs import MIC_E_STATUS
from . import android_notify, ble_flet, charts, desktop_notify, nav_ui
from aprs_kiss_core import connection, diskguard, startmode, trails
from aprs_kiss_core.config import SESSION_ONLY, VERSION, VERSION_LABEL, Config, data_dir, load_config, save_config

from . import theme, titlebar, window_place
from aprs_kiss_core.engine import Engine, TransmitRefused

from .about import show_about
from . import about, backup_ui, disclaimer, distribution, drawer, i18n, keep_screen, language, manual, offline_map, updates, whatsnew, wizard
from .sounds import Sounds
from .i18n import Translator
from .phone_gps import PhoneGps
from .tracker_ui import PositionButton
from .symbols import symbol_info
from . import legend
from .views.base import View, adapt, bearing, clock, distance_km, distance_short, distance_text, wrapped_menu
from .views.bbs import BbsView
from .views.tak import TakView
from .views.kiss import KissView
from . import shared
from .views.bulletins import BulletinsView, WeatherAlertsView
from .views.chat import ChatView
from .views.mesnet import MesnetView
from .views.files import FilesView, size_text
from .views.map import MapView
from .views.messages import MessagesView
from .views.monitor import MonitorView
from .views.settings import SettingsView
from .views.stations import StationsView
from .views.terminal import TerminalView
from .views.thursday import ThursdayView
from .views.ota import OtaView
from .views.winlink import WinlinkView

_LOGGER = logging.getLogger(__name__)

VIEWS = [MapView, MessagesView, BulletinsView, WeatherAlertsView, ThursdayView, OtaView, StationsView, TerminalView, ChatView, MesnetView, FilesView, WinlinkView, MonitorView, BbsView,
         TakView, SettingsView]
# With BBS SERVER on the app is only the BBS; the monitor stays to see what the radio hears.
BBS_VIEWS = [BbsView, MonitorView, SettingsView]
TAK_VIEWS = [TakView, MonitorView, SettingsView]
KISS_VIEWS = [KissView, SettingsView]  # the network KISS TNC server alone: nothing else works
# The menu in sections: APRS, packet radio, then the settings (a heading each on a phone, a gap on a computer).
SECTIONS = {"map": "aprs", "messages": "aprs", "bulletins": "aprs", "wxalerts": "aprs", "thursday": "aprs", "ota": "aprs", "stations": "aprs",
            "terminal": "packet", "chat": "packet", "mesnet": "packet", "files": "packet", "winlink": "packet", "monitor": "packet", "bbs": "packet",
            "tak": "packet", "kiss": "packet", "settings": "app"}
# APRS screens used now and then: under "More" in the menu, with two dialogs (who hears me, our objects)
MORE_KEYS = ("bulletins", "wxalerts", "thursday", "ota")
FLUSH_DELAY = 0.25
OTA_WATCH_SECONDS = 30 * 60  # APRS OTA watch: who is on the air, asked this often (gentle on the bot)
OTA_WATCH_HOURS = 12  # …and for this long after it was switched on, then it ends by itself
TICK_SECONDS = 5.0
THEME_EVERY = 6  # ticks: the desktop theme is looked at every 30 s


_LIVE_APPS: "weakref.WeakSet[App]" = weakref.WeakSet()
_STARTED: list[bool] = []
_WINDOW_RESTORED: list[bool] = []  # the window put back where it was: once per run (not again after a restore)
_DISK_LOW: list[float] = []  # when writing by itself paused for a nearly full disk (diskguard.on_low)
diskguard.on_low = lambda _path: _DISK_LOW.append(time.time())  # the start mode is applied once per run (not again for a new window or after a restore)
_LAST_SCREEN: list[str] = []  # the screen on show, for a new session in the same process (Android restarts)  # the app's sessions still running (normally one)

COMPACT_WIDTH = 700  # narrower than this (a phone): the compact layout
COMPACT_HEIGHT = 640  # … or lower than this (a small screen on a Raspberry Pi)


def _phone_gps_screen(app) -> None:
    """The app left the screen or came back: the phone's location follows."""
    if getattr(app, "phone_gps", None):
        try:
            app.phone_gps.screen_changed()
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Phone location")


EXIT_GRACE_SECONDS = 3  # the window closed: the process ends this much later (App.exit_soon)
IOS_QUIT_BACKSTOP_SECONDS = 10  # Quit on a phone: ended by then even if closing a link (BLE, a socket) hangs



def _on_page(control: ft.Control) -> bool:
    """On the page now. Flet's `page` raises RuntimeError (not AttributeError) for a control not added yet – e.g. a
    screen's part while the keyboard resized the map under it – so getattr(…, None) alone let it through."""
    try:
        return control.page is not None
    except (RuntimeError, AttributeError):
        return False

class App:
    # the first start: the screens hidden (a blank page) until its dialogs are through - language, the warning,
    # the assistant - so nothing of the app shows behind them or between them
    covered = False

    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.folder = data_dir()
        self.nav = nav_ui.Nav(self)  # navigation in the app: the target, the routes kept
        self.engine: Engine | None = None
        self.views: list[View] = []
        self.current = 0
        self._history: list[str] = []  # the screens shown before, for the back gesture
        self._flush_pending = False
        self._closing = False
        self._save_lock = asyncio.Lock()
        self.update_state = updates.UpdateState()
        self._desktop_dark: bool | None = None
        self._building = False
        self._disk_told = 0.0
        _WATCH_PAUSED[:] = [self.screen_hidden]
        self.compact = False  # a phone: a menu sliding in from the side instead of the rail, a slimmer top bar

    # ─── start and stop ───────────────────────────────────────────────────

    async def start(self) -> None:
        page = self.page
        if self.mobile:
            # Android may restart the screen part of the app (the "Dart VM") while Python keeps running:
            # a new session starts, and the old one's engine would go on holding the radio's connection,
            # the GPS and the timers next to the new one. One app on a phone: the old one is stopped first.
            for old in [a for a in _LIVE_APPS if a is not self and not a._closing]:
                _LOGGER.warning("A new session while an old one still runs: stopping the old one")
                await old.shutdown()
        _LIVE_APPS.add(self)
        if not shared.engine():  # a backup restored: it replaces the data before anything reads it
            try:
                restored = await asyncio.to_thread(backup.apply_pending, self.folder)
            except (backup.BackupError, OSError) as err:
                restored = None
                _LOGGER.warning("The backup could not be restored: %s", err)
            if restored:
                _LOGGER.info("Backup from %s restored", restored.get("created"))
        page.title = "APRS & Packet"
        page.theme_mode = ft.ThemeMode.SYSTEM
        page.theme = self._theme(dark=False)
        page.dark_theme = self._theme(dark=True)
        page.padding = 0
        page.window.prevent_close = True
        page.window.on_event = self._on_window_event
        page.on_close = self._on_page_close  # web and mobile: the session ended
        page.window.min_width = 640
        page.window.min_height = 480
        self._restore_window()
        page.on_resize = self._on_resize
        page.on_app_lifecycle_state_change = self._lifecycle  # phones: in the background or back

        android_usb.register()  # Android: a TNC on the phone's USB port
        android_bt.register()  # … or over Bluetooth (SPP)
        self.ble = ble_flet.setup()  # … or over Bluetooth LE (KISS over BLE), wherever the build has it
        self.ble_ok = False  # known after the first answer of the BLE extension (settings offer it then)
        if self.ble:
            page.run_task(self._check_ble)
        config = await asyncio.to_thread(load_config, self.folder)
        if config.connection in ("usb", "bt") and not self.mobile:  # settings copied from a phone
            config = Config.from_dict({**config.to_dict(), "connection": "tcp"}).validate()
        if self.mobile and (config.bbs_enabled or config.connection == "serial"):
            # what a phone does not do: BBS SERVER; a serial TNC is reached through USB instead
            config = Config.from_dict({**config.to_dict(), "bbs_enabled": False,
                                       "connection": ("usb" if android_usb.available() else "tcp")
                                       if config.connection == "serial" else config.connection}).validate()
        fixed = profiles.fix_sources(config.to_dict(), self.mobile)
        if fixed != config.to_dict():
            config = Config.from_dict(fixed).validate()
        start_tx = False
        if not self.mobile and not shared.engine() and not _STARTED:
            # computers: what runs after the start (Settings › App, or --start MODE for this run only)
            once = startmode.from_args(sys.argv[1:])
            config, start_tx, changed = startmode.apply(config, once or config.start_mode)
            if once:
                SESSION_ONLY.update(changed)
            if changed:
                await self._save_config(config)
            _STARTED.append(True)
        if shared.engine():  # the station server: one engine for every browser, running already
            self.engine = shared.engine()
            config = self.engine.config
        else:
            Engine.on_phone = self.mobile  # TAK on the network: to ATAK on this phone, not the multicast group
            self.engine = Engine(config, self.folder)
        if config.map_paths:  # imported offline maps: opened before the map is drawn
            failed = await asyncio.to_thread(offline_map.set_custom_maps, config.map_paths, config.map_auto_order)
            for path, err in failed:
                _LOGGER.warning("Offline map %s cannot be used: %s", path, err)
        self.sounds = Sounds(self)
        self._remove_listener = self.engine.add_listener(self._on_event)
        if not shared.engine():
            await self.engine.start()
            if (config.tx_on_start or start_tx) and config.configured and config.disclaimer_accepted:
                self.engine.set_tx(True)  # Settings › TNC: after every start (a station nobody switches on)
        self.phone_gps = PhoneGps(self)
        await language.detect(page)  # phones say their language only this way
        await self.apply_theme()
        if language.needed(self) and config.disclaimer_accepted:
            config.language_asked = True  # an existing install: its language is set already
            self.save_config_soon()
        first_start = language.needed(self) or disclaimer.needed(self)
        self.covered = first_start or wizard.needed(self)
        self.build()
        if not config.configured:
            self.select("settings")

        def assistant() -> None:  # no callsign yet: the first start's assistant (callsign, position, connection)
            if wizard.needed(self):
                wizard.show(self)  # it uncovers the screens when it is done or skipped
            else:
                self.uncover()

        def first_warning() -> None:
            if disclaimer.needed(self):
                disclaimer.show(self, then=assistant)
            else:
                assistant()

        if language.needed(self):
            language.show(self, then=first_warning)  # the very first start: the language, then the warning
        else:
            first_warning()
        whatsnew.check(self, first_start)  # after an update: what changed (a first start only remembers the version)
        self.phone_gps.sync()
        await self.apply_screen()
        page.run_task(self._tick)
        page.run_task(self._check_updates_later)
        page.run_task(self._device_db)
        page.run_task(self._watch_internet)
        if not self.mobile:
            page.run_task(backup_ui.daily, self)

    # ─── the window's place (a computer): saved on moves, set again at the next start ─────

    _win_saved: dict | None = None  # what window.json holds (None: nothing yet, or not a computer's window)
    _win_save_handle: asyncio.TimerHandle | None = None
    _win_max = False  # from the window's events: its own values say so only a moment later
    _win_min = False
    _win_full = False

    def _desktop_window(self) -> bool:
        """A window of its own on a computer (not a phone, a browser or the station server's sessions)."""
        return (not self.page.web and not shared.engine()
                and self.page.platform in (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX))

    def _restore_window(self) -> None:
        """At the start, before the screens are built: the window where it was the last time (once per run)."""
        if not self._desktop_window():
            return
        self._win_saved = window_place.load(self.folder) or {}
        if _WINDOW_RESTORED:
            return
        _WINDOW_RESTORED.append(True)
        place = window_place.restore(self._win_saved, window_place.screens())
        win = self.page.window
        for key in ("width", "height", "left", "top"):
            if key in place:
                setattr(win, key, place[key])
        if place:
            self.page.update()
        if place.get("maximized"):  # after the normal size is set: un-maximizing goes back to it
            win.maximized = self._win_max = True
            self.page.update()

    def _window_changed(self, kind: ft.WindowEventType) -> None:
        if self._win_saved is None:
            return
        E = ft.WindowEventType
        if kind in (E.MAXIMIZE, E.UNMAXIMIZE):
            self._win_max = kind == E.MAXIMIZE
        elif kind in (E.MINIMIZE, E.RESTORE):
            self._win_min = kind == E.MINIMIZE
        elif kind in (E.ENTER_FULL_SCREEN, E.LEAVE_FULL_SCREEN):
            self._win_full = kind == E.ENTER_FULL_SCREEN
        elif kind not in (E.MOVED, E.RESIZED):
            return
        if self._win_save_handle:
            self._win_save_handle.cancel()
        self._win_save_handle = asyncio.get_running_loop().call_later(window_place.SAVE_DELAY, self._save_window)

    def _save_window(self) -> None:
        """The window's place written (moves and resizes come in bursts: a moment after the last one)."""
        self._win_save_handle = None
        if self._win_saved is None:
            return
        win = self.page.window
        data = window_place.snapshot(self._win_saved or None, left=win.left, top=win.top, width=win.width,
                                     height=win.height, maximized=self._win_max,
                                     minimized=self._win_min or bool(win.minimized),
                                     full_screen=self._win_full or bool(win.full_screen))
        if data is not None and data != self._win_saved:
            self._win_saved = data
            window_place.save(self.folder, data)

    async def _on_window_event(self, e: ft.WindowEvent) -> None:
        self._window_changed(e.type)
        if e.type == ft.WindowEventType.CLOSE:
            self._confirm_quit()
        elif e.type in (ft.WindowEventType.BLUR, ft.WindowEventType.MINIMIZE, ft.WindowEventType.HIDE):
            self._window_away = True  # new messages: the system's notification
        elif e.type in (ft.WindowEventType.FOCUS, ft.WindowEventType.RESTORE, ft.WindowEventType.SHOW):
            self._window_away = False

    def _confirm_quit(self) -> None:
        """Closing the window stops receiving, beacons and the iGate, so ask first."""
        if self._closing:
            return
        st = self.engine.status()
        what = [self.t("quit_rx")]
        if (self.engine.config.beacon_minutes or self.engine.config.tracker_on) and st["tx_enabled"]:
            what.append(self.t("quit_beacon"))
        if self.engine.aprsis and (self.engine.config.igate_rx or self.engine.config.igate_tx):
            what.append(self.t("quit_igate"))
        if st["sessions"]:
            what.append(self.t("quit_sessions", n=len(st["sessions"])))

        async def quit_now(_e) -> None:
            self.pop_dialog()
            await self.quit()

        async def minimize(_e) -> None:
            self.pop_dialog()
            self.page.window.minimized = True
            self.page.update()

        self.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("quit_title")),
            content=ft.Column([ft.Text(self.t("quit_text")), *[ft.Text(f"• {w}") for w in what]],
                              tight=True, spacing=6, width=420),
            actions=[
                *([] if self.mobile else  # a phone has no minimising: going home leaves it in the background anyway
                  [ft.TextButton(self.t("quit_minimize"), icon=ft.Icons.MINIMIZE, on_click=minimize)]),
                ft.TextButton(self.t("quit_stay"), on_click=lambda _e: self.pop_dialog()),
                ft.FilledButton(self.t("quit_yes"), icon=ft.Icons.POWER_SETTINGS_NEW, on_click=quit_now,
                                style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)),
            ],
        ))

    async def quit(self) -> None:
        """Quit confirmed: the engine stopped (TNC, GPS, APRS-IS, sessions), everything saved, then the app ends."""
        if self.ios or self.android:  # a phone: no window to close, the process ends once everything is stopped and saved
            backstop = threading.Timer(IOS_QUIT_BACKSTOP_SECONDS, self.exit_now)  # a link that hangs in closing
            backstop.daemon = True
            backstop.start()
            await self.shutdown()
            if self.android:  # off the screen and the recent apps first: Android would bring a dead app back
                android_notify.finish_app()
            self.exit_now()
            return
        if getattr(self, "_win_save_handle", None):  # a move just before: written before the window goes
            self._win_save_handle.cancel()
            self._save_window()
        await self.shutdown()
        self.exit_soon()
        await self.page.window.destroy()

    async def _on_page_close(self, _e) -> None:
        await self.shutdown()
        self.exit_soon()

    def exit_soon(self) -> None:
        """The desktop app: the process ends a few seconds after the window went, whatever still holds it (a
        thread blocked in a read of a port or a socket kept it running, on Windows only to be ended in the Task
        Manager – #67). Called after shutdown: the engine stopped and everything is saved. Not on a phone
        (Quit ends it at once, closing nothing on its own), nor for the station server (the engine goes on for the other browsers)."""
        if not self.can_quit() or self.ios or self.android:
            return
        timer = threading.Timer(EXIT_GRACE_SECONDS, self.exit_now)
        timer.daemon = True
        timer.start()

    @staticmethod
    def exit_now() -> None:
        """The process ends: called after shutdown (the TNC, GPS, APRS-IS and the rest stopped, everything saved)."""
        _LOGGER.info("Exiting")
        logging.shutdown()
        os._exit(0)

    def can_quit(self) -> bool:
        """The app can be ended from inside: a program of its own on a computer, and on a phone (Quit in the menu:
        the system would otherwise keep it running in the background with its radio and GPS). Not in a browser
        or as the station server."""
        return not (shared.engine() or self.page.web) and self.page.platform in (
            ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS, ft.PagePlatform.IOS,
            ft.PagePlatform.ANDROID)

    async def _menu_quit(self) -> None:
        await self._close_menu()
        self._confirm_quit()

    async def shutdown(self) -> None:
        if self._closing:
            return
        self._closing = True
        if getattr(self, "phone_gps", None):
            with contextlib.suppress(Exception):
                self.phone_gps.stop()
        if self.__dict__.get("_multicast_on"):
            self._multicast_on = False
            with contextlib.suppress(Exception):
                android_notify.multicast(False)
        remove = getattr(self, "_remove_listener", None)
        if remove:
            self._remove_listener = None
            with contextlib.suppress(Exception):
                remove()
        if shared.engine():  # the station server: the engine goes on for the other browsers and the radio
            _LOGGER.info("Web session ends")
            return
        _LOGGER.info("Session ends: stopping the engine")
        if self.engine:
            with contextlib.suppress(Exception):
                await self.engine.stop()

    def shared_station(self) -> bool:
        """The station server: one engine for several browsers (a restore would pull the data from under them)."""
        return bool(shared.engine())

    async def restart(self) -> None:
        """The app's screens and engine started again on the same window (after a backup was put aside to restore)."""
        await self.shutdown()
        _LIVE_APPS.discard(self)
        page = self.page
        while True:  # dialogs left open
            try:
                if not page.pop_dialog():
                    break
            except Exception:  # noqa: BLE001
                break
        page.controls.clear()
        page.update()
        await App(page).start()

    async def _save_config(self, config: Config) -> None:
        async with self._save_lock:
            await asyncio.to_thread(save_config, config, self.folder)

    async def apply_config(self, config: Config) -> None:
        shown = ("language", "units_distance", "units_temperature", "units_pressure",
                 "date_format", "clock_format")  # the screens are built again
        language_changed = (any(getattr(config, k) != getattr(self.engine.config, k) for k in shown)
                            # the EMERGENCY chip in the top bar (not another profile's Mic-E status)
                            or (config.mic_e_status == "emergency") != (self.engine.config.mic_e_status == "emergency"))
        old = self.engine.config
        mode_changed = ((config.bbs_enabled, config.tak_enabled, config.kiss_server == "full")
                        != (old.bbs_enabled, old.tak_enabled, old.kiss_server == "full"))
        t0 = time.monotonic()
        await self._save_config(config)
        await self.engine.reconfigure(config)
        self.phone_gps.sync()
        await self.apply_screen()
        t1 = time.monotonic()
        if language_changed or mode_changed:
            self.build()
            # stay in the section whose switch was turned (on or off)
            target = (("kiss" if config.kiss_server == "full" else "map") if (config.kiss_server == "full") != (
                old.kiss_server == "full") else "tak" if config.tak_enabled != old.tak_enabled else "bbs") \
                if mode_changed else "settings"
            self.select(target if self.has_view(target) else "settings")
        self.toast(self.t("saved"))
        # how the map draws the stations (Settings › Appearance): the markers drawn again
        look = ("map_tag_colors", "map_aprs_symbols", "map_spread", "map_tag_fields", "map_course_arrow")
        relook = any(getattr(config, k) != getattr(old, k) for k in look)
        refilter = config.hide_unverified != old.hide_unverified  # the station filter (Settings › APRS-IS): both screens
        for v in self.views:  # the last-heard box turned on or off
            if v.key == "map" and v.built:
                v.last_box.sync()
                if relook or refilter:
                    v.force()
            elif v.key == "stations" and v.built and refilter:
                v.force()
        self.refresh_now()
        if shared.engine():  # the station server: other browsers show the new settings too
            for other in [a for a in _LIVE_APPS if a is not self and not a._closing]:
                with contextlib.suppress(Exception):
                    other.page.run_task(other._settings_elsewhere)
        _LOGGER.info("Settings applied: radio %.2f s, screen %.2f s", t1 - t0, time.monotonic() - t1)

    async def _settings_elsewhere(self) -> None:
        """Settings were changed in another browser (station server): the screens built again."""
        self.build()
        self.refresh_now()

    async def send_position_text(self, lat: float, lon: float, where: str, locator: bool = False) -> None:
        """A position (picked on the map) into the chat line or a message being written – never sent by itself;
        as coordinates, or as a Maidenhead locator ("LOC JO70XQ")."""
        from aprs_kiss_core.geotext import position_to_locator, write_position  # noqa: PLC0415

        text = f"LOC {position_to_locator(lat, lon)}" if locator else write_position(lat, lon)
        if where == "chat":
            self.select("chat")  # built first, then the text into its line
            self.view("chat").insert_text(text)
        else:
            self.view("messages").insert_text(text)
            self.select("messages")

    async def show_point(self, lat: float, lon: float, label: str = "") -> None:
        """A position from a message or the chat on the map."""
        self.select("map")
        await self.view("map").show_point(lat, lon, label)
        self.page.update()

    @property
    def can_share(self) -> bool:
        """A phone has the system's share sheet and navigation apps; a computer copies and opens a web map."""
        return self.page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)

    async def navigate_to(self, lat: float, lon: float, label: str = "") -> None:
        """A place (a station, a point on the map) in a navigation or map app: Android asks which one (Google
        Maps, Mapy.com, Waze, OsmAnd…), an iPhone opens Apple Maps on the way there, a computer a web map."""
        from aprs_kiss_core.geotext import place_links  # noqa: PLC0415

        links = place_links(lat, lon, label)
        url = (links["geo"] if self.page.platform == ft.PagePlatform.ANDROID
               else links["apple"] if self.page.platform == ft.PagePlatform.IOS else links["osm"])
        try:
            await ft.UrlLauncher().launch_url(url, mode=ft.LaunchMode.EXTERNAL_APPLICATION if self.can_share
                                              else ft.LaunchMode.PLATFORM_DEFAULT)
        except Exception as err:  # noqa: BLE001 - no app for it
            _LOGGER.info("Navigate to %s: %s", url, err)
            self.toast(self.t("nav_none"), error=True)

    async def share_place(self, lat: float, lon: float, label: str = "") -> None:
        """This place (not ours: a station's, a point on the map) to another app: the phone's share sheet with
        the name, coordinates, locator and a map link; a computer copies that text."""
        from aprs_kiss_core.geotext import place_links  # noqa: PLC0415

        text = place_links(lat, lon, label)["text"]
        if self.can_share:
            try:
                await ft.Share().share_text(text, subject=label or None)
                return
            except Exception as err:  # noqa: BLE001 - then copied, as on a computer
                _LOGGER.info("Share: %s", err)
        await ft.Clipboard().set(text)
        self.toast(self.t("place_copied"))

    def place_buttons(self, lat: float, lon: float, label: str = "", station: str | None = None,
                      before: list | None = None, after: list | None = None) -> ft.Control:
        """Navigate in the app / Navigate here (another app) / Share this place: for a station's details and the
        like. `station`: the app's navigation follows it as it moves. `before` / `after`: more buttons in the
        same block (a station's details keep all their actions together, in one look)."""

        def in_app(_e) -> None:
            self.pop_dialog()
            if station:
                self.nav.station(station)
            else:
                self.nav.place(lat, lon, label)

        buttons = [
            ft.OutlinedButton(self.t("nav_app"), icon=ft.Icons.EXPLORE, on_click=in_app),
            ft.OutlinedButton(self.t("nav_here") if self.can_share else self.t("nav_web"), icon=ft.Icons.NAVIGATION,
                              on_click=lambda _e: self.page.run_task(self.navigate_to, lat, lon, label)),
            ft.OutlinedButton(self.t("share_place"), icon=ft.Icons.SHARE,
                              on_click=lambda _e: self.page.run_task(self.share_place, lat, lon, label)),
        ]
        return self.button_block([*(before or ()), *buttons, *(after or ())])

    def button_block(self, buttons: list) -> ft.Control:
        """Several actions as one block: on a phone one under another, all as wide as the dialog (side by side
        they wrapped into rows of uneven widths); on a computer side by side, wrapped."""
        if self.compact:
            return ft.Column(buttons, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        return ft.Row(buttons, wrap=True, spacing=8, run_spacing=8)

    async def set_position(self, lat: float, lon: float) -> None:
        """From the map: becomes my position, saved at once and shown in Settings."""
        # the active profile's typed-in position (each profile has its own)
        conf = Config.from_dict(profiles.set_active(self.engine.config.to_dict(), latitude=lat, longitude=lon)).validate()
        await self.apply_config(conf)
        self.view("settings").show_position(lat, lon)
        self.toast(self.t("position_set", lat=f"{lat:.5f}", lon=f"{lon:.5f}"))

    # ─── layout ───────────────────────────────────────────────────────────

    @property
    def mobile(self) -> bool:
        """A phone or tablet (Android, iOS): no BBS SERVER, no USB GPS. APRS_KISS_PHONE=1 pretends one (tests)."""
        return (self.page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
                or os.environ.get("APRS_KISS_PHONE") == "1")

    @staticmethod
    def _menus() -> dict:
        """Pop-up menus (map tools, filters, ⋮), drop-down lists, dialogs and bottom sheets: the same thin
        grey frame and a shadow everywhere, so they stand out from the bars and the map under them."""
        frame = ft.BorderSide(1, ft.Colors.with_opacity(0.7, ft.Colors.OUTLINE))
        return {
            "popup_menu_theme": ft.PopupMenuTheme(
                color=ft.Colors.SURFACE_CONTAINER_HIGHEST, elevation=10, shadow_color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=10, side=frame)),
            "dropdown_theme": ft.DropdownTheme(menu_style=ft.MenuStyle(
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, elevation=10, shadow_color=ft.Colors.BLACK, side=frame,
                shape=ft.RoundedRectangleBorder(radius=10))),
            "dialog_theme": ft.DialogTheme(
                elevation=10, shadow_color=ft.Colors.BLACK, shape=ft.RoundedRectangleBorder(radius=12, side=frame)),
            "bottom_sheet_theme": ft.BottomSheetTheme(
                elevation=10, shadow_color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=ft.BorderRadius.only(top_left=12, top_right=12), side=frame)),
            # the bars at the bottom (TX sent, TNC not connected, a new message, a hazard on the road)
            "snackbar_theme": ft.SnackBarTheme(
                elevation=10, shape=ft.RoundedRectangleBorder(radius=10, side=frame)),
        }

    def _theme(self, dark: bool) -> ft.Theme:
        return theme.base(dark, self._scheme(), **self._look_extra())

    def _look_extra(self) -> dict:
        """Phones get smaller type and denser fields: their screens are narrow and many have large fonts set."""
        if not self.mobile:
            return self._menus()
        size = lambda n: ft.TextStyle(size=n, color=ft.Colors.ON_SURFACE)  # noqa: E731 - a style without a color turns black
        return dict(
            **self._menus(),
            visual_density=ft.VisualDensity.COMPACT,
            text_theme=ft.TextTheme(
                body_large=size(14), body_medium=size(13), body_small=size(11),
                title_large=size(18), title_medium=size(14), title_small=size(13),
                label_large=size(13), label_medium=size(11), label_small=size(10),
                headline_small=size(19), headline_medium=size(22),
            ),
            input_decoration_theme=ft.InputDecorationTheme(
                dense=True, content_padding=ft.Padding.symmetric(horizontal=10, vertical=10)),
        )

    @property
    def fit_width(self) -> float | None:
        """On a phone: how wide a field or box on a screen may be (None: any width)."""
        if not self.compact:
            return None
        return max(220.0, (self.page.width or 400) - 56)

    @property
    def dialog_fit_width(self) -> float:
        """On a phone: how wide a field or box inside a dialog may be."""
        return max(200.0, (self.page.width or 400) - 120)

    def _tnc_info(self, _e=None) -> None:
        """A phone has no hover: a tap on "TNC" tells what is going on with it."""
        st = self.engine.status()
        if st.get("tnc_off"):
            self.toast(self.t("tnc_off_state"))
            return
        self.toast(self.tnc_text.value if st["tnc_connected"] else (self._tnc_why(st) or self.tnc_text.value or ""),
                   error=not st["tnc_connected"])

    @staticmethod
    def _lamp(content: str | ft.Control, on_click, tooltip: str | None = None, small: bool = False,
              large: bool = False) -> ft.Container:
        """One dashboard lamp: all the same height and frame, a word or an icon inside.
        small: half height, for the phone's TNC / IS / GPS block (two rows in the height of one lamp);
        large: a computer's top bar, which has the room."""
        if isinstance(content, str):
            # line height = font size: in the small lamps the text sits in the middle of the frame
            content = ft.Text(content, size=8 if small else 15 if large else 12, weight=ft.FontWeight.BOLD,
                              style=ft.TextStyle(height=1.0) if small else None)
        return ft.Container(content, on_click=on_click, tooltip=tooltip, height=12 if small else 36 if large else 26,
                            alignment=ft.Alignment.CENTER, data=1.0 if small else 2.0 if large else 1.5,
                            padding=ft.Padding.symmetric(horizontal=3 if small else 12 if large else 6),
                            border_radius=3 if small else 7 if large else 5,
                            border=ft.Border.all(1.0 if small else 2.0 if large else 1.5, ft.Colors.OUTLINE))

    def _light(self, key: str, state: str | None) -> None:
        """A lamp: "on" green, "tx" red and filled, None grey; hidden when the thing is not in use."""
        lamp = self.lamps[key]
        color = {"on": ft.Colors.GREEN, "tx": ft.Colors.RED, "armed": ft.Colors.RED}.get(state, ft.Colors.OUTLINE)
        lamp.border = ft.Border.all(lamp.data or 1.5, color)
        lamp.bgcolor = ft.Colors.RED if state == "tx" else None
        lamp.content.color = ft.Colors.WHITE if state == "tx" else color

    _on_air_until = 0.0

    _is_sent_until = 0.0
    IS_FLASH_SECONDS = 2.0  # (was 1 s: easy to miss)
    TX_FLASH_FACTOR = 2.0  # the TX lamp stays red twice the time on air (at least 2 s): easy to miss otherwise

    def _on_air(self, line: str) -> None:
        """A frame went out by radio: the TX lamp is all red for twice as long as it takes on air.
        Sent to APRS-IS: the IS lamp is all red for two seconds."""
        if " >> " not in line[:12]:
            return
        if "[IS] " in line[12:18]:
            self._is_sent_until = time.monotonic() + self.IS_FLASH_SECONDS
            try:
                self.page.run_task(self._off_air, self.IS_FLASH_SECONDS)
            except Exception:  # noqa: BLE001 - the page is gone
                pass
            return
        conf = self.engine.config
        seconds = self.TX_FLASH_FACTOR * max(1.0, (len(line) - 12) * 8 / 1200 + (conf.txdelay_ms or 300) / 1000)  # 1200 Bd
        self._on_air_until = max(self._on_air_until, time.monotonic() + seconds)
        try:
            self.page.run_task(self._off_air, seconds)
        except Exception:  # noqa: BLE001 - the page is gone
            pass

    async def _off_air(self, seconds: float) -> None:
        await asyncio.sleep(seconds + 0.05)
        now = time.monotonic()
        if now >= self._on_air_until and now >= self._is_sent_until and not self._closing:
            self.refresh_now()

    def _tx_tap(self, _e=None) -> None:
        if not self.engine.config.configured:
            self.toast(self.t("tx_off"))
            return
        self.engine.set_tx(not self.engine.station.tx_enabled)
        self.toast(self.t("tx_on") if self.engine.station.tx_enabled else self.t("tx_off"),
                   error=self.engine.station.tx_enabled)
        self.refresh_now()

    def _gps_info(self, _e=None) -> None:
        """A tap on "GPS": its state, or why there is no position."""
        gps = self.engine.status().get("gps") or {}
        self.toast(gps.get("error") or self.gps_text.value or "", error=not gps.get("fix"))

    def show_dialog(self, dialog: ft.DialogControl) -> None:
        """A dialog or message bar that fits the screen."""
        if self.compact:
            limit = self.dialog_fit_width
            if isinstance(dialog, ft.SnackBar):
                dialog.width = None
            else:
                adapt(dialog, limit)
                dialog.inset_padding = ft.Padding.symmetric(horizontal=16, vertical=24)
                dialog.content_padding = ft.Padding.only(left=18, right=18, top=12, bottom=8)
        else:
            adapt(dialog)
        self.page.show_dialog(dialog)

    def uncover(self) -> None:
        """The first start's dialogs are through: the screens show."""
        if self.covered:
            self.covered = False
            self.screens.visible, self.splash.visible = True, False
            self.page.update()

    def _splash(self) -> ft.Control:
        """The first start: the app's logo and name behind its dialogs (language, the warning, the assistant)."""
        logo = about.logo(180)
        return ft.Container(
            ft.Column([logo, ft.Text(self.page.title or "APRS & Packet", size=26, weight=ft.FontWeight.BOLD)],
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER,
                      spacing=16, tight=True),
            alignment=ft.Alignment.CENTER, expand=True, visible=self.covered)

    def pop_dialog(self) -> ft.DialogControl | None:
        """Close the newest open dialog that is not a message bar. Flet's page.pop_dialog() closes the newest one of
        all, and message bars (toast, notices) sit on the same stack: a dialog's Close tapped while a toast was up
        closed the toast and left the dialog open."""
        stack = getattr(getattr(self.page, "_dialogs", None), "controls", None)
        if stack is None:  # not a real page (tests)
            return self.page.pop_dialog()
        dialog = next((d for d in reversed(stack) if d.open and not isinstance(d, ft.SnackBar)), None)
        if dialog is not None:
            self.close_dialog(dialog)
        return dialog

    def close_dialog(self, dialog: ft.DialogControl) -> None:
        """Close this dialog. page.pop_dialog() closes the newest open one, which may be a message bar shown
        while this dialog was up (the update notice ten seconds after the start, over the first start's assistant)."""
        if dialog.open:
            dialog.open = False
            dialog.update()

    def _is_compact(self, width: float | None = None, height: float | None = None) -> bool:
        page = self.page
        if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
            return True
        width = width or getattr(page, "width", None) or 0
        height = height or getattr(page, "height", None) or 0
        # a low screen too (a Raspberry Pi's 5" or 7" display, 800×480, 1024×600): the rail's twelve
        # screens do not fit on it, the phone's menu does
        return bool(width) and width < COMPACT_WIDTH or bool(height) and height < COMPACT_HEIGHT

    async def _check_ble(self) -> None:
        self.ble_ok = await ble.available()

    def _on_resize(self, e) -> None:
        if self.views and self._is_compact(getattr(e, "width", None), getattr(e, "height", None)) != self.compact:
            self.build()

    async def _open_menu(self, _e=None) -> None:
        self._drawer_open = True
        self._update_back()
        await self.page.show_drawer()

    async def _close_menu(self) -> None:
        self._drawer_open = False
        self._update_back()
        await self.page.close_drawer()

    def _menu_dismissed(self, _e=None) -> None:
        self._drawer_open = False
        self._update_back()
        self.page.update()

    async def _menu_help(self, _e=None) -> None:
        await self._close_menu()
        manual.open_help(self)

    async def _menu_about(self, _e=None) -> None:
        await self._close_menu()
        show_about(self)

    async def _menu_selected(self, key: str) -> None:
        """A screen picked in the phone's menu: the menu slides away and the screen opens."""
        await self._close_menu()
        self.select(key)

    # ─── Android's back gesture ───────────────────────────────────────────
    # It closes the menu when it is open, else goes back to the screen shown before (like a browser),
    # and only from the first one leaves the app. Settings with unsaved changes ask first.

    _drawer_open = False
    MAX_HISTORY = 30

    def _update_back(self) -> None:
        """Let the system handle the gesture (leave the app) only when there is nothing to go back to."""
        view = self.page.views[0] if self.page.views else None
        if view is None:
            return
        inner = self._inner_back() is not None
        can = not (self._drawer_open or inner or self._history or self.current_key == "settings")
        if view.can_pop != can or view.on_confirm_pop is None:
            view.can_pop = can
            view.on_confirm_pop = self._back

    def _inner_back(self):
        """The screen on show when it has a step back of its own (an open conversation), else None."""
        index = getattr(self, "current", None)
        if index is None or not 0 <= index < len(self.views):
            return None
        view = self.views[index]
        return view if view.built and view.can_back() else None

    async def _back(self, e) -> None:
        _LOGGER.info("Back (screen %s, menu open %s)", self.current_key, self._drawer_open)
        view = e.control
        await view.confirm_pop(False)  # the app decides: never let the view itself go
        if self._drawer_open:
            await self._close_menu()
            return
        current = self._inner_back()
        if current is not None:
            current.go_back()  # e.g. from a conversation back to the list of them
            self._update_back()
            self.page.update()
            return
        while self._history and not self.has_view(self._history[-1]):
            self._history.pop()  # a screen of another mode (BBS, TAK) that is gone
        target = self._history[-1] if self._history else None
        if target is None and self.current_key == "settings" and self.has_view("settings") \
                and self.view("settings").dirty():
            target = "map" if self.has_view("map") and self.engine.config.configured else None
        if target is None:
            self._leave_app()
            return
        self.select(target, back=True)

    def _leave_app(self) -> None:
        """Nothing to go back to: to the background, as Android's own back does (receiving goes on)."""
        try:
            from aprs_kiss_core import android_usb  # noqa: PLC0415
            if android_usb.available():
                android_usb._activity().moveTaskToBack(True)
                return
        except Exception:  # noqa: BLE001 - not Android, or the call failed
            _LOGGER.debug("moveTaskToBack failed", exc_info=True)

    def _ask_unsaved(self, then: str, back: bool) -> None:
        """Leaving Settings with changes not saved: save them, or throw them away."""
        settings = self.view("settings")

        async def save(_e) -> None:
            self.pop_dialog()
            if await settings._save(None):
                self.select(then, back=back, force=True)
            else:
                self.page.update()  # the form shows what is wrong

        def discard(_e) -> None:
            self.pop_dialog()
            settings.discard()
            self.select(then, back=back, force=True)

        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("unsaved_title")),
            content=ft.Text(self.t("unsaved_text")),
            actions=[ft.TextButton(self.t("unsaved_discard"), on_click=discard),
                     ft.FilledButton(self.t("save"), icon=ft.Icons.SAVE, on_click=save)],
        ))

    def build(self) -> None:
        self.t = Translator(self.engine.config.language)
        conf = self.engine.config
        units.current = units.Units.choose(conf.units_distance, conf.units_temperature, i18n.system_country(),
                                           comma=self.t.language != "en", pressure=conf.units_pressure,
                                           date_format=conf.date_format, clock=conf.clock_format,
                                           language=self.t.language)
        self.compact = self._is_compact()
        # a new session after Android restarted the screen part: back on the screen the user had open
        key = self.current_key if self.views else (_LAST_SCREEN[0] if self.mobile and _LAST_SCREEN else "map")
        mode = self.engine.exclusive_mode
        classes = KISS_VIEWS if mode == "kiss" else BBS_VIEWS if mode == "bbs" else TAK_VIEWS if mode == "tak" else VIEWS
        if self.mobile:  # BBS SERVER is for computers only
            classes = [c for c in classes if c is not BbsView]
        if not self.engine.config.winlink_telnet:  # hidden until the Winlink servers let the app in
            classes = [c for c in classes if c is not WinlinkView]
        self.views = [cls(self) for cls in classes]
        self.menu_views = [v for v in self.views if v.in_menu]  # the screens in the menu (rail, drawer)
        if key not in {v.key for v in self.views}:
            key = self.views[0].key
        # the index of the screen open, in the new list: the old one may point past its end (TAK and BBS SERVER
        # have fewer screens: switching TAK on crashed with an IndexError) or at another screen
        self.current = next(i for i, v in enumerate(self.views) if v.key == key)
        # a computer: the screens in sections, each on a faint tint of its own (APRS, packet radio); Settings pinned
        # under them, always in sight; the rest scrolls when the window is low
        self.rail_views = [v for v in self.menu_views if v.key != "settings"]
        self.rail_items: dict[str, drawer.RailItem] = {}
        several = len({SECTIONS.get(v.key) for v in self.rail_views} - {"app"}) > 1  # BBS, TAK: one section
        blocks: list[ft.Control] = []
        group: list[ft.Control] = []
        section = None
        for v in self.rail_views + [None]:
            sec = SECTIONS.get(v.key) if v else "end"
            if group and sec != section:
                if section == "aprs":
                    group.append(self._rail_more())
                blocks.append(drawer.section_block(group, section if several else None,
                                                   self.t(f"menu_{section}") if several and section in ("aprs", "packet")
                                                   else "", rail=True))
                group = []
            if v is None:
                break
            section = sec
            item = drawer.RailItem(v.icon, v.selected_icon, self.t(v.key), lambda _e, k=v.key: self.select(k),
                                   drawer.color(v.key))
            self.rail_items[v.key] = item
            if v.key not in MORE_KEYS:  # those are in the More menu
                group.append(item.control)
        self.rail = ft.Column(blocks, spacing=2, scroll=ft.ScrollMode.AUTO, expand=True,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        settings = next((v for v in self.menu_views if v.key == "settings"), None)
        if settings:
            self.rail_items["settings"] = drawer.RailItem(settings.icon, settings.selected_icon, self.t("settings"),
                                                          lambda _e: self.select("settings"), drawer.color("settings"))
        # a computer (and a phone): Quit at the very bottom, for whoever looks for it in the app and not on the window (#67)
        quit_item = drawer.RailItem(ft.Icons.POWER_SETTINGS_NEW, None, self.t("quit_yes"),
                                    lambda _e: self._confirm_quit(), ft.Colors.ERROR) if self.can_quit() else None
        self.rail_box = ft.Container(ft.Column(
            [ft.Container(height=6), self.rail,
             ft.Container(height=1, width=64, bgcolor=ft.Colors.OUTLINE_VARIANT),
             *([self.rail_items["settings"].control] if settings else []),
             *([quit_item.control] if quit_item else []), ft.Container(height=6)],
            spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER), width=drawer.RAIL_WIDTH)
        # a phone: About is at the end of the menu (no room for its button in the top bar)
        about = drawer.MenuRow(ft.Icons.INFO_OUTLINE, None, self.t("about"),
                               lambda _e: self.page.run_task(self._menu_about), drawer.color("about"))
        self.about_note = ft.Text(size=12, color=ft.Colors.PRIMARY, visible=False)  # a new version, when there is one
        help_row = drawer.MenuRow(ft.Icons.HELP_OUTLINE, None, self.t("help"),
                                  lambda _e: self.page.run_task(self._menu_help), drawer.color("about"))
        self.about_item = ft.Column([help_row.control, about.control,
                                     ft.Container(self.about_note, padding=ft.Padding.only(left=58))], spacing=0)
        if self.can_quit():  # a computer with the menu behind ☰, or a phone
            quit_row = drawer.MenuRow(ft.Icons.POWER_SETTINGS_NEW, None, self.t("quit_yes"),
                                      lambda _e: self.page.run_task(self._menu_quit), ft.Colors.ERROR)
            self.about_item.controls.insert(-1, quit_row.control)
        # a phone: the screens in a menu that slides in from the left (the ☰ button) and hides again
        drawer_items: list[ft.Control] = [drawer.header("APRS & Packet", VERSION_LABEL)]
        self.drawer_rows: dict[str, drawer.MenuRow] = {}
        section, group = None, []
        for v in self.menu_views + [None]:
            sec = SECTIONS.get(v.key) if v else "end"
            if group and sec != section:
                if section == "aprs":
                    group.append(self._drawer_more())
                if section == "app":
                    drawer_items += [drawer.gap(), *group]
                else:  # APRS, packet radio: on a faint tint each, as on the computer's rail
                    drawer_items.append(drawer.section_block(
                        group, section, self.t(f"menu_{section}") if section in ("aprs", "packet") else ""))
                group = []
            if v is None:
                break
            section = sec
            self.drawer_rows[v.key] = drawer.MenuRow(v.icon, v.selected_icon, self.t(v.key),
                                                     lambda _e, k=v.key: self.page.run_task(self._menu_selected, k),
                                                     drawer.color(v.key))
            if v.key not in MORE_KEYS:  # those are under More
                group.append(self.drawer_rows[v.key].control)
        self.drawer = ft.NavigationDrawer(
            controls=drawer_items + [self.about_item],
            on_dismiss=self._menu_dismissed,
            # very slightly see-through: the map shows faintly under the menu
            bgcolor=ft.Colors.with_opacity(0.94, ft.Colors.SURFACE_CONTAINER_LOW),
        )
        # the menu slides in from the side (☰): on a phone or a small screen, or on a computer when chosen
        self.side_menu = self.compact or bool(self.engine.config.menu_hidden)
        self.page.drawer = self.drawer if self.side_menu else None
        self.menu_btn = ft.IconButton(ft.Icons.MENU, tooltip=self.t("menu"), on_click=self._open_menu,
                                      visible=self.side_menu)
        pad = 6 if self.compact else 12
        # The map stays on screen under the other screens (they are opaque): hiding it would make
        # Flutter throw it away and build it again, tiles and all, at every return to it.
        self.holders = [ft.Container(v.control if v.built else None, visible=False, expand=True,
                                     padding=None if v.keep_alive else ft.Padding.all(pad),  # the map edge to edge
                                     bgcolor=None if v.keep_alive else ft.Colors.SURFACE,
                                     left=0, top=0, right=0, bottom=0)
                        for v in self.views]
        stacked = sorted(range(len(self.views)), key=lambda i: not self.views[i].keep_alive)  # the map at the bottom

        self.callsign = ft.Text(weight=ft.FontWeight.BOLD, size=18)
        # the active profile's name above; under it, small, the callsign-SSID when the name is something else,
        # and beside it the Mic-E status – or, not Mic-E, as much of the position comment as fits
        self.callsign_sub = ft.Text(size=11, color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
        for text in (self.callsign, self.callsign_sub):
            text.no_wrap, text.overflow = True, ft.TextOverflow.ELLIPSIS
        self.callsign_col = ft.Column([self.callsign, self.callsign_sub], spacing=0, tight=True,
                                      expand=True, expand_loose=True)  # only as wide as there is room
        self.symbol_pic = ft.Text(size=20)  # the profile's APRS symbol, as on the map
        # a tap on the callsign: pick another profile (SSID and symbol)
        self.callsign_btn = ft.Container(ft.Row([self.symbol_pic, self.callsign_col], spacing=6, tight=True,
                                                vertical_alignment=ft.CrossAxisAlignment.CENTER),
                                         on_click=self._pick_profile, border_radius=6,
                                         padding=ft.Padding.symmetric(vertical=2),  # no side padding: room for the SSID
                                         tooltip=self.t("profile_pick"))
        self.tnc_dot = ft.Icon(ft.Icons.CIRCLE, size=12)
        self.tnc_text = ft.Text(size=13)
        # a computer and the Raspberry Pi's web: the time (hours:minutes) before the lamps; a phone shows its own
        self.clock = ft.Text(units.current.time_text(), size=18, weight=ft.FontWeight.BOLD,
                             visible=not self.compact)
        self.is_dot = ft.Icon(ft.Icons.CIRCLE, size=12)
        self.is_box = ft.Row([self.is_dot, ft.Text("APRS-IS", size=13)], spacing=4, tight=True)
        self.gps_dot = ft.Icon(ft.Icons.CIRCLE, size=12)
        self.gps_text = ft.Text(size=13)
        self.gps_box = ft.Row([self.gps_dot, ft.Text("GPS", size=13), self.gps_text], spacing=4, tight=True,
                              visible=False)
        open_release = lambda _e: self.page.run_task(self._open_release)  # noqa: E731
        # a phone: only an icon, the top bar is narrow (the version is in the message and in About)
        self.update_btn = (self._lamp(ft.Icon(ft.Icons.NEW_RELEASES, size=16, color=ft.Colors.PRIMARY), open_release)
                           if self.compact else
                           ft.FilledTonalButton(icon=ft.Icons.NEW_RELEASES, visible=False, on_click=open_release))
        self._show_update()
        self.tx_switch = ft.Switch(label=self.t("transmit"), on_change=self._tx_changed)
        self.tx_box = ft.Container(self.tx_switch, border_radius=20, padding=ft.Padding.symmetric(horizontal=10))
        if self.compact:
            self.tx_switch.label = None
        self.callsign.size = 16 if self.compact else 18
        self.tnc_text.visible = self.gps_text.visible = not self.compact
        # a phone: TNC, IS, GPS and TX as lamps on a dashboard - green when working, grey when not,
        # TX red while transmitting is on; a tap tells the state (TX: switches it)
        # On a phone TNC, IS and GPS share one block the height of a lamp (IS and GPS above, TNC below),
        # so the callsign with its SSID has room.
        # A computer: the same lamps, larger and side by side.
        small, large = self.compact, not self.compact
        self.lamps = {key: self._lamp(text, on_click, small=small and key != "tx", large=large)
                      for key, text, on_click in (
            ("tnc", "TNC", self._tnc_info), ("is", "IS", None),
            ("gps", ft.Icon(ft.Icons.SATELLITE_ALT, size=9 if small else 20), self._gps_info),  # a satellite, not a word
            ("tx", "TX", self._tx_tap))}
        # "send my position" (once, or again and again: the tracker), a lamp in the same frame on a phone
        self.position_btn = PositionButton(self, self.compact)
        # Mic-E EMERGENCY on: red in the top bar, a tap ends it
        self.sos_chip = ft.Container(
            ft.Semantics(label=self.t("mice_sos_on"), button=True, live_region=True,
                         content=ft.Text("SOS" if self.compact else "🆘 EMERGENCY", size=12, weight=ft.FontWeight.BOLD,
                                         color=ft.Colors.WHITE)),
            bgcolor=ft.Colors.RED, border_radius=6, padding=ft.Padding.symmetric(horizontal=6, vertical=4),
            tooltip=self.t("mice_sos_on"), on_click=self._end_emergency,
            visible=self.engine.config.mic_e_status == "emergency")
        if self.compact:
            self.callsign_btn.expand = True
            links = ft.Column([ft.Row([self.lamps["is"], self.lamps["gps"]], spacing=2, tight=True),
                               self.lamps["tnc"]], spacing=2, tight=True,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER)
            # IS and GPS side by side exactly as wide as TNC below them: 20 + 2 + 20 = 42
            for lamp in ("is", "gps"):
                self.lamps[lamp].width = 20
            self.lamps["tnc"].width = 42
            row = [self.menu_btn, self.callsign_btn, links, self.sos_chip, self.update_btn, self.position_btn.control,
                   self.lamps["tx"]]
        status = ft.Container(
            ft.Row(
                row if self.compact else [
                    self.menu_btn,
                    # the lamps on the right; the profile gets what is left (a long comment is cut short)
                    ft.Container(self.callsign_btn, expand=True, alignment=ft.Alignment.CENTER_LEFT),
                    self.clock,
                    self.lamps["tnc"], self.lamps["is"], self.lamps["gps"],
                    self.sos_chip,
                    self.update_btn,
                    self.position_btn.control,
                    self.lamps["tx"],
                    ft.IconButton(ft.Icons.HELP_OUTLINE, tooltip=self.t("help"),
                                  on_click=lambda _e: manual.open_help(self), visible=not self.compact),
                    ft.IconButton(ft.Icons.INFO_OUTLINE, tooltip=self.t("about"),
                                  on_click=lambda _e: show_about(self), visible=not self.compact),
                ],
                spacing=6 if self.compact else 10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            # a phone: the menu button close to the left edge, the TX lamp a little away from the right one
            padding=ft.Padding.only(left=2, right=10, top=2, bottom=2) if self.compact
            else ft.Padding.symmetric(horizontal=16, vertical=6),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )
        self.status_bar = status
        # a station sends EMERGENCY: red over everything until acknowledged
        self.sos_bar = ft.Container(bgcolor=ft.Colors.RED_700, visible=False,
                                    padding=ft.Padding.symmetric(horizontal=12, vertical=6))
        self._refresh_sos_bar()
        self.rail_divider = ft.VerticalDivider(width=1)
        self.rail_box.visible = self.rail_divider.visible = not self.side_menu
        self.page.controls.clear()
        self.page.add(
            screens := ft.SafeArea(
                ft.Row(
                    [self.rail_box, self.rail_divider,
                     ft.Column([self.sos_bar, status, ft.Stack([self.holders[i] for i in stacked], expand=True)],
                               expand=True, spacing=0)],
                    expand=True,
                    spacing=0,
                ),
                expand=True,
                visible=not self.covered,  # the first start: the splash behind its dialogs instead
            ),
            splash := self._splash(),
        )
        self.screens, self.splash = screens, splash
        self._building = True
        try:
            self.select(key)
        finally:
            self._building = False

    @property
    def current_key(self) -> str:
        return self.views[self.current].key if self.views and 0 <= self.current < len(self.views) else ""

    # ─── "More" in the APRS section: Bulletins, APRS Thursday, who hears me, our objects ─────────────

    def _more_entries(self) -> list[tuple[str, Any, str, Any]]:
        """(key, icon, label, colour) of what is under More: the screens there are, then the two dialogs."""
        out = [(v.key, v.icon, self.t(v.key), drawer.color(v.key)) for v in self.views if v.key in MORE_KEYS]
        out.append(("hearing", ft.Icons.HEARING, self.t("hear_title"), ft.Colors.CYAN_700))
        out.append(("network", ft.Icons.HUB_OUTLINED, self.t("net_title"), ft.Colors.TEAL_400))
        out.append(("objects", ft.Icons.PLACE_OUTLINED, self.t("obj_mine"), ft.Colors.PINK_400))
        return out

    def _open_more(self, key: str) -> None:
        if key in MORE_KEYS:
            self.select(key)
        elif key == "hearing":
            from .views.hearing import open_hearing  # noqa: PLC0415
            open_hearing(self)
        elif key == "network":
            from .views.network import open_network  # noqa: PLC0415
            open_network(self)
        elif key == "objects":
            from .views import objects as objects_ui  # noqa: PLC0415
            objects_ui.open_list(self)

    def _rail_more(self) -> ft.Control:
        """A computer: More on the rail, a menu of its entries (Bulletins with its count of new ones)."""
        self.rail_items["more"] = item = drawer.RailItem(ft.Icons.MORE_HORIZ, ft.Icons.MORE_HORIZ,
                                                         self.t("menu_more"), self._rail_more_open,
                                                         ft.Colors.ON_SURFACE_VARIANT)
        self.more_menu_texts: dict[str, ft.Text] = {}
        items = []
        for key, icon, label, color in self._more_entries():
            text = self.more_menu_texts[key] = ft.Text(label)
            items.append(ft.PopupMenuItem(content=ft.Row([ft.Icon(icon, color=color, size=20), text], spacing=12),
                                          data=key))
        # opened by the item's click, where it was clicked (a PopupMenuButton round the item did not open)
        # (wrapped round the item it swallowed the item's click: it hangs beside it, a 1-pixel anchor)
        self.more_menu = ft.ContextMenu(ft.Container(width=1, height=1), items=items, primary_trigger=None,
                                        secondary_trigger=None, tertiary_trigger=None,
                                        on_select=lambda e: e.item is not None and self._open_more(e.item.data))
        return ft.Column([item.control, self.more_menu], spacing=0, tight=True,
                         horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    async def _rail_more_open(self, e) -> None:
        self.more_menu.update()
        pos = getattr(e, "global_position", None)
        await self.more_menu.open(local_position=(drawer.RAIL_WIDTH - 20, 10), global_position=pos)

    def _drawer_more(self) -> ft.Control:
        """A phone: More in the menu, opening its entries below it, a little indented."""
        self.more_row = drawer.MenuRow(ft.Icons.MORE_HORIZ, ft.Icons.MORE_HORIZ, self.t("menu_more"),
                                       lambda _e: self._toggle_more(), ft.Colors.ON_SURFACE_VARIANT)
        self.more_chevron = ft.Icon(ft.Icons.EXPAND_MORE, size=20, color=ft.Colors.ON_SURFACE_VARIANT)
        self.more_row.control.content.controls.insert(-1, self.more_chevron)
        rows = []
        for key, icon, label, color in self._more_entries():
            if key in MORE_KEYS:
                row = self.drawer_rows[key]  # the screen's own row: chosen and its count, as before
            else:
                row = drawer.MenuRow(icon, None, label, lambda _e, k=key: self.page.run_task(self._menu_more, k),
                                     color)
            rows.append(ft.Container(row.control, padding=ft.Padding.only(left=20)))
        self.more_box = ft.Column(rows, spacing=0, visible=False)
        return ft.Column([self.more_row.control, self.more_box], spacing=0)

    def _toggle_more(self, show: bool | None = None) -> None:
        self.more_box.visible = not self.more_box.visible if show is None else show
        self.more_chevron.icon = ft.Icons.EXPAND_LESS if self.more_box.visible else ft.Icons.EXPAND_MORE
        self.page.update()

    async def _menu_more(self, key: str) -> None:
        await self._close_menu()
        self._open_more(key)

    def view(self, key: str) -> View:
        v = next(v for v in self.views if v.key == key)
        v.control  # noqa: B018 - built on first use
        return v

    def _menu_index(self, view) -> int | None:
        """Where the screen is in the menu; a screen not in it marks the one it is reached from."""
        if not view.in_menu:
            parent = getattr(view, "menu_parent", None)
            view = next((v for v in self.menu_views if v.key == parent), None)
        return self.menu_views.index(view) if view in self.menu_views else None

    def has_view(self, key: str) -> bool:
        """In BBS SERVER mode only some of the views exist."""
        return any(v.key == key for v in self.views)

    def select(self, key: str, back: bool = False, force: bool = False) -> None:
        current = self.current_key if self.views and getattr(self, "current", None) is not None else None
        if (not force and not self._building and current == "settings" and key != "settings"
                and self.engine.config.configured and self.view("settings").dirty()):
            self._ask_unsaved(key, back)
            return
        if back:
            if self._history and self._history[-1] == key:
                self._history.pop()
        elif current and current != key and not self._building:
            self._history = [k for k in self._history if k != current][-self.MAX_HISTORY:] + [current]
        if key != "settings" and not self.engine.config.configured and self.has_view("settings"):
            # no callsign saved yet: nothing else can work, so Settings stays, with the callsign field
            key = "settings"
            if not self._building:  # a tap in the menu, not the screen being put together
                self.toast(self.t("call_required"), error=True)
                self.page.run_task(self.view("settings").require_call)
        index = next((i for i, v in enumerate(self.views) if v.key == key), None)
        if index is None:
            index = 0
            key = self.views[0].key
        _LAST_SCREEN[:] = [key]
        self.current = index
        chosen = self._menu_index(self.views[index])
        on_rail = self.menu_views[chosen] if chosen is not None else None
        under_more = on_rail is not None and on_rail.key in MORE_KEYS
        for k, item in self.rail_items.items():
            item.set_selected(on_rail is not None and (k == on_rail.key or (k == "more" and under_more)))
        if hasattr(self, "more_row"):
            self.more_row.set_selected(under_more)
            if under_more:  # the chosen screen in sight when the menu opens
                self.more_box.visible = True
                self.more_chevron.icon = ft.Icons.EXPAND_LESS
        for i, v in enumerate(self.menu_views):
            self.drawer_rows[v.key].set_selected(i == chosen)
        if self.holders[index].content is not self.views[index].control:
            self.holders[index].content = self.views[index].control  # built the first time it is shown
        for i, holder in enumerate(self.holders):
            holder.visible = i == index or (self.views[i].keep_alive and holder.content is not None)
        self.views[index].shown()
        self._update_status()
        self._update_back()
        self.page.update()

    # ─── engine events ────────────────────────────────────────────────────

    def _on_event(self, kind: str, data: dict[str, Any]) -> None:
        self.sounds.on_event(kind, data)
        if kind == "monitor":
            self._on_air(data.get("line", ""))
        for v in self.views:
            if v.built:
                v.on_event(kind, data)
        if kind == "message":
            self._winlink_answer(data)
            self._notify_message(data)
        elif kind == "chat" and not data.get("entry", {}).get("out"):
            self._notify_chat(data["entry"])
        elif kind == "mesnet" and data.get("kind") == "message" and data["message"].get("dir") == "in":
            self._notify_mesnet(data)
        elif kind == "ota" and data.get("entry", {}).get("kind") == "in":
            self._notify_ota(data["entry"])
        elif kind == "file_offer":
            self._file_offer(data)
        elif kind == "station_alert":
            self._station_alert(data)
        elif kind == "emergency":
            self._emergency(data)
        elif kind in ("emergency_end", "emergency_ack"):
            self._refresh_sos_bar()
            if kind == "emergency_end":
                self.toast(self.t("sos_ended", call=data["call"]))
        elif kind == "bell":
            self._bell(data["remote"])
        elif kind == "query" and not self._away():
            code = {"position": "?APRSP", "status": "?APRSS", "direct": "?APRSD", "trace": "?APRST",
                    "version": "?APRSV"}.get(
                data.get("query", ""), data.get("query", ""))
            self.toast(self.t("q_answered", call=data.get("from", ""), query=code))
        self._schedule_flush()

    def _bell(self, remote: str) -> None:
        """The other side of a connected link sent :BELL: a sound and a notice (the system's while nobody looks)."""
        text = self.t("term_bell", call=remote)
        self.sounds.play("message")
        if self._away():
            if self.android:
                android_notify.notify(text, self.t("terminal"), self.t("terminal"))
            elif not self.mobile and not getattr(self.page, "web", False):
                desktop_notify.notify(text, self.t("terminal"), "message")
        self.toast(text)

    def _emergency(self, data: dict[str, Any]) -> None:
        """A station sends a Mic-E EMERGENCY: a siren, the system's notification (always: somebody may need
        help) and the red bar over the screen until it is acknowledged."""
        text = self.t("sos_heard", call=data["call"])
        self.sounds.play("sos")
        if self.android:
            android_notify.notify(text, self.t("sos_title"), self.t("watch_title"),
                                  channel=android_notify.WATCH_CHANNEL, nid=android_notify.WATCH_ID)
        elif not self.mobile and not getattr(self.page, "web", False):
            desktop_notify.notify(text, self.t("sos_title"), "message")
        self._refresh_sos_bar()

    def _sos_text(self, item: dict[str, Any]) -> str:
        """"N0CALL sends EMERGENCY · 12 km SW · 3 min ago"."""
        parts = [self.t("sos_heard", call=item["call"])]
        here = self.engine.my_position()
        lat, lon = item.get("latitude"), item.get("longitude")
        if here and lat is not None and lon is not None:
            parts.append(f"{distance_short(distance_km(*here, lat, lon))} {bearing(*here, lat, lon)}")
        minutes = int((time.time() - item["since"]) // 60)
        parts.append(self.t("sos_since", m=minutes))
        return " · ".join(parts)

    def _refresh_sos_bar(self) -> None:
        """The red bar: the newest EMERGENCY not acknowledged yet (and how many more); hidden when none."""
        bar = getattr(self, "sos_bar", None)
        if bar is None:
            return
        waiting = self.engine.emergencies.waiting()
        bar.visible = bool(waiting)
        if waiting:
            item = waiting[0]
            call = item["call"]
            text = self._sos_text(item) + (" " + self.t("sos_more", n=len(waiting) - 1) if len(waiting) > 1 else "")
            white = ft.Colors.WHITE
            head = [
                ft.Icon(ft.Icons.EMERGENCY, color=white),
                ft.Text(text, color=white, weight=ft.FontWeight.BOLD, expand=True, max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS),
            ]
            buttons = [
                ft.TextButton(self.t("sos_show"), icon=ft.Icons.MAP_OUTLINED,
                              style=ft.ButtonStyle(color=white, icon_color=white),
                              on_click=lambda _e, c=call: self.show_station(c)),
                ft.FilledButton(self.t("sos_ack"), icon=ft.Icons.CHECK,
                                style=ft.ButtonStyle(bgcolor=white, color=ft.Colors.RED_900),
                                tooltip=self.t("sos_ack_tip"),
                                on_click=lambda _e, c=call: self.engine.acknowledge_emergency(c)),
            ]
            if self.compact:
                # a phone: the text on its own line, the buttons under it (a wrapping Row is a Flutter
                # Wrap, which cannot hold the expanded text and greys out the whole screen)
                bar.content = ft.Column([
                    ft.Row(head, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row(buttons, spacing=8, alignment=ft.MainAxisAlignment.END),
                ], spacing=4, tight=True)
            else:
                bar.content = ft.Row(head + buttons, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        with contextlib.suppress(Exception):  # not on the page yet
            bar.update()

    def _station_alert(self, data: dict[str, Any]) -> None:
        """A highlighted callsign came on the air, came near or is heard directly: a bubble and a sound, and
        the system's notification while nobody looks."""
        call, kind = data["call"], data["kind"]
        text = self.t(f"alert_{kind}", call=call, d=distance_text(data.get("km") or 0), m=data.get("minutes") or 0)
        self.sounds.play("meet")
        if self._away():
            if self.android:
                android_notify.notify(text, self.t("watch_title"), self.t("watch_title"),
                                      channel=android_notify.WATCH_CHANNEL, nid=android_notify.WATCH_ID)
            elif not self.mobile and not getattr(self.page, "web", False):
                desktop_notify.notify(text, self.t("watch_title"), "message")
        self.show_dialog(ft.SnackBar(
            ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING, width=520, duration=10000, persist=False,
            show_close_icon=True,
            action=ft.SnackBarAction(self.t("road_show"), on_click=lambda _e, c=call: self.show_station(c))))

    def _file_offer(self, offer: dict[str, Any]) -> None:
        """Another station wants to send a file: take it or not (from any screen)."""
        remote = offer["remote"]

        def answer(yes: bool) -> None:
            self.pop_dialog()
            self.engine.answer_file(remote, yes)
            if yes and self.has_view("files"):
                self.select("files")

        self.sounds.play("message")
        if not self._foreground:
            android_notify.notify(self.t("files_offer_title"), self.t("files_offer_text", call=remote,
                                  name=offer["name"], size=size_text(offer["size"])), self.t("files"))
        elif self._window_away and not self.mobile:
            desktop_notify.notify(self.t("files_offer_title"), self.t("files_offer_text", call=remote,
                                  name=offer["name"], size=size_text(offer["size"])), "file")
        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("files_offer_title")),
            content=ft.Text(self.t("files_offer_text", call=remote, name=offer["name"], size=size_text(offer["size"]))),
            actions=[ft.TextButton(self.t("files_refuse"), on_click=lambda _e: answer(False)),
                     ft.FilledButton(self.t("files_accept_one"), icon=ft.Icons.DOWNLOAD, on_click=lambda _e: answer(True))],
        ))

    def _schedule_flush(self) -> None:
        if self._flush_pending or self._closing:
            return
        if self.screen_hidden() and not getattr(getattr(self, "nav", None), "target", None):
            return
        if getattr(getattr(self.page, "session", None), "connection", True) is None:
            return  # the browser went away (web): a task for it would never run (and warn)
        self._flush_pending = True
        try:
            self.page.run_task(self._flush)
        except Exception:  # noqa: BLE001 - the page is gone (session closed)
            self._flush_pending = False

    async def _flush(self) -> None:
        await asyncio.sleep(FLUSH_DELAY)
        self._flush_pending = False
        self.refresh_now()

    def refresh_now(self) -> None:
        if self._closing or not self.views:
            return
        if getattr(getattr(self.page, "session", None), "connection", True) is None:
            return  # the browser went away (web): nothing to draw until it reconnects
        if self.screen_hidden():  # drawn again on resume; only what must go on meanwhile
            for v in self.views:
                if v.built:
                    try:
                        v.refresh_hidden()
                    except Exception:  # noqa: BLE001
                        _LOGGER.exception("Refreshing %s in the background failed", v.key)
            return
        _WATCH_WAKE.set()
        self._update_status()
        try:
            self.views[self.current].refresh()
        except Exception:  # noqa: BLE001 - a view error must not stop the updates
            _LOGGER.exception("Refreshing %s failed", self.current_key)
        self.update_shown()

    def update_shown(self) -> None:
        """Send the phone (or the browser) only what can have changed on screen: the top bar, the menu's badges and
        the screen shown – not the whole app (the map with its hundreds of markers under the other screens, every
        other screen): Flet compares every control it is given, and the whole page took tens of milliseconds a
        time on a computer, many times that on a phone, while a tap waited behind it."""
        holders = getattr(self, "holders", None)
        own = None
        if holders and self.views:
            with contextlib.suppress(Exception):
                own = self.views[self.current].parts()
        parts = [getattr(self, "status_bar", None), *(own if own is not None else
                                                      [holders[self.current] if holders else None])]
        if getattr(self, "rail_box", None) is not None and self.rail_box.visible:
            parts.append(self.rail_box)
        page = self.page
        # what lies over the screen: open dialogs, bottom sheets and bars, the menu drawer
        parts += [getattr(page, "_dialogs", None), getattr(page, "_overlay", None), getattr(page, "drawer", None)]
        parts = [c for c in parts if c is not None and _on_page(c)]
        try:
            self.page.update(*parts) if parts else self.page.update()
        except RuntimeError:  # not on the page (yet): the whole page then
            self.page.update()

    def _tick_clock(self) -> None:
        """The top bar's clock: redrawn only when the minute has changed."""
        clock = getattr(self, "clock", None)
        if clock is None or not clock.visible or self.screen_hidden():
            return
        now = units.current.time_text()
        if clock.value != now:
            clock.value = now
            with contextlib.suppress(RuntimeError):  # not on the page (yet)
                clock.update()
            if getattr(self, "sos_bar", None) is not None and self.sos_bar.visible:
                self._refresh_sos_bar()  # "… 3 min ago" goes on

    async def _tick(self) -> None:
        """Ages, map markers skipped by the rate limit and the like; on "auto", a changed desktop theme."""
        n = 0
        while not self._closing:
            await asyncio.sleep(TICK_SECONDS)
            n += 1
            try:  # the app's clock must never stop: an error is logged, the next tick comes anyway
                if (n % THEME_EVERY == 0 and self.engine.config.theme == "auto" and not self.mobile
                        and not getattr(self, "_preview", None)):
                    await self.apply_theme()
                self.refresh_now()
                self._tick_clock()
                if _DISK_LOW and _DISK_LOW[-1] > self._disk_told:  # the disk is nearly full: said once an hour
                    self._disk_told = _DISK_LOW[-1]
                    self.toast(self.t("disk_low", mb=diskguard.MIN_FREE_MB), error=True, seconds=15)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Tick")
            try:
                if not self._notify_asked and self.android and self._foreground and self.engine.config.configured:
                    self._notify_asked = True  # Android 13+: notifications (new messages) need a yes
                    android_notify.ask_permission()
                if self.android:  # TAK users on the network: Android drops multicast without a lock
                    want = bool(self.engine.takgate and self.engine.config.tak_net_in)
                    if want != self.__dict__.get("_multicast_on", False):
                        self._multicast_on = want
                        android_notify.multicast(want)
                if getattr(self, "phone_gps", None):
                    self.phone_gps.check()  # the tracker or navigation switched: fixes closer or further apart
                self._road_check()
                self._drive_check()
                self._stand_check()
                self._ota_watch()
                self._bt_silent_check()
            except Exception:  # noqa: BLE001 - a warning is not worth stopping the app's clock
                logging.getLogger(__name__).exception("Road alerts")

    def _tnc_why(self, st: dict) -> str:
        """Why the TNC is not connected, and when the next try comes: "The serial port … is not there · again in 16 s"."""
        why = self.t.error(st.get("tnc_error"))
        again = self.t("tnc_retry_in", s=st["tnc_retry_in"]) if st.get("tnc_retry_in") is not None else ""
        return " · ".join(x for x in (why, again) if x)

    def _bt_silent_check(self) -> None:
        """A TNC port open for 30 s that brings nothing useful – say what usually helps (#6). Once per connection:
        a macOS Bluetooth serial port without a single byte; a serial port with bytes but no KISS frame (its speed,
        or the radio's KISS mode)."""
        conn, conf = self.engine.connection, self.engine.config
        since = conn.connected_since
        if not since or self.__dict__.get("_bt_silent_told") == since:
            return
        hint = connection.link_hint(conn, conf.connection, conf.device, sys.platform, time.time())
        if hint is None:
            return
        self._bt_silent_told = since
        if hint == "silent":
            icon, title = ft.Icons.BLUETOOTH_DISABLED, self.t("bt_silent_title")
            text = self.t("bt_silent_text", device=conf.device)
        else:
            icon, title = ft.Icons.WARNING_AMBER, self.t("no_kiss_title")
            text = self.t("no_kiss_text", device=conf.device, baud=conf.baudrate, bytes=conn.bytes_in)
        self.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(icon, color=ft.Colors.ERROR), ft.Text(title)], spacing=8),
            content=ft.Text(text, width=460),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.pop_dialog())]))

    async def apply_theme(self) -> None:
        if self.engine.config.theme == "auto":
            self._desktop_dark = await asyncio.to_thread(theme.desktop_prefers_dark)
        mode = theme.theme_mode(self.engine.config.theme, self._desktop_dark)
        if self._scheme() != getattr(self, "_shown_scheme", theme.DEFAULT_SCHEME):  # the settings came after the start
            self._shown_scheme = self._scheme()
            self.page.theme = self._theme(dark=False)
            self.page.dark_theme = self._theme(dark=True)
            self.page.update()
        if mode != self.page.theme_mode:
            self.page.theme_mode = mode
            self.page.update()
        self._title_bar()

    def _title_bar(self) -> None:
        """Linux on X11: the window manager's title bar dark or light with the app (Settings › Appearance).
        At the start the window may not be listed yet: tried again for a few seconds."""
        if self.mobile or getattr(self.page, "web", False) or not titlebar.usable():
            return
        mode = self.page.theme_mode
        dark = True if mode == ft.ThemeMode.DARK else False if mode == ft.ThemeMode.LIGHT else None

        async def go() -> None:
            for _ in range(10):
                if await asyncio.to_thread(titlebar.set_dark, dark):
                    return
                await asyncio.sleep(1)

        self.page.run_task(go)

    def set_menu_hidden(self, hidden: bool) -> None:
        """From Settings (a computer): the menu behind ☰ or the rail, at once and saved."""
        self.engine.config.menu_hidden = bool(hidden)
        self.side_menu = self.compact or bool(self.engine.config.menu_hidden)
        self.page.drawer = self.drawer if self.side_menu else None
        self.menu_btn.visible = self.side_menu
        self.rail_box.visible = self.rail_divider.visible = not self.side_menu
        self._show_update()
        self.save_config_soon()
        self.refresh_now()

    def _scheme(self) -> str:
        """The colour scheme chosen; the default until the settings are loaded."""
        engine = getattr(self, "engine", None)
        return theme.scheme_name(engine.config.color_scheme if engine else None)

    def preview_look(self, mode: str, scheme: str) -> None:
        """From Settings: the appearance and the colours shown at once, but only saved with Save (leaving
        Settings without saving brings the saved look back: restore_look)."""
        self._preview = (mode if mode in theme.MODES else "auto", theme.scheme_name(scheme))
        self._show_look(*self._preview)

    def restore_look(self) -> None:
        """The saved appearance and colours again (after Save, or when the changes are thrown away)."""
        self._preview = None
        self._show_look(self.engine.config.theme, self.engine.config.color_scheme)

    def _show_look(self, mode: str, scheme: str) -> None:
        scheme = theme.scheme_name(scheme)
        if scheme != getattr(self, "_shown_scheme", theme.DEFAULT_SCHEME):
            self._shown_scheme = scheme
            self.page.theme = theme.base(False, scheme, **self._look_extra())
            self.page.dark_theme = theme.base(True, scheme, **self._look_extra())
        self.page.theme_mode = theme.theme_mode(mode, self._desktop_dark)
        self.page.update()
        self._title_bar()

    def _update_status(self) -> None:
        st = self.engine.status()
        call = st["callsign"] or "—"
        name = self.profile_name()
        self.callsign.value = name or call  # the active profile's name (the callsign, if that is its name)
        conf = self.engine.config
        extra = (self.t(f"mice_{conf.mic_e_status}") if conf.mic_e and conf.mic_e_status in MIC_E_STATUS
                 else (conf.comment or "").strip())
        sub = [*([call] if name and name != call else []), *([extra] if extra and conf.configured else [])]
        self.callsign_sub.value = " · ".join(sub)
        self.callsign_sub.visible = bool(sub)
        self.callsign_btn.tooltip = (f"{call} · {self.t('profile_pick')}" if name and name != call
                                     else self.t("profile_pick"))
        sym = self.engine.config.symbol or ""
        pic, name, _known = symbol_info(sym[:1], sym[1:], self.t.language) if len(sym) == 2 else ("", "", False)
        self.symbol_pic.value, self.symbol_pic.tooltip = pic, name or None
        self.symbol_pic.visible = bool(pic) and self.engine.config.configured
        off = st.get("tnc_off")  # no TNC wanted (Settings › TNC: Use a TNC off): grey, not an error
        self.tnc_dot.color = ft.Colors.GREEN if st["tnc_connected"] else ft.Colors.OUTLINE if off else ft.Colors.RED
        self.tnc_text.value = (self.t("connected") if st["tnc_connected"] else self.t("tnc_off_state") if off
                               else self.t("disconnected"))
        self.tnc_text.tooltip = None if st["tnc_connected"] or off else self._tnc_why(st) or None
        aprsis = st.get("aprsis")
        self.is_box.visible = aprsis is not None
        if aprsis:
            self.is_dot.color = (ft.Colors.RED if time.monotonic() < self._is_sent_until else  # just sent
                                 ft.Colors.GREEN if aprsis["verified"] else
                                 ft.Colors.AMBER if aprsis["connected"] else ft.Colors.RED)
        gps = st.get("gps")
        self.gps_box.visible = gps is not None
        if gps:
            # green: a fix · amber: the module talks, no fix yet · red: no module (or a setting is wrong)
            fix, talking = gps.get("fix"), gps.get("connected")
            self.gps_dot.color = ft.Colors.GREEN if fix else ft.Colors.AMBER if talking else ft.Colors.RED
            accuracy = gps.get("accuracy")
            self.gps_text.value = ((f"±{accuracy:.0f} m" if accuracy else self.t("gps_phone")) if fix and gps.get("phone")
                                   else self.t("gps_sats", n=gps["satellites"]) if fix else
                                   self.t("gps_nofix") if talking else
                                   self.t("tnc_connecting") if gps.get("connecting") else self.t("disconnected"))
            self.gps_box.tooltip = gps.get("error") or None
        self.tx_switch.value = st["tx_enabled"]
        self.tx_switch.disabled = not self.engine.config.configured
        self.tx_switch.tooltip = self.t("tx_on") if st["tx_enabled"] else self.t("tx_off")
        on_air = time.monotonic() < self._on_air_until
        self.tx_box.bgcolor = (ft.Colors.RED if on_air else ft.Colors.ERROR_CONTAINER) if st["tx_enabled"] else None
        self._light("tnc", "on" if st["tnc_connected"] else None)
        self.lamps["is"].visible = aprsis is not None
        sent_is = time.monotonic() < self._is_sent_until  # red for a second while something went to APRS-IS
        self._light("is", "tx" if aprsis and sent_is else "on" if aprsis and aprsis["verified"] else None)
        self.lamps["gps"].visible = gps is not None
        self._light("gps", "on" if gps and gps.get("fix") else None)
        # TX: red frame and text while transmitting is allowed, all red only while the radio is on air
        self._light("tx", ("tx" if on_air else "armed") if st["tx_enabled"] else None)
        # what a lamp means, on a computer when the mouse is over it (a phone tells it on a tap)
        self.lamps["tnc"].tooltip = f"TNC: {self.tnc_text.tooltip or self.tnc_text.value}"
        self.lamps["is"].tooltip = (f"APRS-IS: {aprsis.get('server') or ''} {aprsis.get('error') or ''}".strip()
                                    if aprsis else None)
        self.lamps["gps"].tooltip = f"GPS: {self.gps_box.tooltip or self.gps_text.value}" if gps else None
        self.lamps["tx"].tooltip = self.t("tx_on") if st["tx_enabled"] else self.t("tx_off")
        if hasattr(self, "position_btn"):
            self.position_btn.refresh()
        ota_new = 0
        if self.has_view("ota"):  # the bot's answers while away (a chaser on our op, a QSL…)
            ota_new = 0 if self.current_key == "ota" else self.engine.ota_unread()
        if self.has_view("messages"):
            messages = self.view("messages")
            badge = str(messages.unread_total) if messages.unread else None
            # on the plain and the selected icon: the count stays while Messages is open, until they are read
            self.rail_items["messages"].set_badge(badge)
            self.drawer_rows["messages"].set_badge(badge)  # a pill at the right of the row
            mesnet_new = self.view("mesnet").unread_total if self.has_view("mesnet") else 0
            total = (messages.unread_total if messages.unread else 0) + ota_new + mesnet_new
            self.menu_btn.badge = str(total) if total else None  # the menu is closed on a phone: shown on ☰
        if self.has_view("mesnet") and "mesnet" in self.rail_items:
            n = self.view("mesnet").unread_total
            self.rail_items["mesnet"].set_badge(str(n) if n else None)
            self.drawer_rows["mesnet"].set_badge(str(n) if n else None)
        more_new = ota_new
        def unread(key: str, nws: bool) -> int:
            return 0 if self.current_key == key or not self.has_view(key) else self.engine.bulletins_unread(nws)

        for key, new in (("bulletins", unread("bulletins", False)), ("wxalerts", unread("wxalerts", True)),
                         ("ota", ota_new)):
            if not self.has_view(key):
                continue
            badge = str(new) if new else None
            if key in ("bulletins", "wxalerts"):
                more_new += new
            if key in self.rail_items:
                self.rail_items[key].set_badge(badge)
            if key in self.drawer_rows:
                self.drawer_rows[key].set_badge(badge)
            if key in getattr(self, "more_menu_texts", {}):
                self.more_menu_texts[key].value = self.t(key) + (f" ({badge})" if badge else "")
        more_badge = str(more_new) if more_new else None  # Bulletins, Weather alerts and APRS OTA are under More
        if "more" in self.rail_items:
            self.rail_items["more"].set_badge(more_badge)
        if hasattr(self, "more_row"):
            self.more_row.set_badge(more_badge if not self.more_box.visible else None)

    # ─── new versions ─────────────────────────────────────────────────────

    # ─── internet: the map falls back to the offline map without it ──────

    no_internet = False

    @staticmethod
    def _internet_up() -> bool:
        import socket  # noqa: PLC0415

        host = os.environ.get("APRS_KISS_TILE_CHECK_HOST", "tile.openstreetmap.org")  # tests point it elsewhere
        try:
            with socket.create_connection((host, 443), timeout=4):
                return True
        except OSError:
            return False

    INTERNET_EVERY = 60  # seconds between checks
    INTERNET_FAILS = 3  # failed checks in a row before the map goes offline…
    INTERNET_RETRY = 15  # …this many seconds apart
    RESUME_GRACE = 20  # back from the background: the phone's network wakes up first

    _foreground = True
    _resumed_at = 0.0

    def _lifecycle(self, e) -> None:
        state = getattr(e, "state", None)
        value = getattr(state, "value", state)
        _LOGGER.info("Lifecycle: %s (screen %s)", value, getattr(self, "current", None))
        if value == "inactive":
            with contextlib.suppress(Exception):  # iOS: still on screen – the location takes its off-screen settings
                if getattr(self, "phone_gps", None):
                    self.phone_gps.leaving()
        elif value in ("resume", "show"):
            was_bg = not self._foreground
            self._foreground = True
            with contextlib.suppress(Exception):  # inactive and back without leaving (Control Center, a call)
                if not was_bg and getattr(self, "phone_gps", None):
                    self.phone_gps.back_on_screen()
            if was_bg:
                _phone_gps_screen(self)
                self._resumed_at = time.monotonic()
                with contextlib.suppress(Exception):  # back on screen: the whole screen sent again, fresh
                    self.refresh_now()
                for v in getattr(self, "views", []):
                    if v.built:
                        with contextlib.suppress(Exception):
                            v.resumed()
            with contextlib.suppress(Exception):  # a radio plugged in meanwhile: connect it now
                self.engine.connection.retry_now()
            if was_bg:
                with contextlib.suppress(Exception):  # the power cable plugged in or out meanwhile
                    self.page.run_task(self._resume_screen)
            if getattr(self, "_open_pending", None):  # a message notification was tapped (or the app opened)
                self._open_notified()
            if getattr(self, "_drive_pending", False):  # the notification was tapped (or the app opened): ask now
                self._drive_pending = False
                android_notify.cancel()
                self._offer_tracker()
            if getattr(self, "_stand_pending", False):  # standing long with the tracker on: ask now
                self._stand_pending = False
                android_notify.cancel()
                self._offer_tracker_off()
        elif value in ("pause", "hide", "detach"):
            if self._foreground:
                with contextlib.suppress(Exception):  # the OTA bot's unread answers: in the notifications too
                    if self.android and self.has_view("ota") and self.current_key != "ota":
                        self._ota_notice()
                with contextlib.suppress(Exception):  # unread messages left on screen: they stay in the notifications
                    self._unread_notice()
            self._foreground = False
            _phone_gps_screen(self)

    def screen_hidden(self) -> bool:
        """A phone app not on screen: nothing drawn would be seen, and drawing it (with the background service
        keeping the app running) only costs battery. A computer's window behind others goes on drawing."""
        return self.mobile and not self._foreground

    def _checking_paused(self) -> bool:
        """In the background (or just back) a phone may cut the app off the network for a while
        (battery savers, Xiaomi above all): that is not "no internet" and must not flip the map."""
        return not self._foreground or time.monotonic() - self._resumed_at < self.RESUME_GRACE

    async def _watch_internet(self) -> None:
        """Every minute: can the map tiles be reached? Only after several failed tries in a row the
        maps switch to the offline map by themselves (and back as soon as the internet answers),
        with a short notice."""
        await asyncio.sleep(3)  # let the window come up first, so the notice is seen
        fails, first = 0, True
        while not self._closing:
            if self._checking_paused():
                await asyncio.sleep(self.RESUME_GRACE if not self._foreground else 5)
                continue
            up = await asyncio.to_thread(self._internet_up)
            if self._closing:
                return
            if self._checking_paused():
                continue  # it went to the background while asking: the answer means nothing
            fails = 0 if up else fails + 1
            need = 1 if first else self.INTERNET_FAILS  # just started with no internet: offline at once
            first = False
            if (up and self.no_internet) or (fails >= need and not self.no_internet):
                self.no_internet = not up
                self.base_maps_changed()
                if not self.engine.config.map_offline:
                    self.toast(self.t("net_offline") if self.no_internet else self.t("net_online"), seconds=10)
                self.page.update()
            await asyncio.sleep(self.INTERNET_RETRY if 0 < fails < self.INTERNET_FAILS else self.INTERNET_EVERY)

    async def set_map_files(self, paths: list[str]) -> list:
        """The imported offline maps changed (settings): reopen them and redraw the maps."""
        self.engine.config.map_files = "\n".join(paths)
        failed = await asyncio.to_thread(offline_map.set_custom_maps, paths, self.engine.config.map_auto_order)
        self.base_maps_changed()
        self.save_config_soon()
        return failed

    def has_imported_maps(self) -> bool:
        return bool(offline_map.custom_maps() or offline_map.dos_maps())

    def wanted_map_mode(self) -> str:
        """What the user chose in the map menu."""
        conf = self.engine.config
        if not conf.map_offline:
            return "topo" if conf.map_online == "otm" else "online"
        return "imported" if conf.map_imported and self.has_imported_maps() else "basic"

    def map_mode(self) -> str:
        """What is shown: without internet an offline map even when online was chosen."""
        if not self.offline_map():
            return "topo" if self.engine.config.map_online == "otm" else "online"
        return "imported" if self.engine.config.map_imported and self.has_imported_maps() else "basic"

    def imported_shown(self) -> bool:
        return self.map_mode() == "imported"

    def set_map_mode(self, mode: str) -> None:
        conf = self.engine.config
        conf.map_offline = mode not in ("online", "topo")
        if mode in ("online", "topo"):
            conf.map_online = "otm" if mode == "topo" else "osm"
        else:
            conf.map_imported = mode == "imported"
        self.base_maps_changed()
        self.save_config_soon()
        if mode in ("online", "topo") and self.no_internet:
            self.toast(self.t("net_offline"), seconds=6)
        self.page.update()

    def base_maps_changed(self) -> None:
        for v in self.views:
            if v.built and hasattr(v, "base_map_changed"):
                v.base_map_changed()

    def offline_map(self) -> bool:
        """The offline base map: chosen by the user, or because there is no internet."""
        return bool(self.engine.config.map_offline or self.no_internet)

    async def _check_updates_later(self) -> None:
        """Once a day at most: a while after the start so it does not slow it down, then while the app runs (an
        iGate or a digipeater may run for weeks: it heard of no new version before)."""
        self.update_state = await asyncio.to_thread(updates.load, self.folder)
        self._show_update()
        if self.android:  # a package of an update that went in only takes space now
            from . import android_update  # noqa: PLC0415

            await asyncio.to_thread(android_update.clean)
        elif self.page.web:  # the Raspberry Pi station server: a package of an update that went in
            from . import pi_update  # noqa: PLC0415

            await asyncio.to_thread(pi_update.clean)
        else:  # Windows: an installer of an update that went in (elsewhere there is none to find)
            from . import desktop_update  # noqa: PLC0415

            await asyncio.to_thread(desktop_update.clean)
        await asyncio.sleep(10)
        while not self._closing:
            if self.engine.config.check_updates and not distribution.store_updates():
                try:
                    await self.check_updates(force=False)  # asks GitHub only when the last check is a day old
                except Exception:  # noqa: BLE001 - the next hour tries again
                    _LOGGER.exception("Update check")
            await asyncio.sleep(updates.WAKE_EVERY)

    async def _device_db(self) -> None:
        """The APRS device database (who sends with what): the fetched copy, a fresh one once a week."""
        await asyncio.to_thread(deviceid.load, self.folder)
        await asyncio.sleep(deviceid.refresh_delay())
        if self.engine.config.check_updates and not self._closing:
            try:
                await asyncio.to_thread(deviceid.refresh, self.folder, f"aprs-kiss/{VERSION}")
            except (OSError, ValueError) as err:
                _LOGGER.debug("Device database not refreshed: %s", err)

    async def check_updates(self, force: bool = True) -> None:
        self.update_state = await asyncio.to_thread(updates.check, self.folder, force, None,
                                                    self.engine.config.update_beta)
        self._show_update()
        st = self.update_state
        if st.available and st.notified != st.latest and not self._closing:
            st.notified = st.latest
            await asyncio.to_thread(updates.save, self.folder, st)
            self.show_dialog(ft.SnackBar(
                ft.Text(self.t("update_available", version=st.latest)),
                action=ft.SnackBarAction(label=self.t("update_download" if self.android or self._self_update()
                                                      else "update_show"),
                                         on_click=lambda _e: self.page.run_task(self._open_release)),
                # persist=False: with an action button Flutter would keep the bar until it is closed by hand
                duration=10000, persist=False, behavior=ft.SnackBarBehavior.FLOATING, width=520,
            ))
        self.refresh_now()

    _wakelock = None
    _screen_kept: bool | None = None
    _battery = None
    _power: bool | None = None  # on external power (True), on battery (False), or not known (None)

    async def apply_screen(self) -> None:
        """Settings › Keep the screen on: never, while TAK runs, while plugged in, or always (while the app
        is open)."""
        mode = self.engine.config.keep_screen_on
        if mode == "power" and self._battery is None:
            await self._watch_power()
        want = keep_screen.wanted(mode, self.engine.tak_mode, self._power)
        if want == self._screen_kept:
            return
        try:
            if self._wakelock is None:
                self._wakelock = ft.Wakelock()
            await (self._wakelock.enable() if want else self._wakelock.disable())
            self._screen_kept = want
        except Exception as err:  # noqa: BLE001 - e.g. not supported on this platform
            _LOGGER.info("Keep the screen on: %s", err)

    async def _watch_power(self) -> None:
        """Start hearing of the power cable (Flet's Battery: Android, iOS, macOS, Windows, Linux): plugging it
        in or out switches the screen-keeping while the app runs."""
        try:
            self._battery = ft.Battery(on_state_change=self._power_changed)
        except Exception as err:  # noqa: BLE001 - no battery service here
            _LOGGER.info("Battery state: %s", err)
            self._battery = False
            return
        await self._read_power()

    async def _read_power(self) -> None:
        if not self._battery:
            return
        try:
            state = await self._battery.get_battery_state()
        except Exception as err:  # noqa: BLE001 - a computer without a battery, the browser
            _LOGGER.info("Battery state: %s", err)
            state = None
        self._power = keep_screen.plugged_in(getattr(state, "value", state))

    async def _power_changed(self, e) -> None:
        state = getattr(e, "state", None)
        self._power = keep_screen.plugged_in(getattr(state, "value", state))
        _LOGGER.info("Power: %s", {True: "plugged in", False: "on battery"}.get(self._power, "not known"))
        if self.engine.config.keep_screen_on == "power":
            await self.apply_screen()

    async def _resume_screen(self) -> None:
        """Back on screen: the cable may have been plugged in or out while the events did not come."""
        if self.engine.config.keep_screen_on == "power":
            await self._read_power()
            await self.apply_screen()

    @property
    def android(self) -> bool:
        return self.page.platform == ft.PagePlatform.ANDROID

    @property
    def ios(self) -> bool:
        return self.page.platform == ft.PagePlatform.IOS

    def _self_update(self) -> bool:
        """The built Windows app and the Raspberry Pi station server install the update themselves (after
        asking); elsewhere the release page opens."""
        if distribution.store_updates():
            return False
        if self.page.web:
            from . import pi_update  # noqa: PLC0415

            return pi_update.available(self.update_state)
        from . import desktop_update  # noqa: PLC0415

        return desktop_update.available(self.update_state)

    def update_url(self) -> str:
        """Android: the new .apk itself (the browser downloads it, a tap installs it); elsewhere the release page."""
        st = self.update_state
        return st.apk_url if self.android and st.apk_url else st.url

    async def _open_release(self) -> None:
        if self.android and not self.update_state.apk_url and not distribution.store_updates():
            # the last check saw the release before its Android package was uploaded: asked again now
            self.update_state = await asyncio.to_thread(updates.check, self.folder, True, None,
                                                        self.engine.config.update_beta)
            self._show_update()
        if self.android and self.update_state.apk_url and not distribution.store_updates():
            from . import update_ui  # noqa: PLC0415 - downloaded and installed by the app itself

            await update_ui.run(self)
            return
        if self._self_update():
            from . import update_ui  # noqa: PLC0415

            await (update_ui.run_pi(self) if self.page.web else update_ui.run_windows(self))
            return
        url = self.update_url()
        await ft.UrlLauncher().launch_url(url)
        if url.endswith(".apk"):
            self.toast(self.t("update_apk_hint"), seconds=10)

    def _show_update(self) -> None:
        st = self.update_state
        if distribution.store_updates():  # Google Play updates it
            st = self.update_state = updates.UpdateState()
        self.update_btn.visible = st.available
        if isinstance(self.update_btn, ft.FilledTonalButton):
            self.update_btn.content = self.t("update_button", version=st.latest)
        self.update_btn.tooltip = self.t("update_button", version=st.latest)
        if getattr(self, "side_menu", self.compact):  # the menu's About item says it too
            self.about_note.value = self.t("update_button", version=st.latest) if st.available else ""
            self.about_note.visible = st.available

    def _tx_changed(self, e) -> None:
        self.engine.set_tx(bool(e.control.value))

    # ─── helpers for the views ────────────────────────────────────────────

    def save_config_soon(self) -> None:
        """Save a view-only choice in the background; the connection is not restarted."""
        self.page.run_task(self._save_config, self.engine.config)

    def set_show_internet(self, value: bool) -> None:
        """Map and station list share this choice; it is saved, the connection is not restarted."""
        self.engine.config.show_internet = value
        self.save_config_soon()
        for key in ("map", "stations"):
            if self.has_view(key):
                self.view(key).force()
        self.refresh_now()

    def trail_colors(self) -> dict[str, str]:
        """The trail colour chosen for a station (its details: Trail colour), by callsign; the others have
        their own (trails.auto_color)."""
        return trails.parse_colors(self.engine.config.trail_colors)

    def set_trail_color(self, call: str, color: str | None) -> None:
        colors = self.trail_colors()
        if color:
            colors[call.upper()] = color
        else:
            colors.pop(call.upper(), None)
        self.engine.config.trail_colors = ",".join(f"{c}={v}" for c, v in sorted(colors.items()))
        self._trails_changed()

    def trail_calls(self) -> set[str]:
        """The tracked stations (their details: Track): their trails on the map even with the trails off."""
        return trails.parse_calls(self.engine.config.trail_calls)

    def set_trail_tracked(self, call: str, on: bool) -> None:
        calls = self.trail_calls()
        if on:
            calls.add(call.upper())
        else:
            calls.discard(call.upper())
        self.engine.config.trail_calls = ",".join(sorted(calls))
        self._trails_changed()

    def _trails_changed(self) -> None:
        self.save_config_soon()
        if self.has_view("map"):
            self.view("map").force()
        self.page.update()

    def tracked(self) -> set[str]:
        return {c.strip().upper() for c in self.engine.config.tracked_callsigns.replace(" ", ",").split(",")
                if c.strip()}

    # ─── profiles: one callsign, named profiles, each with its own SSID and symbol ─────

    def profile_name(self) -> str:
        """The active profile's name for the top bar ("" before the first start has a callsign)."""
        conf = self.engine.config
        if not conf.configured:
            return ""
        items = profiles.load(conf)
        active = items[conf.profile] if 0 <= conf.profile < len(items) else items[0]
        return profiles.label(active, profiles.split_call(conf.callsign)[0])

    def _pick_profile(self, _e=None) -> None:
        conf = self.engine.config
        if not conf.configured or self.engine.exclusive_mode:
            return
        base = profiles.split_call(conf.callsign)[0]
        items = profiles.load(conf)

        def tile(i: int, p: dict) -> ft.Control:
            pic, name, _known = symbol_info(p["symbol"][:1], p["symbol"][1:], self.t.language)
            active = i == conf.profile
            call = profiles.full_call(base, p["ssid"])
            what = name or p["symbol"]
            title = profiles.label(p, base)
            return ft.ListTile(
                leading=ft.Text(pic, size=26), title=ft.Text(title, weight=ft.FontWeight.BOLD if active else None),
                subtitle=ft.Text(what if title == call else f"{call} · {what}"),
                trailing=ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY) if active else None,
                selected=active, on_click=lambda _e, i=i: self.page.run_task(self._use_profile, i),
            )

        async def edit(_e) -> None:  # Settings, at its Station block with the active profile open
            self.pop_dialog()
            self.select("settings")
            if self.current_key == "settings":  # not held back by unsaved changes elsewhere
                await self.view("settings").open_station()

        rows: list[ft.Control] = [tile(i, p) for i, p in enumerate(items)]
        room = max(200, int((self.page.height or 700) - 240))  # the dialog's title, buttons and margins
        if len(items) < 2:
            rows.append(ft.Text(self.t("profile_add_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT))
        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("profile_title")),
            content=ft.Column(rows, tight=True, width=360, spacing=4,
                              # more than fit on the screen: the list scrolls (fewer: as tall as they need)
                              height=room if len(items) * 64 + 40 > room else None,
                              scroll=ft.ScrollMode.AUTO if len(items) * 64 + 40 > room else None),
            actions=[ft.TextButton(self.t("profile_edit"), on_click=edit),
                     ft.TextButton(self.t("cancel"), on_click=lambda _e: self.pop_dialog())],
        ))

    async def _use_profile(self, index: int) -> None:
        """From now on everything goes out under this profile: saved, and the radio side set up again."""
        self.pop_dialog()
        conf = self.engine.config
        if index == conf.profile:
            return
        new = profiles.switch(conf, index)
        settings = self.view("settings") if self.has_view("settings") else None
        if settings:
            settings.discard()  # the form shows the new profile next time
        await self.apply_config(new)
        if settings and self.current_key == "settings":
            self.select("settings", force=True)
        active = profiles.load(new)[new.profile]
        name = profiles.label(active, profiles.split_call(new.callsign)[0])
        self.toast(self.t("profile_now", call=new.callsign if name == new.callsign else f"{name} ({new.callsign})"))

    # ─── on a phone: driving with the tracker off - offer to switch it on ─────

    _drive_pending = False
    _notify_asked = False
    _drive: drivedetect.DriveDetector | None = None
    _drive_asked: float | None = None  # the last offer: at most once an hour

    def _drive_check(self) -> None:
        engine, conf = self.engine, self.engine.config
        if not (self.mobile and conf.offer_tracker and conf.gps_source == "phone") or conf.tracker_on \
                or engine.exclusive_mode or not conf.configured or conf.offer_tracker_skip_day == date.today().isoformat():
            self._drive = None
            return
        if self._foreground and conf.run_background and not self._notify_asked:
            self._notify_asked = True  # Android 13+: notifications need a yes, asked while on screen
            android_notify.ask_permission()
        fix = engine.gps_fix()
        if not fix:
            return
        if self._drive is None:
            self._drive = drivedetect.DriveDetector(self._drive_asked)
        if not self._drive.update(time.time(), fix.latitude, fix.longitude, fix.speed_kmh):
            return
        self._drive_asked = self._drive.asked_at
        if self._foreground:
            self._offer_tracker()
        else:  # in the background: a notification; a tap brings the app back and it asks
            self._drive_pending = True
            android_notify.notify(self.t("drive_title"), self.t("drive_text"), self.t("drive_channel"))

    def _offer_tracker(self) -> None:
        if self.engine.config.tracker_on:
            return

        def answer(yes: bool) -> None:
            self.pop_dialog()
            if yes and not self.engine.config.tracker_on:
                self.position_btn._toggle(None)  # noqa: SLF001 - the same as the menu's "start"

        def not_today(_e) -> None:
            self.pop_dialog()
            self.engine.config.offer_tracker_skip_day = date.today().isoformat()
            self.save_config_soon()

        def never(_e) -> None:  # the offer off for good (Settings › Tracker can bring it back)
            self.pop_dialog()
            self.engine.config.offer_tracker = False
            self.save_config_soon()
            self.toast(self.t("offer_never_done"))

        self.sounds.play("meet")
        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("drive_title")),
            content=ft.Column([ft.Text(self.t("drive_ask")),
                               ft.Text(self.t("drive_off_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                              tight=True, spacing=10),
            actions_alignment=ft.MainAxisAlignment.END, actions_overflow_button_spacing=4,
            actions=[ft.TextButton(self.t("offer_never"), on_click=never),
                     ft.TextButton(self.t("drive_today"), on_click=not_today),
                     ft.TextButton(self.t("drive_no"), on_click=lambda _e: answer(False)),
                     ft.FilledButton(self.t("drive_yes"), icon=ft.Icons.PLAY_ARROW, on_click=lambda _e: answer(True))],
        ))

    # ─── the tracker on and standing for long (1.5 hours): offer to switch it off ─────

    _stand: drivedetect.StandDetector | None = None
    _stand_pending = False

    def _stand_check(self) -> None:
        engine, conf = self.engine, self.engine.config
        if not (conf.tracker_on and conf.offer_tracker_off) or engine.exclusive_mode:
            self._stand = None  # the tracker off (or the offer): the next stop is counted from its start
            return
        fix = engine.gps_fix()
        if not fix:
            return
        if self._stand is None:
            self._stand = drivedetect.StandDetector()
        if not self._stand.update(time.time(), fix.latitude, fix.longitude):
            return
        if self._foreground or not self.android:
            if self._window_away and not self.mobile:  # a computer, the window behind others: the system says so too
                desktop_notify.notify(self.t("stand_title"), self.t("stand_text"), "tracker")
            self._offer_tracker_off()
        else:  # in the background: a notification; a tap brings the app back and it asks
            self._stand_pending = True
            android_notify.notify(self.t("stand_title"), self.t("stand_text"), self.t("drive_channel"))

    def _offer_tracker_off(self) -> None:
        if not self.engine.config.tracker_on:
            return
        from .views.thursday import duration  # noqa: PLC0415

        def answer(off: bool) -> None:
            self.pop_dialog()
            if off and self.engine.config.tracker_on:
                self.position_btn._toggle(None)  # noqa: SLF001 - the same as the menu's "stop"

        def never(_e) -> None:  # the offer off for good (Settings › Tracker can bring it back)
            self.pop_dialog()
            self.engine.config.offer_tracker_off = False
            self.save_config_soon()
            self.toast(self.t("offer_never_done"))

        standing = self._stand.standing_for(time.time()) if self._stand else drivedetect.STAND_SECONDS
        self.sounds.play("meet")
        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("stand_title")),
            content=ft.Column([ft.Text(self.t("stand_ask", t=duration(standing))),
                               ft.Text(self.t("stand_off_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                              tight=True, spacing=10),
            actions_alignment=ft.MainAxisAlignment.END, actions_overflow_button_spacing=4,
            actions=[ft.TextButton(self.t("offer_never"), on_click=never),
                     ft.TextButton(self.t("stand_keep"), on_click=lambda _e: answer(False)),
                     ft.FilledButton(self.t("stand_yes"), icon=ft.Icons.STOP, on_click=lambda _e: answer(True))],
        ))

    # ─── road incidents and moving stations ahead (while the tracker runs; both off by default) ─────

    def _road_check(self) -> None:
        engine, conf = self.engine, self.engine.config
        if not (conf.tracker_on and (conf.road_alerts or conf.meet_alerts)) or engine.exclusive_mode:
            return
        fix = engine.gps_fix()
        if not fix:
            return
        if not hasattr(self, "road_alerts"):
            self.road_alerts, self.meet_alerts = roadalert.RoadAlerts(), roadalert.RoadAlerts()
        course = roadalert.heading(fix.course, fix.speed_kmh, engine.my_track.get("track"))
        now, stations = time.time(), list(engine.station.heard.values())
        args = (now, fix.latitude, fix.longitude, course, stations, conf.road_alert_km, fix.speed_kmh)
        if conf.road_alerts and (found := self.road_alerts.check(*args)):
            self._warn_ahead(found, "road")  # one bubble at a time: stations wait for the next look
        elif conf.meet_alerts and (found := self.meet_alerts.check(
                *args, want=roadalert.moving_station(str(engine.me)), max_age=roadalert.STATION_MAX_AGE)):
            self._warn_ahead(found, "meet", course)

    def _warn_ahead(self, found: list, kind: str, course: float | None = None) -> None:
        """A bubble with the nearest one ahead (and how many more), and a sound."""
        entry, along, side = found[0]
        t = self.t
        if kind == "meet":
            how = roadalert.relation(course, entry) if course is not None else None
            where = t(f"meet_{how}" if how else "meet_ahead", d=distance_text(along))
        else:
            where = t("road_ahead", d=distance_text(along))
        if abs(side) >= 0.5:
            where += f" ({t('road_right' if side > 0 else 'road_left')})"
        pic, name, _known = symbol_info(entry.get("symbol_table"), entry.get("symbol"), t.language)
        speed = entry.get("speed")
        extra = units.current.speed(speed) if kind == "meet" and speed else (entry.get("comment") or "").strip()
        what = " · ".join(x for x in (entry["call"], name, extra) if x)
        lines = [ft.Text(where, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK_87),
                 ft.Text(what, max_lines=3, overflow=ft.TextOverflow.ELLIPSIS, color=ft.Colors.BLACK_87)]
        if len(found) > 1:
            lines.append(ft.Text(t("road_more", n=len(found) - 1), size=12, color=ft.Colors.BLACK_87))
        self.sounds.play(kind)
        self.show_dialog(ft.SnackBar(
            ft.Row([ft.Text(pic or "⚠️", size=28), ft.Column(lines, spacing=2, tight=True, expand=True)],
                   spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=ft.Colors.AMBER_200 if kind == "road" else ft.Colors.LIGHT_BLUE_100,
            behavior=ft.SnackBarBehavior.FLOATING, width=520,
            duration=20000 if kind == "road" else 10000, persist=False, show_close_icon=True,
            close_icon_color=ft.Colors.BLACK_87,
            action=ft.SnackBarAction(t("road_show"), text_color=ft.Colors.BROWN_900 if kind == "road" else ft.Colors.BLUE_900,
                                     on_click=lambda _e, c=entry["call"]: self.show_station(c)),
        ))

    def toast(self, text: str, error: bool = False, seconds: float = 4) -> None:
        self.show_dialog(ft.SnackBar(
            ft.Text(text, color=ft.Colors.ON_ERROR_CONTAINER if error else None),
            bgcolor=ft.Colors.ERROR_CONTAINER if error else None,
            behavior=ft.SnackBarBehavior.FLOATING, width=520, duration=int(seconds * 1000),
        ))

    async def guard(self, coro: Awaitable[Any]) -> bool:
        """Run a send; show why it was refused. True when it went out."""
        try:
            await coro
            return True
        except TransmitRefused:
            self.toast(self.t("tx_refused"), error=True)
        except (ConnectionError, ValueError, OSError) as err:
            self.toast(f"{self.t('not_sent')}: {err}", error=True)
        return False

    _open_pending: tuple[str, str] | None = None  # a notification was posted: where a tap on it leads

    _window_away = False  # a computer: the window is not the active one (another app in front, minimized)

    def _away(self) -> bool:
        """Nobody is looking: the phone app in the background, or the computer's window not in front."""
        return not self._foreground or self._window_away

    # ─── APRS OTA: new ops on the air, while we are not looking ─────────

    def _ota_watch(self) -> None:
        """While switched on (OTA_WATCH_HOURS at most), every OTA_WATCH_SECONDS ask the bot who is on the air (over
        the internet only: no radio traffic all night); an op we have not worked yet comes as a notification, gone by itself when the op goes off the
        air (or once we have worked it, or it is no longer in the list)."""
        engine = self.engine
        notified: dict[str, tuple[int, float, float]] = self.__dict__.setdefault("_ota_notified", {})
        now = time.time()
        conf = engine.config
        if conf.ota_watch_until and conf.ota_watch_until <= now:  # its 12 hours are over: off by itself
            conf.ota_watch_until = 0.0
            self.save_config_soon()
            if self.has_view("ota"):
                self.view("ota").show_watch()
        if not conf.ota_watch_until or engine.exclusive_mode:
            for key in list(notified):
                self._ota_unnotify(notified.pop(key)[0])
            return
        asked = self.__dict__.get("_ota_watch_asked", 0.0)
        online = bool(engine.aprsis and engine.aprsis.connected)
        if (online and now - max(asked, engine.ota_ops_heard) >= OTA_WATCH_SECONDS
                and not engine.ota_wait("CQ!", now)):
            self._ota_watch_asked = now

            async def ask() -> None:
                with contextlib.suppress(Exception):  # nothing to say: the next round asks again
                    await engine.send_ota("CQ!", "internet")
            self.page.run_task(ask)
        mine = ota.base_call(str(engine.me))
        current = {}
        for op in engine.ota_ops.values():
            key = ota.base_call(op.station)
            left = op.minutes_left(now)
            if not left or key == mine or engine.ota_state.has_worked(op.station, now, op):
                continue
            current[key] = op
        for key in list(notified):  # off the air, worked, or no longer in a newer list: the notification goes
            nid, end, _when = notified[key]
            if key not in current or end <= now:
                self._ota_unnotify(nid)
                del notified[key]
        for key, op in current.items():
            end = op.end or now
            if key in notified and abs(notified[key][1] - end) < 30 * 60:
                notified[key] = (notified[key][0], end, notified[key][2])  # the same op (STAY moves its end)
                continue
            nid = android_notify.OTA_ID + zlib.crc32(key.encode()) % android_notify.OTA_IDS
            here = engine.my_position()
            where = (op.lat, op.lon) if op.lat is not None and op.lon is not None else ota.grid_to_latlon(op.grid)
            bits = [op.grid or ""]
            if here and where:
                bits.append(units.current.distance_short(distance_km(*here, *where)))
            bits.append(self.t("ota_left", m=op.minutes_left(now)))
            if op.description:
                bits.append(op.description)
            title = self.t("ota_watch_title", call=op.station)
            text = " · ".join(b for b in bits if b)
            notified[key] = (nid, end, now)
            if not self._away():
                self.toast(f"{title}: {text}", seconds=8)
                continue
            ms = max(60_000, int((end - now) * 1000))
            if self.android:
                android_notify.notify(title, text, "APRS OTA", channel=android_notify.OTA_CHANNEL, nid=nid,
                                      timeout_ms=ms)
            elif not self.mobile and not getattr(self.page, "web", False):
                desktop_notify.notify(title, text, f"ota-{key}", expire_ms=ms)

    def _ota_unnotify(self, nid: int) -> None:
        if self.android:
            android_notify.cancel(nid)

    def _system_notify(self, title: str, text: str, nid: int, unread: int = 0) -> bool:
        """The system's own notification (Android, Linux, Windows, macOS); False where there is none.
        `unread`: all unread messages, said under the message (Android: in the notification's header)."""
        sub = self.t("unread_total", n=unread) if unread > 1 else None
        if self.android:
            return android_notify.notify(title, text, self.t("messages"), channel=android_notify.MESSAGES_CHANNEL,
                                         nid=nid, silent=True, sub=sub, number=unread)  # the app beeps itself
        if self.mobile or getattr(self.page, "web", False):
            return False  # iOS: no notifications of ours (yet), even running in the background; a browser: none
        return desktop_notify.notify(title, f"{text}\n{sub}" if sub else text,
                                     {android_notify.CHAT_ID: "chat", android_notify.OTA_MSG_ID: "ota"}.get(nid, "message"))

    def _notify_ota(self, entry: dict[str, Any]) -> None:
        """The APRS OTA bot answered (a chaser on our op, a QSL, an award…): like a message – a notification
        while nobody looks (a tap opens APRS OTA), a bar in the window when another screen is open."""
        if not self.has_view("ota"):
            return
        if self._away():
            self._ota_notice(entry.get("text", ""))
            return
        if self.current_key == "ota":
            return
        self.sounds.play("message")
        self.toast(f"APRS OTA: {entry.get('text', '')}", seconds=8)

    def _ota_notice(self, text: str = "") -> None:
        """The bot's unread answers in the notifications (Android: it stays until APRS OTA is opened)."""
        unread = self.engine.ota_unread()
        if not unread:
            if self.android:
                android_notify.cancel(android_notify.OTA_MSG_ID)
            return
        if not text:
            text = next((x.get("text", "") for x in reversed(self.engine.ota) if x.get("kind") == "in"), "")
        if self._system_notify("APRS OTA", text, android_notify.OTA_MSG_ID, unread) and self.android:
            self._open_pending = ("ota", "")

    def ota_read(self) -> None:
        """APRS OTA opened: its notification goes."""
        if self.android:
            android_notify.cancel(android_notify.OTA_MSG_ID)

    def _notify_chat(self, entry: dict[str, Any]) -> None:
        """A chat line while nobody looks: a notification (on screen the chat shows it)."""
        if not self._away() or not self.has_view("chat"):
            return
        if self._system_notify(f"{self.t('chat')} · {entry['from']}", entry["text"], android_notify.CHAT_ID) \
                and self.android:
            self._open_pending = ("chat", "")  # a tap on it brings the app back: to the chat

    def _notify_mesnet(self, data: dict[str, Any]) -> None:
        """A MesNet message to us, or naming us (@CALL), or in a group we are in: a sound, a notice and – while
        nobody looks – a notification. Plain CQ chatter only counts as unread."""
        m, chat = data["message"], data.get("chat", "")
        direct = chat not in ("CQ", *self.engine.mesnet.groups)
        if not (direct or data.get("mention") or chat in self.engine.mesnet.groups):
            return
        text = m.get("text") or m.get("file") or ""
        title = f"MesNet · {m['from']}" + ("" if direct else f" → {chat}")
        looking = self.current_key == "mesnet" and self.view("mesnet").panel.chat == chat
        if looking and not self._away():
            return
        self.sounds.play("message")
        if self._away():
            if self._system_notify(title, text, android_notify.CHAT_ID) and self.android:
                self._open_pending = ("mesnet", chat)
        else:
            self.toast(f"{title}: {text}"[:120])

    def _unread_notice(self) -> None:
        """Android: unread messages as a quiet notification that stays until they are read (the red count on ☰
        alone was easy to miss); gone when nothing is unread."""
        if not self.android or not self.has_view("messages"):
            return
        total = self.view("messages").unread_total
        if not total:
            android_notify.cancel(android_notify.MESSAGE_ID)
            return
        sender, text, conversation = getattr(self, "_last_unread", ("", "", ""))
        if not sender:
            unread = self.view("messages").unread
            sender = conversation = next(iter(unread), "") if unread else ""
            text = ""
        title = self.t("message_from", call=sender) if sender else self.t("unread_total", n=total)
        if self._system_notify(title, text or self.t("unread_total", n=total), android_notify.MESSAGE_ID, total):
            self._open_pending = ("messages", conversation) if conversation else None

    def unread_changed(self) -> None:
        """Messages read (or some new): the notification follows – gone once nothing is unread."""
        if self.android and self.has_view("messages") and not self.view("messages").unread_total:
            android_notify.cancel(android_notify.MESSAGE_ID)
            self._last_unread = ("", "", "")

    def _open_notified(self) -> None:
        """Back on screen after a message or chat notification: that conversation, the notification gone."""
        pending, self._open_pending = self._open_pending, None
        if not pending:
            return
        android_notify.cancel(android_notify.MESSAGE_ID)
        android_notify.cancel(android_notify.CHAT_ID)
        android_notify.cancel(android_notify.OTA_MSG_ID)
        key, call = pending
        if key == "mesnet":
            if self.has_view("mesnet"):
                self.select("mesnet")
                self.view("mesnet").open_chat(call)
            return
        if not self.has_view(key):
            return
        if key == "messages":
            self.view("messages").open_conversation(call)
        self.select(key)

    def _end_emergency(self, _e=None) -> None:
        """EMERGENCY is on: a tap on the red chip ends it (the status goes back to En route)."""
        async def end(_e) -> None:
            self.pop_dialog()
            conf = Config.from_dict({**self.engine.config.to_dict(), "mic_e_status": "en_route"}).validate()
            await self.apply_config(conf)

        self.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("mice_sos_end_title")), content=ft.Text(self.t("mice_sos_end_text")),
            actions=[ft.TextButton(self.t("cancel"), on_click=lambda _e: self.pop_dialog()),
                     ft.FilledButton(self.t("mice_sos_end"), on_click=end)]))

    # ─── Winlink (APRSLink, WLNK-1) ──────────────────────────────────────

    winlink_session = winlink.Session()

    def winlink_login(self, via: str) -> None:
        """Ask WLNK-1 for a login; its challenge is answered by itself (_winlink_answer). No password yet:
        asked for first (and remembered)."""
        if not self.engine.config.winlink_password:
            self._ask_winlink_password(lambda: self.winlink_login(via))
            return
        self._winlink_via = via
        self.winlink_session.ask(time.time())

        async def send() -> None:
            await self.guard(self.engine.send_aprs_message(winlink.GATEWAY, winlink.LOGIN_TEXT, via))
        self.page.run_task(send)

    def _ask_winlink_password(self, then) -> None:
        field = ft.TextField(label=self.t("wl_password"), password=True, can_reveal_password=True, autofocus=True)

        async def save(_e) -> None:
            if not (field.value or "").strip():
                return
            self.pop_dialog()
            self.engine.config.winlink_password = field.value.strip()
            self.save_config_soon()
            then()

        self.show_dialog(ft.AlertDialog(
            title=ft.Text("Winlink"),
            content=ft.Column([ft.Text(self.t("wl_password_hint")), field], tight=True, spacing=12, width=420),
            actions=[ft.TextButton(self.t("cancel"), on_click=lambda _e: self.pop_dialog()),
                     ft.FilledButton(self.t("save"), on_click=save)]))

    def _winlink_answer(self, message: dict[str, Any]) -> None:
        """WLNK-1's challenge after our login request: answered at once with the password's characters."""
        if not winlink.is_gateway(message.get("from", "")):
            return
        now = time.time()
        challenge = self.winlink_session.challenge_in(message.get("text", ""), now)
        if not challenge:
            return
        try:
            reply = winlink.answer(challenge, self.engine.config.winlink_password)
        except ValueError:
            self.winlink_session.logout()
            self.toast(self.t("wl_password_short"), error=True)
            return
        self.winlink_session.answered(now)
        via = getattr(self, "_winlink_via", "both")

        async def send() -> None:
            await self.guard(self.engine.send_aprs_message(winlink.GATEWAY, reply, via))
        self.page.run_task(send)
        self.toast(self.t("wl_answered"))

    def _notify_message(self, message: dict[str, Any]) -> None:
        if not self.has_view("messages"):
            return
        # a message to a group (CQ, ALL…) belongs to the group's conversation, not to its sender's: the tap opens
        # the group, the title says both ("N0CALL → CQ")
        group = message.get("group") or ""
        conversation = (group or message["from"]).upper()
        sender = f"{message['from']} → {group}" if group else message["from"]
        if self._away():  # the system's notification; on a phone a tap on it opens the conversation
            if self._system_notify(self.t("message_from", call=sender), message["text"],
                                   android_notify.MESSAGE_ID, self.view("messages").unread_total) and self.android:
                self._open_pending = ("messages", conversation)
                return  # a computer: the bar below waits in the window too
        if self.current_key == "messages" and self.view("messages").selected == conversation:
            return
        self._last_unread = (sender, message.get("text", ""), conversation)
        self._unread_notice()  # on a phone also in the notifications, where it stays until read

        def open_it(_e) -> None:
            self.pop_dialog()
            self.view("messages").open_conversation(conversation)
            self.select("messages")

        # persist=False: with an action button Flutter would keep the bar until it is closed by hand
        bar = ft.SnackBar(
            ft.Text(f"{self.t('message_from', call=sender)}: {message['text']}"),
            action=ft.SnackBarAction(label=self.t("messages"), on_click=open_it),
            duration=5000, persist=False,
            behavior=ft.SnackBarBehavior.FLOATING, width=520,
        )
        self._message_notice = (conversation, bar)
        self.show_dialog(bar)

    _message_notice: tuple[str, ft.SnackBar] | None = None

    def message_read(self, call: str) -> None:
        """The conversation is on screen: the bar about its new message has nothing more to say."""
        notice = self._message_notice
        if notice and notice[0] == call.upper():
            self._message_notice = None
            if notice[1].open:
                notice[1].open = False
                try:
                    notice[1].update()
                except Exception:  # noqa: BLE001 - already gone
                    pass

    async def _beacon_now(self, _e) -> None:
        if not self.engine.my_position():
            self.toast(f"{self.t('not_sent')}: {self.t('position_hint')}", error=True)
            return
        if await self.guard(self.engine.send_position()):
            self.toast(self.t("position_sent"))

    def _trail_color_row(self, call: str) -> ft.Control:
        """Trail colour (issue #3): the station's own (by its callsign), or one of a palette chosen by hand.
        A colour no longer keeps the trail on the map: that is the Track box."""
        box = ft.Row(spacing=6, wrap=True, run_spacing=6)

        def fill() -> None:
            mine = self.trail_colors().get(call.upper())
            box.controls = [_trail_dot(trails.auto_color(call), mine is None, lambda _e: pick(None),
                                       self.t("trail_auto"), auto=True)] + [
                _trail_dot(c, c == mine, lambda _e, c=c: pick(c), c) for c in TRAIL_PALETTE]

        def pick(color: str | None) -> None:
            self.set_trail_color(call, color)
            fill()
            self.page.update()

        fill()
        return ft.Column([ft.Text(self.t("trail_color"), size=12, color=ft.Colors.ON_SURFACE_VARIANT), box],
                         spacing=4, tight=True)

    def _trail_track_box(self, call: str) -> ft.Control:
        """Track: the station's trail on the map even with the trails off (to follow a few stations among
        many); what choosing a trail colour used to do."""
        return ft.Checkbox(label=self.t("trail_track"), value=call.upper() in self.trail_calls(),
                           on_change=lambda e: self.set_trail_tracked(call, bool(e.control.value)))

    async def save_track(self, name: str, track, fmt: str) -> None:
        """A trail as a GPX or KML file: a computer asks where, a phone offers it to save (Downloads, a drive…)."""
        from aprs_kiss_core import trackexport  # noqa: PLC0415

        data = trackexport.export(fmt, name, track)
        file_name = trackexport.file_name(name, fmt)
        try:
            path = await ft.FilePicker().save_file(dialog_title=self.t(f"trail_save_{fmt}"), file_name=file_name,
                                                   allowed_extensions=[fmt],
                                                   **({"src_bytes": data} if self.mobile else {}))
            if path and not self.mobile:
                await asyncio.to_thread(Path(path).write_bytes, data)
        except Exception as err:  # noqa: BLE001
            self.toast(str(err), error=True)
            return
        if path or self.mobile:
            self.toast(self.t("trail_saved", n=len(track or ())))

    def show_station(self, call: str) -> None:
        """A station's details: at first only what matters (its comment, how far and how long ago, the weather,
        how fast it goes) and the three things done most (map, navigate, message); the rest is behind More, and
        the finer points (the symbol's name, the device, the path, the raw packet, the trail colour) behind ⓘ."""
        entry = self.engine.station.heard.get(call)
        if not entry:
            return
        pic, symbol_name, _known = symbol_info(entry.get("symbol_table"), entry.get("symbol"), self.t.language)
        now = time.time()
        dim = ft.Colors.ON_SURFACE_VARIANT
        placed = entry.get("latitude") is not None and entry.get("longitude") is not None
        rows: list[ft.Control] = []

        text = entry.get("comment") or entry.get("status") or ""
        if text:
            rows.append(ft.Text(str(text), size=15, selectable=True))
        line = []
        here = self.engine.my_position()
        if here and placed:
            d = distance_km(*here, entry["latitude"], entry["longitude"])
            line.append(f"{distance_short(d)} {bearing(*here, entry['latitude'], entry['longitude'])}")
        line.append(self.t.age(now - entry["last_heard"]))
        line.append(self.t("via_heard_rf") if entry.get("last_rf") else self.t("via_heard_is"))
        rows.append(ft.Text(" · ".join(line), color=dim))
        status = {bits: key for key, bits in MIC_E_STATUS.items()}.get(entry.get("mic_e") or "")
        if status:  # Mic-E: the status it sends (EMERGENCY in red)
            sos = status == "emergency"
            rows.append(ft.Text(f"{'🆘 ' if sos else ''}Mic-E: {self.t('mice_' + status)}",
                                color=ft.Colors.ERROR if sos else None, weight=ft.FontWeight.BOLD if sos else None))
        weather = entry.get("weather")
        if isinstance(weather, dict) and weather:
            u = units.current
            wx = []
            if isinstance(weather.get("temperature"), (int, float)):
                wx.append(u.temperature_text(weather["temperature"]))
            if weather.get("humidity") is not None:
                wx.append(f"{weather['humidity']} %")
            if isinstance(weather.get("pressure"), (int, float)):
                wx.append(u.pressure_text(weather["pressure"]))
            if isinstance(weather.get("wind_speed"), (int, float)):
                wx.append(u.wind(weather["wind_speed"]))
            if wx:
                rows.append(ft.Text("🌦️ " + " · ".join(wx)))
        speed, course = entry.get("speed"), entry.get("course")
        if isinstance(speed, (int, float)) and speed > 0:  # aprslib: km/h
            rows.append(ft.Text(units.current.speed(speed)
                                + (f" · {course:.0f}°" if isinstance(course, (int, float)) else "")))
        if placed:
            rows.append(self._trail_track_box(call))

        # ─── the actions: three at hand, the rest under More ───
        async def on_map(_e) -> None:
            self.pop_dialog()
            self.select("map")
            await self.view("map").show_here(entry["latitude"], entry["longitude"])

        def in_app(_e) -> None:
            self.pop_dialog()
            self.nav.station(call)

        def message(_e) -> None:
            self.pop_dialog()
            self.view("messages").compose_to(call)
            self.select("messages")

        def launch(url: str) -> None:
            self.page.run_task(ft.UrlLauncher().launch_url, url)

        buttons: list[ft.Control] = []
        more: list[ft.PopupMenuItem] = []
        if placed:
            lat, lon = entry["latitude"], entry["longitude"]
            buttons += [ft.OutlinedButton(self.t("show_on_map"), icon=ft.Icons.MAP, on_click=on_map),
                        ft.OutlinedButton(self.t("nav_app"), icon=ft.Icons.EXPLORE, on_click=in_app)]
            more += [ft.PopupMenuItem(self.t("nav_here") if self.can_share else self.t("nav_web"),
                                      icon=ft.Icons.NAVIGATION,
                                      on_click=lambda _e: self.page.run_task(self.navigate_to, lat, lon, call)),
                     ft.PopupMenuItem(self.t("share_place"), icon=ft.Icons.SHARE,
                                      on_click=lambda _e: self.page.run_task(self.share_place, lat, lon, call))]
            known = [h for h in self.view("map").packet_route(call) if h["lat"] is not None] \
                if self.has_view("map") else []
            if len(known) >= 2:  # the way its last packet came: station → digipeaters → iGate → us

                async def show_path(_e) -> None:
                    self.pop_dialog()
                    self.select("map")
                    await self.view("map").show_path(call)
                more.append(ft.PopupMenuItem(self.t("st_path"), icon=ft.Icons.ALT_ROUTE, on_click=show_path))
            if len(entry.get("track") or ()) >= 2:  # where it went: a way to follow
                more.append(ft.PopupMenuItem(self.t("nav_trail"), icon=ft.Icons.ROUTE,
                                             on_click=lambda _e: (self.pop_dialog(), self.nav.trail(call))))
                more += [ft.PopupMenuItem(self.t(f"trail_save_{fmt}"), icon=ft.Icons.FILE_DOWNLOAD_OUTLINED,
                                          on_click=lambda _e, f=fmt: self.page.run_task(
                                              self.save_track, call, entry.get("track"), f))
                         for fmt in ("gpx", "kml")]
        if self.has_view("monitor"):  # its packets in the Monitor: an object's or area's by its name
            def packets(_e) -> None:
                self.pop_dialog()
                self.select("monitor")
                self.view("monitor").show_search(monitorsearch.for_station(call, entry.get("object_of")),
                                                 monitorsearch.saved_packet(entry))
            more.insert(0, ft.PopupMenuItem(self.t("show_packets"), icon=ft.Icons.LIST_ALT, on_click=packets))
        own = self.engine.objects.get(call) if entry.get("object_of") == str(self.engine.me) else None
        if own:  # one of our objects: change it or take it off the maps (no message to a place)
            from .views import objects as objects_ui  # noqa: PLC0415

            def edit(_e) -> None:
                self.pop_dialog()
                objects_ui.open_editor(self, own["lat"], own["lon"], own)

            buttons.append(ft.OutlinedButton(self.t("obj_edit"), icon=ft.Icons.EDIT_LOCATION_ALT, on_click=edit))
            more.append(ft.PopupMenuItem(self.t("obj_delete"), icon=ft.Icons.DELETE_OUTLINE,
                                         on_click=lambda _e: (self.pop_dialog(),
                                                              objects_ui.confirm_delete(self, call))))
        else:
            buttons.append(ft.OutlinedButton(self.t("send_message"), icon=ft.Icons.MAIL, on_click=message))
        if not entry.get("object_of") and call.upper() != str(self.engine.me):  # a station, not a place: ask it
            async def ask(query: str) -> None:
                if await self.guard(self.engine.send_aprs_message(call, query)):
                    self.toast(self.t("q_asked", call=call), seconds=6)

            from .query_ui import MENU, open_queries  # noqa: PLC0415
            more.append(ft.PopupMenuItem())  # a divider
            more += [ft.PopupMenuItem(self.t(key), icon=icon, on_click=lambda _e, q=q: self.page.run_task(ask, q))
                     for key, icon, q in MENU]
            # the rest of the spec's directed queries (route, objects, messages waiting, heard?) in a dialog
            more.append(ft.PopupMenuItem(self.t("q_all"), icon=ft.Icons.QUESTION_ANSWER_OUTLINED,
                                         on_click=lambda _e: open_queries(self, call)))
        books = callbook_links(call)
        if books:  # the operator in the public callbooks (without its SSID or /P), the station on aprs.fi
            more.append(ft.PopupMenuItem())  # a divider
            more += [ft.PopupMenuItem(name, icon=ft.Icons.PERSON_SEARCH, on_click=lambda _e, url=url: launch(url))
                     for name, url in books]
        if more:
            buttons.append(ft.PopupMenuButton(
                # drawn as the other buttons: an outlined pill with an icon
                content=ft.Container(
                    ft.Row([ft.Icon(ft.Icons.MORE_HORIZ, color=ft.Colors.PRIMARY, size=18),
                            ft.Text(self.t("more"), color=ft.Colors.PRIMARY, weight=ft.FontWeight.W_500)],
                           spacing=8, tight=True, alignment=ft.MainAxisAlignment.CENTER),
                    padding=ft.Padding.symmetric(horizontal=16), height=32, border_radius=theme.RADIUS,  # as the outlined buttons beside it (compact density)
                    # centred in the phone's full-width column; on a computer as wide as its text
                    alignment=ft.Alignment.CENTER if self.compact else None,
                    border=ft.Border.all(1, ft.Colors.OUTLINE)),
                tooltip=self.t("more"), items=wrapped_menu(more)))
        rows.append(ft.Container(self.button_block(buttons), padding=ft.Padding.only(top=6)))

        # ─── the finer points, behind ⓘ ───
        small = []
        heard = f"{self.t('last_heard')}: {clock(entry['last_heard'])}"
        if entry.get("gated_by"):
            heard += f" · iGate {entry['gated_by']}"
        small.append(heard)
        if entry.get("object_of"):
            small.append(self.t("object_of", call=entry["object_of"]))
        if isinstance(entry.get("area"), dict):  # an area object: its shape, colour and size
            from aprs_kiss_core import area as area_mod  # noqa: PLC0415

            from .views.objects import area_text  # noqa: PLC0415
            shape = area_mod.Area.from_dict(entry["area"])
            if shape and entry.get("latitude") is not None:
                small.append(f"{self.t('area')}: {area_text(self.t, shape, entry['latitude'])}")
        if symbol_name:
            small.append(f"{self.t('symbol')}: {symbol_name} ({entry.get('symbol_table') or '/'}{entry.get('symbol') or ''})")
        if entry.get("device"):  # by its destination or Mic-E code, from the APRS device database
            small.append(f"{self.t('st_device')}: {entry['device']}")
        if isinstance(entry.get("altitude"), (int, float)):
            small.append(f"{self.t('st_altitude')}: {units.current.length(entry['altitude'])}")
        if entry.get("path"):
            small.append(", ".join(entry["path"]))
        extra: list[ft.Control] = [ft.Text(t, size=12, color=dim, selectable=True) for t in small]
        if entry.get("last_raw"):
            extra.append(ft.Text(entry["last_raw"], size=11, font_family="monospace", selectable=True, color=dim))
        if placed:
            extra.append(self._trail_color_row(call))
        details = ft.Column(extra, spacing=4, tight=True, visible=False)
        rows.append(details)

        def toggle(_e) -> None:
            details.visible = not details.visible
            info.selected = details.visible
            # a phone scrolls the details open (taller than its screen); scrolled always, the dialog would
            # take the whole screen's height even when short
            body.scroll = ft.ScrollMode.AUTO if graphs.visible or (self.compact and details.visible) else None
            self.page.update()

        # ─── its last day in graphs (weather, telemetry), behind the graph button ───
        wx_series = history.weather_series(entry, now)
        channels = history.telemetry_series(entry, now)
        graphs = ft.Column(spacing=14, tight=True, visible=False)
        rows.insert(len(rows) - 1, graphs)  # above the finer points

        def toggle_graphs(_e) -> None:
            if not graphs.controls:  # drawn the first time they are opened
                width = 290 if self.compact else 410
                drawn = charts.weather_graphs(wx_series, self.t, width)
                if channels:
                    drawn.append(ft.Text(self.t("telemetry"), weight=ft.FontWeight.BOLD, color=dim))
                    drawn += charts.telemetry_graphs(channels, width)
                graphs.controls = [ft.Text(self.t("charts"), size=12, color=dim)] + drawn
            graphs.visible = not graphs.visible
            graph_btn.selected = graphs.visible
            # the graphs are taller than any screen: scrolled on a computer too
            body.scroll = ft.ScrollMode.AUTO if graphs.visible or (self.compact and details.visible) else None
            self.page.update()

        body = ft.Column(rows, tight=True, spacing=6, width=420)
        info = ft.IconButton(ft.Icons.INFO_OUTLINE, selected_icon=ft.Icons.INFO, tooltip=self.t("st_details"),
                             on_click=toggle)
        graph_btn = ft.IconButton(ft.Icons.SHOW_CHART, selected_icon=ft.Icons.INSERT_CHART, tooltip=self.t("charts"),
                                  on_click=toggle_graphs, visible=bool(wx_series or channels))
        self.show_dialog(ft.AlertDialog(
            # the symbol as the map draws it (the aprs.fi picture, or the emoji in the map's old look)
            title=ft.Row([legend.symbol_icon(self, entry.get("symbol_table"), entry.get("symbol"), pic, size=32),
                          ft.Text(call, expand=True), graph_btn, info],
                         spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            content=body,
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.pop_dialog())],
        ))

TRAIL_PALETTE = ("#1E88E5", "#43A047", "#FB8C00", "#8E24AA", "#00ACC1", "#D81B60", "#FDD835", "#6D4C41")


def _trail_dot(color: str, chosen: bool, on_click, tooltip: str, auto: bool = False) -> ft.Container:
    """A colour to pick; the station's own colour (auto) marked with an A when not chosen."""
    mark = (ft.Icon(ft.Icons.CHECK, size=14, color=ft.Colors.WHITE) if chosen
            else ft.Text("A", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE) if auto else None)
    return ft.Container(
        mark, width=24, height=24, border_radius=12, bgcolor=color, alignment=ft.Alignment.CENTER, tooltip=tooltip,
        border=ft.Border.all(2.5 if chosen else 1, ft.Colors.ON_SURFACE if chosen else ft.Colors.OUTLINE_VARIANT),
        on_click=on_click)


_CALLSIGN = re.compile(r"^(?:[A-Z]{1,2}[0-9]|[0-9][A-Z])[A-Z0-9]?[0-9]?[A-Z]{1,4}$")  # OK1SIM, 9A2XY, S57AB, DL1ABC


def qrz_url(call: str) -> str | None:
    """QRZ.com's page for a station: the base callsign (no -SSID, no /P), or None for an object, an item or a
    name that is not a callsign (REPEAT, 438.725BR)."""
    parts = [p for p in call.upper().split("-")[0].split("/") if p]
    base = max(parts, key=len, default="")  # OK1SIM/P, F/OK1SIM: the longest part is the callsign
    return f"https://www.qrz.com/db/{base}" if _CALLSIGN.match(base) else None


def callbook_links(call: str) -> list[tuple[str, str]]:
    """Public pages about a station, free to open: the callbooks (QRZ.com, HamQTH, QRZCQ: the operator, by the
    base callsign) and aprs.fi (this very station, with its SSID: its track and packets). Empty for an
    object, an item or a service name."""
    qrz = qrz_url(call)
    if not qrz:
        return []
    base = qrz.rsplit("/", 1)[1]
    station = call.upper().strip()
    return [("QRZ.com", qrz),
            ("HamQTH", f"https://www.hamqth.com/{base}"),
            ("QRZCQ", f"https://www.qrzcq.com/call/{base}"),
            ("aprs.fi", f"https://aprs.fi/#!call=a%2F{quote(station, safe='')}")]


LOG_FILE = "app.log"


def _log_to_file() -> None:
    """Also into a small file in the data folder (two of 512 kB at most): what went on before a freeze or a
    crash on a phone can be copied from About and sent."""
    root = logging.getLogger()
    if any(getattr(h, "_aprs_kiss", False) for h in root.handlers):
        return
    try:
        handler = logging.handlers.RotatingFileHandler(data_dir() / LOG_FILE, maxBytes=512_000, backupCount=1,
                                                       encoding="utf-8")
    except OSError:
        return
    handler._aprs_kiss = True
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)

    def on_error(loop, context) -> None:  # an error in a task nobody waits for: into the log too
        _LOGGER.error("Unhandled: %s", context.get("message"), exc_info=context.get("exception"))
        loop.default_exception_handler(context)

    with contextlib.suppress(RuntimeError):
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(on_error)
        threading.Thread(target=_watch_loop, args=(loop,), daemon=True, name="loop-watch").start()


_WATCH_PAUSED: list[Callable[[], bool]] = []
_WATCH_WAKE = threading.Event()


def _watch_loop(loop: asyncio.AbstractEventLoop, every: float = 5, stuck: float = 10,
                paused: Callable[[], bool] | None = None, wake: threading.Event | None = None,
                idle_every: float = 60) -> None:
    """Is the app's event loop alive? Every few seconds it is asked to tick; when it has not for a while
    (something blocks it: then no tap, no back, no menu works), what every thread is doing goes to the log."""
    paused_fn = paused if paused is not None else (lambda: bool(_WATCH_PAUSED and _WATCH_PAUSED[0]()))
    wake_ev = wake if wake is not None else _WATCH_WAKE
    last = [time.monotonic()]
    reported = False

    def beat() -> None:
        last[0] = time.monotonic()

    while not loop.is_closed():
        if paused_fn():
            wake_ev.clear()
            if paused_fn():
                wake_ev.wait(timeout=idle_every)
                last[0] = time.monotonic()
                reported = False
                continue
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(beat)
        time.sleep(every)
        late = time.monotonic() - last[0]
        if late > stuck and not reported:
            reported = True
            frames = sys._current_frames()  # noqa: SLF001 - the only way to see a blocked thread
            stacks = "\n".join(f"--- {t.name}\n" + "".join(traceback.format_stack(frames[t.ident]))
                               for t in threading.enumerate() if t.ident in frames)
            _LOGGER.error("The app is stuck for %.0f s; threads:\n%s", late, stacks)
        elif late <= stuck and reported:
            reported = False
            _LOGGER.warning("The app runs again")


async def main(page: ft.Page) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    _log_to_file()
    _LOGGER.info("APRS & Packet %s, data in %s", VERSION, data_dir())
    app = App(page)
    await app.start()
