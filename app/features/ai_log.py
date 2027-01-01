"""What the AI app changed: when, from which chat, by which model, whether you
were asked, and how it ended. Never what a change was given, so the lines can
stay when a chat is deleted. And how many changes there may be in an hour, over
all chats, so a model in a loop can't fill an app."""
import time

from features.ai_store import _db
from mcp.registry import APPS, TOOLS

AN_HOUR, KEPT = 60, 2000


class TooMany(ValueError):
    pass


def begin(change, connection):
    """A line for a change that's about to run, and its id. Counting and
    writing are one step, so two at once can't both be the last one."""
    now = int(time.time())
    with _db as db:
        if change["level"] > 1:
            ran = [r[0] for r in db.execute("SELECT at FROM log WHERE level > 1 AND ended != 'refused' AND at > ? ORDER BY at", (now - 3600,))]
            if len(ran) >= AN_HOUR:
                minutes = max(1, (ran[-AN_HOUR] + 3600 - now + 59) // 60)
                raise TooMany(f"The AI app made {AN_HOUR} changes within an hour, and that's the most it may. It can go on in {minutes} minute{'s' if minutes > 1 else ''}.")
        return line(db, change, connection, "running", now)


def line(db, change, connection, ended, now):
    number = db.execute("INSERT INTO log (at, change, chat, connection, model, tool, level, auto, ended) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (now, change["id"], change["chat"], connection.get("name", ""), connection.get("model", ""), change["tool"], change["level"], change["auto"], ended)).lastrowid
    db.execute("DELETE FROM log WHERE id <= ? AND at < ?", (number - KEPT, now - 3600))
    return number


def refused(change, connection):
    with _db as db:
        line(db, change, connection, "refused", int(time.time()))


def ended(change, how):
    with _db as db:
        db.execute("UPDATE log SET ended = ? WHERE change = ? AND ended IN ('running', 'done')", (how, change))


def listed():
    """The newest first. chat: its name while it's there."""
    with _db as db:
        rows = db.execute("SELECT l.at, l.chat, c.title, l.connection, l.model, l.tool, l.level, l.auto, l.ended FROM log l LEFT JOIN chats c ON c.id = l.chat ORDER BY l.id DESC LIMIT 500").fetchall()
    return {"log": [{"at": at, "chat": chat if title is not None else None, "chatTitle": title, "connection": connection, "model": model, "tool": tool,
                     "title": TOOLS[tool].title if tool in TOOLS else tool, "app": TOOLS[tool].app if tool in TOOLS and TOOLS[tool].app in APPS else None,
                     "level": level, "auto": bool(auto), "ended": how} for at, chat, title, connection, model, tool, level, auto, how in rows], "anHour": AN_HOUR}
