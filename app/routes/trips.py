"""Trips: the times you were away, and AirTrail, where their flights come from."""
import urllib.error

from features.airtrail import airtrail_connect, airtrail_status, flights
from features.trips import change, cover, one, part, trips, where
from features.year import PARTS
from routes.lookback import asked
from routes.places import viewer
from web.router import get, post


@get("/api/trips")
def all_trips(req):
    """?tz=: {trips, maybe}: yours, and times that look like one."""
    return asked(req, lambda: trips(viewer(req)))


@get("/api/trips/where")
def a_trip_where(req):
    """?id=&tz=: where you were in it, as /api/places/range has it."""
    return trip_asked(req, lambda: where(req.arg("id"), viewer(req)))


@get("/api/trips/part")
def a_trip_part(req):
    """?id=&part=&tz=: {found}: a part of Your Year, for the trip's days."""
    if req.arg("part") not in PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    return trip_asked(req, lambda: part(req.arg("id"), req.arg("part"), viewer(req)))


@get("/api/trips/cover")
def a_trip_cover(req):
    """?id=&tz=: {id}: a photo of that time, or none."""
    return trip_asked(req, lambda: cover(req.arg("id"), viewer(req)))


@get("/api/trips/flights")
def a_trip_flights(req):
    """?id=: {flights} of its days, from AirTrail."""
    def find():
        trip = one(req.arg("id"))
        return flights(trip["from"], trip["to"])
    return trip_asked(req, find)


def trip_asked(req, find):
    """asked(), and 404 for a trip that's gone (its KeyError would be a 409 there)."""
    try:
        one(req.arg("id"))
    except KeyError as e:
        return req.send_json(404, {"error": e.args[0]})
    return asked(req, find)


@post("/api/trips/change")
def trip_change(req):
    """{do: add|edit|remove|no, id, title, from, to, note, list}."""
    try:
        return req.send_json(200, {"trip": change(req.body)})
    except KeyError as e:
        return req.send_json(404, {"error": str(e.args[0])})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/airtrail/status")
def is_connected(req):
    return req.send_json(200, airtrail_status())


@post("/api/airtrail/connect")
def connect(req):
    """{key}: its API key, tried and kept; empty disconnects."""
    try:
        return req.send_json(200, airtrail_connect(str(req.body.get("key") or "").strip()))
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except LookupError:
        return req.send_json(409, {"error": "AirTrail isn't installed"})
    except urllib.error.HTTPError as e:
        return req.send_json(400, {"error": "AirTrail didn't take that key." if e.code in (401, 403) else f"AirTrail said {e.code}."})
    except OSError:
        return req.send_json(502, {"error": "AirTrail didn't answer."})
