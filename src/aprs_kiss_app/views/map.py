"""Map of heard stations (OpenStreetMap tiles)."""

from __future__ import annotations

import asyncio
import contextlib
import math
import logging
import time

import flet as ft
import flet_map as fm
from aprs_kiss_core import deadreckon, localwx, mapfilter, maptags, multiline, navigate, pktroute, radar, repeater, rfpaths, units
from aprs_kiss_core import bulletins as bln
from aprs_kiss_core import nwsalert
from aprs_kiss_core import area as area_mod
from aprs_kiss_core.config import VERSION
from aprs_kiss_core import locgrid
from .. import iss_ui, theme
from ..lastheard_box import BOTTOM as LH_BOTTOM, HEIGHT as LH_HEIGHT, LastHeardBox
from aprs_kiss_core import routes as routes_mod
from aprs_kiss_core import trails as trails_mod

from .. import nav_ui
from ..legend import COLOR_ME, emergency, heard_via, map_label, show_legend, station_color, visible
from ..offline_map import LAND, MIN_ZOOM, BaseMap, Region, ScaleBar, gestures, radar_layer
from ..symbols import emoji, picture
from ..declutter import label_size, from_px, spread, spreads, to_px
from .map_source import MapSourceButton, _label
from . import objects as objects_ui
from .hearing import open_hearing
from .stationfilter import passes
from .base import (STAY_WIDTH, View, bearing, bearing_deg, check_item, clock, distance_km, distance_text, menu_line, stay_item, toggle,
                   walkie_talkie)

DEFAULT_CENTER = (49.8, 15.5)  # Czechia: no position and no country known
VIEW_SAVE_SECONDS = 3.0  # the map at rest this long: where it looks is remembered


def saved_view(text: str) -> tuple[float, float, float] | None:
    """The remembered view ("lat,lon,zoom"), or None."""
    try:
        lat, lon, zoom = (float(x) for x in (text or "").split(","))
    except ValueError:
        return None
    return (lat, lon, zoom) if -90 <= lat <= 90 and -180 <= lon <= 180 and 1 <= zoom <= 20 else None


def fallback_view() -> tuple[float, float, int]:
    """Nothing known about where we are: over the country the device is set to."""
    from aprs_kiss_core import countryview  # noqa: PLC0415

    from .. import i18n  # noqa: PLC0415

    return countryview.view(i18n.system_country()) or (*DEFAULT_CENTER, 7)


def opening_view(conf, here: tuple[float, float] | None) -> tuple[tuple[float, float], float]:
    """Where the map opens: with the tracker on, at us (it follows us); else where it was left; else at our
    position; else over our country."""
    saved = saved_view(conf.map_view)
    if here and conf.tracker_on:
        return here, 10
    if saved:
        return (saved[0], saved[1]), saved[2]
    if here:
        return here, 10
    lat, lon, zoom = fallback_view()
    return (lat, lon), zoom
REBUILD_SECONDS = 2.0
_LOGGER = logging.getLogger(__name__)
PROBE_TEXT = "OK1ABC-10"  # the tag measured for the text size
PROBE_WIDTH = 71.0  # its width (px) with the normal text size (measured in a browser on a computer)
MAX_MARKERS = 400  # the most recently heard stations in the area on screen
MAX_MARKERS_PHONE = 150
CAMERA_WATCH_SECONDS = 1.0  # while the map is on screen, how often it is asked where it looks
CAMERA_SECONDS = 2.0  # while the map is shown, where it is looking is asked for no more often than this
TRAIL_COLOR = "#E53935"  # our own trail red, like aprs.fi; the stations each their own colour (trails.py)
MEASURE_COLOR = "#6A1B9A"  # the measured line: a colour no station label uses
GRID_LINE = "#80D32F2F"  # the locator grid: faint red lines (ARGB)…
FLASH_PX = 64  # "Show on map": a red ring this wide…
FLASH_COLOR = "#E53935"
PREVIEW_COLOR = "#FFB300"  # an object being made, not sent yet (amber)
FLASH_TIMES, FLASH_ON, FLASH_OFF = 5, 0.45, 0.3  # …blinking five times, some four seconds
NAV_STALE_SECONDS = 15 * 60  # a station navigated to, heard longer ago: its place shown in orange
GRID_LABEL_PX = (64, 18)  # a locator name's room on screen (JN69qr, 11 pt bold)
GRID_TEXT = "#CCC62828"  # …and the squares' names
SHAPE_COLORS = {"red": "#E53935", "yellow": "#FDD835", "blue": "#1E88E5", "green": "#43A047"}  # warning areas
DARK_AREA = {c[2] for c in area_mod.COLORS if c[0] in ("black", "blue") or not c[1]}  # a light edge round them


ALERT_COLORS = {"warn": SHAPE_COLORS["red"], "watch": SHAPE_COLORS["yellow"], "advisory": SHAPE_COLORS["blue"]}
PATH_COLOR = "#00897B"  # the way a packet came: station → digipeaters → iGate → us
NAV_COLOR = "#0D47A1"  # the line to where the navigation goes, a followed station's way
COURSE_COLOR = "#C62828"  # the arrow at a moving station's symbol
WAY_SECONDS = 8  # how long a packet's way stays drawn
COVER_COLORS = (ft.Colors.BLUE_700, ft.Colors.PURPLE_600, ft.Colors.ORANGE_800, ft.Colors.TEAL_700, ft.Colors.PINK_600,
                ft.Colors.INDIGO_500, ft.Colors.BROWN_500, ft.Colors.CYAN_800)
OVERLAP_PX = 22  # markers closer than this (their symbols' discs touch) count as one place for a tap
DR_OPACITY = 0.3  # the symbol where a moving station would be now (dead reckoning): very faded
GHOST_OPACITY = 0.55  # a station not heard for a while: faded, still readable
GHOST_DASHES = [8, 6]  # …and its trail dashed (px drawn, px left out)
DR_MIN_PX = 8  # nearer to the last position on the screen: no estimate drawn (it would hide under the symbol)
DR_STEP_SECONDS = 10  # while an estimate is drawn, the map is redrawn this often: the faded symbol moves on
LEADER_COLOR = "#8E8E8E"  # from a spread-out marker to where the station really is
FOLLOW_ZOOM = 13.0  # while the tracker runs the map follows us at this zoom…
FOLLOW_IDLE_SECONDS = 15.0  # …and comes back to it this long after the map was last moved by hand
FOLLOW_OWN_MOVE_SECONDS = 2.0  # camera changes this soon after the map followed us are ours, not the user's
HEADING_MIN_KMH = 5.0  # slower: the GPS's course wanders, the map keeps the way it was turned
HEADING_STEP_DEG = 8.0  # the map turns when where we go changed this much: no restless map
FOLLOW_SLACK_PX = 12  # closer than this to the middle: no need to move
DISC_ABOVE_PX = 13  # the symbol's disc is this far above the middle of its marker (56 px box, disc 30 px at its top)
RADAR_CHECK_SECONDS = 30.0  # how often the radar looks whether a newer picture is due
RADAR_RETRY_SECONDS = 60.0  # after a failed download, try again this soon
MUTED_OPACITY = 0.45  # muted map: tiles faded over a neutral background, so the colours recede


def station_trail(e: dict, now: float, seconds: float, trails_on: bool, tracked: set[str], chosen: dict[str, str],
                  faded: bool) -> tuple | None:
    """What of a station's trail the map draws: (call, points, colour, faded), or None. With the trails on
    every station's, else only a tracked one's; the colour chosen by hand or else its own; faded with it."""
    if not trails_on and e["call"].upper() not in tracked:
        return None
    points = tuple((p[1], p[2]) for p in e.get("track", ()) if now - p[0] <= seconds)
    if len(points) < 2:
        return None
    return e["call"], points, trails_mod.color_for(e["call"], chosen), faded


def trail_line(points, color: str, faded: bool = False) -> fm.PolylineMarker:
    """A station's trail; a faded station's (not heard for a while) dashed and as faint as its symbol."""
    return fm.PolylineMarker(
        coordinates=[fm.MapLatitudeLongitude(lat, lon) for lat, lon in points],
        color=ft.Colors.with_opacity(GHOST_OPACITY, color) if faded else color, stroke_width=2.5,
        stroke_pattern=fm.DashedStrokePattern(segments=list(GHOST_DASHES)) if faded else fm.SolidStrokePattern())


def map_tools_icon() -> ft.Control:
    """The map's tools, folded: a map with a small gear at its lower right corner, on a disc of the bar's colour."""
    return ft.Stack([
        ft.Container(ft.Icon(ft.Icons.MAP_OUTLINED, size=24), width=30, height=30, alignment=ft.Alignment.CENTER),
        ft.Container(ft.Icon(ft.Icons.SETTINGS, size=13), bgcolor=ft.Colors.SURFACE, border_radius=9, padding=1.5,
                     right=-3, bottom=-3),
    ], width=30, height=30)



async def map_call(call) -> bool:
    """A move of the map in the browser or the window. A page in the background (a browser tab hidden, a phone
    locked) does not answer for 10 s: Flet raises then, which would end the whole page – only logged instead."""
    try:
        await call
        return True
    except (RuntimeError, TimeoutError) as err:
        _LOGGER.info("The map did not move: %s", err)
        return False

class MapView(View):
    key = "map"
    lazy = True
    keep_alive = True
    icon = ft.Icons.MAP_OUTLINED
    selected_icon = ft.Icons.MAP

    def build(self) -> ft.Control:
        self._signature = None
        self._last_build = 0.0
        conf = self.engine.config
        here = self.engine.my_position()
        center, self._zoom = opening_view(conf, here)
        # every marker layer is counter-rotated: symbols and names stay upright when the map is turned
        self.markers = fm.MarkerLayer(markers=[], rotate=True)
        self._cache: dict[tuple, fm.Marker] = {}  # unchanged stations keep their marker: nothing to resend
        self._area = Region.around(*center, self._zoom)  # stations outside it are not put on the map
        self._camera_asked = 0.0
        self._camera_busy = False
        self._camera_again = False
        self._camera_seen: tuple | None = None
        self._touched = 0.0  # when the user last moved or zoomed the map (monotonic)
        self._heading: float | None = None  # the map's rotation while where we go is up (map_heading_up)
        self._follow_paused = False  # the countdown back to us stopped by its pause: the map stays where it is
        self._followed = 0.0  # when the map last moved itself to follow us
        self._watch_wake: asyncio.Event | None = None
        self.app.page.run_task(self._watch_camera)
        self._radar: radar.Frame | None = None  # the radar picture shown
        self._radar_asked = 0.0  # when a picture was last asked for (monotonic)
        self._radar_wanted = 0.0  # ask again no sooner than this (monotonic)
        self.app.page.run_task(self._watch_radar)
        self.trails = fm.PolylineLayer(polylines=[])  # where moving stations went (15 min … 24 h back)
        # dead reckoning: where moving stations would be now – a dotted line, a faded symbol, an arc of uncertainty
        self.dr_lines = fm.PolylineLayer(polylines=[])
        self.dr_ghosts = fm.MarkerLayer(markers=[], rotate=True)
        self._dr_on = False  # an estimate is drawn: the map is redrawn every DR_STEP_SECONDS
        self._trail_cache: dict[tuple, fm.PolylineMarker] = {}
        # measuring a distance: a dashed line between two points, a pin at each end
        self.measure_line = fm.PolylineLayer(polylines=[])
        self.measure_pins = fm.MarkerLayer(markers=[], rotate=True)
        self.points = fm.MarkerLayer(markers=[], rotate=True)
        # the way a station's last packet came (station → digipeaters → iGate → us), shown on request
        self.path_line = fm.PolylineLayer(polylines=[])
        self.path_pins = fm.MarkerLayer(markers=[], rotate=True)
        self.flash = fm.MarkerLayer(markers=[], rotate=True)  # a red ring blinking where "Show on map" points
        self.preview_marks = fm.MarkerLayer(markers=[], rotate=True)  # one of ours being made, not sent yet
        self.tak_net = fm.MarkerLayer(markers=[], rotate=True)  # ATAK / WinTAK users heard on the network
        self._tak_key: tuple | None = None
        self._flash_run = 0  # a position from a message or the chat, shown on request
        self._measure: list[tuple[float, float]] = []
        # imported routes (GPX, KML) and their points, and the line to where the navigation goes: under the stations
        self.routes_layer = fm.PolylineLayer(polylines=[])
        self.route_points = fm.MarkerLayer(markers=[], rotate=True)
        self.nav_line = fm.PolylineLayer(polylines=[])
        self._routes_key: tuple | None = None
        # the locator grid: faint red lines, each square's name in its corner (under everything else)
        self.grid_lines = fm.PolylineLayer(polylines=[])
        self.grid_labels = fm.MarkerLayer(markers=[], rotate=True)
        self._grid_key: tuple | None = None
        # radio paths (map menu): stations heard straight, what each digipeater covers; a packet's way as it comes
        self.rf_layer = fm.PolylineLayer(polylines=[])
        self.packet_ways = fm.PolylineLayer(polylines=[])
        self._rf_key: tuple | None = None
        # weather warnings' areas (multiline objects of the NWS servers, issue #27): a faint fill, the outline
        self.wx_fill = fm.PolygonLayer(polygons=[], polygon_labels=False)
        self.wx_lines = fm.PolylineLayer(polylines=[])
        self._wx_shapes: list[dict] = []  # the entries drawn, for a tap into one
        self._wx_key: tuple | None = None
        self._wx_alerts: list[dict] = []
        # area objects (APRS12c ch. 11: circles, boxes, lines… in the owner's colour), over the warnings' areas
        self.area_fill = fm.PolygonLayer(polygons=[], polygon_labels=False)
        self.area_lines = fm.PolylineLayer(polylines=[])
        self._areas: list[dict] = []  # the entries drawn, for a tap onto one
        self._area_key: tuple | None = None
        self._area_preview: tuple[dict, float, float] | None = None  # one being made (My objects), not sent yet
        self.base = BaseMap(self.markers, center, self._zoom, MUTED_OPACITY if conf.map_muted else 1.0, self.trails,
                            overlays=(self.tak_net, self.packet_ways, self.path_line, self.measure_line, self.measure_pins,
                                      self.path_pins, self.points, self.flash, self.preview_marks),
                            under=(self.grid_lines, self.grid_labels, self.wx_fill, self.wx_lines, self.area_fill,
                                   self.area_lines, self.rf_layer,
                                   self.routes_layer, self.nav_line,
                                   self.route_points, self.dr_lines, self.dr_ghosts))
        self.tiles = self.base.tiles
        self.map = fm.Map(
            expand=True,
            bgcolor=LAND,  # light in the dark mode too, like all the maps (black with the APRSdos look, below)
            initial_center=fm.MapLatitudeLongitude(*center),
            initial_zoom=self._zoom,
            min_zoom=MIN_ZOOM,
            interaction_configuration=gestures(),
            layers=self.base.layers(self.app.offline_map(), self.app.imported_shown(), self.engine.config.map_online,
                                          self.engine.config.map_dos_retro),
            # Right click (long press on touch screens): "set as my position".
            on_secondary_tap=self._menu,
            on_long_press=self._menu,
            # Not on_position_change: that sends an event for every frame of a pan or zoom, which on a
            # phone floods the app. Where the map looks is asked for after a gesture and now and then.
            on_pointer_up=self._gesture_end,
            on_tap=self._tap,
        )
        if self.base.retro:
            self.map.bgcolor = "#000000"
        self._picked: tuple[float, float] | None = None
        self.menu = ft.ContextMenu(
            self.map, primary_trigger=None, secondary_trigger=None, tertiary_trigger=None,
            on_select=self._menu_select, expand=True,
        )
        # The filters are icons that light up when on, like the map buttons: they take little of the map.
        self.trails_btn = self._trails_btn()
        self.only_recent = self._age_btn()
        self.internet = toggle(ft.Icons.PUBLIC_OFF, ft.Icons.PUBLIC, conf.show_internet, self.t("show_internet"),
                               lambda _e: self.app.set_show_internet(not self.engine.config.show_internet))
        self.me_btn = ft.IconButton(ft.Icons.MY_LOCATION, tooltip=self.t("centre_me"), on_click=self._centre_me)
        self.search_btn = toggle(ft.Icons.SEARCH, ft.Icons.SEARCH, False, self.t("map_search"), self._search_open)
        self.tools = [
            self.me_btn, self.search_btn,
            self.internet, self.only_recent, self._filter_btn(), self.trails_btn, self._offline_btn(),
        ]  # the muted map and the legend are in the map menu: the bar fits on a phone
        # The bar folds into one gear button (and stays folded next time) for those who want the whole map.
        self.fold_btn = ft.IconButton(on_click=self._toggle_tools)
        if self.app.compact:
            self._narrow_bar()  # 40 px a button: all eight in one line on a 360 px wide phone
        bar = ft.Row([self.fold_btn, *self.tools], tight=True, spacing=0, wrap=True, run_spacing=0)
        # under the bar, small: how many stations the map shows now
        self.count_text = ft.Text(size=11, color=ft.Colors.ON_SURFACE_VARIANT)
        self._count_points: list[tuple[float, float, str]] = []  # (lat, lon, call) of the stations put on the map
        self._me_point: tuple[float, float, str] | None = None  # our own station on the map (searched too)
        self._view_at = (*center, self._zoom)
        self._map_size: tuple[float, float] | None = None
        # the weather around us: in the top right corner; under the bar while the bar is open (on a phone
        # the open bar runs across the whole width)
        self.wx_text = ft.Text(size=13, weight=ft.FontWeight.BOLD)
        self.wx_box = ft.Container(
            ft.Row([ft.Icon(ft.Icons.THERMOSTAT, size=16, color=ft.Colors.PRIMARY), self.wx_text],
                   tight=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.SURFACE), border_radius=8,
            padding=ft.Padding.symmetric(horizontal=8, vertical=3), visible=False,
            on_click=self._wx_details)  # a tap: which stations, their values, how far and how old
        self._wx_at = 0.0  # when the weather was last worked out (monotonic)
        self._wx: dict | None = None
        self._wx_news: tuple | None = None
        self.wx_corner = ft.Container(right=8, top=8)
        self.last_box = LastHeardBox(self.app, self._last_box_toggled)  # the last station heard (Settings › App)
        self.count_box = ft.Container(self.count_text, bgcolor=ft.Colors.with_opacity(0.75, ft.Colors.SURFACE),
                                      border_radius=6, padding=ft.Padding.symmetric(horizontal=6, vertical=1),
                                      visible=conf.map_count, on_click=self._count_details)  # a tap: more
        # searching the map: a field under the bar; the stations whose callsign (or object name) has the text
        self._search: str = ""  # the text searched for (3+ characters), "" = everything shown
        self._search_from: tuple[float, float, float] | None = None  # where the map was when the search opened
        self.search_found = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT, no_wrap=True)
        # the count found and the ✕ inside the field, at its right end; the field as wide as the screen on a phone
        self.search_field = ft.TextField(hint_text=self.t("map_search_hint"), prefix_icon=ft.Icons.SEARCH,
                                         suffix_icon=ft.Row([self.search_found,
                                                        ft.IconButton(ft.Icons.CLOSE, icon_size=20,
                                                                      tooltip=self.t("close"),
                                                                      visual_density=ft.VisualDensity.COMPACT,
                                                                      on_click=self._search_close)],
                                                       tight=True, spacing=0,
                                                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                                         dense=True, autofocus=True, height=40, text_size=14,
                                         content_padding=ft.Padding.symmetric(horizontal=8),
                                         capitalization=ft.TextCapitalization.CHARACTERS,
                                         on_change=self._search_changed, on_submit=self._search_changed)
        self.search_box = ft.Container(
            self.search_field, width=None if self.app.compact else 420,
            bgcolor=ft.Colors.with_opacity(0.92, ft.Colors.SURFACE), border_radius=8,
            padding=ft.Padding.all(4), visible=False)
        self.overlay = ft.Column([
            ft.Container(bar, bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.SURFACE),
                         border_radius=8, padding=ft.Padding.symmetric(horizontal=2)),
            self.search_box,
            self.count_box,
        ], spacing=3, tight=True, left=8, top=8, right=8)  # right: the bar wraps to a second line on a narrow phone
        self._show_tools(not conf.map_tools_hidden)
        self.controls = MapControls(self.map, self.t, lambda: self.app.page.run_task(self._ask_camera, 0.7),
                                    on_compass=self._compass, heading_up=self.engine.config.map_heading_up)
        self.scale = ScaleBar()
        self.scale.show(center[0], self._zoom)
        self.measure_text = ft.Text(size=14, weight=ft.FontWeight.BOLD)
        self.measure_box = ft.Container(
            ft.Row([ft.Container(
                ft.Row([ft.Icon(ft.Icons.STRAIGHTEN, size=18, color=ft.Colors.PRIMARY), self.measure_text,
                        ft.IconButton(ft.Icons.CLOSE, icon_size=18, tooltip=self.t("measure_close"),
                                      on_click=self._measure_clear)],
                       tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.with_opacity(0.95, ft.Colors.SURFACE), border_radius=theme.RADIUS,
                padding=ft.Padding.only(left=12, right=2), shadow=ft.BoxShadow(blur_radius=4, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
            )], alignment=ft.MainAxisAlignment.CENTER),
            left=70, right=70, bottom=36, visible=False,
        )
        self.path_text = ft.Text(size=13, weight=ft.FontWeight.BOLD, max_lines=3, overflow=ft.TextOverflow.ELLIPSIS,
                                 expand=True)
        self.path_box = ft.Container(
            ft.Row([ft.Container(
                ft.Row([ft.Icon(ft.Icons.ALT_ROUTE, size=18, color=PATH_COLOR), self.path_text,
                        ft.IconButton(ft.Icons.CLOSE, icon_size=18, tooltip=self.t("path_close"),
                                      on_click=self._path_clear)],
                       tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.with_opacity(0.95, ft.Colors.SURFACE), border_radius=theme.RADIUS, expand=True,
                padding=ft.Padding.only(left=12, right=2), shadow=ft.BoxShadow(blur_radius=4, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
            )], alignment=ft.MainAxisAlignment.CENTER),
            left=70, right=70, bottom=84, visible=False,
        )
        # Following us, the map moved by hand: a button back to us, its ring running out until it goes back by itself;
        # its right end is a ring running out with a pause in it (the map then stays put until play is tapped).
        self.back_text = ft.Text(size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY)
        self.back_ring = ft.ProgressRing(value=1.0, width=30, height=30, stroke_width=3, color=ft.Colors.ON_PRIMARY,
                                         bgcolor=ft.Colors.with_opacity(0.3, ft.Colors.ON_PRIMARY))
        self.back_pause = ft.Icon(ft.Icons.PAUSE, size=18, color=ft.Colors.ON_PRIMARY)
        self.pause_btn = ft.Container(
            ft.Stack([self.back_ring, ft.Container(self.back_pause, alignment=ft.Alignment.CENTER, width=30, height=30)],
                     width=30, height=30),
            padding=ft.Padding.only(left=4, right=6, top=6, bottom=6), border_radius=theme.RADIUS,
            tooltip=self.t("follow_pause_tip"), on_click=self._pause_follow,
        )
        self.back_btn = ft.Container(
            ft.Row([ft.Container(
                        ft.Row([ft.Icon(ft.Icons.MY_LOCATION, size=20, color=ft.Colors.ON_PRIMARY), self.back_text],
                               tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.Padding.only(left=14, right=4, top=10, bottom=10), border_radius=theme.RADIUS,
                        tooltip=self.t("follow_back_tip"), on_click=self._centre_me),
                    ft.Container(width=1, height=24, bgcolor=ft.Colors.with_opacity(0.35, ft.Colors.ON_PRIMARY)),
                    self.pause_btn],
                   tight=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=ft.Colors.PRIMARY, border_radius=theme.RADIUS,
            shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.35, ft.Colors.BLACK)),
            left=8, bottom=40, visible=False,  # above the scale
        )
        # a tag measured where nobody sees it: how big the text really is here (a phone with larger text set in its
        # settings makes every tag wider and taller than the spreading reckons)
        self.text_scale = 1.0
        self.probe = ft.Row([map_label(PROBE_TEXT)], tight=True, on_size_change=self._probed,
                            size_change_interval=0)  # under the map, out of sight (positioned ones report no size)
        # navigation in the app: an arrow, how far, where to (a tap: the goal on the map), ✕ ends it
        self.nav_arrow = ft.Icon(ft.Icons.NAVIGATION, size=34, color=ft.Colors.PRIMARY, rotate=ft.Rotate(0))
        self.nav_dist = ft.Text(size=20, weight=ft.FontWeight.BOLD)
        self.nav_sub = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=3,
                               overflow=ft.TextOverflow.ELLIPSIS)
        # the map keeps us and the goal in view (a moving station: as it goes and as we come closer)
        self.nav_fit_btn = ft.IconButton(ft.Icons.FIT_SCREEN, icon_size=20, tooltip=self.t("nav_fit"),
                                         on_click=self._toggle_nav_fit)
        self._nav_fitted = 0.0
        self.nav_box = ft.Container(
            ft.Row([ft.Container(
                ft.Row([self.nav_arrow, ft.Column([self.nav_dist, self.nav_sub], spacing=0, tight=True, expand=True),
                        self.nav_fit_btn,
                        ft.IconButton(ft.Icons.CLOSE, icon_size=18, tooltip=self.t("nav_stop"),
                                      on_click=lambda _e: self.app.nav.stop())],
                       tight=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.with_opacity(0.95, ft.Colors.SURFACE), border_radius=theme.RADIUS,
                padding=ft.Padding.only(left=12, right=2, top=4, bottom=4), on_click=self._nav_goal,
                expand=True,  # as wide as the room between the margins, the text wrapping inside: never off the screen
                shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.35, ft.Colors.BLACK)),
            )], alignment=ft.MainAxisAlignment.CENTER),
            # at the bottom, above the scale and the "back to me" button, clear of the zoom buttons: at the top it
            # covered the count and the weather on a phone
            left=12, right=12, bottom=136, visible=False,  # over the zoom buttons, the same on both sides: in the middle
        )
        self.routes_changed()
        return ft.Stack([self.probe, self.menu, self.overlay, self.wx_corner, self.controls.control, self.scale.control, self.base.credit,
                         self.measure_box, self.path_box, self.back_btn, self.nav_box, self.last_box.control], expand=True,
                        on_size_change=self._sized)

    # ─── the locator grid ─────

    def _bounds(self, grow: float = 1.0) -> tuple[float, float, float, float]:
        """(south, west, north, east) of the map on screen, `grow` times as big around its middle."""
        lat, lon, zoom = self._view_at
        w, h = self._map_size or (1200, 800)
        cx, cy = to_px(lat, lon, zoom)
        north, west = from_px(cx - w / 2 * grow, cy - h / 2 * grow, zoom)
        south, east = from_px(cx + w / 2 * grow, cy + h / 2 * grow, zoom)
        return south, west, north, east

    def _draw_grid(self) -> None:
        if not self.engine.config.map_locators:
            if self.grid_lines.polylines or self.grid_labels.markers:
                self.grid_lines.polylines, self.grid_labels.markers = [], []
                self._grid_key = None
            return
        chars = locgrid.level(self._view_at[2])
        view = self._bounds()
        key = (chars, *(round(v, 4) for v in view))
        if key == self._grid_key:
            return
        self._grid_key = key
        lines, _ = locgrid.grid(*self._bounds(2.0), chars)  # the lines a screen around: a pan shows them at once
        # the names where they are seen, in the corners on screen; a name moved in to the edge only where it fits
        deg_px = 360 / (256 * 2 ** self._view_at[2])
        _, labels = locgrid.grid(*view, chars, label_w=GRID_LABEL_PX[0] * deg_px,
                                 label_h=GRID_LABEL_PX[1] * deg_px * math.cos(math.radians(self._view_at[0])))
        self.grid_lines.polylines = [fm.PolylineMarker(
            coordinates=[fm.MapLatitudeLongitude(*a), fm.MapLatitudeLongitude(*b)],
            color=GRID_LINE, stroke_width=1.2) for a, b in lines]
        self.grid_labels.markers = [fm.Marker(
            coordinates=fm.MapLatitudeLongitude(lat, lon), width=80, height=18, alignment=ft.Alignment.BOTTOM_RIGHT,
            content=ft.Container(ft.Text(text, size=11, weight=ft.FontWeight.BOLD,
                                         color=GRID_TEXT),
                                 padding=ft.Padding.only(left=3, top=1), alignment=ft.Alignment.TOP_LEFT))
            for lat, lon, text in labels]

    def _toggle_locators(self, _e) -> None:
        conf = self.engine.config
        conf.map_locators = not conf.map_locators
        self.loc_check.value = conf.map_locators
        self.app.save_config_soon()
        self._grid_key = None
        self._draw_grid()
        self.app.update_shown()

    # ─── routes (GPX, KML) and the navigation in the app ─────

    def routes_changed(self) -> None:
        """The imported routes shown, each line in its colour, with the waypoints (a tap: navigate there)."""
        nav = self.app.nav
        lib = nav.library
        shown = lib.shown()
        target = nav.target or {}
        followed = ((target.get("id"), target.get("line")) if target.get("kind") == "route" else None)
        drawn = [(item, route, *lib.visible(item, route)) for item, route in shown]
        key = (tuple((i["id"], i.get("color"), tuple((n, lib.line_color(i, n)) for n in ln), tuple(pt))
                     for i, _r, ln, pt in drawn), followed)
        if key == self._routes_key:
            return
        self._routes_key = key
        lines, pins = [], []
        self._route_hits = []  # each line drawn, at zoom 0 in pixels: a tap near one opens its box
        for item, route, line_nums, point_nums in drawn:
            for n in line_nums:
                # the followed line drawn wider; a whole file followed (saved before lines had their own): all of it
                wide = followed is not None and followed[0] == item["id"] and followed[1] in (None, n)
                drawn_line = routes_mod.thinned(route.lines[n])
                self._route_hits.append((item["id"], n, [to_px(lat, lon, 0) for lat, lon in drawn_line]))
                lines.append(fm.PolylineMarker(
                    coordinates=[fm.MapLatitudeLongitude(lat, lon) for lat, lon in drawn_line],
                    color=lib.line_color(item, n), stroke_width=6 if wide else 4,
                    border_color=ft.Colors.WHITE, border_stroke_width=1.5))
            for lat, lon, name in (route.points[n] for n in point_nums[:300]):
                pins.append(fm.Marker(
                    coordinates=fm.MapLatitudeLongitude(lat, lon), width=120, height=46,
                    alignment=ft.Alignment.TOP_CENTER,
                    content=ft.Container(ft.Column([
                        ft.Icon(ft.Icons.FLAG, size=20, color=item.get("color")),
                        *([map_label(name[:24])] if name else []),
                    ], spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        on_click=lambda _e, la=lat, lo=lon, n=name, r=item["id"]: nav_ui.waypoint_dialog(
                            self.app, la, lo, n, r))))
        self.routes_layer.polylines = lines
        self.route_points.markers = pins

    def nav_changed(self) -> None:
        self._routes_key = None
        self.routes_changed()
        self.update_nav()
        self.app.update_shown()

    def update_nav(self) -> None:
        """The bar and the line to the goal, after each GPS fix and each look at the stations."""
        nav = self.app.nav
        t = self.t
        if not nav.target:
            if self.nav_box.visible or self.nav_line.polylines:
                self.nav_box.visible = False
                self.nav_line.polylines = []
            return
        status, here = nav.status()
        self.nav_box.visible = True
        name = nav.name()
        lines = []
        goal = nav.goal()
        if goal and goal[0] == "way" and (nav.target or {}).get("kind") == "trail":  # where the station went
            lines.append(fm.PolylineMarker(
                coordinates=[fm.MapLatitudeLongitude(*p) for p in routes_mod.thinned(goal[1].points)],
                color=NAV_COLOR, stroke_width=5, border_color=ft.Colors.WHITE, border_stroke_width=1.5))
        if status is None:
            self.nav_arrow.visible = False
            self.nav_dist.value = name
            self.nav_sub.value = t("nav_no_fix") if not here else t("nav_unknown")
        else:
            self.nav_arrow.visible = True
            angle = status.turn if status.turn is not None else status.bearing
            self.nav_arrow.rotate = ft.Rotate(math.radians(angle))
            way = status.off is not None
            self.nav_dist.value = t("nav_left", d=nav_ui.distance(status.metres)) if way else nav_ui.distance(status.metres)
            bits = [name]
            stale = False
            target = nav.target or {}
            if target.get("kind") == "station":  # a moving goal: how old its place is, and where it goes
                entry = self.engine.station.heard.get(target.get("call", "")) or {}
                heard_at = entry.get("last_heard") or 0
                if heard_at:
                    age = time.time() - heard_at
                    stale = age > NAV_STALE_SECONDS
                    bits.append(t("nav_age", t=maptags.age_text(age)))
                course = maptags.course_of(entry, time.time())
                if course is not None:
                    bits.append(t("nav_moving", v=units.current.speed(entry["speed"]), dir=maptags.arrow(course)))
            if way and status.off > navigate.OFF_METRES:
                bits.append(t("nav_off", d=nav_ui.distance(status.off)))
            bits.append(f"{status.bearing:.0f}°" + ("" if status.turn is not None else " " + t("nav_north_up")))
            if status.eta is not None:
                bits.append("≈ " + nav_ui.eta_text(status.eta))
            self.nav_sub.value = " · ".join(b.replace(" ", "\u00a0") for b in bits)  # wrapped between the bits only
            self.nav_sub.color = (ft.Colors.ERROR if way and status.off > navigate.OFF_METRES
                                  else ft.Colors.ORANGE if stale else ft.Colors.ON_SURFACE_VARIANT)
            if here and status.goal:
                lines.append(fm.PolylineMarker(
                    coordinates=[fm.MapLatitudeLongitude(*here), fm.MapLatitudeLongitude(*status.goal)],
                    color=NAV_COLOR, stroke_width=3, stroke_pattern=fm.DashedStrokePattern(segments=[10, 8])))
            nav.announce(status)
            if here and status.goal and self.engine.config.nav_fit:
                self.app.page.run_task(self._fit_nav, here, status.goal)
        fit = self.engine.config.nav_fit
        self.nav_fit_btn.selected = fit
        self.nav_fit_btn.icon_color = ft.Colors.PRIMARY if fit else None
        self.nav_line.polylines = lines

    def nav_fitting(self) -> bool:
        """The map follows us and the goal (not only us): navigating with "both in view" on."""
        return bool(self.engine.config.nav_fit and self.app.nav.target)

    def _toggle_nav_fit(self, _e=None) -> None:
        conf = self.engine.config
        conf.nav_fit = not conf.nav_fit
        self.app.save_config_soon()
        self._touched = 0.0  # on: fit at once, even right after a move by hand
        self._nav_fitted = 0.0
        self.update_nav()
        self.app.update_shown()

    async def _fit_nav(self, here: tuple[float, float], goal: tuple[float, float]) -> None:
        """Us and the goal in view, clear of the bars at the top and the navigation bar at the bottom; not while
        the map was moved by hand a moment ago (it comes back as following us does), and not for a small change."""
        if self.app.screen_hidden():
            return
        now = time.monotonic()
        if not self._map_size or now - self._touched < FOLLOW_IDLE_SECONDS or now - self._nav_fitted < 3:
            return
        w, h = self._map_size
        top, bottom, side = 130, 250, 40  # room for the tool bar, count and weather / the navigation bar / edges
        room_w, room_h = max(60.0, w - 2 * side), max(60.0, h - top - bottom)
        (x1, y1), (x2, y2) = to_px(*here, 0), to_px(*goal, 0)
        span_w, span_h = max(abs(x2 - x1), 1e-9), max(abs(y2 - y1), 1e-9)
        zoom = max(3.0, min(17.0, math.log2(min(room_w / span_w, room_h / span_h))))
        # the middle of the room is (bottom - top) / 2 px above the map's middle: the map's middle that far below
        cx, cy = (x1 + x2) / 2 * 2 ** zoom, (y1 + y2) / 2 * 2 ** zoom + (bottom - top) / 2
        lat, lon = from_px(cx, cy, zoom)
        seen = self._camera_seen
        if seen is not None and seen[2] >= 0:
            sx, sy = to_px(seen[0], seen[1], zoom)
            if abs(seen[2] - zoom) < 0.3 and math.hypot(sx - cx, sy - cy) < 40:
                return  # nearly there: no restless map
        self._nav_fitted = self._followed = now
        await self.centre(lat, lon, zoom)

    async def _nav_goal(self, _e=None) -> None:
        status, _here = self.app.nav.status()
        if status and status.goal:
            await self.centre(*status.goal, max(self._zoom, 14))

    def _probed(self, e) -> None:
        scale = round(max(0.8, min(2.5, e.width / PROBE_WIDTH)), 2) if e.width else 1.0
        _LOGGER.info("Map tag: %.1f px wide (scale %.2f)", e.width, scale)
        if abs(scale - self.text_scale) >= 0.05:
            self.text_scale = scale
            self._cache.clear()  # the markers again, wider
            self._signature = None
            self._last_build = 0
            self.refresh()
            self.app.update_shown()

    def _sized(self, e) -> None:
        self._map_size = (e.width, e.height)
        self._show_count()
        self._draw_grid()
        self.app.update_shown()

    def _me_counted(self) -> bool:
        """Our own station is on the map too: counted (while searching, when its callsign has the text)."""
        me = self._me_point
        return bool(me) and (not self._search or self._search in me[2].upper())

    def _show_count(self) -> None:
        self.count_text.value = self.t("map_count", n=len(self._count_points) + self._me_counted())

    def _count_details(self, _e=None) -> None:
        """What is on the map now: how many points, how many callsigns (with and without the SSID; an object
        counts as its owner's), the nearest and the furthest one from us (a tap opens it). All of the map, not
        just the part on screen: the furthest station must not depend on the zoom."""
        points = list(self._count_points)
        heard = self.engine.station.heard
        calls = set()
        for _lat, _lon, call in points:
            entry = heard.get(call) or {}
            calls.add((entry.get("object_of") or call).upper())
        bases = {c.split("-")[0] for c in calls}
        here = self.engine.my_position()

        def line(label: str, value: str, call: str | None = None) -> ft.Control:
            row = ft.Row([ft.Text(label, expand=True, color=ft.Colors.ON_SURFACE_VARIANT),
                          ft.Text(value, weight=ft.FontWeight.BOLD)], spacing=12)
            if not call:
                return ft.Container(row, padding=ft.Padding.symmetric(horizontal=8, vertical=6))

            def go(_e) -> None:
                self.app.pop_dialog()
                self.app.show_station(call)
            return ft.Container(row, padding=ft.Padding.symmetric(horizontal=8, vertical=6), border_radius=8,
                                ink=True, on_click=go)

        if self._me_counted():  # ours counts as a point and a callsign; the nearest / furthest are the others
            calls.add(self._me_point[2].upper())
            bases.add(self._me_point[2].upper().split("-")[0])
        rows = [line(self.t("count_points"), str(len(points) + self._me_counted())),
                line(self.t("count_calls"), f"{len(calls)} ({self.t('count_no_ssid', n=len(bases))})")]
        if here and points:
            far = sorted(((distance_km(*here, p[0], p[1]), p) for p in points), key=lambda d: d[0])

            def where(item) -> str:
                km, (plat, plon, call) = item
                return f"{call} · {distance_text(km)} {bearing(*here, plat, plon)}"

            rows.append(line(self.t("count_nearest"), where(far[0]), far[0][1][2]))
            rows.append(line(self.t("count_farthest"), where(far[-1]), far[-1][1][2]))
        elif points:
            rows.append(ft.Text(self.t("count_no_pos"), size=12, color=ft.Colors.ON_SURFACE_VARIANT))
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.PLACE, color=ft.Colors.PRIMARY), ft.Text(self.t("count_title"))], spacing=8),
            content=ft.Column(rows, tight=True, spacing=2, width=420),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.app.pop_dialog())],
        ))

    def _toggle_wx_shapes(self, _e) -> None:
        conf = self.engine.config
        conf.map_wx_shapes = not conf.map_wx_shapes
        self.wx_shapes_check.value = conf.map_wx_shapes
        self.app.save_config_soon()
        self._signature = None
        self._last_build = 0
        self.refresh()
        self.app.update_shown()

    def _toggle_count(self, _e) -> None:
        conf = self.engine.config
        conf.map_count = not conf.map_count
        self.count_check.value = conf.map_count
        self.count_box.visible = conf.map_count
        self.app.save_config_soon()
        self.app.update_shown()

    def _show_tools(self, shown: bool) -> None:
        for button in self.tools:
            button.visible = shown
        # folded: the map with a small gear in its corner (a gear alone looked like the app's Settings)
        self.fold_btn.icon = ft.Icons.CHEVRON_LEFT if shown else map_tools_icon()
        self.fold_btn.tooltip = self.t("map_tools_hide" if shown else "map_tools_show")
        # the weather: under the open bar, in the corner when the bar is folded
        under = self.overlay.controls
        if shown and self.wx_box not in under:
            self.wx_corner.content = None
            under.append(self.wx_box)
        elif not shown and self.wx_corner.content is not self.wx_box:
            if self.wx_box in under:
                under.remove(self.wx_box)
            self.wx_corner.content = self.wx_box

    def _show_weather(self, force: bool = False) -> None:
        """The average of the weather stations within 20 km, worked out every 5 minutes (sooner while there
        is nothing to show yet); hidden when switched off or nothing is known."""
        conf = self.engine.config
        mono = time.monotonic()
        heard = self.engine.station.heard
        # nothing to show yet: again as soon as a station is heard or we learn where we are
        news = (len(heard), next(reversed(heard), None), self.engine.my_position())
        if not force and mono - self._wx_at < localwx.REFRESH_SECONDS and (self._wx or news == self._wx_news):
            return
        self._wx_at, self._wx_news = mono, news
        self._wx = wx = localwx.around(heard, self.engine.my_position(), time.time()) \
            if conf.map_weather else None
        self.wx_box.visible = wx is not None
        if wx is None:
            return
        u = units.current
        self.wx_text.value = self._wx_parts(wx)
        self.wx_box.tooltip = self.t("wx_near_tip", n=wx["stations"], dist=u.whole(localwx.RADIUS_KM),
                                     minutes=max(1, round(wx["oldest"] / 60)))

    def _wx_parts(self, values: dict) -> str:
        u = units.current
        parts = [u.temperature_text(values["temperature"])] if "temperature" in values else []
        if "humidity" in values:
            parts.append(f"{values['humidity']:.0f} %")
        if "pressure" in values:
            parts.append(u.pressure_text(values["pressure"]))
        return " · ".join(parts)

    def _wx_details(self, _e=None) -> None:
        """The weather stations the average is made of: nearest first, each with its values, distance,
        direction and how old its report is; a tap on one opens the station."""
        self._show_weather(force=True)  # as it is now: the ages from this moment, the box the same
        wx = self._wx
        if not wx:
            self.app.update_shown()
            return
        heard = self.engine.station.heard
        here = self.engine.my_position()

        def open_station(call: str):
            def go(_e) -> None:
                self.app.pop_dialog()
                self.app.show_station(call)
            return go

        rows: list[ft.Control] = [
            ft.Text(self._wx_parts(wx), size=18, weight=ft.FontWeight.BOLD),
            ft.Text(self.t("wx_near_tip", n=wx["stations"], dist=units.current.whole(localwx.RADIUS_KM),
                           minutes=max(1, round(wx["oldest"] / 60))), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Divider(height=8),
        ]
        for st in wx["list"]:
            entry = heard.get(st["call"]) or {}
            where = distance_text(st["km"])
            if here and entry.get("latitude") is not None:
                where += " " + bearing(*here, entry["latitude"], entry["longitude"])
            rows.append(ft.Container(
                ft.Column([
                    ft.Row([ft.Text(st["call"], weight=ft.FontWeight.BOLD, expand=True),
                            ft.Text(where, color=ft.Colors.ON_SURFACE_VARIANT)]),
                    ft.Row([ft.Text(self._wx_parts(st), expand=True),
                            ft.Text(self.t.age(st["age"]), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
                ], spacing=2, tight=True),
                padding=ft.Padding.symmetric(horizontal=8, vertical=6), border_radius=8, ink=True,
                on_click=open_station(st["call"])))
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.THERMOSTAT, color=ft.Colors.PRIMARY), ft.Text(self.t("wx_near"))], spacing=8),
            # as tall as the stations need, scrolling when there are many
            content=ft.Column(rows, spacing=4, width=420, scroll=ft.ScrollMode.AUTO,
                              height=min(110 + 56 * len(wx["list"]), 460)),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.app.pop_dialog())],
        ))

    def _toggle_weather(self, _e) -> None:
        conf = self.engine.config
        conf.map_weather = not conf.map_weather
        self.wx_check.value = conf.map_weather
        self.app.save_config_soon()
        self._show_weather(force=True)
        self.app.update_shown()

    # ─── weather radar over the online map ─────

    def _toggle_radar(self, _e) -> None:
        conf = self.engine.config
        conf.map_radar = not conf.map_radar
        self.radar_check.value = conf.map_radar
        self.app.save_config_soon()
        if conf.map_radar:
            self._radar_wanted = 0.0  # a picture now, not at the next check
            self._wake_watchers()
            self.app.page.run_task(self._update_radar)
        else:
            self._show_radar(None)
        self.app.update_shown()

    def _radar_strength_moving(self, e) -> None:
        self.radar_strength_text.value = self.t("map_radar_opacity", pct=int(round(float(e.control.value or 0))))
        self.radar_strength_text.update()

    def _radar_strength_set(self, e) -> None:
        """The radar redrawn at the strength chosen (once the slider is let go: a new layer each time), kept."""
        self.engine.config.radar_opacity = int(round(float(e.control.value or 35)))
        self.app.save_config_soon()
        if self._radar is not None:
            self._show_radar(self._radar)
            self.app.update_shown()

    def _remember_view(self, lat: float, lon: float, zoom: float) -> None:
        """Where the map looks, kept for the next start; saved once it has been still for a moment."""
        text = f"{lat:.5f},{lon:.5f},{zoom:.2f}"
        if text == self.engine.config.map_view:
            return
        self.engine.config.map_view = text
        self._view_changed = time.monotonic()
        if not getattr(self, "_view_saving", False):
            self._view_saving = True
            self.app.page.run_task(self._save_view)

    async def _save_view(self) -> None:
        try:
            while time.monotonic() - self._view_changed < VIEW_SAVE_SECONDS:
                await asyncio.sleep(VIEW_SAVE_SECONDS)
            self.app.save_config_soon()
        finally:
            self._view_saving = False

    def _radar_place(self) -> tuple[float, float]:
        """Where the map looks (the radar service depends on it), else where we are."""
        if self._camera_seen is not None:
            return self._camera_seen[0], self._camera_seen[1]
        return self.engine.my_position() or DEFAULT_CENTER

    def _show_radar(self, frame: radar.Frame | None) -> None:
        self._radar = frame
        self.base.radar = radar_layer(frame, self.engine.config.radar_opacity / 100) if frame else None
        self.base.radar_credit = (self.t("map_radar_credit", source=frame.credit,
                                         time=time.strftime("%H:%M", time.localtime(frame.time))) if frame else "")
        self.base_map_changed()

    def _wake_watchers(self) -> None:
        wake = getattr(self, "_watch_wake", None)
        if wake is not None:
            wake.set()

    async def _sleep_watch(self, seconds: float) -> None:
        wake = getattr(self, "_watch_wake", None)
        if wake is None:
            wake = self._watch_wake = asyncio.Event()
        wake.clear()
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(wake.wait(), timeout=seconds)

    async def _watch_radar(self) -> None:
        """While the map is on screen with the radar on, a newer picture every few minutes; none is asked for while
        the map is hidden or offline."""
        delay = 3.0  # soon after the start: the radar was left on
        while not self.app._closing and self.built and self in self.app.views:
            if (self.app.current_key != self.key or self.app.screen_hidden()
                    or not self.engine.config.map_radar):
                await self._sleep_watch(300.0)
                continue
            await asyncio.sleep(delay)
            delay = RADAR_CHECK_SECONDS
            if self.app.current_key == self.key and not self.app.screen_hidden():
                await self._update_radar()

    async def _update_radar(self) -> None:
        conf = self.engine.config
        if not conf.map_radar or self.app.offline_map():
            return
        mono = time.monotonic()
        source = radar.source_for(*self._radar_place())
        moved = self._radar is not None and self._radar.source != source
        if not moved and mono < self._radar_wanted:
            return
        self._radar_wanted = mono + RADAR_RETRY_SECONDS  # not again while this one is on its way
        try:
            frame = await asyncio.to_thread(radar.fetch, source, f"aprs-kiss/{VERSION}")
        except (OSError, ValueError) as err:
            _LOGGER.info("Weather radar not available: %s", err)
            if self._radar is not None and (self._radar.source != source or self._radar.stale(time.time())):
                self._show_radar(None)  # an old picture would pass for the weather now
                self.app.update_shown()
            return
        self._radar_wanted = mono + radar.REFRESH_SECONDS
        if not conf.map_radar:  # switched off while it came
            return
        if frame.stale(time.time()):  # the service has nothing new: better no radar than an old one
            frame = None
        if frame != self._radar:
            self._show_radar(frame)
            self.app.update_shown()

    def _toggle_tools(self, _e) -> None:
        conf = self.engine.config
        conf.map_tools_hidden = not conf.map_tools_hidden
        self._show_tools(not conf.map_tools_hidden)
        self.app.save_config_soon()
        self.app.update_shown()

    # ─── trails: off, or where stations went in the last 15 min … 24 h (remembered) ────────────────────
    TRAILS = (15, 30, 60, 180, 360, 540, 720, 1440)

    def _trail_min(self) -> int:
        minutes = int(self.engine.config.map_trail_min or 0)
        return minutes if minutes in self.TRAILS else 30

    def _narrow_bar(self) -> None:
        """The bar's buttons a little smaller on a phone (40 instead of 48 px), so it stays one line."""
        for b in [self.fold_btn, *self.tools]:
            if isinstance(b, ft.IconButton):
                b.icon_size = 20
                b.visual_density = ft.VisualDensity.COMPACT
        for face in (self.trail_face, self.age_face, self.filter_face, self.source_btn.face):
            if face is not None:
                face.margin = 2
                face.content.size = 20

    def _trails_btn(self) -> ft.Control:
        self.trail_items = {m: ft.PopupMenuItem(content=self._age_text(m), data=m,
                                                on_click=lambda e: self._set_trails(e.control.data))
                            for m in (0, *self.TRAILS)}
        self.trail_items[0].content = self.t("map_trails_off")
        self.trail_icon = ft.Icon(ft.Icons.TIMELINE)
        self.trail_face = ft.Container(self.trail_icon, padding=8, margin=4, shape=ft.BoxShape.CIRCLE)
        self.trail_menu = ft.PopupMenuButton(content=self.trail_face, menu_position=ft.PopupMenuPosition.UNDER, items=[
            ft.PopupMenuItem(content=ft.Text(self.t("map_trails"), weight=ft.FontWeight.BOLD), disabled=True),
            *self.trail_items.values()])
        self._show_trails()
        return self.trail_menu

    def _show_trails(self) -> None:
        on = bool(self.engine.config.map_trails)
        minutes = self._trail_min()
        for m, item in self.trail_items.items():
            item.checked = m == (minutes if on else 0)
        self.trail_icon.color = ft.Colors.PRIMARY if on else None
        self.trail_face.bgcolor = ft.Colors.with_opacity(0.18, ft.Colors.PRIMARY) if on else None
        self.trail_menu.tooltip = (f"{self.t('map_trails')}: "
                                   f"{self._age_text(minutes) if on else self.t('map_trails_off')}")

    def _set_trails(self, minutes: int) -> None:
        conf = self.engine.config
        conf.map_trails = bool(minutes)
        if minutes:  # off keeps the length: on again, the same as before
            conf.map_trail_min = minutes
        self.app.save_config_soon()
        self._show_trails()
        self.force()
        self.app.update_shown()

    # ─── how old a station may be to be shown: heard in the last 30 min … 24 h, or all (remembered) ────
    AGES = (30, 60, 120, 360, 1440, 0)
    GHOSTS = (0, 15, 30, 60, 120, 360)  # when a quiet station fades, before it goes

    def _age_text(self, minutes: int) -> str:
        return self.t("map_age_all") if not minutes else f"{minutes} min" if minutes < 60 else f"{minutes // 60} h"

    def _age_btn(self) -> ft.Control:
        self.age_items = {m: ft.PopupMenuItem(content=self._age_text(m), data=m,
                                              on_click=lambda e: self._set_age(e.control.data)) for m in self.AGES}
        self.age_icon = ft.Icon(ft.Icons.HISTORY)
        self.age_face = ft.Container(self.age_icon, padding=8, margin=4, shape=ft.BoxShape.CIRCLE)
        self.age_btn = ft.PopupMenuButton(content=self.age_face, menu_position=ft.PopupMenuPosition.UNDER, items=[
            ft.PopupMenuItem(content=ft.Text(self.t("map_age"), weight=ft.FontWeight.BOLD), disabled=True),
            *self.age_items.values(),
            ft.PopupMenuItem(),  # a divider
            ft.PopupMenuItem(content=ft.Text(self.t("map_ghost"), weight=ft.FontWeight.BOLD), disabled=True),
            *self._ghost_items().values()])
        self._show_age()
        return self.age_btn

    def _show_age(self) -> None:
        minutes = int(self.engine.config.map_max_age_min or 0)
        for m, item in self.age_items.items():
            item.checked = m == minutes
        limited = bool(minutes)
        self.age_icon.color = ft.Colors.PRIMARY if limited else None
        self.age_face.bgcolor = ft.Colors.with_opacity(0.18, ft.Colors.PRIMARY) if limited else None
        self.age_btn.tooltip = f"{self.t('map_age')}: {self._age_text(minutes)}"
        ghost = int(self.engine.config.map_ghost_min or 0)
        for m, item in self.ghost_items.items():
            item.checked = m == ghost

    def _ghost_items(self) -> dict:
        self.ghost_items = {m: ft.PopupMenuItem(content=self._age_text(m) if m else self.t("map_ghost_off"), data=m,
                                                on_click=lambda e: self._set_ghost(e.control.data))
                            for m in self.GHOSTS}
        return self.ghost_items

    def _set_ghost(self, minutes: int) -> None:
        self.engine.config.map_ghost_min = minutes
        self.app.save_config_soon()
        self._show_age()
        self.force()
        self.app.update_shown()

    def _set_age(self, minutes: int) -> None:
        self.engine.config.map_max_age_min = minutes
        self.app.save_config_soon()
        self._show_age()
        self.force()
        if self.app.has_view("stations"):
            self.app.view("stations").force()
        self.app.update_shown()

    # ─── the station filter (shared with the station list: views/stationfilter.py) ─────

    def _filter_btn(self) -> ft.Control:
        from .stationfilter import FilterMenu  # noqa: PLC0415

        self.filters = FilterMenu(self.app)
        self.filter_face = self.filters.face  # styled with the other buttons
        return self.filters.button

    def _toggle_muted(self, _e) -> None:
        """Saved like the other view choices; only the tiles change, the markers keep their colours."""
        conf = self.engine.config
        conf.map_muted = not conf.map_muted
        self.muted_box.value = conf.map_muted
        self.tiles.opacity = MUTED_OPACITY if conf.map_muted else 1.0
        self.app.save_config_soon()
        self.app.update_shown()

    # ─── base map: OpenStreetMap tiles, or the bundled offline map ─────

    def base_map_changed(self) -> None:
        """Called by the app when the internet goes away or returns."""
        if hasattr(self, "map"):
            self.map.layers = self.base.layers(self.app.offline_map(), self.app.imported_shown(), self.engine.config.map_online,
                                          self.engine.config.map_dos_retro)
            self.map.bgcolor = "#000000" if self.base.retro else LAND  # the APRSdos look: black like the DOS screen
            self.muted.disabled = self.app.offline_map()
            self.radar_item.disabled = self.app.offline_map()
            self.radar_strength_item.disabled = self.app.offline_map()
            self.source_btn.refresh()

    def _offline_btn(self) -> ft.Control:
        self.muted, self.muted_box = check_item(self.t("map_muted"), ft.Icons.FILTER_B_AND_W,
                                                self.engine.config.map_muted, self._toggle_muted)
        self.muted.disabled = self.app.offline_map()
        weather, self.wx_check = check_item(self.t("wx_near"), ft.Icons.THERMOSTAT, self.engine.config.map_weather,
                                            self._toggle_weather)
        self.radar_item, self.radar_check = check_item(self.t("map_radar"), ft.Icons.THUNDERSTORM,
                                                       self.engine.config.map_radar, self._toggle_radar)
        self.radar_item.disabled = self.app.offline_map()
        # how strongly the radar covers the map: rain over the whole country hid the roads at 60 %
        pct = self.engine.config.radar_opacity
        self.radar_strength_text = ft.Text(self.t("map_radar_opacity", pct=pct), size=13)
        self.radar_strength = ft.Slider(min=10, max=90, divisions=16, value=pct, label="{value} %",
                                        on_change=self._radar_strength_moving,
                                        on_change_end=self._radar_strength_set)
        self.radar_strength_item = ft.PopupMenuItem(
            content=ft.Column([ft.Row([ft.Icon(ft.Icons.OPACITY), self.radar_strength_text], spacing=12),
                               self.radar_strength], spacing=0, tight=True),
            disabled=self.app.offline_map())
        count, self.count_check = check_item(self.t("map_count_show"), ft.Icons.PLACE, self.engine.config.map_count,
                                             self._toggle_count)
        wx_shapes, self.wx_shapes_check = check_item(self.t("map_wx_shapes"), ft.Icons.WARNING_AMBER,
                                                     self.engine.config.map_wx_shapes, self._toggle_wx_shapes)
        rf_direct, self.rf_direct_check = check_item(self.t("map_rf_direct"), ft.Icons.SETTINGS_INPUT_ANTENNA,
                                                     self.engine.config.map_rf_direct,
                                                     lambda _e: self._toggle_rf("map_rf_direct", self.rf_direct_check))
        digi_cover, self.digi_cover_check = check_item(self.t("map_digi_cover"), ft.Icons.CELL_TOWER,
                                                       self.engine.config.map_digi_cover,
                                                       lambda _e: self._toggle_rf("map_digi_cover", self.digi_cover_check))
        ways, self.ways_check = check_item(self.t("map_packet_ways"), ft.Icons.ROUTE_OUTLINED,
                                           self.engine.config.map_packet_ways,
                                           lambda _e: self._toggle_rf("map_packet_ways", self.ways_check))
        legend = ft.PopupMenuItem(self.t("legend"), icon=ft.Icons.HELP_OUTLINE,
                                  on_click=lambda _e: show_legend(self.app))
        iss_item = ft.PopupMenuItem(self.t("iss_title"), icon=ft.Icons.SATELLITE_ALT,
                                    on_click=lambda _e: self.app.page.run_task(iss_ui.show, self.app))
        routes_item = ft.PopupMenuItem(self.t("routes_menu"), icon=ft.Icons.ROUTE,
                                       on_click=lambda _e: nav_ui.open_routes(self.app))
        locators, self.loc_check = check_item(self.t("map_locators"), ft.Icons.GRID_4X4, self.engine.config.map_locators,
                                              self._toggle_locators)
        self.source_btn = MapSourceButton(self.app, [self.muted, rf_direct, digi_cover, ways, iss_item, routes_item, locators, weather,
                                                     self.radar_item, self.radar_strength_item, wx_shapes, count, legend])
        return self.source_btn.control

    def _gesture_end(self, _e=None) -> None:
        self.app.page.run_task(self._ask_camera, 0.4)  # soon, and the watch below catches the end of a fling

    async def _watch_camera(self) -> None:
        """While the map is on screen, where it looks is asked for every second. A pinch, a fling or the
        mouse wheel then always ends with the markers, the lines and the scale redrawn for the new zoom
        (asking only when the fingers lift missed zooms that went on after it)."""
        while not self.app._closing and self.built and self in self.app.views:  # a rebuilt app: this view is gone
            if self.app.current_key != self.key or self.app.screen_hidden():
                await self._sleep_watch(30.0)
                continue
            await asyncio.sleep(CAMERA_WATCH_SECONDS)
            if self.app.current_key == self.key and not self.app.screen_hidden():
                await self._ask_camera()
                await self._follow()

    async def _ask_camera(self, delay: float = 0) -> None:
        """Where the map looks now: the offline map and the markers follow it."""
        if delay:
            await asyncio.sleep(delay)
            if self.app._closing or self not in self.app.views:
                return
        if self._camera_busy:
            self._camera_again = True  # asked while asking: ask once more when this answer is in
            return
        self._camera_busy = True
        try:
            while True:
                if self.app._closing or self not in self.app.views:
                    return
                self._camera_again = False
                self._camera_asked = time.monotonic()
                try:
                    camera = await self.map.get_camera()
                except Exception:  # noqa: BLE001 - the map is not on screen (yet)
                    return
                if self.app._closing or self not in self.app.views:
                    return
                lon = (camera.center.longitude + 180) % 360 - 180
                seen = (round(camera.center.latitude, 6), round(lon, 6), round(camera.zoom, 3),
                        round(camera.rotation or 0, 1))
                if seen != self._camera_seen:  # nothing to redraw when the map has not moved
                    if (self._camera_seen is not None
                            and time.monotonic() - self._followed > FOLLOW_OWN_MOVE_SECONDS):
                        self._touched = time.monotonic()  # moved, not by us: the wheel, a fling, the buttons
                    self._camera_seen = seen
                    if self.controls.rotated(camera.rotation) and self.app.current_key == self.key:
                        self.controls.needle.update()
                    self._look(camera.center.latitude, lon, camera.zoom)
                if not self._camera_again:
                    break
        finally:
            self._camera_busy = False

    def _look(self, lat: float, lon: float, zoom: float) -> None:
        self._view_at = (lat, lon, zoom)
        self._remember_view(lat, lon, zoom)
        self._show_count()
        self._draw_grid()
        self.base.moved(lat, lon, zoom, self.app.offline_map())
        self.scale.show(lat, zoom)
        changed = True  # at least the scale follows the zoom (the update sends only what changed)
        self._zoom = zoom
        # the markers' spread depends on the zoom, and is on only from a scale of 500 m in
        if (abs(zoom - getattr(self, "_layout_zoom", zoom)) >= 0.3
                or self._spreading(zoom, lat) != getattr(self, "_layout_spread", None)):
            self._signature = None
            self._last_build = 0
            self.refresh()
        if not self._area.covers(lat, lon, zoom):
            self._area = Region.around(lat, lon, zoom)
            self._signature = None
            self._last_build = 0
            self.refresh()
            changed = True
        if changed and self.app.current_key == self.key:
            self.app.update_shown()

    def _centre_on_first_fix(self) -> None:
        """The first GPS fix moves the map to where we are, once, while the map is on screen."""
        if getattr(self, "_gps_centred", False) or self.app.current_key != self.key:
            return
        here = self.engine.gps_fix()
        if here:
            self._gps_centred = True
            self.app.page.run_task(self.centre, here.latitude, here.longitude, 11)

    def _last_box_toggled(self, shown: bool) -> None:
        """The last-heard box takes the bottom left: "back to me" goes up over it, and down again."""
        self.back_btn.bottom = LH_BOTTOM + (LH_HEIGHT + 8 if shown else 0)
        with contextlib.suppress(Exception):
            self.back_btn.update()

    def on_event(self, kind, data) -> None:
        hidden = self.app.screen_hidden()
        if kind == "packet" and self.engine.config.map_packet_ways and self.built and not hidden:
            self._packet_way(data)
        if kind == "heard" and self.built:
            self.last_box.show(data)
        if kind == "bulletin":  # a weather alert came, ended or was cancelled: its areas with the next refresh
            self._signature = None
        if kind in ("objects", "stations_cleared"):  # ours made, moved or deleted: on the map at once, not with the next packet heard
            if hidden:
                self._signature, self._last_build = None, 0  # drawn anew on resume
            else:
                self.force()
        elif kind == "gps" and self.app.nav.target:  # each fix: the arrow and the distance anew
            self.update_nav()

    def refresh_hidden(self) -> None:
        """Navigating to a station or along its trail: it moves without our GPS saying so, and arriving or
        leaving the way must still be told."""
        goal = self.app.nav.goal() if self.app.nav.target else None
        if goal is not None and goal != self._hidden_goal:
            self._hidden_goal = goal
            self.update_nav()

    def shown(self) -> None:
        self._wake_watchers()
        super().shown()

    def resumed(self) -> None:
        self._hidden_goal = None
        self._wake_watchers()
        if self.app.current_key == self.key:
            self.app.page.run_task(self._update_radar)  # not only at the watch's next look

    _hidden_goal: tuple | None = None

    def force(self) -> None:
        self.internet.selected = self.engine.config.show_internet
        if hasattr(self, "filters"):
            self.filters.show()
        self._signature = None
        self._last_build = 0
        self.refresh()

    def _icon(self, table: str | None, code: str | None) -> str | tuple:
        """What a marker shows for a symbol: ("aprs", table, code) for the aprs.fi picture (Settings of the map:
        APRS icons), else its emoji, the old look (also for a symbol the set has no picture of)."""
        if self.engine.config.map_aprs_symbols and picture(table, code):
            return ("aprs", table or "/", code)
        return emoji(table, code)

    def _course(self, entry: dict, now: float) -> float | None:
        """The way a moving station goes, for the arrow at its symbol (Station tags), in steps of 15°: a marker
        is drawn anew only when it turns that much."""
        if not self.engine.config.map_course_arrow:
            return None
        course = maptags.course_of(entry, now)
        # on the screen: the markers stay upright, so a turned map turns the way the station goes with it
        return None if course is None else round((course + self._map_rotation()) / 15) * 15 % 360

    def _map_rotation(self) -> float:
        """How far the map is turned (degrees, clockwise: where north is on the screen)."""
        seen = self._camera_seen
        return float(seen[3]) if seen else 0.0

    @classmethod
    def _symbol(cls, icon: str | tuple, course: float | None = None) -> ft.Control:
        disc = cls._disc(icon)
        if course is None:
            return disc
        # a small arrowhead on the rim, pointing the way the station goes: the symbol itself is not turned
        # (aprs.fi pictures are drawn from the side and would stand on their heads)
        pointer = ft.Container(
            ft.Icon(ft.Icons.NAVIGATION, size=13, color=COURSE_COLOR), left=-6, top=-6, width=42, height=42,
            alignment=ft.Alignment.TOP_CENTER, rotate=ft.Rotate(math.radians(course)),
        )
        return ft.Stack([disc, pointer], width=30, height=30, clip_behavior=ft.ClipBehavior.NONE)

    @staticmethod
    def _disc(icon: str | tuple) -> ft.Control:
        if isinstance(icon, tuple):  # the aprs.fi picture, as on aprs.fi: no disc under it, its own colours
            base, overlay = picture(icon[1], icon[2])
            images = [ft.Image(src=base, width=28, height=28, fit=ft.BoxFit.CONTAIN)]
            if overlay:  # the overlay character (I&, L#, ...) over the symbol
                images.append(ft.Image(src=overlay, width=28, height=28, fit=ft.BoxFit.CONTAIN))
            return ft.Container(ft.Stack(images, width=28, height=28), width=30, height=30,
                                alignment=ft.Alignment.CENTER)
        # the emoji on a small light disc: it no longer melts into a green or brown map
        return ft.Container(ft.Text(icon, size=18), width=30, height=30, alignment=ft.Alignment.CENTER,
                            border_radius=15, bgcolor=ft.Colors.with_opacity(0.88, ft.Colors.WHITE),
                            border=ft.Border.all(0.8, ft.Colors.with_opacity(0.18, ft.Colors.BLACK)),
                            shadow=ft.BoxShadow(blur_radius=3, offset=ft.Offset(0, 1),
                                                color=ft.Colors.with_opacity(0.25, ft.Colors.BLACK)))

    def _marker(self, lat: float, lon: float, label: str, icon: str | tuple, color, on_click=None, bold=False,
                freq: str | None = None, via: str | None = None, course: float | None = None,
                faded: bool = False) -> fm.Marker:
        k = max(1.0, self.text_scale)  # larger text set on the phone: a larger box, or the tag is cut off
        extra = round(14 * k) if freq else 0  # a repeater's frequency line: the box grows both ways, the symbol stays put
        wide = label_size(label, freq, k)[0] + 8  # a long second line (speed · altitude · age) is not cut off
        return fm.Marker(
            coordinates=fm.MapLatitudeLongitude(lat, lon),
            width=round(max((110 if not freq else 130) * k, wide)), height=round(31 + 25 * k) + 2 * extra,
            # a screen reader (TalkBack, VoiceOver) reads the station's callsign (and its frequency) as a button
            content=ft.Semantics(label=" ".join(x for x in (label, freq) if x), button=on_click is not None,
                                 content=ft.Container(
                padding=ft.Padding.only(top=extra), opacity=GHOST_OPACITY if faded else 1.0,
                content=ft.Column(
                    [
                        self._symbol(icon, course),
                        map_label(label, color, bold, sub=freq, via=via,
                                  band="°C" if freq and freq.endswith(("°C", "°F"))
                                  else freq.split(" · ")[1] if freq and " · " in freq else None),
                    ],
                    spacing=1, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                on_click=on_click,
            )),
        )

    # ─── radio paths ──────────────────────────────────────────────────────

    def _draw_rf(self, here) -> None:
        """Map menu: green lines to the stations heard straight; each digipeater's reach as a fan in its colour."""
        conf = self.engine.config
        heard = self.engine.station.heard
        now = time.time()
        key = (conf.map_rf_direct, conf.map_digi_cover, here, int(now // 30), len(heard))
        if key == self._rf_key:
            return
        self._rf_key = key
        lines: list[fm.PolylineMarker] = []

        def line(a, b, color, width):
            return fm.PolylineMarker(coordinates=[fm.MapLatitudeLongitude(*a), fm.MapLatitudeLongitude(*b)],
                                     color=color, stroke_width=width)

        if conf.map_digi_cover:
            for i, (digi, (where, reached)) in enumerate(sorted(rfpaths.coverage(heard, now).items())):
                color = ft.Colors.with_opacity(0.45, COVER_COLORS[sum(map(ord, digi)) % len(COVER_COLORS)])
                lines += [line(where, pos, color, 1.6) for pos in reached]
        if conf.map_rf_direct and here:
            color = ft.Colors.with_opacity(0.55, ft.Colors.GREEN_600)
            lines += [line(here, pos, color, 1.8) for _call, pos in rfpaths.direct(heard, now)]
        self.rf_layer.polylines = lines

    def _packet_way(self, packet: dict) -> None:
        """A packet heard through digipeaters: its way drawn hop by hop, then gone after a few seconds."""
        hops = rfpaths.digis(packet.get("path"))
        if not hops:
            return
        heard = self.engine.station.heard
        entry = heard.get(packet.get("from") or "") or {}
        lat = packet.get("latitude", entry.get("latitude"))
        lon = packet.get("longitude", entry.get("longitude"))
        if lat is None or lon is None:
            return
        points = rfpaths.route((float(lat), float(lon)), packet.get("path"), heard, self.engine.my_position())
        if len(points) < 2:
            return
        self.app.page.run_task(self._animate_way, points)

    async def _animate_way(self, points) -> None:
        coords = [fm.MapLatitudeLongitude(*p) for p in points]
        way = fm.PolylineMarker(coordinates=coords[:1], color=ft.Colors.with_opacity(0.9, ft.Colors.AMBER_700),
                                stroke_width=3.5)
        self.packet_ways.polylines = [*self.packet_ways.polylines[-5:], way]
        for n in range(2, len(coords) + 1):  # one hop after another
            way.coordinates = coords[:n]
            with contextlib.suppress(Exception):
                self.app.update_shown()
            await asyncio.sleep(0.6)
        await asyncio.sleep(WAY_SECONDS)
        if way in self.packet_ways.polylines:
            self.packet_ways.polylines = [w for w in self.packet_ways.polylines if w is not way]
            with contextlib.suppress(Exception):
                self.app.update_shown()

    def _toggle_rf(self, name: str, check) -> None:
        conf = self.engine.config
        setattr(conf, name, not getattr(conf, name))
        check.value = getattr(conf, name)
        if name == "map_packet_ways" and not conf.map_packet_ways:
            self.packet_ways.polylines = []
        self._rf_key = None
        self.app.save_config_soon()
        self.force()
        self.app.update_shown()

    def _spreading(self, zoom: float, lat: float) -> bool:
        """Markers spread apart (with a grey line to the real place): only when zoomed in, and when not switched
        off in the map's menu (then every marker is exactly where its station is, over each other)."""
        return bool(self.engine.config.map_spread) and spreads(zoom, lat)

    def overlapping(self, call: str | None) -> list[str | None]:
        """The stations whose markers lie over the tapped one's (it first, then the nearest); None is our own."""
        drawn = getattr(self, "_drawn", {})
        if call not in drawn:
            return [call]
        zoom = self._zoom
        x0, y0 = to_px(*drawn[call][0], zoom)
        reach = OVERLAP_PX * max(1.0, self.text_scale)
        near = []
        for other, ((lat, lon), _icon) in drawn.items():
            x, y = to_px(lat, lon, zoom)
            d = math.hypot(x - x0, y - y0)
            if d <= reach:
                near.append((d if other != call else -1.0, other))
        return [c for _d, c in sorted(near)]

    def _station_tapped(self, call: str | None) -> None:
        """A marker tapped: the station (our own: who hears us); markers over each other: a list to pick from."""
        def open_one(c: str | None) -> None:
            if c is None:
                open_hearing(self.app)
            else:
                self.app.show_station(c)

        calls = self.overlapping(call)
        if len(calls) < 2:
            open_one(call)
            return

        def pick(c: str | None):
            def go(_e) -> None:
                self.app.pop_dialog()
                open_one(c)
            return go

        me = self.engine.status()["callsign"] or self.t("my_position")

        drawn = self._drawn
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("map_here_title", n=len(calls))),
            content=ft.Column([
                ft.ListTile(leading=ft.Container(self._symbol(drawn[c][1], None), width=32), title=ft.Text(c or me, weight=ft.FontWeight.BOLD if c is None else None),
                            dense=True, on_click=pick(c))
                for c in calls], tight=True, scroll=ft.ScrollMode.AUTO, width=340),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.app.pop_dialog())],
        ))

    @staticmethod
    def _dot(lat: float, lon: float) -> fm.Marker:
        """Where a moved marker's station really is: a small grey dot at the end of its line."""
        return fm.Marker(coordinates=fm.MapLatitudeLongitude(lat, lon), width=10, height=10,
                         content=ft.Container(width=10, height=10, border_radius=5, bgcolor=LEADER_COLOR,
                                              border=ft.Border.all(1.5, ft.Colors.WHITE)))

    def _show_tak_net(self) -> None:
        """TAK users heard on the network (Settings › TAK): a dot in the team's (or affiliation's) colour."""
        from .tak import AFFILIATION_COLORS, TEAM_COLORS  # noqa: PLC0415

        now = time.time()
        hidden = "tak_net" in mapfilter.parse_sources(self.engine.config.hidden_sources)  # the filter's TAK source
        net_units = [] if hidden else [s for s in self.engine.tak_stations.values() if s.get("net")]
        key = tuple((s["uid"], s["lat"], s["lon"], s["received"], bool(s["stale"] and now > s["stale"])) for s in net_units)
        if key == self._tak_key:
            return
        self._tak_key = key
        markers = []
        for st in net_units:
            if st["stale"] and now - st["stale"] > 3600:
                continue  # gone for an hour: no longer shown
            color = TEAM_COLORS.get(st.get("team") or "", AFFILIATION_COLORS.get(
                st["type"].split("-")[1] if st["type"].count("-") else "", "#1E88E5"))
            old = bool(st["stale"] and now > st["stale"])
            dot = ft.Container(width=14, height=14, border_radius=3, bgcolor=color, opacity=0.45 if old else 1.0,
                               border=ft.Border.all(2, ft.Colors.BLACK))
            label = st["callsign"] + (f" · {st['team']}" if st.get("team") else "")
            markers.append(fm.Marker(
                coordinates=fm.MapLatitudeLongitude(st["lat"], st["lon"]), width=140, height=44,
                # content by name: Semantics' first positional argument is the tooltip (the marker drew grey)
                content=ft.Semantics(content=ft.Column([dot, map_label(label, bold=True, opacity=0.6 if old else 1.0)],
                                                       spacing=2, tight=True,
                                                       horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                     label=f"TAK {label}")))
        self.tak_net.markers = markers

    def refresh(self) -> None:
        self._centre_on_first_fix()
        self._show_weather()
        self._show_tak_net()
        if (self.app.current_key == self.key and not self._camera_busy
                and time.monotonic() - self._camera_asked > CAMERA_SECONDS):
            self._camera_asked = time.monotonic()
            self.app.page.run_task(self._ask_camera)
        now = time.time()
        heard = self.engine.station.heard
        conf = self.engine.config
        signature = (len(heard), next(reversed(heard), None),
                     heard[next(reversed(heard))]["count"] if heard else 0, self.engine.my_position(),
                     int(now // 60),  # as time goes: standing stations, old ones and the tags' colours change
                     int(now // DR_STEP_SECONDS) if self._dr_on else 0,  # where moving stations would be now
                     conf.aprsis_radius_km, conf.map_rf_km, conf.callsign, conf.symbol, conf.tracked_callsigns)
        if signature == self._signature or now - self._last_build < REBUILD_SECONDS:
            return
        self._signature = signature
        self._last_build = now
        here = self.engine.my_position()
        recent = int(conf.map_max_age_min or 0) * 60 or None
        quiet = int(conf.map_ghost_min or 0) * 60
        ghosts: set[str] = set()  # not heard for that long: drawn faded
        area = self._area
        limit = MAX_MARKERS_PHONE if self.app.mobile else MAX_MARKERS
        wanted = []
        trails = []
        trail_s = self._trail_min() * 60  # how far back the trails go (the trails button)
        shapes = []
        areas: list[dict] = []
        everywhere: list[tuple[float, float, str]] = []
        colors = self.app.trail_colors()  # chosen by hand; the others their own (trails.auto_color)
        always = self.app.trail_calls()  # tracked (their details: Track): their trails even with the trails off
        tracked = self.app.tracked()  # callsigns highlighted on the map (Settings): a blue tag
        estimates = []  # dead reckoning: (call, icon, colour, estimate)
        coloured = conf.map_tag_colors  # off: every tag white, as before
        fields = maptags.chosen(conf.map_tag_fields)  # what the tags say under the callsign (Station tags)
        for e in reversed(heard.values()):
            lat, lon = e.get("latitude"), e.get("longitude")
            if lat is None or lon is None:
                continue
            if not visible(self.app, e):
                continue
            by_internet = e.get("last_heard") != e.get("last_rf")
            if not conf.show_internet and by_internet:
                e = {**e, "last_heard": e.get("last_rf") or 0}  # the internet hidden: its age by radio only
            if recent and now - e["last_heard"] > recent:
                continue
            if not passes(e, conf, now, here):
                continue  # the filter: its source, its type, how far
            if self._search and self._search not in e["call"].upper():
                continue  # searching: only the stations whose callsign (or object name) has the text
            if e.get("shape") and conf.map_wx_shapes:
                shapes.append(e)
            if e.get("area"):
                areas.append(e)
            # the counter and the overview: everything the filters let onto the map, wherever the map looks
            everywhere.append((lat, lon, e["call"]))
            if len(wanted) >= limit or not area.contains(lat, lon):
                continue  # only what is around the part on screen is sent to the map (and at most `limit`)
            wanted.append((e["call"], lat, lon, self._icon(e.get("symbol_table"), e.get("symbol")),
                           station_color(self.app, e), bool(e.get("last_rf")),
                           "🆘 EMERGENCY" if emergency(e) else repeater.label(e) or maptags.line(e, fields, now),
                           None if not coloured else "tr" if e["call"].upper() in tracked and not emergency(e)
                           else heard_via(e, now),
                           self._course(e, now)))
            if quiet and now - e["last_heard"] > quiet and not emergency(e):
                ghosts.add(e["call"])  # an emergency never fades
            color = trails_mod.color_for(e["call"], colors)
            est = deadreckon.estimate(e, now) if conf.show_internet or not by_internet else None
            if est:  # the last position (heard by internet hidden: none) said it moves
                estimates.append((e["call"], wanted[-1][3], color, est))
            trail = station_trail(e, now, trail_s, conf.map_trails, always, colors, e["call"] in ghosts)
            if trail:
                trails.append(trail)
        wanted.sort()  # a steady order: the list changes only where stations come, go or move
        self._draw_shapes(shapes, self.engine.alerts_on_map(now) if conf.map_wx_shapes else [])
        self._draw_areas(areas)
        self._count_points = everywhere
        self._me_point = (*here, self.engine.status()["callsign"] or "") if here else None
        self._show_count()
        if conf.map_trails:  # our own trail too, from the GPS
            points = tuple((p[1], p[2]) for p in self.engine.my_track.get("track", ()) if now - p[0] <= trail_s)
            if len(points) >= 2:
                trails.append(("\x00me", points, TRAIL_COLOR))
        if here:
            wanted.append((self.engine.status()["callsign"] or self.t("my_position"), *here,
                           self._icon(conf.symbol[:1], conf.symbol[1:]), COLOR_ME, True, None, "me" if conf.map_tag_colors else None,
                           None, "me"))
        # stations whose markers would cover each other are spread in a circle, at this zoom
        self._layout_zoom = self._zoom
        me = len(wanted) - 1 if here else None  # our own station stays where it is
        # only from a scale of 500 m in: further out every marker is where its station is, over each other, no lines
        self._layout_spread = self._spreading(self._zoom, self.base.center[0])
        if self._layout_spread:
            shown = spread([(k[1], k[2]) for k in wanted], self._zoom, fixed=me,
                           sizes=[label_size(k[0], k[6], self.text_scale) for k in wanted], scale=self.text_scale)
        else:
            shown = [(k[1], k[2]) for k in wanted]
        cache, markers, leaders, dots = {}, [], [], []
        for key, (slat, slon) in zip(wanted, shown):
            moved = (slat, slon) != (key[1], key[2])
            ghost = len(key) == 9 and key[0] in ghosts  # our own never fades
            ckey = (key, round(slat, 7), round(slon, 7), ghost)
            marker = self._cache.get(ckey)
            if marker is None:
                call, _lat, _lon, icon, color, bold, freq, via, course = key[:9]
                click = ((lambda _e: self._station_tapped(None)) if len(key) > 9  # our own: who hears us
                         else (lambda _e, c=call: self._station_tapped(c)))
                marker = self._marker(slat, slon, call, icon, color, on_click=click, bold=bold, freq=freq, via=via,
                                      course=course, faded=ghost)
            if ckey in cache:
                continue  # the same station twice (cannot happen, but one marker twice breaks the map)
            cache[ckey] = marker
            markers.append(marker)
            if moved:  # a thin line to where the station really is, and a dot there
                # from the middle of the symbol's disc, not of the whole marker (disc and tag)
                x, y = to_px(slat, slon, self._zoom)
                dlat, dlon = from_px(x, y - DISC_ABOVE_PX, self._zoom)
                leaders.append(("leader", ((round(dlat, 7), round(dlon, 7)), (key[1], key[2]))))
                dkey = ("dot", key[1], key[2])
                if dkey not in cache:  # two stations at one place share one dot: never one marker twice
                    cache[dkey] = self._cache.get(dkey) or self._dot(key[1], key[2])
                    dots.append(cache[dkey])
        markers = markers + dots  # the dots on top: where a group really is must always show
        self._cache = cache
        # where each station's marker is drawn now: a tap on markers lying over each other offers them all
        self._drawn = {(key[0] if len(key) <= 9 else None): (pos, key[3]) for key, pos in zip(wanted, shown)}
        if [id(m) for m in markers] != [id(m) for m in self.markers.markers]:
            self.markers.markers = markers
        self._draw_trails(trails + leaders)
        self._draw_dr(estimates)
        self._draw_rf(here)
        self.update_nav()  # a followed station has moved, or we have

    def _draw_dr(self, estimates: list) -> None:
        """Dead reckoning, as Xastir draws it: a dotted line from the last position to a faded symbol where the
        station would be now, and a dashed arc through it that widens as time goes (how unsure the guess is)."""
        lines, ghosts = [], []
        for call, icon, color, est in estimates:
            (sx, sy), (ex, ey) = to_px(*est.start, self._zoom), to_px(*est.end, self._zoom)
            if math.hypot(ex - sx, ey - sy) < DR_MIN_PX:
                continue  # still under its own symbol at this zoom
            end = fm.MapLatitudeLongitude(*est.end)
            lines.append(fm.PolylineMarker(
                coordinates=[fm.MapLatitudeLongitude(*est.start), end], color=ft.Colors.with_opacity(0.85, color),
                stroke_width=2.5, stroke_pattern=fm.DottedStrokePattern(spacing_factor=2.0)))
            arc = est.arc()
            if len(arc) >= 2:
                lines.append(fm.PolylineMarker(
                    coordinates=[fm.MapLatitudeLongitude(lat, lon) for lat, lon in arc],
                    color=ft.Colors.with_opacity(0.6, color), stroke_width=1.5,
                    stroke_pattern=fm.DashedStrokePattern(segments=[6, 5])))
            # under the stations: it never takes a tap meant for a station's marker (its own is at the line's start);
            # pointing at it (a long press on a phone) says whose it is and how old
            ghosts.append(fm.Marker(coordinates=end, width=30, height=30, content=ft.Container(
                self._disc(icon), opacity=DR_OPACITY, tooltip=self.t("dr_tooltip", call=call,
                                                                     min=max(1, round(est.age / 60))))))
        self._dr_on = bool(estimates)
        self.dr_lines.polylines = lines
        self.dr_ghosts.markers = ghosts

    def _draw_trails(self, trails: list) -> None:
        """A thin line in the station's colour joining where it was (the marker shows where it is now), dashed
        and fainter for a faded station; unchanged ones are not sent again."""
        cache, lines = {}, []
        for key in sorted(set(trails)):  # one line object only once
            line = self._trail_cache.get(key)
            if line is None:
                kind, points = key[:2]
                if kind == "leader":
                    line = fm.PolylineMarker(coordinates=[fm.MapLatitudeLongitude(lat, lon) for lat, lon in points],
                                             color=LEADER_COLOR, stroke_width=1.5)
                else:
                    line = trail_line(points, key[2] if len(key) > 2 else TRAIL_COLOR, len(key) > 3 and key[3])
            cache[key] = line
            lines.append(line)
        self._trail_cache = cache
        if [id(x) for x in lines] != [id(x) for x in self.trails.polylines]:
            self.trails.polylines = lines

    async def _menu(self, e) -> None:
        lon = (e.coordinates.longitude + 180) % 360 - 180  # the map wraps around the world
        lat, lon = round(e.coordinates.latitude, 5), round(lon, 5)
        self._picked = (lat, lon)
        here = self.engine.my_position()
        from aprs_kiss_core.geotext import position_to_locator  # noqa: PLC0415

        loc = position_to_locator(lat, lon)
        mine = self.engine.objects.live()
        self.menu.items = [
            ft.PopupMenuItem(content=ft.Text(self.t("locator_is", loc=loc), weight=ft.FontWeight.BOLD),
                             icon=ft.Icons.GRID_ON, data="copy_loc"),
            ft.PopupMenuItem(),
            ft.PopupMenuItem(content=self.t("measure_from"), icon=ft.Icons.STRAIGHTEN, data="measure"),
            *([ft.PopupMenuItem(content=self.t("measure_from_me"), icon=ft.Icons.NEAR_ME, data="measure_me")]
              if here else []),
            ft.PopupMenuItem(content=self.t("nav_app"), icon=ft.Icons.EXPLORE, data="nav_app"),
            ft.PopupMenuItem(content=self.t("nav_here") if self.app.can_share else self.t("nav_web"),
                             icon=ft.Icons.NAVIGATION, data="navigate"),
            ft.PopupMenuItem(content=self.t("share_place"), icon=ft.Icons.SHARE, data="share"),
            ft.PopupMenuItem(content=self.t("pos_to_chat"), icon=ft.Icons.FORUM_OUTLINED, data="chat"),
            ft.PopupMenuItem(content=self.t("pos_to_message"), icon=ft.Icons.MAIL_OUTLINE, data="message"),
            ft.PopupMenuItem(content=self.t("loc_to_chat", loc=loc), icon=ft.Icons.FORUM_OUTLINED, data="loc_chat"),
            ft.PopupMenuItem(content=self.t("loc_to_message", loc=loc), icon=ft.Icons.MAIL_OUTLINE, data="loc_message"),
            ft.PopupMenuItem(content=self.t("set_my_position"), icon=ft.Icons.MY_LOCATION, data="me"),
            ft.PopupMenuItem(),
            ft.PopupMenuItem(content=self.t("obj_place_here"), icon=ft.Icons.ADD_LOCATION_ALT, data="object"),
            *[ft.PopupMenuItem(content=self.t("obj_move_here", name=o["name"]), icon=ft.Icons.OPEN_WITH,
                               data=("move", o["name"])) for o in sorted(mine, key=lambda o: o["name"])[:5]],
            # the list of our objects (also with none yet: its button left the map's bar)
            ft.PopupMenuItem(content=self.t("obj_mine_n", n=len(mine)) if mine else self.t("obj_mine"),
                             icon=ft.Icons.PLACE_OUTLINED, data="objects"),
            ft.PopupMenuItem(),
            ft.PopupMenuItem(content=self.t("copy_coordinates", lat=f"{lat:.5f}", lon=f"{lon:.5f}"),
                             icon=ft.Icons.CONTENT_COPY, data="copy"),
        ]
        self.menu.update()
        await self.menu.open(global_position=e.global_position, local_position=e.local_position)

    async def _menu_select(self, e) -> None:
        if not self._picked or e.item is None:
            return
        lat, lon = self._picked
        if e.item.data == "measure":
            self._measure = [(lat, lon)]  # the next tap on the map is the other end
            self._draw_measure()
        elif e.item.data == "measure_me":
            here = self.engine.my_position()
            if here:
                self._measure = [here, (lat, lon)]
                self._draw_measure()
        elif e.item.data == "me":
            await self.app.set_position(lat, lon)
        elif e.item.data == "object":
            objects_ui.open_editor(self.app, lat, lon)
        elif e.item.data == "objects":
            objects_ui.open_list(self.app, lat, lon)
        elif isinstance(e.item.data, tuple) and e.item.data[0] == "move":
            o = self.engine.objects.get(e.item.data[1])
            if o and await self.app.guard(self.engine.send_object(
                    o["name"], lat, lon, o["symbol"], o["comment"], mhz=o["mhz"], tone=o["tone"],
                    offset_khz=o["offset_khz"], via=o["via"], minutes=o["minutes"], area=o.get("area"))):
                self.app.toast(self.t("obj_moved", name=o["name"]))
        elif e.item.data == "nav_app":
            self.app.nav.place(lat, lon)
        elif e.item.data == "navigate":
            await self.app.navigate_to(lat, lon)
        elif e.item.data == "share":
            await self.app.share_place(lat, lon)
        elif e.item.data == "chat":
            await self.app.send_position_text(lat, lon, "chat")
        elif e.item.data in ("loc_chat", "loc_message"):
            await self.app.send_position_text(lat, lon, "chat" if e.item.data == "loc_chat" else "message", locator=True)
        elif e.item.data == "copy_loc":
            from aprs_kiss_core.geotext import position_to_locator  # noqa: PLC0415

            await ft.Clipboard().set(position_to_locator(lat, lon))
            self.app.toast(self.t("copied"))
        elif e.item.data == "message":
            await self.app.send_position_text(lat, lon, "message")
        elif e.item.data == "copy":
            await ft.Clipboard().set(f"{lat:.5f}, {lon:.5f}")
            self.app.toast(self.t("copied"))

    # ─── measuring a distance ─────────────────────────────────────────────

    def _draw_shapes(self, entries: list[dict], alerts: list[dict] = ()) -> None:
        """The areas of weather warnings and other multiline objects, and of the weather service's alerts (their
        counties and zones; under the objects): drawn again only when they changed."""
        key = (tuple((e["call"], e["last_heard"], e["shape"]["style"], tuple(map(tuple, e["shape"]["points"])))
                     for e in entries),
               tuple((a["from"], bln.key_of(a), a["alert"]["level"], a["alert"]["ends"], tuple(a["alert"]["areas"]))
                     for a in alerts),
               self.engine.config.alert_opacity)
        if key == self._wx_key:
            return
        if (len(entries), len(alerts)) != (len(self._wx_shapes), len(self._wx_alerts)):
            board = self.engine.weather_alerts()
            _LOGGER.info("Map: %d weather alerts drawn (%d on the board, areas %s, position %s), %d warning objects",
                         len(alerts), board, "loaded" if self.engine.nws_areas.loaded else "not loaded",
                         "known" if self.engine.my_position() else "not known", len(entries))
        self._wx_key = key
        self._wx_shapes = entries
        self._wx_alerts = list(alerts)
        fills, lines = [], []
        areas = self.engine.nws_areas
        fill = self.engine.config.alert_opacity / 100  # Settings › Weather alerts
        for a in alerts:
            color = ALERT_COLORS[a["alert"]["level"]]
            for code in a["alert"]["areas"]:
                for ring in areas.rings(code):
                    points = [fm.MapLatitudeLongitude(lat, lon) for lat, lon in ring]
                    fills.append(fm.PolygonMarker(coordinates=points, color=ft.Colors.with_opacity(fill, color),
                                                  border_stroke_width=0))
                    lines.append(fm.PolylineMarker(coordinates=points + points[:1], color=color, stroke_width=2))
        for e in entries:
            shape = e["shape"]
            color, pattern = SHAPE_COLORS.get(multiline.LINE_STYLES.get(shape["style"], ("red", ""))[0]), \
                multiline.LINE_STYLES.get(shape["style"], ("", "solid"))[1]
            points = [fm.MapLatitudeLongitude(lat, lon) for lat, lon in shape["points"]]
            if shape["closed"]:
                fills.append(fm.PolygonMarker(coordinates=points, color=ft.Colors.with_opacity(fill, color),
                                              border_stroke_width=0))
                points = points + points[:1]
            lines.append(fm.PolylineMarker(
                coordinates=points, color=color, stroke_width=3, border_color=ft.Colors.with_opacity(0.6, "#000000"),
                border_stroke_width=1,
                stroke_pattern=(fm.DashedStrokePattern(segments=[14, 8]) if pattern == "dashed"
                                else fm.DashedStrokePattern(segments=[14, 4, 4, 4]) if pattern == "double"
                                else fm.SolidStrokePattern())))
        self.wx_fill.polygons = fills
        self.wx_lines.polylines = lines

    def _draw_areas(self, entries: list[dict]) -> None:
        """Area objects in their colours: a filled one half see-through (it covers the map, APRS12c ch. 11), an open
        one its outline; a line's corridor faint either side. The one being made (a preview) dashed."""
        key = (tuple((e["call"], e["latitude"], e["longitude"], tuple(sorted(e["area"].items()))) for e in entries),
               repr(self._area_preview))
        if key == self._area_key:
            return
        self._area_key = key
        self._areas = entries
        fills, lines = [], []
        drawn = [(e["area"], e["latitude"], e["longitude"], False) for e in entries]
        if self._area_preview:
            drawn.append((*self._area_preview, True))
        for d, lat, lon, preview in drawn:
            a = area_mod.Area.from_dict(d)
            if a is None:
                continue
            g = area_mod.geometry(a, lat, lon)
            points = [fm.MapLatitudeLongitude(p[0], p[1]) for p in g["points"]]
            if g["corridor"]:
                fills.append(fm.PolygonMarker(
                    coordinates=[fm.MapLatitudeLongitude(p[0], p[1]) for p in g["corridor"]],
                    color=ft.Colors.with_opacity(0.2, g["color"]), border_stroke_width=1,
                    border_color=ft.Colors.with_opacity(0.5, g["color"])))
            if g["closed"]:
                if g["filled"]:
                    fills.append(fm.PolygonMarker(coordinates=points, color=ft.Colors.with_opacity(0.45, g["color"]),
                                                  border_stroke_width=0))
                points = points + points[:1]
            lines.append(fm.PolylineMarker(
                coordinates=points, color=g["color"], stroke_width=3,
                border_color=ft.Colors.with_opacity(0.5, "#ffffff" if g["color"] in DARK_AREA else "#000000"),
                border_stroke_width=1,
                stroke_pattern=fm.DashedStrokePattern(segments=[12, 6]) if preview else fm.SolidStrokePattern()))
        self.area_fill.polygons = fills
        self.area_lines.polylines = lines

    async def preview_object(self, e: dict) -> None:
        """One of ours before it is sent (My APRS objects › Preview on map): drawn as others will see it – its
        symbol and tag, with an amber ring round it, and an area's shape dashed – and the map moved round it."""
        lat, lon = e["latitude"], e["longitude"]
        ring = fm.Marker(coordinates=fm.MapLatitudeLongitude(lat, lon), width=FLASH_PX,
                         height=FLASH_PX + 2 * DISC_ABOVE_PX,
                         content=ft.Column([ft.Container(width=FLASH_PX, height=FLASH_PX, border_radius=FLASH_PX / 2,
                                                         border=ft.Border.all(3, PREVIEW_COLOR),
                                                         bgcolor=ft.Colors.with_opacity(0.15, PREVIEW_COLOR))],
                                           alignment=ft.MainAxisAlignment.START, spacing=0))
        icon = self._icon(e.get("symbol_table"), e.get("symbol"))
        self.preview_marks.markers = [ring, self._marker(lat, lon, e["call"], icon, station_color(self.app, e),
                                                         bold=True, freq=objects_ui.tag_line(self.app, e))]
        self.preview_area(e.get("area"), lat, lon)
        if e.get("area"):
            await self.fit_area(e["area"], lat, lon)
        else:
            await self.centre(lat, lon, max(self.base.zoom, 13))
        self.app.update_shown()

    def preview_object_off(self) -> None:
        if self.preview_marks.markers or self._area_preview:
            self.preview_marks.markers = []
            self.preview_area(None)

    def preview_area(self, area: dict | None, lat: float = 0.0, lon: float = 0.0) -> None:
        """An area object being made, drawn dashed until it is sent (None: no more)."""
        self._area_preview = (dict(area), lat, lon) if area else None
        self._draw_areas(self._areas)
        with contextlib.suppress(Exception):
            self.map.update()

    async def fit_area(self, area: dict, lat: float, lon: float) -> None:
        """The map round an area (its preview)."""
        a = area_mod.Area.from_dict(area)
        if a is None:
            return
        g = area_mod.geometry(a, lat, lon)
        await self._fit_points(list(g["corridor"] or []) + list(g["points"]) + [(lat, lon)])

    def _area_at(self, lat: float, lon: float) -> list[tuple[float, dict]]:
        """The area objects the place is in (or a tap near a line): (their size, the entry)."""
        zoom = self._view_at[2] if getattr(self, "_view_at", None) else self._zoom
        tolerance = 14 * 360 / (256 * 2 ** zoom)  # some 14 pixels
        hits = []
        for e in self._areas:
            a = area_mod.Area.from_dict(e.get("area"))
            if a and area_mod.contains(a, e["latitude"], e["longitude"], lat, lon, tolerance):
                hits.append((a.dlat * a.dlon or 1e-9, {"area_of": e}))
        return hits

    def _show_area(self, e: dict) -> None:
        """An area object: its name, shape, colour and size, whose it is, its comment."""
        t = self.t
        a = area_mod.Area.from_dict(e["area"])
        if a is None:
            return
        lines = [ft.Text(objects_ui.area_text(t, a, e["latitude"]), weight=ft.FontWeight.BOLD)]
        if e.get("comment"):
            lines.append(ft.Text(e["comment"], selectable=True))
        if e.get("object_of"):
            lines.append(ft.Text(t("wx_shape_from", call=e["object_of"], ago=clock(e["last_heard"])), size=12,
                                 color=ft.Colors.ON_SURFACE_VARIANT))

        def station(_e) -> None:
            self.app.pop_dialog()
            self.app.show_station(e["call"])
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(objects_ui.AREA_ICONS.get(a.shape, ft.Icons.CROP_SQUARE), color=a.hex),
                          ft.Text(e["call"])], spacing=8),
            content=ft.Column(lines, tight=True, spacing=6, width=420),
            actions=[ft.TextButton(t("wx_shape_station"), on_click=station),
                     ft.TextButton(t("close"), on_click=lambda _e: self.app.pop_dialog())]))

    def _shape_at(self, lat: float, lon: float) -> dict | None:
        """The smallest drawn area the place is in (warnings overlap: the most local one). An object's entry, or
        a weather service alert as {"alert": its board entry}."""
        def size(points):
            lats = [p[0] for p in points]
            lons = [p[1] for p in points]
            return (max(lats) - min(lats)) * (max(lons) - min(lons))
        hits = [(size(e["shape"]["points"]), e) for e in self._wx_shapes if e["shape"]["closed"]
                and multiline.contains([tuple(p) for p in e["shape"]["points"]], lat, lon)]
        for a in self._wx_alerts:
            for code in a["alert"]["areas"]:
                hits += [(size(ring), {"alert": a}) for ring in self.engine.nws_areas.rings(code)
                         if multiline.contains(ring, lat, lon)]
        hits += self._area_at(lat, lon)
        return min(hits, key=lambda hit: hit[0])[1] if hits else None

    def _show_alert(self, e: dict) -> None:
        """A weather service alert: what, until when, where (the areas by name), from whom, its text."""
        t, alert, areas = self.t, e["alert"], self.engine.nws_areas
        names = [f"{areas.name(code) or code} ({code})" for code in alert["areas"]]
        lines = [ft.Text(", ".join(names), selectable=True)]
        if alert.get("ends") and not alert.get("guessed"):  # no end time sent: a day, not said
            lines.append(ft.Text(t("bln_until", when=units.current.time_text(alert["ends"])),
                                 weight=ft.FontWeight.BOLD))
        lines += [ft.Text(t("wx_shape_from", call=e["from"], ago=clock(e["time"])), size=12,
                          color=ft.Colors.ON_SURFACE_VARIANT),
                  ft.Text(f"{e['addressee']}: {e['text']}", size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                          selectable=True)]
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.WARNING_AMBER, color=ALERT_COLORS.get(alert["level"])),
                          ft.Text(nwsalert.kind_text(alert["kind"]) or e["addressee"], expand=True)], spacing=8),
            content=ft.Column(lines, tight=True, spacing=6, width=420),
            actions=[ft.TextButton(t("close"), on_click=lambda _e: self.app.pop_dialog())]))

    def _show_shape(self, e: dict) -> None:
        t = self.t
        lines = [ft.Text(e.get("comment") or e["call"], weight=ft.FontWeight.BOLD, selectable=True)]
        if e.get("object_of"):
            lines.append(ft.Text(t("wx_shape_from", call=e["object_of"], ago=clock(e["last_heard"])), size=12,
                                 color=ft.Colors.ON_SURFACE_VARIANT))

        def station(_e) -> None:
            self.app.pop_dialog()
            self.app.show_station(e["call"])
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.WARNING_AMBER, color=SHAPE_COLORS.get(
                multiline.LINE_STYLES.get(e["shape"]["style"], ("red", ""))[0])), ft.Text(e["call"])], spacing=8),
            content=ft.Column(lines, tight=True, spacing=6, width=420),
            actions=[ft.TextButton(t("wx_shape_station"), on_click=station),
                     ft.TextButton(t("close"), on_click=lambda _e: self.app.pop_dialog())]))

    _route_hits: list = []
    ROUTE_TAP_PX = 14  # a tap this near a route's line (on the screen) opens the route's box

    def _route_at(self, lat: float, lon: float) -> tuple[str, int] | None:
        """The route (file id, line number) whose line is nearest the tapped point, within ROUTE_TAP_PX."""
        if not self._route_hits:
            return None
        scale = 2 ** (self._view_at[2] if getattr(self, "_view_at", None) else self._zoom)
        x, y = to_px(lat, lon, 0)
        best, found = (self.ROUTE_TAP_PX / scale) ** 2, None
        for rid, n, pts in self._route_hits:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                dx, dy = bx - ax, by - ay
                k = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1e-18)))
                d = (ax + k * dx - x) ** 2 + (ay + k * dy - y) ** 2
                if d < best:
                    best, found = d, (rid, n)
        return found

    def _tap(self, e) -> None:
        """While measuring: a tap puts (or moves) the far end there. Otherwise a tap into a warning's area says
        what it is."""
        if getattr(e, "coordinates", None) is None:
            return
        if not self._measure:
            route = self._route_at(e.coordinates.latitude, (e.coordinates.longitude + 180) % 360 - 180)
            if route:
                nav_ui.route_dialog(self.app, *route)
                return
            hit = self._shape_at(e.coordinates.latitude, (e.coordinates.longitude + 180) % 360 - 180)
            if hit:
                if "alert" in hit:
                    self._show_alert(hit["alert"])
                elif "area_of" in hit:
                    self._show_area(hit["area_of"])
                else:
                    self._show_shape(hit)
            return
        lon = (e.coordinates.longitude + 180) % 360 - 180
        self._measure = [self._measure[0], (e.coordinates.latitude, lon)]
        self._draw_measure()

    def packet_route(self, call: str) -> list[dict]:
        entry = self.engine.station.heard.get(call) or {}
        return pktroute.route(entry, self.engine.station.heard, self.engine.my_position(), str(self.engine.me))

    async def show_path(self, call: str) -> None:
        """The way the station's last packet came: a line through the stations we know the place of, each named,
        and the whole way in words below (with those not on the map too); the map fitted round it."""
        hops = self.packet_route(call)
        known = [h for h in hops if h["lat"] is not None and h["lon"] is not None]
        if len(known) < 2:
            return
        self.path_line.polylines = [fm.PolylineMarker(
            coordinates=[fm.MapLatitudeLongitude(h["lat"], h["lon"]) for h in known],
            color=PATH_COLOR, stroke_width=4, border_color=ft.Colors.WHITE, border_stroke_width=1.5)]
        # a dot at each digipeater and iGate on the way (its own tag on the map names it)
        self.path_pins.markers = [self._pin(h["lat"], h["lon"], PATH_COLOR) for h in known
                                  if h["kind"] in ("digi", "igate")]
        km = sum(distance_km(a["lat"], a["lon"], b["lat"], b["lon"]) for a, b in zip(known, known[1:]))
        names = [h["call"] if h["lat"] is not None else f"({h['call']})" for h in hops]
        self.path_text.value = " → ".join(names) + f" · {distance_text(km)}"
        self.path_box.visible = True
        await self._fit_points([(h["lat"], h["lon"]) for h in known])

    def _path_clear(self, _e=None) -> None:
        self.path_line.polylines = []
        self.path_pins.markers = []
        self.path_box.visible = False
        self.app.update_shown()

    async def _fit_points(self, points: list[tuple[float, float]]) -> None:
        """All the points in view, clear of the tool bar at the top and the box at the bottom."""
        w, h = self._map_size or (800, 600)
        top, bottom, side = 130, 150, 60
        room_w, room_h = max(60.0, w - 2 * side), max(60.0, h - top - bottom)
        px = [to_px(lat, lon, 0) for lat, lon in points]
        x1, x2 = min(x for x, _y in px), max(x for x, _y in px)
        y1, y2 = min(y for _x, y in px), max(y for _x, y in px)
        span_w, span_h = max(x2 - x1, 1e-9), max(y2 - y1, 1e-9)
        zoom = max(3.0, min(15.0, math.log2(min(room_w / span_w, room_h / span_h))))
        cx, cy = (x1 + x2) / 2 * 2 ** zoom, (y1 + y2) / 2 * 2 ** zoom + (bottom - top) / 2
        await self.centre(*from_px(cx, cy, zoom), zoom)

    def _measure_clear(self, _e=None) -> None:
        self._measure = []
        self._draw_measure()

    async def show_here(self, lat: float, lon: float, zoom: float | None = None) -> None:
        """"Show on map": the map centred on the place, and a red ring blinking round it a few times, so that
        among many symbols it is clear which one is meant."""
        await self.centre(lat, lon, zoom if zoom is not None else max(self.base.zoom, 13))
        self.app.page.run_task(self._blink, lat, lon)

    async def _blink(self, lat: float, lon: float) -> None:
        self._flash_run += 1
        run = self._flash_run  # a newer "Show on map" takes over
        # round the symbol's disc, which sits DISC_ABOVE_PX over the station's point: the box twice that taller,
        # the ring at its top (the box's middle is the point; counter-rotated, "above" stays up on a turned map)
        ring = fm.Marker(coordinates=fm.MapLatitudeLongitude(lat, lon), width=FLASH_PX,
                         height=FLASH_PX + 2 * DISC_ABOVE_PX,
                         content=ft.Column([ft.Container(width=FLASH_PX, height=FLASH_PX, border_radius=FLASH_PX / 2,
                                                         border=ft.Border.all(4, FLASH_COLOR),
                                                         bgcolor=ft.Colors.with_opacity(0.12, FLASH_COLOR))],
                                           alignment=ft.MainAxisAlignment.START, spacing=0))
        await asyncio.sleep(0.4)  # the map has moved there
        for _ in range(FLASH_TIMES):
            if run != self._flash_run or self.app._closing or self not in self.app.views:
                return
            self.flash.markers = [ring]
            self.app.update_shown()
            await asyncio.sleep(FLASH_ON)
            if run != self._flash_run or self.app._closing or self not in self.app.views:
                return
            self.flash.markers = []
            self.app.update_shown()
            await asyncio.sleep(FLASH_OFF)

    async def show_point(self, lat: float, lon: float, label: str = "") -> None:
        """A position from a message or the chat: a red pin there, the map centred on it."""
        self.points.markers = [fm.Marker(
            # above the point: the tip of the pin is where the position is
            coordinates=fm.MapLatitudeLongitude(lat, lon), width=180, height=58, alignment=ft.Alignment.TOP_CENTER,
            content=ft.Column([
                map_label(label, None, True) if label else ft.Container(),
                ft.Icon(ft.Icons.LOCATION_ON, size=36, color="#C62828"),
            ], spacing=0, alignment=ft.MainAxisAlignment.END, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )]
        await self.centre(lat, lon, max(self.base.zoom, 13))

    @staticmethod
    def _pin(lat: float, lon: float, color) -> fm.Marker:
        return fm.Marker(coordinates=fm.MapLatitudeLongitude(lat, lon), width=14, height=14,
                         content=ft.Container(width=14, height=14, border_radius=7, bgcolor=color,
                                              border=ft.Border.all(2, ft.Colors.WHITE)))

    def _draw_measure(self) -> None:
        points = self._measure
        self.measure_pins.markers = [self._pin(*points[0], MEASURE_COLOR)] if points else []
        self.measure_line.polylines = []
        if len(points) == 2:
            (lat1, lon1), (lat2, lon2) = points
            self.measure_pins.markers.append(self._pin(lat2, lon2, MEASURE_COLOR))
            self.measure_line.polylines = [fm.PolylineMarker(
                coordinates=[fm.MapLatitudeLongitude(lat1, lon1), fm.MapLatitudeLongitude(lat2, lon2)],
                color=MEASURE_COLOR, stroke_width=3,
                stroke_pattern=fm.DashedStrokePattern(segments=[12, 8]))]
            km = distance_km(lat1, lon1, lat2, lon2)
            self.measure_text.value = f"{distance_text(km)} · {bearing_deg(lat1, lon1, lat2, lon2):.0f}°"
        elif points:
            self.measure_text.value = self.t("measure_hint")
        self.measure_box.visible = bool(points)
        self.app.update_shown()

    # ─── searching the map ─────

    SEARCH_MIN = 3  # characters before the map is filtered

    def _search_open(self, _e=None) -> None:
        if self.search_box.visible:
            self.search_field.focus()
            return
        self._search_from = self._view_at  # where the map goes back when the search closes
        self.search_field.value, self.search_found.value = "", ""
        self.search_box.visible = True
        self.search_btn.selected = True
        self.app.update_shown()
        self.search_field.focus()

    def can_back(self) -> bool:
        return self.search_box.visible  # the back gesture closes the search (a tap elsewhere does not)

    def go_back(self) -> None:
        self.app.page.run_task(self._search_close)

    async def _search_close(self, _e=None) -> None:
        self.search_box.visible = False
        self.search_btn.selected = False
        back, self._search_from = self._search_from, None
        self._set_search("")
        if back:
            await self.centre(*back)
        self.app.update_shown()

    def _set_search(self, text: str) -> None:
        if text == self._search:
            return
        self._search = text
        self._signature, self._last_build = None, 0.0  # built again at once, filtered
        self.refresh()

    async def _search_changed(self, _e=None) -> None:
        text = "".join((self.search_field.value or "").upper().split())
        if len(text) < self.SEARCH_MIN:
            self.search_found.value = ""
            self._set_search("")
            self.app.update_shown()
            return
        self._set_search(text)
        me = self._me_point  # our own station is searched too (it is on the map, always)
        found = [(lat, lon) for lat, lon, call in [*self._count_points, *([me] if me else [])]
                 if text in call.upper()]
        self.search_found.value = self.t("map_search_found", n=len(found)) if found else self.t("map_search_none")
        self.app.update_shown()
        if found:
            await self._show_found(found)

    async def _show_found(self, points: list[tuple[float, float]]) -> None:
        """All the stations found in view: where they fit at the present zoom, the zoom stays and the map only
        moves (if it has to); otherwise it zooms out just enough."""
        lat, lon, zoom = self._view_at
        south, west, north, east = self._bounds(0.9)
        if all(south <= p[0] <= north and west <= p[1] <= east for p in points):
            return  # all on screen already
        w, h = self._map_size or (800, 600)
        px = [to_px(a, b, zoom) for a, b in points]
        span_w = max(x for x, _y in px) - min(x for x, _y in px)
        span_h = max(y for _x, y in px) - min(y for _x, y in px)
        if span_w <= (w - 120) and span_h <= (h - 280):  # they fit at this zoom: only moved to their middle
            cx = (max(x for x, _y in px) + min(x for x, _y in px)) / 2
            cy = (max(y for _x, y in px) + min(y for _x, y in px)) / 2
            await self.centre(*from_px(cx, cy, zoom), zoom)
        else:
            await self._fit_points(points)

    async def centre(self, lat: float, lon: float, zoom: float = 12) -> None:
        self._look(lat, lon, zoom)  # the offline map and the stations there first, then the move
        await map_call(self.map.center_on(fm.MapLatitudeLongitude(lat, lon), zoom))

    # ─── following us while the tracker runs, as in a navigation ─────

    def following(self) -> bool:
        return bool(self.engine.config.tracker_on and self.engine.gps_fix())

    async def _follow(self) -> None:
        """While the tracker runs, we stay in the middle of the map at FOLLOW_ZOOM. Moved or zoomed by
        hand, the map stays so for FOLLOW_IDLE_SECONDS after the last touch, then comes back."""
        following = self.following()
        if self.me_btn.icon_color != (ft.Colors.PRIMARY if following else None):
            self.me_btn.icon_color = ft.Colors.PRIMARY if following else None
            self.me_btn.tooltip = self.t("map_following" if following else "centre_me")
            self.me_btn.update()
        now = time.monotonic()
        paused = self._follow_paused
        left = FOLLOW_IDLE_SECONDS - (now - self._touched)
        back = following and (paused or left >= 0.5) and self._camera_seen is not None
        if not following:
            self._follow_paused = paused = False  # the tracker off: the next time it starts counting again
        if back:
            text = self.t("follow_back")  # the time left is the ring running out, not a number
            ring = 1.0 if paused else max(0.0, min(1.0, left / FOLLOW_IDLE_SECONDS))
            icon = ft.Icons.PLAY_ARROW if paused else ft.Icons.PAUSE
        else:
            text, ring, icon = self.back_text.value, self.back_ring.value, self.back_pause.icon
        if (back != self.back_btn.visible or text != self.back_text.value or ring != self.back_ring.value
                or icon != self.back_pause.icon):
            self.back_btn.visible, self.back_text.value, self.back_ring.value = back, text, ring
            self.back_pause.icon = icon
            self.pause_btn.tooltip = self.t("follow_resume_tip" if paused else "follow_pause_tip")
            self.back_btn.update()
        if paused or self.search_box.visible:
            return  # paused: never back by itself, until play (or Back to me) is tapped; nor while searching
        if not following or self._camera_seen is None or self.nav_fitting():
            return  # navigating with both in view: the map follows us and the goal (_fit_nav)
        if left > 0 or now - self._followed < FOLLOW_OWN_MOVE_SECONDS:
            return
        fix = self.engine.gps_fix()
        if fix is None:
            return
        lat, lon, zoom, rot = self._camera_seen
        mx, my = to_px(fix.latitude, fix.longitude, FOLLOW_ZOOM)
        cx, cy = to_px(lat, lon, FOLLOW_ZOOM)
        turn = None  # the map's rotation wanted: where we go up (moving), else as it was last
        if self.engine.config.map_heading_up:
            if fix.course is not None and (fix.speed_kmh or 0) >= HEADING_MIN_KMH:
                self._heading = -fix.course % 360
            if self._heading is not None and abs((self._heading - rot + 180) % 360 - 180) >= HEADING_STEP_DEG:
                turn = self._heading
        if turn is None and abs(zoom - FOLLOW_ZOOM) < 0.05 and math.hypot(mx - cx, my - cy) < FOLLOW_SLACK_PX:
            return  # already there
        self._followed = time.monotonic()
        new_lon = (fix.longitude + 180) % 360 - 180
        if turn is None:
            await self.centre(fix.latitude, fix.longitude, FOLLOW_ZOOM)
            self._camera_seen = (round(fix.latitude, 6), round(new_lon, 6), round(float(FOLLOW_ZOOM), 3), round(rot, 1))
            return
        self._look(fix.latitude, fix.longitude, FOLLOW_ZOOM)
        await map_call(self.map.move_to(fm.MapLatitudeLongitude(fix.latitude, fix.longitude), FOLLOW_ZOOM, turn))
        self._camera_seen = (round(fix.latitude, 6), round(new_lon, 6), round(float(FOLLOW_ZOOM), 3), round(turn, 1))  # the arrows of moving stations turn with the map
        if self.engine.config.map_course_arrow:
            self._signature = None
        if self.controls.rotated(turn):
            self.controls.needle.update()

    async def _compass(self) -> None:
        """The compass button: north up ↔ where we go up (while the tracker runs). A map turned by hand comes
        back north up first."""
        conf = self.engine.config
        turned = abs((self._map_rotation() + 180) % 360 - 180) > 1
        if conf.map_heading_up or turned:
            conf.map_heading_up = False
            self._heading = None
            await map_call(self.map.reset_rotation())
            self._camera_seen = (*self._camera_seen[:3], 0.0) if self._camera_seen else None
            self.app.toast(self.t("map_north_up_on"))
        else:
            conf.map_heading_up = True
            self._touched = self._followed = 0.0  # turn at once
            fix = self.engine.gps_fix()
            if fix and fix.course is not None and (fix.speed_kmh or 0) >= HEADING_MIN_KMH:
                self._heading = -fix.course % 360
            self.app.toast(self.t("map_heading_on"))
        self.app.save_config_soon()
        self.controls.mode(conf.map_heading_up)
        self.controls.rotated(self._map_rotation())
        self._signature = None
        self.app.update_shown()
        await self._follow()

    async def _pause_follow(self, _e) -> None:
        """The pause at the end of Back to me: the map stays where it was moved to, the countdown stopped;
        tapped again (play), the countdown starts from the full time."""
        self._follow_paused = not self._follow_paused
        if not self._follow_paused:
            self._touched = time.monotonic()
        await self._follow()

    async def _centre_me(self, _e) -> None:
        here = self.engine.my_position()
        self._follow_paused = False
        if here and self.following():
            self._touched = 0.0  # following again at once, at the usual zoom
            self._followed = 0.0
            self._camera_seen = self._camera_seen or (*here, -1.0, 0.0)  # not asked yet: move anyway
            await self._follow()
        elif here:
            await self.centre(*here, max(self.base.zoom, 11))
        else:
            self.app.toast(self.t("no_position"))


class MapControls:
    """Small buttons in the map's corner: zoom in, zoom out, and a compass that turns the map north up.

    The needle points where north is when the map has been turned (two fingers on a phone); a tap on it
    turns the map back.
    """

    SIZE = 34

    def __init__(self, map_: fm.Map, t, after, on_compass=None, heading_up: bool = False) -> None:
        self.map, self.after, self.t, self.on_compass = map_, after, t, on_compass
        self.needle = ft.Icon(ft.Icons.NAVIGATION, size=18, color=ft.Colors.RED_400, rotate=ft.Rotate(0))
        self.compass = self._button(self.needle, t("north_up"), self._north)
        column = ft.Column([
            self._button(ft.Icon(ft.Icons.ADD, size=20), t("zoom_in"), self._zoom_in),
            self._button(ft.Icon(ft.Icons.REMOVE, size=20), t("zoom_out"), self._zoom_out),
            self.compass,
        ], spacing=0, tight=True)
        self.control = ft.Container(column, bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.SURFACE),
                                    border_radius=theme.RADIUS, right=8, bottom=22)
        self.mode(heading_up)

    def mode(self, heading_up: bool) -> None:
        """The compass shows which way the map is kept: tinted while where we go is up."""
        self.compass.bgcolor = ft.Colors.with_opacity(0.3, ft.Colors.PRIMARY) if heading_up else None
        self.compass.tooltip = self.t("map_heading_tip" if heading_up else "map_north_tip")

    def _button(self, content: ft.Control, tooltip: str, on_click) -> ft.Container:
        return ft.Container(content, width=self.SIZE, height=self.SIZE, alignment=ft.Alignment.CENTER,
                            border_radius=theme.RADIUS, tooltip=tooltip, on_click=on_click, ink=True)

    async def _zoom_in(self, _e) -> None:
        await map_call(self.map.zoom_in())
        self.after()

    async def _zoom_out(self, _e) -> None:
        await map_call(self.map.zoom_out())
        self.after()

    async def _north(self, _e) -> None:
        if self.on_compass:
            await self.on_compass()
            return
        await map_call(self.map.reset_rotation())
        self.rotated(0)
        self.needle.update()
        self.after()

    def rotated(self, degrees: float | None) -> bool:
        """Turn the needle with the map; True when it moved."""
        angle = math.radians(degrees or 0)
        if abs(angle - self.needle.rotate.angle) < 0.01:
            return False
        self.needle.rotate = ft.Rotate(angle)
        return True
