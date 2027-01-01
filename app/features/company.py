"""Who you were with: the people in your photos (named in Immich), the ones an
event invites or names, the calls, and what you wrote down doing together
(Monica). For a day, a week, Your Year, how years compare, and the years on a
person's page. Only looked up, nothing is written anywhere. You aren't
company: a face with the name your mail is sent by is left out."""
import datetime as dt
from collections import Counter, defaultdict

import ical
from features import calls, faces, trips
from features.birthdays import is_birthdays
from features.caldav import calendar_state
from features.carddav import carddav_state
from features.gallery import immich_json
from features.mail import accounts
from features.monica import contacts_list
from features.monica_more import app_ids, on
from features.ready import words_in
from features.year import PARTS

PAGES, SHOWN, TOP = 20, 30, 6
BORN = {"birthday", "geburtstag", "bday"}


def everybody():
    """[(id, name, addresses)] of your contacts."""
    try:
        return [(c["id"], c["name"], {e["value"].lower() for e in c["emails"]}) for c in carddav_state()[1]]
    except LookupError:  # no address book: Monica's people
        found, page = [], 1
        while page:
            got = contacts_list("", page)
            found += [(c["id"], c["name"], set()) for c in got["contacts"]]
            page = page + 1 if page < min(PAGES, got["pages"] or 1) else 0
        return found


def named(people):
    """{the words that call someone: (id, name)}: their whole name, or the
    first one when nobody else has it. A name two of them have is nobody's."""
    every = [(tuple(words_in(name)), (who, name)) for who, name, _ in people if words_in(name)]
    whole, first = calls.only_one(every), Counter(words[0] for words, _ in every)
    return whole | {words[:1]: them for words, them in whole.items() if len(words) > 1 and len(words[0]) > 2 and first[words[0]] == 1}


def yours():
    """What you're called, by the name your mail is sent with."""
    whole = {tuple(words_in(a.get("sender") or a.get("name") or "")) for a in accounts()} - {()}
    return whole | {w[:1] for w in whole if len(w) > 1}


def pictures(first, last, viewer, person=""):
    """The photos of these days with who's in them; person: only theirs."""
    start, end = (dt.datetime.combine(d, dt.time(), viewer) for d in (dt.date.fromisoformat(first), dt.date.fromisoformat(last) + dt.timedelta(days=1)))
    ask = {"takenAfter": start.isoformat(), "takenBefore": (end - dt.timedelta(milliseconds=1)).isoformat(), "size": 1000, **({"personIds": [person], "withExif": True} if person else {"withPeople": True})}
    page = 1
    while page and page <= PAGES:
        got = immich_json("search/metadata", body={**ask, "page": page}, method="POST").get("assets") or {}
        yield from got.get("items") or []
        page = int(got["nextPage"]) if got.get("nextPage") else 0


def taken(asset):
    return (asset.get("localDateTime") or asset.get("fileCreatedAt") or "")[:10]


def day_of(start, viewer):
    """The day an event begins, where you are: a calendar says it in UTC."""
    at = dt.datetime.fromisoformat(start)
    return (at.astimezone(viewer) if at.tzinfo else at).date().isoformat()


def occasions(first, last, viewer, people, names):
    """(day, the event, {who was at it}) of the ones that began already."""
    by_mail, longest, now = calls.only_one((e, (who, name)) for who, name, emails in people for e in emails), max(map(len, names), default=0), dt.datetime.now(viewer)
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    calendars, there = calendar_state()
    for c in calendars:
        if is_birthdays(c["href"]):
            continue
        for item in there.get(c["href"], (None, []))[1]:
            invited = {by_mail[e] for x in item["events"] for e in x.get("people") or () if e in by_mail}
            for o in ical.expand(item["events"], a, z, viewer):
                start = dt.datetime.fromisoformat(o["start"])
                day = day_of(o["start"], viewer)
                if not first <= day <= last or (start if start.tzinfo else start.replace(tzinfo=viewer)) > now:
                    continue
                here = set(invited)
                for text in (o["title"], o["description"]):
                    words = words_in(text or "")
                    if o["allDay"] and BORN & set(words):
                        continue
                    here |= {names[tuple(words[i:i + n])] for n in range(1, longest + 1) for i in range(len(words) - n + 1) if tuple(words[i:i + n]) in names}
                if here:
                    yield day, o, here


def with_you(first, last, viewer):
    """[(day, contact's id or None, name, how)], how: photos, events, calls or
    together. One app that's away leaves the others."""
    people = everybody_or_none()
    names, me = named(people), yours()
    found, answered = set(), False

    def photos():
        kept = {pid: key for key, pid in faces.picked().items() if pid}
        whole = {words: them for words, them in names.items() if words == tuple(words_in(them[1]))}
        by_id = {str(who): (who, name) for who, name, _ in people}
        for asset in pictures(first, last, viewer):
            for p in asset.get("people") or []:
                words = tuple(words_in(p.get("name") or ""))
                if not words or words in me:
                    continue
                who, name = by_id.get(kept.get(p["id"])) or whole.get(words) or (None, p["name"].strip())
                yield taken(asset), who, name, "photos"

    def events():
        for day, _, here in occasions(first, last, viewer, people, names):
            for who, name in here:
                yield day, who, name, "events"

    def talked():
        for c in calls.made(first, last, viewer):
            if c["name"] != c["number"]:
                yield c["day"], c["person"], c["name"], "calls"

    def did():
        find = None
        for a in calls.monicas("activities"):
            if first <= on(a.get("happened_at")) <= last:
                find = find or app_ids()
                for c in (a.get("attendees") or {}).get("contacts") or []:
                    yield on(a["happened_at"]), find(c), c.get("complete_name") or c.get("first_name") or "?", "together"
    for look in (photos, events, talked, did):
        try:
            found |= set(look())
            answered = True
        except calls.AWAY:
            pass
    if not answered:
        raise LookupError("nothing to know it from")
    return sorted((f for f in found if tuple(words_in(f[2])) not in me), key=lambda f: (f[0], str(f[1]), f[2], f[3]))


def everybody_or_none():
    try:
        return everybody()
    except calls.AWAY:
        return []


def gathered(found):
    """{someone: {name, id, days, how}}, the one you were with most first."""
    by = {}
    for day, who, name, how in found:
        one = by.setdefault(who or name.casefold(), {"id": who, "name": name, "days": set(), "how": []})
        one["days"].add(day)
        if how not in one["how"]:
            one["how"].append(how)
    return sorted(({**one, "days": len(one["days"])} for one in by.values()), key=lambda o: (-o["days"], -len(o["how"]), o["name"].casefold()))


def days(first, last, viewer):
    people = gathered(with_you(first, last, viewer))
    return {"items": people[:SHOWN], "total": len(people)}


def year(first, last, viewer):
    found = with_you(first, last, viewer)
    if not found:
        return None
    months = defaultdict(list)
    for f in found:
        months[int(f[0][5:7])].append(f)
    people = gathered(found)
    return {"total": len(people), "days": len({f[0] for f in found}), "people": [[p["name"], p["days"], p["id"]] for p in people[:TOP]],
            "eras": {m: {"total": len(g), "some": [p["name"] for p in g[:3]]} for m, g in ((m, gathered(x)) for m, x in months.items())}}


def over(name, emails, viewer, key, phones):
    """You and one person over the years: how many photos, events, calls and
    things done together in each, the first day of all, your trips with them
    and the towns your photos of them are from."""
    today, ends, people = dt.datetime.now(viewer).date().isoformat(), {calls.tail(p) for p in phones} - {""}, everybody_or_none()
    seen, towns, answered = defaultdict(Counter), defaultdict(set), False

    def photos():
        for asset in {a["id"]: a for one in faces.faces_of(key, name)[:4] for a in pictures("1970-01-01", today, viewer, one)}.values():
            seen["photos"][taken(asset)] += 1
            if (asset.get("exifInfo") or {}).get("city"):
                towns[asset["exifInfo"]["city"]].add(taken(asset))

    def events():
        them = [p for p in people if str(p[0]) == key] or [(key, name, {e.lower() for e in emails})]
        names = {w: v for w, v in named(people or them).items() if str(v[0]) == key}
        back = dt.date.fromisoformat(today) - dt.timedelta(days=10 * 366)
        for day, _, here in occasions(back.isoformat(), today, viewer, them, names):
            seen["events"][day] += bool(here)

    def talked():
        for c in calls.made("1970-01-01", today, viewer, {t: (key, name) for t in ends}):
            seen["calls"][c["day"]] += str(c["person"]) == key or calls.tail(c["number"]) in ends

    def did():
        find = app_ids()
        for a in calls.monicas("activities"):
            seen["together"][on(a.get("happened_at"))] += any(str(find(c)) == key for c in (a.get("attendees") or {}).get("contacts") or [])
    for look in (photos, events, talked, did):
        try:
            look()
            answered = True
        except calls.AWAY:
            pass
    if not answered:
        raise LookupError("nothing to know it from")
    seen = {how: {d: n for d, n in on_day.items() if d and n} for how, on_day in seen.items()}
    every = {d for on_day in seen.values() for d in on_day}
    years = [{"year": int(y), "days": sum(d[:4] == y for d in every), **{how: sum(n for d, n in on_day.items() if d[:4] == y) for how, on_day in seen.items()}} for y in sorted({d[:4] for d in every}, reverse=True)]
    away = [{"id": t["id"], "title": t["title"], "from": t["from"], "to": t["to"], "days": sum(t["from"] <= d <= t["to"] for d in every)} for t in trips.load()["trips"]]
    return {"since": min(every, default=None), "days": len(every), "years": years, "trips": sorted((t for t in away if t["days"]), key=lambda t: t["from"], reverse=True),
            "towns": sorted(([t, len(d)] for t, d in towns.items()), key=lambda x: -x[1])[:TOP]}


PARTS.update(calls=calls.year, people=year)  # parts of Your Year; here, since these are made of the others
