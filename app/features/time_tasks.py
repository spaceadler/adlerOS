"""Tasks that tick themselves off, and tasks for a place. Three ways to wait,
each asked for by you for one task (time_watch.py):

    issue   its issue, or pull request, in Code is closed or merged
    finish  you finished its book, film, series, episode or audiobook, or its
            article is marked as read
    place   one of your own devices on the live map is at the place: you're
            reminded, and the task stays as it is

Only that task is touched, and only ever ticked off. Where you are is looked at
and forgotten (whereabouts.py): it isn't written down here, not even when you
were reminded, and the reminder doesn't say the place and isn't sent by mail."""
import time
import urllib.error

import register
from features import gitea, news, news_local, whereabouts
from features.alerts import zone
from features.notifications import notify
from features.places import NEAR, called, metres, opened
from features.tasks import tasks_by_id, tasks_write
from features.time_watch import KINDS, Kind, of, put
from features.videos import jf_conn, jf_json, jf_user, videos_local
from register.shared import line

FINISHED = {"book": "books", "film": "videos", "episode": "podcasts", "audiobook": "podcasts"}  # a kind, and the app that says when it's finished
LATER = (*FINISHED, "series", "article")
BACK = 12 * 3600       # an app can be late with what was finished
STAY, FRESH = 120, 20 * 60  # seconds somewhere before it isn't driving past; how old a position may be
VAGUE = 300            # metres: a position less exact than this says nothing
AGAIN = 2 * NEAR       # this far away again before it's another arrival
_asked = {}            # when each app was last asked and answered
_there = {}            # a line -> since when you're there, in memory only


def task_line(task):
    return f"“{line(task['title'], 120)}”"


def tick(w, why):
    now = tasks_by_id([w["about"]["task"]]).get(w["about"]["task"])
    if not now:
        return "The task isn't there any more."
    if now["done"]:
        return "You had ticked it off already."
    tasks_write({"action": "task-update", "id": w["about"]["task"], "task": {"done": True}})
    return why


def still(lines):
    """(the lines whose task is there and open, {id: what to do with the others})."""
    tasks, out, rest = tasks_by_id({w["about"]["task"] for w in lines}), {}, []
    for w in lines:
        task = tasks.get(w["about"]["task"])
        if not task:
            out[w["id"]] = None
        elif task["done"]:
            out[w["id"]] = "You ticked it off yourself."
        else:
            rest.append(w)
    return rest, out


# ------------------------------------------------------------- an issue

def issue_of(key):
    repo, _, n = str(key).partition("#")
    if not repo or not n.isdecimal():
        raise ValueError("Which issue?")
    return gitea.issue_lite(gitea.asked(f"{gitea.real(repo)}/issues/{gitea.number(int(n))}"), repo)


def issues(lines):
    rest, out = still(lines)
    for w in rest:
        try:
            now = issue_of(w["about"]["key"])
        except urllib.error.HTTPError as e:
            if e.code == 404:  # gone, or you can't see it any more: the others still get their look
                continue
            raise
        if not now["open"]:
            out[w["id"]] = f"{'Merged' if now['merged'] else 'Closed'}, so the task was ticked off."
    return out


# ------------------------------------------------------------- finished

def series_seen(key):
    """Whether every episode there is was watched."""
    if key.startswith("l:") or not all(jf_conn()):
        return any(i["id"] == key and not i["unplayed"] for shelf in videos_local() for i in shelf["items"] if i["type"] == "series")
    return bool((jf_json(f"/Items/{key}", {"userId": jf_user()}).get("UserData") or {}).get("Played"))


def article_read(key):
    try:
        return news.ask("GET", f"/entries/{int(key)}").get("status") == "read"
    except news_local.NewsError as e:  # News' own way to say it
        raise OSError(str(e)) from e


def finished(lines):
    rest, out = still(lines)
    wait = [w for w in rest if w["about"]["kind"] in FINISHED]
    for app in {FINISHED[w["about"]["kind"]] for w in wait}:
        mine = [w for w in wait if FINISHED[w["about"]["kind"]] == app]
        since, now = max(min(w["since"] for w in mine), _asked.get(app, 0) - BACK), time.time()
        got, without = register.lately(since, zone(), apps=(app,))
        if app in without:
            raise OSError(without[app])
        _asked[app] = now
        for w in mine:
            if any(h.event == "finished" and h.thing and (h.thing.kind, h.thing.key) == (w["about"]["kind"], w["about"]["key"]) and h.at > w["since"] for h in got[app]):
                out[w["id"]] = "Finished, so the task was ticked off."
    for w in rest:
        if w["about"]["kind"] == "series" and series_seen(w["about"]["key"]):
            out[w["id"]] = "All of it is watched, so the task was ticked off."
        elif w["about"]["kind"] == "article" and article_read(w["about"]["key"]):
            out[w["id"]] = "It's marked as read, so the task was ticked off."
    return out


# ------------------------------------------------------------- at a place

def spots(place):
    """Where a place is, or [] when it's gone or you've hidden it."""
    with opened() as db:
        return db.execute("SELECT s.lat, s.lon FROM spots s JOIN places p ON p.id = s.place WHERE p.id = ? AND p.hidden = 0", (place,)).fetchall()


def positions():
    """[(lat, lon)] of your own devices whose exact place may show, and that
    said where they are a short while ago. Read now, kept nowhere."""
    mine = [d for d in whereabouts.listed() if d.get("mine") is True and "exact" in (d.get("show") or [])]
    if not mine or not whereabouts.connected():
        raise LookupError("not set up")
    out = []
    for d in map(whereabouts.one_place, mine):
        if d.get("lat") is not None and time.time() - d["at"] <= FRESH and (d.get("accuracy") or 0) <= VAGUE:
            out.append((d["lat"], d["lon"]))
    return out


def near(place, at, reach=NEAR):
    return any(metres(s, p) <= reach for s in spots(place) for p in at)


def arrived(lines):
    rest, out = still(lines)
    at, now = positions(), time.monotonic()
    for w in rest:
        which = w["id"]
        if not spots(w["about"]["place"]):
            out[which] = None
        elif near(w["about"]["place"], at):
            since = _there.setdefault(which, now)
            if since is not None and now - since >= STAY:
                out[which] = "Reminded."
        elif at and not near(w["about"]["place"], at, AGAIN):
            _there.pop(which, None)
    for gone in set(_there) - {w["id"] for w in lines}:
        del _there[gone]
    return out


def remind(w, why):
    if why != "Reminded.":
        return why
    _there.pop(w["id"], None)
    notify("tasks", w["about"]["title"] or "A task", "You wanted to be reminded of this here.", "app:tasks", mail=False)
    return "You were reminded."


# ------------------------------------------------------------- asked for

def watch(given):
    """{kind: issue, finish or place, task: its id, and of: {kind, key} or
    place: its number}. Looked at once now, so what can't be known is said here."""
    kind, task = given.get("kind"), str(given.get("task") or "")
    have = tasks_by_id([task]).get(task)
    if not have:
        raise LookupError("That task isn't there any more.")
    if have["done"]:
        raise ValueError("That task is done already.")
    about = {"task": task, "title": line(have["title"], 250)}
    if kind == "place":
        place = given.get("place")
        if type(place) is not int or not spots(place):
            raise ValueError("Pick one of your places.")
        try:
            here = near(place, positions())
        except LookupError:
            raise ValueError("Put your phone on the live map in Places first, as yours and with its exact place.") from None
        with opened() as db:
            name = called(*db.execute("SELECT name, town FROM places WHERE id = ?", (place,)).fetchone())
        made = put("place", task, {**about, "place": place, "name": name})
        _there.pop(made["id"], None)
        if here:
            _there[made["id"]] = None  # you're there now: the next time, then
        return {"id": made["id"], "here": here}
    of_ = given.get("of") if isinstance(given.get("of"), dict) else {}
    what, key = of_.get("kind"), str(of_.get("key") or "")
    if kind == "issue" and what == "issue":
        if not issue_of(key)["open"]:
            raise ValueError("That issue is closed already.")
    elif kind == "finish" and what in LATER:
        if what == "series" and series_seen(key):
            raise ValueError("You've watched all of it already.")
        if what == "article":
            if not key.isdecimal():
                raise ValueError("Which article?")
            if article_read(key):
                news.ask("PUT", "/entries", {"entry_ids": [int(key)], "status": "unread"})
        elif what in FINISHED and FINISHED[what] in (without := register.lately(time.time(), zone(), apps=(FINISHED[what],))[1]):
            raise OSError(without[FINISHED[what]])
    else:
        raise ValueError("That can't tick itself off.")
    return {"id": put(kind, task, {**about, "kind": what, "key": key[:1000], "name": line(of_.get("title"), 200)})["id"]}


def of_task(task):
    """What's turned on for one task, for its page."""
    found = [w for w in (of(kind, task) for kind in ("issue", "finish", "place")) if w]
    return {"items": [{"id": w["id"], "kind": w["kind"], "on": w["on"], "state": w["state"], "words": KINDS[w["kind"]].says(w), "said": w["said"]} for w in found]}


def said(ends):
    return lambda w: f"{task_line(w['about'])} is ticked off once {ends(w['about'])}"


DONE = {"article": "is marked as read", "series": "is watched to its last episode"}
KINDS["issue"] = Kind(300, issues, tick, said(lambda a: f"{a['key']} is closed"), again=True)
KINDS["finish"] = Kind(300, finished, tick, said(lambda a: f"{line(a['name'], 120) or 'it'} {DONE.get(a['kind'], 'is finished')}"), again=True)
KINDS["place"] = Kind(45, arrived, remind, lambda w: f"You're reminded of {task_line(w['about'])} at {w['about']['name']}", private=True)
