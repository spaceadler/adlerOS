"""Chats' one connection to Synapse: a thread that waits for news (/sync) and
keeps the list of chats in memory. In data/chats.db it only counts: per chat
and day who wrote and how many, and when the last message from each side was.
What a message says is never written down.

    start    everything once, for the list; then what came since the last
             time, so a restart counts nothing twice and misses nothing
    after    wait, take what's new, count it, wait again
    gaps     what Synapse left out because it was too much at once, and at
             the first connection all of the past: read page by page between
             two waits, and counted the same way
    off      with "Messages a day" off in Metrics there's none of that (chats_off.py)
"""
import json
import threading
import time
import urllib.error

from core.config import DATA
from core.kept import Kept
from features import chats_api as api
from features import chats_before, chats_off, metrics
from features.chats_clean import ROOM, as_count, as_dict, as_list, events
from features.chats_rooms import STATE, Room, is_message, muted

WAIT, FIRST, PAGE = 30, 300, 250  # seconds Synapse holds a question, seconds the first may take, events read at once
RETRY, RETRY_MOST, PAUSE, REST = 2, 300, 0.2, 60
MESSAGES = ("m.room.message", "m.sticker")
OLD_LAST = 20  # how far back a chat's last message is looked for
LISTENERS = 8  # windows that may wait for news at once

_none = {"not_types": ["*"]}
FILTER = {"presence": _none, "account_data": {"types": ["m.direct", "m.push_rules"]},
          "room": {"account_data": _none, "ephemeral": {"types": ["m.receipt"]},
                   "state": {"types": list(STATE), "lazy_load_members": True},
                   "timeline": {"types": [*MESSAGES, "m.reaction", "m.room.redaction", "m.room.encrypted", *STATE], "limit": 50, "lazy_load_members": True}}}
FIRST_FILTER = {**FILTER, "room": {**FILTER["room"], "timeline": {**FILTER["room"]["timeline"], "types": [*MESSAGES, *STATE], "limit": 8}}}

_kept = Kept(DATA / "chats.db", """
    CREATE TABLE IF NOT EXISTS days (room TEXT, day TEXT, sender TEXT, n INTEGER, PRIMARY KEY (room, day, sender)) WITHOUT ROWID;
    CREATE INDEX IF NOT EXISTS days_day ON days (day);
    CREATE TABLE IF NOT EXISTS calm (room TEXT PRIMARY KEY, at INTEGER NOT NULL) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS sides (room TEXT PRIMARY KEY, mine INTEGER NOT NULL DEFAULT 0, theirs INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS gaps (id INTEGER PRIMARY KEY, room TEXT, at TEXT, until TEXT);
    CREATE TABLE IF NOT EXISTS here (key TEXT PRIMARY KEY, value TEXT) WITHOUT ROWID;""")


class Chats:
    """The chats of one login, as they are now."""

    def __init__(self, conn):
        self.conn, self.me = conn, conn["user"]
        self.rooms, self.directs, self.invites = {}, set(), set()
        self.bots = set()  # the bridges' own users
        self.muted = set()
        self.lastless = []  # chats whose last message isn't known yet
        self.ready, self.error = False, ""
        self.stop = threading.Event()  # the login is another one now, or none


_news = threading.Condition()  # guards everything below, and what's in _chats
_chats = None
_version = int(time.time() * 1000)  # goes up with each change; from the time, so one from before a restart is known to be old
_began = _version
_moved = {}  # chat -> the version it last changed at
_waiting = 0


def bump(rooms):
    """Under _news: these chats changed."""
    global _version
    _version += 1
    _moved.update(dict.fromkeys(rooms, _version))
    _news.notify_all()


# --------------------------------------------------------- what Synapse says

def joined(got):
    """[(its id, what's new in it)] of a sync's answer."""
    return [(r, as_dict(v)) for r, v in as_dict(as_dict(got.get("rooms")).get("join")).items() if ROOM.fullmatch(r)]


def part_of(r, name):
    return events(as_dict(r.get(name)).get("events"))


def account(r, kind):
    """The newest content of one kind in account data, which is yours alone, or None."""
    return next((as_dict(e.get("content")) for e in reversed(as_list(as_dict(r.get("account_data")).get("events"))) if isinstance(e, dict) and e.get("type") == kind), None)


def apply(chats, got):
    """Under _news: a sync's answer into the list. Gives the chats that changed."""
    directs, rules, rooms = account(got, "m.direct"), account(got, "m.push_rules"), as_dict(got.get("rooms"))
    if rules is not None:
        chats.muted = muted(rules)
    if directs is not None:
        chats.directs = {r for ids in directs.values() for r in as_list(ids) if isinstance(r, str)}
    left, moved = set(as_dict(rooms.get("leave"))), []
    chats.invites = (chats.invites | set(as_dict(rooms.get("invite")))) - {r for r, _ in joined(got)} - left
    for room_id, r in joined(got):
        room = chats.rooms.get(room_id)
        if not room:
            room = chats.rooms[room_id] = Room(room_id, chats.bots, chats.me)
        try:
            if apply_room(chats, room, r):
                moved.append(room_id)
        except Exception as e:  # one chat's odd event is no reason to miss the others
            print(f"chats: one chat couldn't be read ({type(e).__name__})", flush=True)
        if not room.last and not room.encrypted() and room_id not in chats.lastless:
            chats.lastless.append(room_id)
    for room_id in left:
        chats.rooms.pop(room_id, None)
    return [*moved, *left]


def apply_room(chats, room, r):
    """Whether anything changed in it. Somebody else having read it changes nothing."""
    summary, unread = as_dict(r.get("summary")), as_dict(r.get("unread_notifications"))
    state, line, before = part_of(r, "state"), part_of(r, "timeline"), (room.unread, room.mentions)
    room.summary(summary)
    if "notification_count" in unread:
        room.unread, room.mentions = as_count(unread["notification_count"]), as_count(unread.get("highlight_count"))
    for e in (*state, *line):
        if "state_key" in e:
            bot = room.note(e)
            if bot:
                chats.bots.add(bot)
        elif e["type"] == "m.room.redaction":
            if room.last and room.last["id"] in (e.get("redacts"), e["content"].get("redacts")):
                room.last = None
        else:
            room.saw(e, chats.me)
    return bool(before != (room.unread, room.mentions) or summary or state or line)


# ------------------------------------------------------------------ counting

def count(db, chats, room_id, some, daily=True):
    """Who wrote, by the day, and when each side last did. The bridges' own words, and your commands to them, aren't messages."""
    room = chats.rooms.get(room_id)
    if room and room.bot():
        return
    for e in some:
        sender, at = e["sender"], e["origin_server_ts"]
        if not at or not is_message(e) or e["content"].get("msgtype") == "m.notice" or room and room.is_bot(sender):
            continue
        if daily:
            day = time.strftime("%Y-%m-%d", time.localtime(at / 1000))
            db.execute("INSERT INTO days VALUES (?, ?, ?, 1) ON CONFLICT DO UPDATE SET n = n + 1", (room_id, day, sender))
        mine = sender == chats.me
        db.execute("UPDATE sides SET mine = MAX(mine, ?), theirs = MAX(theirs, ?) WHERE room = ?", (at if mine else 0, 0 if mine else at, room_id))


def count_sync(chats, got, since):
    """The new messages, what was left out, and where to go on: all of it or nothing."""
    daily, sides = metrics.on("texts"), metrics.on("waiting")
    with _kept as db:
        if chats.stop.is_set():
            return
        if daily:
            chats_off.ended(db, since)
        else:
            chats_off.began(db, since)
        for room_id, r in joined(got):
            line = as_dict(r.get("timeline"))
            new = db.execute("INSERT OR IGNORE INTO sides (room) VALUES (?)", (room_id,)).rowcount
            if daily or sides:
                count(db, chats, room_id, events(line.get("events")), daily)
            if not daily:
                if new:
                    chats_off.new_chat(db, room_id, since)
            elif line.get("limited") and isinstance(line.get("prev_batch"), str):
                db.execute("INSERT INTO gaps (room, at, until) VALUES (?, ?, ?)", (room_id, line["prev_batch"], "" if new else since or ""))
        db.execute("INSERT OR REPLACE INTO here VALUES ('next', ?)", (got["next_batch"],))


def forget():
    """The messages a day, while counting them is off."""
    with _kept as db:
        chats_off.forget(db)


def forget_sides():
    """When each side last wrote. The chats stay known, so none counts as new."""
    with _kept as db:
        db.execute("UPDATE sides SET mine = 0, theirs = 0")


def reading():
    """Whether some of the past is still to be read and counted."""
    with _kept as db:
        return db.execute("SELECT 1 FROM gaps WHERE at != '' LIMIT 1").fetchone() is not None


def place():
    """Where the last sync ended, if it was this login's Synapse and name."""
    with _kept as db:
        return dict(db.execute("SELECT key, value FROM here")).get("next") or None


def start_over():
    with _kept as db:
        db.executescript("DELETE FROM days; DELETE FROM sides; DELETE FROM calm; DELETE FROM gaps; DELETE FROM here;")


def same_person(conn):
    """The counts are one person's. Somebody else's login starts new ones."""
    who = conn["user"]
    with _kept as db:
        was = dict(db.execute("SELECT key, value FROM here")).get("who")
    if was != who:
        if was:
            start_over()
        with _kept as db:
            db.execute("INSERT OR REPLACE INTO here VALUES ('who', ?)", (who,))


def fill_gap(chats):
    """One page of what was left out. False when there's nothing left."""
    if not metrics.on("texts"):
        return False
    with _kept as db:
        gap = db.execute("SELECT id, room, at, until FROM gaps ORDER BY id LIMIT 1").fetchone()
    if not gap:
        return False
    gap_id, room_id, at, until = gap
    try:
        got = api.ask("GET", api.room_path(room_id, "messages"), {"dir": "b", "from": at, "limit": PAGE, "filter": json.dumps({"types": MESSAGES}), **({"to": until} if until else {})},
                      timeout=120, conn=chats.conn)
    except urllib.error.HTTPError as e:
        if e.code not in (400, 403, 404):
            with _kept as db:  # the others first
                db.execute("UPDATE gaps SET id = (SELECT MAX(id) + 1 FROM gaps) WHERE id = ?", (gap_id,))
            raise
        got = {}  # you aren't in it any more
    except ValueError:
        got = {}
    with _kept as db:
        if chats.stop.is_set():
            return False
        count(db, chats, room_id, events(got.get("chunk")))
        if isinstance(got.get("end"), str) and got["end"] != at:
            db.execute("UPDATE gaps SET at = ? WHERE id = ?", (got["end"], gap_id))
        else:
            db.execute("DELETE FROM gaps WHERE id = ?", (gap_id,))
    return True


def find_last(chats):
    """A chat's last message, when the list came without it."""
    with _news:
        room = chats.rooms.get(chats.lastless.pop(0)) if chats.lastless else None
    if room and not room.last:
        try:
            got = api.ask("GET", api.room_path(room.id, "messages"), {"dir": "b", "limit": OLD_LAST, "filter": json.dumps({"types": MESSAGES, "lazy_load_members": True})}, conn=chats.conn)
        except urllib.error.HTTPError as e:
            if e.code not in (400, 403, 404):
                chats.lastless.append(room.id)
                raise
            got = {}
        except ValueError:
            got = {}
        with _news:
            for e in events(got.get("state")):
                if "state_key" in e and e["state_key"] not in room.members:
                    room.note(e)
            for e in events(got.get("chunk")):
                room.saw(e, chats.me)
            if room.last:
                bump([room.id])
    return bool(chats.lastless)


# ---------------------------------------------------------------- the thread

def sync(conn, since, wait, which):
    return api.ask("GET", "client/v3/sync", {"filter": json.dumps(which), "set_presence": "offline", "timeout": int(wait * 1000), **({"since": since} if since else {})},
                   timeout=wait + 30 if since else FIRST, conn=conn)


def take(chats, got, since, counted=True):
    if not isinstance(got.get("next_batch"), str):
        raise api.NotMatrix
    with _news:
        if chats.stop.is_set():
            return None
        moved, chats.error = apply(chats, got), ""  # with the list, so nobody sees new chats and an old error
    if counted:
        count_sync(chats, got, since)
    with _news:
        # Once the list is complete, whoever is waiting hears of it, news or not.
        complete = not chats.ready and counted
        chats.ready = chats.ready or counted
        if moved or complete:
            bump(moved)
    return got["next_batch"]


def catch_up(chats):
    """A little of what's still to be read. False when there's nothing left."""
    return any([find_last(chats), fill_gap(chats)])


def listen(chats):
    """Until the login changes or Synapse no longer takes it."""
    conn, since, tries, more, rest = chats.conn, None, 0, False, 0
    while not chats.stop.is_set():
        try:
            if since is None:
                same_person(conn)
                got, kept = sync(conn, None, 0, FIRST_FILTER), place()
                since = take(chats, got, None, counted=not kept)
                since, more = kept or since, True
            else:
                since = take(chats, sync(conn, since, 0 if more or not chats.ready else WAIT, FILTER), since)
                try:
                    more = time.monotonic() >= rest and catch_up(chats)
                except OSError:  # the past can wait, what's new can't
                    more, rest = False, time.monotonic() + REST
                if more:
                    chats.stop.wait(PAUSE)
            tries = 0
        except Exception as e:
            code, wait = api.errcode(e) if isinstance(e, urllib.error.HTTPError) else ("", 0)
            status = getattr(e, "code", 0)
            error = "refused" if status == 401 else "unreachable"
            if chats.stop.is_set():
                return
            if chats.error != error:
                print(f"chats: {type(e).__name__} {status or ''} {code}".rstrip(), flush=True)
            with _news:
                chats.error = error
                bump([])
            if error == "refused":
                return  # until you log in again
            if status == 400 and since:
                start_over()  # a Synapse that doesn't know where we were: it's a new one
                since = None
            tries += 1
            chats.stop.wait(min(max(RETRY * 2 ** min(tries - 1, 10), wait / 1000), RETRY_MOST))


def start_chats():
    """Listens with the login there is, and no longer with the one before.
    Without one there's no thread at all."""
    global _chats, _began
    conn = api.matrix()
    with _news:
        if _chats:
            _chats.stop.set()
        _chats = chats = Chats(conn) if conn else None
        _moved.clear()
        bump([])
        _began = _version  # a page that waited with the login before starts anew
    if chats:
        threading.Thread(target=listen, args=(chats,), name="chats", daemon=True).start()


# ------------------------------------------------------- what the page is told

def state():
    """(whether the list is complete, what's wrong: "", "refused" or "unreachable")."""
    with _news:
        return (_chats.ready, _chats.error) if _chats else (False, "")


def chat_list():
    """old: brought in, and goes_on: its bridge can open it. An old chat with a
    live one isn't listed, the live one says it's before it."""
    with _news:
        out = {"ready": bool(_chats and _chats.ready), "at": _version, "invites": len(_chats.invites) if _chats else 0, "chats": []}
        on = pairs()
        before = {live: old for old, live in on.items()}
        for room in _chats.rooms.values() if _chats else ():
            if room.id in on or room.hidden(_chats.rooms):
                continue
            c, old = room.shown(_chats.directs), before.get(room.id, "")
            if old and not c["last"] and not c["encrypted"]:
                c["last"] = _chats.rooms[old].shown(_chats.directs)["last"]
            out["chats"].append({**c, "old": room.old(), "before": old, "goes_on": room.old() and chats_before.may_go_on(room.id, c["direct"])})
    out["chats"].sort(key=lambda c: -(c["last"] or {}).get("time", 0))
    return out


def pairs():
    """{old chat: the live one it goes on in}"""
    with _news:
        known = chats_before.ids() if _chats else {}
        if not known:
            return {}
        live = {r.there(): r.id for r in _chats.rooms.values() if r.bridge and not r.hidden(_chats.rooms)}
        return {old: live[there] for old, there in known.items() if there in live and old in _chats.rooms and _chats.rooms[old].old()}


def both(room_id):
    """(the live chat, the old one before it or None), by either's id."""
    on = pairs()
    return (on[room_id], room_id) if room_id in on else (room_id, next((old for old, live in on.items() if live == room_id), None))


def bot_of(app):
    """The chat with an app's bridge itself."""
    with _news:
        return next((r.id for r in _chats.rooms.values() if r.bot() and r.app() == app), None) if _chats else None


def wait_for(true, seconds):
    with _news:
        return _news.wait_for(true, seconds)


def unread_chats():
    """The live ones with something unread, last from somebody who isn't you or a bridge."""
    with _news:
        return [r.shown(_chats.directs) for r in _chats.rooms.values() if r.unread and r.last and not r.last["mine"] and not r.is_bot(r.last["sender"])
                and not r.encrypted() and not r.bot() and not r.old() and not r.hidden(_chats.rooms)] if _chats and _chats.ready else []


def chat(room_id):
    """(its entry in the list, {user: (name, picture)}), or KeyError."""
    api.good(ROOM, room_id, "The chat")
    with _news:
        room = _chats.rooms.get(room_id) if _chats and _chats.ready else None
        if not room:
            raise KeyError("No such chat" if _chats and _chats.ready else "Your chats are still loading")
        return {**room.shown(_chats.directs), "old": room.old()}, dict(room.members)


def chat_names():
    """{chat: (the one it's shown as, its name, its app, whether it's an old one)}"""
    with _news:
        on = pairs()
        return {r.id: (s.id, s.name(), s.app(), s.old()) for r in _chats.rooms.values() for s in (_chats.rooms[on.get(r.id, r.id)],)} if _chats else {}


def chats_now():
    """(your own id there, [what the other apps need of each chat]), without the
    bridges' own. LookupError when Chats isn't connected, OSError while it's
    still reading the list."""
    with _news:
        if not _chats:
            raise LookupError("Chats isn't connected")
        if not _chats.ready:
            raise OSError("your chats are still loading")
        return _chats.me, [{**r.facts(_chats.directs), "muted": r.id in _chats.muted} for r in _chats.rooms.values() if not r.bot() and not r.hidden(_chats.rooms)]


def counted(first, last, me):
    """[(the chat, the day, yours, theirs)]: how many messages on these days,
    which are the days of the clock here."""
    metrics.need("texts")
    with _kept as db:
        return db.execute("SELECT room, day, SUM(CASE WHEN sender = ? THEN n ELSE 0 END), SUM(CASE WHEN sender = ? THEN 0 ELSE n END) FROM days WHERE day BETWEEN ? AND ? GROUP BY room, day", (me, me, first, last)).fetchall()


def counted_in(rooms, me):
    """The same of these chats, from the first day on."""
    metrics.need("texts")
    with _kept as db:
        return [row for room in rooms for row in db.execute("SELECT room, day, SUM(CASE WHEN sender = ? THEN n ELSE 0 END), SUM(CASE WHEN sender = ? THEN 0 ELSE n END) FROM days WHERE room = ? GROUP BY day", (me, me, room))]


def last_written(rooms):
    """{chat: (when you last wrote, when they did)}, in milliseconds, 0 for never."""
    with _kept as db:
        return {room: row for room in rooms if (row := db.execute("SELECT mine, theirs FROM sides WHERE room = ?", (room,)).fetchone())}


def calm():
    """{chat: up to which moment nobody in it waits for you}, as you said."""
    with _kept as db:
        return dict(db.execute("SELECT room, at FROM calm"))


def keep_calm(moments):
    """{chat: the moment, 0 to take it back}"""
    with _kept as db:
        for room, at in moments.items():
            db.execute("DELETE FROM calm WHERE room = ?", (room,))
            if at:
                db.execute("INSERT INTO calm VALUES (?, ?)", (room, at))


def was_read(room_id):
    """Yours to see at once: Synapse says so itself a moment later."""
    with _news:
        room = _chats.rooms.get(room_id) if _chats else None
        if room and (room.unread or room.mentions):
            room.unread = room.mentions = 0
            bump([room_id])


def news(after, wait):
    """The chats that changed after a version, waiting for the next if there are none."""
    global _waiting
    with _news:
        if not _began <= after <= _version:
            wait = 0
        elif _waiting >= LISTENERS:
            wait = min(wait, 2)
        _waiting += 1
        try:
            _news.wait_for(lambda: _version > after, wait)
        finally:
            _waiting -= 1
        reset = not _began <= after <= _version
        return {"at": _version, "reset": reset, "rooms": [] if reset else [r for r, v in _moved.items() if v > after]}
