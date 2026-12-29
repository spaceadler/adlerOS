"""Documents: what it asks Paperless, passed on (the token stays here):
the list, one document's details, metadata, thumbnail, preview and
original, its tags, correspondents and types; what you change or delete;
files sent to Paperless to read, and a document's original saved into your folders. Without
Paperless, the files in your storage."""
import datetime
import os
import shutil
import urllib.error

from web.router import get, post, put
from web.upstream import Upstream, asks, attachment, content_type

import ical

from features.deadlines import document_deadlines
from features.documents import (UPLOAD_PAPERLESS_LIMIT, documents_change, documents_query, documents_status, documents_trash, paperless_all,
                                paperless_json, paperless_open, paperless_post_file)
from features.files import WRITABLE, good_name, locate, place_path, unique_name
from features.local_media import documents_local
from features.search import _search_wake

PAPERLESS = Upstream("Paperless", "paperless", "Documents isn't set up", status=lambda: documents_status())


def stream(req, path, query, kinds, cache=0, download=False, inline_pdf=False):
    """A thumbnail, a preview or an original from Paperless, as it sends it."""
    try:
        r = paperless_open(path, query, timeout=60)
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code == 404 else 502, b"")
    with r:
        ctype = content_type(r)
        if kinds and not ctype.startswith(kinds):
            return req.send(502, b"not a picture or a PDF")
        # A PDF keeps the browser's own viewer; anything else can't run a thing.
        req.pass_on(r, "application/octet-stream" if download else ctype,
                    disposition=attachment(r) if download else "inline",
                    cache=f"private, max-age={cache}" if cache else "private, no-cache",
                    csp="default-src 'none'" if inline_pdf and ctype == "application/pdf" else "default-src 'none'; sandbox")


def document(req):
    """The document's number after the address, else None (and a 404 sent)."""
    did = req.rest
    if did.isdigit() and 0 < int(did) < 10 ** 9:
        return did
    req.send_json(404, {"error": "not found"})
    return None


@get("/api/paperless/status")
@asks(PAPERLESS)
def status(req):
    return req.send_json(200, documents_status())


@get("/api/paperless/local")
@asks(PAPERLESS)
def local(req):
    return req.send_json(200, documents_local(req.arg("again") == "1"))


@get("/api/paperless/list")
@asks(PAPERLESS)
def documents(req):
    return req.send_json(200, paperless_json("documents/", documents_query(req.query)))


@get("/api/paperless/meta")
@asks(PAPERLESS)
def meta(req):
    return req.send_json(200, {
        "tags": [{k: t.get(k) for k in ("id", "name", "color", "text_color", "is_inbox_tag", "document_count", "parent")} for t in paperless_all("tags/")],
        "correspondents": [{k: c.get(k) for k in ("id", "name", "document_count", "last_correspondence")} for c in paperless_all("correspondents/")],
        "types": [{k: t.get(k) for k in ("id", "name", "document_count")} for t in paperless_all("document_types/")],
    })


@get("/api/paperless/trash")
@asks(PAPERLESS)
def trash(req):
    page = req.arg("page", "1")
    if not page.isdigit() or not 0 < int(page) < 10000:
        raise ValueError("page: a number")
    return req.send_json(200, documents_trash(int(page)))


@post("/api/paperless/change")
def change(req):
    """{do: edit, delete, restore, forget (for good), rename or remove (a
    tag, a correspondent, a type), id, …}: one change in Paperless."""
    try:
        documents_change(req.body)
    except LookupError:
        return req.send_json(409, {"error": "Documents isn't set up"})
    except urllib.error.HTTPError as e:
        why = {401: "Paperless didn't take the token", 403: "The token's user in Paperless isn't allowed to change that", 404: "It isn't in Paperless any more"}.get(e.code)
        return req.send_json(e.code if e.code in (400, 403, 404) else 502, {"error": why or f"Paperless didn't take it ({e.code})"})
    except OSError:
        return req.send_json(502, {"error": "Paperless doesn't answer right now"})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    return req.send_json(200, {"ok": True})


@get("/api/paperless/doc/")
@asks(PAPERLESS)
def doc(req):
    did = document(req)
    if did:
        return req.send_json(200, paperless_json(f"documents/{did}/"))


@get("/api/paperless/deadlines/")
@asks(PAPERLESS)
def dates_in(req):
    """The dates it sets you that are still to come; tz: the page's zone."""
    did = document(req)
    if did:
        zone = ical.named_zone(req.arg("tz")[:64]) or datetime.timezone.utc
        return req.send_json(200, {"deadlines": document_deadlines(did, datetime.datetime.now(zone).date())})


@get("/api/paperless/metadata/")
@asks(PAPERLESS)
def metadata(req):
    did = document(req)
    if did:
        return req.send_json(200, paperless_json(f"documents/{did}/metadata/"))


@get("/api/paperless/thumb/")
@asks(PAPERLESS)
def thumb(req):
    did = document(req)
    if did:
        return stream(req, f"documents/{did}/thumb/", None, ("image/",), cache=3600)


@get("/api/paperless/preview/")
@asks(PAPERLESS)
def preview(req):
    did = document(req)
    if did:
        return stream(req, f"documents/{did}/preview/", None, ("application/pdf", "image/"), inline_pdf=True)


@get("/api/paperless/download/")
@asks(PAPERLESS)
def download(req):
    did = document(req)
    if did:
        return stream(req, f"documents/{did}/download/", {"original": "true"}, None, download=True)


@put("/api/paperless/upload")
def upload(req):
    """A file for Paperless to read (PUT, the file as the body): its task's id."""
    name = req.arg("name")
    length = req.length()
    if not good_name(name) or len(name) > 200:
        return req.send_json(400, {"error": "a file name"})
    if not 0 < length <= UPLOAD_PAPERLESS_LIMIT:
        return req.send_json(413, {"error": "too big (200 MB at most)"})
    data = req.rfile.read(length)
    if len(data) != length:
        return req.send_json(400, {"error": "the upload stopped part-way"})
    return req.send_json(*paperless_post_file(name, data))


@post("/api/paperless/upload-path")
def upload_path(req):
    """A file already in adlerOS, for Paperless to read."""
    place, real = locate(req.body.get("path"))
    if not real or not real.is_file():
        return req.send_json(404, {"error": "no such file"})
    if real.stat().st_size > UPLOAD_PAPERLESS_LIMIT:
        return req.send_json(413, {"error": "too big (200 MB at most)"})
    return req.send_json(*paperless_post_file(real.name, real.read_bytes()))


@post("/api/paperless/save")
def save(req):
    """{id, to}: a document's original, into a folder of yours (to: the
    file's path there; its name taken already, 'name (2)')."""
    doc, to = req.body.get("id"), req.body.get("to")
    if not isinstance(doc, int) or doc < 1 or not isinstance(to, str) or "/" not in to.strip("/"):
        return req.send_json(400, {"error": "expected {id, to}"})
    folder, name = to.rstrip("/").rsplit("/", 1)
    place, real = locate(folder)
    if not real or not real.is_dir() or not good_name(name):
        return req.send_json(400, {"error": "a folder and a file name"})
    if place not in WRITABLE:
        return req.send_json(403, {"error": "pick a folder in Desktop or User"})
    dest = unique_name(real, name)
    part = dest.with_name(f".{dest.name}.partial")
    try:
        with paperless_open(f"documents/{doc}/download/", {"original": "true"}, timeout=120) as r, open(part, "wb") as out:
            shutil.copyfileobj(r, out, 256 * 1024)
        os.replace(part, dest)
    except LookupError:
        return req.send_json(409, {"error": "Documents isn't set up"})
    except urllib.error.HTTPError as e:
        part.unlink(missing_ok=True)
        return req.send_json(404 if e.code == 404 else 502, {"error": f"Paperless said {e.code}"})
    except OSError as e:
        part.unlink(missing_ok=True)
        return req.send_json(502, {"error": f"couldn't save it ({e})"})
    _search_wake.set()
    return req.send_json(200, {"ok": True, "path": place_path(place, dest)})
