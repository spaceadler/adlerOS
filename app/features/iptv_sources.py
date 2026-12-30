"""Live TV's playlists and TV guides, kept in ViniPlay: added, read again and
taken out from adlerOS, so nobody needs ViniPlay's own page for it. Each is
looked into before it goes there. Reading them all can take ViniPlay minutes,
so that happens behind the page, which asks how far it is."""
import gzip
import io
import json
import re
import secrets
import threading
import urllib.error
import urllib.parse
import zlib

from features import viniplay
from features.files import locate
from features.iptv import iptv_channels, iptv_fetch, iptv_parse, iptv_read_list, iptv_save, iptv_settings

HOURS = 24  # ViniPlay reads each again that often: a guide only has the coming days
GUIDE_MOST = 200 * 1024 * 1024
LONGEST = 1200  # seconds for reading them all
LINK = re.compile(r"https?://[^\s\"'<>\\]{1,1000}")
FILES = {"m3u": re.compile(r"/user/[^\x00\n]{1,1000}\.m3u8?", re.I), "epg": re.compile(r"/user/[^\x00\n]{1,1000}\.xml(\.gz)?", re.I)}
# What's to be done there, in turn: when ViniPlay has read them all it writes its
# list back as it was before, so a change made meanwhile would be lost.
_lock, _work = threading.Lock(), {"on": False, "again": False, "error": "", "moved": {}, "moving": set(), "todo": []}


def shown(kind, s):
    """A source for the page: where it's from without the login that's often in its address."""
    path = str(s.get("path") or "")
    at = urllib.parse.urlsplit(path) if path.startswith(("http://", "https://")) else None
    return {"id": s["id"], "kind": kind, "name": s.get("name") or "", "type": s.get("type") or "", "where": f"{at.hostname or ''}{at.path}"[:200] if at else "A file you gave it",
            "ok": s.get("status") == "Success", "failed": s.get("status") == "Error", "says": re.sub(r"https?://\S+", "its address", str(s.get("statusMessage") or ""))[:200], "with": bool(s.get("isXcEpg")), "read": s.get("lastUpdated") or ""}


def kept():
    """ViniPlay's own list of them, addresses and all: never for the page."""
    got = viniplay.asked("/api/config", timeout=60).get("settings") or {}
    return {"m3u": [s for s in got.get("m3uSources") or [] if s.get("id")], "epg": [s for s in got.get("epgSources") or [] if s.get("id")]}


def listed():
    with _lock:
        working, error, todo = _work["on"], _work["error"], [name for name, _ in _work["todo"]]
    out = {"sources": [shown(kind, s) for kind, some in kept().items() for s in some], "working": working, "error": error, "waiting": todo, "own": len(iptv_settings()["playlists"])}
    if working:
        return out
    theirs = [c for c in iptv_channels()[0] if c.get("guide")]
    return {**out, "channels": len(theirs), "guided": sum(bool(viniplay.shows(c["tvg"], 0, 1 << 40)) for c in theirs)}


# ------------------------------------------------------------------ adding


def named_guide(text):
    """The TV guide a playlist names in its first line, or ""."""
    found = re.search(r'(?:x-tvg-url|url-tvg)="([^"]+)"', text.lstrip("\ufeff").split("\n", 1)[0])
    first = found[1].split(",")[0].strip() if found else ""
    return first if LINK.fullmatch(first) else ""


def looked(url):
    """A guide's beginning, to see that it is one. (whether it's packed)"""
    r, _ = iptv_fetch(url, timeout=30)
    with r:
        head = r.read(65536)
    packed = head[:2] == b"\x1f\x8b"
    if b"<tv" not in (zlib.decompressobj(31).decompress(head) if packed else head):
        raise ValueError("That isn't a TV guide. It takes an XMLTV address, often called EPG, ending in .xml or .xml.gz.")
    return packed


def file_of(kind, path):
    """(name, bytes) of a file in your storage, a packed guide unpacked."""
    _, real = locate(path)
    if not real or not real.is_file():
        raise ValueError(f"{path}: there's no such file.")
    if real.stat().st_size > GUIDE_MOST:
        raise ValueError("That file is too big.")
    data = real.read_bytes()
    if kind == "epg" and data[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
            data = f.read(GUIDE_MOST)
    if kind == "epg" and b"<tv" not in data[:65536]:
        raise ValueError("That isn't a TV guide (XMLTV).")
    return "source.m3u" if kind == "m3u" else "source.xml", data


def give(kind, name, file=None, **more):
    """Puts one into ViniPlay: its id there."""
    before = {s["id"] for s in kept()[kind]}
    fields = {"sourceType": kind, "name": name, "isActive": "true", "refreshHours": str(HOURS), "selectedGroups": "[]", "preDownloadLogos": "false", **more}
    edge = f"adleros{secrets.token_hex(12)}"
    parts = [f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    if file:
        parts += [f'--{edge}\r\nContent-Disposition: form-data; name="sourceFile"; filename="{file[0]}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode(), file[1], b"\r\n"]
    with viniplay.opened("/api/sources", "POST", raw=b"".join([*parts, f"--{edge}--\r\n".encode()]), headers={"Content-Type": f"multipart/form-data; boundary={edge}"}, timeout=60) as r:
        r.read()
    new = [s["id"] for s in kept()[kind] if s["id"] not in before]
    if not new:
        raise OSError("ViniPlay didn't keep it")
    return new[-1]


def playlist(url, name):
    """(what puts a playlist there, the guide it names), once it's seen to have channels."""
    try:
        text, _ = iptv_read_list(url)
    except (OSError, ValueError) as e:
        raise ValueError(f"That playlist couldn't be read: {e}"[:200]) from None
    if not iptv_parse(text, name):
        raise ValueError("There are no channels in that. It takes an M3U playlist.")
    how = {"file": file_of("m3u", url)} if url.startswith("/") else {"url": url}
    return lambda: give("m3u", name, **how), named_guide(text)


def add(given):
    """{kind: m3u or epg, url, name}, or {kind: xtream, server, user, password, name}."""
    kind, url = given.get("kind"), str(given.get("url") or "").strip()
    name = re.sub(r"[\x00-\x1f\"]", " ", str(given.get("name") or "")).strip()[:60]
    guide = ""
    if kind == "xtream":
        server, user, password = str(given.get("server") or "").strip().rstrip("/"), str(given.get("user") or "").strip(), str(given.get("password") or "")
        if not LINK.fullmatch(server) or not user or not password or len(user) + len(password) > 400:
            raise ValueError("It takes the server's address (http://…), your user name and your password.")
        # ViniPlay puts them into addresses as they are.
        safe = {"server": server, "username": urllib.parse.quote(user, safe=""), "password": urllib.parse.quote(password, safe="")}
        name = name or urllib.parse.urlsplit(server).hostname
        put = lambda: give("m3u", name, xc=json.dumps(safe))
    elif kind in FILES:
        if not LINK.fullmatch(url) and not FILES[kind].fullmatch(url):
            raise ValueError("An http(s):// address, or a file in your storage (/user/…).")
        name = name or urllib.parse.urlsplit(url).hostname or urllib.parse.unquote(url.rsplit("/", 1)[-1])
        if kind == "m3u":
            put, guide = playlist(url, name)
        elif url.startswith("/"):
            file = file_of("epg", url)
            put = lambda: give("epg", name, file=file)
        else:
            try:
                packed = looked(url)
            except (OSError, zlib.error) as e:
                raise ValueError(f"That guide couldn't be read: {e}"[:200]) from None
            # ViniPlay unpacks only what ends in .gz; what's after a # isn't sent.
            url = url if not packed or url.endswith(".gz") else f"{url}#.gz"
            put = lambda: give("epg", name, url=url)
    else:
        raise ValueError("kind: m3u, epg or xtream")
    if guide and any(s.get("path", "").split("#")[0] == guide for s in kept()["epg"]):
        guide = ""
    read_all((name, put))
    return {**listed(), "guide": guide}


def take(kind, its_id):
    with viniplay.opened(f"/api/sources/{kind}/{its_id}", "DELETE", timeout=60) as r:
        r.read()


def remove(given):
    kind, its_id = given.get("kind"), str(given.get("id") or "")
    if kind not in FILES or not re.fullmatch(r"[\w-]{1,80}", its_id):
        raise ValueError("kind and id")
    if not any(s["id"] == its_id for s in kept()[kind]):
        raise FileNotFoundError
    read_all(("", lambda: take(kind, its_id)))
    return listed()


def move(given):
    """Your own playlists into ViniPlay. Each stays here until ViniPlay has
    read its channels; favorites stay as they are, a channel's id is its address."""
    failed, todo = [], []

    def moving(put, url):
        try:
            new = put()
            with _lock:
                _work["moved"][new] = url
        finally:
            with _lock:
                _work["moving"].discard(url)
    for p in iptv_settings()["playlists"]:
        with _lock:
            if p["url"] in _work["moving"] or p["url"] in _work["moved"].values():
                continue  # it's on its way: pressed twice
        try:
            name = p.get("name") or urllib.parse.urlsplit(p["url"]).hostname or "Playlist"
            put, _ = playlist(p["url"], name)
            todo.append((name, lambda put=put, url=p["url"]: moving(put, url)))
            with _lock:
                _work["moving"].add(p["url"])
        except ValueError as e:
            failed.append(f"{p.get('name') or 'One'}: {e}")
    read_all(*todo)
    return {**listed(), "failed": failed}


def again(given):
    read_all()
    return listed()


DO = {"add": add, "remove": remove, "move": move, "again": again}


# ----------------------------------------------------- reading them all


def read_all(*todo):
    """Does these (name, what), then has ViniPlay read them all. Asked while
    it reads: right after."""
    with _lock:
        _work["todo"] += todo
        if _work["on"]:
            _work["again"] = True
            return
        _work.update(on=True, again=False, error="")
    threading.Thread(target=_reading, daemon=True).start()


def _reading():
    while True:
        error = ""
        with _lock:
            todo, _work["todo"] = _work["todo"], []
        for name, do in todo:
            try:
                do()
            except (LookupError, OSError, ValueError) as e:  # the others still go
                error = f"{name or 'That'}: ViniPlay didn't take it ({e})"[:200]
        try:
            viniplay.asked("/api/process-sources", "POST", {}, timeout=LONGEST)
            _settle()
        except (urllib.error.HTTPError, LookupError, OSError, ValueError) as e:
            error = f"ViniPlay couldn't read them: {e}"[:200]
        viniplay.forget()
        try:
            iptv_channels(again=True)
        except (OSError, ValueError):
            pass
        with _lock:
            if not _work["again"]:
                _work.update(on=False, error=error)
                return
            _work["again"] = False


def _settle():
    """The moved ones: gone from here once ViniPlay has them, or from there if it couldn't."""
    with _lock:
        moved = dict(_work["moved"])
    if not moved:
        return
    status = {s["id"]: s.get("status") for s in kept()["m3u"]}
    done = {url for its_id, url in moved.items() if status.get(its_id) == "Success"}
    if done:
        mine = iptv_settings()
        iptv_save({**mine, "playlists": [p for p in mine["playlists"] if p["url"] not in done]})
    for its_id in moved:
        if status.get(its_id) == "Error":
            with viniplay.opened(f"/api/sources/m3u/{its_id}", "DELETE", timeout=60) as r:
                r.read()
    with _lock:
        for its_id in moved:
            _work["moved"].pop(its_id, None)
