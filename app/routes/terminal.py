"""The Terminal window: whether it's on, a new shell (admin mode, and the
terminal switched on on the machine), a window's connection to its shell
(a WebSocket), a picture pasted into one, and closing one."""
import json
import os
import secrets
import time

from web.router import get, post, put

from core.util import write_private
from features.files import PLACES, locate, place_host
from features.pasted import PASTED_LIMIT, keep_picture, picture_type
from features.terminal import (TERM_DIR, TerminalRelay, terminal_append, terminal_enabled, terminal_folder,
                               terminal_sessions)


@get("/api/terminal")
def terminal(req):
    return req.send_json(200, {"enabled": terminal_enabled(), "admin": req.admin(), "sessions": terminal_sessions()})


@post("/api/terminal", admin=True)
def open_terminal(req):
    """A new shell: admin mode (your password turned it on) and the
    terminal switched on, on the machine."""
    body = req.body
    if not terminal_enabled():
        return req.send_json(409, {"error": "the terminal is off: set ADLEROS_TERMINAL=on and re-run install.sh"})
    try:
        rows, cols = int(body.get("rows", 24)), int(body.get("cols", 80))
    except (TypeError, ValueError):
        return req.send_json(400, {"error": "rows and cols: numbers"})
    # Open in Terminal: a folder of My Computer's, as it is on the machine.
    where = ""
    if body.get("path"):
        place, real = locate(body.get("path"))
        host = place_host(place) if place else ""
        if not real or not real.is_dir() or not host:
            return req.send_json(400, {"error": "that folder can't be opened in a terminal"})
        rel = real.relative_to(PLACES[place].resolve())
        where = os.path.normpath(os.path.join(host, str(rel)))
    sid = secrets.token_hex(16)
    TERM_DIR.mkdir(parents=True, exist_ok=True)
    # Made under a hidden name, then renamed into place whole: systemd's
    # path unit watches term/ only, so a start.json written into a new
    # folder after it looked would wait for the next request.
    ready = TERM_DIR / f".{sid}.new"
    ready.mkdir(mode=0o700)
    write_private(ready / "start.json", json.dumps({"sid": sid, "rows": rows, "cols": cols, "created": time.time(), **({"dir": where} if where else {})}))
    os.rename(ready, TERM_DIR / sid)
    return req.send_json(200, {"sid": sid})


@get("/api/terminal/")
def connect(req):
    """/api/terminal/<id>/ws: a Terminal window's connection to its session.
    Admin mode, from adlerOS's own page (a WebSocket's Origin is the only
    word a browser gives on that, so it must be there)."""
    sid, ws_path = req.rest[:-len("/ws")], req.rest.endswith("/ws")
    if not ws_path:
        return req.send(404, b"not found")
    if req.cross_site() or not req.headers.get("Origin"):
        return req.send_json(403, {"error": "only adlerOS's own page can do that"})
    if not req.admin():
        return req.send_json(403, {"error": "admin mode is off", "admin": True})
    folder = terminal_folder(sid)
    if not folder:
        return req.send_json(404, {"error": "no such terminal"})
    ws = req.websocket()
    if ws:
        TerminalRelay(ws, folder, req.login_id).run()


@put("/api/terminal/", admin=True, storage=True)
def paste_picture(req):
    """/api/terminal/<id>/picture: a picture from your device's clipboard, the
    file as the body, kept where the shell can read it. A program there
    (Claude Code) sees only the machine's own clipboard, so the window
    types it this path instead."""
    sid, _, what = req.rest.partition("/")
    if what != "picture" or not terminal_enabled() or not terminal_folder(sid):
        return req.send_json(404, {"error": "no such terminal"})
    if not place_host("user"):
        return req.send_json(409, {"error": "adlerOS doesn't know where your storage is on the machine: re-run install.sh"})
    length = req.length()
    if not 0 < length <= PASTED_LIMIT:
        req.close_connection = True  # the body's left unread
        return req.send_json(413, {"error": "too big to paste (over 25 MB)" if length > 0 else "no picture"})
    data = req.rfile.read(length)
    suffix = picture_type(data)
    if len(data) != length or not suffix:
        return req.send_json(415, {"error": "only PNG, JPEG, GIF and WebP pictures can be pasted"})
    try:
        return req.send_json(200, {"path": keep_picture(data, suffix)})
    except OSError as e:
        return req.send_json(500, {"error": f"can't keep the picture: {e.strerror or e}"})


@post("/api/terminal/", admin=True)
def close(req):
    """/api/terminal/<id>/close: closing a session without its connection
    (a window that isn't connected right now): the terminal host sees the
    close file."""
    sid, _, what = req.rest.partition("/")
    folder = terminal_folder(sid)
    if not folder:
        return req.send_json(404, {"error": "no such terminal"})
    if what != "close":
        return req.send(404, b"not found")
    terminal_append(folder / "close", b"")
    return req.send_json(200, {"ok": True})
