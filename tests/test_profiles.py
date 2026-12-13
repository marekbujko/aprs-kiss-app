import unittest

from aprs_kiss_core import profiles
from aprs_kiss_core.config import Config


class ProfilesTest(unittest.TestCase):
    def test_without_profiles_nothing_changes(self):
        conf = Config(callsign="OK1SIM-15", symbol="/[").validate()
        self.assertEqual((conf.callsign, conf.symbol, conf.profiles), ("OK1SIM-15", "/[", ""))
        self.assertEqual(profiles.load(conf), [{"name": "OK1SIM-15", "ssid": 15, "symbol": "/["}])

    def test_switch_changes_callsign_and_symbol(self):
        conf = Config(callsign="OK1SIM-15", symbol="/[",
                      profiles=profiles.dump([{"ssid": 15, "symbol": "/["}, {"ssid": 9, "symbol": "/>"},
                                              {"ssid": 0, "symbol": "/-"}])).validate()
        car = profiles.switch(conf, 1)
        self.assertEqual((car.callsign, car.symbol, car.profile), ("OK1SIM-9", "/>", 1))
        home = profiles.switch(car, 2)
        self.assertEqual((home.callsign, home.symbol), ("OK1SIM", "/-"))
        self.assertEqual(conf.callsign, "OK1SIM-15")  # a copy: the old settings stay as they were
        with self.assertRaises(ValueError):
            profiles.switch(conf, 3)

    def test_saved_settings_follow_the_active_profile(self):
        data = Config(callsign="OK1SIM-7", symbol="/[", profile=1,
                      profiles='[{"ssid": 7, "symbol": "/["}, {"ssid": 9, "symbol": "/>"}]').to_dict()
        conf = Config.from_dict(data).validate()
        self.assertEqual((conf.callsign, conf.symbol), ("OK1SIM-9", "/>"))

    def test_bad_entries_dropped(self):
        conf = Config(callsign="OK1SIM", profile=5,
                      profiles='[{"ssid": 9, "symbol": "/>"}, {"ssid": 99}, {"ssid": 3, "symbol": "x"}, "x"]')
        conf.validate()
        self.assertEqual(profiles.load(conf), [{"name": "OK1SIM-9", "ssid": 9, "symbol": "/>", "comment": "",
                                                "tracker_mode": "fixed", "tracker_minutes": 2,
                                                "tracker_profile": "car", "send": "off", "beacon_minutes": 30,
                                                "pos_format": "plain", "mic_e_status": "en_route",
                                                "gps_source": "manual"}])
        self.assertEqual((conf.profile, conf.callsign), (0, "OK1SIM-9"))

    def test_profiles_may_share_an_ssid(self):
        conf = Config(callsign="KI4HDU-9", profiles=profiles.dump([
            {"name": "Mobile", "ssid": 9, "symbol": "/>", "tracker_mode": "smart"},
            {"name": "Walking", "ssid": 9, "symbol": "/[", "comment": "on foot"},
            {"name": "Home", "ssid": 0, "symbol": "/-"}])).validate()
        self.assertEqual(len(profiles.load(conf)), 3)
        walking = profiles.switch(conf, 1)
        self.assertEqual((walking.callsign, walking.symbol, walking.comment), ("KI4HDU-9", "/[", "on foot"))
        self.assertEqual(profiles.switch(walking, 0).symbol, "/>")
        self.assertEqual(profiles.switch(walking, 2).callsign, "KI4HDU")

    def test_names_kept_trimmed_and_shown(self):
        conf = Config(callsign="OK1SIM-9", profiles=profiles.dump([
            {"name": "  En route  ", "ssid": 9, "symbol": "/>"},
            {"name": "x" * 40, "ssid": 7, "symbol": "/["}, {"name": "", "ssid": 0, "symbol": "/-"}])).validate()
        items = profiles.load(conf)
        self.assertEqual([p.get("name") for p in items], ["En route", "x" * profiles.NAME_MAX, "OK1SIM"])
        again = Config.from_dict(conf.to_dict()).validate()  # saved and loaded: the names stay
        self.assertEqual(profiles.load(again)[0]["name"], "En route")

    def test_old_profiles_get_their_callsign_as_name(self):
        conf = Config(callsign="OK1SIM-7", profile=1,
                      profiles='[{"ssid": 7, "symbol": "/["}, {"ssid": 9, "symbol": "/>"}]').validate()
        self.assertEqual((conf.callsign, conf.symbol), ("OK1SIM-9", "/>"))
        self.assertEqual([p["name"] for p in profiles.load(conf)], ["OK1SIM-7", "OK1SIM-9"])
        self.assertIn('"name": "OK1SIM-7"', conf.profiles)  # moved over: stored with the name

    def test_a_new_installation_has_one_profile_from_the_first_start(self):
        conf = Config(callsign="KI4HDU-7", symbol="/[").validate()
        self.assertEqual(conf.profiles, "")  # nothing stored until profiles are edited: as before
        self.assertEqual(profiles.load(conf), [{"name": "KI4HDU-7", "ssid": 7, "symbol": "/["}])

    def test_as_many_as_wanted(self):
        many = [{"name": f"P{i}", "ssid": i % 3, "symbol": "/>"} for i in range(12)]
        conf = Config(callsign="OK1SIM", profiles=profiles.dump(many), profile=10).validate()
        items = profiles.load(conf)
        self.assertEqual(len(items), 12)
        self.assertEqual((items[conf.profile]["name"], conf.callsign), ("P10", "OK1SIM-1"))

    def test_a_name_that_is_the_callsign_follows_it(self):
        self.assertEqual(profiles.renamed("OK1SIM-9", "OK1SIM-9", "KI4HDU-9"), "KI4HDU-9")
        self.assertEqual(profiles.renamed("ok1sim-9", "OK1SIM-9", "OK1SIM-7"), "OK1SIM-7")
        self.assertEqual(profiles.renamed("", "", "OK1SIM-7"), "OK1SIM-7")
        self.assertEqual(profiles.renamed("  Mobile ", "OK1SIM-9", "OK1SIM-7"), "Mobile")

    def test_each_profile_has_its_own_comment(self):
        conf = Config(callsign="OK1SIM-9", comment="old", profiles=profiles.dump([
            {"ssid": 9, "symbol": "/>", "comment": "v autě"}, {"ssid": 7, "symbol": "/[", "comment": "op. Michal"},
            {"ssid": 0, "symbol": "/-"}])).validate()
        self.assertEqual(conf.comment, "v autě")
        self.assertEqual(profiles.switch(conf, 1).comment, "op. Michal")
        self.assertEqual(profiles.switch(conf, 2).comment, "old")  # none of its own: the comment used before

    def test_each_profile_has_its_own_tracker_way(self):
        conf = Config(callsign="OK1SIM-9", tracker_still_minutes=30, profiles=profiles.dump([
            {"ssid": 9, "symbol": "/>", "tracker_mode": "smart", "tracker_profile": "car"},
            {"ssid": 7, "symbol": "/[", "tracker_mode": "fixed", "tracker_minutes": 5}])).validate()
        self.assertEqual((conf.tracker_mode, conf.tracker_profile), ("smart", "car"))
        walk = profiles.switch(conf, 1)
        self.assertEqual((walk.tracker_mode, walk.tracker_minutes), ("fixed", 5))
        self.assertEqual(walk.tracker_still_minutes, 30)  # one for all profiles


class ProfileSendingTest(unittest.TestCase):
    """Part 2 of #79: each profile has its own way of sending, position format and Mic-E status, and where its
    position comes from."""

    HOME = {"name": "Home", "ssid": 0, "symbol": "/-", "send": "beacon", "beacon_minutes": 60,
            "pos_format": "compressed", "gps_source": "manual", "latitude": 49.75, "longitude": 13.38}
    MOBILE = {"name": "Mobile", "ssid": 9, "symbol": "/>", "send": "tracker", "tracker_mode": "smart",
              "tracker_profile": "car", "pos_format": "mic_e", "mic_e_status": "in_service", "gps_source": "gps"}
    WALK = {"name": "Walking", "ssid": 9, "symbol": "/[", "send": "off", "gps_source": "gps"}

    def conf(self, active=0, **kw):
        kw.setdefault("gps_type", "usb")
        return Config(callsign="OK1SIM", profile=active,
                      profiles=profiles.dump([self.HOME, self.MOBILE, self.WALK]), **kw).validate()

    def test_the_active_profile_sets_the_plain_settings(self):
        home = self.conf()
        self.assertEqual((home.beacon_minutes, home.compressed, home.mic_e), (60, True, False))
        self.assertEqual((home.gps_source, home.latitude, home.longitude), ("manual", 49.75, 13.38))
        mobile = self.conf(1)
        self.assertEqual((mobile.beacon_minutes, mobile.mic_e, mobile.mic_e_status), (0, True, "in_service"))
        self.assertEqual((mobile.gps_source, mobile.tracker_mode), ("usb", "smart"))

    def test_switching_starts_or_stops_the_tracker(self):
        home = self.conf(tracker_on=False)
        self.assertTrue(profiles.switch(home, 1).tracker_on)  # Mobile: the tracker
        mobile = profiles.switch(home, 1)
        self.assertFalse(profiles.switch(mobile, 0).tracker_on)  # Home: the beacon
        self.assertFalse(profiles.switch(mobile, 2).tracker_on)  # Walking: only when sent by hand

    def test_the_tracker_runs_as_the_top_bar_left_it_until_a_switch(self):
        home = self.conf(tracker_on=True)  # started from the top bar while at home
        self.assertTrue(home.tracker_on)
        self.assertEqual(home.beacon_minutes, 60)  # the beacon waits while the tracker runs (engine)

    def test_an_emergency_stays_on_across_a_switch_and_is_not_stored(self):
        sos = self.conf(1, mic_e_status="emergency")
        self.assertEqual(sos.mic_e_status, "emergency")
        home = profiles.switch(sos, 0)
        self.assertEqual(home.mic_e_status, "emergency")
        self.assertNotIn("emergency", home.profiles)
        ended = Config.from_dict(profiles.set_active(home.to_dict(), mic_e_status="en_route")).validate()
        self.assertEqual(ended.mic_e_status, "en_route")  # Home's own status again
        self.assertEqual(profiles.switch(ended, 1).mic_e_status, "in_service")

    def test_a_position_set_on_the_map_goes_to_the_active_profile(self):
        home = self.conf()
        moved = Config.from_dict(profiles.set_active(home.to_dict(), latitude=50.1, longitude=14.4)).validate()
        self.assertEqual((moved.latitude, moved.longitude), (50.1, 14.4))
        self.assertEqual(profiles.load(moved)[0]["latitude"], 50.1)
        self.assertNotIn("latitude", profiles.load(moved)[1])  # the others keep their own (none here)

    def test_older_profiles_start_with_the_settings_used_so_far(self):
        conf = Config(callsign="OK1SIM-9", beacon_minutes=20, mic_e=True, mic_e_status="committed",
                      gps_source="usb", latitude=49.0, longitude=13.0,
                      profiles='[{"ssid": 9, "symbol": "/>"}, {"ssid": 7, "symbol": "/["}]').validate()
        for p in profiles.load(conf):
            self.assertEqual((p["send"], p["beacon_minutes"], p["pos_format"], p["mic_e_status"], p["gps_source"]),
                             ("beacon", 20, "mic_e", "committed", "gps"))
            self.assertEqual((p["latitude"], p["longitude"]), (49.0, 13.0))
        self.assertEqual((conf.beacon_minutes, conf.gps_type, conf.gps_source), (20, "usb", "usb"))

    def test_fixed_or_gps_and_one_gps_for_all(self):
        mobile = self.conf(1, gps_type="gpsd")
        self.assertEqual(mobile.gps_source, "gpsd")  # Mobile uses the GPS: the one chosen in My Location
        self.assertEqual(profiles.switch(mobile, 0).gps_source, "manual")  # Home: fixed
        self.assertEqual(self.conf(1, gps_type="").gps_source, "manual")  # no GPS chosen: the fixed position

    def test_profiles_that_named_their_gps_share_it(self):
        conf = Config(callsign="OK1SIM", profiles=profiles.dump(
            [self.HOME, {**self.MOBILE, "gps_source": "gpsd"}]), profile=1).validate()
        self.assertEqual((conf.gps_type, conf.gps_source), ("gpsd", "gpsd"))
        self.assertEqual([p["gps_source"] for p in profiles.load(conf)], ["manual", "gps"])

    def test_the_wizard_picks_the_gps(self):
        data = profiles.set_active(self.conf(0, gps_type="").to_dict(), gps_source="usb", gps_device="/dev/x")
        conf = Config.from_dict(data).validate()
        self.assertEqual((conf.gps_type, conf.gps_source, profiles.load(conf)[0]["gps_source"]), ("usb", "usb", "gps"))

    def test_a_short_beacon_is_ten_minutes(self):
        conf = Config(callsign="OK1SIM", profiles=profiles.dump([{**self.HOME, "beacon_minutes": 3}])).validate()
        self.assertEqual(conf.beacon_minutes, profiles.BEACON_MIN)

    def test_sources_this_device_cannot_use(self):
        copied = {**self.conf(1, gps_type="phone").to_dict(), "profiles": profiles.dump(
            [{**self.HOME, "gps_source": "phone"}, self.MOBILE])}
        conf = Config.from_dict(profiles.fix_sources(copied, mobile=False)).validate()  # from a phone
        self.assertEqual([p["gps_source"] for p in profiles.load(conf)], ["manual", "manual"])
        self.assertEqual((conf.gps_type, conf.gps_source), ("usb", "manual"))

        conf = Config.from_dict(profiles.fix_sources(self.conf(1).to_dict(), mobile=True)).validate()
        # a phone: no USB GPS; Home has a position typed in, the others none: the phone's GPS
        self.assertEqual([p["gps_source"] for p in profiles.load(conf)], ["manual", "gps", "gps"])
        self.assertEqual((conf.gps_type, conf.gps_source), ("phone", "phone"))

        conf = Config.from_dict(profiles.fix_sources(self.conf(1).to_dict(), mobile=False)).validate()
        self.assertEqual((conf.gps_type, conf.gps_source), ("usb", "usb"))  # a computer: as it was


if __name__ == "__main__":
    unittest.main()
