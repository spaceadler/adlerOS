"""What a mail can become: its words for a task's or an event's notes, and
when it's about, from its invitation or a date written in it. And one of its
files into Documents. The mail itself stays as it is."""
import datetime as dt
import re

import ical
from features.dates import find_dates
from features.documents import documents_status, paperless_post_file
from features.files import good_name, unique_name
from features.local_media import DOCUMENT_SUFFIXES, media_root
from features.mail import MailError, header_facts

NOTES = 4000  # of its words


def shown(moment):
    return moment.isoformat()


def invitation(message, viewer):
    """The event of its invitation (a .ics), or None."""
    for _, part in message.files(inside=True):
        if part.get_content_type() != "text/calendar" and not (part.get_filename() or "").lower().endswith(".ics"):
            continue
        try:
            calendars = [c for c in ical.parse(message.content(part).decode("utf-8", "replace")) if c["name"] == "VCALENDAR"]
            found = [e for c in calendars for e in ical.events(c) if e["status"] != "CANCELLED"]
        except (ValueError, KeyError, IndexError, TypeError):
            continue  # not one that can be read: the words, then
        if found:
            e = found[0]
            start, end = e["start"], e["start"] + e["span"]
            if not e["allDay"]:
                start, end = ((t if t.tzinfo else t.replace(tzinfo=e["zone"] or viewer)) for t in (start, end))
            return {"title": e["title"], "location": e["location"], "notes": e["description"][:NOTES], "allDay": e["allDay"],
                    "start": shown(start), "end": shown(end), "from": "invitation"}
    return None


def written(message, words, viewer):
    """When it's about, by the first date still ahead in its words."""
    sent = header_facts(message.mail)["date"]
    base = (dt.datetime.fromtimestamp(sent, viewer) if sent else dt.datetime.now(viewer)).date()
    today = dt.datetime.now(viewer).date()
    ahead = [d for d in find_dates(words, base) if d["day"] >= today]
    found = next((d for d in ahead if d["from"]), ahead[0] if ahead else None)  # one with an hour says more
    if not found:
        return None
    if not found["from"]:
        return {"allDay": True, "start": shown(found["day"]), "end": shown(found["day"] + dt.timedelta(days=1)), "from": "text", "words": found["words"]}
    start = dt.datetime.combine(found["day"], dt.time(*found["from"]), viewer)
    end = dt.datetime.combine(found["day"], dt.time(*found["to"]), viewer) if found["to"] else start + dt.timedelta(hours=1)
    return {"allDay": False, "start": shown(start), "end": shown(end), "from": "text", "words": found["words"]}


def mail_about(message, viewer):
    words = message.quote()
    # An answer's own words, not the message it answers.
    own = re.split(r"\n(?:>|On .{5,200} wrote:|Am .{5,200} schrieb|-{3,} ?Original)", words)[0].strip()
    facts = header_facts(message.mail)
    who = facts["from"][0] if facts["from"] else {}
    return {"subject": facts["subject"] or "", "from": who.get("name") or who.get("email") or "", "text": own[:NOTES],
            "when": invitation(message, viewer) or written(message, f"{facts['subject'] or ''}\n{own}", viewer)}


def file_to_documents(message, n):
    """Its file n, for Paperless to read; without Paperless into your
    Documents folder. (status, answer)"""
    part = next((p for i, p in message.files() if str(i) == str(n)), None)
    if part is None:
        raise MailError("There's no such file in it.", 404)
    name = message.file_name(int(n), part).replace("/", " ").replace("\\", " ").strip()[-200:]
    if not good_name(name):
        name = "From a mail"
    if documents_status().get("ok"):
        return paperless_post_file(name, message.content(part))
    if "." + name.rsplit(".", 1)[-1].lower() not in DOCUMENT_SUFFIXES:
        raise MailError("Documents doesn't take that kind of file.", 400)
    virtual, top = media_root("DOCUMENTS_DIR", "Documents")
    if not top:
        raise MailError(f"There's no {virtual.removeprefix('/user/')} folder in your storage to put it in.", 409)
    target = unique_name(top, name)
    with open(target, "xb") as f:
        f.write(message.content(part))
    return 200, {"ok": True, "local": True, "name": target.name}
