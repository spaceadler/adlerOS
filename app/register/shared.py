"""What the files here share: words, keys, moments in your time zone, several
new things told as one, and which of your files may be named."""
import datetime as dt
import time
from collections import defaultdict

from features.files import WRITABLE, locate, place_path
from features.journal import journal_folder
from features.links import load
from features.notes import locked_away
from features.time_spent import played
from mcp.shared import SECRET

LONGEST, KEY = 500, 1000  # letters of a title and of a key, as a link takes them
HOUR = 3600


# ------------------------------------------------------- words and moments

def has(words, *texts):
    """Every word is somewhere in these."""
    all_of_it = "\n".join(str(t or "") for t in texts).casefold()
    return all(w in all_of_it for w in words.casefold().split())


def line(text, most=200):
    """Text as one line that's not too long."""
    return " ".join(str(text or "").split())[:most]


def keyed(key):
    """A key as a link takes it."""
    if not isinstance(key, str) or not 0 < len(key) <= KEY:
        raise ValueError("no key to find it again by")
    return key


def moment(text, zone):
    """An app's time in this zone; one that doesn't say its own is meant in it."""
    at = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return at.astimezone(zone) if at.tzinfo else at.replace(tzinfo=zone)


def seconds(text):
    """The same in seconds, of an app that keeps UTC without saying so."""
    return moment(text, dt.timezone.utc).timestamp()


def said(at, viewer):
    """Seconds as a thing's start: your day, the time and the zone. "" for never."""
    return dt.datetime.fromtimestamp(at, viewer).isoformat(timespec="seconds") if at else ""


def midnight(day, viewer, more=0):
    """When a day (a date, or "2027-01-02") begins, or the one so many days after it."""
    day = dt.date.fromisoformat(day) if isinstance(day, str) else day
    return dt.datetime.combine(day + dt.timedelta(days=more), dt.time(), viewer)


# ---------------------------------------------------------------- the lists

def good(make, rows):
    """A thing of each row, without the ones that are broken."""
    for row in rows:
        try:
            one = make(row)
        except (LookupError, ValueError, TypeError, AttributeError, OverflowError, OSError):
            continue
        if one:
            yield one


def taken(kind):
    """The keys of what may hold somebody else's words because they were put
    there: what was made from a mail or is linked to one, and what an
    automation made, which can fill in a mail's or a feed's."""
    from features.automations_store import made_keys  # it loads the tools, which load this
    ends = [(x["a"], x["b"]) for x in load()]
    return {a["key"] for pair in ends for a, b in (pair, pair[::-1]) if a["kind"] == kind and b["kind"] == "mail"} | made_keys(kind)


def matching(words, things):
    """Those with every word, the ones with all of them in the title first."""
    return sorted((t for t in things if has(words, t.title, t.about)), key=lambda t: not has(words, t.title))


def within(first, last, things):
    return [t for t in things if t.start and first <= t.start[:10] <= last]


def plays(kinds, first, last, viewer):
    """[(what played in adlerOS on these days, when, as a thing's start)], the
    earliest first. On another day by the clock here (you were away): only the day."""
    out = []
    for p in played(first, last):
        if p["kind"] in kinds:
            at = said(p["at"], viewer)
            out.append((p, at if at[:10] == p["day"] else p["day"]))
    return out


def batches(rows, since, settle=0):
    """What came in together: [(its id, when it's told, the rows)], the earliest
    first, of rows [(when, whose, row)]. It's all of one clock hour, told when
    that's over (and `settle` seconds more), so its id and its number stay the
    same however often and from whenever it's asked."""
    found, now = defaultdict(list), time.time()
    for at, whose, row in rows:
        end = (int(at) // HOUR + 1) * HOUR + settle
        if since < end <= now:
            found[end, str(whose)].append(row)
    return [(f"{whose}-{end}", end, found[end, whose]) for end, whose in sorted(found)]


def reach(since, settle=0):
    """The earliest moment a batch told after `since` can have something from."""
    return max(0, int(since - settle) // HOUR * HOUR)


# --------------------------------------------------------------- your files

def opener():
    """real(path) for a list of them: the real path of a file that may be
    named, else None. They're the same as for an AI (mcp/shared.py): in the
    Desktop or User folder, nothing hidden, nothing named like a secret, and
    nothing of the journal or a locked part of one, which has its own file
    here. The journal is looked up once."""
    found, known = journal_folder(), {}
    journal = locate(found)[1] if found else None

    def real(path):
        place, at = locate(path)
        if place not in WRITABLE or not at.is_file():
            return None
        # As it's asked for and as it is: a link could lead to something else.
        parts = [p for way in (path, place_path(place, at)) for p in way.split("/") if p]
        if any(p.startswith(".") or SECRET.search(p) for p in parts) or journal and at.is_relative_to(journal) or locked_away(at.parent, known):
            return None
        return at
    return real
