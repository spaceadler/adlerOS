"""My Computer: folders and files in the Desktop, User and Root places,
the editor's text, downloads (a file, a folder as a zip, a share link),
uploads, and every change: new folders, renames, the Trash, copies and
moves. Root changes only through the helper (root_change)."""
import functools
import json
import os
import secrets
import shutil
import time
from pathlib import Path

from web.router import get, post, put

from core.util import write_private
from features.files import (PLACES, PLACE_LABELS, TEXT_LIMIT, TRASH, UPLOAD_LIMIT, WRITABLE, good_name,
                            is_kept, is_top, list_folder, locate, place_host, place_path, places_on,
                            root_request, root_writes, to_trash, trash_items, trash_slot, unique_name)
from features.links import links_moved
from features.search import _search_wake, search_files
from features.shares import (SHARES, SHARE_DAYS, SHARE_MAX, SHARE_TOKEN, _shares_lock, share_file,
                             share_paths, shares)
from features.terminal import terminal_enabled
from features.transfers import TASKS, _transfers_lock, transfer

CHANGE = 256 * 1024             # a change's JSON: up to 500 paths
TEXT_SAVE = TEXT_LIMIT * 2 + 4096  # the editor's text, escaped in JSON


def changes_files(answer):
    """A change that may change what search should find."""
    @functools.wraps(answer)
    def changing(req):
        _search_wake.set()
        return answer(req)
    return changing


def in_trash(place, real):
    return place in WRITABLE and real.is_relative_to(PLACES[place].resolve() / TRASH)


def root_refused(req):
    """Sends why Root can't change right now (and says so), else False."""
    if not req.admin():
        req.send_json(403, {"error": "Root is read-only. Switch admin mode on (Settings) to change it.", "admin": True})
        return True
    if not terminal_enabled():
        req.send_json(403, {"error": "Root is read-only on this machine: changing it needs ADLEROS_TERMINAL=on, like the terminal."})
        return True
    return False


def root_change(req, op, **details):
    """A change in Root, done by the helper: the page waits for the job."""
    if root_refused(req):
        return None
    job, error = root_request(op, **details)
    if error:
        return req.send_json(409, {"error": error})
    return req.send_json(202, {"ok": True, "job": job})


# ---------------------------------------------------------------- reading

@get("/api/files", storage=True)
def folder(req):
    """A folder's entries; at / the places themselves."""
    on = places_on()
    rel = req.arg("path", "/")
    # Each place, and where it is on the machine (for Copy location): none if unknown.
    places = [{"place": p, "name": PLACE_LABELS[p], "host": place_host(p) or None} for p in on]
    if rel.strip("/") == "":
        entries = [{"name": PLACE_LABELS[p], "dir": True, "size": None, "mtime": None, "kind": "folder",
                    "link": False, "outside": False, "place": p} for p in on]
        return req.send_json(200, {"path": "/", "place": None, "places": places, "entries": entries,
                                   "writable": False, "admin": req.admin()})
    place, real = locate(rel)
    if not real or not real.is_dir():
        return req.send_json(404, {"error": "no such folder"})
    try:
        entries = list_folder(place, real)
    except OSError as e:
        return req.send_json(403, {"error": f"can't read it: {e.strerror}"})
    shared = share_paths()
    if shared:
        here = place_path(place, real)
        for entry in entries:
            until = shared.get(f"{here}/{entry['name']}")
            if until and not entry["dir"]:
                entry["shared"] = until  # Stop sharing, in its menu
    return req.send_json(200, {"path": place_path(place, real), "place": place, "places": places,
                               "entries": entries, "writable": place in WRITABLE or root_writes(req.login_id),
                               "admin": req.admin(), "rootAllowed": terminal_enabled()})


@get("/api/files/trash", storage=True)
def trash(req):
    return req.send_json(200, {"items": trash_items()})


@get("/api/files/search", storage=True)
def search(req):
    return req.send_json(200, search_files(req.arg("q")[:200]))


@get("/api/files/tasks", storage=True)
def transfers(req):
    """Copies and moves under way."""
    with _transfers_lock:
        return req.send_json(200, {"tasks": list(TASKS.values())})


@get("/api/files/zip", storage=True)
def folder_zip(req):
    place, real = locate(req.arg("path", "/"))
    if not real or not real.is_dir():
        return req.send_json(404, {"error": "no such folder"})
    return req.send_zip(place, real)


@get("/api/files/text", storage=True)
def text(req):
    place, real = locate(req.arg("path", "/"))
    if not real or not real.is_file():
        return req.send_json(404, {"error": "no such file"})
    st = real.stat()
    if st.st_size > TEXT_LIMIT:
        return req.send_json(413, {"error": "too big to edit here (over 2 MB); download it instead"})
    try:
        text = real.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return req.send_json(415, {"error": "not a text file (or not UTF-8)"})
    return req.send_json(200, {"path": place_path(place, real), "place": place, "text": text,
                               "mtime": st.st_mtime, "writable": place in WRITABLE or root_writes(req.login_id)})


@get("/api/files/raw", storage=True)
def raw(req):
    place, real = locate(req.arg("path", "/"))
    if not real or not real.is_file():
        return req.send_json(404, {"error": "no such file"})
    return req.send_file_stream(real, inline=req.arg("inline", "0") == "1")


@get("/s/", public=True)
def shared_file(req):
    # A share link: no login, but only for those adlerOS answers at all.
    real = share_file(req.rest)
    if not real:
        return req.send(404, b"This share link has run out or was stopped, or its file was moved.", csp="default-src 'none'")
    return req.send_file_stream(real, inline=False)


# ---------------------------------------------------------------- sharing

@post("/api/files/share", storage=True, body=CHANGE)
@changes_files
def share(req):
    # A share link (the page made its token). Anything you can download
    # can be shared: nothing in the file changes.
    place, real = locate(req.body.get("path"))
    token, days = req.body.get("token"), req.body.get("days")
    if (not real or not real.is_file() or not isinstance(token, str) or not SHARE_TOKEN.fullmatch(token)
            or type(days) is not int or days not in SHARE_DAYS):
        return req.send_json(400, {"error": "expected a file, a token and days (1, 7 or 30)"})
    with _shares_lock:
        links = shares()
        if token in links:
            return req.send_json(409, {"error": "that link exists already"})
        if len(links) >= SHARE_MAX:
            return req.send_json(409, {"error": f"{SHARE_MAX} links are running already; stop some first"})
        until = time.time() + days * 86400
        links[token] = {"path": place_path(place, real), "until": until}
        write_private(SHARES, json.dumps(links, separators=(",", ":")))
    return req.send_json(200, {"ok": True, "until": until})


@post("/api/files/unshare", storage=True, body=CHANGE)
@changes_files
def unshare(req):
    # Every link to that file stops working.
    place, real = locate(req.body.get("path"), must_exist=False)
    if not real:
        return req.send_json(400, {"error": "expected a file's path"})
    where = place_path(place, real)
    with _shares_lock:
        links = shares()
        kept = {t: link for t, link in links.items() if link["path"] != where}
        write_private(SHARES, json.dumps(kept, separators=(",", ":")))
    return req.send_json(200, {"ok": True, "stopped": len(links) - len(kept)})


# ---------------------------------------------------------------- changing

@post("/api/files/text", storage=True, body=TEXT_SAVE)
@changes_files
def save_text(req):
    # Save from the editor; with "mtime", only if nobody changed it since.
    body = req.body
    place, real = locate(body.get("path"), must_exist=False)
    text = body.get("text")
    if not real or is_top(place, real) or in_trash(place, real) or not isinstance(text, str):
        return req.send_json(400, {"error": "expected path and text"})
    data = text.encode("utf-8")
    if len(data) > TEXT_LIMIT:
        return req.send_json(413, {"error": "too big (over 2 MB)"})
    if place == "root":
        return root_change(req, "text", path=place_path(place, real), text=text, mtime=body.get("mtime"))
    if real.exists():
        if not real.is_file():
            return req.send_json(409, {"error": "that's a folder"})
        if isinstance(body.get("mtime"), (int, float)) and abs(real.stat().st_mtime - body["mtime"]) > 0.001:
            return req.send_json(409, {"error": "changed since you opened it", "conflict": True})
    elif body.get("mtime") is not None or not real.parent.is_dir():
        return req.send_json(404, {"error": "it's gone, or its folder is"})
    if body.get("create") is True and real.exists():
        return req.send_json(409, {"error": "there's one by that name already", "exists": True})
    tmp = real.with_name(f".{real.name}.{secrets.token_hex(4)}.saving")
    tmp.write_bytes(data)
    if real.exists():
        os.chmod(tmp, real.stat().st_mode & 0o7777)
    os.replace(tmp, real)
    return req.send_json(200, {"ok": True, "mtime": real.stat().st_mtime, "path": place_path(place, real)})


@post("/api/files/mkdir", storage=True, body=CHANGE)
@changes_files
def mkdir(req):
    place, parent = locate(req.body.get("path", ""))
    if not parent or not parent.is_dir() or in_trash(place, parent) or not good_name(req.body.get("name")):
        return req.send_json(400, {"error": "a folder name, without /"})
    if place == "root":
        return root_change(req, "mkdir", path=place_path(place, parent), name=req.body["name"])
    target = parent / req.body["name"]
    if target.exists():
        return req.send_json(409, {"error": "there's already something called that"})
    target.mkdir()
    return req.send_json(200, {"ok": True, "path": place_path(place, target)})


@post("/api/files/rename", storage=True, body=CHANGE)
@changes_files
def rename(req):
    place, real = locate(req.body.get("path"))
    if not real or is_kept(place, real) or in_trash(place, real) or not good_name(req.body.get("name")):
        return req.send_json(400, {"error": "a new name, without /"})
    if place == "root":
        return root_change(req, "rename", path=place_path(place, real), name=req.body["name"])
    target = real.parent / req.body["name"]
    if target.exists():
        return req.send_json(409, {"error": "there's already something called that"})
    was = place_path(place, real)
    real.rename(target)
    links_moved(was, place_path(place, target))
    return req.send_json(200, {"ok": True, "path": place_path(place, target)})


@post("/api/files/delete", storage=True, body=CHANGE)
@changes_files
def delete(req):
    # Into the Trash, not gone: restore from the Trash view.
    paths = req.body.get("paths")
    if not isinstance(paths, list) or not 0 < len(paths) <= 500:
        return req.send_json(400, {"error": "expected paths"})
    found = [locate(p) for p in paths]
    if any(not real or is_kept(place, real) or in_trash(place, real) for place, real in found):
        return req.send_json(400, {"error": "can't delete that (a place itself, a folder at Root's top, or something already in the Trash)"})
    in_root = [place_path(place, real) for place, real in found if place == "root"]
    if in_root and root_refused(req):
        return None
    moved = 0
    for place, real in found:
        if place in WRITABLE:
            to_trash(place, real)
            moved += 1
    if in_root:
        return root_change(req, "delete", paths=in_root)
    return req.send_json(200, {"ok": True, "moved": moved})


def move_or_copy(req, what):
    paths, to = req.body.get("paths"), req.body.get("to")
    if not isinstance(paths, list) or not 0 < len(paths) <= 500:
        return req.send_json(400, {"error": "expected paths"})
    dest, folder = locate(to)
    if not folder or not folder.is_dir() or in_trash(dest, folder):
        return req.send_json(400, {"error": "pick a folder to put them in"})
    sources = [locate(p) for p in paths]
    for place, src in sources:
        if not src or in_trash(place, src) or (what == "move" and is_kept(place, src)):
            return req.send_json(400, {"error": f"can't {what} that"})
        if folder == src or folder.is_relative_to(src):
            return req.send_json(400, {"error": "a folder can't go inside itself"})
    if what == "move" and all(src.parent == folder for _, src in sources):
        return req.send_json(200, {"ok": True, "task": None})  # already there
    if dest == "root" or (what == "move" and any(place == "root" for place, _ in sources)):
        return root_change(req, what, paths=[place_path(p, s) for p, s in sources], to=place_path(dest, folder))
    task = transfer(sources, folder, copy=what == "copy", dest=dest)
    return req.send_json(200, {"ok": True, "task": task})


@post("/api/files/move", storage=True, body=CHANGE)
@changes_files
def move(req):
    return move_or_copy(req, "move")


@post("/api/files/copy", storage=True, body=CHANGE)
@changes_files
def copy(req):
    return move_or_copy(req, "copy")


def out_of_trash(req, ids, empty):
    """Each Trash item back where it was (or, its folder gone, to the top
    of its place), or with empty, gone for good."""
    if not isinstance(ids, list):
        return req.send_json(400, {"error": "expected ids"})
    done, to_root = 0, []
    for item_id in ids:
        place, slot = trash_slot(item_id)
        if not slot:
            continue
        if empty:
            shutil.rmtree(slot)
            done += 1
            continue
        item = next((p for p in slot.iterdir() if p.name != "meta.json"), None)
        try:
            origin = json.loads((slot / "meta.json").read_text()).get("from", "")
        except (OSError, ValueError):
            origin = ""
        if not any(origin == f"/{p}" or origin.startswith(f"/{p}/") for p in PLACES):
            origin = "/user" + (origin or "/" + (item.name if item else ""))
        if origin.startswith("/root/"):
            to_root.append(item_id)
            continue
        back, parent = locate(str(Path(origin).parent))
        if not parent or not parent.is_dir() or back not in WRITABLE:
            parent = PLACES[place].resolve()  # its folder is gone: the top of its place
        if item:
            shutil.move(str(item), str(unique_name(parent, item.name)))
        shutil.rmtree(slot)
        done += 1
    if to_root:
        return root_change(req, "restore", ids=to_root)
    return req.send_json(200, {"ok": True, "done": done})


@post("/api/files/restore", storage=True, body=CHANGE)
@changes_files
def restore(req):
    return out_of_trash(req, req.body.get("ids"), empty=False)


@post("/api/files/empty-trash", storage=True, body=CHANGE)
@changes_files
def empty_trash(req):
    return out_of_trash(req, [i["id"] for i in trash_items()], empty=True)


@put("/api/files/upload", storage=True)
@changes_files
def upload(req):
    """PUT /api/files/upload?dir=/user/Documents&name=a.pdf, the file as the
    body. A cross-site page can't send a PUT with your cookie."""
    place, folder = locate(req.arg("dir"))
    name = req.arg("name")
    length = req.length()
    if place == "root":
        return req.send_json(400, {"error": "Root takes no uploads: upload to the Desktop or User, then move it"})
    if not folder or not folder.is_dir() or not good_name(name) or folder.is_relative_to(PLACES[place].resolve() / TRASH):
        return req.send_json(400, {"error": "a folder and a file name"})
    if not 0 <= length <= UPLOAD_LIMIT:
        return req.send_json(413, {"error": "too big"})
    target = folder / name
    if target.exists() and req.arg("replace", "0") != "1":
        target = unique_name(folder, name)
    part = folder / f".{name}.{secrets.token_hex(4)}.part"
    try:
        with open(part, "wb") as f:
            left = length
            while left > 0:
                chunk = req.rfile.read(min(1024 * 1024, left))
                if not chunk:
                    raise OSError("the upload stopped part-way")
                f.write(chunk)
                left -= len(chunk)
        os.replace(part, target)
    except OSError as e:
        part.unlink(missing_ok=True)
        return req.send_json(500, {"error": str(e)})
    return req.send_json(200, {"ok": True, "path": place_path(place, target), "name": target.name})
