"""Backups of the data folder: what goes in, the daily ones kept, a restore staged and applied at the next start."""

import datetime as dt
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import time
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core import backup  # noqa: E402


def tree(folder: pathlib.Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


class BackupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.data = self.root / "data"
        tree(self.data, {"config.json": '{"callsign": "N0CALL"}', "state.json": "{}", "app.log": "log",
                         "app.log.1": "old log", "update.json": "{}", "bbs/bbs.toml": "[bbs]\n",
                         "bbs/messages/1.txt": "Ahoj", "maps/cz.mbtiles": "x" * 100, "x.tmp": "t"})

    def names(self, data: bytes) -> set[str]:
        return set(zipfile.ZipFile(io.BytesIO(data)).namelist())

    def test_what_goes_in(self):
        data, manifest = backup.make_bytes(self.data, "1.0")
        self.assertEqual(self.names(data), {backup.MANIFEST, "config.json", "state.json", "bbs/bbs.toml",
                                            "bbs/messages/1.txt"})
        self.assertEqual((manifest["files"], manifest["maps"]), (4, False))
        data, _m = backup.make_bytes(self.data, "1.0", maps=True)
        self.assertIn("maps/cz.mbtiles", self.names(data))

    def test_daily_backups_kept_and_pruned(self):
        dest = self.data / "backups"  # inside the data folder: the backups do not back up each other
        for day in range(1, 5):
            p = backup.write(self.data, dest, "1.0", now=dt.datetime(2026, 12, day, 3, 0))
            os.utime(p, (time.time() - (10 - day) * 86400,) * 2)
        self.assertEqual(len(backup.backups(dest)), 4)
        newest = backup.backups(dest)[0]
        self.assertEqual(newest.name, "aprs-kiss-backup-2026-12-04-0300.zip")
        self.assertNotIn("backups/aprs-kiss-backup-2026-12-01-0300.zip", self.names(newest.read_bytes()))
        self.assertEqual(len(backup.prune(dest, 2)), 2)
        self.assertEqual(len(backup.backups(dest)), 2)
        self.assertFalse(backup.due(dest, time.time(), 24 * 7))
        self.assertTrue(backup.due(dest, time.time(), 24))
        self.assertTrue(backup.due(self.root / "none", time.time()))
        second = backup.write(self.data, dest, "1.0", now=dt.datetime(2026, 12, 4, 3, 0))
        self.assertTrue(second.name.endswith("-2.zip"))  # the same minute: not over the first one

    def test_restore_at_next_start(self):
        data, _m = backup.make_bytes(self.data, "1.0")
        tree(self.data, {"config.json": '{"callsign": "N1CALL"}', "new.json": "later"})
        (self.data / "bbs/messages/1.txt").unlink()
        self.assertIsNone(backup.apply_pending(self.data))
        manifest = backup.stage(self.data, data)
        self.assertEqual(manifest["version"], "1.0")
        self.assertTrue(backup.pending(self.data))
        backup.apply_pending(self.data)
        self.assertFalse(backup.pending(self.data))
        self.assertEqual(json.loads((self.data / "config.json").read_text())["callsign"], "N0CALL")
        self.assertEqual((self.data / "bbs/messages/1.txt").read_text(encoding="utf-8"), "Ahoj")
        self.assertFalse((self.data / "new.json").exists())  # the data is as it was in the backup
        self.assertTrue((self.data / "maps/cz.mbtiles").exists())  # the maps were not in it: they stay
        self.assertTrue((self.data / "app.log").exists())
        before = self.names((self.data / backup.BEFORE).read_bytes())
        self.assertIn("new.json", before)  # what the restore replaced, kept

    def test_erase_everything(self):
        manifest = backup.stage_reset(self.data, "2.0")
        self.assertTrue(manifest["reset"])
        self.assertTrue(backup.pending(self.data))
        backup.apply_pending(self.data)
        for gone in ("config.json", "state.json", "bbs/bbs.toml", "bbs/messages/1.txt"):
            self.assertFalse((self.data / gone).exists(), gone)
        self.assertTrue((self.data / "maps/cz.mbtiles").exists())  # the offline maps stay
        self.assertFalse(backup.pending(self.data))
        kept = self.names((self.data / backup.BEFORE).read_bytes())  # one last copy of what was erased
        self.assertIn("config.json", kept)
        self.assertIn("bbs/messages/1.txt", kept)

    def test_not_ours_or_unsafe(self):
        with self.assertRaises(backup.BackupError):
            backup.inspect(b"not a zip")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("config.json", "{}")
        with self.assertRaises(backup.BackupError):
            backup.inspect(buf.getvalue())
        for bad in ("../evil.txt", "/etc/x", "C:/x", "a\\..\\b"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(backup.MANIFEST, json.dumps({"app": "aprs-kiss"}))
                z.writestr(bad, "x")
            with self.assertRaises(backup.BackupError, msg=bad):
                backup.stage(self.data, buf.getvalue())
        self.assertFalse(backup.pending(self.data))


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class EraseWordTest(unittest.TestCase):
    def test_typed(self):
        from aprs_kiss_app.backup_ui import typed_ok
        self.assertTrue(typed_ok("smazat", "SMAZAT"))
        self.assertTrue(typed_ok(" VYMAZAT ", "VYMAZAŤ"))  # without the accent
        self.assertTrue(typed_ok("erase", "清除"))  # the English word in any language
        self.assertFalse(typed_ok("", "SMAZAT"))
        self.assertFalse(typed_ok("SMAZ", "SMAZAT"))


if __name__ == "__main__":
    unittest.main()
