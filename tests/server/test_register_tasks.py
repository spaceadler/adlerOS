"""Tasks in the register: the ones kept here, and Vikunja's."""
import datetime as dt
import json
import time
import unittest
import urllib.error
from unittest import mock

from world import DATA, HERE, TODAY, World, Y

import register
from features import links, tasks as own, vikunja

HOSTILE = "x'); DROP TABLE tasks;--\r\n<img src=x onerror=alert(1)>"


def utc(at):
    return f"{at.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"


def here(day, hour=12, minute=0):
    return utc(dt.datetime.combine(day, dt.time(hour, minute), HERE))


class Tasks(World):
    def keep(self, *tasks):
        data = own.tasks_local()
        (DATA / "tasks.json").write_text(json.dumps({**data, "tasks": [{"id": f"lt{n}", "project": "l-inbox", "created": f"{Y}-01-01T10:00:00Z", **t} for n, t in enumerate(tasks)]}))

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("tasks",))
        self.assertEqual(without, {})
        return got["tasks"]

    def test_what_a_thing_says(self):
        self.keep({"title": "Oil the oars", "due": here(dt.date(Y, 5, 10), 23, 59), "description": "Both\n\nof them"}, {"title": "Oil the boat", "due": here(dt.date(Y, 5, 11), 9), "done": True, "doneAt": here(dt.date(Y, 5, 10))}, {"title": "Oil"})
        a, c = self.ask("find", "oil")  # the open ones, as in Search
        self.assertEqual((a.kind, a.key, a.at, a.start, a.about, a.outside), ("task", "lt0", {"project": "l-inbox"}, f"{Y}-05-10", "Both of them", False))
        self.assertEqual((c.key, c.start, c.days()), ("lt2", "", None))
        self.assertEqual([(t.key, t.start) for t in self.ask("between", f"{Y}-05-10", f"{Y}-05-10")], [("lt0", f"{Y}-05-10"), ("lt1", f"{Y}-05-10T12:00:00+02:00")])
        self.assertEqual(self.ask("between", f"{Y}-05-11", f"{Y}-05-12"), [])
        self.assertEqual((register.get("task", "lt1", HERE).about, register.get("task", "nothing", HERE)), ("Done", None))

    def test_what_happened(self):
        now, ago = dt.datetime.now(HERE), lambda **k: utc(dt.datetime.now(HERE) - dt.timedelta(**k))
        self.keep({"title": "Call", "due": ago(minutes=5)}, {"title": "Late", "due": here(TODAY - dt.timedelta(days=1), 23, 59)}, {"title": "Ticked", "due": ago(minutes=30), "done": True, "doneAt": ago(minutes=2)},
                  {"title": "Fresh", "created": ago(minutes=1)}, {"title": "Later", "due": utc(now + dt.timedelta(hours=1))})
        since = time.time() - 2 * 86400
        got = self.ask("lately", since)
        self.assertEqual({(h.event, h.thing.title) for h in got}, {("due", "Call"), ("due", "Late"), ("overdue", "Late"), ("done", "Ticked"), ("new", "Fresh")} | ({("overdue", "Call")} if now.hour == 0 and now.minute < 5 else set()))
        self.assertEqual([h.at for h in got], sorted(h.at for h in got))
        self.assertEqual([h.id for h in got], [h.id for h in self.ask("lately", since)])
        self.assertEqual({h.thing.title for h in self.ask("lately", time.time() - 90)}, {"Fresh"})
        self.assertTrue({h.event for h in got} <= set(register.APPS["tasks"].events))

    def test_one_broken_task_and_hostile_words(self):
        self.keep({"title": HOSTILE, "due": here(dt.date(Y, 5, 10))}, {"title": None, "due": here(dt.date(Y, 5, 10))}, {"title": "No day", "due": "soon"})
        got, = self.ask("between", f"{Y}-05-10", f"{Y}-05-10")
        self.assertEqual(got.title, HOSTILE)
        self.assertEqual([h.event for h in self.ask("lately", 0)], ["new", "due", "overdue"])  # of the good one

    def test_one_made_from_a_mail_is_outside(self):
        self.keep({"title": "Answer them"})
        links.link_add({"kind": "task", "key": "lt0", "title": "x"}, {"kind": "mail", "key": "m1|<a@b>", "title": "Hi"})
        self.assertTrue(self.ask("find", "answer")[0].outside)


class Vikunjas(World):
    """Its API, made up: what it's asked, and each task as it gives them."""
    def setUp(self):
        super().setUp()
        self.asked = []
        one = {"id": 7, "project_id": 3, "title": "Row", "description": "<p>Far</p>", "due_date": f"{Y}-05-10T10:00:00Z", "done_at": f"{Y}-05-01T10:00:00Z", "created": f"{Y}-04-01T10:00:00Z"}

        def vk(method, path, body=None, query=None, again=True):
            self.asked.append((method, path, (query or {}).get("filter", "")))
            if path == "/tasks/7":
                return one
            if path.startswith("/tasks/"):
                raise urllib.error.HTTPError(path, 404, "no", {}, None)
            return [] if "done = true" in query["filter"] else [one]
        for where, name, what in ((vikunja, "vk", vk), (own, "vk", vk), (own, "vikunja", lambda: ("http://x", "k"))):
            p = mock.patch.object(where, name, what)
            p.start()
            self.addCleanup(p.stop)

    def test_a_repeating_ones_day_is_when_its_due(self):
        got = register.get("task", "7", HERE)
        self.assertEqual((got.key, got.at, got.start, got.about), ("7", {"project": "3"}, f"{Y}-05-10T12:00:00+02:00", "Far"))
        self.assertEqual([register.get("task", k, HERE) for k in ("8", "lt3")], [None, None])

    def test_few_questions(self):
        got = register.lately(0, HERE, apps=("tasks",))[0]["tasks"]
        self.assertEqual([h.event for h in got], ["new", "due", "overdue"])
        self.assertEqual(len(self.asked), 3)
        self.assertEqual({m for m, *_ in self.asked}, {"GET"})

    def test_away(self):
        with mock.patch.object(own, "vk_all", side_effect=OSError("away")):
            got, without = register.find("kayak", HERE, apps=("tasks", "trips"))
        self.assertEqual((list(got), without), (["trips"], {"tasks": "didn't answer"}))


if __name__ == "__main__":
    unittest.main()
