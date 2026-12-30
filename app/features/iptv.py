"""Live TV: your M3U playlists' channels and ViniPlay's (viniplay.py), kept 10
minutes, and every address a channel uses signed, so it plays through adlerOS."""
import hashlib
import hmac
import json
import re
import threading
import time
import urllib.parse
import urllib.request

from core.config import DATA, SESSION_SECRET
from core.util import write_private
from features import viniplay
from features.files import locate
from features.outside import open_outside



# Live TV: channels from your M3U playlists (an address, or a .m3u file in
# your storage), played in adlerOS. A channel's stream and its logo come
# through here (IPTV streams are rarely HTTPS and never allow another
# page): a playlist's addresses are rewritten to /api/iptv/via, each signed,
# so this relays only what your playlists name, never an address of the
# page's choosing. What came from the internet is signed as such (o=1), and
# then can't be on your own network (features/outside.py).
IPTV_FILE = DATA / "iptv.json"
IPTV_CACHE_SECONDS = 600
_iptv = {"at": 0.0, "key": None, "channels": [], "errors": [], "lock": threading.Lock()}
IPTV_UA = "Mozilla/5.0 (adlerOS Live TV)"


def iptv_settings():
    try:
        got = json.loads(IPTV_FILE.read_text())
    except (OSError, ValueError):
        got = {}
    lists = [x for x in got.get("playlists") or [] if isinstance(x, dict) and isinstance(x.get("url"), str)]
    favs = [x for x in got.get("favorites") or [] if isinstance(x, str)]
    return {"playlists": lists, "favorites": favs}


def iptv_save(settings):
    write_private(IPTV_FILE, json.dumps(settings))
    _iptv["at"] = 0.0


def iptv_sign(url, outside=False):
    return hmac.new(SESSION_SECRET, (b"iptv:outside:" if outside else b"iptv:") + url.encode(), hashlib.sha256).hexdigest()[:32]


def iptv_via(url, kind="s", outside=False):
    return f"/api/iptv/via?k={kind}{'&o=1' if outside else ''}&u={urllib.parse.quote(url, safe='')}&s={iptv_sign(url, outside)}"


def iptv_fetch(url, timeout=20, outside=False):
    """(response, whether it came from the internet)"""
    req = urllib.request.Request(url, headers={"User-Agent": IPTV_UA, "Accept": "*/*"})
    return open_outside(req, timeout, outside)


def iptv_read_list(source):
    """A playlist's text, from an address or a .m3u in your storage, and
    whether it came from the internet."""
    if source.startswith("/user/"):
        _, real = locate(source)
        if not real or not real.is_file():
            raise OSError(f"{source}: no such file")
        return real.read_text(errors="replace")[:20_000_000], False
    r, outside = iptv_fetch(source, timeout=30)
    with r:
        return r.read(20_000_000).decode("utf-8", "replace"), outside


def iptv_parse(text, list_name):
    """[{id, name, logo, group, url}] from an M3U's #EXTINF lines."""
    out, meta = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            name = line.rsplit(",", 1)[-1].strip() if "," in line else attrs.get("tvg-name", "")
            meta = {"name": name or attrs.get("tvg-name") or "Channel", "tvg": attrs.get("tvg-id", ""), "logo": attrs.get("tvg-logo", ""),
                    "group": (attrs.get("group-title") or "").split(";")[0].strip() or list_name}
        elif line and not line.startswith("#") and meta is not None:
            if re.match(r"https?://", line):
                cid = hashlib.sha1(line.encode()).hexdigest()[:16]
                out.append({"id": cid, **meta, "url": line})
            meta = None
    return out


def iptv_channels(again=False):
    settings = iptv_settings()
    key = json.dumps([settings["playlists"], viniplay.viniplay()])
    with _iptv["lock"]:
        if not again and _iptv["key"] == key and time.monotonic() - _iptv["at"] < IPTV_CACHE_SECONDS:
            return _iptv["channels"], _iptv["errors"]
        channels, errors, seen = [], [], set()
        if viniplay.connected():
            try:
                for c in viniplay.channels(iptv_parse, again):
                    if c["id"] not in seen:
                        seen.add(c["id"])
                        channels.append({**c, "guide": True})
            except (OSError, ValueError) as e:
                errors.append(f"ViniPlay: {str(e)[:200]}")
        for pl in settings["playlists"]:
            try:
                text, outside = iptv_read_list(pl["url"])
                for c in iptv_parse(text, pl.get("name") or "Channels"):
                    if c["id"] not in seen:
                        seen.add(c["id"])
                        channels.append({**c, "outside": outside})
            except (OSError, ValueError) as e:
                errors.append(f"{pl.get('name') or pl['url']}: {str(e)[:120]}")
        _iptv.update(at=time.monotonic(), key=key, channels=channels, errors=errors)
        return channels, errors


def iptv_channel(cid):
    """One channel by its id, of those with a guide (ViniPlay's)."""
    return next((c for c in iptv_channels()[0] if c["id"] == cid and c.get("guide")), None)


def iptv_rewrite(text, base, outside):
    """An HLS playlist with every address in it through /api/iptv/via."""
    def via(uri):
        return iptv_via(urllib.parse.urljoin(base, uri.strip()), outside=outside)
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(via(s))
        elif s.startswith("#") and 'URI="' in s:
            out.append(re.sub(r'URI="([^"]+)"', lambda m: f'URI="{via(m[1])}"', line))
        else:
            out.append(line)
    return "\n".join(out) + "\n"
