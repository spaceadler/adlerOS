"""Documents in the register: the papers in Paperless, who each is from, a new
one, and one with a date to pay, cancel or answer by. All of it is somebody
else's words. What a paper says isn't here, only its title and its day."""
import datetime as dt
import re
import urllib.error

from features.deadlines import deadlines, newest
from features.documents import paperless_all, paperless_json
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, line, moment

SHOWN, LAST = 60, (20, 200)  # found at once, and how many of the newest are looked through


def senders():
    """{a correspondent's number: their name}."""
    return {c["id"]: c["name"] for c in paperless_all("correspondents/")}


def thing(d, names, start="", about=""):
    name = line(names.get(d.get("correspondent")))
    return Thing("document", str(int(d["id"])), line(d.get("title"), LONGEST) or f"Document {d['id']}", start=start or str(d.get("created") or "")[:10], names=(name,) if name else (), about=about)


def listed(query):
    got = paperless_json("documents/", {"page_size": SHOWN, "truncate_content": "true", **query}).get("results") or []
    names = senders() if got else {}
    return list(good(lambda d: thing(d, names), got))


def find(words, viewer):
    return listed({"query": words})


def get(kind, key, viewer):
    if not re.fullmatch(r"[1-9]\d{0,9}", key):
        return None
    try:
        found = paperless_json(f"documents/{key}/")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return thing(found, senders())


def between(first, last, viewer):
    """By the date on the paper."""
    return listed({"created__date__gte": first, "created__date__lte": last, "ordering": "created"})


def lately(since, viewer):
    """The dates on a paper are the ones from the day it came, so it says the
    same whenever it's asked."""
    for n in LAST:
        docs = newest(n)
        came = lambda d: moment(d["added"], viewer).timestamp()
        if len(docs) < n or not all(at > since for at in good(came, docs)):
            break
    names = senders() if docs else {}

    def happened(d):
        at = came(d)
        if not since < at <= dt.datetime.now(viewer).timestamp():
            return None
        one, found = thing(d, names), deadlines(d, dt.datetime.fromtimestamp(at, viewer).date())
        out = [Happened(f"document-new-{one.key}", "new", at, one, f"A new document: {one.title}")]
        if found:
            day = dt.date.fromisoformat(found[0]["day"])
            out.append(Happened(f"document-deadline-{one.key}", "deadline", at, thing(d, names, found[0]["day"], found[0]["says"]), f"{one.title}: {found[0]['says'].lower()} {day.day} {day:%B %Y}"))
        return out
    return sorted((h for both in good(happened, docs) for h in both), key=lambda h: h.at)


register(App("documents", ("document",), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"new": "A new document", "deadline": "A new document has a day to pay, cancel or answer by"}))
