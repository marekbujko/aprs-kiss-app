"""Unverified stations (no passcode; nearly all CWOP weather stations): recognised by their APRS-IS path, hidden on
request."""

import importlib.util
import unittest

from aprs_kiss_core import station
from aprs_kiss_core.config import Config
from aprs_kiss_core.mapfilter import is_unverified, is_unverified_path, shown
from aprs_kiss_core.parser import parse

NOW = 1_000_000.0
CWOP_LINE = ("CW0000>APRS,TCPXX*,qAX,CWOP-4:@151705z3601.79N/08326.39W_000/004g004t036r000p019P019h89b10086L"
             "....DsWLL")


def entry(**kw):
    e = {"call": "CW0000", "count": 1, "first_heard": NOW - 3600, "last_heard": NOW - 60, "last_is": NOW - 60,
         "symbol_table": "/", "symbol": "_", "weather": {"temperature": 2.2}}
    e.update(kw)
    return e


class PathTest(unittest.TestCase):
    def test_cwop_paths(self):
        self.assertTrue(is_unverified_path(["TCPXX*", "qAX", "CWOP-4"]))  # the usual one
        self.assertTrue(is_unverified_path(["TCPXX*", "qAX", "CWOP-7"]))
        self.assertTrue(is_unverified_path(["TCPXX*", "qAX", "T2SPAIN"]))  # an unverified login, whatever the server
        self.assertTrue(is_unverified_path(["qAX", "CWOP-3"]))  # qAX alone says unverified too
        self.assertTrue(is_unverified_path(["tcpxx*", "qax", "cwop-4"]))

    def test_ham_paths(self):
        self.assertFalse(is_unverified_path(["TCPIP*", "qAC", "T2TEXAS"]))  # a ham's weather station by internet
        self.assertFalse(is_unverified_path(["TCPIP*", "qAC", "CWOP-2"]))  # a ham's, sent to CWOP with a passcode
        self.assertFalse(is_unverified_path(["WIDE1-1", "WIDE2-1", "qAR", "W4ABC-10"]))  # gated from the radio
        self.assertFalse(is_unverified_path(["TCPIP"]))
        self.assertFalse(is_unverified_path([]))
        self.assertFalse(is_unverified_path(None))

    def test_callsign_alone_is_not_enough(self):
        self.assertFalse(is_unverified(entry(path=["TCPIP*", "qAC", "T2USASW"])))  # a CW… call with a ham's path


class EntryTest(unittest.TestCase):
    def test_cwop_station(self):
        self.assertTrue(is_unverified(entry(path=["TCPXX*", "qAX", "CWOP-4"])))

    def test_heard_by_radio_is_never_cwop(self):
        self.assertFalse(is_unverified(entry(path=["TCPXX*", "qAX", "CWOP-4"], last_rf=NOW - 30)))

    def test_tak_user_is_never_cwop(self):
        self.assertFalse(is_unverified({"call": "X", "tak": {"net": True}, "path": ["TCPXX*"]}))

    def test_shown(self):
        cwop = entry(path=["TCPXX*", "qAX", "CWOP-4"])
        ham = entry(call="OK1ABC-13", path=["TCPIP*", "qAC", "T2CZECH"])
        self.assertTrue(shown(cwop, set(), NOW))  # shown by default
        self.assertFalse(shown(cwop, set(), NOW, unverified=False))
        self.assertTrue(shown(ham, set(), NOW, unverified=False))  # the ham's weather station stays
        self.assertFalse(shown(ham, {"weather"}, NOW, unverified=True))  # the weather type still hides both


class StationTest(unittest.IsolatedAsyncioTestCase):
    """The packet as the engine hands it over (APRS-IS line → parse → path): the station entry knows it."""

    async def test_cwop_from_aprs_is(self):
        async def send(_raw):
            pass

        st = station.Station(station.StationConfig("OK1SIM-7"), send, parse, lambda p: None,
                             lambda m: None, lambda: None, lambda: 1)
        for line in (CWOP_LINE, "OK1ABC-13>APRS,TCPIP*,qAC,T2CZECH:!5005.00N/01425.00E_000/000g000t040"):
            packet = parse(line)
            packet["raw"] = line
            packet["path"] = line.partition(":")[0].split(",")[1:]
            st.handle_is_packet(packet)
        self.assertTrue(is_unverified(st.heard["CW0000"]))
        self.assertFalse(is_unverified(st.heard["OK1ABC-13"]))
        await st.close()


class ConfigTest(unittest.TestCase):
    def test_default_off(self):
        self.assertFalse(Config().hide_unverified)

    def test_kept(self):
        conf = Config.from_dict({**Config().to_dict(), "hide_unverified": True})
        self.assertTrue(conf.validate().hide_unverified)
        self.assertTrue(Config.from_dict(conf.to_dict()).hide_unverified)


@unittest.skipIf(importlib.util.find_spec("flet") is None, "needs Flet")
class FilterTest(unittest.TestCase):
    """The filter shared by the map and the station list."""

    def test_passes(self):
        from aprs_kiss_app.views.stationfilter import hidden_names, passes
        conf = Config()
        cwop = entry(path=["TCPXX*", "qAX", "CWOP-4"])
        self.assertTrue(passes(cwop, conf, NOW, None))
        conf.hide_unverified = True
        self.assertFalse(passes(cwop, conf, NOW, None))
        self.assertTrue(passes(entry(call="OK1ABC-13", path=["TCPIP*", "qAC", "T2CZECH"]), conf, NOW, None))
        self.assertIn("unverified", hidden_names(lambda key, **_kw: "unverified" if key == "hide_unverified_short"
                                                 else key, conf))


class TextsTest(unittest.TestCase):
    def test_every_language(self):
        import pathlib
        import re
        root = pathlib.Path(__file__).resolve().parent.parent / "src" / "aprs_kiss_app"
        files = [root / "i18n.py", *sorted((root / "lang").glob("*.py"))]
        for path in files:
            if path.name == "__init__.py":
                continue
            text = path.read_text(encoding="utf-8")
            want = 2 if path.name == "i18n.py" else 1  # i18n.py: English and Czech
            for key in ("hide_unverified", "hide_unverified_short", "hide_unverified_hint"):
                self.assertEqual(len(re.findall(rf"[\"']{key}[\"']:", text)), want, f"{path.name}: {key}")


if __name__ == "__main__":
    unittest.main()
