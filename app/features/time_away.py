"""Away at home while you're on a trip, for a trip you turned it on for. On its
first day, at a time you set, what you picked is turned off (or on), once. When
the trip is over, or you press the button, what that really changed can go back
the way it was.

Only lights, switches, fans and speakers can be picked. Locks, doors, covers,
valves, heating and alarm systems can't, nor can scenes and scripts, since
those may hold anything, a lock too; and no helper of Home Assistant's that
your own automations there may go by. A switch named like a door is refused."""
import datetime as dt
import re

from features import trips
from features.alerts import now
from features.hass import ENTITY, ask, hass, hass_do
from features.time_alarm import CLOCK, moment
from features.time_watch import KINDS, Kind, move, note, of, one, put
from register.shared import line

MAY = ("light", "switch", "fan", "media_player")
DOORS = re.compile(r"(?<![a-z])(doors?|gates?|garages?|openers?|alarms?|sirens?|valves?)(?![a-z])|(?<![cb])lock|schloss|(haus|garten|garagen)t(ü|ue|o)r", re.I)
MOST = 40


def allowed(entity, name=""):
    return isinstance(entity, str) and bool(ENTITY.fullmatch(entity)) and entity.split(".")[0] in MAY and not (entity.startswith("switch.") and DOORS.search(f"{entity} {name}".replace("_", " ")))


def choices():
    """What may be picked, by name, as Home Assistant has it now."""
    found = []
    for s in ask("GET", "states", timeout=10):
        a = s.get("attributes") or {}
        name = line(a.get("friendly_name") or s["entity_id"], 100)
        if allowed(s["entity_id"], name):
            found.append({"id": s["entity_id"], "name": name, "state": str(s.get("state"))[:20]})
    return sorted(found, key=lambda d: d["name"].casefold())


def states():
    return {s["entity_id"]: s for s in ask("GET", "states", timeout=10)}


def checked(given):
    things = given.get("things")
    if not isinstance(things, list) or not 0 < len(things) <= MOST:
        raise ValueError("Pick what happens.")
    there, out = {c["id"]: c for c in choices()}, {}
    for t in things:
        if not isinstance(t, dict) or t.get("do") not in ("on", "off") or t.get("id") not in there:
            raise ValueError("That can't be part of it.")
        out[t["id"]] = {"id": t["id"], "do": t["do"], "name": there[t["id"]]["name"]}
    at, back = given.get("at") or "", given.get("back") or ""
    if not CLOCK.fullmatch(str(at)) or back and not CLOCK.fullmatch(str(back)):
        raise ValueError("Give it a time.")
    return {"things": list(out.values()), "at": at, "back": back}


def setting(trip_id):
    """What's turned on for a trip, or None, and when that is."""
    trip, w = trips.one(trip_id), of("away", trip_id)
    return {"trip": trip["title"], "away": w and {"id": w["id"], "kind": "away", "words": says(w), "on": w["on"], "state": w["state"], "said": w["said"], **{k: w["about"][k] for k in ("things", "at", "back")}}}


def save(given):
    """{trip, things: [{id, do}], at, back}. Made again, it starts over."""
    trip = trips.one(str(given.get("trip")))
    if trip["to"] < now().date().isoformat():
        raise ValueError("That trip is over.")
    was = of("away", trip["id"])
    if was and was["state"] == "away":
        raise ValueError("It's away now. Put things back first.")
    put("away", trip["id"], {"trip": trip["id"], **checked(given), "was": {}})
    return setting(trip["id"])


def look(lines):
    at, out = now(), {}
    for w in lines:
        try:
            trip = trips.one(w["about"]["trip"])
        except KeyError:
            out[w["id"]] = None
            continue
        first, last = (dt.date.fromisoformat(trip[k]) for k in ("from", "to"))
        if w["state"] == "waiting":
            if at.timestamp() >= moment(first, w["about"]["at"], at.tzinfo).timestamp():
                out[w["id"]] = "over" if at.date() > last else "start"
        elif w["about"]["back"] and at.timestamp() >= moment(last, w["about"]["back"], at.tzinfo).timestamp():
            out[w["id"]] = "back"
    if any(why in ("start", "back") for why in out.values()):
        if not all(hass()):
            raise LookupError("not set up")
        ask("GET", "config", timeout=10)  # away itself: nothing is taken yet, and the next look tries again
    return out


def do_each(things):
    """Each by itself: one that fails doesn't stop the others. Gives (done, not)."""
    done, failed = [], []
    for t in things:
        try:
            if not allowed(t["id"], t["name"]):
                raise ValueError("not allowed")
            hass_do(t["id"], t["do"])
            done.append(t)
        except (LookupError, OSError, ValueError):
            failed.append(t)
    return done, failed


def words(done, failed):
    say = lambda some: ", ".join(f"{t['name']} {t['do']}" for t in some[:8]) + (f" and {len(some) - 8} more" if len(some) > 8 else "")
    return " ".join(x for x in (f"{say(done)}." if done else "Nothing had to change.", f"Didn't work: {say(failed)}." if failed else "") if x)


def act(w, why):
    if why == "over":
        return "The trip was over before anything was done."
    if why == "back":
        return put_back(w)
    have = states()
    change = [t for t in w["about"]["things"] if t["id"] in have and not same(have[t["id"]], t["do"])]
    done, failed = do_each(change)
    # What it changed, and only that, can go back.
    note(w["id"], {**w["about"], "was": {t["id"]: "on" if t["do"] == "off" else "off" for t in done}})
    return "away", f"Away: {words(done, failed)}"


def same(state, do):
    """Whether it's that way already. A speaker that's playing or idle is on."""
    return (str(state.get("state")) in ("off", "standby", "unavailable")) == (do == "off")


def put_back(w):
    """What it changed, the way it was, unless you changed it yourself since."""
    have = states()
    names = {t["id"]: t for t in w["about"]["things"]}
    todo = [{**names[i], "do": do} for i, do in (one(w["id"])["about"].get("was") or {}).items() if i in names and i in have and not same(have[i], do)]
    done, failed = do_each(todo)
    return f"Back: {words(done, failed)}"


def back_now(which):
    """Your click: back before the trip is over."""
    w = one(which)
    if w["kind"] != "away" or not move(which, "away", "doing"):
        raise ValueError("There's nothing to put back.")
    try:
        said = put_back(w)
    except (LookupError, OSError, ValueError):
        move(which, "doing", "away", w["said"])
        raise
    move(which, "doing", "done", said)
    return {"said": said}


def says(w):
    a = w["about"]
    try:
        trip = f"“{line(trips.one(a['trip'])['title'], 100)}”"
    except KeyError:
        trip = "a trip that's gone"
    what = ", ".join(f"{t['name']} {t['do']}" for t in a["things"][:4]) + (f" and {len(a['things']) - 4} more" if len(a["things"]) > 4 else "")
    return f"On the first day of {trip} at {a['at']}: {what}" + (f". Back on its last day at {a['back']}" if a["back"] else "")


KINDS["away"] = Kind(60, look, act, says)
