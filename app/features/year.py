"""Your Year: what a year was, from your apps, one part at a time (as Your
Week does for seven days): where your time went, what you heard and watched,
photos, places, people, what you finished and wrote. "eras" in a part is what
it has of each month, to remember it by. The music is year_music.py, and what
other apps count year_apps.py. Worked out when it's
opened and kept in memory for an hour; nothing leaves this machine."""
import datetime as dt
import threading
import time as clock
from collections import Counter, defaultdict

import ical
from features import calculations, channels, gitea, house_days, kept_counts, memos, metrics, mood, recipes
from features.birthdays import is_birthdays
from features.calendar import calendar_events
from features.carddav import carddav_state
from features.gallery import gallery_asset_lite, immich_json
from features.journal_numbers import numbers, remembered, streak
from features.mail import accounts
from features.places import between
from features.tasks import tasks_done
from features.time_spent import played, spent
from features.year_apps import APPS
from features.year_music import music

KEPT, TOP, FEW = 3600, 5, 4  # FEW: of a month
PAGES = 40  # of a thousand photos
AT_ONCE = ("tv", "memos", "calculator", "trips", "mood", "torrents", "synced")  # quick to count and yours to clear: never from memory
_lock = threading.Lock()
_kept = {}  # (part, year, zone) -> (when, what)


def top(counts, n=TOP):
    return [[k, v] for k, v in sorted(counts.items(), key=lambda x: (-x[1], str(x[0]))) if v][:n]


def months(days):
    """How many of these days fall in each month."""
    count = Counter(int(d[5:7]) for d in days)
    return [count[m] for m in range(1, 13)]


def time(first, last, viewer):
    apps, days, hours, opens, months = defaultdict(int), defaultdict(int), [0] * 24, defaultdict(int), defaultdict(lambda: defaultdict(int))
    got = spent(first, last)
    for day, hour, app, seconds, times in got["rows"]:
        apps[app] += seconds
        opens[app] += times
        months[int(day[5:7])][app] += seconds
        days[day] += seconds
        hours[hour] += seconds
    if not apps:
        return None
    return {"seconds": sum(apps.values()), "apps": top(apps), "days": len(days), "busiest": top(days, 1)[0], "hours": hours, "since": max(got["since"], first), "opened": top(opens, 1),
            "months": [sum(months[m].values()) if m in months else 0 for m in range(1, 13)], "eras": {m: {"seconds": sum(x.values()), "app": top(x, 1)} for m, x in months.items()}}


def heard(first, last, viewer):
    """What played besides songs and Live TV: a podcast and a series by their own name,
    not each episode's."""
    of, seconds = {k: defaultdict(int) for k in ("station", "podcast", "book", "video")}, defaultdict(int)
    for p in played(first, last):
        if p["kind"] in of:
            seconds[p["kind"]] += p["seconds"]
            of[p["kind"]][(p["of"] if p["kind"] in ("podcast", "video") else "") or p["title"]] += p["seconds"]
    return {"seconds": dict(seconds), **{k: top(v) for k, v in of.items()}} if seconds else None


def spread(assets):
    """A few of a month's photos: favorites first, then from all over it."""
    liked = [a for a in assets if a.get("isFavorite")]
    rest = [a for a in assets if not a.get("isFavorite") and a.get("type") != "VIDEO"] or assets
    both = liked[::max(1, len(liked) // FEW)][:FEW] + rest[::max(1, len(rest) // FEW)][:FEW]
    return list({a["id"]: a for a in both}.values())[:FEW]


def photos(first, last, viewer):
    start, end = dt.datetime.combine(dt.date.fromisoformat(first), dt.time(), viewer), dt.datetime.combine(dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.time(), viewer)
    page, days, towns, best, some, videos, asked = 1, Counter(), Counter(), [], defaultdict(list), 0, 0
    where = defaultdict(Counter)
    while page and asked < PAGES:
        asked += 1
        got = immich_json("search/metadata", body={"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "page": page, "size": 1000, "withExif": True, "order": "asc"}, method="POST")["assets"]
        for a in got.get("items") or []:
            day = str(a.get("localDateTime") or a.get("fileCreatedAt") or "")[:10]
            if len(day) != 10:
                continue
            days[day] += 1
            videos += a.get("type") == "VIDEO"
            town = (a.get("exifInfo") or {}).get("city") or ""
            towns[town] += 1
            where[int(day[5:7])][town] += bool(town)
            if a.get("isFavorite") and len(best) < 200:
                best.append(a)
            some[int(day[5:7])].append(a)
        page = int(got["nextPage"]) if got.get("nextPage") else 0
    if not days:
        return None
    towns.pop("", None)
    eras = {m: {"total": len(a), "town": (top(where[m], 1) or [[""]])[0][0], "items": [gallery_asset_lite(x) for x in spread(a)]} for m, a in some.items()}
    shown = best[::max(1, len(best) // 12)][:12] if len(best) >= 6 else [a[0] for a in some.values()]
    return {"total": days.total(), "videos": videos, "months": months(days.elements()), "busiest": top(days, 1)[0], "towns": top(towns), "items": [gallery_asset_lite(a) for a in shown], "eras": eras}


def places(first, last, viewer):
    start, end = (dt.datetime.combine(dt.date.fromisoformat(d), dt.time(), viewer) for d in (first, last))
    been, names, eras = defaultdict(int), {}, defaultdict(lambda: defaultdict(int))
    towns, lands = set(), set()
    for p in between(start, end + dt.timedelta(days=1)):
        been[p["id"]] += p["minutes"]
        names[p["id"]] = p["name"]
        eras[dt.datetime.fromtimestamp(p["at"], viewer).month][p["id"]] += p["minutes"]
        towns |= {p["town"]} - {""}
        lands |= {p["country"]} - {""}
    if not been:
        return None
    return {"places": len(been), "top": [[names[i], n] for i, n in top(been)], "countries": sorted(lands), "towns": len(towns),
            "eras": {m: {"places": len(n), "top": [names[k] for k, _ in top(n, 3)]} for m, n in eras.items()}}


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
    # What was only once is what a month is remembered by; what repeats is said once.
    often, eras = Counter(e["title"].casefold() for e in got), {}
    for e in got:
        era = eras.setdefault(int(e["start"][5:7]), {"total": 0, "once": [], "often": Counter()})
        era["total"] += 1
        if often[e["title"].casefold()] == 1:
            long = (dt.date.fromisoformat(e["end"][:10]) - dt.date.fromisoformat(e["start"][:10])).days
            era["once"].append((-long, not e.get("location"), e["start"], e["title"]))
        else:
            era["often"][e["title"]] += 1
    eras = {m: {"total": x["total"], "once": [[t, s[:10]] for _, _, s, t in sorted(sorted(x["once"])[:3], key=lambda y: y[2])], "often": top(x["often"], 1)} for m, x in eras.items()}
    return {"total": len(got), "months": months(days.elements()), "busiest": top(days, 1)[0], "people": top(people), "eras": eras,
            "often": top(Counter(e["title"] for e in got if often[e["title"].casefold()] > 1))}


def tasks(first, last, viewer):
    start, end = (dt.datetime.combine(dt.date.fromisoformat(d), dt.time(), viewer) for d in (first, last))
    done = tasks_done(start, end + dt.timedelta(days=1), pages=100)
    if not done:
        return None
    days, eras = Counter(), defaultdict(list)
    for t in done:
        day = dt.datetime.fromisoformat(t["doneAt"].replace("Z", "+00:00")).astimezone(viewer).date().isoformat()
        days[day] += 1
        eras[int(day[5:7])].append(t["title"])
    return {"total": len(done), "months": months(days.elements()), "busiest": top(days, 1)[0], "eras": {m: {"total": len(x), "some": x[-3:]} for m, x in eras.items()}}


def journal(first, last, viewer):
    """How often and how much you wrote, and entries to read again. A locked
    part isn't in it."""
    got = numbers(first, last)
    if not got["entries"]:
        return None
    kept = ("entries", "words", "days", "streak", "months", "monthWords", "week", "parts", "tags", "says")
    memories, eras = remembered(first, last)
    return {**{k: got[k] for k in kept}, "memories": memories, "eras": eras}


PARTS = {"time": time, "music": music, "heard": heard, "photos": photos, "places": places, "events": events, "tasks": tasks, "journal": journal, **APPS,
         "tv": channels.year, "memos": memos.year, "calculator": calculations.year, "home": house_days.year, "mood": mood.year, "code": gitea.year, "recipes": recipes.year, "torrents": kept_counts.torrent_year, "synced": kept_counts.sync_year}


def year(part, number, zone):
    """{found: the part or None}, for a year up to today."""
    viewer = ical.named_zone(zone) or dt.timezone.utc
    today = dt.datetime.now(viewer).date()
    if not 1970 <= number <= today.year:
        raise ValueError("a year that has begun")
    metrics.need_part(part)
    key, now = (part, number, str(viewer)), clock.monotonic()
    with _lock:
        if part not in AT_ONCE and key in _kept and now - _kept[key][0] < KEPT:
            return {"found": _kept[key][1]}
    found = PARTS[part](f"{number}-01-01", min(dt.date(number, 12, 31), today).isoformat(), viewer)
    with _lock:
        if len(_kept) > 60:
            _kept.clear()
        _kept[key] = (now, found)
    return {"found": found}
