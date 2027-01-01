"""The AI app's chats as they're kept, in data/ai.db: what was said, and each
change a model wanted, with its exact arguments and what became of it.
Everything goes in as a value, never as a part of a statement."""
import json
import secrets
import threading
import time

from core.config import DATA
from core.kept import Kept
from features import ai_auto, ai_rules
from mcp import server as _tools  # noqa: F401 (it has every tool added)
from mcp.registry import APPS, TOOLS

EVERYDAY = ("calendar", "tasks", "contacts", "notes")  # picked to begin with: a small model gets lost among more

# secure_delete: what's taken out is written over, not only forgotten.
# private, outside: words of a private app, or a stranger's, came into that chat.
_db = Kept(DATA / "ai.db", """
    PRAGMA secure_delete = ON;
    CREATE TABLE IF NOT EXISTS chats (id TEXT PRIMARY KEY, title TEXT, apps TEXT, at INTEGER, private INTEGER DEFAULT 0, outside INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, chat TEXT, at INTEGER, role TEXT, text TEXT, data TEXT);
    CREATE TABLE IF NOT EXISTS changes (id TEXT PRIMARY KEY, chat TEXT, message INTEGER, call TEXT, tool TEXT, args TEXT, state TEXT, at INTEGER,
        level INTEGER, facts TEXT, auto INTEGER DEFAULT 0, undo TEXT);
    CREATE TABLE IF NOT EXISTS log (id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER, change TEXT, chat TEXT, connection TEXT, model TEXT, tool TEXT, level INTEGER, auto INTEGER, ended TEXT);
    CREATE INDEX IF NOT EXISTS messages_chat ON messages (chat, id);
    CREATE INDEX IF NOT EXISTS changes_chat ON changes (chat);
    CREATE INDEX IF NOT EXISTS log_at ON log (at);""")
_busy, _free = set(), threading.Condition()


class Busy(Exception):
    """That chat is answering already."""


class answering:
    """One answer at a time in a chat. One that's just ending is waited for."""

    def __init__(self, chat):
        self.chat = chat

    def __enter__(self):
        with _free:
            if not _free.wait_for(lambda: self.chat not in _busy, 3):
                raise Busy("It's still answering in this chat.")
            _busy.add(self.chat)
        try:
            chat_of(self.chat)  # not removed while this waited
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *_):
        with _free:
            _busy.discard(self.chat)
            _free.notify_all()


# ------------------------------------------------------------- the chats

def good_apps(apps):
    if not isinstance(apps, list) or not all(isinstance(a, str) and a in APPS for a in apps):
        raise ValueError("apps: a list of them")
    return [a for a in APPS if a in apps]


def chat_of(chat):
    with _db as db:
        row = db.execute("SELECT id, title, apps, at FROM chats WHERE id = ?", (str(chat or ""),)).fetchone()
    if not row:
        raise LookupError("That chat isn't there.")
    return {"id": row[0], "title": row[1], "apps": [a for a in json.loads(row[2]) if a in APPS], "at": row[3]}


def begun():
    """What's picked for a new chat: what the last one had, never a private app."""
    with _db as db:
        row = db.execute("SELECT apps FROM chats ORDER BY at DESC, rowid DESC LIMIT 1").fetchone()
    return [a for a in APPS if a in (json.loads(row[0]) if row else EVERYDAY) and a not in ai_rules.PRIVATE]


def chats():
    with _db as db:
        rows = db.execute("SELECT id, title, apps, at, (SELECT COUNT(*) FROM changes WHERE chat = chats.id AND state = 'waiting') FROM chats ORDER BY at DESC, rowid DESC LIMIT 500").fetchall()
    return {"chats": [{"id": i, "title": title, "apps": json.loads(apps), "at": at, "waiting": waiting} for i, title, apps, at, waiting in rows],
            "apps": [{"id": a, "name": name, "about": about, "private": a in ai_rules.PRIVATE} for a, (name, about) in APPS.items()], "picked": begun()}


def new_chat(text, apps=None):
    picked = begun() if apps is None else good_apps(apps)
    title = " ".join(clean(text).split())
    chat = {"id": secrets.token_hex(8), "title": title if len(title) <= 60 else f"{title[:59].rstrip()}…", "apps": picked, "at": int(time.time())}
    with _db as db:
        db.execute("INSERT INTO chats (id, title, apps, at) VALUES (?, ?, ?, ?)", (chat["id"], chat["title"], json.dumps(picked), chat["at"]))
    return chat


def pick(chat, apps):
    """Which apps a chat may see. Only the page asks for this."""
    chat, apps = chat_of(chat), good_apps(apps)
    with answering(chat["id"]), _db as db:
        db.execute("UPDATE chats SET apps = ? WHERE id = ?", (json.dumps(apps), chat["id"]))
    ai_auto.end(chat["id"], "apps")
    return {**chat, "apps": apps}


def rename(chat, title):
    chat, title = chat_of(chat), " ".join(clean(str(title or "")).split())[:100]
    if not title:
        raise ValueError("Give it a name.")
    with _db as db:
        db.execute("UPDATE chats SET title = ? WHERE id = ?", (title, chat["id"]))
    return {**chat, "title": title}


def remove(chat):
    """A whole chat, for good: its messages and what it wanted to change. Only
    the page asks for this, no tool does. Its lines in the log stay, which
    never have what a change was given."""
    chat = chat_of(chat)["id"]
    with answering(chat), _db as db:
        for table in ("messages", "changes"):
            db.execute(f"DELETE FROM {table} WHERE chat = ?", (chat,))
        db.execute("DELETE FROM chats WHERE id = ?", (chat,))
    ai_auto.end(chat, "removed")
    return chats()


def marked(chat, private=False, outside=False):
    """(whether private words, and whether a stranger's, can be in this chat).
    Once they can, they stay: taking the app out doesn't take its words out."""
    with _db as db:
        db.execute("UPDATE chats SET private = MAX(private, ?), outside = MAX(outside, ?) WHERE id = ?", (int(private), int(outside), chat))
        return tuple(map(bool, db.execute("SELECT private, outside FROM chats WHERE id = ?", (chat,)).fetchone()))


# ----------------------------------------------------------- the messages

def messages_of(chat):
    with _db as db:
        rows = db.execute("SELECT id, at, role, text, data FROM messages WHERE chat = ? ORDER BY id", (chat,)).fetchall()
    return [{"id": i, "at": at, "role": role, "text": text, **json.loads(data)} for i, at, role, text, data in rows]


def clean(text):
    """Without the half letters a model can send, which can't be kept."""
    return text.encode("utf-8", "replace").decode()


def write(chat, role, text, **data):
    at, text = int(time.time()), clean(text)
    with _db as db:
        number = db.execute("INSERT INTO messages (chat, at, role, text, data) VALUES (?, ?, ?, ?, ?)", (chat, at, role, text, json.dumps(data))).lastrowid
        db.execute("UPDATE chats SET at = ? WHERE id = ?", (at, chat))
    return number


# ------------------------------------------------------------ the changes

CHANGE = ("id", "chat", "message", "call", "tool", "args", "state", "at", "level", "facts", "auto", "undo")
WRITTEN = ("args", "facts", "undo")  # kept as JSON


def changes_of(chat, state=None):
    with _db as db:
        rows = db.execute(f"SELECT {', '.join(CHANGE)} FROM changes WHERE chat = ? ORDER BY rowid", (chat,)).fetchall()
    found = [{k: json.loads(v) if k in WRITTEN and v else v for k, v in zip(CHANGE, row)} for row in rows]
    return [c for c in found if state in (None, c["state"])]


def add_change(chat, message, call, tool, args, level, facts):
    change = {"id": secrets.token_hex(12), "chat": chat, "message": message, "call": call, "tool": tool, "args": args, "state": "waiting", "at": int(time.time()),
              "level": level, "facts": facts, "auto": 0, "undo": None}
    with _db as db:
        db.execute(f"INSERT INTO changes ({', '.join(CHANGE)}) VALUES ({', '.join('?' * len(CHANGE))})",
                   [json.dumps(change[k]) if k in WRITTEN else change[k] for k in CHANGE])
    return change


def moved(change, before, after):
    """A change goes from one state to the next, for whoever is first."""
    with _db as db:
        return db.execute("UPDATE changes SET state = ?, at = ? WHERE id = ? AND state = ?", (after, int(time.time()), change, before)).rowcount == 1


def by_itself(change, auto=True):
    """Made in auto mode, or not after all."""
    change["auto"] = int(auto)
    with _db as db:
        db.execute("UPDATE changes SET auto = ? WHERE id = ?", (int(auto), change["id"]))
    return change


def keep_undo(change, undo):
    with _db as db:
        db.execute("UPDATE changes SET undo = ? WHERE id = ?", (json.dumps(undo), change))


# ------------------------------------------------------- as the page has it

def shown(name, args, names=None):
    """A tool's use, for the page: whose it is and everything it's given, from
    what's kept and nothing a model said about it. says: what an id stands for."""
    tool = TOOLS.get(name)
    about = tool.schema()["properties"] if tool else {}
    return {"tool": name, "title": tool.title if tool else name, "app": tool.app if tool and tool.app in APPS else None,
            "fields": [{"name": k, "about": about.get(k, {}).get("description", ""), "value": v, **({"says": names[k]} if names and names.get(k) else {})} for k, v in (args or {}).items()]}


def shown_change(change):
    """search: nothing changes, but it goes out of the house."""
    facts, tool = change["facts"] or {}, TOOLS.get(change["tool"])
    return {"id": change["id"], "state": change["state"], "level": change["level"], "auto": bool(change["auto"]), "search": bool(tool and not tool.change),
            "out": bool(ai_rules.goes_out(change["tool"], change["args"])), "undo": bool(change["undo"]) and change["state"] == "done",
            **shown(change["tool"], change["args"], facts.get("names")), **{k: facts.get(k) for k in ("present", "depends", "undoable") if k in facts}}


def opened(chat):
    """A chat as the page shows it: an answer comes with what was looked up
    for it and the changes it wants."""
    chat = chat_of(chat)
    messages, changes = messages_of(chat["id"]), changes_of(chat["id"])
    results = {m["call"]: m for m in messages if m["role"] == "tool"}
    asked = {c["call"] for c in changes}
    out = []
    for m in messages:
        if m["role"] == "user":
            out.append({"id": m["id"], "role": "user", "at": m["at"], "text": m["text"]})
        elif m["role"] == "assistant":
            out.append({"id": m["id"], "role": "assistant", "at": m["at"], "text": m["text"], "connection": m["by"]["name"], "model": m["by"]["model"], "why": m["why"],
                        "looked": [{"call": c["id"], **shown(c["name"], c["args"]), "ok": not results.get(c["id"], {"error": True})["error"]} for c in m["calls"] if c["id"] not in asked],
                        "changes": [shown_change(c) for c in changes if c["message"] == m["id"]]})
    private, outside = marked(chat["id"])
    return {**chat, "busy": chat["id"] in _busy, "private": private or ai_rules.private(chat["apps"]), "outside": outside, "auto": ai_auto.state(chat["id"]), "messages": out}
