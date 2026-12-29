"""The dates a paper sets you: pay by, valid until, cancel before, answer by.
Read from the text Paperless made of it, and only the ones still to come."""
import datetime as dt

from features.dates import find_dates
from features.documents import paperless_json

FIRST = {"pay": "Pay by", "cancel": "Cancel before", "expires": "Valid until", "reply": "Answer by"}
MOST = 3


def deadlines(doc, today):
    """[{day, kind, says, words}], the nearest first, each day once."""
    try:
        base = dt.date.fromisoformat(str(doc.get("created") or doc.get("added") or "")[:10])
    except ValueError:
        base = today
    found = {}
    for d in find_dates(str(doc.get("content") or "")[:200_000], base):
        if d["kind"] and d["day"] >= today:
            found.setdefault(d["day"], {"day": d["day"].isoformat(), "kind": d["kind"], "says": FIRST[d["kind"]], "words": d["words"]})
    return [found[day] for day in sorted(found)][:MOST]


def document_deadlines(did, today):
    return deadlines(paperless_json(f"documents/{did}/"), today)


def newest(n):
    """The last ones added, with their text."""
    return paperless_json("documents/", {"ordering": "-added", "page_size": n, "fields": "id,title,created,added,content"}).get("results") or []
