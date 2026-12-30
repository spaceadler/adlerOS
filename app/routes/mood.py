"""Mood: how you are and what you keep track of, from Nomie's data or its own."""
import json
import urllib.error

from features.mood import add, entries, mood_connect, mood_status, remove, tracker_change, trackers
from routes.places import viewer
from web.router import get, post


def answered(req, find):
    try:
        return req.send_json(200, find())
    except KeyError as e:
        return req.send_json(404, {"error": str(e.args[0])})
    except (json.JSONDecodeError, OSError):  # a URLError is an OSError
        return req.send_json(502, {"error": "Nomie's database didn't answer."})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/mood/status")
def status(req):
    return req.send_json(200, mood_status())


@get("/api/mood")
def between(req):
    """?from=&to=&tz=: {trackers, entries} of those days."""
    return answered(req, lambda: {"trackers": trackers(), "entries": entries(req.arg("from"), req.arg("to") or "9999-99-99", viewer(req))})


@post("/api/mood/add")
def new_entry(req):
    """{values: {tag: number, or null for a tick}, text, at}: one entry."""
    return answered(req, lambda: {"entry": add(req.body.get("values") or {}, req.body.get("text") or "", req.body.get("at") or None, viewer(req))})


@post("/api/mood/remove")
def drop_entry(req):
    return answered(req, lambda: {"ok": remove(str(req.body.get("id") or "")) is None})


@post("/api/mood/tracker")
def change_tracker(req):
    """{do: add|hide|show, tag, label, emoji, type, min, max, uom}."""
    return answered(req, lambda: {"trackers": tracker_change(req.body)})


@post("/api/mood/connect")
def connect(req):
    """{user, password, url, database}: CouchDB's login, kept once it works; no user disconnects."""
    given = {k: str(req.body.get(k) or "") for k in ("user", "password", "url", "database")}
    try:
        return req.send_json(200, mood_connect(**given))
    except urllib.error.HTTPError as e:
        return req.send_json(400 if e.code in (401, 403, 404) else 502, {"error": {401: "CouchDB refused that login.", 403: "CouchDB refused that login.", 404: "CouchDB has no database of that name."}.get(e.code, f"CouchDB said {e.code}.")})
    except json.JSONDecodeError:
        return req.send_json(502, {"error": "That address isn't a CouchDB."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError:
        return req.send_json(502, {"error": "CouchDB didn't answer at that address."})
