"""Gallery: what it asks Immich, passed on (the key stays here): the
timeline, albums, people, places, memories, one photo's details, faces and
albums, its thumbnail, video and original, an album as a zip, search; and
a photo's menu (favorite, archive, Trash, albums). Without Immich, the
photos in your storage."""
import json
import re
import time
import urllib.error
import urllib.parse

from web.router import get, post
from web.upstream import Upstream, asks, attachment, content_type

from features.files import locate
from features.gallery import (UUID_RE, gallery_asset_lite, gallery_query, gallery_status, immich_json,
                              immich_open)
from features.local_media import GALLERY_SHOWN, exif_thumbnail, gallery_local, media_root

IMMICH = Upstream("Immich", "immich", "Gallery isn't set up", status=lambda: gallery_status())
FILTERS = ("albumId", "personId", "isFavorite", "order", "visibility")


def stream(req, path, query, kinds, cache=0, download=False):
    """A picture or a video from Immich, as it sends it (Range too: seeking)."""
    try:
        r = immich_open(path, query, headers={"Range": req.headers["Range"]} if req.headers.get("Range") else None, timeout=60)
    except LookupError:
        return req.send(409, b"Gallery isn't set up")
    except urllib.error.HTTPError as e:
        return req.send(e.code if e.code in (404, 416) else 502, b"")
    except OSError:
        return req.send(502, b"can't reach Immich")
    with r:
        ctype = content_type(r)
        if kinds and not ctype.startswith(kinds):
            return req.send(502, b"not a picture or a video")
        req.pass_on(r, "application/octet-stream" if download else ctype, status=r.status,
                    copy=("Content-Length", "Content-Range", "Accept-Ranges"),
                    disposition=attachment(r) if download else "inline",
                    cache=f"private, max-age={cache}" if cache else "private, no-cache")


def asset(req):
    """The id after the address (an Immich UUID), else None (and a 404 sent)."""
    if UUID_RE.match(req.rest):
        return req.rest
    req.send_json(404, {"error": "not found"})
    return None


@get("/api/gallery/status")
@asks(IMMICH)
def status(req):
    return req.send_json(200, gallery_status())


@get("/api/gallery/buckets")
@asks(IMMICH)
def buckets(req):
    return req.send_json(200, immich_json("timeline/buckets", gallery_query(req.query, FILTERS)))


@get("/api/gallery/bucket")
@asks(IMMICH)
def bucket(req):
    q = gallery_query(req.query, (*FILTERS, "timeBucket"))
    if "timeBucket" not in q:
        raise ValueError("timeBucket: a date")
    return req.send_json(200, immich_json("timeline/bucket", q))


@get("/api/gallery/albums")
@asks(IMMICH)
def albums(req):
    return req.send_json(200, immich_json("albums"))


@get("/api/gallery/people")
@asks(IMMICH)
def people(req):
    found = []
    for page in range(1, 21):
        got = immich_json("people", {"withHidden": "false", "page": page, "size": 500})
        found += got.get("people") or []
        if not got.get("hasNextPage"):
            break
    return req.send_json(200, {"people": found})


@get("/api/gallery/memories")
@asks(IMMICH)
def memories(req):
    # Today's (On this day), not every one there's been. A date:
    # Immich 3 refuses a time with it (400), older ones read either.
    try:
        return req.send_json(200, immich_json("memories", {"for": time.strftime("%Y-%m-%d")}))
    except urllib.error.HTTPError as e:
        if e.code == 403:
            return req.send_json(200, [])  # the key may not read them: none
        raise


@get("/api/gallery/markers")
@asks(IMMICH)
def markers(req):
    return req.send_json(200, [{k: m.get(k) for k in ("id", "lat", "lon", "city", "state", "country")}
                               for m in immich_json("map/markers")])


@get("/api/gallery/cities")
@asks(IMMICH)
def cities(req):
    return req.send_json(200, [{"id": a["id"], "city": (a.get("exifInfo") or {}).get("city"), "state": (a.get("exifInfo") or {}).get("state"),
                                "country": (a.get("exifInfo") or {}).get("country")} for a in immich_json("search/cities")])


@get("/api/gallery/local")
@asks(IMMICH)
def local(req):
    """Without Immich: the photos in your storage."""
    return req.send_gzipped(json.dumps(gallery_local(), separators=(",", ":")).encode())


@get("/api/gallery/local-thumb")
@asks(IMMICH)
def local_thumb(req):
    """A photo small: its EXIF thumbnail, else (a picture a browser draws) itself."""
    virtual, top = media_root("GALLERY_DIR", "Gallery")
    place, real = locate(req.arg("path"))
    if not top or not real or not real.is_file() or not real.is_relative_to(top.resolve()) or real.suffix.lower() not in GALLERY_SHOWN:
        return req.send(404, b"no picture")
    thumb = exif_thumbnail(real) if real.suffix.lower() in (".jpg", ".jpeg") else None
    if thumb:
        return req.send(200, thumb, "image/jpeg", [("Cache-Control", "private, max-age=86400")], csp="default-src 'none'; sandbox")
    return req.send_file_stream(real, inline=True)


@get("/api/gallery/faces/")
@asks(IMMICH)
def faces(req):
    aid = asset(req)
    if aid:
        return req.send_json(200, [{"box": [f.get("boundingBoxX1"), f.get("boundingBoxY1"), f.get("boundingBoxX2"), f.get("boundingBoxY2")],
                                    "size": [f.get("imageWidth"), f.get("imageHeight")],
                                    "person": {k: (f.get("person") or {}).get(k) for k in ("id", "name")} if f.get("person") else None}
                                   for f in immich_json("faces", {"id": aid})])


@get("/api/gallery/album-zip-info/")
@asks(IMMICH)
def album_zip_info(req):
    aid = asset(req)
    if aid:
        info = immich_json("download/info", body={"albumId": aid}, method="POST")
        return req.send_json(200, {"totalSize": info.get("totalSize"), "parts": [a.get("size") for a in info.get("archives") or []]})


@get("/api/gallery/album-zip/")
@asks(IMMICH)
def album_zip(req):
    """An album's photos as a zip (a part of it, when Immich splits a big one)."""
    aid = asset(req)
    if not aid:
        return None
    part = req.arg("part", "0")
    if not part.isdigit():
        return req.send_json(400, {"error": "part: a number"})
    info = immich_json("download/info", body={"albumId": aid}, method="POST")
    archives = info.get("archives") or []
    if int(part) >= len(archives):
        return req.send_json(404, {"error": "no such part"})
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", immich_json(f"albums/{aid}", {"withoutAssets": "true"}).get("albumName") or "Album")[:120]
    filename = f"{name}{f' ({int(part) + 1} of {len(archives)})' if len(archives) > 1 else ''}.zip"
    with immich_open("download/archive", body={"assetIds": archives[int(part)]["assetIds"]}, method="POST", timeout=120) as r:
        req.pass_on(r, "application/zip", disposition=f"attachment; filename*=UTF-8''{urllib.parse.quote(filename)}",
                    cache="private, no-store")


@get("/api/gallery/asset/")
@asks(IMMICH)
def asset_info(req):
    aid = asset(req)
    if aid:
        return req.send_json(200, immich_json(f"assets/{aid}"))


@get("/api/gallery/albums-of/")
@asks(IMMICH)
def albums_of(req):
    aid = asset(req)
    if aid:
        return req.send_json(200, immich_json("albums", {"assetId": aid}))


@get("/api/gallery/album/")
@asks(IMMICH)
def album(req):
    aid = asset(req)
    if aid:
        return req.send_json(200, immich_json(f"albums/{aid}", {"withoutAssets": "true"}))


@get("/api/gallery/person/")
@asks(IMMICH)
def person(req):
    aid = asset(req)
    if aid:
        return req.send_json(200, immich_json(f"people/{aid}"))


@get("/api/gallery/thumb/")
@asks(IMMICH)
def thumb(req):
    aid = asset(req)
    if aid:
        size = gallery_query(req.query, ("size",)).get("size", "thumbnail")
        return stream(req, f"assets/{aid}/thumbnail", {"size": size}, ("image/",), cache=86400)


@get("/api/gallery/face/")
@asks(IMMICH)
def face(req):
    aid = asset(req)
    if aid:
        return stream(req, f"people/{aid}/thumbnail", None, ("image/",), cache=86400)


@get("/api/gallery/video/")
@asks(IMMICH)
def video(req):
    aid = asset(req)
    if aid:
        return stream(req, f"assets/{aid}/video/playback", None, ("video/",))


@get("/api/gallery/original/")
@asks(IMMICH)
def original(req):
    aid = asset(req)
    if aid:
        return stream(req, f"assets/{aid}/original", None, None, download=True)


@post("/api/gallery/search")
@asks(IMMICH, status=None, passed_on=(400, 401, 403), bad=())
def search(req):
    """{query, page}: Immich's smart search; {city, country, page}: a place's photos, newest first."""
    body = req.body
    query, city = body.get("query"), body.get("city")
    page = body.get("page") or 1
    if not isinstance(page, int) or not 0 < page < 1000 or not any(isinstance(x, str) and x.strip() and len(x) <= 500 for x in (query, city)) \
            or not all(x is None or isinstance(x, str) and len(x) <= 500 for x in (query, city, body.get("country"))):
        return req.send_json(400, {"error": "expected {query, page} or {city, country, page}"})
    if city:
        found = immich_json("search/metadata", body={"city": city, **({"country": body["country"]} if body.get("country") else {}),
                                                     "page": page, "size": 100, "withExif": True, "order": "desc"}, method="POST")
    else:
        found = immich_json("search/smart", body={"query": query.strip(), "page": page, "size": 100, "withExif": True}, method="POST")
    assets = found.get("assets") or {}
    return req.send_json(200, {"items": [gallery_asset_lite(a) for a in assets.get("items") or []], "nextPage": assets.get("nextPage")})


@post("/api/gallery/change", body=16 * 1024)
def change(req):
    """A photo's menu (or several): favorite or not, archive or not, to the
    Trash, into an album, into a new one. Each through Immich's own API,
    with ids checked; Immich's Trash keeps them 30 days."""
    body = req.body
    ids = body.get("ids")
    action = body.get("action")
    if not isinstance(ids, list) or not 0 < len(ids) <= 200 or not all(isinstance(i, str) and UUID_RE.match(i) for i in ids):
        return req.send_json(400, {"error": "ids: up to 200 Immich ids"})
    need = {"favorite": "asset.update", "archive": "asset.update", "trash": "asset.delete",
            "album-add": "albumAsset.create", "album-new": "album.create"}.get(action)
    if not need:
        return req.send_json(400, {"error": "action: favorite, archive, trash, album-add or album-new"})
    try:
        if action in ("favorite", "archive"):
            on = body.get("on")
            if not isinstance(on, bool):
                return req.send_json(400, {"error": "on: true or false"})
            change = {"isFavorite": on} if action == "favorite" else {"visibility": "archive" if on else "timeline"}
            with immich_open("assets", body={"ids": ids, **change}, method="PUT"):
                pass
        elif action == "trash":
            with immich_open("assets", body={"ids": ids, "force": False}, method="DELETE"):
                pass
        elif action == "album-add":
            album = body.get("albumId")
            if not isinstance(album, str) or not UUID_RE.match(album):
                return req.send_json(400, {"error": "albumId: an album's id"})
            got = immich_json(f"albums/{album}/assets", body={"ids": ids}, method="PUT")
            added = sum(1 for r in got if r.get("success")) if isinstance(got, list) else len(ids)
            return req.send_json(200, {"ok": True, "added": added})
        else:
            name = body.get("albumName")
            if not isinstance(name, str) or not name.strip() or len(name) > 200:
                return req.send_json(400, {"error": "albumName: up to 200 characters"})
            got = immich_json("albums", body={"albumName": name.strip(), "assetIds": ids}, method="POST")
            return req.send_json(200, {"ok": True, "album": {"id": got.get("id"), "albumName": got.get("albumName")}})
    except LookupError:
        return req.send_json(409, {"error": "Gallery isn't connected to Immich"})
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return req.send_json(403, {"error": f"Gallery's Immich key may not do that: it needs {need}", "need": need})
        return req.send_json(502, {"error": f"Immich said {e.code}"})
    except (OSError, ValueError) as e:
        return req.send_json(502, {"error": f"can't reach Immich ({e})"})
    return req.send_json(200, {"ok": True})
