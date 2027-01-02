"""Trips: the times you were away, marked by you, from an afternoon to a
semester. A trip is a name and two days, with a note and a list; it's kept
here (data/trips.json). What it was comes from your other apps by its days:
where you were (features/places.py, and features/shots.py for the days only
your photos know), photos, music, recordings and the rest,
as Your Year has them (features/year.py). Nothing in those apps changes.
From both it also finds the times that look like one you haven't
marked."""
import datetime as dt
import json
import secrets
import sqlite3
import threading
from collections import Counter, defaultdict

from core.config import DATA
from core.util import stamp, write_private
from features.gallery import immich_json
from features.links import links_gone
from features.places import metres, opened, places_all
from features import metrics, shots
from features.year import PARTS, top

TRIPS_FILE = DATA / "trips.json"
MOST, LONGEST, LISTED = 2000, 3660, 200  # trips, days of one, lines of its list
FAR, USUAL, AWAY = 25000, 12, 3 * 3600   # metres from home, days at a place before it's no trip, how long there in a day
_lock = threading.Lock()


def load():
    try:
        kept = json.loads(TRIPS_FILE.read_text())
    except (OSError, ValueError):
        kept = {}
    kept = kept if isinstance(kept, dict) else {}
    return {"trips": kept.get("trips") or [], "no": kept.get("no") or []}


def save(kept):
    write_private(TRIPS_FILE, json.dumps(kept, indent=1, ensure_ascii=False))


def days_of(first, last):
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days < LONGEST:
        raise ValueError("the days in order, up to ten years")
    return a.isoformat(), z.isoformat()


def fields(given, was=None):
    """A trip as the page (or an AI tool) sent it, checked. What isn't given stays."""
    was = was or {"title": "", "from": "", "to": "", "note": "", "list": []}
    new = {k: given.get(k, was[k]) for k in was if k in ("title", "from", "to", "note", "list")}
    for k, most in (("title", 200), ("note", 20000)):
        if not isinstance(new[k], str) or len(new[k]) > most:
            raise ValueError(f"{k}: text, up to {most}")
    new["title"] = new["title"].strip()
    if not new["title"]:
        raise ValueError("title: a name for it")
    new["from"], new["to"] = days_of(str(new["from"]), str(new["to"]))
    if not isinstance(new["list"], list) or len(new["list"]) > LISTED:
        raise ValueError(f"list: up to {LISTED} lines")
    new["list"] = [{"text": str(x["text"]).strip()[:300], "done": bool(x.get("done"))} for x in new["list"] if isinstance(x, dict) and str(x.get("text") or "").strip()]
    return new


def change(given):
    """do: add, edit (id), remove (id), or no (from, to: not a trip, don't ask again)."""
    do = given.get("do")
    with _lock:
        kept = load()
        if do == "add":
            if len(kept["trips"]) >= MOST:
                raise ValueError(f"there are {MOST} trips already")
            trip = {"id": secrets.token_hex(6), **fields(given), "made": stamp()}
            kept["trips"].append(trip)
        elif do == "no":
            kept["no"] = [*kept["no"], list(days_of(str(given.get("from")), str(given.get("to"))))][-500:]
            trip = None
        elif do in ("edit", "remove"):
            at = next((i for i, t in enumerate(kept["trips"]) if t["id"] == given.get("id")), None)
            if at is None:
                raise KeyError("there's no such trip")
            trip = {**kept["trips"][at], **(fields(given, kept["trips"][at]) if do == "edit" else {})}
            kept["trips"][at:at + 1] = [trip] if do == "edit" else []
        else:
            raise ValueError("do: add, edit, remove or no")
        save(kept)
    if do == "remove":
        links_gone("trip", trip["id"])
    return trip


def one(trip_id):
    trip = next((t for t in load()["trips"] if t["id"] == trip_id), None)
    if not trip:
        raise KeyError("there's no such trip")
    return trip


def towns_in(first, last, viewer):
    """The towns of that time, the one you were in longest first. Where you
    live isn't one of them, unless you were nowhere else."""
    a, z = (int(dt.datetime.combine(d, dt.time(), viewer).timestamp()) for d in (dt.date.fromisoformat(first), dt.date.fromisoformat(last) + dt.timedelta(days=1)))
    if not metrics.on("places"):
        rows = shots.towns_seen(first, last)
        return [r[0] for r in rows], sorted({r[1] for r in rows if r[1]})
    with opened() as db:
        rows = db.execute("SELECT p.town, p.country, sum(min(s.stop, ?) - max(s.start, ?)) FROM stays s JOIN places p ON p.id = s.place"
                          " WHERE s.stop > ? AND s.start < ? AND p.hidden = 0 AND p.town != '' GROUP BY p.town, p.country ORDER BY 3 DESC", (z, a, a, z)).fetchall()
        homes = {tuple(r) for r in db.execute("SELECT town, country FROM places WHERE kind = 'home'")}
    rows = [r for r in rows if tuple(r[:2]) not in homes] or rows or shots.towns_seen(first, last, homes)
    return [r[0] for r in rows], sorted({r[1] for r in rows if r[1]})


def overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def maybe(viewer, taken):
    """Times that look like a trip: days in a row, far from home, at places
    you don't go to all the time. The newest first."""
    metrics.need("trips")
    known = [p for p in places_all(viewer)["places"] if not p["hidden"]]
    homes = [(p["lat"], p["lon"]) for p in known if "home" in (p["kind"], p.get("guess"))]
    if not homes:
        return []
    far = {p["id"]: p for p in known if p["kind"] not in ("home", "work", "study") and min(metres((p["lat"], p["lon"]), h) for h in homes) > FAR}
    days, been, today = defaultdict(Counter), defaultdict(set), dt.datetime.now(viewer).date().isoformat()
    with opened() as db:
        rows = db.execute("SELECT start, stop, place FROM stays ORDER BY start").fetchall()
    for start, stop, place in rows:
        at = start
        while place in far and at < stop:
            day = dt.datetime.fromtimestamp(at, viewer).date()
            until = min(stop, int(dt.datetime.combine(day + dt.timedelta(days=1), dt.time(), viewer).timestamp()))
            days[day.isoformat()][place] += until - at
            been[place].add(day.isoformat())
            at = until
    # The days your phone sent nothing: far away by several photos, somewhere
    # you don't often take any. A photo stands for an hour of being there.
    spot, stayed = lambda r: (round(r[3] * 4), round(r[4] * 4)), {dt.datetime.fromtimestamp(s, viewer).date().isoformat() for s, _, _ in rows}
    for r in shots.taken("1990-01-01", today):
        if min(metres(r[3:5], h) for h in homes) <= FAR:
            continue
        been[spot(r)].add(r[2])
        if r[2] not in stayed:
            days[r[2]][spot(r)] += 3600
            far.setdefault(spot(r), {"town": r[5], "says": r[6] or "somewhere"})
    runs = []
    for day in sorted(days):
        there = {p: s for p, s in days[day].items() if len(been[p]) <= USUAL}
        if sum(there.values()) < AWAY:
            continue
        if runs and (dt.date.fromisoformat(day) - dt.date.fromisoformat(runs[-1]["to"])).days == 1:
            runs[-1]["to"] = day
        else:
            runs.append({"from": day, "to": day, "towns": Counter()})
        for p, s in there.items():
            runs[-1]["towns"][far[p]["town"] or far[p]["says"]] += s
    return [{"from": r["from"], "to": r["to"], "towns": [t for t, _ in r["towns"].most_common(3)]} for r in reversed(runs)
            if r["to"] < today and not any(overlap((r["from"], r["to"]), t) for t in taken)][:12]


def trips(viewer):
    """{trips, the latest first, maybe}. Without places: only what you wrote."""
    kept = load()
    found = []
    for t in sorted(kept["trips"], key=lambda t: (t["from"], t["to"]), reverse=True):
        try:
            towns, lands = towns_in(t["from"], t["to"], viewer)
        except (sqlite3.Error, OSError):
            towns, lands = [], []
        found.append({**t, "towns": towns[:3], "allTowns": len(towns), "countries": lands})
    try:
        ideas = maybe(viewer, [(t["from"], t["to"]) for t in kept["trips"]] + [tuple(n) for n in kept["no"]])
    except (sqlite3.Error, OSError, metrics.Off):
        ideas = []
    return {"trips": found, "maybe": ideas}


def where(trip_id, viewer):
    trip = one(trip_id)
    return shots.whole(trip["from"], trip["to"], viewer)


def part(trip_id, name, viewer):
    """A part of Your Year, for the trip's days up to today. None: nothing."""
    trip, today = one(trip_id), dt.datetime.now(viewer).date().isoformat()
    if trip["from"] > today:
        return {"found": None}
    metrics.need_part(name)
    return {"found": PARTS[name](trip["from"], min(trip["to"], today), viewer)}


def cover(trip_id, viewer):
    """A photo for its card: a favorite of that time, else one from the middle."""
    trip = one(trip_id)
    a, z = dt.date.fromisoformat(trip["from"]), dt.date.fromisoformat(trip["to"]) + dt.timedelta(days=1)
    start, end = (dt.datetime.combine(d, dt.time(), viewer) for d in (a, z))
    if start > dt.datetime.now(viewer):
        return {"id": ""}
    span = {"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "type": "IMAGE", "page": 1, "order": "asc"}
    for more in ({"isFavorite": True, "size": 20}, {"size": 200}):
        items = (immich_json("search/metadata", body={**span, **more}, method="POST").get("assets") or {}).get("items") or []
        if items:
            return {"id": items[len(items) // 2]["id"]}
    return {"id": ""}


def year(first, last, viewer):
    """For Your Year: how many, and how many days away."""
    mine = [t for t in load()["trips"] if overlap((t["from"], t["to"]), (first, last))]
    if not mine:
        return None
    days = sum((dt.date.fromisoformat(min(t["to"], last)) - dt.date.fromisoformat(max(t["from"], first))).days + 1 for t in mine)
    long = top({t["title"]: (dt.date.fromisoformat(t["to"]) - dt.date.fromisoformat(t["from"])).days + 1 for t in mine}, 5)
    return {"total": len(mine), "days": days, "longest": long, "eras": {}}


def days(first, last, viewer):
    """The ones these days are in."""
    return {"items": [{k: t[k] for k in ("id", "title", "from", "to")} for t in sorted(load()["trips"], key=lambda t: t["from"]) if overlap((t["from"], t["to"]), (first, last))]}


PARTS["trips"] = year  # a part of Your Year; here, since the trips are made of the others
