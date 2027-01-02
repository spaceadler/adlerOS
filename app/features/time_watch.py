"""What the time part does by itself, later: tick a task off once its issue is
closed or its book is finished, remind you of one at a place, and turn things
off at home while you're on a trip. Each line here was asked for by you, for
that one thing (data/later.db, readable only by you). It happens once: a line is
taken before anything is done, so a restart in the middle can't do it twice.
The window Automations lists them, with a switch each, and its one switch for
everything holds these too.

A kind is one way to wait (time_tasks.py, time_away.py):
    look(lines)  gives {id: why} of the ones whose time has come, or
                 {id: None} of the ones that are gone for good
    act(line, why)  does it, and gives what it did in words
    again        True when doing it twice changes nothing, so it's tried again
                 after an app was away"""
import json
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Callable

from core.config import DATA
from core.kept import Kept
from features import automations_store
from register import AWAY

MOST, KEPT, TICK = 300, 60 * 86400, 20  # lines; seconds one that's done stays listed; between two looks at the time
STATES = ("waiting", "doing", "away", "done", "failed", "unclear")
_db = Kept(DATA / "later.db", """
CREATE TABLE IF NOT EXISTS watches (id TEXT PRIMARY KEY, kind TEXT NOT NULL, key TEXT NOT NULL, about TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, state TEXT NOT NULL DEFAULT 'waiting',
    since REAL NOT NULL, ended REAL, said TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS watches_key ON watches (kind, key);
CREATE TABLE IF NOT EXISTS rings (day TEXT NOT NULL, alarm TEXT NOT NULL, minute INTEGER NOT NULL, PRIMARY KEY (day, alarm)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS plans (alarm TEXT NOT NULL, day TEXT NOT NULL, plan TEXT NOT NULL, PRIMARY KEY (alarm, day)) WITHOUT ROWID;
""")
COLUMNS = ("id", "kind", "key", "about", "enabled", "state", "since", "ended", "said")


@dataclass(frozen=True)
class Kind:
    every: int          # seconds between two looks
    look: Callable
    act: Callable
    says: Callable      # a line in words, for the list
    again: bool = False
    private: bool = False  # when it happened isn't written down


KINDS = {}
_away = {}              # a kind -> why its app couldn't be asked, for the list
_looked, _busy = {}, {}


def opened():
    return _db


def read(row):
    w = dict(zip(COLUMNS, row))
    return {**w, "about": json.loads(w["about"]), "on": bool(w.pop("enabled"))}


def rows(sql="", *args):
    with _db as db:
        return [read(r) for r in db.execute(f"SELECT {', '.join(COLUMNS)} FROM watches {sql}", args)]


def one(which):
    got = rows("WHERE id = ?", str(which))
    if not got:
        raise LookupError("That isn't there any more.")
    return got[0]


def of(kind, key):
    """The line for this one thing, or None."""
    return next(iter(rows("WHERE kind = ? AND key = ?", kind, str(key))), None)


def put(kind, key, about):
    """Waits for this from now. One thing has one line: asked again, it starts over."""
    with _db as db:
        if db.execute("SELECT count(*) FROM watches WHERE enabled AND state = 'waiting'").fetchone()[0] >= MOST:
            raise ValueError(f"There are {MOST} of these already.")
        db.execute("DELETE FROM watches WHERE kind = ? AND key = ?", (kind, str(key)))
        which = secrets.token_hex(6)
        db.execute("INSERT INTO watches (id, kind, key, about, since) VALUES (?, ?, ?, ?, ?)", (which, kind, str(key), json.dumps(about, ensure_ascii=False), time.time()))
    return one(which)


def turn(which, on):
    """Off is off at once. On is from now."""
    with _db as db:
        if not db.execute("UPDATE watches SET enabled = ?" + (", since = ?" if on else "") + " WHERE id = ?", (int(on), *([time.time()] if on else []), str(which))).rowcount:
            raise LookupError("That isn't there any more.")


def remove(which):
    with _db as db:
        if not db.execute("DELETE FROM watches WHERE id = ?", (str(which),)).rowcount:
            raise LookupError("That isn't there any more.")


def move(which, was, state, said="", private=False):
    """From one state to the next, or False when it isn't in the first one (or
    is off) any more. This is what makes it happen once."""
    with _db as db:
        return db.execute("UPDATE watches SET state = ?, said = ?, ended = ? WHERE id = ? AND state = ? AND (enabled OR ? != 'waiting')",
                          (state, said[:500], None if private or state in ("waiting", "doing") else time.time(), str(which), was, was)).rowcount == 1


def note(which, about):
    with _db as db:
        db.execute("UPDATE watches SET about = ? WHERE id = ?", (json.dumps(about, ensure_ascii=False), str(which)))


# ----------------------------------------------------------------- the page

def listed():
    """All of it, the ones still waiting first."""
    with _db as db:
        db.execute("DELETE FROM watches WHERE coalesce(ended, since) < ? AND state IN ('done', 'failed', 'unclear')", (time.time() - KEPT,))
    found = [w for w in rows("ORDER BY since DESC") if w["kind"] in KINDS]
    for w in found:
        w["words"] = KINDS[w["kind"]].says(w)
        w["problem"] = _away.get(w["kind"], "") if w["on"] and w["state"] == "waiting" else ""
    return {"items": sorted(found, key=lambda w: w["state"] not in ("waiting", "away")), "all": automations_store.switch()["on"]}


# ----------------------------------------------------------------- the looking

def once(name):
    """One look for one kind."""
    kind, waiting = KINDS[name], rows("WHERE kind = ? AND enabled AND state IN ('waiting', 'away')", name)
    if not waiting:
        _away.pop(name, None)
        return
    try:
        due = kind.look(waiting)
        _away.pop(name, None)
    except (*AWAY, sqlite3.Error) as e:
        _away[name] = "Not set up at the moment." if type(e) is LookupError else "It didn't answer the last time. It's asked again."
        return
    for w in waiting:
        if w["id"] not in due:
            continue
        why, was = due[w["id"]], w["state"]
        if why is None:  # what it was about is gone
            try:
                remove(w["id"])
            except LookupError:
                pass
            continue
        if not automations_store.switch()["on"] or not move(w["id"], was, "doing"):
            continue
        try:
            said = kind.act(w, why)
        except Exception as e:  # an app, or a mistake here
            tell = str(e.args[0])[:200] if type(e) in (ValueError, LookupError) and e.args else "It didn't answer."
            if kind.again and isinstance(e, AWAY):
                move(w["id"], "doing", was)
                _away[name] = "It didn't answer the last time. It's asked again."
            else:
                move(w["id"], "doing", "failed", tell, kind.private)
            continue
        state, said = said if isinstance(said, tuple) else ("done", said)
        move(w["id"], "doing", state, said, kind.private)


def tidy():
    """After a start: what was in the middle of something when adlerOS stopped.
    What can be done twice waits again, the rest is left as it is and says so."""
    for w in rows("WHERE state = 'doing'"):
        if w["kind"] in KINDS and KINDS[w["kind"]].again:
            move(w["id"], "doing", "waiting")
        else:
            move(w["id"], "doing", "unclear", "adlerOS stopped in the middle of it. It isn't done again by itself, so look whether it happened.", w["kind"] in KINDS and KINDS[w["kind"]].private)


def look(now=None):
    """Every kind whose turn it is, each in a thread of its own, so a slow app
    holds up nothing but itself."""
    now = time.monotonic() if now is None else now
    if not automations_store.switch()["on"]:
        return
    for name, kind in KINDS.items():
        if now - _looked.get(name, -1e9) < kind.every or name in _busy and _busy[name].is_alive():
            continue
        _looked[name] = now
        _busy[name] = threading.Thread(target=once, args=(name,), name=f"time-{name}", daemon=True)
        _busy[name].start()


def start_time(*also):
    """also: functions looked into each time as well (the alarm's evening word)."""
    def watch():
        tidy()
        said = ""
        while True:
            for step in (look, *also):
                try:
                    step()
                except Exception as e:  # one bad look mustn't stop the others
                    if type(e).__name__ != said:
                        said = type(e).__name__
                        print(f"time: {step.__name__}: {said}", flush=True)
            time.sleep(TICK)
    threading.Thread(target=watch, name="time", daemon=True).start()
