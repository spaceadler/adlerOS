"""EPUBs read here: the table of contents, each chapter's HTML cleaned to
what can't run anything, and the pictures in it."""
import posixpath
import re
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ElementTree
from html import unescape as html_unescape
from html.parser import HTMLParser



_epubs = {}  # path -> (mtime, parsed)
# An EPUB's tags kept as they are (class, style and scripts gone); the rest
# lose their tag and keep their words, or go entirely.
EPUB_KEEP = {"p", "div", "span", "h1", "h2", "h3", "h4", "h5", "h6", "em", "strong", "i", "b", "u", "s", "sup", "sub", "small",
             "br", "hr", "blockquote", "ul", "ol", "li", "a", "img", "table", "thead", "tbody", "tfoot", "tr", "td", "th", "caption",
             "figure", "figcaption", "section", "article", "aside", "header", "footer", "pre", "code", "dl", "dt", "dd", "cite", "q",
             "abbr", "nav", "main", "center", "big", "tt", "var", "kbd", "mark", "del", "ins"}
EPUB_DROP = {"script", "style", "head", "title", "link", "meta", "iframe", "object", "embed", "svg", "math", "form", "input",
             "button", "select", "textarea", "audio", "video", "canvas", "noscript", "template"}
EPUB_VOID = {"br", "hr", "img"}


def epub_book(real):
    """An EPUB's title, author, cover, sections (its spine) and contents, or None."""
    try:
        mtime = real.stat().st_mtime
    except OSError:
        return None
    got = _epubs.get(str(real))
    if got and got[0] == mtime:
        return got[1]
    try:
        parsed = epub_parse(real)
    except (OSError, zipfile.BadZipFile, ElementTree.ParseError, KeyError, ValueError):
        parsed = None
    _epubs[str(real)] = (mtime, parsed)
    return parsed


def epub_xml(z, name):
    data = z.read(name)
    if len(data) > 8 * 1024 * 1024:
        raise ValueError("too big")
    return ElementTree.fromstring(data)


def epub_local(tag):
    return tag.rsplit("}", 1)[-1]


def epub_parse(real):
    with zipfile.ZipFile(real) as z:
        names = set(z.namelist())
        container = epub_xml(z, "META-INF/container.xml")
        rootfile = next(e.get("full-path") for e in container.iter() if epub_local(e.tag) == "rootfile")
        opf = epub_xml(z, rootfile)
        base = posixpath.dirname(rootfile)
        join = lambda href: posixpath.normpath(posixpath.join(base, urllib.parse.unquote(href.split("#")[0])))
        meta = {"title": "", "author": "", "cover": None, "rtl": False}
        manifest, spine, cover_id, nav, ncx = {}, [], None, None, None
        for e in opf.iter():
            tag = epub_local(e.tag)
            # Written right to left (Arabic, Hebrew, Persian, Urdu…).
            if tag == "language" and re.match(r"(?i)(ar|he|fa|ur|yi|ps|ckb)\b", (e.text or "").strip()):
                meta["rtl"] = True
            elif tag == "spine" and e.get("page-progression-direction") == "rtl":
                meta["rtl"] = True
            if tag == "title" and not meta["title"]:
                meta["title"] = (e.text or "").strip()
            elif tag == "creator" and not meta["author"]:
                meta["author"] = (e.text or "").strip()
            elif tag == "meta" and e.get("name") == "cover":
                cover_id = e.get("content")
            elif tag == "item":
                manifest[e.get("id")] = {"href": join(e.get("href") or ""), "type": e.get("media-type") or "", "props": e.get("properties") or ""}
            elif tag == "itemref" and e.get("linear") != "no":
                spine.append(e.get("idref"))
            elif tag == "spine" and e.get("toc"):
                ncx = e.get("toc")
        for item_id, item in manifest.items():
            if "cover-image" in item["props"].split():
                cover_id = item_id
            if "nav" in item["props"].split():
                nav = item["href"]
        if cover_id in manifest and manifest[cover_id]["type"].startswith("image/") and manifest[cover_id]["href"] in names:
            meta["cover"] = manifest[cover_id]["href"]
        sections = []
        for idref in spine:
            item = manifest.get(idref)
            if item and item["href"] in names and "html" in item["type"]:
                text = re.sub(r"<[^>]+>", " ", z.read(item["href"]).decode("utf-8", "replace"))
                sections.append({"href": item["href"], "chars": len(re.sub(r"\s+", " ", html_unescape(text)).strip())})
        index = {s["href"]: i for i, s in enumerate(sections)}
        toc = []

        def add(title, href):
            target = join(href)
            if target in index and title:
                anchor = urllib.parse.unquote(href.split("#", 1)[1]) if "#" in href else ""
                toc.append({"title": re.sub(r"\s+", " ", title).strip()[:200], "section": index[target], "anchor": anchor})

        if nav and nav in names:
            nav_base = posixpath.dirname(nav)
            doc = z.read(nav).decode("utf-8", "replace")
            part = re.search(r'(?is)<nav[^>]*type="toc"[^>]*>(.*?)</nav>', doc) or re.search(r"(?is)<nav[^>]*>(.*?)</nav>", doc)
            for href, title in re.findall(r'(?is)<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', part.group(1) if part else ""):
                full = posixpath.normpath(posixpath.join(nav_base, href.split("#")[0])) + ("#" + href.split("#", 1)[1] if "#" in href else "")
                add(html_unescape(re.sub(r"<[^>]+>", "", title)), posixpath.relpath(full, base) if base else full)
        if not toc and ncx in manifest and manifest[ncx]["href"] in names:
            ncx_base = posixpath.dirname(manifest[ncx]["href"])
            for point in epub_xml(z, manifest[ncx]["href"]).iter():
                if epub_local(point.tag) != "navPoint":
                    continue
                label = next((t.text for t in point.iter() if epub_local(t.tag) == "text"), "")
                src = next((c.get("src") for c in point if epub_local(c.tag) == "content"), "")
                if src:
                    full = posixpath.normpath(posixpath.join(ncx_base, src.split("#")[0])) + ("#" + src.split("#", 1)[1] if "#" in src else "")
                    add(label or "", posixpath.relpath(full, base) if base else full)
        return {**meta, "sections": sections, "toc": toc}


class EpubClean(HTMLParser):
    """A chapter's body as the reader shows it: kept tags, plain words,
    pictures from the book itself, links within the book as anchors."""

    def __init__(self, book_id, section_path, anchors):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.body, self.stack = [], 0, False, []
        self.book_id, self.dir, self.anchors = book_id, posixpath.dirname(section_path), anchors

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True
            return
        if tag in EPUB_DROP:
            if tag not in EPUB_VOID:
                self.skip += 1
            return
        if self.skip or tag not in EPUB_KEEP:
            return
        a = dict(attrs)
        keep = []
        if a.get("id"):
            keep.append(f'data-anchor="{html_escape(a["id"])}"')
        if tag == "img":
            src = a.get("src") or a.get("xlink:href") or ""
            if not src or re.match(r"(?i)^[a-z]+:", src):
                return
            path = posixpath.normpath(posixpath.join(self.dir, urllib.parse.unquote(src)))
            keep.append(f'src="/api/books/res?id={urllib.parse.quote(self.book_id, safe="")}&amp;p={urllib.parse.quote(path, safe="")}"')
            keep.append(f'alt="{html_escape(a.get("alt") or "")}" loading="lazy"')
        if tag == "a":
            href = a.get("href") or ""
            if href and not re.match(r"(?i)^[a-z]+:", href):
                target = posixpath.normpath(posixpath.join(self.dir, urllib.parse.unquote(href.split("#")[0]))) if href.split("#")[0] else None
                keep.append(f'data-go="{html_escape((target or "") + ("#" + href.split("#", 1)[1] if "#" in href else ""))}"')
            elif re.match(r"(?i)^https?://", href):
                keep.append(f'data-web="{html_escape(href)}"')
        for name in ("colspan", "rowspan"):
            if a.get(name, "").isdigit():
                keep.append(f'{name}="{a[name]}"')
        if a.get("dir") in ("rtl", "ltr"):
            keep.append(f'dir="{a["dir"]}"')
        self.out.append(f"<{tag}{''.join(' ' + k for k in keep)}>")
        if tag not in EPUB_VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in EPUB_DROP:
            return  # <title/>: nothing in it to leave out
        self.handle_starttag(tag, attrs)
        if tag not in EPUB_VOID and tag in EPUB_KEEP and not self.skip and self.stack and self.stack[-1] == tag:
            self.stack.pop()
            self.out.append(f"</{tag}>")

    def handle_endtag(self, tag):
        if tag in EPUB_DROP and tag not in EPUB_VOID:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in EPUB_KEEP or tag in EPUB_VOID or tag not in self.stack:
            return
        while self.stack:
            t = self.stack.pop()
            self.out.append(f"</{t}>")
            if t == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html_escape(data))

    def result(self):
        return "".join(self.out) + "".join(f"</{t}>" for t in reversed(self.stack))


def html_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def epub_section(book_id, real, n):
    book = epub_book(real)
    if not book or not 0 <= n < len(book["sections"]):
        return None
    path = book["sections"][n]["href"]
    with zipfile.ZipFile(real) as z:
        raw = z.read(path)
    if len(raw) > 16 * 1024 * 1024:
        return None
    clean = EpubClean(book_id, path, {})
    clean.feed(raw.decode("utf-8", "replace"))
    clean.close()
    return clean.result()


def epub_resource(real, path):
    """A picture in the book: (mime, bytes), or None."""
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"}.get(posixpath.splitext(path)[1].lower())
    if not mime:
        return None
    try:
        with zipfile.ZipFile(real) as z:
            info = z.getinfo(path)
            if info.file_size > 20 * 1024 * 1024:
                return None
            return mime, z.read(info)
    except (KeyError, OSError, zipfile.BadZipFile):
        return None
