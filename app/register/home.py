"""Home in the register: the devices in Home Assistant, and what it remembers
happened with the ones that matter: a door that opened, smoke, gas and water,
an alarm, a battery running low, and who came and went. Home Assistant is
asked when somebody asks here, and has about ten days."""
import datetime as dt
import re
import urllib.error
import urllib.parse

from features import people
from features.alerts import BATTERY_LOW, DANGER
from features.hass import ENTITY, SHOWN, ask, hass_home, rooms
from features.house_days import AT_ONCE, AWAY, BACK, ON, OPENS
from register import SOME, App, Happened, Thing, register
from register.shared import LONGEST, good, has, line

KNOWN = {"smoke": "smoke", "gas": "gas", "carbon_monoxide": "gas", "moisture": "water", "safety": "alarm", "tamper": "alarm"}
STATE = re.compile(r"[a-z_]{1,30}|-?\d{1,9}(\.\d{1,9})?")  # a sensor's can be any text at all


def thing(d):
    """of a device as Home has it. who: the contact a person in Home Assistant is called like."""
    state = d["state"] if STATE.fullmatch(str(d.get("state"))) else ""
    who = people.who("name", d["name"]) if d["kind"] == "person" else None
    return Thing("device", d["id"], d["name"][:LONGEST], who=(who,) if who else (), names=(line(d["name"]),) if d["kind"] == "person" and not who else (),
                 about=line(", ".join(x for x in (d.get("room"), state.replace("_", " ")) if x)))


def plain(s, room=""):
    """One of Home Assistant's states as thing() takes it."""
    return {"id": s["entity_id"], "kind": s["entity_id"].split(".")[0], "name": str((s.get("attributes") or {}).get("friendly_name") or s["entity_id"]), "state": s.get("state"), "room": room}


def find(words, viewer):
    got = hass_home()
    called = {r["id"]: r["name"] for r in got["rooms"]}
    found = [{**d, "room": called.get(d["room"])} for d in got["devices"]]
    return sorted(good(thing, (d for d in found if has(words, d["name"], d["room"]))), key=lambda t: not has(words, t.title))


def get(kind, key, viewer):
    if not ENTITY.fullmatch(key) or key.split(".")[0] not in SHOWN:
        return None
    try:
        state = ask("GET", f"states/{key}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return thing(plain(state, next((r["name"] for r in rooms()["rooms"] if key in r["has"]), "")))


# ------------------------------------------------------------- what happened

def watched(s, hidden):
    """What one tells: [(the event, whether a state is it, the words)]."""
    kind, what, name = s["entity_id"].split(".")[0], (s.get("attributes") or {}).get("device_class"), line(plain(s)["name"])
    if kind == "person":
        return [("came", lambda x: x == "home", f"{name} came home"), ("left", lambda x: x != "home", f"{name} left home")]
    if kind == "binary_sensor" and what in DANGER:
        return [(KNOWN[what], lambda x: x == "on", f"{DANGER[what]}: {name}")]
    if kind == "alarm_control_panel":
        return [("alarm", lambda x: x == "triggered", f"{name} went off")]
    if what == "battery" and kind in ("binary_sensor", "sensor"):
        return [("battery", (lambda x: x == "on") if kind == "binary_sensor" else (lambda x: float(x) <= BATTERY_LOW), f"{name} is low")]
    if what in OPENS and kind in ("cover", "binary_sensor") and s["entity_id"] not in hidden:
        return [("opened", lambda x: x in ON[kind], f"{name} opened")]
    return []


def changes(points, is_it):
    """When it became so, among [{last_changed, state}] in order. The first is
    how it was before. Away for a while and back as it was isn't a change."""
    was = None
    for p in points:
        if p.get("state") in AWAY:
            continue
        now = is_it(p["state"])
        if now and was is False:
            yield dt.datetime.fromisoformat(p["last_changed"].replace("Z", "+00:00")).timestamp()
        was = now


def lately(since, viewer):
    """A battery around the limit goes under it again and again, so that's
    told once a day."""
    now = dt.datetime.now(dt.timezone.utc)
    start = max(dt.datetime.fromtimestamp(max(0, since), dt.timezone.utc), now - dt.timedelta(days=BACK))
    states, hidden = ask("GET", "states"), set(rooms()["hidden"])
    found = {s["entity_id"]: (s, tells) for s, tells in good(lambda s: (s, watched(s, hidden)), states) if tells}
    names, out = sorted(found), {}

    def happened(points):
        s, tells = found[points[0]["entity_id"]]
        one, all_of_it = thing(plain(s)), []
        for event, is_it, words in tells:
            for at in changes(points, is_it):
                when = dt.datetime.fromtimestamp(at, viewer).date() if event == "battery" else int(at)
                all_of_it.append(Happened(f"device-{event}-{s['entity_id']}-{when}", event, at, one, words))
        return all_of_it
    for i in range(0, len(names), AT_ONCE):
        query = urllib.parse.urlencode({"end_time": f"{now + dt.timedelta(minutes=1):%Y-%m-%dT%H:%M:%SZ}", "filter_entity_id": ",".join(names[i:i + AT_ONCE]), "minimal_response": "", "no_attributes": ""})
        for all_of_it in good(happened, ask("GET", f"history/period/{start:%Y-%m-%dT%H:%M:%SZ}?{query}", timeout=60)):
            for h in all_of_it:
                if since < h.at <= now.timestamp():
                    out.setdefault(h.id, h)
    return sorted(out.values(), key=lambda h: h.at)


register(App("hass", ("device",), outside=SOME, find=find, get=get, lately=lately,
             events={"opened": "A door or a window opened", "smoke": "Smoke", "gas": "Gas or carbon monoxide", "water": "Water where there shouldn't be any", "alarm": "An alarm went off", "battery": "A battery is low",
                     "came": "Somebody came home", "left": "Somebody left home"}))
