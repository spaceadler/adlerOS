"""How many torrents came in, and how many files Syncthing changed on this
machine, by the day, for Overview and Wrapped. qBittorrent forgets a torrent
that's taken out and Syncthing remembers only its latest changes, so both are
looked at every few minutes and counted in data/counts.db, on this machine
alone. Neither a torrent's name nor a file's is kept: of a torrent when it was done and how big it is, of
a change only its day, its folder and its device."""
import datetime as dt
import sqlite3
import sys
import time
import urllib.error
from collections import Counter

import ical
from core.config import DATA
from core.kept import Kept
from core.settings import install_setting, load_settings
from features import metrics, syncthing, torrents

EVERY = 300
CHANGES = 1000  # what Syncthing remembers
_kept = Kept(DATA / "counts.db", """
    CREATE TABLE IF NOT EXISTS torrents (id TEXT PRIMARY KEY, done INTEGER, size INTEGER, up INTEGER) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS synced (day TEXT, folder TEXT, device TEXT, changed INTEGER, deleted INTEGER, PRIMARY KEY (day, folder, device)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS seen (what TEXT PRIMARY KEY, start TEXT, last INTEGER, at REAL) WITHOUT ROWID;""")


def count_torrents():
    """Every torrent that's done and was downloaded here, once. One added with
    its files already there wasn't."""
    rows = []
    for its_id, t in (torrents.everything().get("torrents") or {}).items():
        done, got = t.get("completion_on") or 0, t.get("downloaded") or 0
        if (t.get("progress") or 0) >= 1 and got > 0 and 0 < done < time.time() + 86400:
            rows.append((its_id, done, max(0, t.get("size") or 0), max(0, t.get("uploaded") or 0)))
    if rows:
        with _kept as db:
            db.executemany("INSERT INTO torrents VALUES (?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET size = excluded.size, up = MAX(up, excluded.up)", rows)


def count_synced():
    """The changes since the last look. Syncthing counts them from 1 again
    each time it starts, so then it goes by when they were."""
    zone = ical.named_zone(str(load_settings().get("tz") or "")) or ical.named_zone(install_setting("TZ")) or None
    start = str(syncthing.asked("system/status").get("startTime") or "")
    got = syncthing.asked("events/disk", {"limit": CHANGES, "timeout": 0}) or []
    names = {}
    with _kept as db:
        was = db.execute("SELECT start, last, at FROM seen WHERE what = 'synced'").fetchone() or ("", 0, 0.0)
        last, at, count = was[1] if was[0] == start else 0, was[2], Counter()
        for e in got:
            d, when = e.get("data") or {}, dt.datetime.fromisoformat(e["time"])
            if (e["id"] <= was[1] if was[0] == start else when.timestamp() <= was[2]) or d.get("type") == "dir":
                continue
            names[d.get("folder")] = d.get("label") or d.get("folder") or ""
            count[when.astimezone(zone).date().isoformat(), names[d.get("folder")], d.get("modifiedBy") or "", d.get("action") == "deleted"] += 1
        for e in got:
            last, at = max(last, e["id"]), max(at, dt.datetime.fromisoformat(e["time"]).timestamp())
        for (day, folder, device, gone), n in count.items():
            db.execute("INSERT INTO synced VALUES (?, ?, ?, ?, ?) ON CONFLICT (day, folder, device) DO UPDATE SET changed = changed + excluded.changed, deleted = deleted + excluded.deleted", (day, folder, device, 0 if gone else n, n if gone else 0))
        db.execute("INSERT OR REPLACE INTO seen VALUES ('synced', ?, ?, ?)", (start, last, at))


COUNTED = {"torrents": count_torrents, "synced": count_synced}
AWAY = (LookupError, OSError, ValueError, KeyError, TypeError, AttributeError)


def count_all(which=tuple(COUNTED)):
    """Looks at each; {what: why not} of those that didn't answer."""
    wrong = {}
    for name in which:
        if not metrics.on(name):
            continue
        try:
            COUNTED[name]()
        except (*AWAY, sqlite3.Error) as e:
            wrong[name] = e
    return wrong


def forget(which):
    """All of one. Syncthing's latest changes count again from the first it still has."""
    with _kept as db:
        db.execute(f"DELETE FROM {which}")
        db.execute("DELETE FROM seen WHERE what = ?", (which,))


def counts_keeper():
    said = {}
    while True:
        for name, e in (wrong := count_all()).items():
            if not isinstance(e, LookupError) and said.get(name) != type(e).__name__:
                print(f"counts of {name}: {type(e).__name__}", file=sys.stderr, flush=True)
        said = {name: type(e).__name__ for name, e in wrong.items()}
        time.sleep(EVERY)


def rows(which, sql, args):
    """What's kept, with what's new. The app away or taken off again still
    has what was counted; with nothing ever counted, it says why."""
    wrong = count_all((which,)).get(which)
    with _kept as db:
        if wrong and not db.execute(f"SELECT 1 FROM {which} LIMIT 1").fetchone():
            raise wrong
        return db.execute(sql, args).fetchall()


# ------------------------------------------------------------ Torrents

def came(first, last, viewer):
    """[(day, size, shared)] of the torrents that were done in these days."""
    a = dt.datetime.combine(dt.date.fromisoformat(first), dt.time(), viewer).timestamp()
    b = dt.datetime.combine(dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.time(), viewer).timestamp()
    return [(dt.datetime.fromtimestamp(done, viewer), size, up) for done, size, up in rows("torrents", "SELECT done, size, up FROM torrents WHERE done >= ? AND done < ? ORDER BY done", (a, b))]


def torrent_days(first, last, viewer):
    found = came(first, last, viewer)
    return {"total": len(found), "size": sum(s for _, s, _ in found), "up": sum(u for _, _, u in found), "biggest": max((s for _, s, _ in found), default=0)}


def torrent_year(first, last, viewer):
    found = came(first, last, viewer)
    if not found:
        return None
    on, months, sizes = Counter(t.date().isoformat() for t, _, _ in found), Counter(t.month for t, _, _ in found), Counter()
    for t, size, _ in found:
        sizes[t.month] += size
    return {**torrent_days(first, last, viewer), "months": [months[m] for m in range(1, 13)], "busiest": list(on.most_common(1)[0]), "eras": {m: {"total": n, "size": sizes[m]} for m, n in months.items()}}


# ---------------------------------------------------------------- Sync

def called():
    """{the start of a device's ID: its name}, this one's too."""
    try:
        return syncthing.called(syncthing.asked("config/devices"))
    except AWAY:
        return {}


def synced(first, last):
    """{changed, deleted, folders, devices} between two days."""
    folders, devices, days, changed, deleted, names = Counter(), Counter(), Counter(), 0, 0, called()
    for day, folder, device, n, gone in rows("synced", "SELECT * FROM synced WHERE day BETWEEN ? AND ?", (first, last)):
        folders[folder] += n + gone
        devices[names.get(device) or "Another device"] += n + gone
        days[day] += n + gone
        changed, deleted = changed + n, deleted + gone
    return {"total": changed + deleted, "changed": changed, "deleted": deleted, "folders": folders.most_common(5), "devices": devices.most_common(5)}, days


def sync_days(first, last, viewer):
    return synced(first, last)[0]


def sync_year(first, last, viewer):
    got, days = synced(first, last)
    if not got["total"]:
        return None
    months = Counter()
    for day, n in days.items():
        months[int(day[5:7])] += n
    return {**got, "since": min(days), "months": [months[m] for m in range(1, 13)], "busiest": list(days.most_common(1)[0]), "eras": {m: {"total": n} for m, n in months.items()}}
