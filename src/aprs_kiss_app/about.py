"""The About dialog: what the app is, version, links, author."""

from __future__ import annotations

from importlib import resources
from typing import TYPE_CHECKING

import flet as ft

from aprs_kiss_core.config import VERSION_LABEL

from . import distribution
from .views.base import clock, walkie_talkie

if TYPE_CHECKING:
    from .app import App

REPO = "https://github.com/michalsiman/aprs-kiss-app"
LINKS = [
    # (text key, icon, url)
    ("about_source", ft.Icons.CODE, REPO),
    ("about_issues", ft.Icons.BUG_REPORT_OUTLINED, f"{REPO}/issues"),
    ("about_releases", ft.Icons.NEW_RELEASES_OUTLINED, f"{REPO}/releases"),
    ("about_firmware", ft.Icons.MEMORY, "https://github.com/armel/uv-k1-k5v3-firmware-custom"),
    ("about_kiss_app", "walkie",
     "https://github.com/armel/uv-k1-k5v3-firmware-custom/wiki/App-KISS-TNC"),
    ("about_ha", ft.Icons.HOME_OUTLINED, "https://github.com/michalsiman/aprs-kiss-ha"),
    ("about_mesnet", ft.Icons.CHAT_OUTLINED, "https://github.com/ia5krohrc/mesnet-protocol"),
]
AUTHOR_URL = "https://ok1sim.cz/"


def logo(size: int = 72) -> ft.Control:
    """The app's icon (also the first start's splash)."""
    try:
        data = resources.files("aprs_kiss_app").joinpath("icon.png").read_bytes()
        return ft.Image(src=data, width=size, height=size)
    except (FileNotFoundError, OSError):
        return ft.Icon(ft.Icons.CELL_TOWER, size=size)


def _icon() -> ft.Control:
    return logo(72)


def _link(text: str, icon, url: str) -> ft.Control:
    if icon == "walkie":  # a radio: our handheld drawing (Material has none)
        return ft.TextButton(content=ft.Row([walkie_talkie(ft.Colors.PRIMARY, 18), ft.Text(text)], spacing=8, tight=True),
                             url=url, tooltip=url, style=ft.ButtonStyle(alignment=ft.Alignment.CENTER_LEFT))
    return ft.TextButton(text, icon=icon, url=url, tooltip=url,
                         style=ft.ButtonStyle(alignment=ft.Alignment.CENTER_LEFT))


def _update_text(app: App) -> tuple[str, str | None]:
    """(text, colour) describing the last check for a new version."""
    t = app.t
    st = app.update_state
    if st.available:
        return t("update_available", version=st.latest), ft.Colors.PRIMARY
    if not st.last_check:
        return t("update_never"), ft.Colors.ON_SURFACE_VARIANT
    when = t("update_checked", when=clock(st.last_check))
    if st.error:
        return f"{t('update_failed')} ({when}).", ft.Colors.ON_SURFACE_VARIANT
    return f"{t('update_none')} ({when})", ft.Colors.ON_SURFACE_VARIANT


def show_about(app: App) -> None:
    t = app.t
    small = ft.Colors.ON_SURFACE_VARIANT
    text, color = _update_text(app)
    update_text = ft.Text(text, size=13, color=color)
    update_link = ft.TextButton(t("update_download" if app.android else "update_show"), icon=ft.Icons.NEW_RELEASES,
                                visible=app.update_state.available,
                                on_click=lambda _e: app.page.run_task(app._open_release))

    async def check_now(e) -> None:
        e.control.disabled = True
        update_text.value = "…"
        app.page.update()
        await app.check_updates(force=True)
        update_text.value, update_text.color = _update_text(app)
        update_link.visible = app.update_state.available
        e.control.disabled = False
        app.page.update()
    content = ft.Column(
        [
            ft.Row(
                [
                    _icon(),
                    ft.Column([
                        ft.Text("APRS & Packet", size=22, weight=ft.FontWeight.BOLD),
                        ft.Text(t("about_version", version=VERSION_LABEL), color=small),
                    ], spacing=2, tight=True),
                ],
                spacing=16,
            ),
            ft.Row([update_text, update_link,
                    ft.TextButton(t("update_check_now"), icon=ft.Icons.REFRESH, on_click=check_now)],
                   wrap=True, spacing=4, visible=not distribution.store_updates()),  # Google Play updates it
            ft.Text(t("about_what")),
            ft.Text(t("about_radio"), color=small, size=13),
            ft.Divider(height=8),
            *[_link(t(key), icon, url) for key, icon, url in LINKS
              if not (key == "about_releases" and distribution.store_updates())],
            ft.Divider(height=8),
            ft.Text(t("about_author"), weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Text("Michal Šiman, OK1SIM"),
                ft.TextButton("ok1sim.cz", icon=ft.Icons.PUBLIC, url=AUTHOR_URL),
            ], wrap=True, spacing=4),
            ft.Text(t("about_coauthor"), weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Text("Russell, KV4S"),
                ft.TextButton("GitHub", icon=ft.Icons.CODE, url="https://github.com/Russell-KV4S"),
            ], wrap=True, spacing=4),
            ft.Row([
                ft.Text("William McKeehan, KI4HDU"),
                ft.TextButton("GitHub", icon=ft.Icons.CODE, url="https://github.com/mckeehan"),
            ], wrap=True, spacing=4),
            ft.Text(t("about_contact"), size=13, color=small),
            ft.Text(t("about_together"), size=13, color=small),
            ft.Text(t("about_thanks"), size=13),
            ft.Divider(height=8),
            ft.Text(t("about_licence"), size=12, color=small),
            ft.Text(f"{t('about_data')}: {app.folder}", size=12, color=small, selectable=True),
        ],
        tight=True,
        spacing=6,
        width=480,
        scroll=ft.ScrollMode.AUTO,
    )
    async def copy_log(_e) -> None:
        """The end of the log (what went on lately) to the clipboard, to paste into a message or an e-mail."""
        try:
            lines = (app.folder / "app.log").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        await ft.Clipboard().set(f"APRS & Packet {VERSION_LABEL}\n" + "\n".join(lines[-400:]))
        app.toast(t("log_copied", n=min(len(lines), 400)))

    app.show_dialog(ft.AlertDialog(
        content=content,
        actions=[ft.TextButton(t("log_copy"), icon=ft.Icons.BUG_REPORT_OUTLINED, on_click=copy_log),
                 ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
    ))
