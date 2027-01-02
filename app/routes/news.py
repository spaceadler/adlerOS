"""News: your feeds (from Miniflux, or fetched here), the articles, an article's own page, and
what you do with them (read, star, follow, stop following)."""
import functools
import re
import urllib.error

from web.router import get, post
from web.upstream import content_type

from features.news import (ask, news_add, news_connect, news_entries, news_feeds, news_icon, news_page, news_picture, news_read_all, news_star,
                           news_status, said)
from features.news_local import NewsError

OPML = 8 * 1024 * 1024


def news(answer):
    """A route that asks Miniflux: what goes wrong there, said the same way."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except NewsError as e:  # without Miniflux
            return req.send_json(e.code, {"error": str(e)})
        except LookupError as e:
            if isinstance(e, (KeyError, IndexError)):
                return req.send_json(502, {"error": "Miniflux's answer wasn't what News expects"})
            return req.send_json(409, {"error": "Miniflux isn't connected"})
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return req.send_json(409, {"error": "Miniflux no longer takes the key", "refused": True})
            why = said(e)
            return req.send_json(404 if e.code == 404 else 502, {"error": why or ("It's gone from Miniflux" if e.code == 404 else f"Miniflux said {e.code}")})
        except OSError:
            return req.send_json(502, {"error": "Miniflux doesn't answer right now"})
        except (ValueError, TypeError) as e:
            return req.send_json(400, {"error": str(e)})
    return asking


def number(value):
    if isinstance(value, bool) or not re.fullmatch(r"\d{1,12}", str(value)):
        raise ValueError("expected a number")
    return int(value)


@get("/api/news/status")
def status(req):
    return req.send_json(200, news_status())


@post("/api/news/connect")
def connect(req):
    token, url = str(req.body.get("token") or "").strip(), str(req.body.get("url") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_=+/.-]{0,300}", token) or len(url) > 500:
        return req.send_json(400, {"error": "That doesn't look like a Miniflux key."})
    return req.send_json(200, news_connect(token, url))


@get("/api/news/feeds")
@news
def feeds(req):
    return req.send_json(200, news_feeds())


@get("/api/news/entries")
@news
def entries(req):
    return req.send_json(200, news_entries(req.arg("view", "unread"), req.arg("q")[:200], req.arg("unread") == "1", number(req.arg("skip", "0"))))


@get("/api/news/page")
@news
def page(req):
    """The article for News' frame. Nothing in it runs; its pictures load."""
    body = news_page(number(req.arg("id")), req.arg("full") == "1")
    csp = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data: https: http:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; "
           "sandbox allow-same-origin allow-popups allow-popups-to-escape-sandbox")
    return req.send(200, body.encode("utf-8", "replace"), "text/html; charset=utf-8", [("Cache-Control", "private, no-store")], csp=csp, framed="SAMEORIGIN")


@get("/api/news/picture/")
@news
def picture(req):
    with news_picture(req.rest) as r:
        kind = content_type(r)
        if not kind.startswith("image/"):
            return req.send(404, b"")
        req.pass_on(r, kind, cache="private, max-age=86400")


@get("/api/news/icon")
@news
def icon(req):
    got = news_icon(number(req.arg("feed")))
    if not got:
        return req.send(404, b"")
    return req.send(200, got[0], got[1], [("Cache-Control", "private, max-age=86400")], csp="default-src 'none'; style-src 'unsafe-inline'; sandbox")


@post("/api/news/change", body=65536)
@news
def change(req):
    """{"do": …} with what it needs: one change in Miniflux."""
    b = req.body
    do = b.get("do")
    if do == "read":
        ids = [number(i) for i in b.get("ids") or []][:1000]
        if ids:
            ask("PUT", "/entries", {"entry_ids": ids, "status": "read" if b.get("read") is not False else "unread"})
    elif do == "star":
        news_star(number(b.get("id")), b.get("on") is True)
    elif do == "read-all":
        news_read_all(str(b.get("view")))
    elif do == "refresh":
        ask("PUT", f"/feeds/{number(b['feed'])}/refresh" if b.get("feed") else "/feeds/refresh", timeout=60)
    elif do == "add":
        address = str(b.get("url") or "").strip()
        if not address or len(address) > 2000 or re.search(r"\s", address):
            raise ValueError("expected a site's address")
        return req.send_json(200, news_add(address, number(b["category"]) if b.get("category") else None, str(b.get("newCategory") or "").strip()[:100], b.get("outside") is True))
    elif do == "edit":
        what = {**({"title": str(b["title"]).strip()[:300]} if b.get("title") else {}), **({"category_id": number(b["category"])} if b.get("category") else {})}
        if what:
            ask("PUT", f"/feeds/{number(b.get('feed'))}", what)
    elif do == "remove":
        ask("DELETE", f"/feeds/{number(b.get('feed'))}")
    elif do == "category":
        return req.send_json(200, {"ok": True, "id": ask("POST", "/categories", {"title": str(b.get("title") or "").strip()[:100]})["id"]})
    elif do == "remove-category":
        ask("DELETE", f"/categories/{number(b.get('category'))}")
    else:
        raise ValueError("no such change")
    return req.send_json(200, {"ok": True})


@post("/api/news/import", body=OPML)
@news
def import_opml(req):
    """The feeds of another reader, from the OPML file it exports."""
    text = req.body.get("opml")
    if not isinstance(text, str) or "<opml" not in text.lower():
        raise ValueError("that isn't an OPML file")
    ask("POST", "/import", text.encode(), timeout=120)
    return req.send_json(200, {"ok": True})
