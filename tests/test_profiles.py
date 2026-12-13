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
                                                "tracker_profile": "car"}])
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


if __name__ == "__main__":
    unittest.main()
