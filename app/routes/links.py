"""Links between things in your apps: what one is linked to, a link made or
taken away, and where a linked mail is now."""
from web.router import get, post

from features.links import KINDS, link_add, link_remove, links_of, links_unmatch, load
from features.mail import MailError
from features.mail_find import mail_id, mail_where


@get("/api/links")
def links(req):
    """?kind=, key=: the thing's own."""
    if req.arg("kind") not in KINDS:
        return req.send_json(404, {"error": "there's no such kind of thing"})
    return req.send_json(200, {"links": links_of(req.arg("kind"), req.arg("key")[:1000])})


@get("/api/links/all")
def every(req):
    return req.send_json(200, {"links": load()})


@post("/api/links/change", body=16 * 1024)
def change(req):
    """{do: add, a, b} or {do: remove, id}, or {do: unmatch}."""
    try:
        if req.body.get("do") == "add":
            before = {x["id"] for x in load()}
            made = link_add(req.body.get("a"), req.body.get("b"))
            return req.send_json(200, {"id": made, "new": made not in before})
        if req.body.get("do") == "remove":
            link_remove(req.body.get("id"))
            return req.send_json(200, {"ok": True})
        if req.body.get("do") == "unmatch":
            links_unmatch()
            return req.send_json(200, {"ok": True})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except KeyError as e:
        return req.send_json(404, {"error": str(e).strip("'")})
    return req.send_json(400, {"error": "do: add, remove or unmatch"})


@get("/api/links/mail-id")
def message_id(req):
    """A mail's own Message-ID, the same whatever folder it's in."""
    try:
        return req.send_json(200, {"id": mail_id(*(req.arg(k)[:1000] for k in ("account", "folder", "validity", "uid")))})
    except MailError as e:
        return req.send_json(e.status, {"error": str(e)})


@get("/api/links/mail")
def mail(req):
    """?account=, id=, folder= where it was: the message as Mail opens it."""
    try:
        return req.send_json(200, mail_where(req.arg("account")[:200], req.arg("id")[:1000], req.arg("folder")[:1000]))
    except MailError as e:
        return req.send_json(e.status, {"error": str(e)})
