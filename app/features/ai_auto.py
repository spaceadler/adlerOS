"""Auto mode: in one chat, for a short while, the small changes (level 2 in
ai_rules.py) are made without asking. You turn it on in the page by typing
AUTO. No tool can, and nothing a model says.

It's only kept in memory, so after a restart it's off. It ends by itself when
its time or its changes are used up, when a change fails, when another
connection is used, when the chat's page isn't open any more, and before a
model is given a stranger's words."""
import threading
import time

from features import ai_connections

SECONDS, CHANGES = 15 * 60, 20
GONE = 45  # seconds without the page asking how it is: then nobody is looking
WORD = "AUTO"
WHY = {
    "stopped": "You stopped auto mode.", "time": "Auto mode is over: its 15 minutes are up.", "changes": "Auto mode is over: it made its 20 changes.",
    "failed": "Auto mode ended because a change didn't work.", "connection": "Auto mode ended because the connection changed.", "closed": "Auto mode ended because the chat was closed.",
    "outside": "Auto mode ended because words from outside came into the chat.", "apps": "Auto mode ended because you picked other apps.",
    "off": "Auto mode ended because the AI may not change anything now.", "limit": "Auto mode ended because there were too many changes within an hour.", "removed": "The chat is gone.",
}
_lock = threading.Lock()
_on, _over = {}, {}  # chat -> how it is; chat -> why it ended


def signature():
    """Which connection is in use, and where it goes."""
    try:
        c = ai_connections.in_use()
    except LookupError:
        return None
    return c["id"], c["format"], c["address"], c["model"]


def looked(chat):
    """Under the lock: whether it's still on, ended if something says so."""
    auto = _on.get(chat)
    if not auto:
        return None
    now = time.monotonic()
    why = ("time" if now >= auto["until"] else "changes" if auto["left"] <= 0 else "closed" if now - auto["seen"] > GONE
           else "off" if not ai_connections.may_change() else "connection" if auto["by"] != signature() else None)
    if why:
        del _on[chat]
        _over[chat] = why
        return None
    return auto


def turn_on(chat, typed):
    if typed != WORD:
        raise ValueError(f"Type {WORD} to turn it on.")
    if not ai_connections.may_change():
        raise ValueError("The AI may not change anything now. That's in its settings.")
    ai_connections.in_use()
    now = time.monotonic()
    with _lock:
        _over.pop(chat, None)
        _on[chat] = {"until": now + SECONDS, "left": CHANGES, "seen": now, "by": signature()}


def end(chat, why):
    with _lock:
        if _on.pop(chat, None):
            _over[chat] = why


def look():
    """After something that can end it: now, not when it's next asked for."""
    with _lock:
        for chat in list(_on):
            looked(chat)


def here(chat):
    """The chat's page is open: it asks this every few seconds."""
    with _lock:
        if looked(chat):
            _on[chat]["seen"] = time.monotonic()


def take(chat):
    """One change of those it may make, for whoever is first."""
    with _lock:
        auto = looked(chat)
        if not auto:
            return False
        auto["left"] -= 1
        return True


def state(chat):
    with _lock:
        auto = looked(chat)
        if auto:
            return {"on": True, "seconds": max(0, int(auto["until"] - time.monotonic())), "left": auto["left"]}
        return {"on": False, "ended": WHY.get(_over.get(chat))}
