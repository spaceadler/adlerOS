"""What you write down about a call you made in Phone: kept here beside it
(data/call-notes.db), and shown on the call, on its number, and on the page of
whoever has that number. It stays when Recents is cleared. Empty removes it."""
from core.config import DATA
from core.kept import Kept
from core.util import stamp
from features import calls, people

LONGEST, MOST, SHOWN = 5000, 20000, 200
_kept = Kept(DATA / "call-notes.db", """
CREATE TABLE IF NOT EXISTS notes (at INTEGER NOT NULL, number TEXT NOT NULL, tail TEXT NOT NULL, text TEXT NOT NULL, made TEXT NOT NULL, PRIMARY KEY (at, number));
CREATE INDEX IF NOT EXISTS notes_tail ON notes (tail);
""")


def write(at, number, text):
    """at: the call's time in milliseconds, as Phone has it. Gives what was there before."""
    if isinstance(at, bool) or not isinstance(at, (int, float)) or not 0 < at < 4e12 or not isinstance(number, str) or not 0 < len(number.strip()) <= 60:
        raise ValueError("Which call?")
    if not isinstance(text, str) or len(text) > LONGEST:
        raise ValueError(f"text: up to {LONGEST} letters")
    key = int(at // 1000), number
    with _kept as db:
        was = db.execute("SELECT text FROM notes WHERE at = ? AND number = ?", key).fetchone()
        if not text.strip():
            db.execute("DELETE FROM notes WHERE at = ? AND number = ?", key)
        elif not was and db.execute("SELECT count(*) FROM notes").fetchone()[0] >= MOST:
            raise ValueError(f"There are {MOST} already.")
        else:
            db.execute("INSERT OR REPLACE INTO notes VALUES (?, ?, ?, ?, ?)", (*key, calls.tail(number), text.strip(), stamp()))
    return {"was": was[0] if was else ""}


def said(rows):
    return [{"at": at * 1000, "number": number, "text": text} for at, number, text in rows]


def every():
    """The newest, for Recents and a number's page."""
    with _kept as db:
        return {"notes": said(db.execute("SELECT at, number, text FROM notes ORDER BY at DESC LIMIT ?", (SHOWN * 5,)).fetchall())}


def of_person(contact):
    """The ones about calls with a number that's certainly theirs."""
    with _kept as db:
        tails = db.execute("SELECT tail, min(number) FROM notes GROUP BY tail").fetchall()
        theirs = {tail for tail, number in tails if tail and people.who("number", number) == str(contact)}
        rows = db.execute("SELECT at, number, text, tail FROM notes ORDER BY at DESC").fetchall() if theirs else []
    return {"notes": said(r[:3] for r in rows if r[3] in theirs)[:SHOWN]}
