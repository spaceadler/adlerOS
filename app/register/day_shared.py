"""What the day's apps (calendar, tasks, mail, contacts, phone, clock, home,
journal) share: words, and moments in your time zone."""
import datetime as dt

from features.links import load

LONGEST = 500  # letters of a title, as a link takes them


def has(words, *texts):
    """Every word is somewhere in these."""
    all_of_it = "\n".join(str(t or "") for t in texts).casefold()
    return all(w in all_of_it for w in words.casefold().split())


def line(text, most=200):
    """Text as one line that's not too long."""
    return " ".join(str(text or "").split())[:most]


def moment(text, viewer):
    """An app's time; one without a zone is meant in yours."""
    at = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return at.astimezone(viewer) if at.tzinfo else at.replace(tzinfo=viewer)


def said(at, viewer):
    """Seconds as a thing's start: your day, the time and the zone."""
    return dt.datetime.fromtimestamp(at, viewer).isoformat(timespec="seconds")


def midnight(day, viewer):
    return dt.datetime.combine(day, dt.time(), viewer)


def good(make, rows):
    """A thing of each row, without the ones that are broken."""
    for row in rows:
        try:
            one = make(row)
        except (LookupError, ValueError, TypeError, AttributeError, OverflowError):
            continue
        if one:
            yield one


def from_mail(kind):
    """The keys of what was made from a mail or is linked to one: it may hold
    the mail's words."""
    ends = [(x["a"], x["b"]) for x in load()]
    return {a["key"] for pair in ends for a, b in (pair, pair[::-1]) if a["kind"] == kind and b["kind"] == "mail"}
