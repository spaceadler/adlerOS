"""Trips in the register, and the example for the others: short, only asking
what features/trips.py has already."""
import datetime as dt

from features import trips
from register import TAKEN, App, Happened, Thing, register
from register.shared import has, taken


def thing(t, theirs):
    return Thing("trip", t["id"], t["title"], start=t["from"], end=t["to"], about=t["note"][:200], outside=t["id"] in theirs)


def maker():
    theirs = taken("trip")
    return lambda t: thing(t, theirs)


def every():
    return sorted(trips.load()["trips"], key=lambda t: t["from"], reverse=True)


def find(words, viewer):
    """By its name, its days, its note and its list. Those with all of it in
    the name first, the newest on top."""
    one = maker()
    found = [t for t in every() if has(words, t["title"], f"{t['from']} to {t['to']}", t["note"], *(x["text"] for x in t["list"]))]
    return [one(t) for t in sorted(found, key=lambda t: not has(words, t["title"]))]


def get(kind, key, viewer):
    one = maker()
    return next((one(t) for t in every() if t["id"] == key), None)


def between(first, last, viewer):
    one = maker()
    return [one(t) for t in every() if t["from"] <= last and t["to"] >= first]


def lately(since, viewer):
    """A trip begins at the start of its first day and is over when its last one is."""
    def midnight(day, more=0):
        return dt.datetime.combine(dt.date.fromisoformat(day) + dt.timedelta(days=more), dt.time(), viewer).timestamp()
    now, one = dt.datetime.now(viewer).timestamp(), maker()
    found = [Happened(f"trip-{event}-{t['id']}-{day}", event, at, one(t), words) for t in every()
             for event, day, at, words in (("starts", t["from"], midnight(t["from"]), f"{t['title']} begins"), ("ends", t["to"], midnight(t["to"], 1), f"{t['title']} is over"))
             if since < at <= now]
    return sorted(found, key=lambda h: h.at)


register(App("trips", ("trip",), outside=TAKEN, find=find, get=get, between=between, lately=lately,
             events={"starts": "A trip begins", "ends": "A trip is over"}))
