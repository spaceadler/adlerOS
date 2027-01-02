"""What several tools need: your time zone, days and times as an AI writes
them, the words of a page, and which files a key may see."""
import datetime as dt
import re
from html.parser import HTMLParser

from features.alerts import now, zone
from features.files import WRITABLE, good_name, locate, place_path
from features.journal import journal_folder
from features.notes import locked_away
from mcp.ask import Failed

LONG = 60_000  # characters of one text, at most
SECRET = re.compile(r"(^|[._-])env([._-]|$)|\.(pem|key|kdbx|p12|pfx|gpg|asc)$|^id_(rsa|ed25519|ecdsa)|password|passwort|secret|credential|token", re.I)

# Files that other programs, an AI of yours on this machine say, take as orders.
ORDERS = re.compile(r"(claude|claude\.local|agents?|gemini|copilot-instructions|skill|conventions)\.(md|txt)", re.I)


def tz():
    return str(zone())


def day(value=None, plus=0):
    """A day as YYYY-MM-DD; none given: today, or so many days on."""
    if not value:
        return (now().date() + dt.timedelta(days=plus)).isoformat()
    try:
        return dt.date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        raise Failed(f"{value!r} isn't a day: write it as 2026-12-31") from None


def moment(value):
    """A time with its zone: yours, when it doesn't say."""
    try:
        at = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise Failed(f"{value!r} isn't a time: write it as 2026-12-31T15:00") from None
    return at if at.tzinfo else at.replace(tzinfo=zone())


def near(value):
    """A time from adlerOS as yours, to the minute."""
    try:
        at = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return value
    return (at.astimezone(zone()) if at.tzinfo else at).strftime("%Y-%m-%dT%H:%M")


def short(thing, *keys):
    """Only these of it, and only what has something in it."""
    return {k: thing[k] for k in keys if thing.get(k) not in (None, "", [], {}, False)}


def cut(text):
    text = str(text or "")
    return text if len(text) <= LONG else f"{text[:LONG]}\n[… {len(text) - LONG} more characters]"


class Words(HTMLParser):
    BREAKS = {"p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in ("style", "script")
        if tag in self.BREAKS:
            self.out.append("\n")

    def handle_endtag(self, tag):
        self.hidden -= tag in ("style", "script") and self.hidden > 0

    def handle_data(self, data):
        if not self.hidden:
            self.out.append(data)


def words(html):
    reader = Words()
    reader.feed(html)
    reader.close()
    return re.sub(r"\n\s*\n\s*", "\n\n", "".join(reader.out)).strip()


def journal_place():
    found = journal_folder()
    return locate(found)[1] if found else None


def open_to(key, path, new=False):
    """A path of yours that this key may see, as adlerOS writes it: in the
    Desktop or User folder, nothing hidden or named like a secret, and
    nothing in the journal, which has its own tools, or in a locked part."""
    place, real = locate(path, must_exist=not new)
    if not real:
        raise Failed(f"there's no {path!r}. Paths start with /user/ or /desktop/")
    here = place_path(place, real)
    parts = [p for p in here.split("/") if p][1:]
    if place not in WRITABLE or any(p.startswith(".") or SECRET.search(p) for p in parts):
        raise Failed("that isn't open to an AI")
    journal = journal_place()
    if journal and real.is_relative_to(journal):
        raise Failed("the journal isn't open here")
    if locked_away(real if real.is_dir() else real.parent, {}):
        raise Failed("that's locked")
    return here


def to_write(here):
    """A path from open_to() that may be written to: a name that shows as it
    is, and no file another AI would take its orders from."""
    name = here.rsplit("/", 1)[-1]
    if not good_name(name):
        raise Failed("that name can't be used")
    if ORDERS.fullmatch(name):
        raise Failed(f"{name} tells other AIs what to do, so only you write in it")
    return here


def may_see(key, path):
    try:
        return bool(open_to(key, path))
    except Failed:
        return False
