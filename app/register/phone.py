"""Calls in the register: the ones made in Phone, and the ones written down in
Monica, which have a day but no time. What you wrote about one is left out.
There are no events, since a browser can't see the phone's own calls."""
import datetime as dt

from features import people
from features.calls import made
from register import SOME, App, Thing, register
from register.shared import LONGEST, good, has, said


def maker(viewer):
    def thing(c):
        who = people.who("number", c["number"]) if c["number"] else c["person"]
        name = people.contacts().get(str(who)) or c["name"]
        return Thing("call", f"monica|{c['id']}" if c["at"] is None else f"{c['at']}|{c['number']}", f"Call with {name}"[:LONGEST], start=c["day"] if c["at"] is None else said(c["at"], viewer),
                     who=(str(who),) if who else (), names=() if who else (name,), about="They called" if c["them"] else "You called")
    return thing


def every(viewer):
    return made("1970-01-01", dt.datetime.now(viewer).date().isoformat(), viewer)


def newest(things):
    return sorted(things, key=lambda t: t.start, reverse=True)


def find(words, viewer):
    number, thing = "".join(ch for ch in words if ch.isdigit()), maker(viewer)
    dialled = lambda c: len(number) > 3 and number in "".join(ch for ch in c["number"] if ch.isdigit())
    return newest(t for c in every(viewer) for t in good(thing, [c]) if dialled(c) or has(words, t.title, c["name"]))


def get(kind, key, viewer):
    """One made in Phone and then written down as well is Monica's from then
    on, so its old key gives that one."""
    at, _, number = key.partition("|")
    if not at.isdigit() or len(at) > 11:
        return next((t for t in good(maker(viewer), every(viewer)) if t.key == key), None)
    day = said(int(at), viewer)[:10]
    that_day = list(good(maker(viewer), made(day, day, viewer)))
    who = people.who("number", number)
    return next((t for t in that_day if t.key == key), None) or next((t for t in that_day if who and t.who == (who,) and t.key.startswith("monica|") and t.about == "You called"), None)


def between(first, last, viewer):
    return sorted(good(maker(viewer), made(first, last, viewer)), key=lambda t: t.start)


register(App("phone", ("call",), outside=SOME, private=True, find=find, get=get, between=between))
