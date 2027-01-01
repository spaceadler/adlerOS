"""Undo in the AI app. Only you ask for it, in the page. It's offered only for
changes that an address of adlerOS's can put back exactly, and it's refused when
the thing isn't any more as the change left it. What a model made new is
taken away again, files into the Trash."""
import hashlib

from features.clock import clock_get, clock_set
from features.links import links_of, load as links_kept
from mcp.ask import Failed, get, post
from mcp.shared import tz

CHANGED = "It was changed since, so it stays as it is."
PLAIN = {"title", "due", "priority"}  # of a task, what goes back exactly. Ticking one off moves it, and a description loses its looks


def can(tool, a, was):
    """Whether it can surely be put back, before it has run."""
    if tool == "tasks_change":
        return bool(was) and set(a) - {"id"} <= PLAIN and not was.get("repeat")
    if tool == "you_trip_mark":
        return not a.get("id") or bool(was)
    if tool == "sync_pause":
        return bool(was) and a["pause"] is True and not was["paused"]
    if tool == "notes_append":
        return bool(was)
    if tool == "links_add":
        ends = {(a["kind"], a["of"]), (a["to_kind"], a["to"])}
        return not any({(x[side]["kind"], x[side]["key"]) for side in ("a", "b")} == ends for x in links_kept())
    return tool in ("tasks_add", "calendar_add", "calendar_plan_task", "notes_new", "files_new", "clock_add_alarm")


def digest(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def before(tool, a):
    """What has to be read before it runs."""
    from features.ai_present import note
    if tool == "notes_append":
        text = get("/api/files/text", path=note(a["path"]))["text"]
        keep = len(text.rstrip())
        return {"keep": keep, "tail": text[keep:], "digest": digest(text)}
    if tool == "clock_add_alarm":
        return {"alarms": [x.get("id") for x in (clock_get().get("data") or {}).get("alarms") or []]}
    return {}


def after(tool, a, got, was, kept):
    """What's kept to put it back, read right after it ran (only for what can()
    said yes to before). None: no Undo."""
    from features import ai_present as now
    if tool == "tasks_add":
        return {"id": got["id"], "is": now.task(got["id"])}
    if tool == "tasks_change":
        return {"id": a["id"], "was": was, "is": now.task(a["id"])}
    if tool in ("calendar_add", "calendar_plan_task"):
        return {"uid": got["uid"], "is": now.event(got["uid"])}
    if tool in ("notes_new", "files_new", "notes_append"):
        text = get("/api/files/text", path=got["path"])
        return {"path": text["path"], "mtime": text["mtime"], **kept}
    if tool == "links_add":
        return {"link": got["link"]}
    if tool == "clock_add_alarm":
        new = [x for x in clock_get()["data"]["alarms"] if x.get("id") not in kept["alarms"]]
        return {"alarm": new[0]} if len(new) == 1 else None
    if tool == "you_trip_mark":
        return {"id": got["id"], "was": was, "is": now.trip(got["id"])}
    return {"folder": a.get("folder"), "device": a.get("device")}  # sync_pause


def same(there, kept):
    if not there or there != kept:
        raise Failed(CHANGED)


def unlinked(kind, key, own=0):
    """What's new and linked to something meanwhile stays: the link would go too."""
    if len(links_of(kind, key)) > own:
        raise Failed("It's linked to something by now, so it stays.")


def back(tool, a, kept):
    """Puts it back, or Failed with why it stays."""
    from features import ai_present as now
    if tool in ("tasks_add", "tasks_change"):
        same(now.task(kept["id"]), kept["is"])
        if tool == "tasks_add":
            unlinked("task", kept["id"])
            return post("/api/tasks/change", action="task-delete", id=kept["id"])
        post("/api/tasks/change", action="task-update", id=kept["id"], task={k: kept["was"][k] for k in PLAIN & set(a)})
        return certain(now.task(kept["id"]) == kept["was"], "Tasks")
    if tool in ("calendar_add", "calendar_plan_task"):
        there = now.attempt(lambda: now.event(kept["uid"]))
        same(there, kept["is"])
        unlinked("event", kept["uid"], own=1 if tool == "calendar_plan_task" else 0)
        return post("/api/calendar/event", action="delete", href=there["href"], scope="all", tz=tz())
    if tool in ("notes_new", "files_new", "notes_append"):
        text = get("/api/files/text", path=kept["path"])
        same(text["mtime"], kept["mtime"])
        if tool != "notes_append":
            unlinked("note" if tool == "notes_new" else "file", kept["path"])
            return post("/api/files/delete", paths=[kept["path"]])
        old = text["text"][:kept["keep"]] + kept["tail"]
        if digest(old) != kept["digest"]:
            raise Failed(CHANGED)
        return post("/api/files/text", path=kept["path"], text=old, mtime=kept["mtime"])
    if tool == "links_add":
        return post("/api/links/change", do="remove", id=kept["link"])
    if tool == "clock_add_alarm":
        from mcp.tools_plan import now_ms
        data = clock_get().get("data") or {}
        same(next((x for x in data.get("alarms") or [] if x.get("id") == kept["alarm"]["id"]), None), kept["alarm"])
        return clock_set({"data": {**data, "alarms": [x for x in data["alarms"] if x.get("id") != kept["alarm"]["id"]]}, "at": now_ms()})
    if tool == "you_trip_mark":
        same(now.trip(kept["id"]), kept["is"])
        if not kept["was"]:
            unlinked("trip", kept["id"])
            return post("/api/trips/change", do="remove", id=kept["id"])
        post("/api/trips/change", do="edit", id=kept["id"], **kept["was"])
        there = now.trip(kept["id"])
        return certain({k: there.get(k) for k in kept["was"]} == kept["was"], "Trips")
    if tool == "sync_pause":
        which = {k: kept[k] for k in ("folder", "device") if kept[k]}
        if not now.shared("", which)["paused"]:
            raise Failed(CHANGED)
        from mcp.tools_sync import sync_pause
        return sync_pause({}, False, **which)
    raise Failed("That can't be undone.")


def certain(ok, where):
    if not ok:
        raise Failed(f"It was put back, but not exactly as it was. Look at it in {where}.")
