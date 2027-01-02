"""Mail in the register: who, when and the subject, never a word of what's in
it. All of it is somebody else's words, a sender's name too, so a contact is
only known by the address. An address can be forged as well: who it's from is
what the mail says."""
import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor

from features import people
from features.mail import MailError, accounts
from features.mail import find as searched
from features.mail_find import mail_where, of_days, with_ids
from features.notes_mail import ours
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, line, said

MOST, KEY = 60, 1000  # messages of an account's folder; letters of a key, as a link takes them
ADDRESSES = 20  # of one mail: a list's can be hundreds


def each(ask):
    """Every account at once. One that's away leaves the others."""
    def one(a):
        try:
            return ask(a["id"])
        except MailError as e:
            return e
    theirs = accounts()
    if not theirs:
        raise LookupError("not set up")
    with ThreadPoolExecutor(len(theirs)) as pool:
        got = list(pool.map(one, theirs))
    if all(isinstance(g, MailError) for g in got):
        raise OSError(str(got[0]))
    return [m for g in got if not isinstance(g, MailError) for m in g]


def maker(viewer):
    def thing(m):
        key = f"{m['account']}|{m['id']}"
        if not m["id"] or len(key) > KEY:
            return None  # one without an ID can't be found again
        who, _ = people.found([("email", p["email"], p["name"]) for p in (m["from"] + m["to"] + m["cc"])[:ADDRESSES]])
        _, names = people.found([("email", p["email"], p["name"]) for p in m["from"][:ADDRESSES]])
        sender = next(iter(m["from"]), {"name": "", "email": ""})
        return Thing("mail", key, (m["subject"] or "(no subject)")[:LONGEST], {"folder": m["folder"]}, said(m["date"], viewer) if m["date"] else "",
                     who=who, names=names, about=line(f"From {sender['name'] or sender['email']}") if sender["name"] or sender["email"] else "", outside=True)
    return thing


def listed(messages, viewer):
    """Each once, the newest first."""
    found = {}
    for t in good(maker(viewer), sorted(messages, key=lambda m: m["date"] or 0, reverse=True)):
        found.setdefault(t.key, t)
    return list(found.values())


def find(words, viewer):
    return listed(each(lambda a: with_ids(a, searched(a, words, MOST))), viewer)


def get(kind, key, viewer):
    account, _, message = key.partition("|")
    try:
        return maker(viewer)({**mail_where(account, message), "id": message})
    except MailError as e:
        if e.status == 404:
            return None
        raise OSError(str(e)) from e


def between(first, last, viewer):
    days = [dt.date.fromisoformat(d) for d in (first, last)]
    return [t for t in listed(each(lambda a: of_days(a, *days, MOST)), viewer) if first <= t.start[:10] <= last]


def lately(since, viewer):
    """What came into the inboxes, read or not, by when the server got it: a
    mail's own date can say anything."""
    now = time.time()
    days = [dt.datetime.fromtimestamp(max(86400, at), viewer).date() for at in (since, now)]
    thing, found = maker(viewer), {}
    came = [m for m in each(lambda a: of_days(a, *days, MOST, arrived=True)) if m["arrived"] and since < m["arrived"] <= now and not ours(m)]

    def happened(m):
        t = thing(m)
        return t and Happened(f"mail-new-{t.key}", "new", m["arrived"], t, line(f"{t.about or 'New mail'}: {t.title}"))
    for h in good(happened, sorted(came, key=lambda m: m["arrived"])):
        found.setdefault(h.id, h)
    return list(found.values())


register(App("mail", ("mail",), outside=THEIRS, private=True, find=find, get=get, between=between, lately=lately,
             events={"new": "A mail came in"}))
