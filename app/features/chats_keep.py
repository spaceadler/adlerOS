"""What a message in Chats can become: when it's about, for an event or a task,
and its photo or file saved to Gallery, Files or Documents. And who you wrote
with during a trip.

Nothing is made here by what a message says. Its words come from the page for
one question and aren't kept, and a file is fetched only from your own Synapse,
when you ask for it."""
import datetime as dt
import re

from features import chats_people, trips
from features.chats import media_name, open_media
from features.dates import find_dates
from features.documents import paperless_json
from features.keep_files import DOCUMENT_MOST, into_documents, into_gallery, plain_name, put_into, read_in

LONGEST, FILE_MOST = 5000, 300 * 1024 * 1024
TASK = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SAME_FILE = re.compile(r"duplicate[^\n]*\(#(\d{1,12})\)", re.I)


def when_in(text, at, viewer):
    """The first day still ahead that a message names, one with an hour before
    one without. "Tomorrow" is the day after it was written. at: that moment,
    in milliseconds."""
    if not isinstance(text, str):
        raise ValueError("text: the message")
    if isinstance(at, bool) or not isinstance(at, (int, float)) or not 0 < at < 4e12:
        raise ValueError("at: when it was written")
    wrote, today = dt.datetime.fromtimestamp(at / 1000, viewer).date(), dt.datetime.now(viewer).date()
    ahead = [d for d in find_dates(text[:LONGEST], wrote) if d["day"] >= today]
    found = next((d for d in ahead if d["from"]), ahead[0] if ahead else None)
    if not found:
        return None
    day = found["day"]
    if not found["from"]:
        return {"allDay": True, "start": day.isoformat(), "end": (day + dt.timedelta(days=1)).isoformat(), "words": found["words"]}
    start = dt.datetime.combine(day, dt.time(*found["from"]), viewer)
    end = dt.datetime.combine(day, dt.time(*found["to"]), viewer) if found["to"] else start + dt.timedelta(hours=1)
    return {"allDay": False, "start": start.isoformat(), "end": end.isoformat(), "words": found["words"]}


def save(media, name, where, folder="", at=0):
    """where: files (with the folder you picked), gallery or documents. at:
    when the message was sent, in milliseconds."""
    if where not in ("files", "gallery", "documents"):
        raise ValueError("where: files, gallery or documents")
    if not isinstance(media, str):
        raise ValueError("Which file?")
    sent = at / 1000 if isinstance(at, (int, float)) and not isinstance(at, bool) and 0 < at < 4e12 else dt.datetime.now().timestamp()
    with open_media(media) as source:
        kind = (source.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        name = plain_name(name if isinstance(name, str) and name.strip() else media_name(source.headers), kind)
        if where == "files":
            path = put_into(folder, name, read_in(source), FILE_MOST)
            return 200, {"path": path, "name": path.rsplit("/", 1)[-1]}
        if where == "gallery":
            return 200, into_gallery(name, kind, source, sent, FILE_MOST)
        data = b""
        for piece in read_in(source):
            data += piece
            if len(data) > DOCUMENT_MOST:
                raise ValueError(f"That's too big for Documents: up to {DOCUMENT_MOST >> 20} MB.")
    return into_documents(name, data)


def document_of(task):
    """What became of a file Paperless got: reading, done (its id), there
    already (the one it's the same as), or failed."""
    if not isinstance(task, str) or not TASK.fullmatch(task):
        raise ValueError("Which file?")
    got = paperless_json("tasks/", {"task_id": task})
    rows = got.get("results") if isinstance(got, dict) else got
    row = next((r for r in rows or [] if isinstance(r, dict)), None)
    state = str((row or {}).get("status") or "").upper()
    if not row or state not in ("SUCCESS", "FAILURE", "REVOKED"):
        return {"state": "reading"}
    same = SAME_FILE.search(str(row.get("result") or ""))
    number = str(row.get("related_document") or "") if state == "SUCCESS" else same[1] if same else ""
    if not number.isdigit():
        return {"state": "failed"}
    about = paperless_json(f"documents/{number}/", {"fields": "id,title"})
    return {"state": "done" if state == "SUCCESS" else "there", "id": int(number), "title": str(about.get("title") or "")[:200]}


def during(trip_id, viewer):
    """Who you wrote with on a trip's days, up to today."""
    trip = next((t for t in trips.load()["trips"] if t["id"] == trip_id), None)
    if not trip:
        raise LookupError("There's no such trip.")
    last = min(trip["to"], dt.datetime.now(viewer).date().isoformat())
    if trip["from"] > last:
        return {"items": [], "total": 0}
    return chats_people.days(trip["from"], last, most=trips.LONGEST)
