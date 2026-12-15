import asyncio
import importlib.util
import pathlib
import tempfile
import unittest
from unittest import mock

from aprs_kiss_core import history, queries, watch
from aprs_kiss_core.config import Config
from aprs_kiss_core.engine import Engine
from aprs_kiss_core.parser import parse


class QueryTextTest(unittest.TestCase):
    def test_general(self):
        self.assertEqual(queries.general("?APRS?"), ("?APRS?", None))
        self.assertEqual(queries.general("?igate?"), ("?IGATE?", None))
        q, fp = queries.general("?APRS? 49.7,13.1,10")
        self.assertEqual(q, "?APRS?")
        self.assertAlmostEqual(fp[2], 16.09, places=1)  # miles → km
        self.assertIsNone(queries.general("hello"))

    def test_directed(self):
        self.assertEqual(queries.directed("?APRSP"), "position")
        self.assertEqual(queries.directed("?aprss"), "status")
        self.assertEqual(queries.directed("?APRSD"), "direct")
        self.assertEqual(queries.directed("?APRST"), "trace")
        self.assertEqual(queries.directed("?PING?"), "trace")
        self.assertIsNone(queries.directed("is ?APRSP a thing"))
        self.assertIsNone(queries.directed("hello"))

    def test_standard(self):
        # exactly the directed queries of APRS 1.2 ch. 15 (?APRSH takes a callsign: a row of its own)
        self.assertEqual([q for q, _key in queries.STANDARD], ["?APRSP", "?APRSS", "?APRSD", "?APRST", "?APRSO", "?APRSM"])
        self.assertEqual(queries.heard_call(" n0call-9 "), "?APRSH N0CALL-9")
        self.assertEqual(queries.padded("?APRSH N0QBF"), "?APRSH N0QBF    ")  # padded to nine characters
        self.assertEqual(queries.padded("?APRSH N0CALL-15"), "?APRSH N0CALL-15")
        self.assertEqual(queries.padded("hello N0QBF"), "hello N0QBF")
        from aprs_kiss_app.i18n import TEXTS  # every language has a line for every query
        keys = [key for _q, key in queries.STANDARD] + ["q_all", "q_all_title", "q_all_hint", "q_hc", "q_send",
                                                         "q_asked_code", "q_wx"]
        for lang, texts in TEXTS.items():
            self.assertEqual([k for k in keys if not texts.get(k)], [], lang)

    def test_footprint(self):
        self.assertTrue(queries.inside(None, None))
        self.assertTrue(queries.inside((49.7, 13.1, 10.0), (49.72, 13.12)))
        self.assertFalse(queries.inside((50.1, 14.4, 10.0), (49.7, 13.1)))
        self.assertFalse(queries.inside((49.7, 13.1, 10.0), None))

    def test_directs(self):
        heard = {
            "N0CALL-1": {"call": "N0CALL-1", "last_rf": 1000, "path": ["WIDE1-1", "WIDE2-1"]},
            "N0CALL-2": {"call": "N0CALL-2", "last_rf": 1100, "path": ["DIGI*", "WIDE2-1"]},  # via a digipeater
            "N0CALL-3": {"call": "N0CALL-3", "last_is": 1100, "path": ["TCPIP"]},  # internet only
            "N0CALL-4": {"call": "N0CALL-4", "last_rf": 1200, "path": []},
            "N0CALL-5": {"call": "N0CALL-5", "last_rf": 1200, "path": [], "gated_by": "N0CALL-9"},
        }
        self.assertEqual(queries.directs(heard, 1300), "Directs= N0CALL-4 N0CALL-1")
        self.assertEqual(queries.directs(heard, 1000 + queries.DIRECT_SECONDS + 101), "Directs= N0CALL-4")

    def test_limiter(self):
        lim = queries.Limiter()
        self.assertTrue(lim.allow("N0CALL", "position", 0))
        self.assertFalse(lim.allow("n0call", "position", 10))  # the same question again
        self.assertTrue(lim.allow("N0CALL", "status", 10))
        self.assertTrue(lim.allow("N0CALL", "position", queries.PER_ASKER_SECONDS + 1))
        for i in range(10):
            lim.allow(f"N{i}CALL", "position", 400)
        self.assertFalse(lim.allow("N9XYZ", "position", 401))  # enough answers in ten minutes


class HistoryTest(unittest.TestCase):
    def test_parse_t(self):
        self.assertEqual(history.parse_t("T#005,199,000,255,073,123,01101001"),
                         ([199.0, 0.0, 255.0, 73.0, 123.0], "01101001"))
        self.assertEqual(history.parse_t("T#MIC,12.5,,3"), ([12.5, None, 3.0, None, None], ""))
        self.assertIsNone(history.parse_t("T#001,a,b"))
        self.assertIsNone(history.parse_t("hello"))

    def test_weather_points(self):
        entry = {}
        history.note_weather(entry, {"temperature": 5.0, "pressure": 1013.0}, 1000)
        history.note_weather(entry, {"temperature": 6.0, "pressure": 1012.0}, 1060)  # too soon: replaces
        self.assertEqual(len(entry["wx_hist"]), 1)
        history.note_weather(entry, {"temperature": 7.0, "pressure": 1011.0}, 1000 + history.MIN_GAP + 1)
        series = history.weather_series(entry, 2000)
        self.assertEqual([v for _t, v in series["temperature"]], [6.0, 7.0])
        self.assertNotIn("humidity", series)
        self.assertEqual(history.weather_series(entry, 1000 + history.KEEP_SECONDS + 100), {})

    def test_telemetry_named(self):
        entry = {}
        history.note_definition(entry, {"tPARM": ["Battery", "Temp"], "tUNIT": ["V", "C"],
                                        "tEQNS": [[0, 0.1, 0], [0, 1, -50]]})
        for i, (a, b) in enumerate([(120, 70), (125, 72), (130, 75)]):
            history.note_telemetry(entry, [a, b, 0, 0, 0], "00000000", 1000 + i * 600)
        chans = history.telemetry_series(entry, 3000)
        self.assertEqual([c["name"] for c in chans], ["Battery", "Temp"])  # unnamed, flat channels left out
        self.assertEqual(chans[0]["unit"], "V")
        self.assertAlmostEqual(chans[0]["points"][-1][1], 13.0)
        self.assertEqual(chans[1]["points"][0][1], 20)


class WatchTest(unittest.TestCase):
    def test_calls(self):
        chosen = watch.calls("N0CALL, n1call-9")
        self.assertTrue(watch.watched("N0CALL-7", chosen))  # no SSID: all of them
        self.assertTrue(watch.watched("N1CALL-9", chosen))
        self.assertFalse(watch.watched("N1CALL-7", chosen))

    def test_alerts(self):
        w = watch.Watch()
        here = (49.7, 13.1)
        e = {"call": "N0CALL-9", "latitude": 49.75, "longitude": 13.1, "last_rf": 100, "path": []}
        kinds = lambda found: [a["kind"] for a in found]  # noqa: E731
        opts = {"on_air": True, "near_km": 10, "direct": True}
        self.assertEqual(kinds(w.check(e, "rf", None, 100, here, **opts)), ["on_air", "near", "direct"])
        self.assertEqual(w.check(e, "rf", 100, 200, here, **opts), [])  # nothing new
        e["latitude"] = 50.0  # some 33 km away: "near" may come again later
        self.assertEqual(w.check(e, "is", 200, 300, here, **opts), [])
        e["latitude"] = 49.71
        self.assertEqual(kinds(w.check(e, "is", 300, 400, here, **opts)), ["near"])
        self.assertEqual(kinds(w.check(e, "rf", 400, 400 + watch.QUIET_SECONDS + 1, here, **opts)),
                         ["on_air", "direct"])


class StationHistoryTest(unittest.TestCase):
    def test_frames_fill_history(self):
        from aprs_kiss_core.station import Station, StationConfig

        async def send(_raw):
            pass

        st = Station(StationConfig("OK1SIM-7"), send, parse, lambda p: None, lambda m: None, lambda: None, lambda: 1)
        seen = []
        st.on_heard = lambda entry, via, previous: seen.append((entry["call"], via, previous))
        st.handle_is_packet({**parse("N0CALL>APRS:T#001,120,070,0,0,0,00000000"), "raw": "x"})
        st.handle_is_packet({**parse("N0CALL>APRS::N0CALL   :PARM.Battery,Temp"), "raw": "y"})
        wx = "N0CALL-2>APRS:@092345z4903.50N/07201.75W_220/004g005t077r000p000P000h50b09900"
        st.handle_is_packet({**parse(wx), "raw": wx})
        self.assertEqual(st.heard["N0CALL"]["tel_hist"][0][1:3], [120.0, 70.0])
        self.assertEqual(st.heard["N0CALL"]["tel_def"]["parm"][:2], ["Battery", "Temp"])
        self.assertAlmostEqual(st.heard["N0CALL-2"]["wx_hist"][0][1], 25.0)
        self.assertEqual(seen[0], ("N0CALL", "is", None))
        asyncio.run(st.close())


class EngineQueryTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = Engine(Config(callsign="OK1SIM-7", latitude=49.7, longitude=13.1, comment="hi").validate(),
                             pathlib.Path(self.tmp.name))
        self.sent, self.positions, self.infos, self.events = [], [], [], []

        async def send_message(to, text, want_ack=True, via="both"):
            self.sent.append((to, text, via, want_ack))

        async def own_position(lat, lon, comment=None, to_is=None, rf=True):
            self.positions.append((rf, to_is))

        async def send_info(info, rf=True, to_is=True, dest=None):
            self.infos.append((info, rf, to_is))

        self.engine.station.send_message = send_message
        self.engine.station.send_info = send_info
        self.engine._send_own_position = own_position
        self.engine.station.tx_enabled = True
        self.engine.add_listener(lambda kind, data: self.events.append((kind, data)))

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def message(self, text, via="radio", sender="N0CALL-5"):
        self.engine._on_message({"from": sender, "text": text, "received_at": 1000.0, "via": via,
                                 "path": ["N0DIGI*", "WIDE2-1"], "raw": f"{sender}>APRS,N0DIGI*,WIDE2-1::OK1SIM-7 :{text}"})

    async def settle(self):
        for _ in range(5):
            await asyncio.sleep(0)

    async def test_directed_answers(self):
        self.message("?APRSP")
        await self.settle()
        self.assertEqual(self.positions, [(True, False)])  # by radio, as it came
        self.message("?APRSP")
        await self.settle()
        self.assertEqual(len(self.positions), 1)  # asked again at once: not answered again
        self.message("?APRSS", via="internet")
        await self.settle()
        self.assertEqual(self.infos[-1], (">hi", False, True))  # over the internet, as it came
        self.message("?APRST")
        await self.settle()
        self.assertEqual(self.sent[-1], ("N0CALL-5", "N0CALL-5>APRS,N0DIGI*,WIDE2-1", "radio", False))
        self.message("?APRSD")
        await self.settle()
        self.assertTrue(self.sent[-1][1].startswith("Directs="))
        self.assertEqual(list(self.engine.messages), [])  # questions for the station, not for the inbox
        self.assertIn(("query", {"from": "N0CALL-5", "query": "position"}), self.events)

    async def test_not_answered(self):
        self.engine.station.tx_enabled = False
        self.message("?APRSP")
        await self.settle()
        self.assertEqual(self.positions, [])  # no transmitting: no answer by radio
        self.engine.config.answer_queries = False
        self.message("?APRSP")
        self.assertEqual(len(self.engine.messages), 1)  # answering off: an ordinary message

    async def test_general(self):
        with mock.patch("aprs_kiss_core.engine.random.uniform", return_value=0):
            self.engine._on_packet({"from": "N0CALL", "format": "unknown", "text": "?APRS?", "raw": "N0CALL>APRS:?APRS?"})
            await self.settle()
            self.assertEqual(self.positions, [(True, False)])
            self.assertEqual(self.infos, [(">hi", True, False)])  # position and status (APRS 1.2 ch. 15)
            self.engine._on_packet({"from": "N0CALL", "format": "unknown", "text": "?APRS? 50.1,14.4,5",
                                    "raw": "x"})  # another footprint, and too soon anyway
            await self.settle()
            self.assertEqual(len(self.positions), 1)
            self.engine._on_packet({"from": "N0CALL", "format": "unknown", "text": "?IGATE?", "raw": "y"})
            await self.settle()
            self.assertEqual(len(self.infos), 1)  # no iGate here: ?IGATE? not answered

    async def test_version(self):
        from aprs_kiss_core.config import VERSION_LABEL
        self.message("?APRSV")
        await self.settle()
        self.assertEqual(self.sent[-1], ("N0CALL-5", f"APRS & Packet {VERSION_LABEL} (aprs-kiss)", "radio", False))
        self.message("?APRSV", via="internet", sender="N1CALL")
        await self.settle()
        self.assertEqual(self.sent[-1][0], "N1CALL")
        self.assertEqual(self.sent[-1][2], "internet")
        self.assertEqual(list(self.engine.messages), [])

    async def test_weather_query(self):
        with mock.patch("aprs_kiss_core.engine.random.uniform", return_value=0):
            wx_query = {"from": "N0CALL", "format": "unknown", "text": "?WX?", "raw": "N0CALL>APRS:?WX?"}
            self.engine._on_packet(wx_query)
            await self.settle()
            self.assertEqual(self.infos, [])  # no weather station of ours: not answered
            with tempfile.TemporaryDirectory() as d:
                path = pathlib.Path(d) / "WXNOW.TXT"
                path.write_text("Dec 11 2026 19:30\n272/010g015t045r000p000P000h85b10132\n")
                self.engine.objects.put("MYWX", 49.7, 13.1, "/_", "home", wx_file=str(path))
                self.engine.objects.put("OTHER", 49.8, 13.2, "/r", "a repeater")
                self.engine.query_limiter = __import__("aprs_kiss_core.queries", fromlist=["Limiter"]).Limiter()
                self.engine._on_packet(wx_query)
                await self.settle()
            self.assertEqual(len(self.infos), 1)  # the weather station only, by radio only
            info, rf, to_is = self.infos[0]
            self.assertTrue(info.startswith(";MYWX     *"), info)
            self.assertIn("_272/010g015t045", info)
            self.assertEqual((rf, to_is), (True, False))

    async def test_send_query(self):
        await self.engine.send_query("?WX?")  # weather stations around
        await self.engine.send_query("?APRS?")
        self.assertEqual(self.infos, [("?WX?", True, False), ("?APRS?", True, False)])
        with self.assertRaises(ValueError):
            await self.engine.send_query("?APRS?")  # once in five minutes
        with self.assertRaises(ValueError):
            await self.engine.send_query("?FOO?")

    async def test_station_alert(self):
        conf = self.engine.config
        conf.tracked_callsigns, conf.watch_on_air, conf.watch_near_km = "N0CALL", True, 10
        line = "N0CALL-9>APRS:!4943.00N/01306.00E>"
        self.engine.station.handle_is_packet({**parse(line), "raw": line})
        alerts = [d for k, d in self.events if k == "station_alert"]
        self.assertEqual([a["kind"] for a in alerts], ["on_air", "near"])
        self.assertEqual(alerts[0]["call"], "N0CALL-9")
        line = "N1CALL>APRS:!4943.00N/01306.00E>"
        self.engine.station.handle_is_packet({**parse(line), "raw": line})
        self.assertEqual(len([1 for k, _d in self.events if k == "station_alert"]), 2)  # not tracked


if __name__ == "__main__":
    unittest.main()


class ChaseExpiryTest(unittest.TestCase):
    def test_chase_expires(self):
        from aprs_kiss_core import ota
        s = ota.State()
        ota.follow(s, "Now chasing N0CALL-7 FM18hw. aprsota.org/N0CALL/ops/2", 1000, "OK1SIM-7")
        self.assertEqual(s.chasing, "N0CALL-7")
        self.assertFalse(s.expire(2000))
        s.op_end["N0CALL"] = 3000  # the op ends then
        self.assertFalse(s.expire(2999))
        self.assertTrue(s.expire(3001))
        self.assertEqual(s.chasing, "")
        ota.follow(s, "Now chasing N0CALL-7 FM18hw.", 10000, "OK1SIM-7")  # its end not known now
        self.assertFalse(s.expire(10000 + ota.MAX_OP_MINUTES * 60 - 1))
        self.assertTrue(s.expire(10000 + ota.MAX_OP_MINUTES * 60 + 1))
        old = ota.State.from_dict({"chasing": "N0CALL-7"}, 5000)  # saved without the time: two hours from now
        self.assertEqual(old.chasing_since, 5000)


class PacketRouteTest(unittest.TestCase):
    def test_route(self):
        from aprs_kiss_core import pktroute
        heard = {"N0DIG-1": {"latitude": 49.8, "longitude": 13.3}, "N0IG-10": {"latitude": 49.9, "longitude": 13.5}}
        here = (49.7, 13.1)
        rf = {"call": "N0CALL-9", "latitude": 50.0, "longitude": 13.0, "last_rf": 1,
              "path": ["N0DIG-1*", "WIDE1*", "N1DIG*", "WIDE2-1"]}
        hops = pktroute.route(rf, heard, here, "OK1SIM-7")
        self.assertEqual([(h["call"], h["kind"]) for h in hops],
                         [("N0CALL-9", "station"), ("N0DIG-1", "digi"), ("N1DIG", "digi"), ("OK1SIM-7", "me")])
        self.assertIsNone(hops[2]["lat"])  # a digipeater whose position is not known: named, not drawn
        isonly = {"call": "N0CALL-9", "latitude": 50.0, "longitude": 13.0, "last_is": 1,
                  "path": ["N0DIG-1*", "WIDE2-1", "qAR", "N0IG-10"]}
        self.assertEqual([h["kind"] for h in pktroute.route(isonly, heard, here, "OK1SIM-7")],
                         ["station", "digi", "igate"])
        direct = {**isonly, "path": ["TCPIP*", "qAC", "T2TEST"]}
        self.assertEqual(pktroute.route(direct, heard, here, "OK1SIM-7"), [])
        self.assertFalse(pktroute.is_call("WIDE2-1"))
        self.assertFalse(pktroute.is_call("qAR"))
        self.assertTrue(pktroute.is_call("OK0DIG-1*"))


class QueryOnceTest(unittest.IsolatedAsyncioTestCase):
    """A query of ours goes once, without a message number; an ordinary message keeps its number and retries."""

    async def test_query_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = Engine(Config(callsign="OK1SIM-7").validate(), pathlib.Path(tmp))
            infos = []

            async def send_info(info, rf=True, to_is=True, dest=None, path=None):
                infos.append(info)

            engine.station.send_info = send_info
            for text in ("?APRSP", "?aprso", "?APRSH N0QBF", "?APRS?"):
                await engine.send_aprs_message("N1CALL-9", text)
            self.assertEqual(len(infos), 4)
            self.assertEqual(infos[1], ":N1CALL-9 :?APRSO")  # the query type in capitals
            self.assertFalse(any("{" in i for i in infos), infos)
            self.assertEqual(infos[2], ":N1CALL-9 :?APRSH N0QBF    ")  # the callsign padded to nine characters
            self.assertEqual(engine.station.outgoing, {})  # nothing waits for an ack, nothing is repeated
            await engine.send_aprs_message("N1CALL-9", "hello")
            self.assertIn("{", infos[-1])
            self.assertEqual(len(engine.station.outgoing), 1)
            for t in ("?APRSP", "?apRSh N3CALL", "?PING?", "?APRSM", "?WX?"):
                self.assertTrue(queries.is_query(t), t)
            for t in ("hello", "?", "what?APRSP", "?APRSPX", "?VER", "?CPU", "?DX", ""):
                self.assertFalse(queries.is_query(t), t)


@unittest.skipIf(importlib.util.find_spec("flet") is None, "flet is not installed")
class AdditionalQueriesDialogTest(unittest.TestCase):
    """The "Additional queries" dialog: only what the menu has not, and a tap sends one and closes it."""

    def test_dialog(self):
        import flet as ft
        from aprs_kiss_app import query_ui
        from aprs_kiss_app.i18n import TEXTS
        from aprs_kiss_app.views.base import wrapped_menu

        self.assertEqual([q for q, _key in queries.EXTRA], ["?APRST", "?APRSO", "?APRSM"])
        self.assertEqual([q for _key, _icon, q in query_ui.MENU], ["?APRSP", "?APRSS", "?APRSD"])
        sent, shown, popped = [], [], []

        class Engine:
            me, config = "N0CALL-7", mock.Mock(configured=True)

            async def send_aprs_message(self, to, text, via="both", path=None):
                sent.append((to, text, via, path))

        class App:
            compact, engine = False, Engine()
            page = mock.Mock(run_task=lambda fn, *a: asyncio.run(fn(*a)))

            def t(self, key, **kw):
                return TEXTS["en"][key].format(**kw)

            async def guard(self, coro):
                await coro
                return True

            def toast(self, *_a, **_k):
                pass

            def show_dialog(self, d):
                shown.append(d)

            def pop_dialog(self):
                popped.append(True)

        query_ui.open_queries(App(), "N1CALL-9", via="radio", path=["DIGI1"])
        controls = shown[0].content.controls
        tiles = [c for c in controls if isinstance(c, ft.ListTile)]
        self.assertEqual([t.subtitle.value for t in tiles], ["?APRST", "?APRSO", "?APRSM", "?APRSH CALLSIGN"])
        tiles[2].on_click(None)
        self.assertEqual(sent, [("N1CALL-9", "?APRSM", "radio", ["DIGI1"])])
        self.assertEqual(popped, [True])  # closed, as the menu closes
        heard = tiles[-1]  # a tile as the others: the callsign field its title, the same arrow at its end
        self.assertEqual(heard.trailing.icon, tiles[0].trailing.icon)
        heard.title.content.value = "n3call"
        heard.on_click(None)
        self.assertEqual(sent[-1][1], "?APRSH N3CALL")
        self.assertEqual(len(popped), 2)

        items = wrapped_menu([ft.PopupMenuItem(), ft.PopupMenuItem("A long line that Flet would cut off", icon=ft.Icons.ROUTE),
                              ft.PopupMenuItem(), ft.PopupMenuItem("QRZ.com", icon=ft.Icons.PERSON_SEARCH),
                              ft.PopupMenuItem()])
        self.assertEqual(len(items), 3)  # no divider first or last; the one between stays
        self.assertIsInstance(items[0].content, ft.Row)
        self.assertIsNone(items[0].icon)
        self.assertIsNone(items[1].content)


class QueryNotAckedTest(unittest.IsolatedAsyncioTestCase):
    """A query that came with a message number is not acknowledged (APRS 1.2 ch. 15); a message is."""

    async def test_no_ack(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = Engine(Config(callsign="OK1SIM-7", answer_queries=False).validate(), pathlib.Path(tmp))
            infos = []

            async def send_info(info, rf=True, to_is=True, dest=None, path=None):
                infos.append(info)

            engine.station.send_info = send_info
            for text, no in (("?APRSP", "12"), ("hello", "13")):
                packet = parse(f"N0CALL-5>APRS,TCPIP*::OK1SIM-7 :{text}{{{no}")
                self.assertEqual(packet.get("msgNo"), no)
                engine.station.handle_is_packet(packet)
            for _ in range(5):
                await asyncio.sleep(0)
            self.assertEqual([i for i in infos if ":ack" in i], [":N0CALL-5 :ack13"])
