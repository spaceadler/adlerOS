"""Who's on the live map and where they are now, from Home Assistant. Only the
people and devices you put on the list (data/live-map.json), and only what it
says may show. Where somebody is stays in memory for a few seconds and is
written nowhere: no file, no log, not the register, and no AI or key gets it.

A phone is sent exactly three things, all in SAY: to tell Home Assistant where
it is, to ring, and to stop ringing. Nothing else can be sent from here."""
import datetime as dt
import json
import math
import re
import threading
import time
import urllib.error

from core.config import DATA
from core.util import write_private
from features.hass import ENTITY, ask, hass

FILE = DATA / "live-map.json"
KINDS = ("person", "device_tracker")
NOTIFY = re.compile(r"mobile_app_[a-z0-9_]{1,200}")
BATTERY = re.compile(r"sensor\.[a-z0-9_]{1,250}")
MOST = 20
SHOWS = ("exact", "battery", "ring")  # what may be picked for each
FRESH = 3        # seconds one answer does for everybody who looks
LIVE = 15 * 60   # how long a phone is asked again and again, after a press
EVERY = 15       # seconds between two times a phone is asked, whoever looks
RINGS = 120      # seconds "Stop ringing" stays there
VIEWER = re.compile(r"[a-z0-9]{8,40}")
TAG = "adleros-ring"

# The companion app's own words (companion.home-assistant.io, Notifications).
# Android reads channel, ttl and priority; an iPhone reads push.
SAY = {
    "where": {"message": "request_location_update", "data": {"ttl": 0, "priority": "high"}},
    "ring": {"title": "Here I am", "message": "Somebody is looking for this phone in adlerOS.",
             "data": {"tag": TAG, "ttl": 0, "priority": "high", "channel": "alarm_stream", "push": {"sound": {"name": "default", "critical": 1, "volume": 1.0}}}},
    "quiet": {"message": "clear_notification", "data": {"tag": TAG, "ttl": 0, "priority": "high"}},
}

# Which notifications and which battery belong to a tracker: fixed text, and
# only an administrator's token may ask it.
WHOSE = ('{% set ns = namespace(got=[]) %}{% for s in states.device_tracker %}{% set d = device_id(s.entity_id) %}{% if d %}'
         '{% set ns.got = ns.got + [{"id": s.entity_id, "notify": ("mobile_app_" ~ (device_attr(d, "name") or "")) | slugify,'
         ' "battery": device_entities(d) | select("match", "sensor[.]") | select("is_state_attr", "device_class", "battery") | list | first | default("")}] %}'
         '{% endif %}{% endfor %}{{ ns.got | tojson }}')

_lock = threading.Lock()       # the list, and what's in memory
_reading = threading.Lock()    # one question to Home Assistant at a time
_seen = {"at": 0.0, "for": None, "got": None}  # for: the list it was asked for, so a change counts at once
_live = {}     # who looks -> until when phones are asked for them
_asked = {}    # a device on the list -> when its phone was last asked
_rung = {}     # a device on the list -> when it was rung
_silent = set()  # devices whose phone Home Assistant couldn't reach the last time


# ------------------------------------------------------------- the list

def listed():
    try:
        got = json.loads(FILE.read_text())["devices"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [d for d in got if isinstance(d, dict) and good_id(d.get("id"))] if isinstance(got, list) else []


def good_id(entity):
    return isinstance(entity, str) and bool(ENTITY.fullmatch(entity)) and entity.split(".")[0] in KINDS


def put_on(given, today=None):
    """One more on the map, or other settings for one that's there."""
    entity, notify, battery = given.get("id"), given.get("notify") or "", given.get("battery") or ""
    if not good_id(entity):
        raise ValueError("Pick who or what goes on the map.")
    if not isinstance(notify, str) or notify and not NOTIFY.fullmatch(notify):
        raise ValueError("That isn't a phone with Home Assistant's app.")
    if not isinstance(battery, str) or battery and not BATTERY.fullmatch(battery):
        raise ValueError("That isn't a battery.")
    mine = given.get("mine") is True
    with _lock:
        have = listed()
        was = next((d for d in have if d["id"] == entity), None)
        if not mine and given.get("agreed") is not True:
            raise ValueError("Somebody else goes on the map only when they agreed to it.")
        if not was and len(have) >= MOST:
            raise ValueError("That's as many as there can be.")
        agreed = "" if mine else was["agreed"] if was and was.get("agreed") else (today or dt.date.today()).isoformat()
        one = {"id": entity, "mine": mine, "agreed": agreed, "notify": notify, "battery": battery, "show": [s for s in SHOWS if s in (given.get("show") or ())]}
        write_private(FILE, json.dumps({"devices": [one if d is was else d for d in have] if was else [*have, one]}, indent=1))
        forget(entity)
    return listed()


def take_off(entity):
    with _lock:
        write_private(FILE, json.dumps({"devices": [d for d in listed() if d["id"] != entity]}, indent=1))
        forget(entity)
    return listed()


def forget(entity):
    for kept in (_asked, _rung):
        kept.pop(entity, None)
    _silent.discard(entity)


def choices():
    """Everybody and everything Home Assistant knows the place of, with what
    belongs to it, for you to pick from. No places here."""
    states = [s for s in ask("GET", "states") if isinstance(s, dict) and good_id(s.get("entity_id"))]
    phones = sorted(n for group in ask("GET", "services") if group.get("domain") == "notify" for n in group.get("services") or {} if NOTIFY.fullmatch(n))
    try:
        whose = {w["id"]: w for w in ask("POST", "template", {"template": WHOSE})}
    except (urllib.error.HTTPError, ValueError, KeyError, TypeError):
        whose = {}
    out = []
    for s in states:
        a, kind = s.get("attributes") or {}, s["entity_id"].split(".")[0]
        if kind == "device_tracker" and a.get("source_type") != "gps" and a.get("latitude") is None:
            continue  # a router's or Bluetooth's: it knows who's home and no more
        own = [t for t in (a.get("source"), *(a.get("device_trackers") or ())) if isinstance(t, str)] if kind == "person" else [s["entity_id"]]
        match = next((whose[t] for t in own if t in whose and whose[t].get("notify") in phones), {})
        battery = match.get("battery")
        out.append({"id": s["entity_id"], "kind": kind, "name": name_of(s), "notify": match.get("notify", ""), "battery": battery if isinstance(battery, str) and BATTERY.fullmatch(battery) else ""})
    return {"choices": sorted(out, key=lambda c: (c["kind"] != "person", c["name"].lower())), "phones": phones}


# ------------------------------------------------------------- where they are

def name_of(state):
    """Its name as plain words: another app's text, so no line breaks or control characters."""
    said = " ".join("".join(c if c.isprintable() else " " for c in str((state.get("attributes") or {}).get("friendly_name") or "")).split())
    return said[:80] or state["entity_id"].split(".")[1].replace("_", " ")


def number(value, low, high):
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) and low <= n <= high else None


def when(state):
    """When it last told Home Assistant anything, in seconds, or 0."""
    times = []
    for k in ("last_reported", "last_updated"):
        try:
            times.append(dt.datetime.fromisoformat(state[k].replace("Z", "+00:00")).timestamp())
        except (KeyError, AttributeError, ValueError):
            continue
    return max(times, default=0)


def state_of(entity):
    """Its state, or None when Home Assistant doesn't have it any more."""
    try:
        got = ask("GET", f"states/{entity}", timeout=10)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return got if isinstance(got, dict) and got.get("entity_id") == entity else None


def one_place(d):
    """What may show of one on the list, as Home Assistant has it now."""
    may = d.get("show") or []
    out = {"id": d["id"], "mine": d.get("mine") is True, "agreed": str(d.get("agreed") or ""), "canAsk": bool(d.get("notify")), "canRing": bool(d.get("notify")) and "ring" in may, "exact": "exact" in may}
    s = state_of(d["id"])
    if not s:
        return {**out, "name": d["id"].split(".")[1].replace("_", " "), "gone": True, "at": 0, "place": ""}
    a, source = s.get("attributes") or {}, s
    if d["id"].startswith("person.") and good_id(a.get("source")):
        source = state_of(a["source"]) or s  # the person's own time moves when their name does
    said = str(s.get("state") or "")[:80]
    known = said not in ("unknown", "unavailable", "")
    out.update(name=name_of(s), at=int(when(source)), place="" if said == "not_home" or not known else said, home=said == "home", known=known)
    lat, lon = number(a.get("latitude"), -90, 90), number(a.get("longitude"), -180, 180)
    if "exact" in may and lat is not None and lon is not None:
        out.update(lat=lat, lon=lon, accuracy=number(a.get("gps_accuracy"), 0, 1e6))
    if "battery" in may:
        level = number((source.get("attributes") or {}).get("battery_level"), 0, 100)
        if level is None and isinstance(d.get("battery"), str) and BATTERY.fullmatch(d["battery"]):
            level = number((state_of(d["battery"]) or {}).get("state"), 0, 100)
        out["battery"] = level
    return out


def connected():
    return all(hass())


def look(viewer="", start=None):
    """Where everybody on the list is now. start: True asks the phones again
    and again for this viewer, for a quarter of an hour at most; False stops
    that. Nothing is asked unless somebody's page keeps coming here."""
    if not connected():
        return {"connected": False, "devices": [], "liveFor": 0, "now": int(time.time())}
    now = time.time()
    with _lock:
        for v in [v for v, until in _live.items() if until <= now]:
            del _live[v]
        if start is not None and isinstance(viewer, str) and VIEWER.fullmatch(viewer):
            _live.pop(viewer, None)
            if start and len(_live) < 50:
                _live[viewer] = now + LIVE
        left = _live.get(viewer, 0) - now if isinstance(viewer, str) else 0
    if left > 0:
        ask_phones(now)
    with _reading:
        have = listed()
        if _seen["for"] != have or time.monotonic() - _seen["at"] > FRESH:
            _seen.update({"at": time.monotonic(), "for": have, "got": [one_place(d) for d in have]})
        got = _seen["got"]
    return {"connected": True, "now": int(time.time()), "liveFor": max(0, int(left)),
            "devices": [{**d, "ringing": now - _rung.get(d["id"], 0) < RINGS, "silent": d["id"] in _silent} for d in got]}


def ask_phones(now):
    """Every phone on the list that wasn't asked in the last seconds, each by
    itself so a slow one doesn't hold up the page."""
    with _lock:
        due = [d["id"] for d in listed() if d.get("notify") and now - _asked.get(d["id"], 0) >= EVERY]
        _asked.update(dict.fromkeys(due, now))
    for entity in due:
        threading.Thread(target=try_to_say, args=(entity, "where"), name="live-map", daemon=True).start()


def try_to_say(entity, what):
    try:
        say(entity, what)
    except (LookupError, OSError, ValueError):
        _silent.add(entity)


def say(entity, what):
    """One of the three things in SAY, to a phone on the list."""
    d = next((d for d in listed() if d["id"] == entity), None)
    if not d or what not in SAY:
        raise ValueError("That isn't on the map.")
    if what != "where" and "ring" not in (d.get("show") or ()):
        raise ValueError("This one isn't to be rung.")
    if not isinstance(d.get("notify"), str) or not NOTIFY.fullmatch(d["notify"]):
        raise ValueError("Home Assistant's app isn't on it, so it can't be reached.")
    ask("POST", f"services/notify/{d['notify']}", SAY[what], timeout=20)
    _silent.discard(entity)


def ring(entity, on):
    say(entity, "ring" if on else "quiet")
    with _lock:
        _rung.pop(entity, None)
        if on:
            _rung[entity] = time.time()
