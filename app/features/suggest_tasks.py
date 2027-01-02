"""Suggestions about tasks, events and papers: one that's due with no time for
it, an event with nothing linked where others of its name have something, and a
paper that wants something by a day.

A task that keeps being moved isn't here: nobody keeps the days it was due
before, neither Vikunja nor the register."""
import datetime as dt

from features.links import links_of, load
from features.plans import ROLE, todo
from features.suggest_facts import DAY, ahead, listed, quoted, said_day
from features.suggest_kinds import Away, Suggestion, kind

SOON, LEAST, FROM, TO = 3, 60, 8, 22   # days until it's due, minutes, and the hours of a day, as in plan.js
WEEK, PAPERS, NEW = 7, 30, 120         # days: an event's, a paper's, and how long ago one came
PREPARED = ("note", "document", "file", "task")


def free_hours(f, days):
    """[(from, to)] between the events of the next days, an hour or more, in the
    hours of a day."""
    taken = sorted(m for m in (f.moments(t) for t in f.between("calendar", f.today, f.today + days * DAY)) if m)
    out = []
    for n in range(days + 1):
        day = f.today + n * DAY
        start, end = (dt.datetime.combine(day, dt.time(h), f.viewer) for h in (FROM, TO))
        quarter = f.now.replace(second=0, microsecond=0) + dt.timedelta(minutes=-f.now.minute % 15)
        at = max(start, quarter)
        for a, z in [*taken, (end, end)]:
            if min(a, end) - at >= dt.timedelta(minutes=LEAST):
                out.append((at, min(a, end)))
            at = max(at, z)
            if at >= end:
                break
    return out


@kind("task-plan", name="A task without a time", about="Due within three days, with no time for it in your calendar, and when you're free before that", reads=("tasks", "calendar"), app="tasks", thing="task", useful=3)
def task_plan(f):
    things = {t.key: t for t in f.between("tasks", f.today, f.today + SOON * DAY)}
    if not things:
        return []
    free = free_hours(f, SOON)
    try:
        open_ = todo((f.today + (SOON + 2) * DAY).isoformat(), str(f.viewer))["tasks"]
    except (LookupError, OSError, ValueError) as e:
        raise Away("calendar: didn't answer") from e
    out = []
    for x in open_:
        t = things.get(str(x["id"]))
        if not t or x.get("planned") and dt.datetime.fromisoformat(x["planned"]) > f.now.replace(tzinfo=None if len(x["planned"]) <= 19 else f.viewer):
            continue
        day, clock = f.day(t.start), f.moments(t)
        until = clock[0] if clock else dt.datetime.combine(day + DAY, dt.time(), f.viewer)
        gaps = [(a, min(z, until)) for a, z in free if min(z, until) - a >= dt.timedelta(minutes=LEAST)][:2]
        if gaps:
            out.append(Suggestion(t.key, t.title, f"It's due {ahead((day - f.today).days)}{f' at {clock[0]:%H:%M}' if clock else ''} and has no time in your calendar. You're free {listed([f'{ahead((a.date() - f.today).days)} from {a:%H:%M} to {z:%H:%M}' for a, z in gaps])}.",
                                  "Plan it", "plan", {"id": t.key, "title": t.title}, (t,), by=day.isoformat()))
    return out


@kind("event-prep", name="An event nothing is prepared for", about="In the week before one, when others of the same name have notes, papers or tasks and this one has none", reads=("calendar", "tasks", "luna", "documents", "files"), app="calendar", thing="event")
def event_prep(f):
    had, here = {}, set()
    for x in load():
        for a, b in ("ab", "ba"):
            if x[a]["kind"] == "event" and x[b]["kind"] in PREPARED and x.get("role") != ROLE:
                had.setdefault(" ".join(x[a]["title"].casefold().split()), set()).add(x[a]["key"])
                here.add(x[a]["key"])
    out = []
    for e in f.between("calendar", f.today + DAY, f.today + WEEK * DAY) if had else ():
        others = had.get(" ".join(e.title.casefold().split()), set()) - {e.key}
        if e.outside or e.key in here or len(others) < 2 or f.day(e.start) <= f.today or any(s.key == e.key for s in out):
            continue
        out.append(Suggestion(e.key, e.title, f"It's {ahead((f.day(e.start) - f.today).days)}, on {said_day(f.day(e.start), f.today)}, and nothing is linked to it. {len(others)} others of that name have notes, papers or tasks.", "Link something", "links", about=(e,), by=e.start[:10]))
    return out


@kind("paper-due", name="A paper that wants something", about="A document with a day to pay, cancel or answer by, and no task", reads=("documents", "tasks"), app="documents", thing="document", useful=3, good=5, every=12)
def paper_due(f):
    out = []
    for h in f.lately("documents", (f.now - NEW * DAY).timestamp()):
        t = h.thing
        if h.event != "deadline" or not t or not f.today <= f.day(t.start) <= f.today + PAPERS * DAY or any(x["kind"] == "task" for x in links_of("document", t.key)):
            continue
        day = f.day(t.start)
        out.append(Suggestion(t.key, t.title, f"{t.about} {said_day(day, f.today)}, it says, and no task is linked to it.", "Make a task", "task", {"title": t.title, "due": day.isoformat()}, (t,), by=day.isoformat()))
    return out
