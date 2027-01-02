"""The calls you make in Phone, and the ones you write down in Contacts, for
looking back on a day, for Your Year and for a person's page. Phone's Recents
are only the last hundred; here every one stays (data/calls.db) until you
remove it there. A browser can't see the phone's own calls, so a call you got
is here only when you wrote it down (Monica)."""
import datetime as dt
import sqlite3
import urllib.error
from collections import Counter, defaultdict

from core.config import DATA
from core.kept import Kept
from features import metrics
from features.carddav import carddav_state
from features.monica import monica_kept
from features.monica_more import app_ids, on

SHOWN, PAGES, FRESH = 40, 20, 600
AWAY = (LookupError, OSError, ValueError, KeyError, TypeError, sqlite3.Error)  # an app that isn't there, or didn't answer
_kept = Kept(DATA / "calls.db", "CREATE TABLE IF NOT EXISTS calls (at INTEGER, number TEXT, name TEXT, UNIQUE (at, number));")


def tail(number):
    """What tells a number apart: its last nine digits (+41 79… is 079…)."""
    return "".join(c for c in str(number or "") if c.isdigit())[-9:]


def keep(recents):
    """The calls Phone has in its Recents; one it told already stays once."""
    if not metrics.on("calls"):
        return
    good = [(int(r["at"] // 1000), r["number"][:60], str(r.get("name") or "")[:200]) for r in recents
            if isinstance(r, dict) and type(r.get("at")) in (int, float) and 0 < r["at"] < 4e12 and isinstance(r.get("number"), str) and r["number"]]
    with _kept as db:
        db.executemany("INSERT OR IGNORE INTO calls VALUES (?, ?, ?)", good)


def forget(at=None, number=None):
    """One you removed from Recents, or all of them."""
    with _kept as db:
        if at is None:
            db.execute("DELETE FROM calls")
        else:
            db.execute("DELETE FROM calls WHERE at = ? AND number = ?", (int(at) // 1000, str(number)[:60]))  # as keep() has it


def monicas(kind):
    """All of Monica's calls, or what you did together; [] without Monica."""
    found = []
    try:
        for page in range(1, PAGES + 1):
            got = monica_kept(kind, {"limit": 100, "page": page}, FRESH)
            found += got.get("data") or []
            if page >= ((got.get("meta") or {}).get("last_page") or 1):
                break
    except (LookupError, urllib.error.HTTPError, OSError, ValueError):
        pass
    return found


def only_one(pairs):
    """{what: whose} of (what, (id, name)) pairs, without what two people
    have: it can't be told which of them it is."""
    found = defaultdict(dict)
    for what, whose in pairs:
        found[what][whose[0]] = whose
    return {what: next(iter(whose.values())) for what, whose in found.items() if len(whose) == 1}


def numbers():
    """{a number's end: (the contact's id, their name)}. One that two contacts
    have is nobody's."""
    try:
        cards = carddav_state()[1]
    except (LookupError, OSError, ValueError):
        return {}
    return only_one((tail(p["value"]), (c["id"], c["name"])) for c in cards for p in c["phones"] if len(tail(p["value"])) > 5)


def made(first, last, viewer, known=None):
    """The calls of these days, the first one first. One you made and then
    wrote down as well is one call. id: Monica's, of one you wrote down. known: whose some numbers are, as numbers()
    says it, for when there's no address book."""
    metrics.need("calls")
    start, end = (int(dt.datetime.combine(d, dt.time(), viewer).timestamp()) for d in (dt.date.fromisoformat(first), dt.date.fromisoformat(last) + dt.timedelta(days=1)))
    whose, find, wrote = {**(known or {}), **numbers()}, None, []
    for c in monicas("calls"):
        day, them = on(c.get("called_at")), c.get("contact") or {}
        if first <= day <= last:
            find = find or app_ids()
            wrote.append({"id": c.get("id"), "day": day, "at": None, "number": "", "person": find(them), "name": them.get("complete_name") or them.get("first_name") or "?", "them": bool(c.get("contact_called")), "text": (c.get("content") or "")[:300]})
    said = Counter((c["day"], c["name"].casefold()) for c in wrote if not c["them"])
    with _kept as db:
        rows = db.execute("SELECT at, number, name FROM calls WHERE at >= ? AND at < ? ORDER BY at", (start, end)).fetchall()
    out = []
    for at, number, name in rows:
        person, called = whose.get(tail(number), (None, name))
        day = dt.datetime.fromtimestamp(at, viewer).date().isoformat()
        if said[day, called.casefold()] > 0:
            said[day, called.casefold()] -= 1
            continue
        out.append({"id": None, "day": day, "at": at, "number": number, "person": person, "name": called or number, "them": False, "text": ""})
    return sorted(out + wrote, key=lambda c: (c["day"], c["at"] or 0))


def days(first, last, viewer):
    found = made(first, last, viewer)
    return {"items": found[-SHOWN:], "total": len(found)}


def year(first, last, viewer):
    found = made(first, last, viewer)
    if not found:
        return None
    months, eras, by_day = [0] * 12, defaultdict(Counter), Counter(c["day"] for c in found)
    for c in found:
        months[int(c["day"][5:7]) - 1] += 1
        eras[int(c["day"][5:7])][c["name"]] += 1
    return {"total": len(found), "them": sum(c["them"] for c in found), "people": Counter(c["name"] for c in found).most_common(5), "months": months, "busiest": by_day.most_common(1)[0],
            "eras": {m: {"total": n.total(), "some": [x for x, _ in n.most_common(3)]} for m, n in eras.items()}}

