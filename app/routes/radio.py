"""Music's radio: the stations (added from a file's text, a file in your
storage or an address; renamed, reordered, removed), each one's logo and
what's on, and its sound passed through, so the page plays only from here."""
import time
import urllib.error

from web.router import get, post

from features.files import locate
from features.iptv import iptv_via
from features.radio import (RADIO_FILE_TYPES, _radio_lock, _radio_now, radio_add, radio_open, radio_parse,
                            radio_save, radio_stations, radio_title, radio_url)
from features.radio_logos import radio_listed, radio_logo_file, radio_logo_forget, radio_logos_soon

CHANGE = 2 * 1024 * 1024  # station files' text, read in the page


@get("/api/music/stations")
def stations(req):
    # looking: logos are being looked for (Music asks again soon).
    looking = radio_logos_soon()
    return req.send_json(200, {"stations": radio_listed(), "looking": looking})


@get("/api/music/station/")
def station(req):
    """/api/music/station/<id>/now, /logo, /check or /stream."""
    sid, _, part = req.rest.partition("/")
    st = next((x for x in radio_stations() if x["id"] == sid), None)
    if not st:
        return req.send_json(404, {"error": "no such station"})
    if part == "now":
        now = _radio_now.get(sid) or {}
        return req.send_json(200, {"title": now.get("title") if time.time() - now.get("at", 0) < 600 else None})
    if part == "logo":
        path, ctype = radio_logo_file(sid)
        if not path:
            return req.send(404, b"no logo")
        # Asked for by its version (?v=), so it can be kept a long time.
        return req.send(200, path.read_bytes(), ctype, [("Cache-Control", "private, max-age=2592000")], csp="default-src 'none'; sandbox")
    if part == "check":
        return check(req, st)
    if part == "stream":
        return stream(req, sid, st)
    return req.send_json(404, {"error": "not found"})


def check(req, st):
    """Why one didn't play: an HLS stream (the browser's to play), or the station's answer."""
    try:
        r, at = radio_open(st["url"])
        r.close()
        return req.send_json(200, {"ok": True, "at": at})
    except LookupError as e:
        # Through Live TV's relay, signed: the page plays sound only from here.
        return req.send_json(200, {"ok": False, "hls": iptv_via(e.args[0], outside=e.args[1])})
    except urllib.error.HTTPError as e:
        return req.send_json(200, {"ok": False, "error": f"the station said {e.code}"})
    except (OSError, ValueError) as e:
        return req.send_json(200, {"ok": False, "error": f"can't reach it ({e})"})


def stream(req, sid, st):
    try:
        r, _ = radio_open(st["url"])
    except LookupError as e:
        # An HLS stream: the browser plays it itself, if it can.
        return req.send_json(415, {"error": "an HLS stream", "hls": iptv_via(e.args[0], outside=e.args[1])})
    except urllib.error.HTTPError as e:
        return req.send_json(502, {"error": f"the station said {e.code}"})
    except (OSError, ValueError) as e:
        return req.send_json(502, {"error": f"can't reach the station ({e})"})
    with r:
        ctype = (r.headers.get("Content-Type") or "audio/mpeg").split(";")[0].strip().lower()
        if not ctype.startswith(("audio/", "application/ogg", "video/")):
            ctype = "audio/mpeg"
        try:
            every = int(r.headers.get("icy-metaint") or 0)
        except ValueError:
            every = 0
        req.send_response(200)
        req.send_header("Content-Type", ctype)
        req.send_header("Cache-Control", "no-store")
        req.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        req.send_header("X-Content-Type-Options", "nosniff")
        req.send_header("Connection", "close")
        req.end_headers()
        if req.command == "HEAD":
            return
        # The sound to the browser; every so many bytes (icy-metaint) a
        # block of what's on now, kept here and left out of the sound.
        try:
            while True:
                if every:
                    audio = r.read(every)
                    if not audio:
                        break
                    req.wfile.write(audio)
                    size = r.read(1)
                    if not size:
                        break
                    meta = r.read(size[0] * 16) if size[0] else b""
                    title = radio_title(meta) if meta else None
                    if title is not None:
                        _radio_now[sid] = {"title": title, "at": time.time()}
                else:
                    chunk = r.read(32 * 1024)
                    if not chunk:
                        break
                    req.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


@post("/api/music/stations", body=CHANGE)
def change_stations(req):
    """Stations added (from files' text, a file in your storage, an
    address), renamed, reordered or removed."""
    body = req.body
    if "remove" in body:
        with _radio_lock:
            stations = radio_stations()
            kept = [x for x in stations if x["id"] != body["remove"]]
            radio_save(kept)
        if len(kept) < len(stations):
            radio_logo_forget(body["remove"])
        return req.send_json(200 if len(kept) < len(stations) else 404, {"stations": radio_listed(kept)})
    if "rename" in body:
        name = str(body.get("name") or "").strip()[:80]
        if not name:
            return req.send_json(400, {"error": "a name"})
        with _radio_lock:
            stations = radio_stations()
            for x in stations:
                if x["id"] == body["rename"]:
                    x["name"] = name
            radio_save(stations)
        radio_logo_forget(body["rename"], logo=False)
        return req.send_json(200, {"stations": radio_listed(stations), "looking": radio_logos_soon()})
    if "order" in body and isinstance(body["order"], list):
        with _radio_lock:
            stations = radio_stations()
            rank = {sid: i for i, sid in enumerate(body["order"]) if isinstance(sid, str)}
            stations.sort(key=lambda x: rank.get(x["id"], len(rank)))
            radio_save(stations)
        return req.send_json(200, {"stations": radio_listed(stations)})
    found, problems = [], []
    for f in body.get("files") or []:
        if not isinstance(f, dict) or not isinstance(f.get("text"), str):
            continue
        name = str(f.get("name") or "")[:200]
        try:
            got = radio_parse(f["text"][:256 * 1024], name)
        except ValueError as e:
            problems.append(f"{name}: {e}")
            continue
        if not got:
            problems.append(f"{name}: no station's address in it")
        found += got
    if isinstance(body.get("path"), str):
        place, real = locate(body["path"])
        if not real or not real.is_file() or real.suffix.lower() not in RADIO_FILE_TYPES:
            return req.send_json(404, {"error": "no such station file"})
        try:
            if real.stat().st_size > 256 * 1024:
                raise ValueError("too big for a station's file")
            got = radio_parse(real.read_text("utf-8", "replace"), real.name)
        except (OSError, ValueError) as e:
            return req.send_json(400, {"error": str(e)})
        if not got:
            return req.send_json(400, {"error": f"{real.name} has no station's address in it"})
        found += got
    if body.get("url") is not None:
        url = radio_url(str(body.get("url")))
        if not url:
            return req.send_json(400, {"error": "an http:// or https:// address"})
        found.append((str(body.get("name") or "").strip()[:80], url))
    if not found:
        return req.send_json(400, {"error": "; ".join(problems) or "no stations in that"})
    added, already = radio_add(found)
    # Already there: the ones a file named, for playing straight away.
    urls = [u for _, u in found]
    listed = radio_listed()
    named = [x for x in listed if x["url"] in urls]
    return req.send_json(200, {"added": added, "already": already, "stations": listed, "named": named, "problems": problems,
                               "looking": radio_logos_soon()})
