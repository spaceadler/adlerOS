"""You and a person: the mails between you, the events with them and the
photos they're in, and how it went over the years (features/company.py). Found by their addresses and their name, asked when their
page is open, and nothing of it is kept."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import ical
from features import company
from features.birthdays import is_birthdays
from features.caldav import calendar_state
from features.carddav import carddav_state
from features.faces import faces_of
from features.gallery import gallery_asset_lite, immich_json
from features.mail import MailError, accounts, between
from features.ready import words_in

MAILS, PHOTOS = 5, 8
BACK, AHEAD = dt.timedelta(days=5 * 366), dt.timedelta(days=366)


def mail(name, emails, viewer):
    theirs = accounts()
    if not theirs or not emails:
        raise LookupError

    def ask(a):
        try:
            return between(a["id"], emails, MAILS)
        except MailError as e:
            return e
    with ThreadPoolExecutor(len(theirs)) as pool:
        got = list(pool.map(ask, theirs))
    good = [g for g in got if not isinstance(g, MailError)]
    if not good:
        raise got[0]
    items = sorted((m for g in good for m in g["messages"]), key=lambda m: m["date"] or 0, reverse=True)[:MAILS]
    return {"items": items, "total": sum(g["total"] for g in good)}


def called(name):
    """What an event may call them: their whole name, or the first one when
    nobody else in your address book has it."""
    whole = words_in(name)
    if not whole:
        return []
    try:
        others = sum(words_in(c["name"])[:1] == whole[:1] for c in carddav_state()[1])
    except (LookupError, OSError):
        others = 2  # can't tell: the whole name only
    return [whole] + ([whole[:1]] if len(whole) > 1 and len(whole[0]) > 2 and others < 2 else [])


def says(names, *texts):
    """One of the names is in these, as words next to each other."""
    for text in texts:
        words = words_in(text or "")
        if any(words[i:i + len(n)] == n for n in names for i in range(len(words) - len(n) + 1)):
            return True
    return False


def events(name, emails, viewer):
    """The next ones with them, then the last: they're invited, or named."""
    names, now, theirs = called(name), dt.datetime.now(viewer), {e.lower() for e in emails}
    is_with = lambda e: bool(theirs & set(e.get("people") or ())) or says(names, e["title"], e["description"])
    ahead, past = [], []
    calendars, there = calendar_state()
    for c in calendars:
        if is_birthdays(c["href"]):
            continue
        for item in there.get(c["href"], (None, []))[1]:
            if not any(is_with(e) for e in item["events"]):
                continue
            invited = any(theirs & set(e.get("people") or ()) for e in item["events"])
            for o in ical.expand(item["events"], now.date() - BACK, now.date() + AHEAD, viewer):
                if not invited and not says(names, o["title"], o["description"]):
                    continue
                start, end = (dt.datetime.fromisoformat(o[k]) for k in ("start", "end"))
                start, end = (t if t.tzinfo else t.replace(tzinfo=viewer) for t in (start, end))
                (ahead if end > now else past).append((start, {k: o[k] for k in ("id", "uid", "title", "start", "allDay", "location")}))
    ahead.sort(key=lambda x: x[0])
    past.sort(key=lambda x: x[0], reverse=True)
    return {"next": [e for _, e in ahead[:2]], "last": [e for _, e in past[:3]], "times": len(past),
            "lastAt": past[0][0].timestamp() if past else None}


def photos(name, emails, viewer, key=""):
    """The newest with them: whoever they are in Immich (features/faces.py)."""
    them = faces_of(key, name)
    if not them:
        return {"items": []}
    items = []
    for one in them[:4]:  # Immich looks for photos with all of the people it's given
        found = immich_json("search/metadata", body={"personIds": [one], "page": 1, "size": PHOTOS, "withExif": True, "order": "desc"}, method="POST")
        items += (found.get("assets") or {}).get("items") or []
    newest = sorted({a["id"]: a for a in items}.values(), key=lambda a: a.get("localDateTime") or a.get("fileCreatedAt") or "", reverse=True)
    return {"person": them[0], "items": [gallery_asset_lite(a) for a in newest[:PHOTOS]]}


PARTS = {"mail": mail, "events": events, "photos": photos, "over": company.over}


def together(part, name, emails, zone, key="", phones=()):
    viewer = ical.named_zone(zone) or dt.timezone.utc
    if part == "over":
        return company.over(name, emails, viewer, key, phones)
    return photos(name, emails, viewer, key) if part == "photos" else PARTS[part](name, emails, viewer)
