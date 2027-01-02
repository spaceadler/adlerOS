"""Contacts: the address book your phone keeps (CardDAV), with Monica,
when it's connected, for what you know about people and your notes. Each
change goes to where it's kept."""
import base64
import functools
import re
import urllib.error
from xml.etree import ElementTree

from web.router import get, post

from features.carddav import (CARD_ID, card_by_id, card_detail, card_public, card_write, carddav_state,
                              carddav_status, vcard_props)
from features import faces, metrics
from features.mail import MailError
from features.together import PARTS, together
from features.monica import (CONTACT_ID, contact_detail, contacts_connect, contacts_list, contacts_status,
                             contacts_write, monica_error)
from features.monica_more import FILES, choices, file_add, more_delete, more_save, person_more, photo

CHANGE = 64 * 1024
FACES = 1000  # people from Immich the page gets, and all with a name


def address_book(answer):
    """A route that asks the address book (CardDAV)."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except KeyError:
            return req.send_json(404, {"error": "no such contact"})
        except LookupError:
            return req.send_json(409, {"error": "No address book: set it up in Contacts."})
        except urllib.error.HTTPError as e:
            return req.send_json(502, {"error": f"The address book said {e.code}"})
        except (OSError, ValueError, ElementTree.ParseError) as e:
            return req.send_json(502, {"error": f"Can't reach the address book ({str(e)[:120]})"})
    return asking


def monica(answer):
    """A route that asks Monica."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except LookupError:
            return req.send_json(409, {"error": "Monica isn't connected", "status": contacts_status()})
        except (urllib.error.HTTPError, OSError, ValueError) as e:
            return req.send_json(404 if isinstance(e, urllib.error.HTTPError) and e.code == 404 else 502, {"error": monica_error(e)})
    return asking


@get("/api/contacts/status")
def status(req):
    return req.send_json(200, contacts_status())


@get("/api/contacts/cards-status")
@address_book
def cards_status(req):
    return req.send_json(200, carddav_status())


@get("/api/contacts/cards")
@address_book
def cards(req):
    book, found = carddav_state(force=req.arg("again") == "1")
    return req.send_json(200, {"book": book["name"], "contacts": sorted((card_public(c) for c in found), key=lambda c: c["name"].casefold())})


@get("/api/contacts/card")
@address_book
def card(req):
    if not CARD_ID.fullmatch(req.arg("id")):
        return req.send_json(404, {"error": "no such contact"})
    return req.send_json(200, card_detail(req.arg("id")))


@get("/api/contacts/card-photo")
@address_book
def card_photo(req):
    if not CARD_ID.fullmatch(req.arg("id")):
        return req.send_json(404, {"error": "no such contact"})
    c = card_by_id(req.arg("id"))
    photo = next((p for p in vcard_props(c["text"]) if p["name"] == "PHOTO"), None) if c else None
    if not photo:
        return req.send(404, b"no photo")
    value = photo["value"]
    if value.startswith("data:"):
        kind, _, value = value[5:].partition(";base64,")
    else:
        kind = "image/" + (photo["params"].get("TYPE", ["jpeg"])[0].lower() or "jpeg")
    data = base64.b64decode(re.sub(r"\s", "", value), validate=False)
    if not data[:4] in (b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"\xff\xd8\xff\xdb", b"\xff\xd8\xff\xee") and not data.startswith((b"\x89PNG", b"GIF8", b"\xff\xd8")):
        return req.send(404, b"not a picture")
    ctype = "image/png" if data.startswith(b"\x89PNG") else "image/gif" if data.startswith(b"GIF8") else "image/jpeg"
    return req.send(200, data, ctype, [("Cache-Control", "private, max-age=300")])


@get("/api/contacts/list")
@monica
def people(req):
    page = int(req.arg("page") or 1) if (req.arg("page") or "1").isdigit() else 1
    return req.send_json(200, contacts_list(req.arg("q").strip(), max(1, min(page, 10000))))


@get("/api/contacts/contact")
@monica
def person(req):
    if not CONTACT_ID.fullmatch(req.arg("id")):
        return req.send_json(404, {"error": "not found"})
    return req.send_json(200, contact_detail(req.arg("id")))


@get("/api/contacts/more")
def more(req):
    """?id= Monica's or a card's, &tz=: the rest of what Monica knows about them."""
    if not (CONTACT_ID.fullmatch(req.arg("id")) or CARD_ID.fullmatch(req.arg("id"))):
        return req.send_json(404, {"error": "no such contact"})
    try:
        return req.send_json(200, person_more(req.arg("id"), req.arg("tz")[:64]))
    except LookupError:
        return req.send_json(404, {"error": "They aren't in Monica."})
    except (urllib.error.HTTPError, OSError, ValueError, ElementTree.ParseError) as e:
        return req.send_json(502, {"error": monica_error(e)})


@get("/api/contacts/choices")
@monica
def the_choices(req):
    return req.send_json(200, choices())


@get("/api/contacts/photo")
@monica
def a_photo(req):
    if not CONTACT_ID.fullmatch(req.arg("id")):
        return req.send(404, b"no photo")
    try:
        kind, data = photo(req.arg("id"))
    except KeyError:
        return req.send(404, b"not a picture")
    return req.send(200, data, kind, [("Cache-Control", "private, max-age=86400")])


@get("/api/contacts/together")
def with_you(req):
    """?part=mail|events|photos|over&name=&emails=a,b&phones=&tz=&key=: you and this person;
    key, the contact's id, is for who they are in Immich."""
    part, emails = req.arg("part"), [e.strip() for e in req.arg("emails")[:2000].split(",") if e.strip()]
    if part not in PARTS or not req.arg("name").strip():
        return req.send_json(400, {"error": "a part and a name"})
    try:
        metrics.need("people" if part == "over" else "together")
        return req.send_json(200, together(part, req.arg("name")[:300], emails, req.arg("tz")[:64], req.arg("key")[:300], req.arg("phones")[:2000].split(",")))
    except metrics.Off as e:
        return req.send_json(409, {"error": str(e)})
    except LookupError:
        return req.send_json(409, {"error": "That app isn't set up."})
    except MailError as e:
        return req.send_json(e.status, {"error": str(e)})
    except (urllib.error.HTTPError, OSError, ValueError, ElementTree.ParseError):
        return req.send_json(502, {"error": "It didn't answer."})


@get("/api/contacts/faces")
def the_faces(req):
    """The people in Immich, and who you said a contact is among them."""
    try:
        everybody = faces.people(again=req.arg("again") == "1")
    except LookupError:
        return req.send_json(409, {"error": "Immich isn't connected"})
    except (OSError, ValueError):
        return req.send_json(502, {"error": "Immich didn't answer."})
    kept = faces.picked()
    mine = set(kept.values())
    shown = [p for i, p in enumerate(everybody) if p["name"] or i < FACES or p["id"] in mine]
    return req.send_json(200, {"people": shown, "picked": kept})


@post("/api/contacts/face", body=CHANGE)
def face(req):
    """{key, person}: Immich's id, "" for none of them, null for the name's."""
    try:
        faces.pick(req.body.get("key"), req.body.get("person"))
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    return req.send_json(200, {"ok": True})


@post("/api/contacts/connect", body=CHANGE)
def connect(req):
    token = str(req.body.get("token") or "").strip()
    if len(token) > 4000 or not re.fullmatch(r"[A-Za-z0-9._-]*", token):
        return req.send_json(400, {"error": "That doesn't look like a Monica token."})
    return req.send_json(200, contacts_connect(token))


def card_change(req, what):
    """card-save, card-delete, card-note-add: a change in the address book."""
    try:
        return req.send_json(200, card_write(what, req.body))
    except KeyError:
        return req.send_json(404, {"error": "That contact isn't in the address book any more."})
    except LookupError as e:
        return req.send_json(409, {"error": str(e) if "Monica" in str(e) else "No address book."})
    except urllib.error.HTTPError as e:
        return req.send_json(409 if e.code == 412 else 502, {"error": "It changed on another device meanwhile: open it again." if e.code == 412 else f"The address book said {e.code}"})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError as e:
        return req.send_json(502, {"error": f"Can't reach the address book ({str(e)[:120]})"})


def monica_change(req, what, change=None):
    """create, update, delete, field-add, field-delete, note-add, note-delete,
    and more-save, more-delete, file-add (monica_more.py): a change in Monica."""
    try:
        return req.send_json(200, change(req.body) if change else contacts_write(what, req.body))
    except LookupError:
        return req.send_json(409, {"error": "Monica isn't connected", "status": contacts_status()})
    except urllib.error.HTTPError as e:
        return req.send_json(502, {"error": monica_error(e)})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError as e:
        return req.send_json(502, {"error": monica_error(e)})


for _what in ("card-save", "card-delete", "card-note-add"):
    post(f"/api/contacts/{_what}", body=CHANGE)(functools.partial(card_change, what=_what))
for _what in ("create", "update", "delete", "field-add", "field-delete", "note-add", "note-delete"):
    post(f"/api/contacts/{_what}", body=CHANGE)(functools.partial(monica_change, what=_what))
for _what, _change in (("more-save", more_save), ("more-delete", more_delete), ("file-add", file_add)):
    post(f"/api/contacts/{_what}", body=FILES * 4 // 3 + CHANGE if _what == "file-add" else CHANGE)(functools.partial(monica_change, what=_what, change=_change))
