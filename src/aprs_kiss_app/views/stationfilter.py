"""The station filter's menu: the same on the map and on the station list, and the same choices (mapfilter.py).

Sources (where a station was heard) and types (what it is) are boxes, all ticked by default: an unticked one
hides its stations. Each section has All / None (None, then one box: only that). Then APRS objects on or off,
unverified stations (no passcode, e.g. CWOP weather) hidden or not (also in Settings › APRS-IS), how far
(internet and radio stations), and "Show all stations". A change shows on both screens at once.
"""

from __future__ import annotations

import flet as ft

from aprs_kiss_core import mapfilter, units

from .. import theme
from .base import STAY_WIDTH, check_item, menu_line, stay_item, walkie_talkie

SOURCE_ICONS = {"rf": ft.Icons.SETTINGS_INPUT_ANTENNA, "igate": ft.Icons.ROUTER_OUTLINED, "is": ft.Icons.PUBLIC,
                "tak_net": ft.Icons.LAN_OUTLINED, "tak_rf": ft.Icons.GROUPS_OUTLINED}
TYPE_ICONS = {"road": ft.Icons.WARNING_AMBER_ROUNDED, "weather": ft.Icons.THUNDERSTORM_OUTLINED,
              "repeater": ft.Icons.CELL_TOWER, "digi": ft.Icons.SETTINGS_REMOTE_OUTLINED,
              "moving": ft.Icons.DIRECTIONS_CAR_OUTLINED, "other": ft.Icons.HOME_OUTLINED}


def source_label(t, source: str) -> str:
    """A source's name, from texts every language has."""
    return {"rf": t("via_radio"), "igate": f"{t('via_radio')} · iGate", "is": "APRS-IS",
            "tak_net": f"TAK · {t('via_heard_net')}", "tak_rf": f"TAK · {t('via_heard_rf')}"}[source]


def hidden_names(t, conf) -> list[str]:
    """What the filter hides, in words (the button's tooltip; empty: nothing)."""
    names = [source_label(t, s) for s in mapfilter.SOURCES
             if (s == "is" and not conf.show_internet) or s in mapfilter.parse_sources(conf.hidden_sources)]
    names += [t(f"filter_{k}_short") for k in mapfilter.TYPES if k in mapfilter.parse_types(conf.hidden_types)]
    if not conf.map_objects:
        names.append(t("map_objects_off"))
    if conf.hide_unverified:
        names.append(t("hide_unverified_short"))
    if conf.map_rf_km:
        names.append(f"{t('reach_rf', unit=units.current.unit)} {units.current.from_km(conf.map_rf_km):.0f}")
    return names


def filters_changed(app) -> None:
    """Saved, and both screens (their buttons and what they show) up to date."""
    app.save_config_soon()
    for key in ("map", "stations"):
        if app.has_view(key) and app.view(key).built:
            app.view(key).force()
    app.update_shown()


class FilterMenu:
    """The filter button with its menu; `face` lights up while something is hidden."""

    def __init__(self, app, with_distance: bool = True) -> None:
        self.app = app
        t = self.t = app.t
        conf = app.engine.config
        self.source_boxes: dict[str, ft.Checkbox] = {}
        self.type_boxes: dict[str, ft.Checkbox] = {}
        items: list[ft.PopupMenuItem] = [self._heading(t("filter_sources"), self._all_sources, self._no_sources)]
        for source in mapfilter.SOURCES:
            item, self.source_boxes[source] = check_item(source_label(t, source), SOURCE_ICONS[source], True,
                                                         lambda _e, s=source: self._toggle_source(s))
            items.append(item)
        items += [ft.PopupMenuItem(), self._heading(t("filter_types"), self._all_types, self._no_types)]
        for kind in mapfilter.TYPES:
            item, self.type_boxes[kind] = check_item(t(f"type_{kind}"), TYPE_ICONS[kind], True,
                                                     lambda _e, k=kind: self._toggle_type(k))
            items.append(item)
        # APRS objects shown or hidden altogether (a box ticked by default), whatever their type
        objects_item, self.objects_box = check_item(t("map_objects").split(" (")[0], ft.Icons.PLACE_OUTLINED,
                                                    conf.map_objects, lambda _e: self._toggle_objects())
        # unverified stations (no passcode, mostly CWOP weather): a box ticked when they are hidden
        unverified_item, self.unverified_box = check_item(
            t("hide_unverified").split(" (")[0], ft.Icons.CLOUD_OFF_OUTLINED, conf.hide_unverified,
            lambda _e: self._toggle_unverified())
        items += [ft.PopupMenuItem(), objects_item, unverified_item]
        self.reach_is_chips: dict[int, ft.Container] = {}
        self.reach_rf_chips: dict[int, ft.Container] = {}
        if with_distance:
            # how far: internet stations (the APRS-IS area asked from the server) and radio ones
            # no limit (∞) only with a filter typed in (Settings › APRS-IS): the server is then not asked for an
            # area, the radius only limits what is shown; without it the radius is all the server sends
            reach_is, self.reach_is_chips = self._reach_item(
                ft.Icon(ft.Icons.PUBLIC, size=20), t("reach_is", unit=units.current.unit),
                (*units.current.reach_choices(), (0, "∞")), self._set_is_km)
            reach_rf, self.reach_rf_chips = self._reach_item(
                walkie_talkie(ft.Colors.ON_SURFACE, 20), t("reach_rf", unit=units.current.unit),
                (*units.current.reach_choices(), (0, "∞")), self._set_rf_km)
            items += [ft.PopupMenuItem(), reach_is, reach_rf]
        show_all, _ = stay_item(menu_line(ft.Icons.FILTER_ALT_OFF_OUTLINED, t("filter_all")),
                                lambda _e: self._show_all())  # the boxes tick, the menu stays
        items += [ft.PopupMenuItem(), show_all]
        self.icon = ft.Icon(ft.Icons.FILTER_ALT_OUTLINED)
        self.face = ft.Container(self.icon, padding=8, margin=4, shape=ft.BoxShape.CIRCLE)
        self.button = ft.PopupMenuButton(content=self.face, menu_position=ft.PopupMenuPosition.UNDER,
                                         tooltip=t("filter"), items=items)
        self.show()

    # ─── the menu's lines ─────────────────────────────────────────────────

    def _heading(self, text: str, every, none) -> ft.PopupMenuItem:
        """A section's name with All and None; a tap on them keeps the menu open."""
        small = ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=8), visual_density=ft.VisualDensity.COMPACT)
        return ft.PopupMenuItem(content=ft.Container(
            ft.Row([ft.Text(text, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY, expand=True),
                    ft.TextButton(self.t("filter_all_msgs"), style=small, on_click=lambda _e: every()),
                    ft.TextButton(self.t("filter_none"), style=small, on_click=lambda _e: none())],
                   spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            width=STAY_WIDTH, on_click=lambda _e: None))

    def _reach_item(self, icon, label: str, choices: tuple, pick) -> tuple[ft.PopupMenuItem, dict]:
        """A menu line with a label and a chip per distance ((km, label); 0 = no limit); a chip's tap keeps the
        menu open. In miles the chips say 10 / 30 / 60 and keep the kilometres underneath."""
        chips = {}
        for km, text in choices:
            chips[km] = ft.Container(
                ft.Text(text, size=13), border_radius=theme.RADIUS, alignment=ft.Alignment.CENTER,
                padding=ft.Padding.symmetric(horizontal=10, vertical=5), width=50,
                tooltip=f"{text} {units.current.unit}" if km else self.t("reach_any"),
                on_click=lambda _e, k=km: pick(k))
        box = ft.Container(
            ft.Column([ft.Row([icon, ft.Text(label, size=13, max_width=STAY_WIDTH - 40)], spacing=10),
                       ft.Row(list(chips.values()), spacing=6)], spacing=6, tight=True),
            width=STAY_WIDTH, padding=ft.Padding.symmetric(vertical=6),
            on_click=lambda _e: None)  # a tap between the chips does not close the menu either
        return ft.PopupMenuItem(content=box), chips

    @staticmethod
    def _mark_chips(chips: dict, chosen: int) -> None:
        if chosen and chosen not in chips:  # e.g. 50 km saved, the chips in miles (16 / 48 / 97 km): the nearest
            chosen = min((km for km in chips if km), key=lambda km: abs(km - chosen), default=chosen)
        for km, chip in chips.items():
            on = km == chosen
            chip.bgcolor = ft.Colors.with_opacity(0.22, ft.Colors.PRIMARY) if on else None
            chip.border = ft.Border.all(1, ft.Colors.PRIMARY if on else ft.Colors.with_opacity(0.4, ft.Colors.OUTLINE))
            chip.content.weight = ft.FontWeight.BOLD if on else None
            chip.content.color = ft.Colors.PRIMARY if on else None

    def show(self) -> None:
        """The boxes, the chips and the button as the config says."""
        conf = self.app.engine.config
        hidden_sources = mapfilter.parse_sources(conf.hidden_sources)
        hidden_types = mapfilter.parse_types(conf.hidden_types)
        for source, box in self.source_boxes.items():
            box.value = conf.show_internet if source == "is" else source not in hidden_sources
        for kind, box in self.type_boxes.items():
            box.value = kind not in hidden_types
        self.objects_box.value = conf.map_objects
        self.unverified_box.value = conf.hide_unverified
        if 0 in self.reach_is_chips:
            self.reach_is_chips[0].visible = bool(conf.aprsis_filter)
        self._mark_chips(self.reach_is_chips, conf.aprsis_radius_km)
        self._mark_chips(self.reach_rf_chips, conf.map_rf_km)
        names = hidden_names(self.t, conf)
        self.icon.icon = ft.Icons.FILTER_ALT if names else ft.Icons.FILTER_ALT_OUTLINED
        self.icon.color = ft.Colors.PRIMARY if names else None
        self.face.bgcolor = ft.Colors.with_opacity(0.18, ft.Colors.PRIMARY) if names else None
        self.button.tooltip = self.t("filter_hidden", what=", ".join(names)) if names else self.t("filter")

    # ─── changes ───────────────────────────────────────────────────────────

    def _sources(self, hidden: set[str], internet: bool | None = None) -> None:
        conf = self.app.engine.config
        conf.hidden_sources = mapfilter.join_sources(hidden)
        if internet is not None and internet != conf.show_internet:
            self.app.set_show_internet(internet)  # the internet button on the map follows; refreshes the screens
        filters_changed(self.app)

    def _toggle_source(self, source: str) -> None:
        conf = self.app.engine.config
        if source == "is":
            self._sources(mapfilter.parse_sources(conf.hidden_sources), internet=not conf.show_internet)
        else:
            self._sources(mapfilter.parse_sources(conf.hidden_sources) ^ {source})

    def _all_sources(self) -> None:
        self._sources(set(), internet=True)

    def _no_sources(self) -> None:
        self._sources(set(mapfilter.HIDEABLE_SOURCES), internet=False)

    def _types(self, hidden: set[str]) -> None:
        self.app.engine.config.hidden_types = mapfilter.join_types(hidden)
        filters_changed(self.app)

    def _toggle_type(self, kind: str) -> None:
        self._types(mapfilter.parse_types(self.app.engine.config.hidden_types) ^ {kind})

    def _all_types(self) -> None:
        self._types(set())

    def _no_types(self) -> None:
        self._types(set(mapfilter.TYPES))

    def _toggle_objects(self) -> None:
        conf = self.app.engine.config
        conf.map_objects = not conf.map_objects
        filters_changed(self.app)

    def _toggle_unverified(self) -> None:
        conf = self.app.engine.config
        conf.hide_unverified = not conf.hide_unverified
        self._settings_unverified()
        filters_changed(self.app)

    def _settings_unverified(self) -> None:
        """The settings form's box follows (a later Save there keeps this choice)."""
        if self.app.has_view("settings"):
            box = getattr(self.app.view("settings"), "hide_unverified", None)
            if box is not None:
                box.value = self.app.engine.config.hide_unverified

    def _set_rf_km(self, km: int) -> None:
        self.app.engine.config.map_rf_km = km
        filters_changed(self.app)

    def _set_is_km(self, km: int) -> None:
        """The APRS-IS area: the server is asked for it at once; the settings form shows it too."""
        self.app.engine.set_is_radius(km)
        if self.app.has_view("settings"):
            form = self.app.view("settings")
            if getattr(form, "radius", None) is not None:
                form.radius.value = f"{units.current.from_km(km):.0f}"
        filters_changed(self.app)

    def _show_all(self) -> None:
        conf = self.app.engine.config
        conf.hidden_types = conf.hidden_sources = ""
        conf.map_objects, conf.map_rf_km, conf.hide_unverified = True, 0, False
        self._settings_unverified()
        if not conf.show_internet:
            self.app.set_show_internet(True)
        filters_changed(self.app)


def passes(entry: dict, conf, now: float, here) -> bool:
    """Shown by the filter: its source, its type (and as an object), how far (not for TAK users: the limits are
    for APRS stations). The age and the search: each screen's own."""
    return (mapfilter.source_shown(entry, mapfilter.parse_sources(conf.hidden_sources), conf.show_internet)
            and mapfilter.shown(entry, mapfilter.parse_types(conf.hidden_types), now, conf.map_objects,
                                not conf.hide_unverified)
            and ("tak" in entry or mapfilter.in_reach(entry, here, conf.aprsis_radius_km, conf.map_rf_km)))
