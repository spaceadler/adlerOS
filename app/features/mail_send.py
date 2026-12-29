"""Writing mail: a message made, handed to its account's own server (SMTP,
always over TLS), and a copy put in the account's Sent folder.

It says no more about you than it has to: its date is in UTC, and neither
this machine's name nor what sent it is in it."""
import base64
import imaplib
import re
import smtplib
import ssl
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from email import policy
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid

from features.mail import MailError, TIMEOUT, account, addresses, choose, folders_in, good, named, quoted, raw_message, smtp_of, why, with_box
from features.mail_message import Message

FILES_BYTES = 25 * 1024 * 1024  # what most servers take, all attachments together
MOST_PEOPLE = 100
MESSAGE_ID = re.compile(r"<[^<>\s]+>")
KEEPS_SENT = ("imap.gmail.com",)  # these file what they send in Sent by themselves
_done = OrderedDict()  # the page's number for a message -> its answer, or None while it's being sent
_done_lock = threading.Lock()


def written(value, limit):
    """A line you typed, for a header."""
    return re.sub(r"[\s\x00-\x1f\x7f]+", " ", str(value or "")).strip()[:limit]


def in_ascii(address):
    """An address as servers take it: "ann@müller.ch" -> "ann@xn--mller-kva.ch".
    ValueError when it isn't one."""
    user, _, domain = address.rpartition("@")
    domain = domain.encode("idna").decode()
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+", user) or not re.fullmatch(r"[A-Za-z0-9.-]+", domain):
        raise ValueError("not an email address")
    return f"{user}@{domain}"


def recipients(value, draft=False):
    """"Ann <ann@x.org>, bob@y.org" as addresses, or an error naming the one
    that's wrong. A draft leaves out one that's only half typed."""
    found = []
    typed = re.sub(r"[;\n]+", ",", str(value or "")[:20000])
    typed = re.sub(r"[\x00-\x1f\x7f]+", " ", typed).strip(" ,")
    if not typed:
        return found
    for name, address in named(typed):
        try:
            found.append(Address(name.strip(), addr_spec=in_ascii(address)))
        except (ValueError, HeaderParseError) as e:
            if not draft:
                raise MailError(f"“{address or name[:80]}” doesn't look like an email address.", 400) from e
    return found


def original(a, given):
    """The message this one answers or forwards."""
    about = given.get("about")
    if not isinstance(about, dict) or (isinstance(given.get("thread"), dict) and not given.get("keep")):
        return None  # a draft knows what it answers by itself: only its files are asked for
    return Message(raw_message(*spot(about)))


def spot(about):
    return [str(about.get(k) or "") for k in ("account", "folder", "validity", "uid")]


def thread(given, first):
    """The conversation it belongs to: (what it answers, all that came before)."""
    if isinstance(given.get("thread"), dict):  # a draft's, from when it was first saved
        said = given["thread"]
        its, before = MESSAGE_ID.findall(str(said.get("reply") or ""))[:1], MESSAGE_ID.findall(str(said.get("references") or ""))
    elif first and given.get("kind") == "reply":
        its = MESSAGE_ID.findall(str(first.mail.get("Message-ID") or ""))[:1]
        before = MESSAGE_ID.findall(str(first.mail.get("References") or first.mail.get("In-Reply-To") or ""))
    else:
        return "", ""
    return (its[0], " ".join([r for r in before if r != its[0]][-20:] + its)) if its else ("", "")


def compose(a, given, first, draft=False):
    """(the message, everyone it goes to). first: the one it's about, or the
    draft it was. draft: it isn't finished, so nobody has to be on it yet."""
    sender = str(given.get("from") or a["email"])
    if sender.casefold() not in [x.casefold() for x in addresses(a)]:
        raise MailError("That isn't one of this account's addresses.", 400)
    try:
        sender = in_ascii(sender)
        author = Address(written(a.get("sender"), 80), addr_spec=sender)
    except (ValueError, HeaderParseError) as e:
        raise MailError(f"Mail can't send from “{sender[:80]}”.", 400) from e
    lines = {name: recipients(given.get(name.lower()), draft) for name in ("To", "Cc", "Bcc")}
    everyone = list(dict.fromkeys(p.addr_spec for people in lines.values() for p in people))
    if not everyone and not draft:
        raise MailError("It needs someone to go to.", 400)
    if len(everyone) > MOST_PEOPLE:
        raise MailError(f"That's more than {MOST_PEOPLE} people.", 400)
    mail = EmailMessage(policy=policy.SMTP)
    mail["From"] = author
    for name in ("To", "Cc", "Bcc") if draft else ("To", "Cc"):  # sent, Bcc is only told to the server
        if lines[name]:
            mail[name] = lines[name]
    mail["Subject"] = written(given.get("subject"), 900)
    mail["Date"] = format_datetime(datetime.now(timezone.utc))
    mail["Message-ID"] = make_msgid(domain=sender.rpartition("@")[2])
    its, before = thread(given, first)
    if its:
        mail["In-Reply-To"] = its
        mail["References"] = before
    text = str(given.get("text") or "").replace("\r\n", "\n").replace("\r", "\n")
    mail.set_content(text if text.endswith("\n") else text + "\n", charset="utf-8", cte="quoted-printable")
    attach(mail, given, first)
    return mail, sender, everyone


def attach(mail, given, first):
    """The files you added, and the forwarded message's own you kept."""
    files = []
    for f in given.get("files") or []:
        try:
            files.append((written(f["name"], 200), str(f.get("type") or ""), base64.b64decode(f["data"], validate=True)))
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise MailError("One of the files didn't arrive whole. Add it again.", 400) from e
    kept = given.get("keep") or []
    if first and isinstance(kept, list):
        files += [(first.file_name(n, p), p.get_content_type(), first.content(p)) for n, p in first.files(inside=True) if n in kept]
    if sum(len(data) for _, _, data in files) > FILES_BYTES:
        raise MailError(f"The files are more than {FILES_BYTES // 1048576} MB together, which mail servers refuse.", 413)
    for name, kind, data in files:
        if not re.fullmatch(r"[a-z0-9]+/[a-z0-9.+-]+", kind) or kind.startswith(("message/", "multipart/")):
            kind = "application/octet-stream"
        mail.add_attachment(data, *kind.split("/"), filename=re.sub(r'[\\/"]+', " ", name) or "file")


def hand_over(a, sender, everyone, data):
    """Gives it to the account's server. Says who it refused."""
    host, port = smtp_of(a)
    server = {"host": host, "port": port}
    tls = ssl.create_default_context()
    # The name we'd greet with is this machine's; the server would write it in the message.
    hello = "[127.0.0.1]"
    try:
        smtp = (smtplib.SMTP_SSL(host, port, local_hostname=hello, timeout=TIMEOUT, context=tls) if port == 465
                else smtplib.SMTP(host, port, local_hostname=hello, timeout=TIMEOUT))
    except (OSError, smtplib.SMTPException) as e:
        raise MailError("Not sent. " + why(e, server)) from e
    try:
        try:
            if port != 465:
                smtp.starttls(context=tls)
            smtp.ehlo()
            user = a["email"] if a["host"].lower() == "imap.mail.me.com" else a["user"]  # iCloud: the whole address, for sending
            if "PLAIN" in smtp.esmtp_features.get("auth", "").upper().split():
                said = smtp.docmd("AUTH", "PLAIN " + base64.b64encode(f"\0{user}\0{a['password']}".encode()).decode())
                if said[0] != 235:
                    raise smtplib.SMTPAuthenticationError(*said)
            else:
                smtp.login(user, a["password"])
        except smtplib.SMTPAuthenticationError as e:
            raise MailError(f"Not sent. {host} refused the login.") from e
        except (OSError, smtplib.SMTPException, UnicodeEncodeError) as e:
            raise MailError("Not sent. " + why(e, server)) from e
        smtp.sock.settimeout(120)  # a big one takes its time
        try:
            return sorted(smtp.sendmail(sender, everyone, data))
        except smtplib.SMTPRecipientsRefused as e:
            code, said = next(iter(e.recipients.values()))
            raise MailError(f"Not sent. {host} refused {', '.join(e.recipients)}: {plain(said)}") from e
        except smtplib.SMTPResponseException as e:
            raise MailError(f"Not sent. {host} said: {plain(e.smtp_error)}") from e
        except (OSError, smtplib.SMTPException) as e:
            raise MailError(f"The connection to {host} broke while sending, so it may or may not have gone. Look in Sent before you send it again.") from e
    finally:
        smtp.close()


def plain(said):
    return (said.decode("utf-8", "replace") if isinstance(said, bytes) else str(said))[:200]


def keep_copy(a, mail, data):
    """A copy in Sent, unless the server put one there itself."""
    if a["host"].lower() in KEEPS_SENT:
        return

    def work(box):
        sent = next((f["id"] for f in folders_in(good(box.conn.list(), "list the folders")) if f["kind"] == "sent"), None)
        if not sent:
            raise MailError("This account has no Sent folder.")
        choose(box, sent)
        there = good(box.conn.uid("SEARCH", "HEADER", "Message-ID", quoted(str(mail["Message-ID"]))), "look in Sent")
        if not (there[0] or b"").split():
            good(box.conn.append(quoted(sent), "\\Seen", imaplib.Time2Internaldate(datetime.now(timezone.utc)), data), "keep a copy")
    with_box(a["id"], work)


def mark_answered(at):
    def work(box):
        choose(box, at[1], at[2])
        box.conn.uid("STORE", at[3], "+FLAGS.SILENT", "(\\Answered)")
    with_box(at[0], work)


def send(given):
    """Sends what the page wrote, once: asked again with the same number
    (the answer got lost on the way), it says what it said then."""
    number = str(given.get("number") or "")
    if not re.fullmatch(r"[a-zA-Z0-9-]{8,64}", number):
        raise MailError("That message has no number.", 400)
    with _done_lock:
        if number in _done:
            if _done[number] is None:
                raise MailError("It's still being sent.", 409)
            return _done[number]
        _done[number] = None
        while len(_done) > 200:
            _done.popitem(last=False)
    answer = None
    try:
        a = account(str(given.get("account") or ""))
        first = original(a, given)
        mail, sender, everyone = compose(a, given, first)
        data = mail.as_bytes()
        answer = {"ok": True, "refused": hand_over(a, sender, everyone, data), "note": ""}
    finally:
        with _done_lock:
            if answer:
                _done[number] = answer
            else:
                _done.pop(number, None)
    # It's gone. Whatever fails from here on is no reason to send it again.
    try:
        keep_copy(a, mail, data)
    except MailError as e:
        answer["note"] = f"There's no copy in Sent, though. {e}"
    answers = given.get("answers") or given.get("about")
    if isinstance(answers, dict) and given.get("kind") == "reply":
        try:
            mark_answered(spot(answers))
        except MailError:
            pass
    return answer
