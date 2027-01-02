"""Around an event in Calendar: who's coming and how to write to them, photos
of it once it's over, how often you were at its place and how long the way
took, and a voice memo recorded during it. And what other apps have on the
days Calendar shows: planned meals, trips and planned recordings. Each part is
asked for by itself when you open an event, so an app that's away leaves out
its own part and nothing else. Nothing is kept."""
import datetime as dt
import statistics
from concurrent.futures import ThreadPoolExecutor

import register
from features import chats_people, people, trips, viniplay
from features.carddav import carddav_state
from features.gallery import gallery_asset_lite, immich_json
from features.links import links_of
from features.memos import memos
from features.places import opened, places_all
from features.ready import LATE
from features.recipes import plan
from register import AWAY
from register.calendar import spots, where
from register.shared import line, midnight

PHOTOS, WAYS, MANY = 24, 400, 40  # shown; ways looked at; people of one event
DAY = dt.timedelta(days=1)


def moments(start, end, viewer):
    """An event's two ends as the page has them: days, or moments with a zone."""
    a, z = (midnight(x, viewer) if len(x) == 10 else dt.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (start, end))
    if not a.tzinfo or not z.tzinfo or z < a or z - a > 60 * DAY:
        raise ValueError("start and end: days or moments")
    return a, z


# ------------------------------------------------------------ who's coming

def coming(uid, viewer):
    """[{id, name, chat, email}] of who's in the event and certainly one of
    your contacts, and the names it has that nobody was found for. chat: the
    newest one that's known to be theirs, by their number or because you said
    so. Nothing is written or sent here: the page opens a chat, or a new mail."""
    event = register.get("event", uid, viewer)
    if not event:
        raise LookupError("That event isn't there any more.")
    you, known = people.you(), people.contacts()
    who = [p for p in event.who if p not in you][:MANY]
    cards = {c["id"]: c for c in card_list()}

    def one(person):
        mail = next((e for e in emails(cards.get(person)) if people.who("email", e) == person), "")
        return {"id": person, "name": known.get(person, ""), "chat": chat_of(person), "email": mail}
    with ThreadPoolExecutor(4) as pool:
        found = [p for p in pool.map(one, who) if p["name"]]
    return {"people": found, "names": [line(n, 100) for n in event.names][:MANY]}


def card_list():
    try:
        return carddav_state()[1]
    except AWAY:
        return []


def emails(card):
    out = []
    for e in (card or {}).get("emails") or []:
        value = e.get("value") if isinstance(e, dict) else e
        if isinstance(value, str) and "@" in value:
            out.append(value)
    return out


def chat_of(person):
    try:
        chats = [c for c in chats_people.person(person)["chats"] if not c["old"]]
    except AWAY:
        return None
    return {"room": chats[0]["room"], "app": chats[0]["app_name"] or "Chats"} if chats else None


# ------------------------------------------------------ once it's over

def photos(start, end, viewer):
    """The photos taken while it was on, once it's over."""
    a, z = moments(start, end, viewer)
    if z > dt.datetime.now(viewer):
        return {"photos": [], "total": 0}
    got = immich_json("search/metadata", body={"takenAfter": a.isoformat(), "takenBefore": (z - dt.timedelta(milliseconds=1)).isoformat(), "size": 200, "page": 1, "order": "asc", "withExif": True}, method="POST")["assets"]
    items = [x for x in got.get("items") or [] if not x.get("isTrashed")]
    return {"photos": [gallery_asset_lite(x) for x in items[:: max(1, len(items) // PHOTOS)][:PHOTOS]], "total": len(items), "more": bool(got.get("nextPage"))}


def recorded(uid, start, end, viewer):
    """Voice memos recorded while it was on, or on the way out, that aren't
    linked to it yet. A memo's time is when it ended."""
    a, z = moments(start, end, viewer)
    if z - a >= DAY:
        return {"memos": []}
    have = {x["key"] for x in links_of("event", uid) if x["kind"] == "memo"}
    got = memos(a.astimezone(viewer).date().isoformat(), (z + LATE).astimezone(viewer).date().isoformat(), viewer)
    return {"memos": [{"path": m["path"], "name": m["name"], "at": m["at"]} for m in got if a.timestamp() < m["at"] <= (z + LATE).timestamp() and m["path"] not in have][:10]}


# ------------------------------------------------------ its place

def place_of(location, viewer):
    """What you know of the place an event is at, when it's one you named."""
    there = next(iter(where(location, spots(viewer))), None)
    if not there or not there.id:
        return {"place": None}
    known = next((p for p in places_all(viewer)["places"] if p["id"] == there.id and not p["hidden"]), None)
    if not known:
        return {"place": None}
    return {"place": {"id": known["id"], "name": known["says"], "visits": known["visits"], "last": known["last"], "ways": ways_to(known["id"])}}


def ways_to(place):
    """[{from, minutes, times}]: how long the way there took from where you
    came from, the middle one of all of them, the usual ways first. Only when
    both ends are known and nothing hidden is in between."""
    with opened() as db:
        rows = db.execute("SELECT s.start, s.stop, s.about, s.place, p.name, p.hidden FROM stays s JOIN places p ON p.id = s.place WHERE s.start >= coalesce((SELECT min(start) - 86400 FROM"
                          " (SELECT start FROM stays WHERE place = ? ORDER BY start DESC LIMIT ?)), 0) ORDER BY s.start", (place, WAYS)).fetchall()
    took, names = {}, {}
    for before, here in zip(rows, rows[1:]):
        if here[3] != place or before[3] == place or before[2] or before[5] or not before[4]:
            continue
        seconds = here[0] - before[1]
        if 0 < seconds <= 6 * 3600:
            took.setdefault(before[3], []).append(seconds)
            names[before[3]] = before[4]
    usual = sorted(took, key=lambda p: -len(took[p]))[:3]
    return [{"from": line(names[p], 100), "minutes": max(1, round(statistics.median(took[p]) / 60)), "times": len(took[p])} for p in usual]


# ------------------------------------------------------ other apps' days

def meals(first, last, viewer):
    return [{"id": str(m["id"]), "day": m["day"], "meal": str(m.get("meal") or ""), "title": line(m["title"], 200), "recipe": (m.get("recipe") or {}).get("slug") or ""} for m in plan(first, last)["plan"]]


def trip_bars(first, last, viewer):
    return [{"id": t["id"], "title": line(t["title"], 200), "from": t["from"], "to": t["to"]} for t in trips.load()["trips"] if t["from"] <= last and t["to"] >= first]


def recordings(first, last, viewer):
    """What ViniPlay is still to record."""
    a, z, out = midnight(first, viewer).timestamp(), midnight(last, viewer, 1).timestamp(), []
    for r in viniplay.recordings()["waiting"]:
        start, stop = (dt.datetime.fromisoformat(r[k].replace("Z", "+00:00")).timestamp() for k in ("start", "stop"))
        if start < z and stop > a and stop > start:
            out.append({"id": str(r["id"]), "title": line(r["title"], 200), "channel": line(r["channel"], 100), "start": start, "stop": stop})
    return out


BARS = {"meals": meals, "trips": trip_bars, "recordings": recordings}


def bars(first, last, what, viewer):
    """One app's for the days Calendar shows. An app that isn't set up has none."""
    if what not in BARS:
        raise ValueError("meals, trips or recordings")
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days <= 100:
        raise ValueError("the days in order, up to a hundred")
    try:
        return {"items": BARS[what](first, last, viewer), "set": True}
    except LookupError:
        return {"items": [], "set": False}
