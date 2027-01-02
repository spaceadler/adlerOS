"""Tools for what you plan: calendar, tasks, contacts, links and the clock."""
import datetime as dt
import secrets
import time

from features.alerts import now, zone
from features.birthdays import is_birthdays
from features.clock import clock_get, clock_set
from features.links import KINDS as EVERY_KIND
from features.together import PARTS as WITH
from mcp.ask import Failed, get, post
from mcp.registry import tool
from mcp.shared import day, may_see, moment, near, short, tz

# ------------------------------------------------------------- calendar


def event(e, names=None):
    return {**short(e, "uid", "title", "location", "allDay", "people"), "start": e["start"] if e.get("allDay") else near(e["start"]), "end": e["end"] if e.get("allDay") else near(e["end"]),
            **({"notes": e["description"][:2000]} if e.get("description") else {}), **({"repeats": True} if e.get("rrule") or e.get("repeat") else {}),
            **({"calendar": names[e["calendar"]]} if names and e.get("calendar") in names else {})}


def events_between(first, last):
    got = get("/api/calendar/events", **{"from": first, "to": last, "tz": tz()})
    return got, [e for e in got["events"] if not is_birthdays(e.get("href") or "")]


@tool("calendar", "calendar_events", "Events", "Events between two days, both included. Without days: the next seven.",
      from_=("day", "The first day, like 2026-12-31. Today when left out"), to_=("day", "The last day"))
def calendar_events(key, **a):
    first = day(a.get("from"))
    last = day(a.get("to")) if a.get("to") else (dt.date.fromisoformat(first) + dt.timedelta(days=6)).isoformat()
    got, found = events_between(first, last)
    names = {c["id"]: c["name"] for c in got["calendars"]}
    return {"timeZone": tz(), "calendars": list(names.values()), "events": [event(e, names) for e in sorted(found, key=lambda e: e["start"])[:400]], "more": max(0, len(found) - 400)}


@tool("calendar", "calendar_free_time", "Free time", "The gaps between your events on some days, for finding time for something.",
      from_=("day", "The first day. Today when left out"), to_=("day", "The last day, up to two weeks on"), minutes_=("number", "Only gaps at least this long. 30 when left out"),
      after_=("time", "Not before this time of day, like 09:00 (the default)"), before_=("time", "Not after this time of day, like 21:00 (the default)"))
def calendar_free_time(key, **a):
    first = dt.date.fromisoformat(day(a.get("from")))
    last = min(dt.date.fromisoformat(day(a.get("to"))) if a.get("to") else first, first + dt.timedelta(days=13))
    try:
        opens, closes = (dt.time.fromisoformat(a.get(k) or d) for k, d in (("after", "09:00"), ("before", "21:00")))
    except ValueError:
        raise Failed("after, before: times like 09:00") from None
    least, free = dt.timedelta(minutes=max(5, a.get("minutes") or 30)), []
    busy = sorted((moment(e["start"]), moment(e["end"])) for e in events_between(first.isoformat(), last.isoformat())[1] if not e["allDay"] and not e.get("transparent") and e.get("status") != "CANCELLED")
    while first <= last:
        at, end = max(dt.datetime.combine(first, opens, zone()), now().replace(second=0, microsecond=0)), dt.datetime.combine(first, closes, zone())
        for start, stop in [*busy, (end, end)]:
            start = min(start, end)
            if start - at >= least:
                free.append({"from": near(at.isoformat()), "to": near(start.isoformat()), "minutes": int((start - at).total_seconds() // 60)})
            at = max(at, stop)
        first += dt.timedelta(days=1)
    return {"timeZone": tz(), "free": free}


@tool("calendar", "calendar_get_ready", "Get ready", "What there is about an event: notes, files, open tasks and what was written at the last one, found by its name.", uid=("text", "The event's uid"))
def calendar_get_ready(key, uid):
    e = get("/api/calendar/find", uid=uid, tz=tz())
    start = e["start"] if "T" in e["start"] else f"{e['start']}T00:00"
    got = get("/api/calendar/ready", title=e["title"], uid=uid, start=start, tz=tz())
    apps = {"notes": "notes", "files": "files", "tasks": "tasks", "memo": "notes"}
    got = {k: v for k, v in got.items() if apps.get(k) in key["apps"] or k == "words"}
    for part in ("notes", "files"):
        if part in got:
            got[part] = [x for x in got[part] if may_see(key, x.get("path") or "")]
    if isinstance(got.get("memo"), dict) and got["memo"].get("path") and not may_see(key, got["memo"]["path"]):
        got.pop("memo")
    return {"event": event(e), **got}


def when(a, all_day):
    if all_day:
        first = day(a["start"])
        last = day(a.get("end")) if a.get("end") else first
        return {"allDay": True, "start": first, "end": (dt.date.fromisoformat(last) + dt.timedelta(days=1)).isoformat()}
    start = moment(a["start"])
    end = moment(a["end"]) if a.get("end") else start + dt.timedelta(hours=1)
    return {"allDay": False, "start": start.isoformat(), "end": end.isoformat()}


@tool("calendar", "calendar_add", "Add an event", "Puts an event in your calendar.", change=True,
      title=("text", "Its name"), start=("time", "When it starts, like 2026-12-31T15:00 in your time zone, or a day for an all-day event"), end_=("time", "When it ends. An hour later when left out. For all-day events the last day"),
      place_=("text", "Where"), notes_=("text", "Notes"), all_day_=("yes", "It's all day"), calendar_=("text", "The calendar's name, from calendar_events. Your first one when left out"))
def calendar_add(key, **a):
    all_day = a.get("all_day", len(a["start"].strip()) == 10)
    fields = {"title": a["title"], "location": a.get("place", ""), "notes": a.get("notes", ""), **when(a, all_day)}
    if a.get("calendar"):
        found = get("/api/calendar/events", **{"from": day(), "to": day(), "tz": tz()})["calendars"]
        fields["calendar"] = next((c["id"] for c in found if c["name"].casefold() == a["calendar"].casefold()), None)
        if not fields["calendar"]:
            raise Failed(f"there's no calendar {a['calendar']!r}. There are: {', '.join(c['name'] for c in found)}")
    return short(post("/api/calendar/event", action="create", tz=tz(), event=fields), "ok", "uid")


@tool("calendar", "calendar_change", "Change an event", "Changes an event's name, time, place or notes. Only what you give changes. One that repeats can't be moved this way.", change=True,
      uid=("text", "The event's uid"), title_=("text", "Its new name"), start_=("time", "Its new start"), end_=("time", "Its new end"), place_=("text", "Its new place"), notes_=("text", "Its new notes, in place of the old ones"))
def calendar_change(key, uid, **a):
    e = get("/api/calendar/find", uid=uid, tz=tz())
    fields = {k: a[given] for k, given in (("title", "title"), ("location", "place"), ("notes", "notes")) if given in a}
    if "start" in a or "end" in a:
        if e.get("rrule") or e.get("repeat") or e.get("repeats"):
            raise Failed("this event repeats, so its time is changed in Calendar itself")
        was = moment(e["end"] if not e["allDay"] else f"{e['end']}T00:00") - moment(e["start"] if not e["allDay"] else f"{e['start']}T00:00")
        start = a.get("start") or (e["start"] if e["allDay"] else near(e["start"]))
        all_day = len(start.strip()) == 10
        end = a.get("end") or (near(e["end"]) if "start" not in a and not all_day else None if all_day else (moment(start) + was).isoformat())
        fields.update(when({"start": start, "end": end}, all_day))
    if not fields:
        raise Failed("say what to change")
    post("/api/calendar/event", action="update", tz=tz(), href=e["href"], scope="all", event=fields)
    return {"ok": True}


@tool("calendar", "calendar_plan_task", "Time for a task", "Puts time for a task in your calendar, linked to the task.", change=True,
      task=("text", "The task's id"), start=("time", "When, like 2026-12-31T15:00"), minutes_=("number", "How long. 60 when left out"))
def calendar_plan_task(key, task, start, minutes=60):
    if "tasks" not in key["apps"]:
        raise Failed("this key has no access to Tasks")
    at = moment(start)
    made = post("/api/calendar/event", action="plan", task=task, tz=tz(), start=at.isoformat(), end=(at + dt.timedelta(minutes=max(5, min(minutes, 1440)))).isoformat())
    return short(made, "ok", "uid", "task")


# ---------------------------------------------------------------- tasks

def task(t, names=None):
    return {**short(t, "id", "title", "description", "priority", "done", "planned", "repeat"), **({"due": near(t["due"])} if t.get("due") else {}), "project": (names or {}).get(t["project"], t["project"])}


def projects():
    return get("/api/tasks/projects")["projects"]


@tool("tasks", "tasks_list", "Tasks", "Open tasks: a project's, or without one everything due in the next days and late, with when you planned to do it.",
      project_=("text", "A project's name or id"), days_=("number", "Without a project: due within this many days. 14 when left out"))
def tasks_list(key, project=None, days=14):
    mine = projects()
    names = {p["id"]: p["title"] for p in mine}
    if project:
        found = named_project(project, mine)
        return {"tasks": [task(t, names) for t in get("/api/tasks/list", project=found["id"])["tasks"][:300]]}
    until = day(plus=max(0, min(days, 365)) + 1)
    try:
        due = get("/api/calendar/todo", until=until, tz=tz())["tasks"]
    except Failed:  # no calendar
        due = get("/api/tasks/due", until=until, tz=tz())["tasks"]
    return {"projects": list(names.values()), "tasks": [task(t, names) for t in due[:300]]}


def named_project(wanted, mine):
    found = next((p for p in mine if p["id"] == wanted), None) or next((p for p in mine if p["title"].casefold() == wanted.casefold()), None)
    if not found:
        raise Failed(f"there's no project {wanted!r}. There are: {', '.join(p['title'] for p in mine)}")
    return found


@tool("tasks", "tasks_search", "Find a task", "Open tasks with these words in their name.", words=("text", "The words"))
def tasks_search(key, words):
    names = {p["id"]: p["title"] for p in projects()}
    return {"tasks": [task(t, names) for t in get("/api/tasks/search", q=words)["tasks"][:50]]}


@tool("tasks", "tasks_add", "Add a task", "Makes a task.", change=True,
      title=("text", "What to do"), project_=("text", "The project's name. Your first one when left out"), due_=("time", "When it's due: a day, or a time like 2026-12-31T15:00"), description_=("text", "More about it"), priority_=("number", "0 (none) to 5"))
def tasks_add(key, title, project=None, due=None, description="", priority=0):
    mine = projects()
    if not mine:
        raise Failed("there's no project to put it in")
    where = named_project(project, mine) if project else mine[0]
    fields = {"title": title, "description": description, "priority": priority, **({"due": due_at(due)} if due else {})}
    made = post("/api/tasks/change", action="task-create", project=where["id"], task=fields)["task"]
    return task(made, {p["id"]: p["title"] for p in mine})


def due_at(value):
    """A day alone is due at its end."""
    return moment(f"{day(value)}T23:59" if len(value.strip()) == 10 else value).isoformat()


@tool("tasks", "tasks_change", "Change a task", "Ticks a task off, or changes its name, day, description or priority. Only what you give changes.", change=True,
      id=("text", "The task's id"), done_=("yes", "Finished, or not after all"), title_=("text", "Its new name"), due_=("time", "Its new day or time"), description_=("text", "Its new description, in place of the old one"), priority_=("number", "0 to 5"))
def tasks_change(key, id, **a):
    if not a:
        raise Failed("say what to change")
    if a.get("due"):
        a["due"] = due_at(a["due"])
    post("/api/tasks/change", action="task-update", id=id, task=a)
    return {"ok": True}


# ------------------------------------------------------------- contacts

MANY = 20  # of the calls, activities and conversations, the newest

def person(c):
    return {**short(c, "id", "name", "nickname", "company", "title", "birthday", "note"), **{k: [x["value"] for x in c.get(k) or []] for k in ("phones", "emails") if c.get(k)}}


@tool("contacts", "contacts_search", "Find a person", "People in your contacts by name, company, number or address.", words=("text", "The words"))
def contacts_search(key, words):
    return {"people": get("/api/search/inside", **{"in": "people", "q": words, "tz": tz()})["items"]}


def known(id):
    """The rest Monica has about someone, only what there is, without its ids."""
    try:
        m = get("/api/contacts/more", id=id, tz=tz())
    except Failed as e:
        return {"missing": str(e)}
    said = {
        "around_them": [f"{r['person']['name']} ({r['label'].lower()})" for r in m["relationships"]],
        "calls": [{**short(c, "date", "text"), "who_called": "they" if c["them"] else "you"} for c in m["calls"][:MANY]],
        "activities": [{**short(a, "date", "title", "text"), "with": [p["name"] for p in a["people"] if p["id"] != m["id"]]} for a in m["activities"][:MANY]],
        "conversations": [{**short(c, "date"), "where": c["wayName"], "messages": [f"{'you' if x['me'] else 'they'}: {x['text']}" for x in c["messages"]]} for c in m["conversations"][:MANY]],
        "reminders": [short(r, "title", "next", "every", "text") for r in m["reminders"]], "tasks": [short(t, "title", "text", "done") for t in m["tasks"]],
        "gifts": [short(g, "title", "status", "date", "money", "text") for g in m["gifts"]],
        "debts": [{**short(d, "money", "text"), "who_owes": "you" if d["mine"] else "they", "settled": d["done"]} for d in m["debts"]],
        "life": [short(e, "date", "label", "name", "text") for e in m["events"]], "pets": [short(p, "name", "label") for p in m["pets"]],
        "met": m["met"] and {**short(m["met"], "date", "text"), "through": (m["met"]["through"] or {}).get("name")}, "food": m["food"], "tags": [t["name"] for t in m["tags"]],
    }
    return {k: v for k, v in said.items() if v}


@tool("contacts", "contacts_person", "A person", "A person's card and, with Monica, what's known about them: your notes, who's around them, calls, reminders, gifts and more. With 'together' the last mails, events or photos with them (from the apps this key may see).",
      id=("text", "Their id, from contacts_search"), together_=("yes", "Also what you had together"))
def contacts_person(key, id, together=False):
    c = get("/api/contacts/card", id=id)
    said = person(c)
    if c.get("monica"):
        said["about"] = {"description": c["monica"].get("description", ""), "notes": [short(n, "body", "at") for n in c["monica"].get("notes") or []], **known(id)}
    needs = {"mail": ("mail",), "events": ("calendar",), "photos": ("photos",), "over": ("calendar", "photos", "you")}  # over the years is made of all three
    for part in WITH if together else ():
        if part in needs and set(needs[part]) <= set(key["apps"]):
            try:
                said[part] = get("/api/contacts/together", part=part, name=c["name"], emails=",".join(said.get("emails", [])), phones=",".join(said.get("phones", [])), key=str(id), tz=tz())
            except Failed as e:
                said[part] = str(e)
    return said


@tool("contacts", "contacts_birthdays", "Birthdays", "Birthdays in the coming days, and how old they're turning.")
def contacts_birthdays(key):
    return get("/api/today/birthdays", tz=tz())


WRITES = {"note": "text", "call": "text", "activity": "title", "reminder": "title", "task": "title", "gift": "title"}


@tool("contacts", "contacts_add", "Remember something about a person", "Adds to what Monica keeps about a person. Nothing that's there changes, and nothing is sent to them.", change=True,
      id=("text", "Their id, from contacts_search"), kind=("text", "note, call (one you had), activity (something you did together), reminder, task or gift (an idea for one)"),
      text=("text", "The note, what the call was about, or the name of the rest"), when_=("day", "The day it was, or to be reminded on. Today when left out"),
      yearly_=("yes", "A reminder that comes back every year"))
def contacts_add(key, id, kind, text, when=None, yearly=False):
    if kind not in WRITES:
        raise Failed(f"kind: one of {', '.join(WRITES)}")
    if kind == "note":
        post("/api/contacts/card-note-add", id=id, body=text)
        return {"ok": True}
    extra = {"reminder": {"every": "year" if yearly else "one_time"}, "gift": {"status": "idea"}}.get(kind, {})
    on = {} if kind in ("task", "gift") else {"date": day(when)}
    post("/api/contacts/more-save", id=id, kind="activities" if kind == "activity" else f"{kind}s", **{WRITES[kind]: text}, **on, **extra)
    return {"ok": True}


# ---------------------------------------------------------------- links

SHOWN_IN = {"event": "calendar", "task": "tasks", "person": "contacts", "note": "notes", "file": "files", "mail": "mail", "document": "documents", "photo": "photos", "place": "you", "trip": "you", "page": "web", "repo": "code", "issue": "code", "torrent": "torrents",
            "call": "contacts", "alarm": "clock", "device": "home", "entry": "journal", "song": "music", "album": "music", "playlist": "music", "episode": "media", "audiobook": "media",
            "book": "media", "film": "media", "series": "media", "recording": "tv", "article": "news", "feed": "news", "memo": "files",
            "recipe": "recipes", "meal": "recipes", "mood": "you", "syncfolder": "sync", "syncdevice": "sync", "chat": "chats"}
KINDS = tuple(k for k in EVERY_KIND if k != "chat")  # no AI and no key gets Chats, so it isn't told that one is linked either


def linkable(key, kind, its_key):
    if kind not in KINDS:
        raise Failed(f"kind: one of {', '.join(KINDS)}")
    if SHOWN_IN.get(kind) not in key["apps"] or kind in ("note", "file", "memo") and not may_see(key, its_key):
        raise Failed(f"this key can't see that {kind}")


KEYS = "an event's uid, a task's, person's, document's, photo's, place's, trip's or torrent's id, a note's or file's path, a repository's owner/name, an issue's owner/name#number, a mail's link id, a web page's address"


@tool("links", "links_of", "What it's linked to", "What a thing is linked to: mails, tasks, events, people, notes, files, papers, photos, places, trips, web pages, repositories, issues and torrents.",
      kind=("text", f"What it is: {', '.join(KINDS)}"), of=("text", f"Which one: {KEYS}"))
def links_of(key, kind, of):
    linkable(key, kind, of)
    found = []
    for x in get("/api/links", kind=kind, key=of)["links"]:
        try:
            linkable(key, x["kind"], x["key"])
        except Failed:
            continue
        found.append({"link": x["id"], "kind": x["kind"], "id": x["key"], "title": x["title"]})
    return {"links": found}


def end(kind, its_key, title):
    """One end of a link, with what its app needs to open it again."""
    at = {}
    if kind == "task":
        found = next((t for p in projects() for t in get("/api/tasks/list", project=p["id"])["tasks"] if t["id"] == its_key), None)
        if not found:
            raise Failed("there's no open task with that id")
        title, at = found["title"], {"project": str(found["project"])}
    elif kind == "event":
        title = get("/api/calendar/find", uid=its_key, tz=tz())["title"]
    elif kind == "person":
        title = get("/api/contacts/card", id=its_key)["name"]
    elif kind == "document":
        title = get(f"/api/paperless/doc/{its_key}")["title"]
    elif kind == "place":
        title = get("/api/places/one", id=its_key, tz=tz())["says"]
    elif kind == "trip":
        title = next((t["title"] for t in get("/api/trips", tz=tz())["trips"] if t["id"] == its_key), "")
    elif kind == "repo":
        title = get("/api/code/repo", repo=its_key)["name"].split("/")[1]
    elif kind == "issue":
        repo, _, n = its_key.partition("#")
        title = get("/api/code/issue", repo=repo, n=n)["title"]
    elif kind == "torrent":
        title = get("/api/torrents/one", id=its_key)["name"]
    elif kind in ("note", "file", "memo"):
        title = its_key.rsplit("/", 1)[-1].removesuffix(".md" if kind == "note" else "")
    return {"kind": kind, "key": its_key, "title": title or kind, "at": at}


@tool("links", "links_add", "Link two things", "Links two things, so each shows the other in adlerOS.", change=True,
      kind=("text", f"What the first is: {', '.join(KINDS)}"), of=("text", f"Which one: {KEYS}"), to_kind=("text", "What the second is"), to=("text", "Which one"),
      title_=("text", "The first one's name, for a mail, a photo or a web page"), to_title_=("text", "The second one's name, for a mail, a photo or a web page"))
def links_add(key, kind, of, to_kind, to, title="", to_title=""):
    linkable(key, kind, of)
    linkable(key, to_kind, to)
    return {"link": post("/api/links/change", do="add", a=end(kind, of, title), b=end(to_kind, to, to_title))["id"]}


@tool("links", "links_remove", "Take a link away", "Takes a link away. The two things themselves stay.", change=True, link=("text", "The link's id, from links_of"))
def links_remove(key, link):
    return post("/api/links/change", do="remove", id=link)


# ---------------------------------------------------------------- clock

@tool("clock", "clock_alarms", "Alarms", "Your alarms. Days are 0 (Sunday) to 6 (Saturday); without days it rings once.")
def clock_alarms(key):
    return {"alarms": [{"time": f"{a['h']:02}:{a['m']:02}", **short(a, "id", "label", "days", "on")} for a in (clock_get().get("data") or {}).get("alarms") or []]}


@tool("clock", "clock_add_alarm", "Set an alarm", "Sets an alarm. It rings on every device where adlerOS is open.", change=True,
      time=("time", "When, like 07:30"), label_=("text", "Its name"), days_=("words", "Days it repeats on, like [\"mon\", \"fri\"]. Once when left out"))
def clock_add_alarm(key, time, label="", days=()):
    try:
        at = dt.time.fromisoformat(time)
        on = sorted({["sun", "mon", "tue", "wed", "thu", "fri", "sat"].index(d.strip().lower()[:3]) for d in days})
    except ValueError:
        raise Failed("time: like 07:30, days: like mon") from None
    data = clock_get().get("data") or {"cities": [], "alarms": [], "timers": [], "recents": []}
    data["alarms"] = [*(data.get("alarms") or []), {"id": secrets.token_hex(4), "h": at.hour, "m": at.minute, "days": on, "label": label[:100], "sound": "Chime", "snooze": True, "snoozeMin": 9, "on": True}]
    clock_set({"data": data, "at": now_ms()})
    return {"ok": True, "time": f"{at.hour:02}:{at.minute:02}"}


def now_ms():
    return int(time.time() * 1000)
