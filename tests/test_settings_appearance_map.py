"""Settings › Appearance: how the map draws the stations (APRS icons, coloured tags, spreading overlapping stations,
what the tags say). These were in the map's menu; now they are kept with Save like the rest of the form."""

import types
import unittest

try:
    from aprs_kiss_app.views.settings import SettingsView
except ImportError:  # the CI's core-only install has no Flet
    SettingsView = None


def form(**ticked):
    """A stand-in for the form with the Station tags boxes ticked as given."""
    boxes = {key: types.SimpleNamespace(value=ticked.get(key, False))
             for key in ("speed", "altitude", "weather", "age")}
    return types.SimpleNamespace(tag_fields=boxes)


@unittest.skipIf(SettingsView is None, "flet is not installed")
class TagFieldsTest(unittest.TestCase):
    def test_ticked_in_the_tag_order(self):
        self.assertEqual(SettingsView._tag_fields(form(age=True, speed=True), "weather"), "speed,age")

    def test_nothing_ticked(self):
        self.assertEqual(SettingsView._tag_fields(form(), "weather"), "")

    def test_same_fields_keep_the_saved_text(self):
        # saved by hand or by an older version in another order: not a change, so Save does not float
        self.assertEqual(SettingsView._tag_fields(form(age=True, weather=True), "age, weather"), "age, weather")


if __name__ == "__main__":
    unittest.main()
