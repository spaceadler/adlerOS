"""Dawarich, which takes in the points your phone sends: its address, its API
key (pasted once, kept here, never sent to the page) and where you were last
seen. What adlerOS makes of the points is features/places.py."""
import json
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA, HOMELAB_MODE
from core.settings import install_setting
from core.util import write_private
from features.apps import installed_apps

KEY_FILE = DATA / "dawarich.json"


def dawarich():
    """(url or None, key or None)."""
    url = install_setting("DAWARICH_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if "dawarich" in (a["id"], a.get("known"))), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    try:
        key = json.loads(KEY_FILE.read_text()).get("key")
    except (OSError, ValueError, AttributeError):
        key = None
    return url, key or install_setting("DAWARICH_API_KEY") or None


def dawarich_json(path, query=None, key=None):
    url, kept = dawarich()
    key = key or kept
    if not url or not key:
        raise LookupError("Dawarich isn't connected")
    request = urllib.request.Request(f"{url}/api/v1/{path}?{urllib.parse.urlencode(query or {})}", headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as r:
        return json.loads(r.read())


def dawarich_status():
    url, key = dawarich()
    out = {"url": url, "configured": bool(url and key), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nokey" if url else "noapp"}
    try:
        dawarich_json("points", {"per_page": 1, "order": "desc"})
        return {**out, "ok": True}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except (OSError, ValueError):
        return {**out, "error": "unreachable"}


def dawarich_connect(key):
    """Keeps a key that works; an empty one disconnects."""
    if not key:
        KEY_FILE.unlink(missing_ok=True)
        return dawarich_status()
    if not key.isascii() or not key.isprintable() or len(key) > 300:
        raise ValueError("That doesn't look like an API key.")
    dawarich_json("points", {"per_page": 1, "order": "desc"}, key=key)
    write_private(KEY_FILE, json.dumps({"key": key}))
    return dawarich_status()


def last_seen():
    """(latitude, longitude, when) of the newest point, or None."""
    got = dawarich_json("points", {"per_page": 1, "order": "desc"})
    if not isinstance(got, list) or not got:
        return None
    p = got[0]
    return float(p["latitude"]), float(p["longitude"]), float(p.get("timestamp") or 0)
