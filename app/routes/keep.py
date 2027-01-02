"""What the parts about people ask: more of somebody's page, a gift's task, a
note to a call, and keeping something from a chat or a mail. Every address here
is for the page only, as in routes/automations.py: no AI, key or automation
can use one. A question with somebody's words in it is a POST, so they aren't
in an address."""
import functools
import json
import urllib.error

import ical
from features import call_notes, chats_keep, gifts, keep_files, mail_keep, person_page
from features.alerts import zone
from features.birthdays import birthdays_changed
from features.mail import MailError, raw_message
from features.mail_message import Message
from features.suggest_kinds import Away
from routes.automations import yours
from web.router import get, post

WORDS = 32 * 1024


def keeps(app):
    """A route of the page's alone that asks another app. app: who it is, to
    say who didn't answer."""
    def wrap(answer):
        @yours
        def asked(req):
            try:
                return answer(req)
            except json.JSONDecodeError as e:  # a ValueError, but nothing you said
                raise OSError("no JSON") from e
            except KeyError as e:
                raise LookupError("That isn't there any more.") from e

        @functools.wraps(answer)
        def answering(req):
            try:
                return asked(req)
            except MailError as e:
                return req.send_json(e.status, {"error": str(e)})
            except urllib.error.HTTPError as e:
                return req.send_json(502, {"error": f"{app} said {e.code}.", "code": e.code})
            except keep_files.AppAway as e:
                return req.send_json(502, {"error": f"{e} didn't answer."})
            except Away:
                return req.send_json(502, {"error": "Contacts didn't answer, so it can't be told. Try again."})
            except OSError:
                return req.send_json(502, {"error": f"{app} didn't answer."})
        return answering
    return wrap


def viewer(req):
    return ical.named_zone(req.arg("tz")[:64]) or zone()


# ------------------------------------------------------------- a person's page

NAMES = {"notes": "Notes", "entries": "Journal", "papers": "Documents", "meet": "Places"}


@get("/api/keep/person/")
def person(req):
    """/api/keep/person/<notes|entries|papers|meet>?id=: one part of the page."""
    which = req.rest
    return keeps(NAMES.get(which, "adlerOS"))(lambda r: person_page.part(r.arg("id")[:300], which))(req)


@get("/api/keep/gift")
@keeps("Contacts")
def gift(req):
    """?id=: whether there's a task for their gift, and when."""
    return gifts.gift(req.arg("id")[:300])


@post("/api/keep/gift")
@keeps("Tasks")
def gift_switch(req):
    """{id, on, project}: theirs on or off."""
    got = gifts.switch(req.body.get("id"), req.body.get("on"), req.body.get("project"))
    birthdays_changed()  # its loop looks at once
    return got


# ------------------------------------------------------------- calls

@get("/api/keep/calls")
@keeps("Contacts")
def call_notes_all(req):
    """What you wrote about calls; ?id=: about the ones with that person."""
    return call_notes.of_person(req.arg("id")[:300]) if req.arg("id") else call_notes.every()


@post("/api/keep/calls", body=WORDS)
@keeps("Phone")
def call_note(req):
    """{at, number, text}: a call's note, "" to remove it. Gives what was there."""
    return call_notes.write(req.body.get("at"), req.body.get("number"), req.body.get("text"))


# ------------------------------------------------------------- chats

@post("/api/keep/when", body=WORDS)
@keeps("Chats")
def when(req):
    """{text, at, tz}: the day a message names, or null. Nothing of it is kept."""
    return {"when": chats_keep.when_in(req.body.get("text"), req.body.get("at"), ical.named_zone(str(req.body.get("tz") or "")[:64]) or zone())}


@post("/api/keep/chat-file", storage=True)
def chat_file(req):
    """{media, name, where: files | gallery | documents, folder, at}"""
    b = req.body

    def save(_):
        status, got = chats_keep.save(b.get("media"), b.get("name"), b.get("where"), b.get("folder"), b.get("at"))
        if status >= 500:
            raise keep_files.AppAway("Paperless")
        if status >= 400:
            raise ValueError(got.get("error") or "Documents didn't take it.")
        return got
    return keeps("Immich" if b.get("where") == "gallery" else "Chats")(save)(req)


@get("/api/keep/document")
@keeps("Paperless")
def document(req):
    """?task=: what became of a file Paperless got."""
    return chats_keep.document_of(req.arg("task"))


@get("/api/keep/trip-chats")
@keeps("Chats")
def trip_chats(req):
    """?id=: who you wrote with on a trip's days."""
    return chats_keep.during(req.arg("id"), viewer(req))


# ------------------------------------------------------------- mail

@get("/api/keep/mail")
@keeps("Mail")
def mail(req):
    """?account=&folder=&validity=&uid=: who wrote it, the bookings in it with
    your trips on those days, and its addresses."""
    return mail_keep.about(Message(raw_message(req.arg("account"), req.arg("folder"), req.arg("validity"), req.arg("uid"))), req.arg("account"), viewer(req))


@post("/api/keep/address")
@keeps("The address server")
def address(req):
    """{text}: where an address is. It asks OpenStreetMap (GEOCODE_URL)."""
    return mail_keep.find_address(req.body.get("text"))


@post("/api/keep/trip-bookings")
@keeps("Mail")
def trip_bookings(req):
    """{id}: the bookings in your mail for a trip's days."""
    return mail_keep.for_trip(req.body.get("id"))
