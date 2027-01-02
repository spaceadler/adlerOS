"""Contacts in the register: the address book's people, or Monica's without
one. Somebody has no day of their own, but for their birthday."""
import datetime as dt
import urllib.error

from features.carddav import CARD_ID, card_by_id, card_public, carddav_state
from features.monica import CONTACT_ID, contact_card, contacts_list, monica_contact
from register import TAKEN, App, Happened, Place, Thing, register
from register.shared import LONGEST, good, has, line, midnight


def thing(c, day="", about=None):
    """of a card, or of one of Monica's people, whose number tells the page so."""
    reach = [x["value"] for k in ("phones", "emails") for x in c.get(k) or ()]
    return Thing("person", str(c["id"]), c["name"][:LONGEST], {"number": "1"} if isinstance(c["id"], int) else {}, day, where=tuple(Place(line(a)) for a in c.get("addresses") or () if a.strip()),
                 who=(str(c["id"]),), about=line(next(iter(reach), c.get("company") or "")) if about is None else about)


def cards():
    return [card_public(c) for c in carddav_state()[1]]


def find(words, viewer):
    number = "".join(ch for ch in words if ch.isdigit())
    try:
        book = cards()
    except LookupError:  # no address book: Monica's people
        return list(good(thing, contacts_list(words)["contacts"]))
    found = []
    for c in book:
        phones, emails = ([x["value"] for x in c[k]] for k in ("phones", "emails"))
        dialled = len(number) > 3 and any(number in "".join(ch for ch in p if ch.isdigit()) for p in phones)
        if dialled or has(words, c["name"], c["nickname"], c["company"], *phones, *emails):
            found.append(c)
    return list(good(thing, sorted(found, key=lambda c: (not has(words, c["name"]), c["name"].casefold()))))


def get(kind, key, viewer):
    try:
        carddav_state()
    except LookupError:
        try:
            found = contact_card(monica_contact(key)) if CONTACT_ID.fullmatch(key) else None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise
        return thing(found) if found and found["id"] else None
    found = card_by_id(key) if CARD_ID.fullmatch(key) else None
    return thing(card_public(found)) if found else None


def birthdays(first, last):
    """[(the day, who, how old or 0)] between two days. 29 February's is on the 28th in other years."""
    found, people = [], set()
    for c in cards():
        born = c.get("birthday") or ""
        if not born or (c["name"], born) in people:  # twice in the book
            continue
        people.add((c["name"], born))
        for year in range(first.year, last.year + 1):
            try:
                day = dt.date.fromisoformat(f"{year}-{born[-5:]}")
            except ValueError:
                if born[-5:] != "02-29":
                    break
                day = dt.date(year, 2, 28)
            age = year - int(born[:4]) if len(born) == 10 else 0
            if first <= day <= last and age >= 0:
                found.append((day, c, age if age < 130 else 0))
    return sorted(found, key=lambda f: (f[0], f[1]["name"].casefold()))


def between(first, last, viewer):
    """Whose birthday is on these days."""
    return list(good(lambda f: thing(f[1], f[0].isoformat(), f"Birthday, turning {f[2]}" if f[2] else "Birthday"), birthdays(*(dt.date.fromisoformat(d) for d in (first, last)))))


def lately(since, viewer):
    now = dt.datetime.now(viewer)

    def happened(f):
        day, c, age = f
        at = midnight(day, viewer).timestamp()
        return at > since and Happened(f"person-birthday-{c['id']}-{day}", "birthday", at, thing(c, day.isoformat()), f"It's {line(c['name'])}'s birthday{f', turning {age}' if age else ''}")
    return list(good(happened, birthdays(dt.datetime.fromtimestamp(max(0, since), viewer).date(), now.date())))


register(App("contacts", ("person",), outside=TAKEN, find=find, get=get, between=between, lately=lately,
             events={"birthday": "It's somebody's birthday"}))
