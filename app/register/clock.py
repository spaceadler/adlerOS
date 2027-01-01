"""Alarms in the register. When one will ring depends on the device and on
adlerOS being open there, so that isn't said. When one last rang is known."""
import datetime as dt

from features.clock import clock_get
from register import App, Happened, Thing, register
from register.day_shared import LONGEST, good, has, line, said

DAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")  # as JavaScript counts them


def thing(a):
    days = ", ".join(DAYS[d] for d in a.get("days") or ())
    return Thing("alarm", str(a["id"]), str(a.get("label") or "Alarm")[:LONGEST], about=line(f"{a['h']:02d}:{a['m']:02d}{f', {days}' if days else ''}{'' if a.get('on') else ', off'}"))


def alarms():
    got = (clock_get().get("data") or {}).get("alarms")
    return got if isinstance(got, list) else []


def find(words, viewer):
    return [t for t in good(thing, alarms()) if has(words, t.title, t.about)]


def get(kind, key, viewer):
    return next((t for t in good(thing, alarms()) if t.key == key), None)


def lately(since, viewer):
    """The last time each one rang. lastRang is also set when an alarm is
    changed, and by a snooze, so only the minute it's set for counts."""
    now = dt.datetime.now(viewer).timestamp()

    def rang(a):
        at = (a.get("lastRang") or 0) * 60
        if since < at <= now and said(at, viewer)[11:16] == f"{a['h']:02d}:{a['m']:02d}":
            return Happened(f"alarm-rang-{a['id']}-{at}", "rang", at, thing(a), f"{line(thing(a).title)} rang at {a['h']:02d}:{a['m']:02d}")
    return sorted(good(rang, alarms()), key=lambda h: h.at)


register(App("clock", ("alarm",), find=find, get=get, lately=lately, events={"rang": "An alarm rang"}))
