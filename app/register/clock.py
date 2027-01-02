"""Alarms in the register. When one will ring depends on the device and on
adlerOS being open there, so that isn't said. When one last rang is known."""
import datetime as dt

from features.clock import clock_get
from register import TAKEN, App, Happened, Thing, register
from register.shared import LONGEST, good, has, line, said, taken

DAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")  # as JavaScript counts them


def thing(a, theirs):
    days = ", ".join(DAYS[d] for d in a.get("days") or ())
    return Thing("alarm", str(a["id"]), str(a.get("label") or "Alarm")[:LONGEST], about=line(f"{a['h']:02d}:{a['m']:02d}{f', {days}' if days else ''}{'' if a.get('on') else ', off'}"), outside=str(a["id"]) in theirs)


def maker():
    theirs = taken("alarm")
    return lambda a: thing(a, theirs)


def alarms():
    got = (clock_get().get("data") or {}).get("alarms")
    return got if isinstance(got, list) else []


def find(words, viewer):
    return [t for t in good(maker(), alarms()) if has(words, t.title, t.about)]


def get(kind, key, viewer):
    return next((t for t in good(maker(), alarms()) if t.key == key), None)


def lately(since, viewer):
    """The last time each one rang. lastRang is also set when an alarm is
    changed, and by a snooze, so only the minute it's set for counts."""
    now, one = dt.datetime.now(viewer).timestamp(), maker()

    def rang(a):
        at = (a.get("lastRang") or 0) * 60
        clock = said(at, viewer)[11:16]
        if since < at <= now and (clock == f"{a['h']:02d}:{a['m']:02d}" or a.get("early") == a["lastRang"]):  # early: by the day's first event
            return Happened(f"alarm-rang-{a['id']}-{at}", "rang", at, one(a), f"{line(one(a).title)} rang at {clock}")
    return sorted(good(rang, alarms()), key=lambda h: h.at)


register(App("clock", ("alarm",), outside=TAKEN, find=find, get=get, lately=lately, events={"rang": "An alarm rang"}))
