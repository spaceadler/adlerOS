"""The live map in Places: where the ones on your list are now, asking their
phones while you look, ringing one, and who's on the list."""
from features.whereabouts import choices, connected, listed, look, put_on, ring, take_off
from routes.hass import home
from web.router import get, post


@get("/api/live")
@home
def now(req):
    """?viewer=: {connected, now, liveFor, devices}."""
    return req.send_json(200, look(req.arg("viewer")[:40]))


@post("/api/live/look")
@home
def live(req):
    """{viewer, on}: ask the phones while this page is open, or stop it."""
    return req.send_json(200, look(req.body.get("viewer"), req.body.get("on") is True))


@post("/api/live/ring")
@home
def ringing(req):
    """{id, on}: on rings it, otherwise it's quiet again."""
    ring(req.body.get("id"), req.body.get("on") is True)
    return req.send_json(200, {"ok": True})


@get("/api/live/list")
def the_list(req):
    return req.send_json(200, {"connected": connected(), "devices": listed()})


@get("/api/live/choices")
@home
def to_pick(req):
    return req.send_json(200, choices())


@post("/api/live/list")
def change(req):
    """{put: {id, mine, agreed, notify, battery, show}} or {remove: id}."""
    b = req.body
    try:
        if "remove" in b:
            return req.send_json(200, {"devices": take_off(b["remove"])})
        return req.send_json(200, {"devices": put_on(b["put"] if isinstance(b.get("put"), dict) else {})})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
