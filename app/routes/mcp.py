"""The addresses an AI connects to (/mcp, /mcp/calendar…), let in by a key
instead of a login, and the page's for making those keys."""
import time

from web.router import get, post

from mcp import keys
from mcp.registry import APPS, allowed
from mcp.server import answer
from mcp.whose import PRIVATE, strangers

WRONG, WRONG_FOR = 20, 60  # so many wrong keys from one place, in so many seconds
_wrong = {}  # client -> [when]


def server(req, app):
    if app and app not in APPS:
        return req.send_json(404, {"error": f"there's no such app. There are: {', '.join(APPS)}"})
    who, now = req.client(), time.monotonic()
    tries = [t for t in _wrong.get(who, []) if now - t < WRONG_FOR]
    if len(tries) >= WRONG:
        return req.send_json(429, {"error": "too many wrong keys"}, [("Retry-After", str(WRONG_FOR))])
    kind, _, text = req.headers.get("Authorization", "").partition(" ")
    req.mcp_key = keys.whose(text.strip()) if kind.lower() == "bearer" and text.strip() else None
    if not req.mcp_key:
        if text:
            if len(_wrong) > 1000:
                _wrong.clear()
            _wrong[who] = [*tries, now]
        return req.send_json(401, {"error": "a key from adlerOS's Settings, AI"}, [("WWW-Authenticate", "Bearer")])
    if app and app not in req.mcp_key["apps"]:
        return req.send_json(403, {"error": f"this key has no access to {APPS[app][0]}"})
    status, said = answer(req, app)
    return req.send(status) if said is None else req.send_json(status, said)


@post("/mcp", public=True, body=0)
def every_app(req):
    return server(req, None)


@post("/mcp/", public=True, body=0)
def one_app(req):
    return server(req, req.rest.strip("/"))


@get("/mcp", public=True)
@get("/mcp/", public=True)
def only_post(req):
    return req.send_json(405, {"error": "an address for AI apps that speak MCP, which ask with POST"}, [("Allow", "POST")])


def told():
    """strangers: others can put words there, so a key that sees it and may
    change things could be talked into some."""
    every = {"apps": list(APPS), "change": True}
    count = {a: [sum(t.change is change for t in allowed(every, a)) for change in (False, True)] for a in APPS}
    return {"keys": keys.listed(), "log": keys.logged()[:50], "apps": [{"id": a, "name": name, "about": about, "private": a in PRIVATE, "strangers": strangers(a), "tools": count[a]} for a, (name, about) in APPS.items()]}


@get("/api/ai")
def everything(req):
    return req.send_json(200, told())


@post("/api/ai/key", admin=True)
def new_key(req):
    """{name, apps, change}: a key, shown this once."""
    try:
        return req.send_json(200, {**keys.make(req.body.get("name"), req.body.get("apps"), req.body.get("change"), list(APPS)), **told()})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})


@post("/api/ai/remove")
def remove_key(req):
    keys.remove(req.body.get("id"))
    return req.send_json(200, told())
