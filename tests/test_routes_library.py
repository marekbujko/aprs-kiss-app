"""Imported routes and markers: each line named, each line and waypoint shown or hidden (the whole file, its
waypoints at once), and the files kept in the user's order (moved, sorted)."""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from aprs_kiss_core import routes  # noqa: E402

GPX = b"""<?xml version="1.0"?>
<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1">
  <wpt lat="50.0" lon="14.0"><name>Start</name></wpt>
  <wpt lat="50.1" lon="14.1"><name>Water</name></wpt>
  <wpt lat="50.2" lon="14.2"></wpt>
  <trk><name>Day one</name>
    <trkseg><trkpt lat="50.0" lon="14.0"/><trkpt lat="50.01" lon="14.01"/></trkseg>
    <trkseg><trkpt lat="50.02" lon="14.02"/><trkpt lat="50.03" lon="14.03"/></trkseg>
  </trk>
  <rte><name>Way back</name><rtept lat="50.03" lon="14.03"/><rtept lat="50.0" lon="14.0"/></rte>
</gpx>"""

KML = b"""<?xml version="1.0"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Ridge</name>
  <Placemark><name>Ridge path</name><LineString><coordinates>14,50 14.1,50.1 14.2,50.2</coordinates></LineString></Placemark>
  <Placemark><name>Hut</name><Point><coordinates>14.1,50.1</coordinates></Point></Placemark>
</Document></kml>"""


class LineNamesTest(unittest.TestCase):
    def test_gpx_tracks_segments_and_routes(self):
        route = routes.parse(GPX, "trip.gpx")
        self.assertEqual(route.line_names, ["Day one", "Day one (2)", "Way back"])
        self.assertEqual([p[2] for p in route.points], ["Start", "Water", ""])
        self.assertEqual(route.name, "Day one")

    def test_kml_placemarks(self):
        route = routes.parse(KML, "ridge.kml")
        self.assertEqual(route.line_names, ["Ridge path"])
        self.assertEqual(route.points, [(50.1, 14.1, "Hut")])

    def test_a_line_without_a_name(self):
        self.assertEqual(routes.Route("x", lines=[[(0, 0), (1, 1)]]).line_name(0), "")


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = routes.Library(pathlib.Path(self.tmp.name))
        self.rid = self.lib.add("trip.gpx", GPX)["id"]

    def tearDown(self):
        self.tmp.cleanup()

    def visible(self, lib=None):
        lib = lib or self.lib
        return lib.visible(lib.get(self.rid), lib.route(self.rid))

    def test_all_shown_at_first(self):
        self.assertEqual(self.visible(), ([0, 1, 2], [0, 1, 2]))
        self.assertIs(self.lib.state(self.rid), True)

    def test_one_line_and_one_point_hidden(self):
        self.lib.show(self.rid, False, lines=[1])
        self.lib.show(self.rid, False, points=[0])
        self.assertEqual(self.visible(), ([0, 2], [1, 2]))
        self.assertIsNone(self.lib.state(self.rid))  # partly: the file's box half-filled
        self.assertIs(self.lib.state(self.rid, "lines"), None)
        self.assertIs(self.lib.state(self.rid, "points"), None)

    def test_the_waypoints_at_once(self):
        self.lib.show(self.rid, False, points=[0, 1, 2])
        self.assertEqual(self.visible(), ([0, 1, 2], []))
        self.assertIs(self.lib.state(self.rid, "points"), False)
        self.assertIs(self.lib.state(self.rid, "lines"), True)

    def test_the_whole_file_off_and_on(self):
        self.lib.show(self.rid, False, lines=[1])
        self.lib.show(self.rid, False)
        self.assertFalse(self.lib.get(self.rid)["shown"])
        self.assertEqual(self.visible(), ([], []))
        self.lib.show(self.rid, True)
        self.assertEqual(self.visible(), ([0, 1, 2], [0, 1, 2]))  # all of it, the line hidden before too

    def test_last_one_hidden_turns_the_file_off(self):
        self.lib.show(self.rid, False, lines=[0, 1, 2], points=[0, 1, 2])
        self.assertFalse(self.lib.get(self.rid)["shown"])

    def test_one_shown_in_a_file_that_was_off(self):
        self.lib.show(self.rid, False)
        self.lib.show(self.rid, True, points=[1])
        self.assertTrue(self.lib.get(self.rid)["shown"])
        self.assertEqual(self.visible(), ([], [1]))  # only that one: the rest was not on the map

    def test_follow_or_show_brings_a_hidden_file_back(self):
        self.lib.show(self.rid, False)
        self.lib.update(self.rid, shown=True)
        self.assertEqual(self.visible(), ([0, 1, 2], [0, 1, 2]))

    def test_kept_after_a_restart(self):
        self.lib.show(self.rid, False, lines=[2], points=[1])
        again = routes.Library(pathlib.Path(self.tmp.name))
        self.assertEqual(self.visible(again), ([0, 1], [0, 2]))


class OrderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = routes.Library(pathlib.Path(self.tmp.name))
        self.lib.add("b.kml", KML)  # "Ridge", the longest
        self.lib.add("a.gpx", GPX)  # "Day one"
        self.lib.update(self.lib.items[1]["id"], name="apple")

    def tearDown(self):
        self.tmp.cleanup()

    def names(self, lib=None):
        return [i["name"] for i in (lib or self.lib).items]

    def test_move(self):
        self.lib.move(self.lib.items[1]["id"], -1)
        self.assertEqual(self.names(), ["apple", "Ridge"])
        self.lib.move(self.lib.items[0]["id"], -1)  # already first: stays
        self.assertEqual(self.names(), ["apple", "Ridge"])

    def test_sort_by_name_ignores_case(self):
        self.lib.sort("name")
        self.assertEqual(self.names(), ["apple", "Ridge"])
        self.lib.sort("name_desc")
        self.assertEqual(self.names(), ["Ridge", "apple"])

    def test_sort_longest_first(self):
        self.lib.sort("name")
        self.lib.sort("length")
        self.assertEqual(self.names(), ["Ridge", "apple"])

    def test_order_kept_after_a_restart(self):
        self.lib.sort("name")
        self.assertEqual(self.names(routes.Library(pathlib.Path(self.tmp.name))), ["apple", "Ridge"])


if __name__ == "__main__":
    unittest.main()
