"""Search, inside your apps: events, tasks, people, the words of your notes,
your email, and what Trips, Places, Recipes, Documents, Code and Torrents have. The page asks for each by itself, so a slow mail server
doesn't hold up the rest."""
import datetime as dt
import threading
import time as clock
from concurrent.futures import ThreadPoolExecutor

import ical
from features import gitea, recipes, torrents, trips
from features.caldav import calendar_state
from features.carddav import card_public, carddav_state
from features.documents import paperless_json
from features.mail import MailError, accounts, find
from features.monica import contacts_list
from features.notes import vault_list, vault_search
from features.places import places_all
from features.tasks import tasks_read

MOST = 6  # of each
LISTS = 120  # seconds an app's whole list is kept, while you type
_lock, _lists = threading.Lock(), {}
BACK, AHEAD = dt.timedelta(days=5 * 366), dt.timedelta(days=366)


def has(words, *texts):
    """Every word is somewhere in these."""
    all_of_it = "\n".join(str(t or "") for t in texts).casefold()
    return all(w in all_of_it for w in words)


def events(q, viewer):
    """The ones still to come first, the nearest on top; then the last ones
    past. Of a repeating event, only the next time (or the last)."""
    words, now = q.casefold().split(), dt.datetime.now(viewer)
    about = lambda e: (e["title"], e["location"], e["description"])
    ahead, past = {}, {}
    calendars, there = calendar_state()
    for c in calendars:
        evs = [e for item in there.get(c["href"], (None, []))[1] if any(has(words, *about(e)) for e in item["events"]) for e in item["events"]]
        for o in ical.expand(evs, now.date() - BACK, now.date() + AHEAD, viewer):
            if not has(words, *about(o)):
                continue
            start, end = (dt.datetime.fromisoformat(o[k]) for k in ("start", "end"))
            start, end = (t if t.tzinfo else t.replace(tzinfo=viewer) for t in (start, end))
            one = (start, {"id": o["id"], "title": o["title"], "start": o["start"], "allDay": o["allDay"], "location": o["location"], "calendar": c["name"]})
            if end > now:
                ahead.setdefault(o["uid"], one)
            else:
                past[o["uid"]] = one
    past = [one for uid, one in past.items() if uid not in ahead]
    found = sorted(ahead.values(), key=lambda x: x[0]) + sorted(past, key=lambda x: x[0], reverse=True)
    return [one for _, one in found[:MOST]]


def tasks(q, viewer):
    return tasks_read("search", {"q": [q]})["tasks"][:MOST]


def people(q, viewer):
    words = q.casefold().split()
    number = "".join(ch for ch in q if ch.isdigit())
    try:
        cards = [card_public(c) for c in carddav_state()[1]]
    except LookupError:  # no address book: the people in Monica
        return [{"id": c["id"], "name": c["name"], "about": ""} for c in contacts_list(q)["contacts"][:MOST]]
    found = []
    for c in cards:
        phones, emails = ([x["value"] for x in c[k]] for k in ("phones", "emails"))
        dialled = len(number) > 3 and any(number in "".join(ch for ch in p if ch.isdigit()) for p in phones)
        if dialled or has(words, c["name"], c["nickname"], c["company"], *phones, *emails):
            found.append((not has(words, c["name"]), c["name"].casefold(), {"id": c["id"], "name": c["name"], "about": next(iter(phones + emails), c["company"])}))
    return [one for *_, one in sorted(found, key=lambda x: x[:2])[:MOST]]


def notes(q, viewer):
    found = [(not h["name"], {"path": f"{vault}/{h['path']}", "line": next(iter(h["lines"]), "")})
             for vault in vault_list() for h in vault_search(vault, q, limit=5000)]
    return [one for _, one in sorted(found, key=lambda x: x[0])[:MOST]]


def mail(q, viewer):
    """Every account at once, the newest first."""
    theirs = accounts()
    if not theirs:
        return []

    def ask(a):
        try:
            return find(a["id"], q, MOST)
        except MailError as e:
            return e
    with ThreadPoolExecutor(len(theirs)) as pool:
        got = list(pool.map(ask, theirs))
    if all(isinstance(g, MailError) for g in got):
        raise got[0]
    found = [m for g in got if not isinstance(g, MailError) for m in g]
    return sorted(found, key=lambda m: m["date"] or 0, reverse=True)[:MOST]


def listed(app, ask):
    now = clock.monotonic()
    with _lock:
        if app in _lists and now - _lists[app][0] < LISTS:
            return _lists[app][1]
    got = ask()
    with _lock:
        _lists[app] = (now, got)
    return got


def things(kind, rows, q, about):
    """The rows with every word, those with all of them in the name first, each
    as a thing that can be linked (features/links.py), which is how it opens."""
    words, found = q.casefold().split(), []
    for row in rows:
        key, title, sub, more = about(row)
        if has(words, title, sub, *more):
            found.append((not has(words, title), len(found), {"kind": kind, "key": str(key), "title": title, "sub": sub}))
    return [one for *_, one in sorted(found, key=lambda x: x[:2])[:MOST]]


def of_trips(q, viewer):
    rows = sorted(trips.load()["trips"], key=lambda t: t["from"], reverse=True)
    return things("trip", rows, q, lambda t: (t["id"], t["title"], t["from"] if t["from"] == t["to"] else f"{t['from']} to {t['to']}", (t["note"], *(x["text"] for x in t["list"]))))


def of_places(q, viewer):
    rows = [p for p in listed("places", lambda: places_all(viewer))["places"] if not p["hidden"]]
    return things("place", rows, q, lambda p: (p["id"], p["says"], p["town"] or "", (p["country"] or "",)))


def of_recipes(q, viewer):
    return things("recipe", listed("recipes", recipes.everything)["recipes"], q, lambda r: (r["slug"], r["name"], ", ".join(r["tags"][:3]), (r["about"], *r["tags"])))


def of_code(q, viewer):
    return things("repo", listed("code", gitea.repositories)["repos"], q, lambda r: (r["name"], r["name"], (r.get("about") or "")[:120], ()))


def of_torrents(q, viewer):
    return things("torrent", listed("torrents", torrents.torrents)["torrents"], q, lambda t: (t["id"], t["name"], t.get("category") or "", t.get("tags") or ()))


def of_documents(q, viewer):
    got = paperless_json("documents/", {"query": q, "page_size": MOST, "truncate_content": "true"})
    return [{"kind": "document", "key": str(d["id"]), "title": d.get("title") or "", "sub": (d.get("created") or "")[:10]} for d in got.get("results") or []]


INSIDE = {"events": events, "tasks": tasks, "people": people, "notes": notes, "mail": mail, "trips": of_trips, "places": of_places, "recipes": of_recipes,
          "documents": of_documents, "code": of_code, "torrents": of_torrents}


def inside(where, q, zone):
    q = " ".join(q.split())
    if len(q) < 2:
        return []
    try:
        return INSIDE[where](q, ical.named_zone(zone) or dt.timezone.utc)
    except LookupError:  # that app isn't set up
        return []
