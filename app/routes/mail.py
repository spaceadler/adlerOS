"""Mail: your accounts' folders and messages, from their own servers (IMAP).
What you write goes out through the same account's server (SMTP)."""
import datetime
import functools
import urllib.parse

from web.router import get, post

import ical

from features.mail import (MailError, account_public, accounts, connect, delete, disconnect, folders,
                           mark, messages, move, pin, raw_message)
from features.mail_drafts import drop, save
from features.mail_make import file_to_documents, mail_about
from features.mail_message import Message
from features.mail_send import FILES_BYTES, send

CHANGE = 16 * 1024
LETTER = FILES_BYTES * 4 // 3 + 2 * 1024 * 1024  # what you wrote, its files in base64


def mail(answer):
    """A route that asks a mail server."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except MailError as e:
            return req.send_json(e.status, {"error": str(e), "refused": e.refused})
    return asking


def opened(req):
    """The message a request is about."""
    return Message(raw_message(req.arg("account"), req.arg("folder"), req.arg("validity"), req.arg("uid")))


def picked(req):
    """The messages a change is about: (account, folder, validity, uids)."""
    b = req.body
    return (*(str(b.get(k) or "") for k in ("account", "folder", "validity")), b.get("uids"))


@get("/api/mail/accounts")
def account_list(req):
    return req.send_json(200, {"accounts": [account_public(a) for a in accounts()]})


@get("/api/mail/folders")
@mail
def folder_list(req):
    return req.send_json(200, {"folders": folders(req.arg("account"))})


@get("/api/mail/messages")
@mail
def message_list(req):
    return req.send_json(200, messages(req.arg("account"), req.arg("folder"), req.arg("q").strip(), req.arg("after")))


@get("/api/mail/message")
@mail
def message(req):
    return req.send_json(200, opened(req).about())


@get("/api/mail/html")
@mail
def message_html(req):
    """An HTML message as a page for Mail's frame. Nothing in it runs, and
    nothing is asked of the internet but pictures, once you say so."""
    pictures = req.arg("pictures") == "1"
    page, _ = opened(req).page(pictures)
    csp = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:" + (" https: http:" if pictures else "")
           + "; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; "
           "sandbox allow-same-origin allow-popups allow-popups-to-escape-sandbox")
    return req.send(200, page.encode("utf-8", "replace"), "text/html; charset=utf-8", [("Cache-Control", "private, no-store")], csp=csp, framed="SAMEORIGIN")


@get("/api/mail/file")
@mail
def message_file(req):
    """One attachment, always as a download."""
    found = opened(req)
    n = req.arg("n")
    part = next((p for i, p in found.files() if str(i) == n), None)
    if part is None:
        return req.send_json(404, {"error": "no such attachment"})
    name = urllib.parse.quote(found.file_name(int(n), part), safe="")
    return req.send(200, found.content(part), "application/octet-stream",
                    [("Content-Disposition", f"attachment; filename*=UTF-8''{name}"), ("Cache-Control", "private, no-store")],
                    csp="default-src 'none'; sandbox")


@get("/api/mail/about")
@mail
def about(req):
    """Its words and when it's about, to make a task or an event of it."""
    return req.send_json(200, mail_about(opened(req), ical.named_zone(req.arg("tz")[:64]) or datetime.timezone.utc))


@post("/api/mail/to-documents", body=CHANGE)
@mail
def to_documents(req):
    """{account, folder, validity, uid, n}: its file n into Documents."""
    b = {k: str(req.body.get(k) or "") for k in ("account", "folder", "validity", "uid", "n")}
    return req.send_json(*file_to_documents(Message(raw_message(b["account"], b["folder"], b["validity"], b["uid"])), b["n"]))


@post("/api/mail/seen", body=CHANGE)
@mail
def seen(req):
    mark(*picked(req), "seen", req.body.get("seen") is True)
    return req.send_json(200, {"ok": True})


@post("/api/mail/star", body=CHANGE)
@mail
def star(req):
    mark(*picked(req), "star", req.body.get("on") is True)
    return req.send_json(200, {"ok": True})


@post("/api/mail/pin", body=CHANGE)
@mail
def pin_message(req):
    pin(*picked(req), req.body.get("on") is True)
    return req.send_json(200, {"ok": True})


@post("/api/mail/move", body=CHANGE)
@mail
def move_messages(req):
    move(*picked(req), str(req.body.get("to") or ""))
    return req.send_json(200, {"ok": True})


@post("/api/mail/delete", body=CHANGE)
@mail
def delete_messages(req):
    delete(*picked(req), req.body.get("forever") is True)
    return req.send_json(200, {"ok": True})


@post("/api/mail/send", body=LETTER)
@mail
def send_message(req):
    answer = send(req.body)
    try:
        drop(req.body)  # its draft
    except MailError:
        answer = {**answer, "note": answer["note"] or "Its draft is still in Drafts, though."}
    return req.send_json(200, answer)


@post("/api/mail/draft", body=LETTER)
@mail
def save_draft(req):
    return req.send_json(200, save(req.body))


@post("/api/mail/undraft", body=CHANGE)
@mail
def drop_draft(req):
    drop(req.body)
    return req.send_json(200, {"ok": True})


@post("/api/mail/connect", body=CHANGE)
@mail
def add_account(req):
    return req.send_json(200, {"ok": True, "account": connect(req.body)})


@post("/api/mail/disconnect")
@mail
def remove_account(req):
    disconnect(str(req.body.get("account") or ""))
    return req.send_json(200, {"ok": True})
