"""How a tool asks adlerOS: through the same addresses the page uses, called
inside this process, so what they check and how they fail is the same. It
has no login and no admin mode, and addresses that need admin are refused."""
import json
import zlib

from features.files import places_on
from web import router

BIGGEST = 8 * 1024 * 1024


class Failed(Exception):
    """What went wrong, in words the AI can act on."""


class Asked:
    """A request as a route sees it (web/handler.py), its answer kept."""

    login_id, headers = "", {}

    def __init__(self, rest, query, body):
        self.rest, self.body = rest, body
        self.query = {k: [str(v)] for k, v in query.items() if v is not None}
        self.status, self.said, self.kind = 200, b"", ""

    def arg(self, name, default=""):
        return self.query.get(name, [default])[0]

    def admin(self):
        return False

    logged_in = admin

    def send(self, status, body=b"", ctype="text/plain", *_, **__):
        self.status, self.said, self.kind = status, body, ctype

    def send_json(self, status, obj, headers=()):
        self.send(status, json.dumps(obj).encode(), "application/json")

    def send_gzipped(self, body, level=6):
        # A few keep theirs squeezed already.
        self.send(200, zlib.decompress(body, 47) if body[:2] == b"\x1f\x8b" else body, "application/json")

    def pass_on(self, upstream, ctype, **_):
        self.send(200, upstream.read(BIGGEST), ctype)


def ask(method, path, query, body=None):
    route, rest = router.find(method, path)
    if not route or route.admin:
        raise Failed("adlerOS doesn't have that")
    if route.storage and not places_on():
        raise Failed("no storage folder is mounted")
    req = Asked(rest, query, body)
    route.answer(req)
    if req.status >= 400:
        try:
            why = json.loads(req.said)["error"]
        except (ValueError, KeyError, TypeError):
            why = f"it didn't work ({req.status})"
        raise Failed(str(why)[:500])
    return req


def get(path, /, **query):
    return json.loads(ask("GET", path, query).said)


def post(path, /, **body):
    return json.loads(ask("POST", path, {}, body).said)


def picture(path, /, **query):
    got = ask("GET", path, query)
    return got.said, got.kind
