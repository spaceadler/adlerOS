"""Mail: your accounts, each on its own IMAP server, always over TLS:
folders, messages newest first, search (the server's own) and one message
with its attachments. The mail stays on the server; here only the logins
are kept (data/mail.json), which messages you pinned (data/mail-pins.json)
and, in memory, the last few messages opened."""
import base64
import datetime as dt
import email
import imaplib
import json
import re
import secrets
import socket
import ssl
import threading
import time
from collections import OrderedDict
from email.errors import HeaderParseError
from email.header import Header, decode_header
from email.utils import getaddresses, parsedate_to_datetime

from core.config import DATA
from core.util import write_private

MAIL_FILE = DATA / "mail.json"
PINS_FILE = DATA / "mail-pins.json"
PAGE = 50  # messages a page
MOST_PINS = 30  # a folder
TIMEOUT = 30
IDLE = 300  # a connection unused this long is made again, not tried
REFUSED_WAIT = 300  # a refused login isn't tried again for this long, so nothing locks the account
BIGGEST = 60 * 1024 * 1024  # the biggest message opened here
KEPT_BYTES = 40 * 1024 * 1024  # messages kept in memory, so an attachment isn't fetched twice
STARTTLS_PORTS = (143, 1143)  # these start plain and switch to TLS before the login; the rest are TLS from the start
STATUS_FOLDERS = 40  # unread counts are asked for up to this many folders
HOST = re.compile(r"[A-Za-z0-9]([A-Za-z0-9.-]{0,250}[A-Za-z0-9])?")
UID = re.compile(r"[1-9][0-9]{0,9}")
# A search of a big mailbox answers on one line; imaplib stops at 1 MB.
imaplib._MAXLINE = max(imaplib._MAXLINE, 16 * 1024 * 1024)

KINDS = {"\\sent": "sent", "\\drafts": "drafts", "\\archive": "archive", "\\junk": "junk",
         "\\trash": "trash", "\\all": "all", "\\flagged": "flagged"}
# For a server that doesn't say which folder is which.
KIND_NAMES = {"sent": "sent", "sent items": "sent", "sent messages": "sent", "drafts": "drafts",
              "archive": "archive", "archives": "archive", "junk": "junk", "spam": "junk",
              "junk e-mail": "junk", "trash": "trash", "deleted items": "trash", "deleted messages": "trash",
              # German, French, Italian, Spanish, Portuguese and Dutch servers' own names.
              "gesendet": "sent", "gesendete objekte": "sent", "gesendete elemente": "sent", "entwürfe": "drafts", "archiv": "archive", "papierkorb": "trash", "gelöschte objekte": "trash", "gelöschte elemente": "trash",
              "envoyés": "sent", "messages envoyés": "sent", "éléments envoyés": "sent", "brouillons": "drafts", "corbeille": "trash", "éléments supprimés": "trash", "courrier indésirable": "junk", "indésirables": "junk",
              "inviati": "sent", "posta inviata": "sent", "bozze": "drafts", "archivio": "archive", "cestino": "trash", "posta indesiderata": "junk",
              "enviados": "sent", "borradores": "drafts", "rascunhos": "drafts", "papelera": "trash", "lixo": "trash", "lixeira": "trash", "correo no deseado": "junk",
              "verzonden": "sent", "verzonden items": "sent", "concepten": "drafts", "prullenbak": "trash", "verwijderde items": "trash", "ongewenst": "junk"}
KIND_ORDER = ("inbox", "flagged", "drafts", "sent", "archive", "all", "junk", "trash", "")


class MailError(Exception):
    """Something to tell the reader, with the answer's status."""

    def __init__(self, said, status=502, refused=False):
        super().__init__(said)
        self.status, self.refused = status, refused


# ------------------------------------------------------------- the accounts

_file_lock = threading.Lock()


def accounts():
    """Every account, passwords included: never for the page as it is."""
    try:
        got = json.loads(MAIL_FILE.read_text())
    except (OSError, ValueError):
        return []
    return [a for a in got.get("accounts") or [] if isinstance(a, dict) and a.get("id")] if isinstance(got, dict) else []


def account_public(a):
    smtp, smtp_port = smtp_of(a)
    return {**{k: a.get(k, "") for k in ("id", "email", "name", "host", "port", "user", "sender")},
            "addresses": addresses(a), "smtp": smtp, "smtpPort": smtp_port}


# Where an account's mail is sent from, by where it's read.
SMTP = {"imap.purelymail.com": ("smtp.purelymail.com", 465), "imap.mail.me.com": ("smtp.mail.me.com", 587),
        "imap.gmail.com": ("smtp.gmail.com", 465), "imap.fastmail.com": ("smtp.fastmail.com", 465)}


def smtp_of(a):
    """(server, port) for sending: as given, as known, or by its name."""
    host = a["host"].lower()
    if a.get("smtp"):
        return a["smtp"], a.get("smtpPort") or 465
    return SMTP.get(host) or ("smtp." + host[5:] if host.startswith("imap.") else host, 465)


def addresses(a):
    """What an account may write as: its address, then its aliases."""
    return [a["email"], *(x for x in a.get("aliases") or [] if isinstance(x, str))]


def account(wanted):
    found = next((a for a in accounts() if a["id"] == wanted), None)
    if not found:
        raise MailError("That account isn't set up here any more.", 404)
    return found


def connect(given):
    """Adds an account, or replaces the one with that address, once its
    server has taken the login."""
    def field(name, limit=320):
        value = given.get(name)
        value = str(value if value is not None else "").strip()
        if len(value) > limit or re.search(r"[\x00-\x1f\x7f]", value):
            raise MailError(f"That {name} doesn't look right.", 400)
        return value
    address, host = field("email"), field("host", 253)
    old = next((a for a in accounts() if a["email"].casefold() == address.casefold()), None)
    password = str(given.get("password") or "")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", address):
        raise MailError("That doesn't look like an email address.", 400)
    if not HOST.fullmatch(host):
        raise MailError("That doesn't look like a server's name.", 400)
    port = field("port", 5) or "993"
    if not port.isdigit() or not 0 < int(port) < 65536:
        raise MailError("That doesn't look like a port.", 400)
    if not password and old and (host.lower(), int(port)) == (old["host"].lower(), old["port"]) and field("user") in ("", old["user"]):
        password = old["password"]  # the same login: only what's around it changes
    if not password or len(password) > 1000 or re.search(r"[\x00\r\n]", password):
        raise MailError("It needs the account's password.", 400)
    new = {"id": secrets.token_hex(6), "email": address, "name": field("name", 60), "host": host,
           "port": int(port), "user": field("user") or address, "password": password,
           "sender": field("sender", 80), "aliases": []}
    for alias in re.split(r"[,;\s]+", field("aliases", 4000)):
        if alias and not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+", alias):
            raise MailError(f"“{alias[:80]}” doesn't look like an email address.", 400)
        if alias and alias.casefold() != address.casefold() and alias not in new["aliases"]:
            new["aliases"].append(alias)
    smtp, smtp_port = field("smtp", 253), field("smtpPort", 5) or "465"
    if smtp:
        if not HOST.fullmatch(smtp) or not smtp_port.isdigit() or not 0 < int(smtp_port) < 65536:
            raise MailError("That doesn't look like a server for sending.", 400)
        new.update(smtp=smtp, smtpPort=int(smtp_port))
    # iCloud's login is the name before the @; its help says the whole
    # address where that doesn't work.
    tries = [address.split("@")[0], address] if host.lower() == "imap.mail.me.com" and new["user"] == address else [new["user"]]
    try:
        for user in tries:
            new["user"] = user
            try:
                log_out(log_in(new))
                break
            except MailError:
                if user == tries[-1]:
                    raise
    except (OSError, imaplib.IMAP4.error) as e:
        raise MailError(why(e, new)) from e
    with _file_lock:
        have = accounts()
        old = next((a for a in have if a["email"].casefold() == address.casefold()), None)
        if old:
            new["id"] = old["id"]
            have[have.index(old)] = new
        else:
            have.append(new)
        write_private(MAIL_FILE, json.dumps({"accounts": have}, indent=2))
    forget(new["id"])
    return account_public(new)


def disconnect(wanted):
    """Forgets an account here. Its mail is the server's, and stays there."""
    account(wanted)
    with _file_lock:
        write_private(MAIL_FILE, json.dumps({"accounts": [a for a in accounts() if a["id"] != wanted]}, indent=2))
        kept = all_pins()
        if kept.pop(wanted, None):
            write_private(PINS_FILE, json.dumps(kept))
    forget(wanted)


# ------------------------------------------------------------- the connection

class Box:
    """One account's connection, used by one request at a time."""

    def __init__(self):
        self.lock = threading.Lock()
        self.conn = None
        self.folder = self.validity = None
        self.used = 0.0
        self.refused = 0.0
        self.lists = {}  # (folder, validity, search) -> the uids, for the next page

    def drop(self):
        conn, self.conn, self.folder = self.conn, None, None
        log_out(conn)


_boxes = {}
_boxes_lock = threading.Lock()


def forget(wanted):
    """Closes an account's connection and what's kept of its messages."""
    with _boxes_lock:
        box = _boxes.pop(wanted, None)
    if box:
        with box.lock:
            box.drop()
    with _kept_lock:
        for key in [k for k in _kept if k[0] == wanted]:
            del _kept[key]


def log_in(a):
    """A connection, logged in. TLS always, its certificate checked: the
    password never goes over a plain line."""
    tls = ssl.create_default_context()
    if a["port"] in STARTTLS_PORTS:
        conn = imaplib.IMAP4(a["host"], a["port"], timeout=TIMEOUT)
    else:
        conn = imaplib.IMAP4_SSL(a["host"], a["port"], ssl_context=tls, timeout=TIMEOUT)
    try:
        if a["port"] in STARTTLS_PORTS:
            conn.starttls(tls)
        try:
            if "AUTH=PLAIN" in conn.capabilities:
                conn.authenticate("PLAIN", lambda _: f"\0{a['user']}\0{a['password']}".encode())
            else:
                conn.login(a["user"], a["password"])
        except imaplib.IMAP4.abort:
            raise
        except (imaplib.IMAP4.error, UnicodeEncodeError) as e:
            raise MailError(f"{a['host']} refused the login. Check the password: many providers want one made for apps, not your usual one.",
                            502, refused=True) from e
        # What it can do may only be said after the login.
        said = conn.capability()[1]
        conn.capabilities = tuple((said[-1] or b"").decode("ascii", "replace").upper().split())
        return conn
    except BaseException:
        log_out(conn)
        raise


def log_out(conn):
    if conn:
        try:
            conn.shutdown()  # the socket alone: a goodbye could wait for a dead server
        except (OSError, imaplib.IMAP4.error):
            pass


def why(e, a):
    """What went wrong with the server, in words."""
    if isinstance(e, ssl.SSLCertVerificationError):
        return f"{a['host']}'s certificate isn't one to trust ({e.verify_message}), so the password wasn't sent."
    if isinstance(e, ssl.SSLError):
        return f"{a['host']} doesn't speak TLS on port {a['port']}."
    if isinstance(e, socket.gaierror):
        return f"There's no server called {a['host']}."
    if isinstance(e, TimeoutError):
        return f"{a['host']} took too long to answer."
    if isinstance(e, OSError):
        return f"Can't reach {a['host']} on port {a['port']}."
    return f"{a['host']} said: {str(e)[:160]}"


def with_box(account_id, work):
    """work(box), with the account's connection up. One that went away while
    nobody used it is made again, once."""
    a = account(account_id)
    with _boxes_lock:
        box = _boxes.setdefault(account_id, Box())
    with box.lock:
        if box.conn and time.monotonic() - box.used > IDLE:
            box.drop()
        while True:
            reused = box.conn is not None
            try:
                if not reused:
                    if box.refused and time.monotonic() - box.refused < REFUSED_WAIT:
                        raise MailError(f"{a['host']} refused the login. Give it the password again, under Accounts.", 502, refused=True)
                    try:
                        box.conn = log_in(a)
                        box.refused = 0.0
                    except MailError as e:
                        box.refused = time.monotonic() if e.refused else 0.0
                        raise
                answer = work(box)
                box.used = time.monotonic()
                return answer
            except (imaplib.IMAP4.abort, OSError) as e:
                box.drop()
                if not reused:
                    raise MailError(why(e, a)) from e
            except imaplib.IMAP4.error as e:
                raise MailError(why(e, a)) from e
            except MailError:
                raise
            except BaseException:
                box.drop()  # an answer half read: the next one would be this one's rest
                raise


def quoted(text):
    """A string as IMAP writes it."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def good(answer, what):
    kind, data = answer
    if kind != "OK":
        said = data[-1] if data else b""
        raise MailError(f"The mail server couldn't {what}: {(said if isinstance(said, bytes) else b'').decode('utf-8', 'replace')[:160]}")
    return data


def choose(box, folder, validity=None):
    """Selects a folder. validity: the one the page's message numbers are
    from; if the server numbered the folder anew, they mean nothing now."""
    if not folder or len(folder) > 1000 or not folder.isascii() or not folder.isprintable():
        raise MailError("There's no such folder.", 404)
    if box.folder == folder:
        box.conn.noop()  # so it says what's new
    else:
        box.folder = None
        if box.conn.select(quoted(folder))[0] != "OK":
            raise MailError("That folder isn't there any more.", 404)
        box.folder = folder
        box.validity = ((box.conn.response("UIDVALIDITY")[1] or [None])[0] or b"0").decode()
    if validity is not None and validity != box.validity:
        raise MailError("The mail server renumbered this folder. Open it again.", 409)


# ------------------------------------------------------------- folders

def folder_name(raw):
    """A folder's name from IMAP's own UTF-7: "Entw&APw-rfe" -> "Entwürfe"."""
    def letters(m):
        if not m[1]:
            return "&"
        try:
            return base64.b64decode(m[1].replace(",", "/") + "=" * (-len(m[1]) % 4)).decode("utf-16-be")
        except ValueError:
            return m[0]
    return re.sub(r"&([A-Za-z0-9+,]*)-", letters, raw)


def folders_in(data):
    """LIST's answer as [{id, name, kind, depth}]."""
    found = []
    for line in data:
        literal = None
        if isinstance(line, tuple):  # a name sent apart, as it holds odd characters
            line, literal = line
        m = re.match(rb'\(([^)]*)\) (?:"((?:\\.|[^"\\])*)"|NIL) (.*)', line or b"", re.S)
        if not m:
            continue
        flags = {f.lower() for f in m[1].decode("ascii", "replace").split()}
        if flags & {"\\noselect", "\\nonexistent"}:
            continue
        raw = literal if literal is not None else m[3]
        if literal is None and raw.startswith(b'"'):
            raw = re.sub(rb"\\(.)", rb"\1", raw[1:-1])
        raw = raw.decode("ascii", "replace")
        between = re.sub(r"\\(.)", r"\1", (m[2] or b"").decode("ascii", "replace"))
        parts = raw.split(between) if between else [raw]
        kind = "inbox" if raw.upper() == "INBOX" else next((KINDS[f] for f in flags if f in KINDS), "")
        if len(parts) > 1 and parts[0].upper() == "INBOX":
            parts = parts[1:]  # servers that keep every folder inside the Inbox
        found.append({"id": raw, "name": "Inbox" if kind == "inbox" else folder_name(parts[-1]),
                      "path": folder_name(" / ".join(parts)), "kind": kind, "depth": len(parts) - 1})
    said = {f["kind"] for f in found}
    for f in sorted(found, key=lambda f: f["depth"]):  # "Trash" before "Old/Trash"
        guess = KIND_NAMES.get(f["name"].casefold(), "")
        if guess and not f["kind"] and guess not in said:
            f["kind"] = guess
            said.add(guess)
    return sorted(found, key=lambda f: (KIND_ORDER.index(f["kind"]), f["path"].casefold()))


def folders(account_id):
    def work(box):
        found = folders_in(good(box.conn.list(), "list the folders"))
        for f in found[:STATUS_FOLDERS]:
            kind, data = box.conn.status(quoted(f["id"]), "(UNSEEN)")
            line = data[-1] if kind == "OK" and data else b""
            count = re.search(rb"UNSEEN (\d+)\)?\s*$", line if isinstance(line, bytes) else b"")
            f["unread"] = int(count[1]) if count else 0
        return found
    return with_box(account_id, work)


# ------------------------------------------------------------- messages

def to_text(data, charset):
    for name in (charset, "utf-8", "latin-1"):
        try:
            return data.decode(name)
        except (LookupError, UnicodeError, TypeError):
            continue
    return ""


def decoded(value):
    """A header in plain words: "=?utf-8?q?Gr=C3=BCezi?=" -> "Grüezi"."""
    if value is None:
        return ""
    try:
        parts = decode_header(value)
    except (HeaderParseError, ValueError):
        parts = [(str(value), None)]
    text = "".join(to_text(data, charset) if isinstance(data, bytes) else data for data, charset in parts)
    return re.sub(r"[\s\x00-\x1f\x7f]+", " ", text).strip()


def named(line):
    """[(name, address)] of a line of addresses. Python gives up on the whole
    line when one entry is off, so then each is read alone. One that can't be
    read is (what it says, "")."""
    found = getaddresses([line])
    if found and all("@" in address for _, address in found):
        return found
    found = []
    for one in re.findall(r'(?:"(?:\\.|[^"\\])*"|[^,])+', line):
        one = one.strip()
        alone = [pair for pair in getaddresses([one]) if "@" in pair[1]]
        angled = re.fullmatch(r"([^<>]*)<\s*([^<>\s]+@[^<>\s]+)\s*>", one)
        if alone:
            found += alone
        elif angled:  # "info@x.org <info@x.org>", without the quotes it needs
            found.append((angled[1].strip(' "'), angled[2]))
        elif re.fullmatch(r"[^\s<>()\"]+@[^\s<>()\"]+(\s+[^\s<>()\"]+@[^\s<>()\"]+)+", one):
            found += [("", address) for address in one.split()]  # only spaces between them
        elif one:  # a user of the server itself ("root"), or only words
            found.append(("", one) if re.fullmatch(r"[\w.+-]+", one) else (one, ""))
    return found


def rejoined(found):
    """A name with a comma but no quotes ("Foo, Inc. <a@x.org>") reads as two
    people, the first without an address: put back together. Only for mail
    that came in: in what you type, the first may be one you haven't finished."""
    whole, before = [], []
    for name, address in found:
        if "@" not in address and (name or address):
            before.append((name, address))
            continue
        if before and name:
            name = ", ".join([n or a for n, a in before] + [name])
        else:
            whole += before
        whole.append((name, address))
        before = []
    return whole + before


def people(values):
    """[{name, email}] of From, To or Cc."""
    # A Header: letters beyond ASCII sent without saying which, read as best they can.
    values = [decoded(v) if isinstance(v, Header) else v for v in values or []]
    return [{"name": decoded(name), "email": decoded(address)} for v in values for name, address in rejoined(named(v))]


def when(value):
    """A Date header (or a server's own date) in seconds, or None. One that
    doesn't say its zone ("-0000") is UTC, as mail has it."""
    try:
        at = parsedate_to_datetime(str(value))
        return int((at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)).timestamp())
    except (TypeError, ValueError, IndexError, OverflowError, OSError):
        return None


def header_facts(head):
    return {"subject": decoded(head["Subject"]), "from": people(head.get_all("From")), "to": people(head.get_all("To")),
            "cc": people(head.get_all("Cc")), "date": when(head["Date"])}


def fetched(data):
    """FETCH's answer, a (text, [literals]) for each message: imaplib gives
    it in pieces, a new message starting with its number."""
    found = []
    for piece in data:
        text, literal = piece if isinstance(piece, tuple) else (piece, None)
        if text is None:
            continue
        if re.match(rb"\d+ \(", text) or not found:
            found.append([b"", []])
        found[-1][0] += text
        if literal is not None:
            found[-1][1].append((text, literal))
    return found


QUOTED = re.compile(rb'"(?:\\.|[^"\\])*"')


def listed(text, literals):
    """One message of a list."""
    bare = QUOTED.sub(b'""', text)  # a file's name could say anything
    uid = re.search(rb"\bUID (\d+)", bare)
    flags = re.search(rb"\bFLAGS \(([^)]*)\)", bare)
    head = next((literal for before, literal in literals if b"HEADER.FIELDS" in before), None)
    if not uid or head is None:
        return None
    flags = (flags[1] if flags else b"").lower().split()
    facts = header_facts(email.message_from_bytes(head))
    if facts["date"] is None:
        arrived = re.search(rb'INTERNALDATE "([^"]+)"', text)
        facts["date"] = when(arrived[1].decode("ascii", "replace").strip().replace("-", " ", 2)) if arrived else None
    return {"uid": uid[1].decode(), **facts, "seen": b"\\seen" in flags, "flagged": b"\\flagged" in flags,
            "answered": b"\\answered" in flags, "files": b'("attachment"' in text.lower()}


def with_them(addresses):
    """IMAP's words for: from or to any of these."""
    each = [(field, quoted(a)) for a in addresses for field in ("FROM", "TO", "CC")]
    return [*(word for pair in each[:-1] for word in ("OR", *pair)), *each[-1]]


def searching(conn, query):
    """What to look for, as IMAP's words, and the part sent apart (imaplib
    takes one): every word somewhere in the message. Beyond ASCII it has to
    be sent apart, so then it's the words together, as you typed them. Ones
    marked deleted (by a mail app that leaves them there) aren't shown."""
    if isinstance(query, tuple):  # people: their addresses
        return ["UNDELETED", *with_them(query)], None
    query = re.sub(r"[\x00-\x1f\x7f]+", " ", query).strip()[:300]
    if not query:
        return ["UNDELETED"], None
    if "X-GM-EXT-1" in conn.capabilities:  # Gmail: its own search, as on its page
        return ["UNDELETED", "X-GM-RAW"], query.encode()
    if query.isascii():
        return ["UNDELETED", *(part for word in query.split() for part in ("TEXT", quoted(word)))], None
    return ["UNDELETED", "TEXT"], query.encode()


def look(box, query):
    """The folder's message numbers, newest first."""
    conn = box.conn
    words, apart = searching(conn, query)
    if "SORT" in conn.capabilities:  # by when it arrived, moved ones too
        conn.literal = apart
        kind, data = conn.uid("SORT", "(REVERSE ARRIVAL)", "UTF-8", *words)
        if kind == "OK":
            return (data[0] or b"").decode().split()
    conn.literal = apart
    data = good(conn.uid("SEARCH", *(("CHARSET", "UTF-8") if apart else ()), *words), "search")
    return sorted((data[0] or b"").decode().split(), key=int, reverse=True)


def messages(account_id, folder, query="", after=""):
    """A page of a folder, newest first. after: the last ones the page has,
    the very last first, as some may be gone meanwhile."""
    after = [u for u in after.split(",") if UID.fullmatch(u)]

    def work(box):
        choose(box, folder)
        key = (folder, box.validity, query)
        uids = box.lists.get(key) if after else None
        if uids is None:
            uids = look(box, query)
            box.lists = {key: uids}
        start = 0
        if after:
            start = next((uids.index(u) + 1 for u in after if u in uids), None)
            if start is None:  # all gone: from the first that's older
                start = next((i for i, u in enumerate(uids) if int(u) < int(after[0])), len(uids))
        wanted = uids[start:start + PAGE]
        there = pins(account_id, folder, box.validity)
        on_top = []
        if there and not query and not after:  # the first page brings them all, however old
            on_top = [u for u in there if u in uids]
            if on_top != there:  # moved or deleted since
                keep_pins(account_id, folder, box.validity, lambda now: [u for u in now if u in uids])
        rows = {}
        if wanted:
            asked = ",".join(dict.fromkeys(wanted + on_top))
            data = good(box.conn.uid("FETCH", asked, "(UID FLAGS INTERNALDATE BODYSTRUCTURE "
                                     "BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE)])"), "read the list")
            rows = {row["uid"]: {**row, "pinned": row["uid"] in there} for row in (listed(*m) for m in fetched(data)) if row}
        return {"validity": box.validity, "total": len(uids), "messages": [rows[u] for u in wanted if u in rows],
                "pinned": [rows[u] for u in on_top if u in rows],
                "last": wanted[-1] if wanted else "", "more": bool(wanted) and start + PAGE < len(uids)}
    return with_box(account_id, work)


def find(account_id, query, most):
    """The newest messages with these words, in the Inbox, Sent and Archive."""
    return found_in(account_id, query, most)["messages"]


def between(account_id, addresses, most):
    """The newest messages from or to these addresses, and how many there are."""
    good_ones = tuple(a for a in addresses if a.isascii() and re.fullmatch(r"[^\s@\"\\]{1,100}@[^\s@\"\\]{1,150}", a))[:6]
    return found_in(account_id, good_ones, most) if good_ones else {"messages": [], "total": 0}


def found_in(account_id, query, most):
    def work(box):
        found, total = [], 0
        for f in folders_in(good(box.conn.list(), "list the folders")):
            if f["kind"] not in ("inbox", "sent", "archive"):
                continue
            choose(box, f["id"])
            every = look(box, query)
            total, uids = total + len(every), every[:most]
            if uids:
                data = good(box.conn.uid("FETCH", ",".join(uids), "(UID FLAGS INTERNALDATE BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE)])"), "read the list")
                found += [{**m, "account": account_id, "folder": f["id"], "validity": box.validity, "kind": f["kind"]} for m in (listed(*m) for m in fetched(data)) if m]
        return {"messages": found, "total": total}
    return with_box(account_id, work)


def unread(account_id, most):
    """The newest unread in the inbox, and how many there are."""
    def work(box):
        inbox = next((f["id"] for f in folders_in(good(box.conn.list(), "list the folders")) if f["kind"] == "inbox"), "INBOX")
        choose(box, inbox)
        uids = sorted((good(box.conn.uid("SEARCH", "UNSEEN"), "look for unread mail")[0] or b"").decode().split(), key=int, reverse=True)
        found = []
        if uids:
            data = good(box.conn.uid("FETCH", ",".join(uids[:most]), "(UID FLAGS INTERNALDATE BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE)])"), "read the list")
            found = [{**m, "account": account_id, "folder": inbox, "validity": box.validity} for m in (listed(*m) for m in fetched(data)) if m]
        return {"total": len(uids), "messages": found}
    return with_box(account_id, work)


NEWEST = 10  # new messages told apart; more are only counted


def arrived(account_id, known):
    """What came into the inbox since known ([validity, uid], None the first
    time, which only marks where it is): {mark, messages, more}. None when the
    login was refused: that waits for you, so nothing locks the account."""
    with _boxes_lock:
        box = _boxes.get(account_id)
    if box and box.refused:
        return None

    def work(box):
        choose(box, "INBOX")
        since = known[1] if known and known[0] == box.validity else None
        # The first time ALL, not "UID *": iCloud can't read that.
        found = good(box.conn.uid("SEARCH", *(("UID", f"{since + 1}:*") if since is not None else ("ALL",))), "look for new mail")
        # "5:*" answers with the last message even when that's number 3.
        uids = sorted(int(u) for u in (found[0] or b"").split() if since is None or int(u) > since)
        mark = [box.validity, max([since or 0, *uids])]
        if since is None or not uids:
            return {"mark": mark, "messages": [], "more": 0}
        data = good(box.conn.uid("FETCH", ",".join(map(str, uids[-NEWEST:])), "(UID FLAGS INTERNALDATE BODY.PEEK[HEADER.FIELDS (SUBJECT FROM TO CC DATE)])"), "read the new mail")
        return {"mark": mark, "messages": [m for m in (listed(*m) for m in fetched(data)) if m], "more": len(uids[:-NEWEST])}
    return with_box(account_id, work)


_kept = OrderedDict()  # (account, folder, validity, uid) -> the message as it came
_kept_lock = threading.Lock()


def raw_message(account_id, folder, validity, uid):
    if not UID.fullmatch(uid):
        raise MailError("There's no such message.", 404)
    key = (account_id, folder, validity, uid)
    with _kept_lock:
        if key in _kept:
            _kept.move_to_end(key)
            return _kept[key]

    def work(box):
        choose(box, folder, validity)
        size = re.search(rb"RFC822\.SIZE (\d+)", b"".join(t for t, _ in fetched(good(box.conn.uid("FETCH", uid, "(RFC822.SIZE)"), "find it"))))
        if not size:
            raise MailError("That message isn't there any more.", 404)
        if int(size[1]) > BIGGEST:
            raise MailError(f"That message is {int(size[1]) // 1048576} MB, too big to open here.", 413)
        whole = [literal for _, literals in fetched(good(box.conn.uid("FETCH", uid, "(BODY.PEEK[])"), "read it")) for _, literal in literals]
        if not whole:
            raise MailError("That message isn't there any more.", 404)
        return whole[0]
    raw = with_box(account_id, work)
    with _kept_lock:
        _kept[key] = raw
        while len(_kept) > 1 and sum(map(len, _kept.values())) > KEPT_BYTES:
            _kept.popitem(last=False)
    return raw


def numbers(uids):
    """Message numbers from the page, as IMAP takes them."""
    if not isinstance(uids, list) or not uids or len(uids) > 500 or not all(isinstance(u, str) and UID.fullmatch(u) for u in uids):
        raise MailError("There's no such message.", 400)
    return ",".join(uids)


MARKS = {"seen": "\\Seen", "star": "\\Flagged"}  # the server's own, so every mail app shows them


def mark(account_id, folder, validity, uids, what, on):
    uids = numbers(uids)

    def work(box):
        choose(box, folder, validity)
        good(box.conn.uid("STORE", uids, "+FLAGS.SILENT" if on else "-FLAGS.SILENT", f"({MARKS[what]})"), "change it")
    with_box(account_id, work)


# Mail servers have no pins, so these are adlerOS's own: message numbers by
# account and folder, the last pinned first. One belongs to its folder, so a
# message that's moved isn't pinned any more.

def all_pins():
    try:
        got = json.loads(PINS_FILE.read_text())
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def pins(account_id, folder, validity):
    """The numbers pinned in a folder; none once the server renumbered it."""
    kept = (all_pins().get(account_id) or {}).get(folder) or {}
    return list(kept.get("uids") or []) if kept.get("validity") == validity else []


def keep_pins(account_id, folder, validity, change):
    with _file_lock:
        now = change(pins(account_id, folder, validity))
        kept = all_pins()
        kept.setdefault(account_id, {})[folder] = {"validity": validity, "uids": now}
        if not now:
            del kept[account_id][folder]
        write_private(PINS_FILE, json.dumps(kept))


def pin(account_id, folder, validity, uids, on):
    numbers(uids)

    def change(now):
        rest = [u for u in now if u not in uids]
        if on and len(rest) + len(uids) > MOST_PINS:
            raise MailError(f"That's {MOST_PINS} pinned here already. Unpin one first.", 400)
        return [*uids, *rest] if on else rest

    def work(box):
        choose(box, folder, validity)
        keep_pins(account_id, folder, validity, change)
    with_box(account_id, work)


def take_out(box, uids):
    """Removes messages from the folder for good: these, and never others
    that another mail app only marked deleted."""
    good(box.conn.uid("STORE", uids, "+FLAGS.SILENT", "(\\Deleted)"), "delete it")
    if "UIDPLUS" in box.conn.capabilities:
        good(box.conn.uid("EXPUNGE", uids), "delete it")
        return
    marked = good(box.conn.uid("SEARCH", "DELETED"), "delete it")
    if set((marked[0] or b"").decode().split()) <= set(uids.split(",")):
        good(box.conn.expunge(), "delete it")
    # Else they stay marked, which hides them here, until their app clears them.


def put(box, uids, to):
    """Moves messages from the open folder to another."""
    if "MOVE" in box.conn.capabilities:
        good(box.conn.uid("MOVE", uids, quoted(to)), "move it")
    else:
        good(box.conn.uid("COPY", uids, quoted(to)), "move it")
        take_out(box, uids)
    box.lists = {}


def move(account_id, folder, validity, uids, to):
    uids = numbers(uids)

    def work(box):
        if to == folder or to not in [f["id"] for f in folders_in(good(box.conn.list(), "list the folders"))]:
            raise MailError("It can't be moved there.", 400)
        choose(box, folder, validity)
        put(box, uids, to)
    with_box(account_id, work)


def delete(account_id, folder, validity, uids, forever):
    """To Trash. forever: from Trash itself (or an account without one),
    gone, and only when the page asked for just that."""
    uids = numbers(uids)

    def work(box):
        trash = next((f["id"] for f in folders_in(good(box.conn.list(), "list the folders")) if f["kind"] == "trash"), None)
        if forever is not (trash in (None, folder)):
            raise MailError("The folders changed meanwhile. Open the folder again.", 409)
        choose(box, folder, validity)
        if forever:
            take_out(box, uids)
            box.lists = {}
        else:
            put(box, uids, trash)
    with_box(account_id, work)
