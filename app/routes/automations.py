"""Automations. Each of these is for the page only: a tool asks adlerOS through
the same addresses (mcp/ask.py), but it has no login, and here that's looked at
once more, so neither an AI nor a key can make, change or start one."""
import functools

import register
from features import automations, automations_rules, automations_run
from features.alerts import zone
from web.router import get, post

LONG = 64 * 1024


def yours(answer):
    @functools.wraps(answer)
    def asked(req):
        if not req.logged_in():
            return req.send_json(403, {"error": "Only you can do that, in the page."})
        try:
            return req.send_json(200, answer(req))
        except automations_rules.NeedsYes as e:
            return req.send_json(409, {"error": str(e), "asks": e.asks})
        except LookupError as e:
            return req.send_json(404, {"error": str(e.args[0]) if e.args else "That isn't there."})
        except ValueError as e:
            return req.send_json(400, {"error": str(e)[:500]})
    return asked


@get("/api/automations")
@yours
def every(req):
    """{all: the one switch, automations}."""
    return automations.listed()


@get("/api/automations/parts")
@yours
def parts(req):
    """What one can be made of."""
    return automations_rules.parts()


@get("/api/automations/history")
@yours
def history(req):
    """?id=&before=: the newest runs first, of one or of all."""
    return automations.history(req.arg("id") or None, int(req.arg("before") or 0) or None)


@get("/api/automations/things")
@yours
def things(req):
    """?kind=&q= or ?kind=&key=: things an action can be about, by their names."""
    kind, app = req.arg("kind"), register.app_of(req.arg("kind"))
    if not app or not app.find:
        raise ValueError("kind: one the register has")
    if req.arg("key"):
        try:
            found = [register.get(kind, req.arg("key")[:1000], zone())]
        except register.AWAY:
            found = []
    else:
        found = register.find(req.arg("q"), zone(), apps=(app.id,))[0].get(app.id, [])
    return {"things": [{"key": t.key, "title": t.title, "about": t.about, "starts": t.start[:16].replace("T", " ")} for t in found if t and t.kind == kind][:30]}


@post("/api/automations/save", body=LONG)
@yours
def save(req):
    """{id?, name, when, if, do, on, yes}. 409 with asks when something in it
    needs a yes of its own first."""
    return automations.save(req.body)


@post("/api/automations/test", body=LONG)
@yours
def test(req):
    """{id?, when, if, do}: what it would have done in the last week. Does nothing."""
    return automations_run.test(req.body)


@post("/api/automations/turn")
@yours
def turn(req):
    """{id?, on}: one, or without an id all of them."""
    return automations.turn(req.body)


@post("/api/automations/remove")
@yours
def remove(req):
    return automations.remove(req.body.get("id"))


@post("/api/automations/undo")
@yours
def undo(req):
    """{run, which}: puts one action of a run back."""
    return automations.undo(req.body)
