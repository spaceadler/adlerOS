"""Books: the books in your Books folder, where you got to in each
(data/books.json), and Audiobookshelf's ebooks matched to yours,
with your place kept the same in both."""
import base64
import hashlib
import json
import os
import posixpath
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import install_setting
from core.util import write_private
from features.audiobookshelf import ABS_ID_RE, abs_conn, abs_json, abs_open
from features.epub import epub_book
from features.files import locate, places_on



# Books: the PDFs and EPUBs in Media/Books (BOOKS_DIR), read in a window:
# a PDF's own pages (drawn by pdf.js in the page), an EPUB's chapters
# (taken out of the book here and cleaned: only the tags a book's text
# needs, nothing that runs). A PDF's words, for reading it as text, are
# taken out by the page the first time and kept here, for every device;
# its first page as its cover too. Where you are in each book:
# data/books.json.
BOOK_SUFFIXES = (".pdf", ".epub")
BOOKS_STATE = DATA / "books.json"
BOOKS_CACHE = DATA / "books"
BOOK_TEXT_LIMIT = 24 * 1024 * 1024  # a PDF's words, as the page sends them
BOOK_COVER_LIMIT = 600 * 1024
_books_lock = threading.Lock()


def books_dir():
    rel = install_setting("BOOKS_DIR", "Media/Books").strip("/")
    if not places_on():
        return f"/user/{rel}", None
    _, real = locate(f"/user/{rel}")
    return f"/user/{rel}", real if real and real.is_dir() else None


def book_path(book_id):
    """The real file of a book by its id (its path in the Books folder), or None."""
    if isinstance(book_id, str) and book_id.startswith("abs:"):
        return book_abs_file(book_id[4:])
    _, root = books_dir()
    if not root or not isinstance(book_id, str) or not book_id or len(book_id) > 600:
        return None
    parts = [p for p in book_id.split("/") if p not in ("", ".")]
    if not parts or ".." in parts or any(p.startswith(".") for p in parts):
        return None
    real = root.joinpath(*parts).resolve()
    if not real.is_relative_to(root.resolve()) or real.suffix.lower() not in BOOK_SUFFIXES or not real.is_file():
        return None
    return real


def book_key(real):
    """A name for what's kept about this file (its words, its cover)."""
    st = real.stat()
    return hashlib.sha1(f"{real}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:20]


def book_names(stem):
    """(title, author) from a file's name: "Title - Author", "Author - Title",
    calibre's "Author - Title-Publisher (2004)", "Last, First - Title"; a
    colon written "  " or "_ "; "Title - Arabic Translation" kept whole."""
    s = stem.replace("_ ", ": ").replace("_", " ")
    s = re.sub(r"(?<=\w)\s{2,}(?=\w)", ": ", s)
    s = re.sub(r"-[^-]{3,80}\(\d{4}[^)]*\)\s*$", "", s)
    s = re.sub(r"\s*\(\d{4}[^)]*\)\s*$", "", s)
    s = re.sub(r"^\([^)]{1,30}\)\s*", "", s).strip()  # a series in front: (Think Now)
    parts = [p.strip() for p in re.split(r"\s+-\s+", s) if p.strip()]
    if len(parts) < 2:
        return s, ""
    first, rest = parts[0], " - ".join(parts[1:])
    if re.search(r"(?i)\b(translation|edition|version|abridged)\b", rest):
        return f"{first} ({rest})", ""
    last_first = re.fullmatch(r"([^\W\d_][\w'’-]+),\s*([^\W\d_][\w.'’ ]{0,30})", first)
    if last_first:
        return rest, f"{last_first[2].strip()} {last_first[1]}"

    def person(x):
        words = x.split()
        if not 2 <= len(words) <= 5 or len(x) > 40 or re.search(r"\d", x):
            return False
        if re.search(r"(?i)\b(the|of|and|to|a|an|in|for|how|why|what|history|guide|manual|government|economics)\b", x):
            return False
        return all(w[0].isupper() or w.lower() in ("von", "van", "de", "der", "al", "el", "bin", "ibn", "la", "le", "du") for w in words)

    if person(first) and not person(rest):
        return rest, first
    return first, rest if person(rest) else ""


def books_state():
    try:
        data = json.loads(BOOKS_STATE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def books_list():
    _, root = books_dir()
    if not root:
        return []
    state = books_state()
    BOOKS_CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.suffix.lower() not in BOOK_SUFFIXES or any(x.startswith(".") for x in rel.parts) or not p.is_file():
            continue
        st = p.stat()
        book_id = str(rel)
        title, author = book_names(p.stem)
        kind = p.suffix.lower()[1:]
        if kind == "epub":
            meta = epub_book(p)
            if meta:
                title, author = meta.get("title") or title, meta.get("author") or author
        key = book_key(p)
        seen = state.get(book_id) or {}
        out.append({"id": book_id, "title": title, "author": author, "kind": kind, "size": st.st_size, "added": st.st_mtime,
                    "cover": (BOOKS_CACHE / f"{key}.jpg").is_file() or (kind == "epub" and bool((epub_book(p) or {}).get("cover"))),
                    "text": (BOOKS_CACHE / f"{key}.json").is_file(), "pct": seen.get("pct") or 0, "at": seen.get("at") or 0})
    return out


def books_save_state(book_id, change):
    with _books_lock:
        data = books_state()
        data[book_id] = {**data.get(book_id, {}), **change, "at": time.time()}
        write_private(BOOKS_STATE, json.dumps(data, separators=(",", ":")))


# With Podcasts' Audiobookshelf key (one key, both apps), Books is online:
# the folder's books are matched to Audiobookshelf's (the same file: its
# name and size), and where you are in them goes both ways; its ebooks that
# aren't in the folder are listed too ("abs:<item id>") and fetched into
# data/books/abs the first time they're opened. Offline (no key, or it
# isn't answering), Books is the folder alone, and what wasn't sent is sent
# when Audiobookshelf is back (data/books-abs.json).
BOOKS_ABS_DIR = BOOKS_CACHE / "abs"
BOOKS_ABS_PENDING = DATA / "books-abs.json"
BOOKS_ABS_FRESH = 60  # seconds Audiobookshelf's list is good for
BOOK_ABS_LIMIT = 400 * 1024 * 1024
_books_abs = {"at": 0, "items": None}
_books_abs_lock = threading.Lock()


def books_abs_items(fresh=False, send=True):
    """Audiobookshelf's ebooks ({item id: …}), or None when it's offline. What
    waited for it to be back is sent, but for a look that changes nothing (send)."""
    url, key = abs_conn()
    if not url or not key:
        return None
    with _books_abs_lock:
        if not fresh and time.time() - _books_abs["at"] < BOOKS_ABS_FRESH:
            return _books_abs["items"]
        items = None
        try:
            progress = {p.get("libraryItemId"): p for p in abs_json("me", timeout=8).get("mediaProgress") or []}
            items = {}
            for lib in abs_json("libraries", timeout=8).get("libraries") or []:
                if lib.get("mediaType") != "book":
                    continue
                page, only_ebooks = 0, True
                while page < 50:
                    query = {"limit": 200, "page": page}
                    if only_ebooks:
                        query["filter"] = "ebooks." + base64.b64encode(b"ebook").decode()
                    try:
                        got = abs_json(f"libraries/{lib['id']}/items", query, timeout=30)
                    except urllib.error.HTTPError:
                        if not only_ebooks:
                            raise
                        only_ebooks = False  # an Audiobookshelf without that filter: all, and look
                        continue
                    results = got.get("results") or []
                    for it in results:
                        media = it.get("media") or {}
                        ebook = media.get("ebookFile") or {}
                        meta = ebook.get("metadata") or {}
                        ext = str(meta.get("ext") or media.get("ebookFormat") or "").lower().lstrip(".")
                        if ext not in ("epub", "pdf") or not ABS_ID_RE.match(str(it.get("id") or "")):
                            continue
                        info = media.get("metadata") or {}
                        prog = progress.get(it["id"]) or {}
                        rel = str(it.get("relPath") or "").strip("/")
                        # Where the file is in its library: the item itself (a
                        # book that's one file), or its ebook in the item's folder.
                        paths = [rel] if it.get("isFile") else [f"{rel}/{meta['relPath']}".strip("/")] if meta.get("relPath") else []
                        name = meta.get("filename") or (posixpath.basename(rel) if it.get("isFile") else "")
                        size = meta.get("size") or (it.get("size") if it.get("isFile") else 0) or 0
                        items[it["id"]] = {
                            "absId": it["id"], "kind": ext, "name": name, "size": size, "paths": paths,
                            "title": info.get("title") or "", "author": info.get("authorName") or ", ".join(a.get("name", "") for a in info.get("authors") or []),
                            "added": (it.get("addedAt") or 0) / 1000, "pct": prog.get("ebookProgress") or 0,
                            "loc": prog.get("ebookLocation") or "", "absAt": (prog.get("lastUpdate") or 0) / 1000}
                    page += 1
                    if len(results) < 200 or page * 200 >= (got.get("total") or 0):
                        break
        except (OSError, ValueError, KeyError, TypeError):
            items = None
        _books_abs.update(at=time.time(), items=items)
    if items is not None and send:
        threading.Thread(target=books_abs_flush, daemon=True).start()
    return items


def books_abs_pending():
    try:
        data = json.loads(BOOKS_ABS_PENDING.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def books_abs_send(abs_id, pct, page=None):
    """Where you are, to Audiobookshelf; kept to send later if it's offline."""
    body = {"ebookProgress": round(max(0.0, min(1.0, float(pct))), 5)}
    if page:
        body["ebookLocation"] = str(page)  # its PDF reader's page
    try:
        abs_json(f"me/progress/{abs_id}", body=body, method="PATCH", timeout=10)
        sent = True
    except (OSError, ValueError, LookupError):
        sent = False
    with _books_lock:
        pending = books_abs_pending()
        if sent and abs_id in pending:
            del pending[abs_id]
        elif not sent:
            pending[abs_id] = {"pct": pct, "page": page}
        else:
            return
        write_private(BOOKS_ABS_PENDING, json.dumps(pending, separators=(",", ":")))


def books_abs_flush():
    for abs_id, p in list(books_abs_pending().items()):
        if ABS_ID_RE.match(abs_id) and isinstance(p, dict):
            books_abs_send(abs_id, p.get("pct") or 0, p.get("page"))


def books_abs_match(local, items):
    """Each folder book's Audiobookshelf item (the same file), and the
    Audiobookshelf ebooks that aren't in the folder."""
    by_file = {(b["name"], b["size"]): b for b in items.values() if b["name"] and b["size"]}
    by_path = {p: b for b in items.values() for p in b["paths"]}
    matched, used = {}, set()
    for book in local:
        it = by_path.get(book["id"])
        if it and it["size"] and it["size"] != book["size"]:
            it = None
        it = it or by_file.get((posixpath.basename(book["id"]), book["size"]))
        if it:
            matched[book["id"]] = it
            used.add(it["absId"])
    return matched, [it for it in items.values() if it["absId"] not in used]


def books_everywhere(fresh=False, send=True):
    """(the folder's books and Audiobookshelf's as one list, each with where
    you are in it, whichever knows it later; Audiobookshelf's alone, or None
    when it's offline)."""
    found = books_list()
    items = books_abs_items(fresh, send)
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
    return found, items


def book_abs_file(abs_id):
    """An Audiobookshelf ebook's file here, fetched the first time."""
    if not ABS_ID_RE.match(abs_id or ""):
        return None
    for ext in ("epub", "pdf"):
        have = BOOKS_ABS_DIR / f"{abs_id}.{ext}"
        if have.is_file():
            return have
    it = (books_abs_items() or {}).get(abs_id)
    if not it:
        return None
    BOOKS_ABS_DIR.mkdir(parents=True, exist_ok=True)
    real = BOOKS_ABS_DIR / f"{abs_id}.{it['kind']}"
    part = real.with_suffix(".part")
    try:
        with abs_open(f"/api/items/{abs_id}/ebook", timeout=60) as r, open(part, "wb") as f:
            got = 0
            while chunk := r.read(1 << 20):
                got += len(chunk)
                if got > BOOK_ABS_LIMIT:
                    raise ValueError("too big")
                f.write(chunk)
        os.chmod(part, 0o600)
        part.replace(real)
    except (OSError, ValueError, LookupError):
        try:
            part.unlink()
        except OSError:
            pass
        return None
    return real
