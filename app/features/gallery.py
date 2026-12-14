"""Gallery with Immich: what's asked of its API with the key (which stays
here), and the bits of a photo the page needs."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from core.config import HOMELAB_MODE
from core.settings import install_setting
from features.apps import installed_apps



# Gallery: your photos as Immich has them (the timeline, albums, people,
# places, the map, favorites, memories), through Immich's API with
# IMMICH_API_KEY; one that may only read is enough (asset.read, asset.view,
# asset.download, album.read, person.read, memory.read for On this day,
# face.read for who's where in a photo, map.read for the map). The page never
# sees the key, nor Immich's address: adlerOS asks, and passes on what
# Immich says, pictures and videos too. Immich is at IMMICH_URL, else at
# this machine's Tailscale address (TS_IP, ADLEROS_HOST) and its port.
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
GALLERY_PERMISSIONS = ("asset.read", "asset.view", "asset.download", "album.read", "person.read", "memory.read", "face.read", "map.read")
# What a photo's menu changes needs as well (favorite, archive, trash, add to
# an album, a new album). Without them Gallery reads, and the menu says why.
GALLERY_CHANGE = ("asset.update", "asset.delete", "albumAsset.create", "album.create")


def immich():
    """(url, key), or (url or None, None) when there's no key."""
    url = install_setting("IMMICH_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "immich"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    return url, install_setting("IMMICH_API_KEY") or None


def immich_open(path, query=None, body=None, method="GET", headers=None, timeout=20):
    url, key = immich()
    if not url or not key:
        raise LookupError("not set up")
    full = f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(full, data=data, method=method, headers={
        "x-api-key": key, "Accept": "application/json", **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
    return urllib.request.urlopen(request, timeout=timeout)


def immich_json(path, query=None, body=None, method="GET"):
    with immich_open(path, query, body, method) as r:
        return json.loads(r.read())


def gallery_query(query, keys):
    """Only these of the page's query, each as Immich wants it."""
    out = {}
    for k in keys:
        v = query.get(k, [None])[0]
        if v is None or v == "":
            continue
        if k in ("albumId", "personId", "id") and not UUID_RE.match(v):
            raise ValueError(f"{k}: not an id")
        if k in ("isFavorite", "withHidden") and v not in ("true", "false"):
            raise ValueError(f"{k}: true or false")
        if k == "order" and v not in ("asc", "desc"):
            raise ValueError("order: asc or desc")
        if k == "visibility" and v not in ("timeline", "archive"):
            raise ValueError("visibility: timeline or archive")
        if k == "timeBucket" and not re.match(r"^\d{4}-\d{2}-\d{2}[T0-9:.Z+-]*$", v):
            raise ValueError("timeBucket: a date")
        if k == "size" and v not in ("thumbnail", "preview", "fullsize"):
            raise ValueError("size: thumbnail, preview or fullsize")
        out[k] = v
    return out


def gallery_status():
    """Whether Gallery can see your photos, and if not, why."""
    url, key = immich()
    out = {"url": url, "configured": bool(url and key), "permissions": list(GALLERY_PERMISSIONS),
           # The map's tiles come from CARTO, which wants a key (free, from
           # carto.com/basemaps/apikey); without one they're a watermark.
           "mapKey": install_setting("CARTO_API_KEY")}
    if not url:
        return {**out, "error": "noimmich"}
    if not key:
        return {**out, "error": "nokey"}
    try:
        with urllib.request.urlopen(f"{url}/api/server/version", timeout=6) as r:
            v = json.loads(r.read())
        out["version"] = f"{v.get('major')}.{v.get('minor')}.{v.get('patch')}"
        me = immich_json("api-keys/me")
        has = set(me.get("permissions") or [])
        out["missing"] = [] if "all" in has else [p for p in GALLERY_PERMISSIONS if p not in has]
        out["changeMissing"] = [] if "all" in has else [p for p in GALLERY_CHANGE if p not in has]
        out["ok"] = True
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"immich {e.code}"
    except (OSError, ValueError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def gallery_asset_lite(a):
    """A search hit as the timeline has them (what a grid needs)."""
    exif = a.get("exifInfo") or {}
    w, h = a.get("width") or exif.get("exifImageWidth"), a.get("height") or exif.get("exifImageHeight")
    if exif.get("orientation") in ("5", "6", "7", "8") and w and h:
        w, h = h, w
    return {"id": a["id"], "isImage": a.get("type") == "IMAGE", "ratio": (w / h) if w and h else 1,
            "isFavorite": bool(a.get("isFavorite")), "fileCreatedAt": a.get("fileCreatedAt"),
            "localDateTime": a.get("localDateTime"), "duration": a.get("duration"),
            "livePhotoVideoId": a.get("livePhotoVideoId")}
