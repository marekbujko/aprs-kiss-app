"""The Raspberry Pi station server's own update: the wheel found in the release, offered only to a server the Pi
installer set up and systemd runs, installed with pip into its own virtual environment."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aprs_kiss_app import pi_update, updates


def release(assets):
    return {"tag_name": "v9.9.9-beta", "html_url": "https://x/r", "assets": assets}


class FetchTest(unittest.TestCase):
    def test_wheel_in_the_release(self):
        assets = [
            {"name": "aprs-kiss-9.9.9-android.apk", "browser_download_url": "https://x/a.apk"},
            {"name": "aprs_kiss-9.9.9-py3-none-any.whl", "browser_download_url": "https://x/p.whl",
             "digest": "sha256:dd", "size": 4},
        ]
        with mock.patch.object(updates, "_get", return_value=release(assets)):
            found = updates.fetch_latest()
        self.assertEqual(found[8:], ("https://x/p.whl", "sha256:dd", 4))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(updates, "fetch_latest", return_value=found):
            st = updates.check(Path(tmp), force=True)
            self.assertEqual((st.whl_url, st.whl_sha256, st.whl_size), ("https://x/p.whl", "sha256:dd", 4))
            self.assertEqual(updates.load(Path(tmp)).whl_url, "https://x/p.whl")


class AvailableTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.prefix = Path(self.tmp.name) / "venv"
        self.prefix.mkdir()
        (Path(self.tmp.name) / "usb-reset").write_text("#!/bin/sh\n")

    def env(self, **kw):
        patches = [mock.patch.object(sys, "platform", kw.get("platform", "linux")),
                   mock.patch.object(sys, "prefix", str(self.prefix)),
                   mock.patch.object(sys, "base_prefix", "/usr"),
                   mock.patch.dict("os.environ", kw.get("environ", {"INVOCATION_ID": "abc"}), clear=True)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_installed_by_the_pi_installer_under_systemd(self):
        self.env()
        self.assertTrue(pi_update.installed_by_pi_installer())
        st = updates.UpdateState(latest="999.0", whl_url="https://x/p.whl", whl_sha256="sha256:dd")
        self.assertTrue(pi_update.available(st))
        self.assertFalse(pi_update.available(updates.UpdateState(latest="999.0", whl_url="https://x/p.whl")))
        self.assertFalse(pi_update.available(updates.UpdateState(latest="0.0.1", whl_url="https://x/p.whl",
                                                                 whl_sha256="sha256:dd")))

    def test_not_without_systemd(self):
        self.env(environ={})
        self.assertFalse(pi_update.installed_by_pi_installer())

    def test_not_without_the_installer(self):
        (Path(self.tmp.name) / "usb-reset").unlink()
        self.env()
        self.assertFalse(pi_update.installed_by_pi_installer())
        self.env(environ={"INVOCATION_ID": "abc", "APRS_KISS_SELF_UPDATE": "1"})
        self.assertTrue(pi_update.installed_by_pi_installer())

    def test_not_elsewhere(self):
        self.env(platform="win32")
        self.assertFalse(pi_update.installed_by_pi_installer())


class InstallTest(unittest.TestCase):
    def test_pip_into_this_venv(self):
        calls = []

        def run(args, **_kw):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "", "")

        wheel = Path("/tmp/aprs_kiss-9.9.9-py3-none-any.whl")
        with mock.patch.object(subprocess, "run", side_effect=run):
            pi_update.install(wheel)
        self.assertEqual(calls[0][:3], [sys.executable, "-m", "pip"])
        # The path as the system resolves it: /tmp is /private/tmp on macOS.
        self.assertIn(f"aprs-kiss[server] @ {wheel.resolve().as_uri()}", calls[0])
        self.assertEqual(len(calls), 2)  # the web app is there: flet-web left alone

    def test_pip_failing(self):
        with mock.patch.object(subprocess, "run",
                               return_value=subprocess.CompletedProcess([], 1, "", "x\nERROR: no space\n")), \
                self.assertRaisesRegex(OSError, "no space"):
            pi_update.install(Path("/tmp/aprs_kiss-9.9.9-py3-none-any.whl"))

    def test_clean_keeps_a_newer_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            old, new = folder / "aprs_kiss-0.0.1-py3-none-any.whl", folder / "aprs_kiss-999.0-py3-none-any.whl"
            old.write_text("x")
            new.write_text("x")
            pi_update.clean(folder)
            self.assertFalse(old.exists())
            self.assertTrue(new.exists())


if __name__ == "__main__":
    unittest.main()
