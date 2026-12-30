"""The Overview page's own questions: the mail you haven't read and whose
birthday it is this week. The rest it asks each app for itself."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import ical
from features.carddav import carddav_state
from features.mail import MailError, accounts, unread
from features.monica_more import reminders_soon

MAILS = 6
DAYS = 7  # birthdays: today and the days after it


def mail(viewer):
    """The newest unread in every account's inbox, and how many there are."""
    theirs = accounts()
    if not theirs:
        raise LookupError

    def ask(a):
        try:
            return unread(a["id"], MAILS)
        except MailError as e:
            return e
    with ThreadPoolExecutor(len(theirs)) as pool:
        got = list(pool.map(ask, theirs))
    good = [g for g in got if not isinstance(g, MailError)]
    if not good:
        raise got[0]
    items = sorted((m for g in good for m in g["messages"]), key=lambda m: m["date"] or 0, reverse=True)[:MAILS]
    return {"items": items, "total": sum(g["total"] for g in good), "missing": [a["email"] for a, g in zip(theirs, got) if isinstance(g, MailError)]}


def falls(birthday, year):
    """The day it is that year; 29 February's is the 28th in a year without one."""
    month, day = int(birthday[-5:-3]), int(birthday[-2:])
    try:
        return dt.date(year, month, day)
    except ValueError:
        return dt.date(year, 2, 28)


def birthdays(viewer):
    today = dt.datetime.now(viewer).date()
    found = {}
    for c in carddav_state()[1]:
        if not c.get("birthday"):
            continue
        day = next(d for d in (falls(c["birthday"], y) for y in (today.year, today.year + 1)) if d >= today)
        if (day - today).days < DAYS:
            age = day.year - int(c["birthday"][:4]) if len(c["birthday"]) == 10 else 0
            found.setdefault((c["name"], c["birthday"]), {"id": c["id"], "name": c["name"], "day": day.isoformat(), "age": age if 0 < age < 130 else 0})
    return {"items": sorted(found.values(), key=lambda b: (b["day"], b["name"].casefold()))}


def people(viewer):
    """Monica's reminders about people."""
    return reminders_soon(getattr(viewer, "key", ""), DAYS)


PARTS = {"mail": mail, "birthdays": birthdays, "people": people}


def today(part, zone):
    return PARTS[part](ical.named_zone(zone) or dt.timezone.utc)
