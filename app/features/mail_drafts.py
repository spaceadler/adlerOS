"""Drafts: what you're writing, kept in its account's own Drafts folder as
you write, so your phone and every other mail app have it too.

A message on a mail server can't be changed, so each save puts a new one
there and only then takes the one before it out. One message being written is
told apart from another by the page's number for it."""
import imaplib
import re
import threading
from collections import OrderedDict
from datetime import datetime, timezone

from features.mail import MailError, account, choose, folders_in, good, quoted, take_out, with_box
from features.mail_message import Message
from features.mail_send import compose, original

NUMBER = re.compile(r"[a-zA-Z0-9-]{8,64}")
_places = OrderedDict()  # number -> {"lock", "at": where its draft is, "over": sent or discarded}
_places_lock = threading.Lock()


def place(number):
    if not NUMBER.fullmatch(number):
        raise MailError("That message has no number.", 400)
    with _places_lock:
        mine = _places.setdefault(number, {"lock": threading.Lock(), "at": None, "over": False})
        _places.move_to_end(number)
        while len(_places) > 200:
            _places.popitem(last=False)
        return mine


def where(given):
    """The draft the page says it has: (account, folder, validity, uid), or None."""
    at = given.get("draft")
    if not isinstance(at, dict):
        return None
    at = tuple(str(at.get(k) or "") for k in ("account", "folder", "validity", "uid"))
    return at if re.fullmatch(r"[1-9][0-9]{0,9}", at[3]) else None


def take_away(at):
    """Takes a draft out for good. Only from a Drafts folder: nothing else is ever deleted here."""
    def work(box):
        if not any(f["id"] == at[1] and f["kind"] == "drafts" for f in folders_in(good(box.conn.list(), "list the folders"))):
            return
        choose(box, at[1], at[2])
        take_out(box, at[3])
        box.lists = {}
    try:
        with_box(at[0], work)
    except MailError as e:
        if e.status not in (404, 409):  # gone already, or the folder numbered anew
            raise


def save(given):
    """Keeps what's written so far. Says where, and which files it has."""
    mine = place(str(given.get("number") or ""))
    with mine["lock"]:
        if mine["over"]:
            raise MailError("That message was sent or discarded already.", 409)
        a = account(str(given.get("account") or ""))
        first = original(a, given)
        mail, _, _ = compose(a, given, first, draft=True)
        data = mail.as_bytes()

        tries = []

        def work(box):
            drafts = next((f["id"] for f in folders_in(good(box.conn.list(), "list the folders")) if f["kind"] == "drafts"), None)
            if not drafts:
                raise MailError("This account has no Drafts folder, so it isn't saved.", 404)

            def there():
                choose(box, drafts)
                found = good(box.conn.uid("SEARCH", "HEADER", "Message-ID", quoted(str(mail["Message-ID"]))), "find the draft")
                return (found[0] or b"").decode().split()
            uids = there() if tries else []  # with_box runs this again when the connection broke: the first may have arrived
            tries.append(True)
            box.lists = {}
            if not uids:
                good(box.conn.append(quoted(drafts), "(\\Draft \\Seen)", imaplib.Time2Internaldate(datetime.now(timezone.utc)), data), "save the draft")
                uids = there()
            if not uids:
                raise MailError("The mail server took the draft, but doesn't show it.")
            return (a["id"], drafts, box.validity, uids[-1])
        now = with_box(a["id"], work)
        before = {at for at in (mine["at"], where(given)) if at and at != now}
        mine["at"] = now
        for at in before:
            try:
                take_away(at)
            except MailError:
                pass  # the new one is safe; an old one too many is no reason to say otherwise
        made = Message(data)
        return {"ok": True, "draft": dict(zip(("account", "folder", "validity", "uid"), now)),
                "thread": {"reply": str(mail["In-Reply-To"] or ""), "references": str(mail["References"] or "")},
                "files": [{"n": n, "name": made.file_name(n, p), "type": p.get_content_type(), "size": len(made.content(p))} for n, p in made.files()]}


def drop(given):
    """The message is sent or discarded: its draft goes, and none comes after it."""
    mine = place(str(given.get("number") or ""))
    with mine["lock"]:
        mine["over"] = True
        for at in {at for at in (mine["at"], where(given)) if at}:
            take_away(at)
        mine["at"] = None
