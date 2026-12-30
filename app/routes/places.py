"""Places: where you've been, by day and by place, and Dawarich, where the points come from."""
import datetime as dt
import urllib.error

import ical
from core.settings import install_setting
from features.dawarich import dawarich, dawarich_connect, dawarich_status
from features.links import links_became
from features.places import change, day, events_at, merge, place, places_all, refresh
from features.shots import whole
from routes.lookback import asked
from web.router import get, post


def viewer(req):
    return ical.named_zone(req.arg("tz")[:64]) or dt.timezone.utc


@get("/api/places")
def everything(req):
    """?tz=: {places, since, seen, points}, after taking in what's new. behind: why it couldn't."""
    behind = ""
    try:
        if all(dawarich()):
            refresh()
    except (LookupError, OSError, ValueError):
        behind = "Dawarich didn't answer, so the newest may be missing."
    return asked(req, lambda: {**places_all(viewer(req)), "behind": behind})


@get("/api/places/day")
def one_day(req):
    """?day=&tz=: {stays, path, metres, before, after}."""
    return asked(req, lambda: day(req.arg("day"), viewer(req)))


@get("/api/places/range")
def from_to(req):
    """?from=&to=&tz=: {places, towns, days, metres, path}, both days included,
    and what your photos know of the other days: {photoDays, seen}."""
    return asked(req, lambda: whole(req.arg("from"), req.arg("to"), viewer(req)))


@get("/api/places/one")
def one(req):
    """?id=&tz=: a place, its visits, when you're usually there and its photos."""
    return asked(req, lambda: place(int(req.arg("id")), viewer(req)))


@get("/api/places/events")
def events(req):
    """?id=&tz=: what was in the calendar while you were there."""
    return asked(req, lambda: {"events": events_at(int(req.arg("id")), req.arg("tz")[:64])})


@post("/api/places/change")
def changed(req):
    """{id, name?, kind?, hidden?}, or {id, into}: the same place as that one."""
    b = req.body
    try:
        if "into" in b:
            merge(int(b["id"]), int(b["into"]))
            links_became("place", b["id"], b["into"])
        else:
            change(int(b["id"]), b.get("name"), b.get("kind"), b.get("hidden"))
    except KeyError as e:
        return req.send_json(404, {"error": str(e.args[0])[:200]})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})
    return req.send_json(200, {"ok": True})


@get("/api/places/status")
def status(req):
    return req.send_json(200, dawarich_status())


@get("/api/places/map-key")
def map_key(req):
    """CARTO's key for the streets under every map; "" when there's none."""
    return req.send_json(200, {"key": install_setting("CARTO_API_KEY")})


@post("/api/places/connect")
def connect(req):
    """{key}: Dawarich's API key, kept once it works; an empty one disconnects."""
    try:
        return req.send_json(200, dawarich_connect(str(req.body.get("key") or "").strip()))
    except LookupError:
        return req.send_json(409, {"error": "Dawarich isn't installed here. Give its address as DAWARICH_URL in the settings file if it runs elsewhere."})
    except urllib.error.HTTPError as e:
        return req.send_json(400 if e.code in (401, 403) else 502, {"error": "Dawarich refused that key." if e.code in (401, 403) else f"Dawarich said {e.code}."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError:
        return req.send_json(502, {"error": "Dawarich didn't answer. Is it running?"})
