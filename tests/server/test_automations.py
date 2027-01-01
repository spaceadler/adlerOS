"""Automations: what begins one, what it does, how often, and what's kept."""
import datetime as dt
import time
from unittest import mock

from automations_case import DAILY, HERE, MAIL, Case, does, task
from world import DATA

from features import ai_rules, automations_run as engine, automations_store as store, automations_when as whens, notifications
from mcp import tools_plan
from mcp.registry import TOOLS

SHELF = {"kind": "event", "app": "shelf", "event": "new"}


class Runs(Case):
    def test_something_happens_and_it_does_it_once(self):
        a = self.save(task("Answer: {title}", description="{about}", due="{tomorrow}"))
        self.happen("The boat", about="From Ann")
        self.look()
        self.look()
        tomorrow = (dt.datetime.now(HERE).date() + dt.timedelta(days=1)).isoformat()
        self.assertEqual(self.ran, [("tasks_add", {"title": "Answer: The boat", "description": "From Ann", "due": tomorrow})])
        run = self.get("/api/automations/history", id=a)[1]["runs"][0]
        self.assertEqual((run["state"], run["because"], run["did"][0]["fields"][0]["value"]), ("done", "New: The boat", "Answer: The boat"))
        self.assertEqual(oct((DATA / "automations.db").stat().st_mode)[-3:], "600")

    def test_never_with_the_past(self):
        self.happen("Before", ago=60)
        a = self.save(task())
        self.look()
        self.assertEqual(self.ran, [])
        self.happen("While on")
        self.look()
        self.post("/api/automations/turn", {"id": a, "on": False})
        self.happen("While off")
        self.look()
        time.sleep(0.01)
        self.post("/api/automations/turn", {"id": a, "on": True})
        self.look()
        self.assertEqual([args["title"] for _, args in self.ran], ["While on"])

    def test_what_comes_late_is_still_seen_once(self):
        a = self.save(task())
        self.old(a, by=600)
        self.look()
        self.happen("Late", ago=300)
        self.look()
        self.look()
        self.assertEqual(len(self.ran), 1)

    def test_only_the_apps_one_needs_are_asked(self):
        off = self.save(task(), when=SHELF, on=False)
        self.save(task())
        self.look()
        self.assertEqual(set(self.asked), {"post"})
        self.asked.clear()
        self.post("/api/automations/turn", {"on": False})
        self.look()
        self.assertEqual(self.asked, [])
        self.assertTrue(off)

    def test_the_switch_for_all_begins_from_now_again(self):
        self.save(task())
        self.post("/api/automations/turn", {"on": False})
        self.happen("While all were off")
        self.look()
        time.sleep(0.01)
        self.assertTrue(self.post("/api/automations/turn", {"on": True})[1]["all"]["on"])
        self.look()
        self.assertEqual(self.ran, [])
        self.happen("After")
        self.look()
        self.assertEqual(len(self.ran), 1)

    def test_an_app_thats_away_is_asked_again(self):
        a = self.save(task())
        self.old(a)
        self.look()
        self.silent.add("post")
        self.happen("Meanwhile")
        self.look()
        self.assertEqual(self.ran, [])
        self.silent.clear()
        self.look()
        self.assertEqual(len(self.ran), 1)

    def test_actions_in_order_until_one_fails(self):
        def no(key, **args):
            raise engine.Failed("Vikunja is away")
        a = self.save(does("automation_notify", title="{title}"), task(), does("notes_new", path="/user/Notes/{day}.md", text="x"))
        self.happen()
        with mock.patch.dict(TOOLS, tasks_add=engine.tools.Tool(**{**vars(TOOLS["tasks_add"]), "run": no})):
            self.look()
        run = self.get("/api/automations/history", id=a)[1]["runs"][0]
        self.assertEqual(([n for n, _ in self.ran], run["state"], [d["state"] for d in run["did"]], run["said"]), (["automation_notify"], "failed", ["done", "failed"], "Add a task: Vikunja is away"))

    def test_undo_takes_back_what_it_added(self):
        with mock.patch.dict(TOOLS, tasks_add=engine.tools.Tool(**{**vars(self.real["tasks_add"]), "run": tools_plan.tasks_add})):
            self.save(task("Real one"))
            self.happen()
            self.look()
        found = lambda: [t["title"] for t in self.get("/api/tasks/search", q="Real one")[1]["tasks"]]  # noqa: E731
        run = self.get("/api/automations/history")[1]["runs"][0]
        self.assertEqual((found(), run["did"][0]["undo"]), (["Real one"], True))
        self.assertEqual(self.post("/api/automations/undo", {"run": run["id"], "which": 0})[1]["did"][0]["state"], "undone")
        self.assertEqual(found(), [])
        self.assertEqual(self.post("/api/automations/undo", {"run": run["id"], "which": 0})[0], 400)


class Limits(Case):
    def test_twenty_an_hour_and_then_it_stops_itself(self):
        a = self.save(task(), name="Busy")
        for n in range(25):
            self.happen(f"Mail {n}")
        self.look()
        self.assertEqual(len(self.ran), 20)
        kept = self.get("/api/automations")[1]["automations"][0]
        self.assertFalse(kept["on"])
        self.assertIn("20 times", kept["why"])
        self.assertIn("“Busy” was turned off", [n["title"] for n in notifications.load_notifications()])
        self.assertEqual(self.post("/api/automations/turn", {"id": a, "on": True})[0], 400)

    def test_sixty_an_hour_for_all(self):
        for _ in range(4):
            self.save(task())
        for n in range(18):
            self.happen(f"Mail {n}")
        self.look()
        self.assertEqual(len(self.ran), 60)
        self.assertFalse(self.get("/api/automations")[1]["all"]["on"])
        self.assertEqual(self.post("/api/automations/turn", {"on": True})[0], 400)

    def test_five_failures_in_a_row_turn_it_off(self):
        a = self.save(task())
        with self.raising(engine.Failed("no")):
            for n in range(4):
                self.happen()
            self.look()
        self.happen()
        self.look()  # one that works begins the count anew
        self.assertEqual(store.one(a)["failed"], 0)
        with self.raising(ValueError("odd")):
            for n in range(7):
                self.happen()
            self.look()
        self.assertEqual((store.one(a)["on"], self.ran.count("tried")), (False, 9))
        self.assertEqual(len(notifications.load_notifications()), 1)

    def test_a_crash_in_the_middle_never_does_it_twice(self):
        a = self.save(task())
        self.happen()
        with mock.patch.object(engine, "act", side_effect=SystemExit), self.assertRaises(SystemExit):
            self.look()
        self.assertEqual(self.states(a), ["running"])
        with mock.patch.object(engine, "tick", side_effect=SystemExit), self.assertRaises(SystemExit):  # as it starts again
            engine.automations_keeper()
        self.look()
        self.assertEqual((self.ran, self.states(a)), ([], ["unclear"]))

    def test_lines_go_after_90_days(self):
        a = self.save(task())
        self.happen()
        self.look()
        with store._db as db:
            db.execute("UPDATE runs SET at = at - ?", (91 * 86400,))
        self.happen()
        self.look()
        self.assertEqual(len(store.history(a)), 1)
        with store._db as db:
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone()[0], 1)


class Clock(Case):
    def at(self, when, day, last=None):
        """Its times on a day here, as the clock on the wall has them."""
        start = dt.datetime.fromisoformat(day).replace(tzinfo=HERE)
        return [f"{m:%H:%M%z}" for _, m in whens.times(when, start.timestamp() - 1, (start + dt.timedelta(days=1)).timestamp() - 1, HERE)]

    def test_a_daily_one_when_the_clocks_change(self):
        night = {**DAILY, "at": "02:30"}
        self.assertEqual(self.at(night, "2026-03-28"), ["02:30+0100"])
        self.assertEqual(self.at(night, "2026-03-29"), ["03:30+0200"])  # 02:30 isn't there
        self.assertEqual(self.at(night, "2026-10-25"), ["02:30+0200"])  # it's there twice
        self.assertEqual(self.at(DAILY, "2026-10-25"), ["08:00+0100"])

    def test_every_hour_has_23_and_25(self):
        hourly = {"kind": "time", "how": "hours", "every": 1}
        for day, n in (("2026-03-29", 23), ("2026-06-01", 24), ("2026-10-25", 25)):
            got = [which for which, _ in whens.times(hourly, *(dt.datetime.fromisoformat(day).replace(tzinfo=HERE, hour=h, minute=m).timestamp() - 1 for h, m in ((0, 0), (23, 30))), HERE)]
            self.assertEqual((len(got), len(set(got))), (n, n), day)
        self.assertEqual(len(self.at({**hourly, "every": 6}, "2026-10-25")), 4)

    def test_days_and_a_date(self):
        self.assertEqual(self.at({**DAILY, "days": [0]}, "2026-06-02"), [])
        self.assertEqual(self.at({"kind": "time", "how": "date", "day": "2026-06-02", "at": "00:00"}, "2026-06-02"), ["00:00+0200"])

    def test_it_runs_at_its_time_and_a_missed_one_is_missed(self):
        now = dt.datetime.now(HERE)
        soon = now - dt.timedelta(minutes=2)
        a = self.save(task("Water the plants, {day}"), when={**DAILY, "at": f"{soon:%H:%M}"})
        self.look()
        self.assertEqual(self.ran, [])  # its time was before it was made
        self.old(a, by=3600)
        self.look()
        self.assertEqual(self.ran, [])  # and before adlerOS started
        engine._last["time"] = time.time() - 300
        self.look()
        engine._last["time"] = time.time() - 300
        self.look()
        self.assertEqual(self.ran, [("tasks_add", {"title": f"Water the plants, {soon:%Y-%m-%d}"})])
        b = self.save(task(title="x"), when={**DAILY, "at": f"{now - dt.timedelta(minutes=30):%H:%M}"})
        self.old(b, by=7200)
        engine._last["time"] = time.time() - 7200
        self.look()
        self.assertEqual(len(self.ran), 1)


class Ifs(Case):
    def so(self, title="Hello", thing=None, **c):
        self.ran.clear()
        self.save(task("x"), **{"if": [c]})
        self.happen(title, **(thing or {}))
        self.look()
        with store._db as db:
            db.execute("DELETE FROM automations")
        return bool(self.ran)

    def test_words(self):
        self.assertTrue(self.so("Your INVOICE, no. 7", what="title", how="has", to="invoice"))
        self.assertTrue(self.so("Your invoice no. 7", what="title", how="has", to="invoice no 7"))
        self.assertFalse(self.so("Invoices", what="title", how="has", to="invoice"))
        self.assertTrue(self.so("Invoices", **{"what": "title", "how": "has", "to": "invoice", "not": True}))
        self.assertTrue(self.so("in\u200bvoice", what="title", how="is", to="Invoice"))
        self.assertTrue(self.so("b", what="title", how="one_of", to=["a", "B"]))
        self.assertTrue(self.so("請求書です", what="title", how="has", to="請求書"))
        self.assertFalse(self.so("anything", what="title", how="has", to=".*"))  # no pattern, only a word

    def test_people_places_days_and_whose_words(self):
        ann = {"names": ("Ann Lee", "Bo"), "start": "2026-05-01T10:00:00+02:00", "about": "From Ann Lee"}
        self.assertTrue(self.so(thing=ann, what="who", how="is", to="ann lee"))
        self.assertFalse(self.so(thing=ann, what="who", how="has", to="Lena"))
        self.assertFalse(self.so(what="who", how="has", to="Ann"))
        self.assertTrue(self.so(thing=ann, what="its_day", how="before", to="2026-05-02"))
        self.assertFalse(self.so(what="its_day", how="before", to="2026-05-02"))  # it has no day
        self.assertTrue(self.so(what="outside", how="is", to=True))
        self.assertTrue(self.so(what="day", how="after", to="2020-01-01"))
        self.assertTrue(self.so(what="time", how="after", to="00:00"))
        self.assertTrue(self.so(what="weekday", how="one_of", to=[0, 1, 2, 3, 4, 5, 6]))
        self.assertTrue(self.so(what="app", how="is", to="post"))

    def test_is_something_on_now(self):
        import register
        c = {"what": "now", "how": "is", "app": "shelf", "to": True}
        self.assertFalse(self.so(**c))
        now = dt.datetime.now(HERE)
        self.there = [register.Thing("shelf", "1", "Kayak course", start=(now - dt.timedelta(minutes=1)).isoformat(), end=(now + dt.timedelta(minutes=5)).isoformat())]
        self.assertTrue(self.so(**c))
        self.assertTrue(self.so(**c, word="kayak"))
        self.assertFalse(self.so(**c, word="train"))
        self.assertFalse(self.so(**{**c, "to": False}))
        self.there = [register.Thing("shelf", "1", "Away", start=now.date().isoformat())]
        self.assertTrue(self.so(**c))
        self.silent.add("shelf")
        for to in (True, False):
            self.assertFalse(self.so(**{**c, "to": to}))  # when it can't be said, nothing is done
        self.assertEqual(self.states()[0], "skipped")


class TestRun(Case):
    def test_it_says_what_it_would_have_done_and_does_nothing(self):
        for n, title in enumerate(("Invoice 1", "Hello", "Invoice {title}")):
            self.happen(title, ago=86400 * (n + 1))
        self.happen("Invoice from long ago", ago=8 * 86400)
        given = {"when": MAIL, "if": [{"what": "title", "how": "has", "to": "invoice"}], "do": [task("Pay {title}", due="{next_week}"), does("automation_notify", title="{title}"), does("automation_mail", to="ann@example.org", subject="Hi", text="Hi"), does("home_do", id="light.desk", do="on")]}
        with self.raising(), mock.patch.object(notifications, "notify", side_effect=AssertionError), mock.patch("features.mail_send.hand_over", side_effect=AssertionError):
            status, got = self.post("/api/automations/test", given)
        self.assertEqual((status, self.ran, self.states()), (200, [], []), got)
        self.assertEqual((got["looked"], got["would"]), (3, 2))
        self.assertEqual([r["do"][0]["fields"][0]["value"] for r in got["rows"]], ["Pay Invoice 1", "Pay Invoice {title}"])

    def test_times_and_too_often(self):
        with self.raising():
            self.assertIn(self.post("/api/automations/test", {"when": {"kind": "time", "how": "hours", "every": 1}, "do": [task("x")]})[1]["would"], (167, 168, 169))
            for n in range(21):
                self.happen(ago=90000 + n)
            self.assertTrue(self.post("/api/automations/test", {"when": MAIL, "do": [task()]})[1]["often"])
            self.silent.add("post")
            self.assertEqual(self.post("/api/automations/test", {"when": MAIL, "do": [task()]})[0], 400)
        self.assertEqual(self.ran, [])


class Form(Case):
    def test_all_apps_and_tools_are_in_it_by_themselves(self):
        got = self.get("/api/automations/parts")[1]
        self.assertIn({"id": "post", "name": "post", "private": True, "outside": True, "events": {"new": "A thing came in", "gone": "A thing went"}, "between": True}, got["apps"])
        names = {t["id"] for t in got["tools"]}
        self.assertEqual(names, {n for n, (level, _) in ai_rules.LEVELS.items() if level in (2, 3)} | {"automation_mail", "automation_notify"})
        self.assertGreater(len(got["starts"]), 2)
        for s in got["starts"]:
            self.assertIn("automations", self.post("/api/automations/save", {**s, "on": False})[1], s)
        self.assertTrue(all(not a["on"] for a in self.get("/api/automations")[1]["automations"]))

    def test_sentences(self):
        def say(do=(task("x"),), **a):
            self.save(*do, **a)
            return self.get("/api/automations")[1]["automations"][-1]["sentence"]
        self.assertEqual(say(**{"if": [{"what": "title", "how": "has", "to": "invoice"}]}), "When a thing came in and its title has “invoice”, add a task")
        self.assertEqual(say(when={**DAILY, "days": [0, 1, 2, 3, 4]}), "On weekdays at 08:00, add a task")
        self.assertEqual(say(when={"kind": "event", "app": "hass", "event": "smoke"}, do=[does("automation_notify", title="x")]), "When there's smoke, show a notification")
        self.assertEqual(say(when={**DAILY, "days": [6]}, **{"if": [{"what": "now", "how": "is", "app": "trips", "to": False}]}), "Every Sunday at 08:00 and there's nothing in Trips then, add a task")

    def test_things_to_pick(self):
        got = self.get("/api/automations/things", kind="trip", q="lakes")[1]["things"]
        self.assertEqual([t["title"] for t in got], ["Two lakes"])
        self.assertEqual(self.get("/api/automations/things", kind="trip", key="t1")[1]["things"][0]["title"], "Two lakes")
        self.assertEqual(self.get("/api/automations/things", kind="nonsense", q="x")[0], 400)

    def test_remove_and_gone(self):
        a = self.save(task())
        self.assertEqual(self.post("/api/automations/remove", {"id": a})[1]["automations"], [])
        for path, body in (("remove", {"id": a}), ("turn", {"id": a, "on": True}), ("save", {"id": a, "when": MAIL, "do": [task()], "on": True})):
            self.assertEqual(self.post(f"/api/automations/{path}", body)[0], 404, path)
