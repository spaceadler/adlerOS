"""Search's index of every file in your places by name, kept fresh in the
background (sooner after a change), and searched."""
import os
import re
import sys
import threading
import time
from pathlib import Path

from features.files import PLACES, file_kind, nested, places_on



# Search (Alt+Space) finds files by name in every place: from an index made
# in the background, again every SEARCH_EVERY seconds and soon after
# anything changes through My Computer. Hidden files and folders (and the
# Trash) are left out; a place inside another (Root's storage/) is listed
# once, as itself.
SEARCH_EVERY = 1800  # a look round takes a minute on a Raspberry Pi
SEARCH_SOON = 10  # seconds after a change
SEARCH_MAX = 500_000  # files and folders, at most
SEARCH_SKIP = {"node_modules", "__pycache__", "venv"}
_search = {"paths": [], "keys": [], "at": 0.0, "full": False}
_search_lock = threading.Lock()
_search_wake = threading.Event()


def search_key(name):
    """What a name is found by: lower case, with - _ . as spaces."""
    return re.sub(r"[-_.]+", " ", name.lower())


def index_places(each=None):
    """Every place's files and folders; each(paths, keys) after each place,
    so the first look round after a start can be searched as it goes."""
    paths, keys = [], []
    for place in places_on():
        skip = {tuple(p) for _, p in nested(place)}
        stack = [(str(PLACES[place]), ())]
        while stack and len(paths) < SEARCH_MAX:
            folder, rel = stack.pop()
            try:
                with os.scandir(folder) as found:
                    entries = list(found)
            except OSError:
                continue
            for entry in entries:
                if entry.name.startswith(".") or entry.name in SEARCH_SKIP:
                    continue
                sub = (*rel, entry.name)
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                except OSError:
                    continue
                if is_dir and sub in skip:
                    continue
                paths.append("/" + "/".join((place, *sub)) + ("/" if is_dir else ""))  # a folder ends in /
                keys.append(search_key(entry.name))
                if is_dir:
                    stack.append((entry.path, sub))
        if each:
            each(list(paths), list(keys))
    return paths, keys


def search_indexer():
    try:  # behind everything else on the CPU: this thread only
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 15)
    except (OSError, AttributeError):
        pass
    def partly(paths, keys):  # before the first whole look: what's found so far
        with _search_lock:
            if not _search["at"]:
                _search.update(paths=paths, keys=keys)

    while True:
        try:
            paths, keys = index_places(partly)
            with _search_lock:
                _search.update(paths=paths, keys=keys, at=time.time(), full=len(paths) >= SEARCH_MAX)
        except Exception as e:  # a bad folder never stops the server
            print(f"file search: couldn't look round ({e})", file=sys.stderr, flush=True)
        if _search_wake.wait(SEARCH_EVERY):
            time.sleep(SEARCH_SOON)  # a burst of changes: one look after
        _search_wake.clear()


def searched():
    """Every file and folder (one ending in /) of your places, as last seen."""
    with _search_lock:
        return _search["paths"]


def search_files(q, limit=40):
    """The files and folders whose names have every word of q in them,
    best first: names that start with it, then that have it as a word."""
    words = search_key(q).split()
    if not words:
        return {"items": [], "more": 0}
    with _search_lock:
        paths, keys, at = _search["paths"], _search["keys"], _search["at"]
    longest = max(words, key=len)
    hits = [i for i, key in enumerate(keys) if longest in key]
    rest = [w for w in words if w != longest]
    hits = [i for i in hits if all(w in keys[i] for w in rest)]
    whole = " ".join(words)
    hits.sort(key=lambda i: (0 if keys[i].startswith(whole) else 1 if f" {whole}" in f" {keys[i]}" else 2,
                             len(paths[i])))
    items = []
    for i in hits[:limit]:
        path = paths[i]
        is_dir = path.endswith("/")
        path = path.rstrip("/")
        items.append({"path": path, "name": path.rsplit("/", 1)[-1], "dir": is_dir,
                      "kind": file_kind(Path(path), is_dir)})
    return {"items": items, "more": max(0, len(hits) - limit), "ready": at > 0}
