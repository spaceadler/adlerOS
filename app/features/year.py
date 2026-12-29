"""Your Year: what a year was, from your apps, one part at a time (as Your
Week does for seven days): where your time went, what you heard and watched,
photos, places, people, what you finished and wrote. Worked out when it's
opened and kept in memory for an hour; nothing leaves this machine."""
import datetime as dt
import threading
import time as clock
from collections import Counter, defaultdict

import ical
from features.birthdays import is_birthdays
from features.calendar import calendar_events
from features.carddav import carddav_state
from features.dawarich import dawarich_json, places as places_between
from features.gallery import gallery_asset_lite, immich_json
from features.journal import sections
from features.mail import accounts
from features.tasks import tasks_done
from features.time_spent import played, spent

KEPT, TOP, MIX = 3600, 5, 50
PAGES = 40  # of a thousand photos
_lock = threading.Lock()
_kept = {}  # (part, year, zone) -> (when, what)


def top(counts, n=TOP):
    return [[k, v] for k, v in sorted(counts.items(), key=lambda x: (-x[1], str(x[0]))) if v][:n]


def months(days):
    """How many of these days fall in each month."""
    count = Counter(int(d[5:7]) for d in days)
    return [count[m] for m in range(1, 13)]


def streak(days):
    """The most days in a row among these."""
    best = run = 0
    before = None
    for d in sorted({dt.date.fromisoformat(d) for d in days}):
        run = run + 1 if before and (d - before).days == 1 else 1
        best, before = max(best, run), d
    return best


def time(first, last, viewer):
    apps, days, hours = defaultdict(int), defaultdict(int), [0] * 24
    got = spent(first, last)
    for day, hour, app, seconds, _ in got["rows"]:
        apps[app] += seconds
        days[day] += seconds
        hours[hour] += seconds
    if not apps:
        return None
    return {"seconds": sum(apps.values()), "apps": top(apps), "days": len(days), "busiest": top(days, 1)[0], "hours": hours, "since": max(got["since"], first)}


def heard(first, last, viewer):
    songs, artists, of, names = defaultdict(int), defaultdict(int), {k: defaultdict(int) for k in ("station", "podcast", "book", "video", "channel")}, {}
    seconds, times, by_month = defaultdict(int), Counter(), defaultdict(lambda: defaultdict(int))
    for p in played(first, last):
        seconds[p["kind"]] += p["seconds"]
        if p["kind"] == "song":
            songs[p["item"]] += p["seconds"]
            times[p["item"]] += 1
            names[p["item"]] = {"title": p["title"], "by": p["by"]}
            if p["by"]:
                artists[p["by"]] += p["seconds"]
                by_month[int(p["day"][5:7])][p["by"]] += p["seconds"]
        else:
            # A podcast and a series by their own name, not each episode's.
            of[p["kind"]][(p["of"] if p["kind"] in ("podcast", "video") else "") or p["title"]] += p["seconds"]
    if not seconds:
        return None
    best = top(songs, MIX)
    return {"seconds": dict(seconds), "songs": [{"item": i, **names[i], "times": times[i], "seconds": s} for i, s in best[:TOP]], "mix": [i for i, _ in best],
            "different": len(songs), "artists": top(artists), "months": [(top(by_month[m], 1) or [[None]])[0][0] for m in range(1, 13)], **{k: top(v, 3) for k, v in of.items()}}


def photos(first, last, viewer):
    start, end = dt.datetime.combine(dt.date.fromisoformat(first), dt.time(), viewer), dt.datetime.combine(dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.time(), viewer)
    page, days, towns, best, some, videos, asked = 1, Counter(), Counter(), [], {}, 0, 0
    while page and asked < PAGES:
        asked += 1
        got = immich_json("search/metadata", body={"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "page": page, "size": 1000, "withExif": True, "order": "asc"}, method="POST")["assets"]
        for a in got.get("items") or []:
            day = str(a.get("localDateTime") or a.get("fileCreatedAt") or "")[:10]
            if len(day) != 10:
                continue
            days[day] += 1
            videos += a.get("type") == "VIDEO"
            towns[(a.get("exifInfo") or {}).get("city") or ""] += 1
            if a.get("isFavorite") and len(best) < 200:
                best.append(a)
            some.setdefault(day[:7], a)  # one of each month, when there are few favorites
        page = int(got["nextPage"]) if got.get("nextPage") else 0
    if not days:
        return None
    towns.pop("", None)
    shown = best[::max(1, len(best) // 12)][:12] if len(best) >= 6 else list(some.values())
    return {"total": days.total(), "videos": videos, "months": months(days.elements()), "busiest": top(days, 1)[0], "towns": top(towns), "items": [gallery_asset_lite(a) for a in shown]}


def places(first, last, viewer):
    start, end = (dt.datetime.combine(dt.date.fromisoformat(d), dt.time(), viewer) for d in (first, last))
    been = defaultdict(int)
    for p in places_between(start, end + dt.timedelta(days=1)):
        been[p["name"]] += p["minutes"]
    got = dawarich_json("countries/visited_cities", {"start_at": first, "end_at": last})
    lands = [c for c in got.get("data") or [] if c.get("country")]
    towns = {c["city"] for land in lands for c in land.get("cities") or [] if c.get("city")}
    if not been and not towns:
        return None
    return {"places": len(been), "top": top(been), "countries": sorted({c["country"] for c in lands}), "towns": len(towns)}


def events(first, last, viewer):
    """What was on, and who with: people invited who are in your contacts."""
    got = [e for e in calendar_events({"from": [first], "to": [last], "tz": [str(viewer)]})["events"] if not is_birthdays(e.get("href") or "") and e["start"][:10] >= first]
    if not got:
        return None
    try:
        names = {str(m.get("value") if isinstance(m, dict) else m).lower(): c["name"] for c in carddav_state()[1] for m in c.get("emails") or []}
    except (LookupError, OSError):
        names = {}
    mine = {a["email"].lower() for a in accounts()}
    people, days = Counter(), Counter(e["start"][:10] for e in got)
    for e in got:
        people.update({names[p] for p in e.get("people") or () if p in names and p not in mine})
    return {"total": len(got), "months": months(days.elements()), "busiest": top(days, 1)[0], "people": top(people)}


def tasks(first, last, viewer):
    start, end = (dt.datetime.combine(dt.date.fromisoformat(d), dt.time(), viewer) for d in (first, last))
    done = tasks_done(start, end + dt.timedelta(days=1), pages=100)
    if not done:
        return None
    days = Counter(dt.datetime.fromisoformat(t["doneAt"].replace("Z", "+00:00")).astimezone(viewer).date().isoformat() for t in done)
    return {"total": len(done), "months": months(days.elements()), "busiest": top(days, 1)[0]}


def journal(first, last, viewer):
    """How many days you wrote and how much. A locked part isn't counted."""
    days, words = [], 0
    for part in sections()[3]:
        for e in [] if part.get("lock") else part["entries"]:
            if e["date"] and len(e["date"]) == 10 and first <= e["date"] <= last and not e["locked"]:
                days.append(e["date"])
                words += len(e["text"].split())
    return {"days": len(set(days)), "words": words, "streak": streak(days), "months": months(set(days))} if days else None


PARTS = {"time": time, "heard": heard, "photos": photos, "places": places, "events": events, "tasks": tasks, "journal": journal}


def year(part, number, zone):
    """{found: the part or None}, for a year up to today."""
    viewer = ical.named_zone(zone) or dt.timezone.utc
    today = dt.datetime.now(viewer).date()
    if not 1970 <= number <= today.year:
        raise ValueError("a year that has begun")
    key, now = (part, number, str(viewer)), clock.monotonic()
    with _lock:
        if key in _kept and now - _kept[key][0] < KEPT:
            return {"found": _kept[key][1]}
    found = PARTS[part](f"{number}-01-01", min(dt.date(number, 12, 31), today).isoformat(), viewer)
    with _lock:
        if len(_kept) > 60:
            _kept.clear()
        _kept[key] = (now, found)
    return {"found": found}
