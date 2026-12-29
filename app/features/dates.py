"""Dates written in a text (a mail, a paper), in English or German: when it
is, the hours next to it, and what the words before it say it's for. Only
ever a suggestion: you see it before anything is made of it."""
import datetime as dt
import re

MONTHS = {name: n for n, names in enumerate((
    "january jan januar jänner", "february feb februar", "march mar märz maerz mrz", "april apr", "may mai", "june jun juni", "july jul juli",
    "august aug", "september sep sept", "october oct oktober okt", "november nov", "december dec dezember dez"), 1) for name in names.split()}
_NAME = "|".join(sorted(MONTHS, key=len, reverse=True))
_WRITTEN = re.compile(
    r"\b(?P<y1>20\d\d)-(?P<m1>\d\d)-(?P<d1>\d\d)(?!\d)"
    r"|(?<![\d.,/])(?P<d2>\d{1,2})\.\s?(?P<m2>\d{1,2})\.\s?(?P<y2>20\d\d|\d\d(?![\d:.]))?(?!\d)"
    r"|(?<![\d.,/])(?P<d3>\d{1,2})/(?P<m3>\d{1,2})/(?P<y3>20\d\d|\d\d)\b"
    rf"|\b(?P<d4>\d{{1,2}})(?:st|nd|rd|th|\.)?\s+(?:of\s+)?(?P<n4>{_NAME})\b\.?,?(?:\s+(?P<y4>20\d\d)\b)?"
    rf"|\b(?P<n5>{_NAME})\.?\s+(?P<d5>\d{{1,2}})(?:st|nd|rd|th)?\b(?![:.]\d)(?:,?\s+(?P<y5>20\d\d)\b)?", re.I)
_CLOCK = r"(\d{1,2})(?:[:.h](\d\d))?\s*(am|pm|a\.m\.|p\.m\.|uhr|h\b)?"
_HOURS = re.compile(rf"^[\s,;:(|]*(?:at|from|um|von|ab|@|-|–)?\s*{_CLOCK}(?:\s*(?:-|–|to|until|bis)\s*{_CLOCK})?", re.I)
# What the words before a date say about it, the first that fits.
CUES = (
    ("pay", r"pay(?:ment|able)?\b[^\n]{0,30}\b(?:by|before|until|due)|due\s*(?:date|on|by)?|zahlbar|zahlungsfrist|fällig|zu zahlen|überweisen"),
    ("cancel", r"cancel\w*|notice|kündbar|kündig\w*|widerruf\w*"),
    ("expires", r"expir\w*|valid (?:until|through|to)|ends? on|renew\w*|gültig bis|läuft ab|ablauf\w*|gültigkeit"),
    ("reply", r"deadline|no later than|respond|reply|submit\w*|hand in|by the|spätestens|einreich\w*|frist\b|bis (?:zum|spätestens)"))
_CUES = [(kind, re.compile(rf"\b(?:{words})", re.I)) for kind, words in CUES]


def day_of(m, base):
    """The day a match says; one without a year is the next such day from
    base (a few weeks back counts as past)."""
    n = next(i for i in range(1, 6) if m[f"d{i}"])
    if n > 3 and m[f"n{n}"] in ("may", "march", "mar") and not m[f"y{n}"]:
        return None  # the verbs
    day = int(m[f"d{n}"])
    month = MONTHS[m[f"n{n}"].lower()] if n > 3 else int(m[f"m{n}"])
    if n == 3 and month > 12 >= day:
        day, month = month, day  # the American way round
    year = m[f"y{n}"]
    try:
        if year:
            return dt.date(int(year) + (2000 if len(year) == 2 else 0), month, day)
        found = dt.date(base.year, month, day)
        return found if found >= base - dt.timedelta(days=30) else dt.date(base.year + 1, month, day)
    except ValueError:
        return None


def clock(hour, minute, half):
    """(hour, minute), or None: a bare number isn't a time."""
    if hour is None or (minute is None and not half):
        return None
    hour, half = int(hour), (half or "").lower().replace(".", "")
    if half in ("am", "pm"):
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if half == "pm" else 0)
    return (hour, int(minute or 0)) if hour < 24 and int(minute or 0) < 60 else None


def find_dates(text, base):
    """[{day, from, to, kind, words}] in the order they're written."""
    found = []
    for m in _WRITTEN.finditer(text):
        day = day_of(m, base)
        if not day or not dt.date(2000, 1, 1) <= day <= base + dt.timedelta(days=20 * 366):
            continue
        hours = _HOURS.match(text[m.end():m.end() + 60])
        start = clock(*hours.groups()[:3]) if hours else None
        end = clock(*hours.groups()[3:]) if start else None
        before = re.split(r"[.!?]\s+(?=[A-ZÄÖÜ])", text[max(0, m.start() - 70):m.start()])[-1]
        kind = max(((max(c.start() for c in cue.finditer(before)), k) for k, cue in _CUES if cue.search(before)), default=(0, ""))[1]
        found.append({"day": day, "from": start, "to": end if end and end > start else None, "kind": kind,
                      "words": " ".join(text[max(0, m.start() - 60):m.end() + 30].split())})
    return found
