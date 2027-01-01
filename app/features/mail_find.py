"""Mail, finding one message again: by its Message-ID, which stays the same
when it's moved to another folder (its number there doesn't). And lists of
messages that say theirs, for the register."""
import datetime as dt
import email
import re
from collections import defaultdict

from features import mail
from features.mail import KIND_ORDER, MailError, choose, fetched, folders_in, good, listed, quoted, when, with_box

ROW = "(UID FLAGS INTERNALDATE BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE MESSAGE-ID)])"
SHOWN = ("inbox", "sent", "archive")  # where Search looks too
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def its_id(head):
    """A message's own ID, "" when there's none to find it by: one with other
    letters than an ID may have can't be asked for."""
    found = " ".join(str(head["Message-ID"] or "").split())
    return found if found.isascii() else ""


def mail_id(account_id, folder, validity, uid):
    if not uid.isdigit():
        raise MailError("There's no such message.", 404)

    def work(box):
        choose(box, folder, validity)
        data = good(box.conn.uid("FETCH", uid, "(UID BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])"), "read it")
        head = next((literal for _, literals in fetched(data) for _, literal in literals), None)
        if head is None:
            raise MailError("That message isn't there any more.", 404)
        return its_id(email.message_from_bytes(head))
    return with_box(account_id, work)


def mail_where(account_id, message_id, folder=""):
    """Looked for in the folder it was in, then in the others."""
    if not message_id or not message_id.isascii() or not message_id.isprintable():
        raise MailError("There's no such message.", 404)

    def work(box):
        there = folders_in(good(box.conn.list(), "list the folders"))
        there.sort(key=lambda f: (f["id"] != folder, KIND_ORDER.index(f["kind"]) if f["kind"] in KIND_ORDER else len(KIND_ORDER)))
        for f in there:
            try:
                choose(box, f["id"])
            except MailError:
                continue  # one that only holds other folders
            uids = (good(box.conn.uid("SEARCH", "HEADER", "Message-ID", quoted(message_id)), "look for it")[0] or b"").split()
            if uids:
                data = good(box.conn.uid("FETCH", uids[-1].decode(), ROW), "read it")
                row = next((r for r in (listed(*m) for m in fetched(data)) if r), None)
                if row:
                    return {**row, "account": account_id, "folder": f["id"], "validity": box.validity}
        raise MailError("That message isn't in this account any more.", 404)
    return with_box(account_id, work)


def rows(box, account_id, folder, uids):
    """Messages of the open folder, each with its Message-ID ("" without one)
    and arrived: when the server got it, whatever its own date says."""
    found = []
    for text, literals in fetched(good(box.conn.uid("FETCH", ",".join(uids), ROW), "read the list")) if uids else []:
        row, head = listed(text, literals), next((literal for before, literal in literals if b"HEADER.FIELDS" in before), b"")
        if row:
            came = re.search(rb'INTERNALDATE "([^"]+)"', text)
            found.append({**row, "account": account_id, "folder": folder, "validity": box.validity, "id": " ".join(str(email.message_from_bytes(head)["Message-ID"] or "").split()),
                          "arrived": when(came[1].decode("ascii", "replace").strip().replace("-", " ", 2)) if came else None})
    return found


def with_ids(account_id, messages):
    """What a search found (mail.find), with the Message-IDs: a question a
    folder, not one a message."""
    there = defaultdict(list)
    for m in messages:
        there[m["folder"], m["validity"]].append(m["uid"])

    def work(box):
        found = []
        for (folder, validity), uids in there.items():
            choose(box, folder, validity)
            found += rows(box, account_id, folder, uids)
        return found
    return with_box(account_id, work) if there else []


def of_days(account_id, first, last, most, arrived=False):
    """The newest messages of these days in the Inbox, Sent and Archive, by
    their own date. arrived: what came into the Inbox then, by the server's.
    The server counts days in a zone of its own, so there's one more each side."""
    with mail._boxes_lock:
        box = mail._boxes.get(account_id)
    if arrived and box and box.refused:  # asked again and again, so a refused login waits for you (mail.arrived)
        raise MailError("The login was refused.", 502, refused=True)
    a, b = (f"{d.day}-{MONTHS[d.month - 1]}-{d.year}" for d in (first - dt.timedelta(days=1), last + dt.timedelta(days=2)))

    def work(box):
        found = []
        for f in folders_in(good(box.conn.list(), "list the folders")):
            if f["kind"] not in (SHOWN[:1] if arrived else SHOWN):
                continue
            choose(box, f["id"])
            words = ("SINCE", a, "BEFORE", b) if arrived else ("SENTSINCE", a, "SENTBEFORE", b)
            uids = (good(box.conn.uid("SEARCH", "UNDELETED", *words), "search")[0] or b"").decode().split()
            found += rows(box, account_id, f["id"], sorted(uids, key=int, reverse=True)[:most])
        return found
    return with_box(account_id, work)
