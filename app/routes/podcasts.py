"""Podcasts (and Books' audiobooks): from Audiobookshelf when it's
connected, else the files in your Media folder. The library, a show or a
book, its cover and sound, search and subscribing, where you got to."""
import functools
import re
import urllib.error

from web.router import get, post

from core.config import ICON_CSP
from features.audiobookshelf import (ABS_EP_RE, ABS_FILE_RE, ABS_ID_RE, abs_download, abs_error,
                                     abs_feed_episodes, abs_item, abs_json, abs_library, abs_open, abs_play,
                                     abs_subscribe, abs_sync, pods_text)
from features.podcasts_local import (pods_connect, pods_cover, pods_local, pods_local_file, pods_local_item,
                                     pods_local_library, pods_local_play, pods_progress_set, pods_status)
from web.upstream import content_type

CHANGE = 64 * 1024

ABS_ERRORS = (urllib.error.HTTPError, OSError, ValueError, LookupError)


@get("/api/podcasts/status")
def status(req):
    return req.send_json(200, pods_status())


@get("/api/podcasts/library")
def library(req):
    if req.arg("source") != "local" and pods_status().get("ok"):
        try:
            return req.send_json(200, {"source": "abs", **abs_library()})
        except ABS_ERRORS as e:
            return req.send_json(502, {"error": abs_error(e)})
    return req.send_json(200, {"source": "local", **pods_local_library()})


@get("/api/podcasts/item")
def item(req):
    item_id = req.arg("id")
    if ABS_ID_RE.match(item_id):
        try:
            return req.send_json(200, abs_item(item_id))
        except ABS_ERRORS as e:
            return req.send_json(404 if isinstance(e, urllib.error.HTTPError) and e.code == 404 else 502, {"error": abs_error(e)})
    found = pods_local_item(item_id)
    return req.send_json(200, found) if found else req.send_json(404, {"error": "no such book or podcast"})


@get("/api/podcasts/cover")
def cover(req):
    try:
        width = max(64, min(1200, int(req.arg("w") or 400)))
    except ValueError:
        width = 400
    found = pods_cover(req.arg("id"), width)
    if not found:
        return req.send(404, b"no picture")
    return req.send(200, found[1], found[0], [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)


@get("/api/podcasts/file")
def file(req):
    real = pods_local_file(req.arg("id"), req.arg("f"))
    if not real:
        return req.send(404, b"no such file")
    return req.send_file_stream(real, inline=True)


@get("/api/podcasts/abs")
def sound(req):
    """A book's or an episode's sound from Audiobookshelf, as it sends it (Range too: seeking)."""
    path = req.arg("path")
    if not ABS_FILE_RE.match(path):
        return req.send(400, b"not a book's file")
    try:
        r = abs_open(path, headers={"Range": req.headers["Range"]} if req.headers.get("Range") else None, timeout=60)
    except LookupError:
        return req.send(409, b"Audiobookshelf isn't connected")
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code in (404, 416) else 502, b"")
    except OSError:
        return req.send(502, b"can't reach Audiobookshelf")
    with r:
        ctype = content_type(r, "audio/mpeg")
        if not ctype.startswith(("audio/", "video/")):
            ctype = "application/octet-stream"
        req.pass_on(r, ctype, status=r.status, copy=("Content-Length", "Content-Range", "Accept-Ranges"))


@get("/api/podcasts/search")
def search(req):
    term = req.arg("q").strip()[:200]
    if not term:
        return req.send_json(200, {"results": []})
    try:
        found = abs_json("search/podcast", {"term": term}, timeout=30)
    except ABS_ERRORS as e:
        return req.send_json(502, {"error": abs_error(e)})
    rows = found if isinstance(found, list) else found.get("results") or []
    return req.send_json(200, {"results": [{"title": r.get("title") or "", "author": r.get("artistName") or "", "feedUrl": r.get("feedUrl") or "",
                                            "cover": r.get("cover") or "", "genres": r.get("genres") or [], "count": r.get("trackCount") or 0,
                                            "description": pods_text(r.get("descriptionPlain") or r.get("description"))[:600]}
                                           for r in rows if r.get("feedUrl")]})


@get("/api/podcasts/feed")
def feed(req):
    item_id = req.arg("id")
    if not ABS_ID_RE.match(item_id):
        return req.send_json(404, {"error": "only Audiobookshelf's podcasts have feeds here"})
    try:
        _, eps = abs_feed_episodes(item_id)
    except ABS_ERRORS as e:
        return req.send_json(502, {"error": str(e) if isinstance(e, ValueError) else abs_error(e)})
    return req.send_json(200, {"episodes": eps})


# ------------------------------------------------------------ changes

class Show:
    """What a change is about: a book or a show (id), maybe one episode
    (ep), on Audiobookshelf or in your files."""
    def __init__(self, body):
        self.id = str(body.get("id") or "")
        self.ep = str(body.get("ep") or "")
        self.on_abs = bool(ABS_ID_RE.match(self.id))
        self.body = body

    def num(self, key):
        value = self.body.get(key)
        return float(value or 0) if isinstance(value, (int, float)) else 0.0


def change(answer):
    """A change to a book or a show: its episode checked first, and what
    goes wrong said the same way for each."""
    @functools.wraps(answer)
    def changing(req):
        show = Show(req.body)
        if show.on_abs and show.ep and not ABS_EP_RE.match(show.ep):
            return req.send_json(400, {"error": "ep: not an episode"})
        try:
            return answer(req, show)
        except LookupError as e:
            return req.send_json(404, {"error": str(e).strip("'") if not show.on_abs else abs_error(e)})
        except urllib.error.HTTPError as e:
            return req.send_json(502, {"error": abs_error(e)})
        except ValueError as e:
            return req.send_json(400, {"error": str(e)})
        except OSError as e:
            return req.send_json(502, {"error": abs_error(e)})
    return changing


@post("/api/podcasts/connect", body=CHANGE)
@change
def connect(req, show):
    token = str(req.body.get("token") or "").strip()
    if len(token) > 4096 or re.search(r"\s", token):
        return req.send_json(400, {"error": "That doesn't look like a key"})
    return req.send_json(200, pods_connect(token))


@post("/api/podcasts/play", body=CHANGE)
@change
def play(req, show):
    return req.send_json(200, abs_play(show.id, show.ep) if show.on_abs else pods_local_play(show.id, show.ep))


def where_you_are(req, show, close):
    t, d = max(0.0, show.num("t")), max(0.0, show.num("d"))
    if show.on_abs:
        abs_sync(show.id, show.ep, str(req.body.get("session") or ""), t, d, show.num("listened"), close=close)
    elif show.id in pods_local()[1] and (not show.ep or pods_local_file(show.id, show.ep)):
        pods_progress_set(f"{show.id}|{show.ep}", t=round(t, 1), d=round(d, 1), done=bool(d and t >= d - 2), hide=False)
    else:
        return req.send_json(404, {"error": "no such book"})
    return req.send_json(200, {"ok": True})


@post("/api/podcasts/sync", body=CHANGE)
@change
def sync(req, show):
    return where_you_are(req, show, close=False)


@post("/api/podcasts/close", body=CHANGE)
@change
def close(req, show):
    return where_you_are(req, show, close=True)


@post("/api/podcasts/played", body=CHANGE)
@change
def played(req, show):
    done = bool(req.body.get("done"))
    if show.on_abs:
        progress = {"isFinished": True} if done else {"isFinished": False, "currentTime": 0, "progress": 0}
        abs_json(f"me/progress/{show.id}" + (f"/{show.ep}" if show.ep else ""), body=progress, method="PATCH")
    elif show.id in pods_local()[1]:
        pods_progress_set(f"{show.id}|{show.ep}", done=done, hide=False, **({} if done else {"t": 0}))
    else:
        return req.send_json(404, {"error": "no such book"})
    return req.send_json(200, {"ok": True})


@post("/api/podcasts/hide", body=CHANGE)
@change
def hide(req, show):
    # Out of Continue: Audiobookshelf by its progress's id.
    if show.on_abs:
        pid = str(req.body.get("pid") or "")
        if not re.fullmatch(r"[0-9a-f-]{36}", pid):
            return req.send_json(400, {"error": "pid: not an id"})
        abs_json(f"me/progress/{pid}/remove-from-continue-listening")
    elif show.id in pods_local()[1]:
        pods_progress_set(f"{show.id}|{show.ep}", hide=True)
    return req.send_json(200, {"ok": True})


@post("/api/podcasts/subscribe", body=CHANGE)
@change
def subscribe(req, show):
    url = str(req.body.get("feedUrl") or "").strip()
    if not re.fullmatch(r"https?://[^\s\"'<>]{4,2000}", url):
        return req.send_json(400, {"error": "feedUrl: a feed's address"})
    lib = str(req.body.get("library") or "") or None
    if lib and not ABS_ID_RE.match(lib):
        return req.send_json(400, {"error": "library: not an id"})
    return req.send_json(200, abs_subscribe(url, lib))


@post("/api/podcasts/checknew", body=CHANGE)
@change
def check_new(req, show):
    if not show.on_abs:
        return req.send_json(400, {"error": "Only Audiobookshelf looks for new episodes"})
    got = abs_json(f"podcasts/{show.id}/checknew", {"limit": 5}, timeout=90)
    return req.send_json(200, {"found": len(got.get("episodes") or [])})


@post("/api/podcasts/download", body=CHANGE)
@change
def download(req, show):
    urls = req.body.get("urls")
    if not show.on_abs or not isinstance(urls, list) or not 0 < len(urls) <= 100 or not all(isinstance(u, str) and len(u) < 2100 for u in urls):
        return req.send_json(400, {"error": "urls: the episodes' addresses"})
    return req.send_json(200, {"queued": abs_download(show.id, urls)})
