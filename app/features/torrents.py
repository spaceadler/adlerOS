"""Torrents, from qBittorrent (its Web API v2, qBittorrent 4 and 5): its
address and login (kept here, never sent to the page), the torrents with
their files and trackers, adding them, and changing them.

qBittorrent knows a login by a cookie that runs out, and bans an address
after a few wrong passwords. So an old cookie is made new once, and a login
it refused isn't tried again until you say so or give another."""
import base64
import binascii
import hashlib
import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private
from features.links import links_gone
from features.files import PLACES, locate, place_host, place_on, place_path
from features.outside import inside, open_outside

LOGIN_FILE = DATA / "qbittorrent.json"
URL = re.compile(r"https?://[^\s/?#@]+(/[^\s?#]*)?")
ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
TORRENT_MOST, READ_MOST = 10 * 1024 * 1024, 64 * 1024 * 1024
FOREVER = 8640000  # what it says when it can't tell how long
STOPS = (2, 11)  # from this version of the API (qBittorrent 5), pausing is stopping
FRESH = 1
_lock = threading.Lock()
_login = {"for": None, "cookie": "", "api": (0,), "no": None, "why": ""}
_kept = {"for": None, "at": 0.0, "data": None}


class Refused(OSError):
    """qBittorrent won't let adlerOS in: "refused" (the login) or "banned". To
    the rest of adlerOS it's an app that's away, like one that doesn't answer."""


class Stay(urllib.request.HTTPRedirectHandler):
    """The login goes to the address you gave and not where that one sends on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


# --------------------------------------------------------------- the login

def kept():
    try:
        got = json.loads(LOGIN_FILE.read_text())
    except (OSError, ValueError):
        got = {}
    return got if isinstance(got, dict) else {}


def qbittorrent():
    """(url or None, user, password)."""
    k = kept()
    user, password = (k["user"], k.get("password") or "") if k.get("user") else (install_setting("QBITTORRENT_USER"), install_setting("QBITTORRENT_PASSWORD"))
    return install_setting("QBITTORRENT_URL").rstrip("/") or k.get("url") or service_url("QBITTORRENT_URL", "qbittorrent"), user, password


def _send(url, path, data=None, cookie="", kind="application/x-www-form-urlencoded", timeout=20):
    request = urllib.request.Request(f"{url}/api/v2/{path}", data=data, headers={"Cookie": cookie, **({"Content-Type": kind} if data is not None else {})})
    with _open(request, timeout=timeout) as r:
        return r.read(READ_MOST), r.headers


def _log_in(who):
    """(cookie, version of its API). Asks once."""
    url, user, password = who
    try:
        said, headers = _send(url, "auth/login", urllib.parse.urlencode({"username": user, "password": password}).encode())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):  # 4 and 5.0 answer a wrong one with 200 and "Fails."
            raise Refused("refused" if e.code == 401 else "banned") from None
        raise
    if said.strip() == b"Fails.":
        raise Refused("refused")
    cookie = "; ".join(c.split(";")[0] for c in headers.get_all("Set-Cookie") or [])
    version = _send(url, "app/webapiVersion", cookie=cookie)[0].decode(errors="replace").strip()
    if not re.fullmatch(r"\d+(\.\d+)+", version):
        raise ValueError("Something answers there, but it isn't qBittorrent.")
    return cookie, tuple(map(int, version.split(".")))


def _in(who):
    """(cookie, version) of a login that works, made when there's none."""
    with _lock:
        if _login["no"] == who:
            raise Refused(_login["why"])
        if _login["for"] != who:
            try:
                cookie, api = _log_in(who)
            except Refused as e:
                _login.update({"no": who, "why": str(e), "for": None})
                raise
            _login.update({"for": who, "cookie": cookie, "api": api, "no": None})
        return _login["cookie"], _login["api"]


def asked(path, data=None, query=None, kind="application/x-www-form-urlencoded"):
    """What it answers, as bytes. data: a change, as a dict or ready to send."""
    who = qbittorrent()
    if not who[0] or not who[1]:
        raise LookupError("qBittorrent isn't connected")
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    for again in (False, True):
        cookie, _ = _in(who)
        try:
            return _send(who[0], path + (f"?{urllib.parse.urlencode(query)}" if query else ""), data, cookie, kind)[0]
        except urllib.error.HTTPError as e:
            if again or e.code not in (401, 403):
                raise
            with _lock:  # it forgot us
                if _login["cookie"] == cookie:
                    _login["for"] = None


def told(path, **query):
    return json.loads(asked(path, query=query) or b"null")


def status():
    url, user, password = qbittorrent()
    out = {"url": url, "given": bool(kept().get("url")), "configured": bool(url and user), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nologin" if url else "noapp"}
    try:
        return {**out, "ok": True, "user": user, "version": asked("app/version").decode(errors="replace")[:40], "folder": asked("app/defaultSavePath").decode(errors="replace"), "place": kept().get("place") or ""}
    except Refused as e:
        return {**out, "error": str(e)}
    except urllib.error.HTTPError as e:
        return {**out, "error": f"it said {e.code}"}
    except (OSError, ValueError):
        return {**out, "error": "unreachable"}


def again():
    """Tries a login it refused once more, because you asked."""
    with _lock:
        _login["no"] = None
    return status()


def connect(user, password, url=""):
    """Keeps a login that works; an empty one disconnects."""
    if not user and not password:
        LOGIN_FILE.unlink(missing_ok=True)
        return again()
    url = url.strip().rstrip("/")
    if not user or not password or len(user) + len(password) > 500:
        raise ValueError("It takes your name and your password in qBittorrent.")
    if url and (len(url) > 500 or not URL.fullmatch(url)):
        raise ValueError("The address starts with http:// or https://, as in your browser.")
    found = install_setting("QBITTORRENT_URL").rstrip("/") or service_url("QBITTORRENT_URL", "qbittorrent")
    at = install_setting("QBITTORRENT_URL").rstrip("/") or url or found or kept().get("url")
    if not at:
        raise LookupError("qBittorrent isn't among your apps here, so give its address too.")
    who = (at, user, password)
    cookie, api = _log_in(who)
    write_private(LOGIN_FILE, json.dumps({"user": user, "password": password, **({"url": at} if at != found else {}), **({"place": kept()["place"]} if kept().get("place") else {})}))
    with _lock:
        _login.update({"for": who, "cookie": cookie, "api": api, "no": None})
    return status()


# ------------------------------------------------------------ the torrents

STATES = {"downloading": "downloading", "forcedDL": "downloading", "allocating": "downloading", "metaDL": "metadata", "forcedMetaDL": "metadata", "stalledDL": "stalled", "queuedDL": "queued", "queuedUP": "queued",
          "checkingDL": "checking", "checkingUP": "checking", "checkingResumeData": "checking", "moving": "moving", "pausedDL": "paused", "stoppedDL": "paused", "pausedUP": "finished", "stoppedUP": "finished",
          "uploading": "seeding", "forcedUP": "seeding", "stalledUP": "seeding", "error": "error", "missingFiles": "missing"}


def lite(its_id, t):
    eta, progress = t.get("eta"), t.get("progress") or 0
    return {"id": its_id, "name": t.get("name") or its_id, "state": STATES.get(t.get("state"), "other"), "progress": progress, "done": progress >= 1, "stopped": t.get("state") in ("pausedDL", "pausedUP", "stoppedDL", "stoppedUP"),
            "size": max(0, t.get("size") or 0), "down": t.get("dlspeed") or 0, "up": t.get("upspeed") or 0, "eta": eta if isinstance(eta, int) and 0 <= eta < FOREVER and progress < 1 else None, "ratio": max(0, t.get("ratio") or 0),
            "category": t.get("category") or "", "tags": [x.strip() for x in (t.get("tags") or "").split(",") if x.strip()], "added": t.get("added_on") or 0, "folder": t.get("save_path") or "", "queue": max(0, t.get("priority") or 0),
            "downLimit": max(0, t.get("dl_limit") or 0), "upLimit": max(0, t.get("up_limit") or 0), "ratioLimit": t.get("ratio_limit", -2)}


def everything():
    """All it knows about its torrents, a second old at most."""
    who = qbittorrent()
    if _kept["for"] != who or time.monotonic() - _kept["at"] > FRESH:
        got = told("sync/maindata", rid=0)
        if not isinstance(got, dict):
            raise ValueError("qBittorrent answered something else than expected.")
        _kept.update({"for": who, "at": time.monotonic(), "data": got})
    return _kept["data"]


def torrents():
    got = everything()
    s = got.get("server_state") or {}
    free = s.get("free_space_on_disk")  # -1 until it has looked
    return {"torrents": [lite(i, t) for i, t in (got.get("torrents") or {}).items()], "tags": sorted(got.get("tags") or [], key=str.lower),
            "categories": sorted(({"name": n, "folder": c.get("savePath") or ""} for n, c in (got.get("categories") or {}).items()), key=lambda c: c["name"].lower()),
            "speed": {"down": s.get("dl_info_speed") or 0, "up": s.get("up_info_speed") or 0, "downLimit": s.get("dl_rate_limit") or 0, "upLimit": s.get("up_rate_limit") or 0, "slow": bool(s.get("use_alt_speed_limits")), "free": free if isinstance(free, int) and free >= 0 else None, "queueing": bool(s.get("queueing"))}}


def raw(its_id):
    t = (everything().get("torrents") or {}).get(real(its_id))
    if not t:
        raise Gone("It isn't in qBittorrent any more.")
    return t


class Gone(Exception):
    pass


TRACKER = {0: "off", 1: "waiting", 2: "working", 3: "asking", 4: "failed"}


def torrent(its_id):
    """One, with its files, trackers and numbers."""
    t = raw(its_id)
    p = told("torrents/properties", hash=its_id)
    seconds = lambda n: n if isinstance(n, int) and n > 0 else None
    return {**lite(its_id, t), "magnet": t.get("magnet_uri") or "", "comment": p.get("comment") or t.get("comment") or "", "finished": seconds(t.get("completion_on")), "downloaded": p.get("total_downloaded") or 0, "uploaded": p.get("total_uploaded") or 0, "wasted": p.get("total_wasted") or 0,
            "seeds": max(0, p.get("seeds") or 0), "seedsAll": max(0, p.get("seeds_total") or 0), "peers": max(0, p.get("peers") or 0), "peersAll": max(0, p.get("peers_total") or 0), "active": seconds(p.get("time_elapsed")), "seeding": seconds(p.get("seeding_time")), "pieces": p.get("pieces_num") or 0, "pieceSize": max(0, p.get("piece_size") or 0), "private": bool(p.get("is_private", p.get("private"))),
            "files": [{"n": f.get("index", n), "name": f["name"], "size": f["size"], "progress": f.get("progress") or 0, "priority": f.get("priority", 1)} for n, f in enumerate(told("torrents/files", hash=its_id) or [])],
            # The first few aren't trackers but ways to find people without one ("** [DHT] **").
            "trackers": [{"url": x["url"].strip("* "), "found": x["url"].startswith("**"), "state": TRACKER.get(x.get("status"), "failed"), "seeds": x.get("num_seeds", -1), "peers": x.get("num_leeches", -1), "says": x.get("msg") or ""} for x in told("torrents/trackers", hash=its_id) or []]}


def place(its_id):
    """Where a finished download is in My Computer: qBittorrent's own path
    when it's one of this machine's, else under the folder you said its
    downloads are in, else a folder of the same name at the top of a place."""
    t = raw(its_id)
    path = t.get("content_path") or ""
    if (t.get("progress") or 0) < 1 or not path.startswith("/") or ".." in path.split("/"):
        return {"path": None}
    tries = [f"/{p}{path[len(place_host(p)):]}" for p in PLACES if place_host(p) and path.startswith(place_host(p) + "/")]
    said = kept().get("place")
    base = asked("app/defaultSavePath").decode(errors="replace").rstrip("/") if said else ""
    if said and path.startswith(base + "/"):
        tries.append(said + path[len(base):])
    parts = path.strip("/").split("/")
    for at in range(len(parts) - 1):
        for p in ("user", "desktop"):
            if place_on(p):
                tries += [f"/{p}/{'/'.join([f.name, *parts[at + 1:]])}" for f in PLACES[p].iterdir() if f.name.lower() == parts[at].lower()]
    for way in tries:
        at, found = locate(way)
        if found and (found.is_dir() or found.stat().st_size == t.get("total_size", t.get("size"))):
            return {"path": place_path(at, found if found.is_dir() else found.parent)}
    return {"path": None}


# ----------------------------------------------------------- what is given

def real(its_id):
    if not isinstance(its_id, str) or not ID.fullmatch(its_id):
        raise ValueError("id: a torrent's")
    return its_id


def words(given, what, most=100, needed=True):
    if not isinstance(given, str) or len(given) > most or needed and not given.strip() or given and not given.isprintable():
        raise ValueError(f"{what}: up to {most} letters")
    return given.strip()


def yes(given, what):
    if type(given) is not bool:
        raise ValueError(f"{what}: true or false")
    return given


def speed(given, what):
    if type(given) is not int or not 0 <= given <= 2 ** 31 - 1:
        raise ValueError(f"{what}: bytes a second, 0 for no limit")
    return given


def _end(data, at, deep=0):
    """Where the bencoded thing at `at` ends."""
    kind = data[at:at + 1]
    if deep > 50 or not kind:
        raise ValueError
    if kind == b"i":
        return data.index(b"e", at) + 1
    if kind in b"ld":
        at += 1
        while data[at:at + 1] != b"e":
            at = _end(data, at, deep + 1)
        return at + 1
    colon = data.index(b":", at, at + 12)
    if not data[at:colon].isdigit() or colon + 1 + int(data[at:colon]) > len(data):
        raise ValueError
    return colon + 1 + int(data[at:colon])


def torrent_id(data):
    """The id of a .torrent file: the hash of its info part."""
    try:
        if data[:1] != b"d":
            raise ValueError
        at = 1
        while data[at:at + 1] != b"e":
            key = _end(data, at)
            end = _end(data, key)
            if data[at:key] == b"4:info":
                info = data[key:end]
                only_2 = b"12:meta versioni2e" in info and b"6:pieces" not in info
                return hashlib.sha256(info).hexdigest()[:40] if only_2 else hashlib.sha1(info).hexdigest()
            at = end
    except ValueError:
        pass
    raise ValueError("That isn't a .torrent file.")


def magnet_id(link):
    for xt in urllib.parse.parse_qs(urllib.parse.urlsplit(link).query).get("xt", []):
        got = re.fullmatch(r"urn:btih:([0-9a-fA-F]{40}|[A-Za-z2-7]{32})|urn:btmh:1220([0-9a-fA-F]{64})", xt)
        if got:
            it = got[1] or got[2][:40]
            return it.lower() if len(it) == 40 else base64.b32decode(it.upper()).hex()
    raise ValueError("That magnet link has no torrent in it.")


def fetched(address, outside=False):
    """What's at a link: (its .torrent file, None), or (None, a magnet link)
    when it leads to one. adlerOS gets it itself, so one from the internet
    can't lead into your own network. outside: it has to be on the internet."""
    try:
        with open_outside(urllib.request.Request(address, headers={"User-Agent": "adlerOS"}), 20, outside)[0] as r:
            data = r.read(TORRENT_MOST + 1)
    except urllib.error.HTTPError as e:
        to = e.headers.get("Location") or ""
        if e.code in (301, 302, 303, 307, 308) and to.startswith("magnet:"):
            return None, to
        raise ValueError(f"That address said {e.code}.") from None
    except (OSError, ValueError):
        raise ValueError("That address didn't answer, or it isn't one adlerOS may open.") from None
    if len(data) > TORRENT_MOST:
        raise ValueError("That's too big for a .torrent file.")
    return data, None


def asks(link, data):
    """The addresses qBittorrent would ask by itself for one: its trackers, web
    seeds and peers."""
    if data is not None:
        return [data[m.end():m.end() + int(m[1])].decode("utf-8", "replace") for m in re.finditer(rb"(?<!\d)(\d{1,4}):(?=(?:https?|udp|wss?|ftp)://)", data, re.I)]
    given = urllib.parse.parse_qsl(urllib.parse.urlsplit(link).query)
    return [f"//{v}" if name == "x.pe" else v for name, v in given if name == "x.pe" or "://" in v]


def add(given):
    """link (magnet, or an address) or file (a .torrent, in base64), and folder,
    category, paused. Gives its id, and had: it was there already. outside: it
    wasn't you who gave the link, so nothing in it may lead into your network."""
    link, data = given.get("link") or "", None
    category, folder, paused = words(given.get("category") or "", "category", needed=False), words(given.get("folder") or "", "folder", 1000, needed=False), yes(given.get("paused", False), "paused")
    if folder and (not re.match(r"/|[A-Za-z]:[\\/]", folder) or ".." in re.split(r"[\\/]", folder)):
        raise ValueError("The folder is a whole path as qBittorrent sees it, like /downloads/films.")
    if given.get("file"):
        try:
            data = base64.b64decode(given["file"], validate=True)
        except (binascii.Error, TypeError, ValueError):
            raise ValueError("That isn't a .torrent file.") from None
        if len(data) > TORRENT_MOST:
            raise ValueError("That's too big for a .torrent file.")
    else:
        link = words(link, "link", 20000)
        if re.match(r"https?://[^\s/]", link, re.I) and " " not in link:
            data, link = fetched(link, given.get("outside") is True)
    if data is None and (not re.match(r"magnet:\?", link, re.I) or re.search(r"\s", link)):
        raise ValueError("It takes a magnet link, or an address that starts with http:// or https://.")
    its_id = magnet_id(link) if data is None else torrent_id(data)
    if given.get("outside") is True and inside(asks(link, data)):
        raise ValueError("It names an address in your own network, so it isn't added.")
    _kept["for"] = None
    now = everything()
    if its_id in (now.get("torrents") or {}):
        return {"id": its_id, "had": True}
    if category and category not in (now.get("categories") or {}):
        asked("torrents/createCategory", {"category": category, "savePath": ""})
    # 5 says stopped for what 4 says paused, and each leaves the other's word alone.
    fields = {"paused": str(paused).lower(), "stopped": str(paused).lower(), **({"category": category} if category else {}), **({"savepath": folder, "autoTMM": "false"} if folder else {}), **({"urls": link} if data is None else {})}
    edge = secrets.token_hex(16)
    parts = [f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    if data is not None:
        parts.append(f'--{edge}\r\nContent-Disposition: form-data; name="torrents"; filename="add.torrent"\r\nContent-Type: application/x-bittorrent\r\n\r\n'.encode() + data + b"\r\n")
    try:
        said = asked("torrents/add", b"".join(parts) + f"--{edge}--\r\n".encode(), kind=f"multipart/form-data; boundary={edge}")
    except urllib.error.HTTPError as e:
        if e.code not in (409, 415):
            raise
        said = b"Fails."
    _kept["for"] = None
    if said.strip() == b"Fails.":
        raise ValueError("qBittorrent didn't take it.")
    return {"id": its_id, "had": False}


# ----------------------------------------------------------------- changes

QUEUE = {"top": "topPrio", "up": "increasePrio", "down": "decreasePrio", "bottom": "bottomPrio"}


def change(given):
    """do: pause, resume (ids, or all: true), recheck (ids), queue (ids, where),
    limits (ids, down, up, ratio), category (ids, name), tag (ids, name, on),
    delete (ids, files: true or false), file (id, files, priority), slow (on),
    speed (down, up), drop-category, drop-tag (name), place (folder)."""
    try:
        return _change(given)
    finally:
        _kept["for"] = None


def _change(given):
    do = given.get("do")
    if do in ("pause", "resume", "recheck", "queue", "limits", "category", "tag", "delete"):
        ids = given.get("ids")
        if given.get("all") is True and do in ("pause", "resume"):
            ids = ["all"]
        elif not isinstance(ids, list) or not 0 < len(ids) <= 1000:
            raise ValueError("ids: the torrents' own")
        else:
            [real(i) for i in ids]
        them = {"hashes": "|".join(ids)}
    if do in ("pause", "resume"):
        new = _in(qbittorrent())[1] >= STOPS if all(qbittorrent()[:2]) else True
        asked("torrents/" + {("pause", True): "stop", ("resume", True): "start"}.get((do, new), do), them)
    elif do == "recheck":
        asked("torrents/recheck", them)
    elif do == "queue":
        if given.get("where") not in QUEUE:
            raise ValueError("where: top, up, down or bottom")
        if not torrents()["speed"]["queueing"]:
            raise ValueError("Queueing is off in qBittorrent, so all of them run at once.")
        asked(f"torrents/{QUEUE[given['where']]}", them)
    elif do == "limits":
        down, up, ratio = speed(given.get("down"), "down"), speed(given.get("up"), "up"), given.get("ratio")
        if ratio is not None and (type(ratio) not in (int, float) or ratio not in (-1, -2) and not 0 <= ratio <= 9998):
            raise ValueError("ratio: a number, -1 for no limit or -2 for qBittorrent's own")
        asked("torrents/setDownloadLimit", {**them, "limit": down})
        asked("torrents/setUploadLimit", {**them, "limit": up})
        if ratio is not None:
            for i in ids:  # each keeps the rest of its own
                t = raw(i)
                asked("torrents/setShareLimits", {"hashes": i, "ratioLimit": ratio, "seedingTimeLimit": t.get("seeding_time_limit", -2), "inactiveSeedingTimeLimit": t.get("inactive_seeding_time_limit", -2), "shareLimitAction": t.get("share_limit_action", "Default"), "shareLimitsMode": t.get("share_limits_mode", "Default")})
    elif do == "category":
        name = words(given.get("name"), "name", needed=False)
        if name and name not in (everything().get("categories") or {}):
            asked("torrents/createCategory", {"category": name, "savePath": ""})
        asked("torrents/setCategory", {**them, "category": name})
    elif do == "tag":
        name = words(given.get("name"), "name")
        if "," in name:
            raise ValueError("A tag has no comma in it.")
        asked("torrents/addTags" if yes(given.get("on"), "on") else "torrents/removeTags", {**them, "tags": name})
    elif do == "delete":
        asked("torrents/delete", {**them, "deleteFiles": str(yes(given.get("files"), "files")).lower()})
        for i in ids:
            links_gone("torrent", i)
    elif do == "file":
        files = given.get("files")
        if not isinstance(files, list) or not files or not all(type(n) is int and n >= 0 for n in files) or given.get("priority") not in (0, 1, 6, 7):
            raise ValueError("files: their numbers. priority: 0, 1, 6 or 7")
        asked("torrents/filePrio", {"hash": real(given.get("id")), "id": "|".join(map(str, files)), "priority": given["priority"]})
    elif do == "slow":
        # Older ones only know how to turn it over.
        if (asked("transfer/speedLimitsMode").strip() == b"1") != yes(given.get("on"), "on"):
            asked("transfer/toggleSpeedLimitsMode", {})
    elif do == "speed":
        down, up = speed(given.get("down"), "down"), speed(given.get("up"), "up")
        asked("transfer/setDownloadLimit", {"limit": down})
        asked("transfer/setUploadLimit", {"limit": up})
    elif do == "drop-category":
        asked("torrents/removeCategories", {"categories": words(given.get("name"), "name")})
    elif do == "drop-tag":
        asked("torrents/deleteTags", {"tags": words(given.get("name"), "name")})
    elif do == "place":
        folder = words(given.get("folder"), "folder", 1000, needed=False)
        at, found = locate(folder) if folder else (None, None)
        if folder and (not found or not found.is_dir()):
            raise ValueError("There's no such folder in My Computer. It starts with /user/ or /desktop/.")
        write_private(LOGIN_FILE, json.dumps({**{k: v for k, v in kept().items() if k != "place"}, **({"place": place_path(at, found)} if folder else {})}))
    else:
        raise ValueError("there's no such change")
    return {"ok": True}
