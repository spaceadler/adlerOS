"""One person, one id: who in your contacts an email address, a number, a name
or a face belongs to. The id is the contact's (the address book's, or Monica's
without one), always as text, as the links have it.

Only what's certain is an answer: an address, a number or a whole name that
exactly one contact has, or a face that's theirs (features/faces.py). What you
confirmed yourself (data/people.json) beats all of it. Anything less is a
suggestion, asked for apart, and never used as if it were true. Nobody is an
answer too, so an address book that's away only means fewer names."""
import json
import re
import threading
import time
from collections import defaultdict

from core.config import DATA
from core.util import write_private
from features import calls, company, faces
from features.carddav import carddav_state
from features.mail import accounts, addresses
from features.ready import words_in

FILE = DATA / "people.json"  # [{kind, account, person}], person "" for "none of them"
FRESH = 60  # seconds the lists are kept: this is asked for every event and mail
MOST, LONGEST, SUGGESTED = 5000, 300, 5
NATIONAL = 8  # digits a number has at least when it's written without its country
KIND = re.compile(r"[a-z]{1,20}")
_locks = defaultdict(threading.Lock)
_kept = {}


def plain(kind, account):
    """An account as it's compared, "" when it can't be one."""
    account = str(account or "").strip()
    if kind == "email":
        return account.lower()
    if kind == "number":
        end = calls.tail(account)
        return end if len(end) > 5 else ""  # a service's short number is nobody's
    return faces.called(account) if kind == "name" else account


def kept(what, make):
    """A list, made again after FRESH seconds. When its app doesn't answer the
    last one stays, and it isn't asked again until then either."""
    with _locks[what]:
        at, got = _kept.get(what, (0, None))
        if got is None or time.monotonic() - at > FRESH:
            try:
                got = make()
            except LookupError:  # isn't set up
                got = {}
            except calls.AWAY:
                got = got or {}
            _kept[what] = (time.monotonic(), got)
        return got


def forget():
    """The lists are asked for again the next time."""
    _kept.clear()


# ------------------------------------------------------------- what you confirmed

def confirmed():
    """{(kind, account): a contact's id, or "" for none of them}."""
    try:
        got = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    return {(x["kind"], x["account"]): x["person"] for x in (got if isinstance(got, list) else [])
            if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("kind", "account", "person"))}


def confirm(kind, account, person):
    """Whose an account is: a contact's id, "" for none of them, None to take
    back what you said. kind: email, number, name, face, or a chat app's."""
    if not isinstance(kind, str) or not KIND.fullmatch(kind) or not isinstance(account, str) or len(account) > LONGEST or not plain(kind, account):
        raise ValueError("Which account?")
    if person and str(person) not in contacts():
        raise ValueError("Which contact?")
    with _locks["file"]:
        have = confirmed()
        have.pop((kind, plain(kind, account)), None)
        if person is not None:
            have[kind, plain(kind, account)] = str(person)
        if len(have) > MOST:
            raise ValueError(f"There are {MOST} already.")
        write_private(FILE, json.dumps([{"kind": k, "account": a, "person": p} for (k, a), p in have.items()], indent=1, ensure_ascii=False))
    forget()


# ------------------------------------------------------------- who

def everybody():
    """{"who": [(id, name, addresses)], "names": {id: name}, and for email,
    number and name {account: [the ids that have it]}}."""
    who = [(str(i), name, emails) for i, name, emails in company.everybody()]
    got = {"who": who, "names": {i: name for i, name, _ in who}, "email": defaultdict(list), "number": defaultdict(list), "name": defaultdict(list), "phones": defaultdict(list)}
    for i, name, emails in who:
        for kind, all_of_it in (("email", emails), ("name", [name])):
            for account in {plain(kind, a) for a in all_of_it} - {""}:
                got[kind][account].append(i)
    try:
        cards = carddav_state()[1]
    except LookupError:  # Monica's list has no numbers
        return got
    for c in cards:
        for account in {plain("number", p["value"]) for p in c["phones"]} - {""}:
            got["number"][account].append(c["id"])
        for p in c["phones"]:
            if len(digits := bare(p["value"])[1]) >= NATIONAL:
                got["phones"][digits[-NATIONAL:]].append((c["id"], p["value"]))
    return got


def contacts():
    """{id: name} of them all, {} when nothing says."""
    return kept("people", everybody).get("names", {})


def holders(kind, account):
    """The ids of everybody who has it."""
    if kind == "face":
        return kept("faces", of_faces).get(account, [])
    return kept("people", everybody).get(kind, {}).get(account, [])


def of_faces():
    """{Immich's id of a person: [the contacts' ids]}: the ones you picked in
    Contacts, and the ones with the same name."""
    found, mine = defaultdict(list), faces.picked()
    for i, name in contacts().items():
        if mine.get(i) or holders("name", plain("name", name)) == [i]:
            for face in faces.faces_of(i, name):
                found[face].append(i)
    return found


def said(kind, account):
    """What you confirmed: a contact's id, "" for none of them, None for nothing
    (or a contact that's gone)."""
    got, everyone = kept("confirmed", confirmed).get((kind, plain(kind, account))), contacts()
    return got if got == "" or got and (got in everyone or not everyone) else None


def who(kind, account):
    """The id of the contact this is, or None."""
    account = plain(kind, account)
    if not account:
        return None
    mine = said(kind, account)
    if mine is not None:
        return mine or None
    have = holders(kind, account)
    return have[0] if len(have) == 1 else None


def bare(number):
    """(whether it says its country, its digits), of a number as somebody wrote it."""
    number = str(number or "").replace("(0)", "").strip()
    digits = "".join(c for c in number if c in "0123456789")
    if number.startswith("+"):
        return True, digits
    return (True, digits[2:]) if digits.startswith("00") else (False, digits.lstrip("0"))


def who_calls(digits):
    """The id of the contact with this whole number, country first (41795550101),
    or None. One that's written with its country has to be the very same."""
    mine = said("number", digits)
    if mine is not None:
        return mine or None
    found = set()
    for person, number in kept("people", everybody).get("phones", {}).get(digits[-NATIONAL:], ()):
        whole, theirs = bare(number)
        if theirs == digits or not whole and digits.endswith(theirs) and len(digits) - len(theirs) <= 3:
            found.add(person)
    return found.pop() if len(found) == 1 else None


def yours():
    """The addresses your mail is sent from."""
    return kept("yours", lambda: {plain("email", x) for a in accounts() for x in addresses(a)})


def you():
    """Your own ids, when you're among your contacts: you aren't company."""
    def look():
        names = company.yours()
        return {i for i, name, emails in kept("people", everybody).get("who", []) if yours() & emails or tuple(words_in(name)) in names}
    return kept("you", look)


def found(pairs):
    """Who's among these, for a thing in the register: (the contacts' ids, the
    names of the others). pairs: (kind, account, name). You're left out."""
    ids, names = {}, {}
    for kind, account, name in pairs:
        one = who(kind, account)
        if one:
            ids[one] = True
        elif plain(kind, account) not in yours() and (name or account):
            names[" ".join(str(name or account).split())[:200]] = True
    return tuple(i for i in ids if i not in you()), tuple(names)


# ------------------------------------------------------------- who it may be

def suggestions(kind, account, name=""):
    """Who it could be, for you to confirm: [{id, name, why}]. name: what the
    account calls itself, which anybody can write, so it's only a hint."""
    account, everyone = plain(kind, account), contacts()
    if not account or who(kind, account) or kept("confirmed", confirmed).get((kind, account)) == "":
        return []
    out = {i: "has it too" for i in holders(kind, account)}
    calls_itself = faces.called(name or (account if kind == "name" else account.partition("@")[0] if kind == "email" else ""))
    out = {**{i: "the same name" for i in holders("name", calls_itself)}, **out}
    short = company.named(kept("people", everybody).get("who", []))
    words = words_in(calls_itself.replace(".", " ").replace("_", " "))
    for some in (words, words[:1]):
        if tuple(some) in short:
            out.setdefault(short[tuple(some)][0], "a name like it")
    return [{"id": i, "name": everyone[i], "why": why} for i, why in out.items() if i in everyone][:SUGGESTED]
