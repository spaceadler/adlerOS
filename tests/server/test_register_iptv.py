"""Live TV's recordings in the register."""
import time
import unittest
from unittest import mock

from world import HERE, World

import register

APPS = ("iptv",)
NASTY = "'; DROP TABLE dvr;--\n<script>x</script>"


class Recordings(World):
    def setUp(self):
        super().setUp()
        self.now = time.time()
        iso = lambda at: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at))
        made = [{"id": 7, "programTitle": NASTY, "channelName": "Lake TV", "startTime": iso(self.now - 4000), "durationSeconds": 3600}, {"id": 8, "programTitle": "No time"}, {"id": None, "startTime": iso(self.now)},
                {"id": 3, "channelName": "Lake TV", "startTime": f"{time.gmtime(self.now).tm_year - 1}-05-10T21:30:00.000Z", "durationSeconds": 3600}]
        self.answers = {"/api/dvr/jobs": [{"id": 9, "status": "scheduled", "programTitle": "Tomorrow", "startTime": iso(self.now + 86400)}], "/api/dvr/recordings": made, "/api/dvr/storage": {}}
        patch = mock.patch("features.viniplay.asked", lambda path, *_, **__: self.answers[path])
        patch.start()
        self.addCleanup(patch.stop)

    def test_all_it_gives(self):
        one, = register.find("drop lake", HERE, apps=APPS)[0]["iptv"]
        self.assertEqual((one.kind, one.key, one.at, one.title, one.about, one.outside), ("recording", "7", {}, " ".join(NASTY.split()), "Lake TV", True))
        self.assertEqual(register.get("recording", "7", HERE), one)
        self.assertIsNone(register.get("recording", "9", HERE))
        year = time.gmtime(self.now).tm_year - 1
        for day in (f"{year}-05-10", f"{year}-05-11"):  # past midnight: on both
            self.assertEqual([t.key for t in register.between(day, day, HERE, apps=APPS)[0]["iptv"]], ["3"])
        got = register.lately(self.now - 3600, HERE, apps=APPS)[0]["iptv"]
        self.assertEqual([(h.id, h.event) for h in got], [("iptv-recorded-7", "recorded")])
        self.assertEqual(register.lately(self.now - 300, HERE, apps=APPS)[0]["iptv"], [])

    def test_away_or_not_there(self):
        for wrong, why in ((OSError("no"), "didn't answer"), (LookupError("no"), "not set up")):
            with mock.patch("features.viniplay.asked", side_effect=wrong):
                self.assertEqual(register.find("x", HERE, apps=APPS), ({}, {"iptv": why}))


if __name__ == "__main__":
    unittest.main()
