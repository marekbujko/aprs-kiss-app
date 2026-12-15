import importlib.util
import unittest

from aprs_kiss_core import monitorsearch
from aprs_kiss_core.monitorsearch import fields, for_station, parse

WX = "12:04:05 << N2CALL-9>APDW17,WIDE1-1*,WIDE2-1 <UI>: !3500.00N/08400.00W_090/005g010t050"
MSG = "12:04:06 << [IS] N2CALL>APRS,TCPIP*,qAC,T2CZ::N0CALL   :hello{12"
OBJ = "12:04:07 << N0CALL>APRS <UI>: ;LEADER   *092345z4903.50N/07201.75W>"
LINK = "12:04:08 << N0CALL>N2CALL <I C S2 R1>: hi there"
NOTE = "12:04:08 << ? undecodable frame (bad): 00ff"
ITEM = "12:04:09 >> [IS] N0CALL>APRS,TCPIP*:)AID #2!4903.50N/07201.75WA"
THIRD = "12:04:10 << N3CALL>APRS,N2CALL-1* <UI>: }K1ABC>APRS,TCPIP,N3CALL*::BLN1     :news"
MICE = "12:04:11 << N2CALL-7>S32U6T,WIDE1-1 <UI>: `(_fn\"Oj/]"
AREA = "12:04:12 << [IS] N0CALL>APRS,TCPIP*:;NET 2M   *092345z4903.50N\\07201.75Wl"
STATUS = "12:04:13 << N2CALL>APRS <UI>: >On the air"
TLM = "12:04:14 << N2CALL>APRS <UI>: T#005,199,000,255,073,123,01101001"
ALL = [WX, MSG, OBJ, LINK, NOTE, ITEM, THIRD, MICE, AREA, STATUS, TLM]


def shown(query):
    s = parse(query)
    return [line for line in ALL if s.matches(line)]


class FieldsTest(unittest.TestCase):
    def test_radio_line(self):
        f = fields(WX)
        self.assertFalse(f.internet)
        self.assertEqual(f.sources, ["N2CALL-9"])
        self.assertEqual(f.dests, ["APDW17"])
        self.assertEqual(f.path, ["WIDE1-1", "WIDE2-1"])  # the * of a used digipeater left out
        self.assertEqual(f.types, {"position", "weather"})

    def test_internet_message(self):
        f = fields(MSG)
        self.assertTrue(f.internet)
        self.assertEqual(f.dests, ["APRS", "N0CALL"])  # the addressee is a destination too
        self.assertEqual(f.types, {"message"})

    def test_objects_items_areas(self):
        self.assertEqual(fields(OBJ).objects, ["LEADER"])
        self.assertEqual(fields(ITEM).objects, ["AID #2"])
        self.assertEqual(fields(ITEM).types, {"item"})
        self.assertEqual(fields(AREA).objects, ["NET 2M"])

    def test_third_party_inside(self):
        f = fields(THIRD)
        self.assertEqual(f.sources, ["N3CALL", "K1ABC"])
        self.assertEqual(f.types, {"thirdparty", "bulletin"})

    def test_others(self):
        self.assertEqual(fields(MICE).types, {"position"})
        self.assertEqual(fields(STATUS).types, {"status"})
        self.assertEqual(fields(TLM).types, {"telemetry"})
        self.assertEqual(fields(LINK).types, {"other"})  # connected-mode frames carry no APRS
        self.assertIsNone(fields(NOTE))


class ParseTest(unittest.TestCase):
    def test_empty_matches_everything(self):
        s = parse("  ")
        self.assertFalse(s)
        self.assertEqual(shown(""), ALL)

    def test_field_with_and_without_space(self):
        for q in ("source: N2CALL", "source:N2CALL", "FROM: n2call", "src:n2call"):
            with self.subTest(q=q):
                t = parse(q).terms
                self.assertEqual((t[0].field, t[0].values), ("source", ["N2CALL"]))

    def test_value_still_being_typed(self):
        self.assertFalse(parse("source:"))

    def test_quotes_and_commas(self):
        t = parse('object: "NET 2M" from:A,B').terms
        self.assertEqual((t[0].field, t[0].values), ("object", ["NET 2M"]))
        self.assertEqual((t[1].field, t[1].values), ("source", ["A", "B"]))
        t = parse('object:"NET 2M"').terms
        self.assertEqual(t[0].values, ["NET 2M"])

    def test_type_names(self):
        self.assertEqual(parse("type: wx").terms[0].values, ["weather"])
        self.assertEqual(parse("type: pos").terms[0].values, ["position"])
        self.assertEqual(parse("t:MSG").terms[0].values, ["message"])
        self.assertEqual(parse("type: banana").errors, ["banana"])
        self.assertEqual(parse("type: t").errors, ["t"])  # telemetry or thirdparty: not clear

    def test_port_names(self):
        self.assertEqual(parse("port: APRS-IS").terms[0].values, ["is"])
        self.assertEqual(parse("port: rf").terms[0].values, ["rf"])
        self.assertEqual(parse("port: 2m").errors, ["2m"])

    def test_unknown_field_is_text(self):
        t = parse("ack12: hello").terms
        self.assertEqual([(x.field, x.values) for x in t], [("", ["ack12:"]), ("", ["hello"])])

    def test_negation(self):
        t = parse("-type: wx -hello").terms
        self.assertTrue(t[0].negate and t[1].negate)
        self.assertEqual(t[1].values, ["hello"])


class MatchTest(unittest.TestCase):
    def test_free_text_any_case(self):
        self.assertEqual(shown("HELLO"), [MSG])
        self.assertEqual(shown('"on the air"'), [STATUS])

    def test_ssid(self):
        self.assertEqual(shown("source: N2CALL"), [WX, MSG, MICE, STATUS, TLM])  # every SSID
        self.assertEqual(shown("source: N2CALL-9"), [WX])
        self.assertEqual(shown("source: N2CALL-0"), [MSG, STATUS, TLM])  # none
        self.assertEqual(shown("source: N2CALL-*"), [WX, MICE])
        self.assertEqual(shown("source: N2CAL"), [])  # not a beginning of a call

    def test_destination_and_path(self):
        self.assertEqual(shown("to: N0CALL"), [MSG])
        self.assertEqual(shown("to: APDW*"), [WX])
        self.assertEqual(shown("via: N2CALL"), [THIRD])
        self.assertEqual(shown("path: T2CZ"), [MSG])

    def test_types(self):
        self.assertEqual(shown("type: weather"), [WX])
        self.assertEqual(shown("type: position"), [WX, MICE])
        self.assertEqual(shown("type: object"), [OBJ, AREA])
        self.assertEqual(shown("type: obj,item"), [OBJ, ITEM, AREA])
        self.assertEqual(shown("type: other"), [LINK])

    def test_object_whoever_sent_it(self):
        self.assertEqual(shown("object: leader"), [OBJ])
        self.assertEqual(shown('object: "NET 2M"'), [AREA])
        self.assertEqual(shown("item: AID*"), [ITEM])

    def test_port(self):
        self.assertEqual(shown("port: is"), [MSG, ITEM, AREA])
        self.assertNotIn(MSG, shown("port: rf"))
        self.assertIn(NOTE, shown("port: rf"))  # a note has no fields but is on the radio's side

    def test_and_or_not(self):
        self.assertEqual(shown("source: N2CALL type: pos"), [WX, MICE])
        self.assertEqual(shown("source: N2CALL-9,K1ABC"), [WX, THIRD])
        self.assertEqual(shown("source: N2CALL -type: wx -port: is"), [MICE, STATUS, TLM])
        self.assertEqual(shown("source: k1abc type: bln"), [THIRD])  # the station inside third-party traffic

    def test_not_understood_shows_nothing(self):
        self.assertEqual(shown("type: banana"), [])

    def test_field_term_skips_notes(self):
        self.assertNotIn(NOTE, shown("source: N2CALL"))
        self.assertIn(NOTE, shown("-source: N2CALL"))

    def test_marks(self):
        self.assertEqual(parse("hello source: N2CALL-0 type: wx -to: X").marks(), ["hello", "n2call"])


class ForStationTest(unittest.TestCase):
    def test_station(self):
        self.assertEqual(for_station("N2CALL-9"), "source: N2CALL-9")
        self.assertEqual(for_station("N2CALL"), "source: N2CALL-0")  # not its other SSIDs
        self.assertEqual(shown(for_station("N2CALL")), [MSG, STATUS, TLM])

    def test_object_and_area(self):
        self.assertEqual(for_station("LEADER", "N0CALL"), "object: LEADER")
        self.assertEqual(for_station("NET 2M", "N0CALL"), 'object: "NET 2M"')
        self.assertEqual(shown(for_station("NET 2M", "N0CALL")), [AREA])

    def test_round_trip(self):
        for call in ("A,B", 'Q"X'):
            with self.subTest(call=call):
                self.assertTrue(monitorsearch.parse(for_station(call, "N0CALL")).terms)


class SavedPacketTest(unittest.TestCase):
    def test_radio_copy_kept(self):
        e = {"last_raw": "N2CALL-9>APDW17,WIDE1-1*:!3500.00N/08400.00W_", "last_rf": 100.0, "last_is": 200.0}
        self.assertEqual(monitorsearch.saved_packet(e), (e["last_raw"], 100.0, False))

    def test_internet_only(self):
        e = {"last_raw": "K1ABC>APRS,TCPIP*:>hi", "last_is": 200.0}
        self.assertEqual(monitorsearch.saved_packet(e), (e["last_raw"], 200.0, True))
        self.assertIsNone(monitorsearch.saved_packet({"last_is": 1.0}))

    def test_holds(self):
        self.assertTrue(monitorsearch.holds(ALL, "N2CALL-9>APDW17,WIDE1-1*,WIDE2-1:"
                                                 "!3500.00N/08400.00W_090/005g010t050"))  # the radio's line
        self.assertTrue(monitorsearch.holds(ALL, "N2CALL>APRS,TCPIP*,qAC,T2CZ::N0CALL   :hello{12"))
        self.assertFalse(monitorsearch.holds(ALL, "N2CALL-9>APDW17:!3500.00N/08400.00W_090/005g011t050"))
        self.assertFalse(monitorsearch.holds(ALL, "W4ABC>APRS:>On the air"))  # the same text, another sender


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class MonitorViewTest(unittest.TestCase):
    """The view filters what is already there and what comes, and opens with a station's search."""

    def make(self):
        from types import SimpleNamespace
        from unittest import mock

        from aprs_kiss_app.views.monitor import MonitorView
        from aprs_kiss_core.config import Config

        conf = Config()
        conf.monitor_internet = True
        engine = SimpleNamespace(config=conf, monitor=list(ALL), monitor_rf=[x for x in ALL if "[IS]" not in x],
                                 packet_log=SimpleNamespace(entries=[]))
        app = SimpleNamespace(engine=engine, compact=False, t=lambda key, **kw: key, update_shown=lambda: None,
                              page=mock.MagicMock(), save_config_soon=lambda: None)
        view = MonitorView.__new__(MonitorView)
        view.app = app
        view._control = view.build()
        return view

    def texts(self, view):
        return [c.data for c in view.lines.controls]

    def test_filter_then_live_then_clear(self):
        view = self.make()
        self.assertEqual(self.texts(view), ALL)
        view.show_search("source: N2CALL-9")
        self.assertTrue(view.search_row.visible)
        self.assertEqual(self.texts(view), [WX])
        view.on_event("monitor", {"line": STATUS})  # not from it: left out
        view.on_event("monitor", {"line": WX})  # from it: shown
        self.assertEqual(self.texts(view), [WX, WX])
        view._search_close()
        self.assertEqual(self.texts(view), ALL)

    def test_highlight_mode_keeps_every_line(self):
        view = self.make()
        view.show_search("hello")
        view._only_changed(None)
        self.assertEqual(len(view.lines.controls), len(ALL))
        self.assertEqual(len(view._hits()), 1)

    def test_saved_packet_when_the_lines_lack_it(self):
        view = self.make()
        old = ("N2CALL-9>APDW17,WIDE1-1*:!3500.00N/08400.00W_090/005g010t040", 100.0, False)
        view.show_search("source: N2CALL-9", old)
        self.assertTrue(view.saved_box.visible)
        self.assertEqual(view.saved_line.value, old[0])
        self.assertEqual(self.texts(view), [WX])  # the lines in memory, all of them
        view.show_search("source: N2CALL-9", (WX.split("<< ")[1].replace(" <UI>: ", ":"), 100.0, False))
        self.assertFalse(view.saved_box.visible)  # the lines have it: not twice
        view.show_search("source: N2CALL-9", old)
        view._set_search("source: N2CALL")
        view._research()
        self.assertFalse(view.saved_box.visible)  # another search: the note goes
        view.show_search("source: K9XYZ", ("K9XYZ>APRS,TCPIP*:>hi", 100.0, True))
        self.assertEqual(self.texts(view), [])
        self.assertEqual(view.saved_line.value, "[IS] K9XYZ>APRS,TCPIP*:>hi")  # nothing else: still this one

    def test_not_understood(self):
        view = self.make()
        view.show_search("type: banana")
        self.assertEqual(view.search_field.error, "mon_search_bad")
        self.assertEqual(self.texts(view), [])


if __name__ == "__main__":
    unittest.main()
