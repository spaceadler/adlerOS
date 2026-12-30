"""Web: searching with 4get, and reading a page (features/websearch.py)."""
from core.config import ICON_CSP
from features import websearch
from features.news_local import NewsError
from web.router import get, post


def answered(req, ask):
    try:
        return req.send_json(200, ask())
    except (websearch.SearchError, NewsError) as e:
        return req.send_json(502, {"error": str(e)})
    except LookupError as e:
        return req.send_json(409, {"error": str(e)[:200]})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/web/status")
def status(req):
    return req.send_json(200, websearch.web_status())


@get("/api/web/start")
def start(req):
    """Your favourites, what you searched for, and the engines."""
    return req.send_json(200, websearch.start())


@post("/api/web/search", body=16384)
def search(req):
    """{q, kind, engine?, more?, note?}. note: false keeps it out of the recent searches."""
    b = req.body
    return answered(req, lambda: websearch.search(b.get("kind") or "web", b.get("q"), b.get("engine") or "", b.get("more") or "", b.get("note") is not False))


@post("/api/web/change", body=16384)
def change(req):
    return answered(req, lambda: websearch.change(req.body))


@get("/api/web/page")
def page(req):
    """?u=: the page's article, for Web's frame. Nothing in it runs."""
    try:
        body = websearch.reading(req.arg("u"))
    except (NewsError, ValueError) as e:
        return req.send_json(502 if isinstance(e, NewsError) else 400, {"error": str(e)[:200]})
    csp = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; "
           "sandbox allow-same-origin allow-popups allow-popups-to-escape-sandbox")
    return req.send(200, body.encode("utf-8", "replace"), "text/html; charset=utf-8", [("Cache-Control", "private, no-store")], csp=csp, framed="SAMEORIGIN")


def passed(req, ask, days):
    try:
        with ask() as r:
            kind = r.headers.get_content_type()
            if not kind.startswith("image/") or "svg" in kind:
                return req.send(404, b"no picture")
            return req.pass_on(r, kind, cache=f"private, max-age={days * 86400}", csp=ICON_CSP)
    except (LookupError, OSError, ValueError):
        return req.send(404, b"no picture")


@get("/api/web/picture")
def picture(req):
    """?u=&size=small: a picture, fetched by 4get."""
    return passed(req, lambda: websearch.picture(req.arg("u"), req.arg("size") == "small"), 1)


@get("/api/web/icon")
def icon(req):
    """?host=: a site's little icon."""
    return passed(req, lambda: websearch.icon(req.arg("host")), 7)
