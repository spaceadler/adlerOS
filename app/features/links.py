"""Links between things in your apps: a mail to a task, a note to a lecture,
a document to a person. Each goes both ways and is kept here (data/links.db),
since no one of the apps knows the others. A link holds what a thing is, its
key in its app and its name as it was; nothing in the apps themselves changes."""
import json
import secrets

from core.config import DATA
from core.kept import Kept
from core.util import stamp

LINKS_FILE = DATA / "links.json"  # where they were until 2.18, read once and left as it is
KINDS = ("event", "task", "person", "note", "file", "mail", "document", "photo", "place", "trip", "page", "repo", "issue", "torrent",
         "call", "alarm", "device", "entry",
         "song", "album", "playlist", "episode", "audiobook", "book", "film", "series", "recording", "article", "feed", "memo",
         "recipe", "meal", "mood", "syncfolder", "syncdevice", "chat")
PATHS = ("note", "file", "entry", "memo")  # their key is a path, which a rename changes
MOST = 100_000
MATCHED = "matched"  # the role of a link you didn't make: found by names, dates and files
COLUMNS = "id, a_kind, a_key, a_title, a_at, b_kind, b_key, b_title, b_at, made, role"
SCHEMA = """
CREATE TABLE IF NOT EXISTS links (n INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE,
  a_kind TEXT NOT NULL, a_key TEXT NOT NULL, a_title TEXT NOT NULL, a_at TEXT NOT NULL,
  b_kind TEXT NOT NULL, b_key TEXT NOT NULL, b_title TEXT NOT NULL, b_at TEXT NOT NULL,
  made TEXT NOT NULL, role TEXT);
CREATE INDEX IF NOT EXISTS links_a ON links (a_kind, a_key);
CREATE INDEX IF NOT EXISTS links_b ON links (b_kind, b_key);
CREATE INDEX IF NOT EXISTS links_role ON links (role);
"""


class Links(Kept):
    """The database, with the links of before in it from the first time on."""
    def __enter__(self):
        db = super().__enter__()
        try:
            if not db.execute("PRAGMA user_version").fetchone()[0]:
                bring(db)
        except BaseException as e:
            self.__exit__(type(e), e, None)
            raise
        return db


def bring(db):
    """Takes in links.json, all of it or nothing. One that can't be read is tried again next time."""
    try:
        was = json.loads(LINKS_FILE.read_text())
    except FileNotFoundError:
        was = []
    except (OSError, ValueError) as e:
        print(f"links: links.json can't be read, so its links aren't here: {type(e).__name__}", flush=True)
        return
    for x in was if isinstance(was, list) else []:
        try:
            put(db, str(x["id"]), x["a"], x["b"], str(x.get("made") or ""), x.get("role"))
        except (KeyError, TypeError, AttributeError):
            print("links: one in links.json isn't whole, so it's left out", flush=True)
    db.execute("PRAGMA user_version = 1")


def put(db, link_id, a, b, made, role):
    row = [str(link_id)]
    for end in (a, b):
        row += [str(end["kind"]), str(end["key"]), str(end.get("title") or ""), json.dumps(end.get("at") or {}, ensure_ascii=False)]
    db.execute(f"INSERT OR IGNORE INTO links ({COLUMNS}) VALUES ({', '.join('?' * 11)})", (*row, made, role))


_kept = Links(DATA / "links.db", SCHEMA)


def whole(row):
    link_id, *ends, made, role = row
    a, b = ({"kind": kind, "key": key, "title": title, "at": json.loads(at)} for kind, key, title, at in (ends[:4], ends[4:]))
    return {"id": link_id, "a": a, "b": b, "made": made, **({"role": role} if role else {})}


def load():
    """All of them, the oldest first."""
    with _kept as db:
        return [whole(r) for r in db.execute(f"SELECT {COLUMNS} FROM links ORDER BY n")]


def text(value, name, limit, needed=True):
    if not isinstance(value, str) or len(value) > limit or (needed and not value.strip()):
        raise ValueError(f"{name}: text, up to {limit}")
    return value


def thing(given):
    """What the page sent for one end, checked. at: the little its app needs
    to open it again (an event's day, a task's project, a mail's folder)."""
    if not isinstance(given, dict) or given.get("kind") not in KINDS:
        raise ValueError(f"kind: one of {', '.join(KINDS)}")
    at = given.get("at") or {}
    if not isinstance(at, dict) or len(at) > 6 or not all(isinstance(v, str) and len(k) <= 20 and len(v) <= 1000 for k, v in at.items()):
        raise ValueError("at: a few words")
    if given["kind"] in PATHS and str(given.get("key")).endswith(".md.locked"):
        raise ValueError("an entry in a locked part can't be linked: its title would be readable")
    return {"kind": given["kind"], "key": text(given.get("key"), "key", 1000), "title": text(given.get("title") or "", "title", 500, needed=False), "at": at}


def same(a, b):
    return a["kind"] == b["kind"] and a["key"] == b["key"]


def links_of(kind, key):
    """What this is linked to, the newest first."""
    me = (kind, str(key))
    with _kept as db:
        found = [whole(r) for r in db.execute(f"SELECT {COLUMNS} FROM links WHERE a_kind = ? AND a_key = ? OR b_kind = ? AND b_key = ? ORDER BY n DESC", (*me, *me))]
    return [{"id": link["id"], **(link["b"] if (link["a"]["kind"], link["a"]["key"]) == me else link["a"])} for link in found]


def link_add(a, b, role=None):
    """role: what the link is for, when adlerOS made it (a task's time in
    the calendar: features/plans.py)."""
    a, b = thing(a), thing(b)
    if same(a, b):
        raise ValueError("that's the same thing")
    ends = (a["kind"], a["key"], b["kind"], b["key"])
    with _kept as db:
        there = db.execute("SELECT id FROM links WHERE a_kind = ? AND a_key = ? AND b_kind = ? AND b_key = ? OR b_kind = ? AND b_key = ? AND a_kind = ? AND a_key = ? ORDER BY n", (*ends, *ends)).fetchone()
        if there:
            return there[0]
        if db.execute("SELECT count(*) FROM links").fetchone()[0] >= MOST:
            raise ValueError(f"there are {MOST} links already")
        link_id = secrets.token_hex(8)
        put(db, link_id, a, b, stamp(), role)
        return link_id


def link_remove(link_id):
    with _kept as db:
        if not db.execute("DELETE FROM links WHERE id = ?", (str(link_id),)).rowcount:
            raise KeyError("there's no such link")


def links_with(role):
    with _kept as db:
        return [whole(r) for r in db.execute(f"SELECT {COLUMNS} FROM links WHERE role = ? ORDER BY n", (role,))]


def links_unmatch():
    """Takes away every link that was matched for you, and none you made."""
    with _kept as db:
        db.execute("DELETE FROM links WHERE role = ?", (MATCHED,))


def links_gone(kind, key):
    """The thing was deleted here: its links go too."""
    me = (kind, str(key))
    with _kept as db:
        db.execute("DELETE FROM links WHERE a_kind = ? AND a_key = ? OR b_kind = ? AND b_key = ?", (*me, *me))


def links_became(kind, old, new):
    """Two things turned out to be one: the links of the first are the other's."""
    old, new = (kind, str(old)), (kind, str(new))
    with _kept as db:
        for end in "ab":
            db.execute(f"UPDATE links SET {end}_key = ? WHERE {end}_kind = ? AND {end}_key = ?", (new[1], *old))
        seen = set()
        for n, *ends in db.execute("SELECT n, a_kind, a_key, b_kind, b_key FROM links WHERE a_kind = ? AND a_key = ? OR b_kind = ? AND b_key = ? ORDER BY n", (*new, *new)).fetchall():
            pair = frozenset((tuple(ends[:2]), tuple(ends[2:])))
            if len(pair) == 1 or pair in seen:  # not to itself, and each once
                db.execute("DELETE FROM links WHERE n = ?", (n,))
            seen.add(pair)


def links_moved(old, new):
    """A file, note or folder was renamed or moved: its links go along."""
    old, new, inside = str(old), str(new), f"{old}/"
    with _kept as db:
        for end in "ab":
            db.execute(f"UPDATE links SET {end}_key = ? || substr({end}_key, ?) WHERE {end}_kind IN ({', '.join('?' * len(PATHS))}) AND ({end}_key = ? OR substr({end}_key, 1, ?) = ?)",
                       (new, len(old) + 1, *PATHS, old, len(inside), inside))
