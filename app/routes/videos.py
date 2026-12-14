"""Videos: films, series and documentaries from Jellyfin (where you
stopped, what's next), a film's sound and picture as Jellyfin has it, and
its posters; without Jellyfin, the video files in your Media folders."""
import functools
import re
import time
import urllib.error

from web.router import get, post

from features.videos import (JF_ID_RE, VIDEOS_CACHE, jf_detail, jf_error, jf_home, jf_library, jf_open,
                             jf_search, videos_connect, videos_local, videos_progress_set, videos_status)
from web.upstream import content_type


def jellyfin(answer):
    """A route that asks Jellyfin: what goes wrong there, said the same way."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except LookupError:
            return req.send_json(409, {"error": "Jellyfin isn't connected", "status": videos_status()})
        except urllib.error.HTTPError as e:
            return req.send_json(502 if e.code not in (404,) else 404, {"error": jf_error(e)})
        except (OSError, ValueError) as e:
            return req.send_json(502, {"error": jf_error(e)})
    return asking


@get("/api/videos/status")
def status(req):
    return req.send_json(200, videos_status())


@get("/api/videos/local")
def local(req):
    return req.send_json(200, {"folders": videos_local()})


@get("/api/videos/home")
@jellyfin
def home(req):
    return req.send_json(200, jf_home())


@get("/api/videos/library")
@jellyfin
def library(req):
    if not JF_ID_RE.match(req.arg("id")):
        return req.send_json(404, {"error": "no such library"})
    return req.send_json(200, jf_library(req.arg("id"), max(0, int(req.arg("start") or 0)), req.arg("sort")))


@get("/api/videos/item")
@jellyfin
def item(req):
    if not JF_ID_RE.match(req.arg("id")):
        return req.send_json(404, {"error": "no such video"})
    return req.send_json(200, jf_detail(req.arg("id")))


@get("/api/videos/search")
@jellyfin
def search(req):
    return req.send_json(200, jf_search(req.arg("q")))


@get("/api/videos/stream")
def stream(req):
    """A film from Jellyfin as it is (no transcoding: the Pi can't), Range
    and all, so the player can seek."""
    item_id = req.arg("id")
    if not JF_ID_RE.match(item_id or ""):
        return req.send(404, b"")
    try:
        r = jf_open(f"/Videos/{item_id}/stream", {"static": "true"}, headers={"Range": req.headers["Range"]} if req.headers.get("Range") else None, timeout=60)
    except LookupError:
        return req.send(409, b"Jellyfin isn't connected")
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code in (404, 416) else 502, b"")
    except OSError:
        return req.send(502, b"can't reach Jellyfin")
    with r:
        ctype = content_type(r, "video/mp4")
        if not ctype.startswith(("video/", "audio/")):
            ctype = "application/octet-stream"
        req.pass_on(r, ctype, status=r.status, copy=("Content-Length", "Content-Range", "Accept-Ranges"))


@get("/api/videos/image")
def image(req):
    """A poster or a still, kept here a week (Jellyfin's are the same until it
    rescans). kind=backdrop: the wide picture behind it (TV mode's top
    shelf), else its poster."""
    item_id = req.arg("id")
    if not JF_ID_RE.match(item_id or ""):
        return req.send(404, b"")
    w = {"600": 600, "1200": 1200, "1920": 1920}.get(req.arg("w"), 300)
    back = req.arg("kind") == "backdrop"
    cached = VIDEOS_CACHE / f"{item_id}-{'b' if back else ''}{w}.jpg"
    try:
        if cached.is_file() and time.time() - cached.stat().st_mtime < 7 * 86400:
            return req.send(200, cached.read_bytes(), "image/jpeg", [("Cache-Control", "private, max-age=86400")])
        data = None
        for kind in (["Backdrop", "Primary"] if back else ["Primary"]):
            try:
                with jf_open(f"/Items/{item_id}/Images/{kind}", {"maxWidth": w, "quality": 85, "format": "Jpg"}, timeout=30) as r:
                    data = r.read(8 * 1024 * 1024)
                break
            except urllib.error.HTTPError as e:
                if e.code != 404 or kind == "Primary":
                    raise
    except (LookupError, urllib.error.HTTPError, OSError):
        return req.send(404, b"")
    VIDEOS_CACHE.mkdir(parents=True, exist_ok=True)
    try:
        cached.write_bytes(data)
    except OSError:
        pass
    return req.send(200, data, "image/jpeg", [("Cache-Control", "private, max-age=86400")])


@post("/api/videos/connect")
def connect(req):
    token = str(req.body.get("token") or "").strip()
    if len(token) > 200 or not re.fullmatch(r"[A-Za-z0-9_-]*", token):
        return req.send_json(400, {"error": "That doesn't look like a Jellyfin key."})
    return req.send_json(200, videos_connect(token))


@post("/api/videos/progress")
def progress(req):
    try:
        got = videos_progress_set(str(req.body.get("id") or ""), req.body.get("pos"), req.body.get("dur"), bool(req.body.get("done")))
    except LookupError:
        return req.send_json(409, {"error": "Jellyfin isn't connected"})
    except (urllib.error.HTTPError, OSError, ValueError) as e:
        return req.send_json(502, {"error": jf_error(e)})
    return req.send_json(200 if got.get("ok") else 404, got)
