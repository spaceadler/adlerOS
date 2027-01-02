"""What Suggestions keeps (data/suggestions.db, readable only by you): which
ones you said no to, which kinds are off, and on which days one was shown.
Each is a kind and a key, never a name or a reason."""
import datetime as dt
import time

from core.config import DATA
from core.kept import Kept

PERSON = "person"  # the kind a person is kept under who's never to be suggested
REST = 30          # days
MOST = 5000

_db = Kept(DATA / "suggestions.db", """
CREATE TABLE IF NOT EXISTS no (kind TEXT NOT NULL, key TEXT NOT NULL, at REAL NOT NULL, PRIMARY KEY (kind, key)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS off (kind TEXT PRIMARY KEY) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS shown (kind TEXT NOT NULL, key TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (kind, key, day)) WITHOUT ROWID;
""")


def noes():
    """{(kind, key): when}, the newest first."""
    with _db as db:
        return {(kind, key): at for kind, key, at in db.execute("SELECT kind, key, at FROM no ORDER BY at DESC")}


def no(kind, key):
    with _db as db:
        if db.execute("SELECT count(*) FROM no").fetchone()[0] >= MOST:
            raise ValueError(f"You said no to {MOST} already. Bring some back first.")
        db.execute("INSERT INTO no VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET at = excluded.at", (kind, key, time.time()))


def back(kind, key):
    """Takes a no back. It may be shown again from now, too."""
    with _db as db:
        db.execute("DELETE FROM no WHERE kind = ? AND key = ?", (kind, key))
        db.execute("DELETE FROM shown WHERE kind = ? AND key = ?", (kind, key))


def off():
    with _db as db:
        return {kind for kind, in db.execute("SELECT kind FROM off")}


def turn(kind, on):
    with _db as db:
        db.execute("DELETE FROM off WHERE kind = ?" if on else "INSERT OR IGNORE INTO off VALUES (?)", (kind,))


def was_shown(kind):
    with _db as db:
        return db.execute("SELECT 1 FROM shown WHERE kind = ? LIMIT 1", (kind,)).fetchone() is not None


def forget(kind):
    """The days one was shown. What you said no to stays said."""
    with _db as db:
        db.execute("DELETE FROM shown WHERE kind = ?", (kind,))


def shown(today):
    """{(kind, key): on how many days before today}. One that rested for long
    enough begins again."""
    with _db as db:
        db.execute("DELETE FROM shown WHERE (kind, key) IN (SELECT kind, key FROM shown GROUP BY kind, key HAVING max(day) < ?)", ((today - dt.timedelta(days=REST)).isoformat(),))
        return {(kind, key): n for kind, key, n in db.execute("SELECT kind, key, count(*) FROM shown WHERE day < ? GROUP BY kind, key", (today.isoformat(),))}


def show(ones, today):
    """ones: [(kind, key)]."""
    with _db as db:
        db.executemany("INSERT OR IGNORE INTO shown VALUES (?, ?, ?)", [(*one, today.isoformat()) for one in ones])
