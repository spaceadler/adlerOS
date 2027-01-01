"""News without Miniflux: adlerOS fetches the feeds itself and answers what
News asks Miniflux, in the same words (ask), so News is the same either way.

The sites you follow are a file in your storage, NEWS_DIR's feeds.opml, the
kind every feed reader reads and writes. The articles, and which are read and
starred, are in data/news.db.

A feed can say anything, so an address it gives is only fetched when it's on
the internet, or on the machine the feed itself is on (one you typed)."""
import base64
import concurrent.futures
import datetime as dt
import gzip
import hashlib
import html
import io
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree
from contextlib import closing
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from core.config import DATA
from core.settings import install_setting
from features.dav_folder import write
from features.files import locate, places_on
from features.radio_logos import _public

DB = DATA / "news.db"
AGENT = "Mozilla/5.0 (compatible; adlerOS News; feed reader)"
EVERY = 30 * 60           # a feed is asked again after this long, a failing one later and later
LONGEST = 24 * 3600
TROUBLE = 3               # failures in a row before it's said
FEED_MAX, PAGE_MAX, ICON_MAX, CONTENT_MAX = 12 << 20, 5 << 20, 256 << 10, 1 << 20
ENTRIES_MAX = 500         # of one feed at a time
KEEP_READ, KEEP_UNREAD = 60, 180  # days, once an article has left its feed
LOOSE = "General"         # the category of feeds that are in none
GUESSES = ("/feed", "/rss", "/feed.xml", "/rss.xml", "/atom.xml", "/index.xml")
FEED_TYPES = ("application/rss+xml", "application/atom+xml", "application/rdf+xml")
ATOM, CONTENT, DC, MEDIA = ("{http://www.w3.org/2005/Atom}", "{http://purl.org/rss/1.0/modules/content/}", "{http://purl.org/dc/elements/1.1/}", "{http://search.yahoo.com/mrss/}")
XHTML = "{http://www.w3.org/1999/xhtml}"
_lock = threading.RLock()   # the list of sites and the database
_busy = threading.Lock()    # one round of fetching at a time
_wake = threading.Event()


class NewsError(Exception):
    """Something to tell the person, and the answer's code."""

    def __init__(self, why, code=502):
        super().__init__(why)
        self.code = code


def folder_shown():
    return "/user/" + install_setting("NEWS_DIR", "News").strip("/")


def local_on():
    return places_on() and locate(folder_shown(), must_exist=False)[1] is not None


# ------------------------------------------------------------ what you follow

def number_of(text):
    """The same number for the same feed or category, wherever the file goes."""
    return int(hashlib.sha1(text.encode()).hexdigest()[:12], 16) % 10 ** 11 + 1


def opml_file():
    real = locate(folder_shown(), must_exist=False)[1] if places_on() else None
    if real is None:
        raise LookupError("no storage")
    return real / "feeds.opml"


def opml():
    """(the file's tree, its body)."""
    file = opml_file()
    if not file.exists():
        root = ElementTree.fromstring('<opml version="2.0"><head><title>News</title></head><body/></opml>')
    else:
        try:
            root = ElementTree.fromstring(file.read_bytes())
        except (ElementTree.ParseError, ValueError) as e:
            raise NewsError(f"{folder_shown().replace('/user/', '')}/feeds.opml can't be read ({e}), so it's left as it is") from None
    body = root.find("body")
    return root, body if body is not None else ElementTree.SubElement(root, "body")


def opml_save(root):
    ElementTree.indent(root)
    write(opml_file(), '<?xml version="1.0" encoding="UTF-8"?>\n' + ElementTree.tostring(root, encoding="unicode") + "\n")


def named(outline):
    return (outline.get("title") or outline.get("text") or "").strip()


def outlines(body):
    """[(feed's outline, the outline it's in, its category)], once each."""
    out, seen = [], set()

    def walk(at, category, depth):
        for o in at.findall("outline"):
            url = (o.get("xmlUrl") or "").strip()
            if url:
                if url not in seen and re.match(r"https?://", url):
                    seen.add(url)
                    out.append((o, at, category))
            elif depth < 20:
                walk(o, named(o) or category, depth + 1)
    walk(body, LOOSE, 0)
    return out


def followed():
    """({feed's number: {id, url, title, site, category}}, [categories])."""
    with _lock:
        _, body = opml()
    feeds = {}
    for o, _, category in outlines(body):
        url = o.get("xmlUrl").strip()
        feeds[number_of(url)] = {"id": number_of(url), "url": url, "title": named(o), "site": (o.get("htmlUrl") or "").strip(), "category": category}
    groups = [named(o) for o in body.findall("outline") if not o.get("xmlUrl") and named(o)] + [f["category"] for f in feeds.values()]
    return feeds, list(dict.fromkeys(groups)) or [LOOSE]


def group_in(body, title):
    """A category's outline, made if it isn't there."""
    def walk(at, depth=0):
        for o in at.findall("outline"):
            if not o.get("xmlUrl"):
                if named(o) == title:
                    return o
                got = walk(o, depth + 1) if depth < 20 else None
                if got is not None:
                    return got
        return None
    got = walk(body)
    return got if got is not None else ElementTree.SubElement(body, "outline", {"text": title, "title": title})


def category_named(number):
    title = next((c for c in followed()[1] if number_of(c) == int(number)), None)
    if title is None:
        raise NewsError("That category is gone", 404)
    return title


# --------------------------------------------------------------- the database

def db():
    if not DB.exists():
        os.close(os.open(DB, os.O_WRONLY | os.O_CREAT, 0o600))
    con = sqlite3.connect(DB, timeout=20)
    con.row_factory = sqlite3.Row
    con.executescript("""
        CREATE TABLE IF NOT EXISTS entry(id INTEGER PRIMARY KEY, feed INTEGER, guid TEXT, url TEXT, title TEXT, author TEXT, at TEXT,
            comments TEXT, content TEXT, plain TEXT, files TEXT, read INTEGER DEFAULT 0, starred INTEGER DEFAULT 0, batch TEXT, seen REAL, UNIQUE(feed, guid));
        CREATE INDEX IF NOT EXISTS entry_at ON entry(at);
        CREATE INDEX IF NOT EXISTS entry_feed ON entry(feed, read);
        CREATE TABLE IF NOT EXISTS feed(id INTEGER PRIMARY KEY, etag TEXT, modified TEXT, batch TEXT, title TEXT, site TEXT,
            due REAL DEFAULT 0, errors INTEGER DEFAULT 0, error TEXT, icon BLOB, kind TEXT, icon_at REAL DEFAULT 0);""")
    return con


def sql(text, *values):
    with _lock, closing(db()) as con, con:
        return con.execute(text, values).fetchall()


def marks(values):
    return ",".join(str(int(v)) for v in values) or "NULL"


# ------------------------------------------------------------ from the internet

def may_fetch(url, near):
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(host) and (host == near or _public(url))


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, near):
        self.near = near

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, newurl) if may_fetch(newurl, self.near) else None


def fetch(url, near, limit, headers=None):
    """(bytes, final address, headers). near: the host that may also be on
    your own network, because you typed it."""
    if not may_fetch(url, near):
        raise NewsError("That address isn't one News can reach")
    opener = urllib.request.build_opener(Redirects(near))
    url = urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")
    until, out = time.monotonic() + 40, b""
    with opener.open(urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "*/*", **(headers or {})}), timeout=20) as r:
        while chunk := r.read(65536):
            out += chunk
            if len(out) > limit:
                raise NewsError("It's too big")
            if time.monotonic() > until:
                raise NewsError("It takes too long to answer")
        if out[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=io.BytesIO(out)) as z:
                out = z.read(limit + 1)
            if len(out) > limit:
                raise NewsError("It's too big")
        return out, r.url, r.headers


def why_not(e):
    """A failed fetch, in words."""
    if isinstance(e, urllib.error.HTTPError):
        return {404: "There's nothing at that address any more (404)", 403: "The site doesn't let feed readers in (403)", 429: "The site was asked too often (429)"}.get(e.code, f"The site said {e.code}")
    if isinstance(e, NewsError):
        return str(e)
    if isinstance(e, OSError):
        return "The site didn't answer"
    return "What it sent isn't a feed"


FAILS = (NewsError, OSError, ValueError, ElementTree.ParseError, EOFError)


# ------------------------------------------------------------------- a feed

def words_of(text):
    """HTML as its words alone."""
    text = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>|<!--.*?-->", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", text))).strip()


def xml_of(data):
    try:
        return ElementTree.fromstring(data.lstrip())
    except ElementTree.ParseError:
        # HTML's own entities, stray &s and control characters: many feeds have them.
        m = re.match(rb'[^>]{0,80}encoding=["\']([\w.-]+)', data.lstrip())
        try:
            text = data.decode(m[1].decode() if m else "utf-8-sig", "replace")
        except LookupError:
            text = data.decode("utf-8", "replace")
        text = re.sub(r"^\s*<\?xml[^>]*\?>", "", text.lstrip("\ufeff"))
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", text)
        text = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d{1,7}|#x[0-9a-fA-F]{1,6});)(\w{1,32};)?",
                      lambda e: html.unescape(e[0]) if e[1] and html.unescape(e[0]) != e[0] else "&amp;" + (e[1] or ""), text)
        return ElementTree.fromstring(text.strip())


def when(text):
    """A date however the feed writes it, as UTC; "" if it can't be told."""
    text = (text or "").strip()
    for read in (parsedate_to_datetime, dt.datetime.fromisoformat):
        try:
            at = read(text)
            at = (at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc)
        except (ValueError, TypeError, IndexError, OverflowError):
            continue
        return min(at, dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ") if at.year > 1970 else ""
    return ""


def text_of(el, *names):
    for name in names:
        found = el.find(name)
        if found is not None and "".join(found.itertext()).strip():
            return "".join(found.itertext()).strip()
    return ""


def atom_html(el):
    if el is None:
        return ""
    if el.get("type") == "xhtml":
        for part in el.iter():
            part.tag = part.tag.replace(XHTML, "") if isinstance(part.tag, str) else part.tag
        return "".join(ElementTree.tostring(c, encoding="unicode", method="html") for c in el)
    text = "".join(el.itertext())
    return text if el.get("type") in ("html", "text/html") else html.escape(text, quote=False).replace("\n", "<br>")


def read_feed(data, address):
    """{title, site, entries} of RSS (0.9x, 1.0, 2.0) or Atom."""
    root = xml_of(data)
    tag = root.tag.rsplit("}", 1)[-1].lower()
    ns = root.tag[:root.tag.index("}") + 1] if root.tag.startswith("{") else ""
    if tag == "feed":
        links = lambda el, rel: [l for l in el.findall(f"{ns}link") if l.get("rel", "alternate") == rel and l.get("href")]
        site, items = next((l.get("href") for l in links(root, "alternate")), ""), root.findall(f"{ns}entry")
        title = words_of(text_of(root, f"{ns}title"))
    elif tag in ("rss", "rdf"):
        channel = next((c for c in root if c.tag.rsplit("}", 1)[-1] == "channel"), None)
        if channel is None:
            raise ValueError("no channel")
        ns = channel.tag[:-len("channel")]
        items = channel.findall(f"{ns}item") or root.findall(f"{ns}item")
        title, site = words_of(text_of(channel, f"{ns}title")), text_of(channel, f"{ns}link")
    else:
        raise ValueError("not a feed")
    site = urllib.parse.urljoin(address, site) if site else ""
    out = {}
    for item in items[:ENTRIES_MAX]:
        group = item.find(f"{MEDIA}group")
        if tag == "feed":
            url = next((l.get("href") for l in links(item, "alternate")), "")
            content = atom_html(item.find(f"{ns}content")) or atom_html(item.find(f"{ns}summary"))
            date, guid = text_of(item, f"{ns}published", f"{ns}updated"), text_of(item, f"{ns}id")
            author = text_of(item, f"{ns}author/{ns}name") or text_of(root, f"{ns}author/{ns}name")
            comments = next((l.get("href") for l in links(item, "replies") if l.get("type", "text/html") == "text/html"), "")
            files = [(l.get("href"), l.get("type"), l.get("length")) for l in links(item, "enclosure")]
        else:
            guid, url = text_of(item, f"{ns}guid"), text_of(item, f"{ns}link")
            if not url and re.match(r"https?://", guid):
                url = guid
            content = text_of(item, f"{CONTENT}encoded", f"{ns}description")
            date, author = text_of(item, f"{ns}pubDate", f"{DC}date"), text_of(item, f"{DC}creator", f"{ns}author")
            comments = text_of(item, f"{ns}comments")
            files = [(e.get("url"), e.get("type"), e.get("length")) for e in item.findall(f"{ns}enclosure")]
        if not any((t or "").startswith("image/") for _, t, _ in files):  # a picture said the other way, or in a group
            for el in [el for near in (item, group) if near is not None for el in [*near.findall(f"{MEDIA}content"), *near.findall(f"{MEDIA}thumbnail")]]:
                kind = el.get("type") or ("image/*" if el.tag.endswith("thumbnail") or el.get("medium") == "image" else "")
                if el.get("url") and kind.startswith("image/"):
                    files.append((el.get("url"), kind, el.get("fileSize")))
                    break
        if not content and group is not None:  # YouTube's
            content = html.escape(text_of(group, f"{MEDIA}description"), quote=False).replace("\n", "<br>")
            picture = group.find(f"{MEDIA}thumbnail")
            if picture is not None and picture.get("url"):
                content = f'<p><img src="{html.escape(picture.get("url"))}"></p>{content}'
        link = lambda u: (lambda full: full if re.match(r"https?://", full) else "")(urllib.parse.urljoin(site or address, (u or "").strip()) if u else "")
        title_ = words_of(text_of(item, f"{ns}title"))
        key = guid or url or hashlib.sha1((title_ + content).encode()).hexdigest()
        out.setdefault(key[:1000], {
            "url": link(url)[:4000], "title": title_[:500], "author": words_of(author)[:200], "at": when(date), "comments": link(comments)[:4000], "content": content[:CONTENT_MAX],
            "files": [{"url": link(u), "mime_type": (t or "")[:100], "size": int(s) if re.fullmatch(r"\d{1,15}", s or "") else 0} for u, t, s in files if link(u)][:20]})
    return {"title": title[:300], "site": site if re.match(r"https?://", site) else "", "entries": out}


def keep_entries(feed, got):
    now, batch = time.time(), hashlib.sha1(os.urandom(16)).hexdigest()[:16]
    with _lock, closing(db()) as con, con:
        for guid, e in got["entries"].items():
            con.execute("""INSERT INTO entry(feed, guid, url, title, author, at, comments, content, plain, files, batch, seen) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(feed, guid) DO UPDATE SET url=excluded.url, title=excluded.title, author=excluded.author, comments=excluded.comments,
                content=excluded.content, plain=excluded.plain, files=excluded.files, batch=excluded.batch, seen=excluded.seen""",
                        (feed, guid, e["url"], e["title"], e["author"], e["at"] or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), e["comments"],
                         e["content"], words_of(e["content"]), json.dumps(e["files"]), batch, now))
        con.execute("INSERT OR IGNORE INTO feed(id) VALUES(?)", (feed,))
        con.execute("UPDATE feed SET batch=?, title=?, site=? WHERE id=?", (batch, got["title"], got["site"], feed))
        # What left the feed long ago goes, but never a starred one. What's still in it stays: it would come back unread.
        con.execute("DELETE FROM entry WHERE feed=? AND starred=0 AND batch<>? AND seen < ? - 86400 * (CASE read WHEN 1 THEN ? ELSE ? END)", (feed, batch, now, KEEP_READ, KEEP_UNREAD))


def look_at(f):
    """One feed asked for what's new. None, or the error."""
    near = urllib.parse.urlsplit(f["url"]).hostname
    was = next(iter(sql("SELECT * FROM feed WHERE id=?", f["id"])), None)
    try:
        headers = {}
        if was and was["etag"]:
            headers["If-None-Match"] = was["etag"]
        if was and was["modified"]:
            headers["If-Modified-Since"] = was["modified"]
        try:
            data, address, answer = fetch(f["url"], near, FEED_MAX, headers)
        except urllib.error.HTTPError as e:
            if e.code != 304:
                raise
        else:
            keep_entries(f["id"], read_feed(data, address))
            sql("UPDATE feed SET etag=?, modified=? WHERE id=?", answer.get("ETag"), answer.get("Last-Modified"), f["id"])
        sql("UPDATE feed SET due=?, errors=0, error=NULL WHERE id=?", time.time() + EVERY, f["id"])
        if not was or time.time() - was["icon_at"] > 30 * 86400:
            look_for_icon(f["id"], near)
        return None
    except FAILS as e:
        return e


def failed(f, e):
    with _lock, closing(db()) as con, con:
        con.execute("INSERT OR IGNORE INTO feed(id) VALUES(?)", (f["id"],))
        errors = con.execute("SELECT errors FROM feed WHERE id=?", (f["id"],)).fetchone()[0] + 1
        con.execute("UPDATE feed SET errors=?, error=?, due=? WHERE id=?", (errors, why_not(e), time.time() + min(LONGEST, EVERY * 2 ** min(errors, 8)), f["id"]))


def look(feeds):
    """These feeds, a few at once."""
    with _busy, concurrent.futures.ThreadPoolExecutor(4) as pool:
        wrong = [(f, e) for f, e in zip(feeds, pool.map(look_at, feeds)) if e]
    if len(feeds) > 2 and len(wrong) == len(feeds) and not any(isinstance(e, urllib.error.HTTPError) for _, e in wrong):
        # None of them answered: it's this machine that's offline.
        sql(f"UPDATE feed SET due=? WHERE id IN ({marks(f['id'] for f in feeds)})", time.time() + 300)
        return
    for f, e in wrong:
        failed(f, e)


def look_for_icon(feed, near):
    site = sql("SELECT site FROM feed WHERE id=?", feed)[0]["site"]
    sql("UPDATE feed SET icon_at=? WHERE id=?", time.time(), feed)
    if not site:
        return
    tries = [urllib.parse.urljoin(site, "/favicon.ico")]
    try:
        page, at, _ = fetch(site, near, PAGE_MAX)
        tries = [urllib.parse.urljoin(at, l["href"]) for l in Links.of(page) if "icon" in l.get("rel", "").lower().split() and l.get("href")][:2] + tries
    except FAILS:
        pass
    for url in tries:
        try:
            data, _, headers = fetch(url, near, ICON_MAX)
        except FAILS:
            continue
        kind = (headers.get("Content-Type") or "").split(";")[0].strip().lower()
        kind = "image/png" if data[:4] == b"\x89PNG" else "image/x-icon" if data[:4] == b"\0\0\1\0" else kind
        if data and kind.startswith("image/"):
            sql("UPDATE feed SET icon=?, kind=? WHERE id=?", data, kind, feed)
            return


# ----------------------------------------------------------- a site's own page

def page_text(data, headers=None):
    m = re.search(r"charset=[\"']?([\w.-]+)", (headers.get("Content-Type") or "") if headers else "") or re.search(r"<meta[^>]+charset=[\"']?([\w.-]+)", data[:4096].decode("latin-1"), re.I)
    try:
        return data.decode(m[1] if m else "utf-8", "replace")
    except LookupError:
        return data.decode("utf-8", "replace")


class Links(HTMLParser):
    """A page's <link>s."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag == "link" and len(self.found) < 200:
            self.found.append({k: v or "" for k, v in attrs})

    @classmethod
    def of(cls, data):
        p = cls()
        p.feed(page_text(data)[:1_000_000])
        return p.found


def discover(address):
    """[{title, url}]: the feed at an address, or those its page names."""
    near = urllib.parse.urlsplit(address).hostname
    try:
        data, at, _ = fetch(address, near, FEED_MAX)
    except FAILS as e:
        raise NewsError(why_not(e)) from None
    try:
        return [{"title": read_feed(data, at)["title"], "url": address}]
    except (ValueError, ElementTree.ParseError):
        pass
    found = {}
    for l in Links.of(data):
        if "alternate" in l.get("rel", "").lower().split() and l.get("type", "").split(";")[0].strip().lower() in FEED_TYPES and l.get("href"):
            url = urllib.parse.urljoin(at, l["href"])
            found.setdefault(url, {"title": l.get("title") or url, "url": url})
    if found:
        return list(found.values())
    for guess in GUESSES:
        url = urllib.parse.urljoin(at, guess)
        try:
            data, _, _ = fetch(url, near, FEED_MAX)
            return [{"title": read_feed(data, url)["title"], "url": url}]
        except FAILS:
            continue
    raise NewsError("That site doesn't seem to have a feed", 404)


class Page(HTMLParser):
    """A page as a tree, without what's never the article."""
    LEFT_OUT = {"script", "style", "nav", "footer", "aside", "form", "button", "svg", "noscript", "template", "select", "dialog", "head", "object"}
    VOID = {"area", "br", "col", "hr", "img", "wbr", "input", "link", "meta", "source", "track", "embed", "base", "param"}
    BLOCKS = {"p", "div", "section", "article", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "figure", "main", "header"}
    NOISE = re.compile(r"(^|[-_ ])(comments?|share|sharing|social|related|newsletter|promo|cookies?|sidebar|subscribe|advert\w*|ads?|breadcrumbs?|recommend\w*|popup|modal|paywall)([-_ ]|$)", re.I)

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {"tag": "div", "attrs": [], "kids": [], "up": None, "depth": 0}
        self.at, self.gone = self.root, []

    def handle_starttag(self, tag, attrs):
        if self.gone:
            if tag == self.gone[-1]:
                self.gone.append(tag)
            return
        marks_ = " ".join(v or "" for k, v in attrs if k in ("class", "id"))
        if tag in self.LEFT_OUT or tag not in ("html", "body", "article", "main") and tag not in self.VOID and self.NOISE.search(marks_):
            self.gone.append(tag)
            return
        if tag in self.BLOCKS and self.at["tag"] == "p":
            self.at = self.at["up"]
        node = {"tag": tag, "attrs": attrs, "kids": [], "up": self.at, "depth": self.at["depth"] + 1}
        self.at["kids"].append(node)
        if tag not in self.VOID and node["depth"] < 200:
            self.at = node

    def handle_startendtag(self, tag, attrs):
        if tag in self.VOID:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.gone:
            if tag == self.gone[-1]:
                self.gone.pop()
            return
        node = self.at
        while node and node["tag"] != tag:
            node = node["up"]
        if node and node["up"]:
            self.at = node["up"]

    def handle_data(self, data):
        if not self.gone:
            self.at["kids"].append(data)


def text_in(node, only=None, inside=False):
    if isinstance(node, str):
        return node if only is None or inside else ""
    return "".join(text_in(k, only, inside or node["tag"] == only) for k in node["kids"])


def html_in(node):
    if isinstance(node, str):
        return html.escape(node, quote=False)
    if node["tag"] in Page.VOID:
        return f"<{node['tag']}{attrs_in(node)}>"
    return f"<{node['tag']}{attrs_in(node)}>{''.join(html_in(k) for k in node['kids'])}</{node['tag']}>"


def attrs_in(node):
    have = dict(node["attrs"])
    if node["tag"] == "img" and have.get("data-src") and not re.match(r"\s*(https?:|/)", have.get("src") or ""):
        have["src"] = have["data-src"]  # one it loads only when it's scrolled to
    return "".join(f' {k}="{html.escape(have[k] or "")}"' for k in ("src", "href", "alt", "title", "datetime", "colspan", "rowspan") if k in have)


def whole_article(data, headers=None):
    """The part of a page with the article's words: where its paragraphs are."""
    page = Page()
    page.feed(page_text(data, headers))
    page.close()
    scores, order = {}, [page.root]
    for node in order:
        order += [k for k in node["kids"] if not isinstance(k, str)]
        if node["tag"] in ("p", "pre", "blockquote") and node["up"]:
            said = re.sub(r"\s+", " ", text_in(node)).strip()
            if len(said) < 25:
                continue
            worth = 1 + said.count(",") + min(len(said) / 100, 3)
            for up, part in ((node["up"], 1), (node["up"]["up"], 0.5)):
                if up:
                    scores[id(up)] = (scores.get(id(up), (0, up))[0] + worth * part, up)
    best = max(scores.values(), key=lambda s: s[0] * (1 - len(text_in(s[1], "a")) / max(1, len(text_in(s[1])))), default=(0, None))[1]
    if best is None:
        raise NewsError("There's no article to be found on its page")
    up = best
    while up and up["tag"] != "article":
        up = up["up"]
    words = html_in(up or best)
    if len(words_of(words)) < 200:
        raise NewsError("There's no article to be found on its page")
    return words


# ------------------------------------------------------- what's asked of Miniflux

def ask(method, path, body=None, query=None, **_):
    """Miniflux's answer to the same question."""
    parts = path.strip("/").split("/")
    given = body if isinstance(body, dict) else {}
    number = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
    match (method, parts[0], *("n" if p.isdigit() else p for p in parts[1:])):
        case ("GET", "me"):
            return {"id": 1, "username": ""}
        case ("GET", "categories"):
            return [{"id": number_of(c), "title": c} for c in followed()[1]]
        case ("GET", "feeds"):
            return feeds_now()
        case ("GET", "feeds", "counters"):
            return {"unreads": {str(r["feed"]): r["n"] for r in sql("SELECT feed, COUNT(*) n FROM entry WHERE read=0 GROUP BY feed")}}
        case ("GET", "feeds", "n", "icon"):
            row = next(iter(sql("SELECT icon, kind FROM feed WHERE id=? AND icon IS NOT NULL", number)), None)
            return {"data": f"{row['kind']};base64,{base64.b64encode(row['icon']).decode()}"} if row else None
        case ("GET", "entries"):
            return entries(followed()[0], query or {})
        case ("GET", "feeds", "n", "entries"):
            return entries({k: f for k, f in followed()[0].items() if k == number}, query or {})
        case ("GET", "categories", "n", "entries"):
            return entries({k: f for k, f in followed()[0].items() if number_of(f["category"]) == number}, query or {})
        case ("GET", "entries", "n"):
            row = entry(number)
            return {**shaped(row, followed()[0]), "content": row["content"], "base": row["url"]}
        case ("GET", "entries", "n", "fetch-content"):
            return fetch_article(entry(number))
        case ("PUT", "entries"):
            sql(f"UPDATE entry SET read=? WHERE id IN ({marks(given['entry_ids'])})", int(given["status"] == "read"))
        case ("PUT", "entries", "n", "bookmark"):
            entry(number)
            sql("UPDATE entry SET starred=1-starred WHERE id=?", number)
        case ("PUT", "users", "n", "mark-all-as-read"):
            sql(f"UPDATE entry SET read=1 WHERE feed IN ({marks(followed()[0])})")
        case ("PUT", "feeds", "n", "mark-all-as-read"):
            sql("UPDATE entry SET read=1 WHERE feed=?", number)
        case ("PUT", "categories", "n", "mark-all-as-read"):
            sql(f"UPDATE entry SET read=1 WHERE feed IN ({marks(k for k, f in followed()[0].items() if number_of(f['category']) == number)})")
        case ("PUT", "feeds", "refresh"):
            refresh(list(followed()[0].values()))
        case ("PUT", "feeds", "n", "refresh"):
            f = the_feed(number)
            e = look_at(f)
            if e:
                failed(f, e)
                raise NewsError(why_not(e))
        case ("POST", "discover"):
            return discover(given["url"])
        case ("POST", "categories"):
            title = given["title"]
            if not title:
                raise ValueError("a category needs a name")
            with _lock:
                root, body_ = opml()
                group_in(body_, title)
                opml_save(root)
            return {"id": number_of(title)}
        case ("POST", "feeds"):
            return follow(given["feed_url"], category_named(given["category_id"]))
        case ("PUT", "feeds", "n"):
            change(number, given.get("title"), category_named(given["category_id"]) if given.get("category_id") else None)
        case ("DELETE", "feeds", "n"):
            change(number, remove=True)
        case ("DELETE", "categories", "n"):
            drop_category(category_named(number))
        case ("POST", "import"):
            bring_in(body)
        case _:
            raise ValueError("no such question")
    return None


def feeds_now():
    state = {r["id"]: r for r in sql("SELECT id, title, site, errors, error, icon IS NOT NULL icon FROM feed")}
    out = []
    for f in followed()[0].values():
        s = state.get(f["id"])
        trouble = bool(s and s["errors"] >= TROUBLE)
        out.append({"id": f["id"], "title": f["title"] or (s["title"] if s else "") or f["url"], "feed_url": f["url"], "site_url": f["site"] or (s["site"] if s else "") or "",
                    "category": {"id": number_of(f["category"]), "title": f["category"]}, "icon": {"icon_id": 1} if s and s["icon"] else None,
                    "parsing_error_count": s["errors"] if trouble else 0, "parsing_error_message": s["error"] if trouble else ""})
    return out


def the_feed(number):
    f = followed()[0].get(number)
    if not f:
        raise NewsError("You don't follow that one any more", 404)
    return f


def entry(number):
    row = next(iter(sql("SELECT * FROM entry WHERE id=?", number)), None)
    if row is None:
        raise NewsError("That article is gone", 404)
    return row


def shaped(row, feeds):
    f = feeds.get(row["feed"]) or {}
    return {"id": row["id"], "title": row["title"], "url": row["url"], "author": row["author"], "published_at": row["at"], "status": "read" if row["read"] else "unread",
            "starred": bool(row["starred"]), "reading_time": max(1, round(row["length"] / 1300)) if "length" in row.keys() else 0, "comments_url": row["comments"],
            "feed_id": row["feed"], "feed": {"title": f.get("title") or f.get("url") or ""}, "enclosures": json.loads(row["files"] or "[]"),
            "content": row["content"] if "content" in row.keys() else ""}


def entries(feeds, query):
    where, values = [f"feed IN ({marks(feeds)})"], []
    if query.get("starred"):
        where.append("starred=1")
    if query.get("status") == "unread":
        where.append("read=0")
    for name, than in (("published_after", ">"), ("published_before", "<")):
        if query.get(name) is not None:
            where.append(f"at {than} ?")
            values.append(dt.datetime.fromtimestamp(int(query[name]), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    for word in (query.get("search") or "").split()[:10]:
        where.append("(title LIKE ? ESCAPE '\\' OR plain LIKE ? ESCAPE '\\')")
        values += ["%" + re.sub(r"([\\%_])", r"\\\1", word) + "%"] * 2
    where = " AND ".join(where)
    total = sql(f"SELECT COUNT(*) n FROM entry WHERE {where}", *values)[0]["n"]
    rows = sql(f"SELECT id, title, url, author, at, read, starred, comments, feed, files, length(plain) length, substr(content, max(1, instr(content, '<img')), 4000) content FROM entry WHERE {where} ORDER BY at DESC, id DESC LIMIT ? OFFSET ?",
               *values, int(query.get("limit") or 40), int(query.get("offset") or 0))
    return {"total": total, "entries": [shaped(r, feeds) for r in rows]}


def fetch_article(row):
    if not row["url"]:
        raise NewsError("It has no page of its own")
    f = followed()[0].get(row["feed"])
    try:
        data, at, headers = fetch(row["url"], urllib.parse.urlsplit(f["url"]).hostname if f else None, PAGE_MAX)
    except FAILS as e:
        raise NewsError(why_not(e)) from None
    return {"content": whole_article(data, headers), "base": at}


def follow(url, category):
    near = urllib.parse.urlsplit(url).hostname
    if number_of(url) in followed()[0]:
        raise NewsError("You already follow that one", 409)
    try:
        data, at, answer = fetch(url, near, FEED_MAX)
        got = read_feed(data, at)
    except FAILS as e:
        raise NewsError(why_not(e)) from None
    with _lock:
        root, body = opml()
        title = got["title"] or near
        ElementTree.SubElement(group_in(body, category), "outline", {"type": "rss", "text": title, "title": title, "xmlUrl": url, **({"htmlUrl": got["site"]} if got["site"] else {})})
        opml_save(root)
    keep_entries(number_of(url), got)
    sql("UPDATE feed SET etag=?, modified=?, due=?, icon_at=0, errors=0, error=NULL WHERE id=?", answer.get("ETag"), answer.get("Last-Modified"), time.time() + EVERY, number_of(url))
    try:
        look_for_icon(number_of(url), near)
    except FAILS:
        pass
    return {"feed_id": number_of(url)}


def change(number, title=None, category=None, remove=False):
    with _lock:
        root, body = opml()
        found = next(((o, up) for o, up, _ in outlines(body) if number_of(o.get("xmlUrl").strip()) == number), None)
        if not found:
            raise NewsError("You don't follow that one any more", 404)
        o, up = found
        if title:
            o.set("text", title)
            o.set("title", title)
        if category or remove:
            up.remove(o)
        if category:
            group_in(body, category).append(o)
        opml_save(root)
        if remove:
            sql("DELETE FROM entry WHERE feed=?", number)
            sql("DELETE FROM feed WHERE id=?", number)


def drop_category(title):
    with _lock:
        root, body = opml()
        if any(c == title for _, _, c in outlines(body)):
            raise NewsError("There are still feeds in it", 409)
        for o in body.findall("outline"):
            if not o.get("xmlUrl") and named(o) == title:
                body.remove(o)
        opml_save(root)


def bring_in(data):
    """Another reader's OPML, added to yours."""
    try:
        theirs = ElementTree.fromstring(data).find("body")
    except (ElementTree.ParseError, ValueError):
        theirs = None
    if theirs is None:
        raise ValueError("That isn't an OPML file")
    with _lock:
        root, body = opml()
        have = {o.get("xmlUrl").strip() for o, _, _ in outlines(body)}
        for o, _, category in outlines(theirs):
            if o.get("xmlUrl").strip() not in have:
                ElementTree.SubElement(group_in(body, category), "outline", dict(o.attrib))
        opml_save(root)
    _wake.set()


def refresh(feeds):
    """All of them now; the answer waits a while, the rest comes in after it."""
    done = threading.Event()
    threading.Thread(target=lambda: (look(feeds), done.set()), name="news-refresh", daemon=True).start()
    done.wait(20)


def news_keeper(on):
    """Feeds that are due, while `on()` says News runs on its own."""
    said = ""
    while True:
        _wake.clear()
        try:
            if on() and opml_file().exists():
                due = {r["id"]: r["due"] for r in sql("SELECT id, due FROM feed")}
                feeds = [f for f in followed()[0].values() if due.get(f["id"], 0) <= time.time()]
                if feeds:
                    look(feeds)
            said = ""
        except Exception as e:
            if repr(e) != said:
                said = repr(e)
                print(f"news: {said[:300]}", flush=True)
        _wake.wait(300)
