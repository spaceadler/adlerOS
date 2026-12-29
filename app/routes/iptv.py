"""Live TV: the channels in your M3U playlists, favorites, and every
address a channel needs (its playlist, segments, logo) passed through here,
signed, so the page plays only from adlerOS."""
import hmac
import re
import urllib.error

from web.router import get, post

from features.iptv import (iptv_channels, iptv_fetch, iptv_rewrite, iptv_save, iptv_settings, iptv_sign,
                           iptv_via)

CHANGE = 64 * 1024


@get("/api/iptv/settings")
def settings(req):
    return req.send_json(200, iptv_settings())


@get("/api/iptv/channels")
def channels(req):
    found, errors = iptv_channels(again=req.arg("again") == "1")
    return req.send_json(200, {"channels": [{**{k: c[k] for k in ("id", "name", "group")},
                                             "logo": iptv_via(c["logo"], "i", c["outside"]) if re.match(r"https?://", c["logo"]) else "",
                                             "play": iptv_via(c["url"], outside=c["outside"])} for c in found], "errors": errors})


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
