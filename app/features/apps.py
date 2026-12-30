"""Your apps: those the helper found or installed (registry/), the
homelab's catalog and the store's, each with its address and icon; and
those you could add."""
import json
import re

from core.config import BUILT_ON, CATALOG, COLLECTION_ORDER, HOMELAB_ENV, HOMELAB_MODE, REGISTRY, STORE
from core.util import read_env_file



def read_catalog():
    apps = []
    try:
        lines = CATALOG.read_text().splitlines()
    except OSError:
        return apps
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) != 7:
            continue
        genre, app, sub, port, icon, name, about = fields
        apps.append({"id": app, "genre": genre, "sub": sub, "port": int(port),
                     "icon": icon, "name": name, "about": about})
    return apps


def built_on():
    """Which app of adlerOS's shows what's in which of yours (catalog/built-on.tsv):
    {"music": [{"id": "navidrome", "name": "Navidrome", "address": "NAVIDROME_URL",
    "takes": "login"}]}, the main one first."""
    pairs = {}
    try:
        lines = BUILT_ON.read_text().splitlines()
    except OSError:
        return pairs
    for line in lines:
        fields = line.split("\t")
        if len(fields) in (5, 6) and not line.startswith("#"):
            pairs.setdefault(fields[0], []).append(dict(zip(("id", "name", "address", "takes", "tier"), fields[1:])))
    return pairs


def service_app(*ids):
    """The app of yours that is this service (immich), whatever it was called
    when it was imported: by its id, or by the known app it was found to be."""
    return next((a for a in installed_apps() if a["id"] in ids or a.get("known") in ids), None)


def registry_apps(installed=True):
    """Apps in the registry (found, imported, or from the store), in their
    collection: those on the home screen, or (installed=False) those you deleted."""
    apps = []
    try:
        folders = sorted(p for p in REGISTRY.iterdir() if p.is_dir())
    except OSError:
        return apps
    for folder in folders:
        try:
            info = json.loads((folder / "app.json").read_text())
        except (OSError, ValueError):
            continue
        # An app without a web page (a game server, a bot) has no address.
        if not (isinstance(info, dict) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", folder.name)
                and isinstance(info.get("name"), str) and isinstance(info.get("url"), str)
                and (info["url"] == "" or re.match(r"https?://", info["url"]))):
            continue
        if (info.get("installed", True) is not False) != installed:
            continue
        icon = info.get("icon") if isinstance(info.get("icon"), str) and re.fullmatch(r"di:[a-z0-9-]+", info.get("icon") or "") else "-"
        port = info.get("port") if isinstance(info.get("port"), int) and 0 < info["port"] < 65536 else None
        collection = info.get("collection") if info.get("collection") in (*COLLECTION_ORDER, BACKGROUND) else EXTRAS
        apps.append({"id": folder.name, "genre": collection, "sub": "-", "port": port, "icon": icon,
                     "name": info["name"][:40], "about": str(info.get("about", ""))[:200], "url": info["url"],
                     "imported": True, "known": str(info.get("known", "")), "note": str(info.get("note", ""))[:300],
                     "site": info.get("source") == "site",  # a website you added: no containers
                     # "https": only in a window when adlerOS is on HTTPS too; "tab": never;
                     # "frame": it runs framed though FRAME_REFUSED says it won't (by hand;
                     # a patched CryptPad is found by itself).
                     "window": info.get("window") if info.get("window") in ("https", "tab", "frame") else ""})
    return apps


def store_apps():
    """The store's apps (standalone): catalog/store/<id>/app.json."""
    apps = []
    if HOMELAB_MODE or not STORE.is_dir():
        return apps
    for folder in sorted(STORE.iterdir()):
        try:
            info = json.loads((folder / "app.json").read_text())
        except (OSError, ValueError):
            continue
        if not (isinstance(info, dict) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", folder.name)):
            continue
        icon = info.get("icon") if re.fullmatch(r"di:[a-z0-9-]+", str(info.get("icon") or "")) else "-"
        apps.append({"id": folder.name, "genre": info.get("collection") if info.get("collection") in COLLECTION_ORDER else EXTRAS,
                     "sub": "-", "port": None, "icon": icon, "name": str(info.get("name", folder.name))[:40],
                     "about": str(info.get("about", ""))[:200], "url": "", "store": True})
    return apps


def installed_apps():
    """The apps on the home screen: in a homelab, its core apps plus APPS in
    catalog order, then the registry's; standalone, the registry's."""
    if not HOMELAB_MODE:
        return registry_apps()
    env = read_env_file(HOMELAB_ENV)
    chosen = set(env.get("APPS", "").split())
    domain = env.get("DOMAIN", "homelab.local")
    scheme = env.get("URL_SCHEME", "http")
    vault_host = env.get("VAULT_HOST", "")
    apps = []
    for app in read_catalog():
        # Nginx has no page of its own, and this is the home screen itself.
        if app["sub"] == "-" or app["id"] == "os":
            continue
        if app["genre"] != "core" and app["id"] not in chosen:
            continue
        if app["id"] == "vaultwarden" and vault_host:
            # Bound to loopback on purpose (HTTPS only, by tailscale serve or
            # nginx), so it's checked at its HTTPS name instead of its port.
            app = {**app, "check": vault_host}
            url = f"https://{vault_host}"
        else:
            url = f"{scheme}://{app['sub']}.{domain}"
        apps.append({**app, "url": url})
    ids = {a["id"] for a in apps}
    return apps + [a for a in registry_apps() if a["id"] not in ids]


EXTRAS = "extras"  # the collection for apps that aren't in one
# Agents and the like, with no page of their own (Beszel's agent): only in
# the App Store, to start and stop, never on the home screen or in All apps.
BACKGROUND = "background"


def available_apps():
    """What the App Store can install: in a homelab, catalog apps you haven't
    picked; standalone, the store's apps you don't have yet; and either way,
    apps you deleted."""
    if HOMELAB_MODE:
        chosen = set(read_env_file(HOMELAB_ENV).get("APPS", "").split())
        apps = [{**a, "url": ""} for a in read_catalog()
                if a["genre"] != "core" and a["sub"] != "-" and a["id"] != "os" and a["id"] not in chosen]
    else:
        everything = registry_apps() + registry_apps(installed=False)
        have = {a["known"] or a["id"] for a in everything} | {a["id"] for a in everything}
        apps = [a for a in store_apps() if a["id"] not in have]
    return apps + registry_apps(installed=False)
