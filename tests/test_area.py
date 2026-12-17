"""Area objects (APRS12c ch. 11): circles, lines, ellipses, triangles and boxes drawn by an object's owner."""

import math
import time
import unittest

from aprs_kiss_core import area, objects, parser
from aprs_kiss_core.station import Station, StationConfig

# the spec's examples (APRS12c p. 62): offsets 4 minutes = 100/1500 of a degree, yy = xx = √100 = 10
CYAN_ELLIPSE = "N0CALL>APRS:;SEARCH   *092345z4903.50N\\07201.75Wl710/310"
VIOLET_TRIANGLE = "N0CALL>APRS:;SEARCH   *092345z4903.50N\\07201.75Wl8101310"
CORRIDOR = "N0CALL>APRS:;FLIGHTPTH*092345z4903.50N\\07201.75Wl610/310{100}"
LAT, LON = 49 + 3.5 / 60, -(72 + 1.75 / 60)


class DecodeTest(unittest.TestCase):
    def test_spec_examples(self):
        a, rest = area.parse_ext("710/310")
        self.assertEqual((a.type, a.shape, a.filled, a.color, a.yy, a.xx, rest), (7, "ellipse", True, 3, 10, 10, ""))
        self.assertEqual(area.COLORS[a.color][:2], ("cyan", True))
        a, _ = area.parse_ext("8101310")
        self.assertEqual((a.shape, a.filled, a.color), ("triangle", True, 13))
        self.assertEqual(area.COLORS[a.color][:2], ("violet", False))
        a, rest = area.parse_ext("610/310{100}Low pass")
        self.assertEqual((a.shape, a.corridor, rest), ("line_left", 100, "Low pass"))

    def test_offsets(self):
        a, _ = area.parse_ext("710/310")
        self.assertAlmostEqual(a.dlat, 100 / 1500)  # 4 minutes of a degree
        self.assertAlmostEqual(a.dlat * 60, 4.0)

    def test_every_type_and_colour(self):
        for t, (shape, filled) in area.TYPES.items():
            for c in range(16):
                ext = f"{t}05{'/' + str(c) if c < 10 else '1' + str(c - 10)}07"
                with self.subTest(ext=ext):
                    a, _ = area.parse_ext(ext)
                    self.assertEqual((a.type, a.shape, a.filled, a.color, a.yy, a.xx), (t, shape, filled, c, 5, 7))
                    self.assertEqual(a.ext(), ext)

    def test_not_an_area(self):
        for text in ("", "Comment", "71/310", "716310", "7101610", "X10/310"):
            with self.subTest(text=text):
                self.assertIsNone(area.parse_ext(text))

    def test_corridor_only_on_lines(self):
        a, rest = area.parse_ext("410/310{100}")
        self.assertIsNone(a.corridor)
        self.assertEqual(rest, "{100}")


class ParserTest(unittest.TestCase):
    def test_objects(self):
        p = parser.parse(CYAN_ELLIPSE + "Lost hiker")
        self.assertEqual(p["area"], {"type": 7, "color": 3, "yy": 10, "xx": 10, "corridor": None})
        self.assertEqual(p["comment"], "Lost hiker")
        self.assertNotIn("course", p)  # aprslib took '710/310' for a course and speed
        self.assertNotIn("speed", p)
        p = parser.parse(VIOLET_TRIANGLE)
        self.assertEqual((p["area"]["type"], p["area"]["color"]), (8, 13))
        self.assertNotIn("comment", p)
        p = parser.parse(CORRIDOR + "Approach")
        self.assertEqual((p["area"]["type"], p["area"]["corridor"], p["comment"]), (6, 100, "Approach"))
        self.assertAlmostEqual(p["latitude"], LAT)

    def test_items(self):
        p = parser.parse("N0CALL>APRS:)FIELD!4903.50N\\07201.75Wl405/505Parking")
        self.assertEqual((p["format"], p["object_name"], p["alive"]), ("item", "FIELD", True))
        self.assertEqual(p["area"], {"type": 4, "color": 5, "yy": 5, "xx": 5, "corridor": None})
        self.assertEqual(p["comment"], "Parking")
        p = parser.parse("N0CALL>APRS:)AID #2_4903.50N/07201.75WA")
        self.assertEqual((p["format"], p["object_name"], p["alive"], p["symbol"]), ("item", "AID #2", False, "A"))

    def test_other_symbols_untouched(self):
        p = parser.parse("N0CALL>APRS:;REPEATER *092345z4903.50N/07201.75Wr710/310")
        self.assertNotIn("area", p)


class EncodeTest(unittest.TestCase):
    def test_encode(self):
        a = area.encode("ellipse", 3, True, 100 / 1500, 100 / 1500)
        self.assertEqual(a.ext(), "710/310")
        self.assertEqual(area.encode("triangle", 13, True, 100 / 1500, 100 / 1500).ext(), "8101310")
        self.assertEqual(area.encode("line_left", 3, True, 100 / 1500, 100 / 1500, corridor=100).ext(),
                         "610/310{100}")  # a line is never filled
        self.assertEqual(area.encode("box", 0, False, 0.00001, 0.00001).ext(), "401/001")  # at least 1

    def test_too_big(self):
        with self.assertRaises(ValueError):
            area.encode("box", 0, False, 7.0, 1.0)
        with self.assertRaises(ValueError):
            area.encode("star", 0, False, 1.0, 1.0)

    def test_round_trip_through_our_object(self):
        """Ours as sent, read back by our parser: the same shape and comment."""
        objs = objects.Objects()
        for shape in area.SHAPES:
            for color in (0, 7, 9, 15):
                for filled in (False, True):
                    a = area.encode(shape, color, filled, 0.03, 0.05, corridor=12)
                    e = objs.put("AREA1", LAT, LON, "/r", "Search sector", area=a.as_dict(), now=1_700_000_000)
                    self.assertEqual(e["symbol"], "\\l")
                    line = f"N0CALL>APRS:{objects.entry_info(e, now=1_700_000_000)}"
                    with self.subTest(shape=shape, color=color, filled=filled, line=line):
                        p = parser.parse(line)
                        self.assertEqual(p["format"], "object")
                        self.assertEqual(area.Area.from_dict(p["area"]), a)
                        self.assertEqual(p["comment"], "Search sector")
                        self.assertNotIn("course", p)

    def test_comment_room(self):
        objs = objects.Objects()
        a = area.encode("line_right", 4, False, 0.03, 0.05, corridor=5).as_dict()
        e = objs.put("AREA1", LAT, LON, comment="x" * 60, area=a)
        self.assertEqual(len(area.Area.from_dict(a).ext()), 10)  # the 7 bytes and '{5}'
        self.assertEqual(len(e["comment"]), 33)
        info = objects.entry_info(e, now=1_700_000_000)
        self.assertLessEqual(len(info.split("Wl", 1)[1]), 43)

    def test_size_round_trip(self):
        dlat, dlon = area.from_size("box", 50.0, 2000, 3000)
        a = area.encode("box", 4, False, dlat, dlon)
        h, w = area.size_of(a, 50.0)
        self.assertAlmostEqual(h, 2000, delta=150)  # two digits: some 5 % at this size
        self.assertAlmostEqual(w, 3000, delta=200)
        dlat, dlon = area.from_size("circle", 60.0, 5000, 0)
        a = area.encode("circle", 4, False, dlat, dlon)
        self.assertAlmostEqual(a.dlon, a.dlat * 2, delta=a.dlat * 0.3)  # round on the ground at 60°: 2× in lon


class GeometryTest(unittest.TestCase):
    def setUp(self):
        self.d = 100 / 1500

    def g(self, ext):
        a, _ = area.parse_ext(ext)
        return area.geometry(a, 49.0, -72.0)

    def test_box(self):
        g = self.g("410/310")  # the position the lower right corner
        self.assertTrue(g["closed"])
        self.assertFalse(g["filled"])
        lats = sorted({p[0] for p in g["points"]})
        lons = sorted({p[1] for p in g["points"]})
        self.assertEqual(lats, [49.0, round(49.0 + self.d, 6)])
        self.assertEqual(lons, [round(-72.0 - self.d, 6), -72.0])
        self.assertEqual(g["color"], "#00cdcd")

    def test_triangle(self):
        g = self.g("810/310")
        self.assertTrue(g["filled"])
        self.assertEqual(g["points"], [(49.0, -72.0), (round(49.0 + self.d, 6), round(-72.0 - self.d, 6)),
                                       (49.0, round(-72.0 - 2 * self.d, 6))])

    def test_circle_round_on_the_ground(self):
        g = self.g("010/310")
        lats = [p[0] for p in g["points"]]
        lons = [p[1] for p in g["points"]]
        north_m = (max(lats) - 49.0) * area.DEG_M
        east_m = (max(lons) + 72.0) * area.DEG_M * math.cos(math.radians(49.0))
        self.assertAlmostEqual(north_m, east_m, delta=north_m * 0.01)
        self.assertAlmostEqual(north_m, self.d * area.DEG_M, delta=1)

    def test_ellipse_centred(self):
        g = self.g("210/305")
        lats = [p[0] for p in g["points"]]
        lons = [p[1] for p in g["points"]]
        self.assertAlmostEqual(max(lats) - 49.0, self.d, places=5)
        self.assertAlmostEqual(-72.0 - min(lons), 25 / 1500, places=5)

    def test_lines(self):
        g = self.g("110/310")  # down and right to the position
        self.assertFalse(g["closed"])
        self.assertEqual(g["points"], [(round(49.0 + self.d, 6), round(-72.0 - self.d, 6)), (49.0, -72.0)])
        g = self.g("610/310{10}")  # down and left to the position, a corridor
        self.assertEqual(g["points"], [(round(49.0 + self.d, 6), round(-72.0 + self.d, 6)), (49.0, -72.0)])
        self.assertEqual(len(g["corridor"]), 4)
        a, _ = area.parse_ext("610/310{10}")
        mid = (49.0 + self.d / 2, -72.0 + self.d / 2)
        self.assertTrue(area.contains(a, 49.0, -72.0, mid[0] + 0.05, mid[1] - 0.05))  # some 5 km off: within 10 mi
        self.assertFalse(area.contains(a, 49.0, -72.0, mid[0] + 0.3, mid[1] - 0.3))  # some 30 km off

    def test_contains(self):
        a, _ = area.parse_ext("410/310")
        self.assertTrue(area.contains(a, 49.0, -72.0, 49.0 + self.d / 2, -72.0 - self.d / 2))
        self.assertFalse(area.contains(a, 49.0, -72.0, 49.0 - 0.01, -72.0 + 0.01))
        a, _ = area.parse_ext("110/310")
        self.assertTrue(area.contains(a, 49.0, -72.0, 49.0 + self.d / 2, -72.0 - self.d / 2, 0.001))


class ApiTest(unittest.TestCase):
    def test_area_through_the_api(self):
        from aprs_kiss_core import objects_api  # noqa: PLC0415

        shape = {"type": 9, "color": 12, "yy": 10, "xx": 12, "corridor": None}
        args = objects_api.from_json({"lat": 49.0, "lon": -72.0, "area": shape})
        self.assertEqual(args["area"], shape)
        old = {"name": "AREA1", "lat": 49.0, "lon": -72.0, "symbol": "\\l", "area": shape}
        self.assertEqual(objects_api.from_json({"comment": "moved"}, old)["area"], shape)  # a PATCH keeps it
        self.assertIsNone(objects_api.from_json({"area": None}, old)["area"])
        with self.assertRaises(objects_api.ApiError):
            objects_api.from_json({"lat": 49.0, "lon": -72.0, "area": {"type": 12}})
        self.assertEqual(objects_api.to_json({**old, "comment": ""})["area"], shape)


class StationTest(unittest.TestCase):
    def test_kept_and_killed(self):
        st = Station(StationConfig("N0CALL", [], "/-", ""), lambda *_: None, parser.parse,
                     lambda *_: None, lambda *_: None, lambda *_: None, lambda: "1")
        line = CYAN_ELLIPSE + "Search"
        st._remember_station({**parser.parse(line), "raw": line, "path": []}, time.time(), "is")
        entry = st.heard["SEARCH"]
        self.assertEqual(entry["area"]["type"], 7)
        self.assertEqual((entry["comment"], entry["object_of"]), ("Search", "N0CALL"))
        self.assertNotIn("speed", entry)
        killed = line.replace("SEARCH   *", "SEARCH   _")
        st._remember_station({**parser.parse(killed), "raw": killed, "path": []}, time.time(), "is")
        self.assertNotIn("SEARCH", st.heard)

    def test_item(self):
        st = Station(StationConfig("N0CALL", [], "/-", ""), lambda *_: None, parser.parse,
                     lambda *_: None, lambda *_: None, lambda *_: None, lambda: "1")
        line = "N0CALL>APRS:)FIELD!4903.50N\\07201.75Wl405/505"
        st._remember_station({**parser.parse(line), "raw": line, "path": []}, time.time(), "is")
        self.assertEqual(st.heard["FIELD"]["area"]["type"], 4)
        killed = line.replace("FIELD!", "FIELD_")
        st._remember_station({**parser.parse(killed), "raw": killed, "path": []}, time.time(), "is")
        self.assertNotIn("FIELD", st.heard)


if __name__ == "__main__":
    unittest.main()
