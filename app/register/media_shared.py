"""What the apps you look at, listen to and read share (gallery, music,
podcasts, books, videos, iptv, news, voice_memos): words, moments in your time
zone, what played here, and several new things told as one."""
import datetime as dt
import time
from collections import defaultdict

from features.time_spent import played

LONGEST, KEY = 500, 1000  # letters of a title and of a key, as a link takes them
HOUR = 3600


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


def moment(text):
    """Another app's time, in seconds. One without a zone is UTC, as they keep it."""
    at = dt.datetime.fromisoformat(text)
    return (at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)).timestamp()


def said(at, viewer):
    """Seconds as a thing's start: your day, the time and the zone. "" for never."""
    return dt.datetime.fromtimestamp(at, viewer).isoformat(timespec="seconds") if at else ""


def midnight(day, viewer, more=0):
    """When a day ("2027-01-02") begins, or the one so many days after it."""
    return dt.datetime.combine(dt.date.fromisoformat(day) + dt.timedelta(days=more), dt.time(), viewer).timestamp()


def good(make, rows):
    """A thing of each row, without the ones that are broken."""
    for row in rows:
        try:
            one = make(row)
        except (LookupError, ValueError, TypeError, AttributeError, OverflowError, OSError):
            continue
        if one:
            yield one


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
