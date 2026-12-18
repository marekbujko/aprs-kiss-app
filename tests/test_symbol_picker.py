"""The icon picker's logic: the search, overlay characters, and how an overlaid symbol goes out and comes back
(APRS12c ch. 20 and Appendix 2). No user interface needed."""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aprs_kiss_app.symbols import ALL, OVERLAYS, join_symbol, picture, search, split_symbol, takes_overlay  # noqa: E402
from aprs_kiss_core import aprs, objects, parser, profiles  # noqa: E402
from aprs_kiss_core.config import Config, load_config, save_config  # noqa: E402


class SearchTest(unittest.TestCase):
    def test_everything_without_a_query(self):
        found = search("")
        self.assertEqual(sorted(found), sorted(ALL))
        self.assertEqual(found[0], "/-")  # the common ones first

    def test_by_name(self):
        self.assertEqual(search("car")[0], "/>")
        self.assertIn("\\>", search("car"))
        self.assertIn("/-", search("house"))
        self.assertIn("/_", search("weather"))
        for key in ("/#", "\\#", "L#"):
            self.assertIn(key, search("digi"))

    def test_czech_with_or_without_accents(self):
        self.assertEqual(search("dům", "cs")[0], "/-")
        self.assertIn("/-", search("dum", "cs"))
        self.assertIn("/_", search("meteo", "cs"))

    def test_every_word_must_match(self):
        self.assertEqual(search("lora digi"), ["L#"])

    def test_by_code_and_nothing(self):
        self.assertIn("/>", search("/>"))
        self.assertEqual(search("zzzzqqq"), [])

    def test_full_tables_from_the_spec(self):
        for key in ("/0", "/9", "\\%", "\\=", "\\x", "\\\\"):
            self.assertIn(key, ALL)


class OverlayTest(unittest.TestCase):
    def test_split_and_join(self):
        self.assertEqual(split_symbol("3>"), ("\\>", "3"))
        self.assertEqual(split_symbol("I&"), ("\\&", "I"))
        self.assertEqual(split_symbol("/>"), ("/>", ""))
        self.assertEqual(join_symbol("\\>", "3"), "3>")
        self.assertEqual(join_symbol("\\>", "b"), "B>")
        self.assertEqual(join_symbol("\\>", ""), "\\>")
        self.assertEqual(join_symbol("/>", "3"), "/>")  # the primary table takes none
        for c in OVERLAYS:
            self.assertEqual(split_symbol(join_symbol("\\#", c)), ("\\#", c))

    def test_takes_overlay(self):
        self.assertTrue(takes_overlay("\\>"))
        self.assertTrue(takes_overlay("3>"))
        self.assertFalse(takes_overlay("/>"))

    def test_picture_has_the_overlay_character(self):
        base, over = picture("3", ">")
        self.assertTrue(base)
        self.assertTrue(over)
        self.assertIsNone(picture("\\", ">")[1])


class EncodingTest(unittest.TestCase):
    def roundtrip(self, info: str) -> dict:
        return parser.parse("N0CALL>APRS,WIDE1-1:" + info)

    def test_uncompressed(self):
        info = aprs.position(50.0, 14.0, "3>", "x")
        self.assertEqual(info, "=5000.00N301400.00E>x")
        p = self.roundtrip(info)
        self.assertEqual((p["symbol_table"], p["symbol"]), ("3", ">"))

    def test_compressed_digit_goes_as_a_letter(self):
        info = aprs.compressed(50.0, 14.0, "3>", "x")
        self.assertEqual(info[1], "d")  # a-j stand for 0-9
        p = self.roundtrip(info)
        self.assertEqual((p["symbol_table"], p["symbol"]), ("3", ">"))

    def test_compressed_letter_stays(self):
        info = aprs.compressed(50.0, 14.0, "A&", "x")
        self.assertEqual(info[1], "A")
        p = self.roundtrip(info)
        self.assertEqual((p["symbol_table"], p["symbol"]), ("A", "&"))

    def test_object(self):
        info = objects.info("N0CALL-R", 50.0, 14.0, "7#", "test", now=0)
        self.assertIn("N" + "7" + "01400.00E#", info)
        p = self.roundtrip(info)
        self.assertEqual((p["symbol_table"], p["symbol"]), ("7", "#"))

    def test_mic_e(self):
        dest, info = aprs.mic_e(50.0, 14.0, "5>", "en_route")
        p = parser.parse(f"N0CALL>{dest}:{info}")
        self.assertEqual((p["symbol_table"], p["symbol"]), ("5", ">"))


class ConfigTest(unittest.TestCase):
    def test_saved_and_read_back(self):
        conf = Config.from_dict({"callsign": "N0CALL", "symbol": "3>"})
        conf.profiles = profiles.dump([{"ssid": 9, "symbol": "3>"}, {"ssid": 7, "symbol": "\\["}])
        with tempfile.TemporaryDirectory() as folder:
            save_config(conf, pathlib.Path(folder))
            back = load_config(pathlib.Path(folder))
        self.assertEqual(back.symbol, "3>")
        self.assertEqual([p["symbol"] for p in profiles.load(back)], ["3>", "\\["])


if __name__ == "__main__":
    unittest.main()
