"""The calendar in the register. Birthdays are Contacts', so their calendar is
left out. An event somebody else is in, or one made from a mail, may hold
their words and is marked so; whether a calendar is shared isn't known here."""
import datetime as dt
import sqlite3

import ical
from features import people
from features.alerts import alert_settings
from features.birthdays import is_birthdays
from features.caldav import calendar_state
from features.places import places_all
from register import SOME, App, Happened, Place, Thing, register
from register.shared import LONGEST, taken, good, has, line, moment

BACK, AHEAD = dt.timedelta(days=5 * 366), dt.timedelta(days=366)  # how far Search looks
DAY = dt.timedelta(days=1)


def times(first, last, viewer, wanted=lambda event: True):
    """Every time of the events on these days, each with who's invited."""
    calendars, there = calendar_state()
    for c in calendars:
        if is_birthdays(c["href"]):
            continue
        for item in there.get(c["href"], (None, []))[1]:
            if not any(wanted(e) for e in item["events"]):
                continue
            try:
                found = ical.expand(item["events"], first, last, viewer)
            except (ValueError, TypeError, LookupError, OverflowError):
                continue
            invited = sorted({p for e in item["events"] for p in e.get("people") or ()})
            yield from ({**o, "people": invited} for o in found if o["uid"] and o["status"] != "CANCELLED")


def spots(viewer):
    """{a name you gave a place: the place}."""
    try:
        return {p["name"].casefold(): Place(p["name"], p["id"], p["lat"], p["lon"]) for p in places_all(viewer)["places"] if p["name"] and not p["hidden"]}
    except (sqlite3.Error, OSError, LookupError, ValueError, TypeError):
        return {}


def where(location, mine):
    """Its address, as your own place when it's called the same."""
    text = next((x.strip() for x in location.splitlines() if x.strip()), "")
    if not text or text.lower().startswith(("http://", "https://")):  # a call's link is nowhere
        return ()
    return (mine.get(text.casefold()) or mine.get(text.split(",")[0].strip().casefold()) or Place(text[:200]),)


def maker(viewer):
    """What makes a thing of one time of an event."""
    mine, mailed = spots(viewer), taken("event")

    def thing(o):
        who, names = people.found([("email", p, "") for p in o["people"]])
        start, end = ends(o, viewer)
        last = (end - DAY).date().isoformat() if o["allDay"] else end.isoformat()
        return Thing("event", o["uid"], (o["title"] or "(No title)")[:LONGEST], start=o["start"] if o["allDay"] else start.isoformat(), end=last, where=where(o["location"], mine),
                     who=who, names=names, about=line(o["description"]), outside=o["uid"] in mailed or any(p not in people.yours() for p in o["people"]))
    return thing


def ends(o, viewer):
    return moment(o["start"], viewer), moment(o["end"], viewer)


def nearest(rows, viewer):
    """Each event once: its next time, the soonest first, then the ones that
    are over by their last time, the latest first."""
    now, ahead, past = dt.datetime.now(viewer), {}, {}
    for o in sorted(rows, key=lambda o: ends(o, viewer)[0]):
        if ends(o, viewer)[1] > now:
            ahead.setdefault(o["uid"], o)
        else:
            past[o["uid"]] = o
    over = [o for uid, o in past.items() if uid not in ahead]
    return [*ahead.values(), *sorted(over, key=lambda o: ends(o, viewer)[0], reverse=True)]


def find(words, viewer):
    today, match = dt.datetime.now(viewer).date(), lambda e: has(words, e["title"], e["location"], e["description"])
    return list(good(maker(viewer), nearest([o for o in times(today - BACK, today + AHEAD, viewer, match) if match(o)], viewer)))


def get(kind, key, viewer):
    today = dt.datetime.now(viewer).date()
    for back, ahead in ((BACK, AHEAD), (50 * AHEAD, 10 * AHEAD)):  # most are near
        found = nearest(times(today - back, today + ahead, viewer, lambda e: e["uid"] == key), viewer)
        if found:
            return next(good(maker(viewer), (o for o in found if o["uid"] == key)), None)
    return None


def between(first, last, viewer):
    days = (dt.date.fromisoformat(d) for d in (first, last))
    return list(good(maker(viewer), sorted(times(*days, viewer), key=lambda o: ends(o, viewer)[0])))


def lately(since, viewer):
    """soon is as long before as your notifications are, and the way there
    when the event says how long that takes."""
    now, lead = dt.datetime.now(viewer), dt.timedelta(minutes=alert_settings()["lead"])
    found = []
    for o in times(dt.datetime.fromtimestamp(max(0, since), viewer).date(), now.date() + 2 * DAY, viewer):
        start, end = ends(o, viewer)
        name = line(o["title"]) or "An event"
        said = [("starts", start, f"{name} starts"), ("ends", end, f"{name} is over")]
        if not o["allDay"]:
            said.append(("soon", start - lead - dt.timedelta(minutes=o.get("travel") or 0), f"{name} starts at {start:%H:%M}"))
        found += [(at.timestamp(), event, o, words) for event, at, words in said if since < at.timestamp() <= now.timestamp()]
    thing = maker(viewer)
    return list(good(lambda f: Happened(f"event-{f[1]}-{f[2]['id']}-{f[2]['start']}", f[1], f[0], thing(f[2]), f[3]), sorted(found, key=lambda f: f[0])))


register(App("calendar", ("event",), outside=SOME, find=find, get=get, between=between, lately=lately,
             events={"soon": "An event is about to start", "starts": "An event starts", "ends": "An event is over"}))
