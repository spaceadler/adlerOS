"""What a card in the AI app says beside the arguments: the names behind ids,
how the thing is now, and what's linked to it. Read by adlerOS itself through
the addresses the page uses, never taken from the model. What can't be read is
said to be unknown.

`was` is how the thing is at that moment. It's read again right before the
change runs, and when it's different the change doesn't run."""
import sys
import urllib.error

from features import ai_rules, ai_undo, caldav
from features.links import KINDS, links_of
from features.tasks import tasks_by_id
from features.trips import load as trips_kept
from mcp.ask import Failed, get
from mcp.shared import near, tz

WRONG = (Failed, LookupError, ValueError, TypeError, AttributeError, OSError, urllib.error.URLError)
NEW = {"known": True, "rows": [], "new": True}  # nothing that's there changes
UNKNOWN = {"known": False, "rows": []}


def task(its_id):
    """A task with all of it, done or not. None: it isn't there."""
    found = tasks_by_id([str(its_id)]).get(str(its_id))
    if found and "description" not in found:
        found = next((t for t in get("/api/tasks/list", project=found["project"], done="true" if found["done"] else "false")["tasks"] if t["id"] == found["id"]), None)
    return found and {k: found.get(k) for k in ("id", "title", "description", "done", "due", "priority", "project", "labels", "repeat")}


def event(uid):
    """An event as the calendar server has it now, not as it was a minute ago."""
    caldav._caldav["at"] = 0
    return get("/api/calendar/find", uid=uid, tz=tz())


def times(e):
    return f"{e['start'] if e.get('allDay') else near(e['start'])} to {e['end'] if e.get('allDay') else near(e['end'])}"


def trip(its_id):
    return next((t for t in trips_kept()["trips"] if t["id"] == its_id), None)


def note(path):
    return path if path.lower().endswith(".md") else f"{path}.md"


def shared(kind, a):
    """A folder or a device in Syncthing."""
    which, given = ("folders", a["folder"]) if a.get("folder") else ("devices", a["device"])
    return next(x for x in get("/api/sync/all")[which] if given in (x["id"], x["name"]))


def named(kind, key):
    """What a thing of yours is called."""
    look = {
        "task": lambda: task(key)["title"],
        "event": lambda: (lambda e: f"{e['title']}, {times(e)}")(get("/api/calendar/find", uid=key, tz=tz())),
        "person": lambda: get("/api/contacts/card", id=key)["name"],
        "document": lambda: get(f"/api/paperless/doc/{int(key)}")["title"],
        "place": lambda: get("/api/places/one", id=key, tz=tz())["says"],
        "trip": lambda: trip(key)["title"],
        "torrent": lambda: get("/api/torrents/one", id=key)["name"],
        "issue": lambda: get("/api/code/issue", repo=key.partition("#")[0], n=key.partition("#")[2])["title"],
        "device": lambda: next(d["name"] for d in get("/api/hass/home")["devices"] if d["id"] == key),
        "channel": lambda: next(c["name"] for c in get("/api/iptv/channels")["channels"] if c["id"] == key),
        "recipe": lambda: next(r["name"] for r in get("/api/recipes")["recipes"] if r["id"] == key),
        "list": lambda: next(x["name"] for x in get("/api/recipes/shopping")["lists"] if x["id"] == key),
        "article": lambda: article(key)["title"],
        "mail": lambda: (lambda m: f"{m.get('subject') or '(no subject)'}, from {sender(m)}")(letter(key)),
    }.get(kind)
    return attempt(look) if look else None


def attempt(look):
    """What it finds, or None where the app doesn't say."""
    try:
        return look()
    except StopIteration:
        return None
    except WRONG as e:
        print(f"The AI app's card: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        return None


def article(key):
    return next(e for view in ("all", "unread", "starred") for e in get("/api/news/entries", view=view)["entries"] if str(e["id"]) == str(key))


def letter(ref):
    from mcp.tools_read import mail_open
    return get("/api/mail/message", **mail_open(ref))


def sender(m):
    who = m.get("from")
    who = who[0] if isinstance(who, list) and who else who
    return (who.get("email") or who.get("name") or "") if isinstance(who, dict) else str(who or "?")


def songs(ids):
    known = {s["id"]: f"{s['title']}, {' and '.join(s['artists'])}" for s in get("/api/music/library").get("songs") or []}
    return [known.get(i, "?") for i in ids]


# The arguments that are ids, and of what.
IDS = {
    "tasks_change": {"id": "task"}, "calendar_change": {"uid": "event"}, "calendar_plan_task": {"task": "task"}, "contacts_add": {"id": "person"},
    "news_mark": {"id": "article"}, "news_read": {"id": "article"}, "mail_mark": {"mail": "mail"}, "home_do": {"id": "device"}, "tv_record": {"channel": "channel"},
    "recipes_plan_add": {"recipe": "recipe"}, "recipes_buy": {"list": "list"}, "you_trip_mark": {"id": "trip"},
    "torrents_pause": {"id": "torrent"}, "torrents_resume": {"id": "torrent"},
}


def names(tool, a):
    found = {arg: named(kind, a[arg]) for arg, kind in IDS.get(tool, {}).items() if a.get(arg)}
    if tool == "links_add":
        found |= {"of": named(a["kind"], a["of"]), "to": named(a["to_kind"], a["to"])}
    if tool == "music_make_playlist":
        found["songs"] = attempt(lambda: songs(a["songs"]))
    return {k: v for k, v in found.items() if v}


# ------------------------------------------------------------- how it is now

def rows(now, then):
    return [{"name": k, "now": now.get(k), "then": v} for k, v in then.items()]


def of_task(a):
    now = task(a["id"])
    return now and {"rows": rows({**now, "due": now["due"] and near(now["due"])}, {k: a[k] for k in a if k != "id"}), "was": now}


def of_event(a):
    e = event(a["uid"])
    now = {"title": e.get("title"), "place": e.get("location"), "notes": e.get("description"), "start": times(e).split(" to ")[0], "end": times(e).split(" to ")[1]}
    others = [p for p in e.get("people") or []]
    return {"rows": rows(now, {k: a[k] for k in a if k != "uid"}), "was": {k: e.get(k) for k in ("title", "location", "description", "start", "end", "allDay", "rrule", "href", "people")},
            **({"note": f"Others are in this event: {', '.join(others[:10])}."} if others else {})}


def of_note(a):
    got = get("/api/files/text", path=note(a["path"]))
    end = got["text"].rstrip()[-300:]
    return {"rows": [{"name": "how it ends", "now": end, "then": f"{end}\n\n{a['text'].strip()}"}], "was": {"mtime": got["mtime"], "size": len(got["text"])}}


def of_article(a):
    e = article(a["id"])
    return {"rows": rows({"read": e["read"], "star": e["starred"]}, {k: a[k] for k in ("read", "star") if k in a}), "was": {"read": e["read"], "starred": e["starred"]}}


def of_issue(a):
    got = get("/api/code/issue", repo=a["repo"], n=a["number"])
    return {"rows": [{"name": "comments", "now": len(got["said"]), "then": len(got["said"]) + 1}], "note": f"{'Pull request' if got['pull'] else 'Issue'}: {got['title']}, {'open' if got['open'] else 'closed'}.",
            "was": {"title": got["title"], "open": got["open"], "comments": len(got["said"])}}


def of_device(a):
    d = next(d for d in get("/api/hass/home")["devices"] if d["id"] == a["id"])
    what = a["do"] if a.get("value") is None else f"{a['do']}: {a['value']}"
    return {"rows": [{"name": d["name"], "now": str(d["state"]), "then": what}], "was": {"state": d["state"], "brightness": d.get("brightness"), "temperature": d.get("temperature")}}


def of_torrent(a, then):
    t = get("/api/torrents/one", id=a["id"])
    return {"rows": [{"name": t["name"], "now": "paused" if t["stopped"] else "going", "then": then}], "was": {"stopped": t["stopped"]}}


def of_shared(a):
    x = shared("", a)
    return {"rows": [{"name": x["name"], "now": "paused" if x["paused"] else "syncing", "then": "paused" if a["pause"] else "syncing"}], "was": {"id": x["id"], "paused": x["paused"]}}


def of_trip(a):
    t = trip(a["id"])
    return t and {"rows": rows(t, {k: a[k] for k in ("title", "from", "to", "note") if a.get(k)}), "was": {k: t.get(k) for k in ("title", "from", "to", "note", "list")}}


PRESENT = {
    "tasks_change": of_task, "calendar_change": of_event, "notes_append": of_note, "news_mark": of_article, "code_comment": of_issue, "home_do": of_device,
    "torrents_pause": lambda a: of_torrent(a, "paused"), "torrents_resume": lambda a: of_torrent(a, "going"), "sync_pause": of_shared, "you_trip_mark": of_trip,
    **dict.fromkeys(("files_new", "news_follow", "code_new_issue", "tv_record", "torrents_add"), lambda a: {**NEW, "was": None}),
}


def present(tool, a):
    """(what the card shows, how the thing is). A mail's marks and what a look
    through the folders would find can't be read, so that's unknown."""
    found = attempt(lambda: PRESENT[tool](a)) if tool in PRESENT else None
    if not found:
        return UNKNOWN, None
    was = found.pop("was")
    return {"known": True, **found}, was


# The arguments that say what thing it is, as the links know it.
THING = {"tasks_change": lambda a: ("task", a["id"]), "calendar_change": lambda a: ("event", a["uid"]), "notes_append": lambda a: ("note", get("/api/files/text", path=note(a["path"]))["path"]),
         "code_comment": lambda a: ("issue", f"{a['repo']}#{a['number']}"), "torrents_pause": lambda a: ("torrent", a["id"]), "torrents_resume": lambda a: ("torrent", a["id"]),
         "you_trip_mark": lambda a: ("trip", a["id"])}


def depends(tool, a):
    """What's linked to it. known: only whether adlerOS could look. Of a chat only
    that there's one: nothing of the AI app keeps whose."""
    thing = attempt(lambda: THING[tool](a)) if tool in THING else None
    if not thing or thing[0] not in KINDS:
        return {"known": False, "links": []}
    return {"known": True, "links": [{"kind": x["kind"], "title": x["title"] if x["kind"] != "chat" else ""} for x in links_of(*thing)][:50]}


def facts(tool, a):
    """All a card says beside the arguments, as it's kept with the change."""
    found = {"names": names(tool.name, a)}
    wide = ai_rules.level(tool, a) == ai_rules.WIDE
    was = None
    if wide:
        found["present"], was = present(tool.name, a)
        found |= {"was": was, "depends": depends(tool.name, a)}
    if tool.change:
        found["undoable"] = ai_undo.can(tool.name, a, was)
    return found
