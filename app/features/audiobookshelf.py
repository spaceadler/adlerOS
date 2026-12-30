"""Podcasts and audiobooks from Audiobookshelf: its key, the library, a
show or a book, a play session and where you are, search, subscribing
and downloading episodes."""
import hashlib
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from html import unescape as html_unescape

from core.config import DATA, HOMELAB_MODE, SESSION_SECRET
from core.settings import install_setting
from features.apps import installed_apps



# Podcasts: your audiobooks and podcasts as Audiobookshelf has them (where
# you got to in each, subscriptions that fetch new episodes), through its
# API with an API key (Audiobookshelf: Settings, API Keys), pasted into
# Podcasts once and kept here (data/podcasts-abs.json, only adlerOS reads
# it), or ABS_TOKEN in the settings file. The page never sees the key, nor
# Audiobookshelf's address: adlerOS asks, and passes on what it says, the
# sound too. Audiobookshelf is at ABS_URL, else this machine's Tailscale
# address and its port. Without it (or while it doesn't answer): the folders
# themselves, Media/Audiobooks (AUDIOBOOKS_DIR) a book a folder, its files
# the chapters, and Media/Podcasts (PODCASTS_DIR) a podcast a folder, its
# files the episodes (a folder of episodes tagged Podcast is one wherever
# it is); where you got to kept here (data/podcasts-progress.json).
PODS_KEY_FILE = DATA / "podcasts-abs.json"
PODS_PROGRESS = DATA / "podcasts-progress.json"
PODS_SUFFIXES = {".mp3", ".m4a", ".m4b", ".ogg", ".oga", ".opus", ".flac", ".wav"}
PODS_FRESH = 60  # seconds a look round the folders is good for
PODS_MIME = ["audio/mpeg", "audio/mp4", "audio/x-m4a", "audio/aac", "audio/ogg", "audio/opus", "audio/flac", "audio/wav", "audio/webm"]
# The only Audiobookshelf addresses the page's player may have adlerOS fetch.
ABS_FILE_RE = re.compile(r"^/(?:api/items/[0-9a-f-]{36}/file/\d+|s/item/[0-9a-f-]{36}/[^?#\\]{1,600})$")
ABS_ID_RE = re.compile(r"^[0-9a-f-]{36}$")
ABS_EP_RE = re.compile(r"^[0-9a-zA-Z_-]{1,64}$")
_pods = {"items": None, "files": {}, "at": 0, "tags": {}}
_pods_lock = threading.Lock()
_pods_progress_lock = threading.Lock()


def abs_conn():
    """(url, key), or (url or None, None) when there's no key."""
    try:
        saved = json.loads(PODS_KEY_FILE.read_text())
    except (OSError, ValueError):
        saved = {}
    url = install_setting("ABS_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "audiobookshelf" or a.get("known") == "audiobookshelf"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    return url, (saved.get("token") if isinstance(saved, dict) else None) or install_setting("ABS_TOKEN") or None


def abs_open(path, query=None, body=None, method="GET", headers=None, timeout=20, token=None):
    url, key = abs_conn()
    key = token or key
    if not url or not key:
        raise LookupError("not set up")
    full = f"{url}{path if path.startswith('/') else '/api/' + path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(full, data=data, method=method, headers={
        "Authorization": f"Bearer {key}", "Accept": "application/json", **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
    return urllib.request.urlopen(request, timeout=timeout)


def abs_json(path, query=None, body=None, method="GET", timeout=20, token=None):
    with abs_open(path, query, body, method, timeout=timeout, token=token) as r:
        raw = r.read()
    try:
        return json.loads(raw) if raw else {}
    except ValueError:
        return {"text": raw.decode("utf-8", "replace")[:300]}


def abs_error(e):
    """What Audiobookshelf said, for the page (never its address)."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            text = e.read().decode("utf-8", "replace").strip()[:200]
        except OSError:
            text = ""
        if e.code in (401, 403):
            return "Audiobookshelf refused: the key can't do that" + (f" ({text})" if text and text not in ("Unauthorized", "Forbidden") else "")
        return f"Audiobookshelf said {e.code}" + (f": {text}" if text else "")
    if isinstance(e, LookupError):
        return "Audiobookshelf isn't connected"
    return "Audiobookshelf didn't answer"


def pods_text(html):
    """An HTML description (a feed's, Audiobookshelf's) as plain text, its
    paragraphs kept."""
    if not html:
        return ""
    text = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h\d)\s*/?>", "\n", str(html))
    text = re.sub(r"(?i)<\s*li[^>]*>", "• ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html_unescape(text)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()[:6000]


def abs_progress_map(me):
    out = {}
    for p in me.get("mediaProgress") or []:
        key = f"{p.get('libraryItemId')}|{p.get('episodeId') or ''}"
        out[key] = {"t": p.get("currentTime") or 0, "d": p.get("duration") or 0, "done": bool(p.get("isFinished")),
                    "at": (p.get("lastUpdate") or 0) / 1000, "hide": bool(p.get("hideFromContinueListening")), "pid": p.get("id")}
    return out


def abs_episode(e, item_id=None, show=None):
    audio = e.get("audioFile") or {}
    published = e.get("publishedAt") or 0
    return {"id": item_id or e.get("libraryItemId"), "ep": e.get("id"), "title": e.get("title") or "",
            "date": published / 1000 if published else None, "duration": e.get("duration") or audio.get("duration") or 0,
            "show": show or ((e.get("podcast") or {}).get("metadata") or {}).get("title") or "",
            "season": e.get("season") or "", "number": e.get("episode") or ""}


def abs_library():
    libs = abs_json("libraries").get("libraries") or []
    items, episodes, libraries = [], [], []
    for lib in libs:
        kind = "podcast" if lib.get("mediaType") == "podcast" else "book"
        libraries.append({"id": lib["id"], "name": lib.get("name") or "", "kind": kind})
        got = abs_json(f"libraries/{lib['id']}/items", {"limit": 0, "minified": 1, "sort": "addedAt", "desc": 1}, timeout=40)
        for it in got.get("results") or []:
            media = it.get("media") or {}
            md = media.get("metadata") or {}
            if kind == "book" and not (media.get("duration") or media.get("numTracks") or media.get("numAudioFiles")):
                continue  # only an ebook: that's in Books
            items.append({"id": it["id"], "kind": kind, "title": md.get("title") or "", "author": md.get("authorName") or md.get("author") or "",
                          "duration": media.get("duration") or 0, "cover": bool(media.get("coverPath")), "added": (it.get("addedAt") or 0) / 1000,
                          "count": media.get("numEpisodes") or media.get("numChapters") or media.get("numTracks") or 0, "library": lib["id"]})
        if kind == "podcast":
            try:
                recent = abs_json(f"libraries/{lib['id']}/recent-episodes", {"limit": 40, "page": 0})
                episodes += [abs_episode(e) for e in recent.get("episodes") or []]
            except (urllib.error.HTTPError, OSError, ValueError):
                pass
    me = abs_json("me")
    return {"items": items, "episodes": episodes, "progress": abs_progress_map(me), "libraries": libraries}


def abs_item(item_id):
    it = abs_json(f"items/{item_id}", {"expanded": 1, "include": "progress"})
    media = it.get("media") or {}
    md = media.get("metadata") or {}
    kind = "podcast" if it.get("mediaType") == "podcast" else "book"
    out = {"id": it["id"], "kind": kind, "title": md.get("title") or "", "cover": bool(media.get("coverPath")),
           "author": md.get("authorName") or ", ".join(a.get("name", "") for a in md.get("authors") or []) or md.get("author") or "",
           "narrator": md.get("narratorName") or ", ".join(md.get("narrators") or []), "description": pods_text(md.get("description")),
           "duration": media.get("duration") or 0, "year": md.get("publishedYear") or (md.get("releaseDate") or "")[:4],
           "genres": md.get("genres") or [], "added": (it.get("addedAt") or 0) / 1000}
    if kind == "book":
        chapters = media.get("chapters") or []
        if chapters:
            out["chapters"] = [{"title": c.get("title") or f"Chapter {i + 1}", "start": c.get("start") or 0, "end": c.get("end") or 0} for i, c in enumerate(chapters)]
        else:
            out["chapters"] = [{"title": t.get("title") or (t.get("metadata") or {}).get("filename") or f"Part {i + 1}", "start": t.get("startOffset") or 0,
                                "end": (t.get("startOffset") or 0) + (t.get("duration") or 0)} for i, t in enumerate(media.get("tracks") or [])]
    else:
        out["feed"] = bool(md.get("feedUrl"))
        out["autoDownload"] = bool(media.get("autoDownloadEpisodes"))
        eps = []
        for e in media.get("episodes") or []:
            x = abs_episode(e, it["id"], md.get("title"))
            x["description"] = pods_text(e.get("description"))[:1500]
            eps.append(x)
        out["episodes"] = sorted(eps, key=lambda e: e["date"] or 0, reverse=True)
    return out


def abs_play(item_id, ep):
    body = {"deviceInfo": {"clientName": "adlerOS", "clientVersion": "1", "deviceId": "adleros-" + hashlib.sha1(SESSION_SECRET).hexdigest()[:12]},
            "forceDirectPlay": True, "forceTranscode": False, "supportedMimeTypes": PODS_MIME, "mediaPlayer": "html5"}
    s = abs_json(f"items/{item_id}/play" + (f"/{ep}" if ep else ""), body=body, method="POST", timeout=30)
    tracks = []
    for t in sorted(s.get("audioTracks") or [], key=lambda t: t.get("index") or 0):
        url = urllib.parse.urlsplit(t.get("contentUrl") or "").path
        if not ABS_FILE_RE.match(url):
            raise ValueError("Audiobookshelf wants this one converted first (it can't be played as it is)")
        tracks.append({"url": "/api/podcasts/abs?path=" + urllib.parse.quote(url, safe=""), "start": t.get("startOffset") or 0,
                       "duration": t.get("duration") or 0, "title": t.get("title") or ""})
    chapters = [{"title": c.get("title") or f"Chapter {i + 1}", "start": c.get("start") or 0, "end": c.get("end") or 0} for i, c in enumerate(s.get("chapters") or [])]
    return {"session": s.get("id"), "tracks": tracks, "chapters": chapters, "duration": s.get("duration") or sum(t["duration"] for t in tracks),
            "current": s.get("currentTime") or 0}


def abs_sync(item_id, ep, session, t, d, listened, close=False):
    body = {"currentTime": t, "timeListened": max(0, min(listened, 3600)), "duration": d}
    if session and re.fullmatch(r"[0-9a-f-]{36}", session):
        try:
            abs_json(f"session/{session}/{'close' if close else 'sync'}", body=body, method="POST")
            return
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    # The session's gone (Audiobookshelf restarted): where you are, straight in.
    abs_json(f"me/progress/{item_id}" + (f"/{ep}" if ep else ""), body={"currentTime": t, "duration": d, "progress": (t / d) if d else 0}, method="PATCH")


def abs_podcast_library(want=None):
    libs = [x for x in abs_json("libraries").get("libraries") or [] if x.get("mediaType") == "podcast"]
    lib = next((x for x in libs if x["id"] == want), libs[0] if libs else None)
    if not lib or not lib.get("folders"):
        raise ValueError("Audiobookshelf has no podcast library yet: make one (Settings, Libraries, a Podcast library on /podcasts), then subscribe.")
    return lib


def abs_subscribe(feed_url, library=None):
    lib = abs_podcast_library(library)
    feed = abs_json("podcasts/feed", body={"rssFeed": feed_url}, method="POST", timeout=40).get("podcast") or {}
    md = feed.get("metadata") or {}
    title = (md.get("title") or "").strip()
    if not title:
        raise ValueError("That feed has no title: is it a podcast's?")
    folder = lib["folders"][0]
    name = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", title)).strip(" .") or "Podcast"
    # As Audiobookshelf's own page makes it from the feed.
    meta = {"title": title, "author": md.get("author") or "", "description": md.get("description") or "", "releaseDate": md.get("pubDate") or "",
            "genres": [g for g in md.get("categories") or [] if isinstance(g, str) and g], "feedUrl": feed_url, "imageUrl": md.get("image") or "",
            "itunesPageUrl": md.get("link") or "", "language": md.get("language") or "", "type": md.get("type") or "episodic",
            "explicit": str(md.get("explicit") or "").lower() in ("yes", "true", "explicit")}
    payload = {"path": f"{folder['fullPath'].rstrip('/')}/{name}", "folderId": folder["id"], "libraryId": lib["id"],
               "media": {"metadata": {k: v for k, v in meta.items() if v not in (None, "")}, "autoDownloadEpisodes": True}}
    made = abs_json("podcasts", body=payload, method="POST", timeout=60)
    # The newest, to listen to now; the rest as they come out.
    newest = (feed.get("episodes") or [])[:1]
    if newest and made.get("id"):
        try:
            abs_json(f"podcasts/{made['id']}/download-episodes", body=newest, method="POST", timeout=60)
        except (urllib.error.HTTPError, OSError, ValueError):
            pass
    return {"id": made.get("id"), "title": title}


def abs_feed_episodes(item_id):
    """The podcast's feed, with which of its episodes are here already."""
    it = abs_json(f"items/{item_id}", {"expanded": 1})
    media = it.get("media") or {}
    feed_url = (media.get("metadata") or {}).get("feedUrl")
    if not feed_url:
        raise ValueError("This podcast has no feed to look in")
    feed = abs_json("podcasts/feed", body={"rssFeed": feed_url}, method="POST", timeout=40).get("podcast") or {}
    have = {((e.get("enclosure") or {}).get("url") or "") for e in media.get("episodes") or []}
    have |= {e.get("guid") for e in media.get("episodes") or [] if e.get("guid")}
    out = []
    for e in feed.get("episodes") or []:
        url = (e.get("enclosure") or {}).get("url") or ""
        published = e.get("publishedAt") or 0
        out.append({"url": url, "title": e.get("title") or "", "date": published / 1000 if published else None,
                    "duration": e.get("durationSeconds") or 0, "have": url in have or (e.get("guid") in have if e.get("guid") else False)})
    return feed, out


def abs_download(item_id, urls):
    feed, _ = abs_feed_episodes(item_id)
    wanted = set(urls)
    eps = [e for e in feed.get("episodes") or [] if (e.get("enclosure") or {}).get("url") in wanted]
    if not eps:
        raise ValueError("None of those are in the feed now")
    abs_json(f"podcasts/{item_id}/download-episodes", body=eps, method="POST", timeout=60)
    return len(eps)
