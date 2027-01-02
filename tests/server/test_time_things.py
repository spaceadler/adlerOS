"""Around an event, other apps' days in Calendar, a place's page, and the three
comparisons: each when there's something and when there isn't, with an app away,
strangers' words, hidden places, the journal, and the fourteen days it takes."""
import datetime as dt
import os
from unittest import mock

from world import HERE, P, STORAGE, TODAY, Y, World, at, away, card

from features import chats_people, links, time_calendar as around, time_metrics as metrics, time_places
from features.places import opened as places_db
from features.tasks import tasks_write
from features.time_watch import opened as time_db

EVIL = "<img src=x onerror=alert(1)> \u202egnp"


class Events(World):
    def people(self, uid):
        return self.get("/api/time/event/people", uid=uid, tz="Europe/Zurich")

    def test_who_is_coming_and_how_to_write(self):
        chats = {"chats": [{"room": "!old:example.org", "app_name": "Signal", "old": True}, {"room": "!j:example.org", "app_name": "Signal", "old": False}]}
        with mock.patch.object(chats_people, "person", lambda who: chats if who == card("Jonas Brandt") else {"chats": []}):
            status, got = self.people("ev-plan-0001")
        self.assertEqual(status, 200, got)
        self.assertEqual([p for p in got["people"] if p["name"] == "Jonas Brandt"], [{"id": card("Jonas Brandt"), "name": "Jonas Brandt", "chat": {"room": "!j:example.org", "app": "Signal"}, "email": "jonas@example.org"}])

    def test_somebody_who_isnt_certain_is_only_a_name(self):
        """Two Lenas: neither is offered."""
        with mock.patch.object(chats_people, "person", lambda who: {"chats": []}):
            got = self.people("ev-coffee-0001")[1]
        self.assertEqual(got["people"], [])

    def test_chats_away_leaves_the_rest(self):
        with mock.patch.object(chats_people, "person", side_effect=OSError("away")):
            got = self.people("ev-plan-0001")[1]
        self.assertTrue(got["people"])
        self.assertTrue(all(p["chat"] is None for p in got["people"]))

    def test_an_event_thats_gone(self):
        self.assertEqual(self.people("nope")[0], 404)

    def test_photos_once_its_over(self):
        ask = lambda start, end: self.get("/api/time/event/photos", start=start, end=end, tz="Europe/Zurich")
        status, got = ask(f"{Y}-05-10T10:00:00.000Z", f"{Y}-05-10T11:00:00.000Z")  # 12 to 13 here
        self.assertEqual((status, got["total"]), (200, 1), got)
        self.assertEqual(ask(f"{Y}-05-10", f"{Y}-05-12")[1]["total"], 3)
        later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)
        self.assertEqual(ask(f"{Y}-05-10T10:00:00Z", later.isoformat())[0], 400, "over sixty days")
        self.assertEqual(ask((later - dt.timedelta(hours=2)).isoformat(), later.isoformat())[1]["total"], 0)
        self.assertEqual(ask("x", "y")[0], 400)
        away.add("immich")
        self.assertEqual(ask(f"{Y}-05-10", f"{Y}-05-11")[0], 502)

    def test_a_memo_recorded_during_it_until_its_linked(self):
        memo = STORAGE / "Voice Memos" / "Idea.m4a"
        os.utime(memo, (at(f"{Y}-05-10", "12:40"),) * 2)
        ask = lambda: self.get("/api/time/event/memos", uid="ev-lunch-0001", start=f"{Y}-05-10T10:00:00Z", end=f"{Y}-05-10T11:00:00Z", tz="Europe/Zurich")[1]["memos"]
        got = ask()
        self.assertEqual([m["name"] for m in got], ["Idea"])
        links.link_add({"kind": "event", "key": "ev-lunch-0001", "title": "Lunch", "at": {}}, {"kind": "memo", "key": got[0]["path"], "title": "Idea", "at": {}})
        self.assertEqual(ask(), [])

    def test_its_place_and_the_way(self):
        with places_db() as db:
            db.execute("UPDATE spots SET lat = 47.2 WHERE place = 3")
            for day in ("11", "12", "13"):
                db.execute("INSERT INTO stays VALUES (?, ?, 3, 0)", (at(f"{Y}-06-{day}", "08:00"), at(f"{Y}-06-{day}", "08:30")))
                db.execute("INSERT INTO stays VALUES (?, ?, 1, 0)", (at(f"{Y}-06-{day}", "08:50"), at(f"{Y}-06-{day}", "10:00")))
        ask = lambda where: self.post("/api/time/event/place", {"location": where, "tz": "Europe/Zurich"})[1]["place"]
        got = ask("Boathouse")
        self.assertEqual((got["id"], got["visits"], got["ways"]), (1, 4, [{"from": "Corner bakery", "minutes": 20, "times": 3}]))
        self.assertIsNone(ask("Boat cellar"), "a hidden one")
        for nothing in ("", EVIL, "Somewhere else"):
            self.assertIsNone(ask(nothing), nothing)


class Bars(World):
    def bars(self, what, first, last):
        return self.get("/api/time/bars", **{"from": first, "to": last, "what": what, "tz": "Europe/Zurich"})

    def test_trips(self):
        self.assertEqual([t["id"] for t in self.bars("trips", f"{Y}-05-11", f"{Y}-05-20")[1]["items"]], ["t1"])
        self.assertEqual(self.bars("trips", f"{Y}-05-12", f"{Y}-05-20")[1]["items"], [])

    def test_meals(self):
        with mock.patch.object(around, "plan", lambda a, z: {"plan": [{"id": 7, "day": f"{Y}-05-10", "meal": "dinner", "title": EVIL, "recipe": {"slug": "lentil-soup"}}, {"id": 8, "day": f"{Y}-05-10", "meal": "lunch", "title": "Out", "recipe": None}]}):
            got = self.bars("meals", f"{Y}-05-10", f"{Y}-05-11")[1]
        self.assertEqual([(m["recipe"], m["meal"]) for m in got["items"]], [("lentil-soup", "dinner"), ("", "lunch")])
        with mock.patch.object(around, "plan", side_effect=LookupError("not set up")):
            self.assertEqual(self.bars("meals", f"{Y}-05-10", f"{Y}-05-11")[1], {"items": [], "set": False})
        with mock.patch.object(around, "plan", side_effect=OSError("slow")):
            self.assertEqual(self.bars("meals", f"{Y}-05-10", f"{Y}-05-11")[0], 502)

    def test_recordings_over_midnight(self):
        one = {"id": 5, "title": "Lake film", "channel": "Lake TV", "start": f"{Y}-05-10T21:30:00Z", "stop": f"{Y}-05-10T23:00:00Z"}
        with mock.patch.object(around.viniplay, "recordings", lambda: {"waiting": [one]}):
            self.assertEqual(len(self.bars("recordings", f"{Y}-05-10", f"{Y}-05-10")[1]["items"]), 1)
            self.assertEqual(len(self.bars("recordings", f"{Y}-05-11", f"{Y}-05-11")[1]["items"]), 1, "it goes on past midnight")
            self.assertEqual(len(self.bars("recordings", f"{Y}-05-12", f"{Y}-05-12")[1]["items"]), 0)

    def test_what_isnt_an_answer(self):
        for bad in (("doors", f"{Y}-05-10", f"{Y}-05-11"), ("trips", "x", "y"), ("trips", f"{P}-01-01", f"{Y}-12-31"), ("trips", f"{Y}-05-11", f"{Y}-05-10")):
            self.assertEqual(self.bars(*bad)[0], 400, bad)


class Places(World):
    def page(self, place=1):
        return self.get("/api/time/place", id=place)

    def test_whose_home(self):
        who = card("Mira Falk")
        self.assertEqual(self.post("/api/time/place/home", {"place": 1, "person": who, "on": True})[1]["home"][0]["name"], "Mira Falk")
        self.post("/api/time/place/home", {"place": 1, "person": who, "on": True})
        self.assertEqual(len(self.page()[1]["home"]), 1)
        self.assertEqual(self.page(3)[1]["home"], [])
        self.assertEqual(self.post("/api/time/place/home", {"place": 1, "person": who, "on": False})[1]["home"], [])
        self.assertEqual(self.post("/api/time/place/home", {"place": 1, "person": "nobody", "on": True})[0], 404)
        self.assertEqual(self.post("/api/time/place/home", {"place": 99, "person": who, "on": True})[0], 404)

    def test_its_tasks_and_notes(self):
        here = {"kind": "place", "key": "1", "title": "Boathouse", "at": {}}
        task = tasks_write({"action": "task-create", "project": "l-inbox", "task": {"title": EVIL}})["task"]
        links.link_add({"kind": "task", "key": str(task["id"]), "title": "T", "at": {}}, here)
        links.link_add(here, {"kind": "note", "key": "/user/Notes/Oars.md", "title": "Oars", "at": {}})
        with mock.patch.object(time_places, "opener", lambda: lambda path: "Diary" not in path):
            links.link_add(here, {"kind": "note", "key": "/user/Notes/Diary/Locked.md", "title": "Locked", "at": {}})
            got = self.page()[1]
        self.assertEqual(([t["title"] for t in got["tasks"]], [n["title"] for n in got["notes"]]), ([EVIL], ["Oars"]))
        with mock.patch.object(time_places, "tasks_by_id", side_effect=OSError("away")):
            got = self.page()[1]
        self.assertEqual(got["tasks"], [])
        self.assertIn("Tasks didn't answer", got["away"])

    def test_the_note_for_what_you_ate(self):
        set_to = lambda path: self.post("/api/time/place/note", {"place": 1, "path": path})[0]
        with mock.patch.object(time_places, "vault_list", lambda: ["/user/Notes"]):
            with mock.patch.object(time_places, "opener", lambda: lambda path: "Diary" not in path):
                self.assertEqual(set_to("/user/Notes/Places/Boathouse.md"), 200)
                self.assertEqual(set_to("/user/Notes/Places/New.md"), 200)
                got = self.page()[1]
                self.assertEqual((got["eaten"], got["notes"]), ("/user/Notes/Places/New.md", []))
                for bad in ("/user/Other/a.md", "/user/Notes/a.txt", "/user/Notes/Diary/a.md", ""):
                    self.assertEqual(set_to(bad), 400, bad)

    def test_a_place_that_isnt_there(self):
        self.assertEqual(self.page(99)[0], 404)
        self.assertEqual(self.page("x")[0], 400)


class Counted(World):
    """Mood is asked through a stand-in: what's tested is the comparing."""
    def setUp(self):
        super().setUp()
        self.values, self.tags = {}, [{"tag": "mood", "type": "range", "hidden": False, "label": "Mood"}]
        for one in (mock.patch.object(metrics, "trackers", lambda: self.tags), mock.patch.object(metrics, "daily", lambda tag, first, last, viewer: {d: v for d, v in self.values.items() if first <= d <= last})):
            one.start()
            self.addCleanup(one.stop)
        with places_db() as db:
            db.execute("DELETE FROM stays")

    def days(self, n, first=1):
        return [(TODAY - dt.timedelta(days=i)).isoformat() for i in range(first, first + n)]

    def was(self, place, day, start="10:00", stop="11:00"):
        with places_db() as db:
            db.execute("INSERT INTO stays VALUES (?, ?, ?, 0)", (at(day, start), at(day, stop), place))

    def test_mood_at_a_place_takes_fourteen_days_on_each_side(self):
        for n, day in enumerate(self.days(27)):
            self.was(1 if n < 14 else 3, day)
            self.values[day] = 8 if n < 14 else 5
        self.assertEqual(metrics.mood_at_places(HERE)["items"], [])
        last = self.days(1, 28)[0]
        self.was(3, last)
        self.values[last] = 5
        got = self.get("/api/time/mood-places", tz="Europe/Zurich")[1]["items"]
        self.assertEqual({x["place"]: (x["with"], x["without"]) for x in got}, {1: ([8, 14], [5, 14]), 3: ([5, 14], [8, 14])})
        self.assertIn("On days at Boathouse (14 days)", got[0]["says"] + got[1]["says"])
        self.assertNotIn("because", str(got))

    def test_a_hidden_place_isnt_named(self):
        for n, day in enumerate(self.days(30)):
            self.was(2 if n < 15 else 3, day)
            self.values[day] = 5
        self.assertEqual([x["place"] for x in metrics.mood_at_places(HERE)["items"]], [3])

    def test_without_mood(self):
        self.tags = []
        self.assertEqual(self.get("/api/time/mood-places")[0], 404)
        self.assertEqual(self.get("/api/time/alarm-sleep")[0], 404)

    def test_what_plays_on_a_way(self):
        for day in self.days(metrics.FEWEST):
            self.was(3, day, "08:00", "08:30")
            self.was(1, day, "08:50", "10:00")
        play = lambda day, clock, **more: {"at": at(day, clock), "seconds": 900, "kind": "podcast", "title": "Episode 9", "by": "Pond Talk", "of": "", **more}
        plays = [play(d, "08:32") for d in self.days(2)] + [play(self.days(1)[0], "12:00", by="At home")]
        with mock.patch.object(metrics, "played", lambda first, last: plays):
            got = self.get("/api/time/heard-ways", tz="Europe/Zurich")[1]["items"]
        self.assertEqual([(w["from"], w["to"], w["heard"], w["most"]) for w in got if w["heard"]], [("Corner bakery", "Boathouse", 2, [{"kind": "Podcast", "name": "Pond Talk", "minutes": 30}])])

    def test_the_alarm_beside_your_sleep(self):
        self.tags = [{"tag": metrics.SLEPT[0], "type": "value", "hidden": False, "label": "Sleep"}]
        days = self.days(28, 0)
        with time_db() as db:
            db.executemany("INSERT INTO rings VALUES (?, 'a1', 405)", [(d,) for d in days[14:]])
        for n, day in enumerate(days):
            self.values[day] = 8 if n < 14 else 6.5
        self.values[self.days(1, 60)[0]] = 2  # before the first ring that's known
        got = self.get("/api/time/alarm-sleep", tz="Europe/Zurich")[1]
        self.assertEqual((got["with"], got["without"]), (14, 14))
        self.assertIn("On days an alarm rang (14 days), you slept 6.5 hours", got["says"])
        metrics.forget_rings()
        self.assertEqual(metrics.sleep_by_alarm(HERE)["days"], [])

    def test_a_ring_is_kept_once_a_day(self):
        now = dt.datetime.now(HERE).replace(second=0, microsecond=0)
        alarm = {"id": "a1", "h": now.hour, "m": now.minute, "lastRang": int(now.timestamp()) // 60}
        for given in ([alarm, alarm], [{**alarm, "lastRang": 5}], [{}], "x", None, [{**alarm, "id": "b", "m": (now.minute + 9) % 60}]):
            metrics.note_rings(given, HERE)
        with time_db() as db:
            self.assertEqual([r[1] for r in db.execute("SELECT * FROM rings")], ["a1"])
