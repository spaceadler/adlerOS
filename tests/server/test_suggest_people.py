"""Suggestions about people and trips: when there is one, and when there mustn't be."""
import unittest

from suggest_world import DAY, EVIL, HOME, LAKE, Life, Place, Thing, event, kinds, on
from world import MONICA, card, without, write

from features import carddav, people, suggest_facts, suggest_trips, trips


class LostTouch(Life):
    OFTEN = range(50, 200, 5)

    def test_often_and_then_not(self):
        self.chat(*self.OFTEN)
        one, = self.of("lost-touch")
        self.assertEqual((one.key, one.person, one.what, one.do, one.about[0].kind, one.since), (self.mira, self.mira, "Mira Falk", "open", "person", on(-50)))
        self.assertEqual(one.why, "You were in touch on 30 days since Saturday 29 November 2025, usually every 5 days. The last time was 7 weeks ago, in a chat.".replace("Saturday 29 November", self.first(195)))

    def first(self, n):
        d = (self.now - n * DAY).date()
        return f"{d:%A} {d.day} {d:%B}"

    def test_not_when(self):
        for why, days in (("it's as usual", range(4, 200, 5)), ("it's been quiet as long before", [50, *range(110, 220, 5)]), ("there were too few days", (50, 80, 90, 120, 130)), ("it was only for some weeks", range(50, 80, 2)),
                          ("it's usually that rare", range(50, 330, 30))):
            with self.subTest(why):
                self.things["chats"] = []
                self.chat(*days)
                self.assertEqual(self.of("lost-touch"), [])

    def test_you_see_them_soon(self):
        self.chat(*self.OFTEN)
        self.things["calendar"] = [event("e1", "Lunch with Mira", on(5, "12:00"))]
        self.assertEqual(self.of("lost-touch"), [])

    def test_somebody_elses_words_dont_count(self):
        self.things["calendar"] = [event(f"e{n}", "Mira", on(-n, "12:00"), outside=True) for n in self.OFTEN]
        self.assertEqual(self.of("lost-touch"), [])
        self.things["calendar"] = [event(f"e{n}", "Lunch with Mira", on(-n, "12:00")) for n in self.OFTEN]
        self.assertEqual([s.key for s in self.of("lost-touch")], [self.mira])

    def test_apps_away(self):
        self.chat(*self.OFTEN)
        with self.assertRaises(kinds.Away):
            self.of("lost-touch", away=("calendar",))
        self.things = {"contacts": []}
        with self.assertRaises(kinds.NotThere):
            self.of("lost-touch")

    def test_who_died_or_was_archived(self):
        self.chat(*self.OFTEN)
        write("contacts-links.json", {})
        mira = MONICA["mira"]
        for what, change in (("died", {"is_dead": True}), ("put aside", {"is_active": False})):
            with self.subTest(what):
                was = dict(mira)
                mira.update(change)
                try:
                    self.forget()
                    self.assertEqual(self.of("lost-touch"), [])
                finally:
                    mira.clear()
                    mira.update(was)
        self.forget()
        self.assertEqual(len(self.of("lost-touch")), 1)
        # Linked to somebody Monica's list no longer has: archived there.
        self.swap(suggest_facts, "contacts_links", lambda: {"card-mira-0001": 99})
        self.assertEqual(self.of("lost-touch"), [])

    def forget(self):
        from features import monica
        monica._kept.clear()

    def test_monica_doesnt_answer(self):
        from world import away
        self.chat(*self.OFTEN)
        self.forget()
        away.add("monica")
        with self.assertRaises(kinds.Away):
            self.of("lost-touch")
        with without("MONICA_URL"):
            self.assertEqual(len(self.of("lost-touch")), 1)

    def test_a_card_that_says_so(self):
        self.assertTrue(suggest_facts.DIED.search("BEGIN:VCARD\r\nFN:A\r\nDEATHDATE:20200101\r\n"))
        self.assertTrue(suggest_facts.DIED.search("item1.X-DEATHDATE;VALUE=date:2020-01-01"))
        self.assertFalse(suggest_facts.DIED.search("NOTE:DEATHDATE: unknown"))
        state = carddav.carddav_state
        self.swap(suggest_facts, "carddav_state", lambda: (state()[0], [{**c, "text": c["text"] + ("DEATHDATE:20200101\r\n" if c["id"] == self.mira else "")} for c in state()[1]]))
        self.chat(*self.OFTEN)
        self.assertEqual(self.of("lost-touch"), [])

    def test_never_them_and_never_you(self):
        self.chat(*self.OFTEN)
        self.assertEqual(self.of("lost-touch", never=(self.mira,)), [])
        self.things["chats"] = []
        self.chat(*self.OFTEN, who=card("Toni Sample"))  # whose mail account it is
        self.assertIn(card("Toni Sample"), people.you())
        self.assertEqual(self.of("lost-touch"), [])


class Birthday(Life):
    def setUp(self):
        super().setUp()
        self.things["contacts"] = [Thing("person", self.mira, "Mira Falk", start=on(6), about="Birthday, turning 30")]

    def test_nothing_planned(self):
        one, = self.of("birthday")
        self.assertEqual((one.what, one.do, one.fill, one.by, one.person), ("Mira Falk's birthday", "task", {"title": "Mira Falk's birthday", "due": on(6)}, on(6), self.mira))
        self.assertEqual(one.why, "It's on Tuesday 19 May, turning 30, and there's no task or event for it.")
        self.assertLess(one.since, on(-300))

    def test_something_is(self):
        for app, thing in (("tasks", Thing("task", "1", "Cake for Mira", start=on(5))), ("tasks", Thing("task", "1", "A present for Mira")), ("calendar", event("e", "Dinner with Mira Falk", on(7, "19:00"))),
                           ("calendar", event("e", "Dinner", on(7, "19:00"), who=(self.mira,)))):
            with self.subTest(thing.title):
                self.things.update(tasks=[], calendar=[])
                self.things[app] = [thing]
                self.assertEqual(self.of("birthday"), [])

    def test_apps(self):
        del self.things["calendar"]
        self.assertIn("no task for it", self.of("birthday")[0].why)
        with self.assertRaises(kinds.Away):
            self.of("birthday", away=("tasks",))
        del self.things["tasks"]
        with self.assertRaises(kinds.NotThere):
            self.of("birthday")

    def test_the_29th_of_february(self):
        import datetime as dt
        from features.suggest_people import before
        self.assertEqual(before(dt.date(2028, 2, 29)), dt.date(2027, 3, 1))


class Trips(Life):
    def setUp(self):
        super().setUp()
        self.things["places"] = [Thing("place", "1", "Home", start=on(-n, "20:00"), where=(Place("Home", "1", *HOME),), about="Lucerne, Switzerland") for n in range(1, 60)]
        self.things["places"] += [Thing("place", "2", "Beach", start=on(-n, "12:00"), where=(Place("Beach", "2", *LAKE),), about="Locarno, Switzerland") for n in (300, 301, 302)]
        # Work on every weekday until the 24th, and nothing after.
        self.things["calendar"] = [event(f"w{n}", "Work", on(n, "09:00"), on(n, "17:00")) for n in range(-60, 50) if (self.now + n * DAY).weekday() < 5 and not 15 <= n <= 20]

    def test_free_days(self):
        one, = self.of("trip-free")
        self.assertEqual((one.what, one.do, one.fill), ("6 free days, and Locarno", "trip", {"title": "Locarno", "from": "2026-05-28", "to": "2026-06-02"}))
        self.assertEqual(one.why, "Thursday 28 May to Tuesday 2 June has nothing in your calendar. You were in Locarno on 3 days, the last time in July 2025, 10 months ago.")

    def test_not_when(self):
        beach = [t for t in self.things["places"] if t.key == "2"]
        rest = [t for t in self.things["places"] if t.key == "1"]
        for why, places, more in (("you were there lately", [*rest, *beach, Thing("place", "2", "Beach", start=on(-30, "12:00"), where=(Place("Beach", "2", *LAKE),), about="Locarno, Switzerland")], []),
                                  ("it's next door", [*rest, *(Thing("place", "3", "Mill", start=on(-n, "12:00"), where=(Place("Mill", "3", 47.06, 8.31),), about="Ebikon, Switzerland") for n in (300, 301))], []),
                                  ("you were there once", [*rest, beach[0]], []),
                                  ("something's on", [*rest, *beach], [event("v", "Festival", on(17), on(19), where=(Place("Field"),)), *(event(f"s{n}", "Match", on(n, "15:00")) for n in range(3, 57) if (self.now + n * DAY).weekday() > 4)])):
            with self.subTest(why):
                self.things["places"], was = places, self.things["calendar"]
                self.things["calendar"] = [*was, *more]
                self.assertEqual(self.of("trip-free"), [])
                self.things["calendar"] = was

    def test_an_empty_calendar_says_nothing_about_weekdays(self):
        self.things["calendar"] = []
        one, = self.of("trip-free")
        self.assertEqual((one.fill["from"], one.fill["to"]), ("2026-05-16", "2026-05-17"))

    def test_a_trip_there_already(self):
        self.things["trips"] = [Thing("trip", "x", "Rome", start=on(14), end=on(22))]
        self.assertNotIn("2026-05-28", [s.fill["from"] for s in self.of("trip-free")])

    def test_noticed(self):
        found = [{"from": on(-12), "to": on(-10), "towns": ["Bern", EVIL]}, {"from": on(-400), "to": on(-399), "towns": ["Basel"]}]
        self.swap(suggest_trips.trips, "maybe", lambda viewer, taken: found)
        one, = self.of("trip-noticed")
        self.assertEqual((one.what, one.fill), ("Was Bern a trip?", {"title": "Bern", "from": on(-12), "to": on(-10)}))

    def test_what_a_coming_one_needs(self):
        from features.links import link_add
        kept = {"trips": [{"id": "x", "title": "Rome", "from": on(9), "to": on(12), "note": "", "list": []}], "no": []}
        self.swap(trips, "load", lambda: kept)
        self.things["trips"] = [Thing("trip", "x", "Rome", start=on(9), end=on(12))]
        one, = self.of("trip-coming")
        self.assertEqual(one.why, "It begins in 9 days, on Friday 22 May, and has no list and no document linked to it.")
        kept["trips"][0]["list"] = [{"text": "Socks", "done": False}]
        self.assertIn("has no document linked", self.of("trip-coming")[0].why)
        link_add({"kind": "trip", "key": "x", "title": "Rome", "at": {}}, {"kind": "document", "key": "41", "title": "Ticket", "at": {}})
        self.assertEqual(self.of("trip-coming"), [])
        kept["trips"][0]["list"], self.things["trips"] = [], [Thing("trip", "x", "Rome", start=on(30), end=on(33))]
        self.assertEqual(self.of("trip-coming"), [])


if __name__ == "__main__":
    unittest.main()
