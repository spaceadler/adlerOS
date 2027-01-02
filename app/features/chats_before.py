"""An old chat and the live one it goes on in, as one chat.

Matrix can't put old messages into a room that's already there, so the import
made rooms of their own for them. data/chats-before.json says what each is in
its app: {"!old:server": {"app": "whatsapp", "id": "123@lid"}}. A live chat
says the same of itself (its bridge writes it there), so the two are known to
be one by their id, never by a name.

    read     a page of the two: the live one's messages, and where those
             begin, the old one's. The days both have are shown once
    go_on    an old chat that has no live one yet: its bridge opens it"""
import json
import re
import threading

from core.config import DATA
from features import chats_api as api
from features import chats_sync
from features.chats_clean import ROOM, events, relation
from features.chats_rooms import app_name, is_message

FILE = DATA / "chats-before.json"
FAR = 10 ** 15       # later than any message, in milliseconds
SAME = 1000          # a message and its copy have the same second
PAGES, MANY = 40, 100
MESSAGES, AT_ONCE = ("m.room.message", "m.sticker"), 1000
PLACE = re.compile(r"~([lo])(\d{1,16})\.(.*)")  # in the live or the old one, the time it's at, and Synapse's own place
# What a bridge is told to open a chat with one person, and to bring in the groups you're in.
OPENS = {"whatsapp": (re.compile(r"[0-9]{5,25}@(lid|s\.whatsapp\.net)"), "!wa start-chat {}", re.compile(r"[0-9]{5,25}(-[0-9]{5,15})?@g\.us"), "!wa sync groups")}
PATIENCE = 40        # seconds for a bridge to open one

_kept = {"at": None, "ids": {}}
_reactions = {}      # old chat -> {message: the reactions to it}
_met = {}            # (live, old) -> where the live one begins, and what only the old one has from there on
_opening = threading.Lock()


def ids():
    """{old chat: (its app, its id there)}"""
    try:
        at = FILE.stat().st_mtime_ns
    except OSError:
        return {}
    if at != _kept["at"]:
        try:
            given = json.loads(FILE.read_text())
            found = {r: (x["app"], x["id"]) for r, x in given.items() if ROOM.fullmatch(r) and isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k] for k in ("app", "id"))}
        except (OSError, ValueError, AttributeError):
            found = {}
        _kept.update(at=at, ids=found)
    return _kept["ids"]


def may_go_on(room, direct):
    """Whether its bridge can be asked to open it."""
    app, there = ids().get(room, ("", ""))
    one, _, group, _ = OPENS.get(app, (None,) * 4)
    return bool(one and (one if direct else group).fullmatch(there))


# --------------------------------------------------------- two chats as one

def at_of(e):
    return e["origin_server_ts"]


def written(e):
    """A message, also one that was deleted since."""
    return e["type"] in ("m.room.message", "m.sticker") and relation(e["content"])[0] != "m.replace"


def past(page, *more):
    """A page of an old chat without its reactions: the import put those of
    all its years after the last message."""
    return page(*more, types=MESSAGES)


def reacted(conn, old, some):
    """These events of an old chat, with the reactions to them. Nothing comes
    in there any more, so they're read once."""
    if old not in _reactions:
        of, at = {}, ""
        for _ in range(PAGES):
            got = api.ask("GET", api.room_path(old, "messages"), {"dir": "b", "limit": AT_ONCE, "filter": json.dumps({"types": ["m.reaction"]}), **({"from": at} if at else {})}, conn=conn)
            for e in events(got.get("chunk")):
                of.setdefault(relation(e["content"])[1], []).append(e)
            if not got.get("end") or got["end"] == at:
                break
            at = got["end"]
        _reactions[old] = of
    return [*some, *(r for e in some for r in _reactions[old].get(e["event_id"], ()))]


def meeting(conn, live, old, page):
    """(when the live one begins, the old one's messages from then on that the
    live one lacks, newest first). Both pasts stay as they are, so it's looked
    up once. page: chats.read_on."""
    if (live, old) in _met:
        return _met[live, old]
    here, _, on = page(conn, live, "f", "", MANY, written)
    here = [e for e in here if written(e)]
    if not here:
        return FAR, []
    start = min(map(at_of, here))
    late, at = [], ""
    for _ in range(PAGES):
        some, _, at = past(page, conn, old, "b", at, MANY, written)
        late += some
        if not at or any(written(e) and at_of(e) < start for e in some):
            break
    copies = [e for e in late if written(e) and at_of(e) >= start]
    until = max(map(at_of, copies), default=0) + SAME
    for _ in range(PAGES):
        if not on or max(map(at_of, here)) > until:
            break
        some, _, on = page(conn, live, "f", on, MANY, written)
        here += [e for e in some if written(e)]
    mine = lambda e: e["sender"] == conn["user"]
    times = {side: [at_of(e) for e in here if mine(e) == side] for side in (True, False)}
    only = [e for e in copies if not any(abs(t - at_of(e)) <= SAME for t in times[mine(e)])]
    about = {e["event_id"] for e in only}
    _met[live, old] = start, [e for e in late if e["event_id"] in about or relation(e["content"])[1] in about]  # with their edits
    return _met[live, old]


def between(only, first, last):
    """Those of the old one's own messages in this time, with their edits."""
    some = {e["event_id"] for e in only if written(e) and first <= at_of(e) < last}
    return [e for e in only if e["event_id"] in some or relation(e["content"])[1] in some]


def times(some):
    return [at_of(e) for e in some if is_message(e)]


def read(conn, live, old, before, after, most, page):
    """([(the chat, its events newest first, its state)], older, newer)."""
    start, only = meeting(conn, live, old, page)
    back, place = bool(before or not after), PLACE.fullmatch(before or after)
    which, edge, at = (place[1], int(place[2]), place[3]) if place else ("l", FAR, before or after)
    if not back:
        return forwards(conn, live, old, which, edge, at, most, page, start, only)
    parts, n = [], 0
    if which == "l":
        some, state, at = page(conn, live, "b", at, most)
        low = min(times(some), default=edge) if at else min(start, edge)
        parts, n = [(live, some, state), (old, between(only, low, edge), [])], len(times(some))
        if at or n >= most:
            return parts, f"~l{low}.{at}" if at else "~o0.", ""
    some, state, at = past(page, conn, old, "b", at, most - n, lambda e: is_message(e) and at_of(e) < start)
    return [*parts, (old, earlier(some, start), state)], f"~o0.{at}" if at else "", ""


def earlier(some, start):
    return [e for e in some if not written(e) or at_of(e) < start]


def forwards(conn, live, old, which, edge, at, most, page, start, only):
    if which == "l":
        some, state, at = page(conn, live, "f", at, most)
        high = max(times(some), default=edge) if at else FAR
        return [(live, some[::-1], state), (old, between(only, edge + 1, high + 1), [])], "", f"~l{high}.{at}" if at else ""
    some, state, at = past(page, conn, old, "f", at, most)
    there = not at or any(written(e) and at_of(e) >= start for e in some)  # the live one goes on from here
    return [(old, earlier(some, start)[::-1], state)], "", f"~o0.{at}" if not there else "" if start == FAR else f"~l{start - 1}."


def around(conn, live, old, event_id, most, page, context):
    """The same around one message, whichever of the two it's in."""
    start, only = meeting(conn, live, old, page)
    got = context(conn, live, event_id, most)
    if got:
        some, state, a, z = got
        low, high = min(times(some), default=0), max(times(some), default=0)
        return [(live, some, state), (old, between(only, low, high + 1), [])], f"~l{low}.{a}", f"~l{high}.{z}"
    got = context(conn, old, event_id, most, MESSAGES)
    if not got:
        raise KeyError("No such message")
    some, state, a, z = got
    if any(e["event_id"] == event_id and at_of(e) >= start for e in some):  # from the days both have
        parts, _, newer = forwards(conn, live, old, "l", start - 1, "", MANY, page, start, only)
        return parts, "~o0.", newer
    passed = any(written(e) and at_of(e) >= start for e in some)
    return [(old, earlier(some, start), state)], f"~o0.{a}", f"~l{start - 1}." if passed else f"~o0.{z}"


def only_there(conn, room, event, page):
    """Whether an old chat's message isn't in the live one too, for search."""
    live, old = chats_sync.both(room)
    if not old or room != old:
        return True
    start, only = meeting(conn, live, old, page)
    return at_of(event) < start or any(e["event_id"] == event["event_id"] for e in only)


# ------------------------------------------------------------- going on

def go_on(room, tell):
    """The live chat of an old one. Without one its bridge is told to open it:
    nobody else hears of that. tell(room, words): sends the bridge a command."""
    entry, _ = chats_sync.chat(room)
    live, old = chats_sync.both(room)
    if old:
        return {"room": live}
    if not entry["old"]:
        raise ValueError("That chat is live already.")
    if not may_go_on(room, entry["direct"]):
        raise ValueError("It isn't known which chat this is in its app.")
    app, there = ids()[room]
    bot = chats_sync.bot_of(app)
    if not bot:
        raise ValueError(f"{app_name(app)} isn't linked in Matrix.")
    if not _opening.acquire(blocking=False):
        raise ValueError("Another chat is being opened. Try again in a moment.")
    try:
        tell(bot, OPENS[app][1].format(there) if entry["direct"] else OPENS[app][3])
        live = chats_sync.wait_for(lambda: chats_sync.pairs().get(room), PATIENCE)
    finally:
        _opening.release()
    if not live:
        raise ValueError(f"{app_name(app)} didn't open it. What it says is in its chat under Bridges." if entry["direct"] else "It didn't come in. Maybe you're not in that group any more.")
    return {"room": live}
