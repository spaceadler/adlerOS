"""Looking back on a day or a week: what your apps have from then. Each part
is asked by itself. It's only shown (beside a journal entry, and in Your
Week); nothing is written into your journal or kept."""
import datetime as dt
import threading
import time as clock
from collections import defaultdict

import ical
from features import calculations, calls, channels, company, gitea, house_days, kept_counts, memos, metrics, mood, recipes, trips, year_apps
from features.birthdays import is_birthdays
from features.calendar import calendar_events
from features.gallery import gallery_asset_lite, immich_json
from features.journal_numbers import numbers
from features.places import between
from features.tasks import tasks_done
from features.time_spent import played, spent
from features.year_music import listens

PHOTOS, MOST_DAYS, KEPT = 24, 31, 600
_lock, _kept = threading.Lock(), {}


def span(first, last, viewer):
    """The two days as moments: the first's start, the end of the last."""
    a, b = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (b - a).days < MOST_DAYS:
        raise ValueError(f"up to {MOST_DAYS} days")
    return (dt.datetime.combine(d, dt.time(), viewer) for d in (a, b + dt.timedelta(days=1)))


def events(first, last, viewer):
    got = calendar_events({"from": [first], "to": [last], "tz": [str(viewer)]})["events"]
    return {"items": [{k: e[k] for k in ("id", "uid", "title", "start", "end", "allDay", "location")} for e in got if not is_birthdays(e.get("href") or "") and company.day_of(e["start"], viewer) >= first]}


def tasks(first, last, viewer):
    start, end = span(first, last, viewer)
    return {"items": tasks_done(start, end)}


def photos(first, last, viewer):
    """Some of them, spread over the time, and how many there are."""
    start, end = span(first, last, viewer)
    page, assets = 1, []
    while page and len(assets) < 2000:
        got = immich_json("search/metadata", body={"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "page": page, "size": 500, "withExif": True, "order": "asc"}, method="POST").get("assets") or {}
        assets += got.get("items") or []
        page = int(got["nextPage"]) if got.get("nextPage") else 0
    step = max(1, len(assets) / PHOTOS)
    return {"items": [gallery_asset_lite(assets[int(i * step)]) for i in range(min(PHOTOS, len(assets)))], "total": len(assets)}


def places(first, last, viewer):
    """Each place once, in the order you were there, with how long in all."""
    found = {}
    for p in between(*span(first, last, viewer)):
        one = found.setdefault(p["id"], {**p, "minutes": 0})
        one["minutes"] += p["minutes"]
    return {"items": list(found.values())}


def heard(first, last, viewer):
    """What you listened to and watched, the longest first: songs with what
    Navidrome's log has of them too. Live TV is by itself."""
    by = defaultdict(lambda: {"seconds": 0, "times": 0})
    songs = [{"kind": "song", "item": p["item"], "title": p["title"], "by": ", ".join(p["artists"]), "of": p["album"], "seconds": p["seconds"], "times": p["times"]} for p in listens(first, last, viewer)[0]] if metrics.on("music") else []
    for p in songs + [p for p in played(first, last) if p["kind"] not in ("channel", "song")]:
        one = by[(p["kind"], p["of"] if p["kind"] == "podcast" and p["of"] else p["item"])]
        one.update({k: p[k] for k in ("kind", "item", "title", "by", "of")}, seconds=one["seconds"] + p["seconds"], times=one["times"] + p.get("times", 1))
    items = sorted(by.values(), key=lambda p: -p["seconds"])
    artists = defaultdict(int)
    for p in items:
        if p["kind"] == "song" and p["by"]:
            artists[p["by"]] += p["seconds"]
    return {"items": items[:12], "songs": sum(p["times"] for p in items if p["kind"] == "song"), "seconds": sum(p["seconds"] for p in items),
            "artist": max(artists, key=artists.get) if artists else ""}


def time(first, last, viewer):
    apps = defaultdict(int)
    for _, _, app, seconds, _ in spent(first, last)["rows"]:
        apps[app] += seconds
    return {"seconds": sum(apps.values()), "days": (dt.date.fromisoformat(last) - dt.date.fromisoformat(first)).days + 1, "apps": sorted(apps.items(), key=lambda x: -x[1])[:5]}


def journal(first, last, viewer):
    """How much you wrote, never what: the entry itself is in the Journal."""
    got = numbers(first, last)
    return {"entries": got["entries"], "words": got.get("words", 0), "days": got.get("days", 0), "parts": [[p["name"], p["words"]] for p in got.get("parts", [])[:4]]}


def notes(first, last, viewer):
    """What you ticked off in your notes."""
    done = year_apps.ticked(first, last)
    return {"items": [{"day": d, "title": t} for d, t in done[-40:]], "total": len(done)}


def counted(part):
    """One that Your Year counts, for these days: {} with nothing. Mail and
    News take a while to ask, so an answer is kept for ten minutes."""
    def look(first, last, viewer):
        key, now = (part, first, last, str(viewer)), clock.monotonic()
        with _lock:
            if key in _kept and now - _kept[key][0] < KEPT:
                return _kept[key][1]
        got = year_apps.APPS[part](first, last, viewer) or {}
        with _lock:
            if len(_kept) > 100:
                _kept.clear()
            _kept[key] = (now, got)
        return got
    return look


def videos(first, last, viewer):
    """What Jellyfin says you watched to the end, but for what played in
    adlerOS: that's in what you heard and watched, with how long."""
    got, here = counted("videos")(first, last, viewer), {x.casefold() for p in played(first, last) if p["kind"] == "video" for x in (p["title"], p["of"]) if x}
    items = [["film", name, 1] for name in got.get("some") or []] + [["series", name, n] for name, n in got.get("series") or []]
    return {"items": [{"kind": k, "title": t, "times": n} for k, t, n in items if t.casefold() not in here]}


PARTS = {"events": events, "tasks": tasks, "photos": photos, "places": places, "heard": heard, "tv": channels.days, "memos": memos.days, "calculator": calculations.days, "home": house_days.days, "mood": mood.days, "code": gitea.days, "recipes": recipes.days, "journal": journal, "notes": notes, "books": counted("books"), "mail": counted("mail"), "news": counted("news"),
         "documents": counted("documents"), "torrents": kept_counts.torrent_days, "synced": kept_counts.sync_days, "time": time,
         "calls": calls.days, "people": company.days, "trips": trips.days, "videos": videos}


def lookback(part, first, last, zone):
    viewer = ical.named_zone(zone) or dt.timezone.utc
    list(span(first, last, viewer))  # the days are real ones, and not too many
    metrics.need_part(part, True)
    return PARTS[part](first, last, viewer)
