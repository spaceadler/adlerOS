"""Documents with Paperless: what's asked of its API with the token (which
stays here), a list's filters, files sent to it to read."""
import json
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request

from core.config import HOMELAB_MODE
from core.settings import install_setting
from features.apps import installed_apps



# Documents: your papers as Paperless-ngx has them (titles, correspondents,
# types, tags, dates, the words it read in them), through its API with
# PAPERLESS_TOKEN (Paperless: My Profile, API Auth Token). The files in
# storage/Documents are only numbers (0000001.pdf): the rest is in
# Paperless's database. The page never sees the token. Paperless is at
# PAPERLESS_URL, else this machine's Tailscale address and its port.
PAPERLESS_ORDER = ("created", "-created", "added", "-added", "title", "-title", "correspondent__name", "-correspondent__name",
                   "archive_serial_number", "-archive_serial_number", "page_count", "-page_count")
PAPERLESS_LIST_FIELDS = "id,title,correspondent,document_type,tags,created,added,page_count,mime_type,archive_serial_number,original_file_name,notes"
UPLOAD_PAPERLESS_LIMIT = 200 * 1024 * 1024
_paperless = {"version": None}


def paperless():
    """(url, token), or (url or None, None) when there's no token."""
    url = install_setting("PAPERLESS_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] in ("paperless-ngx", "paperless")), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    return url, install_setting("PAPERLESS_TOKEN") or None


def paperless_open(path, query=None, data=None, method="GET", headers=None, timeout=30):
    url, token = paperless()
    if not url or not token:
        raise LookupError("not set up")
    # The newest API it speaks (it says, once asked): without, Paperless answers as its first.
    accept = "application/json" + (f"; version={_paperless['version']}" if _paperless["version"] else "")
    request = urllib.request.Request(f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query, doseq=True)}" if query else ""),
                                     data=data, method=method, headers={"Authorization": f"Token {token}", "Accept": accept, **(headers or {})})
    r = urllib.request.urlopen(request, timeout=timeout)
    if not _paperless["version"] and (r.headers.get("X-Api-Version") or "").isdigit():
        _paperless["version"] = r.headers["X-Api-Version"]
    return r


def paperless_post_file(name, data):
    """A file for Paperless to read: (status, reply), the reply with its task's id."""
    boundary = secrets.token_hex(16)
    quoted = name.replace('"', "_").replace("\r", "_").replace("\n", "_")
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{quoted}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    try:
        with paperless_open("documents/post_document/", data=body, method="POST", timeout=120,
                            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}) as r:
            task = json.loads(r.read() or b'""')
    except LookupError:
        return 409, {"error": "Documents isn't set up"}
    except urllib.error.HTTPError as e:
        return (e.code if e.code in (400, 401, 403, 413) else 502), {"error": f"Paperless said {e.code}"}
    except OSError as e:
        return 502, {"error": f"can't reach Paperless ({e})"}
    return 200, {"ok": True, "task": task}


def paperless_json(path, query=None, body=None, method="GET"):
    data = json.dumps(body).encode() if body is not None else None
    with paperless_open(path, query, data, method, {"Content-Type": "application/json"} if data else None) as r:
        return json.loads(r.read())


def paperless_all(path):
    """Every one of a list (tags, correspondents…), page by page."""
    out, page = [], 1
    while page <= 50:
        got = paperless_json(path, {"page": page, "page_size": 250})
        out += got.get("results") or []
        if not got.get("next"):
            break
        page += 1
    return out


KINDS = {"tag": "tags", "correspondent": "correspondents", "type": "document_types"}
TITLE = 128  # letters, as many as Paperless keeps


def paperless_do(path, body=None, method="POST"):
    """A change; what Paperless answers to it isn't needed."""
    with paperless_open(path, None, json.dumps(body).encode() if body is not None else None, method, {"Content-Type": "application/json"} if body is not None else None) as r:
        r.read()


def number(value):
    if type(value) is not int or not 0 < value < 10 ** 9:
        raise ValueError("expected a number")
    return value


def line(value):
    text = value.strip() if isinstance(value, str) else ""
    if not text or len(text) > TITLE or re.search(r"[\x00-\x1f]", text):
        raise ValueError(f"a name, up to {TITLE} letters")
    return text


def document_facts(given):
    """What may be changed about a document, as Paperless takes it."""
    out = {}
    if "title" in given:
        out["title"] = line(given["title"])
    for key in ("correspondent", "document_type"):
        if key in given:
            out[key] = None if given[key] is None else number(given[key])
    if "tags" in given:
        if not isinstance(given["tags"], list) or len(given["tags"]) > 200:
            raise ValueError("tags: numbers")
        out["tags"] = [number(t) for t in given["tags"]]
    if "created" in given:
        if not isinstance(given["created"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", given["created"]):
            raise ValueError("created: a date")
        # A day by itself since its API's version 9; before that it had a field of its own.
        out["created" if int(_paperless["version"] or 0) >= 9 else "created_date"] = given["created"]
    if not out:
        raise ValueError("nothing to change")
    return out


def documents_change(given):
    """{do, …}: one change in Paperless."""
    do = given.get("do")
    if do == "edit":
        if not _paperless["version"]:
            documents_status()  # says which API it speaks
        paperless_do(f"documents/{number(given.get('id'))}/", document_facts(given), "PATCH")
    elif do == "delete":  # into Paperless's own trash
        paperless_do(f"documents/{number(given.get('id'))}/", method="DELETE")
    elif do in ("restore", "forget"):
        paperless_do("trash/", {"documents": [number(given.get("id"))], "action": "restore" if do == "restore" else "empty"})
    elif do in ("rename", "remove") and given.get("kind") in KINDS:  # a tag, a correspondent, a type
        path = f"{KINDS[given['kind']]}/{number(given.get('id'))}/"
        paperless_do(path, {"name": line(given.get("name"))}, "PATCH") if do == "rename" else paperless_do(path, method="DELETE")
    else:
        raise ValueError("no such change")


def documents_trash(page):
    """What was deleted, newest first, as Paperless keeps it for a while."""
    got = paperless_json("trash/", {"page": page, "page_size": 50})
    keep = PAPERLESS_LIST_FIELDS.split(",") + ["deleted_at"]
    return {"count": got.get("count", 0), "next": bool(got.get("next")), "results": [{k: d.get(k) for k in keep} for d in got.get("results") or []]}


def documents_status():
    url, token = paperless()
    out = {"url": url, "configured": bool(url and token)}
    if not url:
        return {**out, "error": "nopaperless"}
    if not token:
        return {**out, "error": "notoken"}
    try:
        got = paperless_json("documents/", {"page_size": 1, "fields": "id"})
        out.update(ok=True, count=got.get("count", 0), version=_paperless["version"])
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"paperless {e.code}"
    except (OSError, ValueError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def documents_query(query):
    """Only these of the page's query, each as Paperless wants it."""
    out = {"fields": PAPERLESS_LIST_FIELDS, "truncate_content": "true"}
    for k in ("page", "page_size", "ordering", "query", "title_content", "tags__id__all", "tags__id__in", "correspondent__id",
              "document_type__id", "is_in_inbox", "created__date__gte", "created__date__lte"):
        v = query.get(k, [None])[0]
        if v is None or v == "":
            continue
        if k in ("page", "page_size", "correspondent__id", "document_type__id") and not (v.isdigit() and 0 < int(v) <= (100 if k == "page_size" else 10 ** 9)):
            raise ValueError(f"{k}: a number")
        if k in ("tags__id__all", "tags__id__in") and not re.fullmatch(r"\d+(,\d+){0,30}", v):
            raise ValueError(f"{k}: numbers")
        if k == "ordering" and v not in PAPERLESS_ORDER:
            raise ValueError("ordering: not one Documents knows")
        if k == "is_in_inbox" and v not in ("true", "false"):
            raise ValueError("is_in_inbox: true or false")
        if k.startswith("created__") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError(f"{k}: a date")
        if k in ("query", "title_content") and len(v) > 300:
            raise ValueError(f"{k}: too long")
        out[k] = v
    if "query" in out:
        out.pop("fields")  # a search's hits come with Paperless's own (where it matched)
    return out
