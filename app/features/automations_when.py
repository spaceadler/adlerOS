"""When an automation begins, and if it goes on. Times are your time zone's,
by the clock on the wall. A condition is a plain comparison of what happened,
or a question to the register about that moment. Somebody else's words are
compared with the ones you typed, and that's all they can do."""
import datetime as dt
import unicodedata

import register
from features.automations_fields import LONG, app_name, clean

MOST = 10  # conditions
HOURS = (1, 2, 3, 4, 6, 8, 12)
WORDS = 200  # letters of something typed to compare with
LISTED = 50  # of "one of"

# what: (what it is, what it's compared with)
FACTS = {
    "title": ("its title", "text"),
    "about": ("the line about it", "text"),
    "where": ("where it is", "text"),
    "who": ("who it's with", "text"),
    "app": ("the app", "text"),
    "outside": ("it's somebody else's words", "yes"),
    "weekday": ("the day of the week", "weekday"),
    "day": ("the date", "day"),
    "time": ("the time", "time"),
    "its_day": ("its own day", "day"),
    "now": ("there's something then in an app", "now"),
}
ALWAYS = ("weekday", "day", "time", "now")  # also at a time of the day
COMPARED = {"text": ("is", "has", "one_of"), "yes": ("is",), "weekday": ("is", "one_of"), "day": ("is", "before", "after"), "time": ("before", "after"), "now": ("is",)}


class Unknown(Exception):
    """An app didn't answer, so it can't be said."""


# ------------------------------------------------------------- as it's typed

def a_day(value):
    try:
        return dt.date.fromisoformat(value).isoformat() == value
    except (ValueError, TypeError):
        return False


def a_time(value):
    try:
        return f"{dt.time.fromisoformat(value):%H:%M}" == value
    except (ValueError, TypeError):
        return False


def weekday(value):
    return type(value) is int and 0 <= value <= 6


def words(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= WORDS


RIGHT = {"text": words, "yes": lambda v: isinstance(v, bool), "weekday": weekday, "day": a_day, "time": a_time, "now": lambda v: isinstance(v, bool)}


def only(given, *keys):
    if not isinstance(given, dict) or set(given) - set(keys):
        raise ValueError(f"only {', '.join(keys)}")


def checked_when(given):
    """{kind: event, app, event} or {kind: time, how, …}, or ValueError."""
    if isinstance(given, dict) and given.get("kind") == "event":
        only(given, "kind", "app", "event")
        app = register.APPS.get(given.get("app")) if isinstance(given.get("app"), str) else None
        if not app or not app.lately or not isinstance(given.get("event"), str) or given["event"] not in app.events:
            raise ValueError("When: pick what has to happen.")
        return {"kind": "event", "app": app.id, "event": given["event"]}
    how = given.get("how") if isinstance(given, dict) and given.get("kind") == "time" else None
    if how == "daily":
        only(given, "kind", "how", "at", "days")
        days = given.get("days")
        if not a_time(given.get("at")) or not isinstance(days, list) or not days or not all(map(weekday, days)):
            raise ValueError("When: a time, and at least one day.")
        return {"kind": "time", "how": how, "at": given["at"], "days": sorted(set(days))}
    if how == "hours":
        only(given, "kind", "how", "every")
        if type(given.get("every")) is not int or given["every"] not in HOURS:
            raise ValueError(f"When: every {', '.join(map(str, HOURS))} hours.")
        return {"kind": "time", "how": how, "every": given["every"]}
    if how == "date":
        only(given, "kind", "how", "at", "day")
        if not a_time(given.get("at")) or not a_day(given.get("day")):
            raise ValueError("When: a day and a time.")
        return {"kind": "time", "how": how, "day": given["day"], "at": given["at"]}
    raise ValueError("When: something that happens, or a time.")


def checked_if(given, happened):
    """The conditions, all of which have to hold, or ValueError."""
    if not isinstance(given, list) or len(given) > MOST:
        raise ValueError(f"If: up to {MOST} conditions.")
    return [condition(c, happened) for c in given]


def condition(c, happened):
    only(c, "what", "how", "to", "not", "app", "word")
    what, how = c.get("what"), c.get("how")
    if not isinstance(what, str) or what not in FACTS or not happened and what not in ALWAYS:
        raise ValueError("If: that can't be compared here.")
    kind = FACTS[what][1]
    if how not in COMPARED[kind] or not isinstance(c.get("not", False), bool):
        raise ValueError(f"If: {FACTS[what][0]} can't be compared like that.")
    to = c.get("to")
    if not (isinstance(to, list) and 0 < len(to) <= LISTED and all(map(RIGHT[kind], to)) if how == "one_of" else RIGHT[kind](to)):
        raise ValueError(f"If: give something to compare {FACTS[what][0]} with.")
    more = {}
    if what == "now":
        app = register.APPS.get(c.get("app")) if isinstance(c.get("app"), str) else None
        if not app or not app.between or c.get("word") and not words(c["word"]):
            raise ValueError("If: pick an app to look in.")
        more = {"app": app.id, **({"word": c["word"].strip()} if c.get("word") else {})}
    elif "app" in c or "word" in c:
        raise ValueError("If: only for what's in an app.")
    return {"what": what, "how": how, "to": to, **({"not": True} if c.get("not") else {}), **more}


# --------------------------------------------------------------- the clock

def moments(when, day, zone):
    """Its times on one day here. A time the clock leaves out in spring is the
    moment it jumps to. One that comes twice in autumn counts the first time,
    and every hour has both."""
    at = lambda t, fold=0: dt.datetime.combine(day, t, zone).replace(fold=fold)  # noqa: E731
    if when["how"] == "hours":
        found = {at(dt.time(h), fold).astimezone(dt.timezone.utc) for h in range(0, 24, when["every"]) for fold in ((0, 1) if when["every"] == 1 else (0,))}
        return [m.astimezone(zone) for m in sorted(found)]
    wanted = when["day"] == day.isoformat() if when["how"] == "date" else day.weekday() in when["days"]
    return [at(dt.time.fromisoformat(when["at"])).astimezone(dt.timezone.utc).astimezone(zone)] if wanted else []


def times(when, since, until, zone):
    """[(its id, the moment)] of all its times after since, up to until (both
    in seconds). The id is the same however often it's asked."""
    day, last = (dt.datetime.fromtimestamp(s, zone).date() for s in (since, until))
    day -= dt.timedelta(days=1)
    found = []
    while day <= last:
        for m in moments(when, day, zone):
            if since < m.timestamp() <= until:
                found.append((f"time-{int(m.timestamp())}" if when["how"] == "hours" else f"time-{day}T{when['at']}", m))
        day += dt.timedelta(days=1)
    return found


# ------------------------------------------------------------- if it's so

def plain(text):
    return unicodedata.normalize("NFKC", clean(text, 1000)).casefold()


def in_words(text):
    return "".join(c if c.isalnum() else " " for c in text).split()


def has(text, wanted):
    """Whole words, one after the other: "ann" isn't in "annual". Scripts
    without spaces are looked through letter by letter."""
    text, wanted = plain(text), plain(wanted)
    a, b = in_words(text), in_words(wanted)
    if not b or any(ord(c) > 0x2e7f for c in wanted):
        return wanted in text
    return any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))


def compared(how, value, to):
    """value: what it is. to: what you typed."""
    if isinstance(value, list):  # several people or places: any of them
        return any(compared(how, v, to) for v in value)
    if how == "has":
        return has(value, to)
    same = (lambda a, b: plain(a) == plain(b)) if isinstance(value, str) else (lambda a, b: a == b)
    if how in ("is", "one_of"):
        return any(same(value, x) for x in (to if how == "one_of" else [to]))
    return bool(value) and (value < to if how == "before" else value >= to if len(to) == 5 else value > to)


def look(app, day, zone):
    return register.between(day, day, zone, apps=(app,))


def holds(c, happened, app, at, look=look):
    """Whether a condition is so. at: the moment, in your zone. Unknown when an
    app that's asked doesn't answer."""
    what, thing = c["what"], happened and happened.thing
    if what == "now":
        got = is_there(c, at, look)
    elif what in ("weekday", "day", "time"):
        got = compared(c["how"], {"weekday": at.weekday(), "day": at.date().isoformat(), "time": f"{at:%H:%M}"}[what], c["to"])
    elif what == "outside":
        got = bool(happened.outside) == c["to"]
    else:
        got = compared(c["how"], facts(what, happened, thing, app), c["to"])
    return got != c.get("not", False)


def facts(what, happened, thing, app):
    if what == "app":
        return [app_name(app), app.id]
    if not thing:
        return happened.words[:LONG["title"]] if what == "title" else ""
    if what == "who":
        from features import people
        names = people.contacts() if thing.who else {}
        return [*(names[i] for i in thing.who if i in names), *thing.names]
    return {"title": thing.title, "about": thing.about, "where": [p.name for p in thing.where], "its_day": thing.start[:10]}[what]


def is_there(c, at, look):
    """Whether something of an app's is going on at that moment, with these words if there are some."""
    got, without = look(c["app"], at.date().isoformat(), at.tzinfo)
    if without:
        raise Unknown(f"{app_name(register.APPS[c['app']])} didn't answer")
    return any(going_on(t, at) and (not c.get("word") or has(t.title, c["word"])) for t in got.get(c["app"], ())) == c["to"]


def going_on(thing, at):
    """Through all of a day, when it has no time."""
    days = thing.days()
    if not days or not days[0] <= at.date().isoformat() <= days[1]:
        return False
    if len(thing.start) <= 10:
        return True
    start, end = (dt.datetime.fromisoformat(x) for x in (thing.start, thing.end or thing.start))
    if not start.tzinfo or not end.tzinfo:
        return True
    return start == end or start <= at < end
