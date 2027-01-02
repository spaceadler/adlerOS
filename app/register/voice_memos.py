"""Voice Memos in the register: each recording by its file, and when it was
made. Only names and times, never what's said in it."""
import time

from features.memos import memos
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, keyed, line, matching, said


def every(viewer, first="0000", last="9999"):
    """[(when, the memo)], the newest first."""
    return list(good(lambda m: (m["at"], Thing("memo", keyed(m["path"]), line(m["name"], LONGEST), start=said(m["at"], viewer))), reversed(memos(first, last, viewer))))


def find(words, viewer):
    return matching(words, [t for _, t in every(viewer)])


def get(kind, key, viewer):
    return next((t for _, t in every(viewer) if t.key == key), None)


def between(first, last, viewer):
    return [t for _, t in every(viewer, first, last)]


def lately(since, viewer):
    now = time.time()
    return [Happened(f"voice-memos-recorded-{t.key}", "recorded", at, t, f"A voice memo: {t.title}") for at, t in reversed(every(viewer)) if since < at <= now]


register(App("voice-memos", ("memo",), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"recorded": "A voice memo was recorded"}))
