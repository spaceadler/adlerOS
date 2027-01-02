"""Suggestions: what you might want to do next, each with its reason. Rules
over facts from the register, no AI. The kinds are in the other suggest_*.py.

A thread works them out every half hour, one kind after another, at the lowest
priority, and what it found stays in memory. A page only ever gets what's
there already. A kind that fails, or takes too long, has nothing to say and
holds up nothing else. What you said no to is in suggest_kept.py."""
import datetime as dt
import os
import threading
import time

import register
from features import people, suggest_kept as kept
from features import suggest_media, suggest_patterns, suggest_people, suggest_photos, suggest_tasks, suggest_trips  # noqa: F401 (each claims its kinds)
from features.alerts import now
from features.metrics import Off
from features.suggest_facts import Facts, Past
from features.suggest_kinds import KEY, KINDS, MOST, Away, NotThere, checked

FIRST, EVERY, FILLING, LOOK = 180, 1800, 300, 60  # seconds: after a start, between rounds, between them while the past is being read, between two looks you ask for
FILL = 90                           # seconds a round may spend on what lies longer back
DAY_MOST, SOON = 3, 14              # in Your Day; days until something counts as soon
NOT = {"not set up": "is not set up", "off in Metrics": "is off in Metrics"}
MINE = 50                           # of what you said no to, shown with their names

_lock, _wake, _past = threading.Lock(), threading.Event(), Past()
_found = {}    # {a kind: {"at": seconds, "day": the day it's about, "ones": [Suggestion], "why": why it has none}}
_running = {}  # {a kind: its thread}, also of the ones that took too long
_state = {"at": 0.0, "looking": False, "asked": 0.0}


# --------------------------------------------------------------- working it out

def suggest_keeper():
    os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 15)  # of this thread and the ones it starts
    _wake.wait(FIRST)
    while True:
        _wake.clear()
        more = False
        try:
            more = look()
        except Exception as e:  # noqa: BLE001 (the next one may work)
            print(f"suggestions: {e!r}"[:300], flush=True)
        here = now()
        midnight = dt.datetime.combine(here.date() + dt.timedelta(days=1), dt.time(0, 0, 10), here.tzinfo)
        _wake.wait(min(FILLING if more else EVERY, max(10, midnight.timestamp() - here.timestamp())))


def look(at=None):
    """One round. at: now, with your time zone. True when there's more of the past to read."""
    at = at or now()
    off, no = kept.off(), kept.noes()
    f = Facts(at, _past, {key for kind, key in no if kind == kept.PERSON})
    day = (at.date(), str(at.tzinfo))
    on = [k for k in KINDS.values() if k.id not in off]
    due = [k for k in on if k.id not in _found or _found[k.id]["day"] != day or _found[k.id]["until"] <= time.monotonic()]
    with _lock:
        _state["looking"] = True
        for k in KINDS:
            if k in off:
                _found.pop(k, None)
    try:
        more = _past.fill(f, {name for k in on for name in k.past}, time.monotonic() + FILL)
        for k in due:
            got = alone(k, f)
            # What saw only some of the past, or nothing, is asked again in the next round.
            sure = not got["why"] and f.whole(k.past)
            with _lock:
                _found[k.id] = {**got, "day": day, "until": time.monotonic() + (k.every * 3600 - 60 if sure else 0)}
    finally:
        with _lock:
            _state.update(at=time.time(), looking=False)
    return more


def alone(k, f):
    """{ones, why}: one kind in a thread of its own, for as long as it may take."""
    if k.id in _running and _running[k.id].is_alive():
        return {"ones": [], "why": "It's still busy."}
    box = {}

    def find():
        try:
            box["ones"] = tidy(k.find(f))
        except (NotThere, Off) as e:
            box["why"] = said_why(e)
        except Away as e:
            box["why"] = said_why(e)
        except Exception as e:  # noqa: BLE001 (the others go on)
            box["why"] = "It went wrong."
            print(f"suggestions: {k.id}: {type(e).__name__}", flush=True)  # not its words: a name could be in them
    thread = _running[k.id] = threading.Thread(target=find, name=f"suggest-{k.id}", daemon=True)
    thread.start()
    thread.join(k.limit)
    if thread.is_alive():
        return {"ones": [], "why": "It took too long."}
    return {"ones": box.get("ones", []), "why": box.get("why", "")}


def tidy(ones):
    found = {}
    for one in ones:
        try:
            found.setdefault(one.key, checked(one))
        except (ValueError, TypeError, AttributeError):
            continue
    return sorted(found.values(), key=lambda s: -s.strong)[:MOST]


def app_name(app):
    return {"hass": "Home", "iptv": "Live TV"}.get(app, app.replace("-", " ").capitalize())


def said_why(e):
    app, _, why = str(e).partition(": ")
    if app not in register.APPS:
        return "An app it needs isn't set up." if isinstance(e, NotThere) and not str(e).endswith(".") else str(e) if str(e).endswith(".") else "Something didn't answer."
    return f"{app_name(app)} {NOT.get(why, 'did not answer')}.".replace("is not", "isn't").replace("did not", "didn't")


# ------------------------------------------------------------- what's shown

def there(no, off, today):
    """[(Kind, Suggestion)] of what you haven't said no to."""
    with _lock:
        found = [(KINDS[k], s) for k, got in _found.items() if got["day"][0] == today for s in got["ones"]]
    never = {key for kind, key in no if kind == kept.PERSON}
    return [(k, s) for k, s in found if k.id not in off and s.person not in never and not (s.by and s.by < today.isoformat()) and not refused(no.get((k.id, s.key)), s)]


def refused(at, s):
    """Whether a no still counts: not for what began again after it."""
    return at is not None and (not s.since or s.since <= dt.datetime.fromtimestamp(at, now().tzinfo).date().isoformat())


def worth(k, s, today, seen=0):
    left = (dt.date.fromisoformat(s.by) - today).days if s.by else SOON
    return k.useful + 2 * max(0, 1 - left / SOON) + s.strong - seen / 2


def said(k, s):
    return {"kind": k.id, "name": k.name, "key": s.key, "what": s.what, "why": s.why, "say": s.say, "do": s.do, "fill": s.fill, "about": [t.said() for t in s.about], "person": s.person}


def shown_for(place):
    """The few for Your Day ("day"), or the one for an app. Being shown counts:
    after some days it rests."""
    if place != "day" and place not in register.APPS:
        raise ValueError("for: day, or an app")
    today = now().date()
    seen, best = kept.shown(today), {}
    for k, s in there(kept.noes(), kept.off(), today):
        n = seen.get((k.id, s.key), 0)
        if k.page_only or n >= k.good or place not in ("day", k.app) or place != "day" and not k.in_app:
            continue
        rank = (worth(k, s, today, n), k.id, s.key)
        if k.id not in best or rank > best[k.id][0]:
            best[k.id] = rank, k, s
    some = [(k, s) for _, k, s in sorted(best.values(), key=lambda x: x[0], reverse=True)[:DAY_MOST if place == "day" else 1]]
    if some:
        kept.show([(k.id, s.key) for k, s in some], today)
    return {"items": [said(k, s) for k, s in some]}


def page():
    """Everything there is, and every kind with its switch."""
    no, off, today = kept.noes(), kept.off(), now().date()
    every = sorted(there(no, off, today), key=lambda x: (-worth(*x, today), x[0].id, x[1].key))
    with _lock:
        why, state = {k: got["why"] for k, got in _found.items()}, dict(_state)
    kinds = [{"id": k.id, "name": k.name, "about": k.about, "reads": [app_name(a) for a in k.reads], "private": k.private, "page_only": k.page_only, "on": k.id not in off,
              "why": why.get(k.id, "" if k.id in off else "It hasn't been looked at yet.")} for k in KINDS.values()]
    return {"items": [said(k, s) for k, s in every], "kinds": kinds, "at": state["at"], "looking": state["looking"], "no": sum(kind != kept.PERSON for kind, _ in no)}


def dismissed():
    """What you said no to, by the names they have now: none is kept."""
    noes, names = kept.noes(), people.contacts()
    with _lock:
        titles = {(k, s.key): s.what for k, got in _found.items() for s in got["ones"]}
    ones = [(kind, key, at) for (kind, key), at in noes.items() if kind in KINDS]
    return {"items": [{"kind": kind, "name": KINDS[kind].name, "key": key, "at": at, "what": titles.get((kind, key)) or called(KINDS[kind], key)} for kind, key, at in ones[:MINE]],
            "more": max(0, len(ones) - MINE), "never": [{"person": key, "name": names.get(key) or "Somebody who isn't in Contacts any more"} for kind, key in noes if kind == kept.PERSON]}


def called(k, key):
    if k.called:
        return k.called(key) or "Something that isn't there any more"
    kinds = (k.thing,) if k.thing else register.APPS[k.app].kinds
    for kind in kinds:
        try:
            thing = register.get(kind, key, now().tzinfo)
        except register.AWAY:
            return "Its app didn't answer"
        if thing:
            return thing.title
    return "Something that isn't there any more"


# ------------------------------------------------------------- what you say

def known(kind, key):
    if not isinstance(kind, str) or kind not in KINDS:
        raise LookupError("There's no such kind of suggestion.")
    if not isinstance(key, str) or not 0 < len(key) <= KEY:
        raise ValueError("key: what it's about")


def no(kind, key):
    known(kind, key)
    kept.no(kind, key)


def back(kind, key):
    known(kind, key)
    kept.back(kind, key)


def turn(kind, on):
    if not isinstance(kind, str) or kind not in KINDS:
        raise LookupError("There's no such kind of suggestion.")
    if not isinstance(on, bool):
        raise ValueError("on: true or false")
    kept.turn(kind, on)
    if on:
        look_again()


def never(person, on):
    if not isinstance(person, str) or not isinstance(on, bool):
        raise ValueError("person: a contact, on: true or false")
    if not on:
        kept.back(kept.PERSON, person)
        look_again()
    elif person in people.contacts():
        kept.no(kept.PERSON, person)
    else:
        raise LookupError("They aren't in Contacts.")


def changed(names, found):
    """A metric was turned off or on. names: what's in memory of the past to
    forget. found: whether what was found may be different now."""
    _past.drop(names)
    with _lock:
        if found:
            _found.clear()
    if found or names:
        look_again()


def look_again(all_of_it=False):
    """Soon, in the background. At most once a minute."""
    with _lock:
        if all_of_it:
            for got in _found.values():
                got["until"] = 0
        if time.monotonic() - _state["asked"] < LOOK and _state["asked"]:
            return False
        _state["asked"] = time.monotonic()
    _wake.set()
    return True
