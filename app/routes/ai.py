"""The AI app: the connections you gave it, and its chats. An answer is sent
as it comes, one JSON object on each line. (The keys for AI apps elsewhere are
in routes/mcp.py.)"""
import json
import select
import socket
import sys
import threading
import time
import traceback

from features import ai_auto, ai_change, ai_chat, ai_connections, ai_log, ai_store
from features.ai_talk import Stop
from web.router import get, post

QUIET = 10  # seconds without a word before a "ping", so nothing on the way gives up
LONG = 4 * ai_chat.WORDS + 4096


def answered(req, find):
    try:
        return req.send_json(200, find())
    except LookupError as e:
        return req.send_json(404, {"error": str(e.args[0])})
    except ai_store.Busy as e:
        return req.send_json(409, {"error": str(e)})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)[:300]})


# ----------------------------------------------------------- connections

@get("/api/ai/connections")
def connections(req):
    return req.send_json(200, ai_connections.listed())


@post("/api/ai/connections")
def keep(req):
    """{id?, name, format, address, key?, model}: a new one, or with an id
    that one changed. Without a key the one that's kept stays."""
    return switched(req, lambda: ai_connections.keep(req.body))


@post("/api/ai/connections/use")
def use(req):
    return switched(req, lambda: ai_connections.use(req.body.get("id")))


@post("/api/ai/connections/remove")
def remove(req):
    return switched(req, lambda: ai_connections.remove(req.body.get("id")))


@post("/api/ai/may-change")
def may_change(req):
    """{on}: whether the AI may change things, in all chats at once."""
    return switched(req, lambda: ai_connections.let_change(req.body.get("on")))


def switched(req, do):
    """Auto mode ends the moment another connection is used, or the switch is off."""
    def done():
        got = do()
        ai_auto.look()
        return got
    return answered(req, done)


@post("/api/ai/connections/test")
def test(req):
    """{id} or what a new one would be: {ok, said}."""
    return answered(req, lambda: ai_connections.test(req.body))


@post("/api/ai/connections/models")
def models(req):
    return answered(req, lambda: ai_connections.models(req.body))


# ----------------------------------------------------------------- chats

@get("/api/ai/chats")
def chats(req):
    return req.send_json(200, ai_store.chats())


@get("/api/ai/chat")
def chat(req):
    return answered(req, lambda: ai_change.opened(req.arg("id")))


@post("/api/ai/chat/apps")
def apps(req):
    return answered(req, lambda: ai_store.pick(req.body.get("chat"), req.body.get("apps")))


@post("/api/ai/chat/title")
def title(req):
    return answered(req, lambda: ai_store.rename(req.body.get("chat"), req.body.get("title")))


@post("/api/ai/chat/remove")
def remove_chat(req):
    """{chat}: gone for good, unless it's answering."""
    return answered(req, lambda: ai_store.remove(req.body.get("chat")))


@get("/api/ai/chat/auto")
def auto(req):
    """?id=: auto mode's state. The open page asks every few seconds, and when
    nobody does any more, auto mode ends."""
    def find():
        chat = ai_store.chat_of(req.arg("id"))["id"]
        ai_auto.here(chat)
        return ai_auto.state(chat)
    return answered(req, find)


@post("/api/ai/chat/auto")
def auto_mode(req):
    """{chat, on, typed}: on needs typed to be AUTO."""
    return answered(req, lambda: ai_change.turn_auto(req.body.get("chat"), req.body.get("on"), req.body.get("typed")))


@post("/api/ai/undo")
def undo(req):
    """{chat, id}: puts one change back, if it's still as the change left it."""
    return answered(req, lambda: ai_change.undo(ai_store.chat_of(req.body.get("chat")), req.body.get("id")))


@get("/api/ai/log")
def log(req):
    return req.send_json(200, ai_log.listed())


@post("/api/ai/say", body=LONG)
def say(req):
    """{text, chat?, apps?}: without a chat a new one begins, with these apps."""
    def work(emit, stop):
        text = req.body.get("text")
        if not isinstance(text, str) or not text.strip() or len(text) > ai_chat.WORDS:
            raise ValueError(f"text: up to {ai_chat.WORDS} letters")
        ai_connections.in_use()
        found = ai_store.chat_of(req.body["chat"]) if req.body.get("chat") else ai_store.new_chat(text, req.body.get("apps"))
        ai_chat.say(found, text.strip(), emit, stop)
    return streamed(req, work)


@post("/api/ai/go-on")
def go_on(req):
    return streamed(req, lambda emit, stop: ai_chat.go_on(ai_store.chat_of(req.body.get("chat")), emit, stop))


@post("/api/ai/change")
def change(req):
    """{chat, id, yes}: your yes or no to one change."""
    def work(emit, stop):
        if not isinstance(req.body.get("yes"), bool):
            raise ValueError("yes: true or false")
        ai_chat.settle(ai_store.chat_of(req.body.get("chat")), req.body.get("id"), req.body["yes"], emit, stop)
    return streamed(req, work)


class Page:
    """The page that listens. What goes wrong before the first word is an
    ordinary error, and after it an event. Once the page is gone, what's still
    asked of the model is stopped and nothing more is sent."""

    def __init__(self, req):
        self.req, self.stop, self.lock = req, Stop(), threading.Lock()
        self.begun, self.last, self.over = False, time.monotonic(), threading.Event()

    def emit(self, event):
        with self.lock:
            if self.stop.why == "closed":
                return
            try:
                if not self.begun:
                    self.begin()
                self.req.wfile.write(json.dumps(event, ensure_ascii=False).encode("utf-8", "replace") + b"\n")
                self.last = time.monotonic()
            except OSError:
                self.stop.pull("closed")

    def begin(self):
        req, self.begun = self.req, True
        req.close_connection = True  # its length isn't known, so the end is the connection's
        req.connection.settimeout(30)
        req.send_response(200)
        for name, value in (("Content-Type", "application/x-ndjson; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                            ("X-Accel-Buffering", "no"), ("Connection", "close")):
            req.send_header(name, value)
        req.end_headers()

    def watch(self):
        """Looks every half second whether the page is still there."""
        until, line = time.monotonic() + ai_chat.SECONDS, select.poll()
        line.register(self.req.connection, select.POLLIN)
        while not self.over.wait(0.5):
            try:
                if line.poll(0) and not self.req.connection.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT):
                    return self.stop.pull("closed")
            except BlockingIOError:
                pass
            except (OSError, ValueError):
                return self.stop.pull("closed")
            if time.monotonic() > until:
                self.stop.pull("time")
            if self.begun and time.monotonic() - self.last > QUIET:
                self.emit({"type": "ping"})


def streamed(req, work):
    page = Page(req)
    threading.Thread(target=page.watch, name="ai-page", daemon=True).start()
    try:
        work(page.emit, page.stop)
    except (LookupError, ValueError, ai_store.Busy) as e:
        if not page.begun and page.stop.why != "closed":
            status = 409 if isinstance(e, ai_store.Busy) else 404 if isinstance(e, LookupError) else 400
            return req.send_json(status, {"error": str(e.args[0])[:300]})
        failed(page)
    except Exception:  # noqa: BLE001 (an answer that has begun can't become an error page)
        if not page.begun:
            raise
        failed(page)
    finally:
        page.over.set()


def failed(page):
    traceback.print_exc(file=sys.stderr)
    page.emit({"type": "error", "error": "adlerOS made a mistake. Its log says which.", "switch": False})
    page.emit({"type": "end", "why": "error"})
