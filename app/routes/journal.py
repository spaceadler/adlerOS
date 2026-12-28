"""Journal: your dated notes as a journal. An entry itself is read and
saved over the files API (/api/files/text), like any note."""
from web.router import get, post

from features.files import good_name
from features.journal import journal, journal_choose, journal_part, journal_search, journal_start


@get("/api/journal", storage=True)
def everything(req):
    return req.send_json(200, journal())


@get("/api/journal/search", storage=True)
def search(req):
    return req.send_json(200, {"hits": journal_search(req.arg("q")[:200])})


@post("/api/journal/folder", storage=True)
def folder(req):
    """{"path": a folder of yours}, or {"start": true} for a new one."""
    if req.body.get("start") is True:
        got = journal_start()
    else:
        got = journal_choose(req.body.get("path"))
    return req.send_json(200 if got.get("ok") else 400, got)


@post("/api/journal/part", storage=True)
def part(req):
    name = req.body.get("name")
    if not good_name(name) or name.startswith("."):
        return req.send_json(400, {"error": "a name without / that doesn't start with a dot"})
    got = journal_part(name)
    return req.send_json(200 if got.get("ok") else 409, got)
