"""Places: where you've been, worked out here from the points your phone sends
(Dawarich takes them in; its server is asked for the new ones every ten
minutes). The points, the places and their names are kept in data/places.db,
on this machine alone.

A phone tells where it is while you move and goes quiet when you stop, so a
stay is mostly a silence: from the point you arrived with until the next one
somewhere else. Places are where the stays are. You name them; the town comes
from your own photos nearby (Immich knows it), so nothing is looked up
outside."""
import bisect
import datetime as dt
import math
import re
import sqlite3
import threading
import time
from collections import Counter, defaultdict

import ical
from core.config import DATA
from features import metrics
from features.calendar import calendar_events
from features.dawarich import dawarich, dawarich_json
from features.gallery import immich_json

DB = DATA / "places.db"
KINDS = ("home", "work", "study", "people", "food", "shop", "sport", "travel", "other")
HOUR, DAY = 3600, 86400
NEAR, JOIN = 250, 300      # metres: still the same stay; still the same place
VAGUE, WILD = 700, 1500    # a point's own accuracy: how much of it to allow for; too vague to use
SHORTEST, HUNCH = 15 * 60, 30 * 60  # less is passing by; and with one point to go by
SILENT = 14 * HOUR         # how long a silence that ends elsewhere still counts as a stay
QUIET = 36 * HOUR          # and one that ends at the same place
CLOSE = 5000               # metres: it woke up as you left, so it saw you leave
PACE = 9                   # metres a second, for when you left
AGAIN, EVERY, LATE = 120, 600, 2 * DAY  # a page asks again; by itself; points that come in late
TOWN = 5000                # metres to a photo whose town it is
_lock = threading.Lock()
_asked = {"at": -1e9, "towns": -1e9}
_photos = {"at": -1e9, "list": []}


def database():
    fresh = not DB.exists()
    db = sqlite3.connect(DB, timeout=10)
    if fresh:
        DB.chmod(0o600)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS points (at INTEGER PRIMARY KEY, lat REAL, lon REAL, vague REAL);
        CREATE TABLE IF NOT EXISTS places (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT DEFAULT '', kind TEXT DEFAULT '', town TEXT DEFAULT '', country TEXT DEFAULT '', hidden INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS spots (id INTEGER PRIMARY KEY, place INTEGER, lat REAL, lon REAL);
        CREATE TABLE IF NOT EXISTS stays (start INTEGER PRIMARY KEY, stop INTEGER, place INTEGER, about INTEGER);
        CREATE INDEX IF NOT EXISTS stays_place ON stays (place);""")
    return db


class opened:
    """The database, one at a time: kept when all went well, closed after."""

    def __enter__(self):
        _lock.acquire()
        try:
            self.db = database()
        except BaseException:
            _lock.release()
            raise
        return self.db

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                self.db.commit()
            self.db.close()
        finally:
            _lock.release()


def metres(a, b):
    east = ((a[1] - b[1] + 180) % 360 - 180) * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(a[0] - b[0], east) * 111320


# ------------------------------------------------------------ from points to stays

def stays_in(points, now):
    """[(start, stop, (lat, lon), about)] from [(at, lat, lon, vague)] in
    order, until now. about: when it ended is a guess."""
    found, here, total = [], [], [0, 0, 0]  # the points of one stay, and their sum by how exact each is

    def centre():
        return total[0] / total[2], total[1] / total[2]

    def leave(then=None):
        at, stop, about = centre(), here[-1][0], False
        if not then:  # quiet since: still there
            stop = max(stop, min(now, stop + SILENT))
        else:  # quiet until this one: you were here for it, less the way there
            far = metres(at, then[1:3])
            quiet, most = then[0] - far / PACE, QUIET if far < CLOSE else SILENT
            about = quiet > stop + most
            stop = max(stop, min(quiet, stop + most))
        if stop - here[0][0] >= (SHORTEST if here[-1][0] - here[0][0] >= 300 else HUNCH):
            found.append((here[0][0], int(stop), at, about))

    for p in points:
        if p[3] > WILD:
            continue
        if here and (p[0] - here[-1][0] > QUIET or metres(centre(), p[1:3]) > max(NEAR, min(p[3], VAGUE))):
            leave(p)
            here, total = [], [0, 0, 0]
        here.append(p)
        weight = 1 / max(p[3], 15) ** 2
        total = [total[0] + p[1] * weight, total[1] + p[2] * weight, total[2] + weight]
    if here:
        leave()
    return found


def work_out(db):
    """The stays again, from all the points. A place keeps its number, and so
    its name; one that's new gets the next. One without a name that no stay
    is at any more goes."""
    spots = db.execute("SELECT place, lat, lon FROM spots").fetchall()
    rows = []
    for start, stop, at, about in stays_in(db.execute("SELECT at, lat, lon, vague FROM points ORDER BY at"), time.time()):
        near = min(((metres(at, s[1:]), s[0]) for s in spots), default=(math.inf, None))
        place = near[1]
        if near[0] > JOIN:
            place = db.execute("INSERT INTO places DEFAULT VALUES").lastrowid
            db.execute("INSERT INTO spots (place, lat, lon) VALUES (?, ?, ?)", (place, *at))
            spots.append((place, *at))
        rows.append((start, stop, place, int(about)))
    db.execute("DELETE FROM stays")
    db.executemany("INSERT OR REPLACE INTO stays VALUES (?, ?, ?, ?)", rows)
    db.execute("DELETE FROM places WHERE name = '' AND kind = '' AND hidden = 0 AND id NOT IN (SELECT place FROM stays)")
    db.execute("DELETE FROM spots WHERE place NOT IN (SELECT id FROM places)")


def fetch(since):
    """Dawarich's points from then on, in order. LookupError when it isn't connected."""
    points, page = {}, 1
    while True:
        got = dawarich_json("points", {"start_at": since, "per_page": 1000, "page": page, "order": "asc"})
        if not isinstance(got, list):
            raise ValueError("Dawarich gave no list of points")
        had = len(points)
        for p in got:
            try:
                at, lat, lon = int(p["timestamp"]), float(p["latitude"]), float(p["longitude"])
            except (KeyError, TypeError, ValueError):
                continue
            if at >= since and abs(lat) <= 90 and abs(lon) <= 180 and (lat or lon):
                points[at] = (at, lat, lon, float(p.get("accuracy") or 50))
        if len(points) == had or page >= 1000:  # nothing new: that was all, however many it gives at a time
            return [points[at] for at in sorted(points)]
        page += 1


_fetching = threading.Lock()


def refresh(after=AGAIN):
    """Takes in what's new, unless that was just done. A few days back are
    asked again, for points that came in late. Points Dawarich no longer has
    from before then stay here."""
    metrics.need("places")
    with _fetching:
        if time.monotonic() - _asked["at"] < after:
            return
        with opened() as db:
            newest = db.execute("SELECT max(at) FROM points").fetchone()[0]
        since = max(0, (newest or 0) - LATE)
        points = fetch(since)
        _asked["at"] = time.monotonic()
        if points:
            with opened() as db:
                was = db.execute("SELECT * FROM points WHERE at >= ? ORDER BY at", (since,)).fetchall()
                if was != points:
                    db.execute("DELETE FROM points WHERE at >= ?", (since,))
                    db.executemany("INSERT INTO points VALUES (?, ?, ?, ?)", points)
                work_out(db)  # with nothing new too: you're still where you were
        towns()


def photos():
    """Every photo with a place, as Immich's map has them; [] without Immich."""
    if time.monotonic() - _photos["at"] > HOUR:
        try:
            _photos["list"] = [(float(m["lat"]), float(m["lon"]), m["id"], m.get("city") or "", m.get("country") or "") for m in immich_json("map/markers")
                               if m.get("lat") is not None and m.get("lon") is not None]
        except (LookupError, OSError, ValueError, KeyError, TypeError):
            _photos["list"] = []
        _photos["at"] = time.monotonic()
    return _photos["list"]


def towns():
    """The town and country of each place that has none yet, from the nearest photo."""
    with opened() as db:
        without = db.execute("SELECT p.id, s.lat, s.lon FROM places p JOIN spots s ON s.place = p.id WHERE p.town = '' GROUP BY p.id").fetchall()
    known = [m for m in photos() if m[3]] if without else []
    if not known:
        return
    known.sort()
    found = []
    for place, lat, lon in without:
        reach = TOWN / 111320
        band = known[bisect.bisect_left(known, (lat - reach,)):bisect.bisect_right(known, (lat + reach, math.inf))]
        near = min(((metres((lat, lon), m), m) for m in band), key=lambda x: x[0], default=None)
        if near and near[0] <= TOWN:
            found.append((near[1][3], near[1][4], place))
    if found:
        with opened() as db:
            db.executemany("UPDATE places SET town = ?, country = ? WHERE id = ?", found)


def forget():
    """Everything your phone sent, and the names you gave your places. Where
    your photos were taken is another metric's (shots.py)."""
    with _fetching, opened() as db:
        db.executescript("DELETE FROM points; DELETE FROM stays; DELETE FROM spots; DELETE FROM places;")
        _asked["at"] = -1e9


def places_keeper():
    """New points every ten minutes, whether or not the page is open."""
    while True:
        try:
            if metrics.on("places") and all(dawarich()):
                refresh(EVERY / 2)
        except (LookupError, OSError, ValueError, sqlite3.Error) as e:
            print(f"places: {type(e).__name__}", flush=True)
        time.sleep(EVERY)


# ------------------------------------------------------------ what the page asks

def called(name, town):
    return name or (f"Somewhere in {town}" if town else "A place without a name")


def nights_in(stays, viewer):
    """How many nights: the ones you were there at three."""
    nights = 0
    for start, stop in stays:
        day = dt.datetime.fromtimestamp(start, viewer).date()
        while (three := dt.datetime.combine(day, dt.time(3), viewer).timestamp()) < stop:
            nights += start <= three
            day += dt.timedelta(days=1)
    return nights


def places_all(viewer):
    """Every place with how often and how long, the longest first. The one
    where most nights are gets a guess: home, until you've said which is."""
    metrics.need("places")
    with opened() as db:
        rows = db.execute("SELECT id, name, kind, town, country, hidden FROM places").fetchall()
        spots, stays = defaultdict(list), defaultdict(list)
        for place, lat, lon in db.execute("SELECT place, lat, lon FROM spots ORDER BY id"):
            spots[place].append((lat, lon))
        for place, start, stop in db.execute("SELECT place, start, stop FROM stays ORDER BY start"):
            stays[place].append((start, stop))
        since = db.execute("SELECT min(at), max(at), count(*) FROM points").fetchone()
    homes = any(r[2] == "home" for r in rows)
    nights = {} if homes else {r[0]: nights_in(stays[r[0]], viewer) for r in rows if not r[5]}
    most = max(nights, key=nights.get, default=None)
    out = []
    for place, name, kind, town, country, hidden in rows:
        if not spots[place]:
            continue
        mine = stays[place]
        out.append({"id": place, "name": name, "kind": kind, "town": town, "country": country, "hidden": bool(hidden), "says": called(name, town), "lat": spots[place][0][0], "lon": spots[place][0][1],
                    "visits": len(mine), "seconds": sum(b - a for a, b in mine), "last": mine[-1][1] if mine else 0, "first": mine[0][0] if mine else 0,
                    **({"guess": "home"} if place == most and nights[place] >= 3 and not name else {})})
    return {"places": sorted(out, key=lambda p: -p["seconds"]), "since": since[0], "seen": since[1], "points": since[2]}


def path_length(points):
    return sum(metres(a[1:3], b[1:3]) for a, b in zip(points, points[1:]))


def day(ymd, viewer):
    """One day: its stays in order, how you got from one to the next, and the
    points to draw it with."""
    metrics.need("places")
    start, stop = (int(dt.datetime.combine(dt.date.fromisoformat(ymd) + dt.timedelta(days=n), dt.time(), viewer).timestamp()) for n in (0, 1))
    with opened() as db:
        stays = db.execute("SELECT s.start, s.stop, s.about, p.id, p.name, p.kind, p.town, (SELECT lat FROM spots WHERE place = p.id ORDER BY id LIMIT 1), (SELECT lon FROM spots WHERE place = p.id ORDER BY id LIMIT 1)"
                           " FROM stays s JOIN places p ON p.id = s.place WHERE s.stop > ? AND s.start < ? AND p.hidden = 0 ORDER BY s.start", (start, stop)).fetchall()
        points = db.execute("SELECT at, lat, lon, vague FROM points WHERE at >= ? AND at < ? AND vague <= ? ORDER BY at", (start, stop, WILD)).fetchall()
        gone = db.execute("SELECT s.start, s.stop FROM stays s JOIN places p ON p.id = s.place WHERE p.hidden = 1 AND s.stop > ? AND s.start < ?", (start, stop)).fetchall()
        newest = db.execute("SELECT max(at) FROM points").fetchone()[0] or 0
        around = [db.execute(f"SELECT {what}(at) FROM points WHERE at {sign} ?", (at,)).fetchone()[0] for what, sign, at in (("max", "<", start), ("min", ">=", stop))]
    points = [p for p in points if not any(a <= p[0] <= b for a, b in gone)]
    out = []
    for i, (a, b, about, place, name, kind, town, lat, lon) in enumerate(stays):
        here = b >= newest and time.time() - newest < SILENT and b > time.time() - HOUR  # the last we heard: still there
        way = None
        if i and stays[i - 1][1] < stop and not any(stays[i - 1][1] <= g[0] < a for g in gone):
            before = stays[i - 1]
            on_the_way = [p for p in points if before[1] <= p[0] <= a]
            far = path_length([(0, before[7], before[8]), *on_the_way, (0, lat, lon)])
            way = {"metres": round(far), "seconds": max(0, a - before[1])}
        out.append({"start": max(a, start), "stop": min(b, stop), "began": a, "ended": b, "about": bool(about), "here": here, "place": place, "says": called(name, town), "kind": kind, "named": bool(name), "town": town, "lat": lat, "lon": lon, "way": way})
    return {"day": ymd, "stays": out, "path": [[p[1], p[2], p[0]] for p in points], "metres": sum((s["way"] or {"metres": 0})["metres"] for s in out),
            "before": around[0], "after": around[1]}


def stretch(first, last, viewer, seen=None):
    """From one day to another (a semester, a trip): the places with how often
    and how long, the towns you were in one after the other, and each day with
    where you were longest. `seen`: the (town, country) of days known from
    somewhere else (shots.py). Up to ten years."""
    metrics.need("places")
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days <= 3660:
        raise ValueError("from…to: days in order, up to ten years")
    start, stop = (int(dt.datetime.combine(d, dt.time(), viewer).timestamp()) for d in (a, z + dt.timedelta(days=1)))
    with opened() as db:
        rows = db.execute("SELECT s.start, s.stop, p.id, p.name, p.kind, p.town, p.country, (SELECT lat FROM spots WHERE place = p.id ORDER BY id LIMIT 1), (SELECT lon FROM spots WHERE place = p.id ORDER BY id LIMIT 1)"
                          " FROM stays s JOIN places p ON p.id = s.place WHERE s.stop > ? AND s.start < ? AND p.hidden = 0 ORDER BY s.start", (start, stop)).fetchall()
        gone = db.execute("SELECT s.start, s.stop FROM stays s JOIN places p ON p.id = s.place WHERE p.hidden = 1 AND s.stop > ? AND s.start < ? ORDER BY s.start", (start, stop)).fetchall()
        points = db.execute("SELECT at, lat, lon FROM points WHERE at >= ? AND at < ? AND vague <= ? ORDER BY at", (start, stop, WILD)).fetchall()
    kept, i = [], 0
    for p in points:  # none from a place you've hidden
        while i < len(gone) and gone[i][1] < p[0]:
            i += 1
        if not (i < len(gone) and gone[i][0] <= p[0]):
            kept.append(p)
    been, days = {}, defaultdict(Counter)
    for s, t, number, name, kind, town, country, lat, lon in rows:
        s, t = max(s, start), min(t, stop)
        one = been.setdefault(number, {"place": number, "says": called(name, town), "named": bool(name), "kind": kind, "town": town, "country": country, "lat": lat, "lon": lon, "visits": 0, "seconds": 0, "days": set(), "first": s, "last": t})
        one["visits"] += 1
        one["seconds"] += t - s
        one["last"] = max(one["last"], t)
        at = s
        while at < t:  # a stay over midnight is on both days
            day_of = dt.datetime.fromtimestamp(at, viewer).date()
            until = min(t, int(dt.datetime.combine(day_of + dt.timedelta(days=1), dt.time(), viewer).timestamp()))
            days[day_of.isoformat()][number] += until - at
            one["days"].add(day_of.isoformat())
            at = until
    far = defaultdict(float)
    for p, q in zip(kept, kept[1:]):
        if q[0] - p[0] < SILENT:
            far[dt.datetime.fromtimestamp(p[0], viewer).date().isoformat()] += metres(p[1:3], q[1:3])
    towns = []
    for ymd in sorted({*days, *(seen or {})}):
        if ymd in days:
            most = Counter()
            for number, seconds in days[ymd].items():
                most[(been[number]["town"], been[number]["country"])] += seconds
            (town, country), _ = most.most_common(1)[0]
        else:
            town, country = seen[ymd]
        if not town:
            continue
        if towns and towns[-1]["town"] == town:
            towns[-1]["to"], towns[-1]["days"] = ymd, towns[-1]["days"] + 1
        else:
            towns.append({"town": town, "country": country, "from": ymd, "to": ymd, "days": 1})
    every = max(1, math.ceil(len(kept) / 4000))  # as many as a map can draw
    return {"from": first, "to": last, "places": sorted(({**p, "days": len(p["days"])} for p in been.values()), key=lambda p: -p["seconds"]), "towns": towns,
            "days": [{"day": ymd, "places": [n for n, _ in days[ymd].most_common(4)], "more": max(0, len(days[ymd]) - 4), "metres": round(far[ymd])} for ymd in sorted(days)],
            "metres": round(sum(far.values())), "path": [[p[1], p[2]] for p in kept[::every]]}


def place(number, viewer):
    """One place: its visits, the times you're usually there, and the photos taken there."""
    metrics.need("places")
    with opened() as db:
        row = db.execute("SELECT id, name, kind, town, country, hidden FROM places WHERE id = ?", (number,)).fetchone()
        if not row:
            raise KeyError("there's no such place")
        spots = db.execute("SELECT lat, lon FROM spots WHERE place = ? ORDER BY id", (number,)).fetchall()
        stays = db.execute("SELECT start, stop, about FROM stays WHERE place = ? ORDER BY start DESC", (number,)).fetchall()
    days, hours, months = Counter(), [0] * 24, Counter()
    for start, stop, _ in stays:
        days[dt.datetime.fromtimestamp(start, viewer).weekday()] += 1
        months[dt.datetime.fromtimestamp(start, viewer).strftime("%Y-%m")] += stop - start
        for t in range(start, stop, HOUR):
            hours[dt.datetime.fromtimestamp(t, viewer).hour] += 1
    shot = [m[2] for m in photos() if any(metres(s, m) <= NEAR for s in spots)]
    return {"id": row[0], "name": row[1], "kind": row[2], "town": row[3], "country": row[4], "hidden": bool(row[5]), "says": called(row[1], row[3]), "lat": spots[0][0], "lon": spots[0][1],
            "visits": [{"start": a, "stop": b, "about": bool(c)} for a, b, c in stays[:400]], "count": len(stays), "seconds": sum(b - a for a, b, _ in stays),
            "weekdays": [days[i] for i in range(7)], "hours": hours, "months": sorted(months.items()), "photos": shot[:60], "photoCount": len(shot)}


def events_at(number, zone):
    """What was in your calendar while you were there: [{uid, title, start,
    location}], the newest first. Those are also the best names for it."""
    metrics.need("places")
    viewer = ical.named_zone(zone) or dt.timezone.utc
    with opened() as db:
        stays = db.execute("SELECT start, stop FROM stays WHERE place = ? AND start > ? ORDER BY start", (number, time.time() - 365 * DAY)).fetchall()
    if not stays:
        return []
    first, last = (dt.datetime.fromtimestamp(t, viewer).date().isoformat() for t in (stays[0][0], stays[-1][1]))
    found = []
    for e in calendar_events({"from": [first], "to": [last], "tz": [zone]})["events"]:
        if e["allDay"]:
            continue
        a, b = (dt.datetime.fromisoformat(e[k]) for k in ("start", "end"))
        a, b = ((t if t.tzinfo else t.replace(tzinfo=viewer)).timestamp() for t in (a, b))
        if sum(max(0, min(b, stop) - max(a, start)) for start, stop in stays) > (b - a) / 2 > 0:
            found.append({**{k: e[k] for k in ("id", "uid", "title", "start", "location")}, "at": a})
    return sorted(found, key=lambda e: -e["at"])


def change(number, name=None, kind=None, hidden=None):
    with opened() as db:
        if not db.execute("SELECT 1 FROM places WHERE id = ?", (number,)).fetchone():
            raise KeyError("there's no such place")
        if name is not None:
            if not isinstance(name, str) or len(name) > 100:
                raise ValueError("a name of up to 100 letters")
            db.execute("UPDATE places SET name = ? WHERE id = ?", (re.sub(r"\s+", " ", name).strip(), number))
        if kind is not None:
            if kind and kind not in KINDS:
                raise ValueError(f"kind: one of {', '.join(KINDS)}")
            db.execute("UPDATE places SET kind = ? WHERE id = ?", (kind, number))
        if hidden is not None:
            db.execute("UPDATE places SET hidden = ? WHERE id = ?", (int(hidden is True), number))


def merge(number, into):
    """Two that are one place: its visits go to the other, and new ones there too."""
    with opened() as db:
        if number == into or db.execute("SELECT count(*) FROM places WHERE id IN (?, ?)", (number, into)).fetchone()[0] != 2:
            raise KeyError("there's no such place")
        db.execute("UPDATE spots SET place = ? WHERE place = ?", (into, number))
        db.execute("UPDATE stays SET place = ? WHERE place = ?", (into, number))
        db.execute("DELETE FROM places WHERE id = ?", (number,))


# ------------------------------------------------------------ for the other apps

def began():
    """The day of your first stay, or None."""
    metrics.need("places")
    with opened() as db:
        first = db.execute("SELECT min(start) FROM stays").fetchone()[0]
    return dt.date.fromtimestamp(first).isoformat() if first else None


def between(start, end):
    """Where you stayed between two moments (Your Week, Your Year, a journal
    entry): [{id, name, town, country, at, minutes}], in order. The hidden
    ones aren't there. LookupError when nothing was ever taken in and
    Dawarich isn't connected."""
    metrics.need("places")
    if all(dawarich()):
        try:
            refresh()
        except (OSError, ValueError):
            pass  # it doesn't answer: what's here is still true
    a, b = int(start.timestamp()), int(end.timestamp())
    with opened() as db:
        if not all(dawarich()) and not db.execute("SELECT 1 FROM points LIMIT 1").fetchone():
            raise LookupError("Dawarich isn't connected")
        rows = db.execute("SELECT p.id, p.name, p.town, p.country, s.start, s.stop FROM stays s JOIN places p ON p.id = s.place WHERE s.stop > ? AND s.start < ? AND p.hidden = 0 ORDER BY s.start", (a, b)).fetchall()
    return [{"id": i, "name": called(name, town), "town": town, "country": country, "at": max(s, a), "minutes": round((min(t, b) - max(s, a)) / 60)} for i, name, town, country, s, t in rows]
