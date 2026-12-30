"""The voice memos of some days: the sound files in the folder Voice Memos,
by when each was recorded (a file's own time). Only names and times."""
import datetime as dt
from collections import Counter, defaultdict

from features.files import locate
from features.ready import MEMOS

SOUNDS = (".m4a", ".mp3", ".ogg", ".oga", ".opus", ".webm", ".wav", ".flac", ".aac")


def memos(first, last, viewer):
    """[{path, name, at, day}], the earliest first."""
    top, found = locate(MEMOS)[1], []
    for f in top.rglob("*") if top and top.is_dir() else []:
        rel = f.relative_to(top)
        if f.suffix.lower() not in SOUNDS or any(p.startswith(".") for p in rel.parts):
            continue
        try:
            at = dt.datetime.fromtimestamp(f.stat().st_mtime, viewer)
        except OSError:  # gone since
            continue
        if first <= at.date().isoformat() <= last and f.is_file():
            found.append({"path": f"{MEMOS}/{rel.as_posix()}", "name": f.stem, "at": at.timestamp(), "day": at.date().isoformat(), "hour": at.hour})
    return sorted(found, key=lambda m: m["at"])


def days(first, last, viewer):
    found = memos(first, last, viewer)
    return {"items": found[-20:], "total": len(found)}


def year(first, last, viewer):
    found = memos(first, last, viewer)
    if not found:
        return None
    on, by_month = Counter(m["day"] for m in found), defaultdict(list)
    for m in found:
        by_month[int(m["day"][5:7])].append(m)
    late = max((m for m in found if m["hour"] < 5), key=lambda m: m["hour"], default=None)
    return {"total": len(found), "months": [len(by_month[m]) for m in range(1, 13)], "busiest": list(on.most_common(1)[0]), "first": found[0], "last": found[-1], "late": late,
            "eras": {m: {"total": len(x), "some": [i["name"] for i in x[-3:]]} for m, x in by_month.items() if x}}
