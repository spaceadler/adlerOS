"""Time for a task: an event in your calendar for doing it. The task stays
in Tasks, with its own due date; the event is only when you'll do it. The two
are linked (role "plan"), so ticking the task off is seen in the calendar."""
from features.calendar import calendar_find_uid, calendar_write
from features.links import link_add, links_with
from features.tasks import tasks_by_id, tasks_read

ROLE = "plan"


def ends(link):
    """(the task's key, the event's)."""
    task, event = (link["a"], link["b"]) if link["a"]["kind"] == "task" else (link["b"], link["a"])
    return task["key"], event["key"]


def plan(body, viewer):
    """{task: its id, start, end, calendar, tz} -> the event made."""
    task = tasks_by_id([str(body.get("task"))]).get(str(body.get("task")))
    if not task:
        raise KeyError("that task isn't there any more")
    event = {"title": task["title"], "allDay": False, **{k: body[k] for k in ("start", "end", "calendar") if body.get(k)}}
    made = calendar_write({"action": "create", "event": event}, viewer)
    link_add({"kind": "task", "key": task["id"], "title": task["title"], "at": {"project": str(task["project"])}},
             {"kind": "event", "key": made["uid"], "title": task["title"]}, role=ROLE)
    return {**made, "task": task["id"]}


def plans(uids):
    """{event's uid: {task, title, done, project}} for the ones among uids."""
    uids = set(uids)
    of = {event: task for task, event in map(ends, links_with(ROLE)) if event in uids}
    tasks = tasks_by_id(sorted(set(of.values())))
    return {event: {"task": t, "title": tasks[t]["title"], "done": tasks[t]["done"], "project": tasks[t]["project"]} for event, t in of.items() if t in tasks}


def todo(until, zone):
    """What's due before that day (or late), with when you've planned to do it."""
    tasks = tasks_read("due", {"until": [until], "tz": [zone]})["tasks"]
    mine, when = {t["id"] for t in tasks}, {}
    for task, event in map(ends, links_with(ROLE)):
        if task in mine:
            found = calendar_find_uid(event, zone)
            if found:
                when[task] = max(when.get(task, ""), found["start"])
    return {"tasks": [{**t, "planned": when.get(t["id"])} for t in tasks]}
