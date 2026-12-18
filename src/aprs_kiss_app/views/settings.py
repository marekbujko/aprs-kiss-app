"""Settings: TNC connection, station, APRS-IS, app."""

from __future__ import annotations

import asyncio
import glob
import inspect
import logging
import os
import sys
import threading
import time
import unicodedata
from pathlib import Path

import flet as ft

from aprs_kiss_core import aprsfi, objects_api
from aprs_kiss_core import android_bt, android_usb, ble, direwolf, maptags, pirecover, profiles, roadalert, telemetry, tilemaps, tracker, units, watch
from aprs_kiss_core.aprs import AMBIGUITY_KM
from aprs_kiss_core.aprsis import licence_confirmed
from aprs_kiss_core.config import Config, is_placeholder_call
from aprs_kiss_core.startmode import MODES as START_MODES

from .. import distribution, i18n, keep_screen, manual, nav_ui, offline_map, tak_iconset, theme, wizard
from ..backup_ui import BackupSection
from ..i18n import LANGUAGES, TEXTS, ssid_labels
from ..symbol_picker import SymbolPicker
from ..symbols import symbol_info
from .base import View, edit_templates, short_path, walkie_talkie

_LOGGER = logging.getLogger(__name__)

BAUDRATES = ["1200", "4800", "9600", "19200", "38400", "57600", "115200"]
# Older hardware TNCs that wake up in their command mode, and their commands into KISS
TNC_INIT_PRESETS = [
    ("MFJ-1270 / 1278, TAPR TNC-2", "KISS ON\nRESTART"),
    ("AEA / Timewave PK-232, PK-88, PK-900", "KISS ON\nRESTART"),  # RESTART: harmless where KISS ON is enough
    ("Kantronics KPC-3, KPC-9612, KAM", "INTFACE KISS\nRESET"),
]


PATHS = ("WIDE1-1,WIDE2-1", "WIDE1-1", "WIDE2-1", "WIDE2-2", "WIDE1-1,WIDE2-2")


def _same_port(path: str, device: str) -> bool:
    """A /dev/serial/by-id link pointing at this port (Linux). Elsewhere no such links, and realpath of a Windows
    port ("COM9", a Bluetooth one) can hang and fail (WinError 121): the Settings screen did not open then."""
    if not path.startswith("/dev/serial/by-id/"):
        return path == device
    try:
        return os.path.realpath(path) == device
    except OSError:
        return False


def serial_ports() -> list[tuple[str, str]]:
    """(device, description) of serial ports; on Linux the stable /dev/serial/by-id names first."""
    ports: list[tuple[str, str]] = []
    for path in sorted(glob.glob("/dev/serial/by-id/*")):
        ports.append((path, f"{os.path.basename(path)} → {os.path.realpath(path)}"))
    try:
        from serial.tools import list_ports  # noqa: PLC0415

        for p in list_ports.comports():
            if sys.platform.startswith("linux") and p.device.startswith("/dev/ttyS") and p.hwid in ("n/a", "", None):
                continue  # ttyS0…ttyS31: names the kernel keeps, with no port behind (the radio is ttyUSB/ttyACM)
            if p.device == "/dev/ttyAMA10":
                continue  # the Raspberry Pi 5's debug connector (between the HDMI sockets), never a TNC
            if not any(_same_port(d, p.device) for d, _ in ports):
                # Windows repeats the port in the description: "USB-SERIAL CH340 (COM5)"
                desc = (p.description or "").replace(f"({p.device})", "").strip()
                ports.append((p.device, f"{p.device} – {desc}" if desc and desc != "n/a" else p.device))
    except ImportError:
        pass
    return ports


# Ports of Icom radios (macOS: "cu.ICOMBTID-5200") that sent KISS at 38400 baud, not 9600: the speed is filled in,
# with a note that it is only what worked with some of them
ICOM_BAUD = "38400"


def suggested_baud(device: str, description: str = "") -> str | None:
    """A speed to fill in for this port, or None to leave the one chosen."""
    return ICOM_BAUD if "ICOM" in f"{device} {description}".upper() else None


TEXT = 14


DATA2G_DOCS = "https://github.com/michalsiman/aprs-kiss-app/blob/main/docs/DATA2G.md"
API_DOCS = "https://github.com/michalsiman/aprs-kiss-app/blob/main/docs/API.md"

# Each block of settings on a faint tint of its own, its icon in the same colour (as the menu's sections and
# icons): the blocks are told apart at a glance. Neighbours always differ; the order repeats after the last.
SECTION_HUES = (ft.Colors.BLUE_600, ft.Colors.TEAL_600, ft.Colors.ORANGE_700, ft.Colors.PURPLE_400,
                ft.Colors.GREEN_600, ft.Colors.PINK_400, ft.Colors.CYAN_700, ft.Colors.AMBER_700,
                ft.Colors.INDIGO_400, ft.Colors.RED_400, ft.Colors.LIGHT_GREEN_700, ft.Colors.BROWN_400)
SECTION_TINT = 0.08


def _tint_sections(controls: list[ft.Control]) -> None:
    """The blocks (_section's cards) in the form, each in the next colour."""
    blocks = [c for c in controls if isinstance(c, ft.Card) and isinstance(c.content, ft.ExpansionTile)]
    for i, card in enumerate(blocks):
        hue = SECTION_HUES[i % len(SECTION_HUES)]
        tile = card.content
        tile.bgcolor = tile.collapsed_bgcolor = ft.Colors.with_opacity(SECTION_TINT, hue)
        if isinstance(tile.leading, (ft.Icon, ft.Image)):  # the Image: our walkie-talkie drawing
            tile.leading.color = hue


TRACKER_KEY = "settings-tracker"
ROUTES_KEY = "settings-routes"
FLOAT_SHOWN, FLOAT_HIDDEN = ft.Offset(0, 0), ft.Offset(0, 3)  # the floating Save: in view, below the edge
STATION_KEY = "settings-station"


def _section(title: str, icon: str, *controls: ft.Control, expanded: bool = False) -> ft.Control:
    """One block of settings, folded up: a tap on its title opens it (the values stay while it is closed)."""
    shape = ft.RoundedRectangleBorder(radius=12)
    return ft.Card(
        ft.ExpansionTile(
            title=ft.Text(title, size=15, weight=ft.FontWeight.BOLD),
            leading=icon if isinstance(icon, ft.Control) else ft.Icon(icon, color=ft.Colors.PRIMARY),
            controls=[ft.Container(ft.Column(list(controls), spacing=8),
                                   # top: room for the first field's label, which sits on the field's edge
                                   padding=ft.Padding.only(left=14, right=14, top=8, bottom=12))],
            expanded=expanded, maintain_state=True, shape=shape, collapsed_shape=shape,
            expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
            expanded_alignment=ft.Alignment.TOP_LEFT,  # Flutter centres the open block: in a wide window
                                                       # the fields stood in the middle
        ),
    )


def _plain(text: str) -> str:
    """Lower case without accents: 'Nezhasínat' is found by 'nezhasinat'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


# what a block says: titles, labels, hints, the choices of its lists, its texts (not what was typed in)
_WORDS = ("label", "hint_text", "helper", "tooltip", "text", "content")  # content: a button's text
_INSIDE = ("content", "controls", "title", "subtitle", "leading", "trailing", "options", "label", "helper")


def _words(control, out: list[str], depth: int = 0) -> list[str]:
    if control is None or depth > 40:
        return out
    if isinstance(control, (list, tuple)):
        for c in control:
            _words(c, out, depth + 1)
        return out
    if isinstance(control, str):
        out.append(control)
        return out
    if isinstance(control, ft.Text) and isinstance(control.value, str):
        out.append(control.value)
    for name in _WORDS:
        value = getattr(control, name, None)
        if isinstance(value, str):
            out.append(value)
    for name in _INSIDE:
        value = getattr(control, name, None)
        if value is not None and not isinstance(value, str):
            _words(value, out, depth + 1)
    return out


def _section_text(card: ft.Card) -> str:
    return _plain(" ".join(_words(card.content, [])))


# a profile's beacon: every this many minutes (10 at least: a beacon is for a station that stays put)
BEACON_MINUTES = (10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 720, 1440)


def _coord_typed(text: str | None) -> float | str | None:
    """A coordinate as typed: a number (a decimal comma too), nothing, or the text itself when it is not a
    number (Save says so)."""
    text = (text or "").replace(",", ".").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return text


def _compact(control: ft.Control) -> None:
    """Smaller text and input boxes than the Material defaults, all through the settings form."""
    if isinstance(control, (ft.TextField, ft.Dropdown)):
        control.dense = True
        control.text_size = TEXT
        control.label_style = ft.TextStyle(size=TEXT)
        vertical = 4 if isinstance(control, ft.Dropdown) else 10
        control.content_padding = ft.Padding.symmetric(horizontal=10, vertical=vertical)
    elif isinstance(control, ft.Checkbox):
        control.label_style = ft.TextStyle(size=TEXT)
        control.visual_density = ft.VisualDensity.COMPACT
    elif isinstance(control, ft.Text) and control.size is None:
        control.size = TEXT
    for attr in ("content", "controls"):
        child = getattr(control, attr, None)
        for c in child if isinstance(child, list) else [child]:
            if isinstance(c, ft.Control):
                _compact(c)


# what a field or box tells when it is changed (a button: when it is pressed, e.g. a profile added or the folder
# for backups picked); the form follows them all to show its floating Save while something is not saved
_EVENTS = ("on_change", "on_select", "on_click")
_INPUTS = (ft.TextField, ft.Checkbox, ft.Switch, ft.Slider, ft.RadioGroup)


def _watch(control, then, seen: set[int], depth: int = 0) -> None:
    """Every field, box and button inside `control`: after its own handler, `then()` (each one wrapped once)."""
    if depth > 40 or not isinstance(control, ft.Control) or id(control) in seen:
        return
    seen.add(id(control))
    for name in _EVENTS:
        own = getattr(control, name, None)
        if own is None and not (name == "on_change" and isinstance(control, _INPUTS)
                                or name == "on_select" and isinstance(control, ft.Dropdown)):
            continue

        async def wrapped(e, own=own) -> None:
            result = own(e) if own else None
            if inspect.isawaitable(result):
                await result
            then()

        setattr(control, name, wrapped)
    for name in ("content", "controls", "title", "subtitle", "leading", "trailing", "actions"):
        child = getattr(control, name, None)
        for c in child if isinstance(child, list) else [child]:
            _watch(c, then, seen, depth + 1)


class SettingsView(View):
    key = "settings"
    lazy = True
    icon = ft.Icons.SETTINGS_OUTLINED
    selected_icon = ft.Icons.SETTINGS

    @property
    def usb_ok(self) -> bool:
        """The USB (OTG) connection exists: in the Android app (APRS_KISS_USB=1 shows it for tests)."""
        return android_usb.available() or os.environ.get("APRS_KISS_USB") == "1"

    def build(self) -> ft.Control:
        c = self.engine.config
        t = self.t
        num = ft.NumbersOnlyInputFilter()
        call = profiles.split_call(c.callsign)[0]

        # TNC
        self.connection = ft.Dropdown(label=t("connection"), value=c.connection, width=320,
                                      options=[ft.DropdownOption(key="tcp", text=t("conn_tcp"))]
                                      # Android: a TNC on the phone's USB port (OTG); computers: a serial port
                                      + ([ft.DropdownOption(key="usb", text=t("conn_usb")),
                                          ft.DropdownOption(key="bt", text=t("conn_bt"))] if self.usb_ok
                                         else [] if self.app.mobile
                                         else [ft.DropdownOption(key="serial", text=t("conn_serial"))])
                                      # KISS over Bluetooth LE: wherever the build has the extension (any platform)
                                      + ([ft.DropdownOption(key="ble", text=t("conn_ble"))]
                                         if self.app.ble_ok or c.connection == "ble" else [])
                                      # a computer: Direwolf as the sound-card modem (there is none for phones)
                                      + ([] if self.app.mobile else [ft.DropdownOption(key="direwolf",
                                                                                       text=t("conn_direwolf"))]),
                                      on_select=lambda _e: self._connection_changed())
        self.host = ft.TextField(label=t("host"), value=c.host, width=240)
        self.port = ft.TextField(label=t("port"), value=str(c.port), width=110, input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        self.device = ft.Dropdown(label=t("device"), value=c.device or None, editable=True, expand=True,
                                  options=self._port_options(c.device), on_select=lambda _e: self._device_chosen())
        self.baud_note = ft.Text(t("baud_icom_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                 visible=bool(suggested_baud(c.device or "")))
        self.baudrate = ft.Dropdown(label=t("baudrate"), value=str(c.baudrate), width=120 if self.app.compact else 150,
                                    editable=True,
                                    options=[ft.DropdownOption(key=b, text=b) for b in BAUDRATES])
        # Data2G (a free HF modem, its KISS port 8100): one tap fills it in
        # Data2G and VARA run on a computer only (no phone version): their buttons fill in this computer
        modems = [] if self.app.mobile else [
            ft.TextButton(t("d2g_tnc"), icon=ft.Icons.SETTINGS_INPUT_ANTENNA,
                          tooltip=t("d2g_hint"), on_click=lambda _e: self._data2g("tnc")),
            # VARA FM's KISS port: APRS and the packet chat over VARA
            ft.TextButton(t("vara_kiss_tnc"), icon=ft.Icons.SETTINGS_INPUT_ANTENNA,
                          tooltip=t("vara_kiss_hint"), on_click=lambda _e: self._data2g("vara_kiss"))]
        self.tcp_row = ft.Row([self.host, self.port, *modems],
                              wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        # Direwolf: the sound card and the PTT; the app writes direwolf.conf and starts it
        cards = direwolf.sound_cards()
        self.dw_card = ft.Dropdown(label=t("dw_card"), value=c.direwolf_adevice, editable=True, width=420,
                                   options=[ft.DropdownOption(key="", text=t("dw_card_default")),
                                            *[ft.DropdownOption(key=k, text=f"{name} ({k})") for k, name in cards],
                                            *([ft.DropdownOption(key=c.direwolf_adevice, text=c.direwolf_adevice)]
                                              if c.direwolf_adevice and all(k != c.direwolf_adevice for k, _ in cards)
                                              else [])])
        ptts = [("", t("dw_ptt_vox")), ("CM108", t("dw_ptt_cm108"))]
        if not self.app.mobile:
            for port, desc in serial_ports():
                ptts += [(f"RTS:{port}", f"RTS – {desc}"), (f"DTR:{port}", f"DTR – {desc}")]
        if c.direwolf_ptt and all(k != c.direwolf_ptt for k, _ in ptts):
            ptts.append((c.direwolf_ptt, c.direwolf_ptt))
        self.dw_ptt = ft.Dropdown(label=t("dw_ptt"), value=c.direwolf_ptt, width=420,
                                  options=[ft.DropdownOption(key=k, text=v) for k, v in ptts])
        found = direwolf.find_binary(c.direwolf_path)
        state = (t("dw_flatpak") if direwolf.in_flatpak() else t("dw_found", path=found) if found
                 else t("dw_missing"))
        self.dw_box = ft.Column([
            self.dw_card, self.dw_ptt,
            ft.Text(state, size=12, color=ft.Colors.ON_SURFACE_VARIANT if found and not direwolf.in_flatpak()
                    else ft.Colors.ERROR, selectable=True),
            ft.Row([ft.OutlinedButton(t("dw_log"), icon=ft.Icons.TERMINAL, on_click=lambda _e: self._dw_log()),
                    ft.TextButton(t("dw_get"), icon=ft.Icons.OPEN_IN_NEW, url="https://github.com/wb2osz/direwolf")],
                   wrap=True),
        ], spacing=10, visible=False)
        self.refresh_btn = ft.IconButton(ft.Icons.REFRESH, tooltip=t("refresh_ports"), on_click=self._refresh_ports)
        # a Bluetooth LE scan takes seconds: a ring in the button's place and the list locked meanwhile, so a list
        # opened during the scan isn't closed under the finger when the devices come in
        self.scan_ring = ft.Container(ft.ProgressRing(width=20, height=20, stroke_width=2.5),
                                      padding=ft.Padding.symmetric(horizontal=14), visible=False)
        self._ble_scanning = False
        self.serial_row = ft.Row([self.device, self.refresh_btn, self.scan_ring, self.baudrate],
                                 vertical_alignment=ft.CrossAxisAlignment.CENTER)
        # Bluetooth LE: only what looks like a TNC is listed; the rest (a watch, earbuds, a phone) on request
        self.ble_show_all = ft.Switch(label=t("ble_show_all"), value=ble.show_all, visible=False,
                                      on_change=self._ble_show_all_changed)
        self.txdelay = ft.TextField(label=t("txdelay"), value=str(c.txdelay_ms or 0), width=320, input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        # channel access (the TNC's p-persistence and slot time) and, in connected mode, how long to wait before
        # answering the peer's frames (T2), so a node's burst of frames is not cut by our acknowledgement (#115)
        self.persistence = ft.TextField(label=t("kiss_persistence"), value=str(c.kiss_persistence or 0), width=200,
                                        input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        self.slottime = ft.TextField(label=t("kiss_slottime"), value=str(c.kiss_slottime_ms or 0), width=200,
                                     input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        self.t2 = ft.TextField(label=t("ax25_t2"), value=str(c.ax25_t2_ms or 0), width=320, input_filter=num,
                               keyboard_type=ft.KeyboardType.NUMBER)
        self.timing_box = ft.Column([
            self.txdelay,
            ft.Row([self.persistence, self.slottime], wrap=True),
            ft.Text(t("kiss_access_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            self.t2,
            ft.Text(t("ax25_t2_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=8)
        # An older hardware TNC (MFJ, AEA, Kantronics) wakes up in its command mode: its commands into KISS
        self.tnc_init = ft.TextField(label=t("tnc_init"), value=c.tnc_init, multiline=True, min_lines=1, max_lines=4,
                                     width=320, hint_text="KISS ON\nRESTART")
        self.tnc_init_preset = ft.Dropdown(
            label=t("tnc_init_preset"), width=380, value=next((k for k, v in TNC_INIT_PRESETS if v == c.tnc_init), None),
            options=[ft.DropdownOption(key="", text=t("tnc_init_none")),
                     *[ft.DropdownOption(key=k, text=k) for k, _ in TNC_INIT_PRESETS]],
            on_select=self._tnc_init_preset)
        self.tnc_exit_kiss = ft.Checkbox(label=t("tnc_exit_kiss"), value=c.tnc_exit_kiss)
        self.init_box = ft.Column([
            ft.Row([self.tnc_init_preset, self.tnc_init], wrap=True, vertical_alignment=ft.CrossAxisAlignment.START),
            self.tnc_exit_kiss,
            ft.Text(t("tnc_init_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=8, visible=False)
        # Raspberry Pi: a USB TNC lost after transmitting (RF into the cable) – get it back by itself; a restart
        self.tnc_usb_recover = ft.Checkbox(label=t("tnc_usb_recover"), value=c.tnc_usb_recover)
        self.pi_box = ft.Column([
            self.tnc_usb_recover,
            ft.Text(t("tnc_usb_recover_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.OutlinedButton(t("pi_reboot"), icon=ft.Icons.RESTART_ALT, on_click=self._pi_reboot_ask),
        ], spacing=8, visible=False)
        # the network KISS TNC server: other programs use this TNC (off; frames heard only; the server alone)
        self.kiss_server = ft.Dropdown(label=t("kiss_server"), width=340, value=c.kiss_server,
                                       options=[ft.DropdownOption(key=k, text=t(f"kiss_server_{k}"))
                                                for k in ("off", "rx", "full")])
        self.kiss_port = ft.TextField(label=t("port"), value=str(c.kiss_server_port), width=110, input_filter=num,
                                      keyboard_type=ft.KeyboardType.NUMBER)
        self.kiss_box = ft.Column([
            ft.Row([self.kiss_server, self.kiss_port], wrap=True),
            ft.Text(t("kiss_server_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=8, visible=not self.app.mobile or self.app.page.web)  # the Pi's web on a phone: the Pi's setting
        self.tx_on_start = ft.Checkbox(label=t("tx_on_start"), value=c.tx_on_start)
        # A radio with a built-in KISS TNC over Bluetooth (VR-N76, UV-PRO, GA-5WB): its frequency from here.
        # Not a setting to save: sent at once, the radio keeps it until "its own" or until it is retuned.
        self.radio_freq = ft.TextField(label=t("radio_freq"), value="144.800", width=150, dense=True,
                                       keyboard_type=ft.KeyboardType.NUMBER, suffix=ft.Text("MHz"),
                                       input_filter=ft.InputFilter(r"^[0-9]*[.,]?[0-9]*$"))
        # Use a TNC (off: "None", issue #10): on waits for Save (or Save and connect), off disconnects at once (issue #9);
        # under it how the link is now
        self.tnc_enabled = ft.Switch(label=t("tnc_enabled"), value=c.tnc_enabled, on_change=self._tnc_toggled)
        self.tnc_state = ft.Text(size=13, selectable=True, expand=True)  # an error in full, wrapped, to copy
        self.tnc_state_icon = ft.Icon(ft.Icons.CIRCLE, size=12)
        self.tnc_connect_btn = ft.FilledButton(t("tnc_connect"), icon=ft.Icons.LINK, on_click=self._tnc_connect)
        self.tnc_details_btn = ft.TextButton(t("tnc_details"), icon=ft.Icons.INFO_OUTLINE, on_click=self._tnc_details)
        self.tnc_box = ft.Column([
            ft.Row([self.tnc_state_icon, self.tnc_state], spacing=8, vertical_alignment=ft.CrossAxisAlignment.START),
            ft.Row([self.tnc_connect_btn, self.tnc_details_btn], wrap=True, spacing=8,
                   run_spacing=6),
        ], spacing=6, tight=True)
        self.tune_btn = ft.FilledTonalButton(t("radio_freq_set"), icon=ft.Icons.TUNE, on_click=self._radio_freq_set)
        self.radio_freq_row = ft.Column([
            ft.Row([self.radio_freq,
                    self.tune_btn,
                    ft.TextButton(t("radio_freq_own"), icon=ft.Icons.UNDO, on_click=self._radio_freq_own)],
                   wrap=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Text(t("radio_freq_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=4, tight=True)

        # Station
        self.call = ft.TextField(label=t("callsign"), value=call, width=160,
                                 capitalization=ft.TextCapitalization.CHARACTERS,
                                 autofocus=not c.configured, on_change=self._call_changed)
        self.bbs_ssid = ft.Dropdown(label=t("bbs_ssid"), value=str(c.bbs_ssid), width=200,
                                    options=[ft.DropdownOption(key=str(i), text=str(i)) for i in range(1, 16)])
        # where a profile's position comes from (each profile picks, Station): a fixed one, or the GPS – which
        # GPS is one for all (here, My Location): a phone's own; on a computer a USB GPS module, or gpsd sharing one
        kind = "phone" if self.app.mobile else c.gps_type if c.gps_type in ("usb", "gpsd") else "usb"
        self.gps_type = ft.Dropdown(label=t("gps_type"), value=kind, width=330, visible=not self.app.mobile,
                                    on_select=lambda _e: self._gps_type_changed(),
                                    options=[ft.DropdownOption(key=k, text=t(f"gps_{k}")) for k in ("usb", "gpsd")])
        self.gps_device = ft.Dropdown(label=t("gps_device"), value=c.gps_device or None, editable=True, expand=True,
                                      options=self._port_options(c.gps_device))
        self.gps_baud = ft.Dropdown(label=t("baudrate"), value=str(c.gps_baudrate or 0), width=170,
                                    options=[ft.DropdownOption(key="0", text=t("gps_auto"))] +
                                    [ft.DropdownOption(key=b, text=b) for b in ("4800", "9600", "38400", "115200")])
        self.gps_row = ft.Row([self.gps_device, self.gps_baud,
                               ft.IconButton(ft.Icons.REFRESH, tooltip=t("refresh_ports"),
                                             on_click=lambda _e: self._refresh_gps_ports())])
        self.gps_hint = ft.Text(t("gps_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.gps_phone_hint = ft.Text(t("gps_phone_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.gpsd_host = ft.TextField(label=t("host"), value=c.gpsd_host or "localhost", expand=True,
                                      on_change=lambda _e: self._gpsd_typed())
        self.gpsd_port = ft.TextField(label=t("port"), value=str(c.gpsd_port or 2947), width=110, input_filter=num,
                                      keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda _e: self._gpsd_typed())
        self.gpsd_row = ft.Row([self.gpsd_host, self.gpsd_port])
        self.gpsd_hint = ft.Text(t("gpsd_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self._gps_type_changed(update=False)
        self.vara_host = ft.TextField(label=t("vara_host"), value=c.vara_host, width=260, hint_text="127.0.0.1")
        self.vara_port = ft.TextField(label=t("vara_port"), value=str(c.vara_port or 8300), width=260,
                                      keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter())
        from aprs_kiss_core import tak  # noqa: PLC0415
        self.tak_callsign = ft.TextField(label=t("tak_callsign"), value=c.tak_callsign, width=330,
                                         capitalization=ft.TextCapitalization.CHARACTERS)
        self.tak_team = ft.Dropdown(label=t("tak_team"), value=c.tak_team if c.tak_team in tak.TEAMS else "Cyan",
                                    width=200, options=[ft.DropdownOption(key=x, text=x) for x in tak.TEAMS])
        self.tak_role = ft.Dropdown(label=t("tak_role"), value=c.tak_role if c.tak_role in tak.ROLES else "Team Member",
                                    width=220, options=[ft.DropdownOption(key=x, text=x) for x in tak.ROLES])
        self.tak_uvcore = ft.Checkbox(label=t("tak_uvcore"), value=c.tak_uvcore)
        self.tak_interval = ft.TextField(label=t("tak_interval"), value=str(c.tak_interval_min), width=440,
                                         keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter())
        # TAK on the network: APRS stations to ATAK / WinTAK as CoT, their users on our map
        from aprs_kiss_core import takgate  # noqa: PLC0415
        self.tak_net_out = ft.Checkbox(label=t("tak_net_out"), value=c.tak_net_out)
        self.tak_net_rf_only = ft.Checkbox(label=t("tak_net_rf_only"), value=c.tak_net_rf_only)
        self.tak_net_in = ft.Checkbox(label=t("tak_net_in"), value=c.tak_net_in)
        self.tak_net_icons = ft.Checkbox(label=t("tak_net_icons"), value=c.tak_net_icons)
        default = takgate.targets("", self.app.mobile)[0]
        self.tak_net_targets = ft.TextField(label=t("tak_net_targets"), value=c.tak_net_targets, width=440,
                                            hint_text=f"{default[0]}:{default[1]}")
        # profiles: as many as wanted, each folded in a block of its own (the active one open, the others show
        # their name); "Add a profile" adds one, each can be made the active one or removed (on Save)
        self._prof_base = profiles.split_call(c.callsign)[0]
        self.prof_rows: list[dict] = []
        self.prof_active = c.profile
        # in the order the top bar's picker shows them: dragged by the handle at their left to another place
        self.prof_list = ft.ReorderableListView(spacing=6, show_default_drag_handles=False,
                                                build_controls_on_demand=False, on_reorder=self._prof_reorder)
        for i, p in enumerate(profiles.load(c)):
            self.prof_list.controls.append(self._prof_row(p, expanded=i == c.profile))
        self._prof_saved_row = self.prof_rows[c.profile] if 0 <= c.profile < len(self.prof_rows) else None
        self.prof_add_btn = ft.OutlinedButton(t("profile_add"), icon=ft.Icons.ADD, on_click=self._prof_add)
        self._prof_refresh(update=False)
        self.profile_rows = ft.Column([self.prof_list, self.prof_add_btn,
                                       ft.Text(t("send_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                                      spacing=8, tight=True)
        self.comment = ft.TextField(label=t("comment"), value=c.comment, expand=True, max_length=43,
                                    visible=False)  # the comment is per profile now (above)
        self.path = ft.TextField(label=t("digipath"), value=c.path, width=260,
                                 capitalization=ft.TextCapitalization.CHARACTERS)
        # the usual paths to pick from, then those the user typed before; any other can still be typed in.
        # A clear list button in the field (a small arrow was easy to miss)
        own = [p for p in (c.own_paths or "").split(";") if p and p not in PATHS]
        items = [ft.PopupMenuItem(content=p, on_click=lambda _e, p=p: self._pick_path(p)) for p in PATHS]
        if own:
            items += [ft.PopupMenuItem(), *[ft.PopupMenuItem(content=p, icon=ft.Icons.HISTORY,
                                                             on_click=lambda _e, p=p: self._pick_path(p)) for p in own]]
        self.path.suffix_icon = ft.PopupMenuButton(
            content=ft.Container(ft.Icon(ft.Icons.ARROW_DROP_DOWN_CIRCLE_OUTLINED, color=ft.Colors.PRIMARY),
                                 padding=ft.Padding.symmetric(horizontal=8)),
            tooltip=t("digipath_pick"), items=items)
        # the GPS in use (the active profile's): where it says we are
        self.gps_now = ft.Text(size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY)
        self._show_gps_now()
        self.beacon_is = ft.Checkbox(label=t("beacon_is"), value=c.beacon_is)
        self.tracked = ft.TextField(label=t("tracked"), value=c.tracked_callsigns, width=420,
                                    capitalization=ft.TextCapitalization.CHARACTERS)
        self.incoming = ft.Checkbox(label=t("incoming"), value=c.accept_incoming)
        # alerts about the highlighted callsigns, and answering others' queries
        self.watch_on_air = ft.Checkbox(label=t("watch_on_air"), value=c.watch_on_air)
        self.watch_near = ft.Dropdown(label=t("watch_near"), value=str(c.watch_near_km), width=260, dense=True,
                                      options=[ft.dropdown.Option(str(km), t("watch_off") if not km else
                                                                  units.current.whole(km)) for km in watch.NEAR_KM])
        self.watch_direct = ft.Checkbox(label=t("watch_direct"), value=c.watch_direct)
        self.watch_silent = ft.Dropdown(label=t("watch_silent"), value=str(c.watch_silent_min), width=260, dense=True,
                                        options=[ft.dropdown.Option(str(m), t("watch_off") if not m else
                                                                    t("watch_silent_n", n=m)) for m in watch.SILENT_MINUTES])
        self.sos_alerts = ft.Checkbox(label=t("sos_alerts"), value=c.sos_alerts)
        self.watch_box = ft.Column([ft.Text(t("watch_title"), size=13, weight=ft.FontWeight.BOLD),
                                    self.watch_on_air, self.watch_near, self.watch_direct, self.watch_silent,
                                    ft.Text(t("watch_silent_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                    self.sos_alerts], spacing=4, tight=True)
        self.answer_queries = ft.Checkbox(label=t("answer_queries"), value=c.answer_queries)

        # APRS-IS
        self.aprsis = ft.Checkbox(label=t("aprsis_on"), value=c.aprsis_enabled, on_change=lambda _e: self._aprsis_changed())
        self.licence = ft.TextField(hint_text=t("licence_text"), width=420)
        self.licence_box = ft.Column([
            ft.Text(t("licence_ask"), size=13, color=ft.Colors.PRIMARY),
            # the sentence itself, to read while typing it (or to copy)
            ft.Text(t("licence_text"), size=15, weight=ft.FontWeight.BOLD, selectable=True),
            self.licence,
        ], spacing=4)
        self.is_host = ft.TextField(label=t("server"), value=c.aprsis_host, width=240)
        self.is_port = ft.TextField(label=t("port"), value=str(c.aprsis_port), width=110, input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        self.passcode = ft.TextField(label=t("passcode"), value=c.aprsis_passcode, width=240, password=True,
                                     can_reveal_password=True, helper=t("pass_hint"), input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        # in the user's unit (km or mi); kept in km
        self.radius = ft.TextField(label=t("radius", unit=units.current.unit),
                                   value=f"{units.current.from_km(c.aprsis_radius_km):.0f}", width=420, input_filter=num, keyboard_type=ft.KeyboardType.NUMBER)
        # a whole APRS-IS filter typed in (instead of the radius); each server remembers its own
        self.is_filter = ft.TextField(label=t("is_filter"), value=c.aprsis_filter, hint_text="m/100 t/n -p/CW",
                                      helper=t("is_filter_hint"), expand=True,
                                      text_style=ft.TextStyle(font_family="monospace"))
        self.is_host.on_blur = self._is_host_changed
        self.igate_rx = ft.Checkbox(label=t("igate_rx"), value=c.igate_rx)
        self.igate_tx = ft.Checkbox(label=t("igate_tx"), value=c.igate_tx)
        # shown, not asked: the server still sends them (no filter term added), the map and the list leave them out
        self.hide_unverified = ft.Checkbox(label=t("hide_unverified"), value=c.hide_unverified, tooltip=t("hide_unverified_hint"))
        self.is_state = ft.Text(color=ft.Colors.ON_SURFACE_VARIANT)
        self.is_fields = ft.Column([self.beacon_is, ft.Row([self.is_host, self.is_port], wrap=True), self.passcode, self.radius,
                                    ft.Row([self.is_filter]), self.hide_unverified, self.igate_rx, self.igate_tx], spacing=12)

        # the APRS OTA log to online logbooks
        self.qrz_key = ft.TextField(label=t("qrz_key"), value=c.qrz_key, width=420, password=True,
                                    can_reveal_password=True)
        self.eqsl_user = ft.TextField(label=t("eqsl_user"), value=c.eqsl_user, width=420,
                                      capitalization=ft.TextCapitalization.CHARACTERS)
        self.eqsl_password = ft.TextField(label=t("eqsl_password"), value=c.eqsl_password, width=420,
                                          password=True, can_reveal_password=True)
        self.eqsl_nickname = ft.TextField(label=t("eqsl_nickname"), value=c.eqsl_nickname, width=420)
        # message history from aprs.fi
        self.aprsfi_key = ft.TextField(label=t("aprsfi_key"), value=c.aprsfi_key, width=420, password=True,
                                       can_reveal_password=True)
        self.aprsfi_calls = ft.TextField(label=t("aprsfi_calls"), value=c.aprsfi_calls, width=420,
                                         helper=t("aprsfi_calls_hint"),
                                         capitalization=ft.TextCapitalization.CHARACTERS)

        # App
        # APRS digipeater
        mins = lambda values: [ft.DropdownOption(key=str(n), text=f"{n} min") for n in values]  # noqa: E731
        self.trk_still = ft.Dropdown(label=t("trk_still"), value=str(c.tracker_still_minutes), width=200,
                                     options=mins(sorted({*tracker.STILL_MINUTES, c.tracker_still_minutes})))
        self.trk_hint = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        # iOS: the phone's GPS all the time the tracker runs, or only around beacons and while moving
        self.trk_accurate = ft.Checkbox(label=t("trk_accurate"), value=c.tracker_accurate, visible=self.app.ios)
        self.trk_accurate_hint = ft.Text(t("trk_accurate_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                         visible=self.app.ios)
        self.road_alerts = ft.Checkbox(label=t("road_alerts"), value=c.road_alerts)
        self.offer_tracker = ft.Checkbox(label=t("offer_tracker"), value=c.offer_tracker,
                                         visible=self.app.mobile)  # a phone in a car; not a computer
        self.offer_tracker_off = ft.Checkbox(label=t("offer_tracker_off"), value=c.offer_tracker_off)
        self.meet_alerts = ft.Checkbox(label=t("meet_alerts"), value=c.meet_alerts)
        self.road_km = ft.Dropdown(label=t("road_alert_km"), value=str(c.road_alert_km), width=200,
                                   options=[ft.DropdownOption(key=str(n), text=units.current.choice(n))
                                            for n in roadalert.DISTANCES_KM])
        self._trk_changed(update=False)
        self.digi_viscous = ft.Checkbox(label=t("digi_viscous"), value=c.digi_viscous)
        self.digi_mode = ft.Dropdown(label=t("digi_mode"), value=c.digi_mode if c.digi_mode in ("off", "fillin", "wide")
                                     else "off", width=340, on_select=lambda _e: self._digi_changed(),
                                     options=[ft.DropdownOption(key=k, text=t(f"digi_{k}")) for k in ("off", "fillin", "wide")])
        self.digi_hops = ft.Dropdown(label=t("digi_hops"), value=str(c.digi_max_hops or 2), width=200,
                                     options=[ft.DropdownOption(key=str(n), text=str(n)) for n in (1, 2, 3)])
        self.digi_aliases = ft.TextField(label=t("digi_aliases"), value=c.digi_aliases, width=340, hint_text="RELAY",
                                         capitalization=ft.TextCapitalization.CHARACTERS)
        self.digi_hint = ft.Text(t("digi_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self._digi_changed(update=False)
        # station telemetry: the digipeater's and iGate's numbers every few minutes (aprs.fi graphs)
        self.tel_via = ft.Dropdown(label=t("tel_via"), value=c.telemetry_via or "off", width=340,
                                   options=[ft.DropdownOption(key="off", text=t("tel_off"))] + [
                                       ft.DropdownOption(key=k, text=t(f"via_{k}")) for k in ("internet", "radio", "both")])
        self.tel_minutes = ft.Dropdown(label=t("tel_minutes"), value=str(c.telemetry_minutes), width=200,
                                       options=mins(telemetry.MINUTES))
        last = self.engine.telemetry.last
        self.tel_last = ft.Text(t("tel_last", when=units.current.time_text(last["time"]), line=last["line"])
                                if last else "", size=12, visible=bool(last), selectable=True)
        self.tel_graphs = ft.TextButton(t("tel_graphs"), icon=ft.Icons.QUERY_STATS, visible=c.configured,
                                        on_click=lambda _e: self.app.page.run_task(
                                            ft.UrlLauncher().launch_url, f"https://aprs.fi/telemetry/a/{c.callsign}"))
        # running in the background (Android) and keeping the screen on
        self.run_bg = ft.Checkbox(label=t("run_background"), value=c.run_background)
        self.last_heard_box = ft.Dropdown(label=t("lh_box"), value=c.last_heard_box, width=320,
                                          options=[ft.DropdownOption(key=k, text=t(f"lh_{k}")) for k in ("off", "rf", "all")])
        self.keep_screen = ft.Dropdown(label=t("keep_screen"), value=c.keep_screen_on if c.keep_screen_on in (
            keep_screen.MODES) else "never", width=320,
            options=[ft.DropdownOption(key=k, text=t(f"keep_{k}")) for k in keep_screen.MODES])
        self.sound_boxes = {key: ft.Checkbox(label=t(key), value=getattr(c, key))
                            for key in ("sound_tx", "sound_messages", "sound_acked", "sound_chat", "sound_tak", "sound_road", "sound_meet")}
        self.check_updates = ft.Checkbox(label=t("check_updates"), value=c.check_updates,
                                         visible=not distribution.store_updates())  # Google Play updates it
        self.update_beta = ft.Checkbox(label=t("update_beta"), value=c.update_beta,
                                       visible=not distribution.store_updates())  # testers: the betas too
        self.theme = ft.Dropdown(label=t("theme"), value=c.theme if c.theme in ("auto", "light", "dark") else "auto",
                                 width=240,
                                 options=[ft.DropdownOption(key="auto", text=t("theme_auto")),
                                          ft.DropdownOption(key="light", text=t("theme_light")),
                                          ft.DropdownOption(key="dark", text=t("theme_dark"))],
                                 on_select=self._preview_look)
        self.scheme = ft.Dropdown(label=t("color_scheme"), value=theme.scheme_name(c.color_scheme), width=240,
                                  options=[ft.DropdownOption(key=k, text=t(f"scheme_{k}")) for k in theme.SCHEMES],
                                  on_select=self._preview_look)
        self.start_mode = ft.Dropdown(label=t("start_mode"), value=c.start_mode, width=420, visible=not self.app.mobile,
                                      options=[ft.DropdownOption(key=m, text=t(f"start_{m}")) for m in START_MODES])
        self.start_hint = ft.Text(t("start_mode_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                  visible=not self.app.mobile)
        self.menu_hidden = ft.Checkbox(label=t("menu_hidden"), value=c.menu_hidden, visible=not self.app.mobile,
                                       on_change=lambda e: self.app.set_menu_hidden(bool(e.control.value)))
        # how the map draws the stations (they were in the map's menu): kept with Save, like the rest of the form
        self.map_tag_colors = ft.Checkbox(label=t("map_tag_colors"), value=c.map_tag_colors)
        self.map_aprs_symbols = ft.Checkbox(label=t("map_aprs_symbols"), value=c.map_aprs_symbols)
        self.map_spread = ft.Checkbox(label=t("map_spread"), value=c.map_spread)
        on = maptags.chosen(c.map_tag_fields)
        self.tag_fields = {key: ft.Checkbox(label=t(name), value=key in on)
                           for key, name in (("speed", "tag_speed"), ("altitude", "tag_altitude"),
                                             ("weather", "tag_weather"), ("age", "tag_age"))}
        self.map_course_arrow = ft.Checkbox(label=t("tag_arrow"), value=c.map_course_arrow)
        self.language = ft.Dropdown(label=t("language"), value=c.language or "", width=240,
                                    options=[ft.DropdownOption(key="", text=t("lang_auto")),
                                             *[ft.DropdownOption(key=code, text=name)
                                               for code, name in LANGUAGES.items()]])

        # units: as the phone / computer is set (what that is, in brackets), or chosen
        country = i18n.system_country()
        sys_d, sys_t, sys_p = (units.system_distance(country), units.system_temperature(country),
                               units.system_pressure(country))
        self.units_distance = ft.Dropdown(
            label=t("units_distance"), value=c.units_distance, width=240,
            options=[ft.DropdownOption(key="", text=f"{t('units_system')} ({sys_d})"),
                     ft.DropdownOption(key="km", text=t("units_km")), ft.DropdownOption(key="mi", text=t("units_mi"))])
        self.units_temperature = ft.Dropdown(
            label=t("units_temperature"), value=c.units_temperature, width=240,
            options=[ft.DropdownOption(key="", text=f"{t('units_system')} (°{sys_t})"),
                     ft.DropdownOption(key="C", text="°C Celsius"), ft.DropdownOption(key="F", text="°F Fahrenheit")])
        self.units_pressure = ft.Dropdown(
            label=t("units_pressure"), value=c.units_pressure, width=240,
            options=[ft.DropdownOption(key="", text=f"{t('units_system')} ({sys_p})"),
                     ft.DropdownOption(key="hPa", text="hPa (mbar)"), ft.DropdownOption(key="inHg", text="inHg")])

        # dates and the clock: as the system (what that gives, in brackets), or chosen; shown with today's date
        now = time.time()
        sys_u = units.Units.choose("", "", country, language=t.language)
        samples = {f: units.Units(date_format=f).date_text(now) for f in units.DATE_FORMATS}
        self.date_format = ft.Dropdown(
            label=t("units_date"), value=c.date_format, width=290,
            options=[ft.DropdownOption(key="", text=f"{t('units_system')} ({samples[sys_u.date_format]})"),
                     *[ft.DropdownOption(key=f, text=samples[f]) for f in units.DATE_FORMATS]])
        clock_sample = {k: units.Units(clock=k).time_text(now) for k in ("24", "12")}
        self.clock_format = ft.Dropdown(
            label=t("units_clock"), value=c.clock_format, width=240,
            options=[ft.DropdownOption(key="", text=f"{t('units_system')} ({clock_sample[sys_u.clock]})"),
                     ft.DropdownOption(key="24", text=t("clock_24", t=clock_sample["24"])),
                     ft.DropdownOption(key="12", text=t("clock_12", t=clock_sample["12"]))])

        # the objects' API for other programs: off, this computer only, or the network too; a key to copy
        self.api_on = ft.Checkbox(label=t("api_on"), value=c.api_enabled, on_change=lambda _e: self._api_changed())
        self.api_lan = ft.Checkbox(label=t("api_lan"), value=c.api_lan, on_change=lambda _e: self._api_changed())
        self.api_send = ft.Checkbox(label=t("api_send"), value=c.api_send)
        self.api_port = ft.TextField(label=t("port"), value=str(c.api_port), width=120, input_filter=num, keyboard_type=ft.KeyboardType.NUMBER,
                                     on_change=lambda _e: self._api_changed())
        self.api_key = ft.Text(c.api_key or "", font_family="monospace", selectable=True, size=13)
        self.api_url = ft.Text(size=13, selectable=True, color=ft.Colors.PRIMARY)
        self.api_state = ft.Text(size=12)
        self.api_box = ft.Column([
            ft.Row([self.api_lan, self.api_port], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            self.api_send,
            ft.Row([ft.Text(t("api_key"), size=13), self.api_key], wrap=True),
            ft.Row([ft.OutlinedButton(t("api_copy"), icon=ft.Icons.CONTENT_COPY, on_click=self._api_copy),
                    ft.OutlinedButton(t("api_new"), icon=ft.Icons.KEY, on_click=self._api_new_key)], wrap=True),
            self.api_url, self.api_state,
        ], spacing=8, tight=True)
        self._api_changed(update=False)

        # Mic-E: the position shorter on air, with a status; EMERGENCY asks first (and always goes as Mic-E)
        self.message_ascii = ft.Checkbox(label=t("message_ascii"), value=c.message_ascii)
        self.message_ids = ft.Checkbox(label=t("msg_ids"), value=c.message_ids)
        self.msg_retries = ft.TextField(label=t("msg_retries"), value=c.msg_retries, width=320,
                                        helper=t("msg_retries_hint"))
        self.msg_groups = ft.TextField(label=t("msg_groups"), value=c.message_groups, width=320,
                                       helper=t("msg_groups_helper"))
        self.backup = BackupSection(self.app, c)
        # Mic-E EMERGENCY: for all profiles (it stays on across a switch), only after a clear yes
        self.sos = ft.Checkbox(label=t("mice_sos_switch"), value=c.mic_e_status == "emergency",
                               on_change=self._sos_changed,
                               label_style=ft.TextStyle(color=ft.Colors.ERROR, weight=ft.FontWeight.BOLD))
        # privacy: how exact our position goes out, and whether speed, course and altitude go with it
        self.ambiguity = ft.Dropdown(
            label=t("priv_ambiguity"), value=str(c.position_ambiguity), width=320,
            options=[ft.DropdownOption(key="0", text=t("priv_exact"))] + [
                ft.DropdownOption(key=str(level), text=t("priv_about", dist=units.current.distance_short(km)))
                for level, km in AMBIGUITY_KM.items() if level])
        self.send_motion = ft.Checkbox(label=t("priv_motion"), value=c.send_motion)
        self.send_altitude = ft.Checkbox(label=t("priv_altitude"), value=c.send_altitude)
        self.wl_password = ft.TextField(label=self.t("wl_password"), value=c.winlink_password, width=420, password=True,
                                        can_reveal_password=True, helper=self.t("wl_password_help"))
        self._wl_password_synced = c.winlink_password

        self.error = ft.Text(color=ft.Colors.ERROR)
        self.intro = ft.Text(t("first_run"), color=ft.Colors.PRIMARY, visible=not c.configured)
        self._connection_changed(update=False)
        self._tnc_enabled_changed(update=False)
        self._show_tnc()
        self._aprsis_changed(update=False)
        first = not c.configured  # the very first time: the blocks that must be filled in are open
        form = ft.Column(
            [
                self.intro,
                # the language, units and formats, what happens at the start, updates, the background
                _section(t("app_section"), ft.Icons.TUNE, ft.Row([self.language]),
                         ft.Row([self.units_distance, self.units_temperature, self.units_pressure], wrap=True),
                         ft.Row([self.date_format, self.clock_format], wrap=True),
                         self.last_heard_box, ft.Text(t("lh_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         self.start_mode, self.start_hint,
                         self.check_updates, self.update_beta,
                         # running in the background (a phone) and keeping the screen on
                         ft.Divider(height=8),
                         ft.Text(t("bg_section"), weight=ft.FontWeight.BOLD),
                         *([self.run_bg, ft.Text(t("bg_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]
                           if self.app.mobile else []),
                         self.keep_screen,
                         ft.Row([ft.OutlinedButton(t("about"), icon=ft.Icons.INFO_OUTLINE,
                                                   on_click=lambda _e: self._about())])),
                station := _section(t("station"), ft.Icons.PERSON_PIN_CIRCLE,
                         ft.Row([self.call, ft.TextButton(t("wiz_again"), icon=ft.Icons.AUTO_FIX_HIGH,
                                                          on_click=lambda _e: wizard.show(self.app))],
                                wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER), self.profile_rows,
                         ft.Row([self.comment]), ft.Divider(height=8), self.sos,
                         ft.Text(t("mice_sos_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         expanded=first),
                # the GPS (each profile chooses whether it uses it, Station) and what our position tells others
                _section(t("loc_section"), ft.Icons.MY_LOCATION,
                         ft.Text(t("loc_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         *([self.gps_phone_hint] if self.app.mobile else
                           [self.gps_type, self.gps_row, self.gps_hint, self.gpsd_row, self.gpsd_hint]),
                         self.gps_now,
                         ft.Divider(height=8),
                         ft.Text(t("priv_section"), weight=ft.FontWeight.BOLD),
                         self.ambiguity, self.send_motion, self.send_altitude,
                         ft.Text(t("priv_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)),
                trk := _section(t("trk_section"), ft.Icons.ROUTE, self.trk_still, self.trk_hint,
                                self.trk_accurate, self.trk_accurate_hint,
                                self.offer_tracker, self.offer_tracker_off),
                # the radio side: the link to the TNC, and the digipeater path the packets go out with
                tnc := _section(t("tnc_section"), ft.Icons.CABLE, self.tnc_enabled, self.tnc_box, self.connection, self.tcp_row, self.serial_row, self.ble_show_all, self.baud_note, self.init_box, self.pi_box, self.kiss_box, self.dw_box, self.timing_box, self.tx_on_start, self.path, self.radio_freq_row, expanded=first),
                _section(t("aprsis"), ft.Icons.PUBLIC, self.aprsis, self.licence_box, self.is_fields, self.is_state),
                _section(t("digi"), ft.Icons.REPEAT, self.digi_mode, self.digi_hops, self.digi_viscous, self.digi_aliases,
                         self.digi_hint,
                         # the digipeater's (and iGate's) numbers as telemetry, for aprs.fi's graphs
                         ft.Divider(height=8),
                         ft.Text(t("tel_section"), weight=ft.FontWeight.BOLD),
                         ft.Row([self.tel_via, self.tel_minutes], wrap=True),
                         ft.Text(t("tel_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT), self.tel_last, self.tel_graphs),
                # Messaging: how messages go out, who may connect, what is answered by itself; the message groups
                # read (APRS 1.2 ch. 14); the message templates
                _section(t("messaging_section"), ft.Icons.FORUM_OUTLINED, self.incoming, self.answer_queries,
                         self.message_ascii,
                         ft.Text(t("message_ascii_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         self.message_ids,
                         ft.Text(t("msg_ids_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         self.msg_retries, self.wl_password,
                         ft.Divider(height=8),
                         self.msg_groups,
                         ft.Text(t("msg_groups_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Divider(height=8),
                         ft.Text(t("tpl_title"), weight=ft.FontWeight.BOLD),
                         ft.Text(t("tpl_settings_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Row([ft.OutlinedButton(t("tpl_manage"), icon=ft.Icons.EDIT_OUTLINED,
                                                   on_click=lambda _e: edit_templates(self.app))])),
                _section(t("aprsfi_section"), ft.Icons.HISTORY,
                         ft.Text(t("aprsfi_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         self.aprsfi_key, self.aprsfi_calls,
                         ft.TextButton(t("aprsfi_account"), icon=ft.Icons.OPEN_IN_NEW, url=aprsfi.ACCOUNT)),
                _section(t("logbook_section"), ft.Icons.CLOUD_UPLOAD_OUTLINED,
                         ft.Text(t("logbook_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         self.qrz_key, self.eqsl_user, self.eqsl_password, self.eqsl_nickname),
                _section(t("tak"), ft.Icons.RADAR, ft.Row([self.tak_callsign, self.tak_team, self.tak_role], wrap=True),
                         self.tak_interval, self.tak_uvcore, ft.Divider(height=8),
                         ft.Text(t("tak_net_title"), weight=ft.FontWeight.BOLD),
                         ft.Text(t("tak_net_hint_phone" if self.app.mobile else "tak_net_hint"), size=12,
                                 color=ft.Colors.ON_SURFACE_VARIANT),
                         self.tak_net_out, self.tak_net_rf_only, self.tak_net_targets, self.tak_net_in,
                         self.tak_net_icons,
                         ft.Row([ft.OutlinedButton(t("tak_iconset_save"), icon=ft.Icons.DOWNLOAD,
                                                   on_click=self._save_tak_iconset)]),
                         ft.Text(t("tak_iconset_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)),
                # VARA FM / HF and Data2G: programs for a computer – nothing of them on a phone
                *([] if self.app.mobile else [_section("VARA · Data2G", walkie_talkie(ft.Colors.PRIMARY), ft.Row([self.vara_host, self.vara_port], wrap=True),
                         ft.Text(t("vara_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Text(t("vara_kiss_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Row([ft.OutlinedButton(t("d2g_vara"), icon=ft.Icons.SETTINGS_INPUT_ANTENNA,
                                                   on_click=lambda _e: self._data2g("vara")),
                                 ft.TextButton(t("d2g_docs"), icon=ft.Icons.OPEN_IN_NEW,
                                               on_click=lambda _e: self.app.page.run_task(
                                                   ft.UrlLauncher().launch_url, DATA2G_DOCS))], wrap=True),
                         ft.Text(t("d2g_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT))]),
                *([] if self.app.mobile else [_section(t("bbs"), ft.Icons.DNS, ft.Row([self.bbs_ssid]),
                         ft.Text(t("bbs_more"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Row([ft.OutlinedButton(t("bbs_more_open"), icon=ft.Icons.TUNE,
                                                   on_click=lambda _e: self._open_bbs_settings())]))]),
                self._maps_section(),
                # the imported routes and markers (GPX, KML): their order for the Routes window (applies at once)
                routes_block := _section(t("routes_section"), ft.Icons.ALT_ROUTE, nav_ui.routes_arrange(self.app)),
                self._alerts_section(),
                # the API: computers only (as BBS SERVER) – other programs on a phone or tablet make no sense
                *([] if self.app.mobile else [
                    _section(t("api_section"), ft.Icons.API,
                             ft.Text(t("api_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                             self.api_on, self.api_box,
                             ft.TextButton(t("api_docs"), icon=ft.Icons.OPEN_IN_NEW,
                                           on_click=lambda _e: self.app.page.run_task(ft.UrlLauncher().launch_url,
                                                                                      API_DOCS)))]),
                # how the app looks: light or dark, its colours, the menu (shown at once, kept with Save)
                _section(t("appearance_section"), ft.Icons.PALETTE_OUTLINED,
                         ft.Row([self.theme, self.scheme], wrap=True), self.menu_hidden,
                         ft.Divider(height=8),
                         self.map_aprs_symbols, self.map_tag_colors, self.map_spread,
                         ft.Text(t("map_tags_title"), weight=ft.FontWeight.BOLD),
                         *self.tag_fields.values(), self.map_course_arrow,
                         ft.Text(t("map_tags_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)),
                # everything that pops up or sounds: the highlighted callsigns, warnings and stations ahead, the sounds
                _section(t("notif_section"), ft.Icons.NOTIFICATIONS_OUTLINED, self.tracked, self.watch_box,
                         ft.Divider(height=8),
                         self.road_alerts, self.meet_alerts, self.road_km,
                         ft.Text(t("road_alerts_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                         ft.Divider(height=8),
                         ft.Text(t("sounds"), weight=ft.FontWeight.BOLD), *self.sound_boxes.values(),
                         ft.Row([ft.OutlinedButton(t("sound_test"), icon=ft.Icons.PLAY_ARROW,
                                                   on_click=self._test_sounds)])),
                _section(t("backup_section"), ft.Icons.BACKUP, *self.backup.controls()),
                self.error,
                ft.Row([ft.FilledButton(t("save"), icon=ft.Icons.SAVE, on_click=self._save)]),
                ft.Container(height=72),  # room for the floating Save over the end of the form
            ],
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            expand=True,
            spacing=8,
        )
        _compact(form)
        _tint_sections(form.controls)
        self._help_buttons(form.controls)
        self.form = form
        self.blocks = [ctl for ctl in form.controls if isinstance(ctl, ft.Card)
                       and isinstance(ctl.content, ft.ExpansionTile)]
        self.opened_by_search: set[int] = set()
        # a word anywhere in a block (its title, a field, a hint, a choice): only the blocks that say it, opened
        # a slim box (a button inside made it 48+ px high): the examples only where they fit; the clear button
        # beside it, while something is typed
        hint = t("settings_search")
        self.search = ft.TextField(hint_text=hint.split(" (")[0] if self.app.compact else hint,
                                   prefix_icon=ft.Icons.SEARCH, dense=True, expand=True, text_size=TEXT,
                                   content_padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                                   on_change=self._search_changed)
        self.search_clear = ft.IconButton(ft.Icons.CLOSE, tooltip=t("close"), visible=False,
                                          on_click=self._search_clear)
        self.search_none = ft.Text(t("settings_search_none"), color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
        form.controls[1:1] = [self.search_none]
        self.station_tile = station.content
        self.tnc_tile = tnc.content
        trk.key = ft.ScrollKey(TRACKER_KEY)  # the tracker's menu opens Settings here
        station.key = ft.ScrollKey(STATION_KEY)  # the profile picker's "Edit profiles" opens Settings here
        self.trk_tile = trk.content
        routes_block.key = ft.ScrollKey(ROUTES_KEY)  # the Routes window's Arrange opens Settings here
        self.routes_tile = routes_block.content
        self._mark_call()
        # the help, at the chapters about Settings (searched for what was typed here, if anything)
        help_btn = ft.IconButton(ft.Icons.HELP_OUTLINE, tooltip=t("help"),
                                 on_click=lambda _e: manual.open_help(self.app, manual.settings_chapter(
                                     "cs" if t.language == "cs" else "en"), self.search.value or ""))
        # while something is changed and not saved: Save floats at the bottom of the screen, wherever the form
        # is scrolled to. Always there, only slid below the edge (and off) while nothing is changed: a control
        # added to the screen while typing took the focus from the field typed in (the macOS app)
        self.float_save = ft.FilledButton(t("save"), icon=ft.Icons.SAVE, on_click=self._float_save_click,
                                          elevation=6, disabled=True, offset=FLOAT_HIDDEN,
                                          animate_offset=ft.Animation(200, ft.AnimationCurve.EASE_OUT))
        self.float_row = ft.Row([self.float_save], alignment=ft.MainAxisAlignment.CENTER,
                                left=0, right=0, bottom=16)
        self._watched: set[int] = set()
        _watch(form, self._show_float_save, self._watched)
        page = ft.Column([ft.Row([self.search, self.search_clear, help_btn], spacing=0,
                                 vertical_alignment=ft.CrossAxisAlignment.CENTER), form], expand=True, spacing=8,
                         horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        return ft.Stack([page, self.float_row], expand=True)

    def _show_float_save(self, update: bool = True) -> None:
        """The floating Save while the form differs from what is saved."""
        button = getattr(self, "float_save", None)
        if button is None:
            return
        _watch(self.prof_list, self._show_float_save, self._watched)  # a profile added since
        shown = self.dirty()
        if shown == (not button.disabled):
            return
        button.disabled = not shown
        button.offset = FLOAT_SHOWN if shown else FLOAT_HIDDEN
        if update:
            try:
                button.update()  # the button alone: nothing else on the screen is touched while typing
            except RuntimeError:  # not on the screen (yet)
                pass

    async def _float_save_click(self, _e) -> None:
        """Saved from the floating button: what is wrong said here (the message under the form is out of view)."""
        if not await self._save(None) and self.error.value:
            self.app.toast(self.error.value, error=True)

    def _help_buttons(self, controls: list[ft.Control]) -> None:
        """A small ? after each block's title: the help opened at that block's chapter."""
        lang = self.t.language
        for card in controls:
            if not (isinstance(card, ft.Card) and isinstance(card.content, ft.ExpansionTile)):
                continue
            tile = card.content
            if not isinstance(tile.title, ft.Text):
                continue
            chapter = manual.section_chapter(lang, tile.title.value or "")
            if chapter is None:
                continue
            tile.title = ft.Row([tile.title, ft.IconButton(
                ft.Icons.HELP_OUTLINE, icon_size=18, tooltip=self.t("help"),
                style=ft.ButtonStyle(padding=4), visual_density=ft.VisualDensity.COMPACT,
                icon_color=ft.Colors.ON_SURFACE_VARIANT,
                on_click=lambda _e, c=chapter: manual.open_help(self.app, c))],
                spacing=2, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    def _search_changed(self, _e=None) -> None:
        words = _plain(self.search.value or "").split()
        self.search_clear.visible = bool(self.search.value)
        found = 0
        for i, card in enumerate(self.blocks):
            tile = card.content
            if not words:  # all back, folded as before the search
                card.visible = True
                if i in self.opened_by_search:
                    tile.expanded = False
                continue
            hit = all(w in _section_text(card) for w in words)
            card.visible = hit
            found += hit
            if hit and not tile.expanded:
                tile.expanded = True
                self.opened_by_search.add(i)
        if not words:
            self.opened_by_search.clear()
        self.search_none.visible = bool(words) and not found
        self.app.update_shown()

    def _search_clear(self, _e=None) -> None:
        self.search.value = ""
        self._search_changed()

    def _call_changed(self, _e=None) -> None:
        self._mark_call()
        if getattr(self, "prof_rows", None):
            self._prof_refresh()  # the profiles' callsigns (and names that are just the callsign) follow

    def _mark_call(self) -> None:
        """Without a callsign nothing works: the field is framed red until there is one (and it is saved)."""
        missing = not (self.call.value or "").strip() or not self.engine.config.configured
        empty = not (self.call.value or "").strip()
        self.call.border_color = ft.Colors.ERROR if missing else None
        self.call.focused_border_color = ft.Colors.ERROR if missing else None
        self.call.error = "!" if empty else None  # short: the field is narrow, the message says the rest
        try:
            self.call.update()
        except RuntimeError:  # not on the screen yet: drawn with the rest
            pass

    def open_tnc(self) -> None:
        """The first start's assistant: a TNC is to be set up – its block open, the others folded."""
        self.station_tile.expanded = False
        self.tnc_tile.expanded = True

    async def open_tracker(self) -> None:
        """The tracker's menu (Tracker settings…): its block open and scrolled to, whatever was searched for."""
        if self.search.value:  # the block may be hidden by a search
            self.search.value = ""
            self._search_changed()
        self.trk_tile.expanded = True
        self.app.update_shown()
        await asyncio.sleep(0.1)  # the screen drawn first, then scrolled
        try:
            await self.form.scroll_to(scroll_key=TRACKER_KEY, duration=300)
        except RuntimeError:  # not on the screen
            pass

    async def open_routes(self, rid: str | None = None) -> None:
        """The Routes window (Arrange), a route's or a waypoint's box (the file's settings): the Routes and markers
        block open and scrolled to – with that file's row open and in view."""
        if self.search.value:  # the block may be hidden by a search
            self.search.value = ""
            self._search_changed()
        self.routes_tile.expanded = True
        tile = getattr(self.app.nav, "settings_tiles", {}).get(rid) if rid else None
        if tile is not None:
            tile.expanded = True
        self.app.update_shown()
        await asyncio.sleep(0.1)  # the screen drawn first, then scrolled
        try:
            await self.form.scroll_to(scroll_key=(tile is not None and nav_ui.file_key(self.app, rid)) or ROUTES_KEY,
                                      duration=300)
        except RuntimeError:  # not on the screen
            pass

    async def open_station(self) -> None:
        """The profile picker (Edit profiles): the Station block open and scrolled to, the active profile open
        and the others folded, whatever was searched for."""
        if self.search.value:  # the block may be hidden by a search
            self.search.value = ""
            self._search_changed()
        self.station_tile.expanded = True
        for i, row in enumerate(self.prof_rows):
            row["tile"].expanded = i == self.prof_active
        self.app.update_shown()
        await asyncio.sleep(0.1)  # the screen drawn first, then scrolled
        try:
            await self.form.scroll_to(scroll_key=STATION_KEY, duration=300)
        except RuntimeError:  # not on the screen
            pass

    async def require_call(self) -> None:
        """Someone wants to leave Settings with no callsign saved: back to its field."""
        if self.search.value:  # the station's block may be hidden by a search
            self.search.value = ""
            self._search_changed()
        self.station_tile.expanded = True
        self._mark_call()
        self.app.update_shown()
        try:
            await self.call.focus()
        except RuntimeError:
            pass

    async def _test_sounds(self, _e) -> None:
        """Each sound once, so they can be heard before choosing."""
        for kind in ("tx", "message", "acked", "chat", "tak", "road", "meet"):
            self.app.sounds.play(kind, force=True)
            await asyncio.sleep(0.8)

    def show_position(self, lat: float, lon: float) -> None:
        """Set on the map: the active profile's typed-in position."""
        if 0 <= self.prof_active < len(self.prof_rows):
            row = self.prof_rows[self.prof_active]
            row["lat"].value, row["lon"].value = str(lat), str(lon)

    # ─── the objects' API ───────────────────────────────────────────────

    def _api_changed(self, update: bool = True) -> None:
        """The key made when the API is first switched on; where it is reached; whether it runs (after Save)."""
        t = self.t
        on = bool(self.api_on.value)
        if on and not self.api_key.value:
            self.api_key.value = objects_api.new_key()
        self.api_box.visible = on
        from ..display import local_address  # noqa: PLC0415

        host = local_address() if self.api_lan.value else "127.0.0.1"
        self.api_url.value = f"http://{host}:{self.api_port.value or 8765}{objects_api.PREFIX}/objects"
        api = self.engine.api
        if api and api.server:
            self.api_state.value, self.api_state.color = t("api_running"), ft.Colors.GREEN
        elif api and api.error:
            self.api_state.value, self.api_state.color = t("api_error", error=api.error), ft.Colors.ERROR
        else:
            self.api_state.value, self.api_state.color = (t("api_after_save") if on else ""), ft.Colors.ON_SURFACE_VARIANT
        if update:
            self.app.update_shown()

    async def _api_copy(self, _e) -> None:
        await ft.Clipboard().set(self.api_key.value or "")
        self.app.toast(self.t("copied"))

    def _api_new_key(self, _e) -> None:
        """A new key: the old one stops working after Save (the programs that use it need the new one)."""
        self.api_key.value = objects_api.new_key()
        self.api_state.value, self.api_state.color = self.t("api_after_save"), ft.Colors.ON_SURFACE_VARIANT
        self.app.update_shown()

    def _about(self) -> None:
        from ..about import show_about  # noqa: PLC0415

        show_about(self.app)

    def _dw_log(self) -> None:
        """The end of Direwolf's output: the sound card it opened, audio levels, what it decoded, errors."""
        lines = list(direwolf.MODEM.log)[-120:] or [self.t("dw_log_empty")]
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Text("Direwolf"),
            content=ft.Column([ft.Text("\n".join(lines), size=11, font_family="monospace", selectable=True)],
                              scroll=ft.ScrollMode.AUTO, height=420, width=640),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.app.pop_dialog())]))

    def _port_options(self, current: str = "") -> list[ft.DropdownOption]:
        kind = self.connection.value if hasattr(self, "connection") else self.engine.config.connection
        if kind == "bt":  # the paired Bluetooth devices
            ports = [(d, d) for d in android_bt.list_devices()]
        elif kind == "ble":  # found by the last scan (the refresh button scans)
            ports = [(d, d) for d in ble.found]
        else:
            ports = [(d, d) for d in android_usb.list_devices()] if self.usb_ok else serial_ports()
        options = [ft.DropdownOption(key=d, text=desc) for d, desc in ports]
        if current and not any(d == current for d, _ in ports):
            options.insert(0, ft.DropdownOption(key=current, text=current))
        return options

    def _refresh_ports(self, _e) -> None:
        if self.connection.value == "ble":
            self.app.page.run_task(self._scan_ble)
            return
        self.device.options = self._port_options(self.device.value or "")
        if not self.device.options:
            self.app.toast(self.t("bt_none" if self.connection.value == "bt" else "no_ports"))
        self.app.update_shown()

    def _ble_scan_shown(self, scanning: bool) -> None:
        self._ble_scanning = scanning
        self.device.disabled = scanning
        self.device.label = self.t("ble_scanning") if scanning else self.t("ble_device")
        self.refresh_btn.visible = not scanning
        self.scan_ring.visible = scanning

    async def _scan_ble(self) -> None:
        """Bluetooth LE devices around (a few seconds), those offering KISS first."""
        if self._ble_scanning:  # the refresh button and switching to Bluetooth LE both scan: once is enough
            return
        self._ble_scan_shown(True)
        self.app.update_shown()
        try:
            found = await ble.scan()
        except Exception as err:  # noqa: BLE001 - Bluetooth off, not allowed …
            self._ble_scan_shown(False)
            self.app.update_shown()
            self.app.toast(str(err) or type(err).__name__)
            return
        self._ble_scan_shown(False)
        current = self.device.value or ""
        self.device.options = self._port_options(current)
        if not found and ble.hidden():  # devices around, none of them like a TNC
            self.app.toast(self.t("ble_none_likely", n=ble.hidden()))
        elif not found:
            self.app.toast(self.t("ble_none"))
        elif not current or current not in found:
            self.device.value = found[0]  # the nearest one offering KISS (or the first one seen)
        self.app.update_shown()

    def _ble_show_all_changed(self, _e=None) -> None:
        """The last scan's list again, with or without the devices that look like no TNC (no new scan)."""
        ble.set_show_all(bool(self.ble_show_all.value))
        self.device.options = self._port_options(self.device.value or "")
        self.app.update_shown()

    async def _save_tak_iconset(self, _e=None) -> None:
        """Our APRS symbols as an icon set ZIP for ATAK / WinTAK (a computer writes it, a phone hands it over)."""
        try:
            data = await asyncio.to_thread(tak_iconset.build)
            path = await ft.FilePicker().save_file(dialog_title=self.t("tak_iconset_save"),
                                                   file_name="aprs-iconset.zip", allowed_extensions=["zip"],
                                                   src_bytes=data)
            if path and not self.app.mobile:  # a computer: the picker only gives the place
                await asyncio.to_thread(Path(path).write_bytes, data)
            if path or self.app.mobile:
                self.app.toast(self.t("routes_saved", path=path) if path else self.t("tak_iconset_saved"))
        except Exception as err:  # noqa: BLE001
            self.app.toast(str(err), error=True)

    def _data2g(self, what: str) -> None:
        """Data2G on this computer, its default ports: KISS 8100 (APRS, broadcasts), VARA-compatible 8300 (sessions)."""
        if what in ("tnc", "vara_kiss"):
            self.connection.value, self.host.value, self.port.value = "tcp", "127.0.0.1", "8100"
            self._connection_changed(update=False)
            if what == "vara_kiss":
                self.app.toast(self.t("vara_kiss_set"), seconds=12)
                self.app.update_shown()
                return
        else:
            self.vara_host.value, self.vara_port.value = "127.0.0.1", "8300"
        self.app.toast(self.t("d2g_set"))
        self.app.update_shown()

    def _tnc_init_preset(self, _e=None) -> None:
        """A known TNC picked: its commands into KISS fill the field (still editable)."""
        self.tnc_init.value = dict(TNC_INIT_PRESETS).get(self.tnc_init_preset.value or "", "")
        self.app.update_shown()

    def _connection_changed(self, update: bool = True) -> None:
        kind = self.connection.value
        serial = kind in ("serial", "usb", "bt", "ble")
        self.dw_box.visible = kind == "direwolf"
        self.tcp_row.visible = not serial and kind != "direwolf"
        self.serial_row.visible = serial
        self.baudrate.visible = kind not in ("bt", "ble")  # a Bluetooth link has no line speed
        self.ble_show_all.visible = kind == "ble"
        # a serial port may be typed (/dev/ttyUSB0, a by-id path, COM12); Bluetooth and USB devices are only picked
        # from the list, never edited
        self.device.editable = kind == "serial"
        self.baud_note.visible = kind == "serial" and bool(suggested_baud(self.device.value or ""))
        self.init_box.visible = kind in ("serial", "usb")  # older hardware TNCs hang on a cable
        self.pi_box.visible = kind == "serial" and pirecover.is_raspberry()
        self.radio_freq_row.visible = kind in ("bt", "ble")  # the radios with a KISS TNC talk Bluetooth
        self.device.label = {"bt": self.t("bt_device"), "ble": self.t("ble_device")}.get(kind, self.t("device"))
        if update:
            self.device.options = self._port_options(self.device.value or "")
            if kind == "bt" and not self.device.options:
                self.app.toast(self.t("bt_none"))
            if kind == "ble" and not ble.found:
                self.app.page.run_task(self._scan_ble)
            self.app.update_shown()

    def _show_tnc(self) -> None:
        """How the TNC link is now (as saved, not as the form is), and what the buttons can do about it."""
        st = self.engine.status()
        off = st.get("tnc_off")
        connected = st["tnc_connected"]
        if off:
            text, color = self.t("tnc_off_state"), ft.Colors.OUTLINE
        elif connected:
            text, color = self.t("connected"), ft.Colors.GREEN
        else:
            err = self.t.error(st.get("tnc_error")) if st.get("tnc_error") else ""
            again = self.t("tnc_retry_in", s=st["tnc_retry_in"]) if st.get("tnc_retry_in") is not None else ""
            text = self.t("tnc_connecting") + (f" – {err}" if err else "") + (f" · {again}" if again else "")
            color = ft.Colors.ORANGE
        self.tnc_state.value = f"{self.t('tnc_state')}: {text}"
        self.tnc_state_icon.color = color
        # with the switch on, the button saves and connects (or applies changed settings); off, only the switch shows
        self.tnc_connect_btn.visible = bool(self.tnc_enabled.value)
        self.tnc_connect_btn.content = self.t("tnc_reconnect" if connected else "tnc_connect")
        # tuning needs the radio there: only with the TNC connected (it failed with "not connected" before)
        self.tune_btn.disabled = not connected
        self.tune_btn.tooltip = None if connected else self.t("radio_freq_need_tnc")

    def _tnc_enabled_changed(self, _e=None, update: bool = True) -> None:
        on = bool(self.tnc_enabled.value)
        for control in (self.connection, self.tcp_row, self.serial_row, self.init_box, self.dw_box, self.timing_box):
            control.disabled = not on  # kept, not lost: greyed while no TNC is wanted
        if update:
            self.app.update_shown()

    def _tnc_details(self, _e=None) -> None:
        """The link in plain lines to copy into a bug report; on Android with a classic Bluetooth TNC also what the
        phone knows about the device, and a receive-only scan of its RFCOMM channels."""
        conf = self.engine.config
        bt = self.app.android and conf.connection == "bt"

        def lines() -> list[str]:
            out = self.engine.connection.diagnostics()
            if bt:
                out += android_bt.device_info(conf.device)
            return out

        text = ft.Text("\n".join(lines()), selectable=True, size=12, font_family="monospace")
        logging.getLogger(__name__).info("TNC link details:\n%s", text.value)  # in app.log too (About › Copy log)
        stop = threading.Event()
        scan_btn = ft.TextButton(self.t("bt_scan"), icon=ft.Icons.RADAR, visible=bt)

        async def copy(_e) -> None:
            await ft.Clipboard().set(text.value or "")
            self.app.toast(self.t("copied"))

        def close(_e) -> None:
            stop.set()
            self.app.pop_dialog()

        async def scan(_e) -> None:
            scan_btn.disabled = True
            text.value += "\n\n" + self.t("bt_scan_running")
            self.app.update_shown()
            conn = self.engine.connection
            await conn.stop()  # one RFCOMM link at a time: the TNC's gives way to the scan
            loop = asyncio.get_running_loop()

            def progress(channel: int) -> None:
                def show() -> None:
                    text.value += f"\nch {channel}…"
                    self.app.update_shown()
                loop.call_soon_threadsafe(show)

            try:
                found = await asyncio.to_thread(android_bt.scan_channels, conf.device, progress, stop)
                text.value += "\n" + "\n".join(found)
            except Exception as err:  # noqa: BLE001 - said in the dialog
                text.value += f"\nScan failed: {err}"
            finally:
                if conf.tnc_enabled:
                    await conn.start()  # the TNC connects again by itself
                scan_btn.disabled = False
                self.app.update_shown()

        scan_btn.on_click = scan
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Text(self.t("tnc_details")),
            content=ft.Column([text, ft.Text(self.t("bt_scan_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                             visible=bt)], tight=True, scroll=ft.ScrollMode.AUTO, width=520),
            actions=[scan_btn, ft.TextButton(self.t("copy_text"), icon=ft.Icons.COPY, on_click=copy),
                     ft.TextButton(self.t("close"), on_click=close)]))

    async def _tnc_connect(self, _e=None) -> None:
        """Save (the whole form, as Save does) with the TNC on, and connect again with the settings as they are."""
        await self._tnc_switch(True)

    def _tnc_toggled(self, _e=None) -> None:
        """Use a TNC switched. On: its settings ready to edit, connected only by Save (or Save and connect) – a
        half-set port isn't opened. Off: saved and disconnected at once (its settings kept, greyed)."""
        if self.tnc_enabled.value:
            self._tnc_enabled_changed(update=False)
            self.tnc_connect_btn.visible = True
            self.app.update_shown()
            return
        self.app.page.run_task(self._tnc_switch, False)

    async def _tnc_switch(self, on: bool) -> None:
        """Use a TNC on or off (or Save and connect): the switch set and the whole form saved. When the form cannot be saved (an
        invalid field elsewhere), the switch goes back to how it was and the reason is shown here – it is
        otherwise written only at the bottom of the settings, out of sight, and the TNC stayed as it was."""
        was = bool(self.tnc_enabled.value)
        self.tnc_enabled.value = on
        self._tnc_enabled_changed()
        if await self._save(None):
            self._show_tnc()
            self.app.update_shown()
            return
        self.tnc_enabled.value = was
        self._tnc_enabled_changed()
        self.app.toast(self.error.value or self.t("invalid"), error=True, seconds=8)

    async def _radio_freq_set(self, _e) -> None:
        try:
            mhz = float((self.radio_freq.value or "").replace(",", "."))
            if not 30 <= mhz <= 1300:
                raise ValueError
        except ValueError:
            self.app.toast(self.t("radio_freq_bad"), error=True)
            return
        if await self.app.guard(self.engine.set_radio_frequency(mhz)):
            self.app.toast(self.t("radio_freq_sent", f=f"{mhz:.4f}".rstrip("0").rstrip(".")))

    async def _radio_freq_own(self, _e) -> None:
        if await self.app.guard(self.engine.set_radio_frequency(None)):
            self.app.toast(self.t("radio_freq_back"))

    def _digi_changed(self, update: bool = True) -> None:
        self.digi_hops.visible = self.digi_mode.value == "wide"  # WIDE1-1 is always one hop
        self.digi_viscous.visible = self.digi_mode.value == "fillin"
        if update:
            self.app.update_shown()

    def _aprsis_changed(self, update: bool = True) -> None:
        on = bool(self.aprsis.value)
        # typed once is enough; the box, not the field, is shown and hidden: a text field that starts
        # hidden does not appear when made visible later (Flet), so the sentence could not be typed
        self.licence_box.visible = on and not self.engine.config.licence_confirmed
        self.is_fields.visible = on
        if update:
            self.app.update_shown()

    def _show_gps_now(self) -> None:
        """The GPS the active profile uses (saved): where it says we are; none: that the position is typed in."""
        used = self.engine.config.gps_source
        self.gps_now.visible = used in ("phone", "usb", "gpsd")
        if not self.gps_now.visible:
            return
        source = self.t(f"gps_{used}").split(" (")[0]
        fix = self.engine.gps_fix()
        gps = self.engine.status().get("gps") or {}
        if used == "gpsd" and gps.get("gpsd"):  # which gpsd, and whether it answers
            source = f"gpsd {gps['gpsd']}"
            typed = f"{(self.gpsd_host.value or '').strip() or 'localhost'}:{(self.gpsd_port.value or '').strip() or 2947}"
            unsaved = f" · {self.t('tnc_connect')}: {typed}" if typed != gps["gpsd"] else ""  # a new address not saved yet
            if not fix:
                self.gps_now.value = (
                    f"{source}: {self.t('connected')} · {self.t('gps_nofix')} · {self.t('gps_sats', n=gps.get('satellites') or 0)}"
                    if gps.get("connected") and not gps.get("error") else
                    gps["error"] if gps.get("error") and not gps.get("connecting") else
                    f"{source}: {self.t('tnc_connecting')}" + (f" ({gps['error']})" if gps.get("error") else "")) + unsaved
                return
            if unsaved:
                self.gps_now.value = f"{source}: {fix.latitude:.5f}, {fix.longitude:.5f}{unsaved}"
                return
        if fix:
            accuracy = f" (±{units.current.length(fix.accuracy_m)})" if fix.accuracy_m else ""
            self.gps_now.value = f"{source}: {fix.latitude:.5f}, {fix.longitude:.5f}{accuracy}"
        else:
            self.gps_now.value = f"{source}: {self.t('gps_nofix')}"

    def _sync_wl_password(self) -> None:
        """Keep the password field in step when it was entered or cleared from Winlink/Messages."""
        saved = self.engine.config.winlink_password
        if saved == self._wl_password_synced:
            return
        if (self.wl_password.value or "").strip() == self._wl_password_synced:
            self.wl_password.value = saved
        self._wl_password_synced = saved

    def refresh(self) -> None:
        self._sync_wl_password()
        self._show_gps_now()
        self._show_tnc()
        s = self.engine.status().get("aprsis")
        if not s:
            self.is_state.value = ""
            return
        if s["verified"]:
            state = f"{self.t('verified')} ({s['server'] or ''})"
        elif s["connected"]:
            state = self.t("unverified")
        else:
            state = self.t("disconnected") + (f" – {s['error']}" if s.get("error") else "")
        self.is_state.value = f"{self.t('aprsis_state')}: {state}"

    def _trk_changed(self, update: bool = True) -> None:
        # fixed interval or SmartBeaconing is chosen per profile (Station); here what is for all of them
        self.trk_hint.value = f"{self.t('trk_per_profile')} {self.t('trk_hint_smart')}"
        if update:
            self.app.update_shown()

    def _prof_row(self, p: dict, expanded: bool = False) -> ft.Control:
        """One profile's block: folded, its title the name (and whether it is the active one)."""
        t, c = self.t, self.engine.config
        # the callsign it had: a name that is just that callsign follows a new SSID or callsign (on Save)
        row: dict = {"call": profiles.full_call(self._prof_base, p["ssid"])}
        sym = p.get("symbol") or c.symbol
        changed = lambda _e: self._prof_refresh()  # noqa: E731
        row["name"] = ft.TextField(label=t("profile_name"), value=p.get("name", ""), width=330,
                                   max_length=profiles.NAME_MAX, on_change=changed)
        row["ssid"] = ft.Dropdown(label=t("ssid"), value=str(p["ssid"]), width=330, on_select=changed,
                                  options=[ft.DropdownOption(key=str(n), text=label)
                                           for n, label in enumerate(ssid_labels(t.language))])
        row["symbol"] = SymbolPicker(self.app, sym, on_change=changed, width=330)
        own = p.get("comment")
        row["comment"] = ft.TextField(label=t("comment"), max_length=43, width=670,
                                      value=own if isinstance(own, str) else c.comment)
        # how this profile sends its position: nothing by itself, the beacon, the tracker (fixed or smart)
        own = lambda key, default: p[key] if key in p else default  # noqa: E731
        send = own("send", "off")
        row["trk_keep"] = own("tracker_mode", c.tracker_mode)  # the tracker's way while it is not the choice
        shown = row["trk_keep"] if send == "tracker" else send
        visible = lambda _e: self._prof_send_changed(row)  # noqa: E731
        row["send"] = ft.Dropdown(label=t("send_label"), value=shown, width=330, on_select=visible,
                                  options=[ft.DropdownOption(key=k, text=t(f"send_{k}"))
                                           for k in ("off", "beacon", "fixed", "smart")])
        bmin = int(own("beacon_minutes", c.beacon_minutes or profiles.BEACON_DEFAULT))
        row["beacon_min"] = ft.Dropdown(label=t("beacon_every"), value=str(bmin), width=330,
                                        options=[ft.DropdownOption(key=str(n), text=f"{n} min")
                                                 for n in sorted({*BEACON_MINUTES, bmin})])
        pmin = int(own("tracker_minutes", c.tracker_minutes))
        row["trk_min"] = ft.Dropdown(label=t("trk_minutes"), value=str(pmin), width=330,
                                     options=[ft.DropdownOption(key=str(n), text=f"{n} min")
                                              for n in sorted({*tracker.FIXED_MINUTES, pmin})])
        row["trk_move"] = ft.Dropdown(
            label=t("trk_profile"), value=own("tracker_profile", c.tracker_profile), width=330,
            options=[ft.DropdownOption(key=k, text=t(f"trk_{k}")) for k in ("walk", "bike", "car")])
        # where its position comes from: a fixed one (typed in, or picked on the map), or the GPS (My Location)
        source = own("gps_source", "gps" if c.gps_source in profiles.GPS_TYPES else "manual")
        row["source"] = ft.Dropdown(label=t("gps_source"), value=source, width=330, on_select=visible,
                                    options=[ft.DropdownOption(key=k, text=t(f"pos_from_{k}"))
                                             for k in profiles.SOURCES])
        lat, lon = (p["latitude"], p["longitude"]) if "latitude" in p else (c.latitude, c.longitude)
        row["lat"] = ft.TextField(label=t("latitude"), value="" if lat is None else str(lat), width=160)
        row["lon"] = ft.TextField(label=t("longitude"), value="" if lon is None else str(lon), width=160)
        row["pick"] = ft.OutlinedButton(t("pick_on_map"), icon=ft.Icons.MAP_OUTLINED,
                                        on_click=lambda _e: self._pick_on_map(row))
        row["where"] = ft.Row([row["lat"], row["lon"], row["pick"]], wrap=True,
                              vertical_alignment=ft.CrossAxisAlignment.CENTER)
        row["gps_note"] = ft.Text(t("profile_gps_note"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        # how it goes out: plain, compressed (shorter, ~1 m exact) or Mic-E (shortest, with a status)
        fmt = own("pos_format", "mic_e" if c.mic_e else "compressed" if c.compressed else "plain")
        row["format"] = ft.Dropdown(label=t("pos_format"), value=fmt, width=330, on_select=visible,
                                    options=[ft.DropdownOption(key=k, text=t(f"pos_{k}")) for k in profiles.FORMATS])
        status = own("mic_e_status", c.mic_e_status if c.mic_e_status in profiles.STATUSES else "en_route")
        row["status"] = ft.Dropdown(label=t("mice_status"), value=status, width=330,
                                    options=[ft.DropdownOption(key=k, text=t(f"mice_{k}")) for k in profiles.STATUSES])
        row["mice_hint"] = ft.Text(t("mice_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self._prof_send_changed(row, update=False)
        row["pic"] = ft.Text(size=22)
        row["title"] = ft.Text(weight=ft.FontWeight.BOLD, size=TEXT)
        row["badge"] = ft.Container(ft.Text(t("profile_active"), size=11, color=ft.Colors.ON_PRIMARY),
                                    bgcolor=ft.Colors.PRIMARY, border_radius=8,
                                    padding=ft.Padding.symmetric(horizontal=6, vertical=1))
        row["sub"] = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        row["use"] = ft.TextButton(t("profile_use"), icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
                                   on_click=lambda _e: self.app.page.run_task(self._prof_use, row))
        row["remove"] = ft.TextButton(t("profile_remove"), icon=ft.Icons.DELETE_OUTLINE,
                                      style=ft.ButtonStyle(color=ft.Colors.ERROR),
                                      on_click=lambda _e: self._prof_remove(row))
        body = ft.Column([row["name"],
                          ft.Row([row["ssid"], row["symbol"].control], wrap=True,
                                 vertical_alignment=ft.CrossAxisAlignment.CENTER),
                          row["comment"],
                          ft.Row([row["send"], row["beacon_min"], row["trk_min"], row["trk_move"]], wrap=True),
                          ft.Row([row["source"], row["gps_note"]], wrap=True,
                                 vertical_alignment=ft.CrossAxisAlignment.CENTER),
                          row["where"],
                          ft.Row([row["format"], row["status"]], wrap=True), row["mice_hint"],
                          ft.Row([row["use"], row["remove"]], wrap=True)], spacing=8, tight=True)
        _compact(body)
        shape = ft.RoundedRectangleBorder(radius=10)
        row["tile"] = ft.ExpansionTile(
            title=ft.Row([row["title"], row["badge"]], spacing=8, tight=True,
                         vertical_alignment=ft.CrossAxisAlignment.CENTER),
            subtitle=row["sub"], expanded=expanded, maintain_state=True,
            leading=ft.ReorderableDragHandle(
                ft.Row([ft.Icon(ft.Icons.DRAG_INDICATOR, size=20, color=ft.Colors.ON_SURFACE_VARIANT), row["pic"]],
                       spacing=4, tight=True), tooltip=t("profile_drag"), mouse_cursor=ft.MouseCursor.GRAB),
            shape=shape, collapsed_shape=shape, dense=True,
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.ON_SURFACE),
            collapsed_bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.ON_SURFACE),
            expanded_cross_axis_alignment=ft.CrossAxisAlignment.START, expanded_alignment=ft.Alignment.TOP_LEFT,
            controls=[ft.Container(body, padding=ft.Padding.only(left=12, right=12, top=8, bottom=8))])
        self.prof_rows.append(row)
        return row["tile"]

    def _prof_refresh(self, update: bool = True) -> None:
        """The blocks' titles: name (or callsign), callsign and symbol, which one is active."""
        base = profiles.split_call(self.call.value or self._prof_base)[0]
        for i, row in enumerate(self.prof_rows):
            call = profiles.full_call(base, int(row["ssid"].value or 0))
            sym = row["symbol"].value or "/-"
            pic, sym_name, _known = symbol_info(sym[:1], sym[1:], self.t.language)
            row["pic"].value = pic
            row["title"].value = profiles.renamed(row["name"].value, row["call"], call)
            row["sub"].value = f"{call} · {sym_name or sym}"
            row["name"].hint_text = call
            active = i == self.prof_active
            row["badge"].visible = active
            row["use"].visible = not active
            row["remove"].visible = len(self.prof_rows) > 1
        self._show_float_save(update=False)
        if update:
            self.app.update_shown()

    def _prof_add(self, _e=None) -> None:
        """One more profile: a copy of the active one (SSID, symbol, comment, how and where from it sends its
        position), without a name yet."""
        src = self.prof_rows[self.prof_active] if 0 <= self.prof_active < len(self.prof_rows) else None
        p = self._prof_item(src, "") if src else {"ssid": 0, "symbol": self.engine.config.symbol}
        p.pop("name", None)
        if not isinstance(p.get("latitude"), float) or not isinstance(p.get("longitude"), float):
            p.pop("latitude", None)
            p.pop("longitude", None)
        for row in self.prof_rows:
            row["tile"].expanded = False
        self.prof_list.controls.append(self._prof_row(p, expanded=True))
        self.prof_rows[-1]["call"] = ""  # new: its name follows its callsign until one is typed
        self._prof_refresh()

    async def _prof_use(self, row: dict) -> None:
        """This profile becomes the active one at once, as from the top bar's picker: the form is saved with it
        (with whatever else was changed). Not saved (e.g. something invalid): the active one stays."""
        before = self.prof_active
        self.prof_active = self.prof_rows.index(row)
        self._prof_refresh(update=False)
        if not await self._save(None):
            self.prof_active = before
            self._prof_refresh()
            self.app.toast(self.error.value or self.t("invalid"), error=True)
            return
        for other in self.prof_rows:
            other["tile"].expanded = other is row
        self._prof_refresh()
        call = self.engine.config.callsign
        name = row["title"].value
        self.app.toast(self.t("profile_now", call=call if name == call else f"{name} ({call})"))

    def _prof_reorder(self, e) -> None:
        """A profile dragged to another place (the list on the screen has moved it already): the same order
        here, kept on Save – the top bar's picker shows them so."""
        old, new = e.old_index, e.new_index
        if old is None or new is None or old == new:
            return
        active = self.prof_rows[self.prof_active] if 0 <= self.prof_active < len(self.prof_rows) else None
        self.prof_rows.insert(new, self.prof_rows.pop(old))
        self.prof_list.controls.insert(new, self.prof_list.controls.pop(old))
        if active is not None:
            self.prof_active = self.prof_rows.index(active)
        self._prof_refresh()

    def _prof_remove(self, row: dict) -> None:
        if len(self.prof_rows) < 2:
            return
        i = self.prof_rows.index(row)
        self.prof_rows.pop(i)
        self.prof_list.controls.remove(row["tile"])
        if i < self.prof_active or self.prof_active >= len(self.prof_rows):
            self.prof_active = max(0, self.prof_active - 1)
        self._prof_refresh()

    def _prof_saved(self, conf: Config) -> None:
        """Saved: what each profile is now named after (its name follows a later change of SSID or callsign
        only while it is that callsign), and which one is active."""
        self._prof_saved_row = self.prof_rows[self.prof_active] if 0 <= self.prof_active < len(self.prof_rows) else None
        self._prof_base = profiles.split_call(conf.callsign)[0]
        for row in self.prof_rows:
            row["call"] = profiles.full_call(self._prof_base, int(row["ssid"].value or 0))

    def _prof_send_changed(self, row: dict, update: bool = True) -> None:
        """What a profile's block shows: the beacon's or the tracker's interval as it sends; the typed-in
        position or a note on the GPS; the Mic-E status with Mic-E."""
        send = row["send"].value
        row["beacon_min"].visible = send == "beacon"
        row["trk_min"].visible = send == "fixed"
        row["trk_move"].visible = send == "smart"
        manual = row["source"].value == "manual"
        row["where"].visible = manual
        row["gps_note"].visible = not manual
        row["status"].visible = row["mice_hint"].visible = row["format"].value == "mic_e"
        if update:
            self.app.update_shown()

    def _prof_item(self, row: dict, call: str) -> dict:
        """A profile's block as it would be stored (call: the callsign typed, for a name that is just it)."""
        ssid = int(row["ssid"].value or 0)
        send = row["send"].value or "off"
        tracking = send in ("fixed", "smart")
        if tracking:
            row["trk_keep"] = send
        return {"name": profiles.renamed(row["name"].value, row["call"], profiles.full_call(call, ssid)),
                "ssid": ssid, "symbol": row["symbol"].value or "/-",
                "comment": (row["comment"].value or "").strip(),
                "send": "tracker" if tracking else send,
                "beacon_minutes": int(row["beacon_min"].value or profiles.BEACON_DEFAULT),
                "tracker_mode": send if tracking else row["trk_keep"],
                "tracker_minutes": int(row["trk_min"].value or 2),
                "tracker_profile": row["trk_move"].value or "car",
                "pos_format": row["format"].value or "plain",
                "mic_e_status": row["status"].value or "en_route",
                "gps_source": row["source"].value or "manual",
                "latitude": _coord_typed(row["lat"].value), "longitude": _coord_typed(row["lon"].value)}

    # ─── imported offline maps: take effect at once, no Save needed ─────

    def _alerts_section(self) -> ft.Control:
        """The US weather service's alerts: on or off, how strongly their areas are filled (both apply at once:
        the map shows the fill while the slider moves), whether the areas' outlines are here yet."""
        t, conf = self.t, self.engine.config
        self.alerts_on = ft.Checkbox(label=t("alerts_enabled"), value=conf.nws_alerts, on_change=self._alerts_changed)
        self.alerts_fill_text = ft.Text(t("alerts_opacity", pct=conf.alert_opacity))
        self.alerts_fill = ft.Slider(min=0, max=60, divisions=12, value=conf.alert_opacity,
                                     label="{value} %", on_change=self._alerts_fill_changed)
        self.alerts_status = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self._alerts_status()
        return _section(t("alerts_section"), ft.Icons.WARNING_AMBER, self.alerts_on,
                        ft.Text(t("alerts_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        self.alerts_fill_text, self.alerts_fill, self.alerts_status,
                        ft.Row([ft.OutlinedButton(t("alerts_clear"), icon=ft.Icons.DELETE_SWEEP,
                                                  on_click=self._clear_alerts)]))

    def _clear_alerts(self, _e=None) -> None:
        """Every weather alert off the board and the map, asked first (as forgetting the heard stations)."""
        app, n = self.app, self.engine.weather_alerts()
        if not n:
            app.toast(self.t("alerts_cleared", n=0))
            return

        def go(_e) -> None:
            app.pop_dialog()
            app.toast(self.t("alerts_cleared", n=self.engine.clear_alerts()))
            self._alerts_redraw()

        app.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(self.t("alerts_clear")),
            content=ft.Text(self.t("alerts_clear_ask", n=n), width=420),
            actions=[ft.TextButton(self.t("cancel"), on_click=lambda _e: app.pop_dialog()),
                     ft.FilledButton(self.t("alerts_clear_go"), icon=ft.Icons.DELETE_SWEEP, on_click=go,
                                     style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR))],
        ))

    def _alerts_status(self) -> None:
        areas = self.engine.nws_areas
        known = areas.loaded or any(f is not None and f.exists() for f in (areas.path, areas.fallback))
        self.alerts_status.value = (t := self.t)("alerts_areas", n=len(areas), source=areas.source) \
            if known and len(areas) else t("alerts_areas_none")

    def _alerts_redraw(self) -> None:
        self.app.save_config_soon()
        if self.app.has_view("map") and self.app.view("map").built:
            self.app.view("map").force()
        for key in ("bulletins", "wxalerts"):
            if self.app.has_view(key) and self.app.view(key).built:
                board = self.app.view(key)
                board._signature = None  # the same alerts, judged anew (by their areas, or as bulletins)
                board.refresh()
        self.app.update_shown()

    def _alerts_changed(self, e) -> None:
        self.engine.config.nws_alerts = bool(e.control.value)
        self.engine.refresh_is_filter()  # the alert messages asked from the server, or no longer
        self._alerts_redraw()

    def _alerts_fill_changed(self, e) -> None:
        pct = int(round(float(e.control.value or 0)))
        self.engine.config.alert_opacity = pct
        self.alerts_fill_text.value = self.t("alerts_opacity", pct=pct)
        self._alerts_redraw()

    def _maps_section(self) -> ft.Control:
        t = self.t
        self.maps_list = ft.Column(spacing=0)
        self.maps_busy = ft.Row([ft.ProgressRing(width=16, height=16, stroke_width=2), ft.Text(t("maps_importing"))],
                                visible=False)
        # several maps over one place: the most detailed one on top by itself, or in the list's order (issue #1)
        self.maps_auto = ft.Checkbox(label=t("maps_auto_order"), value=self.engine.config.map_auto_order,
                                     on_change=self._maps_auto_changed)
        self._list_maps()
        # APRSdos maps drawn as APRSdos did: on black, with nothing else under them (applies at once)
        self.dos_retro = ft.Checkbox(label=t("maps_dos_retro"), value=self.engine.config.map_dos_retro,
                                     on_change=self._dos_retro_changed)
        return _section(t("maps_section"), ft.Icons.TERRAIN,
                        ft.Text(t("maps_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(t("maps_dos_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        self.maps_list, self.maps_busy, self.maps_auto,
                        ft.Text(t("maps_auto_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        self.dos_retro,
                        ft.Row([ft.OutlinedButton(t("maps_import"), icon=ft.Icons.FILE_OPEN, on_click=self._import_maps)],
                               wrap=True))

    def _list_maps(self) -> None:
        opened = {str(source.path): source for _, source in offline_map.custom_maps()}
        opened.update({str(m.path): m for m in offline_map.dos_maps()})  # APRSdos maps: describe() too
        rows = []
        paths = self.engine.config.map_paths
        manual = not self.engine.config.map_auto_order and len(paths) > 1
        for i, path in enumerate(paths):
            source = opened.get(path)
            arrows = [
                ft.IconButton(ft.Icons.ARROW_UPWARD, tooltip=self.t("maps_up"), disabled=i == 0,
                              on_click=lambda _e, i=i: self.app.page.run_task(self._move_map, i, -1)),
                ft.IconButton(ft.Icons.ARROW_DOWNWARD, tooltip=self.t("maps_down"), disabled=i == len(paths) - 1,
                              on_click=lambda _e, i=i: self.app.page.run_task(self._move_map, i, 1)),
            ] if manual else []
            text = source.describe() if source else f"{Path(path).name} – {self.t('maps_broken')}"
            rows.append(ft.Row([
                ft.Icon(ft.Icons.TERRAIN if source else ft.Icons.ERROR_OUTLINE, size=18,
                        color=ft.Colors.PRIMARY if source else ft.Colors.ERROR),
                ft.Text(text, size=13, expand=True, tooltip=path),
                *arrows,
                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip=self.t("maps_remove"),
                              on_click=lambda _e, p=path: self.app.page.run_task(self._remove_map, p)),
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER))
        self.maps_list.controls = rows or [ft.Text(self.t("maps_none"), size=13, italic=True)]

    async def _import_maps(self, _e) -> None:
        try:
            files = await ft.FilePicker().pick_files(dialog_title=self.t("maps_import"), allow_multiple=True)
        except Exception as err:  # noqa: BLE001 - the picker is not there (some web setups)
            _LOGGER.warning("File picker failed: %s", err)
            files = None
        if not files:
            return
        if not any(f.path for f in files):
            self.app.toast(self.t("maps_web"))
            return
        self.maps_busy.visible = True
        self.app.update_shown()
        added, errors = [], []
        folder = self.app.folder / "maps"
        for f in files:
            if not f.path:
                continue
            try:
                found = await asyncio.to_thread(tilemaps.import_file, f.path, folder, not self.app.mobile)
                added += [str(p) for p in found]
            except tilemaps.MapError as err:
                _LOGGER.warning("Map %s not imported: %s", f.name, err)
                errors.append(f"{f.name}: {self.t('map_err_' + err.code)}")
            except OSError as err:
                errors.append(f"{f.name}: {err}")
        paths = self.engine.config.map_paths
        paths += [p for p in added if p not in paths]
        if added:
            await self.app.set_map_files(paths)
        self.maps_busy.visible = False
        self._list_maps()
        if errors:
            self.app.toast("\n".join(errors), seconds=12)
        elif added:
            self.app.toast(self.t("maps_added"), seconds=8)
        self.app.update_shown()

    async def _maps_auto_changed(self, e) -> None:
        self.engine.config.map_auto_order = bool(e.control.value)
        await self.app.set_map_files(self.engine.config.map_paths)
        self._list_maps()
        self.app.update_shown()

    async def _move_map(self, i: int, step: int) -> None:
        """The list's order is the drawing order when it is not automatic: the first map on top."""
        paths = self.engine.config.map_paths
        j = i + step
        if not (0 <= i < len(paths) and 0 <= j < len(paths)):
            return
        paths[i], paths[j] = paths[j], paths[i]
        await self.app.set_map_files(paths)
        self._list_maps()
        self.app.update_shown()

    def _dos_retro_changed(self, e) -> None:
        self.engine.config.map_dos_retro = bool(e.control.value)
        self.app.save_config_soon()
        self.app.base_maps_changed()
        self.app.update_shown()

    async def _remove_map(self, path: str) -> None:
        paths = [p for p in self.engine.config.map_paths if p != path]
        await self.app.set_map_files(paths)
        await asyncio.to_thread(tilemaps.remove_map, path, self.app.folder / "maps")
        self._list_maps()
        self.app.update_shown()

    def _own_paths(self) -> str:
        """The path typed here kept for the list next time (not one of the usual ones), at most five."""
        path = ",".join(p.strip() for p in (self.path.value or "").upper().split(",") if p.strip())
        own = [p for p in (self.engine.config.own_paths or "").split(";") if p]
        if path and path not in PATHS:
            own = [path] + [p for p in own if p != path]
        return ";".join(own[:5])

    def _pick_path(self, path: str) -> None:
        self.path.value = path
        self.path.update()

    def _pick_on_map(self, row: dict) -> None:
        """A profile's position picked on a map: its coordinates into its two fields (saved with the rest)."""
        from .. import pickmap  # noqa: PLC0415

        try:
            start = (float(row["lat"].value), float(row["lon"].value))
        except (TypeError, ValueError):
            start = None

        def picked(lat: float, lon: float) -> None:
            row["lat"].value, row["lon"].value = f"{lat:.5f}", f"{lon:.5f}"
            self.app.update_shown()

        pickmap.show(self.app, start, picked)

    def _device_chosen(self) -> None:
        """A serial port picked: an Icom's gets 38400 baud filled in, with a note that it is only a suggestion."""
        device = self.device.value or ""
        desc = next((o.text or "" for o in self.device.options if o.key == device), "")
        baud = suggested_baud(device, desc)
        if baud:
            self.baudrate.value = baud
        self.baud_note.visible = bool(baud)
        self.app.update_shown()

    def _gps_type_changed(self, update: bool = True) -> None:
        """My Location: the USB GPS's port, or gpsd's address, as the GPS chosen."""
        usb = self.gps_type.value != "gpsd" and not self.app.mobile
        self.gps_row.visible = self.gps_hint.visible = usb
        self.gpsd_row.visible = self.gpsd_hint.visible = not usb and not self.app.mobile
        if update:
            self.app.update_shown()

    def _gpsd_typed(self) -> None:
        """Host or port typed in: the line under the position says it takes a save to use them."""
        self._show_gps_now()
        self.app.update_shown()

    def _refresh_gps_ports(self) -> None:
        self.gps_device.options = self._port_options(self.gps_device.value)
        self.app.update_shown()

    def _is_filters(self) -> str:
        """The filters typed for each APRS-IS server, with the one in the form kept for the server in the form."""
        c = Config(aprsis_host=(self.is_host.value or "").strip(), aprsis_filters=self.engine.config.aprsis_filters,
                   aprsis_filter=" ".join((self.is_filter.value or "").split()))
        c.keep_is_filter()
        return c.aprsis_filters

    def _is_host_changed(self, _e=None) -> None:
        """Another APRS-IS server typed: its own filter (if one was typed for it before) comes into the field."""
        host = (self.is_host.value or "").strip()
        if host.lower() == (self.engine.config.aprsis_host or "").strip().lower():
            return
        self.is_filter.value = self.engine.config.is_filter_for(host)
        self.app.update_shown()

    def _open_bbs_settings(self) -> None:
        """BBS SERVER's own settings are on its screen (they live in the BBS folder, not in the app's config)."""
        if self.app.has_view("bbs"):
            self.app.select("bbs")
            self.app.view("bbs").open_tab("settings")

    def _form(self) -> tuple[str, dict]:
        """(the callsign typed, the settings as the form shows them)."""
        old = self.engine.config
        call = (self.call.value or "").strip().upper()
        items = [self._prof_item(row, call) for row in self.prof_rows]
        active = min(max(0, self.prof_active), len(items) - 1)
        item = items[active]
        # never had profiles and still just the one, named after the callsign: stays so (no profiles stored)
        one = (len(items) == 1 and not old.profiles
               and item["name"] == profiles.full_call(call, item["ssid"]))
        # the tracker starts or stops as the profile says when another one becomes active, or when the active
        # one's way of sending changed; otherwise it stays as the top bar's button left it
        saved = profiles.load(old)
        before = saved[old.profile]["send"] if 0 <= old.profile < len(saved) and "send" in saved[old.profile] \
            else "tracker" if old.tracker_on else "off"
        switched = self.prof_rows[active] is not self._prof_saved_row
        tracker_on = item["send"] == "tracker" if switched or item["send"] != before else old.tracker_on
        data = {
            **old.to_dict(),
            "tnc_enabled": bool(self.tnc_enabled.value),
            "connection": self.connection.value, "host": (self.host.value or "").strip(), "port": self.port.value,
            "device": (self.device.value or "").strip(), "baudrate": self.baudrate.value,
            "direwolf_adevice": (self.dw_card.value or "").strip(), "direwolf_ptt": self.dw_ptt.value or "",
            "txdelay_ms": self.txdelay.value, "kiss_persistence": self.persistence.value or 0,
            "kiss_slottime_ms": self.slottime.value or 0, "ax25_t2_ms": self.t2.value or 0, "tx_on_start": bool(self.tx_on_start.value),
            "tnc_init": (self.tnc_init.value or "").strip(), "tnc_exit_kiss": bool(self.tnc_exit_kiss.value),
            "tnc_usb_recover": bool(self.tnc_usb_recover.value),
            "kiss_server": self.kiss_server.value or "off", "kiss_server_port": self.kiss_port.value or 8001,
            "callsign": profiles.full_call(call, items[active]["ssid"]),
            "symbol": items[active]["symbol"], "profiles": "" if one else profiles.dump(items),
            "profile": 0 if one else active, "comment": item["comment"], "path": self.path.value, "own_paths": self._own_paths(),
            # the active profile's: where from and how its position goes out
            "latitude": item["latitude"], "longitude": item["longitude"], "gps_type": self.gps_type.value or "usb",
            "gps_source": self.gps_type.value or "usb" if item["gps_source"] == "gps" else "manual",
            "beacon_minutes": item["beacon_minutes"] if item["send"] == "beacon" else 0, "tracker_on": tracker_on,
            "mic_e": item["pos_format"] == "mic_e", "compressed": item["pos_format"] == "compressed",
            "mic_e_status": "emergency" if self.sos.value else item["mic_e_status"],
            "beacon_is": self.beacon_is.value,
            "tracked_callsigns": self.tracked.value, "accept_incoming": self.incoming.value,
            "watch_on_air": bool(self.watch_on_air.value), "watch_near_km": self.watch_near.value or "0",
            "watch_direct": bool(self.watch_direct.value), "watch_silent_min": self.watch_silent.value or "0",
            "sos_alerts": bool(self.sos_alerts.value), "answer_queries": bool(self.answer_queries.value),
            "bbs_ssid": self.bbs_ssid.value or "1",
            "gps_device": (self.gps_device.value or "").strip(),
            "gps_baudrate": self.gps_baud.value or "0",
            "gpsd_host": (self.gpsd_host.value or "").strip() or "localhost", "gpsd_port": self.gpsd_port.value or "2947",
            "vara_host": (self.vara_host.value or "").strip(), "vara_port": self.vara_port.value or "8300",
            "tak_callsign": (self.tak_callsign.value or "").strip().upper(), "tak_team": self.tak_team.value or "Cyan",
            "tak_role": self.tak_role.value or "Team Member", "tak_interval_min": self.tak_interval.value or "0",
            "tak_uvcore": bool(self.tak_uvcore.value),
            "tak_net_out": bool(self.tak_net_out.value), "tak_net_rf_only": bool(self.tak_net_rf_only.value),
            "tak_net_in": bool(self.tak_net_in.value), "tak_net_icons": bool(self.tak_net_icons.value), "tak_net_targets": (self.tak_net_targets.value or "").strip(),
            "aprsis_enabled": self.aprsis.value, "aprsis_host": self.is_host.value, "aprsis_port": self.is_port.value,
            "aprsis_passcode": self.passcode.value, "aprsis_radius_km": self._radius_km(),
            "aprsis_filter": self.is_filter.value or "", "aprsis_filters": self._is_filters(),
            "igate_rx": self.igate_rx.value, "igate_tx": self.igate_tx.value, "hide_unverified": bool(self.hide_unverified.value),
            "language": self.language.value or "",
            "units_distance": self.units_distance.value or "", "units_temperature": self.units_temperature.value or "",
            "units_pressure": self.units_pressure.value or "",
            "date_format": self.date_format.value or "", "clock_format": self.clock_format.value or "",
            "api_enabled": bool(self.api_on.value), "api_lan": bool(self.api_lan.value),
            "api_send": bool(self.api_send.value),
            "api_port": self.api_port.value or "8765", "api_key": self.api_key.value or "",
            "winlink_password": (self.wl_password.value or "").strip(),
            "qrz_key": self.qrz_key.value or "", "eqsl_user": self.eqsl_user.value or "",
            "eqsl_password": self.eqsl_password.value or "", "eqsl_nickname": self.eqsl_nickname.value or "",
            "aprsfi_key": (self.aprsfi_key.value or "").strip(), "aprsfi_calls": self.aprsfi_calls.value or "",
            "position_ambiguity": int(self.ambiguity.value or 0), "send_motion": bool(self.send_motion.value),
            "send_altitude": bool(self.send_altitude.value),
            "message_ids": bool(self.message_ids.value), "message_ascii": bool(self.message_ascii.value), "msg_retries": self.msg_retries.value or "", "message_groups": self.msg_groups.value or "",
            "check_updates": self.check_updates.value, "update_beta": bool(self.update_beta.value),
            **{key: box.value for key, box in self.sound_boxes.items()},
            "tracker_mode": item["tracker_mode"], "tracker_minutes": item["tracker_minutes"],
            "tracker_profile": item["tracker_profile"], "tracker_still_minutes": self.trk_still.value or "60",
            "tracker_accurate": bool(self.trk_accurate.value),
            "offer_tracker": bool(self.offer_tracker.value), "offer_tracker_off": bool(self.offer_tracker_off.value), "road_alerts": bool(self.road_alerts.value), "meet_alerts": bool(self.meet_alerts.value),
            "road_alert_km": self.road_km.value or "5",
            "digi_mode": self.digi_mode.value or "off", "digi_viscous": bool(self.digi_viscous.value), "digi_max_hops": self.digi_hops.value or "2",
            "digi_aliases": (self.digi_aliases.value or "").strip().upper(),
            "telemetry_via": "" if (self.tel_via.value or "off") == "off" else self.tel_via.value,
            "telemetry_minutes": self.tel_minutes.value or "20",
            **self.backup.values(),
            "run_background": bool(self.run_bg.value), "keep_screen_on": self.keep_screen.value or "never",
            "start_mode": self.start_mode.value or "last",
            "theme": self.theme.value or "auto", "color_scheme": theme.scheme_name(self.scheme.value), "menu_hidden": bool(self.menu_hidden.value),
            "last_heard_box": self.last_heard_box.value or "off",
            "map_tag_colors": bool(self.map_tag_colors.value), "map_aprs_symbols": bool(self.map_aprs_symbols.value),
            "map_spread": bool(self.map_spread.value), "map_course_arrow": bool(self.map_course_arrow.value),
            "map_tag_fields": self._tag_fields(old.map_tag_fields),
        }
        return call, data

    def _tag_fields(self, saved: str) -> str:
        """What the map's tags say, as ticked; the saved text kept as it is when the same fields are ticked."""
        on = {key for key, box in self.tag_fields.items() if box.value}
        return saved if on == maptags.chosen(saved) else maptags.joined(on)

    def _sos_changed(self, _e=None) -> None:
        """EMERGENCY only after a clear yes: everybody sees it, digipeaters spread it (ending it: no question)."""
        if not self.sos.value:
            return
        if is_placeholder_call(self.call.value or ""):  # nobody could tell who needs help
            self.sos.value = False
            self.app.toast(self.t("mice_sos_no_call"), error=True)
            self.app.update_shown()
            return

        def answer(yes: bool) -> None:
            self.app.pop_dialog()
            self.sos.value = yes
            self.app.update_shown()

        self.app.show_dialog(ft.AlertDialog(
            icon=ft.Icon(ft.Icons.EMERGENCY, color=ft.Colors.ERROR),
            title=ft.Text(self.t("mice_sos_title")), content=ft.Text(self.t("mice_sos_text")),
            actions=[ft.TextButton(self.t("cancel"), on_click=lambda _e: answer(False)),
                     ft.FilledButton(self.t("mice_sos_yes"), on_click=lambda _e: answer(True),
                                     style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR))]))

    def _pi_reboot_ask(self, _e=None) -> None:
        """Restart the Raspberry Pi now (from anywhere, over the web): asked first."""
        async def yes(_e) -> None:
            self.app.pop_dialog()
            ok, err = await pirecover.reboot()
            self.app.toast(self.t("pi_rebooting") if ok else self.t("pi_reboot_failed", err=err or "sudo"),
                           error=not ok, seconds=10)

        self.app.show_dialog(ft.AlertDialog(
            icon=ft.Icon(ft.Icons.RESTART_ALT),
            title=ft.Text(self.t("pi_reboot")), content=ft.Text(self.t("pi_reboot_text")),
            actions=[ft.TextButton(self.t("cancel"), on_click=lambda _e: self.app.pop_dialog()),
                     ft.FilledButton(self.t("pi_reboot_yes"), on_click=yes)]))

    def _radius_km(self) -> str:
        """The APRS-IS radius typed in km or miles, as whole km (as it is saved). Left as it was shown: the
        saved number itself (20 km shows as 12 mi, and 12 mi would come back as 19 km)."""
        saved = self.engine.config.aprsis_radius_km
        if (self.radius.value or "").strip() == f"{units.current.from_km(saved):.0f}":
            return str(saved)
        try:
            return str(round(units.current.to_km(float(self.radius.value or 0))))
        except ValueError:
            return self.radius.value or "0"

    def discard(self) -> None:
        """Forget what was typed: the form is built again from the saved settings next time (and the look
        tried in it goes back to the saved one)."""
        self._control = None
        self.app.restore_look()

    def _preview_look(self, _e=None) -> None:
        self.app.preview_look(self.theme.value or "auto", self.scheme.value or theme.DEFAULT_SCHEME)

    def dirty(self) -> bool:
        """Something changed in the form and not saved yet."""
        if not self.built:
            return False
        self._sync_wl_password()
        _call, data = self._form()
        try:
            # both normalised: settings saved by an older version (profiles without their own comment)
            # are not a change
            saved = Config.from_dict(self.engine.config.to_dict()).validate().to_dict()
            typed = Config.from_dict(data).validate().to_dict()
            saved.pop("own_paths", None)  # remembered paths are not a change of their own (an older custom path)
            typed.pop("own_paths", None)
            return typed != saved
        except (ValueError, TypeError):
            return True  # something typed that cannot even be read: certainly a change

    async def _save(self, _e) -> bool:
        """Check and apply the form; True when it was saved."""
        self._sync_wl_password()
        old = self.engine.config
        call, data = self._form()
        items = [self._prof_item(row, call) for row in self.prof_rows]
        try:
            for item in items:  # each profile's typed-in position: numbers (or nothing)
                for key in ("latitude", "longitude"):
                    if isinstance(item[key], str):
                        raise ValueError(f"{item['name'] or call} – {self.t(key)}")
            if data["aprsis_enabled"] and not old.licence_confirmed:
                # Switching APRS-IS on needs the licence statement typed out.
                statements = [texts["licence_text"] for texts in TEXTS.values() if "licence_text" in texts]
                if not licence_confirmed(self.licence.value, statements):
                    raise ValueError(self.t("licence_required"))
                data["licence_confirmed"] = True
            conf = Config.from_dict(data).validate()
        except ValueError as err:
            self.error.value = f"{self.t('invalid')}: {err}"
            self.app.update_shown()
            return False
        self.error.value = ""
        if not call:  # the one thing that is needed
            self.error.value = self.t("call_required")
            await self.require_call()
            return False
        # a profile uses the GPS, and that is a USB one (My Location): its port is needed
        usb = data["gps_type"] == "usb" and any(item["gps_source"] == "gps" for item in items)
        if usb and not data["gps_device"]:
            self.error.value = f"{self.t('invalid')}: {self.t('gps_device')}"
            self.app.update_shown()
            return False
        if (usb and data["connection"] == "serial"
                and data["gps_device"] == data["device"]):
            self.error.value = f"{self.t('invalid')}: {self.t('gps_same_port')}"
            self.app.update_shown()
            return False
        await self.app.apply_config(conf)
        self._prof_saved(conf)
        self.app.restore_look()  # the appearance and colours tried in the form are now the saved ones
        self._wl_password_synced = conf.winlink_password
        self.msg_groups.value = conf.message_groups  # as kept: capitals, each once, bulletins and junk left out
        self._mark_call()
        self._aprsis_changed()  # the licence sentence, once typed, goes away
        self._api_changed(update=False)  # running now (or why not)
        self._show_float_save()  # saved: the floating Save goes
        await asyncio.sleep(0)
        return True
