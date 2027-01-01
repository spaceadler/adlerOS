"""Links between things in your apps: a mail to a task, a note to a lecture,
a document to a person. Each goes both ways and is kept here (data/links.json),
since no one of the apps knows the others. A link holds what a thing is, its
key in its app and its name as it was; nothing in the apps themselves changes."""
import json
import secrets
import threading

from core.config import DATA
from core.util import stamp, write_private

LINKS_FILE = DATA / "links.json"
KINDS = ("event", "task", "person", "note", "file", "mail", "document", "photo", "place", "trip", "page", "repo", "issue", "torrent",
         "call", "alarm", "device", "entry",
         "song", "album", "playlist", "episode", "audiobook", "book", "film", "series", "recording", "article", "feed", "memo",
         "recipe", "meal", "mood", "syncfolder", "syncdevice")
PATHS = ("note", "file", "entry", "memo")  # their key is a path, which a rename changes
MOST = 5000
MATCHED = "matched"  # the role of a link you didn't make: found by names, dates and files
_lock = threading.Lock()


def load():
    try:
        data = json.loads(LINKS_FILE.read_text())
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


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
    return {"kind": given["kind"], "key": text(given.get("key"), "key", 1000), "title": text(given.get("title") or "", "title", 500, needed=False), "at": at}


def same(a, b):
    return a["kind"] == b["kind"] and a["key"] == b["key"]


def links_of(kind, key):
    """What this is linked to, the newest first."""
    me = {"kind": kind, "key": key}
    found = []
    for link in reversed(load()):
        for end, other in ((link["a"], link["b"]), (link["b"], link["a"])):
            if same(end, me):
                found.append({"id": link["id"], **other})
                break
    return found


def link_add(a, b, role=None):
    """role: what the link is for, when adlerOS made it (a task's time in
    the calendar: features/plans.py)."""
    a, b = thing(a), thing(b)
    if same(a, b):
        raise ValueError("that's the same thing")
    with _lock:
        links = load()
        there = next((x for x in links if (same(x["a"], a) and same(x["b"], b)) or (same(x["a"], b) and same(x["b"], a))), None)
        if there:
            return there["id"]
        if len(links) >= MOST:
            raise ValueError(f"there are {MOST} links already")
        link = {"id": secrets.token_hex(8), "a": a, "b": b, "made": stamp(), **({"role": role} if role else {})}
        write_private(LINKS_FILE, json.dumps([*links, link], indent=1, ensure_ascii=False))
        return link["id"]


def link_remove(link_id):
    with _lock:
        links = load()
        left = [x for x in links if x["id"] != link_id]
        if len(left) == len(links):
            raise KeyError("there's no such link")
        write_private(LINKS_FILE, json.dumps(left, indent=1, ensure_ascii=False))


def links_with(role):
    return [x for x in load() if x.get("role") == role]


def links_unmatch():
    """Takes away every link that was matched for you, and none you made."""
    with _lock:
        links = load()
        left = [x for x in links if x.get("role") != MATCHED]
        if len(left) != len(links):
            write_private(LINKS_FILE, json.dumps(left, indent=1, ensure_ascii=False))


def links_gone(kind, key):
    """The thing was deleted here: its links go too."""
    me = {"kind": kind, "key": str(key)}
    with _lock:
        links = load()
        left = [x for x in links if not same(x["a"], me) and not same(x["b"], me)]
        if len(left) != len(links):
            write_private(LINKS_FILE, json.dumps(left, indent=1, ensure_ascii=False))


def links_became(kind, old, new):
    """Two things turned out to be one: the links of the first are the other's."""
    with _lock:
        links, seen, left = load(), set(), []
        for link in links:
            for end in (link["a"], link["b"]):
                if same(end, {"kind": kind, "key": str(old)}):
                    end["key"] = str(new)
            pair = frozenset((link[side]["kind"], link[side]["key"]) for side in ("a", "b"))
            if len(pair) == 2 and pair not in seen:  # not to itself, and each once
                seen.add(pair)
                left.append(link)
        if links:
            write_private(LINKS_FILE, json.dumps(left, indent=1, ensure_ascii=False))


def links_moved(old, new):
    """A file, note or folder was renamed or moved: its links go along."""
    if not LINKS_FILE.exists():
        return
    with _lock:
        links, changed = load(), False
        for end in (link[side] for link in links for side in ("a", "b")):
            if end["kind"] in PATHS and (end["key"] == old or end["key"].startswith(f"{old}/")):
                end["key"], changed = new + end["key"][len(old):], True
        if changed:
            write_private(LINKS_FILE, json.dumps(links, indent=1, ensure_ascii=False))
