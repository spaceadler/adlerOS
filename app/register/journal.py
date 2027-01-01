"""The journal in the register: that there's an entry on a day, and how long
it is. Never a word of it, and its file's name only in the key. An entry of a
locked part, one without a day, or a part whose lock can't be read isn't there
at all."""
import calendar
import datetime as dt

from features.journal import FRONT, journal_search, sections
from register import App, Thing, register
from register.day_shared import good, has


def thing(found):
    part, e = found
    first, last = (e["date"],) * 2 if len(e["date"]) == 10 else (f"{e['date']}-01", f"{e['date']}-{calendar.monthrange(*map(int, e['date'].split('-')))[1]}")
    n = len(FRONT.sub("", e["text"], count=1).split())
    return Thing("entry", e["path"], f"{part}, {dt.date.fromisoformat(first):{'%-d %B %Y' if first == last else '%B %Y'}}", start=first, end="" if first == last else last, about=f"{n} word{'' if n == 1 else 's'}")


def every():
    """Those that may be seen, the newest first."""
    folder, _, _, parts = sections()
    if not folder:
        raise LookupError("there's no journal")
    found = [(p["name"], e) for p in parts if p["lock"] is None for e in p["entries"] if e["date"] and not e["locked"]]
    return list(good(thing, sorted(found, key=lambda f: f[1]["date"], reverse=True)))


def find(words, viewer):
    """The ones with these words in them, or in the day and the part."""
    there = every()
    inside = {h["path"] for h in journal_search(words)}
    return [t for t in there if t.key in inside or has(words, t.title)]


def get(kind, key, viewer):
    return next((t for t in every() if t.key == key), None)


def between(first, last, viewer):
    return [t for t in reversed(every()) if t.start <= last and (t.end or t.start) >= first]


register(App("journal", ("entry",), private=True, find=find, get=get, between=between))
