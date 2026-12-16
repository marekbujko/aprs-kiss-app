"""Who hears us: the digipeaters that repeated our packets and the iGates that took them to the internet, from
the last hour or day, and our last packets each with who passed it on (aprs_kiss_core.hearing)."""

from __future__ import annotations

import asyncio
import time

import flet as ft

from aprs_kiss_core import packetinfo, units

from .base import bearing, distance_km

PERIODS = (3600, 86400)


def _where(app, call: str) -> str:
    """'12.4 km NE' from us to the station, when both places are known."""
    here = app.engine.my_position()
    there = app.engine.station.heard.get(call) or {}
    if not here or there.get("latitude") is None:
        return ""
    km = distance_km(*here, there["latitude"], there["longitude"])
    return f"{units.current.distance_text(km)} {bearing(*here, there['latitude'], there['longitude'])}"


def open_hearing(app, seconds: int = PERIODS[0]) -> None:
    t, engine = app.t, app.engine
    s = engine.hearing.summary(seconds)
    period = ft.SegmentedButton(
        selected=[str(seconds)], allow_empty_selection=False,
        # short on the button (the full words wrapped to two lines on a phone), the words as its tooltip
        segments=[ft.Segment(value=str(p), label=ft.Text("1 h" if p == 3600 else "24 h"),
                             tooltip=t("hear_hour") if p == 3600 else t("hear_day"))
                  for p in PERIODS],
        on_change=lambda e: (app.pop_dialog(), open_hearing(app, int(e.control.selected[0]))))

    def on_map(call: str):
        async def go(_e) -> None:
            entry = engine.station.heard.get(call) or {}
            app.pop_dialog()
            if entry.get("latitude") is not None:
                app.select("map")
                await app.view("map").show_here(entry["latitude"], entry["longitude"], 12)
        return go

    def rows(kind: str, icon) -> list[ft.Control]:
        out = []
        for call, d in sorted(s[kind].items(), key=lambda kv: (-kv[1]["count"], kv[0])):
            known = (engine.station.heard.get(call) or {}).get("latitude") is not None
            meta = [t("hear_times", n=d["count"]), t("hear_last", when=units.current.time_text(d["last"]))]
            if where := _where(app, call):
                meta.append(where)
            out.append(ft.ListTile(
                leading=ft.Icon(icon, color=ft.Colors.PRIMARY), dense=True,
                title=ft.Text(call, weight=ft.FontWeight.BOLD), subtitle=ft.Text(" · ".join(meta), size=12),
                trailing=ft.IconButton(ft.Icons.MAP_OUTLINED, tooltip=t("show_on_map"), on_click=on_map(call))
                if known else None))
        return out or [ft.Text(t("hear_none_" + kind), size=12, italic=True, color=ft.Colors.ON_SURFACE_VARIANT)]

    now = time.time()
    recent = [e for e in reversed(engine.hearing.sent) if now - e["time"] <= seconds][:12]
    packet_rows = []
    for e in recent:
        line = f"{engine.me}>APRS:{e['info']}"
        what = packetinfo.summary({**engine.station._parse(line), "raw": line})[:60] or e["info"][:40]
        heard = [*e["digis"], *e["igates"]]
        packet_rows.append(ft.Column([
            ft.Text(f"{units.current.time_text(e['time'])}  {what}", size=12, font_family="monospace",
                    no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
            ft.Row([ft.Container(ft.Text(c, size=11), padding=ft.Padding.symmetric(horizontal=6, vertical=1),
                                 border_radius=8,
                                 bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN if c in e["digis"]
                                                                else ft.Colors.BLUE)) for c in heard]
                   or [ft.Text(t("hear_nobody"), size=11, italic=True, color=ft.Colors.ERROR)],
                   wrap=True, spacing=4, run_spacing=4),
        ], spacing=3, tight=True))

    head = t("hear_summary", sent=s["sent"], heard=s["heard"])
    content = ft.Column([
        period,
        ft.Text(head, size=13, weight=ft.FontWeight.BOLD),
        ft.Text(t("hear_digis"), size=13, color=ft.Colors.PRIMARY), *rows("digis", ft.Icons.REPEAT),
        ft.Text(t("hear_igates"), size=13, color=ft.Colors.PRIMARY), *rows("igates", ft.Icons.PUBLIC),
        ft.Text(t("hear_packets"), size=13, color=ft.Colors.PRIMARY),
        *(packet_rows or [ft.Text(t("hear_empty"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
        ft.Text(t("hear_about"), size=11, color=ft.Colors.ON_SURFACE_VARIANT),
    ], tight=True, spacing=8, width=520, scroll=ft.ScrollMode.AUTO)
    async def save_mine() -> None:
        """The last day of where we went, every recorded point (my_way.csv), not the map's thinned trail."""
        way = await asyncio.to_thread(app.engine.my_way)
        if len(way) < 2:
            app.toast(t("routes_export_none"), error=True)
            return
        await app.save_track(str(app.engine.me), way, "gpx")

    app.show_dialog(ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.HEARING), ft.Text(t("hear_title"))], spacing=10),
        content=content,
        actions=[*([ft.TextButton(t("trail_mine"), icon=ft.Icons.FILE_DOWNLOAD_OUTLINED,
                                  on_click=lambda _e: app.page.run_task(save_mine))]
                   if len(app.engine.my_track.get("track") or ()) >= 2 or app.engine.way_recorder.path.exists()
                   else []),
                 ft.TextButton(t("hear_refresh"), icon=ft.Icons.REFRESH,
                               on_click=lambda _e: (app.pop_dialog(), open_hearing(app, seconds))),
                 ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
    ))
