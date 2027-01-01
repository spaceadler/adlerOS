"""Chats, over a Matrix server (Synapse) whose bridges bring in WhatsApp,
Instagram, Telegram, Signal and Discord: a chat's messages, sending one, its
photos and files, and search. The login is in chats_api.py, the list and the
one connection in chats_sync.py. It never deletes, leaves, invites or calls."""
import json
import re
import urllib.error
from concurrent.futures import ThreadPoolExecutor

from features import chats_api as api
from features import chats_sync
from features.chats_rooms import content_of, is_message, media_ref, relation, said, words

PAGE, PAGE_MOST, TRIES = 40, 100, 5
TEXT, KEY = 40000, 64  # bytes of a message (Matrix takes 64 KB with everything around it), letters of a reaction
FILE_MOST = 100 * 1024 * 1024
ANSWERED = 15  # messages that were answered, fetched for one page
SHOWN = ("m.room.message", "m.sticker", "m.reaction")
MIME = re.compile(r"[a-z]+/[a-z0-9][a-z0-9.+-]{0,100}")
# What may open in the page: pictures, sound and films that can't run anything.
INLINE = {"image/jpeg", "image/png", "image/apng", "image/gif", "image/webp", "image/avif",
          "video/mp4", "video/webm", "video/ogg", "video/quicktime",
          "audio/mp4", "audio/webm", "audio/aac", "audio/mpeg", "audio/ogg", "audio/wave", "audio/wav", "audio/x-wav", "audio/x-pn-wav", "audio/flac", "audio/x-flac", "audio/x-m4a"}
THUMBS = {"96": (96, 96, "crop"), "320": (320, 240, "scale"), "800": (800, 600, "scale")}


def chats_status():
    conn = api.matrix()
    ready, error = chats_sync.state()
    return {"connected": bool(conn), "url": conn["url"] if conn else api.found_matrix(), "user": conn["user"] if conn else "", "ready": ready, "error": error}


def chats_connect(user, password, url=""):
    before = api.connect(user, password, url)
    chats_sync.start_chats()
    api.log_out(before)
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
    info = content.get("info")
    info = info if isinstance(info, dict) else {}
    return {"media": media_ref(content.get("url")), "thumb": media_ref(info.get("thumbnail_url")), "name": words(content.get("filename"), 255) or words(content.get("body"), 255),
            "type": words(info.get("mimetype"), 100), "size": number(info.get("size")), "w": number(info.get("w")), "h": number(info.get("h")), "duration": number(info.get("duration"))}


def newest_edit(event, edits):
    """The content it was last changed to by whoever wrote it, or None."""
    given = ((event.get("unsigned") or {}).get("m.relations") or {}).get("m.replace")
    of = [e for e in (given, *edits) if isinstance(e, dict) and e.get("sender") == event.get("sender") and e.get("type", event["type"]) == event["type"] and isinstance(content_of(e).get("m.new_content"), dict)]
    return content_of(max(of, key=lambda e: (e.get("origin_server_ts") or 0, e.get("event_id") or "")))["m.new_content"] if of else None


def shown(event, people, me, edits=()):
    sender, c = event.get("sender") or "", content_of(event)
    new = newest_edit(event, edits)
    kind, text = said({**new, "m.relates_to": relation(c)} if new else c, event["type"] == "m.sticker")
    name, picture = people.get(sender, ("", ""))
    out = {"id": event.get("event_id"), "sender": sender, "name": name or sender[1:].split(":")[0], "picture": picture, "mine": sender == me, "time": event.get("origin_server_ts") or 0,
           "kind": kind, "text": text, "edited": bool(new), "reply": None, "file": None, "reactions": []}
    if kind in ("image", "video", "audio", "file", "sticker"):
        out["file"] = file_of(new or c)
    if kind == "location":
        out["place"] = words((new or c).get("geo_uri"), 200)
    return out


def grouped(reactions, people, me):
    """[{key, count, mine, who}] of reaction events to one message; the same one twice from somebody counts once."""
    keys = {}
    for e in reactions:
        keys.setdefault(words(relation(content_of(e)).get("key"), KEY), set()).add(e.get("sender") or "")
    return [{"key": k, "count": len(who), "mine": me in who, "who": sorted(people.get(w, ("", ""))[0] or w[1:].split(":")[0] for w in who)} for k, who in keys.items() if k]


def people_in(state, known):
    """{user: (name, picture)}: the chat's, and those who wrote these messages."""
    out = dict(known)
    for e in state or []:
        if e.get("type") == "m.room.member" and isinstance(e.get("state_key"), str):
            out[e["state_key"]] = (words(content_of(e).get("displayname"), 200), media_ref(content_of(e).get("avatar_url")))
    return out


def answered(room_id, ids, conn):
    """The messages that were answered and aren't on this page."""
    def one(event_id):
        try:
            return event_id, api.ask("GET", api.room_path(room_id, f"event/{api.part(event_id)}"), timeout=10, conn=conn)
        except (OSError, ValueError):
            return event_id, None
    if not ids:
        return {}
    with ThreadPoolExecutor(4) as pool:
        return {i: e for i, e in pool.map(one, ids) if e}


def dressed(room_id, events, state, known, conn):
    """Events, newest first, as the page's messages, and the reactions to
    messages that aren't among them: those are older, so they come first."""
    me, people = conn["user"], people_in(state, known)
    edits, reactions, by_id = {}, {}, {e.get("event_id"): e for e in events}
    for e in events:
        rel = relation(content_of(e))
        if rel.get("rel_type") == "m.replace":
            edits.setdefault(rel.get("event_id"), []).append(e)
        elif e.get("type") == "m.reaction" and rel.get("rel_type") == "m.annotation" and isinstance(rel.get("event_id"), str):
            reactions.setdefault(rel["event_id"], []).append(e)
    said_ones, replies = [e for e in events if is_message(e)], {}
    for e in said_ones:
        to = relation(content_of(e)).get("m.in_reply_to")
        to = to.get("event_id") if isinstance(to, dict) else None
        if isinstance(to, str) and api.EVENT.fullmatch(to) and not relation(content_of(e)).get("is_falling_back"):
            replies[e["event_id"]] = to
    missing = list(dict.fromkeys(to for to in replies.values() if to not in by_id))[:ANSWERED]
    by_id.update(answered(room_id, missing, conn))
    out = []
    for e in said_ones:
        m = shown(e, people, me, edits.get(e["event_id"], ()))
        if e["event_id"] in replies:
            to = by_id.get(replies[e["event_id"]])
            old = shown(to, people, me, edits.get(to.get("event_id"), ())) if to and is_message(to) else {}
            m["reply"] = {"id": replies[e["event_id"]], "name": old.get("name", ""), "mine": old.get("mine", False), "kind": old.get("kind", ""), "text": old.get("text", "")[:300]}
        m["reactions"] = grouped(reactions.pop(e["event_id"], ()), people, me)
        out.append(m)
    return out, {to: got for to, es in reactions.items() if (got := grouped(es, people, me))}


def chat_messages(room_id, before="", after="", most=PAGE):
    """A page of a chat, newest first: the latest, or those before a place
    (older) or after one (newer, when it was opened in the middle)."""
    conn, (entry, known) = connected(), chats_sync.chat(room_id)
    if entry["encrypted"]:
        return {"room": room_id, "encrypted": True, "messages": [], "older": "", "newer": "", "late": {}}
    at, events, state = before or after, [], []
    if at:
        api.good(api.TOKEN, at, "The place")
    way, which = "f" if after and not before else "b", json.dumps({"types": SHOWN, "lazy_load_members": True, "include_redundant_members": True})
    for _ in range(TRIES):  # a page can be all reactions, or empty
        got = api.ask("GET", api.room_path(room_id, "messages"), {"dir": way, "limit": max(1, min(most, PAGE_MOST)), "filter": which, **({"from": at} if at else {})}, conn=conn)
        events += got.get("chunk") or []
        state += got.get("state") or []
        on = got.get("end") or ""
        on = "" if on == at else on
        if not on or any(is_message(e) for e in events):
            break
        at = on
    if way == "f":
        events.reverse()
    messages, late = dressed(room_id, events, state, known, conn)
    return {"room": room_id, "encrypted": False, "messages": messages, "older": on if way == "b" else "", "newer": on if way == "f" else "", "late": late}


def chat_around(room_id, event_id, most=PAGE):
    """A message (found by search) with what was said around it."""
    conn, (entry, known) = connected(), chats_sync.chat(room_id)
    api.good(api.EVENT, event_id, "The message")
    if entry["encrypted"]:
        return {"room": room_id, "encrypted": True, "messages": [], "older": "", "newer": "", "late": {}}
    got = api.ask("GET", api.room_path(room_id, f"context/{api.part(event_id)}"),
                  {"limit": max(2, min(most, PAGE_MOST)), "filter": json.dumps({"types": SHOWN, "lazy_load_members": True, "include_redundant_members": True})}, conn=conn)
    events = [*reversed(got.get("events_after") or []), *([got["event"]] if isinstance(got.get("event"), dict) else []), *(got.get("events_before") or [])]
    messages, late = dressed(room_id, events, got.get("state"), known, conn)
    return {"room": room_id, "encrypted": False, "messages": messages, "older": got.get("start") or "", "newer": got.get("end") or "", "late": late}


def connected():
    conn = api.matrix()
    if not conn:
        raise LookupError("Chats isn't connected")
    return conn


# ------------------------------------------------------------------ sending

def put_event(room_id, kind, content, txn):
    """txn: the page's own id for this one message. Synapse gives the same
    answer to the same id, so sending it again after a lost answer is safe."""
    conn, (entry, _) = connected(), chats_sync.chat(room_id)
    if entry["encrypted"]:
        raise ValueError("This chat is encrypted. Write in it with Element.")
    api.good(api.TXN, txn, "The message's own id")
    got = api.ask("PUT", api.room_path(room_id, f"send/{kind}/{txn}"), body=content, conn=conn)
    return {"ok": True, "id": got.get("event_id") or ""}


def replying(event_id):
    return {"m.relates_to": {"m.in_reply_to": {"event_id": api.good(api.EVENT, event_id, "The message it answers")}}} if event_id else {}


def send_text(room_id, text, reply, txn):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("There's nothing in it.")
    if len(text.encode("utf-8", "replace")) > TEXT:
        raise ValueError("That's too long for one message.")
    return put_event(room_id, "m.room.message", {"msgtype": "m.text", "body": text, "m.mentions": {}, **replying(reply)}, txn)


def send_reaction(room_id, event_id, key, txn):
    api.good(api.EVENT, event_id, "The message")
    if not isinstance(key, str) or not key.strip() or len(key) > KEY:
        raise ValueError("Pick a reaction.")
    try:
        return put_event(room_id, "m.reaction", {"m.relates_to": {"rel_type": "m.annotation", "event_id": event_id, "key": key.strip()}}, txn)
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


def send_file(room_id, source, length, name, mime, txn, caption="", reply="", sizes=None):
    """A photo or a file, passed on to Synapse as it arrives and then sent to
    the chat. sizes: {w, h, duration} as the page measured them."""
    conn, (entry, _) = connected(), chats_sync.chat(room_id)
    if entry["encrypted"]:
        raise ValueError("This chat is encrypted. Write in it with Element.")
    api.good(api.TXN, txn, "The message's own id")
    if not isinstance(name, str) or not 0 < len(name) <= 255 or not name.isprintable() or "/" in name:
        raise ValueError("a file name")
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
    return put_event(room_id, "m.room.message", {"msgtype": f"m.{kind}", "body": caption.strip() or name, "filename": name, "url": uri, "info": info, "m.mentions": {}, **answer}, txn)


def mark_read(room_id, event_id, quiet=False):
    """Read up to here. quiet: the others aren't told (and nor is the app behind the bridge)."""
    api.good(api.EVENT, event_id, "The message")
    api.ask("POST", api.room_path(room_id, "read_markers"), body={"m.fully_read": event_id, "m.read.private" if quiet else "m.read": event_id})
    chats_sync.was_read(room_id)
    return {"ok": True}


# ----------------------------------------------------------- photos, and search

def open_media(ref, width="", byte_range=""):
    """A photo or a file, still open; width: a small one of a photo."""
    found = api.MEDIA.fullmatch(ref)
    if not found or width and width not in THUMBS:
        raise ValueError("no such file")
    where, query = f"{api.part(found[1])}/{found[2]}", None
    if width:
        w, h, method = THUMBS[width]
        query = {"width": w, "height": h, "method": method}
    return api.ask_open("GET", f"client/v1/media/{'thumbnail' if width else 'download'}/{where}", query, headers={"Accept": "*/*", **({"Range": byte_range} if byte_range else {})}, timeout=60)


def chats_search(q, room_id="", at=""):
    """Messages with these words, newest first, by Synapse's own search."""
    conn, which = connected(), {"types": ["m.room.message"], "limit": 30}
    if room_id:
        which["rooms"] = [api.good(api.ROOM, room_id, "The chat")]
    if at:
        api.good(api.TOKEN, at, "The place")
    if not q.strip():
        raise ValueError("What to look for?")
    got = api.ask("POST", "client/v3/search", {"next_batch": at} if at else None, {"search_categories": {"room_events": {
        "search_term": q.strip()[:200], "keys": ["content.body"], "order_by": "recent", "filter": which,
        "event_context": {"before_limit": 0, "after_limit": 0, "include_profile": True}}}}, timeout=60, conn=conn)
    found, names, out, seen = ((got.get("search_categories") or {}).get("room_events") or {}), chats_sync.chat_names(), [], set()
    for r in found.get("results") or []:
        e = r.get("result") or {}
        profiles = (r.get("context") or {}).get("profile_info") or {}
        people = {u: (words(p.get("displayname"), 200), media_ref(p.get("avatar_url"))) for u, p in profiles.items() if isinstance(p, dict)}
        rel, event_id, edit = relation(content_of(e)), e.get("event_id"), False
        if rel.get("rel_type") == "m.replace" and isinstance(content_of(e).get("m.new_content"), dict):
            # An edit is a message of its own there: shown as the one it changed.
            e, event_id, edit = {**e, "content": content_of(e)["m.new_content"]}, rel.get("event_id"), True
        if event_id in seen or not is_message(e):
            continue
        seen.add(event_id)
        name, app, old = names.get(e.get("room_id"), ("", "", False))
        m = shown(e, people, conn["user"])
        out.append({**{k: m[k] for k in ("sender", "name", "picture", "mine", "time", "kind", "text", "file")}, "id": event_id, "edited": edit or m["edited"],
                    "room": e.get("room_id") or "", "chat": name, "app": app, "archived": old})
    return {"results": out, "count": found.get("count") or 0, "words": [w for w in found.get("highlights") or [] if isinstance(w, str)], "next": found.get("next_batch") or ""}
