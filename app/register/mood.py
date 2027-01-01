"""Mood in the register: each entry with its moment and its values. What you
wrote beside them is searched and never given, nor is the place or what was
going on."""
import datetime as dt

from features import mood
from register import App, Thing, register
from register.day_shared import good, has, line, moment


def every(viewer, *days):
    """[(an entry, {a tracker's tag: itself})], the newest first."""
    known = {t["tag"]: t for t in mood.trackers()}
    return [(e, known) for e in reversed(mood.entries(*days, viewer=viewer)) if e["id"]]


def value(tag, n, known):
    t = known.get(tag) or {"label": tag, "type": "", "uom": ""}
    if t["type"] == "tick":
        return t["label"]
    return f"{t['label']} {round(n / 60)} min" if t["uom"] == "timer" else f"{t['label']} {n:g}"


def thing(found, viewer):
    e, known = found
    at = moment(e["at"], viewer)
    return Thing("mood", str(e["id"]), f"Mood, {at:%-d %B %Y}", start=at.isoformat(timespec="seconds"), names=tuple(line(p) for p in e["people"]), about=line(", ".join(value(tag, n, known) for tag, n in e["values"])))


def find(words, viewer):
    return list(good(lambda f: has(words, f[0]["text"], *f[0]["people"], *f[0]["context"], *(x for tag, _ in f[0]["values"] for x in (tag, (f[1].get(tag) or {}).get("label")))) and thing(f, viewer), every(viewer)))


def get(kind, key, viewer):
    return next(good(lambda f: str(f[0]["id"]) == key and thing(f, viewer), every(viewer)), None)


def between(first, last, viewer):
    return list(good(lambda f: thing(f, viewer), reversed(every(viewer, first, last))))


register(App("mood", ("mood",), private=True, find=find, get=get, between=between))
