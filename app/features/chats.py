"""Chats, over a Matrix server (Synapse) whose bridges bring in WhatsApp,
Instagram, Telegram, Signal and Discord: a chat's messages, sending one, its
photos and files, and search. The login is in chats_api.py, the list and the
one connection in chats_sync.py, and what others wrote is made safe in
chats_clean.py. It never deletes, leaves, invites or calls, and never fetches
an address that's in a message."""
import json
import secrets
import urllib.error
from concurrent.futures import ThreadPoolExecutor

from features import chats_api as api
from features import chats_before, chats_sync
from features.chats_clean import EVENT, GEO, MEDIA, MIME, ROOM, as_count, as_dict, as_list, events, media_ref, plain, relation, reply_to, safe_name
from features.chats_rooms import COMMAND, app_name, is_message, new_content, person, said

PAGE, PAGE_MOST, TRIES = 40, 100, 5
TEXT, KEY = 40000, 64  # bytes of a message (Matrix takes 64 KB with everything around it), letters of a reaction
FILE_MOST, MEDIA_MOST, THUMB_MOST = 100 * 1024 * 1024, 300 * 1024 * 1024, 20 * 1024 * 1024  # sent, opened, and a small picture
WHO_MOST = 50  # names told of a reaction
ANSWERED = 15  # messages that were answered, fetched for one page
SHOWN = ("m.room.message", "m.sticker", "m.reaction")
# What may open in the page: pictures, sound and films that can't run anything.
INLINE = {"image/jpeg", "image/png", "image/apng", "image/gif", "image/webp", "image/avif",
          "video/mp4", "video/webm", "video/ogg", "video/quicktime",
          "audio/mp4", "audio/webm", "audio/aac", "audio/mpeg", "audio/ogg", "audio/wave", "audio/wav", "audio/x-wav", "audio/x-pn-wav", "audio/flac", "audio/x-flac", "audio/x-m4a"}
THUMBS = {"96": (96, 96, "crop"), "320": (320, 240, "scale"), "800": (800, 600, "scale")}


# Yours for Chats, all off to begin with. tell_text: notifications say what a
# message says. quiet: nobody sees that you've read something. tell_waiting: one
# in the evening says who's waiting for you.
CHOICES = ("tell_text", "quiet", "tell_waiting")


def chats_status():
    conn = api.matrix()
    ready, error = chats_sync.state()
    return {"connected": bool(conn), "url": conn["url"] if conn else api.found_matrix(), "user": conn["user"] if conn else "", "ready": ready, "error": error,
            **{k: bool(conn) and conn.get(k) is True for k in CHOICES}}


def chats_connect(user, password, url=""):
    before = api.connect(user, password, url)
    chats_sync.start_chats()
    api.log_out(before)
    return chats_status()


def chats_choose(given):
    api.change(**{k: given[k] is True for k in CHOICES if k in given})
    return chats_status()


def chats_disconnect():
    """What was counted stays, and goes on if the same person logs in again."""
    before = api.disconnect()
    chats_sync.start_chats()
    api.log_out(before)
    return chats_status()


# ------------------------------------------------------------- a chat's messages

def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < 1e13 else None


def file_of(content):
    """A message's file, by its reference for /api/chats/media/. "" in media: it can't be shown (encrypted, or gone)."""
    info = as_dict(content.get("info"))
    mime = info.get("mimetype")
    return {"media": media_ref(content.get("url")), "thumb": media_ref(info.get("thumbnail_url")), "name": safe_name(content.get("filename")) or safe_name(content.get("body")) or "file",
            "type": mime if isinstance(mime, str) and MIME.fullmatch(mime) else "", "size": number(info.get("size")), "w": number(info.get("w")), "h": number(info.get("h")), "duration": number(info.get("duration"))}


def newest_edit(event, edits):
    """The content it was last changed to by whoever wrote it, or None."""
    of = [e for e in (event.get("edit"), *edits) if new_content(e, event)]
    return new_content(max(of, key=lambda e: (e["origin_server_ts"], e["event_id"])), event) if of else None


def name_in(people, user):
    return people.get(user, ("", ""))[0] or user[1:].split(":")[0]


def shown(event, people, me, edits=()):
    sender, new = event["sender"], newest_edit(event, edits)
    c = new or event["content"]
    kind, text = said(c, event["type"] == "m.sticker")
    out = {"id": event["event_id"], "sender": sender, "name": name_in(people, sender), "picture": people.get(sender, ("", ""))[1], "mine": sender == me, "time": event["origin_server_ts"],
           "kind": kind, "text": text, "edited": bool(new), "reply": None, "file": None, "reactions": []}
    if kind in ("image", "video", "audio", "file", "sticker"):
        out["file"] = file_of(c)
    if kind == "location":
        place = c.get("geo_uri")
        out["place"] = place.split(";")[0] if isinstance(place, str) and GEO.fullmatch(place.split(";")[0]) else ""
    return out


def grouped(reactions, people, me):
    """[{key, count, mine, who}] of reaction events to one message; the same one twice from somebody counts once."""
    keys = {}
    for e in reactions:
        keys.setdefault(relation(e["content"])[2], set()).add(e["sender"])
    return [{"key": k, "count": len(who), "mine": me in who, "who": sorted(name_in(people, w) for w in who)[:WHO_MOST]} for k, who in keys.items() if k]


def people_in(state, known):
    """{user: (name, picture)}: the chat's, and those who wrote these messages."""
    return {**known, **{e["state_key"]: person(e["content"]) for e in state if e["type"] == "m.room.member" and "state_key" in e}}


def answered(room_id, ids, conn):
    """The messages that were answered and aren't on this page."""
    def one(event_id):
        try:
            return event_id, next(iter(events([api.ask("GET", api.room_path(room_id, f"event/{api.part(event_id)}"), timeout=10, conn=conn)])), None)
        except (OSError, ValueError):
            return event_id, None
    if not ids:
        return {}
    with ThreadPoolExecutor(4) as pool:
        return {i: e for i, e in pool.map(one, ids) if e}


def dressed(room_id, some, state, known, conn):
    """Events, newest first, as the page's messages, and the reactions to
    messages that aren't among them: those are older, so they come first. A
    message shows what it answers and no further, so answers in a circle end."""
    me, people = conn["user"], people_in(state, known)
    edits, reactions, by_id = {}, {}, {e["event_id"]: e for e in some}
    for e in some:
        how, to, _ = relation(e["content"])
        if how == "m.replace" and to:
            edits.setdefault(to, []).append(e)
        elif e["type"] == "m.reaction" and how == "m.annotation" and to:
            reactions.setdefault(to, []).append(e)
    said_ones = [e for e in some if is_message(e)]
    replies = {e["event_id"]: to for e in said_ones if (to := reply_to(e["content"]))}
    missing = list(dict.fromkeys(to for to in replies.values() if to not in by_id))[:ANSWERED]
    by_id.update(answered(room_id, missing, conn))
    out = []
    for e in said_ones:
        m = shown(e, people, me, edits.get(e["event_id"], ()))
        if e["event_id"] in replies:
            to = by_id.get(replies[e["event_id"]])
            old = shown(to, people, me, edits.get(to["event_id"], ())) if to and is_message(to) else {}
            m["reply"] = {"id": replies[e["event_id"]], "name": old.get("name", ""), "mine": old.get("mine", False), "kind": old.get("kind", ""), "text": old.get("text", "")[:300]}
        m["reactions"] = grouped(reactions.pop(e["event_id"], ()), people, me)
        out.append(m)
    return out, {to: got for to, es in reactions.items() if (got := grouped(es, people, me))}


def read_on(conn, room_id, way, at, most, wanted=is_message, types=SHOWN):
    """(events in the way they're read, state, where to go on or "")."""
    some, state, which = [], [], json.dumps({"types": types, "lazy_load_members": True, "include_redundant_members": True})
    for _ in range(TRIES):  # a page can be all reactions, or empty
        got = api.ask("GET", api.room_path(room_id, "messages"), {"dir": way, "limit": max(1, min(most, PAGE_MOST)), "filter": which, **({"from": at} if at else {})}, conn=conn)
        some += events(got.get("chunk"))
        state += events(got.get("state"))
        on = got.get("end") or ""
        on = "" if on == at else on
        if not on or any(wanted(e) for e in some):
            break
        at = on
    return some, state, on


def context(conn, room_id, event_id, most, types=SHOWN):
    """(events newest first, state, the places before and after them) around a message, or None."""
    try:
        got = api.ask("GET", api.room_path(room_id, f"context/{api.part(event_id)}"),
                      {"limit": max(2, min(most, PAGE_MOST)), "filter": json.dumps({"types": types, "lazy_load_members": True, "include_redundant_members": True})}, conn=conn)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return [*reversed(events(got.get("events_after"))), *events([got.get("event")]), *events(got.get("events_before"))], events(got.get("state")), got.get("start") or "", got.get("end") or ""


def as_one(room_id, parts, older, newer, conn):
    """A page of a live chat and the old one before it. old: what the old one
    has can be read and not answered."""
    messages, late = [], {}
    for room, some, state in parts:
        if room != room_id:
            some = chats_before.reacted(conn, room, some)
        got, more = dressed(room, some, state, chats_sync.chat(room)[1], conn) if some else ([], {})
        late.update(more)
        for m in got:
            m["old"] = room != room_id
            at = next((i for i, x in enumerate(messages) if x["time"] < m["time"]), len(messages)) if m["old"] else len(messages)
            messages.insert(at, m)
    return {"room": room_id, "encrypted": False, "messages": messages, "older": older, "newer": newer, "late": late}


def chat_messages(room_id, before="", after="", most=PAGE):
    """A page of a chat, newest first: the latest, or those before a place
    (older) or after one (newer, when it was opened in the middle)."""
    conn, (entry, known) = connected(), chats_sync.chat(room_id)
    if entry["encrypted"]:
        return {"room": room_id, "encrypted": True, "messages": [], "older": "", "newer": "", "late": {}}
    if before or after:
        api.good(api.TOKEN, before or after, "The place")
    live, old = chats_sync.both(room_id)
    if old:
        return as_one(live, *chats_before.read(conn, live, old, before, after, max(1, min(most, PAGE_MOST)), read_on), conn)
    way = "f" if after and not before else "b"
    some, state, on = (chats_before.past if entry["old"] else lambda page, *a: page(*a))(read_on, conn, room_id, way, before or after, most)
    if way == "f":
        some.reverse()
    if entry["old"]:
        some = chats_before.reacted(conn, room_id, some)
    messages, late = dressed(room_id, some, state, known, conn)
    return {"room": room_id, "encrypted": False, "messages": messages, "older": on if way == "b" else "", "newer": on if way == "f" else "", "late": late}


def chat_around(room_id, event_id, most=PAGE):
    """A message (found by search) with what was said around it."""
    conn, (entry, known) = connected(), chats_sync.chat(room_id)
    api.good(EVENT, event_id, "The message")
    if entry["encrypted"]:
        return {"room": room_id, "encrypted": True, "messages": [], "older": "", "newer": "", "late": {}}
    live, old = chats_sync.both(room_id)
    if old:
        return as_one(live, *chats_before.around(conn, live, old, event_id, most, read_on, context), conn)
    got = context(conn, room_id, event_id, most, *([chats_before.MESSAGES] if entry["old"] else []))
    if not got:
        raise KeyError("No such message")
    some, state, older, newer = got
    if entry["old"]:
        some = chats_before.reacted(conn, room_id, some)
    messages, late = dressed(room_id, some, state, known, conn)
    return {"room": room_id, "encrypted": False, "messages": messages, "older": older, "newer": newer, "late": late}


def connected():
    conn = api.matrix()
    if not conn:
        raise LookupError("Chats isn't connected")
    return conn


# ------------------------------------------------------------------ sending

class ToBot(ValueError):
    """What's being sent is a command to a bridge, and nobody said that it may be."""


def may_send(room_id, txn, words="", bot=False):
    """The login, if this may be sent there. A bridge obeys what's written in
    its own chat, and in any chat what starts with its word (!wa): it can log
    you out or delete chats. So that needs bot, which the page sends after asking."""
    conn, (entry, _) = connected(), chats_sync.chat(room_id)
    if entry["encrypted"]:
        raise ValueError("This chat is encrypted. Write in it with Element.")
    if entry["old"]:
        raise ValueError("This is an old chat. Go on with it first, then write.")
    api.good(api.TXN, txn, "The message's own id")
    if bot is not True and (entry["bot"] or COMMAND.search(words)):
        raise ToBot("The bridge takes this for a command.")
    return conn


def put_event(conn, room_id, kind, content, txn):
    """txn: the page's own id for this one message. Synapse gives the same
    answer to the same id, so sending it again after a lost answer is safe."""
    got = api.ask("PUT", api.room_path(room_id, f"send/{kind}/{txn}"), body=content, conn=conn)
    return {"ok": True, "id": got.get("event_id") or ""}


def replying(event_id):
    return {"m.relates_to": {"m.in_reply_to": {"event_id": api.good(EVENT, event_id, "The message it answers")}}} if event_id else {}


def send_text(room_id, text, reply, txn, bot=False):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("There's nothing in it.")
    if len(text.encode("utf-8", "replace")) > TEXT:
        raise ValueError("That's too long for one message.")
    conn = may_send(room_id, txn, text, bot)
    return put_event(conn, room_id, "m.room.message", {"msgtype": "m.text", "body": text, "m.mentions": {}, **replying(reply)}, txn)


def send_reaction(room_id, event_id, key, txn, bot=False):
    api.good(EVENT, event_id, "The message")
    if not isinstance(key, str) or not key.strip() or len(key) > KEY:
        raise ValueError("Pick a reaction.")
    conn = may_send(room_id, txn, bot=bot)
    try:
        return put_event(conn, room_id, "m.reaction", {"m.relates_to": {"rel_type": "m.annotation", "event_id": event_id, "key": key.strip()}}, txn)
    except urllib.error.HTTPError as e:
        if e.code == 400 and api.errcode(e)[0] == "M_DUPLICATE_ANNOTATION":
            return {"ok": True, "id": ""}  # it's there already
        raise


class Some:
    """The next so many bytes of a request, and not one more."""
    def __init__(self, source, length):
        self.source, self.left = source, length

    def read(self, most=-1):
        got = self.source.read(min(self.left, most) if most is not None and most >= 0 else self.left) if self.left else b""
        if self.left and not got:
            raise OSError("the upload stopped part-way")
        self.left -= len(got)
        return got


def send_file(room_id, source, length, name, mime, txn, caption="", reply="", sizes=None, bot=False):
    """A photo or a file, passed on to Synapse as it arrives and then sent to
    the chat. sizes: {w, h, duration} as the page measured them."""
    name = safe_name(name)
    if not name:
        raise ValueError("a file name")
    conn = may_send(room_id, txn, f"{caption}\n{name}", bot)
    if len(caption.encode("utf-8", "replace")) > TEXT:
        raise ValueError("That's too long for one message.")
    answer = replying(reply)
    mime = mime if MIME.fullmatch(mime) else "application/octet-stream"
    uri = api.ask("POST", "media/v3/upload", {"filename": name}, body=Some(source, length), headers={"Content-Type": mime, "Content-Length": str(length)}, timeout=300, conn=conn).get("content_uri")
    if not media_ref(uri):
        raise api.NotMatrix
    kind = mime.split("/")[0]
    kind = kind if mime in INLINE else "file"
    info = {"mimetype": mime, "size": length, **{k: v for k, v in (sizes or {}).items() if v}}
    return put_event(conn, room_id, "m.room.message", {"msgtype": f"m.{kind}", "body": caption.strip() or name, "filename": name, "url": uri, "info": info, "m.mentions": {}, **answer}, txn)


def go_on(room_id):
    """{room}: the live chat of an old one, opened by its bridge if need be."""
    conn = connected()
    return chats_before.go_on(room_id, lambda bot, words: put_event(conn, bot, "m.room.message", {"msgtype": "m.text", "body": words, "m.mentions": {}}, secrets.token_hex(16)))


def mark_read(room_id, event_id, quiet=False):
    """Read up to here. quiet: the others aren't told (and nor is the app behind the bridge)."""
    api.good(EVENT, event_id, "The message")
    conn = connected()
    quiet = quiet or conn.get("quiet") is True
    api.ask("POST", api.room_path(room_id, "read_markers"), body={"m.fully_read": event_id, "m.read.private" if quiet else "m.read": event_id}, conn=conn)
    chats_sync.was_read(room_id)
    return {"ok": True}


# ----------------------------------------------------------- photos, and search

class Passed:
    """Synapse's answer, cut off when it's bigger than it may be."""
    def __init__(self, answer, most):
        self.answer, self.headers, self.status, self.left = answer, answer.headers, answer.status, most

    def read(self, most):
        got = self.answer.read(min(most, self.left))
        self.left -= len(got)
        return got

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.answer.close()


def open_media(ref, width="", byte_range=""):
    """A photo or a file, still open; width: a small one of a photo. Only what
    lies in your own Synapse: for another server's it would go and ask there."""
    conn, found = connected(), MEDIA.fullmatch(ref)
    if not found or found[1] != conn["user"].split(":", 1)[1] or width and width not in THUMBS:
        raise ValueError("no such file")
    where, query, most = f"{api.part(found[1])}/{found[2]}", None, THUMB_MOST if width else MEDIA_MOST
    if width:
        w, h, method = THUMBS[width]
        query = {"width": w, "height": h, "method": method}
    r = api.ask_open("GET", f"client/v1/media/{'thumbnail' if width else 'download'}/{where}", query, headers={"Accept": "*/*", **({"Range": byte_range} if byte_range else {})}, timeout=60, conn=conn)
    if (r.length or 0) > most:
        r.close()
        raise ValueError("That file is too big to open here.")
    return Passed(r, most)


def media_name(headers):
    """The name to save it under."""
    try:
        return safe_name(headers.get_filename()) or "file"
    except (ValueError, LookupError, TypeError):
        return "file"


def chats_search(q, room_id="", at=""):
    """Messages with these words, newest first, by Synapse's own search."""
    conn, which = connected(), {"types": ["m.room.message"], "limit": 30}
    if room_id:
        which["rooms"] = [r for r in chats_sync.both(api.good(ROOM, room_id, "The chat")) if r]
    if at:
        api.good(api.TOKEN, at, "The place")
    if not q.strip():
        raise ValueError("What to look for?")
    got = api.ask("POST", "client/v3/search", {"next_batch": at} if at else None, {"search_categories": {"room_events": {
        "search_term": q.strip()[:200], "keys": ["content.body"], "order_by": "recent", "filter": which,
        "event_context": {"before_limit": 0, "after_limit": 0, "include_profile": True}}}}, timeout=60, conn=conn)
    found, names, out, seen = as_dict(as_dict(got.get("search_categories")).get("room_events")), chats_sync.chat_names(), [], set()
    for r in map(as_dict, as_list(found.get("results"))):
        for e in events([r.get("result")]):
            people = {u: person(as_dict(p)) for u, p in as_dict(as_dict(r.get("context")).get("profile_info")).items()}
            how, to, _ = relation(e["content"])
            edit = bool(how == "m.replace" and to and isinstance(e["content"].get("m.new_content"), dict))
            if edit:  # an edit is a message of its own there: shown as the one it changed
                e = {**e, "content": {k: v for k, v in e["content"]["m.new_content"].items() if k != "m.relates_to"}, "event_id": to}
            if e["event_id"] in seen or not is_message(e) or not chats_before.only_there(conn, e.get("room_id"), e, read_on):
                continue
            seen.add(e["event_id"])
            room, name, app, old = names.get(e.get("room_id"), (e.get("room_id") or "", "", "", False))
            m = shown(e, people, conn["user"])
            out.append({**{k: m[k] for k in ("id", "sender", "name", "picture", "mine", "time", "kind", "text", "file")}, "edited": edit or m["edited"],
                        "room": room, "chat": name, "app": app, "app_name": app_name(app), "archived": old})
    on = found.get("next_batch")
    return {"results": out, "count": as_count(found.get("count")), "words": [w for w in map(plain, as_list(found.get("highlights"))) if w], "next": on if isinstance(on, str) else ""}
