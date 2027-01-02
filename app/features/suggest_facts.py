"""The facts the kinds of suggestions look at, all through the register.

What lies longer back (who you were in touch with on which days, where you
were) is asked for a few weeks at a time, the newest first, and of it only a
person and a day, or a place and a day, stay in memory. Nothing of it is
written anywhere. After a restart it takes some rounds until the whole year is
there again, and until then the kinds see a shorter past."""
import datetime as dt
import re
import time
from collections import namedtuple

import register
from features import company, people
from features.carddav import carddav_state, contacts_links
from features.monica import monica_conn, monica_kept
from features.ready import words_in
from features.suggest_kinds import Away, NotThere
from register.shared import LONGEST, line

DAY = dt.timedelta(days=1)
SPLIT = {"gallery": 150}       # of more photos than about this the register gives a pick
WEEK, OLD = 50 * 60, 7 * 86400  # seconds the newest weeks are good for, and the ones before
AT_ONCE = 8                    # older stretches of one app in a round
PAGES = 30                     # of a hundred people in Monica
DIED = re.compile(r"^(?:[\w-]+\.)?(?:X-)?DEATHDATE[;:]", re.M | re.I)
Shot = namedtuple("Shot", "day photos town")
Stay = namedtuple("Stay", "place day says town lat lon")


# ------------------------------------------------------------- words

def said_day(day, today):
    """"Sunday 10 May", with the year when it's another one."""
    return f"{day:%A} {day.day} {day:%B}" + (f" {day.year}" if day.year != today.year else "")


def month(day, today):
    return f"{day:%B}" + (f" {day.year}" if day.year != today.year else "")


def ago(days):
    if days < 1:
        return "today"
    if days < 2:
        return "yesterday"
    for one, name in ((365, "year"), (30.4, "month"), (7, "week")):
        if days >= 2 * one:
            return f"{round(days / one)} {name}s ago"
    return f"{days} days ago"


def ahead(days):
    return "today" if days < 1 else "tomorrow" if days == 1 else f"in {days} days"


def quoted(title):
    """A title inside a sentence: short, and marked as one."""
    title = line(title, LONGEST)
    return f"“{title[:77]}…”" if len(title) > 80 else f"“{title}”"


def listed(words):
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


# ------------------------------------------------- what lies longer back

def called(title):
    """The contacts a title of yours names: by their whole name, or the first
    one when nobody else has it."""
    names, words = company.named(people.kept("people", people.everybody).get("who", [])), words_in(title)
    longest = max(map(len, names), default=0)
    return {str(names[tuple(words[i:i + n])][0]) for n in range(1, longest + 1) for i in range(len(words) - n + 1) if tuple(words[i:i + n]) in names}


def who_and_when(things):
    """[(a contact's id, a day)]. An event of yours counts for who its title names, too."""
    return {(p, t.start[:10]) for t in things if t.start for p in (*t.who, *(called(t.title) if t.kind == "event" and not t.outside and len(t.start) > 10 else ()))}


def faces_and_days(things):
    """The same of photos, by the names in them, and a Shot of each day."""
    found, days = set(), {}
    for t in things:
        found |= {(p, t.start[:10]) for p in (people.who("name", n) for n in t.names) if p}
        days.setdefault(t.start[:10], []).append(t.where[0].name if t.where else "")
    for day, towns in days.items():
        there = [x for x in towns if x]
        found.add(Shot(day, len(towns), max(sorted(set(there)), key=there.count) if there else ""))
    return found


def stays(things):
    found = set()
    for t in things:
        town, _, country = t.about.rpartition(", ")
        if country and t.where and t.where[0].lat is not None:
            found.add(Stay(t.key, t.start[:10], t.title, town, t.where[0].lat, t.where[0].lon))
    return found


# name: (the app, days at a time, how many times, what's kept of them)
PAST = {
    "chats": ("chats", 7, 53, who_and_when), "phone": ("phone", 28, 14, who_and_when), "mail": ("mail", 7, 53, who_and_when),
    "calendar": ("calendar", 28, 14, who_and_when), "gallery": ("gallery", 7, 53, faces_and_days), "places": ("places", 28, 27, stays),
}
TOUCH = ("chats", "phone", "mail", "calendar", "gallery")


class Past:
    """In memory: {(name, which stretch): (when it was asked, its rows)}."""

    def __init__(self):
        self.rows, self.wrong, self.zone = {}, {}, ""

    def fill(self, facts, names, until):
        """The newest stretches, and a few of the older ones that aren't there
        yet. until: when to stop, by time.monotonic(). True when some are left."""
        more = False
        if self.zone != str(facts.viewer):
            self.rows, self.zone = {}, str(facts.viewer)
        for name in sorted(names):
            app, step, many, make = PAST[name]
            newest, older = facts.today.toordinal() // step, 0
            for key in [k for k in self.rows if k[0] == name and not newest - many < k[1] <= newest]:
                del self.rows[key]
            for n in range(newest, newest - many, -1):
                at = self.rows.get((name, n), (None,))[0]
                lately = n > newest - 2
                if at is not None and time.monotonic() - at < (WEEK if lately else OLD):
                    continue
                if not lately and (older >= AT_ONCE or time.monotonic() > until):
                    more = True
                    break
                older += not lately
                try:
                    self.rows[name, n] = (time.monotonic(), frozenset(make(facts.between(app, dt.date.fromordinal(n * step), dt.date.fromordinal(n * step + step - 1)))))
                    self.wrong.pop(name, None)
                except (NotThere, Away) as e:
                    self.wrong[name] = e
                    break
        return more

    def drop(self, names):
        """Forgets what there is of these, so they're asked for anew."""
        for name in names:
            self.wrong.pop(name, None)
            for key in [k for k in list(self.rows) if k[0] == name]:
                self.rows.pop(key, None)

    def of(self, name, today):
        """(the first day it's known from, the rows since then)."""
        if name in self.wrong:
            raise type(self.wrong[name])(str(self.wrong[name]))
        step = PAST[name][1]
        n, found = today.toordinal() // step, set()
        if (name, n) not in self.rows:
            raise Away("not looked at yet")
        while (name, n) in self.rows:
            found |= self.rows[name, n][1]
            n -= 1
        return dt.date.fromordinal((n + 1) * step), found

    def whole(self, name, today):
        """Whether all of it is there, or the app isn't set up."""
        _, step, many, _ = PAST[name]
        newest = today.toordinal() // step
        return isinstance(self.wrong.get(name), NotThere) or all((name, n) in self.rows for n in range(newest - many + 1, newest + 1))


# --------------------------------------------------------------- a round

class Facts:
    """What the kinds ask in one round. now: with its zone, which is yours."""

    def __init__(self, now, past=None, never=()):
        self.now, self.today, self.viewer, self.kept, self._gone = now, now.date(), now.tzinfo, past or Past(), None
        self.never = frozenset(never)  # the contacts you don't want suggested

    def asked(self, what, app, *args):
        got, without = getattr(register, what)(*args, self.viewer, apps=(app,))
        if app in got:
            return got[app]
        raise (NotThere if without.get(app) in ("not set up", "off in Metrics") else Away)(f"{app}: {without.get(app)}")

    def between(self, app, first, last):
        """The things of these days. Of too many the register gives only some, so
        then it's asked by halves."""
        got = self.asked("between", app, first.isoformat(), last.isoformat())
        if len(got) < SPLIT.get(app, register.MOST) or first == last:
            return got
        middle = first + (last - first) // 2
        found = {(t.kind, t.key, t.start): t for half in ((first, middle), (middle + DAY, last)) for t in self.between(app, *half)}
        return list(found.values())

    def find(self, app, words):
        return self.asked("find", app, words)

    def lately(self, app, since):
        return self.asked("lately", app, since)

    def there(self, app):
        """Whether it's set up. Away when it doesn't answer."""
        try:
            self.asked("between", app, self.today.isoformat(), self.today.isoformat())
            return True
        except NotThere:
            return False

    def past(self, name):
        return self.kept.of(name, self.today)

    def whole(self, names):
        return all(self.kept.whole(n, self.today) for n in names)

    def day(self, text):
        """A thing's start as a day of yours."""
        return dt.date.fromisoformat(text[:10])

    def moments(self, thing):
        """When it starts and ends, or None for one that's about whole days."""
        if len(thing.start) <= 10:
            return None
        a, z = (dt.datetime.fromisoformat(x) for x in (thing.start, thing.end or thing.start))
        return tuple(x.astimezone(self.viewer) if x.tzinfo else x.replace(tzinfo=self.viewer) for x in (a, z))

    def person(self, who):
        """A contact who may be suggested, as a Thing, or None: somebody who isn't
        there any more, who died or was archived, or you."""
        if who in self.never or who not in people.contacts() or who in people.you() or who in self.gone():
            return None
        try:
            return register.get("person", who, self.viewer)
        except register.AWAY:
            raise Away("contacts: didn't answer") from None

    def gone(self):
        """The contacts who died, by their card or by Monica, or are archived
        there. Away when Monica doesn't answer: then it can't be known."""
        if self._gone is None:
            self._gone = gone()
        return self._gone


def slim(got):
    return {"data": [{k: c.get(k) for k in ("id", "complete_name", "first_name", "last_name", "is_dead", "is_active", "is_partial")} for c in got.get("data") or []], "meta": got.get("meta") or {}}


def gone():
    try:
        cards = carddav_state()[1]
    except LookupError:
        cards = []
    except (OSError, ValueError) as e:
        raise Away("contacts: didn't answer") from e
    found = {c["id"] for c in cards if DIED.search(c.get("text") or "")}
    if not all(monica_conn()):
        return found
    everyone, page = [], 1
    try:
        while page:
            got = monica_kept("contacts", {"limit": 100, "page": page}, 3600, only=slim)
            everyone += got["data"]
            page = page + 1 if page < min(PAGES, got["meta"].get("last_page") or 1) else 0
    except (OSError, ValueError, LookupError, TypeError, AttributeError) as e:
        raise Away("monica: didn't answer") from e
    name = lambda c: (c["complete_name"] or " ".join(x for x in (c["first_name"], c["last_name"]) if x)).casefold()
    left = [c for c in everyone if not c["is_partial"] and (c["is_dead"] or c["is_active"] is False)]
    ids, names, there, links = {c["id"] for c in left}, {name(c) for c in left}, {c["id"] for c in everyone}, contacts_links()
    for c in cards:
        linked = links.get(c.get("uid") or c["id"])
        # Monica's list leaves out the archived ones, so one it was linked to and no longer has is one.
        if c["name"].casefold() in names or linked in ids or linked and linked not in there:
            found.add(c["id"])
    return found | ({str(i) for i in ids} if not cards else set())
