"""The preview of a new object: ours as another station will hold it, read back from the packet we would send."""

import pathlib
import sys
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

try:
    from aprs_kiss_app.views import objects as objects_ui  # noqa: E402
except ImportError:
    raise unittest.SkipTest("flet is not installed")

from aprs_kiss_core import area  # noqa: E402

APP = types.SimpleNamespace(engine=types.SimpleNamespace(me="N0CALL", config=types.SimpleNamespace(map_tag_fields="")))


def draft(**kw):
    v = {"name": "N1CALL", "lat": 49.0, "lon": -72.0, "symbol": "/r", "comment": "Club repeater", "mhz": 146.94,
         "tone": 100.0, "offset_khz": -600.0, "minutes": 30, "start": None, "until": None, "wx_file": None,
         "area": None}
    v.update(kw)
    return v


class AsHeardTest(unittest.TestCase):
    def test_repeater(self):
        e = objects_ui.as_heard(APP, draft())
        self.assertEqual((e["call"], e["object_of"], e["symbol_table"], e["symbol"]), ("N1CALL", "N0CALL", "/", "r"))
        self.assertEqual(e["comment"], "146.940MHz T100 -060 Club repeater")
        self.assertEqual(objects_ui.tag_line(APP, e), "146.940 · 2 m")

    def test_area(self):
        shape = area.encode("box", 4, True, 0.05, 0.08).as_dict()
        e = objects_ui.as_heard(APP, draft(area=shape, mhz=None, tone=None, offset_khz=None, comment="Staging"))
        self.assertEqual((e["symbol_table"], e["symbol"]), ("\\", "l"))
        self.assertEqual(e["area"], shape)
        self.assertEqual(e["comment"], "Staging")


if __name__ == "__main__":
    unittest.main()
