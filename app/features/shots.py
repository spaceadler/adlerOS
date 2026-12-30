"""Where your photos were taken, beside the points your phone sends (places.py):
each one's time, spot and town, from Immich, kept in data/places.db on this
machine. They fill the days nothing else knows, like the years before Dawarich,
for Trips and Places. What's new is asked for every hour, all of it once a week.

A phone can be wrong about where it is, by hundreds of kilometres where its
signal is disturbed, and then every photo lands on the same faraway spot. You
can't be at two places minutes apart, so those give themselves away
(wrong_ones), and they're left out."""
import datetime as dt
import sqlite3
import time
from collections import Counter, defaultdict

from features.gallery import immich_json
from features.places import DAY, HOUR, NEAR, metres, opened, stretch

APART = 30000        # metres: a spot of its own, to tell the wrong ones
FAST = 250           # metres a second: more than a plane, so one of the two is wrong
AROUND = 2 * DAY     # how near in time a contradiction counts
SPOT = 400           # metres: one dot on the map
TABLE = """CREATE TABLE IF NOT EXISTS shots (id TEXT PRIMARY KEY, at INTEGER, day TEXT, lat REAL, lon REAL, town TEXT, country TEXT, wrong INTEGER DEFAULT 0);
           CREATE INDEX IF NOT EXISTS shots_day ON shots (day);
           CREATE TABLE IF NOT EXISTS shots_asked (what TEXT PRIMARY KEY, at INTEGER);"""


def line(a):
    """A photo as Immich has it: (id, at, day, lat, lon, town, country), or None."""
    e = a.get("exifInfo") or {}
    try:
        lat, lon = float(e["latitude"]), float(e["longitude"])
        at = int(dt.datetime.fromisoformat(a["fileCreatedAt"].replace("Z", "+00:00")).timestamp())
    except (KeyError, TypeError, ValueError):
        return None
    day = str(a.get("localDateTime") or "")[:10]
    return (str(a["id"]), at, day, lat, lon, e.get("city") or "", e.get("country") or "") if (lat or lon) and len(day) == 10 else None


def spots_of(rows):
    """Each photo's spot, a number: those within APART of each other share one."""
    middles, out = [], []
    for r in rows:
        here = next((i for i, m in enumerate(middles) if metres(m, r[3:5]) <= APART), None)
        if here is None:
            here = len(middles)
            middles.append(r[3:5])
        out.append(here)
    return out


def wrong_ones(rows):
    """The ids of photos that say they're where you can't have been. `rows` in
    the order they were taken. Of two spots minutes apart, the wrong one is
    that which contradicts several others, else the one you're at less."""
    spots, clashes = spots_of(rows), []
    for i in range(1, len(rows)):
        a, b = spots[i - 1], spots[i]
        if a != b and metres(rows[i - 1][3:5], rows[i][3:5]) > FAST * max(60, rows[i][1] - rows[i - 1][1]):
            clashes.append((rows[i][1], a, b))
    if not clashes:
        return set()
    days = defaultdict(set)
    for spot, r in zip(spots, rows):
        days[spot].add(r[2])
    wrong, first = set(), 0
    for spot, r in zip(spots, rows):
        while first < len(clashes) and clashes[first][0] < r[1] - AROUND:
            first += 1
        against = defaultdict(set)
        for at, a, b in clashes[first:]:
            if at > r[1] + AROUND:
                break
            against[a].add(b)
            against[b].add(a)
        mine = against.get(spot)
        if mine and all((len(mine), -len(days[spot])) > (len(against[o]), -len(days[o])) for o in mine):
            wrong.add(r[0])
    return wrong


def refresh_shots():
    """Takes in Immich's photos: all of them the first time and once a week
    (what's deleted goes), else those that changed since."""
    now = int(time.time())
    with opened() as db:
        db.executescript(TABLE)
        asked = dict(db.execute("SELECT what, at FROM shots_asked"))
    whole = now - asked.get("all", 0) > 7 * DAY
    since = {} if whole else {"updatedAfter": dt.datetime.fromtimestamp(asked["new"] - HOUR, dt.timezone.utc).isoformat()}
    rows, page, gone = {}, 1, []
    while page:
        got = immich_json("search/metadata", body={**since, "withExif": True, "size": 1000, "page": page, "order": "asc"}, method="POST")["assets"]
        for a in got["items"]:
            r = line(a)
            if r:
                rows[r[0]] = r
            else:
                gone.append((str(a.get("id")),))
        page = int(got["nextPage"]) if got.get("nextPage") else None
        time.sleep(0.2)  # it's in no hurry, and the machine may be small
    with opened() as db:
        if whole:
            db.execute("DELETE FROM shots")
        db.executemany("DELETE FROM shots WHERE id = ?", gone)
        db.executemany("INSERT OR REPLACE INTO shots (id, at, day, lat, lon, town, country) VALUES (?, ?, ?, ?, ?, ?, ?)", rows.values())
        db.executemany("INSERT OR REPLACE INTO shots_asked VALUES (?, ?)", [("new", now), *([("all", now)] if whole else [])])
        if rows or gone:
            every = db.execute("SELECT id, at, day, lat, lon FROM shots ORDER BY at, id").fetchall()
            db.execute("UPDATE shots SET wrong = 0")
            db.executemany("UPDATE shots SET wrong = 1 WHERE id = ?", [(i,) for i in wrong_ones(every)])
    return len(rows)


def shots_keeper():
    while True:
        try:
            refresh_shots()
        except LookupError:
            pass  # no Immich here
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as e:
            print(f"photos' places: {type(e).__name__}", flush=True)
        time.sleep(HOUR)


# ------------------------------------------------------------ what the pages ask


def taken(first, last):
    """The photos of those days that say where: (id, at, day, lat, lon, town,
    country). None from near a place you've hidden."""
    with opened() as db:
        db.executescript(TABLE)
        rows = db.execute("SELECT id, at, day, lat, lon, town, country FROM shots WHERE wrong = 0 AND day BETWEEN ? AND ? ORDER BY at", (first, last)).fetchall()
        hidden = db.execute("SELECT s.lat, s.lon FROM spots s JOIN places p ON p.id = s.place WHERE p.hidden = 1").fetchall()
    return [r for r in rows if not any(metres(h, r[3:5]) <= 2 * NEAR for h in hidden)]


def on_the_map(rows):
    """One dot for photos taken together: [{lat, lon, town, country, photos, id, day}]."""
    dots, cells = [], defaultdict(list)
    for i, _, day, lat, lon, town, country in rows:
        cell = (round(lat * 100), round(lon * 100))
        near = next((d for x in (-1, 0, 1) for y in (-1, 0, 1) for d in cells[cell[0] + x, cell[1] + y] if metres((d["lat"], d["lon"]), (lat, lon)) <= SPOT), None)
        if near:
            near["photos"] += 1
        else:
            near = {"lat": lat, "lon": lon, "town": town, "country": country, "photos": 1, "id": i, "day": day}
            dots.append(near)
            cells[cell].append(near)
    return sorted(dots, key=lambda d: -d["photos"])[:300]


def whole(first, last, viewer):
    """Places' stretch of days, with your photos for the days it knows nothing
    of: photoDays [{day, towns, photos}] and seen, the dots for the map."""
    known = stretch(first, last, viewer)
    been, by = {d["day"] for d in known["days"]}, defaultdict(list)
    for r in taken(first, last):
        if r[2] not in been:
            by[r[2]].append(r)
    if not by:
        return {**known, "photoDays": [], "seen": []}
    towns = {day: Counter((r[5], r[6]) for r in rows if r[5]).most_common() for day, rows in by.items()}
    return {**(stretch(first, last, viewer, {day: t[0][0] for day, t in towns.items() if t}) if any(towns.values()) else known),
            "photoDays": [{"day": day, "towns": [t for (t, _), _ in towns[day][:4]], "photos": len(by[day])} for day in sorted(by)],
            "seen": on_the_map([r for day in sorted(by) for r in by[day]])}


def towns_seen(first, last, homes=()):
    """The towns and countries in those days' photos, the most photographed
    first. Not where you live, unless there's nothing else."""
    most = Counter((r[5], r[6]) for r in taken(first, last) if r[5]).most_common()
    return [t for t, _ in most if t not in homes] or [t for t, _ in most]
