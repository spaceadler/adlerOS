"""The house by your calendar: when an event starts (or a while before), when
it's over, or when your alarm rings, the lights go off, a scene is set, or one
thing is switched. The rules are yours, made in Home, in data/house.json;
Home Assistant does the switching. A lock, a door or an alarm system can't be in
one."""
import datetime as dt
import json
import re
import secrets
import threading
import time

from core.config import DATA
from core.util import write_private
from features.alerts import moment, now, once, soon_events, was_told
from features.birthdays import is_birthdays
from features.clock import clock_get
from features.hass import ENTITY, ask, hass, hass_do
from features.time_alarm import ring_time

FILE = DATA / "house.json"
WHEN = ("start", "end", "alarm")
# What a rule may switch, and how.
MAY = {**{kind: ("on", "off") for kind in ("light", "switch", "input_boolean", "fan", "media_player")}, "scene": ("press",), "script": ("press",)}
EVENING, LATE = 17, dt.timedelta(minutes=5)  # a rule missed by more than this is skipped
MOST = 40
_lock = threading.Lock()


def rules():
    try:
        got = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return []
    return [r for r in got if isinstance(r, dict) and r.get("id")] if isinstance(got, list) else []


def checked(given):
    """One rule as the page sent it, or ValueError in words."""
    if not isinstance(given, dict) or given.get("when") not in WHEN:
        raise ValueError("Pick when.")
    before, words, entity, do = given.get("before") or 0, " ".join(str(given.get("words") or "").split())[:100], given.get("entity"), given.get("do")
    if type(before) is not int or not 0 <= before <= 180:
        raise ValueError("Up to three hours before.")
    if entity == "lights":
        good = do == "off"
    else:
        good = isinstance(entity, str) and ENTITY.fullmatch(entity) and do in MAY.get(entity.split(".")[0], ())
    if not good:
        raise ValueError("Pick what happens.")
    return {"when": given["when"], "before": before if given["when"] == "start" else 0, "words": "" if given["when"] == "alarm" else words,
            "place": given.get("place") is True, "evening": given.get("evening") is True, "entity": entity, "do": do, "name": str(given.get("name") or "")[:200],
            "on": given.get("on") is not False}


def change(body):
    """{add: rule}, {remove: id} or {id, on}. Gives the rules."""
    with _lock:
        have = rules()
        if "add" in body:
            if len(have) >= MOST:
                raise ValueError("That's as many as there can be.")
            have.append({"id": secrets.token_hex(6), **checked(body["add"])})
        elif "remove" in body:
            have = [r for r in have if r["id"] != body["remove"]]
        else:
            for r in have:
                if r["id"] == body.get("id"):
                    r["on"] = body.get("on") is True
        write_private(FILE, json.dumps(have, ensure_ascii=False, indent=1))
    return have


def fits(rule, event, start):
    if event["allDay"] or event.get("status") == "CANCELLED" or is_birthdays(event.get("href") or ""):
        return False
    if rule["place"] and not (event.get("location") or "").strip():
        return False
    if rule["evening"] and start.hour < EVENING:
        return False
    return all(re.search(rf"(?<!\w){re.escape(w)}", event["title"], re.I) for w in rule["words"].split())


def alarms(at):
    """[(its key, when it rings)] of today's: the ones on, on this day of the week."""
    found = []
    for a in (clock_get().get("data") or {}).get("alarms") or []:
        try:
            # One that rings once goes off as it rings: lastRang still says so.
            rang = a.get("lastRang") == int(at.timestamp() // 60)
            if (a.get("on") or rang) and (not a.get("days") or (at.weekday() + 1) % 7 in a["days"]):
                found.append((a["id"], ring_time(a, at.date(), at.tzinfo) if a.get("first") else at.replace(hour=a["h"], minute=a["m"], second=0, microsecond=0)))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return found


def due(rule, at):
    """The keys of what this rule should act on now."""
    if rule["when"] == "alarm":
        times = alarms(at)
    else:
        times = []
        for e in soon_events(120):
            if not e["allDay"]:
                start, end = moment(e["start"]).astimezone(at.tzinfo), moment(e["end"]).astimezone(at.tzinfo)
                if fits(rule, e, start):
                    times.append((f"{e['id']}|{e['start']}", end if rule["when"] == "end" else start - dt.timedelta(minutes=rule["before"])))
    return [f"house|{rule['id']}|{key}|{t:%Y-%m-%d %H:%M}" for key, t in times if dt.timedelta(0) <= at - t < LATE]


def act(rule):
    if rule["entity"] == "lights":
        lit = [s["entity_id"] for s in ask("GET", "states") if s["entity_id"].startswith("light.") and s.get("state") == "on"]
        if lit:
            ask("POST", "services/light/turn_off", {"entity_id": lit}, timeout=30)
    else:
        hass_do(rule["entity"], rule["do"])


def look():
    todo = [r for r in rules() if r.get("on")]
    if not todo or not all(hass()):
        return
    at = now()
    for r in todo:
        for key in due(r, at):
            if not was_told(key):
                act(r)  # first: when Home Assistant is away, the next look tries again
                once(key)


def start_house():
    def watch():
        said = ""
        while True:
            try:
                look()
                said = ""
            except Exception as e:  # Home Assistant or the calendar is away
                if repr(e) != said:
                    said = repr(e)
                    print(f"house: {said[:300]}", flush=True)
            time.sleep(15)
    threading.Thread(target=watch, name="house", daemon=True).start()
