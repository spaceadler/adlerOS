"""What the time part does by itself: a task ticked off once its issue is
closed or its book is finished, a reminder at a place, and away at home during a
trip. Only what was turned on, once, also after a restart or an app that was
away, never anything else, and off when it's turned off."""
import datetime as dt
import json
import time
from unittest import mock

from world import DATA, HERE, TODAY, World, write

from features import automations_store, time_away as away_, time_spent, time_tasks, time_watch as watch
from features.tasks import tasks_by_id, tasks_write
from mcp import keys
from mcp.registry import APPS
from register import books
from web import router

EVIL = "<img src=x onerror=alert(1)> \u202egnp"
BOOK = "a/Half Read - Ida Holm.epub"


class Later(World):
    def setUp(self):
        super().setUp()
        for kept in (watch._away, watch._looked, watch._busy, time_tasks._asked, time_tasks._there):
            kept.clear()

    def task(self, title="Row", **more):
        return str(tasks_write({"action": "task-create", "project": "l-inbox", "task": {"title": title, **more}})["task"]["id"])

    def done(self, task):
        return tasks_by_id([task])[task]["done"]

    def line(self, which):
        return next((w for w in watch.listed()["items"] if w["id"] == which), None)

    def told(self):
        try:
            return json.loads((DATA / "notifications.json").read_text())["items"]
        except OSError:
            return []


class Kept(Later):
    def test_a_file_of_its_own(self):
        """Overview's time on your devices has time.db, and clears it."""
        self.assertNotEqual(watch.opened().path, time_spent.opened().path)


class Issues(Later):
    def setUp(self):
        super().setUp()
        self.issue = {"open": True, "merged": False}
        one = mock.patch.object(time_tasks, "issue_of", side_effect=lambda key: self.issue)
        self.asked = one.start()
        self.addCleanup(one.stop)
        self.mine, self.other = self.task(EVIL), self.task("Other")
        status, got = self.post("/api/time/task", {"kind": "issue", "task": self.mine, "of": {"kind": "issue", "key": "toni/kayak-log#4", "title": EVIL}})
        self.assertEqual(status, 200, got)
        self.which = got["id"]

    def test_done_when_it_closes_and_only_that_one(self):
        watch.once("issue")
        self.assertFalse(self.done(self.mine))
        self.issue["open"] = False
        watch.once("issue")
        self.assertTrue(self.done(self.mine))
        self.assertFalse(self.done(self.other))
        self.assertEqual(self.line(self.which)["state"], "done")

    def test_once_so_opening_the_task_again_stays(self):
        self.issue["open"] = False
        watch.once("issue")
        tasks_write({"action": "task-update", "id": self.mine, "task": {"done": False}})
        watch.tidy()  # a restart
        watch.once("issue")
        self.assertFalse(self.done(self.mine))

    def test_off_gone_and_everything_off(self):
        self.issue["open"] = False
        self.post("/api/time/later", {"id": self.which, "on": False})
        watch.once("issue")
        self.assertFalse(self.done(self.mine))
        self.post("/api/time/later", {"id": self.which, "on": True})
        automations_store.turn_all(False)
        watch.once("issue")
        self.assertFalse(self.done(self.mine))
        automations_store.turn_all(True)
        self.post("/api/time/later", {"id": self.which, "remove": True})
        watch.once("issue")
        self.assertFalse(self.done(self.mine))
        self.assertEqual(self.post("/api/time/later", {"id": self.which, "on": True})[0], 404)

    def test_an_app_away_is_asked_again_and_said(self):
        self.issue["open"] = False
        with mock.patch.object(time_tasks, "issue_of", side_effect=OSError("away")):
            watch.once("issue")
        self.assertEqual((self.line(self.which)["state"], "didn't answer" in self.line(self.which)["problem"]), ("waiting", True))
        with mock.patch.object(time_tasks, "tasks_write", side_effect=OSError("away")):
            watch.once("issue")
        self.assertEqual(self.line(self.which)["state"], "waiting")
        watch.once("issue")
        self.assertTrue(self.done(self.mine))

    def test_stopped_in_the_middle(self):
        self.assertTrue(watch.move(self.which, "waiting", "doing"))
        self.issue["open"] = False
        watch.once("issue")
        self.assertFalse(self.done(self.mine), "somebody else has it")
        watch.tidy()
        watch.once("issue")
        self.assertTrue(self.done(self.mine))

    def test_ticked_by_yourself_or_deleted(self):
        tasks_write({"action": "task-update", "id": self.mine, "task": {"done": True}})
        watch.once("issue")
        self.assertEqual(self.line(self.which)["said"], "You had ticked it off already.")
        gone = self.task("Gone")
        which = self.post("/api/time/task", {"kind": "issue", "task": gone, "of": {"kind": "issue", "key": "toni/kayak-log#5"}})[1]["id"]
        tasks_write({"action": "task-delete", "id": gone})
        watch.once("issue")
        self.assertIsNone(self.line(which))

    def test_what_cant_be_asked_for(self):
        for what in ({"kind": "issue", "task": "nope"}, {"kind": "issue", "task": self.other, "of": {"kind": "mail", "key": "x"}}, {"kind": "light", "task": self.other}, {"kind": "finish", "task": self.other, "of": "x"}, {}):
            self.assertIn(self.post("/api/time/task", what)[0], (400, 404), what)
        self.issue["open"] = False
        self.assertEqual(self.post("/api/time/task", {"kind": "issue", "task": self.other, "of": {"kind": "issue", "key": "toni/kayak-log#4"}})[0], 400)


class Finish(Later):
    def setUp(self):
        super().setUp()
        self.read = {"at": 0, "pct": 0.5}
        one = mock.patch.object(books, "books_everywhere", lambda send=True: ([{"id": BOOK, "title": "Half Read", "author": "Ida Holm", **self.read}], True))
        one.start()
        self.addCleanup(one.stop)
        self.mine = self.task("Read: Half Read")

    def put(self):
        status, got = self.post("/api/time/task", {"kind": "finish", "task": self.mine, "of": {"kind": "book", "key": BOOK, "title": "Half Read"}})
        self.assertEqual(status, 200, got)
        with watch.opened() as db:
            db.execute("UPDATE watches SET since = ?", (time.time() - 3600,))

    def test_a_book_finished_since(self):
        self.put()
        watch.once("finish")
        self.assertFalse(self.done(self.mine))
        self.read = {"at": int(time.time()) - 60, "pct": 1}
        watch.once("finish")
        self.assertTrue(self.done(self.mine))

    def test_finished_long_ago_doesnt_count(self):
        self.read = {"at": int(time.time()) - 90000, "pct": 1}
        self.put()
        watch.once("finish")
        self.assertFalse(self.done(self.mine))

    def test_an_article_read_goes_back_to_unread_first(self):
        task, asked = self.task("Read: News"), []
        status = {"now": "read"}

        def ask(method, path, body=None):
            asked.append((method, path, body))
            if method == "PUT":
                status["now"] = body["status"]
            return {"status": status["now"]}
        with mock.patch.object(time_tasks.news, "ask", ask):
            self.assertEqual(self.post("/api/time/task", {"kind": "finish", "task": task, "of": {"kind": "article", "key": "9", "title": "News"}})[0], 200)
            self.assertIn(("PUT", "/entries", {"entry_ids": [9], "status": "unread"}), asked)
            watch.once("finish")
            self.assertFalse(self.done(task))
            status["now"] = "read"
            watch.once("finish")
        self.assertTrue(self.done(task))


class AtAPlace(Later):
    def setUp(self):
        super().setUp()
        self.at, self.clock = [(48.0, 9.0)], 1000.0
        for one in (mock.patch.object(time_tasks, "positions", side_effect=lambda: self.at), mock.patch.object(time_tasks.time, "monotonic", side_effect=lambda: self.clock)):
            one.start()
            self.addCleanup(one.stop)
        self.mine = self.task("Ask for the key")

    def put(self):
        status, got = self.post("/api/time/task", {"kind": "place", "task": self.mine, "place": 1})
        self.assertEqual(status, 200, got)
        return got

    def go(self, at, after=0):
        self.at, self.clock = [at] if at else [], self.clock + after
        watch.once("place")

    def test_reminded_once_after_two_minutes(self):
        got = self.put()
        self.go((47.0, 8.3))
        self.assertEqual(self.told(), [], "driving past")
        self.go((47.0, 8.3), 130)
        self.assertEqual([n["title"] for n in self.told()], ["Ask for the key"])
        self.assertFalse(self.done(self.mine))
        self.go((48.0, 9.0), 600)
        self.go((47.0, 8.3), 600)
        self.go((47.0, 8.3), 600)
        self.assertEqual(len(self.told()), 1)
        self.assertEqual(self.line(got["id"])["state"], "done")

    def test_there_already_waits_for_the_next_time(self):
        self.at = [(47.0, 8.3)]
        self.assertTrue(self.put()["here"])
        self.go((47.0, 8.3), 600)
        self.assertEqual(self.told(), [])
        self.go((48.0, 9.0), 60)
        self.go((47.0, 8.3), 60)
        self.go((47.0, 8.3), 130)
        self.assertEqual(len(self.told()), 1)

    def test_no_position_isnt_leaving(self):
        self.put()
        self.go((47.0, 8.3))
        self.go(None, 60)
        self.go((47.0, 8.3), 70)
        self.assertEqual(len(self.told()), 1)

    def test_where_you_are_isnt_written_anywhere(self):
        which = self.put()["id"]
        self.go((47.0, 8.3))
        self.go((47.0, 8.3), 130)
        with watch.opened() as db:
            row = db.execute("SELECT * FROM watches WHERE id = ?", (which,)).fetchone()
            self.assertIsNone(db.execute("SELECT ended FROM watches").fetchone()[0])
        self.assertNotIn("47.0", str(row))
        said = self.told()[0]
        self.assertNotIn("Boathouse", json.dumps(said))
        self.assertTrue(said["private"])

    def test_an_ai_doesnt_see_the_reminder(self):
        self.put()
        self.go((47.0, 8.3))
        self.go((47.0, 8.3), 130)
        self.assertNotIn("Ask for the key", json.dumps(self.tool("machine_notifications")))

    def test_a_hidden_place_or_none(self):
        self.assertEqual(self.post("/api/time/task", {"kind": "place", "task": self.mine, "place": 2})[0], 400)
        self.assertEqual(self.post("/api/time/task", {"kind": "place", "task": self.mine, "place": "1"})[0], 400)


class Positions(Later):
    def test_only_yours_exact_and_new(self):
        now = time.time()
        said = {"person.a": {"lat": 1, "lon": 1, "at": now, "accuracy": 10}, "person.b": {"lat": 2, "lon": 2, "at": now}, "person.c": {"lat": 3, "lon": 3, "at": now}, "person.d": {"lat": 4, "lon": 4, "at": now - 3600}, "person.e": {"lat": 5, "lon": 5, "at": now, "accuracy": 2000}, "person.f": {"at": now}}
        listed = [{"id": i, "mine": i != "person.b", "show": [] if i == "person.c" else ["exact"]} for i in said]
        with mock.patch.multiple(time_tasks.whereabouts, listed=lambda: listed, connected=lambda: True, one_place=lambda d: said[d["id"]]):
            self.assertEqual(time_tasks.positions(), [(1, 1)])

    def test_without_the_live_map_it_says_what_to_do(self):
        status, got = self.post("/api/time/task", {"kind": "place", "task": self.task(), "place": 1})
        self.assertEqual(status, 400)
        self.assertIn("live map", got["error"])


def thing(entity, state, name):
    return {"entity_id": entity, "state": state, "attributes": {"friendly_name": name}}


class Away(Later):
    def setUp(self):
        super().setUp()
        self.house = {s["entity_id"]: s for s in (thing("light.desk", "on", "Desk"), thing("light.hall", "off", "Hall"), thing("switch.pump", "on", "Pump"), thing("switch.front_door", "off", "Front door"), thing("lock.front", "locked", "Front"), thing("cover.gate", "closed", "Gate"), thing("scene.all", "x", "All"), thing("script.leave", "off", "Leave"),
                                                       thing("alarm_control_panel.home", "armed", "Alarm"), thing("climate.room", "heat", "Room"), thing("input_boolean.away", "off", "Away"))}
        self.did, self.down = [], False
        self.now = dt.datetime.combine(TODAY, dt.time(9), HERE)
        trips = json.loads((DATA / "trips.json").read_text())
        trips["trips"].append({"id": "t9", "title": EVIL, "from": TODAY.isoformat(), "to": (TODAY + dt.timedelta(days=2)).isoformat(), "note": "", "list": []})
        write("trips.json", trips)
        for one in (mock.patch.multiple(away_, ask=self.ask_house, hass_do=self.do, hass=lambda: ("x", "k"), now=lambda: self.now),):
            one.start()
            self.addCleanup(one.stop)

    def ask_house(self, method, path, **_):
        if self.down:
            raise OSError("away")
        return list(self.house.values()) if path == "states" else {}

    def do(self, entity, how):
        self.did.append((entity, how))
        self.house[entity]["state"] = how

    def save(self, *things, at="10:00", back="18:00"):
        return self.post("/api/time/away", {"trip": "t9", "things": [{"id": i, "do": d} for i, d in things], "at": at, "back": back})

    def test_what_can_be_picked(self):
        got = self.get("/api/time/away", trip="t9", choices=1)[1]
        self.assertEqual([c["id"] for c in got["choices"]], ["light.desk", "light.hall", "switch.pump"])
        self.assertIsNone(got["away"])
        for bad in ("lock.front", "cover.gate", "scene.all", "script.leave", "alarm_control_panel.home", "climate.room", "input_boolean.away", "switch.front_door", "light.none", "", None):
            self.assertEqual(self.save((bad, "off"))[0], 400, bad)
        self.assertEqual(self.save(("light.desk", "unlock"))[0], 400)
        self.assertEqual(self.save(("light.desk", "off"), at="25:00")[0], 400)

    def test_off_on_the_first_day_once_and_back_on_the_last(self):
        self.assertEqual(self.save(("light.desk", "off"), ("light.hall", "off"))[0], 200)
        watch.once("away")
        self.assertEqual(self.did, [], "not before its time")
        self.now = self.now.replace(hour=10)
        watch.once("away")
        self.assertEqual(self.did, [("light.desk", "off")], "what's off already isn't touched")
        self.house["light.desk"]["state"] = "on"  # by hand
        watch.once("away")
        watch.tidy()
        watch.once("away")
        self.assertEqual(len(self.did), 1)
        self.house["light.desk"]["state"] = "off"
        self.now += dt.timedelta(days=2, hours=9)
        watch.once("away")
        self.assertEqual(self.did[1:], [("light.desk", "on")], "and the one that was off before stays off")
        watch.once("away")
        self.assertEqual(len(self.did), 2)

    def test_nothing_without_it_and_nothing_when_off(self):
        self.now = self.now.replace(hour=12)
        watch.once("away")
        which = self.save(("light.desk", "off"))[1]["away"]["id"]
        self.post("/api/time/later", {"id": which, "on": False})
        watch.once("away")
        self.assertEqual(self.did, [])

    def test_house_away_is_tried_again(self):
        self.save(("light.desk", "off"))
        self.now, self.down = self.now.replace(hour=12), True
        watch.once("away")
        self.assertEqual(watch.listed()["items"][0]["state"], "waiting")
        self.down = False
        watch.once("away")
        self.assertEqual(self.did, [("light.desk", "off")])

    def test_put_back_now(self):
        which = self.save(("light.desk", "off"), back="")[1]["away"]["id"]
        self.assertEqual(self.post("/api/time/later", {"id": which, "back": True})[0], 400)
        self.now = self.now.replace(hour=12)
        watch.once("away")
        status, got = self.post("/api/time/later", {"id": which, "back": True})
        self.assertEqual((status, self.did[-1]), (200, ("light.desk", "on")), got)
        self.assertEqual(self.post("/api/time/later", {"id": which, "back": True})[0], 400)

    def test_stopped_in_the_middle_isnt_done_again(self):
        which = self.save(("light.desk", "off"))[1]["away"]["id"]
        watch.move(which, "waiting", "doing")
        watch.tidy()
        self.now = self.now.replace(hour=12)
        watch.once("away")
        self.assertEqual((self.did, self.line(which)["state"]), ([], "unclear"))

    def test_a_trip_thats_over_or_gone(self):
        self.assertEqual(self.post("/api/time/away", {"trip": "t1", "things": [{"id": "light.desk", "do": "off"}], "at": "10:00"})[0], 400)
        which = self.save(("light.desk", "off"))[1]["away"]["id"]
        write("trips.json", {"trips": [], "no": []})
        self.now = self.now.replace(hour=12)
        watch.once("away")
        self.assertEqual((self.did, self.line(which)), ([], None))


class Who(World):
    PATHS = (("GET", "later"), ("POST", "later"), ("POST", "task"), ("GET", "task"), ("GET", "away"), ("POST", "away"), ("GET", "alarms"), ("GET", "event/people"), ("POST", "event/place"), ("GET", "event/photos"), ("GET", "event/memos"), ("GET", "bars"),
             ("GET", "place"), ("POST", "place/home"), ("POST", "place/note"), ("GET", "mood-places"), ("GET", "heard-ways"), ("GET", "alarm-sleep"))

    def test_only_logged_in_and_no_key(self):
        key = keys.make("Tests", list(APPS), True, APPS)["key"]
        for method, path in self.PATHS:
            body = {} if method == "POST" else None
            self.assertEqual(self.ask(method, f"/api/time/{path}", body, login=False)[0], 401, path)
            self.assertIn(self.ask(method, f"/api/time/{path}", body, login=False, headers={"Authorization": f"Bearer {key}"})[0], (401, 403), path)

    def test_every_address_is_in_the_list_above(self):
        spent = {"plays", "advice", "beat", "change", "forget"}  # Overview's time on your devices
        have = {(m, p.removeprefix("/api/time/")) for m, p in router._routes if p.startswith("/api/time/")}
        self.assertEqual({x for x in have if x[1] not in spent}, set(self.PATHS))
