"""When to leave for an event: how long it takes from where you are (Dawarich's
last point, when it's a fresh one) or from Home (Car mode's place), by car,
bike or on foot. Off until you choose how you go, as it asks OpenStreetMap's
servers for the event's address and the way there. GEOCODE_URL and ROUTE_URL
in the settings file point it at your own instead."""
import datetime as dt
import json
import re
import threading
import time
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import install_setting, load_settings
from core.util import write_private
from features.car import car_places
from features.dawarich import last_seen

WAYS = {"car": "by car", "bike": "by bike", "foot": "on foot"}
FOUND = DATA / "addresses.json"  # an address is looked up once
NEAR, SPARE = 1.5, 5             # degrees around you to look in; minutes to spare
SEEN, LONGEST = 2 * 3600, 3 * 3600
_lock = threading.Lock()
_ways = {}  # (from, to, how) -> (minutes, when it was asked)


def leave_by():
    how = load_settings().get("leave")
    return how if how in WAYS else ""


def outside(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "adlerOS (self-hosted)", "Accept": "application/json"}), timeout=12) as r:
        return json.loads(r.read(1 << 20))


def address(text):
    """An event's place as one to look up, or "": a room's name isn't one,
    nor is a link to a call."""
    line = " ".join(text.replace("\n", ", ").split())[:200]
    return line if len(line) >= 6 and re.search(r"[^\W\d_]{3}", line) and "://" not in line else ""


def where_is(text, near=None):
    """(latitude, longitude) of an address, near a place when that's known."""
    kept_as = f"{text}|{near[0]:.0f},{near[1]:.0f}" if near else text
    with _lock:
        try:
            kept = json.loads(FOUND.read_text())
        except (OSError, ValueError):
            kept = {}
        if kept_as in kept:
            return tuple(kept[kept_as]) if kept[kept_as] else None
        q = {"q": text, "format": "jsonv2", "limit": 1}
        if near:
            q.update(viewbox=f"{near[1] - NEAR:.3f},{near[0] + NEAR:.3f},{near[1] + NEAR:.3f},{near[0] - NEAR:.3f}", bounded=1)
        got = outside(f"{install_setting('GEOCODE_URL', 'https://nominatim.openstreetmap.org').rstrip('/')}/search?{urllib.parse.urlencode(q)}")
        time.sleep(1)  # its rule: one a second at most
        at = [float(got[0]["lat"]), float(got[0]["lon"])] if got else None
        write_private(FOUND, json.dumps({**dict(list(kept.items())[-500:]), kept_as: at}))
    return tuple(at) if at else None


def from_here():
    """(latitude, longitude, "where you are" or "home"), or None."""
    try:
        p = last_seen()
        if p and time.time() - p[2] < SEEN:
            return p[0], p[1], "where you are"
    except (LookupError, OSError, ValueError, KeyError, TypeError):
        pass
    home = address(car_places()["home"])
    at = where_is(home) if home else None
    return (*at, "home") if at else None


def minutes_there(a, b, how):
    key = (round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3), how)
    kept = _ways.get(key)
    if not kept or time.monotonic() - kept[1] > 1800:
        got = outside(f"{install_setting('ROUTE_URL', 'https://routing.openstreetmap.de').rstrip('/')}/routed-{how}/route/v1/driving/{a[1]:.5f},{a[0]:.5f};{b[1]:.5f},{b[0]:.5f}?overview=false")
        seconds = got["routes"][0]["duration"] if got.get("routes") else None
        if len(_ways) > 200:
            _ways.clear()
        kept = _ways[key] = (None if seconds is None or seconds > LONGEST else max(1, round(seconds / 60)), time.monotonic())
    return kept[0]


def leave(place, start):
    """{at, minutes, how, from}, for an event at a place; None when there's
    nothing to say: it's off, not an address, or not near you."""
    how, text = leave_by(), address(place or "")
    here = from_here() if how and text else None
    there = where_is(text, here[:2]) if here else None
    minutes = minutes_there(here, there, how) if there else None
    if not minutes or minutes < 3:  # you're there
        return None
    return {"at": (start - dt.timedelta(minutes=minutes + SPARE)).isoformat(), "minutes": minutes, "how": WAYS[how], "from": here[2]}
