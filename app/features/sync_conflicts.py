"""Sync's conflicts: two devices changed a file, so Syncthing kept one under
its name and set the other aside as NAME.sync-conflict-DATE-TIME-DEVICE.EXT.
Finds those in the synced folders adlerOS can see, shows both, and lets you
keep one. The other goes to the Trash.

Syncthing says where a folder is as it sees it (/storage/Notes in its
container). The marker it leaves in each has the folder's id in it, which
tells which of your folders that is."""
import datetime as dt
import difflib
import os
import re
import threading
import time

from features.files import PLACES, TRASH, WRITABLE, file_kind, locate, place_host, place_path, places_on, to_trash
from features.search import _search_wake
from features.syncthing import asked, called

NAME = re.compile(r"(.*)\.sync-conflict-(\d{8})-(\d{6})(?:-([A-Z2-7]{7}))?(\.[^.]*)?", re.S)
SKIP = {".stversions", ".stfolder", TRASH}
MOST, FRESH = 500, 300  # conflicts listed, and seconds a look round is good for
TEXT, LINES = 512 * 1024, 4000  # as much of each is compared
_look = {"items": [], "at": 0.0, "looking": False, "error": ""}
_lock, _keeping = threading.Lock(), threading.Lock()


# ------------------------------------------------- where the folders are

def marked(real, given):
    """Whether this folder has the marker of that one."""
    try:
        for f in (real / ".stfolder").iterdir():
            if f.name.startswith("syncthing-folder-") and f"folderID: {given}" in f.read_text(errors="replace")[:4096].splitlines():
                return True
    except OSError:
        pass
    return False


def guesses(path):
    """Where a path of Syncthing's could be among your places: by the
    machine's own path, then by how it ends."""
    path = os.path.normpath(path)
    for place in places_on():
        host = place_host(place)
        if host and (path + "/").startswith(host + "/"):
            yield f"/{place}{path[len(host):]}"
    parts = [p for p in path.split("/") if p]
    for i in range(len(parts) + 1):
        for place in places_on():
            yield "/".join(("", place, *parts[i:]))


def tops():
    """Your places and the folders in them, two deep."""
    for place in places_on():
        yield f"/{place}"
        for one in below(f"/{place}"):
            yield one
            yield from below(one)


def below(path):
    try:
        with os.scandir(locate(path)[1]) as found:
            return [f"{path}/{e.name}" for e in found if e.is_dir(follow_symlinks=False) and e.name != TRASH]
    except (OSError, TypeError):
        return []


def seen_folders():
    """{folder id: (its name, its path in Files, the real one)} of those adlerOS can see."""
    out, rest = {}, []
    for conf in asked("config/folders"):
        found = at_one_of(conf["id"], guesses(conf.get("path") or ""))
        if found:
            out[conf["id"]] = (conf.get("label") or conf["id"], *found)
        else:
            rest.append(conf)
    if rest:
        there = list(tops())
        for conf in rest:
            found = at_one_of(conf["id"], there)
            if found:
                out[conf["id"]] = (conf.get("label") or conf["id"], *found)
    return out


def at_one_of(given, paths):
    for path in paths:
        place, real = locate(path)
        if real and real.is_dir() and marked(real, given):
            return place_path(place, real), real
    return None


# ----------------------------------------------------------- finding them

def walk(top):
    stack = [str(top)]
    while stack:
        try:
            with os.scandir(stack.pop()) as found:
                for e in found:
                    if e.is_dir(follow_symlinks=False):
                        if e.name not in SKIP:
                            stack.append(e.path)
                    elif ".sync-conflict-" in e.name and NAME.fullmatch(e.name) and e.is_file(follow_symlinks=False):
                        yield e.path
        except OSError:
            continue


def main_of(name):
    m = NAME.fullmatch(name)
    return m[1] + (m[5] or "") if m else ""


def stamp(real):
    try:
        st = real.lstat()
        return {"size": st.st_size, "at": st.st_mtime, "stamp": f"{st.st_mtime_ns}-{st.st_size}"}
    except OSError:
        return None


def conflict(place, real, folder, name, names):
    """One of them, as the page has it. The device in the name is the one whose
    change took the file's own name, not the one that was set aside."""
    m, main = NAME.fullmatch(real.name), real.with_name(main_of(real.name))
    try:
        when = dt.datetime.strptime(m[2] + m[3], "%Y%m%d%H%M%S").isoformat()
    except ValueError:
        when = ""
    return {"path": place_path(place, real), "main": place_path(place, main), "name": main.name, "folder": folder, "label": name, "when": when, "by": names.get(m[4] or "", m[4] or ""), "kind": file_kind(main, False), "root": place not in WRITABLE, "aside": stamp(real), "now": stamp(main)}


def look_round():
    try:
        names, items, had = called(asked("config/devices")), {}, _look["items"]
        for i, (name, path, real) in seen_folders().items():
            for file in walk(real):
                # Through Files' own way of finding it: Root's storage/ is User.
                place, at = locate(path + file[len(str(real)):])
                if at and at.is_file():
                    one = conflict(place, at, i, name, names)
                    items.setdefault(one["path"], one)
                if len(items) >= MOST:
                    break
        done = {"items": sorted(items.values(), key=lambda c: c["when"], reverse=True), "error": ""}
    except Exception as e:  # Syncthing went away meanwhile, say
        print(f"sync conflicts: {e!r}"[:300], flush=True)
        done = {"items": had if "had" in locals() else [], "error": "Syncthing didn't answer."}
    with _lock:
        _look.update(done, at=time.time(), looking=False)


def conflicts(again=False):
    """What the last look round found. A new one starts when that's old."""
    with _lock:
        if not _look["looking"] and (again or time.time() - _look["at"] > FRESH):
            _look["looking"] = True
            threading.Thread(target=look_round, name="sync-conflicts", daemon=True).start()
        return {"looking": _look["looking"], "at": _look["at"], "error": _look["error"], "items": [c for c in _look["items"] if (locate(c["path"])[1])], "full": len(_look["items"]) >= MOST}


def found(path):
    """(place, real path, folder id, its name) of a conflict in a synced folder."""
    place, real = locate(path)
    if real and NAME.fullmatch(real.name) and real.is_file() and not SKIP & set(real.relative_to(PLACES[place].resolve()).parts):
        for i, (name, top, _) in seen_folders().items():
            if place_path(place, real).startswith(top.rstrip("/") + "/") or place != "root" and top.startswith("/root") and real_inside(real, top):
                return place, real, i, name
    raise ValueError("That conflict isn't there any more.")


def real_inside(real, top):
    """For a synced folder in Root with another place inside it."""
    host = lambda p: next((f"{place_host(x)}{p[len(x) + 1:]}" for x in PLACES if (p + "/").startswith(f"/{x}/") and place_host(x)), "")
    place = next(p for p in WRITABLE if real.is_relative_to(PLACES[p].resolve()))
    a, b = host(place_path(place, real)), host(top)
    return bool(a and b) and a.startswith(b + "/")


# ------------------------------------------------------------- both of them

def text_in(real):
    """Its text, None when it's something else or long."""
    try:
        if real.stat().st_size > TEXT:
            return None
        data = real.read_bytes()
        return None if b"\0" in data else data.decode()
    except (OSError, UnicodeDecodeError):
        return None


def beside(a, b):
    """Two texts as parts: {"same": lines}, or {"now": lines, "aside": lines}
    where they differ."""
    a, b, out = a.splitlines(), b.splitlines(), []
    if max(len(a), len(b)) > LINES:
        return [{"now": a[:LINES], "aside": b[:LINES], "cut": True}]
    for how, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=len(a) > 500).get_opcodes():
        out.append({"same": a[i:j]} if how == "equal" else {"now": a[i:j], "aside": b[k:l]})
    return out


def pair(path):
    place, real, i, name = found(path)
    one = conflict(place, real, i, name, called(asked("config/devices")))
    main = real.with_name(main_of(real.name))
    a, b = text_in(main) if one["now"] else None, text_in(real)
    if a is not None and b is not None:
        return {**one, "parts": beside(a, b), "same": a == b}
    return {**one, "parts": None, "same": False, "text": b if one["now"] is None else None}


def take_name(real, main):
    """The one set aside gets the file's own name, unless Syncthing was
    quicker and brought a new one: then nothing is written over."""
    try:
        os.link(real, main)
        real.unlink()
        return
    except FileExistsError:
        pass
    except OSError:  # a disk without hard links
        if not os.path.lexists(main):
            real.rename(main)
            return
    raise ValueError("A new version came in just now. Look at them again.")


def keep_one(path, which, seen):
    """which: "now" (the one under the file's name) or "aside". The other goes
    to the Trash. seen: both stamps as they were shown, so nothing newer goes."""
    if which not in ("now", "aside"):
        raise ValueError("which: now or aside")
    with _keeping:
        place, real, _, _ = found(path)
        if place not in WRITABLE:
            raise ValueError("Root is changed through My Computer, in admin mode.")
        main = real.with_name(main_of(real.name))
        now, aside = stamp(main), stamp(real)
        if not isinstance(seen, dict) or (now or {}).get("stamp") != seen.get("now") or aside["stamp"] != seen.get("aside"):
            raise ValueError("One of them changed since you opened this. Look at them again.")
        if now and (main.is_symlink() or not main.is_file()):
            raise ValueError("The other one isn't a file.")
        if which == "now":
            if not now:
                raise ValueError("The other one is gone, so this is the only one.")
            to_trash(place, real)
        else:
            if now:
                to_trash(place, main)
            take_name(real, main)
        _search_wake.set()
    return {"ok": True, "path": place_path(place, main), "trashed": bool(now)}
