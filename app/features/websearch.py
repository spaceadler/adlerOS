"""Web: what 4get finds, asked through its API (/api/v1). The search, the
pictures beside the results and the pages you read here all go through the
server, so no site gets to see the device you're on. Kept here (data/web.json):
your favourites, what you searched for (unless you turn that off) and the
engine you picked."""
import html
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import service_url
from core.util import write_private
from features.news import STYLE, Article
from features.news_local import NewsError, page_text, whole_article
from features.outside import _public, open_outside

KEPT = DATA / "web.json"
AGENT = "Mozilla/5.0 (compatible; adlerOS Web)"
RECENT, FAVOURITES, PAGE_MAX = 40, 200, 5 << 20
# What 4get can ask, by the names it has for them. Without one of yours, the
# first of them (as many as TRIES says) are asked until one has something.
ENGINES = {
    "web": ("ddg", "brave", "startpage", "qwant", "mojeek", "marginalia", "google", "yandex", "ghostery", "yep", "mwmbl", "wiby"),
    "images": ("ddg", "brave", "startpage", "google", "qwant", "yandex", "flickr", "pexels", "pixabay", "unsplash", "imgur"),
    "videos": ("yt", "ddg", "brave", "google", "startpage", "qwant", "yandex", "vimeo", "sepiasearch"),
    "news": ("ddg", "brave", "startpage", "google", "qwant", "mojeek"),
}
TRIES = {"web": 6, "images": 3, "videos": 3, "news": 3}
NAMES = {"ddg": "DuckDuckGo", "yt": "YouTube", "sepiasearch": "Sepia Search", "wiby": "Wiby"}
FOUND_IN = {"web": "web", "images": "image", "videos": "video", "news": "news"}
_lock = threading.Lock()
_answers = {}  # (kind, words or token, engine): (when, answer). 4get asks its callers to keep them, and a token for more works once
_failed = {}   # (kind, engine): when it last failed, so the next search doesn't wait for it again
KEEP, SKIP = 15 * 60, 10 * 60


class SearchError(Exception):
    """What went wrong with 4get, in words for the page."""


class NoFourget(SearchError):
    """4get itself, not one engine: asking for another doesn't help."""


def engine_name(engine):
    return NAMES.get(engine, engine.capitalize())


def asked(path, query=None, timeout=25):
    url = service_url("FOURGET_URL", "4get", "fourget")
    if not url:
        raise LookupError("4get isn't installed")
    request = urllib.request.Request(f"{url}/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), headers={"User-Agent": AGENT, "Accept": "*/*"})
    return urllib.request.urlopen(request, timeout=timeout)


def asked_json(path, query=None, timeout=25):
    try:
        with asked(path, query, timeout) as r:
            got = json.loads(r.read(8 << 20))
    except urllib.error.HTTPError as e:
        try:
            got = json.loads(e.read(65536))
        except (OSError, ValueError):
            raise SearchError(f"4get said {e.code}") from None
    except (OSError, ValueError):
        raise NoFourget("4get didn't answer") from None
    if not isinstance(got, dict):
        raise SearchError("4get's answer wasn't what Web expects")
    said = str(got.get("status") or "")
    if said != "ok":
        if '"pass" token' in said:
            raise NoFourget("4get wants a captcha solved first. Turn its bot protection off, and Web can ask it")
        raise SearchError(said.strip().rstrip(".!")[:200] or "4get's answer wasn't what Web expects")
    return got


def web_status():
    url = service_url("FOURGET_URL", "4get", "fourget")
    if not url:
        return {"url": None, "configured": False, "ok": False, "error": "noapp"}
    out = {"url": url, "configured": True, "ok": False}
    try:
        server = asked_json("ami4get", timeout=8).get("server") or {}
    except SearchError:
        return {**out, "error": "unreachable"}
    if not server.get("api_enabled"):
        return {**out, "error": "noapi"}
    if server.get("bot_protection"):
        return {**out, "error": "captcha"}
    return {**out, "ok": True}


# ------------------------------------------------------------ what's kept

def kept():
    try:
        data = json.loads(KEPT.read_text())
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    return {"favourites": data.get("favourites") or [], "recent": data.get("recent") or [], "keep": data.get("keep") is not False, "engines": data.get("engines") or {}}


def start():
    """The start page, and the engines there are."""
    return {**kept(), "choices": {k: [{"id": e, "name": engine_name(e)} for e in v] for k, v in ENGINES.items()}}


def remember(words, kind):
    with _lock:
        data = kept()
        if data["keep"]:
            data["recent"] = [{"q": words, "kind": kind}, *(r for r in data["recent"] if r["q"].lower() != words.lower())][:RECENT]
            write_private(KEPT, json.dumps(data))


def text(value, what, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{what}: text, up to {limit}")
    return value.strip()


def address(value):
    value = text(value, "url", 2000)
    if not re.match(r"https?://[^\s/]+", value, re.I) or not value.isprintable():
        raise ValueError("url: an http(s) address")
    return value


def change(given):
    do = given.get("do")
    with _lock:
        data = kept()
        if do in ("star", "unstar", "rename"):
            url = address(given.get("url"))
            at = next((i for i, f in enumerate(data["favourites"]) if f["url"] == url), None)
            if do == "unstar":
                data["favourites"] = [f for f in data["favourites"] if f["url"] != url]
            elif at is not None:
                data["favourites"][at]["title"] = text(given.get("title"), "title", 300)
            elif do == "rename":
                raise ValueError("That one isn't a favourite any more")
            elif len(data["favourites"]) >= FAVOURITES:
                raise ValueError(f"There's room for {FAVOURITES} favourites")
            else:
                new = {"url": url, "title": text(given.get("title") or url, "title", 300)}
                where = given.get("at")  # where it was, when it's brought back
                data["favourites"].insert(where if type(where) is int and where >= 0 else len(data["favourites"]), new)
        elif do == "forget":
            words = given.get("q")
            data["recent"] = [r for r in data["recent"] if words is not None and r["q"] != words]
        elif do == "keep":
            if not isinstance(given.get("on"), bool):
                raise ValueError("on: true or false")
            data["keep"] = given["on"]
            if not data["keep"]:
                data["recent"] = []
        elif do == "engine":
            kind, engine = given.get("kind"), given.get("engine")
            if kind not in ENGINES or engine and engine not in ENGINES[kind]:
                raise ValueError("engine: one that 4get has")
            data["engines"] = {k: v for k, v in {**data["engines"], kind: engine}.items() if v}
        else:
            raise ValueError("do: star, unstar, rename, forget, keep or engine")
        write_private(KEPT, json.dumps(data))
    return start()


# ------------------------------------------------------------- a search

def plain(value):
    """A description: text, or an answer's list of pieces."""
    if isinstance(value, list):
        return "\n".join(filter(None, (plain(p.get("value")) for p in value if isinstance(p, dict) and p.get("type") not in ("image", "audio"))))
    return value.strip()[:3000] if isinstance(value, str) else ""


def link(value):
    return value if isinstance(value, str) and len(value) <= 4000 and re.match(r"https?://", value, re.I) else ""


def whole(value):
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def thumb(value):
    return link(value.get("url") if isinstance(value, dict) else value)


def tidy(kind, r):
    """One result as the page has it, or None when it leads nowhere."""
    url = link(r.get("url"))
    out = {"title": plain(r.get("title")) or url, "url": url}
    if kind == "images":
        sources = [s for s in r.get("source") or [] if isinstance(s, dict) and link(s.get("url"))]
        if not sources:
            return None
        big, small = sources[0], sources[-1]
        return {**out, "url": url or big["url"], "picture": big["url"], "thumb": small["url"], "width": whole(big.get("width")), "height": whole(big.get("height"))}
    if not url:
        return None
    out |= {"about": plain(r.get("description")), "date": whole(r.get("date")), "thumb": thumb(r.get("thumb"))}
    author = r.get("author")
    if kind == "web":
        out["links"] = [{"title": plain(s.get("title")), "url": s["url"]} for s in r.get("sublink") or [] if isinstance(s, dict) and link(s.get("url")) and plain(s.get("title"))][:8]
    elif kind == "news":
        out["author"] = plain(author)
    else:
        out |= {"author": plain(author.get("name") if isinstance(author, dict) else author), "views": whole(r.get("views")), "seconds": whole(r.get("duration")), "live": r.get("duration") == "_LIVE"}
    return out


def one_answer(kind, words, engine, token, timeout=25):
    key = (kind, token or words, engine)
    with _lock:
        for k in [k for k, (at, _) in _answers.items() if time.monotonic() - at > KEEP]:
            del _answers[k]
        if key in _answers:
            return _answers[key][1]
    got = asked_json(f"api/v1/{kind}", {"npt": token, "scraper": engine} if token else {"s": words, "scraper": engine}, timeout)
    rows = got.get(FOUND_IN[kind])
    spelling = got.get("spelling") if isinstance(got.get("spelling"), dict) else {}
    out = {"items": [t for r in (rows if isinstance(rows, list) else []) if isinstance(r, dict) and (t := tidy(kind, r))],
           "more": got["npt"] if isinstance(got.get("npt"), str) else "", "engine": engine, "engineName": engine_name(engine),
           "answers": [{"title": plain(a.get("title")), "about": plain(a.get("description")), "url": link(a.get("url")), "thumb": thumb(a.get("thumb"))}
                       for a in got.get("answer") or [] if isinstance(a, dict) and plain(a.get("description"))][:3],
           "related": [r for r in got.get("related") or [] if isinstance(r, str) and r.strip()][:10],
           "instead": spelling["correction"] if spelling.get("type") in ("including", "not_many") and isinstance(spelling.get("correction"), str) else ""}
    with _lock:
        while len(_answers) >= 60:
            del _answers[next(iter(_answers))]
        _answers[key] = (time.monotonic(), out)
    return out


def search(kind, words, engine="", token="", note=True):
    """What 4get finds. engine: only that one; without it yours, else the
    first that has something. token: the page after, from `more`."""
    if kind not in ENGINES or engine and engine not in ENGINES[kind]:
        raise ValueError("kind: web, images, videos or news, with an engine 4get has for it")
    words = text(words, "What to look for", 500)
    if token:
        if not isinstance(token, str) or not re.fullmatch(r"[\w.+/=-]{1,4000}", token) or not engine:
            raise ValueError("more: as the page before gave it")
        return one_answer(kind, words, engine, token)
    data = kept()
    if note:
        remember(words, kind)
    engine = engine or data["engines"].get(kind, "")
    if engine in ENGINES[kind]:
        return one_answer(kind, words, engine, "")
    now, first = time.monotonic(), ENGINES[kind][:TRIES[kind]]
    empty, why = [], ""
    for e in [e for e in first if now - _failed.get((kind, e), -SKIP) >= SKIP] or first:
        if len(empty) == 2 or time.monotonic() - now > 40:
            break
        try:
            got = one_answer(kind, words, e, "", 12)
        except NoFourget:
            if web_status()["ok"]:  # only this one took too long
                _failed[(kind, e)] = time.monotonic()
                why = why or f"{engine_name(e)} didn't answer"
                continue
            raise
        except SearchError as error:
            _failed[(kind, e)] = time.monotonic()
            why = why or f"{engine_name(e)} said: {error}"
            continue
        if got["items"] or got["answers"]:
            return got
        empty.append(got)
    if empty:
        return empty[0]
    raise SearchError(f"None of the engines 4get asked had an answer. {why}")


# ---------------------------------------------------- pictures and pages

def picture(url, small):
    """A picture through 4get's own proxy: the open answer."""
    if not _public(address(url)):
        raise ValueError("that isn't on the internet")
    return asked("proxy", {"i": url, "s": "thumb" if small else "original"})


def icon(host):
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host) or not _public(f"https://{host}"):
        raise ValueError("that isn't on the internet")
    return asked("favicon", {"s": f"https://{host}"})


class Reading(Article):
    """A page's words. Its pictures come through 4get, like the results'."""

    def picture(self, address):
        got = super().picture(address)
        return f"/api/web/picture?{urllib.parse.urlencode({'u': got})}" if got and re.match(r"https?://", got, re.I) else got


def fetched(url):
    """A page out on the internet: (bytes, where it was in the end, headers)."""
    if not _public(address(url)):
        raise NewsError("That address isn't out on the internet")
    request = urllib.request.Request(urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5"})
    until, out = time.monotonic() + 30, b""
    try:
        r, _ = open_outside(request, 15, outside=True)
        with r:
            kind = r.headers.get_content_type()
            if kind not in ("text/html", "application/xhtml+xml"):
                raise NewsError("It's a file, not a page")
            while chunk := r.read(65536):
                out += chunk
                if len(out) > PAGE_MAX or time.monotonic() > until:
                    raise NewsError("The page is too big, or takes too long")
            return out, r.url, r.headers
    except urllib.error.HTTPError as e:
        raise NewsError({403: "The site only lets browsers in", 404: "There's nothing at that address any more"}.get(e.code, f"The site said {e.code}")) from None
    except (OSError, ValueError):
        raise NewsError("The site didn't answer") from None


def reading(url):
    """A page's article as a page of its own, for Web's frame."""
    data, at, headers = fetched(url)
    try:
        words = whole_article(data, headers)
    except NewsError:
        raise NewsError("There's no article to be found on that page") from None
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page_text(data[:200000], headers))
    title = re.sub(r"\s+", " ", html.unescape(title[1])).strip()[:300] if title else ""
    clean = Reading(at)
    clean.feed(words)
    clean.close()
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(title)}</title><base target="_blank">{STYLE}</head>'
            f'<body dir="auto">{"".join(clean.out)}</body></html>')
