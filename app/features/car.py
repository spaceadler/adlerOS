"""Car mode's places to drive to (Home, Work, the ones you named, the last
few): data/car-places.json."""
import json
import threading
import time

from core.config import DATA
from core.util import write_private



# Navigate's places (car.js): Home, Work, the ones you named and the last
# few you went to. Kept here, so every device has the same ones.

CAR_PLACES = DATA / "car-places.json"
_car_lock = threading.Lock()


def car_text(v, limit):
    return " ".join(str(v or "").split())[:limit]


def car_places_clean(got):
    got = got if isinstance(got, dict) else {}
    named, seen = [], set()
    for p in got.get("named") or []:
        if not isinstance(p, dict):
            continue
        name, where = car_text(p.get("name"), 40), car_text(p.get("where"), 300)
        if name and where and name.lower() not in seen:
            seen.add(name.lower())
            named.append({"name": name, "where": where})
    recent = []
    for r in got.get("recent") or []:
        r = car_text(r, 300)
        if r and r not in recent:
            recent.append(r)
    return {"home": car_text(got.get("home"), 300), "work": car_text(got.get("work"), 300),
            "named": named[:20], "recent": recent[:6], "at": int(got.get("at") or 0)}


def car_places():
    try:
        return car_places_clean(json.loads(CAR_PLACES.read_text()))
    except (OSError, ValueError):
        return car_places_clean({})


def car_places_set(body):
    places = car_places_clean(body)
    places["at"] = int(time.time() * 1000)
    with _car_lock:
        write_private(CAR_PLACES, json.dumps(places))
    return places
