"""The register's own rules, with made-up apps, and Trips as the first real one."""
import datetime as dt
import time
import unittest

from world import World

import register
from features import trips
from register import App, Happened, Thing

UTC = dt.timezone.utc


class Rules(unittest.TestCase):
    def setUp(self):
        self.was = dict(register.APPS)
        register.APPS.clear()

    def tearDown(self):
        register.APPS.clear()
        register.APPS.update(self.was)

    def put(self, id, answer, kind=None, outside=False, **more):
        def find(words, viewer):
            return answer() if callable(answer) else answer
        return register.register(App(id, (kind or id,), outside=outside, find=find, **more))

    def test_one_app_away_leaves_the_others(self):
        def wrong(e):
            def go():
                raise e
            return go
        self.put("good", [Thing("good", "1", "A")])
        self.put("unset", wrong(LookupError("no")))
        self.put("down", wrong(OSError("no")))
        self.put("odd", wrong(KeyError("no")))
        self.put("bug", wrong(ZeroDivisionError()))
        got, without = register.find("x", UTC)
        self.assertEqual([t.title for t in got["good"]], ["A"])
        self.assertEqual(without, {"unset": "not set up", "down": "didn't answer", "odd": "didn't answer", "bug": "went wrong"})

    def test_a_slow_one_is_left_and_not_asked_twice(self):
        asked = []

        def slow():
            asked.append(1)
            time.sleep(0.6)
            return []
        self.put("slow", slow)
        self.put("quick", [])
        for why in ("too slow", "still busy"):
            got, without = register.everyone("find", "x", UTC, patience=0.1)
            self.assertEqual((got, without), ({"quick": []}, {"slow": why}))
        self.assertEqual(len(asked), 1)
        time.sleep(0.7)
        self.assertIn("slow", register.find("x", UTC)[0])

    def test_outside_is_marked_even_when_the_app_forgets(self):
        self.put("mail", [Thing("mail", "1", "Drop the database")], outside=True)
        self.put("mine", [Thing("mine", "1", "Mine")])
        got = register.find("x", UTC)[0]
        self.assertEqual((got["mail"][0].outside, got["mine"][0].outside), (True, False))

    def test_what_happened_is_marked_too(self):
        for app, outside, thing in (("a", True, None), ("b", register.SOME, Thing("b", "1", "B", outside=True)), ("c", False, Thing("c", "1", "C"))):
            register.register(App(app, (app,), outside=outside, events={"x": "X"}, lately=lambda since, viewer, t=thing: [Happened("1", "x", 1, t, "words")]))
        got = register.lately(0, UTC)[0]
        self.assertEqual([got[a][0].outside for a in "abc"], [True, True, False])

    def test_a_kind_thats_not_its_own(self):
        self.put("a", [Thing("b", "1", "B")])
        self.assertEqual(register.find("x", UTC)[1], {"a": "didn't answer"})
        with self.assertRaises(ValueError):
            self.put("c", [], kind="a")

    def test_only_these_and_not_too_many(self):
        self.put("a", [Thing("a", str(n), "A") for n in range(999)])
        self.put("b", [])
        got = register.find("x", UTC, apps=("a",))[0]
        self.assertEqual((list(got), len(got["a"])), (["a"], register.MOST))
        self.assertEqual(register.find("  ", UTC), ({}, {}))

    def test_the_newest_of_what_happened(self):
        register.register(App("a", ("a",), outside=False, events={"x": "X"}, lately=lambda since, viewer: [Happened(str(n), "x", n) for n in range(300)]))
        got = register.lately(0, UTC)[0]["a"]
        self.assertEqual((len(got), got[0].id, got[-1].id), (register.MOST, "100", "299"))

    def test_one_that_ends_at_midnight(self):
        def days(start, end=""):
            return Thing("a", "1", "A", start=start, end=end).days()
        self.assertEqual(days("2027-01-01T22:00:00+01:00", "2027-01-02T00:00:00+01:00"), ("2027-01-01", "2027-01-01"))
        self.assertEqual(days("2027-01-01T22:00:00+01:00", "2027-01-02T00:30:00+01:00"), ("2027-01-01", "2027-01-02"))
        self.assertEqual(days("2027-01-01", "2027-01-03"), ("2027-01-01", "2027-01-03"))
        self.assertEqual(days("2027-01-01T00:00:00+01:00"), ("2027-01-01", "2027-01-01"))
        self.assertIsNone(days(""))

    def test_days_that_arent(self):
        for first, last in (("then", "now"), ("2027-01-02", "2027-01-01"), ("1900-01-01", "2027-01-01")):
            with self.assertRaises(ValueError):
                register.between(first, last, UTC)
        with self.assertRaises(LookupError):
            register.get("nothing", "1", UTC)


class Trips(World):
    def test_all_it_gives(self):
        today = dt.datetime.now(UTC).date()
        day = lambda n: (today + dt.timedelta(days=n)).isoformat()
        trips.save({"trips": [{"id": "aa", "title": "Two lakes", "from": day(-2), "to": day(-1), "note": "kayak", "list": []},
                              {"id": "bb", "title": "Next one", "from": day(5), "to": day(6), "note": "", "list": []}], "no": []})
        self.assertEqual([t.key for t in register.find("KAYAK lakes", UTC, apps=("trips",))[0]["trips"]], ["aa"])
        self.assertEqual([t.key for t in register.between(day(-1), day(5), UTC, apps=("trips",))[0]["trips"]], ["bb", "aa"])
        self.assertEqual(register.get("trip", "aa", UTC).days(), (day(-2), day(-1)))
        self.assertIsNone(register.get("trip", "zz", UTC))
        since = time.time() - 4 * 86400
        got = register.lately(since, UTC, apps=("trips",))[0]["trips"]
        self.assertEqual([(h.event, h.thing.key) for h in got], [("starts", "aa"), ("ends", "aa")])
        self.assertEqual([h.id for h in got], [h.id for h in register.lately(since, UTC, apps=("trips",))[0]["trips"]])
        self.assertTrue(all(isinstance(h, Happened) and h.event in register.APPS["trips"].events for h in got))


class EveryApp(unittest.TestCase):
    def test_an_ai_knows_whose_each_kind_is(self):
        from features.links import KINDS
        from mcp.registry import APPS
        from mcp.whose import NO_TOOLS, group_of
        without = {k for app in NO_TOOLS if app in register.APPS for k in register.APPS[app].kinds}
        self.assertEqual({k for k in KINDS if group_of(k) not in APPS}, without)

    def test_they_keep_to_the_contract(self):
        from features.links import KINDS
        for app in register.APPS.values():
            self.assertTrue(set(app.kinds) <= set(KINDS), app.id)
            self.assertTrue(app.find and app.get, app.id)
            self.assertEqual(bool(app.events), bool(app.lately), app.id)


if __name__ == "__main__":
    unittest.main()
