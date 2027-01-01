"""Sync in the register: Syncthing's folders and devices, and what goes wrong
with them: a folder that can't sync, two versions of a file, and a device that
asks to come in, which can call itself anything."""
import datetime as dt
import hashlib
import threading
import time

from features.files import locate
from features.sync_conflicts import conflicts
from features.syncthing import asked, troubles
from register import App, Happened, Thing, register
from register.day_shared import LONGEST, good, has, line, moment
from register.own_files import opener

_lock = threading.Lock()
_stuck, _apart = {}, {}  # when each was first seen here: a folder's trouble, a conflict
_looked = [False]


def folder(c):
    return Thing("syncfolder", c["id"], line(c.get("label") or c["id"], LONGEST), about="Paused" if c.get("paused") else "")


def device(d, outside=False):
    return Thing("syncdevice", d["deviceID"], line(d.get("name") or d["deviceID"][:7], LONGEST), about="Paused" if d.get("paused") else "", outside=outside)


def find(words, viewer):
    every = [*good(folder, asked("config/folders")), *good(device, asked("config/devices"))]
    return [t for t in every if has(words, t.title)]


def get(kind, key, viewer):
    make, path = (folder, "config/folders") if kind == "syncfolder" else (device, "config/devices")
    return next((t for t in good(make, asked(path)) if t.key == key), None)


# ------------------------------------------------------------- what happened

def stuck(folders, viewer):
    """Syncthing doesn't say since when, so it's when it was first seen here.
    Told once a day at most, also when adlerOS starts again."""
    now = time.time()
    with _lock:
        for gone in set(_stuck) - {i for i, *_ in folders}:
            del _stuck[gone]
        since = {i: _stuck.setdefault(i, now) for i, *_ in folders}
    for i, name, why in folders:
        yield Happened(f"sync-stuck-{i}-{dt.datetime.fromtimestamp(since[i], viewer).date()}", "stuck", since[i], folder({"id": i, "label": name}), f"{line(name)} isn't syncing: {line(why)}")


def apart(got):
    """A conflict's name has the time it was made, on a device that may have
    told us hours later. So it's when its file came here (ctime), and for one
    a later look round found, not before that look."""
    def first_seen(c):
        return locate(c["path"])[1].stat().st_ctime
    with _lock:
        new = dict(good(lambda c: (c["path"], max(first_seen(c), got["at"] if _looked[0] else 0)), (c for c in got["items"] if c["path"] not in _apart)))
        for gone in set(_apart) - {c["path"] for c in got["items"]}:
            del _apart[gone]
        _apart.update(new)
        _looked[0] = _looked[0] or bool(got["at"])
        since, real = dict(_apart), opener()

    def happened(c):
        name = f"“{line(c['name'])}”" if real(c["path"]) else "a file"  # not a hidden one's, nor one of the journal
        return Happened(f"sync-conflict-{hashlib.sha256(c['path'].encode(errors='replace')).hexdigest()[:24]}", "conflict", since[c["path"]], folder({"id": c["folder"], "label": c["label"]}), f"Two versions of {name} in {line(c['label'])}")
    return good(happened, got["items"])


def lately(since, viewer):
    folders, devices = troubles()

    def asks(d):
        one = device({"deviceID": d["id"], "name": d["name"]}, outside=True)
        return Happened(f"sync-asks-{d['id']}", "asks", moment(d["at"], viewer).timestamp(), one, f"{line(d['name'])} wants to sync with you")
    found = [*stuck(folders, viewer), *good(asks, devices), *apart(conflicts())]
    return sorted((h for h in found if since < h.at <= time.time()), key=lambda h: h.at)


register(App("sync", ("syncfolder", "syncdevice"), find=find, get=get, lately=lately,
             events={"stuck": "A folder can't sync", "conflict": "Two devices changed the same file", "asks": "A device wants to sync with you"}))
