"""What the tests of automations share: an app of their own in the register,
whose happenings the test writes down, and tools that note what they were
given instead of doing it."""
import contextlib
import dataclasses
import time
from unittest import mock

from world import HERE, World

import register
from features import automations_run as engine
from features import automations_store as store
from features import automations_tools as tools
from mcp.registry import TOOLS

MAIL = {"kind": "event", "app": "post", "event": "new"}
DAILY = {"kind": "time", "how": "daily", "at": "08:00", "days": [0, 1, 2, 3, 4, 5, 6]}


def does(tool, **args):
    return {"tool": tool, "args": args}


def task(title="{title}", **more):
    return does("tasks_add", title=title, **more)


class Case(World):
    """post: an app with strangers' words in it, like Mail. shelf: one of yours."""

    def setUp(self):
        super().setUp()
        self.came, self.there, self.ran, self.asked, self.silent = [], [], [], [], set()

        def app(name, outside):
            def lately(since, viewer):
                self.asked.append(name)
                if name in self.silent:
                    raise OSError("away")
                return [h for h in self.came if h.thing.kind == name and since < h.at <= time.time()]

            def between(first, last, viewer):
                if name in self.silent:
                    raise OSError("away")
                return [t for t in self.there if t.kind == name and t.days()[0] <= last and t.days()[1] >= first]
            return register.App(name, (name,), outside=outside, private=outside, between=between, lately=lately, events={"new": "A thing came in", "gone": "A thing went"})
        made = {n: dataclasses.replace(t, run=self.noting(n)) for n, t in TOOLS.items() if t.change}
        for patch in (mock.patch.dict(register.APPS, post=app("post", True), shelf=app("shelf", False)), mock.patch.dict(TOOLS, made),
                      mock.patch.dict(tools.MINE, {n: (level, dataclasses.replace(t, run=self.noting(n))) for n, (level, t) in tools.MINE.items()}),
                      mock.patch.dict(engine._last, {"time": time.time(), "look": 0.0})):
            patch.start()
            self.addCleanup(patch.stop)
        self.real = {n: t for n, t in TOOLS.items()}

    def noting(self, name):
        def run(key, **args):
            self.ran.append((name, args))
            return {"id": "nobody", "uid": "nobody", "message": "<nobody@example.org>"}
        return run

    @contextlib.contextmanager
    def raising(self, error=AssertionError("it did something")):
        """Every action there is raises."""
        def run(key, **args):
            self.ran.append("tried")
            raise error
        with mock.patch.dict(TOOLS, {n: dataclasses.replace(t, run=run) for n, t in TOOLS.items() if t.change}), \
                mock.patch.dict(tools.MINE, {n: (level, dataclasses.replace(t, run=run)) for n, (level, t) in tools.MINE.items()}):
            yield

    def happen(self, title="Hello", app="post", event="new", ago=0.0, key=None, **more):
        """Something came in so many seconds ago."""
        at, n = time.time() - ago, key or f"k{len(self.came)}"
        thing = register.Thing(app, n, title, outside=app == "post", **more)
        self.came.append(register.Happened(f"{app}-{event}-{n}", event, at, thing, f"New: {title}", outside=app == "post"))
        return thing

    def save(self, *do, when=MAIL, on=True, status=200, **more):
        """Saved through the address the page uses, with every yes that's asked for."""
        given = {"name": "", "when": when, "if": [], "do": list(do), "on": on, **more}
        got = self.post("/api/automations/save", given)
        if got[0] == 409 and status == 200:
            got = self.post("/api/automations/save", {**given, "yes": [a["yes"] for a in got[1]["asks"]]})
        self.assertEqual(got[0], status, got[1])
        return got[1]["automations"][-1]["id"] if status == 200 else got[1]

    def look(self):
        """One turn of the thread, apps too. What came since is a moment older by then."""
        engine._last["look"] = 0.0
        time.sleep(0.002)
        engine.tick()

    def old(self, *which, by=100):
        """As if these had been on for a while."""
        with store._db as db:
            for a in which:
                db.execute("UPDATE automations SET since = since - ? WHERE id = ?", (by, a))

    def states(self, which=None):
        return [r["state"] for r in store.history(which)]


__all__ = ["Case", "DAILY", "HERE", "MAIL", "does", "task"]
