"""Trails on the map: each station its own colour, a faded station's trail dashed, the Track box."""

import pathlib
import sys
import types
import unittest
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core import trails  # noqa: E402
from aprs_kiss_core.config import Config  # noqa: E402

try:
    import flet_map as fm  # noqa: E402

    from aprs_kiss_app import app as app_mod  # noqa: E402
    from aprs_kiss_app.views import map as map_view  # noqa: E402
except ImportError:
    map_view = app_mod = fm = None

NOW = 10_000.0
TRACK = [(NOW - 600, 50.00, 14.00), (NOW - 300, 50.01, 14.01), (NOW - 60, 50.02, 14.02)]


def luminance(color: str) -> float:
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class AutoColourTest(unittest.TestCase):
    def test_stable_and_from_the_palette(self):
        for call in ("OK1ABC", "OK1ABC-9", "N3CALL-7", "REPEAT"):
            self.assertIn(trails.auto_color(call), trails.PALETTE)
            self.assertEqual(trails.auto_color(call), trails.auto_color(call.lower() + " "))
        # CRC-32, not Python's hash(): the same on every start
        self.assertEqual(trails.auto_color("OK1ABC-9"),
                         trails.PALETTE[zlib.crc32(b"OK1ABC-9") % len(trails.PALETTE)])

    def test_stations_get_different_colours(self):
        calls = [f"OK1A{chr(65 + i)}{chr(65 + j)}-{k}" for i in range(6) for j in range(6) for k in (7, 9)]
        used = {trails.auto_color(c) for c in calls}
        self.assertEqual(used, set(trails.PALETTE))  # spread over the whole palette, not everyone red
        self.assertNotEqual(trails.auto_color("OK1ABC-7"), trails.auto_color("OK1ABC-9"))

    def test_palette_reads_on_light_and_dark_maps(self):
        self.assertEqual(len(set(trails.PALETTE)), len(trails.PALETTE))
        for color in trails.PALETTE:
            self.assertTrue(0.15 < luminance(color) < 0.7, color)  # no near-white, no near-black

    def test_chosen_colour_wins(self):
        chosen = trails.parse_colors("OK1ABC-9=#6D4C41, junk, OK2XYZ=red")
        self.assertEqual(chosen, {"OK1ABC-9": "#6D4C41"})
        self.assertEqual(trails.color_for("ok1abc-9", chosen), "#6D4C41")
        self.assertEqual(trails.color_for("OK2XYZ", chosen), trails.auto_color("OK2XYZ"))


class TrackedMigrationTest(unittest.TestCase):
    def test_a_chosen_colour_used_to_keep_the_trail(self):
        conf = Config.from_dict({"trail_colors": "OK1ABC-9=#1E88E5,OK2XYZ=#43A047"})
        self.assertEqual(trails.parse_calls(conf.trail_calls), {"OK1ABC-9", "OK2XYZ"})

    def test_saved_tracked_list_is_kept(self):
        conf = Config.from_dict({"trail_colors": "OK1ABC-9=#1E88E5", "trail_calls": ""})
        self.assertEqual(conf.trail_calls, "")
        self.assertEqual(Config.from_dict({}).trail_calls, "")


@unittest.skipIf(map_view is None, "flet is not installed")
class StationTrailTest(unittest.TestCase):
    def trail(self, call="OK1ABC-9", on=True, tracked=(), chosen=None, faded=False):
        return map_view.station_trail({"call": call, "track": TRACK}, NOW, 1800, on, set(tracked), chosen or {},
                                      faded)

    def test_trails_on_every_station_in_its_own_colour(self):
        call, points, color, faded = self.trail()
        self.assertEqual((call, len(points), faded), ("OK1ABC-9", 3, False))
        self.assertEqual(color, trails.auto_color("OK1ABC-9"))
        self.assertEqual(self.trail(chosen={"OK1ABC-9": "#6D4C41"})[2], "#6D4C41")

    def test_trails_off_only_tracked(self):
        self.assertIsNone(self.trail(on=False))
        self.assertIsNone(self.trail(on=False, chosen={"OK1ABC-9": "#6D4C41"}))  # a colour alone: no trail
        self.assertIsNotNone(self.trail(on=False, tracked={"OK1ABC-9"}))

    def test_short_or_old_track_not_drawn(self):
        e = {"call": "OK1ABC-9", "track": TRACK}
        self.assertIsNone(map_view.station_trail(e, NOW, 100, True, set(), {}, False))  # only the last point

    def test_faded_trail_is_dashed_and_fainter(self):
        call, points, color, faded = self.trail(faded=True)
        self.assertTrue(faded)
        line = map_view.trail_line(points, color, faded)
        self.assertIsInstance(line.stroke_pattern, fm.DashedStrokePattern)
        self.assertEqual(list(line.stroke_pattern.segments), map_view.GHOST_DASHES)
        self.assertNotEqual(line.color, color)
        self.assertIn(color.lstrip("#").upper(), str(line.color).upper())
        solid = map_view.trail_line(points, color)
        self.assertIsInstance(solid.stroke_pattern, fm.SolidStrokePattern)
        self.assertEqual(solid.color, color)


@unittest.skipIf(app_mod is None, "flet is not installed")
class TrackBoxTest(unittest.TestCase):
    def fake_app(self, **conf):
        changed = []
        fake = types.SimpleNamespace(engine=types.SimpleNamespace(config=Config(**conf)),
                                     t=lambda key, **_kw: key, _trails_changed=lambda: changed.append(1))
        for name in ("trail_calls", "set_trail_tracked", "trail_colors", "set_trail_color", "_trail_track_box"):
            setattr(fake, name, types.MethodType(getattr(app_mod.App, name), fake))
        return fake, changed

    def test_box_ticks_and_unticks(self):
        fake, changed = self.fake_app(trail_calls="OK2XYZ")
        box = fake._trail_track_box("ok1abc-9")
        self.assertFalse(box.value)
        box.on_change(types.SimpleNamespace(control=types.SimpleNamespace(value=True)))
        self.assertEqual(fake.trail_calls(), {"OK1ABC-9", "OK2XYZ"})
        self.assertTrue(fake._trail_track_box("OK1ABC-9").value)
        box.on_change(types.SimpleNamespace(control=types.SimpleNamespace(value=False)))
        self.assertEqual(fake.engine.config.trail_calls, "OK2XYZ")
        self.assertEqual(len(changed), 2)  # saved and the map redrawn each time

    def test_colour_does_not_track(self):
        fake, _changed = self.fake_app()
        fake.set_trail_color("OK1ABC-9", "#6D4C41")
        self.assertEqual(fake.trail_colors(), {"OK1ABC-9": "#6D4C41"})
        self.assertEqual(fake.trail_calls(), set())
        fake.set_trail_color("OK1ABC-9", None)
        self.assertEqual(fake.engine.config.trail_colors, "")


if __name__ == "__main__":
    unittest.main()
