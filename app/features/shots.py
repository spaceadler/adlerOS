"""Where your photos were taken, beside the points your phone sends (places.py):
each one's time, spot and town, from Immich, kept in data/places.db on this
machine. They fill the days nothing else knows, like the years before Dawarich,
for Trips and Places. What's new is asked for every hour, all of it once a week.

A phone can be wrong about where it is, by hundreds of kilometres where its
signal is disturbed, and then every photo lands on the same faraway spot. You
can't be at two places minutes apart, so those give themselves away
(wrong_ones), and they're left out."""
import bisect
import datetime as dt
import json
import sqlite3
import time
from collections import Counter, defaultdict

from core.config import DATA
from features import metrics
from features.gallery import immich_json
from features.places import DAY, HOUR, NEAR, metres, opened, stretch

APART = 10000        # metres: a spot of its own, to tell the wrong ones
FAST = 250           # metres a second: more than a plane, so one of the two is wrong
AROUND = 2 * DAY     # how near in time a contradiction counts
JAMMED = DATA / "jammed.json"  # [[lat, lon]] of more airports, yours to fill in
KNOWN = (            # airports that false GPS signals have put ships, planes and phones at, by OPSGROUP's report of 2024, C4ADS' of 2019 and the news
    (31.72, 35.99),  # Amman
    (45.00, 37.35),  # Anapa
    (33.82, 35.49),  # Beirut
    (30.11, 31.40),  # Cairo
    (44.58, 38.01),  # Gelendzhik
    (45.03, 39.17),  # Krasnodar
    (55.98, 37.39),  # Moscow, Sheremetyevo
    (55.59, 37.26),  # Moscow, Vnukovo
    (59.80, 30.26),  # Saint Petersburg, Pulkovo
    (45.05, 33.98),  # Simferopol
    (54.82, 32.03),  # Smolensk
    (43.45, 39.96),  # Sochi
    (32.01, 34.89),  # Tel Aviv
    (43.40, 132.15),  # Vladivostok
)
DRIFT = 25000        # metres around those that it wanders
OFTEN = 60           # days at a spot, and it's one of yours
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


def jammed():
    """The airports on your own list."""
    try:
        return [(float(lat), float(lon)) for lat, lon in json.loads(JAMMED.read_text())]
    except (OSError, ValueError, TypeError):
        return []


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
    around an airport on your own list, else the one you aren't at all the time
    (OFTEN), else around a KNOWN airport, else that which contradicts the most
    others, else the one you're at less. So who lives near a KNOWN one keeps
    their photos."""
    yours = jammed()
    known = (*yours, *KNOWN)
    airport = [next((-1 - i for i, j in enumerate(known) if metres(j, r[3:5]) <= DRIFT), None) for r in rows]
    spots, clashes = [s if a is None else a for s, a in zip(spots_of(rows), airport)], []
    for i in range(1, len(rows)):
        a, b = spots[i - 1], spots[i]
        if a != b and metres(rows[i - 1][3:5], rows[i][3:5]) > FAST * max(60, rows[i][1] - rows[i - 1][1]):
            clashes.append((rows[i][1], a, b))
    days, against = defaultdict(set), defaultdict(set)
    for spot, r in zip(spots, rows):
        days[spot].add(r[2])
    for _, a, b in clashes:
        against[a].add(b)
        against[b].add(a)
    doubt = lambda spot: (-len(yours) <= spot < 0, len(days[spot]) < OFTEN, spot < 0, len(against[spot]), -len(days[spot]))
    when = defaultdict(list)  # when each spot was the wrong one of two
    for at, a, b in clashes:
        when[max(a, b, key=doubt)].append(at)
    out = set()
    for spot, r in zip(spots, rows):
        i = bisect.bisect_left(when[spot], r[1] - AROUND) if spot in when else 0
        if spot in when and i < len(when[spot]) and when[spot][i] <= r[1] + AROUND:
            out.add(r[0])
    return out


def refresh_shots():
    """Takes in Immich's photos: all of them the first time and once a week
    (what's deleted goes), else those that changed since."""
    metrics.need("photo-places")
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
        if rows or gone:  # what's wrong may change with every new one
            every = db.execute("SELECT id, at, day, lat, lon FROM shots ORDER BY at, id").fetchall()
            db.execute("UPDATE shots SET wrong = 0")
            db.executemany("UPDATE shots SET wrong = 1 WHERE id = ?", [(i,) for i in wrong_ones(every)])
    return len(rows)


def any_kept():
    with opened() as db:
        db.executescript(TABLE)
        return db.execute("SELECT 1 FROM shots LIMIT 1").fetchone() is not None


def forget():
    with opened() as db:
        db.executescript(f"{TABLE} DELETE FROM shots; DELETE FROM shots_asked;")


def shots_keeper():
    while True:
        try:
            refresh_shots()
        except LookupError:
            pass  # no Immich here, or it's off in Metrics
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as e:
            print(f"photos' places: {type(e).__name__}", flush=True)
        time.sleep(HOUR)


# ------------------------------------------------------------ what the pages ask


def taken(first, last):
    """The photos of those days that say where: (id, at, day, lat, lon, town,
    country). None from near a place you've hidden, and none when that's off in Metrics."""
    if not metrics.on("photo-places"):
        return []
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
