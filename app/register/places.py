"""Places in the register: the ones you've been to, and on a day, each time you
were at one. A place you hid isn't here. A stay has no key of its own: they're
all worked out again when the phone sends what it had kept, and one's start
can move then."""
from features.dawarich import dawarich
from features.places import between as stays, places_all
from register import NONE, App, Place, Thing, register
from register.shared import LONGEST, good, has, line, midnight, said


def thing(p, start="", end="", about=None):
    return Thing("place", str(p["id"]), p["says"][:LONGEST], start=start, end=end, where=(Place(p["says"], p["id"], p["lat"], p["lon"]),),
                 about=line(", ".join(x for x in (p["town"], p["country"]) if x)) if about is None else about)


def every(viewer):
    got = places_all(viewer)
    if not got["places"] and not all(dawarich()):
        raise LookupError("Dawarich isn't connected")
    return [p for p in got["places"] if not p["hidden"]]


def find(words, viewer):
    found = [p for p in every(viewer) if has(words, p["says"], p["town"], p["country"])]
    return list(good(thing, sorted(found, key=lambda p: not has(words, p["says"]))))


def get(kind, key, viewer):
    return next((thing(p) for p in every(viewer) if str(p["id"]) == key), None)


def between(first, last, viewer):
    """Each time you were somewhere, in order."""
    there = stays(midnight(first, viewer), midnight(last, viewer, 1))
    known = {p["id"]: p for p in every(viewer)}
    return list(good(lambda s: thing(known[s["id"]], said(s["at"], viewer), said(s["at"] + s["minutes"] * 60, viewer)), there))


register(App("places", ("place",), outside=NONE, private=True, find=find, get=get, between=between))
