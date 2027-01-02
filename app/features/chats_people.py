"""Whose the accounts in Chats are, and what follows from it: somebody's chats
on their page in Contacts, how much you wrote with whom, and who's waiting for
an answer.

An account is a user of your own Matrix server that a bridge made, or one the
import made for an old chat. Certain is only what you said yourself, or a
phone number (WhatsApp's) that exactly one contact has. A name is somebody
else's words, so it only ever suggests. Groups say nothing about who anybody
is. Nothing here knows what a message says."""
import datetime as dt
import re
import time
from collections import defaultdict

from features import chats_sync, metrics, people
from features.chats_rooms import GHOST, OLD_PERSON
from features.ready import words_in

NUMBER = re.compile(r"@whatsapp_([1-9][0-9]{7,14}):(.+)")  # the only app whose ids are phone numbers
HOUR = 3600
SOON, LATE = 3 * HOUR, 14 * 24 * HOUR  # how long somebody waits before it's said, and after which it no longer is
SHOWN, MOST_DAYS = 12, 31


# ------------------------------------------------------------- whose it is

def kind_of(user):
    """What an account is kept under, in what you confirm."""
    ghost = GHOST.fullmatch(user)
    return ghost[1] if ghost else "archive" if OLD_PERSON.fullmatch(user) else "matrix"


def number_of(user, me):
    """Its phone number. Another server could call anybody anything, so only of your own."""
    found = NUMBER.fullmatch(user)
    return found[1] if found and found[2] == me.partition(":")[2] else ""


def whose(user, me):
    """(the contact's id or None, how that's known: "said", "number" or "")."""
    said = people.said(kind_of(user), user)
    if said is not None:
        return said or None, "said"
    number = number_of(user, me)
    found = people.who_calls(number) if number else None
    return found, "number" if found else ""


def across(chat, me):
    """(account, its name) of the one other person in a chat, or None: in a
    group, and in an old one where only one of several ever wrote."""
    if not chat["direct"]:
        return None
    others = chat["with"]
    if len(others) > 1:  # your own account in the app can be in it too
        others = [(u, name) for u, name in others if whose(u, me)[0] not in people.you()]
    if len(others) != 1:
        return None
    if chat["old"]:
        a, b = set(words_in(chat["name"])), set(words_in(others[0][1]))
        if not (a and a <= b or b and b <= a) and chat["name"] != others[0][1]:
            return None
    return others[0]


def known():
    """(your id, {chat: what it is, with its account, its person and how that's known})."""
    me, chats = chats_sync.chats_now()
    out = {}
    for c in chats:
        user, name = across(c, me) or ("", "")
        person, how = whose(user, me) if user else (None, "")
        out[c["id"]] = {**c, "user": user, "called": name, "person": person, "how": how, "on": ""}
    for old, live in chats_sync.pairs().items():
        if old in out and live in out:  # the same chat: what's known of one is known of both
            a, b = out[old], out[live]
            if a["how"] and not b["how"]:
                b.update({k: a[k] for k in ("person", "how")})
            a.update({k: b[k] for k in ("user", "called", "person", "how")}, on=live)
    return me, out


def there():
    """The same, with no chats while the list is still being read."""
    try:
        return known()
    except OSError:
        return "", {}


def key(c):
    """Who a chat counts for: a person once, whatever they write with."""
    return ("person", c["person"]) if c["person"] else ("account", c["user"]) if c["user"] else ("chat", c["on"] or c["id"])


def name_of(c):
    return people.contacts().get(c["person"]) or c["name"]


# ------------------------------------------------------ saying who it is

def one(room):
    me, chats = known()
    if room not in chats:
        raise KeyError("No such chat")
    return me, chats[room]


def who_is(room):
    """For a chat's header. ask: whether it can be said at all. maybe: who it
    could be. no: you said it's none of your contacts."""
    me, c = one(room)
    if not c["user"] or not people.contacts():
        return {"ask": False, "person": None, "name": "", "how": "", "no": False, "maybe": []}
    return {"ask": True, "person": c["person"], "name": people.contacts().get(c["person"], ""), "how": c["how"], "no": c["how"] == "said" and not c["person"], "maybe": maybe(c, me)}


def maybe(c, me):
    """Who it could be: the same number first, then a name like it."""
    if c["how"]:
        return []
    number, found = number_of(c["user"], me), {}
    for s in (*(people.suggestions("number", number, c["called"]) if number else ()), *people.suggestions(kind_of(c["user"]), c["user"], c["called"])):
        found.setdefault(s["id"], s)
    return list(found.values())[:people.SUGGESTED]


def say_who(room, person):
    """person: a contact's id, "" for none of them, None to take back what you
    said. Gives who it is now, and what you had said before, to undo it."""
    if person is not None and not isinstance(person, str):
        raise ValueError("Which contact?")
    _, c = one(room)
    if not c["user"]:
        raise ValueError("A group isn't one person.")
    was = people.said(kind_of(c["user"]), c["user"])
    people.confirm(kind_of(c["user"]), c["user"], person)
    return {**who_is(room), "was": was}


# ------------------------------------------------------------ how many

def tallies(rows, chats):
    """{who it counts for: {day: [yours, theirs]}}. An old chat and the live one
    of the same app can both have a day's messages: that day counts once."""
    by = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for room, day, mine, theirs in rows:
        c = chats.get(room)
        if c:
            one = by[key(c), day, c["app"]][c["old"]]
            one[0] += mine
            one[1] += theirs
    out = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for (who, day, _), sides in by.items():
        mine, theirs = max(sides.values(), key=sum)
        out[who][day][0] += mine
        out[who][day][1] += theirs
    return out


def span(first, last, most=MOST_DAYS):
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not 0 <= (z - a).days < most:
        raise ValueError(f"up to {most} days")
    return a.isoformat(), z.isoformat()


def days(first, last, most=MOST_DAYS):
    """Who you wrote with on these days and how much, the most first. A group
    is there when you wrote in it yourself."""
    first, last = span(first, last, most)
    me, chats = there()
    if not chats:
        return {"items": [], "total": 0}
    of = defaultdict(list)
    for c in chats.values():
        of[key(c)].append(c)
    found = []
    for who, on in tallies(chats_sync.counted(first, last, me), chats).items():
        mine, theirs = (sum(n[i] for n in on.values()) for i in (0, 1))
        c = max(of[who], key=lambda c: (not c["old"], (c["last"] or {}).get("time", 0)))
        if c["user"] or c["direct"] or mine:
            found.append({"room": c["id"], "name": name_of(c), "person": c["person"], "group": not c["direct"], "apps": sorted({x["app_name"] for x in of[who] if x["app_name"]}), "mine": mine, "theirs": theirs, "days": len(on)})
    found.sort(key=lambda x: (-x["mine"] - x["theirs"], x["name"].casefold()))
    return {"items": found[:SHOWN], "total": sum(x["mine"] + x["theirs"] for x in found)}


def person(contact):
    """Somebody's page: their chats, the newest first, when each of you last
    wrote, how many messages in each year, and chats that may be theirs too."""
    me, chats = there()
    mine = [c for c in chats.values() if c["person"] == contact]
    sides = chats_sync.last_written([c["id"] for c in mine]) if mine else {}
    wrote = {c["id"]: max((c["last"] or {}).get("time", 0), *sides.get(c["id"], (0, 0))) for c in mine}
    when = lambda c: max(wrote[x["id"]] for x in mine if c["id"] in (x["id"], x["on"]))
    years = defaultdict(int)
    for on in tallies(chats_sync.counted_in([c["id"] for c in mine], me) if metrics.on("texts") else (), chats).values():
        for day, both in on.items():
            years[day[:4]] += sum(both)
    return {"ready": bool(chats), "chats": [{**{k: c[k] for k in ("name", "app", "app_name", "old", "how")}, "room": c["id"], "time": when(c)} for c in sorted((c for c in mine if not c["on"]), key=when, reverse=True)],
            "mine": max((s[0] for s in sides.values()), default=0), "theirs": max((s[1] for s in sides.values()), default=0),
            "years": [[int(y), n] for y, n in sorted(years.items(), reverse=True) if y > "1970"], "maybe": theirs_too(contact, chats, me)}


def theirs_too(contact, chats, me):
    """Chats nobody's known for whose account could be this contact's."""
    called, out = set(words_in(people.contacts().get(contact, ""))), {}
    for c in chats.values():
        if c["user"] and not c["on"] and not c["how"] and c["user"] not in out and (called & set(words_in(c["called"])) or number_of(c["user"], me)):
            why = next((s["why"] for s in maybe(c, me) if s["id"] == contact), "")
            if why:
                out[c["user"]] = {"room": c["id"], "name": c["called"], "app": c["app"], "app_name": c["app_name"], "why": why}
    return list(out.values())[:people.SUGGESTED]


# ------------------------------------------------------- who's waiting

def waits(c, me, now):
    """Whether the last word in a chat is theirs, and waits for yours."""
    last = c["last"]
    return bool(c["user"] and not c["old"] and not c["muted"] and not c["encrypted"] and last and not last["mine"] and last["kind"] != "notice"
                and last["sender"] == c["user"] and SOON <= now - last["time"] / 1000 <= LATE)


def waiting(now=None):
    """The chats where somebody waits for you, the newest first, each person
    once. Who you wrote to since, with another app too, doesn't wait."""
    metrics.need("waiting")
    now = now or time.time()
    me, chats = there()
    some = sorted((c for c in chats.values() if waits(c, me, now)), key=lambda c: c["last"]["time"], reverse=True)
    if not some:
        return []
    of, calm, out = defaultdict(list), chats_sync.calm(), {}
    for c in chats.values():
        of[key(c)].append(c)
    wrote = chats_sync.last_written([c["id"] for x in some for c in of[key(x)]])
    for c in some:
        mine = [wrote.get(x["id"], (0, 0))[0] for x in of[key(c)]] + [x["last"]["time"] for x in of[key(c)] if x["last"] and x["last"]["mine"]]
        if key(c) not in out and c["last"]["time"] > max([*mine, calm.get(c["id"], 0)]):
            out[key(c)] = {"room": c["id"], "message": c["last"]["id"], "name": name_of(c), "person": c["person"], "app": c["app"], "app_name": c["app_name"], "time": c["last"]["time"]}
    return list(out.values())


def not_waiting(room, until):
    """Until they write again, in any of their chats. until: when the message
    was written that you saw there, 0 to take it back."""
    if isinstance(until, bool) or not isinstance(until, int) or not 0 <= until < 2 ** 53:
        raise ValueError("Up to when?")
    _, chats = known()
    if room not in chats:
        raise KeyError("No such chat")
    chats_sync.keep_calm({c["id"]: until for c in chats.values() if key(c) == key(chats[room])})
    return {"ok": True}
