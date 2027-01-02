"""Saving something from a chat or a mail where you say: into a folder in
Files, your Gallery, or Documents. Its name comes from somebody else, so it's
made into a plain one that can't name a folder, and nothing that's there is
ever written over: the new one gets a number."""
import datetime as dt
import json
import mimetypes
import secrets
import tempfile
from pathlib import Path

from core.config import DATA
from features.chats_clean import safe_name
from features.documents import documents_status, paperless_post_file
from features.files import WRITABLE, good_name, locate, place_path
from features.gallery import immich, immich_open
from features.local_media import DOCUMENT_SUFFIXES, media_root

PIECE, BYTES = 1 << 20, 240          # read at once; of a file's name, room for a number left
DOCUMENT_MOST = 50 * 1024 * 1024     # it's held in memory on its way to Paperless
SHOWS = ("image/", "video/")         # what a gallery takes
ENDINGS = {"image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif", "image/webp": ".webp", "image/heic": ".heic", "image/avif": ".avif",
           "video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm", "application/pdf": ".pdf", "text/plain": ".txt"}


class AppAway(OSError):
    """Another app that was asked and didn't answer, by its name."""


def plain_name(given, kind="", other="From a chat"):
    """A file's name as it's saved: no folder in it, not hidden, not too long,
    with an ending where it came without one."""
    name = safe_name(given).rstrip(". ") or other
    ending = ENDINGS.get(kind) or mimetypes.guess_extension(kind or "") or ""
    if not Path(name).suffix and ending:
        name += ending
    stem, suffix = Path(name).stem, Path(name).suffix
    while len(f"{stem}{suffix}".encode()) > BYTES:
        stem = stem[:-1]
    name = f"{stem}{suffix}"
    return name if good_name(name) else other


def folder_of(path):
    """(place, folder) you may save into: not Root, not the Trash or anything hidden."""
    place, real = locate(path)
    if place not in WRITABLE or not real.is_dir() or any(part.startswith(".") for part in Path(place_path(place, real)).parts):
        raise ValueError("Pick a folder in Files to put it in.")
    return place, real


def put_into(path, name, pieces, most):
    """Writes it, and gives its path in Files. Half a file is never left."""
    place, folder = folder_of(path)
    stem, suffix, n = Path(name).stem, Path(name).suffix, 1
    while True:
        target = folder / (name if n == 1 else f"{stem} ({n}){suffix}")
        try:
            out = open(target, "xb")  # only ever a new file, two at once included
            break
        except FileExistsError:
            n += 1
            if n > 1000:
                raise ValueError("There are too many with that name.")
    size = 0
    try:
        with out:
            for piece in pieces:
                size += len(piece)
                if size > most:
                    raise ValueError("That file is too big.")
                out.write(piece)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return place_path(place, target)


def read_in(source):
    while piece := source.read(PIECE):
        yield piece


def into_documents(name, data):
    """For Paperless to read, or without it into your Documents folder.
    (status, answer)"""
    if documents_status().get("ok"):
        return paperless_post_file(name, data)
    if Path(name).suffix.lower() not in DOCUMENT_SUFFIXES:
        return 400, {"error": "Documents doesn't take that kind of file."}
    virtual, top = media_root("DOCUMENTS_DIR", "Documents")
    if not top:
        return 409, {"error": f"There's no {virtual.removeprefix('/user/')} folder in your storage to put it in."}
    path = put_into(virtual, name, [data], len(data))
    return 200, {"ok": True, "local": True, "name": path.rsplit("/", 1)[-1], "path": path}


def into_gallery(name, kind, source, taken, most):
    """taken: when the message was sent, in seconds, for a photo that doesn't
    say itself when it's from."""
    if not kind.startswith(SHOWS) or "svg" in kind:
        raise ValueError("Gallery only takes photos and videos.")
    if not all(immich()):
        virtual, top = media_root("GALLERY_DIR", "Gallery")
        if not top:
            raise LookupError(f"There's no {virtual.removeprefix('/user/')} folder in your storage to put it in.")
        path = put_into(virtual, name, read_in(source), most)
        return {"path": path, "name": path.rsplit("/", 1)[-1]}
    with tempfile.TemporaryFile(dir=DATA) as f:  # Immich wants to know how big it is first
        size = 0
        for piece in read_in(source):
            size += len(piece)
            if size > most:
                raise ValueError("That file is too big.")
            f.write(piece)
        f.seek(0)
        return upload(name, f, size, dt.datetime.fromtimestamp(taken, dt.timezone.utc).isoformat().replace("+00:00", "Z"))


def upload(name, f, size, at):
    boundary = secrets.token_hex(16)
    quoted = name.replace('"', "_")
    fields = {"deviceAssetId": f"adleros-{secrets.token_hex(8)}", "deviceId": "adlerOS", "fileCreatedAt": at, "fileModifiedAt": at}
    head = "".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items())
    head = (head + f'--{boundary}\r\nContent-Disposition: form-data; name="assetData"; filename="{quoted}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    tail = f"\r\n--{boundary}--\r\n".encode()

    def body():
        yield head
        yield from read_in(f)
        yield tail
    with immich_open("assets", raw=body(), method="POST", timeout=120, headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "Content-Length": str(len(head) + size + len(tail))}) as r:
        got = json.loads(r.read(1 << 16))
    return {"photo": str(got.get("id") or ""), "name": name, "new": got.get("status") != "duplicate"}
