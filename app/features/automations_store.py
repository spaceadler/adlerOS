"""What automations keep (data/automations.db, readable only by you): each
one, what it ran with how that ended, what it had already, and what it made.
Lines of the history go after 90 days, which is this file's own cleaning:
nothing of an app's is ever touched from here."""
import json
import time

from core.config import DATA
from core.kept import Kept
from features.automations_tools import number

MOST = 100  # automations
KEPT = 90 * 86400
SEEN = 30 * 86400  # what one had already is asked about for an hour at most
MADE = 50_000
AN_HOUR, ALL_AN_HOUR, IN_A_ROW = 20, 60, 5

_db = Kept(DATA / "automations.db", """
CREATE TABLE IF NOT EXISTS automations (id TEXT PRIMARY KEY, name TEXT NOT NULL, enabled INTEGER NOT NULL, begins TEXT NOT NULL, ifs TEXT NOT NULL, does TEXT NOT NULL, yes TEXT NOT NULL,
    since REAL NOT NULL, made REAL NOT NULL, version INTEGER NOT NULL DEFAULT 1, failed INTEGER NOT NULL DEFAULT 0, why TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY AUTOINCREMENT, automation TEXT NOT NULL, name TEXT NOT NULL, at REAL NOT NULL, because TEXT NOT NULL, chain TEXT NOT NULL,
    state TEXT NOT NULL, said TEXT NOT NULL DEFAULT '', did TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS runs_at ON runs (at);
CREATE TABLE IF NOT EXISTS seen (automation TEXT NOT NULL, happened TEXT NOT NULL, at REAL NOT NULL, PRIMARY KEY (automation, happened)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS made (kind TEXT NOT NULL, key TEXT NOT NULL, chain TEXT NOT NULL, begins REAL NOT NULL, until REAL);
CREATE INDEX IF NOT EXISTS made_key ON made (kind, key);
CREATE TABLE IF NOT EXISTS said (name TEXT PRIMARY KEY, value TEXT NOT NULL);
""")
COLUMNS = ("id", "name", "enabled", "begins", "ifs", "does", "yes", "since", "made", "version", "failed", "why")
RUN = ("id", "automation", "name", "at", "because", "chain", "state", "said", "did")
COUNTS = "state NOT IN ('skipped', 'stopped')"  # a run, for the limits


class TooMany(ValueError):
    pass


def read(row):
    a = dict(zip(COLUMNS, row))
    return {"id": a["id"], "name": a["name"], "on": bool(a["enabled"]), "when": json.loads(a["begins"]), "if": json.loads(a["ifs"]), "do": json.loads(a["does"]), "yes": json.loads(a["yes"]),
            **{k: a[k] for k in ("since", "made", "version", "failed", "why")}}


def every():
    with _db as db:
        return [read(r) for r in db.execute(f"SELECT {', '.join(COLUMNS)} FROM automations ORDER BY made, id")]


def one(which):
    with _db as db:
        row = db.execute(f"SELECT {', '.join(COLUMNS)} FROM automations WHERE id = ?", (str(which),)).fetchone()
    if not row:
        raise LookupError("That automation isn't there any more.")
    return read(row)


def keep(a, which=None):
    """A new one, or which one changed. It begins from now."""
    now, text = time.time(), lambda v: json.dumps(v, ensure_ascii=False)
    given = (a["name"], a["on"], text(a["when"]), text(a["if"]), text(a["do"]), text(a["yes"]), now)
    with _db as db:
        if which:
            if not db.execute("UPDATE automations SET name = ?, enabled = ?, begins = ?, ifs = ?, does = ?, yes = ?, since = ?, version = version + 1, failed = 0, why = '' WHERE id = ?", (*given, str(which))).rowcount:
                raise LookupError("That automation isn't there any more.")
            return str(which)
        if db.execute("SELECT count(*) FROM automations").fetchone()[0] >= MOST:
            raise ValueError(f"There are {MOST} automations already.")
        which = number()
        db.execute("INSERT INTO automations (id, name, enabled, begins, ifs, does, yes, since, made) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (which, *given, now))
        return which


def turn(which, on, why=""):
    """On is always from now. why: when it's the engine that turned it off."""
    with _db as db:
        if not db.execute("UPDATE automations SET enabled = ?, why = ?, version = version + 1" + (", failed = 0, since = ?" if on else "") + " WHERE id = ?", (on, why, *([time.time()] if on else []), str(which))).rowcount:
            raise LookupError("That automation isn't there any more.")


def remove(which):
    with _db as db:
        if not db.execute("DELETE FROM automations WHERE id = ?", (str(which),)).rowcount:
            raise LookupError("That automation isn't there any more.")
        db.execute("DELETE FROM seen WHERE automation = ?", (str(which),))


# ------------------------------------------------------- the one switch, and when it looked

def say(name, default=None):
    with _db as db:
        row = db.execute("SELECT value FROM said WHERE name = ?", (name,)).fetchone()
    return json.loads(row[0]) if row else default


def put(name, value):
    with _db as db:
        db.execute("INSERT OR REPLACE INTO said VALUES (?, ?)", (name, json.dumps(value)))


def switch():
    """{on, since, why}: the one for all of them."""
    return {"on": True, "since": 0, "why": "", **say("switch", {})}


def turn_all(on, why=""):
    put("switch", {"on": on, "since": time.time() if on else switch()["since"], "why": why})


# ----------------------------------------------------------------- running

def claim(which, happened):
    """Whether one hasn't had this yet. From now on it has, whatever comes
    after: a crash in the middle can't bring it twice."""
    with _db as db:
        return db.execute("INSERT OR IGNORE INTO seen VALUES (?, ?, ?)", (which, happened, time.time())).rowcount == 1


def wait(times, most, now):
    """In how many minutes there's room for another, 0 when there is."""
    return max(1, int(times[-most] + 3600 - now + 59) // 60) if len(times) >= most else 0


def full(which=None):
    """In how many minutes this one, or all of them, may run again. 0: now."""
    now = time.time()
    with _db as db:
        return _full(db, which, now)


def _full(db, which, now):
    of_it = " AND automation = ?" if which else ""
    return wait([r[0] for r in db.execute(f"SELECT at FROM runs WHERE at > ? AND {COUNTS}{of_it} ORDER BY at", (now - 3600, *([which] if which else [])))], AN_HOUR if which else ALL_AN_HOUR, now)


def begin(a, because, chain):
    """A line for a run that's about to begin. Counting and writing are one
    step. TooMany: (which limit, 'one' or 'all')."""
    now = time.time()
    with _db as db:
        for limit, which in (("one", a["id"]), ("all", None)):
            if _full(db, which, now):
                raise TooMany(limit)
        return line(db, a, because, chain, "running", now)


def line(db, a, because, chain, state, now, said=""):
    db.execute("DELETE FROM runs WHERE at < ?", (now - KEPT,))
    db.execute("DELETE FROM seen WHERE at < ?", (now - SEEN,))
    return db.execute("INSERT INTO runs (automation, name, at, because, chain, state, said) VALUES (?, ?, ?, ?, ?, ?, ?)", (a["id"], a["name"], now, because[:500], json.dumps(chain), state, said[:500])).lastrowid


def note(a, because, state, said):
    """Something that isn't a run: why one didn't, or stopped."""
    with _db as db:
        line(db, a, because, [], state, time.time(), said)


def did(run, all_of_it):
    with _db as db:
        db.execute("UPDATE runs SET did = ? WHERE id = ?", (json.dumps(all_of_it, ensure_ascii=False, default=str), run))


def ended(run, a, state, said=""):
    """How a run ended, and how often this one failed in a row by now."""
    with _db as db:
        db.execute("UPDATE runs SET state = ?, said = ? WHERE id = ?", (state, said[:500], run))
        db.execute("UPDATE automations SET failed = " + ("0" if state == "done" else "failed + 1") + " WHERE id = ?", (a["id"],))
        row = db.execute("SELECT failed FROM automations WHERE id = ?", (a["id"],)).fetchone()
    return row[0] if row else 0


def cut_off():
    """At the start: the runs that were in the middle when adlerOS stopped."""
    with _db as db:
        rows = db.execute(f"SELECT {', '.join(RUN)} FROM runs WHERE state = 'running'").fetchall()
        db.execute("UPDATE runs SET state = 'unclear', said = 'adlerOS stopped in the middle of it.' WHERE state = 'running'")
    return [a_run(r) for r in rows]


def a_run(row):
    r = dict(zip(RUN, row))
    return {**r, "chain": json.loads(r["chain"]), "did": json.loads(r["did"])}


def run_of(which):
    with _db as db:
        row = db.execute(f"SELECT {', '.join(RUN)} FROM runs WHERE id = ?", (which,)).fetchone() if type(which) is int else None
    if not row:
        raise LookupError("That isn't in the history any more.")
    return a_run(row)


def history(which=None, before=None, most=100):
    """The newest first."""
    where, given = ["at > ?"], [time.time() - KEPT]
    for column, value, how in (("automation", which, "="), ("id", before, "<")):
        if value:
            where.append(f"{column} {how} ?")
            given.append(value)
    with _db as db:
        return [a_run(r) for r in db.execute(f"SELECT {', '.join(RUN)} FROM runs WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT ?", (*given, most))]


def last_runs():
    """{automation: its last run}."""
    with _db as db:
        return {r[1]: a_run(r) for r in db.execute(f"SELECT {', '.join(RUN)} FROM runs WHERE id IN (SELECT max(id) FROM runs GROUP BY automation)")}


# ----------------------------------------------------------- what they made

def mark(left, chain):
    """left: as leaves() in automations_tools.py gives it. chain: the
    automations that led to it, the last one too."""
    with _db as db:
        db.executemany("INSERT INTO made VALUES (?, ?, ?, ?, ?)", [(kind, key, json.dumps(chain), begins, until) for kind, key, begins, until in left])
        db.execute("DELETE FROM made WHERE until < ? OR rowid <= (SELECT max(rowid) FROM made) - ?", (time.time() - 86400 * 8, MADE))


def made_keys(kind):
    """The keys of all of a kind that automations made or changed."""
    with _db as db:
        return {r[0] for r in db.execute("SELECT DISTINCT key FROM made WHERE kind = ? AND until IS NULL", (kind,))}


def chain_of(app, happened):
    """The automations whose doing this is, [] when it's nobody's."""
    t, found = happened.thing, []
    kind, key = (t.kind, t.key.partition("|")[2] if t.kind == "mail" else t.key) if t else ("", "")
    with _db as db:
        rows = db.execute("SELECT chain FROM made WHERE ((kind = ? AND key = ?) OR (kind IN (?, '*') AND key = '*')) AND begins <= ? AND (until IS NULL OR until >= ?)", (kind, key, app, happened.at + 60, happened.at)).fetchall()
    for (chain,) in rows:
        found += [a for a in json.loads(chain) if a not in found]
    return found
