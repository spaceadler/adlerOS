"""Image updates, from Cup if it's installed: which apps have a newer image."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from core.settings import local_address
from features.apps import installed_apps



_cup = {"at": -1e9, "images": None}
CUP_TTL = 600


def normalize_image(ref):
    """One spelling per image: docker.io/library/redis -> redis:latest."""
    ref = ref.strip()
    for prefix in ("docker.io/library/", "docker.io/", "index.docker.io/library/", "index.docker.io/"):
        if ref.startswith(prefix):
            ref = ref[len(prefix):]
            break
    ref = ref.removeprefix("library/")
    name = ref.split("@", 1)[0]
    if "@" not in ref and ":" not in name.rsplit("/", 1)[-1]:
        ref += ":latest"
    return ref


def image_updates():
    """The images Cup says have a newer version, cached for CUP_TTL seconds;
    None when Cup isn't installed or doesn't answer. Cup's API has moved
    between versions, so v3, v2 and the old /json are all understood."""
    cup = next((a for a in installed_apps() if a["id"] == "cup"), None)
    if not cup:
        return None
    now = time.monotonic()
    if now - _cup["at"] < CUP_TTL:
        return _cup["images"]
    found = None
    for path in ("/api/v3/json", "/api/v2/json", "/json"):
        try:
            with urllib.request.urlopen(f"http://{local_address()}:{cup['port']}{path}", timeout=4) as r:
                data = json.loads(r.read(5_000_000))
        except (OSError, ValueError):
            continue
        images = data.get("images") if isinstance(data, dict) else None
        if isinstance(images, list):
            found = {normalize_image(i["reference"]) for i in images
                     if isinstance(i, dict) and isinstance(i.get("reference"), str)
                     and isinstance(i.get("result"), dict) and i["result"].get("has_update") is True}
        elif isinstance(images, dict):
            found = {normalize_image(ref) for ref, has_update in images.items() if has_update is True}
        else:
            continue
        break
    _cup.update(at=now, images=sorted(found) if found is not None else None)
    return _cup["images"]
