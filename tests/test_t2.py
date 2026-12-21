"""#115: a node's burst of frames is not cut by our acknowledgement (T2), and the TNC's channel access settings."""

import asyncio
import unittest
from unittest import mock

from aprs_kiss_core import ax25, session
from aprs_kiss_core.ax25 import CMD_PERSISTENCE, CMD_SLOTTIME, CMD_TXDELAY, PF, S_RR, U_SABM, Address, Frame
from aprs_kiss_core.config import Config
from aprs_kiss_core.connection import KissConnection, TncSettings

ME, NODE = Address.parse("OK1SIM"), Address.parse("N0CALL-7")


def i_frame(ns: int, nr: int, info: bytes, poll: bool = False) -> Frame:
    return Frame(ME, NODE, [], info, (nr << 5) | (ns << 1) | (PF if poll else 0), 0xF0, True)


class BurstTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        patches = [mock.patch.object(session, "T2", 0.05), mock.patch.object(session, "AIR_BAUD", 1e9),
                   mock.patch.object(session, "T1", 5.0)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.sent: list[Frame] = []

        async def send(raw: bytes) -> None:
            self.sent.append(ax25.Frame.decode(raw))

        self.s = session.Session(ME, NODE, [], send, lambda _t: None, lambda _s, _r: None)
        self.addCleanup(self.s.close)
        self.s.handle(Frame(ME, NODE, [], b"", U_SABM | PF, None, True))  # the node connects to us
        await asyncio.sleep(0)
        self.sent.clear()

    async def burst(self, frames: int, gap: float) -> None:
        for n in range(frames):
            self.s.handle(i_frame(n, 0, b"x" * 200))
            await asyncio.sleep(gap)

    async def test_one_acknowledgement_after_the_whole_burst(self):
        # frames 30 ms apart, T2 50 ms: the old T2 (started by the first frame only) answered in the middle
        await self.burst(4, 0.03)
        self.assertEqual(self.sent, [])
        await asyncio.sleep(0.1)
        self.assertEqual([(f.kind, f.nr) for f in self.sent], [("RR", 4)])

    async def test_our_text_waits_for_the_end_of_the_burst_and_carries_the_acknowledgement(self):
        self.s.handle(i_frame(0, 0, b"first"))
        self.s.send_text("hello\r")
        await asyncio.sleep(0.03)
        self.s.handle(i_frame(1, 0, b"second"))
        await asyncio.sleep(0.02)
        self.assertEqual(self.sent, [])  # nothing in the middle of the node's frames
        await asyncio.sleep(0.1)
        self.assertEqual([(f.kind, f.nr, f.info) for f in self.sent], [("I", 2, b"hello\r")])  # no extra RR

    async def test_a_poll_is_answered_at_once(self):
        self.s.handle(i_frame(0, 0, b"answer me", poll=True))
        await asyncio.sleep(0)
        self.assertEqual([(f.kind, f.poll_final) for f in self.sent], [("RR", True)])

    async def test_a_poll_answered_cancels_the_pending_acknowledgement(self):
        # #115: the node polls (RR with P) while our T2 still runs: one RR with F, not another one after T2
        self.s.handle(i_frame(0, 0, b"data"))
        await asyncio.sleep(0.01)
        self.s.handle(Frame(ME, NODE, [], b"", S_RR | PF, None, True))
        await asyncio.sleep(0.15)
        self.assertEqual([(f.kind, f.nr, f.poll_final) for f in self.sent], [("RR", 1, True)])

    async def test_a_repeated_frame_with_a_poll_cancels_it_too(self):
        self.s.handle(i_frame(0, 0, b"first"))
        self.s.handle(i_frame(1, 0, b"second"))
        await asyncio.sleep(0.01)
        self.s.handle(i_frame(1, 0, b"second", poll=True))  # sent again after the node's FRACK, with P
        await asyncio.sleep(0.15)
        self.assertEqual([(f.kind, f.nr, f.poll_final) for f in self.sent], [("REJ", 2, True)])  # REJ carries the acknowledgement; no RR after it

    async def test_the_set_t2(self):
        self.s.t2 = 0.15
        self.s.handle(i_frame(0, 0, b"x"))
        await asyncio.sleep(0.1)
        self.assertEqual(self.sent, [])
        await asyncio.sleep(0.1)
        self.assertEqual([f.kind for f in self.sent], ["RR"])


class AutomaticT2Test(unittest.IsolatedAsyncioTestCase):
    async def test_long_enough_for_another_frame_at_1200_bd(self):
        s = session.Session(ME, NODE, [], None, lambda _t: None, lambda _s, _r: None)
        self.assertAlmostEqual(s.t2_seconds(0), session.T2 + 20 * 8 / 1200)
        self.assertAlmostEqual(s.t2_seconds(150), session.T2 + 170 * 8 / 1200)
        self.assertAlmostEqual(s.t2_seconds(236), session.T2 + 256 * 8 / 1200)  # 2.7 s with T2 at 1 s
        self.assertEqual(s.t2_seconds(2000), session.T2_AUTO_MAX)
        s.t2 = 2.5
        self.assertEqual(s.t2_seconds(10), 2.5)


class ChannelAccessTest(unittest.IsolatedAsyncioTestCase):
    async def test_parameters_sent_to_the_tnc(self):
        conn = KissConnection(TncSettings(kind="tcp", txdelay_ms=400, persistence=63, slottime_ms=100),
                              lambda _f: None, lambda *_a: None)
        written: list[bytes] = []

        async def write(data: bytes) -> None:
            written.append(data)

        conn._write = write
        await conn._send_parameters()
        self.assertEqual(written, [ax25.kiss_frame(bytes((40,)), CMD_TXDELAY),
                                   ax25.kiss_frame(bytes((63,)), CMD_PERSISTENCE),
                                   ax25.kiss_frame(bytes((10,)), CMD_SLOTTIME)])

    def test_config_limits(self):
        c = Config.from_dict({"kiss_persistence": "300", "kiss_slottime_ms": "-5", "ax25_t2_ms": "abc"}).validate()
        self.assertEqual((c.kiss_persistence, c.kiss_slottime_ms, c.ax25_t2_ms), (255, 0, 0))
        c = Config.from_dict({"kiss_persistence": "63", "kiss_slottime_ms": "100", "ax25_t2_ms": "2500"}).validate()
        self.assertEqual((c.kiss_persistence, c.kiss_slottime_ms, c.ax25_t2_ms), (63, 100, 2500))


if __name__ == "__main__":
    unittest.main()
