"""Our APRS objects in the UI: making or changing one (from the map's menu or a station's card), the list of
ours, deleting one. The sending and the repeats are the engine's (aprs_kiss_core.objects)."""

from __future__ import annotations

import logging
import os
import time

import flet as ft

from aprs_kiss_core import area as area_mod
from aprs_kiss_core import objects as obj
from aprs_kiss_core import maptags, repeater, units, wxnow
from aprs_kiss_core.engine import TransmitRefused
from aprs_kiss_core.parser import parse

from ..symbols import SYMBOLS, emoji, picture
from .base import ViaPicker, field_label, insert_text, template_menu

log = logging.getLogger(__name__)

DEFAULT_SYMBOL = "/r"  # a repeater: what objects are most often
LOOK_KEY = "obj-preview"  # the preview box, scrolled to with a reason why not
WIDTH = 560  # the dialog's fields: three of the frequency row side by side, also with a larger text
AREA_ICONS = {"circle": ft.Icons.CIRCLE_OUTLINED, "ellipse": ft.Icons.CIRCLE_OUTLINED,
              "box": ft.Icons.CROP_SQUARE, "triangle": ft.Icons.CHANGE_HISTORY,
              "line_right": ft.Icons.SOUTH_EAST, "line_left": ft.Icons.SOUTH_WEST}


def area_text(t, a: area_mod.Area, lat: float) -> str:
    """'Box (filled), red (bright), 2.4 km × 1.6 km'; a circle its radius, a line its corridor."""
    name, high, _hex = area_mod.COLORS[a.color]
    shape = t(f"area_{a.shape}") + (f" ({t('area_filled')})" if a.filled else "")
    color = f"{t(f'area_c_{name}')} ({t('area_high') if high else t('area_low')})"
    h, w = area_mod.size_of(a, lat)
    u = units.current
    if a.shape == "circle":
        size = t("area_radius_is", d=u.distance_text(h / 1000))
    elif a.shape in ("ellipse", "triangle"):
        size = f"{u.distance_text(2 * w / 1000)} × {u.distance_text((2 if a.shape == 'ellipse' else 1) * h / 1000)}"
    else:
        size = f"{u.distance_text(w / 1000)} × {u.distance_text(h / 1000)}"
    out = f"{shape}, {color}, {size}"
    if a.corridor:
        out += ", " + t("area_corridor_is", d=u.distance_text(a.corridor * area_mod.MILE_M / 1000))
    return out


def _may_overflow(app, height: float) -> bool:
    """Might a dialog's content of about `height` px (at the usual text size) not fit? Always on a phone or a
    narrow window (the rows wrap, a keyboard takes half the screen); on a computer when the window is too low for
    it, with a margin."""
    page = app.page
    if app.mobile or app.compact or (page.width or 0) < WIDTH + 160:
        return True
    scale = getattr(app.view("map"), "text_scale", 1.0) or 1.0  # a larger text (measured by the map)
    return height * scale + 80 > (page.height or 800) - 190  # the title, the buttons, the margins


def as_heard(app, v: dict, wx: str | None = None) -> dict:
    """Ours as another station will hold it once heard: the packet we would send, read back by our own parser
    (its symbol, comment, frequency, area), in the shape of a heard station's entry."""
    me = str(app.engine.me or "N0CALL")
    p = parse(f"{me}>APRS:{obj.entry_info(v, wx=wx)}")
    now = time.time()
    e = {"call": v["name"], "object_of": me, "latitude": v["lat"], "longitude": v["lon"], "last_heard": now,
         "last_is": now, "count": 1}
    for k in ("symbol", "symbol_table", "comment", "weather", "area"):
        if p.get(k) not in (None, "", {}):
            e[k] = p[k]
    return e


def tag_line(app, e: dict) -> str | None:
    """The second line of its tag on the map: a repeater's frequency, or the chosen station tags."""
    return repeater.label(e) or maptags.line(e, maptags.chosen(app.engine.config.map_tag_fields), time.time())


def symbol_view(table: str | None, code: str | None, size: int = 28) -> ft.Control:
    """Its symbol as the map draws it: the aprs.fi picture, else the emoji."""
    pic = picture(table, code)
    if pic:
        base, overlay = pic
        images = [ft.Image(src=base, width=size, height=size, fit=ft.BoxFit.CONTAIN)]
        if overlay:
            images.append(ft.Image(src=overlay, width=size, height=size, fit=ft.BoxFit.CONTAIN))
        return ft.Stack(images, width=size, height=size)
    return ft.Text(emoji(table, code), size=size * 0.7)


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


def open_editor(app, lat: float, lon: float, entry: dict | None = None, draft: dict | None = None) -> None:
    """The dialog for a new object at (lat, lon), or for one of ours (`entry`): its position can be typed
    too. Sending it puts it on the air at once; then it repeats by itself. `draft`: what the fields said before
    a look at the map (an area's preview), back in them."""
    t, engine = app.t, app.engine
    e = {**(entry or {}), **(draft or {})}
    lang_index = 3 if t.language == "cs" else 2
    sym = e.get("symbol") or DEFAULT_SYMBOL
    sym_opts = [ft.DropdownOption(key=s[0], text=f"{s[1]}  {s[lang_index]} ({s[0]})") for s in SYMBOLS]
    if not any(s[0] == sym for s in SYMBOLS):
        sym_opts.insert(0, ft.DropdownOption(key=sym, text=f"{emoji(sym[:1], sym[1:])}  {sym}"))
    name = ft.TextField(label=t("obj_name"), value=e.get("name", ""), max_length=obj.NAME_MAX, width=200,
                        capitalization=ft.TextCapitalization.CHARACTERS, autofocus=not entry, hint_text="OK0XYZ")
    symbol = ft.Dropdown(label=t("symbol"), value=sym, width=300, options=sym_opts)
    mhz = ft.TextField(label=t("obj_mhz"), value=_plain(e.get("mhz")), width=190, hint_text="145.600",
                       keyboard_type=ft.KeyboardType.NUMBER)
    tone = ft.TextField(label=t("obj_tone"), value=_plain(e.get("tone")), width=150, hint_text="88.5",
                        keyboard_type=ft.KeyboardType.NUMBER)
    offset = ft.TextField(label=t("obj_offset"), value=_plain(e.get("offset_khz")), width=180, hint_text="-600",
                          keyboard_type=ft.KeyboardType.NUMBER)
    # room for the templates' button beside it, inside the dialog
    comment = ft.TextField(label=t("obj_comment"), value=e.get("comment", ""), max_length=obj.COMMENT_MAX,
                           width=WIDTH - 48)
    wx_file = ft.TextField(label=t("obj_wx_file"), value=e.get("wx_file") or "", width=WIDTH,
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

    area = AreaFields(app, e)
    preview = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT, font_family="monospace", selectable=True)
    # how others will see it: its symbol, name and tag as on a map, before anything is sent
    look_symbol = ft.Container(width=30, height=30, alignment=ft.Alignment.CENTER)
    look_name = ft.Text(weight=ft.FontWeight.BOLD)
    look_sub = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    look_owner = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    # above the preview's button: where it was tapped, in view also in a phone's scrolled dialog
    error = ft.Text(color=ft.Colors.ERROR, visible=False)
    show_button = ft.OutlinedButton(t("obj_on_map"), icon=ft.Icons.MAP_OUTLINED)
    look = ft.Container(
        ft.Column([
            ft.Text(t("obj_preview"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            error,
            ft.Row([look_symbol, ft.Column([look_name, look_sub, look_owner], spacing=0, tight=True, expand=True),
                    show_button], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            preview], spacing=6, tight=True),
        padding=10, border_radius=8, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT), key=ft.ScrollKey(LOOK_KEY))
    body = ft.Column(tight=True, spacing=10, width=WIDTH)

    def values() -> dict:
        """What the fields say; ValueError (with a message for the user) when something is wrong."""
        try:
            la, lo = _number(lat_f.value), _number(lon_f.value)
            f, tn, off = _number(mhz.value), _number(tone.value), _number(offset.value)
        except ValueError:
            raise ValueError(t("obj_bad_number")) from None
        if la is None or lo is None:
            raise ValueError(t("obj_bad_number"))
        shape = area.value(la)  # first: its "sent as" sizes show while the name is still missing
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
        return {"area": shape, "name": clean, "lat": la, "lon": lo,
                "symbol": area_mod.SYMBOL if shape else symbol.value or DEFAULT_SYMBOL,
                "comment": comment.value or "", "mhz": f, "tone": tn, "offset_khz": off,
                "minutes": int(every.value or obj.DEFAULT_MINUTES), "start": start, "until": until,
                "wx_file": (wx_file.value or "").strip() or None}

    def show_look(v: dict | None, wx: str | None) -> None:
        """The preview box: as heard from the packet (with a name still missing, what the fields say)."""
        if v:
            h = as_heard(app, v, wx)
            look_symbol.content = symbol_view(h.get("symbol_table"), h.get("symbol"))
            look_name.value = h["call"]
            shape = area_mod.Area.from_dict(h.get("area"))
            look_sub.value = " · ".join(x for x in (area_text(t, shape, v["lat"]) if shape else None,
                                                    tag_line(app, h), h.get("comment")) if x)
            look_owner.value = t("object_of", call=h["object_of"])
        else:
            sym = area_mod.SYMBOL if area.switch.value else obj.WX_SYMBOL if (wx_file.value or "").strip() \
                else symbol.value or DEFAULT_SYMBOL
            look_symbol.content = symbol_view(sym[:1], sym[1:])
            look_name.value = (name.value or "").strip().upper() or t("obj_name")
            look_sub.value = (comment.value or "").strip()
            look_owner.value = t("object_of", call=str(engine.me or ""))
        look_sub.visible = bool(look_sub.value)

    def fit() -> None:
        """Scrolled whenever it may not fit; never a fixed height (the dialog bounds a scrolled column itself, also
        when a phone's keyboard comes up). Not scrolled only on a computer's window that surely holds it all:
        there a scrolled column would stretch the dialog to the window's height, an empty band under the fields."""
        body.height = None
        body.scroll = ft.ScrollMode.AUTO if _may_overflow(app, 650 + (230 if area.switch.value else 0)
                                                          + (80 if wx_file.visible else 0)
                                                          + (30 if error.visible else 0)) else None

    def update_preview(_e=None) -> None:
        v, wx = None, None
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
            symbol.disabled = bool(v["wx_file"]) or bool(v["area"])
            if v["area"] and v["wx_file"]:
                raise ValueError(t("area_not_wx"))
            comment.max_length = obj.comment_room(v)  # an area's extension takes 7 of the 43
            preview.value = obj.entry_info(v, wx=wx)
            error.visible = False
        except ValueError as err:
            v = None
            preview.value = ""
            error.value, error.visible = str(err), bool((name.value or "").strip())
        preview.visible = bool(preview.value)
        show_look(v, wx)
        fit()
        app.page.update()

    for c in (name, mhz, tone, offset, comment, wx_file, lat_f, lon_f, start_f, until_f):
        c.on_change = update_preview
    area.on_change = update_preview
    for c in (symbol, every):
        c.on_select = update_preview

    async def refused(text: str) -> None:
        """Why not: above the preview's button, scrolled into view (a message bar would sit behind the dialog)."""
        error.value, error.visible = text, True
        fit()
        app.page.update()
        if body.scroll:
            await body.scroll_to(scroll_key=LOOK_KEY, duration=250)

    async def send(_e) -> None:
        try:
            v = values()
        except ValueError as err:
            await refused(str(err))
            return
        if v["minutes"] < obj.MIN_RADIO_MINUTES and via.value() != "internet":
            await refused(t("obj_often_radio", n=obj.MIN_RADIO_MINUTES))
            return
        renamed = entry and entry["name"] != v["name"]
        if not entry and engine.objects.get(v["name"]):
            await refused(t("obj_name_taken", name=v["name"]))
            return
        try:
            await engine.send_object(
                v["name"], v["lat"], v["lon"], v["symbol"], v["comment"], mhz=v["mhz"], tone=v["tone"],
                offset_khz=v["offset_khz"], via=via.value(), minutes=v["minutes"],
                replaces=entry["name"] if renamed else None, start=v["start"], until=v["until"], wx_file=v["wx_file"],
                area=v["area"])
        except TransmitRefused:  # said in the dialog: a message bar would sit behind it
            await refused(t("tx_refused"))
            return
        except (ConnectionError, ValueError, OSError) as err:
            log.warning("Object not sent: %s", err)
            await refused(f"{t('not_sent')}: {err}")
            return
        app.view("map").preview_object_off()
        app.pop_dialog()
        later = v["start"] and v["start"] > time.time()
        app.toast(t("obj_scheduled", name=v["name"], when=u.date_text(v["start"])) if later
                  else t("obj_sent", name=v["name"]))
        app.page.update()

    async def on_map(_e) -> None:
        """The object on the map before it is sent, as others will see it (an area's shape dashed): the dialog
        away, and a way back to it with what the fields said."""
        wx = None
        try:
            v = values()
            if v["area"] and v["wx_file"]:
                raise ValueError(t("area_not_wx"))
            if v["wx_file"]:
                v["symbol"] = obj.WX_SYMBOL
                try:
                    wx = wxnow.read(v["wx_file"])
                except ValueError:
                    pass
            heard = as_heard(app, v, wx)
        except Exception as err:  # noqa: BLE001 - said, never a tap that does nothing
            if not isinstance(err, ValueError):
                log.exception("Object preview failed")
            await refused(str(err) or type(err).__name__)
            return
        app.pop_dialog()
        app.select("map")
        view = app.view("map")
        try:
            await view.preview_object(heard)
        except Exception as err:  # noqa: BLE001
            log.exception("Object preview on the map failed")
            app.toast(str(err) or type(err).__name__, error=True)  # the dialog is closed by now: seen
        back = {"done": False}

        def again(_e=None) -> None:
            back["done"] = True
            open_editor(app, v["lat"], v["lon"], entry, draft=v)

        def gone(_e=None) -> None:
            if not back["done"]:
                view.preview_object_off()

        # kept until closed (persist): there is time to look round the map
        app.show_dialog(ft.SnackBar(ft.Text(t("obj_preview_shown", name=v["name"])),
                                    action=ft.SnackBarAction(label=t("obj_back"), on_click=again),
                                    on_dismiss=gone, persist=True, show_close_icon=True,
                                    behavior=ft.SnackBarBehavior.FLOATING, width=520))

    def cancel(_e) -> None:
        app.view("map").preview_object_off()
        app.pop_dialog()

    show_button.on_click = on_map
    actions = [ft.TextButton(t("cancel"), on_click=cancel)]
    if entry:
        actions.insert(0, ft.TextButton(t("obj_delete"), icon=ft.Icons.DELETE_OUTLINE,
                                        style=ft.ButtonStyle(color=ft.Colors.ERROR),
                                        on_click=lambda _e: (app.pop_dialog(),
                                                             confirm_delete(app, entry["name"]))))
    actions.append(ft.FilledButton(t("obj_send"), icon=ft.Icons.ADD_LOCATION_ALT, on_click=send))
    body.controls = [
        ft.Text(t("obj_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Row([name, symbol], wrap=True, vertical_alignment=ft.CrossAxisAlignment.START),
        ft.Row([mhz, tone, offset], wrap=True),
        ft.Row([comment, template_menu(app, lambda s: (insert_text(app, comment, s), update_preview()))],
               spacing=0, vertical_alignment=ft.CrossAxisAlignment.START),
        wx_file, wx_hint,
        ft.Row([lat_f, lon_f], wrap=True),
        area.control,
        ft.Row([ft.Row([start_f, calendar(start_f, False)], spacing=0, tight=True),
                ft.Row([until_f, calendar(until_f, True)], spacing=0, tight=True)], wrap=True),
        ft.Text(t("obj_dates_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Row([every, ft.Text(t("via"), size=13, visible=via.control.visible), via.control], wrap=True,
               vertical_alignment=ft.CrossAxisAlignment.CENTER),
        look,
    ]
    app.show_dialog(ft.AlertDialog(
        title=ft.Text(t("obj_edit") if entry else t("obj_new")),
        content=body,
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


def _list_icon(e: dict) -> ft.Control:
    """An area object its shape in its colour; the others their symbol."""
    a = area_mod.Area.from_dict(e.get("area"))
    if a:
        return ft.Icon(AREA_ICONS.get(a.shape, ft.Icons.CROP_SQUARE), color=a.hex, size=22)
    return ft.Text(emoji(e["symbol"][:1], e["symbol"][1:]), size=20)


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
            title=ft.Row([_list_icon(e),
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
    # scrolled only when they do not fit: a scrolled column stretches the dialog to the window's height
    long = _may_overflow(app, 80 + len(rows) * 72)
    app.show_dialog(ft.AlertDialog(
        title=ft.Text(t("obj_mine")),
        content=ft.Column([ft.Text(t("obj_about"), size=12, color=ft.Colors.ON_SURFACE_VARIANT), *rows],
                          tight=True, spacing=4, width=480, scroll=ft.ScrollMode.AUTO if long else None),
        actions=actions,
    ))


# ─── an area object (APRS12c ch. 11): its shape, colour, fill and size ─────────

def _shape_size(shape: str, lat: float, a: area_mod.Area) -> tuple[float, float]:
    """(the first, the second size field) in metres as the dialog asks them: a circle's radius; an ellipse's,
    box's and triangle's height and width; a line's extent down and across."""
    h, w = area_mod.size_of(a, lat)
    if shape == "circle":
        return h, 0.0
    if shape == "ellipse":
        return 2 * h, 2 * w
    if shape == "triangle":
        return h, 2 * w
    return h, w


class AreaFields:
    """The area part of the object dialog: a switch, then the shape, colour, fill, size (in the user's unit) and
    a line's corridor. `value(lat)` is the area to send, None when the switch is off."""

    def __init__(self, app, e: dict) -> None:
        t, u = app.t, units.current
        self.t, self.u = t, u
        self.on_change = None
        old = area_mod.Area.from_dict(e.get("area"))
        lat = float(e.get("lat") or 0)
        shape = old.shape if old else "circle"
        self.switch = ft.Switch(label=t("area_obj"), value=old is not None, on_change=self._changed)
        self.shape = ft.Dropdown(label=t("area_shape"), value=shape, width=230, options=[
            ft.DropdownOption(key=s, text=t(f"area_{s}")) for s in area_mod.SHAPES], on_select=self._changed)
        self.color = ft.Dropdown(label=t("area_color"), value=str(old.color if old else 4), width=230, options=[
            ft.DropdownOption(key=str(i), text=f"{t(f'area_c_{c[0]}')} ({t('area_high') if c[1] else t('area_low')})",
                              leading_icon=ft.Icon(ft.Icons.CIRCLE, color=c[2]))
            for i, c in enumerate(area_mod.COLORS)], on_select=self._changed)
        self.filled = ft.Checkbox(label=t("area_filled"), value=bool(old and old.filled), on_change=self._changed)
        one = u.to_km(1) * 1000  # a new one: 1 km or 1 mi
        first, second = _shape_size(shape, lat, old) if old else (one, one)
        unit = u.unit
        self.first = ft.TextField(value=self._dist(first), width=150, suffix=unit, on_change=self._changed,
                                  keyboard_type=ft.KeyboardType.NUMBER)
        self.second = ft.TextField(value=self._dist(second) if second else self._dist(first), width=150,
                                   suffix=unit, on_change=self._changed, keyboard_type=ft.KeyboardType.NUMBER)
        self.corridor = ft.TextField(label=t("area_corridor"), width=200, suffix=unit, on_change=self._changed,
                                     keyboard_type=ft.KeyboardType.NUMBER, hint_text="0",
                                     value=self._dist(old.corridor * area_mod.MILE_M) if old and old.corridor else "")
        self.anchor = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.fields = ft.Column([
            ft.Row([self.shape, self.color], wrap=True),
            ft.Row([self.first, self.second, self.corridor, self.filled], wrap=True,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            self.anchor], tight=True, spacing=8)
        self.control = ft.Column([self.switch, self.fields], tight=True, spacing=8)
        self._layout()

    def _dist(self, metres: float) -> str:
        """Metres in the user's unit, as typed: '1.2' (km or mi)."""
        return f"{round(self.u.from_km(metres / 1000), 3):g}"

    def _metres(self, field: ft.TextField) -> float:
        text = (field.value or "").strip().replace(",", ".").replace(" ", "")
        return self.u.to_km(float(text)) * 1000 if text else 0.0

    def _layout(self) -> None:
        t = self.t
        shape = self.shape.value or "circle"
        self.fields.visible = bool(self.switch.value)
        line = shape in ("line_right", "line_left")
        self.first.label = t("area_radius") if shape == "circle" else t("area_down") if line else t("area_height")
        self.second.label = t("area_across") if line else t("area_base") if shape == "triangle" else t("area_width")
        self.second.visible = shape != "circle"
        self.corridor.visible = line
        self.filled.visible = shape in area_mod.FILLABLE
        self.anchor.value = t(f"area_anchor_{'line' if line else shape}")

    def _changed(self, _e=None) -> None:
        self._layout()
        if self.on_change:
            self.on_change()

    def value(self, lat: float) -> dict | None:
        """The area as sent; ValueError (with words for the user) for a wrong size."""
        self._sent(None)
        if not self.switch.value:
            return None
        t = self.t
        shape = self.shape.value or "circle"
        try:
            first, second = self._metres(self.first), self._metres(self.second)
            corridor_m = self._metres(self.corridor) if self.corridor.visible else 0.0
        except ValueError:
            raise ValueError(t("obj_bad_number")) from None
        if first <= 0 or (shape != "circle" and second <= 0) or corridor_m < 0:
            raise ValueError(t("area_bad_size"))
        if shape == "ellipse":
            height, width = first / 2, second / 2
        elif shape == "triangle":
            height, width = first, second / 2
        else:
            height, width = first, second
        dlat, dlon = area_mod.from_size(shape, lat, height, width)
        corridor = max(1, round(corridor_m / area_mod.MILE_M)) if corridor_m else None
        try:
            a = area_mod.encode(shape, int(self.color.value or 0), bool(self.filled.value), dlat, dlon, corridor)
        except ValueError:
            biggest = area_mod.max_degrees() * area_mod.DEG_M / 1000
            raise ValueError(t("area_too_big", d=self.u.distance_text(biggest))) from None
        self._sent(a, lat)
        return a.as_dict()

    def _sent(self, a: area_mod.Area | None, lat: float = 0.0) -> None:
        """Under each size, the size as sent: the spec has only so many steps (0.5 mi goes as 0.41 mi), a
        corridor whole miles."""
        first = second = 0.0
        if a:
            first, second = _shape_size(a.shape, lat, a)

        def sent(m: float) -> str | None:
            return self.t("area_sent_as", d=self.u.distance_text(m / 1000)) if m else None
        self.first.helper = sent(first)
        self.second.helper = sent(second)
        self.corridor.helper = sent(a.corridor * area_mod.MILE_M) if a and a.corridor else None
