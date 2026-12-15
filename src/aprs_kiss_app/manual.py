"""The in-app help: a manual of every screen and every block of Settings, in help/<language>.md (Czech and
English; the other languages read the English one). Each "## " heading is a chapter; a search box keeps the
chapters that have all the words typed (accents do not matter), a list (a menu on a phone) picks one."""

from __future__ import annotations

import asyncio
import logging
import unicodedata
from functools import lru_cache
from importlib import resources
from typing import TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from .app import App

_LOGGER = logging.getLogger(__name__)

LANGUAGES = ("cs", "en")


def plain(text: str) -> str:
    """Lower case without accents: 'nastaveni' finds 'Nastavení'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


@lru_cache(maxsize=4)
def chapters(language: str) -> tuple[tuple[str, str], ...]:
    """((title, markdown), …) from the manual in that language (English when there is none)."""
    lang = language if language in LANGUAGES else "en"
    try:
        text = resources.files("aprs_kiss_app").joinpath(f"help/{lang}.md").read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        _LOGGER.warning("No help in %s", lang)
        return ()
    out: list[tuple[str, str]] = []
    title, body = None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if title:
                out.append((title, "\n".join(body).strip()))
            title, body = line[3:].strip(), []
        elif title is not None:
            body.append(line)
    if title:
        out.append((title, "\n".join(body).strip()))
    return tuple(out)


def find(language: str, query: str) -> list[int]:
    """The chapters (their numbers) that have all the words of `query`; all of them for an empty one."""
    words = plain(query).split()
    return [i for i, (title, body) in enumerate(chapters(language))
            if all(w in plain(title + " " + body) for w in words)]


def chapter_of(language: str, start: str) -> int:
    """The first chapter whose title starts with `start` (0 when none does)."""
    return next((i for i, (title, _b) in enumerate(chapters(language)) if title.startswith(start)), 0)


def settings_chapter(language: str) -> int:
    """The first chapter about Settings."""
    return chapter_of(language, "Nastavení" if language == "cs" else "Settings")


# the blocks of Settings with a chapter each ("Nastavení › Připojení k TNC", "Settings › TNC connection")
SECTION_KEYS = ("app_section", "station", "loc_section", "trk_section", "tnc_section", "aprsis", "digi",
                "messaging_section", "aprsfi_section", "logbook_section", "tak", "bbs", "maps_section", "routes_section",
                "alerts_section",
                "api_section", "appearance_section", "notif_section", "backup_section")


def section_chapter(language: str, title: str) -> int | None:
    """The chapter about the block of Settings called `title` in the app's language (its manual may be the
    English one: the block is found by its text key, then named as the manual names it); None without one."""
    from .i18n import TEXTS  # noqa: PLC0415

    lang = language if language in LANGUAGES else "en"
    names = TEXTS.get(language, {})
    key = next((k for k in SECTION_KEYS if names.get(k, TEXTS["en"].get(k)) == title), None)
    name = (TEXTS[lang][key] if key else title).split(" (")[0]  # "APRS-IS (internet)" is "… › APRS-IS"
    return next((i for i, (t, _b) in enumerate(chapters(lang)) if t.endswith("› " + name)), None)


def open_help(app: App, chapter: int | str = 0, query: str = "") -> None:
    """The manual in a dialog, at a chapter (its number, or the start of its title); with `query`, already
    searched for it (Settings hands over what was typed in its own search)."""
    t = app.t
    lang = t.language if t.language in LANGUAGES else "en"
    all_chapters = chapters(lang)
    if not all_chapters:
        return
    if isinstance(chapter, str):
        chapter = chapter_of(lang, chapter)
    wide = not app.compact
    page_h = app.page.height or 700
    state = {"shown": list(range(len(all_chapters))), "current": chapter}

    async def on_link(e) -> None:
        if str(e.data or "").startswith(("http://", "https://")):
            await ft.UrlLauncher().launch_url(e.data)

    text = ft.Markdown("", selectable=True, extension_set=ft.MarkdownExtensionSet.GITHUB_WEB, on_tap_link=on_link)
    reader = ft.ListView([text], expand=True, padding=ft.Padding.only(right=8))
    heading = ft.Text("", size=17, weight=ft.FontWeight.BOLD)
    nothing = ft.Text(t("help_none"), color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
    toc = ft.ListView(expand=True, spacing=0)
    picker = ft.Dropdown(dense=True, text_size=14, editable=False,
                         on_select=lambda e: show(int(e.control.value)))

    def show(i: int, update: bool = True) -> None:
        state["current"] = i
        title, body = all_chapters[i]
        heading.value, text.value = title, body
        for tile in toc.controls:
            tile.selected = tile.data == i
        picker.value = str(i)
        if update:
            app.page.update()
            app.page.run_task(reader.scroll_to, offset=0, duration=0)  # a new chapter from its top

    def fill(update: bool = True) -> None:
        shown = state["shown"]
        toc.controls = [ft.ListTile(title=ft.Text(all_chapters[i][0], size=13), data=i, dense=True,
                                    key=ft.ScrollKey(f"ch{i}"),
                                    selected=i == state["current"], content_padding=ft.Padding.symmetric(horizontal=8),
                                    on_click=lambda e: show(e.control.data)) for i in shown]
        picker.options = [ft.DropdownOption(key=str(i), text=all_chapters[i][0]) for i in shown]
        nothing.visible = not shown
        if shown and state["current"] not in shown:
            show(shown[0], update=False)
        if update:
            app.page.update()

    def searched(e) -> None:
        state["shown"] = find(lang, e.control.value or "")
        fill()

    search = ft.TextField(hint_text=t("help_search"), prefix_icon=ft.Icons.SEARCH, dense=True, text_size=14,
                          content_padding=ft.Padding.symmetric(horizontal=10, vertical=10), on_change=searched)
    if query.strip():
        search.value = query
        state["shown"] = find(lang, query) or state["shown"]
    if state["shown"] and chapter not in state["shown"]:
        chapter = state["shown"][0]
    fill(update=False)
    show(chapter, update=False)
    page = ft.Column([heading, nothing, reader], expand=True, spacing=8)
    if wide:
        body = ft.Row([ft.Container(toc, width=230), ft.VerticalDivider(width=1), page], expand=True,
                      vertical_alignment=ft.CrossAxisAlignment.START)
    else:
        body = ft.Column([picker, page], expand=True, spacing=8,
                         horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    async def to_chapter() -> None:  # the list scrolled to the open chapter (Settings opens far down)
        await asyncio.sleep(0.4)
        try:
            await toc.scroll_to(scroll_key=f"ch{state['current']}", duration=300)
        except Exception:  # noqa: BLE001 - closed already, or not on the screen (a phone has the menu)
            pass

    app.show_dialog(ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.HELP_OUTLINE, color=ft.Colors.PRIMARY), ft.Text(t("help"))], spacing=10),
        content=ft.Container(ft.Column([search, body], expand=True, spacing=8),
                             width=860 if wide else 600, height=max(320, page_h - (180 if wide else 140))),
        content_padding=ft.Padding.only(left=16, right=16, top=12, bottom=4) if not wide else None,
        actions=[ft.TextButton(t("close"), on_click=lambda _e: app.pop_dialog())],
    ))
    if wide and state["current"]:
        app.page.run_task(to_chapter)
