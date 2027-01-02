"""Around this (features/around.py): what shares a thing's day, place or people,
found through a register made up here, and who may ask."""
import ast
import datetime as dt
import json
import threading
import time
from pathlib import Path
from unittest import mock

from world import DATA, HERE, STORAGE, World, Y, card

import register
from features import around
from features.links import link_add, links_of
from mcp import keys
from mcp.registry import APPS as MCP_APPS
from register import Place, Thing
from web import router

EVIL = '</script><img src=x onerror=alert(1)>\u202e"; DROP TABLE no;--'
DAY = f"{Y}-05-13"
LAKE, SHORE, FAR = Place("Lakeville", None, 47.0, 8.3), Place("The pier", None, 47.009, 8.3), Place("Hilltop", None, 46.0, 8.3)


def on(clock, day=DAY, zone=HERE):
    return dt.datetime.fromisoformat(f"{day}T{clock}").replace(tzinfo=zone).isoformat()


def thing(kind, key, start="", end="", **more):
    return Thing(kind, key, more.pop("title", f"{kind} {key}"), start=start, end=end, **more)


class Made(World):
    """A register of made-up things: {app: [Thing], or a function that raises or waits}."""

    def setUp(self):
        super().setUp()
        self.mira, self.jonas = card("Mira Falk"), card("Jonas Brandt")
        self.things, self.asked = {}, []
        fakes = {a.id: self.fake(a) for a in register.APPS.values()}
        one = mock.patch.dict(register.APPS, fakes)
        one.start()
        self.addCleanup(one.stop)
        register._busy.clear()

    def fake(self, app):
        def of():
            have = self.things.get(app.id, [])
            return have() if callable(have) else have

        def between(first, last, viewer):
            self.asked.append((app.id, first, last))
            return [t for t in of() if t.start and t.days()[0] <= last and t.days()[1] >= first]

        def get(kind, key, viewer):
            return next((t for t in of() if (t.kind, t.key) == (kind, key)), None)

        def find(words, viewer):
            return [t for t in of() if words.casefold() in t.title.casefold()]
        return register.App(app.id, app.kinds, app.outside, app.private, find, get, app.between and between)

    def near(self, me, **more):
        return around.near(me, HERE, **more)[0]

    def said(self, me, **more):
        return {m.thing.key: m.says for m in self.near(me, **more)}


class Shared(Made):
    def test_day_place_and_people(self):
        me = thing("event", "me", on("12:00"), on("14:00"), where=(LAKE,), who=(self.mira,))
        self.things = {"tasks": [thing("task", "day", DAY)], "calendar": [thing("event", "near", on("09:00", f"{Y}-05-15"), where=(SHORE,))], "phone": [thing("call", "with", on("18:00", f"{Y}-05-10"), who=(self.mira,))],
                       "gallery": [thing("photo", "all", on("13:00"), where=(LAKE,), names=("Mira Falk",)), thing("photo", "far", on("13:00", f"{Y}-05-16"), where=(FAR,))]}
        got = self.near(me)
        self.assertEqual([m.thing.key for m in got], ["all", "with", "day", "near"])
        self.assertEqual([m.says for m in got], ["Same time, at Lakeville, with Mira Falk", f"On 10 May {Y}, with Mira Falk", "Same day", f"On 15 May {Y}, near Lakeville"])
        self.assertEqual([m.shares for m in got], [["day", "place", "people"], ["people"], ["day"], ["place"]])

    def test_several_shared_come_first(self):
        me = thing("event", "me", on("12:00"), on("13:00"), who=(self.mira, self.jonas))
        self.things = {"tasks": [thing("task", "a", DAY)], "chats": [thing("chat", "later", on("20:00"), who=(self.mira,))], "phone": [thing("call", "both", on("10:00", f"{Y}-05-12"), who=(self.mira, self.jonas))]}
        self.assertEqual([m.thing.key for m in self.near(me)], ["later", "both", "a"])
        self.assertEqual(self.said(me)["both"], f"On 12 May {Y}, with Jonas Brandt and Mira Falk")

    def test_midnight(self):
        late = thing("event", "me", on("22:00"), on("00:00", f"{Y}-05-14"))
        self.things = {"tasks": [thing("task", "that day", DAY), thing("task", "next day", f"{Y}-05-14")], "phone": [thing("call", "as it ends", on("00:00", f"{Y}-05-14")), thing("call", "last minute", on("23:59"))]}
        self.assertEqual(set(self.said(late)), {"that day", "last minute"})
        over = thing("event", "me", on("22:00"), on("02:00", f"{Y}-05-14"))
        self.assertEqual(set(self.said(over)), {"that day", "next day", "as it ends", "last minute"})
        self.assertEqual(self.said(over)["as it ends"], "Same time")

    def test_one_after_the_other_isnt_the_same_time(self):
        me = thing("event", "me", on("12:00"), on("13:00"))
        self.things = {"calendar": [thing("event", "after", on("13:00"), on("14:00")), thing("event", "over", on("12:30"), on("14:00"))]}
        self.assertEqual(self.said(me), {"over": "Same time", "after": "Same day"})

    def test_time_zones(self):
        away = dt.timezone(dt.timedelta(hours=-8))
        photo = thing("photo", "me", on("20:00", DAY, away))  # its day is the one where you were
        self.things = {"journal": [thing("entry", "there", DAY)], "phone": [thing("call", "at once", on("05:00", f"{Y}-05-14"), on("07:00", f"{Y}-05-14"))], "tasks": [thing("task", "here", f"{Y}-05-14")]}
        got = {m.thing.key: m.says for m in (around.shared(photo, t, HERE) for a in self.things.values() for t in a) if m}
        self.assertEqual(got, {"there": "Same day", "at once": "Same time"})

    def test_over_several_days(self):
        trip = thing("trip", "me", DAY, f"{Y}-05-16")
        self.things = {"tasks": [thing("task", "first", DAY), thing("task", "last", f"{Y}-05-16"), thing("task", "over", f"{Y}-05-17")], "calendar": [thing("event", "long", f"{Y}-05-10", f"{Y}-05-14")]}
        self.assertEqual(self.said(trip), {"first": f"On 13 May {Y}, during it", "last": f"On 16 May {Y}, during it", "long": f"10 May to 14 May {Y}"})
        self.things = {"trips": [trip]}
        self.assertEqual(self.said(thing("task", "x", f"{Y}-05-15")), {"me": f"13 May to 16 May {Y}, this day in it"})

    def test_a_very_long_one_is_cut(self):
        self.things = {"trips": [thing("trip", "me", f"{Y}-01-01", f"{Y}-12-31")], "tasks": [thing("task", "in", f"{Y}-02-01"), thing("task", "after", f"{Y}-09-01")]}
        got = around.around("trip", "me", HERE)
        self.assertEqual((got["cut"], [x["key"] for x in got["items"]]), (around.DAYS, ["in"]))

    def test_places(self):
        def both(a, b):
            m = around.shared(thing("place", "1", where=(a,)), thing("event", "e", where=(b,)), HERE)
            return m and m.says
        self.assertEqual(both(Place("Boathouse", 1), Place("Other words", 1)), "At Boathouse")
        self.assertEqual(both(LAKE, SHORE), "Near Lakeville")
        self.assertIsNone(both(LAKE, FAR))
        self.assertEqual(both(Place("The  Mill"), Place("the mill")), "At The  Mill")
        self.assertIsNone(both(Place("The Mill", None, 47.0, 8.3), Place("The Mill", None, 46.0, 8.3)))  # two of the same name
        self.assertIsNone(both(Place(""), Place("")))

    def test_who(self):
        mine, theirs = thing("event", "a", title="Lunch with Mira"), thing("event", "b", title="Lunch with Mira", outside=True)
        who = around.Who()
        self.assertEqual((who.of(mine), who.of(theirs)), ({self.mira}, set()))  # a stranger's title says nothing
        self.assertEqual(who.of(thing("photo", "p", names=("Mira Falk",))), {self.mira})
        self.assertEqual(who.of(thing("document", "d", names=("Mira Falk",), outside=True)), set())
        with mock.patch.object(around.people, "you", lambda: {self.mira}):  # you're in everything
            self.assertEqual(around.Who().of(thing("call", "c", who=(self.mira,))), set())

    def test_a_person_has_no_day(self):
        now = dt.datetime.now(HERE)
        me, call = thing("person", self.mira, who=(self.mira,)), thing("call", "c", (now - dt.timedelta(days=20)).isoformat(), who=(self.mira,))
        old = thing("call", "old", (now - dt.timedelta(days=200)).isoformat(), who=(self.mira,))
        self.things = {"contacts": [me], "phone": [call, old], "tasks": [thing("task", "t", now.date().isoformat())]}
        self.assertEqual([m.thing.key for m in self.near(me)], ["c"])
        self.assertEqual([m.thing.key for m in self.near(me, back=366)], ["c", "old"])
        self.assertNotIn("tasks", {a for a, *_ in self.asked})  # it can't say who

    def test_who_its_with_is_there_too(self):
        boathouse = thing("place", "7", where=(Place("Boathouse", 7),))
        self.things = {"contacts": [thing("person", self.mira, who=(self.mira,))], "places": [boathouse]}
        me = thing("event", "me", on("12:00"), who=(self.mira,), where=(Place("Boathouse", 7),))
        self.assertEqual(self.said(me), {self.mira: "Who it's with", "7": "Where it is"})


class Page(Made):
    def test_what_the_page_gets(self):
        self.things = {"calendar": [thing("event", "me", on("12:00"), on("13:00"))], "tasks": [thing("task", str(n), DAY, at={"project": "1"}) for n in range(8)]}
        link_add({"kind": "event", "key": "me", "title": "me"}, {"kind": "task", "key": "1", "title": "one"})
        status, got = self.get("/api/around", kind="event", key="me", tz=str(HERE), day=DAY)
        self.assertEqual((status, len(got["items"]), got["more"], got["away"], got["has"]), (200, 3, {"tasks": 5}, [], {"day": True, "place": False, "people": False}))
        self.assertEqual({k: got["items"][1][k] for k in ("kind", "key", "at", "app", "says", "linked")}, {"kind": "task", "key": "1", "at": {"project": "1"}, "app": "tasks", "says": "Same day", "linked": True})
        got = self.get("/api/around", kind="event", key="me", tz=str(HERE), apps="tasks", each=50)[1]
        self.assertEqual((len(got["items"]), got["more"]), (8, {}))
        self.assertEqual(len(links_of("event", "me")), 1)  # looking makes none

    def test_which_time_of_one_that_comes_back(self):
        self.things = {"calendar": [thing("event", "me", on("12:00", f"{Y}-05-20")), thing("event", "me", on("12:00"))], "tasks": [thing("task", "that week", DAY), thing("task", "the next", f"{Y}-05-20")]}
        for day, want in ((DAY, "that week"), (f"{Y}-05-20", "the next")):
            self.assertEqual([x["key"] for x in around.around("event", "me", HERE, day)["items"]], [want])

    def test_nothing_to_go_by(self):
        self.things = {"web": [thing("page", "https://lake.example.org/")]}
        got = around.around("page", "https://lake.example.org/", HERE)
        self.assertEqual((got["has"], got["items"]), ({"day": False, "place": False, "people": False}, []))
        self.assertEqual(self.asked, [])

    def test_gone_or_odd(self):
        self.assertEqual(self.get("/api/around", kind="task", key="99")[0], 404)
        for q in ({"kind": "nothing", "key": "1"}, {"kind": "task", "key": "1", "day": "soon"}, {"kind": "task", "key": "1", "each": "x"}):
            self.assertEqual(self.get("/api/around", **q)[0], 400, q)

    def test_apps_that_are_away(self):
        def broken():
            raise OSError("no")

        def never():
            raise LookupError("no")
        self.things = {"tasks": [thing("task", "me", DAY)], "journal": [thing("entry", "e", DAY)], "mail": broken, "torrents": never}
        got = around.around("task", "me", HERE)
        self.assertEqual(([x["key"] for x in got["items"]], got["away"]), (["e"], ["mail"]))  # one that was never set up isn't missed
        self.things["tasks"] = broken
        status, said = self.get("/api/around", kind="task", key="me")
        self.assertEqual(status, 404)
        self.assertIn("didn't answer", said["error"])

    def test_a_slow_app_holds_up_nobody(self):
        go = threading.Event()
        self.addCleanup(go.set)
        self.things = {"journal": [thing("entry", "e", DAY)], "mail": lambda: go.wait(20) and []}
        began = time.monotonic()
        matches, away = around.near(thing("task", "me", DAY), HERE, patience=1)
        self.assertLess(time.monotonic() - began, 3)
        self.assertEqual(([m.thing.key for m in matches], away), (["e"], {"mail": "too slow"}))

    def test_two_at_once_both_get_an_answer(self):
        self.things = {"journal": lambda: time.sleep(0.4) or [thing("entry", "e", DAY)]}
        got = []
        both = [threading.Thread(target=lambda: got.append(around.near(thing("task", "me", DAY), HERE, patience=8))) for _ in range(2)]
        [t.start() for t in both]
        [t.join() for t in both]
        self.assertEqual([([m.thing.key for m in found], away) for found, away in got], [(["e"], {})] * 2)

    def test_hostile_titles_stay_text(self):
        self.things = {"tasks": [thing("task", "me", DAY)], "mail": [thing("mail", "m1|x", on("12:00"), title=EVIL, outside=True)]}
        item = self.get("/api/around", kind="task", key="me", tz=str(HERE))[1]["items"][0]
        self.assertEqual((item["title"], item["says"], item["outside"]), (EVIL, "Same day", True))

    def test_the_search(self):
        self.things = {"tasks": [thing("task", str(n), title="Oil the oars") for n in range(9)], "recipes": [thing("recipe", "oar", title="Oar cake"), thing("meal", "1", title="Oar cake")], "code": lambda: 1 / 0}
        status, got = self.get("/api/connect/find", q="oar", tz=str(HERE))
        self.assertEqual((status, len(got["items"]), got["away"]), (200, 8, ["code"]))
        self.assertEqual([x["kind"] for x in self.get("/api/connect/find", q="oar", kind="meal")[1]["items"]], ["meal"])
        self.assertEqual(len(self.get("/api/connect/find", q="oar", apps="tasks")[1]["items"]), 6)
        self.assertEqual(self.get("/api/connect/find", q=" ")[1]["items"], [])
        self.assertEqual(self.get("/api/connect/find", q="oar", kind="x")[0], 400)

    def test_nothing_is_kept(self):
        self.things = {"tasks": [thing("task", "me", DAY)], "journal": [thing("entry", "e", DAY)]}
        around.around("task", "me", HERE)
        before = {f: f.read_bytes() for f in DATA.rglob("*") if f.is_file()}
        around.around("task", "me", HERE)
        self.assertEqual({f: f.read_bytes() for f in DATA.rglob("*") if f.is_file()}, before)


class Yours(World):
    """Only for the page you're logged in to."""
    ADDRESSES = ("/api/around", "/api/connect/find")

    def test_no_key_and_no_tool(self):
        key = keys.make("Tests", list(MCP_APPS), True, MCP_APPS)["key"]
        for path in self.ADDRESSES:
            for headers in (None, {"Authorization": f"Bearer {key}"}):
                self.assertIn(self.ask("GET", path, login=False, headers=headers, kind="trip", key="t1", q="boat")[0], (401, 403), path)

    def test_no_login_gets_past_the_page_check(self):
        for path in self.ADDRESSES:
            sent, req = [], mock.Mock()
            req.logged_in.return_value, req.send_json = False, lambda status, said: sent.append(status)
            router._routes["GET", path].answer(req)
            self.assertEqual(sent, [403], path)

    def test_nothing_for_an_ai_or_an_automation_knows_it(self):
        app = Path(around.__file__).parents[1]
        for file in (*app.glob("mcp/*.py"), *app.glob("features/ai*.py"), *app.glob("features/automations*.py"), *app.glob("routes/ai*.py"), *app.glob("routes/mcp*.py")):
            tree = ast.parse(file.read_text())
            brought = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertFalse({"around", "features.around"} & brought, file.name)
            self.assertNotIn("/api/around", file.read_text(), file.name)
            self.assertNotIn("/api/connect", file.read_text(), file.name)

    def test_locked_parts(self):
        from core.settings import save_settings
        day, top = f"{Y}-05-10", STORAGE / "Notes" / "Journal"
        for part in ("Diary", "Dreams"):
            (top / part).mkdir(parents=True)
            (top / part / f"{day}.md").write_text("About marmalade")
        (top / "Dreams" / ".journal-lock.json").write_text("{")
        save_settings({"journalFolder": "/user/Notes/Journal", "vaults": ["/user/Notes"]})
        got = around.around("trip", "t1", HERE, apps=("journal", "luna", "files"), each=50)
        self.assertIn("Diary", json.dumps(got))
        self.assertNotIn("Dreams", json.dumps(got))
        self.assertNotIn("Dreams", json.dumps(self.get("/api/connect/find", q="marmalade", tz=str(HERE))[1]))
        self.assertEqual(self.get("/api/around", kind="entry", key=f"/user/Notes/Journal/Dreams/{day}.md")[1], {"error": "It isn't there any more."})

    def test_the_whole_made_up_life(self):
        self.dialled()
        began = time.monotonic()
        got = around.around("trip", "t1", HERE)
        took = time.monotonic() - began
        began = time.monotonic()
        around.around("trip", "t1", HERE, apps=[a for a in register.APPS if a != "mail"])  # whose server isn't there, and is waited for
        print(f"\nAround a trip of three days: {took:.2f} s with a mail server that's away, {time.monotonic() - began:.2f} s without, {len(got['items'])} shown")
        self.assertLess(took, around.PATIENCE + 2)
        self.assertLessEqual({"photo", "call", "place", "memo", "event"}, {x["kind"] for x in got["items"]})
        lunch = around.around("event", "ev-lunch-0001", HERE)
        self.assertEqual((lunch["items"][0]["says"], lunch["items"][0]["kind"]), ("Same time, with Mira Falk", "photo"))
