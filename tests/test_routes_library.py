"""Imported routes and markers: each line named, each line and waypoint shown or hidden (the whole file, its
waypoints at once), each line its own colour, and the files kept in the order they are dragged to."""

import importlib.util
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

    def test_dragged_to_another_place(self):
        self.lib.add("c.kml", KML)
        self.lib.update(self.lib.items[2]["id"], name="third")
        self.lib.reorder(2, 0)  # the last dragged to the top
        self.assertEqual(self.names(), ["third", "Ridge", "apple"])
        self.lib.reorder(0, 2)
        self.assertEqual(self.names(), ["Ridge", "apple", "third"])
        self.lib.reorder(0, 5)  # no such place: nothing moves
        self.assertEqual(self.names(), ["Ridge", "apple", "third"])

    def test_order_kept_after_a_restart(self):
        self.lib.reorder(1, 0)
        self.assertEqual(self.names(routes.Library(pathlib.Path(self.tmp.name))), ["apple", "Ridge"])


class LineColourTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lib = routes.Library(pathlib.Path(self.tmp.name))
        self.item = self.lib.add("a.gpx", GPX)

    def test_each_line_its_own_colour_from_the_file_colour_on(self):
        colours = [routes.Library.line_color(self.item, n) for n in range(3)]
        self.assertEqual(colours[0], self.item["color"])
        self.assertEqual(len(set(colours)), 3)

    def test_a_chosen_colour_is_kept(self):
        self.lib.set_line_color(self.item["id"], 1, "#2E7D32")
        again = routes.Library(pathlib.Path(self.tmp.name)).get(self.item["id"])
        self.assertEqual(routes.Library.line_color(again, 1), "#2E7D32")
        self.assertEqual(routes.Library.line_color(again, 0), self.item["color"])  # the others as they were

if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class FollowOneRouteTest(unittest.TestCase):
    """Follow applies to one route (line) of a file, forwards or backwards; a target saved before (no line) follows
    the whole file, as it did."""

    def setUp(self):
        import json
        import types

        from aprs_kiss_app import nav_ui

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        conf = types.SimpleNamespace(nav_target="")
        self.app = types.SimpleNamespace(folder=self.tmp.name, engine=types.SimpleNamespace(config=conf))
        self.nav = nav_ui.Nav(self.app)
        self.rid = self.nav.library.add("a.gpx", GPX)["id"]
        self.aim = lambda **t: setattr(conf, "nav_target", json.dumps({"kind": "route", "id": self.rid, **t}))

    def way(self):
        kind, way = self.nav.goal()
        self.assertEqual(kind, "way")
        return way.points

    def test_one_line_forwards_and_backwards(self):
        self.aim(line=2, reverse=False)
        self.assertEqual(self.way(), [(50.03, 14.03), (50.0, 14.0)])
        self.assertEqual(self.nav.name(), "Way back")
        self.aim(line=2, reverse=True)
        self.assertEqual(self.way(), [(50.0, 14.0), (50.03, 14.03)])

    def test_saved_without_a_line_follows_the_whole_file(self):
        self.aim(reverse=False)
        self.assertEqual(len(self.way()), 5)  # all three lines joined (a point repeated where two meet: once)
        self.assertEqual(self.nav.name(), self.nav.library.get(self.rid)["name"])  # the file's name


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class RouteTapTest(unittest.TestCase):
    """A tap near a route's line on the map finds that route (the nearest one), and nothing further away."""

    def test_nearest_line_within_reach(self):
        import types

        from aprs_kiss_app.declutter import to_px
        from aprs_kiss_app.views.map import MapView

        def line(*pts):
            return [to_px(lat, lon, 0) for lat, lon in pts]

        view = types.SimpleNamespace(
            ROUTE_TAP_PX=MapView.ROUTE_TAP_PX, _view_at=(50.0, 14.0, 15.0), _zoom=15.0,
            _route_hits=[("a", 0, line((50.0, 14.0), (50.0, 14.01))),   # west–east along 50.0
                         ("a", 1, line((50.001, 14.0), (50.001, 14.01))),  # some 110 m north of it
                         ("b", 0, line((50.1, 14.0), (50.1, 14.01)))])
        at = lambda lat, lon: MapView._route_at(view, lat, lon)  # noqa: E731
        self.assertEqual(at(50.00002, 14.005), ("a", 0))  # about 2 m off the first line
        self.assertEqual(at(50.00098, 14.005), ("a", 1))  # next to the second
        self.assertIsNone(at(50.0005, 14.005))  # halfway between, 55 m from each: too far at zoom 15
        view._view_at = (50.0, 14.0, 10.0)  # zoomed out: the same 55 m are a few pixels, the nearer one wins
        self.assertEqual(at(50.0004, 14.005), ("a", 0))
