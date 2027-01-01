"""Photos in the register."""
import time
import unittest
from unittest import mock

import world
from world import HERE, World, Y, asked, away, photo

import register
from features import shots
from register import Place, gallery

NASTY = 'x"; DROP TABLE shots;--\n<script>alert(1)</script>.jpg'
HOUR = 3600


def iso(at):
    return gallery.stamp(at)


class Gallery(World):
    def setUp(self):
        super().setUp()
        self.photos = [dict(p) for p in world.PHOTOS]
        self.broken = []
        normal = world.immich

        def immich(path, q, body):
            if path == "search/smart":
                return {"assets": {"items": self.photos[3:5] if body["query"] == "beach" else []}}
            if path.startswith("assets/"):
                return next((p for p in self.photos if p["id"] == path[7:]), {})
            if path == "search/metadata" and "createdAfter" in body:
                return {"assets": {"items": [p for p in self.photos if body["createdAfter"] <= p.get("createdAt", "") <= body["createdBefore"]], "nextPage": None}}
            got = normal(path, q, body)
            if path == "search/metadata":
                got["assets"]["items"] += self.broken
            return got
        for patch in (mock.patch.object(world, "PHOTOS", self.photos), mock.patch.dict(world.APPS, immich=(immich, "api/"))):
            patch.start()
            self.addCleanup(patch.stop)

    def between(self, first, last):
        got, without = register.between(first, last, HERE, apps=("gallery",))
        self.assertEqual(without, {})
        return got["gallery"]

    def test_when_who_and_a_broken_one(self):
        self.photos[0].update(originalFileName=NASTY, exifInfo={"description": "<b>us</b>"})
        self.photos[0]["people"].append({"id": "z", "name": "Hidden", "isHidden": True})
        self.broken = [{"id": "no date"}, None, {"fileCreatedAt": "then"}]
        one, two = self.between(f"{Y}-05-10", f"{Y}-05-10")
        self.assertEqual((one.kind, one.key, one.at, one.start, one.names), ("photo", self.photos[0]["id"], {}, f"{Y}-05-10T12:30:00+02:00", ("Mira Falk", "Toni Sample")))
        self.assertEqual((one.title, one.about, one.outside), (" ".join(NASTY.split()), "<b>us</b>", True))
        self.assertEqual(two.title, "A photo")

    def test_the_day_is_the_one_where_you_were(self):
        self.photos[0].update(fileCreatedAt=f"{Y}-05-10T14:30:00.000Z", localDateTime=f"{Y}-05-11T00:30:00.000Z")
        self.assertEqual(len(self.between(f"{Y}-05-10", f"{Y}-05-10")), 1)
        self.assertIn(f"{Y}-05-11T00:30:00+10:00", [t.start for t in self.between(f"{Y}-05-11", f"{Y}-05-11")])

    def test_where_is_what_places_may_tell(self):
        with shots.opened() as db:
            db.executescript(shots.TABLE)
            for n, (lat, lon, wrong) in enumerate(((46.5, 7.5, 0), (47.0, 8.3, 0), (46.9, 7.4, 1))):  # fine, by the hidden cellar, known to be wrong
                day = self.photos[n]["localDateTime"][:10]
                db.execute("INSERT INTO shots VALUES (?, ?, ?, ?, ?, 'Thun', 'Switzerland', ?)", (self.photos[n]["id"], world.at(day), day, lat, lon, wrong))
        self.assertEqual([t.where for t in self.between(f"{Y}-05-10", f"{Y}-05-11")], [(Place("Thun", lat=46.5, lon=7.5),), (), ()])

    def test_a_long_stretch_is_a_pick(self):
        self.photos[:] = [photo(n, f"{Y}-{n % 12 + 1:02d}-{n % 28 + 1:02d}", "12:00", [], "Bern") for n in range(900)]
        asked.clear()
        got = self.between(f"{Y}-01-01", f"{Y}-12-31")
        self.assertEqual(got, self.between(f"{Y}-01-01", f"{Y}-12-31"))
        self.assertLessEqual(len(asked), 2 * 13)
        self.assertTrue(100 < len(got) <= 192)
        self.assertEqual({t.start[5:7] for t in got}, {f"{m:02d}" for m in range(1, 13)})

    def test_find_and_get(self):
        find = lambda w: [t.key[:8] for t in register.find(w, HERE, apps=("gallery",))[0]["gallery"]]
        self.assertEqual(find("ravi"), ["00000003"])
        self.assertEqual(find("beach"), ["00000004", "00000005"])
        self.assertEqual(register.get("photo", self.photos[2]["id"], HERE).names, ("Mira Falk", "Ravi Stone"))
        for gone in ("../people", "99999999-1111-4111-8111-111111111111"):
            self.assertIsNone(register.get("photo", gone, HERE))
        self.photos[2]["isTrashed"] = True
        self.assertIsNone(register.get("photo", self.photos[2]["id"], HERE))

    def test_new_ones_come_as_one(self):
        now = time.time()
        hour = now // HOUR * HOUR
        for n, at in enumerate((hour - 2 * HOUR + 5, hour - 2 * HOUR + 900, hour - 600, hour + 1)):  # the last one's hour isn't over
            self.photos[n]["createdAt"] = iso(at)
        ask = lambda since: register.lately(since, HERE, apps=("gallery",))[0]["gallery"]
        got = ask(now - 86400)
        self.assertEqual([(h.event, h.at, h.words) for h in got], [("new", hour - HOUR, "2 new photos"), ("new", hour, "A new photo")])
        self.assertEqual(got[0].thing.key, self.photos[1]["id"])
        self.assertEqual(ask(hour - HOUR - 1), got)  # from the middle of the first hour's end: the same ids and numbers
        self.assertEqual(ask(hour - HOUR), got[1:])
        asked.clear()
        self.assertEqual((ask(hour), asked), ([], []))

    def test_away(self):
        away.add("immich")
        for got in (register.find("x", HERE, apps=("gallery",)), register.between(f"{Y}-05-10", f"{Y}-05-10", HERE, apps=("gallery",)), register.lately(0, HERE, apps=("gallery",))):
            self.assertEqual(got, ({}, {"gallery": "didn't answer"}))
        with world.without("IMMICH_API_KEY"):
            self.assertEqual(register.find("x", HERE, apps=("gallery",))[1], {"gallery": "not set up"})


if __name__ == "__main__":
    unittest.main()
