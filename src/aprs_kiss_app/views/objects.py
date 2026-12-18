"""Our APRS objects in the UI: making or changing one (from the map's menu or a station's card), the list of
ours, deleting one. The sending and the repeats are the engine's (aprs_kiss_core.objects)."""

from __future__ import annotations

import os
import time

import flet as ft

from aprs_kiss_core import objects as obj
from aprs_kiss_core import units, wxnow

from ..symbol_picker import SymbolPicker
from ..symbols import emoji
from .base import ViaPicker, field_label, insert_text, template_menu

DEFAULT_SYMBOL = "/r"  # a repeater: what objects are most often


def _number(text: str | None) -> float | None:
    """'145,6' or '145.600' → 145.6; '' → None; anything else raises ValueError."""
    text = (text or "").strip().replace(",", ".").replace(" ", "")
    return float(text) if text else None


def _plain(value: float | None) -> str:
    return "" if value is None else f"{value:g}"


def every_text(t, minutes: int) -> str:
    """'30 min', '2 h'; 5 minutes says it is for the internet only."""
    text = t("obj_every_n", n=minutes) if minutes < 60 else f"{minutes // 60} h"
    return text + (f" ({t('via_internet')})" if minutes < obj.MIN_RADIO_MINUTES else "")


def open_editor(app, lat: float, lon: float, entry: dict | None = None) -> None:
    """The dialog for a new object at (lat, lon), or for one of ours (`entry`): its position can be typed
    too. Sending it puts it on the air at once; then it repeats by itself."""
    t, engine = app.t, app.engine
    e = entry or {}
    sym = e.get("symbol") or DEFAULT_SYMBOL
    name = ft.TextField(label=t("obj_name"), value=e.get("name", ""), max_length=obj.NAME_MAX, width=200,
                        capitalization=ft.TextCapitalization.CHARACTERS, autofocus=not entry, hint_text="OK0XYZ")
    symbol = SymbolPicker(app, sym, width=300)
    mhz = ft.TextField(label=t("obj_mhz"), value=_plain(e.get("mhz")), width=170, hint_text="145.600",
                       keyboard_type=ft.KeyboardType.NUMBER)
    tone = ft.TextField(label=t("obj_tone"), value=_plain(e.get("tone")), width=110, hint_text="88.5",
                        keyboard_type=ft.KeyboardType.NUMBER)
    offset = ft.TextField(label=t("obj_offset"), value=_plain(e.get("offset_khz")), width=150, hint_text="-600",
                          keyboard_type=ft.KeyboardType.NUMBER)
    comment = ft.TextField(label=t("obj_comment"), value=e.get("comment", ""), max_length=obj.COMMENT_MAX, width=520)
    wx_file = ft.TextField(label=t("obj_wx_file"), value=e.get("wx_file") or "", width=520,
                           hint_text="C:\\Cumulus\\wxnow.txt" if os.name == "nt" else "~/weewx/wxnow.txt",
                           visible=not app.mobile or bool(e.get("wx_file")))
    wx_hint = ft.Text(t("obj_wx_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=wx_file.visible)
    lat_f = ft.TextField(label=t("obj_lat"), value=f"{e.get('lat', lat):.5f}", width=150,
                         keyboard_type=ft.KeyboardType.NUMBER)
    lon_f = ft.TextField(label=t("obj_lon"), value=f"{e.get('lon', lon):.5f}", width=150,
                         keyboard_type=ft.KeyboardType.NUMBER)
    every = ft.Dropdown(label=t("obj_every"), value=str(e.get("minutes", obj.DEFAULT_MINUTES)), width=200,
                        options=[ft.DropdownOption(key=str(m), text=every_text(t, m)) for m in obj.MINUTES])
    via = ViaPicker(app, "object_via", lambda: "both" if engine.config.beacon_is else "radio")
    u = units.current  # the date as the user writes it (Settings › App: date format)
    hint = u.date_hint
    start_f = ft.TextField(label=t("obj_from"), value=u.date_text(e.get("start")), width=170, hint_text=hint)
    until_f = ft.TextField(label=t("obj_until"), value=u.date_text(e["until"] - 1) if e.get("until") else "",
                           width=170, hint_text=hint)

    def calendar(field: ft.TextField, end: bool) -> ft.IconButton:
        """A calendar to pick the day from, for those who would rather not type it."""
        import datetime as dt  # noqa: PLC0415

        def picked(ev) -> None:
            day = ev.control.value
            if day and day.tzinfo:  # the picker gives the local midnight in UTC (the 29th as the 28th, 23:00 UTC)
                day = day.astimezone()
            if day:
                field.value = u.date_text(dt.datetime(day.year, day.month, day.day).timestamp())
                update_preview()

        def open_it(_e) -> None:
            try:
                ts = u.parse_date(field.value)
            except ValueError:
                ts = None
            now = dt.datetime.now()
            lang, country = u.calendar_locale(t.language)
            app.page.show_dialog(ft.DatePicker(
                locale=ft.Locale(lang, country),  # month names, and the week from Monday or Sunday as there
                value=dt.datetime.fromtimestamp(ts) if ts else now, first_date=now - dt.timedelta(days=1),
                last_date=now + dt.timedelta(days=3 * 365), on_change=picked, help_text=field_label(field),
                cancel_text=t("cancel"), confirm_text="OK"))

        return ft.IconButton(ft.Icons.CALENDAR_MONTH, tooltip=t("obj_pick_date"), on_click=open_it)

    preview = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT, font_family="monospace", selectable=True)
    error = ft.Text(color=ft.Colors.ERROR, visible=False)

    def values() -> dict:
        """What the fields say; ValueError (with a message for the user) when something is wrong."""
        try:
            la, lo = _number(lat_f.value), _number(lon_f.value)
            f, tn, off = _number(mhz.value), _number(tone.value), _number(offset.value)
        except ValueError:
            raise ValueError(t("obj_bad_number")) from None
        if la is None or lo is None:
            raise ValueError(t("obj_bad_number"))
        try:
            clean = obj.clean_name(name.value or "")
        except ValueError:
            raise ValueError(t("obj_bad_name")) from None
        try:
            start, until = u.parse_date(start_f.value), u.parse_date(until_f.value, end=True)
        except ValueError:
            raise ValueError(t("obj_bad_date", hint=hint)) from None
        if until and until <= time.time():
            raise ValueError(t("obj_until_past"))
        if start and until and until <= start:
            raise ValueError(t("obj_until_before"))
        return {"name": clean, "lat": la, "lon": lo, "symbol": symbol.value or DEFAULT_SYMBOL,
                "comment": comment.value or "", "mhz": f, "tone": tn, "offset_khz": off,
                "minutes": int(every.value or obj.DEFAULT_MINUTES), "start": start, "until": until,
                "wx_file": (wx_file.value or "").strip() or None}

    def update_preview(_e=None) -> None:
        try:
            v = values()
            wx = None
            if v["wx_file"]:
                v["symbol"] = obj.WX_SYMBOL
                try:
                    wx = wxnow.read(v["wx_file"])
                except ValueError as err:  # shown, not refused: the station program may start writing it later
                    wx_hint.value = f"{t('obj_wx_hint')}\n⚠ {err}"
                else:
                    wx_hint.value = f"{t('obj_wx_hint')}\n{t('obj_wx_now', line=wx)}"
            else:
                wx_hint.value = t("obj_wx_hint")
            symbol.disabled = bool(v["wx_file"])
            preview.value = obj.entry_info(v, wx=wx)
            error.visible = False
        except ValueError as err:
            preview.value = ""
            error.value, error.visible = str(err), bool((name.value or "").strip())
        app.page.update()

    for c in (name, mhz, tone, offset, comment, wx_file, lat_f, lon_f, start_f, until_f):
        c.on_change = update_preview
    every.on_select = update_preview
    symbol.on_change = update_preview

    async def send(_e) -> None:
        try:
            v = values()
        except ValueError as err:
            error.value, error.visible = str(err), True
            app.page.update()
            return
        if v["minutes"] < obj.MIN_RADIO_MINUTES and via.value() != "internet":
            error.value, error.visible = t("obj_often_radio", n=obj.MIN_RADIO_MINUTES), True
            app.page.update()
            return
        renamed = entry and entry["name"] != v["name"]
        if not entry and engine.objects.get(v["name"]):
            error.value, error.visible = t("obj_name_taken", name=v["name"]), True
            app.page.update()
            return
        ok = await app.guard(engine.send_object(
            v["name"], v["lat"], v["lon"], v["symbol"], v["comment"], mhz=v["mhz"], tone=v["tone"],
            offset_khz=v["offset_khz"], via=via.value(), minutes=v["minutes"],
            replaces=entry["name"] if renamed else None, start=v["start"], until=v["until"], wx_file=v["wx_file"]))
        if ok:
            app.pop_dialog()
            later = v["start"] and v["start"] > time.time()
            app.toast(t("obj_scheduled", name=v["name"], when=u.date_text(v["start"])) if later
                      else t("obj_sent", name=v["name"]))
            app.page.update()

    actions = [ft.TextButton(t("cancel"), on_click=lambda _e: app.pop_dialog())]
    if entry:
        actions.insert(0, ft.TextButton(t("obj_delete"), icon=ft.Icons.DELETE_OUTLINE,
                                        style=ft.ButtonStyle(color=ft.Colors.ERROR),
                                        on_click=lambda _e: (app.pop_dialog(),
                                                             confirm_delete(app, entry["name"]))))
    actions.append(ft.FilledButton(t("obj_send"), icon=ft.Icons.ADD_LOCATION_ALT, on_click=send))
    app.show_dialog(ft.AlertDialog(
        title=ft.Text(t("obj_edit") if entry else t("obj_new")),
        content=ft.Column([
            ft.Text(t("obj_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row([name, symbol.control], wrap=True, vertical_alignment=ft.CrossAxisAlignment.START),
            ft.Row([mhz, tone, offset], wrap=True),
            ft.Row([comment, template_menu(app, lambda s: (insert_text(app, comment, s), update_preview()))],
                   spacing=0, vertical_alignment=ft.CrossAxisAlignment.START),
            wx_file, wx_hint,
            ft.Row([lat_f, lon_f], wrap=True),
            ft.Row([ft.Row([start_f, calendar(start_f, False)], spacing=0, tight=True),
                    ft.Row([until_f, calendar(until_f, True)], spacing=0, tight=True)], wrap=True),
            ft.Text(t("obj_dates_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row([every, ft.Text(t("via"), size=13, visible=via.control.visible), via.control], wrap=True,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            preview, error,
        ], tight=True, spacing=10, width=520, scroll=ft.ScrollMode.AUTO),
        actions=actions,
    ))
    update_preview()


def confirm_delete(app, name: str, after=None) -> None:
    t = app.t

    async def go(_e) -> None:
        app.pop_dialog()
        await app.engine.delete_object(name)
        app.toast(t("obj_deleted", name=name))
        if after:
            after()
        app.page.update()

    app.show_dialog(ft.AlertDialog(
        title=ft.Text(t("obj_delete_title", name=name)),
        content=ft.Text(t("obj_delete_text"), width=420),
        actions=[ft.TextButton(t("cancel"), on_click=lambda _e: app.pop_dialog()),
                 ft.FilledButton(t("obj_delete"), icon=ft.Icons.DELETE_OUTLINE, on_click=go,
                                 style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR))],
    ))


def describe(app, e: dict, now: float | None = None) -> str:
    """'145.600MHz T088 -060 Plzen · sent 3× · next in 12 min'."""
    t = app.t
    now = time.time() if now is None else now
    parts = [obj.comment_text(e)] if obj.comment_text(e) else []
    u = units.current
    if e.get("off"):
        return " · ".join([*parts, t("obj_ended") if e.get("ended") else t("obj_off")])
    if e.get("start") and e["start"] > now:
        parts.append(t("obj_starts", when=u.date_text(e["start"])))
    if e.get("until"):
        parts.append(t("obj_ends", when=u.date_text(e["until"] - 1)))
    if e.get("start") and e["start"] > now:
        return " · ".join(parts)
    parts.append(every_text(t, e.get("minutes", obj.DEFAULT_MINUTES)))
    parts.append(t("obj_sent_times", n=e.get("sent", 0)))
    if (e.get("next") or 0) > now:
        parts.append(t("obj_next_in", t=f"{max(1, round((e['next'] - now) / 60))} min"))
    return " · ".join(parts)


def open_list(app, lat: float | None = None, lon: float | None = None) -> None:
    """Ours: each with a tap to change it, to show it on the map or to delete it; a new one at (lat, lon)."""
    t = app.t
    live = sorted(app.engine.objects.live(), key=lambda e: e["name"])

    def edit(e: dict):
        def go(_e) -> None:
            app.pop_dialog()
            open_editor(app, e["lat"], e["lon"], e)
        return go

    def on_map(e: dict):
        async def go(_e) -> None:
            app.pop_dialog()
            app.select("map")
            await app.view("map").show_here(e["lat"], e["lon"], 14)
        return go

    def flip(e: dict):
        async def go(ev) -> None:
            try:
                await app.engine.switch_object(e["name"], bool(ev.control.value))
            except ValueError:  # past its end: the dates have to change first
                app.toast(t("obj_ended_switch"), error=True)
            app.pop_dialog()
            open_list(app, lat, lon)  # drawn again: the state and the times
        return go

    rows: list[ft.Control] = []
    for e in live:
        off = bool(e.get("off"))
        rows.append(ft.ListTile(
            leading=ft.Switch(value=not off, on_change=flip(e), tooltip=t("obj_on_tip")),
            title=ft.Row([ft.Text(emoji(e["symbol"][:1], e["symbol"][1:]), size=20),
                          ft.Text(e["name"], weight=ft.FontWeight.BOLD)], spacing=8, tight=True),
            subtitle=ft.Text(describe(app, e), size=12),
            opacity=0.55 if off else 1.0,
            on_click=edit(e),
            trailing=ft.Row([ft.IconButton(ft.Icons.MAP_OUTLINED, tooltip=t("show_on_map"), on_click=on_map(e)),
                             ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip=t("obj_delete"),
                                           on_click=lambda _e, n=e["name"]: (
                                               app.pop_dialog(),
                                               confirm_delete(app, n, after=lambda: open_list(app, lat, lon))))],
                            tight=True, spacing=0),
        ))
    if not rows:
        rows.append(ft.Text(t("obj_none"), color=ft.Colors.ON_SURFACE_VARIANT))
    here = (lat, lon) if lat is not None and lon is not None else app.engine.my_position()

    def new(_e) -> None:
        app.pop_dialog()
        open_editor(app, *(here or (0.0, 0.0)))

    actions = [ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())]
    if here:
        actions.insert(0, ft.TextButton(t("obj_new"), icon=ft.Icons.ADD_LOCATION_ALT, on_click=new))
    app.show_dialog(ft.AlertDialog(
        title=ft.Text(t("obj_mine")),
        content=ft.Column([ft.Text(t("obj_about"), size=12, color=ft.Colors.ON_SURFACE_VARIANT), *rows],
                          tight=True, spacing=4, width=480, scroll=ft.ScrollMode.AUTO),
        actions=actions,
    ))
