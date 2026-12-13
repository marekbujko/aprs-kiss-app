"""Settings › Backup: everything the app keeps in one zip, saved by hand or once a day (computers), and restored.

A computer saves the backup into a folder it picks (and, when asked, by itself once a day into the backup folder,
keeping the newest ones). A phone has no daily backups: it offers the zip to save (Downloads, a cloud drive…).
Restoring checks the zip, asks, puts it aside and starts the app's screens again: the data is replaced before
anything reads it (see aprs_kiss_core.backup).
"""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import time
import unicodedata
from pathlib import Path
from typing import TYPE_CHECKING

import flet as ft

from aprs_kiss_core import backup, diskguard
from aprs_kiss_core.config import VERSION

if TYPE_CHECKING:
    from .app import App

_LOGGER = logging.getLogger(__name__)
CHECK_EVERY = 1800  # seconds between looks whether the daily backup is due
DAILY_HOURS = 24


def default_folder() -> Path:
    return Path.home() / "aprs-kiss-backups"


def folder_of(conf) -> Path:
    return Path(conf.backup_folder).expanduser() if conf.backup_folder else default_folder()


def _when(ts: float | None, t) -> str:
    if not ts:
        return t("backup_never")
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


async def daily(app: App) -> None:
    """A computer: the daily backup, while the app runs (checked every half an hour)."""
    await asyncio.sleep(120)  # not in the start's way
    while not app._closing:
        conf = app.engine.config
        if conf.backup_auto and not app.mobile:
            dest = folder_of(conf)
            try:
                if diskguard.low(dest):
                    pass  # the disk is nearly full: no new backup today (the old ones stay)
                elif await asyncio.to_thread(backup.due, dest, time.time(), DAILY_HOURS):
                    path = await asyncio.to_thread(backup.write, app.folder, dest, VERSION)
                    gone = await asyncio.to_thread(backup.prune, dest, conf.backup_keep or 365)  # never without end
                    _LOGGER.info("Daily backup %s (%d old ones removed)", path, len(gone))
            except OSError as err:
                _LOGGER.warning("Daily backup into %s failed: %s", dest, err)
        await asyncio.sleep(CHECK_EVERY)


class BackupSection:
    """The controls of Settings › Backup; the daily backup's three values are part of the settings form."""

    def __init__(self, app: App, conf) -> None:
        self.app, self.t = app, app.t
        t = self.t
        self.auto = ft.Checkbox(label=t("backup_auto"), value=conf.backup_auto)
        self.folder = ft.TextField(label=t("backup_folder"), value=conf.backup_folder, hint_text=str(default_folder()),
                                   expand=True)
        self.keep = ft.TextField(label=t("backup_keep"), value=str(conf.backup_keep), width=260,
                                 keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter())
        self.last = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.status = ft.Text(size=12)

    def values(self) -> dict:
        try:
            keep = int(self.keep.value or 0)
        except ValueError:
            keep = 14
        return {"backup_auto": bool(self.auto.value), "backup_folder": (self.folder.value or "").strip(),
                "backup_keep": keep}

    def controls(self) -> list[ft.Control]:
        t = self.t
        hint = ft.Text(t("backup_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        restore = ft.OutlinedButton(t("backup_restore"), icon=ft.Icons.SETTINGS_BACKUP_RESTORE, on_click=self._restore)
        if self.app.mobile:
            return [hint, ft.Row([ft.FilledButton(t("backup_download"), icon=ft.Icons.DOWNLOAD, on_click=self._download),
                                  restore], wrap=True), self.status, *self._erase_controls()]
        self._show_last()
        return [
            hint,
            ft.Row([ft.FilledButton(t("backup_save"), icon=ft.Icons.SAVE_ALT, on_click=self._save_as), restore],
                   wrap=True),
            self.status,
            ft.Divider(height=8),
            self.auto,
            ft.Row([self.folder, ft.IconButton(ft.Icons.FOLDER_OPEN, tooltip=t("backup_pick"), on_click=self._pick)]),
            ft.Row([self.keep, ft.TextButton(t("backup_now"), icon=ft.Icons.BACKUP, on_click=self._now),
                    ft.TextButton(t("backup_open"), icon=ft.Icons.FOLDER, on_click=self._open)], wrap=True),
            self.last,
            ft.Text(t("backup_auto_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            *self._erase_controls(),
        ]

    def _erase_controls(self) -> list[ft.Control]:
        """At the very bottom: erase everything and start as if new (not on the station server: others use it)."""
        if self.app.shared_station():
            return []
        t = self.t
        return [ft.Divider(height=16),
                ft.Text(t("reset_hint"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.OutlinedButton(t("reset_title"), icon=ft.Icons.DELETE_FOREVER, style=ft.ButtonStyle(
                    color=ft.Colors.ERROR, side=ft.BorderSide(1, ft.Colors.ERROR)),
                    on_click=lambda _e: erase(self.app))]

    # ─── helpers ──────────────────────────────────────────────────────────

    def _dest(self) -> Path:
        text = (self.folder.value or "").strip()
        return Path(text).expanduser() if text else default_folder()

    def _show_last(self) -> None:
        dest = self._dest()
        self.last.value = self.t("backup_last", when=_when(backup.last_time(dest), self.t), n=len(backup.backups(dest)))

    def _say(self, text: str, error: bool = False) -> None:
        self.status.value, self.status.color = text, ft.Colors.ERROR if error else ft.Colors.GREEN
        self.app.page.update()

    # ─── actions ──────────────────────────────────────────────────────────

    async def _save_as(self, _e) -> None:
        """A computer: one backup where the user says."""
        try:
            path = await ft.FilePicker().save_file(dialog_title=self.t("backup_save"), file_name=backup.file_name(),
                                                   allowed_extensions=["zip"])
        except Exception as err:  # noqa: BLE001 - no dialog in this setup
            self._say(str(err), error=True)
            return
        if not path:
            return
        target = Path(path if path.lower().endswith(".zip") else path + ".zip")
        self._say(self.t("backup_working"))
        try:
            tmp = target.with_suffix(".part")
            manifest = await asyncio.to_thread(backup.make, self.app.folder, tmp, VERSION)
            tmp.replace(target)
        except OSError as err:
            self._say(str(err), error=True)
            return
        self._say(self.t("backup_done", path=str(target), n=manifest["files"]))

    async def _download(self, _e) -> None:
        """A phone: the zip offered to save (Downloads, a cloud drive…)."""
        self._say(self.t("backup_working"))
        try:
            data, manifest = await asyncio.to_thread(backup.make_bytes, self.app.folder, VERSION)
            path = await ft.FilePicker().save_file(dialog_title=self.t("backup_download"),
                                                   file_name=backup.file_name(), src_bytes=data)
        except Exception as err:  # noqa: BLE001
            self._say(str(err), error=True)
            return
        if path is None and not self.app.mobile:
            return
        self._say(self.t("backup_saved", n=manifest["files"]))

    async def _now(self, _e) -> None:
        dest = self._dest()
        self._say(self.t("backup_working"))
        try:
            path = await asyncio.to_thread(backup.write, self.app.folder, dest, VERSION)
            keep = self.values()["backup_keep"]
            await asyncio.to_thread(backup.prune, dest, keep)
        except OSError as err:
            self._say(str(err), error=True)
            return
        self._show_last()
        self._say(self.t("backup_done", path=str(path), n=len(backup.files(self.app.folder))))

    async def _pick(self, _e) -> None:
        try:
            path = await ft.FilePicker().get_directory_path(dialog_title=self.t("backup_folder"),
                                                            initial_directory=str(self._dest().parent))
        except Exception as err:  # noqa: BLE001
            self._say(str(err), error=True)
            return
        if path:
            self.folder.value = path
            self._show_last()
            self.app.page.update()

    async def _open(self, _e) -> None:
        dest = self._dest()
        try:
            dest.mkdir(parents=True, exist_ok=True)
            await ft.UrlLauncher().launch_url(dest.as_uri())
        except Exception:  # noqa: BLE001
            await ft.Clipboard().set(str(dest))
            self.app.toast(f"{self.t('copied')}: {dest}")

    async def _restore(self, _e) -> None:
        await restore(self.app, lambda text, error=False: self._say(text, error))


async def restore(app: App, say=None) -> None:
    """Pick a backup, check it, ask, put it aside and start the app again with it (Settings, the first-start
    assistant). `say(text, error)` shows a problem where the user looks; else a message bar."""
    t = app.t
    if say is None:
        def say(text: str, error: bool = False) -> None:
            app.toast(text, error=error)
    if app.shared_station():
        say(t("backup_restore_station"), error=True)
        return
    try:
        files = await ft.FilePicker().pick_files(dialog_title=t("backup_restore"), allowed_extensions=["zip"])
    except Exception as err:  # noqa: BLE001
        say(str(err), error=True)
        return
    if not files or not files[0].path:
        return
    source = Path(files[0].path)
    try:
        manifest = await asyncio.to_thread(backup.inspect, source)
    except backup.BackupError as err:
        say(f"{t('backup_bad')}: {err}", error=True)
        return

    async def go(_e) -> None:
        app.pop_dialog()
        try:
            await asyncio.to_thread(backup.stage, app.folder, source)
        except (backup.BackupError, OSError) as err:
            say(f"{t('backup_bad')}: {err}", error=True)
            return
        try:
            await app.restart()
        except Exception:  # noqa: BLE001 - the backup waits: it is restored at the next start anyway
            _LOGGER.exception("Restart after the restore failed")
            app.toast(t("backup_restart_needed"), seconds=30)

    created = str(manifest.get("created", ""))[:16].replace("T", " ")
    app.show_dialog(ft.AlertDialog(
        modal=True,
        title=ft.Text(t("backup_restore_title")),
        content=ft.Column([
            ft.Text(t("backup_restore_what", created=created, version=manifest.get("version", "?"),
                      platform=manifest.get("platform", "?"), n=manifest.get("files", "?"))),
            ft.Text(t("backup_restore_warn"), color=ft.Colors.ERROR),
        ], tight=True, width=520),
        actions=[ft.TextButton(t("cancel"), on_click=lambda _e: app.pop_dialog()),
                 ft.FilledButton(t("backup_restore_go"), icon=ft.Icons.SETTINGS_BACKUP_RESTORE, on_click=go)],
    ))


def erase(app: App) -> None:
    """Erase everything and start over: asks, says what is lost, and wants a word typed before it does it."""
    t = app.t
    word = t("reset_word")
    typed = ft.TextField(label=t("reset_type", word=word), width=320, autofocus=True,
                         capitalization=ft.TextCapitalization.CHARACTERS)
    go = ft.FilledButton(t("reset_go"), icon=ft.Icons.DELETE_FOREVER, disabled=True)
    red = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)

    def changed(_e) -> None:
        ok = typed_ok(typed.value, word)
        # red only once it can be pressed: a fixed colour would make it look ready while it is not
        go.disabled, go.style = not ok, red if ok else None
        go.update()

    async def do(_e) -> None:
        if not typed_ok(typed.value, word):
            return
        app.pop_dialog()
        try:
            await asyncio.to_thread(backup.stage_reset, app.folder, VERSION)
        except OSError as err:
            app.toast(str(err), error=True)
            return
        _LOGGER.warning("Everything erased: the app starts as if new")
        try:
            await app.restart()
        except Exception:  # noqa: BLE001 - it is erased at the next start anyway
            _LOGGER.exception("Restart after erasing failed")
            app.toast(t("backup_restart_needed"), seconds=30)

    typed.on_change = changed
    typed.on_submit = do
    go.on_click = do
    app.show_dialog(ft.AlertDialog(
        modal=True,
        icon=ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=36, color=ft.Colors.ERROR),
        title=ft.Text(t("reset_title"), text_align=ft.TextAlign.CENTER),
        content=ft.Column([ft.Text(t("reset_warn"), color=ft.Colors.ERROR), typed], tight=True, spacing=14, width=480),
        actions=[ft.TextButton(t("cancel"), on_click=lambda _e: app.pop_dialog()), go],
    ))


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).strip().casefold()


def typed_ok(value: str | None, word: str) -> bool:
    """The word typed, accents or not; ERASE also does in every language (a keyboard without its letters)."""
    return _plain(value or "") in (_plain(word), "erase")
