"""Getting ready for an event: what you already have about it, by the words
of its name. The notes, the files (slides, sheets) and the tasks about it,
and the voice memo from last time: one recorded while it was on, or named
after it. Nothing is read but names and times, and nothing is kept."""
import datetime as dt
import re
from pathlib import Path

import ical
from features.caldav import calendar_state
from features.files import file_kind, locate
from features.journal import journal_folder
from features.notes import vault_list, vault_walk
from features.search import search_key, searched
from features.tasks import tasks_read

MOST = 5  # of each
MEMOS = "/user/Voice Memos"
LATE = dt.timedelta(minutes=20)  # a memo said on the way out is still about it
# Say what kind of event it is, not what it's about.
KIND = set("""lecture lectures lab labs tutorial exam exams midterm final quiz class course seminar meeting call session appointment review workshop office hours
    vorlesung übung übungen praktikum prüfung klausur termin besprechung sitzung kurs stunde
    the and for with from about due day week part online room group der die das und mit für von zum zur im am at in on of to a an my""".split())
PAPERS = (".pdf", ".ppt", ".pptx", ".odp", ".key", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".ods", ".typ", ".tex", ".txt", ".ipynb", ".html")


def words_in(text):
    return re.findall(r"\w+", search_key(text))


def about(title):
    """The words of its name that say what it's about."""
    words = [w for w in words_in(title) if len(w) > 1 or w.isdigit()]
    return [w for w in words if w not in KIND and not w.isdigit()][:6]


def named(words, path):
    """Every word is one in this path's names (the start of one, for the
    long ones: "network" is in "Networks"), or their first letters are:
    Computer Organization and Architecture is COA."""
    there = words_in(path)
    if len(words) > 2 and "".join(w[0] for w in words) in there:
        return True
    return all(any(t == w or (len(w) > 3 and t.startswith(w)) for t in there) for w in words)


def notes(words):
    found, journal = [], journal_folder()
    for vault in vault_list():
        top = locate(vault)[1]
        for rel, real in vault_walk(top)[1] if top else []:
            if rel.lower().endswith(".md") and not (journal and f"{vault}/{rel}".startswith(f"{journal}/")) and named(words, rel[:-3]):
                try:
                    found.append((not named(words, real.stem), -real.stat().st_mtime, f"{vault}/{rel}"))
                except OSError:
                    continue
    return [{"path": path, "at": -at} for _, at, path in sorted(found)[:MOST]]


def files(words):
    """The newest papers named so, or in a folder that is."""
    some, found = (max(words, key=len), "".join(w[0] for w in words)), []
    for path in searched():
        low = path.lower()
        if not any(w in low for w in some) or not low.endswith(PAPERS) or path.startswith(f"{MEMOS}/") or not named(words, path.split("/", 2)[-1]):
            continue
        real = locate(path)[1]
        try:
            found.append((-real.stat().st_mtime, path))
        except (OSError, AttributeError):  # gone since the index was made
            continue
        if len(found) >= 1000:
            break
    return [{"path": path, "at": -at, "kind": file_kind(Path(path), False)} for at, path in sorted(found)[:MOST]]


def tasks(words):
    found = {}
    try:
        for w in {max(words, key=len), "".join(w[0] for w in words) if len(words) > 2 else ""} - {""}:
            found.update({t["id"]: t for t in tasks_read("search", {"q": [w]})["tasks"] if not t["done"] and named(words, t["title"])})
    except LookupError:
        return []
    return sorted(found.values(), key=lambda t: t["due"] or "9")[:MOST]


def earlier(uid, before, viewer):
    """[(start, end)] of the times it was on, in the 60 days before."""
    out = []
    for item in (i for _, have in calendar_state()[1].values() for i in have):
        evs = [e for e in item["events"] if e["uid"] == uid]
        for o in ical.expand(evs, before.date() - dt.timedelta(days=60), before.date(), viewer) if evs else []:
            if not o["allDay"]:
                start, end = (dt.datetime.fromisoformat(o[k]) for k in ("start", "end"))
                out.append(tuple(t if t.tzinfo else t.replace(tzinfo=viewer) for t in (start, end)))
    return [t for t in out if t[0] < before]


def memo(words, uid, before, viewer):
    """The last voice memo about it. A memo's time is when it ended."""
    top = locate(MEMOS)[1]
    if not top or not top.is_dir():
        return None
    times, found = earlier(uid, before, viewer) if uid else [], []
    for f in top.iterdir():
        if f.name.startswith(".") or file_kind(f, False) not in ("audio", "video"):
            continue
        at = dt.datetime.fromtimestamp(f.stat().st_mtime, viewer)
        if any(start <= at <= end + LATE for start, end in times) or (words and named(words, f.stem)):
            found.append((at, f.name))
    return {"path": f"{MEMOS}/{max(found)[1]}", "at": max(found)[0].timestamp()} if found else None


def ready(title, uid, start, zone):
    viewer = ical.named_zone(zone) or dt.timezone.utc
    before = dt.datetime.fromisoformat(start)
    before = before if before.tzinfo else before.replace(tzinfo=viewer)
    words = about(title)
    return {"words": words, "notes": notes(words) if words else [], "files": files(words) if words else [],
            "tasks": tasks(words) if words else [], "memo": memo(words, uid, before, viewer)}
