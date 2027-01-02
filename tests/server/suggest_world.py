"""For test_suggest*.py: a life made up of the register's things, on a fixed
Wednesday, among the people of world.py."""
import datetime as dt
from unittest import mock

from world import HERE, World, card

from features import suggest, suggest_kinds as kinds
from features.suggest_facts import Facts, Past
from register import Happened, Place, Thing

NOW = dt.datetime(2026, 5, 13, 10, 7, tzinfo=HERE)  # a Wednesday
DAY = dt.timedelta(days=1)
HOME, LAKE = (47.05, 8.3), (46.2, 8.8)  # about a hundred kilometres apart
EVIL = '</script><img src=x onerror=alert(1)>\u202e"; DROP TABLE no;--'


def on(days, clock=""):
    """A day so many after today (before, when less than 0), or a moment on it."""
    day = (NOW + days * DAY).date().isoformat()
    return dt.datetime.fromisoformat(f"{day}T{clock}").replace(tzinfo=HERE).isoformat() if clock else day


class Given(Facts):
    """Facts from a dict: {app: [Thing]}. An app that isn't in it isn't set up."""

    def __init__(self, things, now=NOW, away=(), never=(), lately=None, past=None):
        super().__init__(now, past or Past(), never)
        self.things, self.off, self.news, self.questions = things, away, lately or {}, []

    def asked(self, what, app, *args):
        self.questions.append((what, app, *args))
        if app in self.off:
            raise kinds.Away(f"{app}: didn't answer")
        if app not in self.things:
            raise kinds.NotThere(f"{app}: not set up")
        if what == "find":
            return [t for t in self.things[app] if args[0].casefold() in t.title.casefold()]
        if what == "lately":
            return self.news.get(app, [])
        return [t for t in self.things[app] if t.start and t.days()[0] <= args[1] and t.days()[1] >= args[0]]


class Life(World):
    def setUp(self):
        super().setUp()
        self.mira, self.jonas = card("Mira Falk"), card("Jonas Brandt")
        self.things = {a: [] for a in ("calendar", "contacts", "tasks", "trips", "gallery", "chats", "journal", "documents")}
        suggest._found.clear()
        suggest._running.clear()
        suggest._past.__init__()
        suggest._state.update(at=0.0, looking=False, asked=0.0)
        self.swap(suggest, "now", lambda: self.now)
        self.now = NOW

    def swap(self, where, name, what):
        patch = mock.patch.object(where, name, what)
        patch.start()
        self.addCleanup(patch.stop)

    def facts(self, **more):
        f = Given(self.things, self.now, **more)
        for _ in range(20):
            if not f.kept.fill(f, {n for k in kinds.KINDS.values() for n in k.past}, float("inf")):
                break
        return f

    def of(self, kind, **more):
        """What this kind finds, past the same check as in the real one."""
        return suggest.tidy(kinds.KINDS[kind].find(self.facts(**more)))

    def chat(self, *days, who=None):
        self.things["chats"] += [Thing("chat", f"!{who or self.mira}:test|{n}", "A chat", start=on(-n, "12:00"), who=(who or self.mira,)) for n in days]


def event(key, title, start, end="", **more):
    return Thing("event", key, title, {"day": start[:10]}, start, end, **more)


def happened(thing, event="deadline"):
    return Happened(f"x-{thing.key}", event, NOW.timestamp(), thing, "")


__all__ = ["DAY", "EVIL", "HOME", "LAKE", "NOW", "Given", "Life", "Place", "Thing", "event", "happened", "kinds", "on", "suggest"]
