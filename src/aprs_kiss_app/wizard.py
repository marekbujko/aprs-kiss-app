"""The first start's assistant: the callsign, where the station is, and how it connects (APRS-IS, a TNC).

Shown after the language and the transmitting warning while no callsign is saved. Three short steps fill in
what Settings would otherwise need first; everything else keeps its default and stays in Settings. "Skip"
leaves Settings open, as before.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from aprs_kiss_core import geotext, profiles
from aprs_kiss_core.aprsis import DEFAULT_SERVER, licence_confirmed
from aprs_kiss_core.ax25 import Address
from aprs_kiss_core.config import Config

from . import i18n
from .views.base import adapt

if TYPE_CHECKING:
    from .app import App

STEPS = 4

# the aprs2.net region nearest to the country the device is set to (the rest: Europe, the default)
_NOAM = {"US", "CA", "MX", "GT", "BZ", "HN", "SV", "NI", "CR", "PA", "CU", "DO", "HT", "JM", "PR", "BS", "TT"}
_SOAM = {"BR", "AR", "CL", "UY", "PY", "BO", "PE", "EC", "CO", "VE", "GY", "SR"}
_ASIA = {"JP", "KR", "CN", "TW", "HK", "TH", "VN", "MY", "SG", "ID", "PH", "IN", "PK", "BD", "LK", "NP", "MN", "KH",
         "LA", "MM"}
_AUNZ = {"AU", "NZ"}


def suggested_server(country: str | None) -> str:
    country = (country or "").upper()
    for region, members in (("noam", _NOAM), ("soam", _SOAM), ("asia", _ASIA), ("aunz", _AUNZ)):
        if country in members:
            return f"{region}.aprs2.net"
    return DEFAULT_SERVER


def parse_callsign(text: str) -> str | None:
    """The callsign as the app keeps it ("OK1SIM-7"), or None when it is not one."""
    text = (text or "").strip().upper()
    if not text or not any(c.isdigit() for c in text.split("-")[0]):
        return None
    try:
        return str(Address.parse(text))
    except ValueError:
        return None


def parse_position(text: str) -> tuple[float, float] | None:
    """Coordinates or a Maidenhead locator typed by hand; None when there is none."""
    text = (text or "").strip()
    if not text:
        return None
    found = geotext.find_positions(text) or geotext.find_positions(text.upper())
    return found[0] if found else None


def needed(app: App) -> bool:
    return not app.engine.config.configured


def show(app: App) -> None:
    Wizard(app).open()


class Wizard:
    def __init__(self, app: App) -> None:
        self.app = app
        t = self.t = app.t
        conf = app.engine.config
        self.step = 1
        self._pages: dict[int, ft.Column] = {}  # each step's controls, built (and fitted to a phone) once
        self.call = ft.TextField(label=t("callsign"), hint_text="N0CALL-7", value=conf.callsign, autofocus=True,
                                 capitalization=ft.TextCapitalization.CHARACTERS, width=300,
                                 on_submit=lambda _e: self._next(None))
        self.pos = ft.TextField(label=t("wiz_pos_label"), hint_text="49.7475, 13.3776 · JO60UF", width=300,
                                value=(f"{conf.latitude}, {conf.longitude}" if conf.has_position else ""),
                                on_change=lambda _e: self._pos_changed(), on_submit=lambda _e: self._next(None))
        self.pos_note = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.pick = ft.OutlinedButton(t("pick_on_map"), icon=ft.Icons.MAP_OUTLINED, on_click=self._pick_on_map)
        # where the position comes from: typed or picked on the map, the phone's GPS, a USB GPS on a computer
        gps = "phone" if app.mobile else "usb"
        self.source = ft.RadioGroup(value=gps if app.mobile else "manual", on_change=lambda _e: self._source_changed(),
                                    content=ft.Column([ft.Radio(value="manual", label=t("wiz_src_manual")),
                                                       ft.Radio(value=gps, label=t(f"wiz_src_{gps}"))], spacing=0))
        self.gps_port = ft.Dropdown(label=t("gps_device"), width=300, visible=False, editable=True)
        self.use_is = ft.Checkbox(label=t("wiz_is"), value=True, on_change=lambda _e: self._net_changed())
        self.server = ft.TextField(label=t("wiz_server"), width=300,
                                   value=suggested_server(i18n.system_country()))
        self.licence = ft.TextField(hint_text=t("licence_text"), width=420)
        self.licence_box = ft.Column([ft.Text(t("licence_ask"), size=13, color=ft.Colors.PRIMARY),
                                      ft.Text(t("licence_text"), weight=ft.FontWeight.BOLD, selectable=True),
                                      self.licence], spacing=4, visible=not conf.licence_confirmed)
        self.is_box = ft.Column([self.server, ft.Text(t("wiz_passcode"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                 self.licence_box], spacing=8)
        self.use_tnc = ft.Checkbox(label=t("wiz_tnc"), value=False, on_change=lambda _e: self._net_changed())
        self.tnc_hint = ft.Text(t("wiz_tnc_hint"), size=13, color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
        self.error = ft.Text(color=ft.Colors.ERROR, visible=False)
        self.counter = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.body = ft.Column(tight=True, spacing=12)  # the dialog scrolls (below), not this
        self.back = ft.TextButton(t("wiz_back"), on_click=self._back)
        self.next = ft.FilledButton(t("wiz_next"), icon=ft.Icons.ARROW_FORWARD, on_click=self._next)
        # scrollable: on a short screen (a phone with its keyboard up) the step scrolls above the buttons
        # instead of running under them
        self.dialog = ft.AlertDialog(
            modal=True,
            scrollable=True,
            icon=ft.Icon(ft.Icons.WAVING_HAND_OUTLINED, size=36, color=ft.Colors.PRIMARY),
            title=ft.Text(t("wiz_title"), text_align=ft.TextAlign.CENTER),
            content=ft.Container(ft.Column([self.counter, self.body, self.error], tight=True, spacing=10), width=460),
            actions=[ft.TextButton(t("wiz_skip"), on_click=self._skip), self.back, self.next],
            # closed any way at all (also e.g. Android's back gesture): the screens show, never the splash alone
            on_dismiss=lambda _e: self._uncover(),
        )
        self._pos_changed(update=False)
        self._net_changed(update=False)

    # ─── the steps ──────────────────────────────────────────────────────

    async def _restore(self, _e) -> None:
        """A backup from before (this or another device): its settings, messages and the rest instead of the steps."""
        from .backup_ui import restore  # noqa: PLC0415

        def say(text: str, error: bool = False) -> None:
            self.error.value, self.error.visible = text, True
            self.app.page.update()

        await restore(self.app, say)

    def _hint(self, key: str) -> ft.Text:
        return ft.Text(self.t(key), size=13, color=ft.Colors.ON_SURFACE_VARIANT)

    def _render(self) -> None:
        t = self.t
        self.counter.value = t("wiz_step", n=self.step, total=STEPS)
        self.error.visible = False
        if self.step not in self._pages:
            # each step is built and fitted to a phone's screen once: show_dialog fits only what is shown at the
            # start, and fitting a step twice would lose the labels it moved (checkboxes, long field labels)
            page = ft.Column(self._step_controls(), tight=True, spacing=12)
            if self.app.compact:
                adapt(page, self.app.dialog_fit_width)
            self._pages[self.step] = page
        self.body.controls = [self._pages[self.step]]
        self.back.visible = self.step > 1
        self.next.content = t("wiz_done") if self.step == STEPS else t("wiz_next")
        self.next.icon = ft.Icons.CHECK if self.step == STEPS else ft.Icons.ARROW_FORWARD

    def _step_controls(self) -> list[ft.Control]:
        t = self.t
        if self.step == 1:
            return [ft.Text(t("wiz_call_title"), weight=ft.FontWeight.BOLD, size=16),
                    self._hint("wiz_call_hint"), self.call,
                    # moving from another computer or phone: everything back from its backup
                    ft.Container(ft.Column([
                        self._hint("wiz_restore_hint"),
                        ft.OutlinedButton(t("backup_restore"), icon=ft.Icons.SETTINGS_BACKUP_RESTORE,
                                          on_click=self._restore)], spacing=4, tight=True),
                        padding=ft.Padding.only(top=8))]
        if self.step == 2:
            return [ft.Text(t("wiz_pos_title"), weight=ft.FontWeight.BOLD, size=16),
                    self._hint("wiz_pos_hint"), self.source, self.gps_port,
                    ft.Row([self.pos, self.pick], wrap=True,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER), self.pos_note]
        if self.step == 3:
            return [ft.Text(t("wiz_net_title"), weight=ft.FontWeight.BOLD, size=16),
                    self._hint("wiz_net_hint"), self.use_is, self.is_box, self.use_tnc, self.tnc_hint]
        return [ft.Text(t("wiz_tx_title"), weight=ft.FontWeight.BOLD, size=16),
                ft.Text(t("wiz_tx_hint")), self._tx_picture(), self._hint("wiz_tx_more")]

    def _tx_picture(self) -> ft.Control:
        """The TX lamp of the top bar as it looks off (grey) and on (red), an arrow between them."""
        def lamp(color: str) -> ft.Container:
            return ft.Container(ft.Text("TX", size=15, weight=ft.FontWeight.BOLD, color=color), height=36,
                                alignment=ft.Alignment.CENTER, padding=ft.Padding.symmetric(horizontal=12),
                                border_radius=7, border=ft.Border.all(2.0, color))

        def labelled(control: ft.Control, key: str) -> ft.Column:
            return ft.Column([control, ft.Text(self.t(key), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                             horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, tight=True)

        return ft.Container(ft.Row([labelled(lamp(ft.Colors.OUTLINE), "wiz_tx_off"),
                                    ft.Icon(ft.Icons.ARROW_FORWARD, color=ft.Colors.PRIMARY, size=28),
                                    labelled(lamp(ft.Colors.RED), "wiz_tx_on")],
                                   alignment=ft.MainAxisAlignment.CENTER, spacing=20),
                            padding=ft.Padding.symmetric(vertical=8))

    def _pos_changed(self, update: bool = True) -> None:
        text = (self.pos.value or "").strip()
        found = parse_position(text)
        if not text:
            self.pos_note.value = self.t("wiz_pos_later")
        elif found:
            lat, lon = found
            self.pos_note.value = self.t("wiz_pos_found", where=f"{lat:.4f}, {lon:.4f} "
                                                                 f"({geotext.position_to_locator(lat, lon)})")
        else:
            self.pos_note.value = self.t("wiz_pos_bad")
        if update:
            self.pos_note.update()

    def _source_changed(self) -> None:
        usb = self.source.value == "usb"
        if usb and not self.gps_port.options:
            from .views.settings import serial_ports  # noqa: PLC0415

            self.gps_port.options = [ft.DropdownOption(key=port, text=desc) for port, desc in serial_ports()]
        self.gps_port.visible = usb
        self.app.page.update()

    def _pick_on_map(self, _e=None) -> None:
        from . import pickmap  # noqa: PLC0415

        def picked(lat: float, lon: float) -> None:
            self.pos.value = f"{lat:.5f}, {lon:.5f}"
            self._pos_changed(update=False)
            self.app.page.update()

        pickmap.show(self.app, parse_position(self.pos.value), picked)

    def _net_changed(self, update: bool = True) -> None:
        self.is_box.visible = bool(self.use_is.value)
        self.tnc_hint.visible = bool(self.use_tnc.value)
        if update:
            self.body.update()

    def _fail(self, key: str) -> None:
        self.error.value = self.t(key)
        self.error.visible = True
        self.app.page.update()

    def open(self) -> None:
        self._render()
        self.app.show_dialog(self.dialog)

    def _back(self, _e) -> None:
        self.step = max(1, self.step - 1)
        self._render()
        self.app.page.update()

    def _next(self, _e) -> None:
        if self.step == 1 and not parse_callsign(self.call.value):
            self._fail("wiz_call_bad")
            return
        if self.step == 2 and (self.pos.value or "").strip() and not parse_position(self.pos.value):
            self._fail("wiz_pos_bad")
            return
        if self.step == 2 and self.source.value == "usb" and not (self.gps_port.value or "").strip():
            self._fail("wiz_usb_port")
            return
        if self.step == 3:
            conf = self.app.engine.config
            if self.use_is.value and not conf.licence_confirmed:
                statements = [texts["licence_text"] for texts in i18n.TEXTS.values() if "licence_text" in texts]
                if not licence_confirmed(self.licence.value, statements):
                    self._fail("licence_required")
                    return
            if self.use_is.value and not (self.server.value or "").strip():
                self._fail("wiz_server_bad")
                return
        if self.step < STEPS:
            self.step += 1
            self._render()
            self.app.page.update()
            return
        self.next.disabled = True  # one tap: saving restarts the radio side, it takes a moment
        self.app.page.update()
        self.app.page.run_task(self._finish)

    def _uncover(self) -> None:
        self.app.uncover()

    def _skip(self, _e) -> None:
        self.app.close_dialog(self.dialog)
        self.app.uncover()
        self.app.page.update()

    # ─── saving ─────────────────────────────────────────────────────────

    def new_config(self):
        """The config with what the assistant asked; the rest as it was."""
        old = self.app.engine.config
        pos = parse_position(self.pos.value)
        changes = {"callsign": parse_callsign(self.call.value) or ""}
        if pos:
            changes["latitude"], changes["longitude"] = pos
        if self.source.value == "phone":
            changes["gps_source"] = "phone"
        elif self.source.value == "usb":
            changes.update(gps_source="usb", gps_device=(self.gps_port.value or "").strip())
        if self.use_is.value:
            changes.update(aprsis_enabled=True, licence_confirmed=True, aprsis_host=self.server.value.strip(),
                           beacon_is=not self.use_tnc.value)  # no radio: our beacon goes over the internet
        changes["tnc_enabled"] = bool(self.use_tnc.value)  # none: no attempts to reach a TNC that is not there
        # profiles there already (a backup's settings with no callsign): the active one gets the position too
        return Config.from_dict(profiles.set_active(old.to_dict(), **changes)).validate()

    async def _finish(self) -> None:
        try:
            conf = self.new_config()
        except ValueError as err:
            self.next.disabled = False
            self.error.value, self.error.visible = f"{self.t('invalid')}: {err}", True
            self.app.page.update()
            return
        self.app.close_dialog(self.dialog)
        await self.app.apply_config(conf)
        self.app.covered = False  # the screens show again, built with what was filled in
        self.app.build()  # Settings and the rest show what was filled in
        if self.use_tnc.value:
            self.app.select("settings", force=True)
            self.app.view("settings").open_tnc()
        else:
            self.app.select("map" if self.app.has_view("map") else "settings", force=True)
        self.app.page.update()
