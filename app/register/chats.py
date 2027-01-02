"""Chats in the register: with whom, in which app and when, from the list and
the counts Chats keeps. What a message says isn't here and is never asked for:
what an automation begins with is written into its history, and nothing stores
a message. Names in a chat are somebody else's words, so a contact is only
known by what features/chats_people.py is certain of."""
import time

from features import chats_people, chats_sync, people
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, has, line, said

AGAIN = 600  # seconds a chat that goes on is one happening for, of each who writes


def about(c):
    return ", ".join(x for x in (c["app_name"], "" if c["direct"] else "a group", "an old chat" if c["old"] and not c["on"] else "") if x)


def thing(c, start, more=""):
    """A group is nobody's, whoever is in it."""
    return Thing("chat", c["id"], line(c["name"], LONGEST), start=start, who=(c["person"],) if c["person"] else (), names=(c["called"],) if c["called"] and not c["person"] else (),
                 about=", ".join(x for x in (about(c), more) if x), outside=True)


def last(c, viewer):
    return said((c["last"] or {}).get("time", 0) / 1000, viewer)


def find(words, viewer):
    _, chats = chats_people.known()
    found = [c for c in chats.values() if not c["on"] and has(words, c["name"], c["called"], c["app_name"], chats_people.name_of(c))]
    return list(good(lambda c: thing(c, last(c, viewer)), sorted(found, key=lambda c: (c["last"] or {}).get("time", 0), reverse=True)))


def get(kind, key, viewer):
    c = chats_people.known()[1].get(key)
    return c and thing(c, last(c, viewer))


def between(first, last, viewer):
    """A chat for each day with messages in it. The days are the clock's here,
    as they were counted."""
    me, chats = chats_people.known()
    days = {}
    for room, day, mine, theirs in chats_sync.counted(first, last, me):
        if room in chats:  # a day that an old chat and the live one both have counts once
            at = day, chats[room]["on"] or room
            days[at] = max(days.get(at, (0, 0)), (mine, theirs), key=sum)
    rows = [(room, day, *n) for (day, room), n in sorted(days.items())]
    return list(good(lambda r: thing(chats[r[0]], r[1], f"{r[2] + r[3]} message{'' if r[2] + r[3] == 1 else 's'}"), rows))


def lately(since, viewer):
    """Who wrote and in which chat. Each who writes in it is told once in ten
    minutes, or a chat that goes on would begin an automation with every line.
    Old chats have nothing new."""
    me, chats = chats_people.known()
    now, out = time.time(), []
    for c in chats.values():
        for user, name, at in () if c["old"] else c["wrote"]:
            at /= 1000
            if not since < at <= now:
                continue
            person = chats_people.whose(user, me)[0]
            if person in people.you():
                continue
            t = Thing("chat", c["id"], line(c["name"], LONGEST), start=said(at, viewer), who=(person,) if person else (), names=() if person else (line(name),), about=about(c), outside=True)
            words = f"{people.contacts().get(person) or name} wrote{'' if c['direct'] else ' in ' + c['name']}{' (' + c['app_name'] + ')' if c['app_name'] else ''}"
            out.append(Happened(f"chat-new-{c['id']}-{user}-{int(at) // AGAIN}", "new", at, t, line(words), True))
    return sorted(out, key=lambda h: h.at)


register(App("chats", ("chat",), private=True, outside=THEIRS, find=find, get=get, between=between, lately=lately, events={"new": "A message came in"}))
