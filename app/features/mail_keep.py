"""What a mail says about a person, a trip and a place: who wrote it, for
Contacts; a booking, for the trip on those days; an address, for the map.

A booking is certain only when the mail says so for programs to read
(schema.org's reservations, which airlines, railways and hotels put in). Words
and a date make it a maybe, said as one. Nothing is fetched from the internet
because of a mail: an address is looked up when you ask for it. And nothing is
linked or saved here, that's always your click."""
import datetime as dt
import re
import time
import urllib.parse

from core.settings import install_setting
from features import leave, people, trips
from features.booked import reservations
from features.chats_clean import plain
from features.dates import find_dates
from features.links import links_of
from features.mail import MailError, accounts, addresses as own_addresses, find, header_facts, raw_message
from features.mail_find import its_id
from features.mail_message import Message

ROOM, LINES = 60000, 800           # letters and lines looked at
EACH, PATIENCE = 12, 25            # mails of an account read for a trip, seconds for all of them
SOUNDS = re.compile(r"\b(?:booking|reservation|itinerary|e-?tickets?|boarding pass|check-?in|buchung\w*|reservierung\w*|reisebestätigung|réservation|prenotazione|reserva)\b", re.I)
OF = (("flight", re.compile(r"\b(?:flight|flug|vol|volo|vuelo|boarding)\b", re.I)), ("train", re.compile(r"\b(?:train|zug|rail|bahn|treno|tren)\b", re.I)),
      ("hotel", re.compile(r"\b(?:hotel|hostel|guest ?house|apartment|room|check-?out|zimmer|unterkunft|nights?)\b", re.I)))
STREET = r"[^\W\d_][\w.'’/ -]{1,50}"
NUMBER_LAST = re.compile(rf"(?<!\w)({STREET}? \d{{1,4}} ?[a-zA-Z]?)(?!\w)")          # Long Lane 12
NUMBER_FIRST = re.compile(r"(?<!\w)(\d{1,5}[a-zA-Z]? (?:[^\W\d_][\w.'’-]{0,30} ){1,4}(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|square|sq|way|boulevard|blvd|place|court|close|row|quay|terrace|crescent)\b\.?)", re.I)
TOWN = re.compile(r"(?<!\w)((?:[A-Z]{1,2}-)?\d{4,6} [^\W\d_][\w.'’-]{1,30}(?: [^\W\d_][\w.'’-]{1,30}){0,2})")  # 8123 Newtown
TOWN_FIRST = re.compile(r"^[,\s]*([^\W\d_][\w.'’ -]{1,40},? (?:[A-Z]{2} )?(?:\d{5}(?:-\d{4})?|[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}))(?!\w)")  # Newtown, XY 01234
MONTH = re.compile(r"\b(?:jan|feb|mar|apr|may|mai|jun|jul|aug|sep|oct|okt|nov|dec|dez)[a-z]*\b", re.I)


# ------------------------------------------------------------- who wrote

def names_of(name):
    """(first, last) as a contact has them: Stone, Ann is Ann Stone."""
    if name.count(",") == 1:
        last, first = (x.strip() for x in name.split(","))
        if first and last:
            return first, last
    first, _, last = name.strip().rpartition(" ")
    return (first, last) if first else (last, "")


def sender(head):
    """Who wrote it: whose the address is when that's certain, else who it
    could be, and the name and address for a new contact."""
    found = header_facts(head)["from"]
    who = found[0] if len(found) == 1 else {}
    email = (who.get("email") or "").strip()
    if not re.fullmatch(r"[^\s@<>\"]{1,64}@[^\s@<>\"]{1,190}", email) or plain(email, 300) != email:
        return None
    if email.lower() in {a.lower() for account in accounts() for a in own_addresses(account)}:
        return None  # you
    name = plain(who.get("name") or "", 100)
    first, last = names_of("" if "@" in name else name)
    person = people.who("email", email)
    return {"name": " ".join(x for x in (first, last) if x), "first": first, "last": last, "email": email, "person": person, "known": people.contacts().get(person, "") if person else "",
            "maybe": [] if person else people.suggestions("email", email, name)}


# ------------------------------------------------------------- bookings

def on_days(first, last):
    """Your trips on these days."""
    return [{"id": t["id"], "title": t["title"], "from": t["from"], "to": t["to"]} for t in trips.load()["trips"] if t["from"] <= last and t["to"] >= first]


def seems(subject, words, sent, viewer):
    """A mail that reads like a booking: what of, and the days it names after it was sent."""
    text = f"{subject}\n{words}"[:ROOM]
    hit = SOUNDS.search(text)
    kind = next((k for k, of in OF if of.search(text)), "")
    if not hit or not kind:
        return None
    base = dt.datetime.fromtimestamp(sent, viewer).date() if sent else dt.datetime.now(viewer).date()
    days = [d for d in find_dates(text, base) if base <= d["day"] <= base + dt.timedelta(days=500)]
    if not days:
        return None
    first = min(days, key=lambda d: d["day"])
    return {"kind": kind, "sure": False, "title": "", "number": "", "from": first["day"].isoformat(), "to": first["day"].isoformat(), "words": first["words"]}


def bookings(message, viewer):
    found = [{**b, "sure": True, "words": ""} for b in reservations(message)]
    if not found:
        facts = header_facts(message.mail)
        one = seems(facts["subject"] or "", message.quote(), facts["date"], viewer)
        found = [one] if one else []
    return [{**b, "trips": on_days(b["from"], b["to"])} for b in found]


# ------------------------------------------------------------- addresses

def addresses_in(text, most=3):
    """What reads like an address: a street with its number, and a town with
    its postcode, on one line or the next one."""
    found, lines = [], [" ".join(line.split())[:200] for line in text[:ROOM].splitlines()[:LINES]]
    lines = [line for line in lines if line]
    for i, line in enumerate(lines):
        after = lines[i + 1] if i + 1 < len(lines) else ""
        for street in (NUMBER_FIRST.search(line), *NUMBER_LAST.finditer(line)):
            if not street or MONTH.search(street[1]):
                continue
            rest = line[street.end():]
            town = TOWN.match(rest.lstrip(" ,")) or TOWN_FIRST.match(rest) or (not rest.strip(" ,") and (TOWN.match(after) or TOWN_FIRST.match(after)))
            if town:
                one = plain(f"{street[1].strip()}, {town[1].strip()}", 200)
                if one.casefold() not in {x.casefold() for x in found}:
                    found.append(one)
                break
        if len(found) >= most:
            break
    return found


def looked_up_at():
    return urllib.parse.urlsplit(install_setting("GEOCODE_URL", "https://nominatim.openstreetmap.org")).hostname or ""


def find_address(text):
    """Where an address is, by the server car mode's times come from. Only
    these words are sent, and only when you said so."""
    line = leave.address(text) if isinstance(text, str) else ""
    if not line:
        raise ValueError("That isn't an address that can be looked up.")
    at = leave.where_is(line)
    return {"address": line, "lat": at[0], "lon": at[1]} if at else {"address": line, "lat": None, "lon": None}


# ------------------------------------------------------------- for the page

def about(message, account, viewer):
    """Everything the page offers for an open mail, all of it only offers."""
    known = its_id(message.mail)
    linked = {x["key"] for x in links_of("mail", f"{account}|{known}") if x["kind"] == "trip"} if known else set()
    found = bookings(message, viewer)
    places = list(dict.fromkeys([b["address"] for b in found if b.get("address")] + addresses_in(message.quote())))[:3]
    return {"sender": sender(message.mail), "bookings": [{**b, "trips": [{**t, "linked": t["id"] in linked} for t in b["trips"]]} for b in found],
            "addresses": places, "server": looked_up_at()}


def for_trip(trip_id):
    """The bookings in your mail for a trip's days: only the certain ones, in
    the newest mails that have one. An account that doesn't answer is named."""
    trip = next((t for t in trips.load()["trips"] if t["id"] == trip_id), None)
    if not trip:
        raise LookupError("There's no such trip.")
    until, found, away, every = time.monotonic() + PATIENCE, [], [], True
    linked = {x["key"] for x in links_of("trip", trip_id) if x["kind"] == "mail"}
    for a in accounts():
        try:
            for m in find(a["id"], "schema.org reservationNumber", EACH):
                if time.monotonic() > until:
                    every = False
                    break
                message = Message(raw_message(a["id"], m["folder"], m["validity"], m["uid"]))
                known = its_id(message.mail)
                here = [b for b in reservations(message) if b["from"] <= trip["to"] and b["to"] >= trip["from"]]
                if here and known:
                    found.append({"account": a["id"], "folder": m["folder"], "validity": m["validity"], "uid": m["uid"], "subject": plain(m["subject"] or "", 300), "bookings": here, "linked": f"{a['id']}|{known}" in linked})
        except (MailError, OSError):
            away.append(a.get("name") or a.get("email") or "Mail")
    return {"mails": found, "away": away, "all": every, "accounts": len(accounts())}
