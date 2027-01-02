"""Mood next to texting: how many messages a day you and somebody wrote, and how
you were on that day. The counts are Chats' own (chats_sync.py, by the day and
the chat, never a word), and only of contacts who are certain by the rules in
chats_people.py. A group is nobody's, so it counts for nobody.

Only for your own page: no notification, no mail, no AI, no key and no
automation gets any of it. What's more than chance goes through Side by side
(suggest_patterns.py)."""
import datetime as dt
import statistics
import time
from collections import defaultdict

from features import chats_people, chats_sync, metrics, people, suggest_kept
from features.mood import entries, trackers
from features.suggest_facts import gone
from features.suggest_kinds import Away
from register.shared import line

MOST_DAYS, SIDE = 366, 14  # SIDE: days on each side before the two are compared


def daily(first, last):
    """{contact: {day: [yours, theirs]}}, without the messages of anybody who
    isn't certain, and without yourself. The days are the clock's here."""
    me, chats = chats_people.known()
    counted = chats_people.tallies(chats_sync.counted(first, last, me), chats)
    return {who: dict(on) for (kind, who), on in counted.items() if kind == "person" and who not in people.you()}


def usual(days):
    """What's usual on a day with any, of {day: how many}. More than that is a lot."""
    return statistics.median(n for n in days.values() if n) if any(days.values()) else 0


def together(by):
    """{day: how many} of all of them."""
    out = defaultdict(int)
    for on in by.values():
        for day, both in on.items():
            out[day] += sum(both)
    return out


def left_out():
    """Who isn't offered first: who died, is archived, or is never to be
    suggested. None when Monica doesn't answer, so it isn't known."""
    try:
        return gone() | {key for kind, key in suggest_kept.noes() if kind == suggest_kept.PERSON}
    except Away:
        return None


def listed(by):
    """(the people to pick from, the others), who you wrote with most first."""
    names, out = people.contacts(), left_out()
    some = [{"id": p, "name": line(names[p], 200)} for p in sorted(by, key=lambda p: (-sum(map(sum, by[p].values())), p)) if p in names]
    return [p for p in some if out is not None and p["id"] not in out], [p for p in some if out is None or p["id"] in out]


def feeling(first, last, viewer):
    """(what it's called and its scale, {day: the average}) of your mood."""
    kept = trackers()
    main = next((t for t in kept if t["tag"] == "mood"), None) or next((t for t in kept if t["type"] == "range"), None)
    if not main:
        return None, {}
    on = defaultdict(list)
    for e in entries(first, last, viewer):
        for tag, n in e["values"]:
            if tag == main["tag"] and isinstance(n, (int, float)):
                on[e["day"]].append(n)
    return {"label": main["label"], "min": main["min"] or 0, "max": main["max"] or 10}, {d: round(statistics.fmean(v), 2) for d, v in on.items()}


def beside(first, last, viewer, person=""):
    """The view: {days, people, others, …} of these days, for everybody or one."""
    metrics.need("mood-texting")
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days < MOST_DAYS:
        raise ValueError(f"up to {MOST_DAYS} days")
    by = daily("0001-01-01", "9999-12-31")
    if person and person not in by:
        raise LookupError("There are no messages with them that are certain.")
    some, others = listed(by)
    shown = [person] if person else [p["id"] for p in some]
    main, felt = feeling(a.isoformat(), z.isoformat(), viewer)
    since = min((d for p in shown for d in by[p] if d > "1970-01-01"), default="")
    days = []
    for n in range((z - a).days + 1):
        day = (a + dt.timedelta(days=n)).isoformat()
        sides = [by[p][day] for p in shown if day in by[p]]
        days.append({"day": day, "mood": felt.get(day), "yours": sum(s[0] for s in sides), "theirs": sum(s[1] for s in sides)})
    return {"days": days, "people": some, "others": others, "mood": main, "since": since, "reading": chats_sync.reading(), "said": compared(days, since), "shifted": shifted(viewer)}


def compared(days, since):
    """{usual, much: [days, mood], rest: [days, mood]}, or None with too few of them."""
    known = [d for d in days if since and d["day"] >= since]
    much = usual({d["day"]: d["yours"] + d["theirs"] for d in known})
    both = [[d["mood"] for d in known if d["mood"] is not None and (d["yours"] + d["theirs"] > much) is more] for more in (True, False)]
    if not much or min(map(len, both)) < SIDE:
        return None
    return {"usual": round(much), "much": [len(both[0]), round(statistics.fmean(both[0]), 1)], "rest": [len(both[1]), round(statistics.fmean(both[1]), 1)]}


def shifted(viewer):
    """Whether the clock here, which the messages are counted by, isn't yours."""
    now = time.time()
    return dt.datetime.fromtimestamp(now, viewer).utcoffset() != dt.datetime.fromtimestamp(now).astimezone().utcoffset()
