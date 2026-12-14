"""Books: your books (EPUB, PDF…) in your storage and in Audiobookshelf,
a book's file, chapters, pictures and cover, where you got to (kept here,
and in Audiobookshelf when it's there), and what the reader worked out
(a cover, a PDF's words) kept for next time."""
import base64
import json
import posixpath
import threading

from web.router import get, post

from core.config import ICON_CSP
from core.util import write_private
from features.audiobookshelf import ABS_ID_RE, abs_conn, abs_json, abs_open
from features.books import (BOOKS_ABS_DIR, BOOKS_CACHE, BOOK_COVER_LIMIT, BOOK_TEXT_LIMIT, _books_abs,
                            book_key, book_path, books_abs_items, books_abs_match, books_abs_send, books_dir,
                            books_list, books_save_state, books_state)
from features.epub import epub_book, epub_resource, epub_section
from features.podcasts_local import pods_connect, pods_status


@get("/api/books/list")
def books(req):
    where, root = books_dir()
    found = books_list()
    items = books_abs_items(fresh=req.arg("fresh") == "1")
    if items is not None:
        matched, only = books_abs_match(found, items)
        state = books_state()
        for b in found:
            it = matched.get(b["id"])
            if it:
                b["abs"] = it["absId"]
                if it["absAt"] > (b.get("at") or 0) + 5:
                    b["pct"], b["at"] = it["pct"], it["absAt"]
        for it in only:
            book_id = f"abs:{it['absId']}"
            seen = state.get(book_id) or {}
            newer = it["absAt"] > (seen.get("at") or 0) + 5
            found.append({"id": book_id, "abs": it["absId"], "title": it["title"] or posixpath.splitext(it["name"])[0], "author": it["author"],
                          "kind": it["kind"], "size": it["size"], "added": it["added"], "cover": True, "remote": True,
                          "text": False, "pct": it["pct"] if newer else seen.get("pct") or 0, "at": it["absAt"] if newer else seen.get("at") or 0})
    return req.send_json(200, {"dir": where, "found": bool(root) or bool(items), "books": found, "online": items is not None})


@get("/api/books/status")
def status(req):
    return req.send_json(200, pods_status())


def book(req):
    """The book's file for ?id=, else None (and a 404 sent)."""
    real = book_path(req.arg("id"))
    if not real:
        req.send_json(404, {"error": "no such book"})
    return real


def picture(req, found):
    return req.send(200, found[1], found[0], [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)


@get("/api/books/cover")
def cover(req):
    book_id = req.arg("id")
    if book_id.startswith("abs:") and ABS_ID_RE.match(book_id[4:]):
        # Audiobookshelf's, kept here.
        cached = BOOKS_ABS_DIR / f"{book_id[4:]}.jpg"
        if not cached.is_file():
            try:
                with abs_open(f"/api/items/{book_id[4:]}/cover", {"format": "jpeg", "width": 600}, timeout=20) as r:
                    data = r.read(BOOK_COVER_LIMIT * 4)
                if not data.startswith(b"\xff\xd8"):
                    raise ValueError("not a JPEG")
                BOOKS_ABS_DIR.mkdir(parents=True, exist_ok=True)
                write_private(cached, "")
                cached.write_bytes(data)
            except (OSError, ValueError, LookupError):
                return req.send(404, b"no cover")
        return picture(req, ("image/jpeg", cached.read_bytes()))
    real = book(req)
    if not real:
        return None
    cached = BOOKS_CACHE / f"{book_key(real)}.jpg"
    if cached.is_file():
        return picture(req, ("image/jpeg", cached.read_bytes()))
    epub = epub_book(real) if real.suffix.lower() == ".epub" else None
    found = epub_resource(real, epub["cover"]) if epub and epub.get("cover") else None
    if not found:
        return req.send(404, b"no cover yet")
    return picture(req, found)


@get("/api/books/file")
def file(req):
    real = book(req)
    if real:
        return req.send_file_stream(real, inline=True)


@get("/api/books/info")
def info(req):
    real = book(req)
    if not real:
        return None
    seen = books_state().get(req.arg("id")) or {}
    out = {"id": req.arg("id"), "kind": real.suffix.lower()[1:], "pos": seen.get("pos"), "pct": seen.get("pct") or 0, "view": seen.get("view")}
    abs_id = req.arg("abs") if ABS_ID_RE.match(req.arg("abs")) else None
    if abs_id:
        # Read on (in Audiobookshelf, or on another device) since: from there.
        try:
            prog = abs_json(f"me/progress/{abs_id}", timeout=6)
        except (OSError, ValueError, LookupError):
            prog = {}
        at = (prog.get("lastUpdate") or 0) / 1000
        pct = prog.get("ebookProgress")
        if isinstance(pct, (int, float)) and at > (seen.get("at") or 0) + 5 and abs(pct - (seen.get("pct") or 0)) > 0.002:
            loc = str(prog.get("ebookLocation") or "")
            out["jump"] = {"pct": max(0.0, min(1.0, float(pct))), **({"page": int(loc)} if loc.isdigit() else {})}
    if out["kind"] == "epub":
        epub = epub_book(real)
        if not epub:
            return req.send_json(422, {"error": "This EPUB can't be opened (it's damaged, or not an EPUB)."})
        out.update(title=epub["title"], author=epub["author"], sections=[s["chars"] for s in epub["sections"]],
                   hrefs=[s["href"] for s in epub["sections"]], toc=epub["toc"], rtl=epub.get("rtl", False))
    return req.send_json(200, out)


@get("/api/books/section")
def section(req):
    real = book(req)
    if not real:
        return None
    try:
        n = int(req.arg("n"))
    except ValueError:
        return req.send_json(400, {"error": "n: a number"})
    html = epub_section(req.arg("id"), real, n) if real.suffix.lower() == ".epub" else None
    if html is None:
        return req.send_json(404, {"error": "no such chapter"})
    return req.send_json(200, {"html": html}, [("Cache-Control", "private, max-age=3600")])


@get("/api/books/res")
def resource(req):
    """A picture in an EPUB."""
    real = book(req)
    if not real:
        return None
    found = epub_resource(real, req.arg("p")) if real.suffix.lower() == ".epub" else None
    if not found:
        return req.send(404, b"no such picture")
    return picture(req, found)


@get("/api/books/text")
def text(req):
    """A PDF's words, as the reader took them out before."""
    real = book(req)
    if not real:
        return None
    cached = BOOKS_CACHE / f"{book_key(real)}.json"
    if not cached.is_file():
        return req.send_json(404, {"error": "not taken out yet"})
    return req.send_gzipped(cached.read_bytes(), 5)


@post("/api/books/connect")
def connect(req):
    token = req.body.get("token")
    if token is not None and not isinstance(token, str):
        return req.send_json(400, {"error": "token: text"})
    got = pods_connect((token or "").strip())
    _books_abs.update(at=0)
    return req.send_json(200, got)


def book_posted(req):
    """The book's file for the body's id, else None (and a 404 sent)."""
    real = book_path(req.body.get("id"))
    if not real:
        req.send_json(404, {"error": "no such book"})
    return real


@post("/api/books/progress")
def progress(req):
    body = req.body
    real = book_posted(req)
    if not real:
        return None
    pos = body.get("pos")
    pct = body.get("pct")
    if not isinstance(pos, dict) or len(json.dumps(pos)) > 400 or not isinstance(pct, (int, float)):
        return req.send_json(400, {"error": "pos and pct"})
    view = body.get("view") if body.get("view") in ("book", "text") else None
    books_save_state(body.get("id"), {"pos": pos, "pct": max(0, min(1, float(pct))), **({"view": view} if view else {})})
    abs_id = body.get("abs")
    if isinstance(abs_id, str) and ABS_ID_RE.match(abs_id) and abs_conn()[1]:
        page = pos.get("page") if real.suffix.lower() == ".pdf" and isinstance(pos.get("page"), int) else None
        threading.Thread(target=books_abs_send, args=(abs_id, float(pct), page), daemon=True).start()
    return req.send_json(200, {"ok": True})


@post("/api/books/cover", body=BOOK_COVER_LIMIT * 2)
def save_cover(req):
    """A PDF's first page, drawn by the reader, as its cover."""
    real = book_posted(req)
    if not real:
        return None
    BOOKS_CACHE.mkdir(parents=True, exist_ok=True)
    try:
        data = base64.b64decode(str(req.body.get("jpeg") or ""), validate=True)
    except ValueError:
        return req.send_json(400, {"error": "jpeg: base64"})
    if not data.startswith(b"\xff\xd8") or len(data) > BOOK_COVER_LIMIT:
        return req.send_json(400, {"error": "jpeg: a JPEG, under 600 KB"})
    write_private(BOOKS_CACHE / f"{book_key(real)}.jpg", "")  # made private, then filled
    (BOOKS_CACHE / f"{book_key(real)}.jpg").write_bytes(data)
    return req.send_json(200, {"ok": True})


@post("/api/books/text", body=BOOK_TEXT_LIMIT)
def save_text(req):
    """A PDF's words, as the reader took them out: each page's."""
    real = book_posted(req)
    if not real:
        return None
    BOOKS_CACHE.mkdir(parents=True, exist_ok=True)
    pages = req.body.get("pages")
    if not isinstance(pages, list) or not all(isinstance(x, str) for x in pages) or len(pages) > 20000:
        return req.send_json(400, {"error": "pages: each page's words"})
    write_private(BOOKS_CACHE / f"{book_key(real)}.json", json.dumps({"pages": pages}, ensure_ascii=False, separators=(",", ":")))
    return req.send_json(200, {"ok": True})
