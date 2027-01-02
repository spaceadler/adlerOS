"""Live TV in the register: what ViniPlay recorded, by its number there. A
programme of the guide has no id and is gone in a few days, a channel's is made
from its address, which changes with the playlist, and a recording that's still
to come gets another number once it's made, so those aren't here. Titles are
the guide's."""
import time

from features.viniplay import recordings
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, line, matching, said, seconds


def every(viewer):
    """[(when it ended, the recording)], the last first."""
    def one(r):
        start = seconds(r["start"])
        end = start + (r["seconds"] or 0)
        return end, Thing("recording", str(int(r["id"])), line(r["title"], LONGEST) or "A recording", start=said(start, viewer), end=said(end, viewer), about=line(r["channel"]))
    return sorted(good(one, recordings()["done"]), key=lambda r: -r[0])


def find(words, viewer):
    return matching(words, [t for _, t in every(viewer)])


def get(kind, key, viewer):
    return next((t for _, t in every(viewer) if t.key == key), None)


def between(first, last, viewer):
    return [t for _, t in every(viewer) if t.start[:10] <= last and t.end[:10] >= first]


def lately(since, viewer):
    now = time.time()
    return [Happened(f"iptv-recorded-{t.key}", "recorded", at, t, f"Recorded: {t.title}") for at, t in reversed(every(viewer)) if since < at <= now]


register(App("iptv", ("recording",), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"recorded": "A recording is done"}))
