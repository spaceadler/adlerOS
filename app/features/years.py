"""This day in every year there is, for Overview: which years your apps know
(what a day of one had is lookback.py's to say), and a few numbers of the same
time in each year, side by side, to see how they grow. Only counted here,
nothing is written anywhere."""
import datetime as dt
import sqlite3
import threading
import time as clock
from collections import defaultdict

import ical
from features import company, gitea, metrics, mood
from features.birthdays import is_birthdays
from features.calendar import calendar_events, calendar_state
from features.gallery import immich_json
from features.journal import open_entries
from features.journal_numbers import numbers
from features.places import began as places_began, between
from features.tasks import tasks_done
from features.time_spent import played, spent
from features.year import PARTS as YEAR
from features.year_apps import ticked
from features.year_music import listens

SPANS = {"month": 30, "season": 91, "year": 365}  # the days up to that one
EMPTY = 3  # years in a row with nothing: there's none before them either
KEPT, FAR = 3600, 60
AWAY = (LookupError, OSError, ValueError, KeyError, TypeError, sqlite3.Error)
_lock, _kept = threading.Lock(), {}


def buckets():
    """{month: photos}, the first of each."""
    return {b["timeBucket"][:7]: b["count"] for b in immich_json("timeline/buckets")}


def firsts():
    """The year each app but the photos begins with."""
    yield lambda: metrics.need("journal") or min(e["date"] for _, e in open_entries() if e["date"])
    yield lambda: spent("1970-01-01", "2999-12-31")["since"]
    yield places_began


def events_years():
    """The years with an event in them. One that repeats began whenever, a
    holiday in 1974 say, so it doesn't make a year one to look at."""
    return {e["start"].year for own in calendar_state()[1].values() for i in own[1] for e in i["events"] if not e.get("rrule") and not is_birthdays(e.get("href") or "")}


def years(zone):
    """The years before this one that may have something, the latest first."""
    now = dt.datetime.now(ical.named_zone(zone) or dt.timezone.utc).year
    found, began = set(), now
    for look in (lambda: metrics.need("photos") or {int(m[:4]) for m, n in buckets().items() if n}, lambda: metrics.need("events") or events_years()):
        try:
            found |= look()
        except AWAY:
            pass
    for look in firsts():
        try:
            began = min(began, max(now - FAR, int(str(look() or now)[:4])))
        except AWAY:
            pass
    return {"years": sorted({y for y in found | set(range(began, now)) if now - FAR <= y < now}, reverse=True)}


# ------------------------------------------------------- how it grew

def moments(first, last, viewer):
    return dt.datetime.combine(first, dt.time(), viewer), dt.datetime.combine(last + dt.timedelta(days=1), dt.time(), viewer)


def photos_in(first, last, viewer):
    """Whole months as the timeline counts them, the days at the ends one by one."""
    def some(a, b):
        start, end = moments(a, b, viewer)
        page, n = 1, 0
        while page and page < 20:
            got = immich_json("search/metadata", body={"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "page": page, "size": 1000}, method="POST").get("assets") or {}
            n, page = n + len(got.get("items") or []), int(got["nextPage"]) if got.get("nextPage") else 0
        return n
    whole, total, a = buckets(), 0, first
    while a <= last:
        after = (a.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        b = min(last, after - dt.timedelta(days=1))
        total += whole.get(f"{a:%Y-%m}", 0) if a.day == 1 and b.day == (after - dt.timedelta(days=1)).day else some(a, b)
        a = after
    return total


def finished(a, b, viewer):
    done, failed = len(ticked(a.isoformat(), b.isoformat())), None
    try:
        done += len(tasks_done(*moments(a, b, viewer)))
    except LookupError as e:
        failed = e
    if failed and not done:
        raise failed
    return done


def events_in(a, b, viewer):
    got = calendar_events({"from": [a.isoformat()], "to": [b.isoformat()], "tz": [str(viewer)]})["events"]
    return sum(not is_birthdays(e.get("href") or "") and e["start"][:10] >= a.isoformat() for e in got)


def commits_in(spans, viewer):
    """All the years at once: Gitea walks a repository's whole history for
    each time it's asked about an old one."""
    a, b = min(s[0] for s in spans), max(s[1] for s in spans)
    start, end = moments(a, b, viewer)
    on = [dt.datetime.fromisoformat(c["at"]).astimezone(viewer).date() for c in gitea.committed(gitea.touched(start, 200), gitea.yours()[1], start, end, 10000)]
    return [sum(x <= d <= y for d in on) for x, y in spans]


def mood_in(a, b, viewer):
    got = mood.year(a.isoformat(), b.isoformat(), viewer) or {}
    return round(got.get("usual") or 0, 2)


def of_year(part, count):
    """One that Your Year counts already, for these days."""
    def look(a, b, viewer):
        return count(YEAR[part](a.isoformat(), b.isoformat(), viewer) or defaultdict(int))
    return look


GROWN = {
    "photos": photos_in,
    "music": lambda a, b, viewer: sum(p["seconds"] for p in listens(a.isoformat(), b.isoformat(), viewer)[0]),
    "words": lambda a, b, viewer: numbers(a.isoformat(), b.isoformat()).get("words", 0),
    "places": lambda a, b, viewer: len({p["id"] for p in between(*moments(a, b, viewer))}),
    "finished": finished,
    "events": events_in,
    "mood": mood_in,
    "people": lambda a, b, viewer: company.days(a.isoformat(), b.isoformat(), viewer)["total"],
    "calls": of_year("calls", lambda g: g["total"]),
    "trips": of_year("trips", lambda g: g["days"]),
    "heard": lambda a, b, viewer: sum(p["seconds"] for p in played(a.isoformat(), b.isoformat()) if p["kind"] in ("podcast", "book")),
    "videos": of_year("videos", lambda g: g["seconds"]),
    "tv": of_year("tv", lambda g: g["seconds"]),
    "books": of_year("books", lambda g: g["total"]),
    "news": of_year("news", lambda g: g["total"]),
    "mail": of_year("mail", lambda g: g["sent"]),
    "documents": of_year("documents", lambda g: g["total"]),
    "recipes": of_year("recipes", lambda g: g["made"]),
    "memos": of_year("memos", lambda g: g["total"]),
    "calculator": of_year("calculator", lambda g: g["total"]),
    "home": of_year("home", lambda g: g["times"]),
    "torrents": of_year("torrents", lambda g: g["total"]),
    "synced": of_year("synced", lambda g: g["total"]),
    "time": lambda a, b, viewer: sum(r[3] for r in spent(a.isoformat(), b.isoformat())["rows"]),
}


PARTS = (*GROWN, "commits")


def same_day(day, year):
    """That day in another year: 29 February is the 28th where there's none."""
    try:
        return day.replace(year=year)
    except ValueError:
        return day.replace(year=year, day=28)


def grown(part, day, span, zone):
    """{years: [[year, how much]]} of the days up to this one, the oldest first."""
    viewer, day, days = ical.named_zone(zone) or dt.timezone.utc, dt.date.fromisoformat(day), SPANS[span]
    if not 1970 <= day.year <= 2999:
        raise ValueError("a day")
    metrics.need_part(part)
    key, now = (part, day, span, str(viewer)), clock.monotonic()
    with _lock:
        if key in _kept and now - _kept[key][0] < KEPT:
            return _kept[key][1]
    ends = [same_day(day, y) for y in (day.year, *(y for y in years(zone)["years"] if y < day.year))]
    spans, out, empty = [(d - dt.timedelta(days=days - 1), d) for d in ends], [], 0
    counts = commits_in(spans, viewer) if part == "commits" else (GROWN[part](*s, viewer) for s in spans)
    for d, n in zip(ends, counts):
        if out and out[-1][0] - d.year > EMPTY:  # one photo with a wrong date, years before the rest
            break
        out.append([d.year, n])
        empty = 0 if n else empty + 1
        if empty >= EMPTY:
            break
    while out and not out[-1][1]:
        out.pop()
    got = {"years": out[::-1]}
    with _lock:
        if len(_kept) > 100:
            _kept.clear()
        _kept[key] = (now, got)
    return got
