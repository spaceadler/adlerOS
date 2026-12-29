"""Music's radio stations (data/radio-stations.json): added from a file
(M3U, PLS, a list of addresses) or an address, opened (following playlists, and HLS handed
to the browser), and what's on now from the stream's own titles."""
import ipaddress
import json
import re
import secrets
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from core.config import DATA
from core.util import write_private



# Music's stations from the internet (Klassik Radio, a BBC one…): the ones you
# added, from a station's playlist file (.m3u, .m3u8, .pls, Kodi's .strm) or
# its address, in data/radio-stations.json. Played through here: a playlist
# address is followed to its stream, an http:// one plays on an https:// page,
# and what's on now (Icecast and Shoutcast say, in the stream) is kept, for
# the bar and the lock screen.
RADIO_FILE = DATA / "radio-stations.json"
RADIO_MAX = 300
RADIO_FILE_TYPES = (".m3u", ".m3u8", ".pls", ".strm", ".txt")
RADIO_PLAYLIST_TYPES = ("audio/x-mpegurl", "audio/mpegurl", "application/x-mpegurl", "audio/x-scpls", "application/pls+xml", "text/plain")
RADIO_HLS_TYPES = ("application/vnd.apple.mpegurl",)
_radio_lock = threading.Lock()
_radio_now = {}  # station id -> {"title", "at"}


def radio_stations():
    try:
        data = json.loads(RADIO_FILE.read_text())
    except (OSError, ValueError):
        return []
    items = data.get("stations") if isinstance(data, dict) else None
    return [x for x in items or [] if isinstance(x, dict) and x.get("id") and x.get("url")]


def radio_save(stations):
    write_private(RADIO_FILE, json.dumps({"stations": stations[:RADIO_MAX]}, indent=1))


def radio_url(url):
    """An address a station can be at (http or https, a host), or None."""
    url = (url or "").strip().split()[0] if (url or "").strip() else ""
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    return url if parts.scheme in ("http", "https") and parts.hostname and len(url) <= 2000 else None


def radio_parse(text, name=""):
    """A station file's stations: [(name, url)]. An .m3u's #EXTINF titles
    them; a .pls its TitleN; otherwise (.strm, a bare address) the file's
    name does. An HLS stream's own playlist (#EXT-X-…) isn't a list of
    stations: its address is the station."""
    base = re.sub(r"[_]+", " ", Path(name).stem).strip() if name else ""
    if "#EXT-X-TARGETDURATION" in text or "#EXT-X-STREAM-INF" in text:
        raise ValueError("that's an HLS stream's own playlist, not a station's: add its web address instead")
    out = []
    if re.search(r"^\s*\[playlist\]", text, re.I | re.M) or re.search(r"^\s*File\d+\s*=", text, re.I | re.M):
        files, titles = {}, {}
        for line in text.splitlines():
            m = re.match(r"\s*(File|Title)(\d+)\s*=\s*(.*)", line, re.I)
            if m:
                (files if m.group(1).lower() == "file" else titles)[int(m.group(2))] = m.group(3).strip()
        for n in sorted(files):
            url = radio_url(files[n])
            if url:
                out.append((titles.get(n) or base, url))
        return out
    title = None
    for line in text.splitlines():
        line = line.strip().lstrip("﻿")
        if line.upper().startswith("#EXTINF"):
            title = line.split(",", 1)[1].strip() if "," in line else None
            continue
        if not line or line.startswith("#"):
            continue
        url = radio_url(line)
        if url:
            out.append((title or base, url))
        title = None
    return out


def radio_add(found):
    """New stations (name, url) after the ones there (one address only once):
    the ones added, and how many were there already."""
    with _radio_lock:
        stations = radio_stations()
        have = {x["url"] for x in stations}
        added = []
        for name, url in found:
            if url in have or len(stations) >= RADIO_MAX:
                continue
            host = urllib.parse.urlsplit(url).hostname or "A station"
            st = {"id": secrets.token_hex(6), "name": (name or host).strip()[:80] or host, "url": url, "added": int(time.time())}
            stations.append(st)
            added.append(st)
            have.add(url)
        radio_save(stations)
    return added, len(found) - len(added)


def _public(url):
    """Whether an address is out on the internet: not this machine, its
    network or the tailnet (a directory's entry could point anywhere)."""
    try:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return False
        found = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except (OSError, ValueError, UnicodeError):
        return False
    return bool(found) and all(ipaddress.ip_address(a[4][0].split("%")[0]).is_global for a in found)


def radio_may_lead(at, to):
    """A station on your own network may lead anywhere. One on the internet
    may not lead into your network. OSError if it does."""
    if _public(at) and not _public(to):
        raise urllib.error.URLError("the station leads to an address that isn't on the internet")


class _StationRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        radio_may_lead(req.full_url, newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_station_web = urllib.request.build_opener(_StationRedirects)


def radio_open(url, depth=0):
    """The station's stream, opened: (response, its address). A playlist
    address (.m3u, .pls) is read and its first station followed, three deep
    at most; an HLS one is said to be (the browser plays those itself)."""
    request = urllib.request.Request(url, headers={"User-Agent": "adlerOS radio", "Icy-MetaData": "1", "Accept": "*/*"})
    r = _station_web.open(request, timeout=20)
    ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    path = urllib.parse.urlsplit(r.geturl()).path.lower()
    if ctype in RADIO_HLS_TYPES or path.endswith(".m3u8") and ctype not in ("audio/mpeg", "audio/aac", "audio/aacp", "audio/ogg"):
        head = r.read(65536).decode("utf-8", "replace")
        if "#EXT-X-" in head or ctype in RADIO_HLS_TYPES:
            r.close()
            raise LookupError(r.geturl())
        r.close()
        return radio_follow(head, r.geturl(), depth)
    if ctype in RADIO_PLAYLIST_TYPES or path.endswith((".m3u", ".pls")):
        head = r.read(65536).decode("utf-8", "replace")
        r.close()
        return radio_follow(head, r.geturl(), depth)
    return r, r.geturl()


def radio_follow(text, at, depth):
    found = []
    try:
        found = radio_parse(text)
    except ValueError:
        raise LookupError(at)
    if not found or depth >= 3:
        raise OSError("the station's playlist names no stream")
    to = urllib.parse.urljoin(at, found[0][1])
    radio_may_lead(at, to)
    return radio_open(to, depth + 1)


def radio_title(meta):
    """StreamTitle='Artist - Song'; from an ICY metadata block."""
    m = re.search(rb"StreamTitle='(.*?)';", meta, re.S)
    if not m:
        return None
    raw = m.group(1)
    for enc in ("utf-8", "latin-1"):
        try:
            return raw.decode(enc).strip()[:200]
        except UnicodeDecodeError:
            continue
    return None
