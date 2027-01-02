"""Around this: what in your other apps shares a thing's day, its place or its
people. It reads the register and nothing else, keeps nothing, and links
nothing: you do that with a click.

From Python, for another feature:

    matches, away = near(thing, viewer)       a Thing of the register and your zone
    for m in matches:                         the strongest first
        m.thing, m.day, m.time, m.place, m.people, m.says

near() takes apps= (only these), back= (days it looks back for the same people
and places) and patience= (seconds for all of it). away is {app: why}; the
others' answers are there all the same. found(kind, key, viewer, day) gets the
Thing first, and shared(a, b, viewer) compares two you have already, without
asking anybody.

From the page: arSection(of) and arItem(of) in static/around.js, or
GET /api/around (routes/around.py).

It has things of your private apps in it, so it's for the page you're logged in
to: never give it to an AI, a key or an automation. What's outside (Thing.outside)
is a stranger's title. It's shown as text, and doesn't decide what matches."""
import datetime as dt
import time
from dataclasses import dataclass

import ical
import register
from features import company, people
from features.links import links_of
from features.places import metres
from features.ready import words_in

PATIENCE = 10               # seconds for all of it
DAYS = 92                   # of a long thing's days that are looked at
BACK, AHEAD, AROUND = 30, 14, 14  # days around today for what has no day, and around the day of what has one
FURTHEST = 366              # as far as it looks back when you ask
EACH, MOST_EACH = 3, 50     # matches an app shows at first, and at most
AT, NEAR = 500, 2000        # metres: the same place, and near it
PEOPLE = 5                  # of a thing, who are shown themselves
WITH_PEOPLE = {"calendar", "gallery", "mail", "phone", "chats", "mood"}  # whose things say who
WITH_PLACE = {"calendar", "gallery", "places"}
YOUR_NAMES = ("photo", "mood")  # kinds whose names are ones you gave: a face's, somebody in an entry


@dataclass(frozen=True)
class Match:
    thing: register.Thing
    day: bool = False           # they share a day
    time: bool = False          # and an hour of it
    place: str = ""             # the place they share, or that's near
    people: tuple = ()          # the contacts' ids
    says: str = ""              # all of it, in words
    itself: bool = False        # who it's with or where it was, and not only something from there
    apart: float = 0.0          # seconds between their beginnings

    @property
    def shares(self):
        return [name for name, yes in (("day", self.day), ("place", self.place), ("people", self.people)) if yes]


def strength(m):
    """The strongest first: several shared things before one."""
    return -len(m.shares), not m.itself, not m.time, -len(m.people), m.apart, m.thing.title.casefold()


# ------------------------------------------------------------- what two things share

def span(thing, viewer):
    """(the first moment, the last one, the first day, the last day), or None
    without a day. The moments are None for whole days. The days are the thing's
    own: a photo's is the one where you were."""
    if not thing.start:
        return None
    first = last = None
    if len(thing.start) > 10:
        first = local(thing.start, viewer)
        last = max(first, local(thing.end, viewer)) if len(thing.end) > 10 else first
    return first, last, *(dt.date.fromisoformat(d) for d in thing.days())


def local(text, viewer):
    at = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return at.astimezone(viewer) if at.tzinfo else at.replace(tzinfo=viewer)


def same_time(a, b):
    """Both have an hour, and they lie in each other. One that begins as the other ends doesn't."""
    if not a[0] or not b[0]:
        return False
    first, last = max(a[0], b[0]), min(a[1], b[1])
    return first < last or first == last and (a[0] == a[1] or b[0] == b[1])


def same_place(a, b):
    """(metres between them, the words), or None: the same one of Places, a few
    steps away, or called the same where nobody knows the coordinates."""
    best = None
    for p in a.where:
        for q in b.where:
            if p.id is not None and p.id == q.id:
                far = 0
            elif None not in (p.lat, p.lon, q.lat, q.lon):
                far = metres((p.lat, p.lon), (q.lat, q.lon))
            else:
                far = 0 if p.name and " ".join(p.name.split()).casefold() == " ".join(q.name.split()).casefold() else None
            if far is not None and far <= NEAR and (best is None or far < best[0]):
                best = far, f"{'at' if far <= AT else 'near'} {p.name or q.name}"
    return best


class Who:
    """Who's in a thing: a contact's id only where that's certain. An event of
    yours counts for who its title names, somebody else's never does."""

    def __init__(self):
        known = people.kept("people", people.everybody).get("who", [])
        self.names, self.you, self.called = company.named(known), people.you(), people.contacts()
        self.longest = max(map(len, self.names), default=0)

    def of(self, thing):
        found = set(thing.who)
        if thing.kind in YOUR_NAMES:
            found |= {people.who("name", n) for n in thing.names}
        if thing.kind == "event" and not thing.outside:
            words = words_in(thing.title)
            found |= {str(self.names[tuple(words[i:i + n])][0]) for n in range(1, self.longest + 1) for i in range(len(words) - n + 1) if tuple(words[i:i + n]) in self.names}
        return found - self.you - {None, ""}


def shared(me, other, viewer, who=None):
    """What two things have in common, as a Match, or None. who: a Who, when
    there are many to compare."""
    who = who or Who()
    a, b = span(me, viewer), span(other, viewer)
    at_once = bool(a and b) and same_time(a, b)
    day = at_once or bool(a and b and a[2] <= b[3] and b[2] <= a[3])
    place, both = same_place(me, other), sorted(who.of(me) & who.of(other), key=lambda i: who.called.get(i, ""))
    if not (day or place or both):
        return None
    apart = abs(((begins(a, viewer) if a else dt.datetime.now(viewer)) - begins(b, viewer)).total_seconds()) if b else float("inf")
    words = [when(a, b, day, at_once, viewer), place and place[1], both and f"with {listed([who.called.get(i, 'somebody') for i in both])}"]
    says = ", ".join(w for w in words if w)
    return Match(other, day, at_once, place[1].split(" ", 1)[1] if place else "", tuple(both), says[:1].upper() + says[1:], apart=apart)


def begins(s, viewer):
    return s[0] or dt.datetime.combine(s[2], dt.time(), viewer)


def when(a, b, day, at_once, viewer):
    """The days in words, from this thing's side."""
    if not b:
        return ""
    if at_once and b[2] == b[3]:
        return "same time"
    if b[2] < b[3]:
        return f"{dated(b[2], viewer, until=b[3])} to {dated(b[3], viewer)}" + (", this day in it" if day and a[2] == a[3] else "")
    if not day:
        return f"on {dated(b[2], viewer)}"
    return "same day" if a[2] == a[3] else f"on {dated(b[2], viewer)}, during it"


def dated(day, viewer, until=None):
    """A day without what goes without saying: this year, or the same as until's."""
    than = until or dt.datetime.now(viewer).date()
    return f"{day:%-d %B}" if day.year == than.year else f"{day:%-d %B %Y}"


def listed(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:3])} and {len(names) - 3} more" if len(names) > 4 else f"{', '.join(names[:-1])} and {names[-1]}"


# ------------------------------------------------------------- asking the apps

def asked(what, *args, apps, until):
    """The register's answer by a certain time. An app that's still at somebody
    else's question is asked again when it's done with it."""
    got, away, left = {}, {}, set(apps)
    while left:
        found, without = register.everyone(what, *args, apps=left, patience=max(0.1, until - time.monotonic()))
        got.update(found)
        left = {a for a, why in without.items() if why == "still busy"}
        away.update({a: why for a, why in without.items() if a not in left})
        if left and time.monotonic() + 0.3 > until:
            away.update(dict.fromkeys(left, "too slow"))
            break
        if left:
            time.sleep(0.2)
    return got, {a: why for a, why in away.items() if why != "not set up"}


def one(kind, key, viewer, until):
    """One thing as it is now. LookupError when it's gone or its app is away."""
    app = register.app_of(kind)
    if not app or not app.get:
        raise ValueError("kind: one the register has")
    got, away = asked("get", kind, str(key), viewer, apps=(app.id,), until=until)
    if got.get(app.id):
        return got[app.id]
    raise LookupError("Its app didn't answer, so nothing can be found around it now." if away else "It isn't there any more.")


def found(kind, key, viewer, day="", until=None):
    """The Thing. day: of something that comes back or has no day of its own (an
    event every week, a song you played then), the one that's meant."""
    until = until or time.monotonic() + PATIENCE / 2
    app = register.app_of(kind)
    if day and app and app.between:
        day = dt.date.fromisoformat(day).isoformat()
        got, _ = asked("between", day, day, viewer, apps=(app.id,), until=until)
        for t in got.get(app.id, ()):
            if (t.kind, t.key) == (kind, str(key)):
                return t
    return one(kind, key, viewer, until)


def near(thing, viewer, apps=None, back=None, patience=PATIENCE, who=None):
    """(matches, away): what shares the thing's days, then what shares its people
    or its place some weeks around it."""
    began, who, mine = time.monotonic(), who or Who(), span(thing, viewer)
    with_them = who.of(thing)
    every = {a.id for a in register.APPS.values() if a.between and (apps is None or a.id in apps)}
    best, away = {}, {}

    def keep(things, itself=False):
        for t in things:
            m = (t.kind, t.key) != (thing.kind, thing.key) and shared(thing, t, viewer, who)
            if not m:
                continue
            if itself:
                m = Match(**{**vars(m), "itself": True, "says": "Who it's with" if t.kind == "person" else "Where it is"})
            if (t.kind, t.key) not in best or strength(m) < strength(best[t.kind, t.key]):
                best[t.kind, t.key] = m

    if mine:
        last = min(mine[3], mine[2] + dt.timedelta(days=DAYS - 1))
        got, away = asked("between", mine[2].isoformat(), last.isoformat(), viewer, apps=every, until=began + patience / 2)
        for things in got.values():
            keep(things)
    for kind, keys in (("person", sorted(with_them)[:PEOPLE]), ("place", [str(p.id) for p in thing.where if p.id is not None][:1])):
        app = register.app_of(kind).id
        for key in keys if app not in away and (apps is None or app in apps) else ():
            try:
                keep([one(kind, key, viewer, min(began + patience, time.monotonic() + 2))], itself=True)
            except LookupError:
                pass
    wide = every & ((WITH_PEOPLE if with_them else set()) | (WITH_PLACE if thing.where else set())) - set(away)
    if wide:
        today = dt.datetime.now(viewer).date()
        first, last = (mine[2], mine[3]) if mine else (today, today)
        first -= dt.timedelta(days=min(FURTHEST, back or (AROUND if mine else BACK)))
        last = min(last + dt.timedelta(days=AROUND if mine else AHEAD), first + dt.timedelta(days=register.LONGEST - 1))
        got, more = asked("between", first.isoformat(), last.isoformat(), viewer, apps=wide, until=began + patience)
        away.update(more)
        for things in got.values():
            keep(things)
    return sorted(best.values(), key=strength), away


# ------------------------------------------------------------- for the page

def around(kind, key, viewer, day="", apps=None, each=EACH, back=None):
    """What the page shows: {thing, has, items, more, away, cut}. more: how many
    an app has that aren't among the items. away: the apps that didn't answer."""
    began = time.monotonic()
    thing = found(kind, key, viewer, day, began + PATIENCE / 2)
    days, who = span(thing, viewer), Who()
    has = {"day": bool(days), "place": bool(thing.where), "people": bool(who.of(thing))}
    out = {"thing": shown(thing), "has": has, "items": [], "more": {}, "away": [], "cut": DAYS if days and (days[3] - days[2]).days >= DAYS else 0}
    if not any(has.values()):
        return out
    matches, away = near(thing, viewer, apps, back, PATIENCE - (time.monotonic() - began), who)
    linked, count, each = {(x["kind"], x["key"]) for x in links_of(thing.kind, thing.key)}, {}, max(1, min(each, MOST_EACH))
    for m in matches:
        app = register.app_of(m.thing.kind).id
        count[app] = count.get(app, 0) + 1
        if count[app] <= each:
            out["items"].append({**shown(m.thing), "shares": m.shares, "says": m.says, "linked": (m.thing.kind, m.thing.key) in linked})
    return {**out, "more": {a: n - each for a, n in count.items() if n > each}, "away": sorted(away)}


def shown(t):
    """A thing as a row has it, with what a link keeps."""
    return {"kind": t.kind, "key": t.key, "title": t.title, "at": t.at, "app": register.app_of(t.kind).id, "start": t.start, "end": t.end, "about": t.about, "outside": t.outside}


def searched(words, viewer, apps=None, kind="", each=6):
    """Things with these words in any app, for "Connect to…": (items, apps away)."""
    if kind:
        if not register.app_of(kind):
            raise ValueError("kind: one the register has")
        apps = (register.app_of(kind).id,)
    can = {a.id for a in register.APPS.values() if a.find and (apps is None or a.id in apps)}
    got, away = asked("find", str(words).strip()[:200], viewer, apps=can, until=time.monotonic() + PATIENCE) if str(words).strip() else ({}, {})
    return [shown(t) for a in register.APPS if a in got for t in [t for t in got[a] if not kind or t.kind == kind][:each]], sorted(away)


def zone(name):
    """The viewer's, by its name."""
    return ical.named_zone(name) or dt.timezone.utc
