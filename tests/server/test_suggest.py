"""The engine: what's shown and for how long, what you said no to, who may
ask, and what's written down."""
import datetime as dt
import json
import sqlite3
import threading
import time
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

from suggest_world import DAY, EVIL, NOW, Life, Thing, event, kinds, on, suggest
from world import DATA, HERE, MCP_APPS, card

from features import suggest_kept as kept
from features.suggest_facts import Facts, Past
from features.suggest_kinds import Suggestion

S = Suggestion


class Engine(Life):
    """With three kinds of its own instead of the real ones."""

    def setUp(self):
        super().setUp()
        self.found = {"late": [S("a", "Late A", "Since then.", "Open")], "soon": [S("b", "Soon B", "By then.", "Open", by=on(1))], "quiet": [S("c", "Quiet C", "So it is.", "Open")], "more": [S("d", "More D", "And so on.", "Open", strong=0.5)]}
        make = lambda id, **more: kinds.Kind(**{"id": id, "name": id.capitalize(), "about": "", "reads": ("tasks",), "app": "tasks", "find": lambda f: self.say(id), **more})
        self.kinds = {"late": make("late"), "soon": make("soon", good=2), "quiet": make("quiet", page_only=True), "more": make("more", app="contacts", reads=("chats",))}
        patch = mock.patch.dict(kinds.KINDS, self.kinds, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        kept.PERSON  # noqa: B018

    def say(self, id):
        got = self.found[id]
        if isinstance(got, Exception):
            raise got
        return got() if callable(got) else got

    def round(self, days=0):
        self.now = NOW + days * DAY
        suggest._found.clear()
        suggest.look(self.now)

    def day(self, place="day"):
        status, got = self.get("/api/suggest", **{"for": place})
        self.assertEqual(status, 200, got)
        return [x["key"] for x in got["items"]]

    def page(self):
        status, got = self.get("/api/suggest/all")
        self.assertEqual(status, 200, got)
        return got

    def good(self, path, **body):
        status, got = self.post(f"/api/suggest/{path}", body)
        self.assertEqual(status, 200, got)
        return got

    def test_the_order_and_who_shows_what(self):
        self.assertEqual(self.day(), [])
        self.round()
        self.assertEqual(self.day(), ["b", "d", "a"])
        self.assertEqual((self.day("tasks"), self.day("contacts"), self.day("books")), (["b"], ["d"], []))
        self.assertEqual({x["key"] for x in self.page()["items"]}, {"a", "b", "c", "d"})
        self.assertEqual(self.get("/api/suggest", **{"for": "nothing"})[0], 400)

    def test_three_at_most_and_one_of_each_kind(self):
        self.found["late"] = [S(f"a{n}", "A", "Since.", "Open", strong=n / 10) for n in range(9)]
        del kinds.KINDS["quiet"]
        kinds.KINDS["fourth"] = kinds.Kind("fourth", "F", "", ("tasks",), lambda f: [S("f", "F", "Yes.", "Open")], "tasks")
        self.round()
        self.assertEqual(len(self.day()), 3)
        self.assertEqual(len([x for x in self.page()["items"] if x["kind"] == "late"]), kinds.MOST)
        self.assertEqual(self.day("tasks"), ["b"])

    def test_it_rests_after_some_days(self):
        self.found = {"late": [], "quiet": [], "more": [], "soon": [S("b", "B", "So.", "Open")]}
        seen = []
        for n in range(34):
            self.round(n)
            seen += [n] if self.day() else []
            self.day()  # twice on a day counts once
        self.assertEqual(seen, [0, 1, 32, 33])

    def test_not_this_one_holds(self):
        self.round()
        self.good("no", kind="soon", key="b")
        self.assertNotIn("b", self.day())
        self.round(1)
        self.assertNotIn("b", self.day())
        self.assertEqual(self.get("/api/suggest/dismissed")[1]["items"][0]["what"], "Soon B")
        self.good("back", kind="soon", key="b")
        self.assertIn("b", self.day())
        self.assertEqual(self.get("/api/suggest/dismissed")[1]["items"], [])

    def test_until_it_begins_again(self):
        today = time.time()
        self.found["late"] = [S("a", "A", "So.", "Open", since=(dt.datetime.fromtimestamp(today, HERE) - DAY).date().isoformat())]
        self.round()
        self.good("no", kind="late", key="a")
        self.assertNotIn("a", self.day())
        self.found["late"] = [S("a", "A", "So.", "Open", since=(dt.datetime.fromtimestamp(today, HERE) + DAY).date().isoformat())]
        self.round()
        self.assertIn("a", self.day())

    def test_not_this_kind(self):
        asked = []
        self.found["late"] = lambda: asked.append(1) or []
        self.good("kind", kind="late", on=False)
        self.round()
        self.assertEqual(asked, [])
        self.assertEqual([k["on"] for k in self.page()["kinds"] if k["id"] == "late"], [False])
        self.good("kind", kind="late", on=True)
        self.round()
        self.assertEqual(asked, [1])
        self.assertEqual((self.post("/api/suggest/kind", {"kind": "nope", "on": False})[0], self.post("/api/suggest/kind", {"kind": "late", "on": "no"})[0]), (404, 400))

    def test_never_this_person(self):
        self.found["more"] = [S("m", "Mira", "So.", "Open", person=self.mira)]
        self.round()
        self.assertIn("m", self.day())
        self.good("never", person=self.mira, on=True)
        self.assertNotIn("m", self.day())
        self.assertEqual(self.get("/api/suggest/dismissed")[1], {"items": [], "more": 0, "never": [{"person": self.mira, "name": "Mira Falk"}]})
        self.assertEqual(self.page()["no"], 0)
        self.good("never", person=self.mira, on=False)
        self.assertIn("m", self.day())
        self.assertEqual(self.post("/api/suggest/never", {"person": "nobody", "on": True})[0], 404)

    def test_each_works_alone(self):
        self.found.update(late=kinds.NotThere("tasks: not set up"), soon=ValueError("Mira's secret"), quiet=kinds.Away("chats: too slow"))
        with mock.patch("builtins.print") as said:
            self.round()
        self.assertNotIn("secret", str(said.call_args_list))
        got = self.page()
        self.assertEqual([x["key"] for x in got["items"]], ["d"])
        self.assertEqual({k["id"]: k["why"] for k in got["kinds"]}, {"late": "Tasks isn't set up.", "soon": "It went wrong.", "quiet": "Chats didn't answer.", "more": ""})

    def test_a_slow_one_is_left_behind(self):
        go, began = threading.Event(), []
        self.addCleanup(go.set)
        self.found["soon"] = lambda: began.append(1) or go.wait(20) and []
        kinds.KINDS["soon"] = kinds.Kind("soon", "Soon", "", ("tasks",), lambda f: self.say("soon"), "tasks", limit=0.2)
        self.round()
        self.assertEqual({k["id"]: k["why"] for k in self.page()["kinds"]}["soon"], "It took too long.")
        self.assertEqual(self.day(), ["d", "a"])
        self.round()
        self.assertEqual((began, {k["id"]: k["why"] for k in self.page()["kinds"]}["soon"]), ([1], "It's still busy."))

    def test_a_page_doesnt_wait(self):
        go = threading.Event()
        self.addCleanup(go.set)
        self.round()
        self.found["late"] = lambda: go.wait(20) and []
        suggest._found["late"]["until"] = 0
        thread = threading.Thread(target=suggest.look, args=(NOW,), daemon=True)
        thread.start()
        time.sleep(0.1)
        began = time.monotonic()
        self.assertEqual(self.day(), ["b", "d", "a"])
        self.assertTrue(self.page()["looking"])
        self.assertLess(time.monotonic() - began, 3)
        go.set()
        thread.join(10)

    def test_broken_ones_are_left_out(self):
        self.found["late"] = [S("", "No key", "So.", "Open"), S("x", "", "So.", "Open"), S("x", "No why", "", "Open"), S("x", "Runs", "So.", "Open", do="delete"), S("x", "Odd", "So.", "Open", fill={"a": 1}), S("x", "Odd", "So.", "Open", by="soon"), None,
                              S("fine", "Fine\nand\tshort " + "x" * 900, "So.", "Open")]
        self.round()
        one, = [x for x in self.page()["items"] if x["kind"] == "late"]
        self.assertEqual((one["key"], one["what"][:15], len(one["what"])), ("fine", "Fine and short ", kinds.WORDS))

    def test_midnight_and_the_day_its_too_late(self):
        self.round()
        self.now = dt.datetime(2026, 5, 13, 23, 59, 59, tzinfo=HERE)
        self.assertIn("b", self.day())
        self.now += dt.timedelta(seconds=2)
        self.assertEqual(self.day(), [])  # what was true yesterday isn't shown today
        suggest.look(self.now)
        self.assertIn("b", self.day())
        self.now += DAY
        suggest.look(self.now)
        self.assertNotIn("b", self.day())  # by was the 14th

    def test_another_time_zone(self):
        asked = []
        self.found["late"] = lambda: asked.append(1) or []
        suggest.look(NOW)
        suggest.look(NOW)
        suggest.look(NOW.astimezone(ZoneInfo("Asia/Tokyo")))
        self.assertEqual(len(asked), 2)

    def test_only_what_is_due_again(self):
        asked = []
        kinds.KINDS["late"] = kinds.Kind("late", "Late", "", ("tasks",), lambda f: asked.append(1) or [], "tasks", every=6)
        suggest.look(NOW)
        suggest.look(NOW)
        self.assertEqual(asked, [1])
        self.assertTrue(self.good("look")["ok"])
        self.assertFalse(self.good("look")["ok"])
        suggest.look(NOW)
        self.assertEqual(asked, [1, 1])

    def test_only_you_in_the_page(self):
        self.round()
        for method, path, body in (("GET", "/api/suggest?for=day", None), ("GET", "/api/suggest/all", None), ("GET", "/api/suggest/dismissed", None), *(("POST", f"/api/suggest/{p}", {}) for p in ("no", "back", "kind", "never", "look"))):
            with self.subTest(path):
                status, got = self.ask(method, path, body, login=False)
                self.assertIn(status, (401, 403))
                self.assertNotIn("items", got if isinstance(got, dict) else {})
        names = [t["name"] for t in self.mcp("tools/list", {}, tuple(MCP_APPS), True)["result"]["tools"]]
        self.assertFalse([n for n in names if "suggest" in n])

    def test_what_isnt_a_kind_or_a_key(self):
        for body, status in (({"kind": "nope", "key": "a"}, 404), ({"kind": "person", "key": "a"}, 404), ({"kind": "late", "key": ""}, 400), ({"kind": "late", "key": "x" * 1001}, 400), ({"kind": "late", "key": 7}, 400), ({"kind": ["late"], "key": "a"}, 404), ({}, 404), ([], 400)):
            self.assertEqual(self.post("/api/suggest/no", body)[0], status, body)

    def test_what_is_written_down(self):
        self.found["more"] = [S("m", "Mira's secret", "Because of a secret.", "Open", person=self.mira)]
        self.round()
        self.day()
        self.good("no", kind="more", key="m")
        self.good("never", person=self.mira, on=True)
        self.good("no", kind="late", key=EVIL)
        file = DATA / "suggestions.db"
        self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(b"secret", file.read_bytes())
        with sqlite3.connect(file) as db:
            self.assertEqual({t: [c[1] for c in db.execute(f"PRAGMA table_info({t})")] for t, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}, {"no": ["kind", "key", "at"], "off": ["kind"], "shown": ["kind", "key", "day"]})
            self.assertEqual({tuple(r) for r in db.execute("SELECT kind, key FROM no")}, {("more", "m"), ("person", self.mira), ("late", EVIL)})


class Names(Life):
    def test_of_what_you_said_no_to(self):
        for kind, key in (("trip-coming", "t1"), ("birthday", self.mira), ("trip-free", "2026-05-20"), ("photos-day", "2026-05-09"), ("trip-photos", "gone"), ("lost-touch", "gone")):
            suggest.no(kind, key)
        self.assertEqual({x["kind"]: x["what"] for x in suggest.dismissed()["items"]}, {"trip-coming": "Two lakes", "birthday": "Mira Falk", "trip-free": "Free days from 2026-05-20", "photos-day": "Photos of 2026-05-09",
                                                                                 "trip-photos": "Something that isn't there any more", "lost-touch": "Something that isn't there any more"})


class TheRealOnes(Life):
    """One round over the made-up world, through the register itself."""

    def test_every_kind_gets_through(self):
        suggest.look()
        got = suggest.page()
        self.assertNotIn("It went wrong.", [k["why"] for k in got["kinds"]], got["kinds"])
        self.assertEqual(len(got["kinds"]), len(kinds.KINDS))
        for k in kinds.KINDS.values():
            self.assertTrue(k.name and k.about and k.reads and k.find.__module__.startswith("features.suggest_"), k.id)

    def test_what_is_private(self):
        self.assertEqual({k.id for k in kinds.KINDS.values() if not k.private}, {"birthday", "trip-coming", "trip-photos", "same-day", "task-plan", "event-prep", "paper-due", "book-left", "listen-left", "watch-left", "recipe-again"})

    def test_hostile_titles_are_only_text(self):
        self.things["trips"] = [Thing("trip", "x", EVIL, start=on(-10), end=on(-8))]
        self.things["gallery"] = [Thing("photo", f"p{n}", "A photo", start=on(-9, "12:00"), names=(EVIL,)) for n in range(12)]
        one, = self.of("trip-photos")
        self.assertIn(EVIL.split("\u202e")[0], one.why)
        suggest._found["trip-photos"] = {"at": 0, "day": (NOW.date(), ""), "ones": [one], "why": "", "until": 0}
        status, got = self.get("/api/suggest", **{"for": "day"})
        self.assertEqual((status, got["items"][0]["about"][0]["title"], got["items"][0]["do"]), (200, EVIL, "photos"))
        self.assertNotIn("\n", json.dumps(got))

    def test_a_question_that_is_too_big_is_split(self):
        f = self.facts()
        self.things["chats"] = [Thing("chat", f"c{n}", "x", start=on(-(n % 7), "12:00"), who=(self.mira,)) for n in range(350)]
        real = f.asked
        f.asked = lambda *a: real(*a)[:200]
        self.assertEqual(len(f.between("chats", (NOW - 6 * DAY).date(), NOW.date())), 350)

    def test_the_past_comes_in_pieces(self):
        self.chat(*range(1, 360, 3))
        from suggest_world import Given
        f, n = Given(self.things), 0
        while f.kept.fill(f, {"chats"}, float("inf")):
            n += 1
        self.assertEqual(n, 6)
        self.assertTrue(f.whole(("chats",)))
        first, rows = f.past("chats")
        self.assertEqual(len(rows), 120)
        f.questions.clear()
        self.assertFalse(f.kept.fill(f, {"chats"}, float("inf")))
        self.assertEqual(f.questions, [])
        self.assertIsInstance(Facts(NOW).kept, Past)

    def test_people_named_in_titles(self):
        from features.suggest_facts import called
        self.assertEqual((called("Dinner with Lena Ott and Toni"), called("Lena"), called("Mirabelle jam")), ({card("Lena Ott"), card("Toni Sample")}, set(), set()))
        self.things["calendar"] = [event("e", "x", on(-1))]


if __name__ == "__main__":
    unittest.main()
