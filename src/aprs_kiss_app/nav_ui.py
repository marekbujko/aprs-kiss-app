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

    def route(self, rid: str, reverse: bool = False) -> None:
        self.start({"kind": "route", "id": rid, "reverse": reverse})

    def trail(self, call: str) -> None:
        self.start({"kind": "trail", "call": call})

    def name(self) -> str:
        t = self.target or {}
        if t.get("kind") == "route":
            item = self.library.get(t.get("id", ""))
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
            points = route.joined()
            if t.get("reverse"):
                points = points[::-1]
            key = ("route", t.get("id"), bool(t.get("reverse")))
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


def routes_changed(app: App) -> None:
    """The kept routes changed (shown, order, colour, added, deleted): the map and Settings follow."""
    if app.has_view("map"):
        app.view("map").routes_changed()
    refresh = getattr(app.nav, "settings_refresh", None)
    if refresh:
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


def color_menu(app: App, item: dict, done) -> ft.Control:
    lib = app.nav.library
    return ft.PopupMenuButton(
        content=ft.Container(width=22, height=22, border_radius=11, bgcolor=item["color"]),
        tooltip=app.t("trail_color"),
        items=[ft.PopupMenuItem(content=ft.Container(width=80, height=18, border_radius=9, bgcolor=c),
                                on_click=lambda _e, c=c: (lib.update(item["id"], color=c), done()))
               for c in routes.COLORS])


def _tick(box: ft.Checkbox, state: bool | None) -> None:
    """All (True), none (False) or some (None, the box half-filled). Three-state only while it is "some": Flet
    leaves out a value that is its default (False), and a three-state box reads a missing value as "some"."""
    box.tristate = state is None
    box.value = state


def open_routes(app: App) -> None:
    """Each kept file with a box for all of it; opened, its lines and its waypoints, each with its own box, and
    the waypoints also all at once. The files in the order set in Settings › Routes and markers."""
    t = app.t
    nav = app.nav
    lib = nav.library
    rows = ft.Column(tight=True, spacing=0, scroll=ft.ScrollMode.AUTO)
    boxes: dict[str, dict] = {}  # a file's boxes: "all", "points" (the Waypoints row), "line" {n: box}, "point" {n: box}

    def sync(rid: str) -> None:
        """A file's boxes as the library has it now."""
        item, route, b = lib.get(rid), lib.route(rid), boxes.get(rid)
        if not item or not route or not b:
            return
        lines, points = (set(x) for x in lib.visible(item, route))
        _tick(b["all"], lib.state(rid))
        if b.get("points"):
            _tick(b["points"], lib.state(rid, "points"))
        for n, box in b["line"].items():
            box.value = n in lines
        for n, box in b["point"].items():
            box.value = n in points

    def changed(rid: str | None = None) -> None:
        if rid:
            sync(rid)
        routes_changed(app)
        app.page.update()

    def whole(rid: str, part: str):
        """A box for several at once (the file, its waypoints): all of them on, unless all are on already."""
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
        def click(e) -> None:
            lib.show(rid, bool(e.control.value), **{kind: [n]})
            changed(rid)
        return click

    def follow(item: dict, reverse: bool) -> None:
        app.pop_dialog()
        lib.update(item["id"], shown=True)
        nav.route(item["id"], reverse)

    def remove(item: dict) -> None:
        if (nav.target or {}).get("id") == item["id"]:
            nav.stop()
        lib.remove(item["id"])
        fill()
        changed()

    def show(item: dict) -> None:
        route = lib.route(item["id"])
        if not route:
            return
        app.pop_dialog()
        lib.update(item["id"], shown=True)
        routes_changed(app)
        pts = route.joined() or [(p[0], p[1]) for p in route.points]
        if pts:
            lat = sum(p[0] for p in pts) / len(pts)
            lon = sum(p[1] for p in pts) / len(pts)
            app.select("map")
            app.page.run_task(app.view("map").centre, lat, lon, 12)

    def waypoints(item: dict, route: routes.Route) -> ft.Control:
        """The file's waypoints under one row: its box switches them all; opened, each one (listed when first opened)."""
        rid = item["id"]
        b = boxes[rid]
        b["points"] = ft.Checkbox(on_change=whole(rid, "points"))
        tile = ft.ExpansionTile(
            title=ft.Text(t("routes_waypoints", n=len(route.points))), leading=b["points"], dense=True,
            controls_padding=ft.Padding.only(left=28), maintain_state=True, controls=[])

        def opened(_e) -> None:
            if tile.controls:
                return
            tile.controls = []
            for n, (lat, lon, name) in enumerate(route.points[:MAX_LISTED_POINTS]):
                b["point"][n] = ft.Checkbox(label=name or f"{lat:.5f}, {lon:.5f}", on_change=one(rid, "points", n))
                tile.controls.append(b["point"][n])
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
        b = boxes[rid] = {"all": ft.Checkbox(on_change=whole(rid, "all")), "line": {}, "point": {}}
        parts: list[ft.Control] = []
        if route:
            for n, line in enumerate(route.lines):
                name = route.line_name(n) or t("routes_line", n=n + 1)
                b["line"][n] = ft.Checkbox(label=f"{name} · {distance(routes.line_length(line))}",
                                           on_change=one(rid, "lines", n))
                parts.append(b["line"][n])
            if route.points:
                parts.append(waypoints(item, route))
        sync(rid)
        return ft.ExpansionTile(
            leading=b["all"], maintain_state=True, controls_padding=ft.Padding.only(left=28),
            title=ft.Row([
                color_menu(app, item, lambda: changed()),
                ft.Column([ft.Text(item["name"], weight=ft.FontWeight.BOLD, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           ft.Text(_length(item), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                          spacing=0, tight=True, expand=True),
                ft.PopupMenuButton(icon=ft.Icons.MORE_VERT, items=[
                ft.PopupMenuItem(t("routes_follow"), icon=ft.Icons.NAVIGATION, on_click=lambda _e, i=item: follow(i, False)),
                ft.PopupMenuItem(t("routes_reverse"), icon=ft.Icons.SWAP_VERT, on_click=lambda _e, i=item: follow(i, True)),
                ft.PopupMenuItem(t("routes_show"), icon=ft.Icons.MAP, on_click=lambda _e, i=item: show(i)),
                ft.PopupMenuItem(t("routes_delete"), icon=ft.Icons.DELETE_OUTLINE, on_click=lambda _e, i=item: remove(i)),
                ]),
            ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            controls=parts)

    def fill() -> None:
        boxes.clear()
        rows.controls = [file_row(item) for item in lib.items]
        if not lib.items:
            rows.controls.append(ft.Text(t("routes_empty"), color=ft.Colors.ON_SURFACE_VARIANT))
        rows.height = 400 if len(lib.items) > 5 else None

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

    fill()
    app.show_dialog(ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.ROUTE, color=ft.Colors.PRIMARY), ft.Text(t("routes_title"), expand=True),
                      ft.IconButton(ft.Icons.LOW_PRIORITY, tooltip=t("routes_arrange"), on_click=arrange)], spacing=8),
        content=ft.Column([
            rows,
            ft.Text(t("routes_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], tight=True, spacing=8, width=520),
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
    ))


def routes_arrange(app: App) -> ft.Control:
    """Settings › Routes and markers: the kept files in their order (up, down, sorted), each with its colour, to
    delete; and Import. Changes apply at once (they are files, not settings): the Routes window lists them so."""
    t = app.t
    lib = app.nav.library
    rows = ft.Column(spacing=0)

    def changed() -> None:
        fill()
        if app.has_view("map"):
            app.view("map").routes_changed()
        app.update_shown()

    def move(rid: str, step: int) -> None:
        lib.move(rid, step)
        changed()

    def sort(how: str) -> None:
        lib.sort(how)
        changed()

    def remove(item: dict) -> None:
        if (app.nav.target or {}).get("id") == item["id"]:
            app.nav.stop()
        lib.remove(item["id"])
        changed()

    def fill() -> None:
        items = lib.items
        rows.controls = [ft.Row([
            color_menu(app, item, changed),
            ft.Column([ft.Text(item["name"], size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                       ft.Text(_length(item), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                      spacing=0, tight=True, expand=True),
            ft.IconButton(ft.Icons.ARROW_UPWARD, tooltip=t("routes_up"), disabled=i == 0,
                          on_click=lambda _e, r=item["id"]: move(r, -1)),
            ft.IconButton(ft.Icons.ARROW_DOWNWARD, tooltip=t("routes_down"), disabled=i == len(items) - 1,
                          on_click=lambda _e, r=item["id"]: move(r, 1)),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip=t("routes_delete"),
                          on_click=lambda _e, it=item: remove(it)),
        ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER) for i, item in enumerate(items)] \
            or [ft.Text(t("routes_none"), size=13, italic=True)]

    async def import_files(_e) -> None:
        if await import_routes(app):
            fill()
            app.update_shown()

    fill()
    app.nav.settings_refresh = fill  # the Routes window adds or deletes a file: this list follows
    return ft.Column([
        ft.Text(t("routes_section_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        rows,
        ft.Row([
            ft.PopupMenuButton(
                content=ft.Row([ft.Icon(ft.Icons.SORT, color=ft.Colors.PRIMARY, size=18),
                                ft.Text(t("routes_sort"), color=ft.Colors.PRIMARY)], spacing=6, tight=True),
                items=[ft.PopupMenuItem(t(f"routes_sort_{how}"), on_click=lambda _e, h=how: sort(h))
                       for how in routes.Library.SORTS]),
            ft.OutlinedButton(t("routes_import"), icon=ft.Icons.FILE_OPEN, on_click=import_files),
        ], wrap=True, spacing=12),
    ], spacing=8, tight=True)


def waypoint_dialog(app: App, lat: float, lon: float, name: str) -> None:
    """A route's point (waypoint, placemark) tapped on the map."""
    t = app.t

    def go(_e) -> None:
        app.pop_dialog()
        app.nav.place(lat, lon, name)

    app.show_dialog(ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.FLAG, color=ft.Colors.PRIMARY), ft.Text(name or t("routes_point"))], spacing=8),
        content=ft.Column([ft.Text(f"{lat:.5f}, {lon:.5f}", selectable=True), app.place_buttons(lat, lon, name)],
                          tight=True, spacing=8, width=380),
        actions=[ft.FilledButton(t("nav_app"), icon=ft.Icons.NAVIGATION, on_click=go),
                 ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
    ))
