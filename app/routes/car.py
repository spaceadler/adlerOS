"""Car mode's places to drive to, the Clock's alarms and timers and the
Phone's favorites and recents (each kept here, the same on every device),
and StandBy's sense of where you are."""
from web.router import get, post

from features.car import car_places, car_places_set
from features.clock import SYNCED, clock_get, clock_set, standby_where


@get("/api/car/places")
def places(req):
    return req.send_json(200, car_places())


@post("/api/car/places", body=32 * 1024)
def set_places(req):
    return req.send_json(200, car_places_set(req.body))


def synced(name):
    """GET and POST /api/<name>: one of the Clock's or the Phone's lists."""
    def read(req):
        return req.send_json(200, clock_get(SYNCED[name]))

    def write(req):
        got = clock_set(req.body, SYNCED[name])
        return req.send_json(200, got) if got else req.send_json(400, {"error": "data: Clock's, and at: a time"})
    get(f"/api/{name}")(read)
    post(f"/api/{name}", body=128 * 1024)(write)


synced("clock")
synced("phone")


@get("/api/standby/where")
def standby(req):
    return req.send_json(200, standby_where(req.arg("tz")))
