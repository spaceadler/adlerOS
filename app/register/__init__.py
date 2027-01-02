"""The register: what every app has, said once. Connections, suggestions,
automations, search and the AI read from here and never ask an app in a way
of their own.

An app is a file here with one App in it. It gives its things (a trip, a
task, a mail), each with when, where and who, which is all it takes to
connect it to anything else, and what happened in it lately. What can be
done is the tools' (mcp/registry.py), since those say already what they take
and whether they change something.

Three rules hold for all of it:
- An app that's away, slow or broken is left out and named, and the others
  answer as always.
- Nothing here changes anything, and nothing here deletes.
- outside says whose words a thing holds. Somebody else's are shown and
  searched, and never decide what happens (an event's words can fill in a
  title, not choose what's done). Each app has to say so, and what an AI, a
  key or an automation may do goes by that (mcp/whose.py)."""
import datetime as dt
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass, field
from typing import Callable, Optional

from features.metrics import Off

AWAY = (LookupError, OSError, ValueError, TypeError, AttributeError, sqlite3.Error)  # isn't set up, didn't answer, or answered something odd
PATIENCE = 8      # seconds the others wait for a slow app
THEIRS, SOME, TAKEN, NONE = True, "some", "taken", False  # whose words an app's things hold (App.outside)
MOST = 200        # things one app gives for a question
LONGEST = 3660    # days asked at once
_pool = ThreadPoolExecutor(16, "register")
_busy, _lock = {}, threading.Lock()


@dataclass(frozen=True)
class Place:
    name: str
    id: Optional[int] = None       # Places' own, when it's one of those
    lat: Optional[float] = None
    lon: Optional[float] = None


@dataclass(frozen=True)
class Thing:
    """One thing in one app. kind, key and at are what features/links.py
    keeps, so any thing can be linked and opened as it is."""
    kind: str
    key: str
    title: str
    at: dict = field(default_factory=dict)
    start: str = ""                # "2027-01-02", or with the time and zone; "" when it has no day. Of what
                                   # has none of its own (a song, a book), when you last had it
    end: str = ""                  # the last day or moment; "" when it's the start's
    where: tuple = ()              # of Place
    who: tuple = ()                # the contacts' ids
    names: tuple = ()              # people it names whom no contact was found for
    about: str = ""                # a line more: a note, a category
    outside: bool = False          # somebody else's words

    def days(self):
        """The first and last day, or None. One that ends at midnight isn't on
        the day that begins then."""
        if not self.start:
            return None
        first, last = self.start[:10], (self.end or self.start)[:10]
        if last > first and self.end[11:16] == "00:00":
            last = (dt.date.fromisoformat(last) - dt.timedelta(days=1)).isoformat()
        return first, last

    def said(self):
        return asdict(self)


@dataclass(frozen=True)
class Happened:
    """Something that happened. id stays the same however often it's asked."""
    id: str
    event: str                     # one of the app's events
    at: float                      # seconds, as time.time()
    thing: Optional[Thing] = None
    words: str = ""                # what a notification would say
    outside: bool = False          # somebody else's words are in it


@dataclass(frozen=True)
class App:
    """One app. Each function may be left out, and may raise one of AWAY.
    viewer is your time zone."""
    id: str                        # as in own-apps.js
    kinds: tuple                   # of its things, as in features/links.py
    outside: object = None         # has to be said. THEIRS: all its things hold somebody else's words. SOME: others can put theirs in some.
                                   # TAKEN: only where you, or an automation, put them in. NONE: never. Of SOME and TAKEN each thing says
    private: bool = False          # never picked beforehand for an AI or a key
    find: Optional[Callable] = None     # (words, viewer) -> [Thing], the best first
    get: Optional[Callable] = None      # (kind, key, viewer) -> Thing, or None when it's gone
    between: Optional[Callable] = None  # (first day, last day, viewer) -> [Thing], the ones that touch these days
    events: dict = field(default_factory=dict)  # {event: what it is, in words}
    lately: Optional[Callable] = None   # (since, viewer) -> [Happened], the oldest first


APPS = {}


def register(app):
    if app.outside is None or app.outside not in (THEIRS, SOME, TAKEN, NONE):
        raise ValueError(f"{app.id}: say whose words its things hold (outside)")
    if app.id in APPS or any(k in a.kinds for a in APPS.values() for k in app.kinds):
        raise ValueError(f"{app.id}: there already, or one of its kinds is")
    APPS[app.id] = app
    return app


def app_of(kind):
    return next((a for a in APPS.values() if kind in a.kinds), None)


def asked(app, what, *args):
    """One app's answer, checked and not too long. What it marks is set here,
    so a file can't forget it."""
    got = getattr(app, what)(*args)
    if what == "get":
        return got and marked(app, got)
    got = list(got)
    return [marked(app, x) for x in (got[-MOST:] if what == "lately" else got[:MOST])]  # of what happened, the newest


def marked(app, got):
    thing = got.thing if isinstance(got, Happened) else got
    if thing and thing.kind not in app.kinds:
        raise ValueError(f"{app.id} gave a {thing.kind}")
    if thing and app.outside == NONE and thing.outside:
        raise ValueError(f"{app.id} gave somebody else's words")
    if thing and app.outside == THEIRS and not thing.outside:
        thing = Thing(**{**vars(thing), "outside": True})
    if not isinstance(got, Happened):
        return thing
    return Happened(got.id, got.event, got.at, thing, got.words, got.outside or app.outside == THEIRS or bool(thing and thing.outside))


def everyone(what, *args, apps=None, patience=PATIENCE):
    """Every app at once: ({app: its answer}, {app: why it has none}). One that
    was slow and is still at it isn't asked again until it's done, so a server
    that hangs holds one thread and not all of them."""
    asking, without = {}, {}
    for app in APPS.values():
        if not getattr(app, what) or (apps is not None and app.id not in apps):
            continue
        with _lock:
            if (app.id, what) in _busy and not _busy[app.id, what].done():
                without[app.id] = "still busy"
                continue
            _busy[app.id, what] = asking[app.id] = _pool.submit(asked, app, what, *args)
    wait(asking.values(), timeout=patience)
    got = {}
    for name, answer in asking.items():
        if not answer.done():
            without[name] = "too slow"
            continue
        try:
            got[name] = answer.result()
        except AWAY as e:
            without[name] = "off in Metrics" if isinstance(e, Off) else "not set up" if type(e) is LookupError else "didn't answer"
        except Exception as e:  # a mistake in one app's file
            print(f"register: {name}.{what}: {e!r}"[:300], flush=True)
            without[name] = "went wrong"
    return got, without


def find(words, viewer, apps=None):
    words = str(words).strip()[:200]
    return everyone("find", words, viewer, apps=apps) if words else ({}, {})


def between(first, last, viewer, apps=None):
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days < LONGEST:
        raise ValueError("the days in order, up to ten years")
    return everyone("between", a.isoformat(), z.isoformat(), viewer, apps=apps)


def lately(since, viewer, apps=None):
    """What happened since then. A mail server or Home Assistant can be some
    seconds late with something, so ask from a few minutes before the last
    time and know by the ids what you had already."""
    return everyone("lately", min(float(since), time.time()), viewer, apps=apps)


def get(kind, key, viewer):
    """One thing as it is now, or None when it's gone. AWAY when its app is."""
    app = app_of(kind)
    if not app or not app.get:
        raise LookupError(f"no app has a {kind}")
    return asked(app, "get", kind, str(key), viewer)


from register import trips  # noqa: E402,F401  (each app's file, which puts itself in)
from register import calendar, chats, clock, contacts, home, journal, mail, phone, tasks  # noqa: E402,F401
from register import code, documents, files, mood, notes, places, recipes, sync, torrents, web  # noqa: E402,F401
from register import books, gallery, iptv, music, news, podcasts, videos, voice_memos  # noqa: E402,F401
