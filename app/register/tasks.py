"""Tasks in the register, from Vikunja or the ones kept here. A task is on the
day it's due, and one that's done on the day it was. One made from a mail may
hold the mail's words, so it's marked."""
import datetime as dt

from features.tasks import tasks_by_id, tasks_connected, tasks_done, tasks_local, tasks_read
from features.vikunja import vk_all, vk_task
from register import TAKEN, App, Happened, Thing, register
from register.shared import LONGEST, taken, good, line, midnight, moment

DAY = dt.timedelta(days=1)
MORNING = dt.timedelta(hours=8)  # when one that's due some time that day is told, as in features/alerts.py


def due(t, viewer):
    """(when it's due, whether that's only a day: Tasks keeps those as 23:59)."""
    at = moment(t["due"], viewer)
    return at, (at.hour, at.minute) == (23, 59)


def maker(viewer):
    mailed = taken("task")

    def thing(t):
        start, done = "", t.get("done", True)  # tasks_done() doesn't say what's clear
        if done and t.get("doneAt"):
            start = moment(t["doneAt"], viewer).isoformat(timespec="seconds")
        elif t.get("due"):
            at, day = due(t, viewer)
            start = at.date().isoformat() if day else at.isoformat(timespec="seconds")
        return Thing("task", str(t["id"]), t["title"][:LONGEST], {"project": str(t.get("project") or "")}, start, about="Done" if done else line(t.get("description")), outside=str(t["id"]) in mailed)
    return thing


def waiting(until, viewer):
    """The open ones due until that day, and a day more: a day ends elsewhere in UTC."""
    return tasks_read("due", {"until": [(until + 2 * DAY).isoformat()], "tz": [str(viewer)]})["tasks"]


def made(since, viewer):
    """The ones added since that day."""
    if tasks_connected():
        day = (dt.datetime.fromtimestamp(since, viewer) - DAY).date()
        return [vk_task(t) for t in vk_all("/tasks", {"filter": f"created > {day}", "sort_by": "created", "order_by": "asc"}, limit=10)]
    return [{**t, "done": bool(t.get("done"))} for t in tasks_local()["tasks"]]


def find(words, viewer):
    return list(good(maker(viewer), tasks_read("search", {"q": [words]})["tasks"]))


def get(kind, key, viewer):
    found = tasks_by_id([key]).get(key)
    return maker(viewer)(found) if found else None


def between(first, last, viewer):
    a, z = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    done = tasks_done(midnight(a, viewer), midnight(z + DAY, viewer))
    found = good(maker(viewer), [*waiting(z, viewer), *done])
    return sorted((t for t in found if first <= t.start[:10] <= last), key=lambda t: t.start)


def lately(since, viewer):
    """A task is overdue when its day is over, as in Tasks. One that's done by
    now isn't told as due any more."""
    now = dt.datetime.now(viewer)
    since = max(0, since)

    def happened(t, event, at, which, words):
        return Happened(f"task-{event}-{t['id']}-{which}", event, at.timestamp(), thing(t), f"{line(t['title'])} {words}")

    def of_its_day(t):
        at, day = due(t, viewer)
        return [happened(t, "due", midnight(at.date(), viewer) + MORNING if day else at, t["due"], "is due today" if day else "is due"),
                happened(t, "overdue", midnight(at.date() + DAY, viewer), t["due"], "is overdue")]
    thing = maker(viewer)
    found = [h for both in good(of_its_day, waiting(now.date(), viewer)) for h in both]
    found += good(lambda t: happened(t, "done", moment(t["doneAt"], viewer), t["doneAt"], "is done"), tasks_done(dt.datetime.fromtimestamp(since, viewer), now))
    found += good(lambda t: happened(t, "new", moment(t["created"], viewer), "", "was added"), made(since, viewer))
    return sorted((h for h in found if since < h.at <= now.timestamp()), key=lambda h: h.at)


register(App("tasks", ("task",), outside=TAKEN, find=find, get=get, between=between, lately=lately,
             events={"due": "A task is due", "overdue": "A task's day is over and it's still open", "done": "A task is done", "new": "A task was added"}))
