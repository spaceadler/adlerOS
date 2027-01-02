"""Suggestions about photos, tasks, papers, recipes, and what you left off."""
import datetime as dt
import unittest
from unittest import mock

from suggest_world import DAY, HOME, LAKE, Life, Place, Thing, event, happened, kinds, on
from world import HERE

from features import suggest_media, suggest_photos, suggest_tasks
from features.links import link_add
from features.plans import ROLE


def end(kind, key, title="x"):
    return {"kind": kind, "key": key, "title": title, "at": {}}


class Photos(Life):
    def setUp(self):
        super().setUp()
        self.albums = []
        self.swap(suggest_photos, "immich_json", lambda path: self.albums)

    def photos(self, days, n, **more):
        self.things["gallery"] += [Thing("photo", f"p{days}-{i}", "A photo", start=on(days, f"{8 + i % 12:02d}:{i % 60:02d}"), where=(Place("Bern", "", *HOME),), **more) for i in range(n)]

    def test_a_full_day(self):
        self.photos(-4, 40)
        one, = self.of("photos-day")
        self.assertEqual((one.key, one.do, one.fill), (on(-4), "photos", {"day": on(-4)}))
        self.assertEqual((one.what, one.why), ("Photos of Saturday 9 May", "You took 40 that day, most of them in Bern. There's no album of its own for it, and no entry in the open parts of your journal."))

    def test_not_when(self):
        self.photos(-4, 40)
        self.albums = [{"startDate": f"{on(-5)}T10:00:00Z", "endDate": f"{on(-3)}T10:00:00Z"}]
        self.assertEqual(self.of("photos-day"), [])
        self.albums = [{"startDate": f"{on(-300)}T10:00:00Z", "endDate": f"{on(-3)}T10:00:00Z"}]  # everything in one is no album of it
        self.assertEqual(len(self.of("photos-day")), 1)
        self.things["journal"] = [Thing("entry", on(-4), "An entry", start=on(-4))]
        self.assertEqual(self.of("photos-day"), [])
        self.things["journal"] = []
        self.things["trips"] = [Thing("trip", "x", "Bern", start=on(-5), end=on(-3))]
        self.assertEqual(self.of("photos-day"), [])

    def test_few_or_long_ago(self):
        self.photos(-4, 24)
        self.photos(-50, 90)
        self.assertEqual(self.of("photos-day"), [])

    def test_without_a_journal(self):
        del self.things["journal"]
        self.photos(-4, 40)
        self.assertTrue(self.of("photos-day")[0].why.endswith("for it."))

    def test_the_albums_dont_come(self):
        self.photos(-4, 40)
        with mock.patch.object(suggest_photos, "immich_json", side_effect=OSError("gone")), self.assertRaises(kinds.Away):
            self.of("photos-day")

    def test_a_trips(self):
        self.photos(-9, 12)
        self.things["trips"] = [Thing("trip", "x", "Bern by boat", start=on(-10), end=on(-8))]
        one, = self.of("trip-photos")
        self.assertEqual((one.why, one.fill["day"]), ("There are 12 photos from the days of “Bern by boat”, and none is linked to it. Link one from its own menu.", on(-10)))
        link_add(end("trip", "x"), end("photo", "p-9-1"))
        self.assertEqual(self.of("trip-photos"), [])
        self.things["trips"] = [Thing("trip", "y", "Still on", start=on(-10), end=on(0))]
        self.assertEqual(self.of("trip-photos"), [])

    def test_what_belongs_together(self):
        self.things["calendar"] = [event("e", "Lunch", on(-6, "12:00"), who=(self.mira,), where=(Place("Bern", "", *HOME),))]
        self.photos(-6, 2, names=("Mira Falk",))
        one, = self.of("same-day")
        self.assertEqual((one.do, [t.kind for t in one.about], one.person), ("link", ["event", "photo"], self.mira))
        self.assertEqual(one.why, "“Lunch” and a photo from Thursday 7 May share the day, the place (Bern) and Mira Falk, and aren't linked.")
        link_add(end("event", "e"), end("photo", "p-6-0"))
        self.assertEqual(self.of("same-day"), [])

    def test_what_doesnt(self):
        for why, e, names in (("another place", {"where": (Place("Bern", "", *LAKE),), "who": (self.mira,)}, ("Mira Falk",)), ("somebody else", {"where": (Place("Bern", "", *HOME),), "who": (self.jonas,)}, ("Mira Falk",)), ("no place", {"who": (self.mira,)}, ("Mira Falk",))):
            with self.subTest(why):
                self.things.update(gallery=[], calendar=[event("e", "Lunch", on(-6, "12:00"), **e)])
                self.photos(-6, 1, names=names)
                self.assertEqual(self.of("same-day"), [])


class Tasks(Life):
    def setUp(self):
        super().setUp()
        self.open = [{"id": 7, "planned": None}]
        self.swap(suggest_tasks, "todo", lambda until, zone: {"tasks": self.open})
        self.things["tasks"] = [Thing("task", "7", "Send the form", start=on(1))]

    def test_no_time_for_it(self):
        self.things["calendar"] = [event("a", "Work", on(0, "10:30"), on(0, "18:00")), event("b", "Work", on(1, "08:00"), on(1, "23:00"))]
        one, = self.of("task-plan")
        self.assertEqual((one.why, one.do, one.fill, one.by), ("It's due tomorrow and has no time in your calendar. You're free today from 18:00 to 22:00.", "plan", {"id": "7", "title": "Send the form"}, on(1)))

    def test_not_when(self):
        self.open[0]["planned"] = on(0, "15:00")
        self.assertEqual(self.of("task-plan"), [])
        self.open[0]["planned"] = on(-1, "15:00")  # it was planned, and that's over
        self.assertEqual(len(self.of("task-plan")), 1)
        self.things["calendar"] = [event("a", "Away", on(0, "00:00"), on(3, "00:00"))]
        self.assertEqual(self.of("task-plan"), [])
        self.things["tasks"] = [Thing("task", "7", "Later", start=on(9))]
        self.assertEqual(self.of("task-plan"), [])

    def test_only_before_its_due(self):
        self.things["tasks"] = [Thing("task", "7", "Call", start=on(0, "11:30"))]
        self.assertEqual(self.of("task-plan")[0].why, "It's due today at 11:30 and has no time in your calendar. You're free today from 10:15 to 11:30.")
        self.things["tasks"] = [Thing("task", "7", "Call", start=on(0, "10:30"))]
        self.assertEqual(self.of("task-plan"), [])

    def test_around_midnight_and_when_the_clocks_change(self):
        self.now = dt.datetime(2026, 3, 28, 23, 50, tzinfo=HERE)  # the clocks change that night
        self.things["tasks"] = [Thing("task", "7", "Call", start="2026-03-29")]
        self.assertIn("free tomorrow from 08:00 to 22:00", self.of("task-plan")[0].why)
        self.things["tasks"] = [Thing("task", "7", "Call", start="2026-03-28")]
        self.assertEqual(self.of("task-plan"), [])

    def test_others_were_prepared(self):
        for n in (1, 2):
            link_add(end("event", f"old{n}", "Board  meeting"), end("note", f"n{n}"))
        self.things["calendar"] = [event("new", "Board meeting", on(3, "09:00"))]
        one, = self.of("event-prep")
        self.assertEqual((one.why, one.do), ("It's in 3 days, on Saturday 16 May, and nothing is linked to it. 2 others of that name have notes, papers or tasks.", "links"))
        self.things["calendar"] = [event("new", "Board meeting", on(3, "09:00"), outside=True)]
        self.assertEqual(self.of("event-prep"), [])
        self.things["calendar"] = [event("new", "Board meeting", on(3, "09:00"))]
        link_add(end("event", "new", "Board meeting"), end("file", "/a"))
        self.assertEqual(self.of("event-prep"), [])

    def test_one_other_or_only_its_time_isnt_enough(self):
        link_add(end("event", "old1", "Board meeting"), end("note", "n1"))
        link_add(end("event", "old2", "Board meeting"), end("task", "9"), ROLE)
        self.things["calendar"] = [event("new", "Board meeting", on(3, "09:00"))]
        self.assertEqual(self.of("event-prep"), [])

    def test_a_paper(self):
        bill = Thing("document", "41", "Boat insurance", start=on(8), about="Pay by")
        one, = self.of("paper-due", lately={"documents": [happened(bill), happened(bill, "added"), happened(Thing("document", "42", "Old", start=on(-1), about="Pay by"))]})
        self.assertEqual((one.why, one.fill, one.about[0].key), ("Pay by Thursday 21 May, it says, and no task is linked to it.", {"title": "Boat insurance", "due": on(8)}, "41"))
        link_add(end("document", "41"), end("task", "7"))
        self.assertEqual(self.of("paper-due", lately={"documents": [happened(bill)]}), [])


class LeftOff(Life):
    def test_books(self):
        rows = [(0, pct, Thing("book", key, key, start=on(-days, "20:00"))) for key, pct, days in (("left", 0.42, 40), ("read", 1, 40), ("just looked", 0.01, 40), ("reading", 0.5, 3), ("given up", 0.5, 800))]
        self.swap(suggest_media.its_books, "every", lambda viewer: rows)
        one, = self.of("book-left")
        self.assertEqual((one.key, one.why, one.since), ("left", "You stopped at 42%. That was 6 weeks ago.", on(-40)))

    def test_podcasts(self):
        things = {k: Thing("episode", k, k, start=on(-30, "20:00")) for k in ("a|1", "a|2", "a|3")}
        things["b"] = Thing("audiobook", "b", "A long one", start=on(-25, "20:00"))
        progress = {"a|1": {"t": 1300, "d": 3000}, "a|2": {"t": 1300, "d": 3000, "done": True}, "a|3": {"t": 20, "d": 3000}, "b|": {"t": 7500}, "gone|1": {"t": 900}}
        self.swap(suggest_media.its_podcasts, "shelf", lambda: ([{"id": "b", "duration": 36000}], [], progress))
        self.swap(suggest_media.its_podcasts, "every", lambda viewer: things)
        self.assertEqual({s.key: s.why for s in self.of("listen-left")}, {"a|1": "You stopped at 22 min of 50 min. That was 4 weeks ago.", "b": "You stopped at 2 h 5 min of 10 h 0 min. That was 4 weeks ago."})

    def test_films_and_series(self):
        at = (self.now - 30 * DAY).timestamp()
        film = {"Id": "a" * 32, "Name": "Quiet Field", "Type": "Movie", "RunTimeTicks": 6000 * 10 ** 7, "UserData": {"PlaybackPositionTicks": 3000 * 10 ** 7, "LastPlayedDate": dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat()}}
        following = {"Id": "b" * 32, "Name": "Three", "Type": "Episode", "SeriesName": "Harbour Lights", "SeriesId": "c" * 32, "UserData": {}}
        seen = {**following, "Id": "d" * 32, "Name": "Two"}
        self.swap(suggest_media, "jf_json", lambda path, q: {"Items": [film] if "Resume" in path else [following]})
        self.swap(suggest_media.its_videos, "watched", lambda since: [(at - 86400, suggest_media.jf_item(seen), 1800)])
        self.assertEqual({s.what: s.why for s in self.of("watch-left")}, {"Quiet Field": "You stopped at 50 min. That was 4 weeks ago.", "Harbour Lights": "Next is Three. That was 4 weeks ago."})

    def test_not_set_up_or_away(self):
        for what, error in ((LookupError("no"), kinds.NotThere), (OSError("no"), kinds.Away)):
            with mock.patch.object(suggest_media.its_books, "every", side_effect=what), self.assertRaises(error):
                self.of("book-left")


class Recipes(Life):
    def setUp(self):
        super().setUp()
        self.planned = [self.meal(-n) for n in (60, 80, 100, 120)]
        self.swap(suggest_media.recipes, "plan", lambda first, last: {"plan": [p for p in self.planned if first <= p["day"] <= last]})
        self.made = []
        self.swap(suggest_media.recipes, "cooked", lambda *_: self.made)

    def meal(self, days, name="Lentil soup"):
        return {"day": on(days), "meal": "dinner", "title": name, "recipe": {"id": "r1", "slug": "lentil-soup", "name": name, "description": "", "tags": [], "made": "", "web": False}}

    def test_often_and_not_for_long(self):
        self.things["calendar"] = [event("e", "Choir", on(0, "19:00"), on(0, "21:00"))]
        self.planned.append({"day": on(1), "meal": "dinner", "title": "Out", "recipe": None})
        one, = self.of("recipe-again")
        self.assertEqual((one.what, one.do, one.fill), ("Lentil soup", "meal", {"day": on(2), "slug": "lentil-soup", "id": "r1", "name": "Lentil soup"}))
        self.assertEqual(one.why, "You had it on 4 days in the last year or so, the last time 9 weeks ago. The evening of Friday 15 May is free.")

    def test_not_when(self):
        self.made = [(on(-3), {"slug": "lentil-soup"})]
        self.assertEqual(self.of("recipe-again"), [])
        self.made = []
        self.things["calendar"] = [event("e", "Away", on(0, "08:00"), on(9, "08:00"))]
        self.assertEqual(self.of("recipe-again"), [])
        self.things["calendar"], self.planned = [], self.planned[:2]
        self.assertEqual(self.of("recipe-again"), [])


if __name__ == "__main__":
    unittest.main()
