"""Sync, from Syncthing: its address and its API key (pasted once, kept here,
never sent to the page, since it may do everything), the folders and devices,
what's still missing, what changed, and what asks to be let in.

Changes go through the narrow addresses for one folder or one device, never by
writing the whole configuration back. The conflicts are in sync_conflicts.py."""
import ipaddress
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import wait as futures_wait

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private

KEY_FILE = DATA / "syncthing.json"
URL = re.compile(r"https?://[^\s/?#@]+(/[^\s?#]*)?")
DEVICE = re.compile(r"(?:[A-Z2-7]{7}-){7}[A-Z2-7]{7}")
ADDRESS = re.compile(r"dynamic|(?:tcp|quic)[46]?://[^\s/,@]+(?::\d{1,5})?")
NEVER = ("0001-", "1970-")  # how Syncthing writes "not yet"
TYPES = ("sendreceive", "sendonly", "receiveonly")  # encrypted ones stay as they are
# What each way of keeping old versions takes: its number, and what it's in.
VERSIONS = {"": None, "trashcan": "cleanoutDays", "simple": "keep", "staggered": "maxAge"}
LISTED, CHANGES, IGNORES = 100, 200, 64 * 1024
_changing = threading.Lock()


class Stay(urllib.request.HTTPRedirectHandler):
    """The key goes to the address you gave and not where that one sends on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


def kept():
    try:
        got = json.loads(KEY_FILE.read_text())
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def keep(**changes):
    write_private(KEY_FILE, json.dumps({k: v for k, v in {**kept(), **changes}.items() if v}))


def syncthing():
    """(url or None, key or None)."""
    have = kept()
    return install_setting("SYNCTHING_URL").rstrip("/") or have.get("url") or service_url("SYNCTHING_URL", "syncthing"), have.get("key") or install_setting("SYNCTHING_API_KEY") or None


def asked(path, query=None, body=None, method=None, login=None, wait=20):
    url, key = login or syncthing()
    if not url or not key:
        raise LookupError("Syncthing isn't connected")
    request = urllib.request.Request(f"{url}/rest/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), method=method,
                                     data=None if body is None else json.dumps(body).encode(), headers={"X-API-Key": key, "Content-Type": "application/json"})
    with _open(request, timeout=wait) as r:
        got = r.read()
    return json.loads(got) if got.strip() else None


def syncthing_status():
    url, key = syncthing()
    out = {"url": url, "configured": bool(url and key), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nokey" if url else "noapp"}
    try:
        asked("system/status")["myID"]
        return {**out, "ok": True}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except (OSError, ValueError, KeyError, TypeError):
        return {**out, "error": "unreachable"}


def syncthing_connect(key, url=""):
    """Keeps a key that works; an empty one disconnects. url: where Syncthing
    is, when it isn't among your apps."""
    if not key:
        KEY_FILE.unlink(missing_ok=True)
        return syncthing_status()
    url = url.strip().rstrip("/")
    if not key.isascii() or not key.isprintable() or " " in key or len(key) > 500:
        raise ValueError("That doesn't look like an API key.")
    if url and (len(url) > 500 or not URL.fullmatch(url)):
        raise ValueError("The address starts with http:// or https://, as in your browser.")
    found = install_setting("SYNCTHING_URL").rstrip("/") or service_url("SYNCTHING_URL", "syncthing")
    at = install_setting("SYNCTHING_URL").rstrip("/") or url or found
    if not at:
        raise LookupError("Syncthing isn't among your apps here, so give its address too.")
    got = asked("system/status", login=(at, key))
    if not isinstance(got, dict) or not got.get("myID"):
        raise OSError("not Syncthing")
    keep(key=key, url=at if at != found else "")
    return syncthing_status()


# ------------------------------------------------------------- what it says

def when(at):
    return "" if not at or at.startswith(NEVER) else at


def why(e):
    """Syncthing's own words for what went wrong."""
    try:
        said = e.read(500).decode(errors="replace").strip().split("\n")[0]
    except OSError:
        said = ""
    return said or f"Syncthing said {e.code}."


def called(devices):
    """Each device's id with its name, the long id and the short one alike."""
    names = {d["deviceID"]: d.get("name") or d["deviceID"][:7] for d in devices}
    return names | {i[:7]: n for i, n in names.items()}


def reach(address, kind, local):
    """How a device is reached, in words."""
    if not address:
        return ""
    if kind.startswith("relay"):
        return "Through a relay"
    host = address.rsplit(":", 1)[0].strip("[]").split("%")[0]
    try:
        ip = ipaddress.ip_address(host)
        if ip in ipaddress.ip_network("100.64.0.0/10" if ip.version == 4 else "fd7a:115c:a1e0::/48"):
            return "Directly, over Tailscale"
    except ValueError:
        pass
    return "Directly, on your network" if local else "Directly, over the internet"


def state_of(conf, s):
    """One word for how a folder is. busy ones are said as they are."""
    if conf.get("paused"):
        return "paused"
    if s.get("error") or s.get("state") == "error" or s.get("invalid"):
        return "error"
    if s.get("state") not in ("idle", "", None):
        return s["state"]
    if s.get("errors") or s.get("pullErrors"):
        return "errors"
    return "behind" if s.get("needTotalItems") else "ok"


def folder_status(conf):
    if conf.get("paused"):
        return {}
    try:
        return asked("db/status", {"folder": conf["id"]})
    except urllib.error.HTTPError as e:
        return {"error": why(e)}


def folder_lite(conf, s, stats, names, me):
    last, version = stats.get("lastFile") or {}, conf.get("versioning") or {}
    return {"id": conf["id"], "name": conf.get("label") or conf["id"], "path": conf.get("path") or "", "type": conf.get("type") or "", "paused": bool(conf.get("paused")), "state": state_of(conf, s), "error": s.get("error") or s.get("invalid") or "",
            "files": s.get("globalFiles") or 0, "bytes": s.get("globalBytes") or 0, "done": s.get("inSyncBytes") or 0, "need": s.get("needTotalItems") or 0, "needBytes": s.get("needBytes") or 0, "errors": max(s.get("errors") or 0, s.get("pullErrors") or 0), "changed": s.get("receiveOnlyTotalItems") or 0,
            "last": {"at": when(last.get("at")), "file": last.get("filename") or "", "gone": bool(last.get("deleted"))}, "scanned": when(stats.get("lastScan")),
            "devices": [{"id": d["deviceID"], "name": names.get(d["deviceID"], d["deviceID"][:7])} for d in conf.get("devices") or [] if d["deviceID"] != me],
            "versions": {"type": version.get("type") or "", "n": version_number(version)}}


def version_number(v):
    named = VERSIONS.get(v.get("type") or "")
    try:
        n = int((v.get("params") or {}).get(named) or 0) if named else 0
    except ValueError:
        n = 0
    return n // 86400 if named == "maxAge" else n


def asking():
    """The devices and folders that want in, without the ones you ignore."""
    ignored = kept().get("ignored") or {}
    devices = [{"id": i, "name": d.get("name") or i[:7], "at": d.get("time") or "", "address": d.get("address") or ""} for i, d in (asked("cluster/pending/devices") or {}).items() if i not in ignored]
    folders = [{"id": i, "name": o.get("label") or i, "device": by, "at": o.get("time") or "", "encrypted": bool(o.get("receiveEncrypted"))} for i, f in (asked("cluster/pending/folders") or {}).items() for by, o in (f.get("offeredBy") or {}).items()]
    return {"devices": devices, "folders": folders, "ignored": [{"id": i, "name": n} for i, n in ignored.items()]}


# How much a device has takes Syncthing half a minute with 100,000 files on a
# Pi. So it's asked one at a time, waited for only a moment, and asked again
# after as long as it took times 30.
_shares, _counting, _counter = {}, {}, ThreadPoolExecutor(1)
_shares_lock = threading.Lock()


def _count(who, query):
    began, got = time.monotonic(), None
    try:
        got = asked("db/completion", query, login=who, wait=300)
    except (OSError, ValueError):
        pass
    took = time.monotonic() - began
    with _shares_lock:
        old = _shares.get((who, *query.items()))
        _shares[(who, *query.items())] = (time.monotonic() + max(took * 30, 0 if got else 60), got or old and old[1])
        _counting.pop((who, *query.items()), None)


def shares(queries):
    """What each of them has, in the order asked: None while it's still being counted."""
    who, wait = syncthing(), []
    keys = [(who, *q.items()) for q in queries]
    with _shares_lock:
        for q, k in zip(queries, keys):
            if k not in _counting and _shares.get(k, (0,))[0] <= time.monotonic():
                _counting[k] = _counter.submit(_count, who, q)
            if k in _counting:
                wait.append(_counting[k])
    futures_wait(wait, timeout=1.5)
    with _shares_lock:
        return [_shares.get(k, (0, None))[1] for k in keys]


def everything():
    """All folders and devices, and who asks. inBytes and outBytes are since
    each connected: the page makes a speed of two looks."""
    with ThreadPoolExecutor(5) as pool:
        ask = lambda path: pool.submit(asked, path)
        status, folders, devices, conns, seen, stats, pending = ask("system/status"), ask("config/folders"), ask("config/devices"), ask("system/connections"), ask("stats/device"), ask("stats/folder"), pool.submit(asking)
        me, folders, devices, conns, seen, stats = status.result()["myID"], folders.result(), devices.result(), conns.result()["connections"], seen.result(), stats.result()
        others = [d for d in devices if d["deviceID"] != me]
        has = pool.submit(shares, [{"device": d["deviceID"]} for d in others])
        states = pool.map(folder_status, folders)
        names, out = called(devices), []
        for d, c in zip(others, has.result()):
            counted, c = c is not None, c or {}
            i = d["deviceID"]
            conn = conns.get(i) or {}
            on = bool(conn.get("connected"))
            out.append({"id": i, "name": names[i], "paused": bool(d.get("paused")), "connected": on, "seen": when((seen.get(i) or {}).get("lastSeen")), "address": conn.get("address") or "" if on else "", "way": reach(conn.get("address"), conn.get("type") or "", conn.get("isLocal")) if on else "",
                        "version": conn.get("clientVersion") or "", "at": conn.get("at") or "", "inBytes": conn.get("inBytesTotal") or 0, "outBytes": conn.get("outBytesTotal") or 0, "has": c.get("completion", 0) if counted else None, "needBytes": c.get("needBytes") or 0, "need": (c.get("needItems") or 0) + (c.get("needDeletes") or 0),
                        "folders": [{"id": f["id"], "name": f.get("label") or f["id"]} for f in folders if any(x["deviceID"] == i for x in f.get("devices") or [])]})
        rows = [folder_lite(f, s, stats.get(f["id"]) or {}, names, me) for f, s in zip(folders, states)]
        return {"me": {"id": me, "name": names.get(me, "")}, "folders": sorted(rows, key=lambda f: f["name"].lower()), "devices": sorted(out, key=lambda d: d["name"].lower()), "asking": pending.result()}


def config_of(kind, given):
    """A folder's or a device's own part of the configuration, once it's
    known to be there: a PATCH to one that isn't would be no surprise."""
    named = "deviceID" if kind == "devices" else "id"
    found = next((x for x in asked(f"config/{kind}") if x[named] == given), None)
    if not isinstance(given, str) or not found:
        raise ValueError(f"There's no such {kind[:-1]}.")
    return found


def patch(kind, given, change):
    asked(f"config/{kind}/{urllib.parse.quote(given, safe='')}", body=change, method="PATCH")


def folder(given):
    """One folder's page: who has how much of it, what's missing here, what
    went wrong and its ignore patterns."""
    conf, me, devices, stats = config_of("folders", given), asked("system/status")["myID"], asked("config/devices"), asked("stats/folder")
    names = called(devices)
    out = {**folder_lite(conf, folder_status(conf), stats.get(given) or {}, names, me), "missing": [], "wrong": [], "local": [], "ignores": None}
    if out["paused"]:
        return out
    for d, c in zip(out["devices"], shares([{"folder": given, "device": d["id"]} for d in out["devices"]])):
        d |= {"has": c.get("completion", 0), "needBytes": c.get("needBytes") or 0, "remote": c.get("remoteState") or ""} if c else {"has": None, "needBytes": 0, "remote": "unknown"}
    file = lambda f: {"path": f.get("name") or "", "size": f.get("size") or 0, "gone": bool(f.get("deleted"))}
    page = {"folder": given, "page": 1, "perpage": LISTED}
    try:
        if out["need"]:
            got = asked("db/need", page)
            out["missing"] = [file(f) for part in ("progress", "queued", "rest") for f in got.get(part) or []][:LISTED]
        if out["errors"]:
            out["wrong"] = [{"path": e.get("path") or "", "error": e.get("error") or ""} for e in asked("folder/errors", page).get("errors") or []]
        if out["changed"]:
            out["local"] = [file(f) for f in asked("db/localchanged", page).get("files") or []]
        got = asked("db/ignores", {"folder": given})
        out["ignores"] = None if got.get("error") else got.get("ignore") or []
    except urllib.error.HTTPError as e:  # one that can't start has none of these
        out["error"] = out["error"] or why(e)
    return out


def changes():
    """What changed lately, the newest first: what Syncthing remembers since it started."""
    names, me = called(asked("config/devices")), asked("system/status")["myID"][:7]
    out = []
    for e in reversed(asked("events/disk", {"limit": CHANGES, "timeout": 0}) or []):
        d = e.get("data") or {}
        by = d.get("modifiedBy") or ""
        out.append({"at": e.get("time") or "", "folder": d.get("folder") or "", "name": d.get("label") or d.get("folder") or "", "path": d.get("path") or "", "did": "deleted" if d.get("action") == "deleted" else "changed", "dir": d.get("type") == "dir", "by": "" if by == me else names.get(by, by)})
    return {"changes": out}


# ----------------------------------------------------------------- changes

def words(given, what, most, needed=True):
    if not isinstance(given, str) or len(given) > most or needed and not given.strip() or not given.isprintable():
        raise ValueError(f"{what}: up to {most} letters")
    return given.strip()


def device_id(given):
    """A device's ID as Syncthing writes it, its check digits right."""
    got = asked("svc/deviceid", {"id": words(given, "Device ID", 200)})
    if not DEVICE.fullmatch(got.get("id") or ""):
        raise ValueError("That isn't a device ID. It's 56 letters and digits, in Syncthing on the other device under Show ID.")
    return got["id"]


def add_device(given):
    i, name = device_id(given.get("id")), words(given.get("name", ""), "Name", 100, needed=False)
    where = [a for a in re.split(r"[\s,]+", words(given.get("address", ""), "Address", 500, needed=False)) if a] or ["dynamic"]
    if not all(ADDRESS.fullmatch(a) for a in where):
        raise ValueError("An address looks like tcp://100.64.0.1:22000. Leave it empty to have the device found.")
    if any(d["deviceID"] == i for d in asked("config/devices")):  # adding it again would start it over
        raise ValueError("That device is here already.")
    asked("config/devices", body={"deviceID": i, "name": name, "addresses": where}, method="POST")
    unignore(i)
    return {"id": i}


def unignore(i):
    ignored = kept().get("ignored") or {}
    if ignored.pop(i, None) is not None:
        keep(ignored=ignored)


def share(given, device, on):
    conf = config_of("folders", given)
    config_of("devices", device)
    have = conf.get("devices") or []
    there = any(d["deviceID"] == device for d in have)
    if on != there:  # the others are handed back as they were, with their passwords
        patch("folders", given, {"devices": [*have, {"deviceID": device}] if on else [d for d in have if d["deviceID"] != device]})


def offered(given, device):
    got = ((asked("cluster/pending/folders") or {}).get(given) or {}).get("offeredBy", {}).get(device)
    if not got:
        raise ValueError("That folder isn't offered any more.")
    return got


def inside(a, b):
    a, b = a.rstrip("/") + "/", b.rstrip("/") + "/"
    return a.startswith(b) or b.startswith(a)


def accept_folder(given, device, path):
    """A folder another device offers: shared with it when it's here already,
    made at `path` on Syncthing's machine when it isn't."""
    offer, folders = offered(given, device), asked("config/folders")
    if any(f["id"] == given for f in folders):
        return share(given, device, True)
    path = words(path, "Where it goes", 1000).rstrip("/")
    if not path.startswith("/") or any(p in (".", "..") for p in path.split("/")):
        raise ValueError("Where it goes starts with /, as Syncthing sees its folders.")
    other = next((f for f in folders if inside(path, f.get("path") or "/")), None)
    if other:
        raise ValueError(f"That's in the same place as {other.get('label') or other['id']}, at {other['path']}. Pick another folder.")
    asked("config/folders", body={"id": given, "label": offer.get("label") or given, "path": path, "type": "receiveencrypted" if offer.get("receiveEncrypted") else "sendreceive", "devices": [{"deviceID": device}]}, method="POST")


def ignore_folder(given, device):
    """Kept with the device in Syncthing, as its own page does it."""
    offer, conf = offered(given, device), config_of("devices", device)
    have = [f for f in conf.get("ignoredFolders") or [] if f.get("id") != given]
    patch("devices", device, {"ignoredFolders": [*have, {"id": given, "label": offer.get("label") or "", "time": offer.get("time")}]})


def set_folder(given):
    """name, type, versions {type, n}: only the ones that are sent."""
    conf, change = config_of("folders", given.get("id")), {}
    if "name" in given:
        change["label"] = words(given["name"], "Name", 100)
    if "type" in given and given["type"] != conf.get("type"):
        if given["type"] not in TYPES or conf.get("type") not in TYPES:
            raise ValueError("A folder that's encrypted stays so. Take it out and add it again to change that.")
        change["type"] = given["type"]
    if "versions" in given:
        v, had = given["versions"], (conf.get("versioning") or {}).get("type") or ""
        kind, n = (v.get("type"), v.get("n", 0)) if isinstance(v, dict) else (None, 0)
        # A command of your own is set in Syncthing: from here, it would run what a page sends.
        if kind != had or kind in VERSIONS:
            if kind not in VERSIONS or type(n) is not int or not 0 <= n <= 36500 or kind == "simple" and n < 1:
                raise ValueError("versions: how old ones are kept, and a number")
            named = VERSIONS[kind]
            change["versioning"] = {"type": kind, "params": {named: str(n * 86400 if named == "maxAge" else n), **({"cleanoutDays": "0"} if kind == "simple" != had else {})} if named else {}}
    if change:
        patch("folders", given["id"], change)


def set_ignores(given, lines, was):
    if config_of("folders", given).get("paused"):  # it says there are none then
        raise ValueError("The folder is paused. Resume it to change what it ignores.")
    if not isinstance(lines, list) or not all(isinstance(x, str) and "\n" not in x and "\r" not in x and "\0" not in x for x in lines) or sum(map(len, lines)) > IGNORES:
        raise ValueError("ignores: lines of text")
    now = asked("db/ignores", {"folder": given})
    if now.get("error"):
        raise ValueError(f"Syncthing can't read them: {now['error']}")
    if (now.get("ignore") or []) != was:
        raise ValueError("They changed since you opened them. Open them again.")
    asked("db/ignores", {"folder": given}, body={"ignore": lines}, method="POST")


def rescan(given=""):
    if given and config_of("folders", given).get("paused"):
        raise ValueError("The folder is paused.")
    try:  # it answers when it's through, which can take an hour, and goes on without us
        asked("db/scan", {"folder": given} if given else None, method="POST", wait=4)
    except TimeoutError:
        pass
    except urllib.error.URLError as e:
        if not isinstance(e.reason, TimeoutError):
            raise


def pause(on, folder="", device=""):
    """One folder, one device, or without either every device."""
    if folder:
        config_of("folders", folder)
        patch("folders", folder, {"paused": on})
    elif device:
        config_of("devices", device)
        patch("devices", device, {"paused": on})
    else:
        asked("system/pause" if on else "system/resume", method="POST")


def its_type(given, wanted):
    if config_of("folders", given).get("type") != wanted:
        raise ValueError("The folder isn't of that type any more.")


def change(given):
    """do: pause or resume (folder, device or neither), scan (folder or not),
    add-device (id, name, address), ignore-device, unignore-device,
    accept-folder (folder, device, path), ignore-folder, share (folder,
    device, on), set (id, name, type, versions), ignores (folder, lines, was),
    override, revert, remove-folder, remove-device."""
    do, a_folder, device = given.get("do"), given.get("folder") or "", given.get("device") or ""
    if not isinstance(a_folder, str) or not isinstance(device, str):
        raise ValueError("folder and device: their ids")
    with _changing:
        if do in ("pause", "resume"):
            pause(do == "pause", a_folder, device)
        elif do == "scan":
            rescan(a_folder)
        elif do == "add-device":
            return {"ok": True, **add_device(given)}
        elif do == "ignore-device":
            i, name = device_id(device), words(given.get("name", ""), "Name", 200, needed=False)
            keep(ignored={**(kept().get("ignored") or {}), i: name or i[:7]})
            asked("cluster/pending/devices", {"device": i}, method="DELETE")
        elif do == "unignore-device":
            unignore(device)
        elif do == "accept-folder":
            accept_folder(a_folder, device, given.get("path"))
        elif do == "ignore-folder":
            ignore_folder(a_folder, device)
        elif do == "share":
            if type(given.get("on")) is not bool:
                raise ValueError("on: true or false")
            share(a_folder, device, given["on"])
        elif do == "set":
            set_folder(given)
        elif do == "ignores":
            set_ignores(a_folder, given.get("lines"), given.get("was"))
        elif do == "override":
            its_type(a_folder, "sendonly")
            asked("db/override", {"folder": a_folder}, method="POST")
        elif do == "revert":
            its_type(a_folder, "receiveonly")
            asked("db/revert", {"folder": a_folder}, method="POST")
        elif do == "remove-folder":
            config_of("folders", a_folder)
            asked(f"config/folders/{urllib.parse.quote(a_folder, safe='')}", method="DELETE")
        elif do == "remove-device":
            config_of("devices", device)
            if device == asked("system/status")["myID"]:
                raise ValueError("That's this device.")
            asked(f"config/devices/{device}", method="DELETE")
        else:
            raise ValueError("there's no such change")
    return {"ok": True}


def troubles():
    """For notifications: (folders that can't sync as (id, name, why), devices that ask)."""
    out = []
    for conf in asked("config/folders"):
        s = folder_status(conf)
        state = state_of(conf, s)
        if state in ("error", "errors"):
            n = max(s.get("errors") or 0, s.get("pullErrors") or 0)
            out.append((conf["id"], conf.get("label") or conf["id"], s.get("error") or s.get("invalid") or f"{n} file{'' if n == 1 else 's'} can't be synced"))
    return out, asking()["devices"]
