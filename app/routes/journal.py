"""Journal: your dated notes as a journal. An entry itself is read and
saved over the files API (/api/files/text), like any note."""
import datetime

from web.router import get, post

from features import metrics
from features.files import good_name
from features.journal_numbers import numbers
from features.journal import good_lock, journal, journal_choose, journal_lock, journal_part, journal_relock, journal_sealed, journal_search, journal_start


@get("/api/journal", storage=True)
def everything(req):
    return req.send_json(200, journal())


@get("/api/journal/numbers", storage=True)
def in_numbers(req):
    """?today=: how often and how much you've written, by part, and your tags."""
    try:
        today = datetime.date.fromisoformat(req.arg("today"))
    except ValueError:
        today = datetime.date.today()
    if not metrics.on("journal"):
        return req.send_json(409, {"error": "You turned this off in Metrics."})
    return req.send_json(200, numbers(today=today))


@get("/api/journal/search", storage=True)
def search(req):
    return req.send_json(200, {"hits": journal_search(req.arg("q")[:200], window=True)})


@post("/api/journal/folder", storage=True)
def folder(req):
    """{"path": a folder of yours}, or {"start": true} for a new one."""
    if req.body.get("start") is True:
        got = journal_start()
    else:
        got = journal_choose(req.body.get("path"))
    return req.send_json(200 if got.get("ok") else 400, got)


def named(req):
    name = req.body.get("name")
    return name if good_name(name) and not name.startswith(".") else None


@post("/api/journal/part", storage=True)
def part(req):
    """A new part; with "lock", one whose entries the browser encrypts."""
    name, lock = named(req), req.body.get("lock")
    if not name:
        return req.send_json(400, {"error": "a name without / that doesn't start with a dot"})
    if lock is not None and not good_lock(lock):
        return req.send_json(400, {"error": "that isn't a lock"})
    got = journal_part(name, lock)
    return req.send_json(200 if got.get("ok") else 409, got)


@post("/api/journal/lock", storage=True)
def relock(req):
    """A locked part's key under a new passphrase, or without "was", a lock
    for a part that has none."""
    name, lock = named(req), req.body.get("lock")
    if not name or not good_lock(lock):
        return req.send_json(400, {"error": "a locked part and its new lock"})
    got = journal_relock(name, lock, req.body["was"]) if "was" in req.body else journal_lock(name, lock)
    return req.send_json(200 if got.get("ok") else 409, got)


@post("/api/journal/sealed", storage=True)
def sealed(req):
    """{path, mtime}: this entry is encrypted now, its readable file can go."""
    got = journal_sealed(req.body.get("path"), req.body.get("mtime"))
    return req.send_json(200 if got.get("ok") else 409, got)
