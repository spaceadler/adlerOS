"""News with Miniflux: its key, your feeds and categories, the articles,
and an article as a page of its own. Miniflux fetches the feeds and keeps
what's read and starred; adlerOS shows it and tells it what you did. Without
Miniflux, news_local.py answers the same questions."""
import base64
import binascii
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private
from features import news_local
from features.mail_message import Clean
from features.outside import _public


NEWS_FILE = DATA / "news-miniflux.json"
PAGE = 40
ANSWER_MAX = 20 * 1024 * 1024
VIEW = re.compile(r"(unread|all|starred)|(category|feed)-(\d{1,12})")
# A picture Miniflux fetches for you: signed by it, so only its own work.
PROXIED = re.compile(r"/proxy/([A-Za-z0-9_=-]{20,100})/([A-Za-z0-9_=-]{4,8000})$")
ICONS = ("image/png", "image/jpeg", "image/gif", "image/webp", "image/x-icon", "image/vnd.microsoft.icon", "image/svg+xml")


class Stay(urllib.request.HTTPRedirectHandler):
    """The key goes to the address you gave and nowhere it points on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


def miniflux():
    """(address or None, {token, user, id} or None)."""
    try:
        saved = json.loads(NEWS_FILE.read_text())
    except (OSError, ValueError):
        saved = {}
    saved = saved if isinstance(saved, dict) else {}
    return install_setting("MINIFLUX_URL").rstrip("/") or saved.get("url") or found_miniflux(), saved if saved.get("token") else None


def found_miniflux():
    """Miniflux among your apps, by its port here."""
    return service_url("MINIFLUX_URL", "miniflux")


def ask(method, path, body=None, query=None, timeout=30, conn=None):
    """Miniflux's answer, or News' own without it. LookupError with neither."""
    if not conn and news_alone():
        return news_local.ask(method, path, body, query)
    url, saved = conn or miniflux()
    if not url or not saved:
        raise LookupError("not set up")
    full = f"{url}/v1{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(full, data=data, method=method, headers={
        "X-Auth-Token": saved["token"], "Accept": "application/json", **({"Content-Type": "application/json"} if data else {})})
    with _open(request, timeout=timeout) as r:
        raw = r.read(ANSWER_MAX)
    return json.loads(raw) if raw.strip() else None


def news_alone():
    """Whether News fetches the feeds itself: no Miniflux, but a storage."""
    return not all(miniflux()) and news_local.local_on()


def news_on():
    return all(miniflux()) or news_local.local_on()


def said(e):
    """What Miniflux gave as the reason, in one line."""
    try:
        return str(json.loads(e.read(65536)).get("error_message") or "")[:300]
    except (ValueError, AttributeError, OSError):
        return ""


def news_status():
    url, saved = miniflux()
    alone = news_alone()
    return {"connected": bool(url and saved) or alone, "local": f"{news_local.folder_shown()}/feeds.opml" if alone else None, "empty": alone and not news_local.opml_file().exists(),
            "user": (saved or {}).get("user"), "found": bool(url), "fixed": bool(install_setting("MINIFLUX_URL"))}


def news_connect(token, url=""):
    """{ok, user} or {error}. An empty key disconnects; the feeds stay in Miniflux."""
    if not token:
        NEWS_FILE.unlink(missing_ok=True)
        return {"ok": True}
    if url and not re.fullmatch(r"https?://[^\s/?#@]+(/[^\s?#]*)?", url):
        return {"error": "The address starts with http:// or https://, as in your browser."}
    url = url.rstrip("/")
    at = install_setting("MINIFLUX_URL").rstrip("/") or url or found_miniflux()
    if not at:
        return {"error": "Miniflux isn't among your apps here, so give its address too."}
    try:
        me = ask("GET", "/me", conn=(at, {"token": token}), timeout=15)
        saved = {"token": token, "user": str(me["username"]), "id": int(me["id"]), **({"url": url} if url else {})}
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return {"error": "That address sends on to another one. Give the one Miniflux ends up at in your browser."}
        if e.code == 404:
            return {"error": "Something answers there, but it isn't Miniflux."}
        return {"error": "Miniflux doesn't take that key." if e.code in (401, 403) else f"Miniflux said {e.code}."}
    except (ValueError, KeyError, TypeError):
        return {"error": "Something answers there, but it isn't Miniflux."}
    except OSError:
        return {"error": "Miniflux doesn't answer at that address."}
    write_private(NEWS_FILE, json.dumps(saved))
    return {"ok": True, "user": saved["user"]}


def news_feeds():
    """Your categories, each with its feeds and how much is unread."""
    unread = (ask("GET", "/feeds/counters") or {}).get("unreads") or {}
    groups = {c["id"]: {"id": c["id"], "title": c.get("title") or "", "feeds": []} for c in ask("GET", "/categories") or []}
    for f in ask("GET", "/feeds") or []:
        cat = f.get("category") or {}
        group = groups.setdefault(cat.get("id"), {"id": cat.get("id"), "title": cat.get("title") or "", "feeds": []})
        group["feeds"].append({"id": f["id"], "title": f.get("title") or f.get("feed_url") or "", "site": f.get("site_url") or "", "unread": unread.get(str(f["id"]), 0),
                               "icon": bool((f.get("icon") or {}).get("icon_id")), "problem": (f.get("parsing_error_message") or "")[:300] if f.get("parsing_error_count") else ""})
    out = sorted(groups.values(), key=lambda g: g["title"].lower())
    for g in out:
        g["feeds"].sort(key=lambda f: f["title"].lower())
        g["unread"] = sum(f["unread"] for f in g["feeds"])
    return {"categories": out, "unread": sum(g["unread"] for g in out)}


class Pictures(HTMLParser):
    """The first picture in an article's HTML that isn't there to count readers."""
    found = ""

    def handle_starttag(self, tag, attrs):
        have = dict(attrs)
        if tag == "img" and not self.found and not any((have.get(k) or "").strip() in ("0", "1", "2") for k in ("width", "height")):
            self.found = have.get("src") or ""


def beside(e):
    """The picture a feed sends beside the words, not in them, or ""."""
    return next((f["url"] for f in e.get("enclosures") or [] if re.match(r"https?://", f.get("url") or "")
                 and ((f.get("mime_type") or "").startswith("image/") or re.search(r"\.(jpe?g|png|webp|gif|avif)$", f["url"].split("?")[0], re.I))), "")


def picture_of(e):
    """An article's picture for the list: one in its words, else the one
    beside them. Only what the page may load: https, or through Miniflux."""
    look = Pictures()
    look.feed((e.get("content") or "")[:60000])
    address = joined(e.get("url") or "", look.found) if look.found else beside(e)
    m = PROXIED.search(address)
    return f"/api/news/picture/{m[1]}/{m[2]}" if m else address if address.startswith("https://") else ""


def about(e):
    """An article for the list; its words are asked for one at a time."""
    feed, shown = e.get("feed") or {}, beside(e)
    return {"id": e["id"], "title": e.get("title") or "", "url": e.get("url") or "", "author": e.get("author") or "", "date": e.get("published_at") or "",
            "read": e.get("status") == "read", "starred": bool(e.get("starred")), "minutes": e.get("reading_time") or 0, "comments": e.get("comments_url") or "",
            "feed": e.get("feed_id"), "from": feed.get("title") or "", "picture": picture_of(e),
            "files": [{"url": f.get("url") or "", "type": f.get("mime_type") or "", "size": f.get("size") or 0} for f in e.get("enclosures") or [] if re.match(r"https?://", f.get("url") or "") and f["url"] != shown][:20]}


def news_entries(view, q="", unread=False, skip=0):
    """A page of articles, newest first. view: unread, all, starred,
    category-3 or feed-7."""
    m = VIEW.fullmatch(view)
    if not m:
        raise ValueError("no such view")
    query = {"order": "published_at", "direction": "desc", "limit": PAGE, "offset": max(0, skip)}
    where = "/entries"
    if m[2]:
        where = f"/{'categories' if m[2] == 'category' else 'feeds'}/{m[3]}/entries"
    if m[1] == "starred":
        query["starred"] = "true"
    if m[1] == "unread" or (unread and m[1] != "starred"):
        query["status"] = "unread"
    if q:
        query["search"] = q
    got = ask("GET", where, query=query)
    return {"total": got.get("total") or 0, "entries": [about(e) for e in got.get("entries") or [] if e.get("status") != "removed"], "page": PAGE}


class Article(Clean):
    """An article's HTML, rewritten like a message's: nothing that runs.
    Its pictures load, through Miniflux where it fetches them itself; what
    was a player in a frame becomes a link to it."""

    def __init__(self, base=None):
        super().__init__({}, True)
        self.base = base  # its own address, where the links in it may leave that out

    def picture(self, address):
        m = PROXIED.search(address.strip())
        return f"/api/news/picture/{m[1]}/{m[2]}" if m else super().picture(address)

    def handle_starttag(self, tag, attrs):
        if self.base:
            attrs = [(k, joined(self.base, v) if k in ("src", "href") and v else v) for k, v in attrs]
        if tag in ("iframe", "video", "audio", "source") and not self.gone:
            src = (dict(attrs).get("src") or "").strip()
            src = f"https:{src}" if src.startswith("//") else src
            if re.match(r"https?://", src):
                super().handle_starttag("p", [])
                super().handle_starttag("a", [("href", re.sub(r"^https://www\.youtube(-nocookie)?\.com/embed/([\w-]+).*", r"https://www.youtube.com/watch?v=\2", src))])
                super().handle_data("Open the video" if tag != "audio" else "Open the recording")
                super().handle_endtag("a")
                super().handle_endtag("p")
        super().handle_starttag(tag, attrs)


def joined(base, address):
    try:
        return urllib.parse.urljoin(base, address.strip())
    except ValueError:
        return ""


STYLE = ("<style>:root{color-scheme:dark}body{margin:0;background:#1c1c1f;color:#e6e6ea;font:17px/1.65 -apple-system,system-ui,sans-serif;overflow-wrap:break-word;padding:22px 24px}"
         "a{color:#7fb8ff}img,video{max-width:100%;height:auto;border-radius:8px}pre{overflow:auto;padding:12px;border-radius:8px;background:#0004;font-size:14px}figure{margin:1em 0}"
         "figcaption{color:#9a9aa2;font-size:14px}blockquote{margin:1em 0;padding-left:16px;border-left:3px solid #fff3}table{display:block;overflow:auto;border-collapse:collapse}td,th{padding:5px 9px;border:1px solid #fff2}h1,h2,h3{line-height:1.3}</style>")


def news_page(number, full=False):
    """An article as a page: as the feed has it, or (full) as its site does,
    which Miniflux fetches and cuts down to the words."""
    got = ask("GET", f"/entries/{number}/fetch-content", timeout=60) if full else ask("GET", f"/entries/{number}")
    clean = Article(got.get("base"))
    clean.feed(got.get("content") or "")
    clean.close()
    words = "".join(clean.out)
    if "<img" not in words:  # the one its feed sends beside the words, above them
        above = beside(ask("GET", f"/entries/{number}") if full else got)
        if above:
            words = f'<p><img src="{html.escape(clean.picture(above) or "")}" alt=""></p>{words}'
    words = words or "<p>This article has no text of its own here.</p>"
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><base target="_blank">{STYLE}</head><body dir="auto">{words}</body></html>'


def news_picture(rest):
    """A picture through Miniflux's own proxy: the open answer."""
    if not PROXIED.fullmatch(f"/proxy/{rest}"):
        raise ValueError("not a picture of Miniflux's")
    url, saved = miniflux()
    if not url or not saved:
        raise LookupError("not set up")
    return _open(urllib.request.Request(f"{url}/proxy/{rest}"), timeout=30)


def news_icon(feed):
    """(bytes, type) of a feed's little picture, or None."""
    got = ask("GET", f"/feeds/{feed}/icon")
    kind, _, data = str((got or {}).get("data") or "").partition(";base64,")
    if kind not in ICONS:
        return None
    try:
        return base64.b64decode(data, validate=True), kind
    except binascii.Error:
        return None


def news_star(number, on):
    # Miniflux only switches it: look first, so pressing twice on two devices doesn't undo it.
    if bool(ask("GET", f"/entries/{number}").get("starred")) != on:
        ask("PUT", f"/entries/{number}/bookmark")


def news_read_all(view):
    m = VIEW.fullmatch(view)
    if m and m[2]:
        ask("PUT", f"/{'categories' if m[2] == 'category' else 'feeds'}/{m[3]}/mark-all-as-read")
    elif m and m[1] in ("unread", "all"):
        ask("PUT", f"/users/{int(ask('GET', '/me')['id'])}/mark-all-as-read")
    else:
        raise ValueError("not one that can be marked read at once")


def news_add(address, category, title="", outside=False):
    """Follow a site or a feed. {ok, feed}, or {choices: [{title, url}]}
    when the site has several. outside: it has to be on the internet, and so
    has the feed its page names, since it wasn't you who gave it."""
    if not re.match(r"https?://", address):
        address = f"https://{address}"
    if outside and not _public(address):
        raise ValueError("that address isn't on the internet")
    found = ask("POST", "/discover", {"url": address}, timeout=60) or []
    if len(found) > 1 and address not in [f.get("url") for f in found]:
        return {"choices": [{"title": f.get("title") or f["url"], "url": f["url"]} for f in found if f.get("url")][:30]}
    feed = address if len(found) != 1 else found[0]["url"]
    if outside and not _public(feed):
        raise ValueError("that site's feed isn't on the internet")
    if title:
        group = ask("POST", "/categories", {"title": title})
        category = group["id"]
    if not category:
        category = min(c["id"] for c in ask("GET", "/categories"))
    return {"ok": True, "feed": ask("POST", "/feeds", {"feed_url": feed, "category_id": int(category)}, timeout=60)["feed_id"]}
