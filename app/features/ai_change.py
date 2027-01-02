"""A change a model wants, from its card to how it ended. A card is made of
what's kept: the tool, its exact arguments and what adlerOS read itself. Only
your yes to that card runs it, once, or auto mode for a small one.

For a level 3 card the server looks at more: it was on a page for a moment,
it's the first one waiting, no other one is running, and the thing is still as
the card showed it."""
import json
import threading
import time

from features import ai_auto, ai_connections, ai_log, ai_present, ai_rules, ai_store, ai_undo
from features.ai_store import Busy, moved, write
from features.ai_tools import content, ran, tools_of
from mcp.ask import Failed
from mcp.registry import TOOLS

MOMENT = 2  # seconds a level 3 card has to be on a page before a yes
_wide = threading.Lock()  # one level 3 change runs at a time, over all chats
_shown = {}  # change -> when it was first sent to a page


def card(chat, message, call, tool, args):
    """Kept as waiting, with what the card says."""
    return ai_store.add_change(chat, message, call, tool.name, args, ai_rules.level(tool, args), plain(ai_present.facts(tool, args)))


def plain(value):
    """As it comes back out of the database, so the two can be compared."""
    return json.loads(json.dumps(value, default=str))


def sent(change):
    """For the page, which has it from now on."""
    if change["state"] == "waiting":
        _shown.setdefault(change["id"], time.monotonic())
    return ai_store.shown_change(change)


def opened(chat):
    found = ai_store.opened(chat)
    for m in found["messages"]:
        for c in m.get("changes", []):
            if c["state"] == "waiting":
                _shown.setdefault(c["id"], time.monotonic())
    return found


def may(change, waiting):
    """Whether a yes to it counts now. ValueError: not yet, or not at all, and
    the card stays."""
    tool = TOOLS.get(change["tool"])
    if tool and tool.change and not ai_connections.may_change():
        raise ValueError("The AI may not change anything now. That's in its settings.")
    if change["level"] < ai_rules.WIDE:
        return
    first = next(c for c in waiting if c["level"] >= ai_rules.WIDE)
    if first["id"] != change["id"]:
        raise ValueError("One at a time: answer the one before it first.")
    if time.monotonic() - _shown.get(change["id"], time.monotonic()) < MOMENT:
        _shown.setdefault(change["id"], time.monotonic())
        raise ValueError("That was too fast. Read what it does first.")


def settled(change):
    """The next level 3 card's moment begins now."""
    _shown.pop(change["id"], None)
    following = next((c for c in ai_store.changes_of(change["chat"], "waiting") if c["level"] >= ai_rules.WIDE), None)
    if following and change["level"] >= ai_rules.WIDE:
        _shown[following["id"]] = time.monotonic()


def refuse(change, connection, why):
    write(change["chat"], "tool", why, call=change["call"], error=True)
    ai_log.refused(change, connection)
    settled(change)


def carry_out(change, connection, apps):
    """(how it ended, what went wrong). "outdated": the thing isn't any more as
    the card showed it, so nothing ran."""
    tool = tools_of(apps).get(change["tool"])
    wide = change["level"] >= ai_rules.WIDE
    if wide and not _wide.acquire(blocking=False):
        raise Busy("Another change is running. Try it again in a moment.")
    try:
        if tool and wide:
            _, was = ai_present.present(tool.name, change["args"])
            if plain(was) != (change["facts"] or {}).get("was"):
                if not moved(change["id"], "waiting", "outdated"):
                    raise ValueError("That was settled already.")
                return "outdated", ""
        if not moved(change["id"], "waiting", "running"):
            raise ValueError("That was settled already.")
        try:
            ai_log.begin(change, connection)
        except ai_log.TooMany:
            moved(change["id"], "running", "waiting")
            raise
        if not tool:
            return end(change, None, "Its app isn't picked for this chat any more, so it wasn't done.", True)
        was = (change["facts"] or {}).get("was")
        able = (change["facts"] or {}).get("undoable") and ai_present.attempt(lambda: (ai_undo.before(tool.name, change["args"]),))
        said, wrong, got = ran(tool, apps, change["args"])
        if able and not wrong:
            undo = ai_present.attempt(lambda: ai_undo.after(tool.name, change["args"], got, was, able[0]))
            if undo:
                ai_store.keep_undo(change["id"], undo)
        return end(change, tool, said, wrong)
    finally:
        if wide:
            _wide.release()


def end(change, tool, said, wrong):
    state = "failed" if wrong else "done"
    write(change["chat"], "tool", content(tool, said) if tool else said, call=change["call"], error=wrong)
    moved(change["id"], "running", state)
    ai_log.ended(change["id"], state)
    settled(change)
    if wrong:
        ai_auto.end(change["chat"], "failed")
    if wrong or change["level"] >= ai_rules.WIDE:  # a small one's only says back what was given
        heard_from(change["chat"], tool)
    return state, said[:500] if wrong else ""


def heard_from(chat, tool):
    """An answer of this tool's is in the chat now, for the model to read."""
    if tool and ai_rules.outside(tool.app):
        ai_store.marked(chat, outside=True)
        ai_auto.end(chat, "outside")


def undo(chat, which):
    """Puts one change back. Yours only: no tool has this, and no answer."""
    with ai_store.answering(chat["id"]):
        found = next((c for c in ai_store.changes_of(chat["id"]) if c["id"] == which), None)
        if not found or not found["undo"]:
            raise LookupError("That can't be undone.")
        if not moved(which, "done", "undoing"):
            raise ValueError("That was undone already.")
        try:
            ai_undo.back(found["tool"], found["args"], found["undo"])
        except Exception as e:  # noqa: BLE001 (whatever it is, the card goes back to how it was)
            moved(which, "undoing", "done")
            if isinstance(e, Failed):
                raise ValueError(str(e)) from None
            raise
        moved(which, "undoing", "undone")
        ai_log.ended(which, "undone")
    return opened(chat["id"])


def turn_auto(chat, on, typed=None):
    """On only by what you typed in the page, and never where a stranger's
    words are in the chat already."""
    chat = ai_store.chat_of(chat)["id"]
    if on is not True:
        ai_auto.end(chat, "stopped")
        return ai_auto.state(chat)
    with ai_store.answering(chat):
        if ai_store.marked(chat)[1]:
            raise ValueError("Words from outside are in this chat, like a mail or an event. Start a new chat for auto mode.")
        ai_auto.turn_on(chat, typed)
    return ai_auto.state(chat)
