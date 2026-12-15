"""The engine against the simulated TNC: receive, messages with ack, a BBS session, saved state."""

import argparse
import asyncio
import pathlib
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core.config import Config, load_config, load_state, save_config  # noqa: E402
from aprs_kiss_core.engine import Engine, TransmitRefused  # noqa: E402

from tests.fake_tnc import FakeTnc  # noqa: E402

MYCALL = "OK1SIM-7"


async def wait_for(check, timeout=15.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if check():
            return True
        await asyncio.sleep(0.05)
    return False


class EngineTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = pathlib.Path(self.tmp.name)
        self.tnc = FakeTnc(argparse.Namespace(port=0, mycall=MYCALL, bbs="OK0BBS", interval=0.1, message_every=3))
        self.server = await asyncio.start_server(self.tnc.client, "127.0.0.1", 0)
        port = self.server.sockets[0].getsockname()[1]
        self.beacons = asyncio.create_task(self.tnc.beacons())
        conf = Config(callsign=MYCALL, host="127.0.0.1", port=port, latitude=49.7, longitude=13.4).validate()
        self.engine = Engine(conf, self.folder)
        self.events: list[tuple[str, dict]] = []
        self.engine.add_listener(lambda kind, data: self.events.append((kind, data)))
        await self.engine.start()
        self.assertTrue(await wait_for(lambda: self.engine.connection.connected))

    async def asyncTearDown(self):
        await self.engine.stop()
        self.beacons.cancel()
        self.server.close()
        self.tmp.cleanup()

    def kinds(self):
        return [k for k, _ in self.events]

    async def test_stations_heard_come_back_after_a_restart(self):
        self.assertTrue(await wait_for(lambda: "OK1ABC-9" in self.engine.station.heard))
        await self.engine.stop()  # saves them (heard.json)
        again = Engine(self.engine.config, self.folder)
        await again.start()
        try:
            self.assertIn("OK1ABC-9", again.station.heard)  # before anything is heard again
        finally:
            await again.stop()
        await self.engine.start()  # for the tear-down

    async def test_receives_stations_and_messages(self):
        self.assertTrue(await wait_for(lambda: "OK1ABC-9" in self.engine.station.heard
                                       and any(m["direction"] == "in" for m in self.engine.messages)))
        heard = self.engine.station.heard["OK1ABC-9"]
        self.assertAlmostEqual(heard["latitude"], 49.752, places=2)
        self.assertIn("monitor", self.kinds())
        self.assertIn("message", self.kinds())
        self.assertTrue(await wait_for(lambda: any(e["text"].startswith("Good evening") for e in self.engine.chat)))

    async def test_monitor_keeps_radio_lines_apart_from_aprs_is(self):
        self.assertTrue(await wait_for(lambda: len(self.engine.monitor_rf) >= 2))
        for i in range(600):  # a busy APRS-IS feed must not push the radio frames out
            self.engine._on_is_line(f"OK{i}XYZ>APRS,TCPIP*,qAC,T2CZECH:>test {i}")
        self.assertTrue(all("[IS] " not in line for line in self.engine.monitor_rf))
        self.assertGreaterEqual(len(self.engine.monitor_rf), 2)
        self.assertTrue(all("[IS] " in line for line in list(self.engine.monitor)[-500:]))

    async def test_chat_shows_only_frames_meant_for_people(self):
        from aprs_kiss_core.ax25 import Address, Frame

        def ui(src, dst, text):
            return Frame(Address.parse(dst), Address.parse(src), [], text.encode()).encode()

        self.engine._on_frame(ui("OK0BAD-2", "DX", "DX de OK0BAD-2>144800.0  OK0DBF-1  077 dg frm OK0BAD-2  204km"))
        self.engine._on_frame(ui("OK0BAD-2", "ID", "OK0BAD-2/R WIDE1-1"))
        self.engine._on_frame(ui("OK1AAA", "QST", "net tonight at 20:00"))
        self.engine._on_frame(ui("OK1BBB", MYCALL, "hi, are you there?"))
        texts = [e["text"] for e in self.engine.chat]
        self.assertIn("net tonight at 20:00", texts)
        self.assertIn("hi, are you there?", texts)
        self.assertFalse(any("DX de" in t or "/R WIDE" in t for t in texts))
        self.assertTrue(any("DX de" in line for line in self.engine.monitor))

    async def test_chat_parts(self):
        from aprs_kiss_core.engine import chat_parts
        self.assertEqual(chat_parts("  hello  "), ["hello"])
        self.assertEqual(chat_parts("?anyone there"), [" ?anyone there"])  # not mistaken for APRS
        self.assertEqual(chat_parts(":-)"), [" :-)"])
        long = ("slyšíš mě dobře? " * 40).strip()
        parts = chat_parts(long)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p.encode("utf-8")) <= 256 for p in parts))
        self.assertEqual(" ".join(parts).split(), long.split())  # nothing lost, split between words
        self.assertEqual(chat_parts(""), [])

    async def test_transmit_is_off_by_default(self):
        self.assertFalse(self.engine.tx_enabled)
        with self.assertRaises(TransmitRefused):
            await self.engine.send_aprs_message("OK1ABC-9", "hello")

    async def test_mic_e_beacon(self):
        """Mic-E: the position in the destination address, read back by the parser; EMERGENCY too."""
        import aprslib

        self.engine.set_tx(True)
        sent = []
        real = self.engine.station._send_frame

        async def keep(raw):
            sent.append(raw)
            await real(raw)
        self.engine.station._send_frame = keep
        self.engine.config.mic_e = True
        self.engine.config.mic_e_status = "emergency"
        self.assertTrue(await self.engine.beacon())
        from aprs_kiss_core.ax25 import Frame
        frame = Frame.decode(sent[-1])
        p = aprslib.parse(frame.tnc2())
        self.assertEqual(p["format"], "mic-e")
        self.assertIn("Emergency", p["mtype"])
        self.assertAlmostEqual(p["latitude"], 49.7, places=3)
        self.assertAlmostEqual(p["longitude"], 13.4, places=3)

    async def _capture(self):
        self.engine.set_tx(True)
        sent = []
        real = self.engine.station._send_frame

        async def keep(raw):
            sent.append(raw)
            await real(raw)
        self.engine.station._send_frame = keep
        return sent

    async def test_compressed_beacon(self):
        """Compressed: shorter and more exact, read back by the parser; a less exact position goes plain (compressed
        has no ambiguity), Mic-E wins over it."""
        import aprslib
        from aprs_kiss_core.ax25 import Frame

        sent = await self._capture()
        conf = self.engine.config
        conf.latitude, conf.longitude, conf.compressed = 49.76863, 13.41237, True
        self.assertTrue(await self.engine.beacon())
        p = aprslib.parse(Frame.decode(sent[-1]).tnc2())
        self.assertEqual(p["format"], "compressed")
        self.assertAlmostEqual(p["latitude"], 49.76863, places=4)
        self.assertAlmostEqual(p["longitude"], 13.41237, places=4)
        conf.position_ambiguity = 2
        self.assertTrue(await self.engine.beacon())
        self.assertEqual(aprslib.parse(Frame.decode(sent[-1]).tnc2())["format"], "uncompressed")
        conf.position_ambiguity, conf.mic_e = 0, True
        self.assertTrue(await self.engine.beacon())
        self.assertEqual(aprslib.parse(Frame.decode(sent[-1]).tnc2())["format"], "mic-e")

    async def test_messages_without_numbers(self):
        """Settings › Messaging: messages without a number go once, nobody is waited for."""
        from aprs_kiss_core.ax25 import Frame

        sent = await self._capture()
        self.engine.config.message_ids = False
        result = await self.engine.send_aprs_message("N0CALL-9", "hello", via="radio")
        info = Frame.decode(sent[-1]).info.decode()
        self.assertTrue(info.startswith(":N0CALL-9 :hello"), info)
        self.assertNotIn("{", info)
        self.assertEqual(result["state"], "sent")
        self.engine.config.message_ids = True
        await self.engine.send_aprs_message("N0CALL-9", "again", via="radio")
        self.assertIn("{", Frame.decode(sent[-1]).info.decode())

    async def test_private_beacon(self):
        """Privacy: the position less exact (spaces for the hidden digits), plain and Mic-E; EMERGENCY exact."""
        import aprslib
        from aprs_kiss_core.ax25 import Frame

        sent = await self._capture()
        self.engine.config.latitude, self.engine.config.longitude = 49.7686, 13.4123
        self.engine.config.position_ambiguity = 2
        self.assertTrue(await self.engine.beacon())
        frame = Frame.decode(sent[-1])
        self.assertIn("4946.  N", frame.info.decode())
        self.assertEqual(aprslib.parse(frame.tnc2())["posambiguity"], 2)
        self.engine.config.mic_e = True
        self.assertTrue(await self.engine.beacon())
        p = aprslib.parse(Frame.decode(sent[-1]).tnc2())
        self.assertEqual(p["posambiguity"], 2)
        self.assertAlmostEqual(p["latitude"], 49.775, places=3)
        self.engine.config.mic_e_status = "emergency"
        self.assertTrue(await self.engine.beacon())
        p = aprslib.parse(Frame.decode(sent[-1]).tnc2())
        self.assertEqual(p.get("posambiguity", 0), 0)
        self.assertAlmostEqual(p["latitude"], 49.7686, places=3)

    async def test_bulletins(self):
        """Ours goes out and repeats; one heard lands on the board, a repeat of it is not new."""
        from aprs_kiss_core.ax25 import Frame

        sent = await self._capture()
        entry = await self.engine.send_bulletin("1", "", "Net tonight 20:00 on 145.500", via="radio", hours=4)
        self.assertEqual(Frame.decode(sent[-1]).info.decode(), ":BLN1     :Net tonight 20:00 on 145.500")
        self.assertEqual(entry["sent"], 1)
        self.assertEqual(await self.engine.bulletin_tick(time.time() + 30), 0)
        self.assertEqual(await self.engine.bulletin_tick(time.time() + 61), 1)
        self.engine.stop_bulletin("BLN1")
        self.assertEqual(self.engine.board.mine, [])
        with self.assertRaises(ValueError):
            await self.engine.send_bulletin("A", "WX", "group needs a digit")
        packet = {"from": "OK1ABC-9", "format": "announcement", "aid": "B", "identifier": "",
                  "message_text": "Hamfest on Saturday", "received_at": time.time()}
        self.engine._bulletin_in(packet, "radio")
        self.engine._bulletin_in(packet, "radio")
        shown = self.engine.bulletins_shown()
        self.assertEqual([(e["addressee"], e["count"]) for e in shown], [("BLNB", 2)])
        self.assertEqual(self.engine.bulletins_unread(), 1)
        self.engine.bulletins_read()
        self.assertEqual(self.engine.bulletins_unread(), 0)
        far = {**packet, "from": "N3CALL", "message_text": "far away"}
        self.engine._bulletin_in(far, "internet")  # position unknown, not by radio: off the board
        self.assertEqual(len(self.engine.bulletins_shown()), 1)
        await self.engine.save()
        from aprs_kiss_core.config import load_state
        self.assertEqual(len(load_state(self.folder)["bulletins"]["heard"]), 2)

    async def test_weather_alerts_apart_from_the_bulletins(self):
        """The weather service's alerts go to their own screen (nws=True), the rest to Bulletins; each with its
        own unread count. With the alerts off they are ordinary bulletins."""
        now = time.time()
        self.engine.config.nws_alerts = True
        self.engine._bulletin_in({"from": "OK1ABC-9", "format": "bulletin", "bid": "1", "identifier": "",
                                  "message_text": "Net tonight", "received_at": now}, "radio")
        for to, text in (("NWS-WARN", "110400z,FLOOD,FL_C069,FL_C127{300AA"),
                         ("SKYMLB", "FLOOD WARNING REMAINS IN EFFECT{300AB")):
            self.engine._bulletin_in({"from": "MLBFLS", "format": "message", "addresse": to, "message_text": text,
                                      "received_at": now}, "radio")
        self.assertEqual([e["addressee"] for e in self.engine.bulletins_shown(nws=False)], ["BLN1"])
        self.assertEqual(sorted(e["addressee"] for e in self.engine.bulletins_shown(nws=True)), ["NWS-WARN", "SKYMLB"])
        self.assertEqual(len(self.engine.bulletins_shown()), 3)
        self.assertEqual((self.engine.bulletins_unread(False), self.engine.bulletins_unread(True)), (1, 2))
        self.engine.bulletins_read(True)  # the alerts' screen opened: the bulletin stays unread
        self.assertEqual((self.engine.bulletins_unread(False), self.engine.bulletins_unread(True)), (1, 0))
        self.engine.config.nws_alerts = False
        self.assertEqual(len(self.engine.bulletins_shown(nws=False)), 3)
        self.assertEqual(self.engine.bulletins_shown(nws=True), [])

    async def test_digipeated_frames_count_as_sent(self):
        from aprs_kiss_core.ax25 import Address, Frame

        self.engine.set_tx(True)
        sent = []
        real = self.engine.connection.send

        async def keep(raw):  # a digipeated frame goes straight to the TNC
            sent.append(raw)
            await real(raw)
        self.engine.connection.send = keep
        self.engine.config.digi_mode = "wide"
        before = self.engine.station.stats.get("sent", 0)
        frame = Frame(Address.parse("APRS"), Address.parse("OK1ABC-9"), [Address.parse("WIDE1-1")], b">digi test")
        self.engine._digipeat(frame)
        self.assertTrue(await wait_for(lambda: any(b"digi test" in raw for raw in sent)))
        self.assertTrue(await wait_for(lambda: self.engine.station.stats.get("sent", 0) >= before + 1))
        self.assertGreaterEqual(self.engine.digipeated, 1)  # the simulated TNC's own traffic may be repeated too

    async def test_who_hears_us(self):
        from aprs_kiss_core.ax25 import Address, Frame

        sent = await self._capture()
        self.assertTrue(await self.engine.beacon())
        mine = Frame.decode(sent[-1])
        info = mine.info.decode("latin-1")
        back = Frame(mine.destination, mine.source, [Address("OK0XY", 1, True), Address("WIDE2", 1, False)],
                     mine.info)
        self.engine._on_frame(back.encode())  # repeated by OK0XY-1
        self.engine._on_is_line(f"{MYCALL}>APZHAK,WIDE1-1,qAR,OK1KPL-10:{info}")  # gated by OK1KPL-10
        s = self.engine.hearing.summary()
        self.assertEqual(list(s["digis"]), ["OK0XY-1"])
        self.assertEqual(list(s["igates"]), ["OK1KPL-10"])
        self.assertIn("hearing", self.kinds())

    async def test_object_through_engine(self):
        from aprs_kiss_core.ax25 import Frame
        from aprs_kiss_core.config import load_state

        from unittest import mock

        for name, value in (("MIN_TX_GAP", 0), ("MAX_TX_PER_10_MIN", 100)):  # several frames in a row
            patch = mock.patch(f"aprs_kiss_core.station.{name}", value)
            patch.start()
            self.addCleanup(patch.stop)
        sent = await self._capture()

        def last_object():  # the newest object frame (an ack to the fake TNC's messages may come between)
            return next(i for i in (Frame.decode(r).info.decode() for r in reversed(sent)) if i.startswith(";"))
        await self.engine.send_object("OK0XYZ", 49.75, 13.37, "/r", "Plzen", mhz=145.6, tone=88.5, offset_khz=-600,
                                      via="radio", minutes=30)
        info = last_object()
        self.assertTrue(info.startswith(";OK0XYZ   *"))
        self.assertTrue(info.endswith("/01322.20Er145.600MHz T088 -060 Plzen"))
        mine = self.engine.station.heard["OK0XYZ"]  # on our own map, as others see it
        self.assertEqual(mine["object_of"], "OK1SIM-7")
        self.assertAlmostEqual(mine["latitude"], 49.75, places=3)
        self.assertEqual(await self.engine.object_tick(time.time() + 30), 0)
        self.assertEqual(await self.engine.object_tick(time.time() + 61), 1)
        await self.engine.save()
        self.assertEqual([e["name"] for e in load_state(self.folder)["objects"]], ["OK0XYZ"])
        await self.engine.switch_object("OK0XYZ", False)
        self.assertIn(";OK0XYZ   _", last_object())
        self.assertNotIn("OK0XYZ", self.engine.station.heard)  # off our map, still in our list
        self.assertEqual([e["name"] for e in self.engine.objects.live()], ["OK0XYZ"])
        await self.engine.switch_object("OK0XYZ", True)
        self.assertIn(";OK0XYZ   *", last_object())
        self.assertIn("OK0XYZ", self.engine.station.heard)
        await self.engine.delete_object("OK0XYZ")
        self.assertIn(";OK0XYZ   _", last_object())
        self.assertNotIn("OK0XYZ", self.engine.station.heard)
        self.assertEqual(self.engine.objects.live(), [])

    async def test_not_sent_changes_nothing(self):
        from aprs_kiss_core.engine import TransmitRefused

        with self.assertRaises(TransmitRefused):  # transmitting off, no internet
            await self.engine.send_object("ZAVOD", 49.7, 13.4, via="radio")
        self.assertEqual(self.engine.objects.items, [])

    async def test_telemetry(self):
        """The interval's numbers go out as T#, with PARM/UNIT/EQNS/BITS the first time; the farthest
        station heard directly counts, one heard through a digipeater does not."""
        from aprs_kiss_core.ax25 import Frame

        from unittest import mock

        patch = mock.patch("aprs_kiss_core.station.MIN_TX_GAP", 0)
        patch.start()
        self.addCleanup(patch.stop)
        sent = await self._capture()
        conf = self.engine.config
        conf.telemetry_via, conf.digi_mode = "radio", "fillin"
        self.engine.telemetry.start(self.engine._telemetry_totals())
        self.engine.digipeated += 3
        self.engine._telemetry_heard({"from": "OK1ABC", "latitude": 50.08, "longitude": 14.42, "path": ["WIDE1-1"]})
        self.engine._telemetry_heard({"from": "OK2XYZ", "latitude": 49.19, "longitude": 16.61, "path": ["OK0DIG*"]})
        self.engine._telemetry_heard({"from": "OK1OBJ", "object_name": "FAR", "latitude": 40.0, "longitude": 0.0})
        line = await self.engine.telemetry_tick()
        self.assertRegex(line, r"^T#000,\d+,3,0,0,84,10010000$")
        infos = [Frame.decode(r).info.decode() for r in sent[-5:]]
        self.assertEqual(infos[0], ":OK1SIM-7 :PARM.RxPkts,Digi,RF>IS,IS>RF,MaxKm,Digi,IGate,Inet,TX")
        self.assertTrue(infos[3].startswith(":OK1SIM-7 :BITS.11111111,"))
        self.assertEqual(infos[4], line)
        line = await self.engine.telemetry_tick()  # nothing new: no definitions, zeros, the next number
        self.assertRegex(line, r"^T#001,\d+,0,0,0,0,10010000$")
        self.assertEqual(Frame.decode(sent[-1]).info.decode(), line)
        self.assertEqual(len(sent), 6)
        conf.telemetry_via = ""
        self.assertIsNone(await self.engine.telemetry_tick())
        await self.engine.save()
        self.assertEqual(load_state(self.folder)["telemetry_seq"], 2)

    async def test_message_is_acked(self):
        self.engine.set_tx(True)
        result = await self.engine.send_aprs_message("OK1ABC-9", "hello", via="radio")
        self.assertTrue(await wait_for(lambda: self.engine.message_state(result["id"]) == "acked"))

    async def test_bbs_session(self):
        self.engine.set_tx(True)
        self.engine.connect("OK0BBS")
        self.assertTrue(await wait_for(lambda: self.engine.session_states().get("OK0BBS") == "connected"))
        self.assertTrue(await wait_for(lambda: any("Welcome" in e["text"] for e in self.engine.terminal)))
        self.engine.send_text("OK0BBS", "H\r")
        self.assertTrue(await wait_for(lambda: any("Commands:" in e["text"] for e in self.engine.terminal)))
        self.engine.disconnect("OK0BBS")
        self.assertTrue(await wait_for(lambda: not self.engine.session_states()))

    async def test_state_is_saved_and_reconfigure_keeps_history(self):
        self.assertTrue(await wait_for(lambda: any(m["direction"] == "in" for m in self.engine.messages)))
        await self.engine.save()
        self.assertTrue(load_state(self.folder)["messages"])
        before = len(self.engine.messages)
        conf = Config.from_dict({**self.engine.config.to_dict(), "comment": "new"}).validate()
        await self.engine.reconfigure(conf)
        self.assertGreaterEqual(len(self.engine.messages), before)
        self.assertEqual(self.engine.station.config.comment, "new")
        self.assertTrue(await wait_for(lambda: self.engine.connection.connected))

    async def test_transmit_stays_as_it_was_on_another_callsign(self):
        # switching profiles changes the SSID: Transmit on stays on, off stays off
        for on in (True, False):
            self.engine.set_tx(on)
            call = "OK1SIM-7" if self.engine.config.callsign != "OK1SIM-7" else "OK1SIM-15"
            conf = Config.from_dict({**self.engine.config.to_dict(), "callsign": call}).validate()
            await self.engine.reconfigure(conf)
            self.assertEqual(self.engine.tx_enabled, on)


class ConfigTest(unittest.TestCase):
    def test_round_trip_and_coercion(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            save_config(Config(callsign="ok1sim-7", path="wide1-1 wide2-1", port=8002).validate(), folder)
            conf = load_config(folder)
            self.assertEqual(conf.callsign, "OK1SIM-7")
            self.assertEqual(conf.path, "WIDE1-1,WIDE2-1")
            self.assertEqual(conf.port, 8002)
        conf = Config.from_dict({"port": "8003", "beacon_is": "true", "latitude": "", "unknown": 1})
        self.assertEqual((conf.port, conf.beacon_is, conf.latitude), (8003, True, None))

    def test_saved_bbs(self):
        conf = Config()
        self.assertEqual(conf.saved_bbs(), [])
        conf.save_bbs("ok0bbs", "ok0abc")
        conf.save_bbs("OK0NOD")
        conf.save_bbs("OK0BBS", "")  # saving again updates the path, keeps one entry
        self.assertEqual(conf.saved_bbs(), [{"call": "OK0NOD", "path": ""}, {"call": "OK0BBS", "path": ""}])
        again = Config.from_dict(conf.to_dict())
        self.assertEqual(again.saved_bbs(), conf.saved_bbs())
        again.remove_bbs("ok0nod")
        self.assertEqual([i["call"] for i in again.saved_bbs()], ["OK0BBS"])
        self.assertEqual(Config(bbs_list="not json").saved_bbs(), [])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Config(callsign="OK1SIM", symbol="x").validate()
        with self.assertRaises(ValueError):
            Config(latitude=95, longitude=0).validate()
        with self.assertRaises(ValueError):
            Config(latitude=float("nan"), longitude=0).validate()
        with self.assertRaises(ValueError):
            Config(latitude=50, longitude=float("inf")).validate()

    def test_aprsis_needs_the_licence(self):
        self.assertFalse(Config(aprsis_enabled=True).aprsis_on)
        self.assertTrue(Config(aprsis_enabled=True, licence_confirmed=True).aprsis_on)
        self.assertTrue(Config(aprsis_enabled=False, licence_confirmed=True).validate().licence_confirmed)  # kept


if __name__ == "__main__":
    unittest.main()
