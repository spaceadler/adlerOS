"""Code, from Gitea (or Forgejo): its address, its token (pasted once, kept
here, never sent to the page), the repositories with their files, commits,
releases, issues and pull requests, what happened lately, and notifications.
It reads, writes issues and comments, opens and closes them and stars. It
never deletes, merges or pushes."""
import datetime as dt
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private

KEY_FILE = DATA / "gitea.json"
NAME = re.compile(r"[\w.-]{1,100}/[\w.-]{1,100}")
SHA, URL = re.compile(r"[0-9a-f]{7,64}"), re.compile(r"https?://[^\s/?#@]+(/[^\s?#]*)?")
README = re.compile(r"readme(\.(md|markdown|txt|rst|org))?", re.I)
PICTURE = re.compile(r"\.(png|jpe?g|gif|webp|avif|bmp|ico)$", re.I)
PAGE, REPOS, TEXT, DIFF, IMAGE = 30, 300, 1024 * 1024, 400 * 1024, 12 * 1024 * 1024
WORKED_ON = 20  # repositories looked through for a day's commits


class Stay(urllib.request.HTTPRedirectHandler):
    """The token goes to the address you gave and not where that one sends on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


def gitea():
    """(url or None, token or None)."""
    try:
        kept = json.loads(KEY_FILE.read_text())
    except (OSError, ValueError):
        kept = {}
    kept = kept if isinstance(kept, dict) else {}
    return install_setting("GITEA_URL").rstrip("/") or kept.get("url") or service_url("GITEA_URL", "gitea"), kept.get("key") or install_setting("GITEA_TOKEN") or None


def asked(path, query=None, body=None, method=None, login=None, raw=0):
    """What Gitea's API says. raw: up to this many bytes, as they are."""
    url, key = login or gitea()
    if not url or not key:
        raise LookupError("Gitea isn't connected")
    query = {k: v for k, v in (query or {}).items() if v not in (None, "")}
    request = urllib.request.Request(f"{url}/api/v1/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"token {key}", "Accept": "*/*" if raw else "application/json", "Content-Type": "application/json"})
    with _open(request, timeout=20) as r:
        return r.read(raw) if raw else json.loads(r.read() or b"null")


def gitea_status():
    url, key = gitea()
    out = {"url": url, "configured": bool(url and key), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nokey" if url else "noapp"}
    try:
        return {**out, "ok": True, "user": asked("user")["login"]}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except (OSError, ValueError, KeyError, TypeError):
        return {**out, "error": "unreachable"}


def gitea_connect(key, url=""):
    """Keeps a token that works; an empty one disconnects. url: where Gitea is,
    when it isn't among your apps."""
    if not key:
        KEY_FILE.unlink(missing_ok=True)
        return gitea_status()
    url = url.strip().rstrip("/")
    if not key.isascii() or not key.isprintable() or " " in key or len(key) > 500:
        raise ValueError("That doesn't look like an access token.")
    if url and (len(url) > 500 or not URL.fullmatch(url)):
        raise ValueError("The address starts with http:// or https://, as in your browser.")
    found = install_setting("GITEA_URL").rstrip("/") or service_url("GITEA_URL", "gitea")
    at = install_setting("GITEA_URL").rstrip("/") or url or found
    if not at:
        raise LookupError("Gitea isn't among your apps here, so give its address too.")
    if not isinstance(asked("user", login=(at, key)), dict):
        raise OSError("not Gitea")
    write_private(KEY_FILE, json.dumps({"key": key, **({"url": at} if at != found else {})}))
    return gitea_status()


# ------------------------------------------------------ what the page sends

def real(repo):
    if not NAME.fullmatch(repo or "") or any(p in (".", "..") for p in repo.split("/")):
        raise ValueError("repo: owner/name")
    return "repos/" + "/".join(urllib.parse.quote(p, safe="") for p in repo.split("/"))


def way(path):
    parts = [p for p in (path or "").split("/") if p]
    if any(p in (".", "..") for p in parts) or len(path or "") > 2000:
        raise ValueError("path: inside the repository")
    return "/".join(urllib.parse.quote(p, safe="") for p in parts)


def number(n):
    if not re.fullmatch(r"[1-9]\d{0,9}", str(n)):
        raise ValueError("a number")
    return int(n)


def words(given, what, most, needed=True):
    if not isinstance(given, str) or len(given) > most or needed and not given.strip():
        raise ValueError(f"{what}: up to {most} letters")
    return given.strip()


def who(u):
    return (u or {}).get("login") or "" if isinstance(u, dict) else ""


# ------------------------------------------------------------ repositories

def lite(r):
    return {"name": r["full_name"], "about": r.get("description") or "", "private": bool(r.get("private")), "fork": bool(r.get("fork")), "archived": bool(r.get("archived")), "mirror": bool(r.get("mirror")), "empty": bool(r.get("empty")),
            "stars": r.get("stars_count") or 0, "issues": r.get("open_issues_count") or 0, "pulls": r.get("open_pr_counter") or 0, "releases": r.get("release_counter") or 0, "language": r.get("language") or "", "updated": r.get("updated_at") or "", "branch": r.get("default_branch") or "",
            "url": r.get("html_url") or "", "clone": r.get("clone_url") or "", "ssh": r.get("ssh_url") or ""}


def pages(path, query, most):
    """A list that comes in pages of 50, up to most."""
    out = []
    for page in range(1, most // 50 + 1):
        got = asked(path, {**query, "page": page, "limit": 50})
        got = got.get("data") if isinstance(got, dict) else got
        out += got or []
        if len(got or []) < 50:
            break
    return out


def repositories():
    """All it may see, the latest first, and which have your star."""
    starred = {r["full_name"] for r in pages("user/starred", {}, REPOS)}
    return {"repos": [{**lite(r), "starred": r["full_name"] in starred} for r in pages("repos/search", {"sort": "updated", "order": "desc"}, REPOS)]}


def starred(repo):
    try:
        asked(f"user/starred/{real(repo).removeprefix('repos/')}")
        return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def text_of(data):
    """(the text, or None for something else)."""
    if b"\0" in data[:8000]:
        return None
    try:
        return data.decode()
    except UnicodeDecodeError as e:
        return data.decode(errors="replace") if e.start > len(data) - 4 else data.decode("latin-1")


def look(repo, path="", ref=""):
    """A folder with what's in it, or a file with its text."""
    at, where = real(repo), way(path)
    got = asked(f"{at}/contents/{where}" if where else f"{at}/contents", {"ref": ref})
    if isinstance(got, list):
        files = [{"name": f["name"], "path": f["path"], "dir": f["type"] == "dir", "type": f["type"], "size": f.get("size") or 0} for f in got]
        return {"kind": "folder", "path": path, "files": sorted(files, key=lambda f: (not f["dir"], f["name"].lower()))}
    out = {"path": got["path"], "name": got["name"], "size": got.get("size") or 0, "url": got.get("html_url") or "", "text": None}
    if got.get("type") != "file":
        return {**out, "kind": got.get("type") or "other", "text": got.get("target") or got.get("submodule_git_url") or ""}
    if PICTURE.search(got["name"]):
        return {**out, "kind": "picture"}
    data = asked(f"{at}/raw/{where}", {"ref": ref}, raw=TEXT + 1) if out["size"] else b""
    text = text_of(data[:TEXT])
    return {**out, "kind": "other"} if text is None else {**out, "kind": "text", "text": text, "cut": len(data) > TEXT}


def repository(repo, ref=""):
    """A repository's page: what it is, its branches and tags, the files at
    the top and its README."""
    at = real(repo)
    about = asked(at)
    out = {**lite(about), "starred": starred(repo), "website": about.get("website") or "", "topics": about.get("topics") or [], "branches": [], "tags": [], "files": [], "readme": None}
    if out["empty"]:
        return out
    out["branches"] = [b["name"] for b in pages(f"{at}/branches", {}, 100)]
    out["tags"] = [t["name"] for t in pages(f"{at}/tags", {}, 100)]
    out["files"] = look(repo, "", ref)["files"]
    readme = sorted((f["name"] for f in out["files"] if not f["dir"] and README.fullmatch(f["name"])), key=lambda n: not n.lower().endswith(("md", "markdown")))
    if readme:
        got = look(repo, readme[0], ref)
        out["readme"] = {"path": readme[0], "text": got["text"]} if got["kind"] == "text" else None
    return out


KINDS = ((b"\x89PNG", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF8", "image/gif"), (b"BM", "image/bmp"), (b"\0\0\1\0", "image/x-icon"))


def picture(repo, path, ref=""):
    """(its type, its bytes) for a picture in it, by what it is and not by what it's called."""
    data = asked(f"{real(repo)}/raw/{way(path)}", {"ref": ref}, raw=IMAGE)
    kind = next((k for start, k in KINDS if data.startswith(start)), None) or ("image/webp" if data[8:12] == b"WEBP" else "image/avif" if data[4:12] == b"ftypavif" else None)
    if not kind:
        raise ValueError("not a picture")
    return kind, data


# ----------------------------------------------------------------- commits

def one(c, repo=""):
    said, by = c.get("commit") or {}, (c.get("commit") or {}).get("author") or {}
    title, _, more = (said.get("message") or "").strip().partition("\n")
    return {"sha": c["sha"], "title": title, "more": more.strip(), "at": by.get("date") or c.get("created") or "", "by": by.get("name") or who(c.get("author")), **({"repo": repo} if repo else {})}


def commits(repo, ref="", path="", page=1):
    got = asked(f"{real(repo)}/commits", {"sha": ref, "path": path, "page": number(page), "limit": PAGE, "stat": "false", "verification": "false", "files": "false"})
    return {"commits": [one(c) for c in got or []], "more": len(got or []) == PAGE}


def shown(diff):
    return {"diff": diff[:DIFF].decode(errors="replace"), "cut": len(diff) > DIFF}


def commit(repo, sha):
    if not SHA.fullmatch(sha or ""):
        raise ValueError("a commit")
    at = f"{real(repo)}/git/commits/{sha}"
    got = asked(at, {"verification": "false"})
    stats = got.get("stats") or {}
    return {**one(got, repo), "url": got.get("html_url") or "", "added": stats.get("additions") or 0, "gone": stats.get("deletions") or 0, "parents": [p["sha"] for p in got.get("parents") or []], **shown(asked(f"{at}.diff", raw=DIFF + 1))}


def releases(repo):
    at = real(repo)
    return {"releases": [{"name": r.get("name") or r["tag_name"], "tag": r["tag_name"], "text": r.get("body") or "", "at": r.get("published_at") or r.get("created_at") or "", "early": bool(r.get("prerelease")), "draft": bool(r.get("draft")), "url": r.get("html_url") or "",
                          "files": [{"name": a["name"], "size": a.get("size") or 0, "url": a.get("browser_download_url") or ""} for a in r.get("assets") or []]} for r in asked(f"{at}/releases", {"limit": 50}) or []],
            "tags": [{"name": t["name"], "sha": (t.get("commit") or {}).get("sha") or "", "text": (t.get("message") or "").strip().split("\n")[0]} for t in pages(f"{at}/tags", {}, 200)]}


# ----------------------------------------------- issues and pull requests

def issue_lite(i, repo=""):
    pull = i.get("pull_request")
    return {"repo": repo or (i.get("repository") or {}).get("full_name") or "", "n": i["number"], "title": i.get("title") or "", "pull": bool(pull), "merged": bool((pull or {}).get("merged")), "open": i.get("state") == "open", "by": who(i.get("user")), "at": i.get("created_at") or "", "updated": i.get("updated_at") or "",
            "comments": i.get("comments") or 0, "labels": [{"name": l["name"], "color": l["color"]} for l in i.get("labels") or [] if re.fullmatch(r"[0-9a-fA-F]{6}", l.get("color") or "")], "due": i.get("due_date") or "", "for": [who(u) for u in i.get("assignees") or []], "url": i.get("html_url") or ""}


def issues(repo="", kind="issues", state="open", q="", page=1):
    """A repository's, or everywhere's without one."""
    if kind not in ("issues", "pulls", "both") or state not in ("open", "closed", "all"):
        raise ValueError("kind: issues, pulls or both. state: open, closed or all")
    got = asked(f"{real(repo)}/issues" if repo else "repos/issues/search", {"type": "" if kind == "both" else kind, "state": state, "q": words(q, "q", 200, needed=False), "page": number(page), "limit": PAGE})
    return {"issues": [issue_lite(i, repo) for i in got or []], "more": len(got or []) == PAGE}


def issue(repo, n):
    at = f"{real(repo)}/issues/{number(n)}"
    got = asked(at)
    out = {**issue_lite(got, repo), "text": got.get("body") or "", "said": [{"by": who(c.get("user")), "at": c.get("created_at") or "", "text": c.get("body") or ""} for c in asked(f"{at}/comments") or []]}
    if out["pull"]:
        pull = asked(f"{real(repo)}/pulls/{number(n)}")
        out |= {"from": (pull.get("head") or {}).get("label") or "", "into": (pull.get("base") or {}).get("label") or "", "draft": bool(pull.get("draft")), "added": pull.get("additions") or 0, "gone": pull.get("deletions") or 0, "files": pull.get("changed_files") or 0}
    return out


def pull_diff(repo, n):
    return shown(asked(f"{real(repo)}/pulls/{number(n)}.diff", raw=DIFF + 1))


# ------------------------------------------------------------ what happened

DID = {"create_repo": "made", "commit_repo": "pushed", "mirror_sync_push": "pushed", "push_tag": "tagged", "create_issue": "issue", "comment_issue": "said", "close_issue": "closed", "reopen_issue": "reopened", "create_pull_request": "pull", "comment_pull": "said",
       "merge_pull_request": "merged", "auto_merge_pull_request": "merged", "close_pull_request": "closed", "reopen_pull_request": "reopened", "publish_release": "released", "star_repo": "starred", "rename_repo": "renamed", "approve_pull_request": "approved"}
PULLS = ("create_pull_request", "comment_pull", "merge_pull_request", "auto_merge_pull_request", "close_pull_request", "reopen_pull_request", "approve_pull_request")


def happened(a):
    """One line of the feed, or None for a kind that says little."""
    kind, repo = DID.get(a.get("op_type")), (a.get("repo") or {}).get("full_name")
    if not kind or not repo:
        return None
    out, content = {"id": a["id"], "kind": kind, "repo": repo, "at": a.get("created") or "", "by": who(a.get("act_user")), "ref": re.sub(r"^refs/(heads|tags)/", "", a.get("ref_name") or "")}, a.get("content") or ""
    if kind == "pushed":
        try:
            pushed = json.loads(content or "{}")
        except ValueError:
            pushed = {}
        list_ = pushed.get("Commits") or []
        return {**out, "total": pushed.get("Len") or len(list_), "commits": [{"sha": c.get("Sha1") or "", "title": (c.get("Message") or "").strip().split("\n")[0]} for c in list_[:5]]}
    n, _, title = content.partition("|")
    if n.isdigit():
        out |= {"n": int(n), "title": title[:300], "pull": a["op_type"] in PULLS}
        if kind == "said":
            out |= {"title": "", "said": ((a.get("comment") or {}).get("body") or title)[:300]}
    return out


def lately(viewer, page=1):
    """What happened in your repositories, and on the first page how many
    things you did on each day of the last year."""
    me = urllib.parse.quote(asked("user")["login"], safe="")
    got = asked(f"users/{me}/activities/feeds", {"page": number(page), "limit": PAGE}) or []
    out = {"feed": [h for h in map(happened, got) if h], "more": len(got) == PAGE}
    if page == 1:
        days = {}
        for h in asked(f"users/{me}/heatmap") or []:
            day = dt.datetime.fromtimestamp(h["timestamp"], viewer).date().isoformat()
            days[day] = days.get(day, 0) + h["contributions"]
        out["days"] = days
    return out


def notifications():
    out = []
    for n in asked("notifications", {"status-types": "unread", "limit": 50}) or []:
        s, last = n.get("subject") or {}, (n.get("subject") or {}).get("url") or ""
        last = last.rstrip("/").rsplit("/", 1)[-1]
        out.append({"id": n["id"], "repo": (n.get("repository") or {}).get("full_name") or "", "title": s.get("title") or "", "type": s.get("type") or "", "state": s.get("state") or "", "at": n.get("updated_at") or "",
                    **({"n": int(last)} if s.get("type") in ("Issue", "Pull") and last.isdigit() else {}), **({"sha": last} if s.get("type") == "Commit" and SHA.fullmatch(last) else {})})
    return {"items": out}


def days(first, last, viewer):
    """Your commits of these days, on each repository's main branch."""
    start, end = dt.datetime.combine(dt.date.fromisoformat(first), dt.time(), viewer), dt.datetime.combine(dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.time(), viewer)
    me = asked("user")
    mine = {str(me.get(k) or "").lower() for k in ("login", "full_name", "email")} - {""}
    try:
        mine |= {e["email"].lower() for e in asked("user/emails") or []}
    except urllib.error.HTTPError:
        pass  # a token that may not
    span = {"since": start.isoformat(), "until": (end - dt.timedelta(seconds=1)).isoformat(), "limit": 50, "stat": "false", "verification": "false", "files": "false"}

    def of(r):
        try:
            got = asked(f"{real(r['full_name'])}/commits", span) or []
        except urllib.error.HTTPError as e:
            if e.code in (404, 409):  # an empty one
                return []
            raise
        author = lambda c: {who(c.get("author")).lower(), *(str(((c.get("commit") or {}).get("author") or {}).get(k) or "").lower() for k in ("name", "email"))} - {""}
        return [one(c, r["full_name"]) for c in got if author(c) & mine]
    recent = [r for r in asked("repos/search", {"sort": "updated", "order": "desc", "limit": 50}).get("data") or [] if not r.get("empty") and dt.datetime.fromisoformat(r["updated_at"]) >= start]
    with ThreadPoolExecutor(4) as pool:
        found = {(c["repo"], c["sha"]): c for part in pool.map(of, recent[:WORKED_ON]) for c in part}
    items = sorted((c for c in found.values() if start <= dt.datetime.fromisoformat(c["at"]) < end), key=lambda c: dt.datetime.fromisoformat(c["at"]))
    return {"items": [{k: c[k] for k in ("repo", "sha", "title", "at")} for c in items[:200]], "total": len(items)}


# ----------------------------------------------------------------- changes

def change(given):
    """do: issue (repo, title, text), comment (repo, n, text), state (repo, n,
    open), star (repo, on), read (id), read-all."""
    do = given.get("do")
    if do == "issue":
        got = asked(f"{real(given.get('repo'))}/issues", body={"title": words(given.get("title"), "title", 255), "body": words(given.get("text", ""), "text", 60000, needed=False)}, method="POST")
        return {"n": got["number"]}
    if do == "comment":
        asked(f"{real(given.get('repo'))}/issues/{number(given.get('n'))}/comments", body={"body": words(given.get("text"), "text", 60000)}, method="POST")
    elif do == "state":
        if type(given.get("open")) is not bool:
            raise ValueError("open: true or false")
        asked(f"{real(given.get('repo'))}/issues/{number(given.get('n'))}", body={"state": "open" if given["open"] else "closed"}, method="PATCH")
    elif do == "star":
        asked(f"user/starred/{real(given.get('repo')).removeprefix('repos/')}", method="PUT" if given.get("on") is True else "DELETE")
    elif do == "read":
        asked(f"notifications/threads/{number(given.get('id'))}", method="PATCH")
    elif do == "read-all":
        asked("notifications", method="PUT")
    else:
        raise ValueError("there's no such change")
    return {"ok": True}
