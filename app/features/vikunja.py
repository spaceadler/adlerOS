"""Tasks with Vikunja: its login, its API, and a task as Tasks shows it."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA, HOMELAB_MODE
from core.settings import install_setting
from features.apps import installed_apps



# Tasks: your to-dos as Vikunja has them (projects, each a list and a board
# of buckets; due dates, priorities, labels, repeats), through its API:
# VIKUNJA_TOKEN (Vikunja: Settings, API Tokens), or VIKUNJA_USER and
# VIKUNJA_PASSWORD (a login; its session kept here), at VIKUNJA_URL, else
# Vikunja at this machine's Tailscale address and its port. The page never
# sees them. Before it's connected, the same kept here (data/tasks.json):
# once it is, they're moved to Vikunja (a copy of them kept, as
# tasks-moved-<when>.json), so nothing you did meanwhile is lost.
TASKS_FILE = DATA / "tasks.json"
VIKUNJA_NULL = "0001-01-01T00:00:00Z"
_vikunja = {"jwt": None, "key": None}


TASK_FIELDS = ("title", "description", "done", "due", "priority", "labels", "repeat", "project", "color", "favorite")


def vikunja():
    """(api url, token or (user, password)), or (url or None, None)."""
    url = install_setting("VIKUNJA_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "vikunja"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    token = install_setting("VIKUNJA_TOKEN")
    user, password = install_setting("VIKUNJA_USER"), install_setting("VIKUNJA_PASSWORD")
    return (url + "/api/v1") if url else None, (token or ((user, password) if user and password else None))


def vk(method, path, body=None, query=None, again=True):
    """Vikunja's answer (JSON) to one request; LookupError without a login."""
    url, login = vikunja()
    if not url or not login:
        raise LookupError("not set up")
    if isinstance(login, tuple):
        if _vikunja["key"] != login or not _vikunja["jwt"]:
            r = urllib.request.Request(f"{url}/login", data=json.dumps({"username": login[0], "password": login[1], "long_token": True}).encode(),
                                       method="POST", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=20) as answer:
                _vikunja.update(jwt=json.loads(answer.read())["token"], key=login)
        bearer = _vikunja["jwt"]
    else:
        bearer = login
    target = f"{url}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(target, data=data, method=method,
                               headers={"Authorization": f"Bearer {bearer}", **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as answer:
            raw = answer.read(10 * 1024 * 1024)
            return json.loads(raw) if raw.strip() else None
    except urllib.error.HTTPError as e:
        if e.code == 401 and isinstance(login, tuple) and again:
            _vikunja["jwt"] = None  # its session ran out: log in again, once
            return vk(method, path, body, query, again=False)
        raise


def vk_all(path, query=None, limit=40):
    """Every page of a list."""
    out, page = [], 1
    while page <= limit:
        got = vk("GET", path, query={**(query or {}), "page": page, "per_page": 50})
        if not isinstance(got, list):
            break
        out += got
        if len(got) < 50:
            break
        page += 1
    return out


def task_text(html):
    """Vikunja's description (HTML) as text: paragraphs and lines kept."""
    if not html:
        return ""
    t = re.sub(r"(?i)<br\s*/?>", "\n", html)
    t = re.sub(r"(?i)</(p|h[1-6]|blockquote)>", "\n\n", t)  # a paragraph: a blank line after it
    t = re.sub(r"(?i)</(div|li)>", "\n", t)
    t = re.sub(r"(?i)<li[^>]*>", "• ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def task_html(text):
    """Text as Vikunja's editor writes it: a <p> a paragraph."""
    import html as html_lib
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "".join(f"<p>{html_lib.escape(p).replace(chr(10), '<br>')}</p>" for p in paras)


def vk_date(value):
    return None if not value or value.startswith("0001-") else value


REPEATS = {"daily": 86400, "weekly": 7 * 86400, "yearly": 365 * 86400}


def vk_task(t):
    """A Vikunja task as the page has them."""
    every, mode = t.get("repeat_after") or 0, t.get("repeat_mode") or 0
    repeat = None
    if mode == 1:
        repeat = {"kind": "monthly"}
    elif every:
        kind = next((k for k, v in REPEATS.items() if v == every), None)
        repeat = {"kind": kind} if kind else {"kind": "days", "days": max(1, every // 86400)}
        if mode == 2:
            repeat["fromDone"] = True
    return {"id": str(t["id"]), "project": str(t.get("project_id")), "title": t.get("title") or "", "description": task_text(t.get("description")),
            "done": bool(t.get("done")), "doneAt": vk_date(t.get("done_at")), "due": vk_date(t.get("due_date")),
            "priority": t.get("priority") or 0, "labels": [str(l["id"]) for l in t.get("labels") or []],
            "position": t.get("position") or 0, "bucket": str(t["bucket_id"]) if t.get("bucket_id") else None, "repeat": repeat,
            "percent": t.get("percent_done") or 0, "identifier": t.get("identifier") or "", "favorite": bool(t.get("is_favorite")),
            "color": t.get("hex_color") or "", "created": t.get("created"), "updated": t.get("updated")}


def vk_projects():
    out = []
    for p in vk("GET", "/projects", query={"is_archived": "false"}) or []:
        if p.get("id", 0) <= 0:
            continue  # saved filters, Favorites: not projects
        views = p.get("views") or []
        kanban = next((v for v in views if v.get("view_kind") == "kanban"), None)
        lst = next((v for v in views if v.get("view_kind") == "list"), None)
        out.append({"id": str(p["id"]), "title": p.get("title") or "", "color": p.get("hex_color") or "", "parent": str(p["parent_project_id"]) if p.get("parent_project_id") else None,
                    "position": p.get("position") or 0, "archived": bool(p.get("is_archived")), "board": str(kanban["id"]) if kanban else None,
                    "list": str(lst["id"]) if lst else None, "doneBucket": str(kanban.get("done_bucket_id")) if kanban and kanban.get("done_bucket_id") else None,
                    "defaultBucket": str(kanban.get("default_bucket_id")) if kanban and kanban.get("default_bucket_id") else None})
    return sorted(out, key=lambda p: (p["position"], p["title"].lower()))


def vk_id(value, what="id"):
    value = str(value or "")
    if not value.isdigit() or not 0 < int(value) < 10 ** 12:
        raise ValueError(f"{what}: a number")
    return int(value)
