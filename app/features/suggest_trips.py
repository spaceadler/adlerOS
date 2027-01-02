"""Suggestions about trips: free days and a town you know, a trip you haven't
marked, and what a coming one doesn't have yet. Where you were comes from
Places, so the first two are private."""
import datetime as dt
import sqlite3
from collections import Counter, defaultdict

from features import trips
from features.links import links_of
from features.places import metres
from features.suggest_facts import DAY, ago, ahead, listed, month, said_day
from features.suggest_kinds import Away, NotThere, Suggestion, kind

AHEAD, BACK = 56, 56             # days looked at in the calendar
USED = 0.6                       # of the weekdays have something: then an empty one is a free one
FAR, A_DAY = 25_000, 130_000     # metres from home, and how far more for each free day
LONG_AGO, BEFORE = 120, 21       # days since you were there, days before a trip


def busy(things):
    """The days with something in them. One whole day without a place or people
    is a holiday or a note, as far as a date can say."""
    found = set()
    for t in things:
        first, last = (dt.date.fromisoformat(d) for d in t.days())
        if len(t.start) > 10 or t.where or t.who or t.names or t.outside or last > first:
            found |= {first + n * DAY for n in range(min(366, (last - first).days + 1))}
    return found


def free_days(f):
    """The next days in a row with nothing on, with a weekend in them, or None."""
    behind, coming = f.between("calendar", f.today - BACK * DAY, f.today - DAY), f.between("calendar", f.today, f.today + AHEAD * DAY)
    taken, before = busy(coming) | busy(f.between("trips", f.today, f.today + AHEAD * DAY)), busy([t for t in behind if len(t.start) > 10])
    weekdays = [d for d in (f.today - n * DAY for n in range(1, BACK + 1)) if d.weekday() < 5]
    used = sum(d in before for d in weekdays) >= USED * len(weekdays)  # without that, an empty weekday says nothing
    run = []
    for n in range(3, AHEAD + 1):
        day = f.today + n * DAY
        if day not in taken and (used or day.weekday() > 4):
            run.append(day)
            if n < AHEAD:
                continue
        if len(run) >= (3 if used else 2) and {5, 6} <= {d.weekday() for d in run}:
            return run
        run = []
    return None


def towns(f):
    """({town: its Stays}, the one you've been in most lately)."""
    _, rows = f.past("places")
    by, lately = defaultdict(list), (f.today - BACK * DAY).isoformat()
    for s in rows:
        by[s.town].append(s)
    most = Counter(town for town, _ in {(s.town, s.day) for s in rows if s.day >= lately})
    return by, max(sorted(most), key=most.get, default="")


@kind("trip-free", name="Free days", about="Some days in a row with nothing in your calendar, and a town you liked and haven't been to for long",
      reads=("calendar", "trips", "places"), past=("places",), app="trips", good=4,
      called=lambda key: f"Free days from {key}")
def trip_free(f):
    by, home = towns(f)
    run = free_days(f) if home and len(by) > 1 else None
    if not run:
        return []
    at, good = (by[home][0].lat, by[home][0].lon), []
    for town, rows in by.items():
        days = sorted({s.day for s in rows})
        far, quiet = metres(at, (rows[0].lat, rows[0].lon)), (f.today - dt.date.fromisoformat(days[-1])).days
        if town != home and len(days) > 1 and quiet >= LONG_AGO and FAR < far <= A_DAY * len(run):
            good.append((len(days), town, days[-1], quiet))
    if not good:
        return []
    n, town, last, quiet = max(good)
    first, end, been = run[0], run[-1], dt.date.fromisoformat(last)
    return [Suggestion(first.isoformat(), f"{len(run)} free days, and {town}", f"{said_day(first, f.today)} to {said_day(end, f.today)} has nothing in your calendar. You were in {town} on {n} days, the last time in {month(been, f.today)}, {ago(quiet)}.",
                       "Mark a trip", "trip", {"title": town, "from": first.isoformat(), "to": end.isoformat()}, by=first.isoformat(), strong=min(1, n / 10))]


@kind("trip-noticed", name="Were these trips?", about="Days far from home that look like a trip and aren't among yours", reads=("places", "gallery", "trips"), app="trips", every=6, in_app=False,
      called=lambda key: f"Days away from {key}")
def trip_noticed(f):
    kept = trips.load()
    try:
        found = trips.maybe(f.viewer, [(t["from"], t["to"]) for t in kept["trips"]] + [tuple(n) for n in kept["no"]])
    except (sqlite3.Error, OSError) as e:
        raise Away("places: didn't answer") from e
    out = []
    for t in found:
        first, last = dt.date.fromisoformat(t["from"]), dt.date.fromisoformat(t["to"])
        if (f.today - last).days > 180 or not t["towns"]:
            continue
        when = f"On {said_day(first, f.today)}" if first == last else f"From {said_day(first, f.today)} to {said_day(last, f.today)}"
        out.append(Suggestion(t["from"], f"Was {t['towns'][0]} a trip?", f"{when} you were in {listed(t['towns'])}, far from home and not at places you often go to. It isn't among your trips.",
                              "Mark it", "trip", {"title": t["towns"][0], "from": t["from"], "to": t["to"]}, strong=min(1, ((last - first).days + 1) / 7)))
    return out


@kind("trip-coming", name="What a trip still needs", about="In the three weeks before one, when it has no list or nothing linked to it", reads=("trips", "documents"), app="trips", thing="trip", useful=3, good=5)
def trip_coming(f):
    own, out = {t["id"]: t for t in trips.load()["trips"]}, []
    for t in f.between("trips", f.today + DAY, f.today + BEFORE * DAY):
        if f.day(t.start) <= f.today or t.key not in own:
            continue
        without = [] if own[t.key]["list"] else ["list"]
        if papers(f) and not any(x["kind"] in ("document", "file") for x in links_of("trip", t.key)):
            without.append("document linked to it")
        if without:
            out.append(Suggestion(t.key, t.title, f"It begins {ahead((f.day(t.start) - f.today).days)}, on {said_day(f.day(t.start), f.today)}, and has no {' and no '.join(without)}.", "Open it", about=(t,), by=t.start[:10], strong=len(without) / 2))
    return out


def papers(f):
    """Whether there's a place for documents. Files can be linked too, but a trip
    without one is nothing to say when you keep no papers here."""
    try:
        return f.there("documents")
    except (NotThere, Away):
        return False
