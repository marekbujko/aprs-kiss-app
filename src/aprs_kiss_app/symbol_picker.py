"""The icon (APRS symbol) picker, the same for our own station (Settings › Station, each profile) and for an
object: a field showing the chosen icon that opens a dialog with the whole symbol set (primary and alternate
tables), a search by name (English or Czech) or code, and an overlay character for the alternate table's
symbols (APRS12c: the overlay takes the place of the table's "\\", so "3>" is the alternate car with a 3)."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from .legend import symbol_icon
from .symbols import OVERLAYS, join_symbol, search, split_symbol, symbol_info, takes_overlay

NO_OVERLAY = "-"


def describe(symbol: str, language: str) -> tuple[str, str]:
    """(emoji, name) of a symbol for the field and the list: 'Car (overlay 3)' for an overlaid one."""
    if len(symbol or "") != 2:
        return "📍", symbol or ""
    pic, name, _known = symbol_info(symbol[0], symbol[1], language)
    return pic, name or symbol


class SymbolPicker:
    """`control` goes in the form; `value` is the symbol as it is sent ('/>', '\\>', '3>', 'I&')."""

    def __init__(self, app, value: str, on_change: Callable | None = None, label: str | None = None,
                 width: float = 330) -> None:
        self.app, self.on_change = app, on_change
        t = app.t
        self._value = value if len(value or "") == 2 else "/-"
        self._icon = ft.Container(width=28, height=28, alignment=ft.Alignment.CENTER)
        self._name = ft.Text(no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
        self._code = ft.Text(size=11, color=ft.Colors.ON_SURFACE_VARIANT, font_family="monospace")
        self.control = ft.Container(
            ft.Column([
                ft.Text(label or t("symbol"), size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row([self._icon, ft.Column([self._name, self._code], spacing=0, tight=True, expand=True),
                        ft.Icon(ft.Icons.ARROW_DROP_DOWN, color=ft.Colors.ON_SURFACE_VARIANT)],
                       spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ], spacing=2, tight=True),
            width=width, padding=ft.Padding.symmetric(horizontal=10, vertical=4), border_radius=4,
            border=ft.Border.all(1, ft.Colors.OUTLINE), ink=True, on_click=self._open, tooltip=t("sym_pick"),
        )
        self._show()

    # the field

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, symbol: str) -> None:
        self._value = symbol
        self._show()

    @property
    def disabled(self) -> bool:
        return bool(self.control.disabled)

    @disabled.setter
    def disabled(self, off: bool) -> None:
        self.control.disabled = off
        self.control.opacity = 0.5 if off else 1.0

    def _show(self) -> None:
        pic, name = describe(self._value, self.app.t.language)
        self._icon.content = symbol_icon(self.app, self._value[:1], self._value[1:], pic, size=26)
        self._name.value = name
        self._code.value = self._value

    # the dialog

    def _open(self, _e=None) -> None:
        app, t = self.app, self.app.t
        lang = t.language
        base, overlay = split_symbol(self._value)
        state = {"base": base, "overlay": overlay, "hits": search("", lang)}

        big = ft.Container(width=48, height=48, alignment=ft.Alignment.CENTER)
        what = ft.Text(weight=ft.FontWeight.BOLD)
        code = ft.Text(size=12, font_family="monospace", color=ft.Colors.ON_SURFACE_VARIANT)
        ov = ft.Dropdown(label=t("sym_overlay"), width=150, dense=True,
                         options=[ft.DropdownOption(key=NO_OVERLAY, text=t("sym_no_overlay")),
                                  *(ft.DropdownOption(key=c, text=c) for c in OVERLAYS)])
        ov_hint = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True)
        query = ft.TextField(label=t("sym_search"), prefix_icon=ft.Icons.SEARCH, autofocus=True, dense=True)
        nothing = ft.Text(t("sym_none_found"), color=ft.Colors.ON_SURFACE_VARIANT, visible=False)

        def chosen() -> str:
            return join_symbol(state["base"], state["overlay"])

        def pick(key: str):
            def go(_e=None) -> None:
                state["base"], state["overlay"] = split_symbol(key)  # 'I&' brings its overlay, others none
                refresh()
            return go

        tiles: dict[str, ft.ListTile] = {}
        for key in state["hits"]:
            pic, name = describe(key, lang)
            tiles[key] = ft.ListTile(
                leading=ft.Container(symbol_icon(app, key[0], key[1], pic, size=28), width=32, height=32,
                                     alignment=ft.Alignment.CENTER),
                title=ft.Text(name), subtitle=ft.Text(key, font_family="monospace", size=11),
                dense=True, on_click=pick(key),
                selected_tile_color=ft.Colors.with_opacity(0.14, ft.Colors.PRIMARY))
        listing = ft.ListView(list(tiles.values()), height=320, spacing=0)

        def refresh() -> None:
            sym = chosen()
            pic, name = describe(sym, lang)
            big.content = symbol_icon(app, sym[0], sym[1], pic, size=44)
            what.value, code.value = name, sym
            ok = takes_overlay(state["base"])
            ov.disabled = not ok
            ov.value = state["overlay"] or NO_OVERLAY
            ov_hint.value = t("sym_overlay_hint") if ok else t("sym_overlay_none")
            for key, tile in tiles.items():
                tile.selected = key in (sym, state["base"])
            app.page.update()

        async def overlay_changed(_e) -> None:
            state["overlay"] = "" if ov.value in (None, NO_OVERLAY) else ov.value
            refresh()
            await query.focus()  # the menu keeps the focus otherwise, and the next tap (OK) only takes it away

        def filtered(_e=None) -> None:
            hits = state["hits"] = search(query.value or "", lang)
            listing.controls = [tiles[k] for k in hits]
            nothing.visible = not hits
            app.page.update()

        def submitted(_e) -> None:  # Enter: the first one found
            if state["hits"]:
                pick(state["hits"][0])()

        def done(_e) -> None:
            app.pop_dialog()
            self.value = chosen()
            if self.on_change:
                self.on_change(None)
            app.page.update()

        ov.on_select = overlay_changed
        query.on_change = filtered
        query.on_submit = submitted
        app.show_dialog(ft.AlertDialog(
            title=ft.Text(t("sym_pick")),
            content=ft.Column([
                ft.Row([big, ft.Column([what, code], spacing=0, tight=True, expand=True)], spacing=12,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([ov, ov_hint], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                query, nothing, listing,
            ], tight=True, spacing=10, width=460),
            actions=[ft.TextButton(t("cancel"), on_click=lambda _e: app.pop_dialog()),
                     ft.FilledButton("OK", on_click=done)],
        ))
        refresh()
