"""What your home did, by the day: how often each light, switch, door and
the like went on or open, and for how long. Home Assistant is asked for it,
and it only remembers about ten days, so each day that's over is counted
once and only its sums are kept, in data/house.db on this machine alone.
Today is asked for when it's looked at. People and motion aren't counted."""
import datetime as dt
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
from collections import defaultdict

import ical
from core.config import DATA
from core.kept import Kept
from features import metrics
from features.hass import ask, hass, rooms

BACK, EVERY, AT_ONCE = 9, 3600, 40  # days Home Assistant still has, seconds between looks, devices in one question
ON = {"light": {"on"}, "switch": {"on"}, "fan": {"on"}, "humidifier": {"on"}, "siren": {"on"}, "media_player": {"playing"}, "vacuum": {"cleaning"},
      "lawn_mower": {"mowing"}, "cover": {"open", "opening"}, "valve": {"open", "opening"}, "lock": {"unlocked"}, "binary_sensor": {"on"}}
OPENS = {"door": "door", "garage_door": "door", "garage": "door", "gate": "door", "opening": "door", "window": "window"}
AWAY = (None, "unknown", "unavailable")
TOP = 5
_kept = Kept(DATA / "house.db", """
    CREATE TABLE IF NOT EXISTS did (day TEXT, entity TEXT, name TEXT, kind TEXT, times INTEGER, seconds INTEGER, PRIMARY KEY (day, entity)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS counted (day TEXT PRIMARY KEY) WITHOUT ROWID;""")


def devices():
    """{entity: (name, kind)} of what's counted. A cover or a sensor on a
    door or a window is one."""
    hidden, found = set(rooms()["hidden"]), {}
    for s in ask("GET", "states"):
        entity, a = s["entity_id"], s.get("attributes") or {}
        kind = entity.split(".")[0]
        opens = OPENS.get(a.get("device_class")) if kind in ("cover", "binary_sensor") else None
        if entity in hidden or kind not in ON or kind == "binary_sensor" and not opens:
            continue
        found[entity] = (str(a.get("friendly_name") or entity)[:200], opens or kind)
    return found


def counted(points, on, start, end):
    """(times it went on, seconds it was on) between two moments, from its
    [(when, state)]. Away for a while and back as it was isn't a time, and
    while it's away nobody knows how it is."""
    times, seconds, was, lit, since = 0, 0.0, None, False, start
    for at, state in points:
        at = min(max(at, start), end)
        seconds += at - since if lit else 0
        if state not in AWAY:
            now = state in on
            times += now and was is False
            was = now
        lit, since = state in on, at
    return times, round(seconds + (end - since if lit else 0))


def ask_day(day, zone, found):
    """{entity: (times, seconds)} of a day, or of today until now."""
    start = dt.datetime.combine(day, dt.time(), zone)
    end = min(dt.datetime.combine(day + dt.timedelta(days=1), dt.time(), zone), dt.datetime.now(zone))
    utc, names, did = (lambda t: f"{t.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"), sorted(found), {}
    for i in range(0, len(names), AT_ONCE):
        query = urllib.parse.urlencode({"end_time": utc(end), "filter_entity_id": ",".join(names[i:i + AT_ONCE]), "minimal_response": "", "no_attributes": ""})
        for points in ask("GET", f"history/period/{utc(start)}?{query}", timeout=60):
            entity = points[0].get("entity_id") if points else None
            if entity in found:
                times, seconds = counted([(dt.datetime.fromisoformat(p["last_changed"]).timestamp(), p.get("state")) for p in points], ON[entity.split(".")[0]], start.timestamp(), end.timestamp())
                if times or seconds:
                    did[entity] = times, seconds
    return did


def house_zone():
    """The house's own time zone: its days are counted there."""
    return ical.named_zone(str(ask("GET", "config").get("time_zone") or "")) or dt.datetime.now().astimezone().tzinfo


def count_days():
    """Counts the days that are over and weren't yet."""
    zone = house_zone()
    today = dt.datetime.now(zone).date()
    with _kept as db:
        done = {d for d, in db.execute("SELECT day FROM counted")}
    todo = [d for d in (today - dt.timedelta(days=n) for n in range(BACK, 0, -1)) if d.isoformat() not in done]
    found = devices() if todo else {}
    for day in todo:
        did = ask_day(day, zone, found) if found else {}
        with _kept as db:
            db.executemany("INSERT OR REPLACE INTO did VALUES (?,?,?,?,?,?)", [(day.isoformat(), e, *found[e], *n) for e, n in did.items()])
            db.execute("INSERT OR IGNORE INTO counted VALUES (?)", (day.isoformat(),))


def forget():
    with _kept as db:
        db.executescript("DELETE FROM did; DELETE FROM counted;")


def house_keeper():
    said = ""
    while True:
        try:
            if metrics.on("home") and all(hass()):
                count_days()
            said = ""
        except (LookupError, OSError, ValueError, TypeError, sqlite3.Error) as e:  # away: the next look counts it
            if type(e).__name__ != said:
                said = type(e).__name__
                print(f"house days: {said}", file=sys.stderr, flush=True)
        time.sleep(EVERY)


# ------------------------------------------------------------ looking back

def did(first, last):
    """[{day, id, name, kind, times, seconds}] of these days, today's too.
    LookupError when there's no Home Assistant and nothing was ever kept."""
    with _kept as db:
        rows = db.execute("SELECT day, entity, name, kind, times, seconds FROM did WHERE day BETWEEN ? AND ? ORDER BY day", (first, last)).fetchall()
    if all(hass()):
        try:
            zone = house_zone()
            today = dt.datetime.now(zone).date()
            if first <= today.isoformat() <= last:
                found = devices()
                rows += [(today.isoformat(), e, *found[e], *n) for e, n in (ask_day(today, zone, found) if found else {}).items()]
        except (urllib.error.URLError, OSError):
            if not rows:
                raise
    elif not rows:
        raise LookupError("not set up")
    return [dict(zip(("day", "id", "name", "kind", "times", "seconds"), r)) for r in rows]


def by_device(rows):
    found = {}
    for r in rows:
        one = found.setdefault(r["id"], {"id": r["id"], "times": 0, "seconds": 0})
        one.update(name=r["name"], kind=r["kind"], times=one["times"] + r["times"], seconds=one["seconds"] + r["seconds"])
    return sorted(found.values(), key=lambda d: (-d["times"], -d["seconds"]))


def days(first, last, viewer):
    """What went on or was opened, the most often first. What was only left
    on all along isn't something that happened."""
    found = [d for d in by_device(did(first, last)) if d["times"]]
    return {"items": found[:12], "times": sum(d["times"] for d in found)}


def year(first, last, viewer):
    rows = did(first, last)
    on = defaultdict(int)
    for r in rows:
        on[r["day"]] += r["times"]
    if not sum(on.values()):
        return None
    found, by_month = by_device(rows), defaultdict(list)
    for r in rows:
        by_month[int(r["day"][5:7])].append(r)
    of = lambda *kinds: [d for d in found if d["kind"] in kinds and d["times"]]
    lights = of("light")
    return {"times": sum(on.values()), "since": min(on), "busiest": list(max(on.items(), key=lambda x: x[1])), "top": [d for d in found if d["times"]][:TOP],
            "light": max(lights, key=lambda d: d["seconds"], default=None), "lights": {"times": sum(d["times"] for d in lights), "seconds": sum(d["seconds"] for d in lights)},
            "doors": of("door")[:3], "opened": sum(d["times"] for d in of("door", "window")), "months": [sum(r["times"] for r in by_month[m]) for m in range(1, 13)],
            "eras": {m: {"times": sum(r["times"] for r in x), "top": by_device(x)[0]["name"]} for m, x in by_month.items() if any(r["times"] for r in x)}}
