"""Your Time: how long each app is in front of you, hour by hour, and what
you listen to and watch. The page counts and tells this every minute; it's
kept in data/time.db, on this machine alone, until you clear it. Limits for
an app and the rest of its settings are in settings.json, under "time"."""
import datetime as dt
import re
import sqlite3
import threading
from collections import defaultdict

from core.config import DATA
from core.settings import load_settings, save_settings
from features import metrics

DB = DATA / "time.db"
APP = re.compile(r"[a-z0-9:_.-]{1,80}")
KINDS = ("song", "station", "podcast", "book", "video", "channel")
DEVICES = ("phone", "tablet", "computer", "tv", "car")
METRIC = {"song": "music", "channel": "tv"}  # the switch each kind of play goes by (metrics.py), heard for the rest
LIMIT_MIN, LIMIT_MAX = 5, 24 * 60
_lock = threading.Lock()


def database():
    fresh = not DB.exists()
    db = sqlite3.connect(DB, timeout=10)
    if fresh:
        DB.chmod(0o600)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS spent (day TEXT, hour INTEGER, app TEXT, device TEXT, seconds INTEGER, opens INTEGER,
            PRIMARY KEY (day, hour, app, device)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS plays (at INTEGER, day TEXT, hour INTEGER, kind TEXT, item TEXT, title TEXT, by TEXT, of TEXT, seconds INTEGER,
            PRIMARY KEY (at, kind, item)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS lists (day TEXT, name TEXT, seconds INTEGER, PRIMARY KEY (day, name)) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS plays_day ON plays (day);""")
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


def prefs():
    kept = load_settings().get("time")
    kept = kept if isinstance(kept, dict) else {}
    limits = kept.get("limits") if isinstance(kept.get("limits"), dict) else {}
    return {"on": kept.get("on") is not False, "limits": {a: m for a, m in limits.items() if isinstance(m, int)}}


def day_of(value):
    try:
        return dt.date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        raise ValueError("a day") from None


def whole(value, most):
    return max(0, min(int(value), most)) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def kinds_on():
    return [k for k in KINDS if metrics.on(METRIC.get(k, "heard"))]


def told(beat):
    """What a page counted since it last told: {day, hour, device, apps:
    {app: [seconds, times opened]}, plays: [{at, kind, item, title, by, of,
    list: the playlist it's played from, seconds}]}. Answers how long the limited ones have had today."""
    now = prefs()
    if not now["on"]:
        return {"on": False, "today": {}}
    day, hour = day_of(beat.get("day")), whole(beat.get("hour"), 23)
    if abs((dt.date.fromisoformat(day) - dt.date.today()).days) > 7:
        raise ValueError("a day about now")
    device = beat.get("device") if beat.get("device") in DEVICES else "computer"
    apps = beat.get("apps") if isinstance(beat.get("apps"), dict) else {}
    plays = beat.get("plays") if isinstance(beat.get("plays"), list) else []
    wanted = kinds_on()
    with opened() as db:
        for app, n in list(apps.items())[:60]:
            if APP.fullmatch(app) and isinstance(n, list) and len(n) == 2:
                db.execute("INSERT INTO spent VALUES (?,?,?,?,?,?) ON CONFLICT DO UPDATE SET seconds = min(3600, seconds + excluded.seconds), opens = opens + excluded.opens",
                           (day, hour, app, device, whole(n[0], 3600), whole(n[1], 500)))
        for p in plays[:40]:
            if not isinstance(p, dict) or p.get("kind") not in wanted or not whole(p.get("seconds"), 86400):
                continue
            text = [str(p.get(k) or "")[:300] for k in ("item", "title", "by", "of")]
            db.execute("INSERT INTO plays VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET seconds = seconds + excluded.seconds",
                       (whole(p.get("at"), 2 ** 40), day, hour, p["kind"], *text, whole(p["seconds"], 86400)))
            if p["kind"] == "song" and isinstance(p.get("list"), str) and p["list"]:
                db.execute("INSERT INTO lists VALUES (?,?,?) ON CONFLICT DO UPDATE SET seconds = seconds + excluded.seconds", (day, p["list"][:300], whole(p["seconds"], 86400)))
        today = dict(db.execute("SELECT app, sum(seconds) FROM spent WHERE day = ? GROUP BY app", (day,)))
    return {"on": True, "today": {a: today.get(a, 0) for a in now["limits"]}, "limits": now["limits"]}


def spent(start, end, by="day"):
    """Each app's seconds and times opened, by day (or month) and hour, all devices together."""
    metrics.need("time")
    with opened() as db:
        rows = db.execute("SELECT substr(day, 1, ?) AS part, hour, app, sum(seconds), sum(opens) FROM spent WHERE day BETWEEN ? AND ? GROUP BY part, hour, app", (7 if by == "month" else 10, day_of(start), day_of(end))).fetchall()
        first = db.execute("SELECT min(day) FROM spent").fetchone()[0]
    return {"rows": rows, "since": first}


def played(start, end):
    """What you listened to and watched, each for at least half a minute."""
    wanted = kinds_on()
    with opened() as db:
        rows = db.execute("SELECT at, day, hour, kind, item, title, by, of, seconds FROM plays WHERE day BETWEEN ? AND ? AND seconds >= 30 ORDER BY at", (day_of(start), day_of(end))).fetchall()
    return [dict(zip(("at", "day", "hour", "kind", "item", "title", "by", "of", "seconds"), r)) for r in rows if r[3] in wanted]


def listed(start, end):
    """The seconds you played from each playlist."""
    with opened() as db:
        return dict(db.execute("SELECT name, sum(seconds) FROM lists WHERE day BETWEEN ? AND ? GROUP BY name", (day_of(start), day_of(end))))


def advice(today):
    """What stands out in the last seven days, each with one thing to do
    about it: {app, kind, minutes…}, at most three."""
    today = dt.date.fromisoformat(day_of(today))
    ago = lambda n: (today - dt.timedelta(days=n)).isoformat()
    got = spent(ago(27), ago(0))
    week, before, late, opens, weeks_ago = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(int), {}
    for day, hour, app, seconds, times in got["rows"]:
        weeks_ago[app] = max(weeks_ago.get(app, ""), day)
        if day > ago(7):
            week[app] += seconds
            opens[app] += times
            if hour >= 23 or hour < 5:
                late[app] += seconds
        elif day > ago(14):
            before[app] += seconds
    limited, found = prefs()["limits"], []
    for app, s in sorted(late.items(), key=lambda x: -x[1]):
        if s >= 2 * 3600 and app not in limited:
            found.append({"kind": "late", "app": app, "minutes": s // 60})
            break
    for app, s in sorted(week.items(), key=lambda x: before[x[0]] - x[1]):
        if got["since"] <= ago(13) and s >= 2 * 3600 and s >= 1.5 * before[app] and app not in limited and app not in {f["app"] for f in found}:
            found.append({"kind": "more", "app": app, "minutes": s // 60, "before": before[app] // 60})
            break
    for app, n in sorted(opens.items(), key=lambda x: -x[1]):
        if n >= 70 and week[app] / n < 60:
            found.append({"kind": "glances", "app": app, "times": round(n / 7), "seconds": week[app] // n})
            break
    return found[:3]


def change(body):
    """{on: yes or no}, or {app, minutes: its limit a day (0: none)}."""
    now = prefs()
    if "on" in body:
        now["on"] = body["on"] is True
    if "app" in body:
        app, minutes = body.get("app"), body.get("minutes")
        if not isinstance(app, str) or not APP.fullmatch(app) or not isinstance(minutes, int) or isinstance(minutes, bool) or (minutes and not LIMIT_MIN <= minutes <= LIMIT_MAX):
            raise ValueError(f"an app and {LIMIT_MIN} minutes or more")
        now["limits"].pop(app, None)
        if minutes:
            now["limits"][app] = minutes
    save_settings({"time": now})
    return now


def forget(metric=None):
    """All of it, or what one metric has here."""
    with opened() as db:
        if metric in (None, "time"):
            db.execute("DELETE FROM spent")
        if metric in (None, "music"):
            db.execute("DELETE FROM lists")
        db.executemany("DELETE FROM plays WHERE kind = ?", [(k,) for k in KINDS if metric in (None, METRIC.get(k, "heard"))])
        db.commit()
        db.execute("VACUUM")
