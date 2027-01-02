"""An alarm that goes by the first event of its day. Its own time stays the
latest one: whatever goes wrong here, it still rings then. What's worked out is
only ever an earlier time, "so long before the first event", and never earlier
than you said. So the page (time-alarm.js), the house's rules and the evening's
word all have the same answer.

On the alarm itself (clock.js keeps it): first: {before: minutes, earliest:
"05:30", others: "07:00" or ""}. others is how early an event that somebody else
is in, or that came from a mail, may make it; "" leaves those out.

Whole-day events, birthdays and cancelled ones don't count, nor one that begins
before the alarm's earliest time, since it couldn't wake you for it: that's said
in the evening. A day's plan is kept (data/later.db), so when the calendar stops
answering at night the last answer still holds."""
import datetime as dt
import json
import re
import time
from zoneinfo import ZoneInfo

from features.alerts import now, zone
from features.caldav import calendar_state
from features.clock import clock_get
from features.notifications import notify
from features.people import yours
from features.time_watch import opened
from register import AWAY
from register.calendar import ends, times
from register.shared import line, taken

CLOCK = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
LONGEST, FRESH, SAYS, TIMES = 12 * 60, 120, 20, 6  # minutes before an event; seconds a day's events are kept; the hour it says when; how often an evening
SLACK = 6 * 60  # seconds a page may be late with ringing
_events = {}


def said(at):
    return f"{at:%H:%M}"


def moment(day, clock, viewer):
    """That time by the clock on that day. One the clocks skip is the hour after, one they have twice the first."""
    return dt.datetime.combine(day, dt.time.fromisoformat(clock), viewer)


def rule(alarm):
    """What it goes by, checked, or None: a rule that makes no sense is no rule."""
    f = alarm.get("first")
    if not isinstance(f, dict) or type(f.get("before")) is not int or not 0 <= f["before"] <= LONGEST:
        return None
    latest, earliest, others = f"{alarm['h']:02d}:{alarm['m']:02d}", f.get("earliest"), f.get("others") or ""
    if not isinstance(earliest, str) or not CLOCK.fullmatch(earliest) or earliest > latest or others and not (isinstance(others, str) and CLOCK.fullmatch(others)):
        return None
    return {"before": f["before"], "earliest": earliest, "others": max(others, earliest) if others and others <= latest else "", "latest": latest}


def first_events(day, viewer):
    """That day's events with a time, the earliest first, each with whether
    somebody else's hand may be in it."""
    had = _events.get((day, str(viewer)))
    if had and time.monotonic() - had[0] < FRESH:
        return had[1]
    calendars, _ = calendar_state()
    if not calendars:
        raise LookupError("no calendar")
    mailed, found = taken("event"), []
    for o in times(day, day, viewer):
        if o["allDay"]:
            continue
        start, end = ends(o, viewer)
        if start.astimezone(viewer).date() == day and end - start < dt.timedelta(days=1):
            found.append((start, line(o["title"], 120) or "an event", max(0, int(o.get("travel") or 0)), theirs(o, mailed)))
    found.sort(key=lambda e: e[0].timestamp())
    for old in [k for k in _events if time.monotonic() - _events[k][0] > FRESH]:
        _events.pop(old, None)
    _events[day, str(viewer)] = (time.monotonic(), found)
    return found


def theirs(o, mailed):
    return o["uid"] in mailed or any(p not in yours() for p in o["people"])


def long(minutes):
    h, m = divmod(minutes, 60)
    return " and ".join(x for x in (f"{h} hour{'' if h == 1 else 's'}" if h else "", f"{m} minute{'' if m == 1 else 's'}" if m or not h else "") if x)


def work_out(alarm, day, viewer, events):
    """{at, why, missed} for one day, from its events."""
    r = rule(alarm)
    latest, earliest = moment(day, r["latest"], viewer), moment(day, r["earliest"], viewer)
    best, why, missed = latest, "", ""
    for start, title, travel, other in events:
        if start.timestamp() <= earliest.timestamp():
            missed = missed or f"“{title}” begins at {said(start.astimezone(viewer))}, before this alarm may ring."
            continue
        floor = earliest
        if other:
            if not r["others"]:
                continue
            floor = max(earliest, moment(day, r["others"], viewer), key=dt.datetime.timestamp)
        wake = dt.datetime.fromtimestamp(max(start.timestamp() - (r["before"] + travel) * 60, floor.timestamp()), viewer)
        if wake.timestamp() < best.timestamp():
            best = wake
            way = f", with {long(travel)} to get there" if travel else ""
            why = f"“{title}” begins at {said(start.astimezone(viewer))}{way}."
            if start.timestamp() - (r["before"] + travel) * 60 < floor.timestamp():
                why += f" It doesn't ring before {said(floor)}."
    if not why:
        counted = [e for e in events if not e[3] or r["others"]]
        why = "No event needs you up before the latest time." if counted else "There's no event that day that counts, so it's the latest time."
    return {"at": int(best.timestamp()), "latest": int(latest.timestamp()), "why": why, "missed": missed, "known": True}


def keep(alarm, day, plan):
    with opened() as db:
        db.execute("DELETE FROM plans WHERE day < ?", ((day - dt.timedelta(days=8)).isoformat(),))
        db.execute("INSERT OR REPLACE INTO plans VALUES (?, ?, ?)", (str(alarm["id"]), day.isoformat(), json.dumps(plan)))


def kept(alarm, day):
    with opened() as db:
        row = db.execute("SELECT plan FROM plans WHERE alarm = ? AND day = ?", (str(alarm["id"]), day.isoformat())).fetchone()
    return json.loads(row[0]) if row else None


def plan(alarm, day, viewer):
    """When it rings on a day, and why. It never raises: without the calendar
    it's what was known before, else the latest time."""
    mark = [rule(alarm), str(viewer)]
    try:
        made = {**work_out(alarm, day, viewer, first_events(day, viewer)), "rule": mark}
    except AWAY:
        had = kept(alarm, day)
        if had and had.get("rule") == mark:
            return {**had, "known": False, "why": f"{had['why']} Your calendar doesn't answer now, so this is from before."}
        latest = int(moment(day, rule(alarm)["latest"], viewer).timestamp())
        return {"at": latest, "latest": latest, "why": "Your calendar doesn't answer, so it's the latest time.", "missed": "", "known": False}
    if kept(alarm, day) != made:
        keep(alarm, day, made)
    return made


def alarms():
    """The ones that are on and go by the first event."""
    out = []
    for a in (clock_get().get("data") or {}).get("alarms") or []:
        try:
            if a.get("on") and a.get("first") and rule(a):
                out.append(a)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


def rings_on(alarm, day):
    return not alarm.get("days") or (day.weekday() + 1) % 7 in alarm["days"]


def coming(tz=""):
    """Today's and tomorrow's times of each, for the page: it rings at them
    even if it loses the server meanwhile."""
    viewer = zone()
    if tz:
        try:
            viewer = ZoneInfo(str(tz)[:64])
        except (OSError, ValueError, KeyError):  # one this machine doesn't know
            pass
    today = now().astimezone(viewer).date()
    out = [{"id": str(a["id"]), "day": day.isoformat(), "first": a["first"], **{k: v for k, v in plan(a, day, viewer).items() if k != "rule"}} for a in alarms() for day in (today, today + dt.timedelta(days=1)) if rings_on(a, day)]
    return {"plans": out, "now": int(time.time())}


def ring_time(alarm, day, viewer):
    """For whoever else goes by an alarm (the house's rules): when it rings that day."""
    early = alarm.get("early")
    rang = dt.datetime.fromtimestamp(early * 60, viewer) if type(early) is int else None
    if rang and rang.date() != day:
        rang = None
    if not alarm.get("first") or not rule(alarm):
        return moment(day, f"{alarm['h']:02d}:{alarm['m']:02d}", viewer)
    planned = dt.datetime.fromtimestamp(plan(alarm, day, viewer)["at"], viewer)
    # It rang already: that's when it was, though a page may have been some minutes late with it.
    return rang if rang and abs(planned.timestamp() - rang.timestamp()) > SLACK else planned


def told(alarm, day, rings=None):
    """What was said about that day last: [the time, how often]. rings: said now."""
    which = (f"told|{alarm['id']}", day.isoformat())
    with opened() as db:
        row = db.execute("SELECT plan FROM plans WHERE alarm = ? AND day = ?", which).fetchone()
        had = json.loads(row[0]) if row else ["", 0]
        if rings:
            db.execute("INSERT OR REPLACE INTO plans VALUES (?, ?, ?)", (*which, json.dumps([rings, had[1] + 1])))
    return had


def evening():
    """In the evening: when tomorrow's alarm rings, and why. Said again when
    something changes that time, a few times an evening at most."""
    at = now()
    if at.hour < SAYS:
        return
    day = at.date() + dt.timedelta(days=1)
    for a in alarms():
        if not rings_on(a, day):
            continue
        p = plan(a, day, at.tzinfo)
        rings = said(dt.datetime.fromtimestamp(p["at"], at.tzinfo))
        last, often = told(a, day)
        if last == rings or often >= TIMES:
            continue
        told(a, day, rings)  # first, so a stop in between can't say it twice
        name = line(a.get("label"), 60) or "Your alarm"
        notify("clock", f"{name} rings at {rings} tomorrow" if not often else f"{name} now rings at {rings} tomorrow", " ".join(x for x in (p["why"], p["missed"]) if x), "app:clock")
