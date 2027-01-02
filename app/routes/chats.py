"""Chats: WhatsApp, Instagram, Telegram, Signal and Discord in one window, over
Matrix. Its list, a chat's messages and files, sending, and search."""
import urllib.error
import urllib.parse

from web.router import get, post, put
from web.upstream import Upstream, asks, content_type

from features.chats import (FILE_MOST, INLINE, ToBot, chat_around, chat_messages, chats_connect, chats_disconnect, chats_choose, chats_search, chats_status, go_on, mark_read, media_name, open_media, send_file,
                            send_reaction, send_text)
from features.chats_api import NotMatrix, errcode
from features.chats_people import days, not_waiting, person, say_who, waiting, who_is
from features.chats_sync import chat_list, news

SYNAPSE = Upstream("Matrix", "matrix", "Chats isn't connected", status=chats_status, passed_on=(400, 403, 404, 413, 429), missing=True)
WAITING = 6  # people in Your Day
LONGEST = 25  # seconds a question for news is held


def number(text, most, default=0):
    return min(int(text), most) if text.isascii() and text.isdigit() and len(text) < 16 else default


@get("/api/chats/status")
def status(req):
    return req.send_json(200, chats_status())


@post("/api/chats/connect")
def connect(req):
    """{user, password, url?}: logs in once; only the token it gives is kept."""
    b = req.body
    try:
        return req.send_json(200, chats_connect(str(b.get("user") or "").strip(), str(b.get("password") or ""), str(b.get("url") or "")))
    except urllib.error.HTTPError as e:
        code, wait = errcode(e)
        if e.code == 429:
            return req.send_json(429, {"error": f"Too many tries. Wait {max(1, round(wait / 1000))} seconds." if wait else "Too many tries. Wait a little."})
        said = {401: "Matrix refused that name or password.", 403: "Matrix refused that name or password.", 404: "Something answers there, but it isn't Matrix."}
        return req.send_json(400 if e.code in said else 502, {"error": said.get(e.code) or ("That address sends on to another one. Give the one it ends up at in your browser." if 300 <= e.code < 400 else f"Matrix said {e.code}.")})
    except NotMatrix:
        return req.send_json(502, {"error": "Something answers there, but it isn't Matrix."})
    except OSError:
        return req.send_json(502, {"error": "Matrix didn't answer at that address."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})


@post("/api/chats/disconnect", body=0)
def disconnect(req):
    """Ends the token and forgets it. The chats stay in Matrix."""
    return req.send_json(200, chats_disconnect())


@post("/api/chats/settings")
@asks(SYNAPSE)
def settings(req):
    """{tell_text?, quiet?, tell_waiting?}: whether notifications say what a
    message says, whether the others aren't told that you've read something,
    and whether the evening says who's waiting for you."""
    return req.send_json(200, chats_choose(req.body))


@get("/api/chats/list")
@asks(SYNAPSE)
def listed(req):
    """{ready, at, invites, chats}: the old ones brought in are among them, or before the live one they go on in."""
    if not chats_status()["connected"]:
        raise LookupError
    return req.send_json(200, chat_list())


@get("/api/chats/news")
@asks(SYNAPSE)
def changes(req):
    """?after=<at>: {at, reset, rooms}, as soon as a chat changes, or after 25 seconds."""
    if not chats_status()["connected"]:
        raise LookupError
    return req.send_json(200, news(number(req.arg("after"), 10 ** 15), number(req.arg("wait"), LONGEST, LONGEST)))


@get("/api/chats/messages")
@asks(SYNAPSE)
def messages(req):
    """?room=&before=|after=&n=: newest first."""
    return req.send_json(200, chat_messages(req.arg("room"), req.arg("before"), req.arg("after"), number(req.arg("n"), 100, 40)))


@get("/api/chats/around")
@asks(SYNAPSE)
def around(req):
    """?room=&id=&n=: a message and what was said before and after it."""
    return req.send_json(200, chat_around(req.arg("room"), req.arg("id"), number(req.arg("n"), 100, 40)))


@get("/api/chats/search")
@asks(SYNAPSE)
def search(req):
    """?q=&room=&at=: in every chat, or in one."""
    return req.send_json(200, chats_search(req.arg("q"), req.arg("room"), req.arg("at")))


@get("/api/chats/media/")
@asks(SYNAPSE)
def media(req):
    """/api/chats/media/<server>/<id>?w=96|320|800&download=1. Only pictures,
    films and sound open in the page; the rest is a download."""
    with open_media(req.rest, req.arg("w"), req.headers.get("Range") or "") as r:
        kind = content_type(r)
        inline = kind in INLINE and req.arg("download") != "1"
        name = f"attachment; filename*=UTF-8''{urllib.parse.quote(media_name(r.headers), safe='')}"
        req.pass_on(r, kind if kind in INLINE else "application/octet-stream", status=r.status, copy=("Content-Length", "Content-Range", "Accept-Ranges"),
                    disposition="inline" if inline else name, cache="private, max-age=86400")


# ---------------------------------------- whose a chat is, and who's waiting

@get("/api/chats/who")
@asks(SYNAPSE)
def who(req):
    """?room=: the contact across in a chat, or who it could be."""
    return req.send_json(200, who_is(req.arg("room")))


@post("/api/chats/who")
@asks(SYNAPSE)
def say(req):
    """{room, person}: a contact's id, "" for none of them, null to take back what you said."""
    if "person" not in req.body:
        raise ValueError("Which contact?")
    return req.send_json(200, say_who(req.body.get("room"), req.body["person"]))


@get("/api/chats/person")
@asks(SYNAPSE)
def of_person(req):
    """?id=: a contact's chats in every app, and how many messages in each year."""
    return req.send_json(200, person(req.arg("id")[:300]))


@get("/api/chats/days")
@asks(SYNAPSE)
def on_days(req):
    """?from=&to=: how many messages with whom. Not a part of /api/lookback,
    which an AI may ask."""
    return req.send_json(200, days(req.arg("from"), req.arg("to")))


@get("/api/chats/waiting")
@asks(SYNAPSE)
def waits(req):
    """Who wrote last and has no answer yet, a few at most."""
    return req.send_json(200, {"items": waiting()[:WAITING]})


@post("/api/chats/waiting")
@asks(SYNAPSE)
def calm(req):
    """{room, until}: nobody waits there until they write again; until is the time it was shown with, 0 to take it back."""
    return req.send_json(200, not_waiting(req.body.get("room"), req.body.get("until")))


def sending(req, send):
    """A bridge's command that nobody said may go: 409 and bot, so the page asks and sends it again with bot."""
    try:
        return req.send_json(200, send())
    except ToBot as e:
        return req.send_json(409, {"error": str(e), "bot": True})


@post("/api/chats/send", body=262144)
@asks(SYNAPSE)
def send(req):
    """{room, text, txn, reply?, bot?}: txn is the page's own id for this message, the same when it tries again."""
    b = req.body
    return sending(req, lambda: send_text(b.get("room"), b.get("text"), b.get("reply"), b.get("txn"), b.get("bot") is True))


@post("/api/chats/react")
@asks(SYNAPSE)
def react(req):
    """{room, id, key, txn, bot?}"""
    b = req.body
    return sending(req, lambda: send_reaction(b.get("room"), b.get("id"), b.get("key"), b.get("txn"), b.get("bot") is True))


@post("/api/chats/go-on")
@asks(SYNAPSE)
def goes_on(req):
    """{room}: an old chat. Gives the live one, which its bridge opens if there's none."""
    return req.send_json(200, go_on(req.body.get("room")))


@post("/api/chats/read")
@asks(SYNAPSE)
def read(req):
    """{room, id, quiet?}: read up to this message."""
    b = req.body
    return req.send_json(200, mark_read(b.get("room"), b.get("id"), b.get("quiet") is True))


@put("/api/chats/file")
@asks(SYNAPSE)
def file(req):
    """?room=&name=&txn=&caption=&reply=&w=&h=&duration=&bot=1, the file as the body, its kind as Content-Type."""
    length = req.length()
    if not 0 < length <= FILE_MOST:
        return req.send_json(413 if length > FILE_MOST else 400, {"error": "Files up to 100 MB." if length > FILE_MOST else "The file is empty."})
    sizes = {k: number(req.arg(k), 10 ** 9) for k in ("w", "h", "duration")}
    return sending(req, lambda: send_file(req.arg("room"), req.rfile, length, req.arg("name"), content_type(req), req.arg("txn"), req.arg("caption"), req.arg("reply"), sizes, req.arg("bot") == "1"))
