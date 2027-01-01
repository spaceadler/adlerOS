"""Films and series in the register."""
import json
import time
import unittest
from unittest import mock

import world
from world import HERE, STORAGE, World, Y, at, away, time_db, utc

import register
from features.videos import VIDEOS_KEY_FILE, VIDEOS_PROGRESS

APPS, DAY = ("videos",), f"{Y}-05-10"
MOON, FIELD, LIGHTS, ONE, TWO, NEW = (n * 32 for n in "abcde0")
NASTY = "'; DROP TABLE films;--\n<script>x</script>"


def item(kind, id, name, when="", **more):
    return {"Type": kind, "Id": id, "Name": name, "RunTimeTicks": 600 * 10 ** 7, "UserData": {"LastPlayedDate": when, "Played": bool(when)} if when else {}, **more}


def iso(at):
    return time.strftime("%Y-%m-%dT%H:%M:%S.0000000Z", time.gmtime(at))


class Videos(World):
    def setUp(self):
        super().setUp()
        self.now = time.time()
        self.hour = self.now // 3600 * 3600
        of = {"SeriesId": LIGHTS, "SeriesName": "Harbour Lights"}
        self.seen = [item("Movie", MOON, NASTY, iso(self.now - 900), Overview="<b>A moon</b>"), item("Episode", TWO, "Two", utc(DAY, "22:00"), **of), item("Episode", ONE, "One", utc(DAY, "21:00"), **of), {"Type": "Movie"}, item("Movie", "x" * 32, "Odd", "yesterday")]
        self.new = [item("Movie", NEW, "Fresh", DateCreated=iso(self.hour - 60)), *(item("Episode", i, n, DateCreated=iso(self.hour - 120), **of) for i, n in ((ONE, "One"), (TWO, "Two")))]
        field, series = item("Movie", FIELD, "Quiet Field"), item("Series", LIGHTS, "Harbour Lights")

        def jellyfin(path, q, body):
            if path.startswith("Items/"):
                return next((i for i in (*self.seen, field, series) if i.get("Id") == path[6:]), {})
            if "searchTerm" in q:
                return {"Items": [i for i in (*self.seen, field, series) if q["searchTerm"].casefold() in f"{i.get('Name')} {i.get('SeriesName')}".casefold()]}
            return {"Items": [field] if "ids" in q else self.new if q.get("sortBy") == "DateCreated" else self.seen}
        patch = mock.patch.dict(world.APPS, jellyfin=(jellyfin, ""))
        patch.start()
        self.addCleanup(patch.stop)

    def test_find_and_get(self):
        got = register.find("harbour", HERE, apps=APPS)[0]["videos"]
        self.assertEqual([(t.kind, t.key, t.at, t.title) for t in got], [("series", LIGHTS, {}, "Harbour Lights")])  # with its episodes, once
        moon = register.get("film", MOON, HERE)
        self.assertEqual((moon.title, moon.about, moon.outside), (" ".join(NASTY.split()), "<b>A moon</b>", True))
        for kind, key in (("film", LIGHTS), ("film", "f" * 32), ("series", "../System")):
            self.assertIsNone(register.get(kind, key, HERE))

    def test_what_you_watched(self):
        with time_db() as db:
            db.execute("INSERT INTO plays VALUES (?, ?, 20, 'video', ?, 'Quiet Field', '', '', 900)", (at(DAY, "20:00"), DAY, FIELD))
        got = register.between(DAY, DAY, HERE, apps=APPS)[0]["videos"]
        self.assertEqual([(t.kind, t.key, t.start[11:16]) for t in got], [("film", FIELD, "20:00"), ("series", LIGHTS, "21:00")])

    def test_lately(self):
        ask = lambda since: register.lately(since, HERE, apps=APPS)[0]["videos"]
        got = ask(self.now - 7200)
        self.assertEqual(sorted((h.event, h.words) for h in got), [("finished", f"You watched {' '.join(NASTY.split())}"), ("new", "Fresh: Ready to watch"), ("new", "Harbour Lights: 2 new episodes")])
        self.assertEqual(ask(self.now - 10000), got)
        self.assertEqual(ask(self.now), [])

    def test_away(self):
        away.add("jellyfin")
        self.assertEqual(register.between(DAY, DAY, HERE, apps=APPS), ({}, {"videos": "didn't answer"}))

    def test_the_folders_without_it(self):
        VIDEOS_KEY_FILE.unlink()
        self.assertEqual(register.find("x", HERE, apps=APPS)[1], {"videos": "not set up"})
        top = STORAGE / "Media"
        (top / "Shows" / "Harbour Lights").mkdir(parents=True)
        (top / "Movies").mkdir()
        for name in ("Shows/Harbour Lights/1.mkv", "Movies/Quiet Field.mp4"):
            (top / name).write_bytes(b"x")
        VIDEOS_PROGRESS.write_text(json.dumps({"/user/Media/Shows/Harbour Lights/1.mkv": {"done": True, "at": int(self.now - 60)}}))
        got = {t.title: t for t in register.find("i", HERE, apps=APPS)[0]["videos"]}
        self.assertEqual({(t.kind, t.key) for t in got.values()}, {("series", "l:/user/Media/Shows/Harbour Lights"), ("film", "l:/user/Media/Movies/Quiet Field.mp4")})
        self.assertEqual(register.get("film", got["Quiet Field"].key, HERE), got["Quiet Field"])
        done, = register.lately(self.now - 3600, HERE, apps=APPS)[0]["videos"]
        self.assertEqual((done.thing.title, done.words), ("Harbour Lights", "You watched Harbour Lights: 1"))
        today = got["Harbour Lights"].start[:10]
        self.assertEqual([t.title for t in register.between(today, today, HERE, apps=APPS)[0]["videos"]], ["Harbour Lights"])


if __name__ == "__main__":
    unittest.main()
