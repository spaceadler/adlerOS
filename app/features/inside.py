"""Search, inside your apps: events, tasks, people, the words of your notes
and your email. The page asks for each by itself, so a slow mail server
doesn't hold up the rest."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import ical
from features.caldav import calendar_state
from features.carddav import card_public, carddav_state
from features.mail import MailError, accounts, find
from features.monica import contacts_list
from features.notes import vault_list, vault_search
from features.tasks import tasks_read

MOST = 6  # of each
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


INSIDE = {"events": events, "tasks": tasks, "people": people, "notes": notes, "mail": mail}


def inside(where, q, zone):
    q = " ".join(q.split())
    if len(q) < 2:
        return []
    try:
        return INSIDE[where](q, ical.named_zone(zone) or dt.timezone.utc)
    except LookupError:  # that app isn't set up
        return []
