"""ViniPlay, under Live TV: its channels, its TV guide and its recordings.
Your login there is kept here and never sent to the page. ViniPlay knows a
login by its cookie, and wants a code from it with every change, so both are
kept while they work and got again when they stop."""
import datetime as dt
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private
from features.outside import _public

LOGIN_FILE = DATA / "viniplay.json"
LOGO = re.compile(r"/api/logos/channel/[\w.%-]+(\?v=\w+)?")
GUIDE_SECONDS = 600
READ_MOST = 120 * 1024 * 1024
_login = {"for": None, "cookie": "", "code": "", "lock": threading.Lock()}
_kept = {"at": 0.0, "for": None, "text": "", "guide": {}, "sources": {}, "lock": threading.Lock()}


def viniplay():
    """(url or None, user, password)."""
    try:
        kept = json.loads(LOGIN_FILE.read_text())
        user, password = str(kept.get("user") or ""), str(kept.get("password") or "")
    except (OSError, ValueError, AttributeError):
        user = password = ""
    if not user:
        user, password = install_setting("VINIPLAY_USER"), install_setting("VINIPLAY_PASSWORD")
    return service_url("VINIPLAY_URL", "viniplay"), user, password


def connected():
    url, user, password = viniplay()
    return bool(url and user and password)


def _send(url, path, method="GET", body=None, headers=None, timeout=30, raw=None):
    return urllib.request.urlopen(urllib.request.Request(f"{url}{path}", method=method, data=raw if body is None else json.dumps(body).encode(),
                                                         headers={"Content-Type": "application/json", **(headers or {})}), timeout=timeout)


def _log_in(who):
    url, user, password = who
    with _send(url, "/api/auth/login", "POST", {"username": user, "password": password}, timeout=20) as r:
        cookies = [c.split(";")[0] for c in r.headers.get_all("Set-Cookie") or []]
        code = json.loads(r.read(100_000)).get("csrfToken") or ""
    if not any(c.startswith("connect.sid=") for c in cookies):
        raise ValueError("ViniPlay took the login and won't keep it. Its NODE_ENV is set to production, which only works over HTTPS. Take that line out of its compose file and start it again.")
    _login.update({"for": who, "cookie": "; ".join(cookies), "code": code})


def opened(path, method="GET", body=None, headers=None, who=None, timeout=30, raw=None):
    """ViniPlay's answer, logged in. An old login is made again, once. raw:
    bytes in place of a JSON body, for a file."""
    who = who or viniplay()
    if not all(who):
        raise LookupError("ViniPlay isn't connected")
    for again in (False, True):
        with _login["lock"]:
            if _login["for"] != who:
                _log_in(who)
            cookie, code = _login["cookie"], _login["code"]
        try:
            return _send(who[0], path, method, body, {"Cookie": cookie, "X-CSRF-Token": code, **(headers or {})}, timeout, raw)
        except urllib.error.HTTPError as e:
            # 401: it forgot us. 403 on a change may be an old code.
            if again or not (e.code == 401 or e.code == 403 and method != "GET"):
                raise
            with _login["lock"]:
                if _login["cookie"] == cookie:
                    _login["for"] = None
    raise OSError("ViniPlay didn't answer")


def asked(path, method="GET", body=None, **more):
    with opened(path, method, body, **more) as r:
        return json.loads(r.read(READ_MOST) or b"null")


def viniplay_status():
    url, user, password = viniplay()
    out = {"url": url, "configured": connected(), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nologin" if url else "noapp"}
    try:
        who = asked("/api/auth/status", timeout=10)
        return {**out, "ok": bool(who.get("isLoggedIn")), "user": user, "records": bool((who.get("user") or {}).get("canUseDvr"))}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except ValueError as e:
        return {**out, "error": str(e)}
    except OSError:
        return {**out, "error": "unreachable"}


def viniplay_connect(user, password):
    """Keeps a login that works; an empty one disconnects."""
    if not user and not password:
        LOGIN_FILE.unlink(missing_ok=True)
        _login["for"] = _kept["for"] = None
        return viniplay_status()
    if not user or not password or len(user) + len(password) > 400:
        raise ValueError("It takes your name and your password in ViniPlay.")
    url = viniplay()[0]
    if not url:
        raise LookupError("ViniPlay isn't installed here. Install it from the App Store, or give its address as VINIPLAY_URL in the settings file if it runs elsewhere.")
    asked("/api/auth/status", who=(url, user, password), timeout=15)
    write_private(LOGIN_FILE, json.dumps({"user": user, "password": password}))
    _kept["for"] = None
    return viniplay_status()


# ------------------------------------------------- the channels and the guide


def _seconds(said):
    return int(dt.datetime.fromisoformat(str(said).replace("Z", "+00:00")).timestamp())


def _shows(found):
    """One channel's programs, [start, stop, title, about], in their order."""
    out = []
    for p in found if isinstance(found, list) else []:
        try:
            start, stop = _seconds(p["start"]), _seconds(p["stop"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if stop > start:
            out.append([start, stop, str(p.get("title") or "").strip()[:200], str(p.get("desc") or "").strip()[:1200]])
    return sorted(out)


def _everything(again=False):
    """What ViniPlay has now: its channels as M3U and its guide, kept ten minutes."""
    who = viniplay()
    with _kept["lock"]:
        if again or _kept["for"] != who or time.monotonic() - _kept["at"] > GUIDE_SECONDS:
            got = asked("/api/config", timeout=60)
            sources = {}
            for s in (got.get("settings") or {}).get("m3uSources") or []:
                if isinstance(s, dict) and s.get("id"):
                    sources[str(s["id"])] = _address(s)
            guide = got.get("epgContent")
            _kept.update({"at": time.monotonic(), "for": who, "text": got.get("m3uContent") or "", "sources": sources,
                          "guide": {str(c): _shows(p) for c, p in guide.items()} if isinstance(guide, dict) else {}})
        return _kept


def forget():
    """Its sources changed: the channels and the guide are read again."""
    _kept["for"] = None


def _address(source):
    """Where a source of ViniPlay's is read from; "" for a file you gave it."""
    try:
        xc = json.loads(source.get("xc_data") or "{}")
    except (ValueError, TypeError):
        xc = {}
    found = xc.get("server") or source.get("path") or ""
    return found if str(found).startswith(("http://", "https://")) else ""


def channels(parse, again=False):
    """ViniPlay's channels, read with `parse` (iptv_parse). One from a list on
    the internet can't lead into your own network."""
    kept, public = _everything(again), {}
    out = []
    for c in parse(kept["text"], "ViniPlay"):
        source = kept["sources"].get(c["tvg"].split("_")[0], "")
        if source not in public:
            public[source] = bool(source) and _public(source)
        out.append({**c, "outside": public[source]})
    return out


def shows(tvg, first, last):
    """A channel's programs between two times."""
    return [p for p in _everything()["guide"].get(tvg) or [] if p[1] > first and p[0] < last]


def now_and_next(tvg, now):
    return [p[:3] for p in shows(tvg, now, now + 86400)[:2]]


def has_guide():
    return bool(_everything()["guide"])


# --------------------------------------------------------------- recordings


def recordings():
    """What's recorded, being recorded and to be recorded, and the space left for it."""
    jobs, done = asked("/api/dvr/jobs"), asked("/api/dvr/recordings")
    try:
        space = asked("/api/dvr/storage")
    except (OSError, ValueError):
        space = {}
    def one(r, **more):
        return {"id": r.get("id"), "title": r.get("programTitle") or r.get("channelName") or "", "channel": r.get("channelName") or "", "tvg": r.get("channelId") or "", "start": r.get("startTime") or "", **more}
    return {"waiting": sorted((one(j, stop=j.get("endTime") or "", program=j.get("programStart") or "", on=j.get("status") != "scheduled") for j in jobs if j.get("status") in ("scheduled", "recording", "reconnecting")), key=lambda j: j["start"]),
            "failed": [one(j, why=str(j.get("errorMessage") or "").split(" Output:")[0][:300]) for j in jobs if j.get("status") == "error"][:20],
            "done": [one(r, seconds=r.get("durationSeconds") or 0, bytes=r.get("fileSizeBytes") or 0, plays=str(r.get("filename") or "").endswith(".mp4")) for r in done],
            "space": {"free": max(0, (space.get("total") or 0) - (space.get("used") or 0)), "total": space.get("total") or 0}}


def _iso(seconds):
    return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


# ViniPlay records with ffmpeg told to connect again at a stream's end. On an
# HLS channel (.m3u8) that reads its playlist for ever and never records. Such a
# channel is recorded with a copy of your recording profile without it: a job
# keeps the profile that's active when it's made, so ours is active for a moment.
AT_END, PROFILE = re.compile(r"-reconnect_at_eof\s+1\s*"), "adleros-hls"
_profile = threading.Lock()


def _schedule(path, body, hls):
    if not hls:
        return asked(path, "POST", body)
    with _profile:
        dvr = (asked("/api/save/settings", "POST", {}).get("settings") or {}).get("dvr") or {}
        yours = dvr.get("activeRecordingProfileId")
        profiles = [p for p in dvr.get("recordingProfiles") or [] if isinstance(p, dict)]
        active = next((p for p in profiles if p.get("id") == yours), None)
        if not active or not AT_END.search(active.get("command") or ""):
            return asked(path, "POST", body)
        ours = {"id": PROFILE, "name": "HLS channels, from adlerOS", "command": AT_END.sub("", active["command"]), "isDefault": False}
        dvr["recordingProfiles"] = [p for p in profiles if p.get("id") != PROFILE] + [ours]
        try:
            asked("/api/save/settings", "POST", {"dvr": {**dvr, "activeRecordingProfileId": PROFILE}})
            return asked(path, "POST", body)
        finally:
            asked("/api/save/settings", "POST", {"dvr": {**dvr, "activeRecordingProfileId": yours}})


def record(channel, start, stop):
    """Records a channel from one time to another: the program that's then, by
    its name, with ViniPlay's minutes before and after, else just the time."""
    now = int(time.time())
    if not (stop > now and stop > start and stop - start <= 12 * 3600 and start < now + 30 * 86400):
        raise ValueError("Those times can't be recorded.")
    program = next((p for p in shows(channel["tvg"], start, stop) if p[0] == start and p[1] == stop), None)
    body, hls = {"channelId": channel["tvg"], "channelName": channel["name"]}, ".m3u8" in channel["url"].lower()
    try:
        if program:
            got = _schedule("/api/dvr/schedule", {**body, "programTitle": program[2] or channel["name"], "programStart": _iso(start), "programStop": _iso(stop)}, hls)
        else:
            got = _schedule("/api/dvr/schedule/manual", {**body, "startTime": _iso(max(start, now)), "endTime": _iso(stop)}, hls)
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
        other = (json.loads(e.read(200_000) or b"{}").get("conflictingJobs") or [{}])[0]
        raise ValueError(f"{other.get('programTitle') or 'Another recording'} is recorded then, and ViniPlay does so many at a time as its settings say.") from None
    return {"ok": True, "id": (got.get("job") or {}).get("id"), "title": (got.get("job") or {}).get("programTitle") or channel["name"]}


CHANGES = {"cancel": ("DELETE", "/api/dvr/jobs/{}"), "stop": ("POST", "/api/dvr/jobs/{}/stop"),
           "forget": ("DELETE", "/api/dvr/jobs/{}/history"), "delete": ("DELETE", "/api/dvr/recordings/{}"), "convert": ("POST", "/api/dvr/recordings/{}/remux")}


def change(what, number):
    if what not in CHANGES or not isinstance(number, int) or isinstance(number, bool):
        raise ValueError("no such change")
    method, path = CHANGES[what]
    asked(path.format(number), method, timeout=300 if what == "convert" else 30)
    return {"ok": True}


def recording(number, headers=None):
    """A recording's video, as ViniPlay sends it."""
    name = next((r.get("filename") for r in asked("/api/dvr/recordings") if r.get("id") == number), None)
    if not name:
        raise FileNotFoundError("no such recording")
    return opened(f"/dvr/{urllib.parse.quote(name, safe='')}", headers=headers, timeout=60)
