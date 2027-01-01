"""Mail, finding one message again: by its Message-ID, which stays the same
when it's moved to another folder (its number there doesn't)."""
import email

from features.mail import KIND_ORDER, MailError, choose, fetched, folders_in, good, listed, quoted, with_box

ROW = "(UID FLAGS INTERNALDATE BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE)])"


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
