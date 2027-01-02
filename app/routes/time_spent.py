"""Your Time: what the page counted, how it's added up, limits, and clearing
it all."""
import sqlite3

from web.router import get, post

from features.metrics import Off
from features.time_spent import advice, change, forget, played, prefs, spent, told

BEAT = 64 * 1024


def answered(req, make):
    try:
        return req.send_json(200, make())
    except (ValueError, TypeError, OverflowError) as e:
        return req.send_json(400, {"error": f"expected {e}"})
    except (sqlite3.Error, OSError) as e:
        return req.send_json(500, {"error": f"what's kept of your time can't be read ({e})"})


@get("/api/time")
def time_spent(req):
    """?from=&to= (days)[&by=month]: by day or month, hour and app, with your limits."""
    def find():
        try:
            return {**prefs(), **spent(req.arg("from"), req.arg("to"), req.arg("by"))}
        except Off:  # the page offers to count again
            return {**prefs(), "rows": [], "since": None}
    return answered(req, find)


@get("/api/time/plays")
def plays(req):
    return answered(req, lambda: {"plays": played(req.arg("from"), req.arg("to"))})


@get("/api/time/advice")
def worth_knowing(req):
    return answered(req, lambda: {"advice": advice(req.arg("day")) if prefs()["on"] else []})


@post("/api/time/beat", body=BEAT)
def beat(req):
    return answered(req, lambda: told(req.body))


@post("/api/time/change")
def settings(req):
    """Limits, and the switch, which is the one in Metrics: only the page's."""
    if "on" in (req.body or {}) and not req.logged_in():
        return req.send_json(403, {"error": "Only you can do that, in the page."})
    return answered(req, lambda: change(req.body))


@post("/api/time/forget")
def clear(req):
    return answered(req, lambda: forget() or {"ok": True})
