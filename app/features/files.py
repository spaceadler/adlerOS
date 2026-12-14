"""My Computer's places (Desktop, User, Root): a path in one found safely
(no way out of its place), folders listed, the Trash, names checked, a
folder's members for a zip, and changes in Root asked of the helper."""
import json
import os
import re
import secrets
import shutil
import time
from pathlib import Path

from core.auth import admin_on
from core.config import DATA
from core.jobs import load_actions, queue_action
from core.util import write_private
from features.terminal import terminal_enabled



# The Files window's three places, each its own mount:
#   desktop  the Desktop folder (a homelab's mailbox/), read-write
#   user     your storage folder, read-write
#   root     the homelab's own folder, read-only. Changes there go through the
#            helper, in admin mode, and only while the machine allows
#            shell-level access (ADLEROS_TERMINAL=on, like the terminal).
# A place inside another (Root's mailbox/ and storage/) counts as itself.
PLACES = {
    "desktop": Path(os.environ.get("ADLEROS_DESKTOP_MOUNT", "/places/desktop")),
    "user": Path(os.environ.get("ADLEROS_FILES", "/storage")),
    "root": Path(os.environ.get("ADLEROS_ROOT_MOUNT", "/places/root")),
}
PLACE_LABELS = {"desktop": "Desktop", "user": "User", "root": "Root"}
WRITABLE = ("desktop", "user")
TRASH = ".trash"  # deleted files wait here, at the top of their place (Root's in User's)
FILE_REQUESTS = DATA / "agent" / "files"  # a change in Root, written out for the helper
TEXT_LIMIT = 2 * 1024 * 1024  # biggest file the editor opens
UPLOAD_LIMIT = 50 * 1024 ** 3
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".env",
                 ".sh", ".bash", ".py", ".js", ".ts", ".css", ".html", ".xml", ".csv", ".tsv", ".log", ".sql",
                 ".c", ".h", ".cpp", ".rs", ".go", ".java", ".lua", ".tex", ".typ", ".srt", ".vtt", ".service",
                 ".example", ".template", ".fish"}
KINDS = {"image": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp", ".svg", ".heic"},
         "video": {".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"},
         "audio": {".mp3", ".flac", ".ogg", ".opus", ".wav", ".m4a", ".aac", ".m4b"},
         "pdf": {".pdf"}, "archive": {".zip", ".tar", ".gz", ".tgz", ".xz", ".7z", ".rar", ".zst"}}
# What may be shown in the browser rather than downloaded; never HTML or SVG.
INLINE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
                ".webp": "image/webp", ".avif": "image/avif", ".bmp": "image/bmp", ".pdf": "application/pdf",
                ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg", ".ogg": "audio/ogg",
                ".opus": "audio/ogg", ".oga": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".m4b": "audio/mp4",
                ".flac": "audio/flac",
                ".txt": "text/plain; charset=utf-8"}


def place_host(place):
    """Where a place is on the host (ADLEROS_HOST_*), to see one inside another."""
    value = os.environ.get("ADLEROS_HOST_STORAGE" if place == "user" else f"ADLEROS_HOST_{place.upper()}", "")
    return os.path.normpath(value) if value.startswith("/") else ""


def place_on(place):
    # Storage needs no host path (older installs don't pass one); the others do.
    return PLACES[place].is_dir() and (place == "user" or bool(place_host(place)))


def places_on():
    return [p for p in PLACES if place_on(p)]


def nested(place):
    """[(other place, its path inside this one, as parts)], deepest first."""
    here = place_host(place)
    found = []
    for other in PLACES:
        there = place_host(other)
        if here and other != place and there.startswith(here + "/") and place_on(other):
            found.append((other, there[len(here) + 1:].split("/")))
    return sorted(found, key=lambda f: -len(f[1]))


def locate(path, must_exist=True):
    """(place, real path) for '/user/Documents/a.txt', else (None, None). '..'
    and links that lead out of their place are refused."""
    if not isinstance(path, str) or "\x00" in path or len(path) > 4096:
        return None, None
    parts = [p for p in path.split("/") if p not in ("", ".")]
    if not parts or ".." in parts or parts[0] not in PLACES or not place_on(parts[0]):
        return None, None
    place, rest = parts[0], parts[1:]
    for _ in PLACES:  # Root/storage/Desktop: one hop per place at most
        hop = next(((other, p) for other, p in nested(place) if rest[:len(p)] == p), None)
        if not hop:
            break
        place, rest = hop[0], rest[len(hop[1]):]
    top = PLACES[place].resolve()
    try:
        real = top.joinpath(*rest).resolve(strict=must_exist)
    except (OSError, RuntimeError):
        return None, None
    return (place, real) if real == top or real.is_relative_to(top) else (None, None)


def place_path(place, real):
    rel = real.relative_to(PLACES[place].resolve())
    return f"/{place}" + ("" if str(rel) == "." else f"/{rel}")


def is_top(place, real):
    return real == PLACES[place].resolve()


def is_kept(place, real):
    """A place itself, or a folder at Root's top (the homelab's backup/,
    containers/, dev/, beside mailbox/ and storage/): opened, never deleted,
    renamed or moved, whatever mode you're in."""
    if is_top(place, real):
        return True
    try:
        return place == "root" and real.parent == PLACES["root"].resolve() and real.is_dir() and not real.is_symlink()
    except OSError:
        return False


def root_writes(sid):
    """Whether Root may change now: this login's admin mode, and the machine
    allows it."""
    return admin_on(sid) and terminal_enabled()


def good_name(name):
    return (isinstance(name, str) and 0 < len(name) <= 255 and "/" not in name and "\x00" not in name
            and name not in (".", "..", TRASH) and name.isprintable())


def file_kind(path, is_dir):
    if is_dir:
        return "folder"
    suffix = path.suffix.lower()
    if suffix in TEXT_SUFFIXES or path.name in ("Dockerfile", "Makefile", ".gitignore", "README", ".env", ".stignore"):
        return "text"
    return next((k for k, sufs in KINDS.items() if suffix in sufs), "file")


def list_folder(place, real):
    entries = []
    top = PLACES[place].resolve()
    here = real.relative_to(top)
    inner = {"/".join(parts): other for other, parts in nested(place)}
    for child in real.iterdir():
        if real == top and child.name == TRASH:
            continue
        try:
            st = child.stat()
            is_dir = child.is_dir()
        except OSError:
            continue  # a broken link
        link = child.is_symlink()
        # A link that leads out of its place is shown, but can't be opened.
        outside = link and not child.resolve().is_relative_to(top)
        entry = {"name": child.name, "dir": is_dir, "size": None if is_dir else st.st_size,
                 "mtime": st.st_mtime, "kind": file_kind(child, is_dir), "link": link, "outside": outside}
        other = inner.get(str(here / child.name) if str(here) != "." else child.name)
        if other and is_dir and not link:
            entry["place"] = other  # Root's mailbox/: opening it opens the Desktop
        elif place == "root" and real == top and is_dir and not link:
            entry["kept"] = True  # Root's backup/, containers/, dev/: opened, never changed
        entries.append(entry)
    entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    return entries


# Already squeezed (pictures, sound, video, archives): packed fast, not hard.
ZIP_SQUEEZED = {".zip", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".zst", ".jpg", ".jpeg", ".png", ".gif",
                ".webp", ".heic", ".avif", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".mp4", ".m4v",
                ".mkv", ".mov", ".webm", ".avi", ".pdf", ".epub", ".docx", ".xlsx", ".pptx", ".odt", ".woff2"}


def zip_members(place, folder):
    """(name in the zip, real path) for a folder and everything in it, the
    folder's own name first. Left out: links to folders, links that lead out
    of the place, anything that isn't a plain file (a pipe would never end),
    and the place's Trash."""
    top = PLACES[place].resolve()
    for dirpath, dirnames, filenames in os.walk(folder):
        here = Path(dirpath)
        dirnames[:] = sorted(d for d in dirnames
                             if not (here / d).is_symlink() and not (here == top and d == TRASH))
        rel = here.relative_to(folder)
        arc = folder.name if str(rel) == "." else f"{folder.name}/{rel.as_posix()}"
        yield arc + "/", here
        for name in sorted(filenames):
            real = here / name
            try:
                if real.is_symlink() and not real.resolve(strict=True).is_relative_to(top):
                    continue
                if not real.is_file():
                    continue
            except (OSError, RuntimeError):
                continue
            yield f"{arc}/{name}", real


def unique_name(folder, name):
    """name, or 'name (2).ext' if that's taken."""
    candidate, n = folder / name, 2
    stem, suffix = Path(name).stem, Path(name).suffix
    while candidate.exists() or candidate.is_symlink():
        candidate = folder / f"{stem} ({n}){suffix}"
        n += 1
    return candidate


def to_trash(place, real):
    """Into the place's Trash, with where it came from."""
    slot = PLACES[place] / TRASH / f"{int(time.time() * 1000)}-{secrets.token_hex(3)}"
    slot.mkdir(parents=True)
    (slot / "meta.json").write_text(json.dumps({"from": place_path(place, real), "deleted": time.time()}))
    shutil.move(str(real), str(slot / real.name))


def trash_items():
    items = []
    for place in WRITABLE:
        trash = PLACES[place] / TRASH
        if not place_on(place) or not trash.is_dir():
            continue
        for entry in trash.iterdir():
            try:
                meta = json.loads((entry / "meta.json").read_text())
                inside = next(p for p in entry.iterdir() if p.name != "meta.json")
            except (OSError, ValueError, StopIteration):
                continue
            origin = meta.get("from", "")
            if not any(origin == f"/{p}" or origin.startswith(f"/{p}/") for p in PLACES):
                origin = "/user" + origin  # from before there were places
            items.append({"id": f"{place}/{entry.name}", "name": inside.name, "from": origin,
                          "deleted": meta.get("deleted", 0), "dir": inside.is_dir()})
    return sorted(items, key=lambda i: -i["deleted"])


def trash_slot(item_id):
    """(place, slot folder) for a Trash item's id, else (None, None)."""
    match = re.fullmatch(r"(desktop|user)/(\d+-[0-9a-f]{6})", str(item_id))
    if not match or not place_on(match[1]):
        return None, None
    slot = PLACES[match[1]] / TRASH / match[2]
    return (match[1], slot) if slot.is_dir() and not slot.is_symlink() else (None, None)


def root_request(op, **details):
    """Queues a change in Root for the helper: the details in a file of their
    own (paths and text don't fit an action's parameters), its name the
    action's one parameter."""
    token = secrets.token_hex(16)
    FILE_REQUESTS.mkdir(parents=True, exist_ok=True)
    write_private(FILE_REQUESTS / f"{token}.json", json.dumps({"op": op, "created": time.time(), **details}))
    actions = load_actions()
    if "files-root" not in actions:
        return None, "this adlerOS's helper can't change Root"
    job, busy = queue_action("files-root", {"request": token}, actions)
    if busy:
        (FILE_REQUESTS / f"{token}.json").unlink(missing_ok=True)
        return None, f"the helper is busy ({busy.get('label', 'something else')}); try again when it's done"
    return job, None
