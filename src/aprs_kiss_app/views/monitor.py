"""The frame monitor: every frame received and sent, TNC style."""

from __future__ import annotations

import asyncio
import datetime as dt
from pathlib import Path

import flet as ft

from aprs_kiss_core import packetlog
from aprs_kiss_core import monitorsearch
from aprs_kiss_core.monitorfilter import MonitorFilter

from .base import MONO, View, capped_append, clock, toggle

LIMIT = 500
PACKET_ROWS = 300


def is_internet(line: str) -> bool:
    """Engine monitor lines look like 'HH:MM:SS << [IS] ...' for APRS-IS traffic."""
    return line[12:17] == "[IS] "


class MonitorView(View):
    key = "monitor"
    icon = ft.Icons.LIST_ALT_OUTLINED
    selected_icon = ft.Icons.LIST_ALT

    def build(self) -> ft.Control:
        self.paused = False
        self.search = monitorsearch.parse("")  # what is searched for: free text and fields (source: …, type: …)
        self.only_hits = True  # True: only the matching lines; False: all lines, the matches highlighted
        self.current: ft.Text | None = None  # the hit the arrows went to
        self._typing = 0
        self.saved: tuple[str, str, float, bool] | None = None  # (the search, TNC2, when, APRS-IS): Show packets
        conf = self.engine.config
        self.filter = MonitorFilter(conf.monitor_dedupe, conf.monitor_quiet, conf.monitor_hide_s)
        self.lines = ft.ListView(expand=True, spacing=0, auto_scroll=True, auto_scroll_animation=0, padding=ft.Padding.all(8))
        self.lines.controls = self._all_lines()
        # The same lit / crossed-out icons as on the map: little room taken, the state seen at a glance.
        self.internet = toggle(ft.Icons.PUBLIC_OFF, ft.Icons.PUBLIC, self.engine.config.monitor_internet,
                               self.t("show_internet"), self._internet_changed)
        self.dedupe = toggle(ft.Icons.LAYERS, ft.Icons.LAYERS_CLEAR, conf.monitor_dedupe, self.t("monitor_dedupe"),
                             self._dedupe_changed)
        self.quiet = toggle(ft.Icons.FILTER_LIST, ft.Icons.FILTER_LIST_OFF, conf.monitor_quiet, self.t("monitor_quiet"),
                            self._quiet_changed)
        self.hide_s = toggle(ft.Icons.DONE_ALL, ft.Icons.REMOVE_DONE, conf.monitor_hide_s, self.t("monitor_hide_s"),
                             self._hide_s_changed)
        self.pause_btn = toggle(ft.Icons.PAUSE, ft.Icons.PLAY_ARROW, False, self.t("pause"), self._toggle)
        clear = ft.IconButton(ft.Icons.DELETE_SWEEP_OUTLINED, tooltip=self.t("clear"), on_click=self._clear)
        # searching: the magnifier opens a field; only the matching lines shown, or (the funnel off) all of
        # them with the matches highlighted, the arrows going from one to the next
        self.search_btn = toggle(ft.Icons.SEARCH, ft.Icons.SEARCH, False, self.t("mon_search"), self._search_open)
        self.search_field = ft.TextField(hint_text=self.t("mon_search_hint"), prefix_icon=ft.Icons.SEARCH, dense=True,
                                         expand=True, autofocus=True, on_change=self._search_changed,
                                         on_submit=self._submit)
        self.only_btn = toggle(ft.Icons.FILTER_ALT_OFF_OUTLINED, ft.Icons.FILTER_ALT, True,
                               self.t("mon_search_only"), self._only_changed)
        self.hits_text = ft.Text(color=ft.Colors.ON_SURFACE_VARIANT, size=13)
        self.prev_btn = ft.IconButton(ft.Icons.KEYBOARD_ARROW_UP, tooltip=self.t("mon_search_prev"),
                                      on_click=lambda _e: self._step(-1))
        self.next_btn = ft.IconButton(ft.Icons.KEYBOARD_ARROW_DOWN, tooltip=self.t("mon_search_next"),
                                      on_click=lambda _e: self._step(1))
        self.search_row = ft.Row([self.search_field, ft.Container(self.hits_text, padding=ft.Padding.only(left=10, right=4)), self.prev_btn, self.next_btn, self.only_btn,
                                  ft.IconButton(ft.Icons.CLOSE, tooltip=self.t("close"), on_click=self._search_close)],
                                 spacing=0, visible=False, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        # on a phone the six buttons fill the row: the hint gives way to them
        hint = ft.Text(self.t("monitor_hint"), color=ft.Colors.ON_SURFACE_VARIANT, expand=True,
                       visible=not self.app.compact)
        # a station's last packet as the map keeps it, when the lines no longer have it (older than the last
        # 500, or from before the app started): shown above them with a note
        self.saved_note = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.saved_line = ft.Text(font_family=MONO, size=12, selectable=True)
        self.saved_box = ft.Container(ft.Column([self.saved_note, self.saved_line], spacing=2, tight=True),
                                      padding=ft.Padding.symmetric(vertical=6, horizontal=8), border_radius=8,
                                      bgcolor=ft.Colors.SECONDARY_CONTAINER, visible=False)
        self.lines_box = ft.Column([
            ft.Row([hint, self.search_btn, self.internet, self.dedupe, self.quiet, self.hide_s, self.pause_btn, clear],
                   spacing=0, alignment=ft.MainAxisAlignment.END),
            self.search_row,
            self.saved_box,
            ft.Container(ft.SelectionArea(self.lines), expand=True, border_radius=8,
                         bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST),
        ], expand=True)
        # the raw frames: field by field and in hex, saved as a capture for Wireshark, a capture opened again
        self.capture: list[packetlog.Entry] | None = None  # a capture file being looked through (None: live)
        self.packets = ft.ListView(expand=True, spacing=0, auto_scroll=True, auto_scroll_animation=0,
                                   padding=ft.Padding.all(6))
        self.capture_note = ft.Text(size=12, color=ft.Colors.PRIMARY, expand=True)
        if self.app.compact:  # a phone: icons only, the note on its own line (else it is squeezed to a letter a line)
            self.live_btn = ft.IconButton(ft.Icons.SENSORS, tooltip=self.t("pk_live"), on_click=self._live,
                                          visible=False)
            buttons = [self.live_btn,
                       ft.IconButton(ft.Icons.SAVE_ALT, tooltip=self.t("pk_export"), on_click=self._export),
                       ft.IconButton(ft.Icons.FOLDER_OPEN, tooltip=self.t("pk_open"), on_click=self._open)]
            head = [ft.Row(buttons, spacing=0, alignment=ft.MainAxisAlignment.END), ft.Row([self.capture_note])]
        else:
            self.live_btn = ft.TextButton(self.t("pk_live"), icon=ft.Icons.SENSORS, on_click=self._live,
                                          visible=False)
            head = [ft.Row([self.capture_note, self.live_btn,
                            ft.TextButton(self.t("pk_export"), icon=ft.Icons.SAVE_ALT, on_click=self._export),
                            ft.TextButton(self.t("pk_open"), icon=ft.Icons.FOLDER_OPEN, on_click=self._open)],
                           alignment=ft.MainAxisAlignment.END)]
        self.packets_box = ft.Column([
            *head,
            ft.Container(self.packets, expand=True, border_radius=8, bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST),
        ], expand=True, visible=False)
        self.tab = ft.SegmentedButton(
            selected=["lines"], show_selected_icon=False, on_change=self._tab_changed,
            segments=[ft.Segment(value="lines", label=ft.Text(self.t("pk_tab_lines")), icon=ft.Icon(ft.Icons.SUBJECT)),
                      ft.Segment(value="packets", label=ft.Text(self.t("pk_tab_packets")),
                                 icon=ft.Icon(ft.Icons.DATA_OBJECT))])
        return ft.Column([ft.Row([self.tab]), self.lines_box, self.packets_box], expand=True)

    # ─── the packet log (raw frames) ──────────────────────────────────────

    def _tab_changed(self, e) -> None:
        packets = "packets" in e.control.selected
        self.lines_box.visible, self.packets_box.visible = not packets, packets
        if packets:
            self._fill_packets()
        self.app.update_shown()

    def _packet_row(self, entry: packetlog.Entry) -> ft.Control:
        when = dt.datetime.fromtimestamp(entry.time).strftime("%H:%M:%S") if self.capture is None else \
            dt.datetime.fromtimestamp(entry.time).strftime("%Y-%m-%d %H:%M:%S")
        return ft.Container(
            ft.Text(f"{when} {'>>' if entry.out else '<<'} {packetlog.summary(entry.raw)}", font_family=MONO, size=12,
                    color=ft.Colors.ORANGE if entry.out else None, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            padding=ft.Padding.symmetric(vertical=2, horizontal=4), border_radius=4, ink=True,
            on_click=lambda _e, en=entry: self._packet_detail(en))

    def _fill_packets(self) -> None:
        source = self.capture if self.capture is not None else list(self.engine.packet_log.entries)
        self.packets.controls = [self._packet_row(e) for e in source[-PACKET_ROWS:]]
        self.live_btn.visible = self.capture is not None
        self.capture_note.value = (self.t("pk_capture", n=len(self.capture)) if self.capture is not None
                                   else self.t("pk_hint"))

    def _packet_detail(self, entry: packetlog.Entry) -> None:
        rows = [ft.Row([ft.Text(k, width=90, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(v, font_family=MONO, size=12, selectable=True, expand=True)])
                for k, v in packetlog.fields(entry.raw)]
        self.app.show_dialog(ft.AlertDialog(
            title=ft.Text(f"{clock(entry.time)} {self.t('pk_sent') if entry.out else self.t('pk_heard')}"),
            content=ft.Column([*rows, ft.Divider(),
                               ft.Text(packetlog.hexdump(entry.raw), font_family=MONO, size=11, selectable=True)],
                              tight=True, scroll=ft.ScrollMode.AUTO, width=640),
            actions=[ft.TextButton(self.t("close"), on_click=lambda _e: self.app.pop_dialog())],
        ))

    async def _export(self, _e) -> None:
        entries = self.capture if self.capture is not None else list(self.engine.packet_log.entries)
        if not entries:
            self.app.toast(self.t("pk_empty"))
            return
        data = packetlog.to_pcap(entries)
        name = f"aprs-kiss-{dt.datetime.now():%Y-%m-%d-%H%M}.pcap"
        try:
            path = await ft.FilePicker().save_file(dialog_title=self.t("pk_export"), file_name=name,
                                                   allowed_extensions=["pcap"],
                                                   **({"src_bytes": data} if self.app.mobile else {}))
            if path and not self.app.mobile:
                await asyncio.to_thread(Path(path).write_bytes, data)
        except Exception as err:  # noqa: BLE001
            self.app.toast(str(err), error=True)
            return
        if path or self.app.mobile:
            self.app.toast(self.t("pk_saved", n=len(entries)))

    async def _open(self, _e) -> None:
        try:
            files = await ft.FilePicker().pick_files(
                dialog_title=self.t("pk_open"), allowed_extensions=["pcap", "cap"],
                with_data=bool(self.app.mobile or getattr(self.app.page, "web", False)))
            if not files:
                return
            raw = getattr(files[0], "bytes", None)
            if raw is not None:
                data = bytes(raw)
            elif files[0].path:
                data = await asyncio.to_thread(Path(files[0].path).read_bytes)
            else:
                return
            self.capture = packetlog.from_pcap(data)
        except (ValueError, OSError) as err:
            self.app.toast(str(err), error=True)
            return
        except Exception as err:  # noqa: BLE001
            self.app.toast(str(err), error=True)
            return
        self._fill_packets()
        self.app.update_shown()

    def _live(self, _e) -> None:
        self.capture = None
        self._fill_packets()
        self.app.update_shown()

    def _line(self, line: str) -> ft.Text:
        outgoing = " >> " in line[:12]
        internet = is_internet(line)
        color = ft.Colors.ORANGE if outgoing else (ft.Colors.BLUE_GREY if internet else None)
        text = ft.Text(line, font_family=MONO, size=12, color=color, no_wrap=False, data=line)
        if self.search and self.search.matches(line):
            self._seq = getattr(self, "_seq", 0) + 1
            text.key = ft.ScrollKey(f"hit{self._seq}")  # the arrows scroll to it
            self._paint(text, False)
        return text

    def _paint(self, text: ft.Text, current: bool) -> None:
        """The texts looked for marked in the line: yellow, the one the arrows went to orange. A search by
        fields alone (type: weather) has nothing to mark in the text: the whole line is."""
        line, low = text.data, text.data.lower()
        mark = ft.TextStyle(bgcolor=ft.Colors.ORANGE_300 if current else ft.Colors.YELLOW_300, color=ft.Colors.BLACK)
        lit = [False] * len(line)
        for q in self.search.marks():
            at = 0
            while (i := low.find(q, at)) >= 0:
                lit[i:i + len(q)] = [True] * len(q)
                at = i + len(q)
        if not any(lit):
            lit = [True] * len(line)
        spans, at = [], 0
        while at < len(line):
            end = at
            while end < len(line) and lit[end] == lit[at]:
                end += 1
            spans.append(ft.TextSpan(line[at:end], style=mark if lit[at] else None))
            at = end
        text.value, text.spans = None, spans

    # ─── searching ────────────────────────────────────────────────────────

    def _hits(self) -> list[ft.Text]:
        return [c for c in self.lines.controls if c.key is not None]

    def _at(self, hits: list[ft.Text]) -> int:
        """Where the current hit is among the hits, -1 when gone (controls equal by value: by identity)."""
        return next((i for i, c in enumerate(hits) if c is self.current), -1)

    def _search_open(self, _e=None) -> None:
        if self.search_row.visible:
            self._search_close()
            return
        self.search_row.visible = True
        self.search_btn.selected = True
        self._search_ui()
        self.app.update_shown()
        self.app.page.run_task(self.search_field.focus)

    def _search_close(self, _e=None) -> None:
        self.search_row.visible = False
        self.search_btn.selected = False
        self.search_field.value = ""
        self.search_field.error = None
        self.search = monitorsearch.parse("")
        self._research()

    def can_back(self) -> bool:
        return self.search_row.visible

    def go_back(self) -> None:
        self._search_close()

    def _search_changed(self, e) -> None:
        """Searched again a moment after the last key: 500 lines are not rebuilt for every letter."""
        self._typing += 1
        mine = self._typing

        async def later() -> None:
            await asyncio.sleep(0.3)
            if mine == self._typing:
                self._set_search(e.control.value or "")
                self._research()

        self.app.page.run_task(later)

    def _set_search(self, text: str) -> None:
        """What was typed read into terms; a value not understood (type: banana) said under the field."""
        self.search = monitorsearch.parse(text.strip())
        self.search_field.error = (self.t("mon_search_bad", what=", ".join(self.search.errors))
                                   if self.search.errors else None)

    def show_search(self, text: str, saved: tuple[str, float, bool] | None = None) -> None:
        """Opened with this search already typed (a station's Show packets): only its lines, live. `saved`:
        its last packet as the map keeps it (TNC2, when, over APRS-IS), shown above when the lines lack it."""
        self.saved = (text.strip(), *saved) if saved else None
        self.search_row.visible = True
        self.search_btn.selected = True
        self.search_field.value = text
        self.only_hits = self.only_btn.selected = True
        if self.paused:
            self._toggle(None)
        self._set_search(text)
        self._research()

    def _only_changed(self, _e) -> None:
        self.only_hits = not self.only_hits
        self.only_btn.selected = self.only_hits
        self._research()

    def _research(self) -> None:
        self.current = None
        if not self.paused:
            self.lines.controls = self._all_lines()
        else:  # paused: the lines on the screen stay, only marked again
            for c in self.lines.controls:
                c.key, c.spans, c.value = None, None, c.data
                if self.search and self.search.matches(c.data):
                    self._seq = getattr(self, "_seq", 0) + 1
                    c.key = ft.ScrollKey(f"hit{self._seq}")
                    self._paint(c, False)
            if self.only_hits and self.search:
                self.lines.controls = self._hits()
        self._search_ui()
        self.app.update_shown()

    def _saved_ui(self) -> None:
        """The station's kept last packet, while its search is on and the lines shown do not have it."""
        show = False
        if self.saved and self.search and self.search.text == self.saved[0]:
            _text, raw, when, internet = self.saved
            show = not monitorsearch.holds((c.data for c in self.lines.controls), raw)
            if show:
                self.saved_note.value = self.t("mon_saved_note", when=clock(when))
                self.saved_line.value = f"{'[IS] ' if internet else ''}{raw}"
        self.saved_box.visible = show

    def _search_ui(self) -> None:
        """The count of hits, the arrows only when highlighting; the list stays where the arrows went."""
        self._saved_ui()
        found = self._hits() if self.search else []
        hits = len(found)
        browsing = bool(self.search) and not self.only_hits
        at = self._at(found)
        if at < 0:  # none yet, or dropped off the top of the list
            self.current = None
        self.hits_text.value = ((f"{at + 1}/{hits}" if self.current is not None
                                 else self.t("mon_search_found", n=hits)) if self.search else "")
        self.prev_btn.visible = self.next_btn.visible = browsing
        self.prev_btn.disabled = self.next_btn.disabled = not hits
        self.lines.auto_scroll = not (browsing and self.current is not None)

    def _submit(self, _e) -> None:
        """Enter goes to the next hit; the field keeps the keyboard for the next Enter."""
        self._step(1)
        self.app.page.run_task(self.search_field.focus)

    def _step(self, by: int) -> None:
        hits = self._hits()
        if not hits or not self.search or self.only_hits:
            return
        if (at := self._at(hits)) >= 0:
            self._paint(self.current, False)
            at = (at + by) % len(hits)
        else:  # the first arrow: up from the newest (the bottom) or down from the oldest
            at = len(hits) - 1 if by < 0 else 0
        target = self.current = hits[at]
        self._paint(target, True)
        self._search_ui()
        self.app.update_shown()

        async def scroll() -> None:
            try:
                await self.lines.scroll_to(scroll_key=target.key.value, duration=250)
            except Exception:  # noqa: BLE001 - gone from the list meanwhile
                pass

        self.app.page.run_task(scroll)

    def on_event(self, kind, data) -> None:
        if kind == "monitor" and not self.paused and self._wanted(data["line"]):
            line = data["line"]
            hit = bool(self.search) and self.search.matches(line)
            if hit or not (self.search and self.only_hits):
                capped_append(self.lines, self._line(line), LIMIT)
                if hit and self.search_row.visible:
                    self._search_ui()
        if (kind == "monitor" and self.built and self.packets_box.visible and self.capture is None
                and not self.paused and self.engine.packet_log.entries and not data["line"][12:17] == "[IS] "):
            capped_append(self.packets, self._packet_row(self.engine.packet_log.entries[-1]), PACKET_ROWS)

    def _toggle(self, _e) -> None:
        self.paused = not self.paused
        self.pause_btn.selected = self.paused  # lit while paused; a tap goes on
        self.pause_btn.tooltip = self.t("resume") if self.paused else self.t("pause")
        if not self.paused:
            self.lines.controls = self._all_lines()
            if self.packets_box.visible and self.capture is None:
                self._fill_packets()
        self.app.update_shown()

    def _wanted(self, line: str) -> bool:
        return (self.engine.config.monitor_internet or not is_internet(line)) and self.filter.wanted(line)

    def _all_lines(self) -> list[ft.Control]:
        source = self.engine.monitor if self.engine.config.monitor_internet else self.engine.monitor_rf
        self.filter.reset()
        lines = [line for line in source if self.filter.wanted(line)]
        if self.search and self.only_hits:
            lines = [line for line in lines if self.search.matches(line)]
        return [self._line(line) for line in lines[-LIMIT:]]

    def _internet_changed(self, e) -> None:
        """Saved like the map's choice; the lines already received are filtered again at once."""
        self.engine.config.monitor_internet = not self.engine.config.monitor_internet
        self.internet.selected = self.engine.config.monitor_internet
        self.app.save_config_soon()
        if not self.paused:
            self.lines.controls = self._all_lines()
        self._saved_ui()
        self.app.update_shown()

    def _dedupe_changed(self, _e) -> None:
        """Copies of a frame heard again (from more digipeaters) left out, or shown."""
        conf = self.engine.config
        conf.monitor_dedupe = self.filter.dedupe = not conf.monitor_dedupe
        self.dedupe.selected = conf.monitor_dedupe
        self._refilter()

    def _quiet_changed(self, _e) -> None:
        """The nodes' NODES, BEACON and ID broadcasts left out, or shown."""
        conf = self.engine.config
        conf.monitor_quiet = self.filter.quiet = not conf.monitor_quiet
        self.quiet.selected = conf.monitor_quiet
        self._refilter()

    def _hide_s_changed(self, _e) -> None:
        """A connected link's acknowledgements (RR, RNR, REJ) left out, or shown."""
        conf = self.engine.config
        conf.monitor_hide_s = self.filter.hide_s = not conf.monitor_hide_s
        self.hide_s.selected = conf.monitor_hide_s
        self._refilter()

    def _refilter(self) -> None:
        self.app.save_config_soon()
        if not self.paused:
            self.lines.controls = self._all_lines()
        self._saved_ui()
        self.app.update_shown()

    def _clear(self, _e) -> None:
        self.engine.monitor.clear()
        self.engine.monitor_rf.clear()
        self.engine.packet_log.clear()
        self.lines.controls.clear()
        self.packets.controls.clear()
        self.app.update_shown()
