"""Matrix's client API, as Chats asks it: the login (data/matrix.json: the
address and a token, never the password), one way to ask, and the ids that may
go into an address. Synapse keeps the chats."""
import http.client
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private
from features.chats_clean import ROOM, USER

FILE = DATA / "matrix.json"
URL = re.compile(r"https?://[^\s/?#@]+(/[^\s?#]*)?")
TXN = re.compile(r"[A-Za-z0-9_-]{8,64}")
TOKEN = re.compile(r"[!-~]{1,1000}")  # a place in a chat, as Synapse wrote it
ANSWER_MAX = 64 * 1024 * 1024

_lock = threading.Lock()


class NotMatrix(OSError):
    """Something answered, and it wasn't what Matrix says."""
    def __str__(self):
        return "that wasn't Matrix's answer"


class Stay(urllib.request.HTTPRedirectHandler):
    """The token goes to the address you gave and nowhere it points on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


def matrix():
    """{url, token, user, device}, or None when Chats isn't connected."""
    try:
        kept = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return None
    return kept if isinstance(kept, dict) and all(isinstance(kept.get(k), str) and kept[k] for k in ("url", "token", "user")) else None


def found_matrix():
    return install_setting("MATRIX_URL").rstrip("/") or service_url("MATRIX_URL", "matrix") or ""


def change(**more):
    """What else is kept with the login."""
    with _lock:
        kept = matrix()
        if not kept:
            raise LookupError("Chats isn't connected")
        write_private(FILE, json.dumps({**kept, **more}))


def ask_open(method, path, query=None, body=None, headers=None, timeout=30, conn=None):
    """Synapse's answer, still open. path: after /_matrix/, its ids quoted
    (part). body: JSON, or something to read from, with its Content-Length in
    headers."""
    conn = conn or matrix()
    if not conn:
        raise LookupError("Chats isn't connected")
    sent = {"Accept": "application/json", **({"Authorization": f"Bearer {conn['token']}"} if conn.get("token") else {}), **(headers or {})}
    if isinstance(body, dict):
        body, sent["Content-Type"] = json.dumps(body).encode(), "application/json"
    address = f"{conn['url']}/_matrix/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    try:
        return _open(urllib.request.Request(address, data=body, method=method, headers=sent), timeout=timeout)
    except http.client.HTTPException as e:
        raise OSError(f"Synapse broke off: {type(e).__name__}") from None


def ask(method, path, query=None, body=None, headers=None, timeout=30, conn=None):
    with ask_open(method, path, query, body, headers, timeout, conn) as r:
        try:
            got = json.loads(r.read(ANSWER_MAX))
        except http.client.HTTPException as e:
            raise OSError(f"Synapse broke off: {type(e).__name__}") from None
        except (ValueError, RecursionError):
            raise NotMatrix from None
    if not isinstance(got, dict):
        raise NotMatrix
    return got


def errcode(e):
    """(Matrix's own code for what went wrong, milliseconds to wait) of an HTTPError."""
    try:
        said = json.loads(e.read(10000))
        wait = said.get("retry_after_ms")
        code = said.get("errcode")
        return code if isinstance(code, str) and re.fullmatch(r"[A-Z_]{1,60}", code) else "", wait if isinstance(wait, int) and wait > 0 else 0
    except (OSError, ValueError, AttributeError, RecursionError, http.client.HTTPException):
        return "", 0


def part(text):
    return urllib.parse.quote(text, safe="")


def good(kind, given, what):
    if not isinstance(given, str) or not kind.fullmatch(given):
        raise ValueError(f"{what} isn't right")
    return given


def room_path(room, rest):
    return f"client/v3/rooms/{part(good(ROOM, room, 'The chat'))}/{rest}"


# --------------------------------------------------------------- the login

def connect(user, password, url=""):
    """Logs in with a password once and keeps the token it gives. Gives the login before it."""
    url = url.strip().rstrip("/")
    if url and (len(url) > 500 or not URL.fullmatch(url)):
        raise ValueError("The address starts with http:// or https://, as in your browser.")
    if not user or len(user) > 255 or not user.isprintable() or not password or len(password) > 1000:
        raise ValueError("Your name there and your password.")
    at = url or found_matrix()
    if not at:
        raise ValueError("Matrix isn't among your apps here, so give its address too.")
    got = ask("POST", "client/v3/login", conn={"url": at}, body={
        "type": "m.login.password", "identifier": {"type": "m.id.user", "user": user}, "password": password, "initial_device_display_name": "adlerOS"})
    if not isinstance(got.get("access_token"), str) or not isinstance(got.get("user_id"), str) or not USER.fullmatch(got["user_id"]):
        raise NotMatrix
    with _lock:
        before = matrix()
        write_private(FILE, json.dumps({"url": at, "token": got["access_token"], "user": got["user_id"], "device": str(got.get("device_id") or "")}))
    return before


def disconnect():
    """Forgets the login. Gives the one it was."""
    with _lock:
        before = matrix()
        FILE.unlink(missing_ok=True)
    return before


def log_out(conn):
    """Ends a token. When Synapse is away it stays listed there, among your sessions."""
    if conn:
        try:
            ask("POST", "client/v3/logout", body={}, timeout=10, conn=conn)
        except OSError:
            pass
