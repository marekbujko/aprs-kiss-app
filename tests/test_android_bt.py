"""The Android Bluetooth (SPP) driver, against stand-ins for Android's Bluetooth classes."""

import asyncio
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_core import android_bt as bt  # noqa: E402


class Stream:
    def __init__(self, data=b""):
        self.data, self.written = data, b""

    def read(self, buf, off, length):
        chunk, self.data = self.data[:length], self.data[length:]
        buf[off:off + len(chunk)] = chunk
        return len(chunk) or -1

    def write(self, buf, off, length):
        self.written += bytes(buf[off:off + length])

    def flush(self):
        pass


class Socket:
    def __init__(self, ok=True, data=b""):
        self.ok, self.closed = ok, False
        self.inp, self.out = Stream(data), Stream()

    def connect(self):
        if not self.ok:
            raise RuntimeError("read failed, socket might closed")

    def getInputStream(self):
        return self.inp

    def getOutputStream(self):
        return self.out

    def close(self):
        self.closed = True


class Device:
    def __init__(self, secure_ok=True, data=b""):
        self.secure = Socket(secure_ok, data)
        self.insecure = Socket(True, data)

    def createRfcommSocketToServiceRecord(self, uuid):
        return self.secure

    def createInsecureRfcommSocketToServiceRecord(self, uuid):
        return self.insecure

    def getName(self):
        return "TNC3"

    def getAddress(self):
        return "00:11:22:33:44:55"


class UUID:
    @staticmethod
    def fromString(text):
        return text


class Jnius:
    @staticmethod
    def autoclass(name):
        return UUID


class Adapter:
    def cancelDiscovery(self):
        pass


class AndroidBtTest(unittest.TestCase):
    def test_address(self):
        self.assertEqual(bt.address_of("TNC3 (00:11:22:33:44:55)"), "00:11:22:33:44:55")
        self.assertEqual(bt.address_of("00:11:22:33:44:55"), "00:11:22:33:44:55")

    def test_read_write(self):
        with mock.patch.object(bt, "_jnius", return_value=Jnius):
            port = bt.BtSerial(Adapter(), Device(data=b"\xc0\x00abc\xc0"))
        self.assertEqual(port.read(), b"\xc0\x00abc\xc0")
        self.assertIsNone(port.read())  # the stream ended: the link is gone
        port.write(b"\xc0\x00hi\xc0")
        self.assertEqual(port.output.written, b"\xc0\x00hi\xc0")

    def test_insecure_fallback(self):
        dev = Device(secure_ok=False)
        with mock.patch.object(bt, "_jnius", return_value=Jnius):
            port = bt.BtSerial(Adapter(), dev)
        self.assertIs(port.socket, dev.insecure)
        self.assertTrue(dev.secure.closed)

    def test_rfcomm_channel_fallback_when_both_spp_sockets_fail(self):
        channel = Socket(True)
        made = []

        class Method:
            def invoke(self, device, args):
                made.append(args[0])
                return channel

        class Cls:
            def getMethod(self, name, types):
                assert name == "createRfcommSocket"
                return Method()

        class Dev(Device):
            def __init__(self):
                super().__init__(secure_ok=False)
                self.insecure = Socket(False)

            def getClass(self):
                return Cls()

        class Integer:
            TYPE = int

            def __new__(cls, value):
                return value

        class J:
            @staticmethod
            def autoclass(name):
                return Integer if name == "java.lang.Integer" else UUID

            @staticmethod
            def cast(_name, obj):
                return obj

        with mock.patch.object(bt, "_jnius", return_value=J):
            port = bt.BtSerial(Adapter(), Dev())
        self.assertIs(port.socket, channel)
        self.assertEqual(made, [bt.FALLBACK_CHANNEL])
        self.assertEqual(port.how, "RFCOMM channel 1")

    def test_a_dropped_link_keeps_androids_words(self):
        class Broken(Stream):
            def read(self, buf, off, length):
                raise RuntimeError("bt socket closed, read return: -1")

        dev = Device()
        dev.secure.inp = Broken()
        with mock.patch.object(bt, "_jnius", return_value=Jnius):
            port = bt.BtSerial(Adapter(), dev)
        with self.assertRaisesRegex(ConnectionError, "Bluetooth TNC gone: bt socket closed"):
            port.read()

    def test_channel_scan_only_listens(self):
        class ScanSocket:
            def __init__(self, channel):
                self.channel, self.closed, self.written = channel, False, False
                self.data = b"\xc0\x00hi\xc0" if channel == 2 else b""

            def connect(self):
                if self.channel not in (2, 5):
                    raise RuntimeError("read failed, socket might closed")

            def getInputStream(self):
                sock = self

                class In:
                    def available(self):
                        return len(sock.data)

                    def read(self, buf, off, length):
                        chunk, sock.data = sock.data[:length], sock.data[length:]
                        buf[off:off + len(chunk)] = chunk
                        return len(chunk)
                return In()

            def getOutputStream(self):
                self.written = True  # a scan must never get here
                raise AssertionError("the scan wrote to the radio")

            def close(self):
                self.closed = True

        sockets = {}

        def make(_device, channel):
            sockets[channel] = ScanSocket(channel)
            return sockets[channel]

        seen = []
        with mock.patch.object(bt, "available", return_value=True), \
                mock.patch.object(bt, "_find", return_value=Device()), \
                mock.patch.object(bt, "_adapter", return_value=Adapter()), \
                mock.patch.object(bt, "_jnius", return_value=mock.Mock()), \
                mock.patch.object(bt, "_channel_socket", make), \
                mock.patch.object(bt, "SCAN_CHANNELS", range(1, 7)), \
                mock.patch.object(bt, "SCAN_LISTEN", 0.15):
            found = bt.scan_channels("TNC3", seen.append, bt.threading.Event())
        self.assertEqual(seen, [1, 2, 3, 4, 5, 6])
        self.assertEqual(found[1], "ch 2: OPEN, 5 bytes in 0 s")
        self.assertEqual(found[4], "ch 5: OPEN, 0 bytes in 0 s")
        self.assertEqual(found[0], "ch 1: closed")
        self.assertTrue(all(sock.closed and not sock.written for sock in sockets.values()))

    def test_device_info(self):
        class Uuid:
            def toString(self):
                return "00001101-0000-1000-8000-00805f9b34fb"

        class Dev(Device):
            def getBondState(self):
                return 12

            def getType(self):
                return 3

            def getUuids(self):
                return [Uuid()]

        with mock.patch.object(bt, "available", return_value=True), mock.patch.object(bt, "_find", return_value=Dev()):
            lines = bt.device_info("TNC3")
        self.assertEqual(lines, ["Bluetooth device: TNC3 (00:11:22:33:44:55)", "Bond: bonded",
                                 "Type: dual (classic and LE)", "Services (SDP): 00001101-0000-1000-8000-00805f9b34fb"])
        with mock.patch.object(bt, "available", return_value=True), mock.patch.object(bt, "_find", return_value=None):
            self.assertEqual(bt.device_info("X"), ["Bluetooth device: X is not paired"])

    def test_stream_error_in_init_closes_socket_and_close_is_idempotent(self):
        closes = []

        class BadStreamSocket(Socket):
            def getOutputStream(self):
                raise OSError("stream broken")

            def close(self):
                closes.append(1)
                super().close()

        class BadDevice(Device):
            def __init__(self):
                self.secure = BadStreamSocket()
                self.insecure = BadStreamSocket()

        with mock.patch.object(bt, "_jnius", return_value=Jnius), self.assertRaises(OSError):
            bt.BtSerial(Adapter(), BadDevice())
        self.assertEqual(len(closes), 1)

        dev = Device()
        with mock.patch.object(bt, "_jnius", return_value=Jnius):
            port = bt.BtSerial(Adapter(), dev)
        port.close()
        port.close()
        self.assertTrue(dev.secure.closed)

    def test_open_bt_pump_handles_closed_loop(self):
        class FakeAdapter(Adapter):
            def isEnabled(self):
                return True

        class FakeBtSerial:
            def read(self):
                raise RuntimeError("boom")

            def close(self):
                pass

        class FakeJnius:
            @staticmethod
            def detach():
                pass

        async def run():
            with mock.patch.object(bt, "_permission", mock.AsyncMock()), \
                    mock.patch.object(bt, "_adapter", return_value=FakeAdapter()), \
                    mock.patch.object(bt, "_paired", return_value=[Device()]), \
                    mock.patch.object(bt, "BtSerial", return_value=FakeBtSerial()), \
                    mock.patch.object(bt, "_jnius", return_value=FakeJnius):
                reader, writer = await bt.open_bt(bt.TncSettings(kind="bt", device="00:11:22:33:44:55"))
                await asyncio.sleep(0.05)
                writer.close()
                return reader

        reader = asyncio.run(run())
        self.assertIsInstance(reader.exception(), ConnectionError)


if __name__ == "__main__":
    unittest.main()
