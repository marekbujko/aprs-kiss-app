"""Navigation in the app and routes on the map.

The target (Settings' nav_target, JSON) is a place, a station (it moves: its last position), an imported route or
where a station went (its trail). The map shows the bar (arrow, distance, what is left) and the line to the goal;
this keeps the target, works out the status at each GPS fix and says when we arrive or leave the way.
The Routes window imports GPX/KML/KMZ files, shows or hides them, follows one, and saves our own way as GPX.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

import flet as ft

from aprs_kiss_core import navigate, routes, units
from aprs_kiss_core.config import data_dir

if TYPE_CHECKING:
    from .app import App

_LOGGER = logging.getLogger(__name__)


def distance(metres: float) -> str:
    return units.current.distance_text(metres / 1000)


def eta_text(seconds: float | None) -> str:
    if seconds is None:
        return ""
    minutes = max(1, round(seconds / 60))
    return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60:02d} min"


class Nav:
    def __init__(self, app: App) -> None:
        self.app = app
        self.navigator = navigate.Navigator()
        self._library: routes.Library | None = None
        self._way: tuple[Any, navigate.Way] | None = None  # (what it was made of, the way)

    # ─── the routes kept ─────

    @property
    def library(self) -> routes.Library:
        if self._library is None:
            self._library = routes.Library(Path(getattr(self.app, "folder", None) or data_dir()) / "routes")
        return self._library

    # ─── the target ─────

    @property
    def target(self) -> dict | None:
        try:
            t = json.loads(self.app.engine.config.nav_target or "null")
        except ValueError:
            return None
        return t if isinstance(t, dict) and t.get("kind") else None

    def start(self, target: dict) -> None:
        self.app.engine.config.nav_target = json.dumps(target, ensure_ascii=False)
        self.app.save_config_soon()
        self.navigator.reset()
        self._way = None
        self.app.select("map")
        self.app.view("map").nav_changed()

    def stop(self) -> None:
        self.app.engine.config.nav_target = ""
        self.app.save_config_soon()
        self._way = None
        if self.app.has_view("map"):
            self.app.view("map").nav_changed()

    def place(self, lat: float, lon: float, name: str = "") -> None:
        self.start({"kind": "place", "lat": lat, "lon": lon, "name": name})

    def station(self, call: str) -> None:
        self.start({"kind": "station", "call": call})

    def route(self, rid: str, reverse: bool = False, line: int | None = None) -> None:
        """Follow a file's route (line); without one, all its lines joined (as saved before routes had their own)."""
        target = {"kind": "route", "id": rid, "reverse": reverse}
        if line is not None:
            target["line"] = line
        self.start(target)

    def _line(self, route: routes.Route) -> int | None:
        """The followed line of the route, when one is chosen and is in the file."""
        n = (self.target or {}).get("line")
        return n if isinstance(n, int) and 0 <= n < len(route.lines) else None

    def trail(self, call: str) -> None:
        self.start({"kind": "trail", "call": call})

    def name(self) -> str:
        t = self.target or {}
        if t.get("kind") == "route":
            item = self.library.get(t.get("id", ""))
            route = self.library.route(t.get("id", "")) if item else None
            n = self._line(route) if route else None
            if n is not None and len(route.lines) > 1:
                return route.line_name(n) or f"{item['name']} ({n + 1})"
            return item["name"] if item else "?"
        if t.get("kind") in ("station", "trail"):
            return t.get("call", "")
        return t.get("name") or f"{t.get('lat', 0):.5f}, {t.get('lon', 0):.5f}"

    def goal(self) -> tuple[str, Any] | None:
        """("place", (lat, lon)) or ("way", Way); None when it is not known (a station not heard with a position)."""
        t = self.target
        if not t:
            return None
        kind = t["kind"]
        if kind == "place":
            return "place", (t["lat"], t["lon"])
        heard = self.app.engine.station.heard.get(t.get("call", "")) if kind in ("station", "trail") else None
        if kind == "station":
            if heard and heard.get("latitude") is not None:
                return "place", (heard["latitude"], heard["longitude"])
            return None
        if kind == "trail":
            points = [(p[1], p[2]) for p in (heard or {}).get("track", ())]
            if heard and heard.get("latitude") is not None and (not points or points[-1] != (heard["latitude"], heard["longitude"])):
                points.append((heard["latitude"], heard["longitude"]))
            key = ("trail", tuple(points))
        else:  # a route
            route = self.library.route(t.get("id", ""))
            if not route:
                return None
            n = self._line(route)
            points = list(route.lines[n]) if n is not None else route.joined()
            if t.get("reverse"):
                points = points[::-1]
            key = ("route", t.get("id"), n, bool(t.get("reverse")))
        if len(points) < 2:
            return ("place", points[0]) if points else None
        if not self._way or self._way[0] != key:
            self._way = (key, navigate.Way(points))
        return "way", self._way[1]

    def status(self) -> tuple[navigate.Status | None, tuple[float, float] | None]:
        """Where to go now, and where we are; (None, here) when the goal is not known, (None, None) without us."""
        here = self.app.engine.my_position()
        goal = self.goal()
        if not here or not goal:
            return None, here
        fix = self.app.engine.gps_fix()
        course = fix.course if fix else None
        speed = fix.speed_kmh if fix else None
        if goal[0] == "place":
            return self.navigator.to_place(here, goal[1], course, speed), here
        return self.navigator.on_way(here, goal[1], course, speed), here

    def announce(self, status: navigate.Status) -> None:
        """Arrived, off the way, back on it, its end: a sound and a line."""
        if not status.event:
            return
        t = self.app.t
        text = {"arrived": t("nav_arrived", name=self.name()), "end": t("nav_end", name=self.name()),
                "off": t("nav_off_alert", d=distance(status.off or 0)), "back": t("nav_back")}[status.event]
        self.app.sounds.play("meet", force=True)
        self.app.toast(text, error=status.event == "off", seconds=6)
        if self.app._away():  # noqa: SLF001 – nobody looking: the system's notification too
            self.app._system_notify(t("nav_title"), text, nid=7)  # noqa: SLF001


# ─── the Routes window ─────

MAX_LISTED_POINTS = 1000  # waypoints listed one by one in a file's Waypoints (all of them still switch together)


def _length(item: dict) -> str:
    bits = []
    if item.get("length_m"):
        bits.append(distance(item["length_m"]))
    if item.get("points"):
        bits.append(f"{item['points']} ⚑")
    return " · ".join(bits)


def routes_changed(app: App, source: object = None) -> None:
    """The kept routes changed (shown, order, colour, added, deleted): the map and the other list follow
    (the Routes window and Settings each have one; `source` is the one that changed, already up to date)."""
    if app.has_view("map"):
        app.view("map").routes_changed()
    for refresh in list(getattr(app.nav, "tree_refresh", {}).values()):
        if refresh is not source:
            refresh()


async def import_routes(app: App) -> bool:
    """GPX, KML and KMZ files picked and kept; True when one was added."""
    t = app.t
    try:
        # any file (a phone greys out .kmz and .gpx it has no type for); checked when read
        picked = await ft.FilePicker().pick_files(
            dialog_title=t("routes_import"), allow_multiple=True,
            with_data=bool(app.mobile or getattr(app.page, "web", False)))
    except Exception as err:  # noqa: BLE001 - no picker here
        _LOGGER.info("Routes import: %s", err)
        return False
    added = False
    for f in picked or []:
        try:
            raw = getattr(f, "bytes", None)
            if raw is not None:
                data = bytes(raw)
            elif f.path:
                data = await asyncio.to_thread(Path(f.path).read_bytes)
            else:
                continue
            item = app.nav.library.add(f.name, data)
            added = True
            app.toast(t("routes_added", name=item["name"]))
        except (OSError, routes.RouteError, TypeError) as err:
            app.toast(t("routes_bad", name=f.name, error=str(err)), error=True, seconds=8)
    if added:
        routes_changed(app)
    return added


def color_menu(app: App, color: str, pick) -> ft.Control:
    """A colour dot; tapped, the palette: `pick(colour)`."""
    return ft.PopupMenuButton(
        content=ft.Container(width=20, height=20, border_radius=10, bgcolor=color),
        tooltip=app.t("trail_color"),
        items=[ft.PopupMenuItem(content=ft.Container(width=80, height=18, border_radius=9, bgcolor=c),
                                on_click=lambda _e, c=c: pick(c))
               for c in routes.COLORS])


EYES = {True: (ft.Icons.VISIBILITY, "routes_eye_on"), False: (ft.Icons.VISIBILITY_OFF, "routes_eye_off"),
        None: (ft.Icons.VISIBILITY, "routes_eye_some")}


def _eye(app: App, on_click) -> ft.IconButton:
    return ft.IconButton(ft.Icons.VISIBILITY, icon_size=20, on_click=on_click,
                         style=ft.ButtonStyle(padding=4), width=36, height=36)


def _set_eye(app: App, eye: ft.IconButton, state: bool | None) -> None:
    """Shown (an eye), hidden (crossed out) or partly (a faint eye): a tap shows all, or hides all."""
    icon, tip = EYES[state]
    eye.icon = icon
    eye.icon_color = {True: ft.Colors.PRIMARY, False: ft.Colors.ON_SURFACE_VARIANT,
                      None: ft.Colors.with_opacity(0.4, ft.Colors.PRIMARY)}[state]
    eye.tooltip = app.t(tip)


def file_key(app: App, rid: str) -> str | None:
    """The scroll key of a file's row in Settings › Routes and markers, as the list was last built (None: not
    there)."""
    return getattr(app.nav, "settings_keys", {}).get(rid)


async def file_settings(app: App, rid: str | None) -> None:
    """Settings › Routes and markers, with this file's row open and in view (from a route's or a waypoint's box)."""
    app.pop_dialog()
    app.select("settings")
    if app.current_key == "settings":  # not held back by unsaved changes elsewhere
        await app.view("settings").open_routes(rid)


def routes_tree(app: App, leave, settings: bool = False) -> tuple[ft.Control, object]:
    """The kept files, each folded: an eye for all of it, ⋮ (show on the map, delete); opened, its routes (lines)
    – each with an eye, its colour, ⋮ (follow, follow backwards, show on the map) – and its Waypoints, an eye for
    all of them and, opened, each one. The same in the Routes window and in Settings › Routes and markers; there
    the files are dragged by their handle to another place (the Routes window lists them so).
    `leave()` closes what the list is in before the map is shown. Returns the list and its fill()."""
    t = app.t
    nav = app.nav
    lib = nav.library
    rows = (ft.ReorderableListView(spacing=4, show_default_drag_handles=False, build_controls_on_demand=False)
            if settings else ft.Column(tight=True, spacing=0, scroll=ft.ScrollMode.AUTO))
    eyes: dict[str, dict] = {}  # a file's eyes: "all", "points" (Waypoints), "line" {n: eye}, "point" {n: eye}
    tiles: dict[str, ft.ExpansionTile] = {}  # each file's folding row (a route's or a waypoint's box opens one)
    keys: dict[str, str] = {}  # Settings: each file row's scroll key
    built = [0]  # how many times the list was built: a new key for each row each time (see fill)

    def sync(rid: str) -> None:
        """A file's eyes as the library has it now."""
        item, route, e = lib.get(rid), lib.route(rid), eyes.get(rid)
        if not item or not route or not e:
            return
        lines, points = (set(x) for x in lib.visible(item, route))
        _set_eye(app, e["all"], lib.state(rid))
        if e.get("points"):
            _set_eye(app, e["points"], lib.state(rid, "points"))
        for n, eye in e["line"].items():
            _set_eye(app, eye, n in lines)
        for n, eye in e["point"].items():
            _set_eye(app, eye, n in points)

    def changed(rid: str | None = None) -> None:
        if rid:
            sync(rid)
        routes_changed(app, fill)
        app.update_shown()

    def whole(rid: str, part: str):
        """An eye for several at once (the file, its waypoints): all of them shown, unless all are already."""
        def click(_e) -> None:
            on = lib.state(rid, part) is not True
            route = lib.route(rid)
            if part == "points" and route:
                lib.show(rid, on, points=list(range(len(route.points))))
            else:
                lib.show(rid, on)
            changed(rid)
        return click

    def one(rid: str, kind: str, n: int):
        def click(_e) -> None:
            item, route = lib.get(rid), lib.route(rid)
            if not item or not route:
                return
            shown = n in lib.visible(item, route)[0 if kind == "lines" else 1]
            lib.show(rid, not shown, **{kind: [n]})
            changed(rid)
        return click

    def follow(rid: str, n: int, reverse: bool) -> None:
        lib.show(rid, True, lines=[n])
        leave()
        nav.route(rid, reverse, line=n)

    def show(rid: str, n: int | None = None) -> None:
        """On the map: the file (all of it shown) or one of its routes (shown), the map centred on it."""
        route = lib.route(rid)
        if not route:
            return
        if n is None:
            lib.show(rid, True)
            pts = route.joined() or [(p[0], p[1]) for p in route.points]
        else:
            lib.show(rid, True, lines=[n])
            pts = route.lines[n]
        leave()
        routes_changed(app)
        if pts:
            lat = sum(p[0] for p in pts) / len(pts)
            lon = sum(p[1] for p in pts) / len(pts)
            app.select("map")
            app.page.run_task(app.view("map").centre, lat, lon, 12)

    def remove(item: dict) -> None:
        if (nav.target or {}).get("id") == item["id"]:
            nav.stop()
        lib.remove(item["id"])
        fill()
        changed()

    def recolor(rid: str, n: int, color: str, dot: ft.PopupMenuButton) -> None:
        lib.set_line_color(rid, n, color)
        dot.content.bgcolor = color
        changed()

    def line_row(item: dict, route: routes.Route, n: int) -> ft.Control:
        rid = item["id"]
        eyes[rid]["line"][n] = _eye(app, one(rid, "lines", n))
        name = route.line_name(n) or t("routes_line", n=n + 1)
        dot = color_menu(app, lib.line_color(item, n), lambda c: recolor(rid, n, c, dot))
        return ft.Row([
            eyes[rid]["line"][n], dot,
            ft.Column([ft.Text(name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                       ft.Text(distance(routes.line_length(route.lines[n])), size=12,
                               color=ft.Colors.ON_SURFACE_VARIANT)], spacing=0, tight=True, expand=True),
            ft.PopupMenuButton(icon=ft.Icons.MORE_VERT, items=[
                ft.PopupMenuItem(t("routes_follow"), icon=ft.Icons.NAVIGATION,
                                 on_click=lambda _e: follow(rid, n, False)),
                ft.PopupMenuItem(t("routes_reverse"), icon=ft.Icons.SWAP_VERT,
                                 on_click=lambda _e: follow(rid, n, True)),
                ft.PopupMenuItem(t("routes_show"), icon=ft.Icons.MAP, on_click=lambda _e: show(rid, n)),
            ]),
        ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    def waypoints(item: dict, route: routes.Route) -> ft.Control:
        """The file's waypoints under one row: its eye switches them all; opened, each one (listed when first
        opened)."""
        rid = item["id"]
        e = eyes[rid]
        e["points"] = _eye(app, whole(rid, "points"))
        tile = ft.ExpansionTile(
            title=ft.Text(t("routes_waypoints", n=len(route.points))), leading=e["points"], dense=True,
            controls_padding=ft.Padding.only(left=28), maintain_state=True, controls=[])

        def opened(_e) -> None:
            if tile.controls:
                return
            tile.controls = []
            for n, (lat, lon, name) in enumerate(route.points[:MAX_LISTED_POINTS]):
                e["point"][n] = _eye(app, one(rid, "points", n))
                tile.controls.append(ft.Row([e["point"][n], ft.Text(name or f"{lat:.5f}, {lon:.5f}", expand=True)],
                                            spacing=6))
            if len(route.points) > MAX_LISTED_POINTS:
                tile.controls.append(ft.Text(t("routes_more_points", n=len(route.points) - MAX_LISTED_POINTS),
                                             size=12, color=ft.Colors.ON_SURFACE_VARIANT))
            sync(rid)
            tile.update()
        tile.on_change = opened
        return tile

    def file_row(item: dict) -> ft.Control:
        rid = item["id"]
        route = lib.route(rid)
        e = eyes[rid] = {"all": _eye(app, whole(rid, "all")), "line": {}, "point": {}}
        parts: list[ft.Control] = []
        if route:
            parts.extend(line_row(item, route, n) for n in range(len(route.lines)))
            if route.points:
                parts.append(waypoints(item, route))
        sync(rid)
        leading: ft.Control = e["all"]
        if settings:
            leading = ft.Row([ft.ReorderableDragHandle(
                ft.Icon(ft.Icons.DRAG_INDICATOR, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                tooltip=t("routes_drag"), mouse_cursor=ft.MouseCursor.GRAB), e["all"]], spacing=0, tight=True)
        shape = ft.RoundedRectangleBorder(radius=10)
        tile = tiles[rid] = ft.ExpansionTile(
            leading=leading, maintain_state=True, controls_padding=ft.Padding.only(left=24, right=4),
            shape=shape, collapsed_shape=shape, dense=True,
            **({"bgcolor": ft.Colors.with_opacity(0.05, ft.Colors.ON_SURFACE),
                "collapsed_bgcolor": ft.Colors.with_opacity(0.05, ft.Colors.ON_SURFACE)} if settings else {}),
            title=ft.Row([
                ft.Column([ft.Text(item["name"], weight=ft.FontWeight.BOLD, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           ft.Text(_length(item), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                          spacing=0, tight=True, expand=True),
                ft.PopupMenuButton(icon=ft.Icons.MORE_VERT, items=[
                    ft.PopupMenuItem(t("routes_show"), icon=ft.Icons.MAP, on_click=lambda _e: show(rid)),
                    ft.PopupMenuItem(t("routes_delete"), icon=ft.Icons.DELETE_OUTLINE,
                                     on_click=lambda _e, i=item: remove(i)),
                ]),
            ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            controls=parts)
        if settings:
            keys[rid] = f"routes-file-{rid}-{built[0]}"
            tile.key = ft.ScrollKey(keys[rid])
        return tile

    def reorder(ev) -> None:
        """A file dragged to another place (the list on the screen has moved it already): the same order kept."""
        old, new = ev.old_index, ev.new_index
        if old is None or new is None or old == new:
            return
        lib.reorder(old, new)
        rows.controls.insert(new, rows.controls.pop(old))
        routes_changed(app, fill)

    def fill() -> None:
        # Rebuilt rows get keys of their own: Flet pairs a new row with an old one of the same key and then
        # treats the new one as frozen – its eyes could not be changed any more ("Frozen controls cannot be
        # updated").
        built[0] += 1
        eyes.clear()
        tiles.clear()
        keys.clear()
        rows.controls = [file_row(item) for item in lib.items]
        if not lib.items:
            empty = ft.Text(t("routes_none" if settings else "routes_empty"), size=13,
                            color=ft.Colors.ON_SURFACE_VARIANT)
            if settings:
                rows.visible = False
                note.value, note.visible = empty.value, True
            else:
                rows.controls.append(empty)
        elif settings:
            rows.visible, note.visible = True, False
        if not settings:
            rows.height = 420 if len(lib.items) > 5 else None

    note = ft.Text("", size=13, italic=True, visible=False)  # Settings: nothing imported yet
    if settings:
        rows.on_reorder = reorder
    fill()
    nav.tree_refresh = {**getattr(nav, "tree_refresh", {}), "settings" if settings else "window": fill}
    if settings:
        nav.settings_tiles, nav.settings_keys = tiles, keys
    return (ft.Column([rows, note], spacing=4, tight=True) if settings else rows), fill


def open_routes(app: App) -> None:
    """The Routes window: the kept files and their routes and waypoints (see routes_tree), Import, our way as GPX,
    and a way to Settings, where the files' order is set."""
    t = app.t
    rows, fill = routes_tree(app, app.pop_dialog)

    async def import_files(_e) -> None:
        if await import_routes(app):
            fill()
            app.page.update()

    async def export(hours: float) -> None:
        since = time.time() - hours * 3600 if hours else 0
        way = app.engine.way_recorder.read(since)
        if len(way) < 2:
            app.toast(t("routes_export_none"), error=True)
            return
        name = f"{app.engine.status().get('callsign') or 'APRS'} {time.strftime('%Y-%m-%d %H%M')}"
        data = routes.to_gpx(name, way)
        try:
            path = await ft.FilePicker().save_file(dialog_title=t("routes_export"),
                                                   file_name=name.replace(" ", "_") + ".gpx", src_bytes=data)
            if path and not app.mobile:  # a computer: the picker only gives the place, the file is ours to write
                Path(path).write_bytes(data)
            if path:
                app.toast(t("routes_saved", path=path))
        except Exception as err:  # noqa: BLE001
            _LOGGER.info("Save GPX: %s", err)
            app.toast(str(err), error=True)

    async def arrange(_e) -> None:
        """Settings, at its Routes and markers block: the files' order is set there."""
        app.pop_dialog()
        app.select("settings")
        if app.current_key == "settings":  # not held back by unsaved changes elsewhere
            await app.view("settings").open_routes()

    def closed(_e=None) -> None:
        getattr(app.nav, "tree_refresh", {}).pop("window", None)

    app.show_dialog(ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.ROUTE, color=ft.Colors.PRIMARY), ft.Text(t("routes_title"), expand=True),
                      ft.IconButton(ft.Icons.LOW_PRIORITY, tooltip=t("routes_arrange"), on_click=arrange)], spacing=8),
        content=ft.Column([
            rows,
            ft.Text(t("routes_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], tight=True, spacing=8, width=540),
        actions=[
            ft.PopupMenuButton(
                content=ft.Row([ft.Icon(ft.Icons.SAVE_ALT, color=ft.Colors.PRIMARY, size=18),
                                ft.Text(t("routes_export"), color=ft.Colors.PRIMARY)], spacing=6, tight=True),
                items=[ft.PopupMenuItem(t(key), on_click=lambda _e, h=h: app.page.run_task(export, h))
                       for key, h in (("way_hours", 3), ("way_day", 24), ("way_week", 0))]),
            ft.FilledButton(t("routes_import"), icon=ft.Icons.FILE_OPEN, on_click=import_files),
            ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog()),
        ],
        actions_alignment=ft.MainAxisAlignment.END, actions_overflow_button_spacing=4,
        on_dismiss=closed,
    ))


def routes_arrange(app: App) -> ft.Control:
    """Settings › Routes and markers: the same list as the Routes window (routes_tree), the files dragged into
    their order; and Import. Changes apply at once (they are files, not settings)."""
    t = app.t
    tree, fill = routes_tree(app, lambda: None, settings=True)

    async def import_files(_e) -> None:
        if await import_routes(app):
            fill()
            app.update_shown()

    return ft.Column([
        ft.Text(t("routes_section_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        tree,
        ft.OutlinedButton(t("routes_import"), icon=ft.Icons.FILE_OPEN, on_click=import_files),
    ], spacing=8, tight=True)


def _file_title(app: App, icon: ft.Control, name: str, rid: str | None) -> ft.Row:
    """A box's title: what it is, and (when it comes from a file) a way to that file's settings."""
    gear = ft.IconButton(ft.Icons.SETTINGS_OUTLINED, tooltip=app.t("routes_file_settings"),
                         on_click=lambda _e: app.page.run_task(file_settings, app, rid), visible=bool(rid))
    return ft.Row([icon, ft.Text(name, expand=True), gear], spacing=12,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER)


def _how_far(app: App, points, nearest: bool = True) -> str:
    """How far the nearest of the points is from us, and which way ("nearest point 1.2 mi NE"; one point:
    "1.2 mi NE"); "" without our position."""
    from .views.base import bearing, distance_km, distance_short  # noqa: PLC0415 - the views import this module

    here = app.engine.my_position()
    if not here or not points:
        return ""
    lat, lon = min(points, key=lambda p: distance_km(*here, p[0], p[1]))[:2]
    far, way = distance_short(distance_km(*here, lat, lon)), bearing(*here, lat, lon)
    return app.t("routes_nearest", d=far, dir=way) if nearest else f"{far} {way}"


def route_dialog(app: App, rid: str, n: int) -> None:
    """A route (one line of a file) tapped on the map: what it is, where it is from us, the file it belongs to
    with its other routes and its waypoints (a tap on another route: that one), and what can be done with it –
    follow it (either way), hide it, the file's settings."""
    t = app.t
    lib = app.nav.library
    item, route = lib.get(rid), lib.route(rid)
    if not item or not route or not 0 <= n < len(route.lines):
        return
    dim = ft.Colors.ON_SURFACE_VARIANT
    name = route.line_name(n) or t("routes_line", n=n + 1)
    facts = [distance(routes.line_length(route.lines[n]))]
    if far := _how_far(app, route.lines[n]):
        facts.append(far)
    shown_lines, shown_points = lib.visible(item, route)

    def other(m: int):
        def go(_e) -> None:
            app.pop_dialog()
            route_dialog(app, rid, m)
        return go

    rows: list[ft.Control] = []
    for m in range(len(route.lines)):
        this = m == n
        rows.append(ft.Container(ft.Row([
            ft.Container(width=14, height=14, border_radius=7, bgcolor=lib.line_color(item, m)),
            ft.Text(route.line_name(m) or t("routes_line", n=m + 1), expand=True, max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS, weight=ft.FontWeight.BOLD if this else None,
                    color=None if m in shown_lines else dim),
            ft.Text(distance(routes.line_length(route.lines[m])), size=12, color=dim),
        ], spacing=8), padding=ft.Padding.symmetric(vertical=4, horizontal=6), border_radius=6,
            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY) if this else None,
            on_click=None if this else other(m), tooltip=None if this else t("routes_open_other")))
    if route.points:
        rows.append(ft.Row([ft.Icon(ft.Icons.FLAG, size=14, color=item.get("color")),
                            ft.Text(t("routes_waypoints", n=len(route.points)), size=13,
                                    color=None if shown_points else dim)], spacing=8))

    def follow(reverse: bool) -> None:
        app.pop_dialog()
        lib.show(rid, True, lines=[n])
        app.nav.route(rid, reverse, line=n)

    def hide(_e) -> None:
        app.pop_dialog()
        lib.show(rid, False, lines=[n])
        routes_changed(app)
        app.update_shown()

    app.show_dialog(ft.AlertDialog(
        title=_file_title(app, ft.Container(width=26, height=26, border_radius=13,
                                            bgcolor=lib.line_color(item, n)), name, rid),
        content=ft.Column([
            ft.Text(" · ".join(facts), color=dim),
            ft.Text(t("routes_in_file", file=item["name"], i=n + 1, n=len(route.lines)), size=13,
                    weight=ft.FontWeight.BOLD),
            ft.Column(rows, spacing=2, tight=True, scroll=ft.ScrollMode.AUTO,
                      height=260 if len(rows) > 7 else None),
        ], tight=True, spacing=8, width=420),
        actions=[ft.FilledButton(t("routes_follow"), icon=ft.Icons.NAVIGATION, on_click=lambda _e: follow(False)),
                 ft.TextButton(t("routes_reverse"), icon=ft.Icons.SWAP_VERT, on_click=lambda _e: follow(True)),
                 ft.TextButton(t("routes_hide"), icon=ft.Icons.VISIBILITY_OFF, on_click=hide),
                 ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
        actions_overflow_button_spacing=4,
    ))


def waypoint_dialog(app: App, lat: float, lon: float, name: str, rid: str | None = None) -> None:
    """A route's point (waypoint, placemark) tapped on the map: where it is, the file it comes from (and a way to
    that file's settings), and the place's buttons (navigate there in the app, a web map, share)."""
    t = app.t
    item = app.nav.library.get(rid) if rid else None

    facts = [f"{lat:.5f}, {lon:.5f}"]
    if far := _how_far(app, [(lat, lon)], nearest=False):
        facts.append(far)
    body: list[ft.Control] = [ft.Text(" · ".join(facts), selectable=True)]
    if item:
        body.append(ft.Text(t("routes_point_in", file=item["name"]), size=13, weight=ft.FontWeight.BOLD))
    body.append(app.place_buttons(lat, lon, name))
    app.show_dialog(ft.AlertDialog(
        title=_file_title(app, ft.Icon(ft.Icons.FLAG, color=(item or {}).get("color") or ft.Colors.PRIMARY),
                          name or t("routes_point"), item and rid),
        content=ft.Column(body, tight=True, spacing=8, width=380),
        actions=[ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
    ))
