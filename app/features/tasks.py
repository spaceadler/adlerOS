"""Tasks either way: from Vikunja when it's connected, else kept here
(data/tasks.json) until it is, then moved over; read as Today, Upcoming,
lists and boards, and every change (repeats too)."""
import calendar
import datetime
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from core.util import write_private
from features.links import links_gone
from features.vikunja import (REPEATS, TASKS_FILE, VIKUNJA_NULL, task_html, vikunja, vk, vk_all, vk_date,
                              vk_id, vk_projects, vk_task)



_tasks_lock = threading.Lock()  # Tasks' own list, kept here


def tasks_local():
    try:
        data = json.loads(TASKS_FILE.read_text())
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict) or not isinstance(data.get("projects"), list):
        data = {"projects": [{"id": "l-inbox", "title": "Inbox", "color": "", "position": 0,
                              "buckets": [{"id": "lb-todo", "title": "To-Do", "position": 100}, {"id": "lb-doing", "title": "Doing", "position": 200},
                                          {"id": "lb-done", "title": "Done", "position": 300}], "doneBucket": "lb-done"}],
                "tasks": [], "labels": [], "next": 1}
    return data


def tasks_local_save(data):
    write_private(TASKS_FILE, json.dumps(data, indent=1))


def local_id(data, kind):
    n = data.get("next", 1)
    data["next"] = n + 1
    return f"{kind}{n}"


def local_projects(data):
    return [{"id": p["id"], "title": p["title"], "color": p.get("color", ""), "parent": None, "position": p.get("position", 0), "archived": False,
             "board": "local", "list": "local", "doneBucket": p.get("doneBucket"), "defaultBucket": (p.get("buckets") or [{}])[0].get("id")}
            for p in data["projects"]]


def tasks_status():
    url, login = vikunja()
    out = {"url": url[:-len("/api/v1")] if url else None, "configured": bool(url and login), "local": True}
    if not url:
        return {**out, "error": "novikunja"}
    if not login:
        return {**out, "error": "nologin"}
    try:
        me = vk("GET", "/user")
        out.update(ok=True, local=False, user=me.get("name") or me.get("username"))
        moved = tasks_move_in()
        if moved:
            out["moved"] = moved
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"vikunja {e.code}"
    except (OSError, ValueError, KeyError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def tasks_connected():
    url, login = vikunja()
    return bool(url and login)


def tasks_move_in():
    """What was kept here while Vikunja wasn't connected: into Vikunja (its
    projects by name, made where they're missing; buckets by name; labels by
    name), then the file put aside. How many tasks moved."""
    with _tasks_lock:
        if not TASKS_FILE.is_file():
            return 0
        data = tasks_local()
        if not data["tasks"] and all(p["id"] == "l-inbox" for p in data["projects"]):
            TASKS_FILE.rename(TASKS_FILE.with_name(f"tasks-moved-{time.strftime('%Y%m%d-%H%M%S')}.json"))
            return 0
        projects = {p["title"].lower(): p for p in vk_projects()}
        labels = {l.get("title", "").lower(): l for l in vk_all("/labels")}
        label_ids = {}
        for l in data.get("labels") or []:
            got = labels.get(l["title"].lower()) or vk("PUT", "/labels", {"title": l["title"], "hex_color": l.get("color", "")})
            label_ids[l["id"]] = got["id"]
        moved = 0
        for lp in data["projects"]:
            tasks = [t for t in data["tasks"] if t["project"] == lp["id"]]
            if not tasks and lp["id"] == "l-inbox":
                continue
            vp = projects.get(lp["title"].lower())
            if not vp:
                vk("PUT", "/projects", {"title": lp["title"], "hex_color": lp.get("color", "")})
                vp = {p["title"].lower(): p for p in vk_projects()}[lp["title"].lower()]
            buckets = {}
            if vp.get("board"):
                have = {b["title"].lower(): b for b in vk("GET", f"/projects/{vp['id']}/views/{vp['board']}/buckets") or []}
                for b in lp.get("buckets") or []:
                    got = have.get(b["title"].lower()) or vk("PUT", f"/projects/{vp['id']}/views/{vp['board']}/buckets", {"title": b["title"]})
                    buckets[b["id"]] = got["id"]
            for t in sorted(tasks, key=lambda t: t.get("position", 0)):
                made = vk("PUT", f"/projects/{vp['id']}/tasks", vk_body({}, t))
                for lid in t.get("labels") or []:
                    if lid in label_ids:
                        vk("PUT", f"/tasks/{made['id']}/labels", {"label_id": label_ids[lid]})
                if t.get("bucket") in buckets and not t.get("done"):
                    vk("POST", f"/projects/{vp['id']}/views/{vp['board']}/buckets/{buckets[t['bucket']]}/tasks", {"task_id": made["id"]})
                moved += 1
                # In Vikunja now: out of the file (stopped halfway, the rest move next time, nothing twice).
                data["tasks"] = [x for x in data["tasks"] if x["id"] != t["id"]]
                tasks_local_save(data)
        TASKS_FILE.rename(TASKS_FILE.with_name(f"tasks-moved-{time.strftime('%Y%m%d-%H%M%S')}.json"))
        return moved


def vk_body(task, f):
    """A Vikunja task (as it is: task) with the page's changes (f) in it."""
    body = dict(task)
    for k in ("labels", "assignees", "attachments", "buckets", "reactions", "related_tasks", "comments", "created_by", "subscription"):
        body.pop(k, None)
    if "title" in f:
        body["title"] = f["title"]
    if "description" in f:
        body["description"] = task_html(f["description"])
    if "done" in f:
        body["done"] = bool(f["done"])
    if "due" in f:
        body["due_date"] = f["due"] or VIKUNJA_NULL
    if "priority" in f:
        body["priority"] = f["priority"]
    if "favorite" in f:
        body["is_favorite"] = bool(f["favorite"])
    if "color" in f:
        body["hex_color"] = f["color"].lstrip("#")
    if "repeat" in f:
        r = f["repeat"] or {}
        kind = r.get("kind")
        body["repeat_mode"] = 1 if kind == "monthly" else (2 if r.get("fromDone") else 0)
        body["repeat_after"] = 0 if kind in (None, "monthly") else REPEATS.get(kind) or int(r.get("days") or 1) * 86400
    return body


def task_fields(f):
    """What the page sent for a task, checked."""
    if not isinstance(f, dict):
        raise ValueError("task: an object")
    out = {}
    if "title" in f:
        if not isinstance(f["title"], str) or not f["title"].strip() or len(f["title"]) > 250:
            raise ValueError("title: up to 250 characters")
        out["title"] = f["title"].strip()
    if "description" in f:
        if not isinstance(f["description"], str) or len(f["description"]) > 50000:
            raise ValueError("description: text")
        out["description"] = f["description"]
    if "done" in f:
        out["done"] = bool(f["done"])
    if "favorite" in f:
        out["favorite"] = bool(f["favorite"])
    if "due" in f:
        if f["due"]:
            try:
                when = datetime.datetime.fromisoformat(str(f["due"]).replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("due: a time")
            if not when.tzinfo:
                raise ValueError("due: a time with its zone")
            out["due"] = when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            out["due"] = None
    if "priority" in f:
        if f["priority"] not in (0, 1, 2, 3, 4, 5):
            raise ValueError("priority: 0 to 5")
        out["priority"] = f["priority"]
    if "labels" in f:
        if not isinstance(f["labels"], list) or len(f["labels"]) > 50:
            raise ValueError("labels: a list")
        out["labels"] = [str(x) for x in f["labels"]]
    if "repeat" in f:
        r = f["repeat"]
        if r is not None and (not isinstance(r, dict) or r.get("kind") not in ("daily", "weekly", "monthly", "yearly", "days")):
            raise ValueError("repeat: daily, weekly, monthly, yearly or every so many days")
        if r and r.get("kind") == "days" and not (isinstance(r.get("days"), int) and 1 <= r["days"] <= 3650):
            raise ValueError("repeat: every 1 to 3650 days")
        out["repeat"] = r
    if "color" in f:
        if not re.fullmatch(r"#?([0-9a-fA-F]{6})?", str(f["color"])):
            raise ValueError("color: #rrggbb")
        out["color"] = str(f["color"])
    return out


def board_of(path):
    """A board's columns, each with all its tasks. Vikunja gives so many of a
    column at a time, however many it's asked for, so it's asked until there
    are no more."""
    columns, page = {}, 1
    while page <= 40:
        new = 0
        for b in vk("GET", path, query={"per_page": 50, "page": page}) or []:
            one = columns.setdefault(b["id"], {"id": str(b["id"]), "title": b.get("title") or "", "position": b.get("position") or 0, "limit": b.get("limit") or 0, "tasks": {}})
            for t in b.get("tasks") or []:
                new += t["id"] not in one["tasks"]
                one["tasks"][t["id"]] = vk_task(t)
        if not new or not any(len(c["tasks"]) >= 25 * page for c in columns.values()):
            break
        page += 1
    return [{**c, "tasks": list(c["tasks"].values())} for c in columns.values()]


def tasks_read(what, query):
    """projects, labels, list (a project's), board (its buckets), due (open
    ones due before a day, across projects), search."""
    if not tasks_connected():
        return tasks_read_local(what, query)
    if what == "projects":
        return {"projects": vk_projects()}
    if what == "labels":
        return {"labels": [{"id": str(l["id"]), "title": l.get("title") or "", "color": l.get("hex_color") or ""} for l in vk_all("/labels")]}
    if what in ("list", "board"):
        pid = vk_id(query.get("project", [""])[0], "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project:
            raise KeyError("no such project")
        if what == "board":
            if not project["board"]:
                return {"buckets": []}
            return {"buckets": board_of(f"/projects/{pid}/views/{project['board']}/tasks")}
        done = query.get("done", ["false"])[0] == "true"
        q = {"filter": f"done = {'true' if done else 'false'}", "sort_by": "done_at" if done else "position", "order_by": "desc" if done else "asc"}
        tasks = vk_all(f"/projects/{pid}/views/{project['list']}/tasks", q, limit=4 if done else 40) if project["list"] else []
        return {"tasks": [vk_task(t) for t in tasks]}
    if what == "due":
        until = query.get("until", [""])[0]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", until):
            raise ValueError("until: a day")
        tz = query.get("tz", ["UTC"])[0][:64]
        got = vk_all("/tasks", {"filter": f"done = false && due_date < {until}", "filter_timezone": tz, "sort_by": "due_date", "order_by": "asc"}, limit=10)
        return {"tasks": [vk_task(t) for t in got if vk_date(t.get("due_date"))]}
    if what == "search":
        text = query.get("q", [""])[0][:200]
        got = vk_all("/tasks", {"s": text, "filter": "done = false"}, limit=4) if text else []
        return {"tasks": [vk_task(t) for t in got]}
    raise KeyError("not found")


def tasks_done(start, end, pages=10):
    """The ones ticked off between two moments, in that order: {id, project,
    title, doneAt}."""
    if tasks_connected():
        # A day more on either side: its zone is Vikunja's own.
        near = [(d + datetime.timedelta(days=n)).date().isoformat() for d, n in ((start, -1), (end, 1))]
        got = vk_all("/tasks", {"filter": f"done = true && done_at > {near[0]} && done_at < {near[1]}", "sort_by": "done_at", "order_by": "asc"}, limit=pages)
        tasks = [vk_task(t) for t in got]
    else:
        tasks = [t for t in tasks_local()["tasks"] if t.get("done")]
    out = []
    for t in tasks:
        try:
            at = datetime.datetime.fromisoformat((t.get("doneAt") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if start <= (at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)) < end:
            out.append({k: t[k] for k in ("id", "project", "title", "doneAt")})
    return sorted(out, key=lambda t: t["doneAt"])


def tasks_read_local(what, query):
    data = tasks_local()
    task = lambda t: {"id": t["id"], "project": t["project"], "title": t["title"], "description": t.get("description", ""), "done": bool(t.get("done")),
                      "doneAt": t.get("doneAt"), "due": t.get("due"), "priority": t.get("priority", 0), "labels": t.get("labels", []),
                      "position": t.get("position", 0), "bucket": t.get("bucket"), "repeat": t.get("repeat"), "percent": 0, "identifier": "",
                      "favorite": bool(t.get("favorite")), "color": t.get("color", ""), "created": t.get("created"), "updated": t.get("updated")}
    if what == "projects":
        return {"projects": local_projects(data)}
    if what == "labels":
        return {"labels": data.get("labels") or []}
    if what in ("list", "board"):
        pid = query.get("project", [""])[0]
        project = next((p for p in data["projects"] if p["id"] == pid), None)
        if not project:
            raise KeyError("no such project")
        tasks = sorted((t for t in data["tasks"] if t["project"] == pid), key=lambda t: t.get("position", 0))
        if what == "board":
            first = (project.get("buckets") or [{}])[0].get("id")
            return {"buckets": [{"id": b["id"], "title": b["title"], "position": b.get("position", 0), "limit": 0,
                                 "tasks": [task(t) for t in tasks if (t.get("bucket") or first) == b["id"]]} for b in project.get("buckets") or []]}
        done = query.get("done", ["false"])[0] == "true"
        shown = [task(t) for t in tasks if bool(t.get("done")) == done]
        if done:
            shown.sort(key=lambda t: t.get("doneAt") or "", reverse=True)
        return {"tasks": shown}
    if what == "due":
        until = query.get("until", [""])[0]
        return {"tasks": sorted((task(t) for t in data["tasks"] if not t.get("done") and t.get("due") and t["due"][:10] < until), key=lambda t: t["due"])}
    if what == "search":
        text = query.get("q", [""])[0].lower()
        return {"tasks": [task(t) for t in data["tasks"] if text and not t.get("done") and text in t["title"].lower()]}
    raise KeyError("not found")


def tasks_by_id(ids):
    """{id: task} of the ones still there."""
    if not tasks_connected():
        ids = set(ids)
        return {t["id"]: {"id": t["id"], "project": t["project"], "title": t["title"], "done": bool(t.get("done")), "due": t.get("due")}
                for t in tasks_local()["tasks"] if t["id"] in ids}

    def ask(tid):
        try:
            return vk_task(vk("GET", f"/tasks/{vk_id(tid, 'task')}"))
        except ValueError:  # one from before Vikunja was connected
            return None
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            raise
    if not ids:
        return {}
    with ThreadPoolExecutor(6) as pool:
        return {t["id"]: t for t in pool.map(ask, ids) if t}


def bucket_places(buckets, moved, before):
    """{id: position} of what changes when a bucket goes before another (or
    last): its own, halfway between its neighbours, or everyone's when
    there's no room between them."""
    row = sorted(buckets, key=lambda b: b.get("position") or 0)
    mine = next((b for b in row if b["id"] == moved), None)
    rest = [b for b in row if b["id"] != moved]
    at = len(rest) if before is None else next((i for i, b in enumerate(rest) if b["id"] == before), None)
    if mine is None or at is None:
        raise KeyError("no such bucket")
    left = (rest[at - 1].get("position") or 0) if at else 0
    right = (rest[at].get("position") or 0) if at < len(rest) else left + 131072
    if right - left > 0.01:
        return {moved: (left + right) / 2}
    return {b["id"]: (i + 1) * 65536 for i, b in enumerate([*rest[:at], mine, *rest[at:]])}


def tasks_write(body):
    """A change: task-create, task-update, task-delete, task-move (to a
    bucket, a place), project-create/update/delete, bucket-create/update/
    move/delete, label-create."""
    action = body.get("action")
    if not isinstance(action, str):
        raise ValueError("action")
    if not tasks_connected():
        with _tasks_lock:
            data = tasks_local()
            out = tasks_write_local(data, action, body)
            tasks_local_save(data)
            return out
    if action == "task-create":
        pid = vk_id(body.get("project"), "project")
        f = task_fields(body.get("task") or {})
        if "title" not in f:
            raise ValueError("title")
        made = vk("PUT", f"/projects/{pid}/tasks", vk_body({}, f))
        for lid in f.get("labels") or []:
            vk("PUT", f"/tasks/{made['id']}/labels", {"label_id": vk_id(lid, "label")})
        if body.get("bucket"):
            project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
            if project and project["board"]:
                vk("POST", f"/projects/{pid}/views/{project['board']}/buckets/{vk_id(body['bucket'], 'bucket')}/tasks", {"task_id": made["id"]})
        return {"task": vk_task(vk("GET", f"/tasks/{made['id']}"))}
    if action == "task-update":
        tid = vk_id(body.get("id"), "task")
        f = task_fields(body.get("task") or {})
        current = vk("GET", f"/tasks/{tid}")
        if body.get("project") and str(body["project"]) != str(current.get("project_id")):
            current["project_id"] = vk_id(body["project"], "project")
        changed = vk("POST", f"/tasks/{tid}", vk_body(current, f))
        if "labels" in f:
            have = {str(l["id"]) for l in current.get("labels") or []}
            want = set(f["labels"])
            for lid in want - have:
                vk("PUT", f"/tasks/{tid}/labels", {"label_id": vk_id(lid, "label")})
            for lid in have - want:
                vk("DELETE", f"/tasks/{tid}/labels/{vk_id(lid, 'label')}")
        return {"task": vk_task(vk("GET", f"/tasks/{tid}") if "labels" in f else changed)}
    if action == "task-delete":
        vk("DELETE", f"/tasks/{vk_id(body.get('id'), 'task')}")
        links_gone("task", body.get("id"))
        return {"ok": True}
    if action == "task-move":
        tid = vk_id(body.get("id"), "task")
        pid = vk_id(body.get("project"), "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project or not project["board"]:
            raise KeyError("no such project")
        if body.get("bucket"):
            vk("POST", f"/projects/{pid}/views/{project['board']}/buckets/{vk_id(body['bucket'], 'bucket')}/tasks", {"task_id": tid})
        if body.get("position") is not None:
            view = project["board"] if body.get("view") == "board" else project["list"]
            vk("POST", f"/tasks/{tid}/position", {"task_id": tid, "project_view_id": vk_id(view, "view"), "position": float(body["position"])})
        return {"task": vk_task(vk("GET", f"/tasks/{tid}"))}
    if action in ("project-create", "project-update"):
        title = str(body.get("title") or "").strip()[:250]
        if action == "project-create":
            if not title:
                raise ValueError("title")
            made = vk("PUT", "/projects", {"title": title, "hex_color": str(body.get("color") or "").lstrip("#")})
            return {"project": next((p for p in vk_projects() if p["id"] == str(made["id"])), None)}
        pid = vk_id(body.get("id"), "project")
        current = vk("GET", f"/projects/{pid}")
        current.pop("views", None)
        if title:
            current["title"] = title
        if "color" in body:
            current["hex_color"] = str(body["color"] or "").lstrip("#")
        if "archived" in body:
            current["is_archived"] = bool(body["archived"])
        vk("POST", f"/projects/{pid}", current)
        return {"ok": True}
    if action == "project-delete":
        vk("DELETE", f"/projects/{vk_id(body.get('id'), 'project')}")
        return {"ok": True}
    if action in ("bucket-create", "bucket-update", "bucket-move", "bucket-delete"):
        pid = vk_id(body.get("project"), "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project or not project["board"]:
            raise KeyError("no such project")
        base = f"/projects/{pid}/views/{project['board']}/buckets"
        if action == "bucket-create":
            title = str(body.get("title") or "").strip()[:250]
            if not title:
                raise ValueError("title")
            return {"bucket": vk("PUT", base, {"title": title})}
        bid = vk_id(body.get("id"), "bucket")
        if action == "bucket-delete":
            vk("DELETE", f"{base}/{bid}")
            return {"ok": True}
        have = vk("GET", base) or []
        if action == "bucket-move":
            before = vk_id(body["before"], "bucket") if body.get("before") else None
            changed = bucket_places(have, bid, before)
            for b in have:
                if b["id"] in changed:
                    vk("POST", f"{base}/{b['id']}", {**{k: v for k, v in b.items() if k != "tasks"}, "position": changed[b["id"]]})
            return {"positions": {str(k): v for k, v in changed.items()}}
        current = next((b for b in have if b["id"] == bid), None)
        if not current:
            raise KeyError("no such bucket")
        current.pop("tasks", None)
        if body.get("title"):
            current["title"] = str(body["title"]).strip()[:250]
        if "limit" in body:
            current["limit"] = max(0, int(body["limit"] or 0))
        vk("POST", f"{base}/{bid}", current)
        return {"ok": True}
    if action == "label-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        made = vk("PUT", "/labels", {"title": title, "hex_color": str(body.get("color") or "").lstrip("#")})
        return {"label": {"id": str(made["id"]), "title": made.get("title"), "color": made.get("hex_color") or ""}}
    raise ValueError("action: not one Tasks knows")


def task_next_due(due, repeat):
    """When a repeating task is due next: a day, a week, a month, a year or
    so many days on (from its due date; from now, if it repeats from when it's done)."""
    when = datetime.datetime.fromisoformat(due.replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)
    base = max(when, now) if repeat.get("fromDone") else when
    if repeat.get("fromDone"):
        base = now.replace(hour=when.hour, minute=when.minute, second=0)
    kind = repeat.get("kind")
    if kind == "monthly":
        m = base.month % 12 + 1
        y = base.year + (base.month == 12)
        nxt = base.replace(year=y, month=m, day=min(base.day, calendar.monthrange(y, m)[1]))
    else:
        nxt = base + datetime.timedelta(seconds=REPEATS.get(kind) or int(repeat.get("days") or 1) * 86400)
    while not repeat.get("fromDone") and nxt <= now - datetime.timedelta(days=1) and kind != "monthly":
        nxt += datetime.timedelta(seconds=REPEATS.get(kind) or int(repeat.get("days") or 1) * 86400)
    return nxt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tasks_write_local(data, action, body):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    find = lambda kind, i: next((x for x in data[kind] if x["id"] == str(i)), None)
    if action == "task-create":
        project = find("projects", body.get("project"))
        f = task_fields(body.get("task") or {})
        if not project or "title" not in f:
            raise ValueError("project, title")
        same = [t for t in data["tasks"] if t["project"] == project["id"]]
        t = {"id": local_id(data, "lt"), "project": project["id"], "created": now, "updated": now,
             "position": (max((x.get("position", 0) for x in same), default=0) + 65536),
             "bucket": body.get("bucket") or (project.get("buckets") or [{}])[0].get("id"), **f}
        if t.get("done"):
            t["doneAt"] = now
            t["bucket"] = project.get("doneBucket") or t["bucket"]
        data["tasks"].append(t)
        return {"task": t}
    if action == "task-update":
        t = find("tasks", body.get("id"))
        if not t:
            raise KeyError("no such task")
        f = task_fields(body.get("task") or {})
        project = find("projects", body.get("project") or t["project"]) or find("projects", t["project"])
        repeat = f.get("repeat", t.get("repeat"))
        if f.get("done") and not t.get("done") and repeat and (f.get("due", t.get("due"))):
            # Done, and it repeats: due again (from its due date, or from now), as Vikunja does.
            f = {**f, "done": False, "due": task_next_due(f.get("due", t.get("due")), repeat)}
        if f.get("done") and not t.get("done"):
            t["doneAt"] = now
            if project.get("doneBucket"):
                t["bucket"] = project["doneBucket"]
        elif "done" in f and not f["done"] and t.get("done"):
            t["doneAt"] = None
            if t.get("bucket") == project.get("doneBucket"):
                t["bucket"] = (project.get("buckets") or [{}])[0].get("id")
        if project["id"] != t["project"]:
            t["project"], t["bucket"] = project["id"], (project.get("buckets") or [{}])[0].get("id")
        t.update(f, updated=now)
        return {"task": t}
    if action == "task-delete":
        data["tasks"] = [t for t in data["tasks"] if t["id"] != str(body.get("id"))]
        links_gone("task", body.get("id"))
        return {"ok": True}
    if action == "task-move":
        t = find("tasks", body.get("id"))
        if not t:
            raise KeyError("no such task")
        project = find("projects", t["project"])
        if body.get("bucket"):
            t["bucket"] = str(body["bucket"])
            done = t["bucket"] == project.get("doneBucket")
            if done != bool(t.get("done")):
                t["done"], t["doneAt"] = done, now if done else None
        if body.get("position") is not None:
            t["position"] = float(body["position"])
        t["updated"] = now
        return {"task": t}
    if action == "project-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        p = {"id": local_id(data, "lp"), "title": title, "color": str(body.get("color") or ""), "position": len(data["projects"]),
             "buckets": [{"id": local_id(data, "lb"), "title": t, "position": (i + 1) * 100} for i, t in enumerate(("To-Do", "Doing", "Done"))]}
        p["doneBucket"] = p["buckets"][-1]["id"]
        data["projects"].append(p)
        return {"project": local_projects({"projects": [p]})[0]}
    if action == "project-update":
        p = find("projects", body.get("id"))
        if not p:
            raise KeyError("no such project")
        if body.get("title"):
            p["title"] = str(body["title"]).strip()[:250]
        if "color" in body:
            p["color"] = str(body["color"] or "")
        return {"ok": True}
    if action == "project-delete":
        if len(data["projects"]) <= 1:
            raise ValueError("the last project stays")
        pid = str(body.get("id"))
        data["projects"] = [p for p in data["projects"] if p["id"] != pid]
        data["tasks"] = [t for t in data["tasks"] if t["project"] != pid]
        return {"ok": True}
    if action in ("bucket-create", "bucket-update", "bucket-move", "bucket-delete"):
        p = find("projects", body.get("project"))
        if not p:
            raise KeyError("no such project")
        if action == "bucket-create":
            title = str(body.get("title") or "").strip()[:250]
            if not title:
                raise ValueError("title")
            b = {"id": local_id(data, "lb"), "title": title, "position": max((x.get("position", 0) for x in p["buckets"]), default=0) + 100}
            p["buckets"].append(b)
            return {"bucket": b}
        b = next((x for x in p["buckets"] if x["id"] == str(body.get("id"))), None)
        if b and action == "bucket-move":
            changed = bucket_places(p["buckets"], b["id"], str(body["before"]) if body.get("before") else None)
            for x in p["buckets"]:
                x["position"] = changed.get(x["id"], x.get("position", 0))
            return {"positions": changed}
        if not b:
            raise KeyError("no such bucket")
        if action == "bucket-delete":
            if len(p["buckets"]) <= 1:
                raise ValueError("the last bucket stays")
            p["buckets"].remove(b)
            for t in data["tasks"]:
                if t.get("bucket") == b["id"]:
                    t["bucket"] = p["buckets"][0]["id"]
            if p.get("doneBucket") == b["id"]:
                p["doneBucket"] = None
            return {"ok": True}
        if body.get("title"):
            b["title"] = str(body["title"]).strip()[:250]
        return {"ok": True}
    if action == "label-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        label = {"id": local_id(data, "ll"), "title": title, "color": str(body.get("color") or "")}
        data.setdefault("labels", []).append(label)
        return {"label": label}
    raise ValueError("action: not one Tasks knows")
