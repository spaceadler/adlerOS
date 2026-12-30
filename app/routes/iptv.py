"""Live TV: the channels in your M3U playlists and in ViniPlay, with its
guide and its recordings, favorites, and every
address a channel needs (its playlist, segments, logo) passed through here,
signed, so the page plays only from adlerOS."""
import hmac
import re
import time
import urllib.error

from web.router import get, post

from features import iptv_sources, viniplay
from features.iptv import (iptv_channel, iptv_channels, iptv_fetch, iptv_rewrite, iptv_save, iptv_settings, iptv_sign,
                           iptv_via)

CHANGE = 64 * 1024


@get("/api/iptv/settings")
def settings(req):
    return req.send_json(200, {**iptv_settings(), "viniplay": viniplay.connected()})


@get("/api/iptv/channels")
def channels(req):
    found, errors = iptv_channels(again=req.arg("again") == "1")
    return req.send_json(200, {"channels": [{**{k: c[k] for k in ("id", "name", "group")},
                                             "logo": iptv_via(c["logo"], "i", c["outside"]) if re.match(r"https?://", c["logo"]) else f"/api/iptv/logo?id={c['id']}" if c.get("guide") and viniplay.LOGO.fullmatch(c["logo"]) else "",
                                             "play": iptv_via(c["url"], outside=c["outside"]), "guide": bool(c.get("guide"))} for c in found], "errors": errors})


def answered(req, find):
    """What ViniPlay says, or why it doesn't."""
    try:
        return req.send_json(200, find())
    except LookupError as e:
        return req.send_json(409, {"error": str(e.args[0]) if e.args else "ViniPlay isn't connected"})
    except FileNotFoundError:
        return req.send_json(404, {"error": "It isn't in ViniPlay any more."})
    except urllib.error.HTTPError as e:
        said = {401: "ViniPlay refused the login.", 403: "That login of ViniPlay's may not record.", 404: "It isn't in ViniPlay any more."}
        return req.send_json(404 if e.code == 404 else 502, {"error": said.get(e.code, f"ViniPlay said {e.code}.")})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)[:300]})
    except OSError:
        return req.send_json(502, {"error": "ViniPlay didn't answer."})


@get("/api/iptv/viniplay")
def viniplay_status(req):
    return req.send_json(200, viniplay.viniplay_status())


@post("/api/iptv/viniplay", body=CHANGE)
def viniplay_connect(req):
    """{user, password}: your login there, kept once it works; empty ones disconnect."""
    try:
        return req.send_json(200, viniplay.viniplay_connect(str(req.body.get("user") or "").strip(), str(req.body.get("password") or "")))
    except urllib.error.HTTPError as e:
        refused = e.code in (401, 403)
        return req.send_json(400 if refused else 502, {"error": "ViniPlay refused that login." if refused else f"ViniPlay said {e.code}."})
    except (LookupError, ValueError) as e:
        return req.send_json(409 if isinstance(e, LookupError) else 400, {"error": str(e.args[0])})
    except OSError:
        return req.send_json(502, {"error": "ViniPlay didn't answer. Is it running?"})


@get("/api/iptv/sources")
def sources(req):
    """The playlists and TV guides in ViniPlay, without their logins, and whether it's reading them."""
    return answered(req, iptv_sources.listed)


@post("/api/iptv/sources", body=CHANGE)
def change_sources(req):
    """{do: add, kind: m3u|epg, url, name}, {do: add, kind: xtream, server, user,
    password, name}, {do: remove, kind, id}, {do: move} your own playlists
    there, {do: again}: read them all."""
    do = iptv_sources.DO.get(req.body.get("do"))
    return answered(req, lambda: do(req.body)) if do else req.send_json(400, {"error": "do: add, remove, move or again"})


@get("/api/iptv/now")
def on_now(req):
    """{channel: [what's on, what's next]}, each [start, stop, title]."""
    now = int(time.time())
    return answered(req, lambda: {"now": now, "guide": viniplay.has_guide(), "on": {c["id"]: on for c in iptv_channels()[0] if c.get("guide") and (on := viniplay.now_and_next(c["tvg"], now))}})


@get("/api/iptv/logo")
def logo(req):
    """?id=: a channel's logo, from ViniPlay's own copy."""
    c = iptv_channel(req.arg("id"))
    try:
        if not c or not viniplay.LOGO.fullmatch(c["logo"]):
            return req.send(404, b"")
        with viniplay.opened(c["logo"], timeout=20) as r:
            kind, data = r.headers.get_content_type(), r.read(2 * 1024 * 1024)
    except (LookupError, ValueError, OSError):
        return req.send(404, b"")
    if not kind.startswith("image/") or kind == "image/svg+xml":
        return req.send(404, b"")
    return req.send(200, data, kind, [("Cache-Control", "private, max-age=86400")])


def times(req, most):
    first, last = int(req.arg("from") or time.time()), int(req.arg("to") or time.time() + 86400)
    if not 0 < last - first <= most:
        raise ValueError("from, then to")
    return first, last


@get("/api/iptv/guide")
def guide(req):
    """?ids=a,b&from=&to=: those channels' programs, [start, stop, title, about]."""
    def find():
        wanted, (first, last) = set(req.arg("ids").split(",")[:200]), times(req, 2 * 86400)
        return {"shows": {c["id"]: viniplay.shows(c["tvg"], first, last) for c in iptv_channels()[0] if c.get("guide") and c["id"] in wanted}}
    return answered(req, find)


@get("/api/iptv/guide/search")
def guide_search(req):
    """?q=: what's on now or later with those words in its name, the soonest first."""
    def find():
        words, now, found = req.arg("q").casefold().split(), int(time.time()), []
        if not words:
            return {"found": []}
        for c in iptv_channels()[0]:
            if c.get("guide"):
                found += [{"id": c["id"], "channel": c["name"], "show": p} for p in viniplay.shows(c["tvg"], now, now + 14 * 86400) if all(w in p[2].casefold() for w in words)]
        return {"found": sorted(found, key=lambda f: f["show"][0])[:100]}
    return answered(req, find)


@get("/api/iptv/recordings")
def recordings(req):
    def find():
        got, ids = viniplay.recordings(), {c["tvg"]: c["id"] for c in iptv_channels()[0] if c.get("guide")}
        for r in got["waiting"] + got["failed"] + got["done"]:
            r["on_channel"] = ids.get(r.pop("tvg"), "")
        return got
    return answered(req, find)


@post("/api/iptv/record", body=CHANGE)
def record(req):
    """{id, start, stop}: records that channel between two times (in seconds)."""
    def find():
        channel, start, stop = iptv_channel(str(req.body.get("id") or "")), req.body.get("start"), req.body.get("stop")
        if not channel:
            raise ValueError("Only a channel of ViniPlay's can be recorded.")
        if type(start) is not int or type(stop) is not int:
            raise ValueError("start and stop, in seconds")
        return viniplay.record(channel, start, stop)
    return answered(req, find)


@post("/api/iptv/recordings/change", body=CHANGE)
def recordings_change(req):
    """{do, id}: cancel or stop one that's waiting or running, forget a failed
    one, delete a finished one, or convert it so a browser can play it."""
    return answered(req, lambda: viniplay.change(str(req.body.get("do") or ""), req.body.get("id")))


@get("/api/iptv/recording")
def recording(req):
    """?id=: a recording's video, Range and all, so the player can seek."""
    try:
        r = viniplay.recording(int(req.arg("id") or 0), {"Range": req.headers["Range"]} if req.headers.get("Range") else None)
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code in (404, 416) else 502, b"")
    except (LookupError, ValueError, FileNotFoundError):
        return req.send(404, b"")
    except OSError:
        return req.send(502, b"ViniPlay didn't answer")
    with r:
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        req.pass_on(r, ctype if ctype.startswith("video/") else "application/octet-stream", status=r.status, copy=("Content-Length", "Content-Range", "Accept-Ranges"))


@get("/api/iptv/via")
def via(req):
    """One of a channel's addresses: an HLS playlist (its addresses
    rewritten), a segment, a stream or a logo, as it comes."""
    url, image, outside = req.arg("u"), req.arg("k") == "i", req.arg("o") == "1"
    if not re.match(r"https?://", url) or not hmac.compare_digest(req.arg("s"), iptv_sign(url, outside)):
        return req.send(403, b"")
    try:
        r, outside = iptv_fetch(url, 20, outside)
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code in (403, 404, 410) else 502, b"")
    except (OSError, ValueError):
        return req.send(502, b"the channel didn't answer")
    with r:
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if image:
            if not ctype.startswith("image/") or ctype == "image/svg+xml":
                return req.send(415, b"")
            data = r.read(2 * 1024 * 1024)
            req.send_response(200)
            req.send_header("Content-Type", ctype)
            req.send_header("Content-Length", str(len(data)))
            req.send_header("Cache-Control", "private, max-age=86400")
            req.send_header("X-Content-Type-Options", "nosniff")
            req.end_headers()
            req.wfile.write(data)
            return
        head = r.read(8)
        if head.startswith(b"#EXTM3U") or "mpegurl" in ctype:
            text = (head + r.read(4 * 1024 * 1024)).decode("utf-8", "replace")
            data = iptv_rewrite(text, r.geturl(), outside).encode()
            req.send_response(200)
            req.send_header("Content-Type", "application/vnd.apple.mpegurl")
            req.send_header("Content-Length", str(len(data)))
            req.send_header("Cache-Control", "no-store")
            req.end_headers()
            req.wfile.write(data)
            return
        req.send_response(200)
        req.send_header("Content-Type", ctype if ctype.startswith(("video/", "audio/")) else "video/mp2t")
        if r.headers.get("Content-Length"):
            req.send_header("Content-Length", r.headers["Content-Length"])
        req.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        req.send_header("X-Content-Type-Options", "nosniff")
        req.send_header("Cache-Control", "no-store")
        req.end_headers()
        try:
            req.wfile.write(head)
            while chunk := r.read(64 * 1024):
                req.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass


@post("/api/iptv/playlists", body=CHANGE)
def playlists(req):
    lists = req.body.get("playlists")
    if not isinstance(lists, list) or len(lists) > 20:
        return req.send_json(400, {"error": "playlists: a list"})
    clean = []
    for x in lists:
        url = str((x or {}).get("url") or "").strip()
        if not (re.fullmatch(r"https?://[^\s\"'<>\\]{1,1000}", url) or re.fullmatch(r"/user/[^\x00\n]{1,1000}\.m3u8?", url, re.I)):
            return req.send_json(400, {"error": f"{url[:80] or 'An empty one'}: an http(s):// address, or a .m3u file in your storage"})
        clean.append({"name": str(x.get("name") or "").strip()[:60], "url": url})
    iptv_save({**iptv_settings(), "playlists": clean})
    found, errors = iptv_channels(again=True)
    return req.send_json(200, {"ok": True, "count": len(found), "errors": errors})


@post("/api/iptv/favorite", body=CHANGE)
def favorite(req):
    cid = str(req.body.get("id") or "")
    if not re.fullmatch(r"[0-9a-f]{16}", cid):
        return req.send_json(400, {"error": "no such channel"})
    st = iptv_settings()
    favs = [f for f in st["favorites"] if f != cid] + ([cid] if req.body.get("on") else [])
    iptv_save({**st, "favorites": favs[-500:]})
    return req.send_json(200, {"ok": True, "favorites": favs})
