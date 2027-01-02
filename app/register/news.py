"""News in the register: the feeds you follow and their articles, from Miniflux
or adlerOS's own fetching, by their number there. When is when an article was
published. All of it is somebody else's words."""
import time
import urllib.error

from features import news_local
from features.news import ask, news_alone, news_on
from register import THEIRS, App, Happened, Thing, register
from register.shared import HOUR, KEY, LONGEST, batches, good, has, line, midnight, reach, said, seconds, within

NEWEST, STARRED = 100, 50
PAGES = 5            # of a hundred, of what came in
FRESH = 14 * 86400   # older ones came along with a feed you've just followed


def asked(path, **query):
    if not news_on():
        raise LookupError("not set up")
    try:
        return ask("GET", path, query=query)
    except news_local.NewsError as e:  # News' own way to say it, which isn't one of AWAY
        if e.code == 404:
            return None
        raise OSError(str(e)) from e


def article(e, viewer):
    if e.get("status") == "removed":
        return None
    url = e.get("url") or ""
    return Thing("article", str(int(e["id"])), line(e.get("title"), LONGEST) or "An article", {"url": url} if 0 < len(url) <= KEY else {},
                 said(seconds(e["published_at"]), viewer), about=line((e.get("feed") or {}).get("title")))


def feed(f):
    return Thing("feed", str(int(f["id"])), line(f.get("title") or f.get("feed_url"), LONGEST), about=line((f.get("category") or {}).get("title")))


def articles(viewer, **query):
    got = (asked("/entries", order="published_at", direction="desc", **query) or {}).get("entries") or []
    return list(good(lambda e: article(e, viewer), got))


def find(words, viewer):
    return [t for t in good(feed, asked("/feeds") or []) if has(words, t.title)] + articles(viewer, limit=NEWEST, search=words)


def get(kind, key, viewer):
    if not key.isdecimal():
        return None
    if kind == "feed":
        return next((t for t in good(feed, asked("/feeds") or []) if t.key == key), None)
    try:
        got = asked(f"/entries/{int(key)}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return got and article(got, viewer)


def between(first, last, viewer):
    """What was published on these days: the ones you starred, at most fifty,
    then the newest hundred. Feeds have no day."""
    days = {"published_after": int(midnight(first, viewer).timestamp()) - 1, "published_before": int(midnight(last, viewer, 1).timestamp())}
    found = {t.key: t for t in articles(viewer, limit=STARRED, starred="true", **days) + articles(viewer, limit=NEWEST, **days)}
    return within(first, last, found.values())


def stopped():
    """[(when, its id, the feed, why)] of the feeds that stopped working, told
    at the failure that counts as that: Miniflux's first, and the third when
    adlerOS fetches. One that has failed longer isn't here, since nobody keeps
    when that began."""
    feeds = asked("/feeds") or []
    if not news_alone():
        return list(good(lambda f: f.get("parsing_error_count") == 1 and (seconds(f["checked_at"]), str(int(seconds(f["checked_at"]))), feed(f), f.get("parsing_error_message")), feeds))
    # A feed's next turn is set when it fails, and the last time it answered with something stays as it is meanwhile.
    rows = {r["id"]: r for r in news_local.sql("SELECT id, due, error, (SELECT max(seen) FROM entry WHERE feed = feed.id) seen FROM feed WHERE errors = ?", news_local.TROUBLE)}
    wait = min(news_local.LONGEST, news_local.EVERY * 2 ** news_local.TROUBLE)
    return list(good(lambda f: f["id"] in rows and (rows[f["id"]]["due"] - wait, str(int(rows[f["id"]]["seen"] or 0)), feed(f), rows[f["id"]]["error"]), feeds))


def came(since):
    """[(when, its feed's number, the article)] of what may be new since then.
    adlerOS's own fetching doesn't keep when an article came, so there it's when
    it was published."""
    out, alone = [], news_alone()
    for page in range(PAGES):
        got = (asked("/entries", direction="desc", limit=100, offset=page * 100, **({"order": "published_at", "published_after": since - 1} if alone else {"order": "id", "changed_after": since - 1})) or {}).get("entries") or []
        rows = list(good(lambda e: (seconds(e["published_at"] if alone else e["created_at"]), e["feed_id"], e), (e for e in got if e.get("status") != "removed")))
        out += [r for r in rows if r[0] - seconds(r[2]["published_at"]) < FRESH]
        if len(got) < 100 or rows and rows[-1][0] < since:
            break
    return out


def lately(since, viewer):
    """A feed that stopped working, and an hour's new articles of a feed as one.
    Without Miniflux those are told an hour later: a feed is asked every half
    hour, and what it has by then counts."""
    settle = HOUR if news_alone() else 0
    feeds = {t.key: t for t in good(feed, asked("/feeds") or [])}
    now = time.time()
    found = [Happened(f"news-stopped-{t.key}-{which}", "stopped", at, t, f"{t.title} stopped working: {line(why)}") for at, which, t, why in stopped() if since < at <= now]
    for name, at, new in batches(came(reach(since, settle)), since, settle):
        t = feeds.get(str(new[0]["feed_id"]))
        if t:
            found.append(Happened(f"news-new-{name}", "new", at, t, f"{t.title}: {line(new[0].get('title')) or 'a new article'}" if len(new) == 1 else f"{len(new)} new articles in {t.title}"))
    return sorted(found, key=lambda h: h.at)


register(App("news", ("article", "feed"), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"new": "New articles in a feed, an hour's at a time", "stopped": "A feed stopped working"}))
