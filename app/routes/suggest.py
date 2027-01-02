"""Suggestions. For the page only: a tool asks adlerOS through the same
addresses (mcp/ask.py), but it has no login, and most of these are worked out
from apps an AI or a key never gets by itself."""
from features import suggest
from routes.automations import yours
from web.router import get, post


@get("/api/suggest")
@yours
def few(req):
    """?for=day, or an app: the few to show there now."""
    return suggest.shown_for(req.arg("for"))


@get("/api/suggest/all")
@yours
def every(req):
    return suggest.page()


@get("/api/suggest/dismissed")
@yours
def dismissed(req):
    return suggest.dismissed()


def body(req):
    got = req.body
    if not isinstance(got, dict):
        raise ValueError("an object")
    return got


@post("/api/suggest/no")
@yours
def no(req):
    """{kind, key}: not this one."""
    suggest.no(body(req).get("kind"), body(req).get("key"))
    return {"ok": True}


@post("/api/suggest/back")
@yours
def back(req):
    suggest.back(body(req).get("kind"), body(req).get("key"))
    return {"ok": True}


@post("/api/suggest/kind")
@yours
def kind(req):
    """{kind, on}: its switch."""
    suggest.turn(body(req).get("kind"), body(req).get("on"))
    return {"ok": True}


@post("/api/suggest/never")
@yours
def never(req):
    """{person, on}: never suggest them, in any kind."""
    suggest.never(body(req).get("person"), body(req).get("on"))
    return {"ok": True}


@post("/api/suggest/look")
@yours
def look(req):
    """Worked out again, soon. {ok: false} when that was just asked."""
    return {"ok": suggest.look_again(True)}
